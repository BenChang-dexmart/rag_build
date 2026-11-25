#!/usr/bin/env python3
"""Unit tests for layer_report.py with synthetic rows (no product import, no run data).
  python3 -m unittest eval/flow1/test_layer_report.py"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layer_report as lr  # noqa: E402

DOCS = {"dev": {"dev-um", "dev-com"}, "canopen": {"canopen-zh"}}
CHUNKS = {"c1": ("dev-um", [10, 12]), "c2": ("dev-com", [5, 5]), "L001": ("canopen-zh", [40, 40])}
GOLD = {("dev-um", 11)}


def allowed(route):
    return set().union(*(DOCS.get(f, set()) for f in route)) if route else set()


def pages(cid):
    return lr.pairs(*CHUNKS[cid]) if cid in CHUNKS else None


def row(route=("dev",), chunks=("c1",), status="answer", claims=(), dropped=(), reply_extra=None):
    tr = {"route": list(route), "gate": None, "chunk_ids": list(chunks), "status": status,
          "dropped": [{"reason": r} for r in dropped]}
    reply = {"status": status, "claims": [{"doc_id": d, "pages": p} for d, p in claims], "trace": tr,
             **(reply_extra or {})}
    return {"id": "x", "set": "dev150", "reply": reply, "fact": {"trace": tr}}


def bucket(r, gold=GOLD, twins=frozenset()):
    return lr.classify(r, set(gold), set(twins), allowed, pages)


class TestBuckets(unittest.TestCase):
    def test_no_gold(self):
        self.assertEqual(bucket(row(), gold=set())["bucket"], "no_gold")

    def test_route_miss(self):
        self.assertEqual(bucket(row(route=("canopen",), chunks=("L001",)))["bucket"], "route_miss")
        self.assertEqual(bucket(row(route=(), chunks=()))["bucket"], "route_miss")

    def test_retrieval_miss_and_doc_not_page(self):
        rec = bucket(row(chunks=("c2",)))
        self.assertEqual(rec["bucket"], "retrieval_miss")
        self.assertFalse(rec["gold_doc_not_page_in_candidates"])
        rec = bucket(row(chunks=("c1",)), gold={("dev-um", 20)})
        self.assertEqual(rec["bucket"], "retrieval_miss")
        self.assertTrue(rec["gold_doc_not_page_in_candidates"])

    def test_page_span_is_a_range(self):  # chunk c1 covers 10..12: page 11 is inside although not an endpoint
        self.assertTrue(bucket(row())["gold_page_in_candidates"])

    def test_not_cited(self):
        rec = bucket(row(claims=[("dev-um", [12, 12]), ("dev-com", [5, 5])]))
        self.assertEqual(rec["bucket"], "not_cited")
        self.assertEqual(rec["cited_gold_doc_other_page"], [("dev-um", 12)])
        self.assertEqual(rec["cited_other_doc"], ["dev-com"])

    def test_dropped_by_check(self):
        rec = bucket(row(status="abstain", dropped=["numbers not in quote: ['2']", "quote is a heading"]))
        self.assertEqual(rec["bucket"], "dropped_by_check")
        self.assertEqual(rec["drops"], {"numbers not in quote": 1, "quote is a heading": 1})

    def test_not_answered_other(self):
        self.assertEqual(bucket(row(status="clarify"))["bucket"], "not_answered_other")
        # an answer with no claims (business / routing reply) is not counted as a citation miss
        self.assertEqual(bucket(row(status="answer"))["bucket"], "not_answered_other")

    def test_cited_gold(self):
        self.assertEqual(bucket(row(claims=[("dev-um", [11, 11])]))["bucket"], "cited_gold")
        self.assertEqual(bucket(row(claims=[("dev-um", [10, 12])]))["bucket"], "cited_gold")

    def test_reasoning_reply_evidence_and_drops(self):
        r = row(chunks=("c2",), claims=[("dev-um", [11, 11])],
                reply_extra={"route": "reasoning", "evidence": {"retrieved": [["dev-um", 11]]},
                             "dropped": [{"claim": {"text": "t"}, "reason": "quote not in passage"}]})
        del r["reply"]["trace"]
        rec = bucket(r)
        self.assertEqual((rec["bucket"], rec["path"], rec["trace_source"]), ("cited_gold", "reasoning", "fact_only"))
        self.assertEqual(rec["drops"], {"quote not in passage": 1})

    def test_sanity_cited_outside_candidates(self):
        rec = bucket(row(chunks=("c2",), claims=[("dev-um", [11, 11])]))
        self.assertEqual(rec["bucket"], "retrieval_miss")
        self.assertTrue(rec["cited_gold_outside_candidates"])

    def test_twins_reported_apart(self):
        rec = bucket(row(chunks=("L001",), claims=[("canopen-zh", [40, 40])]), twins={("canopen-zh", 40)})
        self.assertEqual(rec["bucket"], "retrieval_miss")
        self.assertTrue(rec["twin_in_candidates"] and rec["twin_cited"])

    def test_unresolved_chunk(self):
        self.assertEqual(bucket(row(chunks=("zz", "c1")))["unresolved_chunk_ids"], ["zz"])


class TestJudges(unittest.TestCase):
    def test_join_tolerates_partial_files(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "gpu_job/pre1/judge").mkdir(parents=True)
            (root / "gpu_job/pre1/judge_full").mkdir(parents=True)
            line = lambda i, lab, fe: json.dumps({"file": "s", "id": i, "label": lab, "factual_error": fe})  # noqa: E731
            (root / "gpu_job/pre1/judge/J1.jsonl").write_text(line("a", "wrong", True) + "\n" + line("b", "correct", False) + "\n")
            (root / "gpu_job/pre1/judge/J2.jsonl").write_text(line("a", "wrong", True) + "\n" + line("b", "partial", False) + "\n")
            (root / "gpu_job/pre1/judge_full/J1_a.jsonl").write_text(line("c", "correct", False) + "\n{\"id\": \"d\", \"lab")
            jd, used = lr.judges(root)
            self.assertEqual(lr.verdict("a", jd)["judged"], "confirmed_factual_error")
            self.assertEqual(lr.verdict("b", jd)["judged"], "both_pass")
            self.assertEqual(lr.verdict("c", jd)["judged"], "one")
            self.assertEqual(lr.verdict("d", jd)["judged"], "none")
            self.assertEqual(len(used), 3)

    def test_other_fail(self):
        jd = {"J1": {"a": {"label": "wrong", "factual_error": True}}, "J2": {"a": {"label": "correct", "factual_error": False}}}
        self.assertEqual(lr.verdict("a", jd)["judged"], "other_fail")


if __name__ == "__main__":
    unittest.main()
