"""Truth-1 T6 (reviews/2026-11-23-fable-Truth1-spec.md): CPU, no model; every LLM is a fake.
Fixed data: rd-023's two fact-route claims as the Flow-1 step 2 session stored them (gpu_job/flow1s2/out/matrix.jsonl,
id rd-023, step flow, fact.claims); the verdicts here are given, T7 measures what the model says."""
from __future__ import annotations

import json
import os
import threading
import unittest
from unittest.mock import patch

os.environ.setdefault("DEXRAG_MVP", "3")

import mvp4  # noqa: E402
import reason  # noqa: E402
import truth_check  # noqa: E402
from demo.server import DemoEngine  # noqa: E402
from test_answer1 import OMS2, OMS2_CLAIM, RULE, SYNC, SYNC_CLAIM, engine  # noqa: E402

RD023_Q = ("On a packaging line, the M1 speed exceeds its configured limit and alarm 12 appears. "
           "What should we check before increasing the limit?")
RD023 = [{"text": "Alarm 12 indicates an overspeed condition where the motor speed exceeds the set upper limit.",
          "doc_id": "m1-um-zh", "pages": [24, 24], "cite": ["m1-um-zh", 24, 24],
          "quote": "閃爍12次 | 12 | 過速度 | 馬達轉速超過所設定的上限。"},
         {"text": "The speed upper limit is configured by parameter 02-01 Maximum Speed.",
          "doc_id": "m1-um-en", "pages": [16, 16], "cite": ["m1-um-en", 16, 16],
          "quote": "02-01             Speed limit                       0200h        3E00h        Only when parameters "
                   "01-12 / 01-28 is valid when it     3,000         C           S\nis 0, 2 or 3.\n100~10,000 r/min."}]


def judge(*verdicts, calls: list | None = None):
    def llm(messages, schema):
        if calls is not None:
            calls.append((messages, schema))
        return json.dumps({"verdicts": [{"index": i, "verdict": v} for i, v in enumerate(verdicts, 1)]})
    return llm


def fact_answer() -> dict:
    """rd-023's fact reply as mvp4.answer builds it (render of the two claims, detailed layout)."""
    claims = [dict(c) for c in RD023]
    return {"status": "answer", "reply": mvp4.render("en", claims, "detailed"), "claims": claims, "dropped": [],
            "answer_type": "detailed", "layout": "detailed"}


class Verify(unittest.TestCase):
    def test_one_call_carries_question_every_claim_and_quote(self):
        calls = []
        self.assertEqual(truth_check.verify(judge("yes", "partial", calls=calls), RD023_Q, RD023), ["yes", "partial"])
        self.assertEqual(len(calls), 1)
        messages, schema = calls[0]
        self.assertIs(schema, truth_check.SCHEMA)
        user = json.loads(messages[1]["content"])
        self.assertEqual(user["question"], RD023_Q)
        self.assertEqual([s["statement"] for s in user["statements"]], [c["text"] for c in RD023])
        self.assertEqual([s["quote"] for s in user["statements"]], [c["quote"] for c in RD023])
        self.assertNotIn("02-01", messages[0]["content"])  # the prompt names no dev item

    def test_language_pairs(self):
        self.assertEqual([truth_check.lang_pair(c) for c in RD023], ["en/zh", "en/en"])


class Apply(unittest.TestCase):
    """The six cases of T6 (case 6 = Reasoning and Switch below)."""

    def test_1_all_yes_is_the_reply_without_the_check(self):
        before = fact_answer()
        got = truth_check.apply(RD023_Q, before, judge("yes", "yes"))
        self.assertEqual({k: v for k, v in got.items() if k != "truth"}, before)
        self.assertEqual(got["truth"]["status"], "ok")

    def test_2_a_no_claim_leaves_the_reply_and_its_citation(self):
        got = truth_check.apply(RD023_Q, fact_answer(), judge("yes", "no"))
        self.assertEqual(got["status"], "answer")
        self.assertEqual([c["text"] for c in got["claims"]], [RD023[0]["text"]])
        self.assertEqual(got["dropped"][-1]["reason"], "truth: no")
        self.assertNotIn("02-01", got["reply"])
        self.assertNotIn("p. 16", got["reply"])
        self.assertEqual(got["reply"], mvp4.render("en", [RD023[0]], "concise"))

    def test_3_partial_is_an_inference_line_after_the_facts(self):
        got = truth_check.apply(RD023_Q, fact_answer(), judge("yes", "partial"))
        self.assertEqual(got["status"], "answer")
        self.assertEqual([c.get("inferred", False) for c in got["claims"]], [False, True])
        lines = got["reply"].split("\n")
        self.assertTrue(lines[0].startswith(RD023[0]["text"]))
        self.assertTrue(lines[-1].startswith("Inference (not stated in the manual): " + RD023[1]["text"]))
        self.assertIn("p. 16", lines[-1])
        self.assertEqual(sum(l.startswith("Inference") for l in lines), 1)
        zh = truth_check.apply("警報 12 的上限是哪個參數？", fact_answer(), judge("yes", "partial"))
        self.assertIn("推論（手冊未直接寫明）：" + RD023[1]["text"], zh["reply"])

    def test_4_no_yes_abstains_strict_and_lenient_keeps_inferences(self):
        got = truth_check.apply(RD023_Q, fact_answer(), judge("no", "no"), "lenient")
        self.assertEqual((got["status"], got["reply"], got["claims"]), ("abstain", mvp4.ABSTAIN["en"], []))
        strict = truth_check.apply(RD023_Q, fact_answer(), judge("partial", "no"), "strict")
        self.assertEqual((strict["status"], strict["reply"]), ("abstain", mvp4.ABSTAIN["en"]))
        self.assertEqual([d["reason"] for d in strict["dropped"]], ["truth: no", "truth: partial"])
        lenient = truth_check.apply(RD023_Q, fact_answer(), judge("partial", "no"), "lenient")
        self.assertEqual(lenient["status"], "answer")
        self.assertEqual(lenient["reply"].split("\n")[0], "Inference (not stated in the manual): " + RD023[0]["text"]
                         + "（" + mvp4.where("en", *RD023[0]["cite"]) + "）")
        self.assertEqual([c["inferred"] for c in lenient["claims"]], [True])

    def test_4_rule_switch(self):
        with patch.dict(os.environ, {"DEXRAG_TRUTH1_RULE": "lenient"}):
            self.assertEqual(truth_check.rule(), "lenient")
        for value in ("", "LENIENT", "off"):
            with patch.dict(os.environ, {"DEXRAG_TRUTH1_RULE": value}):
                self.assertEqual(truth_check.rule(), "strict")

    def test_5_a_failed_check_keeps_the_reply(self):
        def down(messages, schema):
            raise TimeoutError
        cases = {"call": down, "parse": lambda m, s: "not json", "count": judge("yes"),
                 "count ": lambda m, s: json.dumps({"verdicts": [{"index": 1, "verdict": "yes"}, {"index": 1, "verdict": "no"}]})}
        for kind, llm in cases.items():
            before = fact_answer()
            got = truth_check.apply(RD023_Q, before, llm)
            self.assertEqual({k: v for k, v in got.items() if k != "truth"}, before, kind)
            self.assertEqual((got["truth"]["status"], got["truth"]["error"]), ("failed", kind.strip()))


class Reasoning(unittest.TestCase):
    def test_6_an_inferred_claim_is_no_manual_evidence_and_no_premise(self):
        fact, guess = dict(RD023[0]), dict(RD023[1], inferred=True)
        obj = {"facts": [], "principles": [], "calc": None, "advice": [
            {"text": "Check the configured speed limit parameter.", "premises": [2], "product": "m1",
             "conditions": "alarm 12", "kind": "check_item"}]}
        seen = []

        class LLM:
            def __call__(self, messages, schema):
                seen.append(messages)
                return json.dumps(obj if schema is not reason.VERDICT_SCHEMA else {"verdict": "yes"})
        with patch.object(reason, "evidence", return_value=[]):
            got = reason.reasoning(RD023_Q, LLM(), [], ["m1"], verified_claims=[fact, guess])
        self.assertEqual([c["text"] for c in got["claims"]], [fact["text"]])
        self.assertNotIn(guess["text"], got.get("reply", ""))
        self.assertEqual(got.get("advice", []), [])
        self.assertTrue(all(guess["text"] not in m["content"] for msgs in seen for m in msgs))


def two_claim_engine(llm_verdicts=None, calls=None, replay=None):
    out = json.dumps({"status": "answer", "answer_type": "detailed", "claims": [
        OMS2_CLAIM | {"passage": 1}, SYNC_CLAIM | {"passage": 2}]}, ensure_ascii=False)
    e = engine([OMS2, SYNC], out)
    if llm_verdicts is not None:
        e.truth_llm = judge(*llm_verdicts, calls=calls)
    e.replay = replay
    return e


Q = "OMS2 的額定供電電壓是多少？"


class Switch(unittest.TestCase):
    """DEXRAG_TRUTH1 off: _ask_fact as before, no new key; on: the check runs inside _ask_fact."""

    def ask(self, env: dict, **kw) -> dict:
        with patch.dict(os.environ, env):
            os.environ.pop("DEXRAG_TRUTH1", None) if "DEXRAG_TRUTH1" not in env else None
            got = two_claim_engine(**kw)._ask_fact(Q)
        got.pop("timings")
        return got

    def test_off_unset_and_zero_are_equal_and_never_call(self):
        calls = []
        unset = self.ask({}, llm_verdicts=("no", "no"), calls=calls)
        zero = self.ask({"DEXRAG_TRUTH1": "0"}, llm_verdicts=("no", "no"), calls=calls)
        self.assertEqual(unset, zero)
        self.assertEqual(calls, [])
        self.assertEqual(unset["status"], "answer")
        self.assertEqual(len(unset["claims"]), 2)
        self.assertNotIn("truth", unset)
        self.assertFalse(any("inferred" in c for c in unset["claims"]))

    def test_on_all_yes_reply_and_claims_equal_off(self):
        off = self.ask({})
        on = self.ask({"DEXRAG_TRUTH1": "1"}, llm_verdicts=("yes", "yes"))
        self.assertEqual(on.pop("truth")["verdicts"], ["yes", "yes"])
        self.assertEqual(on, off)

    def test_on_no_and_partial_reach_the_reply_claims_and_trace(self):
        on = self.ask({"DEXRAG_TRUTH1": "1"}, llm_verdicts=("partial", "no"), calls=[])
        self.assertEqual((on["status"], on["reply"]), ("abstain", mvp4.ABSTAIN["zh"]))
        self.assertEqual([d["reason"] for d in on["trace"]["dropped"]], ["truth: no", "truth: partial"])
        lenient = self.ask({"DEXRAG_TRUTH1": "1", "DEXRAG_TRUTH1_RULE": "lenient", "DEXRAG_ROWPRINT": "0"},
                           llm_verdicts=("yes", "partial"))
        self.assertEqual([c.get("inferred", False) for c in lenient["claims"]], [False, True])
        self.assertTrue(lenient["reply"].split("\n")[-1].startswith("推論（手冊未直接寫明）：" + SYNC_CLAIM["text"]))

    def test_replay_engine_is_not_checked_unless_a_checker_is_injected(self):
        replayed = lambda q, m: None  # noqa: E731  (the engine's own call_llm is the fake here)
        off = self.ask({})
        self.assertEqual(self.ask({"DEXRAG_TRUTH1": "1"}, replay=replayed), off)
        checked = self.ask({"DEXRAG_TRUTH1": "1"}, llm_verdicts=("yes", "no"), replay=replayed)
        self.assertEqual(len(checked["claims"]), 1)

    def test_a_non_answer_is_never_checked(self):
        calls = []
        e = engine([OMS2], json.dumps({"status": "insufficient", "claims": [], "answer_type": "concise"}))
        e.truth_llm = judge("yes", calls=calls)
        with patch.dict(os.environ, {"DEXRAG_TRUTH1": "1"}):
            got = e._ask_fact(Q)
        self.assertEqual((got["status"], calls), ("abstain", []))


if __name__ == "__main__":
    unittest.main()
