"""Letter case and full width (docs/briefs/2026-12-22/16-letter-case.md): the same question in capitals, small letters,
first letter capital and full width gets the same reading."""
import os
import re
import unittest
from types import SimpleNamespace

os.environ.setdefault("DEXRAG_MVP", "3")
import asked
import desk
import lookup_v3
import retrieve
import scope
import series_check
from demo import server

RULE = retrieve.Analyzer(retrieve.DEFAULT)
ENGINE = SimpleNamespace(rule=RULE)
OMSX = ("OMSX", "omsx", "Omsx", "ＯＭＳＸ", "ｏｍｓｘ")


def named(q):
    return scope.named(asked.names(q), RULE.route(q))


def said(turn, **state):
    return server.resolve_followup_question(turn, state, ENGINE)


class LetterCase(unittest.TestCase):
    def test_1_a_series_is_named_in_any_case(self):
        want = named("OMSX 的 1601h 預設值")
        self.assertIn("series:OMSX", want)
        for x in OMSX:
            with self.subTest(x):
                self.assertEqual(named(f"{x} 的 1601h 預設值"), want)
        chunks = retrieve.load_chunks()
        exact = [(n, re.compile(rx.pattern)) for n, rx, _ in scope._chapters()]
        for c in chunks:  # the manuals' own headings are read as before
            top = (c.get("section_path") or [""])[0]
            self.assertEqual({n for n, rx, _ in scope._chapters() if rx.search(top)}, {n for n, rx in exact if rx.search(top)})

    def test_2_a_follow_up_keeps_the_question_before_it(self):
        for x in OMSX:
            with self.subTest(x):
                got = asked.names(said(f"那 {x} 呢", last="DEV 1601h 預設值是多少？"))
                self.assertEqual(got.upper(), "OMSX 1601H 預設值是多少？")
                for turn in (f"是 {x} 嗎？", f"用 {x} 可以嗎"):
                    self.assertFalse(asked.new_question(turn, "1601h 的預設值是多少？"))

    def test_3_a_signal_name_is_a_question_of_its_own(self):
        for turn in ("ALM-RST 怎麼用？", "alm-rst 怎麼用？", "Alm-Rst 怎麼用？", "ＡＬＭ-ＲＳＴ 怎麼用？", "SPD-OUT 是什麼", "spd-out 是什麼"):
            with self.subTest(turn):
                self.assertTrue(asked.new_question(turn, "參數 01-11 是什麼？"))
        for turn in ("OMS2C-N015RE", "oms2c-n015re", "EVDR-K045CQ 可以嗎", "XYZ-100 可以嗎"):
            with self.subTest(turn):
                self.assertFalse(asked.new_question(turn, "參數 01-11 是什麼？"))

    def test_4_the_reply_to_an_ask_back_brings_the_products_of_the_series(self):
        for x in OMSX:
            with self.subTest(x):
                got = said(x, pending="1601h 的預設值是多少？", candidates=["DEV", "BVP", "OMSX"], inferred=False)
                self.assertEqual(RULE.route(got), ["oms1", "oms2"])

    def test_5_a_range_and_a_list_of_sub_indices_in_capitals(self):
        for q in ("1000h~1004h 是什麼", "DEV 1a00h~1a03h"):
            for x in (q, q.upper(), q.replace("h", "H"), q.translate({c: c + 0xFEE0 for c in (*range(0x30, 0x3A), *range(0x61, 0x7B))})):
                with self.subTest(x):
                    self.assertEqual(asked.keys(x), asked.keys(q))
                    self.assertGreaterEqual(len(asked.keys(x)), 4)
        self.assertEqual(series_check.verdict("1000H~1004H 是什麼"), series_check.verdict("1000h~1004h 是什麼"))
        for x in ("OMS1 1400h sub-index 01h 和 02h", "OMS1 1400H SUB-INDEX 01H 和 02H", "oms1 1400H Sub-Index 01H 和 02H", "OMS1 1400h sub-index ０１Ｈ 和 ０２Ｈ"):
            with self.subTest(x):
                self.assertEqual(series_check.named_subs(x), {"01h", "02h"})

    def test_5_the_keys_of_the_manuals_are_as_before(self):
        exact = re.compile(lookup_v3.HEX_RANGE.pattern.replace("[hH]", "h"))
        for text in [c["text"] for c in retrieve.load_chunks()] + [x for r in lookup_v3.load() for x in r["row"]]:
            self.assertEqual([m.span() for m in lookup_v3.HEX_RANGE.finditer(text)], [m.span() for m in exact.finditer(text)])

    def test_6_a_follow_up_about_another_object_leaves_the_old_one_out(self):
        for old, new in (("6040h", "6081h"), ("60FFh", "6081h"), ("607Ah", "6060h"), ("1601h", "1A00h")):
            want = said(f"那 {new} 呢", last=f"DEV {old} 是什麼")
            self.assertEqual(asked.keys(want), [new])
            for x in (old.upper(), old.lower(), "0x" + old[:4], "0X" + old[:4], "0x" + old[:4].lower(), old.translate({c: c + 0xFEE0 for c in range(0x30, 0x7B)})):
                with self.subTest(x):
                    self.assertEqual(said(f"那 {new} 呢", last=f"DEV {x} 是什麼"), want)

    def test_7_can_in_small_letters_is_the_bus_before_a_bus_word(self):
        for x in ("cia402 can baud rate default?", "CiA402 CAN baud rate default?", "Cia402 Can Baud Rate Default?", "ｃｉａ402 ｃａｎ baud rate default?",
                  "cia402 can bit rate", "cia402 can bitrate", "cia402 can heartbeat object 1017h?"):
            with self.subTest(x):
                self.assertIn("canopen", server.question_search_route(RULE.route(x), x))
        for x in ("cia402 can I change the mode", "how can the drive start", "can bits be read"):
            self.assertFalse(asked.can_bus(x), x)

    def test_7_canopen_is_the_bus_in_any_case(self):
        for q in ("DEV {} 最高能跑多快", "How fast is {} on the DEV?", "{} 最快多少"):
            want = asked.searched(q.format("CANopen"))
            self.assertEqual([r.key for r in asked.meant(q.format("CANopen"))], ["bus speed"])
            for x in ("canopen", "CANOPEN", "Canopen", "CanOpen", "ｃａｎｏｐｅｎ"):
                with self.subTest(q.format(x)):
                    self.assertTrue(asked.can_bus(q.format(x)))
                    self.assertEqual(asked.meant(q.format(x)), asked.meant(q.format("CANopen")))
                    self.assertEqual(asked.names(asked.searched(q.format(x))).upper(), asked.names(want).upper())
        for x in ("which valve can open first", "WHICH VALVE CAN IT OPEN", "Can Opener"):  # the verb
            self.assertFalse(asked.can_bus(x), x)

    def test_7_can_the_verb_in_a_sentence_in_capitals(self):
        for x in ("HOW FAST CAN THE EV GO?", "WHICH CONTROLWORD BITS CAN I SET WITH CIA 402?", "CAN YOU SET 09-22?", "WHAT SPEED CAN WE USE", "CAN IT RUN AT 48V?",
                  "CAN THEY SHARE A SUPPLY", "HOW MANY AXES CAN A DRIVE RUN", "CAN AN ENCODER BE USED", "CAN THIS BE READ", "HOW FAST CAN THAT GO",
                  "HOW FAST CAN MY M1 RUN", "WHICH BITS CAN BE SET", "HOW FAST CAN  THE EV GO"):
            with self.subTest(x):
                self.assertEqual((asked.can_bus(x), asked.can_bus(x.capitalize())), (False, False))
        self.assertEqual(asked.meant("HOW FAST CAN THE EV GO?"), asked.meant("How fast can the EV go?"))
        x = "WHICH CONTROLWORD BITS CAN I SET WITH CIA 402?"
        self.assertNotIn("canopen", server.question_search_route(RULE.route(x), x))
        for x in ("CAN BUS", "CAN ID", "CAN NODE", "CAN BAUD RATE", "WHAT IS THE CAN BAUD RATE OF THE EV?", "DEV CAN 最高能跑多快", "CAN A/B 版本", "CAN A 線接哪", "CAN I/O",
                  "HOW FAST CAN CAN BE", "CAN THE DRIVE RUN OVER CAN?", "WHAT SPEED CAN I SET FOR CAN", "HOW FAST IS THE EV OVER CAN THE BUS",
                  "When using CAN the drive stops", "When using CAN I get an error", "CANopen", "DEV 用 CAN THE SPEED 是多少", "CiA 402 CAN"):
            with self.subTest(x):
                self.assertTrue(asked.can_bus(x), x)

    def test_8_a_word_in_capitals_is_no_model(self):
        nothing = {"status": "abstain", "reply": desk.ABSTAIN["en"], "claims": [], "flow": {"next": "ask_product"}, "trace": {"route": []}}
        for q in ("What is the rated current?", "Alarm code 5?", "WEIGHT", "Peak Current", "ip rating?"):
            for x in (q, q.lower(), q.upper()):
                with self.subTest(x):
                    self.assertEqual((desk.models(x), desk.layout(nothing, x)["desk"]), ([], "model"))
                    self.assertIsNone(desk.joined(x, {"pending": "額定電流是多少？", "candidates": desk.options({})}))
        for q, want in (("AFX 的額定電流是多少？", ["AFX"]), ("DEV RATED CURRENT", ["DEV"]), ("XYZ-100 RATED CURRENT", ["XYZ-100"]), ("ODR", ["ODR"]),
                        ("oms2c-n015re", ["oms2c-n015re"]), ("ＢＶＰ", ["BVP"]), ("What is the rated current of the ABX?", ["ABX"])):
            with self.subTest(q):
                self.assertEqual(desk.models(q), want)


if __name__ == "__main__":
    unittest.main()
