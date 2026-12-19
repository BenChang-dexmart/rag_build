"""Deploy-1 item 34: load, latency, soak (this machine; reported, not judged, PROCESS-ISSUES #6).

  deploy/.venv/bin/python -m deploy.load --minutes 30 --users 10 --out FILE          (load)
  deploy/.venv/bin/python -m deploy.load --minutes 480 --users 2 --think 60 120 ...  (8-hour soak, low rate)

N synthetic staff (threads, each with its own HTTPS session) ask dev questions with 5-20 s think time against a real
uvicorn + the real L3 worker, in a temporary state root. Reports p50 / p95 / max per stage, queue wait, rejected_busy,
errors, CPU / RAM peak, cold start (worker start to /readyz). Live iGPU rerank only with --live-igpu (and the holder
check passing before 22:30); otherwise only store-covered dev questions are asked and a store miss is an error, so the
latency then EXCLUDES live reranking (stated in the output). Prints ids and counts only.

Prod-1 item 9d (backend t48): `--t48` drives an INSTALLED service over HTTPS (standard library only, so the GPU job's
driver can import it): N closed-loop users, each logged in as its own account, ask dev questions on /api/ask; 9d's
values are reported (p50 / p95 per mode with queue wait included, rejected_busy, error_internal, mix-ups, resident memory
of the service units at start and end) with the required ones checked.

  python3 -m deploy.load --t48 --base https://127.0.0.1:8443 --ca /opt/dexmart-rag/dexmart-rag-ca.crt \
      --creds creds.json --users 2 --minutes 30 [--think-users 1] --out FILE
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import os
import random
import re
import sys
import threading
import time
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")


def pct(v, q):
    if not v:
        return None
    v = sorted(v)
    return v[min(len(v) - 1, int(round(q * (len(v) - 1))))]


DEV150 = Path(__file__).resolve().parent.parent / "eval" / "mvp3_dev.jsonl"
DEV_G3 = Path(__file__).resolve().parent.parent / "eval" / "graph1" / "dev_g3.jsonl"
UNITS = ("dexmart-rag-web.service", "dexmart-rag-worker@L3.service", "dexmart-rag-vllm.service")


class Resp:
    def __init__(self, status: int, body: bytes):
        self.status_code, self.text = status, body.decode("utf-8", "replace")

    def json(self):
        return json.loads(self.text)


class Client:
    """A logged-in HTTPS session for the t48 mode (cookies, the service CA); responses look like TestClient's
    (status_code, text, json()), so the tests drive the same code with fastapi's TestClient."""

    def __init__(self, base: str, ca: str, timeout: float = 600):
        import http.cookiejar
        import ssl
        import urllib.request
        ctx = ssl.create_default_context(cafile=ca)
        self.base, self.timeout, self.headers = base.rstrip("/"), timeout, {}
        self.opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx),
                                                  urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def _go(self, method: str, path: str, body: bytes | None, headers: dict) -> Resp:
        import urllib.error
        import urllib.request
        req = urllib.request.Request(self.base + path, data=body, method=method, headers=self.headers | headers)
        try:
            with self.opener.open(req, timeout=self.timeout) as r:
                return Resp(r.status, r.read())
        except urllib.error.HTTPError as e:
            with e:
                return Resp(e.code, e.read())

    def get(self, path: str) -> Resp:
        return self._go("GET", path, None, {})

    def post(self, path: str, json=None, data=None, headers=None) -> Resp:  # noqa: A002 (TestClient's keyword names)
        import json as js
        import urllib.parse
        if json is not None:
            return self._go("POST", path, js.dumps(json).encode("utf-8"), {"Content-Type": "application/json"} | (headers or {}))
        return self._go("POST", path, urllib.parse.urlencode(data or {}).encode(), (headers or {}) |
                        {"Content-Type": "application/x-www-form-urlencoded"})


def login(c, username: str, password: str) -> dict:
    """Logs `c` in; returns /api/session."""
    pre = re.search(r'name="csrf" value="([^"]+)"', c.get("/login").text)[1]
    c.post("/login", data={"csrf": pre, "username": username, "password": password})
    s = c.get("/api/session").json()
    c.headers["x-csrf-token"] = s["csrf"]
    return s


def questions(path: Path) -> list[str]:
    return [json.loads(s)["question"] for s in path.read_text("utf-8").splitlines() if s.strip()]


def unit_rss_mb(units=UNITS) -> dict:
    """Resident memory (MiB) of every process in each unit's cgroup, and the GPU's used memory; None when unreadable."""
    import subprocess
    out = {}
    for u in units:
        try:
            cg = subprocess.run(["systemctl", "show", "-p", "ControlGroup", "--value", u], capture_output=True, text=True,
                                timeout=10).stdout.strip()
            kb = 0
            for pid in Path("/sys/fs/cgroup" + cg, "cgroup.procs").read_text().split():
                st = Path("/proc", pid, "status").read_text()
                kb += int(re.search(r"^VmRSS:\s+(\d+)", st, re.M)[1]) if "VmRSS" in st else 0
            out[u] = round(kb / 1024)
        except (OSError, TypeError, subprocess.SubprocessError):
            out[u] = None
    try:
        out["gpu_used_mib"] = int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                                 capture_output=True, text=True, timeout=10).stdout.split()[0])
    except (OSError, IndexError, ValueError, subprocess.SubprocessError):
        out["gpu_used_mib"] = None
    return out


def t48_load(make_client, creds: list[tuple[str, str]], minutes: float, general: list[str], think: list[str] = (),
             think_users: int = 0, rss=lambda: {}, clock=time.time, seed: int = 0) -> dict:
    """Item 9d: len(creds) closed-loop users (the first `think_users` ask think mode) for `minutes`. A hand-off release
    (H1) accepts auto only: every user sends auto, the think users still from `think`. Latency is the
    client's wall time, queue wait included. A mix-up is a 200 whose request_id is missing or whose echoed question is
    not the question this user sent (item 3's echo)."""
    rows, died, lock = [], [], threading.Lock()
    rss0, stop_at = rss(), clock() + minutes * 60

    def user(i: int):
        try:
            run_user(i)
        except Exception as e:  # noqa: BLE001 - a user that dies is counted and fails the run (review, step c)
            with lock:
                died.append(type(e).__name__)

    def run_user(i: int):
        rnd = random.Random(seed + i)
        mode, qs = ("think", think) if i < think_users else ("general", general)
        c = make_client()
        served = login(c, *creds[i]).get("modes")
        if served and mode not in served:
            mode = "auto"
        while clock() < stop_at:
            q = rnd.choice(qs)
            t0 = time.perf_counter()
            r = c.post("/api/ask", json={"question": q, "mode": mode})
            wall = time.perf_counter() - t0
            try:
                b = r.json()
            except ValueError:
                b = {}
            mix = r.status_code == 200 and (not b.get("request_id") or b.get("question") != q.strip())
            with lock:
                rows.append({"mode": mode, "code": r.status_code, "status": b.get("status"), "wall_s": wall,
                             "request_id": b.get("request_id"), "mixup": mix})
            if r.status_code == 503 and b.get("status") == "rejected_busy":
                time.sleep(1)  # the service's Retry-After is 5 s; a short pause keeps the queue full without spinning
    th = [threading.Thread(target=user, args=(i,), daemon=True) for i in range(len(creds))]
    for x in th:
        x.start()
    for x in th:
        x.join()
    out = {"users": len(creds), "think_users": think_users, "minutes": minutes, "requests": len(rows), "modes": {}}
    for m in sorted({r["mode"] for r in rows}):
        rs = [r for r in rows if r["mode"] == m]
        ok = [r["wall_s"] for r in rs if r["code"] == 200]
        st = collections.Counter(r["status"] if r["code"] != 200 else "ok" for r in rs)
        out["modes"][m] = {"requests": len(rs), "ok": len(ok), "p50_s": pct(ok, .5), "p95_s": pct(ok, .95),
                           "max_s": max(ok) if ok else None, "statuses": dict(st), "http": dict(collections.Counter(r["code"] for r in rs))}
    out |= {"rejected_busy": sum(r["status"] == "rejected_busy" for r in rows),
            "rejected_rate": sum(r["status"] == "rejected_rate" for r in rows),
            "error_internal": sum(r["status"] == "error_internal" or r["code"] == 500 for r in rows),
            "missing_request_id": sum(not r["request_id"] for r in rows),
            "mixups": sum(r["mixup"] for r in rows), "users_died": len(died),
            "died_errors": dict(collections.Counter(died)), "rss_start": rss0, "rss_end": rss()}
    out["required"] = {"error_internal_0": out["error_internal"] == 0, "mixups_0": out["mixups"] == 0,
                       "request_id_on_every_response": out["missing_request_id"] == 0, "no_user_died": not died}
    if len(creds) == 1 and not think_users:
        g = next(iter(out["modes"].values()), {})  # one user, one mode: general, or auto on a hand-off release
        out["required"]["p95_le_15s_at_1_user"] = g.get("p95_s") is not None and g["p95_s"] <= 15
    out["required_met"] = all(out["required"].values())
    return out


def t48_main(a) -> int:
    creds = [tuple(x) for x in json.loads(Path(a.creds).read_text("utf-8"))][: a.users]
    if len(creds) < a.users:
        raise SystemExit(f"--creds holds {len(creds)} accounts, --users needs {a.users}")
    out = t48_load(lambda: Client(a.base, a.ca), creds, a.minutes, questions(DEV150), questions(DEV_G3), a.think_users,
                   rss=unit_rss_mb)
    s = json.dumps(out, indent=1)
    if a.out:
        a.out.write_text(s + "\n")
    print(s)
    return 0 if out["required_met"] else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=30)
    ap.add_argument("--users", type=int, default=10)
    ap.add_argument("--think", type=float, nargs=2, default=(5, 20))
    ap.add_argument("--live-igpu", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--t48", action="store_true", help="Prod-1 9d: drive an installed t48 service (see the docstring)")
    ap.add_argument("--base", default="https://127.0.0.1:8443")
    ap.add_argument("--ca", default="/opt/dexmart-rag/dexmart-rag-ca.crt")
    ap.add_argument("--creds", help="t48: JSON list of [username, password] (one account per user)")
    ap.add_argument("--think-users", type=int, default=0)
    a = ap.parse_args()
    if a.t48:
        return t48_main(a)
    os.nice(10)
    import httpx
    import psutil
    import uvicorn

    import llm1
    import retrieve as r
    from deploy import app as A
    from deploy import logstore, ops, release, tiers, worker
    from deploy.auth import Auth
    from deploy.config import TZ
    from deploy.tests import helpers as H
    from deploy.tests.test_e2e import free_port

    live = a.live_igpu and worker.gpu_ok()[0] and dt.datetime.now(TZ).time() < dt.time(22, 30)
    cfg, d = H.tmp_cfg(rate_per_min=10 ** 6, rate_per_day=10 ** 6)
    proc = psutil.Process()
    try:
        t = ops.tls(cfg, "localhost", "127.0.0.1")
        tiers.build_real(cfg)
        release.switch(cfg, release.build(cfg, models=[]))
        rel = worker.load_release(cfg)
        fac, _ = worker.build_factory(cfg, rel, "L3", live_rr=live)
        t0 = time.time()
        w = H.start_worker(cfg, "L3", fac)
        auth = Auth(cfg)
        pw = H.users(auth, [(f"load{i}", "staff", "L3") for i in range(a.users)])
        app = A.create_app(cfg, rel)
        port = free_port()
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, ssl_keyfile=t["key"], ssl_certfile=t["cert"],
                                               log_level="warning", access_log=False))
        threading.Thread(target=server.run, daemon=True).start()
        base = f"https://localhost:{port}"
        while True:
            try:
                if httpx.get(base + "/readyz", verify=t["ca"], timeout=5).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(0.2)
        cold = round(time.time() - t0, 1)
        vec = r.load_vectors(r.DEFAULT_DENSE)
        qs = [q for v in llm1.dev_sets().values() for q in v if live or r.emb_key("query", q["question"]) in vec]
        stop_at = time.time() + a.minutes * 60
        sent, codes, lock = [], {}, threading.Lock()
        peak = {"rss_gb": 0.0, "sys_used_gb": 0.0, "cpu_pct": 0.0}
        rss0 = None

        def user(i):
            rnd = random.Random(i)
            with httpx.Client(base_url=base, verify=t["ca"], timeout=600) as c:
                pre = re.search(r'name="csrf" value="([^"]+)"', c.get("/login").text)[1]
                c.post("/login", data={"csrf": pre, "username": f"load{i}", "password": pw[f"load{i}"]})
                csrf = c.get("/api/session").json()["csrf"]
                while time.time() < stop_at:
                    q = rnd.choice(qs)
                    resp = c.post("/api/ask", json={"question": q["question"]}, headers={"x-csrf-token": csrf})
                    with lock:
                        sent.append(resp.json().get("request_id"))
                        codes[resp.status_code] = codes.get(resp.status_code, 0) + 1
                    time.sleep(rnd.uniform(*a.think))
        th = [threading.Thread(target=user, args=(i,), daemon=True) for i in range(a.users)]
        for x in th:
            x.start()
        samples = []
        while any(x.is_alive() for x in th):
            rss = proc.memory_info().rss / 1024 ** 3
            rss0 = rss0 or rss
            vm = psutil.virtual_memory()
            peak["rss_gb"] = max(peak["rss_gb"], rss)
            peak["sys_used_gb"] = max(peak["sys_used_gb"], (vm.total - vm.available) / 1024 ** 3)
            peak["cpu_pct"] = max(peak["cpu_pct"], psutil.cpu_percent(interval=None))
            samples.append(rss)
            time.sleep(5)
        recs = [x for sg in logstore.segments(cfg.logs) for x in logstore.read_records(sg.path)[0]]
        req = [x for x in recs if x.get("kind") == "request"]
        st = {}
        for x in req:
            st[x["status"]] = st.get(x["status"], 0) + 1
        lat = {}
        for x in req:
            for k, v in (x.get("latency_ms") or {}).items():
                lat.setdefault(k, []).append(v)
        v = logstore.verify(cfg)
        errs = {k: n for k, n in st.items() if k not in ("ok", "rejected_busy", "rejected_rate")}
        first = samples[: max(1, len(samples) // 10)]
        last = samples[-max(1, len(samples) // 10):]
        growth = (sum(last) / len(last)) / (sum(first) / len(first)) - 1 if samples else None
        out = {"minutes": a.minutes, "users": a.users, "think_s": list(a.think), "live_igpu_rerank": live,
               "note": None if live else "store-covered dev questions only; no live iGPU rerank: latency excludes reranking",
               "requests_sent": len(sent), "request_records": len(req), "statuses": st, "http_codes": codes,
               "rejected_busy": st.get("rejected_busy", 0), "rejected_rate": st.get("rejected_rate", 0),
               "errors_other_than_busy": errs, "lost_records": len(set(sent) - {x["request_id"] for x in req}),
               "chain_ok": v["ok"], "orphans": len(v["orphan_request_starts"]),
               "latency_ms": {k: {"p50": pct(x, .5), "p95": pct(x, .95), "max": max(x)} for k, x in sorted(lat.items())},
               "peak": {k: round(x, 2) for k, x in peak.items()}, "rss_growth": round(growth, 4) if growth is not None else None,
               "cold_start_s": cold, "igpu_memory": "not measured (no portable counter for the Intel iGPU here)",
               "search_budget_p95_le_5s_at_n10": (pct(lat.get("total_ms", []), .95) or 0) <= 5000}
        out["required_met"] = not errs and out["lost_records"] == 0 and v["ok"]
        s = json.dumps(out, indent=1)
        if a.out:
            a.out.write_text(s + "\n")
        print(s)
        server.should_exit = True
        w.stop()
        return 0
    finally:
        H.cleanup(d)


if __name__ == "__main__":
    sys.exit(main())
