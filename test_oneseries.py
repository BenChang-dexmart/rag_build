"""W2 (DEXRAG_ONESERIES; docs/briefs/2026-12-15/fable-gate3-pivot.md 三 W2, operator 2026-12-15), CPU, no model: a
question naming no product whose keys only one product family's manuals print is answered from that family, the reply
saying so; anything else takes the path before W2. On unless DEXRAG_ONESERIES is set to something else than 1 (the
shipped default since Gate-4 prep, 2026-12-16); DEXRAG_ONESERIES=0 is the path before W2."""
from __future__ import annotations

import json
import os
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("DEXRAG_MVP", "3")

import infer_scope  # noqa: E402
import mvp4  # noqa: E402
import retrieve  # noqa: E402
from demo import server  # noqa: E402

ROOT = Path(__file__).resolve().parent
CHUNKS = [json.loads(x) for x in (ROOT / "index_mvp3" / "chunks.jsonl").read_text("utf-8").splitlines()]
ROW = "| 3304h | 3314h | 05 | 報警履歷 5 | 顯示報警履歷近期 2~10 筆。 |"
DEV = next(c for c in CHUNKS if c["doc_id"] == "dev-com-zh" and "| 3304h | 3314h |" in c["text"])
Q = "寄存器 3314h 這個是做什麼用的？"


class OneSeries(unittest.TestCase):
    def test_lookup_over_the_whole_corpus(self):
        cases = {Q: "dev", "What is register 0x3314?": "dev", "What does register 080Ah do?": "ev",
                 "參數 02-27 是什麼？": None,  # BVP row, and DEV / LC1 print 02-20 ~ 02-32 Reserved
                 "參數 06-10 是什麼？": None,  # several families
                 "6096h 是什麼？": None,  # CANopen / CiA 402 manuals
                 "100Ch 的參考值？": None,  # the shared CANopen manual alone: a protocol manual, not one series
                 "60A4h 是什麼？": None,  # printed nowhere
                 "3314h 和 080Ah 各是什麼？": None,  # keys of two families
                 "報警履歷是什麼？": None,  # no key
                 "馬達運轉 410h 後有異音": None,  # 0410h is DEV-only, but a 3-digit h form may be hours (review)
                 "寄存器 0410h 是什麼？": "dev"}
        for q, want in cases.items():
            self.assertEqual(infer_scope.one_series(q, CHUNKS), want, q)

    def test_lead_names_the_series_and_the_key_in_the_reply_language(self):
        self.assertIn("只有 DEV 系列的手冊有 3314h", infer_scope.one_series_lead("dev", Q, "zh"))
        self.assertIn("only the EV series manuals list 080Ah", infer_scope.one_series_lead("ev", "register 080Ah?", "en"))


def engine(raw: str, calls: list) -> server.DemoEngine:
    e = server.DemoEngine.__new__(server.DemoEngine)
    e.lock, e.titles, e.replay, e.llm_model, e.model_name = threading.Lock(), {}, None, "m", "m"
    e.rule, e.chunks = retrieve.Analyzer(retrieve.DEFAULT), CHUNKS
    e.retrieve_chunks = lambda q: ([], [], [])

    def for_products(q, products):
        calls.append(products)
        return products, [DEV["chunk_id"]], [DEV]
    e.retrieve_chunks_for_products = for_products
    e.call_llm = lambda q, messages, schema=None, max_tokens=None: raw
    return e


RAW = json.dumps({"status": "answer", "answer_type": "concise",
                  "claims": [{"text": "3314h 是報警履歷 5。", "passage": 1, "quote": ROW}]}, ensure_ascii=False)
NO_INFER = {"scope": None, "families": [], "gate": "weak_evidence", "passages": [], "searched": []}


class Switch(unittest.TestCase):
    def test_on_by_default_and_with_1(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DEXRAG_ONESERIES", None)
            self.assertTrue(infer_scope.one_series_on())
        with patch.dict(os.environ, {"DEXRAG_ONESERIES": "1"}):
            self.assertTrue(infer_scope.one_series_on())

    def test_0_restores_the_path_before_w2(self):
        with patch.dict(os.environ, {"DEXRAG_ONESERIES": "0"}):
            self.assertFalse(infer_scope.one_series_on())

    def test_unset_routes_as_1(self):
        for env in ({}, {"DEXRAG_ONESERIES": "1"}):
            calls = []
            with patch.dict(os.environ, env | {"DEXRAG_S1": "0"}), \
                    patch.object(infer_scope, "infer", side_effect=AssertionError("infer must not run")):
                if not env:
                    os.environ.pop("DEXRAG_ONESERIES", None)
                got = engine(RAW, calls)._ask_fact(Q)
            self.assertEqual(calls, [["dev"]], env)
            self.assertEqual(got["trace"]["gate"], "one_series", env)

    def test_the_service_pins_the_switch_absent(self):
        from deploy.config import ENGINE_ENV_ABSENT, T48
        self.assertIn("DEXRAG_ONESERIES", ENGINE_ENV_ABSENT)
        self.assertIsNone(T48["env"]["DEXRAG_ONESERIES"])


class Route(unittest.TestCase):
    def test_on_routes_to_the_one_family_with_rows_and_the_lead(self):
        calls = []
        with patch.dict(os.environ, {"DEXRAG_ONESERIES": "1", "DEXRAG_ROWPRINT": "1"}), \
                patch.object(infer_scope, "infer", side_effect=AssertionError("infer must not run")):
            got = engine(RAW, calls)._ask_fact(Q)
        self.assertEqual(calls, [["dev"]])
        self.assertEqual(got["status"], "answer")
        self.assertTrue(got["reply"].startswith(infer_scope.one_series_lead("dev", Q, "zh") + "\n"))
        self.assertEqual(got["trace"]["gate"], "one_series")
        self.assertEqual(got["state"]["candidates"], ["dev"])
        self.assertTrue(got["claims"][0].get("row"))  # W1 applies as on the named-product path
        self.assertNotIn("3314h 是報警履歷 5。", got["reply"])

    def test_no_answer_in_the_family_is_the_ask_back_as_before(self):
        raw = json.dumps({"status": "insufficient", "claims": [], "answer_type": "concise"})
        with patch.dict(os.environ, {"DEXRAG_ONESERIES": "1"}):
            got = engine(raw, [])._ask_fact(Q)
        self.assertEqual(got["reply"], mvp4.answer({"id": "live", "question": Q}, None, None)["reply"])

    def test_off_is_the_path_before_w2(self):
        calls = []
        with patch.dict(os.environ, {"DEXRAG_ONESERIES": "0", "DEXRAG_S1": "0"}), \
                patch.object(infer_scope, "infer", return_value=NO_INFER) as inf:
            got = engine(RAW, calls)._ask_fact(Q)
        self.assertEqual(inf.call_count, 1)
        self.assertEqual(calls, [])
        self.assertEqual(got["trace"]["gate"], "weak_evidence")

    def test_on_but_two_families_is_the_path_before_w2(self):
        with patch.dict(os.environ, {"DEXRAG_ONESERIES": "1", "DEXRAG_S1": "0"}), \
                patch.object(infer_scope, "infer", return_value=NO_INFER) as inf:
            got = engine(RAW, [])._ask_fact("參數 06-10 是什麼？")
        self.assertEqual(inf.call_count, 1)
        self.assertEqual(got["trace"]["gate"], "weak_evidence")


if __name__ == "__main__":
    unittest.main()
