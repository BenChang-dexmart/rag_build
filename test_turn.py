"""DEXRAG_TURN (docs/briefs/2026-12-24/turn-spec.md), CPU: a stand-in says what the model would. The rest is the service: /api/ask, the
records, the worker's pipeline, the engine's entry, the desk. Sentences are made of the registry's products, one item, numbers and units,
for every state a chat can be in; ways of speaking are not listed here, they are measured on the host."""
from __future__ import annotations

import itertools
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
from types import SimpleNamespace
from unittest import mock

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import asked  # noqa: E402
import desk  # noqa: E402
import mvp4  # noqa: E402
import reason  # noqa: E402
import turn  # noqa: E402
from deploy import logstore, release, tickets, worker  # noqa: E402
from deploy.config import ENGINE_ENV_ABSENT, REPO, T48, t48_conf  # noqa: E402
from deploy.tests import files_t48, helpers as H  # noqa: E402
from test_detail import Engine as Fact, Talk  # noqa: E402

PRODUCTS = ("DEV", "EV", "BVP", "M1", "LC1", "OMS2")
ITEM, OTHER_ITEM = "繞線溫度上限", "外殼材質"
C, S = turn.CUSTOMER, turn.SERVICE
NONE = {"message_is": turn.SMALL_TALK, "question": ""}


def filled(said, names):
    """The model's whole reply where the test says only a part of it: about the products its question names, else the one named last."""
    about = [x for x in names if re.search(rf"(?<![A-Za-z0-9]){x}(?![A-Za-z0-9])", str(said.get("question")), re.I)] or [*names][-1:] or [turn.NO_PRODUCT]
    return {"message_is": "asks", "other": "same", "about": about, "holds": [], "understood": True} | said


class Engine(Fact):
    """test_detail's fact route and controller; `said`: what the model makes of the chat, a dict, a raw reply, an exception, or a list
    of them, one for each call."""

    def __init__(self):
        super().__init__(missing="none")
        self.said, self.chats, self.series = {}, [], ()

    def _ask_fact(self, question, *a, **k):
        out = super()._ask_fact(question, *a, **k)
        if out["status"] == "clarify":  # `series`: the ones it asks for, as for an object they print differently
            out["state"]["candidates"] = list(self.series)
        return out

    def call_llm(self, question, messages, schema=None, max_tokens=None, timeout=180):
        if "message_is" not in ((schema or {}).get("properties") or {}):
            return super().call_llm(question, messages, schema, max_tokens, timeout)
        self.chats.append((list(messages), max_tokens, timeout))
        said = self.said.pop(0) if isinstance(self.said, list) else self.said
        if isinstance(said, Exception):
            raise said
        names = schema["properties"]["about"]["items"]["enum"][:-1]
        return said if isinstance(said, str) else json.dumps(filled(said, names), ensure_ascii=False)


@pytest.fixture
def site(monkeypatch):
    """A service with the switch on or off; `sent`: what its web process gave the worker."""
    for k, v in {"DEXRAG_DETAIL": "1", "DEXRAG_HR": "1", "DEXRAG_DESK": "1"}.items():
        monkeypatch.setenv(k, v)
    sites = {}
    monkeypatch.setattr(H, "start_worker", lambda *_: SimpleNamespace(stop=lambda: None))
    monkeypatch.setattr(reason, "endpoint_llm", lambda *a, **k: [*sites.values()][-1].engine.endpoint(*a, **k))

    def ask(socket, req, timeout):
        svc = sites[str(socket)]
        svc.sent.append(req)
        return {"status": "ok", "error_class": None} | svc.pipe.run_request(json.loads(json.dumps(req)))
    monkeypatch.setattr(worker, "ask", ask)

    def make(on=True):
        engine = Engine()
        svc = H.T48Service(engine, t48={"env": {"DEXRAG_DESK": "1"} | ({"DEXRAG_TURN": "1"} if on else {})})
        svc.engine, svc.sent = engine, []
        sites[str(svc.cfg.socket("L3"))] = svc
        return svc
    yield make
    for svc in sites.values():
        svc.close()


def record(question, kind="answer", state=None, text="合成回覆", trace=None, **more):
    return {"question": question, "question_asked": question, "status": "ok", "ts_start": "1", "trace": trace,
            "view": {"code": 200, "body": {"desk": kind, "sections": {"answer": [{"text": text, "refs": []}]}, "options": [], "state": state}}} | more


def states(question):
    """What a chat can be in after `question`: (the state the page sends, the kind of the last reply)."""
    return {"answered": (None, "answer"), "model": ({"pending": question, "candidates": [], "inferred": False}, "model"),
            "detail": ({"pending": question, "candidates": [asked.NOT_SURE["zh"]], "inferred": False}, "detail"),
            "every series": ({"pending": question, "candidates": ["DEV", "EV"], "inferred": False}, "answer"),
            "inferred": ({"pending": question, "candidates": ["ev"], "inferred": True}, "answer")}


def request(typed, question, state=None, kind="answer"):
    return {"question": typed, "state": state or {"last": question}, "chat": turn.chat([record(question, kind, state)], question, state)}


def outcome(pipe, req):
    """The worker's result without what only the record keeps of the step, and the clock."""
    out = pipe.run_request(json.loads(json.dumps(req)))
    out["reply"]["trace"] = {k: v for k, v in out["reply"]["trace"].items() if k != "turn"}
    out["reply"].pop("timings", None)
    return out


# --- the switch ---
def test_the_switch_and_what_is_released():
    assert "DEXRAG_TURN" in ENGINE_ENV_ABSENT and T48["env"]["DEXRAG_TURN"] is None and t48_conf({})["env"]["DEXRAG_TURN"] is None
    with pytest.raises(SystemExit, match="DEXRAG_TURN needs DEXRAG_DESK=1"):
        t48_conf({"t48": {"env": {"DEXRAG_TURN": "1"}}})
    t48_conf({"t48": {"env": {"DEXRAG_TURN": "1", "DEXRAG_DESK": "1"}}})
    assert "turn.py" in release.T48_CODE and str(turn.PROMPT.relative_to(REPO)).replace(os.sep, "/").startswith(release.T48_PROMPTS[2] + "/")


def test_the_check_of_the_released_files_asks_with_a_chat_as_it_is_now():
    """deploy/tests/files_t48.py, which runs on Linux only: with an older form the step stops before it opens its prompt."""
    q = files_t48.CHAT["last"]
    assert files_t48.CHAT == turn.chat([record(q)], q, None)


def test_off_nothing_changes_and_on_the_first_message_is_as_before(site):
    seen = []
    for on in (False, True):
        svc = site(on)
        for first in (f"DEV 的{ITEM}", ITEM + "是多少", f"DVE 的{ITEM}", "DEV 有點問題"):
            Talk(svc).say(first)
        seen.append([{k: v for k, v in r.items() if k not in ("request_id", "deadline")} for r in svc.sent])
        assert not svc.engine.chats and not any("chat" in r for r in svc.sent)
    assert seen[0] == seen[1]
    off = site(False)
    t = Talk(off)
    for q in (f"DEV 的{ITEM}", "換成 EV 呢", ITEM + "是多少", "LC1"):
        t.say(q)
    assert not off.engine.chats and not any("chat" in r for r in off.sent) and off.engine.asked[1] == f"EV 的{ITEM}"
    assert not any("turn" in (r["trace"] or {}) for r in off.records())


# --- what is used, and what is not ---
@pytest.fixture
def pipe(site):
    return site().pipe


@pytest.mark.parametrize("kind", states(""))
def test_a_question_that_stands_in_the_chat_is_looked_up_as_it_is(pipe, kind):
    before = f"DEV 在 48 V 的{ITEM}"
    pipe.handoff = pipe.resolve = mock.Mock(side_effect=AssertionError("the rules are not asked"))
    for question in (before, f"DEV 的{ITEM}，電源 48V", f"DEV {OTHER_ITEM}"):
        pipe.engine.said = {"question": question}
        out = pipe.run_request(request("再查一次", before, *states(before)[kind]))
        assert (out["question"], pipe.engine.asked[-1]) == (question, question)
        assert out["reply"]["trace"]["turn"]["used"] and out["reply"]["trace"]["turn"]["other"] == "same"
    (system, user), max_tokens, timeout = pipe.engine.chats[0]
    assert (system["content"], max_tokens, timeout) == (turn.PROMPT.read_text("utf-8"), 500, 45)
    assert user["content"] == (f"Customer 1: {before}\nService: 合成回覆\nCustomer 2 (the LAST message): 再查一次\n\n"
                               "Products the customer has named: DEV (message 1). Named last: DEV.")


GUESSED = [f"{p} 的" for p in PRODUCTS[1:]] + ["77 ", "48 A ", "48 rpm ", "五", "04-07 ", "CN9 ", "6040h ", "PWM ", "EVDR-K045CQE "]


@pytest.mark.parametrize("kind", states(""))
def test_what_the_chat_does_not_say_is_never_looked_up(pipe, kind):
    before = f"DEV 在 48 V 的{ITEM}"
    req = request("再查一次", before, *states(before)[kind])
    as_today = outcome(pipe, {k: v for k, v in req.items() if k != "chat"})
    for more in GUESSED:
        pipe.engine.said = {"question": f"DEV 在 48 V 的 {more}{ITEM}"}
        assert outcome(pipe, req) == as_today, more


@pytest.mark.parametrize("said", [TimeoutError(), urllib.error.URLError(ConnectionRefusedError()), OSError(), KeyError("x"), "", "no json", "[]", "{}", "null",
                                  {"question": ""}, {"question": " \n"}, {"question": 5}, {"question": "長" * 501}, {"question": f"DEV 的{ITEM}", "other": "maybe"},
                                  {"question": f"DEV 的{ITEM}", "message_is": "none"}, {"question": f"DEV 的{ITEM}", "about": []}, {"question": f"DEV 的{ITEM}", "about": ["LC1"]},
                                  {"question": f"DEV 的{ITEM}", "about": "DEV"}, {"question": f"DEV 的{ITEM}", "holds": None}, {"question": f"DEV 的{ITEM}", "understood": "yes"}, {"question": f"DEV 的{ITEM}", "understood": False}])
def test_whatever_fails_goes_the_way_it_goes_today(pipe, said):
    before = f"DEV 的{ITEM}"
    for typed in ("換成 EV 呢", "再查一次"):
        req = request(typed, before)
        as_today = outcome(pipe, {k: v for k, v in req.items() if k != "chat"})
        pipe.engine.said = said
        assert outcome(pipe, req) == as_today
        note = pipe.run_request(req)["reply"]["trace"]["turn"]
        assert note["used"] is False and note["why"] and "s" in note


def test_the_second_call_has_the_time_the_answer_leaves(pipe):
    before = f"DEV 的{ITEM}"
    req = request("那外殼呢", before)
    as_today = outcome(pipe, {k: v for k, v in req.items() if k != "chat"})
    for left, second in ((60, 45), (20, 20), (0, None), (-100, None)):  # beside the longest answer; -100: it waited long for its turn
        pipe.engine.chats.clear()
        pipe.engine.said = [{"question": f"DEV 的 77 {OTHER_ITEM}"}, {"question": f"DEV 的{OTHER_ITEM}"}]
        late = req | {"deadline": time.time() + turn.ANSWER_S + left}
        out = outcome(pipe, late)
        timeouts = [t for *_, t in pipe.engine.chats]
        assert timeouts[0] == turn.TIMEOUT_S and len(timeouts) == (2 if second else 1), left
        assert out["question"] == f"DEV 的{OTHER_ITEM}" and second - 2 < timeouts[1] <= second if second else out == as_today, left
    # a first question with only its language against it is used, without a second call
    pipe.engine.chats.clear()
    pipe.engine.said = {"question": f"DEV 的{OTHER_ITEM}"}
    out = pipe.run_request({"question": "那外殼呢", "state": {"last": before}, "deadline": time.time() + turn.ANSWER_S,
                            "chat": turn.chat([record(before), record("please answer in English")], before, None)})
    assert (out["question"], out["reply"]["trace"]["turn"]["second"], len(pipe.engine.chats)) == (f"DEV 的{OTHER_ITEM}", "TimeoutError", 1)
    # one whole call and the longest answer fit in the service's time; two do not
    assert turn.TIMEOUT_S + turn.ANSWER_S <= T48["budget_s"]["auto"] < 2 * turn.TIMEOUT_S + turn.ANSWER_S


def test_a_broken_chat_or_check_goes_the_way_it_goes_today(pipe, monkeypatch):
    req = request("換成 EV 呢", f"DEV 的{ITEM}")
    as_today = outcome(pipe, {k: v for k, v in req.items() if k != "chat"})
    pipe.engine.said = {"question": f"EV 的{ITEM}"}
    good = req["chat"]
    for bad in (*({k: v for k, v in good.items() if k != gone} for gone in good), *(good | {k: 7} for k in ("rows", "last", "state", "said")), good | {"rows": [[1]]}, [1], "x", 5):
        out = pipe.run_request(req | {"chat": bad})
        assert out["question"] == as_today["question"] and out["reply"]["reply"] == as_today["reply"]["reply"], bad
    monkeypatch.setattr(turn, "check", mock.Mock(side_effect=RuntimeError()))
    assert outcome(pipe, req) == as_today


def looked_up(question, words, rows, state=None, other="same", before="", about=None, said=None):
    """(the question to look up, why not) of a reply; `rows`: the chat before `words`."""
    said = said or [[x] for who, x in rows if who == C]
    names = turn.named(said, words, state or {})
    chat = {"rows": rows, "latest": next((x for who, x in reversed(rows) if who == S), ""), "said": said}
    return turn.check(question, other, about or filled({"question": question}, names.at)["about"], words, chat, names, state or {}, before)


def checked(*a, **k):
    return looked_up(*a, **k)[1]


def test_the_model_says_which_product_and_the_program_keeps_to_it():
    """Whichever was named last: a customer goes back to the first machine in words the program need not know."""
    for p, q in itertools.permutations(PRODUCTS, 2):
        rows = [[C, f"{q} 的{ITEM}"], [C, f"{p} 的{ITEM}"], [S, "合成回覆"]]
        for one in (p, q):
            assert looked_up(f"{one} 的{OTHER_ITEM}", "那外殼呢", rows, about=[one]) == (f"{one} 的{OTHER_ITEM}", None)
            assert looked_up(OTHER_ITEM, "那外殼呢", rows, about=[one]) == (f"{OTHER_ITEM} ({one})", None)  # it left the name out
        assert looked_up(f"{q} 的{OTHER_ITEM}", "那外殼呢", rows, about=[p])[1] == f"product: {q}, not {p}"  # it says one and writes the other
        assert looked_up(f"可以跟 {q} 一樣嗎", f"可以跟 {q} 一樣嗎", rows, about=[p]) == (f"可以跟 {q} 一樣嗎 ({p})", None)
        assert looked_up(OTHER_ITEM, "哪些機種有", rows, about=[turn.NO_PRODUCT]) == (OTHER_ITEM, None)
        for about in ([q], [turn.NO_PRODUCT]):  # what this message names always counts
            assert looked_up(OTHER_ITEM, f"那 {p} 呢", rows, about=about)[1].endswith(f"not {p}"), (p, about)


def test_a_product_nobody_named_is_refused():
    for p, q in itertools.permutations(PRODUCTS, 2):
        for rows in ([[C, f"{p} 的{ITEM}"], [S, f"另有 {q}"]], [[C, ITEM], [S, f"請問是 {p} 還是 {q}"]]):
            assert checked(f"{q} 的{ITEM}", "不曉得", rows).startswith(f"product: {q}, not ")
        assert checked(f"{p} 跟 {q} 的{ITEM}", "不曉得", [[C, f"{p} 的{ITEM}"]]).startswith(f"product: {q}, not ")
        assert checked(ITEM, "不曉得", [[C, ITEM], [S, f"請問是 {p} 還是 {q}"]]) is None


def test_a_product_the_customer_took_back_is_not_the_subject_again():
    for p, q in itertools.permutations(PRODUCTS, 2):
        for words in (f"不是 {q}，是 {p}", f"是 {p} 不是 {q}", f"not the {q}, the {p}"):
            names = turn.named([[f"{q} 的{ITEM}"]], words, {})
            assert ([*names.at][-1], [*names.holds], [*names.now]) == (p, [p], [p]), words
            for rows, typed in (([[C, f"{q} 的{ITEM}"]], words), ([[C, f"{q} 的{ITEM}"], [C, words]], "那外殼呢")):
                before = f"DEV 的{ITEM}"
                assert looked_up(f"{p} 的{OTHER_ITEM}", "外殼呢" if typed is not words else typed, rows, before=before, about=[q, p])[1] in (None, "another language")
                for question in (f"{q} 的{OTHER_ITEM}", f"{p} 跟 {q} 的{OTHER_ITEM}", OTHER_ITEM):
                    if desk.lang(typed) == "zh":
                        assert checked(question, typed, rows, about=[q]).startswith("product: "), (question, typed)
        again = [[C, f"{q} 的{ITEM}"], [C, f"不是 {q}，是 {p}"]]
        assert checked(f"{q} 的{OTHER_ITEM}", f"那 {q} 呢", again) is None  # until it is named again
    assert [*turn.named([["EV 的燈"]], "EV 不對，沒反應", {}).holds] == ["EV"]  # no other one is put in its place


def test_two_names_of_one_product_are_the_same_and_a_model_of_it_is_not():
    for one, other in (("M0X", "M1"), ("m1", "M0X"), ("OMSX", "OMS2 跟 OMS1")):
        for words, rows in ((f"{one} 的", [[C, ITEM]]), ("那低溫呢", [[C, f"{one} 的{ITEM}"]])):
            assert looked_up(f"{other} 的{ITEM}", words, rows, about=[one]) == (f"{other} 的{ITEM}", None), (one, other)
    for named, wrong in (("M1", "M1C"), ("M1C", "M1E"), ("M1C", "M0X"), ("OMSX", "OMS1"), ("EV", "EVDR-K045CQ"), ("EVDR-N045CQ", "EVDR-K045CQ")):
        for words, rows in ((f"{named} 的", [[C, ITEM], [S, wrong]]), ("那低溫呢", [[C, f"{named} 的{ITEM}"], [S, wrong]])):
            assert (checked(f"{wrong} 的{ITEM}", words, rows) or "").startswith("product"), (named, wrong)
    rows = [[C, f"EV 的{ITEM}"], [C, "EVDR-K045CQ"]]
    assert looked_up(f"EVDR-K045CQ 的{OTHER_ITEM}", "那外殼呢", rows, about=["EV"])[0] == f"EVDR-K045CQ 的{OTHER_ITEM}"  # a model of it says enough
    assert looked_up(f"EV 的{OTHER_ITEM}", "那外殼呢", rows, about=["EVDR-K045CQ"])[0] == f"EV 的{OTHER_ITEM} (EVDR-K045CQ)"  # and it not of the model


def test_two_products_the_message_is_about_are_both_asked_about():
    for p, q in itertools.permutations(PRODUCTS, 2):
        both = [[C, f"{p} 跟 {q} 的{ITEM}"], [S, "合成回覆"]]
        for question, looked in ((f"{q} 跟 {p} 的{OTHER_ITEM}",) * 2, (f"{p} 的{OTHER_ITEM}", f"{p} 的{OTHER_ITEM} ({q})"), (OTHER_ITEM, f"{OTHER_ITEM} ({p}、{q})")):
            assert looked_up(question, f"那{OTHER_ITEM}呢", both, about=[p, q]) == (looked, None)
        for one in (p, q):
            assert looked_up(f"{one} 的{ITEM}", f"那 {one} 呢", both) == (f"{one} 的{ITEM}", None)
    assert looked_up("Is the housing sealed?", "and is it sealed", [[C, "DEV and EV"]], about=["DEV", "EV"])[0] == "Is the housing sealed? (DEV, EV)"


def test_no_name_is_put_beside_one_that_may_be_another_product():
    """A mistyped or an unknown name is for the engine to ask about; with the older machine beside it, it would be answered for that one."""
    for name in ("DVE", "PJI78", "OMS3"):
        assert looked_up(f"{name} 的{ITEM}", f"那 {name} 呢", [[C, f"LC1 的{ITEM}"]], about=["LC1"]) == (f"{name} 的{ITEM}", None), name


def test_the_brackets_are_not_those_of_a_series(pipe):
    pipe.engine.said = {"question": OTHER_ITEM}
    out = pipe.run_request(request("那外殼呢", f"DEV 跟 EV 的{ITEM}"))
    assert out["question"] == f"{OTHER_ITEM} (EV)" and turn._put_in((out["question"],), "那低溫呢", None) is None


def test_two_products_stay_both_over_further_messages(site):
    svc = site()
    svc.engine.answers = PRODUCTS
    t = Talk(svc)
    t.say(f"DEV 跟 EV 的{ITEM}")
    for typed, said, question in ((f"那{OTHER_ITEM}呢", {"question": f"DEV 的{OTHER_ITEM}", "about": ["DEV", "EV"]}, f"DEV 的{OTHER_ITEM} (EV)"),  # one is left out
                                  ("那低溫呢", {"question": "DEV 跟 EV 的低溫"}, "DEV 跟 EV 的低溫"), ("只看 EV", {"question": "EV 的低溫"}, "EV 的低溫"),
                                  ("那重量呢", {"question": "EV 的重量"}, "EV 的重量"), ("前一台呢", {"question": "DEV 的重量"}, "DEV 的重量")):
        svc.engine.said = said
        t.say(typed)
        assert svc.engine.asked[-1] == question and svc.records()[-1]["trace"]["turn"]["used"], typed


def test_the_one_name_offered_counts_once_it_is_accepted():
    pending, rows = f"DVE 的{ITEM}", [[C, f"DVE 的{ITEM}"], [S, "手冊裡沒有「DVE」這個型號，您是指 DEV 嗎？"]]
    for candidates in (["DEV"], ["DEV", asked.NONE_OF["zh"]]):
        state = {"pending": pending, "candidates": candidates, "inferred": False}
        assert [checked(f"DEV 的{ITEM}", w, rows, state) for w in ("對", "是的", "好", "是 DEV")] == [None] * 4
        for no in ("不是", "不對", "no", "No, thanks", "不錯", "都不是", "先等等"):
            assert checked(f"DEV 的{ITEM}", no, rows, state), no
            assert checked(pending, no, rows, state), no  # the same question about the same word would come back
    two = {"pending": pending, "candidates": ["DEV", "EV"], "inferred": False}
    assert checked(f"DEV 的{ITEM}", "對", rows, two).startswith("product")
    names = turn.named([[pending]], "對", {"pending": pending, "candidates": ["DEV"], "inferred": False})
    assert names.at == {"DEV": [2]}


def test_a_yes_to_the_name_we_offered_is_no_small_talk(site):
    svc = site()
    t = Talk(svc)
    t.say(f"DVE 的{ITEM}")
    svc.engine.said = NONE
    t.say("好")
    note = svc.records()[-1]["trace"]["turn"]
    assert note["first"]["why"].startswith("none") and not note["used"] and svc.engine.asked[-1] == f"DEV 的{ITEM}"  # by the rules


def test_numbers_units_and_codes():
    rows = [[C, "DEV 接 48 V、5A，參數 04-01，第三腳"], [S, "請問閃幾下？CN3 有 12 個腳位"]]
    for ok in ("48V", "48 V", "5 A", "04-01", "第 3 腳", "CN3", "cn3", "12 個"):
        assert checked(f"DEV {ok} {ITEM}", "再查一次", rows) is None, ok
    for no in ("48", "48A", "5 V", "5", "04-02", "4-01", "第四腳", "CN4", "12 V", "CN 3"):
        assert (checked(f"DEV {no} {ITEM}", "再查一次", rows) or "").startswith("not in the chat"), no
    assert checked("DEV 燈閃 7 下", "7", rows) is None  # the unit is the one we asked for
    assert checked("DEV 燈閃 7 rpm", "7", rows) == "not in the chat: 7rpm"  # and no other one
    english = [[C, "What is the DEV winding limit?"]]
    assert checked("What is the DEV housing made of?", "and the housing?", english) is None  # words are the model's own, codes are not
    for no in ("What is the DEV PWM limit?", "What is the DEV limit at 5 A?", "What is the DEV CANopen limit?"):
        assert checked(no, "and the housing?", english).startswith("not in the chat"), no


def test_of_our_own_replies_only_the_latest_counts():
    """A value of ours from long ago may be another product's; what the customer wrote counts from the first message on."""
    rows = [[C, f"EV 的{ITEM}，電源 24 V"], [S, "36 V，參數 04-07，PWM"], [C, f"DEV 的{ITEM}"], [S, "60 V，參數 05-02，STO"]]
    for ok in ("60 V", "05-02", "STO", "24 V"):
        assert checked(f"DEV {ok} {OTHER_ITEM}", f"那{OTHER_ITEM}呢", rows) is None, ok
    for no in ("36 V", "04-07", "PWM"):
        assert (checked(f"DEV {no} {OTHER_ITEM}", f"那{OTHER_ITEM}呢", rows) or "").startswith("not in the chat"), no
        assert checked(f"DEV {no} {OTHER_ITEM}", f"那 {no} 呢", rows) is None, no  # the customer takes it up


def test_a_value_of_an_older_reply_is_not_looked_up_and_the_model_still_reads_that_reply(pipe):
    chat = turn.chat([record(f"EV 的{ITEM}", text="36 V"), record(f"DEV 的{ITEM}")], f"DEV 的{ITEM}", None)
    req = {"question": f"那{OTHER_ITEM}呢", "state": {"last": chat["last"]}, "chat": chat}
    as_today = outcome(pipe, {k: v for k, v in req.items() if k != "chat"})
    pipe.engine.said = {"question": f"DEV 在 36 V 的{OTHER_ITEM}"}
    assert outcome(pipe, req) == as_today and "\nService: 36 V\n" in pipe.engine.chats[-1][0][1]["content"]


@pytest.mark.parametrize("between", [["謝謝"], ["您好"], ["我去看標籤"], ["謝謝", "我去看標籤", "您好"]], ids="+".join)
def test_a_courtesy_between_leaves_our_latest_reply_the_latest(site, between):
    svc = site()
    svc.engine.answers = ("DEV",)
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    code = "NR-77"
    assert code not in t.say(f"DEV 的{OTHER_ITEM}")["text"]
    svc.store.read_at = lambda at, real=svc.store.read_at: [with_text(r, code) if r["question"] == f"DEV 的{OTHER_ITEM}" else r for r in real(at)]
    for courtesy in between:
        svc.engine.said = NONE
        assert t.say(courtesy)["status"] == "desk", courtesy
    svc.engine.said = {"question": f"DEV {code} 的重量"}
    t.say("那重量呢")
    assert svc.engine.asked[-1] == f"DEV {code} 的重量" and svc.records()[-1]["trace"]["turn"]["used"]
    assert svc.engine.chats[-1][0][1]["content"].count("\nService: ") == 2 + len(between)  # the model reads them all


def with_text(rec, text):
    """The record with `text` for the answer the customer read."""
    body = rec["view"]["body"]
    return rec | {"view": rec["view"] | {"body": body | {"sections": body["sections"] | {"answer": [{"text": text, "refs": []}]}}}}


def test_which_reply_is_the_latest():
    old, courtesy = record("x", text="36 V"), [record("y", text="無", route_kind=f"desk_{k}") for k in desk.FRONT]
    latest = lambda *r: turn.chat([*r], "x", None)["latest"]  # noqa: E731
    assert latest(old, *courtesy) == "36 V" and latest(*courtesy) == ""
    for newer, text in ((record("z", text="60 V"), "60 V"), (record("z", "model", text="請問型號？"), "請問型號？"),
                        (record("z", text="24 V", route_kind="desk_confirmed"), "24 V"),  # a fact the company confirmed
                        (record("z", status="error"), "(no answer)")):  # something else was asked: the older value may not be its own
        assert latest(old, newer, *courtesy) == text


def test_the_language_an_old_question_and_the_length():
    zh, en = f"DEV 的{ITEM}", "What is the DEV winding limit?"
    assert checked("What is the EV winding limit?", "EV", [[C, en]], before=en) is None and checked(f"EV 的{ITEM}", "EV", [[C, zh]], before=zh) is None
    for question, words, before in ((f"EV 的{ITEM}", "EV", en), (f"EV 的{ITEM}", "how about the EV", zh), ("What is the EV winding limit?", "換成 EV 呢", en)):
        assert checked(question, words, [[C, before]], before=before) == "another language"
    for asked_for, typed, rows in ((en, f"{OTHER_ITEM}呢", [[C, zh], [C, "please answer in English"], [C, "好"]]), (zh, "and the housing", [[C, en], [C, "請用中文回答"]])):
        assert checked(asked_for, typed, rows) is None  # the language the customer has asked for
        assert checked(zh if asked_for == en else en, typed, rows) == turn.NOT_WISHED  # that of the message is not it
        assert checked(asked_for, typed, rows[:1]) == "another language"
    assert checked(zh, OTHER_ITEM, [[C, zh]], other="new") == "an old question called new" and checked(zh + "？", zh, [[C, zh]], other="new") is None
    assert (checked("", "x", []), checked("長" * 501, "x", [])) == ("empty", "too long")


# --- the chat the model is given ---
def test_the_customers_lines_are_what_the_customer_typed():
    for looked in (f"換成 EV 呢（上一題：DEV 的{ITEM}）", f"EV 通訊接頭的{ITEM}", None):  # whatever the rules or the model made of it
        got = turn.chat([record(f"DEV 的\n {ITEM}"), record("換成 EV 呢", question_asked=looked)], looked, {"pending": looked} if looked else None)
        assert [x for who, x in got["rows"] if who == C] == [f"DEV 的 {ITEM}", "換成 EV 呢"]


def test_the_product_the_customer_agreed_to_is_one_the_customer_has_named():
    """The program knows it from the question looked up; the line alone says 對."""
    got = turn.chat([record(f"DVE 的{ITEM}"), record("對", question_asked=f"DEV 的{ITEM}"), record("謝謝")], None, None)
    assert turn.named(got["said"], "那低溫呢", {}).at == {"DEV": [2]}
    for name, ok in (("DEV", True), ("BVP", False)):
        assert (checked(f"{name} 的{OTHER_ITEM}", f"那{OTHER_ITEM}呢", got["rows"], said=got["said"]) is None) is ok
    # one named before, and then agreed to, is the one named last
    said = [[f"DEV 的{ITEM}"] * 2, [f"EV 的{ITEM}"] * 2, [f"DVE 的{ITEM}"] * 2]
    for chat, words, state in (([*said, ["對", f"DEV 的{ITEM}"], ["那低溫呢", "DEV 的低溫"]], "那重量呢", {}), (said, "對", {"pending": f"DVE 的{ITEM}", "candidates": ["DEV"], "inferred": False})):
        assert turn.named(chat, words, state).at == {"EV": [2], "DEV": [1, 4]}
    # what the program or a comparison adds to a name the customer wrote is no other product
    for typed, looked in (("OMSX", f"OMSX（OMS1、OMS2） {ITEM}"), ("換成 EV 呢", f"換成 EV 呢（上一題：EV 的{ITEM}）"), ("OMS2E", f"OMS2 的{ITEM}")):
        names = turn.named([[typed, *(asked.about(looked) or [looked])]], "那低溫呢", {})
        assert len(names.at) == 1, looked


def test_the_products_are_listed_with_their_messages_the_one_named_last_at_the_end():
    said = [["您好"], ["ev 的重量"], ["那 DEV 呢"], ["EV 跟 DEV 的高度"], ["不是 DEV，是 LC1"]]
    names = turn.named(said, "那寬度呢", {})
    assert names.at == {"ev": [2, 4], "DEV": [3, 4, 5], "LC1": [5]} and [*names.at] == ["ev", "DEV", "LC1"]
    chat = {"rows": [[S, "x"], [C, "不是 DEV，是 LC1"], [S, "y"]], "said": said}  # the older lines are too long to be shown
    text = turn.given(chat, "那寬度呢", names)[1]["content"]
    assert text == ("Service: x\nCustomer 5: 不是 DEV，是 LC1\nService: y\nCustomer 6 (the LAST message): 那寬度呢\n\n"
                    "Products the customer has named: ev (message 2, 4); DEV (message 3, 4, 5); LC1 (message 5). Named last: LC1.")
    fields = turn.shape(names)["properties"]
    assert list(fields) == ["message_is", "other", "about", "holds", "understood", "question"] and fields["about"]["items"]["enum"] == ["ev", "DEV", "LC1", "no product"]
    none = turn.named([["您好"]], "重量呢", {})
    assert turn.given({"rows": [[C, "您好"]], "said": [["您好"]]}, "重量呢", none)[1]["content"].endswith("\nProducts the customer has named: none.")
    assert turn.shape(none)["properties"]["about"]["items"]["enum"] == ["no product"]


def test_the_whole_chat_is_given_and_the_oldest_messages_go_first():
    records = [record(f"DEV 的{ITEM}第 {n} 次", text="長" * 900) for n in range(40)]
    rows = turn.chat(records[:8], None, None)["rows"]
    assert len(rows) == 16 and rows[1] == [S, "長" * 900]
    rows = turn.chat(records, None, None)["rows"]
    assert turn.CHARS - 1000 < sum(len(x) for _, x in rows) <= turn.CHARS
    assert rows == [m for r in records for m in ([C, r["question"]], [S, "長" * 900])][-len(rows):]  # whole messages, none left out


def test_our_lines_are_the_answer_and_nothing_the_model_said():
    said = lambda *a, **k: turn.chat([record("x", *a, **k)], "x", None)["rows"][-1]  # noqa: E731
    line, lead = turn.LINE["zh"] + f"DEV 的{ITEM}", "您輸入「0MS2」，以下依 OMS2 回答。"
    assert said(text=f"{line}\n{lead}\n合成\n回覆", trace={"turn": {"line": line}, "corrected": {"lead": lead}}) == [S, "合成 回覆"]
    assert said(status="error") == [S, "(no answer)"]
    asks = record("x", "model", text="請問型號？")
    asks["view"]["body"]["options"] = ["DEV", "EV"]
    got = turn.chat([asks], "x", None)
    assert got["rows"][-1] == [S, "請問型號？ DEV、EV"] and got["asks"] and not turn.chat([record("x")], "x", None)["asks"]


def test_the_question_that_is_still_open_is_always_in_the_chat(site):
    svc = site()
    svc.engine.answers = ("DEV",)
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    for _ in range(4):
        assert t.say("你好")["desk"] == "hello"
    svc.engine.said = {"question": f"EV 的{ITEM}"}
    t.say("換成 EV 呢")
    assert svc.engine.chats[-1][0][1]["content"].startswith(f"Customer 1: DEV 的{ITEM}\nService: ") and svc.engine.asked[-1] == f"EV 的{ITEM}"


def test_a_model_picked_under_an_older_reply_answers_that_one(site):
    svc = site()
    t = Talk(svc)
    older = t.say(ITEM + "是多少")["state"]
    svc.engine.said = {"question": f"DEV 的{OTHER_ITEM}", "other": "new"}
    t.st = None
    t.say(f"DEV 的{OTHER_ITEM}")
    t.st = older | {"inferred": False}
    n = len(svc.engine.chats)
    t.say("EV")
    assert len(svc.engine.chats) == n and svc.engine.asked[-1] == f"EV {ITEM}是多少"


def test_records_that_cannot_be_read_or_are_another_ones_give_no_chat(site, monkeypatch):
    svc = site()
    svc.engine.answers = ("DEV",)
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    read_at = svc.store.read_at
    for bad in (lambda at: [], lambda at: [r | {"user": {"username": "u1"}} for r in read_at(at)], lambda at: [r | {"conversation_id": "x"} for r in read_at(at)],
                *(lambda at, k=k: [r | {k: logstore.REDACTED} for r in read_at(at)] for k in ("question", "question_asked", "trace", "view")), mock.Mock(side_effect=OSError)):
        monkeypatch.setattr(svc.store, "read_at", bad)
        t.say("換成 EV 呢")
        assert "chat" not in svc.sent[-1] and svc.engine.asked[-1] == f"EV 的{ITEM}"
        monkeypatch.setattr(svc.store, "read_at", read_at)
        t = Talk(svc)
        t.say(f"DEV 的{ITEM}")
    assert svc.engine.chats == []
    t.say("再查一次")
    assert "chat" in svc.sent[-1]


def test_a_redacted_record_is_left_out_and_the_others_are_read(site, monkeypatch):
    svc = site()
    svc.engine.answers = ("DEV", "EV")
    read_at = svc.store.read_at
    for gone in (0, 1):
        t = Talk(svc)
        t.say(f"DEV 的{ITEM}")
        svc.engine.said = {"question": f"EV 的{ITEM}"}
        t.say("換成 EV 呢")
        monkeypatch.setattr(svc.store, "read_at", lambda at, gone=gone: [r | {"view": logstore.REDACTED} if i == gone else r for i, r in enumerate(read_at(at))])
        svc.engine.said = {"question": f"EV 的{OTHER_ITEM}"}
        t.say(f"那 EV 的{OTHER_ITEM}呢")
        chat = svc.sent[-1]["chat"]
        assert [x for who, x in chat["rows"] if who == C] == [[f"DEV 的{ITEM}", "換成 EV 呢"][1 - gone]]
        assert chat["last"] == (None if gone else f"EV 的{ITEM}")
        monkeypatch.setattr(svc.store, "read_at", read_at)


def test_the_web_process_needs_no_engine_module():
    """The web process has no DEXRAG_MVP and so another table of products: it reads none."""
    args = [[record(f"OMSX（OMS1、OMS2） {ITEM}", "model", states(ITEM)["model"][0])], ITEM, states(ITEM)["model"][0]]
    child = "import json,sys,turn; out=turn.chat(*json.loads(sys.argv[1])); print(json.dumps([out, sorted({'retrieve','scope','mvp4','torch','reason'} & set(sys.modules))]))"
    p = subprocess.run([sys.executable, "-c", child, json.dumps(args)], cwd=str(REPO), capture_output=True, text=True, timeout=120,
                       env={k: v for k, v in os.environ.items() if k != "DEXRAG_MVP"})
    assert p.returncode == 0, p.stderr[-2000:]
    assert json.loads(p.stdout) == [json.loads(json.dumps(turn.chat(*args))), []]


# --- a reply that does not pass goes back once, with the reason ---
GOOD = f"EV 的{OTHER_ITEM}"
NOT_USED = [({"question": f"DEV 跟 EV 的{OTHER_ITEM}"}, "product: "), ({"question": f"EV 的 77 {OTHER_ITEM}"}, "not in the chat: 77"),
            ({"question": "What is the EV housing made of?"}, "another language"), ({"question": f"EV 的{ITEM}", "other": "new"}, "an old question called new"),
            ({"question": ""}, "empty"), ({"question": "長" * 501}, "too long"), ({"understood": False, "question": "x", "other": "new"}, "not understood"),
            (NONE, "none: "), (NONE, turn.IN_A_LANGUAGE)]


@pytest.mark.parametrize("first,why", NOT_USED, ids=[w for _, w in NOT_USED])
def test_the_model_is_told_why_and_asked_once_more(pipe, first, why):
    typed, good = {"none: ": (f"那 04-01 的{OTHER_ITEM}呢", f"EV 04-01 的{OTHER_ITEM}"), turn.IN_A_LANGUAGE: ("請用英文回答", "What is the EV winding limit?")}.get(why, (f"那{OTHER_ITEM}呢", GOOD))
    good = {"question": good}
    req = request(typed, f"EV 的{ITEM}")
    pipe.engine.said = [first, good]
    out = pipe.run_request(req)
    note = out["reply"]["trace"]["turn"]
    assert out["question"] == pipe.engine.asked[-1] == good["question"] and note["used"] and note["first"]["why"].startswith(why)
    one, two = (m for m, *_ in pipe.engine.chats)
    assert two[:2] == one and [m["role"] for m in two[2:]] == ["assistant", "user"]
    assert two[2]["content"] == note["first"]["said"] and note["first"]["why"] in two[3]["content"]
    # a second one that does not pass, or a lost connection, ends it: the rules read the message
    as_today = outcome(pipe, {k: v for k, v in req.items() if k != "chat"})
    for second in ({"question": f"BVP 的{OTHER_ITEM}"}, TimeoutError(), "no json"):
        n = len(pipe.engine.chats)
        pipe.engine.said = [first, second]
        assert outcome(pipe, req) == as_today and len(pipe.engine.chats) == n + 2


def test_every_reason_has_its_words_for_the_model():
    assert {w.split(":")[0].strip() for _, w in NOT_USED} | {"the same name asked for again", "comparison lost", turn.NOT_WISHED, turn.BACK} == set(turn.AGAIN)


def test_a_question_about_no_product_is_used_when_the_model_says_so(pipe):
    pipe.engine.said = {"question": "你們有哪些機種具備這種外殼", "other": "new", "about": [turn.NO_PRODUCT]}
    out = pipe.run_request(request("你們哪些機種有這種外殼", f"DEV 的{ITEM}"))
    assert out["question"] == "你們有哪些機種具備這種外殼" and out["reply"]["trace"]["turn"]["used"] and len(pipe.engine.chats) == 1
    pipe.engine.said = {"question": OTHER_ITEM, "about": [turn.NO_PRODUCT]}  # but never of a message that names one
    out = pipe.run_request(request(f"DEV 的{OTHER_ITEM}", f"DEV 的{ITEM}"))
    assert "DEV" in out["question"] and not out["reply"]["trace"]["turn"]["used"]


# --- a message that asks nothing ---
def test_a_message_that_asks_nothing_is_not_looked_up(site):
    svc = site()
    svc.engine.answers = ("DEV",)
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    n = len(svc.engine.asked)
    svc.engine.said = NONE
    body = t.say("我去看標籤")
    assert (body["desk"], body["status"], body["text"]) == ("nothing", "desk", desk.front_reply("nothing", "我去看標籤")["text"]) and "trace" not in body
    assert len(svc.engine.asked) == n and len(svc.engine.chats) == 1
    rec = svc.records()[-1]
    assert (rec["question_asked"], rec["route_kind"], rec["outcome"], rec["trace"]["turn"]["other"]) == ("我去看標籤", "desk_nothing", "desk", "none")
    assert rec["trace"]["turn"]["message_is"] == turn.SMALL_TALK
    svc.engine.said = {"question": f"DEV 的{OTHER_ITEM}"}  # what was spoken of before it still is
    t.say(f"那{OTHER_ITEM}呢")
    assert svc.sent[-1]["chat"]["last"] == f"DEV 的{ITEM}" and svc.engine.asked[-1] == f"DEV 的{OTHER_ITEM}"


def test_a_message_with_a_product_a_number_or_a_code_always_asks_something(pipe):
    for typed in ("EV 呢", "7", "第 3 腳", "STO", "CN3", "ＣＮ３"):
        req = request(typed, f"DEV 的{ITEM}")
        pipe.engine.said = NONE
        out = pipe.run_request(req)
        assert out["reply"]["trace"]["turn"]["why"].startswith("none") and pipe.engine.asked[-1] == out["question"], typed
    for typed in ("好的 我先看一下", "OK 我先看一下", "one moment please"):
        assert pipe.run_request(request(typed, f"DEV 的{ITEM}"))["reply"]["route"] == "desk_nothing", typed


@pytest.mark.parametrize("first,typed", [(f"DEV 的{ITEM}", "那我先把接地線拆掉"), ("What is the DEV winding limit?", "I will take the earth wire off then")])
def test_the_reply_to_none_consents_to_nothing(site, first, typed):
    """Should the model take what will be done to the machine for a message that asks nothing."""
    svc = site()
    svc.engine.answers = ("DEV",)
    t = Talk(svc)
    t.say(first)
    svc.engine.said = NONE
    body = t.say(typed)
    zh = body["lang"] == "zh"
    assert zh == (desk.lang(first) == "zh") and ("沒有查手冊" if zh else "manuals were not searched") in body["sections"]["answer"][0]["text"]
    first_step = body["sections"]["next"][0]
    assert all(x in first_step for x in (("接線", "改設定", "動到機器", "寫成問題", "沒有查過的做法請先不要進行") if zh else ("wiring", "setting", "machine", "as a question", "do not do it before it has been looked up")))
    assert not any(x in body["text"].casefold() for x in (("好", "可以", "沒問題", "收到", "了解", "感謝") if zh else ("okay", "yes", "fine", "sure", "go ahead", "thank")))


def test_what_will_be_done_to_the_machine_is_looked_up(site):
    svc = site()
    svc.engine.answers = ("DEV",)
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    svc.engine.said = {"question": "DEV 的接地線可以拆掉嗎"}
    assert t.say("那我先把接地線拆掉")["desk"] == "answer" and svc.engine.asked[-1] == "DEV 的接地線可以拆掉嗎"


# --- the language the customer asks for ---
def test_a_wish_for_a_language_is_read_by_the_model_too(site):
    svc = site()
    svc.engine.answers = PRODUCTS
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    for typed, question in (("請用英文回答", "What is the DEV winding limit?"), (f"那{OTHER_ITEM}呢", "What is the DEV housing made of?"), ("那 EV 呢", "What is the EV housing made of?"),
                            ("and the weight", "What is the EV weight?"), ("請改用中文回答", "EV 的重量"), ("那低溫呢", "EV 的低溫")):
        svc.engine.said = {"question": question}
        body = t.say(typed)
        assert svc.engine.asked[-1] == question and body["lang"] == ("en" if question.startswith("What") else "zh"), typed
    lines = svc.engine.chats[-1][0][1]["content"].split("\n")
    assert "Customer 2: 請用英文回答" in lines and not any("（" in x for x in lines if x.startswith("Customer"))


def test_a_wish_for_a_language_is_no_small_talk(site):
    """Taken for one, it goes back once; the open question is then asked in that language, by the model or else by the rules."""
    for second, looked in (({"question": "What is the DEV winding limit?"}, "What is the DEV winding limit?"), (NONE, f"DEV 的{ITEM}（請用英文回答）")):
        svc = site()
        svc.engine.answers = PRODUCTS
        t = Talk(svc)
        t.say(f"DEV 的{ITEM}")
        svc.engine.said = [NONE, second]
        body = t.say("請用英文回答")
        note = svc.records()[-1]["trace"]["turn"]
        assert (svc.engine.asked[-1], note["first"]["why"], body["desk"]) == (looked, turn.IN_A_LANGUAGE, "answer")
    # a language no rule reads as a wish: the model is asked once more, and may stay with it
    svc.engine.said = [NONE, NONE]
    assert t.say("中文字很清楚 辛苦了")["desk"] == "nothing" and svc.records()[-1]["trace"]["turn"]["first"]["why"] == turn.IN_A_LANGUAGE


@pytest.mark.parametrize("asks,wrong,right", [("please answer in English", f"DEV 的{OTHER_ITEM}", "What is the DEV housing made of?"), ("請用中文回答", "What is the DEV housing made of?", f"DEV 的{OTHER_ITEM}")])
def test_a_question_in_another_language_than_the_one_asked_for_goes_back_once(pipe, asks, wrong, right):
    typed = f"那{OTHER_ITEM}呢" if "English" in asks else "and the housing?"  # written in the language the customer writes in
    before = f"DEV 的{ITEM}"
    req = {"question": typed, "state": {"last": before}, "chat": turn.chat([record(before), record(asks)], before, None)}
    for second in (right, wrong):  # the model may stay with it: the customer can have taken the wish back in words no rule knows
        n = len(pipe.engine.chats)
        pipe.engine.said = [{"question": wrong}, {"question": second}]
        out = pipe.run_request(req)
        note = out["reply"]["trace"]["turn"]
        assert (out["question"], note["used"], note["first"]["why"], len(pipe.engine.chats) - n) == (second, True, turn.NOT_WISHED, 2)
    pipe.engine.said = [{"question": wrong}, {"question": f"{wrong} 77 V"}]  # and nothing else may be wrong with it: the first one is used
    assert pipe.run_request(req)["question"] == pipe.engine.asked[-1] == wrong
    pipe.engine.said = {"question": f"{wrong} 77 V"}
    assert not pipe.run_request(req)["reply"]["trace"]["turn"]["used"]


@pytest.mark.parametrize("second,why", [(NONE, "none"), ({"understood": False, "question": "x"}, "not understood"), (TimeoutError(), "TimeoutError"), ("no json", "JSONDecodeError"),
                                        ({"question": f"BVP 的{OTHER_ITEM}"}, "product: BVP"),
                                        ({"question": f"DEV 77 {OTHER_ITEM}"}, "not in the chat: 77")], ids=lambda x: x if isinstance(x, str) else "")
@pytest.mark.parametrize("kind", ["answered", "model"])
def test_a_question_with_only_its_language_against_it_outlives_a_worse_second_reply(pipe, second, why, kind):
    before, asks, first = f"DEV 的{ITEM}", "please answer in English", f"DEV 的{OTHER_ITEM}"
    state, desk_ = states(before)[kind]
    pipe.engine.said = [{"question": first}, second]
    out = pipe.run_request({"question": f"那{OTHER_ITEM}呢", "state": state or {"last": before},
                            "chat": turn.chat([record(before), record(asks, desk_, state, question_asked=before)], before, state)})
    note = out["reply"]["trace"]["turn"]
    assert (out["question"], pipe.engine.asked[-1], note["used"], note["other"]) == (first, first, True, "same")
    assert note["first"]["why"] == turn.NOT_WISHED and note["second"].startswith(why) and first in note["heard"]


@pytest.mark.parametrize("kind", ["answered", "model"])
def test_none_is_not_accepted_after_a_question_was_written(pipe, kind):
    """Whatever was wrong with that question: the message asks something, so it is read by the rules."""
    before = f"DEV 的{ITEM}"
    req = request(f"那{OTHER_ITEM}呢", before, *states(before)[kind])
    as_today = outcome(pipe, {k: v for k, v in req.items() if k != "chat"})
    for first in ({"question": f"BVP 的{OTHER_ITEM}"}, {"question": f"DEV 77 {OTHER_ITEM}"}, {"question": "What is the DEV housing made of?"}):
        pipe.engine.said = [first, NONE]
        assert outcome(pipe, req) == as_today, first
        pipe.engine.said = [first, NONE]
        note = pipe.run_request(req)["reply"]["trace"]["turn"]
        assert not note["used"] and note["why"].startswith("none"), first
    for first in ({"question": ""}, {"understood": False, "other": "new", "question": "x"}):  # none was written
        pipe.engine.said = [first, NONE]
        assert pipe.run_request(req)["reply"]["trace"]["turn"]["used"], first


# --- not understood: the ask-back stays ---
@pytest.mark.parametrize("first,reply,want", [(ITEM + "是多少", "DEV", f"DEV 的{ITEM}是多少"), (f"DVE 的{ITEM}", "是", f"DEV 的{ITEM}")])
def test_a_customer_who_needs_a_moment_is_asked_the_same_again(site, first, reply, want):
    svc = site()
    t = Talk(svc)
    asks = t.say(first)
    n = len(svc.engine.asked)
    for said in ({"understood": False, "question": "我去看標籤"}, NONE, NONE | {"understood": False}):
        svc.engine.said = said
        again = t.say("我去看標籤")
        assert (again["desk"], again["text"], again["options"], again["state"], again["question"]) == ("model", asks["text"], asks["options"], asks["state"], first)
    assert len(svc.engine.asked) == n
    svc.engine.said = {"question": want}
    t.say(reply)
    assert svc.engine.asked[-1] == want


def test_an_ask_back_for_a_detail_is_counted_as_before(site):
    svc = site()
    svc.engine.missing = "item"
    t = Talk(svc)
    first = "DEV 有點問題"
    assert t.say(first)["desk"] == "detail"
    svc.engine.said = {"understood": False, "question": "我去看標籤"}
    second = t.say("我去看標籤")
    assert (second["desk"], second["state"]["pending"]) == ("detail", first)
    third = t.say("我去看標籤")
    assert (third["desk"], third["question"], third.get("state"), len(svc.engine.asked)) == ("engineer", first, None, 1)


def test_not_understood_is_no_reason_to_ask_back_where_nothing_was_asked_or_the_matter_is_new(pipe):
    before = f"DEV 的{ITEM}"
    for kind, (state, desk_) in states(before).items():
        for other in ("same", "new"):
            if (other, desk_ in ("model", "detail")) != ("same", True):
                req = request("我去看標籤", before, state, desk_)
                pipe.engine.said = {"understood": False, "question": "我去看標籤", "other": other}
                assert outcome(pipe, req) == outcome(pipe, {k: v for k, v in req.items() if k != "chat"}), (kind, other)


# --- what the program puts into a question: the message goes the way it goes without the switch ---
SERIES = ("DEV", "M0X", "BVP", "OMSX")
OBJECT = "6041h 的差別"
STARTS = [(OBJECT, "OMSX"), (OBJECT, "是 OMSX 的")]
SAID = [{"question": q, "other": other} for other in ("same", "new") for q in (f"OMSX 的 {OBJECT}", f"DEV 的{ITEM}", f"EV 的{OTHER_ITEM}", f"What is the DEV {ITEM}?")] + [
    {"understood": False, "question": "MB-"}, TimeoutError()]


def played(svc, messages, said):
    """What reached the engine and what the customer got, message by message."""
    svc.engine.answers, svc.engine.series = (*PRODUCTS, "M0X"), SERIES
    n, talk, got = len(svc.engine.asked), Talk(svc), []
    for typed in messages:
        svc.engine.said = next(said)
        body = talk.say(typed)
        got.append([body.get(k) for k in ("question", "desk", "lang", "text", "options", "state")])
    return svc.engine.asked[n:], got


@pytest.mark.parametrize("start", STARTS, ids=str)
def test_the_models_of_a_chosen_series_are_carried_by_the_rules_whatever_the_model_says(site, start):
    on, off, said = site(), site(False), itertools.cycle(SAID)
    for further in (("那 6040h 呢", "那 6042h 呢"), (f"那{OTHER_ITEM}呢",)):
        messages = [*start, *further]
        with_it, without = played(on, messages, said), played(off, messages, said)
        assert with_it == without, messages
        assert "（OMS1、OMS2）" in without[0][-1], messages  # there was something to lose
    assert not on.engine.chats


def test_after_the_series_the_model_reads_again(site):
    """Once a question without its models was looked up, the series is a word of the chat like any other."""
    svc = site()
    svc.engine.said = {"question": f"DEV 的{OTHER_ITEM}"}
    played(svc, [OBJECT, "OMSX", f"DEV 的{ITEM}是多少"], itertools.repeat(svc.engine.said))
    assert not svc.engine.chats
    played(svc, [OBJECT, "OMSX", f"DEV 的{ITEM}是多少", f"那{OTHER_ITEM}呢"], itertools.repeat(svc.engine.said))
    assert len(svc.engine.chats) == 1 and svc.engine.asked[-1] == f"DEV 的{OTHER_ITEM}"


@pytest.mark.parametrize("kind", states(""))
def test_every_form_the_program_writes_is_seen_in_the_last_question_and_the_one_that_waits(pipe, kind):
    typed, plain = "那 6040h 呢", f"DEV 的{ITEM}"
    for before in (f"OMSX（OMS1、OMS2） {OBJECT}", f"（OMS1、OMS2） OMSX 的 {OBJECT}", f"OMSX（OMS2） {OBJECT}", f"OMSX（EV、EV） {OBJECT}", f"那低溫呢（上一題：OMSX（OMS1、OMS2） {OBJECT}）"):
        state, desk_ = states(before)[kind]
        for chat, sent in ((turn.chat([record(before, desk_, state)], before, state), state),  # the last question
                           (turn.chat([record(plain, desk_, state)], plain, state), state)):  # the one that waits
            if before not in (chat["last"], (state or {}).get("pending")):
                continue  # "answered": nothing waits
            pipe.engine.said = {"question": f"DEV 的 6040h {ITEM}"}
            req = {"question": typed, "state": sent or {"last": chat["last"]}, "chat": chat}
            assert outcome(pipe, req) == outcome(pipe, {k: v for k, v in req.items() if k != "chat"}), before
    assert not pipe.engine.chats


def test_a_message_that_chooses_a_series_and_one_that_does_not():
    waits = {"pending": OBJECT, "candidates": list(SERIES), "inferred": False}
    for typed in ("OMSX", "omsx 的", "ＯＭＳＸ", "0MSX", "M0X"):
        assert turn._put_in((OBJECT,), typed, waits), typed
        for state in (None, waits | {"candidates": []}, waits | {"inferred": True}):
            assert turn._put_in((OBJECT,), typed, state) is None, typed  # the rules put nothing in there either
    assert turn._put_in((OBJECT,), "我去看標籤", waits) is None
    for own in ("驅動器（LED 閃 7 下）", "鮑率（單位）", "英文手冊第幾頁"):
        assert turn._put_in((own,), "那低溫呢", None) is None, own


def test_english_please_to_a_mistyped_name_ends_as_it_does_today(site):
    on, off = site(), site(False)
    said = [played(svc, (f"DVE 的{ITEM}", "in English please", "in English please"), itertools.repeat({"question": f"DEV 的{ITEM}"})) for svc in (on, off)]
    assert said[0] == said[1] and on.engine.chats  # the customer has not said DEV: the model may not


# --- safety, and what the customer sees ---
RUNS = "馬達停不下來"


@pytest.mark.parametrize("first,typed,question", [(f"DEV {RUNS}", "換成 EV 呢", "EV 的停止方式"), (RUNS, "DEV", "DEV 的停止方式"), (f"DVE {RUNS}", "對", "DEV 的停止方式")])
def test_the_safety_sentence_reads_the_customers_own_words(site, first, typed, question):
    svc = site()
    svc.engine.answers = PRODUCTS
    t = Talk(svc)
    assert desk.danger(first) == "unsure" and t.say(first)["warning"] == desk.SAFETY["zh"]
    assert not desk.danger(question)
    svc.engine.said = {"question": question}
    body = t.say(typed)
    assert svc.engine.asked[-1] == question and (body["warning"], body["ticket_offer"]) == (desk.SAFETY["zh"], "engineering")
    queue = tickets.Tickets(by_mail=True)  # as after a restart
    queue.load(svc.cfg.logs)
    assert body["request_id"] in queue.urgent


def test_a_new_matter_after_an_answered_one_has_no_safety_sentence(site):
    svc = site()
    svc.engine.answers = PRODUCTS
    t = Talk(svc)
    t.say(f"DEV {RUNS}")
    svc.engine.said = {"question": f"EV 的{OTHER_ITEM}", "other": "new"}
    assert "warning" not in t.say(f"EV 的{OTHER_ITEM}")


def test_what_may_be_an_accident_is_looked_up_by_itself(site):
    svc = site()
    t = Talk(svc)
    t.say(ITEM + "是多少")
    assert t.say(f"DEV {RUNS}")["warning"] == desk.SAFETY["zh"]
    assert "chat" not in svc.sent[-1] and not svc.engine.chats and svc.engine.asked[-1] == f"DEV {RUNS}"


def test_one_line_says_how_the_message_was_read(site):
    svc = site()
    svc.engine.answers = ("LC1",)
    t = Talk(svc)
    t.say(f"LC1 的{ITEM}")
    for typed, question, kind in (("那低溫呢", "LC1 的低溫", "answer"), ("換成 EV 呢", "EV 的低溫", "notfound"), ("0MS2", "0MS2 的低溫", "notfound")):
        svc.engine.said = {"question": question}
        body = t.say(typed)
        first = body["sections"]["answer"][0]["text"]
        assert (body["desk"], first.split("\n")[0]) == (kind, "您要查的是：" + question) and "您要查的是：" + question in body["text"], typed
        assert ("您輸入「0MS2」" in first) == (typed == "0MS2")
    assert not any(x in svc.engine.chats[-1][0][1]["content"] for x in ("您要查的是", "您輸入"))
    svc.engine.said = {"question": "EV 的低溫？"}
    assert "您要查的是" not in t.say("EV的低溫")["text"]  # the same words
    svc.engine.said = {"question": "What is the EV weight?"}
    assert t.say("and how heavy is the EV")["sections"]["answer"][0]["text"].startswith("Looking up: What is the EV weight?\n")
    t = Talk(svc)
    t.say(ITEM + "是多少")
    svc.engine.said = {"question": f"DVE 的{ITEM}"}
    body = t.say("DVE")  # an ask-back says it too
    assert body["desk"] == "model" and body["sections"]["answer"][0]["text"].startswith(f"您要查的是：DVE 的{ITEM}\n手冊裡沒有「DVE」")


@pytest.mark.parametrize("other,kind", [("new", "model"), ("same", "notfound")])
def test_a_new_question_without_a_model_is_asked_for_one(site, other, kind):
    svc = site()
    svc.engine.nxt = "ask_product"
    t = Talk(svc)
    assert t.say(ITEM + "是多少")["desk"] == "model"
    svc.engine.said = {"question": "CANopen 節點上限", "other": other}
    assert t.say("CANopen 節點的上限")["desk"] == kind


def test_the_record_says_what_was_made_of_it_and_the_customer_is_not_told(site):
    svc = site()
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    for question, used in ((f"EV 的{ITEM}", True), (f"BVP 的{ITEM}", False)):
        svc.engine.said = {"question": question, "holds": [{"said": "沒有寫進題目的", "from": 1}]}
        body = t.say("換成 EV 呢")
        note = svc.records()[-1]["trace"]["turn"]
        assert not used or (note["message_is"], note["about"], note["holds"][0]["said"]) == ("asks", ["EV"], "沒有寫進題目的")
        assert "沒有寫進題目的" not in json.dumps(body, ensure_ascii=False) + svc.engine.asked[-1]
        assert note["used"] is used and question in note["said"] and note["s"] >= 0 and ("why" in note) is not used
        assert "trace" not in body and '"understood"' not in json.dumps(body)


def test_the_engine_is_asked_once_more_after_a_lost_connection_but_the_model_is_not(pipe):
    pipe.engine.said = {"question": f"EV 的{ITEM}"}
    real, calls = type(pipe.engine).ask, []

    def ask(question, mode=None):
        calls.append(question)
        if len(calls) == 1:
            raise ConnectionResetError
        return real(pipe.engine, question, mode)
    pipe.engine.ask = ask
    out = pipe.run_request(request("換成 EV 呢", f"DEV 的{ITEM}"))
    assert calls == [f"EV 的{ITEM}"] * 2 and len(pipe.engine.chats) == 1 and out["question"] == f"EV 的{ITEM}"
    assert out["reply"]["reply"] == mvp4.ABSTAIN["zh"]


# --- a question about several products, and then one more ---
SEVERAL = (("OMS2E", "OMS2C"), ("EV", "LC1"), ("OMS1", "OMS2"), ("DEV", "BVP", "M1"))


@pytest.mark.parametrize("names", SEVERAL, ids="-".join)
@pytest.mark.parametrize("typed", ["那 RMS1 呢", "換成 RMS1", "RMS1", "what about the RMS1"])
def test_one_more_product_is_put_beside_a_comparison_not_into_it(names, typed):
    last = " 和 ".join(names) + f" 的{ITEM}差在哪"
    out = asked.follow_up(typed, last)
    assert out.startswith(typed) and last in out and all(out.count(x) == last.count(x) for x in names), out
    again = asked.follow_up("那 AFS 呢", out)  # and one more: the comparison stays, not the product in between
    assert again == f"那 AFS 呢（上一題：{last}）"


def test_one_product_is_replaced_as_before():
    for last, want in ((f"EV 的{ITEM}", f"BVP 的{ITEM}"), (f"EV 的{ITEM}，EV 有標嗎", f"BVP 的{ITEM}，BVP 有標嗎"),
                       (f"EV 的 EVDR-K045CQ {ITEM}", f"BVP 的 BVP {ITEM}"), (f"OMS2 的 OMS2C-N015RE {ITEM}", f"BVP 的 BVP {ITEM}")):
        assert asked.follow_up("那 BVP 呢", last) == want


@pytest.mark.parametrize("names,right", [(("OMS2E", "OMS2C"), "OMS1 和 OMS2"), (("OMS2E", "OMS2C"), "OMS2E、OMS2C 和 OMS1"), (("EV", "LC1"), "OMS1、EV 和 LC1"), (("EV", "LC1"), "OMS1 和 EV")])
def test_the_model_may_compare_the_new_product_with_those_before(site, names, right):
    svc = site()
    t = Talk(svc)
    t.say(" 和 ".join(names) + f" 的{ITEM}差在哪")
    svc.engine.said = {"question": f"{right} 的{ITEM}差在哪"}
    t.say("那 OMS1 呢")
    note = svc.records()[-1]["trace"]["turn"]
    assert (svc.engine.asked[-1], note["used"], "first" in note) == (f"{right} 的{ITEM}差在哪", True, False)


@pytest.mark.parametrize("last,typed,said", [
    ("OMS2E 和 OMS2C 差在哪", "那 OMS1 呢", {"question": "OMS1 和 EV 差在哪"}),  # in no message
    ("OMS2E 和 OMS2C 差在哪", "那 OMS1 呢", {"question": "OMS2E 和 OMS2C 差在哪"}),  # the one just named is not in it
    ("OMS2E 和 OMS2C 差在哪", f"那 OMS1 的{ITEM}呢", {"question": f"OMS1 和 OMS2 的{ITEM}", "other": "new"}),  # another matter
    (f"EV 的{ITEM}", "那 OMS1 呢", {"question": f"EV 的{ITEM}"})])
def test_a_stray_product_is_refused_as_before(pipe, last, typed, said):
    pipe.engine.said = said
    note = pipe.run_request(request(typed, last))["reply"]["trace"]["turn"]
    assert not note["used"] and note["why"].startswith("product: ")


def test_only_the_question_before_counts(pipe):
    """A comparison further back lends its products to nothing."""
    old, last = "OMS2E 和 OMS2C 差在哪", f"EV 的{ITEM}"
    pipe.engine.said = {"question": f"OMS1 和 OMS2 的{ITEM}"}
    out = pipe.run_request({"question": "那 OMS1 呢", "state": {"last": last}, "chat": turn.chat([record(old), record(last)], last, None)})
    assert not out["reply"]["trace"]["turn"]["used"] and out["question"] == f"OMS1 的{ITEM}"


# --- a message that says what is or will be done to the machine ---
@pytest.mark.parametrize("typed,lg,answers", [("那我把它改成 14 了", "zh", True), ("那我把它改成 14 了", "zh", False), ("I will set it to 14 now", "en", True)])
def test_a_reply_to_an_action_says_first_that_it_is_no_approval(site, typed, lg, answers):
    svc = site()
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    svc.engine.said = {"message_is": desk.DOES, "question": f"DEV 的{ITEM}" if lg == "zh" else "DEV winding limit"}
    svc.engine.answers = (svc.engine.said["question"],) if answers else ()
    body = t.say(typed)
    assert body["sections"]["notes"][0] == {"text": desk.NOT_APPROVED[body["lang"]], "item": None} and body["text"].count(desk.NOT_APPROVED[body["lang"]]) == 1
    assert "warning" not in body and body["desk"] in (("answer",) if answers else ("notfound", "engineer", "detail"))


@pytest.mark.parametrize("kind", [k for k in turn.KINDS if k not in (desk.DOES, turn.SMALL_TALK)])
def test_no_other_message_gets_that_note(site, kind):
    svc = site()
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    svc.engine.said = {"message_is": kind, "question": f"DEV 的{ITEM}"}
    assert desk.NOT_APPROVED["zh"] not in t.say("那個呢")["text"]
