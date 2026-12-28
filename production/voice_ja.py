"""Render synchronized, editable Japanese voice tracks locally from camera.json."""

import argparse, json, os, re, subprocess, sys
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from misaki.cutlet import Cutlet

ROOT = Path(__file__).resolve().parents[1]
STORIES = ROOT / "films" / "PO-ANOYA" / "04_stories"
IDS = ["A01", "A02", "A03", "B01", "B02", "B03", "B04", "L"]


def render(story, out, engine, convert):
    board = json.loads((STORIES / story / "camera.json").read_text(encoding="utf8"))
    fps = board["fps"]
    sr = 24000
    track = np.zeros(round(sr * board["shots"][-1]["frame_out"] / fps), np.float32)
    for shot in board["shots"]:
        phrase = shot["line_ja"].strip().strip("「」")
        if not phrase:
            continue
        i = shot["beat"]
        voice = "jf_alpha"
        if story == "A01":
            voice = {10: "jf_tebukuro", 13: "jf_nezumi"}.get(i, voice)
        t0 = int(sr * shot["frame_in"] / fps) + int(0.08 * sr)
        n = int(sr * shot["frame_out"] / fps) - t0 - int(0.14 * sr)
        phonemes = convert(
            phrase.replace("私", "わたし") if story == "A01" else phrase
        )[0]
        speed = 0.95 if story != "L" else 0.90
        for attempt in range(2):
            samples, rate = engine.create(
                phonemes, voice=voice, speed=speed, is_phonemes=True, trim=True
            )
            assert rate == sr
            samples = samples.astype(np.float32)
            nz = np.flatnonzero(abs(samples) > 0.006)
            if not len(nz):
                raise ValueError((story, i, "No speech"))
            samples = samples[max(0, nz[0] - 840) : nz[-1] + 2100]
            if len(samples) <= n:
                break
            speed = min(1.32, speed * len(samples) / n * 1.015)
        if len(samples) > n:
            rateup = len(samples) / n * 1.024
            r = subprocess.run(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-f",
                    "f32le",
                    "-ar",
                    str(sr),
                    "-i",
                    "pipe:0",
                    "-af",
                    "atempo=" + str(rateup),
                    "-f",
                    "f32le",
                    "pipe:1",
                ],
                input=samples.astype("<f4").tobytes(),
                stdout=subprocess.PIPE,
                check=True,
            )
            samples = np.frombuffer(r.stdout, "<f4").copy()[:n]
            print("paced", story, i, round(rateup, 2), flush=True)
        samples *= min(
            0.87 / (abs(samples).max() + 1e-8),
            0.123 / np.sqrt(np.mean(samples**2) + 1e-8),
        )
        fade = min(360, len(samples) // 2)
        samples[:fade] *= np.linspace(0, 1, fade)
        samples[-fade:] *= np.linspace(1, 0, fade)
        track[t0 : t0 + len(samples)] = samples
        if i % 20 == 0:
            print(story, i, flush=True)
    sf.write(out / (story + ".flac"), track, sr, subtype="PCM_16")
    print("ready", story, len(track) / sr, flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("ids", nargs="+", choices=IDS)
    p.add_argument("--out", type=Path, default=ROOT / "renders" / "voices")
    a = p.parse_args()
    a.out.mkdir(exist_ok=True, parents=True)
    model = Kokoro(os.environ["ASTRA_KOKORO_MODEL"], os.environ["ASTRA_KOKORO_VOICES"])
    converter = Cutlet()
    for story in a.ids:
        render(story, a.out, model, converter)


if __name__ == "__main__":
    main()
