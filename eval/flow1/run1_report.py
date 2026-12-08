#!/usr/bin/env python3
"""GPU run 1 (--run1, 2026-12-08, docs/briefs/2026-12-08/gpu_run1.plan.md): the report and the blind judges' input,
offline (no verdict here).

usage: python3 eval/flow1/run1_report.py [--run gpu_job/run1/out] [--pre /data/Dexmart/rag/gpu_job/pre1/out]
           [--out gpu_job/run1]

Rows of the run: R1 = pre1's nine rows with DEXRAG_S1=1 (same names: dev, dev_sibling, ...), R2 sib2_off
(dev_sibling2, S1 off), R3 cpu_ret_t32 and R4 cpu_ret_t24 (dev150 + dev_table, S1 off, bge-m3 on the CPU). Every
R1 / R3 / R4 item is compared with pre1 (same question files, S1 off, 48 GB) by reply text: an unchanged reply keeps
its pre1 verdict, a changed one goes to the judges. Writes <out>/report/run1_report.{json,md} and <out>/judge_input/:
  <row>.changed.jsonl   R1 rows, R3, R4: the items whose reply text differs from pre1's
  sib2_off.jsonl        R2: every item (no earlier run)
An item with no usable row (missing, error, empty reply) is `missing`: listed, never judged, its pre1 verdict NOT
carried over. Judge rows hold the question-file fields (no `notes`), status, flow.next, reply and the cited
(doc_id, pages, quote); no run, row or version name.

Mechanics only, said so in the report: per set unchanged / changed / missing ids and status counts against pre1;
trace.gate counts (s1_* in R1, and 0 required in R2-R4: the switch check, with each row's provenance env); latency
p50 / p95 per row (wall_s, and the reply's retrieval_s and llm_s); R3 / R4: tier.json (did the pool load) and the
provenance's retrieval devices.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "eval" / "proto")]
import data1_report as d1  # noqa: E402

SETS = {**d1.SETS, "dev_sibling": "eval/sibling/dev_sibling.jsonl", "dev_unstated": "eval/unstated/dev_unstated.jsonl",
        "dev_layout": "eval/layout/dev_layout.jsonl", "dev_sibling2": "eval/sibling2/dev_sibling2.jsonl"}
DEV_SETS = ("dev150", "ai_dev", "dev_g3", "dev_g4", "dev_g5")
R1 = ("dev", "dev_sibling", "dev_unstated", "dev_layout", "dev_proto", "dev_neg", "dev_overlap", "dev_table", "dev_sel")
R2 = "sib2_off"
TIERS = ("cpu_ret_t32", "cpu_ret_t24")
TIER_SETS = ("dev150", "dev_table")
PRE_ROW = {"dev150": "dev", "dev_table": "dev_table"}  # where pre1 holds the tier rows' sets


def questions() -> dict[str, dict[str, dict]]:
    return {name: {q["id"]: q for q in d1.jsonl_text((ROOT / rel).read_text("utf-8"))} for name, rel in SETS.items()}


def usable(r: dict | None) -> bool:
    return bool(r) and "error" not in r and not r.get("llm_unreachable") and bool((r.get("reply") or {}).get("reply"))


def gate(r: dict) -> str | None:
    for side in ("reply", "fact"):
        g = ((r.get(side) or {}).get("trace") or {}).get("gate")
        if g:
            return g
    return None


def pct(xs: list[float]) -> dict:
    return {"n": len(xs), "p50_s": d1.median(xs), "p95_s": d1.p95(xs)}


def latency(got: dict[str, dict]) -> dict:
    t = [((r.get("reply") or {}).get("timings") or {}) for r in got.values()]
    return {"wall": pct([r["wall_s"] for r in got.values() if isinstance(r.get("wall_s"), (int, float))]),
            "retrieval": pct([x["retrieval_s"] for x in t if isinstance(x.get("retrieval_s"), (int, float))]),
            "llm": pct([x["llm_s"] for x in t if isinstance(x.get("llm_s"), (int, float))])}


def compare(sets: list[str], got: dict[str, dict], pre: dict[str, dict], qs: dict) -> tuple[dict, list[tuple[str, dict, dict]]]:
    """Per set: unchanged / changed / missing ids against pre1 by reply text, and status counts; plus the changed items."""
    out, items = {}, []
    for s in sets:
        ids = sorted(qs[s])
        mine = {i: got.get(i) for i in ids if (got.get(i) or {}).get("set", s) == s}
        missing = [i for i in ids if not usable(mine.get(i))]
        same, changed = [], []
        for i in ids:
            if i in missing:
                continue
            old = pre.get(i)
            text = (mine[i].get("reply") or {}).get("reply") or ""
            if usable(old) and (old.get("reply") or {}).get("reply") == text:
                same.append(i)
            else:
                changed.append(i)
                items.append((s, qs[s][i], mine[i]))
        out[s] = {"questions": len(ids), "unchanged": len(same), "changed": len(changed), "changed_ids": changed,
                  "missing": len(missing), "missing_ids": missing,
                  "status_run1": dict(Counter((mine.get(i) or {}).get("reply", {}).get("status") for i in ids if i not in missing)),
                  "status_pre1": dict(Counter((pre.get(i) or {}).get("reply", {}).get("status") for i in ids if usable(pre.get(i))))}
    return out, items


def prov(path: Path) -> dict:
    if not path.exists():
        return {}
    p = json.loads(path.read_text())
    return {"commit": p.get("commit"), "differs": p.get("differs"), "load_s": p.get("load_s"),
            "env": {k: v for k, v in (p.get("env") or {}).items() if k.startswith("DEXRAG_")}, "retrieval": p.get("retrieval")}


def report(run: Path, pre_dir: Path, qs: dict) -> tuple[dict, dict[str, list[dict]]]:
    rep = {"rows": {}, "gates": {}, "switch_check": {}}
    judge: dict[str, list[dict]] = {}
    for row in (*R1, R2, *TIERS):
        got = d1.rows(run / row / "matrix.jsonl")
        sets = list(DEV_SETS) if row == "dev" else [row] if row in R1 else ["dev_sibling2"] if row == R2 else list(TIER_SETS)
        if row in R1:
            pre = d1.rows(pre_dir / row / "matrix.jsonl")
        elif row in TIERS:
            pre = {i: r for s in TIER_SETS for i, r in d1.rows(pre_dir / PRE_ROW[s] / "matrix.jsonl").items() if r.get("set", s) == s}
        else:
            pre = {}
        sets_rep, items = compare(sets, got, pre, qs)
        g = Counter(gate(r) for r in got.values())
        s1 = sum(n for k, n in g.items() if k and k.startswith("s1_"))
        p = prov(run / row / "provenance.json")
        entry = {"sets": sets_rep, "latency": latency(got), "provenance": p, "s1_gates": s1}
        tier = run / row / "tier.json"
        if row in TIERS:
            entry["tier"] = json.loads(tier.read_text()) if tier.exists() else None
            if entry["tier"] and "vllm_log_tail" in entry["tier"]:
                entry["tier"]["vllm_log_tail"] = entry["tier"]["vllm_log_tail"][-2000:]
        rep["rows"][row] = entry
        rep["gates"][row] = {str(k): n for k, n in sorted(g.items(), key=lambda kv: str(kv[0]))}
        on = (p.get("env") or {}).get("DEXRAG_S1") == "1"
        want = row in R1
        # R1 rows carry the switch; R2-R4 carry neither the switch nor an s1_* gate (a row that did not run: nothing to check)
        rep["switch_check"][row] = {"env_s1": on, "s1_gates": s1, "ok": (not got) or (on == want and (want or s1 == 0))}
        if row == R2:
            judge[R2] = [d1.judge_row(R2, qs["dev_sibling2"][i], got[i]) for i in sorted(qs["dev_sibling2"]) if usable(got.get(i))]
        else:
            judge[row] = [d1.judge_row("dev" if s in DEV_SETS else s, q, r) for s, q, r in items]
    pre_gates = Counter()
    for row in R1:
        pre_gates.update(gate(r) for r in d1.rows(pre_dir / row / "matrix.jsonl").values())
    rep["gates"]["pre1_all_r1_rows"] = {str(k): n for k, n in sorted(pre_gates.items(), key=lambda kv: str(kv[0]))}
    rep["s1_gates_r1_total"] = sum(rep["rows"][r]["s1_gates"] for r in R1)
    rep["switch_check"]["r1_has_s1_gates"] = rep["s1_gates_r1_total"] > 0
    return rep, judge


def markdown(rep: dict) -> str:
    md = ["# GPU run 1: mechanics (no verdict)", "",
          "Unchanged = reply text equal to pre1 (its verdict carries over); changed = to the blind judges.", "",
          "| row | set | questions | unchanged | changed | missing | status run1 | status pre1 |", "|---|---|---|---|---|---|---|---|"]
    for row, e in rep["rows"].items():
        for s, v in e["sets"].items():
            md.append(f"| {row} | {s} | {v['questions']} | {v['unchanged']} | {v['changed']} | {v['missing']} | "
                      f"{v['status_run1']} | {v['status_pre1'] or '-'} |")
    md += ["", "## latency per row (p50 / p95 s)", "", "| row | wall | retrieval | llm |", "|---|---|---|---|"]
    for row, e in rep["rows"].items():
        lat = e["latency"]
        md.append(f"| {row} | " + " | ".join(f"{lat[k]['p50_s']} / {lat[k]['p95_s']} (n {lat[k]['n']})" for k in ("wall", "retrieval", "llm")) + " |")
    md += ["", f"## S1 gates (trace.gate s1_*): R1 total {rep['s1_gates_r1_total']}", ""]
    md += [f"- {row}: {g}" for row, g in rep["gates"].items()]
    md += ["", "## switch check (DEXRAG_S1 in provenance env; s1_* gates only in R1)", ""]
    md += [f"- {row}: {v}" for row, v in rep["switch_check"].items()]
    md += ["", "## S3 tier rows", ""]
    for row in TIERS:
        e = rep["rows"][row]
        t = e.get("tier") or {}
        md.append(f"- {row}: tier {t.get('tier')} rr_on_card {t.get('rr_on_card')} util {t.get('util')} pool {t.get('pool_gib')} GiB "
                  f"loaded {t.get('loaded')}{(' (' + str(t.get('why')) + ')') if t.get('loaded') is False else ''}; "
                  f"retrieval {e['provenance'].get('retrieval')}")
    return "\n".join(md) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path, default=ROOT / "gpu_job/run1/out")
    ap.add_argument("--pre", type=Path, default=Path("/data/Dexmart/rag/gpu_job/pre1/out"))
    ap.add_argument("--out", type=Path, default=ROOT / "gpu_job/run1")
    a = ap.parse_args()
    rep, judge = report(a.run, a.pre, questions())
    (a.out / "report").mkdir(parents=True, exist_ok=True)
    (a.out / "judge_input").mkdir(parents=True, exist_ok=True)
    for row, items in judge.items():
        d1.write_jsonl(a.out / "judge_input" / (f"{row}.jsonl" if row == R2 else f"{row}.changed.jsonl"), items)
    rep["judge_input"] = {row: len(items) for row, items in judge.items()}
    (a.out / "report" / "run1_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n", "utf-8")
    (a.out / "report" / "run1_report.md").write_text(markdown(rep), "utf-8")
    print(markdown(rep))
    print("judge input:", rep["judge_input"])


if __name__ == "__main__":
    main()
