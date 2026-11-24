r"""Data-Audit-1 step 3: structure detectors over every pipe table in corpus_v3/src/*.md, and the context of every
lookup_v3 row (in-memory lookup_v3.build(); nothing is written). Read-only, stdlib only.

Table detectors (one finding per table or row):
  H_EMPTY     header cell empty
  H_DUP       two header cells with the same text
  H_IS_DATA   header row holds an identifier key (06-01, 1400h) in its first cell -> the real header was lost
  SUBHEAD     a data row whose cells are all Bit n / Upper / Lower / 上位 / 下位 / units / header words (a 2nd header row)
  NCOLS       row cell count differs from the header
  DETACHED    plain text right after a page marker, between a table row and a table (cell text pushed out of a table)
  CONT_NOHEAD a table right after a page marker whose header differs from the table before the marker, same column count
  NOTE_AFTER  a note/unit line (註, Note, *, ※, 單位, Unit) right after a table: not in the lookup rows
Lookup row context: section empty, section heading set more than 2 pages before the row, header from a table with a
SUBHEAD/H_EMPTY/H_DUP/H_IS_DATA finding, cont rows.
  python3 eval/data_audit/tables.py > OUT.json
"""
import json, os, re, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DEXRAG_MVP", "3")
import lookup_v3  # noqa: E402

SRC = ROOT / "corpus_v3" / "src"
SEP = lookup_v3.SEP
SUBCELL = re.compile(r"^(?:bit\s*\d+|b\d+|upper|lower|上位|下位|高位|低位|high|low|byte\s*\d+|unit|單位|\(?[a-zµμ%/°]+\)?|"
                     r"min\.?|max\.?|typ\.?|最小|最大|標準|eep|ram|hex|dec)$", re.I)
UNITCELL = re.compile(r"^\(?(?:v|a|w|ms|s|hz|khz|rpm|r/min|%|°c|nm|n·m|mh|ohm|Ω|bit|byte)\)?$", re.I)
NOTE = re.compile(r"^(?:\*|※|註|备注|備註|note|notes|單位|unit[s]?\b|\(註|\[註)", re.I)
KEYHEAD = re.compile(lookup_v3.PARAM + "|" + lookup_v3.HEX)


def tables(doc):
    lines = (SRC / f"{doc}.md").read_text("utf-8").split("\n")
    page, heading, hpage, i, out = 0, "", 0, 0, []
    prev_tab = None  # (header, end line, page) of the last table
    while i < len(lines):
        ln = lines[i]
        if m := re.match(r"<!-- page (\d+) -->", ln):
            page = int(m[1])
            # text right after the marker, before the next table, when the previous non-empty line was a table row
            j, k = i - 1, i + 1
            while j >= 0 and not lines[j].strip():
                j -= 1
            text = []
            while k < len(lines) and not lines[k].startswith("|") and not lines[k].startswith("#") and not lines[k].startswith("<!--"):
                if lines[k].strip():
                    text.append(lines[k].strip())
                k += 1
            if j >= 0 and lines[j].startswith("|") and text and k < len(lines) and lines[k].startswith("|"):
                out.append({"t": "DETACHED", "doc": doc, "page": page, "line": i + 2, "text": " ".join(text)[:160]})
        elif ln.startswith("#"):
            heading, hpage = ln.lstrip("#").strip(), page
        elif ln.startswith("|") and i + 1 < len(lines) and SEP.match(lines[i + 1]):
            head = lookup_v3.cells(ln)
            start, tpage = i + 1, page
            after_marker = any(re.match(r"<!-- page", lines[q]) for q in range(max(0, i - 3), i)) and \
                all(not lines[q].strip() or lines[q].startswith("<!--") for q in range(max(0, i - 3), i))
            tab = {"doc": doc, "page": page, "line": start, "head": head, "heading": heading, "rows": 0, "find": []}
            for h, n in Counter(h for h in head if h).items():
                if n > 1:
                    tab["find"].append(("H_DUP", h))
            if any(not h for h in head):
                tab["find"].append(("H_EMPTY", head.index("")))
            if head and KEYHEAD.search(head[0] or "") and lookup_v3.bare(head[0]):
                tab["find"].append(("H_IS_DATA", head[0]))
            if after_marker and prev_tab and prev_tab[0] != head and len(prev_tab[0]) == len(head) and prev_tab[2] == page - 1:
                tab["find"].append(("CONT_NOHEAD", " | ".join(prev_tab[0])[:80]))
            i += 2
            while i < len(lines) and (lines[i].startswith("|") or lines[i].startswith("<!-- page")):
                if m := re.match(r"<!-- page (\d+) -->", lines[i]):
                    page = int(m[1]); i += 1; continue
                row = lookup_v3.cells(lines[i])
                tab["rows"] += 1
                if len(row) != len(head):
                    tab["find"].append(("NCOLS", f"line {i+1}: {len(row)} vs {len(head)}"))
                rest = [c for c in row[1:] if c] if KEYHEAD.search(row[0] or "") else [c for c in row if c]
                if len(rest) >= 2 and all(SUBCELL.match(c.strip("* ")) or UNITCELL.match(c.strip("* ")) or c in head or c == "-" for c in rest) \
                        and (row == head or sum(bool(SUBCELL.match(c.strip("* "))) for c in rest) >= 2):
                    tab["find"].append(("SUBHEAD", f"line {i+1}: " + " | ".join(row)[:100]))
                i += 1
            prev_tab = (head, i, page)
            # note line right after the table
            k = i
            while k < len(lines) and not lines[k].strip():
                k += 1
            if k < len(lines) and NOTE.match(lines[k].strip()):
                tab["find"].append(("NOTE_AFTER", lines[k].strip()[:100]))
            tab["hpage"] = hpage
            out.append(tab)
            continue
        i += 1
    return out


def detached(doc):
    """Plain text right after a page marker, when the last non-empty line before the marker is a table row and a table
    follows the text (inside or between tables): a cell continuation that the cleaner wrote as a paragraph."""
    lines = (SRC / f"{doc}.md").read_text("utf-8").split("\n")
    out = []
    for i, ln in enumerate(lines):
        if not (m := re.match(r"<!-- page (\d+) -->", ln)):
            continue
        j = i - 1
        while j >= 0 and not lines[j].strip():
            j -= 1
        k, text = i + 1, []
        while k < len(lines) and not lines[k].startswith(("|", "#", "<!--")):
            if lines[k].strip():
                text.append(lines[k].strip())
            k += 1
        if j >= 0 and lines[j].startswith("|") and text and k < len(lines) and lines[k].startswith("|"):
            out.append({"t": "DETACHED", "doc": doc, "page": int(m[1]), "line": i + 2, "text": " ".join(text)[:200]})
    return out


def main():
    docs = json.loads((ROOT / "corpus_v3" / "docs.json").read_text("utf-8"))["docs"]
    alltabs, det = {}, []
    for d in sorted(docs):
        det += detached(d)
        for t in tables(d):
            if t.get("t") != "DETACHED":
                alltabs[(d, t["line"])] = t
    # lookup rows -> their table (by doc + header + nearest start line before the row's position)
    recs = lookup_v3.build()
    by_doc = defaultdict(list)
    for t in alltabs.values():
        by_doc[t["doc"]].append(t)
    ctx = Counter()
    rows_by_find = Counter()
    rows_by_doc = Counter()
    bad_rows = defaultdict(list)
    for r in recs:
        rows_by_doc[r["doc_id"]] += 1
        if r["kind"] != "table":
            ctx["section_record"] += 1
            continue
        if not r["section"]:
            ctx["no_section"] += 1
        cands = [t for t in by_doc[r["doc_id"]] if t["head"] == r["header"] and t["page"] <= r["page"]]
        t = max(cands, key=lambda t: t["line"]) if cands else None
        if t is None:
            ctx["table_not_found"] += 1
            continue
        if r["page"] - t["hpage"] > 2:
            ctx["section_far"] += 1
        if r["cont"]:
            ctx["cont"] += 1
        t["lookup_rows"] = t.get("lookup_rows", 0) + 1
        kinds = {f[0] for f in t["find"]} & {"H_EMPTY", "H_DUP", "H_IS_DATA", "SUBHEAD", "NCOLS"}
        for k in kinds:
            rows_by_find[k] += 1
            bad_rows[k].append(r["id"] if "id" in r else None)
        if kinds:
            ctx["rows_with_header_defect"] += 1
    per_doc = defaultdict(Counter)
    for t in alltabs.values():
        per_doc[t["doc"]]["tables"] += 1
        per_doc[t["doc"]]["table_rows"] += t["rows"]
        for k in {f[0] for f in t["find"]}:
            per_doc[t["doc"]][k] += 1
    for t in det:
        per_doc[t["doc"]]["DETACHED"] += 1
    for d, n in rows_by_doc.items():
        per_doc[d]["lookup_rows"] = n
    find_list = [{"doc": t["doc"], "page": t["page"], "line": t["line"], "head": " | ".join(t["head"])[:120],
                  "heading": t["heading"][:60], "find": t["find"], "lookup_rows": t.get("lookup_rows", 0)} for t in alltabs.values() if t["find"]]
    print(json.dumps({"per_doc": per_doc, "lookup_ctx": ctx, "lookup_rows_by_header_defect": rows_by_find,
                      "lookup_total": len(recs), "detached": det, "tables": find_list}, ensure_ascii=False, indent=0))


if __name__ == "__main__":
    main()
