"""DEXRAG_COMPLETE (docs/briefs/2026-12-25/fix14-spec.md, 丙), CPU, no model: what the program adds to a sentence is printed in the row the
sentence quotes, and whether a value is the one given earlier in the chat is said by the program after it has compared the two."""
from __future__ import annotations

import json
import os
import re

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import asked  # noqa: E402
import hr  # noqa: E402
import mvp4 as M  # noqa: E402
import turn  # noqa: E402
from deploy.config import ENGINE_ENV_ABSENT, T48  # noqa: E402
from test_answer1 import CHUNKS, engine  # noqa: E402
from test_chatwrite import site  # noqa: E402, F401 — fixture
from test_detail import Talk  # noqa: E402


def row(doc, start):
    """(a passage of the manual with a row that starts so, the row)."""
    for c in CHUNKS.values():
        if c["doc_id"] == doc and (line := next((x for x in c["text"].split("\n") if x.startswith(start)), None)):
            return c, line
    raise LookupError(doc, start)


def say(question, *said, q=None, **more):
    """mvp4.answer over (sentence, (passage, row)) pairs."""
    chunks = [p for _, (p, _) in said]
    out = {"status": "answer", "claims": [{"passage": i, "quote": line, "text": t} for i, (t, (_, line)) in enumerate(said, 1)], "answer_type": "concise"} | more
    return M.answer({"id": "x", "question": question} | (q or {}), {"text": json.dumps(out)}, chunks)


def texts(got):
    return [c["text"] for c in got["claims"]]


@pytest.fixture(autouse=True)
def on(monkeypatch):
    monkeypatch.setenv("DEXRAG_COMPLETE", "1")


RGN = "bvp-com-zh", "| 05-22 |"
BVP_ROW = "bvp-com-zh", "| 05-10 |"


def test_the_switch_is_registered_and_off(monkeypatch):
    assert "DEXRAG_COMPLETE" in ENGINE_ENV_ABSENT and T48["env"]["DEXRAG_COMPLETE"] is None
    monkeypatch.delenv("DEXRAG_COMPLETE")
    got = say("BVP 05-22 預設多少", ("參數 05-22 的預設值為 2000。", row(*RGN)))
    assert texts(got) == ["參數 05-22 的預設值為 2000。"] and "completed" not in got and "plain" not in got["claims"][0]


# --- the name of the row ---
def test_the_name_of_the_row_is_put_beside_its_number_once():
    r = row(*BVP_ROW)
    name = M.row_cell(r[1].split("|")[2])
    got = say("BVP 05-10 預設多少", ("BVP 參數 05-10 的模式為 S/D/P。", r), ("05-10 的生效為 C。", r))
    assert texts(got) == [f"BVP 參數 05-10（{name}）的模式為 S/D/P。", "05-10 的生效為 C。"] and got["reply"].count(name) == 1
    assert got["completed"] == {texts(got)[0]: "BVP 參數 05-10 的模式為 S/D/P。"}


@pytest.mark.parametrize("doc,start,question,text", [
    (*BVP_ROW, "BVP 05-10 預設多少", "05-10 {name}的生效為 C。"),  # the sentence has it
    (*BVP_ROW, "BVP 過電壓預設多少", "生效方式為 C。"),  # no number to put it beside
    (*BVP_ROW, "BVP 過電壓預設多少", "參數 05-10（合成名）的生效為 C。"), (*BVP_ROW, "BVP 過電壓預設多少", "合成名（05-10）的生效為 C。"),  # it has a name of the model's
    (*BVP_ROW, "BVP 過電壓預設多少", "05-10 參數「合成名」的生效為 C。"), (*BVP_ROW, "BVP 過電壓預設多少", "合成名 05-10 合成名的生效為 C。"),
    (*BVP_ROW, "BVP 05-10 預設多少", "05-11 的生效為 C。"),  # another parameter than the row's
    (*BVP_ROW, "What is the default of 05-10?", "05-10 takes effect in mode C."),  # a Chinese name in an English reply
    ("bvp-com-zh", "| 04-01 ~", "BVP 04-01 預設多少", "04-01 的生效為 A。")], ids=["said", "no number", "in brackets", "before", "quoted", "behind", "another number", "another language", "several parameters"])
def test_no_name_is_added(doc, start, question, text):
    r = row(doc, start)
    text = text.format(name=M.row_cell(r[1].split("|")[2]))
    got = say(question, (text, r))
    assert not got["claims"] or texts(got) == [text]
    assert M.own_name({"quote": row(doc, start)[1]}, row(doc, start)[0]) is None or start != "| 04-01 ~"


def test_a_reserved_parameter_and_a_table_without_a_name_column_give_none():
    names = {}
    for c in CHUNKS.values():
        for line in c["text"].split("\n"):
            if re.match(r"\| \d\d-\d\d[ <|]", line) and (got := M.own_name({"quote": line}, c)):
                assert got[0] in line and got[1].replace(" ", "") in M.row_cell(line).replace(" ", "") and not re.search("保留|reserved", got[1], re.I)
                names[c["doc_id"], got[0]] = got[1]
    assert len(names) > 300 and ("lc1-com", "02-11") in names


# --- the unit in the description ---
def test_a_unit_said_with_the_set_number_is_the_unit_of_the_row():
    got = say("BVP 05-22 預設多少", ("參數 05-22（回生放電保護）的預設值為 2000。", row(*RGN)))
    assert texts(got) == ["參數 05-22（回生放電保護）的預設值為 2000（手冊同一列印的單位：ms）。"]


@pytest.mark.parametrize("cell,unit", [
    ("0: off<br>1,000 = 超過 1,000ms 後報警", "ms"), ("500 = stops after 500 ms", "ms"), ("1000 = 1 000 A 之後", None), ("1=1ms", None), ("0 = 1.75ms", None),
    ("21 = 1 ~ 15,000 ms", None), ("9 = ASYNC 10ms", None), ("10 = ASYNC 10ms / 5 V", None), ("1 = 堵轉 1 ms", None), ("100 = 200 ~ 100ms", None), ("100 = 200 r/min, 100 ms", None)])
def test_only_the_same_number_twice_and_one_unit(cell, unit):
    assert M.told_units(("05-99", "名", cell, "7", "C")) == ([(2, unit)] if unit else [])


def test_a_stored_value_that_is_a_code_of_the_list_has_no_unit():
    assert M.printed_unit(("05-99", "名", "0: 無效<br>1,000 = 失去連線 1,000ms 後啟動", "0", "C")) is None


# --- same or different ---
CHAT = "DEV 的上限\n\nDEV 的工作電壓上限為 58 VDC，速度為 4000 r/min，接 CN5。"


@pytest.mark.parametrize("earlier,found,said,want", [
    ("58 VDC", "different", ["上限為 72 V。"], "不一樣"), ("58 VDC", "same", ["上限為 58 V。"], "一樣"), ("58VDC", "different", ["K 型為 38 V。", "N 型為 62 V。"], "不一樣"),
    ("4000 r/min", "different", ["轉速為 3000 rpm。"], "不一樣"), ("4000 r/min", "same", ["轉速為 4,000 rpm。"], "一樣"), ("CN5", "different", ["接在 CN7。"], "不一樣"),
    ("58 VDC", "same", ["上限為 72 V。"], None), ("58 VDC", "different", ["上限為 58 V。"], None),  # the values say otherwise
    ("58 VDC", "same", ["K 型為 38 V。", "N 型為 58 V。"], None), ("58 VDC", "different", ["K 型為 38 V。", "N 型為 58 V。"], None),  # one of two
    ("58 VDC", "different", ["電流為 7 A。"], None), ("4000 r/min", "different", ["時間為 20 ms。"], None),  # not of one kind
    ("60 VDC", "different", ["上限為 72 V。"], None), ("8 VDC", "different", ["上限為 72 V。"], None), ("上限", "different", ["上限為 72 V。"], None), ("", "different", ["上限為 72 V。"], None),  # not in the chat, no value
    ("58 VDC", "none", ["上限為 72 V。"], None)])
def test_same_or_different_is_said_only_when_the_values_agree_with_it(earlier, found, said, want):
    line = M.compared({"compared": {"earlier": earlier, "is": found}}, [{"text": t} for t in said], CHAT, "zh")
    assert line == (f"和前面說的 {earlier} {want}。" if want else "")


@pytest.mark.parametrize("earlier,said,want", [
    ("48 VDC", "電源輸入範圍為 24 ~ 60 VDC。", False), ("48 VDC", "可接 24 VDC 至 60 VDC。", False), ("48 VDC", "The supply is 24 to 60 VDC.", False), ("48 VDC", "It is between 24 and 60 VDC.", False),
    ("48 VDC", "須為 24 V 以上、60 V 以下。", False), ("48 VDC", "最低 24 VDC，最高為 60 VDC。", False), ("60 VDC", "範圍為 24–60 VDC。", False), ("5 V", "輸入為 ±10 V。", False), ("10 ℃", "溫度為 -20 ~ -5 ℃。", False), ("1500", "範圍為 1 ~ 15,000 ms。", False),
    ("72 VDC", "電源輸入範圍為 24 ~ 60 VDC。", True), ("12 ~ 70 VDC", "電源輸入範圍為 24 ~ 60 VDC。", True), ("48 VDC", "24 V 機種為 38 VDC，60 V 機種為 62 VDC。", True), ("48 VDC", "上限為 60 VDC（10 ~ 90 %RH）。", True), ("24 V", "電壓為 12 V ±10 %。", True), ("4 V", "參數 03-05 為 60 V。", True)])
def test_a_value_inside_the_range_of_the_answer_is_not_called_another_one(earlier, said, want):
    line = M.compared({"compared": {"earlier": earlier, "is": "different"}}, [{"text": said}], f"前面的值為 {earlier}。", "zh")
    assert line == (f"和前面說的 {earlier} 不一樣。" if want else "")


def test_a_value_only_the_customer_gave_is_not_compared_with(site, monkeypatch):  # noqa: F811
    """48 V of the customer's own supply beside a limit of 60 V: not the same, and no trouble."""
    monkeypatch.setenv("DEXRAG_COMPLETE", "1")
    seen, real = [], M.answer
    monkeypatch.setattr(M, "answer", lambda q, *a, **k: seen.append(q.get("chat")) or real(q, *a, **k))
    svc = site(DEXRAG_COMPLETE="1")
    t = Talk(svc)
    shown = t.say("我的電源是 48 VDC，DEV 的繞線溫度上限")["text"]
    svc.engine.said = {"question": "DEV 的外殼材質"}
    t.say("那外殼材質呢")
    assert seen[-1] == shown and "48 VDC" not in shown


def test_the_line_opens_the_first_sentence_and_needs_a_chat():
    r = row(*RGN)
    text = "05-22（回生放電保護）的預設值為 2000。"
    for more, first in (({"q": {"chat": "前面是 1500。"}}, "和前面說的 1500 不一樣。"), ({}, "")):
        got = say("BVP 05-22 預設多少", (text, r), compared={"earlier": "1500", "is": "different"}, **more)
        assert texts(got) == [first + text[:-1] + "（手冊同一列印的單位：ms）。"] and got["reply"].startswith(texts(got)[0])
    for odd in (None, 5, {}, {"earlier": None, "is": "same"}, {"earlier": "1500", "is": 3}):
        assert not texts(say("BVP 05-22", (text, r), q={"chat": "1500"}, compared=odd))[0].startswith("和")


# --- what reads the sentences ---
def test_the_notices_and_the_hand_over_rule_read_the_models_own_words(monkeypatch):
    r = row(*BVP_ROW)
    own = "BVP 參數 05-10 的模式為 S/D/P。"
    seen = []
    monkeypatch.setattr(M, "notes", lambda lg, cl, *a, **k: seen.append(cl["text"]) or [])
    got = say("BVP 05-10", (own, r))
    assert texts(got) != [own] and set(seen) == {own}
    monkeypatch.undo()
    monkeypatch.setenv("DEXRAG_COMPLETE", "1")
    e = engine([r[0], r[0]], None)
    e.call_llm = lambda q, messages, **k: json.dumps({"status": "answer", "claims": [{"text": own, "passage": 2, "quote": r[1]}], "answer_type": "concise"})
    out = e._ask_fact("BVP 的 05-10 是什麼模式")
    assert out["trace"]["completed"] == {out["claims"][0]["text"]: own}
    assert len(list(hr.citations(out | {"trace": out["trace"] | {"chunk_ids": [r[0]["chunk_id"]] * 2}}))) == 1  # the passage the model named, not both


# --- the form of an answer from a chat ---
def test_the_sentence_is_written_last_and_the_rules_are_those_of_the_other_prompt():
    claims = M.CHAT_SCHEMA["properties"]["claims"]
    assert list(claims["items"]["properties"]) == claims["items"]["required"] == ["passage", "quote", "column", "text"] and claims["maxItems"] == M.SCHEMA["properties"]["claims"]["maxItems"]
    rules = [(M.PROMPTS / f"{n}.txt").read_text("utf-8").split("\nRules:\n")[1] for n in ("claims_system", "claims_system_chat")]
    assert rules[0] == rules[1]


def test_only_an_answer_from_a_chat_is_asked_for_in_that_form(site, monkeypatch):  # noqa: F811
    seen = []
    for complete in ("1", None):
        svc = site(DEXRAG_COMPLETE=complete)
        calls, real = [], svc.engine.call_llm

        def call_llm(question, messages, schema=None, max_tokens=None, timeout=180):
            form = (schema or {}).get("properties", {}).get("claims")
            if form and "message_is" not in schema["properties"]:
                calls.append((messages, schema))
                return svc.engine.written
            if schema is None:
                calls.append((messages, None))
            return real(question, messages, schema, max_tokens, timeout)
        svc.engine.call_llm = call_llm
        monkeypatch.setenv("DEXRAG_COMPLETE", complete or "0")
        t = Talk(svc)
        t.say("DEV 的繞線溫度上限")
        svc.engine.said = {"question": "DEV 的外殼材質"}
        t.say("那外殼材質呢")
        seen.append(calls)
    (first, second), (first_off, second_off) = seen
    assert first == first_off and first[1] is None and second_off[1] is None and second[1] is M.CHAT_SCHEMA
    assert "- Give a value as the manual prints it" in second[0][1]["content"] and "- Give a value" not in second_off[0][1]["content"]
    assert '"column"' in second[0][0]["content"] and '"column"' not in second_off[0][0]["content"]


# --- a comparison another product is brought into ---
@pytest.mark.parametrize("complete", ["1", "0"])
def test_a_comparison_is_not_lost_when_another_product_comes_in(site, monkeypatch, complete):  # noqa: F811
    monkeypatch.setenv("DEXRAG_COMPLETE", complete)
    before, alone, whole = "EV 和 LC1 的外殼材質差在哪", "BVP 的外殼材質是什麼", "EV、LC1 和 BVP 的外殼材質差在哪"
    rules = asked.follow_up("那 BVP 呢", before)
    for said, want in (([{"question": alone}, {"question": whole}], whole), ([{"question": alone}] * 2, rules)):
        svc = site()
        t = Talk(svc)
        t.say(before)
        svc.engine.said = list(said) if complete == "1" else said[0]
        t.say("那 BVP 呢")
        note = svc.records()[-1]["trace"]["turn"]
        assert svc.engine.searched[-1] == (want if complete == "1" else alone) and ("first" in note) is (complete == "1")
    svc = site()
    t = Talk(svc)
    t.say(before)
    for typed, question in (("那 BVP 的重量呢", "BVP 的重量"), ("那 EV 呢", "EV 的外殼材質是什麼")):  # its own item; one of those compared
        svc.engine.said = {"question": question}
        t.say(typed)
        assert svc.engine.searched[-1] == question and "first" not in svc.records()[-1]["trace"]["turn"]
        svc.engine.said = {"question": before}
        t.say(before)
