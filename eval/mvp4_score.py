#!/usr/bin/env python3
"""MVP-4 dev score (decision 23): answered and error per (model, k) from MVP4_dev_answers.jsonl and the judge verdicts.

  python3 eval/mvp4_score.py      -> eval/results/MVP4_dev_score.json

Answered: PASS answered with a correct or incomplete verdict; CLARIFY asked back; ABSTAIN abstained. Error: a judged
wrong_value / wrong_meaning / wrong_page, or an answer to a CLARIFY / ABSTAIN question. unsure counts as neither and is
listed for the operator.
"""
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
J = ROOT / "eval" / "mvp4_judge"
ERR = {"wrong_value", "wrong_meaning", "wrong_page"}


def load(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text("utf-8").splitlines() if x.strip()]


def score() -> dict:
    qs = {q["id"]: q for q in load(ROOT / "eval" / "mvp3_dev.jsonl")}
    verdict = {v["item"]: v for v in load(J / "verdicts.jsonl")}
    item = {(r["model"], r["k"], r["id"]): r["item"] for r in load(J / "map.jsonl")}
    if missing := set(item.values()) - verdict.keys():
        raise SystemExit(f"{len(missing)} judged items have no verdict")
    out = collections.defaultdict(lambda: {"answered": 0, "error": 0, "n": 0, "verdicts": collections.Counter(),
                                           "errors": [], "unsure": []})
    for r in load(ROOT / "eval" / "results" / "MVP4_dev_answers.jsonl"):
        c, gate, st = out[f"{r['model']}|k{r['k']}"], qs[r["id"]]["expected_gate"], r["status"]
        c["n"] += 1
        if gate != "PASS":
            ok = st == {"CLARIFY": "clarify", "ABSTAIN": "abstain"}[gate]
            err = st == "answer"
            v = None if not err else f"answered a {gate} question"
        elif st != "answer":
            ok = err = False
            v = None
        else:
            v = verdict[item[(r["model"], r["k"], r["id"])]]["verdict"]
            c["verdicts"][v] += 1
            ok, err = v in ("correct", "incomplete"), v in ERR
            if v == "unsure":
                c["unsure"].append(r["id"])
        c["answered"] += ok
        c["error"] += err
        if err:
            c["errors"].append({"id": r["id"], "why": v if gate != "PASS" else
                                f"{v}: {verdict[item[(r['model'], r['k'], r['id'])]]['why']}"})
    res = {k: v | {"verdicts": dict(v["verdicts"]), "answered_rate": round(v["answered"] / v["n"], 4),
                   "error_rate": round(v["error"] / v["n"], 4)} for k, v in sorted(out.items())}
    path = ROOT / "eval" / "results" / "MVP4_dev_score.json"
    path.write_text(json.dumps({"_comment": __doc__.strip().splitlines()[0] + " Judge: Codex gpt-6-luna (high), blind to "
                                "model and k; 未經人工核對.", "configs": res}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    for k, v in res.items():
        print(f"{k:22} answered {v['answered']}/{v['n']}  error {v['error']}/{v['n']} ({100 * v['error_rate']:.1f} %)  {v['verdicts']}")
    return res


if __name__ == "__main__":
    score()
