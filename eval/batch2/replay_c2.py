"""Batch-2 c2 replay: the number-check layer on replies the GPU runs left behind (no generation, CPU).

  DEXRAG_MVP=3 python3 eval/batch2/replay_c2.py gpu_job/gate2/dev/out/matrix.jsonl gpu_job/upd1/out/matrix.jsonl

For every claim a run dropped with "numbers not in quote": does its text write a formula (mvp4.formulas), and if it
does, does mvp4.check keep it on its stored quote and the question? Fact-route drops
in reply.trace.dropped carry no quote (demo/server.py keeps reason / passage / cite / text only), so for them only the
formula test can run; a claim with no written formula stays dropped under the new rule whatever its quote was.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import mvp4  # noqa: E402


def drops(row: dict):
    for d in (row["reply"].get("trace") or {}).get("dropped") or []:
        yield "fact", {"text": d.get("text") or "", "quote": None}, d.get("reason", "")
    for d in row["reply"].get("dropped") or []:
        cl = d.get("claim") if isinstance(d.get("claim"), dict) else {}
        yield "reasoning", {"text": cl.get("text") or "", "quote": cl.get("quote")}, d.get("reason", "")


def main(files: list[str]) -> None:
    qs = {}
    for f in ("eval/mvp3_dev.jsonl", "eval/reason1/ai_dev.jsonl", "eval/graph1/dev_g3.jsonl",
              "eval/graph1/dev_g4.jsonl", "eval/graph1/dev_g5.jsonl"):
        for line in Path(f).read_text("utf-8").splitlines():
            if line.strip():
                q = json.loads(line)
                qs[q["id"]] = q["question"]
    total = released = 0
    for f in files:
        print(f"## {f}")
        for line in Path(f).read_text("utf-8").splitlines():
            row = json.loads(line)
            for route, cl, reason in drops(row):
                if not str(reason).startswith("numbers not in quote"):
                    continue
                total += 1
                fs = mvp4.formulas(cl["text"])
                if not fs:
                    verdict = "no written formula -> still dropped"
                elif cl["quote"] is None:
                    verdict = f"formula {[x['span'] for x in fs]} but no stored quote -> not replayable"
                else:
                    # the product check itself, on a passage that is just the stored quote (page lookup stubbed)
                    claim = {"text": cl["text"], "passage": 1, "quote": cl["quote"]}
                    with patch.object(mvp4, "cite_of", return_value=("replay", 1, 1)):
                        res = mvp4.check(claim, [{"doc_id": "replay", "pages": [1, 1], "text": cl["quote"]}],
                                         qs.get(row["id"], ""))
                    ok = not isinstance(res, str)
                    released += ok
                    verdict = (f"released {claim.get('computed')}" if ok else f"{res} -> still dropped")
                print(f"{row['set']}\t{row['id']}\t{route}\t{reason}\t{verdict}\t{cl['text'][:90]}")
    print(f"\nnumber drops: {total}; dropped -> released: {released}")


if __name__ == "__main__":
    main(sys.argv[1:])
