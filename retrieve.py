#!/usr/bin/env python3
"""BM25 retriever with ablation switches (MILESTONES B0, B1). Pure stdlib, deterministic.

Indexes chunk `text` from index/chunks.jsonl with the frozen R1 tokenizer.
B0 = plain BM25, the baseline every later stage is measured against.
B1 switches add concept tokens to the search representation only (source text
and R1 tokens are never changed):
  aliases      product aliases from product_registry.json  -> "#product:<id>"
  terms        equivalent-term groups from terminology.json -> "#term:<group>"
  doc_product  each chunk of a document with a product_id gets "#product:<id>" once

  python3 retrieve.py --bench     # write eval/results/B0.json and eval/results/B1.json
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "eval"))
import benchmark  # noqa: E402
from tokenizer import normalize, tokenize  # noqa: E402

K1, B = 1.2, 0.75  # Lucene defaults; fixed, not tuned on the benchmark (operator 2026-10-20)
TOP_K = max(benchmark.KS)
RESULTS = ROOT / "eval" / "results" / "B0.json"
RESULTS_B1 = ROOT / "eval" / "results" / "B1.json"
HOLDOUT = ROOT / "eval" / "holdout_b1.jsonl"
REGISTRY = ROOT / "product_registry.json"
TERMS = ROOT / "terminology.json"
MANIFEST = ROOT / "corpus.json"
SWITCHES = ("aliases", "terms", "doc_product")
DEFAULT = ("aliases", "doc_product")  # kept after the B1 ablation (operator 2026-10-20); terms off
CONFIGS = {"B0": (), "B1-aliases": ("aliases",), "B1-terms": ("terms",), "B1-doc_product": ("doc_product",),
           "B1-aliases+doc_product": ("aliases", "doc_product"), "B1": SWITCHES,  # doc_product alone adds no query token
           "S4-B0+path": ("path",), "S4-adopted+path": ("aliases", "doc_product", "path")}  # S4.2 ablation


def _phrase(p: str) -> str:
    """Regex for one listed phrase; ASCII edges must sit on a token boundary."""
    p = normalize(p)
    rx = re.escape(p)
    if p[0].isascii() and p[0].isalnum():
        rx = r"(?<![0-9a-z])" + rx
    if p[-1].isascii() and p[-1].isalnum():
        rx += r"(?![0-9a-z])"
    return rx


def load_concepts(switches=SWITCHES) -> list[tuple[str, re.Pattern]]:
    """(concept token, pattern) per product / term group; rejects a phrase listed twice."""
    groups = []
    if "aliases" in switches:
        groups += [(f"#product:{k}", v["aliases"]) for k, v in json.loads(REGISTRY.read_text("utf-8"))["products"].items()]
    if "terms" in switches:
        groups += [(f"#term:{k}", v["terms"]) for k, v in json.loads(TERMS.read_text("utf-8"))["groups"].items()]
    seen: dict[str, str] = {}
    out = []
    for tok, phrases in groups:
        for p in phrases:
            n = normalize(p)
            if n in seen:
                raise ValueError(f"phrase {p!r} listed in {seen[n]} and {tok}")
            seen[n] = tok
        alts = sorted({_phrase(p) for p in phrases}, key=lambda r: (-len(r), r))  # longest first
        out.append((tok, re.compile("|".join(alts))))
    return out


def doc_products() -> dict[str, str]:
    """doc_id -> product_id for current revisions; product_id must exist in the registry."""
    products = json.loads(REGISTRY.read_text("utf-8"))["products"]
    out = {}
    for e in json.loads(MANIFEST.read_text("utf-8"))["documents"]:
        if e.get("is_current") and e.get("enabled", True) and "product_id" in e:
            if e["product_id"] not in products:
                raise ValueError(f"{e['doc_id']}: unknown product_id {e['product_id']!r}")
            out[e["doc_id"]] = e["product_id"]
    return out


class Analyzer:
    """R1 tokens plus the concept tokens of the enabled B1 switches."""

    def __init__(self, switches=()):
        self.concepts = load_concepts(switches) if {"aliases", "terms"} & set(switches) else []
        self.products = doc_products() if "doc_product" in switches else {}
        self.path = "path" in switches  # S4.2: section_path titles added to the search text, never to evidence

    def query(self, text: str) -> list[str]:
        toks = tokenize(text)
        if self.concepts:
            n = normalize(text)
            for tok, rx in self.concepts:
                toks += [tok] * len(rx.findall(n))
        return toks

    def chunk(self, c: dict) -> list[str]:
        toks = self.query(c["text"] + ("\n" + "\n".join(c.get("section_path") or []) if self.path else ""))
        if c.get("doc_id") in self.products:
            toks.append(f"#product:{self.products[c['doc_id']]}")
        return toks


class BM25:
    def __init__(self, chunks: list[dict], k1: float = K1, b: float = B, analyzer: Analyzer | None = None):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.analyzer = analyzer or Analyzer()
        self.tf = [collections.Counter(self.analyzer.chunk(c)) for c in chunks]
        self.len = [sum(t.values()) for t in self.tf]
        self.avgdl = sum(self.len) / len(self.len)
        df = collections.Counter(t for tf in self.tf for t in tf)
        n = len(chunks)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}  # never negative

    def score(self, i: int, terms: list[str]) -> float:
        tf, norm = self.tf[i], self.k1 * (1 - self.b + self.b * self.len[i] / self.avgdl)
        return sum(self.idf[t] * tf[t] * (self.k1 + 1) / (tf[t] + norm) for t in terms if t in tf)

    def search(self, query: str, k: int = TOP_K) -> list[tuple[float, dict]]:
        terms = self.analyzer.query(query)  # repeated query terms count once per occurrence, as in classic BM25
        scored = [(s, c) for i, c in enumerate(self.chunks) if (s := self.score(i, terms)) > 0]
        scored.sort(key=lambda sc: (-sc[0], sc[1]["chunk_id"]))  # ties by chunk_id: deterministic
        return scored[:k]


def run_benchmark() -> dict:
    index = BM25(benchmark.load_jsonl(benchmark.CHUNKS))
    res = benchmark.run(index.search)
    res["config"] = {"stage": "B0", "k1": K1, "b": B, "top_k": TOP_K, "field": "text",
                     "n_chunks": len(index.chunks), "avgdl": round(index.avgdl, 4)}
    return res


def _dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1) + "\n", encoding="utf-8", newline="\n")


SUMMARY = ("Hit@1", "Hit@3", "Hit@6", "MRR", "CorrectProduct@1", "Contamination@6",
           "EvidenceHit@1", "EvidenceHit@3", "EvidenceHit@6", "EvidenceMRR", "ReturnedChars@6")


def run_ablation() -> dict:
    """Every config on BV0 and the held-out set; per-question rank changes vs B0."""
    chunks = benchmark.load_jsonl(benchmark.CHUNKS)
    sets = {"bv0": benchmark.load_jsonl(benchmark.BENCH)}
    if HOLDOUT.exists():
        sets["holdout"] = benchmark.load_jsonl(HOLDOUT)
    out = {"configs": {}, "ablation": {}, "ablation_by_category": {}, "changes_vs_B0": {}, "inputs": {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()[:16] for p in (REGISTRY, TERMS, MANIFEST)}}
    for name, sw in CONFIGS.items():
        ix = BM25(chunks, analyzer=Analyzer(sw))
        out["configs"][name] = {"switches": list(sw), **{s: benchmark.run(ix.search, qs) for s, qs in sets.items()}}
    for s in sets:
        out["ablation"][s] = {n: {k: r[s]["overall"].get(k) for k in SUMMARY} for n, r in out["configs"].items()}
        cats = sorted(out["configs"]["B0"][s]["by_category"])
        out["ablation_by_category"][s] = {c: {n: {k: r[s]["by_category"][c].get(k) for k in SUMMARY}
                                              for n, r in out["configs"].items()} for c in cats}
        base = {r["id"]: r for r in out["configs"]["B0"][s]["rows"]}
        for n, r in out["configs"].items():
            if n == "B0":
                continue
            ch = []
            for row in r[s]["rows"]:
                b = base[row["id"]]
                br, nr = b.get("rank"), row.get("rank")
                bc, nc = (b["contamination"] or {}).get(6), (row["contamination"] or {}).get(6)
                if br != nr or bc != nc:
                    worse = (nr or 99) > (br or 99) or (nc or 0) > (bc or 0)
                    ch.append({"id": row["id"], "rank": [br, nr], "contamination@6": [bc, nc], "regression": worse})
            out["changes_vs_B0"].setdefault(s, {})[n] = ch
    return out


def write_results() -> dict:
    """Run the benchmark and write eval/results/B0.json; returns the overall scores."""
    res = run_benchmark()
    _dump(RESULTS, res)
    ab = run_ablation()
    _dump(RESULTS_B1, ab)
    return {"B0": res["overall"], "ablation": ab["ablation"]}


def print_table(ablation: dict) -> None:
    for s, rows in ablation.items():
        print(f"{s:<24}" + "".join(f"{k:>18}" for k in SUMMARY))
        for n, r in rows.items():
            print(f"{n:<24}" + "".join(f"{r[k]:>18.3f}" if r[k] is not None else f"{'-':>18}" for k in SUMMARY))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bench", action="store_true", help="score the benchmark; write eval/results/B0.json and B1.json")
    a = ap.parse_args()
    if not a.bench:
        ap.error("only --bench exists in B0; the query CLI is a later milestone")
    print_table(write_results()["ablation"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
