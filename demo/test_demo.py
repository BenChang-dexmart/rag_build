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
from types import SimpleNamespace
from unittest.mock import patch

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
    resolve_followup_question,
    torch,
)
import reason  # noqa: E402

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
            self.assertIn("需要補充型號", html)
            self.assertIn("手冊查無", html)
            self.assertIn("已核對", html)
            self.assertIn("手冊原文", html)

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
        self.assertNotIn("state", data)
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

    def test_inferred_followup_joins_only_a_product_and_filler(self) -> None:
        seen = []
        original = self.engine.ask
        self.engine.ask = lambda q, mode=None: (seen.append(q) or {"status": "answer", "reply": "ok", "claims": []})
        pending = "額定轉矩是多少？"
        try:
            cases = ["M1", "我用的是 M1", "是 RMS1 的", "I use DEV", "we use M1", "our model is RMS1"]
            for turn in cases:
                self.assertTrue(reason.named_products(turn, self.engine), turn)
                status, data = self._post_ask({"question": turn, "state": {
                    "pending": pending, "candidates": ["m1"], "inferred": True}})
                self.assertEqual(status, 200)
                self.assertEqual(data["reply"], "ok")
        finally:
            self.engine.ask = original
        self.assertEqual(seen, [f"{turn} {pending}" for turn in cases])

    def test_inferred_followup_with_a_new_question_does_not_join(self) -> None:
        seen = []
        original = self.engine.ask
        self.engine.ask = lambda q, mode=None: (seen.append(q) or {"status": "answer", "reply": "ok", "claims": []})
        turn = "M1 的 CAN 鮑率怎麼設？"
        try:
            self.assertTrue(reason.named_products(turn, self.engine), turn)
            status, _ = self._post_ask({"question": turn, "state": {
                "pending": "額定轉矩是多少？", "candidates": ["m1"], "inferred": True}})
            self.assertEqual(status, 200)
        finally:
            self.engine.ask = original
        self.assertEqual(seen, [turn])

    def test_clarify_followup_always_joins_the_reply(self) -> None:
        seen = []
        original = self.engine.ask
        self.engine.ask = lambda q, mode=None: (seen.append(q) or {"status": "answer", "reply": "ok", "claims": []})
        pending = "這台的電源輸入範圍是多少？"
        turns = ["交流那台", "我用 M1，電壓範圍呢？"]
        try:
            for turn in turns:
                status, _ = self._post_ask({"question": turn, "state": {
                    "pending": pending, "candidates": [], "inferred": False}})
                self.assertEqual(status, 200)
        finally:
            self.engine.ask = original
        self.assertEqual(seen, [f"{turn} {pending}" for turn in turns])

    def test_general_mode_matches_the_default_path(self) -> None:
        seen = []
        original = self.engine._ask_fact
        expected = {"status": "answer", "reply": "same", "claims": []}
        self.engine._ask_fact = lambda q: (seen.append(q) or dict(expected))
        try:
            with patch.dict(os.environ, {"DEXRAG_REASON": "0"}, clear=False):
                absent_status, absent = self._post_ask({"question": "M1"})
                general_status, general = self._post_ask({"question": "M1", "mode": "general"})
        finally:
            self.engine._ask_fact = original
        self.assertEqual((absent_status, absent), (200, expected))
        self.assertEqual((general_status, general), (200, expected))
        self.assertEqual(seen, ["M1", "M1"])

    def test_think_mode_routes_to_reason_with_graph2_for_one_request(self) -> None:
        expected = {"status": "answer", "reply": "think", "claims": []}
        with patch.dict(os.environ, {"DEXRAG_REASON": "0", "DEXRAG_GRAPH2": "0",
                                     "DEXRAG_REASON_THINK": "0"}, clear=False), \
                patch.object(reason, "ask_live", return_value=expected) as ask_live:
            status, data = self._post_ask({"question": "M1 的 CAN 鮑率怎麼設？", "mode": "think"})
            unchanged = (os.environ["DEXRAG_REASON"], os.environ["DEXRAG_GRAPH2"],
                         os.environ["DEXRAG_REASON_THINK"])
        self.assertEqual((status, data), (200, expected))
        ask_live.assert_called_once_with(
            self.engine, "M1 的 CAN 鮑率怎麼設？", graph2_enabled=True,
        )
        self.assertEqual(unchanged, ("0", "0", "0"))

    def test_think_mode_keeps_operator_enabled_thinking(self) -> None:
        expected = {"status": "answer", "reply": "think", "claims": []}
        with patch.dict(os.environ, {"DEXRAG_REASON_THINK": "1"}, clear=False), \
                patch.object(reason, "ask_live", return_value=expected) as ask_live:
            status, data = self._post_ask({"question": "M1 的 CAN 鮑率怎麼設？", "mode": "think"})
        self.assertEqual((status, data), (200, expected))
        ask_live.assert_called_once_with(
            self.engine, "M1 的 CAN 鮑率怎麼設？", graph2_enabled=True,
        )

    def test_reason_environment_still_forces_reasoning_for_general_requests(self) -> None:
        expected = {"status": "answer", "reply": "forced", "claims": []}
        with patch.dict(os.environ, {"DEXRAG_REASON": "1", "DEXRAG_GRAPH2": "0",
                                     "DEXRAG_REASON_THINK": "0"}, clear=False), \
                patch.object(reason, "ask_live", return_value=expected) as ask_live:
            status, data = self._post_ask({"question": "M1", "mode": "general"})
        self.assertEqual((status, data), (200, expected))
        ask_live.assert_called_once_with(self.engine, "M1")

    def test_resolved_pending_question_is_length_checked(self) -> None:
        pending = "問題" * (MAX_QUESTION_CHARS // 2 + 1)
        status, data = self._post_ask({"question": "M1", "state": {"pending": pending}})
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    def test_retrieval_markers_do_not_leak_between_requests(self) -> None:
        chunk = self.engine.chunks[0]
        cid = chunk["chunk_id"]
        original_search = self.engine.ix.search
        self.engine.ix.search = lambda question, n: [(0.75, chunk)]
        try:
            with patch.object(mvp4, "widen", return_value=[cid]), \
                    patch.object(mvp4, "exact", return_value=[]), \
                    patch.object(retrieve, "doc_products", return_value={chunk["doc_id"]: "m1"}):
                first = self.engine._retrieve_routed_chunks("first", ["m1"])[2][0]
                second = self.engine._retrieve_routed_chunks("second", ["m1"])[2][0]
        finally:
            self.engine.ix.search = original_search
        self.assertTrue(first["_retrieval_hit"])
        self.assertTrue(second["_retrieval_hit"])
        self.assertNotIn("_retrieval_hit", chunk)
        self.assertNotIn("family", chunk)
        self.assertNotIn("ce_score", chunk)

    @unittest.skipUnless(os.environ.get("DEMO_REAL") == "1", "set DEMO_REAL=1 to run with real bge-m3 encoder")
    def test_real_path(self) -> None:
        real_engine = DemoEngine(device="cpu", replay=REPLAY_FILE)
        res = real_engine.ask(self.pass_q)
        self.assertEqual(res["status"], self.pass_want["status"])
        self.assertEqual(res["reply"], self.pass_want["reply"])


class TestFollowupAndModes(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = SimpleNamespace(rule=retrieve.Analyzer(retrieve.DEFAULT))

    def test_inferred_followup_requires_only_product_and_filler(self) -> None:
        pending = "額定轉矩是多少？"
        state = {"pending": pending, "candidates": ["m1"], "inferred": True}
        for turn in ("M1", "我用的是 M1", "是 RMS1 的", "I use DEV", "we use M1", "our model is RMS1"):
            with self.subTest(turn=turn):
                self.assertTrue(reason.named_products(turn, self.engine), turn)
                self.assertEqual(resolve_followup_question(turn, state, self.engine), f"{turn} {pending}")

    def test_inferred_full_question_stays_new(self) -> None:
        turn = "M1 的 CAN 鮑率怎麼設？"
        self.assertTrue(reason.named_products(turn, self.engine), turn)
        self.assertEqual(
            resolve_followup_question(turn, {"pending": "額定轉矩是多少？", "inferred": True}, self.engine),
            turn,
        )

    def test_clarify_always_joins_any_reply(self) -> None:
        pending = "這台的電源輸入範圍是多少？"
        for state in (
            {"pending": pending, "inferred": False},
            {"pending": pending},  # page-owned clarify state
        ):
            self.assertEqual(resolve_followup_question("交流那台", state, self.engine),
                             f"交流那台 {pending}")

    def test_mode_dispatch_passes_parameters_without_mutating_environment(self) -> None:
        expected = {"status": "answer", "reply": "same", "claims": []}
        calls = []
        engine = SimpleNamespace(lock=threading.RLock(),
                                 _ask_fact=lambda question: (calls.append(("general", question)) or expected))
        with patch.dict(os.environ, {"DEXRAG_REASON": "0", "DEXRAG_GRAPH2": "0",
                                     "DEXRAG_REASON_THINK": "0"}, clear=False):
            import flow  # Flow-1 item 12: no mode = the flow controller; "general" = the fact route alone
            with patch.object(flow, "ask", side_effect=lambda e, q: (calls.append(("flow", q)) or expected)):
                self.assertEqual(DemoEngine.ask(engine, "M1"), expected)
            self.assertEqual(DemoEngine.ask(engine, "M1", mode="general"), expected)
            with self.assertRaises(ValueError):
                DemoEngine.ask(engine, "M1", mode="auto")
            observed = []

            def fake_ask_live(target_engine, question, **kwargs):
                observed.append((target_engine, question, kwargs,
                                 os.environ.get("DEXRAG_REASON_THINK")))
                return expected

            with patch.object(reason, "ask_live", side_effect=fake_ask_live):
                self.assertEqual(DemoEngine.ask(engine, "M1", mode="think"), expected)
            self.assertEqual((os.environ["DEXRAG_REASON"], os.environ["DEXRAG_GRAPH2"],
                              os.environ["DEXRAG_REASON_THINK"]), ("0", "0", "0"))
        self.assertEqual(calls, [("flow", "M1"), ("general", "M1")])
        self.assertEqual(observed, [(engine, "M1", {"graph2_enabled": True}, "0")])

    def test_fact_claims_keep_the_revision_notice_for_a_further_step(self) -> None:
        notice = [{"text": "注意：較舊版記載 32。", "doc": "bvp-com-zh", "old": "32"}]
        answer = {"status": "answer", "reply": "r", "claims": [
            {"text": "up to 16", "cite": ["bvp-com-en", 4, 4], "quote": "16", "revision_notices": notice},
            {"text": "plain", "cite": ["bvp-com-en", 5, 5], "quote": "p"}]}
        engine = SimpleNamespace(lock=threading.RLock(), retrieve_chunks=lambda q: (["BVP"], [], [{}]),
                                 call_llm=lambda q, m: "{}", titles={}, replay=None, llm_model="m", model_name="m")
        import mvp4
        with patch.object(mvp4, "messages", return_value=[]), patch.object(mvp4, "answer", return_value=answer):
            got = DemoEngine._ask_fact(engine, "q")
        self.assertEqual(got["claims"][0]["revision_notices"], notice)
        self.assertNotIn("revision_notices", got["claims"][1])  # the reply shape is unchanged where there is none

    def test_reason_environment_forces_reasoning_on_general_mode(self) -> None:
        expected = {"status": "answer", "reply": "forced", "claims": []}
        engine = SimpleNamespace(lock=threading.RLock(), _ask_fact=lambda _question: self.fail("fact route used"))
        with patch.dict(os.environ, {"DEXRAG_REASON": "1", "DEXRAG_REASON_THINK": "0"}, clear=False), \
                patch.object(reason, "ask_live", return_value=expected) as ask_live:
            self.assertEqual(DemoEngine.ask(engine, "M1", mode="general"), expected)
        ask_live.assert_called_once_with(engine, "M1")

    def test_think_mode_passes_operator_enabled_thinking(self) -> None:
        expected = {"status": "answer", "reply": "think", "claims": []}
        engine = SimpleNamespace(lock=threading.RLock())
        with patch.dict(os.environ, {"DEXRAG_REASON_THINK": "1"}, clear=False), \
                patch.object(reason, "ask_live", return_value=expected) as ask_live:
            self.assertEqual(DemoEngine.ask(engine, "M1", mode="think"), expected)
        ask_live.assert_called_once_with(engine, "M1", graph2_enabled=True)

    def test_general_request_completes_while_think_request_is_in_progress(self) -> None:
        think_started = threading.Event()
        release_think = threading.Event()
        general_completed = threading.Event()
        expected_general = {"status": "answer", "reply": "general", "claims": []}
        expected_think = {"status": "answer", "reply": "think", "claims": []}
        engine = SimpleNamespace(
            _ask_fact=lambda _question: expected_general,
        )

        def slow_ask_live(_engine, _question, **_kwargs):
            think_started.set()
            if not release_think.wait(3):
                raise TimeoutError("fake think request was not released")
            return expected_think

        think_result = []
        general_result = []

        def run_think():
            think_result.append(DemoEngine.ask(engine, "slow", mode="think"))

        def run_general():
            general_result.append(DemoEngine.ask(engine, "quick", mode="general"))
            general_completed.set()

        with patch.dict(os.environ, {"DEXRAG_REASON": "0", "DEXRAG_REASON_THINK": "0"}, clear=False), \
                patch.object(reason, "ask_live", side_effect=slow_ask_live):
            think_thread = threading.Thread(target=run_think)
            think_thread.start()
            self.assertTrue(think_started.wait(2), "think request did not start")
            general_thread = threading.Thread(target=run_general)
            general_thread.start()
            try:
                self.assertTrue(general_completed.wait(1), "general request waited on the think request")
            finally:
                release_think.set()
                think_thread.join(timeout=3)
                general_thread.join(timeout=3)

        self.assertFalse(think_thread.is_alive())
        self.assertFalse(general_thread.is_alive())
        self.assertEqual(think_result, [expected_think])
        self.assertEqual(general_result, [expected_general])


if __name__ == "__main__":
    unittest.main()
