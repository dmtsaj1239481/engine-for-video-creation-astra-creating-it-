"""Compose a canonical voice.wav and word clock. Optional model imports are lazy."""

from __future__ import annotations

import asyncio
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import wave
from difflib import SequenceMatcher
from importlib.util import find_spec
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

TTS = ("auto", "espeak", "edge", "kokoro", "omnivoice", "openai", "elevenlabs", "silent")
ALIGN = ("auto", "whisper", "estimate")
RATE = 48000
_KOKORO = Path(".venv/models/kokoro")


def _tokens(text):
    # Preserve combining marks, including the vowel signs in Hindi. Split unspaced CJK.
    return re.findall(r"[\u3040-\u30ff\u3400-\u9fff]|[^\s\u3040-\u30ff\u3400-\u9fff]+", text)


def _word(w, s, e):
    return {"w": w, "s": float(s), "e": float(e)}


def _spread(words, start, end):
    """Estimate intra-cue boundaries, including extra time for punctuation."""
    if not words:
        return []
    if not (math.isfinite(start) and math.isfinite(end) and 0 <= start < end):
        raise ValueError("Expected a positive time interval in seconds.")
    weights = [
        math.sqrt(max(len(w), 2)) + (1.3 if w.endswith((".", "?", "!", "।", "؟")) else 0) for w in words
    ]
    unit = (end - start) / sum(weights)
    cursor, result = start, []
    for w, weight in zip(words, weights):
        result.append(_word(w, cursor, cursor + weight * unit))
        cursor += weight * unit
    result[-1]["e"] = end
    return result


def _clock(timestamp):
    fields = timestamp.replace(",", ".").split(":")
    return sum(float(n) * 60**i for i, n in enumerate(reversed(fields)))


def _record(row):
    if not isinstance(row, dict):
        raise TypeError("Expected timed word or segment objects.")
    if row.get("words"):
        return [v for sub in row["words"] for v in _record(sub)]
    w = row.get("w", row.get("word", row.get("text")))
    if not isinstance(w, str) or not w.strip():
        raise ValueError("A timed word is missing text.")
    try:
        if "startMs" in row:
            s, e = float(row["startMs"]) / 1000, float(row["endMs"]) / 1000
        else:
            s, e = float(row.get("s", row.get("start"))), float(row.get("e", row.get("end")))
    except (ValueError, TypeError, KeyError) as exc:
        raise ValueError("Timed JSON needs s/e or start/end in seconds, or startMs/endMs.") from exc
    return _spread(_tokens(w), s, e)


def read_transcript(path: Path):
    """Read UTF-8 text, timed JSON, SRT or VTT. Return (text, cue words)."""
    path = Path(path)
    raw = path.read_text(encoding="utf-8-sig").strip()
    if not raw:
        raise ValueError("The transcript is empty.")
    words = []
    if path.suffix.lower() == ".json":
        data = json.loads(raw)
        rows = data
        if isinstance(data, dict):
            rows = data.get("words") or data.get("segments")
            if not rows and isinstance(data.get("text"), str) and data["text"].strip():
                return data["text"].strip(), []
        if not isinstance(rows, list):
            raise ValueError("Expected a JSON word array, words or segments.")
        words = [w for row in rows for w in _record(row)]
    elif path.suffix.lower() in (".srt", ".vtt") or "-->" in raw:
        stamp = r"(?:\d+:)?\d{1,2}:\d{2}(?:[,.]\d{1,3})?"
        for block in re.split(r"\n[ \t]*\n+", raw):
            cue = re.search(rf"^\s*({stamp})\s*-->\s*({stamp})[^\n]*\n", block, re.MULTILINE)
            if not cue:
                if "-->" in block:
                    raise ValueError("Malformed subtitle cue. Supply start --> end then text.")
                continue
            text = html.unescape(re.sub(r"<[^>]*>", "", block[cue.end() :]))
            words += _spread(_tokens(text), *map(_clock, cue.groups()))
    else:
        return raw, []
    if not words:
        raise ValueError("The transcript has no timed words.")
    for prev, word in pairwise(words):
        if word["s"] < prev["e"] - 1e-6:
            raise ValueError(f"Overlapping or unordered transcript near {word['s']:.3f}s.")
    return " ".join(w["w"] for w in words), words


def _normalize(token):
    return "".join(
        c
        for c in unicodedata.normalize("NFKC", token).casefold()
        if c.isalnum() or unicodedata.category(c).startswith("M")
    )


def _match(text, asr, duration):
    """Keep supplied spelling, anchor recognized words, interpolate only unmatched runs."""
    words = _tokens(text)
    matcher = SequenceMatcher(
        None, list(map(_normalize, words)), [_normalize(w["w"]) for w in asr], autojunk=False
    )
    anchors = [(i + k, asr[j + k]) for i, j, n in matcher.get_matching_blocks() for k in range(n)]
    if len(anchors) < len(words) * 0.25:
        raise ValueError("Low correspondence between recording and supplied text.")
    result = []
    for i, anchor in anchors:
        start = result[-1]["e"] if result else 0.0
        if i > len(result):
            # Split the surrounding word time when the recognizer left no gap.
            if anchor["s"] <= start + 0.01:
                last = len(result) - 1 if result else 0
                left = result.pop()["s"] if result else 0.0
                result.extend(_spread(words[last : i + 1], left, anchor["e"]))
                continue
            result.extend(_spread(words[len(result) : i], start, anchor["s"]))
        result.append(_word(words[i], anchor["s"], anchor["e"]))
    if len(result) < len(words):
        start = result[-1]["e"]
        if duration <= start + 0.01:
            start = result.pop()["s"]
        result.extend(_spread(words[len(result) :], start, duration))
    return result, round(len(anchors) / len(words), 3)


def _native_timing(path, text, duration):
    """Match eSpeak word-start events to source tokens, preserving punctuation."""
    events = json.loads(path.read_text(encoding="utf8"))
    raw = []
    for pos, length, ms in events:
        start = ms / 1000
        if pos < 0 or start >= duration or (raw and start <= raw[-1]["s"]):
            continue
        if raw:
            raw[-1]["e"] = start
        raw.append(_word(text[pos : pos + length], start, duration))
    return _match(text, raw, duration)


def _whisper(path, model, language, duration):
    from faster_whisper import WhisperModel

    device = os.getenv("ASTRA_ASR_DEVICE", "cpu")
    recognizer = WhisperModel(
        model,
        device=device,
        compute_type=os.getenv("ASTRA_ASR_COMPUTE", "int8" if device == "cpu" else "default"),
    )
    lang = None if language == "auto" else language.split("-")[0].lower()
    # Provide normalized mono 16 kHz samples directly to avoid PyAV version-specific decoders.
    import numpy as np

    pcm = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-i",
            str(path),
            "-ar",
            "16000",
            "-ac",
            "1",
            "-f",
            "f32le",
            "-",
        ],
        timeout=1800,
    )
    samples = np.frombuffer(pcm, dtype="<f4")
    segments, info = recognizer.transcribe(
        samples, language=lang, word_timestamps=True, beam_size=3, condition_on_previous_text=False
    )
    result = []
    for segment in segments:
        for item in segment.words or []:
            start = max(item.start, result[-1]["e"] if result else 0.0)
            end = min(item.end, duration)
            if item.word.strip() and end > start:
                result.append(_word(item.word.strip(), start, end))
    if not result:
        raise ValueError("No speech detected. Check the recording or supply timed captions.")
    return result, info.language


def _run(cmd, stdin=None):
    completed = subprocess.run(
        cmd,
        check=False,
        input=stdin,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        timeout=1800,
    )
    if completed.returncode:
        reason = completed.stderr.decode(errors="replace").strip()[-400:]
        raise RuntimeError(f"{Path(cmd[0]).name} failed. {reason}")


class _NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _request_audio(url, data, headers, dest):
    req = Request(url, json.dumps(data).encode(), {"Content-Type": "application/json", **headers})
    try:
        with build_opener(_NoRedirects).open(req, timeout=180) as r, dest.open("wb") as f:
            shutil.copyfileobj(r, f)
    except HTTPError as exc:
        raise RuntimeError(
            f"Voice service returned HTTP {exc.code}. Check endpoint, model and permissions."
        ) from None
    except URLError:
        raise RuntimeError("Cannot reach the configured voice service.") from None


def _local_kokoro(path, text, voice, lang):
    """Use explicitly configured local ONNX files without downloading model weights."""
    import numpy as np
    import onnxruntime as ort
    from kokoro_onnx import Kokoro

    files = (
        os.getenv("ASTRA_KOKORO_MODEL") or str(_KOKORO / "kokoro-v1.0.int8.onnx"),
        os.getenv("ASTRA_KOKORO_VOICES") or str(_KOKORO / "voices-v1.0.bin"),
    )
    if not all(name and Path(name).is_file() for name in files):
        raise ValueError("Set ASTRA_KOKORO_MODEL and ASTRA_KOKORO_VOICES to existing files.")
    config = ort.SessionOptions()
    config.intra_op_num_threads = int(os.getenv("ASTRA_KOKORO_THREADS", "2"))
    session = ort.InferenceSession(files[0], config, providers=["CPUExecutionProvider"])
    engine = Kokoro.from_session(session, files[1])
    code = {"a": "en-us", "b": "en-gb", "f": "fr-fr", "p": "pt-br", "z": "cmn"}.get(voice[0], lang)
    speed = float(os.getenv("ASTRA_KOKORO_SPEED", "1"))
    samples, rate = engine.create(text, voice=voice, speed=speed, lang=code)
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, int(rate), 0, "NONE", ""))
        wav.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
        # Leave a brief final hold for a clean cut after the last consonant.
        wav.writeframes(bytes(round(rate * 0.25) * 2))


def _speak(provider, voice, language, text, temp):
    path = temp / "spoken.wav"
    lang = language.split("-")[0].lower()
    if provider == "espeak":
        binary = shutil.which("espeak-ng") or shutil.which("espeak")
        voice = voice or ("en-us" if language in {"en", "auto"} else lang)
        if not re.fullmatch(r"[\w+-]+", voice):
            raise ValueError("Use an eSpeak voice name such as en-us.")
        loader_installed = find_spec("espeakng_loader") is not None
        if not binary and not loader_installed:
            raise RuntimeError("Install espeakng-loader or espeak-ng, or supply a recording.")
        cmd = (
            [binary, "-v", voice, "-s", "157", "-b", "1", "-w", str(path), "--stdin"]
            if binary and not loader_installed
            else [sys.executable, str(Path(__file__).with_name("_espeak.py")), voice, str(path)]
        )
        _run(cmd, text.encode("utf8"))
    elif provider == "edge":
        import edge_tts

        defaults = {
            "en": "en-US-JennyNeural",
            "auto": "en-US-JennyNeural",
            "hi": "hi-IN-SwaraNeural",
            "ur": "ur-PK-UzmaNeural",
            "es": "es-ES-ElviraNeural",
            "ar": "ar-EG-SalmaNeural",
            "fr": "fr-FR-DeniseNeural",
            "de": "de-DE-KatjaNeural",
            "zh": "zh-CN-XiaoxiaoNeural",
        }
        voice = voice or defaults.get(lang)
        if not voice:
            raise ValueError("Choose an Edge neural voice with edge-tts --list-voices.")
        path = temp / "spoken.mp3"
        asyncio.run(edge_tts.Communicate(text, voice).save(str(path)))
    elif provider == "kokoro":
        import numpy as np

        defaults = {
            "auto": "af_heart",
            "en": "af_heart",
            "hi": "hf_alpha",
            "es": "ef_dora",
            "fr": "ff_siwis",
            "it": "if_sara",
            "ja": "jf_alpha",
            "zh": "zf_xiaobei",
            "pt": "pf_dora",
        }
        voice = voice or defaults.get(lang)
        if not voice or not re.fullmatch("[a-z]{2}_[a-z0-9_]+", voice):
            raise ValueError("Select a Kokoro voice name such as af_heart or hf_alpha.")
        if (
            os.getenv("ASTRA_KOKORO_MODEL")
            or os.getenv("ASTRA_KOKORO_VOICES")
            or (_KOKORO / "kokoro-v1.0.int8.onnx").is_file()
        ):
            _local_kokoro(path, text, voice, lang)
            return path
        from kokoro import KPipeline

        pipe = KPipeline(lang_code=voice[0])
        with wave.open(str(path), "wb") as f:
            f.setparams((1, 2, 24000, 0, "NONE", ""))
            for _, _, samples in pipe(text, voice=voice):
                if hasattr(samples, "detach"):
                    samples = samples.detach().cpu().numpy()
                f.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
    elif provider == "omnivoice":
        binary = os.getenv("ASTRA_OMNIVOICE_BIN") or shutil.which("omnivoice-infer")
        if not binary:
            raise RuntimeError("Install omnivoice or set ASTRA_OMNIVOICE_BIN to omnivoice-infer.")
        cmd = [
            binary,
            "--model",
            os.getenv("ASTRA_OMNIVOICE_MODEL", "k2-fsa/OmniVoice"),
            "--text=" + text,
            "--output",
            str(path),
        ]
        if lang != "auto":
            cmd.append("--language=" + lang)
        if voice:
            cmd.append("--instruct=" + voice)
        _run(cmd)
    elif provider == "openai":
        custom = os.getenv("ASTRA_TTS_BASE_URL")
        key = os.getenv("ASTRA_TTS_API_KEY") or (os.getenv("OPENAI_API_KEY") if not custom else None)
        if not custom and not key:
            raise RuntimeError("Set OPENAI_API_KEY or configure a local ASTRA_TTS_BASE_URL.")
        endpoint = (custom or "https://api.openai.com/v1").rstrip("/") + "/audio/speech"
        _request_audio(
            endpoint,
            {
                "model": os.getenv("ASTRA_TTS_MODEL", "tts-1"),
                "voice": voice or "alloy",
                "input": text,
                "response_format": "wav",
            },
            {"Authorization": "Bearer " + key} if key else {},
            path,
        )
    elif provider == "elevenlabs":
        key = os.getenv("ELEVENLABS_API_KEY")
        voice = voice or os.getenv("ELEVENLABS_VOICE_ID", "")
        if not key or not re.fullmatch(r"[A-Za-z0-9_-]+", voice):
            raise ValueError("Set ELEVENLABS_API_KEY and choose an ElevenLabs voice ID.")
        path = temp / "spoken.mp3"
        _request_audio(
            "https://api.elevenlabs.io/v1/text-to-speech/" + voice,
            {"text": text, "model_id": os.getenv("ELEVENLABS_MODEL", "eleven_multilingual_v2")},
            {"xi-api-key": key},
            path,
        )
    else:
        raise ValueError("Unknown voice provider.")
    return path


def _silence(file, duration):
    with wave.open(str(file), "wb") as f:
        f.setparams((1, 2, RATE, 0, "NONE", ""))
        frames = math.ceil(RATE * duration)
        while frames:
            chunk = min(frames, RATE)
            f.writeframes(b"\0\0" * chunk)
            frames -= chunk


def prepare(
    out: Path,
    *,
    audio: Path | None = None,
    text: str = "",
    transcript: Path | None = None,
    tts: str = "auto",
    voice: str = "",
    language: str = "en",
    model: str = "base",
    align: str = "auto",
) -> dict:
    """Produce voice.wav atomically. User audio and timed transcripts take priority."""
    if tts not in TTS or align not in ALIGN:
        raise ValueError(f"Choose tts in {TTS}, align in {ALIGN}.")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    provider = "recording" if audio else ("espeak" if tts == "auto" else tts)
    text = text.strip()
    words = []
    if transcript:
        text, words = read_transcript(transcript)
    if not text and not audio:
        raise ValueError("A script, transcript or recording is required.")
    meta = {"provider": provider, "language": language}
    if words and provider not in {"recording", "silent"}:
        # A fresh reading has its own rhythm, so the earlier take's cues no longer apply.
        words = []
        meta["retimed"] = True
    with TemporaryDirectory(dir=out) as tmp:
        temp = Path(tmp)
        target = temp / "voice.wav"
        if provider == "silent":
            length = words[-1]["e"] if words else max(1.0, len(_tokens(text)) / 2.6)
            if length > 21600:
                raise ValueError("Silent timelines must be at most 6 hours long.")
            _silence(target, length)
        else:
            try:
                raw = Path(audio) if audio else _speak(provider, voice, language, text, temp)
            except ModuleNotFoundError as exc:
                raise RuntimeError(f"Missing {exc.name} for {provider}. See docs/SPEECH.md.") from exc
            _run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-y",
                    "-protocol_whitelist",
                    "file,pipe",
                    "-format_whitelist",
                    "wav,mp3,flac,ogg,aac,mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,aiff",
                    "-i",
                    str(raw.resolve()),
                    "-map",
                    "0:a:0",
                    "-ac",
                    "1",
                    "-ar",
                    str(RATE),
                    "-c:a",
                    "pcm_s16le",
                    str(target),
                ]
            )
        with wave.open(str(target), "rb") as f:
            duration = f.getnframes() / f.getframerate()
        if duration <= 0:
            raise ValueError("Empty audio stream.")
        if words:
            if words[-1]["e"] > duration + 0.08 or words[-1]["s"] >= duration:
                raise ValueError("Transcript extends past the recording. Check units and time offsets.")
            words[-1]["e"] = min(words[-1]["e"], duration)
            source = "transcript"
        elif provider != "silent" and align != "estimate":
            try:
                recognized, meta["language"] = _whisper(target, model, language, duration)
                if text:
                    words, meta["match_ratio"] = _match(text, recognized, duration)
                else:
                    words = recognized
                    text = " ".join(w["w"] for w in words)
                source = "faster-whisper:" + model
            except Exception as exc:
                if align == "whisper" or not text:
                    reason = (
                        str(exc)
                        if isinstance(exc, (ValueError, ModuleNotFoundError))
                        else type(exc).__name__
                    )
                    raise RuntimeError(
                        f"ASR failed ({reason}). Install faster-whisper, check model availability or supply timed words."
                    ) from exc
                event_file = temp / "spoken.wav.events"
                if event_file.exists():
                    try:
                        words, meta["match_ratio"] = _native_timing(event_file, text, duration)
                        source = "espeak-events"
                    except ValueError:
                        pass
                if not words:
                    meta["warning"] = f"ASR unavailable ({type(exc).__name__}). Word times are estimated."
        if not words:
            if not text:
                raise ValueError("Estimated timing needs a transcript or script.")
            words = _spread(_tokens(text), 0.0, duration)
            source = "estimate"
        target.replace(out / "voice.wav")
    return dict(duration=duration, words=words, text=text, source=source, **meta)
