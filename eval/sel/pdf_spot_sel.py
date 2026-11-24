#!/usr/bin/env python3
"""PDF spot check for eval/sel/dev_sel.jsonl (independent of the md conversion).

usage: python3 eval/sel/pdf_spot_sel.py

Draws 8 items with random.Random(SEED): one per sel_type that has gold quotes (6), then 2 more from the
rest. For every gold quote of a drawn item, runs `pdftotext -layout -f N -l N` on the cited PDF page and
its neighbours, and counts how many of the quote's keywords occur on each (whitespace removed on both
sides, case-insensitive). A quote passes when the cited page has the most hits and >= 70 % of keywords.
Also checks each cited PDF's sha256 against corpus_v3/docs.json.
"""
import hashlib, json, random, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent / "corpus_v3"
SEED = 20261124
DOCS = json.loads((ROOT / "docs.json").read_text(encoding="utf-8"))["docs"]
TOK = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+\-/~*()]*|[㐀-鿿]{2,}")
_cache = {}


def pdf_page(doc, n):
    if not 1 <= n <= DOCS[doc]["pages"]: return ""
    key = (doc, n)
    if key not in _cache:
        pdf = (ROOT / DOCS[doc]["source_pdf"]).resolve()
        out = subprocess.run(["pdftotext", "-layout", "-f", str(n), "-l", str(n), str(pdf), "-"],
                             capture_output=True, text=True, check=True).stdout
        _cache[key] = re.sub(r"\s+", "", out).lower()
    return _cache[key]


def keywords(quote):
    toks = {re.sub(r"\s+", "", t).lower().strip("()*") for t in TOK.findall(quote)}
    return sorted(t for t in toks if len(t) >= 2)


def draw(rows):
    rng = random.Random(SEED)
    pool = [r for r in rows if r["gold"]]
    picked = []
    for st in ["single", "multi", "negated", "conditional", "range", "no_match"]:
        cand = [r for r in pool if r["sel_type"] == st]
        if cand: picked.append(rng.choice(cand))
    rest = [r for r in pool if r not in picked]
    picked += rng.sample(rest, 8 - len(picked))
    return sorted(picked, key=lambda r: r["id"])


def main():
    rows = [json.loads(l) for l in open(HERE / "dev_sel.jsonl", encoding="utf-8")]
    items = draw(rows)
    bad, n_q, ties = [], 0, []
    for doc in sorted({g["doc_id"] for r in items for g in r["gold"]}):
        pdf = (ROOT / DOCS[doc]["source_pdf"]).resolve()
        if hashlib.sha256(pdf.read_bytes()).hexdigest() != DOCS[doc]["pdf_sha256"]: bad.append((doc, "SHA256_MISMATCH"))
    for r in items:
        res = []
        for g in r["gold"]:
            kw = keywords(g["quote"])
            hits = {d: sum(k in pdf_page(g["doc_id"], g["page"] + d) for k in kw) for d in (-1, 0, 1)}
            n_q += 1
            ok = hits[0] >= max(hits[-1], hits[1]) and hits[0] >= 0.7 * len(kw)
            if ok and hits[0] == max(hits[-1], hits[1]): ties.append((r["id"], g["doc_id"], g["page"], hits))
            if not ok:
                miss = [k for k in kw if k not in pdf_page(g["doc_id"], g["page"])]
                bad.append((r["id"], g["doc_id"], g["page"], hits, len(kw), miss))
            res.append(f"{g['doc_id']} p{g['page']} {hits[-1]}/{hits[0]}/{hits[1]} of {len(kw)}")
        print(r["id"], r["sel_type"], f"{len(r['gold'])} quotes")
        for line in res: print("   ", line)
    print(json.dumps({"seed": SEED, "items": [r["id"] for r in items], "quotes": n_q, "fail": len(bad),
                      "tie_with_neighbour": len(ties)}, ensure_ascii=False))
    for t in ties: print("TIE", *t)
    for b in bad: print("FAIL", *b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
