"""Sys-1 A, engine part: the real DemoEngine (this corpus, every lane, rerank order, flow, H1, the claim check) behind a
worker with 1 and with 4 executors. Only the models are stand-ins: the encoder and the reranker are fixed functions of
their text, the LLM is a loopback server whose completion is a fixed function of the request body. Not collected by
discover, as engine_t48.py:

  DEXRAG_MVP=3 deploy/.venv/bin/python -m unittest deploy.tests.engine_concurrent -v

Prints `CONC-RESULT {json}` lines (counts only)."""
from __future__ import annotations

import collections
import hashlib
import json
import os
import re
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from deploy.config import T48, apply_env

if os.environ.get("DEXRAG_MVP") != T48["env"]["DEXRAG_MVP"]:
    raise unittest.SkipTest("run with DEXRAG_MVP=3 in its own process (see the module docstring)")
apply_env(T48["env"] | {"DEXRAG_DEVICE": "cpu"})  # the release's environment, H1 on, before the engine imports

import torch  # noqa: E402

import mvp3_gpu  # noqa: E402
import reason  # noqa: E402
from demo.server import DemoEngine  # noqa: E402
from deploy import worker  # noqa: E402
from deploy.tests.test_concurrent import Base  # noqa: E402

N = 4
# name no product: searched once per product family, or asked back
UNNAMED = ["過電流保護的警報代碼是什麼？", "參數 09-26 的預設值是多少？", "1601h 的 Sub-Index 00h 預設值是多少？",
           "How do I reset the alarm?", "煞車電阻要選多大？", "節點位址怎麼設定？"]


def number(text: str) -> int:
    return int(hashlib.sha256(text.encode()).hexdigest()[:12], 16)


class Model:
    """A stand-in for a GPU model: a fixed function of its input that must never run twice at once."""

    def __init__(self):
        self.busy, self.overlaps, self.pause, self.calls = threading.Lock(), 0, 0.0, 0

    def __call__(self, x):
        if not self.busy.acquire(blocking=False):
            self.overlaps += 1
            return self.run(x)
        try:
            self.calls += 1
            time.sleep(self.pause)
            return self.run(x)
        finally:
            self.busy.release()


class Encoder(Model):
    def run(self, text: str):
        g = torch.Generator().manual_seed(number(text))
        norm = torch.nn.functional.normalize
        return norm(torch.randn(32, generator=g), dim=-1).tolist(), norm(torch.randn(4, 16, generator=g), dim=-1).half()


class Reranker(Model):
    def run(self, pairs):
        return [(number(q + d) / 2 ** 48, 0.0) for q, d in pairs]


def completion(body: dict) -> str:
    """The claims request: quote one line of the first passage and one line no passage prints. The controller: a choice."""
    schema, user, n = body["response_format"]["json_schema"]["schema"], body["messages"][-1]["content"], number(json.dumps(body))
    if "next" in schema["properties"]:
        return json.dumps({"next": ["finish", "handoff", "ask_condition", "diagnosis"][n % 4], "reason": str(n)})
    m = re.search(r"^\[1\] .*\n(?:\[適用.*\]\n)?((?:.+\n?)+)", user, re.M)
    lines = [x.strip() for x in (m[1].splitlines() if m else []) if len(x.strip()) > 8]
    quote = lines[n % len(lines)] if lines else "none"
    return json.dumps({"status": "answer" if n % 5 else "insufficient", "answer_type": "concise", "claims": [
        {"text": quote, "passage": 1, "quote": quote}, {"text": f"not printed {n}", "passage": 1, "quote": f"not printed {n}"}]},
        ensure_ascii=False)


class LLM:
    """The loopback completion server; `peak` is the most requests it held at one moment."""

    def __init__(self, pause: float = 0.05):
        self.pause, self.running, self.peak, self.lock, llm = pause, 0, 0, threading.Lock(), self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                with llm.lock:
                    llm.running += 1
                    llm.peak = max(llm.peak, llm.running)
                time.sleep(llm.pause)
                out = json.dumps({"choices": [{"message": {"content": completion(body)}}]}).encode()
                with llm.lock:
                    llm.running -= 1
                self.send_response(200)
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


def untimed(x):
    return {k: untimed(v) for k, v in x.items() if k not in ("timings", "timing")} if isinstance(x, dict) else x


class TestEngine(Base):
    @classmethod
    def setUpClass(cls):
        cls.enc, cls.sc, cls.llm = Encoder(), Reranker(), LLM()
        cls.addClassCleanup(cls.llm.close)
        cls.eng = DemoEngine(device="cpu", enc=cls.enc, sc=cls.sc, llm_url=cls.llm.url, llm_model="stub")

    def setUp(self):
        self.enc.overlaps = self.sc.overlaps = self.llm.peak = 0
        self.enc.pause = self.sc.pause = 0.002
        self.llm.pause = 0.05

    def answers(self, questions: list[str], concurrency: int) -> tuple[list[dict], float]:
        w = self.serve(self.eng, concurrency=concurrency, queue_depth=len(questions))
        t0 = time.perf_counter()
        with ThreadPoolExecutor(concurrency) as pool:  # `concurrency` users, each sends its next question on an answer
            out = list(pool.map(lambda q: untimed(self.ask(w, q, mode="auto")), questions))
        return out, time.perf_counter() - t0

    def test_4_the_same_replies_with_one_and_with_four(self):
        named = [q["question"] for q in mvp3_gpu.dev()]
        # the last 40: one question from four users at the same moment
        questions = named + UNNAMED * 3 + [q for q in named[:10] for _ in range(N)]
        one, s1 = self.answers(questions, 1)
        self.assertEqual(self.llm.peak, 1)
        four, s4 = self.answers(questions, N)
        differ = [i for i, (a, b) in enumerate(zip(one, four)) if a != b]
        seen = collections.Counter((o["reply"]["status"], (o["reply"].get("trace") or {}).get("gate")) if o["status"] == "ok"
                                   else (o["status"], o["error_class"]) for o in one)
        print("CONC-RESULT " + json.dumps({"questions": len(questions), "different": len(differ), "seconds": [round(s1, 1), round(s4, 1)],
                                           "llm_peak": self.llm.peak, "with_dropped_claims": sum(bool(o.get("dropped_claims")) for o in one),
                                           "outcomes": {f"{a}/{b}": n for (a, b), n in seen.items()}}), flush=True)
        self.assertEqual(differ, [])
        self.assertTrue(all(o["status"] == "ok" for o in one))
        self.assertGreater(seen[("answer", None)], 0)
        self.assertEqual((self.enc.overlaps, self.sc.overlaps), (0, 0))  # one lock around the two GPU models
        self.assertEqual(self.llm.peak, N)

    def test_3_no_model_lock_is_held_while_the_llm_answers(self):
        self.llm.pause = 0.5
        meet, urls = threading.Barrier(N), []
        real = self.eng.call_llm

        def call_llm(*a, **k):
            urls.append(meet.wait(10))  # opens only when four questions wait for their completion at once
            return real(*a, **k)
        self.eng.call_llm = call_llm
        self.addCleanup(lambda: self.eng.__dict__.pop("call_llm", None))
        out, _ = self.answers([q["question"] for q in mvp3_gpu.dev()[:N]], N)
        self.assertEqual((len(urls), [o["status"] for o in out]), (N, ["ok"] * N))

    def test_2_a_retrieval_in_the_engines_own_threads_is_recorded_for_its_question(self):
        """reason.generate_samples is where the engine opens threads; a sample that searches is noted for its question."""
        eng, meet = self.eng, threading.Barrier(N)

        class Sampling:
            llm_model, llm_url = "stub", eng.llm_url

            def retrieve_chunks(self, q):
                return ["m1"], [q], []

            def ask(self, q, mode=None):
                meet.wait(10)
                reason.generate_samples(q, [], None, False, sample_llm=lambda m, s, i: self.retrieve_chunks(f"{q}-{i}") and "{}")
                return {"status": "answer", "reply": q, "claims": []}
        w = self.serve(Sampling(), concurrency=N)
        with ThreadPoolExecutor(N) as pool:
            out = list(pool.map(lambda i: self.ask(w, f"q{i}"), range(N)))
        self.assertEqual([sorted(o["chunk_ids"]) for o in out], [[f"q{i}-{k}" for k in range(3)] for i in range(N)])


if __name__ == "__main__":
    unittest.main()
