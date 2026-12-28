"""Scene evaluation is stateless. Any frame can render independently."""

import importlib
import math
from functools import lru_cache
import numpy as np
from .director import ALL_WORLDS as WORLDS
from .mesh import Mesh, geometry


@lru_cache(None)
def load_world(name):
    if name not in WORLDS:
        raise ValueError(f"Unknown world: {name}")
    return importlib.import_module(f"astra.worlds.{name}")


def smooth(x):
    x = min(1.0, max(x, 0.0))
    return x * x * (3.0 - 2.0 * x)


def sample(board, t):
    shots = board["shots"]
    i = next((i for i, s in enumerate(shots) if t < s["end"]), len(shots) - 1)
    shot = shots[i]
    u = min(1, max(0, (t - shot["start"]) / (shot["end"] - shot["start"])))
    start = shots[i - 1]["progress"] if i else 0
    # Leave a short settle after each new part lands.
    p = start + (shot["progress"] - start) * smooth(u * 1.45)
    return shot, u, 1.0 if shot.get("preview_complete") is True else p


def camera_for(world, focus, move, u, style, aspect):
    target, r = load_world(world).FOCUS[focus]
    target = np.array(target, float)
    v = 0.24 * u + 0.76 * smooth(u)
    az = 0.29
    el = 0.53
    lens = 37.0
    zoom = 1.12 - 0.07 * v
    if move == "orbit":
        az = -0.24 + 0.76 * v
        el = 0.49 + 0.10 * v
        zoom = 1.03 + 0.11 * v
    if move == "overhead":
        el = 1.12 - 0.18 * v
        az = 0.16 + 0.15 * v
    if move == "track":
        az = 0.48 - 0.48 * v
        zoom = 1.04
    if move == "close":
        zoom = 1.06 - 0.15 * v
        az = 0.18 + 0.14 * v
    if move == "low":
        el = 0.29 + 0.08 * v
        az = 0.22 + 0.20 * v
    if world == "anatomy":
        el = 0.125
        az *= 0.47
    if style == "isometric":
        az = 0.72
        el = 0.61548
        lens = 8.0
    if style == "cinematic":
        lens = 30.0
    if focus != "wide" and aspect < 0.9:
        zoom *= 0.9
    if aspect > 1.4 and world != "anatomy":
        zoom *= 0.89
    # Keep the smaller screen dimension fixed, independent of the export shape.
    dist = r * zoom / math.tan(math.radians(lens / 2))
    fov = math.degrees(2 * math.atan(math.tan(math.radians(lens / 2)) / min(1.0, aspect)))
    offset = (math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el))
    target[1] -= r * 0.045
    return dict(
        eye=tuple(target + np.multiply(offset, dist)), target=tuple(target), fov=fov, up=(0, 1, 0)
    )


@lru_cache(None)
def block_ball():
    # Merge the interior along z, so a stepped voxel sphere costs just one draw.
    cube = geometry("box")
    out = []
    for x in range(-3, 4):
        for y in range(-3, 4):
            if x * x + y * y > 11:
                continue
            z = int(math.sqrt(11 - x * x - y * y))
            a = cube.copy()
            a[:, :3] = (a[:, :3] * [1, 1, 2 * z + 1] + [x, y, 0]) / 3.5
            out.append(a)
    return np.concatenate(out)


def evaluate(world, t, p, focus, camera, u, style, aspect, extras=None):
    m = Mesh()
    m.look = style
    load_world(world).build(m, t, p, focus)
    if extras:
        from .assets import place

        place(m, extras, t)
    if style == "voxel":
        m.batches = [
            ("steps", block_ball(), mat, c)
            if k.startswith("ball") and np.max(np.abs(mat[:3, :3])) > 0.22
            else (k, g, mat, c)
            for k, g, mat, c in m.batches
        ]
    return m, camera_for(world, focus, camera, u, style, aspect)


def scene_at(board, t, style, aspect):
    shot, u, p = sample(board, t)
    return evaluate(
        board["world"], t, p, shot["focus"], shot["camera"], u, style, aspect, board.get("assets")
    )
