"""DEXRAG_DETAIL (docs/briefs/2026-12-24/ask-detail-spec.md), CPU, no model: a vague question that is not found is asked for one
detail, at most twice, and never loses its model. The fact route and the controller are fakes; the rest is the service:
/api/ask, the worker, the engine's entry, the flow, the desk."""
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
from demo import server  # noqa: E402
from deploy import worker  # noqa: E402
from deploy.tests import helpers as H  # noqa: E402

RULE = retrieve.Analyzer(retrieve.DEFAULT)
# the acceptance questions of the specification, section 8; the ones the program keeps out by itself are in KEPT_OUT
VAGUE = """DEV 有點問題想問一下|我的 EV 好像怪怪的|BVP 不太正常怎麼處理|OMS1 不會動了|M1 沒反應|LC1 怎麼用啊|OMS2 要怎麼設定|我想問 DEV 的設定|EV 的參數怎麼弄|M1 出現警報怎麼辦|BVP 燈一直閃|EV 通訊有問題|DEV 接線問題|OMS2 連不上電腦|OMJ1E 用到一半會停|LC1 的資料|M1 壞掉了怎麼辦|RMS1 不準|BVP 馬達轉起來不順|EV 一直跳錯誤|想了解一下 OMS1|客戶說 BVP 有異常|你好，我們這邊 EV 一直有狀況，可以幫忙看看嗎|My EV drive is not working|DEV has an issue, what should I do?|OMS2 setup|M1 is acting up|I need help with my BVP""".split("|")
CLEAR = """DEV 的重量是多少|EV 外殼是什麼材質|M1 有幾種顏色|BVP 可以用在船上嗎|OMS1 怎麼換培林|EV 怎麼換濾網|LC1 清潔要注意什麼|OMS2 的 MTBF|DEV 在哪裡生產|M1 有沒有中文手冊|BVP 過溫保護幾度會跳|EV 站號怎麼改|OMS2 怎麼改成速度模式|DEV 過壓報警怎麼解除|M1 散熱片要鎖多緊|LC1 噪音值|OMS1 防水嗎|EV 使用壽命|BVP 包裝尺寸|DEV 的 CN3 接什麼|RMS1 怎麼拆|M1 韌體怎麼更新|OMS2 外殼接地怎麼接|How do I update the firmware on the EV?|What is the weight of the M1?|OMS1 housing material|EV 煞車怎麼接|DEV 怎麼恢復出廠設定|BVP 警報怎麼清除|M1 怎麼報廢|EV 怎麼裝|BVP 線怎麼剪|LC1 可以並聯嗎|OMS1 重量""".split("|")
KEPT_OUT = {VAGUE[i - 1] for i in (23, 25)} | {CLEAR[i - 1] for i in (1, 2, 3, 4, 7, 8, 9, 11, 17, 20, 25, 33)}


class Engine(server.DemoEngine):
    """The fact route: `answers` by a word of the question, the ask-back for the series without a product, else not found."""

    def __init__(self, missing="trouble", nxt="finish"):
        self.model_name = self.llm_model = "m"
        self.llm_url, self.replay, self.rule, self.chunks = "http://127.0.0.1:1", None, RULE, []
        self.missing, self.nxt, self.asked, self.requests, self.answers = missing, nxt, [], [], ()

    def retrieve_chunks(self, question):
        raise AssertionError("no search here")

    def _ask_fact(self, question, retrieved=None, every=False):
        self.asked.append(question)
        route = list(RULE.route(question))
        if any(w in question for w in self.answers):
            return {"status": "answer", "reply": "合成答案（T，第 3 頁）", "model": "m", "timings": {"total_s": 0.1}, "trace": {"route": route},
                    "claims": [{"text": "合成答案", "doc_id": "d", "title": "T", "pages": [3, 3], "quote": "q"}]}
        if not route:
            line, names = infer_scope.s1_ask(mvp4.lang(question))
            return server._clarify(line, "s1_ask", {"pending": question, "candidates": names}, "m")
        return {"status": "abstain", "reply": mvp4.ABSTAIN[mvp4.lang(question)], "claims": [], "model": "m", "timings": {"total_s": 0.1},
                "trace": {"route": route, "gate": None, "searched": None, "chunk_ids": [], "status": "abstain", "dropped": []}}

    def endpoint(self, messages, schema, *_a, **_k):
        self.requests.append((messages, schema))
        if isinstance(self.missing, Exception):
            raise self.missing
        return json.dumps({"reason": "r", "next": self.nxt} | ({"missing": self.missing} if "missing" in schema["properties"] else {}))


@pytest.fixture
def engine(monkeypatch):
    for k, v in {"DEXRAG_DETAIL": "1", "DEXRAG_HR": "1", "DEXRAG_DESK": "1"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("DEXRAG_S1ASK", raising=False)
    e = Engine()
    monkeypatch.setattr(reason, "endpoint_llm", lambda *a, **k: e.endpoint(*a, **k))
    return e


class Talk:
    """One conversation at the service; the state goes back as the page sends it."""

    def __init__(self, svc):
        self.svc, self.cid, self.st = svc, None, None

    def say(self, turn):
        code, body, _ = self.svc.ask({"question": turn, "conversation_id": self.cid, "state": self.st})
        assert code == 200, body
        self.cid, self.st = body["conversation_id"], body.get("state")
        return body


@pytest.fixture
def talk(engine, monkeypatch):
    # the worker's pipeline is called in this process: the socket between the two needs AF_UNIX
    monkeypatch.setattr(H, "start_worker", lambda *_: SimpleNamespace(stop=lambda: None))
    svc = H.T48Service(engine, t48={"env": {"DEXRAG_DESK": "1"}})
    monkeypatch.setattr(worker, "ask", lambda _socket, req, timeout: {"status": "ok", "error_class": None} | svc.pipe.run_request(json.loads(json.dumps(req))))
    yield lambda: Talk(svc)
    svc.close()


def test_the_program_keeps_out_what_can_be_looked_up(engine):
    for q in VAGUE + CLEAR:
        n = len(engine.requests)
        flow.ask(engine, q)
        (messages, schema), = engine.requests[n:]
        plain = flow.messages(q, engine._ask_fact(q), flow.PROMPT_V2)
        assert (messages == plain, schema is flow.SCHEMA) == ((True, True) if q in KEPT_OUT else (False, False)), q
        assert messages[1] == plain[1]


def test_an_answer_an_ask_back_and_a_dropped_claim_change_no_request(engine):
    fact = engine._ask_fact("DEV 有點問題想問一下")
    for other in ({**fact, "status": "answer"}, {**fact, "status": "clarify"}, {**fact, "trace": {**fact["trace"], "dropped": [{}]}},
                  {**fact, "trace": {**fact["trace"], "gate": "protocol"}}, {**fact, "trace": {**fact["trace"], "route": ["dev", "ev"]}}, {"status": "abstain"}):
        assert not flow.needs_detail("DEV 有點問題想問一下", other)
    assert flow.needs_detail("DEV 有點問題想問一下", fact)


def test_off_as_shipped_nothing_changes(engine, monkeypatch):
    monkeypatch.delenv("DEXRAG_DETAIL")
    for q in VAGUE:
        reply = flow.ask(engine, q)
        assert "detail" not in reply["trace"] and engine.requests[-1][1] is flow.SCHEMA
        assert engine.requests[-1][0] == flow.messages(q, engine._ask_fact(q), flow.PROMPT_V2)
        assert desk.layout(reply, q)["desk"] in ("notfound", "engineer")


@pytest.mark.parametrize("missing,nxt", [("none", "finish"), ("?", "finish"), (OSError(), "finish"), ("trouble", "handoff"), ("trouble", "business"),
                                         ("item", "selection"), ("item", "sizing"), ("trouble", "nonsense")])
def test_any_other_choice_reads_as_before(engine, monkeypatch, missing, nxt):
    engine.missing, engine.nxt = missing, nxt
    on = [desk.layout(flow.ask(engine, q), q) for q in VAGUE]
    monkeypatch.delenv("DEXRAG_DETAIL")
    assert on == [desk.layout(flow.ask(engine, q), q) for q in VAGUE]


@pytest.mark.parametrize("nxt", ["finish", "diagnosis", "ask_product"])
def test_what_is_asked_for(engine, nxt):
    engine.nxt = nxt
    for missing, q, said, option in (("trouble", "DEV 有點問題想問一下", "DEV 出了什麼問題。請問警報燈閃幾下", "沒有閃燈"), ("trouble", "OMS1 不會動了", "請問 OMS1 發生什麼情形", "不清楚"),
                                     ("item", "OMS2 要怎麼設定", "還不知道要查 OMS2 的哪一項", "不清楚"), ("trouble", "M1 is acting up", "wrong with the M1. How many times", "No blinking"),
                                     ("item", "OMS2 setup", "which item of the OMS2", "Not sure")):
        engine.missing = missing
        out = desk.layout(flow.ask(engine, q), q)
        assert (out["desk"], out["options"]) == ("detail", [option]) and said in out["text"] and option in out["text"]
        assert out["state"]["pending"] == q


# the state after the first ask-back, the reply, the question the engine gets
REPLIES = [("DEV 有點問題想問一下", t, q) for t, q in (
    ("閃 7 下", "閃 7 下 DEV 有點問題想問一下"), ("7", "閃 7 下 DEV 有點問題想問一下"), ("7 下", "閃 7 下 DEV 有點問題想問一下"), ("馬達不會轉", "馬達不會轉 DEV 有點問題想問一下"),
    ("過壓報警怎麼解除", "DEV 過壓報警怎麼解除"), ("那 EV 呢", "EV 有點問題想問一下"), ("EV 過壓報警幾伏", "EV 過壓報警幾伏"), ("保固幾年", "保固幾年"),
    ("換個問題，CN1 腳位", "換個問題，CN1 腳位"))] + [("M1 is acting up", t, q) for t, q in (
        ("7 times", "blinks 7 times M1 is acting up"), ("It stops after power-on", "It stops after power-on M1 is acting up"),
        ("how do I reset the alarm?", "M1 how do I reset the alarm?"), ("What about the EV?", "EV is acting up"),
        ("What is the EV over-voltage alarm?", "What is the EV over-voltage alarm?"), ("What is the price?", "What is the price?"),
        ("another question: CN1 pins", "another question: CN1 pins"))]


@pytest.mark.parametrize("first,turn,question", REPLIES)
def test_a_reply_is_read_with_the_question_that_waits(engine, talk, first, turn, question):
    t = talk()
    assert t.say(first)["desk"] == "detail"
    t.say(turn)
    assert engine.asked[-1] == question


@pytest.mark.parametrize("first,nothing", [(q, t) for q, turns in (("DEV 有點問題想問一下", ("沒有閃燈", "沒有", "不知道", "不清楚", "都不是")),
                                                                    ("M1 is acting up", ("No blinking", "no", "not sure", "I don't know"))) for t in turns])
def test_a_reply_that_says_nothing_is_not_searched_and_the_second_time_a_person_is_offered(engine, talk, first, nothing):
    t, zh = talk(), desk.lang(first) == "zh"
    t.say(first)
    n = len(engine.asked), len(engine.requests)
    second = t.say(nothing)
    assert (second["desk"], second["question"], second["state"]["pending"]) == ("detail", first, first)
    assert ("發生什麼情形" if zh else "What does the M1 do") in second["text"]
    third = t.say(nothing)
    assert (third["desk"], third["question"], third["ticket_offer"], third.get("state")) == ("engineer", first, "engineering", None)
    assert third["sections"]["next"] == [desk.PREPARE["zh" if zh else "en"], desk.TICKET["zh" if zh else "en"]]
    assert (len(engine.asked), len(engine.requests)) == n


def test_the_first_reply_can_be_enough(engine, talk):
    engine.answers = ("閃 7 下",)
    t = talk()
    t.say("DEV 有點問題想問一下")
    assert t.say("7")["desk"] == "answer" and t.st is None


def test_two_vague_replies_end_at_a_person_and_keep_the_model(engine, talk):
    for first in ("DEV 有點問題想問一下", "我的 EV 好像怪怪的", "BVP 燈一直閃"):
        t = talk()
        t.say(first)
        assert t.say("就是怪怪的")["desk"] == "detail" and first in engine.asked[-1]
        assert t.say("還是怪怪的")["desk"] == "engineer" and first in engine.asked[-1]


def test_after_the_series_one_detail_is_asked_for_and_then_a_person(engine, talk):
    t = talk()
    assert t.say("驅動器怪怪的")["desk"] == "model"
    second = t.say("DEV")
    assert (second["desk"], second["options"]) == ("detail", ["沒有閃燈"]) and "DEV" in second["text"]
    assert t.say("沒有閃燈")["desk"] == "engineer" and "驅動器怪怪的" in engine.asked[-1]


@pytest.mark.parametrize("turn", ["好", "謝謝", "OK 謝謝"])
def test_a_thank_you_ends_it(engine, talk, turn):
    t = talk()
    t.say("DEV 有點問題想問一下")
    n = len(engine.asked)
    assert (t.say(turn)["desk"], t.st, len(engine.asked)) == ("thanks", None, n)


def test_what_may_be_an_accident_is_never_asked_back_and_keeps_its_warning(engine, talk):
    out = talk().say("M1 突然失控")
    assert out["desk"] != "detail" and out["warning"] == desk.SAFETY["zh"]
    t = talk()
    t.say("M1 沒反應")
    assert t.say("停不下來")["warning"] == desk.SAFETY["zh"]
    t = talk()
    t.say("M1 沒反應")
    assert t.say("冒煙了")["desk"] == "danger"


def test_a_mistyped_model_that_was_read_waits_as_it_was_read(engine, talk):
    t = talk()
    first = t.say("0MS1 不會動了")
    assert (first["desk"], first["state"]["pending"]) == ("detail", "OMS1 不會動了")
    assert t.say("不清楚")["desk"] == "engineer" and t.cid


def test_an_english_reply_asked_for_keeps_the_question(engine, talk):
    t = talk()
    t.say("DEV 有點問題想問一下")
    second = t.say("English please")
    assert (second["desk"], second["lang"]) == ("detail", "en") and "DEV" in second["text"]


def test_the_option_joins_its_question_after_the_conversation_is_opened_again(engine, talk):
    t = talk()
    t.say("DEV 有點問題想問一下")
    turn = t.svc.c.get(f"/api/conversations/{t.cid}").json()["turns"][-1]
    t.st = turn["reply"]["state"]
    assert t.say(asked.NO_BLINK["zh"])["state"]["pending"] == "DEV 有點問題想問一下"


def test_how_often_a_question_was_asked_back():
    for n, st in ((0, None), (0, {"last": "x"}), (0, {"pending": "x", "candidates": ["ev"], "inferred": True}), (1, True), (1, {"pending": "x", "candidates": ["DEV"]}),
                  (2, {"pending": "x", "candidates": ["DEV", "都不是"]}), (1, {"pending": "x", "candidates": infer_scope.s1_ask("zh")[1]}),
                  (2, {"pending": "x", "candidates": infer_scope.s1_ask("en", again=True)[1]})):
        assert desk.asks_made(st) == n
