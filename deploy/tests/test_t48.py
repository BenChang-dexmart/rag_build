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
import re
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from fastapi.testclient import TestClient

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

    def retrieve_chunks(self, q: str):
        return ["m1"], ["syn-c1", "syn-c2", "syn-c1"], []

    def ask(self, q: str, mode: str | None = None) -> dict:
        self.calls.append((q, mode))
        self.retrieve_chunks(q)  # as DemoEngine._ask_fact does; the pipeline records the ids (item 5)
        if "LATEREFUSED" in q:
            time.sleep(0.3)
            raise urllib.error.URLError(ConnectionRefusedError(111, "synthetic refused"))
        if "CLAIMS" in q:
            return {"status": "answer", "route": "fact", "model": "fake", "timings": {"total_s": 0.1},
                    "reply": f"合成回覆甲乙丙丁戊己庚辛 {q}", "dropped": [{"claim": "x"}, {"claim": "y"}],
                    "claims": [{"text": "合成主張子丑寅卯辰巳午未", "doc_id": "syn-doc", "title": "T", "pages": [3, 3],
                                "quote": "合成引文申酉戌亥天地玄黃"}]}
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


class TestReviewFixes(T48Base):
    """reviews/2026-11-10-Prod1-a-code.md: each test fails without its fix."""

    def worker_ask(self, q: str, deadline: float, out: list):
        out.append(A.worker.ask(self.svc.cfg.socket("L3"), {"op": "ask", "request_id": q, "question": q, "mode": "general",
                                                            "state": None, "user_level": "L3", "deadline": deadline}, 30))

    def test_r1_queued_job_past_its_deadline_is_not_run(self):
        out: list = []
        ts = [threading.Thread(target=self.worker_ask, args=("SLOW head", time.time() + 60, out))]
        ts[0].start()
        time.sleep(0.3)
        ts += [threading.Thread(target=self.worker_ask, args=(f"queued {i}", time.time() + 0.3, out)) for i in range(2)]
        for t in ts[1:]:
            t.start()
        time.sleep(1.0)  # the queued jobs' deadline passes while the head runs
        self.eng.gate.set()
        for t in ts:
            t.join(10)
        self.assertEqual([q for q, _ in self.eng.calls], ["SLOW head"])
        self.assertEqual(sorted(str(r.get("error_class")) for r in out), ["None", "error_timeout", "error_timeout"])

    def test_r1_no_retry_after_the_deadline_and_the_record_is_error_timeout(self):
        self.svc.close()
        self.svc = H.T48Service(self.eng, resolve=fake_resolve, t48={"budget_s": {"general": 0.2}})
        c, body, _ = self.svc.ask({"question": "LATEREFUSED"})
        self.assertEqual((c, body["status"]), (504, "error_timeout"))
        self.assertEqual(len(self.eng.calls), 1)
        self.assertEqual((self.svc.records()[-1]["status"], self.svc.records()[-1]["error_class"]), ("error", "error_timeout"))

    def test_r2_lone_surrogates_are_rejected_input_with_a_record(self):
        bodies = [b'{"question": "M1 \\ud800"}', b'{"question": "M1", "mode": "\\udfff"}',
                  b'{"question": "M1", "state": {"pending": "\\ud800"}}', b'{"question": "M1", "state": {"candidates": ["\\ud800"]}}']
        for raw in bodies:
            r = self.svc.c.post("/api/ask", content=raw, headers={"content-type": "application/json"})
            self.assertEqual((r.status_code, r.json()["status"], r.json()["message"]), (400, "rejected_input", A.MSG["invalid"]), raw)
        self.assertEqual(self.eng.calls, [])
        recs = self.svc.records()
        self.assertEqual([(x["status"], x["error_class"]) for x in recs], [("rejected_input", "encoding")] * 4)
        self.assertTrue(A.logstore.verify(self.svc.cfg)["ok"])

    def test_r3_nested_overrides_merge_key_by_key_and_bad_tables_refuse(self):
        from deploy.config import t48_conf
        c = t48_conf({"t48": {"budget_s": {"general": 3}, "env": {"DEXRAG_REASON": "1"}}})
        self.assertEqual((c["budget_s"], c["env"]["DEXRAG_MVP"], c["env"]["DEXRAG_REASON"]), ({"general": 3, "think": 240}, "3", "1"))
        for bad in ({"budget_s": {"think": 0}}, {"budget_s": {"think": None}}, {"env": {"DEXRAG_MVP": None}}, {"env": {"DEXRAG_MVP": "1"}}):
            with self.assertRaises(SystemExit, msg=bad):
                t48_conf({"t48": bad})
        with self.assertRaises(SystemExit):
            A.create_app(self.svc.cfg, H.stub_release(self.svc.cfg) | {"backend": "t48", "t48": {"budget_s": {"think": -1}}},
                         store=self.svc.store, auth=self.svc.auth)
        with self.assertRaises(SystemExit):
            A.worker.build_t48_factory({"t48": {"env": {"DEXRAG_MVP": None}}})
        self.svc.close()
        self.svc = H.T48Service(self.eng, resolve=fake_resolve, t48={"budget_s": {"general": 3}})
        self.assertEqual(self.svc.ask({"question": "M1", "mode": "think"})[0], 200)  # was a KeyError -> plain-text 500

    def test_r4_mode_is_logged_only_when_valid(self):
        self.svc.ask({"question": "", "mode": "client text " * 50})
        self.svc.ask({"question": "M1", "mode": {"x": "y"}})
        recs = [x for sg in A.logstore.segments(self.svc.cfg.logs) for x in A.logstore.read_records(sg.path)[0]
                if x["kind"] in ("request_start", "request")]
        self.assertEqual([x["mode"] for x in recs], [None] * 4)

    def test_r5_search_readyz_keeps_its_old_shape(self):
        cfg, d = H.tmp_cfg()
        w = H.start_worker(cfg, "L3", H.StubPipeline)
        st = H.store(cfg)
        try:
            app = A.create_app(cfg, H.stub_release(cfg), store=st, checker=object())
            r = TestClient(app, base_url="https://testserver").get("/readyz")
            self.assertEqual(set(r.json()["workers"]["L3"]), {"state", "reason", "warm", "manifest_ok", "mode", "queue"})
        finally:
            w.stop()
            st.close()
            H.cleanup(d)


class TestSearchSurrogate(unittest.TestCase):
    def test_r2_search_rejects_lone_surrogates_with_a_record(self):
        from deploy.auth import Auth
        cfg, d = H.tmp_cfg()
        clock = H.Clock()
        w = H.start_worker(cfg, "L3", H.StubPipeline)
        auth = Auth(cfg, clock=lambda: clock().timestamp())
        pw = H.users(auth)
        st = H.store(cfg, clock)
        try:
            c = TestClient(A.create_app(cfg, H.stub_release(cfg), clock=clock, store=st, auth=auth), base_url="https://testserver")
            c.headers["x-csrf-token"] = H.login(c, "alice", pw["alice"])
            r = c.post("/api/ask", content=b'{"question": "M1 \\ud800 x"}', headers={"content-type": "application/json"})
            self.assertEqual((r.status_code, r.json()["status"], r.json()["message"]), (400, "rejected_input", A.MSG["invalid"]))
            rec = [x for sg in A.logstore.segments(cfg.logs) for x in A.logstore.read_records(sg.path)[0] if x["kind"] == "request"]
            self.assertEqual((rec[-1]["status"], rec[-1]["error_class"], rec[-1]["question"]), ("rejected_input", "encoding", "M1 ? x"))
        finally:
            w.stop()
            st.close()
            H.cleanup(d)


class TestItem5Log(T48Base):
    def test_5_schema2_record(self):
        c, body, _ = self.svc.ask({"question": "M1 CLAIMS", "mode": "think", "state": {"pending": "p", "inferred": False}})
        self.assertEqual(c, 200)
        rec = self.svc.records()[-1]
        want = {"schema_version": 2, "mode": "think", "user_level": "L3", "route_kind": "fact", "outcome": "answer",
                "question_asked": "M1 CLAIMS p", "reply": body["reply"], "dropped_claims": 2, "chunk_ids": ["syn-c1", "syn-c2"],
                "model": "fake", "release_id": "test-release", "state": {"pending": "p", "inferred": False},
                "claims": [{"text": "合成主張子丑寅卯辰巳午未", "doc_id": "syn-doc", "pages": [3, 3], "quote": "合成引文申酉戌亥天地玄黃"}]}
        self.assertEqual({k: rec[k] for k in want}, want)
        self.assertEqual(rec["user"]["username"], "u0")
        self.assertEqual(rec["timings"], {"total_s": 0.1})
        self.assertFalse(set(rec) & {"hits", "query_tokens", "hit_terms", "gate_nonfrozen", "citations", "tier_corpus_sha256",
                                     "tier_map_sha256", "n_tokens_rr", "package_id", "decision", "answer"})
        self.svc.ask({"question": "HTTP500"})
        self.assertEqual(self.svc.records()[-1]["outcome"], "error_llm")

    def test_5_redaction_leaves_no_8_char_substring_in_any_service_store(self):
        from deploy import curate, redact
        q = "CLAIMS 請問合成型號零壹貳參的額定電流與保護設定為何"
        pending = "合成待問題目肆伍陸柒捌玖拾佰仟"
        c, body, _ = self.svc.ask({"question": q, "state": {"pending": pending, "candidates": ["m1"], "inferred": False}})
        self.assertEqual(c, 200)
        other = self.svc.client("top")
        self.svc.ask({"question": "M1 another user's synthetic question"}, other)
        cfg = self.svc.cfg
        curate.add(cfg, body["request_id"], "L3")  # a curation candidate holds the masked question
        self.svc.store.close_day()
        H.anchor_now(cfg)
        res = redact.redact_person(cfg, self.svc.store, "u0", "erasure (test)", "admin1", "operator", lambda: H.anchor_now(cfg))
        self.assertGreater(res["targets"], 0)
        self.assertTrue(A.logstore.verify(cfg)["ok"])
        texts = [q, body["reply"], body["question"], pending, "合成主張子丑寅卯辰巳午未", "合成引文申酉戌亥天地玄黃"]
        windows = {t[i:i + 8] for t in texts for i in range(len(t) - 7)}
        stores = [p for root in (cfg.state, cfg.handoff, cfg.anchor, cfg.export) if root.exists() for p in root.rglob("*") if p.is_file()]
        self.assertTrue(any(p.parent == cfg.logs for p in stores))
        for p in stores:
            data = p.read_bytes().decode("utf-8", "replace")
            self.assertFalse([w for w in windows if w in data], p.name)
        idx = A.Index()
        idx.load(cfg.logs)  # the web process rebuilds its history index from the log at start
        self.assertFalse([w for w in windows if w in json.dumps(idx.history, ensure_ascii=False)])
        self.assertIn("another user's synthetic", json.dumps(idx.history, ensure_ascii=False))  # others untouched

    def test_5_mixed_schema_1_and_2_log_feeds_every_reader(self):
        from deploy import docgap
        from deploy.tests.test_docgap import req
        day = dt.date(2026, 10, 29)
        for i in range(3):
            self.svc.store.append(req(f"s1-{i}", day, user="u0"))
        self.svc.ask({"question": "M1 CLAIMS", "mode": "think"})
        self.svc.ask({"question": "M1"})
        self.svc.ask({"question": "HTTP500"})
        self.svc.auth.add_user("adm", "pw-adm-correct-horse", "Display Adm", "admin", "L3")
        self.svc.pw["adm"] = "pw-adm-correct-horse"
        adm = self.svc.client("adm")
        self.assertEqual(self.svc.c.get("/history").status_code, 200)
        idx = A.Index()
        idx.load(self.svc.cfg.logs)  # the history index as the web process rebuilds it at start
        self.assertEqual(len(idx.history["u0"]), 6)
        m = adm.get("/api/admin/metrics").json()
        self.assertEqual((m["count"], m["status"]), (6, {"ok": 5, "error": 1}))
        self.svc.store.close_day()
        H.anchor_now(self.svc.cfg)
        self.assertTrue(A.logstore.verify(self.svc.cfg)["ok"])
        self.assertIsInstance(docgap.rd_data(self.svc.cfg, "L3", day), dict)  # docgap.py:86-101 reads hits / mode / route

    def test_5_t48_log_day_closes_at_midnight_and_digests_around_the_clock(self):
        st, state = self.svc.store, {}
        self.assertEqual(A.scheduler_tick(self.svc.cfg, st, dt.datetime(2026, 10, 29, 23, 0, tzinfo=TZ), state, t48=True), ["digest"])
        self.assertEqual(A.scheduler_tick(self.svc.cfg, st, dt.datetime(2026, 10, 30, 0, 5, tzinfo=TZ), state, t48=True),
                         ["digest", "close_day"])
        self.assertTrue((self.svc.cfg.logs / "req-2026-10-29.closed.jsonl").exists())
        self.assertEqual(A.scheduler_tick(self.svc.cfg, st, dt.datetime(2026, 10, 30, 3, 0, tzinfo=TZ), state, t48=True), ["digest"])
        self.assertEqual(A.scheduler_tick(self.svc.cfg, st, dt.datetime(2026, 10, 30, 3, 30, tzinfo=TZ), {}, t48=False), [])


class TestItem8Release(unittest.TestCase):
    def setUp(self):
        from deploy import release
        self.R = release
        self.cfg, self.d = H.tmp_cfg()
        self.data = self.d / "standin-index"
        (self.data / "embeddings").mkdir(parents=True)
        (self.data / "chunks.jsonl").write_text('{"chunk_id": "c1"}\n')
        (self.data / "embeddings" / "vectors.bin").write_bytes(b"\0" * 4096)
        self.model = self.d / "standin-model"
        self.model.mkdir()
        (self.model / "config.json").write_text("{}")
        (self.model / "model.safetensors").write_bytes(bytes(range(256)) * (3 * 4096))  # 3 MiB: "large" below
        self.conf = {"llm_model": "stub/model-int4", "model_name": "stub-model", "models": [{"role": "answer", "id": "stub/model-int4", "revision": "r1",
                                                                  "path": str(self.model)}],
                     "vllm_args": {"--max-model-len": "24576", "--max-num-seqs": "8", "--gpu-memory-utilization": "0.8"},
                     "data": [str(self.data)]}
        self.large = mock.patch.object(release, "LARGE", 2 << 20)
        self.large.start()

    def tearDown(self):
        self.large.stop()
        H.cleanup(self.d)

    def built(self) -> tuple[str, dict]:
        rid = self.R.build(self.cfg, t48_config=self.conf)
        return rid, A.worker.load_release(self.cfg, rid)

    def test_8_manifest_pins(self):
        rid, rel = self.built()
        self.assertEqual((rel["backend"], rel["t48"]["llm_model"], rel["t48"]["queue_depth"], rel["t48"]["budget_s"]),
                         ("t48", "stub/model-int4", 4, {"general": 60, "think": 240}))
        env = rel["t48"]["env"]
        self.assertEqual((env["DEXRAG_MVP"], env["DEXRAG_TWIN"], env["DEXRAG_ROUTE"], env["HF_HUB_OFFLINE"]), ("3", "0", "rule", "1"))
        from deploy.config import ENGINE_ENV_ABSENT
        self.assertTrue(all(k in env and env[k] is None for k in ENGINE_ENV_ABSENT))
        self.assertEqual(rel["vllm_args"]["--max-num-seqs"], "8")
        pins = rel["pins"]
        self.assertEqual(set(pins["data"]), {str(self.data / "chunks.jsonl"), str(self.data / "embeddings" / "vectors.bin")})
        self.assertIn("mvp4_prompts/claims_system.txt", pins["prompts"])
        self.assertIn("llm1_prompts/mvp3/id_system.txt", pins["prompts"])
        self.assertEqual(set(pins["models"][0]["files"]), {"config.json", "model.safetensors"})
        self.assertIn("deploy/requirements-deploy.txt", pins["requirements"])
        self.assertEqual(self.R.verify(self.cfg, rid), {"release_id_ok": True, "access_levels_ok": True, "pins_ok": True, "pin_errors": []})
        self.assertEqual(self.R.build(self.cfg, t48_config=self.conf), rid)  # immutable: the same manifest is the same release

    def test_8_changed_pinned_file_refuses_the_start(self):
        rid, rel = self.built()
        rel = rel | {"git_commit": "c0ffee"}
        self.R.t48_start_check(rel, commit="c0ffee")  # as built: starts
        w = self.model / "model.safetensors"
        b = bytearray(w.read_bytes())
        b[len(b) // 2] ^= 1  # middle byte of a large weight file: only the full check sees it
        w.write_bytes(bytes(b))
        self.R.t48_start_check(rel, commit="c0ffee")
        self.assertFalse(self.R.verify(self.cfg, rid)["pins_ok"])
        b[-1] ^= 1
        w.write_bytes(bytes(b))
        with self.assertRaisesRegex(SystemExit, "pinned file"):
            self.R.t48_start_check(rel, commit="c0ffee")
        b[-1] ^= 1
        b[len(b) // 2] ^= 1
        w.write_bytes(bytes(b))
        self.R.t48_start_check(rel, commit="c0ffee")
        (self.data / "chunks.jsonl").write_text('{"chunk_id": "c2"}\n')  # same size, other content
        with self.assertRaisesRegex(SystemExit, "pinned file"):
            self.R.t48_start_check(rel, commit="c0ffee")
        (self.data / "chunks.jsonl").write_text('{"chunk_id": "c1"}\n')
        (self.data / "embeddings" / "extra.bin").write_bytes(b"x")  # an added file changes what the engine reads
        with self.assertRaisesRegex(SystemExit, "pinned file"):
            self.R.t48_start_check(rel, commit="c0ffee")
        (self.data / "embeddings" / "extra.bin").unlink()
        for commit, now in (("c0ffee+dirty", "c0ffee+dirty"), ("unknown", "unknown"), ("c0ffee", "beef")):
            with self.assertRaisesRegex(SystemExit, "commit|running code"):
                self.R.t48_start_check(rel | {"git_commit": commit}, commit=now)

    def test_8_worker_reports_refused_and_the_web_answers_refused_guard(self):
        rid, rel = self.built()
        (self.data / "chunks.jsonl").write_text('{"chunk_id": "c2"}\n')
        before = os.environ.get("DEXRAG_TWIN")
        with mock.patch.object(self.R, "git_commit", return_value=rel["git_commit"].replace("+dirty", "")):
            rel = rel | {"git_commit": rel["git_commit"].replace("+dirty", "")}
            w = A.worker.Worker("L3", A.worker.build_t48_factory(rel), self.cfg.socket("L3"))
            w.start()
        self.assertEqual(w.state, "refused")
        self.assertIn("pinned file", w.detail)
        self.assertEqual(os.environ.get("DEXRAG_TWIN"), before)  # refused before the engine environment is applied

    def test_8_factory_applies_the_env_pin_and_the_pinned_model_ids(self):
        rid, rel = self.built()
        seen = {}

        class Engine(FakeEngine):
            def __init__(self, **kw):
                seen.update(kw, twin=os.environ.get("DEXRAG_TWIN"), reason=os.environ.get("DEXRAG_REASON"))
                super().__init__()
        fake = type(sys)("demo.server")
        fake.DemoEngine = Engine
        fake.resolve_followup_question = lambda q, state: q
        with mock.patch.dict(os.environ, {"DEXRAG_REASON": "1", "DEMO_MODEL_NAME": "other", "DEMO_LLM_MODEL": "other/id"}), \
                mock.patch.dict(sys.modules, {"demo.server": fake}), mock.patch.object(self.R, "t48_start_check"):
            A.worker.build_t48_factory(rel)()
        self.assertEqual(seen, {"device": "cuda", "llm_model": "stub/model-int4", "model_name": "stub-model",
                                "twin": "0", "reason": None})
        with self.assertRaisesRegex(SystemExit, "model_name"):
            self.R.build(self.cfg, t48_config={k: v for k, v in self.conf.items() if k != "model_name"})

    def test_8_t48_dirty_check_covers_the_engine_paths(self):
        for p in ("mvp4.py", "reason.py", "mvp3_gpu.py", "llm1_host.py", "gpu.py", "mvp_index.py", "demo", "mvp4_prompts",
                  "llm1_prompts", "deploy", "retrieve.py", "embed.py"):
            self.assertIn(p, self.R.T48_CODE)
        self.assertTrue(all((REPO / p).exists() for p in self.R.T48_CODE))


class TestItem10Page(T48Base):
    def test_10_page_served_after_login_with_nonces_and_the_api_call(self):
        anon = TestClient(self.svc.app, base_url="https://testserver")
        r = anon.get("/", follow_redirects=False)
        self.assertEqual((r.status_code, r.headers["location"]), (303, "/login"))
        self.assertEqual(anon.get("/questions").status_code, 401)
        r = self.svc.c.get("/")
        self.assertEqual(r.status_code, 200)
        nonce = re.search(r"script-src 'nonce-([^']+)'", r.headers["content-security-policy"])[1]
        tags = re.findall(r"<(script|style)([^>]*)>", r.text)
        self.assertTrue(tags)
        self.assertTrue(all(f'nonce="{nonce}"' in attrs for _, attrs in tags), tags)
        self.assertNotIn('style="', r.text)  # inline style attributes are blocked by the CSP
        self.assertIn('"/api/ask"', r.text)
        self.assertIn("X-CSRF-Token", r.text)
        self.assertIn("/api/session", r.text)
        q = self.svc.c.get("/questions")
        self.assertEqual((q.status_code, q.json()), (200, json.loads((REPO / "demo" / "questions.json").read_text("utf-8"))))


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
        env = {k: v for k, v in os.environ.items() if T48["env"].get(k, v) is not None}
        env |= {k: v for k, v in T48["env"].items() if v is not None} | {"DEXRAG_DEVICE": "cpu"}  # this machine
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
