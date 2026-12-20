"""Fix round, item 丁: parameters whose setting range or default is printed differently on different pages of one manual.

  python -m eval.fixround.conflicts candidates OUT.jsonl    the list two readers check against the PDF pages
  python -m eval.fixround.conflicts check [FILE]            every value of corpus_v3/page_conflicts.json is on its page

A row, here and in the "conflicts" list of corpus_v3/page_conflicts.json (so a confirmed row is copied over as it is):
  {"doc_id", "parameter", "field": "設定範圍" | "預設值", "values": [{"page", "value"}, ...]}
Columns are found by their header alone. A range that is only written inside a description cell is not read, and neither
is a row whose number cell is empty (the second row of a merged cell)."""
import argparse
import json
import re
from pathlib import Path

import lookup_v3
import mvp_index
from mvp4 import same_print as same

ROOT = Path(__file__).resolve().parents[2]
FIELDS = {"設定範圍": {"設定範圍", "範圍", "range", "setting range", "scope"}, "預設值": {"初始值", "預設", "預設值", "default", "def."}}
PARAMETER = re.compile(r"\d\d-\d\d")


def field(header: str) -> str | None:
    name = re.sub(r"\s*\[(?:單位|unit)\]$", "", mvp_index.ws(header).casefold())
    return next((f for f, names in FIELDS.items() if name in names), None)


def printed(doc: str) -> dict:
    """{(parameter, field): {page: [value, ...]}} of one manual, in printed order."""
    out: dict = {}
    for r in lookup_v3.records(doc):
        if r["kind"] != "table" or r["cont"] or r.get("drop"):
            continue
        for head, cell in zip(r["header"], r["row"]):
            if (f := field(head)) and mvp_index.ws(cell).strip("- "):
                for key in filter(PARAMETER.fullmatch, r["key"]):
                    values = out.setdefault((key, f), {}).setdefault(r["page"], [])
                    if same(cell) not in map(same, values):
                        values.append(cell)
    return out


def candidates() -> list[dict]:
    out = []
    for path in sorted(lookup_v3.SRC.glob("*.md")):
        for (key, f), pages in sorted(printed(path.stem).items()):
            if len({frozenset(map(same, v)) for v in pages.values()}) > 1:
                out.append({"doc_id": path.stem, "parameter": key, "field": f,
                            "values": [{"page": p, "value": v} for p, vs in sorted(pages.items()) for v in vs]})
    return out


def wrong(rows: list[dict]) -> list[str]:
    """What keeps a row from being used: a value that is not printed on its page, or no two pages that differ."""
    out = []
    for r in rows:
        pages = printed(r["doc_id"]).get((r["parameter"], r["field"]), {})
        name = f"{r['doc_id']} {r['parameter']} {r['field']}"
        out += [f"{name}: not printed on page {v['page']}" for v in r["values"]
                if same(v["value"]) not in map(same, pages.get(v["page"], []))]
        if len({v["page"] for v in r["values"]}) < 2 or len({same(v["value"]) for v in r["values"]}) < 2:
            out.append(f"{name}: needs two pages with different values")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("candidates").add_argument("out", type=Path)
    sub.add_parser("check").add_argument("file", type=Path, nargs="?", default=ROOT / "corpus_v3/page_conflicts.json")
    a = ap.parse_args()
    if a.cmd == "check":
        problems = wrong(json.loads(a.file.read_text("utf-8"))["conflicts"])
        raise SystemExit("\n".join(problems) or 0)
    rows = candidates()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    print(len(rows), "candidates")


if __name__ == "__main__":
    main()
