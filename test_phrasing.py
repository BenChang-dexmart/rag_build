"""Everyday phrasings, host 2026-12-21: a language asked for, a word with two readings, a short follow-up, a list asked
for whole. Each class has turns that must not trigger it."""
import json
import os
import unittest
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("DEXRAG_MVP", "3")
import asked
import desk
import flow
import mvp4
import retrieve
from demo import server

RULE = retrieve.Analyzer(retrieve.DEFAULT)
CHUNKS = retrieve.load_chunks()
ENGINE = SimpleNamespace(rule=RULE)


class Search:
    """DemoEngine's two retrieval methods with their models taken out; `texts` is what the lanes were asked."""

    def __init__(self):
        e = self.engine = server.DemoEngine.__new__(server.DemoEngine)
        self.texts = []
        e.rule, e.lock, e.forced, e._route_local, e.by_id = RULE, server.threading.RLock(), [None], server.threading.local(), {}
        e.dk, e.colb_vecs, e.stored_colb = [], None, {}
        e.dense, e.colb = SimpleNamespace(store={}), SimpleNamespace(scores={})
        e.enc = lambda text: (self.texts.append(text), (None, None))[1]
        e.ix = SimpleNamespace(search=lambda text, n: (self.texts.append(text), [])[1])

    def __call__(self, question):
        self.texts.clear()
        self.engine._last_lanes = None
        self.engine.retrieve_chunks(question)
        self.engine.retrieve_chunks_for_products(question, ["ev"])
        assert len(self.texts) == 4, self.texts
        return set(self.texts)


# --- the language asked for ---
class Language(unittest.TestCase):
    WANT = [  # (turn, language, what is looked up)
        ("EV Series 有什麼特色 英文", "en", "EV Series 有什麼特色"),
        ("DEV 的電源電壓範圍？英文", "en", "DEV 的電源電壓範圍"),
        ("請用英文回答 BVP 的警報 5 是什麼", "en", "BVP 的警報 5 是什麼"),
        ("BVP 警報 5 是什麼，請用英文回答", "en", "BVP 警報 5 是什麼"),
        ("M1 有哪些保護功能（英文）", "en", "M1 有哪些保護功能"),
        ("04-01 預設值多少，用英文說明一下", "en", "04-01 預設值多少"),
        ("用英文，DEV 的站號怎麼設", "en", "DEV 的站號怎麼設"),
        ("LC1 J7 腳位 English please", "en", "LC1 J7 腳位"),
        ("OMS1 的減速比 in English", "en", "OMS1 的減速比"),
        ("英文：EV 可以接幾伏", "en", "EV 可以接幾伏"),
        ("可以用英文解釋 NMT 嗎？DEV 怎麼進 operational", "en", "NMT 嗎？DEV 怎麼進 operational"),
        ("What is the supply voltage of the DEV? Please answer in Chinese.", "zh", "What is the supply voltage of the DEV?"),
        ("EV series features, in Chinese", "zh", "EV series features"),
        ("What does alarm 5 of the BVP mean 中文", "zh", "What does alarm 5 of the BVP mean"),
        ("英文回答 EV 的最大電流多少", "en", "EV 的最大電流多少"),
        ("DEV 的鮑率 用中文", "zh", "DEV 的鮑率"),
    ]
    PLAIN = ["英文手冊第幾頁有寫 04-01？", "EV 有英文版手冊嗎？", "DEV 中文說明書在哪裡", "過電流的英文怎麼說", "BVP 手冊 英文", "EV 有沒有 英文",
             "PC 軟體的介面可以切換成英文嗎", "OMS1 的參數名稱是用英文嗎", "手冊有中文，英文？", "DEV 面板支援 中文 英文", "英文和中文手冊的數值不一樣，哪個對",
             "Is the EV manual available in English?", "Do you have the DEV datasheet in Chinese?", "Is the display in English",
             "Which page of the English manual shows alarm 5?", "Does the software support Chinese?", "EV 有英文說明嗎"]

    def test_the_reply_is_in_the_language_asked_for_and_the_words_are_not_looked_up(self):
        for q, lg, rest in self.WANT:
            with self.subTest(q):
                self.assertEqual((mvp4.lang(q), desk.lang(q)), (lg, lg))
                got = asked.plain(q)
                self.assertEqual(got.rstrip("?？ "), rest.rstrip("?？ "))
                system, user = mvp4.messages(q, [])
                self.assertIn({"en": "English", "zh": "Traditional Chinese"}[lg], system["content"])
                self.assertIn(got, user["content"])
                self.assertNotIn(q, user["content"])
                self.assertEqual(mvp4.answer({"id": "x", "question": q}, None, None)["reply"], mvp4.CLARIFY[lg])

    def test_a_language_that_is_not_the_answers_changes_nothing(self):
        for q in self.PLAIN:
            with self.subTest(q):
                self.assertEqual((asked.language(q), asked.plain(q)), ((None, q), q))

    def test_the_search_leaves_the_request_out(self):
        self.assertEqual(Search()("EV Series 有什麼特色 英文"), {"EV Series 有什麼特色"})

    def test_the_controller_reads_the_question_without_the_request(self):
        self.assertIn("Question: EV Series 有什麼特色\n", flow.messages("EV Series 有什麼特色 英文", {})[1]["content"])


# --- a word with two readings ---
class Meaning(unittest.TestCase):
    ONE = [("DEV CAN 最高能跑多快", "bus speed"), ("BVP 的 RS485 最快可以多快？", "bus speed"), ("M1 UART 速度多少", "bus speed"),
           ("What is the top speed of the CAN bus on the DEV?", "bus speed"), ("How fast is RS-485 on the EV?", "bus speed"),
           ("DEV 走 CANopen 速度最高多少", "bus speed"), ("EV Modbus 最大速度是多少", "bus speed"),
           ("DEV 的 IO 電壓是多少？", "signal voltage"), ("LC1 數位輸入可以吃幾伏", "signal voltage"), ("What voltage do the digital inputs of the BVP take?", "signal voltage"),
           ("BVP 瞬間可以給多少電流", "peak"), ("EV 長時間運轉電流可以到多少", "rated")]
    BOTH = [("DEV 最高能跑多快", {"motor speed", "bus speed"}), ("BVP 速度最高多少", {"motor speed", "bus speed"}), ("How fast can the EV go?", {"motor speed", "bus speed"}),
            ("DEV 電壓範圍多少", {"supply voltage", "signal voltage"}), ("EV 可以接幾伏？", {"supply voltage", "signal voltage"}),
            ("LC1 電流多少", {"rated", "peak"}), ("What is the torque of the OMS1?", {"rated", "peak"})]
    NONE = ["DEV 用 CAN 控制時馬達最高轉速多少", "DEV 的 CAN 鮑率最高多少", "DEV 要用 CAN 讓馬達 1 做速度控制，參數怎麼設", "BVP 電源電壓範圍是多少？", "EV 的額定電流是多少",
            "LC1 的峰值電流規格是多少？", "OMS1 低電壓保護是幾V", "04-01 的電壓預設值是多少", "DEV 的 CN7 第 13 腳是幾伏輸出？", "BVP 過電流警報要怎麼排除",
            "How fast can the AFS XH1 pulse input run?", "RS485 送指令後多快會回應", "DEV 用 CAN 時速度模式的加速度單位", "Can I run the DEV motor at top speed?",
            "6077h 扭矩實際值的單位是什麼", "BVP 的轉矩限制設多少", "EV 有什麼特色",
            "BVP 應答要同時回傳轉速、電源電壓、輸出電流，Echo-BITF 填多少？", "What range does the BVP manual give for current motor speed?"]

    def keys(self, q):
        return {r.key for r in asked.meant(q)}

    def test_a_clue_in_the_sentence_picks_the_reading(self):
        for q, key in self.ONE:
            with self.subTest(q):
                self.assertEqual(self.keys(q), {key})

    def test_without_a_clue_both_readings_are_looked_up(self):
        for q, keys in self.BOTH:
            with self.subTest(q):
                self.assertEqual(self.keys(q), keys)

    def test_a_question_that_says_which_is_searched_as_typed(self):
        for q in self.NONE:
            with self.subTest(q):
                self.assertEqual((self.keys(q), asked.searched(q)), (set(), q))

    def test_the_search_carries_the_words_of_the_readings(self):
        text, = Search()("DEV CAN 最高能跑多快 英文")
        self.assertTrue(text.startswith("DEV CAN 最高能跑多快 ") and "BaudRate" in text and "rpm" not in text and "英文" not in text)
        text, = Search()("DEV 最高能跑多快")
        self.assertTrue("BaudRate" in text and "rpm" in text)
        self.assertEqual(RULE.route(asked.searched("DEV 最高能跑多快")), ["dev"])

    def test_the_manuals_line_with_the_rate_is_found(self):
        bm = retrieve.BM25(CHUNKS, analyzer=retrieve.Analyzer(retrieve.DEFAULT))
        bm.analyzer.route = lambda _t: ["dev", "canopen"]
        q = "DEV CAN 最高能跑多快"
        found = lambda text: any("BaudRate" in c["text"] for _, c in bm.search(text, 10))  # noqa: E731
        self.assertEqual((found(q), found(asked.searched(q))), (False, True))


if __name__ == "__main__":
    unittest.main()
