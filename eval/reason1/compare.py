#!/usr/bin/env python3
"""Paired Reason-1 dev diff against the HW-1 int4 run, plus sheet route counts."""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "eval/results/MVP4_dev_hw1_answers.jsonl"


def rows(path: Path) -> list[dict]:
    return [json.loads(s) for s in path.read_text("utf-8").splitlines() if s.strip()]


def signature(r: dict) -> dict:
    claims = r.get("claims") or []
    return {"status": r.get("status"), "claims": [c.get("text") for c in claims],
            "citations": [citation(c) for c in claims]}


def citation(claim: dict) -> tuple:
    cite = claim.get("cite") or [claim.get("doc_id"), claim.get("pages")]
    if len(cite) == 2 and isinstance(cite[1], (list, tuple)):
        cite = [cite[0], *cite[1]]
    return tuple(cite)


def compare(current: Path, sheet: Path | None = None) -> dict:
    base = {r["id"]: r for r in rows(BASE) if r.get("model") == "qwen3.6-27b-int4" and r.get("k") == 10}
    now = {r["id"]: r for r in rows(current)}
    diffs = []
    transitions = collections.Counter()
    regressions = []
    for id_ in sorted(base.keys() | now.keys()):
        a, b = base.get(id_), now.get(id_)
        if a and b:
            transition = f"{a.get('status')}->{b.get('status')}"
            transitions[transition] += 1
            if transition in ("answer->abstain", "clarify->abstain"):
                regressions.append(id_)
        if a is None or b is None or signature(a) != signature(b):
            diffs.append({"id": id_, "before": signature(a) if a else None, "after": signature(b) if b else None,
                          "status_transition": f"{a.get('status') if a else 'missing'}->{b.get('status') if b else 'missing'}"})
    sh = rows(sheet) if sheet is not None else []
    route = collections.defaultdict(lambda: collections.Counter())
    for r in sh:
        route[r.get("route", "unknown")][r.get("status", "unknown")] += 1
    return {"baseline": str(BASE.relative_to(ROOT)), "baseline_n": len(base), "current_n": len(now),
            "unchanged": len(base) - len(diffs), "changed_n": len(diffs), "changed": diffs,
            "status_transitions": dict(sorted(transitions.items())), "regressions": regressions,
            "sheet_n": len(sh), "sheet_by_route": {k: dict(v) for k, v in sorted(route.items())}}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--current", type=Path, required=True)
    ap.add_argument("--sheet", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    result = compare(a.current, a.sheet)
    a.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "changed"}, ensure_ascii=False))
