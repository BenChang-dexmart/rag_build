#!/usr/bin/env python3
"""S5 「重開機後恢復」 (PLAN 九-6): does the installed stack come back by itself after a reboot of the GPU host?

  bash gpu_reboot.sh [--dry-run] [--out DIR]          laptop side (`run`); about 20-25 min, 60 at most
  python3 eval/run2/s5.py table --results OUT/s5 --reboot DIR/result.json      the S5 table with this result's row

It tests the release the S5 session of 2026-12-20 left on the host's disk (COMMIT, RELEASE) and refuses any other; it never
re-runs install.sh, which would rebuild what S5 measured. The units are enabled with install.sh's own line for
--enable-at-boot, and disabled again at the end: the host is shared, and vLLM would take the GPU at its next boot.
Stopping. The laptop stops the host on every path (failure, signal, lost ssh, WORK_S), but only a host this run started:
gpu_up.sh said `pending`. With `running`, or no answer, it is taken as somebody else's: no disable, no stop, exit 2 (4 when
gpu_up.sh gave no answer and the host is not stopped). A signal during gpu_up.sh waits for a start-instances on its way
(60 s at most), because its answer decides that. Should the laptop lose its login or network, the host stops itself:
`shutdown -h` before the reboot, and for the new boot a systemd timer (STOP_UNIT), read back before the reboot is allowed;
it fires once (it deletes itself first), 55 min after the start of this run plus the time the reboot takes.
No manual start: every unit must have started before the first ssh login of the new boot, or been restarted by systemd.
vLLM's running process must be older than that login in any case: gpu_up.sh runs nvidia-smi at login, which may create the
device nodes a boot left out.
Verdict (judge): FAIL when an observed fact is against it, UNTESTED when a fact is missing or no reboot happened.
Exit: 0 PASS; 1 FAIL / UNTESTED, or units left enabled; 2 refused, or the host is not this run's; 4 host not confirmed stopped.
The `host` commands run on the host from a copy in /home/ubuntu/reboot; each prints one JSON line. No password is printed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

OPT = Path("/opt/dexmart-rag")
HERE = Path(__file__).resolve()
# on the host this file is a lone copy and gpu_prod1.py is the installed one
sys.path.insert(0, str(OPT / "app" if HERE.parent.name == "reboot" else HERE.parent.parent.parent))

COMMIT = "d830c6e018b5e500916648a566b4ab8f7bc909e0"  # tag v1-int4-freeze
RELEASE = "cb59c81f5da08e2d266f5d8eb49d82acd0de9b8003c35bc78c49fcbbf60a1a1b"  # gpu_job/e2e-int4/out/s5/install/result.json
UNITS = ("dexmart-rag-nft.service", "dexmart-rag-vllm.service", "dexmart-rag-web.service", "dexmart-rag-worker@L3.service",
         "dexmart-rag-anchor.timer", "dexmart-rag-backup.timer", "dexmart-rag-daily.timer", "dexmart-rag-docgap-rd.timer",
         "dexmart-rag-docgap-export.timer", "dexmart-rag-uptime.service")  # install.sh step 10 with BOOT=1
VLLM, WORKER = "dexmart-rag-vllm.service", "dexmart-rag-worker@L3.service"
COUNTS = ("users", "audit_rows", "log_rows")

# --- host side ---------------------------------------------------------------------------------------------------------
S5_WORK, UNIT_DIR, WORK = Path("/home/ubuntu/e2e/s5"), Path("/etc/systemd/system"), Path("/home/ubuntu/reboot/work")
COUNT_READ = """
import json
from deploy import logstore
from deploy.config import Config
c = Config.from_env()
audit, users = c.state / "audit_tiers.jsonl", c.state / "users.json"
print(json.dumps({"users": len(json.loads(users.read_text("utf-8"))) if users.exists() else 0,
                  "audit_rows": len(logstore.read_records(audit)[0]) if audit.exists() else 0,
                  "log_rows": len(logstore._all_records(c))}))
"""


def install_problems() -> list[str]:
    """Why the install on this disk is not the one S5 measured; [] when it is."""
    if not (OPT / "app" / "gpu_prod1.py").is_file():
        return ["nothing is installed in /opt/dexmart-rag/app"]
    out = []
    mark = OPT / "app" / "deploy" / ".source_commit"
    if not mark.is_file() or mark.read_text().strip() != COMMIT:
        out.append(f"the installed code is not commit {COMMIT[:7]}")
    cur = OPT / "releases" / "current"
    rid = Path(os.readlink(cur)).name if cur.is_symlink() else "none"
    if rid != RELEASE:
        out.append(f"the current release is {rid[:12]}, not {RELEASE[:12]}")
    elif json.loads((cur / "manifest.json").read_text()).get("git_commit") != COMMIT:
        out.append(f"the release manifest does not name commit {COMMIT[:7]}")
    gone = [u for u in UNITS if not (UNIT_DIR / u.replace("@L3", "@")).is_file()]
    if gone:
        out.append("unit files missing: " + ", ".join(gone))
    creds = S5_WORK / "private" / "creds.json"
    if not creds.is_file() or "regress" not in json.loads(creds.read_text()):
        out.append("the S5 session's test user password is not on the host")
    if not (S5_WORK / "private" / "t48-config.json").is_file():
        out.append("the S5 session's t48 config is not on the host")
    return out


def session():
    """gpu_prod1's session over the installed code, in a work directory of its own, with the S5 session's test user."""
    import gpu_prod1 as G
    app = OPT / "app"
    q = app / "eval" / "mvp3_dev.jsonl"
    s = G.Session(WORK, G.Host(app, WORK / "private"), time.time() + 3600, q, q, app, app, app, app)
    s.conf_path = S5_WORK / "private" / "t48-config.json"
    s.creds = lambda: json.loads((S5_WORK / "private" / "creds.json").read_text())
    return s


def unit_states(s) -> dict:
    props = ("ActiveState,SubState,UnitFileState,NRestarts,ActiveEnterTimestamp,ActiveEnterTimestampMonotonic,"
             "InactiveExitTimestampMonotonic,ExecMainStartTimestampMonotonic")
    return {u: dict(x.split("=", 1) for x in s.h.run(["systemctl", "show", "-p", props, u]).stdout.splitlines() if "=" in x)
            for u in UNITS}


def first_in_journal(s, start: str, *match: str) -> float | None:
    """Seconds after boot of this boot's first journal message that begins with `start`."""
    out = s.h.run(["sudo", "journalctl", "-b", *match, "-o", "json", "--no-pager"], check=False).stdout
    for x in map(json.loads, filter(None, out.splitlines())):
        if str(x.get("MESSAGE")).startswith(start):
            return round(int(x["__MONOTONIC_TIMESTAMP"]) / 1e6, 1)
    return None


def boot_id() -> str:
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip()


def host_check(s) -> dict:
    s.guard()  # no DEMO, the web port free, the GPU free
    return {"units": unit_states(s)}


def host_enable(s) -> dict:
    s.h.sudo("systemctl", "enable", "--now", *UNITS, timeout=300)
    return {"ok": True}


def host_ready(s) -> dict:
    return {"readyz": s.h.readyz(s.base()), "uptime_s": float(Path("/proc/uptime").read_text().split()[0])}


def host_facts(s) -> dict:
    counts = json.loads(s.h.asd("-c", COUNT_READ).stdout.splitlines()[-1])
    return {"boot_id": boot_id(), "release": s.h.current_release(), "units": unit_states(s),
            "first_login_s": first_in_journal(s, "Accepted ", "-t", "sshd", "-t", "sshd-session"),
            "vllm_first_start_s": first_in_journal(s, "Started ", "-u", VLLM)} | counts


def host_ask(s) -> dict:
    """The first development question, as the S5 test user. A day closure (a new day's first minute of the web process)
    answers 503 outside_hours for a moment: asked again, and counted."""
    import gpu_prod1 as G
    row, c = G.rows(s.dev_q)[0], s.client("regress")
    for again in range(4):
        t0 = s.h.now()
        r = c.post("/api/ask", json={"question": row["question"]})
        b = r.json()
        if b.get("status") != "outside_hours":
            break
        s.h.sleep(10)
    return {"id": row.get("id"), "http": r.status_code, "s": round(s.h.now() - t0, 1), "asked_again": again} | {
        k: b.get(k) for k in ("status", "reply", "release_id", "request_id", "model")}


def host_evidence(s) -> dict:
    s.start_evidence()
    w = s.h.run(["sudo", "journalctl", "-b", "-u", "dexmart-rag-worker@L3.service", "-n", "60", "--no-pager"], check=False).stdout
    return {"text": (s.pub / "start" / "evidence.txt").read_text() + "## worker journal\n" + w}


def host(name: str) -> int:
    try:
        if name == "check" and (problems := install_problems()):
            out = {"refused": "; ".join(problems)}
        else:
            out = globals()["host_" + name](session())
    except Exception as e:  # noqa: BLE001 - Refused / HostError carry fixed text; others only their class
        import traceback
        traceback.print_exc()  # stderr: the laptop's run.log
        out = {"refused": f"{type(e).__name__}: {e}" if type(e).__name__ in ("Refused", "HostError") else type(e).__name__}
    print(json.dumps(out, ensure_ascii=False))
    return 1 if "refused" in out else 0


# --- verdict -----------------------------------------------------------------------------------------------------------
READY_S = 1200  # boot to readyz 200


def unattended(after: dict) -> tuple[bool | None, list[str]]:
    """(True, []) when no unit can owe its start to a login; else None with the reasons: a late start proves nothing."""
    login, notes = after.get("first_login_s"), []
    if login is None or after.get("vllm_first_start_s") is None:
        return None, ["the first login or vLLM's first start is not in the journal"]
    for u in UNITS:
        x = (after.get("units") or {}).get(u) or {}
        at = lambda k: int(x.get(k) or 0) / 1e6  # noqa: E731 - 0: systemd has no such time
        began, main, restarts = at("InactiveExitTimestampMonotonic"), at("ExecMainStartTimestampMonotonic"), x.get("NRestarts")
        if not began or (u == VLLM and (not main or restarts is None)):
            notes.append(f"{u}: no start time")
        elif u == VLLM and max(began, main) >= login:
            notes.append(f"{u}: the running process started at {main:.0f} s, after the first login at {login:.0f} s "
                         f"(NRestarts {restarts}); gpu_up.sh's nvidia-smi may have created its device nodes")
        elif began >= login and not int(restarts or 0):  # a manual start sets NRestarts back to 0
            notes.append(f"{u}: started at {began:.0f} s, after the first login at {login:.0f} s")
    return (None if notes else True), notes


def judge(res: dict) -> dict:
    """{checks: {name: True | False | None (not observed)}, notes, verdict, passed: True | False | None}."""
    b, a = res.get("before") or {}, res.get("after") or {}
    qb, qa = b.get("ask") or {}, a.get("ask") or {}

    def known(ok, *values):
        return None if any(v is None for v in values) else bool(ok(*values))

    states, files = ([((a.get("units") or {}).get(u) or {}).get(k) for u in UNITS] for k in ("ActiveState", "UnitFileState"))
    alone, notes = unattended(a)
    rel = (b.get("release"), qb.get("release_id"), a.get("release"), qa.get("release_id"))
    checks = {"boot_id_changed": known(lambda x, y: x != y, b.get("boot_id"), a.get("boot_id")),
              "units_active": known(lambda *x: all(v == "active" for v in x), *states),
              "units_enabled": known(lambda *x: all(v == "enabled" for v in x), *files),
              "started_before_any_login": alone,
              "ready_in_time": known(lambda code, s: code == 200 and s <= READY_S, a.get("readyz"), a.get("ready_s")),
              "same_answer": known(lambda *_: qa["http"] == 200 and qa["status"] == qb["status"], qb.get("status"),
                                   qa.get("http"), qa.get("status")) if qb.get("http") == 200 else None,
              "same_release": known(lambda *x: len(set(x)) == 1, *rel)}
    checks |= {f"{k}_kept": known(lambda x, y: y >= x, b.get(k), a.get(k)) for k in COUNTS}
    got = checks.values()
    passed = None if checks["boot_id_changed"] is not True else False if False in got else None if None in got else True
    return {"checks": checks, "notes": notes, "passed": passed, "verdict": {True: "PASS", False: "FAIL", None: "UNTESTED"}[passed]}


# --- laptop side -------------------------------------------------------------------------------------------------------
GPU_UP = "/data/Dexmart/rag/gpu_up.sh"
OUT = Path("/data/Dexmart/rag/gpu_job/reboot-int4")
AWS = ["aws", "--profile", "isaac", "--region", "ap-northeast-1", "ec2"]
ID = "i-0c69a8517c63b94f1"
STOP_CMD = f"AWS_PROFILE=isaac aws ec2 stop-instances --instance-ids {ID} --region ap-northeast-1"
SSH = ["ssh", "-p", "2222", "-i", os.path.expanduser("~/.ssh/isaac_gpu"), "-o", "BatchMode=yes", "-o",
       "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=10", "-o",
       "ServerAliveCountMax=3", "ubuntu@127.0.0.1"]
HOST_PY = "cd /home/ubuntu/reboot && PYTHONDONTWRITEBYTECODE=1 /home/ubuntu/rag/.venv-llm/bin/python /home/ubuntu/reboot/reboot.py host "
DISABLE = f"sudo systemctl disable {' '.join(UNITS)} >/dev/null 2>&1; systemctl is-enabled {' '.join(UNITS)} 2>&1"
UNIT_ETC, STOP_UNIT = "/etc/systemd/system", "dexmart-reboot-stop"
STOP_FILES = [f"{UNIT_ETC}/{STOP_UNIT}.timer", f"{UNIT_ETC}/{STOP_UNIT}.service", f"{UNIT_ETC}/timers.target.wants/{STOP_UNIT}.timer"]
# the shutdown first, so that the host is never without a stop; +6, because logins are closed 5 min before it
FINISH = (f"sudo shutdown -h +6 >/dev/null 2>&1; sudo systemctl disable --now {STOP_UNIT}.timer >/dev/null 2>&1; "
          f"sudo rm -f {' '.join(STOP_FILES)}; ls {' '.join(STOP_FILES)} 2>/dev/null | sed 's/^/left /'; " + DISABLE)
LIMIT_MIN, LAST = 60, dt.time(21, 10)  # the whole run; Taiwan time
WORK_S, STOP_S = 46 * 60, 600  # the first state (1) + 46 + disable and evidence (2) + the stop (10) = 59 min
UP_S, BEFORE_S, BACK_S, BACK_TRY_S, POLL_S = 900, 900, 600, 150, 10
SETTLE_S = 120  # no login while the host boots: the units start first (unattended)
AFTER_S = 26 * 60  # the reboot (4) + READY_S + the question (2): with less left the reboot is not started
SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGALRM)


class Ended(BaseException):
    """A signal, or the time limit (SIGALRM)."""


class Drill(RuntimeError):
    """The drill cannot go on; fixed text."""


def now_tw() -> dt.datetime:
    import gpu_prod1 as G
    return G.now_tw()


def launch_ok(now: dt.datetime) -> bool:
    return (now.replace(hour=LAST.hour, minute=LAST.minute, second=0, microsecond=0) - now).total_seconds() >= LIMIT_MIN * 60


def stop_minutes(elapsed_s: float) -> int:
    """Minutes for the on-host stop, `elapsed_s` into the run: 5 are kept for the reboot itself."""
    return int((LIMIT_MIN * 60 - elapsed_s) // 60) - 5


def stop_deadline(now: float, elapsed_s: float) -> int:
    """The epoch after which the on-host stop only deletes itself: the end of this run's hour and 2 min."""
    return int(now - elapsed_s) + (LIMIT_MIN + 2) * 60


def stop_units(minutes: int, deadline: int) -> dict[str, str]:
    """Left on the disk (the host stopped before it fired), it must not power off somebody's later boot: past `deadline`
    it only deletes itself. Assumes that the laptop's clock and the host's agree within about 2 min when it fires; that
    is over 30 min after the boot, so NTP should have set the host's, and the EC2 RTC is normally right from the start."""
    return {f"{STOP_UNIT}.timer": f"""[Unit]
Description=One-shot stop of the reboot drill (eval/run2/reboot.py); deletes itself
[Timer]
OnBootSec={minutes}min
AccuracySec=10s
[Install]
WantedBy=timers.target
""", f"{STOP_UNIT}.service": f"""[Unit]
Description=One-shot stop of the reboot drill: deletes itself, then powers off unless its run is over
[Service]
Type=oneshot
ExecStart=/bin/sh -c 'systemctl disable {STOP_UNIT}.timer; rm -f {' '.join(STOP_FILES)}; sync; if [ $$(date +%%s) -le {deadline} ]; then systemctl poweroff; fi'
"""}


class Run:
    def __init__(self, out: Path):
        self.out, self.res, self.reached = out, {"commit": COMMIT, "release": RELEASE}, False
        self.t0, self.ours = time.monotonic(), None  # ours: this run started the host (gpu_up.sh); None: not known

    def say(self, msg: str) -> None:
        line = f"{dt.datetime.now():%H:%M:%S} reboot: {msg}"
        for f in (lambda: print(line, flush=True), lambda: self.log(line)):
            try:  # a closed terminal or a full disk must not keep the host running
                f()
            except (OSError, ValueError):
                pass

    def log(self, text: str) -> None:
        with open(self.out / "run.log", "a") as f:
            f.write(text + "\n")

    def save(self) -> None:
        self.res |= judge(self.res)
        try:
            (self.out / "result.json").write_text(json.dumps(self.res, ensure_ascii=False, indent=1) + "\n")
        except OSError as e:
            self.say(f"result.json not written ({type(e).__name__})")

    def sh(self, cmd: list[str], timeout: float, stdin: str | None = None) -> tuple[int, str]:
        """(exit status, stdout); 124 after the timeout. Whatever ends this call ends the command's whole process group."""
        with open(os.devnull if not self.out.is_dir() else self.out / "run.log", "a") as err:
            p = subprocess.Popen(cmd, stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=err, text=True, start_new_session=True)
            try:
                out = p.communicate(stdin, timeout=timeout)[0]
                return p.returncode, out
            except subprocess.TimeoutExpired:
                return 124, ""
            finally:
                if p.poll() is None:
                    os.killpg(p.pid, signal.SIGKILL)
                    p.wait()
                p.stdout.close()

    def ssh(self, command: str, timeout: float = 60, stdin: str | None = None) -> tuple[int, str]:
        return self.sh([*SSH, command], timeout, stdin)

    def state(self, timeout: float = 60) -> str | None:
        rc, out = self.sh([*AWS, "describe-instances", "--instance-ids", ID, "--query",
                           "Reservations[0].Instances[0].State.Name", "--output", "text"], timeout)
        return out.strip() or None if rc == 0 else None

    def host(self, name: str, timeout: float = 90) -> dict | None:
        """The JSON of one host command, None when it gave none (ssh lost, a crash)."""
        try:
            got = json.loads(self.ssh(HOST_PY + name, timeout)[1].strip().splitlines()[-1])
        except (IndexError, ValueError):
            return None
        return got if isinstance(got, dict) else None

    def need(self, name: str, timeout: float = 90) -> dict:
        got = self.host(name, timeout)
        if got is None or "refused" in got:
            raise Drill(f"host {name}: {'no answer' if got is None else got['refused']}")
        return got

    def gpu_up(self, timeout: float) -> int:
        """Its output goes to a file, so that its `host pending|running` is known whatever ends it."""
        until = (dt.datetime.now() + dt.timedelta(minutes=8)).strftime("%H:%M")  # its retry while AWS has no free host
        f = self.out / "gpu_up.out"
        with open(f, "w") as out:
            p = subprocess.Popen(["bash", GPU_UP, until], stdin=subprocess.DEVNULL, stdout=out, stderr=out, start_new_session=True)
        try:
            return p.wait(timeout)
        except subprocess.TimeoutExpired:
            return 124
        finally:
            if self.ours is None:  # a start-instances on its way is never cut: its answer says whose start it was
                end, quiet = time.monotonic() + 60, 0
                while p.poll() is None and quiet < 10 and time.monotonic() < end:
                    quiet = 0 if subprocess.run(["pgrep", "-g", str(p.pid), "-f", "start-instances"],
                                                stdout=subprocess.DEVNULL).returncode == 0 else quiet + 1
                    time.sleep(0.1)
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
            text = f.read_text()
            self.log(text.rstrip())
            if self.ours is None:
                self.ours = True if "gpu_up: host pending" in text else False if "gpu_up: host running" in text else None

    def boot_id(self) -> str:
        return self.ssh("cat /proc/sys/kernel/random/boot_id", 30)[1].strip()

    def reconnect(self) -> None:
        """gpu_up.sh again: on a running host it only waits for SSM, the tunnel and ssh. The old tunnel unit goes first:
        gpu_up keeps an active one, and a session from before the reboot can stay active and dead."""
        st = self.state()
        if st not in ("running", None):  # gpu_up would start it again
            raise Drill(f"the instance is {st}")
        self.sh(["systemctl", "--user", "stop", "dexmart-ssh22"], 30)
        self.gpu_up(BACK_TRY_S)

    def arm(self) -> None:
        """The stop for the next boot, enabled and read back; no reboot without it."""
        elapsed = time.monotonic() - self.t0
        m, deadline = stop_minutes(elapsed), stop_deadline(time.time(), elapsed)
        units = stop_units(m, deadline)
        self.res |= {"on_host_stop_min_after_boot": m, "on_host_stop_deadline": deadline}
        script = "set -e\n" + "".join(f"cat > {UNIT_ETC}/{n} <<'EOF'\n{t}EOF\n" for n, t in units.items())
        self.ssh("sudo sh", 60, script + f"systemctl daemon-reload\nsystemctl enable {STOP_UNIT}.timer\nsync\n")
        rc, got = self.ssh(f"systemctl is-enabled {STOP_UNIT}.timer; cat {STOP_FILES[0]} {STOP_FILES[1]}", 30)
        if rc or got != "enabled\n" + "".join(units.values()):
            raise Drill("the on-host stop for the next boot could not be confirmed; no reboot")

    def back(self, old: str) -> str:
        end = time.monotonic() + BACK_S
        time.sleep(SETTLE_S)
        while time.monotonic() < end:
            time.sleep(POLL_S)
            self.reconnect()
            b = self.boot_id()
            if b and b != old:
                return b
        raise Drill("no ssh to a new boot of the host within the limit")

    def wait_ready(self, limit_s: float, since_boot: bool) -> dict:
        """Polls only. The seconds are the host's uptime at the first 200 (since_boot), else the time waited here."""
        t0, fails, last = time.monotonic(), 0, {}
        while True:
            got = self.host("ready", 60)
            waited = time.monotonic() - t0
            if got and "readyz" in got:
                fails, s = 0, got["uptime_s"] if since_boot else waited
                last = {"readyz": got["readyz"], "ready_s": round(s, 1)}
                if got["readyz"] == 200 or s > limit_s:
                    return last
            else:
                fails += 1
                if waited > limit_s:
                    return last  # what was last seen; {} (UNTESTED) when nothing was
                if fails % 3 == 0:
                    self.reconnect()
            time.sleep(POLL_S)

    def work(self, end: float) -> None:
        res = self.res
        rc = self.gpu_up(UP_S)
        if not self.ours:
            raise Drill("gpu_up.sh did not start the host")
        if rc:
            raise Drill(f"gpu_up.sh ended with {rc} (run.log)")
        self.reached = True
        self.ssh(f"sudo shutdown -h +{stop_minutes(time.monotonic() - self.t0)}")
        if self.ssh("mkdir -p /home/ubuntu/reboot && cat > /home/ubuntu/reboot/reboot.py", 60, HERE.read_text("utf-8"))[0]:
            raise Drill("reboot.py was not copied to the host")
        res["units_at_start"] = self.need("check").get("units")  # all disabled, unless an earlier drill was cut off
        self.say("the installed release is the S5 one; enabling its units")
        self.need("enable", 330)
        ready = self.wait_ready(BEFORE_S, False)
        if ready.get("readyz") != 200:
            raise Drill("the service was not ready before the reboot")
        res["before"] = ready | {"ask": self.need("ask", 400)}
        res["before"] |= self.need("facts")
        self.save()
        b = res["before"]
        if b["ask"].get("http") != 200 or b["release"] != RELEASE:
            raise Drill("the question was not answered by the S5 release before the reboot")
        if off := [u for u in UNITS if b["units"].get(u, {}).get("UnitFileState") != "enabled"]:
            raise Drill("not enabled before the reboot: " + ", ".join(off))
        if end - time.monotonic() < AFTER_S:
            raise Drill("too little time left for the reboot")
        self.say(f"ready after {ready['ready_s']} s, question {b['ask']['status']}; rebooting")
        self.arm()
        self.ssh("sudo reboot", 30)  # the connection drops: its status says nothing
        new = self.back(b["boot_id"])
        if self.ssh(f"systemctl is-active {STOP_UNIT}.timer", 30)[1].strip() != "active":
            self.ssh(f"sudo shutdown -h +{max(1, stop_minutes(time.monotonic() - self.t0))}")
        self.say("ssh is back on a new boot; waiting for readyz, nothing is started by hand")
        res["after"] = {"boot_id": new} | self.wait_ready(READY_S, True)
        self.save()
        res["after"] |= self.need("facts")  # before this drill's login and question add rows
        self.save()
        if res["after"].get("readyz") == 200:
            self.say(f"readyz 200 at {res['after']['ready_s']} s after boot")
            res["after"]["ask"] = self.need("ask", 400)

    def finish(self) -> None:
        """Signals are ignored here. Disable, evidence, stop; each bounded."""
        res = self.res
        if not self.reached:
            return
        if res["verdict"] != "PASS" and (got := self.host("evidence", 60)) and "text" in got:
            (self.out / "evidence.txt").write_text(got["text"])
        for _ in range(2):
            lines = self.ssh(FINISH, 30)[1].splitlines()
            left, states = [x for x in lines if x.startswith("left ")], [x for x in lines if not x.startswith("left ")]
            answered = len(states) == len(UNITS)
            if answered:
                break
        res["units_disabled"] = answered and all(x == "disabled" or "not-found" in x or "No such file" in x for x in states)
        res["stop_timer_removed"] = answered and not left
        if not (res["units_disabled"] and res["stop_timer_removed"]):
            self.say(f"UNITS MAY STILL BE ENABLED on the host, and {STOP_UNIT}.timer may still be there (it powers the host off "
                     f"only within this run's hour, later it just deletes itself). After its next start run there:  "
                     f"{FINISH}; sudo shutdown -c")

    def stop(self) -> bool:
        end = time.monotonic() + STOP_S

        def cap(s: float) -> float:  # no call outlives the limit
            return max(1.0, min(s, end - time.monotonic()))
        while True:
            rc, _ = self.sh([*AWS, "stop-instances", "--instance-ids", ID], cap(60))
            if rc == 0 and self.state(cap(60)) == "stopped":
                return True
            if rc:  # login expired, or a state AWS does not stop from
                self.ssh("sudo shutdown -h now", cap(20))
                if self.state(cap(60)) == "stopped":
                    return True
            if time.monotonic() > end:
                return False
            time.sleep(POLL_S)


def ended(sig, _frame):
    for s in SIGNALS:
        signal.signal(s, signal.SIG_IGN)
    raise Ended(signal.Signals(sig).name)


def run(out: Path) -> int:
    if not launch_ok(now_tw()):
        print(f"refused: fewer than {LIMIT_MIN} minutes before {LAST:%H:%M} Taiwan time; nothing was contacted")
        return 2
    r = Run(out)
    st = r.state()
    if st != "stopped":  # a running host is somebody's job: never ours to reboot or stop
        print("refused: the instance state could not be read; login?  aws sso login --profile isaac" if st is None
              else f"refused: the instance is {st}, not stopped; nothing was changed")
        return 2
    out.mkdir(parents=True, exist_ok=True)
    old = out / "result.json"
    if old.exists():
        old.rename(out / f"result.json.{time.time_ns()}")
    (out / "evidence.txt").unlink(missing_ok=True)
    r.res["started"] = now_tw().isoformat(timespec="seconds")
    stopped = False
    try:
        for s in SIGNALS:
            signal.signal(s, ended)
        signal.setitimer(signal.ITIMER_REAL, WORK_S)
        r.work(time.monotonic() + WORK_S)
    except (Exception, Ended) as e:  # noqa: BLE001
        r.res["error"] = f"{type(e).__name__}: {e}"
        r.say(r.res["error"])
    finally:
        for s in SIGNALS:
            signal.signal(s, signal.SIG_IGN)
        try:
            r.save()  # the verdict of what is known so far
            if r.ours:
                r.finish()
        except Exception as e:  # noqa: BLE001
            r.say(f"cleanup: {type(e).__name__}: {e}")
        finally:
            if r.ours:
                r.say("stopping the instance")
                stopped = r.stop()
            else:
                stopped = (st := r.state()) == "stopped"
    r.res |= {"instance_stopped": stopped, "instance_ours": bool(r.ours)}
    r.save()
    r.say(f"{r.res['verdict']} {json.dumps(r.res['checks'])} {'; '.join(r.res['notes'])}; {out}/result.json")
    if not r.ours:
        r.say(f"NOT STARTED BY THIS RUN: the instance is {st}; nothing was disabled or stopped"
              + ("" if stopped or r.ours is False else f". gpu_up.sh gave no answer; if nobody uses it:  {STOP_CMD}"))
        return 2 if stopped or r.ours is False else 4
    if not stopped:
        r.say(f"HOST NOT CONFIRMED STOPPED, stop it by hand:  {STOP_CMD}")
        return 4
    r.say("the instance is stopped")
    return 0 if r.res["passed"] and r.res.get("units_disabled") and r.res.get("stop_timer_removed") else 1


def dry_run(out: Path) -> int:
    print(f"""dry run: nothing is contacted. Release {RELEASE[:12]} of commit {COMMIT[:7]}; results in {out}
 0. refuse with fewer than {LIMIT_MIN} min before {LAST:%H:%M} Taiwan (now: {'ok' if launch_ok(now_tw()) else 'refused'}), or when the instance is not `stopped`
 1. bash {GPU_UP} (it must say `pending`: this run started the host; else leave it alone); on the host: shutdown -h within the hour; copy reboot.py to /home/ubuntu/reboot/
 2. check the installed commit, release, unit files and test user (refuse otherwise; install.sh is never re-run); GPU and web port free
    sudo systemctl enable --now {' '.join(UNITS)}
    readyz 200 within {BEFORE_S // 60} min; one development question; release, boot_id, unit states, users, audit and log rows
 3. install, enable and read back {STOP_UNIT}.timer (powers the new boot off once, 55 min into the run); sudo reboot (not with fewer than {AFTER_S // 60} min of the work time left)
 4. {SETTLE_S} s without a login; stop the tunnel unit dexmart-ssh22, {GPU_UP} again, until ssh shows another boot_id ({BACK_S // 60} min)
 5. poll readyz, start nothing; at most {READY_S // 60} min after boot
 6. the same facts (each unit enabled, active, started before the first login), then the same question
 7. {FINISH}
 8. {out}/result.json is written after every step; evidence.txt (unit journals) unless PASS; run.log
 9. on every path: {STOP_CMD}; wait for `stopped`, {STOP_S // 60} min at most
limits: work {WORK_S // 60} min, {LIMIT_MIN} min in all""")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--out", type=Path, default=OUT)
    sub.add_parser("host").add_argument("name", choices=("check", "enable", "ready", "facts", "ask", "evidence"))
    a = ap.parse_args()
    if a.cmd == "host":
        return host(a.name)
    return dry_run(a.out) if a.dry_run else run(a.out)


if __name__ == "__main__":
    sys.exit(main())
