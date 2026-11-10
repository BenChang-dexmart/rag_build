"""Synthetic differential checks for the offline counter; no sealed inputs."""
import contextlib
import copy
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import count_errors as C


class OfflineCounter(unittest.TestCase):
    def setUp(self):
        self.citation = patch.object(C.M, "cite_of", return_value=("manual", 7, 7))
        self.citation.start()
        self.addCleanup(self.citation.stop)
        self.strict, _ = C.without_neighbouring_line()

    def check(self, text, quote, passage, question=""):
        claim = {"text": text, "quote": quote, "passage": 1}
        chunks = [{"doc_id": "manual", "pages": [7, 7], "text": passage}]
        normal = C.M.check(copy.deepcopy(claim), chunks, question)
        strict = self.strict(copy.deepcopy(claim), chunks, question)
        return normal, strict

    def test_ablation_removes_only_neighbouring_line_path(self):
        on, off = self.check("Use 31 V", "| Alpha |", "| Alpha |\n| Beta | 31 V |")
        self.assertEqual(on, ("manual", 7, 7))
        self.assertTrue(off.startswith("numbers not in quote:"))
        self.assertIsNot(C.M.check, self.strict)

    def test_other_acceptance_paths_survive_ablation(self):
        cases = [
            ("Value 0080h", "Value 80h", "Value 80h", ""),
            ("Value 31 V", "Alpha | 31VDC", "| Alpha | omitted | 31 VDC |", ""),
            ("Value 31 V", "Alpha", "Alpha", "What happens at 31 V?"),
            ("Model 17 value 31 V", "| voltage | 31 V |", "| Model 17 | value |\n|---|---|\n| voltage | 31 V |", ""),
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assertEqual(self.check(*args), (("manual", 7, 7), ("manual", 7, 7)))

    def test_rejections_are_preserved(self):
        for args in (("Use 31 V", "Missing", "Other"), ("Heading", "# Heading", "# Heading")):
            on, off = self.check(*args)
            self.assertIsInstance(on, str)
            self.assertEqual(on, off)

    def test_twins_require_same_product_and_two_languages(self):
        metadata = {"a": {"product_id": "p", "language": "zh"},
                    "b": {"product_id": "p", "language": "en"},
                    "c": {"product_id": "q", "language": "en"}}
        self.assertEqual(C.twin_pairs([{"cite": [x]} for x in ("a", "b", "c")], metadata), [(0, 1)])

    def test_numeric_screen_preserves_sign_and_equates_hex(self):
        self.assertEqual(C.numbers("080h 0x80 00000080h"), C.numbers("128"))
        self.assertNotEqual(C.numbers("-20 to 45"), C.numbers("20 to 45"))
        self.assertEqual(C.numbers("CN7 has 2 units"), C.numbers("2"))

    def test_row_association_and_split_row_continuation(self):
        chunks = [{"doc_id": "manual", "text": "| Alpha | 31 V |\n| Beta | 37 V |"}]
        claim = {"passage": 1, "quote": "Alpha", "quote_extra": "Beta 37 V", "text": "Value 37 V"}
        different, basis, _, _ = C.different_table_row(claim, chunks)
        self.assertTrue(different)
        self.assertEqual(basis, "different_table_row")
        claim["quote_extra"] = "Alpha 31 V"
        self.assertFalse(C.different_table_row(claim, chunks)[0])
        # Same key, different physical line: a split citation is required.
        chunks[0]["text"] = "| Alpha | first | |\n| Alpha | | 37 V |"
        claim.update(quote="first", quote_extra="Alpha 37 V")
        self.assertTrue(C.different_table_row(claim, chunks)[0])
        with patch.object(C.M, "cite_of", return_value=("manual", 7, 8)):
            self.assertEqual(C.different_table_row(claim, chunks)[:2],
                             (False, "same_logical_row_across_page_break"))

    def test_prose_supplement_is_not_a_different_table_row(self):
        chunks = [{"doc_id": "manual", "text": "| Alpha | safe |\n## Connector CN3"}]
        claim = {"passage": 1, "quote": "safe", "quote_extra": "## Connector CN3", "text": "CN3 is safe"}
        self.assertEqual(C.different_table_row(claim, chunks)[:2], (False, "heading_or_prose_supplement"))

    def test_sealed_exception_never_emits_input_details(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            argv = ["counter", "--sealed", "--answers", str(path / "answers.jsonl"),
                    "--questions", str(path / "questions.jsonl"), "--review", str(path / "review.json"),
                    "--out", str(path / "counts.json")]
            output = io.StringIO()
            with patch.object(sys, "argv", argv), patch.object(C, "analyse", side_effect=ValueError("PRIVATE")), \
                    contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                with self.assertRaises(SystemExit) as caught:
                    C.main()
            self.assertNotIn("PRIVATE", str(caught.exception))
            self.assertNotIn("PRIVATE", output.getvalue())
            self.assertFalse((path / "counts.json").exists())


if __name__ == "__main__":
    unittest.main()
