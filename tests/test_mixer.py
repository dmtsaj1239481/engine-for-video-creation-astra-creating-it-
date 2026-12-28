import wave
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np

from astra.mixer import RATE, _duck, mix
from astra.speech import _silence


class MixTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        _silence(self.folder / "voice.wav", 4.25)

    def test_event_positions_frame_count_and_repeatability(self):
        shots = [
            {"sfx": kind, "start": i * 0.66 + 0.15}
            for i, kind in enumerate(["ding", "whoosh", "splash", "click", "pop", "thud", "none"])
        ]
        wav = mix(self.folder, shots)
        with wave.open(str(wav)) as f:
            self.assertEqual(f.getnframes(), int(4.25 * RATE))
            self.assertEqual(f.getnchannels(), 2)
            samples = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").reshape(-1, 2)
        self.assertFalse(samples[: int(RATE * 0.15)].any())
        self.assertTrue((samples[:, 0] != samples[:, 1]).any())
        self.assertLess(np.max(np.abs(samples.astype(float))), 0.99 * 32768)
        for shot in shots[:-1]:
            start = round(shot["start"] * RATE)
            self.assertTrue(samples[start : start + RATE // 5].any())
        before = wav.read_bytes()
        self.assertEqual(before, mix(self.folder, shots).read_bytes())

    def test_score_ducks_and_recovers(self):
        gain, _ = _duck(np.r_[np.ones(RATE) * 0.05, np.zeros(RATE)], 1.0)
        self.assertLess(gain[RATE - 1], 0.31)
        self.assertGreater(gain[-1], 0.9)
        with wave.open(str(mix(self.folder, [], music=True))) as f:
            self.assertTrue(any(f.readframes(RATE)))

    def test_disable_effects(self):
        with wave.open(str(mix(self.folder, [{"start": 0, "sfx": "ding"}], sfx=False))) as f:
            self.assertFalse(any(f.readframes(RATE)))
