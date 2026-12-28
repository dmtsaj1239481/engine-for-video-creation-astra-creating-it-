import contextlib
import io
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts import finish


class FinishTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="Astra's finish [test] ")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "source, a.mp4"
        self.source.write_bytes(b"original")
        self.output = self.root / "final video.mp4"

    def test_rejects_existing_files_and_invalid_options(self):
        self.output.write_bytes(b"existing")
        subs = self.root / "titles.ass"
        subs.touch()
        for args in (
            ["--out", self.source],
            ["--out", self.output],
            ["--encoder", "copy", "--subs", subs],
            ["--duration", "-1"],
            ["--duration", "nan"],
            ["--duration", "inf"],
            ["--audio", self.root / "missing.wav"],
        ):
            with (
                self.subTest(args=args),
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                finish.parse_args([str(self.source), *map(str, args)])
        self.assertEqual(self.source.read_bytes(), b"original")
        self.assertEqual(self.output.read_bytes(), b"existing")

    @patch("scripts.finish.shutil.which", return_value="ffmpeg")
    @patch("scripts.finish.subprocess.run")
    def test_auto_retries_failed_amf_encode(self, run, which):
        def encode(cmd, **kwargs):
            if "-frames:v" in cmd:
                return subprocess.CompletedProcess(cmd, 0)
            path = Path(kwargs["cwd"]) / cmd[-1]
            if "h264_amf" in cmd:
                path.write_bytes(b"partial")
                raise subprocess.CalledProcessError(1, cmd)
            path.write_bytes(b"complete")

        run.side_effect = encode
        args = finish.parse_args([str(self.source), "--out", str(self.output)])
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            finish.finish(args)
        probe, amd, cpu = [call.args[0] for call in run.call_args_list]
        self.assertIn("h264_amf", probe)
        self.assertIn("8M", amd)
        self.assertIn("libx264", cpu)
        self.assertIn("veryfast", cpu)
        self.assertIn("18", cpu)
        self.assertIn("192k", cpu)
        self.assertIn(str(self.source.resolve()), cpu)
        self.assertEqual(self.output.read_bytes(), b"complete")
        self.assertEqual(self.source.read_bytes(), b"original")

    @patch("scripts.finish.shutil.which", return_value="ffmpeg")
    @patch("scripts.finish.subprocess.run")
    def test_probe_timeout_and_failed_cpu_leave_no_output(self, run, which):
        run.side_effect = [
            subprocess.TimeoutExpired("ffmpeg", 15),
            subprocess.CalledProcessError(1, "ffmpeg"),
        ]
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(finish.main([str(self.source)]), 1)
        self.assertIn("libx264", run.call_args.args[0])
        self.assertEqual(list(self.root.iterdir()), [self.source])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
    def test_real_subtitles_external_audio_and_copy(self):
        def ffmpeg(*args):
            return subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", *args])

        if b" subtitles " not in ffmpeg("-filters"):
            self.skipTest("Install FFmpeg with libass for subtitle tests")
        self.source.unlink()
        ffmpeg(
            "-f",
            "lavfi",
            "-i",
            "color=black:s=320x180:r=10:d=1",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=48000:d=1",
            "-c:v",
            "libx264",
            "-c:a",
            "aac",
            self.source,
        )
        mix = self.root / "short mix.wav"
        ffmpeg("-f", "lavfi", "-i", "sine=sample_rate=48000:duration=0.4", mix)
        srt = self.root / "captions.srt"
        srt.write_text("1\n00:00:00,000 --> 00:00:00,900\nHello Astra\n", encoding="utf8")
        subs = self.root / "writer's [cut], v1.ass"
        ffmpeg("-i", srt, subs)
        fonts = self.root / "Astra's fonts"
        fonts.mkdir()
        font = Path(finish.__file__).resolve().parents[1] / "astra/fonts/NotoSans-ExtraBold.ttf"
        shutil.copyfile(font, fonts / font.name)
        subs.write_text(subs.read_text(encoding="utf8").replace("Arial", "Noto Sans"), encoding="utf8")
        script = Path(finish.__file__).resolve()
        base = [str(script), self.source.name, "--audio", str(mix)]
        subprocess.run(
            [
                sys.executable,
                *base,
                "--subs",
                subs.name,
                "--fonts",
                fonts.name,
                "--encoder",
                "libx264",
                "--out",
                self.output.name,
            ],
            cwd=self.root,
            check=True,
            capture_output=True,
        )
        streams = json.loads(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "stream=codec_name,duration",
                    "-of",
                    "json",
                    self.output,
                ]
            )
        )["streams"]
        self.assertEqual([item["codec_name"] for item in streams], ["h264", "aac"])
        for stream in streams:
            self.assertAlmostEqual(float(stream["duration"]), 1, delta=0.06)
        frame = ffmpeg("-i", self.output, "-frames:v", "1", "-pix_fmt", "gray", "-f", "rawvideo", "-")
        self.assertGreater(max(frame), 150)
        samples = ffmpeg("-i", self.output, "-ac", "1", "-ar", "8000", "-f", "u8", "-")
        self.assertGreater(max(samples[:2400]), 132)
        self.assertLessEqual(max(samples[-2000:]), 129)

        subprocess.run(
            [sys.executable, *base, "--encoder", "copy"], cwd=self.root, check=True, capture_output=True
        )
        copied = self.root / "source, a-finished.mp4"
        digest = ["-map", "0:v:0", "-c:v", "copy", "-f", "hash", "-"]
        self.assertEqual(ffmpeg("-i", self.source, *digest), ffmpeg("-i", copied, *digest))
