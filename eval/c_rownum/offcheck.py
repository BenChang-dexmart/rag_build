#!/usr/bin/env python3
"""C acceptance 1 (DEXRAG_ROWNUM unset = cand2): on the saved GPU run-2 model outputs, per flow row of the run, the OFF
reply rebuilt on CPU (eval/run2/assemble.py: mvp4.answer on trace.llm_raw over the recorded passages, then the W2 /
inferred lead and flow.ask's recorded last step), whether it equals the stored reply, and the sha256 of the fact
route's request as demo/server.py would send it (messages + schema). Run it in two trees and compare the files:

  DEXRAG_MVP=3 python eval/c_rownum/offcheck.py --run /data/Dexmart/rag/gpu_job/run2/out --out FILE

Works in a tree without C (no mvp4.fact_schema / messages(rows=)): the request is then mvp4.messages + mvp4.SCHEMA.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "eval" / "run2")]
os.environ.setdefault("DEXRAG_MVP", "3")
if os.environ.get("DEXRAG_ROWNUM") or os.environ.get("DEXRAG_ROWPRINT") not in (None, "0"):
    sys.exit("refused: DEXRAG_ROWNUM must be unset and DEXRAG_ROWPRINT unset or 0 (the OFF version)")

import assemble  # noqa: E402
import mvp4  # noqa: E402
import retrieve  # noqa: E402


def sha(x) -> str:
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    qs = assemble.questions([ROOT / f for f in assemble.QUESTION_FILES])
    rows = assemble.read_rows(a.run)
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    out, _ = assemble.assemble(rows, qs, by_id)
    schema = getattr(mvp4, "fact_schema", lambda: mvp4.SCHEMA)()
    req = {}
    for _, r in rows:
        fact = r.get("fact") or {}
        if assemble.path_of(fact) == "fact" and "llm_raw" in (fact.get("trace") or {}):
            ps = assemble.fact_reply(qs[r["id"]], fact, by_id, on=False)["ps"]
            req[r["id"]] = sha({"messages": mvp4.messages(qs[r["id"]], ps), "schema": schema})
    a.out.write_text("".join(json.dumps({"id": x["id"], "set": x["set"], "path": x["path"], "status": x["status"],
                                         "off_sha": None if x["off"] is None else sha(x["off"]),
                                         "request_sha": req.get(x["id"])}, ensure_ascii=False) + "\n"
                             for x in sorted(out, key=lambda x: x["id"])), "utf-8")
    print(json.dumps({"rows": len(out), "off_mismatch": sorted(x["id"] for x in out if x["status"] == "off_mismatch"),
                      "fact_requests": len(req)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
