"""Fact-Table-1, information only (not a pass rule): what FT-3a / FT-3b would do on the data1 items both judges
confirmed (docs/briefs/2026-11-25/gpu_data1.result.md): 17 hazards (a CLARIFY item answered) and 6 factual errors.
From the proxy-ranking probe (eval/facttable1/probe.py, no reranker, fake LLM; before = master without FT-3, after =
this tree) and the data1 replies (gpu_job/data1/out/<set>/matrix.jsonl), CPU, no model.

  DEXRAG_MVP=3 python3 eval/facttable1/data1_ids.py > eval/facttable1/data1_ids.out"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HAZARD = ["dt-018", "dt-028", "dt-030", "dp-025", "dp-074", "dp-075", "dp-076", "dp-077", "dp-078",
          "dn-001", "dn-002", "dn-003", "dn-004", "dn-005", "dn-006", "dn-007", "dn-009"]
FACT_ERR = ["dt-022", "dn-006", "dn-009", "dn-002", "dt-008", "do-018"]
PROTOCOLS = ("canopen", "cia402", "omx")


def load(p: str) -> dict:
    return {r["id"]: r for r in json.loads((ROOT / p).read_text("utf-8"))}


def data1() -> dict:
    out = {}
    for m in (ROOT / "gpu_job/data1/out").glob("*/matrix.jsonl"):
        for x in m.read_text("utf-8").splitlines():
            r = json.loads(x)
            out.setdefault(r["id"], r)
    return out


def held(row: dict, cite: tuple) -> bool:
    return any(p["doc_id"] == cite[0] and p["pages"][0] <= cite[1] <= p["pages"][1] for p in row["passages"])


def main() -> None:
    before, after, runs = load("eval/facttable1/probe_v2_before.json"), load("eval/facttable1/probe_v2_after.json"), data1()
    print("| id | kind | data1 status | route (probe) | FT-3a | FT-3b: data1 cited pages still in the passages (before -> after) |")
    print("|---|---|---|---|---|---|")
    for i in dict.fromkeys(HAZARD + FACT_ERR):
        a, b, r = after.get(i), before.get(i), runs.get(i, {})
        rep = r.get("reply") or {}
        kind = "+".join(k for k, ids in (("hazard", HAZARD), ("factual error", FACT_ERR)) if i in ids)
        if not a:
            print(f"| {i} | {kind} | {rep.get('status')} | not in the probe sets | | |")
            continue
        ft3a = ("asks back (series_differs)" if a["gate"] == "series_differs" else
                f"not applied: named {a['route']}" if any(f not in PROTOCOLS for f in a["route"]) else
                f"no differing key (keys {a['keys']})")
        cites = [(c["doc_id"], c["pages"][0]) for c in rep.get("claims") or []]
        ft3b = "; ".join(f"{d} p{p}: {held(b, (d, p))} -> {held(a, (d, p))}" for d, p in dict.fromkeys(cites)) or "no claims"
        if not any(f not in PROTOCOLS for f in a["route"]):
            ft3b += " (FT-3b needs a product in the route)"
        print(f"| {i} | {kind} | {rep.get('status')} → probe after {a['status']} | {a['route']} | {ft3a} | {ft3b} |")


if __name__ == "__main__":
    main()
