"""eval/run3/probe.py against a fake OpenAI-style server on 127.0.0.1 (CPU, no model): an error or a reply outside
mvp4.fact_schema() fails the probe with exit 1, a reply within it passes with exit 0; the request carries the anyOf."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE), str(ROOT)]
os.environ.setdefault("DEXRAG_MVP", "3")

import probe  # noqa: E402

ROW = {"status": "answer", "answer_type": "concise", "claims": [{"passage": 1, "row": "R3", "key": "5", "columns": ["軸 1 ID"]}]}
QUOTE = {"status": "answer", "answer_type": "concise", "claims": [{"text": "x", "passage": 1, "quote": "|5|6|0|1|"}]}


class Fake(BaseHTTPRequestHandler):
    answer: tuple[int, str] = (200, "")
    seen: list[dict] = []

    def do_POST(self):
        Fake.seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        code, content = Fake.answer
        body = (json.dumps({"choices": [{"message": {"content": content}}]}) if code == 200
                else json.dumps({"object": "error", "message": content})).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class Probe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.srv.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def run_probe(self, code: int, content: str) -> subprocess.CompletedProcess:
        Fake.answer, Fake.seen[:] = (code, content), []
        env = os.environ | {"DEXRAG_MVP": "3", "DEXRAG_ROWNUM": "1"}
        return subprocess.run([sys.executable, str(HERE / "probe.py"), "--url", self.url, "--model", "m"], env=env,
                              capture_output=True, text=True, timeout=120)

    def test_an_error_or_a_reply_outside_the_schema_stops_the_job(self):
        cases = [(400, "anyOf is not supported"), (500, "boom"), (200, "not json"),
                 (200, json.dumps({"status": "answer", "answer_type": "concise", "claims": [{"passage": 1}]})),
                 (200, json.dumps(ROW | {"claims": [ROW["claims"][0] | {"extra": 1}]})),
                 (200, json.dumps({"status": "maybe", "answer_type": "concise", "claims": []}))]
        for code, content in cases:
            with self.subTest(code=code, content=content):
                r = self.run_probe(code, content)
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertIn("run3 probe FAILED", r.stderr)

    def test_a_reply_within_the_schema_passes_and_the_request_carries_the_anyof(self):
        for reply in (ROW, QUOTE, {"status": "insufficient", "answer_type": "concise", "claims": []}):
            with self.subTest(reply=reply):
                r = self.run_probe(200, json.dumps(reply, ensure_ascii=False))
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn("run3 probe ok", r.stdout)
        sent = Fake.seen[0]
        items = sent["response_format"]["json_schema"]["schema"]["properties"]["claims"]["items"]
        self.assertEqual(len(items["anyOf"]), 2)
        self.assertEqual(sent["chat_template_kwargs"], {"enable_thinking": False})
        self.assertIn("[R", sent["messages"][-1]["content"])  # the passages carry row tags

    def test_without_rownum_the_probe_refuses(self):
        env = {k: v for k, v in os.environ.items() if k != "DEXRAG_ROWNUM"} | {"DEXRAG_MVP": "3"}
        r = subprocess.run([sys.executable, str(HERE / "probe.py"), "--url", self.url, "--model", "m"], env=env,
                           capture_output=True, text=True, timeout=120)
        self.assertNotEqual(r.returncode, 0)

    def test_the_validator_agrees_with_jsonschema(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema not installed")
        import mvp4
        from unittest.mock import patch
        with patch.dict(os.environ, {"DEXRAG_ROWNUM": "1"}):
            schema = mvp4.fact_schema()
        samples = [ROW, QUOTE, {}, {"status": "answer", "answer_type": "concise", "claims": [{"passage": True, "row": "R1", "key": "k", "columns": []}]},
                   ROW | {"claims": ROW["claims"] * 5}, ROW | {"x": 1}, QUOTE | {"answer_type": "long"},
                   {"status": "answer", "answer_type": "concise", "claims": [{"passage": 1, "row": "R1", "key": "k", "columns": [1]}]}]
        for x in samples:
            with self.subTest(x=x):
                self.assertEqual(probe.valid(x, schema), jsonschema.Draft202012Validator(schema).is_valid(x))


if __name__ == "__main__":
    unittest.main()
