"""Tiny instanced scene graph. Right handed, +Y up, rotations in radians, sRGB."""

from contextlib import contextmanager
from functools import lru_cache
from math import cos, sin, tau
import numpy as np


@lru_cache(4096)
def rgb(s):
    if isinstance(s, str):
        data = bytes.fromhex(s.lstrip("#"))
        if len(data) != 3:
            raise ValueError(f"Use #rrggbb: {s}")
        return np.array(list(data), np.float32) / 255.0
    return np.asarray(s, np.float32)


def matrix(pos, rot=(0, 0, 0), scale=1):
    x, y, z = rot
    a, b, c, d, e, f = cos(x), sin(x), cos(y), sin(y), cos(z), sin(z)
    sx, sy, sz = (scale,) * 3 if np.isscalar(scale) else scale
    return np.array(
        (
            (e * c * sx, (e * d * b - f * a) * sy, (e * d * a + f * b) * sz, pos[0]),
            (f * c * sx, (f * d * b + e * a) * sy, (f * d * a - e * b) * sz, pos[1]),
            (-d * sx, c * b * sy, c * a * sz, pos[2]),
            (0, 0, 0, 1),
        ),
        np.float32,
    )


@lru_cache(512)
def geometry(kind, n=0, k=0):
    data = []

    def quad(a, b, c, d):
        data.extend((a, b, c, a, c, d))

    def v(pt, no):
        return (*pt, *no)

    if kind == "box":
        for j in range(3):
            for sign in (-1, 1):
                norm = np.eye(3)[j] * sign
                u = np.roll(norm, 1)
                w = np.cross(norm, u)
                quad(
                    *(
                        v((norm + s * u + t * w) * 0.5, norm)
                        for s, t in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                    )
                )
    elif kind == "cyl":
        for i in range(n):

            def point(p, up, cap=False):
                r = k if up else 1
                x, z = cos(p), sin(p)
                no = (0, 1 if up else -1, 0) if cap else (x, 1 - k, z)
                return v((r * x, int(up) - 0.5, r * z), no)

            a, b = i * tau / n, (i + 1) * tau / n
            quad(point(a, False), point(a, True), point(b, True), point(b, False))
            data.extend(
                (point(a, False, True), point(b, False, True), (0, -0.5, 0, 0, -1, 0))
            )
            if k:
                data.extend(
                    (point(b, True, True), point(a, True, True), (0, 0.5, 0, 0, 1, 0))
                )
    else:
        lat = max(4, n // 2) if kind == "ball" else 8

        def get(i, j):
            a = i * tau / n
            b = (j / lat - 0.5) * tau * 0.5 if kind == "ball" else j * tau / lat
            x, y, z = cos(a) * cos(b), sin(b), sin(a) * cos(b)
            pt = (
                (x, y, z) if kind == "ball" else (cos(a) + k * x, k * y, sin(a) + k * z)
            )
            return v(pt, (x, y, z))

        for i in range(n):
            for j in range(lat):
                quad(get(i, j), get(i, j + 1), get(i + 1, j + 1), get(i + 1, j))
    return np.array(data, np.float32)


class Mesh:
    def __init__(self):
        self.batches = []
        self.parent = None

    @contextmanager
    def group(self, pos=(0, 0, 0), rot=(0, 0, 0), scale=1):
        before = self.parent
        mat = matrix(pos, rot, scale)
        self.parent = mat if before is None else before @ mat
        try:
            yield self
        finally:
            self.parent = before

    def _add(self, key, vertices, mat, color):
        if self.parent is not None:
            mat = self.parent @ mat
        self.batches.append(
            (key, vertices, mat, rgb(color if isinstance(color, str) else tuple(color)))
        )

    def box(self, pos, size, color, rot=(0, 0, 0)):
        self._add("box", geometry("box"), matrix(pos, rot, size), color)

    def ball(self, pos, r, color, rot=(0, 0, 0), n=12):
        self._add(f"ball{n}", geometry("ball", n), matrix(pos, rot, r), color)

    def cyl(self, pos, r, h, color, rot=(0, 0, 0), top=None, n=16):
        ratio = round(top / r, 4) if top is not None and r else 1
        self._add(
            f"cyl{n}:{ratio}",
            geometry("cyl", n, ratio),
            matrix(pos, rot, (r, h, r)),
            color,
        )

    def ring(self, pos, r, tube, color, rot=(0, 0, 0), n=24):
        ratio = round(tube / max(1e-7, r), 4)
        self._add(
            f"ring{n}:{ratio}", geometry("ring", n, ratio), matrix(pos, rot, r), color
        )

    def rod(self, a, b, r, color, n=8):
        x, y, z = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        h = (x * x + y * y + z * z) ** 0.5
        if h < 1e-8:
            return
        from math import atan2

        self.cyl(
            ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2),
            r,
            h,
            color,
            (atan2((x * x + z * z) ** 0.5, y), atan2(x, z), 0),
            n=n,
        )

    def tri(self, a, b, c, color):
        # One unit XY triangle with affine basis, even for moving cloth.
        a = np.asarray(a, dtype=np.float32)
        x, y = np.subtract(b, a), np.subtract(c, a)
        z = np.cross(x, y)
        if z @ z < 1e-15:
            return
        mat = np.eye(4, dtype=np.float32)
        mat[:3, :] = np.stack((x, y, z, a), axis=1)
        self._add("tri", TRI, mat, color)


TRI = np.array([(0, 0, 0, 0, 0, 1), (1, 0, 0, 0, 0, 1), (0, 1, 0, 0, 0, 1)], np.float32)
