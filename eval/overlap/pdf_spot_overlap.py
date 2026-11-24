#!/usr/bin/env python3
"""PDF spot check for eval/overlap/dev_overlap.jsonl.

Draws 3 product_manual and 3 shared_series_chapter items with random.Random(SEED). For each drawn
item it checks the first gold quote and the trap quote against the source PDF (corpus_v3/docs.json
`source_pdf`, resolved relative to corpus_v3/): `pdftotext -layout -f N -l N` for pages N-1, N, N+1,
then counts how many of the quote's keywords appear on each page. Keywords: Latin/digit tokens of
length >= 3 and CJK runs of length >= 2, taken from the quote with markdown table syntax removed.
A quote passes when page N has the most hits (ties are reported) and at least half of the keywords.

usage: python3 eval/overlap/pdf_spot_overlap.py
"""
import json, random, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORPUS = HERE.parent.parent / "corpus_v3"
SEED = 20261125
DOCS = json.loads((CORPUS / "docs.json").read_text(encoding="utf-8"))["docs"]


def pdf_page(doc, n):
    if n < 1 or n > DOCS[doc]["pages"]:
        return ""
    pdf = (CORPUS / DOCS[doc]["source_pdf"]).resolve()
    return subprocess.run(["pdftotext", "-layout", "-f", str(n), "-l", str(n), str(pdf), "-"],
                          capture_output=True, text=True, check=True).stdout


def keywords(quote):
    q = re.sub(r"<br>|\|", " ", quote)
    toks = re.findall(r"[0-9A-Za-z_.\-~+]{3,}", q) + re.findall(r"[㐀-鿿]{2,}", q)
    return list(dict.fromkeys(t for t in toks if t not in ("---", "Read", "Write")))


def norm(s):
    return re.sub(r"\s+", "", s).lower()


def score(doc, n, quote):
    kws = keywords(quote)
    res = {}
    for p in (n - 1, n, n + 1):
        text = norm(pdf_page(doc, p))
        res[p] = sum(norm(k) in text for k in kws)
    return kws, res


def main():
    rows = [json.loads(l) for l in open(HERE / "dev_overlap.jsonl", encoding="utf-8")]
    rng = random.Random(SEED)
    pick = []
    for src in ("product_manual", "shared_series_chapter"):
        pool = [r for r in rows if r["answer_source"] == src]
        pick += rng.sample(pool, 3)
    bad = 0
    for r in pick:
        for role, q in (("gold", r["gold"][0]), ("trap", r["trap"])):
            kws, res = score(q["doc_id"], q["page"], q["quote"])
            n = q["page"]
            best = max(res.values())
            ok = res[n] == best and res[n] * 2 >= len(kws)
            tie = ok and sum(v == best for v in res.values()) > 1
            bad += not ok
            print(f"{r['id']} {role:4s} {q['doc_id']:11s} p{n:<3d} kw={len(kws):2d} "
                  f"prev={res[n-1]:2d} same={res[n]:2d} next={res[n+1]:2d} "
                  f"{'OK' if ok else 'MISS'}{' (tie)' if tie else ''}")
    print("drawn:", " ".join(r["id"] for r in pick))
    print("OK" if not bad else f"{bad} misses")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
