import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from astra.assets import TYPES, check, place
from astra.director import ALL_WORLDS
from astra.mesh import Mesh
from astra.render import Renderer, STYLES
from astra.scene import evaluate, load_world
from astra.pipeline import render, read
from astra.__main__ import main
from astra.stage import compose


class Composition(unittest.TestCase):
    def test_every_asset(self):
        for n in TYPES:
            with self.subTest(n=n):
                m = Mesh()
                place(m, check([{"type": n}]), 0.39)
                self.assertGreater(len(m.batches), 0)
                self.assertTrue(all(np.isfinite(batch[2]).all() for batch in m.batches))

    def test_guard(self):
        for item in (
            {"type": "exec"},
            {"type": "box", "pos": [0, 2, float("nan")]},
            {"type": "duck", "motion": "walk"},
            {"type": "lodge", "code": "test"},
        ):
            with self.assertRaises(ValueError):
                check([item])

    @patch("astra.director._plan")
    def test_custom(self, model):
        model.return_value = {
            "shots": [dict(index=0, camera="wide", focus="center", sfx="none")],
            "assets": [dict(type="lodge", pos=[0, 0, 0])],
        }
        b = compose([dict(w="Hello", s=0.1, e=0.7)], 1, "openai", "ink", None)
        self.assertEqual(b["shots"][0]["start"], 0)
        self.assertEqual(b["assets"][0]["type"], "lodge")
        model.return_value["shots"][0]["index"] = 22
        with self.assertRaises(ValueError):
            compose([], 1, "openai", "ink", None)

    def test_all_camera_targets(self):
        for world in ALL_WORLDS:
            for focus in load_world(world).FOCUS:
                m, cam = evaluate(world, 3.6, 1.0, focus, "track", 0.5, "miniature", 9 / 16)
                self.assertGreater(len(m.batches), 0)
                self.assertLess(cam["fov"], 110)


@unittest.skipUnless(os.getenv("ASTRA_TEST_GL"), "set ASTRA_TEST_GL=1 for real OpenGL and FFmpeg tests")
class Integration(unittest.TestCase):
    def test_looks(self):
        for i, style in enumerate(STYLES):
            world = ALL_WORLDS[i % 6]
            r = Renderer(128, 192, style, world)
            try:
                mesh, cam = evaluate(world, 2, 1, "wide", "orbit", 0.37, style, 2 / 3)
                image = r.frame(mesh, cam)
                self.assertGreater(np.asarray(image).std(), 8)
            finally:
                r.close()

    def test_resume_and_invalidation(self):
        with TemporaryDirectory() as td:
            path = Path(td)
            src = path / "timed.json"
            src.write_text('[{"w":"Pond","s":0,"e":0.5}]')
            out = path / "film"
            self.assertEqual(
                main(
                    [
                        "make",
                        "--out",
                        str(out),
                        "--transcript",
                        str(src),
                        "--tts",
                        "silent",
                        "--fps",
                        "12",
                        "--style",
                        "ink",
                    ]
                ),
                0,
            )
            first = read(out / "report.json")
            self.assertEqual(first["frames"], 6)
            self.assertEqual(render(out)["cached_frames"], 6)
            self.assertEqual(render(out, dict(style="cartoon"))["cached_frames"], 0)
