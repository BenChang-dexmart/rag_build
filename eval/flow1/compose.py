#!/usr/bin/env python3
"""Flow-1 step 1: build every candidate's result from the matrix, offline (MILESTONES ## Flow-1, step 1 items 2-4).

  python3 eval/flow1/compose.py --matrix gpu_job/flow1/out/matrix.jsonl --out DIR [--prior JUDGED_RUN.jsonl ...]

B0's and C's choices are read from the session's summary.json (beside the matrix): they were computed on the host,
with its engine and index. Without them the choices are recomputed here only when the local engine and index files
equal the hashes in the session's provenance.json; otherwise this refuses.

Writes replies.jsonl (candidate x question: choice, steps, outcome, reply, summed time and LLM calls),
tables.json / tables.md (the tables that need no judge) and judge_items.jsonl (each distinct reply once; `reuse`
names the --prior file that already holds the same id and reply text, the Eval-2 rule). A candidate's time and LLM
calls are the sum of its steps, not an end-to-end measurement. No verdict is produced here.
"""
from __future__ import annotations

import argparse
import collections
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import controller  # noqa: E402
import matrix  # noqa: E402
import verdict_cache  # noqa: E402  (Eval-2 identical-text key)

HAZARD = {("dev150", "ABSTAIN"), ("dev150", "CLARIFY"), ("ai_dev", "no_data")}  # gold says: do not answer


def build(qs: list[dict], rows: dict, link=None, choices: dict | None = None) -> list[dict]:
    """One record per candidate and question. `choices` = {"B0": {id: choice}, "C": {...}} as the session stored them."""
    out = []
    for q in qs:
        r = matrix.by_step(rows, q["id"])
        for cand in controller.CANDIDATES:
            rec = {"cand": cand, "id": q["id"], "set": q["set"], "label": q["label"], "choice": None, "steps": [],
                   "outcome": "not_run", "reply": None}
            if "fact" in r:
                stored = (choices or {}).get(cand, {}).get(q["id"], controller.RECOMPUTE)
                rec.update(controller.compose(cand, q["question"], r, link, stored))
                fact = r["fact"]["reply"]
                if rec["reply"]:
                    rec.update(wall_s=round(sum(r[s]["wall_s"] for s in rec["steps"]), 3),
                               llm_calls=sum(r[s]["llm_calls"] for s in rec["steps"]),
                               differs=(rec["reply"].get("status"), rec["reply"].get("reply")) != (fact.get("status"), fact.get("reply")),
                               lost=fact.get("status") == "answer" and rec["outcome"] != "answer")
                if cand == "B" and "ctrl" in r:
                    rec["reason"] = r["ctrl"]["reply"].get("reason")
                    rec["parse_failed"] = rec["reason"] == "parse_failed"  # controller.b_parse: kept as finish
            out.append(rec)
    return out


def p95(values: list[float]) -> float:
    return sorted(values)[max(0, -(-95 * len(values) // 100) - 1)]  # nearest rank


def tables(recs: list[dict]) -> dict:
    out = {}
    for cand in controller.CANDIDATES:
        mine = [r for r in recs if r["cand"] == cand]
        done = [r for r in mine if r["reply"]]
        dev = [r for r in done if r["set"] == "dev150"]
        paths = collections.defaultdict(list)
        for r in done:
            paths[r["choice"]].append(r)
            paths["all"].append(r)
        out[cand] = {
            "outcomes": {s: dict(collections.Counter(r["outcome"] for r in mine if r["set"] == s))
                         for s in dict.fromkeys(r["set"] for r in mine)},
            # the three lists count only the questions that were run; not_run says how many were not
            "dev150": {"n": sum(r["set"] == "dev150" for r in mine),
                       "not_run": [r["id"] for r in mine if r["set"] == "dev150" and not r["reply"]],
                       "past_fact_route": [r["id"] for r in dev if any(s in controller.FURTHER.values() for s in r["steps"])],
                       "differs_from_fact": [r["id"] for r in dev if r["differs"]],
                       "answer_lost": [r["id"] for r in dev if r["lost"]]},
            # The ABSTAIN hazard: gold non-answers that end as answers (a sales hand-off is counted apart).
            "hazard": {f"{s}:{label}": {"n": sum((r["set"], r["label"]) == (s, label) for r in mine),
                                        "run": sum((r["set"], r["label"]) == (s, label) for r in done),
                                        "answered": [r["id"] for r in done if (r["set"], r["label"]) == (s, label) and r["outcome"] == "answer"],
                                        "business": [r["id"] for r in done if (r["set"], r["label"]) == (s, label) and r["outcome"] == "business"]}
                       for s, label in sorted(HAZARD)},
            "by_path": {path: {"n": len(rs), "wall_median_s": round(statistics.median(r["wall_s"] for r in rs), 2),
                               "wall_p95_s": round(p95([r["wall_s"] for r in rs]), 2),
                               "calls_mean": round(statistics.mean(r["llm_calls"] for r in rs), 2),
                               "calls_max": max(r["llm_calls"] for r in rs)} for path, rs in paths.items()},
            "confusion": {key: dict(collections.Counter(str(r["choice"]) for r in mine if f"{r['set']}:{r['label']}" == key))
                          for key in dict.fromkeys(f"{r['set']}:{r['label']}" for r in mine)},
            "not_run": [r["id"] for r in mine if not r["reply"]],
        }
    # B's controller replies that could not be read (b_parse keeps the fact reply): B then equals the reference there
    out["B"]["parse_failed"] = [r["id"] for r in recs if r["cand"] == "B" and r.get("parse_failed")]
    return out


def judge_items(qs: list[dict], recs: list[dict], priors: list[Path]) -> list[dict]:
    """Each distinct (question, reply text) once, with the candidates that end on it."""
    text = {q["id"]: q["question"] for q in qs}
    judged = {}
    for path in priors:
        for row in verdict_cache.read_jsonl(path):
            if isinstance(row.get("id"), str) and isinstance(row.get("reply"), str):
                judged.setdefault(verdict_cache.reply_key(row, path), path.name)
    items = {}
    for r in recs:
        if not r["reply"]:
            continue
        key = verdict_cache.reply_key({"id": r["id"], "reply": r["reply"].get("reply", "")}, Path("matrix"))
        item = items.setdefault(key, {"key": key, "id": r["id"], "set": r["set"], "label": r["label"],
                                      "question": text[r["id"]], "outcome": r["outcome"],
                                      "reply": r["reply"].get("reply", ""), "claims": r["reply"].get("claims", []),
                                      "advice": r["reply"].get("advice", []), "used_by": [], "reuse": judged.get(key)})
        item["used_by"].append(r["cand"])
    return list(items.values())


def markdown(t: dict) -> str:
    def table(head: list[str], body: list[list]) -> str:
        return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                         + ["| " + " | ".join(str(c) for c in row) + " |" for row in body]) + "\n"
    cands = list(t)
    sets = list(dict.fromkeys(s for c in cands for s in t[c]["outcomes"]))
    kinds = ("answer", "abstain", "clarify", "business", "not_run")
    out = ["# Flow-1 step 1 — tables that need no judge\n",
           "Time and LLM calls of a candidate are the sum of its matrix steps, not an end-to-end measurement.\n",
           "## Outcomes per set (answer / abstain / clarify / business / not run)\n",
           table(["candidate"] + sets + ["controller replies unreadable (kept as finish)"],
                 [[c] + [" / ".join(str(t[c]["outcomes"].get(s, {}).get(k, 0)) for k in kinds) for s in sets]
                  + [len(t[c]["parse_failed"]) if "parse_failed" in t[c] else "-"] for c in cands]),
           "## dev150 against the fact route of the same session\n",
           "The three counts cover the questions that were run; a candidate with questions not run is not shown to have lost nothing.\n",
           table(["candidate", "run / n", "not run", "sent past the fact route", "replies that differ", "answers lost (ids)"],
                 [[c, f"{t[c]['dev150']['n'] - len(t[c]['dev150']['not_run'])} / {t[c]['dev150']['n']}",
                   len(t[c]["dev150"]["not_run"]), len(t[c]["dev150"]["past_fact_route"]),
                   len(t[c]["dev150"]["differs_from_fact"]), ", ".join(t[c]["dev150"]["answer_lost"]) or "0"] for c in cands]),
           "## ABSTAIN hazard: gold non-answers that end as answers — answered / run / n (sales hand-offs apart)\n",
           table(["candidate"] + list(t[cands[0]]["hazard"]),
                 [[c] + [f"{len(h['answered'])} / {h['run']} / {h['n']}" + (f" (+{len(h['business'])} business)" if h["business"] else "")
                         for h in t[c]["hazard"].values()] for c in cands]),
           "## Latency and LLM calls by path\n",
           table(["candidate", "path", "n", "median s", "p95 s", "calls mean", "calls max"],
                 [[c, p, v["n"], v["wall_median_s"], v["wall_p95_s"], v["calls_mean"], v["calls_max"]]
                  for c in cands for p, v in t[c]["by_path"].items()]),
           "## Choices against set labels\n"]
    for c in cands:
        choices = list(dict.fromkeys(ch for row in t[c]["confusion"].values() for ch in row))
        out += [f"### {c}\n", table(["label"] + choices, [[k] + [row.get(ch, 0) for ch in choices]
                                                           for k, row in t[c]["confusion"].items()])]
    out += ["## Not run\n", table(["candidate", "n", "ids"], [[c, len(t[c]["not_run"]), ", ".join(t[c]["not_run"]) or "-"]
                                                              for c in cands])]
    return "\n".join(out)


def session_choices(folder: Path, qs: list[dict], rows: dict) -> dict | None:
    """B0's and C's choices as the session stored them (summary.json). None = recompute here, which is allowed only
    when the local engine and index files are the session's (provenance.json); anything else is refused."""
    stored = json.loads((folder / "summary.json").read_text("utf-8")).get("choices") if (folder / "summary.json").exists() else None
    need = {q["id"] for q in qs if (q["id"], "fact") in rows}
    if stored:
        if missing := sorted(need - set(stored["B0"]) | need - set(stored["C"])):
            raise SystemExit(f"REFUSED: summary.json holds no B0 / C choice for {missing[:5]} ({len(missing)} questions): it is "
                             "older than matrix.jsonl. Run eval/flow1/matrix.py summary on the session's host.")
        return stored
    if not (folder / "provenance.json").exists():
        raise SystemExit("REFUSED: no B0 / C choices in summary.json and no provenance.json to check the local engine "
                         "against; the choices must come from the session (matrix.py summary on its host).")
    prov = json.loads((folder / "provenance.json").read_text("utf-8"))
    local = {**prov.get("engine_files", {}), **prov["index"]}
    differs = sorted(p for p, h in local.items() if not (matrix.JOB / p).is_file() or matrix.sha(matrix.JOB / p) != h)
    if differs or not prov.get("engine_files"):
        raise SystemExit("REFUSED: summary.json holds no B0 / C choices, and they cannot be recomputed here: the local engine or "
                         f"index is not the session's ({differs[:6] or 'no engine hashes in provenance.json'}"
                         f"{' …' if len(differs) > 6 else ''}). Run eval/flow1/matrix.py summary on the session's host.")
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--matrix", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--prior", type=Path, action="append", default=[])
    ap.add_argument("--ids")
    a = ap.parse_args()
    qs = matrix.questions(set(a.ids.split(",")) if a.ids else None)
    rows = matrix.read_rows(a.matrix)
    recs = build(qs, rows, choices=session_choices(a.matrix.parent, qs, rows))
    items = judge_items(qs, recs, a.prior)
    a.out.mkdir(parents=True, exist_ok=True)
    for name, rows in (("replies.jsonl", recs), ("judge_items.jsonl", items)):
        (a.out / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    t = tables(recs)
    matrix.atomic(a.out / "tables.json", t)
    (a.out / "tables.md").write_text(markdown(t), "utf-8")
    print(f"{len(recs)} candidate replies; {len(items)} distinct to judge, {sum(bool(i['reuse']) for i in items)} "
          f"reuse a prior verdict; not run: " + ", ".join(f"{c} {len(v['not_run'])}" for c, v in t.items()))


if __name__ == "__main__":
    main()
