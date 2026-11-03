#!/usr/bin/env python3
"""Unit tests for DEMO-1 (stdlib unittest, CPU, no network)."""
from __future__ import annotations

import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("DEXRAG_MVP", "3")
os.environ.setdefault("HF_HUB_OFFLINE", "1")

from demo.server import (  # noqa: E402
    INSUFFICIENT_JSON,
    MAX_QUESTION_CHARS,
    DemoEngine,
    ReplayLLM,
    create_server,
    mvp3_gpu,
    mvp4,
    retrieve,
    torch,
)

REPLAY_FILE = ROOT / "gpu_job" / "mvp4_out_run12" / "qwen3.6-27b.jsonl"  # run12, not the latest host run
RUN12_FILE = ROOT / "eval" / "results" / "MVP4_dev_run12_answers.jsonl"


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


class TestDemo(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.dev_by_id = {q["id"]: q for q in mvp3_gpu.dev()}
        cls.run12_by_id = {r["id"]: r for r in _load_jsonl(RUN12_FILE)}
        cls.reqs_by_key = {
            r["key"]: r for r in _load_jsonl(ROOT / "gpu_job" / "mvp4_requests_run12.jsonl") if r.get("key", "").startswith("qwen3.6-27b|")
        }
        cls.pass_qid = "mvp3-002"
        cls.pass_q = cls.dev_by_id[cls.pass_qid]["question"]
        cls.pass_want = cls.run12_by_id[cls.pass_qid]
        cls.pass_chunks = cls.reqs_by_key[f"qwen3.6-27b|{cls.pass_qid}|k10"]["chunk_ids"]

        # Fast fake encoder (4-dim dense + 2x4 fp16 colbert) and scorer that prioritises the known top chunks.
        want_rank = {cid: len(cls.pass_chunks) - i for i, cid in enumerate(cls.pass_chunks)}
        chunks = retrieve.load_chunks()
        prefix_to_cid = {retrieve.prefix_text(c, c["text"]): c["chunk_id"] for c in chunks}
        for cid in cls.pass_chunks:
            pass

        def fake_enc(text: str):
            cid = prefix_to_cid.get(text)
            boost = float(want_rank.get(cid, 0)) if cid else 1.0
            v = [1.0, boost * 0.01, 0.0, 0.0]
            colb = torch.tensor([[1.0, boost * 0.01, 0.0, 0.0]], dtype=torch.float16)
            return v, colb

        def fake_sc(pairs: list[tuple[str, str]]) -> list[tuple[float, float]]:
            out = []
            for _q, doc in pairs:
                cid = prefix_to_cid.get(doc, "")
                score = float(want_rank.get(cid, -10))
                out.append((score, 0.5))
            return out

        cls.engine = DemoEngine(
            device="cpu",
            replay=REPLAY_FILE,
            enc=fake_enc,
            sc=fake_sc,
        )
        cls.server = create_server("127.0.0.1", 0, cls.engine)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def _post_ask(self, payload: dict) -> tuple[int, dict]:
        req = urllib.request.Request(
            f"{self.base_url}/ask",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            with err:
                return err.code, json.loads(err.read().decode("utf-8"))

    def test_replay_llm(self) -> None:
        replay = ReplayLLM(REPLAY_FILE, model_name="qwen3.6-27b")
        out = replay(self.pass_q)
        parsed = json.loads(out)
        self.assertEqual(parsed["status"], "answer")
        self.assertTrue(len(parsed["claims"]) > 0)

        unknown = replay("這不是開發集裡的問題，請問某型號如何設定？")
        self.assertEqual(unknown, INSUFFICIENT_JSON)

    def test_get_routes(self) -> None:
        with urllib.request.urlopen(f"{self.base_url}/", timeout=10) as resp:
            html = resp.read().decode("utf-8")
            self.assertEqual(resp.status, 200)
            self.assertIn("請客戶補充型號", html)
            self.assertIn("手冊查無", html)
            self.assertIn("details", html)

        with urllib.request.urlopen(f"{self.base_url}/questions", timeout=10) as resp:
            qs = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(resp.status, 200)
            self.assertIsInstance(qs, list)

    def test_ask_dev_pass_question_matches_run12(self) -> None:
        status, data = self._post_ask({"question": self.pass_q})
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], self.pass_want["status"])
        self.assertEqual(data["reply"], self.pass_want["reply"])
        self.assertEqual(data["model"], "qwen3.6-27b")
        self.assertTrue(len(data["claims"]) > 0)
        for cl in data["claims"]:
            self.assertIn("text", cl)
            self.assertIn("title", cl)
            self.assertIn("doc_id", cl)
            self.assertIn("pages", cl)
            self.assertIn("quote", cl)
        self.assertIn("retrieval_s", data["timings"])
        self.assertIn("llm_s", data["timings"])
        self.assertIn("total_s", data["timings"])

    def test_ask_no_product_returns_clarify(self) -> None:
        clarify_ids = [qid for qid, r in self.run12_by_id.items() if r["status"] == "clarify"]
        self.assertTrue(len(clarify_ids) > 0)
        cid = clarify_ids[0]
        clarify_q = self.dev_by_id[cid]["question"]
        status, data = self._post_ask({"question": clarify_q})
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "clarify")
        self.assertEqual(data["reply"], self.run12_by_id[cid]["reply"])
        self.assertEqual(data["claims"], [])

    def test_ask_overlong_question_refused(self) -> None:
        long_q = "EC550 " + ("參數" * (MAX_QUESTION_CHARS // 2 + 10))
        self.assertGreater(len(long_q), MAX_QUESTION_CHARS)
        status, data = self._post_ask({"question": long_q})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    @unittest.skipUnless(os.environ.get("DEMO_REAL") == "1", "set DEMO_REAL=1 to run with real bge-m3 encoder")
    def test_real_path(self) -> None:
        real_engine = DemoEngine(device="cpu", replay=REPLAY_FILE)
        res = real_engine.ask(self.pass_q)
        self.assertEqual(res["status"], self.pass_want["status"])
        self.assertEqual(res["reply"], self.pass_want["reply"])


if __name__ == "__main__":
    unittest.main()
