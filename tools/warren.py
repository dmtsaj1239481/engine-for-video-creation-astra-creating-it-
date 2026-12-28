"""Standalone shot test. Run python -m tools.warren --out renders/warren."""

import argparse
from pathlib import Path
from math import sin, cos, pi, exp
import subprocess
from astra.mesh import Mesh
from astra.worlds import hare, meadow, soil
from astra.render import Renderer
from astra.gltf import export_glb


def ease(t):
    u = max(0, min(1, t))
    return u * u * (3 - 2 * u)


def characters(t):
    m = Mesh()
    alert = ease((t - 0.65) / 0.52) * (1 - ease((t - 2.1) / 0.8))
    with m.group((-0.22, -1.995, -0.17), (0, 0.44, 0), 0.72):
        hare.rabbit(
            m,
            t,
            look=0.4 * alert - 0.14,
            nod=0.32 * (1 - alert),
            alert=alert,
            turn=0.78 * alert,
            blink=exp(-(((t - 0.58) / 0.058) ** 2)) + exp(-(((t - 3.1) / 0.074) ** 2)),
            crouch=0.34 * (1 - alert),
        )
    for i, x in enumerate((0.128, 0.45)):
        up = ease((t - 1.35 - i * 0.43) / 0.6)
        with m.group((x, -1.993, 0.078 - 0.22 * i), (0, -0.46 - 0.12 * i, 0), 0.345):
            hare.rabbit(
                m,
                t + i * 0.425,
                kit=True,
                look=-0.33 * up,
                nod=0.19 - 0.53 * up,
                fur=("#ffe6c2", "#cd7846")[i],
                tilt=0.25 * sin(2.3 * t),
                crouch=1 - up,
                blink=1 - up + up * exp(-(((t - 3.74 - i * 0.44) / 0.065) ** 2)),
                turn=up * 0.35,
                alert=up * 0.88,
            )
    return m


def render(out, proof=False):
    out.mkdir(exist_ok=True, parents=True)
    g = soil._Earth()
    profile = soil._profile()
    soil._front(g, profile)
    soil._vault(g, profile)
    baked = g.batches()
    w, h = 768, 576
    r = Renderer(w, h, style="cartoon", world="nature")
    export_glb(characters(2.55), out / "rabbit-family.glb")
    if not proof:
        proc = subprocess.Popen(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                f"{w}x{h}",
                "-r",
                "24",
                "-i",
                "pipe:0",
                "-vcodec",
                "libx264",
                "-crf",
                "17",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(out / "warren.mp4"),
            ],
            stdin=subprocess.PIPE,
        )
    for frame in [0, 50, 112] if proof else range(144):
        t = frame / 24
        s = ease((t - 0.18) / 1.15)
        z = ease((t - 2.5) / 2.7)
        m = characters(t)
        m.batches.extend(baked)
        if s < 1:
            meadow.build(m, t)
        x = 0.03 - 0.025 * s + 0.095 * z
        y = -0.816 - 0.602 * s - 0.096 * z
        camera = dict(
            eye=(x + 0.05 * sin(t * 1.5), y + 0.06, 4.44 - 2.48 * s - 0.66 * z),
            target=(x, y, 0.0),
            fov=40.0,
            up=(0, 1, 0),
        )
        im = r.frame(m, camera)
        if proof:
            im.save(out / f"test-{frame}.jpg", quality=91)
        else:
            proc.stdin.write(im.tobytes())
    r.close()
    if not proof:
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Failed to encode")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=Path("renders/warren"))
    p.add_argument("--proof", action="store_true")
    args = p.parse_args()
    render(args.out, args.proof)
