"""Deploy-1 30(b), 30(f), 30(g), 30(j), 33(e): end to end over real HTTPS (uvicorn + local CA, httpx with cookies and
CSRF) against the real L3 worker (deploy/search.py over the L3 tier store built from the real stores).

The iGPU: live rerank scoring is used only when DEXRAG_LIVE_IGPU=1, no non-desktop process holds renderD128 and the
local time is before 22:30; otherwise the scorer refuses a store miss (the 30 + 10 + 20 questions are store-covered dev
questions, so no miss is expected). Prints ids and counts only."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import socket
import sys
import threading
import time
import unittest

import httpx

import llm1
from deploy import app as A
from deploy import curate, docgap, logstore, ops, release, tiers, worker
from deploy.auth import Auth
from deploy.config import DEPLOY, SEALED, TZ
from deploy.tests import helpers as H
from deploy.tests.test_answer import dev30

NET = {"active": False, "bad": [], "seen": 0}
OPENS = {"active": False, "bad": []}
LOOPBACK = {"127.0.0.1", "::1", "localhost", "0.0.0.0"}


def _hook(event, args):
    if NET["active"] and event in ("socket.connect", "socket.getaddrinfo"):
        NET["seen"] += 1
        if event == "socket.connect":
            addr = args[1]
            if isinstance(addr, (str, bytes)):  # AF_UNIX
                return
            host = addr[0]
        else:
            host = args[0]
            if isinstance(host, bytes):
                host = host.decode()
        if host not in LOOPBACK:
            NET["bad"].append(f"{event}:{host}")
    if OPENS["active"] and event == "open" and isinstance(args[0], str) and any(s in args[0] for s in SEALED):
        OPENS["bad"].append(args[0])


sys.addaudithook(_hook)


def live_allowed() -> bool:
    if os.environ.get("DEXRAG_LIVE_IGPU") != "1":
        return False
    ok, _ = worker.gpu_ok()
    return ok and dt.datetime.now(TZ).time() < dt.time(22, 30)


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class E2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import uvicorn
        cls.cfg, cls.d = H.tmp_cfg(rate_per_min=1000)  # 30 questions inside a minute; the 20/min limit has its own test
        cls.live = live_allowed()
        cls.tls = ops.tls(cls.cfg, "localhost", "127.0.0.1")
        tiers.build_real(cls.cfg)
        rid = release.build(cls.cfg)
        release.switch(cls.cfg, rid)
        cls.rel = worker.load_release(cls.cfg)
        fac, _ = worker.build_factory(cls.cfg, cls.rel, "L3", live_rr=cls.live)
        worker.forbid_prompt()
        NET["active"] = OPENS["active"] = True  # worker start, warm-up and the question runs
        t0 = time.time()
        cls.w = H.start_worker(cls.cfg, "L3", fac)
        cls.cold_start_s = round(time.time() - t0, 1)
        assert cls.w.state == "ready", (cls.w.state, cls.w.reason)
        cls.auth = Auth(cls.cfg)
        cls.pw = H.users(cls.auth)
        cls.app = A.create_app(cls.cfg, cls.rel)
        cls.port = free_port()
        cls.server = uvicorn.Server(uvicorn.Config(cls.app, host="127.0.0.1", port=cls.port, ssl_keyfile=cls.tls["key"],
                                                   ssl_certfile=cls.tls["cert"], log_level="warning", access_log=False))
        threading.Thread(target=cls.server.run, daemon=True).start()
        for _ in range(300):
            if cls.server.started:
                break
            time.sleep(0.05)
        cls.base = f"https://localhost:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        NET["active"] = OPENS["active"] = False
        cls.server.should_exit = True
        time.sleep(0.5)
        cls.w.stop()
        cls.app.state.store.close()
        H.cleanup(cls.d)

    def client(self) -> httpx.Client:
        return httpx.Client(base_url=self.base, verify=self.tls["ca"], timeout=300)

    def login(self, c: httpx.Client) -> str:
        pre = re.search(r'name="csrf" value="([^"]+)"', c.get("/login").text)[1]
        r = c.post("/login", data={"csrf": pre, "username": "alice", "password": self.pw["alice"]})
        self.assertEqual(r.status_code, 303)
        return c.get("/api/session").json()["csrf"]

    def test_0_plain_http_refused_and_tls_verified(self):
        with self.assertRaises(httpx.HTTPError):
            httpx.get(f"http://localhost:{self.port}/healthz", timeout=5)
        with self.assertRaises(httpx.ConnectError):
            httpx.get(f"{self.base}/healthz", timeout=5)  # system trust store: the local CA is not trusted
        with self.client() as c:
            self.assertEqual(c.get("/healthz").json(), {"ok": True})
            rz = c.get("/readyz")
            self.assertEqual(rz.status_code, 200, rz.json())

    def test_30b_30f_end_to_end_over_https_30_dev_questions(self):
        qs = dev30()
        rids, n_ev = [], 0
        with self.client() as c:
            csrf = self.login(c)
            for i, q in enumerate(qs):
                r = c.post("/ask", data={"csrf": csrf, "question": q["question"]})
                self.assertEqual(r.status_code, 200, q["id"])
                m = re.search(r'name="request_id" value="([^"]+)"', r.text)
                self.assertIsNotNone(m, q["id"])
                n_ev += r.text.count('class="ev"')
                self.assertIn("搜尋模式：只列出文件段落，不產生答案；請核對原文", r.text)
                rid = m[1]
                rids.append(rid)
                fb = {"csrf": csrf, "request_id": rid, "rating": "up"} if i % 2 == 0 else \
                     {"csrf": csrf, "request_id": rid, "rating": "down", "category": "missing_info", "correction_text": "synthetic correction"}
                r = c.post("/feedback", data=fb)
                self.assertEqual(r.status_code, 303, q["id"])
            hist = c.get("/api/history").json()["items"]
            self.assertEqual([h["request_id"] for h in hist], rids)
            self.assertEqual([h["rating"] for h in hist], ["up" if i % 2 == 0 else "down" for i in range(30)])
            self.assertEqual(c.get("/history").status_code, 200)
            r = c.post("/logout", data={"csrf": csrf})
            self.assertEqual(r.status_code, 303)
            self.assertEqual(c.get("/api/session").status_code, 401)
        recs = [x for x in self.app.state.store.records_today() if x.get("kind") == "request"]
        mine = [x for x in recs if x["request_id"] in set(rids)]
        self.assertEqual([x["status"] for x in mine], ["ok"] * 30)
        self.assertEqual(n_ev, 30 * worker.DISPLAY_N)
        self.assertEqual(NET["bad"], [], "30(f): a non-loopback destination")
        self.assertEqual(OPENS["bad"], [], "30(g): a sealed path was opened")
        type(self).rids = rids
        H.report("30b", {"n_questions": 30, "zh": 15, "en": 15, "status_ok": 30, "feedback": 30, "history_ok": True,
                         "logout_ok": True, "evidence_items": n_ev, "live_igpu": self.live, "cold_start_s": self.cold_start_s,
                         "question_ids": [q["id"] for q in qs]})
        H.report("30f", {"socket_events_seen": NET["seen"], "non_loopback": len(NET["bad"]),
                         "covered": "worker start, warm-up, 30-question run (+ smoke and replay runs in this process)"})

    def test_30j_smoke_set(self):
        ids = json.loads((DEPLOY / "smoke.json").read_text())["ids"]
        by = {q["id"]: q for qs in llm1.dev_sets().values() for q in qs}
        ok = 0
        with self.client() as c:
            csrf = self.login(c)
            for i in ids:
                r = c.post("/api/ask", json={"question": by[i]["question"]}, headers={"x-csrf-token": csrf})
                ok += r.json()["status"] == "ok" and len(r.json()["evidence"]) == worker.DISPLAY_N
        self.assertEqual(ok, 10)
        H.report("30j", {"n": 10, "ok": ok, "ids": ids})

    def test_33e_search_replay_20_logged_requests(self):
        recs = [x for x in self.app.state.store.records_today() if x.get("kind") == "request" and x["status"] == "ok"][:20]
        self.assertEqual(len(recs), 20)
        same_ids, same_scores = 0, 0
        for x in recs:
            got = self.w.pipeline.run(x["question"], x["user_level"])["log"]["hits"]
            same_ids += [h["chunk_id"] for h in got] == [h["chunk_id"] for h in x["hits"]]
            same_scores += [h["score"] for h in got] == [h["score"] for h in x["hits"]]
        self.assertEqual(same_ids, 20)
        H.report("33e", {"n": 20, "ids_and_order_reproduced": same_ids, "scores_equal": same_scores,
                         "note": "scores reported, not required (iGPU f16 determinism is measured)"})

    def test_30g_docgap_and_curate_open_no_sealed_path(self):
        OPENS["active"] = True
        st = self.app.state.store
        cfg2, d2 = H.tmp_cfg()
        try:
            import shutil
            for sg in logstore.segments(self.cfg.logs):
                shutil.copy(sg.path, cfg2.logs / sg.path.name)
            s2 = H.store(cfg2, H.Clock())
            s2.close_day()
            s2.close()
            H.anchor_now(cfg2)
            docgap.rd_view(cfg2, "L3", dt.date(2026, 10, 29))
            curate.curator_view(cfg2, "L3")
            self.assertEqual(OPENS["bad"], [])
            H.report("30g", {"sealed_opened": len(OPENS["bad"]), "covered": "worker (start, warm-up, runs), docgap.rd_view, curate.curator_view",
                             "patterns": list(SEALED)})
        finally:
            H.cleanup(d2)


if __name__ == "__main__":
    unittest.main()
