"""Sunlit spring meadow for the side view of the burrow.

The cut runs along z=.68. The first half metre on either side of the actors
is kept low, with clover on the stage and taller flowers behind it.
"""

from collections import defaultdict
from functools import lru_cache
from math import cos, sin, tau
from random import Random

import numpy as np

from ..mesh import matrix

_UP = (0, 1, 0)
_LEAF = (-0.15, 0.48, 1)
_GRASS = ("#387f39", "#629e2e", "#84b92e", "#a6ce38", "#cae455")
_DARK = ("#195b43", "#286e3e", "#47883b", "#61a533", "#8fc831")
_LIGHT = ("#418d43", "#69a938", "#88be35", "#9ecc39", "#c4dd47")


class _Garden:
    """Accumulate independent triangles in a few reusable wind and pigment layers."""

    def __init__(self):
        self.rng = Random(3901)
        self.layers = defaultdict(list)
        self.wind = 0

    def face(self, col, a, b, c, d=None, n=_LEAF):
        layer = self.layers[self.wind, col]
        a, b, c = a + n, b + n, c + n
        layer.extend((a, b, c))
        if d is not None:
            layer.extend((a, c, d + n))

    def patch(self, col, pos, rx, ry, angle=0, slope=0, n=7):
        """A rounded brush stroke, inclined from a vertical to a horizontal plane."""
        x, y, z = pos
        u, v = cos(angle), sin(angle)
        h, k = cos(slope), sin(slope)
        points = []
        for i in range(n):
            t = tau * i / n
            a, b = rx * cos(t), ry * sin(t)
            r = a * v + b * u
            points.append((x + a * u - b * v, y + r * h, z - r * k))
        normal = (0, k, h + .21)
        for i in range(2, n):
            self.face(col, points[0], points[i - 1], points[i], n=normal)

    def mound(self, col, pos, rx, ry, rz, n=10, rough=.09):
        """Lobed volume with a softer normal field than its leafy silhouette."""
        x, y, z = pos
        ring = []
        for i in range(n):
            a = tau * i / n
            u, v = cos(a), sin(a)
            r = self.rng.uniform(1 - rough, 1 + rough)
            ring.append((
                (x + u * r * rx, y + v * r * ry, z, .62 * u, .64 * v + .25, .76),
                (x + .68 * u * rx, y + .68 * v * ry, z + .74 * r * rz,
                 .35 * u, .41 * v + .31, .86),
            ))
        top = (x, y, z + rz, 0, .38, 1)
        back = (x, y, z - rz, 0, .38, -1)
        layer = self.layers[self.wind, col]
        for i, (a, b) in enumerate(ring):
            c, d = ring[i - 1]
            layer.extend((c, a, b, c, b, d, d, b, top, c, back, a))

    def shoot(self, col, x, y, z, dx, dy, dz, w, bend=0):
        """Tapered curved blade along a three-point spine."""
        x1, y1, z1 = x + dx * .37 + bend, y + dy * .62, z + dz * .44
        a = (x - .61 * w, y, z)
        b = (x + .61 * w, y, z)
        c, d = (x1 + w, y1, z1), (x1 - w, y1, z1)
        self.face(col, a, b, c, d)
        self.face(col, d, c, (x + dx, y + dy, z + dz), n=(-.22, .81, 1))

    def stem(self, col, pos, end, w):
        x, y, z = pos
        u, v, k = end
        self.face(col, (x - w, y, z), (x + w, y, z),
                  (u + .75 * w, v, k), (u - .75 * w, v, k))


def _turf(g):
    rng = g.rng
    u = rng.uniform
    lip = .68
    g.face("#98c83f", (-10, 0, lip), (10, 0, lip), (10, 0, -9), (-10, 0, -9), n=_UP)
    # Flecks in the turf, flush enough to disappear at the eye-level horizon.
    for i in range(310):
        x, z = u(-5, 5), u(-1.8, .54)
        r = u(.025, .22)
        g.patch(rng.choice(("#a8d548", "#b6d94c", "#90c333", "#7cb534")),
                (x, .001 + .0002 * i % .0016, z), r, r * u(.12, .44),
                u(-.21, .21), tau / 4)
    y = -.08
    for i in range(400):
        x, y1 = i * .05 - 10, u(-.09, -.053)
        g.face("#548932", (x, y, lip), (x + .05, y1, lip),
               (x + .05, 0, lip), (x, 0, lip))
        y = y1
        # A fold of turf over the exposed section, with torn downward tips.
        for j in range(3):
            a, w = x + u(0, .05), u(.013, .057)
            h = u(.027, .093)
            g.face(rng.choice(_GRASS[1:4]), (a - w, .002, lip),
                   (a + u(-.048, .048), -h, lip + .003 + j * .001),
                   (a + w, .002, lip))
    # Low, sunlit margin, leaving the paws visible.
    for i in range(440):
        x, z = u(-5.6, 5.6), u(.535, .671)
        h = u(.018, .078) * (1 + .24 * sin(7 * x))
        for j in (-1, 0, 1):
            g.shoot(rng.choice(_GRASS[1:]), x, -.003, z, (j + .25) * h * u(.36, .93),
                    h * u(.48, 1.2), u(-.012, .008), h * .18)
    for i in range(130):
        x, z = u(-4.6, 4.6), u(-.55, .45)
        if i % 5 == 0:
            r = u(.013, .039)
            g.mound(rng.choice(("#c3b16e", "#d4c588", "#a29466")),
                    (x, .002, z), r, .54 * r, .65 * r, 6)
        elif i % 4 == 0:
            r = u(.009, .021)
            for j in range(3):
                a = j * tau / 3 + i
                g.patch(rng.choice(("#63a531", "#308443", "#77b637")),
                        (x + r * cos(a), r * (1.24 + .56 * sin(a)), z - r * sin(a)),
                        r, r * .94, a, 1.01)
        else:
            for j in (-1, 0, 1):
                g.shoot(rng.choice(_GRASS[1:]), x, -.002, z, j * u(.009, .041),
                        u(.019, .051), u(-.01, .01), u(.003, .008))


def _wild_grass(g):
    rng = g.rng
    u = rng.uniform
    for i in range(1290):
        x, z = u(-5.6, 5.6), -.66 - 3.1 * rng.random() ** 1.8
        g.wind = 1 + round(x + z * .38 + u(-.67, .67)) % 6
        fullness = min(1, (-z - .4) * .88)
        h = u(.13, .47) * fullness * (1 + .18 * cos(x * 4 + z))
        w = u(.008, .024) + .039 * h
        shade = rng.randrange(3)
        for j in range(-2, 3):
            dx = h * (.26 * j + u(-.24, .3))
            g.shoot(rng.choice(_GRASS[shade:shade + 3]), x + .015 * j, -.006, z,
                    dx, h * u(.58, 1.25), u(-.078, .078), w, -.08 * dx)
        if i % 11 == 0:
            # Bent stems and golden awns.
            x1, y1 = x + .39 * h, h * 1.64
            g.stem("#98ad35", (x, 0, z), (x1, y1, z), .0045)
            for j in range(7):
                q = j / 7
                g.shoot("#f7d458" if j % 2 else "#eaba42",
                        x1 + h * .18 * q, y1 + h * .37 * q, z,
                        h * (.16 if j % 2 else -.05), .14 * h, 0, .034 * h)
    g.wind = 0


def _flower(g, x, z, h, kind):
    u = g.rng.uniform
    dx = u(-.28, .28) * h
    tip = (x + dx, h, z)
    g.stem("#477d28", (x, 0, z), tip, .006)
    for j in range(3):
        q = .16 + .19 * j
        g.shoot("#46932e" if j % 2 else "#67aa29", x + dx * q, h * q, z,
                h * (.24 if j % 2 else -.24), .17 * h, -.021, h * .045)
    x += dx
    if kind == "spike":
        for j in range(14):
            q = j / 14
            a = 2.4 * j
            size = (1 - .6 * q) * h
            c = ("#7442c7", "#a36aeb", "#b182ef", "#dda3fa")[j // 4]
            g.patch(c, (x + dx * .39 * q + .041 * size * cos(a), h * (1 + .38 * q),
                        z + .039 * size * sin(a)), .048 * size, .037 * size, cos(a) * .77)
        return

    poppy = kind == "poppy"
    r = u(.052, .081) if poppy else u(.033, .061)
    tilt, start = u(.12, .87), u(0, tau)
    count = 5 if poppy else 8
    # Overlapping petals on an inclined disc. Move the whorl just above them.
    for j in range(count):
        a = start + j * tau / count
        c = ("#ec3725", "#ff5131", "#e5262b")[j % 3] if poppy else "#fffce6"
        q = r * (.48 if poppy else .62)
        g.patch(c, (x + q * cos(a), h + q * sin(a) * cos(tilt),
                    z - q * sin(a) * sin(tilt) + j * .0009),
                .55 * r, (.51 if poppy else .216) * r, a, tilt, 8 if poppy else 6)
    g.patch("#542638" if poppy else "#ffb600",
            (x, h + .013 * sin(tilt), z + .013 * cos(tilt)), .37 * r, .35 * r, 0, tilt, 9)


def _flowers(g):
    u = g.rng.uniform
    # Irregular drifts of each species leave pockets of green between them.
    for kind, positions, height in (
        ("spike", (-4.3, -3.3, -2, -1.03, .66, 1.81, 3.11, 4.16), .63),
        ("poppy", (-3.83, -2.7, -1.56, -.74, .38, 1.15, 2.3, 2.81, 3.65), .49),
        ("daisy", (-4.1, -3, -2.21, -1.28, -.48, .07, .94, 1.57, 2.08, 3.33, 4.45), .35),
    ):
        for cx in positions:
            cz = u(-2, -1.15) if kind == "spike" else u(-1.42, -.87)
            for j in range(7 if kind == "daisy" else 3):
                x, z = cx + u(-.21, .21), cz + u(-.21, .21)
                g.wind = 1 + round(x + z * .38) % 6
                _flower(g, x, z, height * u(.79, 1.28), kind)
    g.wind = 0


def _branch(g, a, b, r, s):
    x, y, z = a
    u, v, w = b
    # Bark facets and one sunlit stripe. The cross-sections follow the branch.
    angle = np.arctan2(x - u, v - y)
    ring = []
    for i in range(8):
        t = i * tau / 8
        nx, ny, nz = cos(t) * cos(angle), cos(t) * sin(angle), sin(t)
        ring.append(((x + r * nx, y + r * ny, z + r * nz),
                     (u + s * nx, v + s * ny, w + s * nz)))
    for i, (p, q) in enumerate(ring):
        m, n = ring[i - 1]
        g.face(("#684330", "#75492e", "#966036", "#b97e44")[i % 4], m, n, q, p)


def _bouquet(g, pos, r, palette):
    """Build up foliage from a dark interior to a broken sunlit fringe."""
    x, y, z = pos
    u = g.rng.uniform
    g.mound(palette[0], pos, r, .73 * r, .63 * r, 13)
    for i in range(12):
        t = 2.4 * i
        a = .77 * cos(t) * u(.63, 1.07)
        b = .56 * sin(t) * u(.67, 1.18)
        d = .49 - .24 * (a * a + b * b)
        q = u(.28, .51)
        shade = min(3, max(0, round(1.58 + b * 2 - a + u(-.62, .62))))
        g.mound(palette[shade], (x + a * r, y + b * r, z + d * r),
                q * r, .75 * q * r, q * r * .81, 10, .16)
        for j in range(7):
            c, e = u(-.89, .34), u(.09, .75)
            p = (x + (a + c * q) * r, y + (b + e * q) * r, z + (d + .87 * q) * r)
            g.patch(palette[shade + 1], p, q * r * u(.12, .36),
                    .11 * q * r, u(-.6, .74), .41, 5)


def _tree(g, x, z, scale, sign):
    def p(a, b, c=0):
        return (x + a * scale * sign, b * scale, z + c * scale)

    def limb(a, b, r, s):
        _branch(g, p(*a), p(*b), r * scale, s * scale)

    trunk = [(0, -.08), (-.12, .32), (-.19, .94), (-.09, 1.69),
             (.23, 2.29), (.28, 2.91), (.47, 3.58)]
    width = [.42, .26, .216, .184, .142, .073, .03]
    for i in range(6):
        limb(trunk[i], trunk[i + 1], width[i], width[i + 1])
    for i, (root, a, b, c, r) in enumerate((
        (2, (-.54, 1.76), (-1.11, 2.18), (-1.67, 2.75), .85),
        (3, (-.48, 2.46), (-.74, 3.04), (-1.11, 3.55), .92),
        (4, (.06, 2.89), (-.1, 3.54), (-.35, 4.13), 1.08),
        (5, (.85, 3.37), (1.02, 3.72), (1.21, 4.02), .92),
        (4, (.7, 2.55), (1.24, 2.69), (1.7, 3.19), .89),
        (3, (.41, 1.98), (1.04, 2.18), (1.31, 2.55), .63),
    )):
        limb(trunk[root], a, .12, .078)
        limb(a, b, .085, .051)
        limb(b, c, .054, .02)
        offshoot = (b[0] - .35, b[1] + .51, .19)
        limb(b, offshoot, .037, .012)
        _bouquet(g, p(*offshoot), .62 * r * scale, _DARK)
        _bouquet(g, p(*c), r * scale, _LIGHT if i in (1, 2, 3) else _DARK)
    _bouquet(g, p(.29, 3.57, .62), 1.13 * scale, _LIGHT)


def _distance(g):
    u = g.rng.uniform
    # Soft, overlapping ridges with a low saddle through the centre.
    for i, (z, h, amp, width, color) in enumerate((
        (-27, 4.28, 1.11, 4.4, "#8dc9cd"),
        (-20, 3.18, .85, 3.1, "#76c1ab"),
        (-15, 2.12, .66, 3.2, "#62b693"),
        (-11, 1.44, .51, 2.4, "#86c765"),
        (-8, .84, .39, 1.7, "#9acb45"),
        (-5, .34, .21, 1.6, "#b5d64d"),
    )):
        def ridge(x):
            t = x / width + 2.09 * i
            return h + amp * (.76 * cos(t) + .46 * sin(1.7 * t + .86) + .11 * sin(4.2 * t))

        for j in range(220):
            x = .2 * j - 22
            y, v = ridge(x), ridge(x + .2)
            g.face(color, (x, -.1, z), (x + .2, -.1, z), (x + .2, v, z), (x, y, z))
            if 1 <= i <= 3 and abs(x) < 13:
                r = u(.07, .24) * (1 - .48 * sin(x * 2))
                g.patch(color, (x, y - .03, z - .04), r, r * u(.63, 1.86))
            if 3 <= i <= 5 and abs(x) < 9:
                for k in range(2):
                    c = ("#aed759", "#b9d946", "#d4df56")[i - 3]
                    g.patch(c, (x, y - u(.094, .46), z + u(.01, .08)),
                            u(.046, .36), u(.009, .028), u(-.09, .09))
        if i == 3:
            for x in (-8, -6.65, -4.2, -3.8, -1.43, -1.18, 2.2, 4.67, 5.14, 7.5):
                y, r = ridge(x), u(.43, 1.17)
                g.mound("#4b9f6b", (x, y + r * .36, z - .3), r * .23, r * .66, .22)
    for i in range(160):
        x, z = u(-6, 6), u(-4.82, -3.63)
        g.patch(g.rng.choice(("#fffacd", "#ffbf26", "#ff8860")),
                (x, u(.15, .39), z), u(.011, .042), .018)
    for x, z, h, s in ((-2.71, -4.53, 1.02, 1), (2.52, -4.1, .85, -1),
                       (-5.18, -6.22, .78, -1), (5.46, -6.23, 1.03, 1)):
        _tree(g, x, z, h, s)
    for i in range(15):
        x = (-1 if i % 2 else 1) * u(1.38, 6)
        _bouquet(g, (x, u(.16, .51), u(-4.31, -3.31)), u(.44, .91), _DARK if i % 2 else _LIGHT)


def _sky(g):
    g.wind = -1
    u = g.rng.uniform
    for x, y, r in ((-6, 8.2, 2.22), (-2.5, 5.2, 1.12), (3.72, 6.16, 1.84),
                    (1.2, 9, .92), (7, 10.4, 1.83), (-10, 4.9, 1.94), (10, 5, 1.08)):
        g.patch("#efeee0", (x, y, -24.6), 1.84 * r, .24 * r, n=18)
        for i in range(9):
            a = (i - 4) * .31
            s = r * u(.45, 1.03) * (1 - .36 * abs(a))
            g.mound("#fffcdf", (x + a * r, y + .51 * s, -24 + u(-.2, .2)),
                    .84 * s, .69 * s, .47 * s, 12, .048)
        for i in range(4):
            g.patch("#fffce7", (x + u(-2.1, 2.1) * r, y - u(.08, .36) * r, -23.13),
                    u(.18, .84) * r, .027 * r, n=9)


@lru_cache(maxsize=1)
def _layers():
    g = _Garden()
    _turf(g)
    _wild_grass(g)
    _flowers(g)
    _distance(g)
    _sky(g)
    return tuple((w, c, np.array(data, np.float32)) for (w, c), data in g.layers.items())


def build(m, t):
    """Add the meadow. Wind is an analytic shear, pinning every root at y=0."""
    transforms = {0: matrix((0, 0, 0)), -1: matrix((1.12 * sin(.073 * t), 0, 0))}
    for i in range(6):
        mat = matrix((0, 0, 0))
        a = tau * i / 6
        mat[0, 1] = .063 * sin(2.08 * t - a) + .034 * sin(3.4 * t + a)
        transforms[i + 1] = mat
    for wave, color, data in _layers():
        m._add(f"meadow:{wave}:{color}", data, transforms[wave], color)
