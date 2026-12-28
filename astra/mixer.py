"""Procedural stereo cues, an original plucked score and voice-triggered ducking."""

from __future__ import annotations

import math
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np

from .speech import RATE

TAU = 2 * math.pi


def _pan(x, position):
    angle = (position + 1) * math.pi / 4
    return np.column_stack((x * np.cos(angle), x * np.sin(angle))).astype(np.float32)


def _timeline(length):
    return np.arange(round(RATE * length)) / RATE


@lru_cache(maxsize=6)
def _effect(kind):
    length = {
        "pop": 0.18,
        "thud": 0.38,
        "whoosh": 0.48,
        "ding": 1.15,
        "splash": 0.64,
        "click": 0.095,
    }
    if kind not in length:
        raise ValueError(f"Unknown effect {kind!r}")
    t = _timeline(length[kind])
    u = t / length[kind]
    rng = np.random.default_rng(349)
    noise = rng.standard_normal(t.size)
    position = 0.16
    if kind == "pop":
        x = np.sin(TAU * (235 * t + 3400 * t * t)) * np.exp(-24 * t)
        x += 0.3 * np.sin(TAU * 890 * t) * np.exp(-55 * t)
    elif kind == "thud":
        # Falling strain of the surface, plus a very short wooden attack.
        x = np.sin(TAU * (72 * t + 3 * (1 - np.exp(-42 * t)))) * np.exp(-14 * t)
        x += 0.33 * np.sin(TAU * 213 * t) * np.exp(-24 * t) + 0.17 * noise * np.exp(-115 * t)
        position = 0.0
    elif kind == "ding":
        x = sum(
            gain * np.sin(TAU * freq * t) * np.exp(-decay * t)
            for freq, gain, decay in ((987.77, 0.8, 4.8), (1480, 0.38, 6), (2630, 0.13, 11))
        )
        position = -0.21
    elif kind == "click":
        x = (np.sin(TAU * 930 * t) + 0.46 * noise) * np.exp(-90 * t)
        x += 0.7 * np.sin(TAU * 1420 * t) * np.exp(-130 * np.maximum(0, t - 0.026)) * (t > 0.026)
    elif kind == "whoosh":
        # Narrow band of moving air, swept left to right.
        x = np.convolve(noise, np.hanning(64) / 5, mode="same")
        x -= np.convolve(x, np.hanning(160) / 80, mode="same")
        x *= 0.57 * np.sin(np.pi * u) ** 2
        position = 1.55 * u - 0.8
    else:
        x = np.convolve(noise, np.hanning(11) / 2, mode="same") * np.exp(-7 * t) * 0.48
        for _ in range(24):
            d = t - rng.uniform(0, 0.42)
            f = rng.uniform(390, 1760)
            x += 0.3 * (d >= 0) * np.sin(TAU * f * d * (1 + 3 * d)) * np.exp(-50 * np.maximum(0, d))
        position = 0.32 * np.sin(TAU * u)
    x *= np.minimum(1, t / 0.002) * np.clip((1 - u) * 16, 0, 1)
    return _pan(x * 0.18, position)


@lru_cache(maxsize=1)
def _score():
    """Eight bars at 96 BPM. Wrap note tails to keep the loop seamless."""
    beat = int(RATE * 0.625)
    bars = (
        (38, 57, 64, 66, 69),
        (45, 57, 61, 64, 71),
        (42, 57, 61, 64, 69),
        (43, 55, 59, 62, 69),
        (38, 54, 57, 64, 69),
        (47, 54, 59, 62, 66),
        (43, 55, 59, 62, 69),
        (45, 57, 59, 64, 68),
    )
    track = np.zeros((beat * 4 * len(bars), 2), np.float32)
    t = _timeline(1.8)

    def pluck(at, midi, gain, pos, decay):
        phase = TAU * 440 * 2 ** ((midi - 69) / 12) * t
        tone = np.sin(phase + 0.63 * np.sin(phase * 2) * np.exp(-15 * t))
        tone += 0.35 * np.sin(phase * 2.003) + 0.15 * np.sin(phase * 3.01) * np.exp(-6 * t)
        env = (1 - np.exp(-160 * t)) * np.exp(-decay * t) * np.minimum(1, (1.8 - t) * 10)
        note = _pan(tone * env * gain, pos)
        n = min(len(note), len(track) - at)
        track[at : at + n] += note[:n]
        if n < len(note):
            track[: len(note) - n] += note[n:]

    for i, chord in enumerate(bars):
        start = i * beat * 4
        pluck(start, chord[0], 0.086, 0.0, 2.5)
        pluck(start + beat * 2, chord[0] + 12, 0.04, 0.0, 3.9)
        for j, k in enumerate((1, 3, 2, 4) if i % 2 == 0 else (3, 1, 4, 2)):
            pluck(
                start + int((0.5, 1, 2.5, 3)[j] * beat),
                chord[k],
                0.069,
                (-0.38, 0.28, -0.22, 0.4)[j],
                4.2,
            )
    return track


def _duck(voice, previous):
    """Measure 20 ms blocks, smooth speech onset and release, return continuous bed gain."""
    hop = RATE // 50
    blocks = np.pad(voice, (0, (-len(voice)) % hop)).reshape(-1, hop)
    levels = np.sqrt(np.mean(blocks**2, axis=1))
    values = [previous]
    for level in levels:
        target = 1 - 0.74 * min(1.0, float(level) * 35)
        values.append(values[-1] + (target - values[-1]) * (0.75 if target < values[-1] else 0.059))
    curve = np.interp(np.arange(len(voice)), np.arange(len(values)) * hop, values)
    return curve.astype(np.float32), values[-1]


def mix(out: Path, shots: list[dict], sfx=True, music=False):
    """Mix exact-length PCM stereo in bounded blocks. Leave the input voice stem intact."""
    out = Path(out)
    cues = []
    if sfx:
        for i, shot in enumerate(shots):
            key = shot.get("sfx", "none")
            if key == "none":
                continue
            start = round(float(shot["start"]) * RATE)
            if start < 0:
                raise ValueError("Negative effect start")
            sound = _effect(key)
            cues.append((start, sound[:, ::-1] if i % 2 else sound))
    with (
        wave.open(str(out / "voice.wav"), "rb") as src,
        wave.open(str(out / "mix.wav"), "wb") as dest,
    ):
        if (src.getframerate(), src.getsampwidth(), src.getnchannels()) != (RATE, 2, 1):
            raise ValueError("Expected 48 kHz PCM16 mono voice.wav from speech.prepare")
        total = src.getnframes()
        dest.setparams((2, 2, RATE, 0, "NONE", ""))
        previous = 1.0
        for offset in range(0, total, 4 * RATE):
            voice = np.frombuffer(src.readframes(4 * RATE), dtype="<i2").astype(np.float32) / 32768
            stereo = np.column_stack((voice, voice))
            if music:
                score = _score()
                times = offset + np.arange(len(voice))
                fade = np.clip(
                    np.minimum(times / (0.24 * RATE), (total - 1 - times) / (0.7 * RATE)), 0, 1
                )
                gain, previous = _duck(voice, previous)
                stereo += score[times % len(score)] * (fade * gain)[:, None]
            for start, cue in cues:
                lo, hi = max(start, offset), min(start + len(cue), offset + len(voice))
                if hi > lo:
                    stereo[lo - offset : hi - offset] += cue[lo - start : hi - start]
            # Gentle peak ceiling keeps additive transients below full scale.
            amplitude = np.abs(stereo)
            peak = amplitude > 0.86
            stereo[peak] = np.sign(stereo[peak]) * (
                0.86 + 0.12 * np.tanh((amplitude[peak] - 0.86) / 0.12)
            )
            dest.writeframesraw(np.rint(stereo * 32768).astype("<i2").tobytes())
    return out / "mix.wav"
