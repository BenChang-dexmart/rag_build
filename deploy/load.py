"""Deploy-1 item 34: load, latency, soak (this machine; reported, not judged, PROCESS-ISSUES #6).

  deploy/.venv/bin/python -m deploy.load --minutes 30 --users 10 --out FILE          (load)
  deploy/.venv/bin/python -m deploy.load --minutes 480 --users 2 --think 60 120 ...  (8-hour soak, low rate)

N synthetic staff (threads, each with its own HTTPS session) ask dev questions with 5-20 s think time against a real
uvicorn + the real L3 worker, in a temporary state root. Reports p50 / p95 / max per stage, queue wait, rejected_busy,
errors, CPU / RAM peak, cold start (worker start to /readyz). Live iGPU rerank only with --live-igpu (and the holder
check passing before 22:30); otherwise only store-covered dev questions are asked and a store miss is an error, so the
latency then EXCLUDES live reranking (stated in the output). Prints ids and counts only.
"""
from __future__ import annotations

import argparse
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=30)
    ap.add_argument("--users", type=int, default=10)
    ap.add_argument("--think", type=float, nargs=2, default=(5, 20))
    ap.add_argument("--live-igpu", action="store_true")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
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
