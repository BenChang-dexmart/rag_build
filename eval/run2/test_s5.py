"""eval/run2/s5.py on CPU: the S5 phases after install run against the t48 shell with a fake engine (deploy/tests: the
same harness as Prod-1's host phases smoke test), and every S5 item gets one line. No GPU, no root, no network."""
from __future__ import annotations

import json
import os
import signal
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE), str(ROOT)]

from deploy.tests import helpers as H  # noqa: E402
from deploy.tests.test_prod1_job import G, ShellHost  # noqa: E402
from deploy.tests.test_t48 import FakeEngine, fake_resolve  # noqa: E402

import s5  # noqa: E402


class TestDrills(unittest.TestCase):
    def test_run3_recovery_and_timeout_are_independent(self):
        data = {"passed": False,
                "vllm_stop": {"http": 503, "status": "error_llm", "fixed_message": True,
                              "readyz_while_down": 503, "next_request_http": 200, "restart_total_s": 60.5},
                "worker_kill": {"nrestarts": ["0", "1"], "next_request_http": 200, "restart_total_s": 28.1},
                "over_budget": {"codes": [[200, "answer"]] * 3, "next_request_http": 200}}
        with tempfile.TemporaryDirectory() as tmp:
            pub = Path(tmp)
            (pub / "drills").mkdir()

            def results():
                (pub / "drills/result.json").write_text(json.dumps(data))
                return [r["verdict"] for r in s5.verdicts({"phases": {"drills": "complete"}}, pub)
                        if "drills" in r["phases"]]

            self.assertEqual(results(), ["PASS", "FAIL"])
            data["over_budget"]["codes"] = [[504, "error_timeout"]]
            self.assertEqual(results(), ["PASS", "PASS"])
            data["worker_kill"]["next_request_http"] = 503
            self.assertEqual(results(), ["FAIL", "PASS"])
            data["vllm_stop"]["status"] = "error_internal"
            self.assertEqual(results(), ["FAIL", "FAIL"])

    def test_one_user_is_measured_and_not_judged(self):
        session = object.__new__(s5.S5)
        session.single_min = 4.0
        step = {k: 0 for k in ("rejected_busy", "error_internal", "mixups", "users_died")} | {"modes": {}, "required_met": True}
        one = step | {"modes": {"auto": {"ok": 20, "p50_s": 9.0, "p95_s": 21.0}}, "required_met": False,
                      "required": {"p95_le_15s_at_1_user": False}}
        with mock.patch.object(session, "loadrun", side_effect=lambda name, *a: one if name == "single_user" else step):
            out = session.p_load()
        self.assertTrue(out["passed"])
        self.assertEqual(out["single_user"], {"p50_s": 9.0, "p95_s": 21.0, "ok": 20, "modes": ["auto"], "p95_le_15s": False})


class RateHost(ShellHost):
    """A switch to the rate release serves an app whose limit is 2 a minute; the switch back serves the session's."""

    def run(self, cmd, input=None, timeout=None, cwd=None, check=True):
        s = " ".join(cmd)
        if "release build" in s and "t48-rate.json" in s:
            self.cmds.append(list(cmd))
            return type("R", (), {"stdout": "rate-rid\n", "returncode": 0})()
        out = super().run(cmd, input, timeout, cwd, check)
        if "deploy.release switch" in s:
            from deploy import app as A
            rel = self.svc.release
            if cmd[-1] == "rate-rid":
                rel = rel | {"config": (rel.get("config") or {}) | {"rate": {"per_min": 2, "per_day": 1000}}}
            self.svc.app = A.create_app(self.svc.cfg, rel, clock=self.svc.clock, store=self.svc.store, auth=self.svc.auth)
        return out


class Installed(s5.S5):
    """preflight and install need the GPU host: the shell stands for the installed service."""

    def p_preflight(self):
        return {"skipped": "CPU test"}

    def p_install(self):
        (self.priv / "release_id").write_text("rid-main")
        return {"release_id": "rid-main"}


class TestS5OnTheShell(unittest.TestCase):
    def run_session(self, minutes: float, host_cls=RateHost):
        users = [(u, "staff", "L3") for u in G.USERS] + [(s5.RD_USER, "rd", "L3")]
        svc = H.T48Service(FakeEngine(), resolve=fake_resolve, accounts=users, depth=8)
        d = H.tmp_cfg()[1]
        self.addCleanup(H.cleanup, d)
        self.addCleanup(svc.close)
        src = d / "src"
        (src / "eval").mkdir(parents=True)
        (src / "eval" / "mvp3_dev.jsonl").write_text("".join(json.dumps({"id": f"d{i}", "question": f"M1 q{i}"}) + "\n"
                                                             for i in range(14)))
        host = host_cls(svc)
        s = Installed(d / "work", host, time.time() + minutes * 60, src, d, d)
        (s.priv / "creds.json").write_text(json.dumps(svc.pw))
        s.conf_path.write_text('{"web_port": 8800}')
        with mock.patch.object(s5, "LOAD", ((1, 0.04), (2, 0.04))), mock.patch.object(G, "OPT", d):
            summary = s.run()
        return s, summary, s5.verdicts(summary, s.pub)

    def test_every_phase_runs_and_every_item_gets_a_line(self):
        s, summary, lines = self.run_session(120)
        self.assertEqual({k: v for k, v in summary["phases"].items() if v != "complete"}, {})
        res = {p: json.loads((s.pub / p / "result.json").read_text()) for p, _ in s5.PLAN}
        for p in ("access", "handoff", "isolation"):
            self.assertTrue(res[p]["passed"], (p, res[p]))
        self.assertEqual(res["handoff"]["asker_sees"], "answered")
        drill = json.loads((s.priv / "t48-drill.json").read_text())  # a modeless ask is auto: that mode gets the 2 s budget
        self.assertEqual(drill["budget_s"]["auto"], 2)
        self.assertEqual((res["rate_rollback"]["codes"], res["rate_rollback"]["back_on_release"]), ([200, 200, 429], "rid-main"))
        self.assertTrue(res["rate_rollback"]["passed"])
        self.assertEqual([x["item"] for x in lines], [x[0] for x in s5.ITEMS])
        by = {x["item"]: x for x in lines}
        for item in ("登入、權限、限流", "稽核紀錄與客戶資料隔離", "版本回滾", "轉人工流程", "併發與穩定性"):
            self.assertEqual(by[item]["verdict"], "PASS", by[item])
        # the shell does not answer 503 when vLLM "stops" (deploy/tests asserts no drill pass either): the drill items
        # follow the drills result, whatever it is
        for item in ("服務重啟與故障恢復（服務層）", "逾時與 LLM 不可用處理"):
            self.assertEqual(by[item]["verdict"], "PASS" if res["drills"]["passed"] else "FAIL", by[item])
        for item in ("GPU OOM", "重開機後恢復"):  # never a silent PASS for what nothing tests
            self.assertEqual(by[item]["verdict"], "UNTESTED", by[item])
            self.assertIn("no check", by[item]["not_covered"])
        public = "".join(p.read_text() for p in s.pub.rglob("*") if p.is_file())
        self.assertNotIn(json.loads((s.priv / "creds.json").read_text())["regress"], public)  # passwords stay private

    def test_phases_without_time_are_cut_and_their_items_untested(self):
        s, summary, lines = self.run_session(3)  # preflight (2) runs; install (12) and everything after it are cut
        self.assertEqual(summary["phases"]["preflight"], "complete")
        self.assertEqual(summary["phases"]["install"], "cut: time")
        self.assertTrue(all(v.startswith("not run") for p, v in summary["phases"].items() if p not in ("preflight", "install")))
        self.assertEqual({x["verdict"] for x in lines}, {"UNTESTED"})

    def test_a_failed_check_is_a_fail_line(self):
        class NoRate(RateHost):
            def run(self, cmd, input=None, timeout=None, cwd=None, check=True):
                s = " ".join(cmd)
                if "deploy.release switch rate-rid" in s:  # the limit never reaches the service
                    self.cmds.append(list(cmd))
                    return type("R", (), {"stdout": "0\n", "returncode": 0})()
                return super().run(cmd, input, timeout, cwd, check)
        _s, _summary, lines = self.run_session(120, NoRate)
        by = {x["item"]: x["verdict"] for x in lines}
        self.assertEqual((by["登入、權限、限流"], by["版本回滾"]), ("FAIL", "PASS"))



class AuthHost(RateHost):
    """`deploy.auth` runs for real against the shell's user store, as `sudo runuser ... python -m deploy.auth` does on
    the host; a non-zero exit is Host.run's RuntimeError."""

    def asd(self, *args, **kw):
        if args[:2] != ("-m", "deploy.auth"):
            return super().asd(*args, **kw)
        import contextlib
        import io
        from deploy import auth
        self.cmds.append(["asd", *args])
        c = self.svc.cfg
        env = {"DEXRAG_STATE": str(c.state), "DEXRAG_HANDOFF": str(c.handoff), "DEXRAG_ANCHOR": str(c.anchor),
               "DEXRAG_EXPORT": str(c.export), "DEXRAG_BACKUP": str(c.backup), "DEXRAG_RELEASES": str(c.releases)}
        out = io.StringIO()
        with mock.patch.dict(os.environ, env), mock.patch.object(sys, "argv", ["deploy.auth", *args[2:]]), \
                mock.patch.object(sys, "stdin", io.StringIO(kw.get("input") or "")), contextlib.redirect_stdout(out):
            try:
                rc = auth.main()
            except Exception:  # noqa: BLE001 - an uncaught AuthError: python exits 1
                rc = 1
        if rc and kw.get("check", True):
            raise RuntimeError(f"command failed ({rc}): sudo runuser")
        return type("R", (), {"stdout": out.getvalue(), "returncode": rc})()


class TestStartOnAPersistedStore(unittest.TestCase):
    """GPU run 2 (docs/briefs/2026-12-16/s5_start_diag.md): the host's user store outlived the work dir, so a fresh
    work dir (no creds.json) met users Prod-1 had made and `deploy.auth add` failed: start RuntimeError."""

    def session(self, accounts):
        svc = H.T48Service(FakeEngine(), resolve=fake_resolve, accounts=accounts, depth=8)
        d = H.tmp_cfg()[1]
        self.addCleanup(H.cleanup, d)
        self.addCleanup(svc.close)
        host = AuthHost(svc)
        s = Installed(d / "work", host, time.time() + 3600, d / "src", d, d)
        s.conf_path.write_text('{"web_port": 8800}')
        self.assertFalse((s.priv / "creds.json").exists())
        return svc, s

    def test_every_user_already_in_the_store(self):
        svc, s = self.session([(u, "staff", "L3") for u in G.USERS] + [(s5.RD_USER, "rd", "L3")])
        s.p_start()
        cr = s.creds()
        self.assertEqual(set(cr), {*G.USERS, s5.RD_USER})
        from deploy.auth import Auth
        au = Auth(svc.cfg)
        for u, pw in cr.items():
            self.assertNotEqual(pw, svc.pw[u])  # a new password, set in the store
            au.login(u, pw)  # AuthError if the store holds another one

    def test_a_new_store_still_gets_every_user(self):
        svc, s = self.session([("someone", "staff", "L3")])
        s.p_start()
        from deploy.auth import Auth
        au = Auth(svc.cfg)
        for u, pw in s.creds().items():
            au.login(u, pw)
        self.assertEqual(au.user(s5.RD_USER)["role"], "rd")

    def test_a_user_with_another_role_is_refused_with_its_reason(self):
        _svc, s = self.session([("regress", "rd", "L3")])
        with self.assertRaises(RuntimeError) as cm:  # gpu_prod1.Refused (s5 loads its own copy of gpu_prod1)
            s.p_start()
        self.assertEqual(type(cm.exception).__name__, "Refused")
        self.assertEqual(s.failed(cm.exception), "failed (Refused: user regress exists in the store with role rd / "
                                                 "level L3; the session needs staff / L3)")

    def test_a_failed_start_publishes_its_message_and_the_evidence(self):
        class Fails(Installed):
            def p_start(self):
                raise s5.G.HostError("command failed (1): sudo runuser")
        svc = H.T48Service(FakeEngine(), resolve=fake_resolve, depth=8)
        d = H.tmp_cfg()[1]
        self.addCleanup(H.cleanup, d)
        self.addCleanup(svc.close)
        host = AuthHost(svc)
        s = Fails(d / "work", host, time.time() + 3600, d / "src", d, d)
        (s.priv / "commands.log").write_text("$ sudo runuser -u dexrag -- python -m deploy.auth add regress\n")
        summary = s.run()
        self.assertEqual(summary["phases"]["start"], "failed (HostError: command failed (1): sudo runuser)")
        ev = (s.pub / "start" / "evidence.txt").read_text()
        for x in ("systemctl status dexmart-rag-vllm.service", "journalctl -u dexmart-rag-vllm.service",
                  "private/driver.err", "HostError: command failed (1)", "private/commands.log",
                  "deploy.auth add regress"):
            self.assertIn(x, ev)
        self.assertTrue(any(c[:3] == ["sudo", "journalctl", "-u"] for c in host.cmds))


class TestMain(unittest.TestCase):
    """s5.py run (main) on the shell: a fresh engine copy every run, and a TERM still writes the results."""

    def setUp(self):
        users = [(u, "staff", "L3") for u in G.USERS] + [(s5.RD_USER, "rd", "L3")]
        self.svc = H.T48Service(FakeEngine(), resolve=fake_resolve, accounts=users, depth=8)
        self.d = H.tmp_cfg()[1]
        self.addCleanup(H.cleanup, self.d)
        self.addCleanup(self.svc.close)
        self.addCleanup(signal.signal, signal.SIGTERM, signal.getsignal(signal.SIGTERM))
        self.engine = self.d / "engine"
        (self.engine / "eval").mkdir(parents=True)
        (self.engine / "deploy").mkdir()
        (self.engine / "eval" / "mvp3_dev.jsonl").write_text("".join(
            json.dumps({"id": f"d{i}", "question": f"M1 q{i}"}) + "\n" for i in range(14)))
        self.work, self.pub = self.d / "work", self.d / "publish"
        self.host = RateHost(self.svc)

    def main(self, minutes: float, session_cls):
        svc, d = self.svc, self.d

        class Session(session_cls):
            def __init__(self, *a):
                super().__init__(*a)
                (self.priv / "creds.json").write_text(json.dumps(svc.pw))
                self.conf_path.write_text('{"web_port": 8800}')

        argv = ["s5.py", "run", "--work", str(self.work), "--engine", str(self.engine), "--commit", "newsha",
                "--minutes", str(minutes), "--publish", str(self.pub)]
        with mock.patch.object(sys, "argv", argv), mock.patch.object(s5, "S5", Session), \
                mock.patch.object(s5.G, "Host", lambda src, priv: self.host), \
                mock.patch.object(s5, "LOAD", ((1, 0.04), (2, 0.04))), mock.patch.object(G, "OPT", d):
            return s5.main()

    def test_a_stale_engine_copy_is_never_reused(self):
        (self.work / "src" / "deploy").mkdir(parents=True)
        (self.work / "src" / "deploy" / ".source_commit").write_text("oldsha\n")
        (self.work / "src" / "stale.py").write_text("old engine")
        (self.work / "public" / "access").mkdir(parents=True)
        (self.work / "public" / "access" / "result.json").write_text('{"passed": true}')
        self.main(0, Installed)  # under 5 min: no phase runs, the copy and the results still happen
        self.assertEqual((self.work / "src" / "deploy" / ".source_commit").read_text(), "newsha\n")
        self.assertFalse((self.work / "src" / "stale.py").exists())
        self.assertFalse((self.pub / "access").exists())  # an earlier run's evidence is not published as this one's
        res = json.loads((self.pub / "results.json").read_text())
        self.assertEqual({x["verdict"] for x in res["items"]}, {"UNTESTED"})

    def test_sigterm_writes_the_results_and_copies_the_evidence(self):
        class Termed(Installed):
            def p_handoff(self):  # the job's timeout, in the middle of a phase
                os.kill(os.getpid(), signal.SIGTERM)
                time.sleep(5)
                raise AssertionError("SIGTERM did not end the phase")

        with self.assertRaises(SystemExit) as cm:
            self.main(120, Termed)
        self.assertEqual(cm.exception.code, 143)
        res = json.loads((self.pub / "results.json").read_text())
        ph = res["summary"]["phases"]
        self.assertEqual([ph[p] for p in ("preflight", "install", "start", "access")], ["complete"] * 4)
        self.assertEqual(ph["handoff"], "interrupted: SIGTERM")
        self.assertTrue(all(ph[p] == "not run: SIGTERM" for p in ("isolation", "log", "rate_rollback", "drills", "load")))
        self.assertTrue((self.pub / "results.md").exists())
        self.assertTrue((self.pub / "access" / "result.json").exists())  # the finished phase's evidence is copied
        by = {x["item"]: x["verdict"] for x in res["items"]}
        self.assertEqual(by["轉人工流程"], "UNTESTED")
        self.assertTrue(any("systemctl stop dexmart-rag-vllm.service" in " ".join(c) for c in self.host.cmds))


if __name__ == "__main__":
    unittest.main()
