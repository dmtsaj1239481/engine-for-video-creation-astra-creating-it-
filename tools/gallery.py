"""Regenerate the Studio sample stills from the renderer. Run python -m tools.gallery."""

from pathlib import Path

from astra.render import Renderer, STYLES
from astra.scene import evaluate


# world, focus, time, camera
SHOTS = {
    "miniature": ("farm", "wide", 3.4, "wide"),
    "cartoon": ("farm", "duck", 6, "close"),
    "ink": ("farm", "duck", 1, "low"),
    "engineering": ("factory", "gears", 3.4, "wide"),
    "blueprint": ("factory", "robot", 3.4, "wide"),
    "cinematic": ("nature", "cabin", 3.4, "wide"),
    "clay": ("farm", "feeder", 3.4, "wide"),
    "voxel": ("space", "earth", 3.4, "wide"),
    "nature": ("nature", "wide", 3.4, "wide"),
    "isometric": ("city", "wide", 3.4, "wide"),
    "xray": ("anatomy", "body", 3.4, "wide"),
    "realistic": ("farm", "barn", 3.4, "wide"),
}


def refresh():
    target = Path(__file__).resolve().parents[1] / "astra" / "static" / "styles"
    target.mkdir(parents=True, exist_ok=True)
    for style in STYLES:
        world, focus, t, camera = SHOTS[style]
        for width, height, suffix in ((400, 400, ""), (1376, 688, ".wide")):
            mesh, view = evaluate(world, t, 1, focus, camera, 0.55, style, width / height)
            renderer = Renderer(width, height, style, world, ss=2)
            try:
                frame = renderer.frame(mesh, view)
                frame.save(target / f"{style}{suffix}.jpg", quality=90, optimize=True)
            finally:
                renderer.close()


if __name__ == "__main__":
    refresh()
