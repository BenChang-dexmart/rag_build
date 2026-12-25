"""DEXRAG_CHATWRITE (docs/briefs/2026-12-24/chatwrite-spec.md, part 甲), CPU, no model: the answer to a further message is written from the chat, and the
question DEXRAG_TURN makes of it is only searched with. /api/ask, the records, the worker's pipeline, the engine's own fact route, the flow
and the desk are the service's; the search gives one passage of a manual, and the test says what the model writes."""
from __future__ import annotations

import json
import os
from types import SimpleNamespace

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import asked  # noqa: E402
import desk  # noqa: E402
import flow  # noqa: E402
import infer_scope  # noqa: E402
import mvp4  # noqa: E402
import reason  # noqa: E402
import retrieve  # noqa: E402
import turn  # noqa: E402
from demo import server  # noqa: E402
from deploy import worker  # noqa: E402
from deploy.config import ENGINE_ENV_ABSENT, MAX_MODEL_LEN, T48, chatwrite_on, t48_conf  # noqa: E402
from deploy.tests import helpers as H  # noqa: E402
from test_detail import Talk  # noqa: E402
from test_several_rows import BRAKE, BRAKE_ROWS  # noqa: E402
from test_turn import ITEM, OTHER_ITEM, Engine as Reader, record  # noqa: E402

BY_ID = {c["chunk_id"]: c for c in retrieve.load_chunks()}
CHUNK, LINE = next((c, ln) for c in BY_ID.values() if retrieve.doc_products().get(c["doc_id"]) == "dev"
                   for ln in c["text"].split("\n") if len(ln) > 25 and not any(x in ln for x in "#|[<*-0123456789"))
FOUND = json.dumps({"status": "insufficient", "claims": [], "answer_type": "concise"})
ASKED_FOR = "Work out from the chat what the customer's latest message asks, and answer only that."


def writes(text):
    return json.dumps({"status": "answer", "claims": [{"text": text, "passage": 1, "quote": LINE}], "answer_type": "concise"}, ensure_ascii=False)


class Engine(Reader):
    """test_turn's reading of the chat; the fact route is the service's. `written`: what the writing step says; `calls`: what it was given."""
    _ask_fact = server.DemoEngine._ask_fact

    def __init__(self):
        super().__init__()
        self.written, self.calls, self.searched, self.titles, self.by_id = writes("合成答案。"), [], [], mvp4.titles(), BY_ID

    def retrieve_chunks(self, question):
        self.searched.append(question)
        return ["dev"], [CHUNK["chunk_id"]], [mvp4.passage(CHUNK["chunk_id"], BY_ID)]

    def call_llm(self, question, messages, schema=None, max_tokens=None, timeout=180):
        if schema is not None:
            return super().call_llm(question, messages, schema, max_tokens, timeout)
        self.calls.append((messages, max_tokens))
        return self.written


@pytest.fixture
def site(monkeypatch):
    for k, v in {"DEXRAG_DETAIL": "1", "DEXRAG_HR": "1", "DEXRAG_DESK": "1"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(H, "start_worker", lambda *_: SimpleNamespace(stop=lambda: None))
    made = {}
    monkeypatch.setattr(reason, "endpoint_llm", lambda *a, **k: [*made.values()][-1].engine.endpoint(*a, **k))

    def ask(socket, req, timeout):
        svc = made[str(socket)]
        svc.sent.append(req)
        return {"status": "ok", "error_class": None} | svc.pipe.run_request(json.loads(json.dumps(req)))
    monkeypatch.setattr(worker, "ask", ask)

    def make(**env):
        engine = Engine()
        svc = H.T48Service(engine, t48={"env": {"DEXRAG_DESK": "1", "DEXRAG_TURN": "1", "DEXRAG_CHATWRITE": "1"} | env})
        svc.engine, svc.sent = engine, []
        made[str(svc.cfg.socket("L3"))] = svc
        return svc
    yield make
    for svc in made.values():
        svc.close()


def note(svc):
    return svc.records()[-1]["trace"]["turn"]


# --- the switch ---
def test_the_switch():
    assert "DEXRAG_CHATWRITE" in ENGINE_ENV_ABSENT and T48["env"]["DEXRAG_CHATWRITE"] is None and not chatwrite_on(t48_conf({}))
    on = {"DEXRAG_CHATWRITE": "1", "DEXRAG_DESK": "1"}
    assert not chatwrite_on(t48_conf({"t48": {"env": on}}))  # it does nothing without DEXRAG_TURN
    assert chatwrite_on(t48_conf({"t48": {"env": on | {"DEXRAG_TURN": "1"}}}))
    for other in ("DEXRAG_CASES", "DEXRAG_AGAIN", "DEXRAG_ROWNUM"):  # their calls and checks read the question
        with pytest.raises(SystemExit, match=other):
            t48_conf({"t48": {"env": on | {"DEXRAG_TURN": "1", other: "1"}}})


def test_off_or_without_turn_or_for_a_first_message_everything_is_as_before(site):
    seen = []
    for env in ({"DEXRAG_CHATWRITE": None}, {}):
        svc = site(**env)
        for first in (f"DEV 的{ITEM}", f"DVE 的{ITEM}", "What is the DEV winding limit?"):
            Talk(svc).say(first)
        seen.append((svc.engine.calls, svc.engine.requests, [{k: v for k, v in r.items() if k not in ("request_id", "deadline")} for r in svc.sent]))
    assert seen[0] == seen[1] and seen[0][0][0][0][1]["content"].startswith("Question:\n")
    for env in ({"DEXRAG_CHATWRITE": None}, {"DEXRAG_TURN": None}):
        svc = site(**env)
        t = Talk(svc)
        t.say(f"DEV 的{ITEM}")
        svc.engine.said = {"question": f"DEV 的{OTHER_ITEM}"}
        t.say(f"那{OTHER_ITEM}呢")
        assert not any("whole" in (r.get("chat") or {}) for r in svc.sent)
        assert svc.engine.calls[-1][0][1]["content"].startswith("Question:\n") and svc.engine.calls[-1][1] is None


# --- what the writing step is given ---
def test_the_writing_step_reads_the_chat_and_not_the_question_that_was_searched_with(site):
    svc = site()
    t = Talk(svc)
    first = t.say(f"DEV 的{ITEM}")
    svc.engine.said = {"question": f"DEV 的{OTHER_ITEM}"}
    second = t.say(f"那  {OTHER_ITEM}\n呢")
    messages, limit = svc.engine.calls[-1]
    alone = mvp4.messages("題目", [mvp4.passage(CHUNK["chunk_id"], BY_ID)])
    passages = alone[1]["content"].removeprefix("Question:\n題目")
    assert messages[0] == alone[0] and limit == mvp4.MAX_TOKENS
    assert messages[1]["content"] == (f"Chat so far:\n\nCustomer:\nDEV 的{ITEM}\n\nService:\n{first['text']}\n\nQuestion (the customer's latest message):\n"
                                      f"那  {OTHER_ITEM} 呢\n\n{turn.READING.format(f'DEV 的{OTHER_ITEM}')}\n\n{ASKED_FOR}{passages}")
    assert svc.engine.searched[-1] == second["question"] == f"DEV 的{OTHER_ITEM}"
    # the rules say the question where the model's reading is not used: the answer is written from the chat all the same
    svc.engine.said = TimeoutError()
    t.say("換成 EV 呢")
    said = svc.engine.calls[-1][0][1]["content"]
    assert note(svc)["used"] is False and said.count("Customer:\n") == 2 and f"message):\n換成 EV 呢\n\n{ASKED_FOR}" in said  # and no reading of ours


def test_what_was_understood_is_given_as_our_reading_and_only_where_it_was_used(site, monkeypatch):
    """The first request and the second look have the same; the controller, which writes no answer, reads the chat as before."""
    monkeypatch.setenv("DEXRAG_LOOKAGAIN", "1")
    ours = turn.READING.split("{}")[0]
    for said, reading in ((f"DEV 在 77 V 的{OTHER_ITEM}", True), (f"BVP 的{OTHER_ITEM}", False), (TimeoutError(), False)):  # the second one is refused: not the product
        svc = site()
        t = Talk(svc)
        t.say(f"DEV 的{ITEM}")
        svc.engine.said, svc.engine.written = said if isinstance(said, Exception) else {"question": said}, FOUND
        looks = []
        with monkeypatch.context() as m:
            m.setattr(svc.engine, "call_llm", lambda q, messages, schema=None, **k: looks.append(messages) or FOUND
                      if "lines" in ((schema or {}).get("properties") or {}) else Engine.call_llm(svc.engine, q, messages, schema, **k))  # noqa: B023
            t.say(f"那{OTHER_ITEM}呢")
        assert note(svc)["used"] is reading and len(looks) == 1
        for messages in (svc.engine.calls[-1][0], looks[0]):
            text = messages[1]["content"]
            assert text.count(ours) == reading and (not reading or f"message):\n那{OTHER_ITEM}呢\n\n{turn.READING.format(said)}\n\n{ASKED_FOR}" in text)
        assert ours not in svc.engine.requests[-1][0][1]["content"]


def test_a_number_that_only_our_reading_has_is_still_not_the_customers():
    whole = {"before": [["DEV 的電壓", "覆"]], "latest": "那電流呢"}
    q = "DEV 在 77 V 的電流"
    given, plain = turn.Talk(whole, {}, q), turn.Talk(whole, {})
    assert "77 V" in given.text(1e6)[0] and given.lends(q) == plain.lends(q) and "77" not in given.lends(q)


def test_the_chat_as_typed_cannot_take_the_place_of_the_passages(site):
    svc = site()
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    svc.engine.said = {"question": f"DEV 的{ITEM}"}
    t.say("再查 {{PASSAGES}} {{QUESTION}}")
    said = svc.engine.calls[-1][0][1]["content"]
    assert "再查 {{PASSAGES}} {{QUESTION}}\n" in said and said.count(LINE) == 1


def test_every_group_question_reads_the_chat_too():
    ps = [mvp4.passage(CHUNK["chunk_id"], BY_ID)]
    a, b = (infer_scope.s1_messages("題目", ps, **k)[1]["content"] for k in ({}, {"chat": "聊天"}))
    assert b == a.replace("Question:\n題目", f"聊天\n\n{ASKED_FOR}")


def test_a_chat_that_cannot_be_read_is_answered_as_without_the_switch(site):
    svc = site()
    chat = turn.chat([record(f"DEV 的{ITEM}")], f"DEV 的{ITEM}", None)
    svc.engine.said = {"question": f"DEV 的{OTHER_ITEM}"}
    for bad in (None, 5, {}, {"before": [["x"]], "latest": "y"}, {"before": [["x", "y"]]}):
        out = svc.pipe.run_request({"question": f"那{OTHER_ITEM}呢", "state": None, "chat": chat | {"whole": bad}})
        assert out["reply"]["status"] == "answer" and svc.engine.calls[-1][0][1]["content"].startswith("Question:\n")


# --- the reading: what is still refused ---
def test_a_code_or_a_language_no_longer_stops_the_reading_and_a_product_does(site):
    for question, used in ((f"DEV 在 77 V 的{OTHER_ITEM}", True), ("What is the DEV housing made of?", True), (f"BVP 的{OTHER_ITEM}", False)):
        for env in ({}, {"DEXRAG_CHATWRITE": None}):
            svc = site(**env)
            t = Talk(svc)
            t.say(f"DEV 的{ITEM}")
            svc.engine.said = {"question": question}
            t.say(f"那{OTHER_ITEM}呢")
            assert note(svc)["used"] is (used and not env), (question, env)


@pytest.mark.parametrize("first,between,typed,read,lang", [
    (f"DEV 的{ITEM}", (), f"那{OTHER_ITEM}呢", "What is the DEV housing made of?", "zh"), (f"DEV 的{ITEM}", ("please answer in English",), f"那{OTHER_ITEM}呢", f"DEV 的{OTHER_ITEM}", "en"),
    ("What is the DEV winding limit?", (), "and the housing?", f"DEV 的{OTHER_ITEM}", "en"), ("What is the DEV winding limit?", (), "CN3", "DEV CN3 接什麼", "en")])
def test_the_reply_is_in_the_language_of_the_customer_whatever_the_question_is_in(site, first, between, typed, read, lang):
    svc = site()
    t = Talk(svc)
    t.say(first)
    for x in between:
        svc.engine.said = {"question": first}
        t.say(x)
    svc.engine.said, svc.engine.written = {"question": read}, FOUND
    body = t.say(typed)
    assert body["lang"] == lang and ("Traditional Chinese" if lang == "zh" else "in English") in svc.engine.calls[-1][0][0]["content"]
    assert asked.searched(svc.engine.searched[-1]).startswith(read)  # the mark is not searched with
    assert turn.LINE["en" if "What" in read else "zh"] + read in body["text"]


# --- the check of the numbers ---
@pytest.mark.parametrize("strict", [None, "1"])
def test_a_number_may_come_from_the_latest_message_or_from_an_older_one_the_question_goes_on_with(site, monkeypatch, strict):
    monkeypatch.setenv("DEXRAG_STRICT", strict or "0")
    plain, at_48 = f"DEV 的{OTHER_ITEM}", f"DEV 在 48 V 的{OTHER_ITEM}"
    for first, typed, read, kept in ((f"DEV 的{ITEM}", f"那 48 V 的{OTHER_ITEM}呢", plain, True),  # as typed now, whatever the question lost
                                     (f"DEV 在 48 V 的{ITEM}", f"那{OTHER_ITEM}呢", at_48, True), (f"DEV 在 ４８ Ｖ 的{ITEM}", f"那{OTHER_ITEM}呢", at_48, True),
                                     (f"DEV 在 48 V 的{ITEM}", f"那{OTHER_ITEM}呢", plain, False),  # left behind with what was asked then
                                     (f"DEV 在 48 V 的{ITEM}", f"那 EV 的{OTHER_ITEM}呢", f"EV 的{OTHER_ITEM}", False),
                                     (f"DEV 的{ITEM}", f"那{OTHER_ITEM}呢", at_48, False),  # the customer never typed it
                                     (f"DEV 在 48 A 的{ITEM}", f"那{OTHER_ITEM}呢", at_48, False), ("DEV 參數 48", "V 系列呢", at_48, False)):
        svc = site()
        t = Talk(svc)
        t.say(first)
        svc.engine.said, svc.engine.written = {"question": read}, writes("48 V 時的合成答案。")
        assert ("48 V 時" in t.say(typed)["text"]) is kept, (first, typed, read)
        assert note(svc)["used"]


def test_a_formula_and_a_pin_table_take_no_number_of_an_older_message_either():
    ps = [mvp4.passage(CHUNK["chunk_id"], BY_ID)]
    says = {"text": writes("輸入電壓為 48 V × 2 = 96 V。")}
    for q, kept in (("EV 的電壓", False), ("EV 在 48 V、2 A 的電壓", True)):
        said = talk([["DEV 在 48 V、2 A 的電壓", "覆"]], "那 EV 的電壓呢").lends(q)
        assert (mvp4.answer({"id": "x", "question": q, "said": said}, says, ps)["status"] == "answer") is kept
    (q, rows), quote = BRAKE, BRAKE_ROWS
    says = {"text": json.dumps({"status": "answer", "answer_type": "concise", "claims": [{"text": "在 77 V 時接 CN2 的端子 1 和端子 3。", "passage": 1, "quote": quote}]})}
    for now, kept in ((q, 0), (f"77 V 的 {q}", 2)):
        said = talk([[f"DEV 在 77 V 的{ITEM}", "覆"]], "那 CN2 的煞車呢").lends(now)
        assert len(mvp4.answer({"id": "x", "question": now, "said": said}, says, [rows])["claims"]) == kept


def test_what_an_older_message_lends_is_never_more_than_the_question_has():
    lends = lambda q, *older, latest="那呢": talk([[x, "覆"] for x in older], latest).lends(q).removeprefix(latest + "\n\n")  # noqa: E731
    assert lends("DEV CN3 在 24V、0x6060、-20°C 的電流", "DEV 的 CN3，24 V", "0x6060，-20°C") == "DEV CN3 在 24V、0x6060、-20°C 的電流"
    left = lends("DEV CN3 在 24V、0x6060、-20°C、DC48V 的電流", "DEV CN5 24 A 0x6061 20 rpm")
    assert not mvp4.num_tokens(left) and not mvp4.identifiers(left)
    assert mvp4.num_tokens(lends("DC48V 的電流", "48 V")) == {"48V"}
    assert "RS-485" in lends("DEV 的 RS-485 和 CiA 402", "DEV 的 rs485") and "402" not in lends("DEV 的 RS-485 和 CiA 402", "DEV 的 rs485，402 V")
    assert "CiA 402" in lends("DEV 的 CiA 402 物件", "DEV 走 402 協定")


# --- 您要查的是：… ---
def test_the_line_stands_only_where_there_is_no_answer(site):
    svc = site()
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    line = f"您要查的是：DEV 的{OTHER_ITEM}"
    svc.engine.said = {"question": f"DEV 的{OTHER_ITEM}"}
    body = t.say(f"那{OTHER_ITEM}呢")
    assert body["desk"] == "answer" and "您要查的是" not in body["text"] and "line" not in note(svc)
    svc.engine.written = FOUND
    body = t.say(f"那{OTHER_ITEM}呢")
    assert body["desk"] != "answer" and line in body["text"] and note(svc)["line"] == line
    n = {"line": line, "used": True}
    assert turn.recorded(n, {"status": "abstain", "route": "hr_handoff"}) == {"used": True} and turn.recorded(n, {"status": "clarify"}) == n


# --- the controller and the rules on the wording ---
def test_the_controller_reads_the_chat_and_a_sales_word_as_typed_counts(site):
    svc = site()
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    svc.engine.nxt = "business"
    svc.engine.said = {"question": f"DEV 的{OTHER_ITEM}"}
    t.say(f"那{OTHER_ITEM}呢")
    asks = svc.engine.requests[-1][0][1]["content"]
    assert asks.startswith(f"Chat so far:\n\nCustomer:\nDEV 的{ITEM}\n") and f"(the customer's latest message):\n那{OTHER_ITEM}呢\nFact route status: answer\n" in asks
    assert ASKED_FOR not in asks and svc.records()[-1]["flow"]["next"] == "finish"  # no sales word in what was typed or looked up
    t.say("那價格呢")
    assert svc.records()[-1]["flow"]["next"] == "business"


# --- what the next message finds ---
def test_the_next_message_reads_what_was_typed_and_shown(site):
    svc = site()
    t = Talk(svc)
    texts = [t.say(f"DEV 的{ITEM}")["text"]]
    svc.engine.said = {"question": f"DEV 在 77 V 的{OTHER_ITEM}"}
    texts.append(t.say(f"那{OTHER_ITEM}呢")["text"])
    svc.engine.said, svc.engine.written = {"question": "DEV 的重量"}, writes("77 V 時的合成答案。")
    body = t.say("那重量呢")
    said = svc.engine.calls[-1][0][1]["content"]
    assert f"Customer:\n那{OTHER_ITEM}呢\n\nService:\n{texts[1]}\n\nQuestion" in said and "77" not in said.split("Evidence passages:")[0]
    assert "77 V" not in body["text"]  # a number the model once put into a question is never the customer's


def test_a_hazard_word_still_brings_the_warning(site):
    svc = site()
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}，它會冒煙嗎")
    svc.engine.said = {"question": f"DEV 的{OTHER_ITEM}"}
    assert "warning" in t.say(f"那{OTHER_ITEM}呢")


# --- the length ---
def talk(before, latest="那重量呢"):
    return turn.Talk({"before": before, "latest": latest}, {})


def test_our_own_replies_go_first_and_a_message_of_the_customer_is_whole_or_said_to_be_missing():
    before = [[f"第{n}則" + "長" * 40, f"回覆{n}" + "覆" * 400] for n in range(10)]
    whole, left = talk(before).text(1e6)
    assert left == {"replies": 0, "messages": 0} and all(q in whole and a in whole for q, a in before)
    text, left = talk(before).text(2500)
    assert left["messages"] == 0 and 0 < left["replies"] < 10 and all(q in text for q, _ in before) and turn.tokens(text) <= 2500
    kept = [a in text for _, a in before]
    assert kept == sorted(kept) and kept[-1] and text.count("(This reply is left out here.)") == left["replies"]
    text, left = talk([["甲", "短覆"], ["乙", "覆" * 4000], ["丙", "新覆"]]).text(1000)
    assert left == {"replies": 2, "messages": 0} and "新覆" in text and "短覆" not in text  # none older than one that is left out
    text, left = talk(before).text(400)
    assert left["messages"] and turn.tokens(text) <= 400 and [q in text for q, _ in before] == [n >= left["messages"] for n in range(10)]
    assert f"(The first {left['messages']} messages of this chat are left out here.)" in text and text.endswith("message):\n那重量呢")


def test_the_longest_chat_and_the_longest_passages_fit_the_window():
    before = [["長" * 500, "覆" * 6000]] * 300
    for used in (1000, 12000, 20400):  # 20,400: the longest request of host run 8 by this measure
        fill = "手" * int(used / 0.85)
        messages, limit, left = turn.Talk({"before": before, "latest": "問" * 500}, {}, "題" * asked.LONGEST).put_in(lambda text: [{"content": fill}, {"content": text}], 4000)
        assert sum(turn.tokens(m["content"]) for m in messages) + limit <= MAX_MODEL_LEN and limit >= turn.LEAST_REPLY and "問" * 500 in messages[1]["content"]
        assert left["messages"] < 300


@pytest.mark.parametrize("detail", [False, True])
def test_the_request_of_the_controller_fits_the_window_with_all_that_is_in_it(monkeypatch, detail):
    got = []
    monkeypatch.setattr(reason, "endpoint_llm", lambda request, schema, *a: got.append((request, schema)) or '{"next": "finish", "reason": ""}')
    for n in (1, 12000):  # so many short messages that the chat fills all the room it has
        chat = talk([["長" * 4, "覆"]] * n)
        assert flow.control(Engine(), "DEV", {"status": "abstain", "reply": "覆"}, flow.PROMPT_V2, detail, chat)["next"] == "finish"
        (system, user), schema = got[-1]
        assert (flow.PROMPT_DETAIL.read_text("utf-8") in system["content"]) is detail and schema is (flow.SCHEMA_DETAIL if detail else flow.SCHEMA)
        said = user["content"].split("\nFact route status")[0]
        size = turn.tokens(system["content"]) + turn.tokens(user["content"]) + (turn.SPARE - 1) * turn.tokens(said) + 2000  # reason.endpoint_llm's max_tokens
        assert size <= MAX_MODEL_LEN and (n == 1 or size > MAX_MODEL_LEN - 150)


def test_the_customer_is_told_which_messages_were_not_read(site, monkeypatch):
    svc = site()
    monkeypatch.setattr(turn, "MAX_MODEL_LEN", 5000)
    t = Talk(svc)
    svc.engine.said = {"question": f"DEV 的{ITEM}"}
    for n in range(9):
        body = t.say(f"DEV 的{ITEM}" + "，再" * 200)
        gone = (note(svc)["left_out"]["messages"] if n else 0)
        assert (f"最前面的 {gone} 則訊息這次沒有讀到" in body["text"]) is bool(gone) and ("沒有讀到" in body["text"]) is bool(gone)
    assert gone
