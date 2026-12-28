"""Continuity and shape checks for Brookside, independent of any GPU or TTS."""

import unittest

import numpy as np

from astra.mesh import Mesh
from astra.worlds import farm


def sample(time, progress, focus):
    m = Mesh()
    farm.build(m, time, progress, focus)
    return [k for k, *_ in m.batches], np.array([matrix for _, _, matrix, _ in m.batches])


class FarmTests(unittest.TestCase):
    def test_seek_and_camera_do_not_change_world(self):
        keys, matrices = sample(2.455, 1, "wide")
        sample(7, 0.4, "fence")
        close_keys, close = sample(2.455, 1, "feeder")
        self.assertEqual(keys, close_keys)
        np.testing.assert_array_equal(matrices, close)

    def test_stages_are_finite_and_invertible(self):
        previous = 0
        for p in (0, 0.18, 0.3, 0.46, 0.6, 0.76, 0.9):
            with self.subTest(progress=p):
                keys, matrices = sample(3, p, "wide")
                self.assertTrue(np.isfinite(matrices).all())
                self.assertTrue((np.linalg.det(matrices) > 0).all())
                self.assertGreater(len(keys), previous)
                previous = len(keys)

    def test_plumage_and_eyes(self):
        for plumage in ("mallard", "cream", "chick"):
            m = Mesh()
            farm.duck(m, (0, 0, 0), 0, 1, plumage=plumage)
            self.assertEqual(2, sum(k.startswith("ring") for k, *_ in m.batches))
            self.assertIsNone(m.parent)
