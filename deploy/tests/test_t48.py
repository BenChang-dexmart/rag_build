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
import shutil
from pathlib import Path
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from fastapi.testclient import TestClient

from deploy import app as A
from deploy.config import REPO, T48, TZ
from deploy.tests import helpers as H

ANSWER = {"status": "answer", "reply": "synthetic", "claims": [], "timings": {"total_s": 0.0}, "model": "fake"}
ADDED = {"request_id", "schema_version", "release_id", "question", "ticket_offer"}  # item 3 (+ Cloud-Trial-1 CT-7')
ERROR_KEYS = {"request_id", "schema_version", "release_id", "status", "message"}
FLOW_REASON = "合成控制理由甲子乙丑丙寅丁卯"  # Flow-1: the controller's model-written reason (a text field)


class FakeEngine:
    llm_model = "fake-model"

    def __init__(self, llm_url: str = "http://127.0.0.1:9"):
        self.llm_url, self.calls, self.gate = llm_url, [], threading.Event()

    def retrieve_chunks(self, q: str):
        return ["m1"], ["syn-c1", "syn-c2", "syn-c1"], []

    def ask(self, q: str, mode: str | None = None) -> dict:
        self.calls.append((q, mode))
        reply = self._ask(q)
        if mode is None:  # Flow-1: the single entry (flow.ask) carries the controller's choice
            reply["flow"] = {"next": "diagnosis" if "DIAG" in q else "fact", "reason": FLOW_REASON}
        return reply

    def _ask(self, q: str) -> dict:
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
    t48 = H.HR_OFF  # general / think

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
                 ({"question": "M1", "state": {"last": 1}}, 400, "invalid"),
                 ({"question": "M1", "state": {"pending": "a", "extra": 1}}, 400, "invalid"),
                 ({"question": "M1", "state": {"pending": "長" * 700}}, 400, "invalid"),  # 2.1 KB of UTF-8
                 # merged in the worker: 2 + 1 + 540 > 500 + worker.ASKED_FOR
                 ({"question": "M1", "state": {"pending": "問" * 540}}, 413, "rejected_input")]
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
        states = [None, {}, {"last": "q"}, {"pending": "p", "inferred": False},  # the page's own clarify state (index.html:829)
                  {"pending": "p", "candidates": ["m1", "rms1"], "inferred": True}]  # the engine's (reason.py:1155)
        for st in states:
            c, body, _ = self.svc.ask({"question": "M1", "state": st})
            self.assertEqual(c, 200, st)
            self.assertEqual(body["question"], fake_resolve("M1", st, None))
        self.svc.ask({"question": "M1", "mode": "think"})
        self.svc.ask({"question": "M1", "mode": "general"})
        self.svc.ask({"question": "M1", "mode": "auto"})
        self.assertEqual([m for _, m in self.eng.calls], [None] * 5 + ["think", "general", None])  # Flow-1: absent = auto
        self.assertEqual([r["mode"] for r in self.svc.records()], ["auto"] * 5 + ["think", "general", "auto"])

    def test_3_response_is_the_reply_plus_four_fields_and_the_engine_gets_strip_only(self):
        typed = " 　ＥＣ５５０ 的參數\t"  # full-width: NFKC would fold it; the engine must get it as typed
        c, body, _ = self.svc.ask({"question": typed, "mode": "general"})
        self.assertEqual(c, 200)
        self.assertEqual(self.eng.calls, [(typed.strip(), "general")])
        self.assertEqual({k: v for k, v in body.items() if k not in ADDED}, ANSWER)
        self.assertEqual((body["schema_version"], body["release_id"], body["question"]), (3, "test-release", typed.strip()))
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
    t48 = H.HR_OFF | {"budget_s": {"auto": 0.3, "general": 0.2, "think": 240}}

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
            self.svc.ask({"question": "M1", "mode": "general"})
            self.svc.ask({"question": "M1", "mode": "think"})
        finally:
            A.worker.ask = orig
        self.assertEqual(seen, [10.3, 10.2, 250])  # Flow-1: no mode = auto budget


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
        self.svc = H.T48Service(self.eng, resolve=fake_resolve, t48={"budget_s": {"auto": 0.2}})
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
        self.assertEqual((c["budget_s"], c["env"]["DEXRAG_MVP"], c["env"]["DEXRAG_REASON"]), ({"auto": 240, "general": 3, "think": 240}, "3", "1"))
        for bad in ({"budget_s": {"think": 0}}, {"budget_s": {"think": None}}, {"budget_s": {"auto": 0}}, {"budget_s": {"auto": None}}, {"env": {"DEXRAG_MVP": None}}, {"env": {"DEXRAG_MVP": "1"}}):
            with self.assertRaises(SystemExit, msg=bad):
                t48_conf({"t48": bad})
        with self.assertRaises(SystemExit):
            A.create_app(self.svc.cfg, H.stub_release(self.svc.cfg) | {"backend": "t48", "t48": {"budget_s": {"think": -1}}},
                         store=self.svc.store, auth=self.svc.auth)
        with self.assertRaises(SystemExit):
            A.worker.build_t48_factory({"t48": {"env": {"DEXRAG_MVP": None}}})
        self.svc.close()
        self.svc = H.T48Service(self.eng, resolve=fake_resolve, t48=H.HR_OFF | {"budget_s": {"general": 3}})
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
    t48 = H.HR_OFF  # general / think

    def test_5_schema2_record(self):
        c, body, _ = self.svc.ask({"question": "M1 CLAIMS", "mode": "think", "state": {"pending": "p", "inferred": False}})
        self.assertEqual(c, 200)
        rec = self.svc.records()[-1]
        want = {"schema_version": 3, "flow": None, "mode": "think", "user_level": "L3", "route_kind": "fact", "outcome": "answer",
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
        c, body, _ = self.svc.ask({"question": "M1 DIAG"})  # Flow-1: the single entry's choice is in the body and the record
        self.assertEqual((c, body["flow"]), (200, {"next": "diagnosis", "reason": FLOW_REASON}))
        self.assertEqual((self.svc.records()[-1]["flow"], self.svc.records()[-1]["mode"]), (body["flow"], "auto"))

    def test_5_redaction_leaves_no_8_char_substring_in_any_service_store(self):
        from deploy import curate, redact
        q = "CLAIMS 請問合成型號零壹貳參的額定電流與保護設定為何"
        pending = "合成待問題目肆伍陸柒捌玖拾佰仟"
        c, body, _ = self.svc.ask({"question": q, "state": {"pending": pending, "candidates": ["m1"], "inferred": False}})
        self.assertEqual(c, 200)
        other = self.svc.client("top")
        self.svc.ask({"question": "M1 another user's synthetic question", "mode": "general"}, other)  # no FLOW_REASON
        cfg = self.svc.cfg
        curate.add(cfg, body["request_id"], "L3")  # a curation candidate holds the masked question
        self.svc.store.close_day()
        H.anchor_now(cfg)
        res = redact.redact_person(cfg, self.svc.store, "u0", "erasure (test)", "admin1", "operator", lambda: H.anchor_now(cfg))
        self.assertGreater(res["targets"], 0)
        self.assertTrue(A.logstore.verify(cfg)["ok"])
        self.assertEqual(body["flow"]["reason"], FLOW_REASON)  # no mode: the reply carries flow (Flow-1)
        texts = [q, body["reply"], body["question"], pending, "合成主張子丑寅卯辰巳午未", "合成引文申酉戌亥天地玄黃", FLOW_REASON]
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

    def test_rb4_midnight_close_is_decided_under_the_store_lock(self):
        """A request's append rolls the day over between the scheduler's look at the active segment and its close: the
        scheduler must then close nothing (before the fix it closed the new day's segment and pushed day D to D+1)."""
        st, cfg = self.svc.store, self.svc.cfg
        self.svc.ask({"question": "M1"})  # day 2026-10-29
        self.svc.clock.set(dt.datetime(2026, 10, 30, 0, 1, tzinfo=TZ))
        real, fired = st.lock, []

        class RacingLock:  # the request thread wins the lock first, once
            def __enter__(self):
                if not fired:
                    fired.append(1)
                    st.lock = real
                    try:
                        st.append({"kind": "request", "request_id": "race", "status": "ok"})
                    finally:
                        st.lock = self
                return real.__enter__()

            def __exit__(self, *exc):
                return real.__exit__(*exc)
        st.lock = RacingLock()
        try:
            done = A.scheduler_tick(cfg, st, dt.datetime(2026, 10, 30, 0, 1, tzinfo=TZ), {"hour": 0}, t48=True)
        finally:
            st.lock = real
        self.assertEqual((fired, done), ([1], []))
        self.assertEqual(st.active.name, "req-2026-10-30.jsonl")
        self.assertFalse((cfg.logs / "req-2026-10-30.closed.jsonl").exists())
        self.assertTrue((cfg.logs / "req-2026-10-29.closed.jsonl").exists())

    def test_rb_t48_rate_limits_come_from_the_release(self):
        rel = self.svc.release | {"config": self.svc.release["config"] | {"rate": {"per_min": 1, "per_day": 5}}}
        app = A.create_app(self.svc.cfg, rel, clock=self.svc.clock, store=self.svc.store, auth=self.svc.auth)
        c = TestClient(app, base_url="https://testserver")
        c.headers["x-csrf-token"] = H.login(c, "u0", self.svc.pw["u0"])
        self.assertEqual([c.post("/api/ask", json={"question": "M1"}).status_code for _ in range(2)], [200, 429])
        self.assertEqual(self.svc.ask({"question": "M1"})[0], 200)  # the service built without a release rate uses cfg


def install_step3(src: Path, app: Path) -> subprocess.CompletedProcess:
    """install.sh step 3's own lines (between its source-commit markers) against SRC / APP (Prod-1 step c fix 1)."""
    text = (REPO / "deploy" / "install" / "install.sh").read_text()
    block = text.split("# source-commit begin\n")[1].split("# source-commit end\n")[0]
    die = next(x for x in text.splitlines() if x.startswith("die() "))
    return subprocess.run(["bash", "-c", f'set -euo pipefail\n{die}\nSRC="$1"; APP="$2"\n{block}', "_", str(src), str(app)],
                          capture_output=True, text=True)


class TestItem8Release(unittest.TestCase):
    def setUp(self):
        from deploy import release
        self.R = release
        self.real_code = release.T48_CODE
        self.cfg, self.d = H.tmp_cfg()
        self.data = self.d / "standin-index"
        (self.data / "embeddings").mkdir(parents=True)
        (self.data / "chunks.jsonl").write_text('{"chunk_id": "c1"}\n')
        (self.data / "embeddings" / "vectors.bin").write_bytes(b"\0" * 4096)
        # stand-in snapshots of the three models the engine loads, in a stand-in Hugging Face cache (review fixes 1, 6)
        self.hub = self.d / "hub"
        self.conf = {"llm_model": "Lorbus/Qwen3.6-27B-int4-AutoRound", "model_name": "qwen3.6-27b-int4", "models": [],
                     "vllm_args": {"--max-model-len": "24576", "--max-num-seqs": "8", "--gpu-memory-utilization": "0.8"},
                     "data": [str(self.data)]}
        for role, (repo, rev) in release.engine_models("qwen3.6-27b-int4").items():
            snap = self.hub / ("models--" + repo.replace("/", "--")) / "snapshots" / rev
            snap.mkdir(parents=True)
            (snap / "config.json").write_text("{}")
            self.conf["models"].append({"role": role, "id": repo, "revision": rev, "path": str(snap)})
        self.model = Path(self.conf["models"][0]["path"])  # the answer model
        (self.model / "model.safetensors").write_bytes(bytes(range(256)) * (3 * 4096))  # 3 MiB: "large" below
        # stand-in engine code (review fix 2): the real T48_CODE is checked by test_8_t48_dirty_check_covers_the_engine_paths
        self.code = self.d / "standin-code"
        (self.code / "__pycache__").mkdir(parents=True)
        (self.code / "reason.py").write_text("X = 1\n")
        self.patches = [mock.patch.object(release, "LARGE", 2 << 20), mock.patch.object(release, "T48_CODE", (str(self.code),)),
                        mock.patch.dict(os.environ, {"HF_HUB_CACHE": str(self.hub)})]
        for x in self.patches:
            x.start()

    def tearDown(self):
        for x in self.patches:
            x.stop()
        H.cleanup(self.d)

    def built(self) -> tuple[str, dict]:
        rid = self.R.build(self.cfg, t48_config=self.conf)
        return rid, A.worker.load_release(self.cfg, rid)

    def test_8_manifest_pins(self):
        rid, rel = self.built()
        self.assertEqual((rel["backend"], rel["t48"]["llm_model"], rel["t48"]["queue_depth"], rel["t48"]["budget_s"]),
                         ("t48", "Lorbus/Qwen3.6-27B-int4-AutoRound", 4, {"auto": 240, "general": 60, "think": 240}))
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
        self.assertEqual(sorted(m["role"] for m in pins["models"]), ["answer", "embedding", "reranker"])
        self.assertEqual(set(pins["code"]), {str(self.code / "reason.py")})
        self.assertEqual((env["HF_HUB_CACHE"], env["HF_HOME"]), (str(self.hub), str(self.d)))  # review fix 6
        self.assertEqual(rel["config"]["rate"], {"per_min": self.cfg.rate_per_min, "per_day": self.cfg.rate_per_day})
        self.assertIn("deploy/requirements-deploy.txt", pins["requirements"])
        self.assertEqual(self.R.verify(self.cfg, rid), {"release_id_ok": True, "access_levels_ok": True, "pins_ok": True, "pin_errors": []})
        self.assertEqual(self.R.build(self.cfg, t48_config=self.conf), rid)  # immutable: the same manifest is the same release

    def test_sys1_concurrency_is_pinned_by_the_release_and_reaches_the_worker(self):
        for conf, want in ({}, 1), ({"concurrency": 4}, 4):
            self.conf |= conf
            _, rel = self.built()
            self.assertEqual(rel["t48"]["concurrency"], want)
            made = mock.Mock(side_effect=InterruptedError)  # main() stops where it would open the service
            with mock.patch.object(A.worker, "load_release", return_value=rel), mock.patch.object(A.worker, "Worker", made), \
                    mock.patch.object(A.worker, "forbid_prompt"), mock.patch.object(A.worker.Config, "from_env", return_value=self.cfg), \
                    mock.patch.object(sys, "argv", ["worker"]), self.assertRaises(InterruptedError):
                A.worker.main()
            self.assertEqual(made.call_args.kwargs["concurrency"], want)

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
        self.assertEqual(seen, {"device": "cuda", "llm_model": "Lorbus/Qwen3.6-27B-int4-AutoRound", "model_name": "qwen3.6-27b-int4",
                                "twin": "0", "reason": None})
        with self.assertRaisesRegex(SystemExit, "model_name"):
            self.R.build(self.cfg, t48_config={k: v for k, v in self.conf.items() if k != "model_name"})

    def test_8_t48_dirty_check_covers_the_engine_paths(self):
        for p in ("mvp4.py", "reason.py", "mvp3_gpu.py", "llm1_host.py", "gpu.py", "mvp_index.py", "demo", "mvp4_prompts",
                  "llm1_prompts", "deploy", "retrieve.py", "embed.py"):
            self.assertIn(p, self.real_code)
        self.assertTrue(all((REPO / p).exists() for p in self.real_code))
        self.assertFalse([p for p in self.real_code if p == "eval" or p.startswith("eval/") and not p.endswith(".py")
                          and p != "eval/results/GPU1_freeze.json"])  # counts only, no questions; retrieve reads it at import

    def test_h1_the_code_list_names_the_files_the_hand_off_reads(self):
        self.assertIn("hr.py", self.real_code)
        self.assertIn("hr_registry.json", self.real_code)

    def test_h1_one_changed_bit_in_the_hand_off_files_refuses_the_start(self):
        copies = [self.d / "hr.py", self.d / "hr_registry.json"]
        for p in copies:
            shutil.copy(REPO / p.name, p)
        with mock.patch.object(self.R, "T48_CODE", tuple(str(self.d / x) for x in self.real_code if x.startswith("hr"))):
            rid, rel = self.built()
        rel = rel | {"git_commit": "c0ffee"}
        self.assertEqual(set(rel["pins"]["code"]), {str(p) for p in copies})
        self.R.t48_start_check(rel, commit="c0ffee")
        for p in copies:
            good = p.read_bytes()
            p.write_bytes(good[:-2] + bytes([good[-2] ^ 1]) + good[-1:])
            with self.subTest(p.name), self.assertRaisesRegex(SystemExit, f"pinned file.*{p.name}"):
                self.R.t48_start_check(rel, commit="c0ffee")
            p.write_bytes(good)

    def test_h1_a_registry_that_does_not_fit_keeps_the_worker_out_of_ready(self):
        """hr.load() refuses: the engine is never built, no request is served, /readyz names the cause."""
        rid, rel = self.built()
        built = []
        server = type(sys)("demo.server")
        server.DemoEngine = lambda **kw: built.append(kw) or FakeEngine()
        server.resolve_followup_question, server.followup_handoff = fake_resolve, lambda q, state, engine: None
        server.ask_word = lambda question, turn, state, engine, reply: reply
        hr = type(sys)("hr")

        def start(load, t48=None):
            hr.load = load
            release = rel | {"t48": rel["t48"] | {"env": rel["t48"]["env"] | (t48 or {})}}
            return H.start_worker(self.cfg, "L3", A.worker.build_t48_factory(release))

        def bad():
            raise ValueError("H1 chunks sha256 mismatch")
        with mock.patch.dict(os.environ), mock.patch.dict(sys.modules, {"demo.server": server, "hr": hr}), \
                mock.patch.object(self.R, "t48_start_check"):
            w = start(bad)
            try:
                self.assertEqual(built, [])
                st = A.worker.ask(self.cfg.socket("L3"), {"op": "status"})
                self.assertEqual((st["state"], st["reason"], st["warm"], st["manifest_ok"]), ("refused", "hr_registry", False, False))
                self.assertIn("H1 chunks sha256 mismatch", st["detail"])
                r = A.worker.ask(self.cfg.socket("L3"), {"op": "ask", "request_id": "r", "question": "M1", "user_level": "L3"})
                self.assertEqual((r["status"], r["error_class"], w.served), ("refused_guard", "hr_registry", 0))
                app = TestClient(A.create_app(self.cfg, rel | {"release_id": rid}), base_url="https://testserver")
                ready = app.get("/readyz")
                self.assertEqual((ready.status_code, ready.json()["workers"]["L3"]["reason"]), (503, "hr_registry"))
                self.assertNotIn("sha256", ready.text)  # the cause in full stays on the worker socket and in its log
            finally:
                w.stop()
            for load, env in ((lambda: {}, None), (bad, {"DEXRAG_HR": None})):  # a good registry; the hand-off off
                w = start(load, env)
                try:
                    self.assertEqual((w.state, w.reason), ("ready", None))
                finally:
                    w.stop()
        self.assertEqual(len(built), 2)

    def test_rb1_build_needs_exactly_answer_embedding_and_reranker(self):
        models = self.conf["models"]
        for bad in (models[:2], models + models[:1], [models[0], models[1], models[1] | {"role": "rerank"}]):
            with self.subTest(roles=[m["role"] for m in bad]), self.assertRaisesRegex(SystemExit, "exactly one each"):
                self.R.build(self.cfg, t48_config=self.conf | {"models": bad})

    def test_rb2_changed_or_added_engine_code_refuses_the_start_without_git(self):
        rid, rel = self.built()
        rel = rel | {"git_commit": "c0ffee"}  # a copy without .git: the commit reads the same before and after a change
        (self.code / "__pycache__" / "reason.cpython-314.pyc").write_bytes(b"x")  # compiled files are not pinned
        self.R.t48_start_check(rel, commit="c0ffee")
        (self.code / "reason.py").write_text("X = 2\n")  # same size, other code
        with self.assertRaisesRegex(SystemExit, "pinned file"):
            self.R.t48_start_check(rel, commit="c0ffee")
        (self.code / "reason.py").write_text("X = 1\n")
        (self.code / "graph9.py").write_text("")  # a module added beside the pinned ones
        with self.assertRaisesRegex(SystemExit, "pinned file"):
            self.R.t48_start_check(rel, commit="c0ffee")

    def test_rb3_engine_encode_cache_is_pinned(self):
        cache = self.data / "demo_m3_chunks.pt"
        cache.write_bytes(bytes(range(256)) * (3 * 4096))  # 3 MiB: over LARGE, still hashed fully (PM 2026-11-10)
        rid, rel = self.built()
        rel = rel | {"git_commit": "c0ffee"}
        self.assertIn(str(cache), rel["pins"]["data"])
        self.R.t48_start_check(rel, commit="c0ffee")
        orig = cache.read_bytes()
        b = bytearray(orig)
        b[len(b) // 2] ^= 1  # a middle byte: outside the first / last MiB that a weight file's start check reads
        cache.write_bytes(bytes(b))
        with self.assertRaisesRegex(SystemExit, "pinned file"):
            self.R.t48_start_check(rel, commit="c0ffee")
        w = self.model / "model.safetensors"  # a weight file over LARGE keeps the size + edges start check
        wb = bytearray(w.read_bytes())
        wb[len(wb) // 2] ^= 1
        w.write_bytes(bytes(wb))
        cache.write_bytes(orig)
        self.R.t48_start_check(rel, commit="c0ffee")
        self.assertTrue(self.R.check_pins(rel["pins"], full=True))  # release verify hashes it fully
        with self.assertRaisesRegex(SystemExit, "empty git commit"):
            self.R.t48_start_check(rel | {"git_commit": ""}, commit="")
        b[len(b) // 2] ^= 1
        b[-1] ^= 1
        cache.write_bytes(bytes(b))
        with self.assertRaisesRegex(SystemExit, "pinned file"):
            self.R.t48_start_check(rel, commit="c0ffee")
        cache.unlink()
        rid2, rel2 = self.built()  # built before the engine wrote its cache: a cache that appears later is refused
        cache.write_bytes(bytes(b))
        with self.assertRaisesRegex(SystemExit, "pinned file"):
            self.R.t48_start_check(rel2 | {"git_commit": "c0ffee"}, commit="c0ffee")

    def test_fix1_a_release_built_in_the_installed_copy_of_a_pack_starts(self):
        """Prod-1 step (c) fix 1: the pack (git archive + deploy/.source_commit, no .git) through step 3, then build and
        start check in that copy, the commit read from its .source_commit on both sides."""
        pack, app = self.d / "pack", self.d / "app"
        (pack / "deploy").mkdir(parents=True)
        (pack / "deploy" / ".source_commit").write_text("c1d1241feedc0ffee\n")
        shutil.copytree(pack, app)  # what step 3's rsync leaves (.git excluded)
        for x in ("mvp4_prompts", "llm1_prompts"):  # the prompts the release pins, relative to the copy
            (app / x).symlink_to(REPO / x)
        r = install_step3(pack, app)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((app / "deploy" / ".source_commit").read_text(), "c1d1241feedc0ffee\n")
        with mock.patch.object(self.R, "REPO", app), mock.patch.object(self.R, "DEPLOY", app / "deploy"):
            rid, rel = self.built()
            self.assertEqual(rel["git_commit"], "c1d1241feedc0ffee")
            self.R.t48_start_check(rel)  # commit=None: the running copy's own commit
            (app / "deploy" / ".source_commit").write_text("")  # what the old line left: the start is refused
            with self.assertRaisesRegex(SystemExit, "empty git commit|not the release commit"):
                self.R.t48_start_check(self.R.manifest_t48(self.cfg, self.conf))

    def test_rb6_model_pins_are_the_snapshots_the_engine_loads(self):
        other = self.d / "copy-elsewhere"
        shutil.copytree(self.conf["models"][1]["path"], other)
        bad_path = [m | {"path": str(other)} if m["role"] == "embedding" else m for m in self.conf["models"]]
        bad_rev = [m | {"revision": "0" * 40} if m["role"] == "reranker" else m for m in self.conf["models"]]
        for models, msg in ((bad_path, "not the cache snapshot"), (bad_rev, "not what the engine loads")):
            with self.subTest(msg=msg), self.assertRaisesRegex(SystemExit, msg):
                self.R.build(self.cfg, t48_config=self.conf | {"models": models})
        with self.assertRaisesRegex(SystemExit, "not the answer model"):
            self.R.build(self.cfg, t48_config=self.conf | {"llm_model": "other/model"})
        with mock.patch.dict(os.environ, {"HF_HUB_CACHE": str(self.d / "other-hub")}), \
                self.assertRaisesRegex(SystemExit, "not the cache snapshot"):  # the service's cache is another one
            self.R.build(self.cfg, t48_config=self.conf)


class TestItem10Page(T48Base):
    def test_rb5_page_refetches_the_csrf_token_once_after_a_403(self):
        """Runs the page's ask-service block under node with a stub fetch (review fix 5)."""
        import shutil as sh
        if not sh.which("node"):
            self.skipTest("node is not installed")
        html = (REPO / "demo" / "static" / "index.html").read_text("utf-8")
        block = re.search(r"// ask-service begin.*?// ask-service end", html, re.S)
        self.assertIsNotNone(block, "the page has no ask-service block")
        harness = """
let csrfToken = "old"; const calls = []; const seq = JSON.parse(process.argv[1]);
global.fetch = async function (url, opts) {
  calls.push([url, opts && opts.headers ? opts.headers["X-CSRF-Token"] || null : null]);
  const r = seq.shift();
  return { ok: r[0] < 400, status: r[0], json: async function () { return r[1]; } };
};
""" + block[0] + """
askService({ question: "q" }).then(function (out) {
  console.log(JSON.stringify({ status: out.status, login: out.login, calls: calls, token: csrfToken }));
});
"""
        def run(seq):
            r = subprocess.run(["node", "-e", harness, json.dumps(seq)], capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 0, r.stderr)
            return json.loads(r.stdout)
        csrf, ok, sess = [403, {"error": "csrf"}], [200, {"reply": "r"}], [200, {"csrf": "new"}]
        self.assertEqual(run([csrf, sess, ok]), {"status": 200, "login": False, "token": "new", "calls": [
            ["/api/ask", "old"], ["/api/session", None], ["/api/ask", "new"]]})
        out = run([csrf, sess, csrf])
        self.assertEqual((out["status"], out["login"], len(out["calls"])), (403, True, 3))  # one retry, then /login
        out = run([csrf, [401, {"error": "login"}]])
        self.assertEqual((out["login"], len(out["calls"])), (True, 2))  # the session itself is gone
        out = run([[403, {"status": "refused_level"}]])
        self.assertEqual((out["status"], out["login"], len(out["calls"])), (403, False, 1))  # a refusal is shown, not retried
        self.assertEqual(run([[401, {}]])["login"], True)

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

    def test_flow1_page_has_no_mode_switch_and_sends_no_mode(self):
        """Flow-1 item 7: one entry; the tag reads 已進一步分析 only after a further step (flow.next)."""
        html = (REPO / "demo" / "static" / "index.html").read_text("utf-8")
        for gone in ("mode-switch", "mode-option", "dexmart-demo-mode", "localStorage", "思考", "mode:", "selectedMode"):
            self.assertNotIn(gone, html)
        self.assertIn("正在查閱手冊", html)
        self.assertIn("，已等待 ", html)  # the seconds so far, no promised time (demo 2026-12-21)
        self.assertEqual(html.count("已進一步分析"), 1)
        self.assertIn('next === "selection" || next === "sizing" || next === "diagnosis"', html)

    def test_flow1_worker_auto_is_no_mode_and_absent_stays_general(self):
        eng = FakeEngine()
        pipe = A.worker.T48Pipeline(eng, resolve=fake_resolve)
        for m in ("auto", None, "general", "think"):
            out = pipe.run_request({"question": "M1", "mode": m})
            self.assertEqual(out["reply"]["status"], "answer")
        self.assertEqual([m for _, m in eng.calls], [None, "general", "general", "think"])


HANDOFF = {"status": "abstain", "route": "hr_handoff", "claims": [], "flow": {"next": "handoff"}, "timings": {}, "model": "fake",
           "reply": "這題涉及撥碼與站號，需工程人員確認，不直接提供數值，已轉人工。\n\n合成手冊，第 12–13 頁 合成表\n| 1 | ON |",
           "handoff": {"class": ["dip"], "tables": [{"doc_id": "syn-doc", "title": "合成表", "pages": [12, 13], "section": "1",
                                                     "rows": 1, "text": "| 1 | ON |", "long": False}]}}


class TestH1Release(T48Base):
    """H1 on (DEXRAG_HR=1, the shipped setting): one entry, the flow, whose exit is the hand-off to a person."""

    def test_h1_the_three_switches_are_on_and_a_release_can_turn_them_off(self):
        from deploy.config import t48_conf
        keys = ("DEXRAG_EVCTX", "DEXRAG_HR", "DEXRAG_EVQUOTE")
        self.assertEqual([t48_conf({})["env"].get(k) for k in keys], ["1"] * 3)
        self.assertIsNone(t48_conf({"t48": H.HR_OFF})["env"]["DEXRAG_HR"])

    def test_h1_general_and_think_are_rejected_input_auto_and_absent_reach_the_flow(self):
        for m in ("general", "think"):
            c, body, _ = self.svc.ask({"question": "M1", "mode": m})
            self.assertEqual((c, body["status"], body["message"]), (400, "rejected_input", A.MSG["invalid"]))
            self.assertEqual(set(body), ERROR_KEYS)
            rec = self.svc.records()[-1]
            self.assertEqual((rec["status"], rec["error_class"]), ("rejected_input", "mode"))
        self.assertEqual(self.eng.calls, [])
        for payload in ({"question": "M1"}, {"question": "M1", "mode": None}, {"question": "M1", "mode": "auto"}):
            self.assertEqual(self.svc.ask(payload)[0], 200)
        self.assertEqual(self.eng.calls, [("M1", None)] * 3)

    def test_h1_a_worker_request_without_a_mode_is_auto(self):
        r = A.worker.ask(self.svc.cfg.socket("L3"), {"op": "ask", "request_id": "r", "question": "M1", "user_level": "L3"})
        self.assertEqual((r["status"], self.eng.calls), ("ok", [("M1", None)]))

    def test_h1_handoff_reply_reaches_the_user_whole_and_opens_a_ticket(self):
        with mock.patch.object(self.eng, "ask", lambda q, mode=None: json.loads(json.dumps(HANDOFF))):
            c, body, _ = self.svc.ask({"question": "M1"})
        self.assertEqual((c, {k: v for k, v in body.items() if k not in ADDED}), (200, HANDOFF))
        self.assertEqual(body["ticket_offer"], "engineering")
        self.assertEqual(self.svc.records()[-1]["reply"], HANDOFF["reply"])
        r = self.svc.c.post("/api/tickets", json={"request_id": body["request_id"], "category": body["ticket_offer"]})
        self.assertEqual(r.status_code, 200, r.text)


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
