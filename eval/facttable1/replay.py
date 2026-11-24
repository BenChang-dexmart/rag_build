"""Fact-Table-1 CPU rules C2, C3, C7 (and C4, C5 for the record) on stored real replies, no model call
(docs/briefs/2026-11-24/spec_facttable1.md section 6). Dev sets only: --runs names run folders under gpu_job/; nothing
sealed is read here (a sealed-judge may point --runs at a sealed run folder, never this agent).

  DEXRAG_MVP=3 python3 eval/facttable1/replay.py [--runs gpu_job/gpu1 gpu_job/s3b gpu_job/dev2] [--out eval/facttable1/replay.json]

Each stored fact claim (no passage number) is matched back to every passage of its trace.chunk_ids for which the
check mvp4.check (this tree; FT-2 is not in it) gives the stored citation, as eval/s3b/replay.py did (removed with
S3b; git show 2199afc:eval/s3b/replay.py). Passages are rebuilt from trace.chunk_ids: the '+b' of a widened chunk is
lost in the trace, so mvp4.widen runs again on the trace's chunks (on trace.searched when the trace has it).
FT-2 (eval/facttable1/ft2.column_check) then runs on the matched claim; readings of different passages that disagree are "ambiguous".

C2 scope: replies both blind judges of a run labelled correct, plus any stored reply of the three runs with the same id
and the same final reply text (a verdict carries over to identical text, as in the runs' reports)."""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
for k, v in {"DEXRAG_MVP": "3", "DEXRAG_ROUTE": "rule", "DEXRAG_TWIN": "0"}.items():  # the GPU runs' provenance env
    os.environ[k] = v

import mvp4  # noqa: E402
import retrieve  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ft2  # noqa: E402  (FT-2, not merged: C2 failed)

BY_ID = {c["chunk_id"]: c for c in retrieve.load_chunks()}
QFILES = ["eval/mvp3_dev.jsonl", "eval/reason1/ai_dev.jsonl", "eval/graph1/dev_g3.jsonl", "eval/graph1/dev_g4.jsonl",
          "eval/graph1/dev_g5.jsonl", "eval/proto/dev_proto.jsonl", "eval/proto/dev_neg.jsonl",
          "eval/overlap/dev_overlap.jsonl", "eval/sel/dev_sel.jsonl", "eval/table/dev_table.jsonl"]


def questions() -> dict[str, dict]:
    out = {}
    for f in QFILES:
        if (ROOT / f).exists():
            for q in map(json.loads, (ROOT / f).read_text("utf-8").splitlines()):
                out[q["id"]] = q
    return out


def matrices(run: Path) -> list[tuple[str, Path]]:
    return sorted((p.parent.relative_to(run).as_posix(), p) for p in run.rglob("matrix.jsonl"))


def rows(run: Path) -> list[dict]:
    out = []
    for name, p in matrices(run):
        for x in p.read_text("utf-8").splitlines():
            r = json.loads(x)
            out.append(r | {"_run": run.name, "_matrix": name})
    return out


def judged(run: Path) -> list[dict]:
    """Every (id, final reply text, J1 label, J2 label) of the run's blind verdicts."""
    items = {}
    for p in list(run.rglob("judge_items.jsonl")) + list((run / "judge_input").glob("*.jsonl")):
        # gpu1: <set>/report/judge_items.jsonl; s3b: report/<set>/judge_items.jsonl; dev2: judge_input/<set>.jsonl
        name = (p.parent.parent.name if p.parent.name == "report" else p.parent.name) if p.name == "judge_items.jsonl" else p.stem
        for x in p.read_text("utf-8").splitlines():
            it = json.loads(x)
            items[(name, it["id"])] = it.get("reply")
    labels = collections.defaultdict(dict)
    for j in ("J1", "J2"):
        for v in map(json.loads, (run / "judge" / f"{j}.jsonl").read_text("utf-8").splitlines()):
            f = re.sub(r"(/judge_items)?\.jsonl$", "", v.get("file") or v.get("set") or "")
            labels[(f, v["id"])][j] = v["label"]
    out = []
    for (f, i), lab in labels.items():
        reply = items.get((f, i))
        out.append({"run": run.name, "file": f, "id": i, "reply": reply, "J1": lab.get("J1"), "J2": lab.get("J2")})
    return out


def final_reply(row: dict) -> str:
    return (row.get("reply") or {}).get("reply") or ""


def passages_of(trace: dict) -> list[dict]:
    plain = [x for x in (trace.get("searched") or trace["chunk_ids"]) if not x.startswith("L")]
    wide = {w.split("+")[0]: w for w in mvp4.widen(plain, BY_ID)}
    return [mvp4.passage(wide.get(c, c), BY_ID) for c in trace["chunk_ids"]]


def replay_claims(fact: dict, question: str) -> list[dict]:
    t = fact.get("trace") or {}
    if fact.get("status") != "answer" or not t.get("chunk_ids"):
        return []
    try:
        passages = passages_of(t)
    except KeyError as exc:  # a chunk id the index no longer has
        # the run's index is older than this tree's (Data-Fix-1 renumbered chunks and Lookup rows): FT-2 needs only the
        # quote and the stored citation
        return [{"text": cl["text"], "quote": cl["quote"], "cite": [cl["doc_id"], *cl["pages"]], "matched": False,
                 "note": f"passage missing: {exc}", "ft2": ft2.column_check(cl["text"], cl["quote"], (cl["doc_id"], *cl["pages"]))}
                for cl in fact["claims"]]
    out = []
    for cl in fact["claims"]:
        want = (cl["doc_id"], *cl["pages"])
        reads = []
        for n in range(1, len(passages) + 1):
            c = {"passage": n, "quote": cl["quote"], "text": cl["text"]}
            r = mvp4.check(c, passages, question)
            if isinstance(r, tuple) and tuple(r) == want:
                reads.append((n, ft2.column_check(c["text"], c["quote"], r)))
        if reads:
            why = {w for _, w in reads}
            out.append({"text": cl["text"], "quote": cl["quote"], "cite": list(want), "matched": True,
                        "passages": [n for n, _ in reads], "ft2": why.pop() if len(why) == 1 else "ambiguous",
                        "ft2_readings": [w for _, w in reads] if len(set(w for _, w in reads)) > 1 else None})
        else:  # not reproduced by this tree's check: FT-2 on the stored citation, marked
            out.append({"text": cl["text"], "quote": cl["quote"], "cite": list(want), "matched": False,
                        "ft2": ft2.column_check(cl["text"], cl["quote"], want)})
    return out


def old_messages(question: str, chunks: list[dict]) -> str:
    """HEAD 2199afc's passage block (before FT-1), for C7."""
    return "\n\n".join(f"[{i}] {c['title']} / {c.get('section_title') or ''} (pages {c['pages'][0]}-{c['pages'][-1]})\n{c['text']}"
                       for i, c in enumerate(chunks, 1))


def c7(fact: dict, question: str) -> dict | None:
    t = fact.get("trace") or {}
    if not t.get("chunk_ids"):
        return None
    try:
        ps = passages_of(t)
    except KeyError:
        return None
    new = mvp4.messages(question, ps)[1]["content"]
    heads = re.findall(r"(?m)^\[(\d+)\] ", new) == re.findall(r"(?m)^\[(\d+)\] ", old_messages(question, ps))
    pos, ordered = 0, True
    for i, c in enumerate(ps, 1):
        at = new.find(f"[{i}] ", pos)
        body = mvp4.shown_text(c["text"].replace(mvp4.JUDGED_TAG, mvp4.JUDGED_SHOWN))  # Data-Fix-1 display (DA-10, DA-16)
        if at < 0 or new.find(body, at) < 0:
            ordered = False
            break
        pos = new.find(body, at) + len(body)
    return {"n": len(ps), "headers": heads, "texts_in_order": ordered,
            "old_len": len(old_messages(question, ps)), "new_len": len(new)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", default=["gpu_job/gpu1", "gpu_job/s3b", "gpu_job/dev2"])
    ap.add_argument("--out", type=Path, default=ROOT / "eval" / "facttable1" / "replay.json")
    a = ap.parse_args()
    qs = questions()
    runs = [ROOT / r for r in a.runs]
    allrows = [r for run in runs for r in rows(run)]
    verdicts = [v for run in runs for v in judged(run)]
    correct = {(v["id"], v["reply"]) for v in verdicts if v["J1"] == v["J2"] == "correct" and v["reply"]}
    direct = collections.Counter(v["run"] for v in verdicts if v["J1"] == v["J2"] == "correct")
    unmatched_verdicts = [v for v in verdicts if v["reply"] is None]

    seen, res = set(), []
    for r in allrows:
        fact = r.get("fact") or r.get("reply") or {}
        q = qs.get(r["id"], {})
        key = (r["id"], final_reply(r))
        both = key in correct
        dup = (r["id"], json.dumps(fact.get("claims"), ensure_ascii=False, sort_keys=True))
        if dup in seen:
            continue
        seen.add(dup)
        claims = replay_claims(fact, q.get("question", ""))
        res.append({"run": r["_run"], "matrix": r["_matrix"], "set": r.get("set"), "id": r["id"],
                    "label": q.get("expected_gate") or q.get("type"), "fact_status": fact.get("status"),
                    "flow": ((r.get("reply") or {}).get("flow") or {}).get("next"), "both_correct": both,
                    "claims": claims, "c7": c7(fact, q.get("question", "")) if claims else None})

    def dropped(x):
        return [c for c in x["claims"] if c["ft2"] and c["ft2"] != "ambiguous"]
    scope_c2 = [x for x in res if x["both_correct"] and x["claims"]]
    c2_drops = [(x, c) for x in scope_c2 for c in dropped(x)]
    c2_abstain = [x for x in scope_c2 if x["claims"] and len(dropped(x)) == len(x["claims"])]
    every = [(x, c) for x in res for c in dropped(x)]
    matched = sum(c["matched"] for x in res for c in x["claims"])
    total = sum(len(x["claims"]) for x in res)
    c7rows = [x["c7"] for x in res if x["c7"]]

    out = {"runs": a.runs, "stored_rows": len(allrows), "distinct_fact_replies": len(res),
           "claims": total, "claims_reproduced_by_check": matched,
           "verdicts": len(verdicts), "both_correct_direct": dict(direct), "verdicts_without_reply_text": len(unmatched_verdicts),
           "c2": {"replies_in_scope": len(scope_c2), "claims_in_scope": sum(len(x["claims"]) for x in scope_c2),
                  "dropped": [{"run": x["run"], "id": x["id"], "text": c["text"], "quote": c["quote"], "reason": c["ft2"],
                               "matched": c["matched"]} for x, c in c2_drops],
                  "answer_to_abstain": [x["id"] for x in c2_abstain],
                  "ambiguous": [{"id": x["id"], "text": c["text"]} for x in scope_c2 for c in x["claims"] if c["ft2"] == "ambiguous"]},
           "ft2_all_replies": [{"run": x["run"], "id": x["id"], "both_correct": x["both_correct"], "text": c["text"],
                                "reason": c["ft2"]} for x, c in every],
           "c3": [{"run": x["run"], "id": x["id"], "claims": x["claims"]} for x in res if x["id"] in ("do-006", "do-018")],
           "c7": {"replies": len(c7rows), "headers_ok": sum(c["headers"] for c in c7rows),
                  "texts_in_order": sum(c["texts_in_order"] for c in c7rows)},
           "rows": res}
    a.out.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")

    print(f"stored rows {len(allrows)}, distinct fact replies {len(res)}, claims {total}, reproduced by check {matched}")
    print(f"verdicts {len(verdicts)} (both correct, direct: {dict(direct)}; without reply text {len(unmatched_verdicts)})")
    print(f"C2 scope: {len(scope_c2)} replies judged correct by both, {out['c2']['claims_in_scope']} claims")
    print(f"C2 FT-2 dropped {len(c2_drops)} claims (rule: <= 2), answer -> abstain {len(c2_abstain)} (rule: 0)")
    for x, c in c2_drops:
        print(f"   {x['run']} {x['id']} [{c['ft2']}] {c['text'][:110]}")
    print(f"   ambiguous readings in scope: {len(out['c2']['ambiguous'])}")
    print(f"FT-2 drops over every stored reply: {len(every)}")
    for x, c in every:
        if not x["both_correct"]:
            print(f"   {x['run']} {x['id']} label={x['label']} [{c['ft2']}] {c['text'][:110]}")
    print("C3:")
    for x in out["c3"]:
        for c in x["claims"]:
            print(f"   {x['run']} {x['id']} ft2={c['ft2']} matched={c['matched']} :: {c['text'][:110]}")
    print(f"C7: replies {len(c7rows)}, passage header numbers as before FT-1 {out['c7']['headers_ok']}, "
          f"passage texts in order {out['c7']['texts_in_order']}")


if __name__ == "__main__":
    main()
