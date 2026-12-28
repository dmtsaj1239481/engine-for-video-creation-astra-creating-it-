"""Speech-timed captions, fitted to the safe area of a single line."""

from bisect import bisect_right
from functools import lru_cache
from math import pi, sin
import os
from pathlib import Path
import re
import shutil
import subprocess
import unicodedata
import warnings

from PIL import Image, ImageDraw, ImageFont, features

_FONTS = Path(__file__).with_name("fonts")
_FAMILIES = {
    "latin": ("NotoSans-ExtraBold.ttf", "Noto Sans:style=ExtraBold"),
    "hi": ("NotoSansDevanagari-Bold.ttf", "Noto Sans Devanagari:style=Bold"),
    "ar": ("NotoSansArabic-Bold.ttf", "Noto Sans Arabic:style=Bold"),
}
_ACCENT = {
    "miniature": "#ffe061",
    "cartoon": "#ffda43",
    "clay": "#ffb37f",
    "engineering": "#ffbb5a",
    "ink": "#86ffde",
    "nature": "#b6ff9a",
    "blueprint": "#64efff",
    "xray": "#61f9ff",
    "voxel": "#b5ff78",
    "cinematic": "#ffc582",
    "isometric": "#ecb8ff",
    "realistic": "#ffdf9b",
}
_TERMINAL = re.compile(r'[.!?؟۔।。！…]["”’)]?$')


def _family(token):
    if re.search(r"[\u0900-\u097f]", token):
        return "hi"
    if re.search(r"[\u0600-\u08ff]", token):
        return "ar"
    return "latin"


@lru_cache(maxsize=24)
def _font(family, size, override):
    if override:
        return ImageFont.truetype(override, size)
    filename, name = _FAMILIES[family]
    bundled = _FONTS / filename
    if bundled.is_file():
        return ImageFont.truetype(str(bundled), size)
    if shutil.which("fc-match"):
        path = subprocess.check_output(["fc-match", "-f", "%{file}", name], text=True)
        if path:
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    return ImageFont.truetype(filename, size)


def _batches(words, limit, fits):
    start = 0
    for i, w in enumerate(words):
        if i > start and (
            i - start >= limit
            or w["s"] - words[i - 1]["e"] > 0.38
            or _TERMINAL.search(words[i - 1]["w"])
            or not fits(start, i + 1)
        ):
            yield start, i
            start = i
    if start < len(words):
        yield start, len(words)


def _fmt(seconds):
    h, r = divmod(round(seconds * 1000), 3600000)
    m, r = divmod(r, 60000)
    s, ms = divmod(r, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(words, path):
    def fits(a, b):
        return sum(len(w["w"]) + 1 for w in words[a:b]) <= 43 and words[b - 1]["e"] - words[a]["s"] <= 3.5

    with Path(path).open("w", encoding="utf-8") as f:
        for i, (a, b) in enumerate(_batches(words, 7, fits), 1):
            text = " ".join(" ".join(w["w"].split()) for w in words[a:b])
            end = max(words[a]["s"] + 0.001, words[b - 1]["e"])
            f.write(f"{i}\n{_fmt(words[a]['s'])} --> {_fmt(end)}\n{text}\n\n")


class Captions:
    def __init__(self, words, width, height, style):
        self.words = words
        self.starts = [w["s"] for w in words]
        self.width, self.height = width, height
        self.accent = _ACCENT.get(style, "#ffdc61")
        self.size = max(12, round(min(width * 0.073, height * 0.069)))
        self.supersample = 2 if self.size < 50 else 1
        self.unit = self.size * self.supersample
        self.override = os.environ.get("ASTRA_FONT")
        self.stroke = max(1, round(0.089 * self.unit))
        self.gap = self.unit * 0.30
        self.limit = width * self.supersample * 0.86
        self.batches = {}
        self.cache = {}
        if any(_family(w["w"]) != "latin" for w in words) and not features.check("raqm"):
            warnings.warn("Install Pillow with libraqm for proper complex-script shaping.")
        spans = []
        for word in words:
            token = word["w"]
            if len(token) > 256:
                raise ValueError(
                    "Caption word exceeds 256 characters. Split the transcript into shorter words."
                )
            font = _font(_family(token), self.unit, self.override)
            spans.append(font.getlength(token) + self.gap)

        def fits(a, b):
            return sum(spans[a:b]) - self.gap < self.limit

        for start, end in _batches(words, 3 if width < height else 5, fits):
            for i in range(start, end):
                self.batches[i] = (start, end)

    def _line(self, i):
        # A saved strip keeps memory independent of running time.
        if i in self.cache:
            return self.cache[i]
        a, b = self.batches[i]
        items = []
        for j in range(a, b):
            text = self.words[j]["w"]
            font = _font(_family(text), self.unit, self.override)
            box = font.getbbox(text, anchor="ls", stroke_width=self.stroke)
            items.append((j, text, font, box))
        direction = next(
            (
                unicodedata.bidirectional(c)
                for _, txt, *_ in items
                for c in txt
                if unicodedata.bidirectional(c) in ("L", "AL", "R")
            ),
            "L",
        )
        if direction in ("AL", "R"):
            items.reverse()
        pad = max(2, int(self.unit * 0.10))
        gap = max(1, int(self.gap) - self.stroke * 2)
        w = sum(r - l for _, _, _, (l, _, r, _) in items) + gap * (len(items) - 1)
        baseline = pad - min(box[1] for _, _, _, box in items)
        h = baseline + max(box[3] for _, _, _, box in items) + 2 * pad
        strip = Image.new("RGBA", (w + 2 * pad, h))
        draw = ImageDraw.Draw(strip)
        x = pad
        for j, text, font, (l, top, r, bottom) in items:
            opts = dict(font=font, anchor="ls", stroke_width=self.stroke, stroke_fill="#101526")
            draw.text((x - l, baseline + pad // 2), text, fill="#101526", **opts)
            draw.text((x - l, baseline), text, fill=self.accent if j == i else "#fffefa", **opts)
            x += r - l + gap
        if len(self.cache) >= 8:
            self.cache.pop(next(iter(self.cache)))
        self.cache[i] = strip
        return strip

    def draw(self, image, t):
        i = bisect_right(self.starts, t) - 1
        if i < 0 or t >= self.words[i]["e"] + 0.12:
            return
        strip = self._line(i)
        age = t - self.starts[i]
        pulse = sin(pi * min(1.0, age / 0.135))
        scale = min(
            1 / self.supersample, 0.85 * self.width / strip.width, 0.12 * self.height / strip.height
        )
        scale *= 1 + 0.034 * pulse
        tile = strip.resize(
            (max(1, round(strip.width * scale)), max(1, round(strip.height * scale))),
            Image.Resampling.LANCZOS,
        )
        y = 0.786 if self.width < self.height else 0.856
        pos = (
            (self.width - tile.width) // 2,
            round(self.height * y - tile.height / 2 - self.size * 0.045 * pulse),
        )
        image.paste(tile, pos, tile)
