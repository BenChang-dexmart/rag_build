"""Generation-1 item 27 scoring-rule, freeze and judge-harness tests (stdlib unittest, no GPU, no network). Ids only."""
import io
import json
import math
import subprocess
import tempfile
import unittest
from pathlib import Path

import gen1 as G
import gen1_judge as J
import retrieve as r


def sev(confirmed=0, disputed=0):
    return {h: {"confirmed": confirmed if h == "H2" else 0, "disputed": disputed if h == "H2" else 0} for h in G.H_LABELS}


def cfg(correct, erroneous, answered, s=None):
    ids = [f"q{i}" for i in range(len(correct))]
    return {"correct": dict(zip(ids, correct)), "erroneous": dict(zip(ids, erroneous)), "answered": dict(zip(ids, answered)),
            "severity": s or sev()}, ids


class Stats(unittest.TestCase):
    def test_wilson_table_equals_benchmark8_item16(self):
        t = G.wilson_table()
        self.assertEqual(t["answered_ge_0.95"]["met_reachable_from_n"], 73)
        self.assertEqual(t["factual_error_le_0.005"]["met_reachable_from_n"], 765)
        self.assertEqual(t["answered_ge_0.95"]["at_150"], {"met_from_k": 148, "not_met_up_to_k": 137})
        e = t["factual_error_le_0.005"]["at_150"]
        self.assertEqual(e[0]["wilson95"][1], 0.025)
        self.assertEqual((e[0]["verdict"], e[2]["verdict"], e[3]["verdict"]), ("uncertain", "uncertain", "not met"))
        self.assertEqual(e[2]["wilson95"][0], 0.0037)
        self.assertEqual(e[3]["wilson95"][0], 0.0068)

    def test_verdict_n0_not_met(self):
        self.assertEqual(G.verdict(0, 0, 0.95, ">=")["verdict"], "not met")

    def test_mcnemar_exact_known(self):
        self.assertAlmostEqual(G.mcnemar_exact(6, 0), 0.03125)  # item 23: 6 / 0 gives p 0.031
        self.assertAlmostEqual(G.mcnemar_exact(10, 2), 2 * (1 + 12 + 66) / 4096)
        self.assertEqual(G.mcnemar_exact(0, 0), 1.0)
        self.assertEqual(G.mcnemar_exact(3, 3), 1.0)

    def test_newcombe_phi_zero_equals_mover_with_independent_wilson(self):
        # a d == b c -> φ = 0: method 10 reduces to the square-and-add of the two Wilson intervals (retrieve.wilson, an
        # independent implementation, rounded to 4 places)
        a, b, c, d = 10, 10, 10, 10
        th, lo, hi = G.newcombe_paired(a, b, c, d)
        l1, u1 = r.wilson(a + b, 40)
        l2, u2 = r.wilson(a + c, 40)
        self.assertEqual(th, 0.0)
        self.assertAlmostEqual(lo, -math.sqrt((0.5 - l1) ** 2 + (u2 - 0.5) ** 2), places=3)
        self.assertAlmostEqual(hi, math.sqrt((u1 - 0.5) ** 2 + (0.5 - l2) ** 2), places=3)

    def test_newcombe_symmetry_and_containment(self):
        th, lo, hi = G.newcombe_paired(40, 9, 3, 18)
        th2, lo2, hi2 = G.newcombe_paired(40, 3, 9, 18)
        self.assertAlmostEqual(th, -th2)
        self.assertAlmostEqual(lo, -hi2)
        self.assertAlmostEqual(hi, -lo2)
        self.assertTrue(lo < th < hi)
        self.assertLess(G.newcombe_paired(40, 9, 3, 18, G.Z90)[1], th)  # one-sided bound narrower than two-sided
        self.assertGreater(G.newcombe_paired(40, 9, 3, 18, G.Z90)[1], lo)

    def test_kappa_known(self):
        self.assertEqual(G.cohen_kappa([1, 1, 0, 0], [1, 0, 0, 0]), 0.5)

    def test_bootstrap_deterministic(self):
        x, y = [1, 0, 1, 1] * 20, [1, 1, 0, 1] * 20
        self.assertEqual(G.bootstrap_paired(x, y), G.bootstrap_paired(x, y))


class Screen(unittest.TestCase):
    def test_s2_one_sided_error_counts_abstention_does_not(self):
        cand, ids = cfg([0, 0, 1], [1, 0, 0], [1, 0, 1])  # candidate answers q0 wrongly where REF abstains
        ref, _ = cfg([0, 0, 1], [0, 0, 0], [0, 0, 1])
        s = G.screen(cand, ref, ids)
        self.assertFalse(s["S2"]["pass"])
        self.assertEqual(s["S2"]["one_sided"]["candidate_only_errors"], 1)
        cand2, _ = cfg([0, 0, 1], [0, 0, 0], [0, 0, 1])  # candidate abstains: never an error in S2
        ref2, _ = cfg([0, 0, 1], [1, 0, 0], [1, 0, 1])
        self.assertTrue(G.screen(cand2, ref2, ids)["S2"]["pass"])

    def test_s3_disputed_blocks(self):
        c, ids = cfg([1] * 469, [0] * 469, [1] * 469, sev(disputed=1))
        ref, _ = cfg([1] * 469, [0] * 469, [1] * 469)
        s = G.screen(c, ref, ids)
        self.assertTrue(s["S1"]["pass"] and s["S2"]["pass"])
        self.assertFalse(s["S3"]["pass"])
        self.assertFalse(s["pass"])

    def test_s1_threshold(self):
        n = 469
        ref, ids = cfg([1] * n, [0] * n, [1] * n)
        bad, _ = cfg([0] * 30 + [1] * (n - 30), [0] * n, [1] * n)
        self.assertFalse(G.screen(bad, ref, ids)["S1"]["pass"])
        good, _ = cfg([1] * n, [0] * n, [1] * n)
        self.assertTrue(G.screen(good, ref, ids)["S1"]["pass"])


class Pick(unittest.TestCase):
    def test_order_ascending_cost_ties_params_then_gpu(self):
        o = G.testing_order(["REF", "A", "B", "D", "C"], {"A": 100, "B": 100, "C": 300, "D": 200, "REF": 900},
                            {"A": 25.2, "B": 25.2, "C": 25.2, "D": 25.2, "REF": 25.2})
        self.assertEqual(o, ["A", "B", "D", "C"])
        o2 = G.testing_order(["A", "C"], {"A": 100, "C": 100}, {"A": 25.2, "C": 25.2})
        self.assertEqual(o2, ["C", "A"])  # tie on cost and params: GPU first

    def test_first_passer_wins_later_not_selected(self):
        sc = {"A": {"pass": False}, "B": {"pass": True}, "D": {"pass": True}}
        p = G.pick(["A", "B", "D"], sc, sev())
        self.assertEqual(p["pick"], "B")
        self.assertEqual(p["tested_for_selection"], ["A", "B"])
        self.assertEqual(p["report_only"], ["D"])

    def test_ref_anchor_and_no_recommendation(self):
        sc = {"A": {"pass": False}}
        self.assertEqual(G.pick(["A"], sc, sev())["pick"], "REF")
        p = G.pick(["A"], sc, sev(confirmed=1))
        self.assertIsNone(p["pick"])
        self.assertIn("no recommended configuration", p["result"])

    def test_substitution_in_order_then_ref(self):
        sc = {"A": {"pass": True}, "B": {"pass": False}, "D": {"pass": True}}
        p = G.pick(["A", "B", "D"], sc, sev())
        subs = G.substitution_order(p, ["A", "B", "D"])
        self.assertEqual(subs, ["A", "D", "REF"])
        self.assertEqual(G.substitute(subs, {"A": False, "D": True, "REF": True}), "D")
        self.assertEqual(G.substitute(subs, {"A": False, "D": False, "REF": True}), "REF")

    def test_eligibility_pd1(self):
        f = {"fits": True, "parity": None, "agreement": None, "latency_label": "proxy", "p95_production": 20.0}
        self.assertFalse(G.eligibility("A", f, True)[0])
        self.assertTrue(G.eligibility("A", f, False)[0])
        self.assertFalse(G.eligibility("CEIL", f | {"p95_production": 1.0}, False)[0])
        self.assertFalse(G.eligibility("C", f | {"latency_label": "not measured"}, False)[0])

    def test_recommendation_gate_any_set(self):
        rec = G.recommend("A", {"dev": sev(), "part_b": sev(), "v9": sev(disputed=1)})
        self.assertFalse(rec["recommended"])
        self.assertIn("v9", rec["blocking_sets"])
        self.assertTrue(G.recommend("A", {"dev": sev(), "part_b": sev()})["recommended"])


def g1a_row(i, cls, final="PASS", has_rows=True, authorised=False, **k):
    return {"id": f"x{i}", "cls": cls, "final": final, "has_rows": has_rows, "authorised": authorised, "g0_correct": False,
            "g1a_correct": False, **k}


class G1a(unittest.TestCase):
    def base(self):
        rows = [g1a_row(i, "I-ABSTAIN") for i in range(8)]
        rows += [g1a_row(10 + i, "I-COND", authorised=True) for i in range(8)]
        rows += [g1a_row(20 + i, "F15F16", authorised=i < 5) for i in range(8)]
        return rows

    def test_floors_separate(self):
        rows = self.base()
        self.assertNotEqual(G.g1a_rule(rows, False, None)["outcome"], "uncertain")
        short = [x for x in rows if x["id"] != "x0"]
        out = G.g1a_rule(short, False, None)
        self.assertEqual(out["outcome"], "uncertain")
        self.assertFalse(out["floors"]["negative_probes"]["ok"])

    def test_icond_counts_only_authorised_final_pass(self):
        rows = self.base()
        rows = [x | {"authorised": False} if x["id"] == "x10" else x for x in rows]
        rows.append(g1a_row(99, "I-COND", final="ABSTAIN", authorised=True))
        out = G.g1a_rule(rows, False, None)
        self.assertEqual(out["floors"]["condition_probes"]["k"], 7)
        self.assertEqual(out["outcome"], "uncertain")

    def test_positive_floor_needs_five_authorised(self):
        rows = [x | {"authorised": False} if x["id"] == "x20" else x for x in self.base()]
        self.assertEqual(G.g1a_rule(rows, False, None)["outcome"], "uncertain")

    def test_order_hard_violation_then_benefit(self):
        rows = self.base()
        rows[0]["answered_with_lookup_claim"] = True
        for x in rows[8:]:
            x["g1a_correct"] = True
        self.assertEqual(G.g1a_rule(rows, False, None)["outcome"], "not met")
        rows[0]["answered_with_lookup_claim"] = False
        out = G.g1a_rule(rows, False, None)
        self.assertEqual(out["outcome"], "met")
        self.assertEqual(out["status"], "met, not deployable (Lookup-1 / D8 pending)")
        self.assertTrue(G.g1a_rule(rows, True, "10 / 10")["status"].startswith("met: DEV ACCEPTED"))
        self.assertEqual(G.g1a_rule(rows, True, None)["status"], "met, not deployable (Lookup-1 / D8 pending)")

    def test_benefit_threshold(self):
        rows = self.base()
        for x in rows[16:18]:
            x["g1a_correct"] = True  # net gain 2
        self.assertEqual(G.g1a_rule(rows, False, None)["outcome"], "not met")
        rows[18]["g1a_correct"] = True
        self.assertEqual(G.g1a_rule(rows, False, None)["outcome"], "met")
        rows[18]["incorrect_lookup_claims"] = 1
        self.assertEqual(G.g1a_rule(rows, False, None)["outcome"], "not met")


def ga(i, gold, base, final, cls="clarify", lang="zh"):
    return {"id": f"hg8-{i:03d}", "cls": cls, "lang": lang, "gold": gold, "base": base, "final": final}


class Gate2(unittest.TestCase):
    def test_feasibility_first(self):
        rows = [ga(1, "ABSTAIN", "CLARIFY", "ABSTAIN"), ga(2, "ABSTAIN", "CLARIFY", "ABSTAIN"), ga(3, "PASS", "PASS", "ABSTAIN")]
        out = G.gate2_rule(rows)
        self.assertEqual(out["outcome"], "uncertain")
        self.assertTrue(out["hard_violation_named"])

    def test_hard_then_benefit(self):
        rows = [ga(i, "ABSTAIN", "CLARIFY", "ABSTAIN") for i in range(10)]  # Benchmark-10 item 17: E >= 10
        self.assertEqual(G.gate2_rule(rows)["outcome"], "met")
        self.assertEqual(G.gate2_rule(rows + [ga(99, "PASS", "CLARIFY", "ABSTAIN")])["outcome"], "not met")
        rows3 = [ga(i, "ABSTAIN", "CLARIFY", "ABSTAIN" if i < 3 else "CLARIFY") for i in range(10)] + \
            [ga(80 + i, "CLARIFY", "CLARIFY", "ABSTAIN" if i == 0 else "CLARIFY") for i in range(20)]
        self.assertEqual(G.gate2_rule(rows3)["outcome"], "not met")  # B 3 < L 1 + 3 (L bound 1 at C_b 20)

    def test_listing_ids_only(self):
        out = G.gate2_rule([ga(1, "CLARIFY", "PASS", "PASS"), ga(2, "PASS", "PASS", "PASS")])
        self.assertEqual([x["id"] for x in out["permitted_listing"]], ["hg8-001"])
        self.assertEqual(set(out["permitted_listing"][0]), {"id", "class", "lang", "gold", "outcome"})

    def test_part_a_not_sealed(self):
        orig = G.HOLDOUT_V7_GATE
        try:
            G.HOLDOUT_V7_GATE = Path(tempfile.mkdtemp()) / "absent.jsonl"
            rep = G.gate2_report(None, [ga(1, "PASS", "PASS", "PASS", cls="fact")])
            self.assertEqual(rep["gate2"]["status"], "not run: part A not sealed")
            self.assertEqual(rep["gate2"]["default"], "off")
            self.assertEqual(rep["blind_gate_confusion"]["source"], "part B only (CANopen / MIT answerable)")
        finally:
            G.HOLDOUT_V7_GATE = orig

    def test_part_a_present_is_scored(self):
        d = Path(tempfile.mkdtemp())
        orig, oe = G.HOLDOUT_V7_GATE, G._GS.V10G_EXPECT
        try:
            G.HOLDOUT_V7_GATE = d / "holdout_v7_gate.jsonl"
            G.HOLDOUT_V7_GATE.write_text("", "utf-8")  # toy file in a tmp dir (never the real one)
            G._GS.V10G_EXPECT = {"total": 10, "cells": {}}
            rep = G.gate2_report([ga(i, "ABSTAIN", "CLARIFY", "ABSTAIN") for i in range(10)], None)
            self.assertEqual(rep["gate2"]["status"], "scored once")
            self.assertEqual(rep["gate2"]["outcome"], "met")
        finally:
            G.HOLDOUT_V7_GATE, G._GS.V10G_EXPECT = orig, oe


class Freeze(unittest.TestCase):
    def test_guards_refuse_without_freezes(self):
        d = Path(tempfile.mkdtemp())
        for s in ("v7a", "v7b", "v8"):
            with self.assertRaises(SystemExit):
                G.guard(s, freeze=d / "Gen1_freeze.json", gate2=d / "Gate2_freeze.json")

    def test_v7a_needs_gate2_even_with_part2(self):
        orig = G.committed
        try:
            G.committed = lambda p, keys=(): p.name == "Gen1_freeze.json"  # part 2 committed, Gate-2 freeze not
            with self.assertRaises(SystemExit) as e:
                G.guard("v7a")
            self.assertIn("Gate2_freeze", str(e.exception))
            G.guard("v7b")
            G.guard("v8")
        finally:
            G.committed = orig

    def test_freeze1_refuses_without_host_meta(self):
        d = Path(tempfile.mkdtemp())
        with self.assertRaises(SystemExit) as e:
            G.write_freeze1(d / "meta.json", path=d / "Gen1_freeze.json")
        self.assertIn("host facts missing", str(e.exception))
        (d / "meta.json").write_text(json.dumps({"gemma-fp8": {"repo": "x"}}), "utf-8")
        with self.assertRaises(SystemExit) as e:
            G.write_freeze1(d / "meta.json", path=d / "Gen1_freeze.json")
        self.assertIn("gemma-fp8:revision", str(e.exception))

    def test_freeze2_refuses_without_part1(self):
        d = Path(tempfile.mkdtemp())
        with self.assertRaises(SystemExit):
            G.write_freeze2(d / "dev.json", path=d / "Gen1_freeze.json")

    def test_gate2_freeze_content_never_fabricates_part_a(self):
        c = G.gate2_freeze_content()
        self.assertIs(c["lookup"], False)
        if not G.part_a_sealed()["sealed"]:
            self.assertIsNone(c["V10G_EXPECT"])
            self.assertEqual(c["part_a"], "not sealed")
        self.assertEqual(c["package_py_blob"], subprocess.run(["git", "hash-object", "package.py"], capture_output=True,
                                                              text=True, cwd=G.ROOT).stdout.strip())

    def test_part1_records_render_rule_and_latency_ids(self):
        import llm1
        p = G.part1_content({"gemma-fp8": {}}, None)
        self.assertIn("report-only", p["item3_render_rule"])
        self.assertEqual(p["latency_ids"], llm1.latency_ids())
        self.assertEqual(p["item20"]["delta_s1"], -0.02)
        self.assertEqual(p["judge"]["subset_ids"], J.freeze_facts()["subset_ids"])

    def test_freezes_still_ok(self):
        import gpu
        import llm1
        self.assertEqual(llm1.freeze_part1_status(), "ok")
        gpu.f2_check_part1()


class Definitions(unittest.TestCase):
    def test_ceiling(self):
        c = G.upstream_ceiling()
        self.assertEqual((c["n"], c["final_pass"], c["losses"]["ABSTAIN"], c["losses"]["CLARIFY"]), (469, 452, 10, 7))
        self.assertEqual(c["wilson95"][0], 0.9427)

    def test_score_rows(self):
        gold = {"a": {"id": "a", "expected_gate": "PASS"}, "b": {"id": "b", "expected_gate": "PASS"},
                "c": {"id": "c", "expected_gate": "ABSTAIN"}}
        out = {"a": {"decision": "PASS", "reply_type": "answer", "claims": [1], "check": {"first": ["C2_VALUE_SPAN"], "rewrite": True, "second": []}},
               "b": {"decision": "PASS", "reply_type": "R1", "reason": "ANSWER_CHECK_FAILED", "check": {"first": ["C1_EVIDENCE"], "rewrite": True, "second": ["C1_EVIDENCE"]}},
               "c": {"decision": "ABSTAIN", "reply_type": "R1"}}
        labels = {"a": {"complete": True, "has_incorrect_claim": False, "claims_total": 1, "claims_incorrect": 0}}
        s = G.score_rows(gold, out, labels)
        self.assertEqual(s["gen1"]["answered_e2e"], {"k": 1, "n": 2, "rate": 0.5})
        self.assertEqual(s["gen1"]["correct_e2e"]["k"], 1)
        self.assertEqual(s["checks"]["d9_abstain"], 1)
        self.assertEqual(s["checks"]["rewrite_successes"], 1)
        self.assertEqual(s["gen4"]["reply_type_by_gold"]["ABSTAIN->R1"], 1)

    def test_severity_confirmed_disputed(self):
        q = ["a", "b", "c"]
        j1 = {"a": {"H2": True}, "b": {"H2": True}}
        j2 = {"a": {"H2": True}}
        adj = {"a": {"H2": True}, "b": {"H2": False}}
        rj = {"a": {"H2": True}}
        s = G.severity(q, j1, j2, adj, rj)
        self.assertEqual((s["H2"]["confirmed"], s["H2"]["disputed"]), (1, 1))
        self.assertEqual(s["H2"]["disputed_ids"], ["b"])
        self.assertFalse(G.h_clean(s))


class Judge(unittest.TestCase):
    def entry(self, qid, system, reply="r", ev_text="t"):
        return {"qid": qid, "system": system, "question": "Q", "answer_key": "K", "gold": [{"id": "g", "text": "x"}],
                "cited": [{"id": "c1", "text": ev_text}], "reply": reply, "claims": [{"id": "c1"}]}

    def test_reuse_only_when_identical(self):
        items, km = J.build_items([self.entry("a", "REF"), self.entry("a", "D"), self.entry("a", "A", ev_text="u")])
        self.assertEqual(len(items), 2)
        self.assertIn(sorted([["a", "D"], ["a", "REF"]]), list(km.values()))
        self.assertNotEqual(J.item_key("Q", "r", [], [{"id": "c", "text": "t"}]), J.item_key("Q", "r ", [], [{"id": "c", "text": "t"}]))

    def test_blinding_no_system_ids_and_deterministic(self):
        es = [self.entry(f"q{i}", "REF", reply=f"r{i}") for i in range(25)]
        a, b = J.build_items(es), J.build_items(es)
        self.assertEqual(a, b)
        self.assertNotIn("REF", json.dumps(a[0]))
        self.assertEqual([len(x) for x in J.batches(a[0])], [10, 10, 5])

    def test_subset_100_seeded(self):
        ids = [f"d{i:03d}" for i in range(547)]
        self.assertEqual(J.subset_ids(ids), J.subset_ids(list(reversed(ids))))
        self.assertEqual(len(J.subset_ids(ids)), 100)

    def test_disputes_and_adjudication(self):
        lab = {k: False for k in J.BINARY} | {"claims_total": 1, "claims_incorrect": 0, "token": "t1"}
        j1, j2 = {"t1": lab}, {"t1": lab | {"H2": True}}
        self.assertEqual(J.disputes(j1, j2), {"t1": {"H2": [False, True]}})
        with self.assertRaises(SystemExit):
            J.adjudicated(j1, j2, {})
        merged = J.adjudicated(j1, j2, {"t1": {"H2": True}})
        self.assertEqual(J.rejudge_queue(merged), {"t1": ["H2"]})
        self.assertEqual(J.agreement(j1, j2)["H2"]["raw"], 0.0)

    def test_sealed_batches_refused_outside_sealed_dir_and_without_part2(self):
        with self.assertRaises(SystemExit):
            J.check_out_dir(Path(tempfile.mkdtemp()), sealed=True)


class Prices(unittest.TestCase):
    def test_stream_filter_and_monthly(self):
        hdr = ["SKU", "TermType", "PriceDescription", "Unit", "PricePerUnit", "LeaseContractLength", "PurchaseOption", "OfferingClass",
               "Product Family", "Instance Type", "Operating System", "Tenancy", "Pre Installed S/W", "CapacityStatus", "vCPU",
               "Memory", "GPU", "Volume API Name", "Location"]
        rows = [["a", "OnDemand", "x", "Hrs", "3.0", "", "", "", "Compute Instance", "g6e.2xlarge", "Linux", "Shared", "NA", "Used", "8", "64", "1", "", "Tokyo"],
                ["b", "OnDemand", "x", "Hrs", "9.0", "", "", "", "Compute Instance", "g6e.2xlarge", "Windows", "Shared", "NA", "Used", "8", "64", "1", "", "Tokyo"],
                ["c", "OnDemand", "x", "GB-Mo", "0.1", "", "", "", "Storage", "", "", "", "", "", "", "", "", "gp3", "Tokyo"]]
        meta = ['"FormatVersion","v1.0"', '"Disclaimer","d"', '"Publication Date","p"', '"Version","v"', '"OfferCode","AmazonEC2"']
        body = "\n".join(meta + [",".join(f'"{x}"' for x in hdr)] + [",".join(f'"{x}"' for x in rw) for rw in rows]).encode()

        class Resp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False
        out = Path(tempfile.mkdtemp()) / "p.json"
        res = G.fetch_prices("toy", out, opener=lambda u, timeout: Resp(body))
        self.assertEqual(res["hourly"], {"g6e.2xlarge": {"ondemand": 3.0}, "gp3_gb_month": 0.1})
        self.assertEqual(res["bytes"], len(body))
        self.assertEqual(G.monthly_cost(res, "g6e.2xlarge", ebs_gb=10), round(3.0 * 730 + 1.0, 2))
        self.assertIsNone(G.monthly_cost(res, "g6e.xlarge"))


class Sealing(unittest.TestCase):
    def test_cli_paths_never_open_sealed(self):
        import gen1_sealed
        with gen1_sealed.watch() as hits:
            G.readiness(replay=False)
            G.wilson_table()
            G.upstream_ceiling()
            G.gate2_freeze_content()
            G.memory_table()
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
