"""Bare soundstage for a user or model's JSON scene."""

FOCUS = {
    "wide": ((0, 1.0, 0), 5.5),
    "left": ((-2.0, 1.0, 0), 2.7),
    "right": ((2.0, 1.0, 0), 2.7),
    "center": ((0.0, 1.0, 0.0), 2.6),
    "front": ((0.0, 0.8, 2.0), 2.4),
}


def build(m, t, p, focus):
    from .kit import plate

    plate(m, (0, 0, 0), 4.9, 0.47, "#74ae98", "#fee7b7")
