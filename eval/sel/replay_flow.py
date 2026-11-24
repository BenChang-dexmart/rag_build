#!/usr/bin/env python3
"""Select-3: flow-level replay of GPU dev run 2 on CPU, for the rows whose flow controller chose selection.

  DEXRAG_MVP=3 python3 eval/sel/replay_flow.py run OUT.json --entails yes|no [--run gpu_job/dev2/out]
  DEXRAG_MVP=3 python3 eval/sel/replay_flow.py diff BEFORE.json AFTER.json
  DEXRAG_MVP=3 python3 eval/sel/replay_flow.py judge REPLAY.json      dev_sel / ai_dev rows through score_sel.judge
  DEXRAG_MVP=3 python3 eval/sel/replay_flow.py outcomes OUT.json      selection() on every dev question (score_sel's
                                                                      PARSE_SETS; products as ask_live passes them, entails yes)

The real code runs: flow.ask -> reason.ask_live(forced selection) -> reason.selection, with the controller's recorded
choice (ctl) and the recorded fact reply. Stubbed: the engine (products from the rule router, as
DemoEngine.retrieve_chunks returns them; _ask_fact returns the recorded fact reply, also for the call inside
ask_live) and the model (`entails` answers the given verdict; any other model call raises). entails=no reproduces a
GPU run where the model rejected every claim (dev run 2: ds-001, 018, 021, 023, 025, 027, 029 by their call counts);
entails=yes is the CPU scorer's setting. Rows with another choice (finish, sizing, diagnosis, ask_product, handoff,
business) do not reach selection() and are not replayed.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys
import threading
from pathlib import Path

os.environ.setdefault("DEXRAG_MVP", "3")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval/sel"))

import flow  # noqa: E402
import mvp4  # noqa: E402
import reason  # noqa: E402
import retrieve  # noqa: E402

SETS = ("dev_sel", "dev_overlap", "dev_proto", "dev_neg", "dev")
SUFFIX = " | further step"


class Engine:
    def __init__(self, rule, fact: dict, model: str):
        self.rule, self._fact, self.model_name, self.llm_model = rule, fact, model, model
        self.llm_url, self.lock, self.titles = "replay://", threading.RLock(), mvp4.titles()

    def retrieve_chunks(self, question: str):
        return list(self.rule.route(question)), [], []

    def _ask_fact(self, question: str, retrieved=None) -> dict:
        return copy.deepcopy(self._fact)


def run(out: Path, verdict: str, base: Path) -> None:
    def fake(messages, schema, *a, **k):
        if schema is not reason.VERDICT_SCHEMA:
            raise RuntimeError("replay: a model call other than entails")
        return json.dumps({"verdict": verdict})
    reason.endpoint_llm = fake
    rule = retrieve.Analyzer(retrieve.DEFAULT)
    rows = {}
    for name in SETS:
        for line in (base / name / "matrix.jsonl").read_text("utf-8").splitlines():
            r = json.loads(line)
            reply, fact = r["reply"], r.get("fact")
            ctl = reply.get("flow") or {}
            if ctl.get("next") != "selection" or not fact:
                continue
            ctl = {"next": "selection", "reason": ctl.get("reason", "").split(SUFFIX)[0]}
            q = r.get("question") or QUESTIONS[(r["set"], r["id"])]
            got = flow.ask(Engine(rule, fact, reply.get("model") or ""), q, fact=copy.deepcopy(fact), ctl=ctl)
            rows[f"{r['set']}/{r['id']}"] = {
                "question": q, "gpu_status": reply.get("status"), "gpu_reply": reply.get("reply"),
                "fact_status": fact.get("status"), "status": got.get("status"), "reply": got.get("reply"),
                "final": bool(got.get("final")), "kept_fact": got["flow"]["reason"].endswith("fact reply kept"),
                "route": got.get("route")}
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), "utf-8")
    n = len(rows)
    kept = sum(v["kept_fact"] for v in rows.values())
    clar = sorted(k for k, v in rows.items() if v["status"] == "clarify")
    print(f"replayed {n} selection rows (entails={verdict}); fact reply kept {kept}; ending in clarify {len(clar)}")
    print("  clarify:", " ".join(clar))


def questions() -> dict:
    """(set, id) -> question for every dev file the matrices name (the matrix rows carry no question text)."""
    files = {"dev_sel": "eval/sel/dev_sel.jsonl", "dev_overlap": "eval/overlap/dev_overlap.jsonl",
             "dev_proto": "eval/proto/dev_proto.jsonl", "dev_neg": "eval/proto/dev_neg.jsonl",
             "dev150": "eval/mvp3_dev.jsonl", "ai_dev": "eval/reason1/ai_dev.jsonl",
             "dev_g3": "eval/graph1/dev_g3.jsonl", "dev_g4": "eval/graph1/dev_g4.jsonl",
             "dev_g5": "eval/graph1/dev_g5.jsonl"}
    out = {}
    for name, path in files.items():
        for line in (ROOT / path).read_text("utf-8").splitlines():
            if line.strip():
                q = json.loads(line)
                out[(name, q["id"])] = q["question"]
    return out


def diff(a: Path, b: Path) -> None:
    A, B = json.loads(a.read_text("utf-8")), json.loads(b.read_text("utf-8"))
    changed = [k for k in A if (A[k]["status"], A[k]["reply"], A[k]["final"]) != (B[k]["status"], B[k]["reply"], B[k]["final"])]
    print(f"{len(changed)} of {len(A)} replayed rows change")
    for k in changed:
        x, y = A[k], B[k]
        print(f"- {k}: {x['status']}{'(final)' if x['final'] else ''} -> {y['status']}{'(final)' if y['final'] else ''}"
              f" | fact {x['fact_status']}")
        print(f"    before: {(x['reply'] or '')[:110]!r}")
        print(f"    after:  {(y['reply'] or '')[:110]!r}")


def judge(path: Path) -> None:
    import score_sel
    rows = json.loads(path.read_text("utf-8"))
    keys = {f"{q['set']}/{q['id']}": q for q in score_sel.items()}
    tally: dict = {"R1": 0, "R2": 0, "R4": 0, "FN": 0, "clarify": 0}
    verdicts: dict = {}
    for k, v in rows.items():
        if k not in keys:
            continue
        if v["status"] == "clarify":
            tally["clarify"] += 1
        try:
            j = score_sel.judge(keys[k], {"status": v["status"], "reply": v["reply"] or "", "handoff": v["final"]})
        except ValueError:  # a fact-route line naming a model that score_sel does not classify (kept, not dropped)
            verdicts.setdefault("unscorable", []).append(k.split("/")[1])
            continue
        tally["R1"] += bool(j["extra"])
        tally["R2"] += bool(j["r2"])
        tally["R4"] += bool(j["r4"])
        tally["FN"] += bool(j["fn"])
        verdicts.setdefault(j["verdict"], []).append(k.split("/")[1])
    print(json.dumps(tally), {x: len(ids) for x, ids in sorted(verdicts.items())})
    for x, ids in sorted(verdicts.items()):
        print(f"  {x}: {' '.join(ids)}")


def outcomes(out: Path) -> None:
    """What selection() returns for every dev question if the flow controller picked selection, and whether the
    question is a selection request: the route-change list beside the GPU replay (which covers only picked rows)."""
    import score_sel
    rule = retrieve.Analyzer(retrieve.DEFAULT)
    rows = {}
    for name, path in score_sel.PARSE_SETS:
        for line in (ROOT / path).read_text("utf-8").splitlines():
            if not line.strip():
                continue
            q = json.loads(line)
            products, _ = score_sel.products_for(q["question"], rule)
            got = reason.selection(q["question"], score_sel.yes, products)
            rows[f"{name}/{q['id']}"] = {"status": got["status"], "final": bool(got.get("final")), "reply": got["reply"],
                                         "request": bool(getattr(reason, "selection_request", lambda _: None)(q["question"]))}
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), "utf-8")
    print(f"wrote {len(rows)} selection() outcomes")


QUESTIONS: dict = {}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("run", "diff", "judge", "outcomes"))
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--entails", choices=("yes", "no"), default="no")
    ap.add_argument("--run", type=Path, default=ROOT / "gpu_job/dev2/out")
    a = ap.parse_args()
    if a.cmd == "run":
        QUESTIONS.update(questions())
        run(a.paths[0], a.entails, a.run)
    elif a.cmd == "diff":
        diff(*a.paths)
    elif a.cmd == "outcomes":
        outcomes(a.paths[0])
    else:
        judge(a.paths[0])
