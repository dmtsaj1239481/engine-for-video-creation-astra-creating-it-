import copy
import json
import unittest
from unittest.mock import patch

from astra import director as d


def timed(text, step=0.38):
    return [dict(w=w, s=i * step, e=i * step + step * 0.94) for i, w in enumerate(text.split())]


class DirectorTest(unittest.TestCase):
    def test_every_offline_demo(self):
        for lang in ("en", "hi", "ur", "hi-Latn"):
            for world in d.WORLDS:
                with self.subTest(lang=lang, world=world):
                    words = timed(d.script_for(world, language=lang))
                    duration = len(words) * 0.38
                    board = d.direct(words, duration)
                    self.assertEqual(board["world"], world)
                    self.assertEqual(board["shots"][-1]["end"], duration)
                    self.assertEqual(board["shots"][-1]["progress"], 1)
                    self.assertEqual(board["shots"][0]["start"], 0)
                    self.assertEqual(
                        " ".join(s["caption"] for s in board["shots"]), " ".join(w["w"] for w in words)
                    )
                    if world == "farm":
                        visible = {s["focus"] for s in board["shots"]}
                        self.assertTrue(set(d.FOCUS[world]).issubset(visible))

    def test_transcript_times_and_ordered_build(self):
        words = timed("A duck farm. Build the pond. Add the ducks. Add a fence. Return to the pond.", 0.6)
        board = d.direct(words, words[-1]["e"], "farm")
        self.assertEqual([s["focus"] for s in board["shots"]], ["wide", "pond", "duck", "fence", "pond"])
        self.assertEqual([s["start"] for s in board["shots"]], [words[i]["s"] for i in (0, 5, 8, 11, 15)])

    def test_edit_validation(self):
        original = d.direct(timed("pine trees and waterfall at the cabin", 0.8), 6, "nature")
        for key, bad in (
            ("start", 3),
            ("end", 99),
            ("end", float("nan")),
            ("progress", -1),
            ("camera", "fly"),
            ("focus", "feeder"),
            ("sfx", "bang"),
        ):
            b = copy.deepcopy(original)
            b["shots"][0][key] = bad
            with self.assertRaises(ValueError):
                d.validate_board(b, 6)
        original["assets"] = []
        self.assertEqual(d.validate_board(original, 6), original)

    def test_malformed_and_short_inputs(self):
        for words in ([], [{}], [{"w": "a", "s": -1, "e": 0}], [{"w": "a", "s": 1, "e": 0.5}]):
            with self.assertRaises(ValueError):
                d.direct(words, 1)
        short = d.direct(timed("pond"), 0.38)
        self.assertEqual(len(short["shots"]), 1)
        with self.assertRaisesRegex(ValueError, "No matching set"):
            d.resolve_world("flamenco lessons")

    @patch("astra.director.urllib.request.build_opener")
    @patch.dict(
        "os.environ",
        {
            "ASTRA_OPENAI_BASE_URL": "http://localhost:1234/v1",
            "OPENAI_API_KEY": "never-forward",
            "ASTRA_OPENAI_KEY": "",
        },
    )
    def test_openai_compatible_and_invalid_reply(self, opener):
        reply = opener.return_value.open.return_value.__enter__.return_value
        response = {"choices": [{"message": {"content": json.dumps({"script": "Water flows."})}}]}
        reply.read.return_value = json.dumps(response).encode()
        self.assertEqual(d.script_for("river", planner="openai"), "Water flows.")
        req = opener.return_value.open.call_args.args[0]
        self.assertIsNone(req.get_header("Authorization"))
        self.assertTrue(req.full_url.endswith("/v1/chat/completions"))
        reply.read.return_value = b"not JSON"
        with self.assertRaises(ValueError):
            d.script_for("river", planner="openai")

    @patch("astra.director.urllib.request.build_opener")
    @patch.dict("os.environ", {"GEMINI_API_KEY": "demo-only", "ASTRA_GEMINI_MODEL": "test"})
    def test_gemini_retiming_and_validation(self, opener):
        reply = opener.return_value.open.return_value.__enter__.return_value
        shots = [
            {"index": 0, "focus": "wide", "camera": "wide", "sfx": "none"},
            {"index": 3, "focus": "pond", "camera": "track", "sfx": "splash"},
        ]

        def render():
            raw = json.dumps({"world": "farm", "shots": shots})
            reply.read.return_value = json.dumps(
                {"candidates": [{"content": {"parts": [{"text": raw}]}}]}
            ).encode()
            return d.direct(timed("Look at the pond", 1), 4, planner="gemini")

        self.assertEqual(render()["shots"][1]["start"], 3)
        shots[1]["index"] = 400
        with self.assertRaises(ValueError):
            render()
