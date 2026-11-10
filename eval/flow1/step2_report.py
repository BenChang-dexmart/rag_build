#!/usr/bin/env python3
"""Flow-1 step 2 item 18: the report of the single-entry session, offline (no judge here).

  python3 eval/flow1/step2_report.py --run gpu_job/flow1s2/out --step1 /data/Dexmart/rag/gpu_job/flow1 --out DIR [--dev-run]

Reads the session's matrix.jsonl and step 1's files (out/matrix.jsonl, composed/replies.jsonl,
composed/judge_items.jsonl, judge/J*_p*.jsonl). Layout of the steps: flow = the chosen version (v2 + the item 13 rule)
through engine.ask, flow2 = the reference (v1) on the flow row's fact reply. --dev-run reads the 11-11 dev run instead:
flow = v1 through engine.ask, flow2 = v2 as measured on v1's fact reply, flow3 (when present) = v2 + rule, the CPU
replay of step2_replay.py. Writes report.json, report.md and judge_items.jsonl (each distinct reply that has no step 1
verdict for the same id and text, once, with no version name). A reply whose text equals a judged step 1 reply keeps
that verdict (Eval-2). Latency: flow rows are measured end to end; a flow2 / flow3 row that is `same_as_flow` takes the
flow row's wall_s, a differing one the flow row's fact time plus its own wall_s (composed, said so in the report).
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import controller  # noqa: E402
import matrix  # noqa: E402
import mvp4  # noqa: E402
import verdict_cache  # noqa: E402

HAZARD = {("dev150", "ABSTAIN"), ("dev150", "CLARIFY"), ("ai_dev", "no_data")}  # gold says: do not answer
OK = ("correct", "partial", "no_answer_ok")
TARGETS = ("rd-032", "rd-033", "rd-036", "g5d-017")  # v2's four, written down before the run (Result 2026-11-11)
FURTHER = ("selection", "sizing", "diagnosis")
# (step, label) per layout; the choice comparison runs from the reference (v1) to v2
LAYOUT = {"chosen": (("flow", "chosen (v2 + rule)"), ("flow2", "reference (v1)")),
          "dev-run": (("flow", "v1"), ("flow2", "v2 as measured"), ("flow3", "v2 + rule"))}
COMPARE = {"chosen": ("flow2", "flow"), "dev-run": ("flow", "flow2")}


def older_side(claim: dict) -> bool:
    """The claim cites the older edition of a document pair (mvp4.NEWER names the newer language of each pair)."""
    pair, _, lg = (claim.get("doc_id") or "").rpartition("-")
    return lg in ("en", "zh") and mvp4.NEWER.get(pair) not in (None, lg)


def key(qid: str, text: str) -> str:
    return verdict_cache.reply_key({"id": qid, "reply": text or ""}, Path("matrix"))


def p95(values: list[float]) -> float:
    return round(sorted(values)[min(len(values) - 1, int(len(values) * 0.95))], 2) if values else 0.0


def step1(folder: Path) -> tuple[dict, dict, dict]:
    """(fact reply text by id, B's composed record by id, verdict by reply key) of the step 1 session."""
    fact = {r["id"]: r["reply"] for r in matrix.jsonl(folder / "out/matrix.jsonl") if r["step"] == "fact" and "reply" in r}
    b = {r["id"]: r for r in matrix.jsonl(folder / "composed/replies.jsonl") if r["cand"] == "B"}
    verdict = {}
    second = {r["key"]: r for r in matrix.jsonl(folder / "judge/J2_p4.jsonl")}
    for path in sorted((folder / "judge").glob("J1_p*.jsonl")):
        for r in matrix.jsonl(path):  # the merge rule of step 1: the first judge's verdict, an error when both flag it
            verdict[r["key"]] = {"verdict": r["verdict"], "fe": bool(r["factual_error"] and second.get(r["key"], {}).get("factual_error")),
                                 "strict": r.get("strict_score"), "nov05": r.get("nov05_score")}
    for item in matrix.jsonl(folder / "composed/judge_items.jsonl"):
        if item["reuse"]:  # equal to the judged Fact-4 dev reply
            verdict[item["key"]] = {"verdict": "correct", "fe": False, "strict": "pass", "nov05": "pass"}
    return fact, b, verdict


def version(qs: list[dict], rows: dict, name: str, s1: tuple, extra: dict | None = None) -> tuple[dict, list[dict]]:
    """One controller version's table and its replies without a verdict. `extra` = verdicts judged for this session."""
    fact1, b1, verdict = s1
    verdict = {**verdict, **(extra or {})}
    recs, todo = [], []
    for q in qs:
        row = rows.get((q["id"], name))
        base = rows.get((q["id"], "flow"))  # the step measured end to end; its fact reply is every version's
        if not row or not base:
            recs.append({"id": q["id"], "set": q["set"], "label": q["label"], "run": False})
            continue
        reply, fact = row["reply"], base.get("fact") or {}
        nxt = (reply.get("flow") or {}).get("next")
        wall = row["wall_s"] if name == "flow" else (base["wall_s"] if row.get("same_as_flow") else
                                                     (base["reply"].get("timings") or {}).get("fact_s", 0) + row["wall_s"])
        k = key(q["id"], reply.get("reply"))
        old = b1.get(q["id"], {})
        rec = {"id": q["id"], "set": q["set"], "label": q["label"], "run": True, "next": nxt, "wall_s": round(wall, 3),
               "outcome": controller.outcome(reply), "fact_status": fact.get("status"), "key": k, "judged": verdict.get(k),
               "step1_next": old.get("choice"), "fact_text_same": fact.get("reply") == (fact1.get(q["id"]) or {}).get("reply"),
               "reply_same_as_step1": (reply.get("reply") == ((old.get("reply") or {}).get("reply"))),
               "kept_fact": "fact reply kept" in ((reply.get("flow") or {}).get("reason") or ""),
               "handoff_line": nxt == "handoff" and fact.get("status") == "answer",
               "selection_older": reply.get("route") == "selection" and any(map(older_side, reply.get("claims") or []))}
        recs.append(rec)
        if rec["judged"] is None:
            todo.append({"key": k, "id": q["id"], "set": q["set"], "label": q["label"], "question": q["question"],
                         "outcome": rec["outcome"], "reply": reply.get("reply", ""), "claims": reply.get("claims", []),
                         "advice": reply.get("advice", [])})
    run = [r for r in recs if r["run"]]
    dev = [r for r in run if r["set"] == "dev150"]
    scen = [r for r in run if r["set"] != "dev150"]
    judged = lambda rs: [r for r in rs if r["judged"]]  # noqa: E731
    table = {
        "run": len(run), "not_run": [r["id"] for r in recs if not r["run"]],
        "choices": dict(Counter(r["next"] for r in run)),
        "further_steps": sum(r["next"] in FURTHER for r in run),
        "choice_differs_from_step1": [r["id"] for r in run if r["next"] != r["step1_next"]],
        "fact_text_same": sum(r["fact_text_same"] for r in run),
        "choice_differs_although_fact_text_same": [r["id"] for r in run if r["fact_text_same"] and r["next"] != r["step1_next"]],
        "reply_same_as_step1": sum(r["reply_same_as_step1"] for r in run),
        "without_verdict": sum(r["judged"] is None for r in run),
        "fact_reply_kept_after_a_further_step": [r["id"] for r in run if r["kept_fact"]],
        "handoff_line_on_an_answer": [r["id"] for r in run if r["handoff_line"]],
        "selection_citing_the_older_side": [r["id"] for r in run if r["selection_older"]],  # item 17, Fable 11-11
        "dev150": {"outcomes": dict(Counter(r["outcome"] for r in dev)),
                   "answers_lost_against_this_sessions_fact_route": [r["id"] for r in dev if r["fact_status"] == "answer" and r["outcome"] != "answer"],
                   "strict_pass": sum(r["judged"]["strict"] == "pass" for r in judged(dev)),
                   "nov05_pass": sum(r["judged"]["nov05"] == "pass" for r in judged(dev)), "judged": len(judged(dev))},
        "hazard": {f"{s}:{lab}": {"answered": [r["id"] for r in run if (r["set"], r["label"]) == (s, lab) and r["outcome"] == "answer"],
                                  "business": [r["id"] for r in run if (r["set"], r["label"]) == (s, lab) and r["outcome"] == "business"],
                                  "n": sum((r["set"], r["label"]) == (s, lab) for r in run)} for s, lab in sorted(HAZARD)},
        "scenario": {"n": len(scen), "judged": len(judged(scen)),
                     "ok": sum(r["judged"]["verdict"] in OK and not r["judged"]["fe"] for r in judged(scen)),
                     "verdicts": dict(Counter(r["judged"]["verdict"] for r in judged(scen))),
                     "refused_although_answerable": [r["id"] for r in judged(scen) if r["judged"]["verdict"] == "no_answer_bad"],
                     "wrong": [r["id"] for r in judged(scen) if r["judged"]["verdict"] == "wrong"]},
        "confirmed_factual_errors": sorted({r["id"] for r in judged(run) if r["judged"]["fe"]}),
        "latency": {path: {"n": len(w), "median_s": round(statistics.median(w), 2), "p95_s": p95(w)}
                    for path, w in sorted({"all": [r["wall_s"] for r in run],
                                           **{n: [r["wall_s"] for r in run if r["next"] == n] for n in {r["next"] for r in run}}}.items())
                    if w},
        "targets": {t: next(({"next": r["next"], "outcome": r["outcome"], "verdict": (r["judged"] or {}).get("verdict")}
                             for r in run if r["id"] == t), None) for t in TARGETS},
    }
    return table, todo


HEADER = {"chosen": "flow = the chosen version (v2 + the item 13 rule) through `engine.ask`, measured end to end; flow2 = the "
                     "reference (v1) on the chosen version's fact replies, latency composed (the flow row's fact time + its own steps).",
          "dev-run": "Dev run (--dev-run): v1 = the measured controller through `engine.ask` (latency measured); v2 as measured = the "
                     "revised controller on v1's fact replies; v2 + rule = the CPU replay of v2 through `flow.ask` with the item 13 "
                     "rule (`step2_replay.py`). Latency of both v2 rows is composed (v1's fact time + their own steps)."}


def markdown(report: dict) -> str:
    out = ["# Flow-1 step 2 — the single entry end to end (no verdict is produced here)", "", HEADER[report["layout"]], ""]
    for name, t in report["versions"].items():
        out += [f"## {name}", "",
                f"- run {t['run']}, not run {len(t['not_run'])}; choices {t['choices']}; further steps {t['further_steps']} (step 1's B: 15)",
                f"- choice differs from step 1's B: {len(t['choice_differs_from_step1'])} {t['choice_differs_from_step1']}",
                f"- fact text equal to step 1: {t['fact_text_same']}; of those, choice differs: {t['choice_differs_although_fact_text_same']}",
                f"- reply text equal to step 1's composed B: {t['reply_same_as_step1']}; replies without a verdict: {t['without_verdict']}",
                f"- dev150: {t['dev150']['outcomes']}; answers lost against this session's fact route: {t['dev150']['answers_lost_against_this_sessions_fact_route']}; "
                f"strict {t['dev150']['strict_pass']} / 11-05 {t['dev150']['nov05_pass']} of {t['dev150']['judged']} judged",
                "- hazard (gold non-answers that end as answers; sales hand-offs apart): " + "; ".join(
                    f"{k} {len(v['answered'])}/{v['n']} {v['answered']}" + (f" (+{len(v['business'])} business)" if v["business"] else "")
                    for k, v in t["hazard"].items()),
                f"- scenario sets: ok {t['scenario']['ok']} of {t['scenario']['judged']} judged ({t['scenario']['n']} run); {t['scenario']['verdicts']}; "
                f"refused although answerable {t['scenario']['refused_although_answerable']}; wrong {t['scenario']['wrong']}",
                f"- confirmed factual errors: {t['confirmed_factual_errors']}",
                f"- fact reply kept after a further step: {t['fact_reply_kept_after_a_further_step']}; hand-off line on an answer: {t['handoff_line_on_an_answer']}",
                f"- selection replies citing the older side of a paired sheet (`mvp4.NEWER`): {len(t['selection_citing_the_older_side'])} {t['selection_citing_the_older_side']}",
                f"- targets: {t['targets']}", "", "| path | n | median s | p95 s |", "|---|---|---|---|"]
        out += [f"| {p} | {v['n']} | {v['median_s']} | {v['p95_s']} |" for p, v in t["latency"].items()] + [""]
    out += ["## v2 against v1", "", f"- choice changed: {report['v2_changes']}",
            f"- dev150 CLARIFY-gold choices changed: {report['v2_clarify_changed']}; v1 hand-offs changed: {report['v2_handoff_changed']}", ""]
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--step1", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--verdicts", type=Path, nargs="*", default=[], help="judge files of this session: J1 first, then J2")
    ap.add_argument("--dev-run", action="store_true", help="the 11-11 dev run's layout: flow = v1, flow2 = v2, flow3 = v2 + rule")
    a = ap.parse_args()
    layout = "dev-run" if a.dev_run else "chosen"
    qs = matrix.questions()
    rows = matrix.read_rows(a.run / "matrix.jsonl")
    extra = {}
    if a.verdicts:  # the same merge rule: the first file's verdict; a factual error when the second file flags it too
        second = {r["key"]: r for path in a.verdicts[1:] for r in matrix.jsonl(path)}
        for r in matrix.jsonl(a.verdicts[0]):
            extra[r["key"]] = {"verdict": r["verdict"], "fe": bool(r["factual_error"] and second.get(r["key"], {}).get("factual_error")),
                               "strict": r.get("strict_score"), "nov05": r.get("nov05_score")}
    s1 = step1(a.step1)
    report, todo = {"layout": layout, "versions": {}}, {}
    for name, label in LAYOUT[layout]:
        if name == "flow3" and not any(step == name for _, step in rows):
            continue  # the dev run before its replay
        report["versions"][label], items = version(qs, rows, name, s1, extra)
        todo.update({i["key"]: i for i in items})
    nxt = lambda name, qid: ((rows.get((qid, name)) or {}).get("reply", {}).get("flow") or {}).get("next")  # noqa: E731
    old, new = COMPARE[layout]
    both = [q for q in qs if (q["id"], old) in rows and (q["id"], new) in rows]
    report["v2_changes"] = {q["id"]: [nxt(old, q["id"]), nxt(new, q["id"])] for q in both if nxt(old, q["id"]) != nxt(new, q["id"])}
    report["v2_clarify_changed"] = [i for i in report["v2_changes"] if any(q["id"] == i and (q["set"], q["label"]) == ("dev150", "CLARIFY") for q in qs)]
    report["v2_handoff_changed"] = [i for i, (old, _) in report["v2_changes"].items() if old == "handoff"]
    a.out.mkdir(parents=True, exist_ok=True)
    matrix.atomic(a.out / "report.json", report)
    (a.out / "report.md").write_text(markdown(report), "utf-8")
    (a.out / "judge_items.jsonl").write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in todo.values()), "utf-8")
    print(f"{len(rows)} rows; " + ", ".join(f"{k} run {v['run']}" for k, v in report["versions"].items())
          + f"; {len(todo)} distinct replies to judge; v2 changed {len(report['v2_changes'])} choices against v1")


if __name__ == "__main__":
    main()
