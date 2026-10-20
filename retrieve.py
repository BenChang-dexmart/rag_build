#!/usr/bin/env python3
"""B0 plain BM25 retriever (MILESTONES B0). Pure stdlib, deterministic.

Indexes chunk `text` from index/chunks.jsonl with the frozen R1 tokenizer.
No normalization beyond R1, no boosts, no filtering: this is the baseline
every later stage (B1-B5) is measured against.

  python3 retrieve.py --bench     # score eval/benchmark_v0.jsonl, write eval/results/B0.json
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "eval"))
import benchmark  # noqa: E402
from tokenizer import tokenize  # noqa: E402

K1, B = 1.2, 0.75  # Lucene defaults; fixed, not tuned on the benchmark (operator 2026-10-20)
TOP_K = max(benchmark.KS)
RESULTS = ROOT / "eval" / "results" / "B0.json"


class BM25:
    def __init__(self, chunks: list[dict], k1: float = K1, b: float = B):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.tf = [collections.Counter(tokenize(c["text"])) for c in chunks]
        self.len = [sum(t.values()) for t in self.tf]
        self.avgdl = sum(self.len) / len(self.len)
        df = collections.Counter(t for tf in self.tf for t in tf)
        n = len(chunks)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}  # never negative

    def score(self, i: int, terms: list[str]) -> float:
        tf, norm = self.tf[i], self.k1 * (1 - self.b + self.b * self.len[i] / self.avgdl)
        return sum(self.idf[t] * tf[t] * (self.k1 + 1) / (tf[t] + norm) for t in terms if t in tf)

    def search(self, query: str, k: int = TOP_K) -> list[tuple[float, dict]]:
        terms = tokenize(query)  # repeated query terms count once per occurrence, as in classic BM25
        scored = [(s, c) for i, c in enumerate(self.chunks) if (s := self.score(i, terms)) > 0]
        scored.sort(key=lambda sc: (-sc[0], sc[1]["chunk_id"]))  # ties by chunk_id: deterministic
        return scored[:k]


def run_benchmark() -> dict:
    index = BM25(benchmark.load_jsonl(benchmark.CHUNKS))
    res = benchmark.run(index.search)
    res["config"] = {"stage": "B0", "k1": K1, "b": B, "top_k": TOP_K, "field": "text",
                     "n_chunks": len(index.chunks), "avgdl": round(index.avgdl, 4)}
    return res


def write_results() -> dict:
    """Run the benchmark and write eval/results/B0.json; returns the overall scores."""
    res = run_benchmark()
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    RESULTS.write_text(json.dumps(res, ensure_ascii=False, sort_keys=True, indent=1) + "\n",
                       encoding="utf-8", newline="\n")
    return res["overall"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bench", action="store_true", help="score the benchmark and write eval/results/B0.json")
    a = ap.parse_args()
    if not a.bench:
        ap.error("only --bench exists in B0; the query CLI is a later milestone")
    print(json.dumps(write_results(), ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
