"""Fix round, item 甲: the controller before (prompt v2) and after (v3, with ask_condition) on the stored fact replies.

  python -m eval.fixround.controller input OUT.jsonl          CPU: the 1128 questions with this tree's fact replies
  bash gpu_value.sh --dry-run --only v1 --controller          prints the GPU session's commands, starts nothing
  bash gpu_value.sh --only v1 --controller [HH:MM] [cap min]  the GPU session: both prompts on every question, then it
                                                              shuts the host down (deadline and cap as gpu_value.sh)
  python -m eval.fixround.controller report /data/gate5-sealed/run/fix/controller/v1/replay/matrix.jsonl
                                                              CPU: the counts of line L5

The session runs `run` against vLLM. Its rows hold text of G5 questions (the model's reasons), so they are fetched below
the G5 folder (controller-out of reader.py); input files and --out belong there too.
A row: {id, set, ask, status, h1, stored, old, new, wall_s}. ask: the key says to ask back. h1: the hand-off takes this
fact reply before the controller, so neither prompt is run and old and new are null. stored: the choice in the G5 run, null
where there is none; old against stored shows how much one prompt moves by itself."""
import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

TARGETS = ("G5f-134", "G5f-171", "G5f-318", "G5f-370")  # L5: at least three of these fire
NEW = "ask_condition"
FAILED = {"controller_failed": "errors", "parse_failed": "parse_error"}


def read(path):
    return [json.loads(x) for x in Path(path).read_text("utf-8").splitlines() if x.strip()]


def write(path, rows):
    with Path(path).open("x", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def build(out):
    from eval.fixround import replay
    r, rows = replay.r, []
    with r.assemble.other_index(Path.cwd()) as chunks, \
         r.patch.object(r.assemble.retrieve.benchmark, "CHUNKS", Path.cwd() / "index_mvp3/chunks.jsonl"):
        for name, (matrix, questions) in replay.SETS.items():
            qs = {q["id"]: q for q in read(questions)}
            stored = {x["id"]: x["reply"]["flow"]["next"] for x in read(matrix) if "reason" in x["reply"]["flow"]} if name == "g5" else {}
            for i, fact, reply, _ in replay.replayed(name, chunks):
                q = qs[i]
                rows.append({"id": i, "set": name, "question": q["question"], "stored": stored.get(i),
                             "ask": q.get("cat") == "clarify" or q.get("category") == "clarify" or q.get("expected_gate") == "CLARIFY",
                             "h1": "handoff" in reply, "fact": {k: fact[k] for k in ("status", "reply", "claims")}})
    write(out, rows)
    print(json.dumps({"rows": len(rows), "to the controller": sum(not r["h1"] for r in rows)}))


def both(row, engine, deadline):
    import flow
    out = {k: row[k] for k in ("id", "set", "ask", "h1", "stored")} | {"status": row["fact"]["status"], "old": None, "new": None}
    start = time.time()
    if not row["h1"]:
        for name, prompt in (("old", flow.PROMPT_V2), ("new", flow.PROMPT_V3)):
            if time.time() >= deadline:
                return None
            out[name] = flow.control(engine, row["question"], row["fact"], prompt)
    return out | {"wall_s": round(time.time() - start, 4)}


def run(a):
    """matrix.jsonl and summary.json as eval.replay.replay writes them, for reader.run_group."""
    rows = read(a.input)
    engine = SimpleNamespace(model_name=a.model, llm_model=a.model, llm_url=a.base_url)  # no template of its own: thinking off
    a.out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(a.concurrency) as pool:
        done = [r for r in pool.map(lambda r: both(r, engine, a.deadline), rows) if r]
    write(a.out / "matrix.jsonl", done)
    total = dict.fromkeys(("errors", "parse_error", "truncated", "missing"), 0) | {"total": len(rows), "not_run": len(rows) - len(done)}
    for r in done:
        for ctl in (r["old"], r["new"]):
            if ctl and ctl["reason"] in FAILED:
                total[FAILED[ctl["reason"]]] += 1
    (a.out / "summary.json").write_text(json.dumps({"ALL": total}, indent=2) + "\n", "utf-8")
    print(json.dumps(total))
    if total["errors"] or total["parse_error"]:
        raise SystemExit("some controller calls failed: their choice is finish")


def report(rows):
    """L5. The 10 % is over the answered questions whose key does not say to ask back and that reach the controller."""
    run_ = [r for r in rows if not r["h1"]]
    fired = {r["id"] for r in run_ if r["new"]["next"] == NEW}
    plain = [r["id"] for r in run_ if r["status"] == "answer" and not r["ask"]]
    extra = [i for i in plain if i in fired]
    other = [(r["id"], r["old"]["next"], r["new"]["next"]) for r in run_
             if r["old"]["next"] != r["new"]["next"] and not (r["old"]["next"] == "finish" and r["new"]["next"] == NEW)]
    targets = [i for i in TARGETS if i in fired]
    failed = [r["id"] for r in run_ if {r["old"]["reason"], r["new"]["reason"]} & set(FAILED)]
    return {"rows": len(rows), "h1_exits": len(rows) - len(run_), "failed_calls": failed, "targets_fired": targets,
            "ask_back_fired": sorted(fired - set(extra)), "other_answered": len(plain), "other_answered_fired": extra,
            "other_answered_pct": round(100 * len(extra) / len(plain), 2) if plain else None, "other_changes": other,
            "old_differs_from_stored": [r["id"] for r in run_ if r["stored"] and r["stored"] != r["old"]["next"]],
            "L5": len(targets) >= 3 and len(extra) * 10 <= len(plain) and len(other) <= 11 and not failed}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("input").add_argument("out", type=Path)
    sub.add_parser("report").add_argument("matrix", type=Path)
    p = sub.add_parser("run")
    for name, kind in (("--input", Path), ("--base-url", str), ("--model", str), ("--deadline", int), ("--out", Path)):
        p.add_argument(name, type=kind, required=True)
    p.add_argument("--concurrency", type=int, default=8)
    a = ap.parse_args()
    if a.cmd == "input":
        build(a.out)
    elif a.cmd == "run":
        run(a)
    else:
        print(json.dumps(report(read(a.matrix)), indent=1))


if __name__ == "__main__":
    main()
