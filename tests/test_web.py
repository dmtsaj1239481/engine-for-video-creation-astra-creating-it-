"""Loopback Studio tests. All jobs use a small local substitute for the external CLI."""

import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

try:
    from fastapi.testclient import TestClient
    from astra import web
except ImportError:
    TestClient = None

FAKE = """
from pathlib import Path
import json,sys
out = Path(sys.argv[1]) / 'run'
out.mkdir(exist_ok=True)
board = {'world':'farm','shots':[{'start':0,'end':3,'progress':1,
         'focus':'duck','camera':'close','caption':'Duck','sfx':'pop'}]}
if not (out / 'board.json').exists():
    (out / 'board.json').write_text(json.dumps(board))
for name in ('config.json','words.json','voice.wav'):
    (out / name).write_text('{}')
print('Frame 1/1')
"""


@unittest.skipUnless(TestClient, "Install FastAPI and httpx")
class StudioTests(unittest.TestCase):
    def setUp(self):
        storage = TemporaryDirectory()
        self.addCleanup(storage.cleanup)
        self.folder = Path(storage.name)
        mock = patch.object(
            web, "command", side_effect=lambda folder, _: [sys.executable, "-c", FAKE, str(folder)]
        )
        mock.start()
        self.addCleanup(mock.stop)
        self.client = TestClient(
            web.create_app(self.folder), base_url="http://127.0.0.1", headers={"x-astra": "studio"}
        )
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def wait(self, response):
        self.assertEqual(response.status_code, 202, response.text)
        key = response.json()["id"]
        for attempt in range(120):
            job = self.client.get("/api/jobs/" + key).json()
            if job["state"] == "ready":
                return job
            time.sleep(0.025)
        self.fail(str(job))

    def test_plan_edit_and_render(self):
        result = self.wait(self.client.post("/api/jobs", data={"topic": "Ducks", "plan-only": "yes"}))
        self.assertTrue(result["editable"])
        self.assertIn("Frame 1/1", result["log"])
        url = "/api/jobs/" + result["id"]
        board = self.client.get(url + "/files/board.json").json()
        board["shots"][0]["camera"] = "overhead"
        revised = self.wait(self.client.post(url + "/retry", json={"board": board, "render": True}))
        self.assertEqual(revised["action"], "render")
        self.assertNotEqual(revised["id"], result["id"])
        self.assertEqual(
            self.client.get("/api/jobs/" + revised["id"] + "/files/board.json").json(), board
        )
        self.assertNotEqual(self.client.get(url + "/files/board.json").json(), board)
        self.assertEqual(self.client.get(url + "/files/config.json").status_code, 404)
        board["shots"][0]["camera"] = "missing"
        self.assertEqual(
            self.client.post(url + "/retry", json={"board": board, "render": True}).status_code, 422
        )

    def test_recording_with_transcript(self):
        files = {"audio": ("../../clip.WAV", b"data"), "transcript": ("source.srt", b"data")}
        result = self.wait(self.client.post("/api/jobs", files=files))
        self.assertEqual(result["inputs"], {"audio": "audio.wav", "transcript": "transcript.srt"})
        self.assertEqual(self.client.get("/api/options").status_code, 200)
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_remote_and_format_checks(self):
        for data in [
            {"topic": "Ducks", "planner": "gemini"},
            {"topic": "Ducks", "tts": "edge"},
            {"script": "hello", "quality": "bad"},
            {"topic": "x", "script": "x"},
        ]:
            self.assertEqual(self.client.post("/api/jobs", data=data).status_code, 422)
        self.assertEqual(
            self.client.post(
                "/api/jobs", data={"topic": "X"}, headers={"origin": "https://example.org"}
            ).status_code,
            403,
        )
        self.assertEqual(self.client.get("/api/jobs").json(), [])
        self.assertEqual(self.client.get("/", headers={"host": "example.org"}).status_code, 400)
