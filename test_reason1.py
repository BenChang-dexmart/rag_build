"""Reason-1 local safety checks; no GPU or network."""
import json
import os
import tempfile
import threading
import unittest
import sys
from pathlib import Path
from unittest.mock import patch

import cases
import mvp4
import reason
from eval.reason1 import score as reason_score
from eval.reason1 import compare as reason_compare
from demo.server import DemoEngine


class FakeLLM:
    def __init__(self, *answers):
        self.answers = iter(answers)

    def __call__(self, messages, schema):
        answer = next(self.answers)
        return answer if isinstance(answer, str) else json.dumps(answer)


class Reason1Test(unittest.TestCase):
    def test_no_data_router_falls_back_to_fact(self):
        self.assertEqual(reason.route("OMS2 為什麼報警", FakeLLM({"route": "no_data"})), ("fact", False))
        self.assertTrue(reason_score.route_ok("no_data", "fact"))

    def test_selection_needs_a_bound_or_named_value(self):
        self.assertEqual(reason.route("哪款電壓適合?", FakeLLM({"route": "selection"}))[0], "fact")
        self.assertEqual(reason.route("哪款有 EtherCAT 介面?", FakeLLM())[0], "selection")
        self.assertEqual(reason.route("哪款有回授功能?", FakeLLM({"route": "selection"}))[0], "fact")

    def test_fact_fallback_and_clarify_reuse_retrieval(self):
        class Engine:
            lock = threading.Lock()
            model_name = "fake"
            llm_model = "fake"
            llm_url = "http://localhost"
            titles = {}

            def __init__(self, status):
                self.status = status
                self.retrievals = 0

            def retrieve_chunks(self, question):
                self.retrievals += 1
                return ["bvp"], [], []

            def _ask_fact(self, question, retrieved=None):
                self.assert_retrieved = retrieved
                return {"status": self.status, "reply": self.status, "claims": [], "model": "fake"}

        with patch.object(reason, "route", return_value=("reasoning", False)), patch.object(reason, "reasoning", return_value={"status": "abstain", "reply": reason.HANDOFF, "claims": []}):
            engine = Engine("answer")
            ans = reason.ask_live(engine, "BVP 有什麼保護?")
            self.assertEqual((ans["status"], ans["reply"], engine.retrievals), ("answer", "answer", 1))
            self.assertEqual(engine.assert_retrieved[0], ["bvp"])
            engine = Engine("clarify")
            ans = reason.ask_live(engine, "額定電流多少?")
            self.assertEqual((ans["status"], ans["reply"], engine.retrievals), ("clarify", "clarify", 1))
        with patch.object(reason, "route", return_value=("selection", False)), patch.object(reason, "selection", return_value={"status": "abstain", "reply": reason.HANDOFF, "claims": []}):
            engine = Engine("answer")
            self.assertEqual(reason.ask_live(engine, "哪款符合 40 度?")["status"], "answer")
            self.assertEqual(engine.retrievals, 1)

    def test_thinking_sizing_calculates_after_empty_llm(self):
        q = "OMS1C-N010RE 要托住 12 公斤夾具，重心離關節 0.40 公尺；靜態負載轉矩是多少？"
        with patch.object(reason, "evidence", return_value=[]):
            ans = reason.reasoning(q, FakeLLM({"facts": [], "advice": [], "calc": None}), [], ["oms1"], thinking=True)
        self.assertEqual(ans["status"], "answer")
        self.assertAlmostEqual(ans["calc"]["Nm"], 47.0719)

        class Engine:
            lock = threading.Lock()
            model_name = "fake"
            llm_model = "fake"
            llm_url = "http://localhost"
            titles = {}

            def retrieve_chunks(self, question):
                return ["oms1"], [], []

            def _ask_fact(self, question, retrieved=None):
                return {"status": "abstain", "reply": "none", "claims": []}

        calls = []
        def fake_endpoint(messages, schema, url, model, template=None, thinking=False):
            calls.append(thinking)
            return '{"facts": [], "advice": [], "calc": null}'

        with patch.dict(os.environ, {"DEXRAG_REASON_THINK": "1"}), patch.object(reason, "route", return_value=("reasoning", False)), patch.object(reason, "evidence", return_value=[]), patch.object(reason, "endpoint_llm", side_effect=fake_endpoint):
            live = reason.ask_live(Engine(), q)
        self.assertEqual(live["status"], "answer")
        self.assertEqual(calls, [False])

    def test_reasoning_keeps_checked_fact_claims(self):
        class Engine:
            lock = threading.Lock()
            model_name = "fake"
            llm_model = "fake"
            llm_url = "http://localhost"
            titles = {"doc": "Manual"}

            def retrieve_chunks(self, question):
                return ["bvp"], [], []

            def _ask_fact(self, question, retrieved=None):
                return {"status": "answer", "reply": "fact", "claims": [
                    {"text": "Checked fact", "quote": "source", "doc_id": "doc", "pages": [2, 2]}]}

        special = {"status": "answer", "reply": "手冊依據\nSpecial（Manual p3）\n工程建議（依據已核對）\n請確認。",
                   "claims": [{"text": "Special", "quote": "source", "cite": ["doc", 3, 3]}]}
        with patch.object(reason, "route", return_value=("reasoning", False)), patch.object(reason, "reasoning", return_value=special), patch.object(mvp4, "where", return_value="Manual p2"):
            ans = reason.ask_live(Engine(), "BVP 接線怎麼查?")
        self.assertEqual([c["text"] for c in ans["claims"]], ["Checked fact", "Special"])
        self.assertIn("Checked fact（Manual p2）", ans["reply"])

    def test_compare_citation_shape(self):
        self.assertEqual(reason_compare.citation({"cite": ["doc", 2, 2]}),
                         reason_compare.citation({"doc_id": "doc", "pages": [2, 2]}))

    def test_thinking_reply_and_request_scope(self):
        raw = '<think>analysis {not JSON}</think> {"verdict":"yes"}'
        self.assertEqual(reason.parse(raw), {"verdict": "yes"})

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *_):
                pass

            def read(self):
                return json.dumps({"choices": [{"message": {"content": raw}}]}).encode()

        sent = []

        def fake_open(req, timeout):
            sent.append(json.loads(req.data))
            return Response()

        with patch.object(reason, "urlopen", side_effect=fake_open):
            reason.endpoint_llm([], reason.VERDICT_SCHEMA, "http://localhost", "fake", thinking=True)
            reason.endpoint_llm([], reason.TYPE_SCHEMA, "http://localhost", "fake")
        self.assertEqual(sent[0]["chat_template_kwargs"], {"enable_thinking": True})
        self.assertEqual(sent[0]["max_tokens"], 8192)
        self.assertEqual(sent[1]["chat_template_kwargs"], {"enable_thinking": False})
        self.assertEqual(sent[1]["max_tokens"], 2000)

    def test_thinking_generation_and_premise_fake_llm(self):
        passages = [{"doc_id": "bvp-ss-en", "title": "manual", "pages": [1, 1], "text": "檢查接線及電源。"}]
        obj = {"facts": [{"text": "檢查接線及電源。", "passage": 1, "quote": "檢查接線及電源。"}],
               "advice": [{"text": "檢查接線及電源。", "premises": [1], "product": "bvp", "conditions": "", "kind": "check_item"}], "calc": None}
        llm = FakeLLM("<think>plan</think>" + json.dumps(obj), '<think>verify</think>{"verdict":"yes"}')
        with patch.object(reason, "evidence", return_value=passages), patch.object(mvp4, "check", return_value=("bvp-ss-en", 1, 1)), patch.object(mvp4, "where", return_value="manual p1"):
            ans = reason.reasoning("BVP 電源異常", llm, passages, ["bvp"], thinking=True)
        self.assertEqual(ans["status"], "answer")
        self.assertEqual(ans["advice_decisions"][0]["status"], "kept")

    def test_score_tiny_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            gold = Path(tmp) / "gold.jsonl"
            out = Path(tmp) / "out.jsonl"
            gold.write_text("\n".join(json.dumps(q) for q in [
                {"id": "a", "question": "why", "type": "reasoning", "gold": [{"doc_id": "d", "page": 3, "quote": "q"}], "expected": "e"},
                {"id": "b", "question": "price", "type": "business", "gold": [], "expected": "ask sales"},
            ]) + "\n", "utf-8")
            out.write_text("\n".join(json.dumps(r) for r in [
                {"id": "a", "route": "reasoning", "status": "answer", "reply": "r", "claims": [{"doc_id": "d", "pages": [3, 3]}],
                 "advice": [{"status": "rewritten", "reason": "safety wording"}, {"status": "dropped", "reason": "failed premise"}]},
                {"id": "b", "route": "business", "status": "answer", "reply": "sales", "claims": [], "advice": []},
            ]) + "\n", "utf-8")
            result, judge = reason_score.score(out, gold)
            self.assertEqual(result["by_type"]["reasoning"]["gold_page_hit"], 1)
            self.assertEqual(result["by_type"]["reasoning"]["advice_rewritten"], 1)
            self.assertEqual(result["by_type"]["reasoning"]["advice_dropped"], 1)
            self.assertEqual(len(judge), 2)
            with patch.object(sys, "argv", ["score.py", str(out), "--gold", str(gold)]):
                reason_score.main()
            self.assertTrue(Path(str(out) + ".summary.json").exists())
            self.assertEqual(len(reason_score.rows(Path(str(out) + ".judge.jsonl"))), 2)

    def test_router_and_selection(self):
        self.assertEqual(reason.route("PJI 106價位多少", FakeLLM())[0], "business")
        q = "哪款驅動器符合-40~70度的工作環境?"
        self.assertEqual(reason.route(q, FakeLLM())[0], "selection")
        self.assertEqual(reason.selection_params("PJI 106 哪款符合-40~70度", FakeLLM()),
                         {"field": "operating_temp", "lo": -40, "hi": 70})
        ans = reason.selection(q, FakeLLM(), [])
        self.assertIn("沒有符合", ans["reply"])
        self.assertTrue(ans["coverage"]["complete"])
        self.assertEqual(reason.route("OMS2額定電流是多少", FakeLLM({"route": "fact"}))[0], "fact")
        self.assertEqual(reason.route("OMS2額定電流與報價", FakeLLM()), ("fact", True))
        self.assertEqual(reason.route("不確定", FakeLLM({"route": "bad"}))[0], "fact")

    def test_case_leakage(self):
        self.assertEqual({r["from_id"] for r in cases.load()}, cases.SEED_IDS)
        self.assertTrue(all(r["from_id"] not in {"r1-010", "r1-012", "r1-014", "r1-017", "r1-022"} for r in cases.load()))
        self.assertFalse(cases.leakage(cases.load(), [{"id": "unrelated", "question": "你好"}]))

    def test_unsupported_number_and_failed_premise(self):
        passages = [{"doc_id": "bvp-ss-en", "title": "manual", "pages": [1, 1], "text": "檢查接線及電源。"}]
        obj = {"facts": [{"text": "可檢查接線。", "passage": 1, "quote": "檢查接線及電源。"}],
               "advice": [{"text": "電流提高至99A", "premises": [1], "product": "bvp", "conditions": "", "kind": "action"},
                          {"text": "立即更換馬達", "premises": [1], "product": "bvp", "conditions": "", "kind": "action"}], "calc": None}
        llm = FakeLLM(obj, {"verdict": "no"})
        with patch.object(reason, "evidence", return_value=passages), patch.object(mvp4, "check", return_value=("bvp-ss-en", 1, 1)), patch.object(mvp4, "where", return_value="manual p1"):
            ans = reason.reasoning("BVP 的接線有問題嗎", llm, passages, ["bvp"])
        self.assertEqual(ans["advice"], [])
        self.assertEqual({x["reason"] for x in ans["dropped"]}, {"unsupported number", "premise verdict no"})

    def test_failed_check_can_rewrite_only_supported_item(self):
        passages = [{"doc_id": "bvp-ss-en", "title": "manual", "pages": [1, 1], "text": "檢查接線及電源。"}]
        obj = {"facts": [{"text": "檢查接線及電源。", "passage": 1, "quote": "檢查接線及電源。"}],
               "advice": [{"text": "檢查接線及電源", "premises": [1], "product": "bvp", "conditions": "", "kind": "check_item"}], "calc": None}
        with patch.object(reason, "evidence", return_value=passages), patch.object(mvp4, "check", return_value=("bvp-ss-en", 1, 1)), patch.object(mvp4, "where", return_value="manual p1"):
            ans = reason.reasoning("BVP 電源異常", FakeLLM(obj, {"verdict": "no"}), passages, ["bvp"])
        self.assertEqual(len(ans["advice"]), 1)
        self.assertTrue(ans["advice"][0]["text"].startswith("可檢查："))

    def test_load_torque(self):
        self.assertAlmostEqual(reason.load_torque(90, .2), 176.5197)
        with self.assertRaises(ValueError):
            reason.load_torque(-1, .2)

    def test_reason_unset_is_exact_fact_path(self):
        engine = DemoEngine.__new__(DemoEngine)
        engine.lock = threading.Lock()
        engine.retrieve_chunks = lambda question: ([], [], [])
        engine.titles = {}
        engine.model_name = "fake"
        engine.llm_model = "fake"
        engine.replay = None
        q = "額定電流多少?"
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DEXRAG_REASON", None)
            with patch("demo.server.time.perf_counter", return_value=0):
                expected = engine._ask_fact(q)
                got = engine.ask(q)
        self.assertEqual(got, expected)


if __name__ == "__main__":
    unittest.main()
