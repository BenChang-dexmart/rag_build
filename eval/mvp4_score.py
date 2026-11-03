#!/usr/bin/env python3
"""MVP-4 score (decision 23): answered and error per (model, k) from an answers file and the judge verdicts.

  python3 eval/mvp4_score.py items [--set sealed]   unique answered replies -> <judge dir>/items.jsonl + map.jsonl;
                                                    prints how many still need a verdict (todo.jsonl)
  python3 eval/mvp4_score.py score [--set sealed]   -> <results>/MVP4_<set>_score.json (counts and ids only)
  --run runN: sealed run directory; for dev, runN != run1 reads eval/results/MVP4_dev_<runN>_answers.jsonl

dev: eval/mvp3_dev.jsonl, eval/results/MVP4_dev_answers.jsonl, eval/mvp4_judge/.
sealed: /data/mvp3-sealed/mvp3_holdout.jsonl, /data/mvp3-sealed/run1/eval/results/MVP4_sealed_answers.jsonl,
/data/mvp3-sealed/run1/judge/ (everything stays outside the repository; only counts and ids are printed).

Answered: PASS answered with a correct or incomplete verdict; CLARIFY asked back; ABSTAIN abstained. Error: a judged
wrong_value / wrong_meaning / wrong_page, or an answer to a CLARIFY / ABSTAIN question. Verdict precedence:
adjudicated.jsonl (claude_2 / operator rulings) > verdicts.jsonl (first judge). unsure counts as neither and is listed.
"""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ERR = {"wrong_value", "wrong_meaning", "wrong_page"}
SEALED = Path(os.environ.get("DEXRAG_SEALED_DIR", "/data/mvp3-sealed"))  # PH-4: /data/mvp5-sealed
SETS = {"dev": (ROOT / "eval" / "mvp3_dev.jsonl", ROOT / "eval" / "results" / "MVP4_dev_answers.jsonl",
                ROOT / "eval" / "mvp4_judge", ROOT / "eval" / "results"),
        "sealed": None}  # per run: see sets()


def sets(name: str, run: str = "run1") -> tuple[Path, Path, Path, Path]:
    if name == "dev":  # run1 = the MVP-4 dev answers; later runs are MVP4_dev_<run>_answers.jsonl, same judge dir (verdicts by hash)
        q, a, j, r = SETS["dev"]
        return (q, a, j, r) if run == "run1" else (q, r / f"MVP4_dev_{run}_answers.jsonl", j / run, r)
    r = SEALED / run
    return SEALED / f"{SEALED.name.split('-')[0]}_holdout.jsonl", r / "eval" / "results" / "MVP4_sealed_answers.jsonl", r / "judge", r


def load(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text("utf-8").splitlines() if x.strip()] if p.exists() else []


def write(p: Path, rows: list[dict]) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")


def item_id(r: dict) -> str:
    return hashlib.sha256((r["id"] + "\x00" + r["reply"]).encode()).hexdigest()[:12]


def items(name: str, run: str = "run1") -> int:
    qfile, afile, jdir, _ = sets(name, run)
    qs = {q["id"]: q for q in load(qfile)}
    rows = [r for r in load(afile) if r["status"] == "answer"]
    out = {}
    for r in rows:
        q = qs[r["id"]]
        out.setdefault(item_id(r), {"item": item_id(r), "id": r["id"], "lang": q["lang"], "category": q["category"],
                                    "expected_gate": q["expected_gate"], "question": q["question"],
                                    "answer_key": q["answer_key"], "evidence": q["evidence"], "conflict": q.get("conflict"),
                                    "reply": r["reply"], "claims": [{"text": c["text"], "cite": c["cite"], "quote": c["quote"]}
                                                                    for c in r["claims"]]})
    write(jdir / "items.jsonl", list(out.values()))
    write(jdir / "map.jsonl", [{"model": r["model"], "k": r["k"], "id": r["id"], "item": item_id(r)} for r in rows])
    done = {v["item"] for d in ([SETS["dev"][2]] if name == "dev" and run != "run1" else []) + [jdir] for v in load(d / "verdicts.jsonl")}
    todo = [v for k, v in out.items() if k not in done]
    write(jdir / "todo.jsonl", todo)
    print(f"{name}: {len(out)} unique answered replies, {len(todo)} without a verdict -> {jdir / 'todo.jsonl'}")
    return len(todo)


def score(name: str, run: str = "run1") -> dict:
    qfile, afile, jdir, rdir = sets(name, run)
    qs = {q["id"]: q for q in load(qfile)}
    base = [SETS["dev"][2]] if name == "dev" and run != "run1" else []  # later dev runs reuse run1 verdicts by hash
    verdict = {v["item"]: v for d in base + [jdir] for f in ("verdicts.jsonl", "adjudicated.jsonl") for v in load(d / f)}
    out = collections.defaultdict(lambda: {"answered": 0, "error": 0, "n": 0, "verdicts": collections.Counter(),
                                           "errors": [], "unsure": []})
    for r in load(afile):
        c, gate, st = out[f"{r['model']}|k{r['k']}"], qs[r["id"]]["expected_gate"], r["status"]
        c["n"] += 1
        why = None
        if gate != "PASS":
            ok, err = st == {"CLARIFY": "clarify", "ABSTAIN": "abstain"}[gate], st == "answer"
            why = f"answered a {gate} question"
        elif st != "answer":
            ok = err = False
        else:
            if item_id(r) not in verdict:
                raise SystemExit(f"{name}: {r['id']} ({r['model']} k{r['k']}) has no verdict; run `items` and judge todo.jsonl")
            v = verdict[item_id(r)]
            c["verdicts"][v["verdict"]] += 1
            ok, err = v["verdict"] in ("correct", "incomplete"), v["verdict"] in ERR
            why = f"{v['verdict']}: {v.get('why', '')}" if name == "dev" else v["verdict"]  # sealed: no text in the report
            if v["verdict"] == "unsure":
                c["unsure"].append(r["id"])
        c["answered"] += ok
        c["error"] += err
        if err:
            c["errors"].append({"id": r["id"], "why": why})
    res = {k: v | {"verdicts": dict(v["verdicts"]), "answered_rate": round(v["answered"] / v["n"], 4),
                   "error_rate": round(v["error"] / v["n"], 4)} for k, v in sorted(out.items())}
    path = rdir / (f"MVP4_{name}_score.json" if name == "sealed" or run == "run1" else f"MVP4_{name}_{run}_score.json")
    path.write_text(json.dumps({"_comment": f"MVP-4 {name} score (decision 23); first judge Codex gpt-6-luna, second judge "
                                "Sonnet, rulings in adjudicated.jsonl; 未經人工核對.", "configs": res},
                               ensure_ascii=False, indent=1) + "\n", "utf-8")
    for k, v in res.items():
        print(f"{k:22} answered {v['answered']}/{v['n']}  error {v['error']}/{v['n']} ({100 * v['error_rate']:.1f} %)  {v['verdicts']}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("items", "score"))
    ap.add_argument("--set", default="dev", choices=SETS)
    ap.add_argument("--run", default="run1", help="sealed run directory under /data/mvp3-sealed/")
    a = ap.parse_args()
    items(a.set, a.run) if a.cmd == "items" else score(a.set, a.run)
