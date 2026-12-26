"""DEXRAG_AGAIN (host run 6, sentences left out because a number is not in their quote), CPU: a stand-in says what the model
would; the check, the reply and the hand-over tables are the service's own."""
from __future__ import annotations

import json
import os

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import hr  # noqa: E402
import mvp4  # noqa: E402
from deploy.config import ENGINE_ENV_ABSENT, T48  # noqa: E402
from test_answer1 import CHUNKS, chunk, engine  # noqa: E402
from test_hranswer import ZH  # noqa: E402

Q = "M1 的 UART 收發兩條線在 CN6 的哪裡？"
IO = chunk("m1-ss", "| 27 | TXD |")
TX, RX = "| 27 | TXD | UART 信號 TX (連接 RX) |", "| 28 | RXD | UART 信號 RX (連接 TX) TTL 5V |"
BOTH = "M1 的 UART 在 CN6 的第 27 腳（TXD）和第 28 腳（RXD）。"
TX_ONLY, RX_ONLY = "CN6 的第 27 腳是 TXD。", "CN6 的第 28 腳是 RXD。"


def first(*claims, passage=1):
    return json.dumps({"status": "answer", "answer_type": "concise",
                       "claims": [{"text": t, "passage": passage, "quote": q} for t, q in claims]}, ensure_ascii=False)


def second(*sentences):
    return json.dumps({"sentences": [{"n": n, "text": t} for n, t in sentences]}, ensure_ascii=False)


def ask(said, again=None, passages=(IO,), question=Q):
    """(the reply of the fact route, the calls: messages and the keywords of each)."""
    calls, e = [], engine(list(passages), None)

    def call_llm(q, messages, **kw):
        calls.append((messages, kw))
        if len(calls) == 1:
            return said
        if isinstance(again, Exception):
            raise again
        return again
    e.call_llm = call_llm
    return e._ask_fact(question), calls


def same(a, b):
    drop = lambda r: {k: v for k, v in r.items() if k != "timings"} | {"trace": {k: v for k, v in r["trace"].items() if k != "again"}}  # noqa: E731
    return drop(a) == drop(b)


@pytest.fixture(autouse=True)
def on(monkeypatch):
    monkeypatch.setenv("DEXRAG_AGAIN", "1")
    monkeypatch.setenv("DEXRAG_HR", "1")


@pytest.fixture
def off_reply(monkeypatch):
    def reply(said, **kw):
        with monkeypatch.context() as m:
            m.delenv("DEXRAG_AGAIN")
            got, calls = ask(said, **kw)
        assert len(calls) == 1 and "again" not in got["trace"]
        return got
    return reply


def test_the_switch_is_registered_and_off():
    assert "DEXRAG_AGAIN" in ENGINE_ENV_ABSENT and T48["env"]["DEXRAG_AGAIN"] is None


def test_one_sentence_over_two_rows_becomes_one_for_each(off_reply):
    said = first((BOTH, TX), (BOTH, RX))
    assert off_reply(said)["status"] == "abstain"
    got, calls = ask(said, second((1, TX_ONLY), (2, RX_ONLY)))
    assert got["status"] == "answer" and [(c["text"], c["quote"]) for c in got["claims"]] == [(TX_ONLY, TX), (RX_ONLY, RX)]
    assert TX_ONLY in got["reply"] and mvp4.LEFT_OUT["zh"] in got["reply"]
    assert len(calls) == 2 and got["trace"]["llm_raw"] == said and len(got["trace"]["dropped"]) == 2
    note = got["trace"]["again"]
    assert note["asked"] == 2 and note["claims"] == [{"text": TX_ONLY, "passage": 1, "quote": TX}, {"text": RX_ONLY, "passage": 1, "quote": RX}]


def test_the_second_call_is_the_first_one_carried_on():
    said = first((BOTH, TX))
    _, ((before, _), (messages, kw)) = ask(said, second())
    assert messages[:2] == before and messages[2] == {"role": "assistant", "content": said} and len(messages) == 4
    assert BOTH in messages[3]["content"] and json.dumps(TX, ensure_ascii=False) in messages[3]["content"] and "{{" not in messages[3]["content"]
    assert kw["schema"] is mvp4.AGAIN_SCHEMA and set(mvp4.AGAIN_SCHEMA["properties"]["sentences"]["items"]["properties"]) == {"n", "text"}


def test_sentences_that_passed_stay_first_and_unchanged(off_reply):
    said = first((TX_ONLY, TX), (BOTH, RX))
    before, (got, _) = off_reply(said), ask(said, second((1, RX_ONLY)))
    assert got["claims"][:1] == before["claims"] and [c["text"] for c in got["claims"]] == [TX_ONLY, RX_ONLY]


@pytest.mark.parametrize("again", [
    second((1, BOTH)),  # the same sentence
    second((1, RX_ONLY)),  # true, but the row beside
    second((1, "CN6 的第 27 腳是 RXD。")),  # the number of the row with another row's name
    second((1, "CN3 的第 27 腳是 TXD。")),  # another connector
    second((1, "手冊沒有寫出 UART 的腳位。")),  # nothing printed
    second((1, "UART 信號 TX 要接 RX。")), second((2, TX_ONLY)), second((0, TX_ONLY)), second(), "not json", '{"claims": []}',
    '{"sentences": [{"n": "1", "text": "x"}]}', "null", TimeoutError(), ValueError()], ids=lambda x: str(x)[-28:])
def test_the_first_reply_stands_when_the_second_is_not_better(off_reply, again):
    for said in (first((BOTH, TX)), first(("CN6 的第 25 腳是 CANH。", "| 25 | CANH | CANBUS H |"), (BOTH, TX))):
        got, calls = ask(said, again)
        assert len(calls) == 2 and same(got, off_reply(said)) and got["trace"]["again"]["claims"] == []


def test_a_nearby_line_or_a_formula_does_not_carry_a_sentence():
    items = [{"text": BOTH, "passage": 1, "quote": TX}]
    assert mvp4.said_again(second((1, "CN6 的第 27 腳 × 2 = 54。")), items, Q, [IO]) == []
    near = {**IO, "text": IO["text"] + "\n第 27 腳 9 V"}
    text = "第 27 腳 9 V。"
    cl = {"text": text, "passage": 1, "quote": TX}
    assert not isinstance(mvp4.check(cl, [near], Q, route="fact"), str) and cl["quote_extra"]  # the first reply may
    assert mvp4.said_again(second((1, text)), items, Q, [near]) == []
    assert [c["text"] for c in mvp4.said_again(second((1, TX_ONLY), (1, "CN6 第 27 腳為 TXD。")), items, Q, [near])] == [TX_ONLY]  # one for each


@pytest.mark.parametrize("said", [
    first((TX_ONLY, TX)), first((TX_ONLY, "| 27 | TXDD |")), json.dumps({"status": "insufficient", "claims": [], "answer_type": "concise"}), "not json"],
    ids=["nothing left out", "quote not in passage", "insufficient", "no reply"])
def test_no_second_call_without_a_number_outside_its_quote(off_reply, said):
    got, calls = ask(said, second((1, TX_ONLY)))
    assert len(calls) == 1 and got["trace"].keys() == off_reply(said)["trace"].keys() and same(got, off_reply(said))


def test_no_second_call_beside_a_hand_over_table(off_reply):
    q, doc, _, text = ZH
    table = next(c for c in hr.load()["chunks"].values() if c["doc_id"] == doc and any(
        hr.bind(c, x, text) for x in c["text"].splitlines() if x.startswith("|")))
    row = next(x for x in table["text"].splitlines() if x.startswith("|") and hr.bind(table, x, text))
    said = first(("設定值為 98765。", row))
    got, calls = ask(said, second((1, "x")), passages=(CHUNKS[table["chunk_id"]],), question=q)
    assert got["trace"]["dropped"][0]["reason"].startswith("numbers not in quote")
    assert len(calls) == 1 and same(got, off_reply(said, passages=(CHUNKS[table["chunk_id"]],), question=q))


def test_the_hand_over_rule_reads_the_passage_of_a_new_sentence():
    got, _ = ask(first((BOTH, RX), passage=2), second((1, RX_ONLY)), passages=(IO, IO))
    seen = [claim for _, claim in hr.citations(got)]
    assert [c["text"] for c in seen] == [RX_ONLY]  # one passage, not both that print the row
