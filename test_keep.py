"""DEXRAG_KEEP (docs/briefs/2026-12-27/swarm15-spec.md, K), CPU, no model: a message that goes on has the passages the last answer was cited from beside
its own search, and the protocol manual the customer named where no product is spoken of; a line that prints the quote is the quote's own row; the
series are not asked for over an object only our reading has typed. The service, the fact route and the desk are the real ones; the test says what the
model writes and what the search finds."""
from __future__ import annotations

import os

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import mvp4  # noqa: E402
import turn  # noqa: E402
from demo import server  # noqa: E402
from deploy.config import ENGINE_ENV_ABSENT, T48, keep_on, t48_conf  # noqa: E402
from test_chatwrite import BY_ID, CHUNK, FOUND, LINE, Engine as Writer, note, site, writes  # noqa: E402, F401 — site is the fixture
from test_detail import Talk  # noqa: E402
from test_held import LOST, VAGUE  # noqa: E402
from test_ownwords import MORE  # noqa: E402
from test_turn import ITEM, NONE, OTHER_ITEM  # noqa: E402

SAME, NEW = {"question": f"DEV 的{OTHER_ITEM}"}, {"question": f"DEV 的{OTHER_ITEM}", "other": "new"}
NO_NAME = {"about": [turn.NO_PRODUCT]}
GENERAL = next(c for c in BY_ID.values() if c["doc_id"].startswith("canopen") and not server.scope.passage_scope(c) and c["n_chars"] > mvp4.SHORT)


@pytest.fixture
def keep(site, monkeypatch):  # noqa: F811
    """make(on): a service with DEXRAG_HELD; `svc.engine.finds`: the route and the passages of the next search."""
    monkeypatch.setattr(Writer, "cited_passages", server.DemoEngine.cited_passages, raising=False)

    def retrieve_chunks(self, question):
        self.searched.append(question)
        route, found = self.finds
        return route, [c["chunk_id"] for c in found], [mvp4.passage(c["chunk_id"], BY_ID) for c in found]
    monkeypatch.setattr(Writer, "retrieve_chunks", retrieve_chunks)

    def make(on=True, **env):
        monkeypatch.setenv("DEXRAG_KEEP", "1" if on else "0")
        svc = site(**({"DEXRAG_KEEP": "1"} if on else {}) | {"DEXRAG_HELD": "1"} | env)
        svc.engine.chunks, svc.engine.finds = [*BY_ID.values()], (["dev"], [CHUNK])
        return svc
    return make


def goes_on(svc, *messages, first=f"DEV 的{ITEM}", finds=(["dev"], [MORE[0]])):
    """The trace of the last of `messages`, (typed, what the model makes of it), after an answer cited from CHUNK."""
    t = Talk(svc)
    t.say(first)
    svc.engine.finds = finds
    for typed, said in messages:
        svc.engine.said = said
        t.say(typed)
    return svc.records()[-1]["trace"]


def ids(*chunks):
    return [c["chunk_id"] for c in chunks]


def test_the_switch(keep):
    assert "DEXRAG_KEEP" in ENGINE_ENV_ABSENT and T48["env"]["DEXRAG_KEEP"] is None and not keep_on(t48_conf({}))
    for on in (False, True):
        svc = keep(on)
        trace = goes_on(svc, ("那外殼呢", SAME))
        assert keep_on(t48_conf({"t48": {"env": {"DEXRAG_KEEP": "1" if on else None}}})) is on
        assert ("keep" in svc.sent[-1]["chat"], "kept" in trace) == (on, on)
        assert trace["chunk_ids"] == ids(MORE[0], CHUNK)[:1 + on]


# --- (a): the passages of the last answer ---
def test_the_last_answers_passage_stands_behind_the_search_and_can_be_cited(keep):
    svc = keep()
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    svc.engine.said, svc.engine.finds, svc.engine.written = SAME, (["dev"], [MORE[0]]), writes("合成答案。").replace('"passage": 1', '"passage": 2')
    assert t.say("那外殼呢")["desk"] == "answer"
    rec = svc.records()[-1]
    assert rec["trace"]["kept"] == ids(CHUNK) and [c["quote"] for c in rec["claims"]] == [LINE]


@pytest.mark.parametrize("messages,finds", [
    ([("那外殼呢", SAME)], (["dev"], [MORE[0], CHUNK])),  # the search has it
    ([("外殼有多重", NEW)], (["dev"], [MORE[0]])),  # a new question
    ([("外殼有多重", NEW), ("那高度呢", SAME)], (["dev"], [])),  # it goes on with the new one, which found nothing
    ([("那外殼呢", SAME | {"question": f"EV 的{OTHER_ITEM}", "about": ["EV"]})], (["dev"], [MORE[0]])),  # not a product he named: the reading is not used
    ([("那 EV 呢", {"question": f"EV 的{ITEM}", "about": ["EV"]})], (["ev"], [GENERAL])),  # another product
    ([("那外殼呢", TimeoutError())], (["dev"], [MORE[0]])),  # nobody read the chat
], ids=["in hand", "new", "after a new one", "not used", "another product", "not read"])
def test_nothing_is_put_in_where_it_is_not_the_same(keep, messages, finds):
    svc = keep()
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    svc.engine.finds, svc.engine.written = finds, FOUND
    for typed, said in messages:
        svc.engine.said = said
        t.say(typed)
    assert "kept" not in svc.records()[-1]["trace"]


def test_small_talk_and_a_reply_without_an_answer_leave_it_standing(keep):
    svc = keep()
    t = Talk(svc)
    t.say(f"DEV 的{ITEM}")
    svc.engine.finds, svc.engine.written = (["dev"], [MORE[0]]), FOUND
    for typed, said in (("謝謝你", NONE), ("那外殼呢", SAME), ("那高度呢", SAME)):
        svc.engine.said = said
        t.say(typed)
    assert svc.records()[-1]["trace"]["kept"] == ids(CHUNK)


def test_two_at_most_in_the_order_of_the_answer_and_never_in_the_place_of_another(keep):
    cited = [{"doc_id": c["doc_id"], "pages": c["pages"], "quote": max(c["text"].split("\n"), key=len)} for c in MORE[1:5]]
    got = server.DemoEngine.cited_passages(keep().engine, f"DEV 的{ITEM}", [cited[0], *cited], ["dev"], [MORE[1]])
    assert ids(*got) == ids(*MORE[2:4])


def test_one_that_takes_room_from_the_chat_is_left_out(keep, monkeypatch):
    svc = keep()
    monkeypatch.setattr(turn, "MAX_MODEL_LEN", 1)  # no room at all: each passage changes what is left of it
    monkeypatch.setattr(turn.Talk, "put_in", lambda self, make, limit, reading=True: (m := make("題"), limit - len(m[1]["content"]), {}))
    assert "kept" not in goes_on(svc, ("那外殼呢", SAME))


# --- (b): the protocol manual spoken of ---
def looked_up(svc):
    return svc.engine.searched[-1]


@pytest.mark.parametrize("said", [{"question": VAGUE} | NO_NAME, LOST | {"question": VAGUE, "other": "new"}], ids=["read", "not understood"])
def test_without_a_product_it_is_about_the_protocol_the_customer_named(keep, said):
    for on in (False, True):
        svc = keep(on)
        goes_on(svc, (VAGUE, said), first=f"CANopen 的{ITEM}", finds=(["canopen"], [GENERAL]))
        assert looked_up(svc) == (f"{VAGUE} (CANopen)" if on else VAGUE) and (not on or note(svc)["other"] == "same")


def test_the_newest_of_two_protocols_and_a_question_that_names_one(keep):
    svc = keep()
    then = ("那 CiA 402 的外殼呢", {"question": f"CiA 402 的{OTHER_ITEM}"} | NO_NAME)
    goes_on(svc, then, first=f"CANopen 的{ITEM}", finds=(["cia402"], [GENERAL]))
    assert looked_up(svc) == then[1]["question"]
    goes_on(svc, then, (VAGUE, {"question": VAGUE} | NO_NAME), first=f"CANopen 的{ITEM}", finds=(["cia402"], [GENERAL]))
    assert looked_up(svc) == f"{VAGUE} (CiA 402)"


@pytest.mark.parametrize("between", [(f"DEV 的{OTHER_ITEM}", {"question": f"DEV 的{OTHER_ITEM}", "about": ["DEV"]}), ("外殼有多重", {"question": "外殼有多重", "other": "new"} | NO_NAME)],
                         ids=["a product named later", "something else"])
def test_a_product_named_later_and_a_new_question_end_it(keep, between):
    svc = keep()
    goes_on(svc, between, (VAGUE, {"question": VAGUE} | NO_NAME), first=f"CANopen 的{ITEM}", finds=(["dev"], [MORE[0]]))
    assert looked_up(svc) == VAGUE
    svc = keep()
    goes_on(svc, ("外殼有多重", {"question": "外殼有多重", "other": "new"} | NO_NAME), first=f"CANopen 的{ITEM}")
    assert looked_up(svc) == "外殼有多重"


@pytest.mark.parametrize("first,typed,question", [
    ("CANopen 的站號怎麼設", "那如果走485呢", "走 RS-485 時站號怎麼設？"), ("CANopen 的站號怎麼設", "換成 modbus 的話呢", "使用 Modbus 時站號怎麼設？"),
    ("CANopen 的站號怎麼設", "那485的呢", "站號怎麼設？"), ("How do I set the node ID over CANopen?", "and over Modbus RTU?", "How do I set the station number over Modbus RTU?"),
    ("我們沒有用canopen 是走485 鮑率怎麼改", "那站號呢", "站號怎麼改？"), ("我們沒有用 CANopen，鮑率怎麼改", "那站號呢", "站號怎麼改？"),
    ("不是 CANopen，鮑率怎麼改", "那站號呢", "站號怎麼改？"), ("We don't use CANopen. How do I set the baud rate?", "and the station number?", "How do I set the station number?")])
def test_another_bus_and_a_protocol_the_customer_does_not_use_are_no_subject(keep, first, typed, question):
    svc = keep()
    goes_on(svc, (typed, {"question": question} | NO_NAME), first=first, finds=(["canopen"], [GENERAL]))
    assert looked_up(svc) == question and svc.records()[-1]["trace"]["turn"]["used"]


def test_the_protocol_named_after_another_bus_counts_and_the_other_bus_ends_it(keep):
    svc = keep()
    back = ("那 CANopen 的呢", {"question": f"CANopen 的{ITEM}"} | NO_NAME)
    over, on = ("那走485呢", {"question": f"走 RS-485 的{ITEM}"} | NO_NAME), (VAGUE, {"question": VAGUE} | NO_NAME)
    goes_on(svc, over, on, first=f"CANopen 的{ITEM}", finds=(["canopen"], [GENERAL]))
    assert looked_up(svc) == VAGUE
    goes_on(svc, over, back, on, first=f"CANopen 的{ITEM}", finds=(["canopen"], [GENERAL]))
    assert looked_up(svc) == f"{VAGUE} (CANopen)"


# --- (c): the quote's own row ---
def test_a_line_that_prints_the_quote_is_its_own_row_and_one_that_does_not_is_borrowed(monkeypatch):
    cell = "9: STOP-MODE2 D.00"  # of the inputs X1 to X5, a row each
    chunk = next(c for c in BY_ID.values() if c["doc_id"] == "ev-um" and all(f"|{x}<br>" in c["text"] for x in ("02-15", "06-03", "06-04")))
    assert [cell in next(x for x in chunk["text"].split("\n") if x.startswith(f"|{n}<br>")) for n in ("02-15", "06-03", "06-04")] == [False, True, True]
    for on in (False, True):
        monkeypatch.setenv("DEXRAG_KEEP", "1" if on else "0")
        for number, kept in (("06-03", on), ("02-15", False)):
            got = mvp4.check({"text": f"參數 {number} 可以設定為 9。", "passage": 1, "quote": cell}, [mvp4.passage(chunk["chunk_id"], BY_ID)], route="fact")
            assert isinstance(got, tuple) is kept, (on, number, got)


# --- (d): an object only our reading has typed ---
@pytest.mark.parametrize("typed,asks", [("那要怎麼清掉", False), ("那 11003 要怎麼清掉", False)] + [(f"那{x}要怎麼清掉", True) for x in (
    "1003h", "0x1003", "1003", "1003 h", "1003hex", "1003的sub0", "１００３")])
def test_the_series_are_asked_for_only_over_an_object_the_customer_typed(keep, typed, asks):
    for on in (False, True):
        svc = keep(on)
        trace = goes_on(svc, (typed, {"question": "CANopen 的 1003h 要怎麼清掉"} | NO_NAME), first=f"CANopen 的{ITEM}", finds=(["canopen"], [GENERAL]))
        assert (trace["gate"] == "series_differs") is (asks or not on), (on, trace)
