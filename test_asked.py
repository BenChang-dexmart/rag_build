"""How a customer's spelling is read (asked.py), audit 2026-12-21 items 5, 9-17: the audit's inputs and the spellings
that must stay as they were."""
import json
import os
import unittest
from types import SimpleNamespace

os.environ.setdefault("DEXRAG_MVP", "3")
import asked
import hr
import lookup_v3
import mvp4
import reason
import retrieve
import scope
import series_check
from demo import server

RULE = retrieve.Analyzer(retrieve.DEFAULT)
CHUNKS = {c["chunk_id"]: c for c in retrieve.load_chunks()}
ENGINE = SimpleNamespace(rule=RULE)


def exact(question):
    return mvp4.exact(question, RULE.route(question), [], CHUNKS)


# --- item 14 ---
class Item14Parameters(unittest.TestCase):
    def test_other_spellings_find_the_rows_of_the_hyphen_spelling(self):
        want = exact("BVP 04-01 預設值")
        self.assertTrue(want)
        for x in ("０４-０１", "04_01", "０４＿０１", "04－01", "04–01", "04‑01", "04−01", "參數 0401", "參數0401", "P0401", "參數編號：0401"):
            with self.subTest(x):
                self.assertEqual(asked.keys(f"BVP {x} 預設值"), ["04-01"])
                self.assertEqual(exact(f"BVP {x} 預設值"), want)
        self.assertEqual(asked.keys("BVP parameter 0401 default"), ["04-01"])
        self.assertEqual(asked.keys("BVP 0401 這個參數"), ["04-01"])

    def test_joined_digits_alone_or_without_a_row_are_not_a_parameter(self):
        for x in ("BVP 0401", "BVP 0401 是多少", "BVP 參數 9901", "參數設成 0401", "BVP 參數 0401h", "BVP 參數 04015", "參數位址 0401"):
            with self.subTest(x):
                self.assertNotIn("04-01", asked.keys(x))
        self.assertEqual(asked.keys("LC1 參數 1101"), lookup_v3.keys("LC1 參數 1101"))  # no LC1 row 11-01

    def test_dates_ranges_and_values_stay(self):
        for x in ("2026-04-01 出廠", "2026‐04‐01 出廠", "2026_04_01", "04_01_2026", "20260401", "24-05", "24–05 V", "電壓 04–01 V", "2026年04-01"):
            with self.subTest(x):
                self.assertEqual(asked.keys(x), lookup_v3.keys(x))


# --- item 10 ---
class Item10Objects(unittest.TestCase):
    def test_a_bare_object_next_to_a_protocol_word_is_the_object(self):
        for x in ("0X6040", "CANopen 6040 是什麼", "CiA 402 6040", "SDO 讀 6040", "物件 6040", "object 6040", "6040 物件是什麼", "index 6040"):
            with self.subTest(x):
                self.assertEqual(asked.keys(x), ["6040h"])
        self.assertEqual(asked.keys("CANopen 6040 和 6041"), ["6040h", "6041h"])
        self.assertEqual(series_check.verdict("CANopen 物件 1001 是什麼"), series_check.verdict("CANopen 物件 1001h 是什麼"))
        self.assertEqual(series_check.verdict("CANopen 物件 1001 是什麼")["differs"], ["1001h"])

    def test_an_ambiguous_number_is_not_guessed(self):
        for x in ("6040", "1001", "CANopen 1000", "CANopen 心跳設 1000 ms", "CANopen 物件 1000 個", "CANopen 2026 版", "SDO 寫入 1000",
                  "轉速 3000 rpm", "CANopen SDO abort code 0609 0011", "CANopen 0401", "CANopen 9999", "物件 60405", "index 1000 ms"):
            with self.subTest(x):
                self.assertEqual(asked.keys(x), [])


# --- item 11 ---


# --- item 12 ---


# --- item 13 ---


# --- item 15 ---


# --- item 17 ---


# --- item 5 ---


# --- item 16 ---


# --- item 9 ---


if __name__ == "__main__":
    unittest.main()
