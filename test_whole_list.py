"""Fix 2 of docs/briefs/2026-12-22/13-four-fixes.md, CPU, no model: a question that asks for each item of a table (各, 每個,
N 個) gets the rows the model's claims leave out; one that asks for some of them does not."""
from __future__ import annotations

import json
import os
import re
import unittest
from pathlib import Path

os.environ.setdefault("DEXRAG_MVP", "3")

import mvp4  # noqa: E402

CHUNKS = [json.loads(x) for x in (Path(__file__).resolve().parent / "index_mvp3" / "chunks.jsonl").read_text("utf-8").splitlines()]


def passage(doc, text):
    return next(dict(c) for c in CHUNKS if c["doc_id"] == doc and text in c["text"])


def rows(c, first, n):
    """n table lines of the passage from the one that starts with `first`, the header rule left out."""
    lines = c["text"].split("\n")
    i = next(k for k, x in enumerate(lines) if x.startswith(first))
    return [x for x in lines[i:i + n + 1] if not mvp4.TABLE_SEPARATOR.match(x)][:n]


def answered(question, c, lines):
    out = {"status": "answer", "answer_type": "detailed", "claims": [{"text": x.strip("| "), "passage": 1, "quote": x} for x in lines]}
    return mvp4.answer({"id": "x", "question": question}, {"text": json.dumps(out)}, [c])


def quoted(question, c, lines):
    return answered(question, c, lines)["claims"]


CN4 = passage("bvp-ss-zh", "| 18 | PO-PWR |")
RMS1 = passage("rms1-ss-en", "| 8 | STO1-IN |")
OMS2 = passage("oms2-ss", "| 8 | STO-OUT |")
CODE = passage("bvp-ss-zh", "| ① | 產品別 |")
RESERVED = passage("afs-ss-en", "| 5 | NC | Reserved |")
GROUP2 = passage("bvp-com-zh", "| 02-13 | 保留 |")


class EachItem(unittest.TestCase):
    ASKED = [("BVP 的 CN4 IO 連接器，18 個 pin 腳各是什麼訊號、預設功能是什麼？", CN4, "| 1 | X1 |", 18),  # ls-005
             ("RMS1 的 IO 連接器，8 個腳位各是什麼功能？", RMS1, "| 1 | STO-OUT |", 8),  # ls-013
             ("OMS2 的 IO J3 連接器，8 個 pin 各是什麼？", OMS2, "| 1 | ENC1-A-OUT |", 8),  # ls-014
             ("BVPC-F190CE 這個型號，每個欄位代表什麼？", CODE, "| ① |", 6)]  # ls-003

    def test_the_rest_of_the_table_is_added(self):
        for q, c, first, n in self.ASKED:
            with self.subTest(q):
                all_rows = rows(c, first, n)
                self.assertEqual([x["quote"] for x in quoted(q, c, all_rows[:4])], all_rows)

    def test_the_whole_table_comes_out_wherever_the_model_stops(self):  # by itself after 4 to 7 rows, or at the limit of 8
        for q, c, first, n in self.ASKED:
            all_rows = rows(c, first, n)
            for wrote in range(4, min(n, 8) + 1):
                with self.subTest(q, wrote=wrote):
                    got = answered(q, c, all_rows[:wrote])
                    self.assertEqual([x["quote"] for x in got["claims"]], all_rows)
                    self.assertNotIn(mvp4.CAPPED["zh"], got["reply"])

    def test_rows_picked_from_the_middle_stay_the_models_answer(self):
        for picked in ((1, 2, 3, 4, 5), (0, 1, 2, 3, 5), (0, 1, 2, 3, 4, 6, 7, 9)):
            lines = [rows(CN4, "| 1 | X1 |", 18)[i] for i in picked]
            with self.subTest(picked):
                self.assertEqual([x["quote"] for x in quoted(self.ASKED[0][0], CN4, lines)], lines)

    def test_a_first_row_read_as_the_header_names_no_column(self):
        got = [x["text"] for x in quoted(self.ASKED[3][0], CODE, rows(CODE, "| ① |", 4))][4:]
        self.assertEqual(got, ["⑤; 保留碼; -", "⑥; 機種; E :標準機種(EncodeR)"])

    def test_another_number_than_the_table_has_adds_nothing(self):
        four = rows(CN4, "| 1 | X1 |", 4)
        for q in ("BVP 的 CN4 IO 連接器，4 個 pin 腳各是什麼訊號", "BVP CN4 的 6 個腳位各是什麼", "BVP CN4 前 18 個腳位各是什麼", "BVP CN4 第 1 到 4 腳各是什麼"):
            with self.subTest(q):
                self.assertEqual([x["quote"] for x in quoted(q, CN4, four)], four)

    def test_some_of_the_rows_are_not_the_table(self):
        four = rows(CN4, "| 1 | X1 |", 4)
        for q in ("BVP CN4 每個數位輸入腳位是什麼", "BVP CN4 的訊號腳位各是什麼", "BVP CN4 煞車的腳位各是什麼", "BVP CN4 保留的腳位各是哪幾個", "BVP CN4 每個腳位可以接幾伏"):
            with self.subTest(q):
                self.assertEqual([x["quote"] for x in quoted(q, CN4, four)], four)

    def test_the_reserved_ones_are_a_choice(self):  # rq-028, rq-021
        pins = [r for r in rows(RESERVED, "| 1 | NC |", 12) if "| Reserved |" in r][:4]
        self.assertEqual([x["quote"] for x in quoted("AFS Hall model CN4: which pins are listed as Reserved?", RESERVED, pins)], pins)
        params = [r for r in GROUP2["text"].split("\n") if re.match(r"\| 02-\d\d \| 保留 \|", r)][:4]
        self.assertEqual([x["quote"] for x in quoted("BVP 02-10 到 02-26 之間有哪幾個參數是保留的？", GROUP2, params)], params)

    def test_an_editors_note_is_not_printed_as_the_manuals_text(self):
        c = CN4 | {"text": "| Pin | 功能 |\n|---|---|\n" + "\n".join(f"| {i} | 訊號 {i}{'[原印 訊號 9，依 p3 修正]' if i == 5 else ''} |" for i in range(1, 7))}
        got = quoted("BVP 的 CN4，6 個腳位各是什麼？", c, rows(c, "| 1 |", 4))
        self.assertEqual([x["text"] for x in got][4:], ["Pin: 5; 功能: 訊號 5", "Pin: 6; 功能: 訊號 6"])


if __name__ == "__main__":
    unittest.main()
