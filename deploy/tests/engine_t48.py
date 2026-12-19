"""Prod-1 item 11, engine part: the real DemoEngine on CPU behind both servers. Not collected by discover (the file name
does not match test*.py): retrieve picks its index from DEXRAG_MVP at import, so it runs in its own process.

  DEXRAG_MVP=3 deploy/.venv/bin/python -m unittest deploy.tests.engine_t48 -v      (test_t48 runs it this way)

- path equivalence, general: every dev150 question through demo/server.py /ask and through /api/ask on one engine with
  the replay LLM; the LLM request (sha256 of question, messages, model, template kwargs, taken by wrapping
  engine.call_llm) and the reply JSON (minus `timings`, which is wall-clock) must be equal.
- path equivalence, think: the first 10 dev_g3 questions, with a recording stub HTTP LLM on loopback that answers each
  request body with a fixed JSON instance of the request's schema keyed by the body's sha256.
- a state follow-up round trip, and the failure classes with a stub LLM that refuses, returns 5xx or invalid JSON, hangs.
Prints `T48-RESULT {json}` lines (ids and counts only)."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from deploy.config import REPO, T48, apply_env

if os.environ.get("DEXRAG_MVP") != T48["env"]["DEXRAG_MVP"]:
    raise unittest.SkipTest("run with DEXRAG_MVP=3 in its own process (see the module docstring)")
# what worker.build_t48_factory sets before the engine imports; CPU here. H1 off: these tests force general / think, which
# the engine refuses with DEXRAG_HR=1
apply_env(T48["env"] | {"DEXRAG_DEVICE": "cpu", "DEXRAG_HR": None})

from deploy import app as A  # noqa: E402
from deploy.tests import helpers as H  # noqa: E402

DEV_G3 = REPO / "eval" / "graph1" / "dev_g3.jsonl"
_ENGINE = None


def engine():
    """One CPU engine for the module (about 30 s to load): live bge-m3 query encoder, stored ColBERT and reranker scores."""
    global _ENGINE
    if _ENGINE is None:
        import mvp4
        from demo.server import DemoEngine
        replay = mvp4.OUT / "qwen3.6-27b.jsonl"  # the file demo/parity.py replays
        if not replay.exists():
            raise FileNotFoundError(f"replay file missing: {replay}")
        _ENGINE = DemoEngine(device="cpu", replay=replay)
    return _ENGINE


def result(name: str, data: dict) -> None:
    print("T48-RESULT " + json.dumps({"test": name} | data, ensure_ascii=False), flush=True)


def core(reply: dict) -> dict:
    return {k: v for k, v in reply.items() if k != "timings"}


class DemoServer:
    """demo/server.py create_server on loopback, around the same engine."""

    def __init__(self, eng):
        from demo.server import create_server
        self.srv = create_server("127.0.0.1", 0, eng)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}/ask"

    def ask(self, payload: dict) -> tuple[int, dict]:
        req = urllib.request.Request(self.url, data=json.dumps(payload).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


def instance(schema: dict, h: int):
    """A fixed JSON value for a JSON schema; `h` (from the request body's sha256) picks enum values and array sizes."""
    if "enum" in schema:
        return schema["enum"][h % len(schema["enum"])]
    t = schema.get("type")
    if t == "object":
        return {k: instance(v, h // 3 + i) for i, (k, v) in enumerate((schema.get("properties") or {}).items())}
    if t == "array":
        return [instance(schema.get("items") or {}, h // 7)] if h % 2 else []
    if t == "boolean":
        return bool(h % 2)
    if t in ("integer", "number"):
        return h % 3
    return ""


class StubLLM:
    """OpenAI-style stub on loopback. behaviour: schema | refuse (close without a response) | http500 | badjson | hang
    (wait for `release`, at most 60 s, then answer like schema). Records the sha256 of every POST body."""

    def __init__(self, behaviour: str = "schema", model: str = "stub-model"):
        self.behaviour, self.bodies, self.release = behaviour, [], threading.Event()
        stub = self

        class Hd(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, code: int, body: bytes):
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                self._send(200, json.dumps({"data": [{"id": model}]}).encode())

            def do_POST(self):
                raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                sha = hashlib.sha256(raw).hexdigest()
                stub.bodies.append(sha)
                b = stub.behaviour
                if b == "refuse":
                    self.close_connection = True
                    return
                if b == "http500":
                    return self._send(500, b'{"error": "synthetic"}')
                if b == "badjson":
                    return self._send(200, b"synthetic not json")
                if b == "hang":
                    stub.release.wait(60)
                schema = json.loads(raw)["response_format"]["json_schema"]["schema"]
                content = json.dumps(instance(schema, int(sha[:12], 16)), ensure_ascii=False)
                self._send(200, json.dumps({"choices": [{"message": {"content": content}}]}).encode())
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), Hd)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"

    def close(self):
        self.release.set()
        self.srv.shutdown()
        self.srv.server_close()


@contextlib.contextmanager
def captured_llm(eng):
    """Wrap engine.call_llm (with the replay LLM it returns before the HTTP payload is built, server.py:319-320)."""
    import llm1_host
    seen: list[str] = []
    template = llm1_host.MODELS.get(eng.model_name, {}).get("template", {"enable_thinking": False})
    orig = type(eng).call_llm.__get__(eng)

    def wrapped(question, messages):
        seen.append(hashlib.sha256(json.dumps({"question": question, "messages": messages, "model": eng.llm_model,
                                               "chat_template_kwargs": template}, sort_keys=True,
                                              ensure_ascii=False).encode()).hexdigest())
        return orig(question, messages)
    eng.call_llm = wrapped
    try:
        yield seen
    finally:
        del eng.call_llm


@contextlib.contextmanager
def live_llm(eng, stub: StubLLM):
    """The engine without the replay LLM, talking HTTP to `stub`."""
    replay, url = eng.replay, eng.llm_url
    eng.replay, eng.llm_url = None, stub.url
    try:
        yield
    finally:
        eng.replay, eng.llm_url = replay, url


class EngineBase(unittest.TestCase):
    t48: dict | None = H.HR_OFF

    @classmethod
    def setUpClass(cls):
        cls.eng = engine()
        cls.demo = DemoServer(cls.eng)

    @classmethod
    def tearDownClass(cls):
        cls.demo.close()

    def setUp(self):
        self.svc = H.T48Service(self.eng, t48=self.t48)

    def tearDown(self):
        self.svc.close()

    def both(self, payload: dict, seen: list) -> tuple:
        """(demo code, demo reply, demo LLM requests, t48 code, t48 body, t48 LLM requests)."""
        seen.clear()
        ca, a = self.demo.ask(payload)
        ha = list(seen)
        seen.clear()
        cb, b, _ = self.svc.ask(payload)
        return ca, a, ha, cb, b, list(seen)

    def same(self, ca, a, ha, cb, b, hb, want_q: str) -> bool:
        # Cloud-Trial-1: the service strips the engine-internal keys (A.INTERNAL_REPLY_KEYS) and adds ticket_offer
        return (ca == cb == 200 and ha == hb
                and core({k: v for k, v in a.items() if k not in A.INTERNAL_REPLY_KEYS})
                == core({k: v for k, v in b.items() if k not in ("request_id", "schema_version", "release_id", "question",
                                                                 "ticket_offer")})
                and b.get("question") == want_q)


class TestEquivalence(EngineBase):
    def test_11_general_dev150_same_llm_request_and_reply(self):
        import mvp3_gpu
        from demo.server import MAX_QUESTION_CHARS
        self.assertEqual(T48["max_chars"], MAX_QUESTION_CHARS)  # the copied DEMO limit
        qs = mvp3_gpu.dev()
        t0, diffs, n_llm = time.perf_counter(), [], 0
        with captured_llm(self.eng) as seen:
            for q in qs:
                ca, a, ha, cb, b, hb = self.both({"question": q["question"], "state": None, "mode": "general"}, seen)
                n_llm += bool(ha)
                if not self.same(ca, a, ha, cb, b, hb, q["question"]):
                    diffs.append(q["id"])
        result("general_dev150", {"equal": len(qs) - len(diffs), "total": len(qs), "diff_ids": diffs,
                                  "with_llm_call": n_llm, "seconds": round(time.perf_counter() - t0, 1)})
        self.assertEqual(len(qs), 150)
        self.assertEqual(diffs, [])

    def test_11_think_dev_g3_10_same_llm_requests_and_reply(self):
        if not DEV_G3.exists():
            self.fail(f"missing: {DEV_G3}")
        qs = [json.loads(ln) for ln in DEV_G3.read_text("utf-8").splitlines() if ln.strip()][:10]
        stub = StubLLM()
        t0, diffs, routes, n_req = time.perf_counter(), [], {}, 0
        try:
            with live_llm(self.eng, stub):
                for q in qs:
                    p = {"question": q["question"], "state": None, "mode": "think"}
                    stub.bodies.clear()
                    ca, a = self.demo.ask(p)
                    ha = sorted(stub.bodies)
                    stub.bodies.clear()
                    cb, b, _ = self.svc.ask(p)
                    hb = sorted(stub.bodies)
                    n_req += len(ha)
                    routes[q["id"]] = (a.get("route"), a.get("status"))
                    if not self.same(ca, a, ha, cb, b, hb, q["question"]):
                        diffs.append(q["id"])
        finally:
            stub.close()
        result("think_dev_g3", {"equal": len(qs) - len(diffs), "total": len(qs), "diff_ids": diffs, "llm_requests": n_req,
                                "route_status": routes, "seconds": round(time.perf_counter() - t0, 1)})
        self.assertEqual(len(qs), 10)
        self.assertEqual(diffs, [])

    def test_11_state_followup_round_trip(self):
        from demo.server import resolve_followup_question
        cases = [("交流那台", {"pending": "這台的電源輸入範圍是多少？", "candidates": [], "inferred": False}),
                 ("我用的是 M1", {"pending": "額定轉矩是多少？", "candidates": ["m1"], "inferred": True}),
                 ("M1 的 CAN 鮑率怎麼設？", {"pending": "額定轉矩是多少？", "candidates": ["m1"], "inferred": True}),
                 ("EC550", {"pending": "EC550 的過電流保護怎麼設定？", "inferred": False})]  # the page's clarify state
        diffs = []
        with captured_llm(self.eng) as seen:
            for turn, st in cases:
                want = resolve_followup_question(turn, st, self.eng)
                ca, a, ha, cb, b, hb = self.both({"question": turn, "state": st, "mode": "general"}, seen)
                if not self.same(ca, a, ha, cb, b, hb, want):
                    diffs.append(turn)
        result("state_round_trip", {"equal": len(cases) - len(diffs), "total": len(cases)})
        self.assertEqual(diffs, [])
        self.assertEqual([r["question_asked"] for r in self.svc.records()][-2:],
                         ["M1 的 CAN 鮑率怎麼設？", "EC550 EC550 的過電流保護怎麼設定？"])


class TestItem5And8(EngineBase):
    def test_5_chunk_ids_and_dropped_claims_recorded_around_the_engine(self):
        import mvp3_gpu
        q = next(x["question"] for x in mvp3_gpu.dev() if x["id"] == "mvp3-002")
        c, body, _ = self.svc.ask({"question": q})
        rec = self.svc.records()[-1]
        _route, ids, _p = self.eng.retrieve_chunks(q)  # the same call outside a request (the wrapper only notes ids)
        self.assertEqual((c, rec["chunk_ids"]), (200, list(dict.fromkeys(ids))))
        self.assertIsInstance(rec["dropped_claims"], int)
        self.assertEqual(len(rec["claims"]), len(body["claims"]))
        think = {}
        stub = StubLLM()
        try:
            with live_llm(self.eng, stub):
                for g in [json.loads(ln) for ln in DEV_G3.read_text("utf-8").splitlines() if ln.strip()][:3]:
                    self.svc.ask({"question": g["question"], "mode": "think"})
                    r = self.svc.records()[-1]
                    think[g["id"]] = [r["route_kind"], r["outcome"], len(r["chunk_ids"] or []), r["dropped_claims"]]
        finally:
            stub.close()
        result("item5_capture", {"general_chunk_ids": len(rec["chunk_ids"]), "general_dropped": rec["dropped_claims"],
                                 "think": think})
        self.assertTrue(all(v[2] > 0 for v in think.values()), think)

    def test_8_dirty_check_covers_every_repository_module_the_engine_loaded(self):
        from deploy import release
        loaded = {Path(m.__file__) for m in list(sys.modules.values()) if getattr(m, "__file__", None)}
        loaded = {p.resolve() for p in loaded if p.is_absolute()}  # some torch modules carry a relative __file__
        mine = {p.relative_to(REPO) for p in loaded if p.is_relative_to(REPO) and not any(s.startswith(".venv") for s in p.parts)}
        uncovered = sorted(str(p) for p in mine if not any(str(p) == c or str(p).startswith(c + "/") for c in release.T48_CODE))
        result("item8_code_paths", {"engine_modules": len(mine), "uncovered": uncovered})
        self.assertEqual(uncovered, [])

    def test_8_release_reranker_name_is_the_engines(self):
        import mvp3_gpu
        from deploy import release
        self.assertEqual(release.T48_RERANKER, mvp3_gpu.RR)  # review fix 6: release.py cannot import mvp3_gpu itself


class TestFailures(EngineBase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        import mvp3_gpu
        cls.Q = next(q["question"] for q in mvp3_gpu.dev() if q["id"] == "mvp3-002")  # routed: the LLM is called

    def ask_with(self, behaviour: str, mode: str = "general"):
        stub = StubLLM(behaviour)
        err = io.StringIO()
        try:
            with live_llm(self.eng, stub), contextlib.redirect_stderr(err):
                c, body, _ = self.svc.ask({"question": self.Q, "mode": mode})
        finally:
            stub.close()
        return c, body, len(stub.bodies), err.getvalue()

    def test_6_stub_llm_refuses_5xx_invalid_json(self):
        out = {}
        for behaviour, code, cls, posts in (("refuse", 503, "error_llm", 2), ("http500", 503, "error_llm", 1),
                                            ("badjson", 500, "error_internal", 1)):
            c, body, n, log = self.ask_with(behaviour)
            out[behaviour] = [c, body.get("status"), n]
            self.assertEqual((c, body["status"], body["message"], n), (code, cls, A.MSG[cls], posts), behaviour)
            self.assertEqual(set(body), {"request_id", "schema_version", "release_id", "status", "message"})
            self.assertIn(f"[{body['request_id']}] Traceback", log)
        # think mode: reason.py catches some LLM failures itself (reason.py:119 route -> "fact"); recorded, not asserted
        for behaviour in ("refuse", "http500"):
            c, body, n, _ = self.ask_with(behaviour, "think")
            out[f"think_{behaviour}"] = [c, body.get("status"), n]
        result("failure_classes", out)

    def test_6_stub_llm_hangs_504_then_the_queue_recovers(self):
        self.svc.close()
        self.svc = H.T48Service(self.eng, t48=H.HR_OFF | {"budget_s": {"general": 3, "think": 240, "auto": 3}})  # no mode = auto
        stub = StubLLM("hang")
        try:
            with live_llm(self.eng, stub):
                t0 = time.perf_counter()
                c, body, _ = self.svc.ask({"question": self.Q})
                waited = time.perf_counter() - t0
                self.assertEqual((c, body["status"], body["message"]), (504, "error_timeout", A.MSG["error_timeout"]))
                self.assertTrue(12.5 < waited < 30, waited)  # the socket deadline: budget + 10 s
                stub.behaviour = "schema"
                stub.release.set()  # the executor finishes the abandoned job, then serves the next one
                for _ in range(300):
                    if self.svc.w.served == 1:
                        break
                    time.sleep(0.1)
                c2, body2, _ = self.svc.ask({"question": self.Q})
        finally:
            stub.close()
        result("hang", {"code": c, "waited_s": round(waited, 1), "abandoned_job_finished": self.svc.w.served >= 1,
                        "next_code": c2})
        self.assertEqual((c2, self.svc.w.served), (200, 2))
        self.assertEqual(self.svc.records()[0]["error_class"], "error_timeout")


if __name__ == "__main__":
    unittest.main()
