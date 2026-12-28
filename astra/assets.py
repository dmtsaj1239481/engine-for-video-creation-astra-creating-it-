"""Data-only scene composition with bounded, allow-listed procedural assets."""

from __future__ import annotations

from math import atan2, hypot, isfinite, sin
import re
from .worlds import actors, anatomy, city, factory, farm, kit, nature, space
from .worlds.props import PROPS

BASIC = ("box", "ball", "cylinder", "cone", "ring", "arrow")
TYPES = (
    *BASIC,
    *actors.WALK_SPEED,
    "pine",
    "linden",
    "cloud",
    "bird",
    "lodge",
    "gear",
    "carton",
    "robot",
    "tower",
    "car",
    "heart",
    "earth",
    "rocket",
    "plate",
    "egg",
    *PROPS,
)
VECTORS = ("pos", "to", "size", "rot", "spin")
MOTIONS = ("hold", "move", "walk", "pop", "drop", "bounce", "float", "rise")


def _number(x, low, high):
    return type(x) in (float, int) and isfinite(x) and low <= x <= high


def check(assets):
    if not isinstance(assets, list) or len(assets) > 128:
        raise ValueError("Provide at most 128 assets")
    for i, obj in enumerate(assets):
        if not isinstance(obj, dict) or obj.get("type") not in TYPES:
            raise ValueError(f"Asset {i} requires a supported type. Run astra catalog")
        unknown = set(obj) - {"type", "color", "motion", "start", "end", "duration", "scale", *VECTORS}
        if unknown:
            raise ValueError(f"Unexpected asset properties: {sorted(unknown)}")
        if obj.get("motion", "hold") not in MOTIONS:
            raise ValueError("Invalid motion")
        if not re.fullmatch("#[0-9a-fA-F]{6}", str(obj.get("color", "#ffeabb"))):
            raise ValueError("Use a #rrggbb color")
        for key in VECTORS:
            if key in obj:
                vec = obj[key]
                if (
                    not isinstance(vec, list)
                    or len(vec) != 3
                    or not all(_number(x, 0.001 if key == "size" else -100, 100) for x in vec)
                ):
                    raise ValueError(f"Asset {i}: {key} should be three finite numbers")
        for key, low, high in [
            ("start", 0, 86400),
            ("end", 0, 86400),
            ("duration", 0.001, 86400),
            ("scale", 0.001, 25),
        ]:
            if key in obj and not _number(obj[key], low, high):
                raise ValueError(f"Asset {i}: invalid {key}")
        if obj.get("end", 86401) <= obj.get("start", 0):
            raise ValueError("End must be after start")
        if obj.get("motion") == "walk" and (obj["type"] not in actors.WALK_SPEED or "to" not in obj):
            raise ValueError("Walking needs an actor and destination")
    return assets


def _prop(m, name, t, color, stride):
    if name in PROPS:
        PROPS[name](m, t)
    elif name in actors.WALK_SPEED:
        getattr(actors, name)(m, t, stride=stride)
    elif name == "box":
        m.box((0, 0.5, 0), (1, 1, 1), color)
    elif name == "ball":
        m.ball((0, 0.5, 0), 0.5, color, n=20)
    elif name in ("cylinder", "cone"):
        m.cyl((0, 0.5, 0), 0.5, 1, color, top=0 if name == "cone" else None, n=24)
    elif name == "ring":
        m.ring((0, 0.06, 0), 0.45, 0.06, color)
    elif name == "arrow":
        m.cyl((0, 0.34, 0), 0.064, 0.68, color)
        m.cyl((0, 0.84, 0), 0.175, 0.32, color, top=0)
    elif name == "plate":
        kit.plate(m, (0, 0, 0), 1, 0.19, color)
    elif name in ("pine", "linden", "cloud"):
        getattr(kit, name)(m, 0, 0, 0, 1.0)
    elif name == "bird":
        kit.bird(m, 0, 0, 0, t * 7)
    elif name == "lodge":
        nature.lodge(m, 0, 0, 0, t)
    elif name == "gear":
        factory.gear(m, (0, 0.6, 0), 0.55, 12, t, color)
    elif name == "carton":
        factory.carton(m, 0, 0, 0, True)
    elif name == "robot":
        with m.group((-0.65, 0, 1.02)):
            factory.arm(m, t)
    elif name == "car":
        city.sedan(m, 0, 0, 0, color)
    elif name == "tower":
        city.tower(m, 0, 0, 1.12, 1.0, 3.0, color, "#2b5072", True)
    elif name == "heart":
        with m.group((-0.074, -2.1, -0.866)):
            anatomy.heart(m, t)
    elif name == "earth":
        space.earth(m, t)
    elif name == "rocket":
        with m.group((-2.88, 0, -0.98)):
            space.rocket(m, t)
    elif name == "egg":
        farm.egg(m, (0, 0.14, 0))


def place(m, assets, t):
    for obj in assets:
        start = obj.get("start", 0)
        if not start <= t < obj.get("end", float("inf")):
            continue
        name = obj["type"]
        a = obj.get("pos", (0, 0, 0))
        b = obj.get("to", a)
        v = t - start
        dur = obj.get("duration", 1.0)
        u = min(1, v / dur)
        ease = u * u * (3 - 2 * u)
        effect = obj.get("motion", "hold")
        linear = effect in ("walk", "bounce", "move")
        x, y, z = (s + (e - s) * (u if linear else ease) for s, e in zip(a, b))
        rot = [k + v * w for k, w in zip(obj.get("rot", [0] * 3), obj.get("spin", [0] * 3))]
        scale = obj.get("scale", 1.0)
        stride = 0.0
        if effect == "pop":
            scale *= max(0.001, 1 + (u - 1) ** 2 * (2.7 * (u - 1) + 1.7))
        if effect == "rise":
            y -= scale * (1 - ease)
        if effect == "float":
            y += scale * 0.12 * sin(v * 2.5)
        if effect == "drop":
            y += scale * 3 * (1 - u * u)
        if effect == "bounce":
            # Three ballistic arcs with 0.55 restitution. Impacts land at the specified height.
            cycle = 1 + 0.55 + 0.55**2
            p = u * cycle
            for h in (1, 0.55, 0.55**2):
                if p <= h:
                    y += 4 * scale * (h - p) * p
                    break
                p -= h
        if effect == "walk":
            dx, dz = b[0] - a[0], b[2] - a[2]
            stride = min(1, hypot(dx, dz) / dur / actors.WALK_SPEED[name] / scale) if u < 1 else 0
            rot[1] += atan2(dx, dz)
        with m.group((x, y, z), rot, tuple(scale * j for j in obj.get("size", (1, 1, 1)))):
            _prop(m, name, v, obj.get("color", "#f3833d"), stride)
