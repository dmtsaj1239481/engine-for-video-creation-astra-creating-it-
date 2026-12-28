"""Classroom thorax cutaway. Schematic external forms and blood-flow cues."""

from math import cos, pi, sin, tau
from .kit import plate, cable

FOCUS = {
    "wide": ((0, 2.53, 0), 2.96),
    "body": ((0, 2.88, 0), 2.55),
    "lungs": ((0, 2.99, 0.29), 1.97),
    "heart": ((0.13, 2.68, 0.871), 1.07),
    "bones": ((0, 2.81, 0.17), 2.33),
}

BONE = "#feefcf"
JOINT = "#cbb597"
DISC = "#75a1a8"
DUCT = "#ffd0a3"
RED = "#cd1537"
DARK = "#821f3d"
BLUE = "#346bcb"
BABY = "#6bd4ff"
VEIN = "#23458d"
PINK = "#ff918c"


def spine(m, t, closed):
    for i in range(18):
        y = 0.58 + i * 0.245
        z = -0.626 + 0.163 * cos(y * 1.211)
        m.cyl((0, y, z), 0.21, 0.182, BONE, top=0.184, n=12)
        m.cyl((0, y + 0.112, z), 0.16, 0.06, DISC, n=10)
        m.cyl((0, y, z - 0.217), 0.083, 0.355, BONE, (-pi / 2 - 0.237, 0, 0), top=0.054, n=8)
    # A small bucket-handle rise accompanies inhalation.
    lift = 0.032 * sin(t * tau * 0.244)
    for side in (-1, 1):
        for i in range(12):
            base = 4.278 - i * 0.208
            width = (0.79, 1.07, 1.262, 1.42, 1.556, 1.646, 1.713, 1.734, 1.726, 1.652, 1.456, 1.177)[i]
            arc = (2.989 if closed else 1.94) + (0.066 if i == 0 else -0.04)
            if i >= 10:
                arc = 1.644 - 0.215 * (i - 10)
            elif i >= 7:
                arc -= 0.178 * (i - 6)

            def hoop(a):
                return (
                    side * width * sin(a),
                    base - 0.215 * (1 - cos(a)) + lift * sin(a),
                    -0.798 + (0.94 - 0.091 * max(0, 4 - i)) * (1 - cos(a)),
                )

            parts = 10 if closed else 8
            for j in range(parts):
                a, b = hoop(j * arc / parts), hoop((j + 1) * arc / parts)
                m.rod(a, b, 0.059 if i > 1 else 0.069, BONE, n=7)
                if j % 2 == 0:
                    m.ball(a, 0.059, BONE, n=6)
            if closed and i < 10:
                tip = hoop(arc)
                anchor = (0.041 * side, max(2.512, tip[1] + 0.191), 0.96 - max(0, 4 - i) * 0.143)
                m.rod(tip, anchor, 0.054, JOINT)
        cable(
            m,
            [
                (0.098 * side, 4.125, 0.562),
                (0.46 * side, 4.214, 0.552),
                (0.961 * side, 4.312, 0.252),
                (1.509 * side, 4.299, 0.144),
                (1.81 * side, 4.156, 0.297),
            ],
            0.103,
            BONE,
        )
        m.ball((side * 1.755, 3.954, 0.035), (0.223, 0.301, 0.199), BONE, n=12)
        m.ball((side * 1.996, 3.961, 0.133), 0.191, JOINT)
        m.rod((side * 2.019, 3.92, 0.14), (side * 2.153, 3.168, 0.17), 0.126, BONE)
    if closed:
        cable(m, [(0, 4.112, 0.561), (0, 3.933, 0.588), (0, 3.11, 0.96), (0, 2.498, 0.96)], 0.133, BONE)


def lungs(m, t):
    breath = sin(t * tau * 0.244)
    # Airway, cartilage rings and distal branches.
    m.cyl((0, 4.046, 0.217), 0.135, 1.044, "#e8ac89")
    for i in range(10):
        m.ring((0, 3.601 + i * 0.105, 0.217), 0.134, 0.024, DUCT, n=15)
    for side in (-1, 1):
        with m.group(
            (side * (0.844 + 0.042 * breath), 2.813 - 0.044 * breath, -0.061),
            (0, 0, side * 0.239),
            (1 + 0.047 * breath, 1 + 0.04 * breath, 1 + 0.048 * breath),
        ):
            # The lower lobe is broader, and the left lung (viewer right)
            # leaves space for the heart's apex.
            m.ball((0, 0.044, 0), (0.588 if side == 1 else 0.671, 1.126, 0.655), "#f17174", n=23)
            m.ball((side * 0.035, -0.502, 0.032), (0.639, 0.707, 0.654), "#db535d", n=21)
            m.ball((0, 0.493, 0.091), (0.535, 0.671, 0.488), PINK, n=18)
        root = (0, 3.538, 0.217)
        node = (0.595 * side, 3.21, 0.565)
        trunk = (0.82 * side, 2.949, 0.644)
        cable(m, [root, node, trunk], 0.076, DUCT)
        for h in (-1, 1):
            x = 0.973 * side
            pt = (x, 2.946 + h * 0.352, 0.582)
            m.rod(trunk, pt, 0.044, DUCT)
            for dx in (-1, 1):
                m.rod(pt, (x + dx * 0.154, 2.946 + h * 0.535, 0.511), 0.023, DUCT)
        # Air particles travel inward on inspiration and reverse on expiration.
        a = 0.5 - 0.5 * cos(t * tau * 0.244 + pi / 2)
        end = (1.022 * side, 2.612, 0.595)
        route = [(0, 4.396, 0.368), (0, 3.597, 0.368), node, trunk, end]
        for j in range(3):
            s = (a + j) * 1.319
            k = int(s)
            point = tuple((1 - s + k) * v + (s - k) * w for v, w in zip(route[k], route[k + 1]))
            m.ball((point[0], point[1], point[2] + 0.076), 0.037, "#b2f9fc", n=7)


def _flow(m, route, r, col, flashes, t):
    cable(m, route, r, col)
    n = len(route) - 1
    for j in range(3):
        s = ((t * 1.1 + j / 3) % 1) * n
        i = int(s)
        p = tuple(a + (b - a) * (s - i) for a, b in zip(route[i], route[i + 1]))
        m.ball((p[0], p[1], p[2] + 0.91 * r), r * 0.39, flashes, n=7)


def heart(m, t):
    beat = (0.5 + 0.5 * cos(t * 1.286 * tau)) ** 4
    # Projected from the front. Right heart lies on viewer's left.
    with m.group((0.074, 2.526, 0.866), (0, 0, 0.45), 1 - 0.094 * beat):
        m.ball((0.092, -0.087, 0.005), (0.349, 0.551, 0.329), RED, n=24)
        m.ball((-0.114, -0.03, 0.104), (0.289, 0.416, 0.266), "#ef4053", n=20)
        m.ball((-0.298, 0.189, -0.015), (0.188, 0.208, 0.182), DARK, n=16)
        m.ball((0.165, 0.246, -0.036), (0.231, 0.195, 0.205), "#c9435e", n=14)
        cable(
            m,
            [(0.164, 0.264, 0.207), (0.088, 0.036, 0.342), (0.109, -0.17, 0.323), (0.103, -0.461, 0.258)],
            0.028,
            "#ffc674",
        )
        cable(m, [(0.095, 0.06, 0.34), (0.219, -0.096, 0.319), (0.241, -0.205, 0.288)], 0.017, DARK)
        cable(m, [(0.075, -0.113, 0.333), (-0.048, -0.224, 0.313), (-0.047, -0.281, 0.271)], 0.013, VEIN)
    # Aortic arch and its three branches.
    arch = [
        (0.194, 2.619, 0.882),
        (0.172, 3.067, 0.847),
        (0.293, 3.25, 0.734),
        (0.54, 3.244, 0.651),
        (0.614, 3.104, 0.481),
        (0.359, 2.896, 0.19),
        (0.28, 1.277, -0.073),
    ]
    _flow(m, arch, 0.112, "#e8283f", "#ffbe69", t)
    for j in range(3):
        m.rod((0.293 + 0.105 * j, 3.238, 0.707), (0.253 + 0.15 * j, 3.463, 0.614), 0.044, RED)
    _flow(
        m, [(-0.353, 3.841, 0.391), (-0.334, 3.392, 0.624), (-0.249, 2.749, 0.76)], 0.087, BLUE, BABY, t
    )
    _flow(
        m, [(-0.253, 1.311, 0.079), (-0.294, 1.837, 0.331), (-0.24, 2.513, 0.776)], 0.084, VEIN, BABY, t
    )
    _flow(
        m, [(-0.045, 2.625, 1.018), (-0.031, 2.903, 1.048), (0.082, 3.012, 0.994)], 0.093, BLUE, BABY, t
    )
    for side in (-1, 1):
        # Lung-bound pulmonary arteries and returning veins.
        _flow(
            m,
            [(0.084, 3.012, 0.994), (0.474 * side, 3.022, 0.808), (0.811 * side, 3.018, 0.595)],
            0.061,
            BLUE,
            BABY,
            t,
        )
        _flow(
            m,
            [(0.792 * side, 2.741, 0.584), (0.438 * side, 2.682, 0.621), (0.235, 2.79, 0.69)],
            0.053,
            RED,
            "#ffb765",
            t,
        )


def build(m, t, p, focus):
    plate(m, (0, 0.18, -0.16), 1.854, 0.28, "#38556b", "#59ced0")
    m.ring((0, 0.185, -0.16), 1.656, 0.026, "#6de4dc", n=54)
    m.cyl((0, 0.321, -0.486), 0.363, 0.291, "#779fa3")
    # Bring the front of the rib cage back for the skeleton view. Hide the
    # foreground organs only for that view, keeping the camera target fixed.
    closed = focus == "bones"
    spine(m, t, closed)
    if not closed:
        lungs(m, t)
        heart(m, t)
