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
    WANT += [("麻煩英文說明 LC1 的燈號", "en", "LC1 的燈號"), ("BVP 警報 5 是什麼？翻成英文", "en", "BVP 警報 5 是什麼"),
             ("DEV 的站號怎麼設，請翻譯成英文", "en", "DEV 的站號怎麼設")]
    PLAIN = ["LC1 的介面可以翻成英文嗎", "過電流 翻成英文", "手冊有沒有翻譯成英文", "請英文說明書給我", "麻煩給我英文說明書", "這份手冊翻成英文了嗎", "誰把警報名稱翻成英文", "英文手冊第幾頁有寫 04-01？", "EV 有英文版手冊嗎？", "DEV 中文說明書在哪裡", "過電流的英文怎麼說", "BVP 手冊 英文", "EV 有沒有 英文",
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
           ("EV Modbus 最大速度是多少", "bus speed"),
           ("DEV 的 IO 電壓是多少？", "signal voltage"), ("LC1 數位輸入可以吃幾伏", "signal voltage"), ("What voltage do the digital inputs of the BVP take?", "signal voltage"),
           ("BVP 瞬間可以給多少電流", "peak"), ("EV 長時間運轉電流可以到多少", "rated")]
    BOTH = [("DEV 最高能跑多快", {"motor speed", "bus speed"}), ("BVP 速度最高多少", {"motor speed", "bus speed"}), ("How fast can the EV go?", {"motor speed", "bus speed"}),
            ("DEV 電壓範圍多少", {"supply voltage", "signal voltage"}), ("EV 可以接幾伏？", {"supply voltage", "signal voltage"}),
            ("LC1 電流多少", {"rated", "peak"}), ("OMS2 扭力多少", {"rated", "peak"}), ("What is the torque of the OMS1?", {"rated", "peak"})]
    BOTH += [(q, {"motor speed", "bus speed"}) for q in (
        "EV 用 RS485 控制，最高可以多快", "DEV 透過 CAN 下速度命令，最快多少", "BVP 用 CAN 最快可以多快", "M1 以 Modbus 設定速度，最高速度多少",
        "LC1 經由 RS485 操作最快多快", "How fast can the DEV go when controlled over CAN?", "What is the top speed of the EV with RS-485 commands?",
        "M1 走 CANopen 時速度最高多少", "DEV 走 CANopen 速度最高多少")]
    NONE = ["DEV 漏電流多少", "OMS2 安裝螺絲的扭力是多少", "OMS2 無載電流多少", "DEV 突入電流多少", "EV 電流環頻寬多少", "DEV 絕緣電壓多少", "DEV 耐壓多少伏",
            "how much torque for the mounting screws of OMS2", "What is the inrush current of the DEV?", "How much leakage current does the DEV have?",
            "What is the insulation voltage of the EV?", "M1 走 CANopen 鮑率最高多少", "DEV 用 CAN 控制時馬達最高轉速多少", "DEV 的 CAN 鮑率最高多少", "DEV 要用 CAN 讓馬達 1 做速度控制，參數怎麼設", "BVP 電源電壓範圍是多少？", "EV 的額定電流是多少",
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


# --- a short follow-up ---
NMT, VOLT = "NMT 要怎麼讓 node 進 operational", "DEV 的電源電壓範圍是多少？"


class FollowUp(unittest.TestCase):
    ABOUT = [(NMT, "那 pre-op 的碼呢"), (NMT, "stop 呢？"), (NMT, "What about pre-op?"), (NMT, "那要怎麼回到 pre-op"), (NMT, "那 pre-op 是多少"),
             (VOLT, "那峰值電流呢"), (VOLT, "額定電流呢？"), ("LC1 J7 第 1 腳是什麼", "第 2 腳呢"),
             ("BVP CN1 的腳位有哪些", "另一個呢"), ("DEV 04-01 的設定範圍", "預設值是多少呢"), (VOLT, "那 CANopen 呢"), ("BVP alarm 5 meaning", "and alarm 6?")]
    MODEL = [(VOLT, "那 EV 呢", "EV 的電源電壓範圍是多少？"), (VOLT, "EV 的呢？", "EV 的電源電壓範圍是多少？"), (VOLT, "What about the EV?", "EV 的電源電壓範圍是多少？"),
             (VOLT, "EV", "EV 的電源電壓範圍是多少？"), ("DEV 04-01 的預設值", "那 BVP 的預設值呢", "BVP 04-01 的預設值"), ("OMS1 的減速比多少", "換成 OMS2 呢", "OMS2 的減速比多少"),
             ("heartbeat 要怎麼開", "那 BVP 呢", "BVP heartbeat 要怎麼開"), ("What is the supply voltage of the DEV?", "how about LC1?", "What is the supply voltage of the LC1?"),
             ("M1C-N016RE 的重量多少", "那 LC1 呢", "LC1 的重量多少"), (VOLT, "謝謝，那 EV 呢", "EV 的電源電壓範圍是多少？"),
             ("DEV 的 6040h 是什麼？", "6041h 呢", "DEV 的 6041h 是什麼？"), ("BVP 04-01 預設值", "那 04-02 呢", "BVP 04-02 預設值"),
             ("BVP 04-01 預設值", "那 0402 參數呢", "那 0402 參數呢（上一題：BVP 04-02 預設值）")]
    OWN = ["DEV 的 CAN 鮑率怎麼設", "BVP 警報 5 是什麼", "那 EV 的峰值電流呢", "BVP 的額定電壓是多少呢", "那 CANopen 的 heartbeat 要怎麼設定呢", "04-01 的預設值是多少", "EV 有什麼特色",
           "M1 的 04-01 是什麼呢", "How do I wire the STO of the M1?", "What is the default of 04-01 on the BVP?", "那就這樣，謝謝", "那我知道了", "想問 LC1 的保險絲要用多大呢",
           "額定轉矩是多少呢", "我們的機台最近換了新的主站，開機後 DEV 一直沒有回應，也看不到 heartbeat，這樣要從哪裡開始查呢"]

    def ask(self, last, turn):
        return server.resolve_followup_question(turn, {"last": last}, ENGINE)

    def test_a_short_turn_takes_the_question_before_it_along(self):
        for last, turn in self.ABOUT:
            with self.subTest(f"{last} / {turn}"):
                got = self.ask(last, turn)
                self.assertTrue(got.startswith(turn) and last in got and got != turn, got)
                self.assertEqual(asked.about(got), (turn, last))

    def test_another_model_is_asked_the_same_thing(self):
        for last, turn, want in self.MODEL:
            with self.subTest(f"{last} / {turn}"):
                self.assertEqual(asked.plain(self.ask(last, turn)), want)

    def test_another_model_with_its_own_words_leaves_the_old_model_out(self):
        got = self.ask("DEV 04-01 的設定範圍是多少", "那 BVP 的預設值呢")
        self.assertIn("04-01", got)
        self.assertEqual([p for p in RULE.route(got) if p not in ("canopen", "cia402")], ["bvp"])

    def test_the_number_asked_before_is_not_looked_up_again(self):
        for last, turn, want in (("DEV 的 6040h 是什麼？", "6041h 呢", ["6041h"]), ("BVP 04-01 預設值", "那 04-02 的範圍呢", ["04-02"]),
                                 ("BVP 04-01 預設值", "那 6040h 是什麼", ["6040h"]), ("BVP 04-01 預設值", "範圍呢", ["04-01"])):
            self.assertEqual(asked.keys(self.ask(last, turn)), want, turn)

    def test_a_question_of_its_own_is_left_alone(self):
        for last in (NMT, VOLT, "BVP 有幾種警報"):
            for turn in self.OWN:
                with self.subTest(f"{last} / {turn}"):
                    self.assertEqual(self.ask(last, turn), turn)

    def test_a_new_item_in_a_whole_sentence_takes_only_the_model_along(self):
        self.assertEqual(self.ask(VOLT, "那保險絲要用多大"), "DEV 那保險絲要用多大")
        self.assertEqual(self.ask(NMT, "那保險絲要用多大"), "那保險絲要用多大")

    def test_the_readings_of_a_follow_up_are_those_of_its_own_words(self):
        keys = lambda last, turn: [r.key for r in asked.meant(self.ask(last, turn))]  # noqa: E731
        self.assertEqual(keys("DEV CAN 最高能跑多快", "那 RS485 呢"), ["bus speed"])
        self.assertEqual(keys("DEV 可以接幾伏", "那重量呢"), [])
        self.assertEqual(keys("DEV CAN 最高能跑多快", "那馬達呢"), [])

    def test_only_the_question_before_is_taken_along(self):
        second = self.ask(NMT, "那 pre-op 的碼呢")
        third = self.ask(second, "stop 呢")
        self.assertEqual(asked.about(third), ("stop 呢", NMT))
        current = self.ask(VOLT, "那峰值電流呢")
        self.assertEqual(asked.about(self.ask(current, "那 EV 呢")), ("那峰值電流呢", "EV 的電源電壓範圍是多少？"))
        self.assertEqual(self.ask("長" * 499, "那 pre-op 呢"), "那 pre-op 呢")

    def test_nothing_before_it_nothing_taken_along(self):
        for state in (None, {}, {"last": ""}, {"last": 3}):
            self.assertEqual(server.resolve_followup_question("那 pre-op 的碼呢", state, ENGINE), "那 pre-op 的碼呢")

    def test_an_open_ask_back_goes_first(self):
        self.assertEqual(server.resolve_followup_question("EV", {"pending": "04-01 預設值", "last": VOLT}, ENGINE), "EV 04-01 預設值")
        inferred = {"pending": "額定轉矩是多少？", "candidates": ["m1"], "inferred": True}
        self.assertEqual(server.resolve_followup_question("那 EV 呢", inferred, ENGINE), "EV 額定轉矩是多少？")
        self.assertEqual(asked.about(server.resolve_followup_question("那峰值呢", inferred, ENGINE)), ("那峰值呢", "額定轉矩是多少？"))

    def test_the_language(self):
        self.assertEqual(mvp4.lang(self.ask("EV 有什麼特色 英文", "那 DEV 呢")), "en")
        self.assertEqual(asked.plain(self.ask("EV 有什麼特色 英文", "那 DEV 呢")), "DEV 有什麼特色")
        self.assertEqual(mvp4.lang(self.ask("EV 有什麼特色 英文", "那 DEV 呢，用中文")), "zh")
        self.assertEqual(mvp4.lang(self.ask(NMT, "What about pre-op?")), "en")
        self.assertEqual(mvp4.lang(self.ask("What is the supply voltage of the DEV?", "那 EV 呢")), "zh")
        self.assertEqual(mvp4.lang(self.ask(VOLT, "EV")), "zh")
        self.assertEqual(mvp4.lang(self.ask(self.ask(NMT, "What about pre-op?"), "那 stop 呢")), "zh")
        for turn in ("英文", "用英文回答", "in English please"):
            got = self.ask(VOLT, turn)
            self.assertEqual((mvp4.lang(got), asked.plain(got)), ("en", VOLT), turn)

    def test_the_search_finds_the_command_not_the_state(self):
        bm = retrieve.BM25(CHUNKS, analyzer=retrieve.Analyzer(retrieve.DEFAULT))
        got = self.ask(NMT, "那 pre-op 的碼呢")
        self.assertTrue(any("80h" in c["text"] and "Enter pre-operational" in c["text"] for _, c in bm.search(got, 10)))

    def test_the_page_keeps_the_question_in_this_conversation_only(self):
        """The page's own script under node: what it sends with the turn after an answer, small talk, a new chat."""
        import re
        import shutil
        import subprocess
        if not shutil.which("node"):
            self.skipTest("node is not installed")
        js = re.search(r"  // the question before\n.*?  // the question before end\n", server.STATIC_INDEX.read_text("utf-8"), re.S)[0]
        run = "let pendingState=null;" + js + ("const o=[];o.push(stateAfter({status:'answer',question:'Q1'},'t',null));"
               "o.push(stateAfter({status:'answer'},'t',null));o.push(stateAfter({status:'desk'},'thanks',{last:'Q1'}));"
               "o.push(stateAfter({status:'desk'},'hi',{pending:'P'}));o.push(stateAfter({status:'answer',question:'\\u9577'.repeat(700)},'t',null));"
               "console.log(JSON.stringify(o))")
        got = json.loads(subprocess.run(["node", "-e", run], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(got, [{"last": "Q1"}, {"last": "t"}, {"last": "Q1"}, None, None])


# --- conversations of three turns and more: the turns, then the question the engine gets for the last one ---
TALKS = """
EV CN3 腳位|CN4 呢|那 DEV 的 CN3 呢 => 那 DEV 的 CN3 呢（上一題：DEV CN3 腳位）
EV 過壓報警是幾伏|欠壓呢|那 DEV 的過壓呢 => 那 DEV 的過壓呢（上一題：DEV 過壓報警是幾伏）
EV 過壓報警是幾伏|保固呢|那 M1 過壓報警是幾伏 => 那 M1 過壓報警是幾伏（上一題：M1 過壓報警是幾伏）
What is the overvoltage alarm of the EV?|what about the weight?|what about the overvoltage alarm of the DEV? => what about the overvoltage alarm of the DEV? (previous question: What is the overvoltage alarm of the DEV?)
M1 重量多少|它有煞車嗎|它的電壓多少|我問的是 LC1 => 它的電壓多少（上一題：LC1 重量多少）
BVP 額定功率多少|DEV、EV 呢|尺寸呢|只要 EV => 尺寸呢（上一題：EV 額定功率多少）
LC1 保險絲要多大|換成 M1 呢|為什麼|那尺寸呢 => 那尺寸呢（上一題：M1 保險絲要多大）
OMS1 減速比多少|出處是哪一頁|OMS2 呢|出處呢 => 出處呢（上一題：OMS2 減速比多少）
EV 欠壓報警是幾伏|過壓呢|單位是什麼|那 DEV 呢 => 單位是什麼（上一題：過壓呢（上一題：DEV 欠壓報警是幾伏））
DEV 站號怎麼設|可以說詳細一點嗎|那 EV 呢|還有嗎 => 還有嗎（上一題：EV 站號怎麼設）
BVP 的 6060h 是什麼|6061h 呢|單位是什麼|那 DEV 呢 => 單位是什麼（上一題：DEV 的 6061h 是什麼）
EV 警報 12 是什麼|那警報 1 呢|原因呢|那 LC1 的警報 12 呢 => 那 LC1 的警報 12 呢（上一題：LC1 警報 12 是什麼）
EV 額定電流多少|那 0MS2 呢|重量呢 => 重量呢（上一題：OMS2 額定電流多少）
dve 重量|用英文|DEV|what about the EV? => EV 重量（請用英文回答）
dve weight|中文|嗯，當然|它的尺寸 => 它的尺寸（上一題：DEV weight）
What is the weight of M1?|I mean LC1|which page is that on?|and the fuse? => and the fuse? (previous question: What is the weight of LC1?)
What is the peak current of the EV?|does it have a brake?|same for the DEV => does it have a brake? (previous question: What is the peak current of the DEV?)
What is the peak current of the EV?|and DEV, BVP?|are you sure?|LC1? => LC1? (previous question: What is the peak current of the DEV and BVP?)
How do I set the station number of the EV?|explain it in more detail|what about the BVP? => How do I set the station number of the BVP?
What is alarm 12 on the EV?|what about alarm 1?|is it dangerous?|what about alarm 12 on the DEV? => what about alarm 12 on the DEV? (previous question: What is alarm 12 on the DEV?)
What does 6040h do on the DEV?|and 6041h?|what is the default?|what about the EV? => what is the default? (previous question: What does 6041h do on the EV?)
What is the baud rate of the M1?|can it run on 24V?|how about LC1? => can it run on 24V? (previous question: What is the baud rate of the LC1?)
dve weight?|of course|and the EV?|is that correct? => is that correct? (previous question: EV weight?)
What is the rated power of the EV?|sorry, I meant OMS1 and OMS2|which page?|what about the ratio? => what about the ratio? (previous question: What is the rated power of the OMS1 and OMS2?)
LC1 警報 5 是什麼|怎麼排除|那 BVP 呢 => 怎麼排除（上一題：BVP 警報 5 是什麼）
LC1 警報 5 是什麼|原因是什麼|怎麼處理|那警報 6 呢 => 那警報 6 呢（上一題：LC1 警報 5 是什麼）
How do I reset alarm 5 on the BVP?|what about alarm 12?|what is the cause?|what about LC1? => what is the cause? (previous question: what about alarm 12? (previous question: How do I reset alarm 5 on the LC1?))
DEV 額定電流多少|BVP咧|重量咧 => 重量咧（上一題：BVP 額定電流多少）
EV 的重量是多少|DEV 呢|那尺寸呢|BVP 的重量呢 => BVP 的重量呢（上一題：BVP 的重量是多少）
EV CN5 第 3 腳是什麼|第 4 腳呢|那 DEV 的第 3 腳呢 => 那 DEV 的第 3 腳呢（上一題：DEV CN5 第 3 腳是什麼）
LC1 警報 5 是什麼|警報 6 呢|那 BVP 的警報 5 呢 => 那 BVP 的警報 5 呢（上一題：BVP 警報 5 是什麼）
LC1 警報 5 是什麼|原因呢|那警報 12 呢|原因呢 => 原因呢（上一題：那警報 12 呢（上一題：LC1 警報 5 是什麼））
BVP 04-01 預設值|04-02 的範圍呢|單位是什麼 => 單位是什麼（上一題：04-02 的範圍呢（上一題：BVP 04-02 預設值））
DEV 的 6040h 是什麼|6041h 呢|那 EV 的 6040h 呢 => 那 EV 的 6040h 呢
EV 過壓報警是幾伏|DEV 呢|欠壓呢|那 EV 的過壓呢|你確定嗎 => 你確定嗎（上一題：那 EV 的過壓呢（上一題：EV 過壓報警是幾伏））
DEV 額定電流多少|扭力呢|那最大呢|那 EV 呢|單位是什麼 => 單位是什麼（上一題：那最大呢（上一題：扭力呢（上一題：EV 額定電流多少）））
DEV 額定電流多少|那峰值呢|那 EV 呢|這是峰值還是額定 => 這是峰值還是額定（上一題：那峰值呢（上一題：EV 額定電流多少））
EV 可以用幾伏|這是在手冊哪一頁|那 BVP 呢 => BVP 可以用幾伏
EV 可以用幾伏|你確定嗎|再說一次|重量呢 => 重量呢（上一題：EV 可以用幾伏）
EV 可以用幾伏|用英文再說一次|那 BVP 呢 => BVP 可以用幾伏（請用英文回答）
DEV 額定電流多少|EV 跟 BVP 的重量呢|額定電壓呢 => 額定電壓呢（上一題：EV 跟 BVP 的重量呢）
DEV 額定電流多少|EV、BVP 和 LC1|不是，只要 LC1 => LC1 額定電流多少
DEV 額定電流多少|不是 DEV，是 EV|那 BVP 跟 LC1 呢|它們的重量 => 它們的重量（上一題：BVP 跟 LC1 額定電流多少）
DEV 額定電流多少|我打錯了，是 BVP|我是說 LC1|保險絲呢 => 保險絲呢（上一題：LC1 額定電流多少）
DEV 重量|不對，我問的是 EV 的尺寸|那 DEV 呢 => 不對，我問的是 DEV 的尺寸
DEV CN3 是什麼接頭|它的腳位|那 EV 呢 => 它的腳位（上一題：EV CN3 是什麼接頭）
M1 保固多久|這台支援 CANopen 嗎|那鮑率最高多少 => M1 那鮑率最高多少
M1 保固多久|那它的警報 3 是什麼|警報 4 呢 => 警報 4 呢（上一題：M1 保固多久）
DEV 額定電流多少|EV 的 STO 怎麼接|你確定嗎 => 你確定嗎（上一題：EV 的 STO 怎麼接）
DEV 額定電流多少|EV 多少|BVP 多少 => BVP 額定電流多少
DEV 有 STO 嗎|EV 也有嗎|那 BVP 呢 => BVP 有 STO 嗎
DEV 漏電流多少|那 EV 呢|單位是什麼 => 單位是什麼（上一題：EV 漏電流多少）
BVP CN1 腳位|CN2 呢|CN1 呢|那 LC1 的 CN2 呢 => 那 LC1 的 CN2 呢（上一題：LC1 CN1 腳位）
dve 額定電流|當然|那 EV 呢|它的重量 => 它的重量（上一題：EV 額定電流）
dve 額定電流|是是是|扭力呢 => 扭力呢（上一題：DEV 額定電流）
dve 額定電流|當然不是，是 EV|重量呢 => 重量呢（上一題：EV 額定電流）
dve 額定電流|English please|yes|what about EV? => EV 額定電流（請用英文回答）
dve 額定電流|哈哈打錯了，EV 啦|那 BVP 呢 => BVP 額定電流
dve 額定電流|算了，EV 保固幾年？|那 DEV 呢 => 算了，DEV 保固幾年？
DVE overvoltage alarm?|中文|當然|那 EV 呢 => EV overvoltage alarm?（請用中文回答）
devcn3腳位|cn4呢|那 evcn3 呢 => 那 ev cn3 呢（上一題：ev cn3腳位）
EVDRK045CQ 電流|重量呢|那 OMS2CN015RE 呢 => 重量呢（上一題：OMS2C-N015RE 電流）
What is the weight of the EV?|what about the DEV?|and the dimensions?|what about the weight of the BVP? => what about the weight of the BVP? (previous question: What is the weight of the BVP?)
What is the weight of the EV?|how do I wire it?|what about the BVP? => how do I wire it? (previous question: What is the weight of the BVP?)
What is the weight of the EV?|does it have STO?|are you sure?|which page? => which page? (previous question: does it have STO? (previous question: What is the weight of the EV?))
What is the weight of the EV?|sorry, I meant the DEV|what is the unit? => what is the unit? (previous question: What is the weight of the DEV?)
What is the weight of the EV?|no, the BVP|and the LC1? => What is the weight of the LC1?
What is the weight of the EV?|DEV and BVP|what about the rated current? => what about the rated current? (previous question: What is the weight of the DEV and BVP?)
What is the weight of the EV?|OMS1/OMS2?|and M1? => and M1? (previous question: What is the weight of the OMS1 and OMS2?)
What is alarm 5 on the BVP?|and alarm 6?|what about alarm 5 on the LC1? => what about alarm 5 on the LC1? (previous question: What is alarm 5 on the LC1?)
What is alarm 5 on the BVP?|why?|and alarm 15?|what about the EV? => and alarm 15? (previous question: What is alarm 5 on the EV?)
What is the default of 04-01 on the BVP?|and 04-02?|what about 04-01 on the EV? => what about 04-01 on the EV?
What is the rated torque of the OMS1?|is that peak or rated?|what about OMS2? => is that peak or rated? (previous question: What is the rated torque of the OMS2?)
What is the rated torque of the OMS1?|what about the maximum?|what about OMS2?|what about the weight?|what is the maximum? => what is the maximum? (previous question: what about the weight? (previous question: What is the rated torque of the OMS2?))
What is the pinout of CN3 on the EV?|what about CN4?|what about CN3 on the DEV? => what about CN3 on the DEV? (previous question: What is the pinout of CN3 on the DEV?)
What does LED blinking red mean on the DEV?|and green?|same for EV => and green? (previous question: What does LED blinking red mean on the EV?)
How much current does the M1 draw?|can you say that again?|more details please|in Chinese please => more details please (previous question: How much current does the M1 draw?)（請用中文回答）
How much current does the M1 draw?|does it support Modbus?|EV? => does it support Modbus? (previous question: How much current does the EV draw?)
What is the supply voltage of the DEV?|Which manual describes the STO of the M1?|are you sure? => are you sure? (previous question: Which manual describes the STO of the M1?)
EV 站號怎麼設|DEV 也一樣嗎|那鮑率呢|那 EV 的站號呢 => 那 EV 的站號呢（上一題：EV 站號怎麼設）
EV CN5 第 3 腳是什麼|CN4 呢|第 4 腳呢|那 DEV 呢 => 第 4 腳呢（上一題：CN4 呢（上一題：DEV CN5 第 3 腳是什麼））
EV CN3 是什麼接頭|CN4 呢|腳位呢|你確定嗎|CN5 呢 => CN5 呢（上一題：EV CN3 是什麼接頭）
DEV 額定電流多少|那峰值呢|這是峰值還是額定|單位是什麼|最小呢 => 最小呢（上一題：DEV 額定電流多少）
DEV 額定電流多少|用中文再講一遍|那 EV 呢 => EV 額定電流多少
DEV 額定電流多少|EV 跟 BVP 呢|單位是什麼|不是 EV，是 LC1 => 單位是什麼（上一題：LC1 額定電流多少）
What is the pinout of CN3 on the EV?|what about CN4?|is it the same connector?|what about the DEV? => is it the same connector? (previous question: what about CN4? (previous question: What is the pinout of CN3 on the DEV?))
過壓報警是幾伏|那 EV 呢|它的單位是什麼 => 它的單位是什麼（上一題：EV 過壓報警是幾伏）
DEV 和 OMS2 的接線|那 EV 呢 => 那 EV 呢（上一題：DEV 和 OMS2 的接線）
DEV 跟 OMS1 怎麼接線|EV 呢 => EV 呢（上一題：DEV 跟 OMS1 怎麼接線）
DEV 和 OMS2 的組合重量|那 EV 呢 => 那 EV 呢（上一題：DEV 和 OMS2 的組合重量）
How do I wire the DEV and OMS2?|what about the EV? => what about the EV? (previous question: How do I wire the DEV and OMS2?)
DEV 和 OMS2 的接線|EV 跟 BVP 呢 => EV 跟 BVP 呢（上一題：DEV 和 OMS2 的接線）
DEV 和 OMS2 的接線|EV 跟 OMS2 呢 => EV 跟 OMS2 的接線
DEV 和 OMS2 的接線|只要 DEV => DEV 的接線
DEV 和 OMS2 的接線|那 EV 呢|重量呢 => 重量呢（上一題：那 EV 呢（上一題：DEV 和 OMS2 的接線））
DEV 和 OMS2 的接線|那 EV 呢|那 BVP 呢 => 那 BVP 呢（上一題：DEV 和 OMS2 的接線）
DEV 和 OMS2 的接線|那 EV 呢|只要 EV => 那 EV 呢（上一題：EV 的接線）
How do I wire the DEV and OMS2?|what about the EV?|and the weight? => and the weight? (previous question: what about the EV? (previous question: How do I wire the DEV and OMS2?))
"""


def talk(*turns):
    """The question the engine gets for the last of the turns, or the state of the ask-back it leads to."""
    state, last = {}, None
    for turn in turns:
        last = server.resolve_followup_question(turn, state, ENGINE)
        got = asked.spelling(last)
        state = {"pending": last, "candidates": list(got.names), "inferred": False} if got and got.ask else {"last": last}
    return last if "last" in state else state


class Conversations(unittest.TestCase):
    def test_the_last_question_keeps_the_customers_own_words(self):
        rows = [line.split(" => ") for line in TALKS.strip().splitlines()]
        self.assertGreaterEqual(len(rows), 60)
        for turns, want in rows:
            with self.subTest(turns):
                self.assertEqual(talk(*turns.split("|")), want)

    def test_a_model_named_before_goes_only_where_the_customer_chooses_from_the_row(self):
        for turns, want in (("DEV 和 OMS2 的接線|那 EV 呢", ["dev", "ev", "oms2"]), ("How do I wire the DEV and OMS2?|what about the EV?", ["dev", "ev", "oms2"]),
                            ("DEV 和 OMS2 的接線|那 EV 呢|重量呢", ["dev", "ev", "oms2"]), ("DEV 和 OMS2 的接線|EV 跟 BVP 呢", ["bvp", "dev", "ev", "oms2"]),
                            ("DEV 和 OMS2 的接線|只要 DEV", ["dev"]), ("DEV 和 OMS2 的接線|那 EV 呢|只要 EV", ["ev"])):
            with self.subTest(turns):
                self.assertEqual(sorted(RULE.route(talk(*turns.split("|")))), want)

    def test_the_item_of_this_turn_never_one_further_back(self):  # finding 50
        for turns, own, not_own in (("EV CN3 腳位|CN4 呢|那 DEV 的 CN3 呢", "CN3", "CN4"), ("EV 過壓報警是幾伏|欠壓呢|那 DEV 的過壓呢", "過壓", "欠壓"),
                                    ("EV 過壓報警是幾伏|保固呢|那 M1 過壓報警是幾伏", "過壓", "保固"), ("EV CN3 腳位|CN4 呢|DEV CN3 呢？", "CN3", "CN4"),
                                    ("What is the overvoltage alarm of the EV?|what about the weight?|what about the overvoltage alarm of the DEV?", "overvoltage", "weight")):
            with self.subTest(turns):
                got = talk(*turns.split("|"))
                self.assertIn(own, asked.about(got)[0])
                self.assertNotIn(not_own, got)
        self.assertIn("CN1 呢", talk("EV CN13 腳位", "那 DEV 的 CN1 呢"))
        self.assertEqual(talk("EV CN3 腳位", "CN4 呢", "那 DEV 呢"), "CN4 呢（上一題：DEV CN3 腳位）")

    def test_every_model_a_turn_names_is_looked_up(self):  # finding 4
        for turn in ("EV、OMS2 呢", "EV,OMS2呢", "那 EV/OMS2 呢", "EV OMS2", "EV 跟 OMS2 呢", "那EV和OMS2呢？"):
            with self.subTest(turn):
                self.assertEqual(talk("DEV 額定電流多少", turn), "EV 跟 OMS2 額定電流多少")
        self.assertEqual(talk("What is the rated current of DEV?", "EV, BVP?"), "What is the rated current of EV and BVP?")
        self.assertEqual(talk("DEV 額定電流多少", "EVDR-K045CQ 呢"), "EVDR-K045CQ 額定電流多少")
        self.assertEqual(RULE.route(talk("DEV 和 EV 有什麼差別", "那 BVP 呢")), ["bvp", "dev", "ev"])  # a comparison keeps both

    def test_it_is_what_was_asked_about(self):  # finding 7
        for turn in ("它的重量", "它支援 CANopen 嗎", "這台有煞車嗎", "what is its weight?", "does it support CANopen?", "Can I use it with 48V?"):
            with self.subTest(turn):
                got = talk("DEV 額定電流多少", turn)
                self.assertEqual(asked.about(got), (turn, "DEV 額定電流多少"))
                self.assertIn("dev", RULE.route(got))

    def test_another_model_put_right_after_the_answer(self):  # finding 7
        for turn in ("我是問 EV", "不是，我問的是 EV", "不對啦 我要 EV 的", "EV咧", "不是 DEV，是 EV", "我打錯了，是 EV", "I meant EV", "same for EV"):
            with self.subTest(turn):
                self.assertEqual(asked.plain(talk("DEV 額定電流多少", turn)), "EV 額定電流多少")

    def test_a_question_about_the_answer_takes_the_question_along(self):  # finding G2
        for turn in ("這是峰值還是額定", "單位是什麼", "你確定嗎", "這個答案準確嗎", "出處是哪一頁", "可以說詳細一點嗎", "講簡單一點", "再說一次", "用表格整理", "還有嗎",
                     "為什麼", "哪一頁", "are you sure?", "is that peak or rated?", "Which page?", "why?", "What is the unit?"):
            with self.subTest(turn):
                self.assertEqual(asked.about(talk("DEV 的額定電流是多少", turn)), (turn, "DEV 的額定電流是多少"))

    def test_a_question_with_something_of_its_own_stays_alone(self):
        for turn in ("轉速多少", "馬達卡住怎麼處理", "這台機器有保固嗎", "其他的規格書在哪", "手冊可以下載嗎", "你們有手冊嗎", "我知道了", "再見", "好的", "說明書給我", "沒有錯誤碼怎麼辦",
                     "鮑率預設值是多少", "什麼是 STO", "台達 ASDA-B3 的電流，它多大", "這台是台達的，電流多大", "其它的規格書在哪", "CANopen 是什麼，它怎麼用", "EV 的馬達線接反了，它會壞嗎", "EV 可以接 48V 嗎", "我要換成 EV 的馬達線",
                     "不要 EV", "What is the default baud rate?", "What time is it?", "How do I reset an alarm?", "Is CANopen the right choice, and is it fast?"):
            with self.subTest(turn):
                self.assertEqual(talk("DEV 額定電流多少", turn), turn)


# --- a list asked for whole ---
def reply(question, passage, lines, status="answer"):
    out = {"status": status, "answer_type": "detailed", "claims": [{"text": x.lstrip("- ").strip("| "), "passage": 1, "quote": x} for x in lines]}
    return mvp4.answer({"id": "x", "question": question}, {"text": json.dumps(out)}, [passage])


def section(doc, title):
    return next(dict(c) for c in CHUNKS if c["doc_id"] == doc and c["section_title"] == title)


class WholeList(unittest.TestCase):
    EV = section("ev-ss-en", "Features")
    BULLETS = [x for x in EV["text"].split("\n") if x.startswith("- ")]
    ZH = section("ev-ss-zh", "I/O (功能可設定)")
    ITEMS = [x for x in ZH["text"].split("\n") if x.startswith("- ")]
    FEATURES = section("ev-ss-zh", "特點")
    POINTS = [x for x in FEATURES["text"].split("\n") if x.startswith("- ")]
    ASKS = ["EV Series feature", "EV Series 有什麼特色 英文", "What features does the EV have?", "list the EV features", "What are all the features of the EV series?",
            "EV 的特點 in English", "EV 有哪些功能特點", "列出 EV 的特點", "EV 的特色有哪些？", "EV 的特點全部列給我", "EV 支援哪些功能", "EV 有什麼特色"]

    def test_the_items_the_limit_of_four_cut_off_are_added_as_printed(self):
        for q in self.ASKS:
            with self.subTest(q):
                c, lines = (self.EV, self.BULLETS) if mvp4.lang(q) == "en" else (self.FEATURES, self.POINTS)
                got = reply(q, c, lines[:4])
                self.assertEqual([x["quote"] for x in got["claims"]], lines)
                for b in lines:
                    self.assertIn(b[2:], got["reply"])
                self.assertTrue(all(x["cite"][0] == c["doc_id"] for x in got["claims"]))

    def test_a_list_in_another_language_is_not_mixed_into_the_reply(self):
        for q, c, lines in (("EV Series 有什麼特色 英文", self.FEATURES, self.POINTS), ("EV 有什麼特色", self.EV, self.BULLETS)):
            self.assertEqual([x["quote"] for x in reply(q, c, lines[:4])["claims"]], lines[:4])

    def test_the_features_need_not_be_the_first_four(self):
        got = reply("EV Series feature", self.EV, [self.BULLETS[i] for i in (0, 2, 5, 7)])
        self.assertEqual([c["quote"] for c in got["claims"]], self.BULLETS)

    def test_a_table_too(self):
        rows = [f"| {i} | S{i} | signal {i} |" for i in range(1, 9)]
        c = self.EV | {"text": "| Pin | Name | Use |\n|---|---|---|\n" + "\n".join(rows)}
        got = reply("Can you list every pin of the connector?", c, rows[:4])
        self.assertEqual([x["quote"] for x in got["claims"]], rows)
        self.assertEqual(got["claims"][-1]["text"], "Pin: 8; Name: S8; Use: signal 8")
        for q in ("What are pins 1 to 4?", "第 1~4 腳有哪些功能", "Which are the first four pins?"):
            self.assertEqual(len(reply(q, c, rows[:4])["claims"]), 4, q)
        picked = [rows[i] for i in (0, 3, 4, 6)]
        self.assertEqual([x["quote"] for x in reply("Which pins are reserved?", c, picked)["claims"]], picked)

    def test_a_table_of_cases_adds_only_the_rows_of_the_case_quoted(self):
        rows = [f"| no motion | cause {x} |" for x in "ABCDE"] + [f"| stops | cause {x} |" for x in "FGH"]
        c = self.EV | {"text": "| Case | Cause |\n|---|---|\n" + "\n".join(rows)}
        self.assertEqual([x["quote"] for x in reply("list all causes", c, rows[:4])["claims"]], rows[:5])

    def test_a_choice_of_the_model_stays_as_it_is(self):
        four = self.BULLETS[:4]
        same = [("EV 的特色有哪些？", self.FEATURES, self.POINTS[:3]),  # it did not reach the limit
                ("EV 的特色有哪些？", self.FEATURES, self.POINTS[:1]), ("EV features", self.EV, self.BULLETS),
                ("EV 怎麼控制電磁剎車", self.FEATURES, self.POINTS[:4]), ("Does the EV have RS-485?", self.EV, four), ("EV 的多台通訊協定叫什麼", self.FEATURES, self.POINTS[:4]),
                ("How does the EV brake?", self.EV, four), ("EV 可以接編碼器嗎", self.FEATURES, self.POINTS[:4]), ("EV 的轉矩限制怎麼設", self.FEATURES, self.POINTS[:4]),
                ("EV 哪些 IO 是高速的", self.ZH, [self.ITEMS[i] for i in (1, 3, 4, 5)])]
        for q, c, lines in same:
            with self.subTest(q):
                self.assertEqual([x["quote"] for x in reply(q, c, lines)["claims"]], lines)

    def test_a_condition_in_the_question_is_not_the_whole_table(self):
        rows = [f"| {i} | S{i} | 訊號 {i} |" for i in range(1, 9)]
        c = self.EV | {"section_title": "CN5 數位輸入/輸出", "text": "| 腳位 | 名稱 | 說明 |\n|---|---|---|\n" + "\n".join(rows)}
        for q in ("EV 有哪些警報可以用 ALM-RST 重置？", "EV CN5 的數位輸入腳位有哪些？", "EV 哪些警報不能重置", "EV CN5 哪些腳位是保留的", "EV 有哪些保護功能",
                  "EV CN5 有哪些腳位可以接 24V", "Which EV alarms can be reset?", "List the digital input pins of the EV CN5", "EV 馬達不轉有哪些原因",
                  "列出 EV 煞車相關的參數", "EV 有哪些高速輸入", "EV CN5 哪些腳位有預設功能",
                  "EV CN5 哪些腳位是 IO", "EV CN5 有哪幾個腳位是端子", "Which pins of the EV CN5 have functions?"):
            with self.subTest(q):
                self.assertEqual(len(reply(q, c, rows[:4])["claims"]), 4)
        for q in ("EV CN5 的腳位有哪些？", "EV 有哪些警報？", "列出 EV CN5 所有腳位", "List all pins of the EV CN5 connector", "請問 EV CN5 IO 連接器有哪些腳位？預設功能是什麼"):
            with self.subTest(q):
                self.assertEqual(len(reply(q, c, rows[:4])["claims"]), 8 if mvp4.lang(q) == "zh" else 4)

    def test_a_long_table_or_a_dropped_claim_adds_nothing(self):
        rows = [f"| {i} | S{i} |" for i in range(1, 40)]
        c = self.EV | {"text": "| Pin | Name |\n|---|---|\n" + "\n".join(rows)}
        self.assertEqual(len(reply("list all pins", c, rows[:4])["claims"]), 4)
        self.assertEqual(len(reply("EV features", self.EV, self.BULLETS[:3] + ["- not printed"])["claims"]), 3)

    def test_every_added_item_passes_the_check(self):
        with mock.patch.object(mvp4, "check", side_effect=mvp4.check) as check:
            reply("EV Series feature", self.EV, self.BULLETS[:4])
        self.assertEqual(check.call_count, 8)

    def test_the_groups_of_a_question_without_a_model_are_left_alone(self):
        out = {"status": "answer", "answer_type": "detailed", "claims": [{"text": b[2:], "passage": 1, "quote": b} for b in self.BULLETS[:4]]}
        got = mvp4.answer({"id": "x", "question": "有哪些特色"}, {"text": json.dumps(out)}, [self.EV], route="s1")
        self.assertEqual(len(got["claims"]), 4)


# --- what the model is told about such a question ---
class Told(unittest.TestCase):
    def user(self, q):
        return mvp4.messages(q, [])[1]["content"]

    def test_one_reading_both_readings_and_a_follow_up(self):
        one, both = self.user("DEV CAN 最高能跑多快"), self.user("DEV 最高能跑多快")
        self.assertIn("asks for the communication speed", one)
        self.assertNotIn("speed of the motor", one)
        self.assertTrue("the speed of the motor (r/min) or the communication speed" in both and "each" in both)
        later = self.user(asked.follow_up("那 pre-op 的碼呢", NMT))
        self.assertIn(f"那 pre-op 的碼呢（上一題：{NMT}）\n", later)
        self.assertIn("answer the new question, not the previous one", later)

    def test_every_other_question_is_sent_as_before(self):
        for q in Meaning.NONE + FollowUp.OWN + ["EV 的電源電壓範圍是多少？"]:
            with self.subTest(q):
                self.assertEqual(self.user(q), f"Question:\n{q}\n\nEvidence passages:\n\n")

    def test_every_reading_has_its_words(self):
        self.assertEqual({r.key for _, _, readings in asked._TWO_READINGS for r in readings}, set(mvp4.MEANS))


if __name__ == "__main__":
    unittest.main()
