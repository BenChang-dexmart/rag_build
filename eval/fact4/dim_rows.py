#!/usr/bin/env python3
"""Canonical Fact-4 count: two-column dimension tables, data rows only.

Source tables must be inside fig blocks. Index tables are counted as stored,
including any repeated headers; no deduplication or index writes occur.
An unlabelled row has a whitespace-only first cell. Row indices are one-based
within a figure, continuing across tables if a figure has more than one.
Index pages are inclusive chunk ranges: `page_ranges` counts distinct ranges,
while `pages` counts their union of concrete (document, page) pairs. Neither
endpoint alone gives the exact location of a table in a multi-page chunk.
"""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "corpus_v3/src"
CHUNKS = ROOT / "index_mvp3/chunks.jsonl"
FIG_OPEN = re.compile(r"^<!-- fig doc_id=(\S+) page=(\d+) id=(p\d+-f\d+) kind=(\w+) -->$")
SEP = re.compile(r"^\|(?:\s*:?-{3,}:?\s*\|)+$")
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
HEADERS = {("Dimension", "Value"), ("尺寸", "值")}


def cells(line):
    """Split unescaped Markdown pipes (an escaped pipe stays in its cell)."""
    line = line.strip()
    if not line.startswith("|") or not line.endswith("|"):
        return []
    return [s.strip() for s in re.split(r"(?<!\\)\|", line[1:-1])]


def parse_tables(text, doc, *, fig_blocks=True, pages=()):
    lines = text.splitlines(keepends=True)
    tables, fig, row_indices = [], None, defaultdict(int)
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if m := FIG_OPEN.fullmatch(line):
            fig = {"doc": m[1], "page": int(m[2]), "fig": m[3], "kind": m[4]}
            if fig["doc"] != doc:
                raise ValueError(f"{doc}:{i + 1}: mismatched figure doc")
        elif line == "<!-- /fig -->":
            fig = None
        if tuple(cells(line)) not in HEADERS or (fig_blocks and fig is None):
            i += 1
            continue
        if i + 1 >= len(lines) or not SEP.fullmatch(lines[i + 1].strip()):
            raise ValueError(f"{doc}:{i + 1}: dimension header lacks separator")
        table = {"doc": doc, "pages": [fig["page"]] if fig else list(pages),
                 "fig": fig["fig"] if fig else None,
                 "kind": fig["kind"] if fig else None, "rows": []}
        i += 2
        key = fig["fig"] if fig else len(tables)
        while i < len(lines) and lines[i].lstrip().startswith("|"):
            cs = cells(lines[i])
            if len(cs) != 2 or SEP.fullmatch(lines[i].strip()) or tuple(cs) in HEADERS:
                raise ValueError(f"{doc}:{i + 1}: malformed dimension data row")
            row_indices[key] += 1
            table["rows"].append({"row": row_indices[key], "label": cs[0], "value": cs[1], "line": i})
            i += 1
        tables.append(table)
    return tables


def source_tables(src=SRC):
    return [t for path in sorted(Path(src).glob("*.md"))
            for t in parse_tables(path.read_text(encoding="utf-8"), path.stem)]


def index_tables(chunks=CHUNKS):
    tables = []
    with Path(chunks).open(encoding="utf-8") as stream:
        for line in stream:
            chunk = json.loads(line)
            lo, hi = chunk["pages"]
            found = parse_tables(chunk["text"], chunk["doc_id"], fig_blocks=False,
                                 pages=range(lo, hi + 1))
            for t in found:
                t["chunk_id"] = chunk["chunk_id"]
            tables.extend(found)
    return tables


def summarize(tables):
    def count(ts):
        return {"tables": len(ts), "rows": sum(len(t["rows"]) for t in ts),
                "unlabelled": sum(not r["label"] for t in ts for r in t["rows"])}
    per_doc = {doc: count([t for t in tables if t["doc"] == doc])
               for doc in sorted({t["doc"] for t in tables})}
    ranges = {(t["doc"], tuple(t["pages"])) for t in tables}
    return {**count(tables), "chunks": len({t["chunk_id"] for t in tables if "chunk_id" in t}),
            "pages": len(dimension_pages(tables)), "page_ranges": len(ranges), "per_doc": per_doc}


def dimension_pages(tables):
    return {(t["doc"], page) for t in tables for page in t["pages"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src", type=Path, default=SRC)
    p.add_argument("--chunks", type=Path, default=CHUNKS)
    args = p.parse_args()
    print(json.dumps({"src": summarize(source_tables(args.src)),
                      "index": summarize(index_tables(args.chunks))}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
