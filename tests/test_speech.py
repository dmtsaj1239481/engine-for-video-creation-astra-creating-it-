"""Audio contract tests. ASTRA_TEST_ASR_MODEL opts into a local Whisper integration run."""

import json
import os
import shutil
import wave
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from astra import speech


class SpeechTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def file(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf8")
        return path

    def test_srt_timing_and_silence(self):
        srt = self.file(
            "cue.srt",
            "\ufeff1\n00:00:00,500 --> 00:00:01,250\n<b>Hello</b> world\n\n"
            "2\n00:00:01,800 --> 00:00:02,000\nLast\n",
        )
        got = speech.prepare(self.root, transcript=srt, tts="silent")
        self.assertEqual(got["source"], "transcript")
        self.assertEqual(got["duration"], 2)
        self.assertEqual(got["text"], "Hello world Last")
        self.assertEqual(got["words"][0]["s"], 0.5)
        self.assertEqual(got["words"][1]["e"], 1.25)
        self.assertEqual(got["words"][2]["s"], 1.8)
        with wave.open(str(self.root / "voice.wav")) as w:
            self.assertEqual((w.getframerate(), w.getnchannels(), w.getsampwidth()), (48000, 1, 2))

    def test_vtt(self):
        vtt = self.file("cue.vtt", "WEBVTT\n\n00:00.040 --> 00:01.400 align:start\nछोटा घर\n")
        text, words = speech.read_transcript(vtt)
        self.assertEqual(text, "छोटा घर")
        self.assertEqual(words[-1]["e"], 1.4)

    def test_json_variations(self):
        items = [
            {"startMs": 100, "endMs": 300, "text": "red"},
            {"words": [{"start": 0.4, "end": 0.7, "word": "blue"}]},
            {"w": "green", "s": 0.7, "e": 0.9},
        ]
        path = self.file("words.json", json.dumps({"segments": items}))
        text, words = speech.read_transcript(path)
        self.assertEqual(text, "red blue green")
        self.assertEqual(words[0], {"w": "red", "s": 0.1, "e": 0.3})

    def test_invalid_times_are_rejected(self):
        for bad in (float("nan"), -2, 1.8, 0.1):
            items = [{"w": "A", "s": 0, "e": 0.4}, {"w": "B", "s": bad, "e": 1}]
            with self.subTest(start=bad), self.assertRaises(ValueError):
                speech.read_transcript(self.file("bad.json", json.dumps(items)))

    def test_anchor_unrecognized_words_without_gaps(self):
        anchors = [{"w": "THE", "s": 0, "e": 0.2}, {"w": "pond", "s": 0.2, "e": 1}]
        words, ratio = speech._match("The blue pond.", anchors, 1)
        self.assertEqual([w["w"] for w in words], ["The", "blue", "pond."])
        self.assertGreater(ratio, 0.6)
        self.assertEqual(words[0]["s"], 0)
        self.assertEqual(words[0]["e"], words[1]["s"])
        self.assertEqual(words[1]["e"], words[2]["s"])
        self.assertEqual(words[2]["e"], 1)

    @skipUnless(shutil.which("ffmpeg"), "requires ffmpeg")
    def test_recording_wins_and_is_preserved_on_failure(self):
        folder = self.root / "render"
        speech._silence(self.root / "clip.wav", 1)
        srt = self.file("cue.srt", "00:00.2 --> 00:00.8\nWater\n")
        with (
            patch.object(speech, "_speak", side_effect=AssertionError),
            patch.object(speech, "_whisper", side_effect=AssertionError),
        ):
            data = speech.prepare(folder, audio=self.root / "clip.wav", transcript=srt, tts="elevenlabs")
            self.assertEqual(data["provider"], "recording")
            before = (folder / "voice.wav").read_bytes()
            self.file("cue.srt", "00:00.2 --> 00:10.8\nWater\n")
            with self.assertRaises(ValueError):
                speech.prepare(folder, audio=self.root / "clip.wav", transcript=srt)
            self.assertEqual(before, (folder / "voice.wav").read_bytes())

    @skipUnless(shutil.which("ffmpeg"), "requires ffmpeg")
    def test_auto_fallback_and_strict_asr(self):
        audio = self.root / "clip.wav"
        speech._silence(audio, 1)
        with patch.object(speech, "_whisper", side_effect=ImportError("test only")):
            auto = speech.prepare(self.root, audio=audio, text="Hello!")
            self.assertEqual(auto["source"], "estimate")
            self.assertIn("warning", auto)
            with self.assertRaisesRegex(RuntimeError, "ASR"):
                speech.prepare(self.root, audio=audio, text="Hello!", align="whisper")
            with self.assertRaisesRegex(RuntimeError, "ASR"):
                speech.prepare(self.root, audio=audio)

    @skipUnless(shutil.which("ffmpeg") and speech.find_spec("espeakng_loader"), "requires local eSpeak")
    def test_offline_event_clock(self):
        with patch.object(speech, "_whisper", side_effect=ImportError):
            data = speech.prepare(self.root, text="A blue pond.")
        self.assertEqual(data["source"], "espeak-events")
        self.assertEqual(data["match_ratio"], 1)
        self.assertGreater(data["duration"], 0.4)
        self.assertEqual(data["words"][-1]["w"], "pond.")
        with wave.open(str(self.root / "voice.wav")) as f:
            self.assertTrue(any(f.readframes(f.getnframes())))

    @skipUnless(os.getenv("ASTRA_TEST_ASR_MODEL"), "set ASTRA_TEST_ASR_MODEL to a local model")
    def test_real_asr(self):
        script = "How do you build a duck farm? Start by digging a pond, then fill it with water."
        model = os.environ["ASTRA_TEST_ASR_MODEL"]
        speech.prepare(self.root, text=script, align="estimate")
        asr = speech.prepare(
            self.root / "asr", audio=self.root / "voice.wav", align="whisper", model=model
        )
        self.assertIn("pond", asr["text"].lower())
        self.assertGreater(len(asr["words"]), 10)
        aligned = speech.prepare(
            self.root / "aligned",
            audio=self.root / "voice.wav",
            text=script,
            align="whisper",
            model=model,
        )
        self.assertEqual(" ".join(w["w"] for w in aligned["words"]), script)
        self.assertGreater(aligned["match_ratio"], 0.6)
