"""demo_up.sh / demo_host.py / demo_bridge.py on CPU: a real HTTPS service with a fake engine behind the bridge. No aws, no ssh."""
import asyncio
import datetime as dt
import json
import os
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import test_sys1 as T  # noqa: F401 - puts the repository on sys.path
import uvicorn
from deploy import ops

import demo_bridge
import demo_host

H, G = T.H, demo_host.G


class Demo(demo_host.Demo):
    def p_preflight(self):
        self.conf_path.write_text('{"web_port": 8800, "llm_model": "m", "vllm_args": {}}')
        return {}

    def p_install(self):
        return {}


class TestDemo(unittest.TestCase):
    def setUp(self):
        self.svc = H.T48Service(T.Engine(), resolve=T.fake_resolve, accounts=[(u, "staff", "L3") for u in ("u0", *demo_host.ACCOUNTS)])
        self.d = H.tmp_cfg()[1]
        self.addCleanup(H.cleanup, self.d)
        self.addCleanup(self.svc.close)

    def up(self, redeploy=False, env=None):
        (self.d / "src/eval/g5").mkdir(parents=True, exist_ok=True)
        (self.d / "src/eval/g5/e2e.jsonl").write_text("".join(json.dumps({"id": i, "question": f"M1 {i}"}) + "\n" for i in demo_host.ASK_IDS))
        host = T.ShellHost(self.svc)
        s = Demo(self.d / "work", host, time.time() + 600, self.d / "src", self.d, self.d)
        (s.priv / "creds.json").write_text(json.dumps(self.svc.pw))
        with mock.patch.object(G, "OPT", self.d):
            s.up(env or {}, redeploy)
        return s, [" ".join(c) for c in host.cmds]

    def test_first_start_and_redeploy(self):
        s, cmds = self.up()
        self.assertEqual(json.loads(s.conf_path.read_text())["concurrency"], 4)
        self.assertTrue(any("systemd-run" in c for c in cmds))
        self.assertFalse(any("shutdown" in c for c in cmds))
        (self.d / "t48-config.json").write_text('{"llm_model": "m", "vllm_args": {}}')
        _, cmds = self.up(redeploy=True)
        self.assertFalse(any("systemctl" in c and "vllm" in c and ("stop" in c or "restart" in c) for c in cmds))
        (self.d / "t48-config.json").write_text('{"llm_model": "other", "vllm_args": {}}')
        with self.assertRaises(G.Refused):
            self.up(redeploy=True)

    def test_a_desk_that_did_not_come_up_is_a_failure(self):
        with self.assertRaises(G.HostError):
            self.up(env={"DEXRAG_DESK": "1"})  # the service under test was built without it

    def test_settings(self):
        self.assertEqual(demo_host.settings(["DEXRAG_HR=1"]), {"DEXRAG_HR": "1"})
        for bad in ("DEXRAG_NOPE=1", "HF_HOME=/x", "DEXRAG_HR"):
            with self.assertRaises(SystemExit):
                demo_host.settings([bad])

    def test_login_through_the_bridge(self):
        crt = ops.tls(self.svc.cfg, "localhost", "127.0.0.1")
        srv = uvicorn.Server(uvicorn.Config(self.svc.app, host="127.0.0.1", port=18800, ssl_keyfile=crt["key"],
                                            ssl_certfile=crt["cert"], log_level="error"))
        threading.Thread(target=srv.run, daemon=True).start()
        threading.Thread(target=lambda: asyncio.run(demo_bridge.serve(crt["ca"], 18801, 18800)), daemon=True).start()
        f = self.d / "login.txt"
        f.write_text(f"網址: x\n帳號: demo\n密碼: {self.svc.pw['demo']}\n")
        for _ in range(50):
            try:
                name = demo_bridge.check("http://127.0.0.1:18801", f)
                break
            except OSError:
                time.sleep(0.1)
        self.assertTrue(name)
        srv.should_exit = True

    def test_bad_arguments_stop_before_anything(self):
        sh = str(Path(__file__).with_name("demo_up.sh"))
        for args in (["HEAD"], ["HEAD", "--until", "23:00"], ["nope", "--until", "21:00"], ["HEAD", "--what"]):
            self.assertNotEqual(subprocess.run(["bash", sh, *args, "--dry-run"], capture_output=True).returncode, 0)

    def test_down_and_extend(self):
        """aws, ssh and systemctl are fakes; ssh runs the host's command here with a fake sudo, or fails."""
        b, out = self.d / "bin", self.d / "out"
        b.mkdir()
        fakes = {"aws": 'echo "aws $*" >>$FAKE/calls', "systemctl": "exit 0", "journalctl": "echo journal", "uptime": "echo 2020-01-01",
                 "shutdown": 'echo "shutdown $*" >>$FAKE/calls', "sudo": 'exec "$@"',
                 "ssh": '[ -z "$DEAD" ] || exit 255; exec bash -c "${*: -1}"'}
        for name, body in fakes.items():
            (b / name).write_text(f"#!/bin/bash\n{body}\n")
            (b / name).chmod(0o755)
        (self.d / "logs").mkdir()
        (self.d / "logs" / "seg.jsonl").write_text("{}\n")
        sh = self.d / "demo_up.sh"
        sh.write_text(Path(__file__).with_name("demo_up.sh").read_text().replace("OUT=/data/Dexmart/rag/gpu_job/sys1/demo\n", f"OUT={out}\n")
                      .replace("/var/lib/dexmart-rag/logs", str(self.d / "logs")))
        self.assertIn(f"OUT={out}\n", sh.read_text())

        def run(*args, dead=""):
            (self.d / "calls").write_text("")
            p = subprocess.run(["bash", str(sh), *args], capture_output=True, text=True, timeout=60, cwd=self.d,
                               env=os.environ | {"PATH": f"{b}:{os.environ['PATH']}", "FAKE": str(self.d), "DEAD": dead})
            return p.returncode, p.stdout + p.stderr, (self.d / "calls").read_text()
        rc, text, calls = run("--down")
        self.assertEqual((rc, "stop-instances" in calls, "NOT FETCHED" in text), (0, True, False), text)
        self.assertEqual(len(list(out.rglob("seg.jsonl"))), 1)
        self.assertEqual(len(list(out.rglob("web.log"))), 1)
        self.assertEqual({p.stat().st_mode & 0o777 for p in (out, *out.glob("records-*"))}, {0o700})
        rc, text, calls = run("--down", dead="1")
        self.assertEqual((rc, "stop-instances" in calls, "NOT FETCHED" in text), (0, True, True), text)
        for hhmm in ("00:00", "23:00", "x"):
            self.assertEqual((run("--extend", hhmm)[0], run("--extend", hhmm)[2]), (1, ""))
        now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
        if now.hour < 21:
            until = f"{now + dt.timedelta(minutes=30):%H:%M}"
            rc, _, calls = run("--extend", until)
            self.assertEqual((rc, calls.startswith("shutdown -h +")), (0, True))
            rc, text, _ = run("--extend", until, dead="1")
            self.assertEqual((rc, "NOT extended" in text), (1, True))


if __name__ == "__main__":
    unittest.main()
