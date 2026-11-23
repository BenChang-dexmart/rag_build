#!/usr/bin/env python3
"""PDF spot check: 10 PASS items drawn with the sampler's seed; print the first gold quote's key tokens
and whether each appears in `pdftotext -f N -l N -layout` of the source PDF page (also N-1 and N+1, to
expose any page offset between the md page markers and the PDF).

usage: python3 eval/proto/pdf_spot.py
"""
import json, random, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_mvp_questions import DOCS, ROOT  # noqa: E402
from sample_pages import SEED  # noqa: E402

TOKEN = re.compile(r"[0-9A-Fa-f]{2,}h\b|0x[0-9A-Fa-f]+|\d+(?:\.\d+)?|[A-Za-z][A-Za-z_-]{3,}|[㐀-鿿]{2,}")


def pdf_page(doc, n):
    if not 1 <= n <= DOCS[doc]["pages"]: return ""
    pdf = (ROOT / DOCS[doc]["source_pdf"]).resolve()
    return subprocess.run(["pdftotext", "-f", str(n), "-l", str(n), "-layout", str(pdf), "-"],
                          capture_output=True, text=True).stdout


def main():
    rows = [json.loads(l) for l in open(HERE / "dev_proto.jsonl", encoding="utf-8")]
    pos = [r for r in rows if r["expected_gate"] == "PASS"]
    pick = sorted(random.Random(SEED).sample(pos, 10), key=lambda r: r["id"])
    for r in pick:
        g = r["gold"][0]
        toks = list(dict.fromkeys(TOKEN.findall(g["quote"])))[:12]
        res = {}
        for off in (-1, 0, 1):
            txt = re.sub(r"\s+", "", pdf_page(g["doc_id"], g["page"] + off))
            res[off] = sum(re.sub(r"\s+", "", t) in txt for t in toks)
        print(json.dumps({"id": r["id"], "doc": g["doc_id"], "page": g["page"], "tokens": len(toks),
                          "hits_prev_same_next": [res[-1], res[0], res[1]], "token_list": toks}, ensure_ascii=False))


if __name__ == "__main__":
    main()
