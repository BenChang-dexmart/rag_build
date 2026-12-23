"""The service desk behind /api/ask (desk.py; docs/briefs/2026-12-21/service-flow.md): what each kind of turn records and
which ticket it can open, and nothing at all with the switch off. FakeEngine, synthetic questions."""
from __future__ import annotations

import json
import re
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest import mock

import desk
from deploy import app as A
from deploy import auth as AU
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

    def test_ok_is_answered_in_the_language_of_the_conversation(self):
        """Read from the conversation's own records: the page has nothing to send after a reply of the desk."""
        def said(turns, st=None):
            cid, out = None, []
            for q in turns:
                body = self.svc.ask({"question": q, "conversation_id": cid, "state": st})[1]
                cid = body["conversation_id"]
                out.append(body["lang"])
            return out
        for first, lg in (("CLAIMS EV 過壓報警是幾伏", "zh"), ("CLAIMS What is the EV voltage?", "en"), ("CLAIMS 電壓是幾伏，請用英文回答", "en"),
                          ("WHICH 電壓", "zh"), ("HTTP500 電壓是多少", "zh"), ("你好", "zh"), ("我要找真人", "zh")):
            with self.subTest(first):
                self.assertEqual(said([first, "OK", "ok", "ok thanks", "bye"])[1:], [lg] * 4)
        self.assertEqual(said(["CLAIMS EV 電壓", "OK", "CLAIMS What is the EV voltage?", "OK", "謝謝"]), ["zh", "zh", "en", "en", "zh"])
        self.assertEqual(said(["Hi", "OK"]), ["en", "en"])
        open_ = {"pending": "WHICH 電壓", "candidates": ["DEV", "EV"], "inferred": False}
        body = self.svc.ask({"question": "Hi", "state": open_})[1]  # an open question is kept, as before
        self.assertEqual((body["lang"], body["state"]), ("zh", open_))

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

    def test_the_safety_sentence_does_not_need_the_engine(self):
        """A question that may report an accident: the sentence goes first in a failure and in a refusal too."""
        ask = "馬達冒煙要怎麼處理"

        def first(payload, code, want=desk.SAFETY["zh"]):
            got, body, _ = self.svc.ask(payload)
            self.assertEqual((got, body.get("warning")), (code, want or None))
            self.assertEqual(body["text"].startswith((want or "【") + ("\n\n" if want else "")), True)
            self.assertEqual(self.svc.records()[-1]["view"]["body"].get("warning"), want or None)
            return body
        first({"question": "CLAIMS " + ask}, 200)
        for word, code in (("HTTP500 ", 503), ("REFUSED ", 503), ("BROKEN ", 500)):
            first({"question": word + ask}, code)
        first({"question": ask + " " + "很長" * 400}, 413)
        first({"question": ask, "mode": "fast"}, 400)
        first({"question": "HTTP500 How do I handle a smoking motor?"}, 503, desk.SAFETY["en"])
        first({"question": "BVP", "state": {"pending": "HTTP500 " + ask, "inferred": False}}, 503)  # the open question
        for q, code in (("HTTP500 過壓報警是幾伏", 503), ("電壓" * 300, 413)):
            first({"question": q}, code, "")
        with mock.patch.object(A.RateLimiter, "allow", return_value=False):
            first({"question": ask}, 429)
        self.svc.w.stop()
        first({"question": ask}, 503)

    def test_the_rules_read_a_long_input_only_to_the_limit(self):
        """The accident rule alone reads all of it: a report at the end of a long text is answered."""
        seen = []
        spy = lambda f: lambda text, *a: (seen.append(len(text)), f(text, *a))[1]  # noqa: E731
        with mock.patch.object(desk, "lang", spy(desk.lang)), mock.patch.object(A.inputs, "pii_flag", spy(A.inputs.pii_flag)):
            self.assertEqual(self.svc.ask({"question": "x" + " " * 15900 + "x"})[0], 413)
        self.assertLessEqual(max(seen), 500)
        self.assertEqual(self.svc.ask({"question": "很長" * 1000 + "，馬達冒煙了"})[1]["desk"], "danger")

    def test_the_model_we_ask_for_fits_a_question_of_full_length(self):
        for n in (496, 497, 500):
            q = "壓" * n
            self.assertEqual(self.svc.ask({"question": "DEV", "state": {"pending": q, "inferred": False}})[0], 200, n)
            self.assertIn(q, self.eng.calls[-1][0])
        self.assertEqual(self.svc.ask({"question": "壓" * 501})[0], 413)
        self.assertEqual(self.svc.ask({"question": "壓" * 300, "state": {"pending": "壓" * 300, "inferred": False}})[0], 413)

    def test_one_login_cannot_take_every_place(self):
        """Pages reloaded and asked again leave their questions behind; half of the places stay for the others."""
        again = self.svc.client("u0")  # another person, here on the same account
        with ThreadPoolExecutor(8) as pool:
            mine = [pool.submit(self.svc.ask, {"question": f"SLOW {i}"}) for i in range(5)]
            end = time.time() + 10
            while sum(f.done() for f in mine) < 3 and time.time() < end:
                time.sleep(0.02)
            self.assertEqual(sorted(f.result()[1]["status"] for f in mine if f.done()), ["rejected_busy"] * 3)
            self.assertEqual({f.result()[0] for f in mine if f.done()}, {503})
            theirs = pool.submit(self.svc.ask, {"question": "電壓多少"}, again)
            time.sleep(0.3)
            self.assertFalse(theirs.done())  # waits for its turn, not refused
            self.eng.gate.set()
            self.assertEqual(theirs.result()[0], 200)
            self.assertEqual(sorted(f.result()[0] for f in mine), [200, 200, 503, 503, 503])
        for q in ("HTTP500", "BROKEN", "HTTP500", "電壓"):  # a place is given back whatever the outcome
            code = self.svc.ask({"question": q})[0]
        self.assertEqual(code, 200)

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

    def test_a_follow_up_leans_on_a_confirmed_fact_as_on_any_answer(self):
        self.svc.close()
        self.svc = H.T48Service(self.eng, resolve=lambda q, state, engine: f"{q} | {(state or {}).get('last')}", t48=self.t48)
        cid, before = None, None
        for q, last in (("CLAIMS DEV 過壓報警", None), ("我買 OMS2E 是走 CAN 嗎", None), ("謝謝", None), ("那 OMS2C 呢", "我買 OMS2E 是走 CAN 嗎")):
            n = len(self.eng.calls)
            self.svc.clock.advance(seconds=30)
            body = self.svc.ask({"question": q, "conversation_id": cid})[1]
            cid = body["conversation_id"]
            before = [x for x, _ in self.eng.calls[n:]]
        self.assertEqual(before, [f"{q} | {last}"])

    def test_a_motor_that_does_not_stop_reaches_the_engine_alone_with_the_warning(self):
        self.svc.close()
        self.svc = H.T48Service(self.eng, resolve=lambda q, state, engine: f"{q} | {(state or {}).get('pending')} | {(state or {}).get('last')}", t48=self.t48)
        cid = self.svc.ask({"question": "CLAIMS DEV 過壓報警"})[1]["conversation_id"]
        waits = [{"pending": "電壓", "candidates": c, "inferred": False} for c in (["DEV"], ["DEV", "都不是"], ["DEV", "BVP"], [], desk.options({}))]
        for st in waits:
            for q in ("馬達停不下來", "急停沒反應呢", "馬達失控了", "DEV 停不下來呢", "the motor still won't stop"):
                for c in (cid, None):
                    self.svc.clock.advance(seconds=30)
                    body = self.svc.ask({"question": q, "state": st, "conversation_id": c})[1]
                    self.assertEqual((self.eng.calls[-1][0], body["warning"], body["ticket_offer"]), (f"{q} | None | None", desk.SAFETY[desk.lang(q)], "engineering"))
        answered = {"pending": "電壓", "candidates": ["DEV", "BVP"], "inferred": True}  # nothing was asked back: a follow-up to the answer
        for q, st in (("那會失控嗎", answered), ("DEV", waits[1]), ("DEV 沒有失控", waits[1])):
            self.svc.ask({"question": q, "state": st, "conversation_id": cid})
            self.assertEqual(self.eng.calls[-1][0], f"{q} | 電壓 | None")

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

    def test_the_page_itself_says_what_to_do_in_an_emergency(self):
        """No list of words holds every cry for help. Below the question box, hidden until the session says the desk is on."""
        page = self.svc.c.get("/").text
        line = '<p class="safety hidden" id="safety">有人受傷，或設備冒煙、失控：請先斷電並遠離設備，緊急時撥 119。</p>'
        self.assertEqual(page.count(line), 1)
        self.assertLess(page.index('id="ask-form"'), page.index(line))
        self.assertLess(page.index(line), page.index("</main>"))
        self.assertIn('safety.classList.toggle("hidden", !withList);', page)
        self.assertIn("Someone hurt, or a drive smoking or out of control: cut the power, keep clear, and call 119 in an emergency.", page)

    def test_the_own_records_page_reads_like_the_other_pages(self):
        self.svc.ask({"question": "CLAIMS <b>電壓</b>"})
        self.svc.ask({"question": "HTTP500"})
        rid = self.svc.records()[0]["request_id"]
        self.svc.c.post("/api/feedback", json={"request_id": rid, "rating": "up"})
        t = self.svc.c.get("/history").text
        for want in ("2026/10/29 10:00", "已回覆", "系統錯誤", "有幫助", "--teal", "CLAIMS &lt;b&gt;電壓", "Display U0", 'href="/tickets"'):
            self.assertIn(want, t)
        seen = re.sub(r"<style.*?</style>|<[^>]+>", " ", t, flags=re.S)
        self.assertNotRegex(seen, r"staff|\bok\b|\berror\b|\bup\b|T\d\d:\d\d")


class TestAccess(Base):
    def test_a_password_is_worked_out_without_holding_the_others_up(self):
        real, waited, cookie = AU.check_password, [], self.svc.c.cookies.get(A.COOKIE)

        def slow(pw, rec):
            t = threading.Thread(target=self.svc.auth.session, args=(cookie,))
            t.start()
            t.join(3)
            waited.append(t.is_alive())
            return real(pw, rec)
        with mock.patch.object(AU, "check_password", slow):
            for name in ("u0", "nobody"):
                with self.assertRaises(A.AuthError):
                    self.svc.auth.login(name, "wrong")
            self.svc.auth.login("u0", self.svc.pw["u0"])
        self.assertEqual(waited, [False] * 3)

    def test_guesses_at_the_same_time_are_locked_out_as_one_after_the_other(self):
        n = 12
        real, together, out = AU.check_password, threading.Barrier(n), []

        def at_once(pw, rec):
            together.wait(20)
            return real(pw, rec)

        def guess(pw):
            try:
                self.svc.auth.login("u0", pw)
                out.append("in")
            except A.AuthError as e:
                out.append(str(e))
        with mock.patch.object(AU, "check_password", at_once):
            th = [threading.Thread(target=guess, args=(f"wrong {i}",)) for i in range(n)]
            for t in th:
                t.start()
            for t in th:
                t.join(60)
        self.assertEqual(sorted(out), ["locked"] * (n - 4) + ["login failed"] * 4)
        with self.assertRaisesRegex(A.AuthError, "locked"):  # the right password too
            self.svc.auth.login("u0", self.svc.pw["u0"])
        self.svc.clock.advance(minutes=16)
        self.svc.auth.login("u0", self.svc.pw["u0"])

    def test_the_right_password_of_a_lock_or_a_reset_meanwhile_does_not_count(self):
        real, new = AU.check_password, "pw-new-correct-horse"
        for change, pw, enters in ((lambda: self.svc.auth.set_password("u0", new, "t"), self.svc.pw["u0"], False),
                                   (lambda: self.svc.auth.set_password("u0", self.svc.pw["u0"], "t"), self.svc.pw["u0"], True)):
            todo = [change]

            def check(p, rec):
                got = real(p, rec)
                if todo:
                    todo.pop()()  # an admin resets the password while this one is worked out
                return got
            with mock.patch.object(AU, "check_password", check):
                if enters:
                    self.svc.auth.login("u0", pw)
                else:
                    with self.assertRaises(A.AuthError):
                        self.svc.auth.login("u0", pw)

    def test_every_refused_login_does_the_same_work(self):
        work = []
        real = AU.hashlib.scrypt
        with mock.patch.object(AU.hashlib, "scrypt", lambda *a, **k: (work.append(1), real(*a, **k))[1]):
            for name in ["nobody"] + ["u0"] * 6:  # unknown, wrong, locked
                n = len(work)
                with self.assertRaises(A.AuthError):
                    self.svc.auth.login(name, "wrong")
                self.assertEqual(len(work) - n, 1)

    def test_a_cookie_that_is_no_ascii_is_no_session(self):
        c = self.svc.client("u0")
        c.cookies.clear()
        for path, code in (("/login", 200), ("/", 303), ("/api/session", 401)):
            r = c.get(path, headers={"cookie": A.COOKIE.encode() + b"=\xe9.\xe9"}, follow_redirects=False)
            self.assertEqual(r.status_code, code)

    def test_malformed_feedback_is_a_bad_request(self):
        rid = self.svc.ask({"question": "CLAIMS 電壓"})[1]["request_id"]
        ok = {"request_id": rid, "rating": "down"}
        for bad in ("[]", "5", "null", "[" * 8000 + "]" * 8000, '{"request_id": [1], "rating": "up"}', '{"request_id": {}, "rating": "up"}',
                    json.dumps(ok | {"correction_text": 5}), json.dumps(ok | {"correction_text": "\ud800"}),
                    json.dumps(ok | {"category": []}), json.dumps(ok | {"rating": ["up"]})):
            r = self.svc.c.post("/api/feedback", content=bad)
            self.assertEqual((r.status_code, "content-security-policy" in r.headers), (400, True), bad[:60])
        for good in (ok, ok | {"correction_text": None, "category": None, "cited_wrong": None}, ok | {"correction_text": "更正", "category": "wrong_fact"}):
            self.assertEqual(self.svc.c.post("/api/feedback", json=good).status_code, 200)

    def test_the_last_rating_of_a_reply_is_the_one_that_counts(self):
        a, b = (self.svc.ask({"question": f"CLAIMS {i}"})[1]["request_id"] for i in range(2))
        rate = lambda rid, r: self.svc.c.post("/api/feedback", json={"request_id": rid, "rating": r})  # noqa: E731
        down = lambda: A.metrics(self.svc.cfg, self.svc.store, {}, self.svc.clock, True)["down_rate"]  # noqa: E731
        self.assertIsNone(down())
        rate(a, "up")
        for _ in range(9):
            rate(b, "down")
        self.assertEqual(down(), 0.5)
        rate(b, "up")
        self.assertEqual(down(), 0)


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
