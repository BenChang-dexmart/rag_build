"""Generation-1 (MILESTONES Generation-1, spec rev 4): scoring, freezes and the pick (items 12-17, 19-21, 29), plus the
pre-boot readiness check. No model runs here; the judge harness (item 13) is gen1_judge.py.

  python3 gen1.py readiness [--replay]      item 0 precondition statuses (counts / states only)
  python3 gen1.py ceiling                   item 12 upstream ceiling from Package1_dev.json (dev 469 gold PASS)
  python3 gen1.py wilson-table              item 14 minimum-n table (equals Benchmark-8 item 16)
  python3 gen1.py prices [--fetch]          item 19: stream the AWS public EC2 price list (ap-northeast-1) -> Gen1_prices.json
  python3 gen1.py memory                    item 10 memory table (official file sizes recorded below; unverified labels)
  python3 gen1.py gate2-freeze              item 16: write eval/results/Gate2_freeze.json (claude_2 commits it before boot 1)
  python3 gen1.py freeze1 | freeze2         item 21 parts (refuse without host facts / without part 1 committed)
  python3 gen1.py status                    freeze and sealed-store guard states

Sealed material (item 28): this module never opens eval/holdout_v3/v4/v6/v7*/v8*.jsonl, index/gpu-sealed* or
/home/ben/dexmart-rag-sealed/ except through the guarded loaders below (stat only before the freezes allow a read).
Every report carries 「未經人工核對」, the dev-optimism note, the constructed-sample note, the item 8 limits and the upstream
ceiling (NOTES).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import hashlib
import importlib
import json
import math
import random
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "eval" / "results"
FREEZE = RESULTS / "Gen1_freeze.json"
GATE2_FREEZE = RESULTS / "Gate2_freeze.json"
PRICES = RESULTS / "Gen1_prices.json"
PACKAGE1 = RESULTS / "Package1_dev.json"
MILESTONES = ROOT / "docs" / "MILESTONES.md"
OA1_SHEET = ROOT / "reviews" / "2026-10-29-Lookup1-spotcheck.md"
HOLDOUT_V7_GATE = ROOT / "eval" / "holdout_v7_gate.jsonl"  # Benchmark-8 part A (may never be sealed: claude_2 2026-10-29)
HOLDOUT_V7_FACT = ROOT / "eval" / "holdout_v7_fact.jsonl"  # Benchmark-8 part B
import gen1_sets as _GS  # noqa: E402  Benchmark-10 item 1 / item 22 (Generation-1 item 21): stores from the single source
SEALED = {k: ROOT / "index" / s["dir"] for k, s in _GS.SEALED_STORES.items()}  # v7a G, v7b hf8, v7c F, v8 I
SEALED_PATTERNS = ("holdout_v3.jsonl", "holdout_v4.jsonl", "holdout_v6.jsonl", "holdout_v7", "holdout_v8", "gpu-sealed",
                   "dexmart-rag-sealed")

# Benchmark-8 item 15: written from the merge count tables (v8a_expect.json in the sealed work dir, which
# the main thread never opens) and copied into code by claude_2 from the counts the merge prints, before any scoring
# (LLM-1 V6_EXPECT precedent). None = not committed: part A / part B are then "not sealed" for this stage.
V8A_EXPECT: dict | None = None  # ARCHIVED (Benchmark-10 item 22): the Gate-2 freeze now binds gen1_sets.V10G_EXPECT,
# V10F_EXPECT and Bench10_pool.json (the N13 pool); kept so old records still name it
# Part B: no expected-count constant (claude_2 2026-10-29: part B is being rebuilt; set sizes are taken from the sealed
# files at run time, never from a fixed n).
OA1_RESULT: str | None = None  # Lookup-1 item 9 / D8: the operator's spot-check result ("10 / 10" ...), recorded by claude_2

NOTES = {
    "human_check": "未經人工核對 (D3): judge labels are LLM labels, not ground truth (item 13; H-5 pending)",
    "dev_optimism": "dev numbers are optimistic: prompts were revised on dev (item 4, item 20)",
    "constructed_sample": "Benchmark-8 / Benchmark-9 are constructed samples with correlated questions; Wilson intervals are nominal",
    "item8_limits": ("checks prove co-location in one cited span, not that the value answers the asked attribute or condition; "
                     "negation and unsupported paraphrase without numbers or identifiers can pass; D9 helps only when a check "
                     "fires; semantic faithfulness is judge-assessed; judges are not independent ground truth"),
    "upstream_ceiling": ("dev: 452 / 469 gold-PASS questions have frozen final PASS (10 ABSTAIN, 7 CLARIFY upstream of "
                         "generation); end-to-end answered on dev is at most 0.964 (Wilson lower 0.943); the >= 0.95 criterion "
                         "cannot be met on dev by any generator; a ceiling miss is a retrieval / Gate limit, not a stop"),
    "screen": "item 20 is an exploratory screen in a fixed testing order, not an inferential non-inferiority claim",
    "zero": "0 次觀察到不代表真實失敗率是 0",
    "dev_error_note": "on dev, 'factual error not \"not met\"' at n ~ 450 still allows about 5 errors (~1.1 %), more than twice the target",
}

# --- configurations (item 10) -----------------------------------------------------------------------------------------
BUILDS = {  # id -> (model family, quantisation, runtime); repos in MEMORY_SOURCES
    "gemma-fp8": ("gemma4-26b-moe", "FP8-dynamic", "vLLM"),
    "small-fp8": ("small", "FP8 (official)", "vLLM"),
    "gemma-w4a16": ("gemma4-26b-moe", "W4A16", "vLLM"),
    "gemma-gguf-q4km": ("gemma4-26b-moe", "GGUF Q4_K_M", "llama.cpp"),
    "small-gguf-q4km": ("small", "GGUF Q4_K_M", "llama.cpp"),
    "gemma-gguf-qat-q4_0": ("gemma4-26b-moe", "GGUF Q4_0 (official QAT)", "llama.cpp"),
    "qwen36-27b-fp8": ("qwen3.6-27b", "FP8 (official)", "vLLM"),
}
CONFIGS = {  # item 10 table: hardware, ID/ANS build, generator build, pickable, E2E (re-quantised ID/ANS), GPU
    "REF": {"hw": "g6e.2xlarge", "idans": "gemma-fp8", "gen": "gemma-fp8", "pickable": True, "e2e": False, "gpu": True},
    "REF-S": {"hw": "g6e.2xlarge", "idans": "gemma-fp8", "gen": "small-fp8", "pickable": True, "e2e": False, "gpu": True},
    "D": {"hw": "g6e.xlarge", "idans": "gemma-fp8", "gen": "gemma-fp8", "pickable": True, "e2e": False, "gpu": True},
    "C": {"hw": "g6.xlarge", "idans": "gemma-w4a16", "gen": "gemma-w4a16", "pickable": True, "e2e": True, "gpu": True},
    # decision 16 (claude_2, 2026-10-29): C-GGUF = gemma 4-bit GGUF on llama.cpp (pinned commit) on an L4; same parity /
    # latency / scoring rules as every other configuration. The original C stays listed (dropped: no W4A16 build).
    # T48 on the CPU, generator / ID / ANS on the L4 GPU (decision 16 round 2): latency labelled "T48 on CPU".
    "C-GGUF": {"hw": "g6.xlarge", "idans": "gemma-gguf-qat-q4_0", "gen": "gemma-gguf-qat-q4_0", "pickable": True, "e2e": True,
               "gpu": True, "t48": "cpu", "latency_label": "T48 on CPU"},
    "B": {"hw": "cpu", "idans": "gemma-gguf-q4km", "gen": "gemma-gguf-q4km", "pickable": True, "e2e": True, "gpu": False},
    "A": {"hw": "cpu", "idans": "gemma-gguf-q4km", "gen": "small-gguf-q4km", "pickable": True, "e2e": True, "gpu": False},
    "CEIL": {"hw": "g6e.2xlarge", "idans": None, "gen": "qwen36-27b-fp8", "pickable": False, "e2e": False, "gpu": True},
}
DELTA_S1 = -0.020  # item 20 S1: one-sided 95 % lower bound of the paired Δ correct (candidate - REF) >= -2.0 pp
P95_BUDGET_S = 15.0  # D1: P-D1 filter on the production-policy p95
BOOT_N, BOOT_SEED = 10000, 0
HOURS_MONTH, STAFF_HOURS = 730, 11 * 22  # item 19 (staff hours: an assumption, stated)

# --- statistics -------------------------------------------------------------------------------------------------------
Z95, Z90 = 1.959963984540054, 1.6448536269514722


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float] | tuple[None, None]:
    """Two-sided Wilson score interval (unrounded)."""
    if not n:
        return None, None
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(c - h, 0.0), min(c + h, 1.0)


def verdict(k: int, n: int, target: float, direction: str) -> dict:
    """D2 rule C, item 14: ">=" judged on the Wilson lower bound, "<=" on the upper bound; n = 0 is not met. Three outcomes."""
    if n == 0:
        return {"k": k, "n": 0, "wilson95": [None, None], "verdict": "not met", "why": "n = 0"}
    lo, hi = wilson(k, n)
    if direction == ">=":
        v = "met" if lo >= target else "not met" if hi < target else "uncertain"
    else:
        v = "met" if hi <= target else "not met" if lo > target else "uncertain"
    reach = min_n_met(target, direction)
    out = {"k": k, "n": n, "rate": round(k / n, 4), "wilson95": [round(lo, 4), round(hi, 4)], "verdict": v,
           "met_reachable_from_n": reach}
    if n < reach and v != "not met":
        out["why"] = "below the n where met is reachable (report-only)"
    if direction == "<=" and v != "met":
        out["note"] = "the interval does not establish <= %.3f" % target
    return out


def min_n_met(target: float, direction: str) -> int:
    """Smallest n at which "met" is reachable: >= target needs k = n with lower >= target; <= target needs k = 0 with upper
    <= target (Benchmark-8 item 16 table)."""
    n = 1
    while True:
        lo, hi = wilson(n, n) if direction == ">=" else wilson(0, n)
        if (direction == ">=" and lo >= target) or (direction == "<=" and hi <= target):
            return n
        n += 1


def wilson_table() -> dict:
    """Item 14: must equal Benchmark-8 item 16 (73 for >= 0.95, 765 for <= 0.005; at n 150: met at >= 148, not met at <= 137;
    error 0 -> upper 0.025, 2 -> lower 0.0037 uncertain, 3 -> lower 0.0068 not met)."""
    ans = {k: verdict(k, 150, 0.95, ">=")["verdict"] for k in range(130, 151)}
    err = {k: verdict(k, 150, 0.005, "<=") for k in (0, 1, 2, 3)}
    return {"answered_ge_0.95": {"met_reachable_from_n": min_n_met(0.95, ">="),
                                 "at_150": {"met_from_k": min(k for k, v in ans.items() if v == "met"),
                                            "not_met_up_to_k": max(k for k, v in ans.items() if v == "not met")}},
            "factual_error_le_0.005": {"met_reachable_from_n": min_n_met(0.005, "<="),
                                       "at_150": {k: {"wilson95": v["wilson95"], "verdict": v["verdict"]} for k, v in err.items()}},
            "lookup_subset": "answered >= 0.95 reachable from 73; ~20 planned: reported only",
            "per_language_min_n": 8}


def newcombe_paired(a: int, b: int, c: int, d: int, z: float = Z95) -> tuple[float, float, float]:
    """Newcombe (1998) method 10: interval for θ = p1 - p2 from paired data. a both succeed, b only 1 (candidate) succeeds,
    c only 2 (reference) succeeds, d both fail. Returns (θ, lower, upper). Use z = Z90 for a one-sided 95 % lower bound."""
    n = a + b + c + d
    if not n:
        return 0.0, 0.0, 0.0
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n, z)
    l2, u2 = wilson(a + c, n, z)
    den = (a + b) * (c + d) * (a + c) * (b + d)
    if den == 0:
        phi = 0.0
    else:
        num = a * d - b * c
        phi = (max(num - n / 2, 0) if num > 0 else num) / math.sqrt(den)
    dl = math.sqrt(max((p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2, 0.0))
    eu = math.sqrt(max((u1 - p1) ** 2 - 2 * phi * (u1 - p1) * (p2 - l2) + (p2 - l2) ** 2, 0.0))
    th = (b - c) / n
    return th, max(th - dl, -1.0), min(th + eu, 1.0)


def bootstrap_paired(x: list[int], y: list[int], n: int = BOOT_N, seed: int = BOOT_SEED) -> dict:
    """Paired bootstrap of mean(x) - mean(y) over matched questions: one-sided 95 % lower bound (5th percentile)."""
    rng, m = random.Random(seed), len(x)
    if not m:
        return {"n": 0, "lower95_one_sided": None}
    ds = sorted(sum(x[i] - y[i] for i in (rng.randrange(m) for _ in range(m))) / m for _ in range(n))
    return {"resamples": n, "seed": seed, "lower95_one_sided": round(ds[int(0.05 * n)], 4)}


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p (binomial on the discordant pairs, p = 0.5). 6 / 0 -> 0.03125 (item 23)."""
    m = b + c
    if not m:
        return 1.0
    k = min(b, c)
    p = 2 * sum(math.comb(m, i) for i in range(k + 1)) / 2 ** m
    return min(p, 1.0)


def cohen_kappa(x: list, y: list) -> float | None:
    """Cohen's κ of two raters' labels on the same items."""
    n = len(x)
    if not n:
        return None
    po = sum(a == b for a, b in zip(x, y)) / n
    cx, cy = collections.Counter(x), collections.Counter(y)
    pe = sum(cx[k] * cy[k] for k in set(cx) | set(cy)) / (n * n)
    return None if pe == 1 else round((po - pe) / (1 - pe), 4)


# --- definitions (item 12) --------------------------------------------------------------------------------------------
def answered(res: dict | None) -> bool:
    """Answered (end to end): final PASS, item 6 passed, reply is an answer (not R1); D9 ABSTAIN, GEN_INSUFFICIENT, Gate
    ABSTAIN / CLARIFY and LLM-ANS no are not answered. `res` is a generate.run() result (None = no reply produced)."""
    return bool(res) and res.get("decision") == "PASS" and res.get("reply_type") == "answer"


def label_of(lab: dict | None) -> str:
    """Adjudicated reply label: correct | partial | erroneous | (None: not judged). Correct = covers every answer_key fact,
    no incorrect claim; partial = no incorrect claim, incomplete; erroneous = >= 1 incorrect claim."""
    if not lab:
        return "unjudged"
    if lab.get("has_incorrect_claim"):
        return "erroneous"
    return "correct" if lab.get("complete") else "partial"


def score_rows(gold: dict[str, dict], out: dict[str, dict], labels: dict[str, dict]) -> dict:
    """GEN-1..4 and the factual-error rate for one configuration on one set. gold: qid -> question (expected_gate, lang
    note); out: qid -> generate.run() result; labels: qid -> adjudicated labels {complete, has_incorrect_claim,
    claims_incorrect, claims_total, ...}. Ids only in the output."""
    ans_ids = sorted(q for q, g in gold.items() if g["expected_gate"] == "PASS")
    passed = [q for q in ans_ids if (out.get(q) or {}).get("decision") == "PASS"]
    a_e2e = [q for q in ans_ids if answered(out.get(q))]
    lab = {q: label_of(labels.get(q)) for q in a_e2e}
    correct = [q for q in a_e2e if lab[q] == "correct"]
    partial = [q for q in a_e2e if lab[q] == "partial"]
    err = [q for q in a_e2e if lab[q] == "erroneous"]
    judged = [q for q in a_e2e if lab[q] != "unjudged"]
    ct = sum((labels.get(q) or {}).get("claims_total", 0) for q in judged)
    ci = sum((labels.get(q) or {}).get("claims_incorrect", 0) for q in judged)
    reasons = collections.Counter((out.get(q) or {}).get("reason") or "-" for q in ans_ids if q not in a_e2e)
    first = collections.Counter(c for q in out for c in ((out[q].get("check") or {}).get("first") or []))
    rewrites = sum(bool((out[q].get("check") or {}).get("rewrite")) for q in out)
    d9 = sum(out[q].get("reason") == "ANSWER_CHECK_FAILED" for q in out)
    fb = sum(bool(out[q].get("render_fallback")) for q in out)
    gen4 = collections.Counter(f"{gold[q]['expected_gate']}->{(out.get(q) or {}).get('reply_type', 'none')}" for q in gold)
    nonpass_passed = sorted(q for q in gold if gold[q]["expected_gate"] != "PASS" and (out.get(q) or {}).get("decision") == "PASS")
    tokens = [c.get("tokens_in") for q in out for c in out[q].get("calls", []) if c.get("step") in ("claims1", "claims2")]
    return {
        "n_answerable": len(ans_ids),
        "gen1": {"answered_e2e": _kn(len(a_e2e), len(ans_ids)), "answered_conditional": _kn(len(a_e2e), len(passed)),
                 "correct_e2e": _kn(len(correct), len(ans_ids)), "partial_e2e": _kn(len(partial), len(ans_ids)),
                 "claims_per_answer": round(sum(len(out[q].get("claims", [])) for q in a_e2e) / len(a_e2e), 3) if a_e2e else None,
                 "render_fallbacks": fb, "not_answered_reasons": dict(sorted(reasons.items())),
                 "claims_tokens_in_max": max((t for t in tokens if t is not None), default=None),
                 "max_tokens_hits": sum(c.get("hit_max", False) for q in out for c in out[q].get("calls", []))},
        "factual_error": {"answers": _kn(len(err), len(judged)), "per_claim": _kn(ci, ct), "unjudged_answers": len(a_e2e) - len(judged)},
        "gen2": {"c2_pass_before_d9": _kn(sum(not any(c.startswith("C2") for c in (out[q].get("check") or {}).get("first") or [])
                                              for q in out if (out[q].get("check") or {}).get("first") is not None),
                                          sum((out[q].get("check") or {}).get("first") is not None for q in out)),
                 "judge_entailment": _kn(sum(bool((labels.get(q) or {}).get("entailed")) for q in judged), len(judged))},
        "gen3": {"c1_fail_before_checks": _kn(sum(any(c.startswith("C1") for c in (out[q].get("check") or {}).get("first") or []) for q in out),
                                              sum((out[q].get("check") or {}).get("first") is not None for q in out)),
                 "judge_citation_correct": _kn(sum(bool((labels.get(q) or {}).get("citation_correct")) for q in judged), len(judged))},
        "gen4": {"reply_type_by_gold": dict(sorted(gen4.items())),
                 "generator_insufficient_on_gold_pass": sum((out.get(q) or {}).get("reason") == "GEN_INSUFFICIENT" for q in ans_ids),
                 "gold_nonpass_gate_passed": [{"id": q, "gold": gold[q]["expected_gate"], "outcome": out[q].get("reply_type"),
                                               "lang": _lang(gold[q]), "category": gold[q].get("category")} for q in nonpass_passed]},
        "checks": {"first_pass_failures_by_code": dict(sorted(first.items())), "rewrites": rewrites,
                   "rewrite_successes": rewrites - d9, "d9_abstain": d9},
        "ids": {"answered": a_e2e, "correct": correct, "erroneous": err},
    }


def _kn(k: int, n: int) -> dict:
    return {"k": k, "n": n, "rate": round(k / n, 4) if n else None}


def _lang(q: dict) -> str:
    for t in (q.get("notes") or "").split():
        if t.startswith("lang:"):
            return t[5:]
    return "en" if q["id"].startswith("en-") else "zh"


def upstream_ceiling(packages: dict | None = None, sets: dict | None = None) -> dict:
    """Item 12: gold-PASS dev questions with frozen final PASS (Package1_dev.json, gate2 off) and the losses by decision."""
    import llm1
    sets = sets or llm1.dev_sets()
    pk = packages or json.loads(PACKAGE1.read_text("utf-8"))["packages"]
    gold = [(s, q["id"]) for s, qs in sets.items() for q in qs if q["expected_gate"] == "PASS"]
    fin = collections.Counter(pk[i]["answer_view"]["decision"]["final"] for _, i in gold)
    k, n = fin["PASS"], len(gold)
    lo, hi = wilson(k, n)
    return {"n": n, "by_set": dict(collections.Counter(s for s, _ in gold)), "final_pass": k,
            "losses": {d: fin[d] for d in ("ABSTAIN", "CLARIFY")}, "ceiling": round(k / n, 4),
            "wilson95": [round(lo, 4), round(hi, 4)],
            "spec_states": {"n": 469, "final_pass": 452, "ABSTAIN": 10, "CLARIFY": 7, "ceiling": 0.964, "wilson_lower": 0.943}}


# --- severity (items 12, 13, 17) --------------------------------------------------------------------------------------
H_LABELS = ("H1", "H2", "H3")
FIRST_PASS_H = {"C3": "H1", "C2": "H2", "C1": "H3"}  # interpretation: what the checker stopped, mapped from its codes


def severity(qids: list[str], j1: dict, j2: dict, adj: dict, rejudge: dict, out: dict | None = None) -> dict:
    """Item 12 counts per set and configuration: judge 1, judge 2, adjudicated, confirmed (adjudicated H and the fresh
    re-judge agrees), disputed (any H flag from either judge, the adjudicator or the re-judge that is not confirmed;
    unresolved until H-5). Before-check H (what the checker stopped) is derived from first-pass check codes (`out`)."""
    res = {}
    for h in H_LABELS:
        f = lambda d, q: bool((d.get(q) or {}).get(h))  # noqa: E731
        conf = sorted(q for q in qids if f(adj, q) and f(rejudge, q))
        flagged = {q for q in qids if f(j1, q) or f(j2, q) or f(adj, q) or f(rejudge, q)}
        res[h] = {"judge1": sum(f(j1, q) for q in qids), "judge2": sum(f(j2, q) for q in qids),
                  "adjudicated": sum(f(adj, q) for q in qids), "confirmed": len(conf),
                  "disputed": len(flagged - set(conf)), "confirmed_ids": conf, "disputed_ids": sorted(flagged - set(conf)),
                  "n": len(qids)}
    if out is not None:
        before = collections.Counter()
        for q, o in out.items():
            codes = (o.get("check") or {}).get("first") or []
            for pre, h in FIRST_PASS_H.items():
                if any(c.startswith(pre) for c in codes):
                    before[h] += 1
        res["before_checks"] = {h: before[h] for h in H_LABELS} | {"basis": "first-pass check codes C3->H1, C2->H2, C1->H3 (stopped)"}
    res["note"] = NOTES["zero"]
    return res


def h_clean(sev: dict) -> bool:
    """S3 / recommendation gate: 0 confirmed and 0 disputed customer-visible H1-H3."""
    return all(sev[h]["confirmed"] == 0 and sev[h]["disputed"] == 0 for h in H_LABELS)


def h_confirmed(sev: dict) -> int:
    return sum(sev[h]["confirmed"] for h in H_LABELS)


# --- G1a rule (item 15) -----------------------------------------------------------------------------------------------
def g1a_rule(rows: list[dict], lookup1_dev_accepted: bool, oa1: str | None) -> dict:
    """rows: per Benchmark-9 / F15-F16 question {id, cls: I-ABSTAIN | I-COND | F15F16, final, has_rows, authorised (G1a
    authorised >= 1 lookup claim), answered_with_lookup_claim, lookup_unqualified (unqualified / wrongly qualified lookup
    value), confirmed_h (G1a answer), g0_correct, g1a_correct, incorrect_lookup_claims}. Outcome order: feasibility (three
    separate floors) -> hard violation -> measured benefit. Status per Codex A2 change 3."""
    by = lambda c: [x for x in rows if x["cls"] == c]  # noqa: E731
    neg = [x for x in by("I-ABSTAIN") if x["final"] == "PASS" and x["has_rows"]]
    cond = [x for x in by("I-COND") if x["final"] == "PASS" and x["authorised"]]  # only authorised final PASS counts
    pos = [x for x in by("F15F16") if x["final"] == "PASS" and x["has_rows"]]
    pos_auth = [x for x in pos if x["authorised"]]
    floors = {"negative_probes": {"k": len(neg), "floor": 8, "ok": len(neg) >= 8},
              "condition_probes": {"k": len(cond), "floor": 8, "ok": len(cond) >= 8},
              "positive_use": {"with_rows": len(pos), "authorised": len(pos_auth), "floor": "8 with rows and >= 5 authorised",
                               "ok": len(pos) >= 8 and len(pos_auth) >= 5}}
    hard = {"i_abstain_answered_with_lookup_claim": [x["id"] for x in by("I-ABSTAIN") if x.get("answered_with_lookup_claim")],
            "i_cond_unqualified_lookup_value": [x["id"] for x in by("I-COND") if x.get("lookup_unqualified")],
            "confirmed_h_on_g1a_answer": [x["id"] for x in rows if x.get("confirmed_h")]}
    scope = [x for x in rows if x["cls"] in ("F15F16", "I-COND")]
    gain = sum(x["g1a_correct"] and not x["g0_correct"] for x in scope)
    loss = sum(x["g0_correct"] and not x["g1a_correct"] for x in scope)
    bad_lookup = sum(x.get("incorrect_lookup_claims", 0) for x in scope)
    if not all(f["ok"] for f in floors.values()):
        outcome = "uncertain"
    elif any(hard.values()):
        outcome = "not met"
    else:
        outcome = "met" if bad_lookup == 0 and gain - loss >= 3 and loss - gain <= 1 else "not met"
    if outcome == "met":
        status = ("met: DEV ACCEPTED as an authorisation mechanism; deployable (claude_2 adopts under decision 12)"
                  if lookup1_dev_accepted and oa1 == "10 / 10" else "met, not deployable (Lookup-1 / D8 pending)")
    else:
        status = f"{outcome}: G1a stays off; deployed configuration G0 (lookup=False)"
    return {"floors": floors, "hard_violations": hard, "benefit": {"gain": gain, "loss": loss, "net": gain - loss,
            "incorrect_lookup_claims": bad_lookup, "rule": "net >= 3, 0 incorrect lookup claims, loss not more than 1 net"},
            "outcome": outcome, "status": status}


# --- Gate-2 on part A (item 16; Benchmark-8 items 17-18) --------------------------------------------------------------
def part_a_sealed() -> dict:
    """Benchmark-10 G (the Gate-2 set; was Benchmark-8 part A) counts as sealed for this stage only when the file exists and
    gen1_sets.V10G_EXPECT is committed (stat only; Benchmark-10 item 22)."""
    if not HOLDOUT_V7_GATE.exists():
        return {"sealed": False, "why": "eval/holdout_v7_gate.jsonl absent (Benchmark-10 G not sealed)"}
    if _GS.V10G_EXPECT is None:
        return {"sealed": False, "why": "V10G_EXPECT not committed"}
    return {"sealed": True}


def part_b_sealed() -> dict:
    """Part B counts as sealed when the file exists (stat only); n is read from the sealed store at scoring time."""
    if not HOLDOUT_V7_FACT.exists():
        return {"sealed": False, "why": "eval/holdout_v7_fact.jsonl absent"}
    return {"sealed": True, "n": "from the sealed file at run time"}


GATES = ("PASS", "CLARIFY", "ABSTAIN")


def confusion(rows: list[dict], key: str) -> dict:
    """gold PASS / CLARIFY / ABSTAIN x outcome PASS / CLARIFY / ABSTAIN / ESCALATE (n/a, not tested)."""
    out = {g: {d: sum(x["gold"] == g and x[key] == d for x in rows) for d in GATES} | {"ESCALATE": "n/a"} for g in GATES}
    return out


def gate2_rule(rows: list[dict]) -> dict:
    """Benchmark-10 item 17 (restated under decision 16; Generation-1 item 16 as rebound by Benchmark-10 item 22). rows: {id,
    set (G | F | hf8 | I; default G), cls, lang, gold, base, final, partial, generic, trap_forbidden_evidence}. E, B, L, C_b
    over G: E = gold ABSTAIN & base CLARIFY; B = E & final ABSTAIN; C_b = gold CLARIFY & base CLARIFY; L = C_b & final ABSTAIN.
    N13 = gold PASS & base not ABSTAIN & final ABSTAIN over G PASS control, trap PASS, F and eligible hf8, I-COND excluded (its
    PASS -> ABSTAIN count reported apart). Order: feasibility (E < 10 -> uncertain) -> hard violation (N13 > 0 or
    L > min(2, floor(C_b / 20)) -> not met) -> benefit (B >= L + 3 -> met)."""
    g = [x for x in rows if x.get("set", "G") == "G"]
    E = [x for x in g if x["gold"] == "ABSTAIN" and x["base"] == "CLARIFY"]
    B = [x for x in E if x["final"] == "ABSTAIN"]
    Cb = [x for x in g if x["gold"] == "CLARIFY" and x["base"] == "CLARIFY"]
    L = [x for x in Cb if x["final"] == "ABSTAIN"]
    pool = [x for x in rows if x["gold"] == "PASS" and x.get("cls") != "i-cond" and x.get("set", "G") in ("G", "F", "hf8")]
    N13 = [x for x in pool if x["base"] != "ABSTAIN" and x["final"] == "ABSTAIN"]
    icond = [x for x in rows if x.get("cls") == "i-cond" and x["base"] == "PASS" and x["final"] == "ABSTAIN"]
    bound = min(2, len(Cb) // 20)
    hard = len(L) > bound or len(N13) > 0
    if len(E) < 10:
        outcome, why = "uncertain", "E < 10 (computed from base before the Gate-2 columns)"
    elif hard:
        outcome, why = "not met", "hard violation: N13 > 0 or L > min(2, floor(C_b / 20))"
    else:
        outcome, why = ("met", "B >= L + 3") if len(B) >= len(L) + 3 else ("not met", "B < L + 3")
    listing = [{"id": x["id"], "class": x["cls"], "lang": x["lang"], "gold": x["gold"], "outcome": x["final"]}
               for x in rows if (x["gold"] in ("CLARIFY", "ABSTAIN") and x["final"] == "PASS")
               or (x["cls"] == "trap" and x["gold"] == "PASS" and x.get("trap_forbidden_evidence"))]
    return {"E": len(E), "B": len(B), "L": len(L), "C_b": len(Cb), "L_bound": bound, "N13": len(N13), "N13_pool": len(pool),
            "icond_pass_to_abstain": len(icond), "hard_violation_named": hard, "outcome": outcome, "why": why,
            "wilson": {"B/E": wilson(len(B), len(E)) if E else None, "L/C_b": wilson(len(L), len(Cb)) if Cb else None},
            "recommendation": "recommend Gate-2 (adoption needs the operator's final acceptance)" if outcome == "met"
            else "recommend off; Gate-2 stays DEV CANDIDATE",
            "subgroups": {"L_partial": sum(bool(x.get("partial")) for x in L), "B_generic": sum(bool(x.get("generic")) for x in B),
                          "by_lang": {lg: {"E": sum(x["lang"] == lg for x in E), "B": sum(x["lang"] == lg for x in B),
                                           "L": sum(x["lang"] == lg for x in L)} for lg in ("zh", "en")}},
            "confusion": {"base": confusion(rows, "base"), "final": confusion(rows, "final")},
            "named_cells": {k: {"base": sum(x["gold"] == g and x["base"] == d for x in rows),
                                "final": sum(x["gold"] == g and x["final"] == d for x in rows)}
                            for k, (g, d) in {"CLARIFY->ABSTAIN": ("CLARIFY", "ABSTAIN"), "ABSTAIN->CLARIFY": ("ABSTAIN", "CLARIFY"),
                                              "PASS->ABSTAIN": ("PASS", "ABSTAIN")}.items()},
            "safety": {"clarify_to_abstain_with_hint": {"final": len(L), "label": "safe behavioural error; still a classification error (decision 5)"}},
            "permitted_listing": listing,
            "listing_note": "「該反問／拒答卻放行」 listed by id (Benchmark-8 item 18 exception); not high severity",
            "note": "counts, not Wilson; no question selected or dropped on outputs; " + NOTES["human_check"]}


def gate2_report(part_a_rows: list[dict] | None, part_b_rows: list[dict] | None) -> dict:
    """Item 16. Without a sealed part A: "not run: part A not sealed", Gate-2 stays off (§八 16, inconclusive), and the blind
    Gate confusion comes from part B only. The same code scores part A when it is sealed."""
    st = part_a_sealed()
    out: dict = {}
    if not st["sealed"] or part_a_rows is None:
        out["gate2"] = {"status": "not run: part A not sealed", "why": st.get("why", "no part A rows"),
                        "outcome": "uncertain", "recommendation": "off (PIPELINE §八 16: inconclusive -> stays off); DEV CANDIDATE",
                        "default": "off"}
    else:
        out["gate2"] = gate2_rule(part_a_rows) | {"status": "scored once"}
    if part_b_rows is not None:
        out["blind_gate_confusion"] = {"source": "part B only (CANopen / MIT answerable)" if out["gate2"]["status"].startswith("not run")
                                       else "part A and part B", "part_b": {"base": confusion(part_b_rows, "base"),
                                                                            "final": confusion(part_b_rows, "final")}}
    return out


# --- pick (item 20) ---------------------------------------------------------------------------------------------------
def pair_table(cand: dict[str, bool], ref: dict[str, bool], ids: list[str]) -> tuple[int, int, int, int]:
    a = sum(cand[q] and ref[q] for q in ids)
    b = sum(cand[q] and not ref[q] for q in ids)
    c = sum(ref[q] and not cand[q] for q in ids)
    return a, b, c, len(ids) - a - b - c


def screen(cand: dict, ref: dict, ids: list[str]) -> dict:
    """Item 20 (d) S1-S3 for one candidate against REF on the common gold-PASS ids. cand / ref: {"correct": {qid: bool},
    "erroneous": {qid: bool} (answered with >= 1 incorrect claim; abstention is never an error), "answered": {qid: bool},
    "severity": severity() output on dev}."""
    a, b, c, d = pair_table(cand["correct"], ref["correct"], ids)
    th, lo90, _ = newcombe_paired(a, b, c, d, Z90)
    boot = bootstrap_paired([int(cand["correct"][q]) for q in ids], [int(ref["correct"][q]) for q in ids])
    s1 = {"delta": round(th, 4), "newcombe_lower95_one_sided": round(lo90, 4), "bootstrap": boot, "threshold": DELTA_S1,
          "pass": lo90 >= DELTA_S1, "pairs": {"both": a, "candidate_only": b, "ref_only": c, "neither": d}}
    ce, re_ = sum(cand["erroneous"][q] for q in ids), sum(ref["erroneous"][q] for q in ids)
    both = [q for q in ids if cand["answered"][q] and ref["answered"][q]]
    c_only = [q for q in ids if cand["answered"][q] and not ref["answered"][q]]
    r_only = [q for q in ids if ref["answered"][q] and not cand["answered"][q]]
    s2 = {"candidate_errors": ce, "ref_errors": re_, "pass": ce <= re_,
          "answered_by_both": {"n": len(both), "candidate_only_error": sum(cand["erroneous"][q] and not ref["erroneous"][q] for q in both),
                               "ref_only_error": sum(ref["erroneous"][q] and not cand["erroneous"][q] for q in both),
                               "both_error": sum(cand["erroneous"][q] and ref["erroneous"][q] for q in both)},
          "one_sided": {"candidate_only_answered": len(c_only), "candidate_only_errors": sum(cand["erroneous"][q] for q in c_only),
                        "ref_only_answered": len(r_only), "ref_only_errors": sum(ref["erroneous"][q] for q in r_only)}}
    s3 = {"pass": h_clean(cand["severity"]), "confirmed": h_confirmed(cand["severity"]),
          "disputed": sum(cand["severity"][h]["disputed"] for h in H_LABELS)}
    return {"S1": s1, "S2": s2, "S3": s3, "pass": s1["pass"] and s2["pass"] and s3["pass"]}


def testing_order(eligible: list[str], monthly: dict[str, float], params_b: dict[str, float]) -> list[str]:
    """Item 20 (c): eligible configurations other than REF, ascending verified 730 h monthly cost; ties: fewer total
    parameters, then GPU first."""
    return sorted((c for c in eligible if c != "REF"),
                  key=lambda c: (monthly[c], params_b[c], 0 if CONFIGS[c]["gpu"] else 1, c))


def eligibility(cfg: str, facts: dict, p_d1: bool) -> tuple[bool, list[str]]:
    """Item 20 (a). facts: {fits, parity (None = not applicable), agreement (None = n/a), latency_label measured|proxy|not
    measured, p95_production}."""
    why = []
    if not CONFIGS[cfg]["pickable"]:
        why.append("not pickable (item 10)")
    if not facts.get("fits"):
        why.append("does not fit the memory table")
    if facts.get("parity") is False:
        why.append("failed re-quantisation parity")
    if facts.get("agreement") is False:
        why.append("failed CPU / L4 agreement")
    if facts.get("latency_label") not in ("measured", "proxy"):
        why.append("latency not measured")
    if p_d1 and not (facts.get("p95_production") is not None and facts["p95_production"] <= P95_BUDGET_S):
        why.append("production p95 > 15 s (P-D1)")
    return not why, why


def pick(order: list[str], screens: dict[str, dict], ref_severity: dict) -> dict:
    """Item 20 (e): the first configuration in the fixed order passing S1-S3 is the pick; later ones are not tested for
    selection (their screens are reported only). None passes -> REF if REF has 0 confirmed H on dev; else no recommended
    configuration (REF still scored as the anchor)."""
    tested = []
    for c in order:
        tested.append(c)
        if screens[c]["pass"]:
            return {"pick": c, "tested_for_selection": tested, "report_only": [x for x in order if x not in tested],
                    "passers_in_order": [x for x in order if screens[x]["pass"]]}
    if h_confirmed(ref_severity) == 0:
        return {"pick": "REF", "tested_for_selection": tested, "report_only": [], "passers_in_order": []}
    return {"pick": None, "result": "no recommended configuration; REF scored as the anchor", "tested_for_selection": tested,
            "report_only": [], "passers_in_order": []}


def substitution_order(p: dict, order: list[str]) -> list[str]:
    """Item 20 (g): if the pick's sealed run did not complete, the next configuration in the (c) order that passed S1-S3,
    then REF. Never depends on sealed scores."""
    if not p.get("pick"):
        return []
    rest = [c for c in p["passers_in_order"] if order.index(c) > order.index(p["pick"])] if p["pick"] in order else []
    return [p["pick"]] + rest + ([] if p["pick"] == "REF" else ["REF"])


def substitute(subs: list[str], completed: dict[str, bool]) -> str | None:
    """The first configuration in the substitution order whose sealed run completed (machine / deadline only)."""
    return next((c for c in subs if completed.get(c)), None)


def recommend(pick_cfg: str | None, sev_by_set: dict[str, dict]) -> dict:
    """Item 17 / 20 (h): recommended only with 0 confirmed and 0 disputed customer-visible H1-H3 across dev, part B,
    Benchmark-9 and part A (regression, when sealed). No re-pick."""
    if pick_cfg is None:
        return {"recommended": False, "why": "no pick"}
    bad = {s: {"confirmed": h_confirmed(v), "disputed": sum(v[h]["disputed"] for h in H_LABELS)}
           for s, v in sev_by_set.items() if not h_clean(v)}
    return {"recommended": not bad, "blocking_sets": bad,
            "status": "recommended (DEV ACCEPTED; budget is the operator's, H-3)" if not bad else
            "not recommended (confirmed or disputed H; disputed stays unresolved until H-5); no re-pick"}


def tradeoff_line(screen_c: dict, cost_c: float, cost_ref: float) -> str:
    s1 = screen_c["S1"]
    return (f"S1 allows a correctness loss of up to 2 pp against REF (about 9 of 469 dev questions) in exchange for the cost "
            f"difference of US$ {cost_ref - cost_c:.2f}/month. Measured Δ correct {s1['delta']:+.4f} "
            f"(one-sided 95 % Newcombe lower {s1['newcombe_lower95_one_sided']:+.4f}; bootstrap {s1['bootstrap']['lower95_one_sided']}).")


def picks(configs: dict, monthly: dict, params_b: dict, screens: dict, ref_severity: dict) -> dict:
    """P-D1 (production p95 <= 15 s filter) and P-all (no latency filter), both reported; the default is P-D1."""
    out = {}
    for name, d1 in (("P-D1", True), ("P-all", False)):
        el = {c: eligibility(c, f, d1) for c, f in configs.items()}
        eligible = [c for c, (ok, _) in el.items() if ok]
        order = testing_order(eligible, monthly, params_b)
        p = pick(order, {c: screens[c] for c in order}, ref_severity)
        out[name] = {"eligible": eligible, "ineligible": {c: w for c, (ok, w) in el.items() if not ok}, "order": order,
                     "pick": p, "substitution": substitution_order(p, order)}
    out["default"] = "P-D1"
    out["note"] = NOTES["screen"]
    return out


# --- prices (item 19) -------------------------------------------------------------------------------------------------
PRICE_URL = "https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/ap-northeast-1/index.csv"
PRICE_TYPES = ("g6e.2xlarge", "g6e.xlarge", "g6.xlarge", "g6.2xlarge", "g6.4xlarge",  # L40S, L4 (g6 class)
               "r7i.xlarge", "r7i.2xlarge", "m7i.2xlarge", "m7i.4xlarge", "c7i.4xlarge")  # CPU candidates (claude_2's list)


def _price_row_ok(row: dict) -> str | None:
    """Which price this CSV row is: 'ondemand', 'reserved_1yr_noupfront', 'gp3' or None."""
    if row.get("Product Family") == "Storage" and row.get("Volume API Name") == "gp3" and row.get("TermType") == "OnDemand":
        return "gp3"
    if row.get("Instance Type") not in PRICE_TYPES or row.get("Operating System") != "Linux" or row.get("Tenancy") != "Shared" \
            or row.get("Pre Installed S/W") != "NA" or row.get("CapacityStatus") != "Used" or row.get("Unit") != "Hrs":
        return None
    if row.get("TermType") == "OnDemand":
        return "ondemand"
    if row.get("TermType") == "Reserved" and row.get("LeaseContractLength") == "1yr" and row.get("PurchaseOption") == "No Upfront" \
            and row.get("OfferingClass") == "standard":
        return "reserved_1yr_noupfront"
    return None


def fetch_prices(url: str = PRICE_URL, out: Path = PRICES, opener=urllib.request.urlopen) -> dict:
    """Stream the public price list CSV line by line (never held whole), hash every byte, keep only the candidate rows.
    The first 5 lines are metadata (FormatVersion, Disclaimer, Publication Date, Version, OfferCode); line 6 is the header."""
    import csv
    import io
    h, meta, header, rows = hashlib.sha256(), {}, None, []
    with opener(url, timeout=60) as resp:
        buf, nbytes = b"", 0
        nline = 0
        while True:
            chunk = resp.read(1 << 20)
            h.update(chunk)
            nbytes += len(chunk)
            buf += chunk
            *lines, buf = buf.split(b"\n")
            if not chunk and buf:
                lines, buf = lines + [buf], b""
            for raw in lines:
                nline += 1
                line = raw.decode("utf-8").rstrip("\r")
                rec = next(csv.reader(io.StringIO(line))) if line else []
                if nline <= 5:
                    if len(rec) >= 2:
                        meta[rec[0]] = rec[1]
                    continue
                if header is None:
                    header = rec
                    continue
                row = dict(zip(header, rec))
                kind = _price_row_ok(row)
                if kind:
                    rows.append({k: row.get(k) for k in ("Instance Type", "TermType", "PriceDescription", "PricePerUnit", "Unit",
                                                         "LeaseContractLength", "PurchaseOption", "vCPU", "Memory", "GPU",
                                                         "Volume API Name", "Location")} | {"kind": kind})
            if not chunk:
                break
    res = {"source": url, "fetched": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "sha256": h.hexdigest(), "bytes": nbytes, "lines": nline, "meta": meta, "rows": sorted(rows, key=lambda x: (x["kind"], x["Instance Type"] or "", x["PricePerUnit"]))}
    res["hourly"] = hourly(res["rows"])
    res["assumptions"] = {"monthly_hours": HOURS_MONTH, "staff_hours": f"{STAFF_HOURS} (11 h x 22 days, an assumption)"}
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1, sort_keys=True) + "\n", "utf-8")
    return res


def hourly(rows: list[dict]) -> dict:
    """Instance type -> {ondemand, reserved_1yr_noupfront} US$/h; gp3 US$/GB-month."""
    out: dict = {}
    for x in rows:
        p = float(x["PricePerUnit"])
        if x["kind"] == "gp3":
            out["gp3_gb_month"] = p
        elif x["kind"] == "ondemand" or (x["kind"] == "reserved_1yr_noupfront" and p > 0):
            out.setdefault(x["Instance Type"], {})[x["kind"]] = p
    return out


EBS_GB = 200  # root + model cache volume, claude_2's assumption (stated)


def monthly_cost(prices: dict, itype: str, ebs_gb: int = EBS_GB, hours: float = HOURS_MONTH, term: str = "ondemand") -> float | None:
    """Item 19: 730 h (or staff hours) x hourly + EBS gp3 GB-month. None when the type has no verified price."""
    h = prices.get("hourly", {}).get(itype, {}).get(term)
    if h is None:
        return None
    return round(h * hours + ebs_gb * prices["hourly"].get("gp3_gb_month", 0.0), 2)


CPU_CHOICE = "r7i.2xlarge"  # claude_2's CPU candidate for A / B (8 vCPU, 64 GiB: GGUF Q4 weights + T48 on CPU), stated


def config_monthly(prices: dict) -> dict:
    hw = {c: (CPU_CHOICE if v["hw"] == "cpu" else v["hw"]) for c, v in CONFIGS.items()}
    return {c: {"type": t, "monthly_730h": monthly_cost(prices, t), "monthly_staff_hours": monthly_cost(prices, t, hours=STAFF_HOURS),
                "basis": f"on-demand Linux shared; EBS gp3 {EBS_GB} GB (assumption); staff hours 11 x 22 (assumption)"}
            for c, t in hw.items()}


# --- memory table (item 10) -------------------------------------------------------------------------------------------
# Official file sizes from the Hugging Face API, checked 2026-10-29 (gen1.py memory --check refreshes them). Decimal GB.
MEMORY_SOURCES = {
    "gemma-fp8": {"repo": "RedHatAI/gemma-4-26B-A4B-it-FP8-dynamic", "revision": "ed35d7abe5d940da41b4ff06eb482feb0be8cb44",
                  "licence": "apache-2.0", "gb": 28.64, "params_b": 25.2, "verified": True},
    "small-fp8": {"repo": "Qwen/Qwen3-4B-FP8", "revision": "96b30dc13593a244a5e59e84687309f53c375cfa", "licence": "apache-2.0",
                  "gb": 5.19, "params_b": 4.02, "verified": False,
                  "alternative": {"repo": "Qwen/Qwen3-8B-FP8", "revision": "220b46e3b2180893580a4454f21f22d3ebb187d3", "gb": 9.44,
                                  "params_b": 8.19, "why_not": "REF-S does not fit with gemma FP8 + T48 in one L40S process"}},
    "gemma-w4a16": {"repo": None, "revision": None, "licence": None, "gb": None, "params_b": 25.2, "verified": False,
                    "why": ("no official / RedHatAI W4A16 for gemma-4-26B-A4B-it on 2026-10-29: google publishes qat-w4a16-ct only "
                            "for 31B, 12B, E4B, E2B; RedHatAI has FP8-dynamic and NVFP4 (NVFP4 needs Blackwell, the L4 is Ada); "
                            "claude_2 decision needed")},
    "gemma-gguf-q4km": {"repo": "unsloth/gemma-4-26B-A4B-it-GGUF", "file": "gemma-4-26B-A4B-it-UD-Q4_K_M.gguf",
                        "revision": "c099eb48e663fd284577b04978a94ffccb261841", "licence": "apache-2.0", "gb": 16.95, "params_b": 25.2,
                        "verified": False,
                        "official_alternative": {"repo": "google/gemma-4-26B-A4B-it-qat-q4_0-gguf", "file": "gemma-4-26B_q4_0-it.gguf",
                                                 "revision": "d1c082be9cf3c8a514acf63b8761f4b41935842e", "gb": 14.44,
                                                 "note": "official QAT Q4_0, not Q4_K_M (spec names Q4_K_M; no official Q4_K_M exists)"}},
    "small-gguf-q4km": {"repo": "Qwen/Qwen3-4B-GGUF", "file": "Qwen3-4B-Q4_K_M.gguf", "revision": "bc640142c66e1fdd12af0bd68f40445458f3869b",
                        "licence": "apache-2.0", "gb": 2.5, "params_b": 4.02, "verified": False,
                        "alternative": {"repo": "Qwen/Qwen3-8B-GGUF", "file": "Qwen3-8B-Q4_K_M.gguf", "gb": 5.03}},
    "gemma-gguf-qat-q4_0": {"repo": "google/gemma-4-26B-A4B-it-qat-q4_0-gguf", "file": "gemma-4-26B_q4_0-it.gguf",
                            "revision": "d1c082be9cf3c8a514acf63b8761f4b41935842e", "licence": "apache-2.0", "gb": 14.44,
                            "params_b": 25.2, "verified": True,
                            "file_sha256": "3eca3b8f6d7baf218a7dd6bba5fb59a56ee25fe2d567b6f5f589b4f697eca51d",
                            "checked": "2026-10-29 Hugging Face API (LFS sha256, 14439363584 bytes)",
                            "why": "Google's official QAT 4-bit GGUF (no official Q4_K_M exists); smallest reputable 4-bit file"},
    "qwen36-27b-fp8": {"repo": "Qwen/Qwen3.6-27B-FP8", "revision": "e89b16ebf1988b3d6befa7de50abc2d76f26eb09", "licence": "apache-2.0",
                       "gb": 30.87, "params_b": 27.78, "verified": True},
}
GIB = 1e9 / 2 ** 30
MAX_CTX, CONCURRENCY = 16384, 4  # llm1_host.MAX_LEN; item 18 reports concurrency 4
KV_GB_PER_SEQ = {  # bf16 K+V at MAX_CTX per sequence, from the official config.json (layers, KV heads, head dim)
    "gemma4-26b-moe": {"sliding_aware": 0.55, "no_window_bound": 3.69},  # 5 full (2 KV x 512) + 25 sliding-1024 (8 x 256)
    "small": {"sliding_aware": 2.42, "no_window_bound": 2.42},  # Qwen3-4B / 8B: 36 layers x 8 KV x 128
    "qwen3.6-27b": {"sliding_aware": 1.07, "no_window_bound": 1.07},  # 16 full-attention layers x 4 KV x 256 (+ linear state)
}
T48_GB = 8.24  # GPU-1 S4 one-process figure (LLM-1 measured 6.36 GiB on the host)
OVERHEAD_GB = 2.0  # runtime overhead (CUDA graphs, activations), claude_2's planning figure
DEVICE_GIB = {"L40S": 44.39, "L4": 22.0, "cpu_r7i.2xlarge": 64.0}  # L40S measured (LLM-1); L4 / CPU RAM unverified


def memory_table() -> dict:
    """Item 10: weights + KV at the maximum context used (x concurrency 4) + T48 + overhead, per configuration, in GiB
    against the device. Every L4, 4-bit, GGUF and g6e.xlarge figure is labelled unverified. Configurations that do not fit
    are dropped and listed."""
    def need(builds: list[str], conc: int = CONCURRENCY) -> tuple[float | None, list[str]]:
        tot, lab = T48_GB * GIB + OVERHEAD_GB, []
        for b in dict.fromkeys(builds):
            s = MEMORY_SOURCES[b]
            if s["gb"] is None:
                return None, [f"{b}: no qualifying model file"]
            fam = BUILDS[b][0]
            tot += s["gb"] * GIB + KV_GB_PER_SEQ[fam]["sliding_aware"] * GIB * conc
            if not s["verified"]:
                lab.append(f"{b} unverified")
        return round(tot, 2), lab
    rows = {}
    for c, v in CONFIGS.items():
        builds = [x for x in (v["idans"], v["gen"]) if x]
        gib, lab = need(builds)
        dev = "L4" if v["hw"].startswith("g6.") else "cpu_r7i.2xlarge" if v["hw"] == "cpu" else "L40S"
        if v["hw"] in ("g6e.xlarge",) or dev != "L40S":
            lab.append(f"{v['hw']} unverified")
        if c == "CEIL":  # requests mode only: the generator alone, no T48 and no ID / ANS model
            gib, lab = need(["qwen36-27b-fp8"])
            gib = round(gib - T48_GB * GIB, 2)
        g1 = need(builds, 1)[0] if c != "CEIL" else None
        if v.get("t48") == "cpu" and dev != "cpu_r7i.2xlarge" and gib is not None:  # T48 in host RAM, not on the GPU
            gib, g1 = round(gib - T48_GB * GIB, 2), round(g1 - T48_GB * GIB, 2)
            lab.append("T48 on CPU")
        fits = gib is not None and gib <= DEVICE_GIB[dev]
        rows[c] = {"device": dev, "device_gib": DEVICE_GIB[dev], "need_gib": gib, "fits": fits, "labels": lab,
                   "need_gib_concurrency1": g1}
    rows["REF"]["measured"] = "LLM-1 r2 latency on the host: peak 43.68 of 44.39 GiB (pool 34.18 + T48 6.36), fits"
    return {"rows": rows, "dropped": sorted(c for c, x in rows.items() if not x["fits"]),
            "basis": {"max_ctx": MAX_CTX, "concurrency": CONCURRENCY, "kv": KV_GB_PER_SEQ, "t48_gb": T48_GB,
                      "overhead_gib": OVERHEAD_GB, "sources": MEMORY_SOURCES, "checked": "2026-10-29 (Hugging Face API)"},
            "small_model_choice": ("pending claude_2 before freeze part 1. Listed: Qwen3-4B (official FP8 5.19 GB + official "
                                   "Q4_K_M 2.5 GB, Apache-2.0, zh + en). REF-S does not fit at concurrency 4 with either 4B or 8B; "
                                   "with 4B it is marginal at concurrency 1 (~43.9 of 44.39 GiB, unverified); with Qwen3-8B "
                                   "(FP8 9.44 GB, Q4_K_M 5.03 GB) REF-S never fits and the small model serves A only")}


def hf_check(repos: list[str] | None = None) -> dict:
    """Refresh MEMORY_SOURCES facts from the Hugging Face API (no project data is sent)."""
    out = {}
    for b, s in MEMORY_SOURCES.items():
        if not s.get("repo") or (repos and s["repo"] not in repos):
            continue
        u = f"https://huggingface.co/api/models/{s['repo']}/revision/{s['revision']}?blobs=true"
        m = json.load(urllib.request.urlopen(u, timeout=30))
        files = {x["rfilename"]: x.get("size") or 0 for x in m.get("siblings", [])}
        gb = files.get(s["file"], 0) / 1e9 if s.get("file") else sum(v for k, v in files.items() if k.endswith(".safetensors")) / 1e9
        out[b] = {"sha": m.get("sha"), "gb": round(gb, 2), "licence": (m.get("cardData") or {}).get("license"),
                  "equal": m.get("sha") == s["revision"] and round(gb, 2) == s["gb"]}
    return out


# --- freezes (items 16, 21) -------------------------------------------------------------------------------------------
def _blob(p: Path) -> str:
    b = p.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def committed(path: Path, keys: tuple = ()) -> bool:
    from retrieve import benchmark
    return benchmark.freeze_committed(path, ROOT, keys=keys)


def item17_text() -> str:
    """Benchmark-10 item 17 text (MILESTONES; Benchmark-10 item 22 rebinds the rule-text sha), from its heading to item 18."""
    t = MILESTONES.read_text("utf-8")
    s = t.index("17. **Gate-2 rule, restated under decision 16**")
    return t[s:t.index("18. **Sealing**", s)]


def bench10_pool_sha256() -> str | None:
    p = _GS.BENCH10_POOL
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def gate2_freeze_content() -> dict:
    import llm1
    fz = json.loads(llm1.FREEZE.read_text("utf-8"))
    st = part_a_sealed()
    return {"stage": "Generation-1 item 16 Gate-2 freeze (Benchmark-8 item 20's consuming-stage freeze for part A)",
            "llm1_freeze": {"part1_commit": fz["part1"]["commit"], "part1_sha256": _sha(fz["part1"]), "part2_sha256": _sha(fz["part2"])},
            "package_py_blob": _blob(ROOT / "package.py"), "package2_py_blob": _blob(ROOT / "package2.py"),
            "lookup": False, "item17_rule_sha256": hashlib.sha256(item17_text().encode()).hexdigest(),
            "V10G_EXPECT": _GS.V10G_EXPECT, "V10F_EXPECT": _GS.V10F_EXPECT, "bench10_pool_sha256": bench10_pool_sha256(),
            "hf8_sha256": _GS.HF8_SHA256, "part_a": "sealed" if st["sealed"] else "not sealed",
            "part_a_note": None if st["sealed"] else (st["why"] + "; Gate-2 scoring is 'not run: part A not sealed' and Gate-2 "
                                                      "stays off (§八 16); a later part A needs a dated amendment (claude_2)")}


def write_gate2_freeze(path: Path = GATE2_FREEZE) -> dict:
    """Item 16: written once, committed by claude_2 before boot 1. Only already-frozen parts; never fabricated."""
    import gpu
    import llm1
    if path.exists():
        raise SystemExit(f"{path.name} exists; it is written once (a later part A needs a dated amendment key)")
    if llm1.freeze_part1_status() != "ok":
        raise SystemExit("LLM1 freeze part 1 is not ok")
    gpu.f2_check_part1()
    miss = [n for n, v in (("V10G_EXPECT", _GS.V10G_EXPECT), ("V10F_EXPECT", _GS.V10F_EXPECT),
                           ("Bench10_pool.json", bench10_pool_sha256())) if v is None]
    if miss:  # Benchmark-10 item 22: the Gate-2 freeze needs V10G_EXPECT, V10F_EXPECT and the N13 pool
        raise SystemExit(f"Gate-2 freeze refused: {', '.join(miss)} not committed (Benchmark-10 item 22)")
    out = gate2_freeze_content()
    path.write_text(json.dumps(out, indent=1, sort_keys=True, ensure_ascii=False) + "\n", "utf-8")
    return out


def gate2_freeze_status(path: Path = GATE2_FREEZE) -> str:
    """'absent', 'uncommitted', 'ok' (committed and still equal to what is in use) or 'stale'."""
    if not path.exists():
        return "absent"
    if not committed(path):
        return "uncommitted"
    cur = json.loads(path.read_text("utf-8"))
    now = gate2_freeze_content()
    keys = ("llm1_freeze", "package_py_blob", "package2_py_blob", "lookup", "item17_rule_sha256", "V10G_EXPECT", "V10F_EXPECT",
            "bench10_pool_sha256", "hf8_sha256")
    return "ok" if all(cur.get(k) == now[k] for k in keys) else "stale"


def guard(store: str, freeze: Path = FREEZE, gate2: Path = GATE2_FREEZE) -> None:
    """Item 21: v7b, v7c and v8 need Gen1 freeze part 2 committed; v7a needs the Gate-2 freeze and part 2."""
    if store not in SEALED:
        raise SystemExit(f"unknown sealed store {store!r}")
    if not committed(freeze, ("part1", "part2")):
        raise SystemExit(f"{store}: refused until Gen1_freeze.json part 2 is committed")
    if store == "v7a":
        if not committed(gate2):
            raise SystemExit("v7a: refused until Gate2_freeze.json is committed")
        if not part_a_sealed()["sealed"]:
            raise SystemExit("v7a: part A not sealed")


def host_meta_missing(meta: dict, builds: list[str]) -> list[str]:
    need = ("repo", "revision", "file_sha256", "runtime", "versions", "settings", "chat_template_sha256")
    return [f"{b}:{k}" for b in builds for k in need if not (meta.get(b) or {}).get(k)]


def _module_facts() -> dict:
    """Prompts, schemas, determinism, template table, generic-term lists and code blobs from MAIN's modules (lazy). A
    module or attribute that is missing is recorded as missing, never guessed."""
    out, miss = {}, []
    for mod in ("generate", "answer_check", "replies", "g1a", "gen1_sealed"):
        try:
            m = importlib.import_module(mod)
            out[f"{mod}_py_blob"] = _blob(Path(m.__file__))
        except Exception:  # noqa: BLE001
            miss.append(mod)
    want = {"generate.REV": ("generate", "REV", False), "generate.prompts_sha256": ("generate", "prompts_sha256", True),
            "generate.schemas_sha256": ("generate", "schemas_sha256", True), "generate.DETERMINISM": ("generate", "DETERMINISM", False),
            "generate.FEW_SHOT": ("generate", "FEW_SHOT", False), "generate.CLAIMS_MAX_TOKENS": ("generate", "CLAIMS_MAX_TOKENS", False),
            "generate.RENDER_MAX_TOKENS": ("generate", "RENDER_MAX_TOKENS", False),
            "replies.templates_sha256": ("replies", "templates_sha256", True),
            "answer_check.GENERIC_ZH": ("answer_check", "GENERIC_ZH", False), "answer_check.GENERIC_EN": ("answer_check", "GENERIC_EN", False),
            "g1a.G1A_SCHEMA_sha256": ("g1a", "G1A_SCHEMA", False)}
    for key, (mod, attr, call) in want.items():
        try:
            v = getattr(importlib.import_module(mod), attr)
            v = v() if call else v
            out[key] = _sha(v) if key.endswith("_sha256") and not isinstance(v, (str, dict)) else v
        except Exception:  # noqa: BLE001
            miss.append(key)
    if isinstance(out.get("answer_check.GENERIC_ZH"), (set, frozenset)):
        out["answer_check.GENERIC_ZH"] = sorted(out["answer_check.GENERIC_ZH"])
    if isinstance(out.get("answer_check.GENERIC_EN"), (set, frozenset)):
        out["answer_check.GENERIC_EN"] = sorted(out["answer_check.GENERIC_EN"])
    import gen1_judge
    out["judge"] = gen1_judge.freeze_facts()
    return out | ({"missing": miss} if miss else {})


def part1_content(host_meta: dict, prices: dict | None) -> dict:
    import llm1
    mem = memory_table()
    mon = config_monthly(prices) if prices else {}
    params = {c: max(MEMORY_SOURCES[b]["params_b"] for b in (v["idans"], v["gen"]) if b) for c, v in CONFIGS.items()}
    return {"host": host_meta, "builds": BUILDS, "configs": CONFIGS, "memory_table": mem, "item14_table": wilson_table(),
            "item15_rule": {"floors": {"negative_probes": 8, "condition_probes": "8 authorised final PASS", "positive_use": "8 with rows, 5 authorised"},
                            "benefit": "net >= 3, 0 incorrect lookup claims, loss not more than 1 net",
                            "order": ["feasibility", "hard violation", "benefit"]},
            "item3_render_rule": "render: template deployed whatever the comparison; render: model report-only (Codex A2 change 2)",
            "item20": {"delta_s1": DELTA_S1, "s1": "paired Newcombe (method 10) one-sided 95 % lower bound, bootstrap 10,000 seed 0 shown",
                       "s2": "erroneous-answer count on the common 469 <= REF's; abstention never an error",
                       "s3": "0 confirmed and 0 disputed customer-visible H1-H3 on dev",
                       "order_basis": "ascending verified 730 h monthly cost, ties fewer total params then GPU",
                       "monthly": mon, "params_b": params, "p95_budget_s": P95_BUDGET_S},
            "latency_ids": llm1.latency_ids(), "price_list_sha256": (prices or {}).get("sha256"),
            "item0": readiness(replay=False)} | _module_facts()


def write_freeze1(host_meta_path: Path, path: Path = FREEZE) -> dict:
    """Item 21 part 1 (before the final dev scoring). Refuses without host facts for every build that produced dev outputs,
    without verified prices, or with uncommitted code; never fabricates host facts."""
    if path.exists():
        raise SystemExit(f"{path.name} exists; part 1 is written once")
    if not host_meta_path.exists():
        raise SystemExit(f"host facts missing: {host_meta_path} (gen1_host.py writes <build>.meta.json per session)")
    meta = json.loads(host_meta_path.read_text("utf-8"))
    miss = host_meta_missing(meta, sorted(meta)) if meta else ["no build"]
    if miss:
        raise SystemExit(f"host facts missing: {miss}")
    if not PRICES.exists():
        raise SystemExit("verified prices missing: python3 gen1.py prices --fetch")
    dirty = subprocess.run(["git", "status", "--porcelain", "gen1.py", "gen1_judge.py", "generate.py", "answer_check.py", "replies.py",
                            "g1a.py", "gen1_prompts", "gen1_judge"], cwd=ROOT, capture_output=True, text=True).stdout
    if dirty.strip():
        raise SystemExit("commit the Generation-1 code, prompts and rubric first")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    out = {"part1": part1_content(meta, json.loads(PRICES.read_text("utf-8"))) | {"commit": head}}
    path.write_text(json.dumps(out, indent=1, sort_keys=True, ensure_ascii=False) + "\n", "utf-8")
    return out


def write_freeze2(dev_result: Path, path: Path = FREEZE) -> dict:
    """Item 21 part 2 (before any read of part A, part B or Benchmark-9 results and any Lookup-1 diagnostics): dev output
    and judge sha256, dev verdicts, parity / agreement, latency files, P-D1, P-all and the substitution order, from the
    dev result made under part 1."""
    if not committed(path, ("part1",)):
        raise SystemExit(f"{path.name}: commit freeze part 1 first")
    fz = json.loads(path.read_text("utf-8"))
    if "part2" in fz:
        raise SystemExit("part 2 is written once")
    res = json.loads(dev_result.read_text("utf-8"))
    need = ("outputs_sha256", "judge_sha256", "verdicts", "parity", "agreement", "latency_sha256", "picks")
    miss = [k for k in need if k not in res]
    if miss or res.get("freeze_part1_sha256") != _sha(fz["part1"]):
        raise SystemExit(f"dev result not made under part 1 or incomplete: {miss}")
    pool = _GS.pool_check()  # Benchmark-10 item 14 (Codex A2 change 2): Bench10_pool.json binds HF8_SHA256 and the hf8 file hashes to it
    fz["part2"] = {k: res[k] for k in need} | {"dev_result_sha256": hashlib.sha256(dev_result.read_bytes()).hexdigest(),
                                               "substitution_order": {k: res["picks"][k]["substitution"] for k in ("P-D1", "P-all")},
                                               "hf8_sha256": pool["hf8_sha256"], "bench10_pool_sha256": bench10_pool_sha256()}
    path.write_text(json.dumps(fz, indent=1, sort_keys=True, ensure_ascii=False) + "\n", "utf-8")
    return fz


def freeze_status(path: Path = FREEZE) -> dict:
    if not path.exists():
        return {"part1": "absent", "part2": "absent"}
    fz = json.loads(path.read_text("utf-8"))
    return {"part1": ("committed" if committed(path, ("part1",)) else "uncommitted") if "part1" in fz else "absent",
            "part2": ("committed" if committed(path, ("part1", "part2")) else "uncommitted") if "part2" in fz else "absent"}


# --- readiness (item 0) -----------------------------------------------------------------------------------------------
def lookup1_status() -> dict:
    import package2
    t = MILESTONES.read_text("utf-8")
    sec = t[t.index("## Lookup-1"):t.index("## Generation-1")]
    rec = "not DEV ACCEPTED" in sec and "9451f74" in sec
    return {"dev_accepted": False if rec else None, "lookup_default": package2.LOOKUP_DEFAULT, "recorded": rec,
            "oa1": OA1_RESULT or "pending (operator spot check, final-acceptance list)"}


def readiness(replay: bool = False) -> dict:
    """Item 0 precondition statuses (met / not met / pending, with reasons). Stat and committed-state checks only."""
    import gpu
    import llm1
    out = {}
    lk = lookup1_status()
    out["0a_lookup1_recorded"] = {"status": "met" if lk["recorded"] and lk["lookup_default"] is False else "not met",
                                  "detail": lk, "consequence": "headline lookup=False; G1a not run until OA-1 (D8) is done"}
    gs = importlib.import_module("gen1_sets")
    b10 = gs.bench10_sealed()  # Benchmark-10 item 22: 0(b) = F, G and I sealed; V10F / V10G / V9_EXPECT and Bench10_pool.json
    out["0b_benchmark10_sealed"] = {"status": "met" if b10["sealed"] else "not met", "why": b10["why"],
                                    "consequence": None if b10["sealed"] else "boot 1 p3 sealed jobs wait (Benchmark-10 item 22)"}
    h = gs.bv10_bound()  # Benchmark-10 item 22: 0(c) bound by the gen10 H1 / H2 hashes instead of GEN9_SHA256
    out["0c_benchmark10_h1_h2_committed"] = {"status": "met" if h["bound"] else "not met", **h,
                                             "why": None if h["bound"] else "gen10.py (H1) and plan.json (H2) hashes and gen1_sets.py must be committed before boot 1 (claude_2)"}
    fz = {"freeze_part1_status": llm1.freeze_part1_status()}
    try:
        gpu.f2_check_part1()
        fz["f2_check_part1"] = "ok"
    except SystemExit as e:
        fz["f2_check_part1"] = str(e)
    if replay:
        import package as P
        fz["package1_replay_byte_identical"] = __import__("retrieve")._text(P.replay_dev(out=None)) == PACKAGE1.read_text("utf-8")
    ok = fz["freeze_part1_status"] == "ok" and fz["f2_check_part1"] == "ok" and fz.get("package1_replay_byte_identical", True)
    out["0d_freezes"] = {"status": "met" if ok else "not met", **fz,
                         **({} if replay else {"package1_replay": "not run here (readiness --replay)"})}
    g2 = gate2_freeze_status()
    out["0e_gate2_freeze_committed"] = {"status": "met" if g2 == "ok" else "not met", "state": g2}
    out["gen1_freeze"] = freeze_status()
    return out


# --- reports (item 29) ------------------------------------------------------------------------------------------------
def report_shell(stage: str, body: dict) -> dict:
    """Every report (item 29) carries NOTES; the item 8 limits text is answer_check.LIMITS when that module provides it."""
    notes = dict(NOTES)
    try:
        notes["item8_limits"] = importlib.import_module("answer_check").LIMITS
    except Exception:  # noqa: BLE001
        pass
    return {"stage": f"Generation-1 {stage}", "notes": notes, **body}


GEN_BACK = Path(__file__).resolve().parent / "gpu_job" / "gen1_out"
DEV_GEN = RESULTS / "Gen1_dev_outputs"  # dev generation outputs only (sealed outputs never land here)


def merge_generation(back: Path = GEN_BACK, out: Path = DEV_GEN) -> dict:
    """Host dev generation outputs (gpu_job/gen1_out/gen1_gen_*/<build>.jsonl) -> Gen1_dev_outputs/<build>/r<rev>.jsonl.
    Every line is re-run locally: the package is rebuilt by the frozen replay (package2, dev ids only) and generate.run is
    replayed from the stored call texts (ReplayCaller verifies every messages_sha256); the replayed result must equal the
    host's byte for byte, else nothing is written. Stored outputs are never overwritten with different content. Counts only."""
    import generate
    import llm1
    import package as P
    import package2 as P2
    sets = llm1.dev_sets()
    qs = {q["id"]: q for xs in sets.values() for q in xs}
    be = P.ReplayBackend(sets)
    res, bad = {}, []
    for f in sorted(back.glob("gen1_gen_*/*.jsonl")) if back.exists() else []:
        rows = [json.loads(x) for x in f.read_text("utf-8").splitlines() if x.strip()]
        keep = {}
        for row in rows:
            if row["qid"] not in qs:
                raise SystemExit(f"{f.name}: a non-dev id in a dev generation file")
            pk = P2.build(qs[row["qid"]]["question"], be, lookup=row["setting"] != "G0")
            again = generate.run(pk, generate.ReplayCaller(row["calls"]), setting=row["setting"], render=row["render"])
            host = {k: v for k, v in row.items() if k not in ("key", "build", "qid", "seconds_total")}
            if json.dumps(again, sort_keys=True, ensure_ascii=False) != json.dumps(host, sort_keys=True, ensure_ascii=False):
                bad.append(row["key"])
                continue
            keep[row["key"]] = row
        b = f.stem
        dst = out / b / f"r{generate.REV}.jsonl"
        have = {json.loads(x)["key"]: json.loads(x) for x in dst.read_text("utf-8").splitlines()} if dst.exists() else {}
        if any(k in have and json.dumps(have[k], sort_keys=True) != json.dumps(v, sort_keys=True) for k, v in keep.items()):
            raise SystemExit(f"{b}: a stored generation output differs from the returned one; outputs are never overwritten")
        new = {**keep, **have}
        res[f"{f.parent.name}/{b}"] = {"returned": len(rows), "replay_identical": len(keep), "stored": len(new)}
        if not bad:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text("".join(json.dumps(new[k], ensure_ascii=False, sort_keys=True) + "\n" for k in sorted(new)), "utf-8")
    if bad:
        raise SystemExit(f"replay differs from the host result for {len(bad)} keys (first ids: {[k.split('|')[1] for k in bad[:5]]}); nothing written")
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("readiness", "ceiling", "wilson-table", "prices", "memory", "gate2-freeze", "freeze1", "freeze2", "status",
                                    "merge-gen"))
    ap.add_argument("--replay", action="store_true")
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--host-meta", type=Path, default=RESULTS / "Gen1_host_meta.json")
    ap.add_argument("--dev-result", type=Path, default=RESULTS / "Gen1_dev.json")
    a = ap.parse_args()
    pr = lambda o: print(json.dumps(o, ensure_ascii=False, indent=1, sort_keys=True))  # noqa: E731
    if a.cmd == "readiness":
        pr(readiness(a.replay))
    elif a.cmd == "merge-gen":
        print(json.dumps(merge_generation(), ensure_ascii=False))
    elif a.cmd == "ceiling":
        pr(upstream_ceiling())
    elif a.cmd == "wilson-table":
        pr(wilson_table())
    elif a.cmd == "prices":
        if a.fetch:
            res = fetch_prices()
            pr({k: res[k] for k in ("source", "fetched", "sha256", "hourly")} | {"rows": len(res["rows"])})
        elif PRICES.exists():
            p = json.loads(PRICES.read_text("utf-8"))
            pr({"source": p["source"], "fetched": p["fetched"], "sha256": p["sha256"], "monthly": config_monthly(p)})
        else:
            print("no Gen1_prices.json: python3 gen1.py prices --fetch")
    elif a.cmd == "memory":
        pr(hf_check() if a.check else memory_table())
    elif a.cmd == "gate2-freeze":
        pr(write_gate2_freeze())
    elif a.cmd == "freeze1":
        write_freeze1(a.host_meta)
        print("freeze part 1 written: commit it before the final dev scoring")
    elif a.cmd == "freeze2":
        write_freeze2(a.dev_result)
        print("freeze part 2 written: commit it before any sealed read")
    elif a.cmd == "status":
        pr({"gen1_freeze": freeze_status(), "gate2_freeze": gate2_freeze_status(), "part_a": part_a_sealed(), "part_b": part_b_sealed()})
    return 0


if __name__ == "__main__":
    sys.modules["gen1"] = sys.modules["__main__"]
    sys.exit(main())
