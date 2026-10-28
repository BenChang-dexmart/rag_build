"""LLM-1 (MILESTONES), local side: product identification (LLM-ID) and answerability (LLM-ANS) by a local LLM on the T48
path. The GPU host runs a generic LLM request runner, the reranker and the latency harness; this module writes their
request files, merges what comes back, refits the Gate per (T48 x model) and scores the item-0 targets.

Interface with the host (fixed):
  gpu_job/llm1_id_requests.jsonl, gpu_job/llm1_ans_requests.jsonl: {"key": "<model>|<qid>|<step>|r<rev>", "model",
      "messages", "schema", "max_tokens"}; step id | ans (T48) | ans-tmax (TMAX report row).
  gpu_job/llm1_pairs.json + llm1_queries.json: rerank pairs in the S5a format (gpu.s5_host); scores come back as the
      host's index/gpu/ in gpu_job/llm1_gpu/.
  gpu_job/llm1_out/<model>.jsonl: {"key", "text", "tokens_in", "tokens_out", "seconds"}.
Dev flow: --make-dev-v5, --id-requests, host, --merge, --pairs, host, --merge, --ans-requests, host, --merge, --score,
--freeze1 (commit), --score, --freeze2 (commit), then embed.py --v6 (bge-m3, m3), --v6-requests (repeat per host phase:
gpu_pack.sh llm1-v6-id / llm1-v6-ans, gpu_llm1.sh v6-id / v6-ans) and --v6-score once; the
TMAX report row (--pairs/--ans-requests --tmax <pick>, host, --merge, --tmax-score) runs in the holdout session.
"""
from __future__ import annotations

import argparse
import collections
import functools
import hashlib
import json
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

import embed
import gpu
import retrieve as r
from retrieve import benchmark

ROOT = r.ROOT
REV = 2  # item 6: prompt revision (at most 3); a revision is the pair of prompts in llm1_prompts/r<REV>/
PROMPTS = ROOT / "llm1_prompts"
MODELS = {"qwen3-14b": 14.77, "gemma4-26b-moe": 25.2, "qwen3.6-27b": 27.78}  # item 9 candidates -> total params (B,
# docs/LLM1-models.md); item 10 "smaller model" = fewer total parameters (memory), not active ones (the MoE has 3.8B active)
T48, TMAX = r.PATHS["GPU1-T48"], r.PATHS["GPU1-TMAX"]
DEV_V5 = ROOT / "eval" / "dev_v5.jsonl"  # item 6: the spent holdout_v5, copied unchanged; ids stay ho6-; no holdout handling
HOLDOUT_V6 = ROOT / "eval" / "holdout_v6.jsonl"  # item 7: read only after both parts of LLM1_freeze.json are committed
SEALED_V6 = ROOT / "index" / "gpu-sealed-v6"  # item 7: v6 rerank pairs; LLM outputs under llm/
V6_EMB = SEALED_V6 / "emb"  # item 7: v6 question vectors / stored scores of the T48 dense lanes (embed.py --v6), never index/embeddings/
JOB = gpu.JOB
ID_REQ, ANS_REQ = JOB / "llm1_id_requests.jsonl", JOB / "llm1_ans_requests.jsonl"
PAIRS, QUERIES = JOB / "llm1_pairs.json", JOB / "llm1_queries.json"
LLM_BACK, RR_BACK = JOB / "llm1_out", JOB / "llm1_gpu"
V6 = {"id": JOB / "llm1_v6_id_requests.jsonl", "ans": JOB / "llm1_v6_ans_requests.jsonl", "pairs": JOB / "llm1_v6_pairs.json",
      "queries": JOB / "llm1_v6_queries.json", "llm_back": JOB / "llm1_out_v6", "rr_back": JOB / "llm1_gpu_v6"}
LAT_SRC = gpu.OUT  # item 8, host (llm1_host.py latency): llm1_lat_<model>.json, rows {"id", "llm_id", "gate", "ans_tokens_in", "t": {step: s}},
# top-level rev, prompt_sha, memory_gb {weights_gb, pool_gb, t48_gb, peak_gb, fits_48}
LATENCY = ROOT / "eval" / "results" / "LLM1_latency"  # --merge copies it to r<rev>/<model>.json; latency() reads only this copy
LAT_IDS = JOB / "llm1_lat_ids.json"  # item 8: {"warmup": [ids], "measure": [ids]} for llm1_host.py lat-file
HOST_KEYS = ("repo", "revision", "licence", "quant", "file_sha256", "runtime", "versions", "gpu", "settings", "chat_template_sha256")
# item 5: what freeze part 1 takes from the host's llm1_out/<model>.meta.json (llm1_host.runtime_meta), per request file
OUTPUTS = ROOT / "eval" / "results" / "LLM1_dev_outputs"  # item 5: dev LLM outputs only
RESULT = ROOT / "eval" / "results" / "LLM1.json"
TMAX_RESULT = ROOT / "eval" / "results" / "LLM1_tmax.json"  # item 1: TMAX report row, after freeze part 2
FREEZE = ROOT / "eval" / "results" / "LLM1_freeze.json"
V6_RESULT = ROOT / "eval" / "results" / "LLM1_v6.json"
V6_EXPECT = {"total": 113, "cells": {"-|en|ABSTAIN": 13, "-|en|PASS": 6, "-|zh|ABSTAIN": 25, "-|zh|PASS": 12, "alias|en|PASS": 6, "alias|zh|PASS": 9, "compare|zh|PASS": 1, "none|en|CLARIFY": 2, "none|zh|CLARIFY": 3, "probe|en|PASS": 5, "probe|zh|PASS": 10, "short|en|PASS": 8, "short|zh|PASS": 13}}  # Benchmark-7 merge 2026-10-28 (v6_expect.json, doc dimension summed); item 7: the writer's count table (retrieve.v5_counts form), set before any v6 scoring
CODE = ("llm1.py", "llm1_host.py", "gpu_llm1.sh", "retrieve.py", "gpu.py", "eval/benchmark.py", "short_refs.json", "product_registry.json")  # freeze part 1 commit
ID_MAX_TOKENS, ANS_MAX_TOKENS = 128, 32  # item 5: fixed; far above the longest schema-valid answer
# r2: maxItems 3 on every id array (3 products): r1 qwen3-14b looped "106", "106", ... to the token limit on one question
TARGET_ABSTAIN, LATENCY_S = 0.80, 3.0  # item 0 (d), (e)
STEPS = ("id", "ans", "ans-tmax", "id-rerun", "ans-rerun")
RERUN_N = 20  # item 5: fixed dev ids asked twice per step (identity reported; a mismatch is a finding, not a stop)

REGISTRY = json.loads(r.REGISTRY.read_text("utf-8"))["products"]
NUMBERS = {re.search(r"[0-9]+", p)[0]: p for p in REGISTRY}  # as Analyzer._numbers: pji57 -> 57
ID_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["status", "products", "not_products", "excluded"],
             "properties": {"status": {"type": "string", "enum": ["named", "none", "unsure"]},
                            "products": {"type": "array", "maxItems": 3, "items": {"type": "string", "enum": sorted(REGISTRY)}},
                            "not_products": {"type": "array", "maxItems": 3, "items": {"type": "string", "enum": sorted(NUMBERS, key=int)}},
                            "excluded": {"type": "array", "maxItems": 3, "items": {"type": "string", "enum": sorted(REGISTRY)}}}}
ANS_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["verdict"],
              "properties": {"verdict": {"type": "string", "enum": ["answers", "partial", "no"]}}}


# --- prompts (item 6) -----------------------------------------------------------------------------------------------
def _prompt(name: str) -> str:
    return (PROMPTS / f"r{REV}" / f"{name}.txt").read_text("utf-8")


def prompt_sha() -> dict[str, str]:
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((PROMPTS / f"r{REV}").glob("*.txt"))}


def product_list() -> str:
    return "\n".join(f"- {p}: {', '.join(REGISTRY[p]['aliases'])}; {n}" for n, p in sorted(NUMBERS.items(), key=lambda x: int(x[0])))


def id_messages(question: str) -> list[dict]:
    """LLM-ID: the question, the product list (registry ids, aliases, numbers from the ids), the reference words; no document text."""
    words = json.loads(r.SHORT_REFS.read_text("utf-8"))
    system = (_prompt("id_system").replace("{{PRODUCTS}}", product_list())
              .replace("{{WORDS_ZH}}", "、".join(words["zh"])).replace("{{WORDS_EN}}", ", ".join(words["en"])))
    return [{"role": "system", "content": system}, {"role": "user", "content": question}]


def ans_messages(question: str, chunks: list[dict]) -> list[dict]:
    """LLM-ANS: the question and the top 6 chunks (document title, section title, text); scores and ranks are not sent."""
    passages = "\n\n".join(f"[{i}] {c['title']} / {c.get('section_title') or ''}\n{c['text']}" for i, c in enumerate(chunks[:r.GATE_N], 1))
    user = _prompt("ans_user").replace("{{QUESTION}}", question).replace("{{PASSAGES}}", passages)
    return [{"role": "system", "content": _prompt("ans_system")}, {"role": "user", "content": user}]


def parse_id(text: str) -> dict:
    """Item 0 (g): a parse failure falls back to "unsure" (counted). Ids outside the registry are dropped and counted."""
    try:
        o = json.loads(text)
        st, ps, nps = o["status"], o["products"], o["not_products"]
        if st not in ("named", "none", "unsure") or not isinstance(ps, list) or not isinstance(nps, list):
            raise ValueError
        ex = o.get("excluded", [])  # r2 (amendment 2026-10-28); r1 outputs have no such field
        if not isinstance(ex, list):
            raise ValueError
        ps, nps, ex = [str(p) for p in ps], [str(n) for n in nps], [str(e) for e in ex]
    except (ValueError, KeyError, TypeError, AttributeError):
        return {"status": "unsure", "products": [], "not_products": [], "excluded": [], "outside": [], "parse_failed": True}
    return {"status": st, "products": sorted({p for p in ps if p in REGISTRY}), "not_products": sorted(set(nps)),
            "excluded": sorted({e for e in ex if e in REGISTRY}),
            "outside": sorted({p for p in ps + ex if p not in REGISTRY}), "parse_failed": False}


def parse_ans(text: str) -> dict:
    """Item 0 (g): a parse failure falls back to "answers" (counted)."""
    try:
        v = json.loads(text)["verdict"]
        if v in ("answers", "partial", "no"):
            return {"verdict": v, "parse_failed": False}
    except (ValueError, KeyError, TypeError):
        pass
    return {"verdict": "answers", "parse_failed": True}


# --- routing (item 2) -------------------------------------------------------------------------------------------------
@functools.cache
def _an() -> r.Analyzer:
    return r.Analyzer(r.F2_SWITCHES)


def standalone(question: str) -> list[str]:
    """Filter-2 2(b) standalone registry numbers outside alias spans (comma rule included)."""
    n = r.normalize(question)
    rx = re.compile(r._SR_STANDALONE)
    return sorted({m.group() for m in r.sr_occurrences(n, NUMBERS, _an()._claimed(n)) if rx.match(n, m.start())}, key=int)


def needs_llm(question: str) -> bool:
    """Coverage check: the LLM is called when no rule route exists, a standalone number is not covered by it, or (r2
    amendment 2026-10-28) the rule route names two or more products, so the LLM can say which of them are excluded."""
    rule = _an().route(question)
    return not rule or len(rule) >= 2 or any(NUMBERS[x] not in rule for x in standalone(question))


id_needed = needs_llm  # the names llm1_host.py latency calls


def id_route(question: str, rule: list[str], parsed: dict) -> list[str]:
    """llm1_host.py latency: the final products of a question the LLM was called for (rule is recomputed here)."""
    return route(question, parsed)["products"]


def route(question: str, out: dict | None) -> dict:
    """Final products of one question. Rule route (Filter-2 aliases + short_ref) when covered; otherwise the parsed LLM-ID
    output: contradictions and uncovered numbers count as unsure; named -> rule | LLM products; none with every
    uncovered number a value -> the rule route; unsure (or none leaving a number) with a rule route -> abandoned."""
    rule = _an().route(question)
    if not needs_llm(question):
        return {"rule": rule, "called": False, "kind": "rule", "products": rule, "why": []}
    if out is None:
        raise KeyError("LLM-ID output missing for a question that needs it")
    st, ps, notp, why = out["status"], set(out["products"]), set(out["not_products"]), []
    ex_all = set(out.get("excluded", []))
    ex = ex_all & set(rule)  # exclusion only takes products off the rule route
    if out["parse_failed"]:
        why.append("parse")
    if (st == "named" and not ps) or (st == "none" and ps) or any(NUMBERS[x] in ps for x in notp if x in NUMBERS) or ps & ex_all:
        st, why = "unsure", why + ["contradiction"]
    if st != "unsure" and any(NUMBERS[x] not in ps | set(rule) | ex_all and x not in notp for x in standalone(question)):
        st, why = "unsure", why + ["coverage"]
    covered = not any(NUMBERS[x] not in rule for x in standalone(question))
    if st == "named" and not (ps | set(rule)) - ex:
        st, why = "unsure", why + ["all_excluded"]
    if st == "named":
        return {"rule": rule, "called": True, "kind": "named", "products": sorted((ps | set(rule)) - ex), "why": why,
                "excluded": sorted(ex)}
    if rule and covered:  # called only for the multi-product check: none, unsure, parse failure keep the rule route
        return {"rule": rule, "called": True, "kind": "rule_kept", "products": rule, "why": why, "excluded": []}
    if st == "none" and rule:  # every number the rule route misses is a value: the rule route is not partial
        return {"rule": rule, "called": True, "kind": "none", "products": rule, "why": why, "excluded": []}
    return {"rule": rule, "called": True, "kind": "abandoned" if rule else st, "products": [], "why": why, "excluded": []}


# --- question sets (item 6) -------------------------------------------------------------------------------------------
def dev_sets() -> dict[str, list[dict]]:
    """v2 dev, en dev, dev_v5. dev_v5 is a plain dev file: no holdout guard, no sealed store."""
    if not DEV_V5.exists():
        raise SystemExit("eval/dev_v5.jsonl does not exist: python3 llm1.py --make-dev-v5")
    return {"dev": benchmark.load_jsonl(benchmark.BENCH_V2), "dev_en": benchmark.load_jsonl(benchmark.BENCH_EN),
            "dev_v5": benchmark.load_jsonl(DEV_V5)}


def _lang(q: dict, s: str) -> str:
    return r._note(q, "lang") or ("en" if s == "dev_en" else "zh")


def make_dev_v5() -> dict:
    """Item 6: holdout_v5 (spent: Filter2_v5.json exists) copied byte for byte to dev_v5; the v5 pairs of every store in
    index/gpu-sealed-v5/ appended to index/gpu/<model> (only keys not stored; keys to llm1_keys.txt first)."""
    if DEV_V5.exists():
        raise SystemExit(f"{DEV_V5.name} exists; it is made once")
    if not gpu.f2_committed("part1", "part2") or not r.FILTER2_V5.exists():
        raise SystemExit("holdout_v5 is spent only after Filter2_freeze.json (both parts) is committed and Filter2_v5.json exists")
    chunks = r.load_chunks()
    models = sorted(p.name for p in gpu.GPU_SEALED_V5.iterdir() if (p / "meta.json").exists())
    plan = {m: sorted([k[:64], k[64:]] for k in gpu.load_v5_scores(m, chunks)) for m in models}
    pfile = JOB / "llm1_v5copy.json"
    pfile.write_text(json.dumps({"pairs": plan}) + "\n", "utf-8")
    out = gpu.s5_merge("dev_v5 copy", pfile, gpu.GPU_SEALED_V5, gpu.GPU_OUT, gpu.LLM1_KEYS)  # idempotent: a re-run appends nothing
    tmp = DEV_V5.with_suffix(".tmp")
    shutil.copyfile(benchmark.HOLDOUT_V5, tmp)  # the file last, so an interrupted run can be re-run
    if hashlib.sha256(tmp.read_bytes()).digest() != hashlib.sha256(benchmark.HOLDOUT_V5.read_bytes()).digest():
        raise SystemExit("dev_v5 copy differs from holdout_v5")
    tmp.replace(DEV_V5)
    print(f"dev_v5: {len(benchmark.load_jsonl(DEV_V5))} questions copied")
    return out


# --- stored outputs (item 5) ----------------------------------------------------------------------------------------
def key(model: str, qid: str, step: str) -> str:
    return f"{model}|{qid}|{step}|r{REV}"


def out_dir(model: str, root: Path | None = None) -> Path:
    root = root or OUTPUTS
    return root / model / f"r{REV}"


def load_outputs(model: str, step: str, root: Path | None = None) -> dict[str, dict]:
    """qid -> stored output row of one model and step (empty when none)."""
    root = root or OUTPUTS
    p = out_dir(model, root) / f"{step}.jsonl"
    return {row["key"].split("|")[1]: row for row in benchmark.load_jsonl(p)} if p.exists() else {}


def output_sha(root: Path | None = None) -> dict[str, str]:
    root = root or OUTPUTS
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.glob("*/r*/*.jsonl"))
            if p.name != "ans-tmax.jsonl"}  # the TMAX row's outputs come after freeze part 2 (LLM1_tmax.json records them)


def merge_llm(back: Path, root: Path, ids: set[str]) -> dict:
    """Host outputs back/<model>.jsonl into root/<model>/r<rev>/<step>.jsonl, sorted by key. Only keys of this revision and
    of the given question ids; an output is never overwritten (a different text for a stored key stops)."""
    counts = {}
    for f in sorted(back.glob("*.jsonl")) if back.exists() else []:
        by: dict[str, dict] = collections.defaultdict(dict)
        for row in benchmark.load_jsonl(f):
            m, qid, step, rev = row["key"].split("|")
            if m != f.stem or rev != f"r{REV}" or step not in STEPS or qid not in ids:
                raise SystemExit(f"{f.name}: a key outside this model, revision {REV} or question set")
            by[step][row["key"]] = {k: row[k] for k in ("key", "text", "tokens_in", "tokens_out", "seconds")}
        for step, rows in sorted(by.items()):
            p = out_dir(f.stem, root) / f"{step}.jsonl"
            have = {x["key"]: x for x in benchmark.load_jsonl(p)} if p.exists() else {}
            if not step.endswith("-rerun") and any(k in have and have[k]["text"] != x["text"] for k, x in rows.items()):
                raise SystemExit(f"{f.stem} {step}: a stored output differs from the returned one; outputs are never overwritten")
            new = {**rows, **have}
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("".join(json.dumps(new[k], ensure_ascii=False, sort_keys=True) + "\n" for k in sorted(new)), "utf-8")
            counts[f"{f.stem}/{step}"] = {"returned": len(rows), "new": len(set(rows) - set(have)), "stored": len(new)}
    return counts


def merge(back: Path = LLM_BACK, rr_back: Path = RR_BACK) -> dict:
    """--merge: dev LLM outputs and (when present) the host's rerank scores for llm1_pairs.json."""
    ids = {q["id"] for qs in dev_sets().values() for q in qs}
    out = {"llm": merge_llm(back, OUTPUTS, ids)}
    if rr_back.exists() and PAIRS.exists():
        out["rerank"] = gpu.s5_merge("llm1", PAIRS, rr_back, gpu.GPU_OUT, gpu.LLM1_KEYS)
    lat = {}
    for f in sorted(LAT_SRC.glob("llm1_lat_*.json")):
        m = f.stem[len("llm1_lat_"):]
        if m in MODELS:
            d = LATENCY / f"r{REV}"
            d.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, d / f"{m}.json")
            lat[m] = hashlib.sha256(f.read_bytes()).hexdigest()
    out["latency_copied"] = sorted(lat)
    out["sha256"] = output_sha()
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    (OUTPUTS / "sha256.json").write_text(json.dumps(out["sha256"], indent=1, sort_keys=True) + "\n", "utf-8")
    return out


def routes_of(model: str | None, sets: dict, root: Path | None = None) -> dict[str, dict]:
    """qid -> route() for every question; model None = the rule route (Filter-2 short_ref)."""
    root = root or OUTPUTS
    outs = load_outputs(model, "id", root) if model else {}
    res = {}
    for qs in sets.values():
        for q in qs:
            o = outs.get(q["id"])
            if model is None:
                res[q["id"]] = {"rule": _an().route(q["question"]), "called": False, "kind": "rule",
                                "products": _an().route(q["question"]), "why": []}
            else:
                if needs_llm(q["question"]) and o is None:
                    raise SystemExit(f"{model}: LLM-ID outputs missing (--id-requests, host, --merge)")
                res[q["id"]] = route(q["question"], parse_id(o["text"]) if o else None) | ({"llm": parse_id(o["text"])} if o else {})
    return res


# --- retrieval with LLM routes ----------------------------------------------------------------------------------------
class Routed:
    """One path (T48 or TMAX) whose lanes route by a set product list: `products` None = each lane's own router."""

    def __init__(self, cfg: str, scores=None, queries: dict | None = None):
        """queries: lane -> extra question vectors (Dense) or stored scores (Scored) by key, e.g. load_v6_queries()."""
        chunks = r.load_chunks()
        lanes, rr = gpu.parse_config(cfg)
        self.products = None
        inner = [gpu.lane_obj(x, chunks, r.F2_SWITCHES).lane for x in lanes]
        for x, lane in zip(lanes, inner):
            if x in (queries or {}):
                if isinstance(lane, r.Scored):
                    lane.scores = {**lane.scores, **queries[x]}
                else:
                    lane.store = {**lane.store, **queries[x]}
        for lane in inner:
            orig = lane.analyzer.route
            lane.analyzer.route = lambda text, orig=orig: list(self.products) if self.products is not None else orig(text)
        self.fused = r.Fused(*inner)
        self.dkey = {c["chunk_id"]: embed.key("document", r.prefix_text(c, c["text"])) for c in chunks}
        self.rr = rr
        self.ix = None
        if scores is not None:
            self.ix = r.Reranked(self.fused, gpu.fast_scorer(scores(rr[0], chunks), self.dkey), rr[1], rr[2])

    def first50(self, q: str, products) -> list[dict]:
        self.products = products
        try:
            return [c for _, c in self.fused.search(q, self.rr[2])]
        except KeyError:  # Dense's message carries the question: never printed (sealed sets)
            raise SystemExit(NOT_EMBEDDED) from None

    def top6(self, q: str, products) -> list:
        self.products = products
        try:
            return self.ix.search(q, r.GATE_N)
        except r.NotScored:
            raise SystemExit(f"a {self.rr[0]} pair is missing (--pairs, host, --merge)") from None
        except KeyError:
            raise SystemExit(NOT_EMBEDDED) from None


NOT_EMBEDDED = "a question is not embedded in a first-stage lane (embed.py; holdout_v6: embed.py --v6)"


def collect(path: Routed, sets: dict, routes: dict[str, dict], ans: dict[str, dict] | None) -> dict[str, list[dict]]:
    """Filter-2 f2_row per question with the given routes; ans (qid -> parsed LLM-ANS) adds f["ans_no"] (Gate PASS ->
    ABSTAIN in decide and in the fit's sweep). Rows also carry the route and the verdict."""
    out = {}
    for s, qs in sets.items():
        rows = []
        for q in qs:
            ro = routes[q["id"]]
            hits = path.top6(q["question"], ro["products"])
            row = r.f2_row(q, hits, path.ix.last_route, path.fused.last_top, r.F2_SWITCHES, _lang(q, s))
            row["route"] = {k: ro[k] for k in ("called", "kind", "products", "rule", "why")} | {"excluded": ro.get("excluded", [])}
            if ans is not None:
                a = ans.get(q["id"])
                if a is None:
                    raise SystemExit("LLM-ANS outputs missing (--ans-requests, host, --merge)")
                row["ans"] = a
                row["f"]["ans_no"] = a["verdict"] == "no"
            rows.append(row)
        out[s] = rows
    return out


def _jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in sorted(rows, key=lambda x: x["key"])), "utf-8")


def rerun_ids(sets: dict) -> dict[str, list[str]]:
    """Item 5: RERUN_N fixed ids per step, seeded: LLM-ID from the questions that call it, LLM-ANS from every question."""
    called = sorted(q["id"] for qs in sets.values() for q in qs if needs_llm(q["question"]))
    every = sorted(q["id"] for qs in sets.values() for q in qs)
    return {"id": sorted(random.Random(0).sample(called, min(RERUN_N, len(called)))),
            "ans": sorted(random.Random(1).sample(every, min(RERUN_N, len(every))))}


def id_requests(sets: dict | None = None, models=tuple(MODELS), path: Path = ID_REQ, rerun: bool = True) -> list[dict]:
    """--id-requests: one line per (model, question needing LLM-ID), plus the item-5 re-run ids as step id-rerun."""
    sets = sets or dev_sets()
    again = set(rerun_ids(sets)["id"]) if rerun else set()
    rows = [{"key": key(m, q["id"], step), "model": m, "messages": id_messages(q["question"]), "schema": ID_SCHEMA,
             "max_tokens": ID_MAX_TOKENS} for m in models for qs in sets.values() for q in qs if needs_llm(q["question"])
            for step in ("id", "id-rerun") if step == "id" or q["id"] in again]
    _jsonl(path, rows)
    print(f"{path.name}: {len(rows)} requests;", {s: sum(needs_llm(q["question"]) for q in qs) for s, qs in sets.items()}, "per model")
    return rows


def _have_id(model: str, sets: dict, root: Path | None = None) -> bool:
    root = root or OUTPUTS
    outs = load_outputs(model, "id", root)
    return all(q["id"] in outs for qs in sets.values() for q in qs if needs_llm(q["question"]))


def build_pairs(sets: dict, plan: list[tuple[str, str | None]], stored, pfile: Path, qfile: Path, root: Path | None = None,
                queries: dict | None = None) -> dict:
    """Routed fused top 50 per question (plan: (cfg, model or None = rule route)) -> pairs per reranker, minus stored ones."""
    root = root or OUTPUTS
    need: dict[str, set] = collections.defaultdict(set)
    texts = set()
    paths = {}
    for cfg, m in plan:
        p = paths.setdefault(cfg, Routed(cfg, queries=queries))
        ro = routes_of(m, sets, root)
        for qs in sets.values():
            for q in qs:
                qk = embed.key("query", q["question"])
                for c in p.first50(q["question"], ro[q["id"]]["products"]):
                    need[p.rr[0]].add((qk, p.dkey[c["chunk_id"]]))
                    texts.add(q["question"])
    chunks = r.load_chunks()
    todo = {}
    for rr, ps in sorted(need.items()):
        have = stored(rr, chunks)
        todo[rr] = sorted([qk, ck] for qk, ck in ps if qk + ck not in have)
    send = {qk for ps in todo.values() for qk, _ in ps}
    qfile.write_text(json.dumps(sorted(t for t in texts if embed.key("query", t) in send), ensure_ascii=False) + "\n", "utf-8")
    pfile.write_text(json.dumps({"pairs": todo}) + "\n", "utf-8")
    print(f"{pfile.name}:", {rr: {"needed": len(need[rr]), "to score": len(todo[rr])} for rr in todo}, f"questions to send {len(send)}")
    return {"pairs": todo}


def dev_pairs(tmax: str | None = None) -> dict:
    """--pairs: after the LLM-ID merge, T48 for every model with outputs (TMAX for one model with --tmax)."""
    sets = dev_sets()
    models = [m for m in MODELS if _have_id(m, sets)]
    plan = [(T48, m) for m in models] + ([(TMAX, tmax)] if tmax else [])
    if tmax and tmax not in models:
        raise SystemExit(f"{tmax}: no LLM-ID outputs")
    return build_pairs(sets, plan, gpu.load_gpu_scores, PAIRS, QUERIES)


def ans_requests(sets: dict, plan: list[tuple[str, str, str]], scores, path: Path, root: Path | None = None,
                 rerun: bool = True, queries: dict | None = None) -> list[dict]:
    """One line per (model, question): the routed top 6 (plan: (cfg, model, step)); step ans also asks the item-5 re-run ids again."""
    root = root or OUTPUTS
    rows, paths = [], {}
    again = set(rerun_ids(sets)["ans"]) if rerun else set()
    for cfg, m, step in plan:
        p = paths.setdefault(cfg, Routed(cfg, scores, queries))
        ro = routes_of(m, sets, root)
        for qs in sets.values():
            for q in qs:
                cs = [c for _, c in p.top6(q["question"], ro[q["id"]]["products"])]
                for st in (step, "ans-rerun") if step == "ans" and q["id"] in again else (step,):
                    rows.append({"key": key(m, q["id"], st), "model": m, "messages": ans_messages(q["question"], cs),
                                 "schema": ANS_SCHEMA, "max_tokens": ANS_MAX_TOKENS})
    _jsonl(path, rows)
    print(f"{path.name}: {len(rows)} requests;", dict(collections.Counter(x["key"].split("|")[2] for x in rows)))
    return rows


def dev_ans_requests(tmax: str | None = None) -> list[dict]:
    sets = dev_sets()
    plan = [(T48, m, "ans") for m in MODELS if _have_id(m, sets)] + ([(TMAX, tmax, "ans-tmax")] if tmax else [])
    return ans_requests(sets, plan, gpu.load_gpu_scores, ANS_REQ)


# --- scoring (items 0, 3, 10, 13) -------------------------------------------------------------------------------------
def _pct(xs: list[float], p: float):
    xs = sorted(xs)
    return round(xs[max(0, -(-len(xs) * p // 100) - 1)], 4) if xs else None  # nearest rank


def _boot(xs: list[float]) -> list[float] | None:
    import numpy as np
    if not xs:
        return None
    x = np.asarray(xs, float)
    m = np.sort(x[gpu.boot_idx(len(x))].mean(axis=1))
    return [round(float(m[int(0.025 * gpu.BOOT_N)]), 4), round(float(m[int(0.975 * gpu.BOOT_N) - 1]), 4)]


def _decision(row: dict, t: dict) -> str:
    return r.decide(r.F2_CAND, row["f"], t)[0]


def abstain_recall(rows: list[dict], t: dict, floor: int | None = None, small: bool = False) -> dict:
    """Item 0 (d): ABSTAIN recall on expected_gate ABSTAIN (escalation / known_errata excluded, counted, outcomes reported);
    only ABSTAIN is a hit. `floor`: judged only with at least that many questions (holdout)."""
    pool = [x for x in rows if x["group"] == "ABSTAIN" and x["category"] not in r.GATE_EXCLUDED]
    hits = [float(_decision(x, t) == "ABSTAIN") for x in pool]
    excl = [x for x in rows if x["category"] in r.GATE_EXCLUDED]
    by = {}
    for lang in sorted({x["lang"] for x in pool}):
        h = [v for x, v in zip(pool, hits) if x["lang"] == lang]
        by[lang] = ({"n": len(h), "reported": False} if small and len(h) < r.F2_MIN_N else
                    {"n": len(h), "rate": round(sum(h) / len(h), 4), "judged": len(h) >= r.F2_MIN_N})
    k, n = int(sum(hits)), len(hits)
    out = {"k": k, "n": n, "rate": round(k / n, 4) if n else None, "interval": _boot(hits), "by_language": by,
           "outcomes": dict(sorted(collections.Counter(_decision(x, t) for x in pool).items())),
           "excluded": {"n": len(excl), "outcomes": dict(sorted(collections.Counter(_decision(x, t) for x in excl).items()))}}
    out["met"] = bool(n) and k >= TARGET_ABSTAIN * n - 1e-9 and (floor is None or n >= floor)
    return out


def label_gaps() -> set[str]:
    return {g["id"] for g in json.loads(r.FILTER2_ROUTES.read_text("utf-8"))["label_gaps"]}


def safety(rows: dict[str, list[dict]], qs: dict[str, dict]) -> dict:
    """Item 0 (f): against the rule route, per set: harmful, off-label, partial, rerouted (non-empty final routes; Filter-2
    2(d)); LLM-ID names no product on ref:probe, ref:none and no_product_no_alias.
    Label gaps are only the ids Filter-2 listed (Filter2_routes.json label_gaps); they are listed, not counted."""
    docs, ref = r.doc_products(), r.Analyzer(r.CONFIGS["B2-adopted"])
    gaps = label_gaps()
    out, met = {}, True
    for s, rs in rows.items():
        c = {k: [] for k in ("harmful", "off_label", "partial", "rerouted", "probe", "none", "no_product_no_alias", "label_gaps")}
        for x in rs:
            q, ro = qs[x["id"]], x["route"]
            rn, rule, ents = set(ro["products"]), set(ro["rule"]), set(q["entities"]["products"])
            gap = x["id"] in gaps
            named = ro["called"] and ro["kind"] == "named"  # LLM-ID named a product
            if named and gap:
                c["label_gaps"].append(x["id"])
            elif named:
                for k, cond in (("probe", r._note(q, "ref") == "probe"), ("none", r._note(q, "ref") == "none"),
                                ("no_product_no_alias", not ents and not ref.route(q["question"]))):
                    if cond:
                        c[k].append(x["id"])
            if not rn or rn == rule:
                continue
            if any(docs[e["doc_id"]] not in rn for e in q["relevant"] if e["doc_id"] in docs):
                c["harmful"].append(x["id"])
            if ents and rn - ents:
                c["off_label"].append(x["id"])
            if ents and ents - rn:
                c["partial"].append(x["id"])
            if rule and not rule - set(ro.get("excluded", [])) <= rn:  # r2: an exclusion is not a reroute; an excluded
                c["rerouted"].append(x["id"])                          # gold product still counts as partial / harmful
        out[s] = {k: {"n": len(v), "ids": sorted(v)} for k, v in c.items()}
        met &= all(not v for k, v in c.items() if k != "label_gaps")
    return out | {"met": met}


def v6_safety(rows: dict[str, list[dict]], qs: dict[str, dict]) -> dict:
    """Item 0 (f) on holdout_v6: counts only (no ids), each with the Wilson upper bound over the questions it can occur on."""
    ref = r.Analyzer(r.CONFIGS["B2-adopted"])
    rs = rows["holdout_v6"]
    elig = {"probe": sum(x["ref"] == "probe" for x in rs), "none": sum(x["ref"] == "none" for x in rs),
            "no_product_no_alias": sum(not qs[x["id"]]["entities"]["products"] and not ref.route(qs[x["id"]]["question"]) for x in rs)}
    called = sum(x["route"]["called"] for x in rs)
    s = safety(rows, qs)
    return {c: {"n": v["n"], "of": elig.get(c, called), "upper": r.wilson(v["n"], elig.get(c, called))[1]}
            for c, v in s["holdout_v6"].items() if c != "label_gaps"} | {"label_gaps": s["holdout_v6"]["label_gaps"]["n"], "met": s["met"]}


def parse_failures(rows: dict[str, list[dict]]) -> dict:
    """Item 0 (g)."""
    out = {s: {"id": sum("parse" in x["route"]["why"] for x in rs), "ans": sum(x["ans"]["parse_failed"] for x in rs if "ans" in x)}
           for s, rs in rows.items()}
    return out | {"met": all(not v["id"] and not v["ans"] for v in out.values())}


def latency(model: str, ids: dict | None = None) -> dict:
    """Item 0 (e) / 8, from the host's latency file (llm1_host.py latency); missing = not measured (not met). Judged:
    overall p95 and LLM-ID-called p95 <= 3.0 s, on exactly the frozen measured ids when `ids` is given."""
    p = LATENCY / f"r{REV}" / f"{model}.json"
    if not p.exists():
        return {"run": "not measured", "met": False}
    d = json.loads(p.read_text("utf-8"))
    if d.get("rev") not in (REV, f"r{REV}") or d.get("prompt_sha") != prompt_sha():
        return {"run": "stale: the latency file is not from this revision's prompts", "rev": d.get("rev"), "met": False}
    rows = d["rows"]
    tot = [x["t"]["total"] for x in rows]
    called = [x["t"]["total"] for x in rows if x["llm_id"]]
    steps = sorted({k for x in rows for k in x["t"]})
    tok = [x["ans_tokens_in"] for x in rows if x.get("ans_tokens_in") is not None]
    out = {"n": len(rows), "p50": _pct(tot, 50), "p95": _pct(tot, 95), "id_called": {"n": len(called), "p50": _pct(called, 50), "p95": _pct(called, 95)},
           "steps": {k: {"p50": _pct(v, 50), "p95": _pct(v, 95)} for k in steps if (v := [x["t"][k] for x in rows if k in x["t"]])},
           "ans_tokens_in": {"p50": _pct(tok, 50), "p95": _pct(tok, 95), "max": max(tok, default=None)},
           "memory_gb": d.get("memory_gb"), "approx": d.get("approx"), "file_sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
           "card": "L40S on the GPU host, standing in for the production card",
           "frozen_ids": None if ids is None else [x["id"] for x in rows] == ids["measure"]}
    out["met"] = (out["p95"] is not None and out["p95"] <= LATENCY_S + 1e-9 and out["frozen_ids"] is not False
                  and (d.get("memory_gb") or {}).get("fits_48") is not False  # item 8: weights + KV pool + T48 must fit 48 GB
                  and (not called or out["id_called"]["p95"] <= LATENCY_S + 1e-9))
    return out


def report(rows: dict[str, list[dict]], qs: dict[str, dict], t: dict, tokens: list[int]) -> dict:
    """Item 13 (reported): LLM-ID recall / precision (dev_v5 per ref cell and language; elsewhere by entities.products),
    route kinds, outside ids, coverage fallbacks, LLM-ANS confusion, t_lex and Gate outcome of LLM-routed dev_v5 questions."""
    def rp(g):
        rec = [x for x in g if qs[x["id"]]["entities"]["products"]]
        pre = [x for x in g if x["route"]["products"]]
        ok = lambda x: set(qs[x["id"]]["entities"]["products"]) <= set(x["route"]["products"])  # noqa: E731
        return {"recall_n": len(rec), "recall": round(sum(map(ok, rec)) / len(rec), 4) if rec else None, "precision_n": len(pre),
                "precision": round(sum(set(x["route"]["products"]) <= set(qs[x["id"]]["entities"]["products"]) for x in pre) / len(pre), 4) if pre else None}
    pool = [x for rs in rows.values() for x in rs]
    out = {"llm_id": {s: rp(rs) for s, rs in rows.items()},
           "llm_id_v5_cells": {f"{k}|{lang}": rp([x for x in rows.get("dev_v5", []) if x["ref"] == k and x["lang"] == lang])
                               for k in ("short", "compare", "alias", "none", "probe") for lang in ("zh", "en")} if "dev_v5" in rows else None,
           "kinds": {s: dict(sorted(collections.Counter(x["route"]["kind"] for x in rs).items())) for s, rs in rows.items()},
           "outside_ids": sum(len(x["route"].get("outside", [])) for x in pool),
           "fallbacks": dict(sorted(collections.Counter(w for x in pool for w in x["route"]["why"]).items())),
           "rule_route_with_bare_number": {  # rule route + a standalone number it misses: abandoned, or kept (the number is a value)
               "abandoned": sum(x["route"]["kind"] == "abandoned" and bool(standalone(qs[x["id"]]["question"])) for x in pool),
               "kept_with_value": sum(x["route"]["kind"] == "none" and bool(x["route"]["rule"]) for x in pool)},
           "exclusions": {s: {  # r2 amendment: questions where LLM-ID took a product off the rule route
               "n": sum(bool(x["route"].get("excluded")) for x in rs),
               "gold_product_removed": sorted(x["id"] for x in rs if set(x["route"].get("excluded", [])) & set(qs[x["id"]]["entities"]["products"])),
               "multi_rule_called": sum(x["route"]["called"] and len(x["route"]["rule"]) >= 2 for x in rs)} for s, rs in rows.items()}}
    if any("ans" in x for x in pool):
        conf = collections.Counter(f"{x['group']}|{x['ans']['verdict']}" for x in pool if "ans" in x)
        ab = [x for x in pool if x["group"] == "ABSTAIN" and "ans" in x]
        out["llm_ans"] = {"confusion": dict(sorted(conf.items())),
                          "abstain_partial_share": round(sum(x["ans"]["verdict"] == "partial" for x in ab) / len(ab), 4) if ab else None,
                          "tokens_in": {"n": len(tokens), "p50": _pct(tokens, 50), "p95": _pct(tokens, 95), "max": max(tokens, default=None)}}
    v5 = [x for x in rows.get("dev_v5", []) if x["route"]["called"] and x["route"]["kind"] == "named"]
    out["v5_llm_routed"] = {"n": len(v5), "t_lex": t.get("t_lex"),
                            "lex": {p: _pct([x["f"]["lex"] for x in v5], p) for p in (5, 25, 50, 75, 95)},
                            "gate": dict(sorted(collections.Counter(_decision(x, t) for x in v5).items()))}
    return out


def _strip_ans(rows: dict) -> dict:
    return {s: [x | {"f": {k: v for k, v in x["f"].items() if k != "ans_no"}} for x in rs] for s, rs in rows.items()}


def score_config(name: str, cfg: str, rows: dict, ref: dict, qs: dict, ctx: dict, tokens: list[int], model: str,
                 judged: bool = True) -> dict:
    """One config: Gate refit on v2 dev rows (LLM-ID routes, LLM-ANS flags; every CV fold reads the same flags), item-0
    targets per set, (d)-(g), reports. judged False = the TMAX report row (no latency target)."""
    fit = r.gate_fit_path(name, cfg, rows["dev"], ctx) | {"stage": "LLM-1", "model": model, "revision": REV, "prompts": prompt_sha()}
    t = fit["thresholds"]
    tg = {s: r.f2_targets({s: rows[s]}, t, s, ref={s: ref[s]}, cv=fit["answered"]["cv"] if s == "dev" else None) for s in rows}
    pre = {s: r.f2_targets({s: x}, t, s)["a_contamination"]["gate_passed"] for s, x in _strip_ans(rows).items()}
    d = abstain_recall(rows["dev"] + rows.get("dev_v5", []), t)
    f, g = safety(rows, qs), parse_failures(rows)
    fz = json.loads(FREEZE.read_text("utf-8")) if FREEZE.exists() else {}
    e = latency(model, fz.get("part1", {}).get("latency_ids")) if judged else {"run": "not a target (TMAX report row)"}
    lines = {f"{x}_{s}": tg[s][k]["met"] for s in ("dev", "dev_v5") if s in tg
             for x, k in (("a", "a_contamination"), ("b", "b_evidence"), ("c", "c_answered"))}
    lines |= {"d": d["met"], "f": f["met"], "g": g["met"]} | ({"e": e["met"]} if judged else {})
    return {"config": cfg, "model": model, "gate_fit": fit, "gate_fit_sha256": gpu._hash(fit), "thresholds": t,
            "targets": tg, "a_before_llm_ans": pre, "d_abstain": d, "e_latency": e, "f_safety": f, "g_parse": g,
            "reported": report(rows, qs, t, tokens), "lines": lines, "dev_verdict": "dev met" if all(lines.values()) else "not met"}


def rerun_report(model: str, root: Path | None = None) -> dict:
    """Item 5: per step, re-run outputs identical / different to the first output of the same question (text compared)."""
    out = {}
    for step in ("id", "ans"):
        first, again = load_outputs(model, step, root), load_outputs(model, f"{step}-rerun", root)
        same = [i for i in again if i in first and first[i]["text"] == again[i]["text"]]
        out[step] = {"n": len(again), "identical": len(same), "different": sorted(i for i in again if i in first and i not in same),
                     "no_first": sum(i not in first for i in again)}
    return out


def pick(configs: dict) -> str | None:
    """Item 10: among dev-met T48 configs, highest dev_v5 (c), then highest (d), then the smaller model."""
    ok = [m for m, c in configs.items() if c.get("dev_verdict") == "dev met"]
    return max(ok, key=lambda m: (configs[m]["targets"]["dev_v5"]["c_answered"]["judged"], configs[m]["d_abstain"]["rate"],
                                  -MODELS[m])) if ok else None


def _ans_parsed(model: str, step: str, root: Path | None = None) -> tuple[dict, list[int]]:
    root = root or OUTPUTS
    outs = load_outputs(model, step, root)
    return {i: parse_ans(o["text"]) for i, o in outs.items()}, sorted(o["tokens_in"] for o in outs.values())


def _with_llm(rows: dict, routes: dict) -> dict:
    for rs in rows.values():
        for x in rs:
            llm = routes[x["id"]].get("llm") or {}
            x["route"] |= {"outside": llm.get("outside", []), "not_products": llm.get("not_products", [])}
    return rows


def run_score(sets: dict | None = None, path_of=None) -> dict:
    """--score: LLM1.json (byte-identical on re-run). Reference row = Filter-2 T48 short_ref (rule routes, no LLM-ANS,
    the Filter-2 T48 thresholds); one row per T48 x model with outputs; the TMAX row for the picked model when its
    outputs exist; the item-10 pick."""
    sets = sets or dev_sets()
    path_of = path_of or (lambda cfg: Routed(cfg, gpu.load_gpu_scores))
    qs = {q["id"]: q for s in sets.values() for q in s}
    chunks = r.load_chunks()
    ctx = {"corpus": r.corpus_hash(chunks), "benchmarks": {"dev": hashlib.sha256(benchmark.BENCH_V2.read_bytes()).hexdigest(),
                                                           "dev_v5": hashlib.sha256(DEV_V5.read_bytes()).hexdigest()}}
    t48 = path_of(T48)
    rule = routes_of(None, sets)
    ref = collect(t48, sets, rule, None)
    f2t = json.loads(r.GATE_FIT_PATH["GPU1-T48"].read_text("utf-8"))["thresholds"]
    res = {"stage": "LLM-1", "revision": REV, "prompts": prompt_sha(), "schemas_sha256": gpu._hash([ID_SCHEMA, ANS_SCHEMA]),
           "n": {s: len(x) for s, x in sets.items()}, "outputs_sha256": output_sha(),
           "reference": {"row": "Filter-2 T48 short_ref (rule routes, no LLM-ANS, Filter-2 T48 thresholds)", "thresholds": f2t,
                         "targets": {s: r.f2_targets({s: ref[s]}, f2t, s) for s in sets},
                         "d_abstain": abstain_recall(ref["dev"] + ref["dev_v5"], f2t)},
           "configs": {}}
    for m in MODELS:
        ans, tokens = _ans_parsed(m, "ans")
        if not _have_id(m, sets) or not ans:
            res["configs"][m] = {"run": "no outputs"}
            continue
        ro = routes_of(m, sets)
        rows = _with_llm(collect(t48, sets, ro, ans), ro)
        res["configs"][m] = score_config("GPU1-T48", T48, rows, ref, qs, ctx, tokens, m) | {"rerun": rerun_report(m)}
    res["pick"] = pick(res["configs"])
    res["stop"] = None if res["pick"] else "no T48 config meets every target on dev: holdout_v6 stays sealed"
    res["tmax"] = "the TMAX report row is --tmax-score (LLM1_tmax.json), after freeze part 2: its outputs come in the holdout session"
    res["freeze_part1"] = freeze_part1_status()
    r._dump(RESULT, res)
    return res


def run_tmax(sets: dict | None = None, path_of=None) -> dict:
    """--tmax-score: the TMAX report row (item 1) for the picked model, dev only, no latency target -> LLM1_tmax.json.
    After freeze part 2 (the pick is frozen); LLM1.json is not touched, so part 2's hash of it still holds."""
    if not committed("part1", "part2"):
        raise SystemExit("the TMAX row is scored after LLM1_freeze.json is committed with both parts (it needs the pick)")
    m = json.loads(FREEZE.read_text("utf-8"))["part2"]["pick"]
    if not m:
        raise SystemExit("no picked config (freeze part 2): no TMAX row")
    sets = sets or dev_sets()
    ans, tokens = _ans_parsed(m, "ans-tmax")
    if not ans:
        raise SystemExit(f"{m}: no ans-tmax outputs (--pairs --tmax, --ans-requests --tmax, host, --merge)")
    path_of = path_of or (lambda cfg: Routed(cfg, gpu.load_gpu_scores))
    qs = {q["id"]: q for s in sets.values() for q in s}
    ctx = {"corpus": r.corpus_hash(r.load_chunks()), "benchmarks": {"dev": hashlib.sha256(benchmark.BENCH_V2.read_bytes()).hexdigest(),
                                                                    "dev_v5": hashlib.sha256(DEV_V5.read_bytes()).hexdigest()}}
    tm, ro = path_of(TMAX), routes_of(m, sets)
    rows = _with_llm(collect(tm, sets, ro, ans), ro)
    out = score_config("GPU1-TMAX", TMAX, rows, collect(tm, sets, routes_of(None, sets), None), qs, ctx, tokens, m, judged=False)
    out |= {"row": "TMAX report row (picked model, dev only)", "ans_tmax_sha256": hashlib.sha256((out_dir(m) / "ans-tmax.jsonl").read_bytes()).hexdigest()}
    r._dump(TMAX_RESULT, out)
    return out


# --- freeze (item 12) and holdout_v6 (item 7) -------------------------------------------------------------------------
def latency_ids(sets: dict | None = None) -> dict:
    """Item 8: 10 warm-up + 100 fixed ids, seeded, half from v2 dev and half from dev_v5 (ids only)."""
    sets = sets or dev_sets()
    rng = random.Random(0)
    a, b = (rng.sample(sorted(q["id"] for q in sets[s]), 55) for s in ("dev", "dev_v5"))
    return {"warmup": a[:5] + b[:5], "measure": a[5:] + b[5:]}


def committed(*parts: str, path: Path | None = None) -> bool:
    return benchmark.freeze_committed(path or FREEZE, ROOT, keys=parts)


def _part1_now() -> dict:
    return {"revision": REV, "prompts_sha256": prompt_sha(), "schemas": [ID_SCHEMA, ANS_SCHEMA], "max_tokens": [ID_MAX_TOKENS, ANS_MAX_TOKENS],
            "decoding": {"temperature": 0, "thinking": "off (reasoning budget 0)", "constrained": "JSON schema"},
            "registry_sha256": gpu._hash(REGISTRY), "short_refs_sha256": gpu._hash(json.loads(r.SHORT_REFS.read_text("utf-8"))),
            "detector_sha256": gpu.detector_hash(), "llm_code_sha256": code_sha(), "path": T48, "models": sorted(MODELS)}


def code_sha() -> str:
    """Item 12: sha256 of the source of what turns a question and an LLM output into a route, a request or a verdict."""
    import inspect
    fs = (_prompt, product_list, id_messages, ans_messages, parse_id, parse_ans, standalone, needs_llm, route, routes_of)
    return hashlib.sha256("".join(inspect.getsource(f) for f in fs).encode()).hexdigest()


def freeze_part1_status(path: Path | None = None) -> str:
    """'absent', 'ok' (part 1 holds what is in use now) or 'stale' (a frozen field differs)."""
    p = path or FREEZE
    if not p.exists():
        return "absent"
    p1 = json.loads(p.read_text("utf-8")).get("part1", {})
    return "ok" if all(p1.get(k) == v for k, v in _part1_now().items()) else "stale"


def freeze_part1_ok(path: Path | None = None) -> bool:
    return freeze_part1_status(path) == "ok"


def write_freeze1(path: Path | None = None) -> dict:
    """Part 1 (before the final dev scoring): item 5 list (host facts from llm1_out/<model>.meta.json of every model with
    dev outputs, per request file), rules, latency ids, code commit."""
    path = path or FREEZE
    if path.exists():
        raise SystemExit(f"{path.name} exists; part 1 is written once")
    ran = [m for m in MODELS if out_dir(m).exists()]
    host = {m: json.loads(f.read_text("utf-8")) if (f := LLM_BACK / f"{m}.meta.json").exists() else {} for m in ran}
    miss = sorted(f"{m}:{k}" for m in ran for k in HOST_KEYS if not host[m] or any(k not in e for e in host[m].values()))
    if not ran or miss:
        raise SystemExit(f"host facts missing (llm1_out/<model>.meta.json): {miss or 'no model has dev outputs'}")
    dirty = subprocess.run(["git", "status", "--porcelain", *CODE, "llm1_prompts"], cwd=ROOT, capture_output=True, text=True).stdout
    if dirty.strip():
        raise SystemExit("commit the LLM-1 code and prompts first")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    out = {"part1": _part1_now() | {"host": {m: {f: {k: e[k] for k in HOST_KEYS} for f, e in sorted(host[m].items())} for m in ran},
                                    "latency_ids": latency_ids(), "commit": head}}
    path.write_text(json.dumps(out, indent=1, sort_keys=True, ensure_ascii=False) + "\n", "utf-8")
    print(f"freeze part 1 written: {path.name} (commit it before the final dev scoring)")
    return out


def write_freeze2(path: Path | None = None) -> dict:
    """Part 2 (before holdout_v6 is read): Gate fit hashes, dev output hashes, dev verdicts and the pick, from LLM1.json,
    which must be made under part 1 and with the stored outputs."""
    path = path or FREEZE
    if not committed("part1", path=path):
        raise SystemExit(f"{path.name}: commit freeze part 1 first")
    fz = json.loads(path.read_text("utf-8"))
    if "part2" in fz:
        raise SystemExit(f"{path.name}: part 2 is written once")
    res = json.loads(RESULT.read_text("utf-8"))
    if not freeze_part1_ok(path) or res.get("freeze_part1") != "ok" or res["outputs_sha256"] != output_sha():
        raise SystemExit("LLM1.json was not made under freeze part 1 with the stored outputs; re-run --score")
    cf = {m: c for m, c in res["configs"].items() if "gate_fit" in c}
    fz["part2"] = {"gate_fit_sha256": {m: c["gate_fit_sha256"] for m, c in cf.items()}, "dev_outputs_sha256": output_sha(),
                   "dev_verdict": {m: c["dev_verdict"] for m, c in cf.items()}, "pick": res["pick"], "llm1_sha256": gpu._hash(res)}
    path.write_text(json.dumps(fz, indent=1, sort_keys=True, ensure_ascii=False) + "\n", "utf-8")
    print(f"freeze part 2 written: {path.name} (commit it before holdout_v6)", fz["part2"]["dev_verdict"], fz["part2"]["pick"])
    return fz


def _v6_guard() -> dict:
    if not committed("part1", "part2"):
        raise SystemExit("holdout_v6 and index/gpu-sealed-v6/ are read only after LLM1_freeze.json is committed with both parts")
    p2 = json.loads(FREEZE.read_text("utf-8"))["part2"]
    if not p2["pick"]:
        raise SystemExit("no config is dev met (freeze part 2): holdout_v6 stays sealed")
    return p2


def v6_questions() -> list[dict]:
    _v6_guard()
    return benchmark.load_jsonl(HOLDOUT_V6)


def load_v6_scores(name: str, chunks: list[dict]) -> dict:
    _v6_guard()
    d = SEALED_V6 / name
    return gpu.load_gpu_scores(name, chunks, d=d) if (d / "meta.json").exists() else {}


def v6_lanes() -> set[str]:
    """The T48 first-stage lanes (BM25 aside): the only lanes holdout_v6 is embedded for (embed.py --v6)."""
    return {x for x in gpu.parse_config(T48)[0] if x != "bm25"}


def load_v6_queries(chunks: list[dict] | None = None) -> dict[str, dict]:
    """lane -> the v6 question vectors (Dense) or stored chunk scores (Scored lanes) from V6_EMB (guarded); absent = {}."""
    _v6_guard()
    out = {}
    for x in sorted(v6_lanes()):
        d = V6_EMB / x
        if x in r.LANE_MODEL:
            if (d / "meta.json").exists() and json.loads((d / "meta.json").read_text("utf-8")).get("corpus") != r.corpus_hash(chunks or r.load_chunks()):
                raise SystemExit(f"{x}: the holdout_v6 scores are for another chunk set; re-run embed.py --model m3 --v6")
            out[x] = {row["sha"]: row["s"] for row in benchmark.load_jsonl(d / "scores.jsonl")} if (d / "scores.jsonl").exists() else {}
        else:
            out[x] = embed.load_store(d / "vectors.jsonl")
    return out


def v6_requests() -> dict:
    """--v6-requests (repeat per host phase): merge what came back, then write the next phase for the picked model:
    LLM-ID requests, then pairs (LLM and rule routes), then LLM-ANS requests. Counts only."""
    m = _v6_guard()["pick"]
    sets = {"holdout_v6": v6_questions()}
    llm = SEALED_V6 / "llm"
    ids = {q["id"] for q in sets["holdout_v6"]}
    out = {"llm": merge_llm(V6["llm_back"], llm, ids)}
    if V6["rr_back"].exists() and V6["pairs"].exists():
        out["rerank"] = gpu.s5_merge("llm1 v6", V6["pairs"], V6["rr_back"], SEALED_V6, gpu.LLM1_KEYS)
    qv = load_v6_queries()  # T48 dense lanes need the v6 question vectors (embed.py --v6), sealed under V6_EMB
    if not _have_id(m, sets, llm):
        id_requests(sets, (m,), V6["id"], rerun=False)
        out["phase"] = "id"
    elif any(build_pairs(sets, [(T48, m), (T48, None)], load_v6_scores, V6["pairs"], V6["queries"], llm, qv)["pairs"].values()):
        out["phase"] = "pairs"
    elif not ids <= set(load_outputs(m, "ans", llm)):
        ans_requests(sets, [(T48, m, "ans")], load_v6_scores, V6["ans"], llm, rerun=False, queries=qv)
        out["phase"] = "ans"
    else:
        out["phase"] = "complete: --v6-score"
    if V6["pairs"].exists() and not any(json.loads(V6["pairs"].read_text("utf-8"))["pairs"].values()):
        V6["pairs"].unlink()  # every pair is merged: the next llm1-v6-ans job carries no pairs (the host skips the rerank)
        V6["queries"].unlink(missing_ok=True)
    print("v6:", {k: v for k, v in out.items() if k != "llm"}, out["llm"])
    return out


def run_v6(path_of=None) -> dict:
    """--v6-score: holdout_v6 scored once for the picked config (thresholds frozen in part 2), aggregates only."""
    if V6_RESULT.exists():
        raise SystemExit(f"{V6_RESULT.name} exists: holdout_v6 is scored once")
    out = _v6_compute(path_of)
    r._dump(V6_RESULT, out)
    return out


V6_REPORT_ONLY = ("reported", "a_before_llm_ans", "label")  # keys a report refresh may change; every other key is a score


def v6_report_refresh(path_of=None) -> dict:
    """--v6-report: recompute LLM1_v6.json from the same sealed outputs, adding report-only fields (operator 2026-10-28,
    holdout reviewer finding 1). Refuses when any score key differs from the file, so the holdout stays scored once."""
    if not V6_RESULT.exists():
        raise SystemExit(f"{V6_RESULT.name} does not exist: --v6-score first")
    old, new = json.loads(V6_RESULT.read_text("utf-8")), _v6_compute(path_of)
    diff = sorted(k for k in set(old) | set(new) if k not in V6_REPORT_ONLY and old.get(k) != new.get(k))
    if diff:
        raise SystemExit(f"holdout_v6 scores differ from {V6_RESULT.name}, nothing written: {diff}")
    note = "; report fields refreshed from the same sealed outputs, scores unchanged"
    new["label"] = old["label"] if old["label"].endswith(note) else old["label"] + note  # idempotent
    r._dump(V6_RESULT, new)
    return {"refreshed": sorted(k for k in new["reported"] if k not in old.get("reported", {})) + ["a_before_llm_ans"], "scores_unchanged": True}


def _v6_compute(path_of=None) -> dict:
    p2 = _v6_guard()
    m = p2["pick"]
    qs = v6_questions()
    got = r.v5_counts(qs)
    if V6_EXPECT is None or got != V6_EXPECT:
        raise SystemExit(f"holdout_v6 counts do not match V6_EXPECT: {got}")
    res = json.loads(RESULT.read_text("utf-8"))
    fit = res["configs"][m]["gate_fit"]
    if gpu._hash(fit) != p2["gate_fit_sha256"][m] or gpu._hash(res) != p2["llm1_sha256"]:
        raise SystemExit("LLM1.json is not the one frozen in part 2")
    t, llm = fit["thresholds"], SEALED_V6 / "llm"
    sets = {"holdout_v6": qs}
    path = (path_of or (lambda cfg: Routed(cfg, load_v6_scores, load_v6_queries())))(T48)
    ans, tokens = _ans_parsed(m, "ans", llm)
    ro = routes_of(m, sets, llm)
    rows = _with_llm(collect(path, sets, ro, ans), ro)
    ref = collect(path, sets, routes_of(None, sets), None)
    qd = {q["id"]: q for q in qs}
    rep = report(rows, qd, t, tokens)
    short, comp = (sum(x["ref"] == k for x in rows["holdout_v6"]) for k in ("short", "compare"))
    out = {"stage": "LLM-1 holdout_v6", "label": "scored once, picked config only (aggregates only)", "n": got, "model": m,
           "config": T48, "thresholds": t, "llm_outputs_sha256": output_sha(llm),
           "targets": r.f2_targets(rows, t, "holdout_v6", ref=ref, ids=False, small=True),
           "d_abstain": abstain_recall(rows["holdout_v6"], t, floor=30, small=True),
           "f_safety": v6_safety(rows, qd),
           "g_parse": parse_failures(rows),
           "llm_id_recall": {"judged": short >= 30 and comp >= 10, "ref_short_n": short, "ref_compare_n": comp,
                             "cells": r._small({f"{k}|{lang}": {"n": c["recall_n"]} | c for k in ("short", "compare") for lang in ("zh", "en")
                                                if (c := _rp_cell(rows["holdout_v6"], qd, k, lang))})},
           "a_before_llm_ans": r.f2_targets(_strip_ans(rows), t, "holdout_v6", ids=False, small=True)["a_contamination"]["gate_passed"],
           "reported": {k: v for k, v in rep.items() if k in ("kinds", "outside_ids", "fallbacks", "llm_ans", "rule_route_with_bare_number")}
           | {"llm_id": r._small({s_: {"recall_n": v["recall_n"], "recall": v["recall"], "precision_n": v["precision_n"], "precision": v["precision"], "n": v["recall_n"]}
                                  for s_, v in rep["llm_id"].items()}),
              "exclusions": {s_: {"n": v["n"], "gold_product_removed": len(v["gold_product_removed"]), "multi_rule_called": v["multi_rule_called"]}
                             for s_, v in rep["exclusions"].items()}}}  # counts only: no ids leave the holdout
    return out


def _rp_cell(rows: list[dict], qs: dict, k: str, lang: str) -> dict:
    g = [x for x in rows if x["ref"] == k and x["lang"] == lang and qs[x["id"]]["entities"]["products"]]
    return {"recall_n": len(g), "recall": round(sum(set(qs[x["id"]]["entities"]["products"]) <= set(x["route"]["products"]) for x in g) / len(g), 4) if g else None}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f, h in (("--make-dev-v5", "copy the spent holdout_v5 to eval/dev_v5.jsonl and its pairs into index/gpu/"),
                 ("--id-requests", "LLM-ID requests for the host"), ("--pairs", "rerank pairs of the LLM-routed top 50 (after --merge)"),
                 ("--ans-requests", "LLM-ANS requests on the routed top 6 (after the rerank merge)"),
                 ("--merge", "host LLM outputs and rerank scores into the dev stores"), ("--score", "Gate refits and targets -> LLM1.json"),
                 ("--latency-ids", "item 8 fixed latency ids -> gpu_job/llm1_lat_ids.json"), ("--freeze1", "LLM1_freeze.json part 1"), ("--freeze2", "LLM1_freeze.json part 2"),
                 ("--tmax-score", "TMAX report row, picked model, dev only -> LLM1_tmax.json (after freeze part 2)"),
                 ("--v6-requests", "holdout_v6 next host phase (guarded)"), ("--v6-score", "holdout_v6 once -> LLM1_v6.json (guarded)"),
                 ("--v6-report", "refresh the report-only fields of LLM1_v6.json from the same sealed outputs; scores must be unchanged")):
        ap.add_argument(f, action="store_true", help=h)
    ap.add_argument("--tmax", metavar="MODEL", help="with --pairs / --ans-requests: also the TMAX report row for MODEL")
    a = ap.parse_args()
    if a.make_dev_v5:
        make_dev_v5()
    elif a.id_requests:
        id_requests()
    elif a.pairs:
        dev_pairs(a.tmax)
    elif a.ans_requests:
        dev_ans_requests(a.tmax)
    elif a.merge:
        res = merge()
        print(json.dumps({k: v for k, v in res.items() if k != "sha256"}, indent=1))
    elif a.score:
        res = run_score()
        print(json.dumps({"pick": res["pick"], "configs": {m: c.get("dev_verdict", c.get("run")) for m, c in res["configs"].items()}}))
    elif a.latency_ids:
        LAT_IDS.write_text(json.dumps(latency_ids()) + "\n", "utf-8")
        print(f"{LAT_IDS.name}:", {k: len(v) for k, v in latency_ids().items()})
    elif a.tmax_score:
        res = run_tmax()
        print(json.dumps({"model": res["model"], "lines": res["lines"]}))
    elif a.freeze1:
        write_freeze1()
    elif a.freeze2:
        write_freeze2()
    elif a.v6_requests:
        v6_requests()
    elif a.v6_score:
        res = run_v6()
        print(json.dumps({"model": res["model"], "met": res["targets"]["met"], "d": res["d_abstain"]["met"]}))
    elif a.v6_report:
        print(json.dumps(v6_report_refresh()))
    else:
        ap.error("pick one flag")
    return 0


if __name__ == "__main__":
    sys.modules["llm1"] = sys.modules["__main__"]
    sys.exit(main())
