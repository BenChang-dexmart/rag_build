"""Fix 1 of docs/briefs/2026-12-22/13-four-fixes.md, CPU, no model: a question about 'this drive' that names no model and
that the model finds no answer to is asked back for the model, not told that the manuals do not have it."""
from __future__ import annotations

import json
import os
import threading
import unittest
from unittest.mock import patch

os.environ.setdefault("DEXRAG_MVP", "3")

import flow  # noqa: E402
import infer_scope  # noqa: E402
import mvp4  # noqa: E402
import retrieve  # noqa: E402
from demo.server import DemoEngine, resolve_followup_question  # noqa: E402

RULE = retrieve.Analyzer(retrieve.DEFAULT)
CHUNKS = retrieve.load_chunks()
EV = [c for c in CHUNKS if c["doc_id"] == "ev-ss-zh"][:2]
NONE = json.dumps({"status": "insufficient", "claims": [], "answer_type": "concise"})
WRONG = json.dumps({"status": "answer", "answer_type": "concise",
                    "claims": [{"text": "電壓為 999 V。", "passage": 1, "quote": "| 沒有這一列 | 999 V |"}]})
ASKED = ["這台主電源輸入範圍是幾伏？", "這台驅動器的低電壓報警電壓是多少？", "How fast can I run this drive?",  # mvp3-241, 242, 264
         "這款的峰值電流多少", "这台的额定电流是多少", "這個驅動器可以接幾伏", "What is the peak current of this motor drive?",
         "I have a drive on my bench. How much peak current can it supply?"]
KEPT = ["你們的驅動器有支援 PROFINET 嗎？", "Can I connect your drive over EtherNet/IP?", "馬達的 MTBF 是多少小時？", "產品防水等級是 IP 多少？",
        "How much peak output current can it supply, and for how long?",  # mvp3-260: 'it' alone is too wide (PM)
        "Which unit is it given in?", "What is the unit of torque when it is read over CAN?", "Is it possible to drive two motors?",
        "這台 PLC 要怎麼設定", "這台電腦要裝什麼軟體", "這台 EC550 的過電流保護怎麼設定？", "這個參數的單位是什麼"]


def ask(question, raw, gate="weak_evidence", route=None):
    """The fact route with stored passages; gate: how the search without a model ended, None when the question names a manual."""
    e = DemoEngine.__new__(DemoEngine)
    e.lock, e.rule, e.titles, e.replay, e.llm_model, e.model_name, e.chunks = threading.Lock(), RULE, {}, None, "m", "m", CHUNKS
    got = RULE.route(question) if route is None else route
    e.retrieve_chunks = lambda q: (got, [], EV) if got else ([], [], [])
    e.retrieve_chunks_for_products = lambda q, products: (products, [c["chunk_id"] for c in EV], EV)
    e.call_llm = lambda q, messages, schema=None, max_tokens=None: raw
    found = {"scope": "canopen" if gate == "protocol" else None, "families": ["canopen"] if gate == "protocol" else [],
             "gate": gate, "passages": EV, "searched": []}
    with patch.dict(os.environ, {"DEXRAG_S1": "1", "DEXRAG_ROWPRINT": "0", "DEXRAG_ROWNUM": "0", "DEXRAG_TRUTH1": "0"}), \
            patch.object(infer_scope, "infer", lambda *_: found), patch.object(infer_scope, "s1_passages", lambda *_: (EV, [])):
        return e._ask_fact(question)


class AskForTheModel(unittest.TestCase):
    def test_this_drive_is_asked_back(self):
        for q in ASKED:
            for gate in ("weak_evidence", "protocol"):
                with self.subTest(q, gate=gate):
                    got = ask(q, NONE, gate)
                    self.assertEqual((got["status"], got["reply"], got["claims"]), ("clarify", mvp4.CLARIFY[mvp4.lang(q)], []))

    def test_a_protocol_named_is_no_model(self):
        self.assertEqual(ask("這台的 CANopen 要怎麼接", NONE, route=["canopen"])["status"], "clarify")

    def test_other_questions_are_told_as_before(self):
        for q in KEPT:
            with self.subTest(q):
                got = ask(q, NONE)
                self.assertEqual((got["status"], got["reply"]), ("abstain", mvp4.ABSTAIN[mvp4.lang(q)]))

    def test_a_model_in_the_question_is_not_asked_for_again(self):
        got = ask("DEV 這台可以接氣壓缸嗎", NONE)
        self.assertEqual((got["trace"]["route"], got["status"]), (["dev"], "abstain"))

    def test_a_sentence_the_check_dropped_is_no_missing_data(self):
        self.assertEqual(ask("這台的 CANopen 電壓", WRONG, route=["canopen"])["status"], "abstain")

    def test_the_reply_to_it_settles_the_model_once(self):
        q = ASKED[0]
        merged = resolve_followup_question("DEV", {"pending": q}, type("E", (), {"rule": RULE}))
        self.assertEqual(RULE.route(merged), ["dev"])
        self.assertEqual(ask(merged, NONE)["status"], "abstain")

    def test_the_release_sends_it_as_it_is(self):
        fact = ask(ASKED[0], NONE)
        with patch.dict(os.environ, {"DEXRAG_HR": "1"}):
            for choice in ("ask_product", "finish"):
                got = flow.ask(None, ASKED[0], fact=dict(fact), ctl={"next": choice, "reason": ""})
                self.assertEqual((got["status"], got["reply"]), ("clarify", mvp4.CLARIFY["zh"]))


if __name__ == "__main__":
    unittest.main()
