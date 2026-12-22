"""Follow-up questions in a conversation with the real asked.follow_up (FakeEngine, synthetic questions). It needs the MVP-3
index settings from the start of the process, so it is not collected by discover; test_conversations runs it:
  DEXRAG_MVP=3 deploy/.venv/bin/python -m unittest deploy.tests.followup_t48 -v"""
from __future__ import annotations

import os
import threading
import time
import unittest

if os.environ.get("DEXRAG_MVP") != "3":
    raise SystemExit("run with DEXRAG_MVP=3")

import asked

from deploy.tests import helpers as H
from deploy.tests import test_conversations as C
from deploy.tests.test_t48 import fake_resolve


class TestFollowUp(C.Base):
    """A short follow-up leans on the question before it in its own conversation, as the log has it."""

    def setUp(self):
        super().setUp()
        self.svc.close()
        self.svc = H.T48Service(self.eng, resolve=self.resolve, t48=self.t48, accounts=C.ACCOUNTS)
        self.c = self.svc.c

    @staticmethod
    def resolve(q, state, engine):
        last = (state or {}).get("last")
        return asked.follow_up(q, last) or q if last else fake_resolve(q, state, engine)

    def said(self, q, cid=None, **kw):
        self.svc.clock.advance(seconds=30)
        body = self.ask(q, cid, **kw)
        return body["conversation_id"], self.eng.calls[-1][0]

    def test_it_is_the_question_of_this_conversation_not_of_the_other_one(self):
        a, _ = self.said("CLAIMS DEV 的電源電壓範圍")
        b, _ = self.said("CLAIMS BVP 的重量")
        self.assertEqual(self.said("那 EV 呢", a)[1], "CLAIMS EV 的電源電壓範圍")
        self.assertEqual(self.said("那 LC1 呢", b)[1], "CLAIMS LC1 的重量")
        self.assertEqual(self.said("那 M1 呢", a)[1], "CLAIMS M1 的電源電壓範圍")

    def test_after_a_restart_and_in_another_browser(self):
        a, _ = self.said("CLAIMS DEV 的電源電壓範圍")
        self.said("CLAIMS BVP 的重量")
        self.assertEqual(self.said("那 EV 呢", a, client=self.svc.client("u0"))[1], "CLAIMS EV 的電源電壓範圍")
        self.svc.store.close_day()
        self.svc.clock.advance(days=1)
        app = self.svc.app
        self.restarted()
        self.assertIsNot(app, self.svc.app)
        self.assertEqual(self.said("那 LC1 呢", a)[1], "CLAIMS LC1 的電源電壓範圍")

    def test_a_new_conversation_leans_on_nothing(self):
        self.said("CLAIMS DEV 的電源電壓範圍")
        self.assertEqual(self.said("CLAIMS 那 EV 呢")[1], "CLAIMS 那 EV 呢")
        self.assertEqual(self.said("那 EV 呢")[1], "那 EV 呢")

    def test_what_the_page_says_the_question_before_was_does_not_count(self):
        a, _ = self.said("CLAIMS DEV 的電源電壓範圍")
        b, _ = self.said("CLAIMS BVP 的重量")
        self.assertEqual(self.said("那 EV 呢", b, state={"last": "CLAIMS DEV 的電源電壓範圍"})[1], "CLAIMS EV 的重量")
        self.assertEqual(self.said("那 EV 呢", state={"last": "CLAIMS DEV 的電源電壓範圍"})[1], "那 EV 呢")

    def test_an_answer_that_arrives_after_the_page_moved_on(self):
        b, _ = self.said("CLAIMS BVP 的重量")
        a, _ = self.said("CLAIMS M1 的保險絲")
        self.svc.clock.advance(seconds=30)
        late = threading.Thread(target=self.ask, args=("SLOW DEV 的電源電壓範圍", a), daemon=True)
        late.start()
        end = time.monotonic() + 10
        while len(self.eng.calls) < 3:
            self.assertLess(time.monotonic(), end, "the slow question never reached the engine")
            time.sleep(0.01)
        self.eng.gate.set()
        self.assertEqual(self.said("那 EV 呢", b)[1], "CLAIMS EV 的重量")
        late.join(30)
        self.assertFalse(late.is_alive())
        self.assertEqual(self.said("那 EV 呢", a)[1], "SLOW EV 的電源電壓範圍")

    def test_small_talk_and_a_failure_do_not_come_between_and_an_open_ask_back_goes_first(self):
        a, _ = self.said("CLAIMS DEV 的電源電壓範圍")
        self.ask("謝謝", a)
        self.ask("HTTP500 重量", a, code=503)
        self.assertEqual(self.said("那 EV 呢", a)[1], "CLAIMS EV 的電源電壓範圍")
        self.assertEqual(self.said("BVP", a, state={"pending": "WHICH 重量", "candidates": [], "inferred": False})[1], "BVP WHICH 重量")

    def test_another_account_gets_nothing_from_it(self):
        a, _ = self.said("CLAIMS DEV 的電源電壓範圍")
        self.ask("那 EV 呢", a, client=self.svc.client("u1"), code=404)
        self.assertEqual(self.said("那 EV 呢", client=self.svc.client("u1"))[1], "那 EV 呢")

    def test_a_long_question_before_is_left_out_not_refused(self):
        long = ("CLAIMS M1 的電源電壓範圍" + "，現場背景說明" * 80)[:498]
        for q in ("那 LC1 呢，請用英文回答", "請用英文回答", "那峰值電流呢"):
            with self.subTest(q):
                b, _ = self.said(long)
                self.assertEqual(self.said(q, b)[1], q)

    def test_the_engineer_sees_the_question_as_it_was_asked(self):
        a, _ = self.said("CLAIMS M1 的額定電流")
        first = self.svc.records()[-1]["request_id"]
        _, asked_ = self.said("那峰值電流呢", a)
        self.assertIn("額定電流", asked_)
        then = self.svc.records()[-1]["request_id"]
        def queue():
            return self.svc.client("rd1").get("/rd/tickets").text
        self.c.post("/api/tickets", json={"request_id": first, "category": "engineering"})
        self.assertNotIn("連同前文", queue())  # a question of its own: once is enough
        self.c.post("/api/tickets", json={"request_id": then, "category": "engineering"})
        for restart in (False, True):
            if restart:
                self.restarted()
            page = queue()
            self.assertIn("題目：那峰值電流呢", page)
            self.assertIn(f"連同前文：{asked_}", page)

    def test_personal_data_in_the_question_before_is_flagged(self):
        a, _ = self.said("CLAIMS M1 的額定電流，回信 someone@example.com")
        _, asked_ = self.said("那峰值電流呢", a)
        self.assertIn("someone@example.com", asked_)
        self.assertTrue(self.svc.records()[-1]["pii_flag"])
        b, _ = self.said("CLAIMS M1 的額定電流")
        self.said("那峰值電流呢", b)
        self.assertFalse(self.svc.records()[-1]["pii_flag"])


if __name__ == "__main__":
    unittest.main()
