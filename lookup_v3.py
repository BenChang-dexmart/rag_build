"""Lookup-2: exact lookup over the identifier-keyed tables of the 27 firmware manuals (corpus_v3/src).

Every pipe-table row whose key cell holds a parameter number (06-01), a hex address (1400h, 0x1400) or a code
(0x3) becomes one record. No LLM, no ranking. A question that names an identifier gets the rows with that key.

  python3 lookup_v3.py --build            -> index/lookup_v3.jsonl (gitignored, deterministic)
  python3 lookup_v3.py --show 06-01       records for one key
  python3 lookup_v3.py --eval FILE...     identifier questions: does lookup return a row on a gold evidence page
  python3 lookup_v3.py --xlsx OUT.xlsx    the table for people (one sheet, one row per record)
  python3 lookup_v3.py                    self-check
"""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "corpus_v3" / "src"
OUT = ROOT / "index" / "lookup_v3.jsonl"
SEP = re.compile(r"^\|[\s:\-|]+\|\s*$")
CELL = re.compile(r"(?<!\\)\|")
# key-column headers; a header cell holding one of these words marks a key column (the first column always is one)
KEY_HEAD = ("ID", "Index", "Object", "寄存器", "Register", "暫存器", "位址", "參數", "Error code", "CAN-ID", "No.", "EEP", "RAM")
PARAM = r"(?<![0-9.\-])(\d{2})-(\d{2})(?![0-9])"
HEX = r"(?<![0-9A-Za-z])(?:0x([0-9A-Fa-f]{1,4})(?![0-9A-Za-z])|(?=[0-9A-Fa-f]{0,3}[0-9])([0-9A-Fa-f]{3,4})[hH](?![0-9A-Za-z]))"
TOKEN = re.compile(PARAM + "|" + HEX)
GAP = r"(?:\s|<br>)*"  # a cell breaks its line on either side of the sign
RANGE = re.compile(rf"(?<![0-9.\-])(\d{{2}})-(\d{{2}}){GAP}(~|～|-|\bto\b){GAP}(\d{{2}})-(\d{{2}})(?![0-9])")
HEX_RANGE = re.compile(rf"\b([0-9A-Fa-f]{{4}})[hH]{GAP}(~|～|\bto\b){GAP}([0-9A-Fa-f]{{4}})[hH]")


def keys(cell: str, to: bool = True) -> list[str]:
    """Normalized identifiers in one cell: 06-01, 1400h (0x1400 -> 1400h, 0x3 -> 0x3); a range 03-01 ~ 03-04 expands, and
    03-01 to 03-04 unless `to` is off (a question: the rows of its two ends, as before)."""
    out, cell = [], re.sub(r"\[(?:手冊|中英版|待確認|原印 |截圖印 |依新版規格書 )[^\]]*\]", "", cell)  # cleaner notes are not keys
    for m in RANGE.finditer(cell):
        a, b, c, d = (int(m[i]) for i in (1, 2, 4, 5))
        if a == c and b < d <= b + 64 and (to or m[3] != "to"):
            out += [f"{a:02d}-{x:02d}" for x in range(b, d + 1)]
    for m in HEX_RANGE.finditer(cell):
        a, b = int(m.group(1), 16), int(m.group(3), 16)
        if a < b <= a + 64 and (to or m[2] != "to"):
            out += [f"{x:04X}h" for x in range(a, b + 1)]
    for m in TOKEN.finditer(cell):
        if m.group(1):
            out.append(f"{m.group(1)}-{m.group(2)}")
        elif m.group(3):  # 0x form: a 4-digit one is an address, a short one is a code (MIT error 0x3)
            h = m.group(3).upper()
            out.append(f"{h}h" if len(h) == 4 else f"0x{h.lstrip('0') or '0'}")
        else:
            out.append(f"{m.group(4).upper().zfill(4)}h")
    return list(dict.fromkeys(out))


def bare(cell: str) -> bool:
    """A later key column counts only when its cell is identifiers alone, not a sentence that mentions one."""
    rest = TOKEN.sub("", re.sub(r"\[(?:手冊|中英版|待確認|原印 |截圖印 |依新版規格書 )[^\]]*\]|<br>", " ", cell))
    return not re.sub(r"\bto\b|[\s~～()（）/,、*-]", "", rest)


def cells(line: str) -> list[str]:
    return [c.strip() for c in CELL.split(line.strip())[1:-1]]


SUBHEAD_CELL = re.compile(r"bit\s*\d+|upper|lower|上位|下位", re.I)  # second header row words (= mvp4.SUBHEADER_CELL)
BIT_NAME = re.compile(r"bit\s*\d+", re.I)
NOTE_LINE = re.compile(r"^(?:\*|※|註|備註|note\b|notes\b|單位|units?\b|\(註|\[註)", re.I)  # a table note line


def subheader(row: list[str]) -> bool:
    """Data-Fix-1 DA-04: a row whose cells past the key are all Bit n / Upper / Lower / 上位 / 下位 is the second row of a
    two-row header (`| 1400h | Lower | Bit 7 | … | Bit 0 |`), not data."""
    rest = [c.strip() for c in row[1:] if c.strip()]
    return bool(rest) and all(SUBHEAD_CELL.fullmatch(c) for c in rest)


def numbered(names: list[str]) -> list[str]:
    """Data-Fix-1 DA-07: a repeated column name gets its position among the columns of that name (Data (1) … Data (8))."""
    n = collections.Counter(x for x in names if x)
    seen: collections.Counter = collections.Counter()
    out = []
    for x in names:
        if x and n[x] > 1:
            seen[x] += 1
            x = f"{x} ({seen[x]})"
        out.append(x)
    return out


def row_keys(head: list[str], row: list[str]) -> list[str]:
    """The identifiers of a row's key cells: the first column, and a later key column whose cell is identifiers alone."""
    kcols = [0] + [j for j, h in enumerate(head) if j and any(w in h for w in KEY_HEAD)]
    return list(dict.fromkeys(x for j in kcols if j < len(row) and (j == 0 or bare(row[j])) for x in keys(row[j])))


def names_itself(key: str, row: dict) -> bool:
    """The row prints the key, not only a range that holds it (1000h to 1029h for 1017h)."""
    ends = keys(RANGE.sub(r"\1-\2 \4-\5", HEX_RANGE.sub(r"\1h \3h", " ".join(row["row"]))))
    return row["cont"] or key in ends


def records(doc: str) -> list[dict]:
    """Every identifier-keyed row of one manual, in file order. `header` is the table header as printed; `names` (only
    when it differs) are the column names a row's cells pair with: a sub-header row's Bit names (DA-04), repeated names
    numbered (DA-07); `subhead` is the printed sub-header row the Bit names come from. Sub-header rows are kept with
    `drop` (build numbers then removes them); a row with an empty key cell that opens a table right after a page break
    continues the last row of the table before it (`carry`, merged by build); note lines right under a table (*, ※, 註, Note) go to every row of that table as `notes` (DA-09)."""
    lines = (SRC / f"{doc}.md").read_text("utf-8").split("\n")
    page, heading, out = 0, "", []
    carry, gap_clean = None, False  # last record of the previous table; only blank lines / page markers since it
    i = 0
    while i < len(lines):
        ln = lines[i]
        if m := re.match(r"<!-- page (\d+) -->", ln):
            page = int(m.group(1))
        elif ln.startswith("#"):
            heading, gap_clean = ln.lstrip("#").strip(), False
            if hk := keys(heading):  # a section about one object (6040h - Controlword): its text is the record
                body, j = [], i + 1
                while j < len(lines) and not lines[j].startswith("#"):
                    if lines[j].strip() and not lines[j].startswith("<!--"):
                        body.append(lines[j].strip())
                    j += 1
                out.append({"key": hk, "doc_id": doc, "page": page, "section": heading, "header": [heading],
                            "row": [" ".join(body)], "cont": False, "kind": "section"})
        elif ln.startswith("|") and i + 1 < len(lines) and SEP.match(lines[i + 1]):
            head = cells(ln)
            names = numbered(head)
            i += 2
            prev = carry if gap_clean and carry and len(carry["row"]) == len(head) else None
            last: list[str] = prev["key"] if prev else []
            first, table, subrow = True, [], None
            while i < len(lines) and (lines[i].startswith("|") or lines[i].startswith("<!-- page")):
                if m := re.match(r"<!-- page (\d+) -->", lines[i]):
                    page = int(m.group(1)); i += 1; continue
                row = cells(lines[i])
                i += 1
                k = row_keys(head, row)
                cont = not row or not row[0].strip("* ")  # merged key cell: the row belongs to the key above
                sub = subheader(row)
                if sub:  # the Bit names of the rows that follow it
                    subrow = row
                    names = numbered([c.strip() if j and BIT_NAME.fullmatch(c.strip()) else head[j]
                                      for j, c in enumerate(row[:len(head)])] + head[len(row):])
                if first and prev and not k and not any(row):  # an empty row opening the page carries nothing
                    first = False
                    continue
                if k or (cont and last):
                    r = {"key": k or last, "doc_id": doc, "page": page, "section": heading, "header": head,
                         "row": row, "cont": not k, "kind": "table"}
                    if sub:
                        r["drop"] = True  # numbered, then removed by build (its record number stays taken)
                    elif names != head:
                        r["names"] = names
                        if subrow:  # the printed sub-header row the names come from (shown above the row)
                            r["subhead"] = subrow
                    if first and prev and not k and not sub:
                        r["carry"] = True
                    table.append(r)
                    last = k or last
                else:
                    last = []
                first = False
            j, notes = i, []
            while j < len(lines) and not lines[j].strip():
                j += 1
            while j < len(lines) and lines[j].strip() and NOTE_LINE.match(lines[j].strip()):
                notes.append(lines[j].strip()); j += 1
            for r in table:
                if notes:
                    r["notes"], r["note_page"] = notes, page
            out += table
            kept = [r for r in table if not r.get("drop")]
            carry, gap_clean = (kept[-1] if kept else None), True
            continue
        elif ln.strip():
            gap_clean = False
        i += 1
    return out


def _cell(a: str, b: str) -> str:
    """One cell of a row continued on the next page: the continuation's text appended (repeats are not doubled)."""
    if not b or b == a or b in a:
        return a
    if not a or a in b:
        return b
    return f"{a}<br>{b}"


DESC_HEAD = re.compile(r"description|remarks?|描述|說明|備註", re.I)


def _desc_only(a: dict, b: dict) -> bool:
    """b repeats every cell of a (the cleaner copied the merged cells onto the next page) except one description cell,
    which continues the text. Rows that differ in any other cell (a Sub-Index, a value) are different rows."""
    diff = [j for j, (x, y) in enumerate(zip(a["row"], b["row"])) if x != y]
    return len(diff) == 1 and bool(DESC_HEAD.search(a["header"][diff[0]]))


def merge(recs: list[dict]) -> list[dict]:
    """Data-Fix-1 DA-05/DA-06: a table row that continues on the next page is one record. Row b joins the row before it
    (a) when both are table rows of one manual with as many cells, b is on the page after a's last page, and b is either
    a carry row (empty key cell opening the next page's table) or repeats a's key and header with more empty cells than
    a (the cleaner rewrote the key on the fragment) or every cell but one description cell (_desc_only). a keeps its
    id and page; `pages` spans both, `merged` lists b, `parts` keeps each page's printed row (a quote checked against
    one page uses a part)."""
    out: list[dict] = []
    for r in recs:
        a = out[-1] if out else None
        if (a and a["kind"] == r["kind"] == "table" and a["doc_id"] == r["doc_id"] and len(a["row"]) == len(r["row"])
                and r["page"] == a.get("pages", [a["page"]])[-1] + 1
                and (r.get("carry") or (a["key"] == r["key"] and a["header"] == r["header"] and not r["cont"]
                                        and (sum(not x.strip() for x in r["row"]) > sum(not x.strip() for x in a["row"])
                                             or _desc_only(a, r))))):
            a.setdefault("parts", [{"page": a["page"], "row": a["row"]}]).append({"page": r["page"], "row": r["row"]})
            a["row"] = [_cell(x, y) for x, y in zip(a["row"], r["row"])]
            a["pages"] = [a["page"], r["page"]]
            a["merged"] = a.get("merged", []) + [r.get("id", "carry")]
            if r.get("notes"):
                a["notes"], a["note_page"] = r["notes"], r["note_page"]
            continue
        out.append(r)
    for r in out:
        r.pop("carry", None)
    return out


def build() -> list[dict]:
    """All records, numbered L00000… in corpus order as before Data-Fix-1 (a sub-header row keeps its number, a carry
    row takes none), then sub-header rows dropped and page-split rows merged: every other row keeps its id."""
    docs = json.loads((ROOT / "corpus_v3" / "docs.json").read_text("utf-8"))["docs"]
    recs = [r for f in sorted(SRC.glob("*.md")) for r in records(f.stem)]
    n = 0
    for r in recs:
        if not r.get("carry"):
            r["id"] = f"L{n:05d}"
            n += 1
        r["product"] = docs[r["doc_id"]]["product_id"]
    return merge([r for r in recs if not r.get("drop")])


def load() -> list[dict]:
    if not OUT.exists():
        return build()
    return rekey([json.loads(x) for x in OUT.read_text("utf-8").splitlines()])


def rekey(recs: list[dict]) -> list[dict]:
    """The keys keys() reads now, on a table stored before a change to it: what build() would store. A row under a
    merged key cell has the key of the row above it."""
    last: list[str] = []
    for r in recs:
        if r["kind"] == "section":
            r["key"] = keys(r["section"])
        elif not r["cont"]:
            r["key"] = row_keys(r["header"], r.get("parts", [r])[0]["row"])
        elif last:
            r["key"] = last
        last = r["key"]
    return recs


def lookup(question: str, recs: list[dict], products: set[str] | None = None) -> list[dict]:
    """Rows whose key the question names (only from `products` when given), in corpus order."""
    import asked
    want = set(asked.keys(question))
    return [r for r in recs if want & set(r["key"]) and (not products or r["product"] in products)]


def evaluate(files: list[str]) -> None:
    recs, n, hit, miss = load(), 0, 0, []
    for f in files:
        for q in map(json.loads, Path(f).read_text("utf-8").splitlines()):
            if not keys(q["question"]):
                continue
            n += 1
            got = {(r["doc_id"], r["page"]) for r in lookup(q["question"], recs, {q["product"]} if q.get("product") else None)}
            gold = {(e["doc_id"], e["page"]) for e in q.get("evidence") or []}
            (hit := hit + 1) if got & gold else miss.append((q["id"], len(got)))
    print(f"identifier questions {n}, lookup row on a gold page {hit}, missed {len(miss)}: {miss}")


def xlsx(path: str) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook(); ws = wb.active; ws.title = "lookup"
    ws.append(["id", "key", "doc_id", "page", "section", "header", "row", "cont"])
    for r in load():
        ws.append([r["id"], " ".join(r["key"]), r["doc_id"], r["page"], r["section"], " | ".join(r["header"]),
                   " | ".join(r["row"]), "yes" if r["cont"] else ""])
    for row in ws.iter_rows():
        for c in row:
            c.font = Font(name="Arial", bold=c.row == 1)
    ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
    wb.save(path)


def demo() -> None:
    assert keys("06-01") == ["06-01"] and keys("0x1400 與 1400h") == ["1400h"] and keys("0x3") == ["0x3"]
    assert keys("01-01<br>(0100h)") == ["01-01", "0100h"] and keys("03-01 ~ 03-04")[:4] == ["03-01", "03-02", "03-03", "03-04"]
    assert keys("4008h[中英版不一致：zh = 04-05]") == ["4008h"] and keys("0408h ~ 040Bh") == ["0408h", "0409h", "040Ah", "040Bh"]
    assert keys("What does each parameter mean") == [] and keys("MIT 錯誤 0x03") == ["0x3"]
    assert keys("1.2-3 版 2026-11-03") == [] and keys("123456h") == []
    recs = build()
    r = [x for x in lookup("DEV 參數 01-01 是什麼", recs, {"dev"}) if x["doc_id"] == "dev-um-zh"]
    assert r and "0100h" in r[0]["key"] and "3D00h" in r[0]["key"], r[:1]
    assert any(x["doc_id"] == "omx-mit" for x in lookup("MIT 錯誤 0x3", recs))
    assert len(lookup("01-11", recs, {"lc1"})) == 1  # status-table rows that only mention 01-11 are not keyed by it
    assert keys("0400h[依新版規格書 p2：0404h]") == ["0400h"] and keys("4000h[截圖印 4FFFh]") == ["4000h"]
    assert keys("4003h[原印 4004h，依中文版 p19 修正]") == ["4003h"] and bare("4003h[原印 4004h，依 p19 修正]")  # 2026-11-23
    assert bare("0408h ~ 040Bh") and bare("4008h[中英版不一致：x]") and not bare("速度或 Duty 模式(01-11=0)")
    assert any(x["doc_id"] == "ev-um" for x in lookup("4001h", recs, {"ev"}))
    assert any(x["doc_id"] == "m1-um-en" for x in lookup("0305h", recs, {"m1"}))
    assert any("Fault reaction active" in x["row"][0] for x in lookup("6041h", recs, {"cia402"}) if x["kind"] == "section")
    assert any(x["kind"] == "section" for x in lookup("6040h 是什麼", recs, {"cia402"}))
    print("lookup_v3 demo ok", len(recs), "records")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        demo()
    elif a[0] == "--build":
        recs = build(); OUT.parent.mkdir(exist_ok=True)
        OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), "utf-8")
        print(len(recs), "records ->", OUT)
    elif a[0] == "--show":
        for r in lookup(a[1], load()):
            print(r["id"], r["doc_id"], f"p{r['page']}", " | ".join(r["row"])[:160])
    elif a[0] == "--eval":
        evaluate(a[1:])
    elif a[0] == "--xlsx":
        xlsx(a[1])
