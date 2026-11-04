"""Reason-1 local safety checks; no GPU or network."""
import json
import os
import threading
import unittest
from unittest.mock import patch

import cases
import mvp4
import reason
from demo.server import DemoEngine


class FakeLLM:
    def __init__(self, *answers):
        self.answers = iter(answers)

    def __call__(self, messages, schema):
        return json.dumps(next(self.answers))


class Reason1Test(unittest.TestCase):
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
