"""A product name or another word mistyped (asked.spelling, asked.likely), docs/briefs/2026-12-22/10-typo.md."""
import os
import re
import unittest
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("DEXRAG_MVP", "3")
import asked
import build_typo
import desk
import flow
import mvp4
import retrieve
from demo import server

RULE = retrieve.Analyzer(retrieve.DEFAULT)
ENGINE = SimpleNamespace(rule=RULE)

READ = [("DVE 過壓報警是幾伏？", "DEV 過壓報警是幾伏？"), ("DEVV 過壓報警是幾伏？", "DEV 過壓報警是幾伏？"), ("BPV 的 PWM 頻率是多少？", "BVP 的 PWM 頻率是多少？"),
        ("LCl CN3 接腳定義", "LC1 CN3 接腳定義"), ("0MS2 的額定電流是多少？", "OMS2 的額定電流是多少？"), ("RSM1 校正", "RMS1 校正"),
        ("dve過壓報警是幾伏", "DEV過壓報警是幾伏"), ("What is the PWM frequency of the bpv?", "What is the PWM frequency of the BVP?"),
        ("DVE 的 PDO 怎麼設", "DEV 的 PDO 怎麼設"), ("0MS2C-N015RE 的額定電流", "OMS2C-N015RE 的額定電流"), ("0MS1C-NO10RE 的過電壓", "OMS1C-N010RE 的過電壓"), ("MlC-NO16RE 的過壓", "M1C-N016RE 的過壓"), ("Ml 的額定電流", "M1 的額定電流"),
        ("OMSl 減速比", "OMS1 減速比"), ("BPV 跟 DVE 差在哪", "BVP 跟 DEV 差在哪")]
ASK = [("BV 的 PWM 頻率是多少？", ("BVP",)), ("DEVX 的額定電流", ("DEV",)), ("DV 的額定電流", ("DEV",)), ("OS1 減速比", ("OMS1",)), ("MS1 減速比", ("OMS1", "RMS1")),
       ("EEV 的電源電壓", ("EV", "DEV")), ("AFSR-U500RA 的額定功率", ("AFSDR-U500RA",)), ("MOX 的警報", ("M0X", "OMX")),
       ("MOS2 的額定電流", ("OMS2",)), ("MOS2 溫度過高怎麼辦？", ("OMS2",)), ("MOS1 燒掉了要換哪一顆？", ("OMS1",)),  # or a transistor
       ("FAS 認證有嗎？", ("AFS",)), ("ASF 函式庫可以用嗎？", ("AFS",)), ("mie 的重量", ("M1E",)), ("VBP 電壓是多少？", ("BVP",)), ("BPV 閥可以用你們的驅動器嗎？", ("BVP",)), ("BPV 是背壓閥嗎", ("BVP",)),
       ("三菱 PLC 要怎麼接 DVE？", ("DEV",)), ("How do I connect a Siemens PLC to the DVE?", ("DEV",))]
SAME = [  # one product written for another, numbers, codes, words the manuals print, English, other makers' models
    "OMS3 的額定電流", "OMJ2 的額定電流", "RMS2 校正", "LC2 腳位", "M2 的額定電流", "PJI57 的重量", "04-01 預設值", "6040h 是什麼", "警報 E5", "CN3 腳位", "BV 油門怎麼設",
    "How do I use the BV throttle?", "REV 是什麼意思", "DEC 是什麼", "VE 這個 bit 是什麼", "RS 485 接線", "MIN 跟 MAX", "I've got a drive", "5 ml", "What is the limit of it",
    "The mic is broken", "LCD 螢幕", "EVE 電池", "ABB ACS355 的電流", "M1A 接頭", "LC1D09 接觸器", "Emit a signal on DO1", "dv/dt 是多少", "ELVDR-K020CQ 最大電流是多少", "AF 跟 AFT", "多少 VE",
    # another maker's model
    "台達 DVE 系列驅動器的過壓報警是幾伏？", "台達的 DVE 過壓報警是幾伏？", "Delta DVE 變頻器的過壓報警是幾伏？", "安川 EDV 驅動器的額定電流", "Mitsubishi BPV 驅動器跟你們差在哪？", "Omron OSM1 的額定電流",
    "DVE（台達）的額定電流", "台達 DEVX 的額定電流", "三菱 0MS1C-N010RE 的額定電流",
    # things of their own: grease, a filter, a reluctance motor, a converter
    "MoS2 潤滑脂可以用在關節模組嗎？", "Can I use MoS2 grease?", "MOS2 潤滑脂", "lcl 濾波器要接在哪裡？", "LCL 濾波器", "LCl filter 要接在哪裡？", "LCI 是什麼？", "RSM 磁阻馬達可以驅動嗎？", "RSM motor 的額定電流是多少？",
    # effective values
    "馬達額定 Irms 是多少？", "Vrms limit", "Urms 是多少", "Trms 怎麼算", "Nrms", "rmsV", "10 rmsA", "Irms1 是多少", "RRMS"]
NAMED = ["DEV 跟 DVE 差在哪", "bvp 的 bv 油門", "OMS 2 的額定電流是多少？", "ＯＭＳ２ 的額定電流是多少？", "D EV 的警報 5", "OMSX 的 BV"]


class Reading(unittest.TestCase):
    def test_a_slip_of_the_hand_is_read_as_the_product(self):
        for q, want in READ:
            with self.subTest(q):
                got = asked.spelling(q)
                self.assertEqual((got.text, got.ask), (want, False))
                self.assertEqual(RULE.route(asked.corrected(q)), RULE.route(want))

    def test_what_is_less_sure_is_asked(self):
        for q, names in ASK:
            with self.subTest(q):
                got = asked.spelling(q)
                self.assertEqual((got.ask, set(got.names), got.text, asked.corrected(q)), (True, set(names), q, q))

    def test_everything_else_stays(self):
        for q in SAME + NAMED:
            with self.subTest(q):
                self.assertIsNone(asked.spelling(q))

    def test_small_letters_full_width_and_spaces_are_routed_as_before(self):
        for q, want in (("dev 過壓報警是幾伏？", ["dev"]), ("Bvp 的 Pwm 頻率是多少？", ["bvp"]), ("lc1 cn3 接腳定義", ["lc1"]), ("OMS 2 的額定電流是多少？", ["oms2"]),
                        ("ＯＭＳ２ 的額定電流是多少？", ["oms2"]), ("rms1 校正", ["rms1"])):
            with self.subTest(q):
                self.assertEqual(RULE.route(q), want)

    def test_the_names_are_the_registrys(self):
        with mock.patch.object(asked, "_model_names", lambda: {"QRT": "qrt"}):
            asked.spelling.cache_clear()
            self.assertIsNone(asked.spelling("DVE 過壓"))
            self.assertEqual(asked.spelling("QTR 過壓").text, "QRT 過壓")
        asked.spelling.cache_clear()

    def test_the_english_words_are_all_there(self):
        if not all(f.exists() for f in build_typo.DICTIONARIES):
            self.skipTest("no dictionary here")
        words = build_typo.dictionary()
        names = {n.upper() for n in asked._model_names()} | {n.upper() for n in asked.registry_names()}
        near = {w for w in words if re.fullmatch("[a-z0-9]{2,8}", w) and w.upper() not in names and any(asked.slip(w, n) for n in asked._model_names())}
        self.assertEqual(near, asked._ENGLISH_WORDS)


def engine(fact):
    e = server.DemoEngine.__new__(server.DemoEngine)
    e.rule, e.replay, e.llm_model, e.model_name = RULE, None, "m", "m"
    e.seen = []
    e._ask_fact = lambda q: (e.seen.append(q), dict(fact))[1]
    return e


FACT = {"status": "answer", "reply": "甲（DEV 手冊，第 3 頁）", "claims": [{"text": "甲", "title": "DEV 手冊", "pages": [3, 3], "quote": "甲"}], "trace": {"route": ["dev"]}, "timings": {}}
NONE = {"status": "abstain", "reply": mvp4.ABSTAIN["zh"], "claims": [], "trace": {"route": ["dev"]}, "timings": {}}


def ask(question, fact=FACT, choice="finish"):
    e = engine(fact)
    with mock.patch.object(flow, "choose", side_effect=lambda _e, q, *_: (e.seen.append(q), {"next": choice, "reason": ""})[1]):
        return e.ask(question), e.seen


class Answer(unittest.TestCase):
    def test_the_engine_reads_the_product_and_the_reply_says_so(self):
        got, seen = ask("DVE 過壓報警是幾伏？")
        self.assertEqual(seen, ["DEV 過壓報警是幾伏？"] * 2)
        self.assertEqual(got["reply"].split("\n"), ["您輸入「DVE」，以下依 DEV 回答。", FACT["reply"]])
        self.assertEqual((got["trace"]["corrected"]["typed"], got["trace"]["corrected"]["names"]), (["DVE"], ["DEV"]))
        out = desk.layout(got, "DVE 過壓報警是幾伏？")
        self.assertEqual((out["desk"], [a["text"] for a in out["sections"]["answer"]]), ("answer", ["您輸入「DVE」，以下依 DEV 回答。\n甲"]))
        self.assertEqual(ask("What does DVE alarm 5 mean?")[0]["reply"].split("\n")[0], 'You typed "DVE"; this answer is for the DEV.')

    def test_the_desk_still_knows_a_reply_without_an_answer(self):
        for choice in ("finish", "handoff"):
            got, _ = ask("DVE 過壓報警是幾伏？", NONE, choice)
            out, plain = desk.layout(got, "DVE 過壓報警是幾伏？"), desk.layout(ask("DEV 過壓報警是幾伏？", NONE, choice)[0], "DEV 過壓報警是幾伏？")
            self.assertEqual((out["desk"], out["sections"]["next"]), (plain["desk"], plain["sections"]["next"]))
            self.assertEqual(out["sections"]["answer"][0]["text"], "您輸入「DVE」，以下依 DEV 回答。\n" + plain["sections"]["answer"][0]["text"])

    def test_the_ask_back_offers_the_model_and_never_says_not_found(self):
        for q, names in ASK:
            with self.subTest(q):
                got, seen = ask(q, NONE, "handoff")
                self.assertEqual((got["status"], seen, set(got["state"]["candidates"])), ("clarify", [], set(names)))
                out = desk.layout(got, q)
                self.assertEqual((set(out["options"]), out["desk"]), (set(names), "model"))
                self.assertIn("您是指" if desk.lang(q) == "zh" else "Did you mean", out["text"])
                self.assertNotIn("無法確認", out["text"])

    def test_a_question_spelled_right_is_answered_as_before(self):
        got, seen = ask("DEV 過壓報警是幾伏？")
        self.assertEqual((got["reply"], got["trace"], seen), (FACT["reply"], FACT["trace"], ["DEV 過壓報警是幾伏？"] * 2))


def said(turn, **state):
    return server.resolve_followup_question(turn, state or None, ENGINE)


class Conversation(unittest.TestCase):
    Q = "BV 的 PWM 頻率是多少？"
    EV = "EV 的電源電壓範圍是多少？"

    def test_the_reply_to_the_ask_back_puts_the_name_in(self):
        for turn in ("BVP", "bvp", "是", "對", "yes", "對，BVP", "是 BVP", "BVP 系列"):
            with self.subTest(turn):
                self.assertIsNone(desk.front(turn))
                self.assertEqual(asked.names(said(turn, pending=self.Q, candidates=["BVP"])).upper(), "BVP 的 PWM 頻率是多少？")
        got = said("BPV", pending=self.Q, candidates=["BVP"])
        self.assertEqual((got, ask(got)[0]["trace"]["corrected"]["typed"]), ("BPV 的 PWM 頻率是多少？", ["BPV"]))  # and the reply says so
        self.assertEqual(said("不是，是 DEV", pending=self.Q, candidates=["BVP"]), "DEV 的 PWM 頻率是多少？")
        self.assertEqual(said("不是", pending=self.Q, candidates=["BVP"]), "PWM 頻率是多少？")
        self.assertEqual(said("是", pending="MS1 減速比", candidates=["OMS1", "RMS1"]), "是 MS1 減速比")  # still open: asked again
        self.assertEqual(said("EV 的站號怎麼設？", pending=self.Q, candidates=["BVP"]), "EV 的站號怎麼設？")

    def test_a_name_the_reply_turns_down_is_not_put_in(self):
        ms, devx, en = "MS1 減速比", "DEVX 的額定電流", "What is the rated current of the DEVX?"
        for pending, turn, want in (
                (devx, "不是 DEV，是 EV", "EV 的額定電流"), (devx, "不是 DEV 是 EV", "EV 的額定電流"), (devx, "EV，不是 DEV", "EV 的額定電流"), (devx, "DEV 不是，EV", "EV 的額定電流"),
                (devx, "DEV 不對，是 EV", "EV 的額定電流"), (devx, "不對，是 EV", "EV 的額定電流"), (devx, "是 DEV 不是 EV", "DEV 的額定電流"), (devx, "不是 DEV 啦，我要問的是 EV", "EV 的額定電流"),
                (devx, "不是 DEV 啦，是 EV 才對", "EV 的額定電流"), (devx, "不是 DEV", "額定電流"), (devx, "DEV 不是", "額定電流"), (devx, "不是DEV", "額定電流"), (devx, "是不是 DEV", "DEV 的額定電流"),
                (self.Q, "不是BVP，是 DEV", "DEV 的 PWM 頻率是多少？"), (self.Q, "不是 BVP", "PWM 頻率是多少？"), (self.Q, "不是 BVP，是 DEV 跟 EV", "DEV 跟 EV 的 PWM 頻率是多少？"),
                (ms, "不是 OMS1，是 RMS1", "RMS1 減速比"), (ms, "OMS1 不是，RMS1", "RMS1 減速比"), (ms, "不是 OMS1", "減速比"), (ms, "不是 OMS1 也不是 RMS1", "減速比"),
                (ms, "不是 OMS1 或 RMS1", "減速比"), (ms, "OMS1 跟 RMS1 都不是", "減速比"), (ms, "不是 OMS1 或 RMS1，是 OMJ1", "OMJ1 減速比"),
                (en, "not DEV, EV", "What is the rated current of the EV?"), (en, "EV, not DEV", "What is the rated current of the EV?"), (en, "No, the EV", "What is the rated current of the EV?"),
                (en, "no, not the DEV, it's the EV", "What is the rated current of the EV?"), (en, "DEV and EV", "What is the rated current of the DEV and EV?")):
            with self.subTest(pending=pending, turn=turn):
                self.assertEqual(said(turn, pending=pending, candidates=["DEV"]), want)
        for turn, route in (("不是 DEV，是別家的", []), ("不是 DEV，是 EV 的重量", ["ev"]), ("not the DEV, some other drive", [])):  # it says more
            with self.subTest(turn):
                self.assertEqual(RULE.route(said(turn, pending=devx, candidates=["DEV"])), route)
        for turn in ("不用 STO 可以運轉 EV 嗎？", "EV has no STO, how do I wire it?", "EV 不用 24V 可以嗎？", "EV 沒有接 CAN，不是 RS485，怎麼設站號？"):  # a condition of a new question
            with self.subTest(turn):
                self.assertIn(turn, said(turn, pending=devx, candidates=["DEV"]))
        for turn, want in (("我不是問 DEV，EV 的站號怎麼設？", "EV 的站號怎麼設？"), ("不是 DEV，是 EV 的重量", "EV 的重量")):  # without the old question
            with self.subTest(turn):
                got = said(turn, pending=devx, candidates=["DEV"])
                self.assertEqual((want in got, "額定電流" in got, RULE.route(got)), (True, False, ["ev"]), got)
        for turn in ("OMS1、RMS1", "OMS1/RMS1", "OMS1 & RMS1", "OMS1 跟 RMS1", "OMS1, RMS1", "OMS1 RMS1", "OMS1 和 RMS1 都要"):
            with self.subTest(turn):
                self.assertEqual(said(turn, pending=ms, candidates=["OMS1", "RMS1"]), "OMS1 跟 RMS1 減速比")
        for turn, want, typed in (("不是 DEV，是 BPV", "BVP 的額定電流", ["BPV"]), ("不是 OSM1，是 RSM1", "RMS1 的額定電流", ["RSM1"])):  # turned down, and the other mistyped
            got = said(turn, pending=devx, candidates=["DEV"])
            self.assertEqual((asked.corrected(got), list(asked.spelling(got).typed)), (want, typed))
        self.assertTrue(asked.spelling(said("不是 DEV", pending="DEVX", candidates=["DEV"])).ask)  # nothing is left to look up
        for pending, want in ((f"那 BV 呢（上一題：{self.EV}）", "電源電壓範圍是多少？"), (f"那 BV 的重量呢（上一題：{self.EV}）", "重量呢")):  # nor for the product before it
            self.assertEqual(said("不是 BVP", pending=pending, candidates=["BVP"]), want)

    def test_the_reply_always_says_which_name_was_read(self):
        dev, en = "DEV 過壓報警是幾伏？", "What is the rated current of the DEV?"
        for last, mid, turn, typed, name in ((dev, "那欠壓呢", "那 CL1 呢", "CL1", "LC1"), (dev, "那欠壓呢", "那 BPV 呢", "BPV", "BVP"), (dev, "那過載呢", "那 AFFS 呢", "AFFS", "AFS"),
                                             (en, "and peak?", "What about CL1?", "CL1", "LC1")):
            with self.subTest(turn=turn, last=last):
                second = said(mid, last=last)
                got = said(turn, last=second)
                reply, seen = ask(got)
                self.assertEqual((reply["trace"]["corrected"]["typed"], reply["trace"]["corrected"]["names"]), ([typed], [name]))
                self.assertIn(typed, reply["reply"].split("\n")[0])
                self.assertIn(mid.rstrip("?"), seen[-1])
                self.assertEqual(RULE.route(seen[-1]), RULE.route(name))
                after, _ = ask(said("那重量呢" if last == dev else "and the weight?", last=got))  # said once
                self.assertNotIn("corrected", after["trace"])
        for state in ({"candidates": ["DEV", "EV"]}, {"candidates": ["dev"], "inferred": True}):
            reply, _ = ask(said("dve", pending="額定電流是多少？", **state))
            self.assertEqual((reply["trace"]["corrected"]["typed"], reply["trace"]["corrected"]["question"]), (["dve"], "DEV 額定電流是多少？"))
        reply, seen = ask(said("OMSXX", pending="站號怎麼設？", candidates=["DEV", "OMSX"]))
        self.assertEqual((reply["trace"]["corrected"]["typed"], seen[-1]), (["OMSXX"], "OMSX 站號怎麼設？"))
        self.assertTrue(asked.spelling(said("那 MOS2 呢", last=said("那欠壓呢", last=dev))).ask)
        self.assertTrue(asked.spelling(said("那 FAS 呢", last=said("那過載呢", last=dev))).ask)

    def test_an_effective_value_or_a_filter_stays_with_the_question_before(self):
        for turn in ("那 Irms 呢", "那 Vrms 呢", "那 lcl 濾波器呢"):
            with self.subTest(turn):
                got = said(turn, last=self.EV)
                self.assertEqual((asked.spelling(got), RULE.route(got)), (None, ["ev"]))
        got = said("What about Irms?", last="What is the rated current of the DEV?")
        self.assertEqual((asked.spelling(got), RULE.route(got)), (None, ["dev"]))

    def test_a_mistyped_model_replies_to_an_ask_back(self):
        pending = "額定電流是多少？"
        self.assertEqual(asked.corrected(said("DVE", pending=pending, candidates=["DEV", "EV"])), "DEV " + pending)
        self.assertEqual(asked.corrected(said("DVE", pending=pending, candidates=["dev"], inferred=True)), "DEV " + pending)
        for inferred in (False, True):
            got = asked.spelling(said("DEVX", pending=pending, candidates=[], inferred=inferred))
            self.assertEqual((got.ask, got.text), (True, "DEVX " + pending))
        every = desk.options({})
        for turn in ("DVE", "dve", "devx"):
            self.assertEqual(desk.joined(turn, {"pending": pending, "candidates": every})["pending"], pending)
        self.assertIsNone(desk.joined("backlash", {"pending": pending, "candidates": every}))

    def test_a_short_follow_up_is_about_the_model_it_names(self):
        got = said("那 DVE 呢", last=self.EV)
        self.assertEqual((asked.corrected(got), asked.spelling(got).ask), ("DEV 的電源電壓範圍是多少？", False))
        self.assertEqual(said("那 EV 呢", last="DVE 的電源電壓範圍是多少？"), self.EV)
        got = said("那 DEVX 呢", last=self.EV)
        self.assertTrue(asked.spelling(got).ask)
        self.assertEqual(said("DEV", pending=got, candidates=["DEV"]), "DEV 的電源電壓範圍是多少？")
        got = said("那 DEVX 的保險絲要多大", last=self.EV)
        self.assertEqual((asked.spelling(got).ask, RULE.route(got)), (True, []))


class Words(unittest.TestCase):
    LIKELY = [("LC1 CN3街角", ["接腳"]), ("LC1 CN3接角", ["接腳"]), ("DEV 過鴨報警是幾伏？", ["過壓"]), ("DEV 過壓報警是幾福？", ["幾伏"]),
              ("M1 digtal ouput functions", ["digital", "output"]), ("m1 paramter 04-01 defualt value", ["parameter", "default"]),
              ("EV CANopne node id 預設", ["CANopen"]), ("BVP 編碼氣解析度", ["編碼器"]), ("EV 抱率設定", ["鮑率"]), ("DEV 斷子定義", ["端子"])]
    NONE = ["LC1 CN3 接腳定義", "DEV 的站號怎麼設？", "孔直徑多少", "型號不清楚但位置要準", "這是錯誤嗎", "EV 安裝在現場要注意什麼", "殺車怎麼接",  # 煞車 or 剎車
            "Which motors and valves work with it?", "Does the EV support PROFINET?", "Where is the writer of this manual?", "0MS2 J7", "MB-", "EVDR-K045CQ"]

    def test_a_word_that_sounds_like_or_is_one_letter_from_one_of_the_manuals(self):
        for q, want in self.LIKELY:
            with self.subTest(q):
                self.assertEqual([w for _, w in asked.likely(q)], want)
                self.assertEqual(asked.searched(q), " ".join([q, *want]))
                user = mvp4.messages(q, [])[1]["content"]
                self.assertTrue(q in user and all(f"可能是「{w}」" in user for w in want))
                self.assertIn(f"可能是「{want[0]}」", flow.messages(q, {})[1]["content"].split("\n")[1])

    def test_other_words_stay(self):
        for q in self.NONE:
            with self.subTest(q):
                self.assertEqual((asked.likely(q), asked.searched(q), mvp4.told(q)), ((), q, ""))

    def test_a_reading_is_found_behind_the_typing_error(self):
        self.assertEqual([r.key for r in asked.meant("EV 可以接幾福？")], [r.key for r in asked.meant("EV 可以接幾伏？")])

    def test_the_word_list_is_the_manuals(self):
        if not all(f.exists() for f in build_typo.DICTIONARIES):
            self.skipTest("no dictionary here")
        self.assertEqual(asked._typo_data()["words"].split(), build_typo.words(), "the manuals changed: run build_typo.py")


class CodeAlone(unittest.TestCase):
    def test_a_code_alone_is_answered_in_chinese_or_the_conversations_language(self):
        for q in ("MB-", "04-01", "6040h", "bvp", "LC1 J7", "STO", "BVP CN3"):
            with self.subTest(q):
                self.assertEqual((mvp4.lang(q), desk.lang(q)), ("zh", "zh"))
                for last, lang in (("What is the supply voltage of the EV?", "en"), ("EV 的電源電壓範圍是多少？", "zh")):
                    got = said(q, last=last)
                    self.assertEqual((mvp4.lang(got), desk.lang(got)), (lang, lang), got)
        self.assertEqual(mvp4.lang(asked.corrected(said("OXM", last="What is the supply voltage of the EV?"))), "en")
        for q in ("EV features", "WHAT IS STO", "hello", "HELP", "reset", "BVP alarm 5"):
            with self.subTest(q):
                self.assertEqual((mvp4.lang(q), desk.lang(q)), ("en", "en"))


if __name__ == "__main__":
    unittest.main()
