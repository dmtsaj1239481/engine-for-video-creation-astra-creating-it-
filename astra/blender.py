"""Astra → Blender Cycles. No bpy dependency in the caller's environment."""

from __future__ import annotations

import base64
from collections import deque
from contextlib import contextmanager
from pathlib import Path
import json
import os
import shutil
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image


def _packet(mesh, camera: dict, known: set[str]) -> dict:
    """Serialize geometry once and preserve instancing across render frames."""
    geometries = {}
    instances = []
    for key, vertices, transform, color in mesh.batches:
        key = str(key)
        if key not in known:
            data = np.asarray(vertices, dtype="<f4")
            if not data.size or data.size % 18 or not np.isfinite(data).all():
                raise ValueError(f"Expected finite triangles in {key}")
            geometries[key] = base64.b64encode(data.tobytes()).decode("ascii")
            known.add(key)
        matrix = np.asarray(transform, dtype=np.float32).reshape(16).tolist()
        rgb = np.asarray(color, dtype=np.float32).reshape(3).clip(0, 1)
        instances.append([key, matrix, (rgb * 255).round().astype(int).tolist()])
    pose = {k: np.asarray(camera[k], dtype=float).reshape(3).tolist() for k in ("eye", "target", "up")}
    pose["fov"] = float(camera["fov"])
    return {"geometries": geometries, "instances": instances, "camera": pose}


def _soften(path, samples):
    """Small bilateral filter for low-sample previews on builds without OIDN."""
    with Image.open(path) as image:
        rgb = np.asarray(image.convert("RGB"))
    result = np.empty_like(rgb)
    height, width, _ = rgb.shape
    strength = 3.0 * (42 / (max(samples, 4) / 8) ** 0.5) ** 2
    source = np.pad(rgb, [(1, 1), (1, 1), (0, 0)], mode="edge")
    for y in range(0, height, 128):
        block = source[y : y + 130].astype(np.float32)
        center = block[1:-1, 1:-1]
        sums = center.copy()
        weights = np.ones((*center.shape[:2], 1), dtype=np.float32)
        for i, j in ((0, 0), (0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 1), (2, 2)):
            pixel = block[i : i + len(center), j : j + width]
            delta = np.sum((pixel - center) ** 2, axis=-1, keepdims=True)
            weight = (1 if 1 in (i, j) else 0.78) / (1 + delta / strength) ** 2
            sums += pixel * weight
            weights += weight
        result[y : y + 128] = np.rint(sums / weights).clip(0, 255)
    Image.fromarray(result).save(path, compress_level=2)


@contextmanager
def _session(folder, width, height, samples, save_blend):
    executable = shutil.which(os.environ.get("ASTRA_BLENDER", "blender"))
    if not executable:
        raise RuntimeError("Install Blender 4.3+ or set ASTRA_BLENDER to its executable path.")
    if min(int(width), int(height), int(samples)) < 1:
        raise ValueError("Positive dimensions and sample count required")
    script = Path(__file__).with_name("blender_worker.py")
    command = [
        executable,
        "--background",
        "--factory-startup",
        "--disable-autoexec",
        "--python-exit-code",
        "7",
        "--python",
        str(script.resolve()),
        "--",
        str(folder),
        str(int(width)),
        str(int(height)),
        str(int(samples)),
        str(int(save_blend)),
    ]
    proc = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    known: set[str] = set()
    log = deque(maxlen=15)

    smooth = False

    def render(mesh, camera):
        nonlocal smooth
        data = _packet(mesh, camera, known)
        try:
            proc.stdin.write(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n")
            proc.stdin.flush()
        except BrokenPipeError:
            pass  # Read Blender's diagnostics below.
        for line in proc.stdout:
            if line.strip() == "ASTRA_NO_OIDN":
                smooth = samples <= 24
            if line.strip() == "ASTRA_RENDER_OK":
                if smooth:
                    _soften(folder / "frame.png", samples)
                return folder / "frame.png"
            log.append(line[-500:])
        raise RuntimeError("Blender failed before completing the frame.\n" + "".join(log))

    try:
        yield render
    finally:
        try:
            proc.stdin.close()
        except BrokenPipeError:
            pass
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        proc.stdout.close()


def render_blender(
    mesh,
    camera,
    output: Path,
    width: int = 720,
    height: int = 720,
    samples: int = 8,
    save_blend: bool = False,
) -> Path:
    """Write a beauty still as PNG and optionally a portable editable .blend."""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="astra-cycles-") as name:
        folder = Path(name)
        with _session(folder, width, height, samples, save_blend) as render:
            source = render(mesh, camera)
            shutil.copyfile(source, output)
            if save_blend:
                shutil.copyfile(folder / "scene.blend", output.with_suffix(".blend"))
    return output


def blender_frames(frames, width: int, height: int, samples: int = 8):
    """Yield PIL RGB images in input order from an iterable of (mesh, camera) pairs."""
    with TemporaryDirectory(prefix="astra-cycles-") as name:
        with _session(Path(name), width, height, samples, False) as render:
            for mesh, camera in frames:
                with Image.open(render(mesh, camera)) as image:
                    rgb = image.convert("RGB")
                yield rgb
