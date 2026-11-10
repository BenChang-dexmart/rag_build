#!/usr/bin/env python3
"""Flow-1 step 1: CPU dry run of the whole matrix order on a 10-question sample (no GPU, no network).

  python3 eval/flow1/dryrun.py --out DIR           fake engine, simulated clock (no model is loaded)
  python3 eval/flow1/dryrun.py --out DIR --real    the real CPU engine with the replay LLM (loads the engine: run it
                                                   only when no other process holds it; this machine has 6 GB)

Both drive matrix.session(), the function the host job runs: Complete-1, phases 2-7, a run cut by the deadline, a
resume, and a third run that has nothing left; then the offline composer. The LLM behind reason.endpoint_llm is a
stub in both: the classifier and the controller answer from the set label, every other request gets "{}".
It proves the order, the cut, the resume and the row format; it measures no answer quality.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
import time
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
os.environ.setdefault("DEXRAG_MVP", "3")
import controller  # noqa: E402  (puts the engine directory on sys.path)
import matrix  # noqa: E402
import mvp4  # noqa: E402
import reason  # noqa: E402
import retrieve  # noqa: E402

ROW_KEYS = {"id", "set", "step", "phase", "reply", "wall_s", "llm_calls", "at"}
STEP_S = {"fact": 6, "class": 1, "ctrl": 2.5, "reasoning": 47, "selection": 10}  # the spec's stored timings
CLASS = {"reasoning": "reasoning", "sizing": "reasoning", "selection": "selection"}  # the stub classifier, by set label
NEXT = {"reasoning": "diagnosis", "sizing": "sizing", "selection": "selection", "business": "business",
        "CLARIFY": "ask_product"}  # the stub controller, by set label


def sample() -> list[dict]:
    """Ten questions: the first of each kind the phases treat differently."""
    want = [("dev150", "PASS"), ("dev150", "ABSTAIN"), ("dev150", "CLARIFY"), ("dev150", "PASS"), ("ai_dev", "reasoning"),
            ("ai_dev", "selection"), ("ai_dev", "no_data"), ("dev_g3", "reasoning"), ("dev_g4", "reasoning"),
            ("dev_g5", "reasoning")]
    pool, out = matrix.questions(), []
    for key in want:
        out.append(next(q for q in pool if (q["set"], q["label"]) == key and q not in out))
    return sorted(out, key=pool.index)


class Clock:
    def __init__(self):
        self.t = 1_800_000_000.0

    def __call__(self) -> float:
        return self.t


def stub_llm(labels: dict, tick):
    """Stands in for reason.endpoint_llm (same signature)."""
    def llm(messages, schema, url, model, template=None, thinking=False, temperature=0, seed=0):
        if schema is reason.TYPE_SCHEMA:
            tick(STEP_S["class"])
            qset, label = labels.get(messages[-1]["content"], ("", ""))
            # as the stored g2i run: the classifier sends most dev_g4 scenario questions to the fact route
            return json.dumps({"route": "fact" if qset == "dev_g4" else CLASS.get(label, "fact")})
        if schema is controller.B_SCHEMA:
            tick(STEP_S["ctrl"])
            question = messages[-1]["content"].split("\n", 1)[0].removeprefix("Question: ")
            return json.dumps({"reason": "stub", "next": NEXT.get(labels.get(question, ("", ""))[1], "finish")})
        return "{}"
    return llm


class FakeEngine:
    """The attributes and methods the runner and Complete-1 use, with canned replies. Its think mode goes through
    reason.route, reason.endpoint_llm and reason._retrieve_all_products as ask_live does, so the runner's wrappers
    (forced route, call count, kept inference pool) are exercised."""
    model_name, llm_url, llm_model, load_s = "fake", "http://fake", "fake", 0.0

    def __init__(self, labels: dict, tick):
        self.labels, self.tick, self.asked = labels, tick, []
        self.rule = retrieve.Analyzer(retrieve.DEFAULT)  # the real rule router: words only, no model
        self.doc = next(d for d, p in retrieve.doc_products().items() if p.casefold() not in reason._NON_PRODUCT_FAMILIES)
        self.chunks = [{"chunk_id": f"fake:c{i}", "doc_id": self.doc, "title": "fake", "section_path": [], "text": f"line {i}",
                        "pages": [i, i]} for i in range(1, 4)]
        # as demo/server.py builds it: the reranker's score function gets the chunk dicts
        self.ix = types.SimpleNamespace(score=lambda q, cs: [s for s, _ in self.sc(
            [(q, retrieve.prefix_text(c, c["text"])) for c in cs])])

    def sc(self, pairs):
        return [(float(i), 0.0) for i, _ in enumerate(pairs)]  # the last chunk scores highest

    def retrieve_chunks(self, question):
        route = self.rule.route(question)
        if not route:
            return [], [], []
        self.ix.score(question, self.chunks)  # as retrieve.Reranked.search calls it: the query and the chunks
        return route, [c["chunk_id"] for c in self.chunks], [dict(c) for c in self.chunks]

    def retrieve_chunks_for_products(self, question, products):
        return products, [], [dict(c) for c in self.chunks]

    def call_llm(self, question, messages):
        return '{"status":"answer","claims":[],"answer_type":"concise"}'

    def ask(self, question, mode=None):
        self.asked.append((mode or "general", question))
        if mode == "think":
            return self.think(question)
        return self.fact(question, self.retrieve_chunks(question)[0])

    def fact(self, question, route):
        lg = mvp4.lang(question)
        if not route:
            return {"status": "clarify", "reply": mvp4.CLARIFY[lg], "claims": []}
        self.call_llm(question, [{"role": "user", "content": question}])
        self.tick(STEP_S["fact"])
        if self.labels.get(question, ("", ""))[1] in ("ABSTAIN", "no_data"):
            return {"status": "abstain", "reply": mvp4.ABSTAIN[lg], "claims": []}
        return {"status": "answer", "reply": f"fact answer to: {question}", "model": "fake", "timings": {},
                "claims": [{"text": "a fact", "title": "fake", "doc_id": self.doc, "pages": [1, 1], "quote": "line 1"}]}

    def think(self, question):
        llm = lambda messages, schema: reason.endpoint_llm(messages, schema, self.llm_url, self.llm_model, {})  # noqa: E731
        kind, mixed = reason.route(question, llm)
        if kind == "business":
            return {"status": "answer", "route": kind, "reply": reason.routing_reply(question), "claims": []}
        if kind == "fact":
            route = self.rule.route(question)
            if reason._can_infer(self, question):  # no product named: the all-product retrieval, then the inferred family
                route = reason._products_from_passages(reason._retrieve_all_products(self, question)[2])
            ans = {**self.fact(question, route), "route": "fact"}
            if mixed:
                ans["reply"] += "\n" + reason.routing_reply(question)
            return ans
        for _ in range(12 if kind == "reasoning" else 2):
            llm([{"role": "user", "content": question}], {})
        self.tick(STEP_S[kind])
        return {"status": "answer", "route": kind, "reply": f"{kind} answer to: {question}", "claims": [],
                "advice": [{"text": "a check"}] if kind == "reasoning" else []}


def check_rows(path: Path) -> list[dict]:
    """The result rows (an error row is a record: its step runs again and is not counted here)."""
    rows = [r for r in matrix.jsonl(path) if "error" not in r]
    for r in rows:
        missing = ROW_KEYS - set(r)
        assert not missing, f"row {r.get('id')} {r.get('step')} lacks {missing}"
        assert isinstance(r["reply"], dict) and isinstance(r["llm_calls"], int) and r["wall_s"] >= 0
    keys = [(r["id"], r["step"]) for r in rows]
    assert len(keys) == len(set(keys)), "a step was run twice"
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--real", action="store_true")
    a = ap.parse_args()
    if (a.out / "matrix.jsonl").exists():
        raise SystemExit(f"{a.out} already holds a matrix; give a new folder")
    qs = sample()
    labels = {q["question"]: (q["set"], q["label"]) for q in qs}
    if a.real:
        from demo.server import DemoEngine
        clock, tick = time.time, lambda s: None
        engine = DemoEngine(device="cpu", replay=mvp4.OUT / "qwen3.6-27b.jsonl")  # as deploy/tests/engine_t48.py
        asked = []
        ask = engine.ask
        engine.ask = lambda question, mode=None: (asked.append((mode or "general", question)), ask(question, mode))[1]
    else:
        clock = Clock()
        tick = lambda s: setattr(clock, "t", clock.t + s)  # noqa: E731
        engine = FakeEngine(labels, tick)
        asked = engine.asked
    real_llm, reason.endpoint_llm = reason.endpoint_llm, stub_llm(labels, tick)
    try:
        t0 = clock()
        # run 1: the deadline falls inside phase 3 (simulated: 250 s; real engine: after the row count below)
        if a.real:
            first = matrix.session(engine, qs[:3], a.out, clock() + 3600, clock)  # 3 questions, then "cut" by the id list
        else:
            first = matrix.session(engine, qs, a.out, t0 + 250, clock)
        rows1 = check_rows(a.out / "matrix.jsonl")
        if not a.real:
            assert first["not_run"], "the deadline did not cut the run"
            assert all(r["phase"] <= 3 for r in rows1), "a later phase ran before an earlier one was finished"
        n1, c1 = len(asked), {p.name: p.stat().st_mtime_ns for p in (a.out / "complete1").iterdir()}
        assert len(c1) == 6, "Complete-1: six files"
        # run 2: resume; only the missing steps run, in phase order
        second = matrix.session(engine, qs, a.out, clock() + 10 ** 6, clock)
        rows2 = check_rows(a.out / "matrix.jsonl")
        assert rows2[:len(rows1)] == rows1, "resume rewrote a row"
        phases = [r["phase"] for r in rows2[len(rows1):]]
        if not a.real:
            assert phases == sorted(phases), "phases out of order after the resume"
        if not a.real:  # with the real engine a step may fail on the stub LLM's "{}": listed below, not asserted
            assert not second["not_run"], f"left after the resume: {second['not_run']}"
        assert c1 == {p.name: p.stat().st_mtime_ns for p in (a.out / "complete1").iterdir()}, "Complete-1 was run again"
        n2 = len(asked)
        # run 3: nothing left
        matrix.session(engine, qs, a.out, clock() + 10 ** 6, clock)
        assert len(asked) == n2 and check_rows(a.out / "matrix.jsonl") == rows2, "a finished matrix ran a step again"
    finally:
        reason.endpoint_llm = real_llm
    import compose
    ids = {q["id"] for q in qs}
    rows = matrix.read_rows(a.out / "matrix.jsonl")
    recs = compose.build(qs, rows, choices=compose.session_choices(a.out, qs, rows))  # B0 / C as the session stored them
    tables = compose.tables(recs)
    (a.out / "tables.md").write_text(compose.markdown(tables), "utf-8")
    by_phase = collections.defaultdict(lambda: [0, 0.0, 0])
    for r in rows2:
        p = by_phase[r["phase"]]
        p[0], p[1], p[2] = p[0] + 1, p[1] + r["wall_s"], p[2] + r["llm_calls"]
    one = json.loads(next((a.out / "complete1").iterdir()).read_text("utf-8"))
    assert {"rr_pool", "reranked", "context_ids", "passages", "messages", "raw", "reply"} <= set(one), "Complete-1 fields"
    print(f"dry run ({'real CPU engine' if a.real else 'fake engine, simulated clock'}): {len(ids)} questions, "
          f"run 1 {len(rows1)} rows ({n1} engine calls, {len(first['not_run'])} steps not run), "
          f"resume +{len(rows2) - len(rows1)} rows, third run +0")
    for phase in sorted(by_phase):
        n, s, calls = by_phase[phase]
        print(f"  phase {phase}: {n} rows, {s:.1f} s, {calls} LLM calls")
    print("  steps:", dict(collections.Counter(r["step"] for r in rows2)))
    print("  not run per candidate:", {c: len(t["not_run"]) for c, t in tables.items()})
    errors = [r for r in matrix.jsonl(a.out / "matrix.jsonl") if "error" in r]
    print(f"  failed steps: {len(errors)}", sorted({f"{r['step']}: {r['error'][:120]}" for r in errors}))
    print(f"  row keys: {sorted(ROW_KEYS)} + step extras; tables: {a.out / 'tables.md'}")
    print("DRY RUN OK")


if __name__ == "__main__":
    main()
