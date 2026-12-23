"""demo_up.sh / demo_host.py / demo_bridge.py on CPU: a real HTTPS service with a fake engine behind the bridge. No aws, no ssh."""
import asyncio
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
        self.d = H.tmp_cfg()[1]
        self.addCleanup(H.cleanup, self.d)

    def start_service(self):
        self.svc = H.T48Service(T.Engine(), resolve=T.fake_resolve, accounts=[(u, "staff", "L3") for u in ("u0", *demo_host.ACCOUNTS)])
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

    @unittest.skipIf(os.name == "nt", "T48Service starts an AF_UNIX worker")
    def test_first_start_and_redeploy(self):
        self.start_service()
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

    @unittest.skipIf(os.name == "nt", "T48Service starts an AF_UNIX worker")
    def test_a_desk_that_did_not_come_up_is_a_failure(self):
        self.start_service()
        with self.assertRaises(G.HostError):
            self.up(env={"DEXRAG_DESK": "1"})  # the service under test was built without it

    def test_settings(self):
        self.assertEqual(demo_host.settings(["DEXRAG_HR=1"]), {"DEXRAG_HR": "1"})
        for bad in ("DEXRAG_NOPE=1", "HF_HOME=/x", "DEXRAG_HR"):
            with self.assertRaises(SystemExit):
                demo_host.settings([bad])

    @unittest.skipIf(os.name == "nt", "T48Service starts an AF_UNIX worker")
    def test_login_through_the_bridge(self):
        self.start_service()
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


if __name__ == "__main__":
    unittest.main()
