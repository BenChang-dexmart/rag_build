"""Deploy-1 33(h): curate.py de-identification and the candidate file. Synthetic text only.
Run: deploy/.venv/bin/python -m pytest deploy/tests/test_curate.py"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import unittest

from deploy import curate
from deploy.config import StateRootRefused, Config
from deploy.tests.test_docgap import new_cfg, req, write_days

NAMES = ["王小明", "Alice Chen", "陳大文"]


class TestDeidentify(unittest.TestCase):
    def test_33h_deidentify(self):
        text = ("王小明 asks: email alice.chen@example.com.tw or bob+x@corp.io, 手機 0912-345-678 / 0912345678, "
                "市話 (02) 2345-6789 及 02-2345-6789, 0223456789, intl +886 912 345 678, +1-415-555-0132, "
                "身分證 A123456789, see https://intra.example.com/x?y=1 and www.example.org; cc Alice Chen, alice chen, 陳大文. "
                "pji57 PJI-78 pji106 0x6041 3046h 60cb0020h 01-23 p01.23 byte 2f 60 60 00 10 00 00 00 cob 0x581 sdo 601h")
        out = curate.deidentify(text, NAMES)
        for s in ("王小明", "alice.chen@", "bob+x@", "0912-345-678", "0912345678", "2345-6789", "0223456789",
                  "+886 912", "415-555", "A123456789", "https://", "www.example.org", "Alice Chen", "alice chen", "陳大文"):
            self.assertNotIn(s, out, s)
        for s in ("pji57", "PJI-78", "pji106", "0x6041", "3046h", "60cb0020h", "01-23", "p01.23",
                  "2f 60 60 00 10 00 00 00", "0x581", "601h"):
            self.assertIn(s, out, s)
        for m in ("[電子郵件]", "[電話]", "[身分證號]", "[網址]", "[姓名]"):
            self.assertIn(m, out)


class TestCandidates(unittest.TestCase):
    def setUp(self):
        self.cfg, self.tmp = new_cfg()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_22_candidate_masked_and_labelled_outside_git(self):
        day = dt.date(2026, 10, 20)
        write_days(self.cfg, {day: [req("c1", day, "u9", question="問 0x6041 call 0912-345-678 Name u9", display="Name u9")]})
        c = curate.add(self.cfg, "c1", "L3")
        self.assertNotIn("0912-345-678", c["masked_question"])
        self.assertNotIn("Name u9", c["masked_question"])
        self.assertIn("0x6041", c["masked_question"])
        c = curate.label(self.cfg, "c1", "PASS", ["canopen-secA-c1"], "synthetic key")
        self.assertEqual(c["status"], "labelled_human_checked")
        p = self.cfg.curation / "candidates.jsonl"
        self.assertEqual(p.stat().st_mode & 0o777, 0o600)
        self.assertEqual(json.loads(p.read_text())["gold_chunk_ids"], ["canopen-secA-c1"])
        with self.assertRaises(StateRootRefused):
            curate.load_candidates(Config(state=curate.__file__ and __import__("pathlib").Path(curate.__file__).parent / "x"))


if __name__ == "__main__":
    unittest.main()
