"""Tangerine Works – a synchronised parcel line in miniature."""

from math import pi, sin, cos, tau
from .kit import cable

FOCUS = {
    "wide": ((0, 1.4, 0), 5.35),
    "conveyor": ((0, 0.95, 1.32), 2.5),
    "gears": ((-2.5, 2.10, -0.90), 1.66),
    "robot": ((0.75, 2.27, -0.04), 2.24),
    "boxes": ((2.25, 1.44, 1.2), 1.84),
}

NAVY = "#24354e"
INK = "#132640"
STEEL = "#809db3"
SILVER = "#d0e0e4"
ORANGE = "#fc6d20"
YELLOW = "#ffc24b"
TEAL = "#17c1bc"


def gear(m, center, pitch, teeth, angle, color):
    """An exposed spur wheel. Tooth centers have the same arc pitch across the pair."""
    with m.group(center, (0, 0, angle)):
        m.cyl((0, 0, 0), pitch - 0.059, 0.22, color, (pi / 2, 0, 0), n=32)
        for j in range(teeth):
            a = j * tau / teeth
            m.box(
                ((pitch - 0.023) * cos(a), (pitch - 0.023) * sin(a), 0),
                (0.185, 0.135, 0.22),
                color,
                (0, 0, a),
            )
        m.cyl((0, 0, 0.14), pitch * 0.36, 0.12, NAVY, (pi / 2, 0, 0), n=18)
        m.cyl((0, 0, 0.222), pitch * 0.24, 0.09, SILVER, (pi / 2, 0, 0), n=6)
        for j in range(6):
            a = j * tau / 6
            m.cyl(
                (pitch * 0.59 * cos(a), pitch * 0.59 * sin(a), 0.113),
                pitch * 0.122,
                0.016,
                INK,
                (pi / 2, 0, 0),
                n=9,
            )


def carton(m, x, y, z, checked):
    with m.group((x, y, z)):
        m.box((0, 0.335, 0), (0.81, 0.67, 0.71), "#e0a358")
        m.box((0, 0.67, 0), (0.16, 0.012, 0.712), "#f5d299")
        m.box((0, 0.588, 0.356), (0.16, 0.18, 0.009), "#edca92")
        m.box((-0.095, 0.274, 0.356), (0.413, 0.244, 0.01), "#fff6e9")
        for i, w in enumerate((0.009, 0.03, 0.016, 0.024, 0.009, 0.027, 0.011)):
            m.box((-0.26 + 0.035 * i, 0.28, 0.364), (w, 0.177, 0.008), NAVY)
        m.box((0.25, 0.244, 0.357), (0.151, 0.178, 0.01), "#15b09f" if checked else "#ac6234")
        if checked:
            m.rod((0.202, 0.255, 0.37), (0.241, 0.218, 0.37), 0.012, "#ffffff")
            m.rod((0.241, 0.218, 0.37), (0.294, 0.292, 0.37), 0.012, "#ffffff")


def arm(m, t):
    """Two links with alternating elbow and shoulder swing, tracking the belt."""
    beat = (t / 1.65) % 1
    press = (0.5 - 0.5 * cos(beat * tau)) ** 3
    yaw = 0.18 * sin(beat * tau - pi)
    with m.group((0.65, 0, -1.02), (0, yaw, 0)):
        m.cyl((0, 0.15, 0), 0.65, 0.30, NAVY)
        m.cyl((0, 0.34, 0), 0.52, 0.23, YELLOW)
        m.cyl((0, 0.55, 0), 0.44, 0.28, ORANGE, top=0.36)
        lower = (0, 0.72, 0)
        # wrist meets lid when phase = 1/2. Cylinders pivot around each pin.
        elbow = (0, 2.68 - 0.27 * press, 0.44 - 0.31 * press)
        wrist = (0, 3.06 - 0.914 * press, 2.14)
        for a, b in ((lower, elbow), (elbow, wrist)):
            m.rod(a, b, 0.269, ORANGE, n=10)
            for side in (-1, 1):
                aa, bb = [(x + 0.242 * side, y, z) for x, y, z in (a, b)]
                m.rod(aa, bb, 0.055, YELLOW, n=8)
        for pin, (x, y, z) in enumerate((lower, elbow, wrist)):
            r = (0.411, 0.363, 0.257)[pin]
            m.cyl((x, y, z), r, 0.64, NAVY, (0, 0, pi / 2))
            for side in (-1, 1):
                m.cyl((side * 0.33, y, z), r * 0.74, 0.052, ORANGE, (0, 0, pi / 2))
                m.cyl((side * 0.365, y, z), r * 0.32, 0.028, SILVER, (0, 0, pi / 2), n=6)
        x, y, z = wrist
        m.cyl((x, y - 0.22, z), 0.135, 0.29, SILVER)
        m.box((x, y - 0.398, z), (0.45, 0.14, 0.42), NAVY)
        m.box((x, y - 0.478, z), (0.39, 0.04, 0.36), TEAL)
        cable(
            m,
            [
                (-0.28, 0.58, -0.2),
                (-0.38, 1.5, -0.55),
                (-0.38, elbow[1] + 0.2, elbow[2] - 0.54),
                (-0.38, elbow[1] + 0.46, elbow[2]),
                (-0.38, y + 0.34, 1.5),
                (-0.28, y + 0.11, 2.11),
            ],
            0.044,
            INK,
        )


def build(m, t, p, focus):
    # Terraced machine bed with a contrasting edge.
    for y, w, h, d, col in (
        (-0.43, 8.45, 0.52, 5.5, INK),
        (-0.19, 8.67, 0.095, 5.66, TEAL),
        (-0.08, 8.74, 0.16, 5.7, "#527287"),
    ):
        m.box((0, y, 0), (w, h, d), col)
    for j in range(9):
        m.box((j - 4, 0.004, 0), (0.019, 0.01, 5.6), "#3d5568")
    for i in range(18):
        m.box((-3.82 + 0.45 * i, 0.01, 2.42), (0.22, 0.018, 0.37), YELLOW, (0, 0.38, 0))

    # Exposed planetary pair.
    m.box((-2.45, 1.57, -1.67), (3.22, 3.14, 0.51), NAVY)
    m.box((-2.45, 1.63, -1.401), (2.98, 2.47, 0.066), INK)
    m.box((-2.45, 3.13, -1.61), (3.19, 0.122, 0.45), ORANGE)
    for x in (-3.88, -1.02):
        for y in (0.49, 2.8):
            m.cyl((x, y, -1.33), 0.056, 0.083, STEEL, (pi / 2, 0, 0), n=6)
    for j in range(6):
        m.box((-3.59 + 0.229 * j, 0.65, -1.335), (0.101, 0.249, 0.077), STEEL)
    a = t * 1.05
    gear(m, (-3.02, 1.94, -1.16), 0.85, 16, a, YELLOW)
    gear(m, (-1.639, 1.94, -1.16), 0.53125, 10, -1.6 * a + pi / 10, TEAL)
    for j in range(3):
        cable(
            m,
            [
                (-3.25 + 0.24 * j, 0.5, -1.58),
                (-3.25 + 0.24 * j, 0.21, -0.62),
                (-2.66 + 0.24 * j, 0.21, -0.15),
                (-2.66 + 0.24 * j, 0.45, 0.89),
            ],
            0.067,
            (SILVER, TEAL, ORANGE)[j],
        )
    arm(m, t)
    # Delivery rollers and infeed/outfeed shrouds.
    for x in (-3.68, -1.88, 0.65, 2.3, 3.68):
        for z in (0.62, 1.61):
            m.box((x, 0.38, z), (0.167, 0.76, 0.155), NAVY)
            m.box((x, 0.084, z), (0.303, 0.155, 0.265), STEEL)
    for z in (0.563, 1.684):
        m.box((0, 0.71, z), (8.24, 0.29, 0.107), INK)
        m.box((0, 0.745, z + 0.058), (8.13, 0.052, 0.02), STEEL)
    for j in range(31):
        x = -3.98 + 0.265 * j
        m.cyl((x, 0.857, 1.12), 0.121, 1.036, SILVER if j % 2 else STEEL, (pi / 2, 0, 0), n=10)
        if j % 3 == 0:
            m.cyl((x, 0.708, 1.752), 0.048, 0.063, SILVER, (pi / 2, 0, 0), n=7)
    for x in (-4.02, 4.02):
        for z in (0.49, 1.754):
            m.box((x, 1.02, z), (0.71, 2.04, 0.16), TEAL)
            m.box((x, 1.5, z + 0.087), (0.33, 0.337, 0.029), NAVY)
            m.box((x, 1.61, z + 0.106), (0.18, 0.07, 0.023), YELLOW)
        m.box((x, 2, 1.12), (0.75, 0.178, 1.465), NAVY)
        m.box((x, 2.09, 1.125), (0.57, 0.032, 1.165), TEAL)

    # One carton per piston stroke.
    for i in range(5):
        x = ((t - 0.825) + 0.65 + 1.65 * i + 4.1) % 8.25 - 4.1
        if -4.02 < x < 4.02:
            carton(m, x, 0.978, 1.12, x > 0.65)
    # Control cabinet with running gauge and signal lamps.
    m.box((2.97, 0.94, -1.39), (1.64, 1.88, 0.88), SILVER)
    m.box((2.97, 1.38, -0.922), (1.37, 0.685, 0.075), INK)
    for j in range(9):
        h = 0.24 + 0.161 * sin(j * 0.77 - t * 4)
        m.box((2.43 + 0.129 * j, 1.164 + h / 2, -0.871), (0.084, h, 0.036), TEAL if j < 7 else YELLOW)
    for j in range(3):
        m.cyl((2.62 + 0.331 * j, 0.744, -0.911), 0.103, 0.099, (TEAL, YELLOW, ORANGE)[j], (pi / 2, 0, 0))
    m.cyl((3.3, 2.11, -1.4), 0.054, 0.46, INK)
    for j in range(3):
        m.cyl(
            (3.3, 2.36 + j * 0.203, -1.4),
            0.135,
            0.173,
            (TEAL, YELLOW, ORANGE)[j] if j == int(t * 2) % 3 else STEEL,
        )
