"""Prod-1 items 2, 3, 4, 6, 7, 11: the `t48` backend's shell (input rules, level, failures, budgets, queue, readiness)
with a fake engine and no torch, plus the engine part (deploy/tests/engine_t48.py: path equivalence on dev150 and
dev_g3, state round trip, stub-LLM failure classes) run in a child process with DEXRAG_MVP=3. Synthetic questions."""
from __future__ import annotations

import concurrent.futures as cf
import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
import subprocess
import sys
import threading
import time
import unittest
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from deploy import app as A
from deploy.config import REPO, T48, TZ
from deploy.tests import helpers as H

ANSWER = {"status": "answer", "reply": "synthetic", "claims": [], "timings": {"total_s": 0.0}, "model": "fake"}
ADDED = {"request_id", "schema_version", "release_id", "question"}  # item 3: added to the DEMO /ask JSON
ERROR_KEYS = {"request_id", "schema_version", "release_id", "status", "message"}


class FakeEngine:
    llm_model = "fake-model"

    def __init__(self, llm_url: str = "http://127.0.0.1:9"):
        self.llm_url, self.calls, self.gate = llm_url, [], threading.Event()

    def ask(self, q: str, mode: str | None = None) -> dict:
        self.calls.append((q, mode))
        if "SLOW" in q:
            self.gate.wait(10)
        if "SLEEP" in q:
            time.sleep(0.5)
        if "REFUSED" in q:
            raise urllib.error.URLError(ConnectionRefusedError(111, "synthetic refused"))
        if "HTTP500" in q:
            raise urllib.error.HTTPError("http://x", 500, "synthetic", {}, None)
        if "BROKEN" in q:
            json.loads("synthetic not json")
        return dict(ANSWER)


def fake_resolve(q: str, state, engine) -> str:
    return f"{q} {state['pending']}" if isinstance(state, dict) and state.get("pending") else q


class T48Base(unittest.TestCase):
    depth = 4
    t48: dict | None = None

    def setUp(self):
        self.eng = FakeEngine()
        self.svc = H.T48Service(self.eng, resolve=fake_resolve, depth=self.depth, t48=self.t48,
                                accounts=(("u0", "staff", "L3"), ("low", "staff", "L2"), ("top", "staff", "L4")))

    def tearDown(self):
        self.eng.gate.set()
        self.svc.close()


class TestT48Shell(T48Base):
    def test_3_rejected_inputs_never_reach_the_engine(self):
        cases = [({"question": ""}, 400, "empty"), ({"question": "  \t "}, 400, "empty"), ({"question": "​"}, 400, "empty"),
                 ({}, 400, "empty"), ({"question": 5}, 400, "empty"), (["not", "an", "object"], 400, "empty"),
                 ({"question": "長" * 501}, 413, "rejected_input"),
                 ({"question": "㍿" * 200}, 413, "rejected_input"),  # 200 typed, 800 after NFKC: the NFKC form counts
                 ({"question": "M1", "mode": "fast"}, 400, "invalid"), ({"question": "M1", "mode": 1}, 400, "invalid"),
                 ({"question": "M1", "mode": ""}, 400, "invalid"),
                 ({"question": "M1", "state": "x"}, 400, "invalid"), ({"question": "M1", "state": []}, 400, "invalid"),
                 ({"question": "M1", "state": {"pending": 1}}, 400, "invalid"),
                 ({"question": "M1", "state": {"candidates": "m1"}}, 400, "invalid"),
                 ({"question": "M1", "state": {"candidates": [1]}}, 400, "invalid"),
                 ({"question": "M1", "state": {"inferred": "yes"}}, 400, "invalid"),
                 ({"question": "M1", "state": {"pending": "a", "extra": 1}}, 400, "invalid"),
                 ({"question": "M1", "state": {"pending": "長" * 700}}, 400, "invalid"),  # 2.1 KB of UTF-8
                 # merged in the worker: 2 + 1 + 499 > 500 (demo/server.py:464 checks the merged question too)
                 ({"question": "M1", "state": {"pending": "問" * 499}}, 413, "rejected_input")]
        for payload, code, msg in cases:
            with self.subTest(payload=str(payload)[:60]):
                c, body, _ = self.svc.ask(payload)
                self.assertEqual((c, body["status"], body["message"]), (code, "rejected_input", A.MSG[msg]))
                self.assertEqual(set(body), ERROR_KEYS)
        self.assertEqual(self.eng.calls, [])
        recs = self.svc.records()
        self.assertEqual(len(recs), len(cases))
        self.assertTrue(all(r["status"] == "rejected_input" for r in recs))
        self.assertTrue(max(len(r["question"]) for r in recs) <= T48["max_chars"])

    def test_3_accepted_state_shapes_and_mode_default(self):
        states = [None, {}, {"pending": "p", "inferred": False},  # the page's own clarify state (index.html:829)
                  {"pending": "p", "candidates": ["m1", "rms1"], "inferred": True}]  # the engine's (reason.py:1155)
        for st in states:
            c, body, _ = self.svc.ask({"question": "M1", "state": st})
            self.assertEqual(c, 200, st)
            self.assertEqual(body["question"], fake_resolve("M1", st, None))
        self.svc.ask({"question": "M1", "mode": "think"})
        self.assertEqual([m for _, m in self.eng.calls], ["general"] * 4 + ["think"])

    def test_3_response_is_the_reply_plus_four_fields_and_the_engine_gets_strip_only(self):
        typed = " 　ＥＣ５５０ 的參數\t"  # full-width: NFKC would fold it; the engine must get it as typed
        c, body, _ = self.svc.ask({"question": typed, "mode": "general"})
        self.assertEqual(c, 200)
        self.assertEqual(self.eng.calls, [(typed.strip(), "general")])
        self.assertEqual({k: v for k, v in body.items() if k not in ADDED}, ANSWER)
        self.assertEqual((body["schema_version"], body["release_id"], body["question"]), (2, "test-release", typed.strip()))
        rec = self.svc.records()[-1]
        self.assertEqual((rec["request_id"], rec["status"], rec["mode"]), (body["request_id"], "ok", "general"))
        self.assertEqual(rec["question_nfkc"], "EC550 的參數")
        self.assertNotIn("hits", rec)  # old-path fields are not written on t48

    def test_4_below_l3_refused_with_fixed_message(self):
        c, body, _ = self.svc.ask({"question": "M1"}, self.svc.client("low"))
        self.assertEqual((c, body["status"], body["message"]), (403, "refused_level", A.MSG["level"]))
        self.assertEqual(self.eng.calls, [])
        c, _, _ = self.svc.ask({"question": "M1"}, self.svc.client("top"))  # L4 may read L3 documents
        self.assertEqual(c, 200)

    def test_6_connection_error_retried_once_then_error_llm_and_no_exception_text(self):
        for q, n_calls, code, cls in (("REFUSED", 2, 503, "error_llm"), ("HTTP500", 1, 503, "error_llm"),
                                      ("BROKEN", 1, 500, "error_internal")):
            self.eng.calls.clear()
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                c, body, _ = self.svc.ask({"question": q})
            self.assertEqual((c, body["status"], body["message"]), (code, cls, A.MSG[cls]))
            self.assertEqual(set(body), ERROR_KEYS)
            self.assertEqual(len(self.eng.calls), n_calls, q)
            self.assertNotIn("synthetic", json.dumps(body, ensure_ascii=False))
            tb = [ln for ln in err.getvalue().splitlines() if "Traceback" in ln or ln.lstrip().startswith("File ")]
            self.assertTrue(tb and all(ln.startswith(f"[{body['request_id']}] ") for ln in tb), err.getvalue()[-800:])
            rec = self.svc.records()[-1]
            self.assertEqual((rec["status"], rec["error_class"]), ("error", cls))

    def test_2_no_service_window_on_t48(self):
        self.svc.clock.set(dt.datetime(2026, 10, 29, 8, 30, tzinfo=TZ))  # before the search window opens (session valid)
        c, body, _ = self.svc.ask({"question": "M1"})
        self.assertEqual((c, body["status"]), (200, "answer"))

    def test_6_failure_in_the_followup_merge_is_logged_with_the_request_id(self):
        def broken(q, state, engine):
            raise RuntimeError("synthetic merge failure")
        self.svc.pipe.resolve = broken
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            c, body, _ = self.svc.ask({"question": "M1"})
        self.assertEqual((c, body["status"]), (500, "error_internal"))
        self.assertIn(f"[{body['request_id']}] Traceback", err.getvalue())
        self.assertEqual(self.eng.calls, [])

    def test_2_admin_metrics_have_no_window_alerts_on_t48(self):
        self.svc.auth.add_user("adm", "pw-adm-correct-horse", "Display Adm", "admin", "L3")
        self.svc.pw["adm"] = "pw-adm-correct-horse"
        adm = self.svc.client("adm")
        self.svc.clock.set(dt.datetime(2026, 10, 29, 8, 30, tzinfo=TZ))  # before 09:00: past_kill on the search path
        self.assertEqual(adm.get("/api/admin/metrics").json()["alerts"], [])

    def test_2_form_ask_is_not_served_on_t48(self):
        self.assertEqual(self.svc.c.post("/ask", data={"question": "M1"}).status_code, 404)


class TestT48Budget(T48Base):
    t48 = {"budget_s": {"general": 0.2, "think": 240}}

    def test_6_answer_over_the_budget_is_error_timeout_504(self):
        c, body, _ = self.svc.ask({"question": "SLEEP"})
        self.assertEqual((c, body["status"], body["message"]), (504, "error_timeout", A.MSG["error_timeout"]))
        self.assertEqual(self.svc.records()[-1]["error_class"], "error_timeout")

    def test_6_socket_deadline_is_the_budget_plus_10s_per_mode(self):
        seen = []
        orig = A.worker.ask
        A.worker.ask = lambda sp, payload, timeout=180.0: (seen.append(timeout), orig(sp, payload, timeout))[1]
        try:
            self.svc.ask({"question": "M1"})
            self.svc.ask({"question": "M1", "mode": "think"})
        finally:
            A.worker.ask = orig
        self.assertEqual(seen, [10.2, 250])


class TestT48Queue(T48Base):
    depth = 1

    def test_7_full_queue_is_rejected_busy_503_with_retry_after(self):
        with cf.ThreadPoolExecutor(6) as ex:
            futs = [ex.submit(self.svc.ask, {"question": f"SLOW {i}"}, self.svc.client("u0")) for i in range(6)]
            time.sleep(2.0)
            self.eng.gate.set()
            out = [f.result() for f in futs]
        busy = [(c, b, h) for c, b, h in out if b["status"] == "rejected_busy"]
        self.assertGreaterEqual(len(busy), 3)  # one running + one queued at most
        for c, b, h in busy:
            self.assertEqual((c, b["message"], h.get("retry-after")), (503, A.MSG["rejected_busy"], "5"))
        self.assertEqual(len(busy) + sum(1 for _, b, _ in out if b["status"] == "answer"), 6)


class ModelsStub:
    """Loopback /v1/models only."""

    def __init__(self, model: str):
        class Hd(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                body = json.dumps({"data": [{"id": model}]}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), Hd)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


class TestT48Ready(T48Base):
    def test_6_readyz_needs_the_pinned_model_on_the_llm_endpoint(self):
        r = self.svc.c.get("/readyz")  # nothing listens on the default url
        self.assertEqual((r.status_code, r.json()["workers"]["L3"]["llm_ok"]), (503, False))
        for model, code in (("fake-model", 200), ("another-model", 503)):
            stub = ModelsStub(model)
            try:
                self.eng.llm_url = stub.url
                r = self.svc.c.get("/readyz")
                self.assertEqual((r.status_code, r.json()["workers"]["L3"]["llm_ok"]), (code, code == 200), model)
            finally:
                stub.close()


class TestT48Process(unittest.TestCase):
    def test_2_web_process_on_t48_imports_no_engine_or_torch(self):
        code = ("import sys; from deploy.tests import helpers as H; from deploy import app;"
                "cfg, d = H.tmp_cfg(); app.create_app(cfg, H.stub_release(cfg) | {'backend': 't48'}); H.cleanup(d);"
                "print(sorted(m for m in ('torch', 'openvino', 'transformers', 'sentence_transformers', 'demo.server',"
                " 'reason', 'mvp4', 'mvp3_gpu', 'llm1_host', 'deploy.search') if m in sys.modules))")
        p = subprocess.run([sys.executable, "-c", code], cwd=str(REPO), capture_output=True, text=True, timeout=120)
        self.assertEqual(p.stdout.strip(), "[]", p.stderr[-500:])

    def test_11_engine_part_in_its_own_process(self):
        """deploy/tests/engine_t48.py: the real DemoEngine on CPU (retrieve picks its index from DEXRAG_MVP at import, so
        it cannot share this process with the search tests)."""
        if importlib.util.find_spec("torch") is None:
            self.skipTest("the engine needs torch; run: DEXRAG_MVP=3 <python with torch> -m unittest deploy.tests.engine_t48 -v")
        env = dict(os.environ) | T48["env"]
        p = subprocess.run([sys.executable, "-m", "unittest", "deploy.tests.engine_t48", "-v"], cwd=str(REPO), env=env,
                           capture_output=True, text=True, timeout=3600)
        summary = [ln for ln in p.stdout.splitlines() if ln.startswith("T48-RESULT ")]
        for ln in summary:
            print(ln, flush=True)
        H.report("prod1_engine", {"returncode": p.returncode, "results": [json.loads(ln[11:]) for ln in summary]})
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        self.assertIn("OK", p.stderr.strip().splitlines()[-1])


if __name__ == "__main__":
    unittest.main()
