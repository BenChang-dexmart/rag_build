#!/usr/bin/env python3
"""Gate-2 session (2026-11-24): the judges' input and the run numbers from out/<row>/matrix.jsonl.

  gate2_inputs.py OUT_DIR DEST_DIR   one jsonl per (row, set): id and the system's output only (no question text, no
                                     answer key: the matrix rows carry neither); prints per row and set the questions
                                     done, errors, latency median / p95. Reads the rows only, never a sealed file.
"""
import json
import statistics
import sys
from pathlib import Path

KEEP = ("status", "reply", "claims", "flow", "route", "trace", "fact", "evidence", "calc", "selection", "dropped", "timings")


def rows(path: Path) -> list[dict]:
    return [json.loads(s) for s in path.read_text("utf-8").splitlines() if s.strip()]


def p95(xs: list[float]) -> float:
    xs = sorted(xs)
    return xs[max(0, -(-95 * len(xs) // 100) - 1)]


def main(out: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    report = {}
    for mfile in sorted(out.glob("*/matrix.jsonl")):
        row = mfile.parent.name
        by_set: dict[str, dict[str, dict]] = {}
        errors: dict[str, set] = {}
        for r in rows(mfile):  # a later row of the same (id, step) is the resumed one: it wins
            if "error" in r or r.get("llm_unreachable"):
                errors.setdefault(r["set"], set()).add(r["id"])
                continue
            by_set.setdefault(r["set"], {})[r["id"]] = r
        for name in sorted(set(by_set) | set(errors)):
            done = by_set.get(name, {})
            with (dest / f"{row}.{name}.jsonl").open("w", encoding="utf-8") as stream:
                for qid, r in done.items():
                    reply = r.get("reply") or {}
                    out_row = {"id": qid, "row": row, "step": r["step"], "wall_s": r["wall_s"],
                               **{k: reply[k] for k in KEEP if k in reply}}
                    if r.get("llm_failed"):
                        out_row["llm_failed"] = len(r["llm_failed"])
                    stream.write(json.dumps(out_row, ensure_ascii=False) + "\n")
            walls = [r["wall_s"] for r in done.values()]
            report[f"{row}.{name}"] = {
                "done": len(done), "errors": len(errors.get(name, set()) - set(done)),
                "llm_failed_rows": sum(bool(r.get("llm_failed")) for r in done.values()),
                "status": {s: sum((r.get("reply") or {}).get("status") == s for r in done.values())
                           for s in ("answer", "clarify", "abstain")},
                "median_s": round(statistics.median(walls), 2) if walls else None,
                "p95_s": round(p95(walls), 2) if walls else None}
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
