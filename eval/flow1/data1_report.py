#!/usr/bin/env python3
"""Data-Fix-1 GPU session (--data1, 2026-11-25): the report and the blind judges' input, offline (no verdict here).

usage: DEXRAG_MVP=3 python3 eval/flow1/data1_report.py [--run gpu_job/data1/out] [--prev gpu_job/dev2/out]
           [--prev-commit dacc7ab] [--out gpu_job/data1]

Reads the session's rows (<run>/<row>/matrix.jsonl, provenance.json, ../job.log) and dev session 2's rows (the last
run on the old index). Writes <out>/report/data1_report.json, <out>/report/data1_report.md, the mechanics of
dev_proto / dev_neg (eval/proto/gpu_report.py, <out>/report/<set>/) and <out>/judge_input/:
  dev_table.jsonl            every dev_table item (new set: nothing judged before)
  <row>.changed.jsonl        dev, dev_proto, dev_neg, dev_overlap, dev_sel: the items that are new, whose question
                             text changed, whose answer key changed (the question row without `notes` differs from the
                             one tracked at --prev-commit, or from the one dev2's judges were given in
                             <prev>/../judge_input/<row>.jsonl when that file has the item), or whose reply text differs
                             from dev session 2's. An item not listed has the same question, key and reply as in dev2,
                             so the verdict that reply already has carries over. An item with no row in this run, or
                             with an error row (cut at the hard stop, endpoint unreachable), is `missing`: listed in
                             the report, never in the judge file, and its dev2 verdict is NOT carried over.
Rows hold the question-file fields (no `notes`), the system's status, flow.next and reply, and the cited
(doc_id, pages, quote); no run or version name.

Mechanics only, said so in the report: status counts, latency, the index the host held (equal to
eval/flow1/data1_index.json?), the encode evidence (the first row's engine load time; the job log), dev_sel R1-R4
(dev2_report.sel), dev_overlap gold / trap page hits (dev2_report.overlap), dev_table gold / distractor page hits and
whether the answer value / the distractor value appears in the reply text (a string test, not a verdict).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "eval" / "proto")]
import dev2_report  # noqa: E402
import gpu_report  # noqa: E402

ROWS = ("dev", "dev_proto", "dev_neg", "dev_overlap", "dev_table", "dev_sel")
SETS = {"dev150": "eval/mvp3_dev.jsonl", "ai_dev": "eval/reason1/ai_dev.jsonl", "dev_g3": "eval/graph1/dev_g3.jsonl",
        "dev_g4": "eval/graph1/dev_g4.jsonl", "dev_g5": "eval/graph1/dev_g5.jsonl", "dev_proto": "eval/proto/dev_proto.jsonl",
        "dev_neg": "eval/proto/dev_neg.jsonl", "dev_overlap": "eval/overlap/dev_overlap.jsonl",
        "dev_table": "eval/table/dev_table.jsonl", "dev_sel": "eval/sel/dev_sel.jsonl"}
FULL_ROWS = ("dev_table",)  # new sets: every item goes to the judges


def jsonl_text(text: str) -> list[dict]:
    return [json.loads(s) for s in text.splitlines() if s.strip()]


def questions(commit: str | None = None) -> dict[str, dict[str, dict]]:
    """set -> id -> question row, from the work tree or as tracked at a commit (a set that did not exist then: {})."""
    out = {}
    for name, rel in SETS.items():
        if commit is None:
            text = (ROOT / rel).read_text("utf-8")
        else:
            r = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=ROOT, capture_output=True, text=True)
            text = r.stdout if r.returncode == 0 else ""
        out[name] = {q["id"]: q for q in jsonl_text(text)}
    return out


def rows(path: Path) -> dict[str, dict]:
    return dev2_report.rows(path) if path.exists() else {}


def p95(xs: list[float]) -> float | None:
    return gpu_report.p95(xs) if xs else None


def median(xs: list[float]) -> float | None:
    xs = sorted(xs)
    return None if not xs else round((xs[(len(xs) - 1) // 2] + xs[len(xs) // 2]) / 2, 2)


def cited(reply: dict) -> list[dict]:
    return [{"doc_id": c.get("doc_id"), "pages": c.get("pages"), "quote": c.get("quote")}
            for c in reply.get("claims") or [] if isinstance(c, dict)]


def mechanics(name: str, got: dict[str, dict], qs: dict[str, dict]) -> dict:
    want = {i for i, q in qs.items()}
    replies = [r.get("reply") or {} for r in got.values()]
    walls = [r["wall_s"] for r in got.values() if isinstance(r.get("wall_s"), (int, float))]
    return {"row": name, "questions": len(want), "rows": len(got), "missing": sorted(want - set(got)),
            "errors": sorted(i for i, r in got.items() if "error" in r or r.get("llm_unreachable")),
            "status": dict(Counter(x.get("status") for x in replies)),
            "next": dict(Counter((x.get("flow") or {}).get("next") for x in replies)),
            "median_s": median(walls), "p95_s": p95(walls)}


def provenance(run: Path) -> dict:
    proof = json.loads((HERE / "data1_index.json").read_text())
    out = {}
    for name in ROWS:
        p = run / name / "provenance.json"
        if not p.exists():
            out[name] = None
            continue
        prov = json.loads(p.read_text())
        index = prov.get("index") or {}
        out[name] = {"commit": prov.get("commit"), "differs": prov.get("differs"), "load_s": prov.get("load_s"),
                     "env": {k: v for k, v in (prov.get("env") or {}).items() if k.startswith("DEXRAG_")},
                     "index_equal_to_data1_index": {f: index.get(f) == h for f, h in proof["files"].items() if f in index}}
    log = run / "job.log"
    lines = log.read_text("utf-8").splitlines() if log.exists() else []
    return {"rows": out, "job_log": [s for s in lines if "Data-Fix-1" in s or "start:" in s or "finish:" in s],
            "first_row_load_s": (out.get("dev") or {}).get("load_s"),
            "other_rows_load_s": [v["load_s"] for k, v in out.items() if v and k != "dev"]}


def table(got: dict[str, dict], qs: dict[str, dict]) -> dict:
    per = {}
    for i, q in qs.items():
        reply = (got.get(i) or {}).get("reply") or {}
        pages = set().union(*[dev2_report.pages(c) for c in reply.get("claims") or [] if isinstance(c, dict)]) \
            if reply.get("claims") else set()
        gold = {(g["doc_id"], g["page"]) for g in q.get("gold") or []}
        dis = q.get("distractor") or {}
        text = reply.get("reply") or ""
        per[i] = {"expected_gate": q.get("expected_gate"), "category": q.get("category"),
                  "status": reply.get("status", "not_run"), "gold_page_hit": bool(pages & gold),
                  "distractor_page_hit": (dis.get("doc_id"), dis.get("page")) in pages,
                  "answer_value_in_reply": bool(q.get("answer_value")) and str(q["answer_value"]) in text,
                  "distractor_value_in_reply": bool(q.get("distractor_value")) and str(q["distractor_value"]) in text}
    by = {}
    for v in per.values():
        b = by.setdefault(v["expected_gate"], Counter())
        b["n"] += 1
        b[f"status_{v['status']}"] += 1
        for k in ("gold_page_hit", "distractor_page_hit", "answer_value_in_reply", "distractor_value_in_reply"):
            b[k] += v[k]
    return {"by_expected_gate": {k: dict(v) for k, v in by.items()},
            "answered_without_answer_value": sorted(i for i, v in per.items() if v["status"] == "answer"
                                                    and v["expected_gate"] == "PASS" and not v["answer_value_in_reply"]),
            "distractor_value_without_answer_value": sorted(i for i, v in per.items() if v["distractor_value_in_reply"]
                                                            and not v["answer_value_in_reply"]),
            "per_item": per}


def judge_row(row: str, q: dict, r: dict) -> dict:
    reply = r.get("reply") or {}
    sysf = {"status": reply.get("status"), "next": (reply.get("flow") or {}).get("next"), "reply": reply.get("reply") or ""}
    if row == "dev":  # as dev2's dev.changed.jsonl
        label = q.get("expected_gate") or q.get("type")
        return {"id": q["id"], "set": r.get("set"), "label": label, "question": q["question"], **sysf,
                "claims": reply.get("claims") or []}
    return {**{k: v for k, v in q.items() if k != "notes"}, **sysf, "cited": cited(reply)}


SYSTEM_FIELDS = ("status", "next", "reply", "cited", "claims", "label", "set")


def key(q: dict | None) -> dict | None:
    return None if q is None else {k: v for k, v in q.items() if k != "notes" and k not in SYSTEM_FIELDS}


def judged_keys(prev: Path, row: str) -> dict[str, dict]:
    """The question rows dev2's judges were given for this row (judge_input/<row>.jsonl or .changed.jsonl), if any."""
    out = {}
    for name in (f"{row}.jsonl", f"{row}.changed.jsonl"):
        f = prev.parent / "judge_input" / name
        if f.exists() and row != "dev":  # dev rows carry no key fields
            out.update({q["id"]: q for q in jsonl_text(f.read_text("utf-8"))})
    return out


def changed(row: str, got: dict[str, dict], prev: dict[str, dict], now_q: dict, prev_q: dict,
            judged: dict[str, dict] | None = None) -> tuple[list, dict]:
    """The items that are new, or whose question text, answer key or reply text differs from dev2's; reasons counted.
    Items of the question files (of this row's sets) with no usable row here are `missing` (ids in why["missing_ids"])."""
    judged = judged or {}
    out, why = [], Counter()
    bad = {i for i, r in got.items() if "error" in r or r.get("llm_unreachable") or not r.get("reply")}
    sets = {r.get("set") or row for r in got.values()} | {r.get("set") or row for r in prev.values()} | ({row} if row in now_q else set())
    missing = sorted({i for s in sets for i in now_q.get(s, {})} - (set(got) - bad))
    got = {i: r for i, r in got.items() if i not in bad}
    for i, r in sorted(got.items()):
        s = r.get("set") or row
        q, pq = now_q.get(s, {}).get(i), prev_q.get(s, {}).get(i)
        if q is None:
            why["not_in_the_question_file"] += 1
            continue
        old = prev.get(i)
        text = ((r.get("reply") or {}).get("reply") or "")
        if old is None or pq is None:
            reason = "new"
        elif pq["question"] != q["question"]:
            reason = "question_changed"
        elif key(pq) != key(q) or (i in judged and any(q.get(k) != v for k, v in key(judged[i]).items())):
            # (the judges' rows may leave fields out, e.g. lang: only the fields they were given are compared)
            reason = "key_changed"
        elif ((old.get("reply") or {}).get("reply") or "") != text:
            reason = "reply_changed"
        else:
            why["same"] += 1
            continue
        why[reason] += 1
        out.append(judge_row(row, q, r))
    result = dict(why)
    if missing:
        result |= {"missing": len(missing), "missing_ids": missing}
    return out, result


def write_jsonl(path: Path, items: list[dict]) -> None:
    path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items), "utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path, default=ROOT / "gpu_job/data1/out")
    ap.add_argument("--prev", type=Path, default=ROOT / "gpu_job/dev2/out")
    ap.add_argument("--prev-commit", default="dacc7ab")
    ap.add_argument("--out", type=Path, default=ROOT / "gpu_job/data1")
    a = ap.parse_args()
    rep, jin = a.out / "report", a.out / "judge_input"
    rep.mkdir(parents=True, exist_ok=True)
    jin.mkdir(parents=True, exist_ok=True)
    now_q, prev_q = questions(), questions(a.prev_commit)
    report = {"provenance": provenance(a.run), "rows": {}, "changed_vs_dev2": {}}
    for row in ROWS:
        got, prev = rows(a.run / row / "matrix.jsonl"), rows(a.prev / row / "matrix.jsonl")
        sets = [s for s in now_q if s in ("dev150", "ai_dev", "dev_g3", "dev_g4", "dev_g5")] if row == "dev" else [row]
        for s in sets:
            report["rows"][s] = mechanics(s, {i: r for i, r in got.items() if (r.get("set") or row) == s}, now_q[s])
        if row in FULL_ROWS:
            ok = {i for i, r in got.items() if "error" not in r and not r.get("llm_unreachable") and r.get("reply")}
            items = [judge_row(row, q, got[i]) for i, q in now_q[row].items() if i in ok]
            write_jsonl(jin / f"{row}.jsonl", items)
            missing = sorted(set(now_q[row]) - ok)
            report["changed_vs_dev2"][row] = {"new_set_all_items": len(items),
                                              **({"missing": len(missing), "missing_ids": missing} if missing else {})}
        else:
            items, why = changed(row, got, prev, now_q, prev_q, judged_keys(a.prev, row))
            write_jsonl(jin / f"{row}.changed.jsonl", items)
            report["changed_vs_dev2"][row] = why
    walls = [r["wall_s"] for row in ROWS for r in rows(a.run / row / "matrix.jsonl").values() if isinstance(r.get("wall_s"), (int, float))]
    report["latency_all"] = {"n": len(walls), "median_s": median(walls), "p95_s": p95(walls)}
    dev = rows(a.run / "dev" / "matrix.jsonl")
    hazard = {}
    for s, label in (("dev150", "CLARIFY"), ("dev150", "ABSTAIN"), ("ai_dev", "no_data")):
        ids = [i for i, q in now_q[s].items() if (q.get("expected_gate") or q.get("type")) == label]
        rep_of = {i: (dev.get(i) or {}).get("reply") or {} for i in ids}  # answered: id -> flow.next (business is a hand-off)
        hazard[f"{s}:{label}"] = {"n": len(ids), "answered": {i: (r.get("flow") or {}).get("next") for i, r in sorted(rep_of.items())
                                                              if r.get("status") == "answer"}}
    report["hazard_mechanical"] = hazard
    if (a.run / "dev_sel" / "matrix.jsonl").exists():
        report["dev_sel"] = dev2_report.sel(a.run, rep)
    if (a.run / "dev_overlap" / "matrix.jsonl").exists():
        report["dev_overlap"] = dev2_report.overlap(a.run)
    report["dev_table"] = table(rows(a.run / "dev_table" / "matrix.jsonl"), now_q["dev_table"])
    for s in ("dev_proto", "dev_neg"):
        m = a.run / s / "matrix.jsonl"
        if m.exists():
            gpu_report.main(m, rep / s, ROOT / SETS[s])
    (rep / "data1_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", "utf-8")
    md = ["# Data-Fix-1 GPU session: mechanics (no verdict)", "",
          f"- first row load {report['provenance']['first_row_load_s']} s (encode), other rows {report['provenance']['other_rows_load_s']}",
          f"- all rows: {report['latency_all']}", "", "| set | questions | rows | missing | errors | status | median s | p95 s |",
          "|---|---|---|---|---|---|---|---|"]
    for s, m in report["rows"].items():
        md.append(f"| {s} | {m['questions']} | {m['rows']} | {len(m['missing'])} | {len(m['errors'])} | {m['status']} | "
                  f"{m['median_s']} | {m['p95_s']} |")
    md += ["", "## changed vs dev2 (judge input)", ""] + [f"- {k}: {v}" for k, v in report["changed_vs_dev2"].items()]
    md += ["", "## hazard (mechanical: answered where the key says clarify / abstain / no data)", ""]
    md += [f"- {k}: {v['n']} items, answered {v['answered']}" for k, v in hazard.items()]
    (rep / "data1_report.md").write_text("\n".join(md) + "\n", "utf-8")
    brief = {k: v for k, v in report.items() if k in ("rows", "changed_vs_dev2", "latency_all", "hazard_mechanical")}
    print(json.dumps(brief, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
