"""The service desk behind /api/ask (desk.py; docs/briefs/2026-12-21/service-flow.md): what each kind of turn records and
which ticket it can open, and nothing at all with the switch off. FakeEngine, synthetic questions."""
from __future__ import annotations

import json
import unittest
from unittest import mock

import desk
from deploy import app as A
from deploy.config import t48_conf
from deploy.tests import helpers as H
from deploy.tests.test_t48 import ERROR_KEYS, HANDOFF, FakeEngine, fake_resolve

ON = {"env": {"DEXRAG_DESK": "1"}}
DESK_KEYS = {"desk", "lang", "sections", "text", "options"}


class DeskEngine(FakeEngine):
    nxt = {"未寫系列": ("abstain", "ask_product", None), "MISS": ("abstain", "finish", None), "JUDGE": ("abstain", "handoff", None), "WHICH": ("clarify", "ask_product", None),
           "PRICE": ("answer", "business", "business"), "BOTH": ("answer", "business", None)}

    def ask(self, q, mode=None):
        for word, (status, nxt, route) in self.nxt.items():
            if word in q:
                self.calls.append((q, mode))
                text = {"abstain": desk.ABSTAIN["zh"], "clarify": desk.CLARIFY["zh"]}.get(status, "合成回覆")
                return {"status": status, "reply": text, "claims": [], "flow": {"next": nxt, "reason": "x"}, "model": "fake",
                        "trace": {"route": [] if word == "未寫系列" else ["bvp"]}} | ({"route": route} if route else {})
        if "TABLE" in q:
            self.calls.append((q, mode))
            return json.loads(json.dumps(HANDOFF))
        return super().ask(q, mode)


class Base(unittest.TestCase):
    t48 = ON

    def setUp(self):
        self.eng = DeskEngine()
        self.svc = H.T48Service(self.eng, resolve=fake_resolve, t48=self.t48,
                                accounts=(("u0", "staff", "L3"), ("low", "staff", "L2"), ("rd1", "rd", "L3")))

    def tearDown(self):
        self.eng.gate.set()
        self.svc.close()

    def ticket(self, body, client=None):
        r = (client or self.svc.c).post("/api/tickets", json={"request_id": body["request_id"], "category": body["ticket_offer"]})
        return r.status_code


class TestDesk(Base):
    def test_every_kind_of_turn_its_record_and_its_ticket(self):
        for q, kind, offer, calls in (
                ("你好", "hello", None, 0), ("謝謝", "thanks", None, 0), ("我要找真人", "human", "engineering", 0), ("我要找業務", "sales", "sales", 0),
                ("馬達冒煙了", "danger", "engineering", 0), ("CLAIMS 電壓", "answer", None, 1), ("WHICH 電壓", "model", None, 1),
                ("TABLE 站號", "highrisk", "engineering", 1), ("MISS 顏色", "notfound", "engineering", 1), ("JUDGE 壞了", "engineer", "engineering", 1),
                ("PRICE 多少錢", "sales", "sales", 1), ("BOTH 規格與價格", "answer", "sales", 1), ("今天天氣如何", "offtopic", None, 0), ("MISS 冒煙是什麼原因", "notfound", "engineering", 1),
                ("CLAIMS 為什麼起火", "answer", "engineering", 1), ("我找業務買的 BVP，MISS 電壓是多少", "notfound", "engineering", 1), ("？？？", "unclear", None, 0),
                ("OMS2C 用哪種通訊", "confirmed", None, 0)):
            with self.subTest(q):
                n = len(self.eng.calls)
                code, body, _ = self.svc.ask({"question": q})
                self.assertEqual((code, body["desk"], body["ticket_offer"], len(self.eng.calls) - n), (200, kind, offer, calls))
                rec = self.svc.records()[-1]
                self.assertEqual((rec["request_id"], rec["status"], rec["question"], rec["reply"]), (body["request_id"], "ok", q, body["reply"]))
                self.assertFalse(DESK_KEYS & set(rec))
                self.assertNotIn("trace", body)
                if offer:
                    self.assertEqual(self.ticket(body), 200)

    def test_an_accident_goes_first(self):
        q = "驅動器冒煙了 " + "很長" * 400
        with mock.patch.object(A.RateLimiter, "allow", return_value=False):
            for client in (self.svc.c, self.svc.client("low")):
                code, body, _ = self.svc.ask({"question": q}, client)
                self.assertEqual((code, body["desk"], body["text"].count(desk.SAFETY["zh"])), (200, "danger", 1))
            self.assertEqual(self.svc.ask({"question": "你好"})[1]["desk"], "trouble")
        self.assertLessEqual(len(self.svc.records()[0]["question"]), 500)
        with mock.patch.object(type(self.svc.store), "accepting", mock.PropertyMock(return_value=False), create=True):
            self.assertEqual(self.svc.ask({"question": "driver on fire"})[1]["message"], desk.SAFETY["en"])

    def test_an_accident_is_first_in_the_engineers_queue(self):
        for q in ("馬達起火了", "MISS 後來的一般問題"):
            self.assertEqual(self.ticket(self.svc.ask({"question": q})[1]), 200)
            self.svc.clock.advance(minutes=1)
        page = self.svc.client("rd1").get("/rd/tickets").text
        self.assertLess(page.index("馬達起火了"), page.index("MISS"))
        self.assertEqual(page.count("緊急"), 1)

    def test_failures_keep_the_question_and_offer_a_ticket(self):
        for q, status in (("HTTP500", "error_llm"), ("REFUSED 電壓", "error_llm"), ("BROKEN", "error_internal")):
            code, body, _ = self.svc.ask({"question": q})
            self.assertEqual((body["status"], body["desk"], body["ticket_offer"]), (status, "trouble", "engineering"))
            self.assertEqual(body["lang"], "en" if q == "BROKEN" else "zh")  # HTTP500, a code alone: Chinese
            self.assertEqual(self.ticket(body), 200)
        self.svc.w.stop()
        code, body, _ = self.svc.ask({"question": "電壓多少"})
        self.assertEqual((code, body["status"], body["desk"]), (503, "WorkerUnavailable", "trouble"))
        self.assertEqual(self.svc.ask({"question": "失火了"})[1]["desk"], "danger")  # needs no worker

    def test_blank_and_long_input_say_what_to_type(self):
        for q, code in (("  ", 400), ("電壓" * 300, 413), ("\ud800", 400)):
            r = self.svc.c.post("/api/ask", content=json.dumps({"question": q, "state": {"pending": "\ud800"} if code == 400 else None}))
            self.assertEqual((r.status_code, r.json()["desk"], r.json()["status"]), (code, "rejected", "rejected_input"))

    def test_an_open_ask_back_survives_small_talk_and_a_model_still_joins_it(self):
        st = {"pending": "電壓多少", "inferred": False}
        self.assertEqual(self.svc.ask({"question": "？", "state": st})[1]["state"], st)
        self.svc.ask({"question": "BVP", "state": st})
        self.assertEqual(len(self.eng.calls), 1)

    def test_ok_to_an_offered_name_reaches_the_engine(self):
        for state, calls in (({"pending": "DEVX 電壓", "candidates": ["DEV"], "inferred": False}, 1), (None, 0)):
            n = len(self.eng.calls)
            _, body, _ = self.svc.ask({"question": "好", "state": state})
            self.assertEqual((body["desk"] == "thanks", len(self.eng.calls) - n), (not calls, calls))

    def test_a_model_after_not_found_without_one_joins_the_question(self):
        body = self.svc.ask({"question": "未寫系列 電流多少"})[1]
        self.assertEqual((body["desk"], body["state"]["pending"]), ("model", "未寫系列 電流多少"))
        self.svc.ask({"question": "BVP", "state": body["state"]})
        self.assertIn("BVP", self.eng.calls[-1][0])
        self.assertIn("未寫系列", self.eng.calls[-1][0])
        for q in ("BVP 最大電壓", "有沒有 STEP 檔"):  # questions of their own
            self.svc.ask({"question": q, "state": body["state"]})
            self.assertEqual(self.eng.calls[-1][0], q)
        again = self.svc.ask({"question": "PJI", "state": body["state"]})[1]
        self.assertEqual((again["desk"], again.get("state")), ("notfound", None))

    def test_contact_lines_come_from_the_release(self):
        self.assertEqual(t48_conf({})["contact"], dict.fromkeys(("phone", "email", "hours", "reply_time")))
        self.assertEqual(t48_conf({"t48": {"contact": {"phone": "x"}}})["contact"]["email"], None)
        self.assertTrue(self.svc.c.get("/api/session").json()["desk"])


class TestPage(Base):
    def test_the_page_shows_its_logo_and_no_example_questions(self):
        r = self.svc.c.get("/")
        self.assertIn('<svg xmlns="http://www.w3.org/2000/svg" class="logo" role="img" aria-label="DEXMART"', r.text)
        self.assertIn("img-src 'self' data:", r.headers["content-security-policy"])
        for gone in ("/questions", "範例", "例如："):
            self.assertNotIn(gone, r.text)
        for q in ("你好", "？？？", "hello"):
            self.assertNotRegex(self.svc.ask({"question": q})[1]["text"], "例如|for example")


class TestDeskOff(Base):
    t48 = None

    def test_the_switch_is_off_as_shipped_and_nothing_changes(self):
        self.assertIsNone(t48_conf({})["env"]["DEXRAG_DESK"])
        self.assertNotIn("desk", self.svc.c.get("/api/session").json())
        for q in ("你好", "馬達冒煙了", "我要找真人", "MISS", "WHICH", "TABLE", "PRICE"):
            n = len(self.eng.calls)
            body = self.svc.ask({"question": q})[1]
            self.assertEqual(len(self.eng.calls), n + 1)
            self.assertFalse(DESK_KEYS & set(body))
        for q in ("", "HTTP500", "x" * 600):
            self.assertEqual(set(self.svc.ask({"question": q})[1]), ERROR_KEYS)


if __name__ == "__main__":
    unittest.main()
