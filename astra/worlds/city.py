"""Port Luma – two neighbourhoods joined by a cable bridge in six beats."""

from math import tau, sin, cos, pi
from .kit import bird, cloud, linden

FOCUS = {
    "wide": ((0, 1.46, 0), 5.66),
    "towers": ((-2.67, 2.15, -1.79), 2.53),
    "road": ((-3.17, 0.37, 0.64), 2.16),
    "bridge": ((0, 1.08, 0.97), 2.62),
    "park": ((2.89, 1.11, -0.96), 2.22),
}
STEEL = "#455877"
WHITE = "#fff1d6"
RED = "#fa573e"
SUN = "#ffc446"
MINT = "#3fbbb0"
TAR = "#3c4d61"


def tower(m, x, z, w, d, h, facade, glass, beacon):
    with m.group((x, 0, z)):
        m.box((0, h / 2, 0), (w, h, d), facade)
        m.box((0, h + 0.041, 0), (w + 0.06, 0.082, d + 0.06), WHITE)
        m.box((0, h + 0.146, 0), (0.63 * w, 0.14, 0.57 * d), glass)
        if beacon:
            m.cyl((0.061, h + 0.46, 0), 0.024, 0.65, STEEL, n=6)
            m.ball((0.061, h + 0.798, 0), 0.064, RED, n=7)
        for i in range(int((h - 0.49) / 0.354)):
            y = h - 0.229 - i * 0.354
            m.box((0, y, d * 0.5), (0.836 * w, 0.17, 0.025), glass)
            m.box((w * 0.5, y, 0), (0.024, 0.17, 0.838 * d), glass)
            if i % 3 == 1:
                m.box((0.239 * w, y, d * 0.5 + 0.02), (0.194 * w, 0.17, 0.023), SUN)
        m.box((0, 0.25, d * 0.5), (0.39 * w, 0.483, 0.052), STEEL)
        m.box((0, 0.517, d * 0.5 + 0.075), (0.537 * w, 0.064, 0.263), WHITE)


def sedan(m, x, z, heading, color):
    with m.group((x, 0.117, z), (0, heading, 0), 0.9):
        m.box((0, 0.095, 0), (0.523, 0.136, 0.241), color)
        m.box((-0.024, 0.206, 0), (0.311, 0.108, 0.211), STEEL)
        m.box((-0.024, 0.273, 0), (0.337, 0.051, 0.215), color)
        m.box((-0.04, 0.205, 0), (0.029, 0.112, 0.225), color)
        for side in (-1, 1):
            m.box((0.263, 0.10, 0.071 * side), (0.021, 0.052, 0.052), WHITE)
            for end in (-1, 1):
                m.cyl((0.169 * end, 0.065, 0.126 * side), 0.061, 0.034, "#1c253c", (pi / 2, 0, 0), n=8)


def bridge(m, p):
    k = max(0, min(1, (p - 0.53) / 0.15))
    if not k:
        return

    def lift(a):
        t = max(0, min(1, a))
        return t * t * (3 - 2 * t)

    for side in (-1, 1):
        x = side * 1.109
        for z in (0.363, 1.587):
            h = 2.26 * lift(k * 2)
            m.box((x, h / 2 - 0.24, z), (0.151, h + 0.16, 0.151), RED)
            m.box((x, -0.117, z), (0.344, 0.369, 0.342), WHITE)
            m.box((x, h - 0.134, z), (0.19, 0.063, 0.19), WHITE)
        if k >= 0.37:
            m.box((x, h - 0.49, 0.975), (0.119, 0.138, 1.33), RED)
        for i in range(5):
            deck = lift((k - 0.1 - i * 0.073) * 3.6)
            if deck:
                cx = side * (1.494 - 0.332 * i)
                m.box(
                    (cx * deck + side * 1.66 * (1 - deck), 0.012, 0.975),
                    (0.332 * deck, 0.183, 1.178),
                    TAR,
                )
                if i % 2 == 0:
                    m.box((cx, 0.109, 0.975), (0.18 * deck, 0.014, 0.036), SUN)
                for z in (0.402, 1.548):
                    m.box(
                        (cx * deck + side * 1.66 * (1 - deck), 0.132, z),
                        (0.332 * deck, 0.079, 0.058),
                        RED,
                    )
    if k > 0.55:
        a = lift((k - 0.55) / 0.45)
        for z in (0.361, 1.589):
            for s in (-1, 1):
                m.rod((1.659 * s, 0.113, z), (1.109 * s, 0.171 + 1.709 * a, z), 0.029, RED)

            def point(i):
                q = (i - 6) / 6
                return 1.109 * q, 0.171 + a * (0.476 + 1.233 * q * q), z

            for i in range(12):
                m.rod(point(i), point(i + 1), 0.03, RED)
                if i:
                    x, y, _ = point(i)
                    m.rod((x, 0.145, z), (x, y, z), 0.016, WHITE, n=5)


def wheel(m, t):
    for z in (-2.27, -1.94):
        for s in (-1, 1):
            m.rod((2.72 + s * 0.58, 0, z), (2.72, 1.43, z), 0.062, RED)
    m.cyl((2.72, 1.43, -2.1), 0.21, 0.53, SUN, (pi / 2, 0, 0))
    m.ring((2.72, 1.43, -2.1), 1.226, 0.042, WHITE, (pi / 2, 0, 0), n=36)
    for j in range(12):
        a = t * 0.225 + j * tau / 12
        x, y = 2.72 + 1.226 * cos(a), 1.43 + 1.226 * sin(a)
        m.rod((2.72, 1.43, -2.1), (x, y, -2.1), 0.025, WHITE)
        m.box((x, y - 0.083, -2.1), (0.212, 0.157, 0.286), (RED, SUN, MINT)[j % 3])
        m.box((x, y + 0.015, -2.1), (0.21, 0.067, 0.263), STEEL)


def build(m, t, p, focus):
    m.box((0, -0.646, 0), (9.45, 0.47, 6.4), "#244469")
    m.box((0, -0.378, 0), (9.45, 0.113, 6.41), "#289eb5")
    for i in range(32):
        x = 1.48 * sin(i * 13)
        z = -3.05 + (i * 0.253 + t * 0.519) % 6.12
        m.box((x, -0.319, z), (0.036, 0.022, 0.19 + 0.074 * sin(i)), "#96eeec")
    for side in (-1, 1):
        x = side * 3.155
        m.box((x, -0.2, 0), (3.126, 0.387, 6.389), "#e1bea1")
        m.box((x, -0.007, 0), (3.073, 0.091, 6.357), "#96bf76" if side > 0 else "#ddbca6")
        m.box((x, 0.07, 0.975), (3.1, 0.068, 1.178), TAR)
        for i in range(6):
            m.box((side * (1.938 + 0.474 * i), 0.109, 0.975), (0.225, 0.014, 0.036), SUN)
        for z in (0.325, 1.62):
            m.box((x, 0.083, z), (3.073, 0.11, 0.13), WHITE)
        for j in range(2):
            x = side * (2.3 + j * 1.47)
            m.cyl((x, 0.406, 1.617), 0.022, 0.767, STEEL, n=6)
            m.rod((x, 0.78, 1.617), (x, 0.78, 1.364), 0.029, STEEL)
            m.box((x, 0.759, 1.346), (0.136, 0.087, 0.24), WHITE)
        for j in range(3):
            if side < 0 or j != 1:
                linden(
                    m, side * (1.937 + j * 1.064), 0.041, 2.666, 0.77 + 0.197 * sin(3.06 * j), j + side
                )

    tower(m, -4.071, -2.131, 1.009, 1.217, 2.996, "#f78460", "#6b5373", False)
    tower(m, -2.953, -2.161, 0.944, 1.188, 4.071, "#6bbed1", "#285995", True)
    tower(m, -1.987, -2.079, 0.637, 1.34, 2.687, WHITE, "#333f63", False)
    tower(m, -3.101, -0.715, 1.161, 1.329, 1.89, "#f6b244", "#594e61", False)
    tower(m, -2.026, -0.737, 0.73, 1.301, 1.324, "#398eab", "#184975", False)
    # Side street and two turning lanes.
    m.box((-4.149, 0.07, -0.432), (0.83, 0.068, 1.889), TAR)
    m.box((-4.149, 0.07, 2.369), (0.83, 0.068, 1.657), TAR)
    for j in range(7):
        m.box((-4.149, 0.109, -1.191 + j * 0.647), (0.027, 0.014, 0.216), WHITE)
    for j in range(5):
        m.box((-3.614, 0.109, 0.55 + j * 0.214), (0.32, 0.015, 0.087), WHITE)
    sedan(m, -4.34, 2.49 - 0.324 * sin(t * 2), pi / 2, SUN)
    sedan(m, -3.985, -0.721 + 0.64 * cos(t), -pi / 2, RED)

    # Riverside park, fountain, Ferris wheel and benches.
    wheel(m, t)
    m.box((3.26, 0.056, -0.497), (2.918, 0.05, 0.415), "#efca95")
    m.box((2.76, 0.056, -1), (0.418, 0.047, 2.718), "#efca95")
    for i, (x, z, h) in enumerate(
        (
            (1.88, -0.986, 1.11),
            (4.186, -1.656, 1.58),
            (4.354, -0.867, 1.118),
            (3.716, -2.792, 1.31),
            (2.231, -2.739, 1.07),
        )
    ):
        linden(m, x, 0.04, z, h, i)
    for x in (2.13, 3.67):
        m.box((x, 0.235, 0.063), (0.52, 0.051, 0.191), "#935040")
        m.box((x, 0.343, 0.152), (0.52, 0.149, 0.041), "#a55633")
        for end in (-1, 1):
            m.box((x + 0.201 * end, 0.138, 0.063), (0.051, 0.21, 0.188), STEEL)
    m.box((-2.75, 0.051, 2.383), (2.132, 0.026, 1.191), "#88ac66")
    m.cyl((2.804, 0.127, 2.402), 0.525, 0.18, WHITE)
    m.cyl((2.804, 0.238, 2.402), 0.472, 0.06, "#4ac1cc")
    m.cyl((2.804, 0.46, 2.402), 0.071, 0.43, WHITE)
    for j in range(6):
        a = j * tau / 6
        m.ball(
            (2.804 + 0.311 * cos(a), 0.334 + 0.165 * abs(sin(4 * t + a)), 2.402 + 0.311 * sin(a)),
            0.043,
            "#bbfeff",
        )
    bridge(m, p)
    if p >= 0.68:
        for j in range(4):
            direction = 1 if j % 2 == 0 else -1
            x = ((t * 0.771 + j * 2.213) % 8.86 - 4.43) * direction
            sedan(m, x, 0.975 + 0.243 * direction, pi if direction < 0 else 0, (MINT, SUN, WHITE, RED)[j])
    else:
        sedan(m, -2.18, 1.218, 0, MINT)
        sedan(m, 2.28, 0.732, pi, WHITE)
    cloud(m, 1.142 + 0.193 * sin(t * 0.33), 3.583, -2.56, 0.81)
    for j in range(3):
        bird(
            m,
            0.386 + 1.616 * cos(t * 0.51 + j * 0.26),
            2.713 + j * 0.167,
            -1.15 + 0.208 * j,
            5 * t + j,
            0.213,
        )
