#!/usr/bin/env python3
"""C-spec challenge item 4 on CPU: run 2's model outputs (all quote form) on the new sets' fact rows, checked three ways,
counted with eval/run3/assemble3.py table_facts:
  w1        DEXRAG_ROWPRINT=1 (W1 alone, run 2's ON: 164 printed of 191 kept table facts)
  c_no_w1   quote-form facts as C would check them without W1 beneath it (= OFF: the number check)
  c         DEXRAG_ROWNUM=1 as built (W1 beneath C on C's binding)
A quote-form table fact is what the model writes when it does not use a row tag, so `c` is the floor under C for such
facts and `c_no_w1` shows what dropping W1 would lose.

  DEXRAG_MVP=3 python eval/c_rownum/fallback.py --run /data/Dexmart/rag/gpu_job/run2/out --out FILE
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "eval" / "run3"), str(ROOT / "eval" / "run2"), str(ROOT / "eval" / "w1_rowprint")]
os.environ.setdefault("DEXRAG_MVP", "3")

import assemble3 as A3  # noqa: E402
import retrieve  # noqa: E402

A2 = A3.A2
WAYS = {"w1": {"DEXRAG_ROWPRINT": "1"}, "c_no_w1": {}, "c": {"DEXRAG_ROWNUM": "1"}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    qs = A2.questions([ROOT / f for f in A2.QUESTION_FILES])
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    rows = [r for _, r in A2.read_rows(a.run) if r.get("set") in A3.NEW_SETS and A2.path_of(r.get("fact") or {}) == "fact"]
    out, per = {}, []
    for way, env in WAYS.items():
        count = collections.Counter()
        for r in rows:
            saved = {k: os.environ.pop(k, None) for k in ("DEXRAG_ROWPRINT", "DEXRAG_ROWNUM")}
            os.environ.update(env)
            try:
                f = A2.fact_reply(qs[r["id"]], r["fact"], by_id, on=way == "w1")
            finally:
                for k, v in saved.items():
                    os.environ.pop(k, None)
                    if v is not None:
                        os.environ[k] = v
            c = A3.table_facts(f)
            count.update(c)
            per.append({"way": way, "id": r["id"], "set": r["set"], **c})
        out[way] = {"counts": dict(sorted(count.items())), "rate": A3.rate(count),
                    "printed": sum(count[k] for k in A3.PRINTED)}
    a.out.write_text(json.dumps({"fact_rows": len(rows), "ways": out}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(json.dumps({"fact_rows": len(rows), "ways": out}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
