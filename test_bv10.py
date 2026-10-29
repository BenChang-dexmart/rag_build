"""Benchmark-10 item 20: tool tests for eval/bv10.py (phase 1). Synthetic rows and a temporary work directory throughout;
the only real data read is the lookup index and the chunks (not sealed). No sealed file is opened."""
from __future__ import annotations

import io
import re
import json
import math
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
        self.assertTrue(bv10.relay_ok("ids: [S0001, RX0002, lf-0a1b2c3d4e5f, hg8-G02-01, bv2-031, hf10-001]"))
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


class StepsG(unittest.TestCase):
    def test_gate_rows_need_topic(self):
        self.assertIn("topic", bv10.STEPS["G"])


def re_full(pat, s):
    return re.fullmatch(pat, s) is not None


if __name__ == "__main__":
    unittest.main()
