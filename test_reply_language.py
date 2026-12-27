"""DEXRAG_LANG (docs/briefs/2026-12-27/swarm15-spec.md, part L), CPU, no model: a stand-in says what the models would. The language of a sentence, the
language decided from the messages and the wishes, and that all of a reply is in it, whatever becomes of the request."""
from __future__ import annotations

import contextvars
import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import asked  # noqa: E402
import desk  # noqa: E402
import door  # noqa: E402
import look_again  # noqa: E402
import mvp4  # noqa: E402
import reply_language as rl  # noqa: E402
import turn  # noqa: E402
import wish  # noqa: E402
from deploy import app, release, worker  # noqa: E402
from deploy.config import ENGINE_ENV_ABSENT, REPO, T48, lang_on, t48_conf  # noqa: E402
from test_detail import Talk  # noqa: E402
from test_door import KNOWN, at_door  # noqa: E402, F401 — a fixture
from test_turn import ITEM, NONE, site  # noqa: E402, F401 — a fixture

HAN = re.compile(r"[\u3400-\u9fff]")
EN_FROM_NOW = "麻煩你一律 English，先謝了"  # no pattern of asked.py knows it
ZH_FROM_NOW = "Chinese from here on"


# --- the language of a sentence ---
@pytest.mark.parametrize("text,want", [
    ("DEV 的額定電壓是多少", "zh"), ("額定電壓", "zh"), ("OMS2 bus voltage 設多少", "zh"), ("encoder 接線", "zh"), ("只有 D1 on", "zh"), ("CAN 站號", "zh"),
    ("BVP CTRL+ 線徑", "zh"), ("lc1 的 dir-out 是 on 還 off", "zh"), ("ㄟ 等等 DEV", "zh"), ("手冊寫 “do not open the cover” 為什麼", "zh"),
    ("面板顯示 Do not open the cover before power off 要等多久", "zh"),
    ("What is the rated voltage of the DEV?", "en"), ("drive not move", "en"), ("why?", "en"), ("it's hot", "en"), ("WHAT IS THE VOLTAGE", "en"),
    ("What does 額定電壓 mean?", "en"), ("the 額定電壓 of my DEV", "en"), ("My manager says 這個可以並聯 but is it true for the DEV?", "en"),
    ("The box has a sticker 「請勿打開」, can we open it?", "en"),
    ("定格電圧は?", "other"), ("모터", "other"), ("Điện áp định mức của DEV", "other"), ("Wie hoch ist die Spannung?", "other"), ("номинальное напряжение", "other"),
    ("DEV", None), ("oms2", None), ("0x6040", None), ("24 V", None), ("5 µs", None), ("CN3 STO", None), ("ok", None), ("OK!", None), ("👍", None), ("", None),
    ("hello", None), ("baud rate", None), ("can bus", None)])
def test_the_language_of_a_sentence(text, want):
    assert rl.wrote(text) == want


PASTED_EN = ("If the FREE input is ON, motor excitation is canceled.", "Do not turn off the power while saving.", "Sets the upper limit of the speed.",
             "The brake is released when the motor is excited, which is indicated by the output.", "To start the motor, make sure that both of the inputs are set to ON.")
PASTED_ZH = ("馬達處於不激磁狀態", "請勿在通電中打開上蓋，以免觸電", "設定速度的上限", "只有在停止後才可以更改")


@pytest.mark.parametrize("pasted", PASTED_EN)
@pytest.mark.parametrize("own", ["{} 是什麼意思", "{} 怎麼處理", "{} 看不懂", "{}\n要怎麼 reset", "{} 怎麼辦 thanks", "這句是什麼意思 {}", "我這台一直跳 {}", "{} 翻譯", "畫面出現 {}", "{} 處理方式", "{} 故障原因", "{} 一直出現", "{} 重開機無效"])
def test_a_pasted_english_sentence_is_not_the_customers(pasted, own):
    """Without quotation marks, long or short beside the Chinese that asks about it, first in a chat or after Chinese."""
    assert rl.decide([], own.format(pasted), rl.NONE)[0] == rl.decide([ZH], own.format(pasted), rl.NONE)[0] == "zh"


@pytest.mark.parametrize("pasted", PASTED_ZH)
@pytest.mark.parametrize("own", ["What does this mean: {}", "{} what does it mean?", "how do I fix {}", "my screen shows {}", "{} is on the label, is it true?", "{} how to fix it?"])
def test_a_pasted_chinese_sentence_is_not_the_customers(pasted, own):
    assert rl.decide([], own.format(pasted), rl.NONE)[0] == rl.decide([EN], own.format(pasted), rl.NONE)[0] == "en"


def test_the_chat_says_it_where_a_message_does_not():
    typed = "the screen shows 不能啟動"  # neither part asks or speaks for the customer
    assert rl.wrote(typed) is None and [rl.decide(x, typed, rl.NONE)[0] for x in ([ZH], [EN], [])] == ["zh", "en", "zh"]


# --- the decision ---
def rec(question, label=rl.NONE, kind="answer"):
    return {"question": question, "trace": {"lang": {"wish": label}}, "view": {"body": {"desk": kind}}}


ZH, EN = rec("DEV 的額定電壓是多少"), rec("What is the rated voltage of the DEV?")


@pytest.mark.parametrize("records,message,label,want", [
    # no wish: this message, else the newest one that has a language, else Chinese
    ([], "額定電壓多少", None, "zh"), ([], "what is the voltage", rl.NONE, "en"), ([], "DEV", None, "zh"), ([], "ok", None, "zh"), ([], "hello", None, "en"),
    ([ZH], "hello", None, "zh"), ([EN], "DEV", None, "en"), ([EN, rec("DEV")], "24V", None, "en"), ([EN, ZH], "ok", None, "zh"), ([ZH], "and the weight?", None, "en"),
    ([rec("hello")], "DEV", None, "en"), ([EN], "那重量呢", None, "zh"),
    # a wish: this message's, then until another one or none
    ([ZH], "x", rl.ENGLISH, "en"), ([EN], "那重量呢", rl.ENGLISH, "en"), ([rec("x", rl.ENGLISH)], "那重量呢", None, "en"), ([rec("x", rl.CHINESE), EN], "DEV", None, "zh"),
    ([rec("x", rl.ENGLISH), rec("y", rl.CHINESE)], "how much", None, "zh"), ([rec("x", rl.ENGLISH), ZH], "還是中文好了", rl.NO_LONGER, "zh"),
    ([rec("x", rl.ENGLISH), rec("不用了", rl.NO_LONGER)], "那重量呢", None, "zh"),
    # for one only: that reply, and what is said to our ask-back about it
    ([ZH], "x", rl.ENGLISH_ONCE, "en"), ([ZH, rec("那重量呢", rl.ENGLISH_ONCE)], "DEV", None, "zh"), ([EN, rec("how long", rl.CHINESE_ONCE)], "DEV", None, "en"),
    ([ZH, rec("那重量呢", rl.ENGLISH_ONCE, "model")], "DEV", None, "en"), ([ZH, rec("那重量呢", rl.ENGLISH_ONCE, "model"), rec("DEV")], "EV 呢", None, "zh"),
    ([rec("x", rl.ENGLISH), rec("y", rl.CHINESE_ONCE)], "那重量呢", None, "en"),
    # a record without a label, or redacted
    ([{"question": "DEV 的重量", "trace": None}], "DEV", None, "zh")])
def test_the_decision(records, message, label, want):
    assert rl.decide(records, message, label) == (want, False)


def test_a_language_we_cannot_write_is_said_to_be_one():
    assert rl.decide([ZH], "可以用日文嗎", rl.ANOTHER) == ("zh", True) and rl.decide([], "German please, is it possible?", rl.ANOTHER) == ("en", True)
    assert rl.decide([ZH], "定格電圧は?") == ("en", True) and rl.decide([rec("x", rl.CHINESE)], "定格電圧は?") == ("zh", True)
    assert rl.decide([rec("定格電圧は?")], "DEV") == ("en", False)


def test_only_what_the_customer_typed_counts():
    r = rec("DEV 的重量") | {"question_asked": "What is the weight of the DEV?", "reply": "The weight is 1 kg."}
    assert rl.decide([r], "DEV")[0] == "zh"


# --- the wish ---
def test_a_message_without_the_name_of_a_language_is_not_asked_about():
    assert all(wish.names_one(x) for x in ("英文手冊", "用日語", "in CHINESE", "Ｅｎｇｌｉｓｈ"))
    assert not any(wish.names_one(x) for x in ("DEV 的額定電壓", "what is the voltage", "文件在哪", "語言", "Englishman's"))
    assert [wish.by_rule(x) for x in ("請用英文回答", "這題請用英文回答", "answer in Chinese please", "英文手冊第幾頁")] == [rl.ENGLISH, rl.ENGLISH_ONCE, rl.CHINESE, rl.NONE]


def test_the_prompt_names_every_label_and_the_form_is_closed():
    text = wish.PROMPT.read_text("utf-8")
    assert all(f'"{x}"' in text for x in rl.LABELS) and wish.SCHEMA["properties"]["wish"]["enum"] == list(rl.LABELS)
    assert {"reply_language.py", "wish.py"} <= set(release.T48_CODE) and str(wish.PROMPT.relative_to(REPO)).replace(os.sep, "/").startswith(release.T48_PROMPTS[2] + "/")


# --- the service ---
@pytest.fixture
def svc_with(at_door, monkeypatch):  # noqa: F811
    """make(...): the service of the release with the switch; `svc.wishes`: message -> the label the model gives, an exception, or a raw reply;
    `svc.wish_calls`: what it was given."""
    def make(on=True, **env):
        svc = at_door(**{"DEXRAG_HELD": "1", "DEXRAG_CHATWRITE": "1"} | ({"DEXRAG_LANG": "1"} if on else {}) | env)
        svc.engine.ask = lambda q, mode=None, chat=None, ask=svc.engine.ask: ask(q, mode)

        def fact(question, *a, _fact=svc.engine._ask_fact, **k):  # its answer in the language of the reply, as the writing step gives it
            out, zh = _fact(question, *a, **k), mvp4.lang(question) == "zh"
            if out["status"] == "answer":
                out["claims"][0]["text"] = "合成答案" if zh else "synthetic answer"
                out["reply"] = f"{out['claims'][0]['text']}（T，{'第 3 頁' if zh else 'p. 3'}）"
            return out
        svc.engine._ask_fact = fact
        svc.wishes, svc.wish_calls = {}, []

        def call(model, messages, timeout):
            svc.wish_calls.append((messages, timeout))
            says = svc.wishes.get(messages[-1]["content"].rsplit("\n", 1)[1], rl.NONE)
            says = says() if callable(says) else says
            if isinstance(says, Exception):
                raise says
            return json.dumps({"wish": says}) if says in rl.LABELS else says
        monkeypatch.setattr(wish, "call", call)
        return svc
    return make


def lang_of(svc):
    return svc.records()[-1]["trace"]["lang"]


def in_one_language(body, lg):
    """Every sentence of ours in `body` is in `lg`; the manual's titles, quotes, tables and models stay as printed."""
    ours = [body.get(k) for k in ("text", "message", "warning")] + list(body.get("options") or [])
    text = "\n".join(filter(None, ours))
    for c in body.get("claims") or []:
        text = text.replace(c["title"], "").replace(c["text"], "")
    assert body["lang"] == lg, body
    if lg == "en":
        assert not HAN.search(text), text
    else:
        for line in text.split("\n"):
            assert HAN.search(line) or len(re.findall(r"[A-Za-z]{2,}", line)) < 3, line


def test_the_switch(svc_with):
    assert "DEXRAG_LANG" in ENGINE_ENV_ABSENT and T48["env"]["DEXRAG_LANG"] is None and not lang_on(t48_conf({}))
    with pytest.raises(SystemExit, match="DEXRAG_LANG needs DEXRAG_DESK=1"):
        t48_conf({"t48": {"env": {"DEXRAG_LANG": "1"}}})
    svc = svc_with(on=False)
    for q in (f"DEV 的{ITEM}", "請用英文回答", "謝謝"):
        Talk(svc).say(q)
        assert "lang" not in (svc.records()[-1]["trace"] or {}) and "lang" not in (svc.sent[-1] if svc.sent else {})
    assert not svc.wish_calls and rl.ANSWER_IN.get() is None and mvp4.one_language("English") == ""


def test_the_label_is_kept_and_later_messages_go_by_it(svc_with):
    svc = svc_with()
    svc.wishes = {EN_FROM_NOW: rl.ENGLISH, "ZH 改 Chinese 吧": rl.CHINESE}
    t = Talk(svc)
    for typed, lg in ((f"DEV 的{ITEM}", "zh"), (EN_FROM_NOW, "en"), ("那 EV 呢", "en"), ("CN3", "en"), ("謝謝", "en"), ("ZH 改 Chinese 吧", "zh"), ("and the EV?", "zh")):
        svc.engine.said = NONE if typed in svc.wishes else {"question": f"EV 的{ITEM}"}
        in_one_language(t.say(typed), lg)
        assert lang_of(svc)["in"] == lg and lang_of(svc)["wish"] == svc.wishes.get(typed, rl.NONE), typed
        assert not any("回答）" in q for q in svc.engine.asked)
    assert len(svc.wish_calls) == 2  # only where a language is named


def test_a_mere_wish_has_the_question_before_it_answered_again(svc_with):
    svc = svc_with()
    svc.wishes = {EN_FROM_NOW: rl.ENGLISH}
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    for says, offer in (("lookup", None), ("person", "engineering")):
        svc.says, svc.engine.said, svc.engine.asked[:] = says, NONE, []
        body = t.say(EN_FROM_NOW)
        assert svc.engine.asked == [f"DEV 的{ITEM}"] and body["desk"] == "answer" and body["ticket_offer"] == offer
        in_one_language(body, "en")


@pytest.mark.parametrize("first", [None, "你好"])
def test_a_wish_with_nothing_before_it_is_no_hand_over_form(svc_with, first):
    svc = svc_with()
    svc.wishes, svc.says, svc.engine.said = {EN_FROM_NOW: rl.ENGLISH, "請用英文回答": rl.ENGLISH}, "person", NONE
    for typed, offer in ((EN_FROM_NOW, "engineering"), ("請用英文回答", None)):  # a person is offered unless it is seen to be the wish alone
        t = Talk(svc)
        if first:
            t.say(first)
        body = t.say(typed)
        assert body["desk"] == "language" and body["ticket_offer"] == offer and not svc.engine.asked, body
        in_one_language(body, "en")
    svc.wishes = {f"{EN_FROM_NOW}，我要找工程師": rl.ENGLISH}  # a word of the desk for a person: it is one
    body = Talk(svc).say(f"{EN_FROM_NOW}，我要找工程師")
    assert body["desk"] == "human" and body["ticket_offer"]
    in_one_language(body, "en")


@pytest.mark.parametrize("typed", ["My colleague only reads English. Can a technician call me back tomorrow?", "我主管只看英文，請你們派人打電話給他"])
def test_a_person_wanted_together_with_a_language_can_be_reached(svc_with, typed):
    """In words no rule of the desk knows: only the label says it."""
    assert not desk.HUMAN.search(typed) and not desk.TRADE.search(typed)
    svc = svc_with()
    svc.wishes = {typed: rl.ENGLISH}
    for first in (None, f"DEV 的{ITEM}"):
        t = Talk(svc)
        svc.says = "lookup"
        if first:
            t.say(first)
        svc.says, svc.engine.said = "person", NONE
        body = t.say(typed)
        assert body["ticket_offer"] == "engineering"
        in_one_language(body, "en")


def test_the_wish_call_fails_or_is_late(svc_with, monkeypatch):
    svc = svc_with()
    for says in (TimeoutError(), OSError("refused"), "", '{"wish": "French"}', "[]"):
        svc.wishes = {x: says for x in (EN_FROM_NOW, "DEV 的外殼，請用英文回答")}
        assert Talk(svc).say(EN_FROM_NOW)["lang"] == "zh" and lang_of(svc)["by"] == "rule" and lang_of(svc)["why"]
        assert Talk(svc).say("DEV 的外殼，請用英文回答")["lang"] == "en" and lang_of(svc)["wish"] == rl.ENGLISH
    monkeypatch.setattr(wish, "WAIT_S", 0.05)
    gate = threading.Event()
    svc.wishes = {EN_FROM_NOW: lambda: gate.wait(5) and rl.ENGLISH}
    ask = svc.engine.ask

    def slow(*a, **k):
        gate.set()
        time.sleep(0.2)
        return ask(*a, **k)
    svc.engine.ask = slow
    t = Talk(svc)
    assert t.say(EN_FROM_NOW)["lang"] == "zh" and lang_of(svc)["by"] == "late"
    assert t.say("那重量呢")["lang"] == "en"  # it came while the message was looked up


def test_an_accident_waits_for_no_wish(svc_with):
    svc = svc_with()
    gate = threading.Event()
    typed = f"{KNOWN}，{EN_FROM_NOW}"
    svc.wishes = {typed: lambda: gate.wait(20) and rl.ENGLISH}
    svc.says = "accident"
    t0 = time.perf_counter()
    body = Talk(svc).say(typed)
    gate.set()
    assert time.perf_counter() - t0 < 5 and body["desk"] == "danger" and body["lang"] == "zh" and body["text"].index(desk.SAFETY["zh"]) < 10
    for typed, lg in (("my colleague got a shock from the 驅動器", "en"), ("煙が出ています!", "en"), ("馬達冒煙了", "zh")):
        body = Talk(svc).say(typed)
        assert body["desk"] == "danger" and body["options"] == [desk.NO_ACCIDENT[lg]]
        in_one_language(body, lg)


def test_an_accident_after_a_wish_is_in_the_language_wished_for(svc_with):
    svc = svc_with()
    svc.wishes = {EN_FROM_NOW: rl.ENGLISH}
    t = Talk(svc)
    t.say(EN_FROM_NOW)
    svc.says = "accident"
    in_one_language(t.say("馬達冒煙了"), "en")


def test_another_language(svc_with):
    svc = svc_with()
    svc.wishes = {f"DEV 的{ITEM}，日文可以嗎": rl.ANOTHER}
    for typed, lg in ((f"DEV 的{ITEM}，日文可以嗎", "zh"), ("DEV の定格電圧は?", "en")):
        body = Talk(svc).say(typed)
        assert body["text"].count(desk.ONLY_TWO[lg]) == 1 and body["sections"]["notes"][-1]["text"] == desk.ONLY_TWO[lg]
        in_one_language(body, lg)


# --- no reply mixes two languages, whatever becomes of the request ---
WAYS = {"answer": {}, "busy": {"status": "rejected_busy"}, "too long": {"status": "rejected_input"}, "paused": {"status": "refused_guard"},
        **{c: {"status": "error", "error_class": c} for c in ("error_llm", "error_timeout", "error_internal", "WorkerNotReady")}}


@pytest.mark.parametrize("lg", ["zh", "en"])
def test_every_reply_of_the_service_is_in_the_language_decided(svc_with, monkeypatch, lg):
    """The typed messages are in the other language: only the wish says which one is wanted."""
    svc = svc_with()
    first, typed = (EN_FROM_NOW, "那 DEV 呢") if lg == "en" else (ZH_FROM_NOW, "and the DEV?")
    svc.wishes = {first: rl.ENGLISH if lg == "en" else rl.CHINESE}
    asks, seen = worker.ask, set()
    for way, resp in WAYS.items():
        monkeypatch.setattr(worker, "ask", asks)
        t = Talk(svc)
        t.say(first)
        if resp:
            monkeypatch.setattr(worker, "ask", lambda *_a, _r=resp, **_k: dict(_r))
        for q in (typed, "DEV", f"{typed} 會不會起火" if lg == "en" else f"{typed} will it catch fire"):
            _, body, _ = svc.ask({"question": q, "conversation_id": t.cid, "state": t.st})
            in_one_language(body, lg)
            seen.add(body.get("desk"))
    monkeypatch.setattr(worker, "ask", asks)
    for q in ("x" * 501, "", "你好", "hello", "謝謝", "thanks", "轉人工", "talk to a person", "支援哪些產品", "不知道型號", "你答錯了", "translate", "今天天氣", "asdfgh", "...", "報價多少"):
        _, body, _ = svc.ask({"question": q, "conversation_id": t.cid, "state": None})
        in_one_language(body, lg)
        seen.add(body.get("desk"))
    _, body, _ = svc.ask({"question": typed, "conversation_id": "gone"})
    assert body["status"] == "not_found" and body["message"] == (app.MSG if body["lang"] == "zh" else app.MSG_EN)["conversation"]
    assert {"answer", "trouble", "rejected", "hello", "thanks", "human", "about", "nomodel", "complaint", "offtopic", "unclear"} <= seen, seen


def test_the_fixed_sentences_of_the_desk_and_the_engine(monkeypatch):
    """Each kind of reply the engine has, laid out in either language, of a question in the other one."""
    def run(lg, question):
        rl.ANSWER_IN.set(lg)
        base = {"claims": [], "trace": {"route": ["dev"]}}
        replies = [{"status": "abstain", "reply": mvp4.ABSTAIN[lg], "flow": {"next": n}} for n in ("finish", "handoff", "ask_product", "selection")]
        replies += [{"status": "clarify", "reply": mvp4.CLARIFY[lg]}, {"status": "abstain", "reply": desk.not_ours(("OMS9",), mvp4.lang(question)), "trace": {"gate": "unlisted"}},
                    {"status": "abstain", "reply": mvp4.ABSTAIN[lg], "trace": {"route": ["dev"], "detail": {"kind": "item", "blink": False}}},
                    {"status": "abstain", "reply": mvp4.ABSTAIN[lg], "trace": {"route": ["dev"], "turn": {"message_is": desk.DOES, "left_out": {"messages": 3}}}}]
        for r in replies:
            in_one_language(desk.mailed(desk.layout(base | r, question), desk.MAILED + desk.ENGLISH), lg)
        for kind in desk.FRONT:
            for read in (False, True) if kind in ("human", "sales") else (False,):
                in_one_language(desk.mailed(desk.front_reply(kind, question, {"phone": "1"}, {"pending": question}, read), desk.ENGLISH) | {"message": ""}, lg)
                in_one_language(desk.mailed(desk.front_reply(kind, question, None, None, read), desk.MAILED + desk.ENGLISH), lg)
        for cls in desk.TROUBLE:
            in_one_language(desk.mailed(desk.trouble(cls, question), desk.ENGLISH), lg)
        for why in ("empty", "chars", "encoding"):
            in_one_language(desk.rejected(why, question, 500), lg)
        assert desk.not_an_accident(question, None)["options"] == [desk.NO_ACCIDENT[lg]]
        assert ("Traditional Chinese" if lg == "zh" else " English") in mvp4.messages(question, [])[0]["content"].split('"text": ')[1][:60]
        for made in (mvp4.messages(question, [], chat="x", compare=True), look_again.messages(question, [])):
            said = made[0]["content"]
            assert said.count("whatever language the chat") == 1 and "{{" not in said and ("Traditional Chinese" in said) is (lg == "zh")
    for lg, question in (("zh", "What about the DEV?"), ("en", "那 DEV 呢")):
        contextvars.copy_context().run(run, lg, question)
    assert rl.ANSWER_IN.get() is None and set(app.MSG_EN) <= set(app.MSG)


def test_requests_that_overlap_do_not_share_the_language(svc_with):
    svc = svc_with()
    together = threading.Barrier(2)
    ask = svc.engine.ask

    def meet(*a, **k):
        together.wait(20)  # both are inside the engine at once
        return ask(*a, **k) | {"seen": mvp4.lang("x")}
    svc.engine.ask = meet
    asks = [(f"DEV 的{ITEM}", "zh"), ("What is the housing of the DEV made of?", "en")] * 3
    with ThreadPoolExecutor(2) as pool:
        for (_, lg), (code, body, _) in zip(asks, pool.map(lambda a: svc.ask({"question": a[0]}), asks)):
            assert code == 200 and body["seen"] == lg
            in_one_language(body, lg)


def test_the_worker_keeps_nothing_of_a_request(svc_with):
    pipe = svc_with().pipe
    pipe.run_request({"op": "ask", "question": "DEV", "lang": "en"})
    assert rl.ANSWER_IN.get() is None and mvp4.lang("DEV 的電壓") == "zh"


# --- searching ---
def test_what_is_searched_goes_by_the_question_and_not_by_the_reply():
    def run(lg):
        rl.ANSWER_IN.set(lg)
        return mvp4.asked_in("DEV 的電壓"), mvp4.asked_in("DEV voltage"), mvp4.lang("DEV 的電壓")
    for lg in ("zh", "en"):
        assert contextvars.copy_context().run(run, lg) == ("zh", "en", lg)
    for marked in ("DEV 的電壓（請用英文回答）", "DEV 的電壓（以英文回答）", "DEV 的電壓（請改用英文回答）"):
        assert asked.unmarked(marked) == asked.plain(marked) == "DEV 的電壓"
    assert asked.unmarked("DEV 的電壓，請用英文回答") == "DEV 的電壓，請用英文回答"  # the customer's own words stay in the record


def test_the_rules_leave_no_mark_either(svc_with):
    svc = svc_with(DEXRAG_DOOR="1")
    svc.wishes = {"請用英文回答": rl.ENGLISH}
    svc.engine.said = TimeoutError()  # the chat is read by the rules
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    in_one_language(t.say("請用英文回答"), "en")
    assert svc.engine.asked[-1] == f"DEV 的{ITEM}"


def test_no_reading_is_refused_for_its_language(svc_with):
    for on in (True, False):
        svc = svc_with(on, DEXRAG_CHATWRITE="")
        t = Talk(svc)
        t.say(f"DEV 的{ITEM}")
        svc.engine.said, svc.engine.chats[:] = {"question": "What is the coil of the DEV?"}, []
        body = t.say("那線圈呢")
        assert (len(svc.engine.chats) == 1) is on
        if on:
            assert svc.engine.asked[-1] == "What is the coil of the DEV?" and "Looking up" not in body["text"]  # a line in the other language is left out
