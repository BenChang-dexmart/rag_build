"""Fact-2 claim checks: synthetic evidence only, no model or index writes."""
import itertools
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import mvp4 as M


class ClaimCheck(unittest.TestCase):
    def setUp(self):
        self.cite = patch.object(M, "cite_of", return_value=("manual", 7, 7))
        self.cite.start()
        self.addCleanup(self.cite.stop)

    def check(self, text, quote, passage=None, question="", headings=()):
        claim = {"text": text, "passage": 1, "quote": quote}
        chunks = [{"doc_id": "manual", "pages": [7, 7], "text": passage if passage is not None else quote,
                   "section_headings": list(headings)}]
        return M.check(claim, chunks, question), claim

    def test_hex_leading_zeros_both_directions(self):
        for a, b in itertools.product(("0080h", "080h", "80h", "0x0080", "0x80"), repeat=2):
            with self.subTest(claim=a, quote=b):
                result, _ = self.check("Set " + a, "Value " + b)
                self.assertEqual(result, ("manual", 7, 7))

    def test_hex_zero_and_letter_digits(self):
        for a, b in (("0000h", "0h"), ("0x0000", "0x0"), ("00A0h", "0a0h"), ("0x00AB", "0xab")):
            with self.subTest(claim=a, quote=b):
                self.assertEqual(self.check("Set " + a, "Value " + b)[0], ("manual", 7, 7))

    def test_hex_whole_token_and_different_values(self):
        for a, b in (("80h", "180h"), ("0080h", "0180h"), ("0x0080", "0x180"),
                     ("0080h", "x80h"), ("0080h", "80h1"), ("0080h", "80")):
            with self.subTest(claim=a, quote=b):
                self.assertTrue(self.check("Set " + a, "Value " + b)[0].startswith("numbers not in quote"))

    def test_the_number_of_an_interface_or_protocol_name_is_not_a_value(self):
        # demo 2026-12-21: 'EV 系列驅動器的 RS-485 通訊最多可連接 14 台設備。' was dropped for 485
        quote = "| 連接台數 | 最多 14 台 |"
        page = "RS485 / CiA-301 / DS402 / RS-232\n" + quote
        for text in ("EV 的 RS-485 通訊最多可連接 14 台設備。", "EV 的 RS485 最多連接 14 台。", "CiA 301 通訊最多 14 台。",
                     "DS402 最多 14 台。", "RS 232 最多 14 台。"):
            self.assertEqual(self.check(text, quote, page)[0], ("manual", 7, 7), text)
        self.assertEqual(self.check("RS-485 最多 14 台。", quote, quote, question="EV 的 RS485 最多掛幾台")[0], ("manual", 7, 7))
        for text, passage in (("RS-485 最多 14 台。", quote), ("CiA 402 最多 14 台。", page),  # the name is printed nowhere
                              ("RS-485 最多 32 台。", page), ("RS-485 為 485 bps，最多 14 台。", page),
                              ("最多 485 台。", page), ("RS-4851 最多 14 台。", page), ("RS-485.5 最多 14 台。", page)):
            self.assertTrue(str(self.check(text, quote, passage)[0]).startswith("numbers not in quote"), text)

    def test_a_name_is_not_exempt_when_the_quote_prints_another_one(self):
        # review 2026-12-21, AFS spec sheet p. 9: CN6 is the RS-232 port, CN5 the RS485 one
        page = "## CN5 RS485 Communication Connector\n## CN6 RS232Communication Connector\n| CN6 | External Device RS-232 |\n| CN5 | RS485 Signal(+) |\n| CN3 | CANopen |"
        for text, quote in (("CN6 接 RS-485。", "| CN6 | External Device RS-232 |"), ("CN6 接 RS-485。", "CN6 RS232Communication Connector"),
                            ("CN3 接 RS-485。", "| CN3 | CANopen |")):
            # (a number the question itself writes passes by the older rule for restated numbers, unchanged here)
            self.assertNotEqual(self.check(text, quote, page)[0], ("manual", 7, 7), text + quote)
        self.assertEqual(self.check("CN5 接 RS-485。", "| CN5 | RS485 Signal(+) |", page)[0], ("manual", 7, 7))
        self.assertEqual(M.without_names("CN5 接 RS-232。", "| CN5 | RS485 Signal(+) |", page), "CN5 接 RS-232。")  # not exempt

    def test_hex_does_not_exempt_decimal_occurrence(self):
        self.assertTrue(self.check("Set 0x0080 and 0080", "Value 0x80")[0].startswith("numbers not in quote"))

    def test_table_cells_skip_cells_and_keep_source_span(self):
        passage = "| Alarm | code | 48 V | omitted | 30 VDC | end |"
        result, claim = self.check("Alarm at 30 VDC", r"Alarm \| 48 V \| 30 VDC", passage)
        self.assertEqual(result, ("manual", 7, 7))
        self.assertEqual(claim["quote"], "Alarm code 48 V omitted 30 VDC")

    def test_table_whitespace_and_units(self):
        for quote in ("| Alarm | 48VDC | 30v |", "Alarm | 48 V | 30 VDC"):
            with self.subTest(quote=quote):
                result, _ = self.check("Alarm at 30 VDC", quote, "| Alarm | code | 48 V | 30 VDC |")
                self.assertEqual(result, ("manual", 7, 7))

    def test_table_cells_out_of_order(self):
        result, _ = self.check("Alarm", "Alarm | 30 VDC | 48 V", "| Alarm | 48 V | 30 VDC |")
        self.assertEqual(result, "quote not in passage")

    def test_table_cells_on_different_lines(self):
        # The extra cell also prevents the legacy contiguous match across a newline.
        result, _ = self.check("Alarm", "Alarm | 30 VDC", "| Alarm | code |\n| 30 VDC |")
        self.assertEqual(result, "quote not in passage")

    def test_table_cells_whole_tokens_and_no_fuzzy_match(self):
        for quote in ("Alarm | 80h", "Alarm | 24 V", "Alarms | 180h", "Alarm | 240 VAC"):
            with self.subTest(quote=quote):
                result, _ = self.check("Alarm", quote, "| Alarm | code | 180h | 240 VDC |")
                self.assertEqual(result, "quote not in passage")

    def test_single_cell_and_prose_do_not_gain_skipping(self):
        for quote in ("| Alarm at 30 VDC |", "Alarm at 30 VDC"):
            self.assertEqual(self.check("Alarm", quote, "Alarm activates at 30 VDC")[0], "quote not in passage")

    def test_existing_verbatim_and_ellipsis_matches_unchanged(self):
        for quote, expected in (("| Alarm | code | 30 VDC |", "| Alarm | code | 30 VDC |"),
                                ("Alarm ... 30 VDC", "Alarm code 30 VDC")):
            result, claim = self.check("Alarm at 30 VDC", quote, "| Alarm | code | 30 VDC |")
            self.assertEqual(result, ("manual", 7, 7))
            self.assertEqual(claim["quote"], expected)

    def test_heading_still_rejected(self):
        self.assertEqual(self.check("Alarm", "# Alarm | 30 V", "# Alarm code 30 V")[0], "quote is a heading")

    def test_heading_dimension_digit_runs(self):
        for quote in ("## 17.11 Dimensions 180x77x22mm", "17.11 Dimensions 180x77x22mm"):
            with self.subTest(quote=quote):
                self.assertEqual(self.check("Dimensions: 180 x 77 x 22 mm", quote,
                                            "## 17.11 Dimensions 180x77x22mm")[0], ("manual", 7, 7))

    def test_heading_section_number_is_not_a_value(self):
        for prefix in ("3.3", "17.11", "3", "3.3.1"):
            with self.subTest(prefix=prefix):
                self.assertEqual(self.check(prefix + " V", "## " + prefix + " Wiring")[0], "quote is a heading")

    def test_heading_checks_every_claim_number(self):
        for text in ("Dimensions 180x78x22mm", "Dimensions 180 x 77 x 23 mm", "Voltage 3.3 V"):
            with self.subTest(text=text):
                self.assertEqual(self.check(text, "## 3.3 Dimensions 180x77x22mm")[0], "quote is a heading")
        self.assertEqual(self.check("Voltage 3.3 V", "## 17.11 Voltage 3.3 V")[0], ("manual", 7, 7))

    def test_heading_strips_all_leading_section_numbers(self):
        for heading, claim in (
                ("## 4 4. Multi-drive control protocol", "Multi-drive control protocol supports up to 4 drives"),
                ("## 3.4.6 3.4.6 Wiring", "Voltage 3.4 V"),
                ("## 10.3 10.3 3. Encoder Motor 1 Speed Control", "Encoder motor 1 speed control is mode 3")):
            with self.subTest(heading=heading):
                self.assertEqual(self.check(claim, heading)[0], "quote is a heading")
        self.assertEqual(M.heading_numbers("## 4 4. Voltage 24 V"), {"24"})

    def test_heading_identifiers_do_not_supply_values(self):
        for token, number in (("CN3", "3"), ("RS485", "485"), ("M5", "5"), ("X5", "5")):
            with self.subTest(token=token):
                self.assertEqual(self.check(number + " V", "## " + token + " pin assignment")[0], "quote is a heading")
                self.assertEqual(self.check(token + " pin assignment", "## " + token + " pin assignment")[0], "quote is a heading")
        self.assertEqual(M.heading_numbers("## CN3 Power DC24V"), {"24"})

    def test_heading_without_numeric_claim_stays_rejected(self):
        self.assertEqual(self.check("Wiring", "## 3.3 Wiring")[0], "quote is a heading")

    def test_spaced_identifier_supported_in_each_allowed_context(self):
        for pair, compact in (("CiA 402", "cia402"), ("FC 03", "fc03"), ("FC 03h", "fc03h")):
            for context in ("quote", "question", "headings"):
                with self.subTest(pair=pair, context=context):
                    kwargs = {"question": "Use " + compact} if context == "question" else {}
                    if context == "headings": kwargs["headings"] = ["Protocol " + compact]
                    quote = "Protocol " + compact if context == "quote" else "Protocol supported"
                    result, claim = self.check("Use " + pair, quote, **kwargs)
                    self.assertEqual(result, ("manual", 7, 7))
                    self.assertNotIn("quote_extra", claim)

    def test_spaced_identifier_elsewhere_in_passage_cannot_supply_number(self):
        result, claim = self.check("Bit 7", "Bit 5", "Bit 5\nBit 7")
        self.assertTrue(result.startswith("numbers not in quote"))
        self.assertNotIn("quote_extra", claim)

    def test_heading_pair_cannot_override_conflicting_quote(self):
        for quote in ("Method 2: Positive Limit Switch", "mEtHoD2: Positive Limit Switch"):
            with self.subTest(quote=quote):
                result, claim = self.check("Use Method 1 for homing", quote,
                                           quote + "\nMethod 1: other procedure", headings=("6.5.1 Method 1",))
                self.assertTrue(result.startswith("numbers not in quote"))
                self.assertNotIn("quote_extra", claim)

    def test_question_or_quote_pair_still_counts_with_conflict(self):
        for quote, question in (("Method 2: limit switch", "Use Method 1"),
                                ("Method 1 or Method 2", "")):
            with self.subTest(quote=quote, question=question):
                self.assertEqual(self.check("Use Method 1", quote, question=question)[0], ("manual", 7, 7))

    def test_spaced_identifier_requires_whole_pair(self):
        for headings in (("Bit 70",), ("XBit7",), ("Bit 5; channel 7",)):
            with self.subTest(headings=headings):
                result, _ = self.check("Bit 7", "Bit 5", headings=headings)
                self.assertTrue(result.startswith("numbers not in quote"))

    def test_spaced_identifier_keeps_other_number_occurrences_checked(self):
        for text in ("Use CiA 402 at 24 V", "Use CiA 402 and decimal 402"):
            with self.subTest(text=text):
                result, _ = self.check(text, "Protocol supported", headings=("CiA 402",))
                self.assertTrue(result.startswith("numbers not in quote"))

    def test_spaced_quantity_keeps_numeric_unit_check(self):
        result, _ = self.check("Use 24 V", "Power 48 V", question="Use24")
        self.assertTrue(result.startswith("numbers not in quote"))

    def test_ordinary_prose_keeps_numeric_neighbouring_line_fallback(self):
        result, claim = self.check("Capacity is 128", "Capacity limit", "Capacity limit\nMaximum: 128")
        self.assertEqual(result, ("manual", 7, 7))
        self.assertEqual(claim["quote_extra"], "Maximum: 128")

    def test_fact4_switches_restore_baseline_checks(self):
        with patch.object(M, "FACT4_HEADING", False):
            self.assertEqual(self.check("24 V", "## Power 24 V")[0], "quote is a heading")
        with patch.object(M, "FACT4_IDENTIFIER", False):
            result, _ = self.check("Use CiA 402", "Protocol supported", headings=("CiA 402",))
            self.assertTrue(result.startswith("numbers not in quote"))


class SectionAndPlural(unittest.TestCase):
    """docs/briefs/2026-11-25/final1_drop_diag.md: fix A (the cited passage's own section heading) and fix C (13 bit
    in the question, 13 bits in the claim)."""
    ROW = "| 1A01h | TPDO2 Mapping | 03h | 304A0510h |"
    PDO = "9.2.2.1 當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時, PDO Mapping 如下"

    def setUp(self):
        self.cite = patch.object(M, "cite_of", return_value=("manual", 7, 7))
        self.cite.start()
        self.addCleanup(self.cite.stop)

    def check(self, text, quote, passage=None, question="", headings=(), title=None, chunks=None, n=1):
        claim = {"text": text, "passage": n, "quote": quote}
        chunk = {"doc_id": "manual", "pages": [7, 7], "text": passage if passage is not None else quote,
                 "section_headings": list(headings)}
        if title is not None:
            chunk["section_title"] = title
        return M.check(claim, chunks or [chunk], question)

    def test_heading_condition_supports_claim(self):
        text = "當參數 09-26 選擇 = 0 時，1A01h 03h 的參考值為 304A0510h。"
        self.assertEqual(self.check(text, self.ROW, headings=(self.PDO,)), ("manual", 7, 7))
        self.assertEqual(self.check(text, self.ROW, title=self.PDO), ("manual", 7, 7))  # section_title alone

    def test_heading_does_not_supply_other_values(self):
        for text in ("當參數 09-26 選擇 = 2 時，參考值為 304A0510h。", "當參數 09-27 選擇 = 0 時，參考值為 304A0510h。",
                     "當參數 9-26 選擇 = 0 時，參考值為 304A0510h。"):
            with self.subTest(text=text):
                self.assertTrue(self.check(text, self.ROW, headings=(self.PDO,)).startswith("numbers not in quote"))

    def test_hex_heading_does_not_supply_its_digits(self):
        result = self.check("CiA 607 模式下設定 Index 3001h。", "Index = 3001h", headings=("3.5 物件 Polarity(607Eh)替代方案",))
        self.assertTrue(result.startswith("numbers not in quote"))
        # a heading's hex literal names the section; it is not a value the claim may borrow, whole or in pieces
        for text, heading in (("物件 607Eh 不支援，改設 Index 3001h。", "3.5 物件 Polarity(607Eh)替代方案"),
                              ("CiA 607 模式下設定 Index 3001h。", "3.5 物件 Polarity(607E)替代方案"),
                              ("模式 0 下設定 Index 3001h。", "4.1 物件 0x6060"),
                              ("模式 6060 下設定 Index 3001h。", "4.1 物件 0x6060"),
                              ("TPDO 1 設定 Index 3001h。", "5.2 TPDO 1A00"),
                              ("功能碼 03h，Index 3001h。", "2.3.1 讀取寄存器 (03h)")):
            with self.subTest(text=text, heading=heading):
                self.assertTrue(self.check(text, "Index = 3001h", headings=(heading,)).startswith("numbers not in quote"))

    def test_merged_title_strips_every_section_number(self):
        title = "2.3 Modbus 功能碼 > 2.3.1 讀取寄存器 (03h)"
        for text in ("回應延遲為 2.3 秒，Index 3001h。", "第 2.3.1 項，Index 3001h。", "功能碼 03h，Index 3001h。"):
            with self.subTest(text=text):
                self.assertTrue(self.check(text, "Index = 3001h", title=title).startswith("numbers not in quote"))
        merged = "9.2.2 PDO Mapping > " + self.PDO  # the condition in a later segment still counts
        self.assertEqual(self.check("當參數 09-26 選擇 = 0 時，1A01h 03h 的參考值為 304A0510h。", self.ROW, title=merged),
                         ("manual", 7, 7))

    def test_section_numbers_are_not_values(self):
        for text in ("TPDO1 第 3 個為 60640020h。", "TPDO1 第 16 個為 60640020h。"):
            with self.subTest(text=text):
                result = self.check(text, "| 1A00h | 03h | 60640020h |", headings=("16.3 3. CIA402 CAN PDO Mapping",))
                self.assertTrue(result.startswith("numbers not in quote"))

    def test_spaced_names_in_heading_are_not_values(self):
        result = self.check("參數 402-26 = 1。", "Value 1", headings=("16.2 2. CiA 402 EtherCAT PDO Mapping",))
        self.assertTrue(result.startswith("numbers not in quote"))

    def test_heading_cannot_override_conflicting_identifier(self):
        result = self.check("Bit 7 is set", "Bit 5 is set", headings=("當模式 = 7 時",))
        self.assertTrue(result.startswith("numbers not in quote"))

    def test_other_passage_heading_is_not_used(self):
        cited = {"doc_id": "manual", "pages": [7, 7], "text": self.ROW, "section_headings": ["9.2 PDO"]}
        other = {"doc_id": "other", "pages": [9, 9], "text": "| x |", "section_headings": [self.PDO]}
        result = self.check("當參數 09-26 選擇 = 0 時，參考值為 304A0510h。", self.ROW, chunks=[cited, other])
        self.assertTrue(result.startswith("numbers not in quote"))

    def test_plural_unit_restates_question(self):
        quote = "| 080h | CiA301 | Sync 同步報文 | Yes |"
        for text, question in (("11 bits 的 SYNC ID 為 080h。", "11 bit ID 的 SYNC 是多少？"),
                               ("11 bit 的 SYNC ID 為 080h。", "11 bits ID 的 SYNC 是多少？")):
            with self.subTest(text=text):
                self.assertEqual(self.check(text, quote, question=question), ("manual", 7, 7))
        for text, question in (("29 bits 的 SYNC ID 為 080h。", "11 bit ID 的 SYNC 是多少？"),
                               ("11 ms 的 SYNC ID 為 080h。", "11 m 的 SYNC？")):
            with self.subTest(text=text):
                self.assertTrue(self.check(text, quote, question=question).startswith("numbers not in quote"))


class ExistingChecks(unittest.TestCase):
    def test_mvp4_self_checks(self):
        M.demo()


class FlaggedRevision(unittest.TestCase):
    def setUp(self):
        self.tag = "[中英版不一致：zh p1 = 32 registers；en p1 = 16 registers]"
        self.sources = {}
        for target, kwargs in (
                ("src_lines", {"side_effect": lambda doc: self.sources[doc]}),
                ("pages_of", {"return_value": {1: "32 registers 16 registers"}}),
                ("titles", {"return_value": {"dev-com-zh": "Chinese", "dev-com-en": "English"}}),
                ("rulings", {"return_value": []})):
            mock = patch.object(M, target, **kwargs)
            mock.start()
            self.addCleanup(mock.stop)
        M.table_rows.cache_clear()
        self.addCleanup(M.table_rows.cache_clear)

    def response(self, older_flag="", newer_flag="", winner=True):
        chunks, claims = [], []
        for doc, value, flag in (("dev-com-zh", "32 registers", older_flag),
                                 ("dev-com-en", "16 registers", newer_flag)):
            raw = "| Limit | " + value + " " + self.tag + flag + " |"
            self.sources[doc] = [(1, M.mvp_index.ws(raw), raw)]
            chunks.append({"doc_id": doc, "text": raw, "pages": [1, 1]})
            claims.append({"text": "Limit " + value + ".", "quote": value, "passage": len(chunks)})
        return M.answer({"question": "What is the limit?"},
                        {"text": json.dumps({"status": "answer", "claims": claims if winner else claims[:1]})}, chunks)

    def test_flag_on_older_row_drops_old_claim_and_notices_winner(self):
        for flag in ("手冊不一致", "手冊疑似錯誤", "待確認"):
            with self.subTest(flag=flag):
                result = self.response(older_flag="[" + flag + "：32 registers]")
                self.assertEqual([c["text"] for c in result["claims"]], ["Limit 16 registers."])
                self.assertEqual([c["text"] for c in result["dropped"]], ["Limit 32 registers."])
                self.assertEqual(result["dropped"][0]["reason"], "superseded by kept winning-revision claim")
                self.assertEqual(len(result["claims"][0]["revision_notices"]), 1)
                self.assertIn("the Chinese edition gives", result["reply"])

    def test_flagged_old_claim_stays_without_winner(self):
        result = self.response(older_flag="[手冊不一致：32 registers]", winner=False)
        self.assertEqual(len(result["claims"]), 1)
        self.assertEqual(result["dropped"], [])

    def test_newer_flag_keeps_both_claims(self):
        for flag in ("手冊疑似錯誤", "待確認"):
            with self.subTest(flag=flag):
                result = self.response(older_flag="[手冊不一致：32 registers]",
                                       newer_flag="[" + flag + "：16 registers]")
                self.assertEqual(len(result["claims"]), 2)
                self.assertEqual(result["dropped"], [])

    def test_pair_ruling_keeps_both_claims(self):
        ruling = {"state": "VERIFIED_DOCUMENT_FACT", "en": "Reviewed value", "zh": "審核值"}
        with patch.object(M, "ruling", side_effect=lambda doc, page, kind, note, line:
                          ruling if kind == "中英版不一致" else None):
            result = self.response(older_flag="[手冊不一致：32 registers]")
        self.assertEqual(len(result["claims"]), 2)
        self.assertEqual(result["dropped"], [])


class RecheckIndex(unittest.TestCase):
    def test_cli_uses_selected_index_and_preserves_default(self):
        for option, expected in (([], M.retrieve.INDEX), (["--index", "/tmp/synthetic-index"], Path("/tmp/synthetic-index"))):
            with self.subTest(option=option), patch.object(sys, "argv", ["mvp4.py", "recheck", *option]), \
                    patch.object(M.retrieve.benchmark, "CHUNKS"), patch.object(M, "recheck") as recheck:
                M.main()
                recheck.assert_called_once()
                self.assertEqual(M.retrieve.benchmark.CHUNKS, expected / "chunks.jsonl")



class PrintedReading(unittest.TestCase):
    """Operator 2026-11-23: a corrected misprint keeps its [原印 X，依 … 修正] note in the evidence the answer model
    reads, and a quote matches whether it gives the corrected value or the printed one."""
    ROW = "| 04-01 ~ 04-04 | ACC Time | 0400h ~ 0403h | 4000h ~ 4003h[原印 4000h ~ 4004h，依英文版修正] |"

    def test_chunk_text_keeps_the_note(self):
        import ingest
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "x.md").write_text("## ACC\n\n| ID | Name | EEP | RAM |\n|---|---|---|---|\n" + self.ROW + "\n", "utf-8")
            (d / "product_registry.json").write_text(json.dumps({"products": {"x": {"aliases": ["X1"]}}}), "utf-8")
            entry = {"doc_id": "x", "product_id": "x", "version": "v1", "title": "X", "markdown": "x.md", "is_current": True,
                     "enabled": True, "format": "docling", "repeated_headings": [], "audience": "internal",
                     "doc_type": "communication_manual", "language": "en"}
            (d / "corpus.json").write_text(json.dumps({"documents": [entry]}), "utf-8")
            ingest.ingest(d / "corpus.json", d / "out")
            chunks = [json.loads(x) for x in (d / "out" / "chunks.jsonl").read_text("utf-8").splitlines()]
        self.assertTrue(any("4003h[原印 4000h ~ 4004h，依英文版修正]" in c["text"] for c in chunks))

    def check(self, claim_text, quote):
        chunks = [{"doc_id": "manual", "pages": [7, 7], "text": self.ROW, "section_headings": []}]
        with patch.object(M, "cite_of", return_value=("manual", 7, 7)):
            return M.check({"text": claim_text, "passage": 1, "quote": quote}, chunks)

    def test_quote_with_the_corrected_value_passes(self):
        self.assertEqual(self.check("RAM 4000h ~ 4003h.", "0400h ~ 0403h | 4000h ~ 4003h"), ("manual", 7, 7))

    def test_quote_with_the_printed_value_passes(self):
        self.assertEqual(self.check("RAM 4000h ~ 4004h as printed.", "0400h ~ 0403h | 4000h ~ 4004h"), ("manual", 7, 7))

    def test_quote_with_another_value_fails(self):
        self.assertEqual(self.check("RAM 4000h ~ 4005h.", "0400h ~ 0403h | 4000h ~ 4005h"), "quote not in passage")

    def test_printed_reading(self):
        r = M.retrieve.printed_reading  # note shapes from corpus_v3/src (2026-11-23)
        for line, want in (
                ("Torque slope (6087h)[原印 60B7h，依 p148 修正]", "Torque slope (60B7h)"),
                ("| 工作溫度 | 0 ~ 40 ℃[原印 -20 ~ 45 ℃，依 p5 修正] |", "| 工作溫度 | -20 ~ 45 ℃ |"),
                ("| 9[原印 8，依 p3 修正] | XH2- |", "| 8 | XH2- |"),
                ("| 外部指令訊號OFFSET對應的轉速（偏移轉速）[原印 「OFFSET對英」「偏移轉素」，依下一行修正] |",
                 "| 外部指令訊號OFFSET對英的轉速（偏移轉素） |"),
                ("| 3 | 當 EBRAKE 為 ON[原印 當 BRAKE 為 ON，依英文版修正]，馬達處於制動剎車狀態。 |",
                 "| 3 | 當 BRAKE 為 ON，馬達處於制動剎車狀態。 |"),
                ("| 609Ah | Acceleration/Deceleration[原印 Deceleration，依中文版修正] |", "| 609Ah | Deceleration |"),
                ("| 0408h ~<br>040Bh[原印 0404h ~ 0407h，依 M2 編排修正] |", "| 0404h ~ 0407h |"),
                ("| 3D0Dh<br>3D1Dh[原印 3D1Ch，依 RAM = EEP + 3C00h 修正] |", "| 3D0Dh<br>3D1Ch |"),
                ("| F : 24~70VDC[原印 20~70VDC，依新版規格書修正] |", "| F : 20~70VDC |"),
                ("| 15 | CTRL+ | 控制電源輸入(24~70VDC)[原印 20~70VDC，依新版規格書修正] | - |",
                 "| 15 | CTRL+ | 控制電源輸入(20~70VDC) | - |")):
            with self.subTest(line=line):
                self.assertEqual(r(line), want)
        self.assertEqual(M.mvp_index.ws(self.ROW), "04-01 ~ 04-04 ACC Time 0400h ~ 0403h 4000h ~ 4003h")

    def test_settled_notes_stay_in_text_and_do_not_break_quotes(self):
        for row, quote in (("| R+ | Connect to a resistor more than 5 ohm, 40W[依新版規格書 p2：5 Ω 以上、至少 60 W、依慣量而定] (actual rating may be larger). |",
                            "more than 5 ohm, 40W (actual rating may be larger)."),
                           ("Max 跟 Min 需在範圍內 ( -255 ~ 255 )[截圖印 Limit ±256；操作員 2026-11-23 確認範圍 -255~255]",
                            "Max 跟 Min 需在範圍內 ( -255 ~ 255 )")):
            with self.subTest(row=row):
                chunks = [{"doc_id": "manual", "pages": [7, 7], "text": row, "section_headings": []}]
                with patch.object(M, "cite_of", return_value=("manual", 7, 7)):
                    self.assertEqual(M.check({"text": "As printed.", "passage": 1, "quote": quote}, chunks), ("manual", 7, 7))
                self.assertNotIn("[", M.mvp_index.ws(row))
        row = "| R+ | 連接大於 5 歐姆、50W[依新版規格書 p2：5 Ω 以上、至少 60 W、依慣量而定] 的電阻。 |"
        chunks = [{"doc_id": "manual", "pages": [7, 7], "text": row, "section_headings": []}]
        with patch.object(M, "cite_of", return_value=("manual", 7, 7)):
            for claim, quote in (("至少 60 W。", "5 Ω 以上、至少 60 W"), ("50W。", "連接大於 5 歐姆、50W 的電阻"),
                                 ("至少 60 W。", "依新版規格書 p2：5 Ω 以上、至少 60 W、依慣量而定"),
                                 ("至少 60 W。", "[依新版規格書 p2：5 Ω 以上、至少 60 W、依慣量而定]")):
                self.assertEqual(M.check({"text": claim, "passage": 1, "quote": quote}, chunks), ("manual", 7, 7))

    def test_quote_across_lines_in_either_reading(self):
        text = "| 2 | TXD | Drive RS232 TXD[原印 Drive RS232 RXD，依中文版修正] | O |\n| 3 | RXD | Drive RS232 RXD | I |"
        e = {"doc_id": "d", "page": 7}
        c = {"doc_id": "d", "pages": [7, 7], "text": text}
        for quote, ok in (("2 TXD Drive RS232 TXD O 3 RXD", True), ("2 TXD Drive RS232 RXD O 3 RXD", True),
                          ("Drive RS232 TXD O Drive RS232 RXD O", False)):  # never the two readings joined
            with self.subTest(quote=quote):
                self.assertEqual(bool(M.mvp_index.matches(c, e | {"text": quote})), ok)


class NewerSpecNotice(unittest.TestCase):
    """PM 2026-11-23 (pm_pending.md decision 4): a claim that states the old printed regen-resistor wattage next to an
    R3 [依新版規格書 …] note gets the newer spec sheet's value as a notice; the current 60 W gets none. Real corpus_v3 src."""
    ZH, EN = (next(e["notice"][lg] for e in M.page_conflicts() if e["field"] == "回生電阻") for lg in ("zh", "en"))

    def notes(self, lg, text, quote, doc, page):
        return M.notes(lg, {"text": text, "quote": quote, "cite": [doc, page, page]})

    def test_old_wattage_gets_the_notice(self):
        for lg, text, quote, doc, page, want in (
                ("en", "Use a resistor over 5 ohm, 40W.", "Connect to a resistor more than 5 ohm, 40W", "dev-um-en", 8, self.EN),
                ("zh", "R+ 接 5 Ω 以上、40W 的電阻。", "Connect to a resistor more than 5 ohm, 40W", "dev-um-en", 8, self.ZH),
                ("zh", "最小額定功率 100W。", "Miniumn power rating : 100W", "dev-um-en", 8, self.ZH),
                ("zh", "R+ 接大於 5 歐姆、50W 的電阻。", "連接大於 5 歐姆、50W", "dev-um-zh", 9, self.ZH),
                ("zh", "回生電阻 50 ~ 100W。", "50 ~ 100W", "dev-ss", 5, self.ZH),  # the note stands alone under the figure line
                ("zh", "回生電阻 R>=5ohm、50 ~ 100W。", "R>=5ohm 50 ~ 100W", "dev-ss", 5, self.ZH)):  # quote across lines
            with self.subTest(doc=doc, quote=quote, lg=lg):
                self.assertEqual(self.notes(lg, text, quote, doc, page), [want])

    def test_current_value_and_other_cells_get_none(self):
        for text, quote, doc, page in (
                ("最小額定功率 60W。", "最小額定功率：60W", "dev-um-zh", 9),  # 60 W is what the new spec sheet gives
                ("至少 60 W。", "依新版規格書 p2：5 Ω 以上、至少 60 W、依慣量而定", "dev-um-en", 8),
                ("調節最大電流 12A。", "調節最大電流：12A", "dev-um-zh", 9),  # same row, another value
                ("Shunt max current 12A.", "Shunt regulation max current: 12A", "dev-um-en", 8)):
            with self.subTest(quote=quote):
                self.assertEqual(self.notes("zh", text, quote, doc, page), [])



class ComputedRelease(unittest.TestCase):
    """c2 (Fable 2026-11-24): a written formula from quote / question numbers that recomputes is kept; nothing else."""
    Q = "Node ID 為 0x05 時，RPDO1 與 EMCY 的 CAN-ID 是多少？"
    QUOTE = "RPDO1 | 200h + Node-ID"

    def setUp(self):
        self.cite = patch.object(M, "cite_of", return_value=("manual", 7, 7))
        self.cite.start()
        self.addCleanup(self.cite.stop)

    def check(self, text, quote=QUOTE, question=Q, other=None, passage=None):
        claim = {"text": text, "passage": 1, "quote": quote}
        chunks = [{"doc_id": "manual", "pages": [7, 7], "text": passage or quote, "section_headings": []}]
        if other:
            chunks.append({"doc_id": "manual", "pages": [7, 7], "text": other, "section_headings": []})
        return M.check(claim, chunks, question), claim

    def test_address_and_unit_conversion_are_kept_and_marked(self):
        for text, quote, question in (
                ("RPDO1 的 CAN-ID = 200h + 0x05 = 0x205。", self.QUOTE, self.Q),
                ("RPDO1 COB-ID: 0x200 + 5 = 205h.", self.QUOTE, "Node ID 5: RPDO1 COB-ID?"),
                ("預設值 7300 × 0.01 V = 73 V。", "05-11 | 過電壓回復 | 7300 | 0.01V", "過電壓回復預設幾伏？"),
                ("1 / 3 = 0.33 rev.", "1 count = 1/3 rev", ""),
                ("RPDO1 COB-ID (0x200 + 5 = 0x205).", self.QUOTE, "Node ID 5: RPDO1 COB-ID?"),
                ("7300 × 0.01 V = 73 VDC。", "05-11 | 過電壓回復 | 7300 | 0.01V", "")):
            with self.subTest(text=text):
                result, claim = self.check(text, quote, question)
                self.assertEqual(result, ("manual", 7, 7))
                self.assertEqual(len(claim["computed"]), 1)

    def test_counterexamples_stay_dropped(self):
        for text, other in (
                ("RPDO1 的 CAN-ID 為 0x205。", None),  # result with no formula
                ("RPDO1 的 CAN-ID = 0x200 + 0x05 = 0x206。", None),  # recomputed value differs
                ("RPDO1 的 CAN-ID = 0x200 + 0x06 = 0x206。", None),  # operand in neither quote nor question
                ("RPDO2 的 CAN-ID = 0x300 + 0x05 = 0x305。", "RPDO2 | 300h + Node-ID"),  # operand only in another passage
                ("RPDO1 的 CAN-ID = 0x200 + 0x05 = 0x205，上限 127。", None),  # correct formula plus a stray number
                ("RPDO1 的 CAN-ID = 0x200 + 0x05 = 0x205.5。", None),  # a hex result must be an exact integer
                ("CAN-ID = 0x200 + 0x05 = 0x205，0x80 + 0x05 = 0x85。", None),  # every formula must recompute
                ("0x200 / 0 = 0x205", None)):
            with self.subTest(text=text):
                result, claim = self.check(text, other=other)
                self.assertTrue(result.startswith("numbers not in quote"), result)
                self.assertNotIn("computed", claim)

    def test_review_counterexamples_stay_dropped(self):
        # reviewer round 1: parameter numbers, signs, unit changes, small decimals, thousands separators
        for text, quote in (("參數 05-03 = 2 s。", "| 05-03 | 加速時間 | 10 s |"),
                            ("溫度 −20 + 60 = 80 °C。", "範圍 −20 °C，溫升 60 °C"),
                            ("溫度 20 + 60 = 80 °C。", "範圍 −20 °C，溫升 60 °C"),
                            ("週期 2 × 0.5 ms = 1 s。", "週期 0.5 ms，2 次"),
                            ("5 / 10000 = 0.005 mm。", "導程 5 mm，每轉 10000 pulses"),
                            ("3 × 2 = 6,000 rpm。", "1,000 rpm 3 2"),
                            # reviewer round 2: a spaced leading minus, a unit only on the result, a rounded-away zero
                            ("溫度 - 20 + 60 = 80 °C。", "範圍 -20 °C ~ 60 °C，20 %"),
                            ("溫度 − 20 + 60 = 80 °C。", "範圍 − 20 °C ~ 60 °C，20 %"),
                            ("2 × 0.5 = 1 s。", "週期 0.5 ms，2 次"),
                            ("1 / 1000 = 0 mm。", "導程 1 mm，1000 pulses")):
            with self.subTest(text=text):
                result, claim = self.check(text, quote, "")
                self.assertTrue(result.startswith("numbers not in quote"), result)
                self.assertNotIn("computed", claim)

    def test_decimal_results_round_to_two_places(self):
        quote = "| 7301 | 0.01V |"
        self.assertEqual(self.check("7301 × 0.01 V = 73.01 V", quote, "")[0], ("manual", 7, 7))
        self.assertTrue(self.check("7301 × 0.01 V = 73.02 V", quote, "")[0].startswith("numbers not in quote"))
        self.assertTrue(self.check("7301 × 0.01 V = 73 V", quote, "")[0].startswith("numbers not in quote"))

    def test_claims_that_already_pass_are_unchanged(self):
        result, claim = self.check("RPDO1 的 CAN-ID 是 200h + Node-ID。")
        self.assertEqual(result, ("manual", 7, 7))
        self.assertNotIn("computed", claim)

    def test_real_predefined_connection_rows(self):
        # constructed claims on the canopen-zh predefined connection set rows (the dev_g3 Node ID 0x05 question shape)
        src = (M.ROOT / "corpus_v3" / "src" / "canopen-zh.md").read_text("utf-8").splitlines()
        rpdo1 = next(x for x in src if "(200h+Node ID)" in x and "RPDO1" in x)
        emcy = next(x for x in src if "(080h+Node ID)" in x)
        passage = rpdo1 + "\n" + emcy
        for text, quote, kept in (("RPDO1 的 CAN-ID = 200h + 0x05 = 205h。", rpdo1, True),
                                  ("EMCY 的 CAN-ID = 080h + 0x05 = 0x085。", emcy, True),
                                  ("EMCY 的 CAN-ID = 080h + 0x05 = 0x205。", emcy, False),  # wrong row's result
                                  ("RPDO1 的 CAN-ID = 080h + 0x05 = 0x085。", rpdo1, False),  # operand from the other row
                                  ("RPDO1 的 CAN-ID 為 205h。", rpdo1, False)):
            with self.subTest(text=text):
                claim = {"text": text, "passage": 1, "quote": quote.replace("<br>", " ")}
                result = M.check(claim, [{"doc_id": "canopen-zh", "pages": [7, 7], "text": passage}], self.Q)
                self.assertEqual(result == ("manual", 7, 7), kept, result)

    OVP = "05-10 | Over voltage | 0509h | 4109h | OVP alarm trigger voltage.<br>1500 ~ 9000 (0.01V) | 8500 | C | S/D/P"

    def test_a_unit_conversion_in_words_is_kept_and_marked(self):
        # host records 2026-12-23T23:32:50: the first sentence was dropped, its twin with 8500 × 0.01 V = 85 V was kept
        time, amp = "03-14 | Limit time | 0 ~ 1000 (0.1 s) | 300 | C", "Tq limit | 0 ~ 5000 (0.01A) | 1250 | C"
        for text, quote, formula in (
                ("參數 05-10（過電壓保護）的預設值為 8500，單位為 0.01V，換算後為 85 V。", self.OVP, "8500 × 0.01V = 85 V"),
                ("過電壓保護預設 85V（8500，單位 0.01 V）。", self.OVP, "8500 × 0.01V = 85V"),
                ("預設值 8500（0.01V），即 85.0 VDC；設定範圍 1500 ~ 9000。", self.OVP, "8500 × 0.01V = 85.0 VDC"),
                ("The default of 05-10 is 8500 in units of 0.01 V, which converts to 85 V.", self.OVP, "8500 × 0.01V = 85 V"),
                ("Over voltage defaults to 85 V (stored value 8500, unit 0.01V).", self.OVP, "8500 × 0.01V = 85 V"),
                ("The unit is 0.01V, so the default value of 8500 corresponds to 85 V.", self.OVP, "8500 × 0.01V = 85 V"),  # req 154
                ("單位 0.01V，預設值 8500 換算後為 85 V。", self.OVP, "8500 × 0.01V = 85 V"),
                ("單位 0.01V，預設值 8500 對應 85 V。", self.OVP, "8500 × 0.01V = 85 V"),
                ("預設值 300，單位 0.1 s，也就是 30 s。", time, "300 × 0.1 s = 30 s"),
                ("預設值 25，單位 0.1 s，即 2.5 s。", "04-01 | Duty 0 到 100% 的時間 | 2 ~ 100 (1=0.1 s) | 25 | A", "25 × 0.1 s = 2.5 s"),  # 100% is no step
                ("預設 1250，單位 0.01A，等於 12.5 A。", amp, "1250 × 0.01A = 12.5 A")):
            with self.subTest(text=text):
                result, claim = self.check(text, quote, "dev 過壓報警是幾伏")
                self.assertEqual(result, ("manual", 7, 7))
                self.assertEqual([x["formula"] for x in claim["computed"]], [formula])
                self.assertEqual(claim["text"], text)

    def test_other_unit_conversions_in_words_stay_dropped(self):
        ovp, said = self.OVP, "預設值為 8500，單位為 0.01V，換算後為 85 V"
        for why, text, quote in (
                ("wrong product", said.replace("85 V", "850 V"), ovp),
                ("wrong product", said.replace("85 V", "8.5 V"), ovp),
                ("wrong product", "The default is 8500 in units of 0.01 V, which is 850 V.", ovp),
                ("rounded", "預設值為 8512，單位為 0.01V，約 85.1 V。", ovp.replace("8500", "8512")),
                ("step not in the quote", said, ovp.replace("0.01V", "")),
                ("another step in the quote", said, ovp.replace("0.01V", "0.1V")),
                ("stored value not in the quote", said, ovp.replace("8500", "7300")),
                ("stored value of the question only", said, ovp.replace("8500", "")),
                ("step not in the claim", "預設值為 8500，換算後為 85 V。", ovp),
                ("stored value not in the claim", "預設值為 85 V（單位 0.01V）。", ovp),
                ("another unit", said.replace("85 V", "85 A"), ovp),
                ("another unit", said.replace("85 V", "85 VAC"), ovp),
                ("unit prefix", said.replace("85 V", "85000 mV"), ovp),
                ("the result has a rate unit", said.replace("85 V", "85 V/s"), ovp),
                ("the step has a rate unit", said, ovp.replace("0.01V", "0.01V/s")),
                ("two steps", said, "0.01V / 2Hz / 0.1% | 8500"),
                ("two steps", said, "Analog: Unit 0.01V<br>Pulse Unit 10us | 8500"),
                ("two steps", said, "limit time 0.1sec, level 0.01V | 8500"),
                ("two rows with a step", said, ovp + "\n05-11 | Recover<br>1500 ~ 9000 (0.01V) | 7300"),
                ("stored value of another row", said, "05-11 | 1500 ~ 9000 (0.01V) | 7300\n02-01 | Max speed | 8500"),
                ("percent", "預設 100，單位 0.1%，即 10%。", "Duty | 0 ~ 1000 (0.1%) | 100 | C"),
                ("range end as the default", "預設值為 9000，單位為 0.01V，換算後為 90 V。", ovp),
                ("range end as the default", "The default is 1500 in units of 0.01V, that is 15 V.", ovp),
                ("range end as the default", "預設值為 9000，單位為 0.01V，換算後為 90 V。", ovp.replace("~", "to")),
                ("range end as the default", "預設值為 9000，單位為 0.01V，換算後為 90 V。", ovp.replace("~", "至")),
                ("default as a range end", "範圍 1500 ~ 85 V，設定值 8500，單位 0.01V。", ovp),
                ("the parameter number as a stored value", "參數 05-10，單位 0.01V，即 0.1 V。", ovp),
                ("negative", "預設 -500，單位 0.01V，即 -5 V。", "Offset | (0.01V) | -500"),
                ("negative", "預設 500，單位 0.01V，即 5 V。", "Offset | (0.01V) | -500"),
                ("negative", said.replace("85 V", "-85 V"), ovp),
                ("thousands separator", "預設 8500，單位 0.01V，即 1,085 V。", ovp),
                ("correct, plus another number", said + "，上限 95 V。", ovp),
                ("correct, plus a converted range end", said + "，最高 9000 即 90 V。", ovp),
                ("correct, plus a wrong formula", said + "，8500 × 0.01V = 86 V。", ovp)):
            with self.subTest(why=why, text=text):
                result, claim = self.check(text, quote, "預設值 8500 是幾伏？")
                self.assertTrue(isinstance(result, str) and result.startswith("numbers not in quote"), result)
                self.assertNotIn("computed", claim)

    def test_a_result_with_a_sign_a_limit_or_a_longer_unit_stays_dropped(self):
        # review 2026-12-24: the first eight passed, each for a stored 8500 (0.01V)
        said = "參數 05-10（過電壓保護）的預設值為 8500，單位為 0.01V，換算後為 85 V。"
        for result_ in ("－85 V", "‑85 V", "‐85 V", "負 85 V", "minus 85 V", "10^85 V", "≦85 V", "＜85 V", "﹣85 V", "負值 85 V", "negative 85 V",
                        "≧85 V", "＞85 V", "＋85 V", "≈85 V", "小於等於 85 V", "1，085 V", "1:85 V", "85 V AC", "85 V rms", "85 V 交流", "85 V每秒", "85 V per second",
                        "85.00000000000000000000000000000001 V", "84.99999999999999999999999999999999 V"):
            with self.subTest(result=result_):
                result, claim = self.check(said.replace("85 V", result_), self.OVP.replace("(0.01V)", "(1=0.01V)"), "dev 過壓報警是幾伏")
                self.assertTrue(isinstance(result, str) and result.startswith("numbers not in quote"), result)
                self.assertNotIn("computed", claim)
        for text in (said.replace("8500", "－8500"), said.replace("8500", "負 8500"), said.replace("0.01V", "－0.01V"), said.replace("換算後為", "不是")):
            with self.subTest(text=text):
                self.assertIsInstance(self.check(text, self.OVP, "dev 過壓報警是幾伏")[0], str)

    def test_the_stored_value_is_the_default_cell_of_the_manual_row(self):
        # review 2026-12-24: a quote cut inside the range or inside the default, and numbers of other cells, passed as the default
        src = lambda doc, key: next(x for x in (M.ROOT / "corpus_v3" / "src" / f"{doc}.md").read_text("utf-8").splitlines() if x.startswith(f"| {key} "))
        ovp, bvp, rgn = src("dev-com-en", "05-10"), src("bvp-com-zh", "05-10"), src("dev-um-zh", "05-11")
        dec, acc, amp = src("ev-ss-zh", "04-09~04-16"), src("ev-com-en", "04-01 to 04-08"), src("bvp-com-en", "4609h")
        cut = lambda row, a: row[row.index(a):]
        for why, text, quote, row, kept in (
                ("whole row", "預設值為 8500，單位為 0.01V，換算後為 85 V。", ovp, ovp, True),
                ("cut inside the range, right value", "預設值為 8500，單位為 0.01V，換算後為 85 V。", cut(ovp, "9000 (0.01V)"), ovp, True),
                ("cut inside the range", "預設值為 9000，單位為 0.01V，換算後為 90 V。", cut(ovp, "9000 (0.01V)"), ovp, False),
                ("cut inside the range", "05-10 的預設值為 9000，單位為 0.01V，換算後為 90 V。", cut(bvp, "9000 (0.01V)"), bvp, False),
                ("cut on both sides", "預設值為 9000，單位為 0.01V，換算後為 90 V。", "9000 (0.01V)", ovp, False),
                ("cut on both sides", "過電壓恢復點為 9000，單位 0.01V，即 90 V。", "9000（0.01V）", rgn, False),
                ("cut inside the default", "預設值為 85，單位 0.01V，即 0.85 V。", "1500 ~ 9000 (0.01V) | 85", ovp, False),
                ("speed of the description", "參數 04-09 的減速時間預設值為 3000，單位 0.1 s，換算後為 300 s。", dec, dec, False),
                ("the row's default", "參數 04-09 的減速時間預設值為 10，單位 0.1 s，換算後為 1.0 s。", dec, dec, True),
                ("No. 7", "加速時間預設 7，單位 0.1s，即 0.7 s。", acc, acc, False),
                ("register index", "平均電流為 10，單位 0.1A，即 1 A。", amp, amp, False)):
            with self.subTest(why=why, text=text):
                result, claim = self.check(text, quote, "", passage=row)
                self.assertEqual("computed" in claim, kept, result)
                self.assertEqual(not isinstance(result, str), kept, result)

    def test_a_row_with_two_stored_values_or_two_rows_converts_nothing(self):
        said, row = "預設值為 8500，單位為 0.01V，換算後為 85 V。", "| 05-10 | Over voltage | 1500 ~ 9000 (0.01V) | 8500 | C |"
        self.assertIn("computed", self.check(said, row, "")[1])
        for why, quote, passage in (
                ("minimum, maximum and default in cells", "| 05-10 | (0.01V) | 1500 | 9000 | 8500 |", None),
                ("default, minimum and maximum in cells", "| 05-10 | (0.01V) | 8500 | 1500 | 9000 |", None),
                ("the quote leaves out the step", "8500 | C", row),
                ("the quote leaves out the stored value", "1500 ~ 9000 (0.01V)", row),
                ("a step outside brackets", "| 05-10 | error below 0.01V | 8500 | C |", None),
                ("the row has a second step the quote leaves out", "(0.01V) | 8500", row.replace("Over voltage", "after 0.1 s")),
                ("the quote fits two rows with other defaults", "1500 ~ 9000 (0.01V)", row + "\n" + row.replace("8500", "7300")),
                ("two rows in one quote", row + " " + row.replace("05-10", "05-11"), None)):
            with self.subTest(why=why):
                self.assertNotIn("computed", self.check(said, quote, "預設值 8500 (0.01V) 是幾伏？", passage=passage)[1])

    def test_formula_parsing_ignores_ranges_pins_and_parameter_numbers(self):
        for text in ("bit 0-1 設成 01", "A1 (Pin 12) 與 GND (Pin 7)", "參數 03-01 與 03-02", "24-48 VDC",
                     "05-03 = 2", "03-01=2"):
            with self.subTest(text=text):
                self.assertEqual(M.formulas(text), [])


def printed_row(doc, start):
    return next(x for x in (M.ROOT / "corpus_v3" / "src" / f"{doc}.md").read_text("utf-8").splitlines() if x.startswith(start))


class RowUnit(unittest.TestCase):
    """PM 2026-12-24 (W3): a stored value said without a unit gets the one its manual row prints."""
    M1 = ('| 05-10 | 過電壓保護點 | 0509h | 4109h | OVP 警報觸發電壓（應設定高於過電壓恢<br>復） 。<br>1500～6300（0.01V）[中英版不一致：zh p4 = 1500～6300 (0.01V); '
          'default 6300；en p4 = 1,500–63,000 (0.01V); default "63 00"] | 6300 | C | S/D/P |')
    AFS = "| 02-02 | Analog input gain | Sets the speed command per 1 VDC of the analog input. | 0 ~ 10000 r/min perV | 813 |"
    DEV = printed_row("dev-com-zh", "| 03-05 ~")  # 03-05 ~ 03-08: 0 ~ 1000 (1=0.01%), 100; the user manual prints [0.1%] too
    TWO = "| 02-05 | Analog / Pulse input gain | 0204h | 3E04h | A1: 0 ~ 10,000 r/min per V<br>PFM: 0 ~ 10,000 r/min per 200Hz | 708 | C | S |"

    def answer(self, question, texts, *rows, doc="dev-com-zh", page=20, **kw):
        """rows: one for every text, or one for all; the quote is the row."""
        rows = rows * len(texts) if len(rows) == 1 else rows
        out = {"status": "answer", "answer_type": "concise", "claims": [{"text": t, "passage": 1, "quote": r} for t, r in zip(texts, rows)]}
        passage = {"doc_id": doc, "chunk_id": doc + ":x", "pages": [page, page], "section_title": "", "text": "\n".join(dict.fromkeys(rows))}
        with patch.object(M, "cite_of", return_value=(doc, page, page)):
            return M.answer({"question": question}, {"text": json.dumps(out)}, [passage], **kw)

    def test_the_unit_of_the_row_is_added_after_the_number(self):
        for question, text, row, doc, page, want in (
                ("What's the default over-voltage protection point (05-10) on the M1 drive?", "The default value for 05-10 on the M1 drive is 6300.", self.M1,
                 "m1-um-zh", 4, "The default value for 05-10 on the M1 drive is 6300 (unit printed in the same manual row: 0.01V)."),
                ("AFS 的輸入增益（02-02）出廠值是多少？", "AFS 的輸入增益（參數 02-02）出廠值為 813。", self.AFS,
                 "afs-ss-en", 14, "AFS 的輸入增益（參數 02-02）出廠值為 813（手冊同一列印的單位：r/min perV）。"),
                ("DEV 的 Duty No.1（參數 03-06）出廠設定值是多少？", "DEV 的 Duty No.1（參數 03-06）出廠設定值為 100。", self.DEV,
                 "dev-com-zh", 20, "DEV 的 Duty No.1（參數 03-06）出廠設定值為 100（手冊同一列印的單位：1=0.01%）。"),
                ("DEV 02-03 預設多少", "參數 02-03 為保留參數，預設值 1000，模式為 C，生效為 S/D。", "| 02-03 | 調加/減速時間上限<br>(保留參數) | 0202h | 3E02h | 設定上限(單位 ms) | 1000 | C | S/D |",
                 "dev-com-zh", 21, "參數 02-03 為保留參數，預設值 1000（手冊同一列印的單位：ms），模式為 C，生效為 S/D。"),
                ("DEV 03-06 預設多少", "預設值為 100。設定範圍為 0 ~ 1000", self.DEV,
                 "dev-com-zh", 20, "預設值為 100（手冊同一列印的單位：1=0.01%）。設定範圍為 0 ~ 1000")):
            with self.subTest(text=text):
                got = self.answer(question, [text], row, doc=doc, page=page)
                self.assertEqual(got["claims"][0]["text"], want)
                self.assertTrue(got["reply"].startswith(want + "（"), got["reply"])  # desk.split finds the claim in its line

    def test_the_other_unit_the_manuals_print_stands_beside_the_added_one(self):
        """page_conflicts.json lists it: 1=0.01% in one place, [0.1%] in another. One factor alone would be half the truth."""
        for doc, page, start, text, place in (
                ("dev-com-zh", 20, "| 03-05 ~", "DEV 的 03-05 預設值為 100。", ("dev-um-zh", 24)),
                ("dev-com-zh", 20, "| 03-05 ~", "DEV 的 Duty No.1（參數 03-06）出廠設定值為 100。", ("dev-um-zh", 24)),
                ("dev-com-en", 20, "| 03-05 ~", "The default value of 03-05 on the DEV is 100.", ("dev-um-en", 24)),
                ("m1-um-zh", 14, "| 03-05 ~", "M1 的 03-08 預設值為 100。", ("m1-um-zh", 20))):
            with self.subTest(text=text):
                got = self.answer(text, [text], printed_row(doc, start), doc=doc, page=page)
                line, note = got["reply"].split("\n")
                self.assertRegex(line, r"100（手冊同一列印的單位：1=0\.01%）|100 \(unit printed in the same manual row: 1 ?= ?0\.01%\)")
                self.assertIn(M.where(M.lang(text), doc, page, page), line)
                self.assertIn("0 to 1000 [0.1%]", note)
                self.assertIn(M.titles()[place[0]], note)
                self.assertRegex(note, rf"第 {place[1]} 頁|p\. {place[1]}\b")
                # a further step prints the claim of the server's body again: the text, the pages and the quote
                again = {k: got["claims"][0][k] for k in ("text", "quote", "cite")}
                self.assertEqual(M.render(M.lang(text), [again], "concise"), got["reply"])
        with patch.object(M, "UNIT_SAID", {"zh": "", "en": ""}):  # without the unit the sentence states no factor, and no note is due
            self.assertNotIn("[0.1%]", self.answer("DEV 03-05", ["DEV 的 03-05 預設值為 100。"], self.DEV)["reply"])

    def test_a_range_that_differs_in_its_limits_alone_adds_no_note(self):
        """EV 04-01 starts at 1 on one page and at 2 on another; both print 1=0.1 s, and the sentence states no limit."""
        row = printed_row("ev-ss-zh", "| 04-01")
        got = self.answer("EV 04-01 預設多少", [f"EV 的 04-01 預設值為 {M.printed_unit(next(iter(M.cells_of(row, row))))[0]}。"], row, doc="ev-ss-zh", page=9)
        self.assertRegex(got["reply"], r"單位：1=0\.1 ?s）")
        self.assertNotIn("設定範圍", got["reply"])

    def test_two_products_with_one_row_both_get_the_unit(self):
        rows = {doc: printed_row(doc, "| 05-10") for doc in ("dev-com-zh", "bvp-com-zh")}
        self.assertEqual(len({c for x in rows.values() for c in M.cells_of(x, x)}), 1)
        texts = ["DEV 的 05-10 預設值為 8500。", "BVP 的 05-10 預設值為 8500。"]
        out = {"status": "answer", "answer_type": "detailed",
               "claims": [{"text": t, "passage": i, "quote": x} for i, (t, x) in enumerate(zip(texts, rows.values()), 1)]}
        passages = [{"doc_id": d, "chunk_id": d + ":x", "pages": [24, 24], "section_title": "", "text": x} for d, x in rows.items()]
        with patch.object(M, "cite_of", side_effect=lambda c, *a, **k: (c["doc_id"], *c["pages"])):
            got = M.answer({"question": "DEV 和 BVP 的 05-10 預設值各是多少？"}, {"text": json.dumps(out)}, passages)
        self.assertEqual([c["text"] for c in got["claims"]], [t[:-1] + "（手冊同一列印的單位：0.01V）。" for t in texts])
        self.assertEqual([c["cite"][0] for c in got["claims"]], list(rows))

    def test_nothing_is_added(self):
        x2, pin = "| 06-03 | X2 | 0: NC<br>1: FWD<br>8: ALM-RST | 8 |", "| 13 | STO1 | 馬達斷電 1(5~30VDC) |"
        bits = printed_row("dev-com-zh", "| 05-15 ")
        for why, texts, row in (
                ("the unit is said", ["預設值為 6300（0.01 V）。"], self.M1), ("the unit is said", ["預設值為 6300，單位為 0.01V。"], self.M1),
                ("said in another sentence", ["05-10 的預設值為 6300。", "05-10 的單位是 0.01V。"], self.M1),
                ("a number with a unit", ["出廠值為 813 r/min。"], self.AFS), ("a number with a unit", ["出廠值為 813 rpm。"], self.AFS),
                ("two units", ["出廠值為 708。"], self.TWO), ("a list of codes", ["預設值為 8。"], x2), ("a pin", ["STO1 的腳位為 13。"], pin),
                ("a range end, not the value", ["設定上限為 1000。"], self.DEV), ("the number of a parameter", ["參數為 05-10。"], self.M1),
                ("the value is not said to be anything", ["最多 100 組。"], self.DEV),
                ("full scale", ["預設值為 100。"], "| 01-01 | Duty (100%) | 100 | C |"), ("models", ["預設值為 5。"], "| 01-01 | 腳位 (A0X,A1X) | 5 | C |"),
                ("a reading aid", ["預設值為 5。"], "| 01-01 | 增益 (類比最大電壓值=4.8VDC) | 5 | C |"),
                ("a limit", ["預設值為 5。"], "| 01-01 | 逾時，Modbus標準最小為1.75ms | 5 | C |"),
                ("two values after the unit", ["預設值為 5。"], "| 01-01 | 0 ~ 10 (0.1 s) | 5 | 7 |"),
                ("two units in one cell", ["預設值為 5。"], "| 01-01 | A: 0 ~ 10 r/min/s, B: 0 ~ 10 r/min | 5 |"),
                ("steps outside brackets", ["預設值為 10。"], "| 02-06 | 0 ~ 200<br>A1: 1=0.01VDC<br>PFM: 1=2Hz | 10 | C |"),
                ("a code of the list", ["預設值為 0。"], "| 09-29 | 0: Off<br>1 ~ 65535: 1 ~ 65535ms | 0 | D |"),
                ("a code of the list", ["預設值為 0。"], "| 02-09 | 0 : 0 ~ 5V<br>1 : 0 ~ 10V | 0 | D |"),
                ("a set value", ["手冊建議參數 02-05 設定為 323。"], "| 02-05 | 0 ~ 10000 r/min | 323 |"),
                ("a bit", ["參數 05-15 的 Bit0 設定為 0 時，代表持續額定輸出。"], bits), ("a bit", ["當 05-15 Bit1 設為 0 且 03-13 設為 0，持續輸出。"], bits),
                ("the unit of 03-13", ["參數 05-15 的預設值為 0。"], bits), ("another parameter", ["參數 03-09 的預設值為 100。"], self.DEV),
                ("the unit in another spelling", ["單位為 0.1 秒，預設值為 600。"], "| 03-15 | 0 ~ 65535 (0.1sec) | 600 | C |")):
            with self.subTest(why=why, texts=texts):
                got = self.answer("DEV 03-06、03-09 的預設值是多少？", texts, row)
                self.assertEqual([c["text"] for c in got["claims"]], texts, got["dropped"])
                self.assertNotIn("同一列印的單位", got["reply"])

    def test_one_row_once_and_every_row_its_own(self):
        other = "| 03-09 | Time | 0 ~ 1000 (1=0.1 s) | 200 | A |"
        got = self.answer("DEV 的預設值是多少？", ["03-05 的預設值為 100。", "Duty 的出廠值為 100。", "03-09 的預設值為 200。"], self.DEV, self.DEV, other)
        self.assertEqual([c["text"] for c in got["claims"]], ["03-05 的預設值為 100（手冊同一列印的單位：1=0.01%）。", "Duty 的出廠值為 100。",
                                                             "03-09 的預設值為 200（手冊同一列印的單位：1=0.1 s）。"])

    def test_the_added_words_change_no_notice_and_no_comparison_of_series(self):
        text = "The default value for 05-10 on the M1 drive is 6300."
        got = self.answer("What is the default of 05-10?", [text], self.M1, doc="m1-um-zh", page=4)["claims"][0]
        self.assertNotEqual(got["text"], text)
        for lg in ("zh", "en"):
            with patch.object(M, "notes", side_effect=lambda lg, cl, keys=None, **_: [cl["text"]]), \
                    patch.object(M, "conflict_notes", side_effect=lambda lg, cl: [cl["text"]]):
                self.assertEqual([n for _, n in M.claim_notices(lg, got)], [text, text])
        for lg in ("zh", "en"):  # 02-10 prints r/min(100%) per V
            self.assertEqual(M.UNIT_ADDED.sub("", "708" + M.UNIT_SAID[lg].format("r/min(100%) per V") + "."), "708.")
        self.assertEqual(self.answer("05-10 預設多少", ["預設值為 6300。"], self.M1, route="s1")["claims"][0]["text"], "預設值為 6300。")


if __name__ == "__main__":
    unittest.main()
