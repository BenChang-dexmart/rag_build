r"""Data-Audit-1 step 6: column alignment, md pipe-table rows vs pdfplumber table cells on the same PDF page. Read-only.

Needs pdfplumber (scratch venv, see tokens.py). For every md table row whose first cell (normalised: NFKC, no spaces,
no <br>, cleaner notes removed) equals the first cell of a pdfplumber row on that page, compare the digit/hex tokens
in order over the short cells (<= 24 characters; ids, addresses, defaults, units). A row is ALIGNED when the two
sequences are equal, SHIFTED when the multiset of tokens is equal but sits in other columns, and
DIFF otherwise. Unmatched rows (pdfplumber found no ruled table, or merged cells) are counted, not judged.
  pv/bin/python eval/data_audit/align.py [doc ...] > OUT.json
"""
import json, re, sys, unicodedata
from collections import Counter, defaultdict
from pathlib import Path
import pdfplumber

ROOT = Path(__file__).resolve().parents[2]
C3 = ROOT / "corpus_v3"
DOCS = json.loads((C3 / "docs.json").read_text("utf-8"))["docs"]
NOTE = re.compile(r"\[[^\]]*\]")
TOK = re.compile(r"[0-9A-F]{3,4}h|\d+(?:\.\d+)?")
SEP = re.compile(r"^\|[\s:\-|]+\|\s*$")
ALLROWS = "--all-rows" in sys.argv  # spec sheets: compare every row, not only identifier rows
KEYCELL = re.compile(r"^(?:\d{2}-\d{2}|[0-9A-F]{4}h|0x[0-9A-F]+)", re.I)


def n(c):
    return re.sub(r"\s|<br>", "", unicodedata.normalize("NFKC", NOTE.sub("", c or "")))


def toks(c):
    return sorted(TOK.findall(n(c)))


def md_rows(doc):
    page, out, lines = 0, defaultdict(list), (C3 / "src" / f"{doc}.md").read_text("utf-8").split("\n")
    intable = False
    for i, ln in enumerate(lines):
        if m := re.match(r"<!-- page (\d+) -->", ln):
            page = int(m[1]); continue
        if ln.startswith("|") and not SEP.match(ln):
            if i + 1 < len(lines) and SEP.match(lines[i + 1]):
                continue  # header row
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", ln.strip())[1:-1]]
            out[page].append((i + 1, cells))
    return out


def audit(doc):
    rows = md_rows(doc)
    res = Counter(); bad = []
    tables_seen = set()
    with pdfplumber.open(C3 / DOCS[doc]["source_pdf"]) as pdf:
        for p, mrows in rows.items():
            try:
                ptabs = pdf.pages[p - 1].extract_tables()
            except Exception:
                ptabs = []
            idx = defaultdict(list)
            for ti, t in enumerate(ptabs):
                for r in t:
                    if r and r[0] and n(r[0]):
                        idx[n(r[0])].append((ti, [c for c in r]))
            for line, cells in mrows:
                key = n(cells[0]) if cells else ""
                if not ALLROWS and not KEYCELL.search(key):
                    continue  # only rows keyed by an identifier (the rows lookup_v3 serves)
                if key not in idx:
                    res["unmatched"] += 1; continue
                ti, prow = idx[key][0]
                # short cells only (ids, addresses, defaults, units); long description cells are often cut by
                # pdfplumber or merged across rows, so they are not compared
                pc = [toks(c) for c in prow if c is not None and len(n(c)) <= 24 and toks(c)]
                mc = [toks(c) for c in cells if len(n(c)) <= 24 and toks(c)]
                tables_seen.add((p, ti))
                if pc == mc:
                    res["aligned"] += 1
                elif sorted(sum(pc, [])) == sorted(sum(mc, [])):
                    res["shifted"] += 1; bad.append({"t": "SHIFTED", "page": p, "line": line, "md": " | ".join(cells)[:160], "pdf": " | ".join(str(c) for c in prow)[:160]})
                else:
                    res["diff"] += 1; bad.append({"t": "DIFF", "page": p, "line": line, "md": " | ".join(cells)[:160], "pdf": " | ".join(str(c) for c in prow)[:160]})
    res["pdf_tables_compared"] = len(tables_seen)
    return {"counts": res, "findings": bad}


if __name__ == "__main__":
    print(json.dumps({d: audit(d) for d in ([a for a in sys.argv[1:] if not a.startswith("--")] or sorted(DOCS))}, ensure_ascii=False, indent=0))
