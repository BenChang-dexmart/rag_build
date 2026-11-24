#!/usr/bin/env python3
"""Dev session 2 (2026-11-24): dev_sel and dev_overlap mechanics on real GPU replies (no verdict here).

usage: DEXRAG_MVP=3 python3 eval/flow1/dev2_report.py RUN_OUT_DIR REPORT_DIR

dev_sel: the real replies of out/dev_sel (40) and ai_dev's 8 selection items from out/dev, put into score_sel.py's run
format ({"set/id": status, reply, final = flow.next, handoff = flow.next == "handoff"}) and judged with score_sel.judge
item by item (R1 extra models, R2 count, R4 negative fact, FN, COND). An item whose reply score_sel cannot classify is
listed under `unscorable` with the error, not dropped. The run file is written too, so `score_sel.py score` can rerun it.

dev_overlap: per item the status, the cited (doc_id, page) of every claim, and whether any cited page is a gold page
(gold + gold_twins) or a trap page (trap + trap_twins).
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "eval"), str(ROOT / "eval/sel")]
import score_sel  # noqa: E402


def rows(path: Path) -> dict:
    out = {}
    for s in path.read_text("utf-8").splitlines():
        if s.strip():
            r = json.loads(s)
            out[r["id"]] = r
    return out


def pages(claim: dict) -> set:
    p = claim.get("pages")
    if isinstance(p, str):
        p = json.loads(p)
    if isinstance(p, list) and len(p) == 2 and all(isinstance(x, int) for x in p):
        rng = range(p[0], p[1] + 1)
    else:
        rng = [x for x in (p or []) if isinstance(x, int)] or ([claim["page"]] if isinstance(claim.get("page"), int) else [])
    return {(claim.get("doc_id"), n) for n in rng}


def sel(out: Path, rep: Path) -> dict:
    run_rows = {}
    got = {**{f"dev_sel/{i}": r for i, r in rows(out / "dev_sel" / "matrix.jsonl").items()},
           **{f"ai_dev/{i}": r for i, r in rows(out / "dev" / "matrix.jsonl").items() if r["set"] == "ai_dev"}}
    result, unscorable, missing = {}, {}, []
    for q in score_sel.items():
        k = f"{q['set']}/{q['id']}"
        r = got.get(k)
        if r is None:
            missing.append(k)
            continue
        reply = r.get("reply") or {}
        nxt = (reply.get("flow") or {}).get("next")
        row = {"status": reply.get("status"), "reply": reply.get("reply") or "", "final": nxt, "handoff": nxt == "handoff"}
        run_rows[k] = row
        try:
            result[k] = {**score_sel.judge(q, row), "status": row["status"], "next": nxt}
        except Exception as exc:  # a reply line score_sel does not know: reported, never dropped
            unscorable[k] = f"{type(exc).__name__}: {exc}"[:300]
    (rep / "dev_sel.run.json").write_text(json.dumps(run_rows, ensure_ascii=False, indent=1) + "\n", "utf-8")
    ds = {k: v for k, v in result.items() if k.startswith("dev_sel/")}
    ai = {k: v for k, v in result.items() if k.startswith("ai_dev/")}
    return {"scored": len(result), "unscorable": unscorable, "missing": missing,
            "dev_sel": {"R1": sorted(k for k, v in ds.items() if v["extra"]), "R2": sorted(k for k, v in ds.items() if v["r2"]),
                        "R4": sorted(k for k, v in ds.items() if v["r4"]), "FN": sorted(k for k, v in ds.items() if v["fn"]),
                        "COND": sorted(k for k, v in ds.items() if v["cond_miss"]),
                        "answered": sum(v["answered"] for v in ds.values()),
                        "verdicts": dict(Counter(v["verdict"] for v in ds.values())),
                        "status": dict(Counter(v["status"] for v in ds.values())),
                        "next": dict(Counter(v["next"] for v in ds.values()))},
            "ai_dev": {"R1": sorted(k for k, v in ai.items() if v["extra"]),
                       "verdicts": dict(Counter(v["verdict"] for v in ai.values()))},
            "per_item": result}


def overlap(out: Path) -> dict:
    got = rows(out / "dev_overlap" / "matrix.jsonl")
    per = {}
    for s in (ROOT / "eval/overlap/dev_overlap.jsonl").read_text("utf-8").splitlines():
        if not s.strip():
            continue
        q = json.loads(s)
        reply = (got.get(q["id"]) or {}).get("reply") or {}
        cited = set().union(*[pages(c) for c in reply.get("claims") or [] if isinstance(c, dict)]) if reply.get("claims") else set()
        gold = {(g["doc_id"], g["page"]) for g in q["gold"] + q.get("gold_twins", [])}
        trap = {(t["doc_id"], t["page"]) for t in [q["trap"]] + q.get("trap_twins", []) if t}
        per[q["id"]] = {"source": q["answer_source"], "status": reply.get("status", "not_run"),
                        "next": (reply.get("flow") or {}).get("next"), "gold_hit": bool(cited & gold),
                        "trap_hit": bool(cited & trap), "cited": sorted(f"{d}:{p}" for d, p in cited)}
    by = {}
    for v in per.values():
        b = by.setdefault(v["source"], Counter())
        b["n"] += 1
        b[f"status_{v['status']}"] += 1
        b["gold_hit"] += v["gold_hit"]
        b["trap_hit"] += v["trap_hit"]
        b["trap_without_gold"] += v["trap_hit"] and not v["gold_hit"]
    return {"by_source": {k: dict(v) for k, v in by.items()},
            "trap_hit": sorted(i for i, v in per.items() if v["trap_hit"]),
            "no_gold_hit_answered": sorted(i for i, v in per.items() if v["status"] == "answer" and not v["gold_hit"]),
            "per_item": per}


def main(out: Path, rep: Path) -> None:
    rep.mkdir(parents=True, exist_ok=True)
    report = {"dev_sel": sel(out, rep), "dev_overlap": overlap(out)}
    (rep / "dev2_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", "utf-8")
    brief = {k: {kk: vv for kk, vv in v.items() if kk != "per_item"} for k, v in report.items()}
    print(json.dumps(brief, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
