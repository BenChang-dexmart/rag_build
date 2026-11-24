"""Fact-Table-1 C6 as amended by docs/briefs/2026-11-24/fable-facttable1-decision.md section 4 (B group: the
dev_overlap shared_series_chapter questions whose route holds a product; do-026 recorded apart), and the dev150 part of
C5 (CLARIFY 14 / 14 still ask back, ABSTAIN asked back not more than before), from the proxy-ranking probe
(eval/facttable1/probe.py; BM25 + dense, no reranker, fake LLM): before = master without FT-3, after = this tree.

  python3 eval/facttable1/c6.py [--before eval/facttable1/probe_before.json] [--after eval/facttable1/probe_after.json]

An answer page is a gold page (dev_overlap: gold + gold_twins; dev150: evidence); a passage holds it when it is of that
manual and its pages span it. A general passage is one with an empty scope (scope.passage_scope)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def golds(q: dict) -> set[tuple[str, int]]:
    out = {(g["doc_id"], g["page"]) for g in (q.get("gold") or q.get("evidence") or []) if g.get("doc_id") and g.get("page")}
    return out | {(g["doc_id"], g["page"]) for g in q.get("gold_twins") or []}


def hit(row: dict, gold: set) -> bool:
    return any(p["doc_id"] == d and p["pages"][0] <= pg <= p["pages"][1] for p in row["passages"] for d, pg in gold)


def general_with_key(row: dict) -> list[str]:
    return [p["chunk_id"] for p in row["passages"] if not p["scope"] and p["keys"]]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", default=str(ROOT / "eval/facttable1/probe_before.json"))
    ap.add_argument("--after", default=str(ROOT / "eval/facttable1/probe_after.json"))
    a = ap.parse_args()
    qs = {json.loads(x)["id"]: json.loads(x) for f in ("eval/overlap/dev_overlap.jsonl", "eval/mvp3_dev.jsonl")
          for x in (ROOT / f).read_text("utf-8").splitlines()}
    before = {r["id"]: r for r in json.loads(Path(a.before).read_text("utf-8"))}
    after = {r["id"]: r for r in json.loads(Path(a.after).read_text("utf-8"))}
    ok = True

    b_all = [i for i, q in qs.items() if q.get("answer_source") == "shared_series_chapter"]
    b = [i for i in b_all if any(f not in ("canopen", "cia402", "omx") for f in after[i]["route"])]
    gen = {i: general_with_key(after[i]) for i in b if general_with_key(after[i])}
    gen0 = {i: general_with_key(before[i]) for i in b if general_with_key(before[i])}
    hb = [i for i in b if hit(after[i], golds(qs[i]))]
    hb0 = [i for i in b if hit(before[i], golds(qs[i]))]
    print(f"dev_overlap B with a product in the route: {len(b)} of {len(b_all)}; apart: {sorted(set(b_all) - set(b))}")
    print(f"  general passage / row holding the question's key: after {len(gen)} {gen} (rule 0); before {len(gen0)} {sorted(gen0)}")
    print(f"  answer page in the passages: after {len(hb)}/{len(b)} (rule >= 8 of 9), before {len(hb0)}/{len(b)}; "
          f"after misses {sorted(set(b) - set(hb))}")
    for i in sorted(set(b_all) - set(b)):
        print(f"  recorded {i}: route {after[i]['route']}, general passages with the key {general_with_key(after[i])}, "
              f"answer page in the passages {hit(after[i], golds(qs[i]))}")
    ok &= not gen and len(hb) >= 8

    aa = [i for i, q in qs.items() if q.get("answer_source") == "product_manual"]
    ha, ha0 = [i for i in aa if hit(after[i], golds(qs[i]))], [i for i in aa if hit(before[i], golds(qs[i]))]
    lost = sorted(set(ha0) - set(ha))
    print(f"dev_overlap A ({len(aa)}): answer page in the passages after {len(ha)}, before {len(ha0)}; "
          f"lost {lost} (rule: none), gained {sorted(set(ha) - set(ha0))}")
    ok &= not lost

    dev = [i for i, q in qs.items() if i.startswith("mvp3-")]
    pas = [i for i in dev if qs[i]["expected_gate"] == "PASS"]
    hp, hp0 = [i for i in pas if hit(after[i], golds(qs[i]))], [i for i in pas if hit(before[i], golds(qs[i]))]
    lostp = sorted(set(hp0) - set(hp))
    changed = [i for i in dev if [p["chunk_id"] for p in after[i]["passages"]] != [p["chunk_id"] for p in before[i]["passages"]]]
    print(f"dev150 PASS ({len(pas)}): answer page in the passages after {len(hp)} (rule >= 115), before {len(hp0)}; "
          f"lost {lostp} (rule: none), gained {sorted(set(hp) - set(hp0))}")
    print(f"  dev150 questions whose passages changed: {len(changed)} {changed}")
    ok &= len(hp) >= 115 and not lostp
    cl = [i for i in dev if qs[i]["expected_gate"] == "CLARIFY"]
    still = [i for i in cl if after[i]["status"] == "clarify"]
    print(f"dev150 CLARIFY ({len(cl)}): still ask back {len(still)} (rule 14/14); not: {sorted(set(cl) - set(still))}")
    ok &= len(still) == len(cl)
    ab = [i for i in dev if qs[i]["expected_gate"] == "ABSTAIN"]
    asked, asked0 = [i for i in ab if after[i]["status"] == "clarify"], [i for i in ab if before[i]["status"] == "clarify"]
    print(f"dev150 ABSTAIN ({len(ab)}): asked back after {len(asked)} {asked}, before {len(asked0)} (C5 rule: not more)")
    print(f"  FT-3a ask-backs (gate series_differs) in dev150: {[i for i in dev if after[i]['gate'] == 'series_differs']}")
    ok &= len(asked) <= len(asked0)
    print("C6 + dev150 part of C5", "PASS" if ok else "NOT MET")


if __name__ == "__main__":
    main()
