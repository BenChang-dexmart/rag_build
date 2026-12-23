"""demo_up.sh / demo_host.py / demo_bridge.py on CPU: a real HTTPS service with a fake engine behind the bridge. No aws, no ssh.
human_demo.py: with made-up records, on 127.0.0.1."""
import asyncio
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

import test_sys1 as T  # noqa: F401 - puts the repository on sys.path
import uvicorn
from deploy import auth, ops
from test_fallback import record

import accept
import demo_bridge
import demo_host
import human_demo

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
        with self.assertRaises(SystemExit):  # the service would refuse to start: found on the laptop, before the host stops anything
            demo_host.settings(["DEXRAG_HUMAN_MAIL=1"])
        both = ["DEXRAG_DESK=1", "DEXRAG_HUMAN_MAIL=1"]
        self.assertEqual(demo_host.settings(both), {"DEXRAG_DESK": "1", "DEXRAG_HUMAN_MAIL": "1"})

    def test_one_account_per_person_in_login_txt(self):
        """demo_up.sh's own lines, with the passwords as the host keeps them."""
        people = ["demo", *(f"demo{i}" for i in range(1, 7))]
        self.assertEqual([u for u in demo_host.ACCOUNTS if u != "democheck"], people)
        creds = {u: "pw-" + u for u in (*demo_host.ACCOUNTS, "accept1")}
        (self.d / "work/private").mkdir(parents=True)
        (self.d / "work/private/creds.json").write_text(json.dumps(creds))
        text = Path(__file__).with_name("demo_up.sh").read_text("utf-8")
        lines = "creds=$(on_host" + text.split("creds=$(on_host")[1].split('chmod 600 "$OUT/login.txt"')[0]
        d = self.d.as_posix()
        pre = f'PORT=8810 MAILPORT=8812 MAIL=1 HOST="{d}" OUT="{d}"\non_host() {{ bash -c "$1"; }}\npython3() {{ "{Path(sys.executable).as_posix()}" "$@" | tr -d "\\r"; }}\nexport -f python3\n'
        r = subprocess.run(["bash", "-c", pre + lines], capture_output=True, encoding="utf-8")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        login = (self.d / "login.txt").read_text("utf-8")
        self.assertEqual(accept.read_logins(self.d / "login.txt"), [(u, "pw-" + u) for u in people])
        self.assertTrue(login.startswith("網址: http://127.0.0.1:8810\n") and login.endswith("信件: http://127.0.0.1:8812\n"), login)
        got = dict(x.split(": ", 1) for x in login.splitlines())  # as demo_bridge.check reads it
        self.assertEqual(got["密碼"], "pw-" + got["帳號"])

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


class TestHumanDemo(unittest.TestCase):
    """The laptop's own show (human_demo.py)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.f = self.d / "req-2026-12-21.jsonl"
        more = {"outcome": "answer", "trace": None, "timings": {}, "model": "m", "truth": None}
        self.f.write_bytes(b"".join(json.dumps(record(n, q, a, **more), ensure_ascii=False).encode() + b"\n"
                                    for n, q, a in ((1, "BVP 電壓", "甲"), (2, "DEV 電壓", "乙"))))

    def test_a_record_cut_inside_a_character_is_skipped(self):
        whole = self.f.read_bytes()
        self.f.write_bytes(whole + whole[:whole.index("電".encode()) + 1])
        self.assertEqual([v[0] for v in human_demo.recorded(self.f).values()], ["BVP 電壓", "DEV 電壓"])

    def test_a_recorded_question_is_played_after_one_that_left_a_question_open(self):
        ask = human_demo.replay(human_demo.recorded(self.f) | {("dev", "過壓"): ("DEV", "DEV 過壓", {"reply": "丙"})})
        said = lambda q, pending=None: ask("", {"op": "ask", "question": q, "state": pending and {"pending": pending}})["reply"]["reply"]
        self.assertEqual([said("BVP 電壓"), said("BVP 電壓", "過壓"), said("DEV", "過壓")], ["甲", "甲", "丙"])
        self.assertEqual([said("DEV"), said("DEV", "欠壓")], [human_demo.MISS] * 2)

    def test_the_command(self):
        """Its cookies are not those of the real page (a browser keeps one jar for every port of 127.0.0.1), it prints the
        questions it can play, and Ctrl-C leaves nothing."""
        with socket.socket() as a, socket.socket() as b:
            a.bind(("127.0.0.1", 0)), b.bind(("127.0.0.1", 0))
            port, mails = a.getsockname()[1], b.getsockname()[1]
        temp, log = self.d / "temp", self.d / "log.txt"
        temp.mkdir()
        nt = os.name == "nt"
        with open(log, "wb") as out:
            p = subprocess.Popen([sys.executable, human_demo.__file__, str(self.f), "--port", str(port), "--mail-port", str(mails)], stdout=out, stderr=out,
                                 env=os.environ | {"TEMP": str(temp), "TMP": str(temp), "TMPDIR": str(temp), "PYTHONUTF8": "1"},
                                 creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if nt else 0)
        try:
            for _ in range(120):
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/login", timeout=5) as r:
                        names = {r.headers["Set-Cookie"].split("=")[0]}
                    break
                except OSError:
                    time.sleep(0.25)
            who = accept.read_logins(next(temp.glob("dexrag-human-demo-*")) / "login.txt")[0]
            c = accept.Account(f"http://127.0.0.1:{port}", "a1", *who, 20).c
            names |= {x.name for h in c.opener.handlers for x in getattr(h, "cookiejar", ())}
            self.assertEqual(len(names), 2)
            self.assertFalse(names & {auth.COOKIE, auth.PRE_COOKIE}, names)
        finally:
            p.send_signal(signal.CTRL_BREAK_EVENT if nt else signal.SIGINT)
            p.wait(30)
        said = log.read_text("utf-8")
        self.assertIn("BVP 電壓\n", said)
        self.assertIn("DEV 電壓\n", said)
        self.assertEqual(list(temp.glob("dexrag-human-demo-*")), [], said)


if __name__ == "__main__":
    unittest.main()
