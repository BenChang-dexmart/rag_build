"""W1 (docs/briefs/2026-12-15/fable-gate3-pivot.md 三, 五), CPU, no model. W1: with DEXRAG_ROWPRINT=1 a claim whose
quote is one data row of one table with a header is shown as that manual row; off (the default) is the path before
W1. Server integration is in test_rowprint_server.py."""
from __future__ import annotations

import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("DEXRAG_MVP", "3")

import mvp4  # noqa: E402

ROOT = Path(__file__).resolve().parent
CHUNKS = [json.loads(x) for x in (ROOT / "index_mvp3" / "chunks.jsonl").read_text("utf-8").splitlines()]
# W1 alone: C (DEXRAG_ROWNUM) off in both, whatever the caller's environment holds (C puts W1 beneath it)
ON, OFF = {"DEXRAG_ROWPRINT": "1", "DEXRAG_ROWNUM": "0"}, {"DEXRAG_ROWPRINT": "0", "DEXRAG_ROWNUM": "0"}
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
        # answer() can bind a row
        claim = {"text": "軸 1 的 ID 為 9。", "passage": 1, "quote": D_ROW}
        with patch.dict(os.environ, ON):
            self.assertTrue(mvp4.check(dict(claim), [SW2], Q).startswith("numbers not in quote"))
            got = answer(Q, [claim], [SW2])
            self.assertEqual(got["status"], "answer")
            s1 = mvp4.answer({"id": "t", "question": Q}, {"text": json.dumps(
                {"status": "answer", "claims": [claim], "answer_type": "concise"}, ensure_ascii=False)}, [SW2], route="s1")
        self.assertEqual(s1["status"], "abstain")
        self.assertNotIn("9", s1["reply"])

    def test_a_further_step_reads_the_row_not_the_sentence(self):
        row, _ = mvp4.table_row("dev-ss", 4, 4, D_ROW)
        self.assertEqual(mvp4.row_text("zh", row), "SW2 通訊 ID 設定 (D 版以後)（DEV 產品手冊）｜軸 1 ID=5｜軸 2 ID=6｜SW2-1=0｜SW2-2=1")

    @patch.dict(os.environ, ON)
    def test_identical_source_rows_in_different_tables_fall_back(self):
        claim = dict(text="軸 1 的 ID 為 1。", passage=1, quote="|1|2|0|0|")
        got = answer(Q, [claim], [SW2])
        self.assertNotIn("row", got["claims"][0])

    @patch.dict(os.environ, ON)
    def test_a_sentence_with_a_formula_takes_the_old_path(self):
        claim = dict(text="ID = 5 + 1 = 6", passage=1, quote=D_ROW)
        self.assertNotIn("row", answer(Q, [claim], [SW2])["claims"][0])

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


class Review(unittest.TestCase):
    @patch.dict(os.environ, ON)
    def test_passage_occurrence(self):
        c = next(c for c in CHUNKS if c["chunk_id"] == "afs-ss-en:SS-01-S0340-rev2.1:s010:c000")
        bad = dict(quote="protect", text="Value is 999999.", passage=1)
        self.assertEqual(answer("Value?", [bad], [c])["status"], "abstain")
        repeated = SW2 | {"text": SW2["text"] + "\n " + D_ROW}
        self.assertEqual(answer(Q, [bad | {"quote": D_ROW}], [repeated])["status"], "abstain")

    def test_narrow_quote_preserves_range_warning(self):
        row, _ = mvp4.table_row("dev-com-zh", 16, 16, "4603h")
        cl = dict(quote="4603h", text="4603h", cite=["dev-com-zh", 16, 16], row=row)
        self.assertIn("-32767 ~ +32768", str(mvp4.claim_notices("zh", cl)))

    def test_displayed_annotation_without_shared_digits(self):
        row, _ = mvp4.table_row("dev-ss", 4, 4, D_ROW)
        cl = dict(quote="5", text="5", cite=["dev-ss", 4, 4], row=row)
        lines = list(mvp4.src_lines("dev-ss"))
        i = row["line"]
        lines[i] = (4, "5 6 0 1", "|5|6|0|1[待確認：另見第 123 頁]|")
        with patch.object(mvp4, "src_lines", return_value=lines):
            self.assertTrue(mvp4.claim_notices("zh", cl))

    def test_labelled_footnotes(self):
        for line in (86, 87, 165, 166, 167, 168, 169, 170):
            with self.subTest(line=line):
                row, _ = mvp4.row_at("bvp-ss-en", line - 1)
                claim = dict(row=row, cite=[row["doc"], *row["pages"]], quote="", text="")
                reply = mvp4.render("en", [claim])
                self.assertEqual("NOTE *1. When the PWR-LED is flashing rapidly" in reply,
                                 line in (86, 165, 167))
        for line in (91, 92):
            with self.subTest(zh=line):
                row, _ = mvp4.row_at("bvp-ss-zh", line - 1)
                claim = dict(row=row, cite=[row["doc"], *row["pages"]], quote="", text="")
                reply = mvp4.render("zh", [claim])
                self.assertNotIn("NOTE", reply.splitlines())
                self.assertEqual("*1. 當 PWR-LED" in reply, line == 91)

        doc = "bvp-ss-en"
        tab = next(t for t in mvp4.row_tables(doc).values() if 85 in t["rows"])
        for label in ("NOTE", "NOTE:", "Note:", "Notes:", "註", "註:", "註：", "備註"):
            for marker in ("*1", "*", "※", "(1)"):
                with self.subTest(label=label, marker=marker):
                    note = f"{label} {marker} text"
                    lines = list(mvp4.src_lines(doc))
                    page, norm, raw = lines[85]
                    lines[85] = (page, norm, raw.replace("*1", marker))
                    with patch.dict(tab, notes=[note]), patch.object(mvp4, "src_lines", return_value=lines):
                        self.assertEqual(mvp4.row_at(doc, 85)[0]["notes"], [note])
                        other, _ = mvp4.row_at(doc, 86)
                        self.assertFalse(other["notes"] or other["table_notes"])

    @patch.dict(os.environ, ON)
    def test_with_printed_identical_hits(self):
        # the chunk of section s015 that holds the 460Eh row (c000 on the s4-gate3 index, c001 after data round 3c)
        c = next(c for c in CHUNKS if c["chunk_id"].startswith("dev-com-zh:UM-01-S0577-rev1.5:s015:")
                 and "| 460Eh |" in c["text"])
        claim = dict(quote="460Eh", text="460Eh", passage=1)
        mvp4.check(claim, [c], route="fact")
        self.assertIn("row", claim)
        self.assertEqual(claim["row"]["pairs"][0][1], "460Eh")

    def test_note_marker(self):
        for model, marked in [("AFSDR-U400RQ", False), ("AFSDR-U400RT*", True)]:
            row, _ = mvp4.table_row("afs-ss-en", 1, 1, model)
            self.assertEqual("MOQ" in mvp4.row_line("en", row, None), marked)

    def test_numbered_and_general_notes(self):
        tab = next(t for t in mvp4.row_tables("dev-ss").values() if 246 in t["rows"])
        with patch.dict(tab, notes=["*1. Only", "※2 Other", "Note:  manual text"]):
            rows = [mvp4.row_at("dev-ss", i)[0] for i in (245, 246)]
        claims = [dict(row=r, cite=["dev-ss", 4, 4], quote=D_ROW, text="") for r in rows]
        reply = mvp4.render("zh", claims)
        self.assertNotIn("Only", reply)
        self.assertNotIn("Other", reply)
        self.assertEqual(reply.count("\nNote:  manual text"), 1)
        self.assertTrue(reply.endswith("\nNote:  manual text"))

    def test_numbered_markers_are_exact(self):
        tab = next(t for t in mvp4.row_tables("afs-ss-en").values() if 65 in t["rows"])
        with patch.dict(tab, notes=["*This model", "*1. Other", "** Different", "※2 Other"]):
            row, _ = mvp4.row_at("afs-ss-en", 65)
        self.assertEqual(row["notes"], ["*This model"])

    @patch.dict(os.environ, ON)
    def test_consumers(self):
        import flow
        import reason
        import truth_check
        bad = dict(text="軸 1 的 ID 為 9。", passage=1, quote=D_ROW)
        good = dict(text="軸 1 的 ID 為 3。", passage=1, quote="|3|4|1|0|")
        fact = answer(Q, [bad], [SW2])
        for how, cls, vs in [("lenient", [bad], ["partial"]), ("strict", [bad, good], ["partial", "yes"])]:
            with self.subTest(how=how):
                verdict = json.dumps(dict(verdicts=[dict(index=i, verdict=v) for i, v in enumerate(vs, 1)]))
                got = truth_check.apply(Q, answer(Q, cls, [SW2]), lambda *a: verdict, how)
                self.assertEqual(got["truth"]["status"], "ok")
                self.assertNotIn("9", got["reply"])
                self.assertIn("ID=5", got["reply"])
        with patch.dict(os.environ, OFF):
            with self.assertRaises(TypeError):
                mvp4.answer({"question": Q}, None, None, rows=True)
            rendered = mvp4.render("zh", fact["claims"])
        with patch.object(reason, "generate_samples", return_value=[{}]):
            step = reason.reasoning(Q, None, [], ["dev"], use_only_manual=True, verified_claims=fact["claims"])
        for text in (rendered, fact["claims"][0]["text"], step["reply"], flow.messages(Q, fact)[-1]["content"],
                     flow.ask(None, Q, fact=fact, ctl=dict(next="finish", reason=""))["reply"]):
            self.assertNotIn("9", text)
            self.assertIn("ID=5", text)

    def test_replay_does_not_copy_final_or_prefix(self):
        from eval.w1_rowprint import replay
        fact = dict(status="abstain", claims=[], reply="copied", trace={"gate": None})
        r = dict(fact=fact, reply=dict(reply="copied", flow=dict(next="finish")))
        self.assertEqual(replay.rebuild_final(Q, r), mvp4.ABSTAIN["zh"])
        fact.update(status="answer", trace=dict(gate="protocol", route=["omx"]),
                    claims=[dict(text="ID", doc_id="dev-ss", pages=[4, 4], quote=D_ROW)])
        rebuilt = replay.rebuild_final(Q, r)
        self.assertIn("OMX", rebuilt)
        self.assertNotIn("copied", rebuilt)
        r["reply"]["flow"]["next"] = "diagnosis"
        self.assertIsNone(replay.rebuild_final(Q, r))
