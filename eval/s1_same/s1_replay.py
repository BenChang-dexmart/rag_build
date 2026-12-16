#!/usr/bin/env python3
"""S1 same-value fix (docs/briefs/2026-12-16/noprod_clarify_diag.md): every stored S1-path row of a run, decided again
on CPU by this tree's infer_scope.s1_reply from the row's own trace (the model's raw output, the passages it saw), and
compared with the stored gate and reply. Also lists the W2 one_series rows (they never reach s1_reply).

  DEXRAG_MVP=3 python eval/s1_same/s1_replay.py --run /data/Dexmart/rag/gpu_job/run2/out --out FILE

Writes one JSON line per S1 row: id, set, stored gate / status, replayed gate / status, reply_same (the fact reply
s1_reply gives against the stored fact reply), and a summary line on stdout."""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "eval" / "run2"), str(ROOT / "eval" / "w1_rowprint")]
os.environ.setdefault("DEXRAG_MVP", "3")

import assemble as A2  # noqa: E402
import infer_scope  # noqa: E402
import mvp4  # noqa: E402
import retrieve  # noqa: E402
import scope  # noqa: E402
import truth_check  # noqa: E402


def groups_of(names: list[str], ps: list[dict]) -> list[frozenset]:
    """The searched groups back from their stored display names (s1_group_name, zh)."""
    products, _ = infer_scope.s1_families()
    cands = [frozenset({f}) for f in products] + [scope.passage_scope(p) for p in ps] + [frozenset()]
    by_name: dict[str, frozenset] = {}
    for g in cands:
        by_name.setdefault(infer_scope.s1_group_name(g, "zh"), g)
    return [by_name[n] for n in names]


def replay(question: str, fact: dict, by_id: dict) -> tuple[dict, str]:
    """demo/server.py _ask_fact's S1 branch after the model call, on the recorded raw output and passages."""
    tr = fact["trace"]
    ps = A2.passages(tr, by_id)
    if not scope.named(question, []):
        import series_check
        series = series_check.verdict(question)
        if series:
            ps = series_check.mark_same(ps, series)
    raw = tr.get("llm_raw")
    ans = mvp4.answer({"id": "live", "question": question}, {"text": raw}, ps, route="s1")
    ans = truth_check.gate(None, question, ans)
    ans, gate, _detail = infer_scope.s1_reply(question, raw, ans, ps, groups_of(tr["s1"]["searched_groups"], ps))
    return ans, gate


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    if os.environ.get("DEXRAG_S1") not in (None, "1") or os.environ.get("DEXRAG_TRUTH1"):
        sys.exit("refused: DEXRAG_S1 and DEXRAG_TRUTH1 as the run (unset)")
    qs = A2.questions([ROOT / f for f in A2.QUESTION_FILES])
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    out, count, one = [], collections.Counter(), []
    for _name, r in A2.read_rows(a.run):
        fact = r.get("fact") or {}
        tr = fact.get("trace") or {}
        if tr.get("gate") == "one_series":
            one.append(r["id"])
        if "s1" not in tr:
            continue
        ans, gate = replay(qs[r["id"]], fact, by_id)
        rec = {"id": r["id"], "set": r.get("set"), "stored_gate": tr["gate"], "stored_status": fact["status"],
               "gate": gate, "status": ans["status"], "reply_same": ans["reply"] == fact["reply"]}
        out.append(rec)
        count[f"{rec['stored_gate']} -> {gate}" + ("" if rec["reply_same"] else " (reply differs)")] += 1
    a.out.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out), "utf-8")
    print(json.dumps({"s1_rows": len(out), "transitions": dict(sorted(count.items())), "one_series_rows": len(one),
                      "one_series_ids_in_s1": sorted(set(one) & {x["id"] for x in out})}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
