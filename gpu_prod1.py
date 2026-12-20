#!/usr/bin/env python3
"""Prod-1 item 9 (a-e): the one self-stopping GPU session on the AWS benchmark host (driver; gpu_prod1.sh runs it
detached and shuts the host down afterwards).

  python3 gpu_prod1.py plan                                   the phase table and its total (minutes)
  python3 gpu_prod1.py check-launch [--now ISO]               exit 1 when less than the plan remains before 21:30 Taiwan
  python3 gpu_prod1.py run --work DIR --sealed-questions FILE [--deadline 21:15] [--cap-min 180]   (host only)

Order (MILESTONES Prod-1 item 9): preflight, install (install.sh --backend t48), start, 9a egress, 9b regression
(dev150, then the 206), 9c drills, 9d load, soak (cut to the deadline), 9e log. Each phase writes its result and a
COMPLETE marker; a re-run skips completed phases and resumes the regression by question id. The run ends at the earlier
of the absolute deadline (default 21:15 Taiwan; the host's schedule stops it at 22:00) and the time cap; the log phase
keeps its reserve.

Data handling: <work>/public is fetched to gpu_job/prod1 (counts, dev150 replies, load results, fixed-text log);
<work>/sealed holds the 206 per-id replies (fetched into /data/hw1-sealed/prod1); <work>/private (passwords, tracebacks,
install log) and the service's request log stay on the host. Question text of the 206 is never written to public/.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path
from zoneinfo import ZoneInfo

from deploy.config import SERVICE_MODEL, SERVICE_TIER_GB, vllm_args
from llm1_host import MODELS

TZ = ZoneInfo("Asia/Taipei")
# minutes; item 9's estimate + the copies / warm load. Host fix 2026-11-11: preflight +1 for the 2997be4 restore that
# gpu_prod1.sh runs first; install +5 for the encode-cache rebuild in the warm load (1,850 chunks through bge-m3 on
# CUDA; not measured on this host: the session reports the real install minutes)
PLAN = (("preflight", 5), ("install", 30), ("start", 10), ("egress", 1), ("regress_dev", 16), ("regress_sealed", 22),
        ("drills", 20), ("load", 22), ("soak", 30), ("log", 10))
LOG_RESERVE_MIN = 10
LAUNCH_LIMIT = dt.time(21, 30)  # operator 2026-11-10: the launcher refuses when less than the plan remains before 21:30
LOAD_STEPS = ((1, 3.0), (2, 3.0), (4, 3.0), (8, 3.0))  # (general users, minutes); then the mixed run
MIXED = (1, 2, 10.0)  # think users, general users, minutes
SOAK = (2, 30.0)

OPT = Path("/opt/dexmart-rag")
APP = OPT / "app"
# host fix 5: 8443 is the shared workstation's remote desktop (DCV); the session's web port goes into the t48 config
# (web_port), install.sh writes it to DEXRAG_PORT, and every phase reaches the web there (Session.base)
WEB_PORT = 8800
CA = str(OPT / "dexmart-rag-ca.crt")
HUB = "/var/lib/dexmart-rag/hf-cache/hub"
MODEL_NAME, TIER_GB = SERVICE_MODEL, SERVICE_TIER_GB
# host fix 4: the GPU memory the session needs is the tier's card (llm1_host.tier_util: vLLM pool + 9 GiB retrieval
# + 0.5 GiB driver); the remote-desktop agent is always on the GPU
GPU_NEED_MIB = round(TIER_GB * 1e9 / 2 ** 20)
ALLOWED_GPU_APPS = ("dcvagent",)  # host_facts 2026-11-11: /usr/lib/x86_64-linux-gnu/dcv/dcvagent, about 927 MiB
# The DEMO host's index, proven equal to the Fact-4 index (gpu_job/demo_2997be4/index_proof.json). The encode cache of
# that proof is gone (host_facts 2026-11-11); install.sh's warm load rebuilds it and the release pins the rebuilt one.
# The proof's cache hash is recorded beside it, not compared (host fix 6).
CHUNKS_SHA = "66c766a754e3247299ac50f0a4b1406a10bb2c492fa1c76e0485286a0a0d7d68"
PROOF_CACHE_SHA = "7bd482366520550fe26d46cda0ed69e9b8e3e326e4d0decb6378aa73183fdc26"
INDEX_FILES = ("index/spec_v3.jsonl", "index/graph1.jsonl", "index/cases.jsonl", "index/lookup_v3.jsonl")  # = the pack's
USERS = ["regress", "redacttest", "think0"] + [f"load{i}" for i in range(8)]
UNITS = ("dexmart-rag-vllm.service", "dexmart-rag-web.service", "dexmart-rag-worker@L3.service", "dexmart-rag-anchor.timer",
         "dexmart-rag-backup.timer", "dexmart-rag-daily.timer", "dexmart-rag-docgap-rd.timer",
         "dexmart-rag-docgap-export.timer")  # install.sh step 10
STORES = ("/var/lib/dexmart-rag", "/var/lib/dexmart-rag-handoff", "/var/lib/dexmart-rag-anchor", "/var/lib/dexmart-rag-export")
SCHEMA2_TEXT = ("question", "question_nfkc", "question_asked", "state", "reply", "claims")  # logstore.REDACTABLE, t48 record
# 9e, run as root on the host: item 5's test for one redacted request. (1) Every JSON entry in every service store that
# carries the request's id holds none of its schema-2 text fields (absent, empty, or "[redacted]"); scoped by request_id, so a
# reply text that other records legitimately share is not a failure. (2) The question (as written, and JSON-escaped)
# and every 8-character window of its random token are absent from every file.
REDACTION_SCAN = r"""
import json, pathlib, sys
q, token, rid, fields, roots = sys.argv[1], sys.argv[2], sys.argv[3], json.loads(sys.argv[4]), sys.argv[5:]
needles = {q, json.dumps(q)[1:-1]} | {token[i:i + 8] for i in range(len(token) - 7)}
out = {"files_scanned": 0, "files_with_the_question": 0, "entries_of_the_request": 0, "fields_left": []}
def walk(x, where):
    if isinstance(x, dict):
        if rid and x.get("request_id") == rid:
            out["entries_of_the_request"] += 1
            out["fields_left"] += [where + ":" + f for f in fields if x.get(f) not in (None, "", [], {}, "[redacted]")]
        for v in x.values():
            walk(v, where)
    elif isinstance(x, list):
        for v in x:
            walk(v, where)
for root in roots:
    for p in sorted(pathlib.Path(root).rglob("*")):
        if not p.is_file() or "hf-cache" in p.parts or "vllm" in p.parts:
            continue
        out["files_scanned"] += 1
        d = p.read_bytes().decode("utf-8", "replace")
        out["files_with_the_question"] += any(n in d for n in needles)
        try:
            walk(json.loads(d), p.name)  # a JSON file
        except ValueError:
            for part in d.splitlines():  # JSON lines
                try:
                    walk(json.loads(part), p.name)
                except ValueError:
                    pass
out["passed"] = out["entries_of_the_request"] > 0 and not out["fields_left"] and out["files_with_the_question"] == 0
print(json.dumps(out))
"""

# 9b (Fable 11-11): the chunk ids of the regression's requests, run as the service user (Session.chunk_ids). Request ids
# in on stdin; prints {request_id: [chunk id, ...]} for the `request` records found, ids only (no question or reply text).
CHUNK_IDS_READ = r"""
import json, sys
from deploy import logstore
from deploy.config import Config
want = set(json.load(sys.stdin))
out = {x["request_id"]: [str(c) for c in x.get("chunk_ids") or []] for _, x in logstore._all_records(Config.from_env())
       if x.get("kind") == "request" and x.get("request_id") in want}
print(json.dumps(out))
"""


class Refused(RuntimeError):
    """A host check that stops the session; its message is fixed text, so it goes to the public job log."""


class HostError(RuntimeError):
    """A failure of this driver's own host step (a command's exit status, a restarting unit); fixed text, published as
    Refused is (GPU run 2 S5: a bare "RuntimeError" hid which step failed)."""


def fact_problems(f: dict) -> list[str]:
    """Host facts install.sh and the units rely on that can be tested in seconds (step c fix round)."""
    out = []
    gb = lambda b: round(b / 2 ** 30, 1)  # noqa: E731
    margin = 5 * 2 ** 30
    if f["same_fs"] and f["free_var_lib"] < f["need_models"] + f["need_venv"] + margin:
        out.append(f"free disk {gb(f['free_var_lib'])} GB < models {gb(f['need_models'])} + venv {gb(f['need_venv'])} + 5 GB")
    if not f["same_fs"] and f["free_var_lib"] < f["need_models"] + margin:
        out.append(f"free disk on /var/lib {gb(f['free_var_lib'])} GB < models {gb(f['need_models'])} + 5 GB")
    if not f["same_fs"] and f["free_opt"] < f["need_venv"] + margin:
        out.append(f"free disk on /opt {gb(f['free_opt'])} GB < venv {gb(f['need_venv'])} + 5 GB")
    if not f["nft"]:
        out.append("no nft command (install.sh step 8)")
    if f["devices_missing"]:
        out.append(f"device nodes the units allow are missing: {', '.join(f['devices_missing'])}")
    if f["home_paths"]:
        out.append(f"venv entries point under /home (hidden by ProtectHome): {'; '.join(f['home_paths'][:3])}")
    return out


def now_tw() -> dt.datetime:
    return dt.datetime.now(TZ)


def plan_minutes() -> int:
    return sum(m for _, m in PLAN)


def at_today(hhmm: str, now: dt.datetime) -> dt.datetime:
    """'21:15' -> today 21:15 Taiwan; an ISO time with a zone is taken as given."""
    if "T" in hhmm:
        return dt.datetime.fromisoformat(hhmm).astimezone(TZ)
    h, m = map(int, hhmm.split(":"))
    return now.astimezone(TZ).replace(hour=h, minute=m, second=0, microsecond=0)


def launch_check(now: dt.datetime, plan_min: int | None = None) -> tuple[bool, float]:
    """(ok, minutes left before 21:30 Taiwan): refuse when fewer minutes remain than the plan needs."""
    left = (now.astimezone(TZ).replace(hour=LAUNCH_LIMIT.hour, minute=LAUNCH_LIMIT.minute, second=0, microsecond=0)
            - now.astimezone(TZ)).total_seconds() / 60
    return left >= (plan_minutes() if plan_min is None else plan_min), round(left, 1)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def rows(p: Path) -> list[dict]:
    return [json.loads(s) for s in p.read_text("utf-8").splitlines() if s.strip()]


class Host:
    """Every command, HTTP call and wait of the session; the CPU tests replace it with a stub."""

    def __init__(self, src: Path, private: Path):
        self.src, self.private = src, private

    def run(self, cmd: list[str], input: str | None = None, timeout: float = 3600, cwd: Path | None = None, check=True):
        """A hung command is killed as a process group (review fix 5): the job user's own group here, and under sudo a
        root `timeout` that ends the root side (the job user cannot signal root's processes)."""
        grace = 0
        if cmd[0] == "sudo":
            cmd, grace = ["sudo", "timeout", "--kill-after=30", str(int(timeout)), *cmd[1:]], 60
        with open(self.private / "commands.log", "a") as log:  # command lines and their output stay on the host
            log.write(f"$ {' '.join(cmd)}\n")
            log.flush()
            p = subprocess.Popen(cmd, stdin=subprocess.PIPE if input is not None else None, stdout=subprocess.PIPE,
                                 stderr=log, text=True, cwd=cwd, start_new_session=True)
            try:
                out = p.communicate(input, timeout=timeout + grace)[0]
            except subprocess.TimeoutExpired:
                self.kill_group(p)
                raise
            log.write(out[-4000:] + "\n")
        if check and p.returncode:
            raise HostError(f"command failed ({p.returncode}): {cmd[0]} {cmd[1] if len(cmd) > 1 else ''}")
        return subprocess.CompletedProcess(cmd, p.returncode, out)

    @staticmethod
    def kill_group(p: subprocess.Popen) -> None:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:  # gone already, or root's (ended by the root timeout)
            pass
        try:
            p.wait(30)
        except subprocess.TimeoutExpired:
            pass

    def sudo(self, *cmd: str, **kw):
        return self.run(["sudo", *cmd], **kw)

    def _asd_cmd(self, args) -> list[str]:
        env = [x for x in Path("/etc/dexmart-rag.env").read_text().split() if "=" in x and not x.startswith("#")]
        return ["sudo", "runuser", "-u", "dexrag", "--", "env", *env, str(OPT / "venv" / "bin" / "python"), *args]

    def asd(self, *args: str, **kw):
        """python as the service user with the service environment, from the installed code (deploy.* CLIs)."""
        return self.run(self._asd_cmd(args), cwd=APP, **kw)

    def asd_bg(self, limit_s: float, *args: str) -> subprocess.Popen:
        """In the background, ended by a root `timeout` after limit_s; reap() collects it."""
        cmd = self._asd_cmd(args)
        return subprocess.Popen(["sudo", "timeout", "--kill-after=30", str(int(limit_s)), *cmd[1:]], cwd=APP,
                                stdout=subprocess.PIPE, text=True, stderr=open(self.private / "background.err", "a"),
                                start_new_session=True)

    def bg(self, cmd: list[str]) -> subprocess.Popen:
        """As the job user, in the background, in its own process group; reap() ends it. Its stdin stays open as long as
        this process lives."""
        return subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                                stderr=open(self.private / "background.err", "a"), start_new_session=True)

    def reap(self, p: subprocess.Popen) -> str:
        """Its stdout; a process still running is killed as a group first, and the read is bounded."""
        if p.poll() is None:
            self.kill_group(p)
        try:
            return p.communicate(timeout=60)[0] or ""
        except subprocess.TimeoutExpired:
            return ""

    def current_release(self) -> str:
        return Path(os.readlink(OPT / "releases" / "current")).name

    def facts(self, venv: Path, snapshots: list[Path], units: list[Path]) -> dict:
        size = lambda root, follow: sum((f.stat() if follow else f.lstat()).st_size for f in root.rglob("*")  # noqa: E731
                                        if f.is_file() and (follow or not f.is_symlink()))
        sp = [x for x in venv.glob("lib/python3*/site-packages")]
        marks = [f for d in sp for pat in ("*.pth", "__editable__*", "*.egg-link") for f in d.glob(pat) if f.is_file()]
        devices = sorted({d for u in units for d in re.findall(r"^DeviceAllow=(/dev/\S+)", u.read_text(), re.M)})
        return {"need_models": sum(size(s, True) for s in snapshots), "need_venv": size(venv, False),
                "free_var_lib": shutil.disk_usage("/var/lib").free, "free_opt": shutil.disk_usage("/opt").free,
                "same_fs": os.stat("/var/lib").st_dev == os.stat("/opt").st_dev,
                "nft": bool(shutil.which("nft") or Path("/usr/sbin/nft").exists()),
                "devices_missing": [d for d in devices if not Path(d).exists()],
                "devices_present_not_allowed": sorted(str(x) for x in Path("/dev").glob("nvidia*")
                                                      if not x.is_dir() and str(x) not in devices)
                + sorted(str(x) for x in Path("/dev").glob("nvidia-caps/*")),  # reported only
                "home_paths": [f"{f.name}: {x.strip()[:80]}" for f in marks
                               for x in f.read_text(errors="replace").splitlines() if "/home/" in x]}

    def client(self, base: str):
        sys.path.insert(0, str(self.src))
        from deploy import load
        return load.Client(base, CA, timeout=330)

    def readyz(self, base: str) -> int:
        try:
            return self.client(base).get("/readyz").status_code
        except OSError:
            return 0

    def port_in_use(self, port: int) -> bool:
        """Something listens on the port (the web binds 0.0.0.0, deploy.config.Config.host)."""
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("0.0.0.0", port))
            except OSError:
                return True
        return False

    def sleep(self, s: float) -> None:
        time.sleep(s)

    def now(self) -> float:
        return time.time()


class Session:
    def __init__(self, work: Path, host, end_ts: float, sealed_q: Path, dev_q: Path, index_from: Path, hf_from: Path,
                 llm_venv: Path, src: Path):
        self.work, self.h, self.end = work, host, end_ts
        self.pub, self.sealed, self.priv = work / "public", work / "sealed", work / "private"
        for d in (self.pub, self.sealed, self.priv):
            d.mkdir(parents=True, exist_ok=True)
        os.chmod(self.priv, 0o700)
        self.sealed_q, self.dev_q, self.index_from, self.hf_from, self.llm_venv, self.src = (
            sealed_q, dev_q, index_from, hf_from, llm_venv, src)
        self.conf_path = self.priv / "t48-config.json"

    # --- bookkeeping ---
    def say(self, msg: str) -> None:
        line = f"{now_tw():%H:%M:%S} {msg}"
        with open(self.pub / "job.log", "a") as f:
            f.write(line + "\n")
        print(line, flush=True)

    def left_min(self) -> float:
        return (self.end - self.h.now()) / 60

    def commit(self) -> str:
        f = self.src / "deploy" / ".source_commit"
        return f.read_text().strip() if f.exists() else ""

    def done(self, phase: str) -> bool:
        # host run 2026-11-11: a relaunch with a new commit replaced the pack, the earlier commit's preflight counted
        # as done, and install found no staged index. A phase is done only for the commit that ran it.
        f = self.pub / phase / "COMPLETE"
        return f.exists() and f.read_text().strip() == self.commit()

    def save(self, phase: str, result: dict) -> None:
        d = self.pub / phase
        d.mkdir(exist_ok=True)
        (d / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n")
        (d / "COMPLETE").write_text(self.commit() + "\n")

    def failed(self, e: Exception) -> str:
        """The class name only (the traceback stays private); a Refused host check or a HostError ("command failed (rc):
        sudo runuser", "vLLM keeps restarting") adds its fixed-text message."""
        with open(self.priv / "driver.err", "a") as f:
            traceback.print_exc(file=f)
        return f"failed ({type(e).__name__}: {e})" if isinstance(e, (Refused, HostError)) else f"failed ({type(e).__name__})"

    def start_evidence(self) -> None:
        """After a failed start (GPU run 2 S5: the cause stayed on the host): the vLLM unit's status and journal tail
        and the tails of private/driver.err and private/commands.log into the published start/evidence.txt. Command
        lines carry no password (passwords go on stdin); never raises."""
        parts = []
        for title, cmd in (("systemctl status dexmart-rag-vllm.service",
                            ["systemctl", "status", "dexmart-rag-vllm.service", "--no-pager", "-n", "0"]),
                           ("systemctl show dexmart-rag-vllm.service",
                            ["systemctl", "show", "-p", "NRestarts,ActiveState,SubState,Result", "dexmart-rag-vllm.service"]),
                           ("journalctl -u dexmart-rag-vllm.service",
                            ["sudo", "journalctl", "-u", "dexmart-rag-vllm.service", "-n", "80", "--no-pager"]),
                           ("journalctl -u dexmart-rag-web.service",
                            ["sudo", "journalctl", "-u", "dexmart-rag-web.service", "-n", "40", "--no-pager"])):
            try:
                out = self.h.run(cmd, check=False, timeout=60).stdout
            except Exception as e:  # noqa: BLE001
                out = f"({type(e).__name__})"
            parts.append(f"## {title}\n{out.rstrip()}\n")
        for name, n in (("driver.err", 60), ("commands.log", 80)):
            f = self.priv / name
            tail = "\n".join(f.read_text(errors="replace").splitlines()[-n:]) if f.exists() else "(none)"
            parts.append(f"## private/{name} (last {n} lines)\n{tail}\n")
        d = self.pub / "start"
        d.mkdir(parents=True, exist_ok=True)
        (d / "evidence.txt").write_text("\n".join(parts))

    def run(self) -> dict:
        summary = {"plan_min": plan_minutes(), "phases": {}}
        fatal = ("preflight", "install", "start")
        # review fix 3: every run checks the shared host; a resumed run follows the job's shutdown (the units are not
        # enabled at boot), so it loads the egress rule, starts the units and waits for readiness first
        try:
            self.guard()
            if self.done("install"):
                summary["resumed_ready_after_s"] = self.start_units()
                self.say(f"resume: units started, ready after {summary['resumed_ready_after_s']} s")
        except Exception as e:  # noqa: BLE001
            summary["phases"]["host"] = self.failed(e)
            self.say(f"host: {summary['phases']['host']}")
            (self.pub / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
            return summary
        for phase, est in PLAN:
            if self.done(phase):
                summary["phases"][phase] = "complete (earlier run)"
                continue
            reserve = 0 if phase == "log" else LOG_RESERVE_MIN
            if phase != "soak" and self.left_min() - reserve < est:
                summary["phases"][phase] = "cut: deadline"
                self.say(f"{phase}: cut by the deadline ({self.left_min():.0f} min left, needs {est})")
                if phase in fatal:
                    break
                continue
            self.say(f"{phase}: start")
            try:
                res = getattr(self, "p_" + phase)()
            except Exception as e:  # noqa: BLE001 - the class name only; the traceback stays private
                summary["phases"][phase] = self.failed(e)
                self.say(f"{phase}: {summary['phases'][phase]}")
                if phase == "start":
                    self.start_evidence()
                if phase in fatal:
                    break
                continue
            self.save(phase, res)
            summary["phases"][phase] = "complete"
            self.say(f"{phase}: complete")
        (self.pub / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
        return summary

    # --- service helpers ---
    def wait_ready(self, limit_s: float) -> float:
        t0 = self.h.now()
        while self.h.now() - t0 < limit_s and self.h.now() < self.end:  # never past the session end (review fix 5)
            if self.h.readyz(self.base()) == 200:
                return round(self.h.now() - t0, 1)
            n = self.h.run(["systemctl", "show", "-p", "NRestarts", "--value", "dexmart-rag-vllm.service"], check=False)
            if int(n.stdout.strip() or 0) > 3:  # e.g. CUDA devices not reachable from the unit: fail now, not in 20 min
                raise HostError("vLLM keeps restarting")
            self.h.sleep(5)
        raise TimeoutError("the service did not become ready")

    def creds(self) -> dict:
        return json.loads((self.priv / "creds.json").read_text())

    def port(self) -> int:
        """The configured web port: the session's t48 config once preflight wrote it, before that the one it will write."""
        return json.loads(self.conf_path.read_text())["web_port"] if self.conf_path.exists() else WEB_PORT

    def base(self) -> str:
        return f"https://127.0.0.1:{self.port()}"

    def client(self, user: str):
        sys.path.insert(0, str(self.src))
        from deploy import load
        c = self.h.client(self.base())
        load.login(c, user, self.creds()[user])
        return c

    def restart(self, *units: str) -> float:
        self.h.sudo("systemctl", "restart", *units)
        return self.wait_ready(900)

    def guard(self) -> None:
        r = self.h.run(["systemctl", "is-active", "dexmart-demo"], check=False)
        if r.stdout.strip() in ("active", "activating", "reloading"):
            raise Refused("dexmart-demo is running")
        if self.h.port_in_use(self.port()):  # host fix 5: before the install and before a resumed start
            raise Refused(f"port {self.port()} is already in use")
        for _ in range(6):  # a DEMO stopped a moment ago may still be releasing its GPU memory
            apps = self.h.run(["nvidia-smi", "--query-compute-apps=pid,process_name,used_memory",
                               "--format=csv,noheader,nounits"]).stdout
            other = sorted({Path(x.split(",")[1].strip()).name for x in apps.splitlines() if x.strip()} - set(ALLOWED_GPU_APPS))
            total, free = (float(v) for v in self.h.run(["nvidia-smi", "--query-gpu=memory.total,memory.free",
                                                         "--format=csv,noheader,nounits"]).stdout.splitlines()[0].split(","))
            need = min(GPU_NEED_MIB, total)
            if not other and free >= need:
                return
            self.h.sleep(5)
        raise Refused(f"the GPU has other compute processes: {', '.join(other)}" if other
                      else f"GPU memory free {free:.0f} MiB < {need:.0f} MiB (tier {TIER_GB} GB)")

    def start_units(self) -> float:
        self.h.sudo("bash", "-c", "nft list table inet dexmart_rag >/dev/null 2>&1 || nft -f /etc/nftables.d/dexmart-rag.nft")
        self.h.sudo("systemctl", "start", *UNITS)
        return self.wait_ready(1200)

    # --- phases ---
    def p_preflight(self) -> dict:
        if not (self.sealed_q.is_file() and self.sealed_q.stat().st_size):  # host fix 7
            raise Refused("the 206 question file is missing or empty")
        sys.path.insert(0, str(self.src))
        from deploy import release
        snaps = {}
        for role, (repo, rev) in release.engine_models(MODEL_NAME).items():
            snaps[role] = (repo, rev, "models--" + repo.replace("/", "--"))
            if not (self.hf_from / snaps[role][2] / "snapshots" / rev).is_dir():
                raise Refused(f"no {role} snapshot in the host cache")
        # the host facts the install and the units rely on, before anything is copied (step c fix round)
        facts = self.h.facts(self.llm_venv, [self.hf_from / d / "snapshots" / rev for _, rev, d in snaps.values()],
                             sorted((self.src / "deploy" / "install" / "t48").glob("*.service")))
        problems = fact_problems(facts)
        if problems:
            raise Refused("; ".join(problems))
        n_sealed = len([r for r in rows(self.sealed_q) if r.get("id") and r.get("question")])
        n_dev = len(rows(self.dev_q))
        if sha256_file(self.index_from / "index_mvp3" / "chunks.jsonl") != CHUNKS_SHA:
            raise Refused("the restored index is not the proven Fact-4 index")
        # stage the restored index into the pack before install.sh copies it (its rsync --delete would drop a later copy)
        shutil.rmtree(self.src / "index_mvp3", ignore_errors=True)
        shutil.copytree(self.index_from / "index_mvp3", self.src / "index_mvp3")
        (self.src / "index").mkdir(exist_ok=True)
        for f in INDEX_FILES:
            shutil.copyfile(self.index_from / f, self.src / f)
        util = self.h.run([str(self.llm_venv / "bin" / "python"), "-c",
                           f"import llm1_host; print(llm1_host.tier_util({TIER_GB}, llm1_host.device_gb()['total']))"],
                          cwd=self.src).stdout.split()[-1]
        models = [{"role": role, "id": repo, "revision": rev, "path": f"{HUB}/{d}/snapshots/{rev}"}
                  for role, (repo, rev, d) in snaps.items()]
        answer = models[0]
        conf = {"llm_model": answer["id"], "model_name": MODEL_NAME, "models": models,
                "vllm_args": vllm_args(answer["revision"], util, MODELS[MODEL_NAME]["engine"]),
                "rate": {"per_min": 10 ** 6, "per_day": 10 ** 6},  # item 9d: a test release whose limits do not trigger
                "web_port": WEB_PORT,  # host fix 5: install.sh -> DEXRAG_PORT
                "requirements": [str(OPT / "venv-llm.freeze.txt")]}
        self.conf_path.write_text(json.dumps(conf, indent=1) + "\n")
        return {"sealed_rows": n_sealed, "dev_rows": n_dev, "index_chunks_sha_ok": True, "web_port": WEB_PORT,
                "gpu_memory_utilization": util, "devices_present_not_allowed": facts["devices_present_not_allowed"], "host_facts_gb": {k: round(v / 2 ** 30, 1) for k, v in facts.items()
                                                                  if k.startswith(("need", "free"))}}

    def p_install(self) -> dict:
        t0 = self.h.now()
        r = self.h.sudo("bash", str(self.src / "deploy" / "install" / "install.sh"), "--backend", "t48",
                        "--t48-config", str(self.conf_path), "--llm-venv", str(self.llm_venv), "--hf-from", str(self.hf_from),
                        "--host", "localhost", "--ip", "127.0.0.1", "--subnet", "127.0.0.1/32", "--src", str(self.src),
                        timeout=3600)
        lines = [x for x in r.stdout.splitlines() if x.startswith(("release ", "cache "))]
        rid = next(x.split()[1] for x in lines if x.startswith("release "))
        (self.priv / "release_id").write_text(rid)
        cache = dict(kv.split("=", 1) for x in lines if x.startswith("cache ") for kv in x.split()[1:])
        # host fix 6: the rebuilt cache (pinned in the release) beside the proof's, recorded, not compared
        return {"release_id": rid, "cache_before": cache.get("before"), "cache_rebuilt_sha256": cache.get("after"),
                "proof_cache_sha256": PROOF_CACHE_SHA, "minutes": round((self.h.now() - t0) / 60, 1)}

    def p_start(self) -> dict:
        cr = self.creds() if (self.priv / "creds.json").exists() else {}
        for u in USERS:
            if u not in cr:
                self.ensure_user(cr, u, "Prod-1 " + u, "staff", "L3")
        return {"ready_after_s": self.wait_ready(1200), "users": len(cr)}

    def ensure_user(self, cr: dict, user: str, display: str, role: str, level: str) -> None:
        """creds.json is the one record of the session's passwords, but the host's user store outlives the work dir
        (GPU run 2 S5: Prod-1's users were still there, `add` failed). A user the store has with this role and level
        gets a new password (set-password, which also unlocks); one it lacks is added; one with another role or level
        is refused (deploy.auth cannot change a role)."""
        got = json.loads((self.h.asd("-m", "deploy.auth", "show", user).stdout.strip().splitlines() or ["{}"])[-1])
        pw = secrets.token_urlsafe(18)
        if not got.get("exists"):
            self.h.asd("-m", "deploy.auth", "add", user, "--display-name", display, "--role", role, "--level", level,
                       input=pw + "\n")
        elif (got.get("role"), got.get("level")) != (role, level):
            raise Refused(f"user {user} exists in the store with role {got.get('role')} / level {got.get('level')}; "
                          f"the session needs {role} / {level}")
        else:
            self.h.asd("-m", "deploy.auth", "set-password", user, "--actor", "prod1-session", input=pw + "\n")
        cr[user] = pw
        (self.priv / "creds.json").write_text(json.dumps(cr))

    def p_egress(self) -> dict:
        probe = ("import json, socket, urllib.request\n"
                 "out = {}\n"
                 "try:\n socket.create_connection(('1.1.1.1', 443), timeout=5).close(); out['public'] = 'open'\n"
                 "except OSError as e:\n out['public'] = 'blocked'\n"
                 "try:\n b = urllib.request.urlopen('http://127.0.0.1:8000/v1/models', timeout=10).read().decode()\n"
                 " out['loopback'] = 'ok' if 'data' in b else 'odd'\n"
                 "except OSError:\n out['loopback'] = 'failed'\n"
                 "print(json.dumps(out))\n")
        svc = json.loads(self.h.sudo("runuser", "-u", "dexrag", "--", "/usr/bin/python3", "-c", probe).stdout.splitlines()[-1])
        ctl = json.loads(self.h.run(["/usr/bin/python3", "-c", probe]).stdout.splitlines()[-1])  # control: the job's user
        return {"service_user": svc, "job_user_control": ctl,
                "passed": svc["public"] == "blocked" and svc["loopback"] == "ok"}

    def regress(self, qfile: Path, out: Path) -> dict:
        """9b: every question through POST /api/ask as the logged-in test user, one at a time; resumes by id within the
        same commit (host run 2026-11-11: a relaunch with a new commit resumed from the earlier commit's file). Then each
        row gets the `chunk_ids` of its request record (Fable 11-11, item 9b)."""
        old = rows(out) if out.exists() else []
        if old and {r.get("commit") or "" for r in old} != {self.commit()}:
            aside = out.with_name(f"{out.name}.{(old[0].get('commit') or '')[:7] or 'nocommit'}")
            while aside.exists():  # never over an earlier set-aside file
                aside = aside.with_name(aside.name + "_")
            out.rename(aside)
            self.say(f"regress: {out.name} is from another commit, set aside as {aside.name}")
        have = {r["id"] for r in rows(out)} if out.exists() else set()
        c, n_new = self.client("regress"), 0
        with open(out, "a") as f:
            for q in rows(qfile):
                if q["id"] in have:
                    continue
                if self.left_min() < LOG_RESERVE_MIN:
                    break
                for attempt in range(2):
                    t0 = self.h.now()
                    try:
                        r = c.post("/api/ask", json={"question": q["question"]})
                        b, code = r.json(), r.status_code
                    except (OSError, ValueError) as e:
                        b, code = {"status": "client_" + type(e).__name__}, 0
                    if code != 401 or attempt:
                        break
                    c = self.client("regress")  # a restarted web process: log in again, ask the same question once more
                f.write(json.dumps({"id": q["id"], "http_status": code, "status": b.get("status"), "reply": b.get("reply"),
                                    "claims": b.get("claims"), "route": b.get("route"), "model": b.get("model"),
                                    "request_id": b.get("request_id"), "wall_s": round(self.h.now() - t0, 3),
                                    "commit": self.commit()}, ensure_ascii=False) + "\n")
                f.flush()
                n_new += 1
        got = rows(out)
        todo = [r["request_id"] for r in got if r.get("chunk_ids") is None and r.get("request_id")]
        if todo or any("chunk_ids" not in r for r in got):
            ids = self.chunk_ids(todo) if todo else {}
            for r in got:
                if r.get("chunk_ids") is None:
                    r["chunk_ids"] = ids.get(r.get("request_id"))
            tmp = out.with_name(out.name + ".tmp")
            tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in got))
            os.replace(tmp, out)
        count = lambda k: dict(sorted(collections.Counter(str(r[k]) for r in got).items()))  # noqa: E731
        return {"total": len(rows(qfile)), "answered_rows": len(got), "this_run": n_new, "http": count("http_status"),
                "status": count("status"), "complete": len(got) == len(rows(qfile)),
                "chunk_ids_missing": sum(r.get("chunk_ids") is None for r in got)}

    def chunk_ids(self, request_ids: list[str]) -> dict:
        """{request_id: [chunk id, ...]} from the service's request records, read as the service user (self.h.asd, as the
        log phase runs deploy.release verify); ids in on stdin, ids out. A record not found is absent; a failed read
        leaves every row null (counted as chunk_ids_missing; the next run of the phase reads again)."""
        try:
            out = self.h.asd("-c", CHUNK_IDS_READ, input=json.dumps(request_ids), timeout=600).stdout
            return json.loads(out.splitlines()[-1])
        except (RuntimeError, OSError, ValueError, IndexError, subprocess.TimeoutExpired) as e:
            self.say(f"regress: chunk_ids read failed ({type(e).__name__})")
            return {}

    def p_regress_dev(self) -> dict:
        (self.pub / "dev").mkdir(exist_ok=True)
        res = self.regress(self.dev_q, self.pub / "dev" / "answers.jsonl")
        if not res["complete"]:
            raise TimeoutError("dev150 not complete")
        return res

    def p_regress_sealed(self) -> dict:
        res = self.regress(self.sealed_q, self.sealed / "answers.jsonl")
        (self.sealed / "counts.json").write_text(json.dumps(res, indent=1) + "\n")
        if not res["complete"]:
            raise TimeoutError("the 206 not complete")
        return res  # counts only: no question or reply text

    def p_drills(self) -> dict:
        out = {}
        dev = [r["question"] for r in rows(self.dev_q)]
        c = self.client("regress")
        # 1. vLLM stops during a request -> 503 error_llm, /readyz false, then answers again without a web restart
        for attempt in range(2):
            box = {}
            t = threading.Thread(target=lambda q=dev[attempt]: box.update(r=c.post("/api/ask", json={"question": q})))
            t.start()
            self.h.sleep(1.5)
            self.h.sudo("systemctl", "stop", "dexmart-rag-vllm.service")
            t.join(400)
            r = box.get("r")
            b = r.json() if r is not None else {}
            ready_while_down = self.h.readyz(self.base())
            t0 = self.h.now()
            self.h.sudo("systemctl", "start", "dexmart-rag-vllm.service")
            back = self.wait_ready(1200)
            after = c.post("/api/ask", json={"question": dev[5]}).status_code
            out["vllm_stop"] = {"attempt": attempt + 1, "http": r.status_code if r is not None else None,
                                "status": b.get("status"), "fixed_message": bool(b.get("message")),
                                "readyz_while_down": ready_while_down, "vllm_back_s": back,
                                "restart_total_s": round(self.h.now() - t0, 1), "next_request_http": after}
            if out["vllm_stop"]["http"] == 503:
                break
        # 2. the worker is killed -> systemd restarts it (start check included) and the next request succeeds
        n0 = self.h.run(["systemctl", "show", "-p", "NRestarts", "--value", "dexmart-rag-worker@L3.service"]).stdout.strip()
        t0 = self.h.now()
        # host run 2026-11-11: without --kill-whom=main systemd 255 killed the main process, restarted the unit, and
        # still exited 1 ("Failed to send signal SIGKILL to auxiliary processes: Invalid argument"), ending the phase
        self.h.sudo("systemctl", "kill", "--kill-whom=main", "-s", "KILL", "dexmart-rag-worker@L3.service")
        self.h.sleep(3)
        back = self.wait_ready(900)
        n1 = self.h.run(["systemctl", "show", "-p", "NRestarts", "--value", "dexmart-rag-worker@L3.service"]).stdout.strip()
        out["worker_kill"] = {"restart_s": back, "restart_total_s": round(self.h.now() - t0, 1), "nrestarts": [n0, n1],
                              "next_request_http": c.post("/api/ask", json={"question": dev[6]}).status_code}
        # 3. over budget -> 504, with a drill release whose auto budget is 2 s (the mode a modeless ask gets); then back to the session release
        rid = (self.priv / "release_id").read_text().strip()
        drill = json.loads(self.conf_path.read_text()) | {"budget_s": {"auto": 2, "general": 2, "think": 240}}
        dpath = self.priv / "t48-drill.json"
        dpath.write_text(json.dumps(drill))
        self.h.sudo("install", "-m", "0644", str(dpath), str(OPT / "t48-drill.json"))
        drid = self.h.asd("-m", "deploy.release", "build", "--backend", "t48", "--t48-config", str(OPT / "t48-drill.json"),
                          timeout=1800).stdout.split()[-1]
        self.h.asd("-m", "deploy.release", "switch", drid)
        codes = []
        try:
            sw = self.restart("dexmart-rag-worker@L3.service", "dexmart-rag-web.service")
            c = self.client("regress")
            for q in dev[10:13]:
                r = c.post("/api/ask", json={"question": q})
                codes.append([r.status_code, r.json().get("status")])
                if r.status_code == 504:
                    break
        finally:  # review fix 9: the session release is back whatever happened with the drill release
            self.h.asd("-m", "deploy.release", "switch", rid)
            back = self.restart("dexmart-rag-worker@L3.service", "dexmart-rag-web.service")
        c = self.client("regress")
        out["over_budget"] = {"drill_release": drid, "codes": codes, "switch_restart_s": sw, "back_restart_s": back,
                              "back_on_release": rid, "next_request_http": c.post("/api/ask", json={"question": dev[7]}).status_code}
        out["passed"] = (out["vllm_stop"]["http"] == 503 and out["vllm_stop"]["status"] == "error_llm"
                         and out["vllm_stop"]["readyz_while_down"] != 200 and out["vllm_stop"]["next_request_http"] == 200
                         and out["worker_kill"]["next_request_http"] == 200 and [504, "error_timeout"] in codes
                         and out["over_budget"]["next_request_http"] == 200)
        return out

    def loadrun(self, name: str, think_users: int, general_users: int, minutes: float) -> dict:
        sys.path.insert(0, str(self.src))
        from deploy import load
        if self.h.current_release() != (self.priv / "release_id").read_text().strip():  # review fix 9
            raise Refused(f"load {name}: the current release is not the session's release")
        cr = self.creds()
        accounts = ([("think0", cr["think0"])] if think_users else []) + [(f"load{i}", cr[f"load{i}"]) for i in range(general_users)]
        res = load.t48_load(lambda: self.h.client(self.base()), accounts, minutes, load.questions(self.dev_q), load.questions(load.DEV_G3),
                            think_users, rss=load.unit_rss_mb, clock=self.h.now)
        d = self.pub / "load"
        d.mkdir(exist_ok=True)
        (d / f"{name}.json").write_text(json.dumps(res, indent=1) + "\n")
        return res

    def p_load(self) -> dict:
        out = {}
        for users, minutes in LOAD_STEPS:
            out[f"general_{users}"] = self.loadrun(f"general_{users}", 0, users, minutes)
        out["mixed"] = self.loadrun("mixed", *MIXED)
        out["required_met"] = all(v["required_met"] for v in out.values() if isinstance(v, dict))
        return {k: (v if not isinstance(v, dict) else {x: v[x] for x in ("modes", "rejected_busy", "error_internal", "mixups",
                                                                          "users_died", "rss_start", "rss_end", "required",
                                                                          "required_met")})
                for k, v in out.items()}

    def p_soak(self) -> dict:
        minutes = min(SOAK[1], self.left_min() - LOG_RESERVE_MIN - 2)
        if minutes < 5:
            return {"skipped": "deadline", "minutes": 0}
        res = self.loadrun("soak", 0, SOAK[0], minutes)
        return {"minutes": round(minutes, 1), "cut": minutes < SOAK[1]} | {
            x: res[x] for x in ("modes", "rejected_busy", "error_internal", "mixups", "users_died", "rss_start", "rss_end",
                                "required_met")}

    def p_log(self) -> dict:
        """9e: one redaction on the host passes item 5's test (REDACTION_SCAN), then the chain verifies and the
        release's pins verify in full. Every wait is bounded by the time left (review fix 5)."""
        token = secrets.token_hex(12)
        q = f"刪除測試 {token} 的額定電流是多少"
        (self.priv / "redaction_token").write_text(token)
        c = self.client("redacttest")
        r = c.post("/api/ask", json={"question": q})
        asked, rid_req = r.status_code, r.json().get("request_id")
        self.h.sudo("systemctl", "stop", "dexmart-rag-web.service")  # deploy.redact: the web process must be stopped
        left = lambda: self.end - self.h.now()  # noqa: E731
        limit = max(120.0, min(1500.0, left() - 300))  # keeps 5 min for the scan and the two verifies
        p = self.h.asd_bg(limit, "-m", "deploy.redact", "person", "redacttest", "--reason", "Prod-1 9e redaction test",
                          "--actor", "prod1-job", "--approved-by", "claude_2")
        t0 = self.h.now()
        while p.poll() is None and self.h.now() - t0 < limit:
            self.h.sudo("systemctl", "start", "dexmart-rag-anchor.service")  # the anchor the redaction waits for
            self.h.sleep(20)
        out = self.h.reap(p)
        red = json.loads(([x for x in out.splitlines() if x.startswith("{")] or ["{}"])[-1])
        found = json.loads(self.h.sudo("/usr/bin/python3", "-c", REDACTION_SCAN, q, token, rid_req or "",
                                       json.dumps(SCHEMA2_TEXT), *STORES, timeout=max(60.0, left())).stdout.splitlines()[-1])
        self.h.sudo("systemctl", "start", "dexmart-rag-web.service")
        ver = self.h.sudo("/usr/local/bin/dexrag-ctl", "verify", timeout=max(60.0, left())).stdout.strip().splitlines()[-1]
        rid = (self.priv / "release_id").read_text().strip()
        pins = json.loads(self.h.asd("-m", "deploy.release", "verify", rid, timeout=max(120.0, left())).stdout.splitlines()[-1])
        chain = json.loads(ver.rsplit("}", 1)[0] + "}")
        return {"redaction": {"asked_http": asked, "targets": red.get("targets"), "exit": p.returncode,
                              "limit_s": round(limit)} | found,
                "chain": chain, "chain_errors": ver.rsplit("}", 1)[1].strip(), "release_verify": {k: pins[k] for k in pins if k != "pin_errors"}
                | {"pin_errors": len(pins.get("pin_errors") or [])},
                "passed": bool(found.get("passed")) and bool(chain.get("ok")) and bool(pins.get("pins_ok"))}

def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    ck = sub.add_parser("check-launch")
    ck.add_argument("--now", help="ISO time (tests); default now")
    ck.add_argument("--plan", type=int, help="minutes; default the phase table")
    r = sub.add_parser("run")
    r.add_argument("--work", type=Path, required=True)
    r.add_argument("--sealed-questions", type=Path, required=True, help="the 206 (same row format as eval/mvp3_dev.jsonl)")
    r.add_argument("--dev-questions", type=Path, default=Path("eval/mvp3_dev.jsonl"))
    r.add_argument("--deadline", default="21:15", help="HH:MM Taiwan today, or ISO with zone")
    r.add_argument("--cap-min", type=float, default=180)
    r.add_argument("--index-from", type=Path, default=Path("/home/ubuntu/rag"), help="the 2997be4 tree gpu_restore_2997be4.sh restored (index_mvp3, index/)")
    r.add_argument("--hf-from", type=Path, default=Path("/home/ubuntu/.cache/huggingface/hub"))
    r.add_argument("--llm-venv", type=Path, default=Path("/home/ubuntu/rag/.venv-llm"))
    a = ap.parse_args()
    if a.cmd == "plan":
        print(json.dumps({"phases": dict(PLAN), "total_min": plan_minutes(), "log_reserve_min": LOG_RESERVE_MIN}))
        return 0
    if a.cmd == "check-launch":
        ok, left = launch_check(dt.datetime.fromisoformat(a.now) if a.now else now_tw(), a.plan)
        print(json.dumps({"ok": ok, "minutes_before_21_30": left, "plan_min": a.plan or plan_minutes()}))
        return 0 if ok else 1
    src = Path.cwd()
    end = min(at_today(a.deadline, now_tw()).timestamp(), time.time() + a.cap_min * 60)
    a.work.mkdir(parents=True, exist_ok=True)
    priv = a.work / "private"
    priv.mkdir(exist_ok=True)
    s = Session(a.work, Host(src, priv), end, a.sealed_questions.resolve(), a.dev_questions.resolve(), a.index_from,
                a.hf_from, a.llm_venv, src)
    s.say(f"prod1 session: ends {dt.datetime.fromtimestamp(end, TZ):%H:%M} Taiwan, plan {plan_minutes()} min")
    summary = s.run()
    return 0 if all(v.startswith("complete") for v in summary["phases"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
