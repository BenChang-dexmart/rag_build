"""Lookup-1 item 22 (stdlib unittest, no GPU): Evidence Package version 2: answer_view.lookup allow-list, claim restrictions,
binding, the full ANS input, version 2 accept_verdict, version 1 rejection, freezes, lookup-off parity on a fixed subset,
G0. Prints ids only, never question text."""
import copy
import json
import unittest

import gpu
import llm1
import lookup as L
import package as P
import package2 as P2
import retrieve as r
from test_package import Fake, hits, dev_q

_BE = None


def replay() -> P.ReplayBackend:
    global _BE
    if _BE is None:
        _BE = P.ReplayBackend()
    return _BE


def fake_pkg(question: str, lookup: bool = True) -> dict:
    return P2.build(question, Fake(hits()), lookup=lookup)


class AllowList(unittest.TestCase):
    def test_lookup_view_fields(self):
        p = fake_pkg("6071h 3043h:17h")
        self.assertTrue(p["answer_view"]["lookup"])
        for x in p["answer_view"]["lookup"]:
            self.assertEqual(tuple(x), P2.LOOKUP_VIEW_KEYS)
            self.assertEqual(x["applicability"], {"label": x["applicability"]["label"]})
            self.assertIs(x["applicability_resolved"], False)
        flat = json.dumps(p["answer_view"], ensure_ascii=False)
        for word in ("typed", "typed_caution", "record_sha256", "\"rule\"", "\"start\"", "default", "reference_value"):
            self.assertNotIn(word, flat)
        self.assertEqual(p["schema_version"], 2)
        self.assertEqual(p["answer_view"]["citations"][-len(p["answer_view"]["lookup"]):],
                         [x["record_id"] for x in p["answer_view"]["lookup"]])
        self.assertTrue(p["trace"]["lookup"]["typed"])  # typed views live in the trace only

    def test_lookup_off_empty(self):
        p = fake_pkg("6071h", lookup=False)
        self.assertEqual((p["answer_view"]["lookup"], p["answer_view"]["decision"]["scope"]), ([], "package"))
        self.assertEqual(p["trace"]["full_binding_sha256"], p["trace"]["binding_sha256"])


class ClaimRestrictions(unittest.TestCase):
    def test_codes(self):
        p = fake_pkg("6071h")
        rows = p["answer_view"]["lookup"]
        self.assertTrue(rows)
        for x in rows:
            self.assertIn("APPLICABILITY_UNRESOLVED", x["claim_restrictions"])
            self.assertIn("SCOPE_DOCUMENTS", x["claim_restrictions"])
            self.assertIn("VALUE_CONFLICT", x["claim_restrictions"])  # 千分之額定電流 vs 0.1 % Rated Torque
            self.assertIn("CONTEXT_VARIANTS", x["claim_restrictions"])
        self.assertIn("LOOKUP_VALUE_CONFLICT", p["answer_view"]["warnings"])
        p = fake_pkg("3043h:17h")
        by = {x["match"]: x["claim_restrictions"] for x in p["answer_view"]["lookup"]}
        self.assertIn("BROAD_MATCH", by["broad"])
        self.assertIn("RANGE_MATCH", by["range"])
        p = fake_pkg("1000h")
        self.assertTrue(all("MULTI_FAMILY" in x["claim_restrictions"] for x in p["answer_view"]["lookup"]))
        p = fake_pkg("1600h:01h")
        self.assertIn("LOOKUP_TRUNCATED", p["answer_view"]["warnings"])
        p = fake_pkg("EMCY 1014h")
        self.assertEqual(p["answer_view"]["lookup"], [])
        self.assertIn("LOOKUP_NO_RECORD", p["answer_view"]["warnings"])
        self.assertIn("ERRATA_UNCHECKED", p["answer_view"]["warnings"])


class Binding(unittest.TestCase):
    def test_full_binding_iff_empty(self):
        for qtext, empty in (("no key here", True), ("6071h", False), ("EMCY 1014h", True)):
            p = fake_pkg(qtext)
            self.assertEqual(p["answer_view"]["lookup"] == [], empty)
            self.assertEqual(p["trace"]["full_binding_sha256"] == p["trace"]["binding_sha256"], empty)
            self.assertEqual(p["trace"]["full_ans_input_sha256"] == p["trace"]["ans_input_sha256"], empty)

    def test_full_ans_input(self):
        qtext = "6071h"
        p = fake_pkg(qtext)
        v = p["answer_view"]
        full = P2.full_ans_messages(qtext, v["evidence"], v["lookup"])
        doc = llm1.ans_messages(qtext, P.projection(v["evidence"]))
        docs = "\n\n".join(f"[{i}] {c['title']} / {c.get('section_title') or ''}\n{c['text']}"
                           for i, c in enumerate(P.projection(v["evidence"]), 1))
        self.assertIn(docs, doc[1]["content"])
        self.assertEqual(full[0], doc[0])
        tail = "\n\n".join(P2.lookup_passage(i, x) for i, x in enumerate(v["lookup"], 7))
        self.assertEqual(full[1]["content"], doc[1]["content"].replace(docs, docs + "\n\n" + tail, 1))  # document part byte-equal
        for x in v["lookup"]:
            self.assertIn(x["row_text"], full[1]["content"])
            self.assertIn(x["table_header"], full[1]["content"])
        self.assertEqual(P._sha(full), p["trace"]["full_ans_input_sha256"])

    def test_verdict_rules(self):
        p = fake_pkg("6071h") | {}
        doc_verdict = {"binding_sha256": p["trace"]["binding_sha256"], "messages_sha256": p["trace"]["ans_input_sha256"]}
        with self.assertRaisesRegex(SystemExit, "not reused"):
            P2.accept_verdict(p, doc_verdict)
        self.assertIn("ANS_BINDING_STALE", p["answer_view"]["warnings"])
        self.assertEqual(p["answer_view"]["decision"]["scope"], "documents")
        full = {"binding_sha256": p["trace"]["full_binding_sha256"], "messages_sha256": p["trace"]["full_ans_input_sha256"]}
        self.assertEqual(P2.accept_verdict(p, full), full)
        q = fake_pkg("no key here")
        self.assertEqual(P2.accept_verdict(q, {"binding_sha256": q["trace"]["binding_sha256"],
                                               "messages_sha256": q["trace"]["ans_input_sha256"]})["binding_sha256"],
                         q["trace"]["binding_sha256"])
        self.assertNotIn("ANS_BINDING_STALE", q["answer_view"]["warnings"])

    def test_mutation_refused(self):
        p = fake_pkg("6071h")
        for mut in (lambda v: v["lookup"][0].__setitem__("row_text", "| 6071h | x |"),
                    lambda v: v["lookup"].reverse(),
                    lambda v: v["lookup"][0].__setitem__("pages", [1, 1]),
                    lambda v: v["lookup"].pop()):
            q = copy.deepcopy(p)
            mut(q["answer_view"])
            with self.assertRaises(SystemExit):
                P2.verify(q)
        P2.verify(p)


class Versions(unittest.TestCase):
    def test_v1_rejects_v2(self):
        with self.assertRaisesRegex(ValueError, "schema_version 2"):
            P.check(fake_pkg("6071h"))

    def test_v2_rejects_v1(self):
        with self.assertRaisesRegex(ValueError, "schema_version 1"):
            P2.check(P.build("6071h", Fake(hits())))


class Freeze(unittest.TestCase):
    def test_freezes_ok(self):
        self.assertEqual(llm1.freeze_part1_status(), "ok")
        gpu.f2_check_part1()


SUBSET = ("bv0-040", "bv0-041", "bv2-146", "bv2-075", "ho6-020", "bv0-001", "en-010")


class Parity(unittest.TestCase):
    def test_lookup_off_subset_equals_package1(self):
        p1 = json.loads(P.OUT.read_text("utf-8"))["packages"]
        for qid in SUBSET:
            with self.subTest(id=qid):
                p = P2.build(dev_q(qid)["question"], replay(), lookup=False)
                self.assertEqual(P2._diff(P2._strip_v2(p), p1[qid]), [])

    def test_g0_lookup_on_changes_no_decision(self):
        for qid in SUBSET:
            with self.subTest(id=qid):
                q = dev_q(qid)["question"]
                a, b = P2.build(q, replay(), lookup=True), P2.build(q, replay(), lookup=False)
                self.assertEqual(a["trace"]["decision"], b["trace"]["decision"])
                self.assertEqual(a["answer_view"]["evidence"], b["answer_view"]["evidence"])
                self.assertEqual(a["trace"]["binding_sha256"], b["trace"]["binding_sha256"])
                if qid in ("bv0-040", "bv0-041"):  # gold ABSTAIN with lookup rows: no hit -> PASS (item 16)
                    self.assertTrue(a["answer_view"]["lookup"])
                    self.assertEqual(a["answer_view"]["decision"]["scope"], "documents")

    def test_stored_files(self):
        """The committed / written outputs agree with the item 18 gates they claim (re-run identity is checked by hand)."""
        d = json.loads(P2.OUT_ON.read_text("utf-8"))
        self.assertEqual(d["manifest"]["schema_version"], 2)
        self.assertEqual(d["manifest"]["lookup_jsonl_sha256"], L.load().meta["lookup_jsonl_sha256"])
        self.assertTrue(d["parity"]["a_package1_untouched"]["met"])
        self.assertEqual(d["parity"]["b_lookup_off_vs_package1"]["differences"], 0)
        self.assertEqual(d["parity"]["c_lookup_on_vs_off"]["differences"], 0)
        self.assertEqual(d["acceptance"]["wrong_records"]["k"], 0)
        self.assertNotIn('"question"', json.dumps(d["packages"], ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
