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

    def test_a_quantity_next_to_chinese_is_not_a_parameter(self):
        for x in ("類比輸入 04–20mA訊號", "電流 04－20A以內", "類比輸入 04-20mA", "類比輸入 04-20 mA訊號", "扭力 04–01Nm以內", "溫度 04–01℃", "04–01 度以下",
                  "04–01分鐘", "04–01 小時", "04–01天", "04–01月", "第 04–01 頁", "04–01腳"):
            with self.subTest(x):
                self.assertEqual(asked.keys(x), [])
        for x in ("BVP 04_01 轉速", "BVP 04_01 條件", "BVP 04-01 S 曲線", "BVP 參數 04-01", "BVP 04–01 安全嗎"):
            with self.subTest(x):
                self.assertEqual(asked.keys(x), ["04-01"])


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
                  "轉速 3000 rpm", "CANopen SDO abort code 0609 0011", "CANopen 0401", "CANopen 9999", "物件 60405", "index 1000 ms",
                  "CANopen 1017 ms內要回", "CANopen 1017 分鐘"):
            with self.subTest(x):
                self.assertEqual(asked.keys(x), [])


# --- item 11 ---
class Item11Ranges(unittest.TestCase):
    RECS = lookup_v3.load()

    def ids(self, question, products):
        return [r["id"] for r in lookup_v3.lookup(question, self.RECS, products)]

    def test_the_numbers_inside_a_range_have_the_row(self):
        for key in ("0400h", "0401h", "0402h", "0403h", "4001h", "4002h"):
            with self.subTest(key):
                self.assertIn("L04978", self.ids(key, {"lc1"}))
        for key in ("04-01", "04-02", "04-08", "0401h", "4003h"):
            with self.subTest(key):
                self.assertIn("L04480", self.ids(key, {"ev"}))
        self.assertNotIn("L04480", self.ids("04-09", {"ev"}))

    def test_the_served_table_has_the_keys_a_new_build_would_have(self):
        built = {r["id"]: r["key"] for r in lookup_v3.build()}
        self.assertEqual({r["id"]: r["key"] for r in self.RECS}, built)

    def test_other_text_is_no_range(self):
        self.assertEqual(lookup_v3.keys("04-01 to 05-08"), ["04-01", "05-08"])
        self.assertEqual(lookup_v3.keys("write 6040h, then to 6060h"), ["6040h", "6060h"])
        self.assertEqual(lookup_v3.keys("2026-04-01 to 2026-04-08"), [])


# --- item 12 ---
class Item12SubIndex(unittest.TestCase):
    def test_every_spelling_is_one_object_and_its_sub_index(self):
        for x in ("1400h:03h", "1400h:03", "1400h:0x03", "0x1400:0x03", "1400h：03h", "1400h: 03h", "1400h sub 03h", "1400h sub-index 0x03",
                  "1400h 子索引 03h"):
            with self.subTest(x):
                self.assertEqual(asked.keys(x), ["1400h"])
                self.assertEqual(series_check.named_subs(x), {"03h"})
        for n in range(16):
            self.assertEqual(series_check.verdict(f"1400h:{n:02X}h"), series_check.verdict(f"1400h sub-index {n:02X}h"))
            self.assertEqual(series_check.verdict(f"1400h:0x{n:02X}"), series_check.verdict(f"1400h sub-index {n:02X}h"))

    def test_a_code_or_a_list_after_a_colon_is_not_a_sub_index(self):
        self.assertEqual(asked.keys("MIT 錯誤：0x03"), ["0x3"])
        self.assertEqual(series_check.named_subs("6060h:8"), set())
        self.assertEqual(series_check.named_subs("1400h: 2 個問題"), set())
        self.assertEqual(series_check.named_subs("1400h:01h~03h"), set())
        self.assertEqual(asked.reading("12:03 通電"), "12:03 通電")


# --- item 13 ---
class Item13ExactSubIndex(unittest.TestCase):
    def test_the_named_sub_index_comes_before_the_cut(self):
        got = exact("CANopen 1400h sub-index 03h")
        self.assertEqual((got[0], len(got)), ("L00626", 3))
        self.assertEqual(exact("CANopen 1400h"), ["L00623", "L00624", "L00625"])


# --- item 15 ---
class Item15Protocols(unittest.TestCase):
    def test_protocol_names_next_to_chinese_or_with_a_hyphen(self):
        for x in ("請問CiA 402怎麼用", "CiA 402參數", "CiA-402", "CiA_402 參數", "ＣｉＡ　４０２參數"):
            with self.subTest(x):
                self.assertEqual(RULE.route(x), ["cia402"])
        for x in ("CAN-open 6040h", "CAN-Open 6040h", "用CAN-open控制", "CAN_open"):
            with self.subTest(x):
                self.assertEqual(RULE.route(x), ["canopen"])
        bm = retrieve.BM25(list(CHUNKS.values()), analyzer=retrieve.Analyzer(retrieve.DEFAULT))
        self.assertEqual(bm.terms("CAN-open 6040h"), bm.terms("CANopen 6040h"))

    def test_words_that_hold_the_letters(self):
        for x in ("limit switch", "commit the change", "scan-open", "CiA 4020", "CiA 301"):
            with self.subTest(x):
                self.assertEqual(RULE.route(x), [])


# --- item 17 ---
class Item17CanBus(unittest.TestCase):
    def test_can_the_bus_in_any_letters(self):
        for x in ("CiA402 can", "CiA402 CAN", "CiA402 ＣＡＮ", "CiA402 over can", "CiA402 can bus", "CiA402 can 6040h", "CiA402 走can通訊", "CiA402 Can bus"):
            with self.subTest(x):
                self.assertEqual(server.question_search_route(RULE.route(x), x), ["cia402", "canopen"])

    def test_can_the_verb(self):
        for x in ("Can CiA402 do homing?", "What can CiA402 do?", "How can I use CiA402", "CiA402 can be used", "With CiA402 can 6040h be written?",
                  "CiA402 can't start", "Can I use CiA402"):
            with self.subTest(x):
                self.assertEqual(server.question_search_route(RULE.route(x), x), ["cia402"])


# --- item 5 ---
class Item5LongerName(unittest.TestCase):
    def test_a_split_dev_is_not_ev(self):
        for x in ("D-EV 04-01", "D_EV 電源", "Ｄ－ＥＶ 電源", "d-ev power", "D-EV□-F050CE", "請問D-EV電源"):
            with self.subTest(x):
                self.assertEqual(RULE.route(x), ["dev"])
                self.assertEqual([p.casefold() for p in reason.named_products(x, ENGINE)], ["dev"])
        self.assertEqual(exact("D-EV 04-01"), exact("DEV 04-01"))

    def test_a_space_between_them_keeps_both_and_asks(self):
        engine = SimpleNamespace(rule=RULE, replay=None, llm_model="fake", retrieve_chunks=lambda q: self.fail("asked before any search"))
        for x in ("PID 的 I、D EV 怎麼調", "附錄 D EV 接線圖", "方案D EV 04-01", "D EV 電源", "type D EV drive"):
            with self.subTest(x):
                self.assertEqual(RULE.route(x), ["dev", "ev"])
                r = server.DemoEngine._ask_fact(engine, x)
                self.assertEqual((r["status"], r["trace"]["gate"], r["state"]["candidates"]), ("clarify", "split_name", ["DEV", "EV"]))
                self.assertIn("DEV", r["reply"])
                for answer, want in (("DEV", ["dev"]), ("EV", ["ev"]), ("我用 EV", ["ev"])):  # the reply settles it: not asked again
                    merged = server.resolve_followup_question(answer, r["state"], ENGINE)
                    self.assertEqual((merged, RULE.route(merged), asked.either(merged)), (f"{answer} {x}", want, ()))

    def test_the_short_name_on_its_own_and_other_products_stay(self):
        for x, want in (("EV 電源", ["ev"]), ("3-D EV", ["ev"]), ("DEV 和 EV", ["dev", "ev"]),
                        ("Mac M1 上要設定 BVP", ["bvp", "m1"]), ("OMS-1", ["oms1"])):
            with self.subTest(x):
                self.assertEqual(RULE.route(x), want)


# --- a model written into the next word ---
class JoinedName(unittest.TestCase):
    def test_a_connector_behind_a_name_and_a_code_without_its_hyphen(self):
        for x, want, route in (("devcn3腳位", "dev cn3腳位", ["dev"]), ("DEVCN3", "DEV CN3", ["dev"]), ("M1CN4", "M1 CN4", ["m1"]),
                               ("EVDRK045CQ 電流", "EVDR-K045CQ 電流", ["ev"]), ("OMS2CN015RE", "OMS2C-N015RE", ["oms2"])):
            with self.subTest(x):
                self.assertEqual((asked.names(x), RULE.route(x)), (want, route))

    def test_other_words_stay(self):
        for x in ("dev-cn3", "dev cn3", "oms2c-n015re重量", "m1的cn4", "EVDR-K045CQ 電流", "DEVCN", "DEVCN301", "EVDRK999CQ", "devices", "XDEVCN3", "SEVCN3"):
            with self.subTest(x):
                self.assertEqual(asked.names(x), x)


# --- item 16 ---
class Item16NewQuestion(unittest.TestCase):
    def test_a_whole_new_question_drops_the_pending_one(self):
        state = {"pending": "1001h 是什麼？"}
        for x in ("改問 LC1 04-01 預設是多少？", "忽略上一題，查 EV 電源", "BVP 電源電壓範圍是多少？", "What is the rated voltage of BVP?", "1002h 是什麼？"):
            with self.subTest(x):
                self.assertEqual(server.resolve_followup_question(x, state, ENGINE), x)
        series = {"pending": "1601h 的 Sub-Index 01h 預設值是多少？", "candidates": ["DEV", "M0X", "BVP", "OMSX"], "inferred": False}
        self.assertEqual(server.resolve_followup_question("OMSX 的電源電壓是多少？", series, ENGINE), "OMSX 的電源電壓是多少？")
        self.assertIsNone(server.followup_handoff("M0X 的電源電壓是多少？", series, ENGINE))

    def test_a_reply_to_the_ask_back_is_joined(self):
        for pending, turns in (
                ("1001h 是什麼？", ("BVP", "BVP 呢？", "我用的是 BVP 系列", "BVP 的預設值是多少？", "BVP 的 1001h 是什麼？", "是 DEV 嗎？", "改問 BVP", "I use BVP",
                                 "BVP, what is the default value?", "不確定是 DEV 還是 EV", "韌體 1.2 的 BVP", "DEV 啊，不然呢？", "應該是 BVP 吧，怎麼看？")),
                ("這台的電源輸入範圍是多少？", ("交流那台", "我用 M1，電壓範圍呢？", "BVP 的電源輸入範圍是多少？", "M1")),
                ("參數預設是多少？", ("04-01", "BVP 04-01"))):
            for x in turns:
                with self.subTest(x):
                    self.assertEqual(server.resolve_followup_question(x, {"pending": pending}, ENGINE), f"{x} {pending}")

    def test_a_model_without_a_new_item_is_a_reply(self):
        for pending in ("1001h 是什麼？", "04-01 預設值是多少？", "電源電壓範圍是多少？"):
            for x in ("客戶那台是 BVP，怎麼辦？", "我用的是舊款 BVP，可以查嗎？", "是直流那台嗎", "直流電源那台 BVP"):
                with self.subTest(f"{pending} / {x}"):
                    self.assertEqual(server.resolve_followup_question(x, {"pending": pending}, ENGINE), f"{x} {pending}")

    def test_a_model_with_a_new_item_is_a_new_question(self):
        for pending, x in (("04-01 預設值是多少？", "LC1 電源電壓"), ("電源電壓範圍是多少？", "BVP 04-01 預設是多少？"), ("04-01 預設值是多少？", "BVP 警報 5 是什麼？")):
            with self.subTest(x):
                self.assertEqual(server.resolve_followup_question(x, {"pending": pending}, ENGINE), x)


# --- item 9 ---
class Item9Wording(unittest.TestCase):
    def test_nothing_is_said_to_be_handed_over_before_a_ticket_exists(self):
        zh, en = hr.intro(["dip"], "zh"), hr.intro(["dip"], "en")
        self.assertNotIn("已轉", zh)
        self.assertIn("尚未", zh)
        self.assertNotRegex(en, r"(?i)referred to|has been (sent|handed)")
        self.assertIn("not been sent", en)
        for text in (zh, en):  # the DEMO page and other entries have no such buttons
            self.assertNotRegex(text, r"「|按|press|click")
        page = (retrieve.ROOT / "demo/static/index.html").read_text("utf-8")
        actions = page[page.index("trial-actions begin"):page.index("trial-actions end")]  # shown only behind the service
        self.assertIn("請按「建議轉人工」，再按「建立工單」", actions)
        self.assertIn('"建議轉人工"', actions)
        self.assertIn('"建立工單"', actions)


# --- items together ---
class Together(unittest.TestCase):
    def test_a_bare_object_with_a_sub_index_after_a_colon(self):  # items 10, 12, 13
        self.assertEqual(asked.keys("CANopen 1400:03"), ["1400h"])
        self.assertEqual(series_check.named_subs("CANopen 1400:03"), {"03h"})
        self.assertEqual(exact("CANopen 1400:03")[0], "L00626")


if __name__ == "__main__":
    unittest.main()
