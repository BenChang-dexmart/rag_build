"""DEXRAG_TURN (docs/briefs/2026-12-24/turn-spec.md), CPU: a stand-in says what the model would. The rest is the service: /api/ask, the
records, the worker's pipeline, the engine's entry, the desk. Sentences are made of the registry's products, one item, numbers and units,
for every state a chat can be in; ways of speaking are not listed here, they are measured on the host."""
from __future__ import annotations

import itertools
import json
import os
import subprocess
import sys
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
from deploy.tests import helpers as H  # noqa: E402
from test_detail import Engine as Fact, Talk  # noqa: E402

PRODUCTS = ("DEV", "EV", "BVP", "M1", "LC1", "OMS2")
ITEM, OTHER_ITEM = "繞線溫度上限", "外殼材質"
C, S = turn.CUSTOMER, turn.SERVICE


class Engine(Fact):
    """test_detail's fact route and controller; `said`: what the model makes of the chat, a dict, a raw reply or an exception."""

    def __init__(self):
        super().__init__(missing="none")
        self.said, self.chats, self.series = {}, [], ()

    def _ask_fact(self, question, *a, **k):
        out = super()._ask_fact(question, *a, **k)
        if out["status"] == "clarify":  # `series`: the ones it asks for, as for an object they print differently
            out["state"]["candidates"] = list(self.series)
        return out

    def call_llm(self, question, messages, schema=None, max_tokens=None, timeout=180):
        if schema is not turn.SCHEMA:
            return super().call_llm(question, messages, schema, max_tokens, timeout)
        self.chats.append((messages, max_tokens, timeout))
        if isinstance(self.said, Exception):
            raise self.said
        return self.said if isinstance(self.said, str) else json.dumps({"understood": True, "other": "same"} | self.said, ensure_ascii=False)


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
    return {"question": typed, "state": state or {"last": question}, "chat": turn.chat([record(question, kind, state)], question, state, typed)}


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
    assert (system["content"], max_tokens, timeout) == (turn.PROMPT.read_text("utf-8"), 300, 10)
    assert user["content"] == f"Customer: {before}\nService: 合成回覆\nCustomer: 再查一次"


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
                                  {"question": f"DEV 的{ITEM}", "understood": "yes"}, {"question": f"DEV 的{ITEM}", "understood": False}])
def test_whatever_fails_goes_the_way_it_goes_today(pipe, said):
    before = f"DEV 的{ITEM}"
    for typed in ("換成 EV 呢", "再查一次"):
        req = request(typed, before)
        as_today = outcome(pipe, {k: v for k, v in req.items() if k != "chat"})
        pipe.engine.said = said
        assert outcome(pipe, req) == as_today
        note = pipe.run_request(req)["reply"]["trace"]["turn"]
        assert note["used"] is False and note["why"] and "s" in note


def test_a_broken_chat_or_check_goes_the_way_it_goes_today(pipe, monkeypatch):
    req = request("換成 EV 呢", f"DEV 的{ITEM}")
    as_today = outcome(pipe, {k: v for k, v in req.items() if k != "chat"})
    pipe.engine.said = {"question": f"EV 的{ITEM}"}
    good = req["chat"]
    for bad in (*({k: v for k, v in good.items() if k != gone} for gone in good), *(good | {k: 7} for k in ("rows", "last", "state")), good | {"rows": [[1]]}, [1], "x", 5):
        out = pipe.run_request(req | {"chat": bad})
        assert out["question"] == as_today["question"] and out["reply"]["reply"] == as_today["reply"]["reply"], bad
    monkeypatch.setattr(turn, "check", mock.Mock(side_effect=RuntimeError()))
    assert outcome(pipe, req) == as_today


def checked(question, words, rows, state=None, other="same", before=""):
    return turn.check(question, other, words, rows, state or {}, before)


def test_the_product_is_the_one_the_customer_named_last():
    for p, q in itertools.permutations(PRODUCTS, 2):
        older, newer = [C, f"{q} 的{ITEM}"], [C, f"{p} 的{ITEM}"]
        for words, rows in ((f"那 {p} 呢", [older]), ("那低溫呢", [older, newer]), ("那低溫呢", [older, newer, [S, f"另有 {q}"]])):
            assert checked(f"{p} 的{ITEM}", words, rows) is None
            for wrong in (f"{q} 的{ITEM}", f"{p} 跟 {q} 的{ITEM}", ITEM):
                assert checked(wrong, words, rows).startswith("product"), (wrong, words)
        asked_for = [[C, ITEM], [S, f"請問是 {p} 還是 {q}"]]  # only we have named them
        assert checked(f"{p} 的{ITEM}", "不曉得", asked_for).startswith("product") and checked(ITEM, "不曉得", asked_for) is None


def test_two_products_named_before_are_both_asked_about():
    for p, q in itertools.permutations(PRODUCTS, 2):
        both = [[C, f"{p} 跟 {q} 的{ITEM}"], [S, "合成回覆"]]
        assert checked(f"{q} 跟 {p} 的{OTHER_ITEM}", f"那{OTHER_ITEM}呢", both) is None
        for one in (p, q):
            assert checked(f"{one} 的{OTHER_ITEM}", f"那{OTHER_ITEM}呢", both).startswith("product")
            assert checked(f"{one} 的{ITEM}", f"那 {one} 呢", both) is None
        assert checked(f"{p} 的{ITEM}", f"不是 {q}，是 {p}", [[C, ITEM]]) is None  # only this message can choose
        assert checked(ITEM, f"{p} 跟 {q}", [[C, ITEM]]).startswith("product")


def test_two_products_stay_both_over_further_messages(site):
    svc = site()
    svc.engine.answers = PRODUCTS
    t = Talk(svc)
    t.say(f"DEV 跟 EV 的{ITEM}")
    svc.engine.said = {"question": f"DEV 的{OTHER_ITEM}"}  # one is lost: not used
    t.say(f"那{OTHER_ITEM}呢")
    assert svc.records()[-1]["trace"]["turn"]["why"].startswith("product") and svc.engine.asked[-1] != f"DEV 的{OTHER_ITEM}"
    for typed, question in (("那低溫呢", "DEV 跟 EV 的低溫"), ("那重量呢", "DEV 跟 EV 的重量"), ("只看 EV", "EV 的重量"), ("那低溫呢", "EV 的低溫")):
        svc.engine.said = {"question": question}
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


def test_numbers_units_and_codes():
    rows = [[C, "DEV 接 48 V、5A，參數 04-01，第三腳"], [S, "請問閃幾下？CN3 有 12 個腳位"]]
    for ok in ("48V", "48 V", "5 A", "04-01", "第 3 腳", "CN3", "cn3", "12 個"):
        assert checked(f"DEV {ok} {ITEM}", "再查一次", rows) is None, ok
    for no in ("48", "48A", "5 V", "5", "04-02", "4-01", "第四腳", "CN4", "12 V", "CN 3"):
        assert (checked(f"DEV {no} {ITEM}", "再查一次", rows) or "").startswith("not in the chat"), no
    assert checked("DEV 燈閃 7 下", "7", rows) is None  # the unit is the one we asked for
    assert checked("DEV 7 rpm", "7", rows).startswith("not in the chat")
    english = [[C, "What is the DEV winding limit?"]]
    assert checked("What is the DEV housing made of?", "and the housing?", english) is None  # words are the model's own, codes are not
    for no in ("What is the DEV PWM limit?", "What is the DEV limit at 5 A?", "What is the DEV CANopen limit?"):
        assert checked(no, "and the housing?", english).startswith("not in the chat"), no


def test_the_language_an_old_question_and_the_length():
    zh, en = f"DEV 的{ITEM}", "What is the DEV winding limit?"
    assert checked("What is the EV winding limit?", "EV", [[C, en]], before=en) is None and checked(f"EV 的{ITEM}", "EV", [[C, zh]], before=zh) is None
    for question, words, before in ((f"EV 的{ITEM}", "EV", en), (f"EV 的{ITEM}", "how about the EV", zh), ("What is the EV winding limit?", "換成 EV 呢", en)):
        assert checked(question, words, [[C, before]], before=before) == "another language"
    assert checked(zh, OTHER_ITEM, [[C, zh]], other="new") == "an old question called new" and checked(zh + "？", zh, [[C, zh]], other="new") is None
    assert (checked("", "x", []), checked("長" * 501, "x", [])) == ("empty", "too long")


# --- the chat the model is given ---
def test_the_customers_lines_are_the_customers_words():
    rows = lambda asked_, typed="再查一次", **k: turn.chat([record("換成 EV 呢", question_asked=asked_, **k)], asked_, None, typed)["rows"][:-1]  # noqa: E731
    assert rows(f"EV 的{ITEM}（請用英文回答）") == rows(f"EV 的{ITEM}（以英文回答）") == [[C, f"EV 的{ITEM}"]]
    assert rows(f"換成 EV 呢（上一題：DEV 的{ITEM}）（請用英文回答）") == [[C, f"DEV 的{ITEM}"], [C, "換成 EV 呢"]]
    assert rows(f"OMSX（OMS1、OMS2） {ITEM}") == rows(f"（OMS1、OMS2） OMSX {ITEM}") == [[C, f"OMSX {ITEM}"]]
    assert rows(f"（OMS1、OMS2） {ITEM}", "（OMS1、OMS2） 的") == [[C, f"（OMS1、OMS2） {ITEM}"]]  # typed by the customer
    assert rows(None) == [[C, "換成 EV 呢"]]


def test_our_lines_are_the_answer_and_nothing_the_model_said():
    said = lambda *a, **k: turn.chat([record("x", *a, **k)], "x", None, "y")["rows"][-1]  # noqa: E731
    line, lead = turn.LINE["zh"] + f"DEV 的{ITEM}", "您輸入「0MS2」，以下依 OMS2 回答。"
    assert said(text=f"{line}\n{lead}\n合成\n回覆", trace={"turn": {"line": line}, "corrected": {"lead": lead}}) == [S, "合成 回覆"]
    assert said(text="長" * 400) == [S, "長" * 300] and said(status="error") == [S, "(no answer)"]
    asks = record("x", "model", text="請問型號？")
    asks["view"]["body"]["options"] = ["DEV", "EV"]
    got = turn.chat([asks], "x", None, "y")
    assert got["rows"][-1] == [S, "請問型號？ DEV、EV"] and got["asks"] and not turn.chat([record("x")], "x", None, "y")["asks"]


def test_the_question_that_is_still_open_is_always_in_the_chat(site):
    svc = site()
    svc.engine.answers = ("DEV",)
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    for _ in range(4):
        assert t.say("你好")["desk"] == "hello"
    svc.engine.said = {"question": f"EV 的{ITEM}"}
    t.say("換成 EV 呢")
    assert svc.engine.chats[-1][0][1]["content"].startswith(f"Customer: DEV 的{ITEM}\nCustomer: 你好\n") and svc.engine.asked[-1] == f"EV 的{ITEM}"
    waits = {"pending": ITEM + "是多少", "candidates": [], "inferred": False}
    assert turn.chat([record("你好", "hello")], f"DEV 的{OTHER_ITEM}", waits, "EV")["rows"][:2] == [[C, f"DEV 的{OTHER_ITEM}"], [C, ITEM + "是多少"]]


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


def test_the_web_process_needs_no_engine_module():
    """The web process has no DEXRAG_MVP and so another table of products: it reads none."""
    args = [[record(f"OMSX（OMS1、OMS2） {ITEM}（請用英文回答）", "model", states(ITEM)["model"][0])], ITEM, states(ITEM)["model"][0], "BVP"]
    child = "import json,sys,turn; out=turn.chat(*json.loads(sys.argv[1])); print(json.dumps([out, sorted({'retrieve','scope','mvp4','torch','reason'} & set(sys.modules))]))"
    p = subprocess.run([sys.executable, "-c", child, json.dumps(args)], cwd=str(REPO), capture_output=True, text=True, timeout=120,
                       env={k: v for k, v in os.environ.items() if k != "DEXRAG_MVP"})
    assert p.returncode == 0, p.stderr[-2000:]
    assert json.loads(p.stdout) == [json.loads(json.dumps(turn.chat(*args))), []]


# --- not understood: the ask-back stays ---
@pytest.mark.parametrize("first,reply,want", [(ITEM + "是多少", "DEV", f"DEV 的{ITEM}是多少"), (f"DVE 的{ITEM}", "是", f"DEV 的{ITEM}")])
def test_a_customer_who_needs_a_moment_is_asked_the_same_again(site, first, reply, want):
    svc = site()
    t = Talk(svc)
    asks = t.say(first)
    n = len(svc.engine.asked)
    for _ in range(3):
        svc.engine.said = {"understood": False, "question": "我去看標籤"}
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


# --- the language ---
def test_a_language_asked_for_goes_on_with_the_same_matter(site):
    svc = site()
    svc.engine.answers = PRODUCTS
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    assert t.say("in English please")["lang"] == "en"
    assert svc.engine.asked[-1] == f"DEV 的{ITEM}（請用英文回答）" and not svc.engine.chats
    svc.engine.said = {"question": f"EV 的{ITEM}"}
    t.say("EV")  # a model alone has no language of its own
    assert svc.engine.asked[-1] == f"EV 的{ITEM}（請用英文回答）" and "英文" not in svc.engine.chats[-1][0][1]["content"]
    svc.engine.said = {"question": f"LC1 的{ITEM}"}
    assert t.say("那 LC1 呢")["lang"] == "en" and svc.engine.asked[-1] == f"LC1 的{ITEM}（請用英文回答）"
    svc.engine.said = {"question": f"M1 的{ITEM}"}
    assert t.say("那 M1 呢，請用英文回答")["lang"] == "en" and svc.engine.chats[-1][0][1]["content"].endswith("\nCustomer: 那 M1 呢")


def test_a_language_asked_for_with_the_first_question_goes_on(site):
    svc = site()
    svc.engine.answers = PRODUCTS
    t = Talk(svc)
    assert (lambda b: (b["desk"], b["lang"]))(t.say("過壓報警是幾伏？請用英文回答")) == ("model", "en")
    for typed, p, tail in (("DEV 的", "DEV", "（請用英文回答）"), ("那 EV 呢", "EV", "（請用英文回答）"), ("BVP", "BVP", "（請用英文回答）"),
                           ("那 LC1 呢，請用中文回答", "LC1", "（請用中文回答）"), ("那 M1 呢", "M1", "（請用中文回答）")):
        svc.engine.said = {"question": f"{p} 過壓報警是幾伏"}
        assert t.say(typed)["lang"] == ("en" if "英文" in tail else "zh") and svc.engine.asked[-1] == f"{p} 過壓報警是幾伏{tail}", typed
        assert not any(x in svc.engine.chats[-1][0][1]["content"] for x in ("英文", "中文"))
    t = Talk(svc)
    t.say("過壓報警是幾伏？請用英文回答")  # a message in English between them does not end it
    for typed, question in (("and for the DEV", "What is the DEV overvoltage level?"), ("那 EV 呢", "EV 過壓報警是幾伏")):
        svc.engine.said = {"question": question}
        assert t.say(typed)["lang"] == "en" and svc.engine.asked[-1] == question + "（請用英文回答）"
    t = Talk(svc)
    t.say("過壓報警是幾伏？請用英文回答")
    svc.engine.said = {"question": f"DEV 的{ITEM}", "other": "new"}
    assert t.say(f"DEV 的{ITEM}")["lang"] == "zh" and svc.engine.asked[-1] == f"DEV 的{ITEM}"


def test_the_language_we_chose_for_a_code_is_no_wish_of_the_customer(pipe):
    before = "MB-（以英文回答）"
    for typed, question, want in (("BVP", "BVP MB-", "BVP MB-（以英文回答）"), ("那低溫呢", "MB- 的低溫", "MB- 的低溫")):
        pipe.engine.said = {"question": question}
        out = pipe.run_request(request(typed, before))
        assert out["question"] == want and out["reply"]["trace"]["turn"]["used"]


def test_english_please_to_a_mistyped_name_is_left_to_the_rule_that_ends_it(site):
    on, off = site(), site(False)
    said = []
    for svc in (on, off):
        t = Talk(svc)
        said.append([(b["desk"], b["text"], b["question"]) for b in map(t.say, (f"DVE 的{ITEM}", "in English please", "in English please"))])
    assert said[0] == said[1] and not on.engine.chats


# --- the models of a series ---
SERIES = ("DEV", "M0X", "BVP", "OMSX")


def test_a_series_chosen_keeps_its_models_over_further_messages(site):
    svc = site()
    svc.engine.answers, svc.engine.series = (*PRODUCTS, "M0X"), SERIES
    t = Talk(svc)
    assert t.say("6041h 的差別")["state"]["candidates"] == list(SERIES)
    for typed, question, put in (("OMSX", "OMSX 的 6041h 差別", "（OMS1、OMS2） "), ("那 6040h 呢", "OMSX 的 6040h 差別", "（OMS1、OMS2） "),
                                 ("那 6042h 呢", "OMSX 的 6042h 差別", "（OMS1、OMS2） "), ("那 M0X 呢", "M0X 的 6042h 差別", ""),
                                 ("那 DEV 呢", "DEV 的 6042h 差別", ""), ("那 6043h 呢", "DEV 的 6043h 差別", "")):
        svc.engine.said = {"question": question}
        body = t.say(typed)
        assert body["question"] == put + question == svc.engine.asked[-1], typed
        assert "OMS1" not in svc.engine.chats[-1][0][1]["content"] and "OMS1" not in body["text"]
    t = Talk(svc)
    t.say("6041h 的差別？請用英文回答")
    for typed, question in (("OMSX", "OMSX 的 6041h 差別"), ("那 6040h 呢", "OMSX 的 6040h 差別"), ("那 6042h 呢", "OMSX 的 6042h 差別")):  # both go on
        svc.engine.said = {"question": question}
        assert t.say(typed)["question"] == f"（OMS1、OMS2） {question}（請用英文回答）", typed
    for typed, question, other in (("那 OMS1 呢", "OMS1 的 6041h 差別", "same"), ("OMSX 的 OMS1 呢", "OMSX 的 OMS1 的 6041h 差別", "same"),
                                   (f"OMSX 的{ITEM}", f"OMSX 的{ITEM}", "new")):
        t = Talk(svc)
        t.say("6041h 的差別")
        svc.engine.said = {"question": "OMSX 的 6041h 差別"}
        t.say("OMSX")
        svc.engine.said = {"question": question, "other": other}
        assert t.say(typed)["question"] == question and svc.records()[-1]["trace"]["turn"]["used"], typed


@pytest.mark.parametrize("kind", states(""))
def test_the_models_go_on_from_the_question_before_whatever_waits(pipe, kind):
    for before in ("（OMS1、OMS2） OMSX 的 6041h 差別", "OMSX（OMS1、OMS2） 6041h 的差別"):  # as this step writes it, and as the rules do
        state, desk_ = states(before)[kind]
        rec = record("OMSX", desk_, state, question_asked=before)
        pipe.engine.said = {"question": "OMSX 的 6040h 差別"}
        req = {"question": "那 6040h 呢", "state": state or {"last": before}, "chat": turn.chat([rec], before, state, "那 6040h 呢")}
        assert pipe.run_request(req)["question"] == "（OMS1、OMS2） OMSX 的 6040h 差別" == pipe.engine.asked[-1]


def test_models_the_customer_wrote_are_not_ours():
    own = "OMSX（OMS1） 6041h 的差別"
    assert not turn.chat([record(own)], own, None, "那 6040h 呢")["series"]


def test_a_series_gets_its_models_only_after_the_ask_back_for_it(pipe):
    before = "6041h 的差別"
    asks = {"pending": before, "candidates": ["DEV", "M0X", "BVP", "OMSX"], "inferred": False}
    pipe.engine.said = {"question": "OMSX 的 6041h 差別"}
    assert pipe.run_request(request("OMSX", before, asks, "model"))["question"] == "（OMS1、OMS2） OMSX 的 6041h 差別" == pipe.engine.asked[-1]
    for state, other in ((None, "same"), (asks | {"candidates": []}, "same"), (asks | {"inferred": True}, "same"), (asks, "new")):
        pipe.engine.said = {"question": "OMSX 的 6041h 差別", "other": other}
        assert pipe.run_request(request("OMSX", before, state, "model"))["question"] == "OMSX 的 6041h 差別"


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
        svc.engine.said = {"question": question}
        body = t.say("換成 EV 呢")
        note = svc.records()[-1]["trace"]["turn"]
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
