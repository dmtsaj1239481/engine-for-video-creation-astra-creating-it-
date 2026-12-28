"""Reusable, metre-scale scenic props for the 3D worlds. Y up, +Z faces camera."""

from math import cos, sin, tau


def pine(m, x, y, z, h, hue=0):
    """A tapered fir with three progressively lighter tiers."""
    colors = (
        ("#12524c", "#197064", "#31947a"),
        ("#255448", "#397758", "#71a361"),
        ("#275363", "#347882", "#53a599"),
    )[hue % 3]
    m.cyl((x, y + 0.17 * h, z), 0.049 * h, 0.34 * h, "#734538", n=7)
    for j, (base, r) in enumerate(((0.16, 0.251), (0.38, 0.215), (0.575, 0.165))):
        m.cyl((x, y + (base + 0.215) * h, z), r * h, 0.43 * h, colors[j], (0, j * 0.27, 0), top=0, n=8)


def linden(m, x, y, z, h=1.0, hue=0):
    """Street tree with a fork and a crown."""
    m.cyl((x, y + 0.31 * h, z), 0.044 * h, 0.62 * h, "#765042", top=0.032 * h, n=7)
    col = ("#449879", "#e88839", "#90b74d", "#eeaf36")[hue % 4]
    m.ball((x, y + 0.71 * h, z), (0.232 * h, 0.325 * h, 0.232 * h), col, n=8)
    for sign in (-1, 1):
        end = x + sign * 0.15 * h, y + (0.55 + sign * 0.043) * h, z
        m.rod((x, y + 0.29 * h, z), end, 0.02 * h, "#765042", n=5)
        m.ball(end, (0.14 * h, 0.17 * h, 0.14 * h), col, n=7)


def cloud(m, x, y, z, size):
    for i, (dx, h) in enumerate(((-0.52, 0.23), (-0.13, 0.39), (0.24, 0.31), (0.58, 0.19))):
        m.ball(
            (x + dx * size, y + (h - 0.26) * size, z),
            (0.38 * size, h * size, 0.29 * size),
            "#fffdf0",
            n=9,
        )


def bird(m, x, y, z, phase, span=0.32):
    """Articulated triangular wings, shown in silhouette against the sky."""
    for sign in (-1, 1):
        dx = sign * span
        m.tri(
            (x, y, z),
            (x, y + 0.035, z + 0.46 * span),
            (x + dx, y + span * (0.17 + 0.41 * sin(phase)), z + 0.12 * span),
            "#25394b",
        )


def dashed_circle(m, center, radius, thickness, color, sweep=1, n=36):
    for i in range(n):
        a = tau * i / n
        b = tau * (i + sweep) / n
        x, y, z = center
        m.rod(
            (x + radius * cos(a), y, z + radius * sin(a)),
            (x + radius * cos(b), y, z + radius * sin(b)),
            thickness,
            color,
            n=5,
        )


def cable(m, points, r, color):
    """Continuous tubing with rounded turns."""
    for a, b in zip(points, points[1:]):
        m.rod(a, b, r, color, n=8)
    for p in points[1:-1]:
        m.ball(p, r, color, n=8)


def plate(m, origin, r, h, color, trim="#ffb24d"):
    """Two-tone plinth."""
    x, y, z = origin
    m.cyl((x, y - 0.56 * h, z), r * 0.98, 0.88 * h, "#263648", top=r, n=56)
    m.cyl((x, y - 0.2 * h, z), r, 0.10 * h, trim, n=56)
    m.cyl((x, y - 0.08 * h, z), r, 0.16 * h, color, n=56)
