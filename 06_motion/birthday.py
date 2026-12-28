"""Eight physical candles plus one detached, inverted flame. No external textures."""

from render import *
from mesh import matrix


def loft(m, profile, material, wave=0):
    def point(k, i):
        y, r, x = profile[k]
        a = 2 * pi * i / 36
        r *= 1 + wave * cos(7 * a - 6 * y)
        return np.array((x + r * cos(a), y, r * sin(a)))

    cells = []
    for k in range(len(profile) - 1):
        for i in range(36):
            for j, q in (
                (k, i),
                (k + 1, i),
                (k + 1, i + 1),
                (k, i),
                (k + 1, i + 1),
                (k, i + 1),
            ):
                n = normalize(
                    np.cross(
                        point(min(j + 1, len(profile) - 1), q)
                        - point(max(0, j - 1), q),
                        point(j, q + 1) - point(j, q - 1),
                    )
                )
                cells.append([*point(j, q), *n])
    m._add("piping" + material, np.asarray(cells, "f4"), matrix((0, 0, 0)), material)


def cake():
    m = Mesh()
    m.cyl((0, -0.027, 0), 0.68, 0.04, "#c89153", n=112)
    m.cyl((0, -0.009, 0), 0.67, 0.021, "#f6e8da", n=112)
    m.cyl((0, 0.172, 0), 0.54, 0.344, "#fff3d7", n=144)
    for h in (0.055, 0.23):
        m.cyl((0, h, 0), 0.541, 0.062, "#e7a464", n=144)
    for i in range(16):
        with m.group(rot=(0, i * pi / 8, 0)):
            with m.group((0, 0.339, 0.448), scale=0.94):
                loft(
                    m,
                    [
                        (0, 0.052, 0),
                        (0.025, 0.083, 0),
                        (0.054, 0.076, 0),
                        (0.086, 0.054, 0),
                        (0.115, 0.032, 0.006),
                        (0.137, 0.019, 0.018),
                        (0.155, 0.001, 0.035),
                    ],
                    "#fff8ea",
                    0.15,
                )
            with m.group((0, 0.132, 0.532), (0.0, 0, 0), (0.71, 0.69, 0.26)):
                loft(
                    m,
                    [
                        (-0.071, 0.015, 0),
                        (-0.05, 0.056, 0),
                        (-0.018, 0.068, 0),
                        (0.026, 0.065, 0),
                        (0.065, 0.046, 0),
                        (0.092, 0.012, 0),
                    ],
                    "#e3342a",
                )
            if i % 2 == 0:
                with m.group((0, 0.35, 0.33), (0.23, 0, 0.09)):
                    loft(
                        m,
                        [
                            (0, 0.042, 0),
                            (0.016, 0.074, 0),
                            (0.062, 0.079, 0),
                            (0.105, 0.068, 0),
                            (0.155, 0.04, 0),
                            (0.181, 0.015, 0),
                            (0.185, 0.002, 0),
                        ],
                        "#db1a20",
                    )
                    for k in range(4):
                        for j in range(10):
                            a = (j + 0.5 * (k % 2)) * pi / 5
                            r = (0.079, 0.078, 0.066, 0.046)[k]
                            m.ball(
                                (r * cos(a), 0.035 + k * 0.036, r * sin(a)),
                                (0.0042, 0.0072, 0.0042),
                                "#ffab4f",
                                n=6,
                            )
    for i in range(8):
        a = i * pi / 4 + 0.175
        with m.group((0.213 * cos(a), 0.343, 0.213 * sin(a))):
            m.cyl((0, 0.172, 0), 0.014, 0.344, "#edac3e", n=20)
            m.cyl((0, 0.361, 0), 0.003, 0.036, "#3b2427")
            for k in range(56):

                def helix(j):
                    return (0.014 * cos(j * 0.94), 0.006 * j, 0.014 * sin(j * 0.94))

                m.rod(helix(k), helix(k + 1), 0.0024, "#fff5bc")
    return m


def light():
    m = Mesh()
    loft(
        m,
        [
            (0, 0.002, 0),
            (0.016, 0.018, 0),
            (0.045, 0.024, 0.001),
            (0.074, 0.018, 0.005),
            (0.105, 0.009, 0.011),
            (0.135, 0.0002, 0),
        ],
        "#ff6600",
    )
    return m


def main(proof):
    w, h = (360, 640) if proof else (720, 1280)
    try:
        ctx = gl.create_standalone_context(backend="egl")
    except Exception:
        ctx = gl.create_standalone_context()

    def src(f):
        return (base / (f + ".glsl")).read_text()

    def mat(v):
        return v.T.astype("f4").tobytes()

    prog = ctx.program(vertex_shader=src("hero"), fragment_shader=src("icing"))

    def buf(m):
        return ctx.vertex_array(
            prog,
            [
                (
                    ctx.buffer(compile_geo(m).tobytes()),
                    "3f 3f 3f",
                    "position",
                    "normal",
                    "dye",
                )
            ],
        )

    body = cake()
    export_glb(body, base / "cake.glb")
    basegeo = buf(body)
    fire = buf(light())
    grade = ctx.program(vertex_shader=src("screen"), fragment_shader=src("spark"))
    post = ctx.vertex_array(grade, [])
    tex = ctx.texture((w, h), 4, dtype="f2")
    raw = ctx.framebuffer([tex], ctx.depth_renderbuffer((w, h)))
    final = ctx.simple_framebuffer((w, h))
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
                "16",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(base / "birthday.mp4"),
            ],
            stdin=sp.PIPE,
        )
    for f in [0, 49, 87, 143] if proof else range(144):
        t = f / 24
        u = f / 143
        g = u * u * (3 - 2 * u)
        a = -0.075 + 0.56 * g
        d = 2.14 - 1.03 * g
        b = 0.68 - 0.56 * g
        aim = np.array([0, 0.610 + 0.37 * g, 0])
        eye = aim + d * np.array([sin(a) * cos(b), sin(b), cos(a) * cos(b)])
        vp, _, _ = lens(eye, aim, w / h, 42)
        raw.use()
        raw.clear()
        ctx.enable(gl.DEPTH_TEST)
        prog["model"].write(mat(np.eye(4)))
        prog["vp"].write(mat(vp))
        prog["eye"] = tuple(eye)
        prog["time"] = t
        prog["burn"] = 0
        basegeo.render()
        prog["burn"] = 1
        sparks = []
        for i in range(9):
            ang = i * pi / 4 + 0.175
            x, y, z = 0.213 * cos(ang), 0.714, 0.213 * sin(ang)
            flame_factor = max(0.001, min(1.0, (2.35 + x * 0.88 - t) * 7))
            twist = sin(t * 13 + i) * 0.061 + sin(t * 7 - i * 0.7) * 0.048
            if i == 8:
                x = 0.074 * sin(t * 1.7)
                z = 0.04 * cos(t * 2.2)
                y = 1.19 + 0.04 * sin(t * 3.7)
                flame_factor = 1.27
            else:
                twist -= 0.62 * max(0.0, min(1.0, (t - 1.82) * 2.4))
            size = (1 + 0.065 * sin(t * 21 + i)) * flame_factor
            m = matrix(
                (x, y, z),
                (0, a, twist + (pi if i == 8 else 0)),
                (size, size * (1 + 0.12 * sin(t * 15 + i)), size),
            )
            prog["model"].write(mat(m))
            fire.render()
            q = vp @ m @ np.array([0, 0.048, 0, 1])
            sparks.append([*(0.5 + 0.5 * q[:2] / q[3]), size / q[3]])
        final.use()
        ctx.disable(gl.DEPTH_TEST)
        tex.use(0)
        grade["s"] = 0
        grade["t"] = t
        grade["lights"].write(np.array(sparks, "f4").tobytes())
        post.render(vertices=3)
        pix = final.read(components=3, alignment=1)
        if proof:
            Image.frombytes("RGB", (w, h), pix, "raw", "RGB", 0, -1).save(
                f"cake{f}.jpg", quality=95
            )
        else:
            pipe.stdin.write(pix)
    if not proof:
        pipe.stdin.close()
        if pipe.wait():
            raise RuntimeError("FFmpeg failed")
    ctx.release()


if __name__ == "__main__":
    main("--test" in sys.argv)
