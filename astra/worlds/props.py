"""Procedural stage assets. Feet at y=0, faces +Z. Time is in seconds."""

from math import cos, sin, pi, tau
from .kit import cable

PROPS = {}
HINTS = {}


def _asset(hint):
    def register(fn):
        PROPS[fn.__name__] = fn
        HINTS[fn.__name__] = hint
        return fn

    return register


STEEL = "#334766"
RUBBER = "#202936"
SILVER = "#aec4ce"
GLASS = "#3f88ae"
WHITE = "#fff1cf"
GOLD = "#ffbc37"
BRICK = "#c44d31"
RED = "#ed4934"
BLUE = "#17889c"
WOOD = "#ae6040"
PLANK = "#e29950"
GREEN = "#2c8c55"
LEAF = "#85bb42"
WATER = "#30c5e0"
FRONT = (pi / 2, 0, 0)
SIDE = (0, 0, pi / 2)


def _dial(m, center, radius, angle, count=12):
    with m.group(center, scale=radius):
        m.cyl((0, 0, 0), 1, 0.25, STEEL, FRONT, n=32)
        m.cyl((0, 0, 0.141), 0.94, 0.05, WHITE, FRONT, n=32)
        for i in range(count):
            a = i * tau / count
            m.box((0.78 * sin(a), 0.78 * cos(a), 0.17), (0.055, 0.145, 0.018), STEEL, (0, 0, -a))
        with m.group(rot=(0, 0, -angle)):
            m.box((0, 0.27, 0.20), (0.074, 0.84, 0.04), RED)
        m.ball((0, 0, 0.22), 0.093, GOLD)


def _steam(m, center, t):
    for i in range(4):
        u = (1.16 * t + i / 4) % 1
        radius = 0.013 + 0.055 * sin(u * pi)
        x, y, z = center
        m.ball((x + 0.16 * u * u, y + 0.39 * u, z + 0.02 * sin(i + u * 5)), radius, "#e9e6d6", n=7)


@_asset("1.42×1.3×1.3 mill house with a turning wooden waterwheel")
def watermill(m, t):
    m.box((0, 0.46, -0.12), (1.16, 0.92, 0.8), WHITE)
    for side in (-1, 1):
        m.box((side * 0.33, 1.04, -0.12), (0.80, 0.09, 1.03), BRICK, (0, 0, -side * 0.46))
        m.box((side * 0.533, 0.48, 0.299), (0.07, 0.95, 0.07), WOOD)
        m.box((side * 0.59, 0.52, -0.12), (0.04, 0.38, 0.32), GLASS)
        m.box((side * 0.605, 0.52, -0.12), (0.04, 0.039, 0.32), WHITE)
    m.tri((-0.55, 0.89, 0.283), (0.55, 0.89, 0.283), (0, 1.21, 0.283), PLANK)
    m.box((0, 0.85, 0.31), (1.14, 0.081, 0.064), WOOD)
    m.cyl((0, 0.46, 0.39), 0.07, 0.36, STEEL, FRONT)
    with m.group((0, 0.46, 0.446), (0, 0, -0.74 * t)):
        for z in (-0.074, 0.074):
            m.ring((0, 0, z), 0.37, 0.037, WOOD, FRONT)
        for i in range(12):
            with m.group(rot=(0, 0, i * pi / 6)):
                m.box((0, 0.395, 0), (0.08, 0.096, 0.226), PLANK)
                if i % 2:
                    m.box((0, 0.193, 0), (0.052, 0.38, 0.06), WOOD)
        m.cyl((0, 0, 0.105), 0.093, 0.048, GOLD, FRONT, n=8)


@_asset("1.7×1.9×1.2 Dutch tower mill with red sails")
def windmill(m, t):
    m.cyl((0, 0.59, 0), 0.45, 1.18, WHITE, top=0.272, n=12)
    m.cyl((0, 1.31, 0), 0.41, 0.34, BRICK, top=0.04, n=12)
    m.cyl((0, 0.07, 0), 0.47, 0.14, WOOD, n=12)
    m.box((0, 0.18, 0.425), (0.221, 0.36, 0.06), BLUE)
    m.ball((0.067, 0.16, 0.46), 0.024, GOLD)
    for a in (-1.2, 1.2):
        with m.group(rot=(0, a, 0)):
            m.box((0, 0.7, 0.339), (0.164, 0.248, 0.045), GLASS)
            m.box((0, 0.7, 0.374), (0.164, 0.026, 0.018), WHITE)
    m.cyl((0, 1, 0.36), 0.06, 0.46, WOOD, FRONT)
    with m.group((0, 1, 0.543), (0, 0, t * 0.84 + 0.48)):
        for i in range(4):
            with m.group(rot=(0, 0, i * pi / 2)):
                m.box((0, 0.42, 0), (0.05, 0.84, 0.056), WOOD)
                m.box((0.095, 0.526, 0), (0.17, 0.607, 0.036), RED)
                for j in range(4):
                    m.box((0.099, 0.31 + j * 0.14, 0.019), (0.16, 0.026, 0.025), WHITE)
        m.ball((0, 0, 0.01), 0.096, GOLD)


@_asset("1.6×2.2×0.64 rotating wind turbine")
def turbine(m, t):
    m.cyl((0, 0.05, 0), 0.24, 0.1, STEEL)
    m.cyl((0, 0.74, 0), 0.093, 1.36, WHITE, top=0.051)
    m.cyl((0, 0.2, 0), 0.099, 0.2, BLUE)
    m.box((0, 1.43, 0), (0.18, 0.154, 0.36), SILVER)
    with m.group((0, 1.43, 0.21), (0, 0, -1.66 * t)):
        for i in range(3):
            with m.group(rot=(0, 0, i * tau / 3)):
                m.cyl((0, 0.35, 0), 0.071, 0.7, WHITE, top=0.02, n=7)
                m.cyl((0, 0.727, 0), 0.02, 0.055, RED, top=0.012, n=7)
        m.ball((0, 0, 0.025), (0.107, 0.107, 0.144), WHITE)


@_asset("1.6×1.0×1.2 tracking solar array")
def solar_panel(m, t):
    m.cyl((0, 0.056, 0), 0.22, 0.112, STEEL)
    m.cyl((0, 0.289, 0), 0.056, 0.472, SILVER)
    with m.group((0, 0.539, 0), (0.5 + 0.13 * sin(t), 0.18 * sin(0.63 * t), 0)):
        m.box((0, 0, 0), (1.36, 0.08, 0.87), SILVER)
        for i in range(6):
            for j in range(4):
                col = ("#254578", "#26579b", "#3377b8")[(i + j) % 3]
                m.box(((i - 2.5) * 0.218, 0.046, (j - 1.5) * 0.207), (0.208, 0.018, 0.197), col)


@_asset("1.2×1.9×0.9 steam boiler with a pressure gauge")
def boiler(m, t):
    m.cyl((0, 0.15, 0), 0.39, 0.30, STEEL)
    m.cyl((0, 0.67, 0), 0.357, 0.77, BLUE)
    m.ball((0, 1, 0), (0.355, 0.194, 0.355), BLUE)
    for y in (0.34, 0.97):
        m.cyl((0, y, 0), 0.377, 0.06, GOLD)
    for i in range(5):
        m.box(((i - 2) * 0.053, 0.147, 0.382), (0.035, 0.13, 0.023), GOLD if sin(i + t * 8) > 0 else RED)
    _dial(m, (0, 0.65, 0.381), 0.2, 0.36 + 0.8 * sin(2 * t))
    cable(
        m,
        [(0.29, 0.44, 0), (0.536, 0.44, 0), (0.536, 1.26, 0), (0.16, 1.26, 0), (0.16, 1.09, 0)],
        0.056,
        BRICK,
    )
    m.cyl((-0.14, 1.241, 0), 0.075, 0.252, STEEL)
    m.cyl((-0.14, 1.354, 0), 0.099, 0.067, SILVER)
    _steam(m, (-0.14, 1.4, 0), t)


@_asset("1.4×0.5×0.5 flanged horizontal pipe with moving flow chevrons")
def pipe(m, t):
    m.cyl((0, 0.23, 0), 0.156, 1.4, BLUE, SIDE)
    for side in (-1, 1):
        x = 0.637 * side
        m.cyl((x, 0.23, 0), 0.23, 0.069, STEEL, SIDE)
        for i in range(8):
            a = i * pi / 4
            m.cyl((x, 0.23 + 0.19 * sin(a), 0.19 * cos(a)), 0.019, 0.110, SILVER, SIDE, n=6)
    for i in range(3):
        x = -0.446 + 0.9 * ((t * 0.64 + i / 3) % 1)
        for sign in (-1, 1):
            m.rod((x - 0.074, 0.23 + 0.074 * sign, 0.15), (x, 0.23, 0.164), 0.023, GOLD)


@_asset("1.4×1.0×0.7 red hand valve on a horizontal pipe")
def valve(m, t):
    pipe(m, t)
    m.ball((0, 0.233, 0), 0.229, BLUE)
    m.cyl((0, 0.516, 0), 0.107, 0.277, STEEL)
    m.cyl((0, 0.716, 0), 0.046, 0.29, SILVER)
    with m.group((0, 0.84 + 0.043 * sin(t), 0), (0, 1.82 * sin(t), 0)):
        m.ring((0, 0, 0), 0.286, 0.045, RED)
        for i in range(3):
            m.box((0, 0, 0), (0.571, 0.048, 0.051), RED, (0, i * pi / 3, 0))
        m.cyl((0, 0, 0), 0.086, 0.098, GOLD, n=6)
        m.ball((0.286, 0.045, 0), 0.033, WHITE)


@_asset("1.5×1.1×1.5 stone basin with animated fountain jets")
def fountain(m, t):
    m.cyl((0, 0.115, 0), 0.62, 0.23, SILVER, top=0.71, n=32)
    m.ring((0, 0.23, 0), 0.676, 0.048, WHITE)
    m.cyl((0, 0.244, 0), 0.627, 0.026, WATER, n=32)
    m.cyl((0, 0.412, 0), 0.16, 0.327, WHITE, top=0.078)
    m.ball((0, 0.575, 0), 0.112, GOLD)
    for j in range(5):
        a = j * tau / 5
        for k in range(9):
            u = (k / 9 + t * 1.22 + j * 0.3) % 1
            m.ball(
                (0.51 * u * cos(a), 0.642 + 1.7 * u - 2.07 * u * u, 0.51 * u * sin(a)),
                (0.033, 0.065, 0.033),
                WATER if k % 3 else "#b4f4ff",
                n=7,
            )


def _axle(m, z, r, t, x=0.315, color=GOLD):
    m.cyl((0, r, z), r * 0.25, x * 2, STEEL, SIDE, n=8)
    for side in (-1, 1):
        with m.group((x * side, r, z), (0.9 * t / r, 0, 0)):
            m.cyl((0, 0, 0), r, 0.144, RUBBER, SIDE, n=16)
            m.cyl((0.07 * side, 0, 0), r * 0.627, 0.043, color, SIDE, n=16)
            m.cyl((0.094 * side, 0, 0), r * 0.26, 0.028, SILVER, SIDE, n=6)
            m.box((0.095 * side, 0, 0), (0.024, 0.94 * r, 0.037), WHITE)


def _cab(m, z, y, color):
    m.box((0, y, z), (0.527, 0.37, 0.429), GLASS)
    for x in (-0.25, 0.25):
        for dz in (-0.2, 0.2):
            m.box((x, y, z + dz), (0.055, 0.42, 0.054), color)
    m.box((0, y + 0.207, z), (0.624, 0.067, 0.534), WHITE)


def _bumper(m, z, y):
    m.box((0, y, z), (0.599, 0.102, 0.11), STEEL)
    for side in (-1, 1):
        m.cyl((0.19 * side, y + 0.106, z), 0.061, 0.07, GOLD, FRONT)


@_asset("0.9×1.0×1.5 green tractor with rolling tires")
def tractor(m, t):
    _axle(m, -0.335, 0.3, t, 0.34)
    _axle(m, 0.412, 0.175, t)
    m.box((0, 0.389, 0.012), (0.531, 0.271, 1.148), GREEN)
    m.box((0, 0.541, 0.308), (0.435, 0.225, 0.612), LEAF)
    _cab(m, -0.32, 0.734, GREEN)
    _bumper(m, 0.637, 0.318)
    for i in range(-2, 3):
        m.box((i * 0.047, 0.51, 0.62), (0.022, 0.183, 0.025), STEEL)
    m.cyl((0.142, 0.789, 0.231), 0.038, 0.31, STEEL)
    m.cyl((0.142, 0.94, 0.231), 0.053, 0.042, RUBBER)


@_asset("0.9×0.95×1.7 red delivery truck on six wheels")
def truck(m, t):
    for z in (-0.546, -0.22, 0.549):
        _axle(m, z, 0.143, t)
    m.box((0, 0.292, 0), (0.57, 0.168, 1.54), STEEL)
    m.box((0, 0.443, 0.523), (0.616, 0.225, 0.51), RED)
    _cab(m, 0.514, 0.679, RED)
    m.box((0, 0.627, -0.281), (0.672, 0.598, 0.988), WHITE)
    for side in (-1, 1):
        m.box((0.339 * side, 0.584, -0.281), (0.021, 0.091, 0.982), BLUE)
        m.box((0.339 * side, 0.685, -0.281), (0.021, 0.063, 0.982), GOLD)
        m.box((side * 0.204, 0.701, 0.731), (0.088, 0.022, 0.034), SILVER)
    _bumper(m, 0.792, 0.301)


@_asset("0.9×1.5×1.6 steam locomotive with animated exhaust")
def train(m, t):
    for z in (-0.5, -0.02, 0.429):
        _axle(m, z, 0.20, t, color=RED)
    m.box((0, 0.359, 0), (0.637, 0.14, 1.48), RED)
    m.cyl((0, 0.603, 0.198), 0.247, 0.972, BLUE, FRONT)
    for z in (-0.132, 0.106, 0.369):
        m.cyl((0, 0.603, z), 0.26, 0.043, GOLD, FRONT)
    m.cyl((0, 0.603, 0.706), 0.225, 0.074, STEEL, FRONT)
    m.cyl((0, 0.603, 0.749), 0.099, 0.051, GOLD, FRONT)
    m.box((0, 0.592, -0.494), (0.562, 0.38, 0.43), BRICK)
    _cab(m, -0.495, 0.932, RED)
    m.cyl((0, 0.952, 0.438), 0.083, 0.292, STEEL, top=0.149)
    m.cyl((0, 1.1, 0.438), 0.166, 0.064, RED)
    _steam(m, (0, 1.12, 0.438), t)


@_asset("0.9×1.3×1.6 bobbing tugboat and fenders")
def boat(m, t):
    with m.group((0, 0.075 + 0.038 * sin(t * 2.4), 0), (0, 0, 0.042 * sin(1.35 * t))):
        with m.group(scale=(0.757, 1, 1.453)):
            m.cyl((0, 0.175, 0), 0.377, 0.35, RED, top=0.523, n=12)
            m.cyl((0, 0.356, 0), 0.536, 0.071, WHITE, n=12)
        _cab(m, 0.035, 0.575, BLUE)
        m.cyl((0, 0.65, -0.377), 0.108, 0.47, STEEL)
        m.cyl((0, 0.847, -0.377), 0.113, 0.06, RED)
        for side in (-1, 1):
            for z in (-0.298, 0.22):
                m.ring((0.369 * side, 0.27, z), 0.099, 0.034, RUBBER, SIDE)
        m.cyl((0, 0.943, 0), 0.026, 0.324, STEEL)
        m.tri((0, 0.94, 0), (0, 1.11, 0), (0.213, 1.024, 0.054 * sin(4 * t)), GOLD)


@_asset("1.9×0.8×1.6 red propeller airplane on landing gear")
def plane(m, t):
    _axle(m, 0.25, 0.102, t, 0.182)
    m.cyl((0, 0.238, 0), 0.035, 0.3, STEEL)
    m.ball((0, 0.422, -0.079), (0.174, 0.177, 0.704), RED)
    m.ball((0, 0.524, 0.041), (0.131, 0.146, 0.229), GLASS)
    m.box((0, 0.37, 0.122), (1.763, 0.068, 0.308), WHITE)
    m.box((0, 0.442, -0.577), (0.65, 0.059, 0.18), WHITE)
    m.ball((0, 0.517, -0.605), (0.046, 0.221, 0.121), RED)
    for side in (-1, 1):
        m.box((0.842 * side, 0.37, 0.122), (0.134, 0.072, 0.311), RED)
    m.cyl((0, 0.422, 0.606), 0.125, 0.125, STEEL, FRONT)
    with m.group((0, 0.422, 0.69), (0, 0, t * 13)):
        m.ball((0, 0, 0), (0.054, 0.356, 0.03), RUBBER)
        m.ball((0, 0, 0.028), 0.078, GOLD)


@_asset("0.7×1.1×0.4 sunflower swaying in the breeze")
def flower(m, t):
    with m.group(rot=(0, 0, 0.098 * sin(1.8 * t))):
        m.cyl((0, 0.399, 0), 0.029, 0.798, GREEN)
        for s in (-1, 1):
            m.ball((s * 0.134, 0.354 + s * 0.116, 0), (0.186, 0.073, 0.055), LEAF, (0, 0, s * 0.45), n=8)
        with m.group((0, 0.81, 0), (-0.224, 0, 0.042 * sin(3 * t))):
            for i in range(12):
                a = i * tau / 12
                m.ball(
                    (0.183 * sin(a), 0.183 * cos(a), 0),
                    (0.068, 0.111, 0.041),
                    GOLD if i % 2 else "#ffda45",
                    (0, 0, -a),
                    n=8,
                )
            m.ball((0, 0, 0.022), (0.15, 0.15, 0.07), "#793e24")
            for i in range(7):
                m.ball((0.091 * sin(i * tau / 7), 0.091 * cos(i * tau / 7), 0.08), 0.014, PLANK, n=6)


@_asset("1.5×1.5×0.6 bamboo stand with fluttering leaves")
def bamboo(m, t):
    for i in (-1, 0, 1):
        with m.group((i * 0.182, 0, abs(i) * 0.088), (0, 0, -i * 0.157 + 0.021 * sin(2 * t + i))):
            for j in range(5 - abs(i)):
                y = 0.267 * j
                m.cyl((0, y + 0.1335, 0), 0.065, 0.267, GREEN, top=0.056, n=8)
                m.cyl((0, y + 0.254, 0), 0.069, 0.027, LEAF, n=8)
                if j > 1:
                    side = -1 if (i + j) % 2 else 1
                    m.ball(
                        (0.142 * side, y + 0.30, 0.034),
                        (0.206, 0.052, 0.062),
                        LEAF,
                        (0, -0.14, side * (0.32 + 0.21 * sin(3 * t + j))),
                        n=7,
                    )


@_asset("0.91×1.1×0.86 red apple with moving leaf")
def apple(m, t):
    for side in (-1, 1):
        m.ball((side * 0.127, 0.423, 0), (0.311, 0.422, 0.396), RED, (0, 0, -side * 0.14), n=16)
    m.rod((0, 0.694, 0), (0.084, 1.015, 0), 0.036, WOOD)
    m.ball((-0.119, 0.95, 0), (0.206, 0.074, 0.088), LEAF, (0.65, 0, -0.38 + 0.12 * sin(2 * t)))
    m.ball((-0.143, 0.577, 0.365), (0.074, 0.114, 0.024), "#ffa268", (-0.36, 0, -0.2))


@_asset("0.64×1.45×0.64 warm lamp on pedestal")
def lamp(m, t):
    m.cyl((0, 0.054, 0), 0.229, 0.108, STEEL, top=0.174)
    m.cyl((0, 0.584, 0), 0.038, 1.075, STEEL)
    m.cyl((0, 0.845, 0), 0.155, 0.102, GOLD)
    m.ball((0, 1.025, 0), (0.181, 0.21, 0.181), "#ffda65" if sin(4 * t) < 0.5 else "#ffe693")
    for i in range(4):
        a = i * pi / 2 + pi / 4
        m.cyl((0.184 * cos(a), 1.028, 0.184 * sin(a)), 0.018, 0.37, STEEL)
    m.cyl((0, 1.289, 0), 0.315, 0.204, STEEL, top=0.043, n=8)
    m.ball((0, 1.386, 0), 0.052, GOLD)


@_asset("1.2×1.2×0.52 analog clock with sweeping second hand")
def clock(m, t):
    for s in (-1, 1):
        m.rod((s * 0.345, 0.025, 0.137), (s * 0.18, 0.326, 0), 0.057, STEEL)
        m.rod((s * 0.345, 0.025, -0.137), (s * 0.18, 0.326, 0), 0.057, STEEL)
        m.ball((s * 0.355, 0.997, 0), (0.217, 0.136, 0.211), BLUE, (0, 0, -s * 0.65))
    _dial(m, (0, 0.564, 0), 0.524, t * tau / 60)
    for a, h in ((-0.98 + t * tau / 43200, 0.225), (0.62 + t * tau / 3600, 0.342)):
        m.rod((0, 0.564, 0.128), (h * sin(a), 0.564 + h * cos(a), 0.128), 0.021, STEEL)
    m.ball((0, 0.564, 0.151), 0.045, GOLD)


@_asset("1.5×0.95×0.57 wooden park bench with perched bird")
def bench(m, t):
    for x in (-0.558, 0.558):
        for z in (-0.184, 0.184):
            m.cyl((x, 0.21, z), 0.037, 0.42, STEEL)
        m.box((x, 0.376, 0), (0.069, 0.054, 0.52), STEEL)
        m.box((x, 0.634, -0.23), (0.071, 0.60, 0.06), STEEL, (-0.111, 0, 0))
    for j in range(3):
        m.box((0, 0.431, 0.174 * (j - 1)), (1.46, 0.064, 0.15), PLANK)
        m.box((0, 0.576 + 0.14 * j, -0.184 - 0.018 * j), (1.46, 0.112, 0.054), WOOD)
    with m.group((0.414, 0.542, 0.082), (0, sin(2 * t), 0)):
        m.ball((0, 0, 0), (0.073, 0.085, 0.116), BLUE)
        m.ball((0, 0.071, 0.066), 0.069, GLASS)
        m.ball((0, 0.061, 0.134), (0.027, 0.026, 0.055), GOLD)


@_asset("1.3×1.4×1.0 study table with steaming mug and books")
def table(m, t):
    for x in (-0.499, 0.499):
        for z in (-0.346, 0.346):
            m.cyl((x, 0.341, z), 0.046, 0.682, WOOD)
    m.box((0, 0.687, 0), (1.283, 0.102, 0.89), PLANK)
    for i, c in enumerate((RED, WHITE, BLUE)):
        m.box((-0.29, 0.767 + i * 0.061, 0), (0.382, 0.06, 0.44), c, (0, 0.26 * i, 0))
    m.cyl((0.319, 0.852, 0.083), 0.113, 0.228, WHITE)
    m.cyl((0.319, 0.969, 0.083), 0.092, 0.008, WOOD)
    m.ring((0.428, 0.847, 0.083), 0.071, 0.017, WHITE, FRONT)
    _steam(m, (0.319, 0.993, 0.081), t)


@_asset("2.2×0.9×0.86 timber footbridge with fluttering pennants")
def bridge(m, t):
    for i in range(15):
        x = (i - 7) * 0.141
        y = 0.241 + 0.113 * cos(x * 1.51)
        m.box((x, y, 0), (0.137, 0.091, 0.74), PLANK, (0, 0, -0.17 * sin(x * 1.51)))
    for z in (-0.349, 0.349):
        for x in (-0.926, 0, 0.926):
            m.cyl((x, 0.36, z), 0.048, 0.72, WOOD)
            m.ball((x, 0.72, z), 0.061, GOLD, n=8)
        for s in (-1, 1):
            cable(m, [(s * i * 0.231, 0.68 - 0.093 * sin(i * pi / 4), z) for i in range(5)], 0.021, RED)
    m.tri((0, 0.541, 0.354), (0, 0.714, 0.354), (0.216, 0.598, 0.389 + 0.073 * sin(4 * t)), RED)


@_asset("1.8×1.5×0.57 stone arch with capstone and pennant")
def arch(m, t):
    for side in (-1, 1):
        m.box((side * 0.65, 0.071, 0), (0.436, 0.142, 0.567), STEEL)
        for i in range(3):
            m.box((side * 0.65, 0.226 + 0.18 * i, 0), (0.292, 0.17, 0.402), SILVER)
    for i in range(11):
        a = (i + 0.5) * pi / 11
        with m.group((0, 0.675, 0), (0, 0, a - pi / 2)):
            m.box((0, 0.651, 0), (0.184, 0.319, 0.408), WHITE if i != 5 else GOLD)
    m.tri(
        (-0.754, 0.591, 0.251), (-0.528, 0.591, 0.251), (-0.646, 0.207, 0.272 + 0.048 * sin(4 * t)), BRICK
    )


@_asset("0.98×1.83×0.98 stripe lighthouse with revolving beacon")
def lighthouse(m, t):
    m.cyl((0, 0.058, 0), 0.466, 0.116, STEEL)
    for i in range(5):
        m.cyl(
            (0, 0.223 + 0.216 * i, 0),
            0.333 - 0.025 * i,
            0.216,
            WHITE if i % 2 == 0 else RED,
            top=0.308 - 0.025 * i,
        )
    m.box((0, 0.248, 0.324), (0.134, 0.275, 0.049), BLUE)
    m.cyl((0, 1.216, 0), 0.354, 0.074, STEEL)
    m.cyl((0, 1.397, 0), 0.179, 0.323, GLASS)
    with m.group((0, 1.404, 0), (0, 1.82 * t, 0)):
        m.cyl((0, 0, 0.153), 0.11, 0.156, GOLD, FRONT)
        m.ball((0, 0, 0.225), (0.093, 0.093, 0.027), "#fff59b")
    m.cyl((0, 1.629, 0), 0.301, 0.172, RED, top=0.067)
    m.ball((0, 1.761, 0), 0.068, GOLD)


@_asset("1.2×1.8×1.2 hot air balloon with basket, gentle sway")
def balloon(m, t):
    with m.group((0, 0.055 + 0.035 * sin(2 * t), 0), (0, 0, 0.045 * sin(t))):
        m.cyl((0, 0.112, 0), 0.153, 0.224, WOOD, top=0.185, n=8)
        m.cyl((0, 0.213, 0), 0.196, 0.04, PLANK, n=8)
        for i in range(4):
            a = i * pi / 2
            m.rod(
                (0.161 * sin(a), 0.214, 0.161 * cos(a)),
                (0.256 * sin(a), 0.636, 0.256 * cos(a)),
                0.013,
                STEEL,
            )
        m.cyl((0, 0.582, 0), 0.184, 0.155, BLUE, top=0.272)
        for i in range(12):
            a = tau * i / 12
            m.ball(
                (0.263 * sin(a), 1.111, 0.263 * cos(a)),
                (0.139, 0.559, 0.264),
                (RED, WHITE, GOLD, BLUE)[i % 4],
                (0, a, 0),
                n=12,
            )
        m.ball((0, 1.116, 0), (0.413, 0.575, 0.413), RED)
