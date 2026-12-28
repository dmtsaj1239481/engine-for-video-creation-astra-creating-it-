"""Alpine pocket valley with an animated creek and a two-tier cedar lodge."""

from math import cos, pi, sin
from random import Random
from .kit import bird, cloud, pine

FOCUS = {
    "wide": ((0, 1.68, 0), 5.53),
    "river": ((-0.34, 0.10, 1.71), 2.29),
    "trees": ((-2.73, 1.17, 0.17), 1.87),
    "waterfall": ((-0.68, 1.54, -1.38), 2.07),
    "cabin": ((2.08, 1.22, 0.54), 1.88),
}

FOAM = "#dafff7"
STONE = ("#697680", "#536273", "#899098", "#978d7f")
WATER = ("#22bbcc", "#38d8d3", "#31c3d4", "#2ab7c4")
TIMBER = "#985439"
CREAM = "#ffedbc"


def course(z):
    return -0.55 + 0.52 * sin(z * 1.29 + 0.27), 0.72 + 0.21 * cos(z * 1.48 + 1.8)


def stream(m, t):
    m.box((0, -0.51, 0), (8.2, 0.66, 6.4), "#6d5244")
    m.box((0, -0.855, 0), (8.05, 0.14, 6.26), "#473944")
    m.box((0, -0.11, 0), (8.21, 0.19, 6.41), "#138994")

    def quad(a, b, c, d, col):
        m.tri(a, b, c, col)
        m.tri(a, c, d, col)

    def bank(z, side):
        x, r = course(z)
        edge = x + side * r
        return [
            (edge - 0.08 * side, -0.025, z),
            (edge + 0.08 * side, 0.137, z),
            (edge + 0.25 * side, 0.208, z),
            (4.1 * side, 0.208, z),
            (4.1 * side, -0.20, z),
        ]

    for j in range(18):
        z0, z1 = [-3.2 + 6.4 * k / 18 for k in (j, j + 1)]
        for side in (-1, 1):
            a, b = bank(z0, side), bank(z1, side)
            material = ("#d2b881", "#bdce68", "#9cbb58", "#8e694b")
            for k, color in enumerate(material):
                quad(a[k], b[k], b[k + 1], a[k + 1], color)
            if j in (0, 17):
                row = a if j == 0 else b
                q = (row[0][0], -0.2, row[0][2])
                for k in range(4):
                    m.tri(q, row[k], row[k + 1], "#8e694b")
        x0, w0 = course(z0)
        x1, w1 = course(z1)
        quad((x0 - w0, 0, z0), (x1 - w1, 0, z1), (x1 + w1, 0, z1), (x0 + w0, 0, z0), WATER[j % 4])
    for j in range(26):
        z = -1.58 + (j * 0.211 + 1.53 * t) % 4.66
        x, r = course(z)
        x += 0.73 * r * sin(7.8 * j)
        m.ball(
            (x, 0.012, z),
            (0.022, 0.013, 0.11 + 0.05 * sin(j)),
            FOAM,
            (0, 0.65 * cos(z * 1.29 + 0.27), 0),
            n=5,
        )


def cataract(m, t):
    # Short parabolic jets fall over the ledge and split into spray.
    x = course(-1.54)[0]
    m.box((x, 1.47, -2.52), (1.96, 2.72, 1.33), STONE[1])
    m.box((x, 2.865, -2.57), (1.42, 0.13, 1.24), WATER[0])
    for j in range(7):
        xj = x + 0.176 * (j - 3)

        def jet(a):
            return xj, 2.9 - 2.87 * a * a, -2.05 + 0.81 * a + 0.066 * sin(1.6 * j) * a

        for i in range(3):
            a, b = jet(i / 3), jet((i + 1) / 3)
            m.rod(a, b, 0.13, WATER[j % 4], n=7)
            if i:
                m.ball(a, 0.13, WATER[j % 4], n=8)
        a = (0.751 * t + j * 0.391) % 1
        x0, y0, z0 = jet(a)
        m.ball((x0, y0, z0 + 0.115), (0.035, 0.078 + 0.22 * a, 0.027), FOAM, n=6)
        m.ball(
            (xj, 0.063, -1.27 + 0.061 * cos(j + t)),
            (0.206, 0.15 + 0.04 * sin(t * 6 + j), 0.21),
            FOAM,
            n=7,
        )
    for j in range(24):
        a = (t * 1.89 + j * 0.382) % 1
        m.ball(
            (x + 0.49 * sin(2.7 * j) + a * 0.345 * cos(j), 0.11 + 1.41 * a * (1 - a), -1.26 + 0.54 * a),
            0.019 + 0.033 * (1 - a),
            FOAM,
            n=5,
        )
    for j in range(3):
        a = (j / 3 + t * 0.92) % 1
        m.ring((x, 0.02, -1.16), 0.15 + 0.54 * a, (0.15 + 0.54 * a) * 0.029, FOAM, n=19)


def lodge(m, x, y, z, t):
    with m.group((x, y, z), (0, -0.16, 0)):
        m.box((0, 0.115, 0), (2.09, 0.23, 1.57), STONE[1])
        m.box((0, 0.712, 0), (1.87, 1.06, 1.42), TIMBER)
        for j in range(7):
            m.box((0, 0.30 + j * 0.149, 0), (1.90, 0.034, 1.445), "#6d392a")
        for side in (-1, 1):
            for end in (-1, 1):
                m.box((side * 0.893, 0.73, end * 0.682), (0.121, 1.115, 0.116), "#5a3034")
            m.tri((-1, 1.238, side * 0.705), (1, 1.238, side * 0.705), (0, 2.028, side * 0.705), TIMBER)
            m.box((side * 0.53, 1.61, 0), (1.446, 0.114, 1.93), "#a3352e", (0, 0, -side * 0.672))
            for j in (-0.92, -0.6, -0.3, 0, 0.3, 0.6, 0.92):
                m.box((side * 0.571, 1.654, j), (1.458, 0.068, 0.048), "#e26235", (0, 0, -side * 0.672))
            for j in (-1, 1):
                m.rod((side * 1.11, 1.155, j * 0.954), (0, 2.052, j * 0.954), 0.057, CREAM)
            m.box((side * 0.576, 0.817, 0.766), (0.385, 0.41, 0.074), CREAM)
            m.box((side * 0.576, 0.817, 0.806), (0.324, 0.34, 0.022), "#ffba3b")
            m.box((side * 0.576, 0.817, 0.827), (0.029, 0.35, 0.02), TIMBER)
            m.box((side * 0.576, 0.817, 0.827), (0.33, 0.025, 0.02), TIMBER)
        m.box((0, 0.685, 0.77), (0.444, 0.96, 0.101), "#532638")
        m.box((0, 0.667, 0.822), (0.341, 0.884, 0.038), "#2f7470")
        m.ball((0.112, 0.677, 0.871), 0.034, "#ffc338")
        m.cyl((0, 1.516, 0.723), 0.184, 0.051, CREAM, (pi / 2, 0, 0))
        m.cyl((0, 1.516, 0.752), 0.126, 0.031, "#ffb643", (pi / 2, 0, 0))
        m.box((0, 0.213, 0.976), (1, 0.17, 0.38), TIMBER)
        m.box((0.63, 1.79, -0.28), (0.28, 1.11, 0.296), STONE[0])
        m.box((0.63, 2.33, -0.28), (0.39, 0.11, 0.398), STONE[1])
        for j in range(5):
            a = (t * 0.32 + j * 0.2) % 1
            m.ball(
                (0.63 + 0.62 * a * a + 0.06 * sin(8 * a), 2.46 + 1.07 * a, -0.28),
                0.065 + 0.108 * sin(a * pi),
                "#ebe4d6",
                n=7,
            )


def build(m, t, p, focus):
    rng = Random(721)
    stream(m, t)
    for i, (x, w, h) in enumerate(
        (
            (-3.23, 1.16, 3.68),
            (-2.18, 1.3, 4.54),
            (0.49, 1.55, 4.02),
            (1.85, 1.44, 4.68),
            (3.14, 1.21, 3.38),
        )
    ):
        kw = dict(rot=(0, 0.43 * i, 0), top=0, n=6)
        m.cyl((x, h * 0.5, -2.74), w, h, STONE[i % 4], **kw)
        m.cyl((x, h * 0.887, -2.74), w * 0.241, 0.252 * h, FOAM, **kw)
    for i in range(18):
        x = -3.86 + i * 0.45
        if abs(x + 1.08) < 0.45:
            continue
        h = 1.82 + 0.66 * sin(i * 0.867) + 0.26 * rng.random()
        m.cyl((x, h / 2, -2.43), 0.67, h, STONE[i % 4], (0, i * 0.81, 0), top=0.39, n=6)
        m.cyl((x, h + 0.03, -2.43), 0.385, 0.077, "#699445", (0, i * 0.81, 0), top=0.367, n=6)
    cataract(m, t)
    for i in range(27):
        z = rng.uniform(-1.1, 3.1)
        x, r = course(z)
        x += (1 if i % 2 else -1) * (r + rng.uniform(-0.12, 0.19))
        h = rng.uniform(0.065, 0.22)
        m.ball((x, 0.132, z), (h * 1.35, h, h * 1.19), STONE[i % 4], (0, i, 0), n=6)
    for i, (x, z, h) in enumerate(
        (
            (-3.45, -1.33, 2.79),
            (-2.69, -1.04, 2.17),
            (-3.61, 0.04, 1.64),
            (-2.72, 0.457, 2.07),
            (-3.35, 1.47, 1.61),
            (-1.81, 0.62, 1.24),
            (3.54, -1.52, 2.77),
            (2.69, -1.28, 2.27),
            (1.51, -1.34, 2.78),
            (0.48, -1.62, 2.05),
            (3.58, 0.76, 1.81),
            (0.39, -0.69, 1.38),
            (3.47, 2.28, 1.34),
            (-3.64, 2.45, 0.93),
            (-2.35, 2.27, 0.91),
        )
    ):
        pine(m, x, 0.208, z, h, i)
    lodge(m, 2.001, 0.205, 0.187, t)
    for i in range(7):
        m.ball(
            (2 - 0.026 * i * i, 0.216, 1.441 + 0.24 * i),
            (0.23, 0.044, 0.125),
            "#ebc087",
            (0, -0.11 * i, 0),
            n=7,
        )
    for i in range(43):
        x, z = rng.uniform(-3.94, 3.92), rng.uniform(-1.89, 3.12)
        xc, w = course(z)
        if abs(x - xc) < w + 0.33 or (x > 0.95 and z < 1.21):
            continue
        for side in (-1, 1):
            m.cyl(
                (x + 0.06 * side, 0.307, z),
                0.051,
                0.211,
                "#77a33a" if side < 0 else "#568339",
                (0, 0, -0.38 * side),
                top=0,
                n=4,
            )
        if i % 3 == 0:
            m.ball((x, 0.457, z), 0.067, ("#ffe981", "#f17c56", "#fff4e3")[i % 5 % 3], n=6)
    for j in range(3):
        a = t * 0.29 + j * 0.24
        bird(
            m,
            2 * sin(a) - 1.09,
            3.71 + 0.14 * j + 0.17 * sin(a * 4),
            -1.49 + cos(a) + 0.41 * j,
            t * 5 + j,
        )
    cloud(m, -3 + 0.28 * sin(t * 0.27), 4.273, -1.82, 0.9)
    cloud(m, 3.59 + 0.27 * cos(t * 0.201), 3.93, -1.19, 0.65)
