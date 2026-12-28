"""A01. A polished crescent barrette drops in slow motion onto wet asphalt."""

from pathlib import Path
from math import sin, cos, pi, exp
import argparse, sys, subprocess
import numpy as np
import moderngl as gl

LIB = Path(__file__).resolve().parents[1] / "films/PO-ANOYA/06_motion"
sys.path.insert(0, str(LIB))
from render import Mesh, compile_geo, export_glb, lens

GOLD = """#version 330
in vec3 W,N,C,U;
uniform vec3 eye;
out vec4 color;
void main(){
 vec3 n=normalize(N),v=normalize(eye-W);
 if(dot(n,v)<0.) n=-n;
 vec3 r=reflect(-v,n);
 float z=clamp(dot(n,v),0.,1.);
 float shine=pow(max(dot(r,normalize(vec3(-.42,.8,.18))),0.),31.);
 float strip=pow(clamp(1.-abs(r.y+.12),0.,1.),8.);
 vec3 c=C*(.33+.6*max(0.,r.y)+.42*strip);
 c+=vec3(1.,.84,.53)*shine*2.15 + vec3(.92,.66,.24)*pow(1.-z,3.);
 c+=vec3(.39,.65,.85)*.78*pow(abs(r.x),8.);
 c+=.07*sin((U.y+U.x)*11.);
 color=vec4(c,1.);
}"""


def crescent():
    m = Mesh()

    def point(i, j):
        u = (i + 0.1) / 64.2
        a = 1.10 + u * (2 * pi - 2.2)
        r = 0.295 + 0.062 * cos(a)
        w = sin(pi * u) ** 0.80
        b = j * 2 * pi / 20
        d = r + cos(b) * w * 0.093
        return (d * cos(a) + 0.046, d * sin(a), sin(b) * 0.041 * w)

    for i in range(64):
        for j in range(20):
            a, b, c, d = (
                point(i, j),
                point(i + 1, j),
                point(i + 1, j + 1),
                point(i, j + 1),
            )
            col = "#ffb534" if j not in (1, 9, 11, 19) else "#ffe38a"
            m.tri(a, b, c, col)
            m.tri(a, c, d, col)
    for k in range(8):
        a = 1.44 + k * 0.49
        d = 0.295 + 0.062 * cos(a)
        m.ball(
            (
                d * cos(a) + 0.046,
                d * sin(a),
                0.043 * sin(pi * (a - 1.1) / (2 * pi - 2.2)) ** 0.8,
            ),
            0.0105,
            "#fff1c0",
        )
    m.rod((-0.12, -0.218, -0.04), (-0.12, 0.218, -0.04), 0.012, "#c87821")
    return m


def render(folder):
    folder.mkdir(parents=True, exist_ok=True)
    w, h = 720, 1280
    c = gl.create_standalone_context(backend="egl", require=330)

    def src(s):
        return (LIB / (s + ".glsl")).read_text()

    def mat(m):
        return m.T.astype("f4").tobytes()

    obj = c.program(vertex_shader=src("hero"), fragment_shader=GOLD)
    street = src("wet").replace(
        "col=vec4(c,0.);",
        """if(ray.y<-.002){
      vec3 hit=eye-ray*eye.y/ray.y;
      float dst=length(hit.xz);
      float spread=t-2.18;
      c+=vec3(1.,.69,.34)*exp(-12.*dst*dst)*.18;
      if(spread>0.) c+=vec3(.59,.82,1.)*.48*exp(-150.*abs(dst-1.17*spread))*exp(-2.*spread);
      c*=1.-.76*exp(-14.*dst*dst)*smoothstep(1.72,2.17,t);
    } col=vec4(c,0.);""",
    )
    bg = c.program(vertex_shader=src("screen"), fragment_shader=street)
    grade = c.program(vertex_shader=src("screen"), fragment_shader=src("grade"))
    rain = c.vertex_array(grade, [])
    back = c.vertex_array(bg, [])
    mesh = crescent()
    export_glb(mesh, folder / "crescent.glb")
    pin = c.vertex_array(
        obj,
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
    tex = c.texture((w, h), 4, dtype="f2")
    tex.repeat_x = tex.repeat_y = False
    fb = c.framebuffer([tex], c.depth_renderbuffer((w, h)))
    dest = c.simple_framebuffer((w, h))
    proc = subprocess.Popen(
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
            "-s",
            "720x1280",
            "-r",
            "24",
            "-i",
            "-",
            "-vf",
            "vflip",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "2",
            "-crf",
            "17",
            "-movflags",
            "+faststart",
            str(folder / "crescent.mp4"),
        ],
        stdin=subprocess.PIPE,
    )
    for frame in range(120):
        t = frame / 24
        u = min(t / 2.18, 1)
        d = max(0, t - 2.18)
        height = 2.40 * (1 - u * u) + 0.075 + 0.145 * abs(sin(d * 12)) * exp(-3.1 * d)
        tilt = (
            -1.571 * u**3
            + 0.48 * sin(5.2 * u) * (1 - u)
            + 0.49 * sin(13 * d) * exp(-3 * d)
        )
        roll = 1.18 + 5 * u + 1.5 * (1 - exp(-4 * d))
        ca, sa, cb, sb = cos(tilt), sin(tilt), cos(roll), sin(roll)
        model = np.array(
            [
                [cb, -sb, 0, 0.08 * (u - 1)],
                [ca * sb, ca * cb, -sa, height],
                [sa * sb, sa * cb, ca, 0],
                [0, 0, 0, 1],
            ]
        )
        target = np.array([0.0, 0.92 * height + 0.05, 0.0])
        yaw = -0.24 + 0.16 * t
        pitch = 0.04 + 0.86 * (t / 4.96) ** 1.2
        eye = target + np.array(
            [sin(yaw) * cos(pitch), sin(pitch), cos(pitch) * cos(yaw)]
        ) * (1.96 - 0.44 * t / 5.0)
        vp, basis, f = lens(eye, target, w / h, 48)
        fb.use()
        fb.clear()
        c.disable(gl.DEPTH_TEST)
        bg["basis"].write(mat(basis))
        for k, v in dict(lens=f, ratio=w / h, eye=tuple(eye), t=t).items():
            bg[k] = v
        back.render(vertices=3)
        c.enable(gl.DEPTH_TEST)
        obj["model"].write(mat(model))
        obj["vp"].write(mat(vp))
        obj["eye"] = tuple(eye)
        pin.render()
        c.disable(gl.DEPTH_TEST)
        dest.use()
        tex.use(0)
        grade["s"] = 0
        grade["ratio"] = w / h
        grade["t"] = t
        rain.render(vertices=3)
        proc.stdin.write(dest.read(components=3, alignment=1))
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError("Encoder failed")
    c.release()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=Path("renders/inserts"))
    render(p.parse_args().out)
