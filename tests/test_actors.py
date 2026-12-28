"""Foot locks and continuity of the procedurally animated cast."""

import unittest

import numpy as np

from astra.mesh import Mesh
from astra.worlds import actors


def planted_feet(name, t, stride):
    scene = Mesh()
    with scene.group((0, 0, actors.WALK_SPEED[name] * stride * t)):
        getattr(actors, name)(scene, t, stride)
    # Shoes and paws are ellipsoids. Verify their actual lowest world-space
    # vertices after all nesting, including the hatchling and tabby scales.
    out = []
    for key, geom, matrix, _ in scene.batches:
        if key.startswith("ball"):
            low_y = np.min(geom[:, :3] @ matrix[1, :3] + matrix[1, 3])
            if low_y < -0.0001:
                raise AssertionError(f"{name} below ground at {t}s: {low_y}")
            if low_y < 0.002:
                out.append(matrix[:3, 3])
    return np.array(out)


class ActorTest(unittest.TestCase):
    def test_ground_contact(self):
        for name in actors.WALK_SPEED:
            for t in np.linspace(0, 2, 25):
                with self.subTest(name=name, t=t):
                    self.assertGreaterEqual(len(planted_feet(name, t, 1)), 1)

    def test_planted_feet_stay_still_during_stance(self):
        for name in actors.WALK_SPEED:
            for stride in (0.0, 0.45, 1.0):
                with self.subTest(name=name, stride=stride):
                    a = planted_feet(name, 0.06, stride)
                    b = planted_feet(name, 0.094, stride)
                    self.assertGreater(len(a), 0)
                    np.testing.assert_allclose(a, b, atol=0.00001)
