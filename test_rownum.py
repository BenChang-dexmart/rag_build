"""C row numbers (docs/briefs/2026-12-16/C-rownumber-spec.md), CPU, no model. With DEXRAG_ROWNUM=1 the fact route shows
the model a row tag ([R1], [R2], ...) before every printable table data row of its passages; a table fact names
{passage, row, key, columns} and code prints that manual row as W1 does (row_at, row_line); a tag not in the passage,
a key that is not that row's first cell drops the fact (column names are recorded only, PM round 3). A quote-form table
fact prints the row C binds (W1 beneath C). Off (the default): prompt, schema and replies as before."""
from __future__ import annotations

import json
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("DEXRAG_MVP", "3")

import mvp4  # noqa: E402
from test_rowprint import CHUNKS, D_ROW, Q, SW2  # noqa: E402

ON, OFF = {"DEXRAG_ROWNUM": "1", "DEXRAG_ROWPRINT": "0"}, {"DEXRAG_ROWNUM": "0", "DEXRAG_ROWPRINT": "0"}


def by_id(cid: str) -> dict:
    return next(c for c in CHUNKS if c["chunk_id"] == cid)


BVP = by_id("bvp-ss-en:SS-01-S0596-rev1.7:s006:c000")  # LED table, PWR-LED row marked *1, NOTE *1 under it
AFS = by_id("afs-ss-en:SS-01-S0340-rev2.1:s008:c000")  # model table, U400RT* marked, the MOQ note under it
DEVCOM = by_id("dev-com-zh:UM-01-S0577-rev1.5:s015:c001")  # 4603h, range flagged [手冊疑似錯誤]


def tag_of(chunks: list[dict], n: int, doc: str, line: int) -> str:
    """The tag passage n shows for the row whose (first) source line is `line` of doc."""
    return next(t for t, (d, ls) in mvp4.row_tags(chunks)[n - 1].items() if (d, ls[0]) == (doc, line))


def row(chunks: list[dict], n: int, doc: str, line: int, key: str, columns: list[str]) -> dict:
    return {"passage": n, "row": tag_of(chunks, n, doc, line), "key": key, "columns": columns}


DEVSS = by_id("dev-ss:SS-01-S0571-rev1.7:s002:c000")  # model-code table, header row empty: |①|產品別|DEV : …|
BVPZH = by_id("bvp-ss-zh:SS-01-S0595-rev1.6:s002:c000")  # model-code table, its ① row read as the header
OMJ = by_id("omj1e-ss:OMJ1E-rev1.1-20260414:s008:c000")  # IO pin table, printed again in a figure under "UART"
AFSCN4 = by_id("afs-ss-en:SS-01-S0340-rev2.1:s026:c000")  # CN4 Hall table; the Encoder table prints the same row
NP013 = by_id("dev-um-zh:UM-01-S0700-rev1.7:s025:c001")  # 03-13 / 03-29 continued on p18 under a repeated header


def reply(question: str, claims: list[dict], passages: list[dict], **kw) -> dict:
    out = {"text": json.dumps({"status": "answer", "claims": claims, "answer_type": "concise"}, ensure_ascii=False)}
    return mvp4.answer({"id": "t", "question": question}, out, passages, **kw)


class Switch(unittest.TestCase):
    def test_off_unless_set_to_1(self):
        with patch.dict(os.environ, {}):
            os.environ.pop("DEXRAG_ROWNUM", None)
            self.assertFalse(mvp4.rownum_on())
        with patch.dict(os.environ, OFF):
            self.assertFalse(mvp4.rownum_on())
        with patch.dict(os.environ, ON):
            self.assertTrue(mvp4.rownum_on())

    def test_off_prompt_and_schema_are_the_ones_before(self):
        with patch.dict(os.environ, {}):
            os.environ.pop("DEXRAG_ROWNUM", None)
            self.assertIs(mvp4.fact_schema(), mvp4.SCHEMA)
            for ps in ([SW2], [BVP, AFS, DEVCOM]):
                self.assertEqual(mvp4.messages(Q, ps, rows=mvp4.rownum_on()), mvp4.messages(Q, ps))
                self.assertNotIn("[R1]", mvp4.messages(Q, ps)[1]["content"])

    def test_on_schema_offers_both_forms(self):
        with patch.dict(os.environ, ON):
            items = mvp4.fact_schema()["properties"]["claims"]["items"]["anyOf"]
        self.assertEqual([sorted(x["required"]) for x in items],
                         [["columns", "key", "passage", "row"], ["passage", "quote", "text"]])


class Tags(unittest.TestCase):
    def test_stable_and_unique(self):
        ps = [BVP, AFS, DEVCOM, SW2]
        first, again = mvp4.row_tags(ps), mvp4.row_tags([dict(p) for p in ps])
        self.assertEqual(first, again)
        for tags in first:
            self.assertTrue(tags)
            self.assertEqual(len(set(tags.values())), len(tags))  # one row per tag in a passage
        rows = [r for tags in first for r in tags.values()]
        self.assertEqual(len(set(rows)), len(rows))  # and no row under two tags in the request
        firsts = [(d, ls[0]) for d, ls in rows]
        self.assertEqual(len(set(firsts)), len(firsts))
        self.assertEqual(len({t for tags in first for t in tags}), len(rows))  # no tag on two rows

    def test_a_row_in_two_passages_has_one_tag(self):
        tags = mvp4.row_tags([SW2, AFS, SW2])
        self.assertEqual(tags[0], tags[2])
        self.assertFalse(set(tags[0]) & set(tags[1]))

    def test_tags_point_at_printable_rows_only(self):
        for tags in mvp4.row_tags([BVP, AFS, DEVCOM, SW2, DEVSS, BVPZH, OMJ, AFSCN4, NP013]):
            for (doc, lines) in tags.values():
                got, why = mvp4.row_at(doc, lines[0], c=True, pieces=lines)
                self.assertEqual(why, "")
                self.assertEqual(tuple(got["lines"]), lines)

    def test_shown_before_their_row_and_only_with_rows(self):
        ps = [SW2]
        t = tag_of(ps, 1, "dev-ss", 246)
        shown = mvp4.messages(Q, ps, rows=True)[1]["content"]
        self.assertIn(f"\n[{t}] {D_ROW}\n", shown)
        self.assertNotIn("[R", mvp4.block(1, SW2))  # S1 and its passage budget read block() without tags
        # the repeated-header rule (DA-16) still sees a tagged row as a table line: the passage shows as before C
        self.assertEqual(mvp4.ROW_TAG_START.sub("", "\n".join(
            mvp4.ROW_TAG_START.sub("", x) for x in mvp4.block(1, SW2, [t for t, _ in mvp4._tagging(ps)[0]]).split("\n"))),
            mvp4.block(1, SW2))

    def test_the_same_cells_in_two_tables_are_told_apart_by_position(self):
        """dev-ss p4 prints |1|2|0|0| in the table before D 版 (src 253) and in the D 版 table (src 244); the passage's
        line is the row whose neighbouring source lines are the passage's neighbouring lines (before C: no tag)."""
        self.assertEqual([i for i, x in enumerate(mvp4.src_lines("dev-ss")) if x[2].strip() == "|1|2|0|0|"], [244, 253])
        lines, rows = SW2["text"].split("\n"), mvp4._line_rows(SW2)
        self.assertEqual([r for x, r in zip(lines, rows) if x.strip() == "|1|2|0|0|"], [(244,)])
        self.assertEqual(mvp4.row_at("dev-ss", 244, c=True)[0]["title"], "SW2 通訊 ID 設定 (D 版以後)")

    @patch.dict(os.environ, ON)
    def test_rows_the_parser_could_not_print_before_get_tags(self):
        cases = [  # (passage, doc, first source line, key, printed)
            (DEVSS, "dev-ss", 23, "①", "｜①｜產品別｜DEV : DEV 系列雙驅直流無刷馬達驅動器"),  # empty header row
            (BVPZH, "bvp-ss-zh", 19, "①", "｜①｜產品別｜BVP : BVP 系列直流無刷馬達驅動器"),  # its first row read as the header
            (OMJ, "omj1e-ss", 105, "1", "IO（OMJ1E 產品手冊）｜Pin=1｜Function=Y0 (DOUT)"),  # the text's row, not the figure's
            (AFSCN4, "afs-ss-en", 585, "1", "CN4 Motor Feedback Connector (Hall model)"),  # Hall, not Encoder (src 616)
        ]
        for p, doc, line, key, printed in cases:
            with self.subTest(doc=doc):
                tab = mvp4.row_tables(doc)[mvp4.row_at(doc, line, c=True)[0]["table"]]
                cols = [] if tab["kind"] != "header" else [tab["header"][0]]
                got = reply("型號？", [row([p], 1, doc, line, key, cols)], [p])
                self.assertEqual(got["status"], "answer")
                self.assertEqual(got["claims"][0]["row"]["line"], line)
                self.assertIn(printed, got["reply"])
        self.assertNotIn(129, [ls[0] for _, ls in mvp4.row_tags([OMJ])[0].values()])  # the figure's copy: no tag

    def test_the_system_prompt_names_the_row_form_only_with_rows(self):
        on, off = mvp4.messages(Q, [SW2], rows=True)[0]["content"], mvp4.messages(Q, [SW2])[0]["content"]
        self.assertIn('"row"', on)
        self.assertNotIn('"row"', off)


class Facts(unittest.TestCase):
    @patch.dict(os.environ, ON)
    def test_a_row_fact_prints_the_manual_row(self):
        ps = [SW2]
        got = reply(Q, [row(ps, 1, "dev-ss", 246, "5", ["軸 1 ID"])], ps)
        self.assertEqual(got["status"], "answer")
        self.assertIn("｜軸 1 ID=5｜軸 2 ID=6｜SW2-1=0｜SW2-2=1（", got["reply"])
        cl = got["claims"][0]
        self.assertEqual(cl["row"]["line"], 246)
        self.assertEqual(cl["text"], mvp4.row_text("zh", cl["row"]))
        self.assertEqual(cl["cite"], ["dev-ss", 4, 4])

    @patch.dict(os.environ, ON)
    def test_the_neighbour_row_prints_its_own_values(self):
        ps = [SW2]
        got = reply(Q, [row(ps, 1, "dev-ss", 245, "3", ["軸 1 ID"])], ps)
        self.assertIn("｜軸 1 ID=3｜軸 2 ID=4｜SW2-1=1｜SW2-2=0（", got["reply"])
        self.assertNotIn("ID=5", got["reply"])

    @patch.dict(os.environ, ON)
    def test_a_tag_not_in_its_passage_is_dropped(self):
        ps = [SW2, AFS]
        other = tag_of(ps, 2, "afs-ss-en", 65)
        for bad in (other, "R999", "5", ""):
            with self.subTest(tag=bad):
                got = reply(Q, [{"passage": 1, "row": bad, "key": "5", "columns": ["軸 1 ID"]}], ps)
                self.assertEqual(got["status"], "abstain")
                self.assertEqual(got["dropped"][0]["reason"], "row tag not in passage")

    @patch.dict(os.environ, ON)
    def test_column_names_are_recorded_and_never_drop_the_row(self):
        """PM 2026-12-16 round 3: the whole row is printed whatever columns the model names; a column name is kept on
        the claim (trace) and never a drop reason. Safety stays with the row tag and the first-cell key."""
        ps = [SW2]
        t = tag_of(ps, 1, "dev-ss", 246)
        for cols in (["軸 3 ID"], ["軸 1 ID", "ID"], [], ["軸1ID"], ["軸 1 ID"]):
            with self.subTest(cols=cols):
                got = reply(Q, [{"passage": 1, "row": t, "key": "5", "columns": cols}], ps)
                self.assertEqual(got["status"], "answer", got["dropped"])
                self.assertIn("｜軸 1 ID=5｜", got["reply"])
                self.assertEqual(got["claims"][0]["columns"], cols)
        for cols in (["產品別"], ["1"], []):  # ls-003: a table without a header row, the model names a column anyway
            with self.subTest(cols=cols):
                got = reply("型號？", [row([DEVSS], 1, "dev-ss", 23, "①", cols)], [DEVSS])
                self.assertEqual(got["status"], "answer", got["dropped"])
                self.assertIn("產品別", got["reply"])
                self.assertEqual(got["claims"][0]["columns"], cols)

    @patch.dict(os.environ, ON)
    def test_a_key_that_is_not_the_rows_first_cell_is_dropped(self):
        """The model copies the row's first cell: meaning the 5 row (src 246) but naming the tag one row up (src 245,
        key 3) is dropped, as is any key that is not that row's first cell."""
        ps = [SW2]
        self.assertEqual(reply(Q, [row(ps, 1, "dev-ss", 245, "3", ["軸 1 ID"])], ps)["status"], "answer")
        for key in ("5", "", "3 4", "軸 1 ID"):
            with self.subTest(key=key):
                got = reply(Q, [row(ps, 1, "dev-ss", 245, key, ["軸 1 ID"]) | ({} if key else {"key": None})], ps)
                self.assertEqual(got["status"], "abstain")
                self.assertEqual(got["dropped"][0]["reason"], "key is not the row's first cell")

    @patch.dict(os.environ, ON)
    def test_a_first_cell_printing_two_keys_accepts_either(self):
        """dev-com-en 01-02<br>01-18 (M1 / M2 Hall sequence, np-029's passage): '01-02', '01-18' or the whole cell; the
        next row's key is dropped."""
        p = by_id("dev-com-en:UM-01-S0605-rev1.0:s026:c000")
        lines = p["text"].split("\n")
        k = next(i for i, x in enumerate(lines) if x.startswith("| 01-02<br>01-18 |"))
        here, nxt = mvp4._line_rows(p)[k], next(r for r in mvp4._line_rows(p)[k + 1:] if r)
        next_key = mvp4.row_at("dev-com-en", nxt[0], c=True)[0]["key"]
        q = "DEV 01-02?"
        for key in ("01-02", "01-18", "01-02<br>01-18", "01-02 01-18"):
            with self.subTest(key=key):
                got = reply(q, [row([p], 1, "dev-com-en", here[0], key, ["ID"])], [p])
                self.assertEqual(got["status"], "answer")
        for key in (next_key, next_key.split()[0], "01"):
            with self.subTest(key=key):
                got = reply(q, [row([p], 1, "dev-com-en", here[0], key, ["ID"])], [p])
                self.assertEqual(got["dropped"][0]["reason"], "key is not the row's first cell")

    @patch.dict(os.environ, ON)
    def test_np013_a_borrowed_neighbour_tag_is_dropped_and_the_continued_row_prints_whole(self):
        """np-013 (031Ch = 03-29): 03-29 is printed in two pieces (p17 / p18 under a repeated header) and the passage
        shows them joined; before, it had no tag, and the next rows (03-14 / 03-30) did. Now it has its own tag; a
        model naming 03-30's tag while meaning 03-29 is dropped by the key."""
        ps, q = [NP013], "DEV 031Ch 是什麼？"
        got = reply(q, [row(ps, 1, "dev-um-zh", 755, "03-29", ["ID"])], ps)
        self.assertEqual(got["status"], "answer")
        self.assertEqual(got["claims"][0]["row"]["lines"], [755, 761])
        self.assertEqual(got["claims"][0]["cite"], ["dev-um-zh", 17, 18])
        for x in ("ID=03-29", "031Ch", "0: 持續輸出(不啟動保護)", "0: 轉矩限制啟動時即啟動過載保護"):
            self.assertIn(x, got["reply"])
        borrowed = reply(q, [row(ps, 1, "dev-um-zh", 763, "03-29", ["ID"])], ps)
        self.assertEqual(borrowed["dropped"][0]["reason"], "key is not the row's first cell")
        self.assertNotIn("03-30", borrowed["reply"])

    @patch.dict(os.environ, ON)
    def test_a_passage_out_of_range_is_dropped(self):
        got = reply(Q, [{"passage": 2, "row": "R1", "key": "5", "columns": ["軸 1 ID"]}], [SW2])
        self.assertEqual(got["dropped"][0]["reason"], "passage out of range")

    @patch.dict(os.environ, ON)
    def test_a_row_fact_dropped_on_any_path_still_carries_its_tag_key_and_columns(self):
        """Round 3 (1): a row-form claim (no quote, a row) is one before any check, so every drop keeps row_tag (what
        eval/run3/assemble3.table_facts counts in the rate's denominator) and the model's key and columns."""
        ps = [SW2, AFS]
        for claim, why in [({"passage": 9, "row": "R1", "key": "x", "columns": []}, "passage out of range"),
                           ({"passage": 0, "row": "R2", "key": "5", "columns": ["軸 1 ID"]}, "passage out of range"),
                           ({"passage": 1, "row": "R999", "key": "5", "columns": []}, "row tag not in passage")]:
            with self.subTest(claim=claim):
                got = reply(Q, [dict(claim)], ps)
                d = got["dropped"][0]
                self.assertEqual(d["reason"], why)
                self.assertEqual((d["row_tag"], d["key"], d["columns"]), (claim["row"], claim["key"], claim["columns"]))
        got = reply(Q, [{"passage": 9, "row": "R1", "key": "x", "columns": []}], ps, route="s1")  # only the fact route
        self.assertNotIn("row_tag", got["dropped"][0])

    @patch.dict(os.environ, ON)
    def test_prose_facts_keep_the_quote_form_and_the_number_check(self):
        ps, prose = [BVP], "NOTE *1. When the PWR-LED is flashing rapidly"
        bad = {"text": "The PWR-LED flashes 98765 times.", "passage": 1, "quote": prose}
        self.assertTrue(reply("BVP PWR-LED?", [bad], ps)["dropped"][0]["reason"].startswith("numbers not in quote"))
        good = {"text": "NOTE *1 applies when the PWR-LED is flashing rapidly.", "passage": 1, "quote": prose}
        got = reply("BVP PWR-LED?", [good], ps)
        self.assertEqual(got["status"], "answer")
        self.assertNotIn("row", got["claims"][0])

    @patch.dict(os.environ, ON)
    def test_a_quote_form_table_fact_prints_the_row_c_binds(self):
        """W1 beneath C: the model quoting a tagged row (tag copied or not) gets that row printed, not its sentence and
        not the number check; a line C cannot tag keeps the path before W1."""
        ps = [SW2]
        t = tag_of(ps, 1, "dev-ss", 246)
        for quote in (D_ROW, f"[{t}] {D_ROW}"):
            with self.subTest(quote=quote):
                got = reply(Q, [{"text": "軸 1 的 ID 為 9。", "passage": 1, "quote": quote}], ps)
                self.assertEqual(got["status"], "answer")
                self.assertEqual(got["claims"][0]["row"]["line"], 246)
                self.assertNotIn("row_tag", got["claims"][0])
                self.assertIn("｜軸 1 ID=5｜", got["reply"])
                self.assertNotIn("ID 為 9", got["reply"])
        got = reply("型號？", [{"text": "產品別是 DEV。", "passage": 1, "quote": "|①|產品別|DEV : DEV 系列雙驅直流無刷馬達驅動器|"}],
                    [DEVSS])
        self.assertEqual(got["claims"][0]["row"]["line"], 23)  # the headerless row, as C binds it

    @patch.dict(os.environ, ON)
    def test_s1_and_reason_routes_never_read_a_row_fact(self):
        ps = [SW2]
        cl = row(ps, 1, "dev-ss", 246, "5", ["軸 1 ID"])
        got = reply(Q, [cl], ps, route="s1")
        self.assertEqual(got["status"], "abstain")
        self.assertIsInstance(mvp4.check(dict(cl), ps, Q), str)

    @patch.dict(os.environ, ON)
    def test_marked_rows_and_their_notes(self):
        cases = [  # (passage, doc, line, question, in reply, not in reply)
            (AFS, "afs-ss-en", 65, "AFSDR-U400RT current?", ["Model=AFSDR-U400RT*", "MOQ"], []),
            (AFS, "afs-ss-en", 64, "AFSDR-U400RQ current?", ["Model=AFSDR-U400RQ"], ["MOQ", "U400RT"]),
            (BVP, "bvp-ss-en", 85, "BVP PWR-LED?", ["PWR-LED (Green)", "NOTE *1. When the PWR-LED is flashing rapidly"], []),
            (BVP, "bvp-ss-en", 86, "BVP STA-LED?", ["STA-LED (Orange)"], ["NOTE *1", "PWR-LED"]),
            (DEVCOM, "dev-com-zh", 465, "DEV 4603h 範圍？", ["4603h", "-32767 ~ +32768"], []),
        ]
        for p, doc, line, q, has, hasnt in cases:
            with self.subTest(doc=doc, line=line):
                ps = [p]
                r = mvp4.row_at(doc, line)[0]
                tab = mvp4.row_tables(doc)[r["table"]]
                got = reply(q, [row(ps, 1, doc, line, r["key"], [tab["header"][0]])], ps)
                self.assertEqual(got["status"], "answer")
                self.assertEqual(got["claims"][0]["row"]["line"], line)
                for x in has:
                    self.assertIn(x, got["reply"])
                for x in hasnt:
                    self.assertNotIn(x, got["reply"])
        self.assertIn("注意：手冊此處印 -32767 ~ +32768", reply("DEV 4603h 範圍？", [
            row([DEVCOM], 1, "dev-com-zh", 465, mvp4.row_at("dev-com-zh", 465)[0]["key"], ["範圍"])], [DEVCOM])["reply"])

    @patch.dict(os.environ, ON)
    def test_numbered_header_names_are_accepted(self):
        doc = "oms2-ss"
        tab = next(t for t in mvp4.row_tables(doc).values() if t["header"] and t["header"][:2] == ["Model", "Model"])
        p = next(c for c in CHUNKS if c["doc_id"] == doc and any(
            mvp4.src_lines(doc)[i][2].strip() in c["text"] for i in tab["rows"]))
        tags = mvp4.row_tags([p])[0]
        t, ls = next(((t, ls) for t, (d, ls) in tags.items() if ls[0] in tab["rows"]), (None, None))
        self.assertIsNotNone(t)
        key = mvp4.row_at(doc, ls[0], c=True)[0]["key"]
        for cols in (["Model"], ["Model (2)"]):
            with self.subTest(cols=cols):
                got = reply("OMS2 model?", [{"passage": 1, "row": t, "key": key, "columns": cols}], [p])
                self.assertEqual(got["status"], "answer")


class OneOwner(unittest.TestCase):
    """B4: a row fact has no model sentence; every consumer of the checked claim reads the printed row."""

    @patch.dict(os.environ, ON)
    def test_consumers(self):
        import flow
        import reason
        import truth_check
        ps = [SW2]
        row5 = row(ps, 1, "dev-ss", 246, "5", ["軸 1 ID"])
        row3 = row(ps, 1, "dev-ss", 245, "3", ["軸 1 ID"])
        fact = reply(Q, [row5], ps)
        for how, cls, vs in [("lenient", [row5], ["partial"]), ("strict", [row5, row3], ["partial", "yes"])]:
            with self.subTest(how=how):
                verdict = json.dumps(dict(verdicts=[dict(index=i, verdict=v) for i, v in enumerate(vs, 1)]))
                got = truth_check.apply(Q, reply(Q, [dict(c) for c in cls], ps), lambda *a: verdict, how)
                self.assertEqual(got["truth"]["status"], "ok")
                self.assertIn("ID=5", got["reply"])
        rendered = mvp4.render("zh", fact["claims"])
        with patch.object(reason, "generate_samples", return_value=[{}]):
            step = reason.reasoning(Q, None, [], ["dev"], use_only_manual=True, verified_claims=fact["claims"])
        for text in (rendered, fact["claims"][0]["text"], step["reply"], flow.messages(Q, fact)[-1]["content"],
                     flow.ask(None, Q, fact=fact, ctl=dict(next="finish", reason=""))["reply"]):
            self.assertIn("ID=5", text)
            self.assertNotIn("ID=3", text)
        self.assertEqual(fact["claims"][0]["quote"], "5 6 0 1")  # the source row, not a model sentence

    @patch.dict(os.environ, ON)
    def test_a_model_supplied_row_dict_is_never_trusted(self):
        fake = {"doc": "dev-ss", "line": 246, "pairs": [["軸 1 ID", "9"]], "title": "x"}
        got = reply(Q, [{"text": "軸 1 的 ID 為 9。", "passage": 1, "quote": D_ROW, "row": fake}], [SW2])
        self.assertNotIn("ID=9", got["reply"])
        self.assertIn("｜軸 1 ID=5｜", got["reply"])  # the row code binds the quote to (W1 beneath C)
        self.assertIsNot(got["claims"][0]["row"], fake)
        got = reply("BVP?", [{"text": "9 LEDs.", "passage": 1, "quote": "NOTE *1. When the PWR-LED is flashing rapidly",
                              "row": fake}], [BVP])
        self.assertEqual(got["status"], "abstain")  # not a table line: no row, and the number check drops it


if __name__ == "__main__":
    unittest.main()
