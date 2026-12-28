"""Brookside. A buildable farm on a slice of grassland.

Primitive models use metres in miniature scale, with +Y up and the barn facing +Z.
All movement is a function of the requested sample time, including spawned particles.
"""

from math import atan2, cos, pi, sin, sqrt, tau

FOCUS = {
    "wide": ((0, 0.82, 0), 5.61),
    "pond": ((-0.76, 0.15, 1.20), 3.12),
    "duck": ((-0.76, 0.37, 1.44), 1.72),
    "fence": ((-2.54, 0.45, 3.32), 1.65),
    "barn": ((1.55, 1.916, -1.52), 2.918),
    "feeder": ((-3.10, 1.02, 0.03), 1.86),
    "eggs": ((2.57, 0.59, 1.36), 1.79),
}

PINE = "#1f504e"
OCEAN = "#287582"
WHITE = "#fff4ce"
CORN = "#ffc133"
TIMBER = "#99522f"
CEDAR = "#d08546"
DARK = "#2c343f"
WATER = "#24bad2"
FOAM = "#bcfff1"
MOSS = "#6fa03f"
ROCK = "#9f9281"
POND = (-0.76, 1.32)
WATER_Y = 0.113


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def arrive(x):
    """Rapid easing with a small bounce when a part touches down."""
    x = min(1.0, max(0.0, x)) - 1
    return 1 + 2.4 * x**3 + 1.4 * x**2


def duck(m, pos, yaw, t, size=1.0, plumage="mallard"):
    """Draw a paddling bird with its waterline at pos. Facing +X at yaw zero."""
    body, wing, head, chest = {
        "mallard": ("#e1d9bd", "#96887f", "#0b6e59", "#974635"),
        "cream": ("#fff6d9", "#fbe8b9", "#fffbef", "#fff2d7"),
        "chick": ("#ffcf37", "#f1a52d", "#ffdc50", "#ffdf74"),
    }[plumage]
    bob = 0.014 * sin(t * 4.3)
    with m.group(pos, (0, -yaw, 0), size):
        with m.group((0, bob, 0), (0, 0, 0.035 * sin(t * 3))):
            m.ball((-0.045, 0.142, 0), (0.403, 0.225, 0.248), body)
            m.ball(
                (-0.374, 0.217, 0),
                (0.186, 0.095, 0.143),
                DARK if plumage == "mallard" else body,
                (0, 0, -0.45),
            )
            m.ball((0.185, 0.166, 0), (0.225, 0.213, 0.23), chest)
            m.cyl((0.225, 0.342, 0), 0.143, 0.093, WHITE if plumage == "mallard" else body)
            for side in (-1, 1):
                flap = side * (0.14 + 0.045 * sin(t * 4.3))
                m.ball((-0.106, 0.189, side * 0.181), (0.266, 0.13, 0.10), wing, (flap, 0, -0.14))
                if plumage == "mallard":
                    m.ball(
                        (-0.213, 0.167, side * 0.253),
                        (0.118, 0.046, 0.021),
                        "#244984",
                        (0, side * -0.09, -0.14),
                    )
                    m.ball((-0.092, 0.152, side * 0.274), (0.032, 0.042, 0.011), WHITE)
            # A swallow, a blink, and an occasional passing quack.
            peck = max(0, cos(t * 1.97)) ** 12
            look = 0.32 * sin(t * 1.19)
            with m.group((0.224, 0.37, 0), (0, look, -0.26 * peck)):
                m.ball((0.02, 0.115, 0), (0.239, 0.227, 0.222), head, n=16)
                m.ball((0.257, 0.096, 0), (0.142, 0.051, 0.114), "#ffac17", (0, 0, -0.11))
                m.ball(
                    (0.247, 0.057 - 0.022 * peck, 0),
                    (0.133, 0.031, 0.106),
                    "#f27720",
                    (0, 0, -0.12 - 0.23 * peck),
                )
                blink = max(0.08, 1 - max(0, sin(1.8 * t)) ** 420)
                for side in (-1, 1):
                    m.ball((0.148, 0.159, side * 0.183), (0.032, 0.043 * blink, 0.024), "#101925")
                    if blink > 0.65:
                        m.ball((0.16, 0.175, side * 0.204), 0.0105, "#ffffff", n=8)
                    if plumage == "chick":
                        m.ball((0.106, 0.095, side * 0.205), (0.046, 0.023, 0.012), "#ff9342")
        for i in (0, 1):
            phase = (t * 0.9 + i * 0.5) % 1
            wave = 0.31 + phase * 0.232
            with m.group((-0.17 - phase * 0.43, 0.007, 0), scale=(1.39 * wave, 0.6, 0.82 * wave)):
                m.ring((0, 0, 0), 1, 0.023, "#bbf5ec" if phase < 0.65 else "#68dfdd")


def flock(m, t, p):
    for i, (rx, rz, offset, scale, kind) in enumerate(
        (
            (0.83, 0.45, 0, 1.04, "mallard"),
            (1.78, 1.20, 2.75, 0.9, "cream"),
            (1.78, 1.20, 2.12, 0.53, "chick"),
            (1.78, 1.20, 1.67, 0.49, "chick"),
        )
    ):
        reveal = arrive((p - 0.18 - 0.022 * i) / 0.052)
        if reveal < 0.01:
            continue
        a = t * (0.44 if i == 0 else 0.33) + offset
        x = POND[0] + rx * sin(a)
        z = POND[1] + rz * cos(a)
        yaw = atan2(-rz * sin(a), rx * cos(a))
        duck(m, (x, WATER_Y + 0.72 * (1 - reveal), z), yaw, t + 2.1 * i, scale * reveal, kind)


def pond(m, t, p):
    """A carved earth lip, receding shades of water and wind-driven glints."""
    with m.group((POND[0], 0, POND[1]), scale=(1.24, 1, 1)):
        m.cyl((0, 0.02, 0), 2.14, 0.075, "#cc9d57", top=2.07, n=44)
        m.cyl((0, 0.063, 0), 2.04, 0.021, "#906748", n=44)
        flooded = smooth(p / 0.18)
        if flooded > 0.01:
            m.cyl((0, 0.09, 0), 1.986 * sqrt(flooded), 0.028, "#71e3d0", n=44)
            m.cyl((0, 0.108, 0), 1.838 * sqrt(flooded), 0.010, WATER, n=44)
    for i in range(25):
        theta = i * 2.399964
        r = 1.79 * sqrt((i + 1) / 25)
        if (r + 0.1) ** 2 > 3.76 * smooth(p / 0.18):
            continue
        a = sin(t * 2.2 + 17 * i)
        m.ball(
            (POND[0] + 1.24 * r * cos(theta) + 0.033 * a, WATER_Y + 0.001, POND[1] + r * sin(theta)),
            (0.08 + 0.053 * a, 0.004, 0.015),
            "#74e2e8" if i % 3 else FOAM,
            n=6,
        )
    for i in range(25):
        theta = i * 2.399964
        r = 0.16 + 0.055 * sin(44 * i)
        x, z = POND[0] + 2.52 * cos(theta), POND[1] + 2.035 * sin(theta)
        m.ball(
            (x, 0.064, z),
            (r, r * 0.76, r * 1.26),
            ("#b6a899", ROCK, "#d4c6a9", "#827c72")[i % 4],
            (0, -theta, 0),
            n=7,
        )
    # Short slatted ramp where the footpath meets the water.
    if p > 0.105:
        h = 0.508 * (1 - arrive((p - 0.105) / 0.06))
        with m.group((1.109, 0.137 + h, 0.079), (0, -0.723, 0)):
            for side in (-1, 1):
                m.box((side * 0.223, 0, 0), (0.059, 0.051, 0.806), TIMBER, (0.097, 0, 0))
            for j in range(5):
                m.box(
                    (0, 0.072 - 0.014 * j, -0.294 + 0.148 * j),
                    (0.601, 0.064, 0.128),
                    CEDAR if j % 2 else "#e9a450",
                    (0.097, 0, 0),
                )
    if p < 0.17:
        return
    for a in (1.82, 2.37, 3.97, 4.18, 5.57):
        x, z = POND[0] + 2.17 * cos(a), POND[1] + 1.72 * sin(a)
        m.cyl((x, WATER_Y + 0.01, z), 0.168, 0.021, "#69ab41", n=9)
        if a in (1.82, 3.97, 5.57):
            for j in range(5):
                b = tau * j / 5
                m.ball(
                    (x + 0.056 * cos(b), WATER_Y + 0.06, z + 0.056 * sin(b)),
                    (0.063, 0.043, 0.038),
                    "#ff92a7",
                    (0, -b, 0.56 * sin(b)),
                    n=6,
                )
            m.ball((x, WATER_Y + 0.095, z), 0.043, CORN, n=7)
    for a in (1.37, 2.55, 4.20):
        x, z = POND[0] + 2.55 * cos(a), POND[1] + 2.03 * sin(a)
        for i in range(3):
            top = (x + i * 0.12 + 0.055 * sin(2 * t + i), 0.41 + 0.12 * i, z + 0.07 * i)
            m.rod((x + i * 0.083, 0.081, z), top, 0.019, PINE, n=5)
            m.cyl(top, 0.036, 0.17, "#973e1e", n=7)


def tree(m, x, z, h, t, autumn=False):
    """A wind-swayed, clustered broadleaf canopy."""
    colors = (
        ("#dc7e25", "#f8a424", "#ffcb42", "#ffc431")
        if autumn
        else ("#267451", "#469545", "#77b644", "#8bc441")
    )
    with m.group((x, 0, z), scale=h):
        m.cyl((0, 0.25, 0), 0.058, 0.5, TIMBER, top=0.039, n=7)
        m.rod((-0.132, 0.494, 0.03), (0, 0.23, 0), 0.027, TIMBER, n=5)
        with m.group((0, 0.4, 0), (0, 0, 0.03 * sin(t * 2.24 + x))):
            for i, (a, b, c, r) in enumerate(
                (
                    (0, 0.17, 0, 0.262),
                    (-0.14, 0.21, 0.09, 0.187),
                    (0.123, 0.276, 0.07, 0.181),
                    (-0.04, 0.387, 0, 0.223),
                )
            ):
                m.ball((a, b, c), (r, 1.053 * r, r), colors[i], n=9)


def meadow(m, t):
    # Broken bands of ochre, topsoil and turf read even from the overhead shot.
    m.cyl((0, -0.72, 0), 4.34, 0.62, "#86553e", top=4.924, n=52)
    m.cyl((0, -0.414, 0), 4.917, 0.223, "#c5834c", top=4.985, n=52)
    m.cyl((0, -0.244, 0), 4.983, 0.141, MOSS, top=5.006, n=52)
    m.cyl((0, -0.09, 0), 5.006, 0.18, "#a7cc50", top=4.987, n=52)
    for i in range(30):
        a = i * 2.399964
        r = 4.746 + 0.179 * sin(3 * i)
        h = -0.57 + 0.171 * sin(3 * i)
        m.ball(
            (r * cos(a), h, r * sin(a)),
            (0.1, 0.074, 0.164),
            ("#bd8155", "#8e5942", "#87543d")[i % 3],
            (0, -a, 0),
            n=7,
        )
    for x, z, h, warm in (
        (-2.37, -2.93, 3.65, False),
        (-3.25, -2.28, 2.3, True),
        (-0.97, -3.91, 2.44, False),
        (3.71, -1.83, 2.57, False),
        (4.31, -0.73, 1.59, True),
        (-3.92, 1.38, 1.7, False),
        (3.93, 1.16, 1.35, False),
    ):
        tree(m, x, z, h, t, warm)
    # A pair of hay bales with sunlit stalks and two twine loops.
    for i in (0, 1):
        with m.group((-2.593 - 0.096 * i, 0.228 + 0.456 * i, -1.54), (0, -0.08 * i, 0)):
            m.box((0, 0, 0), (0.628, 0.45, 0.495), "#f5b634")
            for d in (-1, 1):
                m.box((0.165 * d, 0, 0), (0.039, 0.464, 0.511), TIMBER)
                m.box((0, 0.076 * d, 0.253), (0.617, 0.016, 0.01), "#ffdf71")
    # Crops and rows of turned soil.
    for i in range(3):
        x = -1.689 + 0.49 * i
        m.ball((x, 0.017, -2.074), (0.22, 0.095, 1.011), "#ad703f")
        for j in range(4):
            z = -2.77 + 0.442 * j
            m.ball((x, 0.125, z), 0.139, ("#f68226", "#ffbe35", "#e55231")[i], n=8)
            m.ball((x, 0.253, z), (0.156, 0.077, 0.108), "#498c38", (0.11, 0.28 * j, 0.23), n=6)
    # The farm path is split into a row of flat flagstones.
    for i in range(5):
        m.ball(
            (1.155 + 0.162 * i, 0.018, -0.283 + i * 0.372),
            (0.35, 0.037, 0.198),
            ("#e5b771", "#efcc8b")[i % 2],
            (0, 0.56, 0),
            n=9,
        )
    for i in range(24):
        a = 2.399964 * i
        r = 4.596 + 0.153 * sin(i * 17)
        x, z = r * cos(a), r * sin(a)
        for j in (-1, 0, 1):
            m.ball(
                (x + j * 0.129, 0.126, z),
                (0.144, (0.22 if j == 0 else 0.153), 0.148),
                ("#4c923b", "#65a53d", "#94bb35")[j + 1],
                (0, 0, -0.432 * j),
                n=7,
            )
        if i % 3 == 0:
            for j in range(3):
                m.ball(
                    (x + 0.13 * (j - 1), 0.261 + 0.063 * (j % 2), z + 0.079),
                    0.057,
                    (WHITE, CORN, "#ff7151")[(i + j) % 3],
                    n=6,
                )
    for i in range(15):
        a = 2.399964 * i
        r = 3.86 + 0.082 * sin(i * 17)
        x, z = r * cos(a), r * sin(a)
        if (x > 0 and z < 0) or (2 < x < 3.48) or (x < -3 and z < 0):
            continue
        for j in (-1, 0, 1):
            m.cyl(
                (x + 0.057 * j, 0.091, z),
                0.042,
                0.187 + 0.032 * j,
                MOSS,
                (0.113, 0, -0.309 * j),
                top=0,
                n=4,
            )


def fence(m, p):
    """Sequential stepped post landings, then paired rails bridging each gap."""
    angles = [0.991 + i * 0.205 for i in range(14)] + [5.613 + i * 0.213 for i in range(5)]
    last = None
    for i, a in enumerate(angles):
        u = (p - 0.3 - i * 0.00715) / 0.026
        if u <= 0:
            break
        x, z = 4.196 * cos(a), 4.196 * sin(a)
        y = (1 - arrive(u)) * 1.04
        m.box((x, y + 0.363, z), (0.141, 0.74, 0.141), CEDAR, (0, -a, 0))
        m.box((x, y + 0.724, z), (0.159, 0.071, 0.159), WHITE, (0, -a, 0))
        if last is not None and i != 14 and u > 0.19:
            x0, z0 = last
            d = sqrt((x - x0) ** 2 + (z - z0) ** 2)
            r = smooth((u - 0.19) / 0.81)
            for h in (0.269, 0.547):
                m.box(
                    (x0 + r * (x - x0) * 0.5, h + 0.43 * y, z0 + r * (z - z0) * 0.5),
                    (d * r, 0.107, 0.083),
                    "#edac63",
                    (0, -atan2(z - z0, x - x0), 0),
                )
        last = (x, z)


def barn(m, t, p):
    """Fitted siding, a two-piece standing-seam roof and a working turbine."""
    if p <= 0.46:
        return
    walls = arrive((p - 0.46) / 0.061)
    with m.group((1.55, 0, -1.84), scale=(1, max(0.01, walls), 1)):
        m.box((0, 0.081, 0), (3.116, 0.162, 2.722), "#8a7565")
        m.box((0, 1.016, 0), (3, 1.794, 2.56), "#b82e24")
        for i in range(16):
            x = (i - 7.5) * 0.186
            c = ("#db3927", "#e44b30", "#cb3226")[i % 3]
            m.box((x, 1.01, 1.299), (0.176, 1.857, 0.051), c)
        for side in (-1, 1):
            for i in range(14):
                m.box(
                    (side * 1.502, 1.012, (i - 6.5) * 0.182),
                    (0.061, 1.803, 0.171),
                    ("#d03829", "#e84d2d")[i % 2],
                )
            for z in (-1.29, 1.29):
                m.box((side * 1.49, 0.983, z), (0.133, 1.781, 0.124), WHITE)
            m.tri(
                (-1.5, 1.911, side * 1.291),
                (1.5, 1.911, side * 1.291),
                (0, 2.991, side * 1.291),
                "#d23827",
            )
            m.box((0, 1.921, side * 1.329), (3.206, 0.117, 0.103), WHITE)
            # Interior mullions of the loft window.
            m.box((0, 2.319, side * 1.313), (0.516, 0.515, 0.061), WHITE)
            m.box((0, 2.319, side * 1.346), (0.428, 0.429, 0.027), PINE)
            for d in (0, pi / 2):
                m.box((0, 2.319, side * 1.369), (0.434, 0.036, 0.035), WHITE, (0, 0, d))
            for z in (-0.55, 0.55):
                m.box((side * 1.55, 1.209, z), (0.075, 0.696, 0.629), WHITE)
                m.box((side * 1.593, 1.209, z), (0.035, 0.586, 0.513), PINE)
                m.box((side * 1.622, 1.209, z), (0.033, 0.025, 0.526), WHITE)
                m.box((side * 1.622, 1.209, z), (0.03, 0.607, 0.025), WHITE)
        # Tall double doors and small coop hatch.
        for x, w, h in ((-0.327, 1.52, 1.599), (1.02, 0.696, 1.07)):
            m.box((x, h / 2 + 0.025, 1.375), (w + 0.151, h + 0.089, 0.125), WHITE)
            m.box((x, h / 2 + 0.025, 1.451), (w, h, 0.076), DARK)
        for side in (-1, 1):
            x = -0.327 + 0.382 * side
            m.box((x, 0.843, 1.487), (0.727, 1.554, 0.052), "#9b2820")
            m.box((x, 0.843, 1.523), (0.067, 1.623, 0.044), WHITE, (0, 0, -side * 0.441))
            m.box((-0.327 + side * 0.101, 0.814, 1.589), (0.049, 0.196, 0.055), DARK)
        m.box((-0.327, 0.844, 1.536), (0.067, 1.579, 0.041), WHITE)
        m.box((1.02, 1.161, 1.459), (0.96, 0.052, 0.325), OCEAN, (0.26, 0, 0))
        # An egg-shaped sign above the collection hatch.
        m.ball((1.02, 1.531, 1.349), (0.134, 0.183, 0.048), WHITE)
    for side in (-1, 1):
        if p <= 0.52 + side * 0.007:
            continue
        drop = 1.52 * (1 - arrive((p - 0.52 - side * 0.007) / 0.053))
        with m.group((1.55 + side * 0.835, 2.441 + drop, -1.84), (0, 0, -side * 0.624)):
            m.box((0, 0, 0), (2.079, 0.118, 3.051), "#205062")
            for i in range(10):
                m.box((0, 0.076, (i - 4.5) * 0.321), (2.06, 0.033, 0.038), "#377485")
            m.box((0, 0, 1.545), (2.092, 0.124, 0.091), WHITE)
    if p > 0.561:
        drop = 1.042 * (1 - arrive((p - 0.561) / 0.039))
        m.box((1.55, 3.104 + drop, -1.841), (0.188, 0.108, 3.174), OCEAN)
        with m.group((1.55, 3.141 + drop, -2.18)):
            m.box((0, 0.203, 0), (0.521, 0.519, 0.52), WHITE)
            for side in (-1, 1):
                m.box((0, 0.223, side * 0.265), (0.347, 0.31, 0.021), DARK)
                m.box((side * 0.265, 0.223, 0), (0.021, 0.31, 0.347), DARK)
            m.cyl((0, 0.642, 0), 0.534, 0.409, "#1c5362", (0, pi / 4, 0), top=0, n=4)
            m.cyl((0, 1.085, 0), 0.026, 0.64, DARK)
            with m.group((0, 1.313, 0), (0, 0.286 + 0.37 * sin(1.6 * t), 0)):
                m.tri((0, 0, 0), (0.456, 0.038, 0), (0, -0.208, 0), CORN)


def feeder(m, t, p):
    """A gravity hopper. Grains launch along separate parabolic paths."""
    if p <= 0.60:
        return
    r = max(0.01, arrive((p - 0.6) / 0.062))
    with m.group((-3.49, 0, -0.241), (0, -0.61, 0), (1, r, 1)):
        # Legs and output spout.
        for x in (-0.311, 0.311):
            for z in (-0.311, 0.311):
                m.box((x, 0.606, z), (0.11, 1.213, 0.11), PINE)
                m.box((x, 0.053, z), (0.19, 0.106, 0.19), "#948575")
            m.rod((x, 0.337, -0.311), (x, 0.837, 0.311), 0.042, OCEAN)
        m.cyl((0, 0.762, 0), 0.139, 0.234, DARK)
        with m.group((0.641, 0.568, 0), (0, 0, -0.235)):
            m.box((0, 0, 0), (1.48, 0.08, 0.274), "#e69134")
            for side in (-1, 1):
                m.box((0, 0.057, side * 0.139), (1.48, 0.13, 0.04), CORN)
        if p < 0.651:
            return
        drop = 1.424 * (1 - arrive((p - 0.651) / 0.069))
        with m.group((0, drop, 0), (0, 0.915, 0)):
            m.cyl((0, 1.021, 0), 0.139, 0.434, "#e08b22", top=0.509)
            m.cyl((0, 1.641, 0), 0.509, 0.809, CORN)
            m.cyl((0, 2.07, 0), 0.559, 0.141, PINE)
            m.cyl((0, 2.261, 0), 0.543, 0.27, OCEAN, top=0.167)
            m.ball((0, 2.408, 0), 0.106, "#e34c27")
            for y in (1.244, 1.968):
                m.cyl((0, y, 0), 0.527, 0.066, WHITE)
            m.box((0, 1.598, 0.507), (0.212, 0.532, 0.041), DARK)
            m.box((0, 1.55, 0.538), (0.132, 0.318, 0.034), "#79e6d3")
            for i in range(4):
                m.box((-0.044, 1.42 + 0.109 * i, 0.567), (0.092, 0.019, 0.023), WHITE)
            m.rod((0, 0.888, 0.109), (0, 0.888, 0.331), 0.041, DARK)
            with m.group((0, 0.888, 0.331), (0, 0, -3.1 * t)):
                m.ring((0, 0, 0), 0.217, 0.032, "#f2401e", (pi / 2, 0, 0))
                for angle in (0, pi / 2):
                    m.box((0, 0, 0), (0.44, 0.038, 0.041), "#d52a27", (0, 0, angle))
                m.ball((0, 0, 0), 0.074, WHITE)
        if p > 0.713:
            for i in range(13):
                f = (1.3 * t + i / 13) % 1
                off = max(f - 0.696, 0)
                y = 0.793 - 0.454 * f - 2.61 * off * off
                m.ball(
                    (1.903 * f, y, 0.063 * sin(57 * i)),
                    (0.053, 0.032, 0.036),
                    CORN if i % 2 else WHITE,
                    (0, f * 3.41, 0),
                    n=6,
                )


def egg(m, pos, size=1.0, tilt=0.0):
    with m.group(pos, (tilt, 0, 0), size):
        m.ball((0, 0, 0), (0.135, 0.181, 0.135), "#fff7d8", n=16)


def conveyor(m, t, p):
    """Move individual eggs from the hatch down a belt into the collecting box."""
    if p <= 0.76:
        return
    k = max(0.011, arrive((p - 0.76) / 0.063))
    with m.group((2.57, 0, 0), scale=(1, k, 1)):
        for z in (-0.03, 0.95, 1.97):
            for side in (-1, 1):
                m.box((side * 0.285, 0.284, z), (0.089, 0.568, 0.12), PINE)
                m.box((side * 0.285, 0.035, z), (0.149, 0.07, 0.18), OCEAN)
        m.box((0, 0.57, 0.948), (0.546, 0.174, 2.497), "#31434c")
        for i in range(12):
            z = -0.298 + ((i * 0.208 + 0.78 * t) % 2.496)
            m.box((0, 0.663, z), (0.532, 0.031, 0.065), "#7fabb0")
        for side in (-1, 1):
            m.box((side * 0.303, 0.597, 0.948), (0.08, 0.206, 2.561), "#258595")
            m.box((side * 0.303, 0.714, 0.948), (0.096, 0.042, 2.544), "#f5c941")
            for i in range(5):
                z = i * 0.507
                m.rod((side * 0.33, 0.561, z), (side * 0.399, 0.561, z), 0.082, OCEAN)
                m.box((side * 0.409, 0.561, z), (0.036, 0.125, 0.033), WHITE, (t * 4, 0, 0))
        if p < 0.803:
            return
        with m.group((0, 1.265 * (1 - arrive((p - 0.803) / 0.044)), 2.679)):
            m.box((0, 0.191, 0), (0.975, 0.376, 0.843), TIMBER)
            for i in range(3):
                for side in (-1, 1):
                    m.box((side * 0.488, 0.082 + 0.173 * i, 0), (0.076, 0.146, 0.971), CEDAR)
                    m.box((0, 0.082 + 0.173 * i, side * 0.453), (0.974, 0.146, 0.067), "#e9a450")
            for i in range(6):
                egg(m, (-0.285 + 0.277 * (i % 3), 0.476, 0.122 - 0.305 * (i // 3)), 0.896, sin(58 * i))
        if p > 0.829:
            for i in range(5):
                dist = (0.78 * t + i * 0.624) % 3.12
                off = max(0, dist - 2.355)
                if off > 0.47:
                    continue
                egg(m, (0, 0.855 - 2.6 * off**2, -0.212 + dist), 1, 0.287 + 5.219 * off)


def butterfly(m, t, pos, scale):
    """A looping flight path and paired fore- and hindwings."""
    with m.group(pos, (0, -0.44 * sin(t), 0), scale):
        m.ball((0, 0, 0), (0.036, 0.032, 0.116), DARK, n=7)
        for side in (-1, 1):
            with m.group(rot=(0, 0, side * (0.534 + 0.804 * sin(19 * t)))):
                for z, rx, rz, col in ((0.042, 0.132, 0.091, "#ff4e33"), (-0.081, 0.101, 0.067, CORN)):
                    m.ball((rx * side, 0, z), (rx, 0.019, rz), col, n=7)
                m.ball((0.199 * side, 0.014, 0.049), (0.039, 0.014, 0.044), WHITE, n=7)


def build(m, t, p, focus):
    meadow(m, t)
    pond(m, t, p)
    flock(m, t, p)
    fence(m, p)
    barn(m, t, p)
    feeder(m, t, p)
    conveyor(m, t, p)
    butterfly(
        m,
        t,
        (-1.89 + 0.74 * sin(1.61 * t), 0.75 + 0.173 * cos(2.4 * t), -1.08 + 0.39 * cos(1.1 * t)),
        0.72,
    )
    butterfly(
        m,
        t + 1.0,
        (3.75 + 0.36 * cos(1.36 * t), 1.57 + 0.214 * sin(2.21 * t), 1.65 + 0.571 * sin(0.73 * t)),
        0.87,
    )
