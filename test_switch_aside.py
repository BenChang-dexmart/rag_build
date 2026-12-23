"""Fix 4 of docs/briefs/2026-12-22/13-four-fixes.md, CPU, no model: a table row that is marked for one remark on a DIP switch
goes to a person when the answer has to do with the switch, not when it quotes only what stands before the remark."""
from __future__ import annotations

import os
from types import SimpleNamespace

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import flow
import hr
import infer_scope
import lookup_v3
import mvp4

ZH, EN = ("ev-ss-zh", 142), ("ev-ss-en", 131)  # the high speed output rows; 'ENC-A 需由撥碼 SW2-6, SW2-7 設定' in the list of YH
Q = "EVDR 高速輸出 YH 導通時，輸出電壓最高多少？"  # mvp3-144
TEXT = "EVDR 高速數位輸出 YH 導通時，輸出電壓最高為 0.8VDC。"
QUOTE = "高速數位輸出信號 | 開集極輸出方式<br>外部電源: 5 ~ 60 VDC 電流 80mA 以下<br>ON 電壓: 最大 0.8VDC<br>僅支援 SINK."


def reply(doc, line, quote, text, status="answer"):
    page, _, raw = mvp4.src_lines(doc)[line]
    chunk = next(c for c in hr.load()["chunks"].values() if c["doc_id"] == doc and raw in c["text"].splitlines()
                 and c["pages"][0] <= page <= c["pages"][-1])
    kept = [dict(text=text, quote=quote, doc_id=doc, pages=[page, page])]
    return dict(status=status, reply="r", claims=kept if status == "answer" else [], timings={}, model="m",
                trace=dict(chunk_ids=[chunk["chunk_id"]], dropped=[dict(kept[0], passage=1)], llm_raw=""))


@pytest.fixture(autouse=True)
def release(monkeypatch):
    monkeypatch.setenv("DEXRAG_HR", "1")


def sent(question, *a, **k):
    fact = reply(*a, **k)
    got = flow.ask(SimpleNamespace(replay=True), question, fact=fact)
    return "answer" if got is fact else got["handoff"]["class"]


def test_the_voltage_beside_a_switch_remark_is_answered():
    assert sent(Q, *ZH, QUOTE, TEXT) == "answer"


def test_a_row_with_the_remark_in_two_cells_goes_to_a_person():
    """The English manual prints the cell once per model column: which one a quote is from is not known."""
    assert sent("What is the ON voltage of the EV high speed output?", *EN,
                "High Speed Digital Outputs | Open-Collector output<br>External power supply: 5 ~ 60 VDC 80mA max.<br>ON voltage: 0.8VDC max.",
                "The ON voltage is 0.8VDC max.") == ["dip"]


@pytest.mark.parametrize("question,quote,text", [
    (Q, None, TEXT),  # the whole row, with the remark
    ("EVDR 的 YH 要用撥碼設定嗎？", QUOTE, TEXT),
    ("EVDR 的 SW2-6 是什麼", QUOTE, TEXT),
    ("EVDR 的 YH 功能怎麼切換", QUOTE, TEXT),
    (Q, QUOTE, TEXT + "需設定 SW2-6。"),
    (Q, QUOTE, "YH 可輸出 ENC-A，最大 0.8VDC。"),  # a function the switch turns on
    (Q, "[ SPD-OUT \\| ENC-A ]、ALM-OUT", "YH 可輸出 ALM-OUT。"),  # behind the remark
    (Q, "高速數位輸出信號", "高速數位輸出信號。"),  # the label alone
    (Q, "5 ~ 60 VDC", "外部電源 5 ~ 60 VDC。"),  # printed in several rows: not known which
])
def test_everything_else_of_the_row_goes_to_a_person(question, quote, text):
    assert sent(question, *ZH, quote or mvp4.src_lines(ZH[0])[ZH[1]][2], text) == ["dip"]


def test_an_abstain_keeps_its_tables():
    assert sent(Q, *ZH, QUOTE, TEXT, status="abstain") == ["dip"]


def test_no_other_marked_row_changes():
    """Every cell and every line of every row marked alone, under a sentence and a question that never name the switch."""
    changed = set()
    for (doc, table), t in hr.load()["tabs"].items():
        for i in t["station"]:
            raw = mvp4.src_lines(doc)[i][2]
            parts = [p.strip() for c in lookup_v3.cells(raw) for p in (c, *c.split("<br>")) if p.strip()]
            for q in parts:
                if hr.aside(doc, i, q, "x", "x"):
                    changed.add((doc, i))
    assert changed == {ZH}


def test_the_ask_back_without_a_model_uses_the_same_rule():
    p = next(c for c in hr.load()["chunks"].values() if c["doc_id"] == ZH[0] and mvp4.src_lines(ZH[0])[ZH[1]][2] in c["text"].splitlines())
    claim = dict(text=TEXT, quote=QUOTE, cite=[ZH[0], 3, 3], passage=1)
    assert infer_scope.high_risk(Q, "", [claim], [p]) is False
    assert infer_scope.high_risk("YH 的撥碼怎麼設", "", [claim], [p]) is True
