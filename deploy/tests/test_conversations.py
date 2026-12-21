"""Each account's own conversations (deploy/conversations.py; operator 2026-12-21): the list, a replay that equals what was
shown, follow-up questions, removal; the isolation of accounts on all four. FakeEngine, synthetic questions."""
from __future__ import annotations

import json
import threading
import time
import unittest
from unittest import mock

import asked

from deploy import app as A
from deploy import conversations, logstore
from deploy.tests import helpers as H
from deploy.tests.test_desk_service import ON, DeskEngine
from deploy.tests.test_t48 import FLOW_REASON, fake_resolve

ACCOUNTS = (("u0", "staff", "L3"), ("u1", "staff", "L3"), ("adm", "admin", "L3"), ("rd1", "rd", "L3"), ("low", "staff", "L2"))
SHOWN_ELSEWHERE = {"conversation_id"}  # in the live reply; the replay has it once, at the top


class Base(unittest.TestCase):
    t48 = ON

    def setUp(self):
        self.eng = DeskEngine()
        self.svc = H.T48Service(self.eng, resolve=fake_resolve, t48=self.t48, accounts=ACCOUNTS)
        self.c = self.svc.c

    def tearDown(self):
        self.eng.gate.set()
        self.svc.close()

    def ask(self, q, cid=None, client=None, state=None, code=200):
        got, body, _ = self.svc.ask({"question": q, "state": state, "conversation_id": cid}, client)
        self.assertEqual(got, code, body)
        return body

    def items(self, client=None, **q):
        r = (client or self.c).get("/api/conversations", params=q)
        self.assertEqual(r.status_code, 200)
        return r.json()

    def open(self, cid, client=None):
        return (client or self.c).get(f"/api/conversations/{cid}")

    def remove(self, cid, client=None, **kw):
        return (client or self.c).post(f"/api/conversations/{cid}/remove", **kw)

    def restarted(self):
        """The web process started again on the same state."""
        self.svc.store.close()
        self.svc.store = H.store(self.svc.cfg, self.svc.clock)
        self.svc.app = A.create_app(self.svc.cfg, self.svc.release, clock=self.svc.clock, store=self.svc.store, auth=self.svc.auth)
        self.c = self.svc.c = self.svc.client("u0")


class TestReplay(Base):
    def test_every_kind_of_reply_comes_back_as_it_was_shown_without_the_engine(self):
        cid, live = None, []
        for q, st in (("CLAIMS 電壓", None), ("TABLE 站號", None), ("WHICH 電壓", None), ("BVP", {"pending": "WHICH 電壓", "candidates": [], "inferred": False}),
                      ("未寫系列 電流多少", None), ("我要找真人", None), ("馬達冒煙了", None), ("MISS 顏色", None), ("CLAIMS 為什麼起火", None), ("HTTP500 電壓", None)):
            code, body, _ = self.svc.ask({"question": q, "state": st, "conversation_id": cid})
            cid = cid or body["conversation_id"]
            self.assertEqual(body["conversation_id"], cid)
            live.append((q, st, code, {k: v for k, v in body.items() if k not in SHOWN_ELSEWHERE}))
            self.svc.clock.advance(seconds=30)
        calls = len(self.eng.calls)
        for restart in (False, True):
            if restart:
                self.svc.store.close_day()  # the records are in a closed file and in the open one
                self.svc.clock.advance(days=1)
                self.restarted()
                live.append(("你好", None, 200, {k: v for k, v in self.ask("你好", cid).items() if k not in SHOWN_ELSEWHERE}))
            got = self.open(cid).json()
            self.assertEqual((got["id"], got["title"]), (cid, "CLAIMS 電壓"))
            self.assertEqual([(t["question"], t["state"], t["code"], t["reply"]) for t in got["turns"]], live)
        self.assertEqual(len(self.eng.calls), calls)
        self.assertIn("| 1 | ON |", json.dumps(got, ensure_ascii=False))  # the attached table
        for internal in ("trace", "truth", "client_ip", "chunk_ids", "timings_ms", "display_name", "nonce"):
            self.assertNotIn(f'"{internal}"', json.dumps(got, ensure_ascii=False))

    def test_the_ticket_and_the_rating_come_back(self):
        a = self.ask("TABLE 站號")
        cid, rid = a["conversation_id"], a["request_id"]
        b = self.ask("CLAIMS 電壓", cid)
        self.assertEqual(self.c.post("/api/tickets", json={"request_id": rid, "category": "engineering"}).status_code, 200)
        self.assertEqual(self.c.post("/api/feedback", json={"request_id": b["request_id"], "rating": "up"}).status_code, 200)
        for restart in (False, True):
            if restart:
                self.restarted()
            self.assertEqual([(t["ticket"], t["rating"]) for t in self.open(cid).json()["turns"]], [(rid[:8], None), (None, "up")])

    def test_records_without_a_conversation_and_blank_turns_are_not_listed(self):
        self.svc.store.append({"kind": "request", "request_id": "old", "user": {"username": "u0", "display_name": "D"}, "status": "ok",
                               "question": "舊紀錄", "ts_start": "2026-10-28T01:00:00.000Z", "record_level": "L3"})
        self.assertIsNone(self.ask(" ", code=400)["conversation_id"])
        self.restarted()
        self.assertEqual(self.items(), {"items": [], "next": None})


class TestFollowUp(Base):
    """A short follow-up leans on the question before it in its own conversation, as the log has it."""

    def setUp(self):
        super().setUp()
        self.svc.close()
        self.svc = H.T48Service(self.eng, resolve=self.resolve, t48=self.t48, accounts=ACCOUNTS)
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
        late = threading.Thread(target=self.ask, args=("SLOW DEV 的電源電壓範圍", a))
        late.start()
        while len(self.eng.calls) < 3:
            time.sleep(0.01)
        self.eng.gate.set()
        self.assertEqual(self.said("那 EV 呢", b)[1], "CLAIMS EV 的重量")
        late.join()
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


class TestList(Base):
    def test_newest_first_with_the_day_groups_and_in_pages(self):
        self.svc.clock.advance(days=-3)
        ids = []
        for q in ("MISS 一", "MISS 二", "MISS 三", "MISS 四"):
            self.c = self.svc.c = self.svc.client("u0")  # a session ends after 12 hours
            ids.append(self.ask(q)["conversation_id"])
            self.svc.clock.advance(days=1)
        self.svc.clock.advance(days=-1)
        self.c = self.svc.c = self.svc.client("u0")
        self.assertEqual([(x["title"], x["group"], x["date"]) for x in self.items()["items"]],
                         [("MISS 四", "today", "2026-10-29"), ("MISS 三", "yesterday", "2026-10-28"),
                          ("MISS 二", "earlier", "2026-10-27"), ("MISS 一", "earlier", "2026-10-26")])
        p1 = self.items(limit=3)
        p2 = self.items(limit=3, before=p1["next"])
        self.assertEqual([x["id"] for x in p1["items"] + p2["items"]], ids[::-1])
        self.assertIsNone(p2["next"])
        self.svc.clock.advance(minutes=1)
        self.ask("MISS 接著問", ids[0])  # an old one asked again is the newest; its title stays
        self.assertEqual([x["title"] for x in self.items()["items"]], ["MISS 一", "MISS 四", "MISS 三", "MISS 二"])

    def test_the_list_is_limited_and_reads_no_log_file(self):
        t = self.svc.app.state.conversations
        for i in range(250):
            t.add({"kind": "request", "request_id": f"r{i}", "seq": i, "user": {"username": "u0"}, "conversation_id": f"c{i}", "question": "題" * 400,
                   "ts_start": f"2026-10-29T01:{i // 60:02d}:{i % 60:02d}.000Z", "record_level": "L3", "view": {"code": 200, "body": {}}}, "seg")
        with mock.patch.object(logstore, "read_records", side_effect=AssertionError), mock.patch("builtins.open", side_effect=AssertionError):
            got = t.page({"username": "u0", "level": "L3"}, None, 10 ** 6, "2026-10-29")
        self.assertEqual(len(got["items"]), conversations.PAGE_MAX)
        self.assertLessEqual(max(len(x["title"]) for x in got["items"]), conversations.TITLE_MAX)
        for bad in ("0", "-5", "x"):
            self.assertIn(self.c.get("/api/conversations", params={"limit": bad}).status_code, (200, 422))
        self.assertEqual(self.c.get("/api/conversations", params={"before": "不是游標"}).status_code, 200)


class TestIsolation(Base):
    def test_another_account_an_admin_and_a_guess_all_get_the_same_404(self):
        cid = self.ask("CLAIMS 電壓")["conversation_id"]
        n_calls, n_recs = len(self.eng.calls), len(self.svc.records())
        for who in ("u1", "adm", "rd1", "low"):
            other = self.svc.client(who)
            self.assertEqual(self.items(other)["items"], [])
            for guess in (cid, "00000000-0000-4000-8000-000000000000"):
                with self.subTest(who=who, own_by_other=guess == cid):
                    self.assertEqual((self.open(guess, other).status_code, self.open(guess, other).json()), (404, {"error": "not found"}))
                    self.assertEqual((self.remove(guess, other).status_code, self.remove(guess, other).json()), (404, {"error": "not found"}))
                    body = self.ask("CLAIMS 接著問", guess, other, code=404)
                    self.assertEqual({k: body[k] for k in ("error", "status")}, {"error": "not found", "status": "not_found"})
        self.assertEqual((len(self.eng.calls), len(self.svc.records())), (n_calls, n_recs))
        self.assertEqual(len(self.open(cid).json()["turns"]), 1)
        for bad in (7, ["x"], {"a": 1}, "", "\ud800"):
            r = self.c.post("/api/ask", content=json.dumps({"question": "CLAIMS", "conversation_id": bad}))
            self.assertEqual(r.status_code, 404, bad)

    def test_no_session_and_no_csrf_token(self):
        from fastapi.testclient import TestClient
        cid = self.ask("CLAIMS 電壓")["conversation_id"]
        anon = TestClient(self.svc.app, base_url="https://testserver")
        self.assertEqual([anon.get("/api/conversations").status_code, self.open(cid, anon).status_code, self.remove(cid, anon).status_code], [401] * 3)
        for token in ("", "wrong"):
            self.assertEqual(self.remove(cid, headers={"x-csrf-token": token}).status_code, 403)
        self.assertEqual(len(self.items()["items"]), 1)

    def test_an_account_whose_level_was_lowered_does_not_reach_the_earlier_level(self):
        cid = self.ask("CLAIMS 電壓")["conversation_id"]
        users = self.svc.auth.users()
        users["u0"]["level"] = "L2"
        self.svc.auth._save_users(users)
        self.assertEqual((self.items()["items"], self.open(cid).status_code, self.remove(cid).status_code), ([], 404, 404))

    def test_an_accident_is_answered_whatever_the_conversation(self):
        cid = self.ask("CLAIMS 電壓")["conversation_id"]
        body = self.ask("馬達冒煙了", cid, self.svc.client("u1"))
        self.assertEqual(body["desk"], "danger")
        self.assertNotEqual(body["conversation_id"], cid)
        self.assertEqual(len(self.open(cid).json()["turns"]), 1)

    def test_four_people_and_two_tabs_at_once(self):
        import time
        plain = DeskEngine._ask
        out, errs = {}, []

        def slow(eng, q):
            time.sleep(0.05)
            return plain(eng, q)

        def tab(user, n):
            try:
                c, cid = clients[user, n], None
                for i in range(3):
                    r = c.post("/api/ask", json={"question": f"M1 {user} tab{n} q{i}", "conversation_id": cid})
                    while r.status_code == 503:  # the queue is full
                        time.sleep(0.05)
                        r = c.post("/api/ask", json={"question": f"M1 {user} tab{n} q{i}", "conversation_id": cid})
                        cid = r.json()["conversation_id"]
                    cid = r.json()["conversation_id"]
                out[user, n] = cid
            except Exception as e:  # noqa: BLE001
                errs.append(e)
        clients = {(u, n): self.svc.client(u) for u in ("u0", "u1", "adm", "rd1") for n in (1, 2)}
        with mock.patch.object(DeskEngine, "_ask", slow):
            th = [threading.Thread(target=tab, args=k) for k in clients]
            [t.start() for t in th]
            [t.join(60) for t in th]
        self.assertEqual(errs, [])
        self.assertEqual(len(set(out.values())), 8)
        for (u, n), cid in out.items():
            turns = [t["question"] for t in self.open(cid, clients[u, n]).json()["turns"]]
            self.assertEqual({q.rsplit(" ", 1)[0] for q in turns}, {f"M1 {u} tab{n}"})
            self.assertTrue(all(x["title"].startswith(f"M1 {u} ") for x in self.items(clients[u, n])["items"]))


class TestRemove(Base):
    def test_removed_from_the_list_and_kept_in_the_log(self):
        cid, keep = self.ask("CLAIMS 電壓")["conversation_id"], self.ask("MISS 顏色")["conversation_id"]
        before = self.svc.records()
        self.assertEqual(self.remove(cid).status_code, 200)
        for restart in (False, True):
            if restart:
                self.restarted()
            self.assertEqual([x["id"] for x in self.items()["items"]], [keep])
            self.assertEqual((self.open(cid).status_code, self.remove(cid).status_code), (404, 404))
            self.ask("CLAIMS 接著問", cid, code=404)
        self.assertEqual(self.svc.records(), before)
        ev = [x for x in logstore.read_records(self.svc.store.active)[0] if x["kind"] == conversations.REMOVED]
        self.assertEqual([(x["conversation_id"], x["user"]["username"]) for x in ev], [(cid, "u0")])
        self.assertNotIn("CLAIMS", json.dumps(ev))
        self.svc.store.close_day()
        H.anchor_now(self.svc.cfg)
        self.assertTrue(logstore.verify(self.svc.cfg)["ok"])

    def test_erasing_a_person_erases_the_replays(self):
        from deploy import redact
        pending = "合成待問題目肆伍陸柒捌玖拾佰仟"
        cid = self.ask("CLAIMS 請問合成型號零壹貳參的額定電流", state={"pending": pending, "candidates": ["m1"], "inferred": False})["conversation_id"]
        self.ask("TABLE 請問合成站號設定甲乙丙丁", cid)
        self.ask("未寫系列 合成電流戊己庚辛壬癸", cid)
        other = self.ask("MISS another user", client=self.svc.client("u1"))["conversation_id"]
        shown = json.dumps(self.open(cid).json(), ensure_ascii=False)
        cfg = self.svc.cfg
        self.svc.store.close_day()
        H.anchor_now(cfg)
        redact.redact_person(cfg, self.svc.store, "u0", "erasure (test)", "admin1", "operator", lambda: H.anchor_now(cfg))
        self.assertTrue(logstore.verify(cfg)["ok"])
        texts = [pending, "請問合成型號零壹貳參的額定電流", "請問合成站號設定甲乙丙丁", "合成電流戊己庚辛壬癸", "合成主張子丑寅卯辰巳午未",
                 "合成引文申酉戌亥天地玄黃", "合成手冊，第 12–13 頁 合成表"]
        for t in texts:
            self.assertIn(t, shown)
        windows = {t[i:i + 8] for t in [*texts, FLOW_REASON] for i in range(len(t) - 7)}
        for p in [p for root in (cfg.state, cfg.handoff, cfg.anchor, cfg.export) if root.exists() for p in root.rglob("*") if p.is_file()]:
            data = p.read_bytes().decode("utf-8", "replace")
            self.assertFalse([w for w in windows if w in data], p.name)
        self.restarted()
        self.assertEqual((self.items()["items"], self.open(cid).status_code), ([], 404))
        self.assertEqual(self.open(other, self.svc.client("u1")).status_code, 200)

    def test_the_log_files_stay_private(self):
        self.ask("CLAIMS 電壓")
        self.assertEqual(self.svc.store.active.stat().st_mode & 0o777, 0o600)


class TestAfterACrash(Base):
    def test_a_day_file_left_empty_does_not_break_the_day(self):
        self.ask("CLAIMS 前一天")
        self.svc.clock.advance(days=1)
        with mock.patch.object(logstore.LogStore, "_new_segment", autospec=True) as cut:
            cut.side_effect = lambda st, date, *a, **k: (st.dir / f"req-{date}.jsonl").touch(mode=0o600)  # died before the checkpoint
            self.svc.store.close_day()
        self.restarted()
        self.assertTrue(any(p.stat().st_size == 0 for p in self.svc.cfg.logs.iterdir()))
        cid = self.ask("CLAIMS 電壓")["conversation_id"]
        r = self.open(cid)
        self.assertEqual((r.status_code, [t["question"] for t in r.json()["turns"]]), (200, ["CLAIMS 電壓"]))
        self.assertEqual([x["error"] for x in logstore.verify(self.svc.cfg)["errors"]],
                         ["checkpoint does not continue the chain"])  # the audit still shows the crash, as before


class TestNameUsedAgain(Base):
    def test_a_name_with_records_is_not_given_to_a_new_account(self):
        from deploy.auth import AuthError
        self.ask("CLAIMS 前人的問題", client=self.svc.client("u1"))
        users = self.svc.auth.users()
        del users["u1"]
        self.svc.auth._save_users(users)
        with self.assertRaisesRegex(AuthError, "already has records"):
            self.svc.auth.add_user("u1", "pw-u1-another-person", "New Person")
        self.assertNotIn("u1", self.svc.auth.users())  # so neither /api/history nor /api/conversations can be reached with it
        self.svc.auth.add_user("u1b", "pw-u1b-another-person", "New Person")
        self.svc.pw["u1b"] = "pw-u1b-another-person"
        c = self.svc.client("u1b")
        self.assertEqual((self.items(c)["items"], c.get("/api/history").json()["items"]), ([], []))


class TestDeskOff(Base):
    t48 = None

    def test_nothing_is_added_with_the_switch_off(self):
        body = self.ask("CLAIMS", "anything")
        self.assertNotIn("conversation_id", body)
        self.assertFalse({"conversation_id", "view"} & set(self.svc.records()[-1]))
        self.assertEqual([self.c.get("/api/conversations").status_code, self.open("x").status_code, self.remove("x").status_code], [404] * 3)


if __name__ == "__main__":
    unittest.main()
