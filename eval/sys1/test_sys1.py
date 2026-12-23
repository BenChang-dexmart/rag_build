"""eval/sys1 on CPU: the driver against the t48 shell with a fake engine (eval/run2/test_s5.py's harness), the report on
its files, job.sh with a fake sudo. No GPU, no root, no network."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE), str(ROOT / "eval" / "run2"), str(ROOT)]

from deploy import worker  # noqa: E402
from deploy.tests import helpers as H  # noqa: E402
from deploy.tests.test_prod1_job import G, ShellHost  # noqa: E402
from deploy.tests.test_t48 import FakeEngine, fake_resolve  # noqa: E402

import conc  # noqa: E402
import summary  # noqa: E402


class Engine(FakeEngine):
    """Answers with its question; question e5 gets another wording while others run beside it, and e6 other evidence."""

    def __init__(self):
        super().__init__()
        self.running, self.peak, self.lock = 0, 0, threading.Lock()

    def retrieve_chunks(self, q):
        return ["m1"], ["c-shared" if q.endswith("q6") and self.running > 1 else f"c-{q}"], []

    def ask(self, q, mode=None):
        with self.lock:
            self.running += 1
            self.peak = max(self.peak, self.running)
        try:
            time.sleep(6 if "stop" in q else 0.03)
            self.retrieve_chunks(q)
            beside = self.running > 1
            return {"status": "answer", "claims": [], "reply": f"reply {q}" + (" !" if q.endswith("q5") and beside else "")}
        finally:
            with self.lock:
                self.running -= 1


class ConcHost(ShellHost):
    """`restart` starts a worker with the current release's concurrency, `stop` ends it as its SIGTERM handler does."""

    def worker_up(self):
        svc, n = self.svc, 4 if self.current == "drill-rid" else 1
        svc.w = worker.Worker("L3", lambda: svc.pipe, svc.cfg.socket("L3"), 4, concurrency=n)
        svc.w.start()
        threading.Thread(target=svc.w.serve, daemon=True).start()
        while not svc.cfg.socket("L3").exists():
            time.sleep(0.01)

    def sleep(self, s):
        time.sleep(min(s, 0.01))

    def run(self, cmd, input=None, timeout=None, cwd=None, check=True):
        out = super().run(cmd, input, timeout, cwd, check)
        if cmd[:3] == ["sudo", "systemctl", "restart"]:
            self.svc.w.stop()
            self.worker_up()
        elif cmd[:3] == ["sudo", "systemctl", "stop"] and cmd[3:] == [conc.s5.WORKER]:
            self.svc.w.stop()
            self.svc.w.q.join()
        elif "Result" in cmd:
            out.stdout = "success\n"
        return out


class Installed(conc.Conc):
    fail = ()

    def p_preflight(self):
        return {}

    def p_install(self):
        (self.priv / "release_id").write_text("rid-main")
        return {}

    def phase(self, name):
        if name in self.fail:
            raise RuntimeError("synthetic")
        return super().phase(name)


class TestSession(unittest.TestCase):
    def session(self, minutes=120.0, fail=()):
        users = [(u, "staff", "L3") for u in G.USERS] + [(conc.s5.RD_USER, "rd", "L3")]
        self.engine = Engine()
        svc = H.T48Service(self.engine, resolve=fake_resolve, accounts=users, depth=4)
        d = H.tmp_cfg()[1]
        self.addCleanup(H.cleanup, d)
        self.addCleanup(svc.close)
        src = d / "src"
        (src / "eval" / "g5").mkdir(parents=True)
        qs = [{"id": f"e{i}", "question": f"M1 q{i}"} for i in range(42)]
        (src / "eval" / "g5" / "e2e.jsonl").write_text("".join(json.dumps(q) + "\n" for q in qs + [
            {"id": i, "question": f"M1 stop {i}"} for i in conc.STOP_IDS]))
        host = ConcHost(svc)
        s = Installed(d / "work", host, time.time() + minutes * 60, src, d, d, d / "out")
        s.fail = fail
        (s.priv / "creds.json").write_text(json.dumps(svc.pw))
        s.conf_path.write_text('{"web_port": 8800}')
        # the groups ask the 42 short questions only
        with mock.patch.object(G, "OPT", d), mock.patch.object(conc, "evenly", lambda rows, n: rows[:42]):
            s.run()
        (s.pub / "gpumem.csv").write_text("1,c4_u4,39000\n2,c4_u8,40123\n3,c1_u1,100\n")
        return s, summary.summarise(s.pub)

    @unittest.skipIf(os.name == "nt", "T48Service starts an AF_UNIX worker")
    def test_every_number_of_the_report(self):
        s, r = self.session()
        self.assertEqual({k: v["state"] for k, v in r["session"]["phases"].items() if v["state"] != "complete"}, {})
        self.assertEqual({g: x["answered"] for g, x in r["groups"].items()}, dict.fromkeys(summary.GROUPS, 42))
        self.assertEqual((self.engine.peak, json.loads((s.priv / "t48-conc4.json").read_text())["concurrency"]), (4, 4))
        self.assertGreater(r["groups"]["c1_u8"]["rejected_busy"], 0)  # 1 runs, 4 wait, 3 are told busy
        self.assertEqual({(x["mixups"], x["error_internal"]) for x in r["groups"].values()}, {(0, 0)})
        pair = r["pairs"]["c4_u1 / c4_u4"]
        self.assertEqual((pair["compared"], pair["different"], pair["different_evidence"], pair["evidence_unknown"]), (42, ["e5"], ["e6"], []))
        self.assertEqual(r["pairs"]["c4_u1 / c1_u1"]["different"], [])
        self.assertEqual(r["gpu"]["peak_mib"], 40123)
        stop = r["stop"]
        self.assertEqual((stop["queued_at_stop"], stop["unfinished_at_stop"], stop["answered"], stop["lost"], stop["without_log_record"]),
                         (4, 8, 8, 0, 0))
        self.assertGreater(stop["stop_s"], 1)
        self.assertEqual((r["not_measured"], len(r["not_met"])), ([], 1))  # e6: other evidence
        md = summary.markdown(r)
        self.assertIn("e5", md)
        public = "".join(p.read_text() for p in s.pub.rglob("*") if p.is_file())
        self.assertNotIn(s.creds()["load0"], public)

    @unittest.skipIf(os.name == "nt", "T48Service starts an AF_UNIX worker")
    def test_a_failed_part_leaves_the_other_part_measured(self):
        _, r = self.session(fail=("c4",))
        self.assertEqual(set(r["groups"]), {"c1_u1", "c1_u4", "c1_u8"})
        self.assertIn("did not complete", r["session"]["phases"]["stop"]["state"])
        self.assertTrue(r["not_measured"])
        summary.markdown(r)

    @unittest.skipIf(os.name == "nt", "T48Service starts an AF_UNIX worker")
    def test_a_short_session_is_cut_not_failed(self):
        _, r = self.session(minutes=7)
        self.assertTrue(r["session"]["phases"]["install"]["state"].startswith("cut"))
        self.assertEqual(r["groups"], {})
        summary.markdown(r)


class TestReport(unittest.TestCase):
    def test_failures_and_mixups_are_counted_and_named(self):
        row = {"code": 200, "status": "answer", "wall_s": 1.0, "with_retries_s": 2.0, "mixup": False, "busy": 0}
        got = summary.group([row | {"id": "a"}, row | {"id": "b", "mixup": True, "busy": 3},
                             row | {"id": "c", "code": 500, "status": "error_internal"}, row | {"id": "d", "code": 504, "status": "error_timeout"}])
        self.assertEqual((got["answered"], got["mixups"], got["error_internal"], got["other_failures"], got["rejected_busy"]),
                         (2, 1, 1, {"d": "error_timeout"}, 3))


class TestJob(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "job.sh requires flock")
    def test_a_failing_driver_still_ends_in_done_and_shutdown(self):
        """sudo is a fake that only writes down its arguments; so is the driver's Python, which fails."""
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "bin").mkdir()
            for name, code in (("sudo", 0), ("py", 7)):
                (t / "bin" / name).write_text(f'#!/bin/bash\necho "$(basename "$0") $*" >>{t}/calls\nexit {code}\n')
                (t / "bin" / name).chmod(0o755)
            env = os.environ | {"PATH": f"{t}/bin:{os.environ['PATH']}", "SYS1_ROOT": str(t / "root"), "SYS1_PY": str(t / "bin" / "py"),
                                "SYS1_WAIT_S": "0"}
            for args, status in ((["abc", "30"], 7), (["abc", "xx"], 1)):
                (t / "calls").write_text("")
                p = subprocess.run(["bash", str(HERE / "job.sh"), *args], env=env, cwd=ROOT, timeout=60)
                self.assertEqual(p.returncode, status)
                done = json.loads((t / "root/out/DONE").read_text())
                self.assertEqual((done["session"], done["exit_status"]), ((t / "root/out/STARTED").read_text().strip(), status))
                calls = (t / "calls").read_text().splitlines()
                self.assertEqual(calls[-1], "sudo shutdown -h now")
                self.assertEqual("sudo shutdown -h +50" in calls, status == 7)


if __name__ == "__main__":
    unittest.main()
