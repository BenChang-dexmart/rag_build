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
import spec_v3
from eval.reason1 import score as reason_score
from eval.reason1 import compare as reason_compare
from demo.server import DemoEngine


class FakeLLM:
    def __init__(self, *answers):
        self.answers = iter(answers)

    def __call__(self, messages, schema):
        answer = next(self.answers)
        if schema is reason.REWRITE_SCHEMA and isinstance(answer, dict) and answer.get("verdict") == "yes" and "support" not in answer:
            answer = {**answer, "support": [{"part": "supported conclusion", "premises": [1], "supported": True}], "rewrite": ""}
        return answer if isinstance(answer, str) else json.dumps(answer)


class Reason1Test(unittest.TestCase):
    def test_reasoning_evidence_logging_does_not_change_model_passages(self):
        manual = {"chunk_id": "retrieved", "doc_id": "d1", "pages": [2, 2], "text": "retrieved text"}
        graph = {"chunk_id": "graph", "doc_id": "d2", "pages": [7, 7], "text": "graph text"}

        class Engine:
            lock = threading.Lock()
            model_name = llm_model = "fake"
            llm_url = "http://localhost"
            titles = {}
            def retrieve_chunks(self, question):
                return ["bvp"], [], [manual]
            def _ask_fact(self, question, retrieved=None):
                return {"status": "abstain", "reply": "none", "claims": []}

        seen = []
        def fake_reasoning(question, llm, passages, products, **kwargs):
            seen.append(list(passages))
            return {"status": "answer", "reply": "answer", "claims": [], "advice": [{"ok": True}]}

        with patch.object(reason, "route", return_value=("reasoning", False)), \
             patch.object(reason, "retrieve_reasoning", side_effect=lambda engine, question, llm, products, rows: rows), \
             patch.object(reason, "reasoning", side_effect=fake_reasoning), \
             patch("graph1.passages", return_value=[graph]), \
             patch.dict(os.environ, {"DEXRAG_GRAPH": "1"}):
            without = reason.ask_live(Engine(), "BVP 為什麼？")
        with patch.object(reason, "route", return_value=("reasoning", False)), \
             patch.object(reason, "retrieve_reasoning", side_effect=lambda engine, question, llm, products, rows: rows), \
             patch.object(reason, "reasoning", side_effect=fake_reasoning), \
             patch("graph1.passages", return_value=[graph]), \
             patch.object(reason, "_evidence_pages", return_value=[]), \
             patch.dict(os.environ, {"DEXRAG_GRAPH": "1"}):
            with_graph = reason.ask_live(Engine(), "BVP 為什麼？")

        self.assertEqual(seen, [[manual, graph], [manual, graph]])
        self.assertEqual(without["evidence"], {"retrieved": [["d1", 2]], "graph": [["d2", 7]]})
        self.assertEqual(with_graph["evidence"], {"retrieved": [], "graph": []})

    def test_general_principle_checked_and_used_as_premise(self):
        passage = {"doc_id": "bvp-ss-en", "title": "manual", "pages": [2, 2], "text": "欠壓警報表示輸入電壓不足。"}
        obj = {"facts": [{"text": "欠壓警報表示輸入電壓不足。", "passage": 1, "quote": passage["text"]}],
               "principles": ["導線電阻與長度成正比，電流越大壓降越大（V=I·R）。"],
               "advice": [{"text": "可能是線路壓降，可先量測輸入端電壓。", "premises": [1, "principle:1"],
                           "product": "bvp", "conditions": "欠壓警報", "kind": "possible_cause"}], "calc": None}
        with patch.object(reason, "evidence", return_value=[passage]), patch.object(mvp4, "check", return_value=("bvp-ss-en", 2, 2)), patch.object(mvp4, "where", return_value="manual p2"):
            got = reason.reasoning("BVP 欠壓警報為什麼發生？", FakeLLM(obj, {"verdict": "yes"}),
                                   [passage], ["bvp"], check_llm=FakeLLM({"valid": True}, {"verdict": "yes"}))
        self.assertEqual(got["status"], "answer")
        self.assertIn("原理 1：", got["reply"])
        self.assertIn("原理 1", got["advice"][0]["premise_labels"])
        with patch.object(reason, "evidence", return_value=[passage]), patch.object(mvp4, "check", return_value=("bvp-ss-en", 2, 2)):
            bad = reason.reasoning("BVP 欠壓警報為什麼發生？", FakeLLM(obj, {"verdict": "yes"}),
                                   [passage], ["bvp"], check_llm=FakeLLM({"valid": False}))
        self.assertEqual(bad["advice"], [])
        self.assertIn("invalid general principle", [d["reason"] for d in bad["dropped"]])
        self.assertFalse(reason.principle_check(FakeLLM({"valid": True}), "BVP 的額定電流是 9A"))

    def test_high_risk_advice_becomes_measurement_and_engineer_review(self):
        passage = {"doc_id": "bvp-ss-en", "title": "manual", "pages": [2, 2], "text": "OC protection occurs on overcurrent."}
        obj = {"facts": [{"text": "OC protection occurs on overcurrent.", "passage": 1, "quote": passage["text"]}],
               "advice": [{"text": "Raise the OC protection threshold", "premises": [1], "product": "bvp",
                           "conditions": "OC alarm", "kind": "action"}], "calc": None}
        with patch.object(reason, "evidence", return_value=[passage]), patch.object(mvp4, "check", return_value=("bvp-ss-en", 2, 2)), patch.object(mvp4, "where", return_value="manual p2"):
            got = reason.reasoning("Why is BVP showing OC?", FakeLLM(obj, {"verdict": "yes"}, {"verdict": "yes"}),
                                   [passage], ["bvp"])
        self.assertNotIn("Raise", got["reply"])
        self.assertIn("measure current", got["reply"])
        self.assertIn("engineer must assess", got["reply"])
        self.assertEqual(got["advice_decisions"][0]["status"], "rewritten")
        self.assertTrue(reason.HIGH_RISK.search("更改供電接線"))
        self.assertTrue(reason.HIGH_RISK.search("提高轉矩限制"))
        with patch.object(reason, "evidence", return_value=[passage]), patch.object(mvp4, "check", return_value=("bvp-ss-en", 2, 2)), patch.object(mvp4, "where", return_value="manual p2"):
            obj["advice"][0]["text"] = "Try a more aggressive setup"
            semantic = reason.reasoning("Why is BVP showing OC?", FakeLLM(obj, {"verdict": "yes"},
                {"verdict": "yes", "high_risk": True}), [passage], ["bvp"])
        self.assertIn("engineer must assess", semantic["reply"])

    def test_subquery_union_rerank_and_cap(self):
        def p(n):
            return {"chunk_id": str(n), "doc_id": "d", "pages": [n, n], "text": f"text {n}", "title": "manual"}
        class Engine:
            ix = type("Ix", (), {"score": lambda self, q, rows: [int(r["chunk_id"]) for r in rows]})()
            def __init__(self):
                self.queries = []
            def retrieve_chunks(self, q):
                self.queries.append(q)
                return ["bvp"], [], [p(1), p(2)] if "current" in q else [p(n) for n in range(3, 13)]
        engine = Engine()
        got = reason.retrieve_reasoning(engine, "BVP UV", FakeLLM({"queries": ["current", "voltage"]}), ["bvp"], [p(0)])
        self.assertEqual(len(engine.queries), 2)
        self.assertEqual(len(got), 10)
        self.assertEqual(got[0]["chunk_id"], "12")
        self.assertEqual(len({r["chunk_id"] for r in got}), 10)

    def test_product_ids_are_casefolded_for_subquery_routing(self):
        passage = {"chunk_id": "p", "doc_id": "dev-doc", "pages": [1, 1], "text": "manual"}
        class Engine:
            def retrieve_chunks(self, query):
                return ["DEV"], [], [passage]
        got = reason.retrieve_reasoning(Engine(), "DEV question", FakeLLM({"queries": ["one", "two"]}),
                                        ["dev"], [])
        self.assertEqual(got, [passage])

    def test_gold_evidence_replaces_retrieval(self):
        with patch.object(mvp4, "pages_of", return_value={4: "gold page text"}), patch.object(mvp4, "titles", return_value={"bvp-ss-en": "Manual"}):
            gold = reason.gold_passages({"gold": [{"doc_id": "bvp-ss-en", "page": 4, "quote": "gold"}]})
        self.assertEqual(gold[0]["text"], "gold page text")
        class Engine:
            lock = threading.Lock()
            model_name = llm_model = "fake"
            llm_url = "http://localhost"
            titles = {}
            def retrieve_chunks(self, q):
                raise AssertionError("retrieval called in gold mode")
            def _ask_fact(self, q, retrieved=None):
                return {"status": "abstain", "reply": "none", "claims": []}
        with patch.object(reason, "route", return_value=("reasoning", False)), patch.object(reason, "reasoning", return_value={"status": "answer", "reply": "gold", "claims": [{"text": "x", "quote": "x", "cite": ["bvp-ss-en", 4, 4]}]}):
            got = reason.ask_live(Engine(), "BVP UV", gold)
        self.assertEqual(got["reply"], "gold")
        with patch.object(reason, "route", return_value=("fact", False)):
            with patch.object(Engine, "_ask_fact", return_value={"status": "answer", "reply": "gold fact", "claims": []}) as fact:
                self.assertEqual(reason.ask_live(Engine(), "BVP UV", gold)["reply"], "gold fact")
                self.assertEqual(fact.call_args.kwargs["retrieved"][2], gold)
        with patch.object(reason, "route", return_value=("reasoning", False)), patch.object(Engine, "_ask_fact", return_value={"status": "clarify", "reply": "name product", "claims": []}):
            general = reason.ask_live(Engine(), "why UV?", gold)
            self.assertEqual(general["status"], "abstain")
            self.assertTrue(general["reply"].endswith("What is the equipment model or current alarm code?"))
        with patch.object(reason, "evidence", side_effect=AssertionError("extra evidence")):
            self.assertEqual(reason.reasoning("BVP UV", FakeLLM({"facts": [], "advice": [], "calc": None}),
                                             gold, ["bvp"], use_only_manual=True)["status"], "abstain")
        with self.assertRaises(SystemExit):
            reason.run(Path("eval/reason1/sheet_dev.jsonl"), Path("/tmp/unused.jsonl"), "fake", True)

    def test_rd027_reaches_rated_current_threshold(self):
        q = "我們的轉盤要連續 12 A；只在 OMS1C-N010RE 與 OMS2C-N015RE 間選，哪個電流規格達到？"
        self.assertEqual(reason.selection_params(q, FakeLLM())["mode"], "at_least")
        got = reason.selection(q, FakeLLM({"verdict": "yes"}), ["oms1", "oms2"])
        self.assertIn("OMS2C-N015RE", got["reply"])
        self.assertNotIn("沒有符合條件", got["reply"])

    def test_irrelevant_case_filtered_before_generation(self):
        manual = [{"doc_id": "dev-com-zh", "title": "manual", "pages": [2, 2],
                   "text": "閃 4 下為過電壓。"}]
        case = {"id": "case-005", "product": None, "symptom": "跳 OC 過電流保護", "conditions": "加速時",
                "text": "提高過電流保護閾值"}
        with patch.object(cases, "search", return_value=[case]), patch.object(reason.spec_v3, "load", return_value=[]):
            got = reason.evidence("DEV 減速時閃 4 下", manual, ["dev"], FakeLLM({"verdict": "no"}))
            matching = reason.evidence("DEV 減速時閃 4 下", manual, ["dev"], FakeLLM({"verdict": "yes"}))
        self.assertEqual(got, manual)
        self.assertEqual(matching[-1]["case"]["id"], "case-005")
        self.assertFalse(reason.case_relevant("DEV 閃 4 下", {**case, "product": "bvp"}, ["dev"], FakeLLM()))

    def test_consistency_vote_and_facts_only_fallback(self):
        passage = {"doc_id": "bvp-ss-en", "title": "manual", "pages": [1, 1], "text": "Check the input supply."}
        fact = {"text": "Check the input supply.", "passage": 1, "quote": "Check the input supply."}
        advice = {"text": "Check the input supply.", "premises": [1], "product": "bvp", "conditions": "",
                  "kind": "check_item"}
        unsupported = {"text": "Replace the motor.", "premises": [1], "product": "bvp", "conditions": "",
                       "kind": "action"}
        samples = [{"facts": [fact], "advice": [advice, unsupported], "calc": None},
                   {"facts": [], "advice": [advice], "calc": None},
                   {"facts": [], "advice": [], "calc": None}]
        sample_llm = lambda messages, schema, i: json.dumps(samples[i])
        with patch.object(reason, "evidence", return_value=[passage]), patch.object(mvp4, "check", return_value=("bvp-ss-en", 1, 1)), patch.object(mvp4, "where", return_value="manual p1"):
            got = reason.reasoning("Why is BVP stopped?", FakeLLM({"matches": [1]}, {"verdict": "yes"},
                {"verdict": "yes"}), [passage], ["bvp"], sample_llm=sample_llm)
            self.assertEqual(len(got["claims"]), 1)
            self.assertEqual(len(got["advice"]), 1)
            self.assertIn("inconsistent conclusion", [d["reason"] for d in got["dropped"]])
            no_votes = reason.reasoning("Why is BVP stopped?", FakeLLM({"matches": []}, {"verdict": "yes"}),
                                        [passage], ["bvp"], sample_llm=sample_llm)
        self.assertEqual(len(no_votes["advice"]), 0)
        self.assertIn("Suggested check:", no_votes["reply"])
        self.assertEqual(len(no_votes["claims"]), 1)

    def test_premise_support_required_for_every_part(self):
        payload = json.dumps({"premises": [{"fact": "Overcurrent alarm", "quote": "Overcurrent alarm"}],
                              "advice": {"text": "Uphill load is usually the cause"}})
        check = reason.premise_check(FakeLLM({"verdict": "yes", "support": [
            {"part": "uphill usually causes it", "premises": [], "supported": False}], "rewrite": "Check the overload alarm"}),
            payload, 1)
        self.assertEqual(check["verdict"], "partial")

    def test_live_premise_checker_always_thinks(self):
        class Engine:
            lock = threading.Lock()
            model_name = llm_model = "fake"
            llm_url = "http://localhost"
            titles = {}

            def retrieve_chunks(self, question):
                return ["bvp"], [], []

            def _ask_fact(self, question, retrieved=None):
                return {"status": "abstain", "reply": "none", "claims": []}

        calls = []
        def fake_endpoint(messages, schema, url, model, template=None, thinking=False, **kwargs):
            calls.append(thinking)
            return '{"verdict":"yes","support":[{"part":"check","premises":[1],"supported":true}],"rewrite":""}'

        def fake_reasoning(question, llm, manual, products, **kwargs):
            kwargs["check_llm"]([], reason.REWRITE_SCHEMA)
            return {"status": "abstain", "reply": reason.handoff(question), "claims": []}

        with patch.dict(os.environ, {"DEXRAG_REASON_THINK": "0"}), patch.object(reason, "route", return_value=("reasoning", False)), patch.object(reason, "reasoning", side_effect=fake_reasoning), patch.object(reason, "endpoint_llm", side_effect=fake_endpoint):
            reason.ask_live(Engine(), "Why is BVP stopped?")
        self.assertEqual(calls, [False, True])  # subquery split, then premise check

    def test_no_data_router_falls_back_to_fact(self):
        self.assertEqual(reason.route("OMS2 為什麼報警", FakeLLM({"route": "no_data"})), ("fact", False))
        self.assertTrue(reason_score.route_ok("no_data", "fact"))

    def test_business_route_covers_unit_price_and_delivery_wording(self):
        self.assertEqual(reason.route("單價多少？", FakeLLM()), ("business", False))
        self.assertEqual(reason.route("下週交貨可以保證嗎？", FakeLLM()), ("business", False))

    def test_selection_needs_a_bound_or_named_value(self):
        self.assertEqual(reason.route("哪款電壓適合?", FakeLLM({"route": "selection"}))[0], "fact")
        self.assertEqual(reason.route("哪款有 EtherCAT 介面?", FakeLLM())[0], "selection")
        self.assertEqual(reason.route("哪款有回授功能?", FakeLLM({"route": "selection"}))[0], "fact")

    def test_candidate_wide_selection_answers_from_full_table(self):
        q = "Which models meet at least 100 A current?"
        self.assertEqual(reason.route(q, FakeLLM())[0], "selection")
        rows = [
            {"kind": "universe", "product": "a", "model": "A1"},
            {"kind": "spec", "product": "a", "model": "A1", "field": "rated_current",
             "min": 30, "max": 30, "value": "30 A", "doc_id": "manual-a", "page": 2,
             "quote": "Rated current 30 A"},
            {"kind": "universe", "product": "b", "model": "B1"},
            {"kind": "spec", "product": "b", "model": "B1", "field": "rated_current",
             "min": 80, "max": 80, "value": "80 A", "doc_id": "manual-b", "page": 3,
             "quote": "Rated current 80 A"},
        ]
        with patch.object(mvp4, "where", return_value="manual p3"):
            got = reason.selection(q, FakeLLM({"verdict": "yes"}), [], rows)
        self.assertEqual(got["status"], "answer")
        self.assertIn("The spec table did not match any listed model", got["reply"])  # Select-2 s2 wording
        self.assertEqual(got["claims"][0]["cite"], ["manual-b", 3, 3])
        self.assertTrue(got["coverage"]["complete"])

    def test_selection_with_missing_candidate_field_reports_incomplete(self):
        self.assertEqual(reason.route("Do all models meet at least 5 A current?", FakeLLM())[0], "selection")
        self.assertEqual(reason.route("Does any listed model meet at least 5 A current?", FakeLLM())[0], "selection")
        rows = [
            {"kind": "universe", "product": "a", "model": "A1"},
            {"kind": "spec", "product": "a", "model": "A1", "field": "rated_current",
             "min": 10, "max": 10, "value": "10 A", "doc_id": "manual-a", "page": 2,
             "quote": "Rated current 10 A"},
            {"kind": "universe", "product": "b", "model": "B1"},
        ]
        with patch.object(mvp4, "where", return_value="manual p2"):
            got = reason.selection("Do all models meet at least 5 A current?", FakeLLM({"verdict": "yes"}), [], rows)
        self.assertEqual(got["status"], "answer")
        self.assertIn("B1", got["reply"])
        self.assertIn("without this field", got["reply"].lower())

    def test_named_product_clarify_is_converted_to_no_data(self):
        class Engine:
            lock = threading.Lock()
            model_name = llm_model = "fake"
            llm_url = "http://localhost"
            titles = {}
            def retrieve_chunks(self, question):
                return ["oms2"], [], []
            def _ask_fact(self, question, retrieved=None):
                return {"status": "clarify", "reply": "Which model?", "claims": []}

        universe = [{"kind": "universe", "product": "oms2", "model": "OMS2C-N030RE"}]
        with patch.object(reason.spec_v3, "load", return_value=universe), \
             patch.object(reason, "route", return_value=("fact", False)):
            got = reason.ask_live(Engine(), "OMS2C-N030RE durability report?")
        self.assertEqual(got["status"], "abstain")
        self.assertNotIn("Which model", got["reply"])

    def test_named_alias_is_detected_by_configured_product_router(self):
        class Engine:
            rule = type("Rule", (), {"route": lambda self, question: ["m1"]})()
        with patch.object(reason.spec_v3, "load", return_value=[{"kind": "universe", "product": "m1", "model": "M1C"}]):
            self.assertEqual(reason.named_products("the compact motor series", Engine()), ["m1"])
        class ProtocolEngine:
            rule = type("Rule", (), {"route": lambda self, question: ["canopen"]})()
        with patch.object(reason.spec_v3, "load", return_value=[{"kind": "universe", "product": "m1", "model": "M1C"}]):
            self.assertEqual(reason.named_products("CANopen 驅動器的額定電流是多少？", ProtocolEngine()), [])

    def test_review_fixes_business_value_and_closest_gap(self):
        self.assertIsNone(reason.BUSINESS.search("How much torque can the M1 motor deliver at 3000 rpm?"))
        self.assertIsNotNone(reason.BUSINESS.search("What is the delivery time for OMS2?"))
        self.assertIsNone(reason.selection_params("Which object sets how much current the drive outputs in CiA402 mode?", lambda *_: "{}"))

    def test_mixed_question_keeps_manual_answer_and_business_handoff(self):
        rows = [{"kind": "universe", "product": "oms2", "model": "OMS2C-N030RE"},
                {"kind": "spec", "product": "oms2", "model": "OMS2C-N030RE", "field": "rated_current",
                 "min": 30, "max": 30, "value": "30 A (with extra cooling)", "quote": "30A (with extra cooling)",
                 "doc_id": "oms2-ss", "page": 2}]
        class Engine:
            lock = threading.Lock()
            model_name = llm_model = "fake"
            llm_url = "http://localhost"
            titles = {}
            def _ask_fact(self, question, retrieved=None):
                return {"status": "abstain", "reply": "No manual answer.", "claims": []}

        with patch.object(reason, "route", return_value=("fact", True)), \
             patch.object(reason, "resolve_products", return_value=["oms2"]), \
             patch.object(reason.spec_v3, "load", return_value=rows), \
             patch.object(reason, "endpoint_llm", return_value='{"verdict":"yes"}'), \
             patch.object(mvp4, "where", return_value="manual p2"):
            got = reason.ask_live(Engine(), "OMS2C-N030RE 連續電流是多少？樣品能免費寄嗎？")
        self.assertEqual(got["status"], "answer")
        self.assertEqual(got["claims"][0]["cite"][0], "oms2-ss")
        self.assertIn("30 A", got["reply"])
        self.assertIn("樣品", got["reply"])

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

        decisions = [{"status": "dropped", "reason": "failed premise", "check": {"raw": None, "verdict": "not_run"}}]
        with patch.object(reason, "route", return_value=("reasoning", False)), patch.object(reason, "reasoning", return_value={"status": "abstain", "reply": reason.handoff("BVP 有什麼保護?"), "claims": [], "advice_decisions": decisions}):
            engine = Engine("answer")
            ans = reason.ask_live(engine, "BVP 有什麼保護?")
            self.assertEqual((ans["status"], ans["reply"], engine.retrievals), ("answer", "answer", 1))
            self.assertEqual(ans["advice_decisions"], decisions)
            self.assertEqual(engine.assert_retrieved[0], ["bvp"])
            engine = Engine("clarify")
            ans = reason.ask_live(engine, "額定電流多少?")
            self.assertEqual(ans["status"], "abstain")
            self.assertTrue(ans["reply"].endswith("請問設備型號或目前的警報代碼是什麼？"))
            self.assertEqual(engine.retrievals, 1)
        with patch.object(reason, "route", return_value=("selection", False)), patch.object(reason, "selection", return_value={"status": "abstain", "reply": reason.handoff("哪款符合 40 度?"), "claims": []}):
            engine = Engine("answer")
            self.assertEqual(reason.ask_live(engine, "哪款符合 40 度?")["status"], "answer")
            self.assertEqual(engine.retrievals, 1)

    def test_thinking_sizing_calculates_after_empty_llm(self):
        q = "OMS1C-N010RE 要托住 12 公斤夾具，重心離關節的距離 0.40 公尺；靜態負載轉矩是多少？"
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
        def fake_endpoint(messages, schema, url, model, template=None, thinking=False, **kwargs):
            calls.append(thinking)
            return '{"facts": [], "advice": [], "calc": null}'

        with patch.dict(os.environ, {"DEXRAG_REASON_THINK": "1"}), patch.object(reason, "route", return_value=("reasoning", False)), patch.object(reason, "evidence", return_value=[]), patch.object(reason, "endpoint_llm", side_effect=fake_endpoint):
            live = reason.ask_live(Engine(), q)
        self.assertEqual(live["status"], "answer")
        self.assertEqual(calls, [False, False, False])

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
        self.assertEqual([c["text"] for c in ans["claims"]], ["Special"])
        self.assertNotIn("Checked fact", ans["reply"])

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
        llm = FakeLLM("<think>plan</think>" + json.dumps(obj), '<think>verify</think>{"verdict":"yes"}',
                      {"verdict":"yes", "support":[{"part":"check wiring", "premises":[1], "supported":True}], "rewrite":""})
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

    def test_run_persists_advice_check_in_output_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            qfile, out = Path(tmp) / "questions.jsonl", Path(tmp) / "out.jsonl"
            qfile.write_text(json.dumps({"id": "q", "question": "Why?"}) + "\n", "utf-8")
            answer = {"status": "answer", "route": "reasoning", "reply": "checked", "claims": [],
                      "advice": [], "advice_decisions": [{"status": "kept", "reason": "premise verified",
                                                     "check": {"raw": {"verdict": "yes", "rationale": "relevant"},
                                                               "premises_available": [1], "premises_missing": []}}]}
            with patch("demo.server.DemoEngine"), patch.object(reason, "ask_live", return_value=answer):
                reason.run(qfile, out, "fake")
            row = json.loads(out.read_text("utf-8"))
            self.assertEqual(row["advice"][0]["check"]["raw"]["verdict"], "yes")

    def test_router_and_selection(self):
        self.assertEqual(reason.route("PJI 106價位多少", FakeLLM())[0], "business")
        q = "哪款驅動器符合-40~70度的工作環境?"
        self.assertEqual(reason.route(q, FakeLLM())[0], "selection")
        self.assertEqual(reason.selection_params("PJI 106 哪款符合-40~70度", FakeLLM()),
                         {"field": "operating_temp", "lo": -40, "hi": 70, "mode": "contains"})
        ans = reason.selection(q, FakeLLM(), [])
        self.assertIn("規格表沒有比對到符合條件的型號", ans["reply"])
        self.assertIn("請轉給工程部確認", ans["reply"])
        self.assertTrue(ans["coverage"]["complete"])
        self.assertEqual(reason.route("OMS2額定電流是多少", FakeLLM({"route": "fact"}))[0], "fact")
        self.assertEqual(reason.route("OMS2額定電流與報價", FakeLLM()), ("fact", True))
        self.assertEqual(reason.route("不確定", FakeLLM({"route": "bad"}))[0], "fact")

    def test_engineering_test_terms_do_not_route_to_business(self):
        for q in ("驅動器耐振測試標準是什麼？", "振動與衝擊試驗條件為何？", "What vibration and shock tests are specified?", "What is the IP rating and operating temperature?"):
            self.assertNotEqual(reason.route(q, FakeLLM({"route": "business"}))[0], "business", q)
        self.assertEqual(reason.route("請報價並說明耐振測試", FakeLLM())[0], "fact")
        for q in ("價格多少？", "請報價", "交期多久？", "保固多久？", "What is the price?",
                  "Can I get a quote?", "What is the lead time?", "What is the warranty?"):
            self.assertEqual(reason.route(q, FakeLLM())[0], "business", q)

    def test_full_model_code_does_not_expand_shared_suffix(self):
        recs = [
            {"kind": "universe", "product": "ev", "model": "EVDR-N045CQE"},
            {"kind": "universe", "product": "ev", "model": "EVER-N045CQE"},
            {"kind": "universe", "product": "ev", "model": "EVDR-K045CQE"},
            {"kind": "universe", "product": "ev", "model": "EVER-K045CQE"},
            {"kind": "spec", "product": "ev", "model": "EVDR-N045CQE", "field": "supply_voltage", "min": 48, "max": 48,
             "value": "48 V", "quote": "EVDR-N045CQE 48 V", "doc_id": "ev", "page": 1},
            {"kind": "spec", "product": "ev", "model": "EVER-N045CQE", "field": "supply_voltage", "min": 48, "max": 48,
             "value": "48 V", "quote": "EVER-N045CQE 48 V", "doc_id": "ev", "page": 1},
            {"kind": "spec", "product": "ev", "model": "EVDR-K045CQE", "field": "supply_voltage", "min": 24, "max": 24,
             "value": "24 V", "quote": "EVDR-K045CQE 24 V", "doc_id": "ev", "page": 1},
            {"kind": "spec", "product": "ev", "model": "EVER-K045CQE", "field": "supply_voltage", "min": 24, "max": 24,
             "value": "24 V", "quote": "EVER-K045CQE 24 V", "doc_id": "ev", "page": 1},
        ]
        with patch.object(mvp4, "where", return_value="manual p1"):
            exact_only = reason.selection("EVDR-N045CQE 的供電至少 48 V？", FakeLLM({"verdict": "yes"}), ["ev"], recs)
            exact = reason.selection("EVDR-N045CQE 與 EVDR-K045CQE 哪款供電不低於 24 V？", FakeLLM({"verdict": "yes"}, {"verdict": "yes"}), ["ev"], recs)
            ambiguous = reason.selection("N045CQE 的電壓是多少？", FakeLLM({"verdict": "yes"}, {"verdict": "yes"}), ["ev"], recs, loose=True)
        self.assertEqual([c["text"] for c in exact_only["claims"]], ["EVDR-N045CQE：48 V"])
        self.assertCountEqual([c["text"] for c in exact["claims"]], ["EVDR-N045CQE：48 V", "EVDR-K045CQE：24 V"])
        self.assertEqual(ambiguous["status"], "answer")
        self.assertEqual(len(ambiguous["claims"]), 2)

    def test_possible_cause_requires_hedge_and_checks_cannot_assert_conclusions(self):
        self.assertFalse(reason.advice_wording_ok("possible_cause", "The motor is damaged."))
        self.assertTrue(reason.advice_wording_ok("possible_cause", "Possible cause: motor damage may be present; inspect the motor."))
        self.assertFalse(reason.advice_wording_ok("check_item", "The wiring caused the alarm."))
        self.assertTrue(reason.advice_wording_ok("check_item", "Inspect the wiring for damage."))

        passage = {"doc_id": "bvp-ss-en", "title": "manual", "pages": [1, 1], "text": "Overcurrent alarm."}
        def run(kind, text):
            obj = {"facts": [{"text": "Overcurrent alarm.", "passage": 1, "quote": "Overcurrent alarm."}],
                   "advice": [{"text": text, "premises": [1], "product": "bvp", "conditions": "alarm", "kind": kind}],
                   "calc": None}
            with patch.object(reason, "evidence", return_value=[passage]), patch.object(mvp4, "check", return_value=("bvp-ss-en", 1, 1)), patch.object(mvp4, "where", return_value="manual p1"):
                return reason.reasoning("Why is BVP showing overcurrent?", FakeLLM(obj, {"verdict": "yes"}), [passage], ["bvp"])
        unhedged = run("possible_cause", "The motor is damaged.")
        conclusion = run("check_item", "The wiring caused the alarm.")
        self.assertIn("unsafe advice wording", [x["reason"] for x in unhedged["dropped"]])
        self.assertIn("unsafe advice wording", [x["reason"] for x in conclusion["dropped"]])

        # Partial premise-check rewrites must pass the same wording guard as model output.
        for kind, safe_text, unsafe_rewrite in (
                ("possible_cause", "A possible cause is motor damage; inspect the motor.",
                 "The motor is damaged."),
                ("check_item", "Inspect the wiring for damage.", "The wiring caused the alarm.")):
            obj = {"facts": [{"text": "Overcurrent alarm.", "passage": 1, "quote": "Overcurrent alarm."}],
                   "advice": [{"text": safe_text, "premises": [1], "product": "bvp",
                               "conditions": "alarm", "kind": kind}], "calc": None}
            with patch.object(reason, "evidence", return_value=[passage]), patch.object(mvp4, "check", return_value=("bvp-ss-en", 1, 1)), patch.object(mvp4, "where", return_value="manual p1"):
                rewritten = reason.reasoning(
                    "Why is BVP showing overcurrent?", FakeLLM(obj, {"verdict": "yes"}), [passage], ["bvp"],
                    check_llm=FakeLLM({"verdict": "partial", "rewrite": unsafe_rewrite,
                                       "support": [{"part": "check", "premises": [1], "supported": True}]}))
            self.assertEqual(rewritten["advice"], [])

    def test_selection_modes_units_and_missing_fields(self):
        q = "我們 220VAC 的機台至少要 450W，AFSDR-U400RQ 跟 U500RA 哪台符合？"
        self.assertEqual(reason.selection_params(q, FakeLLM()),
                         {"field": "rated_power", "lo": 450, "hi": None, "mode": "at_least"})
        self.assertEqual(reason.selection_params("哪款有500W的額定輸出？", FakeLLM())["field"], "rated_power")
        ans = reason.selection(q, FakeLLM({"verdict": "yes"}), ["afs"])
        self.assertIn("AFSDR-U500RA", ans["reply"])
        self.assertNotIn("AFSDR-U400RQ：", ans["reply"])
        self.assertEqual(len(ans["claims"]), 1)
        self.assertEqual(reason.selection_params("哪些驅動器可用 10V 供電？", FakeLLM())["lo"], 10)
        self.assertEqual(reason.selection_params("哪些型號列有儲存溫度？", FakeLLM())["mode"], "has_field")
        self.assertEqual(reason.selection_params("哪款有 EtherCAT 介面？", FakeLLM())["value"], "EtherCAT")
        self.assertIsNone(reason.selection_params("哪個 18V 低電壓報警閾值適用？", FakeLLM()))
        cold = reason.selection_params("備品放在 -20°C 到 +60°C 倉庫，所有型號能存放嗎？", FakeLLM())
        self.assertEqual((cold["field"], cold["lo"], cold["hi"]), ("storage_temp", -20, 60))

    def test_entailment_drops_partial_fact_and_selection(self):
        passages = [{"doc_id": "bvp-ss-en", "title": "manual", "pages": [1, 1], "text": "Alarm 12 means overspeed."}]
        obj = {"facts": [{"text": "Alarm 12 means overspeed because the load is light.", "passage": 1,
                          "quote": "Alarm 12 means overspeed."}], "advice": [], "calc": None}
        with patch.object(reason, "evidence", return_value=passages), patch.object(mvp4, "check", return_value=("bvp-ss-en", 1, 1)):
            got = reason.reasoning("What does alarm 12 mean?", FakeLLM(obj, {"verdict": "partial"}), passages, ["bvp"])
        self.assertEqual(got["status"], "abstain")
        self.assertEqual(got["dropped"][0]["reason"], "quote does not entail whole claim")
        recs = [{"kind": "universe", "product": "x", "model": "X1"},
                {"kind": "spec", "product": "x", "model": "X1", "field": "interfaces", "value": "EtherCAT",
                 "doc_id": "bvp-ss-en", "page": 1, "quote": "EtherCAT"}]
        with patch.object(mvp4, "where", return_value="manual p1"):
            got = reason.selection("Which model has EtherCAT?", FakeLLM({"verdict": "partial"}), [], recs)
        self.assertEqual(got["status"], "abstain")

    def test_concise_and_question_language(self):
        prompt = reason.reasoning_messages("為何過載？", [])[0]["content"]
        self.assertIn("at most 3", prompt)
        self.assertIn("question's language", prompt)
        passages = [{"doc_id": "bvp-ss-en", "title": "manual", "pages": [1, 1], "text": "低電壓。"}]
        obj = {"facts": [{"text": "低電壓。", "passage": 1, "quote": "低電壓。"}], "advice": [], "calc": None}
        with patch.object(reason, "evidence", return_value=passages), patch.object(mvp4, "check", return_value=("bvp-ss-en", 1, 1)), patch.object(mvp4, "where", return_value="手冊第1頁"):
            got = reason.reasoning("為何低電壓？", FakeLLM(obj, {"verdict": "yes"}), passages, ["bvp"])
        self.assertNotIn("請轉工程師確認", got["reply"])
        obj["facts"][0]["text"] = "Low voltage."
        with patch.object(reason, "evidence", return_value=passages), patch.object(mvp4, "check", return_value=("bvp-ss-en", 1, 1)):
            got = reason.reasoning("為何低電壓？", FakeLLM(obj), passages, ["bvp"])
        self.assertEqual(got["dropped"][0]["reason"], "wrong answer language")

    def test_explicit_model_bypasses_generic_clarify(self):
        self.assertEqual(reason.resolve_products("M1E-N016RE 的 EBRAKE ON", None), ["m1"])
        self.assertEqual(reason.resolve_products("M1E-N016RE的 EBRAKE ON", None), ["m1"])
        class Engine:
            lock = threading.Lock()
            model_name = llm_model = "fake"
            llm_url = "http://localhost"
            titles = {}
            def retrieve_chunks(self, question):
                return [], [], []
            def _ask_fact(self, question, retrieved=None):
                return {"status": "clarify", "reply": "請提供型號", "claims": []}
        special = {"status": "answer", "reply": "手冊依據\n已核對", "claims": [{"text": "已核對", "quote": "已核對", "cite": ["doc", 1, 1]}]}
        with patch.object(reason, "route", return_value=("reasoning", False)), patch.object(reason, "reasoning", return_value=special):
            got = reason.ask_live(Engine(), "M1E-N016RE 的 EBRAKE ON 如何核對？")
        self.assertEqual(got["status"], "answer")
        self.assertNotIn("請提供型號", got["reply"])

    def test_verified_fact_claim_is_first_reasoning_premise(self):
        verified = {"text": "Input is 12 A.", "quote": "Input range includes 12 A.",
                    "doc_id": "doc", "pages": [2, 2]}
        obj = {"facts": [], "advice": [{"text": "Check the 12 A supply.", "premises": [1],
               "product": "bvp", "conditions": "customer's stated input", "kind": "check_item"}], "calc": None}
        check_inputs = []
        def checker(messages, schema):
            check_inputs.append(json.loads(messages[1]["content"]))
            return json.dumps({"verdict": "yes", "rationale": "supported check", "support": [
                {"part": "check supply", "premises": [1], "supported": True}], "rewrite": ""})
        with patch.object(reason, "evidence", return_value=[]), patch.object(mvp4, "where", return_value="Manual p2"):
            got = reason.reasoning("BVP needs 12 A; what should I check?", FakeLLM(obj), [], ["bvp"],
                                   verified_claims=[verified], check_llm=checker)
        self.assertEqual(got["status"], "answer")
        self.assertEqual(got["advice"][0]["premises"], [1])
        self.assertEqual(got["advice_decisions"][0]["check"]["premises_available"], [1])
        self.assertEqual(check_inputs[0]["premises"][0]["quote"], verified["quote"])

    def test_graph2_chain_is_prepended_as_verified_premises(self):
        class Engine:
            lock=threading.Lock()
            model_name=llm_model='fake'
            llm_url='http://localhost'
            titles={}
            def retrieve_chunks(self, question):return ['p1'],[],[]
            def _ask_fact(self, question, retrieved=None):
                return {'status':'answer','reply':'fact path','claims':[
                    {'text':'Fact path claim.','quote':'Fact quote.','doc_id':'fact-doc','pages':[9,9]}]}
        chain=[{'text':'Graph chain fact.','quote':'Graph quote.','doc_id':'graph-doc','page':3}]
        seen={}
        def fake_reasoning(question,llm,manual,products,**kwargs):
            seen['claims']=kwargs['verified_claims']
            return {'status':'answer','reply':'answer','claims':kwargs['verified_claims'],'advice':[]}
        with patch.object(reason,'route',return_value=('reasoning',False)), \
             patch.object(reason,'resolve_products',return_value=['p1']), \
             patch.object(reason,'retrieve_reasoning',side_effect=lambda e,q,l,p,m:m), \
             patch.object(reason,'reasoning',side_effect=fake_reasoning), \
             patch('graph1.chain',return_value=chain), \
             patch('graph1.passages',return_value=[]), \
             patch('retrieve.load_chunks',return_value=[]), \
             patch.dict(os.environ,{'DEXRAG_GRAPH2':'1'},clear=False):
            os.environ.pop('DEXRAG_GRAPH',None)
            got=reason.ask_live(Engine(),'Why does the alarm happen?')
        self.assertEqual([c['text'] for c in seen['claims']],['Graph chain fact.','Fact path claim.'])
        self.assertEqual(got['claims'][0]['cite'], ['graph-doc', 3, 3])
        self.assertEqual(got['claims'][0]['quote'], 'Graph quote.')
        self.assertEqual(got['evidence']['chain'],[['graph-doc',3]])

    def test_no_product_evidence_inference_threshold(self):
        mapping = {"a-doc": "a", "b-doc": "b", "can-doc": "canopen",
                   "cia-doc": "cia402", "omx-doc": "omx"}
        with patch.object(reason.retrieve, "doc_products", return_value=mapping):
            self.assertEqual(reason._products_from_passages([
                {"doc_id": "a-doc"}, {"doc_id": "a-doc"}, {"doc_id": "b-doc"}], 5), ["a"])
            self.assertEqual(reason._products_from_passages([
                {"doc_id": "can-doc"}, {"doc_id": "can-doc"},
                {"doc_id": "cia-doc"}, {"doc_id": "cia-doc"},
                {"doc_id": "omx-doc"}, {"doc_id": "omx-doc"}], 6), [])
            self.assertEqual(reason._all_product_ids(), ["a", "b", "canopen", "cia402", "omx"])
            self.assertEqual(reason._products_from_passages([
                {"doc_id": "a-doc"}, {"doc_id": "b-doc"}], 1), [])
            self.assertFalse(reason._inference_evidence_ok([{"doc_id": "a-doc"}], ["a"]))
            self.assertTrue(reason._inference_evidence_ok([{"doc_id": "a-doc"}, {"doc_id": "a-doc"}], ["a"]))
            self.assertTrue(reason._inference_evidence_ok([
                {"doc_id": "a-doc"}, {"doc_id": "a-doc"},
                {"doc_id": "b-doc"}, {"doc_id": "b-doc"}], ["a", "b"]))

    def test_ask_live_inferred_fact_one_two_and_four_products(self):
        class Rule:
            def route(self, question): return []

        class Engine:
            lock = threading.Lock()
            model_name = "fake-model"
            rule = Rule()

            def __init__(self, products, passages):
                self.products, self.passages = products, passages
                self.calls = []

            def retrieve_chunks_for_products(self, question, products):
                self.calls.append(list(products))
                return products, [], self.passages

            def _ask_fact(self, question, retrieved=None):
                if retrieved is None:
                    return {"status": "clarify", "reply": "Which product?", "claims": []}
                products, _, passages = retrieved
                return {"status": "answer", "reply": " / ".join(products),
                        "claims": [{"text": f"Rated current is {i * 10} A."} for i, _ in enumerate(products, 1)]}

        cases = [
            (["a"], [{"doc_id": "a-doc"}, {"doc_id": "a-doc"}, {"doc_id": "a-doc"},
                     {"doc_id": "b-doc"}, {"doc_id": "c-doc"}], "answer", 1),
            (["a", "b"], [{"doc_id": "a-doc"}, {"doc_id": "a-doc"}, {"doc_id": "b-doc"},
                           {"doc_id": "b-doc"}, {"doc_id": "c-doc"}], "answer", 2),
            (["a", "b", "c", "d", "e"], [{"doc_id": f"{p}-doc"} for p in "abcde"], "clarify", 0),
            (["canopen", "cia402", "omx"],
             [{"doc_id": "can-doc"}, {"doc_id": "cia-doc"}, {"doc_id": "can-doc"},
              {"doc_id": "omx-doc"}, {"doc_id": "cia-doc"}], "clarify", 0),
        ]
        for products, passages, status, call_count in cases:
            engine = Engine(products, passages)
            mapping = {f"{p}-doc": p for p in "abcde"}
            mapping.update({"can-doc": "canopen", "cia-doc": "cia402", "omx-doc": "omx"})
            with patch.dict(os.environ, {}, clear=False), \
                    patch.object(reason, "route", return_value=("fact", False)), \
                    patch.object(reason, "named_products", return_value=[]), \
                    patch.object(reason, "_product_display_name", side_effect=lambda p, lang="zh": f"{p.upper()} 系列"), \
                    patch.object(reason.retrieve, "doc_products", return_value=mapping):
                os.environ.pop("DEXRAG_GRAPH2_FACT", None)
                got = reason.ask_live(engine, "generic question")
            self.assertEqual(got["status"], status)
            self.assertEqual(len(engine.calls), 1)
            self.assertEqual(len([c for c in got.get("claims", []) if "Rated current" in c["text"]]), call_count)
            if status == "answer":
                self.assertIn("manual; tell me if you use another model", got["reply"])
                self.assertEqual(got["model"], "fake-model")
                self.assertEqual(got["state"], {"pending": "generic question", "candidates": products,
                                                 "inferred": True})
            else:
                if len(products) >= 4:
                    self.assertEqual(got["state"], {"pending": "generic question", "candidates": products,
                                                     "inferred": False})
                    self.assertTrue("Which product" in got["reply"] or "請問是哪一個產品？" in got["reply"])

    def test_product_only_followup_resolves_and_does_not_scope_answer(self):
        import mvp_answer
        state = {"pending": "額定轉矩是多少？", "candidates": ["ev"], "inferred": True}
        question = mvp_answer.resolve("DEV", state)
        self.assertEqual(question, "DEV 額定轉矩是多少？")
        self.assertEqual(mvp_answer.resolve("這個呢？", state), "這個呢？")

        class Engine:
            lock = threading.Lock()
            model_name = "fake"
            rule = type("Rule", (), {"route": lambda self, q: ["dev"]})()
            def _ask_fact(self, question, retrieved=None):
                return {"status": "answer", "reply": "DEV 額定轉矩答案。", "claims": []}
            def retrieve_chunks(self, question): return ["dev"], [], [{"doc_id": "dev-doc", "pages": [1, 1]}]

        with patch.object(reason, "route", return_value=("fact", False)), \
                patch.object(reason, "named_products", return_value=["dev"]):
            got = reason.ask_live(Engine(), question)
        self.assertEqual(got["status"], "answer")
        self.assertNotIn("以下依", got["reply"])

    def test_inferred_product_abstain_falls_back_to_clarify_on_fact_and_reasoning(self):
        passages = [{"doc_id": "rms1-doc", "pages": [2, 2], "text": "supporting manual"}] * 2
        class Rule:
            def route(self, question): return []
        class Engine:
            lock = threading.Lock()
            model_name = "fake"
            llm_url = llm_model = "unused"
            titles = {}
            rule = Rule()
            def retrieve_chunks(self, question): return [], [], []
            def retrieve_chunks_for_products(self, question, products): return products, [], passages
            def _ask_fact(self, question, retrieved=None):
                return {"status": "abstain", "reply": "no answer", "claims": []}
        mapping = {"rms1-doc": "RMS1"}
        for route_kind in ("fact", "reasoning"):
            with patch.object(reason, "route", return_value=(route_kind, False)), \
                    patch.object(reason, "named_products", return_value=[]), \
                    patch.object(reason, "retrieve_reasoning", side_effect=lambda e, q, l, p, m: m), \
                    patch.object(reason, "reasoning", return_value={"status": "abstain", "reply": "no answer", "claims": []}), \
                    patch.object(reason.retrieve, "doc_products", return_value=mapping), \
                    patch.dict(os.environ, {}, clear=False):
                os.environ.pop("DEXRAG_GRAPH", None)
                os.environ.pop("DEXRAG_GRAPH2", None)
                got = reason.ask_live(Engine(), "generic question")
            self.assertEqual(got["status"], "clarify")
            self.assertEqual(got["reply"], "Which product's manual should I use?")

    def test_inferred_fact_answer_includes_retrieval_trace(self):
        passages = [
            {"doc_id": "rms1-doc", "pages": [2, 2], "text": "supporting manual",
             "family": "rms1", "_retrieval_hit": True, "ce_score": 0.91},
            {"doc_id": "rms1-doc", "pages": [3, 3], "text": "another hit",
             "family": "rms1", "_retrieval_hit": True, "ce_score": 0.82},
        ]

        class Rule:
            def route(self, question): return []

        class Engine:
            lock = threading.Lock()
            model_name = "fake"
            rule = Rule()
            def retrieve_chunks(self, question): return [], [], []
            def retrieve_chunks_for_products(self, question, products): return products, ["a", "b"], passages
            def _ask_fact(self, question, retrieved=None):
                return {"status": "answer", "reply": "Grounded fact.", "claims": []}

        with patch.object(reason, "route", return_value=("fact", False)), \
                patch.object(reason, "named_products", return_value=[]), \
                patch.object(reason, "_can_infer", return_value=True), \
                patch.object(reason, "_products_from_passages", return_value=["rms1"]), \
                patch.object(reason, "_families_in_top", return_value=["rms1"]), \
                patch.object(reason, "_inference_evidence_ok", return_value=True), \
                patch.object(reason.retrieve, "doc_products", return_value={"rms1-doc": "rms1"}):
            got = reason.ask_live(Engine(), "generic fact question")
        self.assertEqual(got["evidence"]["retrieved"], [
            {"doc_id": "rms1-doc", "page": 2, "family": "rms1", "ce_score": 0.91},
            {"doc_id": "rms1-doc", "page": 3, "family": "rms1", "ce_score": 0.82},
        ])

    def test_fact_answer_with_claims_survives_inferred_reasoning_abstain(self):
        passages = [{"doc_id": "rms1-doc", "pages": [2, 2], "text": "supporting manual"}] * 2
        class Rule:
            def route(self, question): return []
        class Engine:
            lock = threading.Lock()
            model_name = "fake"
            llm_url = llm_model = "unused"
            titles = {}
            rule = Rule()
            def retrieve_chunks(self, question): return [], [], []
            def retrieve_chunks_for_products(self, question, products): return products, [], passages
            def _ask_fact(self, question, retrieved=None):
                return {"status": "answer", "reply": "The manual lists an alarm output.",
                        "claims": [{"text": "Alarm output is listed.", "quote": passages[0]["text"],
                                    "doc_id": "rms1-doc", "pages": [2, 2]}]}
        mapping = {"rms1-doc": "RMS1"}
        with patch.object(reason, "route", return_value=("reasoning", False)), \
                patch.object(reason, "named_products", return_value=[]), \
                patch.object(reason, "retrieve_reasoning", side_effect=lambda e, q, l, p, m: m), \
                patch.object(reason, "reasoning", return_value={"status": "abstain", "reply": "no answer", "claims": []}), \
                patch.object(reason.retrieve, "doc_products", return_value=mapping), \
                patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DEXRAG_GRAPH", None)
            os.environ.pop("DEXRAG_GRAPH2", None)
            got = reason.ask_live(Engine(), "Why is the motor alarming?")
        self.assertEqual(got["status"], "answer")
        self.assertEqual(len(got["claims"]), 1)
        self.assertIn("Based on the RMS1 series manual", got["reply"])
        self.assertIn("alarm output", got["reply"].lower())

    def test_two_named_models_in_one_family_stay_on_selection(self):
        class Engine:
            lock = threading.Lock()
            model_name = "fake"
            llm_url = llm_model = "unused"
            titles = {}
            def retrieve_chunks(self, question): return ["m1"], [], [passage]
            def _ask_fact(self, question, retrieved=None):
                return {"status": "abstain", "reply": "no fact answer", "claims": []}
        passage = {"doc_id": "m1-doc", "pages": [2, 2], "text": "model manual"}
        universe = [
            {"kind": "universe", "product": "m1", "model": "M1C-N016RE"},
            {"kind": "universe", "product": "m1", "model": "M1E-N016RE"},
        ]
        selection_answer = {"status": "answer", "route": "selection", "reply": "Compared models.",
                            "claims": [{"text": "comparison", "quote": "model manual",
                                        "cite": ["m1-doc", 2, 2]}],
                            "coverage": {"candidate_n": 2}}
        question = "Compare M1C-N016RE and M1E-N016RE by rated current."
        with patch.object(reason, "route", return_value=("selection", False)), \
                patch.object(reason, "selection", return_value=selection_answer) as select, \
                patch.object(reason.spec_v3, "load", return_value=universe):
            self.assertEqual(reason.named_products(question, Engine()), ["m1"])
            got = reason.ask_live(Engine(), question)
        select.assert_called_once()
        self.assertEqual(got["status"], "answer")
        self.assertEqual(got["route"], "selection")
        self.assertEqual(got["reply"], "Compared models.")

    def test_single_family_selection_no_match_falls_back_to_fact(self):
        passage = {"doc_id": "rms1-ss-en", "pages": [2, 2],
                   "text": "Auxiliary Encoder: RS422 / RS485 / SSI / BiSS"}
        class Engine:
            lock = threading.Lock()
            model_name = "fake"
            llm_url = llm_model = "unused"
            titles = {}
            def retrieve_chunks(self, question): return ["rms1"], [], [passage]
            def _ask_fact(self, question, retrieved=None):
                return {"status": "answer", "reply": "RS422, RS485, SSI, and BiSS.",
                        "claims": [{"text": "Interfaces supported.", "quote": passage["text"],
                                    "doc_id": "rms1-ss-en", "pages": [2, 2]}]}
        universe = [
            {"kind": "universe", "product": "RMS1", "model": "M1C-N016RE"},
            {"kind": "universe", "product": "RMS1", "model": "M1E-N016RE"},
        ]
        question = "Which interfaces does the RMS1 auxiliary encoder support?"
        no_match = {"status": "answer", "route": "selection",
                    "reply": "Manual evidence\nNo listed model meets the condition.", "claims": [],
                    "coverage": {"candidate_n": 2}}
        with patch.object(reason, "route", return_value=("selection", False)), \
                patch.object(reason, "selection", return_value=no_match) as select, \
                patch.object(reason.spec_v3, "load", return_value=universe):
            self.assertEqual(reason.named_products(question, Engine()), ["rms1"])
            got = reason.ask_live(Engine(), question)
        select.assert_called_once()
        self.assertEqual(got["status"], "answer")
        self.assertEqual(got["route"], "fact")
        self.assertIn("RS422", got["reply"])

    def test_ask_live_inferred_reasoning_one_two_and_four_products(self):
        class Rule:
            def route(self, question): return []

        class Engine:
            model_name = "fake-model"
            llm_url = llm_model = "unused"
            rule = Rule()

            def __init__(self, products, passages):
                self.products, self.passages = products, passages
                self.calls = []
                self.lock = threading.Lock()
                self.titles = {}

            def retrieve_chunks(self, question): return [], [], []

            def retrieve_chunks_for_products(self, question, products):
                self.calls.append(list(products))
                return products, [], self.passages

            def _ask_fact(self, question, retrieved=None):
                _, _, passages = retrieved
                if not passages:
                    return {"status": "clarify", "reply": "Which product?", "claims": []}
                return {"status": "answer", "reply": "grounded", "claims": []}

        cases = [
            (["a"], [{"doc_id": "a-doc"}, {"doc_id": "a-doc"}, {"doc_id": "a-doc"},
                     {"doc_id": "b-doc"}, {"doc_id": "c-doc"}], "answer", 1),
            (["a", "b"], [{"doc_id": "a-doc"}, {"doc_id": "a-doc"}, {"doc_id": "b-doc"},
                           {"doc_id": "b-doc"}, {"doc_id": "c-doc"}], "answer", 2),
            (["a", "b", "c", "d", "e"], [{"doc_id": f"{p}-doc"} for p in "abcde"], "clarify", 0),
        ]
        for products, passages, status, answer_count in cases:
            engine = Engine(products, passages)
            answers = []

            def fake_reasoning(question, llm, manual, routed, **kwargs):
                answers.append(list(routed))
                return {"status": "answer", "reply": "Grounded answer.",
                        "claims": [{"text": "Supported.", "quote": "Supported.",
                                    "doc_id": routed[0], "cite": [routed[0], 1, 1]}]}

            mapping = {f"{p}-doc": p for p in "abcde"}
            with patch.dict(os.environ, {}, clear=False), \
                    patch.object(reason, "route", return_value=("reasoning", False)), \
                    patch.object(reason, "named_products", return_value=[]), \
                    patch.object(reason, "retrieve_reasoning", side_effect=lambda engine, q, llm, products, manual: manual), \
                    patch.object(reason, "reasoning", side_effect=fake_reasoning), \
                    patch.object(reason, "_product_display_name", side_effect=lambda p, lang="zh": f"{p.upper()} 系列"), \
                    patch.object(reason.retrieve, "doc_products", return_value=mapping):
                os.environ.pop("DEXRAG_GRAPH2", None)
                got = reason.ask_live(engine, "Why does the alarm happen?")
            self.assertEqual(got["status"], status)
            self.assertEqual(len(answers), answer_count)
            if status == "answer":
                self.assertIn("系列", got["reply"])

    def test_product_scope_line_is_language_specific(self):
        self.assertEqual(reason._scope_reply("Answer.", "bvp", "en"),
                         "Based on the BVP series manual; tell me if you use another model.\nAnswer.")
        self.assertEqual(reason._scope_reply("答案。", "bvp", "zh"),
                         "以下依 BVP 系列手冊；若您使用其他型號請告知。\n答案。")
        self.assertNotIn("系列 系列", reason._scope_reply("x", "dev", "zh"))

    def test_graph_premise_table_citation_takes_priority_and_keeps_other_cite(self):
        claim = {"text": "Overcurrent alarm is indicated.", "quote": "topic mention",
                 "doc_id": "overview", "pages": [2, 2], "cite": ["overview", 2, 2]}
        # This is the shape ask_live builds from graph1.chain(): pages and cite,
        # rather than a singular page field.
        premise = {"text": "Overcurrent alarm is indicated.", "quote": "| OC | Overcurrent alarm |",
                   "doc_id": "alarm-table", "pages": [8, 8], "cite": ["alarm-table", 8, 8]}
        got = reason._prefer_graph_premise_citations([claim], [premise])[0]
        self.assertEqual(got["cite"], ["alarm-table", 8, 8])
        self.assertEqual(got["quote"], premise["quote"])
        self.assertEqual(got["other_citations"], [["overview", 2, 2]])

    def test_graph2_flag_off_output_identity(self):
        class Engine:
            lock=threading.Lock()
            model_name=llm_model='fake'
            llm_url='http://localhost'
            titles={}
            def retrieve_chunks(self, question):return ['p1'],[],[]
            def _ask_fact(self, question, retrieved=None):
                return {'status':'abstain','reply':'none','claims':[]}
        answer={'status':'answer','reply':'answer','claims':[],
                'advice':[{'text':'check','premises':[1]}]}
        common=[patch.object(reason,'route',return_value=('reasoning',False)),
                patch.object(reason,'resolve_products',return_value=['p1']),
                patch.object(reason,'retrieve_reasoning',side_effect=lambda e,q,l,p,m:m),
                patch.object(reason,'reasoning',return_value=answer),
                patch.object(reason,'_evidence_pages',side_effect=lambda p,k='pages':[]),
                patch('graph1.chain',side_effect=AssertionError('chain called with Graph-2 off')),
                patch('graph1.passages',return_value=[]),
                patch.dict(os.environ,{},clear=False),
                patch.object(reason.time,'perf_counter',return_value=1)]
        with common[0],common[1],common[2],common[3],common[4],common[5],common[6],common[7],common[8]:
            os.environ.pop('DEXRAG_GRAPH2',None);os.environ.pop('DEXRAG_GRAPH',None)
            baseline=reason.ask_live(Engine(),'Why does the alarm happen?')
        with common[0],common[1],common[2],common[3],common[4],common[5],common[6],common[7],common[8]:
            os.environ['DEXRAG_GRAPH2']='0';os.environ.pop('DEXRAG_GRAPH',None)
            disabled=reason.ask_live(Engine(),'Why does the alarm happen?')
        self.assertEqual(disabled,baseline)

    def test_graph2_fact_and_selection_routes_use_and_log_linked_pages(self):
        graph = {"chunk_id": "graph", "doc_id": "graph-doc", "pages": [4, 4],
                 "_graph_pages": [4], "text": "linked evidence"}
        chain = [{"text": "linked fact", "doc_id": "graph-doc", "page": 4}]

        class Engine:
            lock = threading.Lock()
            model_name = llm_model = "fake"
            llm_url = "http://localhost"
            titles = {}
            def __init__(self):
                self.fact_inputs = []
            def retrieve_chunks(self, question):
                return ["p1"], ["retrieved-id"], [{"chunk_id": "retrieved", "doc_id": "base",
                        "pages": [1, 1], "text": "base evidence"}]
            def _ask_fact(self, question, retrieved=None):
                self.fact_inputs.append(retrieved)
                return {"status": "answer", "reply": "fact", "claims": []}

        for route_kind in ("fact", "selection"):
            with self.subTest(route=route_kind):
                engine = Engine()
                route_patch = patch.object(reason, "route", return_value=(route_kind, False))
                with route_patch, patch.object(reason, "resolve_products", return_value=["p1"]), \
                     patch.object(reason, "selection", return_value={"status": "answer", "reply": "selected",
                         "claims": [], "coverage": {"complete": True}}), \
                     patch("graph1.link", return_value=["alarm:5"]), \
                     patch("graph1.passages", return_value=[graph]), \
                     patch("graph1.chain", return_value=chain), \
                     patch("retrieve.load_chunks", return_value=[]), \
                     patch.dict(os.environ, {"DEXRAG_GRAPH2_FACT": "1"}, clear=False):
                    os.environ.pop("DEXRAG_GRAPH2", None)
                    got = reason.ask_live(engine, "alarm 5")
                self.assertEqual([p["chunk_id"] for p in engine.fact_inputs[0][2]], ["retrieved", "graph"])
                self.assertEqual(got["evidence"]["graph"], [["graph-doc", 4]])
                self.assertEqual(got["evidence"]["chain"], [["graph-doc", 4]])

    def test_graph2_flag_off_fact_route_output_identity(self):
        class Engine:
            lock = threading.Lock()
            model_name = llm_model = "fake"
            llm_url = "http://localhost"
            titles = {}
            def _ask_fact(self, question, retrieved=None):
                return {"status": "answer", "reply": "unchanged", "claims": [],
                        "timings": {"total_s": 0.01}}
        common = [patch.object(reason, "route", return_value=("fact", False)),
                  patch("graph1.link", side_effect=AssertionError("Graph-2 off")),
                  patch("graph1.passages", side_effect=AssertionError("Graph-2 off")),
                  patch("graph1.chain", side_effect=AssertionError("Graph-2 off")),
                  patch.dict(os.environ, {}, clear=False),
                  patch.object(reason.time, "perf_counter", return_value=1)]
        outputs = []
        for value in (None, "0", "1"):
            with common[0], common[1], common[2], common[3], common[4], common[5]:
                if value is None:
                    os.environ.pop("DEXRAG_GRAPH2", None)
                else:
                    os.environ["DEXRAG_GRAPH2"] = value
                os.environ.pop("DEXRAG_GRAPH2_FACT", None)
                outputs.append(reason.ask_live(Engine(), "alarm 5"))
        self.assertEqual(outputs[0], outputs[1])
        self.assertEqual(outputs[0], outputs[2])

    def test_graph2_alone_leaves_fact_route_byte_identical(self):
        class Engine:
            lock=threading.Lock()
            model_name=llm_model='fake'
            llm_url='http://localhost'
            titles={}
            def _ask_fact(self, question, retrieved=None):
                return {'status':'answer','reply':'same','claims':[],'timings':{'total_s':0.01}}
        outputs=[]
        for graph2 in (None,'1'):
            with patch.object(reason,'route',return_value=('fact',False)), \
                 patch('graph1.link',side_effect=AssertionError('fact route graph must be behind GRAPH2_FACT')), \
                 patch('graph1.passages',side_effect=AssertionError('fact route graph must be behind GRAPH2_FACT')), \
                 patch('graph1.chain',side_effect=AssertionError('fact route graph must be behind GRAPH2_FACT')), \
                 patch.dict(os.environ,{},clear=False), \
                 patch.object(reason.time,'perf_counter',return_value=1):
                if graph2 is None:os.environ.pop('DEXRAG_GRAPH2',None)
                else:os.environ['DEXRAG_GRAPH2']=graph2
                os.environ.pop('DEXRAG_GRAPH2_FACT',None)
                outputs.append(reason.ask_live(Engine(),'LED 閃 5 下是什麼意思'))
        self.assertEqual(outputs[0],outputs[1])
        self.assertNotIn('evidence',outputs[1])

    def test_echoed_schema_template_text_is_removed(self):
        echoed = ("Fact 1, Principle 1, Case: 1, Calc: NA, Premise: 1, 2, "
                  "Product: M1C-N016RE, Conditions: 倉庫搬運車, Action: 使用多用电表量測電源")
        self.assertEqual(reason._clean_advice_text(echoed), "使用多用电表量測電源")

    def test_question_numbers_are_allowed_in_advice(self):
        self.assertEqual(reason._advice_numbers("Check [1, 2] and premise:3"), set())
        passage = {"doc_id": "doc", "title": "Manual", "pages": [1, 1], "text": "Check the supply."}
        obj = {"facts": [{"text": passage["text"], "passage": 1, "quote": passage["text"]}],
               "advice": [{"text": "Check the 12 A supply.", "premises": [1], "product": "bvp",
                           "conditions": "12 A customer supply", "kind": "check_item"}], "calc": None}
        with patch.object(reason, "evidence", return_value=[passage]), patch.object(mvp4, "check", return_value=("doc", 1, 1)), patch.object(mvp4, "where", return_value="Manual p1"):
            got = reason.reasoning("BVP supply is 12 A; what should I check?", FakeLLM(obj, {"verdict": "yes"}),
                                   [passage], ["bvp"], check_llm=FakeLLM({"verdict": "yes", "rationale": "check", "support": [
                                       {"part": "check supply", "premises": [1], "supported": True}], "rewrite": ""}))
        self.assertEqual(got["advice_decisions"][0]["status"], "kept")

    def test_computed_fact_result_is_allowed_in_advice(self):
        # c2: advice may repeat the result of a premise fact that mvp4.check recomputed; an unrelated number still fails
        passage = {"doc_id": "doc", "title": "Manual", "pages": [1, 1], "text": "RPDO1 | 200h + Node-ID"}
        def computed_check(claim, passages, question):
            claim["computed"] = [{"formula": "0x200 + 0x05 = 0x205", "value": 517}]
            return ("doc", 1, 1)
        for text, status in (("Check that the drive receives RPDO1 on 0x205.", "kept"),
                             ("Check that the drive receives RPDO1 on 0x206.", "dropped")):
            obj = {"facts": [{"text": "RPDO1 COB-ID = 0x200 + 0x05 = 0x205.", "passage": 1, "quote": passage["text"]}],
                   "advice": [{"text": text, "premises": [1], "product": "bvp", "conditions": "node 0x05",
                               "kind": "check_item"}], "calc": None}
            with self.subTest(text=text), patch.object(reason, "evidence", return_value=[passage]), \
                    patch.object(mvp4, "check", side_effect=computed_check), patch.object(mvp4, "where", return_value="Manual p1"):
                got = reason.reasoning("BVP node ID 0x05 does not react to RPDO1; what should I check?",
                                       FakeLLM(obj, {"verdict": "yes"}), [passage], ["bvp"],
                                       check_llm=FakeLLM({"verdict": "yes", "rationale": "check", "support": [
                                           {"part": "check", "premises": [1], "supported": True}], "rewrite": ""}))
                self.assertEqual(got["advice_decisions"][0]["status"], status)

    def test_reasoning_fallback_preserves_dropped_diagnostics(self):
        class Engine:
            lock = threading.Lock()
            model_name = llm_model = "fake"
            llm_url = "http://localhost"
            titles = {}
            def retrieve_chunks(self, question):
                return ["bvp"], [], []
            def _ask_fact(self, question, retrieved=None):
                return {"status": "answer", "reply": "fact fallback", "claims": []}
        dropped = [{"claim": {"text": "failed premise"}, "reason": "quote not verified"}]
        reasoning_result = {"status": "abstain", "reply": reason.handoff("Why is BVP stopped?"), "claims": [],
                            "advice_decisions": [], "dropped": dropped}
        with patch.object(reason, "route", return_value=("reasoning", False)), patch.object(reason, "reasoning", return_value=reasoning_result):
            got = reason.ask_live(Engine(), "Why is BVP stopped?")
        self.assertEqual(got["reply"], "fact fallback")
        self.assertEqual(got["reason_dropped"], dropped)

    def test_case_leakage(self):
        self.assertEqual({r["from_id"] for r in cases.load()}, cases.SEED_IDS)
        self.assertTrue(all(r["from_id"] not in {"r1-010", "r1-012", "r1-014", "r1-017", "r1-022"} for r in cases.load()))
        self.assertFalse(cases.leakage(cases.load(), [{"id": "unrelated", "question": "你好"}]))

    def test_unsupported_number_and_failed_premise(self):
        passages = [{"doc_id": "bvp-ss-en", "title": "manual", "pages": [1, 1], "text": "檢查接線及電源。"}]
        obj = {"facts": [{"text": "可檢查接線。", "passage": 1, "quote": "檢查接線及電源。"}],
               "advice": [{"text": "電流提高至99A", "premises": [1], "product": "bvp", "conditions": "", "kind": "action"},
                          {"text": "立即更換馬達", "premises": [1], "product": "bvp", "conditions": "", "kind": "action"}], "calc": None}
        llm = FakeLLM(obj, {"verdict": "yes"}, {"verdict": "no"})
        with patch.object(reason, "evidence", return_value=passages), patch.object(mvp4, "check", return_value=("bvp-ss-en", 1, 1)), patch.object(mvp4, "where", return_value="manual p1"):
            ans = reason.reasoning("BVP 的接線有問題嗎", llm, passages, ["bvp"])
        self.assertEqual(ans["advice"], [])
        self.assertEqual({x["reason"] for x in ans["dropped"]}, {"unsupported number", "premise verdict no"})

    def test_failed_check_can_rewrite_only_supported_item(self):
        passages = [{"doc_id": "bvp-ss-en", "title": "manual", "pages": [1, 1], "text": "檢查接線及電源。"}]
        obj = {"facts": [{"text": "檢查接線及電源。", "passage": 1, "quote": "檢查接線及電源。"}],
               "advice": [{"text": "檢查接線及電源", "premises": [1], "product": "bvp", "conditions": "", "kind": "check_item"}], "calc": None}
        with patch.object(reason, "evidence", return_value=passages), patch.object(mvp4, "check", return_value=("bvp-ss-en", 1, 1)), patch.object(mvp4, "where", return_value="manual p1"):
            ans = reason.reasoning("BVP 電源異常", FakeLLM(obj, {"verdict": "yes"},
                {"verdict": "partial", "support": [{"part": "unproven", "premises": [], "supported": False}], "rewrite": "檢查接線及電源"},
                {"verdict": "yes"}), passages, ["bvp"])
        self.assertEqual(len(ans["advice"]), 1)
        self.assertEqual(ans["advice"][0]["text"], "檢查接線及電源")
        self.assertIn("推論：因 [1] → 檢查接線及電源", ans["reply"])

    def test_inference_uses_surviving_fact_and_calc_premises(self):
        q = "BVP 要托住 10 kg，力臂 20 cm；靜態負載力矩是多少？"
        passage = {"doc_id": "bvp-ss-en", "title": "manual", "pages": [2, 2], "text": "BVP 可檢查接線。"}
        obj = {"facts": [{"text": "BVP 可檢查接線。", "passage": 1, "quote": "BVP 可檢查接線。"}],
               "advice": [{"text": "先檢查接線。", "premises": [1], "product": "bvp", "conditions": "", "kind": "check_item"},
                          {"text": "靜態力矩為 19.6133 N·m。", "premises": ["calc"], "product": "bvp", "conditions": "", "kind": "check_item"}],
               "calc": None}
        llm = FakeLLM(obj, {"verdict": "yes"}, {"verdict": "yes"}, {"verdict": "yes"})
        with patch.object(reason, "evidence", return_value=[passage]), patch.object(mvp4, "check", return_value=("bvp-ss-en", 2, 2)), patch.object(mvp4, "where", return_value="manual p2"):
            ans = reason.reasoning(q, llm, [passage], ["bvp"])
        self.assertEqual(len(ans["advice"]), 1)
        self.assertEqual(ans["advice_decisions"][1]["reason"], "unsafe advice wording")
        self.assertIn("[1] BVP 可檢查接線。（manual p2）", ans["reply"])
        self.assertIn("靜態負載力矩 = 10 kg × 9.80665", ans["reply"])

    def test_supported_inference_need_not_be_stated_in_quote(self):
        passage = {"doc_id": "bvp-ss-en", "title": "manual", "pages": [3, 3], "text": "PWR flashes five times for low voltage."}
        obj = {"facts": [{"text": "PWR flashes five times for low voltage.", "passage": 1,
                          "quote": "PWR flashes five times for low voltage."}],
               "advice": [{"text": "Check the input supply.", "premises": [1], "product": "bvp",
                           "conditions": "PWR flashes five times", "kind": "check_item"}], "calc": None}
        with patch.object(reason, "evidence", return_value=[passage]), patch.object(mvp4, "check", return_value=("bvp-ss-en", 3, 3)), patch.object(mvp4, "where", return_value="manual p3"):
            ans = reason.reasoning("Why does BVP PWR flash five times?", FakeLLM(obj, {"verdict": "yes"}, {"verdict": "yes"}), [passage], ["bvp"])
        self.assertEqual(len(ans["advice"]), 1)
        self.assertIn("Inference: because [1] → Check the input supply.", ans["reply"])

    def test_short_inference_citations_duplicate_advice_and_used_principles(self):
        passage = {"doc_id": "bvp-ss-en", "title": "BVP manual", "pages": [4, 4],
                   "text": "BVP alarm means the input supply is low."}
        obj = {"facts": [{"text": passage["text"], "passage": 1, "quote": passage["text"]}],
               "principles": ["A loose connection increases resistance.", "Unused principle."],
               "advice": [
                   {"text": "Check the input connection and measure its voltage.", "premises": [1, "principle:1"],
                    "product": "bvp", "conditions": "alarm", "kind": "check_item"},
                   {"text": "Measure the input voltage and check the connection.", "premises": [1, "principle:1"],
                    "product": "bvp", "conditions": "alarm", "kind": "check_item"}], "calc": None}
        def checker(messages, schema):
            if schema is reason.PRINCIPLE_SCHEMA:
                return '{"valid":true}'
            return json.dumps({"verdict": "yes", "rationale": "safe check", "high_risk": False,
                               "support": [{"part": "check connection and measure voltage", "premises": [1], "supported": True}],
                               "rewrite": ""})
        with patch.object(reason, "evidence", return_value=[passage]), \
             patch.object(mvp4, "check", return_value=("bvp-ss-en", 4, 4)), \
             patch.object(mvp4, "where", return_value="BVP manual p4"):
            ans = reason.reasoning("Why is BVP alarm active?", FakeLLM(obj, {"verdict": "yes"}), [passage], ["bvp"], check_llm=checker)
        self.assertEqual(len(ans["advice"]), 1)
        self.assertIn("Inference: because [1] + Principle 1 →", ans["reply"])
        self.assertNotIn("BVP manual p4", ans["reply"].split("Inference: because", 1)[1])
        self.assertIn("BVP manual p4", ans["reply"].split("Engineering guidance", 1)[0])
        self.assertIn("Principle 1:", ans["reply"])
        self.assertNotIn("Unused principle", ans["reply"])
        self.assertIn("duplicate advice", [d["reason"] for d in ans["dropped"]])

    def test_general_reasoning_gives_principle_check_then_one_followup(self):
        passage = {"doc_id": "bvp-ss-zh", "title": "手冊", "pages": [2, 2], "text": "輸入電壓不足可能觸發欠壓。"}
        obj = {"facts": [], "principles": ["導線電阻會造成電壓降。"],
               "advice": [{"text": "檢查接線是否鬆脫並量測輸入電壓。", "premises": ["principle:1"],
                           "product": "", "conditions": "", "kind": "check_item"}], "calc": None}
        def checker(messages, schema):
            if schema is reason.PRINCIPLE_SCHEMA:
                return '{"valid":true}'
            return json.dumps({"verdict": "yes", "rationale": "general check", "high_risk": False,
                               "support": [{"part": "check connection and measure voltage", "premises": [1], "supported": True}],
                               "rewrite": ""})
        with patch.object(reason, "evidence", return_value=[passage]):
            ans = reason.reasoning("設備欠壓時可以先怎麼檢查？", FakeLLM(obj), [passage], [], check_llm=checker)
        self.assertEqual(len(ans["advice"]), 1)
        self.assertIn("推論：因 原理 1 →", ans["reply"])
        self.assertTrue(ans["reply"].endswith("請問設備型號或目前的警報代碼是什麼？"))
        self.assertEqual(ans["reply"].count("？"), 1)
        self.assertNotRegex(ans["reply"], r"\b(?:BVP|OMS\d|DEV|M\d)\b")

    def test_dangling_premises_recheck_survivors_and_audit(self):
        passage = {"doc_id": "bvp-ss-en", "title": "manual", "pages": [3, 3], "text": "Overvoltage alarm means the DC bus is high."}
        obj = {"facts": [{"text": passage["text"], "passage": 1, "quote": passage["text"]}],
               "principles": ["BVP has a special circuit."],
               "advice": [{"text": "Check DC bus voltage.",
                           "premises": ["fact: 1", "principle:1", "case:2"],
                           "product": "bvp", "conditions": "overvoltage alarm", "kind": "check_item"}], "calc": None}
        checks = []
        def checker(messages, schema):
            if schema is reason.PRINCIPLE_SCHEMA:
                return json.dumps({"valid": False})
            payload = json.loads(messages[1]["content"])
            checks.append(payload)
            return json.dumps({"verdict": "yes", "rationale": "Relevant measurement",
                               "support": [{"part": "measure DC bus", "premises": [1], "supported": True}], "rewrite": ""})
        with patch.object(reason, "evidence", return_value=[passage]), patch.object(mvp4, "check", return_value=("bvp-ss-en", 3, 3)), patch.object(mvp4, "where", return_value="manual p3"):
            got = reason.reasoning("Why is BVP showing overvoltage?", FakeLLM(obj, {"verdict": "yes"}),
                                   [passage], ["bvp"], check_llm=checker)
        self.assertEqual(len(got["advice"]), 1)
        self.assertEqual(got["advice"][0]["premises"], [1])
        self.assertEqual(len(checks[0]["premises"]), 1)
        audit = got["advice_decisions"][0]["check"]
        self.assertEqual(audit["premises_available"], [1])
        self.assertEqual(audit["premises_missing"], ["principle:1", "case:2"])
        self.assertEqual(audit["raw"]["verdict"], "yes")
        self.assertEqual(audit["rationale"], "Relevant measurement")

    def test_kind_calibration_check_possible_cause_and_action(self):
        payload = {"premises": [{"quote": "Overvoltage alarm", "citation": "manual p3"}],
                   "advice": {"text": "Check the DC bus.", "kind": "check_item"}}
        seen = []
        def checker(messages, schema):
            seen.append(messages[0]["content"])
            return json.dumps({"verdict": "yes", "rationale": "relevant check",
                               "support": [{"part": "check", "premises": [1], "supported": True}], "rewrite": ""})
        got = reason.premise_check(checker, json.dumps(payload), 1)
        self.assertEqual(got["verdict"], "yes")
        self.assertIn("does not assert its suspected cause is true", seen[0])
        self.assertIn("possible_cause", seen[0])
        self.assertIn("action", seen[0])
        self.assertEqual(got["raw"]["rationale"], "relevant check")

    def test_partial_rewrite_after_missing_case(self):
        passage = {"doc_id": "bvp-ss-en", "title": "manual", "pages": [3, 3], "text": "Overvoltage alarm means the DC bus is high."}
        obj = {"facts": [{"text": passage["text"], "passage": 1, "quote": passage["text"]}],
               "advice": [{"text": "Replace the brake resistor and check the DC bus.",
                           "premises": ["fact:1", "case:2"], "product": "bvp", "conditions": "alarm", "kind": "action"}], "calc": None}
        checks = FakeLLM({"verdict": "partial", "rationale": "replacement unsupported", "support": [
            {"part": "replacement", "premises": [], "supported": False}], "rewrite": "Check the DC bus."},
            {"verdict": "yes", "rationale": "safe check", "support": [
                {"part": "check voltage", "premises": [1], "supported": True}], "rewrite": ""})
        with patch.object(reason, "evidence", return_value=[passage]), patch.object(mvp4, "check", return_value=("bvp-ss-en", 3, 3)), patch.object(mvp4, "where", return_value="manual p3"):
            got = reason.reasoning("Why is BVP showing overvoltage?", FakeLLM(obj, {"verdict": "yes"}),
                                   [passage], ["bvp"], check_llm=checks)
        self.assertEqual(got["advice_decisions"][0]["status"], "rewritten")
        self.assertEqual(got["advice"][0]["kind"], "check_item")
        self.assertEqual(got["advice"][0]["text"], "Check the DC bus.")
        self.assertEqual(got["advice_decisions"][0]["check"]["rewrite_check"]["verdict"], "yes")
        self.assertNotIn("Replace", got["reply"])

    def test_wrong_language_translation_and_semantic_vote(self):
        passage = {"doc_id": "bvp-ss-en", "title": "manual", "pages": [3, 3], "text": "Overvoltage alarm means the DC bus is high."}
        obj = {"facts": [{"text": passage["text"], "passage": 1, "quote": passage["text"]}],
               "advice": [{"text": "檢查直流母線電壓。", "premises": ["fact:1"],
                           "product": "bvp", "conditions": "overvoltage", "kind": "check_item"}], "calc": None}
        samples = [obj, {"advice": [{"text": "Measure DC bus voltage.", "premises": [1],
                                       "product": "bvp", "conditions": "overvoltage", "kind": "check_item"}]},
                   {"advice": []}]
        sample_llm = lambda messages, schema, i: json.dumps(samples[i])
        prompts = []
        def checker(messages, schema):
            prompts.append((schema, messages[0]["content"]))
            if schema is reason.TRANSLATE_SCHEMA:
                return json.dumps({"text": "Check DC bus voltage."})
            return json.dumps({"verdict": "yes", "rationale": "relevant", "support": [
                {"part": "check bus", "premises": [1], "supported": True}], "rewrite": ""})
        with patch.object(reason, "evidence", return_value=[passage]), patch.object(mvp4, "check", return_value=("bvp-ss-en", 3, 3)), patch.object(mvp4, "where", return_value="manual p3"):
            got = reason.reasoning("Why is BVP showing overvoltage?", FakeLLM({"matches": [1]}, {"verdict": "yes"}),
                                   [passage], ["bvp"], sample_llm=sample_llm, check_llm=checker)
        self.assertEqual(got["advice_decisions"][0]["status"], "rewritten")
        self.assertIn("Check DC bus voltage.", got["reply"])
        self.assertTrue(any(schema is reason.TRANSLATE_SCHEMA for schema, _ in prompts))
        vote_prompts = []
        reason.consistent_advice(samples, lambda messages, schema: vote_prompts.append(messages[0]["content"]) or '{"matches":[1]}')
        self.assertIn("by meaning", vote_prompts[0])
        self.assertIn("Paraphrases and different languages", vote_prompts[0])

    def test_zero_torque_inputs_do_not_emit_calc(self):
        for mass, arm in ((0, 0), (0, .2), (10, 0)):
            for question in (f"負載 {mass} kg，臂長 {arm} m，力矩多少？", "參數設為 0，編號 05-15"):
                for model_calc in (None, {"fn": "load_torque", "inputs": {"mass_kg": mass, "arm_m": arm}}):
                    with self.subTest(mass=mass, arm=arm, question=question, model_calc=model_calc):
                        obj = {"facts": [], "advice": [], "calc": model_calc}
                        got = reason.reasoning(question, FakeLLM(obj), [], ["bvp"], use_only_manual=True)
                        self.assertIsNone(got.get("calc"))
                        self.assertNotIn("靜態負載力矩 =", got["reply"])

    def test_model_calc_rejects_numbers_without_matching_units(self):
        questions = (
            "參數設為 10，比例為 0.2，如何檢查？",
            "編號 ID-10，版本 0.2，如何檢查？",
            "輸入 10 kg，參數設為 0.2",
            "參數設為 10，輸入 0.2 m",
            "輸入 10 A，延遲 0.2 ms",
            "輸入 110 kg，臂長 0.2 m",
            "輸入 10 kg，臂長 1.2 m",
            "編號 ID10kg，ID0.2m",
            "輸入 -10 kg，臂長 -0.2 m",
        )
        obj = {"facts": [], "advice": [], "calc": {"fn": "load_torque", "inputs": {"mass_kg": 10, "arm_m": .2}}}
        for question in questions:
            with self.subTest(question=question):
                got = reason.reasoning(question, FakeLLM(obj), [], ["bvp"], use_only_manual=True)
                self.assertIsNone(got.get("calc"))
                self.assertNotIn("靜態負載力矩 =", got["reply"])

    def test_model_calc_accepts_matching_mass_and_length_quantities(self):
        obj = {"facts": [], "advice": [], "calc": {"fn": "load_torque", "inputs": {"mass_kg": 10, "arm_m": .2}}}
        for mass in ("10 kg", "10.0 KG", "10公斤"):
            for arm in ("0.2 m", "0.20公尺", "20 cm", "20公分", "200 mm"):
                question = f"輸入：{mass}，臂長 {arm}"
                with self.subTest(question=question):
                    self.assertIsNone(reason.sizing_inputs(question))
                    got = reason.reasoning(question, FakeLLM(obj), [], ["bvp"], use_only_manual=True)
                    self.assertEqual(got["calc"], {"mass_kg": 10, "arm_m": .2, "Nm": 19.6133})
                    self.assertIn("靜態負載力矩 = 10 kg × 9.80665 m/s² × 0.2 m = 19.6133 N·m", got["reply"])

    def test_sizing_calc_keeps_real_load_quantities(self):
        obj = {"facts": [], "advice": [], "calc": None}
        for question, mass, arm, torque in (
            ("10 kg 負載、臂長 0.2 m", 10, .2, 19.6133),
            ("5 kg 負載、臂長 0.3 m", 5, .3, 14.71),
            ("5 公斤負載、臂長 30 公分", 5, .3, 14.71),
            ("5 kg 負載、臂長 30 公分", 5, .3, 14.71),
            ("5 kg 負載、臂長 300 mm", 5, .3, 14.71),
        ):
            with self.subTest(question=question):
                got = reason.reasoning(question, FakeLLM(obj), [], ["bvp"], use_only_manual=True)
                self.assertEqual(reason.sizing_inputs(question), (mass, arm))
                self.assertEqual(got["calc"], {"mass_kg": mass, "arm_m": arm, "Nm": torque})
                self.assertIn("靜態負載力矩 =", got["reply"])

    def test_arm_sentences_sizing_inputs_given_and_unknown_lengths(self):
        for question, want in (
            ("負載 8 kg，馬達軸徑 14 mm 的 arm 長度未知", None),
            ("負載 5 kg 馬達法蘭 60 mm 力臂還不知道", None),
            ("負載 5 kg，臂長還沒決定 馬達法蘭 60 mm", None),
            ("軸徑 14 mm，arm length unknown，負載 8 kg", None),
            ("負載 5 kg，螺桿間距 10 mm", None),
            ("OMS1C-N010RE 要托住 12 公斤夾具，重心離關節 0.40 公尺；不算加速時靜態負載轉矩是多少？", (12, 0.4)),
            ("For an RMS1E-N012RE arm, a 6 kg tool acts 0.25 m from the joint. What is static load torque?", (6, 0.25)),
            ("負載 5 kg，0.2 m 的力臂", (5, 0.2)),
            ("負載 5 kg，力臂需要工程師確認後才決定為 0.2 m", (5, 0.2)),
            ("負載 5 kg，力臂 300 mm", (5, 0.3)),
            ("負載 5 kg，重心距關節 25 cm", (5, 0.25)),
            ("負載 2.5 kg，lever arm of 150 mm", (2.5, 0.15)),
            ("負載 5 kg，力臂約 0.3 m", (5, 0.3)),
            ("5 kg payload, arm 0.3 m? torque", (5, 0.3)),
        ):
            with self.subTest(question=question):
                self.assertEqual(reason.sizing_inputs(question), want)

    def test_calc_requires_nearby_arm_label(self):
        cases = (
            ("馬達 60 mm 法蘭，能托住 5 kg 負載嗎？", 5, .06),
            ("負載 10 kg，線徑 2.5 mm²，夠用嗎", 10, .0025),
            ("負載 10 kg，長度 0.2 m，夠用嗎", 10, .2),
            ("負載 10 kg，力臂" + "待" * 31 + "0.2 m", 10, .2),
            ("負載 10 kg，0.2 m" + "待" * 31 + "的力臂", 10, .2),
            ("負載 5 kg，力臂還不知道，馬達法蘭 60 mm", 5, .06),
            ("負載 5 kg，馬達 60 mm 法蘭，臂長多少才安全？", 5, .06),
            ("滾珠螺桿螺距 10 mm，負載 20 kg", 20, .01),
            ("負載 5 kg，60 mm 法蘭，距離還沒量", 5, .06),
            ("軸徑 14 mm，arm length unknown", 8, .014),
            ("負載 8 kg，馬達軸徑 14 mm，arm length unknown", 8, .014),
            ("負載 20 kg，導程 10 mm 的螺桿，要選哪一顆？", 20, .01),
            ("負載 20 kg，間距 10 mm", 20, .01),
            ("負載 20 kg，10 mm 螺距", 20, .01),
            ("負載 20 kg，10 mm 間距", 20, .01),
        )
        for question, mass, arm in cases:
            for model_calc in (None, {"fn": "load_torque", "inputs": {"mass_kg": mass, "arm_m": arm}}):
                with self.subTest(question=question, model_calc=model_calc):
                    self.assertIsNone(reason.sizing_inputs(question))
                    got = reason.reasoning(question, FakeLLM({"facts": [], "advice": [], "calc": model_calc}),
                                           [], ["bvp"], use_only_manual=True)
                    self.assertIsNone(got.get("calc"))
                    self.assertNotIn("靜態負載力矩 =", got["reply"])

    def test_arm_window_does_not_cross_punctuation_or_other_digits(self):
        for separator in (",", "，", "。", ";", "；", "!", "?", "！", "？", "\n", "2", "２"):
            for quantity in (f"臂長未知{separator}法蘭 60 mm", f"60 mm 法蘭{separator}臂長未知"):
                question = "負載 5 kg，" + quantity
                for model_calc in (None, {"fn": "load_torque", "inputs": {"mass_kg": 5, "arm_m": .06}}):
                    with self.subTest(question=question, model_calc=model_calc):
                        self.assertIsNone(reason.ARM.search(question))
                        self.assertIsNone(reason.sizing_inputs(question))
                        got = reason.reasoning(question, FakeLLM({"facts": [], "advice": [], "calc": model_calc}),
                                               [], ["bvp"], use_only_manual=True)
                        self.assertIsNone(got.get("calc"))
                        self.assertNotIn("靜態負載力矩 =", got["reply"])

    def test_sizing_with_joint_distance_before_or_after_length(self):
        for question, mass, arm, torque in (
            ("要托住 12 公斤夾具，重心離關節 0.40 公尺；靜態負載轉矩是多少？", 12, .4, 47.0719),
            ("A 6 kg tool acts 0.25 m from the joint. What is static load torque?", 6, .25, 14.71),
            ("負載 10 kg，0.2 m 的力臂", 10, .2, 19.6133),
            ("負載 10 kg，力臂需要工程師確認後才決定為 0.2 m", 10, .2, 19.6133),
        ):
            with self.subTest(question=question):
                got = reason.reasoning(question, FakeLLM({"facts": [], "advice": [], "calc": None}),
                                       [], ["bvp"], use_only_manual=True)
                self.assertEqual(reason.sizing_inputs(question), (mass, arm))
                self.assertEqual(got["calc"], {"mass_kg": mass, "arm_m": arm, "Nm": torque})
                self.assertIn(f"= {torque:g} N·m", got["reply"])

    def test_calc_rejects_compound_units_and_partial_thousands(self):
        for quantity, mass, arm in (
            ("10 kg，臂長 2.5 mm²", 10, .0025),
            ("10 kg，臂長 2.5 mm³", 10, .0025),
            ("10 kg，臂長 0.2 m/s", 10, .2),
            ("10 kg，臂長 1,500 mm", 10, .5),
            ("1,010 kg，臂長 0.2 m", 10, .2),
        ):
            for prefix in ("負載：", "輸入："):
                question = prefix + quantity
                with self.subTest(question=question):
                    self.assertIsNone(reason.sizing_inputs(question))
                    obj = {"facts": [], "advice": [], "calc": {
                        "fn": "load_torque", "inputs": {"mass_kg": mass, "arm_m": arm}}}
                    got = reason.reasoning(question, FakeLLM(obj), [], ["bvp"], use_only_manual=True)
                    self.assertIsNone(got.get("calc"))

    def test_calc_accepts_arm_keywords_in_both_branches(self):
        for keyword in ("臂", "力臂", "臂長", "arm of", "lever", "半徑", "radius", "距離", "距", "離關節", "distance", "from the joint"):
            for prefix in ("負載 10 kg，", "輸入 10 kg，"):
                for length in ("0.2 m", "20 cm", "200 mm"):
                    for quantity in (f"{keyword} {length}", f"{length} {keyword}"):
                        question = prefix + quantity
                        with self.subTest(question=question):
                            self.assertEqual(reason.sizing_inputs(question), (10, .2) if "負載" in prefix else None)
                            obj = {"facts": [], "advice": [], "calc": {
                                "fn": "load_torque", "inputs": {"mass_kg": 10, "arm_m": .2}}}
                            got = reason.reasoning(question, FakeLLM(obj), [], ["bvp"], use_only_manual=True)
                            self.assertEqual(got["calc"], {"mass_kg": 10, "arm_m": .2, "Nm": 19.6133})

    def test_calc_arm_label_distance_boundary(self):
        for gap in (" " * 30, "待" * 30):
            for quantity in (f"臂長{gap}0.2 m", f"0.2 m{gap}臂長"):
                self.assertEqual(reason.sizing_inputs("負載 10 kg，" + quantity), (10, .2))

    def test_following_arm_label_still_rejects_zero_or_invented_inputs(self):
        for question in ("負載 0 kg，0.2 m from the joint", "負載 10 kg，0 m from the joint",
                         "負載 10 kg，-0.2 m from the joint", "負載 10 kg，0.2 from the joint",
                         "負載 10 kg，0.2 m/s from the joint", "負載 10 kg，20 mm² 的力臂",
                         "負載 10 kg，0.3 m from the joint", "輸入 11 kg，0.2 m from the joint"):
            with self.subTest(question=question):
                obj = {"facts": [], "advice": [], "calc": {
                    "fn": "load_torque", "inputs": {"mass_kg": 10, "arm_m": .2}}}
                # Exercise model-input validation without the deterministic sizing trigger.
                question = question.replace("負載", "輸入")
                got = reason.reasoning(question, FakeLLM(obj), [], ["bvp"], use_only_manual=True)
                self.assertIsNone(got.get("calc"))
                self.assertNotIn("靜態負載力矩 =", got["reply"])

    def test_model_calc_accepts_english_arm_and_converted_decimal(self):
        for question, arm, torque in (("10 kg at an arm of 0.2 m", .2, 19.6133),
                                      ("輸入 10 kg，臂長 12.3 cm", .123, 12.0622)):
            with self.subTest(question=question):
                self.assertIsNone(reason.sizing_inputs(question))
                obj = {"facts": [], "advice": [], "calc": {
                    "fn": "load_torque", "inputs": {"mass_kg": 10, "arm_m": arm}}}
                got = reason.reasoning(question, FakeLLM(obj), [], ["bvp"], use_only_manual=True)
                self.assertEqual(got["calc"], {"mass_kg": 10, "arm_m": arm, "Nm": torque})

    def test_rejected_calc_keeps_verified_facts(self):
        claim = {"text": "欠壓警報表示輸入電壓不足。", "quote": "欠壓警報表示輸入電壓不足。", "cite": ["manual", 2, 2]}
        obj = {"facts": [], "advice": [], "calc": {"fn": "load_torque", "inputs": {"mass_kg": 0, "arm_m": 0}}}
        with patch.object(mvp4, "where", return_value="manual p2"):
            got = reason.reasoning("參數設為 0，警報如何檢查？", FakeLLM(obj), [], ["bvp"],
                                   use_only_manual=True, verified_claims=[claim])
        self.assertEqual(got["status"], "answer")
        self.assertEqual(got["claims"], [claim])
        self.assertIsNone(got.get("calc"))
        self.assertNotIn("靜態負載力矩 =", got["reply"])

    def test_load_torque(self):
        self.assertAlmostEqual(reason.load_torque(90, .2), 176.5197)
        with self.assertRaises(ValueError):
            reason.load_torque(-1, .2)

    def test_reason_unset_is_exact_fact_path(self):
        import retrieve
        engine = DemoEngine.__new__(DemoEngine)
        engine.chunks = retrieve.load_chunks()  # W2 (on as shipped) reads the served chunks, as DemoEngine.__init__ sets them
        engine.lock = threading.Lock()
        engine.retrieve_chunks = lambda question: ([], [], [])
        engine.retrieve_chunks_for_products = lambda question, products: (products, [], [])  # Answer-1 A3 search
        engine.titles = {}
        engine.model_name = "fake"
        engine.llm_model = "fake"
        engine.replay = None
        engine.call_llm = lambda *a, **k: None  # S1 (on by default since S4) asks the model per group: no reply here
        for q in ("BVP 額定電流多少?", "額定電流多少?"):
            with patch.dict(os.environ, {}, clear=False):
                os.environ.pop("DEXRAG_REASON", None)
                with patch("demo.server.time.perf_counter", return_value=0):
                    expected = engine._ask_fact(q)
                    got = engine.ask(q, mode="general")  # Flow-1: no mode = the flow controller
            self.assertEqual(got, expected)


class Flow1Item17Test(unittest.TestCase):
    """Flow-1 step 2 item 17: decision 25 (revision filter and notes) and one hand-off wording on the further steps."""
    # g4d-011 (step 1, think:reasoning), stored claims 1 and 4: the same Modbus 03h limit from both editions
    NEWER = {"text": "Modbus function 03h: Read from holding registers (1 to 16).[中英版不一致：zh p5, 8 = up to 32；en p4, 7 = up to 16] No",
             "quote": "| 03h | Read from holding registers (1 to 16).[中英版不一致：zh p5, 8 = up to 32；en p4, 7 = up to 16] | No |",
             "doc_id": "bvp-com-en", "pages": [4, 4], "cite": ["bvp-com-en", 4, 4]}
    OLDER = {"text": "Modbus function 03h: 讀取器存器資料(最多 32 筆[中英版不一致：zh p5, 8 = up to 32；en p4, 7 = up to 16]) X",
             "quote": "| 03h | 讀取器存器資料(最多 32 筆[中英版不一致：zh p5, 8 = up to 32；en p4, 7 = up to 16]) | X |",
             "doc_id": "bvp-com-zh", "pages": [5, 5], "cite": ["bvp-com-zh", 5, 5]}
    SURVIVING = "Note: the Chinese edition gives up to 32（manual p） here, unlike the English edition; the manuals do not say which one applies."
    # rd-011 (step 1, think:reasoning): dev-um-zh is the older edition, its row carries a 中英版不一致 note
    RD011 = [{"text": "若要讓輸入功能僅影響軸 1，需將功能值加上 100。", "doc_id": "dev-um-zh", "pages": [12, 12],
              "quote": "功能值+100：僅影響軸1。", "cite": ["dev-um-zh", 12, 12]},
             {"text": "若要讓輸入功能僅影響軸 2，需將功能值加上 200。", "doc_id": "dev-um-zh", "pages": [12, 12],
              "quote": "功能值+200：僅影響軸2。", "cite": ["dev-um-zh", 12, 12]}]
    OLDER_NOTE = {"zh": "注意：此手冊另有英文版，此處內容可能不同，請一併查看。",
                  "ev": "注意：此手冊另有中文版，此處內容可能不同，請一併查看。"}

    def test_reasoning_drops_superseded_claim_and_advice_resting_on_it(self):
        obj = {"facts": [], "calc": None, "advice": [
            {"text": "Check that each read request asks for no more registers than the manual allows.",
             "premises": ["fact:2"], "product": "bvp", "conditions": "Modbus master", "kind": "check_item"},
            {"text": "Check the register count of each read request.",
             "premises": ["fact:1"], "product": "bvp", "conditions": "Modbus master", "kind": "check_item"}]}
        source = [dict(self.NEWER, revision_notices=[{"text": "x", "doc": "bvp-com-en", "old": "y"}]), dict(self.OLDER)]
        with patch.object(reason, "evidence", return_value=[]), patch.object(mvp4, "where", return_value="manual p"):
            got = reason.reasoning("Which Modbus function codes does the BVP support?",
                                   FakeLLM(obj, {"verdict": "yes"}), [], ["bvp"], verified_claims=source)
        self.assertEqual(got["status"], "answer")
        self.assertNotIn("最多 32 筆", got["reply"])
        self.assertNotIn("[2]", got["reply"])
        self.assertEqual(got["reply"].count(self.SURVIVING), 1)
        self.assertIn("No（manual p）\n" + self.SURVIVING + "\nx", got["reply"])  # the fact claim's stored notice too
        self.assertEqual([c["doc_id"] for c in got["claims"]], ["bvp-com-en"])
        self.assertEqual([d["reason"] for d in got["dropped"]][:1], ["superseded by kept winning-revision claim"])
        self.assertEqual([(d["status"], d["reason"]) for d in got["advice_decisions"]],
                         [("dropped", "premise superseded by the newer revision"), ("kept", "premise verified")])
        self.assertEqual([a["premises"] for a in got["advice"]], [[1]])
        self.assertEqual(len(source[0]["revision_notices"]), 1)  # the fact reply's own claim is not changed

    def test_reasoning_prints_claim_notes_once(self):
        obj = {"facts": [], "advice": [], "calc": None}
        with patch.object(reason, "evidence", return_value=[]), patch.object(mvp4, "where", return_value="手冊 p12"), \
                patch.object(mvp4, "no_conflict", return_value=False):  # how a note is printed, not which notes the corpus keeps
            got = reason.reasoning("DEV 的輸入功能怎麼只影響軸 1？", FakeLLM(obj), [], ["dev"], verified_claims=self.RD011)
        self.assertIn("[1] " + self.RD011[0]["text"] + "（手冊 p12）\n" + self.OLDER_NOTE["zh"] + "\n[2] ", got["reply"])
        self.assertEqual(got["reply"].count(self.OLDER_NOTE["zh"]), 1)

    def selection_rows(self, *specs):
        rows = []
        for model, value, doc, quote in specs:
            rows += [{"kind": "universe", "product": "ev", "model": model},
                     {"kind": "spec", "product": "ev", "model": model, "field": "supply_voltage", "min": float(value),
                      "max": float(value), "value": f"{value} V", "doc_id": doc, "page": 1, "quote": quote}]
        return rows

    def test_selection_prints_claim_notes(self):
        # rd-029 (step 1, think:selection): EVDR-N045CQE 48 V from ev-ss-en, the older edition of the EV datasheet
        rows = self.selection_rows(("EVDR-N045CQE", "48", "ev-ss-en", "| EVDR-N045CQE<br>EVER-N045CQE | 48 VDC | 750 W"),
                                   ("EVDR-K045CQE", "24", "ev-ss-en", "| EVDR-K045CQE | 24 VDC |"))
        p = {"field": "supply_voltage", "lo": 48.0, "hi": 48.0, "mode": "contains"}
        with patch.object(reason, "selection_params", return_value=p), patch.object(mvp4, "where", return_value="手冊 p1"), \
                patch.object(mvp4, "no_conflict", return_value=False):
            got = reason.selection("哪款 EV 驅動器支援 48V 供電？", FakeLLM({"verdict": "yes"}), [], rows)
        self.assertEqual(got["status"], "answer")
        self.assertIn("EVDR-N045CQE：48 V（手冊 p1）\n" + self.OLDER_NOTE["ev"] + "\n不符合條件的已列型號：EVDR-K045CQE",
                      got["reply"])

    def test_one_handoff_wording(self):
        self.assertEqual(reason.handoff("BVP 為什麼停機？"), mvp4.ABSTAIN["zh"])
        self.assertEqual(reason.handoff("Why is the BVP stopped?"), mvp4.ABSTAIN["en"])
        self.assertFalse(hasattr(reason, "HANDOFF"))
        with patch.object(reason, "evidence", return_value=[]):
            got = reason.reasoning("BVP 為什麼停機？", FakeLLM({"facts": [], "advice": [], "calc": None}), [], ["bvp"])
        self.assertEqual((got["status"], got["reply"]), ("abstain", mvp4.ABSTAIN["zh"]))



class SingleSpecConditionTest(unittest.TestCase):
    """One interface, feedback, supply-voltage or phase condition, parsed and matched by spec_v3.value_tags (real table)."""
    yes = staticmethod(lambda messages, schema: json.dumps({"verdict": "yes"}))
    route_fact = staticmethod(lambda messages, schema: json.dumps({"route": "fact"}))

    def ask(self, question, products):
        got = reason.selection(question, self.yes, products)
        self.assertEqual(got["status"], "answer", got)
        return got, {c["text"].split("：", 1)[0] for c in got["claims"]}

    def test_interfaces(self):
        for q in ("OMS2 哪個支援 CANBUS？", "Which OMS2 model supports CAN bus?"):
            got, models = self.ask(q, ["oms2"])
            self.assertEqual(models, {"OMS2C-N015RE", "OMS2C-N030RE"}, q)
            self.assertEqual(set(got["coverage"]["unlisted"]), {"OMS2E-N015RE", "OMS2E-N030RE"}, q)
        for q in ("M1 哪個支援 CAN BUS？", "Which M1 model supports CANopen?"):
            got, models = self.ask(q, ["m1"])
            self.assertEqual(models, {"M1C-N016RE"}, q)
            self.assertEqual(got["coverage"]["unlisted"], ["M1E-N016RE"], q)
        got, _ = self.ask("M1 哪個支援 CAN BUS？", ["m1"])
        self.assertIn("規格表沒有比對到下列型號支援 CAN BUS：M1E-N016RE", got["reply"])
        self.assertNotIn("手冊未列", got["reply"])
        self.assertNotIn("不符合", got["reply"])
        self.assertNotIn("沒有符合", got["reply"])
        for q in ("M1 哪個支援 EtherCAT？", "Which M1 model supports EtherCat?", "M1 哪款有 ECAT？"):
            got, models = self.ask(q, ["m1"])
            self.assertEqual(models, {"M1E-N016RE"}, q)
            self.assertEqual(got["coverage"]["unlisted"], ["M1C-N016RE"], q)
        for q in ("M1 哪個支援 RS-485？", "Which M1 supports RS485?"):
            self.assertEqual(self.ask(q, ["m1"])[1], {"M1C-N016RE"}, q)
        # The cited row states the asked port: BVPC's first interface row is RS232.
        got, _ = self.ask("BVP 哪款支援 CANopen？", ["bvp"])
        self.assertTrue(all("CAN BUS" in c["text"] for c in got["claims"]), got["claims"])

    def test_interface_words_need_a_support_question(self):
        self.assertEqual(reason.selection_params("Which M1 can run EtherCAT?", None)["tags"], ["EtherCAT"])
        self.assertNotIn("tags", reason.selection_params("Can the DEV take 48V?", None))
        for q in ("驅動器的 CAN ID 要怎麼設定？", "Which pin gets CANH on the OMS2 CAN connector?", "RS485 支援哪些通訊模式？",
                  "CANopen 主站送 SDO 封包要用哪個 ID？"):
            self.assertEqual(reason.route(q, self.route_fact), ("fact", False), q)
        # Reviewer 2026-11-24: protocol details, part voltages and two-port questions are not one table condition.
        for q in ("OMS2 是否支援 CANopen 的 0x6040 物件？", "DEV 有沒有支援 CANopen 的 SDO？", "M1 能不能用 EtherCAT 的 CSP 模式？",
                  "M1 的 DI 可以接 24V 嗎？", "Can the M1 digital input take 24V?", "DEV 的煞車可以接 24V 嗎？",
                  "OMS2 的編碼器可以接 5V 嗎？", "How long can the DEV run at 48V?",
                  "DEV 哪款同時支援 RS485 和 CAN BUS？", "Which DEV supports both RS485 and CAN bus?"):
            self.assertEqual(reason.route(q, self.route_fact), ("fact", False), q)
        self.assertIsNone(reason.selection_params("M1 哪個同時支援 RS485 和 CAN BUS？", None))
        # DEV's "RS485 or CAN BUS* (擇一使用)" cell is a choice: its RS485 row must not carry CAN.
        dev_rs485 = next(r for r in spec_v3.load() if r.get("field") == "interfaces" and r["product"] == "DEV"
                         and r["value"].startswith("RS485"))
        self.assertEqual(spec_v3.record_tags(dev_rs485), {"RS485", "Modbus"})
        for q in ("哪些型號是 EtherCAT 版？", "Which models are CANopen?"):
            self.assertEqual(reason.route(q, self.route_fact), ("selection", False), q)

    def test_feedback(self):
        for q in ("M1 哪個支援絕對型編碼器？", "Which M1 supports an absolute encoder?"):
            got, models = self.ask(q, ["m1"])
            self.assertEqual(models, {"M1E-N016RE"}, q)
            self.assertEqual(got["coverage"]["unlisted"], ["M1C-N016RE"], q)
        self.assertEqual(reason.selection_params("M1 哪個支援絕對型編碼器？", None)["value"], "絕對型編碼器")
        for q in ("EV 哪款支援霍爾？", "Which EV models support Hall sensors?"):
            self.assertEqual(self.ask(q, ["ev"])[1], {"EVDR-K045CQ", "EVDR-N045CQ"}, q)
        for q in ("EV 哪款支援增量型編碼器？", "Which EV model supports an incremental encoder?"):
            self.assertEqual(self.ask(q, ["ev"])[1], {"EVDR-K045CQE", "EVDR-N045CQE"}, q)

    def test_supply_voltage_in_range(self):
        for q, line in (("DEV 能不能接 48V？", "所問的 48 V 在下列型號的供電範圍內"),
                        ("Can the DEV take 48V?", "48 V is within the supply range")):
            self.assertEqual(reason.route(q, self.route_fact), ("selection", False), q)
            got, models = self.ask(q, ["dev"])
            self.assertEqual(models, {"DEV□-F050CE"}, q)
            self.assertIn(line, got["reply"])
            self.assertIn("24VDC ~ 70VDC", got["claims"][0]["text"])
        got, models = self.ask("DEV 24V 可以嗎？", ["dev"])
        self.assertEqual(models, {"DEV□-F050CE"})
        got, _ = self.ask("DEV 能不能接 80V？", ["dev"])
        self.assertIn("規格表沒有比對到符合條件的型號；最接近條件的已列型號為 DEV□-F050CE", got["reply"])

    def test_supply_ac_dc_mismatch(self):
        for q, line in (("DEV 能接 220VAC 嗎？", "DEV□-F050CE 不符合：手冊列為 DC 供電"),
                        ("Can the DEV run on 220 VAC?", "the manual lists DC supply")):
            got, models = self.ask(q, ["dev"])
            self.assertEqual(models, set(), q)
            self.assertIn(line, got["reply"])
            self.assertNotIn("最接近", got["reply"])
        got, _ = self.ask("AFS 能接 48VDC 嗎？", ["afs"])
        self.assertIn("不符合：手冊列為 AC 供電", got["reply"])
        self.assertIn("所問的是 DC", got["reply"])

    def test_supply_unit_in_its_own_cell(self):
        # A spec row whose unit sits in a cell of its own ("| Rated supply voltage | VDC | 24 ~ 48 |"): the unit cell states DC.
        rec = next(r for r in spec_v3.load() if r.get("field") == "supply_voltage" and r["product"] == "rms1")
        self.assertEqual(spec_v3.record_tags(rec), {"DC"})
        got, models = self.ask("RMS1 能不能接 24VDC？", ["rms1"])
        self.assertEqual(models, {"RMS1E-N012RE"})
        self.assertTrue(got["coverage"]["complete"], got["coverage"])
        got, _ = self.ask("RMS1 能接 220VAC 嗎？", ["rms1"])
        self.assertIn("不符合：手冊列為 DC 供電", got["reply"])

    def test_phase(self):
        for q in ("AFS 哪款支援三相電源？", "Which AFS supports three-phase power?"):
            got, models = self.ask(q, ["afs"])
            self.assertEqual(got["coverage"]["candidate_n"], 6, q)
            self.assertTrue(models and all(m.startswith("AFSDR-") for m in models), q)
            self.assertIn("3PH", reason.selection_params(q, None)["tags"])
        for q in ("DEV 可以接單相電嗎？", "Can the DEV run on single-phase power?"):
            self.assertEqual(reason.route(q, self.route_fact), ("selection", False), q)
            got, models = self.ask(q, ["dev"])
            self.assertEqual(models, set(), q)
            self.assertRegex(got["reply"], r"DC 供電|DC supply")



class Select2Test(unittest.TestCase):
    """Select-2 (reviews/2026-11-24-fable-plan-to-1127.md B): every condition read and intersected, or a hand-off."""
    yes = staticmethod(lambda messages, schema: json.dumps({"verdict": "yes"}))

    def models(self, got):
        return {c["text"].split("：", 1)[0] for c in got["claims"]}

    def test_conditions_read_clause_by_clause(self):
        got = reason.selection_conditions("48V 直流、額定電流 20 A 以上的驅動器有哪些？")
        self.assertEqual([(c["field"], c["mode"]) for c in got["conds"]],
                         [("supply_voltage", "contains"), ("rated_current", "at_least")])
        self.assertEqual(got["unparsed"], [])
        got = reason.selection_conditions("哪些驅動器有 EMI 版本而且是 48V 直流？")  # Select-3: STO is a field now
        self.assertEqual(got["unparsed"], ["EMI"])  # no table field: never answered on the 48V part alone
        self.assertIsNone(reason.selection_conditions("CAN ID 要怎麼設定？"))

    def test_unparsed_condition_is_a_final_hand_off(self):
        got = reason.selection("哪些驅動器有 EMI 版本而且是 48V 直流？", self.yes, [])
        self.assertEqual(got["status"], "abstain")
        self.assertTrue(got["final"])
        self.assertIn("規格表沒有比對到「EMI」這個條件", got["reply"])
        self.assertIn("請轉給工程部確認", got["reply"])
        self.assertEqual(got["claims"], [])

    def test_intersection_lists_only_models_meeting_every_condition(self):
        got = reason.selection("48V 直流、額定電流 20 A 以上的驅動器有哪些？", self.yes, [])
        self.assertEqual(got["status"], "answer")
        for c in got["claims"]:
            model = c["text"].split("：", 1)[0]
            self.assertEqual(sum(x["text"].startswith(model + "：") for x in got["claims"]), 2, model)
        self.assertNotIn("M1C-N016RE", self.models(got))  # 16 A rated

    def test_negation(self):
        self.assertEqual(reason.selection_conditions("48V 直流、不需要 STO 的驅動器有哪些？")["unparsed"], [])
        ex = reason.selection_conditions("Which drives take 48 VDC and have no Hall sensor?")["exclude"]
        self.assertEqual([(e["field"], e["tags"]) for e in ex], [("feedback", ["HALL"])])
        cooled = reason.selection("額定電流 30 A 以上的驅動器有哪些？", self.yes, [])
        uncooled = reason.selection("額定電流 30 A 以上、不能加散熱的驅動器有哪些？", self.yes, [])
        self.assertIn("OMS2C-N030RE", self.models(cooled))
        self.assertNotIn("OMS2C-N030RE", self.models(uncooled))
        self.assertIn("OMS2C-N030RE", {m for _, m in uncooled["coverage"]["missing"]})  # not judged, not failed

    def test_conditional_rating_states_its_condition(self):
        got = reason.selection("額定電流 30 A 以上的驅動器有哪些？", self.yes, [])
        self.assertRegex(got["reply"], r"OMS2C-N030RE：30A \(with extra cooling\)")

    def test_rating_inside_a_range(self):
        got = reason.selection("額定電流在 10 A 到 16 A 之間的驅動器有哪些？", self.yes, [])
        self.assertEqual(got["selection"]["mode"], "between")
        self.assertIn("M1C-N016RE", self.models(got))
        self.assertNotIn("BVPC-F190CE", self.models(got))
        self.assertIn("共有 6 款符合", got["reply"])

    def test_full_model_names_are_not_attribute_words(self):
        # 「F190CE」 ends in CE: not the CE mark (review 2026-11-24)
        q = "BVPC-F190CE 和 M1C-N016RE 哪個型號支援 24V？"
        self.assertEqual(reason.selection_conditions(q)["unparsed"], [])
        got = reason.selection(q, self.yes, ["bvp", "m1"])
        self.assertEqual(got["status"], "answer")
        self.assertEqual(self.models(got), {"BVPC-F190CE", "M1C-N016RE"})

    def test_a_manual_scope_question_is_not_a_selection(self):
        # dp-001 type: what a protocol manual covers is a fact question, not a list of CAN models
        for q in ("Dexmart 的 CANopen 說明手冊支援哪些產品系列？", "CANopen 手冊涵蓋哪些系列？"):
            self.assertIsNone(reason.selection_conditions(q), q)
            got = reason.selection(q, self.yes, ["canopen"])
            self.assertEqual(got["status"], "abstain", q)
            self.assertFalse(got.get("final"), q)
            self.assertEqual(got["claims"], [], q)

    def test_ask_live_keeps_the_final_hand_off(self):
        class Engine:
            lock = threading.Lock()
            model_name = "fake"
            llm_url = llm_model = "unused"
            titles = {}
            def retrieve_chunks(self, question): return ["m1"], [], []
            def _ask_fact(self, question, retrieved=None):
                return {"status": "answer", "reply": "fact reply", "claims": [{"text": "t", "quote": "q",
                                                                               "doc_id": "m1-ss", "pages": [1, 1]}]}
        # Select-3: STO is a table field now; EMI (an EMI version) is still a condition the table cannot check
        question = "M1 哪些型號有 EMI 版本而且是 48V 直流？"
        with patch.object(reason, "route", return_value=("selection", False)):
            got = reason.ask_live(Engine(), question)
        self.assertEqual(got["status"], "abstain")
        self.assertIn("規格表沒有比對到「EMI」", got["reply"])
        self.assertNotIn("fact reply", got["reply"])


class Select3Test(unittest.TestCase):
    """Select-3: a selection request never ends in the product ask-back; new spec-table attributes, unknown stays unknown."""
    yes = staticmethod(lambda messages, schema: json.dumps({"verdict": "yes"}))
    no = staticmethod(lambda messages, schema: json.dumps({"verdict": "no"}))

    def models(self, got):
        return {c["text"].split("：", 1)[0] for c in got["claims"]}

    def test_selection_request(self):
        for q in ("我需要中空環形的驅動器，讓線材可以從中間穿過，有哪一款？", "Which of your drives support PROFINET?",
                  "需要能做位置控制的驅動器，有哪些型號？", "AC 供電，想用外部電位器來做轉矩限制，有哪些型號？",
                  "電源是 48V 直流，有哪些驅動器可以用？"):
            self.assertTrue(reason.selection_request(q), q)
        for q in ("CANopen 手冊支援哪些系列？", "峰值電流能到多少？", "哪款比較好？", "M1 哪些型號會出現低電壓警報？",
                  "在 OMS2 關節伺服驅動器產品系列中，上位控制系統欲透過 EtherCAT (CiA402) 進行 CSP 與 PP 運動控制，"
                  "手冊規定應選用哪一類型的型號機種？"):  # g4d-020 (dev): outside Select-2's parse gate, kept out
            self.assertFalse(reason.selection_request(q), q)

    def test_a_selection_request_the_table_cannot_answer_is_a_final_hand_off(self):
        got = reason.selection("哪些驅動器可以接 SSI 輔助編碼器？", self.yes, [])
        self.assertTrue(got["final"])
        self.assertIn("規格表沒有比對到「SSI」", got["reply"])
        got = reason.selection("Which of your drives support PROFINET?", self.yes, [])
        self.assertTrue(got["final"])
        # the table matched models but the model rejected every cited row: a hand-off, not the fact route's ask-back
        got = reason.selection("電源是 48V 直流，有哪些驅動器可以用？", self.no, [])
        self.assertEqual((got["status"], got["final"], got["claims"]), ("abstain", True, []))
        self.assertIn("引文確認沒有通過", got["reply"])
        # a fact question the controller sends to selection keeps the non-final abstain (the fact reply stands)
        self.assertFalse(reason.selection("峰值電流能到多少？", self.yes, []).get("final"))

    def test_new_attributes_list_only_printed_yes(self):
        got = reason.selection("需要能做位置控制的驅動器，有哪些型號？", self.yes, [])
        self.assertEqual(got["status"], "answer")
        fails = next(line for line in got["reply"].splitlines() if line.startswith("不符合條件的已列型號"))
        self.assertIn("AFSDR-U400RQ", fails)  # printed X
        self.assertNotIn("AFSDR-U500RA", fails)  # X on p1, "Simple Position Control" on p2: not judged
        self.assertNotIn("共有", got["reply"])  # EV standard models and LC1 are unknown: no total
        got = reason.selection("48V 直流、要有 STO，外形最長邊不能超過 10 公分，有哪些型號？", self.yes, [])
        self.assertTrue(self.models(got) <= {"M1C-N016RE", "M1E-N016RE", "OMS1C-N010RE", "OMS2C-N015RE",
                                             "OMS2E-N015RE", "OMS2C-N030RE", "OMS2E-N030RE", "RMS1E-N012RE"})
        self.assertIn({"field": "size_mm", "lo": None, "hi": 100.0, "mode": "at_most"},
                      reason.selection_conditions("外形最長邊不能超過 10 公分的驅動器有哪些？")["conds"])
        got = reason.selection("AC 電源，要在 50 r/min 的低速下做速度控制，哪些型號的轉速範圍有涵蓋？", self.yes, [])
        self.assertEqual(self.models(got), {"AFSDR-U1K0RAE"})
        self.assertIn("Encoder: 10 ~ 3500 r/min", got["reply"])

    def test_an_exclusion_nobody_prints_says_nothing_about_the_others(self):
        got = reason.selection("24V 直流、連續電流 20 A 以上，但不要雙驅（一台帶兩軸）的機型，有哪些？", self.yes, [])
        self.assertEqual(self.models(got), set())
        self.assertIn("規格表無法確認任何型號符合全部條件", got["reply"])
        self.assertNotIn("沒有比對到符合", got["reply"])

    def test_flow_does_not_ask_for_the_product_on_a_selection_request(self):
        fact = {"status": "clarify", "reply": "請問您使用的是哪一個產品型號（例如 BVP、DEV、EV、M1、OMS、PJI）？", "claims": []}

        class Engine:
            lock = threading.RLock()
            model_name = llm_url = llm_model = "fake"
            titles = {}
            def retrieve_chunks(self, question): return [], [], []  # no rule router: products from the question only
            def _ask_fact(self, question, retrieved=None): return dict(fact)
        import flow
        for verdict, status in (("no", "abstain"), ("yes", "answer")):
            with patch.object(reason, "endpoint_llm", lambda m, s, *a, **k: json.dumps({"verdict": verdict})):
                got = flow.ask(Engine(), "工廠現場只有 AC 220V 市電，想直接接驅動器，有哪些型號可以選？", fact=dict(fact),
                               ctl={"next": "selection", "reason": "selection needs no product"})
            self.assertEqual(got["status"], status, verdict)
            self.assertNotIn("fact reply kept", got["flow"]["reason"])
        with patch.object(reason, "endpoint_llm", lambda m, s, *a, **k: json.dumps({"verdict": "no"})):
            got = flow.ask(Engine(), "峰值電流能到多少？", fact=dict(fact), ctl={"next": "selection", "reason": "x"})
        self.assertEqual(got["status"], "clarify")  # not a selection request: the fact route's ask-back stands

    def test_an_attribute_input_voltage_is_not_the_supply(self):
        # Select-3 review: the STO input voltage is not the drive's supply voltage; the table holds no STO voltage
        for q, value in (("哪個型號的 STO 是 5~30VDC？", "5~30VDC"), ("哪些型號的 STO 輸入可以用 24V？", "24V")):
            got = reason.selection_conditions(q)
            self.assertEqual([c["field"] for c in got["conds"]], ["sto"], q)
            self.assertEqual(got["unparsed"], [value], q)
            got = reason.selection(q, self.yes, [])
            self.assertEqual((got["status"], got["final"], got["claims"]), ("abstain", True, []), q)
            self.assertIn(f"規格表沒有比對到「{value}」", got["reply"])
        # a supply voltage in its own clause is still the supply
        self.assertEqual([c["field"] for c in reason.selection_conditions("48V 直流、要有 STO 的型號有哪些？")["conds"]],
                         ["supply_voltage", "sto"])

    def test_question_phrases_and_one_dimension_are_not_conditions(self):
        got = reason.selection_conditions("BVP 驅動器的 STO 要怎麼接線？哪個型號有這個端子？")
        self.assertEqual(([c["field"] for c in got["conds"]], got["unparsed"]), (["sto"], []))
        got = reason.selection_conditions("尺寸方面寬度不超過 80 mm 的型號？")
        self.assertFalse(got and any(c["field"] == "size_mm" for c in got["conds"]))

    def test_flow_keeps_a_fact_answer_over_a_selection_hand_off(self):
        # Select-3 review (a), (b): a fact answer with a citation, the controller picks selection
        fact = {"status": "answer", "reply": "OMS2C-N030RE 的額定電流是 30 A。（OMS2 規格書，第 2 頁）",
                "claims": [{"text": "OMS2C-N030RE：30 A"}]}

        class Engine:
            lock = threading.RLock()
            model_name = llm_url = llm_model = "fake"
            titles = {}
            def retrieve_chunks(self, question): return [], [], []
            def _ask_fact(self, question, retrieved=None): return dict(fact)
        import flow
        for q in ("BVP 驅動器的 STO 要怎麼接線？哪個型號有這個端子？", "OMS2 哪個型號的額定電流是 30A？",
                  "哪個型號的 STO 是 5~30VDC？"):
            with patch.object(reason, "endpoint_llm", lambda m, s, *a, **k: json.dumps({"verdict": "no"})):
                got = flow.ask(Engine(), q, fact=dict(fact), ctl={"next": "selection", "reason": "x"})
            self.assertEqual((got["status"], got["reply"]), ("answer", fact["reply"]), q)
            self.assertIn("fact reply kept", got["flow"]["reason"])


if __name__ == "__main__":
    unittest.main()
