"""Fact-Table-1 FT-2 (not merged), CPU: eval/facttable1/ft2.py on rows of the manuals.

  DEXRAG_MVP=3 python3 -m pytest -q eval/facttable1/test_ft2.py"""
from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("DEXRAG_MVP", "3")
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]
import ft2  # noqa: E402
import mvp4  # noqa: E402

CHUNKS = {c["chunk_id"]: c for c in map(json.loads, (ROOT / "index_mvp3" / "chunks.jsonl").read_text("utf-8").splitlines())}


def chunk(doc: str, text: str) -> dict:
    return next(c for c in CHUNKS.values() if c["doc_id"] == doc and text in c["text"])


class FactTable1Columns(unittest.TestCase):
    """Fact-Table-1 FT-2: the column a sentence names, and a default the table states."""

    def test_ft2_default_not_stated_and_column_mismatch(self):
        sw2 = ("Baud rate | Set by SW2:<br>SW2-3 SW2-2 SW2-1 RS-485 Baud-rate (bps)<br>OFF OFF OFF 9600<br>OFF OFF ON 19200"
               "<br>OFF ON OFF 38400<br>OFF ON ON 57600<br>ON OFF OFF 115200")
        cite = ("ev-com-en", 2, 2)
        self.assertEqual(ft2.column_check("The default RS-485 baud rate is 9600 bps (SW2-1, SW2-2, SW2-3 OFF).", sw2, cite),
                         "default not stated")  # do-018: the first line of a switch table is not a default
        self.assertIsNone(ft2.column_check("The RS-485 baud rate is set with SW2-1 to SW2-3.", sw2, cite))
        self.assertEqual(ft2.column_check("RS-232 的鮑率為 9600 bps。", sw2 + " | 115200 bps", cite), "sibling column: RS-232")
        self.assertIsNone(ft2.column_check("RS-232 的鮑率固定為 115200 bps。", sw2 + " | 115200 bps", cite))
        row = "| 09-20 | RS485/CAN Baud-Rate | 0913h | 4513h |"
        self.assertEqual(ft2.column_check("參數 09-20 的 EEP 位址為 4513h。", row, ("dev-com-zh", 28, 28)), "sibling column: EEP")
        self.assertIsNone(ft2.column_check("參數 09-20 的 EEP 位址為 0913h，RAM 位址為 4513h。", row, ("dev-com-zh", 28, 28)))
        spec = "過壓放電電壓 | 73 VDC (可調整)，外接回生電阻依系統電源與慣量而定。"
        self.assertIsNone(ft2.column_check("DEV 出廠的過壓放電電壓為 73 VDC。", spec, ("dev-ss", 1, 9)))  # one value: kept
        self.assertIsNone(ft2.column_check("Sync 的 COB-ID 為 080h。", "| 080h | CiA301 | Sync 同步報文 | Yes |", ("canopen-zh", 1, 200)))

    def test_ft2_v2_packed_hex_default_and_description_numbers(self):
        # decision 3.1: a <= 4-digit hex value byte-aligned inside an 8-digit default (30140010h -> 3014h, 00h) is the
        # default; a description number next to the default does not drop the sentence
        self.assertTrue(ft2._same(("hex", 0x3014, 4), {("hex", 0x30140010, 8)}))
        self.assertTrue(ft2._same(("hex", 0x00, 2), {("hex", 0x30140010, 8)}))
        self.assertFalse(ft2._same(("hex", 0x4001, 4), {("hex", 0x30140010, 8)}))  # at nibble 3: not byte-aligned
        self.assertEqual(ft2.residue("Register (hex) / EEP"), ft2.residue("Register (hex) / RAM"))
        self.assertNotEqual(ft2.residue("Continuous Output Current"), ft2.residue("Max. Output Current"))

    def test_ft2_runs_inside_check_after_the_number_check(self):
        c = chunk("ev-com-en", "Set by SW2")
        claim = {"text": "The default RS-485 baud rate is 9600 bps.", "passage": 1,
                 "quote": "Baud rate | Set by SW2:<br>SW2-3 SW2-2 SW2-1 RS-485 Baud-rate (bps)<br>OFF OFF OFF 9600"}
        self.assertIsInstance(mvp4.check(dict(claim), [c]), tuple)
        self.assertEqual(ft2.check(dict(claim), [c]), "default not stated")


if __name__ == "__main__":
    unittest.main()
