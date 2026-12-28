"""Persist an editable project, render resumable chunks, then verify the actual delivery."""

from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import time
import wave

import numpy as np
from PIL import Image, ImageDraw

from . import director, speech
from .captions import Captions, write_srt
from .render import Renderer, STYLES
from .scene import scene_at

QUALITIES = {"draft": 360, "preview": 720, "full": 1080, "4k": 2160}
ASPECTS = ("9:16", "16:9", "1:1")
RENDER_KEYS = (
    "style",
    "quality",
    "aspect",
    "fps",
    "backend",
    "samples",
    "no_captions",
    "no_sfx",
    "music",
    "ss",
)


def dimensions(quality, aspect):
    if aspect not in ASPECTS:
        raise ValueError("Unknown aspect")
    s = QUALITIES[quality]
    l = round(s * 16 / 9)
    return (s, l) if aspect == "9:16" else (l, s) if aspect == "16:9" else (s, s)


def save(path, obj):
    part = path.with_suffix(".json.tmp")
    part.write_text(
        json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf8"
    )
    part.replace(path)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def plan(args):
    out = args.out
    if args.topic and (args.audio or args.script or args.transcript):
        raise ValueError("Choose a topic OR supply the recording/script/transcript.")
    if not any((args.topic, args.audio, args.script, args.transcript)):
        raise ValueError("Need --topic, --script, --audio or --transcript.")
    if (out / "config.json").is_file():
        raise ValueError("Project already exists. Use render --out or choose a new folder.")
    out.mkdir(exist_ok=True, parents=True)
    world = args.world
    text = args.script.read_text(encoding="utf-8-sig") if args.script else ""
    language = args.language if args.language != "auto" or args.audio else "en"
    if args.topic:
        if args.planner == "local" and world != "custom":
            world = director.resolve_world(args.topic, world)
            print(f"Offline script template: {world}. Use --script for original narration.")
        text = director.script_for(args.topic, world, language, args.planner)
    print("Preparing voice and word times...", flush=True)
    data = speech.prepare(
        out,
        audio=args.audio,
        text=text,
        transcript=args.transcript,
        tts=args.tts,
        voice=args.voice,
        language=language,
        model=args.model,
        align=args.align,
    )
    words = data.pop("words")
    (out / "script.txt").write_text(data.pop("text") + "\n", encoding="utf8")
    save(out / "words.json", words)
    write_srt(words, out / "captions.srt")
    print(f"Timing: {data['source']}, {len(words)} words, {data['duration']:.2f}s")
    if data.get("warning"):
        print(data["warning"])
    if world == "custom":
        from .stage import compose

        board = compose(
            words, data["duration"], args.planner, args.style, read(args.assets) if args.assets else None
        )
    else:
        board = director.direct(words, data["duration"], world, args.planner)
        if args.assets:
            from .assets import check

            board["assets"] = check(read(args.assets))
    save(out / "board.json", board)
    save(
        out / "config.json",
        dict({k: getattr(args, k) for k in RENDER_KEYS}, speech=data, planner=args.planner),
    )
    print(f"{board['world']}, {len(board['shots'])} shots. Edit {out / 'board.json'} to adjust.")


def load(out):
    cfg = read(out / "config.json")
    with wave.open(str(out / "voice.wav"), "rb") as f:
        duration = f.getnframes() / f.getframerate()
    board = director.validate_board(read(out / "board.json"), duration)
    if "assets" in board:
        from .assets import check

        check(board["assets"])
    words = read(out / "words.json")
    if not words:
        raise ValueError("No caption cues")
    prev = -1.0
    for item in words:
        if not isinstance(item["w"], str) or not (prev <= item["s"] <= item["e"] <= duration + 0.08):
            raise ValueError("Invalid caption cues")
        prev = item["s"]
    return cfg, board, words, duration


def fingerprint(cfg, board, words):
    digest = hashlib.sha256(json.dumps([cfg, board, words], sort_keys=True).encode())
    root = Path(__file__).parent
    for pattern in ("*.py", "worlds/*.py", "glsl/*", "fonts/*.ttf"):
        for f in sorted(root.glob(pattern)):
            digest.update(f.read_bytes())
    if os.getenv("ASTRA_FONT"):
        digest.update(Path(os.environ["ASTRA_FONT"]).read_bytes())
    return digest.hexdigest()[:20]


def _run(args):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE).stdout


def probe(path):
    return json.loads(_run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]))[
        "streams"
    ]


def encode(path, images, w, h, fps, quality):
    tmp = path.with_suffix(".tmp.mp4")
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-r",
        str(fps),
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "3",
        "-preset",
        "veryfast" if quality == "draft" else "fast",
        "-crf",
        "18" if quality == "draft" else "16",
        "-pix_fmt",
        "yuv420p",
        "-video_track_timescale",
        str(fps * 1000),
        str(tmp),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for im in images:
                if im.size != (w, h) or im.mode != "RGB":
                    raise ValueError("Renderer returned invalid frame")
                proc.stdin.write(im.tobytes())
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Failed to encode H.264. Check FFmpeg/libx264.")
    tmp.replace(path)


def verify(video, sheet, n, fps, size, duration):
    streams = probe(video)
    v = next(x for x in streams if x["codec_type"] == "video")
    a = next(x for x in streams if x["codec_type"] == "audio")
    if int(v["nb_frames"]) != n or (v["width"], v["height"]) != size:
        raise RuntimeError("Output dimensions or frame count mismatch")
    drift = abs(float(v["duration"]) - float(a["duration"]))
    if drift > 1.1 / fps + 0.025 or abs(float(a["duration"]) - duration) > 0.06:
        raise RuntimeError("Output audio/video duration mismatch")
    # Inspect a bounded sample of decoded frames from the actual MP4.
    w, h = size
    scale = 248 / max(size)
    sw, sh = round(w * scale), round(h * scale)
    step = max(1, math.ceil(n / 18))
    raw = _run(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-i",
            str(video),
            "-an",
            "-vf",
            f"select=not(mod(n\\,{step})),scale={sw}:{sh}",
            "-vsync",
            "0",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ]
    )
    frames = np.frombuffer(raw, np.uint8).reshape(-1, sh, sw, 3)
    columns = min(len(frames), 6 if h > w else 4)
    page = Image.new(
        "RGB", ((sw + 6) * columns + 6, (sh + 24) * math.ceil(len(frames) / columns) + 4), "#101721"
    )
    draw = ImageDraw.Draw(page)
    warnings = []
    for idx, fr in enumerate(frames):
        x = 6 + (idx % columns) * (sw + 6)
        y = 4 + (idx // columns) * (sh + 24)
        page.paste(Image.fromarray(fr), (x, y))
        draw.text((x + 3, y + sh + 2), f"{idx * step / fps:.2f} s", fill="#efefef")
        if fr.astype("f").mean(axis=2).std() < 4:
            warnings.append(f"Low contrast in sample {idx}")
        if idx and np.abs(fr.astype("f") - frames[idx - 1]).mean() < 0.1:
            warnings.append(f"Nearly static sample {idx}")
    page.save(sheet, quality=93)
    return {
        "frames": n,
        "fps": fps,
        "width": w,
        "height": h,
        "codec": v["codec_name"],
        "audio": a["codec_name"],
        "audio_duration": float(a["duration"]),
        "video_duration": float(v["duration"]),
        "drift_seconds": drift,
        "decoded_samples": len(frames),
        "warnings": warnings,
    }


def render(out, overrides=None):
    from .mixer import mix

    start = time.monotonic()
    cfg, board, words, duration = load(out)
    cfg.update({k: v for k, v in (overrides or {}).items() if k in RENDER_KEYS and v is not None})
    style, fps, quality = cfg["style"], cfg["fps"], cfg["quality"]
    if style not in STYLES or fps not in (12, 24, 30, 60) or cfg["ss"] not in (1, 2):
        raise ValueError("Invalid style, FPS or supersampling")
    w, h = dimensions(quality, cfg["aspect"])
    n = max(1, math.ceil(fps * duration - 1e-7))
    shots = board["shots"]
    write_srt(words, out / "captions.srt")
    mix(out, shots, sfx=not cfg["no_sfx"], music=cfg["music"])
    caps = None if cfg["no_captions"] else Captions(words, w, h, style)
    cache = out / "chunks" / fingerprint(cfg, board, words)
    cache.mkdir(parents=True, exist_ok=True)
    pieces = []
    resumed = 0
    gl = None
    gpu = "Blender Cycles CPU"

    def scenes(lo, hi):
        for i in range(lo, hi):
            yield scene_at(board, i / fps, style, w / h)

    def frames(lo, hi):
        if gl:
            stream = (gl.frame(mesh, cam) for mesh, cam in scenes(lo, hi))
        else:
            from .blender import blender_frames

            stream = blender_frames(scenes(lo, hi), w, h, samples=cfg["samples"])
        for i, im in enumerate(stream, lo):
            if caps:
                caps.draw(im, i / fps)
            if i % max(1, fps // 2) == 0:
                print(f"Frame {i + 1}/{n}", flush=True)
            yield im

    chunk = fps * 4
    try:
        for lo in range(0, n, chunk):
            hi = min(n, lo + chunk)
            piece = cache / f"{lo:08}.mp4"
            pieces.append(piece)
            if piece.exists():
                try:
                    if int(probe(piece)[0]["nb_frames"]) == hi - lo:
                        resumed += hi - lo
                        print(f"Frame {hi}/{n} (cached)", flush=True)
                        continue
                except (ValueError, KeyError, subprocess.CalledProcessError):
                    pass
            if cfg["backend"] == "gl" and gl is None:
                gl = Renderer(w, h, style, board["world"], cfg["ss"])
                gpu = gl.ctx.info.get("GL_RENDERER", "OpenGL")
            encode(piece, frames(lo, hi), w, h, fps, quality)
    finally:
        if gl:
            gl.close()
    print(f"Frame {n}/{n}. Muxing and checking output...", flush=True)
    listing = cache / "concat.txt"
    listing.write_text("".join(f"file '{file.name}'\n" for file in pieces))
    tmp = out / "assembling.mp4"
    _run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "1",
            "-i",
            str(listing),
            "-i",
            str(out / "mix.wav"),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(tmp),
        ]
    )
    report = verify(tmp, out / "sheet.jpg", n, fps, (w, h), duration)
    tmp.replace(out / "video.mp4")
    elapsed = time.monotonic() - start
    report.update(
        {
            "backend": cfg["backend"],
            "renderer": gpu if resumed != n else "cache",
            "wall_seconds": round(elapsed, 3),
            "cached_frames": resumed,
            "style": style,
            "world": board["world"],
            "timing": cfg["speech"]["source"],
            "shots": len(shots),
            "fingerprint": cache.name,
            "review": "Check sheet.jpg and play the output for framing, factual accuracy and timing.",
        }
    )
    from .quality import measure

    measurements, warnings = measure(board, cfg, out, w / h)
    report.update(measurements)
    report["warnings"].extend(warnings)
    save(out / "report.json", report)
    save(out / "config.json", cfg)
    print(f"Ready: {out / 'video.mp4'} ({elapsed:.2f}s)")
    return report
