"""Fix 3 of docs/briefs/2026-12-22/13-four-fixes.md, CPU, no model: a claim whose quote joins several rows of one table is
checked row by row; when every row is printed and the sentence's numbers are theirs, the program prints those rows and
never the model's sentence. Anything else is dropped as before. The rows here do not follow each other in the table: a quote of
adjacent rows is one piece of the passage and passes check() as it always did."""
from __future__ import annotations

import json
import os
from types import SimpleNamespace

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import flow
import hr
import mvp4
from pathlib import Path

CHUNKS = [json.loads(x) for x in (Path(__file__).resolve().parent / "index_mvp3" / "chunks.jsonl").read_text("utf-8").splitlines()]


def passage(doc, text):
    return next(dict(c) for c in CHUNKS if c["doc_id"] == doc and text in c["text"])


EV = passage("ev-ss-zh", "| 3 | OUT1+ | 電磁剎車接點+ |")
DEV = passage("dev-ss", "|U1|馬達 1 輸出 U (TB2)|")
LC1 = passage("lc1-ss", "| 2 | TXD |")
BVP = passage("bvp-ss-zh", "| 3 | STO2 | STO 輸入 2*1 |")  # CN2, CN3 and CN4 in one passage
SW2 = passage("dev-ss", "SW2 通訊 ID 設定 (D 版以後)")


def row(c, start):
    return next(x for x in c["text"].split("\n") if x.startswith(start))


def ask(question, c, *claims, route="fact"):
    out = {"status": "answer", "answer_type": "concise", "claims": [{"text": t, "passage": 1, "quote": q} for t, q in claims]}
    return mvp4.answer({"id": "x", "question": question}, {"text": json.dumps(out)}, [c], route=route)


BRAKE = ("EV 的電磁剎車要接 CN2 的哪兩個端子？", EV)  # ds2-020
BRAKE_ROWS = "| 1 | OUT1- | 電磁剎車接點- |\n| 3 | OUT1+ | 電磁剎車接點+ |"
PINS = ("LC1 CN3接角", LC1)
TWO = row(LC1, "| 2 |") + "\n" + row(LC1, "| 6 |")  # TXD, GND


def test_the_two_brake_terminals_are_printed_as_rows():
    said = "電磁剎車應連接至 CN2 的端子 1 (OUT1- / MB-) 和端子 3 (OUT1+ / MB+)。"
    got = ask(*BRAKE, (said, BRAKE_ROWS))
    assert [c["text"] for c in got["claims"]] == ["端子: 1; 名稱: OUT1-; 說明: 電磁剎車接點-", "端子: 3; 名稱: OUT1+; 說明: 電磁剎車接點+"]
    assert [c["quote"] for c in got["claims"]] == BRAKE_ROWS.split("\n") and all(c["cite"] == ["ev-ss-zh", 5, 5] for c in got["claims"])
    assert said not in json.dumps(got, ensure_ascii=False) and "MB-" not in got["reply"]


def test_rows_without_their_outer_bars_and_beside_a_sentence_that_passes():  # ls-023
    got = ask("DEV 驅動器的主電源與馬達輸出端子台，有哪些端子？", DEV, ("主電源輸入端子為 B+，位於 TB1。", "B+|主電源輸入 (TB1)"),
              ("馬達 1 輸出端子為 U1、V1，位於 TB2 端子台。", "U1|馬達 1 輸出 U (TB2)\nV1|馬達 1 輸出 V (TB2)"),
              ("馬達 1 輸出端子為 V1、W1，位於 TB2 端子台。", "V1|馬達 1 輸出 V (TB2)\\nW1|馬達 1 輸出 W (TB2)"))
    assert [c["text"] for c in got["claims"]] == ["主電源輸入端子為 B+，位於 TB1。", "Pin: U1; 說明: 馬達 1 輸出 U (TB2)",
                                                  "Pin: V1; 說明: 馬達 1 輸出 V (TB2)", "Pin: W1; 說明: 馬達 1 輸出 W (TB2)"]


def test_a_sentence_that_swaps_two_pins_is_never_shown():
    said = "CN3 第 2 腳是 GND，第 6 腳是 TXD。"
    got = ask(*PINS, (said, TWO))
    assert [c["quote"] for c in got["claims"]] == TWO.split("\n") and "第 2 腳是 GND" not in json.dumps(got, ensure_ascii=False)
    assert "2; " in got["claims"][0]["text"] and "TXD" in got["claims"][0]["text"] and "GND" in got["claims"][1]["text"]


@pytest.mark.parametrize("said,quote", [
    ("CN3 第 2 腳是 GND，第 6 腳是 TXD。", TWO.replace("TXD", "@").replace("GND", "TXD").replace("@", "GND")),  # cells swapped
    ("CN3 第 2 腳是 TXD，第 9 腳是 GND。", row(LC1, "| 2 |") + "\n| 9 | GND | UART | |"),  # a row made up
    ("CN3 第 2 腳是 TXD，第 5 腳是 GND。", TWO),  # a number of neither row
    ("CN3 第 2 腳是 TXD，第 6 腳是 GND，接 J7。", TWO),  # a connector of neither row
    ("CN3 有 TXD 與 GND 兩支腳。", TWO),  # no number
    ("CN3 第 2 腳是 TXD，第 6 腳是 GND。", row(LC1, "| 2 |") + "\n第 6 腳是 GND"),  # a line that is no row
    ("CN3 第 2 腳是 TXD。", row(LC1, "| 2 |") + "\n" + row(LC1, "| 2 |")),  # one row twice
    ("CN3 第 2 腳是 TXD，第 6 腳是 GND。", "| 2 | TXD |\n| 6 | GND |"),  # cells left out
])
def test_everything_else_stays_dropped(said, quote):
    got = ask(*PINS, (said, quote))
    assert (got["status"], got["claims"], got["dropped"][0]["reason"]) == ("abstain", [], "quote not in passage")


def test_rows_of_two_tables_stay_dropped():
    quote = row(BVP, "| 5 | 5V | 信號 5V 電源 |") + "\n" + row(BVP, "| 3 | STO2 |")
    assert ask("BVP 的 5V 和 STO2 在第幾腳", BVP, ("5V 在第 5 腳，STO2 在第 3 腳。", quote))["status"] == "abstain"


def test_a_number_from_a_line_nearby_does_not_count():
    c = LC1 | {"text": LC1["text"] + "\n\nCN3 第 2 腳與第 6 腳的電壓為 77 V。"}
    assert ask("LC1 CN3接角", c, ("第 2 腳 TXD、第 6 腳 GND 為 77 V。", TWO))["status"] == "abstain"


def test_a_table_whose_first_row_was_read_as_its_header_stays_dropped_or_names_no_column():
    c = passage("bvp-ss-zh", "| ① | 產品別 |")
    got = ask("BVPC-F190CE 的電流", c, ("④ 是 190A，③ 是 12 ~ 70VDC。", row(c, "| ③ |") + "\n" + row(c, "| ④ |")))
    assert "①" not in got["reply"]


def test_only_the_fact_route():
    assert ask(*BRAKE, ("端子 1 和端子 3。", BRAKE_ROWS), route="s1")["status"] == "abstain"


def test_no_list_is_completed_from_it():
    lines = [x for x in LC1["text"].split("\n") if x.startswith("| ") and x[2].isdigit()][:6]
    lines.pop(4)
    got = ask("LC1 CN3 有哪些腳位", LC1, *[(f"第 {x[2]} 腳。", x) for x in lines[:3]], ("第 4 腳和第 6 腳。", "\n".join(lines[3:5])))
    assert [c["quote"] for c in got["claims"]] == lines


def test_a_high_risk_table_still_goes_to_a_person(monkeypatch):
    monkeypatch.setenv("DEXRAG_HR", "1")
    start = SW2["text"].index("(D 版以後)")
    two = [x for x in SW2["text"][start:].split("\n") if x.startswith("|1|") or x.startswith("|5|")][:2]
    assert len(two) == 2
    said = "軸 1 的 ID 可為 1 或 5。"
    ans = ask("DEV D 版軸 1 的 ID 有 1 和 5 嗎", SW2, (said, "\n".join(two)))
    assert ans["status"] == "answer" and len(ans["claims"]) == 2
    raw = json.dumps({"status": "answer", "claims": [{"text": said, "passage": 1, "quote": "\n".join(two)}]})
    fact = dict(status="answer", reply=ans["reply"], timings={}, model="m", trace=dict(chunk_ids=[SW2["chunk_id"]], dropped=[], llm_raw=raw),
                claims=[dict(text=c["text"], quote=c["quote"], doc_id=c["cite"][0], pages=c["cite"][1:]) for c in ans["claims"]])
    got = flow.ask(SimpleNamespace(replay=True), "DEV D 版軸 1 的 ID 有 1 和 5 嗎", fact=fact)
    assert got["handoff"]["class"] == ["dip"] and hr.apply(fact, "zh") is not fact
