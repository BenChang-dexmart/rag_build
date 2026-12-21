"""Flow-1 step 2, CPU: the single entry (flow.py). No model, no network: the controller call and the further step are
replaced; what is tested is which step runs, what reply comes back, and that every controller failure keeps the fact
reply."""
from __future__ import annotations

import json
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("DEXRAG_MVP", "3")

import flow  # noqa: E402
import mvp4  # noqa: E402
import reason  # noqa: E402

ANSWER = {"status": "answer", "reply": "額定電流為 8 A。", "model": "m",
          "claims": [{"text": "額定電流為 8 A。", "title": "M1 手冊", "doc_id": "m1-um-zh", "pages": [12, 12], "quote": "8 A"}],
          "timings": {"retrieval_s": 1.0, "llm_s": 2.0, "total_s": 3.0}}
ABSTAIN = {"status": "abstain", "reply": mvp4.ABSTAIN["zh"], "claims": [], "model": "m", "timings": {"total_s": 1.0}}
CLARIFY = {"status": "clarify", "reply": mvp4.CLARIFY["zh"], "claims": [], "model": "m", "timings": {"total_s": 0.1}}


class Engine:
    model_name = llm_model = "m"
    llm_url = "http://127.0.0.1:1"
    replay = None

    def __init__(self, fact: dict):
        self.fact = fact

    def _ask_fact(self, question: str) -> dict:
        return dict(self.fact)


def run(fact: dict, controller, question: str = "M1 額定電流多少？"):
    """flow.ask with the controller's raw output (a str, or an exception to raise) and a recording further step."""
    seen = {}

    def endpoint(messages, schema, url, model, template=None, **kw):
        seen["messages"], seen["schema"], seen["kw"] = messages, schema, kw
        if isinstance(controller, BaseException):
            raise controller
        return controller

    def ask_live(engine, q, gold=None, **kw):
        seen["live"] = kw
        return {"status": "answer", "route": kw["forced"][0], "reply": "further", "claims": [],
                "timings": {"route_s": 0.0, "total_s": 40.0}, "model": "m"}

    with patch.object(reason, "endpoint_llm", endpoint), patch.object(reason, "ask_live", ask_live):
        return flow.ask(Engine(fact), question), seen


def ctl(nxt: str) -> str:
    return json.dumps({"reason": "because", "next": nxt})


class FlowTest(unittest.TestCase):
    def test_finish_is_the_fact_reply_with_the_choice_recorded(self):
        reply, seen = run(ANSWER, ctl("finish"))
        self.assertEqual({k: reply[k] for k in ("status", "reply", "claims")}, {k: ANSWER[k] for k in ("status", "reply", "claims")})
        self.assertEqual(reply["flow"], {"next": "finish", "reason": "because"})
        self.assertNotIn("live", seen)
        self.assertEqual(reply["timings"]["fact_s"], 3.0)
        self.assertEqual(seen["kw"], {})  # as measured: temperature 0, seed 0, thinking off are endpoint_llm's defaults
        self.assertEqual(seen["schema"]["properties"]["next"]["enum"], [*flow.CHOICES, "ask_condition"])

    def test_the_controller_sees_the_question_the_status_and_the_claims(self):
        _, seen = run(ANSWER, ctl("finish"))
        user = seen["messages"][1]["content"]
        for part in ("Question: M1 額定電流多少？", "Fact route status: answer", "1. 額定電流為 8 A。 [M1 手冊 p.12-12]"):
            self.assertIn(part, user)
        self.assertIn("(none)", flow.messages("q", ABSTAIN)[1]["content"])

    def test_each_further_choice_runs_its_route_once_and_keeps_the_fact_result(self):
        for choice, route in (("diagnosis", "reasoning"), ("sizing", "reasoning"), ("selection", "selection")):
            reply, seen = run(ANSWER, ctl(choice))
            self.assertEqual(seen["live"], {"graph2_enabled": True, "forced": (route, False)})
            self.assertEqual((reply["reply"], reply["flow"]["next"]), ("further", choice))
            self.assertEqual(reply["fact"], {k: ANSWER[k] for k in ("status", "reply", "claims")})
            self.assertEqual(reply["timings"]["fact_s"], 3.0)

    def test_a_further_step_without_an_answer_keeps_an_answered_or_asked_back_fact_reply(self):
        # item 13 (Fable 11-11): fact answer or clarify -> the fact reply; fact abstain -> the further step's reply
        seen = []

        def ask_live(engine, q, gold=None, **kw):
            seen.append(q)
            return {"status": "abstain", "route": "selection", "reply": reason.handoff(q), "claims": []}

        asked = {**CLARIFY, "state": {"pending": "q", "candidates": ["M1", "DEV"]}}
        for reference in (False, True):  # the rule holds for the chosen version and the reference
            for fact, kept in ((ANSWER, True), (asked, True), (ABSTAIN, False)):
                with patch.object(reason, "endpoint_llm", lambda *a, **k: ctl("selection")), patch.object(reason, "ask_live", ask_live):
                    reply = flow.ask(Engine(fact), "q", reference=reference)
                want = (fact["status"], fact["reply"]) if kept else ("abstain", reason.handoff("q"))
                self.assertEqual((reply["status"], reply["reply"]), want)
                self.assertEqual(reply["flow"]["next"], "selection")
                self.assertEqual("fact reply kept" in reply["flow"]["reason"], kept)
                self.assertEqual(reply.get("state"), fact.get("state"))  # the ask-back keeps its candidates
                self.assertEqual("fact" in reply, not kept)
        self.assertEqual(len(seen), 6)

    def test_a_final_selection_hand_off_replaces_the_fact_reply(self):
        # PM 2026-11-24 (Select-2 review): a condition the spec table cannot check makes the selection hand-off final;
        # the fact reply, which may answer on part of the conditions, does not replace it (item 13 amended here only)
        final = {"status": "abstain", "route": "selection", "reply": "規格表沒有比對到「STO」這個條件", "claims": [],
                 "final": True}
        asked = {**CLARIFY, "state": {"pending": "q", "candidates": ["M1", "DEV"]}}
        for fact in (asked, ABSTAIN):
            with patch.object(reason, "endpoint_llm", lambda *a, **k: ctl("selection")), \
                    patch.object(reason, "ask_live", lambda *a, **k: dict(final)):
                reply = flow.ask(Engine(fact), "q")
            self.assertEqual((reply["status"], reply["reply"]), ("abstain", final["reply"]))
            self.assertNotIn("fact reply kept", reply["flow"]["reason"])
            self.assertEqual(reply["fact"]["status"], fact["status"])

    def test_a_final_selection_hand_off_never_replaces_a_fact_answer(self):
        # PM 2026-11-24 (Select-3 review, operator: fact lookup first): the fact route's answer stands
        final = {"status": "abstain", "route": "selection", "reply": "規格表沒有比對到「STO」這個條件", "claims": [],
                 "final": True}
        with patch.object(reason, "endpoint_llm", lambda *a, **k: ctl("selection")), \
                patch.object(reason, "ask_live", lambda *a, **k: dict(final)):
            reply = flow.ask(Engine(ANSWER), "q")
        self.assertEqual((reply["status"], reply["reply"]), ("answer", ANSWER["reply"]))
        self.assertIn("fact reply kept", reply["flow"]["reason"])

    def test_a_further_step_that_raises_keeps_the_fact_reply_whatever_it_was(self):
        def ask_live(engine, q, gold=None, **kw):
            raise TimeoutError("the further step's LLM call timed out")

        for fact in (ANSWER, ABSTAIN):
            with patch.object(reason, "endpoint_llm", lambda *a, **k: ctl("diagnosis")), patch.object(reason, "ask_live", ask_live):
                reply = flow.ask(Engine(fact), "q")
            self.assertEqual((reply["status"], reply["reply"]), (fact["status"], fact["reply"]))
            self.assertIn("further step failed (TimeoutError)", reply["flow"]["reason"])
            self.assertNotIn("fact", reply)

    def test_a_rule_that_cannot_be_evaluated_does_not_fire(self):
        with patch.object(reason, "named_products", side_effect=RuntimeError("graph file unreadable")):
            self.assertFalse(flow.alarm_lookup(Engine(ABSTAIN), "M1 警報 4", ABSTAIN))

    def test_a_controller_that_fails_keeps_the_fact_reply(self):
        for bad, why in (("not json", "parse_failed"), (json.dumps({"reason": "x", "next": "escalate"}), "parse_failed"),
                         (OSError("refused"), "controller_failed"), (TimeoutError(), "controller_failed"),
                         (KeyError("choices"), "controller_failed"), (TypeError("content is None"), "controller_failed"),
                         (__import__("http.client").client.IncompleteRead(b""), "controller_failed")):
            reply, seen = run(ANSWER, bad)
            self.assertEqual((reply["status"], reply["reply"], reply["flow"]["reason"]), ("answer", ANSWER["reply"], why))
            self.assertNotIn("live", seen)

    def test_business_adds_the_sales_line_to_an_answer_and_replaces_a_non_answer(self):
        q = "M1 額定電流多少？報價多少？"
        reply, _ = run(ANSWER, ctl("business"), q)
        self.assertEqual((reply["status"], reply["reply"]), ("answer", ANSWER["reply"] + "\n" + reason.routing_reply(q)))
        self.assertEqual(reply["claims"], ANSWER["claims"])
        reply, _ = run(ABSTAIN, ctl("business"), q)
        self.assertEqual((reply["status"], reply.get("route"), reply["reply"], reply["claims"]),
                         ("answer", "business", reason.routing_reply(q), []))

    @patch.dict(os.environ, {"DEXRAG_S1": "0"})  # the pre-S1 path (S1 is on by default since S4; test_s1_gate.py covers it)
    def test_ask_product_and_handoff_on_a_non_answer_use_the_fact_routes_wordings(self):
        reply, _ = run(ABSTAIN, ctl("ask_product"))
        self.assertEqual((reply["status"], reply["reply"], reply["claims"]), ("clarify", mvp4.CLARIFY["zh"], []))
        reply, _ = run(CLARIFY, ctl("handoff"), "Can you guarantee EMC certification?")
        self.assertEqual((reply["status"], reply["reply"]), ("abstain", mvp4.ABSTAIN["en"]))
        reply, _ = run(ABSTAIN, ctl("handoff"))
        self.assertEqual((reply["status"], reply["reply"]), ("abstain", ABSTAIN["reply"]))
        kept = {**CLARIFY, "state": {"pending": "q", "candidates": ["M1", "DEV"]}}
        reply, _ = run(kept, ctl("ask_product"))
        self.assertEqual(reply["state"], kept["state"])  # the fact route's own ask-back, with its candidates, is kept

    def test_ask_product_and_handoff_never_replace_an_answered_fact_reply(self):
        reply, _ = run(ANSWER, ctl("ask_product"))
        self.assertEqual((reply["status"], reply["reply"], reply["claims"], reply["flow"]["next"]),
                         ("answer", ANSWER["reply"], ANSWER["claims"], "ask_product"))
        for q, lg in (("M1 額定電流多少？", "zh"), ("What is the M1 rated current?", "en")):
            reply, _ = run(ANSWER, ctl("handoff"), q)
            self.assertEqual((reply["status"], reply["reply"], reply["claims"], reply["flow"]["next"]),
                             ("answer", ANSWER["reply"] + "\n" + flow.HANDOFF_LINE[lg], ANSWER["claims"], "handoff"))
        self.assertEqual(flow.HANDOFF_LINE, {"zh": "這部分需要工程部確認，建議轉給工程部。",
                                             "en": "This part needs confirmation from our engineering team."})

    def test_a_given_fact_reply_and_choice_are_used_as_they_are(self):
        engine = Engine(ANSWER)
        engine._ask_fact = lambda q: self.fail("the fact route ran again")
        with patch.object(reason, "endpoint_llm", side_effect=AssertionError("the controller was asked again")):
            reply = flow.ask(engine, "q", fact=ABSTAIN, ctl={"next": "handoff", "reason": "given", "raw": "x"})
        self.assertEqual((reply["status"], reply["reply"], reply["flow"]), ("abstain", ABSTAIN["reply"], {"next": "handoff", "reason": "given"}))
        with patch.object(reason, "endpoint_llm", lambda *a, **k: ctl("handoff")):
            self.assertEqual(flow.choose(Engine(ANSWER), "q", ANSWER), {"next": "handoff", "reason": "because"})
            reply = flow.ask(engine, "q", fact=ANSWER)  # no choice given: the controller runs on the given fact reply
        self.assertEqual(reply["flow"], {"next": "handoff", "reason": "because"})

    def test_a_replay_engine_answers_from_the_fact_route_alone(self):
        engine = Engine(ANSWER)
        engine.replay = object()
        with patch.object(reason, "endpoint_llm", side_effect=AssertionError("no model behind a replay engine")):
            self.assertEqual(flow.ask(engine, "q"), ANSWER)

    def test_the_prompts_are_the_measured_versions(self):
        import hashlib
        self.assertEqual(hashlib.sha256(flow.PROMPT.read_bytes()).hexdigest(),  # v1, the reference
                         "6d3499baa9447eb0134bc726d6a78eba3cf29f9897f4b29c321f611da15dd4d4")
        self.assertEqual(hashlib.sha256(flow.PROMPT_V2.read_bytes()).hexdigest(),  # v2, what v3 is compared with
                         "46a91dd9ec3326e6bda0112032238fb22800ea209c939395c8dbe08558bed055")


class AskConditionTest(unittest.TestCase):
    """Fix round, item 甲: a fact answer that holds only for a case the question leaves open gets one fixed line."""
    EN = {**ANSWER, "reply": "The rated current is 8 A."}

    def test_the_answer_is_kept_word_for_word_with_one_line_after_it(self):
        for fact, q, lg in ((ANSWER, "額定電流多少？", "zh"), (self.EN, "What is the rated current?", "en")):
            for env in ({"DEXRAG_HR": "0"}, {"DEXRAG_HR": "1"}):
                import hr
                with patch.dict(os.environ, env), patch.object(hr, "apply", lambda reply, lang: reply):
                    reply, seen = run(fact, ctl("ask_condition"), q)
                self.assertEqual(reply["reply"].split("\n"), [fact["reply"], flow.CONDITION_LINE[lg]])
                self.assertEqual((reply["status"], reply["claims"], reply["flow"]),
                                 ("answer", ANSWER["claims"], {"next": "ask_condition", "reason": "because"}))
                self.assertNotIn("live", seen)

    def test_the_ask_back_keeps_the_question_and_the_next_turn_answers_it(self):
        from demo.server import resolve_followup_question
        first = "ZX-100 的通訊線最長多少？"
        with patch.object(flow, "alarm_lookup", lambda *a: False):
            reply, _ = run(ANSWER, ctl("ask_condition"), first)
        self.assertEqual(reply["state"], {"pending": first, "candidates": [], "inferred": False})
        asked = []
        engine = Engine(ANSWER)
        engine._ask_fact = lambda q: asked.append(q) or dict(ANSWER)
        with patch.object(reason, "endpoint_llm", lambda *a, **k: ctl("finish")), \
                patch.object(flow, "alarm_lookup", lambda *a: False):
            second = flow.ask(engine, resolve_followup_question("RS-485", reply["state"], engine))
        self.assertEqual(asked, ["RS-485 " + first])  # the condition word alone is joined to the question asked back
        self.assertNotIn("state", second)

    def test_the_state_passes_the_service_check(self):
        state = flow.fixed("ask_condition", "q", ANSWER)["state"]
        types = {"pending": str, "candidates": list, "inferred": bool}  # deploy/app.py state_ok
        self.assertTrue(all(isinstance(v, types[k]) for k, v in state.items()))

    def test_the_line_states_no_number(self):
        for line in flow.CONDITION_LINE.values():
            self.assertNotRegex(line, r"[0-9\n]")

    def test_without_a_fact_answer_it_is_finish(self):
        for fact in (ABSTAIN, {**CLARIFY, "state": {"pending": "q"}}):
            with patch.object(flow, "alarm_lookup", lambda *a: False):
                reply, _ = run(fact, ctl("ask_condition"))
            self.assertEqual((reply["status"], reply["reply"], reply["flow"]["next"]), (fact["status"], fact["reply"], "finish"))
            with patch.object(flow, "alarm_lookup", lambda *a: True):  # the rule reads it as finish too
                self.assertEqual(run(fact, ctl("ask_condition"))[0]["flow"]["next"], "diagnosis")
            self.assertIs(flow.fixed("ask_condition", "q", fact), fact)

    def test_the_earlier_prompts_do_not_have_the_choice(self):
        with patch.object(reason, "endpoint_llm", lambda *a, **k: ctl("ask_condition")):
            for prompt, want in ((flow.PROMPT, "finish"), (flow.PROMPT_V2, "finish"), (flow.PROMPT_V3, "ask_condition")):
                self.assertEqual(flow.control(Engine(ANSWER), "q", ANSWER, prompt)["next"], want)
                self.assertEqual("ask_condition" in prompt.read_text("utf-8"), want == "ask_condition")

    def test_the_hand_off_still_checks_the_reply(self):
        import hr
        with patch.dict(os.environ, {"DEXRAG_HR": "1"}), \
                patch.object(hr, "apply", lambda reply, lg: {"status": "abstain", "handoff": {}} if "flow" in reply else reply):
            self.assertIn("handoff", run(ANSWER, ctl("ask_condition"))[0])


class V2Test(unittest.TestCase):
    def test_the_default_is_v3_and_reference_is_v1(self):
        seen = []
        with patch.object(reason, "endpoint_llm", lambda m, *a, **k: seen.append(m[0]["content"]) or ctl("finish")), \
                patch.object(flow, "alarm_lookup", lambda *a: False):
            flow.ask(Engine(ANSWER), "q")
            flow.ask(Engine(ANSWER), "q", reference=True)
        self.assertEqual(seen, [flow.PROMPT_V3.read_text("utf-8"), flow.PROMPT.read_text("utf-8")])
        self.assertIn("It needs no product", seen[0])
        self.assertNotIn("It needs no product", seen[1])

    def test_the_service_entry_runs_v3(self):
        from demo.server import DemoEngine
        engine = DemoEngine.__new__(DemoEngine)
        engine.model_name = engine.llm_model = "m"
        engine.llm_url = "http://127.0.0.1:1"
        engine._ask_fact = lambda q: dict(ANSWER)
        seen = []
        with patch.dict(os.environ), patch.object(flow, "alarm_lookup", lambda *a: False), \
                patch.object(reason, "endpoint_llm", lambda m, *a, **k: seen.append(m[0]["content"]) or ctl("finish")):
            os.environ.pop("DEXRAG_REASON", None)
            engine.ask("q")
        self.assertEqual(seen, [flow.PROMPT_V3.read_text("utf-8")])

    def test_the_service_sends_an_unanswered_alarm_lookup_to_the_graph_step_and_v1_does_not(self):
        import graph1
        q = "M1 的 ALM-LED 閃 4 次是什麼原因？"
        with patch.object(reason, "named_products", lambda question, engine=None: ["M1"]), \
                patch.object(graph1, "link", lambda question, products: ["blink:4", "alarm:4"]):
            with patch.object(reason, "endpoint_llm", lambda *a, **k: ctl("finish")):  # v1: as measured
                self.assertEqual(flow.ask(Engine(ABSTAIN), q, reference=True)["flow"]["next"], "finish")
            for fact, choice, want in ((ABSTAIN, "finish", "diagnosis"), (ANSWER, "finish", "finish"),
                                       (ABSTAIN, "handoff", "handoff")):
                with patch.object(reason, "endpoint_llm", lambda *a, **k: ctl(choice)), \
                        patch.object(reason, "ask_live", lambda e, question, **kw: {"status": "answer", "reply": "x", "claims": []}):
                    self.assertEqual(flow.ask(Engine(fact), q)["flow"]["next"], want)
        with patch.object(reason, "named_products", lambda question, engine=None: []), \
                patch.object(graph1, "link", lambda question, products: ["alarm:4"]):
            self.assertFalse(flow.alarm_lookup(Engine(ABSTAIN), q, ABSTAIN))  # no product named: not a lookup
        with patch.object(reason, "named_products", lambda question, engine=None: ["M1"]), \
                patch.object(graph1, "link", lambda question, products: ["param:01-10"]):
            self.assertFalse(flow.alarm_lookup(Engine(ABSTAIN), q, ABSTAIN))


class LookupOnlyTest(unittest.TestCase):
    """The release (DEXRAG_HR=1) looks up only (PLAN 9.20): selection, sizing and diagnosis run no further step and go to
    a person. hr.apply is taken out here: which tables it holds back is eval/h1's test."""
    STEPS = ("selection", "sizing", "diagnosis")
    ASKED = {**CLARIFY, "state": {"pending": "q", "candidates": ["M1", "DEV"]}}

    def ask(self, fact, choice, question="M1 額定電流多少？"):
        import hr
        with patch.dict(os.environ, {"DEXRAG_HR": "1"}), patch.object(hr, "apply", lambda reply, lg: reply), \
                patch.object(reason, "ask_live", side_effect=AssertionError("a further step ran")) as live:
            reply = flow.ask(Engine(fact), question, fact=dict(fact), ctl={"next": choice, "reason": "because"})
        self.assertEqual(live.call_count, 0)
        self.assertTrue(reply["flow"]["reason"].startswith("because"))
        self.assertIn(choice, reply["flow"]["reason"])  # the record still says what the controller chose
        return reply

    def test_an_answer_is_kept_with_the_hand_off_line(self):
        for choice in self.STEPS:
            for q, lg in (("M1 額定電流多少？", "zh"), ("What is the M1 rated current?", "en")):
                reply = self.ask(ANSWER, choice, q)
                self.assertEqual((reply["status"], reply["reply"], reply["claims"]),
                                 ("answer", ANSWER["reply"] + "\n" + flow.HANDOFF_LINE[lg], ANSWER["claims"]))
                self.assertEqual(reply["flow"]["next"], "handoff")  # deploy/tickets.py ticket_offer: engineering

    def test_an_ask_back_is_kept_as_it_is(self):
        for choice in self.STEPS:
            reply = self.ask(self.ASKED, choice)
            self.assertEqual({k: reply[k] for k in ("status", "reply", "claims", "state")},
                             {k: self.ASKED[k] for k in ("status", "reply", "claims", "state")})
            self.assertEqual(reply["flow"]["next"], "ask_product")

    def test_an_abstain_is_kept_and_handed_off(self):
        for choice in self.STEPS:
            reply = self.ask(ABSTAIN, choice)
            self.assertEqual((reply["status"], reply["reply"], reply["claims"]), ("abstain", ABSTAIN["reply"], []))
            self.assertEqual(reply["flow"]["next"], "handoff")

    def test_a_diagnosis_the_alarm_rule_chose_runs_no_step_either(self):
        import hr
        for fact, nxt in ((ABSTAIN, "handoff"), (self.ASKED, "ask_product")):
            with patch.dict(os.environ, {"DEXRAG_HR": "1"}), patch.object(hr, "apply", lambda reply, lg: reply), \
                    patch.object(flow, "alarm_lookup", lambda *a: True), \
                    patch.object(reason, "endpoint_llm", lambda *a, **k: ctl("finish")), \
                    patch.object(reason, "ask_live", side_effect=AssertionError("a further step ran")):
                reply = flow.ask(Engine(fact), "M1 警報 4")
            self.assertEqual((reply["status"], reply["reply"], reply["flow"]["next"]), (fact["status"], fact["reply"], nxt))
            self.assertIn("diagnosis", reply["flow"]["reason"])

    def test_the_other_choices_are_untouched(self):
        import hr
        for choice in ("finish", "ask_product", "handoff", "business"):
            for fact in (ANSWER, self.ASKED, ABSTAIN):
                got = []
                for env in ({"DEXRAG_HR": "1"}, {"DEXRAG_HR": "0"}):
                    with patch.dict(os.environ, env), patch.object(hr, "apply", lambda reply, lg: reply):
                        reply = flow.ask(Engine(fact), "q", fact=dict(fact), ctl={"next": choice, "reason": "because"})
                    got.append({k: v for k, v in reply.items() if k != "timings"})
                self.assertEqual(got[0], got[1])

    def test_without_the_switch_the_further_step_runs(self):
        for choice in self.STEPS:
            with patch.dict(os.environ):
                os.environ.pop("DEXRAG_HR", None)
                reply, seen = run(ANSWER, ctl(choice))
            self.assertIn("live", seen)
            self.assertEqual((reply["reply"], reply["flow"]), ("further", {"next": choice, "reason": "because"}))


class ForcedRouteTest(unittest.TestCase):
    def test_ask_live_with_a_forced_route_does_not_ask_the_classifier(self):
        class Stop(Exception):
            pass

        def boom(question, llm):
            raise AssertionError("the classifier was asked")

        def routing(question):
            raise Stop

        with patch.object(reason, "route", boom), patch.object(reason, "routing_reply", routing):
            with self.assertRaises(Stop):  # the business branch is the first thing after the route is known
                reason.ask_live(Engine(ANSWER), "報價多少？", forced=("business", False))


class EntryTest(unittest.TestCase):
    def test_no_mode_is_the_flow_and_a_mode_forces_a_path(self):
        from demo.server import DemoEngine
        engine = DemoEngine.__new__(DemoEngine)
        engine._ask_fact = lambda q: {"path": "fact"}
        with patch.dict(os.environ), patch.object(flow, "ask", lambda e, q: {"path": "flow"}), \
                patch.object(reason, "ask_live", lambda e, q, **kw: {"path": "think"}):
            os.environ.pop("DEXRAG_REASON", None)
            self.assertEqual([engine.ask("q", mode=m)["path"] for m in (None, "general", "think")], ["flow", "fact", "think"])
            with self.assertRaises(ValueError):
                engine.ask("q", mode="auto")


if __name__ == "__main__":
    unittest.main()
