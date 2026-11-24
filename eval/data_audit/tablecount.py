"""Data-Audit-1 step 1b: tables per page, pdfplumber page.find_tables() vs md pipe tables (outside fig blocks) vs
docling (gates/<doc>/tables.json, check:true). TOC pages skipped. Needs pdfplumber (scratch venv, see tokens.py).
A page where pdfplumber finds more ruled tables than the md has pipe tables is a candidate dropped table.
  pv/bin/python eval/data_audit/tablecount.py [doc ...] > OUT.json
"""
import json, re, sys
from pathlib import Path
import pdfplumber

ROOT = Path(__file__).resolve().parents[2]
C3 = ROOT / "corpus_v3"
DOCS = json.loads((C3 / "docs.json").read_text("utf-8"))["docs"]
SEP = re.compile(r"^\|[\s:\-|]+\|\s*$")


def md_counts(doc):
    p = re.split(r"<!-- page (\d+) -->", (C3 / "src" / f"{doc}.md").read_text("utf-8"))
    out = {}
    for i in range(1, len(p), 2):
        body = re.sub(r"<!-- fig.*?<!-- /fig -->", "", p[i + 1], flags=re.S)
        out[int(p[i])] = sum(1 for ln in body.split("\n") if SEP.match(ln))
    return out


def audit(doc):
    g = C3 / "gates" / doc
    toc = set(json.loads((g / "headings.json").read_text("utf-8")).get("toc_pages") or [])
    dl = json.loads((g / "tables.json").read_text("utf-8"))["pages"]
    md = md_counts(doc)
    rows, tot = [], {"pages": 0, "pdf": 0, "md": 0, "docling": 0, "pdf_gt_md_pages": 0}
    with pdfplumber.open(C3 / DOCS[doc]["source_pdf"]) as pdf:
        for n, page in enumerate(pdf.pages, 1):
            if n in toc:
                continue
            k = len([t for t in page.find_tables() if len(t.rows) >= 2])
            d = sum(1 for t in dl.get(str(n), []) if t.get("check"))
            m = md.get(n, 0)
            tot["pages"] += 1; tot["pdf"] += k; tot["md"] += m; tot["docling"] += d
            if k > m:
                tot["pdf_gt_md_pages"] += 1
                rows.append({"page": n, "pdfplumber": k, "md": m, "docling": d})
    return {"totals": tot, "pdf_gt_md": rows}


if __name__ == "__main__":
    print(json.dumps({d: audit(d) for d in (sys.argv[1:] or sorted(DOCS))}, ensure_ascii=False, indent=0))
