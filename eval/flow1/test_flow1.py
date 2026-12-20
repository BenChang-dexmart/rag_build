#!/usr/bin/env python3
"""Flow-1 step 1 unit tests (CPU, no model): B0, B's request and parsing, the composer, the plan order and cap,
the runner's wrappers, resume and cut, the engine verification.
  python3 -m unittest discover -s eval/flow1 -p 'test_*.py'
(not pytest on this machine: its ROS plugins import the engine modules before DEXRAG_MVP=3 is set)"""
from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
os.environ.setdefault("DEXRAG_MVP", "3")
import compose  # noqa: E402
import controller  # noqa: E402
import dryrun  # noqa: E402
import flow  # noqa: E402  (on the path controller set)
import matrix  # noqa: E402
import mvp4  # noqa: E402
import reason  # noqa: E402
import retrieve  # noqa: E402

assert retrieve.MVP_VER == "3", "the engine was imported without DEXRAG_MVP=3: run with python3 -m unittest, not pytest"

ANSWER = {"status": "answer", "reply": "the value is 5", "claims": [{"text": "the value is 5", "pages": [3, 3]}]}
ABSTAIN = {"status": "abstain", "reply": mvp4.ABSTAIN["en"], "claims": []}
CLARIFY = {"status": "clarify", "reply": mvp4.CLARIFY["en"], "claims": []}
no_link = lambda question, products: []  # noqa: E731
alarm_link = lambda question, products: ["cause:alarm-12", "alarm:12"]  # noqa: E731


class TestB0(unittest.TestCase):
    """Candidate B0 on synthetic inputs: the spec's rules, in the spec's order."""

    def b0(self, question, fact=ANSWER, products=("zx",), link=no_link):
        return controller.b0(question, fact, list(products), link)

    def test_each_rule(self):
        self.assertEqual(self.b0("What is the price of the ZX-100?"), "business")
        self.assertEqual(self.b0("Which models can run from a 24 V supply?"), "selection")
        self.assertEqual(self.b0("The load is 3 kg at 0.4 m from the joint; is the torque enough?"), "sizing")
        self.assertEqual(self.b0("The drive stops now and then.", link=alarm_link), "diagnosis")
        self.assertEqual(self.b0("What is the paint colour?", ABSTAIN), "diagnosis")  # non-answer, product known
        self.assertEqual(self.b0("What is the paint colour?", CLARIFY, products=("zx",)), "diagnosis")
        self.assertEqual(self.b0("What is the paint colour?", ABSTAIN, products=()), "finish")  # no product: stays
        self.assertEqual(self.b0("What is the rated speed?"), "finish")

    def test_order_and_lexicon_limits(self):
        # business comes before selection, selection before sizing, the lexicons before the fact status
        self.assertEqual(self.b0("Which models can run from a 24 V supply, and what is the price?"), "business")
        self.assertEqual(self.b0("Which models hold a 3 kg load at 0.4 m from the joint on a 24 V supply?"), "selection")
        self.assertEqual(self.b0("The load is 3 kg at 0.4 m from the joint; is the torque enough?", ABSTAIN, link=alarm_link),
                         "sizing")
        # a selection word without a spec-table bound, a mass without an arm, a parameter or protocol key: no rule
        self.assertEqual(self.b0("Which connector does it use?"), "finish")
        self.assertEqual(self.b0("Can it hold a 3 kg load?"), "finish")
        self.assertEqual(self.b0("What does parameter 01-11 set?", link=lambda q, p: ["param:01-11", "protocol:6041h"]),
                         "finish")
        self.assertEqual(self.b0("LED blinks 3 times", link=lambda q, p: ["blink:3"]), "diagnosis")

    def test_default_link_is_the_graph_lexicon(self):
        self.assertEqual(controller.b0("驅動器顯示警報 12 是什麼意思？", ANSWER, []), "diagnosis")
        self.assertEqual(controller.b0("額定轉速是多少？", ANSWER, []), "finish")


class TestB(unittest.TestCase):
    def test_one_request_with_the_closed_list(self):
        self.assertEqual(controller.B_SCHEMA["properties"]["next"]["enum"],
                         ["finish", "selection", "sizing", "diagnosis", "ask_product", "handoff", "business"])
        system, user = controller.b_messages("Why does it trip?", ANSWER)
        self.assertEqual(system, {"role": "system", "content": controller.B_PROMPT.read_text("utf-8")})
        for part in ("Question: Why does it trip?", "Fact route status: answer", "the value is 5", "p.3-3"):
            self.assertIn(part, user["content"])
        self.assertIn("(none)", controller.b_messages("q", ABSTAIN)[1]["content"])
        for choice in controller.CHOICES:  # every value of the list is described in the prompt
            self.assertIn(f"- {choice}:", system["content"])

    def test_parse_keeps_the_fact_reply_when_the_reply_is_unreadable(self):
        self.assertEqual(controller.b_parse('{"reason": "r", "next": "sizing"}'), {"next": "sizing", "reason": "r"})
        for raw in ("", "not json", '{"next": "escalate"}', '{"reason": "x"}'):
            self.assertEqual(controller.b_parse(raw)["next"], "finish")
            self.assertEqual(controller.b_parse(raw)["reason"], "parse_failed")

    def test_no_dev_question_in_the_prompt(self):
        prompt = controller.B_PROMPT.read_text("utf-8")
        for q in matrix.questions():
            self.assertNotIn(q["question"].strip(), prompt, q["id"])


def row(qid, step, reply, wall=1.0, calls=1, **extra):
    return {"id": qid, "set": "dev150", "step": step, "phase": 2, "reply": reply, "wall_s": wall, "llm_calls": calls, **extra}


def rows_of(*rows):
    return {(r["id"], r["step"]): r for r in rows}


REASONED = {"status": "answer", "route": "reasoning", "reply": "check the cable", "claims": [], "advice": [{"text": "x"}]}
QS = [{"id": "a", "set": "dev150", "label": "PASS", "question": "What is the rated speed of the ZX-100?"},
      {"id": "b", "set": "dev150", "label": "ABSTAIN", "question": "What is the paint colour of the ZX-100?"},
      {"id": "c", "set": "dev150", "label": "CLARIFY", "question": "What is the rated speed?"},
      {"id": "d", "set": "ai_dev", "label": "reasoning", "question": "The ZX-100 trips when it slows down. Why?"},
      {"id": "e", "set": "ai_dev", "label": "business", "question": "What is the price of the ZX-100?"}]
MATRIX = rows_of(
    row("a", "fact", ANSWER, 6, named=["zx"], twin=False), row("a", "class", {"route": "fact", "mixed": False}),
    row("a", "ctrl", {"next": "finish", "reason": "answered"}, 2),
    row("b", "fact", ABSTAIN, 6, named=["zx"], twin=False), row("b", "class", {"route": "reasoning", "mixed": False}),
    row("b", "ctrl", {"next": "finish", "reason": "plain lookup"}, 2), row("b", "think:reasoning", REASONED, 40, 12),
    row("c", "fact", CLARIFY, 0, 0, named=[], twin=True), row("c", "class", {"route": "fact", "mixed": False}),
    row("c", "ctrl", {"next": "ask_product", "reason": "no product"}, 2),
    row("c", "think:fact", {**ANSWER, "route": "fact", "reply": "ZX series: the value is 5"}, 7, inferred=["zx"]),
    row("d", "fact", ANSWER, 6, named=["zx"], twin=False), row("d", "class", {"route": "reasoning", "mixed": False}),
    row("d", "ctrl", {"next": "diagnosis", "reason": "asks why"}, 2), row("d", "think:reasoning", REASONED, 40, 12),
    row("e", "fact", ABSTAIN, 6, named=["zx"], twin=False), row("e", "class", {"route": "business", "mixed": False}, 0, 0),
    row("e", "ctrl", {"next": "business", "reason": "price"}, 2))


class TestCompose(unittest.TestCase):
    def setUp(self):
        self.recs = {(r["cand"], r["id"]): r for r in compose.build(QS, MATRIX, no_link)}

    def test_each_candidates_reply_steps_and_sums(self):
        r = self.recs
        self.assertTrue(all(r["ref", q["id"]]["reply"] == MATRIX[q["id"], "fact"]["reply"] for q in QS))
        # A: the classifier's route; its fact branch is the general fact step, or the twin where ask_live infers
        self.assertEqual((r["A", "a"]["steps"], r["A", "a"]["wall_s"], r["A", "a"]["llm_calls"]), (["class", "fact"], 7, 2))
        self.assertEqual((r["A", "c"]["steps"], r["A", "c"]["reply"]["reply"]), (["class", "think:fact"], "ZX series: the value is 5"))
        self.assertEqual((r["A", "b"]["steps"], r["A", "b"]["outcome"], r["A", "b"]["wall_s"]), (["class", "think:reasoning"], "answer", 41))
        self.assertEqual((r["A", "e"]["steps"], r["A", "e"]["outcome"], r["A", "e"]["llm_calls"]), (["class"], "business", 0))
        # B: fact + controller + at most one further step; the reason is kept
        self.assertEqual((r["B", "d"]["steps"], r["B", "d"]["wall_s"], r["B", "d"]["llm_calls"], r["B", "d"]["reason"]),
                         (["fact", "ctrl", "think:reasoning"], 48, 14, "asks why"))
        self.assertEqual((r["B", "b"]["choice"], r["B", "b"]["outcome"]), ("finish", "abstain"))
        self.assertEqual((r["B", "c"]["choice"], r["B", "c"]["reply"]), ("ask_product", CLARIFY))
        self.assertEqual((r["B", "e"]["outcome"], r["B", "e"]["reply"]["reply"]), ("business", reason.routing_reply(QS[4]["question"])))
        # B0: business word; non-answer with a product named or inferred -> diagnosis; otherwise finish
        self.assertEqual([r["B0", q["id"]]["choice"] for q in QS], ["finish", "diagnosis", "diagnosis", "finish", "business"])
        self.assertEqual(r["B0", "c"]["outcome"], "not_run")  # the further step it needs is not in the matrix
        # C: escalates on a non-answer with a product, whatever the question says
        self.assertEqual([r["C", q["id"]]["choice"] for q in QS], ["finish", "diagnosis", "diagnosis", "finish", "diagnosis"])
        self.assertEqual((r["C", "b"]["steps"], r["C", "b"]["wall_s"], r["C", "b"]["lost"]), (["fact", "think:reasoning"], 46, False))

    def test_a_missing_inference_row_is_not_run_not_finish(self):
        rows = {k: v for k, v in MATRIX.items() if k != ("c", "think:fact")}
        recs = {(r["cand"], r["id"]): r for r in compose.build(QS, rows, no_link)}
        self.assertEqual([recs[c, "c"]["outcome"] for c in ("B0", "C", "A")], ["not_run"] * 3)
        self.assertEqual(recs["ref", "c"]["outcome"], "clarify")

    def test_handoff_and_business_on_an_answer(self):
        rows = {"fact": row("a", "fact", ANSWER, named=["zx"], twin=False), "ctrl": row("a", "ctrl", {"next": "handoff", "reason": "r"})}
        out = controller.compose("B", "Can you guarantee it?", rows)  # item 13 (Fable 11-11): the answer stays, a line is added
        self.assertEqual((out["reply"]["status"], out["reply"]["reply"]), ("answer", "the value is 5\n" + flow.HANDOFF_LINE["en"]))
        rows["ctrl"]["reply"]["next"] = "business"
        out = controller.compose("B", "What is the rated speed and the price?", rows)
        self.assertEqual((out["outcome"], out["reply"]["reply"].splitlines()[0]), ("answer", "the value is 5"))

    def test_tables(self):
        t = compose.tables(list(self.recs.values()))
        self.assertEqual(t["C"]["dev150"]["past_fact_route"], ["b"])
        self.assertEqual(t["C"]["hazard"]["dev150:ABSTAIN"], {"n": 1, "run": 1, "answered": ["b"], "business": []})
        self.assertEqual(t["B"]["hazard"]["dev150:ABSTAIN"]["answered"], [])
        self.assertEqual(t["A"]["hazard"]["dev150:CLARIFY"]["answered"], ["c"])  # the inferred-product answer
        self.assertEqual(t["ref"]["dev150"], {"n": 3, "not_run": [], "past_fact_route": [], "differs_from_fact": [], "answer_lost": []})
        self.assertEqual(t["B"]["confusion"]["ai_dev:reasoning"], {"diagnosis": 1})
        self.assertEqual(t["B"]["by_path"]["diagnosis"], {"n": 1, "wall_median_s": 48, "wall_p95_s": 48, "calls_mean": 14, "calls_max": 14})
        self.assertEqual((t["B0"]["not_run"], t["C"]["not_run"]), (["c"], ["c", "e"]))
        self.assertEqual(compose.p95(list(range(1, 101))), 95)

    def test_fix5_the_tables_state_how_many_were_run(self):
        """C's further step for the CLARIFY-gold question was cut: that is not "0 of 1 answered" and not "0 lost"."""
        t = compose.tables(list(self.recs.values()))
        self.assertEqual(t["C"]["hazard"]["dev150:CLARIFY"], {"n": 1, "run": 0, "answered": [], "business": []})
        self.assertEqual((t["C"]["dev150"]["n"], t["C"]["dev150"]["not_run"], t["C"]["dev150"]["answer_lost"]), (3, ["c"], []))
        md = compose.markdown(t)
        hazard = md[md.index("## ABSTAIN hazard"):md.index("## Latency")]
        self.assertIn("answered / run / n", hazard)
        self.assertIn("| C | 0 / 0 / 0 | 1 / 1 / 1 | 0 / 0 / 1 |", hazard)  # ai_dev:no_data, dev150:ABSTAIN, dev150:CLARIFY
        self.assertIn("| ref | 0 / 0 / 0 | 0 / 1 / 1 | 0 / 1 / 1 |", hazard)
        dev = md[md.index("## dev150 against"):md.index("## ABSTAIN hazard")]
        self.assertIn("| candidate | run / n | not run |", dev)
        self.assertIn("| C | 2 / 3 | 1 | 1 | 1 | 0 |", dev)
        self.assertIn("| B | 3 / 3 | 0 |", dev)

    def test_fix7_unreadable_controller_replies_are_counted_beside_b(self):
        rows = dict(MATRIX)
        for qid in ("a", "d"):  # what controller.b_parse returns for a reply it cannot read
            rows[qid, "ctrl"] = row(qid, "ctrl", controller.b_parse("not json"), 2)
        t = compose.tables(compose.build(QS, rows, no_link))
        self.assertEqual(t["B"]["parse_failed"], ["a", "d"])
        self.assertEqual(compose.tables(list(self.recs.values()))["B"]["parse_failed"], [])
        self.assertNotIn("parse_failed", t["B0"])
        md = compose.markdown(t)
        outcomes = md[md.index("## Outcomes"):md.index("## dev150 against")]
        self.assertIn("controller replies unreadable (kept as finish)", outcomes)
        self.assertTrue([x for x in outcomes.splitlines() if x.startswith("| B |") and x.endswith("| 2 |")])
        self.assertTrue([x for x in outcomes.splitlines() if x.startswith("| B0 |") and x.endswith("| - |")])

    def test_fix6_the_composer_uses_the_sessions_b0_and_c_choices_and_refuses_a_foreign_engine(self):
        d = Path(tempfile.mkdtemp())
        try:
            # the host's lexicon and graph said otherwise than this machine's would: the stored choice is used
            stored = {"B0": {q["id"]: "finish" for q in QS} | {"a": "diagnosis"}, "C": {q["id"]: "finish" for q in QS} | {"c": None}}
            rows = dict(MATRIX) | {("a", "think:reasoning"): row("a", "think:reasoning", REASONED, 40, 12)}
            recs = {(r["cand"], r["id"]): r for r in compose.build(QS, rows, no_link, stored)}
            self.assertEqual([recs["B0", q["id"]]["choice"] for q in QS], ["diagnosis", "finish", "finish", "finish", "finish"])
            self.assertEqual((recs["B0", "a"]["steps"], recs["B0", "a"]["reply"]), (["fact", "think:reasoning"], REASONED))
            self.assertEqual((recs["C", "b"]["choice"], recs["C", "c"]["outcome"]), ("finish", "not_run"))
            self.assertEqual(recs["A", "b"]["choice"], "reasoning")  # A and B come from their rows, as before
            # the session stores them: matrix.summary computes B0 and C with the engine it runs on
            import graph1
            real, graph1.link = graph1.link, no_link
            try:
                s = matrix.summary(QS, MATRIX, d)
            finally:
                graph1.link = real
            self.assertEqual(s["choices"], {"B0": {"a": "finish", "b": "diagnosis", "c": "diagnosis", "d": "finish", "e": "business"},
                                            "C": {"a": "finish", "b": "diagnosis", "c": "diagnosis", "d": "finish", "e": "diagnosis"}})
            self.assertEqual(compose.session_choices(d, QS, MATRIX), s["choices"])
            # a summary older than the matrix
            (d / "summary.json").write_text(json.dumps({"choices": {"B0": {"a": "finish"}, "C": {"a": "finish"}}}))
            with self.assertRaisesRegex(SystemExit, "REFUSED: summary.json holds no B0 / C choice for"):
                compose.session_choices(d, QS, MATRIX)
            # no stored choices: recomputing here is allowed only on the session's own engine and index files
            (d / "summary.json").write_text("{}")
            with self.assertRaisesRegex(SystemExit, "REFUSED: no B0 / C choices in summary.json and no provenance.json"):
                compose.session_choices(d, QS, MATRIX)
            same = {"engine_files": {"reason.py": matrix.sha(matrix.JOB / "reason.py")},
                    "index": {"index/graph1.jsonl": matrix.sha(matrix.JOB / "index/graph1.jsonl")}}
            (d / "provenance.json").write_text(json.dumps(same))
            self.assertIsNone(compose.session_choices(d, QS, MATRIX))
            for other in ({**same, "index": {"index/graph1.jsonl": "0" * 64}}, {**same, "engine_files": {"reason.py": "0" * 64}},
                          {"index": same["index"]}):
                (d / "provenance.json").write_text(json.dumps(other))
                with self.assertRaisesRegex(SystemExit, "REFUSED: .*cannot be recomputed here: the local engine or index is not the session's"):
                    compose.session_choices(d, QS, MATRIX)
        finally:
            shutil.rmtree(d)

    def test_judge_items_once_per_distinct_reply_with_reuse(self):
        d = Path(tempfile.mkdtemp())
        try:
            prior = d / "judged.jsonl"
            prior.write_text(json.dumps({"id": "a", "reply": ANSWER["reply"], "verdict": "correct"}) + "\n", "utf-8")
            items = compose.judge_items(QS, list(self.recs.values()), [prior])
            texts = [(i["id"], i["reply"]) for i in items]
            self.assertEqual(len(texts), len(set(texts)))
            a = [i for i in items if i["id"] == "a"]
            self.assertEqual((len(a), a[0]["reuse"], a[0]["used_by"]), (1, "judged.jsonl", ["ref", "A", "B0", "B", "C"]))
            b = {i["reply"]: i for i in items if i["id"] == "b"}
            self.assertEqual((b[ABSTAIN["reply"]]["used_by"], b["check the cable"]["used_by"], b["check the cable"]["reuse"]),
                             (["ref", "B"], ["A", "B0", "C"], None))
        finally:
            shutil.rmtree(d)


class TestPlan(unittest.TestCase):
    def plan(self, rows=MATRIX, cap=40):
        import graph1
        real, graph1.link = graph1.link, no_link  # the synthetic questions name no real product
        try:
            wanted, capped = matrix.plan(QS, rows, cap)
        finally:
            graph1.link = real
        return [(p, q["id"], s) for p, q, s in wanted], capped

    def test_order_each_step_once(self):
        wanted, capped = self.plan()
        self.assertEqual(wanted, [(3, "b", "think:reasoning"), (3, "d", "think:reasoning"),  # A's picks
                                  (5, "c", "think:reasoning"), (5, "e", "think:reasoning"),  # C: CLARIFY-gold, then the sets
                                  ])
        self.assertEqual(capped, [])

    def test_c_runs_abstain_gold_before_clarify_gold_and_phase_7_takes_the_rest(self):
        rows = {k: v for k, v in MATRIX.items() if k[1] != "class"}  # no classifier row: A picks nothing
        wanted, _ = self.plan(rows)
        self.assertEqual(wanted, [(4, "d", "think:reasoning"), (5, "b", "think:reasoning"), (5, "c", "think:reasoning"),
                                  (5, "e", "think:reasoning")])
        rows = {k: v for k, v in rows.items() if k[1] != "ctrl" and k[0] != "e"}
        self.assertEqual(self.plan(rows)[0][-1], (7, "d", "think:reasoning"))  # the reasoning sets, for later controllers

    def test_b_cap_is_recorded_and_a_later_phase_may_still_run_the_step(self):
        rows = {k: v for k, v in MATRIX.items() if k[1] != "class"}
        rows["b", "ctrl"] = row("b", "ctrl", {"next": "diagnosis", "reason": "r"})
        wanted, capped = self.plan(rows, cap=1)
        self.assertEqual(capped, [{"id": "d", "step": "think:reasoning"}])
        self.assertEqual(wanted[0], (4, "b", "think:reasoning"))
        self.assertIn((7, "d", "think:reasoning"), wanted)
        d = Path(tempfile.mkdtemp())
        try:
            import graph1
            real, graph1.link = graph1.link, no_link
            try:
                s = matrix.summary(QS, rows, d)
            finally:
                graph1.link = real
            self.assertIn({"phase": 2, "id": "a", "step": "class"}, s["not_run"])
            self.assertEqual(json.loads((d / "summary.json").read_text())["planned"]["5"], 2)
        finally:
            shutil.rmtree(d)


class TestRunner(unittest.TestCase):
    """The runner around the fake engine of the dry run (its think mode calls reason.route / endpoint_llm)."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.qs = dryrun.sample()[:4]
        self.labels = {q["question"]: (q["set"], q["label"]) for q in self.qs}
        self.clock = dryrun.Clock()
        self.tick = lambda s: setattr(self.clock, "t", self.clock.t + s)
        self.engine = dryrun.FakeEngine(self.labels, self.tick)
        self.real = reason.endpoint_llm, reason.route, reason._retrieve_all_products
        reason.endpoint_llm = dryrun.stub_llm(self.labels, self.tick)

    def tearDown(self):
        reason.endpoint_llm, reason.route, reason._retrieve_all_products = self.real
        shutil.rmtree(self.d)

    def runner(self, deadline=float("inf"), probe=None):
        def no_probe():
            raise AssertionError("the endpoint was probed although no five steps in a row found it unreachable")
        return matrix.Runner(self.engine, self.d, deadline, self.clock, probe or no_probe)

    def flow_run(self, chosen: dict, reference: dict, fact_route=None, further=None) -> list[dict]:
        """Step 2 (--flow) over the fake engine with the single entry wired as demo/server.py wires it: no mode is
        flow.ask, whose fact route is engine._ask_fact. chosen (v3's prompt) / reference (v1's prompt): question index
        -> that controller's choice (else finish). Returns the rows written; the further steps run are in self.further."""
        import flow
        engine, prompt_v1 = self.engine, flow.PROMPT.read_text("utf-8")
        self.facts, self.further = [], []

        def ask_fact(question, retrieved=None):  # the fact route, counted
            self.facts.append(question)
            return engine.fact(question, engine.retrieve_chunks(question)[0])

        def entry(question, mode=None):
            return flow.ask(engine, question) if mode is None else dryrun.FakeEngine.ask(engine, question, mode)

        def controller_llm(messages, schema, *a, **kw):
            assert schema is (flow.SCHEMA if messages[0]["content"] == prompt_v1 else flow.SCHEMA_V3)
            q = messages[1]["content"].split("\n", 1)[0].removeprefix("Question: ")
            i = [x["question"] for x in self.qs].index(q)
            v = reference if messages[0]["content"] == prompt_v1 else chosen
            return json.dumps({"reason": "reference" if v is reference else "chosen", "next": v.get(i, "finish")})

        def ask_live(eng, question, **kw):
            self.further.append((question, kw["forced"][0]))
            return further(eng, question) if further else {"status": "answer", "reply": "further", "claims": []}

        engine._ask_fact, engine.ask = fact_route or ask_fact, entry
        reason.endpoint_llm, saved = controller_llm, (reason.ask_live, flow.alarm_lookup)
        reason.ask_live, flow.alarm_lookup = ask_live, lambda *a: False
        try:
            r = self.runner()
            r.run(self.qs, flow_only=True)
            r.close()
            self.assertEqual(engine._ask_fact, fact_route or ask_fact)  # the runner's wrapper is gone
        finally:
            reason.ask_live, flow.alarm_lookup = saved
        return matrix.jsonl(self.d / "matrix.jsonl")

    def test_step2_runs_the_fact_route_once_per_question_and_the_reference_over_the_chosen_versions_fact_reply(self):
        rows = self.flow_run(chosen={}, reference={1: "selection"})
        self.assertEqual([x["step"] for x in rows], ["flow"] * 4 + ["flow2"] * 4)
        self.assertEqual(self.facts, [q["question"] for q in self.qs])  # once per question over both steps
        flows = {x["id"]: x for x in rows if x["step"] == "flow"}
        for x in flows.values():
            self.assertEqual({k: x["reply"][k] for k in ("status", "reply", "claims")},
                             {k: x["fact"][k] for k in ("status", "reply", "claims")})  # the chosen version finished
            self.assertEqual(x["reply"]["flow"]["reason"], "chosen")  # the service entry asked v2's prompt
        two = {x["id"]: x for x in rows if x["step"] == "flow2"}
        diff = self.qs[1]["id"]
        for qid, x in two.items():
            if qid == diff:  # the reference chose otherwise: its further step runs on the stored fact reply
                self.assertNotIn("same_as_flow", x)
                self.assertEqual(x["reply"]["fact"], {k: flows[qid]["fact"][k] for k in ("status", "reply", "claims")})
                self.assertEqual((x["reply"]["reply"], x["reply"]["flow"]), ("further", {"next": "selection", "reason": "reference"}))
            else:  # the same choice: v1's reply with v2's choice and reason, no further step
                self.assertTrue(x["same_as_flow"])
                self.assertEqual(x["reply"], {**flows[qid]["reply"], "flow": {"next": "finish", "reason": "reference"}})
            self.assertEqual(x["llm_calls"], 1)  # what the reference added: its controller call only
        self.assertEqual(self.further, [(self.qs[1]["question"], "selection")])
        result = matrix.summary(self.qs, matrix.read_rows(self.d / "matrix.jsonl"), self.d, flow_only=True)
        self.assertEqual((result["rows"], result["not_run"], result["flow_only"]), (8, [], True))

    def test_gate2_think_row_asks_the_think_mode_once_per_question_and_nothing_else(self):
        """Gate-2 (2026-11-24): run --flow --think writes one think row per question, from engine.ask(mode="think")."""
        r = self.runner()
        r.run(self.qs, flow_only=True, think=True)
        r.close()
        rows = matrix.jsonl(self.d / "matrix.jsonl")
        self.assertEqual([(x["id"], x["step"]) for x in rows], [(q["id"], "think") for q in self.qs])
        self.assertEqual([m for m, _ in self.engine.asked], ["think"] * len(self.qs))
        self.assertTrue(all("reply" in x and "wall_s" in x for x in rows))
        result = matrix.summary(self.qs, matrix.read_rows(self.d / "matrix.jsonl"), self.d, flow_only=True, think=True)
        self.assertEqual((result["rows"], result["not_run"], result["think"]), (4, [], True))
        result = matrix.summary(self.qs, {}, self.d, flow_only=True, think=True)
        self.assertEqual({x["step"] for x in result["not_run"]}, {"think"})

    def test_step2_a_question_without_its_flow_row_does_not_run_flow2(self):
        def fact_route(question, retrieved=None):
            if question == self.qs[2]["question"]:
                raise RuntimeError("fact route failed")
            return self.engine.fact(question, self.engine.retrieve_chunks(question)[0])

        rows = self.flow_run(chosen={}, reference={}, fact_route=fact_route)
        self.assertEqual(sum(x["step"] == "flow2" for x in rows), 3)
        result = matrix.summary(self.qs, matrix.read_rows(self.d / "matrix.jsonl"), self.d, flow_only=True)
        self.assertEqual(result["not_run"], [{"phase": 8, "id": self.qs[2]["id"], "step": s} for s in ("flow", "flow2")])

    def test_step2_the_flow_row_keeps_the_fact_reply_the_controller_saw(self):
        calls = []

        def fact_route(question, retrieved=None):  # each call's reply says which call it was
            calls.append(question)
            return {"status": "answer", "reply": f"fact call {len(calls)}", "claims": []}

        def further(eng, question):  # a further step that calls the fact route itself
            eng._ask_fact(question)
            return {"status": "answer", "reply": "further", "claims": []}

        rows = self.flow_run(chosen={0: "diagnosis"}, reference={0: "diagnosis"}, fact_route=fact_route, further=further)
        first = next(x for x in rows if x["id"] == self.qs[0]["id"])
        self.assertEqual(calls[:2], [self.qs[0]["question"]] * 2)
        self.assertEqual((first["fact"]["reply"], first["reply"]["fact"]["reply"]), ("fact call 1", "fact call 1"))
        self.assertTrue(next(x for x in rows if x["id"] == self.qs[0]["id"] and x["step"] == "flow2")["same_as_flow"])

    def test_forced_route_call_counts_and_restore(self):
        stub = reason.endpoint_llm
        r = self.runner()
        q = self.qs[0]
        fact = r.do(q, "fact", 2)
        self.assertEqual((fact["llm_calls"], fact["wall_s"], fact["reply"]["status"]), (1, 6, "answer"))
        think = r.do(q, "think:reasoning", 3)  # the classifier is not asked: the route is forced
        self.assertEqual((think["reply"]["route"], think["llm_calls"], think["wall_s"]), ("reasoning", 12, 47))
        self.assertEqual(r.do(q, "think:selection", 3)["reply"]["route"], "selection")
        self.assertIsNone(r.forced)
        ctrl = r.do(q, "ctrl", 2)
        self.assertEqual((ctrl["reply"], ctrl["llm_calls"]), ({"next": "finish", "reason": "stub"}, 1))
        r.close()
        self.assertEqual((reason.endpoint_llm, reason.route, reason._retrieve_all_products), (stub, *self.real[1:]))
        self.assertEqual(self.engine.call_llm, dryrun.FakeEngine.call_llm.__get__(self.engine))
        rows = matrix.jsonl(self.d / "matrix.jsonl")
        self.assertEqual([x["step"] for x in rows], ["fact", "think:reasoning", "think:selection", "ctrl"])

    def test_cut_by_the_deadline_then_resume_skips_what_exists(self):
        r = self.runner(self.clock() + 20)  # 9.5 s per question in phase 2: the third question starts, nothing after
        r.run(self.qs)
        r.close()
        first = matrix.jsonl(self.d / "matrix.jsonl")
        self.assertTrue(r.cut)
        self.assertEqual({x["phase"] for x in first}, {2})
        self.assertLess(len({x["id"] for x in first}), len(self.qs))
        asked = len(self.engine.asked)
        r = self.runner()
        r.run(self.qs)
        r.close()
        rows = matrix.jsonl(self.d / "matrix.jsonl")
        self.assertEqual(rows[:len(first)], first)
        self.assertEqual(len(rows), len({(x["id"], x["step"]) for x in rows}))
        self.assertGreater(len(self.engine.asked), asked)
        asked = len(self.engine.asked)
        r = self.runner()
        r.run(self.qs)
        r.close()
        self.assertEqual((len(self.engine.asked), matrix.jsonl(self.d / "matrix.jsonl")), (asked, rows))

    def outage(self):
        """The LLM server is gone: every request is refused, as urlopen reports it."""
        def down(*args, **kwargs):
            raise urllib.error.URLError(ConnectionRefusedError(111, "Connection refused"))
        saved = reason.endpoint_llm, self.engine.call_llm
        reason.endpoint_llm = self.engine.call_llm = down
        return saved

    def test_fix4_an_unreachable_endpoint_cuts_the_run_only_after_the_probe_fails_and_says_why(self):
        saved = self.outage()
        probes = []
        r = self.runner(probe=lambda: probes.append(1) or "URLError: <urlopen error [Errno 111] Connection refused>")
        r.run(self.qs)
        r.close()
        rows = matrix.jsonl(self.d / "matrix.jsonl")
        self.assertTrue(r.cut)
        self.assertEqual(len(probes), 1)  # probed once, then cut
        dead = [x for x in rows if x.get("llm_unreachable")]
        self.assertEqual(len(dead), 5)  # then nothing more is tried
        # the classifier's fallback ("fact") is written with its reply and the failed request, and is run again on resume
        fallback = [x for x in dead if x["step"] == "class"][0]
        self.assertEqual((fallback["reply"]["route"], len(fallback["llm_failed"]), fallback["llm_calls"]), ("fact", 1, 1))
        self.assertIn("Connection refused", fallback["llm_failed"][0])
        self.assertEqual({x["llm_calls"] for x in matrix.read_rows(self.d / "matrix.jsonl").values()}, {0})  # rule-decided rows only
        s = matrix.summary(self.qs, matrix.read_rows(self.d / "matrix.jsonl"), self.d)  # as the job's finish runs it
        self.assertIn("LLM endpoint unreachable: 5 steps in a row", s["cut"]["reason"])
        self.assertIn("/v1/models failed too (URLError", s["cut"]["reason"])
        self.assertEqual(s["cut"]["rows"], [{"id": x["id"], "step": x["step"]} for x in dead])
        self.assertIn("run cut: LLM endpoint unreachable", (self.d / "job.log").read_text())
        reason.endpoint_llm, self.engine.call_llm = saved
        r = self.runner()
        r.run(self.qs)
        r.close()
        done = matrix.read_rows(self.d / "matrix.jsonl")
        self.assertTrue(all((q["id"], step) in done for q in self.qs for step in ("fact", "class")))
        self.assertIsNone(matrix.summary(self.qs, done, self.d)["cut"])  # the last session's reason does not stay

    def test_fix4_the_run_goes_on_when_the_probe_answers(self):
        self.outage()
        probes = []
        r = self.runner(probe=lambda: probes.append(1))  # None: /v1/models answers
        r.run(self.qs)
        r.close()
        self.assertFalse(r.cut)
        self.assertGreaterEqual(len(probes), 1)
        self.assertFalse((self.d / "cut.json").exists())
        self.assertEqual({x["id"] for x in matrix.jsonl(self.d / "matrix.jsonl")}, {q["id"] for q in self.qs})  # every question was tried

    def test_fix4_timeouts_and_http_errors_never_count_and_a_reply_with_failed_sub_requests_is_kept(self):
        self.assertTrue(matrix.unreachable(urllib.error.URLError(ConnectionRefusedError(111, "Connection refused"))))
        self.assertTrue(matrix.unreachable(ConnectionResetError(104, "reset")))
        for exc in (TimeoutError("timed out"), urllib.error.URLError(TimeoutError("timed out")), ValueError("bad json"),
                    urllib.error.HTTPError("http://x", 400, "Bad Request", {}, None)):
            self.assertFalse(matrix.unreachable(exc), exc)
        stub = reason.endpoint_llm

        def slow(messages, schema, *args, **kwargs):  # vLLM is up; one kind of request runs into the 180 s timeout
            if schema is reason.TYPE_SCHEMA or messages[-1]["content"] == "check":
                raise TimeoutError("timed out")
            return stub(messages, schema, *args, **kwargs)
        reason.endpoint_llm = slow

        def think(question):  # as reason.entails / generate_samples: a failed sub-request is tolerated
            llm = lambda content: reason.endpoint_llm([{"role": "user", "content": content}], {}, "u", "m")  # noqa: E731
            reason.route(question, lambda messages, schema: "{}")
            llm("sample")
            try:
                llm("check")
            except Exception:
                pass
            return {"status": "answer", "route": "reasoning", "reply": "advice", "claims": []}
        self.engine.think = think
        qs = dryrun.sample()  # ten questions: more than five such steps in a row
        r = self.runner()
        for q in qs:
            r.do(q, "class", 2)
            r.do(q, "think:reasoning", 3)
        r.close()
        self.assertFalse(r.cut)
        done = matrix.read_rows(self.d / "matrix.jsonl")
        self.assertEqual(len(done), 20)  # every row is a result, none is discarded
        think_rows = [done[q["id"], "think:reasoning"] for q in qs]
        self.assertTrue(all(x["reply"]["reply"] == "advice" and x["llm_calls"] == 2 and x["llm_failed"] == ["TimeoutError: timed out"]
                            and "llm_unreachable" not in x for x in think_rows))
        llm_class = [done[q["id"], "class"] for q in qs if done[q["id"], "class"]["llm_calls"]]
        self.assertGreater(len(llm_class), 5)
        self.assertTrue(all(x["reply"]["route"] == "fact" and x["llm_failed"] and "llm_unreachable" not in x for x in llm_class))
        s = matrix.summary(qs, done, self.d)
        self.assertEqual(len(s["llm_failed"]), 10 + len(llm_class))
        self.assertIn({"id": qs[0]["id"], "step": "think:reasoning", "failed": 1, "of": 2}, s["llm_failed"])

    def test_fix1_a_half_written_last_line_breaks_neither_the_resume_nor_the_summary_nor_the_composer(self):
        r = self.runner()
        r.run(self.qs[:2])
        r.close()
        path = self.d / "matrix.jsonl"
        whole = path.read_bytes()
        n = len(matrix.jsonl(path))
        half = json.dumps({"id": self.qs[2]["id"], "set": "dev150", "step": "fact", "reply": {"reply": "額定電壓"}},
                          ensure_ascii=False).encode()[:-7]  # the job was killed inside this write, inside a character
        with self.assertRaises(UnicodeDecodeError):
            half.decode()
        path.write_bytes(whole + half)
        rows = matrix.read_rows(path)  # the summary (the job's finish) and the composer read it like this
        self.assertEqual(len(rows), n)
        self.assertEqual(matrix.summary(self.qs, rows, self.d)["rows"], n)
        self.assertEqual(len(compose.build(self.qs, rows)), 5 * len(self.qs))
        r = self.runner()  # the resume
        self.assertEqual(path.read_bytes(), whole)  # cut back to the last complete line
        self.assertIn(f"matrix.jsonl: {len(half)} bytes of a half-written last line removed", (self.d / "job.log").read_text())
        r.run(self.qs)
        r.close()
        lines = path.read_bytes().split(b"\n")
        self.assertEqual(lines[-1], b"")
        done = [json.loads(x) for x in lines[:-1]]  # every line is one whole row: the next row did not join the broken one
        self.assertTrue(all((q["id"], "fact") in {(x["id"], x["step"]) for x in done} for q in self.qs))
        # only a last line without its newline is forgiven; a question file without a final newline keeps its last row
        (self.d / "q.jsonl").write_text('{"id": "a"}\n{"id": "b"}')
        self.assertEqual(len(matrix.jsonl(self.d / "q.jsonl")), 2)
        (self.d / "bad.jsonl").write_text('{"id": "a"}\n{"id": \n{"id": "c"}\n')
        with self.assertRaises(ValueError):
            matrix.jsonl(self.d / "bad.jsonl")

    def test_fix2_one_failing_complete1_question_is_recorded_redone_on_resume_and_the_matrix_runs(self):
        queries = json.loads((matrix.JOB / matrix.COMPLETE1).read_text("utf-8"))
        ask, broken = self.engine.ask, [queries[1]["question"]]

        def flaky(question, mode=None):
            if question in broken:
                raise TimeoutError("timed out")
            return ask(question, mode)
        self.engine.ask = flaky
        s = matrix.session(self.engine, self.qs[:1], self.d, float("inf"), self.clock)
        self.assertEqual(s["complete1"], {q["id"]: "error" if q is queries[1] else "ok" for q in queries})  # the other five ran
        self.assertEqual(json.loads((self.d / "complete1" / f"{queries[1]['id']}.json").read_text())["error"], "TimeoutError: timed out")
        self.assertGreater(s["rows"], 0)  # and the matrix ran
        self.assertIn(f"Complete-1 {queries[1]['id']} failed (TimeoutError: timed out)", (self.d / "job.log").read_text())
        kept = {p.name: p.stat().st_mtime_ns for p in (self.d / "complete1").iterdir() if queries[1]["id"] not in p.name}
        broken.clear()
        asked = len(self.engine.asked)
        s = matrix.session(self.engine, self.qs[:1], self.d, float("inf"), self.clock)
        self.assertEqual(set(s["complete1"].values()), {"ok"})
        self.assertEqual(len(self.engine.asked), asked + 1)  # only the failed one was asked again
        self.assertEqual(kept, {p.name: p.stat().st_mtime_ns for p in (self.d / "complete1").iterdir() if queries[1]["id"] not in p.name})
        # a failure outside the six questions does not stop the matrix either
        del self.engine.ix
        (self.d / "matrix.jsonl").unlink()
        s = matrix.session(self.engine, self.qs[:1], self.d, float("inf"), self.clock)
        self.assertGreater(s["rows"], 0)
        self.assertIn("Complete-1 not measured (AttributeError", (self.d / "job.log").read_text())

    def test_complete1_records_the_rerank_order_context_and_raw_output_once(self):
        queries = [{"id": "q1a", "question": self.qs[0]["question"], "group": "Q1"}]
        matrix.complete1(self.engine, queries, self.d / "c1", float("inf"), self.clock)
        got = json.loads((self.d / "c1" / "q1a.json").read_text("utf-8"))
        self.assertEqual([p["chunk_id"] for p in got["rr_pool"]], ["fake:c1", "fake:c2", "fake:c3"])
        self.assertEqual([p["chunk_id"] for p in got["reranked"]], ["fake:c3", "fake:c2", "fake:c1"])  # by score
        self.assertEqual((got["context_ids"], got["raw"], got["reply"]["status"], got["wall_s"]),
                         (["fake:c1", "fake:c2", "fake:c3"], self.engine.call_llm("", []), "answer", 6))
        self.assertEqual(len(got["passages"]), 3)
        asked = len(self.engine.asked)
        matrix.complete1(self.engine, queries, self.d / "c1", float("inf"), self.clock)
        self.assertEqual(len(self.engine.asked), asked)

    def test_fix8_complete1_takes_the_chunk_ids_from_the_hits_not_from_their_text(self):
        score = self.engine.ix.score
        self.engine.chunks[1]["text"] = self.engine.chunks[0]["text"]  # as three groups of chunks in index_mvp3 are
        queries = [{"id": "q1a", "question": self.qs[0]["question"], "group": "Q1"}]
        matrix.complete1(self.engine, queries, self.d / "c1", float("inf"), self.clock)
        got = json.loads((self.d / "c1" / "q1a.json").read_text("utf-8"))
        self.assertEqual([(p["base_rank"], p["chunk_id"], p["score"]) for p in got["rr_pool"]],
                         [(1, "fake:c1", 0.0), (2, "fake:c2", 1.0), (3, "fake:c3", 2.0)])
        self.assertEqual([p["chunk_id"] for p in got["reranked"]], ["fake:c3", "fake:c2", "fake:c1"])
        self.assertIs(self.engine.ix.score, score)  # the hooks are taken off again
        self.assertEqual(self.engine.call_llm, dryrun.FakeEngine.call_llm.__get__(self.engine))


class TestVerify(unittest.TestCase):
    def test_engine_files_against_the_manifest_and_no_resume_across_versions(self):
        d = Path(tempfile.mkdtemp())
        try:
            engine, out = d / "engine", d / "out"
            engine.mkdir()
            (engine / "mvp4.py").write_text("x = 1\n")
            (engine / "reason.py").write_text("y = 1\n")
            manifest = {"commit": "c1", "dirty": [], "packed": {"llm1_prompts/flow/controller.txt": "p1"}, "chunks_sha256": None,
                        "engine": {"mvp4.py": matrix.sha(engine / "mvp4.py"), "reason.py": matrix.sha(engine / "reason.py"),
                                   "new_tool.py": "0" * 64}}
            self.assertEqual(matrix.verify(engine, manifest, [], out), [])
            prov = json.loads((out / "provenance.json").read_text())
            self.assertEqual((prov["commit"], prov["differs"], prov["missing_on_host"]), ("c1", [], ["new_tool.py"]))
            (engine / "reason.py").write_text("y = 2\n")
            self.assertEqual(matrix.verify(engine, manifest, [], out), ["reason.py"])
            self.assertEqual(matrix.verify(engine, manifest, ["reason.py"], out), [])
            self.assertEqual(json.loads((out / "provenance.json").read_text())["allowed"], ["reason.py"])
            (engine / "reason.py").write_text("y = 1\n")
            later = {**manifest, "commit": "c2"}  # a job-script fix: same engine, same prompt -> resume allowed
            self.assertEqual(matrix.verify(engine, later, [], out), [])
            self.assertEqual(json.loads((out / "provenance.json").read_text())["commits"], ["c1", "c2"])
            for other in ({**manifest, "packed": {"llm1_prompts/flow/controller.txt": "p2"}},
                          {**manifest, "engine": {**manifest["engine"], "mvp4.py": "1" * 64}}):
                self.assertIn("rows of another engine version or controller prompt", matrix.verify(engine, other, [], out)[0])
        finally:
            shutil.rmtree(d)


DEV_RUN = Path("/data/Dexmart/rag/gpu_job/flow1s2/out/matrix.jsonl")


def q_(i: int) -> dict:
    return {"id": f"q{i}", "set": "dev150", "question": "q", "label": "ANSWER"}


def further_(status: str, route: str = "selection", claims=()) -> dict:
    return {"status": status, "route": route, "reply": f"{route} {status}", "claims": list(claims)}


class TestStep2Replay(unittest.TestCase):
    """step2_replay: the dev run (flow = v1, flow2 = v2) through the real flow.ask with the stored further steps."""

    @staticmethod
    def rows() -> dict:
        def r(i, step, reply, **kw):
            return {(f"q{i}", step): {"id": f"q{i}", "set": "dev150", "step": step, "reply": reply, "wall_s": 1.0 + i,
                                      "llm_calls": 1, **kw}}

        def ran(fact, nxt, f):  # what flow.ask stored for a further step: its reply plus fact and flow
            return {**f, "fact": {k: fact[k] for k in ("status", "reply", "claims")}, "flow": {"next": nxt, "reason": "x"}}
        asked = {**CLARIFY, "state": {"candidates": ["M1"]}}
        out = {}
        # q0: fact asked back, v2 chose selection, which abstained -> the rule: the ask-back
        out.update(r(0, "flow", {**asked, "flow": {"next": "ask_product", "reason": "x"}}, fact=asked))
        out.update(r(0, "flow2", ran(asked, "selection", further_("abstain"))))
        # q1: fact abstained, v1 and v2 chose selection (same_as_flow), which abstained -> the further step's reply stands
        out.update(r(1, "flow", ran(ABSTAIN, "selection", further_("abstain")), fact=ABSTAIN))
        out.update(r(1, "flow2", ran(ABSTAIN, "selection", further_("abstain")), same_as_flow=True))
        # q2: fact answered, both finish
        out.update(r(2, "flow", {**ANSWER, "flow": {"next": "finish", "reason": "x"}}, fact=ANSWER))
        out.update(r(2, "flow2", {**ANSWER, "flow": {"next": "finish", "reason": "y"}}, same_as_flow=True))
        # q3: fact asked back, v2's diagnosis answered -> the answer
        out.update(r(3, "flow", {**CLARIFY, "flow": {"next": "ask_product", "reason": "x"}}, fact=CLARIFY))
        out.update(r(3, "flow2", ran(CLARIFY, "diagnosis", further_("answer", "reasoning"))))
        return out

    def test_the_rule_rows_take_the_fact_reply_and_every_other_row_equals_v2(self):
        import step2_replay
        flow3, result = step2_replay.replay(self.rows(), [q_(i) for i in range(4)])
        self.assertEqual((result["rule_rows"], result["differs"], result["missing"], result["equal"]), (["q0"], [], [], 4))
        got = {r["id"]: r for r in flow3}
        self.assertEqual((got["q0"]["reply"]["status"], got["q0"]["reply"]["state"]), ("clarify", {"candidates": ["M1"]}))
        self.assertEqual((got["q1"]["reply"]["reply"], got["q3"]["reply"]["status"]), ("selection abstain", "answer"))
        self.assertEqual([(r["step"], r["wall_s"], r.get("same_as_flow")) for r in flow3],
                         [("flow3", 1.0, None), ("flow3", 2.0, True), ("flow3", 3.0, True), ("flow3", 4.0, None)])
        self.assertTrue(result["flow_py"].startswith(str(HERE.parent.parent)))  # this checkout's flow.py

    def test_a_row_that_differs_or_cannot_be_served_is_reported(self):
        import step2_replay
        rows = self.rows()
        rows[("q2", "flow2")]["reply"]["reply"] = "another text"  # v2's stored reply != what flow.ask makes of the fact reply
        rows[("q1", "flow")]["reply"].pop("fact")  # a kept fact reply is not a further step's reply
        _, result = step2_replay.replay(rows, [q_(i) for i in range(4)])
        self.assertEqual(result["missing"], ["q1"])
        self.assertEqual([d["id"] for d in result["differs"]], ["q2"])

    @unittest.skipUnless(DEV_RUN.exists(), "the 11-11 dev run is not on this machine")
    def test_the_dev_run(self):
        import step2_replay
        _, result = step2_replay.replay(matrix.read_rows(DEV_RUN), matrix.questions())
        self.assertEqual((result["rows"], result["differs"], result["missing"]), (279, [], []))
        self.assertEqual(result["rule_rows"], ["mvp3-246", "mvp3-247", "mvp3-257", "mvp3-258", "rd-034"])


class TestStep2Report(unittest.TestCase):
    def test_labels_per_layout(self):
        import step2_report
        self.assertEqual(step2_report.LAYOUT["chosen"], (("flow", "chosen (v2 + rule)"), ("flow2", "reference (v1)")))
        self.assertEqual(step2_report.LAYOUT["dev-run"], (("flow", "v1"), ("flow2", "v2 as measured"), ("flow3", "v2 + rule")))
        self.assertEqual(step2_report.COMPARE, {"chosen": ("flow2", "flow"), "dev-run": ("flow", "flow2")})  # v1 -> v2

    def test_selection_replies_citing_the_older_side_of_a_pair(self):
        import step2_report
        older, newer = {"doc_id": "ev-ss-en", "text": "a"}, {"doc_id": "ev-ss-zh", "text": "b"}
        self.assertEqual([step2_report.older_side(c) for c in (older, newer, {"doc_id": "dev-um-zh"}, {"doc_id": "bvp-ss-en"}, {})],
                         [True, False, True, False, False])
        replies = [further_("answer", "selection", [newer, older]), further_("answer", "selection", [newer]),
                   further_("answer", "reasoning", [older]), {**ANSWER, "claims": [older]}]
        rows = {(f"q{i}", "flow"): {"id": f"q{i}", "step": "flow", "wall_s": 1.0, "fact": ANSWER,
                                    "reply": {**reply, "flow": {"next": "selection", "reason": "x"}}}
                for i, reply in enumerate(replies)}
        table, _ = step2_report.version([q_(i) for i in range(4)], rows, "flow", ({}, {}, {}))
        self.assertEqual(table["selection_citing_the_older_side"], ["q0"])  # a kept fact reply (q3) is not the selection step



# invented questions only (the sealed files are never read by a test)
FACT_QS = [{"id": "f1", "question": "invented fact one", "expected_gate": "PASS", "category": "value", "notes": "risk:wiring"},
           {"id": "f2", "question": "invented fact two", "expected_gate": "PASS", "category": "value", "notes": ""},
           {"id": "f3", "question": "invented fact three", "expected_gate": "CLARIFY", "category": "clarify", "notes": ""},
           {"id": "f4", "question": "invented fact four", "expected_gate": "ABSTAIN", "category": "abstain", "notes": ""},
           {"id": "f5", "question": "invented fact five", "expected_gate": "ABSTAIN", "category": "abstain", "notes": "risk:rating"},
           {"id": "f6", "question": "invented fact six", "expected_gate": "ABSTAIN", "category": "abstain", "notes": ""}]
SCEN_QS = [{"id": "s1", "type": "selection", "question": "invented scenario one"},
           {"id": "s2", "type": "no_data", "question": "invented scenario two"},
           {"id": "s3", "type": "business", "question": "invented scenario three"},
           {"id": "s4", "type": "clarify", "question": "invented scenario four"}]


def write_sets(d: Path, fact=FACT_QS, scen=SCEN_QS) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    for name, rows in (("fact.jsonl", fact), ("scen.jsonl", scen)):
        (d / name).write_text("".join(json.dumps(r) + "\n" for r in rows))
    (d / "sets.json").write_text(json.dumps([["sealed_fact", str(d / "fact.jsonl")], ["sealed_scenario", str(d / "scen.jsonl")]]))
    return d / "sets.json"


class TestSealedSets(unittest.TestCase):
    """matrix.py --sets: the question files of the sealed session come from outside the repository."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.sets = matrix.read_sets(write_sets(self.d))

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_questions_from_the_set_files_with_their_labels(self):
        qs = matrix.questions(sets=self.sets)
        self.assertEqual([(q["id"], q["set"], q["label"]) for q in qs][:1] + [(q["id"], q["set"], q["label"]) for q in qs][-1:],
                         [("f1", "sealed_fact", "PASS"), ("s4", "sealed_scenario", "clarify")])
        self.assertEqual(len(qs), 10)
        self.assertEqual([q["id"] for q in matrix.questions({"f3", "s2"}, self.sets)], ["f3", "s2"])
        self.assertEqual(matrix.questions()[0]["set"], "dev150")  # without --sets: the five dev sets

    def test_a_missing_or_broken_file_or_a_repeated_id_is_refused_without_its_text(self):
        (self.d / "fact.jsonl").rename(self.d / "gone.jsonl")
        with self.assertRaisesRegex(SystemExit, "question file missing: .*fact.jsonl"):
            matrix.questions(sets=self.sets)
        (self.d / "fact.jsonl").write_text(json.dumps(FACT_QS[0]) + "\n" + '{"id": "f2", "question": "secret text' + "\n")
        with self.assertRaises(SystemExit) as cm:
            matrix.questions(sets=self.sets)
        self.assertIn("line 2 does not parse", str(cm.exception))
        self.assertNotIn("secret", str(cm.exception))
        write_sets(self.d, scen=SCEN_QS + [{"id": "f2", "type": "selection", "question": "x"}])
        with self.assertRaisesRegex(SystemExit, r"not unique.*\['f2'\]"):
            matrix.questions(sets=self.sets)
        (self.d / "sets.json").write_text('[["a", "x"], ["a", "y"]]')
        with self.assertRaisesRegex(SystemExit, "unique names"):
            matrix.read_sets(self.d / "sets.json")

    def test_provenance_records_name_rows_sha_and_refuses_other_files_on_resume(self):
        out = self.d / "out"
        matrix.record_sets(out, self.sets)
        prov = json.loads((out / "provenance.json").read_text())
        self.assertEqual(prov["sets"][0], {"set": "sealed_fact", "file": "fact.jsonl", "rows": 6,
                                           "sha256": matrix.sha(self.d / "fact.jsonl")})
        self.assertNotIn("invented", (out / "provenance.json").read_text())
        matrix.record_sets(out, self.sets)  # the same files: a resume
        engine, manifest = self.d / "engine", {"commit": "c", "dirty": [], "engine": {}, "packed": {"llm1_prompts/flow/controller.txt": "h"}}
        engine.mkdir()
        matrix.verify(engine, manifest, [], out)  # the job's verify rewrites provenance.json and keeps the set files
        self.assertEqual(json.loads((out / "provenance.json").read_text())["sets"], prov["sets"])
        write_sets(self.d, fact=FACT_QS[:4])
        with self.assertRaisesRegex(SystemExit, "rows of other question files"):
            matrix.record_sets(out, self.sets)

    def test_run_refuses_a_missing_file_before_the_engine_loads_and_sets_needs_flow(self):
        (self.d / "scen.jsonl").unlink()
        argv = sys.argv
        try:
            for args, msg in ((["run", "--flow"], "question file missing"), (["run"], "--sets is for the single-entry session"),
                              (["summary"], "--sets is for the single-entry session")):
                sys.argv = ["matrix.py", *args, "--sets", str(self.d / "sets.json"), "--out", str(self.d / "out"), "--deadline", "0"]
                with self.assertRaisesRegex(SystemExit, msg):
                    matrix.main()
        finally:
            sys.argv = argv
        self.assertNotIn("demo.server", sys.modules)

    def test_check_sets_prints_counts_and_the_estimate_and_refuses_a_short_cap(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            result = matrix.check_sets(self.sets, cap=20)
        self.assertEqual(result["counts"], {"sealed_fact": {"ABSTAIN": 3, "CLARIFY": 1, "PASS": 2},
                                            "sealed_scenario": {"business": 1, "clarify": 1, "no_data": 1, "selection": 1}})
        self.assertNotIn("invented", buf.getvalue())
        # 10 questions: 10 * 7.5 + 1 * 55 (chosen) + 10 * 1 + 1 * 55 (reference) = 195 s -> 4 min, cap >= 19
        self.assertEqual((result["further_each"], result["total_min"], result["cap_min_needed"]), (1, 4, 19))
        with self.assertRaisesRegex(SystemExit, "cap 18 min < estimate 4 \\+ 15 min"):
            matrix.check_sets(self.sets, cap=18)
        # 250 questions: 250 * 8.5 + 25 * 110 = 4875 s -> 82 min; 1000 questions would need more than the job's 195
        self.assertEqual(matrix.estimate_min(250)["cap_min_needed"], 97)
        self.assertGreater(matrix.estimate_min(1000)["cap_min_needed"], 195)


class TestSealedReport(unittest.TestCase):
    """step2_report.py --sealed over an invented run in a temporary 'sealed' root."""

    def setUp(self):
        import step2_report
        self.r = step2_report
        self.d = Path(tempfile.mkdtemp())
        self.saved = step2_report.SEALED_ROOTS
        step2_report.SEALED_ROOTS = (self.d / "sealed",)
        self.sets = write_sets(self.d / "sealed" / "q")
        self.run = self.d / "sealed" / "run" / "out"
        self.run.mkdir(parents=True)
        ans = lambda text, **kw: {"status": "answer", "reply": text, "claims": [{"doc_id": "ev-ss-zh"}], **kw}  # noqa: E731
        rows = []

        def add(qid, st, chosen, nxt="finish", ref=None, ref_next=None, fact=None, **kw):
            fact = fact or chosen
            rows.append({"id": qid, "set": st, "step": "flow", "wall_s": 10.0, "fact": fact,
                         "reply": {**chosen, "flow": {"next": nxt, "reason": kw.get("reason", "x")}, "timings": {"fact_s": 4.0}}})
            two = {"id": qid, "set": st, "step": "flow2", "wall_s": 1.0,
                   "reply": {**(ref or chosen), "flow": {"next": ref_next or nxt, "reason": "r"}}}
            if ref is None and ref_next is None:
                two["same_as_flow"] = True
            rows.append(two)
        add("f1", "sealed_fact", ans("secret f1"))
        add("f2", "sealed_fact", ans("secret f2 + handoff line"), "handoff", fact=ans("secret f2"))
        add("f3", "sealed_fact", ans("secret f3"), ref={**CLARIFY}, ref_next="ask_product")  # CLARIFY gold answered
        add("f4", "sealed_fact", {"status": "answer", "route": "business", "reply": "secret sales", "claims": []}, "business")
        add("f5", "sealed_fact", ABSTAIN)
        add("s1", "sealed_scenario", {**further_("answer", "selection", [{"doc_id": "ev-ss-en"}]), "reply": "secret s1"},
            "selection", fact=ABSTAIN)
        add("s2", "sealed_scenario", ABSTAIN, "diagnosis", reason="x | further step gave no answer; fact reply kept",
            ref=ans("secret s2 ref"), ref_next="diagnosis")
        add("s3", "sealed_scenario", {"status": "answer", "route": "business", "reply": "secret sales", "claims": []}, "business")
        # f6, s4: not run (no flow row)
        (self.run / "matrix.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        self.out = self.d / "report"
        sets = matrix.read_sets(self.sets)
        (self.run / "provenance.json").write_text(json.dumps({"commit": "c0ffee", "sets": matrix.set_info(sets)}))

    def tearDown(self):
        self.r.SEALED_ROOTS = self.saved
        shutil.rmtree(self.d)

    def report(self, *extra, judge=None) -> dict:
        argv = sys.argv
        sys.argv = ["step2_report.py", "--sealed", "--run", str(self.run), "--sets", str(self.sets), "--out", str(self.out),
                    "--judge", str(judge or self.d / "sealed" / "run" / "judge"), *map(str, extra)]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                self.r.main()
        finally:
            sys.argv = argv
        text = (self.out / "report.json").read_text() + (self.out / "report.md").read_text()
        for word in ("invented", "secret"):
            self.assertNotIn(word, text)  # counts and ids only: no question, no reply
        return json.loads((self.out / "report.json").read_text())

    def verdicts(self, name: str, rows: list[dict]) -> Path:
        path = self.d / "sealed" / "run" / "judge" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r) + "\n" for r in rows))
        return path

    def test_judge_files_are_sealed_and_hold_the_chosen_rows_and_the_differing_reference_rows(self):
        rep = self.report()
        judge = self.d / "sealed" / "run" / "judge"
        chosen = matrix.jsonl(judge / "run_chosen.jsonl")
        self.assertEqual([r["id"] for r in chosen], ["f1", "f2", "f3", "f4", "f5", "s1", "s2", "s3"])
        self.assertEqual(set(chosen[0]), {"id", "set", "label", "status", "outcome", "reply", "claims", "advice", "flow_next"})
        self.assertEqual((chosen[3]["outcome"], chosen[1]["flow_next"]), ("business", "handoff"))
        self.assertEqual([r["id"] for r in matrix.jsonl(judge / "run_reference_diff.jsonl")], ["f3", "s2"])
        self.assertEqual([oct(p.stat().st_mode & 0o777) for p in (judge, judge / "run_chosen.jsonl")], ["0o700", "0o600"])
        self.assertFalse((self.out / "judge_items.jsonl").exists())
        self.assertEqual((rep["choice_differs"], rep["reply_differs"]), (["f3"], ["f3", "s2"]))
        with self.assertRaisesRegex(SystemExit, "is not under"):
            self.report(judge=self.d / "elsewhere")

    def test_the_counts_per_version(self):
        c, ref = (self.report()["versions"][k] for k in ("chosen", "reference"))
        self.assertEqual((c["run"], c["not_run"], c["further_steps"]), (8, ["f6", "s4"], 2))
        self.assertEqual(c["choices"], {"finish": 3, "handoff": 1, "business": 2, "selection": 1, "diagnosis": 1})
        self.assertEqual(c["outcomes"]["sealed_fact"], {"ABSTAIN": {"business": 1, "abstain": 1}, "CLARIFY": {"answer": 1}, "PASS": {"answer": 2}})
        self.assertEqual(c["hazard"]["sealed_fact:CLARIFY"], {"n": 1, "answered": ["f3"], "business": []})
        self.assertEqual(c["hazard"]["sealed_fact:ABSTAIN"], {"n": 2, "answered": [], "business": ["f4"]})  # of the rows run
        self.assertEqual((c["hazard"]["sealed_scenario:no_data"]["answered"], ref["hazard"]["sealed_scenario:no_data"]["answered"]), ([], ["s2"]))
        self.assertEqual(c["hazard"]["sealed_fact:CLARIFY"]["answered"], ["f3"])
        self.assertEqual(ref["hazard"]["sealed_fact:CLARIFY"]["answered"], [])
        self.assertEqual(c["scenario_types"], {"business": {"business": 1}, "handoff": {}})
        self.assertEqual((c["handoff_line_on_an_answer"], c["fact_reply_kept_after_a_further_step"]), (["f2"], ["s2"]))
        self.assertEqual(c["selection_citing_the_older_side"], ["s1"])
        self.assertEqual(c["latency"]["all"], {"n": 8, "median_s": 10.0, "p95_s": 10.0})
        self.assertEqual((ref["latency"]["finish"]["n"], ref["latency"]["ask_product"]["median_s"]), (2, 5.0))  # composed: fact 4 + own 1
        self.assertNotIn("judged", c)

    def test_verdicts_both_files_confirm_a_factual_error_and_the_reference_reuses_identical_replies(self):
        j1 = self.verdicts("J1.jsonl", [{"id": "f1", "verdict": "wrong", "factual_error": True, "fe_type": "manual_fact"},
                                        {"id": "f2", "verdict": "partial", "factual_error": True},
                                        {"id": "s1", "verdict": "correct", "factual_error": False},
                                        {"id": "s2", "verdict": "no_answer_bad", "factual_error": False},
                                        {"id": "s3", "verdict": "no_answer_ok", "factual_error": False}])
        j2 = self.verdicts("J2.jsonl", [{"id": "f1", "factual_error": True}, {"id": "f2", "factual_error": False},
                                        {"id": "s1", "factual_error": True}])
        r1 = self.verdicts("R1.jsonl", [{"id": "s2", "verdict": "wrong", "factual_error": True, "high_risk_error": True},
                                        {"id": "f3", "verdict": "no_answer_ok", "factual_error": False}])
        rep = self.report("--verdicts", j1, j2, "--reference-verdicts", r1)
        fact = rep["versions"]["chosen"]["judged"]["sealed_fact"]
        self.assertEqual((fact["factual_errors_confirmed"], fact["factual_errors_pending_one_judge"]), (["f1"], ["f2"]))
        self.assertEqual(fact["high_risk_errors"], ["f1"])  # f1 carries a risk: note
        # f2 partial, f4 a sales hand-off on ABSTAIN gold (item 9), f5 abstained; not f1 (wrong) nor f3 (answered a CLARIFY)
        self.assertEqual(fact["answered"], 3)
        self.assertEqual((fact["n"], fact["not_run"]), (6, 1))  # the set, not the rows run: f6 counts as not answered
        self.assertEqual((rep["versions"]["chosen"]["judged"]["sealed_scenario"]["clarify"]["n"],
                          rep["versions"]["chosen"]["judged"]["sealed_scenario"]["clarify"]["not_run"]), (1, 1))
        self.assertEqual(fact["without_verdict"], ["f3", "f4", "f5"])
        scen = rep["versions"]["chosen"]["judged"]["sealed_scenario"]
        self.assertEqual((scen["all"]["verdicts"]["no_answer_bad"], scen["no_data"]["verdicts"]["no_answer_bad"]), (1, 1))
        self.assertEqual(scen["selection"]["factual_errors_pending_one_judge"], ["s1"])  # flagged by the second file only
        ref = rep["versions"]["reference"]["judged"]
        self.assertEqual(ref["sealed_fact"]["factual_errors_confirmed"], ["f1"])  # same reply: the chosen version's verdict
        self.assertEqual(ref["sealed_scenario"]["no_data"]["factual_errors_pending_one_judge"], ["s2"])  # one reference file
        # s2: a judge's high-risk flag on a question without a risk: mark is listed apart, not counted
        self.assertEqual((ref["sealed_scenario"]["no_data"]["high_risk_errors"],
                          ref["sealed_scenario"]["no_data"]["high_risk_flag_without_risk_mark"]), ([], ["s2"]))
        self.assertEqual(ref["sealed_fact"]["answered"], 4)  # the reference asks back on f3
        self.assertEqual(ref["sealed_fact"]["without_verdict"], ["f4", "f5"])  # f3: its own verdict from R1

    def test_bad_verdict_rows_are_refused(self):
        for rows, msg in (([{"id": "f1", "verdict": "incomplete", "factual_error": False}], "verdicts outside"),
                          ([{"id": "s4", "verdict": "correct", "factual_error": False}], r"not in the run: \['s4'\]"),
                          ([{"id": "f1", "verdict": "correct"}, {"id": "f1", "verdict": "correct"}], "repeated")):
            with self.subTest(msg=msg), self.assertRaisesRegex(SystemExit, msg):
                self.report("--verdicts", self.verdicts("bad.jsonl", rows))

    def test_the_question_files_must_be_the_ones_the_run_recorded_and_the_commit_is_reported(self):
        self.assertEqual(self.report()["commit"], "c0ffee")
        scen = self.d / "sealed" / "q" / "scen.jsonl"
        scen.write_text(scen.read_text().replace("invented scenario four", "invented scenario 4"))  # edited after the run
        with self.assertRaisesRegex(SystemExit, "not the ones the run recorded"):
            self.report()
        (self.run / "provenance.json").unlink()
        with self.assertRaisesRegex(SystemExit, "not the ones the run recorded"):
            self.report()

    def test_a_folder_without_matrix_jsonl_is_refused_and_no_judge_file_is_written(self):
        (self.run / "matrix.jsonl").unlink()
        with self.assertRaisesRegex(SystemExit, "has no matrix.jsonl"):
            self.report()
        self.assertFalse((self.d / "sealed" / "run" / "judge").exists())

    def test_a_dev_run_is_not_read_as_the_sealed_session(self):
        (self.run / "matrix.jsonl").write_text(json.dumps({"id": "mvp3-001", "set": "dev150", "step": "flow", "reply": {}, "wall_s": 1}) + "\n")
        with self.assertRaisesRegex(SystemExit, "rows of other sets"):
            self.report()


if __name__ == "__main__":
    unittest.main()
