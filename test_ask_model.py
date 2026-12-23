"""Fix 1 of docs/briefs/2026-12-22/13-four-fixes.md after its review, CPU, no model: a question about 'this drive' that names no model
and that the model finds no answer to. The engine abstains; the service desk (desk.py) asks for the model once, before it says that the
manuals do not have it, and every one of these replies offers an engineer."""
from __future__ import annotations

import json
import os
import threading

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import desk  # noqa: E402
import flow  # noqa: E402
import infer_scope  # noqa: E402
import retrieve  # noqa: E402
from demo.server import DemoEngine, resolve_followup_question  # noqa: E402

RULE = retrieve.Analyzer(retrieve.DEFAULT)
EV = [c for c in retrieve.load_chunks() if c["doc_id"] == "ev-ss-zh"][:2]
NONE = json.dumps({"status": "insufficient", "claims": [], "answer_type": "concise"})
ASKED = ["這台主電源輸入範圍是幾伏？", "這台驅動器的低電壓報警電壓是多少？", "How fast can I run this drive?",  # mvp3-241, 242, 264
         "How much peak output current can it supply, and for how long?"]  # mvp3-260


@pytest.fixture
def page(monkeypatch):
    """(question, the controller's choice, again) -> the fact reply after the controller, and the customer's page."""
    e = DemoEngine.__new__(DemoEngine)
    e.lock, e.rule, e.titles, e.replay, e.llm_model, e.model_name, e.chunks = threading.Lock(), RULE, {}, None, "m", "m", EV
    e.retrieve_chunks = lambda q: ([], [], [])
    e.call_llm = lambda q, m, schema=None, max_tokens=None: NONE
    found = {"scope": None, "families": [], "gate": "weak_evidence", "passages": EV, "searched": []}
    monkeypatch.setattr(infer_scope, "infer", lambda *_: found)
    monkeypatch.setattr(infer_scope, "s1_passages", lambda *_: (EV, []))
    monkeypatch.setenv("DEXRAG_HR", "1")

    def run(question, choice, again=False):
        reply = flow.ask(e, question, ctl={"next": choice, "reason": ""})
        return reply, desk.layout(reply, question, again=again)
    return run


@pytest.mark.parametrize("question", ASKED)
def test_the_model_is_asked_for_first_and_an_engineer_offered(page, question):
    reply, shown = page(question, "ask_product")  # the choice stored for all four
    assert reply["status"] == "abstain"  # deploy/tickets.py ticket_offer: engineering
    assert shown["desk"] == "model" and "轉人工" in shown["text"] and shown["state"]["pending"] == question
    assert "沒有找到" not in shown["text"] and "did not find" not in shown["text"]


@pytest.mark.parametrize("turn", ["不知道型號", "我不知道型號", "標籤掉了，看不出來"])
def test_a_customer_who_cannot_tell_the_model_is_not_asked_again(page, turn):
    _, first = page(ASKED[0], "ask_product")
    merged = resolve_followup_question(turn, first["state"], type("E", (), {"rule": RULE}))
    reply, shown = page(merged, "ask_product", again=True)
    assert (reply["status"], shown["desk"]) == ("abstain", "notfound") and "轉人工" in shown["text"]


def test_a_diagnosis_goes_to_an_engineer_at_once(page):
    reply, shown = page("這台驅動器一直過熱是什麼原因？", "diagnosis")
    assert (reply["status"], reply["flow"]["next"], shown["desk"]) == ("abstain", "handoff", "engineer") and "轉人工" in shown["text"]
