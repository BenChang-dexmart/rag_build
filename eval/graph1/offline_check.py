"""Measure graph page reach and the first-four-page cutoff on Reason-1 dev."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import graph1
import reason


QUESTIONS = ROOT / "eval/reason1/ai_dev.jsonl"
TARGETS = {
    "rd-001", "rd-002", "rd-003", "rd-005", "rd-006", "rd-008",
    "rd-012", "rd-016", "rd-018", "rd-019", "rd-025", "rd-026",
}


def main() -> None:
    global RULE
    import retrieve
    RULE = retrieve.Analyzer(retrieve.DEFAULT)
    questions = [json.loads(line) for line in QUESTIONS.read_text("utf-8").splitlines() if line.strip()]
    rows = []
    for item in questions:
        if item.get("type") != "reasoning":
            continue
        # Same products as the live path: named products, else the rule router's routed products.
        products = reason.resolve_products(item["question"]) or RULE.route(item["question"])
        pages = graph1.pages(item["question"], products)
        found = [(str(row[0]), int(row[1])) for row in pages]
        gold = {(str(row["doc_id"]), int(row["page"])) for row in item.get("gold", [])
                if row.get("doc_id") is not None and row.get("page") is not None}
        rows.append((item["id"], bool(set(found) & gold), bool(set(found[:4]) & gold)))

    targets = [row for row in rows if row[0] in TARGETS]
    print(f"targets ({len(targets)}): {', '.join(row[0] for row in targets)}")
    for label, position in (("hit@all", 1), ("hit@4", 2)):
        hits = [row[0] for row in targets if row[position]]
        misses = [row[0] for row in targets if not row[position]]
        print(f"targets {label}: {len(hits)}/{len(targets)} hit={','.join(hits)} miss={','.join(misses)}")
        hits = [row[0] for row in rows if row[position]]
        misses = [row[0] for row in rows if not row[position]]
        print(f"reasoning {label}: {len(hits)}/{len(rows)} hit={','.join(hits)} miss={','.join(misses)}")


if __name__ == "__main__":
    main()
