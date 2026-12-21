#!/usr/bin/env python3
"""Sys-1 A on the GPU host: the installed service with `concurrency` 1 and 4 (gpu_job/sys1/shared_state.md section 4).

  python3 eval/sys1/conc.py run --work DIR --engine ENGINE --commit SHA --minutes N --publish OUT     (host; job.sh)
  python3 eval/sys1/conc.py plan

eval/run2/s5.py's session (preflight, install, start, users) on a copy of the engine, then two releases that differ in
`concurrency` only. Every group asks the same QUESTIONS development questions, in the same order, through POST /api/ask;
its users take the next question from one list until it is empty, so every group has the same questions to complete.
c4_u1 (one after the other) and c4_u4 (four at once) are also the two sides of the reply comparison; c1_u1 against c4_u1
says how much replies differ with no concurrency at all. `stop`: 4 questions running and 4 waiting, then
`systemctl stop` of the worker. The concurrency-4 part comes first: a session cut short has measured it.
Rows are written to <publish>/groups/ as they come (the watcher fetches them during the run), the card's used memory
every second to <publish>/gpumem.csv. summary.py makes the report. Passwords and tracebacks stay in <work>/private.
"""
from __future__ import annotations

import argparse
import json
import queue
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "eval" / "run2")]

import s5  # noqa: E402

G = s5.G
QUESTIONS = 44  # 40 must complete
WEB = "dexmart-rag-web.service"
# phase, minutes it needs (it is not started with less left), the phase it depends on
PLAN = (("preflight", 2, None), ("install", 8, "preflight"), ("start", 5, "install"),
        ("c4", 3, "start"), ("c4_u1", 10, "c4"), ("c4_u4", 8, "c4"), ("c4_u8", 8, "c4"), ("stop", 6, "c4"),
        ("c1", 3, "start"), ("c1_u4", 10, "c1"), ("c1_u1", 10, "c1"), ("c1_u8", 10, "c1"))
# the slowest of eval/g5/e2e.jsonl on 2026-12-20 (gpu_job/e2e-int4: 17.5 to 39.6 s each), so that all 8 are unfinished at the stop
STOP_IDS = ("dsc-014", "dsc-003", "mvp3-258", "dn-016", "np-020", "dsc-001", "mvp3-241", "np-013")
STOP_LIMIT_S = 300  # the worker unit's TimeoutStopSec
# as the service user: waits until 4 questions wait in the worker's queue (its executors are then all busy)
QUEUE_READ = """
import json, sys, time
from deploy import worker
from deploy.config import Config
sock, end, best = Config.from_env().socket("L3"), time.time() + 6, -1
while time.time() < end and best < 4:
    best = max(best, worker.ask(sock, {"op": "status"}, timeout=5)["queue"])
print(json.dumps({"queued": best}))
"""


def evenly(rows: list, n: int) -> list:
    """n rows spread over the whole file (it is sorted by id: the first n would be a few sets only)."""
    return rows if len(rows) <= n else [rows[round(i * (len(rows) - 1) / (n - 1))] for i in range(n)]


class Conc(s5.S5):
    def __init__(self, work: Path, host, end_ts: float, src: Path, hf_from: Path, llm_venv: Path, publish: Path):
        super().__init__(work, host, end_ts, src, hf_from, llm_venv)
        self.pub, self.current = publish, "before"
        (self.pub / "groups").mkdir(parents=True, exist_ok=True)
        self.dev = G.rows(src / "eval" / "g5" / "e2e.jsonl")
        self.summary = {"commit": self.commit(), "questions": min(QUESTIONS, len(self.dev)), "phases": {}}

    # --- bookkeeping ---
    def note(self) -> None:
        (self.pub / "session.json").write_text(json.dumps(self.summary, indent=1) + "\n")

    def run(self) -> dict:
        phases = self.summary["phases"]
        self.guard()
        for name, est, needs in PLAN:
            if needs and phases[needs]["state"] != "complete":
                phases[name] = {"state": f"not run: {needs} did not complete"}
            elif self.left_min() < est:
                phases[name] = {"state": f"cut: {self.left_min():.0f} min left, needs {est}"}
            else:
                self.say(f"{name}: start")
                self.current, t0 = name, self.h.now()
                phases[name] = {"state": "interrupted"}
                self.note()
                try:
                    self.save(name, self.phase(name))
                    phases[name] = {"state": "complete"}
                except Exception as e:  # noqa: BLE001 - the class name only; the traceback stays private
                    phases[name] = {"state": self.failed(e)}
                    if name in ("start", "c4", "c1"):
                        self.start_evidence()
                phases[name]["minutes"] = round((self.h.now() - t0) / 60, 1)
                self.current = "between"
            self.say(f"{name}: {phases[name]['state']}")
            self.note()
        return self.summary

    def phase(self, name: str) -> dict:
        if name in ("c4", "c1"):
            return self.serve(int(name[1:]))
        if "_u" in name:
            return self.group(name, int(name.split("_u")[1]))
        return getattr(self, "p_" + name)()

    def gpu_mib(self) -> int:
        return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                  capture_output=True, text=True, timeout=10).stdout.split()[0])

    def sample_gpu(self, stop: threading.Event) -> None:
        with open(self.pub / "gpumem.csv", "a") as f:
            while not stop.wait(1):
                try:
                    f.write(f"{time.time():.0f},{self.current},{self.gpu_mib()}\n")
                    f.flush()
                except (OSError, ValueError, IndexError, subprocess.SubprocessError):
                    pass  # a missed second

    # --- phases ---
    def serve(self, concurrency: int) -> dict:
        """The release with this `concurrency` (install.sh's own has the default, 1) is current and answers."""
        rid = installed = (self.priv / "release_id").read_text().strip()
        if concurrency != 1:
            f = self.priv / f"t48-conc{concurrency}.json"
            f.write_text(json.dumps(json.loads(self.conf_path.read_text()) | {"concurrency": concurrency}))
            self.h.sudo("install", "-m", "0644", str(f), str(G.OPT / f.name))
            rid = self.h.asd("-m", "deploy.release", "build", "--backend", "t48", "--t48-config", str(G.OPT / f.name),
                             timeout=1800).stdout.split()[-1]
            if rid == installed:
                raise G.HostError("the new release is the installed one: `concurrency` is not in its manifest")
        self.h.asd("-m", "deploy.release", "switch", rid)
        ready = self.restart(s5.WORKER, WEB)
        if self.h.current_release() != rid:
            raise G.HostError("the current release is not the one switched to")
        return {"release_id": rid, "concurrency": concurrency, "ready_after_s": ready}

    def ask_row(self, c, q: dict) -> dict:
        """One request; a mix-up is deploy.load's: a 200 without a request id, or that echoes another question."""
        t0 = time.perf_counter()
        try:
            r = c.post("/api/ask", json={"question": q["question"], "mode": "auto"})
            code, b = r.status_code, r.json()
        except (OSError, ValueError) as e:
            code, b = 0, {"status": "client_" + type(e).__name__}
        return {"id": q["id"], "code": code, "status": b.get("status"), "wall_s": round(time.perf_counter() - t0, 3),
                "ended": self.h.now(), "request_id": b.get("request_id"), "reply": b.get("reply"), "claims": b.get("claims"),
                "mixup": code == 200 and (not b.get("request_id") or b.get("question") != q["question"].strip())}

    def group(self, name: str, users: int) -> dict:
        todo, lock, rows, died = queue.Queue(), threading.Lock(), [], []
        for q in evenly(self.dev, QUESTIONS):
            todo.put(q)
        limit = self.h.now() + dict((n, m) for n, m, _ in PLAN)[name] * 60
        out = self.pub / "groups" / f"{name}.jsonl"
        out.unlink(missing_ok=True)

        def user(i: int) -> None:
            try:
                c = self.client(f"load{i}")
                while self.h.now() < limit:
                    try:
                        q = todo.get_nowait()
                    except queue.Empty:
                        return
                    t0, busy = self.h.now(), 0
                    while (row := self.ask_row(c, q))["status"] == "rejected_busy" and self.h.now() < limit:
                        busy += 1
                        self.h.sleep(1)  # as deploy.load: the same question again after a short pause
                    row |= {"busy": busy, "with_retries_s": round(self.h.now() - t0, 3)}
                    with lock:
                        rows.append(row)
                        with open(out, "a") as f:
                            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            except Exception as e:  # noqa: BLE001 - counted: a user that dies loses its question
                with lock:
                    died.append(type(e).__name__)
        t0 = self.h.now()
        th = [threading.Thread(target=user, args=(i,), daemon=True) for i in range(users)]
        for x in th:
            x.start()
        for x in th:
            x.join()
        minutes = round((self.h.now() - t0) / 60, 2)
        self.add_chunk_ids(rows)
        out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        return {"users": users, "asked": len(rows), "not_asked": todo.qsize(), "users_died": died, "minutes": minutes}

    def add_chunk_ids(self, rows: list[dict]) -> None:
        """What each request retrieved, from the service's own log; None: no record of that request."""
        ids = self.chunk_ids([r["request_id"] for r in rows if r["request_id"]])
        for r in rows:
            r["chunk_ids"] = ids.get(r["request_id"])

    def p_stop(self) -> dict:
        by = {q["id"]: q for q in self.dev}
        qs = [by[i] for i in STOP_IDS if i in by]
        clients = [self.client(f"load{i}") for i in range(len(qs))]
        rows: list[dict] = []
        th = [threading.Thread(target=lambda c=c, q=q: rows.append(self.ask_row(c, q)), daemon=True) for c, q in zip(clients, qs)]
        for x in th:
            x.start()
            time.sleep(0.2)  # the first four are taken from the queue before the next four come
        seen = json.loads(self.h.asd("-c", QUEUE_READ, timeout=60).stdout.splitlines()[-1])
        t0 = self.h.now()
        self.h.sudo("systemctl", "stop", s5.WORKER, timeout=STOP_LIMIT_S + 120)
        seconds = round(self.h.now() - t0, 1)
        for x in th:
            x.join(60)
        self.add_chunk_ids(rows)
        (self.pub / "groups" / "stop.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        result = self.h.run(["systemctl", "show", "-p", "Result", "--value", s5.WORKER], check=False).stdout.strip()
        answered = [r for r in rows if r["code"] == 200 and not r["mixup"]]
        return {"asked": len(qs), "queued_at_stop": seen["queued"], "unfinished_at_stop": len(qs) - sum(r["ended"] < t0 for r in rows),
                "stop_s": seconds, "unit_result": result, "answered": len(answered), "lost": len(qs) - len(answered),
                "without_log_record": sum(r["chunk_ids"] is None for r in answered)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    r = sub.add_parser("run")
    for name in ("work", "engine", "publish"):
        r.add_argument("--" + name, type=Path, required=True)
    r.add_argument("--commit", required=True)
    r.add_argument("--minutes", type=float, required=True)
    r.add_argument("--hf-from", type=Path, default=Path("/home/ubuntu/.cache/huggingface/hub"))
    r.add_argument("--llm-venv", type=Path, default=Path("/home/ubuntu/rag/.venv-llm"))
    a = ap.parse_args()
    if a.cmd == "plan":
        print(json.dumps({"phases": {n: m for n, m, _ in PLAN}, "limits_total_min": sum(m for _, m, _ in PLAN)}))
        return 0
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # job.sh's timeout: the finally below still runs
    end = time.time() + a.minutes * 60
    (a.work / "private").mkdir(mode=0o700, parents=True, exist_ok=True)
    src = a.work / "src"  # as s5.py: install.sh copies from a tree with deploy/.source_commit; the index as real files
    shutil.rmtree(src, ignore_errors=True)
    shutil.copytree(a.engine, src, ignore=shutil.ignore_patterns("__pycache__"))
    (src / "deploy" / ".source_commit").write_text(a.commit + "\n")
    s = Conc(a.work, G.Host(src, a.work / "private"), end, src, a.hf_from, a.llm_venv, a.publish)
    stop = threading.Event()
    threading.Thread(target=s.sample_gpu, args=(stop,), daemon=True).start()
    try:
        s.run()
    except Exception as e:  # noqa: BLE001 - the guard: something else holds the host
        s.summary["phases"]["host"] = {"state": s.failed(e)}
        s.say(f"host: {s.summary['phases']['host']['state']}")
    finally:
        s.note()
        stop.set()
        try:
            s.h.sudo("systemctl", "stop", *G.UNITS, timeout=400)
        except Exception:  # noqa: BLE001 - not installed, or already down; the host shuts down next
            pass
    return 0 if all(p["state"] == "complete" for p in s.summary["phases"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
