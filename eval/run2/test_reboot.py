"""eval/run2/reboot.py and gpu_reboot.sh on CPU: the verdict, the host checks on a stub installation, and the whole laptop
side with fake aws / ssh / systemctl / systemd-run on PATH (the real gpu_up.sh runs). No AWS, no ssh, no GPU."""
from __future__ import annotations

import contextlib
import copy
import datetime as dt
import io
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE), str(ROOT)]

import gpu_prod1 as G  # noqa: E402
import reboot as R  # noqa: E402
import s5  # noqa: E402

ON = {"ActiveState": "active", "UnitFileState": "enabled", "NRestarts": "0", "InactiveExitTimestampMonotonic": "20000000",
      "ActiveEnterTimestampMonotonic": "21000000", "ExecMainStartTimestampMonotonic": "20000000"}  # 20 s after boot
UP = {u: ON for u in R.UNITS}
ASK = {"http": 200, "status": "answer", "reply": "080h", "release_id": R.RELEASE}
COUNTS = {"users": 12, "audit_rows": 30, "log_rows": 900}
GOOD = {"before": {"boot_id": "old", "release": R.RELEASE, "units": UP, "ask": ASK} | COUNTS,
        "after": {"boot_id": "new", "release": R.RELEASE, "units": UP, "ask": ASK, "readyz": 200, "ready_s": 240.0,
                  "first_login_s": 120.0, "vllm_first_start_s": 20.0} | COUNTS}


def changed(side: str, **kw) -> dict:
    r = copy.deepcopy(GOOD)
    r[side] |= kw
    return r


class TestJudge(unittest.TestCase):
    def test_all_facts_hold(self):
        self.assertEqual(R.judge(GOOD)["verdict"], "PASS")
        self.assertIs(R.judge(GOOD)["passed"], True)

    def test_same_boot_id_is_untested(self):
        self.assertEqual(R.judge(changed("after", boot_id="old"))["verdict"], "UNTESTED")

    def test_a_unit_not_active(self):
        for u in R.UNITS:
            units = UP | {u: ON | {"ActiveState": "activating"}}
            self.assertEqual(R.judge(changed("after", units=units))["verdict"], "FAIL", u)

    def test_a_unit_not_enabled_after_the_boot(self):
        for u in R.UNITS:
            self.assertEqual(R.judge(changed("after", units=UP | {u: ON | {"UnitFileState": "disabled"}}))["verdict"], "FAIL", u)

    def test_a_start_after_the_first_login_is_no_proof(self):
        late = {"InactiveExitTimestampMonotonic": "130000000", "ActiveEnterTimestampMonotonic": "131000000",
                "ExecMainStartTimestampMonotonic": "130000000"}
        for u in R.UNITS:
            r = R.judge(changed("after", units=UP | {u: ON | late}))
            self.assertEqual(r["verdict"], "UNTESTED", u)
            self.assertIn(u, " ".join(r["notes"]))
        # systemd's own restart is no manual start, but a vLLM that only came up after the login may owe its device
        # nodes to gpu_up.sh's nvidia-smi
        again = ON | late | {"NRestarts": "2"}
        self.assertEqual(R.judge(changed("after", units=UP | {R.WORKER: again}))["verdict"], "PASS")
        r = R.judge(changed("after", units=UP | {R.VLLM: again}))
        self.assertEqual(r["verdict"], "UNTESTED")
        self.assertIn("nvidia-smi", " ".join(r["notes"]))

    def test_a_missing_start_fact_is_never_a_pass(self):
        for u in R.UNITS:
            for v in ({k: x for k, x in ON.items() if k != "InactiveExitTimestampMonotonic"},
                      ON | {"InactiveExitTimestampMonotonic": "0"}, {k: x for k, x in ON.items() if k != "UnitFileState"}):
                self.assertEqual(R.judge(changed("after", units=UP | {u: v}))["verdict"], "UNTESTED", u)
        for k in ("ExecMainStartTimestampMonotonic", "NRestarts"):
            v = {a: b for a, b in ON.items() if a != k}
            self.assertEqual(R.judge(changed("after", units=UP | {R.VLLM: v}))["verdict"], "UNTESTED", k)

    def test_readyz_timeout(self):
        self.assertEqual(R.judge(changed("after", readyz=503))["verdict"], "FAIL")
        self.assertEqual(R.judge(changed("after", ready_s=R.READY_S + 1.0))["verdict"], "FAIL")

    def test_different_release(self):
        self.assertEqual(R.judge(changed("after", release="other"))["verdict"], "FAIL")
        self.assertEqual(R.judge(changed("after", ask=ASK | {"release_id": "other"}))["verdict"], "FAIL")

    def test_the_question_is_not_answered_as_before(self):
        for bad in ({"http": 503}, {"status": "abstain"}):
            self.assertEqual(R.judge(changed("after", ask=ASK | bad))["verdict"], "FAIL")

    def test_fewer_rows_or_users(self):
        for k, n in COUNTS.items():
            self.assertEqual(R.judge(changed("after", **{k: n - 1}))["verdict"], "FAIL", k)
            self.assertEqual(R.judge(changed("after", **{k: n + 1}))["verdict"], "PASS", k)

    def test_any_missing_field_is_never_a_pass(self):
        for side in ("before", "after"):
            self.assertEqual(R.judge({k: v for k, v in GOOD.items() if k != side})["verdict"], "UNTESTED")
            for k in GOOD[side]:
                if (side, k) == ("before", "units"):  # the drive refuses to reboot unless they are all enabled
                    continue
                r = copy.deepcopy(GOOD)
                del r[side][k]
                self.assertEqual(R.judge(r)["verdict"], "UNTESTED", (side, k))
            for k in ("http", "status", "release_id"):
                r = copy.deepcopy(GOOD)
                del r[side]["ask"][k]
                self.assertNotEqual(R.judge(r)["verdict"], "PASS", (side, k))
        r = copy.deepcopy(GOOD)
        del r["after"]["units"][R.UNITS[0]]
        self.assertEqual(R.judge(r)["verdict"], "UNTESTED")


class TestStopTimer(unittest.TestCase):
    """The on-host stop that survives the reboot."""

    def test_systemd_accepts_the_units(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = []
            for name, text in R.stop_units(35, 2000000000).items():
                files.append(Path(tmp) / name)
                files[-1].write_text(text)
            r = subprocess.run(["systemd-analyze", "verify", *map(str, files)], capture_output=True, text=True)
        self.assertEqual((r.returncode, [x for x in r.stderr.splitlines() if R.STOP_UNIT in x]), (0, []))
        self.assertIn("OnBootSec=35min", R.stop_units(35, 2000000000)[R.STOP_UNIT + ".timer"])

    def fire(self, deadline: int) -> list[str]:
        """Runs the service's own shell line with a fake systemctl; its calls, each with the number of files left."""
        line = re.search(r"^ExecStart=/bin/sh -c '(.*)'$", R.stop_units(35, deadline)[R.STOP_UNIT + ".service"], re.M)[1]
        self.assertNotRegex(line.replace("$$", "").replace("%%", ""), r"[$%]")  # systemd would expand a single one
        line = line.replace("$$", "$").replace("%%", "%")
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "etc/timers.target.wants").mkdir(parents=True)
            (d / "bin").mkdir()
            for f in (*R.stop_units(35, deadline), f"timers.target.wants/{R.STOP_UNIT}.timer"):
                (d / "etc" / f).write_text("")
            # disable does nothing here: the files must go all the same
            for name in ("systemctl", "shutdown"):
                (d / "bin" / name).write_text('#!/bin/bash\necho "${0##*/} $* $(find "$D/etc" -type f | wc -l)" >> "$D/calls"\n')
                (d / "bin" / name).chmod(0o755)
            subprocess.run(["/bin/sh", "-c", line.replace("/etc/systemd/system", f"{d}/etc")], check=True,
                           env={"PATH": f"{d / 'bin'}:/usr/bin:/bin", "D": str(d)})
            self.assertEqual([x for x in (d / "etc").rglob("*") if x.is_file()], [])
            return (d / "calls").read_text().splitlines()

    def test_inside_the_deadline_it_removes_itself_then_powers_off(self):
        self.assertEqual(self.fire(int(time.time()) + 60)[-1], "systemctl poweroff 0")

    def test_past_the_deadline_it_only_removes_itself(self):  # a later boot by somebody else
        self.assertNotRegex(" ".join(self.fire(int(time.time()) - 60)), "poweroff|shutdown")

    def test_it_fires_before_the_deadline(self):
        for elapsed in (0, 300, 60 + R.WORK_S - R.AFTER_S):
            fires = 1000 + elapsed + 5 * 60 + R.stop_minutes(elapsed) * 60  # a reboot of 5 min
            self.assertLess(fires, R.stop_deadline(1000 + elapsed, elapsed))
            self.assertLessEqual(R.stop_deadline(1000 + elapsed, elapsed), 1000 + R.LIMIT_MIN * 60 + 300)


class TestPlan(unittest.TestCase):
    def test_the_limits_add_up_to_an_hour(self):
        self.assertLessEqual(60 + R.WORK_S + 2 * 30 + 60 + R.STOP_S, R.LIMIT_MIN * 60)

    def test_the_units_are_those_of_install_sh_with_boot(self):
        text = (ROOT / "deploy/install/install.sh").read_text()
        units = re.search(r"T48_UNITS=\(([^)]*)\)", text)[1].split()
        extra = re.search(r'systemctl enable --now "\$\{T48_UNITS\[@\]\}" (\S+)', text)[1]
        self.assertEqual(sorted(R.UNITS), sorted([*units, extra]))

    def test_60_minutes_before_2110(self):
        at = lambda h, m: dt.datetime(2026, 12, 21, h, m, tzinfo=G.TZ)  # noqa: E731
        self.assertEqual([R.launch_ok(at(*t)) for t in ((9, 0), (20, 10), (20, 11), (21, 10), (23, 0))],
                         [True, True, False, False, False])


class TestHostSide(unittest.TestCase):
    """The host commands on a stub installation."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        d = self.d = Path(t.name)
        for p in ("opt/app/deploy", "opt/app/eval", f"opt/releases/{R.RELEASE}", "s5/private", "units"):
            (d / p).mkdir(parents=True)
        (d / "opt/app/gpu_prod1.py").write_text("")
        (d / "opt/app/deploy/.source_commit").write_text(R.COMMIT + "\n")
        (d / "opt/app/eval/mvp3_dev.jsonl").write_text('{"id": "a", "question": "Q?"}\n')
        (d / f"opt/releases/{R.RELEASE}/manifest.json").write_text(json.dumps({"git_commit": R.COMMIT, "backend": "t48"}))
        (d / "opt/releases/current").symlink_to(R.RELEASE)
        (d / "s5/private/creds.json").write_text('{"regress": "secret-pw"}')
        (d / "s5/private/t48-config.json").write_text('{"web_port": 8800}')
        for u in R.UNITS:
            (d / "units" / u.replace("@L3", "@")).write_text("")
        for k, v in {"OPT": d / "opt", "S5_WORK": d / "s5", "UNIT_DIR": d / "units", "WORK": d / "work"}.items():
            p = mock.patch.object(R, k, v)
            p.start()
            self.addCleanup(p.stop)

    def test_the_installed_release_is_accepted(self):
        self.assertEqual(R.install_problems(), [])

    def test_a_missing_or_other_release_is_refused(self):
        cur = self.d / "opt/releases/current"
        for break_it, why in ((lambda: (self.d / "s5/private/creds.json").unlink(), "password"),
                              (lambda: (self.d / "units" / R.UNITS[0]).unlink(), "unit"),
                              (lambda: (cur.unlink(), cur.symlink_to("other")), "release"),
                              (lambda: (self.d / "opt/app/deploy/.source_commit").write_text("f" * 40), "commit"),
                              (lambda: (self.d / "opt/app/gpu_prod1.py").unlink(), "installed")):
            break_it()
            self.assertIn(why, "; ".join(R.install_problems()))

    def test_ask_and_facts_hold_no_password(self):
        replies = [SimpleNamespace(status_code=503, json=lambda: {"status": "outside_hours"}),
                   SimpleNamespace(status_code=200, json=lambda: ASK | {"request_id": "r"})]
        client = SimpleNamespace(post=lambda path, json: replies.pop(0))
        s = R.session()
        show = "".join(f"{k}={v}\n" for k, v in ON.items())

        def run(cmd, **kw):
            if "journalctl" not in cmd:
                return SimpleNamespace(stdout=show)
            log = ([("Server listening on 0.0.0.0", 9), ("Accepted publickey for ubuntu", 120), ("Accepted publickey for ubuntu", 130)]
                   if "sshd" in cmd else [("Started dexmart-rag-vllm.service", 20), ("INFO", 30), ("Started dexmart-rag-vllm.service", 50)])
            return SimpleNamespace(stdout="".join(json.dumps({"MESSAGE": m, "__MONOTONIC_TIMESTAMP": str(t * 10 ** 6)}) + "\n"
                                                  for m, t in log))
        s.h = SimpleNamespace(now=time.time, sleep=lambda s: None, current_release=lambda: R.RELEASE,
                              run=run,
                              asd=lambda *a, **kw: SimpleNamespace(stdout=json.dumps(COUNTS) + "\n"))
        with mock.patch.object(s, "client", lambda user: client):
            ask = R.host_ask(s)
        self.assertEqual((ask["http"], ask["status"], ask["release_id"]), (200, "answer", R.RELEASE))
        facts = R.host_facts(s)
        self.assertEqual({k: facts[k] for k in COUNTS}, COUNTS)
        self.assertEqual(facts["units"][R.UNITS[0]]["UnitFileState"], "enabled")
        self.assertEqual((facts["first_login_s"], facts["vllm_first_start_s"]), (120.0, 20.0))
        self.assertNotIn("secret-pw", json.dumps([ask, facts]))


AWS = r'''
case "$*" in
  *sts*) exit 0;;
  *start-instances*) [ -e "$D/no_start" ] && { echo "SomeError"; exit 1; }
     [ -e "$D/slow_start" ] && { touch "$D/hanging"; /usr/bin/sleep 1.5; }
     echo running > "$D/state"; [ -e "$D/taken" ] && echo running || echo pending;;
  *stop-instances*) [ -e "$D/no_stop" ] && exit 1; [ -e "$D/sso_gone" ] && [ "$(cat "$D/boot")" = new ] && exit 255; echo stopped > "$D/state";;
  *describe-instances*) [ -e "$D/sso_gone" ] && [ "$(cat "$D/boot")" = new ] && exit 255; [ -e "$D/no_login" ] && exit 255; cat "$D/state";;
  *describe-instance-information*) echo Online;;
esac
'''
SSH = r'''
c="${@: -1}"
[ -e "$D/lost" ] && exit 255
[ "$(cat "$D/state")" = running ] || exit 255
b=$(cat "$D/boot")
case "$c" in
  "sudo reboot") [ -e "$D/no_return" ] && touch "$D/lost"; [ -e "$D/no_reboot" ] || echo new > "$D/boot"; exit 255;;
  *"cat > "*) cat > /dev/null;;
  *boot_id*) echo "$b";;
  "sudo sh") if [ -e "$D/no_arm" ]; then cat > /dev/null; else mkdir -p "$D/etc"; sed "s#/etc/systemd/system#$D/etc#g" | bash; fi;;
  "systemctl is-enabled dexmart-reboot-stop"*) [ -e "$D/arm_disabled" ] && echo disabled || echo enabled
     c="${c#*;}"; bash -c "${c//\/etc\/systemd\/system/$D/etc}" | sed "s#$D/etc#/etc/systemd/system#g";;
  "systemctl is-active dexmart-reboot-stop"*) echo active;;
  *"systemctl disable"*) touch "$D/disabled"; rm -rf "$D/etc"; for i in $(seq 10); do echo disabled; done;;
  *"reboot.py host "*) n="${c##* }"; [ -e "$D/hang_$n" ] && { touch "$D/hanging"; exec /usr/bin/sleep 60; }
     f="$D/$n.$b"; [ -e "$f" ] || exit 1; cat "$f";;
esac
exit 0
'''


class TestLaptop(unittest.TestCase):
    """The whole command, with the real gpu_up.sh."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = d = Path(t.name)
        (d / "bin").mkdir()
        for name, body in (("aws", AWS), ("ssh", SSH), ("systemctl", ""), ("systemd-run", ""), ("sleep", "exec /usr/bin/sleep 0.01")):
            f = d / "bin" / name
            f.write_text(f'#!/bin/bash\necho "{name} $*" >> "$D/calls"\n{body}')
            f.chmod(0o755)
        (d / "bin/sudo").write_text('#!/bin/bash\nexec "$@"\n')
        (d / "bin/sudo").chmod(0o755)
        (d / "state").write_text("stopped\n")
        (d / "boot").write_text("old\n")
        self.put("check", "old", {"units": {u: {"UnitFileState": "disabled"} for u in R.UNITS}})
        self.put("enable", "old", {"ok": True})
        for b, side in (("old", "before"), ("new", "after")):
            full = GOOD[side]
            self.put("ready", b, {"readyz": 200, "uptime_s": 200.0})
            self.put("ask", b, full["ask"])
            self.put("facts", b, {k: v for k, v in full.items() if k not in ("ask", "readyz", "ready_s")})
            self.put("evidence", b, {"text": "journal"})
        self.env = {"PATH": f"{d / 'bin'}:/usr/bin:/bin", "D": str(d), "HOME": str(d)}
        self.out = d / "out"

    def put(self, name: str, boot: str, value: dict):
        (self.d / f"{name}.{boot}").write_text(json.dumps(value) + "\n")

    def flag(self, *names: str):
        for n in names:
            (self.d / n).write_text("")

    def calls(self) -> str:
        f = self.d / "calls"
        return f.read_text() if f.exists() else ""

    def go(self, now=dt.datetime(2026, 12, 21, 10, 0, tzinfo=G.TZ), **const) -> tuple[int, dict | None]:
        const = {"POLL_S": 0.01, "BACK_S": 1.5, "STOP_S": 3, "SETTLE_S": 0} | const
        old = {s: signal.getsignal(s) for s in R.SIGNALS}
        try:
            with mock.patch.multiple(R, **const), mock.patch.dict(os.environ, self.env), \
                    mock.patch.object(R, "now_tw", lambda: now), contextlib.redirect_stdout(io.StringIO()) as o:
                rc = R.run(self.out)
        finally:
            signal.alarm(0)
            for s, h in old.items():
                signal.signal(s, h)
        self.printed = o.getvalue()
        f = self.out / "result.json"
        return rc, json.loads(f.read_text()) if f.exists() else None

    def assertStopped(self):
        self.assertIn("stop-instances", self.calls())
        self.assertEqual((self.d / "state").read_text().strip(), "stopped")

    def test_a_good_run_passes_and_stops(self):
        rc, res = self.go()
        self.assertEqual((rc, res["verdict"], res["units_disabled"], res["instance_stopped"]), (0, "PASS", True, True), self.printed)
        self.assertStopped()
        c = self.calls()
        order = [c.index(x) for x in ("host enable", "host ask", "sudo reboot", "systemctl disable", "stop-instances")]
        self.assertEqual(order, sorted(order))
        after = c[c.index("sudo reboot"):]
        self.assertIn("systemctl --user stop dexmart-ssh22", after)  # a dead session must not block the new tunnel
        self.assertLess(c.index("ssh", c.index("host facts")), c.index("is-enabled dexmart-reboot-stop"))
        self.assertLess(c.index("is-enabled dexmart-reboot-stop"), c.index("sudo reboot"))
        self.assertIs(res["stop_timer_removed"], True)
        self.assertFalse((self.d / "etc").exists())
        for k in ("first_login_s", "vllm_first_start_s"):
            self.assertIn(k, res["after"])
        self.assertLess(after.index("host facts"), after.index("host ask"))  # rows are counted before this drill adds some
        self.assertNotIn("host enable", after)
        self.assertEqual({x["UnitFileState"] for x in res["units_at_start"].values()}, {"disabled"})
        self.assertNotIn("systemctl start", after)

    def test_a_refused_release_stops_without_a_reboot(self):
        self.put("check", "old", {"refused": "no installed release"})
        rc, res = self.go()
        self.assertEqual((rc, res["verdict"]), (1, "UNTESTED"))
        self.assertIn("no installed release", res["error"])
        self.assertNotIn("sudo reboot", self.calls())
        self.assertStopped()

    def test_a_step_without_an_answer_stops(self):
        for name, boot in (("check", "old"), ("enable", "old"), ("facts", "old"), ("ask", "old"), ("facts", "new"), ("ask", "new")):
            with self.subTest(name=name, boot=boot):
                self.setUp()
                (self.d / f"{name}.{boot}").unlink()
                rc, res = self.go()
                self.assertEqual((rc, res["verdict"]), (1, "UNTESTED"))
                self.assertStopped()

    def assertNotTouched(self):
        self.assertNotIn("stop-instances", self.calls())
        self.assertNotIn("shutdown", self.calls())
        self.assertNotIn("systemctl disable", self.calls())
        self.assertNotIn("reboot.py", self.calls())

    def test_gpu_up_starts_nothing(self):
        self.flag("no_start")
        rc, res = self.go()
        self.assertEqual((rc, res["verdict"], res["instance_ours"]), (2, "UNTESTED", False))
        self.assertNotTouched()

    def test_somebody_else_started_the_host_first(self):
        self.flag("taken")  # between our first look and start-instances
        rc, res = self.go()
        self.assertEqual((rc, res["verdict"], res["instance_ours"]), (2, "UNTESTED", False))
        self.assertNotTouched()
        self.assertEqual((self.d / "state").read_text().strip(), "running")
        self.assertIn("NOT STARTED BY THIS RUN", self.printed)

    def test_no_reboot_without_the_on_host_stop(self):
        for flag in ("no_arm", "arm_disabled"):
            with self.subTest(flag):
                self.setUp()
                self.flag(flag)
                rc, res = self.go()
                self.assertEqual((rc, res["verdict"]), (1, "UNTESTED"))
                self.assertNotIn("sudo reboot", self.calls())
                self.assertStopped()

    def test_login_and_ssh_gone_after_the_reboot_leaves_the_on_host_stop(self):
        self.flag("no_return", "sso_gone")
        rc, res = self.go(BACK_TRY_S=0.3, STOP_S=0.3)
        self.assertEqual((rc, res["stop_timer_removed"]), (4, False))
        text = (self.d / f"etc/{R.STOP_UNIT}.timer").read_text()
        self.assertEqual(int(re.search(r"OnBootSec=(\d+)min", text)[1]), res["on_host_stop_min_after_boot"])
        self.assertIn(R.STOP_UNIT, self.printed)
        self.assertIn(f"-le {res['on_host_stop_deadline']} ]", (self.d / f"etc/{R.STOP_UNIT}.service").read_text())
        self.assertAlmostEqual(res["on_host_stop_deadline"], time.time() + 3600, delta=180)

    def test_the_reboot_never_returns(self):
        self.flag("no_return")
        rc, res = self.go(BACK_TRY_S=0.3)
        self.assertEqual((rc, res["verdict"], res["units_disabled"]), (1, "UNTESTED", False))
        self.assertIn("UNITS MAY STILL BE ENABLED", self.printed)
        self.assertStopped()

    def test_the_host_does_not_reboot(self):
        self.flag("no_reboot")
        rc, res = self.go()
        self.assertEqual((rc, res["verdict"], res["units_disabled"]), (1, "UNTESTED", True))
        self.assertStopped()

    def test_never_ready_after_the_reboot_is_a_fail_with_evidence(self):
        self.put("ready", "new", {"readyz": 503, "uptime_s": R.READY_S + 5.0})
        rc, res = self.go()
        self.assertEqual((rc, res["verdict"], res["units_disabled"]), (1, "FAIL", True))
        self.assertEqual((self.out / "evidence.txt").read_text(), "journal")
        self.assertStopped()

    def test_the_time_limit_ends_the_work(self):
        self.flag("hang_ready")
        t0 = time.time()
        rc, res = self.go(WORK_S=3)
        self.assertLess(time.time() - t0, 20)
        self.assertEqual((rc, res["verdict"]), (1, "UNTESTED"))
        self.assertIn("SIGALRM", res["error"])
        self.assertStopped()

    def test_too_little_time_left_for_the_reboot(self):
        rc, res = self.go(WORK_S=R.AFTER_S - 10)
        self.assertEqual(res["verdict"], "UNTESTED")
        self.assertNotIn("sudo reboot", self.calls())
        self.assertStopped()

    def test_aws_cannot_stop_it(self):
        self.flag("no_stop")
        rc, res = self.go(STOP_S=0.3)
        self.assertEqual((rc, res["instance_stopped"]), (4, False))
        self.assertIn("sudo shutdown -h now", self.calls())  # over ssh instead
        self.assertIn("NOT CONFIRMED STOPPED", self.printed)

    def test_refusals_touch_nothing(self):
        rc, res = self.go(now=dt.datetime(2026, 12, 21, 20, 30, tzinfo=G.TZ))
        self.assertEqual((rc, res, self.calls()), (2, None, ""))
        (self.d / "state").write_text("running\n")  # somebody's job: not ours to stop
        rc, res = self.go()
        self.assertEqual((rc, res), (2, None))
        self.flag("no_login")
        self.assertEqual(self.go()[0], 2)
        self.assertNotIn("start-instances", self.calls())
        self.assertNotIn("stop-instances", self.calls())

    def test_the_on_host_stop_is_inside_the_hour_and_after_the_work(self):
        for elapsed in (0, 300, 60 + R.WORK_S - R.AFTER_S):
            at = elapsed / 60 + R.stop_minutes(elapsed)  # when a reboot took no time
            self.assertLessEqual(at + 5, R.LIMIT_MIN)
            self.assertGreater(at, (60 + R.WORK_S + 120) / 60)

    def test_an_old_result_is_set_aside(self):
        self.out.mkdir()
        (self.out / "result.json").write_text('{"verdict": "PASS"}')
        self.flag("no_start")
        self.assertEqual(self.go()[1]["verdict"], "UNTESTED")
        self.assertEqual(len(list(self.out.glob("result.json.*"))), 1)

    def interrupted(self, sig: signal.Signals) -> tuple[int, dict]:
        """The command as a process of its own; the signal comes once the fake hangs."""
        code = ("import sys, datetime as dt; sys.path.insert(0, %r); import reboot as R, gpu_prod1 as G; from pathlib import Path; "
                "R.now_tw = lambda: dt.datetime(2026, 12, 21, 10, 0, tzinfo=G.TZ); R.POLL_S = 0.01; "
                "sys.exit(R.run(Path(%r)))" % (str(HERE), str(self.out)))
        p = subprocess.Popen([sys.executable, "-c", code], env=os.environ | self.env, stdout=subprocess.PIPE, text=True)
        for _ in range(600):
            if (self.d / "hanging").exists():
                break
            time.sleep(0.05)
        if sig == signal.SIGHUP:
            p.stdout.close()  # the terminal is gone as well
        p.send_signal(sig)
        rc = p.wait(30)
        p.stdout.close()
        res = json.loads((self.out / "result.json").read_text())
        self.assertIn(sig.name, res["error"])
        return rc, res

    def test_signals_stop_the_host(self):
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            with self.subTest(sig=sig):
                self.setUp()
                self.flag("hang_ready")
                self.assertIn(self.interrupted(sig)[0], (1, 120))  # 120: python could not flush to the closed terminal
                self.assertStopped()
                self.assertTrue((self.d / "disabled").exists())

    def test_ctrl_c_while_start_instances_is_on_its_way(self):
        self.flag("slow_start")  # its answer is waited for: it says whose start it was
        rc, res = self.interrupted(signal.SIGINT)
        self.assertEqual((rc, res["instance_ours"]), (1, True))
        self.assertStopped()
        self.setUp()
        self.flag("slow_start", "taken")
        rc, res = self.interrupted(signal.SIGINT)
        self.assertEqual((rc, res["instance_ours"]), (2, False))
        self.assertNotTouched()

    def test_dry_run_contacts_nothing(self):
        r = subprocess.run(["bash", str(ROOT / "gpu_reboot.sh"), "--dry-run", "--out", str(self.out)], env=os.environ | self.env,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        for word in ("gpu_up.sh", "enable --now", "sudo reboot", "readyz", "disable", "stop-instances", R.COMMIT[:7]):
            self.assertIn(word, r.stdout)
        self.assertEqual((self.calls(), self.out.exists()), ("", False))


class TestS5Row(unittest.TestCase):
    def row(self, reboot: dict | None) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            pub, f = Path(tmp) / "s5", Path(tmp) / "reboot.json"
            (pub / "install").mkdir(parents=True)
            (pub / "install/result.json").write_text(json.dumps({"release_id": R.RELEASE}))
            if reboot is not None:
                f.write_text(json.dumps(reboot))
            lines = s5.verdicts({"phases": {"install": "complete"}}, pub, f if reboot is not None else None)
        return next(x for x in lines if x["item"] == "重開機後恢復")

    def test_the_row_follows_the_reboot_result(self):
        self.assertEqual(self.row(None)["verdict"], "UNTESTED")
        for r in (GOOD, changed("after", readyz=503), changed("after", boot_id="old")):
            self.assertEqual(self.row(r | R.judge(r))["verdict"], R.judge(r)["verdict"])
        self.assertEqual(self.row({})["verdict"], "UNTESTED")

    def test_a_result_of_another_release_does_not_count(self):
        r = changed("after", release="other") | {"passed": True, "verdict": "PASS"}
        self.assertEqual(self.row(r)["verdict"], "UNTESTED")


if __name__ == "__main__":
    unittest.main()
