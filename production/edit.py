"""Edit A01 using the new 3D inserts, or dub a storyboard. No model downloads or keys."""

from pathlib import Path
import argparse, json, subprocess as sp, tempfile, wave
import numpy as np

BASE = Path(__file__).resolve().parent
KIT = BASE.parent / "films/PO-ANOYA"
IDS = ("A01", "A02", "A03", "B01", "B02", "B03", "B04", "L")
# Source, beginning and ending centre x, y and focal scale for each editorial cut.
# The artwork is a locked illustration. Never stretch or morph a character.
CUTS = [
    ("OPEN", 0.5, 0.5, 1, 0.49, 0.46, 1.15),
    ("umbrella", 0, 0, 1, 0, 0, 1),
    ("K01", 0.51, 0.45, 1.02, 0.52, 0.39, 1.28),
    ("K02", 0.42, 0.32, 1.5, 0.45, 0.34, 1.26),
    ("K02", 0.59, 0.43, 1.14, 0.59, 0.38, 1.58),
    ("K02", 0.42, 0.31, 1.94, 0.43, 0.305, 2.04),
    ("K03", 0.5, 0.46, 1.01, 0.52, 0.41, 1.18),
    ("K03", 0.66, 0.31, 1.53, 0.7, 0.302, 1.77),
    ("pin", 0, 0, 1, 0, 0, 1),
    ("K04", 0.5, 0.5, 1.02, 0.52, 0.56, 1.22),
    ("K04", 0.435, 0.49, 1.46, 0.53, 0.39, 1.27),
    ("K02", 0.40, 0.32, 1.57, 0.4, 0.32, 1.74),
    ("K02", 0.53, 0.46, 1.09, 0.52, 0.38, 1.28),
    ("K05", 0.34, 0.337, 1.66, 0.36, 0.33, 1.39),
    ("K05", 0.655, 0.582, 1.55, 0.666, 0.576, 1.62),
    ("K06", 0.52, 0.45, 1.06, 0.56, 0.331, 1.41),
    ("K06", 0.50, 0.31, 1.70, 0.41, 0.36, 1.85),
    ("OPEN", 0.69, 0.734, 1.87, 0.555, 0.576, 1.23),
    ("OPEN", 0.555, 0.576, 1.23, 0.50, 0.50, 1),
]


def read_audio(f):
    return np.frombuffer(
        sp.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(f),
                "-ac",
                "1",
                "-ar",
                "24000",
                "-f",
                "f32le",
                "pipe:1",
            ]
        ),
        "<f4",
    )


def mix(out, voice):
    sr = 24000
    v = read_audio(voice)
    a = read_audio(BASE / "sound/crossing.flac").astype("f8")
    n = sr * 62
    if abs(len(v) - n) > 480:
        raise ValueError("A01 voice must be 62 seconds")
    v = np.pad(v[:n], (0, max(0, n - len(v))))
    t = np.arange(n) / sr
    # The location track's passing car peaks at ~30.4 s. Move it onto the reveal.
    edge = np.linspace(0, 1, 960)
    a[:960] *= edge
    a[-960:] *= edge[::-1]
    a = np.roll(a[:n], int(13.55 * sr)) * (0.022 / (np.sqrt((a * a).mean()) + 1e-8))
    a *= np.interp(
        t,
        [0, 16, 17.6, 19.2, 22, 36, 39.9, 42.5, 43.1, 44, 46, 53, 60, 62],
        [0.7, 0.7, 1, 1, 0.67, 0.7, 0.12, 0.08, 0.61, 0.30, 0.68, 0.43, 0.72, 0.7],
    )
    a = np.column_stack([a, a])
    rng = np.random.default_rng(101)

    def fx(start, length, generate):
        b = int(start * sr)
        d = np.arange(round(length * sr)) / sr
        src = generate(d)
        env = np.minimum(1, np.minimum(d / 0.004, (length - d) / 0.03)).clip(0, 1)
        a[b : b + len(d)] += (src[:, None] if src.ndim == 1 else src) * env[:, None]

    # Three curved drips, followed by the brittle, inharmonic click of the pin.
    for when in [0.24, 1.51, 58.69, 60.76]:
        fx(
            when,
            0.43,
            lambda x: (
                0.105 * np.sin(2 * np.pi * (700 * x + 3450 * x * x)) * np.exp(-21 * x)
            ),
        )
    for when, amount in [(26.28, 0.16), (26.54, 0.058), (26.78, 0.027)]:
        fx(
            when,
            0.61,
            lambda x: (
                amount
                * np.exp(-13 * x)
                * (
                    np.sin(14740 * x)
                    + 0.39 * np.sin(22124 * x)
                    + 0.33 * np.sin(33271 * x)
                )
            ),
        )

    def splash(x):
        p = x - 1.24
        pan = np.tanh(p * 2)
        r = rng.normal(0, 1, len(x))
        wet = np.convolve(r, np.ones(12) / 12, mode="same") * 0.22 + 0.05 * r
        car = 0.047 * np.sin(2 * np.pi * (124 * x - 25 * np.log(np.cosh(p * 2))))
        return ((wet + car) * np.exp(-1.76 * p * p))[:, None] * np.stack(
            [1 - 0.64 * pan, 1 + 0.64 * pan], axis=1
        )

    fx(42.64, 3.63, splash)
    for cue in [38.24, 38.75, 39.65, 40.10]:
        fx(
            cue,
            0.25,
            lambda x: (
                0.124 * np.sin(2 * np.pi * (69 * x - 40 * x * x)) * np.exp(-20 * x)
            ),
        )
    # Short delay for the future Hina. The context drops out under her warning.
    sl = slice(40 * sr, int(42.75 * sr))
    for delay, vol in [(2020, 0.135), (3800, 0.063)]:
        a[sl.start + delay : sl.stop + delay] += v[sl, None] * vol
    a += v[:, None] * 0.94
    a *= np.minimum(1, np.minimum(t / 0.022, (62 - t) / 0.030))[:, None]
    with wave.open(str(out), "wb") as w:
        w.setparams((2, 2, sr, 0, "NONE", "NONE"))
        w.writeframes((0.95 * np.tanh(a * 1.27) * 32767).astype("<i2").tobytes())


def subtitle(path, shots):
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Voice,Noto Sans CJK JP,54,&H00FFFFFF,&H00FFFFFF,&H00120707,&H82302014,-1,0,0,0,100,100,1,0,1,3.2,2.5,2,32,32,210,1
Style: Hook,Noto Serif CJK JP,70,&H00E2F6FF,&H00FFFFFF,&H00120707,&H80302014,-1,0,0,0,100,100,2,0,1,4,2,8,28,28,135,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    def stamp(f):
        c = round(f / 24 * 100)
        return f"0:{c // 6000:02}:{c // 100 % 60:02}.{c % 100:02}"

    for s in shots:
        text = s["line_ja"]
        if not text:
            continue
        if len(text) > 13:
            k = next(
                (
                    i + 1
                    for i, v in enumerate(text)
                    if v in "、。" and 4 <= i <= 12 and len(text) - i < 15
                ),
                len(text) // 2,
            )
            text = text[:k] + r"\N" + text[k:]
        style = "Hook" if s["beat"] == 1 else "Voice"
        header += f"Dialogue: 0,{stamp(s['frame_in'])},{stamp(s['frame_out'] - 2)},{style},,0,0,0,,{text}\n"
    path.write_text(header, encoding="utf8")


def short(folder, out, voice, shots, tmp):
    import cv2

    cv2.setNumThreads(1)
    w, h = 720, 1280
    sound = tmp / "a.wav"
    mix(sound, voice)
    subtitle(tmp / "text.ass", shots)
    proc = sp.Popen(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-s",
            "720x1280",
            "-r",
            "24",
            "-pix_fmt",
            "bgr24",
            "-i",
            "pipe:0",
            "-i",
            str(sound),
            "-vf",
            "ass=text.ass",
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "veryfast",
            "-crf",
            "18",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-movflags",
            "+faststart",
            str(out),
        ],
        cwd=tmp,
        stdin=sp.PIPE,
    )
    rng = np.random.default_rng(706)
    # Streaks follow three depth planes. The first and last frames share phase.
    rain = [
        (rng.integers(0, w), rng.integers(0, h), int(rng.choice([1, 2, 3])))
        for i in range(78)
    ]

    def plate(n):
        im = cv2.imread(str(folder / (n + ".png")))
        if im is None:
            raise FileNotFoundError(n)
        return im

    def frames(clip, skip, count):
        a = cv2.VideoCapture(str(clip))
        if skip:
            a.set(cv2.CAP_PROP_POS_FRAMES, skip)
        for j in range(count):
            ok, frame = a.read()
            if not ok:
                raise ValueError(clip)
            yield frame
        a.release()

    try:
        for i, (s, cut) in enumerate(zip(shots, CUTS, strict=True)):
            key, x, y, z, ex, ey, ez = cut
            start = s["frame_in"]
            end = 578 if i == 7 else s["frame_out"]
            if i == 8:
                start = 578
            count = end - start
            if key in ["umbrella", "pin"]:
                data = (
                    frames(KIT / "06_motion/portrait.mp4", 19, count)
                    if key == "umbrella"
                    else frames(BASE / "inserts/crescent.mp4", 0, 120)
                )
                for frame in data:
                    proc.stdin.write(frame.tobytes())
                if key == "pin":
                    # Cut back to Sora's reaching hand after the bounce.
                    start += 120
                    count = end - start
                    key, x, y, z, ex, ey, ez = (
                        "K04",
                        0.417,
                        0.72,
                        1.78,
                        0.432,
                        0.655,
                        1.50,
                    )
                else:
                    continue
            im = plate(key)
            ih, iw = im.shape[:2]
            for j in range(count):
                frame = start + j
                f = j / max(1, count - 1)
                u = f * f * (3 - 2 * f)
                scale = z + (ez - z) * u
                width = min(iw, ih * w / h) / scale
                height = width * h / w
                left = max(0, min(iw - width, (x + (ex - x) * u) * iw - width / 2))
                top = max(0, min(ih - height, (y + (ey - y) * u) * ih - height / 2))
                tr = np.array([[width / w, 0, left], [0, height / h, top]])
                pic = cv2.warpAffine(
                    im,
                    tr,
                    (w, h),
                    flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                    borderMode=cv2.BORDER_REPLICATE,
                )
                fx = np.zeros_like(pic)
                for a, b, layer in rain:
                    speed = -1 if frame < 230 or frame >= 1350 else 1
                    ph = (frame if frame < 1350 else frame - 1487) * speed
                    xx = int((a - ph * layer * 0.65) % w)
                    yy = int((b + ph * layer * 9.6) % h)
                    cv2.line(
                        fx,
                        (xx, yy),
                        (xx - 2, yy + 9 * layer),
                        (20 * layer, 17 * layer, 14 * layer),
                        1,
                        cv2.LINE_AA,
                    )
                if 1030 <= frame < 1080:
                    u = (frame - 1030) / 50
                    cv2.ellipse(
                        fx,
                        (int(-200 + u * 1200), 536),
                        (335, 102),
                        -10,
                        0,
                        360,
                        (26, 65, 114),
                        -1,
                    )
                    fx = cv2.GaussianBlur(fx, (0, 0), 18)
                pic = cv2.add(pic, fx)
                proc.stdin.write(pic.tobytes())
    finally:
        proc.stdin.close()
        code = proc.wait()
    if code:
        raise RuntimeError("Encoding failed")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("ids", nargs="+", choices=IDS)
    p.add_argument("--out", type=Path, default=Path("renders/edits"))
    p.add_argument("--voice-dir", type=Path, default=BASE / "sound")
    args = p.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    for story in args.ids:
        folder = KIT / "04_stories" / story
        shots = json.loads((folder / "camera.json").read_text(encoding="utf8"))["shots"]
        voice = (args.voice_dir / (story + ".flac")).resolve()
        target = (
            args.out
            / (
                story
                + ("-rain-in-reverse.mp4" if story == "A01" else "-narrated-board.mp4")
            )
        ).resolve()
        with tempfile.TemporaryDirectory() as d:
            temp = Path(d)
            if story == "A01":
                short(folder, target, voice, shots, temp)
            else:
                sp.run(
                    [
                        "ffmpeg",
                        "-y",
                        "-v",
                        "error",
                        "-i",
                        str(folder / "timing.mp4"),
                        "-i",
                        str(voice),
                        "-map",
                        "0:v",
                        "-map",
                        "1:a",
                        "-c:v",
                        "copy",
                        "-c:a",
                        "aac",
                        "-b:a",
                        "112k",
                        "-af",
                        "highpass=f=64,volume=1.4,alimiter=limit=0.93:latency=1:level=0,apad",
                        "-t",
                        str(shots[-1]["frame_out"] / 24),
                        "-movflags",
                        "+faststart",
                        str(target),
                    ],
                    check=True,
                )
        st = json.loads(
            sp.check_output(
                ["ffprobe", "-v", "error", "-of", "json", "-show_streams", str(target)]
            )
        )["streams"]
        assert [s["codec_type"] for s in st] == ["video", "audio"]
        assert (
            int(st[0]["nb_frames"]) == shots[-1]["frame_out"]
            and abs(float(st[0]["duration"]) - float(st[1]["duration"])) < 0.05
        )
        print(target, st[0]["nb_frames"], "frames", flush=True)


if __name__ == "__main__":
    main()
