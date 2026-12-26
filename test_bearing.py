"""DEXRAG_BEARING and DEXRAG_SAYCOND (docs/briefs/2026-12-26/bearing-spec.md, saycond-spec.md), CPU, no model: one paragraph more in the instruction of the writing step, for a first
message and for one in a chat; nothing else that is sent changes, and without the switch nothing changes at all."""
from __future__ import annotations

import json

import infer_scope
import mvp4
import pytest
import turn
from deploy.config import ENGINE_ENV_ABSENT, MAX_MODEL_LEN, T48
from test_chatwrite import BY_ID, CHUNK, ITEM, OTHER_ITEM, site  # noqa: F401 — fixture
from test_detail import Talk

SWITCHES = {"DEXRAG_BEARING": ("bearing.txt", mvp4.NO_ANSWER), "DEXRAG_SAYCOND": ("saycond.txt", mvp4.SEPARATE)}  # its paragraph, the line it follows
PASSAGES = [mvp4.passage(CHUNK["chunk_id"], BY_ID)]
FORMS = {"first": {}, "chat": {"chat": "Chat so far:\n\n…"}, "chat, with the comparison": {"chat": "Chat so far:\n\n…", "compare": True}}


@pytest.fixture(params=SWITCHES)
def name(request):
    return request.param


@pytest.fixture
def TEXT(name):  # noqa: N802
    return (mvp4.PROMPTS / SWITCHES[name][0]).read_text("utf-8")


@pytest.fixture
def switch(monkeypatch, name):
    def to(on):
        monkeypatch.setenv(name, on) if on else monkeypatch.delenv(name, raising=False)
    return to


def test_the_switch_is_registered_and_off(name):
    assert name in ENGINE_ENV_ABSENT and T48["env"][name] is None


@pytest.mark.parametrize("question", ["DEV 的外殼材質", "What is the DEV case made of?"], ids=["zh", "en"])
@pytest.mark.parametrize("form", FORMS)
def test_off_is_the_prompt_as_filed_and_on_adds_the_one_paragraph_after_the_line_it_explains(switch, name, TEXT, form, question):
    file = "claims_system_chat" if "compare" in FORMS[form] else "claims_system"
    filed = (mvp4.PROMPTS / f"{file}.txt").read_text("utf-8").replace("{{LANG_NAME}}", "Traditional Chinese" if question.startswith("DEV") else "English")
    switch(None)
    off = mvp4.messages(question, PASSAGES, **FORMS[form])
    assert off[0]["content"].removesuffix(mvp4.SCREENSHOT) == filed
    switch("0")
    assert mvp4.messages(question, PASSAGES, **FORMS[form]) == off
    switch("1")
    on = mvp4.messages(question, PASSAGES, **FORMS[form])
    before, after = on[0]["content"].split(TEXT)
    assert before.endswith(SWITCHES[name][1]) and before + after == off[0]["content"] and on[1:] == off[1:]


def test_the_list_of_every_series_has_it_and_the_forms_that_are_not_served_do_not(switch, TEXT):
    """No model named: the same instruction with the line of s1_groups.txt under the passages."""
    made = lambda: (infer_scope.s1_messages("外殼材質", PASSAGES), *(mvp4.messages("外殼材質", PASSAGES, **kw) for kw in ({"rows": True}, {"cases": True})))  # noqa: E731
    switch(None)
    listed, rows, cases = made()
    switch("1")
    listed_on, *others = made()
    assert others == [rows, cases] and listed_on[1:] == listed[1:]
    assert listed_on[0]["content"].count(TEXT) == 1 and listed_on[0]["content"].replace(TEXT, "") == listed[0]["content"]


def test_through_the_service_only_the_writing_step_is_told(site, monkeypatch, name, TEXT):  # noqa: F811
    monkeypatch.setenv("DEXRAG_COMPLETE", "1")
    seen = []
    for on in (None, "1"):
        monkeypatch.setenv(name, on or "0")
        svc = site(DEXRAG_COMPLETE="1", **{name: on})
        calls, real = [], svc.engine.call_llm

        def call_llm(question, messages, schema=None, max_tokens=None, timeout=180, calls=calls, svc=svc, real=real):
            calls.append(["claims" in (schema or {"properties": "claims"})["properties"], messages, schema, max_tokens])
            return svc.engine.written if calls[-1][0] else real(question, messages, schema, max_tokens, timeout)
        svc.engine.call_llm = call_llm
        t = Talk(svc)
        shown = [t.say(f"DEV 的{ITEM}")["text"]]
        svc.engine.said = {"question": f"DEV 的{OTHER_ITEM}"}
        shown.append(t.say(f"那{OTHER_ITEM}呢")["text"])
        seen.append((calls, svc.engine.requests, shown))
    (off, asked_off, shown_off), (on, asked_on, shown_on) = seen
    assert shown_on == shown_off and asked_on == asked_off and [c[0] for c in on] == [c[0] for c in off] and sum(c[0] for c in on) == 2
    for a, b in zip(off, on):
        assert (TEXT in b[1][0]["content"]) is b[0] and TEXT not in json.dumps(a[1], ensure_ascii=False)
        assert [b[1][0]["content"].replace(TEXT, ""), b[1][1:], *b[2:]] == [a[1][0]["content"], a[1][1:], *a[2:]]


def test_a_chat_that_fills_the_window_makes_room_for_it(switch, TEXT):
    switch("1")
    talk = turn.Talk({"before": [["問" * 400, "答" * 1500]] * 40, "latest": "問" * 400}, {}, "外殼材質")
    messages, limit, left = talk.put_in(lambda text: mvp4.messages("外殼材質", PASSAGES * 6, chat=text, compare=True), mvp4.MAX_TOKENS)
    assert TEXT in messages[0]["content"] and left["replies"] and limit >= turn.LEAST_REPLY
    assert sum(turn.tokens(m["content"]) for m in messages) + limit <= MAX_MODEL_LEN
