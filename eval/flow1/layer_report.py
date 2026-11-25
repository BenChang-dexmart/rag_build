#!/usr/bin/env python3
"""Pre1 layer report (2026-11-25): for every dev row of the pre1 run, where the pipeline stood -- route, candidates,
citations, status, check drops -- counted mechanically from the recorded reply + trace and the question files' gold.
No verdict here; the optional judge join only reads the judges' files.

usage: python3 eval/flow1/layer_report.py [--run gpu_job/pre1/out] [--out gpu_job/pre1/report/layer_report.json]

Per row (one bucket, first that holds):
  no_gold             the question has no gold (doc_id, page) (an ABSTAIN key, or a set without gold: dev_unstated)
  route_miss          no gold doc in the route's documents: retrieve.doc_products() families in
                      demo/server.search_route(fact trace route) (the product functions, read-only)
  retrieval_miss      a gold doc routable, no gold page among the candidates: fact trace chunk_ids resolved with
                      mvp4.passage (Lookup rows included; the trace keeps only a of a widened 'a+b', so mvp4.widen is
                      re-applied per id; pages [a, b] = a..b), plus the (doc, page)
                      pairs a reasoning reply records in reply.evidence.retrieved
  not_cited           gold page among the candidates, status answer with claims, no claim cites a gold page
  dropped_by_check    gold page among the candidates, status not answer, the trace shows check drops
  not_answered_other  status not answer without drops, or status answer with no claims (e.g. business)
  cited_gold          status answer and a claim cites a gold page
Route and candidates come from row["fact"]["trace"] (the fact step every row ran); the 64 rows whose reply came from a
further step (reasoning / selection / business) keep that trace (trace_source = fact_only). A selection reply never
used the fact route: those rows count where the fact route stood. gold_twins (dev_overlap) are not gold; they are
reported apart (twin_in_candidates / twin_cited).
Judges (optional): gpu_job/pre1/judge/J{1,2}.jsonl, then gpu_job/pre1/judge_full/J{1,2}_*.jsonl (later files win on the
same id); lines that do not parse (a file being written) are skipped. Pass = label in PASS_LABELS.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

ROWS = ("dev", "dev_proto", "dev_neg", "dev_overlap", "dev_table", "dev_sel", "dev_sibling", "dev_unstated", "dev_layout")
QFILES = {"dev150": "eval/mvp3_dev.jsonl", "ai_dev": "eval/reason1/ai_dev.jsonl", "dev_g3": "eval/graph1/dev_g3.jsonl",
          "dev_g4": "eval/graph1/dev_g4.jsonl", "dev_g5": "eval/graph1/dev_g5.jsonl",
          "dev_proto": "eval/proto/dev_proto.jsonl", "dev_neg": "eval/proto/dev_neg.jsonl",
          "dev_overlap": "eval/overlap/dev_overlap.jsonl", "dev_table": "eval/table/dev_table.jsonl",
          "dev_sel": "eval/sel/dev_sel.jsonl", "dev_sibling": "eval/sibling/dev_sibling.jsonl",
          "dev_unstated": "eval/unstated/dev_unstated.jsonl", "dev_layout": "eval/layout/dev_layout.jsonl"}
GOLD_FIELD = {"dev150": "evidence"}  # every other set: "gold"; dev_unstated has neither ("near" is not gold)
BUCKETS = ("no_gold", "route_miss", "retrieval_miss", "not_cited", "dropped_by_check", "not_answered_other", "cited_gold")
PASS_LABELS = frozenset({"correct", "partial", "no_answer_ok", "clarify_ok"})
JUDGE_DIRS = ("gpu_job/pre1/judge", "gpu_job/pre1/judge_full")


def span(pages) -> range:
    """A recorded page span [a, b] -> a..b; a bare int -> that page."""
    if isinstance(pages, int):
        return range(pages, pages + 1)
    p = [x for x in pages or [] if isinstance(x, int)]
    return range(p[0], p[-1] + 1) if p else range(0)


def pairs(doc_id, pages) -> set[tuple[str, int]]:
    return {(doc_id, n) for n in span(pages)}


def gold_of(q: dict, set_name: str) -> set[tuple[str, int]]:
    return {(g["doc_id"], g["page"]) for g in q.get(GOLD_FIELD.get(set_name, "gold")) or []
            if isinstance(g, dict) and g.get("doc_id") and isinstance(g.get("page"), int)}


def twins_of(q: dict) -> set[tuple[str, int]]:
    return {(g["doc_id"], g["page"]) for g in q.get("gold_twins") or [] if isinstance(g, dict)}


def drop_reason(reason: str) -> str:
    """'numbers not in quote: ['2']' -> 'numbers not in quote' (counts by kind)."""
    return re.split(r":\s", reason or "", maxsplit=1)[0].strip() or "?"


def drops(row: dict) -> list[str]:
    """Check-drop reasons: fact trace, reply trace (deduplicated against it) and a reasoning reply's own `dropped`."""
    seen = {}
    for tr in ((row.get("fact") or {}).get("trace") or {}, (row.get("reply") or {}).get("trace") or {}):
        for d in tr.get("dropped") or []:
            if isinstance(d, dict):
                seen[("t", d.get("reason"), d.get("text"), json.dumps(d.get("cite"), sort_keys=True))] = d.get("reason") or ""
    for i, d in enumerate((row.get("reply") or {}).get("dropped") or []):
        if isinstance(d, dict):
            seen[("r", i)] = d.get("reason") or ""
    return [drop_reason(r) for r in seen.values()]


def path_of(reply: dict) -> str:
    r = reply.get("route")
    if isinstance(r, str):
        return r
    return (reply.get("flow") or {}).get("next") or "fact"


def classify(row: dict, gold: set, twins: set, allowed_docs, passage_pages) -> dict:
    """One row's record. allowed_docs(route) -> doc ids; passage_pages(chunk_id) -> {(doc, page)} (None: unknown id)."""
    reply = row.get("reply") or {}
    fact_tr = (row.get("fact") or {}).get("trace")
    tr = fact_tr or reply.get("trace") or {}
    route = list(tr.get("route") or [])
    cand, unresolved = set(), []
    for cid in tr.get("chunk_ids") or []:
        got = passage_pages(cid)
        if got is None:
            unresolved.append(cid)
        else:
            cand |= got
    for e in (reply.get("evidence") or {}).get("retrieved") or []:  # [doc, page] or {doc_id, page(s)} (reason.py)
        if isinstance(e, dict):
            cand |= pairs(e.get("doc_id"), e.get("pages") if e.get("pages") is not None else e.get("page"))
        elif isinstance(e, (list, tuple)) and len(e) == 2:
            cand |= pairs(*e)
    cited = set()
    for c in reply.get("claims") or []:
        if isinstance(c, dict):
            cited |= pairs(c.get("doc_id"), c.get("pages") if c.get("pages") is not None else c.get("page"))
    status = reply.get("status")
    dr = drops(row)
    gdocs = {d for d, _ in gold}
    allowed = set(allowed_docs(route))
    rec = {"id": row.get("id"), "set": row.get("set"), "status": status, "path": path_of(reply),
           "trace_source": "reply" if reply.get("trace") else "fact_only", "route": route, "gate": tr.get("gate"),
           "gold": sorted(gold), "gold_docs": sorted(gdocs),
           "route_has_gold_doc": bool(gdocs & allowed) if gold else None,
           "n_candidates": len(tr.get("chunk_ids") or []), "unresolved_chunk_ids": unresolved,
           "gold_page_in_candidates": bool(gold & cand) if gold else None,
           "gold_doc_not_page_in_candidates": bool(gold) and not (gold & cand) and any(d in gdocs for d, _ in cand),
           "cited_gold_page": bool(gold & cited) if gold else None,
           "cited_gold_doc_other_page": sorted(p for p in cited if p[0] in gdocs and p not in gold),
           "cited_other_doc": sorted({d for d, _ in cited if d not in gdocs}),
           "drops": dict(Counter(dr))}
    if twins:
        rec["twin_in_candidates"] = bool(twins & cand)
        rec["twin_cited"] = bool(twins & cited)
    if not gold:
        b = "no_gold"
    elif not rec["route_has_gold_doc"]:
        b = "route_miss"
    elif not rec["gold_page_in_candidates"]:
        b = "retrieval_miss"
    elif status == "answer" and cited and not rec["cited_gold_page"]:
        b = "not_cited"
    elif status != "answer" and dr:
        b = "dropped_by_check"
    elif status != "answer" or not cited:
        b = "not_answered_other"
    else:
        b = "cited_gold"
    rec["bucket"] = b
    # sanity: a gold page cited although it is not among the recorded candidates (the candidate record is incomplete)
    rec["cited_gold_outside_candidates"] = bool(gold) and bool(gold & cited) and not (gold & cand)
    return rec


def load_jsonl(path: Path) -> list[dict]:
    """Rows of a JSONL file; a line that does not parse (a file being written) is skipped."""
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if isinstance(o, dict):
                out.append(o)
    return out


def judges(root: Path) -> tuple[dict[str, dict[str, dict]], list[str]]:
    """judge -> id -> row; later files win (judge/ before judge_full/, each sorted). Missing files are fine."""
    out, used = {"J1": {}, "J2": {}}, []
    for d in JUDGE_DIRS:
        for j in ("J1", "J2"):
            for p in sorted((root / d).glob(f"{j}.jsonl")) + sorted((root / d).glob(f"{j}_*.jsonl")):
                rows = load_jsonl(p)
                used.append(f"{p.relative_to(root)} ({len(rows)})")
                for r in rows:
                    if r.get("id"):
                        out[j][r["id"]] = r
    return out, used


def verdict(rid: str, jd: dict) -> dict:
    a, b = jd["J1"].get(rid), jd["J2"].get(rid)
    if not a and not b:
        return {"judged": "none"}
    rec = {"J1": a and a.get("label"), "J2": b and b.get("label"),
           "J1_fe": a and a.get("factual_error"), "J2_fe": b and b.get("factual_error")}
    if not (a and b):
        rec["judged"] = "one"
    elif a.get("factual_error") is True and b.get("factual_error") is True:
        rec["judged"] = "confirmed_factual_error"
    elif a.get("label") in PASS_LABELS and b.get("label") in PASS_LABELS:
        rec["judged"] = "both_pass"
    else:
        rec["judged"] = "other_fail"
    return rec


def product_fns():
    """The product's route -> documents and chunk id -> passage, imported read-only under DEXRAG_MVP=3."""
    os.environ.setdefault("DEXRAG_MVP", "3")
    sys.path[:0] = [str(ROOT), str(ROOT / "demo")]
    import mvp4
    import retrieve
    from demo import server
    doc_fam = retrieve.doc_products()
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}

    def allowed_docs(route):
        fams = set(server.search_route(list(route))) if route else set()
        return {d for d, f in doc_fam.items() if f in fams}

    def passage_pages(cid):
        # the trace records a widened passage 'a+b' by a's id only (mvp4.passage keeps a's chunk_id): re-apply the
        # product's widen rule (PH-10) to each recorded id; it can over-include b for a twin / exact passage
        try:
            if cid in by_id:
                cid = mvp4.widen([cid], by_id)[0]
            p = mvp4.passage(cid, by_id)
        except (KeyError, StopIteration):
            return None
        return pairs(p.get("doc_id"), p.get("pages"))

    return allowed_docs, passage_pages, set(doc_fam)


def questions() -> dict[str, dict[str, dict]]:
    return {s: {q["id"]: q for q in load_jsonl(ROOT / rel)} for s, rel in QFILES.items()}


def build(run: Path, fns=None) -> tuple[list[dict], dict]:
    allowed_docs, passage_pages, known = fns or product_fns()
    qs = questions()
    recs, missing_q, ids = [], [], Counter()
    for name in ROWS:
        p = run / name / "matrix.jsonl"
        if not p.exists():
            continue
        for row in load_jsonl(p):
            s = row.get("set") or name
            ids[row.get("id")] += 1
            q = qs.get(s, {}).get(row.get("id"))
            if q is None:
                missing_q.append(f"{s}/{row.get('id')}")
                q = {}
            g = gold_of(q, s)
            rec = classify(row, g, twins_of(q), allowed_docs, passage_pages)
            rec["row"], rec["set"], rec["expected_gate"] = name, s, q.get("expected_gate")
            rec["gold_doc_not_in_manifest"] = sorted({d for d, _ in g} - known)
            recs.append(rec)
    dup = sorted(i for i, n in ids.items() if n > 1)
    if dup:
        raise SystemExit(f"duplicate ids across rows: {dup[:10]}")
    return recs, {"missing_questions": missing_q}


def summary(recs: list[dict], jd: dict | None, used: list[str]) -> str:
    sets = list(dict.fromkeys(r["set"] for r in recs))
    md = ["# Pre1 layer report (mechanical counting, not verdicts)", "",
          "| set | n | " + " | ".join(BUCKETS) + " |", "|---|---|" + "---|" * len(BUCKETS)]
    tot = Counter()
    for s in sets:
        c = Counter(r["bucket"] for r in recs if r["set"] == s)
        tot += c
        md.append(f"| {s} | {sum(c.values())} | " + " | ".join(str(c[b]) for b in BUCKETS) + " |")
    md.append(f"| **all** | {sum(tot.values())} | " + " | ".join(str(tot[b]) for b in BUCKETS) + " |")
    no_gold_sets = [s for s in sets if all(r["bucket"] == "no_gold" for r in recs if r["set"] == s)]
    md += ["", f"- sets with no usable gold at all: {', '.join(no_gold_sets) or 'none'}",
           f"- gold doc present in candidates but not the gold page (all buckets): "
           f"{sum(bool(r['gold_doc_not_page_in_candidates']) for r in recs)}",
           f"- sanity: gold page cited but not among recorded candidates: "
           f"{[r['id'] for r in recs if r['cited_gold_outside_candidates']]}",
           f"- unresolved chunk ids: {sum(len(r['unresolved_chunk_ids']) for r in recs)}",
           f"- gold doc not in manifest: {[r['id'] for r in recs if r['gold_doc_not_in_manifest']]}"]
    stem = lambda d: re.sub(r"-(zh|en)$", "", d or "")  # noqa: E731  doc_id-suffix heuristic: same manual, other language
    nc = Counter()
    for r in recs:
        if r["bucket"] == "not_cited":
            other_lang = any(stem(d) in {stem(g) for g in r["gold_docs"]} for d in r["cited_other_doc"])
            nc[("gold doc other page" if r["cited_gold_doc_other_page"] else "") +
               ("+" if r["cited_gold_doc_other_page"] and r["cited_other_doc"] else "") +
               (("same manual other language (doc_id suffix)" if other_lang else "other manual")
                if r["cited_other_doc"] else "")] += 1
    md.append(f"- not_cited by what is cited: {dict(nc.most_common())}")
    rm = [r for r in recs if r["bucket"] == "route_miss"]
    sel = [r for r in rm if r["path"] == "selection"]
    clar = [r for r in rm if r["path"] != "selection" and r["expected_gate"] == "CLARIFY"]
    rest = [r for r in rm if r not in sel and r not in clar]
    md.append(f"- route_miss: {len(rm)} = selection path {len(sel)} + CLARIFY key (not selection) {len(clar)} + rest "
              f"{len(rest)}: {' '.join(r['id'] for r in rest)}")
    tw = [r for r in recs if "twin_in_candidates" in r and r["bucket"] in ("route_miss", "retrieval_miss", "not_cited")]
    if tw:
        md.append(f"- gold_twins: of {len(tw)} misses with twins listed, twin in candidates "
                  f"{sum(r['twin_in_candidates'] for r in tw)}, twin cited {sum(r['twin_cited'] for r in tw)}")
    md += ["", "## path x bucket (path = reply.route or flow.next)", "", "| set | path | " + " | ".join(BUCKETS) + " |",
           "|---|---|" + "---|" * len(BUCKETS)]
    pb = defaultdict(Counter)
    for r in recs:
        pb[(r["set"], r["path"])][r["bucket"]] += 1
    for (s, p), c in sorted(pb.items(), key=lambda x: (sets.index(x[0][0]), x[0][1])):
        md.append(f"| {s} | {p} | " + " | ".join(str(c[b]) for b in BUCKETS) + " |")
    gates = list(dict.fromkeys(str(r["expected_gate"]) for r in recs))
    md += ["", "## bucket x expected_gate (key's gate; None = the set has no expected_gate)", "",
           "| bucket | " + " | ".join(gates) + " |", "|---|" + "---|" * len(gates)]
    for b in BUCKETS:
        c = Counter(str(r["expected_gate"]) for r in recs if r["bucket"] == b)
        md.append(f"| {b} | " + " | ".join(str(c[g]) for g in gates) + " |")
    md += ["", "- route_miss by trace gate: " + str(dict(Counter(str(r["gate"]) for r in recs
                                                                   if r["bucket"] == "route_miss").most_common()))]
    md += ["", "## route_miss by (route, gold doc)", ""]
    groups = defaultdict(list)
    for r in recs:
        if r["bucket"] == "route_miss":
            groups[(json.dumps(r["route"]), ",".join(r["gold_docs"]))].append(r["id"])
    for (rt, gd), ids in sorted(groups.items(), key=lambda x: -len(x[1])):
        md.append(f"- route {rt} -> gold {gd}: {len(ids)} {' '.join(ids)}")
    md += ["", "## retrieval_miss", ""]
    for r in recs:
        if r["bucket"] == "retrieval_miss":
            md.append(f"- {r['set']} {r['id']} route {r['route']} gold {','.join(r['gold_docs'])} "
                      f"gold-doc-other-page-in-cands={r['gold_doc_not_page_in_candidates']} status {r['status']}")
    dc = Counter()
    for r in recs:
        dc.update(r["drops"])
    md += ["", "## check drops (all rows, by reason kind)", "", *[f"- {k}: {v}" for k, v in dc.most_common()]]
    by_b = defaultdict(Counter)
    for r in recs:
        by_b[r["bucket"]].update(r["drops"])
    md += ["", "## check drops in dropped_by_check / not_cited rows", ""]
    for b in ("dropped_by_check", "not_cited"):
        md.append(f"- {b}: {dict(by_b[b].most_common())}")
    if jd is not None:
        cols = ("both_pass", "confirmed_factual_error", "other_fail", "one", "none")
        md += ["", "## layer x judges (" + "; ".join(used) + ")", "",
               "| bucket | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
        for b in BUCKETS:
            c = Counter(r["verdict"]["judged"] for r in recs if r["bucket"] == b)
            md.append(f"| {b} | " + " | ".join(str(c[k]) for k in cols) + " |")
    return "\n".join(md) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(ROOT / "gpu_job/pre1/out"))
    ap.add_argument("--out", default=str(ROOT / "gpu_job/pre1/report/layer_report.json"))
    ap.add_argument("--no-judges", action="store_true")
    a = ap.parse_args(argv)
    recs, meta = build(Path(a.run))
    jd, used = (None, []) if a.no_judges else judges(ROOT)
    if jd is not None:
        for r in recs:
            r["verdict"] = verdict(r["id"], jd)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"meta": {**meta, "judge_files": used, "buckets": BUCKETS}, "rows": recs},
                              ensure_ascii=False, indent=1) + "\n", "utf-8")
    sys.stdout.write(summary(recs, jd, used))


if __name__ == "__main__":
    main()
