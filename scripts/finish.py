"""Finish an existing video with FFmpeg. Run python scripts/finish.py --help."""

import argparse
import math
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ENCODERS = {
    "h264_amf": ["-c:v", "h264_amf", "-b:v", "8M", "-pix_fmt", "yuv420p"],
    "libx264": ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p"],
    "copy": ["-c:v", "copy"],
}


def parse_args(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path, help="Rendered source video")
    p.add_argument("--audio", type=Path, help="Replace the soundtrack with this file")
    p.add_argument("--subs", "--subtitles", type=Path, help="Burn in ASS or SRT captions")
    p.add_argument("--fonts", "--fonts-dir", type=Path, help="Directory of subtitle fonts")
    p.add_argument("--out", "--output", "-o", type=Path, help="New MP4, default VIDEO-finished.mp4")
    p.add_argument(
        "--encoder",
        choices=["auto", *ENCODERS],
        default="auto",
        help="Auto tries AMD AMF then CPU. Copy keeps the video bitstream",
    )
    p.add_argument("--duration", type=float, metavar="SECONDS", help="Limit the output length")
    p.add_argument("--shortest", action="store_true", help="Stop when either video or audio ends")
    a = p.parse_args(argv)
    if a.duration is not None and (not math.isfinite(a.duration) or a.duration <= 0):
        p.error("--duration requires a positive number of seconds")
    if a.subs and a.encoder == "copy":
        p.error("Burning captions requires --encoder auto, h264_amf or libx264")
    if a.subs and a.subs.suffix.lower() not in {".ass", ".srt"}:
        p.error("Use an .ass or .srt subtitle file")
    if a.fonts and (not a.subs or not a.fonts.is_dir()):
        p.error("--fonts requires --subs and an existing font directory")
    for path in (a.video, a.audio, a.subs):
        if path and not path.is_file():
            p.error(f"Missing input file {path}")
    a.out = a.out or a.video.with_name(a.video.stem + "-finished.mp4")
    if a.out.suffix.lower() != ".mp4":
        p.error("Use a .mp4 output path")
    if a.out.exists() or a.out.is_symlink():
        p.error(f"Choose a new output file. Refusing to overwrite {a.out}")
    return a


def subtitle_filter(subs, fonts, work):
    # libavfilter parses drive letters, quotes and commas even with shell=False.
    # Use fixed local names for filter arguments on every platform.
    name = "captions" + subs.suffix.lower()
    shutil.copyfile(subs, work / name)
    if not fonts:
        bundled = Path(__file__).resolve().parents[1] / "astra" / "fonts"
        options = [subs.parent / "fonts", Path("fonts"), bundled]
        fonts = next((path for path in options if path.is_dir()), None)
    value = f"subtitles={name}"
    if fonts:
        folder = work / "fonts"
        folder.mkdir()
        for file in fonts.iterdir():
            if file.suffix.lower() in {".otf", ".ttf", ".ttc", ".otc"} and file.is_file():
                shutil.copyfile(file, folder / file.name)
        value += ":fontsdir=fonts"
    return value


def amf_ready(ffmpeg):
    # Listing encoders checks the FFmpeg build. Encoding a frame also tests the driver.
    cmd = [
        *ffmpeg,
        "-f",
        "lavfi",
        "-i",
        "color=black:s=1280x720:r=30",
        "-frames:v",
        "1",
        *ENCODERS["h264_amf"],
        "-f",
        "null",
        "-",
    ]
    try:
        return subprocess.run(cmd, check=False, capture_output=True, timeout=15).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def finish(a):
    executable = shutil.which("ffmpeg")
    if not executable:
        raise RuntimeError("Install FFmpeg and add it to PATH")
    ffmpeg = [str(Path(executable).resolve()), "-nostdin", "-hide_banner", "-loglevel", "error"]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="astra-finish-", dir=a.out.parent) as temp:
        work = Path(temp)
        cmd = [*ffmpeg, "-stats", "-y", "-abort_on", "empty_output", "-i", str(a.video.resolve())]
        if a.audio:
            cmd += ["-i", str(a.audio.resolve())]
        cmd += ["-map", "0:v:0", "-map", "1:a:0" if a.audio else "0:a:0?"]
        if a.subs:
            cmd += ["-vf", subtitle_filter(a.subs, a.fonts, work)]
        if a.audio and not a.shortest:
            cmd += ["-af", "apad"]
        if a.audio or a.shortest:
            cmd += ["-shortest"]
        if a.duration:
            cmd += ["-t", str(a.duration)]
        cmd += ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]

        encoders = [a.encoder]
        if a.encoder == "auto":
            encoders = ["libx264"]
            if amf_ready(ffmpeg):
                encoders.insert(0, "h264_amf")
            else:
                print("AMF probe unavailable or failed. Using libx264.", file=sys.stderr)
        for encoder in encoders:
            print(f"Video encoder {encoder}", flush=True)
            try:
                subprocess.run([*cmd, *ENCODERS[encoder], "result.mp4"], cwd=work, check=True)
                break
            except subprocess.CalledProcessError:
                if encoder == encoders[-1]:
                    raise
                print("AMF encode failed. Retrying with libx264.", file=sys.stderr)

        # Reserve the name after encoding in case another job finished first.
        a.out.touch(exist_ok=False)
        (work / "result.mp4").replace(a.out)


def main(argv=None):
    args = parse_args(argv)
    try:
        finish(args)
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"Could not finish video. {exc}", file=sys.stderr)
        return 1
    print(f"Saved {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
