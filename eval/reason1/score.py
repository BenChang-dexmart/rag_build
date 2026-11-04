#!/usr/bin/env python3
"""Deterministic diagnostics for the Reason-1 AI development questions."""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GOLD = ROOT / "eval/reason1/ai_dev.jsonl"
TYPES = ("reasoning", "selection", "sizing", "no_data", "business", "mixed")


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


def route_ok(expected: str, route: str) -> bool:
    return route == {"sizing": "reasoning", "mixed": "fact", "no_data": "fact"}.get(expected, expected)


def outcome_ok(expected: str, row: dict) -> bool:
    claims = row.get("claims") or []
    if expected == "no_data":
        return row.get("status") == "abstain" and not claims
    if expected == "business":
        return row.get("status") == "answer" and not claims
    return row.get("status") == "answer"


def page_hit(gold: list[dict], claims: list[dict]) -> bool:
    for claim in claims:
        cite = claim.get("cite") or [claim.get("doc_id"), *(claim.get("pages") or [])]
        if len(cite) < 2:
            continue
        doc, pages = cite[0], cite[1:]
        for g in gold:
            if doc == g.get("doc_id") and pages[0] <= g.get("page", -1) <= pages[-1]:
                return True
    return False


def score(out: Path, gold_path: Path = GOLD) -> tuple[dict, list[dict]]:
    questions = rows(gold_path)
    answers = {r["id"]: r for r in rows(out)}
    if len(answers) != len(rows(out)):
        raise ValueError("duplicate output IDs")
    summary = collections.defaultdict(lambda: collections.Counter())
    details, judge = [], []
    for q in questions:
        typ = q["type"]
        if typ not in TYPES:
            raise ValueError(f"unknown type: {typ}")
        r = answers.get(q["id"], {})
        claims = r.get("claims") or []
        advice = r.get("advice") or []
        result = {"id": q["id"], "type": typ, "route": r.get("route"), "status": r.get("status"),
                  "route_ok": route_ok(typ, r.get("route")), "outcome_ok": outcome_ok(typ, r),
                  "gold_page_hit": page_hit(q.get("gold") or [], claims) if q.get("gold") else None,
                  "advice_dropped": sum(a.get("status") == "dropped" for a in advice),
                  "advice_rewritten": sum(a.get("status") == "rewritten" for a in advice)}
        details.append(result)
        n = summary[typ]
        n["n"] += 1
        n["answered"] += r.get("status") == "answer"
        n["route_ok"] += result["route_ok"]
        n["outcome_ok"] += result["outcome_ok"]
        n["gold_page_eligible"] += bool(q.get("gold"))
        n["gold_page_hit"] += result["gold_page_hit"] is True
        n["advice_dropped"] += result["advice_dropped"]
        n["advice_rewritten"] += result["advice_rewritten"]
        if r.get("status") == "answer":
            judge.append({"id": q["id"], "question": q["question"], "type": typ,
                          "expected": q.get("expected"), "gold_quotes": q.get("gold") or [],
                          "reply": r.get("reply", "")})
    unknown = set(answers) - {q["id"] for q in questions}
    if unknown:
        raise ValueError(f"output IDs absent from gold: {sorted(unknown)}")
    return {"input": str(out), "gold": str(gold_path), "by_type": {t: dict(summary[t]) for t in TYPES if t in summary},
            "per_question": details}, judge


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--gold", type=Path, default=GOLD, help="development fixture for local tests")
    a = ap.parse_args()
    result, judge = score(a.out, a.gold)
    a.out.with_suffix(a.out.suffix + ".summary.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", "utf-8")
    Path(str(a.out) + ".judge.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in judge), "utf-8")
    print("type       n  route  outcome  gold-page  dropped  rewritten")
    for typ, r in result["by_type"].items():
        print(f"{typ:10} {r['n']:2} {r['route_ok']:6} {r['outcome_ok']:8} "
              f"{r['gold_page_hit']:3}/{r['gold_page_eligible']:<3} {r['advice_dropped']:8} {r['advice_rewritten']:10}")


if __name__ == "__main__":
    main()
