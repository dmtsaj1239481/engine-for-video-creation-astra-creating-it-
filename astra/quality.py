"""Repeatable measurements. Shot boundaries are intentional cuts, so exclude them."""

import math
import wave
import numpy as np
from .scene import camera_for


def measure(board, config, output, aspect):
    fps = config["fps"]
    style = config["style"]
    warnings = []
    moves = []
    for i, shot in enumerate(board["shots"]):
        start = shot["start"]
        duration = shot["end"] - start
        n = math.ceil(shot["end"] * fps) - math.ceil(start * fps)
        if n < 3:
            warnings.append(f"Shot {i + 1} lasts only {n} frames")
            continue
        up = []
        for frame in range(math.ceil(start * fps), math.ceil(shot["end"] * fps)):
            c = camera_for(
                board["world"],
                shot["focus"],
                shot["camera"],
                (frame / fps - start) / duration,
                style,
                aspect,
            )
            d = np.subtract(c["eye"], c["target"])
            up.append(d / np.linalg.norm(d))
        # Angular steps reveal short whips independently of scene scale.
        steps = np.diff(up, axis=0)
        degrees = np.degrees(2 * np.arcsin(np.clip(np.linalg.norm(steps, axis=-1) / 2, 0, 1)))
        rate = float(degrees.max())
        if rate > 3:
            warnings.append(f"Shot {i + 1} rotates {rate:.2f} degrees in one frame")
        moves.append(
            dict(
                shot=i + 1,
                focus=shot["focus"],
                frames=n,
                peak_degrees_per_frame=round(rate, 4),
                peak_angular_acceleration=round(float(abs(np.diff(degrees)).max()), 4),
            )
        )
    levels = {}
    for name in ("voice", "mix"):
        with wave.open(str(output / (name + ".wav")), "rb") as f:
            peak = 0.0
            while samples := f.readframes(65536):
                peak = max(
                    peak, float(abs(np.frombuffer(samples, dtype="<i2").astype("f")).max()) / 32768
                )
            levels[name + "_peak_dbfs"] = round(20 * math.log10(peak), 2) if peak else None
            if name == "voice" and not peak and config["speech"]["provider"] != "silent":
                warnings.append("No signal detected in narration")
            if peak >= 0.9999:
                warnings.append(f"{name} reaches full scale. Listen for clipping.")
    if config["speech"].get("source") == "estimate":
        warnings.append("Word timing is estimated.")
    return {"camera": moves, "levels": levels}, warnings
