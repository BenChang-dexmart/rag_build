"""Generation-1 item 27 (stdlib unittest, no GPU): the G1a authorisation record and its validity, the full binding passages,
plus the sealed-path audit hook over the local generation dry run. Synthetic packages; prints no question text."""
import json
import unittest

import g1a
import gen1_sealed
import package2 as P2
from test_answer_check import lk_pkg, pkg


class Record(unittest.TestCase):
    def setUp(self):
        self.p = lk_pkg("6071h 的單位是什麼？")
        self.ids = [x["record_id"] for x in self.p["answer_view"]["lookup"]]

    def rec(self, **o):
        base = {"verdict": "answers", "attribute": "unit", "condition": None, "record_ids": self.ids[:1]}
        return g1a.record(json.dumps(base | o), self.p)

    def test_passages_are_the_full_binding(self):
        self.assertEqual(g1a.submitted_digest(self.p["answer_view"]["question"], g1a.passages(self.p)),
                         self.p["trace"]["full_ans_input_sha256"])
        self.assertEqual(self.p["trace"]["full_ans_input_sha256"],
                         P2.P._sha(P2.full_ans_messages(self.p["answer_view"]["question"], self.p["answer_view"]["evidence"],
                                                        self.p["answer_view"]["lookup"])))

    def test_valid_only_answers_within_rows_and_bound(self):
        self.assertTrue(g1a.valid(self.rec(), self.p))
        self.assertFalse(g1a.valid(self.rec(verdict="partial"), self.p))
        self.assertFalse(g1a.valid(self.rec(verdict="no"), self.p))
        self.assertFalse(g1a.valid(self.rec(record_ids=["x#t1r1"]), self.p))
        self.assertFalse(g1a.valid(self.rec(record_ids=[]), self.p))
        other = lk_pkg("6063h 的說明？")
        self.assertFalse(g1a.valid(self.rec(), other))  # bound to another package's full binding
        self.assertFalse(g1a.valid(None, self.p))

    def test_parse_failure(self):
        r = g1a.record("{bad", self.p)
        self.assertTrue(r["parse_failed"])
        self.assertFalse(g1a.valid(r, self.p))

    def test_needed(self):
        self.assertTrue(g1a.needed(self.p))
        self.assertFalse(g1a.needed(pkg()))


class Sealing(unittest.TestCase):
    def test_pattern(self):
        for s in ("eval/holdout_v7_gate.jsonl", "eval/holdout_v8_ident.jsonl", "eval/holdout_v4.jsonl", "index/gpu-sealed-v7a/x",
                  "/home/ben/dexmart-rag-sealed/bv9/gen9.py"):
            self.assertTrue(gen1_sealed.PATTERN.search(s), s)
        for s in ("eval/holdout_v5.jsonl", "eval/dev_v5.jsonl", "index/gpu/x", "eval/holdout_v2.jsonl"):
            self.assertFalse(gen1_sealed.PATTERN.search(s), s)

    def test_dry_run_opens_no_sealed_path(self):
        import generate
        with gen1_sealed.watch() as hits:
            res = generate.dry_run_dev("G0", "good", limit=25)
            generate.dry_run_dev("rows-context", "bad-then-good", limit=25)
        self.assertEqual(hits, [])
        self.assertEqual(res["generator_called_on_non_pass"], 0)


if __name__ == "__main__":
    unittest.main()
