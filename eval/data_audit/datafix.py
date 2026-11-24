"""Data-Fix-1 (2026-11-24): before/after counts per defect class of docs/data-audit-2026-11-24.md, measured on what the
system serves, not on the cleaner's input only: corpus_v3/src (cleaning, manual errors), lookup_v3.build() (rows,
column names, notes) and the text the answer model reads (mvp4.block over every Lookup row and chunk; scope.label).
Read-only; stdlib + the repo modules. Run it in a HEAD checkout for "before".
  DEXRAG_MVP=3 python3 eval/data_audit/datafix.py > OUT.json
"""
from __future__ import annotations

import collections
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DEXRAG_MVP", "3")
os.chdir(ROOT)
import lookup_v3  # noqa: E402

SRC = ROOT / "corpus_v3" / "src"
DOCS = json.loads((ROOT / "corpus_v3" / "docs.json").read_text("utf-8"))["docs"]
NOTE = re.compile(r"\[[^\]]*\]")
RAW_LAYOUT = re.compile(r"\S {4,}\S.*?\S {4,}\S")  # = verify.RAW_LAYOUT
SPLIT_CELL = re.compile(r"\d{1,3} \d{1,3}|[A-Z] /[A-Z](?:/[A-Z])*|[0-9A-F]{1,3} [0-9A-F]{1,3}(?: ?[0-9A-F]{1,2})?h")
CONT_TEXT = re.compile(r"^(?:\d+\s*=|bit\s*\d|.*<br>|(?:register|寄存器|暫存器)\s*\(hex\)$)", re.I)
BIT_NAME = re.compile(r"bit\s*\d+", re.I)  # = lookup_v3.BIT_NAME
SUBHEADER_CELL = re.compile(r"bit\s*\d+|upper|lower|上位|下位", re.I)  # = mvp4.SUBHEADER_CELL
NOTE_LINE = re.compile(r"^(?:\*|※|註|备注|備註|note|notes|單位|unit[s]?\b|\(註|\[註)", re.I)  # = tables.py NOTE
CIA402_CH = re.compile(r"^(?:17|16\.2|16\.3)(?!\d)")
SERIES = ("DEV", "BVP", "M0X", "OMSX")


def src(doc: str) -> list[str]:
    return (SRC / f"{doc}.md").read_text("utf-8").split("\n")


def body_lines(doc: str):
    """(page, line) outside fig blocks."""
    page, fig = 0, False
    for ln in src(doc):
        if m := re.match(r"<!-- page (\d+) -->", ln):
            page = int(m[1]); continue
        if ln.strip().startswith("<!-- fig "):
            fig = True; continue
        if ln.strip() == "<!-- /fig -->":
            fig = False; continue
        if not fig:
            yield page, ln


def cleaning() -> dict:
    """DA-01 raw layout lines / split values; DA-06 continued cells written as paragraphs (verify C13 rules)."""
    out = collections.Counter()
    for doc in DOCS:
        pages = collections.defaultdict(list)
        for p, ln in body_lines(doc):
            pages[p].append(ln)
            if ln.startswith("|"):
                out[f"split_value:{doc}"] += sum(bool(SPLIT_CELL.fullmatch(NOTE.sub("", c).strip())) for c in lookup_v3.cells(ln))
            elif RAW_LAYOUT.search(ln):
                out[f"raw_layout:{doc}"] += 1
        for p, ls in pages.items():
            last = next((x for x in reversed(pages.get(p - 1, [])) if x.strip()), "")
            top = []
            for x in ls:
                if x.startswith(("|", "#")):
                    break
                top.append(x)
            if last.startswith("|") and len(top) < len(ls) and ls[len(top)].startswith("|"):
                out[f"continued_cell_paragraph:{doc}"] += sum(bool(x.strip() and CONT_TEXT.match(x.strip())) for x in top)
    return {k: v for k, v in sorted(out.items()) if v}


def outside_notes(doc: str, token: str, line_rx: str = "") -> int:
    """Lines of doc that print `token` outside [...] notes (and match line_rx)."""
    return sum(1 for _, ln in body_lines(doc) if token in NOTE.sub("", ln) and re.search(line_rx, ln))


def manual_errors() -> dict:
    """DA-02, DA-13, DA-12, DA-21 and the other explainable items: the uncorrected / unannotated text still served."""
    rows_0616 = [r for r in lookup_v3.build() if r["kind"] == "table" and "06-16" in r["key"] and r["doc_id"] in
                 ("dev-um-zh", "dev-um-en", "dev-com-zh", "dev-com-en") and not r["cont"]]
    return {
        "DA-02 dev-com-en 4061h/4A61h": outside_notes("dev-com-en", "4061h") + outside_notes("dev-com-en", "4A61h"),
        "DA-02 dev-com-en 01-30 RAM 3D1Ch": outside_notes("dev-com-en", "3D1Ch", r"01-30"),
        "DA-13 bvp-com-zh/en 4061h": outside_notes("bvp-com-zh", "4061h") + outside_notes("bvp-com-en", "4061h"),
        "ev-com-en 4061h (same misprint)": outside_notes("ev-com-en", "4061h"),
        "DA-12 lc1-com 參考 6.3/6.4": outside_notes("lc1-com", "參考 6.3") + outside_notes("lc1-com", "參考 6.4"),
        "ev-um 3F0Fhh": outside_notes("ev-um", "3F0Fhh"),
        "canopen-en unsigne16": outside_notes("canopen-en", "unsigne16"),
        "dev-com-en 錯誤! 找不到參照來源": outside_notes("dev-com-en", "錯誤!"),
        "DA-21 DEV 06-16 rows without [手冊不一致]": sum("[手冊不一致" not in " ".join(r["row"]) for r in rows_0616),
    }


def lookup_rows() -> dict:
    """DA-04 sub-header rows served as data and rows after them named from the top header; DA-07 repeated column names;
    DA-05 page-split fragments; DA-09 table notes missing from the rows; m1-um-en 061Ch."""
    recs = [r for r in lookup_v3.build() if r["kind"] == "table"]
    names = lambda r: r.get("names") or r["header"]
    sub = lambda row: bool(c := [x.strip() for x in row[1:] if x.strip()]) and all(SUBHEADER_CELL.fullmatch(x) for x in c)
    out = collections.Counter()
    for r in recs:
        out["DA-04 sub-header row served as a data row"] += sub(r["row"])
        n = [x for x in names(r) if x]
        out["DA-07 rows with a repeated column name"] += len(set(n)) < len(n)
    for a, b in zip(recs, recs[1:]):  # summary.py DA-05 rule, plus same table header
        out["DA-05 page-split fragment rows"] += (a["doc_id"] == b["doc_id"] and b["page"] == a["page"] + 1 and
                                                 a["key"] == b["key"] and not b["cont"] and a["header"] == b["header"] and
                                                 sum(not x.strip() for x in b["row"]) > sum(not x.strip() for x in a["row"]))
    # DA-04: walk the src tables; a data row after a sub-header row must carry the sub-header's names
    by_row = collections.defaultdict(list)
    for r in recs:
        by_row[(r["doc_id"], tuple(r["row"]))].append(r)
    for doc in DOCS:
        lines = src(doc)
        i, page = 0, 0
        while i < len(lines):
            if m := re.match(r"<!-- page (\d+) -->", lines[i]):
                page = int(m[1])
            if lines[i].startswith("|") and i + 1 < len(lines) and lookup_v3.SEP.match(lines[i + 1]):
                head, i, cur = lookup_v3.cells(lines[i]), i + 2, None
                here, pages = [], {page}
                while i < len(lines) and (lines[i].startswith("|") or lines[i].startswith("<!-- page")):
                    if m := re.match(r"<!-- page (\d+) -->", lines[i]):
                        page = int(m[1]); pages.add(page)
                    if lines[i].startswith("|"):
                        row = lookup_v3.cells(lines[i])
                        here.append(tuple(row))
                        if sub(row):
                            cur = row
                        elif cur:
                            for r in by_row.get((doc, tuple(row)), []):  # the sub-header's Bit names, else the header's
                                want = [s.strip() if BIT_NAME.fullmatch(s.strip()) else h for s, h in zip(cur[1:], head[1:])]
                                got = [re.sub(r" \(\d+\)$", "", x) for x in names(r)[1:]]  # DA-07 numbering aside
                                out["DA-04 rows after a sub-header named from the top header"] += got != want
                    i += 1
                k = i
                while k < len(lines) and not lines[k].strip():
                    k += 1
                if k < len(lines) and NOTE_LINE.match(lines[k].strip()):
                    note = lines[k].strip()
                    tab = {id(r): r for row in here for r in by_row.get((doc, row), [])  # this table's rows only
                           if set(r.get("pages") or [r["page"]]) & pages}.values()
                    out["DA-09 tables with a note line after them"] += 1
                    out["DA-09 rows missing the note after their table"] += sum(
                        1 for r in tab if not any(note[:20] in x for x in r.get("notes") or []))
                continue
            i += 1
    out["DA-01 m1-um-en rows keyed 061Ch"] = sum(1 for r in recs if r["doc_id"] == "m1-um-en" and "061Ch" in r["key"])
    out["DA-06 bvp-com-en 09-27 records holding both 'Bit0~3' and '15= ASYNC 1000ms'"] = sum(
        1 for r in recs if r["doc_id"] == "bvp-com-en" and "09-27" in r["key"]
        and "Bit0~3" in (t := " ".join(r["row"])) and "ASYNC 1000ms" in t)
    return dict(out)


def rendered() -> dict:
    """What the model reads: mvp4.block over every Lookup row and chunk (as context.py population())."""
    import mvp4
    import retrieve
    import scope
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    out = collections.Counter()
    for rid in mvp4.lookup_recs():
        c = mvp4.passage(rid, by_id)
        b = mvp4.block(1, c)
        out["lookup rows"] += 1
        out["DA-10 Lookup blocks with a bare [判讀] label"] += "[判讀]" in b
        out["FT-1 Lookup rows with the 欄名=值 line suppressed"] += rid in mvp4.no_pairs()
        if CIA402_CH.match(c.get("section_title") or "") and c["doc_id"].startswith("canopen"):
            lab = scope.label(c, chapter=True)
            out["DA-03 CiA 402 Lookup rows labelled with a series list"] += any(s in lab for s in SERIES)
    for c in by_id.values():
        b = mvp4.block(1, c)
        out["chunks"] += 1
        out["DA-10 chunk blocks with a bare [判讀] label"] += "[判讀]" in b
        sp = c.get("section_path") or [""]
        if c["doc_id"].startswith("canopen") and (CIA402_CH.match(sp[0]) or (len(sp) > 1 and CIA402_CH.match(sp[1]))):
            lab = scope.label(c)
            out["DA-03 CiA 402 chunks labelled with a series list"] += any(s in lab for s in SERIES)
            out["DA-03 CiA 402 chunks"] += 1
    m1 = [c for c in by_id.values() if c["doc_id"] == "m1-um-en" and 7 in range(c["pages"][0], c["pages"][-1] + 1)]
    out["DA-10 m1-um-en p7 '83.0' under a guessed name"] = sum(
        1 for c in m1 for ln in c["text"].split("\n") if "83.0" in ln and "[判讀]" in ln)
    return dict(out)


if __name__ == "__main__":
    print(json.dumps({"cleaning": cleaning(), "manual_errors": manual_errors(), "lookup": lookup_rows(),
                      "rendered": rendered()}, ensure_ascii=False, indent=1))
