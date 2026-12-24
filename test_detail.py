"""DEXRAG_DETAIL (docs/briefs/2026-12-24/ask-detail-spec.md), CPU, no model: a vague question that is not found is asked for one
detail, or for a word that looks mistyped, at most twice, and never loses its model. The fact route and the controller are fakes; the rest is the service:
/api/ask, the worker, the engine's entry, the flow, the desk."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from types import SimpleNamespace

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import asked  # noqa: E402
import desk  # noqa: E402
import flow  # noqa: E402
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
        self.words, self.word_calls = [], []  # [(typed, means)] the model names, or an exception

    def retrieve_chunks(self, question):
        raise AssertionError("no search here")

    def _ask_fact(self, question, retrieved=None, every=False):
        self.asked.append(question)
        route = list(RULE.route(question))
        if any(w in question for w in self.answers):
            return {"status": "answer", "reply": "合成答案（T，第 3 頁）", "model": "m", "timings": {"total_s": 0.1}, "trace": {"route": route},
                    "claims": [{"text": "合成答案", "doc_id": "d", "title": "T", "pages": [3, 3], "quote": "q"}]}
        if not route:
            return server._clarify(mvp4.CLARIFY[mvp4.lang(question)], None, {"pending": question, "candidates": []}, "m")
        return {"status": "abstain", "reply": mvp4.ABSTAIN[mvp4.lang(question)], "claims": [], "model": "m", "timings": {"total_s": 0.1},
                "trace": {"route": route, "gate": None, "searched": None, "chunk_ids": [], "status": "abstain", "dropped": []}}

    def call_llm(self, question, messages, schema=None, max_tokens=None, timeout=180):
        self.word_calls.append((question, messages, schema, max_tokens, timeout))
        if not isinstance(self.words, list):
            raise self.words
        return json.dumps({"words": [{"typed": a, "means": b} for a, b in self.words]}, ensure_ascii=False)

    def endpoint(self, messages, schema, *_a, **_k):
        self.requests.append((messages, schema))
        if isinstance(self.missing, Exception):
            raise self.missing
        return json.dumps({"reason": "r", "next": self.nxt} | ({"missing": self.missing} if "missing" in schema["properties"] else {}))


@pytest.fixture
def engine(monkeypatch):
    for k, v in {"DEXRAG_DETAIL": "1", "DEXRAG_HR": "1", "DEXRAG_DESK": "1"}.items():
        monkeypatch.setenv(k, v)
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
                  (2, {"pending": "x", "candidates": ["DEV", "都不是"]})):
        assert desk.asks_made(st) == n


# --- the sentences as the service writes them: in the web process, which has no DEXRAG_MVP and loads no engine module ---
WEB = """import json, sys
import desk
jobs, turns = json.load(sys.stdin)
said = []
for detail, question, again in jobs:
    reply = {"status": "abstain", "reply": desk.ABSTAIN[desk.lang(question)], "claims": [], "trace": {"route": [], "detail": detail}}
    said.append(desk.layout(reply, question, again))
kept = [desk.joined(turn, state) for turn, state in turns]
print(json.dumps([said, kept, sorted(m for m in ("retrieve", "scope", "lookup_v3", "mvp4", "reason") if m in sys.modules)]))"""


def web(jobs, turns=()):
    env = {k: v for k, v in os.environ.items() if not k.startswith("DEXRAG_")}
    p = subprocess.run([sys.executable, "-c", WEB], input=json.dumps([jobs, turns]), cwd=desk.ROOT, env=env, capture_output=True, encoding="utf-8", timeout=120)
    assert p.returncode == 0, p.stderr[-2000:]
    said, kept, engine_modules = json.loads(p.stdout)
    assert engine_modules == []
    return said, kept


def test_every_ask_back_names_the_models_as_written_and_shows_no_placeholder():
    whole = {"zh": ("{} 有問題", "{} 和 {} 都有問題", "驅動器有問題"), "en": ("My {} is not working", "My {} and {} are not working", "My drive at ACME is not working")}
    names = [f(n) for n in (*desk.options({}), "M0X", "OMSX", "OMJ1E", "OMS2C-N015RE", "BVPC-F190CE") for f in (str, str.lower, str.title)]
    written = [(lg, [n], one.format(n)) for lg, (one, _, _) in whole.items() for n in names]
    written += [(lg, [a, b], two.format(a, b)) for lg, (_, two, _) in whole.items() for a, b in (("DEV", "EV"), ("ev", "OMS2"), ("BVP", "m1"))]
    written += [(lg, [], none) for lg, (_, _, none) in whole.items()]
    jobs, want = [], []
    for lg, models, q in written:
        waits, series = ({"pending": q, "candidates": c, "inferred": False} for c in ([asked.NO_BLINK[lg]], ["DEV", "BVP"]))
        for kind, blink, again, start in (("trouble", True, None, "blink"), ("trouble", False, None, "situation"), ("item", True, None, "item"), ("item", False, series, "item"),
                                          ("trouble", True, series, "blink"), ("situation", False, waits, "situation")):
            jobs.append(({"kind": kind, "blink": blink}, q, again))
            want.append((lg, models, start))
    said, _ = web(jobs)
    registry = {n.casefold() for n in asked.registry_names()}
    for (detail, q, again), (lg, models, kind), out in zip(jobs, want, said, strict=True):
        text = out["sections"]["answer"][0]["text"]
        assert (out["desk"], out["lang"], out["options"]) == ("detail", lg, [desk.DETAIL[kind][lg][2]]), q
        assert not set("{}") & set(text + "".join(out["sections"]["next"]) + out["text"]) and "  " not in text and "ACME" not in text, (q, text)
        assert desk.models(text) == models, (q, text)
        assert models or not registry & {w.casefold() for w in text.split()}, (q, text)


def test_the_web_process_reads_a_model_given_after_an_answer_as_the_engine_does():
    listed = {"pending": "過壓報警是幾伏", "candidates": ["OMS1", "DEV"], "inferred": True}
    turns = [(t, listed) for t in ("DEV", "dev", "那 DEV 呢", "BVPC-F190CE", "OMS", "PJI")]
    _, kept = web([], turns)
    assert kept == [listed] * 4 + [listed | {"candidates": [], "inferred": False}] * 2
    assert kept == [desk.joined(t, st) for t, st in turns]


# --- a mistyped word: 您是指「電壓」嗎 (docs/briefs/2026-12-24/ask-typo-addendum.md) ---
TYPED = "DEV 的電厭規格"
MANUAL = [{"text": "過壓報警電壓 24 V，馬達轉速 3000 rpm"}, {"text": "最大電流；輸入電壓；三相馬達"}]


@pytest.fixture
def typo(engine):
    """Not found, nothing missing to the controller, and the model names the word."""
    assert not asked.likely(TYPED)
    engine.missing, engine.chunks, engine.words = "none", MANUAL, [("電厭", "電壓")]
    return engine


def test_the_word_is_asked_for_and_a_yes_looks_the_question_up_again(typo, talk):
    typo.answers = ("電壓",)
    for yes in ("是，電壓", "是", "好", "OK 謝謝", "對，是電壓", "電壓"):
        t = talk()
        first = t.say(TYPED)
        assert (first["desk"], first["status"], first["options"], first["state"]["pending"]) == ("detail", "clarify", ["是，電壓", "不是"], TYPED)
        assert "手冊裡沒有「電厭」，您是指「電壓」嗎？" in first["text"] and first["text"].count("電厭") == 1
        assert t.say(yes)["desk"] == "answer" and typo.asked[-1] == "DEV 的電壓規格"
    question, messages, schema, max_tokens, timeout = typo.word_calls[0]
    assert [m["content"] for m in messages] == [server.WORDS_PROMPT.read_text("utf-8"), TYPED] and (max_tokens, timeout) == (200, 5)
    assert len(typo.word_calls) == 6  # one for each first question


@pytest.mark.parametrize("no", ["不是", "不對", "不清楚", "沒有"])
def test_a_no_goes_on_to_the_detail_and_then_to_a_person(typo, talk, no):
    t = talk()
    t.say(TYPED)
    n = len(typo.asked)
    second = t.say(no)
    assert (second["desk"], second["state"]["pending"], len(typo.asked)) == ("detail", TYPED, n) and "請問 DEV 發生什麼情形" in second["text"]
    third = t.say("不清楚")
    assert (third["desk"], third["question"], len(typo.asked), len(typo.word_calls)) == ("engineer", TYPED, n, 1)


def test_a_yes_that_is_vague_is_asked_for_one_detail_and_no_more(typo, talk):
    typo.missing, typo.chunks, typo.words = "item", [{"text": "參數"}], [("參敷", "參數")]
    t = talk()
    assert t.say("EV 的參敷怎麼弄")["options"] == ["是，參數", "不是"]  # the word goes before the detail
    second = t.say("是")
    assert (second["desk"], second["options"], second["state"]["pending"]) == ("detail", ["不清楚"], "EV 的參數怎麼弄")
    assert t.say("怪怪的")["desk"] == "engineer" and "EV 的參數怎麼弄" in typo.asked[-1] and len(typo.word_calls) == 1


@pytest.mark.parametrize("turn,question", [("電流", f"電流 {TYPED}"), ("過壓報警怎麼解除", "DEV 過壓報警怎麼解除"), ("那 EV 呢", "EV 的電厭規格"), ("保固幾年", "保固幾年")])
def test_another_reply_is_read_as_one_to_the_detail(typo, talk, turn, question):
    t = talk()
    t.say(TYPED)
    t.say(turn)
    assert typo.asked[-1] == question


def test_no_word_is_asked_for_where_the_specification_says_so(typo, talk, monkeypatch):
    typo.answers = ("CN3",)
    for q in ("DEV 的 CN3 電厭", "What is the 電厭 spec of the DEV, please answer in English", "0MS1 的電厭規格", "M1 突然失控，電厭規格", "DEV 的街角定義"):
        assert "state" not in talk().say(q) and not typo.word_calls, q
    t = talk()
    t.say("電厭規格")  # the series was asked for: the word is not
    assert "state" not in t.say("DEV") and not typo.word_calls
    typo.words = OSError()
    assert talk().say(TYPED)["desk"] == "notfound" and len(typo.word_calls) == 1
    monkeypatch.delenv("DEXRAG_DETAIL")
    assert talk().say(TYPED)["desk"] == "notfound" and len(typo.word_calls) == 1


def test_only_a_word_the_manuals_bear_out_is_asked_for():
    for typed, means, ok in (("電厭", "電壓", True), ("電厭", "電壓值", False), ("電", "壓", False), ("電厭", "電塔", False), ("轉速", "電壓", False), ("過鴨", "過壓", False),
                             ("最大電留", "最大電流", False), ("輸入電厭", "輸入電壓", False), ("二相馬達", "三相馬達", False), ("三項馬達", "三相馬達", True), ("D鴨", "電壓", False)):
        said = json.dumps({"words": [{"typed": typed, "means": means}]})
        assert (server.mistyped("電厭 轉速 最大電留 輸入電厭 二相馬達 三項馬達 D鴨", said, MANUAL) == (typed, means)) == ok, typed
    two = json.dumps({"words": [{"typed": "轉速", "means": "電壓"}, {"typed": "電厭", "means": "電壓"}]})
    assert server.mistyped(TYPED, two, MANUAL) == ("電厭", "電壓")
