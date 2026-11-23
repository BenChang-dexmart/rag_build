#!/usr/bin/env python3
"""Firmware MVP retrieval index (decision 21): corpus_v2 -> index_mvp/, CPU only, then measured on eval/mvp_dev.jsonl.

  python3 mvp_index.py            rebuild index_mvp/ from scratch (ingest, bge-m3 dense, bge-m3 colbert) and evaluate
  python3 mvp_index.py --eval     evaluate the existing index_mvp/ only

Writes eval/results/MVP_retrieval_dev.json. Lanes are the T48 first stage (bm25(B2-adopted) + bge-m3 + m3-colbert, RRF);
the mxbai reranker and the gemma product-ID model need the GPU and are not run. Other tools use the index with
DEXRAG_MVP=1 (retrieve.py, embed.py, cli.py).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

os.environ["DEXRAG_MVP"] = "3" if os.environ.get("DEXRAG_MVP") == "3" else "1"  # before retrieve / benchmark are imported; 3 = corpus_v3 -> index_mvp3/
ROOT = Path(__file__).resolve().parent
import embed  # noqa: E402  (stdlib at import; torch is imported only inside the embedding functions)
import ingest  # noqa: E402
import retrieve  # noqa: E402
from retrieve import benchmark  # noqa: E402

V3 = retrieve.MVP_VER == "3"  # decision 22.7: corpus_v3 -> index_mvp3/, eval/mvp3_dev.jsonl (product = product_id, lang field)
RESULT = ROOT / "eval" / "results" / ("MVP3_retrieval_dev.json" if V3 else "MVP_retrieval_dev.json")
KS = (6, 50)
VENV = ROOT / ".venv" / "bin" / "python"


def build() -> None:
    shutil.rmtree(retrieve.INDEX, ignore_errors=True)  # a corpus_v2 change invalidates every stored vector and score
    rep = ingest.ingest(retrieve.MANIFEST, retrieve.INDEX)
    print("chunks:", rep["total_chunks"], "warnings:", len(rep["warnings"]), flush=True)
    meta = retrieve.EMBEDDINGS / "bge-m3" / "meta.json"  # pin the revision the PJI lanes use (no hub call)
    meta.parent.mkdir(parents=True)
    meta.write_text(json.dumps({"revision": embed.M3["revision"], "license": "mit"}) + "\n", "utf-8")
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"} | {"DEXRAG_MVP": retrieve.MVP_VER, "HF_HUB_OFFLINE": "1"}
    for model in ("bge-m3", "m3"):  # in this order: the m3 pass checks itself against the bge-m3 vectors
        subprocess.run([str(VENV), str(ROOT / "embed.py"), "--model", model], env=env, check=True, cwd=ROOT)


def ws(s: str) -> str:
    """Whitespace collapsed; Markdown table markup (cell bars, <br>) counts as whitespace: evidence rows are plain cell text."""
    if V3:  # corpus_v3 notes (CONFIRM pass 1) are not manual text: evidence quotes the manual around them
        s = retrieve.NOTE_RX.sub("", s)  # the audit shows "" restores the printed text exactly
    return " ".join(s.replace("<br>", " ").replace("|", " ").split())


def matches(c: dict, e: dict) -> bool:
    """A hit: same doc, the chunk's pages include the evidence page, the chunk text holds the evidence text."""
    p = c.get("pages") or []
    return (c["doc_id"] == e["doc_id"] and p and p[0] <= e["page"] <= p[-1]
            and ws(e["text"]) in ws(retrieve.with_printed(c["text"])))  # [原印 X]: corrected or printed reading


def first_rank(found: list[dict], e: dict) -> int | None:
    return next((r for r, c in enumerate(found, 1) if matches(c, e)), None)


def rate(rows: list[dict], lane: str, k: int, key: str = "any") -> dict:
    n = len(rows)
    h = sum(1 for r in rows if (x := r["ranks"][lane][key]) is not None and x <= k)
    return {"hit": h, "n": n, "rate": round(h / n, 4) if n else None}


def evaluate(label: str | None = None) -> dict:
    chunks = retrieve.load_chunks()
    sw = retrieve.DEFAULT  # B2-adopted, the T48 BM25 setting; short_ref routing needs numbered product ids (none here)
    bm25 = retrieve.Cached(retrieve.BM25(chunks, analyzer=retrieve.Analyzer(sw)))
    dense = retrieve.Cached(retrieve.Dense(chunks, retrieve.load_vectors("bge-m3"), prefix=True, switches=sw))
    colbert = retrieve.Cached(retrieve.Scored(chunks, retrieve.load_scores("m3-colbert", chunks), sw))
    lanes = {"bm25": bm25, "bge-m3": dense, "m3-colbert": colbert,
             "rrf(bm25+bge-m3)": retrieve.Fused(bm25, dense),
             "rrf(bm25+bge-m3+m3-colbert)": retrieve.Fused(bm25, dense, colbert)}  # T48 first stage, before rerank
    router = retrieve.Analyzer(sw)
    doc_pid = retrieve.doc_products()
    qs = benchmark.load_jsonl(retrieve.MVP_DEV)
    rows, routing = [], []
    for q in qs:
        route = router.route(q["question"])
        want = ([q["product"]] if V3 else [doc_pid[q["product"]]]) if q["product"] else []  # CLARIFY: no product named -> no filter
        routing.append({"id": q["id"], "gate": q["expected_gate"], "want": want, "got": route, "ok": route == want})
        if q["expected_gate"] != "PASS":
            continue
        reach = [any(matches(c, e) for c in chunks) for e in q["evidence"]]
        ranks = {}
        for name, lane in lanes.items():
            found = [c for _, c in lane.search(q["question"], max(KS))]
            per = [first_rank(found, e) for e in q["evidence"]]
            ranks[name] = {"any": min((x for x in per if x), default=None),
                           "all": None if None in per else max(per), "per_evidence": per}
        rows.append({"id": q["id"], "category": q["category"], "doc": q["product"], **({"lang": q["lang"]} if V3 else {}), "route": route,
                     "evidence_reachable": reach, "ranks": ranks})

    def table(rs: list[dict]) -> dict:
        return {lane: {f"@{k}": rate(rs, lane, k) for k in KS} | {"all@6": rate(rs, lane, 6, "all")} for lane in lanes}

    by = lambda f: {v: table([r for r in rows if r[f] == v]) for v in sorted({r[f] for r in rows})}  # noqa: E731
    mis = [r for r in routing if not r["ok"]]
    out = {
        "_comment": (f"decision 22.7 MVP retrieval on eval/mvp3_dev.jsonl ({len(qs)} dev questions), index_mvp3/ from corpus_v3. " if V3 else
                     "decision 21 MVP retrieval on eval/mvp_dev.jsonl (75 dev questions), CPU, index_mvp/ from corpus_v2. ") +
                    "Hit = a top-k chunk of the evidence doc whose page range includes the evidence page and whose text "
                    "contains the evidence text (whitespace collapsed; table '|' and '<br>' count as whitespace). A question hits when ANY of its evidence items "
                    "hits ('all@6': every item within top 6). PASS questions only. Product filter on (registry aliases); "
                    "no rerank (mxbai-rr-large needs the GPU) and no LLM product ID (gemma needs the GPU). Not human-checked.",
        "corpus_label": label or (json.loads(RESULT.read_text("utf-8")).get("corpus_label") if RESULT.exists() else None),  # e.g. "first-pass corpus"; the sha256 below tell corpus_v2 versions apart
        "corpus_markdown_sha256": {r["doc_id"]: [f["sha256"] for f in r["files"]] for r in json.loads((retrieve.INDEX / "report.json").read_text("utf-8"))["revisions"]},
        "index": {"chunks": len(chunks), "corpus_hash": retrieve.corpus_hash(chunks), "switches": list(sw),
                  "rrf_k": retrieve.RRF_K, "rrf_depth": retrieve.RRF_DEPTH},
        "evidence_unreachable": [{"id": r["id"], "item": i} for r in rows for i, ok in enumerate(r["evidence_reachable"]) if not ok],
        "overall": table(rows), "by_category": by("category"), "by_document": by("doc"), **({"by_lang": by("lang")} if V3 else {}),
        "routing": {"n": len(routing), "correct": len(routing) - len(mis),
                    "by_gate": {g: {"n": sum(r["gate"] == g for r in routing), "correct": sum(r["ok"] and r["gate"] == g for r in routing)}
                                for g in sorted({r["gate"] for r in routing})},
                    "misroutes": mis},
        "rows": rows,
    }
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--eval", action="store_true", help="evaluate the existing index_mvp/ only")
    ap.add_argument("--label", help='stored as corpus_label, e.g. "first-pass corpus"')
    a = ap.parse_args()
    if not a.eval:
        build()
    out = evaluate(a.label)
    for lane, t in out["overall"].items():
        print(f"{lane:30s} " + "  ".join(f"{k} {v['hit']}/{v['n']}" for k, v in t.items()))
    print("routing:", out["routing"]["correct"], "/", out["routing"]["n"], "unreachable evidence:", len(out["evidence_unreachable"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
