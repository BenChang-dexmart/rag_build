"""Sys-1 A (docs/briefs/2026-12-21/sys1.md): the worker answering several questions at once, with a fake engine and no
torch, plus the engine part (deploy/tests/engine_concurrent.py) in a child process with DEXRAG_MVP=3. Synthetic questions."""
from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor

from deploy import worker
from deploy.config import REPO, T48, t48_conf
from deploy.tests import helpers as H

WAIT = 10  # seconds a test waits for something that must happen


class FakeEngine:
    """Every question holds its own chunk ids and dropped claims; ask() stops at `meet` between its two retrievals, so
    the requests of one test are all inside the engine at the same moment."""
    llm_model, llm_url = "fake-model", "http://127.0.0.1:9"

    def __init__(self, parties: int = 1):
        self.meet, self.gate, self.running, self.peak = threading.Barrier(parties), threading.Event(), 0, 0
        self.lock = threading.Lock()

    def retrieve_chunks(self, q: str):
        return ["m1"], [f"{q}-a", f"{q}-b"], []

    def retrieve_chunks_for_products(self, q: str, products):
        return products, [f"{q}-c"], []

    def ask(self, q: str, mode=None) -> dict:
        with self.lock:
            self.running += 1
            self.peak = max(self.peak, self.running)
        try:
            self.retrieve_chunks(q)
            if "HOLD" in q:
                self.gate.wait(WAIT)
            else:
                self.meet.wait(WAIT)
            self.retrieve_chunks_for_products(q, ["m1"])
            return {"status": "answer", "reply": f"reply {q}", "claims": [], "dropped": [q] * int(q[-1])}
        finally:
            with self.lock:
                self.running -= 1


class Base(unittest.TestCase):
    def serve(self, engine, **kw) -> worker.Worker:
        cfg, d = H.tmp_cfg()
        pipe = worker.T48Pipeline(engine, resolve=lambda q, state, e: q)
        w = worker.Worker("L3", lambda: pipe, cfg.socket("L3"), **kw)
        w.start()
        self.thread = threading.Thread(target=w.serve, daemon=True)
        self.thread.start()
        self.until(cfg.socket("L3").exists)
        self.addCleanup(H.cleanup, d)
        self.addCleanup(w.stop)
        if hasattr(engine, "gate"):
            self.addCleanup(engine.gate.set)
        return w

    def until(self, true) -> None:
        end = time.time() + WAIT
        while not true():
            self.assertLess(time.time(), end, "timed out")
            time.sleep(0.005)

    def ask(self, w, q: str, **kw) -> dict:
        return worker.ask(w.socket_path, {"op": "ask", "question": q, "user_level": "L3"} | kw, timeout=2 * WAIT)


class TestWorker(Base):
    def test_1_default_is_one_request_at_a_time(self):
        self.assertEqual(t48_conf({})["concurrency"], 1)
        eng = FakeEngine()
        w = self.serve(eng)
        with ThreadPoolExecutor(4) as pool:
            out = list(pool.map(lambda i: self.ask(w, f"q{i}"), range(4)))
        self.assertEqual(([o["status"] for o in out], eng.peak, w.served), (["ok"] * 4, 1, 4))

    def test_1_a_value_that_is_no_count_refuses_the_start(self):
        self.assertEqual(t48_conf({"t48": {"concurrency": 4}})["concurrency"], 4)
        for bad in (0, -1, 1.5, "4", True, None):
            with self.subTest(bad=bad), self.assertRaises(SystemExit):
                t48_conf({"t48": {"concurrency": bad}})

    def test_2_four_interleaved_requests_keep_their_own_record(self):
        w = self.serve(FakeEngine(parties=4), concurrency=4)  # the barrier opens only with all four inside the engine
        with ThreadPoolExecutor(4) as pool:
            out = list(pool.map(lambda i: self.ask(w, f"q{i}"), range(4)))
        for i, o in enumerate(out):
            self.assertEqual((o["status"], o["reply"]["reply"], o["chunk_ids"], o["dropped_claims"]),
                             ("ok", f"reply q{i}", [f"q{i}-a", f"q{i}-b", f"q{i}-c"], i))

    def test_1_busy_and_abandoned_jobs_as_with_one(self):
        eng = FakeEngine()
        w = self.serve(eng, concurrency=2, queue_depth=2)
        with ThreadPoolExecutor(8) as pool:
            running = [pool.submit(self.ask, w, f"HOLD{i}") for i in range(2)]
            self.until(lambda: eng.running == 2)
            late = pool.submit(self.ask, w, "late0", deadline=time.time() + 0.05)
            self.until(lambda: w.q.qsize() == 1)
            queued = pool.submit(self.ask, w, "HOLD3")
            self.until(lambda: w.q.qsize() == 2)
            self.assertEqual(self.ask(w, "over0")["status"], "rejected_busy")
            time.sleep(0.1)
            eng.gate.set()
            self.assertEqual([f.result()["status"] for f in (*running, queued)], ["ok"] * 3)
            self.assertEqual((late.result()["status"], late.result()["error_class"]), ("error", "error_timeout"))
        self.assertEqual(eng.peak, 2)

    def test_1_stop_lets_the_running_and_queued_jobs_finish(self):
        eng = FakeEngine()
        w = self.serve(eng, concurrency=2)
        with ThreadPoolExecutor(3) as pool:
            jobs = [pool.submit(self.ask, w, f"HOLD{i}") for i in range(3)]
            self.until(lambda: eng.running == 2 and w.q.qsize() == 1)
            w.stop()  # what SIGTERM calls; main() then waits for q.join()
            self.thread.join(WAIT)
            self.assertFalse(self.thread.is_alive())
            eng.gate.set()
            w.q.join()
            self.assertEqual([j.result()["status"] for j in jobs], ["ok"] * 3)


class TestEngine(unittest.TestCase):
    def test_engine_part_in_its_own_process(self):
        env = {k: v for k, v in os.environ.items() if T48["env"].get(k, v) is not None}
        env |= {k: v for k, v in T48["env"].items() if v is not None} | {"DEXRAG_DEVICE": "cpu"}
        p = subprocess.run([sys.executable, "-m", "unittest", "deploy.tests.engine_concurrent", "-v"], cwd=REPO, env=env,
                           capture_output=True, text=True, timeout=900)
        print("".join(x + "\n" for x in p.stdout.splitlines() if x.startswith("CONC-RESULT")), end="")
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])


if __name__ == "__main__":
    unittest.main()
