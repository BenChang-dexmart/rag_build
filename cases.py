"""Reason-1 approved engineer cases. Build only from the designated seed families."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import mvp_index
import retrieve

ROOT = Path(__file__).resolve().parent
SHEET = ROOT / "eval/reason1/sheet_dev.jsonl"
SEED = ROOT / "eval/reason1/cases_seed.jsonl"
OUT = ROOT / "index/cases.jsonl"
SEED_IDS = {"r1-011", "r1-013", "r1-015", "r1-016", "r1-020", "r1-021", "r1-023", "r1-024"}


def cleaned(text: str) -> str:
    """Remove grading clauses while preserving the engineer's own words and line breaks."""
    text = re.sub(r"(?:因此|,|，)?\s*[Cc]hatbot\s*[^。！？]*[。！？]?", "", text)
    text = re.sub(r"(?:因此|,|，)?\s*回答(?:符合|正確|沒問題)[^。！？\n]*[。！？]?", "", text)
    return text.strip(" ,，。\n")


def trigrams(text: str) -> set[str]:
    s = re.sub(r"\s+", "", text.casefold())
    return {s[i:i + 3] for i in range(max(0, len(s) - 2))}


def leakage(rows: list[dict], tests: list[dict]) -> list[dict]:
    pairs = []
    for a in rows:
        x = trigrams(a["symptom"])
        for b in tests:
            y = trigrams(b["question"])
            score = len(x & y) / len(x | y) if x | y else 0
            if score > .3:
                pairs.append({"seed": a["from_id"], "test": b["id"], "jaccard": round(score, 3)})
    return sorted(pairs, key=lambda p: -p["jaccard"])


def build() -> list[dict]:
    source = [json.loads(s) for s in SHEET.read_text("utf-8").splitlines() if s.strip()]
    router = retrieve.Analyzer(retrieve.DEFAULT)
    rows = []
    for i, q in enumerate((q for q in source if q["id"] in SEED_IDS), 1):
        products = router.route(q["question"]) or []
        rows.append({"id": f"case-{i:03d}", "product": products[0] if len(products) == 1 else None,
                     "revision": None, "symptom": q["question"],
                     "conditions": q["question"].strip().replace("\n", " ")[:160],
                     "text": cleaned(q["engineer"]), "author_role": "engineer", "date": "2026-11-04",
                     "status": "approved", "visibility": "internal", "source": "sheet-2026-11-04", "from_id": q["id"]})
    SEED.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(SEED.read_text("utf-8"), "utf-8")
    pairs = leakage(rows, [q for q in source if q["id"] not in SEED_IDS])
    print(json.dumps({"seed": len(rows), "near_duplicate_pairs_over_0.3": pairs}, ensure_ascii=False))
    return rows


def load(path: Path = OUT) -> list[dict]:
    return [json.loads(s) for s in path.read_text("utf-8").splitlines() if s.strip()]


def search(question: str, products: list[str], rows: list[dict] | None = None, k: int = 3) -> list[dict]:
    """Small BM25 library; unassigned cases may apply to any product only as possibilities."""
    rows = rows if rows is not None else load()
    allowed = [r for r in rows if r["status"] == "approved" and r["visibility"] == "internal"
               and r["text"] and (r["product"] is None or r["product"] in products)]
    if not allowed:
        return []
    analyzer = retrieve.Analyzer(retrieve.DEFAULT)
    qt = analyzer.query(question)
    docs = [(r, analyzer.query(" ".join((r["symptom"], r["conditions"], r["text"])))) for r in allowed]
    from collections import Counter
    import math
    df = Counter(t for _, ts in docs for t in set(ts))
    avg = sum(len(ts) for _, ts in docs) / len(docs)
    def score(ts: list[str]) -> float:
        tf = Counter(ts)
        return sum(math.log(1 + (len(docs) - df[t] + .5) / (df[t] + .5)) *
                   tf[t] * 2.2 / (tf[t] + 1.2 * (.25 + .75 * len(ts) / avg)) for t in set(qt) if tf[t])
    ranked = sorted(((score(ts), r) for r, ts in docs), key=lambda p: (-p[0], p[1]["id"]))
    return [r for s, r in ranked[:k] if s > 0]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    a = ap.parse_args()
    build() if a.build else ap.print_help()
