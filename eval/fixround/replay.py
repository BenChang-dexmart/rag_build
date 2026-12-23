"""The stored raw model outputs of the 728 development and 400 G5 questions through this tree, on the CPU.

  python -m eval.fixround.replay OUTDIR [--compare OTHER_OUTDIR [--released]]
  python -m eval.fixround.replay OUTDIR --paths [--compare OTHER_OUTDIR]

OUTDIR/dev.jsonl and G5_OUT/<name of OUTDIR>/g5.jsonl: {id, fact, reply} as the release sends them (DEXRAG_HR=1). G5
replies stay below the G5 folder. A question the hand-off took before the controller has no stored choice; it gets
`finish` here and is listed in `no_choice` when it is no longer handed off. A fact reply that changed keeps the choice
made on the old one. With --compare: the ids whose fact or final text, or hand-off, differs; --released also
writes every sentence this tree keeps and the other one dropped to RELEASED. Output: ids and counts.

The replay takes the stored passages, so a change in what a question is read as does not show in it. --paths writes what
this tree reads from each question before the model (paths.jsonl beside the replay): route, search route, keys, series
check, the one series, Lookup rows (exact: alone; given: beside the stored passages; gold: those of them on an evidence
page) and the first 10 BM25 passages; no vector or reranker is loaded. With --compare: the
ids that differ and in what, never the question."""
import argparse
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.update(DEXRAG_MVP="3", DEXRAG_HR="0", DEXRAG_EVCTX="1", DEXRAG_EVQUOTE="1", DEXRAG_TWIN="0", DEXRAG_ROUTE="rule")
from eval.replay import replay as r  # noqa: E402

DEV = Path("/data/Dexmart/rag/gpu_job/value-v1b")
G5 = Path("/data/gate5-sealed")
G5_OUT = G5 / "run/fix/replay"
SETS = {"dev": (DEV / "v1/replay/matrix.jsonl", DEV / "gate/questions.jsonl"),
        "g5": (G5 / "run/out/g5_facts/matrix.jsonl", G5 / "facts.jsonl")}

RELEASED = {"dev": Path("/data/Dexmart/rag/gpu_job/fix-round/released.jsonl"), "g5": G5 / "run/fix/released_g5.jsonl"}


def read(path):
    return [json.loads(r.infer_scope.as_now(x)) for x in Path(path).read_text("utf-8").splitlines() if x.strip()]


def release(name, row, question, result, ctl):
    """The reply the release sends for a replayed row. dev: the stored reply after the controller (run 2's choices),
    then the hand-off, as eval.h1.gate does; g5: the release's own path with its stored choice."""
    with patch.dict(os.environ, DEXRAG_HR="1"):
        if name == "dev":
            return r.flow.ask(SimpleNamespace(replay=True), question, fact=result["reply"])
        return r.flow.ask(SimpleNamespace(replay=None, model_name="replay"), question, fact=result["fact"], ctl=ctl)


def replayed(name, chunks):
    matrix, questions = SETS[name]
    qs = {q["id"]: q["question"] for q in read(questions)}
    titles = {c["doc_id"]: c["title"] for c in chunks.values()}
    for row in read(matrix):
        ctl = row["reply"]["flow"]
        chosen = "reason" in ctl
        if not chosen:
            ctl = {"next": "finish", "reason": ""}
        if name == "g5":  # only the fact reply is taken from run_row; the release never ran a further step
            row = row | {"reply": row["reply"] | {"flow": {"next": "finish", "reason": ""}}}
        with patch.object(r.infer_scope, "hr_on", lambda: True):  # as the release: a high-risk table keeps the ask-back
            result = r.run_row(row, qs[row["id"]], chunks, None, row["fact"]["model"], "off", titles=titles)
        if "missing" in result:
            sys.exit(f"{row['id']}: passages missing")
        yield row["id"], result["fact"], release(name, row, qs[row["id"]], result, ctl), chosen


def paths(name, chunks):
    """What the question alone decides, for every question of the set."""
    import infer_scope
    import mvp4
    import retrieve
    import scope
    import series_check
    from demo import server
    rule, bm = retrieve.Analyzer(retrieve.DEFAULT), retrieve.BM25(list(chunks.values()), analyzer=retrieve.Analyzer(retrieve.DEFAULT))
    bm_route = bm.analyzer.route
    stored = {x["id"]: x["fact"]["trace"]["chunk_ids"] for x in read(SETS[name][0])}
    for q in read(SETS[name][1]):
        text = q["question"]
        route = rule.route(text)
        names, product = scope.named(text, route), any(f not in scope.PROTOCOL_FAMILIES for f in route)
        search = server.question_search_route(route, text) if route else []
        keep = (lambda x: scope.in_scope(mvp4.passage(x, chunks), names)) if product else None
        v = series_check.verdict(text)
        held = mvp4.widen([c for c in dict.fromkeys(stored.get(q["id"], [])) if c in chunks], chunks)
        given = mvp4.exact(text, search, held, chunks, keep, series_first=product)
        gold = {(g["doc_id"], p) for g in q.get("gold") or q.get("evidence") or []
                for p in (g.get("pages") or [g.get("page")])}
        bm.analyzer.route = (lambda _t, s=search: list(s)) if search else bm_route
        yield {"id": q["id"], "route": route, "search_route": search,
               "keys": v["keys"] if v else [], "differs": v["differs"] if v else [], "same": sorted(v["same"]) if v else [],
               "ask_back": bool(not names and v and v["differs"] and not series_check.section_named(text, v["differs"])),
               "one_series": None if route else infer_scope.one_series(text, list_once(chunks)),
               "exact": mvp4.exact(text, search, [], chunks, keep, series_first=product),
               "given": given,  # the rows that go to the model beside the stored passages
               "gold": sorted({x for x in given if {(mvp4.lookup_recs()[x]["doc_id"], p) for p in mvp4.passage(x, chunks)["pages"]} & gold}),
               "bm25": [c["chunk_id"] for _, c in bm.search(text, 10)]}


_LISTS = {}


def list_once(chunks):  # infer_scope.key_families keeps its table per list object
    return _LISTS.setdefault(id(chunks), list(chunks.values()))


def released(new, old):
    """The sentences of a fact reply that the other tree dropped: the model's quote, the source rows it was bound to."""
    kept = {c["text"] for c in old["fact"]["claims"]}
    trace = new["fact"]["trace"]
    raw = {c.get("text"): c for c in json.loads(trace.get("llm_raw") or "{}").get("claims") or []}
    return [{"id": new["id"], "text": c["text"], "quote": raw[c["text"]]["quote"], "source_quote": c["quote"],
             "chunk_id": trace["chunk_ids"][raw[c["text"]]["passage"] - 1], "doc_id": c["doc_id"], "pages": c["pages"]}
            for c in new["fact"]["claims"] if c["text"] not in kept]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--compare", type=Path)
    ap.add_argument("--released", action="store_true")
    ap.add_argument("--paths", action="store_true")
    a = ap.parse_args()
    folder = {"dev": a.out, "g5": G5_OUT / a.out.name}
    with r.assemble.other_index(Path.cwd()) as chunks, \
         patch.object(r.assemble.retrieve.benchmark, "CHUNKS", Path.cwd() / "index_mvp3/chunks.jsonl"):
        for name in SETS:
            folder[name].mkdir(parents=True, exist_ok=True)
            if a.paths:
                rows = list(paths(name, chunks))
                (folder[name] / "paths.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), "utf-8")
                print(name, len(rows))
                if a.compare:
                    old = {x["id"]: x for x in read((a.compare if name == "dev" else G5_OUT / a.compare.name) / "paths.jsonl")}
                    for x in rows:
                        if changed := [k for k in x if x[k] != old[x["id"]][k]]:
                            print(" ", x["id"], ", ".join(changed), "| given", old[x["id"]]["given"], "->", x["given"],
                                  "| gold", old[x["id"]]["gold"], "->", x["gold"])
                continue
            no_choice, rows = [], []
            for i, fact, reply, chosen in replayed(name, chunks):
                rows.append({"id": i, "fact": fact, "reply": reply})
                if not chosen and "handoff" not in reply:
                    no_choice.append(i)
            (folder[name] / f"{name}.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), "utf-8")
            stored = {x["id"]: x["reply"]["reply"] for x in read(DEV / "gate/matrix.jsonl" if name == "dev" else SETS[name][0])}
            print(name, len(rows), "handoffs", sum("handoff" in x["reply"] for x in rows), "no_choice", no_choice,
                  "not the stored final text", [x["id"] for x in rows if x["reply"]["reply"] != stored[x["id"]]])
            if a.compare:
                other = a.compare if name == "dev" else G5_OUT / a.compare.name
                old = {x["id"]: x for x in read(other / f"{name}.jsonl")}
                for what, key in (("fact text", lambda x: x["fact"]["reply"]), ("final text", lambda x: x["reply"]["reply"]),
                                  ("final status", lambda x: x["reply"]["status"]), ("hand-off", lambda x: "handoff" in x["reply"])):
                    print(" ", name, what, "changed:", [x["id"] for x in rows if key(x) != key(old[x["id"]])])
                lead = lambda x: x["reply"]["reply"].split("\n\n", 1)[1:]  # noqa: E731 — a hand-off without its first sentence
                print(" ", name, "final text changed beyond a hand-off's first sentence:", [x["id"] for x in rows
                      if x["reply"]["reply"] != old[x["id"]]["reply"]["reply"]
                      and not ("handoff" in x["reply"] and "handoff" in old[x["id"]]["reply"] and lead(x) == lead(old[x["id"]]))])
                if a.released:
                    out = [c for x in rows for c in released(x, old[x["id"]])]
                    RELEASED[name].write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in out), "utf-8")
                    print(" ", name, "released:", [c["id"] for c in out])


if __name__ == "__main__":
    main()
