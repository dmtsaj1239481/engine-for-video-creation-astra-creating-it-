"""Executable dimensional and animation checks for the stage library."""

import unittest
import numpy as np
from astra.mesh import Mesh
from astra.worlds.props import PROPS, HINTS


class PropTests(unittest.TestCase):
    def test_ground_clearance_and_hints(self):
        self.assertEqual(set(PROPS), set(HINTS))
        self.assertGreaterEqual(len(PROPS), 24)
        for name, draw in PROPS.items():
            with self.subTest(name=name):
                self.assertRegex(name, r"^[a-z_]+$")
                size = np.array([float(x) for x in HINTS[name].split()[0].split("×")])
                self.assertEqual(size.shape, (3,))
                points = []
                for t in (0, 0.3, 1.4, 2.25):
                    m = Mesh()
                    draw(m, t)
                    self.assertIsNone(m.parent)
                    points.extend(v[:, :3] @ mat[:3, :3].T + mat[:3, 3] for _, v, mat, color in m.batches)
                pts = np.vstack(points)
                self.assertTrue(np.isfinite(pts).all())
                self.assertGreaterEqual(pts[:, 1].min(), -0.02)
                self.assertLess(pts[:, 1].min(), 0.12)
                self.assertTrue((np.ptp(pts, axis=0) <= size + 0.08).all(), name)

    def test_random_access_and_animation(self):
        for name, draw in PROPS.items():
            with self.subTest(name=name):

                def frame(t):
                    m = Mesh()
                    draw(m, t)
                    return [(key, mat.tobytes(), color.tobytes()) for key, _, mat, color in m.batches]

                initial = frame(0)
                self.assertNotEqual(initial, frame(0.3))
                self.assertEqual(initial, frame(0))
