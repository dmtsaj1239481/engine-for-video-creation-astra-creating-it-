"""Single-user, loopback-only film studio. Each render has its own durable workspace."""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import UploadFile
from starlette.middleware.trustedhost import TrustedHostMiddleware

STATIC = Path(__file__).with_name("static")
MAX_BODY = 150 << 20
MAX_TEXT = 120_000
JOB_ID = re.compile("[a-f0-9]{32}")
AUDIO = {".mp3", ".wav", ".flac", ".ogg", ".aac", ".opus", ".m4a", ".webm", ".mp4"}
TRANSCRIPT = {".json", ".vtt", ".srt", ".txt"}
ACTIVE = ("queued", "running", "stopping")


def _write(file: Path, data: dict):
    temp = file.with_suffix(".part")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    temp.replace(file)


def _read(file: Path):
    return json.loads(file.read_text(encoding="utf8"))


def _guard(value: str, max_len: int) -> str:
    if len(value) > max_len or "\x00" in value:
        raise HTTPException(422, f"Invalid text or longer than {max_len} characters")
    return value.strip()


def _terminate(process):
    if process.poll() is not None:
        return
    try:
        if os.name == "posix":
            os.killpg(process.pid, signal.SIGTERM)
        else:
            process.terminate()
    except ProcessLookupError:
        pass


def _clean(line):
    """Avoid reflecting credentials or remote endpoint query strings in browser logs."""
    line = re.sub(r"https?://\S+", "[service]", line)
    for name, value in os.environ.items():
        if len(value) > 5 and name.upper().endswith(("TOKEN", "KEY", "SECRET", "PASSWORD")):
            line = line.replace(value, "[private]")
    return line.strip()[:480]


class Queue:
    """Serialize renders so multiple browser actions can't exhaust one GPU."""

    def __init__(self, root: Path):
        self.root = root
        self.lock = threading.RLock()
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="render")
        self.child = {}
        self.closing = False

    def lookup(self, key):
        folder = self.root / key
        if not JOB_ID.fullmatch(key) or folder.is_symlink() or not (folder / "job.json").is_file():
            raise HTTPException(404, "No such job")
        return folder

    def listing(self):
        for folder in self.root.iterdir():
            if JOB_ID.fullmatch(folder.name) and not folder.is_symlink():
                try:
                    yield _read(folder / "job.json")
                except (OSError, ValueError):
                    continue

    def update(self, folder, **updates):
        with self.lock:
            job = _read(folder / "job.json")
            job.update(updates, updated=time.time())
            _write(folder / "job.json", job)

    def enqueue(self, folder: Path, info: dict):
        with self.lock:
            if self.closing:
                raise HTTPException(503, "Studio is shutting down")
            job = {**info, "id": folder.name, "state": "queued", "created": time.time()}
            _write(folder / "job.json", job)
            self.pool.submit(self.work, folder, job)
        return job

    def stop(self, folder):
        with self.lock:
            state = _read(folder / "job.json")["state"]
            if state == "queued":
                self.update(folder, state="cancelled")
            elif state == "running":
                self.update(folder, state="stopping")
                _terminate(self.child[folder.name])

    def close(self):
        with self.lock:
            self.closing = True
            for job in self.listing():
                if job["state"] in ACTIVE:
                    self.stop(self.lookup(job["id"]))
        self.pool.shutdown(wait=True, cancel_futures=True)

    def work(self, folder, job):
        try:
            with self.lock:
                if _read(folder / "job.json")["state"] != "queued":
                    return
                env = {k: v for k, v in os.environ.items() if not k.startswith(("GITHUB_", "GH_"))}
                env["PYTHONUTF8"] = "1"
                process = subprocess.Popen(
                    command(folder, job),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    stdin=subprocess.DEVNULL,
                    text=True,
                    encoding="utf8",
                    errors="replace",
                    env=env,
                    start_new_session=(os.name == "posix"),
                )
                self.child[folder.name] = process
                self.update(folder, state="running")
            with process.stdout, (folder / "studio.log").open("w", encoding="utf8") as log:
                for line in process.stdout:
                    clean = _clean(line)
                    if clean:
                        print(clean, file=log, flush=True)
            code = process.wait()
            with self.lock:
                state = "failed" if code else "ready"
                if _read(folder / "job.json")["state"] == "stopping":
                    state = "cancelled"
                self.update(folder, state=state, code=code)
        except Exception as exc:
            self.update(folder, state="failed", error=_clean(str(exc)))
        finally:
            with self.lock:
                self.child.pop(folder.name, None)


OPTIONS = {
    "style": "miniature cartoon ink isometric blueprint clay voxel nature cinematic xray engineering realistic",
    "world": "auto farm factory nature city space anatomy custom",
    "tts": "auto espeak edge kokoro omnivoice openai elevenlabs silent",
    "planner": "local openai gemini",
    "model": "base tiny small medium large-v3 turbo",
    "align": "auto whisper estimate",
    "aspect": "9:16 16:9 1:1",
    "quality": "draft preview full 4k",
    "fps": "24 12 30 60",
}
CHOICES = {name: s.split() for name, s in OPTIONS.items()}
FILES = (
    "video.mp4",
    "board.json",
    "sheet.jpg",
    "report.json",
    "words.json",
    "voice.wav",
    "captions.srt",
    "mix.wav",
    "script.txt",
)
RENDER_INPUTS = ("config.json", "voice.wav", "words.json")


def command(folder, job):
    args = [sys.executable, "-u", "-m", "astra", job["action"], "--out", str(folder / "run")]
    if job["action"] == "render":
        return args
    for key, value in job["options"].items():
        if value:
            args.append(f"--{key}={value}")
    for flag in job["flags"]:
        args.append("--" + flag)
    for key, value in job["inputs"].items():
        if key == "topic":
            args.append(f"--topic={value}")
        else:
            args += ["--" + key, str(folder / value)]
    return args


def fields(form):
    values = {}
    for name, choices in CHOICES.items():
        item = form.get(name, choices[0])
        if item not in choices:
            raise HTTPException(422, "Unknown value for " + name)
        values[name] = item
    values["language"] = _guard(str(form.get("language", "en")), 16)
    if not re.fullmatch("[a-zA-Z][a-zA-Z0-9-]*", values["language"]):
        raise HTTPException(422, "Use a language code such as en, hi or ur")
    values["voice"] = _guard(str(form.get("voice", "")), 150)
    if values["voice"] and not re.fullmatch(r"[\w .:+,-]+", values["voice"]):
        raise HTTPException(422, "Use a voice identifier")
    if values["planner"] != "local" or values["tts"] in {"edge", "openai", "elevenlabs"}:
        if form.get("remote") != "yes":
            raise HTTPException(422, "Confirm use of external services first")
    flags = [k for k in ("no-captions", "no-sfx", "music", "plan-only") if form.get(k)]
    return values, flags


async def sources(form, folder):
    inputs = {}
    topic = _guard(str(form.get("topic", "")), 1800)
    script = _guard(str(form.get("script", "")), MAX_TEXT)
    if topic:
        inputs["topic"] = topic
    if script:
        (folder / "script.txt").write_text(script, encoding="utf8")
        inputs["script"] = "script.txt"
    for key, valid in (("audio", AUDIO), ("transcript", TRANSCRIPT)):
        upload = form.get(key)
        if not isinstance(upload, UploadFile) or not upload.filename:
            continue
        ext = Path(upload.filename).suffix.lower()
        if ext not in valid or not upload.size:
            raise HTTPException(422, f"Unsupported or empty {key} file")
        path = folder / (key + ext)
        with path.open("wb") as stream:
            while chunk := await upload.read(1 << 20):
                stream.write(chunk)
        inputs[key] = path.name
    layout = form.get("assets")
    if isinstance(layout, UploadFile) and layout.filename:
        from .assets import check

        if not layout.size or layout.size > 256000:
            raise HTTPException(422, "Use a scene JSON under 256 kB")
        try:
            parsed = check(json.loads(await layout.read()))
        except (ValueError, TypeError, UnicodeError, RecursionError) as error:
            raise HTTPException(422, "Invalid scene data. " + str(error)) from error
        (folder / "assets.json").write_text(json.dumps(parsed), encoding="utf8")
        inputs["assets"] = "assets.json"
    if not set(inputs).difference({"assets"}) or (
        "topic" in inputs and len(set(inputs).difference({"assets"})) != 1
    ):
        raise HTTPException(422, "Give a topic, a script or a voice recording")
    audio = form.get("audio") if "audio" in inputs else form.get("transcript")
    if (
        form.get("world") == "custom"
        and form.get("planner", "local") == "local"
        and ("assets" not in inputs or topic)
    ):
        raise HTTPException(
            422, "Custom with local templates needs a script, transcript or voice and a scene JSON file."
        )
    title = topic or script or audio.filename
    return inputs, " ".join(title.split())[:72]


def create_app(root="studio-jobs"):
    root = Path(root).resolve()
    queue = Queue(root)

    @asynccontextmanager
    async def startup(app):
        root.mkdir(parents=True, exist_ok=True)
        for row in queue.listing():
            if row.get("state") in ACTIVE:
                queue.update(queue.lookup(row["id"]), state="interrupted")
        yield
        queue.close()

    app = FastAPI(lifespan=startup, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

    @app.middleware("http")
    async def local(request: Request, call_next):
        if request.method not in {"GET", "HEAD"}:
            origin = request.headers.get("origin")
            if request.headers.get("x-astra") != "studio" or (
                origin and urlsplit(origin).netloc != request.headers.get("host")
            ):
                from fastapi.responses import JSONResponse

                return JSONResponse({"detail": "Use the local Studio page"}, status_code=403)
            length = request.headers.get("content-length", "")
            if not length.isdecimal() or int(length) > MAX_BODY:
                from fastapi.responses import JSONResponse

                return JSONResponse({"detail": "Upload limit is 150 MiB"}, status_code=413)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; "
            "img-src 'self' data:; style-src 'self' 'unsafe-inline'; media-src 'self' blob:"
        )
        if not request.url.path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/")
    def home():
        return FileResponse(STATIC / "index.html")

    @app.get("/api/options")
    def options():
        from .director import FOCUS, CAMERAS, EFFECTS, CUSTOM_FOCUS

        return {
            **CHOICES,
            "focus": {
                **{name: ["wide", *items] for name, items in FOCUS.items()},
                "custom": CUSTOM_FOCUS,
            },
            "camera": CAMERAS,
            "sfx": EFFECTS,
        }

    @app.get("/api/jobs")
    def jobs():
        return sorted(queue.listing(), key=lambda row: -row["created"])

    @app.post("/api/jobs", status_code=202)
    async def create(request: Request):
        folder = root / uuid.uuid4().hex
        folder.mkdir(mode=0o700)
        try:
            async with request.form(max_files=3, max_fields=28, max_part_size=MAX_TEXT * 4) as form:
                options, flags = fields(form)
                inputs, title = await sources(form, folder)
            return queue.enqueue(
                folder, dict(action="make", title=title, options=options, flags=flags, inputs=inputs)
            )
        except Exception:
            shutil.rmtree(folder, ignore_errors=True)
            raise

    @app.get("/api/jobs/{key}")
    def inspect(key: str):
        folder = queue.lookup(key)
        item = _read(folder / "job.json")
        with_log = folder / "studio.log"
        if with_log.exists():
            with with_log.open("rb") as stream:
                stream.seek(max(0, with_log.stat().st_size - 12_000))
                item["log"] = stream.read().decode("utf8", "replace")
        output = folder / "run"
        item["files"] = [name for name in FILES if (output / name).is_file()]
        item["editable"] = all((output / name).is_file() for name in (*RENDER_INPUTS, "board.json"))
        return item

    @app.post("/api/jobs/{key}/stop")
    def stop(key: str):
        queue.stop(queue.lookup(key))
        return inspect(key)

    @app.post("/api/jobs/{key}/retry", status_code=202)
    def retry(key: str, payload: dict):
        original = queue.lookup(key)
        old = _read(original / "job.json")
        if old["state"] in ACTIVE:
            raise HTTPException(409, "Stop the previous job first")
        folder = root / uuid.uuid4().hex
        folder.mkdir(mode=0o700)
        job = {field: old[field] for field in ("title", "options", "inputs", "flags", "action")}
        job["parent"] = key
        try:
            if payload.get("render") or old["action"] == "render":
                source = original / "run"
                out = folder / "run"
                out.mkdir()
                if not inspect(key)["editable"]:
                    raise HTTPException(422, "Finish planning before editing")
                board = payload.get("board") or _read(source / "board.json")
                from .director import validate_board

                try:
                    if isinstance(board, dict) and "assets" in board:
                        from .assets import check

                        check(board["assets"])
                    board = validate_board(board, float(_read(source / "board.json")["shots"][-1]["end"]))
                except (TypeError, ValueError, KeyError, IndexError, AttributeError) as exc:
                    raise HTTPException(422, str(exc)) from exc
                for name in RENDER_INPUTS:
                    shutil.copyfile(source / name, out / name)
                _write(out / "board.json", board)
                job.update(action="render", inputs={}, flags=[])
            else:
                opts = old["options"]
                if opts["planner"] != "local" or opts["tts"] in {"openai", "edge", "elevenlabs"}:
                    if payload.get("remote") is not True:
                        raise HTTPException(422, "Retry requires confirmation of external services")
                for field, name in old["inputs"].items():
                    if field != "topic":
                        shutil.copyfile(original / name, folder / name)
            return queue.enqueue(folder, job)
        except Exception:
            shutil.rmtree(folder, ignore_errors=True)
            raise

    @app.get("/api/jobs/{key}/files/{name}")
    def artifact(key: str, name: str):
        path = queue.lookup(key) / "run" / name
        if name not in FILES or not path.is_file() or path.is_symlink():
            raise HTTPException(404, "No such output")
        return FileResponse(path)

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app


def serve(port=8765, root="studio-jobs"):
    import uvicorn

    uvicorn.run(create_app(root), host="127.0.0.1", port=port)
