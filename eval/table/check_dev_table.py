#!/usr/bin/env python3
"""Check eval/table/dev_table.jsonl. Exit 1 on any error; prints tallies.

usage: python3 eval/table/check_dev_table.py [FILE]

Copied from eval/proto/check_dev_proto.py, then extended for table cells:
- every gold quote and the distractor quote is verbatim on its page (same normalisation as eval/check_mvp_questions.py)
- ids dt-NNN unique and consecutive; lang matches CJK presence; page within the manual; required keys
- answer_ref / distractor_ref: the row is re-found in the md table, its header is verbatim on the header page,
  `column` is one of the header cells, and the cell under that column holds answer_value / distractor_value
- answer table has >= 3 columns; answer_value != distractor_value
- PASS: answer_value is in `expected`, distractor_value is not (token match, case-insensitive)
- no-default items (column null): the header has no default column and `expected` says the manual does not list one
- CLARIFY: both answer_value and distractor_value are in `expected`, gold has both cells
- counts: 40 items, category quotas, 3 no-default, zh 24 / en 16, >= 2 per product family, canopen <= 6
"""
import json, re, sys, collections
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
from check_mvp_questions import DOCS, ROOT, page, ws  # noqa: E402
import tablelib as T  # noqa: E402

CJK = re.compile(r"[㐀-鿿豈-﫿]")
KEYS = {"id", "question", "lang", "type", "products", "category", "table", "column", "answer_value", "distractor_value",
        "distractor_column", "gold", "distractor", "answer_ref", "distractor_ref", "expected", "expected_gate", "notes"}
QUOTA = {"default": 10, "eep_ram": 6, "m1_m2": 6, "interface": 4, "spec_multi": 8, "pin": 6}
DEFAULT_COLS = {"預設", "預設值", "預設功能", "初始值", "default", "def."}
NONE_SAID = re.compile(r"未列|沒有寫|does not list|not list", re.I)
_REG = json.loads((ROOT / "product_registry.json").read_text(encoding="utf-8"))["products"]


def has(text, value):  # value occurs in text as a token (not inside a longer number/word), case-insensitive
    v = re.escape(ws(value)); t = ws(text)
    return re.search(rf"(?<![0-9A-Za-z.]){v}(?![0-9A-Za-z])", t, re.I) is not None


def verbatim(err, rid, g, what):
    d, p, q = g["doc_id"], g["page"], g["quote"]
    if d not in DOCS or not 1 <= p <= DOCS[d]["pages"]: err.append((rid, f"BAD_PAGE {what} {d} {p}")); return
    if ws(q) not in page(d, p): err.append((rid, f"NOT_VERBATIM {what} {d} p{p}"))


def cell_check(err, rid, ref, value, what):
    try:
        t, r = T.find(ref["doc_id"], ref["page"], ref["rowkey"])
    except ValueError as e:
        err.append((rid, f"ROW_NOT_FOUND {what} {e}")); return None
    if ws(t["header"]) != ref["header"] or t["page"] != ref["header_page"]: err.append((rid, f"HEADER_MISMATCH {what}"))
    if ws(t["header"]) not in page(ref["doc_id"], t["page"]): err.append((rid, f"HEADER_NOT_VERBATIM {what}"))
    if ref["column"] is None: return t
    try:
        k = T.colidx(t, ref["column"])[0]
    except ValueError:
        err.append((rid, f"COLUMN_NOT_IN_HEADER {what} {ref['column']!r}")); return t
    if value is None or ws(value) not in ws(r[2][k]): err.append((rid, f"VALUE_NOT_IN_CELL {what} {value!r} vs {r[2][k]!r}"))
    return t


def main(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    err = []
    for i, r in enumerate(rows, 1):
        rid = r.get("id")
        if rid != f"dt-{i:03d}": err.append((rid, "BAD_ID"))
        if not KEYS <= set(r): err.append((rid, f"MISSING {sorted(KEYS - set(r))}")); continue
        if bool(CJK.search(r["question"])) != (r["lang"] == "zh"): err.append((rid, "LANG_MISMATCH"))
        if r["type"] != "fact" or r["category"] not in QUOTA: err.append((rid, "BAD_TYPE_OR_CATEGORY"))
        for g in r["gold"]: verbatim(err, rid, g, "gold")
        verbatim(err, rid, r["distractor"], "distractor")
        a, d = r["answer_ref"], r["distractor_ref"]
        if (a["doc_id"], a["page"]) != (r["gold"][0]["doc_id"], r["gold"][0]["page"]): err.append((rid, "GOLD0_NOT_ANSWER_ROW"))
        if a["column"] != r["column"] or d["column"] != r["distractor_column"]: err.append((rid, "REF_COLUMN_MISMATCH"))
        t = cell_check(err, rid, a, r["answer_value"], "answer")
        cell_check(err, rid, d, r["distractor_value"], "distractor")
        if t is not None and len(t["cols"]) < 3: err.append((rid, "TABLE_UNDER_3_COLUMNS"))
        if r["distractor_value"] is None or r["distractor_value"] == r["answer_value"]: err.append((rid, "DISTRACTOR_SAME_OR_EMPTY"))
        exp, gate = r["expected"], r["expected_gate"]
        if r["column"] is None:  # the table has no default column: the answer is "the manual does not list one"
            if t is not None and any(" ".join(c.replace("<br>", " ").split()).lower() in DEFAULT_COLS for c in t["cols"]):
                err.append((rid, "NO_DEFAULT_BUT_TABLE_HAS_DEFAULT_COLUMN"))
            if not NONE_SAID.search(exp) or gate != "PASS" or r["category"] != "default": err.append((rid, "NO_DEFAULT_SHAPE"))
            if has(exp, r["distractor_value"]): err.append((rid, "DISTRACTOR_IN_EXPECTED"))
        elif gate == "PASS":
            if not has(exp, r["answer_value"]): err.append((rid, "ANSWER_NOT_IN_EXPECTED"))
            if has(exp, r["distractor_value"]): err.append((rid, "DISTRACTOR_IN_EXPECTED"))
        elif gate == "CLARIFY":
            if not (has(exp, r["answer_value"]) and has(exp, r["distractor_value"])): err.append((rid, "CLARIFY_EXPECTED_MISSING_A_VARIANT"))
            if (d["doc_id"], d["page"], r["distractor"]["quote"]) not in {(g["doc_id"], g["page"], g["quote"]) for g in r["gold"]}:
                err.append((rid, "CLARIFY_GOLD_MISSING_VARIANT"))
            if not r["products"]: err.append((rid, "CLARIFY_WITHOUT_PRODUCT"))
        else:
            err.append((rid, "BAD_GATE"))
    fam = collections.Counter(DOCS[r["answer_ref"]["doc_id"]]["product_id"] for r in rows)
    cat = collections.Counter(r["category"] for r in rows)
    tally = {
        "rows": len(rows), "by_gate": dict(collections.Counter(r["expected_gate"] for r in rows)),
        "by_category": dict(cat), "no_default": sum(r["column"] is None for r in rows),
        "zh": sum(r["lang"] == "zh" for r in rows), "en": sum(r["lang"] == "en" for r in rows),
        "with_product": sum(bool(r["products"]) for r in rows), "without_product": sum(not r["products"] for r in rows),
        "family_of_answer_doc": dict(sorted(fam.items())),
        "products_not_in_registry": sorted({p for r in rows for p in r["products"]
                                            if not any(p.lower() == a.lower() for v in _REG.values() for a in v["aliases"])}),
        "gold_quotes": sum(len(r["gold"]) for r in rows), "answer_docs": len({r["answer_ref"]["doc_id"] for r in rows}),
    }
    if len(rows) != 40: err.append(("-", f"COUNT {len(rows)} != 40"))
    if dict(cat) != QUOTA: err.append(("-", f"QUOTA {dict(cat)}"))
    if tally["no_default"] != 3: err.append(("-", "NO_DEFAULT_COUNT"))
    if (tally["zh"], tally["en"]) != (24, 16): err.append(("-", "LANG_COUNT"))
    for f in {v["product_id"] for v in DOCS.values()}:
        if fam[f] < 2: err.append(("-", f"FAMILY_UNDER_2 {f} {fam[f]}"))
    if fam["canopen"] > 6: err.append(("-", "CANOPEN_OVER_6"))
    print(json.dumps(tally, ensure_ascii=False))
    for e in err: print("ERROR", *e)
    print("OK" if not err else f"{len(err)} errors")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else HERE / "dev_table.jsonl"))
