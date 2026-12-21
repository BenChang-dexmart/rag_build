"""Fix round, item 丁, and operator 2026-12-21 (both values are given): items printed with different values on different
pages of one manual or in two manuals of one series.

  python -m eval.fixround.conflicts candidates OUT.jsonl    the list two readers check against the PDF pages
  python -m eval.fixround.conflicts check [FILE]            every value of corpus_v3/page_conflicts.json is on its page

A row, here and in the "conflicts" list of corpus_v3/page_conflicts.json (so a confirmed row is copied over as it is):
  {"doc_id", "parameter", "field": "設定範圍" | "預設值", "values": [{"page", "value"}, ...]}
A value from another manual of the series names it ("doc_id" beside "page"). A specification item without a parameter
number has the series as "parameter" and its name as "field" (mvp4.CONFLICT_FIELD); its value is the text as the page
prints it, before any correction of the corpus.
Where the print alone does not tell the difference:
  "about" (entry)  a regular expression the claim must hold, in place of a number of the value;
  "shown" (value)  what the notice gives instead of the print: a string is still a print (put together from the cells of
                   the row), {"zh", "en"} says it in our words; values with the same "shown" are one value;
  "notice" (entry) the whole sentence, {"zh", "en"}; with "keep": true the reply's cap does not leave it out;
  "adopt" (entry)  the shown (zh) or printed value the operator confirmed; the notice says to use it and
                   names the pages that print the other one;
  "quiet" (value)  the page counts as a place that says it, but the notice of another page does not name it.
The entries within one manual were confirmed by two readers on the PDF pages; those across manuals and the
specification items by one reader (docs/briefs/2026-12-21/both-values.md).
Columns are found by their header alone. A range that is only written inside a description cell is not read, and neither
is a row whose number cell is empty (the second row of a merged cell)."""
import argparse
import json
import re
from pathlib import Path

import lookup_v3
import mvp4
import mvp_index
import retrieve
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


def on_page(entry: dict, v: dict) -> bool:
    """The value is printed on its page: in the parameter's column, or anywhere for a specification item."""
    doc = v.get("doc_id", entry["doc_id"])
    if mvp4.is_parameter(entry) and entry["field"] in FIELDS and "shown" not in v:
        return same(v["value"]) in map(same, printed(doc).get((entry["parameter"], entry["field"]), {}).get(v["page"], []))
    return any(same(v["value"]) in same(retrieve.printed_reading(raw)) for p, _, raw in mvp4.src_lines(doc)
               if p == v["page"] and (not mvp4.is_parameter(entry) or "shown" in v or entry["parameter"] in lookup_v3.keys(raw)))


def wrong(rows: list[dict]) -> list[str]:
    """What keeps a row from being used: a value that is not printed on its page, or no two pages that differ."""
    out = []
    for r in rows:
        name = f"{r['doc_id']} {r['parameter']} {r['field']}"
        out += [f"{name}: not printed on page {v['page']}" + (f" of {v['doc_id']}" if "doc_id" in v else "")
                for v in r["values"] if not on_page(r, v)]
        if (len({(v.get("doc_id"), v["page"]) for v in r["values"]}) < 2
                or len({mvp4.conflict_value(r, v) for v in r["values"]}) < 2):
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
