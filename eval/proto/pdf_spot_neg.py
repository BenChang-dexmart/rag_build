#!/usr/bin/env python3
"""PDF spot check for dev_neg.jsonl.

usage: python3 eval/proto/pdf_spot_neg.py

1. Draw 8 CLARIFY/PASS items with sample_neg.SEED. For every gold entry, take the quote's key tokens and
   count how many occur in `pdftotext -f N -l N -layout` of the source PDF on pages N-1, N, N+1 (to expose
   a page offset between the md page markers and the PDF). An entry is `ok` when page N has the most hits
   (ties with a neighbour are reported as `tie`, e.g. identical table rows on consecutive pages).
2. For every ABSTAIN term, search the whole text of all 28 source PDFs (case-insensitive, whitespace
   removed), to catch text the md extraction may have lost.
"""
import json, random, re, subprocess, sys
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
from check_mvp_questions import DOCS, ROOT  # noqa: E402
from sample_neg import SEED  # noqa: E402

TOKEN = re.compile(r"[0-9A-Fa-f]{2,}h\b|0x[0-9A-Fa-f]+|\d+(?:\.\d+)?|[A-Za-z][A-Za-z_-]{3,}|[㐀-鿿]{2,}")
SQ = lambda s: re.sub(r"\s+", "", s).lower()


@lru_cache(maxsize=None)
def pdf_page(doc, n):
    if not 1 <= n <= DOCS[doc]["pages"]: return ""
    pdf = (ROOT / DOCS[doc]["source_pdf"]).resolve()
    return SQ(subprocess.run(["pdftotext", "-f", str(n), "-l", str(n), "-layout", str(pdf), "-"],
                             capture_output=True, text=True).stdout)


@lru_cache(maxsize=None)
def pdf_all(doc):
    pdf = (ROOT / DOCS[doc]["source_pdf"]).resolve()
    return SQ(subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout)


def main():
    rows = [json.loads(l) for l in open(HERE / "dev_neg.jsonl", encoding="utf-8")]
    pool = [r for r in rows if r["expected_gate"] in ("CLARIFY", "PASS")]
    pick = sorted(random.Random(SEED).sample(pool, 8), key=lambda r: r["id"])
    bad = 0
    for r in pick:
        res = []
        for g in r["gold"]:
            quote = re.sub(r"\[(?:手冊|中英)[^\]]*\]", "", g["quote"])
            toks = list(dict.fromkeys(TOKEN.findall(quote.replace("<br>", " "))))[:12]
            hits = [sum(SQ(t) in pdf_page(g["doc_id"], g["page"] + off) for t in toks) for off in (-1, 0, 1)]
            st = "ok" if hits[1] > max(hits[0], hits[2]) else ("tie" if hits[1] == max(hits) and hits[1] > 0 else "MISS")
            bad += st == "MISS"
            res.append({"doc": g["doc_id"], "page": g["page"], "tokens": len(toks), "prev_same_next": hits, "status": st})
        print(json.dumps({"id": r["id"], "gate": r["expected_gate"], "entries": len(res),
                          "ok": sum(x["status"] == "ok" for x in res), "tie": sum(x["status"] == "tie" for x in res),
                          "miss": [x for x in res if x["status"] == "MISS"],
                          "ties": [(x["doc"], x["page"], x["prev_same_next"]) for x in res if x["status"] == "tie"]}, ensure_ascii=False))
    found = {}
    for r in rows:
        for t in r.get("abstain_terms", []):
            hit = [d for d in DOCS if SQ(t) in pdf_all(d)]
            if hit: found[f"{r['id']} {t}"] = hit
    print(json.dumps({"spot_items": [r["id"] for r in pick], "gold_entries_miss": bad,
                      "abstain_terms_checked": sum(len(r.get("abstain_terms", [])) for r in rows),
                      "abstain_terms_found_in_pdf": found}, ensure_ascii=False))
    return 1 if bad or found else 0


if __name__ == "__main__":
    sys.exit(main())
