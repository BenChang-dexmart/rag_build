"""DEXRAG_HELD (docs/briefs/2026-12-26/followups-spec.md, part 甲), CPU, no model: a stand-in says what the model would. What the understanding step
makes of the chat holds in the steps behind it: the language, a question after an ask-back, small talk, the product, a protocol, a wish for a
person. Chats are made of the registry's products and one item, as in test_turn.py. And one number written 95, 95h and 0x95 (mvp4.py)."""
from __future__ import annotations

import json
import os

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import asked  # noqa: E402
import desk  # noqa: E402
import door  # noqa: E402
import mvp4  # noqa: E402
import turn  # noqa: E402
from deploy import worker  # noqa: E402
from deploy.config import ENGINE_ENV_ABSENT, T48, held_on, t48_conf  # noqa: E402
from test_detail import Talk  # noqa: E402
from test_door import at_door, bare  # noqa: E402, F401 — a fixture
from test_turn import ITEM, NONE, OTHER_ITEM, site  # noqa: E402, F401 — a fixture

LOST = {"understood": False, "about": [turn.NO_PRODUCT]}
VAGUE = "那個開關第二個是做什麼的"  # it names no product


@pytest.fixture
def held(at_door):  # noqa: F811
    return lambda on=True, **env: at_door(**({"DEXRAG_HELD": "1"} if on else {}), **env)


def said_after(svc, first, typed, *readings):
    """The reply to `typed` after `first`; `readings`: of the model, one for each call."""
    t = Talk(svc)
    for x in [first] if isinstance(first, str) else first:
        svc.engine.said = {"question": x}
        t.say(x)
    svc.engine.said, svc.engine.chats[:], svc.engine.asked[:] = list(readings), [], []
    return t, t.say(typed)


def test_the_switch(held):
    assert "DEXRAG_HELD" in ENGINE_ENV_ABSENT and T48["env"]["DEXRAG_HELD"] is None and not held_on(t48_conf({}))
    assert held_on(t48_conf({"t48": {"env": {"DEXRAG_HELD": "1"}}}))
    for on in (False, True):
        svc = held(on)
        said_after(svc, f"DEV 的{ITEM}", "那外殼呢", {"question": f"DEV 的{OTHER_ITEM}"})
        assert ("held" in svc.sent[-1]["chat"]) is on


# --- 1: the language ---
@pytest.mark.parametrize("typed,question,kept", [
    ("那外殼呢", "What is the housing of the DEV?", True),  # nobody typed English: it was asked for
    ("and the housing", f"DEV 的{OTHER_ITEM}", False),  # Chinese has been typed: the reply is in the language of this message
    ("那外殼呢", f"DEV 的{OTHER_ITEM}", True)])
def test_a_language_the_customer_never_typed_is_one_he_asked_for(held, typed, question, kept):
    for on in (False, True):
        svc = held(on, DEXRAG_CHATWRITE="1")
        svc.engine.answers = ()
        svc.engine.ask = lambda q, mode=None, chat=None, ask=svc.engine.ask: ask(q, mode)
        said_after(svc, f"DEV 的{ITEM}", typed, {"question": question})
        same = desk.lang(question) == desk.lang(typed)
        assert (svc.engine.asked[0] == question) is (same or on and kept), (on, svc.engine.asked)


def test_a_language_that_was_asked_for_in_words_the_rules_know_is_marked_as_before():
    chat_ = {"rows": [], "said": [["DEV 的外殼，請用英文回答", "DEV 的外殼"]], "state": None, "last": "DEV 的外殼"}
    for more in ({}, {"held": {}}):
        req = {"question": "那重量呢", "chat": chat_ | more}
        assert turn.in_reply_language("DEV 的重量", req).endswith("（請用英文回答）") and turn.in_reply_language("DEV weight", req) == "DEV weight"
        codes = {"question": "CN3", "chat": chat_ | more | {"said": [["DEV CN4", "DEV CN4"]], "last": "DEV CN4"}}  # no language of its own
        assert turn.in_reply_language("What is CN3 of the DEV?", codes).endswith("回答）")


# a wish for one question: (the wish, a later message in the other language, the reading in the language of the wish, the reading in the other one)
ZH, EN = ("那重量呢", "DEV 的重量", "What is the weight of the DEV?"), ("and the weight", "What is the weight of the DEV?", "DEV 的重量")
ONE_QUESTION = [("那外殼呢 這題請用英文回答", ZH), ("這一題麻煩用英文回 要給客戶看", ZH), ("外殼呢？這個問題用英文回答", ZH), ("Answer this question in Chinese please", EN),
                ("the housing, this one in Chinese", EN)]
CARRIED_ON = [("這題請用英文回答，之後都用英文", ZH), ("從這題開始請用英文回答", ZH), ("請用英文回答", ZH), ("this question in Chinese please, and all the rest", EN)]


def after(*said, held=True, state=None, open_=0, last="DEV 的外殼"):
    """The language the reading of a message ends in, by what the customer had typed before it."""
    chat_ = {"rows": [[turn.CUSTOMER, x] for x in said], "said": [[x, x] for x in said], "state": state, "last": last, "open": open_} | ({"held": {}} if held else {})
    return lambda typed, reading: desk.lang(turn.in_reply_language(reading, {"question": typed, "chat": chat_}))


@pytest.mark.parametrize("on", [False, True])
def test_a_wish_for_one_question_ends_with_it(on):
    for before in ("DEV 的外殼", "DEV housing"):
        for wish, (typed, same, other) in ONE_QUESTION:
            for more in ((), (wish,), (typed,)):
                got = after(before, wish, *more, held=on)
                assert got(typed, same) == got(typed, other) == desk.lang(typed) != asked.language(wish)[0], (before, wish, more)
        for wish, (typed, same, other) in CARRIED_ON:
            got = after(before, wish, held=on)
            assert got(typed, same) == got(typed, other) == asked.language(wish)[0] != desk.lang(typed), (before, wish)


@pytest.mark.parametrize("on", [False, True])
def test_a_wish_for_one_question_leaves_the_one_before_it_and_the_message_itself(on):
    typed, same, other = ZH
    assert after("請用英文回答", "這題請用中文回答", held=on)(typed, same) == "en"  # the older wish was for all that follows
    for wish, (_, *readings) in ONE_QUESTION:  # the message itself is answered in the language it asks for
        if want := asked.language(wish)[0]:
            assert {after("DEV 的外殼", held=on)(wish, x) for x in readings} == {want}
    # a complaint: 請用中文回答 stands in a sentence of its own and may be meant for all that follows
    complaint = "為什麼這題用英文回我？請用中文回答"
    for before in (["這題請用英文回答"], ["請用英文回答"]):
        assert {after(*before, held=on)(complaint, x) for x in (same, other)} == {after(*before, complaint, held=on)(typed, x) for x in (same, other)} == {"zh"}
    # in words no rule reads, but on a language: as before
    assert after("DEV 的外殼", "這題請用英文回答", held=on)("那重量呢 一樣用英文", same) == "en"


@pytest.mark.parametrize("on", [False, True])
def test_it_holds_until_our_ask_back_about_it_is_answered(on):
    wish, waits = "外殼呢 這題請用英文回答", {"pending": "外殼呢", "candidates": ["DEV", "EV"], "inferred": False}
    for typed in ("DEV", "就是那台紅色的 DEV"):
        assert after(wish, held=on, state=waits, open_=1)(typed, "DEV 的外殼") == "en"
        assert after(wish, "謝謝", held=on, state=waits, open_=2)(typed, "DEV 的外殼") == "en"
        assert after(wish, "那重量呢", held=on, state=waits, open_=1, last="重量")(typed, "DEV 的重量") == "zh"  # the ask-back is about the message after it
    assert after(wish, held=on, last="What is the housing?")("CN3", "What is CN3?") == "en"  # a code has no language: that of the question before it


def test_the_check_takes_a_later_reading_in_the_language_of_its_message():
    for wish, (typed, same, other) in ONE_QUESTION:
        chat_ = turn.chat([talked(f"DEV 的{ITEM}"), talked(wish)], wish, None)
        names = turn.named(chat_["said"], typed, {})
        assert turn.check(same, "same", ["DEV"], typed, chat_, names, {}, wish)[1] is None, wish
        chat_ = turn.chat([talked(f"DEV 的{ITEM}"), talked(CARRIED_ON[2][0])], wish, None)
        assert turn.check(ZH[1], "same", ["DEV"], ZH[0], chat_, names, {}, wish)[1] == turn.NOT_WISHED


def talked(typed, kind="answer", route="lookup"):
    return {"question": typed, "question_asked": typed, "status": "ok", "route_kind": route, "view": {"body": {"desk": kind, "sections": {"answer": [{"text": "x"}]}}}}


def test_the_chat_counts_the_messages_an_ask_back_may_be_about():
    answered, asks, thanks = talked("a"), talked("b", "model"), talked("謝謝", "nothing", "desk_nothing")
    for recs, n in (([answered], 0), ([asks], 1), ([answered, asks], 1), ([asks, asks], 2), ([asks, thanks], 2), ([asks, answered], 0), ([asks, answered, asks, thanks], 2)):
        assert turn.chat(recs, None, None)["open"] == n


def test_at_the_service_the_replies_are_chinese_again(held):
    for on in (False, True):
        svc = held(on, DEXRAG_CHATWRITE="1")
        svc.engine.answers = ()
        svc.engine.ask = lambda q, mode=None, chat=None, ask=svc.engine.ask: ask(q, mode)
        for reading in ("What is the weight of the DEV?", "DEV 的重量"):
            said_after(svc, [f"DEV 的{ITEM}", "那外殼呢 這題請用英文回答"], "那重量呢", {"question": reading})
            assert desk.lang(svc.engine.asked[0]) == "zh", (on, svc.engine.asked)


# --- 2: only the desk has replied so far ---
@pytest.mark.parametrize("first", ["你好", "請幫我轉真人"])
def test_what_was_said_to_the_desk_is_read_too(held, first):
    for on in (False, True):
        svc = held(on)
        said_after(svc, first, f"DEV 的{ITEM}", {"question": f"DEV 的{ITEM}是多少"})
        assert len(svc.engine.chats) == on and svc.engine.asked == [f"DEV 的{ITEM}" + "是多少" * on]
        if on:
            assert f"Customer 1: {first}" in svc.engine.chats[0][0][1]["content"]
    svc = held()
    Talk(svc).say(f"DEV 的{ITEM}")
    assert "chat" not in svc.sent[-1]  # a first message has no chat


# --- 3: after an ask-back ---
def waits(svc):
    svc.engine.nxt, svc.engine.answers = "finish", ("DEV", "EV")
    t = Talk(svc)
    assert t.say(ITEM + "是多少")["desk"] == "model"
    svc.engine.asked.clear()
    return t


@pytest.mark.parametrize("kind", [turn.KINDS[0], desk.DOES, turn.KINDS[3]])
def test_a_question_of_its_own_is_looked_up_whatever_the_model_calls_itself(held, kind):
    own = {**LOST, "message_is": kind, "question": f"CANopen 節點的{OTHER_ITEM}"}
    for on in (False, True):
        svc = held(on)
        t = waits(svc)
        svc.engine.said = own
        body = t.say("CANopen 那個先不管 我直接送下去了")
        assert (svc.engine.asked, body["desk"] == "model") == (([own["question"]], False) if on else ([], True))
        assert len(svc.engine.chats) == 1


@pytest.mark.parametrize("said", [{"question": ITEM + "是多少"}, {"question": "那個先不管"}, {"question": ""}, {"question": f"LC1 的{ITEM}"},
                                  {"question": f"節點的{ITEM}", "message_is": turn.REPLIES}], ids=["the one that waits", "the message", "none", "a product nobody named", "it answers us"])
def test_any_other_is_asked_back_again(held, said):
    svc = held()
    t = waits(svc)
    svc.engine.said = LOST | said
    body = t.say("那個先不管")
    assert body["desk"] == "model" and not svc.engine.asked and body["state"]["pending"] == ITEM + "是多少"


def test_a_new_question_it_does_not_understand_is_looked_up_as_typed_as_before(held):
    for on in (False, True):
        svc = held(on)
        said_after(svc, f"CANopen 的{ITEM}", "那個輸入是哪個", *[LOST | {"other": "new", "question": f"CANopen 的{OTHER_ITEM}"}] * 2)
        assert svc.engine.asked == ["那個輸入是哪個"] and len(svc.engine.chats) == 2


def test_small_talk_gets_no_second_ask_back_and_the_question_waits_on(held):
    for on in (False, True):
        svc = held(on)
        t = waits(svc)
        svc.engine.said = NONE
        body = t.say("今天終於快下班了 哈哈")
        assert body["desk"] == ("nothing" if on else "model") and body["state"]["pending"] == ITEM + "是多少"
        svc.engine.said = {"question": f"DEV 的{ITEM}是多少"}
        assert t.say("DEV")["desk"] == "answer" and "DEV" in svc.engine.asked[-1] and ITEM in svc.engine.asked[-1]


@pytest.mark.parametrize("typed", ["不知道", "我不確定", "都不是", "not sure"])
def test_a_reply_to_the_ask_back_that_gives_nothing_is_no_small_talk(held, typed):
    svc = held()
    t = waits(svc)
    svc.engine.said = NONE
    assert t.say(typed)["desk"] == "model"


# --- 4: the product ---
def test_a_message_nobody_understands_is_about_the_product_spoken_of(held):
    for on in (False, True):
        for first, product in ((f"DEV 的{ITEM}", "DEV"), ([f"DEV 的{ITEM}", f"EV 的{ITEM}"], "EV")):
            svc = held(on)
            _, body = said_after(svc, first, VAGUE, *[LOST | {"other": "new", "question": VAGUE}] * 2)
            assert svc.engine.asked == [f"{VAGUE} ({product})" if on else VAGUE] and len(svc.engine.chats) == 2
            assert not on or f"您要查的是：{VAGUE} ({product})" in body["text"]  # the reply says which one


def test_the_product_spoken_of_is_the_one_of_the_newest_reading_not_the_one_typed_last(held):
    svc = held()
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    for typed, about in ((f"EV 的{ITEM}", "EV"), ("回到前一台 外殼呢", "DEV")):
        svc.engine.said = {"question": f"{about} 的{OTHER_ITEM}", "about": [about]}
        t.say(typed)
    svc.engine.said = LOST | {"question": VAGUE, "other": "new"}
    t.say(VAGUE)
    assert svc.engine.asked[-1] == f"{VAGUE} (DEV)"
    svc.engine.said = TimeoutError()  # no reading, and a product was typed since
    t.say(f"LC1 的{ITEM}")
    svc.engine.said = LOST | {"question": VAGUE, "other": "new"}
    t.say(VAGUE)
    assert svc.engine.asked[-1] == f"{VAGUE} (LC1)"


@pytest.mark.parametrize("first,typed", [(f"CANopen 的{ITEM}", VAGUE), (f"DEV 的{ITEM}", "RMS1 " + VAGUE)], ids=["no product in the chat", "it names one"])
def test_no_product_is_put_in_where_none_is_left_out(held, first, typed):
    seen = []
    for on in (False, True):
        svc = held(on)
        said_after(svc, first, typed, *[LOST | {"question": typed, "other": "new"}] * 2)
        seen.append(svc.engine.asked)
    assert seen[0] == seen[1]


# --- 5: a protocol needs no model ---
def not_found(route, gate, heard=()):
    return {"status": "abstain", "reply": desk.ABSTAIN["zh"], "claims": [], "flow": {"next": "ask_product"}, "trace": {"route": route, "gate": gate, "turn": {"heard": list(heard)}}}


@pytest.mark.parametrize("route,gate,heard,kind", [
    (["canopen"], None, (), "notfound"), (["canopen", "cia402"], None, (), "notfound"),
    (["canopen"], "protocol", (), "model"),  # the search took the question for one about a protocol; it does not say so
    (["canopen"], "protocol", ("那 RPDO4 呢", "CANopen 的 RPDO3"), "notfound"), (["canopen"], "protocol", ("那重量呢", "驅動器的外殼"), "model"),
    ([], "no_route", ("CANopen 的",), "model"), (["canopen", "dev"], None, (), None)])
def test_a_question_about_a_protocol_is_not_asked_for_a_model(route, gate, heard, kind):
    q, reply = f"這個欄位的{ITEM}", not_found(route, gate, heard)
    before, after = desk.layout(reply, q), desk.layout(reply, q, held=True)
    assert after == before if kind in (None, "model") else (before["desk"], after["desk"], "state" in after) == ("model", kind, False)
    assert kind is None or before["desk"] == "model"


# --- 6: the door's "person" ---
CHAT = f"DEV 的{ITEM}"
HEAVY = "它一片多重"  # no word of it asks for a person


def person(svc, typed, *readings, first=CHAT):
    svc.says, svc.engine.answers = "lookup", ("DEV",)
    t = Talk(svc)
    t.say(first)
    svc.engine.said, svc.engine.chats[:], svc.engine.asked[:] = list(readings), [], []
    svc.says = "person"
    return t.say(typed)


def test_what_reads_as_a_question_is_looked_up_with_a_person_beside_it(held):
    ask = {"question": "DEV 一片多重"}
    assert person(held(False), HEAVY, ask)["desk"] == "human"
    svc = held()
    body = person(svc, HEAVY, ask)
    assert (body["desk"], body["ticket_offer"], svc.engine.asked) == ("answer", "engineering", [ask["question"]])
    trace = svc.records()[-1]["trace"]
    assert trace["door"]["said"] == "person" and trace["turn"]["used"] is True


@pytest.mark.parametrize("readings", [[{"message_is": k, "question": f"DEV 的{OTHER_ITEM}"}] for k in turn.KINDS[1:-1]] + [
    [NONE], [{"question": HEAVY, "about": [turn.NO_PRODUCT]}], [LOST | {"question": f"DEV 的{OTHER_ITEM}"}] * 2, [LOST | {"question": HEAVY, "other": "new"}] * 2,
    [TimeoutError()], ["no json"]], ids=str)
def test_any_other_reading_goes_to_a_person_as_before(held, readings):
    seen = [bare(person(held(on), HEAVY, *readings)) for on in (False, True)]
    assert seen[0] == seen[1] and seen[1]["desk"] == "human"


@pytest.mark.parametrize("instead", [lambda *a, **k: {"status": "rejected_busy"}, lambda *a, **k: {"status": "error", "error_class": "error_llm"}, ConnectionError()], ids=["busy", "error", "down"])
def test_nobody_there_to_look_it_up_goes_to_a_person_as_before(held, monkeypatch, instead):
    svc = held()
    svc.engine.answers = ("DEV",)
    t = Talk(svc)
    t.say(CHAT)

    def ask(*a, **k):
        if isinstance(instead, Exception):
            raise instead
        return instead(*a, **k)
    monkeypatch.setattr(worker, "ask", ask)
    svc.says = "person"
    body, rec = t.say(HEAVY), svc.records()[-1]
    assert (body["desk"], rec["status"], rec["error_class"], rec["route_kind"], rec["outcome"]) == ("human", "ok", None, "desk_human", "desk")


@pytest.mark.parametrize("typed", ["我要投訴", "請人回電", "叫你們經理出來", "這一片報價多少錢", "什麼時候可以交貨", "它剛剛冒煙了", "它停不下來"])
def test_what_the_desk_knows_and_what_may_be_an_accident_is_not_read(held, typed):
    seen = []
    for on in (False, True):
        svc = held(on)
        seen.append(bare(person(svc, typed, {"question": "DEV 一片多重"})))
        assert not svc.engine.chats and not svc.engine.asked
    assert seen[0] == seen[1] and seen[0]["desk"] in ("human", "sales")


def test_without_a_product_in_the_chat_the_model_is_not_asked(held):
    svc = held()
    body = person(svc, HEAVY, {"question": HEAVY}, first=f"CANopen 的{ITEM}")
    assert body["desk"] == "human" and not svc.engine.chats


def test_an_accident_is_one_before_anything_is_read(held):
    for typed in (HEAVY, "它剛剛冒煙了"):
        svc = held()
        t = Talk(svc)
        t.say(CHAT)
        svc.engine.chats.clear()
        svc.says = "accident"
        assert t.say(typed)["desk"] == "danger" and not svc.engine.chats


# --- one number, three ways to write it (no switch) ---
@pytest.mark.parametrize("typed,claim,kept", [("95", "0x95", True), ("95", "95h", True), ("95h", "0x95", True), ("96", "0x95", False), ("9.5", "0x95", False),
                                              ("95", "0x59", False), ("149", "0x95", False)])
def test_a_bare_number_of_the_customer_may_be_written_as_hexadecimal(typed, claim, kept):
    row = "| 0x9 | 低電壓 | 原版定義 |"
    chunk = {"doc_id": "omx-mit", "pages": [1, 1], "text": row, "chunk_id": "x", "section_headings": []}
    got = mvp4.check({"text": f"收到 {claim} 時，錯誤碼 0x9 是低電壓。", "quote": row, "passage": 1}, [chunk], f"收到 {typed} 是什麼")
    assert (not isinstance(got, str)) is kept, got
