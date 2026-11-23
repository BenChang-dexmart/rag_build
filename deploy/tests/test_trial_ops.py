"""Cloud-Trial-1 CT-10' and CT-6' (Fable 11-23): trial-report numbers, unanswered list, up time, set-password,
make_accounts.sh. Synthetic records written straight to a temporary log; no engine."""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import stat
import subprocess
import sys
import unittest

from fastapi.testclient import TestClient

from deploy import ops
from deploy.auth import Auth, AuthError
from deploy.config import REPO, TZ, iso
from deploy.tests import helpers as H

DAY = dt.date(2026, 12, 1)  # a Tuesday


def t(day: dt.date, h: int, m: int = 0) -> dt.datetime:
    return dt.datetime.combine(day, dt.time(h, m), TZ)


class TrialReport(unittest.TestCase):
    def setUp(self):
        self.cfg, self.d = H.tmp_cfg()
        self.clock = H.Clock(t(DAY, 9))
        self.st = H.store(self.cfg, self.clock)
        self.texts = []

    def tearDown(self):
        self.st.close()
        H.cleanup(self.d)

    def req(self, i, user, day, status="ok", outcome="answer", nxt="fact", ms=1000.0, err=None):
        q = f"合成題目第{i:02d}號甲乙丙丁戊己庚"
        self.texts.append(q)
        rid = f"r{i:02d}-{day}"
        self.clock.set(t(day, 10, i % 60))
        self.st.append({"kind": "request", "request_id": rid, "user": {"username": user, "display_name": "D " + user},
                        "ts_start": iso(t(day, 10, i % 60)), "status": status, "error_class": err,
                        "outcome": outcome if status == "ok" else (err or status), "question": q,
                        "flow": {"next": nxt, "reason": "r"} if status == "ok" else None,
                        "claims": [{"doc_id": "syn-doc"}], "latency_ms": {"total_ms": ms}})
        return rid

    def the20(self):
        """CT-10 example: 20 questions, 4 users; 19 reached the engine (answer 15, 2 handed off; abstain 2; clarify 1;
        business 1); error_internal 1."""
        users = ["a", "b", "c", "d"]
        rids = []
        for i in range(20):
            u = users[i % 4]
            if i < 13:
                rids.append(self.req(i, u, DAY))
            elif i < 15:
                rids.append(self.req(i, u, DAY, nxt="handoff"))
            elif i < 17:
                rids.append(self.req(i, u, DAY, outcome="abstain"))
            elif i == 17:
                rids.append(self.req(i, u, DAY, outcome="clarify"))
            elif i == 18:
                rids.append(self.req(i, u, DAY, outcome="business"))
            else:
                rids.append(self.req(i, u, DAY, status="error", err="error_internal"))
        self.req(99, "a", DAY, status="rejected_input")  # not a question
        return rids

    def test_ct10_numbers_of_the_20_question_example(self):
        rids = self.the20()
        fb = "合成意見文字子丑寅卯辰巳午未"
        self.texts.append(fb)
        for rid, r in ((rids[0], "down"), (rids[0], "up"), (rids[1], "down"), (rids[2], "up")):  # last rating counts
            self.st.append({"kind": "feedback", "request_id": rid, "user": {"username": "a"}, "rating": r,
                            "category": "wrong_fact" if r == "down" else None, "correction_text": fb, "ts": iso(t(DAY, 11))})
        self.st.append({"kind": "ticket_created", "request_id": rids[15], "user": {"username": "d"}, "actor": "d",
                        "category": "engineering", "ticket_note": None, "ts": iso(t(DAY, 11))})
        self.st.append({"kind": "ticket_answered", "request_id": rids[15], "user": {"username": "d"}, "actor": "rd1",
                        "ticket_answer": "x", "ts": iso(t(DAY, 14))})
        roster = self.d / "roster.csv"
        roster.write_text("username,display_name,role\na,A,\nb,B,\nc,C,\nd,D,\ne,E,\n", encoding="utf-8")
        out, rep = ops.trial_report(self.cfg, DAY.isoformat(), DAY.isoformat(), roster, now=t(DAY, 23))
        b = rep["total"]
        self.assertEqual((b["questions"], b["users"], b["per_user"], b["roster_never"]), (20, 4, 5.0, 1))
        self.assertEqual((b["engine_answer_rate"], b["user_answer_rate"]), (round(15 / 19, 4), 0.75))
        self.assertEqual(b["outcomes"], {"answer": 15, "clarify": 1, "abstain": 2, "business": 1, "answer_handoff": 2})
        self.assertEqual(b["errors"], {"error_internal": 1})
        self.assertEqual((b["feedback_up"], b["feedback_down"], b["down_share"], b["down_categories"]),
                         (2, 1, round(1 / 3, 4), {"wrong_fact": 1}))
        self.assertEqual((b["tickets_created"], b["tickets_answered"], b["ticket_reply_median_h"]), (1, 1, 3.0))
        self.assertEqual(b["latency_ms"]["handoff"]["n"], 2)
        self.assertEqual(oct(stat.S_IMODE(os.stat(out).st_mode)), "0o600")
        # no 8-character piece of a question or a comment in either report file
        windows = {x[i:i + 8] for x in self.texts for i in range(len(x) - 7)}
        for p in (out, self.cfg.reports / "trial-report.json"):
            data = p.read_text("utf-8")
            self.assertFalse([w for w in windows if w in data], p.name)
        # unanswered: abstain 2, clarify 1, handed off 2, error 1 -> 6 rows, with the question text, 0600
        u = ops.unanswered(self.cfg, DAY.isoformat())
        rows = u.read_text("utf-8").splitlines()
        self.assertEqual(len(rows), 7)
        self.assertIn(self.texts[16], u.read_text("utf-8"))
        self.assertEqual(oct(stat.S_IMODE(os.stat(u).st_mode)), "0o600")

    def test_unanswered_quotes_formula_cells(self):
        self.st.append({"kind": "request", "request_id": "f1", "user": {"username": "a"}, "ts_start": iso(t(DAY, 10)),
                        "status": "ok", "outcome": "abstain", "question": '=HYPERLINK("http://x","y")', "flow": None})
        data = ops.unanswered(self.cfg, DAY.isoformat()).read_text("utf-8")
        self.assertIn("'=HYPERLINK", data)

    def test_ct10_returning_users_and_weeks(self):
        # 4 users; a and b ask on 2 days of the week, c and d on one; a also on a third day of the next week
        mon = DAY - dt.timedelta(days=1)
        for i, (u, d) in enumerate([("a", mon), ("a", DAY), ("b", mon), ("b", DAY), ("c", DAY), ("d", mon),
                                    ("a", mon + dt.timedelta(days=7))]):
            self.req(i, u, d)
        _, rep = ops.trial_report(self.cfg, mon.isoformat(), (mon + dt.timedelta(days=7)).isoformat(), now=t(DAY, 23))
        weeks = list(rep["weeks"].values())
        self.assertEqual((weeks[0]["users"], weeks[0]["returning_users"]), (4, 2))
        self.assertEqual(rep["total"]["returning_users"], 1)  # >= 3 days over the trial: only a
        self.assertEqual(len(rep["days"]), 8)

    def test_ct10_uptime_hours_and_cost(self):
        up = self.cfg.run / ops.UPTIME
        self.cfg.run.mkdir(parents=True, exist_ok=True)
        lines = [("boot", t(DAY, 8)), ("web_ready", t(DAY, 8, 5)), ("shutdown", t(DAY, 18)),  # 10 h
                 ("boot", t(DAY, 22)), ("shutdown", t(DAY + dt.timedelta(days=1), 1))]  # 2 h + 1 h across midnight
        up.write_text("".join(json.dumps({"event": e, "ts": iso(x)}) + "\n" for e, x in lines) + '{"event": "bo', "utf-8")
        nxt = (DAY + dt.timedelta(days=1)).isoformat()
        _, rep = ops.trial_report(self.cfg, DAY.isoformat(), nxt, now=t(DAY, 23), price_h=2.0, ebs_month=36.5)
        self.assertEqual((rep["days"][DAY.isoformat()]["uptime_h"], rep["days"][nxt]["uptime_h"]), (12.0, 1.0))
        self.assertEqual(rep["boot_to_ready_s"], [300.0])
        self.assertEqual(rep["total"]["cost_usd"], round(13 * 2.0 + 36.5 * 2 * 12 / 365, 2))

    def test_ct10_boot_without_shutdown_and_the_running_boot(self):
        self.cfg.run.mkdir(parents=True, exist_ok=True)
        ops.uptime_append(self.cfg, "boot", t(DAY, 8))
        ops.uptime_append(self.cfg, "web_ready", t(DAY, 9))  # then power loss: no shutdown line
        ops.uptime_append(self.cfg, "boot", t(DAY, 12))  # still running at report time
        iv, ready, unclosed = ops.uptime_intervals(self.cfg, t(DAY, 15))
        self.assertEqual([(b - a).total_seconds() / 3600 for a, b in iv], [1.0, 3.0])
        self.assertEqual((ready, unclosed), ([3600.0], 1))

    def test_uptime_shell_script(self):
        env = dict(os.environ, DEXRAG_STATE=str(self.cfg.state))
        for e in ("boot", "shutdown"):
            subprocess.run(["sh", str(REPO / "deploy" / "install" / "dexrag-uptime"), e], env=env, check=True)
        ev = [json.loads(x) for x in (self.cfg.run / ops.UPTIME).read_text().splitlines()]
        self.assertEqual([x["event"] for x in ev], ["boot", "shutdown"])
        iv, _, _ = ops.uptime_intervals(self.cfg, t(DAY, 9))
        self.assertEqual(len(iv), 1)

    def test_cli_needs_a_start_date(self):
        env = {k: v for k, v in os.environ.items() if k != "DEXRAG_TRIAL_START"} | {"DEXRAG_STATE": str(self.cfg.state)}
        p = subprocess.run([sys.executable, "-m", "deploy.ops", "trial-report"], cwd=str(REPO), env=env, capture_output=True, text=True)
        self.assertEqual(p.returncode, 2, p.stderr[-300:])


class Accounts(unittest.TestCase):
    def setUp(self):
        self.cfg, self.d = H.tmp_cfg()
        self.auth = Auth(self.cfg)

    def tearDown(self):
        H.cleanup(self.d)

    def test_ct6_set_password_unlocks_and_replaces_the_old_one(self):
        from deploy import app as A
        self.auth.add_user("u0", "old-password-123", "U0")
        u = self.auth.users()
        u["u0"]["locked_until"] = 10 ** 12
        self.auth._save_users(u)
        rec = self.auth.set_password("u0", "new-password-456", "admin1")
        self.assertEqual((rec["kind"], rec["target"]), ("user_password_reset", "u0"))
        with self.assertRaises(AuthError):
            self.auth.set_password("u0", "short", "admin1")
        with self.assertRaises(AuthError):
            self.auth.set_password("nobody", "new-password-456", "admin1")
        st = H.store(self.cfg)
        try:
            app = A.create_app(self.cfg, H.stub_release(self.cfg), store=st, auth=self.auth, workers={})
            c = TestClient(app, base_url="https://testserver")
            H.login(c, "u0", "new-password-456")
            with self.assertRaises(Exception):
                H.login(TestClient(app, base_url="https://testserver"), "u0", "old-password-123")
        finally:
            st.close()
        self.assertEqual(A.logstore.verify_audit(self.cfg, []), [])

    def test_ct6_make_accounts_from_a_roster(self):
        if shutil.which("openssl") is None:
            self.skipTest("openssl is not installed")
        roster = self.d / "roster.csv"
        roster.write_text("username,display_name,role\r\nu1,甲,\r\nu2,乙,rd\r\nu3,丙,staff\r\n", encoding="utf-8")
        env = dict(os.environ, DEXRAG_STATE=str(self.cfg.state), PY=sys.executable, APP=str(REPO))
        sh = str(REPO / "cloudtrial" / "make_accounts.sh")
        out = self.d / "pw.txt"
        p = subprocess.run(["bash", sh, str(roster), str(out)], env=env, capture_output=True, text=True, timeout=300)
        self.assertEqual(p.returncode, 0, p.stderr[-500:])
        self.assertEqual(oct(stat.S_IMODE(os.stat(out).st_mode)), "0o600")
        pw = dict(x.split(",") for x in out.read_text().splitlines())
        self.assertEqual(sorted(pw), ["u1", "u2", "u3"])
        self.assertEqual(self.auth.user("u2")["role"], "rd")
        self.assertEqual(self.auth.user("u1")["display_name"], "甲")
        # again with one new row: the three existing rows fail, the new one is created
        roster.write_text("username,display_name,role\nu1,甲,\nu4,丁,\n", encoding="utf-8")
        out2 = self.d / "pw2.txt"
        p = subprocess.run(["bash", sh, str(roster), str(out2)], env=env, capture_output=True, text=True, timeout=300)
        self.assertEqual(p.returncode, 1)
        self.assertEqual([x.split(",")[0] for x in out2.read_text().splitlines()], ["u4"])
        self.assertIn("user exists", p.stderr)


if __name__ == "__main__":
    unittest.main()
