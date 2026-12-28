"""Optional round-trip tests run actual Blender when ASTRA_TEST_BLENDER=1."""

import base64
import gzip
import json
import os
from pathlib import Path
import re
import struct
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

import numpy as np
from PIL import Image

from astra.blender import blender_frames, render_blender
from astra.gltf import export_glb
from astra.mesh import Mesh
from astra.three import export_three_animation


def model(x):
    m = Mesh()
    m.box((1, 0, 2), (2, 0.1, 1), "#559977")
    m.box((0, 0, 0), (1, 0.2, 1), "#559977")
    m.ball((x, 0.6, 0.25), 0.45, "#cc7744")
    m.tri((0.2, 0.2, 0), (0.6, 0.3, 0), (0.4, 0.7, 0), "#aa44ff")
    return m, dict(eye=(2, 2, 5), target=(0, 0.4, 0), fov=38, up=(0, 1, 0))


class BackendTests(TestCase):
    def setUp(self):
        path = TemporaryDirectory()
        self.addCleanup(path.cleanup)
        self.path = Path(path.name)

    def test_instancing_and_motion(self):
        output = export_three_animation((model(i) for i in range(2)), self.path / "scene.html", 8)
        html = output.read_text("utf8")
        raw = re.search(r'atob\("([a-zA-Z0-9+/=]+)"\)', html).group(1)
        first, last = json.loads(gzip.decompress(base64.b64decode(raw)))
        self.assertEqual(len(first["geometries"]), 3)
        self.assertEqual(len(first["instances"]), 4)
        self.assertEqual(last["geometries"], {})
        self.assertEqual(last["instances"][2][1][3], 1.0)
        self.assertIn("const fps=8", html)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            export_three_animation([], self.path / "scene.html")
        with self.assertRaises(ValueError):
            export_glb(Mesh(), self.path / "scene.glb")

    def test_glb_packing(self):
        path = export_glb(model(0)[0], self.path / "scene.glb")
        raw = path.read_bytes()
        self.assertEqual(struct.unpack_from("<4sII", raw), (b"glTF", 2, len(raw)))
        size, tag = struct.unpack_from("<I4s", raw, 12)
        self.assertEqual(tag, b"JSON")
        self.assertEqual(size % 4, 0)
        doc = json.loads(raw[20 : 20 + size])
        self.assertEqual(len(doc["meshes"]), 3)
        self.assertEqual(len(doc["nodes"]), 4)
        self.assertEqual(doc["nodes"][0]["matrix"][12:], [1, 0, 2, 1])
        self.assertEqual(struct.unpack_from("<I4s", raw, 20 + size), (len(raw) - 28 - size, b"BIN\x00"))
        # The nonorthogonal basis of the last triangle should have been baked.
        node = doc["nodes"][-1]
        matrix = np.array(node["matrix"]).reshape(4, 4).T
        self.assertTrue(np.allclose(matrix[:3, :3], np.eye(3)))
        offset = doc["bufferViews"][-1]["byteOffset"]
        vertices = np.frombuffer(raw, dtype="<f4", count=18, offset=28 + size + offset).reshape(-1, 6)
        positions = vertices[:, :3] + matrix[:3, 3]
        self.assertTrue(np.allclose(positions, [[0.2, 0.2, 0], [0.6, 0.3, 0], [0.4, 0.7, 0]]))

    @skipUnless(os.getenv("ASTRA_TEST_BLENDER") == "1", "opt in to Blender rendering")
    def test_blender_render_and_import(self):
        png = render_blender(*model(0), self.path / "beauty.png", 128, 96, 2, True)
        self.assertTrue(png.with_suffix(".blend").is_file())
        with Image.open(png) as frame:
            self.assertEqual(frame.size, (128, 96))
        a, b = blender_frames([model(0), model(1)], 96, 128, samples=2)
        self.assertFalse(np.array_equal(a, b))
        glb = export_glb(model(0)[0], self.path / "scene.glb")
        check = (
            "import bpy,sys; bpy.ops.wm.read_factory_settings(use_empty=True); "
            "bpy.ops.import_scene.gltf(filepath=sys.argv[-1]); "
            "assert len(bpy.context.scene.objects) == 4"
        )
        result = subprocess.run(
            [
                os.environ.get("ASTRA_BLENDER", "blender"),
                "-b",
                "--factory-startup",
                "--python-exit-code",
                "3",
                "--python-expr",
                check,
                "--",
                str(glb),
            ],
            capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout[-1200:] + result.stderr[-1200:])
