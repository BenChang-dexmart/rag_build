"""eval/run2/s5.py on CPU: the S5 phases after install run against the t48 shell with a fake engine (deploy/tests: the
same harness as Prod-1's host phases smoke test), and every S5 item gets one line. No GPU, no root, no network."""
from __future__ import annotations

import contextlib
import io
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

    def test_the_single_user_line_is_judged_at_30_seconds(self):
        """The host's run of 2026-12-19 (gpu_job/e2e/out/s5/load/result.json, the parts read here): 41.3 s was a silent PASS."""
        stored = {"passed": True, "single_user": {"p50_s": 10.969452164999893, "p95_s": 41.33436537200032, "ok": 14,
                                                  "modes": ["auto"], "p95_le_15s": False}}
        with tempfile.TemporaryDirectory() as tmp:
            pub = Path(tmp)
            (pub / "load").mkdir()

            def line(single, phase="complete"):
                data = {"passed": True} | ({"single_user": stored["single_user"] | single} if single is not None else {})
                (pub / "load/result.json").write_text(json.dumps(data))
                rows = {r["item"]: r["verdict"] for r in s5.verdicts({"phases": {"load": phase}}, pub)}
                if phase == "complete":
                    self.assertEqual(rows["併發與穩定性"], "PASS")
                return rows["單人速度（p95 ≤30 秒）"]

            self.assertEqual(line({}), "FAIL")
            self.assertEqual(line({"p95_s": 30.0}), "PASS")
            self.assertEqual(line({"p95_s": 30.01}), "FAIL")
            self.assertEqual(line({"p95_s": 12.0, "requests": 14}), "PASS")
            self.assertEqual(line({"p95_s": 12.0, "requests": 15}), "FAIL")  # p95 covers the 200s only: a timeout is not fast
            self.assertEqual(line({"p95_s": None, "ok": 0, "requests": 3}), "FAIL")
            self.assertEqual(line({"p95_s": None, "ok": None, "requests": None}), "UNTESTED")  # nothing was asked
            self.assertEqual(line({"p95_s": 12.0, "ok": 3, "requests": 3, "users_died": 0}), "PASS")
            self.assertEqual(line({"p95_s": 12.0, "ok": 3, "requests": 3, "users_died": 1}), "FAIL")  # the 4th question lost its connection
            self.assertEqual(line({"p95_s": None, "ok": None, "requests": None, "users_died": 1}), "FAIL")
            self.assertEqual(line(None), "UNTESTED")  # no single-user step
            self.assertEqual(line({}, "cut: time"), "UNTESTED")

    def test_a_result_without_its_deciding_key_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "access").mkdir()
            (Path(tmp) / "access/result.json").write_text("{}")
            (Path(tmp) / "handoff").mkdir()
            (Path(tmp) / "handoff/result.json").write_text("{}")
            rows = {r["item"]: r["verdict"] for r in s5.verdicts({"phases": {"access": "complete", "handoff": "complete"}}, Path(tmp))}
        self.assertEqual(rows["轉人工流程"], "FAIL")

    def test_one_user_does_not_change_the_load_verdict(self):
        session = object.__new__(s5.S5)
        session.single_min = 4.0
        step = {k: 0 for k in ("rejected_busy", "error_internal", "mixups", "users_died")} | {"modes": {}, "required_met": True}
        one = step | {"modes": {"auto": {"requests": 20, "ok": 20, "p50_s": 9.0, "p95_s": 21.0}}, "required_met": False,
                      "required": {"p95_le_15s_at_1_user": False}}
        with mock.patch.object(session, "loadrun", side_effect=lambda name, *a: one if name == "single_user" else step), \
                mock.patch.object(session, "say") as say:
            out = session.p_load()
        self.assertTrue(out["passed"])
        self.assertEqual(out["single_user"], {"p50_s": 9.0, "p95_s": 21.0, "requests": 20, "ok": 20, "users_died": 0, "modes": ["auto"],
                                              "p95_le_15s": False})
        self.assertIn("p95 21.0 s", say.call_args[0][0])


class OutOfMemoryError(RuntimeError):  # torch.OutOfMemoryError's name and base
    pass


class OomEngine(FakeEngine):
    """Retrieval fails as torch does while the host's GPU memory is held. `during`: what it does then instead."""
    host, during = None, "oom"

    def retrieve_chunks(self, q):
        if self.host is not None and self.host.held:
            self.host.asked_while_held.append(q)
            if self.during == "oom":
                raise OutOfMemoryError("CUDA out of memory. Tried to allocate 320.00 MiB. GPU 0 has a total capacity of 44.39 GiB")
        return super().retrieve_chunks(q)


class RateHost(ShellHost):
    """A switch to the rate release serves an app whose limit is 2 a minute; the switch back serves the session's. The GPU
    memory holder is a flag; the worker's journal is this process's stderr (the worker runs in it)."""
    held = False
    pids = {"dexmart-rag-worker@L3.service": [100, 0], "dexmart-rag-vllm.service": [200, 0]}  # MainPID, NRestarts

    def __init__(self, svc):
        super().__init__(svc)
        self.asked_while_held, self.journal, self.pids = [], io.StringIO(), {k: list(v) for k, v in self.pids.items()}
        svc.pipe.engine.host = self

    def bg(self, cmd):
        self.cmds.append(list(cmd))
        self.held = True
        self.holder = type("P", (), {"pid": 4343, "stdout": io.StringIO('{"held_mib": 5000, "free_mib": 40}\n')})()
        return self.holder

    def reap(self, p):
        if p is getattr(self, "holder", None):
            self.held = False
            return ""
        return super().reap(p)

    def run(self, cmd, input=None, timeout=None, cwd=None, check=True):
        s = " ".join(cmd)
        if cmd[0] == "systemctl" and "MainPID,NRestarts" in cmd:
            self.cmds.append(list(cmd))
            return type("R", (), {"stdout": "MainPID=%d\nNRestarts=%d\n" % tuple(self.pids[cmd[-1]]), "returncode": 0})()
        if "journalctl -u dexmart-rag-worker@L3.service" in s:
            self.cmds.append(list(cmd))
            return type("R", (), {"stdout": self.journal.getvalue(), "returncode": 0})()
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


class OnTheShell:
    def run_session(self, minutes: float, host_cls=RateHost, engine_cls=OomEngine):
        users = [(u, "staff", "L3") for u in G.USERS] + [(s5.RD_USER, "rd", "L3")]
        svc = H.T48Service(engine_cls(), resolve=fake_resolve, accounts=users, depth=8)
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
        with mock.patch.object(s5, "LOAD", ((1, 0.04), (2, 0.04))), mock.patch.object(G, "OPT", d), \
                contextlib.redirect_stderr(host.journal):
            summary = s.run()
        return s, summary, s5.verdicts(summary, s.pub)


class TestS5OnTheShell(OnTheShell, unittest.TestCase):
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
        self.assertEqual(by["GPU OOM"]["verdict"], "PASS", res["oom"])
        # never a silent PASS for what nothing tests or nobody measured (no single-user step in this run)
        for item, why in (("重開機後恢復", "no check"), ("單人速度（p95 ≤30 秒）", "not measured")):
            self.assertEqual(by[item]["verdict"], "UNTESTED", by[item])
            self.assertIn(why, by[item]["not_covered"])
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



class TestOom(OnTheShell, unittest.TestCase):
    """The GPU OOM drill against the shell: an engine that raises torch's error while the host's GPU memory is held."""

    def oom(self, host_cls=RateHost, engine_cls=OomEngine):
        with mock.patch.object(s5, "PLAN", tuple(x for x in s5.PLAN if x[0] in ("preflight", "install", "start", "oom"))):
            s, summary, lines = self.run_session(120, host_cls, engine_cls)
        f = s.pub / "oom" / "result.json"
        row = next(x for x in lines if x["item"] == "GPU OOM")
        return s, summary["phases"]["oom"], json.loads(f.read_text()) if f.exists() else None, row

    def test_an_error_while_held_and_an_answer_after(self):
        s, _state, res, row = self.oom()
        self.assertEqual(row["verdict"], "PASS", res)
        self.assertEqual((res["during"]["http"], res["during"]["status"], res["during"]["oom_in_worker_log"], res["after"]["http"]),
                         (500, "error_internal", True, 200))
        self.assertEqual(len(s.h.asked_while_held), 1)
        self.assertFalse(s.h.held)
        self.assertEqual(res["units_before"], res["units_after"])
        c = [" ".join(x) for x in s.h.cmds]
        at = lambda what: next(i for i, x in enumerate(c) if what in x)  # noqa: E731
        # a fresh worker holds no cached GPU blocks that would hide the shortage
        self.assertLess(at("systemctl restart dexmart-rag-worker@L3.service"), at("mem_get_info"))
        public = "".join(p.read_text() for p in s.pub.rglob("*") if p.is_file())
        self.assertNotIn("Traceback", public)
        self.assertNotIn("M1 q", public)

    def test_an_answer_while_the_worker_ran_out_of_memory_fails(self):
        class Swallows(OomEngine):  # caught inside the engine: no request id in the log line
            def retrieve_chunks(self, q):
                try:
                    return super().retrieve_chunks(q)
                except OutOfMemoryError as e:
                    sys.stderr.write(f"OutOfMemoryError: {e}\n")
                    return ["m1"], ["syn-c1"], []
        _s, _state, res, row = self.oom(engine_cls=Swallows)
        self.assertEqual((row["verdict"], res["during"]["http"]), ("FAIL", 200))

    def test_memory_held_without_an_oom_is_untested_not_pass(self):
        class Enough(OomEngine):
            during = "answers"
        _s, _state, res, row = self.oom(engine_cls=Enough)
        self.assertEqual((row["verdict"], res["passed"], res["during"]["oom_in_worker_log"]), ("UNTESTED", None, False))
        self.assertIn("not measured", row["not_covered"])

    def test_a_traceback_in_the_reply_fails(self):
        from deploy import app as A
        with mock.patch.dict(A.MSG, error_internal="Traceback (most recent call last): CUDA out of memory"):
            _s, _state, res, row = self.oom()
        self.assertEqual((row["verdict"], res["during"]["leak"]), ("FAIL", True))

    def test_units_restarted_by_systemd_pass_and_unexplained_pids_fail(self):
        for restarts, verdict in ((1, "PASS"), (0, "FAIL")):
            class Moves(RateHost):
                def reap(self, p):
                    if self.held:
                        self.pids["dexmart-rag-vllm.service"] = [201, restarts]
                    return super().reap(p)
            with self.subTest(restarts=restarts):
                _s, _state, res, row = self.oom(Moves)
                self.assertEqual(row["verdict"], verdict, res)

    def test_a_holder_listed_for_a_moment_after_its_end_is_waited_for(self):
        class Slow(RateHost):
            listed = 2

            def run(self, cmd, input=None, timeout=None, cwd=None, check=True):
                r = super().run(cmd, input, timeout, cwd, check)
                if "--query-compute-apps=pid" in cmd and self.listed:
                    self.listed -= 1
                    return type("R", (), {"stdout": "4242\n4343\n", "returncode": 0})()
                return r

        class Stays(Slow):
            listed = 99
        self.assertEqual(self.oom(Slow)[3]["verdict"], "PASS")
        _s, state, _res, row = self.oom(Stays)
        self.assertIn("still on the GPU", state)
        self.assertEqual(row["verdict"], "FAIL")

    def test_no_answer_after_the_release_fails(self):
        class Stuck(OomEngine):
            def retrieve_chunks(self, q):
                if self.host is not None and self.host.asked_while_held:
                    raise OutOfMemoryError("CUDA out of memory")
                return super().retrieve_chunks(q)
        _s, _state, res, row = self.oom(engine_cls=Stuck)
        self.assertEqual((row["verdict"], res["after"]["http"]), ("FAIL", 500))

    def test_the_holder_is_ended_whatever_happens(self):
        class Breaks(RateHost):
            def client(self, base=None):
                c = super().client(base)
                post = c.post

                def lost(*a, **k):
                    if self.held:
                        raise OSError("connection lost")
                    return post(*a, **k)
                c.post = lost
                return c
        s, state, _res, row = self.oom(Breaks)
        self.assertTrue(state.startswith("failed"), state)
        self.assertEqual((row["verdict"], s.h.held), ("FAIL", False))

        class Silent(RateHost):  # it ends without holding anything (no CUDA, or its own time limit)
            def bg(self, cmd):
                p = super().bg(cmd)
                p.stdout = io.StringIO("")
                return p
        s, state, _res, row = self.oom(Silent)
        self.assertIn("did not take the GPU memory", state)
        self.assertEqual((row["verdict"], s.h.held), ("FAIL", False))

    def test_the_real_holder_ends_with_its_group_and_with_its_parent(self):
        """The script itself on a stand-in torch: it fills the card to the margin, holds, and ends on reap or a closed stdin."""
        d = H.tmp_cfg()[1]
        self.addCleanup(H.cleanup, d)
        (d / "torch.py").write_text(
            "uint8 = None\nfree = [1000 << 20]\nclass OutOfMemoryError(RuntimeError): pass\n"
            "def empty(n, dtype=None, device=None):\n"
            "    if n > free[0]: raise OutOfMemoryError()\n"
            "    free[0] -= n\n    return n\n"
            "class cuda:\n    OutOfMemoryError = OutOfMemoryError\n"
            "    mem_get_info = staticmethod(lambda: (free[0], 1000 << 20))\n")
        host = s5.G.Host(d, d)
        cmd = [sys.executable, "-c", s5.HOLD, "64", "60"]
        with mock.patch.dict(os.environ, {"PYTHONPATH": str(d)}):
            a, b = host.bg(cmd), host.bg(cmd)
        for p in (a, b):
            got = json.loads(p.stdout.readline())
            self.assertLessEqual(got["free_mib"], 64 + 16)
            self.assertGreater(got["held_mib"], 900)
            self.assertIsNone(p.poll())
        host.reap(a)
        self.assertIsNotNone(a.poll())
        b.stdin.close()  # what the kernel does when s5.py is killed outright
        self.assertEqual(b.wait(10), 0)
        b.stdout.close()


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
        self.assertTrue(all(ph[p] == "not run: SIGTERM" for p in ("isolation", "log", "rate_rollback", "drills", "load", "oom")))
        self.assertTrue((self.pub / "results.md").exists())
        self.assertTrue((self.pub / "access" / "result.json").exists())  # the finished phase's evidence is copied
        by = {x["item"]: x["verdict"] for x in res["items"]}
        self.assertEqual(by["轉人工流程"], "UNTESTED")
        self.assertTrue(any("systemctl stop dexmart-rag-vllm.service" in " ".join(c) for c in self.host.cmds))


if __name__ == "__main__":
    unittest.main()
