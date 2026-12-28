"""An illustrated orbital desk model. Distances, angular speeds and sizes are symbolic."""

from functools import lru_cache
from math import asin, atan2, degrees, cos, sin, pi, tau, radians
from random import Random
from .kit import dashed_circle

FOCUS = {
    "wide": ((-0.18, 1.86, 0.01), 5.01),
    "sun": ((-3.18, 2.88, -0.94), 1.75),
    "earth": ((0, 1.57, 0), 2.03),
    "moon": ((2.311, 3.74, -1.105), 1.18),
    "rocket": ((2.88, 1.05, 0.98), 1.73),
}
CREAM = "#fff6de"
GOLD = "#ffc132"
NAVY = "#24385b"
WHITE = "#f9f5ea"
RED = "#f74b32"

# Hand-sketched contours in lon,lat, kept intentionally coarse at miniature scale.
LAND = (
    (
        (-18, 15),
        (-14, 26),
        (-4, 36),
        (11, 37),
        (28, 32),
        (32, 21),
        (42, 10),
        (52, 12),
        (41, -3),
        (40, -14),
        (33, -28),
        (21, -35),
        (14, -28),
        (10, -3),
        (5, 5),
        (-9, 4),
    ),
    (
        (-10, 36),
        (-10, 45),
        (-2, 46),
        (-4, 51),
        (13, 54),
        (27, 57),
        (30, 64),
        (13, 56),
        (5, 61),
        (15, 68),
        (25, 72),
        (36, 66),
        (54, 69),
        (65, 73),
        (78, 70),
        (104, 78),
        (127, 71),
        (145, 73),
        (180, 65),
        (154, 60),
        (157, 52),
        (140, 53),
        (132, 43),
        (124, 37),
        (122, 22),
        (108, 15),
        (107, 9),
        (101, 17),
        (99, 6),
        (94, 18),
        (88, 23),
        (79, 7),
        (69, 22),
        (58, 25),
        (55, 16),
        (45, 12),
        (35, 30),
        (26, 36),
        (20, 40),
        (15, 38),
        (6, 44),
        (-2, 37),
    ),
    (
        (-166, 69),
        (-155, 71),
        (-127, 71),
        (-109, 75),
        (-87, 74),
        (-80, 64),
        (-58, 58),
        (-70, 44),
        (-82, 31),
        (-80, 24),
        (-91, 30),
        (-95, 20),
        (-78, 9),
        (-85, 7),
        (-106, 20),
        (-124, 41),
        (-123, 49),
        (-134, 56),
        (-147, 61),
        (-168, 56),
        (-159, 64),
    ),
    (
        (-79, 9),
        (-67, 13),
        (-53, 5),
        (-51, -1),
        (-34, -6),
        (-42, -22),
        (-54, -30),
        (-67, -54),
        (-74, -45),
        (-71, -23),
        (-82, -6),
    ),
    ((-73, 76), (-60, 83), (-16, 81), (-29, 71), (-43, 60), (-54, 65), (-54, 74)),
    (
        (112, -21),
        (122, -16),
        (133, -12),
        (138, -17),
        (143, -10),
        (154, -26),
        (147, -38),
        (132, -31),
        (114, -36),
    ),
    ((47, -13), (50, -17), (46, -26), (43, -22)),
    ((-7, 50), (-7, 59), (-3, 59), (2, 51)),
    ((131, -3), (143, -4), (149, -11), (132, -7)),
    ((113, 7), (119, 4), (117, -5), (109, -3), (110, 2)),
    ((131, 33), (135, 37), (142, 43), (141, 36)),
)


def _inside(x, y, poly):
    parity = False
    for (a, b), (c, d) in zip(poly, poly[1:] + poly[:1]):
        if (b > y) != (d > y) and x < a + (y - b) * (c - a) / (d - b):
            parity = not parity
    return parity


@lru_cache(1)
def _tiles():
    data = []
    rng = Random(711)
    width = 9
    for lat in range(-66, 77, width):
        for lon in range(-179, 181, width):
            if not any(_inside(lon, lat, poly) for poly in LAND):
                continue
            color = ("#48ba85", "#7dcd79", "#69c677", "#41af82")[rng.randrange(4)]
            if (14 < lat < 34 and -20 < lon < 63) or (lat < -16 and lon > 116):
                color = "#d6bc67"
            a, b = radians(lon), radians(lat)
            data.append(((cos(b) * sin(a), sin(b), cos(b) * cos(a)), (-b, a, 0), color))
    return data


@lru_cache(1)
def _voxel_map():
    # Quantize the coastline and water on the same lattice so islands stay attached.
    blocks=[]
    for i in range(-8,9):
        for j in range(-8,9):
            for k in range(-8,9):
                d=(i*i+j*j+k*k)**.5
                if not 7.3<=d<=8.5:
                    continue
                lon=degrees(atan2(i,k))
                lat=degrees(asin(j/d))
                a=(i*2+j*3-k)%3
                land=any(_inside(lon,lat,p) for p in LAND)
                if abs(lat)>69:
                    color=WHITE
                elif land:
                    color=("#4ad28e","#65c766","#95dc56")[a]
                else:
                    color=("#2792dc","#2289d8","#2580dc")[a]
                blocks.append(((i*.18,j*.18,k*.18),color))
    return blocks

def earth(m,t):
    if getattr(m,"look","")=="voxel":
        with m.group((0,1.57,0),(0,-.45+t*.162,-.225)):
            for pos,color in _voxel_map():
                m.box(pos,(.181,)*3,color)
        return
    _globe(m,t)

def _globe(m, t):
    r = 1.52
    with m.group((0, 1.57, 0)):
        # Cold-blue air limb and a sun-facing ocean.
        m.ball((0, 0, 0), r, "#2377d4", n=44)
        with m.group(rot=(0, 0, -0.225)):
            with m.group(rot=(0, -0.45 + t * 0.162, 0)):
                for (x, y, z), rot, c in _tiles():
                    m.box((r * x, r * y, r * z), (0.248 * cos(rot[0]), 0.248, 0.044), c, rot)
                for side in (-1, 1):
                    m.ball((0, side * r * 0.944, 0), (0.521, 0.114, 0.531), WHITE, n=16)
            with m.group(rot=(0, 0.115 + t * 0.203, 0)):
                for j in range(14):
                    a, b = tau * j / 14, sin(8 * j) * 0.92
                    height = r + 0.064
                    m.ball(
                        (height * cos(b) * sin(a), height * sin(b), height * cos(b) * cos(a)),
                        (0.157 + 0.123 * (1 + cos(j)), 0.047, 0.037),
                        WHITE,
                        (-b, a, 0.093 * sin(j)),
                        n=8,
                    )
        # The offset sphere sweeps a dark cap over the night side.
        axis = (0.854, -0.511, 0.15)
        m.ball(tuple(0.206 * x for x in axis), r - 0.034, "#112e69", n=42)
        for j in range(17):
            longitude = (0.03 + t * 0.162 + j * 2.4) % tau
            lat = cos(j * 2.6) * 0.87
            x, y, z = sin(longitude) * cos(lat), sin(lat), cos(longitude) * cos(lat)
            if x * axis[0] + y * axis[1] + z * axis[2] > 0.61:
                m.ball(
                    (r * x + 0.206 * axis[0], r * y + 0.206 * axis[1], r * z + 0.206 * axis[2]),
                    0.021,
                    GOLD,
                    n=6,
                )
    # Thin reference plane carrying a tiny research satellite.
    with m.group((0, 1.57, 0), (0.145, 0, -0.275)):
        dashed_circle(m, (0, 0, 0), 1.993, 0.01, "#b6e4ff", n=48)
        a = -t * 0.489 + 0.41
        with m.group((1.993 * cos(a), 0, 1.993 * sin(a)), (0, -a, 0)):
            m.box((0, 0, 0), (0.123, 0.128, 0.131), GOLD)
            for s in (-1, 1):
                m.box((0, 0, 0.157 * s), (0.106, 0.035, 0.173), "#8dadff")


def moon(m, t):
    with m.group((2.311, 3.74, -1.105), (0.183, t * 0.08, 0)):
        m.ball((0, 0, 0), 0.72, "#d6d2da", n=30)
        rng = Random(31)
        for j in range(18):
            a, b = j * 2.4, rng.uniform(-1.12, 1.12)
            with m.group((0, 0, 0), (0, a, 0)):
                with m.group(rot=(b, 0, 0)):
                    r = rng.uniform(0.044, 0.117)
                    m.cyl((0, 0, 0.713), r, 0.019, "#9895b1", (pi / 2, 0, 0), n=10)
                    m.ring((0, 0, 0.724), r, 0.13 * r, "#b9b6c3", (pi / 2, 0, 0), n=10)


def sun(m, t):
    with m.group((-3.18, 2.88, -0.94), (0.161, t * 0.112, 0)):
        m.ball((0, 0, 0), 1.145, "#ff921a", n=26)
        rng = Random(35)
        for j in range(27):
            with m.group(rot=(0, j * 2.399, 0)):
                with m.group(rot=(rng.uniform(-1.48, 1.48), 0, 0)):
                    m.ball((0, 0, 1.136), (0.106, 0.055, 0.024), ("#ff6320", GOLD, "#ffce42")[j % 3], n=6)
    # Flickering radial rays and plasma loops stay readable around the sun's silhouette.
    with m.group((-3.18, 2.88, -0.94), (-0.52, 0.37, 0.08 * t)):
        for j in range(21):
            a = j * tau / 21
            with m.group(rot=(0, 0, a)):
                length = 0.192 + 0.096 * sin(2.6 * t + j * 3.23)
                m.cyl(
                    (0, 1.256 + length * 0.5, 0),
                    0.068,
                    length,
                    GOLD if j % 2 else "#ff8921",
                    top=0.015,
                    n=6,
                )
        for j in range(3):
            a = tau * j / 3
            m.ring((1.09 * cos(a), 1.09 * sin(a), 0.044), 0.242, 0.033, "#ffb738", (pi / 2, 0, 0))


def rocket(m, t):
    with m.group(
        (2.88 + 0.114 * sin(t * 1.15), 1.05 + 0.153 * cos(t * 1.19), 0.98),
        (0.021, 0.15, -0.485 + 0.039 * sin(t * 1.44)),
    ):
        m.cyl((0, 0, 0), 0.283, 1.066, WHITE, top=0.251)
        m.cyl((0, 0.752, 0), 0.251, 0.444, RED, top=0.036)
        m.cyl((0, -0.471, 0), 0.304, 0.133, RED)
        m.cyl((0, -0.586, 0), 0.195, 0.136, NAVY, top=0.145)
        for j in range(3):
            with m.group(rot=(0, tau * j / 3, 0)):
                m.cyl((0, 0.163, 0.272), 0.151, 0.057, NAVY, (pi / 2, 0, 0))
                m.cyl((0, 0.163, 0.308), 0.108, 0.033, "#27bdda", (pi / 2, 0, 0))
                m.ball((-0.035, 0.188, 0.33), 0.029, CREAM)
                m.box((0, -0.471, 0.355), (0.107, 0.48, 0.179), RED, (-0.502, 0, 0))
        flame = 0.495 + 0.117 * sin(25 * t)
        m.cyl((0, -0.638 - 0.5 * flame, 0), 0.014, flame, "#ff9932", top=0.154, n=9)
        for j in range(16):
            a = (j * 0.113 + t * 1.633) % 1
            m.ball(
                (a * 0.166 * sin(7 * j), -0.624 - a * 0.966, a * 0.185 * cos(j * 2)),
                0.045 * (1.11 - a),
                GOLD if j % 2 else CREAM,
                n=5,
            )


def build(m, t, p, focus):
    earth(m, t)
    moon(m, t)
    sun(m, t)
    rocket(m, t)
    # Stars occupy a shallow 3D backdrop, introducing parallax on camera moves.
    rng = Random(348)
    for i in range(195):
        x, y, z = rng.uniform(-10, 10), rng.uniform(-7.5, 7.5), rng.uniform(-8, -3)
        r = rng.uniform(0.011, 0.035) * (1 + 0.245 * sin(3 * t + i))
        col = ("#f4f1ff", "#ffde92", "#85c5ff")[i % 3]
        m.ball((x, y, z), r, col, n=5)
        if i % 9 == 0:
            m.ball((x, y, z), (0.135, 0.016, 0.016), col, n=5)
            m.ball((x, y, z), (0.016, 0.156, 0.016), col, n=5)
