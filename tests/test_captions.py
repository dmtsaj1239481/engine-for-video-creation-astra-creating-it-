from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from PIL import Image

from astra.captions import Captions, write_srt


class CaptionTest(TestCase):
    def test_all_safe_zones_and_languages(self):
        for width, height in [(270, 480), (480, 270), (320, 320)]:
            for text in ("word", "پانی", "तुम्हारी", "a" * 90):
                words = [dict(w=text, s=0.2, e=0.7)]
                cap = Captions(words, width, height, "ink")
                for t in (0.0, 0.3, 1.0):
                    img = Image.new("RGB", (width, height))
                    cap.draw(img, t)
                    if t != 0.3:
                        self.assertIsNone(img.getbbox())
                    else:
                        x, y, r, b = img.getbbox()
                        self.assertGreater(x, width * 0.04)
                        self.assertLess(r, width * 0.96)
                        self.assertGreater(y, height * 0.6)
                        self.assertLess(b, height * 0.96)

    def test_srt_times_and_unicode(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "subs.srt"
            write_srt([dict(w="ओह!", s=0.02, e=0.8), dict(w="تالاب", s=60, e=60.2)], p)
            self.assertEqual(
                p.read_text(encoding="utf-8"),
                "1\n00:00:00,020 --> 00:00:00,800\nओह!\n\n2\n00:01:00,000 --> 00:01:00,200\nتالاب\n\n",
            )
