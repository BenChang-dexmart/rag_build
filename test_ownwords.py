"""DEXRAG_OWNWORDS (docs/briefs/2026-12-25/fix14c-spec.md, 丁), CPU, no model: the understanding step says which message of the customer the last one goes
on from; that message is searched with too, and the writing step is given it beside our reading. The service, the engine's fact route and the desk are
the real ones; the test says what the model writes and what the search with the customer's own words finds."""
from __future__ import annotations

import json
import os
import threading

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import mvp4  # noqa: E402
import retrieve  # noqa: E402
import scope  # noqa: E402
import turn  # noqa: E402
from demo import server  # noqa: E402
from deploy import release  # noqa: E402
from deploy.config import ENGINE_ENV_ABSENT, MAX_MODEL_LEN, T48, t48_conf  # noqa: E402
from test_answer1 import CHUNKS, RULE, canopen_chapter  # noqa: E402
from test_chatwrite import BY_ID, CHUNK, Engine as Writer, note, site  # noqa: E402, F401 — site is the fixture
from test_detail import Talk  # noqa: E402
from test_turn import C, ITEM, OTHER_ITEM, S, record  # noqa: E402

SAID = {"question": f"DEV 的{OTHER_ITEM}", "carries_on": {"message": 1, "words": ITEM}}
MORE = [c for c in BY_ID.values() if retrieve.doc_products().get(c["doc_id"]) == "dev" and c["n_chars"] > mvp4.SHORT and c is not CHUNK][:7]
FIRST = f"DEV 的{ITEM}"


@pytest.fixture
def own(site, monkeypatch):  # noqa: F811
    """make(...): a service with the switch on; `svc.engine.hits`: what the second search finds; `svc.engine.looked`: what it was given."""
    monkeypatch.setenv("DEXRAG_OWNWORDS", "1")
    monkeypatch.setattr(Writer, "own_passages", server.DemoEngine.own_passages, raising=False)

    def make(hits=(), **env):
        svc = site(**{"DEXRAG_OWNWORDS": "1"} | env)
        e = svc.engine
        e.rule, e.looked, e.hits = RULE, [], hits

        def _hits(text, products, k):
            e.looked.append((text, products))
            if isinstance(e.hits, Exception):
                raise e.hits
            return list(e.hits)
        e._hits = _hits
        return svc
    return make


def talk(svc, said=SAID, first=FIRST, then=f"那{OTHER_ITEM}呢"):
    t = Talk(svc)
    t.say(first)
    svc.engine.said = said
    return t.say(then)


def written(svc):
    return svc.engine.calls[-1][0][1]["content"]


# --- the switch ---
def test_the_switch_is_registered_and_off_and_needs_the_chat():
    assert "DEXRAG_OWNWORDS" in ENGINE_ENV_ABSENT and T48["env"]["DEXRAG_OWNWORDS"] is None
    assert turn.PROMPT_OWN.is_file() and any(turn.PROMPT_OWN.as_posix().endswith(f"{p}/{turn.PROMPT_OWN.name}") for p in release.T48_PROMPTS)
    on = {"DEXRAG_OWNWORDS": "1", "DEXRAG_DESK": "1"}
    for env in (on, on | {"DEXRAG_TURN": "1"}, on | {"DEXRAG_CHATWRITE": "1"}):
        with pytest.raises(SystemExit, match="OWNWORDS needs"):
            t48_conf({"t48": {"env": env}})
    assert t48_conf({"t48": {"env": on | {"DEXRAG_TURN": "1", "DEXRAG_CHATWRITE": "1"}}})


def test_off_nothing_of_it_is_asked_searched_or_written(own, monkeypatch):
    monkeypatch.delenv("DEXRAG_OWNWORDS")
    svc = own([(11.0, MORE[0])], DEXRAG_OWNWORDS=None)
    talk(svc)  # the stand-in says the field all the same
    messages, limit, _ = svc.engine.chats[-1]
    assert messages[0]["content"] == turn.PROMPT.read_text("utf-8") and "go on from" not in messages[1]["content"] and limit == turn.MAX_TOKENS
    assert not svc.engine.looked and turn.READING.format(SAID["question"]) in written(svc) and "carries_on" not in note(svc) and "ownwords" not in svc.records()[-1]["trace"]


def test_a_first_message_is_as_without_the_switch(own, monkeypatch):
    seen = []
    for on in (True, False):
        svc = own([(11.0, MORE[0])])
        if not on:
            monkeypatch.delenv("DEXRAG_OWNWORDS")
        Talk(svc).say(FIRST)
        seen.append((svc.engine.calls, svc.engine.requests, svc.engine.chats, svc.engine.looked))
    assert seen[0] == seen[1] and seen[0][3] == []


# --- 1: which message it goes on from ---
def test_the_choice_stands_before_the_question_and_only_the_customers_own_messages_can_be_chosen(monkeypatch):
    chat = turn.chat([record(FIRST, text="回覆的字"), record("對"), record("那重量呢")], None, None) | {"whole": {}}
    names = turn.named(chat["said"], "那高度呢", {})
    plain, form = turn.given(chat, "那高度呢", names), turn.shape(names)
    monkeypatch.setenv("DEXRAG_OWNWORDS", "1")
    system, user = turn.given(chat, "那高度呢", names)
    fields = turn.shape(names, [1, 2, 3])["properties"]
    assert list(fields) == [*list(form["properties"])[:-1], "carries_on", "question"] and turn.shape(names) == form
    assert fields["carries_on"]["properties"]["message"]["enum"] == [0, 1, 2, 3] and list(fields["carries_on"]["properties"]) == ["message", "words"]
    assert user["content"] == plain[1]["content"] + "\nMessages of the customer the LAST one may go on from: 1, 2, 3; 0: it is a new question."
    head, tail = plain[0]["content"].split('\n6. "question"')
    assert system["content"] == f'{head}\n{turn.PROMPT_OWN.read_text("utf-8").strip()}\n7. "question"{tail}' and '\n6. "carries_on"' in system["content"]
    # a message too old to be shown cannot be chosen, and without the chat for the writing step there is no such field
    old = {"rows": [[S, "x"], [C, "丙"], [S, "y"]], "said": [["甲"], ["乙"], ["丙"]], "whole": {}}
    assert turn._shown(old) == [3] and turn.given(old, "丁", names)[1]["content"].endswith("go on from: 3; 0: it is a new question.")
    assert turn.given({k: v for k, v in chat.items() if k != "whole"}, "那高度呢", names) == plain


@pytest.mark.parametrize("got,want", [
    ({"message": 1, "words": ITEM}, {"message": 1, "words": ITEM}), ({"message": 1, "words": " dev  的 "}, {"message": 1, "words": "dev 的"}),
    ({"message": 1, "words": "回覆的字"}, {"message": 1, "words": ""}), ({"message": 2, "words": ITEM}, {"message": 2, "words": ""}),  # our reply; another message
    ({"message": 0, "words": ITEM}, {}), ({"message": 3, "words": ""}, {}), ({"message": -1, "words": ""}, {}), ({"message": True, "words": ""}, {}),
    ({"message": "1", "words": ""}, {}), ({"message": 1, "words": None}, {"message": 1, "words": ""}), ({}, {}), (None, {}), ([], {}), ("1", {})], ids=str)
def test_the_copied_words_count_only_when_they_stand_in_that_message(got, want):
    assert turn._carried(got, turn.chat([record(FIRST, text="回覆的字"), record("好的")], None, None)) == want


def test_words_that_are_not_there_cost_no_second_call_and_the_question_is_used(own):
    svc = own()
    talk(svc, SAID | {"carries_on": {"message": 1, "words": "合成答案"}})
    assert len(svc.engine.chats) == 1 and svc.engine.chats[0][1] == turn.MAX_TOKENS + turn.OWN_TOKENS
    assert note(svc)["used"] and note(svc)["carries_on"] == {"message": 1, "words": ""} and svc.engine.searched[-1] == SAID["question"]
    assert f"message of the customer: {FIRST}\nAnswer" in written(svc)


def test_a_message_it_calls_new_goes_on_from_none(own):
    seen = []
    for carries in (SAID["carries_on"], {"message": 0, "words": ""}):
        svc = own([(11.0, MORE[0])])
        talk(svc, SAID | {"other": "new", "carries_on": carries})
        assert note(svc)["used"] and note(svc)["other"] == "new" and "carries_on" not in note(svc)
        seen.append((written(svc), svc.engine.searched, svc.engine.looked, svc.records()[-1]["trace"]["chunk_ids"]))
    assert seen[0] == seen[1] and turn.READING.format(SAID["question"]) in seen[0][0] and seen[0][2] == []


# --- 2: the second search ---
def test_the_customers_own_words_are_searched_with_and_what_they_find_stands_behind(own):
    hits = [(11.0, CHUNK), (10.9, MORE[0]), (10.5, MORE[1]), (9.9, MORE[2])]
    svc = own(hits)
    talk(svc)
    assert svc.engine.searched[-1] == SAID["question"] and svc.engine.looked == [(f"{FIRST} 那{OTHER_ITEM}呢", server.question_search_route(["dev"], SAID["question"]))]
    trace = svc.records()[-1]["trace"]
    assert trace["chunk_ids"] == [CHUNK["chunk_id"], MORE[0]["chunk_id"], MORE[1]["chunk_id"]]  # the first ones keep their places; the last is too far behind
    assert trace["ownwords"]["added"] == trace["chunk_ids"][1:] and trace["ownwords"]["best"] == 11.0 and trace["ownwords"]["found"][-1] == [MORE[2]["chunk_id"], 9.9]
    assert written(svc).index("[1] ") < written(svc).index("[2] ") < written(svc).index("[3] ") and "\n[4] " not in written(svc)


@pytest.mark.parametrize("scores,added", [([12, 12, 12, 12, 12, 12], 4), ([12, 11.2, 10.9], 2), ([7.9, 7.8], 0), ([8.3, 7.9], 1), ([], 0)])
def test_at_most_four_and_none_that_is_weak(own, scores, added):
    svc = own([(s, c) for s, c in zip(scores, MORE)])
    talk(svc)
    assert svc.records()[-1]["trace"]["chunk_ids"] == [c["chunk_id"] for c in (CHUNK, *MORE[:added])]


def test_no_second_search_for_a_new_question_or_a_reading_that_is_not_used(own):
    for said in (SAID | {"carries_on": {"message": 0, "words": ""}}, SAID | {"other": "new"}, SAID | {"question": f"BVP 的{OTHER_ITEM}"}, TimeoutError()):
        svc = own([(11.0, MORE[0])])
        talk(svc, said)
        assert not svc.engine.looked and svc.records()[-1]["trace"]["chunk_ids"] == [CHUNK["chunk_id"]] and "It goes on from" not in written(svc)


def test_when_the_second_search_fails_the_first_one_stands(own):
    svc = own(RuntimeError("x"))
    body = talk(svc)
    trace = svc.records()[-1]["trace"]
    assert body["desk"] == "answer" and trace["chunk_ids"] == [CHUNK["chunk_id"]] and trace["ownwords"]["error"] == "RuntimeError"


def test_the_products_searched_with_are_those_of_the_question():
    def words(first, latest, question):
        return turn.Talk({"before": [[first, "覆"]], "latest": latest}, {"carries_on": {"message": 1, "words": ""}}, question).own_words(question)
    assert words("EV 跟 DEV 的高度", "那 BVP 呢", "BVP 的高度") == "跟 的高度 那 BVP 呢"
    assert words("EV 跟 DEV 的高度", "那 BVP 呢", "EV、DEV、BVP 的高度比較") == "EV 跟 DEV 的高度 那 BVP 呢"
    assert words("高度是多少", "寬度呢", "DEV 的寬度") == "DEV 高度是多少 寬度呢"  # the model it has chosen, which neither message names
    assert words("OMS2E 的高度", "OMS2C 呢", "OMS2C 的高度") == "的高度 OMS2C 呢"


def test_the_second_search_has_the_product_scope_of_the_first():
    """The two run on one engine: the same manuals, and no chapter of another product."""
    e = server.DemoEngine.__new__(server.DemoEngine)
    e.lock, e.rule, e.forced, e.by_id = threading.RLock(), RULE, [None], CHUNKS
    e.dense, e.colb, e.colb_vecs, e.stored_colb = type("D", (), {"store": {}})(), type("C", (), {"scores": {}})(), None, {}
    e.enc, e.dk, seen = (lambda q: ([0.0], None)), [], []
    other, mine = canopen_chapter("BVP"), next(c for c in CHUNKS.values() if c["doc_id"] == "dev-um-zh" and c["n_chars"] > mvp4.SHORT)
    e.ix = type("I", (), {"search": staticmethod(lambda q, k: seen.append((q, list(e.forced[0]), k)) or [(12.0, other), (11.5, mine)])})()
    question = "DEV 的 heartbeat 物件"
    route, _, first = e.retrieve_chunks(question)
    got, trace = e.own_passages(question, "heartbeat 那 DEV 呢", route, [])
    assert [q[1:] for q in seen] == [seen[0][1:]] * 2 and seen[1][0] == "heartbeat 那 DEV 呢" and e.forced == [None]
    assert [p["chunk_id"] for p in got] == [mine["chunk_id"]] and trace["best"] == 11.5  # nor does the other product's passage set the line
    assert not any("series:BVP" in scope.passage_scope(p) for p in first + got)
    assert e.own_passages(question, "heartbeat 那 DEV 呢", route, first)[0] == []  # in hand already
    e.own_passages("heartbeat 物件", "heartbeat 呢", ["canopen"], [])  # a scope the program chose: its families as they are
    assert seen[-1][1:] == (["canopen"], 10)


def test_a_short_heading_brings_the_table_behind_it_as_in_the_first_search():
    short = next(c for c in CHUNKS.values() if "+" in mvp4.widen([c["chunk_id"]], CHUNKS)[0] and retrieve.doc_products().get(c["doc_id"]) == "dev")
    e = server.DemoEngine.__new__(server.DemoEngine)
    e.rule, e.by_id, e._hits = RULE, CHUNKS, lambda *a: [(11.0, short)]
    both = mvp4.passage(mvp4.widen([short["chunk_id"]], CHUNKS)[0], CHUNKS)
    table = CHUNKS[mvp4.widen([short["chunk_id"]], CHUNKS)[0].split("+")[1]]
    for have, want in (([], [both]), ([table, {"chunk_id": "L1", "text": "| 1 |"}], [short]), ([both], [])):
        assert e.own_passages("DEV 的重量", "DEV 重量", ["dev"], have)[0] == want
    e._hits = lambda *a: [(11.0, table)]
    assert e.own_passages("DEV 的重量", "DEV 重量", ["dev"], [both])[0] == []  # the table is in hand under the id of its heading


# --- 3: the writing step ---
def test_the_writing_step_and_the_second_look_have_the_customers_message_beside_our_reading(own, monkeypatch):
    monkeypatch.setenv("DEXRAG_LOOKAGAIN", "1")
    svc = own([(11.0, MORE[0])])
    svc.engine.written = json.dumps({"status": "insufficient", "claims": [], "answer_type": "concise"})
    looks, call = [], svc.engine.call_llm
    svc.engine.call_llm = lambda q, messages, schema=None, **k: looks.append(messages) or "{}" if "lines" in ((schema or {}).get("properties") or {}) else call(q, messages, schema, **k)
    talk(svc)
    ours = turn.READING_OWN.format(SAID["question"], FIRST, f"\nWhat is asked there, and here again: {ITEM}")
    assert len(looks) == 2 and all(f"message):\n那{OTHER_ITEM}呢\n\n{ours}\n\n" in text and MORE[0]["text"][:40] in text for text in (written(svc), looks[-1][1]["content"]))
    assert "It goes on from" not in svc.engine.requests[-1][0][1]["content"]  # the controller reads the chat as before


def test_a_passage_that_would_take_room_from_the_chat_or_the_reply_is_left_out(own):
    big, small = dict(MORE[0], text="長" * 30000), MORE[1]
    svc = own([(11.0, big), (10.9, small)])
    svc.engine.by_id = BY_ID | {big["chunk_id"]: big}
    talk(svc)
    trace, (messages, limit) = svc.records()[-1]["trace"], svc.engine.calls[-1]
    assert trace["ownwords"]["added"] == [small["chunk_id"]] and trace["chunk_ids"] == [CHUNK["chunk_id"], small["chunk_id"]]
    assert trace["turn"]["left_out"] == {"replies": 0, "messages": 0} and limit == mvp4.MAX_TOKENS
    assert sum(turn.tokens(m["content"]) for m in messages) + limit <= MAX_MODEL_LEN
