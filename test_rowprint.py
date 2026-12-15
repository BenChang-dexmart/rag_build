"""W0 + W1 (docs/briefs/2026-12-15/fable-gate3-pivot.md 三, 五), CPU, no model. W1: with DEXRAG_ROWPRINT=1 a claim whose
quote is one data row of one table with a header is shown as that manual row; off (the default) is the path before
W1. W0: the fact route's trace keeps the dropped claims' quotes and the model's raw output."""
from __future__ import annotations

import json
import os
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("DEXRAG_MVP", "3")

import mvp4  # noqa: E402
import retrieve  # noqa: E402
from demo import server  # noqa: E402

ROOT = Path(__file__).resolve().parent
CHUNKS = [json.loads(x) for x in (ROOT / "index_mvp3" / "chunks.jsonl").read_text("utf-8").splitlines()]
ON, OFF = {"DEXRAG_ROWPRINT": "1"}, {"DEXRAG_ROWPRINT": "0"}
D_ROW = "|5|6|0|1|"  # dev-ss p4, SW2 table (D 版以後): axis 1 ID 5, axis 2 ID 6, SW2-1 = 0, SW2-2 = 1


def chunk(doc: str, text: str) -> dict:
    return next(c for c in CHUNKS if c["doc_id"] == doc and text in c["text"])


def answer(question: str, claims: list[dict], passages: list[dict]) -> dict:
    out = {"text": json.dumps({"status": "answer", "claims": claims, "answer_type": "concise"}, ensure_ascii=False)}
    return mvp4.answer({"id": "t", "question": question}, out, passages)


SW2 = chunk("dev-ss", "SW2 通訊 ID 設定 (D 版以後)")
Q = "DEV D 版 SW2-1 ON、SW2-2 OFF 時軸 1 的 ID？"


class Switch(unittest.TestCase):
    def test_off_unless_set_to_1(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DEXRAG_ROWPRINT", None)
            self.assertFalse(mvp4.rowprint_on())
        with patch.dict(os.environ, OFF):
            self.assertFalse(mvp4.rowprint_on())
        with patch.dict(os.environ, ON):
            self.assertTrue(mvp4.rowprint_on())


class RowPrint(unittest.TestCase):
    def test_off_keeps_the_number_check_and_the_sentence(self):
        claim = {"text": "軸 1 的 ID 為 9。", "passage": 1, "quote": D_ROW}
        with patch.dict(os.environ, OFF):
            got = answer(Q, [claim], [SW2])
        self.assertEqual(got["status"], "abstain")
        self.assertTrue(got["dropped"][0]["reason"].startswith("numbers not in quote"))

    def test_on_prints_the_row_with_its_own_switch_values_and_never_the_sentence(self):
        claim = {"text": "SW2-1 撥 ON、SW2-2 撥 OFF 時，軸 1 的 ID 為 9。", "passage": 1, "quote": D_ROW}
        with patch.dict(os.environ, ON):
            got = answer(Q, [claim], [SW2])
        self.assertEqual(got["status"], "answer")
        self.assertEqual(got["reply"].split("（")[0], "SW2 通訊 ID 設定 (D 版以後)")
        self.assertIn("｜軸 1 ID=5｜軸 2 ID=6｜SW2-1=0｜SW2-2=1（", got["reply"])
        self.assertNotIn("9", got["reply"].split("（DEV 系列")[0])
        self.assertNotIn("撥 ON", got["reply"])

    def test_other_callers_of_check_keep_the_number_check_with_the_switch_on(self):
        # reviewer 2026-12-15: reason.py shows the sentence and S1 compares groups by it, so only the fact route's
        # answer() asks check() for rows
        claim = {"text": "軸 1 的 ID 為 9。", "passage": 1, "quote": D_ROW}
        with patch.dict(os.environ, ON):
            self.assertTrue(mvp4.check(dict(claim), [SW2], Q).startswith("numbers not in quote"))
            got = answer(Q, [claim], [SW2])
            self.assertEqual(got["status"], "answer")
            s1 = mvp4.answer({"id": "t", "question": Q}, {"text": json.dumps(
                {"status": "answer", "claims": [claim], "answer_type": "concise"}, ensure_ascii=False)}, [SW2], rows=False)
        self.assertEqual(s1["status"], "abstain")

    def test_a_further_step_reads_the_row_not_the_sentence(self):
        row, _ = mvp4.table_row("dev-ss", 4, 4, D_ROW)
        self.assertEqual(mvp4.row_text("zh", row), "SW2 通訊 ID 設定 (D 版以後)（DEV 產品手冊）｜軸 1 ID=5｜軸 2 ID=6｜SW2-1=0｜SW2-2=1")

    def test_a_quote_on_two_rows_takes_the_old_path(self):
        claim = {"text": "軸 1 的 ID 為 1。", "passage": 1, "quote": "|1|2|0|0|"}  # in both SW2 tables of p4
        with patch.dict(os.environ, ON):
            got = answer(Q, [claim], [SW2])
        self.assertNotIn("row", got["claims"][0])
        self.assertEqual(got["reply"], "軸 1 的 ID 為 1。（" + mvp4.where("zh", "dev-ss", 4, 4) + "）")
        self.assertEqual(mvp4.table_row("dev-ss", 4, 4, "|1|2|0|0|"), (None, "quote on several lines"))

    def test_a_sentence_with_a_formula_takes_the_old_path(self):
        self.assertIsNone(mvp4.claim_row(["dev-ss", 4, 4], D_ROW, "ID = 5 + 1 = 6"))
        self.assertIsNotNone(mvp4.claim_row(["dev-ss", 4, 4], D_ROW, "ID 為 5"))

    def test_whole_tokens_only(self):
        self.assertFalse(mvp4._bounded("5 6 0 1", "15 6 0 10"))
        self.assertTrue(mvp4._bounded("5 6 0 1", "3 4 5 6 0 1"))

    def test_two_claims_on_one_row_print_it_once(self):
        claims = [{"text": "軸 1 的 ID 為 5。", "passage": 1, "quote": D_ROW},
                  {"text": "軸 2 的 ID 為 6。", "passage": 1, "quote": D_ROW}]
        with patch.dict(os.environ, ON):
            got = answer(Q, claims, [SW2])
        self.assertEqual(got["reply"].count("軸 1 ID=5"), 1)
        self.assertFalse(got["reply"].startswith("1. "))

    def test_marker_cell_printed_verbatim_on_its_own_line(self):
        row, why = mvp4.table_row("canopen-en", 66, 66,"| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 30520210h |")
        self.assertEqual(why, "")
        text = mvp4.row_line("zh", row, ["canopen-en", row["page"], row["page"]])
        self.assertIn("\nReserved for BVP. Index = 3052h, Sub-Index = 02h, Size = 16Bits, M2: MultiDrive Data1", text)
        self.assertIn("Description=RPDO2 Mapping｜Sub-Index=02h", text)

    def test_marker_line_is_the_cell_text_with_no_label(self):
        """Operator 2026-12-15 (by the manual text only): each line after the row is one marker cell, equal to it."""
        row, _ = mvp4.table_row("canopen-en", 66, 66, "| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 30520210h |")
        self.assertTrue(row["markers"])
        for lg in ("zh", "en"):
            lines = mvp4.row_line(lg, row, ["canopen-en", row["page"], row["page"]]).split("\n")
            self.assertEqual(lines[1:], [cell for _k, cell in row["markers"]])
            self.assertFalse(any(x in "\n".join(lines) for x in ("列內標記", "In-row marker", "（保留）")))

    def test_neighbour_row_prints_its_own_values(self):
        row, _ = mvp4.table_row("dev-ss", 4, 4, D_ROW)
        tab = next(t for t in mvp4.row_tables("dev-ss").values() if row["line"] in t["rows"])
        nb, _ = mvp4.row_at("dev-ss", tab["rows"][tab["rows"].index(row["line"]) - 1])
        self.assertEqual(nb["pairs"], [["軸 1 ID", "3"], ["軸 2 ID", "4"], ["SW2-1", "1"], ["SW2-2", "0"]])
        self.assertEqual(nb["title"], "SW2 通訊 ID 設定 (D 版以後)")

    def test_a_row_split_across_a_page_break_is_printed_whole(self):
        row, why = mvp4.table_row("bvp-com-en", 23, 24, "05-15 Overload protect 050Eh 410Eh Bitfield")
        self.assertEqual(why, "")
        self.assertEqual(row["pages"], [23, 24])
        self.assertEqual(len(row["lines"]), 2)
        desc = dict(row["pairs"])["Description"]
        self.assertIn("Bit0: Over-current protect action.", desc)
        self.assertIn("1: Alarm", desc)

    def test_repeated_column_names_are_numbered(self):
        tab = next(t for t in mvp4.row_tables("oms2-ss").values() if t["header"] and t["header"][:2] == ["Model", "Model"])
        self.assertEqual(tab["problem"], "")
        self.assertEqual(tab["names"][:2], ["Model (1)", "Model (2)"])

    def test_a_table_with_an_empty_column_name_past_the_first_is_left_out(self):
        tab = next(t for t in mvp4.row_tables("canopen-zh").values() if t["header"] == ["", "CAN ID", "", "", ""])
        self.assertEqual(tab["problem"], "empty column name")


class W0Trace(unittest.TestCase):
    def test_trace_keeps_dropped_quote_and_raw_output_and_reply_is_unchanged(self):
        raw = json.dumps({"status": "answer", "answer_type": "concise",
                          "claims": [{"text": "軸 1 的 ID 為 9。", "passage": 1, "quote": D_ROW}]}, ensure_ascii=False)
        e = server.DemoEngine.__new__(server.DemoEngine)
        e.lock, e.titles, e.replay, e.llm_model, e.model_name = threading.Lock(), {}, None, "m", "m"
        e.rule = retrieve.Analyzer(retrieve.DEFAULT)
        e.retrieve_chunks = lambda q: (["dev"], [], [SW2])
        e.call_llm = lambda q, messages, schema=None, max_tokens=None: raw
        with patch.dict(os.environ, OFF):
            got = e._ask_fact(Q)
        self.assertEqual(got["reply"], mvp4.ABSTAIN["zh"])
        self.assertEqual(got["trace"]["dropped"][0]["quote"], D_ROW)
        self.assertEqual(got["trace"]["llm_raw"], raw)
        with patch.dict(os.environ, ON):
            got = e._ask_fact(Q)
        self.assertEqual(got["status"], "answer")
        self.assertEqual(got["claims"][0]["row"]["pairs"][0], ["軸 1 ID", "5"])


if __name__ == "__main__":
    unittest.main()
