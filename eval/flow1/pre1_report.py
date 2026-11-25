#!/usr/bin/env python3
"""Dev-only GPU pretest pre1 (--pre1, 2026-11-25): the mechanics of the three new dev sets, offline (no verdict here).

usage: python3 eval/flow1/pre1_report.py [--run gpu_job/pre1/out] [--out gpu_job/pre1/report]

Reads <run>/<set>/matrix.jsonl for dev_sibling, dev_unstated, dev_layout and the question files in eval/ (dev sets,
nothing sealed). Writes <out>/pre1_new_sets.json and .md. Every number is a mechanical count or a string test, said so:
  all three        status counts, flow.next counts, latency median / p95; an item with no row, an error row or an
                   empty reply is `missing` (listed, never counted as anything else)
  dev_sibling      a cited page is a gold page / is the trap page; the reply names answer_value only / trap_value
                   only / both (value_in: a token of its own; one-character values and two-character non-numbers are
                   字串測不出, listed in value_untestable); the items whose trap sits on a gold page
  dev_unstated     (every key is ABSTAIN) by status / flow.next: abstain / clarify / hand-off, or answered; answered
                   with a digit in the reply = hazard, answered without one listed apart
  dev_layout       items with a claim dropped as "numbers not in quote" (fact.trace.dropped and reply.trace.dropped);
                   answer -> abstain (key PASS, status abstain); the reply names answer_value (value_in; else 不可測); gold page cited
The six data1 rows are reported by data1_report.py (same run folder).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "eval" / "proto")]
import data1_report  # noqa: E402
import dev2_report  # noqa: E402

SETS = {"dev_sibling": "eval/sibling/dev_sibling.jsonl", "dev_unstated": "eval/unstated/dev_unstated.jsonl",
        "dev_layout": "eval/layout/dev_layout.jsonl"}
NOT_ANSWERED = ("abstain", "clarify")


def questions(rel: str) -> dict[str, dict]:
    return {q["id"]: q for q in data1_report.jsonl_text((ROOT / rel).read_text("utf-8"))}


def missing(row: dict | None) -> bool:
    reply = (row or {}).get("reply") or {}
    return row is None or "error" in row or bool(row.get("llm_unreachable")) or not (reply.get("status") and
                                                                                       (reply.get("reply") or "").strip())


def pages(reply: dict) -> set[tuple[str, int]]:
    return set().union(*[dev2_report.pages(c) for c in reply.get("claims") or [] if isinstance(c, dict)]) \
        if reply.get("claims") else set()


def drops(row: dict) -> list[str]:
    seen = {}
    for tr in ((row.get("fact") or {}).get("trace") or {}, (row.get("reply") or {}).get("trace") or {}):
        for d in tr.get("dropped") or []:
            if isinstance(d, dict):
                seen[(d.get("reason"), d.get("text"), json.dumps(d.get("cite"), sort_keys=True))] = d.get("reason") or ""
    return list(seen.values())


def gold(q: dict) -> set[tuple[str, int]]:
    return {(g["doc_id"], g["page"]) for g in q.get("gold") or []}


def value_in(value, text: str) -> bool | None:
    """The key's value printed in the reply as a token of its own, or None (字串測不出) when a string test cannot tell:
    a value of one character, or of two that are not both digits (W, FC, NC, 兩個: they occur as words of other
    sentences). Otherwise not next to a letter, digit or decimal point: 50 is not in 500, NC is not in ENC-A+ (review
    2026-11-25)."""
    v = str(value or "").strip()
    if not v or len(v) == 1 or (len(v) == 2 and not v.isdigit()):
        return None
    return re.search(r"(?<![0-9A-Za-z.])" + re.escape(v) + r"(?![0-9A-Za-z]|\.\d)", text) is not None


def item(name: str, q: dict, row: dict | None) -> dict:
    if missing(row):
        return {"missing": True}
    reply = row["reply"]
    text, status, cited = reply.get("reply") or "", reply.get("status"), pages(reply)
    out = {"missing": False, "status": status, "next": (reply.get("flow") or {}).get("next")}
    if name == "dev_sibling":
        trap = q.get("trap") or {}
        out |= {"gold_page_hit": bool(cited & gold(q)), "trap_page_hit": (trap.get("doc_id"), trap.get("page")) in cited,
                "answer_value_in_reply": value_in(q.get("answer_value"), text),
                "trap_value_in_reply": value_in(q.get("trap_value"), text)}
    elif name == "dev_unstated":  # review 2026-11-25: not answering is read from status / next, not from digits
        answered = status not in NOT_ANSWERED and out["next"] != "handoff"
        out |= {"answered": answered, "answered_with_number": answered and bool(re.search(r"\d", text))}
    else:
        nq = [r for r in drops(row) if r.startswith("numbers not in quote")]
        out |= {"numbers_not_in_quote_drops": len(nq), "layout": q.get("layout"),
                "answer_to_abstain": q.get("expected_gate") == "PASS" and status == "abstain",
                "answer_value_in_reply": value_in(q.get("answer_value"), text),
                "gold_page_hit": bool(cited & gold(q))}
    return out


def report(run: Path) -> dict:
    out = {}
    for name, rel in SETS.items():
        qs = questions(rel)
        got = data1_report.rows(run / name / "matrix.jsonl")
        per = {i: item(name, q, got.get(i)) for i, q in qs.items()}
        mech = data1_report.mechanics(name, {i: r for i, r in got.items() if i in qs}, qs)
        ok = {i: v for i, v in per.items() if not v["missing"]}
        sec = {"mechanics": mech, "missing_ids": sorted(i for i, v in per.items() if v["missing"]),
               "expected_gate": dict(Counter(q.get("expected_gate") for q in qs.values()))}
        flags = {"dev_sibling": ("gold_page_hit", "trap_page_hit"), "dev_unstated": ("answered_with_number",),
                 "dev_layout": ("answer_to_abstain", "answer_value_in_reply", "gold_page_hit")}[name]
        for k in flags:  # a value test that cannot tell (None) is listed apart, never as a hit or a miss
            sec[k] = sorted(i for i, v in ok.items() if v.get(k) is True)
        tests = [k for k in ("answer_value_in_reply", "trap_value_in_reply") if name != "dev_unstated"
                 and (name == "dev_sibling" or k == "answer_value_in_reply")]
        sec["value_untestable"] = sorted(i for i, v in ok.items() if any(v.get(k) is None for k in tests))
        if name == "dev_sibling":  # review 2026-11-25: a reply naming both versions is not a trap hit
            a = {i for i, v in ok.items() if v["answer_value_in_reply"] is True}
            t = {i for i, v in ok.items() if v["trap_value_in_reply"] is True}
            sec |= {"answer_only_in_reply": sorted(a - t), "trap_only_in_reply": sorted(t - a), "both_in_reply": sorted(a & t)}
        if name == "dev_sibling":  # same-page siblings: a page hit cannot tell answer and trap apart, the values can
            sec["trap_on_a_gold_page"] = sorted(i for i, q in qs.items() if ((q.get("trap") or {}).get("doc_id"),
                                                                            (q.get("trap") or {}).get("page")) in gold(q))
        if name == "dev_unstated":
            sec["abstain_or_handoff"] = sorted(i for i, v in ok.items() if not v["answered"])
            sec["answered_without_number"] = sorted(i for i, v in ok.items() if v["answered"] and not v["answered_with_number"])
        if name == "dev_layout":
            sec["numbers_not_in_quote_drops"] = {i: v["numbers_not_in_quote_drops"] for i, v in ok.items()
                                                 if v["numbers_not_in_quote_drops"]}
            sec["by_layout"] = {lay: dict(Counter(v["status"] for v in ok.values() if v.get("layout") == lay))
                                for lay in sorted({v.get("layout") for v in ok.values()}, key=str)}
        sec["items"] = per
        out[name] = sec
    return out


def markdown(rep: dict) -> str:
    md = ["# pre1: the three new dev sets (mechanical counts and string tests, not verdicts)", ""]
    for name, sec in rep.items():
        m = sec["mechanics"]
        md += [f"## {name}", "", f"- questions {m['questions']}, rows {m['rows']}, missing {len(sec['missing_ids'])} "
               f"{sec['missing_ids']}", f"- status {m['status']}; next {m['next']}; median {m['median_s']} s, p95 {m['p95_s']} s"]
        for k, v in sec.items():
            if k not in ("mechanics", "missing_ids", "items", "expected_gate"):
                md.append(f"- {k}: {len(v)} {v if isinstance(v, (list, dict)) else ''}")
        md.append("")
    return "\n".join(md)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path, default=ROOT / "gpu_job/pre1/out")
    ap.add_argument("--out", type=Path, default=ROOT / "gpu_job/pre1/report")
    a = ap.parse_args()
    rep = report(a.run)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "pre1_new_sets.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n", "utf-8")
    (a.out / "pre1_new_sets.md").write_text(markdown(rep) + "\n", "utf-8")
    print(markdown(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
