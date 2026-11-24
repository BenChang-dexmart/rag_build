"""Simplify-1 CPU-3 (spec_simplify1 section 6): the new gate replayed on GPU run 1 traces (real host ranking with the
reranker, gpu_job/gpu1, commit 8f3343a = Batch-1 + Batch-2), dev sets only, no model.

  python3 eval/simplify1/replay3.py [--out eval/simplify1/replay3.json]

For each question whose rule route is empty, the top passage is the first id in fact.trace.searched that does not start
with L; scope.in_scope(top, scope.named(question, [])) and a protocol group -> generic, else top_product; no id ->
no_hits. Batch-1 'took a scope' = the run's gate was product or protocol (the fact route went on with passages).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("DEXRAG_MVP", "3")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import mvp4  # noqa: E402
import retrieve  # noqa: E402
import scope  # noqa: E402

RUN = {"mvp3_dev": ROOT / "gpu_job/gpu1/dev/out/matrix.jsonl", "dev_proto": ROOT / "gpu_job/gpu1/dev_proto/out/matrix.jsonl"}
QS = {"mvp3_dev": ROOT / "eval/mvp3_dev.jsonl", "dev_proto": ROOT / "eval/proto/dev_proto.jsonl"}
WATCH = ["dp-072", "dp-074", "dp-075", "dp-076", "dp-077", "dp-078", "dp-069", "dp-070", "dp-071", "dp-073"]  # coordinator


def gate(question: str, searched: list[str] | None, by_id: dict) -> tuple[str, str | None, list[str]]:
    top = next((c for c in searched or [] if not c.startswith("L")), None)
    if top is None:
        return "no_hits", None, []
    p = by_id.get(top) or mvp4.passage(top, by_id)
    ok = scope._group(scope.family(p)) is not None and scope.in_scope(p, scope.named(question, []))
    return ("generic" if ok else "top_product"), top, sorted(scope.passage_scope(p))


def main(out: Path) -> None:
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    rule = retrieve.Analyzer(retrieve.DEFAULT)
    rows = []
    for s, f in RUN.items():
        qs = {q["id"]: q for q in map(json.loads, QS[s].read_text("utf-8").splitlines()) if q}
        run = {r["id"]: r for r in map(json.loads, f.read_text("utf-8").splitlines()) if r.get("set", s)}
        for qid, q in qs.items():
            r = run.get(qid)
            if r is None:
                rows.append({"set": s, "id": qid, "missing": True})
                continue
            t = (r.get("fact") or {}).get("trace") or (r.get("reply") or {}).get("trace") or {}
            g, top, sc = gate(q["question"], t.get("searched"), by_id) if not rule.route(q["question"]) else (None, None, [])
            rows.append({"set": s, "id": qid, "expected_gate": q.get("expected_gate"), "rule_route": rule.route(q["question"]),
                         "run_gate": t.get("gate"), "run_route": t.get("route"), "run_status": (r.get("reply") or {}).get("status"),
                         "has_searched": t.get("searched") is not None, "new_gate": g, "top": top, "top_scope": sc})
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), "utf-8")

    un = [r for r in rows if not r.get("missing") and not r["rule_route"]]
    print("missing rows:", [r["id"] for r in rows if r.get("missing")])
    print("unnamed without searched:", [r["id"] for r in un if not r["has_searched"]])
    res = []
    for s, n in (("mvp3_dev", 14), ("dev_proto", 5)):
        ks = [r for r in un if r["set"] == s and r["expected_gate"] == "CLARIFY"]
        asked = [r for r in ks if r["new_gate"] in ("top_product", "no_hits")]
        res.append((f"{s} CLARIFY 新閘門反問 {n}／{n}", f"{len(asked)}／{len(ks)}；送模型的 {[(r['id'], r['top']) for r in ks if r not in asked]}",
                    len(asked) == len(ks) == n))
    pos = [r for r in un if r["set"] == "dev_proto" and r["expected_gate"] == "PASS"]
    took = [r for r in pos if r["run_gate"] in ("product", "protocol")]
    passed = [r for r in pos if r["new_gate"] == "generic"]
    res.append((f"dev_proto 沒點名正例 {len(pos)} 題：通過新閘門 ≥ 批 1 取得範圍 − 2", f"{len(passed)} vs {len(took)} − 2 = {len(took) - 2}",
                len(passed) >= len(took) - 2))
    blocked = [r for r in took if r["new_gate"] != "generic"]
    answered_blocked = [r for r in blocked if r["run_status"] == "answer"]
    res.append(("批 1 那場評為正確、卻被新閘門擋下 ≤2（評審未出，用上界：那場作答且被擋下）",
                f"上界 {len(answered_blocked)}：{[(r['id'], r['run_status'], r['top'], r['top_scope']) for r in blocked]}",
                len(answered_blocked) <= 2))
    print("| 規則 | 量測值 | 結果 |\n|---|---|---|")
    for name, v, ok in res:
        print(f"| {name} | {v} | {'PASS' if ok else 'FAIL'} |")
    print("\n協調者指定的 10 題（run 1 狀態 → 新閘門）:")
    by = {r["id"]: r for r in rows if r["set"] == "dev_proto"}
    for i in WATCH:
        r = by[i]
        print(f"  {i} {r['expected_gate']} route={r['rule_route']} run gate={r['run_gate']} status={r['run_status']} -> "
              f"new={r['new_gate'] or '（點名路徑，閘門不適用）'} top={r['top']} scope={r['top_scope']}")
    print("\n新閘門分布:", dict(collections.Counter((r["set"], r["expected_gate"], r["new_gate"]) for r in un)))
    print("run 1 閘門分布:", dict(collections.Counter((r["set"], r["expected_gate"], r["run_gate"]) for r in un)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "replay3.json"))
    main(Path(ap.parse_args().out))
