"""DEXRAG_DOOR (docs/briefs/2026-12-25/fix14-spec.md, part 甲), CPU, no model: a stand-in says what the model would. What a message is, an accident, a
wish for one of our people or something for the manuals, is read from the whole chat; the program keeps the safe side. The rest is the
service: /api/ask, the records, the worker's pipeline, the engine's entry, the desk (test_turn.py, test_detail.py)."""
from __future__ import annotations

import concurrent.futures
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import desk  # noqa: E402
import door  # noqa: E402
import llm1_host  # noqa: E402
import reason  # noqa: E402
from deploy import release, tickets, worker  # noqa: E402
from deploy.config import ENGINE_ENV_ABSENT, REPO, SERVICE_MODEL, T48, door_on, t48_conf  # noqa: E402
from deploy.tests import helpers as H  # noqa: E402
from test_detail import Talk  # noqa: E402
from test_turn import ITEM, OTHER_ITEM, site  # noqa: E402, F401 — a fixture

DANGER, IF_NOW, BUTTON = desk.SAFETY["zh"], desk.IF_NOW["zh"], desk.NO_ACCIDENT["zh"]
KNOWN = "LC1 的端子腳壓斷了"  # the rules take it for an accident
MAYBE = "DEV 過載會起火嗎"  # the rules look it up, the warning first
UNKNOWN = "DEV 的線在滋滋叫"  # the rules see nothing in it
MEETING = "後天早上在廠裡等"


@pytest.fixture
def at_door(site, monkeypatch):  # noqa: F811
    """make(...): a service with the switch on; `svc.says`: the model's label, a raw reply, an exception, or a function that gives one of them;
    `svc.given`: what it was given."""
    def make(on=True, accounts=(("u0", "staff", "L3"),), **env):
        service = H.T48Service
        monkeypatch.setattr(H, "T48Service", lambda engine, t48: service(engine, t48={"env": t48["env"] | ({"DEXRAG_DOOR": "1"} if on else {}) | env}, accounts=accounts))
        svc = site(True)
        monkeypatch.setattr(H, "T48Service", service)
        svc.engine.answers, svc.says, svc.given = ("DEV", "LC1", "EV"), "lookup", []

        def call(model, messages, timeout):
            svc.given.append((messages, timeout))
            says = svc.says() if callable(svc.says) else svc.says
            if isinstance(says, Exception):
                raise says
            return says if says not in door.KINDS else json.dumps({"is": says})
        monkeypatch.setattr(door, "call", call)
        return svc
    return make


def note(svc):
    return svc.records()[-1]["trace"]["door"]


def is_the_accident_reply(body, q):
    said = desk.front_reply("danger", q)
    assert (body["desk"], body["route"], body["reply"], body["text"], body["ticket_offer"]) == ("danger", "desk_danger", said["reply"], said["text"], "engineering")
    assert body["options"] == [desk.NO_ACCIDENT[desk.lang(q)]] and body["state"]["pending"] == q and "warning" not in body


# --- the switch ---
def test_the_switch_and_what_is_released():
    assert "DEXRAG_DOOR" in ENGINE_ENV_ABSENT and T48["env"]["DEXRAG_DOOR"] is None and not door_on(t48_conf({}))
    with pytest.raises(SystemExit, match="DEXRAG_DOOR needs DEXRAG_DESK=1"):
        t48_conf({"t48": {"env": {"DEXRAG_DOOR": "1"}}})
    assert door_on(t48_conf({"t48": {"env": {"DEXRAG_DOOR": "1", "DEXRAG_DESK": "1"}}}))
    assert "door.py" in release.T48_CODE and str(door.PROMPT.relative_to(REPO)).replace(os.sep, "/").startswith(release.T48_PROMPTS[2] + "/")
    assert door.TEMPLATE == llm1_host.MODELS[SERVICE_MODEL]["template"]  # the web process loads no engine module


def test_off_the_model_is_not_asked_and_nothing_is_recorded_of_it(at_door):
    svc = at_door(on=False)
    for q in (KNOWN, MAYBE, UNKNOWN, "請幫我轉真人", f"DEV 的{ITEM}"):
        body = Talk(svc).say(q)
        rec = svc.records()[-1]
        assert not svc.given and "door" not in (rec["trace"] or {}) and "door_ms" not in rec["latency_ms"]
        assert IF_NOW not in body["text"]


# --- an accident ---
@pytest.mark.parametrize("says", ["accident", TimeoutError(), OSError("refused"), "", "yes", '{"is": "maybe"}', "[]", "null", '{"is": ["lookup"]}'])
def test_a_hazard_word_and_no_other_reading_is_an_accident_as_before(at_door, says):
    svc = at_door()
    svc.says = says
    is_the_accident_reply(Talk(svc).say(KNOWN), KNOWN)
    assert not svc.engine.asked and len(svc.given) == 1 and svc.given[0][1] <= door.HURRY_S


def test_the_worker_down_or_busy_does_not_reach_it(at_door, monkeypatch):
    svc = at_door()

    def down(*_a, **_k):
        raise ConnectionError("no worker")
    for ask in (down, lambda *_a, **_k: {"status": "rejected_busy"}):
        monkeypatch.setattr(worker, "ask", ask)
        for q, says in ((KNOWN, "accident"), (KNOWN, TimeoutError()), (UNKNOWN, "accident")):
            svc.says = says
            is_the_accident_reply(Talk(svc).say(q), q)
        svc.says = "lookup"
        code, body, _ = svc.ask({"question": KNOWN})  # read as none, and nobody to look it up
        assert code == 503 and body["warning"] == IF_NOW and body["text"].startswith(IF_NOW + "\n\n") and body["ticket_offer"] == "engineering"


def test_no_hazard_word_and_the_model_says_accident(at_door):
    svc = at_door()
    svc.says = "accident"
    for q in (UNKNOWN, "請工程師馬上來", "smells funny and it hums"):  # the second one is a wish for a person by the rules
        assert desk.danger(q) is None
        is_the_accident_reply(Talk(svc).say(q), q)
    assert not svc.engine.asked and svc.given[0][1] <= door.LATE_S


def test_the_button_after_an_accident_only_the_model_saw(at_door):
    svc = at_door()
    svc.says = "accident"
    t = Talk(svc)
    t.say(UNKNOWN)
    body = t.say(BUTTON)  # the model would say it again
    assert len(svc.given) == 1 and svc.engine.asked == [UNKNOWN]
    assert body["desk"] == "answer" and body["warning"] == DANGER and body["text"].startswith(DANGER + "\n\n") and body["ticket_offer"] == "engineering"
    t = Talk(svc)
    t.say(KNOWN)
    assert t.say(BUTTON)["warning"] == DANGER  # the customer has said that it is none, not the model


def test_no_answer_of_the_model_and_no_hazard_word_is_as_without_the_switch(at_door):
    seen = []
    for on in (False, True):
        svc = at_door(on)
        svc.says = TimeoutError()
        t = Talk(svc)
        bodies = [t.say(q) for q in (f"DEV 的{ITEM}", MAYBE, "請幫我轉真人", "你好", "你答錯了")]
        seen.append([{k: v for k, v in b.items() if k not in ("request_id", "conversation_id", "timings")} for b in bodies])
    assert seen[0] == seen[1] and seen[1][1]["warning"] == DANGER


# --- a label that comes after the wait ---
@pytest.fixture
def goes_late(monkeypatch):
    """goes_late(svc, says, comes): from now on the model says `says` after the wait: while the message is looked up, or with comes=False only
    when the reply has been sent. `instead`: takes the place of the worker."""
    gates = []

    def go(svc, says, comes=True, instead=None):
        gate, jobs, start, look_up = threading.Event(), [], door.ask, instead or worker.ask
        gates.append(gate)

        def ask(*a, **k):
            try:
                return look_up(*a, **k)
            finally:
                if comes:
                    gate.set()
                    concurrent.futures.wait(jobs, 20)
        svc.says = lambda: gate.wait(20) and says
        monkeypatch.setattr(door, "CALM_S", .05)
        monkeypatch.setattr(door, "HURRY_S", .05)
        monkeypatch.setattr(door, "ask", lambda *a: jobs.append(start(*a)) or jobs[-1])
        monkeypatch.setattr(worker, "ask", ask)
    yield go
    for gate in gates:
        gate.set()


def bare(x):
    """A reply or a record without what differs between two services and two moments."""
    x = {k: v for k, v in x.items() if k not in ("request_id", "conversation_id", "timings", "latency_ms", "ts_start", "ts_end", "seq", "release_id", "nonce", "sha256", "prev_sha256")}
    return x | ({"trace": {k: v for k, v in (x["trace"] or {}).items() if k != "door"}} if "trace" in x else {}) | (
        {"view": x["view"] | {"body": bare(x["view"]["body"])}} if "view" in x else {})


def busy(*_a, **_k):
    return {"status": "rejected_busy"}


def down(*_a, **_k):
    raise ConnectionError("no worker")


@pytest.mark.parametrize("instead", [None, busy, down])
@pytest.mark.parametrize("first,q", [(None, UNKNOWN), (f"DEV 的{ITEM}", UNKNOWN), (f"DEV 的{ITEM}", MAYBE), (None, "smells funny, my DEV")])
def test_a_late_accident_is_answered_and_kept_as_one_in_time(at_door, goes_late, first, q, instead):
    seen = []
    for is_late in (False, True):
        svc = at_door()
        t = Talk(svc)
        if first:
            t.say(first)
        svc.says = "accident"
        if is_late:
            goes_late(svc, "accident", instead=instead)
        body, rec = t.say(q), svc.records()[-1]
        is_the_accident_reply(body, q)
        seen.append((bare(body), bare(rec), svc.app.state.conversations.c[t.cid]["last"][1]))
    assert seen[0] == seen[1] and "合成答案" not in json.dumps([body, rec], ensure_ascii=False)  # nothing of what was looked up
    got = note(svc)
    assert got["said"] is None and got["why"] == "TimeoutError" and got["late"]["said"] == "accident" and got["late"]["used"] is True and got["late"]["s"] >= got["s"]
    assert svc.given[-1][1] > 30  # the wait is over after CALM_S, the call is not
    if not instead:
        assert svc.engine.asked[-1] == q  # it had been looked up
        lg = desk.lang(q)
        assert t.say(desk.NO_ACCIDENT[lg])["warning"] == desk.SAFETY[lg] and svc.engine.asked[-2:] == [q, q]  # the button does what it does after one in time


@pytest.mark.parametrize("says", ["lookup", "person", TimeoutError(), "yes", None], ids=str)
@pytest.mark.parametrize("q", [UNKNOWN, MAYBE, f"DEV 的{ITEM}"])
def test_any_other_late_label_changes_nothing(at_door, goes_late, says, q):
    without = bare(Talk(at_door(on=False)).say(q))
    svc = at_door()
    goes_late(svc, says or "accident", comes=says is not None)  # None: it has not come when the reply is sent
    assert bare(Talk(svc).say(q)) == without and svc.engine.asked == [q]
    got = note(svc)
    label = says if says in door.KINDS else None
    assert got["said"] is None and (got["late"]["used"], got["late"]["said"]) == (False, label) and ("why" in got["late"]) is (label is None)


def test_a_label_in_time_or_a_call_that_failed_leaves_no_late_one(at_door):
    svc = at_door()
    for svc.says in ("lookup", OSError("refused")):
        Talk(svc).say(UNKNOWN)
        assert "late" not in note(svc)


def test_a_hazard_word_waits_for_no_late_label(at_door, goes_late):
    svc = at_door()
    goes_late(svc, "lookup")
    is_the_accident_reply(Talk(svc).say(KNOWN), KNOWN)
    assert "late" not in note(svc) and svc.given[0][1] <= door.HURRY_S  # the call ends with the wait


def test_four_slow_calls_hold_up_nobody_else(at_door, monkeypatch):
    """Four customers whose calls go on after the wait, looked up meanwhile; a fifth one's label comes in time."""
    svc, gate, slow = at_door(), threading.Event(), threading.Semaphore(4)
    svc.says = lambda: "person" if not slow.acquire(blocking=False) else gate.wait(20) and "lookup"
    monkeypatch.setattr(door, "CALM_S", .2)
    reached, look_up = threading.Barrier(5), worker.ask

    def ask(*a, **k):
        reached.wait(20)
        gate.wait(20)
        return look_up(*a, **k)
    monkeypatch.setattr(worker, "ask", ask)
    clients = [svc.client("u0") for _ in range(4)]  # four logins: one alone may not hold them
    with concurrent.futures.ThreadPoolExecutor(4) as customers:
        jobs = [customers.submit(svc.ask, {"question": UNKNOWN}, c) for c in clients]
        try:
            reached.wait(20)
            monkeypatch.setattr(door, "CALM_S", 8)
            t0 = time.perf_counter()
            assert Talk(svc).say(MEETING)["desk"] == "human" and time.perf_counter() - t0 < 4
        finally:
            gate.set()
        assert [j.result()[0] for j in jobs] == [200] * 4


def test_a_call_has_a_limit_of_its_own_with_the_wait_for_a_place_in_it(monkeypatch):
    gate, made = threading.Event(), []
    monkeypatch.setattr(door, "_CALLS", concurrent.futures.ThreadPoolExecutor(1))
    monkeypatch.setattr(door, "call", lambda _m, _g, timeout: made.append(timeout) or gate.wait(20) and '{"is": "lookup"}')
    jobs = [door.ask("m", [], UNKNOWN, limit) for limit in (5, .1, 5)]
    assert [door.read(j, 0) for j in jobs] == [None] * 3
    time.sleep(.15)
    gate.set()
    first, second, third = (door.read(j, 20) for j in jobs)
    assert first["said"] == third["said"] == "lookup" and second["said"] is None and second["why"] == "TimeoutError" and second["s"] >= .1
    assert len(made) == 2 and all(0 < x <= 5 for x in made) and made[1] < made[0]  # the second one's time was over: it is not made


# --- a hazard word, and no accident ---
@pytest.mark.parametrize("q,line", [(KNOWN, IF_NOW), (MAYBE, IF_NOW), ("DEV on fire", desk.IF_NOW["en"])])
def test_it_is_looked_up_with_the_conditional_line_first(at_door, q, line):
    svc = at_door()
    body = Talk(svc).say(q)
    assert svc.engine.asked == [q] and body["desk"] == "answer" and body["warning"] == line
    assert body["text"].startswith(line + "\n\n") and body["text"].count(line) == 1 and DANGER not in body["text"] and body["ticket_offer"] == "engineering"
    rec = svc.records()[-1]
    assert rec["trace"]["door"]["said"] == "lookup" and rec["latency_ms"]["door_ms"] >= 0
    assert "door" not in json.dumps({k: v for k, v in body.items() if k != "text"})  # the record's only


def test_the_line_stands_over_every_other_reply_too(at_door):
    svc = at_door()
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    svc.engine.said = {"message_is": "thanks, waits or small talk", "question": ""}
    svc.engine.answers = ()
    body = t.say("剛才冒煙是開玩笑的")  # turn.read: nothing to look up
    assert body["desk"] == "nothing" and body["text"].startswith(IF_NOW + "\n\n") and body["warning"] == IF_NOW and body["ticket_offer"] == "engineering"
    svc.says = "person"
    body = Talk(svc).say("昨天有冒煙，請派人來")
    assert body["desk"] == "human" and body["text"].startswith(IF_NOW + "\n\n") and body["ticket_offer"] == "engineering"
    svc.says = "lookup"
    assert Talk(svc).say("過載會起火嗎")["text"].startswith(IF_NOW + "\n\n")  # not found


def test_a_message_read_as_no_accident_is_read_with_the_chat(at_door):
    svc = at_door()
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    svc.engine.said = {"question": "DEV 過載會起火嗎"}
    body = t.say("過載會起火嗎")
    assert svc.sent[-1]["chat"]["last"] == f"DEV 的{ITEM}" and svc.engine.asked[-1] == "DEV 過載會起火嗎" and body["warning"] == IF_NOW
    svc.says = TimeoutError()
    t.say("過載會起火嗎")
    assert "chat" not in svc.sent[-1]  # as without the switch


def test_what_cannot_be_looked_up_stays_an_accident(at_door):
    svc = at_door(accounts=(("u0", "staff", "L3"), ("low", "staff", "L1")))
    long = "驅動器冒煙了 " + "很長" * 300
    assert Talk(svc).say(long)["desk"] == "danger"
    code, body, _ = svc.ask({"question": KNOWN, "conversation_id": "00000000-0000-4000-8000-000000000000"})
    assert code == 200 and body["desk"] == "danger"
    code, body, _ = svc.ask({"question": KNOWN}, svc.client("low"))
    assert code == 200 and body["desk"] == "danger"
    svc.says = "accident"  # and one without a hazard word is one there too
    code, body, _ = svc.ask({"question": UNKNOWN, "conversation_id": "00000000-0000-4000-8000-000000000000"})
    assert code == 200 and body["desk"] == "danger" and body["conversation_id"]
    code, body, _ = svc.ask({"question": UNKNOWN + "很長" * 300})
    assert code == 200 and body["desk"] == "danger"
    svc.says = "lookup"
    assert svc.ask({"question": UNKNOWN + "很長" * 300})[0] == 413
    assert svc.ask({"question": UNKNOWN, "conversation_id": "00000000-0000-4000-8000-000000000000"})[0] == 404


def test_a_person_is_offered_where_the_joined_question_is_too_long(at_door):
    """Neither the message nor the question that waits is too long, both together are: the worker takes neither."""
    svc = at_door()
    waits = {"pending": "DEV 的" + "參數設定" * 100, "candidates": ["DEV", "LC1"]}
    code, body, _ = svc.ask({"question": KNOWN + "，" + "請問接線方式" * 70, "state": waits})
    assert code == 413 and body["desk"] == "rejected" and body["text"].startswith(IF_NOW + "\n\n")
    assert body["ticket_offer"] == "engineering" and body["request_id"]


# --- a person ---
def test_a_person_is_wanted(at_door):
    svc = at_door()
    svc.says = "person"
    t = Talk(svc)
    for q in ("東西修了又壞，我要找主管談", MEETING, "可以約你們業務來拜訪嗎", "明天下午 3:30 可以", "打 0912-345-678 給我", "Can your manager call me on Tuesday at 10 am?"):
        body = t.say(q)
        lg = desk.lang(q)
        assert body["desk"] in ("human", "sales") and body["route"] == "desk_" + body["desk"], q  # the page opens the form for these
        assert body["sections"]["answer"] == [{"text": desk.PERSON[lg], "refs": []}] and body["ticket_offer"] in ("engineering", "sales")
        assert not body["options"] and "state" not in body and "型號" not in body["text"] and not body["text"].startswith("【答案】\n可以")
    assert not svc.engine.asked and not svc.sent


def test_who_gets_it(at_door):
    svc = at_door()
    svc.says = "person"
    assert Talk(svc).say("想跟你們談報價")["ticket_offer"] == "sales" and Talk(svc).say("我要投訴")["ticket_offer"] == "engineering"
    assert desk.TRADE.pattern == reason.BUSINESS.pattern  # the web process loads no engine module


@pytest.mark.parametrize("q", ["DEV 壞了請派人來", "CN3 第 5 腳斷了，請工程師打給我", "閃 3 下，請人回電", "參數 09-22 找誰問"])
def test_with_a_product_a_number_or_a_code_it_is_looked_up_and_a_person_is_offered(at_door, q):
    svc = at_door()
    svc.says = "person"
    body = Talk(svc).say(q)
    assert svc.engine.asked and body["desk"] not in ("human", "sales") and body["ticket_offer"] == "engineering"


def test_the_fixed_replies_stay_and_are_not_read(at_door):
    svc = at_door()
    svc.says = "person"
    for q, kind in (("你好", "hello"), ("謝謝", "thanks"), ("你們有哪些產品", "about"), ("我不知道型號", "nomodel")):
        assert Talk(svc).say(q)["desk"] == kind
    assert not svc.given
    for q, kind in (("你答錯了", "complaint"), ("asdfgh", "unclear"), ("講個笑話", "offtopic")):  # read for an accident only
        assert Talk(svc).say(q)["desk"] == kind
    assert len(svc.given) == 3
    svc.says = "lookup"
    assert Talk(svc).say("請幫我轉真人")["desk"] == "human"


# --- what the model is given ---
def test_it_reads_the_whole_chat_from_the_records(at_door):
    svc = at_door()
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    t.say("你好")
    t.say(f"那{OTHER_ITEM}\n呢")
    (system, user), _ = svc.given[-1]
    assert system == {"role": "system", "content": door.PROMPT.read_text("utf-8")} and svc.given[0][0][0] == system
    lines = user["content"].split("\n")
    assert lines[1:6:2] == [f"Customer: DEV 的{ITEM}", "Customer: 你好", ""] and lines[2] == "Service: 合成答案"
    assert lines[-1] == f"那{OTHER_ITEM} 呢"
    svc.says = "accident"
    t.say(UNKNOWN)
    svc.says = "lookup"
    t.say(f"那{ITEM}呢")
    assert f"Customer: {UNKNOWN}\nService: {DANGER}" in svc.given[-1][0][1]["content"]


def test_a_chat_that_cannot_be_read_counts_as_no_answer(at_door, monkeypatch):
    from deploy import conversations
    svc = at_door()
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    monkeypatch.setattr(conversations, "records", lambda *_a, **_k: 1 / 0)
    assert t.say(KNOWN)["desk"] == "danger" and note(svc) == {"said": None, "why": "ZeroDivisionError", "s": 0} and len(svc.given) == 1


def rec(typed, reply):
    return {"question": typed, "status": "ok", "trace": None, "view": {"body": {"desk": "answer", "sections": {"answer": [{"text": reply}]}}}}


def test_too_long_a_chat_loses_our_replies_first():
    recs = [rec(f"問{i}" + "字" * 90, f"答{i}" + "字" * 900) for i in range(10)]
    text = door.given(recs, "最後")[1]["content"]
    assert all(f"問{i}字" in text for i in range(10)) and "答9字" in text and "答0字" not in text and len(text) < door.CHARS + 200
    recs = [rec(f"問{i}" + "字" * 490, "答") for i in range(30)]
    text = door.given(recs, "最後")[1]["content"]
    assert "問29字" in text and "問0字" not in text and "答" not in text and text.endswith("最後") and len(text) < door.CHARS + 200
    assert len(door.given([], "長" * 20000)[1]["content"]) < door.CHARS + 200


# --- the call ---
@pytest.fixture
def port(monkeypatch):
    """A model's port on this machine: `does` is a reply, or the seconds it goes on without one."""
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            self.server.got.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            does = self.server.does
            if isinstance(does, float):  # one byte at a time: the socket's own time limit starts again with each
                self.send_response(200)
                self.send_header("Content-Length", "1000")
                self.end_headers()
                while not self.server.freed.wait(.1) and (does := does - .1) > 0:
                    self.wfile.write(b" ")
                return
            out = json.dumps({"choices": [{"message": {"content": does}}]}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, *_):
            pass
    s = HTTPServer(("127.0.0.1", 0), Handler)
    s.got, s.does, s.freed = [], '{"is": "person"}', threading.Event()
    threading.Thread(target=s.serve_forever, daemon=True).start()
    monkeypatch.setenv("DEMO_LLM_URL", f"http://127.0.0.1:{s.server_port}/")
    yield s
    s.freed.set()
    s.shutdown()
    s.server_close()


def test_one_short_reply_is_asked_for(port):
    got = door.read(door.ask("the model", [], UNKNOWN, 5), 5)
    assert got["said"] == "person" and got["s"] < 5
    (sent,) = port.got
    assert (sent["model"], sent["temperature"], sent["chat_template_kwargs"]) == ("the model", 0, door.TEMPLATE) and sent["max_tokens"] <= 20
    assert sent["response_format"]["json_schema"]["schema"]["properties"] == {"is": {"type": "string", "enum": list(door.KINDS)}}


def test_the_time_limit_is_for_the_whole_call(port, monkeypatch):
    port.does = 5.0
    t0 = time.perf_counter()
    assert door.read(door.ask("m", [], UNKNOWN, .5), .5) is None and time.perf_counter() - t0 < 1.5
    monkeypatch.setenv("DEMO_LLM_URL", "http://127.0.0.1:1")
    assert door.read(door.ask("m", [], UNKNOWN, 5), 5)["said"] is None


def test_the_answer_has_the_time_that_is_left(at_door, monkeypatch):
    svc = at_door()
    given = {}

    def ask(_socket, req, timeout):
        given.update(left=req["deadline"] - time.time(), timeout=timeout)
        return {"status": "rejected_busy"}
    monkeypatch.setattr(worker, "ask", ask)
    monkeypatch.setattr(door, "read", lambda *_a, **_k: {"said": "lookup", "s": 7.5})
    svc.ask({"question": UNKNOWN})
    budget = T48["budget_s"]["auto"]
    assert abs(given["left"] - (budget - 7.5)) < 1 and given["timeout"] == budget - 7.5 + 10


# --- the case that is sent to a person ---
def test_a_case_is_urgent_when_the_page_showed_a_warning():
    T = tickets.Tickets(by_mail=True)
    base = {"kind": "request", "status": "ok", "outcome": "answer", "flow": None}
    T.add(base | {"request_id": "a", "question": KNOWN, "trace": {"door": {"said": "lookup"}}})
    T.add(base | {"request_id": "b", "question": UNKNOWN, "trace": {"door": {"after_all": True}}})
    T.add(base | {"request_id": "c", "question": UNKNOWN, "trace": {"door": {"said": "lookup"}}})
    assert T.urgent == {"a", "b"}


@pytest.mark.parametrize("text,names", [("後天早上十點", False), ("12/28 可以嗎", False), ("分機 123", False), ("28 號下午", False), ("3 天沒人回我", False), ("at 3 pm", False),
                                        ("BVP", True), ("第 3 腳", True), ("3 號腳", True), ("CN4", True), ("0x6041", True), ("24V", True), ("09-22", True), ("加我 LINE", False)])
def test_what_belongs_to_a_machine(text, names):
    assert door.about_a_machine(text) is names
