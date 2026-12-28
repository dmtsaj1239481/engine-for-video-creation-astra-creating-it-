"""The returned umbrella. Original procedural geometry, camera, rain and lighting.
Run python render.py portrait or python render.py wide with ModernGL, numpy, Pillow and FFmpeg.
"""

from pathlib import Path
from math import pi, cos, sin, tan
import sys, subprocess as sp
import numpy as np
import moderngl as gl
from PIL import Image
from mesh import Mesh
from gltf import export_glb

base = Path(__file__).resolve().parent


def normalize(x):
    return x / np.linalg.norm(x)


def umbrella():
    m = Mesh()
    R = 0.53
    brass = "#e8a748"
    ink = "#15162a"
    wood = "#9c4324"

    # Meridian tension and the scalloped edge are fixed to 10 umbrella ribs
    def pos(j, f, s):
        angle = (j + f) * pi / 5
        scallop = sin(pi * f) ** 2
        r = R * s * (1 - 0.052 * scallop * s**2)
        return (
            r * cos(angle),
            0.367
            - 0.246 * (s**1.78)
            - scallop * 0.019 * s**1.3
            + 0.028 * s**9 * scallop,
            r * sin(angle),
        )

    for j in range(10):
        for k in range(12):
            for i in range(16):
                a, b = pos(j, k / 12, i / 16), pos(j, k / 12, (i + 1) / 16)
                c, d = pos(j, (k + 1) / 12, (i + 1) / 16), pos(j, (k + 1) / 12, i / 16)
                col = ["#df1531", "#c00e26"][j % 2]
                m.tri(a, c, b, col)
                m.tri(a, d, c, col)
                if not k:
                    m.rod(a, b, 0.002, "#841326")
                    m.rod(
                        np.subtract(a, [0, 0.003, 0]),
                        np.subtract(b, [0, 0.003, 0]),
                        0.0026,
                        ink,
                    )
            m.rod(pos(j, k / 12, 1), pos(j, (k + 1) / 12, 1), 0.0023, "#5f1220")
        m.ball(pos(j, 0, 1), 0.006, brass)
        m.rod((0, 0.18, 0), pos(j, 0, 0.48), 0.0035, ink)
        m.ball(pos(j, 0, 0.48), 0.005, ink)
    m.cyl((0, 0.044, 0), 0.008, 0.735, ink, n=20)
    m.cyl((0, 0.17, 0), 0.016, 0.04, brass)
    m.cyl((0, 0.366, 0), 0.019, 0.018, brass)
    m.cyl((0, -0.29, 0), 0.015, 0.126, wood, n=20)
    m.cyl((0, -0.222, 0), 0.017, 0.015, brass, n=20)
    for i in range(32):

        def hook(k):
            return (
                0.055 * (cos(k * pi / 32) - 1),
                -0.353 - 0.055 * sin(k * pi / 32),
                0,
            )

        m.rod(hook(i), hook(i + 1), 0.015, wood, n=12)
        m.ball(hook(i), 0.015, wood, n=10)
    m.cyl((-0.11, -0.34, 0), 0.015, 0.03, wood)
    m.ball((-0.11, -0.325, 0), 0.015, brass)
    return m


def lens(eye, aim, ratio, fov):
    back = normalize(eye - aim)
    right = normalize(np.cross([0, 1, 0], back))
    up = np.cross(back, right)
    mat = np.eye(4)
    mat[:3, :3] = [right, up, back]
    mat[:3, 3] = -mat[:3, :3] @ eye
    h = 1 / tan(fov * pi / 360)
    return (
        np.array(
            [[h / ratio, 0, 0, 0], [0, h, 0, 0], [0, 0, -1.001, -0.04], [0, 0, -1, 0]]
        )
        @ mat,
        np.stack([right, up, -back], axis=1),
        h,
    )


def compile_geo(mesh):
    verts = []
    for _, v, m, c in mesh.batches:
        n = v[:, 3:] @ np.linalg.inv(m[:3, :3])
        xyz = v[:, :3] @ m[:3, :3].T + m[:3, 3]
        verts.append(
            np.c_[
                xyz,
                n / np.linalg.norm(n, axis=1, keepdims=True),
                np.broadcast_to(c, xyz.shape),
            ]
        )
    return np.concatenate(verts).astype("f4")


def render(mode="portrait", proof=False):
    wide = mode == "wide"
    w, h = (1280, 720) if wide else (720, 1280)
    if proof:
        w, h = w // 2, h // 2
    try:
        c = gl.create_standalone_context(backend="egl", require=330)
    except Exception:
        c = gl.create_standalone_context(require=330)

    def program(v, f):
        return c.program(
            vertex_shader=(base / (v + ".glsl")).read_text(),
            fragment_shader=(base / (f + ".glsl")).read_text(),
        )

    def mat(x):
        return x.T.astype("f4").tobytes()

    mesh = umbrella()
    export_glb(mesh, base / "red-umbrella.glb")
    p = program("hero", "silk")
    b = program("screen", "wet")
    fx = program("screen", "grade")
    geo = c.vertex_array(
        p,
        [
            (
                c.buffer(compile_geo(mesh).tobytes()),
                "3f 3f 3f",
                "position",
                "normal",
                "dye",
            )
        ],
    )
    q = c.vertex_array(b, [])
    post = c.vertex_array(fx, [])
    tex = c.texture((w, h), 4, dtype="f2")
    tex.repeat_x = tex.repeat_y = False
    raw = c.framebuffer([tex], c.depth_renderbuffer((w, h)))
    out = c.simple_framebuffer((w, h))
    n = 144
    if not proof:
        pipe = sp.Popen(
            [
                "ffmpeg",
                "-nostdin",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-r",
                "24",
                "-s",
                f"{w}x{h}",
                "-i",
                "-",
                "-an",
                "-vf",
                "vflip",
                "-c:v",
                "libx264",
                "-crf",
                "15",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(base / (mode + ".mp4")),
            ],
            stdin=sp.PIPE,
        )
    for f in [0, 48, 94, 143] if proof else range(n):
        u = f / (n - 1)
        t = f / 24
        g = u * u * (3 - 2 * u)
        rising = 0.5 - 0.5 * cos(pi * min(u * 1.4, 1))
        yaw = (-0.46 + 0.87 * g) if wide else (-0.17 + 0.48 * g)
        pitch = (0.72 - 0.87 * g) if wide else (0.11 + 0.14 * sin(pi * u) - 0.16 * g)
        dist = (2.23 - 1.04 * g) if wide else (2.63 - 0.57 * g)
        y = 0.68 + 0.29 * rising + 0.025 * sin(3 * t)
        aim = np.array(
            [
                0.18 - 0.46 * g if wide else 0,
                y + (0.03 + 0.184 * g if wide else 0.055),
                0,
            ]
        )
        eye = (
            aim
            + np.array([sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)])
            * dist
        )
        vp, basis, l = lens(eye, aim, w / h, 36 if wide else 44)
        spin = 1.5 * g + 0.26 * t
        tilt = (-0.24 + 0.37 * g) + 0.048 * sin(2.3 * t)
        a, d = cos(tilt), sin(tilt)
        j, k = cos(spin), sin(spin)
        model = np.array(
            [[a * j, -d, a * k, 0], [d * j, a, d * k, y], [-k, 0, j, 0], [0, 0, 0, 1]]
        )
        raw.use()
        raw.clear()
        c.disable(gl.DEPTH_TEST)
        b["basis"].write(mat(basis))
        b["lens"] = l
        b["ratio"] = w / h
        b["eye"] = tuple(eye)
        b["t"] = t
        q.render(vertices=3)
        c.enable(gl.DEPTH_TEST)
        p["model"].write(mat(model))
        p["vp"].write(mat(vp))
        p["eye"] = tuple(eye)
        geo.render()
        c.disable(gl.DEPTH_TEST)
        out.use()
        tex.use(0)
        fx["s"] = 0
        fx["t"] = t
        fx["ratio"] = w / h
        post.render(vertices=3)
        pix = out.read(components=3, alignment=1)
        if proof:
            Image.frombytes("RGB", (w, h), pix, "raw", "RGB", 0, -1).save(
                f"{mode}{f}.jpg", quality=94
            )
        else:
            pipe.stdin.write(pix)
    if not proof:
        pipe.stdin.close()
        if pipe.wait():
            raise RuntimeError("FFmpeg failed")
    c.release()


if __name__ == "__main__":
    render(sys.argv[1] if len(sys.argv) > 1 else "portrait", "--test" in sys.argv)
