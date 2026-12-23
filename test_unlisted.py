"""A question about a product the manuals do not have (desk.unlisted): said so with fixed words, no search, no value of another
series, and once. Sentences written for this test."""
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
from deploy import tickets

RULE = retrieve.Analyzer(retrieve.DEFAULT)
ENGINE = SimpleNamespace(rule=RULE)
CAUGHT = [("PJI78 過壓報警是幾伏", "PJI78"), ("pji-106 的 J3 第 3 腳是什麼", "pji-106"), ("PJI 57 額定轉矩", "PJI 57"), ("ＰＪＩ７８ 過壓報警是幾伏", "PJI78"), ("PJI78", "PJI78"),
          ("PJI78CAN 接頭第 1 腳", "PJI78"), ("OMS1E 的參數 03-32 是什麼設定", "OMS1E"), ("OMS1E-N010RE 額定電流", "OMS1E-N010RE"), ("OMS3 的額定電流是多少", "OMS3"), ("rms1c 過壓報警是幾伏", "rms1c"),
          ("OMJ1C 的 6040h 是什麼", "OMJ1C"), ("PJI78 跟 PJI106 哪個比較重", "PJI78、PJI106"), ("What is the overvoltage limit of the PJI78?", "PJI78"), ("PJI78 用 MIT 模式的 Kp 範圍", "PJI78")]
# our models, typos, names of parts and other makers' types (for the engine), amounts
NOT = ["CN3 怎麼接", "E1 警報", "BM08B-GHS-TBT 是哪個接頭", "DRV8301 晶片過溫", "OMS 的減速比", "PJI 的重量", "PJI 48V 可以嗎", "PJI100Ah 讀到什麼", "OMS 3台多重", "OMS3台多重", "OMS1CAN 站號", "OMS2MIT模式", "電流rms5A 是峰值嗎",
       "OMS1008h 讀到什麼", "DVE 過壓報警是幾伏", "0MS3 額定電流", "OMS1 過壓報警是幾伏", "OMSX 的 1008h", "M0X 的 1008h", "OMS2 跟 PJI78 差在哪", "PJI78 可以換成 DEV 嗎", "M1S 過壓報警是幾伏", "DLV 過壓報警是幾伏",
       "台達 ASDA-B3 過壓報警是幾伏", "可以取代三菱 MR-J4 嗎", "台達 DEV 過壓",
       # an effective value, a number that goes on, an amount: never the model of its first digits
       "額定電流 RMS2.5A 是多少", "相電流 rms3.2A 正常嗎", "輸出電壓 RMS4.2V", "電流RMS2.8A 會過熱嗎", "電流 RMS5 正常嗎", "電流RMS3左右", "相電流 RMS2~3A", "額定電流 RMS1.5A", "PJI24.5V 可以嗎", "PJI24-48V 可以嗎", "PJI24~48V 可以嗎", "PJI24到48V 可以嗎", "OMS3.2A 正常嗎",
       "OMS5kg 可以嗎", "OMJ3Arms 正常嗎"]


def ask(question, on="1"):
    e = server.DemoEngine.__new__(server.DemoEngine)
    e.rule, e.replay, e.llm_model, e.model_name, seen = RULE, None, "m", "m", []
    e._ask_fact = lambda q: (seen.append(q), {"status": "answer", "reply": "甲", "claims": [], "trace": {}, "timings": {}})[1]
    with mock.patch.object(flow, "choose", side_effect=lambda *_: {"next": "finish", "reason": ""}), mock.patch.dict(os.environ, {"DEXRAG_DESK": on}):
        return e.ask(question), seen


def turn(text, state):
    """What the engine is asked, as the page and the worker do it with the desk on."""
    with mock.patch.dict(os.environ, {"DEXRAG_DESK": "1"}):
        return server.resolve_followup_question(text, desk.joined(text, state), ENGINE)


class Unlisted(unittest.TestCase):
    def test_only_what_is_certain_is_taken(self):
        self.assertEqual({q: "、".join(desk.unlisted(q)) for q, _ in CAUGHT}, dict(CAUGHT))
        self.assertEqual({q: n for q in NOT if (n := desk.unlisted(q))}, {})

    def test_no_manual_prints_such_a_name(self):
        ours = {n.casefold() for n in asked._offerable()}
        printed = {m[0] for c in retrieve.load_chunks() for m in desk._AS_OURS.finditer(c["text"]) if m[0].casefold() not in ours}
        self.assertEqual(printed, set())

    def test_the_reply_is_the_fixed_sentence_without_a_search_and_offers_a_person(self):
        for q, name in CAUGHT:
            with self.subTest(q):
                got, seen = ask(q)
                want = (f"手冊裡沒有「{name}」這個型號，請確認型號；需要的話可以轉由專人處理。" if mvp4.lang(q) == "zh" else
                        f'The manuals do not cover the model "{name}". Please check the model name; we can also hand this to a person.')
                self.assertEqual((got["status"], got["reply"], got["claims"], seen, got.get("state")), ("abstain", want, [], [], None))
                self.assertEqual(tickets.ticket_offer(got["status"], got["flow"]), "engineering")
                out = desk.layout(got, q)
                self.assertEqual((out["desk"], [a["text"] for a in out["sections"]["answer"]], out["sections"]["next"], out["options"]),
                                 ("notfound", [want], [desk.TICKET[out["lang"]]], []))

    def test_off_with_the_desk_and_a_price_goes_to_sales_as_before(self):
        for q, on in (("PJI78 過壓報警是幾伏", "0"), ("PJI78 單價多少", "1"), ("PJI78 交期多久", "1")):
            self.assertEqual(ask(q, on=on)[1], [q])

    def test_after_an_ask_back_it_is_said_once_and_the_right_model_then_answers(self):
        q = "過壓報警是幾伏"
        for state in ({"pending": q, "candidates": ["DEV", "EV"], "inferred": False}, {"pending": q, "candidates": desk.options({}), "inferred": False},
                      {"pending": q, "candidates": ["DEV", "EV"], "inferred": True}, {"last": q}):
            with self.subTest(state):
                asked_ = turn("PJI78", state)
                got, seen = ask(asked_)
                self.assertEqual((got["status"], got.get("state"), seen), ("abstain", None, []))
                self.assertIn("「PJI78」", got["reply"])
        self.assertEqual(turn("OMS2", {"last": "PJI78 " + q}), "OMS2 " + q)
        self.assertEqual(ask(turn("那 PJI78 呢", {"last": "OMS2 " + q}))[1], [])
        self.assertEqual(ask(turn("那欠壓呢", {"last": "PJI78 " + q}))[1], [])
        self.assertTrue(ask(turn("那 OMS2 呢", {"last": "PJI78 " + q}))[1])
        self.assertIn("RMS2.5A", turn("那 OMS2 呢", {"last": "額定電流 RMS2.5A 是多少"}))


if __name__ == "__main__":
    unittest.main()
