#!/usr/bin/env python3
"""GPU run 3 (docs/briefs/2026-12-16/C-rownumber-spec.md, rule 3): the two versions of one boot, side by side, on CPU.

  DEXRAG_MVP=3 python3 eval/run3/assemble3.py --run gpu_job/run3/out --run2 gpu_job/run2/out --out DIR

The run (flow1s2_launch.sh --run3) wrote one directory per row: `<set>_rn` rows ran with DEXRAG_ROWNUM=1 (ON), rows
named `<set>` with it unset (OFF = cand2); W1 off (DEXRAG_ROWPRINT=0), W2 on, W0 trace on, in both. Unlike run 2, ON
and OFF are separate model outputs (the prompt differs), so nothing is rebuilt from the other version. Checks, then the
rule-3 numbers per version:

  rebuild   every fact row is rebuilt from its own trace (eval/run2/assemble.py fact_reply + final_reply, the switch as
            its row ran) and must equal the stored reply: `mismatch` otherwise (exit 1). It proves the stored replies
            are this code's.
  new_sets  dev_rowq, dev_list, dev_noprod, per set and together, ON: every table fact the model wrote, by
            table_facts' kinds; `rate` = printed (row form, or quote form printed by W1 beneath C) / (printed + dropped
            + unprinted) (spec: >= 95 %; stop rule < 90 %); the dropped ones by reason. OFF the same count (all quote
            form; nothing printed) for reference.
  baseline  the OFF reply each ON reply is compared with: this run's OFF row when there is one, else run 2's stored
            reply (--run2; same cand2 code, proven on CPU by eval/c_rownum/offcheck.py; another boot). `drift`: for the
            sets with an OFF row here, how many OFF replies equal run 2's (how far another boot's OFF can stand in).
  judge     DIR/pairs.jsonl: every id whose ON reply differs from its baseline (all ids of the new sets), with both
            replies, for the two blind judges (new confirmed factual errors, 511 pass / errors / hazards, the 10 rescue
            and 5 unanswered ids, ds2-001 / ds3-018); the judges' verdicts are not computed here.
  watch     the 10 rescue ids, the 5 unanswered ids, ds2-001 and ds3-018: ON and OFF status and whether ON printed a
            row (input for the judges; a pass is theirs to give).
  latency   wall_s p50 / p95 per version over every row and over the fact path (spec: p95 <= 30 s).
Writes DIR/summary.json, DIR/pairs.jsonl, DIR/replies.jsonl.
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
sys.path[:0] = [str(ROOT), str(ROOT / "eval" / "run2"), str(ROOT / "eval" / "w1_rowprint"), str(ROOT / "eval" / "flow1")]
os.environ.setdefault("DEXRAG_MVP", "3")

import assemble as A2  # noqa: E402  (eval/run2/assemble.py)
import mvp4  # noqa: E402
import retrieve  # noqa: E402

NEW_SETS = A2.NEW_SETS
S1_POPULATION = A2.S1_POPULATION
RESCUE = ("g3d-017", "g3d-022", "mvp3-248", "dl-003", "dn-008", "dn-010", "do-022", "do-023", "dp-026", "dp-061")
UNANSWERED = ("mvp3-248", "g3d-022", "dl-003", "dn-008", "dp-026")  # fable-gate3-pivot.md 三 (a)
FOCUS = ("ds2-001", "ds3-018")
ON_SUFFIX = "_rn"


@contextlib.contextmanager
def rownum(on: bool):
    old = os.environ.pop("DEXRAG_ROWNUM", None)
    if on:
        os.environ["DEXRAG_ROWNUM"] = "1"
    try:
        yield
    finally:
        os.environ.pop("DEXRAG_ROWNUM", None)
        if old is not None:
            os.environ["DEXRAG_ROWNUM"] = old


PRINTED = ("printed: row form", "printed: quote form, W1 beneath C")


def table_facts(ans: dict) -> dict:
    """The row-number count of one fact reply, every table fact the model wrote (kept or dropped):
      printed: row form                    a row fact code accepted and printed (mvp4.row_fact)
      printed: quote form, W1 beneath C    a quote-form fact on a table row, printed as that row (mvp4.passage_row_c)
      dropped: row form: <reason>          a row fact dropped (tag not in passage, key, column, …)
      dropped: quote form on a table row   a quote-form fact on a table row the check dropped (number check, …)
      unprinted: quote form kept           a quote-form fact on a table row kept as the model's sentence"""
    c = collections.Counter()
    for kept, cl in [(True, x) for x in ans.get("claims") or []] + [(False, x) for x in ans.get("dropped") or []]:
        if "row_tag" in cl:
            c["printed: row form" if kept else "dropped: row form: " + str(cl.get("reason"))] += 1
            continue
        if kept and cl.get("row"):
            c["printed: quote form, W1 beneath C"] += 1
            continue
        cite = A2.cite_of(cl, ans.get("ps") or [])
        if cite and isinstance(cl.get("quote"), str) and A2.replay.table_line_hits({"quote": cl["quote"], "cite": cite}):
            c["unprinted: quote form kept" if kept else "dropped: quote form on a table row"] += 1
    return c


def pct(xs: list[float], p: float) -> float | None:
    xs = sorted(x for x in xs if x is not None)
    return round(xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))], 2) if xs else None


def rate(c: collections.Counter) -> float | None:
    """printed / (printed + dropped + unprinted): a dropped row fact (a wrong tag, key or column) counts against the
    rate, as does a table fact the check dropped or kept as a sentence (C-spec challenge 2026-12-16, 3)."""
    d = sum(c.values())
    return round(sum(c[k] for k in PRINTED) / d, 4) if d else None


def rebuild(q: str, r: dict, by_id: dict, on: bool) -> tuple[str | None, dict]:
    fact = r.get("fact") or {}
    if not fact or "trace" not in fact or (A2.path_of(fact) == "fact" and "llm_raw" not in fact["trace"]):
        return None, {}
    with rownum(on):
        f = A2.fact_reply(q, fact, by_id, on=False)  # W1 off (DEXRAG_ROWPRINT=0 on the host)
    return A2.final_reply(q, r, f, fact["status"]), f


def assemble(rows: list[tuple[str, dict]], run2: dict[str, dict], qs: dict[str, str], by_id: dict) -> tuple[list, list, dict]:
    recs: dict[tuple[str, str], dict] = {}
    count = {"on": collections.defaultdict(collections.Counter), "off": collections.defaultdict(collections.Counter)}
    for name, r in rows:
        v = "on" if name.endswith(ON_SUFFIX) else "off"
        q = qs[r["id"]]
        stored = r["reply"].get("reply")
        got, f = rebuild(q, r, by_id, v == "on")
        path = A2.path_of(r.get("fact") or {}) if r.get("fact") else "no_fact_trace"
        recs[v, r["id"]] = {"id": r["id"], "set": r.get("set"), "row": name, "version": v, "path": path,
                            "gate": ((r.get("fact") or {}).get("trace") or {}).get("gate"),
                            "status": (r["reply"] or {}).get("status"), "reply": stored, "wall_s": r.get("wall_s"),
                            "rebuilt": got == stored, "row_printed": any("row_tag" in c for c in f.get("claims") or [])}
        if r.get("set") in NEW_SETS and path == "fact":
            count[v][r["set"]].update(table_facts(f))
    ids = sorted({i for _, i in recs})
    pairs, out = [], []
    for i in ids:
        on, off = recs.get(("on", i)), recs.get(("off", i))
        base = ({"source": "run3_off", "reply": off["reply"], "status": off["status"]} if off else
                {"source": "run2", "reply": run2[i]["reply"].get("reply"), "status": run2[i]["reply"].get("status")}
                if i in run2 else None)
        out.append({"id": i, "on": on, "off": off,
                    "run2_reply": run2[i]["reply"].get("reply") if i in run2 else None})
        if on and base and (on["reply"] != base["reply"] or on["set"] in NEW_SETS):
            # path / gate: an S1-path pair differs by the S1 same-value fix (in this tree, not in run 2), not by C
            pairs.append({"id": i, "set": on["set"], "question": qs[i], "baseline_source": base["source"],
                          "path": on["path"], "gate": on["gate"],
                          "off_reply": base["reply"], "on_reply": on["reply"]})
    on_rows = [r for r in recs.values() if r["version"] == "on"]
    off_rows = [r for r in recs.values() if r["version"] == "off"]
    tot = {v: sum(count[v].values(), collections.Counter()) for v in count}
    drift = collections.Counter()
    for r in off_rows:
        if r["id"] in run2:
            drift["same as run 2" if r["reply"] == run2[r["id"]]["reply"].get("reply") else "differs from run 2"] += 1

    def lat(rs):
        return {"rows": len(rs), "p50_all": pct([x["wall_s"] for x in rs], .5), "p95_all": pct([x["wall_s"] for x in rs], .95),
                "p95_fact_path": pct([x["wall_s"] for x in rs if x["path"] == "fact"], .95)}

    def watch(i):
        on, off = recs.get(("on", i)), recs.get(("off", i))
        b = off or ({"status": run2[i]["reply"].get("status"), "row": "run2"} if i in run2 else {})
        return {"on_status": on and on["status"], "on_row_printed": on and on["row_printed"],
                "off_status": b.get("status"), "off_from": "run3" if off else "run2" if i in run2 else None}

    summary = {
        "rows": {"on": len(on_rows), "off": len(off_rows)},
        "mismatch_ids": sorted(f"{r['version']}:{r['id']}" for r in recs.values() if not r["rebuilt"]),
        "new_sets": {"per_set": {s: {"on": dict(count["on"][s]), "on_rate": rate(count["on"][s]),
                                     "off": dict(count["off"][s])} for s in NEW_SETS},
                     "on_total": dict(tot.get("on", {})), "on_rate": rate(tot.get("on", collections.Counter())),
                     "stop_rule_rate_below_0.9": (rate(tot["on"]) < 0.9) if rate(tot.get("on", collections.Counter())) is not None else None,
                     "target_0.95_met": (rate(tot["on"]) >= 0.95) if rate(tot.get("on", collections.Counter())) is not None else None},
        "s1_population_511": {"on_rows": sum(r["set"] in S1_POPULATION for r in on_rows),
                              "off_rows_this_run": sum(r["set"] in S1_POPULATION for r in off_rows),
                              "on_differs_from_baseline": sum(1 for p in pairs if p["set"] in S1_POPULATION)},
        "baseline_drift_vs_run2": dict(drift),
        "watch": {"rescue10": {i: watch(i) for i in RESCUE}, "unanswered5": list(UNANSWERED),
                  "focus": {i: watch(i) for i in FOCUS}},
        "latency": {"on": lat(on_rows), "off": lat(off_rows)},
        "judge_pairs": len(pairs),
        "needs_judges": ["new confirmed factual errors per new set (0 each, vs OFF)", "511 pass >= 487, confirmed errors <= 7 "
                         "and none new, hazards new 0", "rescue10 >= 6", "unanswered5 -> pass >= 3",
                         "ds2-001 / ds3-018 no factual error"],
    }
    return out, pairs, summary


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path, required=True, help="the fetched out/ of run 3")
    ap.add_argument("--run2", type=Path, help="run 2's out/: the OFF baseline of the sets run 3 ran ON only")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    if os.environ.get("DEXRAG_S1") not in (None, "1") or os.environ.get("DEXRAG_TRUTH1") \
            or os.environ.get("DEXRAG_ROWPRINT") not in (None, "0") or os.environ.get("DEXRAG_ROWNUM"):
        sys.exit("refused: run with DEXRAG_S1, DEXRAG_TRUTH1, DEXRAG_ROWNUM unset and DEXRAG_ROWPRINT unset or 0, as the run")
    qs = A2.questions([ROOT / f for f in A2.QUESTION_FILES])
    rows = A2.read_rows(a.run)
    run2 = {r["id"]: r for _, r in A2.read_rows(a.run2)} if a.run2 else {}
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    out, pairs, summary = assemble(rows, run2, qs, by_id)
    a.out.mkdir(parents=True, exist_ok=True)
    dump = lambda xs: "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in xs)  # noqa: E731
    (a.out / "replies.jsonl").write_text(dump(out), "utf-8")
    (a.out / "pairs.jsonl").write_text(dump(pairs), "utf-8")
    (a.out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 1 if summary["mismatch_ids"] else 0


if __name__ == "__main__":
    sys.exit(main())
