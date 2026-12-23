"""Deploy-1 web process: 33(a) log completeness over >= 500 scripted requests, 30(e), 30(h), 30(i), 32(e), item 8, 10,
18, 20 checks. Stub worker pipelines over a real Unix socket; synthetic users and questions."""
from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import json
import subprocess
import sys
import unittest

from fastapi.testclient import TestClient

from deploy import app as A
from deploy import logstore
from deploy.auth import COOKIE, Auth
from deploy.config import REPO, TZ, Config, check_state_root, StateRootRefused
from deploy.tests import helpers as H

CHAIN = {"kind", "seq", "prev_sha256", "sha256", "nonce"}


class AppBase(unittest.TestCase):
    queue_depth = 8
    slow = 0.3

    def setUp(self):
        self.cfg, self.d = H.tmp_cfg(rate_per_min=10 ** 6, rate_per_day=10 ** 6)
        self.clock = H.Clock()
        self.pipe = H.StubPipeline(self.slow)
        self.w = H.start_worker(self.cfg, "L3", lambda: self.pipe, self.queue_depth)
        self.auth = Auth(self.cfg, clock=lambda: self.clock().timestamp())
        self.pw = H.users(self.auth, [(f"u{i}", "staff", "L3") for i in range(12)] + [("adm", "admin", "L3"), ("adm2", "admin", "L3")])
        self.store = H.store(self.cfg, self.clock)
        self.app = A.create_app(self.cfg, H.stub_release(self.cfg), clock=self.clock, store=self.store, auth=self.auth)

    def tearDown(self):
        self.w.stop()
        self.store.close()
        H.cleanup(self.d)

    def client(self, user="u0"):
        c = TestClient(self.app, base_url="https://testserver")
        csrf = H.login(c, user, self.pw[user])
        c.headers["x-csrf-token"] = csrf
        return c

    def records(self):
        out = []
        for sg in logstore.segments(self.cfg.logs):
            out += logstore.read_records(sg.path)[0]
        return out


class TestLogCompleteness(AppBase):
    queue_depth = 1
    slow = 0.6

    def test_33a_500_scripted_requests_one_outcome_each_schema(self):
        clients = {f"u{i}": self.client(f"u{i}") for i in range(12)}
        sent = []
        long_q = "長" * 1001

        def ask(user, q):
            r = clients[user].post("/api/ask", json={"question": q})
            return r.status_code, r.json()
        # sequential mix: ok / rejected_input / error / refused_guard
        kinds = ["ok"] * 300 + ["long"] * 60 + ["err"] * 40 + ["guard"] * 40
        for i, k in enumerate(kinds):
            q = {"ok": f"synthetic ok question {i}", "long": long_q, "err": f"FORCE_ERROR {i}", "guard": f"FORCE_GUARD {i}"}[k]
            sent.append(ask(f"u{i % 12}", q))
        # rejected_busy: concurrent slow requests against a queue of depth 1
        with cf.ThreadPoolExecutor(12) as ex:
            for _ in range(4):
                sent += list(ex.map(lambda u: ask(u, f"SLOW synthetic {u}"), list(clients)))
        # outside_hours
        self.clock.set(dt.datetime(2026, 10, 29, 8, 30, tzinfo=TZ))  # before the window opens (sessions stay valid)
        for i in range(40):
            sent.append(ask(f"u{i % 12}", f"synthetic late question {i}"))
        self.clock.set(dt.datetime(2026, 10, 29, 10, 0, tzinfo=TZ))
        # feedback on own requests (and a refused attempt on someone else's)
        fb_ok, fb_foreign = 0, 0
        for i, (code, body) in enumerate(sent[:60]):
            if body.get("status") == "ok":
                owner = f"u{i % 12}"
                r = clients[owner].post("/api/feedback", json={"request_id": body["request_id"], "rating": "up" if i % 2 else "down"})
                self.assertEqual(r.status_code, 200)
                fb_ok += 1
                other = f"u{(i + 1) % 12}"
                self.assertEqual(clients[other].post("/api/feedback", json={"request_id": body["request_id"], "rating": "up"}).status_code, 404)
                fb_foreign += 1
        recs = self.records()
        fbs = [x for x in recs if x.get("kind") == "feedback"]
        self.assertEqual(len(fbs), fb_ok, "one feedback record per accepted rating; refused ones write nothing")
        own = {x["request_id"]: x["user"]["username"] for x in recs if x.get("kind") == "request"}
        self.assertTrue(all(own[f["request_id"]] == f["user"]["username"] for f in fbs))
        req = [x for x in recs if x.get("kind") == "request"]
        starts = [x for x in recs if x.get("kind") == "request_start"]
        st = {}
        for x in req:
            st[x["status"]] = st.get(x["status"], 0) + 1
        self.assertGreaterEqual(len(sent), 500)
        self.assertEqual(len({x["request_id"] for x in req}), len(sent), "attempts = distinct request ids")
        self.assertEqual(len(req), len(sent), "exactly one outcome per request id")
        for s in ("ok", "rejected_input", "rejected_busy", "error", "refused_guard", "outside_hours"):
            self.assertGreater(st.get(s, 0), 0, s)
        start_ids = [x["request_id"] for x in starts]
        self.assertEqual(len(start_ids), len(set(start_ids)))
        for x in req:
            if x["status"] == "outside_hours":
                self.assertEqual(set(x) - CHAIN, set(A.MINIMAL_FIELDS), "minimal record")
                self.assertNotIn("question", x)
                self.assertNotIn(x["request_id"], start_ids)
            else:
                self.assertEqual(set(x) - CHAIN, set(A.REQUEST_FIELDS), "every item 17 field")
                self.assertIn(x["request_id"], start_ids)
        self.assertEqual(len(starts), len(req) - st["outside_hours"])
        self.result = {"n_requests": len(sent), "statuses": st, "feedback_records": fb_ok, "foreign_feedback_refused": fb_foreign}
        self.assertTrue(logstore.verify(self.cfg)["ok"])


class TestApp(AppBase):
    def test_30e_systemexit_at_boundary_one_record_web_stays_ready(self):
        c = self.client()
        r = c.post("/api/ask", json={"question": "FORCE_GUARD once"})
        self.assertEqual(r.json()["status"], "refused_guard")
        req = [x for x in self.records() if x.get("kind") == "request"]
        self.assertEqual([x["status"] for x in req], ["refused_guard"])
        self.assertEqual(c.get("/readyz").status_code, 200)
        self.assertEqual(c.post("/api/ask", json={"question": "synthetic after"}).json()["status"], "ok")
        r = c.post("/api/ask", json={"question": "FORCE_ERROR once"})
        self.assertEqual(r.json()["status"], "error")
        self.assertNotIn("forced", r.text)  # no exception text to the user
        self.assertEqual(c.get("/readyz").status_code, 200)

    def test_30h_input_limits_255_vs_256_tokens_and_1001_chars(self):
        c = self.client()
        chk = self.app.state.store and A.inputs.Checker(self.cfg.hf_cache)
        q = "x"
        while chk.rr_tokens(q + " x") < 256:
            q += " x"
        self.assertEqual(chk.rr_tokens(q), 255)
        q256 = q + " x"
        self.assertEqual(chk.rr_tokens(q256), 256)
        before = self.pipe.calls
        self.assertEqual(c.post("/api/ask", json={"question": q}).json()["status"], "ok")
        self.assertEqual(self.pipe.calls, before + 1)
        r = c.post("/api/ask", json={"question": q256})
        self.assertEqual((r.status_code, r.json()["status"], r.json()["message"]), (413, "rejected_input", "問題太長，請縮短"))
        self.assertEqual(self.pipe.calls, before + 1, "rejected before the worker")
        r = c.post("/api/ask", json={"question": "a" * 1001})
        self.assertEqual((r.status_code, r.json()["status"]), (413, "rejected_input"))
        rec = [x for x in self.records() if x.get("kind") == "request" and x["status"] == "rejected_input"]
        self.assertEqual([x["error_class"] for x in rec], ["rr_tokens", "chars"])
        for blank in ("\u200b", " \u200b\u2060 ", "\ufeff\u3000"):  # Cf / whitespace only -> empty (decision 16)
            r = c.post("/api/ask", json={"question": blank})
            self.assertEqual((r.status_code, r.json()["status"]), (400, "rejected_input"), repr(blank))
        self.assertEqual(self.pipe.calls, before + 1, "never reaches the worker")

    def test_32e_forged_level_fields_and_session_fixation_rejected(self):
        c = self.client()
        r = c.post("/api/ask", json={"question": "synthetic", "level": "L4", "user_level": "L4", "role": "admin"},
                   headers={"X-User-Level": "L4", "X-Level": "L4"})
        self.assertEqual(r.json()["status"], "ok")
        rec = [x for x in self.records() if x.get("kind") == "request"][-1]
        self.assertEqual((rec["user_level"], rec["role"]), ("L3", "staff"))
        # session fixation: a cookie planted before login is never adopted
        import re
        c2 = TestClient(self.app, base_url="https://testserver")
        c2.cookies.set(COOKIE, "planted.0000", domain="testserver.local")
        pre = re.search(r'name="csrf" value="([^"]+)"', c2.get("/login").text)[1]
        r = c2.post("/login", content=f"csrf={pre}&username=u1&password={self.pw['u1']}",
                    headers={"content-type": "application/x-www-form-urlencoded"}, follow_redirects=False)
        new = r.headers["set-cookie"].split(";")[0].split("=", 1)[1]
        self.assertNotEqual(new, "planted.0000")
        c3 = TestClient(self.app, base_url="https://testserver")
        c3.cookies.set(COOKIE, "planted.0000")
        self.assertEqual(c3.get("/api/session").status_code, 401)
        # a forged signature on a real session id is refused
        sid = new.rsplit(".", 1)[0]
        c3.cookies.set(COOKIE, sid + ".deadbeef")
        self.assertEqual(c3.get("/api/session").status_code, 401)

    def test_login_page_says_what_happened(self):
        """A wrong password, an unknown account and a lock read the same; a session that ended is named; a logout is not."""
        import re
        c = TestClient(self.app, base_url="https://testserver")

        def post(user, pw="wrong", csrf=None):
            csrf = csrf or re.search(r'name="csrf" value="([^"]+)"', c.get("/login").text)[1]
            return c.post("/login", data={"csrf": csrf, "username": user, "password": pw}, follow_redirects=False)

        def alert(html):
            m = re.search(r'id="login-alert"[^>]*>([^<]*)<', html)
            return m and m[1]
        r = c.get("/login")
        self.assertIsNone(alert(r.text))
        nonce = re.search(r"script-src 'nonce-([^']+)'", r.headers["content-security-policy"])[1]
        self.assertEqual(re.findall(r'<(?:style|script)( nonce="[^"]*")?>', r.text), [f' nonce="{nonce}"'] * 2)
        self.assertNotIn('style="', r.text)
        said = [post(u) for u in ["u12"] * 6 + ["nobody", '"><script>x']]
        self.assertEqual({(x.status_code, alert(x.text)) for x in said}, {(401, A.LOGIN_FAILED)})
        self.assertNotIn("<script>x", said[-1].text)
        r = post("u1", self.pw["u1"], csrf="old")  # a login page left open
        self.assertEqual((r.status_code, alert(r.text)), (403, "登入已逾時，請重新登入。"))
        csrf = H.login(c, "u1", self.pw["u1"])
        self.clock.advance(hours=9)
        self.assertEqual(c.get("/", follow_redirects=False).headers["location"], "/login")
        self.assertEqual(alert(c.get("/login").text), "登入已逾時，請重新登入。")
        csrf = H.login(c, "u1", self.pw["u1"])
        self.assertIsNone(alert(c.post("/logout", data={"csrf": csrf}).text))

    def test_login_page_sends_a_logged_in_person_to_the_desk(self):
        """The browser's Back leads to /login: it looked like a logout."""
        c = TestClient(self.app, base_url="https://testserver")
        csrf = H.login(c, "u6", self.pw["u6"])
        r = c.get("/login", follow_redirects=False)
        self.assertEqual((r.status_code, r.headers.get("location"), "set-cookie" in r.headers), (303, "/", False))
        self.assertEqual(c.get("/api/session").status_code, 200)
        c.post("/logout", data={"csrf": csrf})
        self.assertEqual(c.get("/login", follow_redirects=False).status_code, 200)
        H.login(c, "u7", self.pw["u7"])
        self.assertEqual(c.get("/api/session").json()["username"], "u7")

    def test_10_lockout_csrf_logout_idle_expiry(self):
        c = TestClient(self.app, base_url="https://testserver")
        import re
        for i in range(5):
            pre = re.search(r'name="csrf" value="([^"]+)"', c.get("/login").text)[1]
            r = c.post("/login", content=f"csrf={pre}&username=u2&password=wrong-password-x",
                       headers={"content-type": "application/x-www-form-urlencoded"}, follow_redirects=False)
            self.assertEqual(r.status_code, 401)
        pre = re.search(r'name="csrf" value="([^"]+)"', c.get("/login").text)[1]
        r = c.post("/login", content=f"csrf={pre}&username=u2&password={self.pw['u2']}",
                   headers={"content-type": "application/x-www-form-urlencoded"}, follow_redirects=False)
        self.assertEqual(r.status_code, 401, "locked for 15 min")
        self.clock.advance(minutes=16)
        H.login(c, "u2", self.pw["u2"])
        # login CSRF
        r = TestClient(self.app, base_url="https://testserver").post(
            "/login", content=f"csrf=x&username=u3&password={self.pw['u3']}",
            headers={"content-type": "application/x-www-form-urlencoded"}, follow_redirects=False)
        self.assertEqual(r.status_code, 403)
        # POST without CSRF
        c4 = self.client("u4")
        self.assertEqual(c4.post("/api/ask", json={"question": "q"}, headers={"x-csrf-token": "bad"}).status_code, 403)
        tok = c4.headers.pop("x-csrf-token")
        n0 = len(self.records())
        self.assertEqual(c4.post("/api/ask", json={"question": "q"}).status_code, 403, "absent token refused (no fail-open)")
        self.assertEqual(c4.post("/api/feedback", json={"request_id": "x", "rating": "up"}).status_code, 403)
        for path in ("/ask", "/feedback", "/logout"):
            r = c4.post(path, content="question=q", headers={"content-type": "application/x-www-form-urlencoded"},
                        follow_redirects=False)
            self.assertEqual(r.status_code, 403, path)
        self.assertEqual(len(self.records()), n0, "a refused CSRF writes no request record")
        c4.headers["x-csrf-token"] = tok
        # cookie flags
        c5 = TestClient(self.app, base_url="https://testserver")
        r = c5.get("/login")
        pre = re.search(r'name="csrf" value="([^"]+)"', r.text)[1]
        r = c5.post("/login", content=f"csrf={pre}&username=u5&password={self.pw['u5']}",
                    headers={"content-type": "application/x-www-form-urlencoded"}, follow_redirects=False)
        sc = r.headers["set-cookie"].lower()
        for flag in ("httponly", "secure", "samesite=strict"):
            self.assertIn(flag, sc)
        # logout invalidates
        old = c4.cookies.get(COOKIE)
        r = c4.post("/logout", content=f"csrf={c4.headers['x-csrf-token']}",
                    headers={"content-type": "application/x-www-form-urlencoded"}, follow_redirects=False)
        self.assertEqual(r.status_code, 303)
        c6 = TestClient(self.app, base_url="https://testserver")
        c6.cookies.set(COOKIE, old)
        self.assertEqual(c6.get("/api/session").status_code, 401)
        # idle 8 h
        c7 = self.client("u6")
        self.clock.advance(hours=8, minutes=1)
        self.assertEqual(c7.get("/api/session").status_code, 401)
        # short password refused
        with self.assertRaises(Exception):
            self.auth.add_user("short", "elevenchars", "S")
        ev = [x["event"] for x in self.records() if x.get("kind") == "auth"]
        self.assertIn("locked", ev)
        self.assertIn("logout", ev)

    def test_18_feedback_own_requests_only_and_errata_candidate(self):
        a, b = self.client("u7"), self.client("u8")
        rid = a.post("/api/ask", json={"question": "synthetic fb"}).json()["request_id"]
        self.assertEqual(b.post("/api/feedback", json={"request_id": rid, "rating": "down"}).status_code, 404)
        r = a.post("/api/feedback", json={"request_id": rid, "rating": "down", "category": "wrong_fact",
                                          "correction_text": "synthetic correction"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(a.post("/api/feedback", json={"request_id": rid, "rating": "up", "correction_text": "x" * 2001}).status_code, 413)
        hist = a.get("/api/history").json()["items"]
        self.assertEqual([(h["request_id"], h["rating"]) for h in hist], [(rid, "down")])
        self.assertEqual(b.get("/api/history").json()["items"], [])
        err = [json.loads(x) for x in (self.cfg.state / "errata_candidates.jsonl").read_text().splitlines()]
        self.assertEqual([(e["request_id"], e["category"], e["status"]) for e in err], [(rid, "wrong_fact", "candidate")])
        self.assertNotIn("synthetic correction", (self.cfg.state / "errata_candidates.jsonl").read_text())

    def test_10_body_cap_and_cited_wrong_limited_to_own_evidence(self):
        c = self.client("u9")
        n0 = len(self.records())
        r = c.post("/api/ask", content=json.dumps({"question": "長" * 20000}).encode(), headers={"content-type": "application/json"})
        self.assertEqual(r.status_code, 413)
        self.assertEqual(len(self.records()), n0, "an oversized body is refused before parsing; nothing stored")
        r = c.post("/api/ask", json={"question": "長" * 1500})
        self.assertEqual(r.status_code, 413)
        last = [x for x in self.records() if x.get("kind") == "request"][-1]
        self.assertEqual((len(last["question"]), last["question_truncated"]), (1000, True), "rejected text stored truncated")
        body = c.post("/api/ask", json={"question": "synthetic cited"}).json()
        rid = body["request_id"]
        own_ids = [e["citation"] for e in body["evidence"]]
        self.assertEqual(c.post("/api/feedback", json={"request_id": rid, "rating": "down", "cited_wrong": ["not-a-hit"]}).status_code, 400)
        self.assertEqual(c.post("/api/feedback", json={"request_id": rid, "rating": "down", "cited_wrong": own_ids[:1]}).status_code, 200)

    def test_6_rate_limit_20_per_minute_300_per_day(self):
        lim = A.RateLimiter(20, 300, clock=lambda: self.clock().timestamp())
        self.assertEqual(sum(lim.allow("x") for _ in range(25)), 20)
        self.clock.advance(seconds=61)
        self.assertTrue(lim.allow("x"))
        for _ in range(20):
            self.clock.advance(seconds=61)
            for _ in range(20):
                lim.allow("x")
        self.assertEqual(len(lim.hits["x"]), 300)
        self.clock.advance(seconds=61)
        self.assertFalse(lim.allow("x"), "300 per day")
        self.cfg.rate_per_min = 20
        app = A.create_app(self.cfg, H.stub_release(self.cfg), clock=self.clock, store=self.store, auth=self.auth)
        c = TestClient(app, base_url="https://testserver")
        c.headers["x-csrf-token"] = H.login(c, "u11", self.pw["u11"])
        codes = [c.post("/api/ask", json={"question": f"synthetic {i}"}).status_code for i in range(21)]
        self.assertEqual(codes.count(200), 20)
        self.assertEqual(codes[-1], 429)
        rec = [x for x in self.records() if x.get("kind") == "request"][-1]
        self.assertEqual((rec["status"], rec["error_class"]), ("rejected_rate", "RateLimit"))

    def test_20_pii_flag_and_notice(self):
        c = self.client()
        c.post("/api/ask", json={"question": "synthetic contact test@example.com"})
        c.post("/api/ask", json={"question": "synthetic no pii 0x6041"})
        rec = [x for x in self.records() if x.get("kind") == "request"]
        self.assertEqual([x["pii_flag"] for x in rec], [True, False])
        self.assertIn(A.NOTICE, c.get("/").text)

    def test_8_headers_and_rendering_safety(self):
        c = self.client()
        r = c.get("/")
        h = r.headers
        self.assertIn("default-src 'self'", h["content-security-policy"])
        self.assertIn("frame-ancestors 'none'", h["content-security-policy"])
        self.assertIn("nonce-", h["content-security-policy"])
        self.assertEqual(h["x-content-type-options"], "nosniff")
        self.assertEqual(h["referrer-policy"], "no-referrer")
        nonce = h["content-security-policy"].split("nonce-")[1].split("'")[0]
        self.assertIn(f'nonce="{nonce}"', r.text)
        out = str(A.render_text("<script>alert(1)</script>\n| a | <b>x</b> |\n|---|---|\n| 1 | 2 |"))
        self.assertNotIn("<script>", out)
        self.assertNotIn("<b>", out)
        self.assertIn("<table><tr><td>a</td><td>&lt;b&gt;x&lt;/b&gt;</td></tr><tr><td>1</td><td>2</td></tr></table>", out)
        r = c.post("/ask", content=f"csrf={c.headers['x-csrf-token']}&question=%3Cscript%3Ex%3C%2Fscript%3E",
                   headers={"content-type": "application/x-www-form-urlencoded"})
        self.assertNotIn("<script>x</script>", r.text)
        self.assertIn("搜尋模式：只列出文件段落，不產生答案；請核對原文", r.text)

    def test_25_admin_metrics_and_roles(self):
        c, a = self.client("u9"), self.client("adm")
        c.post("/api/ask", json={"question": "synthetic m"})
        self.assertEqual(c.get("/api/admin/metrics").status_code, 403)
        m = a.get("/api/admin/metrics").json()
        self.assertEqual(m["count"], 1)
        self.assertTrue(m["chain_ok"])
        self.assertIn("total_ms", m["latency_ms"])
        self.assertEqual(c.get("/rd").status_code, 403)

    def test_15_level_change_needs_second_admin_and_is_chained(self):
        with self.assertRaises(Exception):
            self.auth.set_level("u10", "L2", "adm", "adm", "test")
        with self.assertRaises(Exception):
            self.auth.set_level("u10", "L2", "adm", "u1", "test")
        rec = self.auth.set_level("u10", "L2", "adm", "adm2", "synthetic reason")
        self.assertEqual((rec["old_level"], rec["new_level"], rec["confirmed_by"]), ("L3", "L2", "adm2"))
        recs, ok = logstore.read_records(self.cfg.state / "audit_tiers.jsonl")
        self.assertTrue(ok and logstore.chain_ok(recs))
        self.assertTrue(any(h["kind"] == "audit_tiers" for h in logstore.read_handoff(self.cfg.handoff)))
        self.assertEqual(self.auth.user("u10")["level"], "L2", "takes effect at the next request")


class TestStateRoot(unittest.TestCase):
    def test_30i_state_root_inside_git_refused(self):
        with self.assertRaises(StateRootRefused):
            check_state_root(REPO / "deploy-state")
        with self.assertRaises(StateRootRefused):
            Config(state=REPO / "deploy" / "x.dexrag-state").ensure()
        with self.assertRaises(SystemExit):
            A.create_app(Config(state=REPO.parent / "dexrag-state-test"), H.stub_release(Config()))
        self.assertFalse((REPO / "deploy-state").exists())
        p = subprocess.run([sys.executable, "-m", "deploy.app"], cwd=str(REPO), capture_output=True, text=True,
                           env={"DEXRAG_STATE": str(REPO / "deploy-state"), "PATH": "/usr/bin"}, timeout=120)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("inside the git work tree", p.stderr)
        p = subprocess.run([sys.executable, "-m", "deploy.worker"], cwd=str(REPO), capture_output=True, text=True,
                           env={"DEXRAG_STATE": str(REPO / "deploy-state"), "PATH": "/usr/bin"}, timeout=120)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("inside the git work tree", p.stderr)

    def test_2_web_process_imports_no_torch_or_openvino(self):
        code = ("import sys; from pathlib import Path; from deploy import app, inputs; from deploy.config import Config;"
                "c = inputs.Checker(Config().hf_cache); c.check('CANopen 0x6041 狀態字是什麼？');"
                "print(sorted(m for m in ('torch','openvino','transformers','sentence_transformers') if m in sys.modules))")
        p = subprocess.run([sys.executable, "-c", code], cwd=str(REPO), capture_output=True, text=True, timeout=120)
        self.assertEqual(p.stdout.strip(), "[]", p.stderr[-500:])


if __name__ == "__main__":
    unittest.main()
