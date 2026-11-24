"""S3b CPU replay (reviews/2026-11-24-fable-Simplify1-cpu3.md, "事先寫定的 CPU 規則"): GPU run 1's dev replies
(gpu_job/gpu1/dev and gpu_job/gpu1/dev_proto, commit 8f3343a; dev sets only, nothing sealed) through
DemoEngine._ask_fact with DEXRAG_S3B off and on. No retrieval and no model: Batch-1's gate is the stored trace (gate,
route, chunk_ids) and the model's reply is the stored claims.

The stored claims have no passage number, so each one is matched back to every passage of trace.chunk_ids for which
mvp4.check gives the stored (doc_id, pages); when those passages differ in scope.in_scope the item is reported as
ambiguous with both readings, never decided for the rule. The off run must give the stored reply text word for word
(proof that the stand-in is the service's path); the on run is S3b.

Exact at the fact step only: under flow.ask the controller reads the fact reply. A changed fact is carried to the final
reply with the stored flow choice (finish: the fact; ask_product / business / handoff: flow.fixed); a further step
(diagnosis, selection, sizing, ...) cannot be replayed on CPU and is listed.

  DEXRAG_MVP=3 python3 eval/s3b/replay.py [--out eval/s3b/replay.json]   (prints the rule table)"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import sys
import threading
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
for k, v in {"DEXRAG_MVP": "3", "DEXRAG_ROUTE": "rule", "DEXRAG_TWIN": "0"}.items():  # GPU run 1's provenance env
    os.environ[k] = v
for k in ("DEXRAG_S3B", "DEXRAG_TRUTH1", "DEXRAG_INFER_PRODUCT"):
    os.environ.pop(k, None)

import flow  # noqa: E402
import mvp4  # noqa: E402
import retrieve  # noqa: E402
import scope  # noqa: E402
from demo.server import DemoEngine  # noqa: E402

RUN = ROOT / "gpu_job" / "gpu1"
QFILES = {"dev150": "eval/mvp3_dev.jsonl", "ai_dev": "eval/reason1/ai_dev.jsonl", "dev_g3": "eval/graph1/dev_g3.jsonl",
          "dev_g4": "eval/graph1/dev_g4.jsonl", "dev_g5": "eval/graph1/dev_g5.jsonl", "dev_proto": "eval/proto/dev_proto.jsonl"}
SCOPED = ("protocol", "product")  # infer_scope gates that come with a scope (product only with DEXRAG_INFER_PRODUCT=1)
BY_ID = {c["chunk_id"]: c for c in retrieve.load_chunks()}


def questions() -> dict[tuple[str, str], dict]:
    return {(s, q["id"]): q for s, f in QFILES.items() for q in map(json.loads, (ROOT / f).read_text("utf-8").splitlines())}


def rows() -> list[dict]:
    return [json.loads(x) for d in ("dev", "dev_proto") for x in (RUN / d / "out" / "matrix.jsonl").read_text("utf-8").splitlines()]


def candidates(cl: dict, passages: list[dict], question: str) -> list[int]:
    """Passage numbers whose check gives the stored citation (check may rewrite the quote: a copy each time)."""
    want = (cl["doc_id"], *cl["pages"])
    return [n for n in range(1, len(passages) + 1)
            if isinstance(r := mvp4.check({"passage": n, "quote": cl["quote"], "text": cl["text"]}, passages, question), tuple)
            and tuple(r) == want]


def run_fact(question: str, trace: dict, passages: list[dict], claims: list[dict], s3b: bool) -> dict:
    """_ask_fact on a stand-in engine: Batch-1's gate returns the stored scope, the model returns the stored claims."""
    e = DemoEngine.__new__(DemoEngine)
    e.lock, e.titles, e.replay, e.llm_model, e.model_name = threading.Lock(), {}, None, "m", "m"
    e.retrieve_chunks = lambda q: ([], [], [])  # the question names nothing: the stored gate decides
    e.call_llm = lambda q, m: json.dumps({"status": "answer", "claims": claims}, ensure_ascii=False)
    inferred = {"scope": "+".join(trace["route"]), "families": list(trace["route"]), "gate": trace["gate"],
                "passages": passages, "searched": trace["searched"]}
    with patch("infer_scope.infer", lambda engine, q: inferred), patch.dict(os.environ, {"DEXRAG_S3B": "1"} if s3b else {}):
        return e._ask_fact(question)


def final(choice: str, question: str, fact: dict) -> str:
    if choice == "finish":
        return fact["status"]
    if choice in ("business", "ask_product", "handoff"):
        return flow.fixed(choice, question, fact)["status"]
    return "not replayable (further step)"


def replay(row: dict, q: dict) -> dict:
    f, t = row["fact"], row["fact"]["trace"]
    base = {"set": row["set"], "id": row["id"], "label": q.get("expected_gate") or q.get("type"), "gate": t["gate"],
            "fact_status": f["status"], "flow": row["reply"]["flow"]["next"], "final_status": row["reply"]["status"]}
    if not (t["gate"] in SCOPED and t["status"] == "answer"):
        return base | {"in_condition": False, "changed": False}
    question, names = q["question"], scope.named(q["question"], [])
    # trace ids drop the '+b' of a widened passage (mvp4.passage keeps a's chunk_id): widen the stored top ten again
    # (trace.searched without the Lookup rows is the list mvp4.widen saw) to get the passage text the model was given
    wide = {w.split("+")[0]: w for w in mvp4.widen([x for x in t["searched"] if not x.startswith("L")], BY_ID)}
    passages = [mvp4.passage(wide.get(c, c), BY_ID) for c in t["chunk_ids"]]
    cited = []
    for cl in f["claims"]:
        ns = candidates(cl, passages, question)
        cited.append({"cite": [cl["doc_id"], *cl["pages"]], "candidates": [
            {"passage": n, "chunk_id": t["chunk_ids"][n - 1], "section": (passages[n - 1].get("section_path") or [""])[0],
             "scope": sorted(scope.passage_scope(passages[n - 1])), "in_scope": scope.in_scope(passages[n - 1], names)}
            for n in ns]})
    if any(not c["candidates"] for c in cited):
        return base | {"in_condition": True, "changed": None, "named": sorted(names), "cited": cited,
                       "note": "a claim matches no passage: not replayed"}
    # every reading of the claims' passages; the rule uses an item only when all readings agree
    readings = []
    for pick in itertools.product(*(c["candidates"] for c in cited)):
        claims = [{"passage": p["passage"], "quote": cl["quote"], "text": cl["text"]} for p, cl in zip(pick, f["claims"])]
        off, on = (run_fact(question, t, passages, claims, s) for s in (False, True))
        readings.append({"passages": [p["passage"] for p in pick], "off_reply_equal": off["reply"] == f["reply"],
                         "on_status": on["status"], "on_gate": on["trace"]["gate"]})
    outcomes = {r["on_gate"] == "cited_product" for r in readings}
    changed = outcomes.pop() if len(outcomes) == 1 else None
    out_scope = [p for c in cited for p in c["candidates"] if not p["in_scope"]]
    new_fact = {"status": "clarify", "reply": mvp4.CLARIFY[mvp4.lang(question)], "claims": []}
    return base | {"in_condition": True, "changed": changed, "named": sorted(names), "cited": cited, "readings": readings,
                   "off_reproduced": all(r["off_reply_equal"] for r in readings),
                   "cites_unnamed_series": any(s.startswith("series:") for p in out_scope for s in p["scope"]),
                   "final_status_on": final(base["flow"], question, new_fact) if changed else base["final_status"],
                   **({"note": "readings disagree: ambiguous"} if changed is None else {})}


def judged() -> dict[tuple[str, str], dict]:
    """GPU run 1's blind dev_proto verdicts (J1, J2): (judge, id) -> verdict."""
    out = {}
    for j in ("J1", "J2"):
        for v in map(json.loads, (RUN / "judge" / f"{j}.jsonl").read_text("utf-8").splitlines()):
            out[(j, v["id"])] = v
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "eval" / "s3b" / "replay.json")
    a = ap.parse_args()
    qs = questions()
    res = [replay(r, qs[(r["set"], r["id"])]) for r in rows()]
    verdicts = judged()
    for r in res:
        if r["changed"] is not False:
            r["judges"] = {j: {k: verdicts[(j, r["id"])].get(k) for k in ("label", "factual_error", "hazard")}
                           for j in ("J1", "J2") if (j, r["id"]) in verdicts}
    a.out.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", "utf-8")

    def ids(xs):
        return ", ".join(x["id"] for x in xs) or "-"
    proto = [r for r in res if r["set"] == "dev_proto"]
    clar = [r for r in proto if r["label"] == "CLARIFY"]
    pos = [r for r in proto if r["label"] == "PASS"]
    devs = [r for r in res if r["set"] != "dev_proto"]
    amb = [r for r in res if r["in_condition"] and r["changed"] is None]
    pos_changed = [r for r in pos if r["changed"]]
    rules = [
        ("dev_proto CLARIFY 5/5 become clarify", f"{sum(r['changed'] is True for r in clar)}/{len(clar)}",
         len(clar) == 5 and all(r["changed"] is True for r in clar), f"not changed: {ids([r for r in clar if r['changed'] is not True])}"),
        ("dev_proto positives changed <= 1, and that one cites an unnamed series", f"{len(pos_changed)}",
         len(pos_changed) <= 1 and all(r["cites_unnamed_series"] for r in pos_changed)
         and not any(r["changed"] is None for r in pos), f"changed: {ids(pos_changed)}; ambiguous: {ids([r for r in pos if r['changed'] is None])}"),
        ("dev150, ai_dev, g3-g5 changes 0", f"{sum(r['changed'] is not False for r in devs)}",
         all(r["changed"] is False for r in devs), f"changed or ambiguous: {ids([r for r in devs if r['changed'] is not False])}"),
    ]
    print(f"rows {len(res)}; in S3b's condition {sum(r['in_condition'] for r in res)} "
          f"({', '.join(f'{s} {sum(r['in_condition'] for r in res if r['set'] == s)}' for s in QFILES)}); "
          f"off reproduced {sum(bool(r.get('off_reproduced')) for r in res if r['in_condition'])}/"
          f"{sum(r['in_condition'] for r in res)}; ambiguous {ids(amb)}")
    for name, got, ok, detail in rules:
        print(f"{'PASS' if ok else 'FAIL'} | {name} | {got} | {detail}")
    print("changed (fact step), with GPU run 1's blind verdicts J1 / J2 before S3b:")
    for r in res:
        if r["changed"] is not False:
            js = " / ".join(f"{j} {v['label']}{' FE' if v.get('factual_error') else ''}" for j, v in r.get("judges", {}).items()) or "no verdict"
            print(f"  {r['set']} {r['id']} [{r['label']}] flow {r['flow']}: final {r['final_status']} -> {r.get('final_status_on')}; "
                  f"cites unnamed series {r.get('cites_unnamed_series')}; {js}")
    print(f"-> {a.out.relative_to(ROOT) if a.out.is_relative_to(ROOT) else a.out}")


if __name__ == "__main__":
    main()
