"""Fact-2 claim checks: synthetic evidence only, no model or index writes."""
import itertools
import unittest
from unittest.mock import patch

import mvp4 as M


class ClaimCheck(unittest.TestCase):
    def setUp(self):
        self.cite = patch.object(M, "cite_of", return_value=("manual", 7, 7))
        self.cite.start()
        self.addCleanup(self.cite.stop)

    def check(self, text, quote, passage=None):
        claim = {"text": text, "passage": 1, "quote": quote}
        chunks = [{"doc_id": "manual", "pages": [7, 7], "text": passage if passage is not None else quote}]
        return M.check(claim, chunks), claim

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


class ExistingChecks(unittest.TestCase):
    def test_mvp4_self_checks(self):
        M.demo()


if __name__ == "__main__":
    unittest.main()
