"""DEXRAG_READSEARCH, DEXRAG_BACKCHECK, DEXRAG_NOWABOUT (docs/briefs/2026-12-26/followups-spec.md, part 乙), CPU, no model: a stand-in says what the model
would. Each is a trial by itself: one sentence to the writing step, one more look of the understanding step, one line more to it."""
from __future__ import annotations

import os

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import turn  # noqa: E402
from deploy.config import ENGINE_ENV_ABSENT, T48, nowabout_on, t48_conf  # noqa: E402
from test_chatwrite import site as writing  # noqa: E402, F401 — a fixture
from test_detail import Talk  # noqa: E402
from test_door import at_door  # noqa: E402, F401 — a fixture
from test_held import LOST, said_after  # noqa: E402
from test_turn import ITEM, NONE, OTHER_ITEM, site  # noqa: E402, F401 — a fixture

SWITCHES = ("DEXRAG_READSEARCH", "DEXRAG_BACKCHECK", "DEXRAG_NOWABOUT")
FIRST, SECOND = f"DEV M2 的{ITEM}", f"DEV 第一軸的{ITEM}"
AXES = [FIRST, SECOND]
BACK = {"question": f"DEV M2 的{OTHER_ITEM}"}  # the axis of the first message, not of the second
ON = {"question": f"DEV 第一軸的{OTHER_ITEM}"}


@pytest.fixture
def made(at_door, monkeypatch):  # noqa: F811
    def make(*on, **env):
        for k in SWITCHES:  # the worker reads its environment, the web process its configuration
            monkeypatch.setenv(k, "1") if k in on else monkeypatch.delenv(k, raising=False)
        return at_door(**dict.fromkeys(on, "1"), **env)
    return make


def test_the_switches():
    for k in SWITCHES:
        assert k in ENGINE_ENV_ABSENT and T48["env"][k] is None
    assert not nowabout_on(t48_conf({})) and nowabout_on(t48_conf({"t48": {"env": {"DEXRAG_NOWABOUT": "1"}}}))


def test_each_changes_its_own_step_only(made):
    """What the understanding step is given and asked, and what the worker is sent, for a message each of the three could touch."""
    seen = {}
    for on in ((), *((k,) for k in SWITCHES)):
        svc = made(*on)
        said_after(svc, AXES, "那外殼呢", BACK, ON)
        seen[on] = ([m for m, *_ in svc.engine.chats], svc.sent[-1]["chat"], svc.engine.asked)
    off, search, back, now = seen.values()
    assert search == off and len(off[0]) == 1 and "now" not in off[1]
    assert back[1] == off[1] and back[0][0] == off[0][0] and len(back[0]) == 2
    assert {k: v for k, v in now[1].items() if k != "now"} == off[1] and now[2] == off[2] and now[0][0][0] == off[0][0][0]


# --- 1: DEXRAG_READSEARCH ---
def test_only_the_sentence_that_binds_the_answer_to_our_reading_is_another(writing, monkeypatch):  # noqa: F811
    old = "Answer the question as this reading has it."
    given = []
    for on in (False, True):
        monkeypatch.setenv("DEXRAG_READSEARCH", "1") if on else monkeypatch.delenv("DEXRAG_READSEARCH", raising=False)
        svc = writing()
        said_after(svc, f"DEV 的{ITEM}", "那外殼呢", {"question": f"DEV 的{OTHER_ITEM}"})
        given.append(svc.engine.calls[-1][0])
    (sys0, off), (sys1, on_) = given
    head, tail = off["content"].split(old)
    assert sys0 == sys1 and on_["content"].startswith(head) and on_["content"].endswith(tail) and old not in on_["content"]
    assert "customer's own words" in on_["content"][len(head):-len(tail)] and f"DEV 的{OTHER_ITEM}\nThe manuals were searched with it" in on_["content"]


# --- 2: DEXRAG_BACKCHECK ---
def after(svc, before, typed, *readings):
    body = said_after(svc, before, typed, *readings)[1]
    return body, svc.engine.asked, svc.records()[-1]["trace"]["turn"]


@pytest.mark.parametrize("second", [ON, BACK], ids=["it changes its mind", "it stays with it"])
def test_the_model_looks_once_more_and_what_it_then_says_is_used(made, second):
    svc = made("DEXRAG_BACKCHECK")
    _, asked, note = after(svc, AXES, "那外殼呢", BACK, second)
    assert asked == [second["question"]] and note["used"] and note["first"]["why"] == "goes back: axis 2" and "second" not in note
    (first, *_), (again, *_) = svc.engine.chats
    assert again[:len(first)] == first and [m["role"] for m in again[len(first):]] == ["assistant", "user"]
    assert SECOND in again[-1]["content"] and "This cannot be used" not in again[-1]["content"]


@pytest.mark.parametrize("second", [TimeoutError(), "no json", NONE, {"question": ""}, LOST | {"question": ""}, {"question": f"BVP 的{OTHER_ITEM}"}], ids=str)
def test_the_first_question_stands_where_the_second_reply_has_none(made, second):
    svc = made("DEXRAG_BACKCHECK")
    _, asked, note = after(svc, AXES, "那外殼呢", BACK, second)
    assert asked == [BACK["question"]] and note["used"] and note["second"] and len(svc.engine.chats) == 2


@pytest.mark.parametrize("before,typed,question,gone", [
    ([f"DEV 的{ITEM}", f"EV 的{ITEM}"], "那外殼呢", f"DEV 的{OTHER_ITEM}", "dev"),
    ([f"DEV 在 77 V 的{ITEM}", f"DEV 的{OTHER_ITEM}"], "那重量呢", "DEV 在 77 V 的重量", "77"),
    ([f"DEV 05-18 的{ITEM}", f"DEV 的{OTHER_ITEM}"], "那重量呢", "DEV 05-18 的重量", "05-18"),
    ([f"DEV M2 的{ITEM}", f"DEV M1 的{ITEM}"], "那外殼呢", f"DEV 第二軸的{OTHER_ITEM}", "axis 2"),
    # this message has it, in another spelling
    (AXES, "M2 的外殼呢", f"DEV 第二軸的{OTHER_ITEM}", None),
    ([f"DEV 的{ITEM}", f"EV 的{ITEM}"], "DEV 的外殼呢", f"DEV 的{OTHER_ITEM}", None),
    # the question before has it, or nobody but us
    ([f"EV 的{ITEM}", f"DEV 在 77 V 的{ITEM}"], "那外殼呢", f"DEV 在 77 V 的{OTHER_ITEM}", None),
    ([f"DEV 的{ITEM}", f"DEV 的{OTHER_ITEM}"], "那重量呢", "DEV 第二軸的重量", None),
    # it still holds: nothing has taken its place
    ([f"DEV 的{ITEM}", "這個開關第二個是做什麼的"], "那外殼呢", f"DEV 的{OTHER_ITEM}", None),
    ([f"DEV M2 的{ITEM}", f"DEV 的{OTHER_ITEM}"], "那重量呢", "DEV M2 的重量", None),
    # nothing older than the question before
    ([f"DEV 在 77 V 的{ITEM}"], "那外殼呢", f"DEV 在 77 V 的{OTHER_ITEM}", None)])
def test_what_goes_back(made, before, typed, question, gone):
    svc = made("DEXRAG_BACKCHECK", DEXRAG_CHATWRITE="1")
    svc.engine.ask = lambda q, mode=None, chat=None, ask=svc.engine.ask: ask(q, mode)
    _, _, note = after(svc, before, typed, *[{"question": question}] * 2)
    assert (note.get("first") or {}).get("why") == (gone and f"goes back: {gone}") and note["used"], note
    assert len(svc.engine.chats) == 1 + bool(gone)


def test_a_reply_of_the_desk_in_between_is_not_the_question_before(made):
    svc = made("DEXRAG_BACKCHECK")
    t = Talk(svc)
    for typed, said in ((FIRST, {}), (SECOND, {"question": SECOND}), ("好的謝謝", NONE)):
        svc.engine.said = said
        t.say(typed)
    svc.engine.chats.clear()
    svc.engine.said = [BACK, ON]
    t.say("那外殼呢")
    assert len(svc.engine.chats) == 2 and SECOND in svc.engine.chats[1][0][-1]["content"]


def test_it_is_said_once_and_other_reasons_go_first(made):
    svc = made("DEXRAG_BACKCHECK")
    _, asked, note = after(svc, AXES, "那外殼呢", {"question": f"BVP 的{OTHER_ITEM}"}, BACK)  # the second reply goes back: it is used, there is no third
    assert asked == [BACK["question"]] and note["first"]["why"].startswith("product:") and len(svc.engine.chats) == 2


# --- 3: DEXRAG_NOWABOUT ---
def last_lines(svc):
    return svc.engine.chats[-1][0][1]["content"].split("\n")


def test_the_model_is_told_what_the_newest_reading_is_about(made):
    for on in (False, True):
        svc = made(*(["DEXRAG_NOWABOUT"] if on else []))
        t = Talk(svc)
        for typed, said in ((f"DEV 的{ITEM}", {}), (f"EV 的{ITEM}", {"question": f"EV 的{ITEM}"}), ("回到前一台 外殼呢", {"question": f"DEV 的{OTHER_ITEM}", "about": ["DEV"]}), ("那重量呢", {"question": "DEV 的重量"})):
            svc.engine.said = said
            t.say(typed)
        *rest, line = last_lines(svc)
        if on:
            assert line == "Before the LAST message the service took the chat to be about: DEV." and rest[-1].endswith("Named last: EV.")
        else:
            assert line.endswith("Named last: EV.")
        svc.engine.said = {"question": "LC1 的重量"}
        t.say("LC1 呢")  # it names one itself
        assert last_lines(svc)[-1].endswith("Named last: LC1.")


def test_no_line_without_a_product(made):
    svc = made("DEXRAG_NOWABOUT")
    said_after(svc, f"CANopen 的{ITEM}", "那外殼呢", {"question": f"CANopen 的{OTHER_ITEM}"})
    assert last_lines(svc)[-1].endswith("named: none.")


def test_what_is_told_changes_no_step_behind_it(made):
    """`now` is not `held`: the part-甲 steps stay off."""
    for on in (False, True):
        svc = made(*(["DEXRAG_NOWABOUT"] if on else []))
        said_after(svc, f"DEV 的{ITEM}", "那個開關第二個是做什麼的", *[LOST | {"other": "new", "question": "那個開關第二個是做什麼的"}] * 2)
        assert svc.engine.asked == ["那個開關第二個是做什麼的"] and "held" not in svc.sent[-1]["chat"]
