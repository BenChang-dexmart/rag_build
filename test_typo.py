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

READ = [('LCl CN3 接腳定義', 'LC1 CN3 接腳定義'),
        ('0MS2 的額定電流是多少？', 'OMS2 的額定電流是多少？'),
        ('0MS2C-N015RE 的額定電流', 'OMS2C-N015RE 的額定電流'),
        ('0MS1C-NO10RE 的過電壓', 'OMS1C-N010RE 的過電壓'),
        ('MlC-NO16RE 的過壓', 'M1C-N016RE 的過壓'),
        ('Ml 的額定電流', 'M1 的額定電流'),
        ('OMSl 減速比', 'OMS1 減速比'),
        ('Foo 0MS1C-N010RE 的額定電流', 'Foo OMS1C-N010RE 的額定電流')]
ASK = [('DVE 過壓報警是幾伏？', ('DEV',)),
        ('DEVV 過壓報警是幾伏？', ('DEV',)),
        ('BPV 的 PWM 頻率是多少？', ('BVP',)),
        ('RSM1 校正', ('RMS1',)),
        ('dve過壓報警是幾伏', ('DEV',)),
        ('What is the PWM frequency of the bpv?', ('BVP',)),
        ('DVE 的 PDO 怎麼設', ('DEV',)),
        ('BPV 跟 DVE 差在哪', ('BVP',)),
       ("BV 的 PWM 頻率是多少？", ("BVP",)), ("DEVX 的額定電流", ("DEV",)), ("DV 的額定電流", ("DEV",)), ("OS1 減速比", ("OMS1",)), ("MS1 減速比", ("OMS1", "RMS1")),
       ("EEV 的電源電壓", ("EV", "DEV")), ("AFSR-U500RA 的額定功率", ("AFSDR-U500RA",)), ("MOX 的警報", ("M0X", "OMX")),
       ("MOS2 的額定電流", ("OMS2",)), ("MOS2 溫度過高怎麼辦？", ("OMS2",)), ("MOS1 燒掉了要換哪一顆？", ("OMS1",)),  # or a transistor
       ("FAS 認證有嗎？", ("AFS",)), ("ASF 函式庫可以用嗎？", ("AFS",)), ("mie 的重量", ("M1E",)), ("VBP 電壓是多少？", ("BVP",)), ("BPV 閥可以用你們的驅動器嗎？", ("BVP",)), ("BPV 是背壓閥嗎", ("BVP",)),
       ("三菱 PLC 要怎麼接 DVE？", ("DEV",)), ("How do I connect a Siemens PLC to the DVE?", ("DEV",)),
       ("DVE 可以取代台達的驅動器嗎", ("DEV",)), ("三菱 0MS1C-N010RE 的額定電流", ("OMS1C-N010RE",))]
STRANGE = [  # beside a word that is not the manuals', perhaps the maker of another product: known by no list
    ("達妙 OSM1 的額定電流", ("OMS1",)), ("达妙 OSM1 的额定电流", ("OMS1",)), ("Damiao OSM1 rated current", ("OMS1",)), ("Foo OSM1 的額定電流", ("OMS1",)), ("步科 DVE 的額定電流", ("DEV",)),
    ("台達 DVE 系列驅動器的過壓報警是幾伏？", ("DEV",)), ("台達的 DVE 過壓報警是幾伏？", ("DEV",)), ("台达 DVE 的額定電流", ("DEV",)), ("臺達 DVE 的額定電流", ("DEV",)), ("臺达 DVE 的額定電流", ("DEV",)),
    ("Delta DVE 變頻器的過壓報警是幾伏？", ("DEV",)), ("安川 EDV 驅動器的額定電流", ("DEV",)), ("Mitsubishi BPV 驅動器跟你們差在哪？", ("BVP",)), ("Omron OSM1 的額定電流", ("OMS1",)),
    ("DVE（台達）的額定電流", ("DEV",)), ("DVE（步科）的額定電流", ("DEV",)), ("DVE 是步科的，額定電流多少", ("DEV",)), ("達妙公司的 OSM1 額定電流", ("OMS1",)), ("Kinco 驅動器 DVE 的電流", ("DEV",)),
    ("What is the rated current of the Kinco servo DVE?", ("DEV",)), ("What is the rated current of the OSM1 from Foo?", ("OMS1",)), ("Foo's DVE alarm 5", ("DEV",)), ("The DVE is made by Foo", ("DEV",)),
    ("DVE 可以取代步科 DVE 嗎", ("DEV",)), ("DVE 過壓，跟步科 DVE 一樣嗎", ("DEV",))]
SAME = [  # one product written for another, numbers, codes, words the manuals print, English, other makers' models
    "OMS3 的額定電流", "OMJ2 的額定電流", "RMS2 校正", "LC2 腳位", "M2 的額定電流", "PJI57 的重量", "04-01 預設值", "6040h 是什麼", "警報 E5", "CN3 腳位", "BV 油門怎麼設",
    "How do I use the BV throttle?", "REV 是什麼意思", "DEC 是什麼", "VE 這個 bit 是什麼", "RS 485 接線", "MIN 跟 MAX", "I've got a drive", "5 ml", "What is the limit of it",
    "The mic is broken", "LCD 螢幕", "EVE 電池", "ABB ACS355 的電流", "M1A 接頭", "LC1D09 接觸器", "Emit a signal on DO1", "dv/dt 是多少", "ELVDR-K020CQ 最大電流是多少", "AF 跟 AFT", "多少 VE",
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

    def test_a_name_beside_an_unknown_word_is_asked(self):
        for guard in (asked._MAKER, re.compile("(?!)")):  # without the list of makers too
            with mock.patch.object(asked, "_MAKER", guard):
                asked.spelling.cache_clear()
                for q, names in STRANGE:
                    with self.subTest(q, makers=guard is asked._MAKER):
                        got = asked.spelling(q)
                        self.assertEqual((got.ask, set(got.names), asked.corrected(q)), (True, set(names), q))
        asked.spelling.cache_clear()

    def test_common_words_do_not_authorize_a_swap(self):
        for q in ("DVE過鴨報警是幾伏", "請問一下 DVE 過壓怎麼處理", "我的 DVE 要接幾伏特", "DVE paramter 04-01", "How many outputs does my DVE have?", "BPV 跟 DVE 差在哪", "DVE 時常過載", "公司買的 DVE 過熱"):
            with self.subTest(q):
                self.assertTrue(asked.spelling(q).ask)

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
            self.assertEqual((asked.spelling("QTR 過壓").ask, asked.spelling("QTR 過壓").names), (True, ("QRT",)))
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
        got, seen = ask("0MS2 過壓報警是幾伏？")
        self.assertEqual(seen, ["OMS2 過壓報警是幾伏？"] * 2)
        self.assertEqual(got["reply"].split("\n"), ["您輸入「0MS2」，以下依 OMS2 回答。", FACT["reply"]])
        self.assertEqual((got["trace"]["corrected"]["typed"], got["trace"]["corrected"]["names"]), (["0MS2"], ["OMS2"]))
        out = desk.layout(got, "0MS2 過壓報警是幾伏？")
        self.assertEqual((out["desk"], [a["text"] for a in out["sections"]["answer"]]), ("answer", ["您輸入「0MS2」，以下依 OMS2 回答。\n甲"]))
        self.assertEqual(ask("What does 0MS2 alarm 5 mean?")[0]["reply"].split("\n")[0], 'You typed "0MS2"; this answer is for the OMS2.')

    def test_the_desk_still_knows_a_reply_without_an_answer(self):
        for choice in ("finish", "handoff"):
            got, _ = ask("0MS2 過壓報警是幾伏？", NONE, choice)
            out, plain = desk.layout(got, "0MS2 過壓報警是幾伏？"), desk.layout(ask("OMS2 過壓報警是幾伏？", NONE, choice)[0], "OMS2 過壓報警是幾伏？")
            self.assertEqual((out["desk"], out["sections"]["next"]), (plain["desk"], plain["sections"]["next"]))
            self.assertEqual(out["sections"]["answer"][0]["text"], "您輸入「0MS2」，以下依 OMS2 回答。\n" + plain["sections"]["answer"][0]["text"])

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


def turn_of(turn, state):
    """As the page and the worker do it: (the question the engine gets, None), or (None, the second ask-back)."""
    again = server.followup_handoff(turn, state, ENGINE)
    return (None, again) if again else (server.resolve_followup_question(turn, state, ENGINE), None)


class Conversation(unittest.TestCase):
    def test_conditions_and_agreed_model(self):
        state = {"pending": "DEVX 的額定電流", "candidates": ["DEV"]}
        for turn, want in (("對，24V 的", "DEV 的額定電流 24V 的"), ("DEV，不用 STO", "DEV 的額定電流 不用 STO"),
                           ("對，過壓幾伏？", "DEV 對，過壓幾伏？"), ("對，EV 保固幾年？", "對，EV 保固幾年？")):
            with self.subTest(turn):
                self.assertEqual(turn_of(turn, state), (want, None))

    def test_offer_boundaries(self):
        state = {"pending": "DEVX 的額定電流", "candidates": ["DEV"]}
        for turn in ("EV 保固幾年？", "What is the warranty of the EV?", "DEV 過壓報警幾伏？", "OMS2 可以用 48V 嗎？"):
            with self.subTest(turn):
                self.assertEqual(turn_of(turn, state), (turn, None))
        for q in ("步科，型號 DVE，過壓報警幾伏", "Kinco, model DVE, overvoltage?"):
            with self.subTest(q):
                self.assertEqual((asked.spelling(q).ask, asked.spelling(q).names), (True, ("DEV",)))
        for word, name in (("0MS2", "OMS2"), ("LCl", "LC1")):
            got = asked.spelling(word)
            self.assertEqual((got.ask, got.text), (False, name))
            self.assertEqual(asked.read_as(got, "zh"), f"您輸入「{word}」，以下依 {name} 回答。")


    Q = "BV 的 PWM 頻率是多少？"
    EV = "EV 的電源電壓範圍是多少？"

    def test_the_reply_to_the_ask_back_puts_the_name_in(self):
        for turn in ("BVP", "bvp", "是", "對", "yes", "對，BVP", "是 BVP", "BVP 系列"):
            with self.subTest(turn):
                self.assertIsNone(desk.front(turn))
                self.assertEqual(asked.names(said(turn, pending=self.Q, candidates=["BVP"])).upper(), "BVP 的 PWM 頻率是多少？")
        self.assertEqual(turn_of("BPV", {"pending": self.Q, "candidates": ["BVP"]})[1]["state"]["candidates"], ["BVP", "都不是"])
        self.assertEqual(said("不是，是 DEV", pending=self.Q, candidates=["BVP"]), "DEV 的 PWM 頻率是多少？")
        self.assertEqual(said("不是", pending=self.Q, candidates=["BVP"]), "PWM 頻率是多少？")
        self.assertEqual(said("是", pending="MS1 減速比", candidates=["OMS1", "RMS1"]), "MS1 減速比")  # still open: asked again
        self.assertEqual(said("EV 的站號怎麼設？", pending=self.Q, candidates=["BVP"]), "EV 的站號怎麼設？")

    def test_a_name_the_reply_turns_down_is_not_put_in(self):
        ms, devx, en = "MS1 減速比", "DEVX 的額定電流", "What is the rated current of the DEVX?"
        for pending, turn, want in (
                (devx, "不是 DEV，是 EV", "EV 的額定電流"), (devx, "不是 DEV 是 EV", "EV 的額定電流"), (devx, "EV，不是 DEV", "EV 的額定電流"), (devx, "DEV 不是，EV", "EV 的額定電流"),
                (devx, "DEV 不對，是 EV", "EV 的額定電流"), (devx, "不對，是 EV", "EV 的額定電流"), (devx, "是 DEV 不是 EV", "DEV 的額定電流"), (devx, "不是 DEV 啦，我要問的是 EV", "EV 的額定電流"),
                (devx, "不是 DEV 啦，是 EV 才對", "EV 的額定電流"), (devx, "不是 DEV", "額定電流"), (devx, "DEV 不是", "額定電流"), (devx, "不是DEV", "額定電流"), 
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
        for turn in ("EV 沒有接 CAN，不是 RS485，怎麼設站號？", "EV 不用 24V 電源可以嗎？"):  # a question of its own, with its condition
            with self.subTest(turn):
                self.assertEqual(said(turn, pending=devx, candidates=["DEV"]), turn)
        for turn, want in (("我不是問 DEV，EV 的站號怎麼設？", "EV 的站號怎麼設？"), ("不是 DEV，是 EV 的重量", "EV 的重量")):  # without the old question
            with self.subTest(turn):
                got = said(turn, pending=devx, candidates=["DEV"])
                self.assertEqual((want in got, "額定電流" in got, RULE.route(got)), (True, False, ["ev"]), got)
        for turn in ("OMS1、RMS1", "OMS1/RMS1", "OMS1 & RMS1", "OMS1 跟 RMS1", "OMS1, RMS1", "OMS1 RMS1", "OMS1 和 RMS1 都要"):
            with self.subTest(turn):
                self.assertEqual(said(turn, pending=ms, candidates=["OMS1", "RMS1"]), "OMS1 跟 RMS1 減速比")
        for turn, want, typed in (("不是 DEV，是 BPV", "BVP 的額定電流", ["BPV"]), ("不是 OSM1，是 RSM1", "RMS1 的額定電流", ["RSM1"])):  # turned down, and the other mistyped
            _, again = turn_of(turn, {"pending": devx, "candidates": ["DEV"]})
            self.assertIn(want.split()[0], again["state"]["candidates"])
            self.assertEqual(turn_of(want.split()[0], again["state"]), (want, None))
        self.assertIsNone(asked.spelling(said("不是 DEV", pending="DEVX", candidates=["DEV"])))  # nothing is left to look up
        for pending, want in ((f"那 BV 呢（上一題：{self.EV}）", "電源電壓範圍是多少？"), (f"那 BV 的重量呢（上一題：{self.EV}）", "重量呢")):  # nor for the product before it
            self.assertEqual(said("不是 BVP", pending=pending, candidates=["BVP"]), want)

    def test_the_question_is_kept_whatever_else_the_reply_says(self):
        zh, en = "DEVX 的額定電流", "What is the rated current of the DEVX?"
        for form, beside in (("不是，是 {}，謝謝", ""), ("不是，是 {} 模組", "模組"), ("不是，是 {}，麻煩您了", ""), ("不是，是 {}，非常感謝", ""), ("不是 DEV，是 {} 那台", ""), ("不是 DEV，標籤上寫 {}", "標籤上寫"),
                             ("不是 DEV，我們公司買的是 {}", "我們公司買的是"), ("不是 DEV，是 {} 無刷驅動器", ""), ("不是 DEV，看錯了，是 {}", ""), ("不是 DEV，是小台的 {}", "小台的"), ("不是 DEV，客戶用的是 {}", "客戶用的是"),
                             ("是 {}，剛剛打太快了", "剛剛打太快了"), ("{}，謝謝", ""), ("標籤上寫 {}", "標籤上寫"), ("不是 DEV，倉庫裡那批藍色外殼的 {} 才對", "倉庫裡那批藍色外殼的 才對"), ("是有編碼器的 {}", "有編碼器的"),
                             ("{} 有煞車的那款", "有煞車的那款"), ("不是，可以幫我查 {} 嗎？", ""), ("{} 的手冊", "手冊"), ("{}，要 EtherCAT 版", None)):  # what else it says stands beside the question
            for name in ("EV", "BVP", "OMS1"):
                turn = form.format(name)
                with self.subTest(turn):
                    if beside is None:
                        self.assertIn("EtherCAT", turn_of(turn, {"pending": zh, "candidates": ["DEV"]})[0])
                    else:
                        self.assertEqual(turn_of(turn, {"pending": zh, "candidates": ["DEV"]}), (f"{name} 的額定電流 {beside}".strip(), None))
        for form, beside in (("no, the {}, but thanks", ""), ("no, it's the {}", ""), ("not the DEV but the {}", ""), ("not DEV, my mistake, {}", " my mistake"), ("not the DEV, the {} please", ""), ("not DEV, it should be {}", ""),
                             ("it's the {} from last year's order", " from last year's order"), ("the {} with the encoder", " with the encoder"), ("not the DEV, we bought the blue {}", " we bought the blue"), ("DEV is wrong, {}", ""),
                             ("{} instead of DEV", ""), ("DEV? no, {}", "")):
            with self.subTest(form):
                self.assertEqual(turn_of(form.format("EV"), {"pending": en, "candidates": ["DEV"]}), ("What is the rated current of the EV?" + beside, None))
        for turn in ("不是 OMS1 就是 RMS1", "不是 OMS1，就是 RMS1", "不是 OMS1 就 RMS1", "OMS1 或 RMS1 都可以"):  # one of the two: both
            with self.subTest(turn):
                self.assertEqual(turn_of(turn, {"pending": "MS1 減速比", "candidates": ["OMS1", "RMS1"]}), ("OMS1 跟 RMS1 減速比", None))
        for turn in ("EV 的重量", "EV 重量呢", "不是 DEV，是 EV 的重量", "the weight of the EV", "EV weight"):  # another item: its own question
            with self.subTest(turn):
                got, _ = turn_of(turn, {"pending": zh, "candidates": ["DEV"]})
                self.assertEqual((RULE.route(got), "額定電流" in got), (["ev"], False))

    def test_a_no_never_brings_the_same_name_back(self):
        for turn in ("不是", "不是，謝謝", "都不是", "不是 DEV", "DEV 不是", "不是DEV系列", "no", "No, thanks", "none of these", "neither", "不是，是電晶體", "不是，是達妙的 DVE", "不是 DEV，是 DEVX", "不是，是別家的"):
            for pending in ("DEVX 的額定電流", "達妙 DVE 的額定電流", "What is the rated current of the DEVX?", "DEVX", "那 DEVX 呢（上一題：EV 的電源電壓範圍是多少？）"):
                with self.subTest(turn, pending=pending):
                    got, again = turn_of(turn, {"pending": pending, "candidates": ["DEV"]})
                    self.assertIsNone(again)
                    self.assertEqual((RULE.route(got), asked.spelling(got)), ([], None), got)
        self.assertEqual(turn_of("不是，是電晶體", {"pending": "MOS2 溫度過高怎麼辦？", "candidates": ["OMS2"]})[0], "電晶體 溫度過高怎麼辦？")

    def test_an_unclear_reply_is_asked_once_more_with_the_options(self):
        for turn, pending, names in (("不確定", "DEVX 的額定電流", ["DEV"]), ("不是 DEV 嗎？", "DEVX 的額定電流", ["DEV"]), ("什麼意思？", "DEVX 的額定電流", ["DEV"]), ("DEVX", "What is the rated current of the DEVX?", ["DEV"]), ("what?", "DEVX 的額定電流", ["DEV"]),
                                     ("是", "MS1 減速比", ["OMS1", "RMS1"]), ("不只 DEV，還有 EV", "DEVX 的額定電流", ["DEV", "EV"]), ("DEV 以外的", "DEVX 的額定電流", ["DEV"]), ("不是 DEV 的話就 EV", "DEVX 的額定電流", ["DEV", "EV"]),
                                     ("不是，是 DEV", "DEVX 的額定電流", None), ("不用 STO 可以運轉 EV 嗎？", "DEVX 的額定電流", ["DEV", "EV"]), ("EV 跟 DEV 不是同一款嗎？", "DEVX 的額定電流", ["DEV", "EV"]), ("OMS3", "DEVX 的額定電流", ["DEV"]),
                                     ("not only the DEV but the EV", "What is the rated current of the DEVX?", ["DEV", "EV"]), ("not sure, maybe DEV", "What is the rated current of the DEVX?", ["DEV"])):
            with self.subTest(turn):
                lang = desk.lang(pending)
                got, again = turn_of(turn, {"pending": pending, "candidates": list(asked.spelling(pending).names)})
                self.assertIsNone(got)
                self.assertEqual((again["status"], again["state"]), ("clarify", {"pending": pending, "candidates": [*(names or ["DEV"]), asked.NONE_OF[lang]]}))
                out = desk.layout(again, turn)
                self.assertEqual((out["desk"], out["lang"], out["options"]), ("model", lang, again["state"]["candidates"]))
                self.assertEqual(turn_of(turn, again["state"])[1], None)  # and never a third time
                self.assertIsNone(asked.spelling(turn_of(turn, again["state"])[0]))
                none, _ = turn_of(asked.NONE_OF[lang], again["state"])
                self.assertEqual((RULE.route(none), asked.spelling(none)), ([], None))
                self.assertEqual(RULE.route(turn_of(again["state"]["candidates"][0], again["state"])[0]), RULE.route(again["state"]["candidates"][0]))

    def test_a_good_or_ok_is_a_yes_to_the_one_name_offered(self):
        q = "DEVX 的額定電流"
        for turn in ("好", "好的", "OK", "ok。", "okay"):
            for names in (["DEV"], ["DEV", "都不是"]):
                with self.subTest(turn, names=names):
                    state = {"pending": q, "candidates": names}
                    self.assertEqual((desk.accepts(turn, state), turn_of(turn, state)), (True, ("DEV 的額定電流", None)))
            for state in (None, {}, {"last": q}, {"pending": q, "candidates": ["OMS1", "RMS1"]}, {"pending": q, "candidates": desk.options({})}, {"pending": q, "candidates": ["DEV"], "inferred": True}):
                self.assertFalse(desk.accepts(turn, state))
        self.assertFalse(any(desk.accepts(x, {"pending": q, "candidates": ["DEV"]}) for x in ("謝謝", "收到", "不用了", "thanks", "👍")))

    def test_a_yes_with_a_courtesy_or_a_particle_is_a_yes(self):
        for q, want, turns in (("DEVX 的額定電流", "DEV 的額定電流", ("好喔", "好啊", "好的，謝謝", "嗯好", "是滴", "對滴", "沒問題", "可以", "行啊", "對齁", "嗯，就是它")),
                               ("What is the rated current of the DEVX?", "What is the rated current of the DEV?", ("OK 謝謝", "ok thanks", "sure", "yup", "Sure, thank you", "ＯＫ", "yes, that's it", "OK, thank you very much"))):
            for turn in turns:
                with self.subTest(turn):
                    state = {"pending": q, "candidates": ["DEV"]}
                    self.assertTrue(desk.front(turn) is None or desk.front(turn) == "thanks" and desk.accepts(turn, state))
                    self.assertEqual(turn_of(turn, state), (want, None))

    def test_of_course_and_a_yes_said_three_times(self):
        state = {"pending": "dve 額定電流", "candidates": ["DEV"]}
        for turn in ("當然", "當然是啊", "当然", "當然可以", "是是是", "是是", "哈哈對啦打錯", "哈哈，對", "當然囉，謝謝"):
            with self.subTest(turn):
                self.assertTrue(desk.accepts(turn, state))
                self.assertEqual(turn_of(turn, state), ("DEV 額定電流", None))
        for turn, want in (("當然不是", "額定電流"), ("當然不是，是 EV", "EV 額定電流"), ("當然是 EV", "EV 額定電流"), ("是不是 EV？", "EV 額定電流")):
            with self.subTest(turn):
                self.assertFalse(desk.accepts(turn, state))
                self.assertEqual(turn_of(turn, state), (want, None))

    def test_a_language_asked_for_asks_back_and_answers_in_it(self):
        for q, name, want, turns in (("DVE 過壓報警是幾伏", "DEV 過壓報警是幾伏", "en", ("English please", "in English please", "用英文", "請用英文回答", "可以用英文嗎？")),
                                     ("DVE overvoltage alarm?", "DEV overvoltage alarm?", "zh", ("中文", "請用中文", "可以說中文嗎"))):
            for turn in turns:
                for names in (["DEV"], ["DEV", asked.NONE_OF["zh" if want == "en" else "en"]]):
                    with self.subTest(turn, names=names):
                        waits, offer = turn_of(turn, {"pending": q, "candidates": names})
                        self.assertIsNone(offer)
                        got = asked.spelling(waits)
                        self.assertEqual((got.ask, got.names, asked.plain(waits), mvp4.lang(waits)), (True, ("DEV",), q, want))
                        then, _ = turn_of("DEV", {"pending": waits, "candidates": ["DEV"]})
                        self.assertEqual((asked.plain(then), mvp4.lang(then)), (name, want))
        q, state = "DVE 過壓報警是幾伏", {"pending": "DVE 過壓報警是幾伏（請改用英文回答）", "candidates": ["DEV"]}  # asked in English already: never a third time
        for turn, want, lang in (("中文", "過壓報警是幾伏", "zh"), ("English please", "過壓報警是幾伏", "en"), ("不確定", "過壓報警是幾伏", "en"), ("對", "DEV 過壓報警是幾伏", "en")):
            with self.subTest(turn):
                then, offer = turn_of(turn, state)
                self.assertEqual((asked.plain(then), mvp4.lang(then), asked.spelling(then), offer), (want, lang, None, None))
        self.assertIsNotNone(turn_of("不確定", {"pending": q + "（請用英文回答）", "candidates": ["DEV"]})[1])  # the customer's own words: the first time
        for turn, want in (("EV and OMS2", "What is the weight of the EV and OMS2?"), ("neither", "What is the weight?")):  # the words between the names stay English
            waits, _ = turn_of("中文", {"pending": "What is the weight of the DVE?", "candidates": ["DEV"]})
            with self.subTest(turn):
                then, _ = turn_of(turn, {"pending": waits, "candidates": ["DEV"]})
                self.assertEqual((asked.plain(then), mvp4.lang(then)), (want, "zh"))
        for turn in ("英文手冊第幾頁", "過壓的英文怎麼說"):  # no request
            self.assertNotIn("回答）", turn_of(turn, {"pending": "DVE 過壓報警是幾伏", "candidates": ["DEV"]})[0])

    def test_a_reply_that_only_puts_a_name_forward_picks_it(self):
        for q, want, forms in (("DEVX 的額定電流", "{} 的額定電流", ("那 {} 呢？", "那麼 {} 呢", "會不會是 {}？", "可能是 {}？", "也許是 {}", "換成 {} 呢？", "改成 {}", "如果是 {} 呢？", "是不是 {}？", "還是 {}？", "是 {} 嗎？", "{} 吧？", "要不要改查 {}？", "有沒有可能是 {}？", "{} 也行嗎？", "是 {} 對不對？", "{} 怎麼樣？", "我記錯了，應該是 {} 吧？", "不然 {} 呢？")),
                               ("What is the rated current of the DEVX?", "What is the rated current of the {}?", ("How about {}?", "What about the {}?", "Maybe {}?", "Could it be {}?", "Is it the {}?", "Perhaps the {}?", "Did you mean {}?", "Can you check the {}?", "Hmm, might be the {}?", "What if it's {}?", "Should be the {}, shouldn't it?"))):
            for form in forms:
                for name in ("EV", "DEV", "OMS2"):
                    with self.subTest(form.format(name)):
                        self.assertEqual(turn_of(form.format(name), {"pending": q, "candidates": ["DEV"]}), (want.format(name), None))
        self.assertEqual(turn_of("那 OSM2 呢？", {"pending": "DEVX 的額定電流", "candidates": ["DEV"]})[1]["state"]["candidates"], ["DEV", "OMS2", "都不是"])
        for turn in ("OMS3 呢？", "難道不是 DEV 嗎？"):  # no name of ours; a denial inside a question
            self.assertEqual(turn_of(turn, {"pending": "DEVX 的額定電流", "candidates": ["DEV"]})[1]["state"]["candidates"], ["DEV", "都不是"])

    def test_every_name_an_ask_back_can_offer_is_read_in_the_reply(self):
        def slips(name):
            for i in range(len(name)):
                yield from (name[:i] + name[i + 1:], name[:i + 1] + name[i:], name[:i] + name[i + 1:i + 2] + name[i] + name[i + 2:])
                yield from (name[:i] + c + name[i + 1:] for c in "0O1lI")

        for form, lang in (("{} 的 PDO 怎麼設", "zh"), ("What is the PDO mapping of the {}?", "en")):
            offered = {}  # a name -> (the question that is asked back, the names it offers)
            for name in asked._offerable():
                for word in slips(name):
                    if (got := asked.spelling(form.format(word))) and got.ask:
                        for n in got.names:
                            offered.setdefault(n, (got.text, got.names))
            self.assertEqual(set(offered), set(asked._offerable()))  # nothing is offered from outside the table, and all of it can be
            for name, (question, names) in offered.items():
                want = form.format(name)
                for state in (ask(question)[0]["state"], {"pending": question, "candidates": [*names, asked.NONE_OF[lang]]}):
                    for turn in (name, f"「{name.lower()}」。", *(("是 " + name, f"那 {name} 呢？") if lang == "zh" else (f"it's the {name}", f"How about {name}?"))):
                        with self.subTest(turn, question=question):
                            got, again = turn_of(turn, state)
                            self.assertEqual((again, asked.names(got).casefold()), (None, asked.names(want).casefold()))
                            self.assertEqual(ask(got)[0]["status"], "answer")
                got, again = turn_of(asked.NONE_OF[lang], {"pending": question, "candidates": [*names, asked.NONE_OF[lang]]})
                self.assertEqual((again, asked.spelling(got)), (None, None))
                self.assertNotIn(name.casefold(), got.casefold())
        back, _ = ask(said("那 OXM 呢", last="EV 的 PDO 怎麼設"))
        self.assertIn("OMX", turn_of("OMX", back["state"])[0])

    def test_the_same_question_about_another_product(self):
        for turn in ("EV 也一樣嗎？", "EV 也有嗎？", "EV 也是嗎", "EV too?", "Is it the same for EV?"):
            with self.subTest(turn):
                self.assertEqual(turn_of(turn, {"pending": "DEVX 有 CANopen 嗎", "candidates": ["DEV"]}), ("EV 有 CANopen 嗎", None))
        self.assertEqual(turn_of("EV 跟 DEV 一樣嗎？", {"pending": "DEVX 有 CANopen 嗎", "candidates": ["DEV"]}), ("EV 跟 DEV 一樣嗎？", None))

    def test_the_question_stays_the_same_over_several_turns(self):
        for first, second, third, want in (("OMS1 的額定電流多少", "那 OSM2 呢", "那 EV 呢？", "EV 的額定電流多少"), ("OMS1 的額定電流多少", "那 OSM2 呢", "會不會是 BVP？", "BVP 的額定電流多少"),
                                           ("What is the rated current of the OMS1?", "and the OSM2?", "How about EV?", "What is the rated current of the EV?")):
            with self.subTest(third):
                back, _ = ask(said(second, last=first))
                self.assertEqual(turn_of(third, back["state"]), (want, None))

    def test_a_question_with_its_own_content_stands_alone(self):
        for turn in ("那 EV 的重量呢？", "那 EV 的保固呢", "會不會是 EV 的重量？", "EV 會不會過熱", "換成 EV 可以用 48V 嗎？", "那重量呢", "那重量呢？",
                     "How about the weight of the EV?", "Maybe EV, but what is its weight?", "Could the EV run on 48V?"):
            with self.subTest(turn):
                self.assertEqual(turn_of(turn, {"pending": "DEVX 的額定電流", "candidates": ["DEV"]}), (turn, None))
        for turn, want in (("對 但是我想問重量", "DEV 對 但是我想問重量"), ("好喔，那重量呢", "DEV 好喔，那重量呢"), ("sure, what about the weight?", "DEV sure, what about the weight?")):
            with self.subTest(turn):
                self.assertEqual(turn_of(turn, {"pending": "DEVX 的額定電流", "candidates": ["DEV"]}), (want, None))

    def test_the_one_name_beside_a_denial_of_something_else_is_picked_the_second_time(self):
        zh, en = "DEVX 的額定電流", "What is the rated current of the DEVX?"
        for pending, turn, want in ((zh, "是 EV，不是那個舊款", "EV 的額定電流 不是那個舊款"), (zh, "EV，不是額定是峰值", "EV 的額定電流 不是額定是峰值"), (zh, "不是新款，是 EV", "EV 的額定電流 不是新款"),
                                    (en, "EV, not rated but peak", "What is the rated current of the EV? not rated but peak"), (en, "not the old one, it's the EV", "What is the rated current of the EV? not the old one")):
            with self.subTest(turn):
                _, again = turn_of(turn, {"pending": pending, "candidates": ["DEV"]})
                self.assertEqual(turn_of(turn, again["state"]), (want, None))
        for turn in ("不只 EV", "EV 以外的", "沒有 EV", "不知道是不是 EV", "EV 或 BVP，不是那個舊款", "EV 不是舊款", "anything but EV"):  # the denial is about the name, or two are named
            with self.subTest(turn):
                self.assertEqual(turn_of(turn, {"pending": zh, "candidates": ["DEV", "EV", "都不是"]}), ("額定電流", None))

    def test_a_name_said_to_be_a_typing_error_is_not_put_in_beside_another(self):
        zh, en = "DEVX 的額定電流", "What is the rated current of the DEVX?"
        for pending, turn, want in ((zh, "EV，DEV 那個打錯了", "EV 的額定電流"), (zh, "DEV 打錯了，是 EV", "EV 的額定電流"), (zh, "EV，DEV 是我打錯的", "EV 的額定電流"), (zh, "DEV 寫錯了，EV 的重量", "EV 的重量"),
                                    (en, "EV, DEV was a typo", "What is the rated current of the EV?"), (en, "the DEV is a typo, EV", "What is the rated current of the EV?"), (en, "EV, the DEV was mistyped", "What is the rated current of the EV?"),
                                    # the customer mistyped, no name is said to be the error, or the only one is
                                    (zh, "EV，我打錯了", "EV 的額定電流"), (zh, "DEV 打錯了", "DEV 的額定電流"), (zh, "DEV，剛剛 DEV 打錯了", "DEV 的額定電流 剛剛 打錯了"), (en, "sorry, typo, EV", "What is the rated current of the EV?")):
            with self.subTest(turn):
                self.assertEqual(turn_of(turn, {"pending": pending, "candidates": ["DEV"]}), (want, None))
        for turn in ("我把 EV 打錯成 DEV", "EV，DEV 沒打錯", "EV 跟 DEV 都打錯了"):  # not that, or not one of them
            with self.subTest(turn):
                got, again = turn_of(turn, {"pending": zh, "candidates": ["DEV"]})
                self.assertTrue(again or {"ev", "dev"} <= set(RULE.route(got)), got)

    def test_a_bare_question_word_beside_the_name_asks_the_waiting_question(self):
        zh, en = "DVE 的額定電流多少", "What is the rated current of the DVE?"
        for pending, turn, want in ((zh, "EV 是多少？", "EV 的額定電流多少"), (zh, "那 EV 多少", "EV 的額定電流多少"), (zh, "EV 是幾？", "EV 的額定電流多少"), (zh, "不是 DEV，EV 是多少？", "EV 的額定電流多少"), (zh, "對，是多少？", "DEV 的額定電流多少"),
                                    (en, "How much is the EV?", "What is the rated current of the EV?"), (en, "What is it for the EV?", "What is the rated current of the EV?")):
            with self.subTest(turn):
                self.assertEqual(turn_of(turn, {"pending": pending, "candidates": ["DEV"]}), (want, None))
        for turn in ("EV 多少錢？", "EV 多少 A", "EV 是幾A呢？", "EV 是幾伏？", "EV 的重量是多少？", "EV 有幾軸？", "How much does the EV cost?", "How many poles does the EV have?", "EV 是什麼？"):  # its own question
            with self.subTest(turn):
                self.assertEqual(turn_of(turn, {"pending": zh, "candidates": ["DEV"]}), (turn, None))
        for pending in ("DVE 支援 CANopen 嗎", "DVE 怎麼接線", "DVE 這幾天一直報警怎麼辦", "How do I wire the DVE?", "What is the DVE?", "What is the wiring of the DVE?"):  # no amount is asked there
            for turn in ("EV 是多少？", "EV 多少", "How much is the EV?", "What is it for the EV?", "是多少？"):
                with self.subTest(pending=pending, turn=turn):
                    self.assertEqual(turn_of(turn, {"pending": pending, "candidates": ["DEV"]}), (turn, None))
        for turn in ("What is it for, the EV?", "EV, what is it for?"):  # its use
            with self.subTest(turn):
                self.assertEqual(turn_of(turn, {"pending": en, "candidates": ["DEV"]}), (turn, None))

    def test_the_word_left_out_takes_its_article_and_preposition_along(self):
        for q, want in (("What is the rated current of the DEVX?", "What is the rated current?"), ("How do I connect a PLC to the DEVX drive?", "How do I connect a PLC?"), ("Does the DEVX support CANopen?", "Does it support CANopen?"),
                        ("What is the DEVX rated current?", "What is the rated current?"), ("How do I wire the DEVX?", "How do I wire it?"), ("DEVX rated current", "rated current"),
                        ("and the DEVX? (previous question: What is the rated current of the EV?)", "What is the rated current?"), ("在 DEVX 上怎麼設站號", "怎麼設站號"), ("把 DEVX 接到 PLC 要用什麼線", "接到 PLC 要用什麼線"),
                        ("My DEVX shows alarm 5, what should I do?", "It shows alarm 5, what should I do?"), ("Is there a brake on the DEVX?", "Is there a brake?"), ("Show me the DEVX manual", "Show me the manual")):
            with self.subTest(q):
                self.assertEqual(turn_of("no", {"pending": q, "candidates": ["DEV"]}), (want, None))

    def test_full_width_letters_are_read_like_the_others(self):
        for q in ("ＤＶＥ 額定電流", "ｄｖｅ 額定電流"):
            with self.subTest(q):
                back, seen = ask(q)
                self.assertEqual((back["status"], back["state"]["candidates"], seen), ("clarify", ["DEV"], []))
                self.assertEqual(turn_of("是", back["state"]), ("DEV 額定電流", None))
                self.assertEqual(turn_of("ＥＶ", back["state"]), ("EV 額定電流", None))
        for q, want in (("０ＭＳ２ 額定電流", "OMS2 額定電流"), ("０ＭＳ１Ｃ－ＮＯ１０ＲＥ 額定電流", "OMS1C-N010RE 額定電流")):
            with self.subTest(q):
                self.assertEqual(ask(q)[1], [want] * 2)
        self.assertEqual(ask(said("那 ０ＭＳ２ 呢", last=self.EV))[1][0], "OMS2 的電源電壓範圍是多少？")
        self.assertEqual(ask(said("ＤＶＥ", pending="額定電流是多少？", candidates=["DEV", "EV"]))[0]["state"]["candidates"], ["DEV"])
        self.assertIsNone(asked.spelling("ＯＭＳ２ 的額定電流"))

    def test_a_name_mistyped_again_is_read_beside_an_unknown_word_and_said(self):
        got, again = turn_of("DVE", {"pending": "Foo DEVX 的額定電流", "candidates": ["DEV"]})
        self.assertIsNone(got)
        self.assertEqual(turn_of("DEV", again["state"]), ("Foo DEV 的額定電流", None))

    def test_the_reply_always_says_which_name_was_read(self):
        dev, en = "DEV 過壓報警是幾伏？", "What is the rated current of the DEV?"
        for last, mid, turn, typed, name in ((dev, "那欠壓呢", "那 CL1 呢", "CL1", "LC1"), (dev, "那欠壓呢", "那 BPV 呢", "BPV", "BVP"), (dev, "那過載呢", "那 AFFS 呢", "AFFS", "AFS"),
                                             (en, "and peak?", "What about CL1?", "CL1", "LC1")):
            with self.subTest(turn=turn, last=last):
                second = said(mid, last=last)
                got = said(turn, last=second)
                reply, seen = ask(got)
                self.assertEqual((reply["state"]["candidates"], seen), ([name], []))
                self.assertIn(typed, reply["reply"].split("\n")[0])
                got, _ = turn_of(name, reply["state"])
                self.assertIn(mid.rstrip("?"), got)
                self.assertEqual(RULE.route(got), RULE.route(name))
                after, _ = ask(said("那重量呢" if last == dev else "and the weight?", last=got))  # said once
                self.assertNotIn("corrected", after["trace"])
        for state in ({"candidates": ["DEV", "EV"]}, {"candidates": ["dev"], "inferred": True}):
            reply, _ = ask(said("dve", pending="額定電流是多少？", **state))
            self.assertEqual((reply["state"]["candidates"], reply["state"]["pending"]), (["DEV"], "dve 額定電流是多少？"))
        reply, seen = ask(said("OMSXX", pending="站號怎麼設？", candidates=["DEV", "OMSX"]))
        self.assertEqual((reply["state"]["candidates"], reply["state"]["pending"], seen), (["OMSX"], "OMSXX 站號怎麼設？", []))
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
        self.assertEqual(asked.corrected(said("DVE", pending=pending, candidates=["DEV", "EV"])), "DVE " + pending)
        self.assertEqual(asked.corrected(said("DVE", pending=pending, candidates=["dev"], inferred=True)), "DVE " + pending)
        for inferred in (False, True):
            got = asked.spelling(said("DEVX", pending=pending, candidates=[], inferred=inferred))
            self.assertEqual((got.ask, got.text), (True, "DEVX " + pending))
        every = desk.options({})
        for turn in ("DVE", "dve", "devx"):
            self.assertEqual(desk.joined(turn, {"pending": pending, "candidates": every})["pending"], pending)
        self.assertIsNone(desk.joined("backlash", {"pending": pending, "candidates": every}))

    def test_a_short_follow_up_is_about_the_model_it_names(self):
        got = said("那 DVE 呢", last=self.EV)
        self.assertEqual((asked.chosen("DEV", got), asked.spelling(got).ask), ("DEV 的電源電壓範圍是多少？", True))
        self.assertEqual(said("那 EV 呢", last="DVE 的電源電壓範圍是多少？"), self.EV)
        got = said("那 DEVX 呢", last=self.EV)
        self.assertTrue(asked.spelling(got).ask)
        self.assertEqual(said("DEV", pending=got, candidates=["DEV"]), "DEV 的電源電壓範圍是多少？")
        got = said("那 DEVX 的保險絲要多大", last=self.EV)
        self.assertEqual((asked.spelling(got).ask, RULE.route(got)), (True, []))


class Words(unittest.TestCase):
    LIKELY = [("LC1 CN3街角", ["接腳"]), ("LC1 CN3接角", ["接腳"]), ("DEV 過鴨報警是幾伏？", ["過壓"]), ("DEV 過壓報警是幾福？", ["幾伏"]),
              ("M1 digtal ouput functions", ["digital", "output"]), ("m1 paramter 04-01 defualt value", ["parameter", "default"]),
              ("EV CANopne node id 預設", ["CANopen"]), ("BVP 編碼氣解析度", ["編碼器"]), ("EV 抱率設定", ["鮑率"]), ("DEV 斷子定義", ["端子"]),
              ("DEV 的回生電組要幾歐姆？", ["電阻"]), ("M1 的假速時間怎麼設？", ["加速"]),  # no cell of the manuals holds the word alone
              ("M1 的最高轉素是多少？", ["轉速"]), ("LC1 的餐數怎麼改？", ["參數"]), ("rated votlage of LC1", ["voltage"]),  # the manuals print the error once
              ("LC1 的通迅速率是多少？", ["通訊"]), ("BVP 兩顆馬打動力線要接哪裡？", ["馬達"]),  # 迅速, 打動: a word made with the neighbour
              ("DEV 的終端電主怎麼開？", ["電阻"]), ("LC1 的脈波平率上限", ["頻率"]), ("EV 的柳力限制", ["扭力"]),  # sounds that are mixed up
              ("EV 的數位輪入有幾組？", ["輸入"]), ("M1 的滅速時間怎麼設？", ["減速"]),  # characters that look alike
              ("EV 的dianya等級怎麼看？", ["電壓"]), ("zhuansu 上限是多少？", ["轉速"]), ("BVP 的電ㄌㄧㄡ顯示怎麼看？", ["電流"]), ("M1 的 UART 通ㄒㄩㄣ協定是什麼？", ["通訊"]),
              ("How many digital inpust does LC1 have?", ["inputs"]),
              ("OMS1 的力距是多少？", ["力矩"]), ("OMS2 額定力距多大？", ["力矩"]), ("EV 的包率怎麼設", ["鮑率"]), ("EV 的點源怎麼接", ["電源"]),
              ("LC1 積存器怎麼讀", ["寄存器"]), ("馬達意常是什麼原因？", ["異常"]),  # writers of technical documents mistype these too; 定力, 常是: not words here
              ("EV 的控製模式", ["控制"]), ("LC1 的電流限製怎麼設？", ["限制"]), ("M1 的原點複歸怎麼設？", ["原點復歸"]), ("接線有什麼要註意的？", ["注意"]),
              ("DEV 要怎麼校准？", ["校準"]), ("EV 的通訊范例", ["範例"])]  # a character of the same sound that is also the Simplified one, or stands for the same one there
    NONE = ["LC1 CN3 接腳定義", "DEV 的站號怎麼設？", "孔直徑多少", "型號不清楚但位置要準", "這是錯誤嗎", "EV 安裝在現場要注意什麼", "殺車怎麼接",  # 煞車 or 剎車
            "Which motors and valves work with it?", "Does the EV support PROFINET?", "Where is the writer of this manual?", "0MS2 J7", "MB-", "EVDR-K045CQ",
            "M1 接線看不懂，可以回電給我嗎？", "裝 EV 的時候人要站好位置", "致動器要怎麼接？", "正交編碼器可以用嗎？", "兩個反相的輸入", "RMS1 剎車 MB+ 要接第幾腳？",  # correct words
            "LC1 的轉樹是多少？", "EV 的位紙是多少？", "DEV 的狀態值是多少？", "M1 的時能怎麼設？",  # 轉數 or 轉速, 位址 or 位置, 狀態字 or 狀態 and 值, 使能 or 失能
            "BVP 的电机不转，应该先检查什么？", "LC1的默认波特率是多少？", "EV 的工作温度范围是多少？", "M1 的编码器怎么接？",  # right in Simplified Chinese
            "EV 可以用在叉车上吗？", "LC1 的速度稳度是多少？", "OMS1 支持显式报文吗？", "叉车", "稳度", "显式",  # not 剎車, 溫度, 顯示
            "DEV 的电鸭等级怎么看？", "M1 的终瑞电阻是几欧姆？", "固件怎么升级？", "EV 的电ㄌㄧㄡ是多少？",  # nor is a typing error in it read, or a word as itself
            "EV 的 mode 怎麼切換", "電源 on 之後 led 一直閃", "DEV 的 pin 腳在哪", "ㄏㄏ 謝謝",
            "DEV 的外部開關要怎麼接di？", "LC1 可以直接接di嗎？", "急停要接di還是do？", "EV 的按鈕接di 1還是di 2？", "我把線接gnd了",  # an abbreviation beside Chinese
            "我設ㄉ參數不見了", "接ㄉ電阻是幾歐姆？", "好ㄏ",  # ㄉ for 的
            "EV 可以讓馬達以常速旋轉嗎？", "OMS1 可以用在拾放設備嗎？", "EV 可以做自動拾放嗎？", "DEV 的正相輸入是哪一腳？", "LC1 可以連讀多個參數嗎？", "EV 支援連讀嗎？",
            "有沒有手冊的下載鏈接？", "LC1 的软件下载链接是什么？", "EV 靜置一段時間後會跳警報", "馬達靜置一段時間後會跳警報", "裁切機切段長度要用哪個參數？", "要輸入切段長度嗎？",
            "致動器選型", "DEV 設定加載不了", "产品运行时加载参数会不会影响 M1？", "可以寄到雅加達嗎？", "阿拉斯加的低溫下 EV 能用嗎？",  # correct words nobody listed
            "SPEEDA 與 SPEEDB 要接哪裡？"]

    def test_a_word_that_sounds_like_or_is_one_letter_from_one_of_the_manuals(self):
        for q, want in self.LIKELY:
            with self.subTest(q):
                self.assertEqual([w for _, w in asked.likely(q)], want)
                self.assertEqual(asked.searched(q), " ".join([q, *want]))
                self.assertTrue(all(a in q for a, _ in asked.likely(q)))
                user = mvp4.messages(q, [])[1]["content"]
                self.assertTrue(q in user and all(f"可能是「{w}」" in user for w in want))
                self.assertIn(f"可能是「{want[0]}」", flow.messages(q, {})[1]["content"].split("\n")[1])

    def test_a_correct_word_the_manuals_do_not_print_stays(self):
        for q in ("你們的技術支援電話", "工業技術", "有智能模式嗎", "未知錯誤", "人體感應", "DEV 可以用在人體工學椅嗎", "電極", "各位好", "佈線有點遠", "小型室內搬運機", "電解電容", "線才穩"):
            with self.subTest(q):
                self.assertEqual(asked.likely(q), ())

    def test_other_words_stay(self):
        for q in self.NONE:
            with self.subTest(q):
                self.assertEqual((asked.likely(q), asked.searched(q), mvp4.told(q)), ((), q, ""))

    def test_a_word_the_manuals_print_is_read_as_no_other(self):
        words = asked._manual_words()
        for w in sorted(words.every):
            for q in (w, f"EV 的{w}是多少？"):
                with self.subTest(q):
                    self.assertEqual(asked.likely(q), ())

    def test_a_character_of_the_same_sound_gives_that_word_or_nothing(self):
        sounds, right = asked._readings()[1], 0  # whatever the tone
        for w in sorted(asked._manual_words().known):
            for i, c in enumerate(w):
                for typed in (w[:i] + x + w[i + 1:] for x in sounds if x != c and sounds[x] & sounds.get(c, frozenset())):
                    got = {b for _, b in asked.likely(f"EV 的{typed}是多少？")}
                    right += bool(got)
                    if not all(b in w for b in got):
                        self.fail((w, typed, got))
        self.assertGreater(right, 7500)

    def test_a_reading_is_found_behind_the_typing_error(self):
        self.assertEqual([r.key for r in asked.meant("EV 可以接幾福？")], [r.key for r in asked.meant("EV 可以接幾伏？")])

    def test_the_word_list_is_the_manuals(self):
        if not all(f.exists() for f in build_typo.DICTIONARIES):
            self.skipTest("no dictionary here")
        self.assertEqual(asked._typo_data()["words"].split(), build_typo.words(), "the manuals changed: run build_typo.py")

    def test_the_ordinary_words_are_the_lists(self):
        if not build_typo.CHEWING.exists():
            self.skipTest("no word list here")
        self.assertEqual(asked._typo_data()["common"], build_typo.common_words())

    def test_the_technical_words_are_the_manuals(self):
        pairs = asked._manual_words().pairs
        self.assertEqual([w for w in asked._two("technical") if pairs[w] < build_typo.PRINTED or w not in asked._two("common")], [], "the manuals changed: run build_typo.py")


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
