"""Answer-1 (spec_answer1 2026-11-23), CPU, no model: A1 series-prefix aliases, A2 Latin/CJK spacing, A3 the scope
of a question that names no product, A4 the fact reply's internal trace. The LLM is a fake; mvp4.answer runs for real."""
from __future__ import annotations

import json
import os
import re
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("DEXRAG_MVP", "3")

import mvp4  # noqa: E402
import retrieve  # noqa: E402
from demo.server import DemoEngine  # noqa: E402

ROOT = Path(__file__).resolve().parent
CHUNKS = {c["chunk_id"]: c for c in map(json.loads, (ROOT / "index_mvp3" / "chunks.jsonl").read_text("utf-8").splitlines())}
RULE = retrieve.Analyzer(retrieve.DEFAULT)  # as DemoEngine.rule


def chunk(doc: str, text: str) -> dict:
    return next(c for c in CHUNKS.values() if c["doc_id"] == doc and text in c["text"])


SYNC = chunk("canopen-zh", "Sync 同步報文")
OMS2 = chunk("oms2-ss", "Rated supply voltage")
OMS2_B = next(c for c in CHUNKS.values() if c["doc_id"] == "oms2-ss" and c is not OMS2 and c["pages"] != [1, 1])
EV = [c for c in CHUNKS.values() if c["doc_id"].startswith("ev-ss")][:2]
CIA = [c for c in CHUNKS.values() if c["doc_id"] == "cia402"][:2]
SYNC_CLAIM = {"text": "Sync 同步報文的 COB-ID 為 080h。", "quote": "| 080h | CiA301 | Sync 同步報文 | Yes |"}
OMS2_CLAIM = {"text": "額定供電電壓為 24 ~ 48 VDC。", "quote": "| Rated supply voltage | VDC | 24 ~ 48 | 24 ~ 48 |"}


def engine(passages: list[dict], llm: str | None, calls: list | None = None):
    e = DemoEngine.__new__(DemoEngine)
    e.lock, e.rule, e.titles, e.replay, e.llm_model, e.model_name = threading.Lock(), RULE, {}, None, "m", "m"
    e.retrieve_chunks = lambda q: (RULE.route(q), [], passages) if RULE.route(q) else ([], [], [])
    e.retrieve_chunks_for_products = lambda q, products: (products, [p["chunk_id"] for p in passages], passages)

    def call_llm(q, messages):
        (calls if calls is not None else []).append(messages)
        return llm
    e.call_llm = call_llm
    return e


def llm_answer(claim: dict, passage_no: int) -> str:
    return json.dumps({"status": "answer", "answer_type": "concise", "claims": [claim | {"passage": passage_no}]},
                      ensure_ascii=False)


class A1Aliases(unittest.TestCase):
    def test_series_prefixes_route_to_their_product(self):
        for q, want in [("OMS2C 的額定電流是多少？", ["oms2"]), ("OMS2E 支援 EtherCAT 嗎？", ["oms2"]),
                        ("RMS1E 的工作溫度？", ["rms1"]), ("M1E 用什麼編碼器？", ["m1"]), ("OMJ1E 的峰值電流？", ["omj1e"]),
                        ("What is the peak current of OMS1C?", ["oms1"]), ("LC1R 的電源？", ["lc1"])]:
            self.assertEqual(RULE.route(q), want, q)

    def test_full_models_missing_before_route(self):
        for q, want in [("EVER-N045CQE 的介面？", ["ev"]), ("AFSDR-U1K0RT 功率？", ["afs"]),
                        ("AFSDR-U400RQ 的輸入電壓？", ["afs"]), ("M1E-N016RE 的回授？", ["m1"])]:
            self.assertEqual(RULE.route(q), want, q)

    def test_pin_names_and_plain_words_do_not_route(self):
        for q in ("M1A 接腳怎麼接？", "M1B+ 是哪一腳？", "Have you ever seen this alarm?"):
            self.assertEqual(RULE.route(q), [], q)

    def test_every_added_alias_is_printed_where_the_registry_says(self):
        prods = json.loads(retrieve.REGISTRY.read_text("utf-8"))["products"]
        added = [(a, src) for p in prods.values() for a, src in (p.get("answer1_sources") or {}).items()]
        self.assertGreaterEqual(len(added), 14)
        for alias, src in added:
            path, line = src.rsplit(":", 1)
            text = (ROOT / path).read_text("utf-8").splitlines()[int(line) - 1]
            self.assertRegex(text, r"(?i)(?<![0-9a-z])" + re.escape(alias), src)


class A2Spacing(unittest.TestCase):
    def test_latin_cjk_space_is_optional_both_ways(self):
        for q, want in [("MIT模式的位置範圍是多少？", ["omx"]), ("MIT 模式的位置範圍是多少？", ["omx"]),
                        ("CiA402模式下 controlword 怎麼設？", ["cia402"]), ("CANopen模式怎麼設定？", ["canopen"])]:
            self.assertEqual(RULE.route(q), want, q)
        rx = re.compile(retrieve._phrase("MIT模式"))
        self.assertTrue(rx.search(retrieve.normalize("用 MIT 模式時")))

    def test_spaces_elsewhere_still_count(self):
        rx = re.compile(retrieve._phrase("OMX Series"))
        self.assertTrue(rx.search("omx series"))
        self.assertFalse(rx.search("omxseries"))
        self.assertFalse(re.compile(retrieve._phrase("MIT 模式")).search("submit模式"))  # Latin edge stays a boundary

    def test_dev150_clarify_questions_stay_unrouted(self):
        rows = [json.loads(x) for x in (ROOT / "eval" / "mvp3_dev.jsonl").read_text("utf-8").splitlines() if x.strip()]
        clarify = [r for r in rows if r["expected_gate"] == "CLARIFY"]
        self.assertEqual(len(clarify), 14)
        self.assertEqual([r["id"] for r in clarify if RULE.route(r["question"])], [])


ON = {"DEXRAG_INFER_PRODUCT": "1"}


class A3Scope(unittest.TestCase):
    def test_product_inference_is_off_by_default_and_asks_back(self):
        passages = [OMS2, SYNC, OMS2_B, EV[0], CIA[0]]
        calls = []
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DEXRAG_INFER_PRODUCT", None)
            got = engine(passages, llm_answer(OMS2_CLAIM, 1), calls)._ask_fact("這顆驅動器的額定供電電壓是多少？")
        self.assertEqual((got["status"], got["reply"], got["trace"]["gate"], calls),
                         ("clarify", mvp4.CLARIFY["zh"], "product_off", []))

    @patch.dict(os.environ, ON)
    def test_one_product_answers_with_the_inferred_line_first(self):
        passages = [OMS2, SYNC, OMS2_B, EV[0], CIA[0]]  # oms2 twice in the top five, every other family once
        calls = []
        got = engine(passages, llm_answer(OMS2_CLAIM, 1), calls)._ask_fact("這顆驅動器的額定供電電壓是多少？")
        self.assertEqual(got["status"], "answer", got)
        first = got["reply"].split("\n", 1)[0]
        self.assertIn("推論", first)
        self.assertIn("OMS2 系列", first)
        self.assertEqual(set(got["trace"]["chunk_ids"]), {OMS2["chunk_id"], OMS2_B["chunk_id"]})
        self.assertEqual(got["trace"]["gate"], "product")
        self.assertEqual(got["state"], {"pending": "這顆驅動器的額定供電電壓是多少？", "candidates": ["oms2"], "inferred": True})
        self.assertEqual(len(calls), 1)

    def test_one_protocol_manual_answers_from_it(self):
        passages = [SYNC, chunk("canopen-zh", "SDO"), OMS2, EV[0], CIA[0]]
        got = engine(passages, llm_answer(SYNC_CLAIM, 1))._ask_fact("同步報文的 ID 是多少？")
        self.assertEqual(got["status"], "answer", got)
        first = got["reply"].split("\n", 1)[0]
        self.assertIn("推論", first)
        self.assertIn("CANopen 手冊", first)
        self.assertEqual(got["trace"]["gate"], "protocol")
        self.assertEqual(got["trace"]["route"], ["canopen"])

    def test_english_inferred_line_says_inferred(self):
        passages = [SYNC, chunk("canopen-zh", "SDO"), OMS2, EV[0], CIA[0]]
        got = engine(passages, llm_answer(SYNC_CLAIM, 1))._ask_fact("What is the ID of the sync message?")
        self.assertEqual(got["status"], "answer", got)
        self.assertTrue(got["reply"].startswith("(Inferred)"))

    def test_two_products_ask_back_without_calling_the_model(self):
        passages = [OMS2, EV[0], OMS2_B, EV[1], SYNC]
        calls = []
        got = engine(passages, llm_answer(OMS2_CLAIM, 1), calls)._ask_fact("額定電流是多少？")
        self.assertEqual((got["status"], got["reply"]), ("clarify", mvp4.CLARIFY["zh"]))
        self.assertEqual((got["trace"]["gate"], calls), ("multi_product", []))

    @patch.dict(os.environ, ON)
    def test_an_inferred_scope_without_an_answer_asks_back(self):
        passages = [SYNC, OMS2, chunk("canopen-zh", "SDO"), OMS2_B, EV[0]]
        got = engine(passages, json.dumps({"status": "insufficient", "claims": []}))._ask_fact("額定電流是多少？")
        # inferred oms2, the model found nothing: the ask-back as before, never an abstain
        self.assertEqual((got["status"], got["reply"]), ("clarify", mvp4.CLARIFY["zh"]))
        self.assertEqual((got["trace"]["gate"], got["trace"]["status"]), ("product", "abstain"))

    def test_scattered_evidence_asks_back(self):
        passages = [OMS2, EV[0], SYNC, CIA[0], chunk("rms1-ss-en", "RMS1")]
        got = engine(passages, llm_answer(OMS2_CLAIM, 1))._ask_fact("這個多少？")
        self.assertEqual((got["status"], got["trace"]["gate"]), ("clarify", "weak_evidence"))

    def test_a_named_product_does_not_infer(self):
        for q in ("OMS2C 的額定供電電壓是多少？", "MIT模式的位置範圍是多少？"):
            e = engine([OMS2], llm_answer(OMS2_CLAIM, 1))
            e.retrieve_chunks_for_products = lambda *a: self.fail("inference ran for a named product")
            got = e._ask_fact(q)
            self.assertNotIn("推論", got["reply"])
            self.assertIsNone(got["trace"]["gate"])

    def test_a_caller_given_empty_route_still_asks_back(self):
        e = engine([OMS2], llm_answer(OMS2_CLAIM, 1))
        e.retrieve_chunks_for_products = lambda *a: self.fail("inference ran with retrieved given")
        got = e._ask_fact("額定電流是多少？", retrieved=([], [], []))
        self.assertEqual(got["reply"], mvp4.CLARIFY["zh"])


class A4Trace(unittest.TestCase):
    def test_trace_is_extra_and_the_reply_text_is_unchanged(self):
        q = "OMS2C 的額定供電電壓是多少？"
        llm = llm_answer(OMS2_CLAIM, 1)
        bad = json.dumps({"status": "answer", "claims": [OMS2_CLAIM | {"passage": 1}, {"text": "峰值 99 A。", "quote": "99 A", "passage": 1}]},
                         ensure_ascii=False)
        for out in (llm, bad):
            got = engine([OMS2], out)._ask_fact(q)
            direct = mvp4.answer({"id": "live", "question": q}, {"text": out}, [OMS2])
            self.assertEqual((got["status"], got["reply"]), (direct["status"], direct["reply"]))
            self.assertEqual(set(got["trace"]), {"route", "gate", "searched", "chunk_ids", "status", "dropped"})
            self.assertEqual(got["trace"]["route"], ["oms2"])
            self.assertEqual(got["trace"]["chunk_ids"], [OMS2["chunk_id"]])
        self.assertEqual([(d["reason"], d["passage"]) for d in got["trace"]["dropped"]], [("quote not in passage", 1)])
        self.assertNotIn("state", got)

    def test_no_route_trace(self):
        e = engine([], None)
        e.retrieve_chunks_for_products = lambda q, p: (p, [], [])
        got = e._ask_fact("請問這個怎麼設定？")
        self.assertEqual((got["reply"], got["trace"]["gate"], got["trace"]["chunk_ids"]), (mvp4.CLARIFY["zh"], "weak_evidence", []))


if __name__ == "__main__":
    unittest.main()
