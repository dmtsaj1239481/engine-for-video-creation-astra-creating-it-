"""ModernGL rasterizer. One instanced draw per type of geometry per pass."""

from collections import defaultdict, OrderedDict
from math import tan, radians
from pathlib import Path
import numpy as np
from PIL import Image
from .mesh import rgb

SKIES = {
    "miniature": ("#69b6e2", "#ffedc8"),
    "cartoon": ("#73ddff", "#fdf6ec"),
    "ink": ("#e7a590", "#fdf2cf"),
    "isometric": ("#a49fe2", "#e1efff"),
    "blueprint": ("#0b2251", "#123d6b"),
    "clay": ("#f2b371", "#ffe4d7"),
    "voxel": ("#73adff", "#dafafa"),
    "nature": ("#7cbfa5", "#fff3bc"),
    "cinematic": ("#152e57", "#fbab78"),
    "xray": ("#020c21", "#052b40"),
    "engineering": ("#8195a6", "#f4faff"),
    "realistic": ("#5e8baf", "#f5e7d5"),
}
STYLES = tuple(SKIES)


def unit(v):
    return v / np.linalg.norm(v)


def look_at(eye, target, up):
    z = unit(np.subtract(eye, target))
    x = unit(np.cross(up, z))
    y = np.cross(z, x)
    m = np.eye(4)
    m[:3, :3] = [x, y, z]
    m[:3, 3] = -m[:3, :3] @ eye
    return m


def view(camera, aspect):
    d = np.linalg.norm(np.subtract(camera["eye"], camera["target"]))
    near, far = 0.014 * d, 32 * d
    h = 1 / tan(radians(camera["fov"] / 2))
    proj = np.array(
        [
            [h / aspect, 0, 0, 0],
            [0, h, 0, 0],
            [0, 0, (far + near) / (near - far), 2 * far * near / (near - far)],
            [0, 0, -1, 0],
        ]
    )
    return proj @ look_at(camera["eye"], camera["target"], camera["up"]), d


def context():
    import moderngl as gl

    errors = []
    for kw in ({"backend": "egl"}, {}):
        try:
            return gl.create_standalone_context(require=330, **kw)
        except Exception as exc:
            errors.append(str(exc))
    raise RuntimeError(f"OpenGL 3.3 unavailable. Install graphics drivers or Mesa EGL. {errors}")


class Renderer:
    def __init__(self, w, h, style="miniature", world="farm", ss=1):
        import moderngl as gl

        self.ctx = c = context()
        self.size = (w, h)
        self.res = (w * ss, h * ss)
        self.style = style
        self.cache = OrderedDict()

        def src(file):
            return (Path(__file__).with_name("glsl") / file).read_text()

        def prog(v, f):
            return c.program(vertex_shader=src(v), fragment_shader=src(f))

        self.main = prog("mesh.vert", "mesh.frag")
        self.shadow = prog("mesh.vert", "shadow.frag")
        self.post = prog("screen.vert", "finish.frag")
        self.quad = c.vertex_array(self.post, [])
        s = 2048 if min(self.res) >= 640 else 1024
        self.shadowmap = c.depth_texture((s, s))
        self.shadowmap.repeat_x = self.shadowmap.repeat_y = False
        self.shadowmap.compare_func = "<="
        self.depthbuf = c.framebuffer(depth_attachment=self.shadowmap)
        self.tex = c.texture(self.res, 4)
        self.geom = c.texture(self.res, 4, dtype="f2")
        for tex in (self.tex, self.geom):
            tex.filter = (gl.NEAREST, gl.NEAREST)
            tex.repeat_x = tex.repeat_y = False
        self.scene = c.framebuffer([self.tex, self.geom], c.depth_renderbuffer(self.res))
        self.final = c.simple_framebuffer(self.res, components=4)
        self.main["depthMap"] = 0
        self.post["imageTex"] = 1
        self.post["geomTex"] = 2
        self.main["style"] = self.post["style"] = STYLES.index(style)
        bg = SKIES[style]
        if world == "space" and style not in ("blueprint", "xray"):
            bg = ("#060724", "#312552")
        self.post["sky"] = tuple(rgb(bg[0]))
        self.post["horizon"] = tuple(rgb(bg[1]))

    def _batch(self, key, geometry, items):
        if key not in self.cache:
            c = self.ctx
            v = c.buffer(geometry.tobytes())
            inst = c.buffer(reserve=76)
            vaos = [
                c.vertex_array(
                    p,
                    [(v, "3f 3f", "pos", "normal"), (inst, "16f 3f /i", "model", "tint")],
                    skip_errors=True,
                )
                for p in (self.shadow, self.main)
            ]
            self.cache[key] = (v, inst, *vaos)
        self.cache.move_to_end(key)
        _, inst, sm, lit = self.cache[key]
        arr = np.empty((len(items), 19), np.float32)
        for i, (mat, col) in enumerate(items):
            arr[i, :16] = mat.T.ravel()
            arr[i, 16:] = col
        inst.orphan(arr.nbytes)
        inst.write(arr)
        return sm, lit, len(items)

    def frame(self, mesh, camera):
        import moderngl as gl

        batches = defaultdict(list)
        geo = {}
        for key, verts, mat, col in mesh.batches:
            batches[key].append((mat, col))
            geo[key] = verts
        draws = [self._batch(k, geo[k], items) for k, items in batches.items()]
        c = self.ctx
        vp, d = view(camera, self.res[0] / self.res[1])
        sun = unit(np.array([-0.76, 1.1, 0.5] if self.style != "cinematic" else [-1.0, 0.64, -0.35]))
        # Fixed light grid in world space keeps texels locked while the camera moves.
        light = np.diag([1 / 10, 1 / 10, -1 / 28, 1]) @ look_at(sun * 0.01, [0, 0, 0], [0, 1, 0])

        def mat(m):
            return np.asarray(m.T, "f4").tobytes()

        self.main["viewproj"].write(mat(vp))
        self.shadow["viewproj"].write(mat(light))
        self.main["light"].write(mat(light))
        self.main["dist"] = float(d)
        self.main["eye"] = tuple(camera["eye"])
        self.main["sun"] = tuple(sun)
        c.enable_only(gl.DEPTH_TEST)
        self.depthbuf.use()
        self.depthbuf.clear()
        for sm, _, n in draws:
            sm.render(instances=n)
        self.scene.use()
        self.scene.clear()
        self.shadowmap.use(0)
        for _, lit, n in draws:
            lit.render(instances=n)
        c.enable_only(0)
        self.final.use()
        self.tex.use(1)
        self.geom.use(2)
        self.quad.render(vertices=3)
        im = Image.frombytes(
            "RGB", self.res, self.final.read(components=3, alignment=1), "raw", "RGB", 0, -1
        )
        while len(self.cache) > 256:
            for r in self.cache.popitem(last=False)[1]:
                r.release()
        return im if self.res == self.size else im.resize(self.size, Image.Resampling.LANCZOS)

    def close(self):
        self.cache.clear()
        self.ctx.release()
