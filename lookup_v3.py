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
RANGE = re.compile(r"(\d{2})-(\d{2})\s*(?:~|～|-)\s*(?:<br>)?\s*(\d{2})-(\d{2})")
HEX_RANGE = re.compile(r"\b([0-9A-Fa-f]{4})h\s*(?:~|～)\s*(?:<br>)?\s*([0-9A-Fa-f]{4})h")


def keys(cell: str) -> list[str]:
    """Normalized identifiers in one cell: 06-01, 1400h (0x1400 -> 1400h, 0x3 -> 0x3); a range 03-01 ~ 03-04 expands."""
    out, cell = [], re.sub(r"\[(?:手冊|中英版|待確認|原印 |截圖印 |依新版規格書 )[^\]]*\]", "", cell)  # cleaner notes are not keys
    for m in RANGE.finditer(cell):
        a, b, c, d = map(int, m.groups())
        if a == c and b < d <= b + 64:
            out += [f"{a:02d}-{x:02d}" for x in range(b, d + 1)]
    for m in HEX_RANGE.finditer(cell):
        a, b = int(m.group(1), 16), int(m.group(2), 16)
        if a < b <= a + 64:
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
    return not re.sub(r"[\s~～()（）/,、*-]", "", rest)


def cells(line: str) -> list[str]:
    return [c.strip() for c in CELL.split(line.strip())[1:-1]]


def records(doc: str) -> list[dict]:
    lines = (SRC / f"{doc}.md").read_text("utf-8").split("\n")
    page, heading, out = 0, "", []
    i = 0
    while i < len(lines):
        ln = lines[i]
        if m := re.match(r"<!-- page (\d+) -->", ln):
            page = int(m.group(1))
        elif ln.startswith("#"):
            heading = ln.lstrip("#").strip()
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
            kcols = [0] + [j for j, h in enumerate(head) if j and any(w in h for w in KEY_HEAD)]
            i += 2
            last: list[str] = []
            while i < len(lines) and (lines[i].startswith("|") or lines[i].startswith("<!-- page")):
                if m := re.match(r"<!-- page (\d+) -->", lines[i]):
                    page = int(m.group(1)); i += 1; continue
                row = cells(lines[i])
                k = list(dict.fromkeys(x for j in kcols if j < len(row) and (j == 0 or bare(row[j])) for x in keys(row[j])))
                cont = not row or not row[0].strip("* ")  # merged key cell: the row belongs to the key above
                if k or (cont and last):
                    out.append({"key": k or last, "doc_id": doc, "page": page, "section": heading, "header": head,
                                "row": row, "cont": not k, "kind": "table"})
                    last = k or last
                else:
                    last = []
                i += 1
            continue
        i += 1
    return out


def build() -> list[dict]:
    docs = json.loads((ROOT / "corpus_v3" / "docs.json").read_text("utf-8"))["docs"]
    recs = [r for f in sorted(SRC.glob("*.md")) for r in records(f.stem)]
    for n, r in enumerate(recs):
        r["id"], r["product"] = f"L{n:05d}", docs[r["doc_id"]]["product_id"]
    return recs


def load() -> list[dict]:
    if not OUT.exists():
        return build()
    return [json.loads(x) for x in OUT.read_text("utf-8").splitlines()]


def lookup(question: str, recs: list[dict], products: set[str] | None = None) -> list[dict]:
    """Rows whose key the question names (only from `products` when given), in corpus order."""
    want = set(keys(question))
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
