#!/usr/bin/env python3
"""Report page-level gold hits from Reason-1 run evidence logs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def read_jsonl(path: Path):
    with path.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                raise SystemExit(f"invalid JSON at {path}:{line_no}: {exc.msg}") from exc


def pairs(rows) -> set[tuple[str, int]]:
    out = set()
    for row in rows if isinstance(rows, list) else []:
        if (isinstance(row, (list, tuple)) and len(row) == 2
                and isinstance(row[0], str) and isinstance(row[1], int)):
            out.add((row[0], row[1]))
    return out


def report(run_path: Path, questions_path: Path) -> None:
    gold_by_id = {}
    for question in read_jsonl(questions_path):
        qid = question.get("id")
        if qid is not None:
            gold_by_id[qid] = pairs([[g.get("doc_id"), g.get("page")] for g in question.get("gold", [])
                                     if isinstance(g, dict)])

    totals = {name: 0 for name in ("retrieved", "graph", "union")}
    hits = {name: [] for name in totals}
    denominator = 0
    for row in read_jsonl(run_path):
        qid = row.get("id")
        if row.get("route") != "reasoning" or qid not in gold_by_id:
            continue
        denominator += 1
        gold = gold_by_id[qid]
        evidence = row.get("evidence") if isinstance(row.get("evidence"), dict) else {}
        retrieved = pairs(evidence.get("retrieved"))
        graph = pairs(evidence.get("graph"))
        for name, found in (("retrieved", retrieved), ("graph", graph), ("union", retrieved | graph)):
            totals[name] += 1
            if gold & found:
                hits[name].append(str(qid))

    print(f"reasoning_questions: {denominator}")
    for name in ("retrieved", "graph", "union"):
        ids = ",".join(hits[name]) if hits[name] else "-"
        print(f"{name}: hit={len(hits[name])}/{totals[name]} ids={ids}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_jsonl", type=Path)
    parser.add_argument("questions_jsonl", type=Path)
    args = parser.parse_args()
    report(args.run_jsonl, args.questions_jsonl)


if __name__ == "__main__":
    main()
