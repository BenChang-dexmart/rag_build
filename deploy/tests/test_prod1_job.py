"""Prod-1 step (c), item 9 on CPU: the GPU session driver (phase order, deadline cut, resume, regression resume by id,
private tracebacks), the launch-time check, load.py's t48 mode against the fake-engine shell, the worker's drain on stop,
and the install path / units / job scripts by syntax check and dry run. No engine, no GPU, no network, no root."""
from __future__ import annotations

import datetime as dt
import importlib.util
import io
import json
import multiprocessing
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

if os.name != "nt":
    import fcntl

linux_host = unittest.skipIf(os.name == "nt", "Linux host simulation requires POSIX shell and tools")

from fastapi.testclient import TestClient

from deploy import load, worker
from deploy.config import REPO, TZ
from deploy.tests import helpers as H
from deploy.tests.test_t48 import FakeEngine, fake_resolve, install_step3

spec = importlib.util.spec_from_file_location("gpu_prod1", REPO / "gpu_prod1.py")
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)
EST = dict(G.PLAN)


DCV = "4242, /usr/lib/x86_64-linux-gnu/dcv/dcvagent, 927\n"  # host_facts 2026-11-11: always on the GPU


def gpu_out(cmd, apps=DCV, mem="46068, 44969\n") -> str:
    return mem if "--query-gpu=memory.total,memory.free" in cmd else apps


class StubHost:
    """Clock in seconds from 0; every command recorded; nothing runs."""

    def __init__(self):
        self.t, self.cmds = 0.0, []

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += s

    def run(self, cmd, input=None, timeout=None, cwd=None, check=True):
        self.cmds.append(list(cmd))
        return SimpleNamespace(stdout=gpu_out(cmd) if cmd[0] == "nvidia-smi" else "0\n", returncode=0)  # DEMO inactive

    def port_in_use(self, port):
        return False

    def sudo(self, *cmd, **kw):
        return self.run(["sudo", *cmd], **kw)

    def readyz(self, base=None):
        return 200

    asd_out = "{}"

    def asd(self, *args, **kw):
        self.cmds.append(["asd", *args, "input=" + (kw.get("input") or "")])
        return SimpleNamespace(stdout=self.asd_out + "\n", returncode=0)


class Recording(G.Session):
    """Every phase records its name and spends its planned minutes; soak keeps the real cut logic."""
    calls: list

    def loadrun(self, name, think_users, general_users, minutes):
        self.calls.append(f"loadrun:{name}:{round(minutes, 1)}")
        self.h.t += minutes * 60
        return {k: 0 for k in ("rejected_busy", "error_internal", "mixups", "users_died")} | {
            "modes": {}, "rss_start": {}, "rss_end": {}, "required_met": True}


def _recording_phase(name):
    def phase(self):
        self.calls.append(name)
        self.h.t += EST[name] * 60
        return {"phase": name}
    return phase


for _name in EST:
    if _name != "soak":
        setattr(Recording, "p_" + _name, _recording_phase(_name))


class TestSession(unittest.TestCase):
    def setUp(self):
        self.d = H.tmp_cfg()[1]
        self.host = StubHost()

    def tearDown(self):
        H.cleanup(self.d)

    def session(self, end_min: float, cls=Recording) -> G.Session:
        s = cls(self.d / "work", self.host, end_min * 60, self.d / "sealed.jsonl", self.d / "dev.jsonl", self.d, self.d,
                self.d, REPO)
        s.calls = []
        return s

    def test_9_phase_order_when_the_plan_fits(self):
        s = self.session(G.plan_minutes() + 5)
        summary = s.run()
        self.assertEqual([c for c in s.calls if not c.startswith("loadrun")],
                         ["preflight", "install", "start", "egress", "regress_dev", "regress_sealed", "drills", "load", "log"])
        self.assertIn("loadrun:soak:30.0", s.calls)  # the real soak phase, not cut
        self.assertTrue(all(v == "complete" for v in summary["phases"].values()))
        self.assertTrue(all((s.pub / p / "COMPLETE").exists() for p in EST))

    def test_9_deadline_cuts_the_late_phases_and_the_soak_but_keeps_the_log(self):
        s = self.session(106)  # 84 min to the end of the regression; 22 left: drills / load do not fit, soak gets 10
        summary = s.run()
        self.assertEqual(summary["phases"]["drills"], "cut: deadline")
        self.assertEqual(summary["phases"]["load"], "cut: deadline")
        self.assertIn("loadrun:soak:10.0", s.calls)
        self.assertEqual(s.calls[-1], "log")
        self.assertLessEqual(self.host.t, 106 * 60)
        r = json.loads((s.pub / "soak" / "result.json").read_text())
        self.assertEqual((r["minutes"], r["cut"]), (10.0, True))

    def test_9_resume_skips_completed_phases(self):
        s = self.session(G.plan_minutes() + 5)
        for p in ("preflight", "install", "start", "egress"):
            (s.pub / p).mkdir(parents=True)
            (s.pub / p / "COMPLETE").touch()
        summary = s.run()
        self.assertEqual(s.calls[0], "regress_dev")
        self.assertEqual(summary["phases"]["install"], "complete (earlier run)")

    def test_host_a_phase_completed_by_another_commit_runs_again(self):
        s = self.session(G.plan_minutes() + 5)
        s.commit = lambda: "new"  # not a file under s.src: that is the repository itself
        for p, commit in (("preflight", "old"), ("install", "new")):
            (s.pub / p).mkdir(parents=True)
            (s.pub / p / "COMPLETE").write_text(commit + "\n")
        self.assertEqual((s.done("preflight"), s.done("install")), (False, True))

    def test_9_fatal_failure_stops_and_the_traceback_stays_private(self):
        class Failing(Recording):
            def p_install(self):
                raise RuntimeError("SECRET question text 額定電流")
        s = self.session(G.plan_minutes() + 5, Failing)
        summary = s.run()
        self.assertEqual(summary["phases"]["install"], "failed (RuntimeError)")
        self.assertNotIn("start", summary["phases"])
        self.assertEqual(s.calls, ["preflight"])
        public = "".join(p.read_text() for p in s.pub.rglob("*") if p.is_file())
        self.assertNotIn("SECRET", public)
        self.assertIn("SECRET", (s.priv / "driver.err").read_text())

    def test_9_fatal_phase_cut_by_the_deadline_stops(self):
        summary = self.session(20).run()  # install (25) cannot fit: nothing after it runs
        self.assertEqual(summary["phases"]["install"], "cut: deadline")
        self.assertEqual(list(summary["phases"]), ["preflight", "install"])

    def test_9b_regression_resumes_by_id_relogs_once_and_keeps_text_out_of_public(self):
        qs = [{"id": f"q{i}", "question": f"SEALEDTEXT {i}"} for i in range(4)]
        self.d.joinpath("sealed.jsonl").write_text("".join(json.dumps(q) + "\n" for q in qs))
        s = self.session(G.plan_minutes(), G.Session)
        (s.sealed / "answers.jsonl").write_text(json.dumps({"id": "q0", "http_status": 200, "status": "answer"}) + "\n")
        asked, logins = [], []

        class C:
            def __init__(self, first401):
                self.first401 = first401

            def post(self, path, json=None, **kw):
                asked.append(json["question"])
                if self.first401 and json["question"].endswith("2"):
                    self.first401 = False
                    return SimpleNamespace(status_code=401, json=lambda: {"error": "login"})
                return SimpleNamespace(status_code=200, json=lambda q=json["question"]: {
                    "status": "answer", "reply": "R " + q[-1], "claims": [], "request_id": "rid-" + q[-1], "question": q})
        s.client = lambda user: (logins.append(user), C(not logins[1:]))[1]
        self.host.asd_out = json.dumps({"rid-1": ["c1"], "rid-2": ["c2", "L00007"]})  # rid-3's record not found
        res = s.p_regress_sealed()
        self.assertEqual(asked, ["SEALEDTEXT 1", "SEALEDTEXT 2", "SEALEDTEXT 2", "SEALEDTEXT 3"])
        self.assertEqual(len(logins), 2)
        self.assertEqual((res["answered_rows"], res["complete"], res["http"]), (4, True, {"200": 4}))
        got = G.rows(s.sealed / "answers.jsonl")
        self.assertEqual([r["id"] for r in got], ["q0", "q1", "q2", "q3"])
        self.assertEqual(got[2]["reply"], "R 2")
        # Fable 11-11 (9b): chunk ids of each request record, read as the service user; null when not found (q0: none)
        self.assertEqual([r["chunk_ids"] for r in got], [None, ["c1"], ["c2", "L00007"], None])
        self.assertEqual(res["chunk_ids_missing"], 2)
        reads = [c for c in self.host.cmds if c[:2] == ["asd", "-c"]]
        self.assertEqual(len(reads), 1)
        self.assertEqual(json.loads(reads[0][-1].removeprefix("input=")), ["rid-1", "rid-2", "rid-3"])
        public = "".join(p.read_text() for p in s.pub.rglob("*") if p.is_file())
        self.assertNotIn("SEALEDTEXT", json.dumps(res) + (s.sealed / "counts.json").read_text() + public)

    def test_9b_answers_are_bound_to_the_commit(self):
        qs = [{"id": f"q{i}", "question": f"SEALEDTEXT {i}"} for i in range(3)]
        self.d.joinpath("sealed.jsonl").write_text("".join(json.dumps(q) + "\n" for q in qs))
        s = self.session(G.plan_minutes(), G.Session)
        s.commit = lambda: "newcommit99"  # not a file under s.src: that is the repository itself
        ans = s.sealed / "answers.jsonl"
        asked = []

        class C:
            def post(self, path, json=None, **kw):
                asked.append(json["question"][-1])
                return SimpleNamespace(status_code=200, json=lambda: {"status": "answer", "reply": "R", "request_id": None})
        s.client = lambda user: C()
        # another commit's file is set aside whole, then every question is asked
        ans.write_text(json.dumps({"id": "q0", "status": "answer", "commit": "oldcommit12"}) + "\n")
        s.regress(s.sealed_q, ans)
        self.assertEqual(asked, ["0", "1", "2"])
        self.assertEqual(G.rows(s.sealed / "answers.jsonl.oldcomm"), [{"id": "q0", "status": "answer", "commit": "oldcommit12"}])
        self.assertEqual({r["commit"] for r in G.rows(ans)}, {"newcommit99"})
        self.assertEqual([r.get("chunk_ids", "absent") for r in G.rows(ans)], [None] * 3)  # no request id: null, no read
        self.assertFalse([c for c in self.host.cmds if c[:2] == ["asd", "-c"]])
        log = (s.pub / "job.log").read_text()
        self.assertIn("answers.jsonl is from another commit, set aside as answers.jsonl.oldcomm", log)
        self.assertNotIn("SEALEDTEXT", log)
        # the same commit resumes by id: nothing is set aside, only the missing question is asked
        ans.write_text("".join(x for x in ans.read_text().splitlines(True) if '"q1"' not in x))
        asked.clear()
        s.regress(s.sealed_q, ans)
        self.assertEqual(asked, ["1"])
        self.assertEqual(sorted(p.name for p in s.sealed.iterdir()), ["answers.jsonl", "answers.jsonl.oldcomm"])
        # rows written before rows carried a commit are set aside as "nocommit"
        ans.write_text(json.dumps({"id": "q0"}) + "\n")
        asked.clear()
        s.regress(s.sealed_q, ans)
        self.assertEqual(asked, ["0", "1", "2"])
        self.assertTrue((s.sealed / "answers.jsonl.nocommit").exists())

    def test_9_launch_check_against_21_30(self):
        plan = G.plan_minutes()
        early = dt.datetime(2026, 11, 11, 21, 30, tzinfo=TZ) - dt.timedelta(minutes=plan + 1)
        late = dt.datetime(2026, 11, 11, 21, 30, tzinfo=TZ) - dt.timedelta(minutes=plan - 1)
        self.assertTrue(G.launch_check(early)[0])
        self.assertFalse(G.launch_check(late)[0])
        self.assertTrue(G.launch_check(late, plan_min=plan - 5)[0])  # an explicitly shorter plan
        r = subprocess.run(["python3", str(REPO / "gpu_prod1.py"), "check-launch", "--now", late.isoformat()],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(G.at_today("21:15", early).strftime("%H:%M"), "21:15")


class ShellHost(StubHost):
    """The host phases against the fake-engine shell: HTTP goes to the t48 app, commands get scripted outputs."""

    def __init__(self, svc):
        super().__init__()
        self.svc = svc

    def now(self):
        return time.time()

    def sleep(self, s):
        pass

    def client(self, base=None):
        return TestClient(self.svc.app, base_url="https://testserver")

    current = "rid-main"

    def current_release(self):
        return self.current

    def run(self, cmd, input=None, timeout=None, cwd=None, check=True):
        self.cmds.append(list(cmd))
        s = " ".join(cmd)
        if "deploy.release switch" in s:
            self.current = cmd[-1]
        out = ('{"public": "blocked", "loopback": "ok"}' if "socket.create_connection" in s else
               '{"files_scanned": 3, "entries_of_the_request": 1, "fields_left": [], "passed": true}'
               if "entries_of_the_request" in s else gpu_out(cmd) if cmd[0] == "nvidia-smi" else
               '{"ok": true, "n_records": 9} 0 errors' if "dexrag-ctl verify" in s else
               '{"release_id_ok": true, "access_levels_ok": true, "pins_ok": true, "pin_errors": []}' if "release verify" in s else
               "drill-rid" if "release build" in s else "0")
        return SimpleNamespace(stdout=out + "\n", returncode=0)

    def asd(self, *args, **kw):
        if args[0] == "-c":  # a script as the service user: runs for real against the shell's log store
            self.cmds.append(["asd", *args[:2]])
            return subprocess.run([sys.executable, *args], input=kw.get("input"), capture_output=True, text=True, check=True,
                                  cwd=REPO, env=os.environ | {"DEXRAG_STATE": str(self.svc.cfg.state)})
        return self.run(["asd", *args], **kw)

    def asd_bg(self, limit_s, *args):
        self.cmds.append(["asd_bg", *args])
        return SimpleNamespace(poll=lambda: 0, returncode=0, stdout=io.StringIO('{"targets": 2}\n'))

    def reap(self, p):
        return p.stdout.read()


class TestHostPhasesSmoke(unittest.TestCase):
    """Runs start, egress, regression, drills, load, soak and log end to end against ShellHost (no assertion on the
    drill outcomes: the fake engine cannot lose its LLM); preflight and install need the GPU host."""

    @linux_host
    def test_9_host_phases_run_to_completion_on_the_shell(self):
        users = [(u, "staff", "L3") for u in G.USERS]
        svc = H.T48Service(FakeEngine(), resolve=fake_resolve, accounts=users, depth=8)
        d = H.tmp_cfg()[1]
        try:
            (d / "dev.jsonl").write_text("".join(json.dumps({"id": f"d{i}", "question": f"M1 q{i}"}) + "\n" for i in range(14)))
            (d / "sealed.jsonl").write_text("".join(json.dumps({"id": f"s{i}", "question": f"M1 s{i}"}) + "\n" for i in range(3)))
            s = G.Session(d / "work", ShellHost(svc), time.time() + 3600, d / "sealed.jsonl", d / "dev.jsonl", d, d, d, REPO)
            (s.priv / "creds.json").write_text(json.dumps(svc.pw))
            (s.priv / "release_id").write_text("rid-main")
            s.conf_path.write_text('{"web_port": 8800}')
            for p in ("preflight", "install"):
                (s.pub / p).mkdir(parents=True)
                (s.pub / p / "COMPLETE").touch()
            with mock.patch.object(G, "LOAD_STEPS", ((1, 0.01), (2, 0.01))), mock.patch.object(G, "MIXED", (1, 1, 0.01)), \
                    mock.patch.object(G, "SOAK", (2, 0.01)), mock.patch.object(G, "LOG_RESERVE_MIN", 0), \
                    mock.patch.object(G, "OPT", d):
                summary = s.run()
            self.assertEqual({k: v for k, v in summary["phases"].items() if not v.startswith("complete")}, {})
            res = {p: json.loads((s.pub / p / "result.json").read_text()) for p in ("egress", "regress_dev", "drills", "log")}
            self.assertTrue(res["egress"]["passed"])
            self.assertEqual((res["regress_dev"]["answered_rows"], res["regress_dev"]["http"]), (14, {"200": 14}))
            self.assertEqual(len(G.rows(s.sealed / "answers.jsonl")), 3)
            # 9b chunk ids: the read script against the shell's real request log equals each request's record
            recs = {x["request_id"]: x["chunk_ids"] for x in svc.records() if x.get("kind") == "request"}
            for f in (s.pub / "dev" / "answers.jsonl", s.sealed / "answers.jsonl"):
                got = G.rows(f)
                self.assertTrue(all(r["chunk_ids"] for r in got))
                self.assertEqual([r["chunk_ids"] for r in got], [recs[r["request_id"]] for r in got])
            self.assertEqual((res["regress_dev"]["chunk_ids_missing"], json.loads((s.sealed / "counts.json").read_text())
                              ["chunk_ids_missing"]), (0, 0))
            self.assertEqual(res["drills"]["over_budget"]["drill_release"], "drill-rid")
            self.assertTrue(res["log"]["passed"])
            self.assertTrue((s.pub / "load" / "mixed.json").exists())
            cmds = [" ".join(c) for c in s.h.cmds]
            self.assertTrue(any("systemctl stop dexmart-rag-vllm.service" in c for c in cmds))
            self.assertTrue(any("systemctl kill --kill-whom=main -s KILL dexmart-rag-worker@L3.service" in c for c in cmds))
            self.assertTrue(any(c.startswith("asd -m deploy.release switch rid-main") for c in cmds))  # back on the session release
            public = "".join(p.read_text() for p in s.pub.rglob("*") if p.is_file())
            self.assertNotIn("M1 s", public)  # no question of the sealed set in a fetched file
        finally:
            svc.close()
            H.cleanup(d)


class TestLoadT48(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "The deploy worker requires AF_UNIX")
    def test_9d_load_against_the_shell_counts_and_checks(self):
        svc = H.T48Service(FakeEngine(), resolve=fake_resolve, accounts=(("u0", "staff", "L3"), ("u1", "staff", "L3")),
                           t48=H.HR_OFF)  # t48_load sends general / think
        try:
            mk = lambda: TestClient(svc.app, base_url="https://testserver")  # noqa: E731
            out = load.t48_load(mk, [("u0", svc.pw["u0"]), ("u1", svc.pw["u1"])], 0.02, ["M1", " M1 CLAIMS "],
                                ["M1"], think_users=1, rss=lambda: {"web": 1})
            self.assertGreater(out["requests"], 2)
            self.assertEqual(set(out["modes"]), {"general", "think"})
            self.assertEqual((out["mixups"], out["error_internal"], out["missing_request_id"]), (0, 0, 0))
            self.assertTrue(out["required_met"])
            self.assertEqual(out["rss_start"], {"web": 1})
            one = load.t48_load(mk, [("u0", svc.pw["u0"])], 0.01, ["M1"], rss=dict)
            self.assertIn("p95_le_15s_at_1_user", one["required"])
        finally:
            svc.close()

    @unittest.skipIf(os.name == "nt", "The deploy worker requires AF_UNIX")
    def test_h1_load_on_a_hand_off_release_sends_auto_and_judges_its_latency(self):
        eng = FakeEngine()
        svc = H.T48Service(eng, resolve=fake_resolve, accounts=(("u0", "staff", "L3"), ("u1", "staff", "L3")))
        try:
            mk = lambda: TestClient(svc.app, base_url="https://testserver")  # noqa: E731
            two = [("u0", svc.pw["u0"]), ("u1", svc.pw["u1"])]
            out = load.t48_load(mk, two, 0.02, ["M1"], ["EC550"], think_users=1, rss=dict)
            self.assertEqual((set(out["modes"]), out["modes"]["auto"]["http"]), ({"auto"}, {200: out["requests"]}))
            self.assertEqual({q for q, _ in eng.calls}, {"M1", "EC550"})  # the think users keep their question set
            self.assertEqual({m for _, m in eng.calls}, {None})
            one = load.t48_load(mk, two[:1], 0.01, ["M1"], rss=dict)
            self.assertTrue(one["required"]["p95_le_15s_at_1_user"])
            with mock.patch.object(load, "pct", lambda xs, p: 15.1):
                slow = load.t48_load(mk, two[:1], 0.01, ["M1"], rss=dict)
            self.assertFalse(slow["required"]["p95_le_15s_at_1_user"] or slow["required_met"])
        finally:
            svc.close()

    @unittest.skipIf(os.name == "nt", "The deploy worker requires AF_UNIX")
    def test_9d_a_reply_for_another_question_is_a_mixup(self):
        svc = H.T48Service(FakeEngine(), resolve=lambda q, state, engine: "M1 somebody else's question",
                           t48=H.HR_OFF)
        try:
            out = load.t48_load(lambda: TestClient(svc.app, base_url="https://testserver"), [("u0", svc.pw["u0"])], 0.01,
                                ["M1"], rss=dict)
            self.assertGreater(out["mixups"], 0)
            self.assertFalse(out["required_met"])
        finally:
            svc.close()


class TestWorkerDrain(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "The deploy worker requires AF_UNIX")
    def test_9_stop_lets_the_running_job_finish_before_the_queue_drains(self):
        cfg, d = H.tmp_cfg()
        gate, started = threading.Event(), threading.Event()

        class Slow:
            mode = "t48"

            def warmup(self):
                pass

            def run_request(self, req):
                started.set()
                gate.wait(10)
                return {"reply": {"status": "answer"}, "question": req["question"]}
        w = worker.Worker("L3", Slow, cfg.socket("L3"), 4, "t48")
        w.start()
        serving = threading.Thread(target=w.serve, daemon=True)
        serving.start()
        try:
            for _ in range(100):
                if cfg.socket("L3").exists():
                    break
                time.sleep(0.05)
            box = {}
            t = threading.Thread(target=lambda: box.update(r=worker.ask(cfg.socket("L3"), {
                "op": "ask", "request_id": "r1", "question": "q", "mode": "general", "deadline": time.time() + 30}, timeout=30)))
            t.start()
            self.assertTrue(started.wait(10))
            w.stop()  # what SIGTERM does on t48
            serving.join(5)
            self.assertFalse(serving.is_alive())
            drained = threading.Thread(target=w.q.join, daemon=True)
            drained.start()
            drained.join(0.5)
            self.assertTrue(drained.is_alive())  # the running job holds the drain
            gate.set()
            drained.join(10)
            t.join(10)
            self.assertFalse(drained.is_alive())
            self.assertEqual(box["r"]["status"], "ok")
        finally:
            gate.set()
            H.cleanup(d)


class TestInstallAndScripts(unittest.TestCase):
    def unit(self, name: str) -> str:
        return (REPO / "deploy" / "install" / "t48" / name).read_text()

    def test_9_t48_units(self):
        w, v = self.unit("dexmart-rag-worker@.service"), self.unit("dexmart-rag-vllm.service")
        for u in (w, v):
            self.assertNotIn("PrivateNetwork", u)
            self.assertIn("RestrictAddressFamilies=AF_UNIX AF_INET", u)
            self.assertIn("DeviceAllow=/dev/nvidia0 rw", u)
            self.assertIn("Restart=on-failure", u)
            self.assertIn("ProtectHome=yes", u)
            self.assertIn("User=dexrag", u)
            self.assertNotIn("/home/", u)
        self.assertNotIn("ExecStartPre", w)  # no window / iGPU / memory start gate
        self.assertNotIn("render", w)
        self.assertGreaterEqual(int(w.split("TimeoutStopSec=")[1].split()[0]), 240)  # the think budget
        self.assertIn("ExecStart=/opt/dexmart-rag/venv-llm/bin/python -m deploy.worker", w)
        self.assertIn("--host 127.0.0.1 --port 8000 $VLLM_ARGS", v)
        self.assertIn("EnvironmentFile=/etc/dexmart-rag-vllm.env", v)

    @linux_host
    def test_9_install_sh_syntax_dry_run_and_search_path_kept(self):
        sh = REPO / "deploy" / "install" / "install.sh"
        self.assertEqual(subprocess.run(["bash", "-n", str(sh)]).returncode, 0)
        d = H.tmp_cfg()[1]
        try:
            conf = d / "c.json"
            conf.write_text("{}")
            (d / "venv" / "bin").mkdir(parents=True)
            (d / "venv" / "bin" / "python").symlink_to("/usr/bin/python3")
            r = subprocess.run(["bash", str(sh), "--dry-run", "--backend", "t48", "--t48-config", str(conf), "--llm-venv",
                                str(d / "venv"), "--hf-from", str(d), "--host", "localhost", "--ip", "127.0.0.1",
                                "--subnet", "127.0.0.1/32"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            for s in ("no render group", "deploy.release.T48_CODE", "venv-llm.freeze.txt", "warm load",
                      "not enabled at boot"):
                self.assertIn(s, r.stdout)
            r = subprocess.run(["bash", str(sh), "--dry-run", "--backend", "t48"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("t48 needs", r.stderr)
        finally:
            H.cleanup(d)
        text = sh.read_text()
        for line in ('"$VENV/bin/pip" install --require-hashes -r "$APP/deploy/requirements-deploy.txt"',
                     '(cd "$APP" && asd "$PY" -m deploy.tiers build)', "dexmart-rag-worker-start.timer",
                     'srcd="/home/$OPERATOR/.cache/huggingface/hub/models--$repo"'):
            self.assertIn(line, text)  # the search path is unchanged

    @linux_host
    def test_rb2_install_refuses_a_dirty_engine_tree_or_a_copy_without_its_commit(self):
        d = H.tmp_cfg()[1]
        try:
            src = d / "src"
            (src / "deploy").mkdir(parents=True)
            for f in ("__init__.py", "config.py", "release.py"):
                (src / "deploy" / f).write_bytes((REPO / "deploy" / f).read_bytes())
            (src / "reason.py").write_text("X = 1\n")
            git = ["git", "-C", str(src), "-c", "user.email=t@t", "-c", "user.name=t"]
            subprocess.run(git[:3] + ["init", "-q"], check=True)
            subprocess.run(git + ["add", "-A"], check=True)
            subprocess.run(git + ["commit", "-qm", "c"], check=True)
            conf = d / "c.json"
            conf.write_text("{}")
            (d / "venv" / "bin").mkdir(parents=True)
            (d / "venv" / "bin" / "python").symlink_to("/usr/bin/python3")
            run = lambda s: subprocess.run(["bash", str(REPO / "deploy" / "install" / "install.sh"), "--backend", "t48",  # noqa: E731
                                            "--t48-config", str(conf), "--llm-venv", str(d / "venv"), "--hf-from", str(d),
                                            "--host", "h", "--ip", "127.0.0.1", "--subnet", "127.0.0.1/32", "--src", str(s)],
                                           capture_output=True, text=True)
            self.assertIn("run as root", run(src).stderr)  # clean: passes the check (and stops at the root check here)
            (src / "reason.py").write_text("X = 2\n")
            r = run(src)
            self.assertEqual(r.returncode, 1)
            self.assertIn("uncommitted changes under deploy.release.T48_CODE", r.stderr)
            shutil.rmtree(src / ".git")
            self.assertIn("no deploy/.source_commit", run(src).stderr)
            (src / "deploy" / ".source_commit").write_text("c0ffee\n")
            self.assertIn("run as root", run(src).stderr)
            (src / ".git").write_text("gitdir: /nonexistent\n")  # git fails: refused, not read as a clean tree (fix 1 sweep)
            self.assertIn("git status failed", run(src).stderr)
        finally:
            H.cleanup(d)

    @linux_host
    def test_9_job_scripts_syntax_and_dry_runs(self):
        for name, needle in (("gpu_prod1.sh", "shutdown -h now"), ("prod1_launch.sh", "check-launch"),
                             ("prod1_watch.sh", "fetch")):
            self.assertEqual(subprocess.run(["bash", "-n", str(REPO / name)]).returncode, 0, name)
            r = subprocess.run(["bash", str(REPO / name), "--dry-run"], capture_output=True, text=True, cwd=REPO)
            self.assertEqual(r.returncode, 0, name + r.stderr)
            self.assertIn(needle, r.stdout + (REPO / name).read_text())
        watch = (REPO / "prod1_watch.sh").read_text()
        self.assertNotIn("aws ", watch)  # fetch only: the job stops the host itself
        self.assertFalse([x for x in watch.splitlines() if "ubuntu@127.0.0.1:" in x and "/private" in x])  # never private/
        r = subprocess.run(["bash", str(REPO / "gpu_prod1.sh"), "--dry-run"], capture_output=True, text=True, cwd=REPO)
        self.assertIn('"total_min"', r.stdout)


# --- step (c) fix round -------------------------------------------------------------------------------------------

def tw(h: int, m: int) -> int:
    return int(dt.datetime(2026, 11, 11, h, m, tzinfo=TZ).timestamp())


def stubs(d: Path, **bodies: str) -> dict:
    """Commands on a PATH in front of the system's: each logs '<name> <args>' to $STUB_LOG, then runs its body."""
    b = d / "bin"
    b.mkdir(exist_ok=True)
    for name, body in bodies.items():
        f = b / name
        f.write_text(f'#!/bin/bash\necho "{name} $*" >> "$STUB_LOG"\n{body}\n')
        f.chmod(0o755)
    return {"PATH": f"{b}:/usr/bin:/bin", "STUB_LOG": str(d / "stub.log")}


FAKE_DATE = 'exec /usr/bin/date -d "@$FAKE_NOW" "$@"'


def calls(d: Path, skip=("date", "python3")) -> list[str]:
    f = d / "stub.log"
    return [x for x in f.read_text().splitlines() if x.split()[0] not in skip] if f.exists() else []


class TestFix1SourceCommit(unittest.TestCase):
    """install.sh step 3's own lines, run against temporary directories (the release built from such a copy and its
    start: test_t48.TestItem8Release.test_fix1_a_release_built_in_the_installed_copy_of_a_pack_starts)."""
    step3 = staticmethod(install_step3)

    @unittest.skipIf(os.name == "nt", "install step 3 runs in Bash")
    def test_fix1_a_pack_keeps_its_commit_a_checkout_writes_its_head_a_broken_one_stops(self):
        d = H.tmp_cfg()[1]
        try:
            pack, app = d / "pack", d / "app"
            (pack / "deploy").mkdir(parents=True)
            (pack / "deploy" / ".source_commit").write_text("c1d1241feedc0ffee\n")
            shutil.copytree(pack, app)  # what step 3's rsync leaves (.git excluded)
            r = self.step3(pack, app)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual((app / "deploy" / ".source_commit").read_text(), "c1d1241feedc0ffee\n")
            (app / "deploy" / ".source_commit").write_text("")  # what the old line left: refused, nothing built
            r = self.step3(pack, app)
            self.assertEqual(r.returncode, 1)
            self.assertIn("no commit in", r.stderr)
            (app / "deploy" / ".source_commit").unlink()
            self.assertEqual(self.step3(pack, app).returncode, 1)
            git = ["git", "-C", str(pack), "-c", "user.email=t@t", "-c", "user.name=t"]  # a real checkout: its HEAD
            subprocess.run(git[:3] + ["init", "-q"], check=True)
            subprocess.run(git + ["add", "-A"], check=True)
            subprocess.run(git + ["commit", "-qm", "c"], check=True)
            head = subprocess.run(git[:3] + ["rev-parse", "HEAD"], capture_output=True, text=True).stdout
            r = self.step3(pack, app)
            self.assertEqual((r.returncode, (app / "deploy" / ".source_commit").read_text()), (0, head))
            shutil.rmtree(pack / ".git")
            (pack / ".git").write_text("gitdir: /nonexistent\n")  # a broken checkout: git fails, the install stops
            self.assertEqual(self.step3(pack, app).returncode, 128)
        finally:
            H.cleanup(d)


    @linux_host
    def test_fix1_sweep_install_step5_refuses_a_config_it_cannot_read(self):
        text = (REPO / "deploy" / "install" / "install.sh").read_text().splitlines()
        lines = [x.strip() for x in text if x.strip().startswith(("SNAPS=$(", "[[ $(wc -l <<<\"$SNAPS\")", "die() "))]
        self.assertEqual(len(lines), 3)
        d = H.tmp_cfg()[1]
        try:
            run = lambda conf: subprocess.run(["bash", "-c", "set -euo pipefail\n" + "\n".join(lines), "_"],  # noqa: E731
                                              env=os.environ | {"T48_CONFIG": str(conf)}, capture_output=True, text=True)
            bad = d / "bad.json"
            bad.write_text("{")
            self.assertNotEqual(run(bad).returncode, 0)  # with `< <(python3 …)` the loop copied nothing and went on
            two = d / "two.json"
            two.write_text(json.dumps({"models": [{"id": "a/b", "revision": "1"}, {"id": "c/d", "revision": "2"}]}))
            self.assertIn("does not name the three models", run(two).stderr)
            three = d / "three.json"
            three.write_text(json.dumps({"models": [{"id": f"a/m{i}", "revision": str(i)} for i in range(3)]}))
            self.assertEqual(run(three).returncode, 0)
        finally:
            H.cleanup(d)


class TestFix2To5JobShell(unittest.TestCase):
    """gpu_prod1.sh itself, with sudo / sleep / timeout / date as logging stubs."""

    def setUp(self):
        self.d = H.tmp_cfg()[1]
        self.root = self.d / "prod1"
        (self.root / "pack").mkdir(parents=True)
        self.env = os.environ | stubs(
            self.d, sudo='[ "$*" = "systemctl stop dexmart-demo" ] && exit "${STOP_RC:-0}"; exit 0',
            systemctl='echo "${DEMO_LOADSTATE:-not-found}"',  # host_facts 2026-11-11: no dexmart-demo unit
            sleep="",  # the bounded restore runs the pack's restore script; every other timeout is the driver
            timeout='case "$*" in *gpu_restore_2997be4.sh*) shift 3; exec "$@";; esac; exit "${TIMEOUT_RC:-0}"',
            date=FAKE_DATE) | {"PROD1_ROOT": str(self.root)}
        restore = self.root / "pack" / "gpu_restore_2997be4.sh"  # the pack's own copy; tested by TestHostFix1Restore
        restore.write_text('echo "restore $*" >> "$STUB_LOG"; echo "restore 2997be4: present"; exit "${RESTORE_RC:-0}"\n')
        self.sealed = self.d / "s.jsonl"
        self.sealed.write_text('{"id": "a"}\n')
        self.pub = self.root / "out" / "public"

    def tearDown(self):
        H.cleanup(self.d)

    def job(self, sealed=None, now=(18, 0), args=(), **env):
        (self.d / "stub.log").unlink(missing_ok=True)
        return subprocess.run(["bash", str(REPO / "gpu_prod1.sh"), str(sealed or self.sealed), *args], cwd=self.root / "pack",
                              env=self.env | {"FAKE_NOW": str(tw(*now))} | env, capture_output=True, text=True, timeout=60)

    def done(self) -> dict:
        return json.loads((self.pub / "DONE").read_text())

    def jc(self) -> list:
        """The job's calls without the line of the bounded-restore wrapper (asserted on its own)."""
        return [x for x in calls(self.d) if "gpu_restore_2997be4.sh" not in x]

    @linux_host
    def test_host_review_the_restore_is_bounded_and_the_limit_is_taken_after_it(self):
        self.assertEqual(self.job().returncode, 0)
        c = calls(self.d)
        self.assertEqual(c[1], "timeout --signal=TERM --kill-after=30s 600s bash gpu_restore_2997be4.sh "
                               "/home/ubuntu/demo_2997be4_upload/mvp3_job_demo_2997be4.tgz /home/ubuntu/rag")
        text = (REPO / "gpu_prod1.sh").read_text()
        self.assertGreater(text.rindex("LIMIT=$(( 21*3600"), text.index("gpu_restore_2997be4.sh \\"))  # recomputed after it

    @linux_host
    def test_fix2_4_5_the_job_stops_the_demo_waits_for_the_watcher_and_shuts_down_now(self):
        r = self.job()
        self.assertEqual(r.returncode, 0, r.stderr)
        c = self.jc()
        self.assertEqual(c[:2], ["systemctl show -p LoadState --value dexmart-demo",  # not found: nothing to stop
                                 "restore /home/ubuntu/demo_2997be4_upload/mvp3_job_demo_2997be4.tgz /home/ubuntu/rag"])
        self.assertTrue(c[2].startswith("timeout --signal=TERM --kill-after=60s 11700s "), c[2])  # 18:00: the 3h15m cap
        self.assertEqual(c[3:], ["sleep 150", "sudo shutdown -h now"])  # DONE first, two watcher rounds, then at once
        self.assertIn("restore 2997be4: present", (self.pub / "job.log").read_text())
        self.assertEqual((self.done()["session"], self.done()["exit_status"]), ((self.pub / "STARTED").read_text().strip(), 0))
        self.assertNotIn("+5", (REPO / "gpu_prod1.sh").read_text())  # no scheduled shutdown (its nologin blocks ssh)
        self.job(now=(20, 0), TIMEOUT_RC="124")
        self.assertTrue(self.jc()[2].startswith("timeout --signal=TERM --kill-after=60s 5190s "))  # 21:30 - 210 s
        self.assertEqual((self.done()["exit_status"], self.jc()[-1]), (124, "sudo shutdown -h now"))

    @linux_host
    def test_fix4_5_refusals_write_done_and_shut_down_without_touching_the_demo(self):
        for sealed, now, args, msg in ((self.d / "missing.jsonl", (18, 0), (), "sealed question file missing"),
                                       (None, (21, 21), (), "less than 10 min before 21:30"),
                                       (None, (18, 0), ("21:20",), "21:15 at the latest")):
            with self.subTest(msg=msg):
                r = self.job(sealed, now, args)
                self.assertEqual(r.returncode, 1)
                self.assertEqual(calls(self.d), ["sleep 150", "sudo shutdown -h now"])
                self.assertEqual(self.done()["exit_status"], 1)
                self.assertIn(msg, (self.pub / "job.log").read_text())

    @linux_host
    def test_host_fix2_3_a_demo_unit_that_exists_is_stopped_and_a_failed_stop_or_restore_ends_the_session(self):
        r = self.job(DEMO_LOADSTATE="loaded")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.jc()[1:3], ["sudo systemctl stop dexmart-demo",
                                              "restore /home/ubuntu/demo_2997be4_upload/mvp3_job_demo_2997be4.tgz /home/ubuntu/rag"])
        for env, last in (({"DEMO_LOADSTATE": "loaded", "STOP_RC": "1"}, "sudo systemctl stop dexmart-demo"),
                          ({"RESTORE_RC": "1"}, "restore /home/ubuntu/demo_2997be4_upload/mvp3_job_demo_2997be4.tgz /home/ubuntu/rag")):
            with self.subTest(env=env):
                r = self.job(**env)
                self.assertNotEqual(r.returncode, 0)
                c = self.jc()
                self.assertEqual(c[-3:], [last, "sleep 150", "sudo shutdown -h now"])  # nothing runs on a half host
                self.assertFalse([x for x in c if x.startswith("timeout")])
                self.assertNotEqual(self.done()["exit_status"], 0)

    @linux_host
    def test_fix4_a_second_start_leaves_the_running_job_alone(self):
        (self.root / "out" / "private").mkdir(parents=True)
        fd = os.open(self.root / "out" / "private" / "job.lock", os.O_CREAT | os.O_WRONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            for sealed in (None, self.d / "missing.jsonl"):  # the lock is checked before anything else can refuse
                r = self.job(sealed)
                self.assertEqual(r.returncode, 1)
                self.assertEqual(calls(self.d), [])  # no DEMO stop, no shutdown under the running job
                self.assertFalse((self.pub / "DONE").exists())
                self.assertIn("a job is already running", (self.pub / "job.log").read_text())
        finally:
            os.close(fd)


class TestFix4Launcher(unittest.TestCase):
    @linux_host
    def test_fix4_the_launcher_checks_uploads_and_unpacks_before_the_job_and_never_stops_the_demo(self):
        d = H.tmp_cfg()[1]
        try:
            env = os.environ | stubs(d, ssh='case "$*" in *"test -s"*) exit "${SSH_TEST_RC:-0}";; esac', scp="", setsid="",
                                     python3='[ "$2" = check-launch ] && exit 0; exec /usr/bin/python3 "$@"') | {
                "PROD1_TMP": str(d / "tmp")}
            head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
            run = lambda **e: subprocess.run(["bash", str(REPO / "prod1_launch.sh"), head, "/home/ubuntu/prod1/s206.jsonl"],  # noqa: E731
                                             env=env | e, capture_output=True, text=True, timeout=300)
            r = run(SSH_TEST_RC="1")
            self.assertEqual(r.returncode, 1)
            self.assertIn("not on the host", r.stdout)
            self.assertEqual([x.split()[0] for x in calls(d)], ["ssh"])  # nothing uploaded, nothing started
            (d / "stub.log").unlink()
            r = run()
            self.assertEqual(r.returncode, 0, r.stderr)
            for _ in range(50):  # the watcher is started in the background
                if len(calls(d)) == 4:
                    break
                time.sleep(0.1)
            c = calls(d)
            self.assertEqual([x.split()[0] for x in c], ["ssh", "scp", "ssh", "setsid"])
            self.assertIn("test -s '/home/ubuntu/prod1/s206.jsonl'", c[0])
            self.assertLess(c[2].index("flock -n out/private/job.lock true"), c[2].index("rm -rf pack"))  # never under a job
            self.assertLess(c[2].index("tar xzf"), c[2].index("bash gpu_prod1.sh"))
            self.assertTrue(c[2].startswith("ssh -p 2222") and "set -e;" in c[2])
            self.assertFalse([x for x in c if "dexmart-demo" in x])  # the job stops it, under its shutdown trap
            import tarfile
            with tarfile.open(d / "tmp" / f"pack-{head}.tar.gz") as t:
                self.assertEqual(t.extractfile("deploy/.source_commit").read().decode().strip(), head)
        finally:
            H.cleanup(d)


class TestFix6And10Watcher(unittest.TestCase):
    def setUp(self):
        self.d = H.tmp_cfg()[1]
        self.host = self.d / "host"
        for x in ("public", "sealed"):
            (self.host / x).mkdir(parents=True)
        self.out = self.d / "local"
        rsync = ('[ -n "${RSYNC_HOLD:-}" ] && { touch "$RSYNC_HOLD"; /usr/bin/sleep 30; }\n'
                 'src="${@: -2:1}"; dst="${@: -1}"\n'
                 'case "$src" in *public/) cp -a "$FAKE_HOST/public/." "$dst";; *sealed/) cp -a "$FAKE_HOST/sealed/." "$dst";; esac')
        sleep = ('[ -n "${DONE_ON_SLEEP:-}" ] && printf \'{"session":"%s"}\\n\' "$(cat "$FAKE_HOST/public/STARTED")" '
                 '> "$FAKE_HOST/public/DONE"; exit 0')
        self.env = os.environ | stubs(self.d, rsync=rsync, sleep=sleep, date=FAKE_DATE) | {
            "FAKE_HOST": str(self.host), "FAKE_NOW": str(tw(19, 0)), "PROD1_LOCAL": str(self.out),
            "PROD1_SEALED_OUT": str(self.d / "sealed-out")}

    def tearDown(self):
        H.cleanup(self.d)

    def watch(self, **env):
        return subprocess.run(["bash", str(REPO / "prod1_watch.sh")], env=self.env | env, capture_output=True, text=True,
                              timeout=60)

    @linux_host
    def test_fix6_a_done_of_an_earlier_session_does_not_end_the_watcher(self):
        self.out.mkdir()
        (self.out / "DONE").write_text('{"session":"20261110T180000-11","exit_status":0}\n')  # left by the last session
        (self.host / "public" / "STARTED").write_text("20261111T180000-22\n")
        (self.host / "public" / "job.log").write_text("preflight: start\n")
        r = self.watch(DONE_ON_SLEEP="1")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(calls(self.d).count("sleep 60"), 1)  # one more round: the fetch that brought this DONE
        self.assertEqual(json.loads((self.out / "DONE").read_text())["session"], "20261111T180000-22")
        self.assertIn("DONE fetched", (self.out / "watch.log").read_text())

    @linux_host
    def test_fix10_a_killed_watcher_does_not_block_the_next_one(self):
        (self.host / "public" / "STARTED").write_text("s1\n")
        (self.host / "public" / "DONE").write_text('{"session":"s1"}\n')
        hold = self.d / "holding"
        first = subprocess.Popen(["bash", str(REPO / "prod1_watch.sh")], env=self.env | {"RSYNC_HOLD": str(hold)},
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            for _ in range(100):
                if hold.exists():
                    break
                time.sleep(0.1)
            self.assertTrue(hold.exists())
            r = self.watch()
            self.assertEqual((r.returncode, r.stdout.strip()), (1, "prod1 watcher already running"))  # a live one holds it
            os.kill(first.pid, signal.SIGKILL)  # kill -9: no exit trap runs; its rsync child is still running
            first.wait(10)
            r = self.watch()
            self.assertEqual(r.returncode, 0, r.stdout)
        finally:
            try:
                os.killpg(first.pid, signal.SIGKILL)
            except OSError:
                pass


class TestFix3Resume(unittest.TestCase):
    def setUp(self):
        self.d = H.tmp_cfg()[1]

    def tearDown(self):
        H.cleanup(self.d)

    def session(self, host, done=(), work="work"):
        s = Recording(self.d / work, host, (G.plan_minutes() + 5) * 60, self.d / "s.jsonl", self.d / "d.jsonl", self.d,
                      self.d, self.d, REPO)
        s.calls = []
        for p in done:
            (s.pub / p).mkdir(parents=True, exist_ok=True)
            (s.pub / p / "COMPLETE").touch()
        return s

    def test_fix3_every_run_checks_the_host_and_a_resume_starts_the_units_first(self):
        h = StubHost()
        s = self.session(h, ("preflight", "install", "start", "egress"))
        summary = s.run()
        cmds = [" ".join(c) for c in h.cmds]
        self.assertEqual(cmds[:3], ["systemctl is-active dexmart-demo",
                                    "nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv,noheader,nounits",
                                    "nvidia-smi --query-gpu=memory.total,memory.free --format=csv,noheader,nounits"])
        self.assertIn("nft -f /etc/nftables.d/dexmart-rag.nft", cmds[3])  # the egress rule does not survive the reboot
        self.assertEqual(cmds[4], "sudo systemctl start " + " ".join(G.UNITS))
        self.assertEqual((s.calls[0], summary["resumed_ready_after_s"]), ("regress_dev", 0))
        h2 = StubHost()
        self.session(h2, work="work2").run()  # a first run: the same host checks, the install starts the units
        self.assertEqual([" ".join(c) for c in h2.cmds][0], "systemctl is-active dexmart-demo")
        self.assertFalse([c for c in h2.cmds if c[:3] == ["sudo", "systemctl", "start"] and G.UNITS[0] in c])

    def test_fix3_a_resume_with_the_demo_running_stops_before_any_phase(self):
        class DemoUp(StubHost):
            def run(self, cmd, **kw):
                r = super().run(cmd, **kw)
                return SimpleNamespace(stdout="active\n", returncode=0) if "is-active" in cmd else r
        s = self.session(DemoUp(), ("preflight", "install"))
        summary = s.run()
        self.assertEqual(summary["phases"], {"host": "failed (Refused: dexmart-demo is running)"})
        self.assertEqual(s.calls, [])
        self.assertIn("dexmart-demo is running", (s.pub / "job.log").read_text())


class TestFix5Kill(unittest.TestCase):
    def setUp(self):
        self.d = H.tmp_cfg()[1]
        self.h = G.Host(REPO, self.d)

    def tearDown(self):
        H.cleanup(self.d)

    def gone(self, pid: int) -> bool:
        for _ in range(50):
            try:
                if Path(f"/proc/{pid}/stat").read_text().split(")")[1].split()[0] == "Z":
                    return True
            except OSError:
                return True
            time.sleep(0.1)
        return False

    @linux_host
    def test_fix5_a_hung_command_is_killed_with_its_children(self):
        pidf = self.d / "pid"
        t0 = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            self.h.run(["bash", "-c", f"sleep 300 & echo $! > {pidf}; wait"], timeout=1)
        self.assertLess(time.monotonic() - t0, 20)
        self.assertTrue(self.gone(int(pidf.read_text())))  # the grandchild too, not only the direct child
        p = subprocess.Popen(["bash", "-c", f"sleep 300 & echo $! > {pidf}; wait"], stdout=subprocess.PIPE, text=True,
                             start_new_session=True)  # as asd_bg starts the redaction
        time.sleep(0.3)
        t0 = time.monotonic()
        self.h.reap(p)  # the grandchild holds stdout: a kill of the direct child alone leaves this read blocked 60 s
        self.assertLess(time.monotonic() - t0, 20)
        self.assertTrue(self.gone(int(pidf.read_text())))

    def test_fix5_root_commands_carry_a_root_timeout(self):
        with mock.patch.object(G.subprocess, "Popen") as P:
            P.return_value.communicate.return_value = ("x\n", None)
            P.return_value.returncode = 0
            self.h.run(["sudo", "systemctl", "start", "u"], timeout=120)
            self.assertEqual(P.call_args[0][0], ["sudo", "timeout", "--kill-after=30", "120", "systemctl", "start", "u"])
            self.assertTrue(P.call_args[1]["start_new_session"])
            with mock.patch.object(G.Host, "_asd_cmd", lambda self, a: ["sudo", "runuser", *a]):
                self.h.asd_bg(300, "-m", "deploy.redact")
            self.assertEqual(P.call_args[0][0], ["sudo", "timeout", "--kill-after=30", "300", "runuser", "-m", "deploy.redact"])
            self.assertTrue(P.call_args[1]["start_new_session"])

    def test_fix5_the_log_phase_and_the_waits_are_bounded_by_the_time_left(self):
        class Hung(StubHost):
            limits, reaped, timeouts = [], [], []

            def run(self, cmd, input=None, timeout=None, cwd=None, check=True):
                self.cmds.append(list(cmd))
                self.timeouts.append(timeout)
                s = " ".join(cmd)
                out = ('{"passed": true}' if "entries_of_the_request" in s else '{"ok": true} 0 errors' if "dexrag-ctl" in s
                       else '{"pins_ok": true}' if "release verify" in s else "0")
                return SimpleNamespace(stdout=out + "\n", returncode=0)

            def asd(self, *a, **kw):
                return self.run(["asd", *a], **kw)

            def asd_bg(self, limit_s, *a):
                self.limits.append(limit_s)
                return SimpleNamespace(poll=lambda: None, returncode=-9)  # the redaction never ends

            def reap(self, p):
                self.reaped.append(p)
                return ""

            def readyz(self, base=None):
                return 0
        h = Hung()
        s = G.Session(self.d / "work", h, 8 * 60, self.d / "s", self.d / "d", self.d, self.d, self.d, REPO)
        (s.priv / "release_id").write_text("rid")
        s.client = lambda user: SimpleNamespace(post=lambda *a, **k: SimpleNamespace(status_code=200, json=lambda: {"request_id": "r1"}))
        res = s.p_log()
        self.assertEqual((h.limits, len(h.reaped), res["redaction"]["limit_s"]), ([180.0], 1, 180))  # 8 min left - 5 min
        self.assertLessEqual(h.t, 8 * 60 - 300 + 20)
        self.assertTrue(all(t is None or t <= 8 * 60 for t in h.timeouts))
        h.t = 0
        s.end = 300
        with self.assertRaises(TimeoutError):
            s.wait_ready(1200)
        self.assertLessEqual(h.t, 305)


class TestFix7RedactionScan(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "The deploy worker requires AF_UNIX")
    def test_fix7_the_host_scan_is_item_5s_test_scoped_to_the_request(self):
        from deploy import redact
        svc = H.T48Service(FakeEngine(), resolve=fake_resolve, accounts=(("u0", "staff", "L3"), ("u1", "staff", "L3")))
        try:
            token = "0123456789abcdef01234567"
            q = f"刪除測試 {token} 的額定電流是多少"
            c, body, _ = svc.ask({"question": q})
            self.assertEqual(c, 200)
            svc.ask({"question": "M1 another user's question"}, svc.client("u1"))  # the same reply text, another record
            cfg = svc.cfg
            roots = [str(x) for x in (cfg.state, cfg.handoff, cfg.anchor, cfg.export)]
            scan = lambda: json.loads(subprocess.run(  # noqa: E731
                [sys.executable, "-c", G.REDACTION_SCAN, q, token, body["request_id"], json.dumps(G.SCHEMA2_TEXT), *roots],
                capture_output=True, text=True, check=True).stdout)
            before = scan()
            self.assertFalse(before["passed"])
            self.assertTrue(before["fields_left"] and before["files_with_the_question"])
            svc.store.close_day()
            H.anchor_now(cfg)
            redact.redact_person(cfg, svc.store, "u0", "erasure (test)", "admin1", "operator", lambda: H.anchor_now(cfg))
            after = scan()
            self.assertTrue(after["passed"], after)
            self.assertGreater(after["entries_of_the_request"], 0)
            logs = "".join(p.read_text(errors="replace") for p in cfg.logs.rglob("*.jsonl"))
            self.assertIn(json.dumps(body["reply"], ensure_ascii=False), logs)  # u1's reply stays: not a failure
            (cfg.state / "kept.jsonl").write_text(json.dumps({"request_id": body["request_id"], "reply": body["reply"]}) + "\n")
            kept = scan()  # a store that kept this record's reply fails, though no window of the token is in it
            self.assertFalse(kept["passed"])
            self.assertEqual((kept["fields_left"], kept["files_with_the_question"]), (["kept.jsonl:reply"], 0))
        finally:
            svc.close()


class TestFix8And9(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "The deploy worker requires AF_UNIX")
    def test_fix8_a_load_user_that_dies_is_counted_and_fails_the_run(self):
        svc = H.T48Service(FakeEngine(), resolve=fake_resolve, accounts=(("u0", "staff", "L3"), ("u1", "staff", "L3")))
        try:
            out = load.t48_load(lambda: TestClient(svc.app, base_url="https://testserver"),
                                [("u0", svc.pw["u0"]), ("u1", "wrong password")], 0.01, ["M1"], rss=dict)
            self.assertEqual(out["users_died"], 1)
            self.assertFalse(out["required"]["no_user_died"])
            self.assertFalse(out["required_met"])
            self.assertGreater(out["requests"], 0)  # u0 kept asking
        finally:
            svc.close()

    @linux_host
    def test_fix9_the_drill_release_is_switched_back_and_load_refuses_another_release(self):
        d = H.tmp_cfg()[1]
        try:
            (d / "dev.jsonl").write_text("".join(json.dumps({"id": f"d{i}", "question": f"M1 q{i}"}) + "\n" for i in range(14)))
            h = ShellHost(None)
            s = G.Session(d / "work", h, time.time() + 3600, d / "s.jsonl", d / "dev.jsonl", d, d, d, REPO)
            (s.priv / "release_id").write_text("rid-main")
            s.conf_path.write_text('{"web_port": 8800}')
            ok = SimpleNamespace(status_code=200, json=lambda: {"status": "answer"})
            s.client = lambda user: SimpleNamespace(post=lambda *a, **k: ok)
            seen = []

            def restart(*units):
                seen.append(h.current)
                if h.current == "drill-rid":
                    raise TimeoutError("the drill release did not become ready")
                return 1.0
            s.restart = restart
            with mock.patch.object(G, "OPT", d), self.assertRaises(TimeoutError):
                s.p_drills()
            self.assertEqual((seen, h.current), (["drill-rid", "rid-main"], "rid-main"))
            h.current = "drill-rid"
            with self.assertRaisesRegex(G.Refused, "not the session's release"):
                s.loadrun("general_1", 0, 1, 0.01)
        finally:
            H.cleanup(d)


class TestPreflightHostFacts(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "Reads Linux host disk space under /var/lib and /opt")
    def test_host_facts_are_gathered_and_stop_the_session_before_the_install(self):
        d = H.tmp_cfg()[1]
        try:
            venv = d / "venv"
            sp = venv / "lib" / "python3.12" / "site-packages"
            sp.mkdir(parents=True)
            (sp / "_dev.pth").write_text("/home/ubuntu/rag\n")
            (sp / "ok.pth").write_text("/opt/x\n")
            (d / "snap").mkdir()
            (d / "snap" / "w.bin").write_bytes(b"\0" * 4096)
            units = sorted((REPO / "deploy" / "install" / "t48").glob("*.service"))
            f = G.Host(REPO, d).facts(venv, [d / "snap"], units)
            self.assertEqual(f["need_models"], 4096)
            self.assertEqual(f["home_paths"], ["_dev.pth: /home/ubuntu/rag"])
            allowed = {x for u in units for x in __import__("re").findall(r"DeviceAllow=(\S+)", u.read_text())}
            self.assertEqual(allowed, {"/dev/nvidiactl", "/dev/nvidia0", "/dev/nvidia-uvm", "/dev/nvidia-uvm-tools"})
            self.assertEqual(set(f["devices_missing"]), {x for x in allowed if not Path(x).exists()})
        finally:
            H.cleanup(d)

    def test_fact_problems_stop_the_session_before_install(self):
        d = H.tmp_cfg()[1]
        try:
            venv = d / "venv"
            venv.mkdir()
            good = {"same_fs": True, "free_var_lib": 100 << 30, "free_opt": 100 << 30, "need_models": 30 << 30,
                    "need_venv": 10 << 30, "nft": True, "devices_missing": [], "home_paths": []}
            self.assertEqual(G.fact_problems(good), [])
            for bad, msg in (({"free_var_lib": 40 << 30}, "free disk"), ({"nft": False}, "no nft"),
                             ({"devices_missing": ["/dev/nvidia-uvm"]}, "/dev/nvidia-uvm"),
                             ({"home_paths": ["_dev.pth: /home/ubuntu/rag"]}, "under /home"),
                             ({"same_fs": False, "free_opt": 12 << 30}, "on /opt")):
                with self.subTest(msg=msg):
                    self.assertIn(msg, " ".join(G.fact_problems(good | bad)))
            hub = d / "hub"  # the preflight phase: snapshots present, a fact missing -> refused before anything is copied
            sys.path.insert(0, str(REPO))
            from deploy import release
            for repo, rev in release.engine_models(G.MODEL_NAME).values():
                (hub / ("models--" + repo.replace("/", "--")) / "snapshots" / rev).mkdir(parents=True)
            h = StubHost()
            h.facts = lambda *a: good | {"nft": False}
            (d / "s").write_text('{"id": "a"}\n')
            s = Recording(d / "work", h, (G.plan_minutes() + 5) * 60, d / "s", d / "d", d, hub, venv, d / "src")
            s.calls = []
            s.p_preflight = G.Session.p_preflight.__get__(s)
            summary = s.run()
            self.assertEqual(summary["phases"], {"preflight": "failed (Refused: no nft command (install.sh step 8))"})
            self.assertFalse((d / "src").exists())
            self.assertIn("no nft command", (s.pub / "job.log").read_text())
        finally:
            H.cleanup(d)


# --- host fix round (2026-11-11, docs/briefs/2026-11-11/prod1_host_fix.md) ------------------------------------------

PACK_2997 = Path("/data/Dexmart/rag-post/gpu_job/mvp3_job_demo_2997be4.tgz")  # a local copy of the host's pack
MANIFEST_2997 = Path("/data/Dexmart/rag-post/gpu_job/mvp3_job_demo_2997be4.manifest.json")
REV_2997 = "2997be499f93630fe8fa299d5debad9505664e12"


def tiny_pack(path: Path, files: dict, manifest: dict | None = None, link: str | None = None) -> None:
    """A small tgz in the pack's layout (demo_switch.pack: files + demo_manifest.json with their sha256)."""
    import hashlib
    import tarfile
    m = manifest or {"revision": REV_2997, "files": {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}}
    with tarfile.open(path, "w:gz") as t:
        for name, data in list(files.items()) + [("demo_manifest.json", json.dumps(m).encode())]:
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            t.addfile(ti, io.BytesIO(data))
        if link:
            ti = tarfile.TarInfo(link)
            ti.type, ti.linkname = tarfile.SYMTYPE, "/etc/passwd"
            t.addfile(ti)


class TestHostFix1Restore(unittest.TestCase):
    """gpu_restore_2997be4.sh itself, against temporary install directories."""

    def setUp(self):
        self.d = H.tmp_cfg()[1]
        self.dest = self.d / "rag"
        for v in (".venv-llm/bin/python", ".venv-gpu/bin/python"):
            (self.dest / v).parent.mkdir(parents=True)
            (self.dest / v).write_text("venv " + v)
        self.venv_ino = {v: (self.dest / v).stat().st_ino for v in (".venv-llm/bin/python", ".venv-gpu/bin/python")}

    @linux_host
    def test_host_review_a_restore_under_umask_077_stays_readable_for_the_service_user(self):
        """The GPU job runs under umask 077; a 700/600 tree made the install's release build (as dexrag) fail."""
        tgz = Path("/data/Dexmart/rag-post/gpu_job/mvp3_job_demo_2997be4.tgz")
        if not tgz.exists():
            self.skipTest("the 2997be4 pack is not on this machine")
        r = subprocess.run(["bash", "-c", 'umask 077; exec bash "$0" "$1" "$2"', str(REPO / "gpu_restore_2997be4.sh"), str(tgz),
                            str(self.dest)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(oct((self.dest / "index_mvp3").stat().st_mode & 0o777), "0o755")
        self.assertEqual(oct((self.dest / "index_mvp3" / "chunks.jsonl").stat().st_mode & 0o044), "0o44")
        text = (REPO / "deploy/install/install.sh").read_text()
        self.assertEqual(text.count('chmod -R a+rX,go-w "$APP"'), 1)  # the copy, whatever modes the pack arrived with
        self.assertEqual(text.count('chmod -R a+rX,go-w "$APP/index_mvp3"'), 1)  # after the warm load

    def tearDown(self):
        H.cleanup(self.d)

    def restore(self, tgz) -> subprocess.CompletedProcess:
        return subprocess.run(["bash", str(REPO / "gpu_restore_2997be4.sh"), str(tgz), str(self.dest)], capture_output=True,
                              text=True, timeout=600)

    def venvs_untouched(self):
        for v, ino in self.venv_ino.items():
            self.assertEqual(((self.dest / v).read_text(), (self.dest / v).stat().st_ino), ("venv " + v, ino))

    @linux_host
    def test_host_fix1_restore_verify_and_refusals_on_the_real_pack(self):
        if not PACK_2997.exists():
            self.skipTest("no local copy of the 2997be4 pack")
        r = self.restore(PACK_2997)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.split(",")[:2], ["restore 2997be4: restored", " 787 files verified"])
        self.assertTrue((self.dest / "index_mvp3" / "chunks.jsonl").is_file() and (self.dest / "reason.py").is_file())
        self.assertFalse((self.dest / "index_mvp3" / "demo_m3_chunks.pt").exists())  # the pack has no encode cache
        self.venvs_untouched()
        r = self.restore(self.d / "gone.tgz")  # complete: no pack needed, everything verified again
        self.assertEqual((r.returncode, r.stdout.split(",")[0]), (0, "restore 2997be4: present"))
        f = self.dest / "corpus_v3" / "docs.json"
        f.write_bytes(f.read_bytes() + b" ")
        r = self.restore(PACK_2997)
        self.assertEqual(r.returncode, 1)
        self.assertIn("restore refused: a file differs from demo_manifest.json", r.stderr)
        # an interrupted restore: chunks.jsonl there, no completion mark -> never taken for complete
        (self.dest / ".restore-2997be4.done").unlink()
        (self.dest / "reason.py").unlink()
        r = self.restore(self.d / "gone.tgz")
        self.assertEqual(r.returncode, 1)
        self.assertIn("restore refused: the 2997be4 pack is missing or empty", r.stderr)
        r = self.restore(PACK_2997)  # the next run with the pack repairs it
        self.assertEqual((r.returncode, r.stdout.split(",")[0]), (0, "restore 2997be4: restored"), r.stderr)
        self.venvs_untouched()

    @linux_host
    def test_host_fix1_a_failed_unpack_leaves_nothing_that_counts_as_complete(self):
        if not PACK_2997.exists():
            self.skipTest("no local copy of the 2997be4 pack")
        cut = self.d / "cut.tgz"
        cut.write_bytes(PACK_2997.read_bytes()[: 40 << 20])
        r = self.restore(cut)
        self.assertEqual(r.returncode, 1)
        self.assertTrue(r.stderr.startswith("restore refused: "), r.stderr)
        self.assertFalse((self.dest / ".restore-2997be4.done").exists())
        self.assertFalse((self.dest / "index_mvp3").exists())
        self.venvs_untouched()

    @linux_host
    def test_host_fix1_wrong_index_unsafe_members_and_the_venvs(self):
        for name, kw, msg in (
                ("wrong.tgz", {"files": {"index_mvp3/chunks.jsonl": b"{}\n", "reason.py": b"X = 1\n"}},
                 "not the proven index"),
                ("rev.tgz", {"files": {"reason.py": b"X\n"}, "manifest": {"revision": "0" * 40, "files": {}}},
                 "does not verify"),
                ("venv.tgz", {"files": {".venv-llm/bin/python": b"evil\n"}}, "unsafe member"),
                ("dots.tgz", {"files": {"../escape.py": b"evil\n"}}, "unsafe member"),
                ("link.tgz", {"files": {"reason.py": b"X\n"}, "link": "index_mvp3"}, "unsafe member")):
            with self.subTest(name=name):
                tiny_pack(self.d / name, **kw)
                r = self.restore(self.d / name)
                self.assertEqual(r.returncode, 1)
                self.assertIn(msg, r.stderr)
                self.assertFalse((self.dest / ".restore-2997be4.done").exists())
                self.assertFalse((self.d / "escape.py").exists())
                self.venvs_untouched()
        self.assertEqual(self.restore(self.d / "x.tgz").returncode, 1)
        r = subprocess.run(["bash", str(REPO / "gpu_restore_2997be4.sh"), str(self.d / "x.tgz")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)  # the interface: exactly <pack tgz> <install dir>


class TestHostFix4To7(unittest.TestCase):
    def setUp(self):
        self.d = H.tmp_cfg()[1]

    def tearDown(self):
        H.cleanup(self.d)

    def session(self, host) -> G.Session:
        return G.Session(self.d / "work", host, 3600, self.d / "s.jsonl", self.d / "d.jsonl", self.d, self.d, self.d, REPO)

    def test_host_fix4_the_desktop_agent_is_allowed_another_process_or_too_little_memory_is_not(self):
        self.assertEqual(G.GPU_NEED_MIB, 38147)  # 40e9 bytes: deploy/config.py SERVICE_TIER_GB
        from llm1_host import DRIVER_GIB, RETRIEVAL_GIB, tier_util
        total = 46068 / 1024  # the L40S, host_facts
        self.assertAlmostEqual(tier_util(G.TIER_GB, total) * total + RETRIEVAL_GIB + DRIVER_GIB, G.GPU_NEED_MIB / 1024, places=2)

        class Gpu(StubHost):
            apps, mem = DCV, "46068, 44969\n"

            def run(self, cmd, **kw):
                r = super().run(cmd, **kw)
                return SimpleNamespace(stdout=gpu_out(cmd, self.apps, self.mem), returncode=0) if cmd[0] == "nvidia-smi" else r
        h = Gpu()
        self.session(h).guard()  # the host at idle: dcvagent, 44,969 MiB free
        h.apps = DCV + "77, /usr/bin/python3, 20000\n"
        with self.assertRaisesRegex(G.Refused, "other compute processes: python3"):
            self.session(h).guard()
        h.apps, h.mem = DCV, "46068, 30000\n"
        with self.assertRaisesRegex(G.Refused, "GPU memory free 30000 MiB < 38147 MiB"):
            self.session(h).guard()
        self.assertEqual(h.t, 2 * 6 * 5)  # each refusal polled for 30 s first

    @linux_host
    def test_host_fix5_the_web_port_comes_from_the_configuration(self):
        import socket
        h = G.Host(REPO, self.d)
        with socket.socket() as s:
            s.bind(("0.0.0.0", 0))
            s.listen()
            port = s.getsockname()[1]
            self.assertTrue(h.port_in_use(port))
        self.assertFalse(h.port_in_use(port))

        class Busy(StubHost):
            seen = []

            def port_in_use(self, p):
                self.seen.append(p)
                return True
        with self.assertRaisesRegex(G.Refused, "port 8800 is already in use"):
            self.session(Busy()).guard()  # first run: the port preflight will configure
        s = self.session(Busy())
        s.conf_path.write_text(json.dumps({"web_port": 8811}))
        with self.assertRaisesRegex(G.Refused, "port 8811 is already in use"):
            s.guard()  # a resumed run: the configured one
        bases = []

        class Ready(StubHost):
            def readyz(self, base=None):
                bases.append(base)
                return 200
        s = self.session(Ready())
        s.conf_path.write_text(json.dumps({"web_port": 8811}))
        s.wait_ready(10)
        self.assertEqual(bases, ["https://127.0.0.1:8811"])
        code = [x.split("#")[0] for x in (REPO / "gpu_prod1.py").read_text().splitlines()]
        self.assertFalse([x for x in code if "8443" in x])  # no literal port in the job
        with mock.patch.dict(os.environ, {"DEXRAG_PORT": "8800"}):
            from deploy.config import Config
            self.assertEqual(Config.from_env().port, 8800)
        text = (REPO / "deploy" / "install" / "install.sh").read_text()
        block = text.split("\nPORT=8443\n")[1].split("\nfi\n")[0]
        for conf, want in (({"web_port": 8800}, "8800"), ({}, "8443")):
            (self.d / "c.json").write_text(json.dumps(conf))
            r = subprocess.run(["bash", "-c", f'set -euo pipefail\nBACKEND=t48; T48_CONFIG="$1"\nPORT=8443\n{block}\nfi\necho "$PORT"',
                                "_", str(self.d / "c.json")], capture_output=True, text=True)
            self.assertEqual(r.stdout.strip(), want, r.stderr)
        self.assertIn('echo "DEXRAG_PORT=$PORT" >> /etc/dexmart-rag.env', text)
        self.assertIn('ufw allow from "$SUBNET" to any port "$PORT" proto tcp', text)

    def test_host_fix6_the_rebuilt_cache_is_recorded_beside_the_proof_not_compared(self):
        class Inst(StubHost):
            def run(self, cmd, **kw):
                super().run(cmd, **kw)
                return SimpleNamespace(stdout="== 9.\ncache before=absent after=abc123\nrelease rid1\n", returncode=0)
        s = self.session(Inst())
        res = s.p_install()
        self.assertEqual((res["release_id"], res["cache_before"], res["cache_rebuilt_sha256"], res["proof_cache_sha256"]),
                         ("rid1", "absent", "abc123", "7bd482366520550fe26d46cda0ed69e9b8e3e326e4d0decb6378aa73183fdc26"))

    def test_host_fix8_the_pinned_index_files_are_the_packs(self):
        from deploy import release
        if not MANIFEST_2997.exists():
            self.skipTest("no local copy of the 2997be4 manifest")
        files = set(json.loads(MANIFEST_2997.read_text())["files"])
        self.assertEqual(json.loads(MANIFEST_2997.read_text())["index"]["candidate_chunks_sha256"], G.CHUNKS_SHA)
        self.assertEqual([f for f in G.INDEX_FILES if f not in files], [])  # every staged file is in the pack
        self.assertEqual([f for f in release.T48_DATA if f != "index_mvp3" and f not in files], [])  # and every pinned one

    def test_host_fix7_preflight_refuses_a_missing_206_file_or_snapshot_before_anything_else(self):
        s = self.session(StubHost())
        with self.assertRaisesRegex(G.Refused, "the 206 question file is missing or empty"):
            s.p_preflight()
        (self.d / "s.jsonl").write_text('{"id": "a"}\n')
        with self.assertRaisesRegex(G.Refused, "no answer snapshot in the host cache"):
            s.p_preflight()


if __name__ == "__main__":
    unittest.main()


def _hold_lock(path, ready, entered, release):
    from deploy.file_lock import exclusive
    with open(path, "a+b") as stream:
        ready.set()
        with exclusive(stream.fileno()):
            entered.set()
            release.wait(60)


def test_lock_survives_long_wait_and_holder_death():
    fd, path = tempfile.mkstemp()
    os.close(fd)
    ctx = multiprocessing.get_context("spawn")
    processes = []
    try:
        for _ in range(2):
            ready, entered, release = ctx.Event(), ctx.Event(), ctx.Event()
            proc = ctx.Process(target=_hold_lock, args=(path, ready, entered, release))
            proc.start()
            processes.append(proc)
            assert ready.wait(10)
            if len(processes) == 1:
                assert entered.wait(5)
        assert not entered.wait(11)
        assert proc.is_alive()
        processes[0].kill()
        processes[0].join(5)
        assert entered.wait(5)
        release.set()
        proc.join(5)
        assert proc.exitcode == 0
    finally:
        for proc in processes:
            if proc.is_alive():
                proc.kill()
            proc.join(5)
        os.unlink(path)


@unittest.skipUnless(os.name == "nt", "Windows job objects")
class WindowsRunnerTests(unittest.TestCase):
    def setUp(self):
        import run_tests
        import uuid
        self.base = run_tests.scratch_base() / uuid.uuid4().hex
        self.base.mkdir()
        self.addCleanup(run_tests.remove, str(self.base))
        self.script = self.base / "test_sample.py"

    def check_orphan(self, timeout):
        import psutil
        import run_tests
        pid = self.base / "pid"
        parent = ("import subprocess, sys; "
                  "print(subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], "
                  "stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).pid)")
        self.script.write_text(f"""
import subprocess, sys, time
from pathlib import Path

def test_spawn():
    pid = subprocess.check_output([sys.executable, '-c', {parent!r}])
    Path({str(pid)!r}).write_bytes(pid)
    time.sleep({60 if timeout else 0})
""", encoding="utf-8")
        try:
            results, output, _ = run_tests.run_file(str(self.script), 5 if timeout else 30, self.base)
            self.assertTrue(pid.exists(), output)
            if timeout:
                self.assertIn("timeout after 5 s", str(results))
            else:
                self.assertEqual([r["status"] for r in results.values()], ["passed"], output)
            self.assertFalse(psutil.pid_exists(int(pid.read_bytes())))
        finally:
            if pid.exists():
                try:
                    proc = psutil.Process(int(pid.read_bytes()))
                    if proc.cmdline()[-1:] == ["import time; time.sleep(60)"]:
                        proc.kill()
                        proc.wait(5)
                except psutil.NoSuchProcess:
                    pass

    def test_normal_exit(self):
        self.check_orphan(False)

    def test_timeout(self):
        self.check_orphan(True)

    def test_already_exited(self):
        import run_tests
        self.script.write_text("def test_ok(): pass\n", encoding="utf-8")
        # Simulate a stale poll followed by taskkill finding no process.
        with mock.patch.object(subprocess.Popen, "poll", return_value=None), \
                mock.patch.object(subprocess, "run", side_effect=subprocess.CalledProcessError(128, "taskkill")):
            results, output, _ = run_tests.run_file(str(self.script), 30, self.base)
        self.assertEqual([r["status"] for r in results.values()], ["passed"], output)


def test_sealed_paths():
    from run_tests import sealed_path
    for path in (r"C:\data\x-sealed", "C:/DATA/X-Sealed/file", r"\data\x-sealed", "/data/x-sealed/file"):
        assert sealed_path(path)
    assert not sealed_path("C:/data/x-sealed-copy/file")
