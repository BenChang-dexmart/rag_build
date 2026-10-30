"""Benchmark-10 item 20: tool tests for eval/bv10.py (phase 1). Synthetic rows and a temporary work directory throughout;
the only real data read is the lookup index and the chunks (not sealed). No sealed file is opened."""
from __future__ import annotations

import io
import re
import json
import math
import random
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval"))

import bv10  # noqa: E402
import gen1_sealed  # noqa: E402
import gen1_sets  # noqa: E402
import sealed_replay  # noqa: E402


class Tmp(unittest.TestCase):
    """Every test runs with BASE = WORK = a fresh temporary directory."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.p = [mock.patch.object(bv10, "BASE", self.d), mock.patch.object(bv10, "WORK", self.d)]
        for p in self.p:
            p.start()

    def tearDown(self):
        for p in self.p:
            p.stop()

    def quiet(self, fn, *a, **kw):
        buf = io.StringIO()
        with redirect_stdout(buf):
            r = fn(*a, **kw)
        return r, buf.getvalue()


# ---------------------------------------------------------------- item 3a on the real lookup index (not sealed)
class LookupInventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = bv10.lookup_facts(bv10.lookup_records(), bv10.chunks())

    def test_spec_counts(self):
        r = self.res
        self.assertEqual((r["keys"], r["facts_key_attr"], r["scope_limited"], r["home_sections"]), (356, 890, 7, 29))
        self.assertEqual(r["icond"], 141)
        ex = r["excluded"]
        self.assertEqual((ex["merged"], ex["range"], ex["area"], ex["keyless"]), (72, 20, 17, 5))

    def test_icond_split_and_scope(self):
        rows = self.res["rows"]
        icond = [x for x in rows if x["kind"] == "i-cond"]
        facts = {x["inv_id"]: x for x in rows if x["kind"] == "fact"}
        for i in icond:  # every value fact of an I-COND key exists, carries a condition kind, and the key is shared
            self.assertGreaterEqual(len({(v["attribute"], v["value"]) for v in i["value"]}), 2)
            for v in i["value"]:
                f = facts[v["inv_id"]]
                self.assertEqual(f["key"], i["key"])
                self.assertIn(f["cond"], ("family", "mode", "context"))
                self.assertEqual(f["type"], "cond")
        scope = [x for x in rows if x["kind"] == "fact" and x["cond"] == "scope"]
        self.assertEqual(len({tuple(x["key"]) for x in scope}), 7)  # retained, not dropped (FF3)
        for x in scope:
            self.assertTrue(x["condition"])
        for x in rows:
            if x["kind"] == "fact" and x["type"] == "lookup":
                self.assertTrue(x["row_eligible"])
            if x["kind"] == "fact" and x["type"] == "table-gap":
                self.assertFalse(x["row_eligible"])

    def test_cap_ceiling_monotone(self):
        rows = [x for x in self.res["rows"] if x["kind"] == "fact"]
        c = [bv10.cap_ceiling(rows, k) for k in (3, 6, 10, 15)]
        self.assertEqual(c, sorted(c))
        self.assertLessEqual(c[-1], 356)


class ToyKeys(unittest.TestCase):
    def test_key_identity_and_exclusions(self):
        def r(keys, area=False, kind="obj"):
            return {"keys": keys, "area_row": area, "kind": kind}
        k = {"type": "idx", "lo": 0x6040, "hi": 0x6040, "sub_lo": None}
        rows = [r([k]), r([k], kind="err"), r([{**k, "sub_lo": 1, "sub_hi": 3}]), r([k, k]), r([{**k, "hi": 0x6041}]),
                r([k], area=True), r([])]
        self.assertEqual([bv10.key_of(x) for x in rows], [("obj", "idx", 0x6040, None), ("err", "idx", 0x6040, None),
                                                          ("obj", "idx", 0x6040, 1), None, None, None, None])
        self.assertEqual(dict(bv10.exclusion_counts(rows)), {"pool": 3, "merged": 1, "range": 1, "area": 1, "keyless": 1})


# ---------------------------------------------------------------- item 3c / 3d extraction and PDF checks
class Extraction(Tmp):
    def test_inv_check_refuses_text_not_in_section(self):
        secs = {("doc1", 4): {"text": "The rated current is 3.5 A at 25 C."}}
        batch = {"batch": "X001", "sections": [["doc1", 4]]}
        good = {"doc_id": "doc1", "section_index": 4, "item": "rated current", "attribute": "value", "value": "3.5 A",
                "condition": None, "evidence": "rated current is 3.5 A"}
        bad_ev = {**good, "evidence": "rated current is 9 A"}
        bad_sec = {**good, "section_index": 5}
        bad_fields = {k: v for k, v in good.items() if k != "evidence"}
        errs = bv10.inv_check([good, bad_ev, bad_sec, bad_fields], batch, secs)
        lines = sorted({int(re.match(r"line(\d+)", e)[1]) for e in errs})
        self.assertEqual(lines, [2, 3, 4])
        self.assertFalse(any("rated" in e for e in errs))  # line numbers and reason codes only

    def test_pdf_mismatch_is_excluded_from_gold(self):
        f = {"source": "lookup", "kind": "fact", "pdf_check": {"verdict": "mismatch"}}
        self.assertFalse(bv10.gold(f))
        self.assertTrue(bv10.gold({**f, "pdf_check": {"verdict": "gold"}}))
        self.assertFalse(bv10.gold({**f, "pdf_check": None}))
        self.assertTrue(bv10.gold({"source": "prose", "kind": "fact"}))

    def test_agreement_and_wilson(self):
        a = [{"doc_id": "d", "section_index": 1, "item": "x", "attribute": "a", "value": "1"}]
        self.assertEqual(bv10.agreement(a, a)[0], bv10.agreement(a, a)[1])
        lo, hi = bv10.wilson(8, 10)
        self.assertTrue(0 < lo < 0.8 < hi < 1)

    def test_proposal_volume(self):
        self.assertEqual(bv10.proposal_volume(20, 0.5), math.ceil(20 / (0.5 * 0.85)))
        self.assertEqual(bv10.proposal_volume(20, 0.01), 200)
        self.assertIsNone(bv10.proposal_volume(20, 0))


# ---------------------------------------------------------------- item 6g relay grammar
class Relay(Tmp):
    def test_grammar(self):
        ok = ["batch: M001, marker: A, used: 3, unused: 37", "refused: lock_mismatch, n: 3", "sha256: " + "a" * 64,
              "ids: [S0001, S0002]", "kept: 12; dropped: 1", ""]
        for t in ok:
            self.assertTrue(bv10.relay_ok(t), t)
        bad = ["The rated current is 3.5 A", "answer: 0x1000", "question: what is the default", "type: UNSIGNED32",
               "used 3", "hello"]
        for t in bad:
            self.assertFalse(bv10.relay_ok(t), t)

    def test_say_and_relay_withhold_and_count(self):
        _, out = self.quiet(bv10.say, "refused: x", text="what is the rated current")
        self.assertEqual(out.strip(), "withheld: 1")
        f = self.d / "reply.txt"
        f.write_text("reply: written\nThe default is 1000\n", "utf-8")
        _, out = self.quiet(bv10.relay, f)
        self.assertEqual(out.strip(), "withheld: 1")
        self.assertEqual(json.loads((self.d / "relay.json").read_text())["withheld"], 2)

    def test_main_routes_refusals_and_errors_through_the_filter(self):
        buf, err = io.StringIO(), io.StringIO()
        with redirect_stdout(buf), mock.patch("sys.stderr", err):
            rc = bv10.main(["inv-lookup"])  # no lock -> refused
        self.assertNotEqual(rc, 0)
        for line in (buf.getvalue() + err.getvalue()).splitlines():
            self.assertTrue(bv10.relay_ok(line), line)
        buf, err = io.StringIO(), io.StringIO()
        with redirect_stdout(buf), mock.patch("sys.stderr", err), \
                mock.patch.dict(bv10.COMMANDS, {"inv-lookup": lambda *a: (_ for _ in ()).throw(ValueError("secret text 0x6040"))}):
            rc = bv10.main(["inv-lookup"])
        self.assertNotEqual(rc, 0)
        self.assertNotIn("secret", buf.getvalue() + err.getvalue())


# ---------------------------------------------------------------- item 6f lock
class Lock(Tmp):
    def fake_paths(self):
        a, b = self.d / "a.txt", self.d / "inventory.jsonl"
        a.write_text("one", "utf-8")
        return {"a": a, "inventory.jsonl": b}

    def test_refusal_code_absent_and_unlock(self):
        paths = self.fake_paths()
        with mock.patch.object(bv10, "lock_paths", lambda: paths):
            with self.assertRaises(bv10.Refused) as e:
                bv10.lock_check()
            self.assertIn("no_lock", str(e.exception))
            self.quiet(bv10.lock, "2026-10-29")
            bv10.lock_check()
            paths["inventory.jsonl"].write_text("x", "utf-8")  # absent at lock, now present
            with self.assertRaises(bv10.Refused):
                bv10.lock_check()
            bv10.lock_check(allow_new=("inventory.jsonl",))  # only the producing command may create it
            bv10.lock_record("inventory.jsonl")
            bv10.lock_check()
            paths["a"].write_text("two", "utf-8")
            with self.assertRaises(bv10.Refused) as e:
                bv10.lock_check()
            self.assertEqual(str(e.exception), "refused: lock_mismatch, n: 1")
            self.assertTrue(bv10.relay_ok(str(e.exception)))
            with self.assertRaises(bv10.Refused):
                bv10.unlock("today", "x")
            self.quiet(bv10.unlock, "2026-10-29", "input fix")
            bv10.lock_check()
            hist = json.loads((self.d / "lock.json").read_text())["history"]
            self.assertEqual([h["event"] for h in hist], ["lock", "record", "unlock"])

    def test_lock_covers_spec_inputs(self):
        names = set(bv10.lock_paths())
        for n in ("eval/bv10.py", "gen10.py", "plan.json", "inventory.jsonl", "index/lookup.jsonl", "lookup.py",
                  "index/chunks.jsonl", "corpus.json"):
            self.assertIn(n, names)
        self.assertEqual(sum(n.startswith("pdf:") for n in names), 5)


# ---------------------------------------------------------------- item 6a ledger / 6b matched ref / 10.12 rewrites
def row(i, **kw):
    return {"id": i, "question": "q", "notes": "lang:en", "relevant": [], "expected_gate": "PASS", **kw}


class Ledger(Tmp):
    def test_drop_is_status_and_undrop(self):
        bv10.ledger_add([{"id": "S0001", "status": "dropped", "step": "check", "reason_code": "check-failed"}])
        self.assertFalse(bv10.is_live("S0001", bv10.status_map()))
        with self.assertRaises(bv10.Refused):
            bv10.undrop("S0001", "2026-10-29", " ")
        with self.assertRaises(bv10.Refused):
            bv10.undrop("S0002", "2026-10-29", "why")
        self.quiet(bv10.undrop, "S0001", "2026-10-29", "wrong drop")
        self.assertTrue(bv10.is_live("S0001", bv10.status_map()))
        self.assertEqual(len(bv10.ledger()), 2)  # append-only

    def test_novelty_drop_needs_matched_ref(self):
        rows = [row("S0001"), row("S0002"), row("S0003")]
        reg = {"c00000001": {"type": "pos", "ref": "dev-001"}, "c00000002": {"type": "neg", "ref": None}}
        can = {"c00000001": {"action": "drop", "matched_ref": "dev-001"}, "c00000002": {"action": "keep"}}
        for bad in ({"action": "drop"}, {"action": "drop", "matched_ref": "S0001"}, {"action": "drop", "matched_ref": "nope"}):
            with self.assertRaises(bv10.Refused):
                bv10.apply_decisions("B1", "recheck", {**can, "S0001": bad}, rows, {}, {"dev-001"}, set(), reg, "f")
        new, ent, c = bv10.apply_decisions("B1", "recheck", {**can, "S0001": {"action": "drop", "matched_ref": "dev-001"}},
                                           rows, {}, {"dev-001"}, {"S0002"}, reg, "f")
        self.assertEqual(len(new), 3)  # the draft row stays
        d = [e for e in ent if e["status"] == "dropped"]
        self.assertEqual([(e["id"], e["matched_ref"]) for e in d], [("S0001", "dev-001")])
        self.assertEqual(sorted(e["id"] for e in ent if e["status"] == "passed"), ["S0002", "S0003"])
        self.assertEqual(c["kept"], 2)

    def test_compare_requires_canaries_and_void(self):
        rows = [row("S0001")]
        with self.assertRaises(bv10.Refused):
            bv10.apply_decisions("B1", "neardup", {"S0001": {"action": "keep"}}, rows, {}, set(), set(), None, "f")
        reg = {"c00000001": {"type": "pos", "ref": "dev-001"}, "c00000002": {"type": "neg", "ref": None}}
        dec = {"c00000001": {"action": "keep"}, "c00000002": {"action": "keep"}, "S0001": {"action": "keep"}}
        new, ent, c = bv10.apply_decisions("B1", "neardup", dec, rows, {}, {"dev-001"}, set(), reg, "f")
        self.assertEqual((ent, c), ([], {"void": 1}))

    def test_rewrite_limit_becomes_drop(self):
        bv10.ledger_add([{"id": "S0001", "status": "rewritten", "step": "adjudicate"}] * 2)
        new, ent, _ = bv10.apply_decisions("B1", "adjudicate", {"S0001": {"action": "rewrite", "row": row("S0001")}},
                                           [row("S0001")], {}, set(), set(), None, "f")
        self.assertEqual((ent[0]["status"], ent[0]["reason_code"]), ("dropped", "rewrite-limit"))

    def test_family_key_unique(self):
        rows = [row("S0001", notes="lang:en"), row("S0002", notes="lang:en")]
        dec = {"S0001": {"action": "keep", "family": "abc-x"}, "S0002": {"action": "keep", "family": "abc-x"}}
        with self.assertRaises(bv10.Refused):
            bv10.apply_decisions("B1", "family", dec, rows, {}, set(), set(), None, "f")
        dec["S0002"] = {"action": "drop", "reason_code": "family-cap"}
        new, ent, _ = bv10.apply_decisions("B1", "family", dec, rows, {}, set(), set(), None, "f")
        self.assertIn("family:abc-x", next(q for q in new if q["id"] == "S0001")["notes"])

    def test_tripwire(self):
        steps = [{"batch": "B1", "step": "recheck", "dropped": 3}, {"batch": "B2", "step": "recheck", "dropped": 2}]
        self.assertFalse(bv10.tripwire(steps, 25, {"B1", "B2"}))
        self.assertTrue(bv10.tripwire(steps, 24, {"B1", "B2"}))
        self.assertFalse(bv10.tripwire(steps, 24, {"B1"}))


# ---------------------------------------------------------------- item 6c canaries
class Canaries(Tmp):
    def test_register_judge_void_stop(self):
        with self.assertRaises(bv10.Refused):
            bv10.canary_register("recheck:B1", [{"type": "pos", "ref": "dev-001"}], {"dev-001"})
        with self.assertRaises(bv10.Refused):
            bv10.canary_register("recheck:B1", [{"type": "pos", "ref": "x"}, {"type": "neg"}], {"dev-001"})
        reg = bv10.canary_register("recheck:B1", [{"type": "pos", "ref": "dev-001", "question": "a"},
                                                   {"type": "neg", "question": "b"}], {"dev-001"})
        self.assertTrue(all(len(k) == 9 and k.startswith("c") for k in reg))
        self.assertEqual(set(bv10.canary_current("recheck:B1")), set(reg))
        pos = next(k for k, v in reg.items() if v["type"] == "pos")
        neg = next(k for k, v in reg.items() if v["type"] == "neg")
        self.assertEqual(bv10.canary_judge(reg, {pos: {"action": "drop", "matched_ref": "dev-001"}, neg: {"action": "keep"}}), [])
        self.assertEqual(bv10.canary_judge(reg, {pos: {"action": "drop", "matched_ref": "dev-002"}, neg: {"action": "keep"}}), [pos])
        self.assertEqual(bv10.canary_judge(reg, {pos: {"action": "drop", "matched_ref": "dev-001"}, neg: {"action": "drop"}}), [neg])
        src = self.d / "B1.json"
        src.write_text("{}", "utf-8")
        self.assertEqual(bv10.canary_void("recheck:B1", src), "voided")
        self.assertFalse(src.exists())
        bv10.canary_register("recheck:B1", [{"type": "pos", "ref": "dev-001"}, {"type": "neg"}], {"dev-001"})
        src.write_text("{}", "utf-8")
        self.assertEqual(bv10.canary_void("recheck:B1", src), "stopped")
        with self.assertRaises(bv10.Refused):
            bv10.canary_current("recheck:B1")

    def test_merge_and_non_compare_refuse_canary_ids(self):
        reg = bv10.canary_register("recheck:B1", [{"type": "pos", "ref": "dev-001"}, {"type": "neg"}], {"dev-001"})
        cid = next(iter(reg))
        with self.assertRaises(bv10.Refused):
            bv10.refuse_canaries([row(cid)])
        bv10.refuse_canaries([row("S0001")])
        with self.assertRaises(bv10.Refused):
            bv10.apply_decisions("B1", "audit", {cid: {"action": "keep"}}, [row(cid)], {}, set(), set(), None, "f")


# ---------------------------------------------------------------- item 5 marking
class Marking(Tmp):
    def setUp(self):
        super().setUp()
        self.reg = {"c00000001": {"type": "pos", "ref": "dev-001"}, "c00000002": {"type": "neg", "ref": None}}
        self.can = {"c00000001": {"mark": "USED", "matched_ref": "dev-001"}, "c00000002": {"mark": "UNUSED"}}
        self.batch = {"batch": "M001", "items": ["lf-a", "lf-b", "lf-c"]}

    def test_used_needs_valid_ref_reserved_and_self_exclusion(self):
        dec = {**self.can, "lf-a": {"mark": "USED"}, "lf-b": {"mark": "UNUSED"}, "lf-c": {"mark": "UNUSED"}}
        with self.assertRaises(bv10.Refused):
            bv10.mark_apply(self.batch, "A", dec, {}, {"dev-001"}, {"hf8-01"}, self.reg)
        dec["lf-a"] = {"mark": "USED", "matched_ref": "hf8-01"}
        out, v = bv10.mark_apply(self.batch, "A", dec, {}, {"dev-001"}, {"hf8-01"}, self.reg)
        self.assertEqual(out["lf-a"], {"mark": "RESERVED", "matched_ref": "hf8-01"})
        dec["lf-a"] = {"mark": "USED", "matched_refs": ["hf8-01", "dev-001"]}  # USED wins over RESERVED
        out, _ = bv10.mark_apply(self.batch, "A", dec, {}, {"dev-001"}, {"hf8-01"}, self.reg)
        self.assertEqual(out["lf-a"]["mark"], "USED")
        dec["lf-a"] = {"mark": "USED", "matched_ref": "hf8-01"}
        with self.assertRaises(bv10.Refused):  # an item never matches its own reserved id
            bv10.mark_apply(self.batch, "A", dec, {}, {"dev-001"}, {"hf8-01"}, self.reg, self_ids={"lf-a": "hf8-01"})
        with self.assertRaises(bv10.Refused):  # incomplete
            bv10.mark_apply(self.batch, "A", {**self.can, "lf-a": {"mark": "UNUSED"}}, {}, {"dev-001"}, set(), self.reg)
        bad = {**dec, "c00000002": {"mark": "USED", "matched_ref": "dev-001"}}
        self.assertEqual(bv10.mark_apply(self.batch, "A", bad, {}, {"dev-001"}, set(), self.reg), ({}, "void"))

    def test_marker_b_sees_only_a_unused(self):
        prior = {"lf-a": {"A": "USED"}, "lf-b": {"A": "UNUSED"}, "lf-c": {"A": "UNUSED"}}
        out, _ = bv10.mark_apply(self.batch, "B", {**self.can, "lf-b": {"mark": "UNUSED"}, "lf-c": {"mark": "UNUSED"}},
                                 prior, {"dev-001"}, set(), self.reg)
        self.assertEqual(set(out), {"lf-b", "lf-c"})

    def test_assignable_double_marker_third_marker_and_icond(self):
        U, S = {"mark": "UNUSED", "matched_ref": None}, {"mark": "USED", "matched_ref": "dev-001"}
        R = {"mark": "RESERVED", "matched_ref": "hf8-01"}
        inv = [{"inv_id": x, "kind": "fact"} for x in ("a", "b", "c", "d", "v1", "v2")] + \
              [{"inv_id": "k", "kind": "i-cond", "value": [{"inv_id": "v1"}, {"inv_id": "v2"}]}]
        marks = {"a": {"A": U, "B": U}, "b": {"A": U, "B": S}, "c": {"A": U, "B": R}, "d": {"A": U},
                 "v1": {"A": S, "B": S}, "v2": {"A": U, "B": U}, "k": {"A": U, "B": U}}
        st = bv10.assignable(marks, inv)
        self.assertEqual(st, {"a": "assignable", "b": "USED", "c": "RESERVED:hf8-01", "d": "unmarked", "v1": "USED",
                              "v2": "assignable", "k": "USED"})
        (self.d / "marks_state.json").write_text(json.dumps({"third_marker": True}), "utf-8")
        self.assertEqual(bv10.assignable(marks, inv)["a"], "unmarked")
        marks["a"]["C"] = U
        self.assertEqual(bv10.assignable(marks, inv)["a"], "assignable")

    def test_candidate_refs(self):
        items = [{"inv_id": "x", "kind": "fact", "home": ["doc1", 5], "key": None}]
        bundle = [{"id": "r1", "relevant": [{"doc_id": "doc1", "section_index": 6}]},
                  {"id": "r2", "relevant": [{"doc_id": "doc1", "section_index": 9}]}]
        self.assertEqual(bv10.candidate_refs(items, bundle, []), ["r1"])
        self.assertEqual(bv10.candidate_refs(items, bundle, [], widened={"doc1"}), ["r1", "r2"])


# ---------------------------------------------------------------- items 7-8 assignment
def inv_rows():
    rows = []
    for n in range(120):
        rows.append({"inv_id": f"lf-{n:03d}", "kind": "fact", "source": "lookup", "type": "lookup", "key": ["obj", "idx", n, None],
                     "home": ["doc1", n // 20], "tables": ["T7"], "attribute": ["name", "data_type"][n % 2],
                     "pdf_check": {"verdict": "gold"}})
    rows.append({**rows[0], "inv_id": "lf-dup"})  # same key as lf-000: a key is exclusive to one slot
    for n in range(30):
        rows.append({"inv_id": f"pf-{n:03d}", "kind": "fact", "source": "prose", "type": "prose", "home": ["doc2", n // 10],
                     "attribute": "x"})
    for n in range(8):
        rows.append({"inv_id": f"gc-{n:03d}", "kind": "clarify", "source": "gate", "topic_key": f"t{n // 2}"})
    return rows


class Assign(unittest.TestCase):
    def test_seeded_caps_and_exclusivity(self):
        inv = inv_rows()
        st = {i["inv_id"]: "assignable" for i in inv}
        a, b = bv10.assign(inv, st), bv10.assign(inv, st)
        self.assertEqual(a, b)  # seeded
        self.assertNotEqual(bv10.assign(inv, st, seed=1)["slots"], a["slots"])
        by = {i["inv_id"]: i for i in inv}
        keys = [tuple(by[s["inv_id"]]["key"]) for s in a["slots"] if by[s["inv_id"]].get("key")]
        self.assertEqual(len(keys), len(set(keys)))
        from collections import Counter
        secs = Counter(tuple(by[s["inv_id"]]["home"]) for s in a["slots"] if by[s["inv_id"]]["source"] == "prose")
        self.assertLessEqual(max(secs.values()), 3)
        lk = Counter(tuple(by[s["inv_id"]]["home"]) for s in a["slots"] if by[s["inv_id"]]["source"] == "lookup")
        self.assertLessEqual(max(lk.values()), 15)
        topics = [by[s["inv_id"]]["topic_key"] for s in a["slots"] if s["class"] == "clarify"]
        self.assertEqual(len(topics), len(set(topics)))
        f_slots = math.ceil(280 / 0.85)
        cells = Counter((",".join(by[s["inv_id"]].get("tables") or []), by[s["inv_id"]]["attribute"]) for s in a["slots"]
                        if s["set"] == "F" and by[s["inv_id"]].get("tables"))
        self.assertLessEqual(max(cells.values()), 0.15 * f_slots)
        ids = [s["inv_id"] for s in a["slots"]] + [r["inv_id"] for r in a["reserve"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(s["slot"].startswith("S") for s in a["slots"]) and all(r["slot"].startswith("R") for r in a["reserve"]))
        zh = sum(s["lang"] == "zh" for s in a["slots"])
        self.assertLessEqual(abs(zh - (len(a["slots"]) - zh)), 1)

    def test_pilot_slots_are_prefixed(self):
        inv = inv_rows()
        p = bv10.assign(inv, {i["inv_id"]: "assignable" for i in inv}, pilot=True)
        self.assertEqual(len(p["slots"]), 10)
        self.assertTrue(all(s["slot"].startswith("P") for s in p["slots"]))
        self.assertTrue(all(r["slot"].startswith("PR") for r in p["reserve"]))

    def test_unassignable_and_non_gold_never_drawn(self):
        inv = inv_rows()
        st = {i["inv_id"]: "assignable" for i in inv}
        st["lf-001"] = "USED"
        inv[2]["pdf_check"] = {"verdict": "mismatch"}
        a = bv10.assign(inv, st)
        ids = {s["inv_id"] for s in a["slots"]} | {r["inv_id"] for r in a["reserve"]}
        self.assertNotIn("lf-001", ids)
        self.assertNotIn("lf-002", ids)

    def test_allocate_formula(self):
        avail = {"i-cond": 100, "i-abstain": 5, "lookup": 200, "trap": 100, "clarify": 100, "abstain": 100, "pji-pass": 100,
                 "pji": 10, "cond": 50, "prose": 500, "table-gap": 500}
        out = bv10.allocate(avail)
        self.assertEqual(out["i-cond"], math.ceil(30 / 0.85))
        self.assertEqual(out["i-abstain"], 5)
        self.assertEqual(out["lookup"], math.ceil(60 / 0.85))
        f = sum(out[k] for k in ("lookup", "pji", "cond", "prose", "table-gap"))
        self.assertEqual(f, math.ceil(280 / 0.85))


# ---------------------------------------------------------------- item 11 checks
class Checks(unittest.TestCase):
    TOK = {"09-26=0": ["09-26 = 0", "09-26=0"], "09-26=1": ["09-26 = 1"]}

    def q(self, question, answer):
        return {"id": "S0001", "question": question, "answer_key": answer}

    def test_condition_rule(self):
        fam = {"cond": "family", "condition": "DEV"}
        self.assertEqual(bv10.condition_problems(self.q("What is it on DEV?", "1"), fam, "cond", self.TOK), [])
        self.assertTrue(bv10.condition_problems(self.q("What is it?", "1"), fam, "cond", self.TOK))
        mode = {"cond": "mode", "condition": "09-26=1"}
        self.assertEqual(bv10.condition_problems(self.q("When 09-26 = 1, what?", "1"), mode, "cond", self.TOK), [])
        self.assertTrue(bv10.condition_problems(self.q("When 09-26 = 0, what?", "1"), mode, "cond", self.TOK))
        scope = {"cond": "scope", "condition": "DEV,M0X", "applicability": {"families": ["DEV", "M0X"]}}
        self.assertEqual(bv10.condition_problems(self.q("On M0X?", "1"), scope, "cond", self.TOK), [])
        self.assertEqual(bv10.condition_problems(self.q("Which?", "DEV and M0X"), scope, "cond", self.TOK), [])
        self.assertTrue(bv10.condition_problems(self.q("Which?", "DEV only"), scope, "cond", self.TOK))

    def test_icond_inverse(self):
        k = {"value": [{"value": "RW", "cond": "family", "condition": "DEV"}, {"value": "RO", "cond": "family", "condition": "BVP"}]}
        self.assertEqual(bv10.condition_problems(self.q("Access of 6040h?", "DEV: RW; BVP: RO"), k, "i-cond", self.TOK), [])
        self.assertTrue(bv10.condition_problems(self.q("Access of 6040h on DEV?", "DEV: RW; BVP: RO"), k, "i-cond", self.TOK))
        self.assertTrue(bv10.condition_problems(self.q("Access of 6040h?", "RW"), k, "i-cond", self.TOK))

    def test_gate_labels(self):
        q = {"id": "S0001", "question": "x", "category": "ambiguous", "answerability": "ambiguous", "expected_gate": "CLARIFY",
             "relevant": [], "entities": {"products": []}, "forbidden_products": []}
        self.assertEqual(bv10.label_problems(q, {"class": "clarify"}), [])
        self.assertTrue(bv10.label_problems({**q, "expected_gate": "PASS"}, {"class": "clarify"}))

    def test_lang_and_notes(self):
        self.assertEqual(bv10.lang_problem({"id": "S1", "question": "額定電流", "notes": "lang:zh"}), [])
        self.assertTrue(bv10.lang_problem({"id": "S1", "question": "rated", "notes": "lang:zh"}))
        n = bv10.tool_notes({"notes": "lang:en role:sales junk:1"}, {"class": "cond", "set": "F"},
                            {"inv_id": "lf-x", "cond": "family"})
        self.assertEqual(set(n.split()), {"lang:en", "role:sales", "fact:lf-x", "type:cond", "cond:family"})


# ---------------------------------------------------------------- item 6e reconcile
class Reconcile(unittest.TestCase):
    def test_cases(self):
        slots = [{"slot": "S0001"}, {"slot": "S0002"}, {"slot": "S0003"}, {"slot": "R0001", "reserve": True},
                 {"slot": "R0002", "reserve": True, "drawn": True}]
        ent = [{"id": "S0002", "status": "dropped", "step": "recheck", "reason_code": "novelty", "matched_ref": "dev-1",
                "batch": "B1", "at": "1"},
               {"id": "S0003", "status": "unaskable", "at": "1"}]
        man = {"hf10-001": "S0001", "hf10-002": "R0002"}
        steps = [{"batch": "B1", "step": "recheck", "in": 3, "kept": 2, "dropped": 1, "flagged": 0, "at": "2"}]
        self.assertEqual(bv10.reconcile(slots, ent, {"B1": ["S0001", "S0002"]}, man, steps), [])
        self.assertTrue(bv10.reconcile(slots, ent, {}, {"hf10-002": "R0002"}, []))  # S0001 none
        self.assertTrue(bv10.reconcile(slots, ent, {}, {**man, "hf10-003": "S0002"}, []))  # two dispositions
        self.assertTrue(bv10.reconcile(slots, ent, {"B1": ["S0009"]}, man, []))  # orphan draft row
        self.assertTrue(bv10.reconcile(slots, ent, {}, {**man, "hf10-009": "S0099"}, []))  # manifest id with no slot
        bad = [dict(ent[0], matched_ref=None), ent[1]]
        self.assertTrue(bv10.reconcile(slots, bad, {}, man, []))
        self.assertTrue(bv10.reconcile(slots, ent, {}, man, [dict(steps[0], kept=1)]))  # equation
        self.assertTrue(bv10.reconcile(slots, ent, {}, man, [dict(steps[0], dropped=2, kept=1)]))  # ledger count
        self.assertEqual(bv10.agent_count_mismatch({"B1": {"recheck": {"kept": 2}}}, steps), [])
        self.assertTrue(bv10.agent_count_mismatch({"B1": {"recheck": {"kept": 3}}}, steps))


# ---------------------------------------------------------------- item 14 hf8 binding
class Hf8(Tmp):
    def test_binding_constant_and_refusal(self):
        self.assertEqual(gen1_sets.HF8_SHA256, "abee848d9474b7508dcfbd656afc5812cf4e8ef31639af423e69c8d61e3c5445")
        toy = self.d / "holdout_v7_fact.jsonl"
        with self.assertRaises(SystemExit):
            gen1_sets.hf8_check(toy)  # absent
        toy.write_text('{"id": "x"}\n', "utf-8")
        with self.assertRaises(SystemExit) as e:
            gen1_sets.hf8_check(toy)
        self.assertIn("hf8 refused", str(e.exception))
        with mock.patch.object(gen1_sets, "HF8_SHA256", gen1_sets.sha256_file(toy)):
            self.assertEqual(gen1_sets.hf8_check(toy), gen1_sets.sha256_file(toy))

    def test_pool_manifest_and_pool_check(self):
        m = bv10.pool_manifest(["hf8-1", "hf8-2", "hf8-3"], {"hf8-2": "dropped"}, gen1_sets.HF8_SHA256)
        self.assertEqual((m["eligible"], m["excluded"]), (["hf8-1", "hf8-3"], ["hf8-2"]))
        p = self.d / "Bench10_pool.json"
        p.write_text(json.dumps({**m, "hf8_sha256": "0" * 64}), "utf-8")
        with self.assertRaises(SystemExit):
            gen1_sets.pool_check(p, self.d / "absent.jsonl")

    def test_sealed_replay_v7b_refuses_a_mismatching_digest(self):
        root = self.d / "root"
        (root / "eval").mkdir(parents=True)
        (root / "eval" / "holdout_v7_fact.jsonl").write_text('{"id": "x", "question": "q"}\n', "utf-8")
        rp = root / "index" / "gpu-sealed-v7b" / "records.jsonl"
        rp.parent.mkdir(parents=True)
        rp.write_text("", "utf-8")
        with mock.patch.object(sealed_replay, "guard", lambda *a, **k: None):
            with self.assertRaises(SystemExit) as e:
                sealed_replay.SealedReplayBackend("v7b", root=root)
        self.assertIn("hf8 refused", str(e.exception))

    def test_hf8_condition_failures(self):
        inv = [{"inv_id": "lf-a", "kind": "fact", "cond": "family", "condition": "DEV"}]
        U = {"mark": "UNUSED", "matched_ref": None}
        R = {"mark": "RESERVED", "matched_ref": "hf8-1"}
        marks = {"lf-a": {"A": U, "B": R}}
        rows = {"hf8-1": {"id": "hf8-1", "question": "What is it?", "answer_key": "1"}}
        self.assertEqual(bv10.hf8_condition_failures(rows, inv, marks, {}), ["hf8-1"])
        rows["hf8-1"]["question"] = "What is it on DEV?"
        self.assertEqual(bv10.hf8_condition_failures(rows, inv, marks, {}), [])


# ---------------------------------------------------------------- item 17 Gate-2 rule
def g(gold, base, final, set_="G", cls=None):
    return {"set": set_, "gold": gold, "base": base, "final": final, "cls": cls}


class Gate2(unittest.TestCase):
    def test_order_and_bounds(self):
        rows = [g("ABSTAIN", "CLARIFY", "ABSTAIN")] * 9
        self.assertEqual(bv10.gate2_rule(rows)["outcome"], "uncertain")
        rows = [g("ABSTAIN", "CLARIFY", "ABSTAIN")] * 5 + [g("ABSTAIN", "CLARIFY", "CLARIFY")] * 5 + \
            [g("CLARIFY", "CLARIFY", "CLARIFY")] * 40
        r = bv10.gate2_rule(rows)
        self.assertEqual((r["E"], r["B"], r["L"], r["C_b"], r["L_bound"], r["outcome"]), (10, 5, 0, 40, 2, "met"))
        r = bv10.gate2_rule(rows[:-40] + [g("CLARIFY", "CLARIFY", "ABSTAIN")] * 3 + [g("CLARIFY", "CLARIFY", "CLARIFY")] * 37)
        self.assertEqual((r["L"], r["outcome"], r["hard_violation_named"]), (3, "not met", True))
        r = bv10.gate2_rule(rows[:-40] + [g("CLARIFY", "CLARIFY", "ABSTAIN")] * 2 + [g("CLARIFY", "CLARIFY", "CLARIFY")] * 38)
        self.assertEqual((r["L"], r["outcome"]), (2, "met"))  # B 5 >= L + 3 (boundary)
        b4 = [g("ABSTAIN", "CLARIFY", "ABSTAIN")] * 4 + [g("ABSTAIN", "CLARIFY", "CLARIFY")] * 6
        r = bv10.gate2_rule(b4 + [g("CLARIFY", "CLARIFY", "ABSTAIN")] * 2 + [g("CLARIFY", "CLARIFY", "CLARIFY")] * 38)
        self.assertEqual((r["B"], r["L"], r["outcome"], r["hard_violation_named"]), (4, 2, "not met", False))
        r = bv10.gate2_rule(rows + [g("PASS", "PASS", "ABSTAIN", set_="F")])
        self.assertEqual((r["N13"], r["outcome"]), (1, "not met"))
        r = bv10.gate2_rule(rows + [g("PASS", "PASS", "ABSTAIN", set_="I", cls="i-cond")])
        self.assertEqual((r["N13"], r["icond_pass_to_abstain"], r["outcome"]), (0, 1, "met"))
        r = bv10.gate2_rule(rows[:10] + [g("CLARIFY", "CLARIFY", "CLARIFY")] * 19 + [g("CLARIFY", "CLARIFY", "ABSTAIN")])
        self.assertEqual((r["L_bound"], r["outcome"]), (1, "met"))

    def test_gen1_gate2_rule_agrees(self):
        """Generation-1 item 16 (rebound by item 22) computes the same item 17 arithmetic as the tool."""
        import random
        import gen1
        rng = random.Random(7)
        lab = ("PASS", "CLARIFY", "ABSTAIN")
        for _ in range(300):
            rows = [{"id": f"x{i}", "set": rng.choice(("G", "G", "F", "hf8", "I")), "cls": rng.choice(("clarify", "i-cond", "fact")),
                     "lang": "zh", "gold": rng.choice(lab), "base": rng.choice(lab), "final": rng.choice(lab)}
                    for i in range(rng.randrange(0, 120))]
            a, b = bv10.gate2_rule(rows), gen1.gate2_rule(rows)
            for k in ("E", "B", "L", "C_b", "L_bound", "N13", "N13_pool", "icond_pass_to_abstain", "hard_violation_named", "outcome"):
                self.assertEqual(a[k], b[k], k)
        self.assertTrue(gen1.item17_text().startswith("17. **Gate-2 rule, restated under decision 16**"))

    def test_gen10_item17_is_the_restated_rule(self):
        p = gen1_sets.GEN10
        if not p.exists():
            self.skipTest("gen10 not installed")
        txt = p.read_text("utf-8")
        for s in ("E ≥ **10**", "L > min(2, ⌊C_b / 20⌋)", "B ≥ L + 3", "I-COND rows are excluded"):
            self.assertIn(s, txt)
        with mock.patch.object(bv10, "BASE", gen1_sets.BV10_DIR):
            item17 = bv10.gen10(check_hash=gen1_sets.GEN10_SHA256 is not None).ITEM17.strip("\n")
        self.assertIn(item17, (ROOT / "docs" / "MILESTONES.md").read_text("utf-8"))  # verbatim from the spec


# ---------------------------------------------------------------- item 8 gen10 binding and the stores
class Gen10(Tmp):
    def test_hash_and_spec_guard(self):
        with self.assertRaises(bv10.Refused):
            bv10.gen10()
        f = self.d / "gen10.py"
        f.write_text(f"SPEC = {bv10.SPEC!r}\n", "utf-8")
        with self.assertRaises(bv10.Refused) as e:
            bv10.gen10()
        self.assertIn("gen10_sha256_mismatch", str(e.exception))
        with mock.patch.object(gen1_sets, "GEN10_SHA256", bv10.sha_bytes(f.read_bytes())):
            self.assertEqual(bv10.gen10().SPEC, bv10.SPEC)
        f.write_text("SPEC = {}\n", "utf-8")
        with mock.patch.object(gen1_sets, "GEN10_SHA256", bv10.sha_bytes(f.read_bytes())):
            with self.assertRaises(bv10.Refused) as e:
                bv10.gen10()
        self.assertIn("gen10_spec_mismatch", str(e.exception))

    def test_installed_gen10_matches_h1(self):
        if gen1_sets.GEN10_SHA256 is None:
            self.skipTest("H1 not set")
        self.assertEqual(gen1_sets.sha256_file(gen1_sets.GEN10), gen1_sets.GEN10_SHA256)
        with gen1_sealed.watch() as hits:
            with mock.patch.object(bv10, "BASE", gen1_sets.BV10_DIR):
                mod = bv10.gen10()
        self.assertEqual(hits, [])
        self.assertEqual(mod.SPEC, bv10.SPEC)
        briefs = mod.every_brief()  # every role brief passes its banned-pattern self-check
        self.assertEqual(len(briefs), 19)
        for role, txt in briefs.items():  # the reply each brief asks for passes the relay grammar
            self.assertIn("reply: written", txt)
            labs = re.search(r"Reply labels: ([^.]*)\.", txt)[1].split(", ")
            self.assertTrue(bv10.relay_ok(", ".join(f"{x}: 3" for x in labs)), role)
            for cmd in re.findall(r"eval/bv10\.py ([a-z0-9-]+)", txt):
                self.assertIn(cmd, bv10.COMMANDS, role)

    def test_bv10_bound_unbound_before_assign(self):
        st = gen1_sets.bv10_bound()
        self.assertFalse(st["h2"])
        self.assertFalse(st["bound"])

    def test_bench10_sealed_stat_only(self):
        root = self.d / "r"
        (root / "eval" / "results").mkdir(parents=True)
        st = gen1_sets.bench10_sealed(root)
        self.assertFalse(st["sealed"])
        self.assertEqual(len([w for w in st["why"] if "not sealed" in w]), 3)


# ---------------------------------------------------------------- regressions from the code review (2026-10-29)
class ReviewFixes(Tmp):
    def test_pdf_paths_paired_per_document(self):
        docs = json.loads((ROOT / "corpus.json").read_text("utf-8"))["documents"]
        cur = {d["doc_id"]: str(ROOT / d["source_pdf"]) for d in docs if d.get("is_current") and d.get("enabled", True)}
        self.assertEqual(bv10.doc_pdfs(), cur)
        self.assertIn("canopen", cur)
        self.assertIn("mit", cur)
        b = bv10.pdf_batches([{"source": "lookup", "kind": "fact", "item": "1000h", "attribute": "name", "pages": [3],
                               "doc_id": d, "inv_id": f"lf-{d}", "condition": None} for d in ("canopen", "mit")])
        self.assertEqual([r["pdf"] for r in b[0]["records"].values()], [cur["canopen"], cur["mit"]])

    def test_drop_only_files_leave_negative_canaries_out(self):
        reg = {"c00000001": {"type": "pos", "ref": "dev-001"}, "c00000002": {"type": "neg", "ref": None}}
        dec = {"c00000001": {"action": "drop", "matched_ref": "dev-001"}}  # the brief lists drops only
        new, ent, c = bv10.apply_decisions("B1", "recheck", dec, [row("S0001")], {}, {"dev-001"}, set(), reg, "f")
        self.assertNotIn("void", c)
        self.assertEqual([e["id"] for e in ent], ["S0001"])
        self.assertEqual(bv10.canary_judge(reg, {}, listed_only=True), ["c00000001"])  # an unlisted positive still fails
        self.assertEqual(bv10.canary_judge(reg, {"c00000001": {"mark": "USED", "matched_ref": "dev-001"}}), ["c00000002"])

    def test_canary_body_id_stripped_and_shaped_like_the_batch(self):
        like = ["S0101", "S0102", "S0107"]
        reg = bv10.canary_register("recheck:B1", [{"type": "pos", "ref": "dev-001", "id": "S0102", "question": "a"},
                                                   {"type": "neg", "id": "S0101", "mid": "x"}], {"dev-001"}, like=like,
                                   known_ids=set(like))
        for cid, c in reg.items():
            self.assertNotIn("id", c["body"])
            self.assertNotIn("mid", c["body"])
            self.assertRegex(cid, r"^S\d{4}$")
            self.assertNotIn(cid, like)
        reg2 = bv10.canary_register("mark:M001:A", [{"type": "pos", "ref": "dev-001"}, {"type": "neg"}], {"dev-001"},
                                    like=["lf-0123456789ab"], known_ids=set())
        self.assertTrue(all(re_full(r"lf-[0-9a-f]{12}", k) for k in reg2))
        items = [{"mid": "S0101", "question": "q", "notes": "lang:en"}]
        mixed = bv10._mixed(items, reg, "x")
        self.assertEqual({tuple(sorted(r)) for r in mixed}, {("mid", "notes", "question")})

    def test_merge_reconciles_only_its_own_set(self):
        slots = [{"slot": "S0001", "set": "F"}, {"slot": "S0002", "set": "G"}]
        self.assertEqual(bv10.reconcile(slots, [], {}, {"hf10-001": "S0001"}, [], only_set="F"), [])
        self.assertTrue(bv10.reconcile(slots, [], {}, {"hf10-001": "S0001"}, []))  # the final, all-set reconcile still sees G

    def test_iabstain_key_resolved_to_the_lookup_identity(self):
        facts = [{"key": ["object", "obj", 0x1000, None], "source": "lookup", "doc_id": "canopen", "section_index": 7,
                  "item": "1000h"},
                 {"key": ["emcy_code", "emcy", 0x1000, None], "source": "lookup", "doc_id": "canopen", "section_index": 9,
                  "item": "1000h"}]
        r = bv10.key_resolver(facts)
        self.assertEqual(r("1000h", "canopen", 7), ["object", "obj", 0x1000, None])
        self.assertEqual(r("0x1000", "canopen", 9), ["emcy_code", "emcy", 0x1000, None])
        self.assertIsNone(r("6040h", "canopen", 7))
        audit = {"IA1": {"absent": True, "forms": ["a", "b", "c"], "langs": ["zh", "en"],
                         "documents": ["canopen", "mit", "pji57", "pji78", "pji106"]}}
        cands = [{"cid": "IA1", "key": "1000h", "doc_id": "canopen", "section_index": 7, "attribute": "unit", "topic": "unit"},
                 {**{"cid": "IA1", "key": "6040h", "doc_id": "canopen", "section_index": 7, "attribute": "x", "topic": "x"}}]
        out, c = bv10.gate_add("i-abstain", cands, audit, r)
        self.assertEqual((len(out), c["key_unresolved"]), (1, 1))
        self.assertEqual(out[0]["key"], ["object", "obj", 0x1000, None])
        self.assertEqual(out[0]["key_written"], "1000h")

    def test_reserve_draw_keeps_key_exclusivity(self):
        inv = {"a": {"inv_id": "a", "key": ["o", "obj", 1, None], "home": ["d", 1], "source": "lookup"},
               "b": {"inv_id": "b", "key": ["o", "obj", 1, None], "home": ["d", 1], "source": "lookup"},
               "c": {"inv_id": "c", "key": ["o", "obj", 2, None], "home": ["d", 1], "source": "lookup"},
               "x": {"inv_id": "x", "key": ["o", "obj", 9, None], "home": ["d", 2], "source": "lookup"}}
        rows = [{"slot": "S0001", "class": "lookup", "inv_id": "a"}, {"slot": "S0002", "class": "lookup", "inv_id": "x"},
                {"slot": "R0001", "class": "lookup", "inv_id": "b", "reserve": True},
                {"slot": "R0002", "class": "lookup", "inv_id": "c", "reserve": True}]
        st = {"S0002": "unaskable"}
        used = {"a", "x"}
        self.assertEqual(bv10.draw_reserve("S0002", rows, st, used, inv)["slot"], "R0002")  # b shares S0001's key

    def test_allocate_counts_pji_once(self):
        avail = {"pji-pass": 50, "pji": 50, "lookup": 0, "cond": 0, "prose": 1000, "table-gap": 0}
        out = bv10.allocate(avail)
        self.assertEqual(out["pji-pass"], math.ceil(15 / 0.85))
        self.assertEqual(out["pji"], 50 - out["pji-pass"])
        self.assertEqual(out["pji"] + out["prose"], math.ceil(280 / 0.85))

    def test_unsettled_is_a_terminal_drop(self):
        _, ent, _ = bv10.apply_decisions("B1", "adjudicate", {"S0001": {"action": "unsettled"}}, [row("S0001")], {}, set(),
                                         set(), None, "f")
        self.assertEqual((ent[0]["status"], ent[0]["reason_code"]), ("dropped", "verify-unsettled"))
        slots = [{"slot": "S0001", "set": "F"}]
        self.assertEqual(bv10.reconcile(slots, [dict(ent[0], at="1")], {}, {}, []), [])

    def test_marker_b_sees_reserved_and_c_sees_double_unused(self):
        reg = {"c00000001": {"type": "pos", "ref": "dev-001"}, "c00000002": {"type": "neg", "ref": None}}
        can = {"c00000001": {"mark": "USED", "matched_ref": "dev-001"}, "c00000002": {"mark": "UNUSED"}}
        batch = {"batch": "M001", "items": ["a", "b", "c"]}
        prior = {"a": {"A": "RESERVED"}, "b": {"A": "USED"}, "c": {"A": "UNUSED"}}
        out, _ = bv10.mark_apply(batch, "B", {**can, "a": {"mark": "UNUSED"}, "c": {"mark": "UNUSED"}}, prior, {"dev-001"},
                                 set(), reg)
        self.assertEqual(set(out), {"a", "c"})
        U = {"mark": "UNUSED"}
        marks = {"a": {"A": U, "B": U}, "b": {"A": U}}
        (self.d / "marks_state.json").write_text(json.dumps({"third_marker": True}), "utf-8")
        self.assertTrue(bv10.c_input(marks, "a"))
        self.assertFalse(bv10.c_input(marks, "b"))

    def test_relock_over_a_mismatch_needs_unlock(self):
        a = self.d / "a.txt"
        a.write_text("one", "utf-8")
        with mock.patch.object(bv10, "lock_paths", lambda: {"a": a}):
            self.quiet(bv10.lock, "2026-10-29")
            a.write_text("two", "utf-8")
            with self.assertRaises(bv10.Refused):
                bv10.lock("2026-10-29")
            self.quiet(bv10.unlock, "2026-10-29", "tool fix")
            self.quiet(bv10.lock, "2026-10-29")
            bv10.lock_check()

    def test_relay_refuses_words_and_content_labels(self):
        for t in ("items: open-loop", "id: U32", "ids: [max-Torque, int-Hello]", "value: 3000", "topic: rated-torque"):
            self.assertFalse(bv10.relay_ok(t), t)
        self.assertTrue(bv10.relay_ok("ids: [S0001, RX0002, lf-0a1b2c3d4e5f, hg8-G02-01, hf10-001, hf8-012, pv-0001, hi9-007]"))
        self.assertTrue(bv10.relay_ok("reason: unaskable-value-unclear"))

    def test_icond_needs_every_value_fact_gold(self):
        inv = inv_rows()[:3]
        inv[1]["pdf_check"] = {"verdict": "unsettled:other-condition-row"}
        ic = {"inv_id": "lc-1", "kind": "i-cond", "source": "lookup", "type": "i-cond", "key": ["obj", "idx", 500, None],
              "home": ["doc1", 9], "value": [{"inv_id": inv[0]["inv_id"]}, {"inv_id": inv[1]["inv_id"]}]}
        a = bv10.assign(inv + [ic], {i["inv_id"]: "assignable" for i in inv + [ic]})
        self.assertNotIn("lc-1", {s["inv_id"] for s in a["slots"]} | {r["inv_id"] for r in a["reserve"]})

    def test_released_reserve_ids_are_stable(self):
        (self.d / "released.json").write_text(json.dumps({"lf-zzz": "RX0001"}), "utf-8")
        with mock.patch.object(bv10, "inventory", lambda: [
                {"inv_id": "lf-aaa", "kind": "fact", "source": "prose", "type": "prose"},
                {"inv_id": "lf-zzz", "kind": "fact", "source": "prose", "type": "prose"}]), \
                mock.patch.object(bv10, "status_map", lambda: {"hf8-1": "dropped"}):
            (self.d / "inventory.jsonl").write_text("", "utf-8")
            R, U = {"mark": "RESERVED", "matched_ref": "hf8-1"}, {"mark": "UNUSED", "matched_ref": None}
            (self.d / "marks.json").write_text(json.dumps({"lf-aaa": {"A": R, "B": U}, "lf-zzz": {"A": R, "B": U}}), "utf-8")
            out = bv10.released_reserve([])
        self.assertEqual({r["inv_id"]: r["slot"] for r in out}, {"lf-zzz": "RX0001", "lf-aaa": "RX0002"})


class ReviewFixes2(Tmp):
    """Re-review 2026-10-29 (reviews/2026-10-29-Benchmark10-phase1-rereview.md) items for eval/bv10.py."""

    # -- relay vocabulary accepts what the tool itself says; ID_TOKEN accepts only the forms the tool mints
    def test_every_say_label_and_kind_value_passes_the_relay(self):
        import ast
        tree = ast.parse(Path(bv10.__file__).read_text("utf-8"))
        labels, positional = set(), set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "say":
                labels |= {k.arg for k in n.keywords if k.arg}
                positional |= {a.value for a in n.args if isinstance(a, ast.Constant)}
        self.assertGreater(len(labels), 40)
        for lb in sorted(labels):
            self.assertTrue(bv10.relay_ok(f"{lb}: 1"), lb)
        for t in sorted(positional):
            self.assertTrue(bv10.relay_ok(t), t)
        kinds = {k.replace("-", "") for k in bv10.APPLY_KINDS + bv10.COMPARE_KINDS + bv10.GATE_KINDS + tuple(bv10.CLASS_SET)}
        kinds |= {"fact", "icond", "voided", "stopped", "assignable", "unmarked", "used", "unused", "reserved", "pass", "fail",
                  "ok", "na"}
        for v in sorted(kinds | set(bv10.SETS)):
            self.assertTrue(bv10.relay_ok(f"kind: {v}, set: {v}, status: {v}"), v)
        for lb in ("recheck", "unresolved", "unknown", "other"):
            self.assertTrue(bv10.relay_ok(f"{lb}: 1"), lb)

    def test_pdf_apply_output_passes_the_grammar_for_every_verdict(self):
        rows = [{"inv_id": f"lf-{n:012x}", "source": "lookup", "kind": "fact", "key": ["o", "obj", 1, None],
                 "attribute": "name", "value": v, "pages": [1]} for n, v in enumerate(("aa", "bb", "cc"))]
        rows.append({**rows[0], "inv_id": "lf-" + "f" * 12, "key": ["o", "obj", 2, None], "value": "dd"})
        out = {"r0": {"value": "aa", "found": True},  # gold
               "r1": {"value": "aa"},  # another row of the same key and attribute carries it: unsettled
               "r2": {"value": "zz"},  # wrong value
               "r3": {"value": "dd"},  # another key's value: wrong row
               "r9": {"value": "aa"}}  # a ref the map does not know
        refmap = {"r0": rows[0]["inv_id"], "r1": rows[1]["inv_id"], "r2": rows[2]["inv_id"], "r3": rows[0]["inv_id"],
                  "r9": "unknown-ref"}
        rows[1]["key"] = rows[0]["key"]
        c = bv10.apply_pdf(rows, refmap, out)
        self.assertTrue(any(k.startswith("unsettled:") for k in c) and "unknown" in c, dict(c))
        lookup = self.d / "inv" / "lookup.jsonl"
        lookup.parent.mkdir(parents=True)
        bv10.lsave(lookup, rows)
        bv10.jsave(self.d / "pdf" / "map.json", refmap)
        bv10.jsave(self.d / "out.json", out)
        with mock.patch.object(bv10, "lock_check"):
            _, text = self.quiet(bv10.cmd_pdf_apply, "out.json")
        self.assertNotIn("withheld", text)
        self.assertIn("unsettled_other_condition_row: 1", text)
        self.assertIn("unknown: 1", text)
        for verdict in ("excluded:header-defect", "excluded:wrong-column", "excluded:wrong-row", "excluded:wrong-value",
                        "unsettled:other-condition-row", "unknown"):
            self.assertTrue(bv10.relay_ok(f"{bv10._pdf_label(verdict)}: 3"), verdict)

    def test_id_token_admits_only_minted_id_forms(self):
        for t in ("hf10-001", "hg10-120", "hi9-007", "hf8-012", "hg8-044", "hg8-G02-01", "lf-0a1b2c3d4e5f", "lc-" + "0" * 12,
                  "pf-" + "a" * 12, "gc-" + "1" * 12, "gt-" + "b" * 12, "ga-" + "2" * 12, "gi-" + "c" * 12, "pv-0001",
                  "S0001", "P0010", "R0003", "RX0002", "PR0001", "X01", "M012", "W003", "P01", "c" + "0" * 8):
            self.assertTrue(bv10.relay_ok(f"ids: [{t}]"), t)
        for t in ("rpm-3000", "mode-8", "max-T1", "u-12", "hf11-001", "hg8-G2-1", "lf-abc", "lf-" + "g" * 12,
                  "pv-1", "zz-0001", "bv2-031", "dev-001", "lf-0a1b2c3d4e5f-1"):
            self.assertFalse(bv10.relay_ok(f"id: {t}"), t)
            self.assertFalse(bv10.relay_ok(f"ids: [S0001, {t}]"), t)

    # -- item 7c caps on reserve draws and spares
    @staticmethod
    def _f_item(n, attr="access", table="T6"):
        return {"inv_id": f"x{n}", "kind": "fact", "type": "lookup", "source": "lookup", "tables": [table], "attribute": attr,
                "key": ["o", "obj", n, None], "home": ["d", n]}

    @staticmethod
    def _gate_item(i, topic, kind="clarify"):
        return {"inv_id": i, "kind": kind, "type": kind, "gate_kind": kind, "source": "gate", "topic_key": topic,
                "home": ["d", 1], "key": None}

    def test_caps_ok_applies_the_f_cell_share(self):
        cap = int(bv10.SPEC["caps"]["cell_share"] * math.ceil(bv10.SPEC["f_total"] / bv10.SPEC["survival"]))  # 49 of 330
        inv = {f"x{n}": self._f_item(n) for n in range(1, cap + 3)}
        rows = [{"slot": f"S{n:04d}", "class": "lookup", "set": "F", "inv_id": f"x{n}"} for n in range(1, cap)]
        caps = bv10.live_caps(rows, {}, inv)
        self.assertEqual(caps["cells"][("T6", "access")], cap - 1)
        self.assertTrue(bv10.caps_ok(inv[f"x{cap}"], caps))  # the cap-th item still fits
        bv10._take(inv[f"x{cap}"], caps, "lookup")
        self.assertFalse(bv10.caps_ok(inv[f"x{cap + 1}"], caps))
        self.assertTrue(bv10.caps_ok(self._f_item(900, attr="name"), caps))  # another cell
        self.assertTrue(bv10.caps_ok(inv[f"x{cap + 1}"], caps, "pji-pass"))  # a G slot does not count in the F cell share
        reserve = [{"slot": "R0001", "class": "lookup", "set": "F", "reserve": True, "inv_id": f"x{cap + 1}"},
                   {"slot": "R0002", "class": "lookup", "set": "F", "reserve": True, "inv_id": "y1"}]
        inv["y1"] = self._f_item(901, attr="name")
        rows = [{"slot": f"S{n:04d}", "class": "lookup", "set": "F", "inv_id": f"x{n}"} for n in range(1, cap + 1)]
        rows += [{"slot": "S9999", "class": "lookup", "set": "F", "inv_id": "x1"}] + reserve
        self.assertEqual(bv10.draw_reserve("S9999", rows, {"S9999": "unaskable"}, {f"x{n}" for n in range(1, cap + 1)}, inv)["slot"],
                         "R0002")

    def _assign_files(self, rows, draws=()):
        bv10.lsave(self.d / "assign.jsonl", rows)
        bv10.lsave(self.d / "draws.jsonl", list(draws))

    def test_caps_ok_one_clarify_abstain_item_per_topic_key(self):
        inv = {"c1": self._gate_item("c1", "rated-current"), "c2": self._gate_item("c2", "rated-current"),
               "c3": self._gate_item("c3", "max-speed"), "a1": self._gate_item("a1", "rated-current", "abstain"),
               "t1": {**self._gate_item("t1", "rated-current", "trap"), "kind": "fact"}}
        rows = [{"slot": "S0001", "class": "clarify", "set": "G", "inv_id": "c1"}]
        caps = bv10.live_caps(rows, {}, inv)
        self.assertEqual(caps["topics"], {"rated-current"})
        self.assertFalse(bv10.caps_ok(inv["c2"], caps))
        self.assertTrue(bv10.caps_ok(inv["c3"], caps))
        self.assertFalse(bv10.caps_ok(inv["a1"], caps, "abstain"))
        self.assertTrue(bv10.caps_ok(inv["t1"], caps, "trap"))  # trap rows are not under the CLARIFY / ABSTAIN key cap
        self.assertIsNone(bv10.draw_reserve("S0002", rows + [
            {"slot": "S0002", "class": "clarify", "set": "G", "inv_id": "c3"},
            {"slot": "R0001", "class": "clarify", "set": "G", "reserve": True, "inv_id": "c2"}],
            {"S0002": "unaskable"}, {"c1", "c3"}, inv))
        # spare: the first reserve item of a taken topic is skipped, and the pick itself closes its topic
        rows = rows + [{"slot": "R0001", "class": "clarify", "set": "G", "reserve": True, "inv_id": "c2"},
                       {"slot": "R0002", "class": "clarify", "set": "G", "reserve": True, "inv_id": "c3"},
                       {"slot": "R0003", "class": "clarify", "set": "G", "reserve": True, "inv_id": "c4"}]
        inv["c4"] = self._gate_item("c4", "max-speed")
        self._assign_files(rows)
        with mock.patch.object(bv10, "lock_check"), mock.patch.object(bv10, "inventory", lambda: list(inv.values())):
            self.quiet(bv10.cmd_spare, "G", 0, 10)
        self.assertEqual([d["slot"] for d in bv10.lload(self.d / "draws.jsonl")], ["R0002"])

    # -- cmd_replace keeps lang and role when the replaced slot is itself a reserve draw
    def test_replace_of_a_drawn_reserve_slot_keeps_lang_and_role(self):
        inv = {i: {"inv_id": i, "kind": "fact", "type": "lookup", "source": "lookup", "key": ["o", "obj", n, None],
                   "home": ["d", n]} for n, i in enumerate("abcd", 1)}
        rows = [{"slot": "S0001", "class": "lookup", "set": "F", "inv_id": "a", "lang": "zh", "role": "sales"},
                {"slot": "R0001", "class": "lookup", "set": "F", "reserve": True, "inv_id": "b"},
                {"slot": "R0002", "class": "lookup", "set": "F", "reserve": True, "inv_id": "c"}]
        draws = [{"slot": "R0001", "class": "lookup", "set": "F", "inv_id": "b", "reserve": False, "drawn": True,
                  "replaces": "S0001", "lang": "zh", "role": "sales"}]
        self._assign_files(rows, draws)
        bv10.ledger_add([{"id": "S0001", "status": "unaskable", "step": "writer", "reason_code": "unaskable-no-question"},
                         {"id": "R0001", "status": "unaskable", "step": "writer", "reason_code": "unaskable-no-question"}])
        with mock.patch.object(bv10, "lock_check"), mock.patch.object(bv10, "inventory", lambda: list(inv.values())):
            self.quiet(bv10.cmd_replace, "R0001")
        d = bv10.lload(self.d / "draws.jsonl")[-1]
        self.assertEqual((d["slot"], d["replaces"], d["lang"], d["role"]), ("R0002", "R0001", "zh", "sales"))

    # -- G tripwire counts the held batch
    def test_set_batches_include_held_and_the_tripwire_counts_it(self):
        slots = {"S0001": {"set": "G"}, "S0002": {"set": "G"}, "hg8-G01-01": {"set": "G", "held": True},
                 "S0003": {"set": "F"}}
        set_slots = {k for k, v in slots.items() if v["set"] == "G"}
        sb = {"W001": ["S0001", "S0002"], "W002": ["S0003"]}
        self.assertEqual(bv10._set_batches(set_slots, slots, sb), {"W001", "held"})
        self.assertEqual(bv10._set_batches({"S0003"}, slots, sb), {"W002"})  # F has no held rows
        steps = [{"batch": "W001", "step": "recheck", "dropped": 22}, {"batch": "held", "step": "recheck", "dropped": 5}]
        self.assertTrue(bv10.tripwire(steps, 119, bv10._set_batches(set_slots, slots, sb)))  # 27 / 119 = 22.7 %
        self.assertFalse(bv10.tripwire(steps, 119, {"W001"}))  # 22 / 119 = 18.5 %: what the tool computed before

    # -- novelty steps refuse unsettled
    def test_novelty_kinds_refuse_unsettled(self):
        reg = {"c00000001": {"type": "pos", "ref": "dev-001"}, "c00000002": {"type": "neg", "ref": None}}
        can = {"c00000001": {"action": "drop", "matched_ref": "dev-001"}, "c00000002": {"action": "keep"}}
        for kind in bv10.NOVELTY_KINDS:
            with self.assertRaises(bv10.Refused, msg=kind):
                bv10.apply_decisions("B1", kind, {**can, "S0001": {"action": "unsettled"}}, [row("S0001")], {}, {"dev-001"},
                                     set(), reg, "f")
        # the verify steps keep it: a terminal drop with reason verify-unsettled (item 6e)
        _, ent, _ = bv10.apply_decisions("B1", "adjudicate", {"S0001": {"action": "unsettled"}}, [row("S0001")], {}, set(),
                                         set(), None, "f")
        self.assertEqual(ent[0]["reason_code"], "verify-unsettled")

    # -- canary ids keep the shape of the real ids
    def test_canary_ids_follow_the_alphabet_of_the_real_ids(self):
        cases = {"hf8-": ([f"hf8-{n:03d}" for n in range(1, 13)], r"hf8-\d{3}"),
                 "hg8-": ([f"hg8-G{g:02d}-{n:02d}" for g in (2, 3) for n in range(1, 8)], r"hg8-G0[23]-\d{2}"),
                 "hi9-": ([f"hi9-{n:03d}" for n in range(1, 30)], r"hi9-\d{3}"),
                 "lf-": (["lf-0a1b2c3d4e5f", "lf-ffeedd001122", "lf-9876543210ab", "lf-123456789012"], r"lf-[0-9a-f]{12}"),
                 "S": ([f"S{n:04d}" for n in range(101, 111)], r"S\d{4}")}
        for name, (like, pat) in cases.items():
            seen = set()
            for seed in range(60):
                cid = bv10._canary_id(random.Random(seed), like, set(like))
                self.assertTrue(re_full(pat, cid), cid)
                self.assertNotIn(cid, like)
                seen.add(cid)
            if name != "lf-":
                self.assertFalse(any(re.search("[a-f]", c.split("-")[-1]) for c in seen if "-" in c), name)
        reg = bv10.canary_register("recheck:hf8", [{"type": "pos", "ref": "dev-001"}, {"type": "neg"}], {"dev-001"},
                                   like=cases["hf8-"][0], known_ids=set(cases["hf8-"][0]))
        self.assertTrue(all(re_full(r"hf8-\d{3}", k) for k in reg), list(reg))


class ReviewFixes3(Tmp):
    """Round 3 (reviews/2026-10-29-Benchmark10-phase1-rereview-r3.md): exact id widths; every refusal and error text relays."""

    def test_id_widths_are_the_minted_ones(self):
        for t in ("S0001", "P0001", "R0012", "PR0003", "RX0004", "M012", "W003", "X07", "P01"):
            self.assertTrue(bv10.relay_ok(f"ids: [{t}]"), t)
        for t in ("M12", "M0123", "W12", "X1234", "X123", "X1", "S12", "S123", "S00001", "R12", "RX12", "PR123", "P123", "P1",
                  "P12345"):
            self.assertFalse(bv10.relay_ok(f"ids: [{t}]"), t)

    def test_every_refused_and_systemexit_message_passes_the_relay(self):
        import ast

        def render(n):  # placeholders stand for a number, an id or a batch name
            if isinstance(n, ast.Constant):
                return str(n.value)
            if isinstance(n, ast.JoinedStr):
                return "".join(render(v) for v in n.values)
            if isinstance(n, ast.FormattedValue):
                return "1"
            if isinstance(n, ast.BinOp):
                return render(n.left) + render(n.right)
            return "G"
        tree = ast.parse(Path(bv10.__file__).read_text("utf-8"))
        msgs = []
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and getattr(n.func, "id", None) in ("Refused", "SystemExit") and n.args:
                msgs.append((n.lineno, render(n.args[0])))
        self.assertGreater(len(msgs), 50)
        for line, m in msgs:
            self.assertTrue(bv10.relay_ok(m), f"line {line}: {m}")
        for code in ("lock_needs_unlock", "used_needs_matched_reference", "held_rows_already_present", "canary_id_exhausted",
                     "undropped_needs_date_reason", "reference_files_missing", "reference_file_differs", "tripwire"):
            self.assertTrue(bv10.relay_ok(f"refused: {code}"), code)

    def test_tripwire_stop_carries_counts_through_main(self):
        steps = [{"batch": "W001", "step": "recheck", "dropped": 22}, {"batch": "held", "step": "recheck", "dropped": 5}]
        with self.assertRaises(bv10.Refused) as cm:
            bv10.tripwire_check(steps, 119, {"W001", "held"}, "G")
        self.assertEqual(str(cm.exception.code), "refused: tripwire, set: G, dropped: 27, rows: 119")
        self.assertIsNone(bv10.tripwire_check(steps, 119, {"W001"}, "G"))
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), mock.patch("sys.stderr", err), mock.patch.dict(
                bv10.COMMANDS, {"merge": lambda a: bv10.tripwire_check(steps, 119, {"W001", "held"}, "G")}):
            self.assertEqual(bv10.main(["merge", "G"]), 1)
        self.assertEqual(err.getvalue().strip(), "refused: tripwire, set: G, dropped: 27, rows: 119")
        self.assertFalse((self.d / "relay.json").exists())

    def test_error_names_pass_from_a_fixed_allowlist(self):
        def run(exc):
            err = io.StringIO()
            with redirect_stdout(io.StringIO()), mock.patch("sys.stderr", err), \
                    mock.patch.dict(bv10.COMMANDS, {"status": lambda a: (_ for _ in ()).throw(exc)}):
                self.assertEqual(bv10.main(["status"]), 1)
            return err.getvalue().strip()
        self.assertEqual(run(KeyError("secret")), "error: KeyError")
        self.assertEqual(run(ValueError("secret")), "error: ValueError")
        self.assertEqual(run(json.JSONDecodeError("x", "y", 0)), "error: JSONDecodeError")

        class SecretPasswordError(Exception):
            pass
        self.assertEqual(run(SecretPasswordError("x")), "error: other")
        self.assertEqual(run(RuntimeError("x")), "error: other")
        for n in bv10.ERROR_NAMES:
            self.assertTrue(bv10.relay_ok(f"error: {n}"), n)
        self.assertFalse((self.d / "relay.json").exists())


# ---------------------------------------------------------------- pilot mode is self-contained (claude_2 rulings 2-4, 2026-10-29)
def _load_gen10(src: Path, base: Path, pilot: bool):
    """Exec gen10's bytes with BV10_DIR = base and BV10_PILOT set or unset (as bv10.gen10() does for the hashed file)."""
    import os
    import types
    env = {"BV10_DIR": str(base)} | ({"BV10_PILOT": "1"} if pilot else {})
    with mock.patch.dict(os.environ, env):
        os.environ.pop("BV10_OUT", None)
        if not pilot:
            os.environ.pop("BV10_PILOT", None)
        mod = types.ModuleType("gen10_t")
        exec(compile(src.read_bytes(), str(src), "exec"), mod.__dict__)
    return mod


def _every_brief_kind(g) -> dict[str, str]:
    """Every brief gen10 can emit: each role with each variant of its arguments."""
    out = {}

    def add(role, *a):
        out[f"{role}:{':'.join(a)}"] = g.build(role, list(a))
    for r, a in g.SAMPLE_ARGS.items():
        add(r, *a)
    for kind in ("clarify", "trap"):
        add("gateinv", kind)
    for mk in ("A", "B", "C"):
        add("marker", "M001", mk)
    for sc in ("generic", "pji57", "pji78", "pji106", "canopen", "mit"):
        add("proposal", sc, "20")
        add("absence", f"gate/abstain.{sc}.jsonl")
    add("absence", "gate/clarify.jsonl")
    add("absence", "gate/iabstain.jsonl")
    for key in ("mark:M001:A", "mark:M001:B", "recheck:W001", "topic:W001", "neardup:W001", "hf8-recheck:hf8"):
        add("canary", key)
    add("recheck", "hf8")
    add("markaudit", "voided")
    add("extraction", "X02", "2")
    add("pdfverify", "P03")
    return out


class PilotGen10(Tmp):
    SRC = gen1_sets.GEN10

    def setUp(self):
        super().setUp()
        if not self.SRC.exists():
            self.skipTest("gen10 not installed")
        self.base = self.d / "bv10"
        self.base.mkdir()

    def test_pilot_briefs_name_no_path_outside_the_pilot_dir(self):
        g = _load_gen10(self.SRC, self.base, True)
        briefs = _every_brief_kind(g)
        self.assertGreaterEqual(len(briefs), 40)
        pilot, n_paths, n_runs = str(self.base / "pilot"), 0, 0
        for kind, txt in briefs.items():
            for path in re.findall(re.escape(str(self.base)) + r"[^\s`'\")(,;]*", txt):
                n_paths += 1
                self.assertTrue(path == pilot or path.startswith(pilot + "/"), (kind, path))
            self.assertNotIn("/home/ben/dexmart-rag-sealed", txt, kind)
            for m in re.finditer(r"eval/bv10\.py", txt):  # every tool command of a pilot brief runs in pilot mode
                n_runs += 1
                self.assertTrue(txt[:m.start()].endswith("env -u PYTHONPATH BV10_PILOT=1 python3 "), kind)
        self.assertGreater(n_paths, 100)
        self.assertGreater(n_runs, 30)
        self.assertEqual(g.W, pilot)
        self.assertEqual(g.OUT, pilot + "/briefs")

    def test_full_mode_is_unchanged(self):
        g = _load_gen10(self.SRC, self.base, False)
        self.assertEqual(g.W, str(self.base))
        self.assertEqual(g.RUN, "cd /data/Dexmart/rag && env -u PYTHONPATH python3 eval/bv10.py")
        self.assertEqual(g.OUT, str(self.base / "briefs"))
        full = _every_brief_kind(g)
        for kind, txt in full.items():
            self.assertNotIn("BV10_PILOT", txt, kind)
            self.assertNotIn("/pilot", txt, kind)
            for path in re.findall(re.escape(str(self.base)) + r"[^\s`'\")(,;]*", txt):
                self.assertTrue(path == str(self.base) or path.startswith(str(self.base) + "/"), (kind, path))
        # the pilot briefs are the full briefs with the work dir moved and the pilot flag on the tool command, nothing else
        pilot = _every_brief_kind(_load_gen10(self.SRC, self.base, True))
        self.assertEqual(set(pilot), set(full))
        for kind, txt in full.items():
            expect = txt.replace(str(self.base), str(self.base / "pilot")).replace(
                "env -u PYTHONPATH python3", "env -u PYTHONPATH BV10_PILOT=1 python3")
            self.assertEqual(pilot[kind], expect, kind)
        # without BV10_DIR the work dir is still the real one
        import os
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("BV10_DIR", None)
            os.environ.pop("BV10_PILOT", None)
            import types
            mod = types.ModuleType("gen10_t2")
            exec(compile(self.SRC.read_bytes(), str(self.SRC), "exec"), mod.__dict__)
        self.assertEqual(mod.W, "/home/ben/dexmart-rag-sealed/bv10")

    def test_gen10_carries_the_tool_targets_and_a_spec_equal_to_it(self):
        g = _load_gen10(self.SRC, self.base, False)
        self.assertEqual(g.SPEC, bv10.SPEC)
        self.assertEqual(g.TARGET_S, bv10.proposal_targets())
        for n in (20, 4, 15, 40, 30):
            self.assertIn(str(n), g.PROPOSAL_VOLUME)
        self.assertIn("ceil(target_s / (y_s x 0.85))", g.PROPOSAL_VOLUME)

    def test_the_installed_gen10_is_the_pilot_aware_one(self):
        if gen1_sets.GEN10_SHA256 is None:
            self.skipTest("H1 not set")
        self.assertIn(b"BV10_PILOT", self.SRC.read_bytes())


class PilotCoverage(Tmp):
    """Rulings 3 and 4: in pilot mode agreement, inv-merge and used-topics cover the pilot's own batches and inventory."""

    def setUp(self):
        super().setUp()
        self.pilot = self.d / "pilot"
        self.batches = [{"batch": f"X0{n}", "sections": [["doc1", n]]} for n in range(1, 5)]
        for p in (self.pilot, self.d):
            bv10.jsave(p / "sections.json", self.batches)
        self.lc = mock.patch.object(bv10, "lock_check")
        self.lc.start()
        self.addCleanup(self.lc.stop)

    def run_in(self, pilot: bool, fn, *a):
        work = self.pilot if pilot else self.d
        with mock.patch.object(bv10, "PILOT", pilot), mock.patch.object(bv10, "WORK", work):
            return self.quiet(fn, *a)

    def extract(self, work: Path, batch: str, run: int, n: int = 2):
        rel = f"extract/{batch}.{run}.jsonl"
        rows = [{"doc_id": "doc1", "section_index": int(batch[1:]), "item": f"it{batch}{i}", "attribute": "a", "value": str(i),
                 "condition": None, "evidence": "e"} for i in range(n)]
        bv10.lsave(work / rel, rows)
        ok = bv10.jload(work / "extract_ok.json", {})
        ok[rel] = bv10.sha_bytes((work / rel).read_bytes())
        bv10.jsave(work / "extract_ok.json", ok)

    def test_pilot_agreement_covers_only_the_extracted_batches(self):
        self.extract(self.pilot, "X02", 1)
        self.extract(self.pilot, "X02", 2)
        r, out = self.run_in(True, bv10.cmd_agreement)
        self.assertEqual(r, 0)
        res = bv10.jload(self.pilot / "agreement.json")
        self.assertEqual((res["matched"], res["union"], res["rule"]), (2, 2, "single"))
        self.assertIn("agreement: 1.0000", out)

    def test_pilot_without_its_own_sections_refuses_by_name(self):
        (self.pilot / "sections.json").unlink()
        with self.assertRaises(bv10.Refused) as e:
            self.run_in(True, bv10.cmd_agreement)
        self.assertEqual(str(e.exception), "refused: sections_missing")

    def test_pilot_agreement_refuses_with_no_extraction_or_a_missing_second_run(self):
        with self.assertRaises(bv10.Refused) as e:
            self.run_in(True, bv10.cmd_agreement)
        self.assertEqual(str(e.exception), "refused: pilot_no_extraction")
        self.extract(self.pilot, "X02", 1)  # the one extracted batch is the seeded double batch: its second run is missing
        with self.assertRaises(bv10.Refused) as e:
            self.run_in(True, bv10.cmd_agreement)
        self.assertEqual(str(e.exception), "refused: double_extraction_missing, batch: X02")

    def test_pilot_agreement_below_the_floor_reports_double_all(self):
        self.extract(self.pilot, "X03", 1)
        rows = [{"doc_id": "doc1", "section_index": 3, "item": "zz", "attribute": "a", "value": "9", "condition": None,
                 "evidence": "e"}]
        bv10.lsave(self.pilot / "extract/X03.2.jsonl", rows)
        ok = bv10.jload(self.pilot / "extract_ok.json")
        ok["extract/X03.2.jsonl"] = bv10.sha_bytes((self.pilot / "extract/X03.2.jsonl").read_bytes())
        bv10.jsave(self.pilot / "extract_ok.json", ok)
        self.run_in(True, bv10.cmd_agreement)
        self.assertEqual(bv10.jload(self.pilot / "agreement.json")["rule"], "double_all")

    def test_pilot_inv_merge_covers_only_the_extracted_batches_full_mode_needs_all(self):
        for work in (self.pilot, self.d):
            self.extract(work, "X01", 1, n=3)
            bv10.jsave(work / "agreement.json", {"rule": "single"})
            bv10.lsave(work / "inv" / "lookup.jsonl", [])
        _, out = self.run_in(True, bv10.cmd_inv_merge)
        self.assertIn("tuples: 3", out)
        self.assertEqual(len(bv10.lload(self.pilot / "inv" / "prose.jsonl")), 3)
        with self.assertRaises(bv10.Refused) as e:  # full mode is unchanged: every batch must be extracted
            self.run_in(False, bv10.cmd_inv_merge)
        self.assertEqual(str(e.exception), "refused: extraction_missing, batch: X02")
        self.assertFalse((self.d / "inv" / "prose.jsonl").exists())

    def test_pilot_inv_merge_double_all_needs_two_runs_of_its_batches_only(self):
        self.extract(self.pilot, "X01", 1)
        bv10.jsave(self.pilot / "agreement.json", {"rule": "double_all"})
        bv10.lsave(self.pilot / "inv" / "lookup.jsonl", [])
        with self.assertRaises(bv10.Refused) as e:
            self.run_in(True, bv10.cmd_inv_merge)
        self.assertEqual(str(e.exception), "refused: extraction_missing, batch: X01")
        self.extract(self.pilot, "X01", 2)
        self.run_in(True, bv10.cmd_inv_merge)

    def gate_row(self, n: int, topic: str, **kw) -> dict:
        return {"inv_id": f"gc-{n:012x}", "kind": "clarify", "gate_kind": "clarify", "topic_key": topic, "source": "gate",
                "doc_id": "pji57", "section_index": 1, "home": ["pji57", 1], **kw}

    def test_pilot_used_topics_reads_the_pilot_inventory_after_inv_merge(self):
        rows = [self.gate_row(1, "tk-pilot"), self.gate_row(2, "tk-open")]
        bv10.lsave(self.pilot / "inv" / "prose.jsonl", [])
        bv10.lsave(self.pilot / "inv" / "gate.jsonl", rows)
        bv10.jsave(self.pilot / "marks.json", {rows[0]["inv_id"]: {"A": {"mark": "USED", "matched_refs": ["r1"]}}})
        # a full-dir hashed inventory with another USED topic must not leak into the pilot
        full = [self.gate_row(3, "tk-full")]
        bv10.lsave(self.d / "inventory.jsonl", full)
        (self.d / "inventory.sha256").write_text(bv10.sha_bytes((self.d / "inventory.jsonl").read_bytes()) + "\n")
        bv10.jsave(self.d / "marks.json", {full[0]["inv_id"]: {"A": {"mark": "USED", "matched_refs": ["r1"]}}})
        _, out = self.run_in(True, bv10.cmd_used_topics)
        self.assertIn("keys: 1", out)
        self.assertEqual(bv10.jload(self.pilot / "used_topics.json"), ["tk-pilot"])
        self.assertFalse((self.d / "used_topics.json").exists())

    def test_pilot_used_topics_prefers_the_hashed_pilot_inventory_and_needs_inv_merge(self):
        with self.assertRaises(bv10.Refused) as e:
            self.run_in(True, bv10.cmd_used_topics)
        self.assertEqual(str(e.exception), "refused: inv_merge_missing")
        rows = [self.gate_row(1, "tk-a")]
        bv10.lsave(self.pilot / "inv" / "prose.jsonl", [])
        bv10.lsave(self.pilot / "inventory.jsonl", rows)
        (self.pilot / "inventory.sha256").write_text(bv10.sha_bytes((self.pilot / "inventory.jsonl").read_bytes()) + "\n")
        bv10.jsave(self.pilot / "marks.json", {rows[0]["inv_id"]: {"A": {"mark": "USED", "matched_refs": ["r1"]}}})
        self.run_in(True, bv10.cmd_used_topics)
        self.assertEqual(bv10.jload(self.pilot / "used_topics.json"), ["tk-a"])

    def test_full_mode_used_topics_is_unchanged(self):
        rows = [self.gate_row(1, "tk-a")]  # no full inventory yet: the pilot marking's USED keys, written to the full dir
        bv10.lsave(self.pilot / "inventory.jsonl", rows)
        (self.pilot / "inventory.sha256").write_text(bv10.sha_bytes((self.pilot / "inventory.jsonl").read_bytes()) + "\n")
        bv10.jsave(self.pilot / "marks.json", {rows[0]["inv_id"]: {"A": {"mark": "USED", "matched_refs": ["r1"]}}})
        self.run_in(False, bv10.cmd_used_topics)
        self.assertEqual(bv10.jload(self.d / "used_topics.json"), ["tk-a"])
        self.assertFalse((self.pilot / "used_topics.json").exists())


class ProposalTargets(Tmp):
    """Ruling 2 (item 3e / 7d): target_s per scope and the proposal volume computed from the pilot yield."""

    def test_targets_are_each_scopes_share_of_the_item_7d_quotas_rounded_up(self):
        t = bv10.proposal_targets()
        self.assertEqual(t["abstain"], {"generic": 20, "pji57": 4, "pji78": 4, "pji106": 4, "canopen": 4, "mit": 4})
        self.assertEqual(t["i-abstain"], {"canopen": 15, "mit": 15})
        self.assertEqual(sum(t["abstain"].values()), 40)  # the class quota, with generic exactly the 0.5 maximum share
        self.assertEqual(sum(t["i-abstain"].values()), 30)
        self.assertEqual(t["abstain"]["generic"] / 40, bv10.SPEC["abstain_generic_max_share"])
        odd = {**bv10.SPEC, "priority": [["abstain", 41], ["i-abstain", 31]]}  # rounded up, never down
        t = bv10.proposal_targets(odd)
        self.assertEqual((t["abstain"]["generic"], t["abstain"]["mit"], t["i-abstain"]["mit"]), (21, 4, 16))

    def test_volume_formula_is_exact_capped_and_none_when_exhausted(self):
        from fractions import Fraction
        v = bv10.proposal_volume
        self.assertEqual(v(20, 0.5), math.ceil(20 / (0.5 * 0.85)))
        self.assertEqual(v(17, 1.0), 20)  # 17 / 0.85 is an exact integer: no float round-up to 21
        self.assertEqual(v(4, Fraction(1, 10)), 40)  # 4 / 0.085 = 47.06 -> capped at 10 x 4
        self.assertEqual(v(4, 0.25), 19)
        self.assertEqual(v(4, 1), 5)
        self.assertIsNone(v(4, 0))
        # Fraction-only case: 20 / (16/17 x 0.85) is exactly 25; naive float arithmetic gives 25.000000000000004 -> 26
        self.assertEqual(v(20, Fraction(16, 17)), 25)
        self.assertEqual(math.ceil(20 / ((16 / 17) * 0.85)), 26)
        self.assertIsNone(v(4, Fraction(0, 20)))

    def test_volume_plan_from_yields(self):
        y = {("abstain", "generic"): (10, 20), ("abstain", "mit"): (0, 20), ("abstain", "pji57"): (2, 20),
             ("i-abstain", "canopen"): (5, 10)}
        p = bv10.volume_plan(y)
        self.assertEqual(p["abstain"]["generic"], {"target": 20, "assignable": 10, "proposed": 20, "exhausted": False,
                                                       "volume": 48})
        self.assertIsNone(p["abstain"]["mit"]["volume"])
        self.assertTrue(p["abstain"]["mit"]["exhausted"])
        self.assertEqual(p["abstain"]["pji57"]["volume"], 40)
        self.assertEqual(p["i-abstain"]["canopen"]["volume"], math.ceil(15 / (0.5 * 0.85)))

    def pilot_inventory(self, assignable: dict[str, int], proposed: dict[str, int], unmarked: int = 0):
        pilot = self.d / "pilot"
        inv, marks, n = [], {}, 0
        for sc, k in assignable.items():
            for j in range(k + (unmarked if sc == "mit" else 0)):
                n += 1
                row = {"inv_id": f"ga-{n:012x}", "kind": "abstain", "gate_kind": "abstain", "scope": sc, "source": "gate",
                       "_src": f"gate/abstain.{sc}.jsonl", "topic_key": f"t{n}", "home": [None, None]}
                inv.append(row)
                if j < k:
                    marks[row["inv_id"]] = {"A": {"mark": "UNUSED"}, "B": {"mark": "UNUSED"}}
        for sc, c in proposed.items():
            bv10.lsave(pilot / "gate" / f"abstain.{sc}.jsonl", [{"cid": f"C{i}", "scope": sc} for i in range(c)])
        bv10.lsave(pilot / "inventory.jsonl", inv)
        (pilot / "inventory.sha256").write_text(bv10.sha_bytes((pilot / "inventory.jsonl").read_bytes()) + "\n")
        bv10.jsave(pilot / "marks.json", marks)

    def run_cmd(self, pilot: bool = True):
        with mock.patch.object(bv10, "lock_check"), mock.patch.object(bv10, "PILOT", pilot), \
                mock.patch.object(bv10, "WORK", self.d / "pilot" if pilot else self.d):
            return self.quiet(bv10.cmd_proposal_volume)

    def test_command_computes_the_full_round_count_per_scope_from_the_pilot_yield(self):
        scopes = bv10.PROPOSAL_SCOPES["abstain"]
        self.pilot_inventory({"generic": 10, "pji57": 2, "pji78": 5, "pji106": 3, "canopen": 20, "mit": 0},
                             dict.fromkeys(scopes, 20))
        _, out = self.run_cmd()
        self.assertNotIn("withheld", out)
        lines = {re.search(r"scope: (\w+)", ln)[1]: ln for ln in out.splitlines()}
        self.assertIn("count: 48", lines["generic"])  # y 0.5, target 20
        self.assertIn("count: 40", lines["pji57"])  # y 0.1: 48 capped at 10 x 4
        self.assertIn("count: 19", lines["pji78"])  # y 0.25
        self.assertIn("count: 32", lines["pji106"])  # y 0.15: 4 / 0.1275 = 31.4, rounded up, under the cap of 40
        self.assertIn("count: 5", lines["canopen"])  # y 1.0
        self.assertIn("exhausted: 1", lines["mit"])  # y 0: reported, no count
        plan = bv10.jload(self.d / "pilot" / "proposal_volume.json")["abstain"]
        self.assertEqual({s: r["volume"] for s, r in plan.items()},
                         {"generic": 48, "pji57": 40, "pji78": 19, "pji106": 32, "canopen": 5,
                          "mit": None})

    def test_command_refuses_outside_the_pilot_missing_proposals_and_unmarked_items(self):
        with self.assertRaises(bv10.Refused) as e:
            self.run_cmd(pilot=False)
        self.assertEqual(str(e.exception), "refused: not_pilot")
        scopes = bv10.PROPOSAL_SCOPES["abstain"]
        self.pilot_inventory({"generic": 1}, {k: 20 for k in scopes if k != "pji78"})
        with self.assertRaises(bv10.Refused) as e:
            self.run_cmd()
        self.assertEqual(str(e.exception), "refused: pilot_proposals_missing, scope: pji78")
        self.assertTrue(bv10.relay_ok(str(e.exception)))
        self.pilot_inventory({"generic": 1, "mit": 1}, dict.fromkeys(scopes, 20), unmarked=2)
        with self.assertRaises(bv10.Refused) as e:
            self.run_cmd()
        self.assertEqual(str(e.exception), "refused: unmarked_items, n: 2")

    def test_a_scope_counts_only_rows_taken_from_its_own_proposal_file(self):
        def row(n, src, scope, kind="abstain", **kw):
            return {"inv_id": f"ga-{n:012x}", "kind": kind, "gate_kind": kind, "scope": scope, "_src": src, "source": "gate", **kw}
        inv = [row(1, "gate/abstain.generic.jsonl", "generic"),
               row(2, "gate/abstain.pji57.jsonl", "pji57"),
               row(3, "gate/abstain.pji57.jsonl", "generic"),  # a pji57 proposal mislabelled generic: not generic's
               row(4, None, "pji57"),  # a systematic-source ABSTAIN row (no proposal file): not pji57's
               row(5, None, "pji57"),
               row(6, "gate/iabstain.jsonl", None, kind="i-abstain", doc_id="mit"),
               row(7, "gate/abstain.mit.jsonl", "mit", kind="abstain", doc_id="canopen")]  # doc_id is only an I-ABSTAIN scope
        asg = {i["inv_id"]: "assignable" for i in inv}
        y = bv10.proposal_yields(inv, asg, {("abstain", "generic"): 10, ("abstain", "pji57"): 10, ("abstain", "mit"): 10,
                                            ("i-abstain", "mit"): 5, ("i-abstain", "canopen"): 5})
        self.assertEqual(y[("abstain", "generic")], (1, 10))
        self.assertEqual(y[("abstain", "pji57")], (2, 10))
        self.assertEqual(y[("abstain", "mit")], (1, 10))
        self.assertEqual(y[("i-abstain", "mit")], (1, 5))
        self.assertEqual(y[("i-abstain", "canopen")], (0, 5))

    def test_more_assignable_than_proposed_is_refused(self):
        inv = [{"inv_id": f"ga-{n:012x}", "kind": "abstain", "gate_kind": "abstain", "scope": "mit",
                "_src": "gate/abstain.mit.jsonl", "source": "gate"} for n in range(3)]
        with self.assertRaises(bv10.Refused) as e:
            bv10.proposal_yields(inv, {i["inv_id"]: "assignable" for i in inv}, {("abstain", "mit"): 2})
        self.assertEqual(str(e.exception), "refused: assignable_exceeds_proposed, scope: mit")
        self.assertTrue(bv10.relay_ok(str(e.exception)))

    def test_nothing_proposed_prints_proposed_zero_and_exhausted_only_for_yield_zero(self):
        scopes = bv10.PROPOSAL_SCOPES["abstain"]
        self.pilot_inventory({"generic": 10, "mit": 0}, {**dict.fromkeys(scopes, 20), "canopen": 0})
        _, out = self.run_cmd()
        lines = {re.search(r"scope: (\w+)", ln)[1]: ln for ln in out.splitlines()}
        self.assertIn("proposed: 0", lines["canopen"])  # n = 0: no yield
        self.assertNotIn("exhausted", lines["canopen"])
        self.assertNotIn("count", lines["canopen"])
        self.assertIn("exhausted: 1", lines["mit"])  # y = 0 with n > 0
        self.assertIn("count: 48", lines["generic"])
        plan = bv10.jload(self.d / "pilot" / "proposal_volume.json")["abstain"]
        self.assertEqual((plan["canopen"]["exhausted"], plan["mit"]["exhausted"]), (False, True))

    def test_pool_refuses_in_the_pilot_before_any_write(self):
        with mock.patch.object(bv10, "lock_check"), mock.patch.object(bv10, "PILOT", True), \
                mock.patch.object(bv10, "WORK", self.d / "pilot"), \
                mock.patch.object(bv10, "_hf8", side_effect=AssertionError("reached")), \
                mock.patch.object(gen1_sets, "BENCH10_POOL", self.d / "pool_manifest.json"):
            with self.assertRaises(bv10.Refused) as e:
                bv10.cmd_pool()
        self.assertEqual(str(e.exception), "refused: pilot")
        self.assertTrue(bv10.relay_ok(str(e.exception)))
        self.assertEqual(sorted(p.name for p in self.d.rglob("*") if p.is_file()), [])

    def test_i_abstain_scopes_are_computed_when_the_pilot_proposed_them(self):
        scopes = bv10.PROPOSAL_SCOPES["abstain"]
        self.pilot_inventory({"generic": 20}, dict.fromkeys(scopes, 20))
        pilot = self.d / "pilot"
        inv = bv10.lload(pilot / "inventory.jsonl")
        ia = [{"inv_id": f"ga-{900 + j:012x}", "kind": "i-abstain", "gate_kind": "i-abstain", "doc_id": "canopen",
               "_src": "gate/iabstain.jsonl", "source": "gate", "topic_key": f"i{j}", "home": ["canopen", 1]} for j in range(4)]
        bv10.lsave(pilot / "inventory.jsonl", inv + ia)
        (pilot / "inventory.sha256").write_text(bv10.sha_bytes((pilot / "inventory.jsonl").read_bytes()) + "\n")
        marks = bv10.jload(pilot / "marks.json")
        marks.update({r["inv_id"]: {"A": {"mark": "UNUSED"}, "B": {"mark": "UNUSED"}} for r in ia})
        bv10.jsave(pilot / "marks.json", marks)
        bv10.lsave(pilot / "gate" / "iabstain.jsonl", [{"cid": f"IA{j}", "doc_id": d} for j, d in
                                                       enumerate(["canopen"] * 8 + ["mit"] * 4)])
        _, out = self.run_cmd()
        plan = bv10.jload(pilot / "proposal_volume.json")["i-abstain"]
        self.assertEqual(plan["canopen"]["volume"], math.ceil(15 / (0.5 * 0.85)))  # 4 assignable of 8 proposed
        self.assertIsNone(plan["mit"]["volume"])  # 0 of 4
        self.assertIn("kind: iabstain", out)


class CanaryBriefAndSpotCheck(Tmp):
    """claude_2 run 3 rulings 1 and 2 (2026-10-29): the mark canary brief is consistent with the marker rule (positives only
    from a reference that has an answer, negatives answerable by no reference in the candidate list), and the item 5d spot-check
    can be pointed at the voided canaries. Assertions name tokens, not sentences."""
    SRC = gen1_sets.GEN10

    def brief(self, key):
        if not self.SRC.exists():
            self.skipTest("gen10 not installed")
        base = self.d / "bv10"
        base.mkdir(exist_ok=True)
        return _load_gen10(self.SRC, base, False).build("canary", [key])

    def test_positive_canary_is_restricted_to_refs_that_have_an_answer(self):
        txt = self.brief("mark:M001:A")
        pos = next(x for x in txt.splitlines() if x.startswith("- pos:"))
        self.assertIn("refs list", pos)  # the reference comes from the marker's candidate list
        self.assertIn("must have an answer", pos)
        self.assertIn("never paraphrase a reference that has none", pos)
        rule = next(x for x in txt.splitlines() if x.startswith("A reference has an answer only when"))
        self.assertIn("expected_gate is PASS", rule)
        self.assertIn("answerability is answerable", rule)
        for gate in ("CLARIFY", "ABSTAIN", "ESCALATE"):
            self.assertIn(gate, rule)
        self.assertIn("kind is always fact", txt)  # a Gate kind would only be USED via a CLARIFY / ABSTAIN ref

    def test_negative_canary_must_match_no_ref_in_the_candidate_list(self):
        txt = self.brief("mark:M001:B")
        neg = next(x for x in txt.splitlines() if x.startswith("- neg:"))
        self.assertIn("no reference with an answer in the refs list", neg)
        self.assertIn("not only one reference", neg)  # not just the paired reference
        self.assertIn("none of them may ask", neg)
        # the writer reads what the marker reads: the batch entry's refs and both reference files
        self.assertIn("mark/batches.json", txt)
        self.assertIn("refs/bundle.jsonl", txt)
        self.assertIn("refs/reserved.jsonl", txt)
        self.assertIn("field refs", txt)

    def test_other_comparison_canary_briefs_are_unchanged(self):
        for key in ("recheck:W001", "topic:W001", "neardup:W001", "hf8-recheck:hf8"):
            txt = self.brief(key)
            self.assertIn("reserved.jsonl", txt, key)  # 2026-10-30 review: negatives must avoid every reference, so the writer reads both files
            self.assertNotIn("has an answer", txt, key)
            self.assertIn("with a different attribute or condition", txt, key)

    def test_voided_audit_brief_is_a_separate_mode(self):
        if not self.SRC.exists():
            self.skipTest("gen10 not installed")
        base = self.d / "bv10"
        base.mkdir(exist_ok=True)
        g = _load_gen10(self.SRC, base, False)
        plain, voided = g.build("markaudit", []), g.build("markaudit", ["voided"])
        self.assertNotEqual(plain, voided)
        self.assertIn("audit-apply audit/mark_out.json", voided)
        self.assertIn("mark/batches.json", voided)
        self.assertIn("has an answer", voided)
        self.assertIn("CORRECT|WRONG", voided)
        self.assertNotIn("SAME|SECTION", voided)
        self.assertIn("SAME|SECTION", plain)  # the plain item 5d audit brief is untouched

    def _void(self, key, ids_wrong=(), n=2):
        """Register canaries for `key` and void with the misjudged ids; returns the registration."""
        reg = bv10.canary_register(key, [{"type": "pos", "ref": "dev-001", "item": "a"}, {"type": "neg", "item": "b"},
                                         {"type": "neg", "item": "c"}], {"dev-001"})
        ids = sorted(reg)
        src = self.d / f"{key.replace(':', '_')}.json"
        src.write_text("{}", "utf-8")
        bv10.canary_void(key, src, ids[:n])
        return reg, ids[:n]

    def test_void_records_the_misjudged_canaries_and_audit_sample_targets_them(self):
        with mock.patch.object(bv10, "lock_check"):
            reg, bad = self._void("mark:M001:A")
            keep = bv10.canary_register("mark:M002:A", [{"type": "pos", "ref": "dev-001"}, {"type": "neg"}], {"dev-001"})
            self.assertEqual(bv10.voided_canaries(), {"mark:M001:A": sorted(bad)})
            self.assertTrue(set(bad) < set(reg))
            self.assertNotIn(bad[0], bv10.voided_canaries().get("mark:M002:A", []))
            out, line = self.quiet(bv10.cmd_audit_sample, "voided")
            mi = bv10.jload(self.d / "audit" / "mark_in.json")
            self.assertEqual((mi["items"], mi["canaries"]), ([], sorted(bad)))  # every voided canary, no items, no clean batch
            self.assertIn("canaries: 2", line)
            self.assertFalse(set(keep) & set(mi["canaries"]))
            with self.assertRaises(bv10.Refused):
                bv10.cmd_audit_sample("nonsense")
            with mock.patch.object(bv10, "inventory", return_value=[]), mock.patch.object(bv10, "assignable", return_value={}):
                bv10.jsave(self.d / "marks.json", {})
                self.quiet(bv10.cmd_audit_sample)  # the full audit sample always includes the voided canaries
            self.assertTrue(set(bad) <= set(bv10.jload(self.d / "audit" / "mark_in.json")["canaries"]))

    def test_audit_apply_attributes_a_void_to_the_writer_or_the_marker(self):
        with mock.patch.object(bv10, "lock_check"):
            _, bad1 = self._void("mark:M001:A")
            _, bad2 = self._void("mark:M003:A")
            res = {"items": {}, "canaries": {bad1[0]: "CORRECT", bad1[1]: "CORRECT", bad2[0]: "WRONG", bad2[1]: "CORRECT"}}
            (self.d / "audit").mkdir(exist_ok=True)
            bv10.jsave(self.d / "audit" / "mark_out.json", res)
            _, out = self.quiet(bv10.cmd_audit_apply, "audit/mark_out.json")
            lines = out.strip().splitlines()
            self.assertIn("batch: M001, marker: A, canaries: 2, wrong: 0, markers: 2, stopped: 1", lines[0])  # marker at fault on 2
            self.assertIn("batch: M003, marker: A, canaries: 2, wrong: 1, markers: 1, stopped: 0", lines[1])
            self.assertEqual(bv10.jload(self.d / "marks_state.json")["canary_spot"]["M001".join(("mark:", ":A"))]["markers"], 2)
            self.assertNotIn("audit", bv10.jload(self.d / "marks_state.json"))  # a canary-only file is not the item 5d audit
            bv10.jsave(self.d / "audit" / "short.json", {"items": {}, "canaries": {bad1[0]: "CORRECT"}})
            with self.assertRaises(bv10.Refused):  # a voided canary without a verdict
                bv10.cmd_audit_apply("audit/short.json")

    def test_cmd_mark_void_passes_the_misjudged_canaries_to_the_record(self):
        with mock.patch.object(bv10, "lock_check"):
            bv10.lsave(self.d / "refs" / "bundle.jsonl", [{"id": "dev-001"}])
            bv10.lsave(self.d / "refs" / "reserved.jsonl", [])
            bv10.jsave(self.d / "mark" / "batches.json", [{"batch": "M001", "items": ["lf-a"], "refs": ["dev-001"]}])
            reg = bv10.canary_register("mark:M001:A", [{"type": "pos", "ref": "dev-001"}, {"type": "neg"}], {"dev-001"})
            pos, neg = (next(k for k, v in reg.items() if v["type"] == t) for t in ("pos", "neg"))
            bv10.jsave(self.d / "mark" / "out" / "M001.A.json", {"lf-a": {"mark": "UNUSED"}, pos: {"mark": "UNUSED"},
                                                                  neg: {"mark": "UNUSED"}})  # the positive is missed
            rc, _ = self.quiet(bv10.cmd_mark, "M001", "A")
            self.assertEqual(rc, 1)
            self.assertEqual(bv10.voided_canaries(), {"mark:M001:A": [pos]})

    # -- claude_2 run 4 rulings 1 and 2 (2026-10-29): gate canaries follow the batch's item kind; the absence audit covers all five documents
    def _batch(self, key_batch, kinds, marks=None):
        """Toy mark batch under the gen10 base dir: one inventory item per kind in `kinds` (fact / abstain / clarify / trap)."""
        base = self.d / "bv10"
        base.mkdir(exist_ok=True)
        (base / "mark").mkdir(exist_ok=True)
        ids = [f"i{n}" for n in range(len(kinds))]
        bv10.lsave(base / "inventory.jsonl", [{"inv_id": i, "kind": k} for i, k in zip(ids, kinds)])
        bv10.jsave(base / "mark" / "batches.json", [{"batch": key_batch, "items": ids, "refs": ["r1"]}])
        bv10.jsave(base / "marks.json", marks or {})
        return ids

    def test_all_gate_batch_canary_brief_allows_gate_refs(self):
        self._batch("M006", ["abstain", "clarify"])
        txt = self.brief("mark:M006:A")
        self.assertIn("gate reference", txt)
        pos = next(x for x in txt.splitlines() if x.startswith("- pos:"))
        neg = next(x for x in txt.splitlines() if x.startswith("- neg:"))
        self.assertIn("must be a gate reference", pos)
        self.assertIn("no gate reference in the refs list", neg)
        self.assertIn("topic_key", txt)
        self.assertNotIn("kind is always fact", txt)
        self.assertNotIn("must have an answer", txt)  # an answered ref is not what marks a gate item USED
        for t in ("CLARIFY", "ABSTAIN"):
            self.assertIn(t, txt)

    def test_fact_and_trap_pass_batches_keep_the_fact_brief_and_mixed_batches_pick_per_item(self):
        self._batch("M001", ["fact", "fact"])
        fact = self.brief("mark:M001:A")
        self.assertIn("kind is always fact", fact)
        self.assertNotIn("gate reference", fact)
        self._batch("M001", ["fact", "trap"])  # a trap ABSTAIN item is a gate item
        mixed = self.brief("mark:M001:A")
        self.assertIn("kind is always fact", mixed)
        self.assertIn("must have an answer", mixed)
        self.assertIn("must be a gate reference", mixed)
        self.assertIn("rules of its own kind", mixed)
        self.assertEqual(fact.count("run `"), 1)
        self.assertEqual(mixed.count("run `"), 1)

    def test_marker_b_brief_follows_the_items_the_first_marker_left_unused(self):
        marks = {"i0": {"A": {"mark": "USED"}}, "i1": {"A": {"mark": "UNUSED"}}}
        self._batch("M001", ["fact", "abstain"], marks)
        self.assertIn("rules of its own kind", self.brief("mark:M001:A"))
        gate_b = self.brief("mark:M001:B")  # only the abstain item is left
        self.assertIn("must be a gate reference", gate_b)
        self.assertNotIn("kind is always fact", gate_b)

    def test_missing_batch_data_falls_back_to_the_fact_brief(self):
        self.assertIn("kind is always fact", self.brief("mark:M999:A"))

    def test_canary_register_and_cmd_mark_accept_a_gate_positive(self):
        with mock.patch.object(bv10, "lock_check"):
            bv10.lsave(self.d / "refs" / "bundle.jsonl", [{"id": "abs-001", "expected_gate": "ABSTAIN"}, {"id": "dev-002"}])
            bv10.lsave(self.d / "refs" / "reserved.jsonl", [])
            bv10.jsave(self.d / "mark" / "batches.json", [{"batch": "M006", "items": ["ga-1"], "refs": ["abs-001", "dev-002"]}])
            reg = bv10.canary_register("mark:M006:A", [{"type": "pos", "ref": "abs-001", "attribute": "x", "kind": "abstain"},
                                                       {"type": "neg", "attribute": "y", "kind": "abstain"}], {"abs-001", "dev-002"})
            pos, neg = (next(k for k, v in reg.items() if v["type"] == t) for t in ("pos", "neg"))
            bv10.jsave(self.d / "mark" / "out" / "M006.A.json", {"ga-1": {"mark": "UNUSED"},
                                                                  pos: {"mark": "USED", "matched_refs": ["abs-001"]},
                                                                  neg: {"mark": "UNUSED"}})
            rc, out = self.quiet(bv10.cmd_mark, "M006", "A")
            self.assertEqual(rc, 0)
            self.assertEqual(bv10.jload(self.d / "marks.json")["ga-1"]["A"]["mark"], "UNUSED")
            self.assertEqual(bv10.voided_canaries(), {})

    def test_cmd_canary_registers_a_gate_positive_file(self):
        with mock.patch.object(bv10, "lock_check"):
            bv10.lsave(self.d / "refs" / "bundle.jsonl", [{"id": "abs-001", "expected_gate": "ABSTAIN"}])
            bv10.lsave(self.d / "refs" / "reserved.jsonl", [])
            bv10.jsave(self.d / "mark" / "batches.json", [{"batch": "M006", "items": ["ga-1", "ga-2"], "refs": ["abs-001"]}])
            bv10.lsave(self.d / "inventory.jsonl", [])
            bv10.lsave(self.d / "canary" / "mark_M006_A.jsonl", [
                {"type": "pos", "ref": "abs-001", "item": "p", "attribute": "a", "topic_key": "t", "kind": "abstain"},
                {"type": "neg", "item": "q", "attribute": "b", "topic_key": "u", "kind": "abstain"}])
            with mock.patch.object(bv10, "inventory_rows", return_value=[]):
                _, out = self.quiet(bv10.cmd_canary, "mark:M006:A", "canary/mark_M006_A.jsonl")
            self.assertIn("canaries: 2, pos: 1, neg: 1", out)

    def test_absence_brief_names_all_five_documents_for_every_scope(self):
        if not self.SRC.exists():
            self.skipTest("gen10 not installed")
        base = self.d / "bv10"
        base.mkdir(exist_ok=True)
        g = _load_gen10(self.SRC, base, False)
        for path in ("gate/abstain.pji78.jsonl", "gate/abstain.generic.jsonl", "gate/clarify.jsonl", "gate/iabstain.jsonl"):
            txt = g.build("absence", [path])
            for doc in ("canopen", "mit", "pji57", "pji78", "pji106"):
                self.assertIn(doc, txt, path)
            self.assertNotIn("that product's manual", txt)  # no per-product narrowing
            self.assertIn("all five", txt)
            self.assertIn('"documents"', txt)  # the record field absence_ok reads
            for f in ('"absent"', '"forms"', '"langs"'):
                self.assertIn(f, txt)
        # the record the brief asks for is what absence_ok accepts, and one document is not enough
        full = {"absent": True, "forms": ["a", "b", "c"], "langs": ["zh", "en"], "documents": list(g.DOCS)}
        self.assertTrue(bv10.absence_ok(full))
        self.assertFalse(bv10.absence_ok({**full, "documents": ["pji78"]}))


class StepsG(unittest.TestCase):
    def test_gate_rows_need_topic(self):
        self.assertIn("topic", bv10.STEPS["G"])


def re_full(pat, s):
    return re.fullmatch(pat, s) is not None


class SameFactRule(unittest.TestCase):
    """claude_2 run 4 ruling 3 (2026-10-30): item 3c agreement and the double-run union share one same-fact rule: same
    section, same value, overlapping value span in the section text; item and attribute labels do not count."""
    SEC = {("d", 1): {"text": "| 6040h | Controlword | RW | RW |\nRated torque is 1.5 N·m at 24 V. Peak 15 N·m."}}

    def t(self, item, attr, value, ev, cond=None):
        return {"doc_id": "d", "section_index": 1, "item": item, "attribute": attr, "value": value, "condition": cond,
                "evidence": ev}

    def test_label_wording_does_not_split_one_fact(self):
        a = [self.t("rated torque", "value", "1.5 N·m", "Rated torque is 1.5 N·m at 24 V")]
        b = [self.t("motor", "rated torque", "1.5 N·m", "1.5 N·m at 24 V")]
        self.assertEqual(bv10.agreement(a, b, self.SEC), (1, 1))
        self.assertEqual(len(bv10.union_runs([a, b], self.SEC)), 1)

    def test_same_value_elsewhere_in_the_section_is_another_fact(self):
        row = "| 6040h | Controlword | RW | RW |"
        a = [self.t("6040h", "access", "RW", row)]
        b = [self.t("6040h", "access", "RW", "Controlword | RW")]  # anchors on the first RW only if the spans overlap
        self.assertEqual(bv10.agreement(a, b, self.SEC)[0], 1)
        c = [self.t("x", "peak", "1.5", "Rated torque is 1.5")]
        d = [self.t("x", "peak", "15", "Peak 15 N·m")]
        self.assertEqual(bv10.agreement(c, d, self.SEC), (0, 2))  # different value, no pair
        e = [self.t("rated", "unit", "N·m", "1.5 N·m at")]
        f = [self.t("peak", "unit", "N·m", "Peak 15 N·m")]
        self.assertEqual(bv10.agreement(e, f, self.SEC), (0, 2))  # same value, spans apart: two facts

    def test_an_ambiguous_span_does_not_position_pair(self):
        sec = {("d", 1): {"text": "| DLC | 8 | 8 |\n| SOF | x |\n| SOF | x |"}}
        a = [self.t("DLC", "min", "8", "| DLC | 8 | 8 |")]
        b = [self.t("DLC", "max", "8", "| DLC | 8 | 8 |")]  # value twice in the evidence: two facts
        self.assertEqual(bv10.agreement(a, b, sec), (0, 2))
        self.assertEqual(len(bv10.union_runs([a, b], sec)), 2)
        c = [self.t("SOF", "bits", "x", "| SOF | x |")]
        d = [self.t("SOF", "width", "x", "| SOF | x |")]  # evidence twice in the section
        self.assertEqual(bv10.agreement(c, d, sec), (0, 2))
        self.assertEqual(bv10.agreement(a, a, sec), (1, 1))  # an equal key still pairs

    def test_pairs_are_one_to_one_and_exact_keys_always_pair(self):
        a = [self.t("rated torque", "v", "1.5 N·m", "is 1.5 N·m at")] * 2 + [self.t("q", "w", "9", "no such text")]
        b = [self.t("motor", "t", "1.5 N·m", "1.5 N·m at 24"), self.t("motor", "u", "1.5N·m", "torque is 1.5 N·m"),
             self.t("q", "w", "9", "no such text")]
        k, u = bv10.agreement(a, b, self.SEC)  # a dedups to 2 rows; one b row is left unpaired
        self.assertEqual((k, u), (2, 3))
        self.assertEqual(bv10.agreement(a, a), (2, 2))  # no section text: exact keys still pair
        self.assertEqual(len(bv10.union_runs([a, b], self.SEC)), 3)

    def test_inv_merge_uses_the_union_under_the_rule(self):
        with tempfile.TemporaryDirectory() as d:
            w = Path(d)
            bv10.jsave(w / "sections.json", [{"batch": "X01", "sections": [["d", 1]]}])
            ok = {}
            for run, rows in ((1, [self.t("rated torque", "value", "1.5 N·m", "Rated torque is 1.5 N·m at 24 V")]),
                              (2, [self.t("motor", "rated torque", "1.5 N·m", "1.5 N·m at 24 V"),
                                   self.t("peak", "torque", "15 N·m", "Peak 15 N·m")])):
                bv10.lsave(w / f"extract/X01.{run}.jsonl", rows)
                ok[f"extract/X01.{run}.jsonl"] = bv10.sha_bytes((w / f"extract/X01.{run}.jsonl").read_bytes())
            bv10.jsave(w / "extract_ok.json", ok)
            bv10.jsave(w / "agreement.json", {"rule": "double_all"})
            bv10.lsave(w / "inv" / "lookup.jsonl", [])
            with mock.patch.object(bv10, "WORK", w), mock.patch.object(bv10, "PILOT", False), \
                    mock.patch.object(bv10, "lock_check"), mock.patch.object(bv10, "chunks", return_value=[]), \
                    mock.patch.object(bv10, "section_text", return_value=self.SEC), redirect_stdout(io.StringIO()):
                bv10.cmd_inv_merge()
            self.assertEqual(len(bv10.lload(w / "inv" / "prose.jsonl")), 2)


class KindAuditBriefs(Tmp):
    """claude_2 run 4 ruling 1 carried to the audits (2026-10-30): mark audit (plain and voided) and recall judge each item or
    canary by its own kind, as the marker does."""

    def g(self):
        if not gen1_sets.GEN10.exists():
            self.skipTest("gen10 not installed")
        base = self.d / "bv10"
        base.mkdir(exist_ok=True)
        return _load_gen10(gen1_sets.GEN10, base, False)

    def test_audit_and_recall_briefs_carry_the_gate_rule(self):
        g = self.g()
        for txt in (g.build("markaudit", []), g.build("markaudit", ["voided"]), g.build("recall", [])):
            self.assertIn("gate reference", txt)
            self.assertIn("CLARIFY or ABSTAIN", txt)
            self.assertIn("has an answer", txt)
            self.assertIn("its kind's rule", txt)
            self.assertNotIn("{KIND_MATCH}", txt)
        self.assertIn("field kind in its body", g.build("markaudit", ["voided"]))

    def test_neardup_negative_canary_excludes_draft_rows(self):
        # run 6 (2026-10-30): both neg canaries asked what a draft row of the batch asked, so a correct neardup agent dropped them
        g = self.g()
        c = g.build("canary", ["neardup:W001"])
        self.assertIn("or by any draft in the draft folder", c)
        self.assertIn("refs/reserved.jsonl", c)
        v = g.build("markaudit", ["voided"])
        self.assertIn("under a neardup batch key, no draft in the draft folder asks the same thing", v)
        self.assertIn("neardup batch key every draft in", v)


class PassCategory(Tmp):
    """Run 5 stop `writer-category-undefined` (2026-10-30): the writer brief lists the PASS categories and the check accepts
    exactly those (bv2.BV8_ANS)."""

    def test_brief_lists_every_pass_category_and_check_agrees(self):
        import bv2
        if not gen1_sets.GEN10.exists():
            self.skipTest("gen10 not installed")
        base = self.d / "bv10"
        base.mkdir(exist_ok=True)
        txt = _load_gen10(gen1_sets.GEN10, base, False).build("writer", ["W001"])
        for c in bv2.BV8_ANS:
            self.assertIn(c, txt)
        q = {"id": "P1", "question": "q", "category": "exact_spec", "answerability": "answerable", "expected_gate": "PASS",
             "relevant": [{}], "entities": {"products": []}, "forbidden_products": []}
        for cls in ("lookup", "prose", "cond", "pji", "table-gap", "pji-pass", "i-cond"):
            self.assertEqual(bv10.label_problems(q, {"class": cls}), [])
            self.assertEqual(bv10.label_problems({**q, "category": "fact"}, {"class": cls}), ["P1: pass labels"])
        self.assertEqual(bv10.label_problems({**q, "category": "ambiguous"}, {"class": "lookup"}), ["P1: pass labels"])


class NotesType(unittest.TestCase):
    def test_list_notes_is_a_problem_not_a_crash(self):
        rows = [{"id": "P1", "notes": ["lang:zh"]}, {"id": "P2", "notes": None}]
        self.assertEqual(bv10.check_rows(rows, {}, {}, [], {}), (["P1: notes", "P2: notes"], 0))


if __name__ == "__main__":
    unittest.main()
