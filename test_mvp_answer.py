"""mvp_answer.py: decision 21 item 9 answer rules, one test per rule. Fake model, hand-made chunks; no network."""
import json
import unittest

import mvp_answer as M

DEV1 = {"doc_id": "dev", "product_id": "dev", "pages": [1], "section_path": ["基本規格"],
        "text": "動力電源 24VDC ~ 70VDC，低壓報警電壓 18 VDC"}
EV9 = {"doc_id": "ev", "product_id": "ev", "pages": [9], "section_path": ["數位輸入"],
       "text": "EVDR-N045CQ 30 ~53VDC 電流 50mA 以上；輸入阻抗 4.7kΩ"}
EV58 = {"doc_id": "ev", "product_id": "ev", "pages": [58], "section_path": ["修訂紀錄"],
        "text": "48VDC 機種數位輸入電源電壓修正為 30 ~50VDC。"}


def fake(reply):
    calls = []

    def model(prompt):
        calls.append(prompt)
        return reply if isinstance(reply, str) else json.dumps(reply, ensure_ascii=False)
    model.calls = calls
    return model


def ok(ans, *cites):
    return {"not_found": False, "answer": ans, "cites": [{"id": i, "page": p} for i, p in cites]}


class Rules(unittest.TestCase):
    def test_1_clarify_when_no_product_and_many(self):
        m = fake(ok("x", ("E1", 1)))
        out = M.answer("電源電壓範圍多少", None, {"products": []}, [DEV1, EV9], m, conflicts=[], errata=[])
        self.assertEqual(out["decision"], "CLARIFY")
        self.assertIn("DEV", out["reply"]); self.assertIn("EV", out["reply"])
        self.assertEqual(out["state"]["pending"], "電源電壓範圍多少")
        self.assertEqual(m.calls, [])

    def test_2_product_only_followup(self):
        st = {"pending": "電源電壓範圍多少", "candidates": ["dev", "ev"]}
        self.assertEqual(M.resolve("ev驅動器", st), "ev驅動器 電源電壓範圍多少")
        self.assertEqual(M.resolve("EV", st), "EV 電源電壓範圍多少")
        self.assertEqual(M.resolve("EV 的警報怎麼解除", st), "EV 的警報怎麼解除")  # a new question, not a follow-up
        self.assertEqual(M.resolve("EV", None), "EV")
        for turn in ("EVDR-N045CQ", "我用 EV", "EV 那台"):
            self.assertTrue(M.resolve(turn, st).endswith("電源電壓範圍多少"), turn)
        self.assertEqual(M.products_named("dev驅動器"), ["dev"])  # DEV does not also name EV
        out = M.answer(M.resolve("DEV", st), st, {"products": ["dev"]}, [DEV1],
                       fake(ok("動力電源是 24 ~ 70 VDC", ("E1", 1))), conflicts=[], errata=[])
        self.assertEqual(out["decision"], "ANSWER"); self.assertEqual(out["state"], {})

    def test_3_not_found(self):
        for reply in ({"not_found": True, "answer": "", "cites": []}, ok("大概 5 年", ), "not json"):
            out = M.answer("要定期保養嗎", None, {"products": ["dev"]}, [DEV1], fake(reply), conflicts=[], errata=[])
            self.assertEqual((out["decision"], out["reply"]), ("NOT_FOUND", M.NOT_FOUND))

    def test_4_answer_format_and_prompt(self):
        m = fake(ok("DEV 的低壓報警電壓是 18 VDC。", ("E1", 1)))
        out = M.answer("dev 低壓幾V報警", None, {"products": ["dev"]}, [DEV1], m, conflicts=[], errata=[])
        self.assertEqual(out["reply"], "DEV 的低壓報警電壓是 18 VDC（DEV 規格書 p1）")
        self.assertIn("[E1] DEV 規格書 p1", m.calls[0]); self.assertIn("只根據下方證據", m.calls[0])

    def test_4_number_check_fails(self):
        out = M.answer("dev 低壓幾V報警", None, {"products": ["dev"]}, [DEV1],
                       fake(ok("低壓報警電壓是 20 VDC", ("E1", 1))), conflicts=[], errata=[])
        self.assertEqual(out["reply"], M.NOT_FOUND)
        out = M.answer("EV 數位輸入阻抗多少", None, {"products": ["ev"]}, [EV9],
                       fake(ok("數位輸入阻抗是 4.8kΩ", ("E1", 9))), conflicts=[], errata=[])
        self.assertEqual(out["reply"], M.NOT_FOUND)  # a number glued to its unit is still checked

    def test_4_bad_page_or_id(self):
        for cite in (("E1", 2), ("E7", 1), "E1"):
            out = M.answer("dev 低壓幾V報警", None, {"products": ["dev"]}, [DEV1],
                           fake({"not_found": False, "answer": "低壓報警電壓是 18 VDC",
                                 "cites": [cite if isinstance(cite, str) else {"id": cite[0], "page": cite[1]}]}), conflicts=[], errata=[])
            self.assertEqual(out["reply"], M.NOT_FOUND)

    def test_5_conflict_lists_both(self):
        out = M.answer("EV 48V 數位輸入電源範圍", None, {"products": ["ev"]}, [EV9, EV58],
                       fake(ok("數位輸入電源是 30 ~ 53 VDC", ("E1", 9))), errata=[])
        self.assertEqual(out["conflict"], "A04")
        self.assertIn("p9", out["reply"]); self.assertIn("53VDC", out["reply"]); self.assertIn("50VDC", out["reply"])
        self.assertTrue(out["reply"].endswith(M.CONFLICT_NOTE))

    def test_5_unrelated_answer_on_conflict_page_kept(self):
        out = M.answer("EV 數位輸入阻抗多少", None, {"products": ["ev"]}, [EV9],
                       fake(ok("數位輸入阻抗是 4.7kΩ", ("E1", 9))), errata=[])
        self.assertIsNone(out["conflict"]); self.assertEqual(out["reply"], "數位輸入阻抗是 4.7kΩ（EV 使用手冊 p9）")
        out = M.answer("EV 數位輸入電流多少", None, {"products": ["ev"]}, [EV9],
                       fake(ok("數位輸入電流要 50mA 以上", ("E1", 9))), errata=[])
        self.assertIsNone(out["conflict"])  # 50 shares a digit run with the 30 ~50VDC quote, but not a value form

    def test_6_errata_uses_confirmed_value(self):
        fix = [{"item_id": "A04", "doc_id": "ev", "pages": [9, 58], "correct": "30 ~ 50 VDC", "confirmed_by": "x", "date": "2026-11-05"}]
        out = M.answer("EV 48V 數位輸入電源範圍", None, {"products": ["ev"]}, [EV9],
                       fake(ok("數位輸入電源是 30 ~ 53 VDC", ("E1", 9))), errata=fix)
        self.assertEqual(out["reply"], "30 ~ 50 VDC（EV 使用手冊 p9）工程部 2026-11-05 確認。")
        self.assertEqual(M.load_errata(), [])  # shipped file is empty

    def test_real_issue_table_parses(self):
        ids = [c["id"] for c in M.CONFLICTS]
        self.assertEqual(ids, [f"A{i:02d}" for i in range(1, 43)])
        a01 = M.CONFLICTS[0]
        self.assertEqual((a01["doc"], a01["pages"]), ("dev", {1, 3})); self.assertIn("動力電源 24VDC ~ 70VDC", a01["quotes"])
        self.assertEqual(next(c for c in M.CONFLICTS if c["id"] == "A40")["pages"], {28, 29, 49, 50, 51, 52, 53})


if __name__ == "__main__":
    unittest.main()
