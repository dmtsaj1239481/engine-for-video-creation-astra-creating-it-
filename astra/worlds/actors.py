"""Original miniature cast. Actor origin at ground, face to +Z, stride in [0,1].

A leg's foot targets slide toward -Z while planted. Moving the root along +Z
at the actor's WALK_SPEED cancels this motion on level ground.
"""

from math import cos, pi, sin, sqrt, tau

CREAM = "#fff0cc"
INK = "#272239"
CHOCOLATE = "#69322b"
EMBER = "#cf4d34"
GOLD = "#ffbd33"
TEAL = "#167b76"
DENIM = "#285776"
SKIN = "#dc9460"
WALK_SPEED = {"farmer": 1.08, "cat": 0.518, "dog": 0.95, "chick": 0.44, "duck": 0.55}


def _step(cycle, speed, frequency, lift, stride):
    # Forward speed is continuous through toe-off and landing.
    phase = cycle % 1
    length = 0.5 * speed / frequency
    if phase <= 0.5:
        return 0.0, (0.5 - 2 * phase) * length * stride
    u = 2 * phase - 1
    h = lift * sin(pi * u) ** 2
    z = length * (-0.5 - u + 6 * u * u - 4 * u * u * u)
    return h * stride, z * stride


def _joint(a, b, length, direction):
    # Bend the joint in the YZ plane perpendicular to the hip-to-foot line.
    dy, dz = b[1] - a[1], b[2] - a[2]
    d = sqrt(dy * dy + dz * dz)
    k = direction * sqrt(max(0, length**2 - 0.25 * d * d)) / max(d, 1e-6)
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + dz * k, (a[2] + b[2]) / 2 - dy * k)


def _eyes(m, t, x, y, z, r):
    h = max(0.064, 1 - max(0, sin(1.7 * t)) ** 530)
    for side in (-1, 1):
        m.ball((x * side, y, z), (r, 1.24 * r * h, 0.82 * r), INK, n=10)
        if h > 0.7:
            m.ball((x * side - 0.23 * r, y + 0.44 * r, z + 0.72 * r), 0.224 * r, "#ffffff", n=7)


def farmer(m, t, stride=1.0):
    """Juniper, orchard keeper in a straw hat, work boots and patched overalls."""
    stride = min(1, max(0, stride))
    cycle = t * 1.08
    swing = sin(tau * cycle) * stride
    rise = 0.018 * (1 - cos(2 * tau * cycle)) * stride + 0.007 * sin(2.7 * t)
    for side in (-1, 1):
        h, z = _step(cycle + (0.5 if side < 0 else 0), WALK_SPEED["farmer"], 1.08, 0.126, stride)
        hip = (0.142 * side, 0.63 + rise, 0)
        ankle = (0.142 * side, 0.142 + h, z)
        knee = _joint(hip, ankle, 0.305, 1)
        for joint in (hip, ankle):
            m.rod(joint, knee, 0.107, DENIM, n=10)
        m.ball(knee, 0.107, DENIM)
        m.cyl((0.142 * side, 0.18 + h, z), 0.119, 0.152, CHOCOLATE, top=0.122)
        m.ball((0.142 * side, 0.103 + h, z + 0.043), (0.122, 0.091, 0.176), "#a65127")
        m.ball((0.142 * side, 0.032 + h, z + 0.043), (0.128, 0.031, 0.182), INK)
    with m.group((0, 0.68 + rise, 0), (0, -0.107 * swing, 0)):
        m.ball((0, 0.244, 0), (0.279, 0.344, 0.20), EMBER)
        m.ball((0, 0.028, 0), (0.282, 0.224, 0.208), DENIM)
        m.box((0, 0.171, 0.156), (0.339, 0.294, 0.089), DENIM)
        m.box((0, 0.152, 0.213), (0.208, 0.126, 0.024), "#3a7796")
        m.box((0, 0.199, 0.229), (0.208, 0.018, 0.009), CREAM)
        for side in (-1, 1):
            m.rod((0.153 * side, 0.25, 0.19), (0.165 * side, 0.487, 0.085), 0.041, DENIM)
            m.ball((0.15 * side, 0.285, 0.222), 0.029, GOLD)
            wave = max(0, cos(1.32 * t)) ** 2 if side < 0 else 0
            with m.group(
                (0.251 * side, 0.381, 0),
                (0.621 * side * cos(tau * cycle) * stride, 0, side * (0.218 + wave * 1.03)),
            ):
                m.ball((0, 0, 0), 0.113, EMBER)
                m.cyl((0, -0.127, 0), 0.09, 0.254, EMBER, top=0.112)
                m.ball((0, -0.25, 0), 0.095, EMBER)
                with m.group((0, -0.25, 0), (-0.491, 0, side * wave * (1.38 + 0.323 * sin(17.1 * t)))):
                    m.cyl((0, -0.095, 0), 0.075, 0.19, SKIN, top=0.083)
                    m.cyl((0, -0.036, 0), 0.105, 0.089, CREAM)
                    m.ball((0, -0.215, 0), (0.082, 0.105, 0.087), SKIN)
                    m.ball((0, -0.188, 0.071), 0.046, SKIN)
        m.cyl((0, 0.53, 0), 0.131, 0.177, SKIN)
        m.ring((0, 0.486, 0), 0.135, 0.041, "#e9a432")
        with m.group(
            (0, 0.811, 0), (-0.064 + 0.052 * sin(2.35 * t), 0.29 * sin(1.054 * t), 0.046 * swing)
        ):
            m.ball((0, 0.019, -0.049), (0.353, 0.338, 0.322), CHOCOLATE)
            m.ball((0, 0, 0.012), (0.335, 0.322, 0.327), SKIN, n=20)
            for side in (-1, 1):
                m.ball((0.319 * side, -0.035, 0.009), (0.063, 0.084, 0.041), SKIN)
                m.ball(
                    (0.119 * side, 0.104, 0.292), (0.073, 0.018, 0.032), CHOCOLATE, (0, 0, -side * 0.088)
                )
                m.ball((0.186 * side, -0.093, 0.255), (0.069, 0.039, 0.021), "#eb794f")
                m.ball(
                    (0.057 * side, -0.129, 0.301), (0.097, 0.042, 0.041), CHOCOLATE, (0, 0, -side * 0.245)
                )
            _eyes(m, t, 0.122, 0.018, 0.31, 0.041)
            m.ball((0, -0.067, 0.344), (0.074, 0.056, 0.058), "#ef9464")
            m.ball((0, -0.176, 0.289), (0.055, 0.013, 0.017), INK)
            with m.group((0, 0.215, 0), (-0.088, 0.03, 0.071)):
                m.cyl((0, 0, 0), 0.477, 0.05, "#f6b942", top=0.439, n=24)
                m.cyl((0, 0.097, 0), 0.339, 0.205, "#ffc850", top=0.266, n=19)
                m.cyl((0, 0.053, 0), 0.337, 0.062, TEAL, top=0.314, n=19)
                m.cyl((0, 0.198, 0), 0.255, 0.016, "#f1ad47", n=19)


def _pet(m, t, stride, puppy):
    stride = min(1, max(0, stride))
    fur = "#ac502a" if puppy else "#e98a37"
    accent = "#673025" if puppy else "#a94c2a"
    frequency = 1.34 if puppy else 1.56
    speed = WALK_SPEED["dog"] if puppy else WALK_SPEED["cat"] / 0.74
    cycle = t * frequency
    bob = 0.017 * stride * cos(2 * tau * cycle) + 0.006 * sin(t * 3.3)
    for front in (True, False):
        for side in (-1, 1):
            # Each successive foot lands one quarter-cycle after its predecessor.
            h, z = _step(
                cycle + (0.5 if side < 0 else 0) + (0.25 if front else 0), speed, frequency, 0.093, stride
            )
            base = 0.206 if front else -0.208
            hip = (0.114 * side, 0.315 + bob, base)
            ankle = (0.114 * side, 0.076 + h, base + z)
            knee = _joint(hip, ankle, 0.155, -1 if front else 1)
            m.rod(hip, knee, 0.069, fur)
            m.rod(knee, ankle, 0.054, fur)
            m.ball(knee, 0.061, fur, n=9)
            m.ball((ankle[0], 0.055 + h, ankle[2] + 0.033), (0.073, 0.055, 0.099), CREAM, n=10)
    with m.group((0, 0.394 + bob, 0), (0.035 * sin(tau * cycle) * stride, 0, 0)):
        m.ball((0, 0, 0), (0.208, 0.202, 0.429), fur, n=16)
        m.ball((0, 0.006, 0.206), (0.182, 0.189, 0.208), CREAM)
        end = (0, 0.072, -0.335)
        for i in range(7):
            a = 0.24 + i * 0.21
            wag = 1.12 * sin(t * 7.731) if puppy else 0.43 * sin(3 * t + 0.37 * i)
            tip = (end[0] + 0.067 * sin(wag), end[1] + 0.076 * sin(a), end[2] - 0.076 * cos(a))
            c = CREAM if i >= 5 else fur if puppy or i % 2 else accent
            m.rod(end, tip, 0.044, c)
            m.ball(tip, 0.044, c, n=8)
            end = tip
        if not puppy:
            for i in range(3):
                m.ball((0, 0.16, -0.122 + i * 0.102), (0.136, 0.054, 0.031), accent)
        m.ring((0, 0.096, 0.253), 0.18, 0.036, TEAL if puppy else EMBER, (0.682, 0, 0))
        m.ball((0, -0.05, 0.423), 0.044, GOLD)
        with m.group(
            (0, 0.219, 0.31),
            (-0.057 + 0.066 * sin(3.34 * t), 0.371 * sin(1.74 * t), 0.144 * sin(2.17 * t)),
        ):
            m.ball((0, 0, 0), (0.253, 0.226, 0.236), fur, n=16)
            if puppy:
                m.ball((-0.096, 0.016, 0.192), (0.086, 0.096, 0.033), accent)
            for side in (-1, 1):
                if puppy:
                    m.ball(
                        (0.219 * side, -0.004, 0.007),
                        (0.101, 0.22, 0.14),
                        accent,
                        (-0.143 * cos(tau * cycle) * stride, 0, side * (0.203 + 0.079 * sin(9 * t))),
                    )
                else:
                    a, b, c = (
                        (0.076 * side, 0.134, 0.121),
                        (0.191 * side, 0.309, 0.022),
                        (0.239 * side, 0.113, 0.084),
                    )
                    back = (0.171 * side, 0.102, -0.141)
                    m.tri(a, b, c, fur)
                    m.tri(a, b, back, accent)
                    m.tri(c, b, back, fur)
                    m.tri(a, c, back, fur)
                    m.tri(
                        (0.121 * side, 0.153, 0.106),
                        (0.19 * side, 0.26, 0.049),
                        (0.209 * side, 0.152, 0.082),
                        "#f87f79",
                    )
                m.ball((side * 0.053, -0.063, 0.211), (0.083, 0.064, 0.072), CREAM)
                if not puppy:
                    for k in (-1, 1):
                        m.rod(
                            (side * 0.09, -0.07, 0.249),
                            (side * 0.259, -0.061 + 0.036 * k, 0.248),
                            0.005,
                            INK,
                            n=5,
                        )
            _eyes(m, t, 0.099, 0.031, 0.21, 0.035)
            m.ball((0, -0.036, 0.282), (0.039, 0.024, 0.026), INK if puppy else "#b65358")
            if puppy:
                m.ball((0, -0.113, 0.243), (0.042, 0.058, 0.034), "#fb7067")


def cat(m, t, stride=1.0):
    """Poppy the orange tabby."""
    with m.group(scale=0.74):
        _pet(m, t, stride, False)


def dog(m, t, stride=1.0):
    """Tuck the floppy-eared hound."""
    _pet(m, t, stride, True)


def _bird(m, t, stride, duckling):
    stride = min(1, max(0, stride))
    f = 1.936
    cycle = t * f
    speed = WALK_SPEED["duck"] if duckling else WALK_SPEED["chick"] / 0.827
    bill = "#ff8122"
    body = "#e4d4ae" if duckling else "#ffcf3d"
    for side in (-1, 1):
        h, z = _step(cycle + (0.5 if side < 0 else 0), speed, f, 0.036, stride)
        x = side * 0.066
        m.rod((x, 0.136, 0), (x, 0.017 + h, z), 0.019, bill)
        m.ball((x, 0.017 + h, z + 0.031), (0.042, 0.017, 0.071), bill, n=8)
    roll = stride * 0.145 * sin(tau * cycle)
    bob = 0.006 * sin(t * 3.86) + 0.01 * stride * cos(2 * tau * cycle)
    with m.group((0, 0.203 + bob, 0), (0.036 * sin(tau * cycle), 0, roll)):
        m.ball((0, 0, 0), (0.144, 0.137, 0.203 if duckling else 0.144), body)
        m.ball((0, 0.031, -0.145), (0.054, 0.048, 0.099), body, (0.485, 0, 0))
        if duckling:
            m.ball((0, 0.033, 0.092), (0.14, 0.124, 0.131), "#914631")
            m.cyl((0, 0.133, 0.132), 0.087, 0.053, CREAM)
        for side in (-1, 1):
            m.ball(
                (0.124 * side, 0.013, -0.013),
                (0.047, 0.074, 0.111),
                "#8f7965" if duckling else "#f79923",
                (-0.341, 0, side * (0.123 + 0.14 * sin(tau * cycle))),
            )
        with m.group(
            (0, 0.18 if duckling else 0.129, 0.129 if duckling else 0.081),
            (0.062 * cos(t * 3), 0.241 * sin(1.8 * t), -0.66 * roll),
        ):
            head = "#147051" if duckling else "#ffdf59"
            m.ball((0, 0, 0), (0.149, 0.136, 0.141), head, n=14)
            _eyes(m, t, 0.067, 0.008, 0.124, 0.022)
            if duckling:
                m.ball((0, -0.023, 0.156), (0.074, 0.026, 0.081), GOLD)
                m.ball((0, -0.039, 0.151), (0.068, 0.02, 0.071), bill)
            else:
                m.cyl((0, -0.026, 0.151), 0.034, 0.068, bill, (pi / 2, 0, 0), top=0.002, n=8)
                for i in range(3):
                    m.ball(
                        (0.027 * (i - 1), 0.129, 0),
                        (0.023, 0.038 + 0.017 * (i % 2), 0.024),
                        "#ffb71b",
                        (0, 0, 0.292 * (1 - i)),
                    )
                    if i != 1:
                        m.ball((0.081 * (i - 1), -0.041, 0.106), (0.026, 0.014, 0.011), "#fb9352")


def chick(m, t, stride=1.0):
    """Pip the fluffy hatchling."""
    with m.group(scale=0.827):
        _bird(m, t, stride, False)


def duck(m, t, stride=1.0):
    """Moss the walking drake. For paddling use worlds.farm.duck."""
    _bird(m, t, stride, True)
