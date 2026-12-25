"""DEXRAG_LOOKAGAIN (look_again.py), CPU: a stand-in says what the model would; the fact route, the checks, the hand-over tables and the
worker's pipeline are the service's own."""
from __future__ import annotations

import json
import os
import time
from unittest import mock

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import hr  # noqa: E402
import look_again  # noqa: E402
import mvp4  # noqa: E402
import turn  # noqa: E402
from deploy import release, worker  # noqa: E402
from deploy.config import ENGINE_ENV_ABSENT, MAX_MODEL_LEN, T48  # noqa: E402
from test_answer1 import chunk, engine  # noqa: E402

Q = "M1 的 UART 收發兩條線在 CN6 的哪裡？"
IO = chunk("m1-ss", "| 27 | TXD |")
TX, RX = "| 27 | TXD | UART 信號 TX (連接 RX) |", "| 28 | RXD | UART 信號 RX (連接 TX) TTL 5V |"
TX_ONLY, RX_ONLY = "CN6 的第 27 腳是 TXD。", "CN6 的第 28 腳是 RXD。"
NOTHING = json.dumps({"status": "insufficient", "claims": [], "answer_type": "concise"})


def second(*claims, lines=(TX, RX), status="answer", passage=1, **more):
    return json.dumps({"lines": [{"passage": 1, "line": x} for x in lines], "claims": [{"passage": passage, "quote": q, "text": t} for t, q in claims],
                       **more, "status": status}, ensure_ascii=False)


def ask(said, again=None, passages=(IO,), question=Q, chat=None):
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
    return e._ask_fact(question, chat=chat), calls


def bare(r):
    return {k: v for k, v in r.items() if k != "timings"} | {"trace": {k: v for k, v in r["trace"].items() if k != "lookagain"}}


@pytest.fixture(autouse=True)
def on(monkeypatch):
    monkeypatch.setenv("DEXRAG_LOOKAGAIN", "1")
    monkeypatch.setenv("DEXRAG_HR", "1")
    for k in ("DEXRAG_COMPLETE", "DEXRAG_AGAIN"):
        monkeypatch.delenv(k, raising=False)
    token = look_again.DEADLINE.set(None)
    yield
    look_again.DEADLINE.reset(token)


def off(said, **kw):
    with mock.patch.dict(os.environ):
        del os.environ["DEXRAG_LOOKAGAIN"]
        got, calls = ask(said, **kw)
    assert len(calls) == 1 and "lookagain" not in got["trace"]
    return got


def test_the_switch_is_registered_and_off_and_the_file_is_released():
    assert "DEXRAG_LOOKAGAIN" in ENGINE_ENV_ABSENT and T48["env"]["DEXRAG_LOOKAGAIN"] is None and "look_again.py" in release.T48_CODE


def test_an_answer_of_the_second_reply_stands_and_the_hand_over_rule_finds_its_passage():
    said = second((TX_ONLY, TX), (RX_ONLY, RX))
    got, calls = ask(NOTHING, said, passages=(IO, IO))
    assert got["status"] == "answer" and [c["text"] for c in got["claims"]] == [TX_ONLY, RX_ONLY] and len(calls) == 2
    trace = got["trace"]
    assert trace["llm_raw"] == trace["lookagain"]["raw"] == said and trace["lookagain"]["first"] == NOTHING and trace["lookagain"]["used"] and trace["lookagain"]["s"] >= 0
    assert [p["chunk_id"] for p, _ in hr.citations(got | {"trace": trace | {"chunk_ids": [IO["chunk_id"]] * 2}})] == [IO["chunk_id"]] * 2  # one each


def test_the_second_request_has_the_passages_first_and_says_the_status_last():
    _, ((first, _), (messages, kw)) = ask(NOTHING, second())
    assert "{{" not in messages[0]["content"] and "Traditional Chinese" in messages[0]["content"]
    said = messages[1]["content"]
    assert said.startswith("Evidence passages:\n[1] ") and said.endswith(f"Question:\n{Q}\n")
    assert said.removeprefix("Evidence passages:\n").split("\n\nQuestion:\n")[0] == first[1]["content"].split("Evidence passages:\n")[1].rstrip("\n")
    assert list(kw["schema"]["properties"]) == kw["schema"]["required"] == ["lines", "claims", "status"]
    assert kw["schema"]["properties"]["lines"]["maxItems"] == 6 and list(kw["schema"]["properties"]["claims"]["items"]["properties"]) == ["passage", "quote", "text"]
    assert kw["max_tokens"] == mvp4.MAX_TOKENS and kw["timeout"] == look_again.TIMEOUT_S


@pytest.mark.parametrize("again", [
    second(status="insufficient", lines=()), second((TX_ONLY, TX), status="insufficient"),
    second(("CN6 的第 72 腳是 TXD。", TX)),  # the number check of the first reply
    second((TX_ONLY, "| 27 | TXDD |"), lines=("| 27 | TXDD |",)),  # not in the passage
    second((TX_ONLY, TX), lines=(RX,)), second((TX_ONLY, TX), lines=()), second((TX_ONLY, TX), passage=2),  # not a line it has listed
    "not json", "{}", "null", None, TimeoutError(), OSError(), ValueError()], ids=lambda x: str(x)[:20])
def test_the_first_reply_stands_when_no_sentence_is_left(again):
    got, calls = ask(NOTHING, again)
    assert len(calls) == 2 and bare(got) == bare(off(NOTHING)) and got["trace"]["llm_raw"] == NOTHING and not got["trace"]["lookagain"]["used"]


def test_a_sentence_outside_its_lines_is_left_out_and_the_trace_can_be_read_again():
    got, _ = ask(NOTHING, second((TX_ONLY, TX), (RX_ONLY, RX), lines=(TX,)))
    assert [c["text"] for c in got["claims"]] == [TX_ONLY] and got["trace"]["lookagain"]["not in its lines"] == 1
    again = mvp4.answer({"id": "x", "question": Q}, {"text": got["trace"]["llm_raw"]}, [IO])
    assert again["reply"] == got["reply"].replace(IO["doc_id"], mvp4.titles()[IO["doc_id"]]) or [c["text"] for c in again["claims"]] == [TX_ONLY]


@pytest.mark.parametrize("said", [json.dumps({"status": "answer", "answer_type": "concise", "claims": [{"text": t, "passage": 1, "quote": TX}]}) for t in (TX_ONLY, "CN6 的第 72 腳是 TXD。")]
                         + ["not json", "[]"], ids=["answered", "left out by the check", "no reply", "another form"])
def test_no_second_call_unless_the_first_says_insufficient(said):
    got, calls = ask(said, second((TX_ONLY, TX)))
    assert len(calls) == 1 and got["trace"].keys() == off(said)["trace"].keys() and bare(got) == bare(off(said))


def test_not_without_passages_and_not_for_every_series():
    e = engine([], None)
    e.call_llm = mock.Mock(return_value=NOTHING)
    e._ask_fact(Q)
    assert e.call_llm.call_count <= 1
    import infer_scope
    e = engine([IO], None)
    e.call_llm = mock.Mock(return_value=NOTHING)
    with mock.patch.object(infer_scope, "infer", return_value={"scope": None, "gate": next(iter(infer_scope.S1_GATES)), "searched": [], "families": [], "passages": []}), \
            mock.patch.object(infer_scope, "s1_passages", return_value=([IO], [])), mock.patch.object(infer_scope, "one_series", return_value=None):
        got = e._ask_fact("兩條線接在哪裡？")
    assert "s1" in got["trace"] and e.call_llm.call_count == 1 and "lookagain" not in got["trace"]


@pytest.mark.parametrize("left,calls,timeout", [(500, 2, look_again.TIMEOUT_S), (look_again.AFTER_S + 40, 2, 40), (look_again.AFTER_S + look_again.LEAST_S - 2, 1, None), (-5, 1, None)])
def test_no_call_that_would_pass_the_budget_of_the_request(left, calls, timeout):
    look_again.DEADLINE.set(time.time() + left)
    got, made = ask(NOTHING, second((TX_ONLY, TX)))
    assert len(made) == calls and (got["status"] == "answer") is (calls == 2)
    assert abs(made[1][1]["timeout"] - timeout) < 2 if timeout else got["trace"]["lookagain"] == {"used": False, "why": "no time left"} and bare(got) == bare(off(NOTHING))


def test_the_worker_hands_on_the_deadline():
    seen, e = [], mock.Mock(llm_model="m")
    e.ask = lambda q, mode: seen.append(look_again.DEADLINE.get()) or {"reply": "x"}
    pipe = worker.T48Pipeline(e, resolve=lambda q, s, _: q)
    for deadline in (time.time() + 99, None):
        pipe.run_request({"question": "題", "deadline": deadline})
        assert seen[-1] == deadline


def test_a_further_message_is_looked_at_again_with_the_whole_chat():
    chat = turn.Talk({"before": [["M1 的電壓", "合成回覆"]], "latest": "那 UART 呢"}, {})
    got, ((first, _), (messages, kw)) = ask(NOTHING, second((TX_ONLY, TX)), chat=chat)
    said = messages[1]["content"]
    assert said.index("[1] ") < said.index("Chat so far:\n\nCustomer:\nM1 的電壓\n\nService:\n合成回覆") < said.index("message):\n那 UART 呢\n\nWork out from the chat")
    assert got["status"] == "answer" and chat.note["left_out"] == {"replies": 0, "messages": 0} and list(kw["schema"]["properties"]) == ["lines", "claims", "status"]


def test_the_longest_request_fits_the_window():
    """The first one does with MAX_TOKENS beside it; this one may not be longer than the room that is left."""
    first, again = (sum(turn.tokens(m["content"]) for m in f(Q, [IO])) for f in (mvp4.messages, look_again.messages))
    assert again <= first + 100
    long = IO | {"text": IO["text"] + "手" * 40000}
    got, calls = ask(NOTHING, second(), passages=(long,))
    assert len(calls) == 1 and got["trace"]["lookagain"]["why"] == "too long"
    call = look_again.request(Q, [IO | {"text": "手" * 21000}])
    assert sum(turn.tokens(m["content"]) for m in call["messages"]) + call["max_tokens"] <= MAX_MODEL_LEN
