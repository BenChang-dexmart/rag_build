#!/usr/bin/env python3
"""PDF spot check for eval/table/dev_table.jsonl: 8 items drawn with random.Random(20261126).

For each drawn item, pdftotext (-layout) the answer page and its neighbours from docs.json source_pdf, then report
- quote-token hits on the previous / same / next page (the md page markers line up with the PDF if `same` is highest)
- whether answer_value, distractor_value and the answer column name occur on the same PDF page (spaces ignored)
usage: python3 eval/table/pdf_spot_table.py
"""
import json, random, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_mvp_questions import DOCS, ROOT, ws  # noqa: E402

SEED, N = 20261126, 8


def pdf_page(doc, p):
    if not 1 <= p <= DOCS[doc]["pages"]: return ""
    pdf = (ROOT / DOCS[doc]["source_pdf"]).resolve()
    return subprocess.run(["pdftotext", "-layout", "-f", str(p), "-l", str(p), str(pdf), "-"],
                          capture_output=True, text=True).stdout


def squash(s): return re.sub(r"\s+", "", s.replace("<br>", "")).lower()


def main():
    rows = [json.loads(l) for l in open(HERE / "dev_table.jsonl", encoding="utf-8")]
    drawn = sorted(random.Random(SEED).sample(range(len(rows)), N))
    ok = True
    for i in drawn:
        r = rows[i]; a = r["answer_ref"]; doc, p = a["doc_id"], a["page"]
        toks = [t for t in ws(r["gold"][0]["quote"]).split() if len(t) >= 2]
        hits = []
        for q in (p - 1, p, p + 1):
            s = squash(pdf_page(doc, q)); hits.append(sum(squash(t) in s for t in toks))
        same = squash(pdf_page(doc, p))
        av = r["answer_value"] is None or squash(r["answer_value"]) in same
        dpage = squash(pdf_page(r["distractor"]["doc_id"], r["distractor"]["page"]))
        dv = squash(r["distractor_value"]) in dpage
        col = r["column"] is None or squash(r["column"]) in same
        best = hits[1] == max(hits)
        ok &= best and av and dv
        print(f"{r['id']} {doc} p{p}: quote tokens prev/same/next = {hits[0]}/{hits[1]}/{hits[2]} of {len(toks)}; "
              f"answer_value on page={av}; distractor_value on its page={dv}; column name on page={col}")
    print("drawn:", ", ".join(rows[i]["id"] for i in drawn))
    print("OK" if ok else "CHECK BY HAND")


if __name__ == "__main__":
    main()
