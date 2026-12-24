"""DEXRAG_HRANSWER (docs/briefs/2026-12-24/answer-when-in-manual.md), CPU, no model: a checked answer on a DIP-switch, PDO-mapping or
note table stands, with the manual's table under it; without a checked answer the table is shown as what the manual prints. The rows are the
manuals' own; the fact route and the controller are test_detail's fakes, the rest is the service: /api/ask, the worker, the flow, the desk."""
from __future__ import annotations

import json
import os
import re
from types import SimpleNamespace

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import desk  # noqa: E402
import flow  # noqa: E402
import hr  # noqa: E402
import infer_scope  # noqa: E402
import mvp4  # noqa: E402
from test_detail import engine, talk  # noqa: E402, F401 — fixtures

# (question, manual, source line: its start or its number, sentence)
ZH = ("DEV 的 SW2-1 OFF、SW2-2 ON 是站號幾號？", "canopen-zh", "| DEV Rev B/C | Off | On | 3 | 4 |", "DEV Rev B/C 的 SW2-1 為 Off、SW2-2 為 On 時，馬達 1 的 Node ID 為 3，馬達 2 為 4。")
EN = ("On the DEV, SW2-1 is OFF and SW2-2 is ON. Which node IDs are set?", "canopen-en", "| DEV Rev B/C | Off | On | 3 | 4 |", "On a DEV Rev B/C with SW2-1 Off and SW2-2 On, motor 1 has Node ID 3 and motor 2 has 4.")
BOTH = pytest.mark.parametrize("case", [ZH, EN], ids=["zh", "en"])


def fact(case, status="answer", state=None):
    """The fact route's reply that quotes the row: checked, or taken out by the check."""
    q, doc, start, text = case
    lg = mvp4.lang(q)
    line, = [i for i, x in enumerate(mvp4.src_lines(doc)) if i == start or x[2].startswith(str(start))]
    page, _, raw = mvp4.src_lines(doc)[line]
    chunk = next(c for c in hr.load()["chunks"].values() if c["doc_id"] == doc and raw in c["text"].splitlines() and c["pages"][0] <= page <= c["pages"][-1])
    claim = {"text": text, "title": mvp4.titles()[doc], "doc_id": doc, "pages": [page, page], "quote": raw}
    ok = status == "answer"
    return {"status": status, "reply": f"{text}（{mvp4.where(lg, doc, page, page)}）" if ok else mvp4.ABSTAIN[lg], "claims": [claim] if ok else [], "model": "m",
            "timings": {"total_s": 0.1}, "trace": {"route": ["dev"], "gate": None, "searched": None, "chunk_ids": [chunk["chunk_id"]], "status": status, "llm_raw": "",
                                                   "dropped": [] if ok else [{"reason": "x", "passage": 1, "text": text, "quote": raw}]}} | ({"state": state} if state else {})


@pytest.fixture
def on(engine, monkeypatch):  # noqa: F811
    monkeypatch.setenv("DEXRAG_HRANSWER", "1")
    engine.missing = "none"
    return engine


def serve(engine, reply):  # noqa: F811
    def ask_fact(question, retrieved=None):
        engine.asked.append(question)
        return json.loads(json.dumps(reply))
    engine._ask_fact = ask_fact


def table_notes(out):
    return [n["text"] for n in out["sections"]["notes"] if "\n|" in n["text"]]


@BOTH
def test_a_checked_answer_stands_with_the_table_under_it(on, talk, case):  # noqa: F811
    said, lg = fact(case), mvp4.lang(case[0])
    serve(on, said)
    out = talk().say(case[0])
    assert (out["status"], out["desk"], out["claims"], out["ticket_offer"]) == ("answer", "answer", said["claims"], None)
    assert out["reply"].startswith(said["reply"] + "\n\n" + hr.COMPARE[lg] + "\n\n") and "route" not in out and "handoff" not in out
    s = out["sections"]
    assert s["answer"] == [{"text": case[3], "refs": [1]}] and s["sources"][0]["title"] == said["claims"][0]["title"]
    assert s["notes"][0]["text"] == hr.COMPARE[lg]
    key = next(k for k in hr.cited(said, case[0])[0])
    shown = hr.render(hr.load()["tabs"][key], lg)
    assert table_notes(out)[0] == hr.caption(shown, lg) + "\n" + shown["text"] and 1 <= len(table_notes(out)) <= 4 and case[2] in table_notes(out)[0]
    assert not re.search("轉人工|真人|工程人員|確認：|engineer|person|Cannot be confirmed", out["text"])


@BOTH
def test_tables_without_a_checked_answer_are_shown_as_what_the_manual_prints(on, talk, case):  # noqa: F811
    serve(on, fact(case, "abstain"))
    out, lg = talk().say(case[0]), mvp4.lang(case[0])
    assert (out["status"], out["route"], out["claims"], out["ticket_offer"], out["desk"]) == ("abstain", "hr_handoff", [], "engineering", "table")
    assert out["sections"]["answer"][0]["text"] == hr.PRINTED[lg][0] and out["sections"]["next"] == [desk.TICKET[lg]]
    assert len(table_notes(out)) == len(out["handoff"]["tables"]) and out["sections"]["sources"]
    assert case[3] not in json.dumps(out, ensure_ascii=False) and not on.requests
    assert not re.search("目前無法確認|需工程人員確認|不直接提供|Cannot be confirmed|No values are given", json.dumps(out, ensure_ascii=False))


@BOTH
@pytest.mark.parametrize("status", ["answer", "abstain"])
def test_off_both_are_the_hand_off_as_before(on, talk, monkeypatch, case, status):  # noqa: F811
    monkeypatch.delenv("DEXRAG_HRANSWER")
    serve(on, fact(case, status))
    out, lg = talk().say(case[0]), mvp4.lang(case[0])
    assert (out["status"], out["route"], out["claims"], out["ticket_offer"], out["desk"]) == ("abstain", "hr_handoff", [], "engineering", "highrisk")
    assert out["reply"].startswith(hr.intro(out["handoff"]["class"], lg) + "\n\n") and set(out["handoff"]) == {"class", "tables"} and "attached" not in out
    assert out["sections"]["answer"][0]["text"] == desk.CANNOT[lg] + hr.intro(out["handoff"]["class"], lg).removesuffix(desk.HANDED[lg])
    assert not on.requests


@BOTH
def test_the_controller_reads_the_answer_without_the_tables_and_its_line_stays_above_them(on, case):
    said, lg = fact(case), mvp4.lang(case[0])
    for nxt, line in (("finish", ""), ("diagnosis", flow.HANDOFF_LINE[lg]), ("handoff", flow.HANDOFF_LINE[lg])):  # a judgement is still for a person
        on.nxt = nxt
        got = flow.ask(on, case[0], fact=said)
        assert on.requests[-1][0] == flow.messages(case[0], said, flow.PROMPT_V2)
        assert got["reply"].startswith(said["reply"] + ("\n" + line if line else "") + "\n\n" + hr.COMPARE[lg])
        assert desk.layout(got, case[0])["sections"]["answer"] == [{"text": case[3], "refs": [1]}]
    assert flow.ask(SimpleNamespace(replay=True), case[0], fact=said)["reply"].count(hr.COMPARE[lg]) == 1


def test_a_long_table_is_not_said_to_be_shown(on):
    pdo = ("BVP 的 09-26 為 0 時，1600h 的 Number of Entries 是多少？", "canopen-en", None, "x")
    t = next(t for t in hr.load()["tables"] if t["doc_id"] == pdo[1] and t["rows"] > 30 and "pdo" in t["rules"])
    first = mvp4.row_tables(pdo[1])[t["table"]]["rows"][0]
    got = flow.ask(on, pdo[0], fact=fact((*pdo[:2], first, pdo[3]), "abstain"))
    out = desk.layout(got, pdo[0])
    assert any(t["long"] for t in got["handoff"]["tables"]) and out["sections"]["answer"][0]["text"] == hr.PRINTED["zh"][1] and "第" in out["sections"]["sources"][0]["page"]


def test_a_reply_that_cites_no_such_table_does_not_change(on):
    plain = fact(ZH) | {"claims": [], "trace": {"chunk_ids": [], "dropped": []}}
    assert hr.apply(plain, "zh", "q") is plain


@pytest.mark.parametrize("case,turn,joined", [(ZH, "那 3 呢", "那 3 呢"), (ZH, "那 EV 呢？", "EV 的 SW2-1 OFF"), (EN, "What about the EV?", "On the EV, SW2-1")], ids=["3", "zh", "en"])
@pytest.mark.parametrize("status", ["answer", "abstain"])
def test_the_next_turn_finds_the_question_again(on, talk, case, turn, joined, status):  # noqa: F811
    serve(on, fact(case, status))
    t = talk()
    t.say(case[0])
    t.say(turn)
    assert joined in on.asked[-1] and "SW2-1" in on.asked[-1] and on.asked[-1] != turn


def test_the_series_the_system_chose_can_still_be_changed(on, talk):  # noqa: F811
    q = "SW2-1 OFF、SW2-2 ON 是站號幾號？"
    serve(on, fact((q, *ZH[1:]), state={"pending": q, "candidates": ["dev"], "inferred": True}))
    t = talk()
    first = t.say(q)
    assert first["state"]["pending"] == q and "若您使用其他型號" in first["text"] and table_notes(first)
    t.say("EV")
    assert q in on.asked[-1] and "EV" in on.asked[-1]


def test_what_may_be_an_accident_keeps_its_warning_and_its_ticket(on, talk):  # noqa: F811
    q = "DEV 突然失控，SW2-1 OFF、SW2-2 ON 是站號幾號？"
    for status in ("answer", "abstain"):
        serve(on, fact((q, *ZH[1:]), status))
        out = talk().say(q)
        assert (out["warning"], out["ticket_offer"]) == (desk.SAFETY["zh"], "engineering")


def test_without_a_model_such_a_table_still_asks_for_the_series(on):
    said = fact(ZH)
    c, p = said["claims"][0], hr.load()["chunks"][said["trace"]["chunk_ids"][0]]
    assert infer_scope.high_risk(ZH[0], "", [{"text": c["text"], "quote": c["quote"], "cite": [c["doc_id"], *c["pages"]], "passage": 1}], [p])
