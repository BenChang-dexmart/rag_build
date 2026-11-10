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

  python3 eval/flow1/step2_report.py --sealed --out DIR [--run /data/flow1-sealed/run/out] [--judge /data/flow1-sealed/run/judge]
      [--verdicts J1.jsonl [J2.jsonl]] [--reference-verdicts R1.jsonl [R2.jsonl]]

--sealed: the stage's sealed session (flow = chosen, flow2 = reference; no step 1 data). Sealed, under --judge:
run_chosen.jsonl (one row per question run) and run_reference_diff.jsonl (the reference's rows whose reply text or status
differs from the chosen version's), for the sealed-judge agents. Not sealed, under --out: report.json / report.md with
counts and ids only. Verdict files: rows as the sealed-judge agent definition writes them ({"id", "verdict":
correct|partial|wrong|no_answer_ok|no_answer_bad, "factual_error", "fe_type", ...}); a second file may hold only
{"id", "factual_error"} (the second judgement of Eval-2). A factual error counts only when both files flag it; high-risk
= a confirmed factual error on a question whose notes carry a `risk:` mark (Fact-2 practice; the agent's rows have no
high-risk field; a `high_risk_error` flag on a question without the mark is listed apart, not counted). The reference's rows equal to the chosen
version's keep its verdict (Eval-2); its differing rows take --reference-verdicts.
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


def wall(name: str, row: dict, base: dict) -> float:
    """flow: measured end to end; another step on the flow row's fact reply: the flow row's time when it chose the same,
    else the flow row's fact time + its own (controller + further step)."""
    if name == "flow":
        return row["wall_s"]
    return base["wall_s"] if row.get("same_as_flow") else ((base["reply"].get("timings") or {}).get("fact_s") or 0) + row["wall_s"]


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
        secs = wall(name, row, base)
        k = key(q["id"], reply.get("reply"))
        old = b1.get(q["id"], {})
        rec = {"id": q["id"], "set": q["set"], "label": q["label"], "run": True, "next": nxt, "wall_s": round(secs, 3),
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

# --sealed: the stage's sealed session (MILESTONES ## Flow-1, step 2 items 16 (c) and 18, brief 2026-11-11)
SEALED_ROOTS = (Path("/data/flow1-sealed"), Path("/data/mvp10-sealed"))  # replies and questions may exist only here
SEALED_SETS = (("sealed_fact", "/data/mvp10-sealed/mvp10_holdout.jsonl"),
               ("sealed_scenario", "/data/flow1-sealed/scenario/questions.jsonl"))
SEALED_RUN = Path("/data/flow1-sealed/run")
SEALED_HAZARD = (("sealed_fact", "ABSTAIN"), ("sealed_fact", "CLARIFY"), ("sealed_scenario", "no_data"),
                 ("sealed_scenario", "clarify"))  # gold says: do not answer
VERDICTS = ("correct", "partial", "wrong", "no_answer_ok", "no_answer_bad")  # the sealed-judge agent definition
SEALED_VERSIONS = (("flow", "chosen"), ("flow2", "reference"))


def sealed_dir(path: Path) -> Path:
    """A folder that holds replies: refused unless it is under a sealed root."""
    path = path.resolve()
    if not any(path.is_relative_to(root.resolve()) for root in SEALED_ROOTS):
        raise SystemExit(f"REFUSED: {path} is not under {', '.join(map(str, SEALED_ROOTS))} (it would hold sealed replies)")
    return path


def judge_row(q: dict, reply: dict) -> dict:
    return {"id": q["id"], "set": q["set"], "label": q["label"], "status": reply.get("status"),
            "outcome": controller.outcome(reply), "reply": reply.get("reply", ""), "claims": reply.get("claims", []),
            "advice": reply.get("advice", []), "flow_next": (reply.get("flow") or {}).get("next")}


def merge_verdicts(paths: list[Path], known: set[str]) -> dict[str, dict]:
    """id -> {verdict, fe, fe_pending, high_risk_flag}. The first file gives the verdict; a factual error is confirmed
    only when both files flag it, one flag alone is pending (never counted)."""
    files = []
    for path in paths:
        rows = matrix.jsonl(path)
        ids = [r.get("id") for r in rows]
        if len(set(ids)) < len(ids) or not set(ids) <= known:
            raise SystemExit(f"REFUSED: {path}: ids repeated or not in the run: "
                             f"{sorted({i for i in ids if ids.count(i) > 1 or i not in known}, key=str)}")
        files.append({r["id"]: r for r in rows})
    if not files:
        return {}
    bad = Counter(str(r.get("verdict")) for r in files[0].values() if r.get("verdict") not in VERDICTS)
    if bad:
        raise SystemExit(f"REFUSED: {paths[0]}: verdicts outside {VERDICTS}: {dict(bad)}")
    second = files[1] if len(files) > 1 else {}
    out = {}
    for qid, r in files[0].items():
        flags = [bool(r.get("factual_error")), bool(second.get(qid, {}).get("factual_error"))]
        fe = len(files) > 1 and all(flags)
        out[qid] = {"verdict": r["verdict"], "fe": fe, "fe_pending": any(flags) and not fe,
                    "high_risk_flag": bool(r.get("high_risk_error") or second.get(qid, {}).get("high_risk_error"))}
    return out


def answered(rec: dict) -> bool:
    """Fact part, the Fact-2 definition of eval/mvp4_score.py on the reply's outcome: PASS answered with a correct or
    partial verdict, CLARIFY asked back, ABSTAIN abstained — or handed to sales (item 9, Fable 11-10: a sales hand-off on
    an ABSTAIN-gold question is a correct non-answer; mvp4_score reads status, where business is "answer")."""
    if not rec["run"]:
        return False
    if rec["label"] == "PASS":
        return rec["outcome"] == "answer" and (rec["judged"] or {}).get("verdict") in ("correct", "partial")
    return rec["outcome"] in {"CLARIFY": ("clarify",), "ABSTAIN": ("abstain", "business")}.get(rec["label"], ())


def judged_table(recs: list[dict], fact: bool) -> dict:
    """recs: every question of the set or type, run or not (a question not run counts as not answered)."""
    j = [r for r in recs if r.get("judged")]
    t = {"n": len(recs), "not_run": sum(not r["run"] for r in recs), "judged": len(j),
         "without_verdict": [r["id"] for r in recs if r["run"] and not r["judged"]],
         "verdicts": {v: sum(r["judged"]["verdict"] == v for r in j) for v in VERDICTS},
         "factual_errors_confirmed": [r["id"] for r in j if r["judged"]["fe"]],
         "factual_errors_pending_one_judge": [r["id"] for r in j if r["judged"]["fe_pending"]],
         "high_risk_errors": [r["id"] for r in j if r["judged"]["fe"] and r["risk"]],
         "high_risk_flag_without_risk_mark": [r["id"] for r in j if r["judged"]["high_risk_flag"] and not r["risk"]]}
    if fact:
        t["answered"] = sum(map(answered, recs))
    return t


def sealed_version(qs: list[dict], rows: dict, name: str, verdict: dict, risk: set[str]) -> tuple[dict, list[dict]]:
    """One version's table (counts and ids only) and its records."""
    recs = []
    for q in qs:
        row, base = rows.get((q["id"], name)), rows.get((q["id"], "flow"))
        if not row or not base:
            recs.append({"id": q["id"], "set": q["set"], "label": q["label"], "run": False})
            continue
        reply, fact = row["reply"], base.get("fact") or {}
        nxt = (reply.get("flow") or {}).get("next")
        recs.append({"id": q["id"], "set": q["set"], "label": q["label"], "run": True, "next": nxt, "reply": reply,
                     "wall_s": round(wall(name, row, base), 3), "outcome": controller.outcome(reply),
                     "judged": verdict.get(q["id"]), "risk": q["id"] in risk,
                     "kept_fact": "fact reply kept" in ((reply.get("flow") or {}).get("reason") or ""),
                     "handoff_line": nxt == "handoff" and fact.get("status") == "answer",
                     "selection_older": reply.get("route") == "selection" and any(map(older_side, reply.get("claims") or []))})
    run = [r for r in recs if r["run"]]
    sets = list(dict.fromkeys(q["set"] for q in qs))
    of = lambda st, lab=None: [r for r in run if r["set"] == st and lab in (None, r["label"])]  # noqa: E731
    paths = {"all": [r["wall_s"] for r in run], **{str(n): [r["wall_s"] for r in run if r["next"] == n] for n in {r["next"] for r in run}}}
    table = {
        "run": len(run), "not_run": [r["id"] for r in recs if not r["run"]],
        "choices": dict(Counter(str(r["next"]) for r in run)),
        "further_steps": sum(r["next"] in FURTHER for r in run),
        "outcomes": {st: {str(lab): dict(Counter(r["outcome"] for r in of(st, lab)))
                          for lab in sorted({str(r["label"]) for r in of(st)})} for st in sets},
        "hazard": {f"{st}:{lab}": {"n": len(of(st, lab)), "answered": [r["id"] for r in of(st, lab) if r["outcome"] == "answer"],
                                   "business": [r["id"] for r in of(st, lab) if r["outcome"] == "business"]}
                   for st, lab in SEALED_HAZARD},
        "scenario_types": {lab: dict(Counter(r["outcome"] for r in of("sealed_scenario", lab))) for lab in ("business", "handoff")},
        "handoff_line_on_an_answer": [r["id"] for r in run if r["handoff_line"]],
        "fact_reply_kept_after_a_further_step": [r["id"] for r in run if r["kept_fact"]],
        "selection_citing_the_older_side": [r["id"] for r in run if r["selection_older"]],
        "latency": {path: {"n": len(w), "median_s": round(statistics.median(w), 2), "p95_s": p95(w)}
                    for path, w in sorted(paths.items()) if w},
    }
    if verdict:  # over the whole set: a question not run is in the denominator
        every = lambda st, lab=None: [r for r in recs if r["set"] == st and lab in (None, str(r["label"]))]  # noqa: E731
        table["judged"] = {"sealed_fact": judged_table(every("sealed_fact"), True),
                           "sealed_scenario": {"all": judged_table(every("sealed_scenario"), False),
                                               **{lab: judged_table(every("sealed_scenario", lab), False)
                                                  for lab in sorted({str(r["label"]) for r in every("sealed_scenario")})}}}
    return table, recs


def sealed_markdown(report: dict) -> str:
    out = ["# Flow-1 — the sealed session (counts and ids only)", "",
           "chosen = v2 + the item 13 rule through `engine.ask`, latency measured end to end; reference = v1 on the chosen "
           "version's fact replies, latency composed (the chosen row's time where the choice is the same, else its fact "
           "time + the reference's own steps). The reference is a reference row only, never used to choose (item 16 (c)).",
           "Answered (fact part): Fact-2 (`eval/mvp4_score.py`) on the outcome — a sales hand-off on an ABSTAIN-gold "
           "question counts as a correct non-answer (item 9). A factual error counts only when both verdict files flag it.", ""]
    for name, t in report["versions"].items():
        out += [f"## {name}", "", f"- run {t['run']}, not run {len(t['not_run'])} {t['not_run']}",
                f"- choices {t['choices']}; further steps {t['further_steps']}"]
        out += [f"- outcomes {st}: {v}" for st, v in t["outcomes"].items()]
        out += ["- hazard (gold non-answers that end as answers; sales hand-offs apart): " + "; ".join(
                    f"{k} {len(v['answered'])}/{v['n']} {v['answered']}" + (f" (+{len(v['business'])} business {v['business']})" if v["business"] else "")
                    for k, v in t["hazard"].items()),
                f"- scenario types business / handoff, outcomes: {t['scenario_types']}",
                f"- hand-off line on an answered fact: {len(t['handoff_line_on_an_answer'])} {t['handoff_line_on_an_answer']}",
                f"- fact reply kept after a further step: {t['fact_reply_kept_after_a_further_step']}",
                f"- selection replies citing the older side of a paired sheet: {len(t['selection_citing_the_older_side'])} {t['selection_citing_the_older_side']}"]
        for st, j in (t.get("judged") or {}).items():
            for part, v in ({"": j} if st == "sealed_fact" else j).items():
                out.append(f"- judged {st}{' ' + part if part else ''}: n {v['n']} (not run {v['not_run']}), judged {v['judged']}"
                           + (f", answered {v['answered']}" if "answered" in v else "") + f"; {v['verdicts']}; "
                           f"factual errors confirmed {v['factual_errors_confirmed']}, pending (one judge) "
                           f"{v['factual_errors_pending_one_judge']}; high-risk errors {v['high_risk_errors']} (judge flag without a risk: "
                           f"mark, not counted: {v['high_risk_flag_without_risk_mark']}); "
                           f"without verdict {len(v['without_verdict'])}")
        out += ["", "| path | n | median s | p95 s |", "|---|---|---|---|"]
        out += [f"| {p} | {v['n']} | {v['median_s']} | {v['p95_s']} |" for p, v in t["latency"].items()] + [""]
    out += ["## reference against chosen", "", f"- choice differs: {report['choice_differs']}",
            f"- reply differs (text or status): {report['reply_differs']}", ""]
    return "\n".join(out)


def sealed(a) -> None:
    sets = matrix.read_sets(a.sets) if a.sets else [(n, Path(p)) for n, p in SEALED_SETS]
    qs = matrix.questions(sets=sets)
    risk = {q["id"] for _, path in sets for q in matrix.question_file(path) if "risk:" in str(q.get("notes") or "")}
    judge = sealed_dir(a.judge)
    run = sealed_dir(a.run)
    if not (run / "matrix.jsonl").is_file():
        raise SystemExit(f"REFUSED: {run} has no matrix.jsonl (not the fetched run folder?)")
    prov = json.loads((run / "provenance.json").read_text("utf-8")) if (run / "provenance.json").is_file() else {}
    if prov.get("sets") != matrix.set_info(sets):  # the files the run answered: name, rows, sha256
        raise SystemExit(f"REFUSED: the question files given are not the ones the run recorded in {run}/provenance.json "
                         "(edited after the run, or another run)")
    rows = matrix.read_rows(run / "matrix.jsonl")
    if any(r["set"] not in {n for n, _ in sets} for r in rows.values()):
        raise SystemExit("REFUSED: the run holds rows of other sets (a dev run?)")
    chosen = {q["id"]: rows[(q["id"], "flow")]["reply"] for q in qs if (q["id"], "flow") in rows}
    diff = {q["id"] for q in qs if q["id"] in chosen and (q["id"], "flow2") in rows and
            [rows[(q["id"], "flow2")]["reply"].get(k) for k in ("reply", "status")] != [chosen[q["id"]].get(k) for k in ("reply", "status")]}
    judge.mkdir(parents=True, exist_ok=True)
    judge.chmod(0o700)
    for fname, items in (("run_chosen.jsonl", [judge_row(q, chosen[q["id"]]) for q in qs if q["id"] in chosen]),
                         ("run_reference_diff.jsonl", [judge_row(q, rows[(q["id"], "flow2")]["reply"]) for q in qs if q["id"] in diff])):
        (judge / fname).write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items), "utf-8")
        (judge / fname).chmod(0o600)
    v_chosen = merge_verdicts(a.verdicts, set(chosen))
    v_ref = {**{i: v for i, v in v_chosen.items() if i not in diff}, **merge_verdicts(a.reference_verdicts, diff)}
    report = {"layout": "sealed", "commit": prov.get("commit"), "verdict_files": {"chosen": len(a.verdicts), "reference": len(a.reference_verdicts)},
              "versions": {}}
    for (name, label), v in zip(SEALED_VERSIONS, (v_chosen, v_ref)):
        report["versions"][label] = sealed_version(qs, rows, name, v, risk)[0]
    nxt = lambda name, qid: ((rows.get((qid, name)) or {}).get("reply", {}).get("flow") or {}).get("next")  # noqa: E731
    report["choice_differs"] = [q["id"] for q in qs if (q["id"], "flow2") in rows and nxt("flow", q["id"]) != nxt("flow2", q["id"])]
    report["reply_differs"] = [i for i in (q["id"] for q in qs) if i in diff]
    a.out.mkdir(parents=True, exist_ok=True)
    matrix.atomic(a.out / "report.json", report)
    (a.out / "report.md").write_text(sealed_markdown(report), "utf-8")
    print(f"{len(rows)} rows; " + ", ".join(f"{k} run {v['run']}" for k, v in report["versions"].items())
          + f"; {judge}/run_chosen.jsonl {len(chosen)} rows, run_reference_diff.jsonl {len(diff)} rows; report in {a.out}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path)
    ap.add_argument("--step1", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--verdicts", type=Path, nargs="*", default=[], help="judge files of this session: J1 first, then J2")
    ap.add_argument("--dev-run", action="store_true", help="the 11-11 dev run's layout: flow = v1, flow2 = v2, flow3 = v2 + rule")
    ap.add_argument("--sealed", action="store_true", help="the sealed session: judge files under --judge, counts and ids under --out")
    ap.add_argument("--judge", type=Path, default=SEALED_RUN / "judge")
    ap.add_argument("--sets", type=Path, help="--sealed: question files as matrix.py --sets (default: the two sealed files)")
    ap.add_argument("--reference-verdicts", type=Path, nargs="*", default=[], help="--sealed: judge files of run_reference_diff.jsonl")
    a = ap.parse_args()
    if a.sealed:
        a.run = a.run or SEALED_RUN / "out"
        return sealed(a)
    if not (a.run and a.step1):
        ap.error("--run and --step1 are required (without --sealed)")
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
