#!/usr/bin/env python3
"""Count questions with at least one evidence (doc_id, page) on a dimension page.

The frozen index defines the page set, using dim_rows' canonical table parser.
Multi-page chunks contribute their full inclusive page range.
Only question IDs and counts are printed, never question or evidence text.
"""
import argparse
import json
from pathlib import Path

try:
    from .dim_rows import CHUNKS, dimension_pages, index_tables
except ImportError:  # direct CLI
    from dim_rows import CHUNKS, dimension_pages, index_tables


def count_questions(path, pages):
    ids, seen, total, no_evidence = [], set(), 0, 0
    with Path(path).open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            q = json.loads(line)
            if q["id"] in seen:
                raise ValueError("duplicate question id")
            seen.add(q["id"])
            total += 1
            if "evidence" not in q:
                no_evidence += 1
                continue
            if any((e["doc_id"], e["page"]) in pages for e in q["evidence"]):
                ids.append(q["id"])
    if no_evidence:
        raise ValueError(f"{no_evidence} question rows missing evidence")
    return {"ids": ids, "count": len(ids), "total": total}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("questions", type=Path)
    p.add_argument("--chunks", type=Path, default=CHUNKS)
    args = p.parse_args()
    print(json.dumps(count_questions(args.questions, dimension_pages(index_tables(args.chunks)))))


if __name__ == "__main__":
    main()
