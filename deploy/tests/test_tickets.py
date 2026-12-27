"""Cloud-Trial-1 CT-7', CT-8', CT-9, CT-11(b), CT-15 and the trace strip (Fable 11-23): hand-off tickets, feedback,
the record contract, the trial notice on the page, 503 while the worker restarts. FakeEngine, synthetic questions."""
from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import json
import re
import shutil
import subprocess
import unittest
from unittest import mock

from deploy import app as A
from deploy import ops, tickets
from deploy.config import REPO, TZ
from deploy.tests import helpers as H
from deploy.tests.test_t48 import ERROR_KEYS, FakeEngine, fake_resolve

DROPPED = "合成未過核對句甲乙丙丁戊己庚辛"
NOTE = "合成工單備註子丑寅卯辰巳午未申酉"
REPLY_TEXT = "合成工單回覆天地玄黃宇宙洪荒日月"
HANDOFF_TEXT = ("這題涉及撥碼與站號，已轉人工。\n\n合成手冊，第 12–13 頁 合成站號表\n| 站號 | SW1 |\n| --- | --- |\n"
                "| 1 | <b>ON</b><script>alert(1)</script> |")


class TrialEngine(FakeEngine):
    def ask(self, q, mode=None):
        r = super().ask(q, mode)
        if "HANDOFF" in q:
            r["flow"] = {"next": "handoff", "reason": "x"}
        return r

    def _ask(self, q):
        base = {"claims": [], "timings": {"total_s": 0.0}, "model": "fake",
                "trace": {"route": ["m1"], "dropped": [{"reason": "no quote", "text": DROPPED}]},
                "truth": {"status": "ok", "verdicts": ["no"]}}
        if "TABLE" in q:
            return base | {"status": "abstain", "route": "hr_handoff", "reply": HANDOFF_TEXT, "flow": {"next": "handoff"}}
        if "ABSTAIN" in q:
            return base | {"status": "abstain", "reply": "合成拒答"}
        if "BUSINESS" in q:
            return base | {"status": "answer", "route": "business", "reply": "合成業務"}
        if "TRACE" in q or "HANDOFF" in q:
            return base | {"status": "answer", "route": "fact", "reply": "合成回答"}
        return super()._ask(q)


class Base(unittest.TestCase):
    def setUp(self):
        self.eng = TrialEngine()
        self.svc = H.T48Service(self.eng, resolve=fake_resolve,
                                accounts=(("u0", "staff", "L3"), ("u1", "staff", "L3"), ("rd1", "rd", "L3"), ("rdlow", "rd", "L2")))
        self.rd = self.svc.client("rd1")

    def tearDown(self):
        self.eng.gate.set()
        self.svc.close()

    def all_recs(self):
        out = []
        for sg in A.logstore.segments(self.svc.cfg.logs):
            out += A.logstore.read_records(sg.path)[0]
        return out

    def ticket(self, rid, client=None, **kw):
        r = (client or self.svc.c).post("/api/tickets", json={"request_id": rid, "category": "engineering"} | kw)
        return r.status_code, r.json()


class TestTrace(Base):
    def test_trace_and_truth_never_reach_the_user_and_stay_in_the_record(self):
        c, body, _ = self.svc.ask({"question": "M1 TRACE"})
        self.assertEqual(c, 200)
        self.assertFalse({"trace", "truth"} & set(body))
        self.assertNotIn(DROPPED, json.dumps(body, ensure_ascii=False))
        rec = self.svc.records()[-1]
        self.assertEqual(rec["trace"]["dropped"][0]["text"], DROPPED)
        self.assertEqual(rec["truth"]["verdicts"], ["no"])


class TestOffer(Base):
    def test_ticket_offer_per_outcome_and_absent_on_errors(self):
        for q, want in (("M1 ABSTAIN", "engineering"), ("M1 BUSINESS", "sales"), ("M1 HANDOFF", "engineering"),
                        ("M1", None), ("M1 DIAG", None)):
            c, body, _ = self.svc.ask({"question": q})
            self.assertEqual((c, body["ticket_offer"]), (200, want), q)
        c, body, _ = self.svc.ask({"question": "HTTP500"})
        self.assertEqual(set(body), ERROR_KEYS)
        self.assertIsNone(tickets.ticket_offer("answer", "[redacted]"))


class TestTickets(Base):
    def test_ask_abstain_ticket_answer_asker_sees_it(self):
        _, body, _ = self.svc.ask({"question": "M1 ABSTAIN"})
        rid = body["request_id"]
        self.assertEqual(self.ticket(rid, ticket_note=NOTE), (200, {"ok": True, "ticket": rid[:8]}))
        r = self.rd.get("/rd/tickets")
        self.assertEqual(r.status_code, 200)
        self.assertIn(NOTE, r.text)
        csrf = re.search(r'name="csrf" value="([^"]+)"', r.text)[1]
        r = self.rd.post("/rd/tickets/answer", data={"csrf": csrf, "request_id": rid, "ticket_answer": REPLY_TEXT},
                         follow_redirects=False)
        self.assertEqual(r.status_code, 303)
        items = self.svc.c.get("/api/tickets").json()["items"]
        self.assertEqual([(i["state"], i["answer"], i["question"]) for i in items], [("answered", REPLY_TEXT, "M1 ABSTAIN")])
        self.assertIn(REPLY_TEXT, self.svc.c.get("/tickets").text)
        recs = self.all_recs()
        cr = next(x for x in recs if x["kind"] == "ticket_created")
        self.assertEqual({k: cr[k] for k in ("request_id", "actor", "category", "ticket_note", "offer", "source", "pii_flag")},
                         {"request_id": rid, "actor": "u0", "category": "engineering", "ticket_note": NOTE,
                          "offer": "engineering", "source": "reply", "pii_flag": False})
        an = next(x for x in recs if x["kind"] == "ticket_answered")
        self.assertEqual((an["user"]["username"], an["actor"], an["ticket_answer"]), ("u0", "rd1", REPLY_TEXT))
        viewed = [x for x in recs if x["kind"] == "ticket_viewed"]
        self.assertEqual((len(viewed), viewed[0]["ticket_ids"], viewed[0]["actor"]), (1, [rid], "rd1"))
        self.assertEqual(self.svc.c.get("/api/tickets").json()["items"][0]["ticket"], rid[:8])
        T = tickets.Tickets()
        T.load(self.svc.cfg.logs)  # rebuilt at start
        self.assertEqual(T.t[rid]["state"], "answered")

    def test_h1_the_engineer_sees_the_reply_with_its_pages_and_table_escaped(self):
        _, body, _ = self.svc.ask({"question": "M1 TABLE"})
        self.assertEqual(self.ticket(body["request_id"])[0], 200)
        page = self.rd.get("/rd/tickets").text
        self.assertIn("合成手冊，第 12–13 頁 合成站號表", page)
        self.assertIn("<tr><td>1</td><td>&lt;b&gt;ON&lt;/b&gt;&lt;script&gt;alert(1)&lt;/script&gt;</td></tr>", page)
        self.assertNotIn("<script>alert(1)", page)
        self.assertNotIn("<b>ON", page)
        for who in ("u0", "rdlow"):  # the asker's role, an rd user below L3: as before
            r = self.svc.client(who).get("/rd/tickets")
            self.assertEqual(r.status_code, 403)
            self.assertNotIn("合成站號表", r.text)
        self.assertNotIn("reply", self.svc.c.get("/api/tickets").json()["items"][0])  # the asker's contract keys only
        T = tickets.Tickets()
        T.load(self.svc.cfg.logs)  # after a restart
        self.assertEqual(T.reply[body["request_id"]], HANDOFF_TEXT)

    def test_h1_a_ticket_without_a_recorded_reply_is_still_listed(self):
        _, body, _ = self.svc.ask({"question": "HTTP500"})
        self.assertEqual(self.ticket(body["request_id"], ticket_note=NOTE)[0], 200)
        r = self.rd.get("/rd/tickets")
        self.assertEqual(r.status_code, 200)
        self.assertIn(NOTE, r.text)
        self.assertNotIn("系統回覆", r.text)

    def test_one_ticket_per_request_under_concurrency(self):
        _, body, _ = self.svc.ask({"question": "M1"})
        with cf.ThreadPoolExecutor(2) as ex:
            codes = sorted(f.result()[0] for f in [ex.submit(self.ticket, body["request_id"]) for _ in range(2)])
        self.assertEqual(codes, [200, 409])
        self.assertEqual(sum(1 for x in self.all_recs() if x["kind"] == "ticket_created"), 1)

    def test_access_rules(self):
        _, body, _ = self.svc.ask({"question": "M1"})
        rid = body["request_id"]
        u1 = self.svc.client("u1")
        self.assertEqual(self.ticket(rid, u1)[0], 404)  # another asker's question
        self.assertEqual(self.ticket("nope")[0], 404)
        self.assertEqual(self.ticket(rid, category="x")[0], 400)
        self.assertEqual(self.ticket(rid, ticket_note="長" * 2001)[0], 413)
        self.assertEqual(self.ticket(rid)[0], 200)
        self.assertEqual(u1.get("/api/tickets").json()["items"], [])
        self.assertEqual(self.svc.c.get("/rd/tickets").status_code, 403)  # staff
        self.assertEqual(self.svc.c.post("/api/rd/tickets/answer", json={"request_id": rid, "ticket_answer": "x"}).status_code, 403)
        self.assertEqual(self.svc.client("rdlow").get("/rd/tickets").status_code, 403)  # rd below L3
        self.assertEqual(self.rd.post("/rd/tickets/answer", data={"request_id": rid, "ticket_answer": "x"}).status_code, 403)  # no csrf
        self.assertEqual(self.rd.post("/api/rd/tickets/answer", json={"request_id": "nope", "ticket_answer": "x"}).status_code, 404)
        self.assertEqual(self.rd.post("/api/rd/tickets/answer", json={"request_id": rid, "ticket_answer": " "}).status_code, 400)

    def test_day_closure_503(self):
        _, body, _ = self.svc.ask({"question": "M1"})
        self.svc.store.accepting = False
        try:
            c, b = self.ticket(body["request_id"])
        finally:
            self.svc.store.accepting = True
        self.assertEqual((c, b["error"]), (503, "closed"))

    def test_the_tickets_page_leads_to_the_own_records(self):
        for client in (self.svc.c, self.rd):
            self.assertIn('href="/history"', client.get("/tickets").text)
        self.assertEqual(self.svc.c.get("/history").status_code, 200)

    def test_logout_after_the_session_ended_leads_to_the_login_page(self):
        out = lambda csrf: self.svc.c.post("/logout", data={"csrf": csrf}, follow_redirects=False)
        token = self.svc.c.headers["x-csrf-token"]
        for wrong in ("", "wrong"):
            self.assertEqual(out(wrong).status_code, 403)
        self.assertEqual(self.svc.c.get("/api/session").status_code, 200)  # still logged in
        self.svc.clock.advance(hours=8, minutes=1)
        r = out(token)
        self.assertEqual((r.status_code, r.headers["location"]), (303, "/login"))
        self.assertNotIn("set-cookie", r.headers)
        self.assertIn("登入已逾時", self.svc.c.get("/login").text)

    def test_redaction_and_every_reader_after_it(self):
        from deploy import curate, docgap, redact
        _, body, _ = self.svc.ask({"question": "M1 TRACE"})
        rid = body["request_id"]
        self.svc.c.post("/api/feedback", json={"request_id": rid, "rating": "down", "category": "wrong_fact"})
        self.ticket(rid, ticket_note=NOTE)
        self.rd.post("/api/rd/tickets/answer", json={"request_id": rid, "ticket_answer": REPLY_TEXT})
        self.svc.ask({"question": "M1 DIAG"}, self.svc.client("u1"))  # another user: no trace text
        adm_pw = "pw-adm-correct-horse"
        self.svc.auth.add_user("adm", adm_pw, "Adm", "admin", "L3")
        self.svc.pw["adm"] = adm_pw
        self.assertEqual(self.svc.client("adm").get("/api/admin/metrics").status_code, 200)
        self.assertEqual(self.svc.c.get("/history").status_code, 200)
        cfg = self.svc.cfg
        curate.curator_view(cfg, "L3")
        self.svc.store.close_day()
        H.anchor_now(cfg)
        self.assertTrue(A.logstore.verify(cfg)["ok"])
        self.assertIsInstance(docgap.rd_data(cfg, "L3", dt.date.today()), dict)
        res = redact.redact_person(cfg, self.svc.store, "u0", "erasure (test)", "admin1", "operator", lambda: H.anchor_now(cfg))
        self.assertGreater(res["targets"], 0)
        self.assertTrue(A.logstore.verify(cfg)["ok"])
        windows = {t[i:i + 8] for t in (DROPPED, NOTE, REPLY_TEXT) for i in range(len(t) - 7)}
        for root in (cfg.state, cfg.handoff, cfg.anchor):
            for p in (x for x in root.rglob("*") if x.is_file()):
                data = p.read_bytes().decode("utf-8", "replace")
                self.assertFalse([w for w in windows if w in data], p.name)
        T = tickets.Tickets()
        T.load(cfg.logs)
        self.assertEqual((T.t[rid]["ticket_note"], T.t[rid]["answer"]), (A.logstore.REDACTED, A.logstore.REDACTED))
        day = self.svc.clock().astimezone(TZ).date().isoformat()
        _, rep = ops.trial_report(cfg, day, day)  # reads redacted records (flow "[redacted]")
        self.assertEqual(rep["total"]["tickets_created"], 1)
        self.assertTrue(ops.unanswered(cfg, day).exists())


class TestFeedbackAndContract(Base):
    def test_ct8_feedback_api(self):
        _, body, _ = self.svc.ask({"question": "M1"})
        rid = body["request_id"]
        self.assertEqual(self.svc.c.post("/api/feedback", json={"request_id": rid, "rating": "up"}).status_code, 200)
        self.assertEqual(self.svc.client("u1").post("/api/feedback", json={"request_id": rid, "rating": "up"}).status_code, 404)
        self.assertEqual(self.svc.c.post("/api/feedback", json={"request_id": rid, "rating": "down",
                                                                 "correction_text": "長" * 2001}).status_code, 413)
        self.assertEqual([x["rating"] for x in self.all_recs() if x["kind"] == "feedback"], ["up"])

    def test_ct9_record_fields_joined_by_request_id(self):
        _, body, _ = self.svc.ask({"question": "M1 CLAIMS"})
        rid = body["request_id"]
        self.svc.c.post("/api/feedback", json={"request_id": rid, "rating": "up"})
        self.ticket(rid)
        rec = self.svc.records()[-1]
        for k in ("ts_start", "ts_end", "user", "question", "question_asked", "flow", "route_kind", "outcome", "status",
                  "latency_ms", "timings", "claims", "chunk_ids", "trace", "truth"):
            self.assertIn(k, rec)
        self.assertIsInstance(rec["latency_ms"]["total_ms"], float)
        self.assertEqual({(x["kind"]) for x in self.all_recs() if x.get("request_id") == rid},
                         {"request_start", "request", "feedback", "ticket_created"})


class TestCT15(Base):
    def test_worker_down_is_503_with_retry_after(self):
        self.svc.w.stop()
        c, body, hdr = self.svc.ask({"question": "M1"})
        self.assertEqual((c, body["status"], body["message"], hdr.get("retry-after")),
                         (503, "WorkerUnavailable", A.MSG["WorkerUnavailable"], "15"))
        rec = self.svc.records()[-1]
        self.assertEqual((rec["status"], rec["error_class"], rec["outcome"]), ("error", "WorkerUnavailable", "WorkerUnavailable"))

    def test_worker_not_ready_is_503_too(self):
        with mock.patch.object(A.worker, "ask", return_value={"status": "error", "error_class": "WorkerNotStarting"}):
            c, body, hdr = self.svc.ask({"question": "M1"})
        self.assertEqual((c, body["status"], hdr.get("retry-after")), (503, "WorkerUnavailable", "15"))
        self.assertEqual(self.svc.records()[-1]["error_class"], "WorkerNotStarting")

    def test_web_ready_written_once(self):
        ready = {"state": "ready", "warm": True, "manifest_ok": True, "llm_ok": True}
        st: dict = {}
        with mock.patch.object(A.worker, "ask", return_value={"state": "down"}):
            self.assertFalse(self.svc.app.state.mark_ready_once(st))
        with mock.patch.object(A.worker, "ask", return_value=ready):
            self.assertTrue(self.svc.app.state.mark_ready_once(st))
            self.assertFalse(self.svc.app.state.mark_ready_once(st))
        lines = (self.svc.cfg.run / ops.UPTIME).read_text().splitlines()
        self.assertEqual([json.loads(x)["event"] for x in lines], ["web_ready"])


class TestPage(unittest.TestCase):
    def test_ct11b_notice_and_categories_on_the_page(self):
        html = (REPO / "demo" / "static" / "index.html").read_text("utf-8")
        self.assertEqual(html.count(A.NOTICE), 2)  # the bar and the ticket box
        block = re.search(r"// trial-actions begin.*?// trial-actions end", html, re.S)[0]
        cats = re.findall(r'\["(\w+)", \{ "zh": "[^"]+", "en": "[^"]+" \}\]', re.search(r"FEEDBACK_CATEGORIES = (\[.*?\]\]);", block, re.S)[1])
        self.assertEqual(tuple(cats), A.CATEGORIES)
        tcat = re.findall(r'\["(\w+)", \{ "zh": "[^"]+", "en": "[^"]+" \}\]', re.search(r"TICKET_CATEGORIES = (\[.*?\]\]);", block, re.S)[1])
        self.assertEqual(tuple(tcat), tickets.CATEGORIES)
        self.assertNotIn("cited_wrong", block)
        self.assertNotIn("style=", block)  # CSP: no inline style attributes

    def test_page_script_parses(self):
        if shutil.which("node") is None:
            self.skipTest("node is not installed")
        html = (REPO / "demo" / "static" / "index.html").read_text("utf-8")
        js = re.search(r"<script>(.*?)</script>", html, re.S)[1]
        p = subprocess.run(["node", "--check", "--input-type=commonjs", "-"], input=js, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr[-800:])


if __name__ == "__main__":
    unittest.main()
