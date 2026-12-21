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


if __name__ == "__main__":
    unittest.main()
