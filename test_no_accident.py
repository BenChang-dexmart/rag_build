"""The button 不是事故，請查手冊 under the reply to an accident (desk.not_an_accident), CPU, no model: the reply itself and what counts as an
accident stay as they are; pressed, the message is looked up with the safety sentence first; not pressed, nothing is. The rest is the
service: /api/ask, the records, the worker's pipeline, the engine's entry, the desk (test_detail.py, test_turn.py)."""
from __future__ import annotations

import json

import pytest

import asked
import desk
from deploy import conversations
from test_detail import Talk
from test_turn import site  # noqa: F401 — a fixture

ZH, EN = desk.NO_ACCIDENT["zh"], desk.NO_ACCIDENT["en"]
SOUNDS_LIKE = ["有人試過 DEV 電源接反會不會冒煙嗎", "LC1 的端子腳壓斷了", "同事問 EV 過載會不會起火"]


@pytest.fixture(params=[False, True], ids=["rules", "turn"])
def svc(site, request):  # noqa: F811
    out = site(request.param)
    out.engine.answers = ("DEV", "LC1", "EV 過載")
    return out


def body_of(svc):
    return conversations.shown(svc.records()[-1])


@pytest.mark.parametrize("q", SOUNDS_LIKE)
def test_the_first_reply_is_as_before_with_one_button(svc, q):
    t = Talk(svc)
    body = t.say(q)
    said = desk.front_reply("danger", q)
    assert (body["desk"], body["sections"]["answer"], body["sections"]["next"], body["ticket_offer"]) == ("danger", said["sections"]["answer"], said["sections"]["next"], "engineering")
    assert body["text"] == body["reply"] and ZH not in body["text"]
    assert body["options"] == [ZH] and body["state"] == {"pending": q, "candidates": [ZH], "inferred": False}
    assert not svc.engine.asked and svc.records()[-1]["route_kind"] == "desk_danger"


@pytest.mark.parametrize("q", SOUNDS_LIKE)
def test_pressed_the_message_is_looked_up_with_the_safety_sentence_first(svc, q):
    t = Talk(svc)
    before = t.say(q)
    body = t.say(ZH)
    assert svc.engine.asked == [q] and (body["desk"], body["question"]) == ("answer", q)
    assert body["warning"] == desk.SAFETY["zh"] and body["text"].startswith(desk.SAFETY["zh"] + "\n\n") and body["ticket_offer"] == "engineering"
    rec = svc.records()[-1]  # what a reload shows, and what 重試 sends again
    assert (rec["question"], rec["question_asked"], rec["state"]) == (ZH, q, before["state"]) and body_of(svc)["warning"] == body["warning"]
    assert "state" not in body and ZH not in body["options"]


def test_an_english_message_has_an_english_button(svc):
    t = Talk(svc)
    q = "DEV on fire"
    assert t.say(q)["options"] == [EN]
    assert t.say(EN)["warning"] == desk.SAFETY["en"] and svc.engine.asked == [q]


@pytest.mark.parametrize("typed", ["EV 過載的電流是多少", "好", "不是", "謝謝", "OK"])
def test_not_pressed_nothing_of_it_is_looked_up(svc, typed):
    q = SOUNDS_LIKE[0]
    t = Talk(svc)
    t.say(q)
    svc.engine.said = TimeoutError()  # the rules read it
    t.say(typed)
    assert not any("冒煙" in x for x in svc.engine.asked)
    assert all("冒煙" not in json.dumps(r.get("state") or {}, ensure_ascii=False) for r in svc.sent)


def test_a_real_accident_said_again_is_one_again(svc):
    t = Talk(svc)
    t.say("驅動器冒煙了")
    again = t.say("同事被電到了")
    assert (again["desk"], again["state"]["pending"]) == ("danger", "同事被電到了") and not svc.engine.asked


WAITS, HURT = "外殼防護等級是多少", "EV 的端子腳壓斷了"


def test_a_question_that_waited_is_answered_after_the_accident(svc):
    t = Talk(svc)
    asks = t.say(WAITS)
    assert asks["state"]["pending"] == WAITS
    hurt = t.say(HURT)
    assert hurt["options"] == [ZH] and hurt["state"] == {"pending": HURT, "candidates": [ZH, WAITS, *asks["state"]["candidates"]], "inferred": False}
    svc.engine.said = TimeoutError()
    n = len(svc.engine.asked)
    body = t.say("LC1")
    assert len(svc.engine.asked) == n + 1 and "LC1" in svc.engine.asked[-1] and WAITS in svc.engine.asked[-1] and HURT not in svc.engine.asked[-1]
    assert body["desk"] == "answer" and "warning" not in body


def test_small_talk_and_a_second_accident_in_between_keep_it_too(svc):
    t = Talk(svc)
    asks = t.say(WAITS)["state"] | {"inferred": False}
    t.say(HURT)
    t.say("同事被電到了")
    assert t.say("你好")["state"] == asks
    svc.engine.said = TimeoutError()
    t.say("LC1")
    assert WAITS in svc.engine.asked[-1]


def test_pressed_the_question_that_waited_still_does(svc):
    svc.engine.answers = ("EV", "LC1")
    t = Talk(svc)
    asks = t.say(WAITS)["state"] | {"inferred": False}
    old = t.say(HURT)["state"]
    body = t.say(ZH)
    assert svc.engine.asked[-1] == HURT and body["warning"] and body["state"] == asks == body_of(svc)["state"]
    svc.engine.said = TimeoutError()
    t.say("LC1")
    assert WAITS in svc.engine.asked[-1]
    t.st = old  # the old button, once more: that question has been answered since
    body = t.say(ZH)
    assert svc.engine.asked[-1] == HURT and not (body.get("state") or {}).get("pending")


def test_pressed_without_a_model_the_reply_asks_for_it(svc):
    q = "有人把端子接反過，會不會冒煙嗎"
    assert desk.front(q) == "danger"
    t = Talk(svc)
    t.say(q)
    body = t.say(ZH)
    assert (body["desk"], body["state"]["pending"], body["warning"]) == ("model", q, desk.SAFETY["zh"])
    svc.engine.said = TimeoutError()
    body = t.say("DEV")
    assert q in svc.engine.asked[-1] and "DEV" in svc.engine.asked[-1] and body["warning"] == desk.SAFETY["zh"]


def test_what_cannot_be_kept_whole_has_no_button_and_loses_no_question(svc):
    t = Talk(svc)
    long = "驅動器冒煙了 " + "很長" * 300
    body = t.say(long)
    assert body["desk"] == "danger" and body["options"] == [] and "state" not in body
    waits = {"pending": "壓" * 400, "candidates": [], "inferred": False}
    t.st = waits
    body = t.say("驅動器冒煙了 " + "很長" * 200)
    assert body["desk"] == "danger" and body["options"] == [] and body["state"] == waits


def test_a_failure_after_the_button_keeps_the_sentence_and_can_be_pressed_again(svc, monkeypatch):
    q = SOUNDS_LIKE[0]
    t = Talk(svc)
    sent = t.say(q)["state"]
    ask = type(svc.engine).ask
    monkeypatch.setattr(svc.engine, "ask", lambda *a, **k: 1 / 0, raising=False)
    code, body, _ = svc.ask({"question": ZH, "conversation_id": t.cid, "state": sent})
    assert (code, body["desk"], body["warning"]) == (500, "trouble", desk.SAFETY["zh"])
    monkeypatch.setattr(svc.engine, "ask", lambda *a, **k: ask(svc.engine, *a, **k), raising=False)
    t.st = sent
    assert t.say(ZH)["desk"] == "answer" and svc.engine.asked == [q]


def test_the_words_of_the_button_alone_and_every_other_state_mean_what_they_did():
    for st in (None, {}, {"last": "x"}, {"pending": "x", "candidates": [], "inferred": False}, {"pending": "x"},
               {"pending": "x", "candidates": ["DEV", ZH], "inferred": False}, {"pending": "x", "candidates": [asked.NOT_SURE["zh"]], "inferred": False}):
        assert desk.after_accident(ZH, st) == (None, st)
    for before in ({"pending": "a", "candidates": ["DEV", "EV"], "inferred": False}, {"pending": "a", "candidates": ["ev"], "inferred": True},
                   {"pending": "a", "candidates": [], "inferred": False}, None):
        st = desk.not_an_accident("冒煙了", before)["state"]
        assert desk.after_accident(ZH, st) == ("冒煙了", before) and desk.after_accident("DEV", st) == (None, before) and desk.after_accident(3, st) == (None, before)
