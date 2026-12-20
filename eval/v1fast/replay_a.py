"""A3: the stored fact replies and controller choices of the 180 development questions (gpu_job/e2e) through flow.ask.

  python3 eval/v1fast/replay_a.py [--out eval/v1fast/replay_a.json]

Environment as the run's provenance. The controller's choice is the stored flow.next / flow.reason without the notes
flow.ask added. A row the H1 exit took on the fact reply has no stored choice and must not need one: asking for it, or
calling reason.ask_live, stops the replay. Compared with the stored reply: text, status, flow.next."""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
from pathlib import Path

os.environ.update(DEXRAG_HR="1", DEXRAG_EVCTX="1", DEXRAG_EVQUOTE="1", DEXRAG_MVP="3", DEXRAG_TWIN="0", DEXRAG_ROUTE="rule")
HERE = Path(__file__).resolve().parent  # a script only: nothing imports it
sys.path.insert(0, str(HERE.parents[1]))
import flow  # noqa: E402
import reason  # noqa: E402

sys.path.insert(0, str(HERE))
from cpu_scores import dev_questions  # noqa: E402

RUN = Path("/data/Dexmart/rag/gpu_job/e2e/out")


class Engine:
    model_name = llm_model = "replay"
    llm_url = "replay://"
    replay = None

    def _ask_fact(self, question):
        raise AssertionError("the fact route ran")


def refuse(what):
    def call(*a, **k):
        raise AssertionError(what)
    return call


def main(out: Path) -> None:
    reason.endpoint_llm = refuse("a model was called")
    live = []
    reason.ask_live = lambda *a, **k: live.append(a[1]) or {"status": "abstain", "reply": "ask_live", "claims": []}
    flow.choose = refuse("no stored controller choice")
    qs, rows = dev_questions(), []
    for part in ("e2e", "preflight"):
        for line in (RUN / part / "matrix.jsonl").read_text("utf-8").splitlines():
            r = json.loads(line)
            old = r["reply"]
            ctl = None if "handoff" in old else {"next": old["flow"]["next"], "reason": old["flow"]["reason"].split(" | further step")[0]}
            new = flow.ask(Engine(), qs[r["id"]], fact=json.loads(json.dumps(r["fact"])), ctl=ctl)
            rows.append({"id": r["id"], "choice": ctl and ctl["next"], "fact": r["fact"]["status"], "h1": ctl is None,
                         "next": [old["flow"]["next"], new["flow"]["next"]], "status": [old["status"], new["status"]],
                         "text_same": old["reply"] == new["reply"],
                         **({} if old["reply"] == new["reply"] else {"old": old["reply"], "new": new["reply"]})})
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print("rows", len(rows), "H1 exits", sum(r["h1"] for r in rows), "choices", dict(collections.Counter(r["choice"] for r in rows)))
    print("ask_live calls", len(live))
    print("reply text changed:", [r["id"] for r in rows if not r["text_same"]])
    print("status changed:", [(r["id"], *r["status"]) for r in rows if len(set(r["status"])) > 1])
    print("flow.next changed:", [(r["id"], *r["next"]) for r in rows if len(set(r["next"])) > 1])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE / "replay_a.json")
    main(ap.parse_args().out)
