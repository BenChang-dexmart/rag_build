#!/usr/bin/env python3
"""Flow-1 step 2 item 13 (Fable 11-11): the dev run replayed on CPU through the real flow.ask — no model, no index.

  python3 eval/flow1/step2_replay.py --run /data/Dexmart/rag/gpu_job/flow1s2/out --out DIR

The dev run's layout: step flow = v1 through engine.ask, step flow2 = v2 on v1's fact reply. For each question the
stored fact reply (flow row, `fact`), v2's stored choice (flow2 row, reply["flow"]) and, where a further step ran for
v2 (a flow2 row without same_as_flow) or for v1 with the same choice (same_as_flow: the flow row's reply), that stored
further-step reply, served by a stand-in for reason.ask_live, go through flow.ask(engine, question, fact=, ctl=).
Writes DIR/matrix.jsonl (the flow and flow2 rows, then one flow3 row per question) and DIR/replay.json. Every flow3
reply must equal v2's stored reply in status and text, except the rule rows (fact route asked back, the further step
gave no answer), which must equal the stored fact reply. Exit 1 when any row differs otherwise.
"""
from __future__ import annotations

import argparse
import json
import sys
import types
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import controller  # noqa: E402,F401  (puts the engine — this checkout — on the path)
import flow  # noqa: E402
import matrix  # noqa: E402
import reason  # noqa: E402


def served(base: dict, v2: dict) -> dict | None:
    """The further-step reply the dev run stored for v2's choice, without the fields flow.ask adds; None when v2's
    choice runs no further step. A stored reply that is not a further step's (a kept fact reply) cannot be served."""
    if v2["reply"]["flow"]["next"] not in flow.FURTHER:
        return None
    stored = base["reply"] if v2.get("same_as_flow") else v2["reply"]
    if "fact" not in stored:
        raise LookupError(f"{v2['id']}: no stored further-step reply")
    return {k: v for k, v in stored.items() if k not in ("fact", "flow")}


def replay(rows: dict, qs: list[dict]) -> tuple[list[dict], dict]:
    """(flow3 rows, result). rows = matrix.read_rows of the dev run."""
    out, rule, differs, missing = [], [], [], []
    for q in qs:
        base, v2 = rows.get((q["id"], "flow")), rows.get((q["id"], "flow2"))
        if not base or not v2:
            missing.append(q["id"])
            continue
        fact, ctl = base["fact"], v2["reply"]["flow"]
        try:
            further = served(base, v2)
        except LookupError:
            missing.append(q["id"])
            continue

        def ask_live(engine, question, **kw):
            assert kw.get("forced") == (flow.FURTHER[ctl["next"]], False), kw
            return json.loads(json.dumps(further))

        with patch.object(reason, "ask_live", ask_live), \
                patch.object(reason, "endpoint_llm", side_effect=AssertionError("no model in the replay")):
            reply = flow.ask(types.SimpleNamespace(), q["question"], fact=fact, ctl=ctl)
        # chosen from the inputs, before looking at the output: the rule's new case (item 13, Fable 11-11)
        is_rule = further is not None and further.get("status") != "answer" and fact.get("status") == "clarify"
        want = fact if is_rule else v2["reply"]
        got = (reply.get("status"), reply.get("reply"))
        if is_rule:
            rule.append(q["id"])
        # the `fact` field tells a further step's reply from a kept fact reply even when the two texts are equal
        # (g4d-023: fact abstain and further abstain with the same sentence; code review round 3)
        if (got != (want.get("status"), want.get("reply")) or ("fact" in reply) != (not is_rule and "fact" in want)
                or "further step failed" in reply["flow"]["reason"]):
            differs.append({"id": q["id"], "got": got[0], "want": want.get("status"), "rule": is_rule})
        out.append({"id": q["id"], "set": q["set"], "step": "flow3", "phase": 8, "reply": reply, "replay": True,
                    "rule": is_rule, "wall_s": v2["wall_s"], "llm_calls": v2["llm_calls"],  # latency as flow2's: same steps
                    **({"same_as_flow": True} if v2.get("same_as_flow") else {})})
    return out, {"rows": len(out), "equal": len(out) - len(differs), "rule_rows": rule, "differs": differs,
                 "missing": missing, "flow_py": flow.__file__}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    rows = matrix.read_rows(a.run / "matrix.jsonl")
    flow3, result = replay(rows, matrix.questions())
    a.out.mkdir(parents=True, exist_ok=True)
    kept = [r for r in rows.values() if r["step"] in ("flow", "flow2")]
    (a.out / "matrix.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept + flow3), "utf-8")
    matrix.atomic(a.out / "replay.json", result)
    print(f"flow.py {result['flow_py']}; {result['rows']} rows, equal {result['equal']}; rule rows {result['rule_rows']}; "
          f"differ {result['differs']}; missing {result['missing']}")
    if result["differs"] or result["missing"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
