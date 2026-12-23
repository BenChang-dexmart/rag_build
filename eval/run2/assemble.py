#!/usr/bin/env python3
"""GPU run 2 (docs/briefs/2026-12-15/fable-gate3-pivot.md 六; PLAN 九-14): both versions from one model output, on CPU.

  DEXRAG_MVP=3 python3 eval/run2/assemble.py --run gpu_job/run2/out --out DIR \
      [--run1 gpu_job/run1/out --run1-index /data/tmp/dx/data1-proof]

The run was made with DEXRAG_ROWPRINT unset (OFF = the version before W1) and the W0 trace on: every fact reply keeps
the model's raw output (trace.llm_raw) and its dropped quotes. For every flow row of OUT/<row>/matrix.jsonl:

  OFF  the post-model steps of demo/server.py _ask_fact (mvp4.answer on llm_raw over the recorded passages, then the
       W2 / inferred-scope lead) and flow.ask's last step (the controller's recorded choice) are run again with the
       switch off. The result must equal the stored reply byte for byte; a row where it does not is `off_mismatch` and
       gets no ON reply (its assembly is not proven).
  ON   the same steps with DEXRAG_ROWPRINT=1. The controller's choice is the recorded one (no model on CPU); a row
       whose ON reply would need a further step the run did not record is `on_unassemblable`.
  Rows with no model output under W1 (FT-3a ask-back, no route) and the S1 per-group path (W1 does not print rows
       there, demo/server.py) are the stored reply in both versions.

Writes DIR/replies.jsonl (id, set, row, path, status, off, on, differs), DIR/differs.jsonl (the rows where ON != OFF,
for the blind judges), DIR/summary.json:
  - counts per status, rows where ON differs;
  - new_sets: under ON, the model's claims in dev_rowq, dev_list, dev_noprod whose quote is on a table row of the
    cited pages (eval/w1_rowprint/replay.py table_line_hits), and how many of them W1 printed as a row. `rate` (the
    stop rule's number, PLAN 九-14: < 90 % -> C) is over the KEPT claims (PM 2026-12-16, the W1 CPU metric's basis);
    `rate_kept_and_dropped_reference_only` adds the dropped ones and is for reference only;
  - run1 (with --run1): the S1 population (511) OFF replies against run1's. Inputs unchanged = the question file's
    sha256 is run1's, the recorded chunk ids are the same in the same order, and every passage text built from them is
    the same on run1's index (--run1-index: a tree whose index_mvp3/chunks.jsonl and index/lookup_v3.jsonl are the
    ones run1's provenance pins) as on this one. Those replies must be identical; the others are counted as changed.
  - W2 (the run had DEXRAG_ONESERIES=1, PM 2026-12-16): W2 changes the route before the model call, so a row it
    routed (trace.gate "one_series") has no OFF-without-W2 version on CPU. Such rows are marked w2_route_change
    (OFF and ON here both keep W2) and listed with their count; in the run1 check a 511 row W2 routed counts as
    inputs changed ("W2 route change"), never as unchanged.
Exit 1 when a row is off_mismatch or an unchanged-input 511 reply differs from run1.
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "eval" / "w1_rowprint"), str(ROOT / "eval" / "flow1")]
os.environ.setdefault("DEXRAG_MVP", "3")

import flow  # noqa: E402
import infer_scope  # noqa: E402
import mvp4  # noqa: E402
import replay  # noqa: E402  (the W1 CPU harness: table_line_hits)
import retrieve  # noqa: E402
import scope  # noqa: E402
import series_check  # noqa: E402

NEW_SETS = ("dev_rowq", "dev_list", "dev_noprod")
S1_POPULATION = ("dev150", "dev_g3", "dev_g4", "dev_g5", "dev_sibling", "dev_unstated", "dev_layout", "dev_proto",
                 "dev_neg", "dev_overlap", "dev_table")  # 511 = run1's pre1 rows without dev_sel (40) and ai_dev (48)
QUESTION_FILES = ("eval/mvp3_dev.jsonl", "eval/graph1/dev_g3.jsonl", "eval/graph1/dev_g4.jsonl", "eval/graph1/dev_g5.jsonl",
                  "eval/sibling/dev_sibling.jsonl", "eval/unstated/dev_unstated.jsonl", "eval/layout/dev_layout.jsonl",
                  "eval/proto/dev_proto.jsonl", "eval/proto/dev_neg.jsonl", "eval/overlap/dev_overlap.jsonl",
                  "eval/table/dev_table.jsonl", "eval/sibling2/dev_sibling2.jsonl", "eval/cond/dev_cond.jsonl",
                  "eval/default/dev_default.jsonl", "eval/scope/dev_scope.jsonl", "eval/rowq/dev_rowq.jsonl",
                  "eval/rowq/dev_list.jsonl", "eval/noprod/dev_noprod.jsonl")
MATRIX_SETS = {"dev150": "eval/mvp3_dev.jsonl", "ai_dev": "eval/reason1/ai_dev.jsonl", "dev_g3": "eval/graph1/dev_g3.jsonl",
               "dev_g4": "eval/graph1/dev_g4.jsonl", "dev_g5": "eval/graph1/dev_g5.jsonl"}  # matrix.SETS (packed rows)


@contextlib.contextmanager
def rowprint(on: bool):
    old = os.environ.pop("DEXRAG_ROWPRINT", None)
    if on:
        os.environ["DEXRAG_ROWPRINT"] = "1"
    try:
        yield
    finally:
        os.environ.pop("DEXRAG_ROWPRINT", None)
        if old is not None:
            os.environ["DEXRAG_ROWPRINT"] = old


def questions(files: list[Path]) -> dict[str, str]:
    out: dict[str, str] = {}
    for f in files:
        for line in f.read_text("utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if out.setdefault(r["id"], r["question"]) != r["question"]:
                    sys.exit(f"question {r['id']}: two different texts")
    return out


def read_rows(run: Path) -> list[tuple[str, dict]]:
    """(row directory, flow row) for every OUT/<row>/matrix.jsonl; a later line of the same id replaces an earlier one."""
    out = []
    for m in sorted(run.glob("*/matrix.jsonl")):
        seen: dict[str, dict] = {}
        for line in m.read_text("utf-8").splitlines():
            r = json.loads(infer_scope.as_now(line)) if line.strip() else {}
            if r.get("step") == "flow" and "reply" in r:
                seen[r["id"]] = r
        out += [(m.parent.name, r) for r in seen.values()]
    return out


def passages(trace: dict, by_id: dict) -> list[dict]:
    return [mvp4.passage(cid, by_id) for cid in trace.get("chunk_ids") or []]


def path_of(fact: dict) -> str:
    tr = fact.get("trace") or {}
    if tr.get("gate") == "series_differs":
        return "no_model:series_differs"
    if "s1" in tr:
        return "s1"  # demo/server.py: W1 prints no row on the S1 per-group path
    if not tr.get("route"):
        return "no_model:no_route"
    return "fact"


def fact_reply(question: str, fact: dict, by_id: dict, on: bool) -> dict:
    """demo/server.py _ask_fact after the model call, on the recorded raw output and passages."""
    tr, lg = fact["trace"], mvp4.lang(question)
    gate = tr.get("gate")
    if path_of(fact) != "fact":
        return {"status": fact["status"], "reply": fact["reply"], "claims": [], "dropped": [], "ps": []}
    ps = passages(tr, by_id)
    inferred = tr.get("searched") is not None
    first_route = [] if (gate == "one_series" or inferred) else list(tr["route"])  # the route before W2 / infer
    if not scope.named(question, first_route):
        series = series_check.verdict(question)
        if series:  # FT-3a: not `differs` here (that reply has no model output)
            ps = series_check.mark_same(ps, series)
    with rowprint(on):
        ans = mvp4.answer({"id": "live", "question": question}, {"text": tr["llm_raw"]}, ps)
    if gate == "one_series":
        one = tr["route"][0]
        ans = ({**ans, "reply": infer_scope.one_series_lead(one, question, lg) + "\n" + ans["reply"]}
               if ans["status"] == "answer" else mvp4.answer({"id": "live", "question": question}, None, None))
    elif inferred:
        if ans["status"] == "answer":
            ans = {**ans, "reply": infer_scope.lead("+".join(tr["route"]), gate, lg) + "\n" + ans["reply"]}
        elif not (mvp4.s1_on() and gate == "protocol" and ans["status"] == "abstain"):
            ans = mvp4.answer({"id": "live", "question": question}, None, None)
    return ans | {"ps": ps}


def final_reply(question: str, row: dict, fact: dict, off_status: str) -> str | None:
    """flow.ask's last step for the recorded choice; None when the reply would be a further step's the run did not keep."""
    rep = row["reply"]
    ctl = rep.get("flow") or {}
    choice, why = ctl.get("next"), ctl.get("reason") or ""
    if choice is None:
        return None
    if choice == "finish":
        return fact["reply"]
    if choice not in flow.FURTHER:
        return flow.fixed(choice, question, fact)["reply"]
    if "further step failed" in why:
        return fact["reply"]
    if "fact" in rep:  # the further step's reply stood: it is recorded whole
        keep = rep.get("status") != "answer" and (fact["status"] == "answer" or fact["status"] == "clarify" and not rep.get("final"))
        return fact["reply"] if keep else rep["reply"]
    if "further step gave no answer; fact reply kept" in why:  # that reply (not recorded) gave no answer
        if fact["status"] == "answer" or fact["status"] == "clarify" == off_status:
            return fact["reply"]
        return None
    return fact["reply"]  # the further step returned nothing


def cite_of(cl: dict, ps: list[dict]) -> list | None:
    if cl.get("cite"):
        return list(cl["cite"])
    n = cl.get("passage")
    if isinstance(n, int) and 1 <= n <= len(ps):
        p = ps[n - 1]
        return [p["doc_id"], p["pages"][0], p["pages"][-1]]
    return None


def table_claims(ans: dict) -> list[tuple[bool, bool, str]]:
    """(kept, printed as a row, why not) for every claim of the model (kept or dropped) quoting a table row of its
    pages."""
    out = []
    for kept, cl in [(True, c) for c in ans.get("claims") or []] + [(False, c) for c in ans.get("dropped") or []]:
        cite = cite_of(cl, ans.get("ps") or [])
        if not cite or not isinstance(cl.get("quote"), str) or not replay.table_line_hits({"quote": cl["quote"], "cite": cite}):
            continue
        out.append((kept, bool(cl.get("row")), "" if cl.get("row") else (cl.get("reason") or "kept on the path before W1")))
    return out


def rate(a: int, b: int) -> float | None:
    return round(a / b, 4) if b else None


def w2_routed(fact: dict | None) -> bool:
    """W2 (one_series) chose this row's route before the model call."""
    return ((fact or {}).get("trace") or {}).get("gate") == "one_series"


def assemble(rows: list[tuple[str, dict]], qs: dict[str, str], by_id: dict) -> tuple[list[dict], dict]:
    out, new = [], collections.Counter()
    why_not = collections.Counter()
    for name, r in rows:
        q, fact = qs[r["id"]], r.get("fact")
        rec = {"id": r["id"], "set": r.get("set"), "row": name, "stored": r["reply"].get("reply"),
               "w2_route_change": w2_routed(fact)}
        if not fact or "trace" not in fact or (path_of(fact) == "fact" and "llm_raw" not in fact["trace"]):
            out.append(rec | {"path": "no_fact_trace", "status": "off_mismatch", "off": None, "on": None, "differs": None})
            continue
        rec["path"] = path_of(fact)
        off_f = fact_reply(q, fact, by_id, on=False)
        off = final_reply(q, r, off_f, fact["status"])
        if off != rec["stored"] or off_f["reply"] != fact["reply"]:
            out.append(rec | {"status": "off_mismatch", "off": off, "on": None, "differs": None})
            continue
        on_f = fact_reply(q, fact, by_id, on=True)
        on = final_reply(q, r, on_f, fact["status"])
        status = "assembled" if on is not None else "on_unassemblable"
        out.append(rec | {"status": status, "off": off, "on": on, "differs": None if on is None else on != off})
        if r.get("set") in NEW_SETS and rec["path"] == "fact":
            for kept, ok, why in table_claims(on_f):
                new["table-row claims"] += 1
                new["printed as a row"] += ok
                new["kept table-row claims"] += kept
                new["kept printed as a row"] += kept and ok
                why_not[why] += not ok
    for x in out:
        x.pop("stored")
    st = collections.Counter(x["status"] for x in out)
    summary = {"rows": len(out), "status": dict(st), "paths": dict(collections.Counter(x["path"] for x in out)),
               "on_differs": sum(bool(x["differs"]) for x in out),
               "off_mismatch_ids": sorted(x["id"] for x in out if x["status"] == "off_mismatch"),
               "on_unassemblable_ids": sorted(x["id"] for x in out if x["status"] == "on_unassemblable"),
               "w2_route_change": {"count": sum(x["w2_route_change"] for x in out),
                                   "in_511": sum(x["w2_route_change"] for x in out if x["set"] in S1_POPULATION),
                                   "ids": sorted(x["id"] for x in out if x["w2_route_change"])},
               "new_sets": {"sets": list(NEW_SETS), **dict(new),
                            # PRIMARY (PM 2026-12-16): kept table-row claims, the W1 CPU 95 % metric's basis; the
                            # stop rule (< 90 % -> C) is decided on this one
                            "rate": rate(new["kept printed as a row"], new["kept table-row claims"]),
                            "stop_rule_C": (rate(new["kept printed as a row"], new["kept table-row claims"]) < 0.9)
                            if new["kept table-row claims"] else None,
                            "rate_kept_and_dropped_reference_only": rate(new["printed as a row"], new["table-row claims"]),
                            "not_printed": dict(why_not)}}
    return out, summary


@contextlib.contextmanager
def other_index(tree: Path):
    """mvp4.passage on another tree's index (L rows from its lookup_v3); this one's again afterwards."""
    import lookup_v3
    old = lookup_v3.OUT
    lookup_v3.OUT = tree / "index" / "lookup_v3.jsonl"
    mvp4.lookup_recs.cache_clear()
    try:
        yield {c["chunk_id"]: c for c in retrieve.visible([json.loads(x) for x in (tree / "index_mvp3" / "chunks.jsonl")
                                                           .read_text("utf-8").splitlines() if x.strip()])}
    finally:
        lookup_v3.OUT = old
        mvp4.lookup_recs.cache_clear()


def set_hashes(run: Path) -> dict[str, str]:
    """set name -> sha256 of its question file, from each row's provenance.json (sets files, or matrix.py's packed sets)."""
    out = {}
    for p in run.glob("*/provenance.json"):
        prov = json.loads(p.read_text("utf-8"))
        for s in prov.get("sets") or []:
            out[s["set"]] = s["sha256"]
        packed = prov.get("packed") or {}
        if not prov.get("sets"):
            out.update({name: packed[f] for name, f in MATRIX_SETS.items() if f in packed})
    return out


def texts(ids: list[str], by_id: dict) -> list[str | None]:
    out = []
    for cid in ids:
        try:
            out.append(mvp4.passage(cid, by_id)["text"])
        except (KeyError, StopIteration):
            out.append(None)
    return out


def against_run1(rows: list[tuple[str, dict]], run: Path, run1: Path, run1_tree: Path, by_id: dict) -> dict:
    old = {r["id"]: r for _, r in read_rows(run1)}
    h2, h1 = set_hashes(run), set_hashes(run1)
    pop = [r for _, r in rows if r.get("set") in S1_POPULATION]
    ids_of = lambda r: list(((r.get("fact") or {}).get("trace") or {}).get("chunk_ids") or [])  # noqa: E731
    with other_index(run1_tree) as by_id1:
        t1 = {r["id"]: texts(ids_of(old[r["id"]]), by_id1) for r in pop if r["id"] in old}
    c, differ, changed = collections.Counter(), [], collections.Counter()
    for r in pop:
        o = old.get(r["id"])
        if o is None:
            c["not in run1"] += 1
            continue
        why = ("W2 route change" if w2_routed(r.get("fact")) else
               "question file" if h2.get(r["set"]) is None or h2.get(r["set"]) != h1.get(r["set"]) else
               "chunk ids" if ids_of(r) != ids_of(o) else
               "passage text" if None in t1[r["id"]] or texts(ids_of(r), by_id) != t1[r["id"]] else "")
        if why:
            c["inputs changed"] += 1
            changed[why] += 1
            continue
        c["inputs unchanged"] += 1
        if r["reply"].get("reply") == o["reply"].get("reply"):
            c["identical"] += 1
        else:
            differ.append(r["id"])
    return {"population": len(pop), **dict(c), "changed_by": dict(changed), "unchanged_but_different": sorted(differ)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path, required=True, help="the fetched out/ of the run (one directory per row)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--questions", type=Path, nargs="*", help="question files (default: the run's 18 dev files)")
    ap.add_argument("--run1", type=Path, help="GPU run 1's out/")
    ap.add_argument("--run1-index", type=Path, help="a tree holding run1's index_mvp3/ and index/lookup_v3.jsonl")
    a = ap.parse_args()
    if os.environ.get("DEXRAG_S1") not in (None, "1") or os.environ.get("DEXRAG_TRUTH1"):
        sys.exit("refused: the run had DEXRAG_S1 and DEXRAG_TRUTH1 unset (S1 as shipped, no Truth-1)")
    if bool(a.run1) != bool(a.run1_index):
        sys.exit("refused: --run1 and --run1-index go together")
    qs = questions(a.questions or [ROOT / f for f in QUESTION_FILES])
    rows = read_rows(a.run)
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    out, summary = assemble(rows, qs, by_id)
    if a.run1:
        summary["run1_511"] = against_run1(rows, a.run, a.run1, a.run1_index, by_id)
    a.out.mkdir(parents=True, exist_ok=True)
    dump = lambda xs: "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in xs)  # noqa: E731
    (a.out / "replies.jsonl").write_text(dump(out), "utf-8")
    (a.out / "differs.jsonl").write_text(dump(x for x in out if x["differs"]), "utf-8")
    (a.out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    bad = summary["off_mismatch_ids"] or (summary.get("run1_511") or {}).get("unchanged_but_different")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
