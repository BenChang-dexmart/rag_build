"""Deploy-1 33(b)-(d6): chain, anchors, crash-recoverable day closure, redaction. Synthetic records only."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
import unittest

from deploy import logstore
from deploy.config import REPO
from deploy.tests import helpers as H


def req(i: int, user: str = "alice", **kw) -> dict:
    return {"kind": "request", "request_id": f"r{i}", "user": {"username": user, "display_name": f"Name {user}"},
            "question": f"synthetic question {i} by {user}", "question_nfkc": f"synthetic question {i} by {user}",
            "status": "ok", "record_level": "L3"} | kw


import hashlib as _hl  # noqa: E402

from deploy.config import canon as _canon  # noqa: E402

PID = _hl.sha256(_canon({"question": "alice answer-mode question"})).hexdigest()  # a binding-style hash over the question


class LogTest(unittest.TestCase):
    def setUp(self):
        self.cfg, self.d = H.tmp_cfg()
        self.clock = H.Clock()

    def tearDown(self):
        H.cleanup(self.d)

    def fill(self, st, n=10, user="alice", start=0):
        for i in range(start, start + n):
            st.append({"kind": "request_start", "request_id": f"r{i}", "user": {"username": user, "display_name": f"Name {user}"}})
            st.append(req(i, user))

    # 33(c)
    def test_33c_single_byte_edit_detected(self):
        st = H.store(self.cfg, self.clock)
        self.fill(st)
        st.close_day()
        H.anchor_now(self.cfg)
        self.assertTrue(logstore.verify(self.cfg)["ok"])
        p = next(self.cfg.logs.glob("*.closed.jsonl"))
        os.chmod(p, 0o600)
        b = bytearray(p.read_bytes())
        i = b.index(b"synthetic question 3")
        b[i] = ord("S")
        p.write_bytes(bytes(b))
        v = logstore.verify(self.cfg)
        self.assertFalse(v["ok"])
        self.assertTrue(any("content does not match" in e["error"] or "file hash" in e["error"] for e in v["errors"]))

    # 33(d)
    def test_33d_truncated_tail_detected_against_anchor(self):
        st = H.store(self.cfg, self.clock)
        self.fill(st)
        st.digest("hourly")
        H.anchor_now(self.cfg)
        st.close()
        p = self.cfg.logs / "req-2026-10-29.jsonl"
        lines = p.read_bytes().splitlines(keepends=True)
        p.write_bytes(b"".join(lines[:-3]))
        v = logstore.verify(self.cfg)
        self.assertFalse(v["ok"])
        self.assertTrue(any("truncated" in e["error"] for e in v["errors"]))

    def test_33d_fully_recomputed_chain_detected_against_anchor(self):
        st = H.store(self.cfg, self.clock)
        self.fill(st)
        st.digest("hourly")
        H.anchor_now(self.cfg)
        st.close()
        p = self.cfg.logs / "req-2026-10-29.jsonl"
        recs = [json.loads(x) for x in p.read_text().splitlines()]
        recs[2]["question"] = "rewritten"
        prev = recs[0]["prev_sha256"]
        for x in recs:  # the attacker recomputes every hash
            x["prev_sha256"] = prev
            x["sha256"] = logstore.rec_hash(x)
            prev = x["sha256"]
        p.write_bytes(b"".join(logstore.line(x) for x in recs))
        v = logstore.verify(self.cfg)
        self.assertFalse(v["ok"])
        self.assertTrue(any("differs from its anchor" in e["error"] for e in v["errors"]))

    def test_33d_rewrite_inside_unanchored_window_not_detected_documented_limit(self):
        st = H.store(self.cfg, self.clock)
        self.fill(st, 5)
        st.digest("hourly")
        H.anchor_now(self.cfg)
        self.fill(st, 5, start=5)  # after the last anchor
        st.close()
        p = self.cfg.logs / "req-2026-10-29.jsonl"
        recs = [json.loads(x) for x in p.read_text().splitlines()]
        n_anch = 11  # checkpoint + 10 records anchored
        recs[n_anch + 1]["question"] = "rewritten in the unanchored window"
        prev = recs[n_anch]["sha256"]
        for x in recs[n_anch + 1:]:
            x["prev_sha256"] = prev
            x["sha256"] = logstore.rec_hash(x)
            prev = x["sha256"]
        p.write_bytes(b"".join(logstore.line(x) for x in recs))
        v = logstore.verify(self.cfg)
        self.assertTrue(v["ok"], "documented limit: a rewrite before the next anchor is not detectable")
        self.assertEqual(v["unanchored_tail"]["2026-10-29.s1"], 10)

    # 33(b)
    def test_33b_kill9_mid_request_orphan_reported_chain_verifies(self):
        code = (f"import sys; sys.path.insert(0, {str(REPO)!r});\n"
                "from pathlib import Path; import time\n"
                "from deploy.config import Config; from deploy import logstore\n"
                f"cfg = Config(state=Path({str(self.cfg.state)!r}), handoff=Path({str(self.cfg.handoff)!r}), anchor=Path({str(self.cfg.anchor)!r}))\n"
                "from deploy.tests.helpers import Clock\n"
                "st = logstore.LogStore(cfg, clock=Clock())\n"
                "st.append({'kind':'request_start','request_id':'r1','user':{'username':'a','display_name':'A'}})\n"
                "st.append({'kind':'request','request_id':'r1','status':'ok'})\n"
                "st.append({'kind':'request_start','request_id':'r2','user':{'username':'a','display_name':'A'}})\n"
                "print('started', flush=True); time.sleep(60)\n")
        p = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, cwd=str(REPO))
        self.assertEqual(p.stdout.readline().strip(), b"started")
        os.kill(p.pid, signal.SIGKILL)
        p.wait()
        v = logstore.verify(self.cfg)
        self.assertTrue(v["ok"], v["errors"])
        self.assertEqual(v["orphan_request_starts"], ["r2"])
        st = H.store(self.cfg, self.clock)  # the next start continues the chain
        st.append(req(3))
        self.assertTrue(logstore.verify(self.cfg)["ok"])

    # 33(d2)
    def test_33d2_crash_after_each_closure_step_recovered(self):
        for step in logstore.STEPS:
            with self.subTest(step=step):
                cfg, d = H.tmp_cfg()
                try:
                    clock = H.Clock()
                    st = H.store(cfg, clock, hooks={"crash_after": step})
                    self.fill(st, 6)
                    n_before = len(st.records_today())
                    with self.assertRaises(logstore.CrashInjected):
                        st.close_day()
                    st.close()
                    clock.advance(days=1)  # next start (Friday)
                    st2 = H.store(cfg, clock)
                    rec = st2.recovery
                    if step < 5:
                        self.assertTrue(rec and rec[0]["status"] == "recovered", (step, rec))
                    H.anchor_now(cfg)
                    v = logstore.verify(cfg)
                    self.assertTrue(v["ok"], (step, v["errors"]))
                    closed = list(cfg.logs.glob("req-2026-10-29.closed.jsonl"))
                    self.assertEqual(len(closed), 1, step)
                    recs, _ = logstore.read_records(closed[0])
                    self.assertEqual(sum(1 for x in recs if x["kind"] == "request"), 6, "no record lost")
                    self.assertEqual(recs[-1]["kind"], "day_close")
                    self.assertEqual(len(recs), n_before + 1)
                    self.assertEqual(closed[0].stat().st_mode & 0o777, 0o400)
                    anchors = logstore.read_anchors(cfg.anchor / "anchors.jsonl")
                    self.assertTrue(any(a["kind"] == "day_close" and a["sha256"] == recs[-1]["sha256"] for a in anchors))
                finally:
                    H.cleanup(d)

    def test_16_unclosed_day_reported_and_next_file_references_last_anchor(self):
        st = H.store(self.cfg, self.clock)
        self.fill(st, 3)
        st.digest("hourly")
        H.anchor_now(self.cfg)
        st.close()
        p = self.cfg.logs / "req-2026-10-29.jsonl"
        with open(p, "ab") as f:
            f.write(b'{"kind":"request","partial')  # crash mid-write
        self.clock.advance(days=1)
        st2 = H.store(self.cfg, self.clock)
        self.assertEqual(st2.recovery[0]["status"], "unclosed")
        first = logstore.read_records(st2.active)[0][0]
        last_anchor = logstore.read_anchors(self.cfg.anchor / "anchors.jsonl")[-1]["sha256"]
        self.assertEqual(first["prev_sha256"], last_anchor)
        v = logstore.verify(self.cfg)
        self.assertTrue(v["ok"], v["errors"])
        self.assertEqual(len(v["unclosed"]), 1)
        # a person's erasure reaches the unclosed file too; its damaged tail stays byte-identical
        st2.close_day()
        H.anchor_now(self.cfg)
        res = logstore.redact(st2, {"r1"}, ["question", "question_nfkc", "user.display_name"], "t", "a", "o",
                              lambda: H.anchor_now(self.cfg))
        self.assertTrue(any(f["new"].endswith(".r1.unclosed.jsonl") for f in res["files"]), res)
        newp = next(self.cfg.logs.glob("*.r1.unclosed.jsonl"))
        self.assertTrue(newp.read_bytes().endswith(b'{"kind":"request","partial'))
        self.assertNotIn(b"synthetic question 1 by", newp.read_bytes())
        v = logstore.verify(self.cfg)
        self.assertTrue(v["ok"], v["errors"])

    # 33(d3), (d5), (d6)
    def _closed_two_users(self):
        st = H.store(self.cfg, self.clock)
        self.fill(st, 5, "alice")
        self.fill(st, 5, "bob", start=5)
        st.append({"kind": "feedback", "request_id": "r1", "user": {"username": "alice", "display_name": "Name alice"},
                   "rating": "down", "correction_text": "alice correction", "category": "wrong_fact", "ts": "t"})
        st.close_day()
        H.anchor_now(self.cfg)
        return st

    def test_33d3_redaction(self):
        st = self._closed_two_users()
        old = next(self.cfg.logs.glob("req-2026-10-29.closed.jsonl"))
        old_bytes = old.read_bytes().splitlines(keepends=True)
        old_hash = logstore.sha256_file(old)
        ids = {f"r{i}" for i in range(5)}
        res = logstore.redact(st, ids, ["question", "question_nfkc", "user.display_name", "correction_text"], "erasure (test)",
                              "admin1", "operator", lambda: H.anchor_now(self.cfg))
        self.assertEqual(res["targets"], 11)
        v = logstore.verify(self.cfg)
        self.assertTrue(v["ok"], v["errors"])
        self.assertEqual(v["redacted_records"], 11)
        new = next(self.cfg.logs.glob("req-2026-10-29.r1.closed.jsonl"))
        self.assertFalse(old.exists())
        new_lines = new.read_bytes().splitlines(keepends=True)
        for a, b in zip(old_bytes, new_lines):
            ra = json.loads(a)
            if ra.get("request_id") not in ids:
                self.assertEqual(a, b, "other users' records byte-unchanged")
            else:
                rb = json.loads(b)
                for f in ("question", "question_nfkc", "correction_text"):
                    if f in ra:
                        self.assertEqual(rb[f], "[redacted]")
                if "user" in ra:
                    self.assertEqual(rb["user"]["display_name"], "[redacted]")
        anchors = logstore.read_anchors(self.cfg.anchor / "anchors.jsonl")
        red = [a for a in anchors if a["kind"] == "redaction"]
        self.assertEqual(red[-1]["old_file_sha256"], old_hash)
        self.assertEqual(red[-1]["file_sha256"], logstore.sha256_file(new))
        # an unredacted mismatch without a redaction record fails
        os.chmod(new, 0o600)
        recs = [json.loads(x) for x in new_lines]
        recs[14]["question"] = "[redacted]"  # bob's record, not named by any redaction
        new.write_bytes(b"".join(logstore.line(x) for x in recs))
        self.assertFalse(logstore.verify(self.cfg)["ok"])

    def _redact(self, st, ids, fields):
        return logstore.redact(st, ids, fields, "erasure (test)", "admin1", "operator", lambda: H.anchor_now(self.cfg))

    def _by_request(self, name: str) -> dict:
        return {(x.get("request_id"), x["kind"]): x for x in logstore.read_records(self.cfg.logs / name)[0] if x.get("request_id")}

    def test_16_33d3_redaction_repeated_on_the_same_closed_file(self):
        """Item 16: a day file may be redacted again and again (another user, another field, a record twice); the old
        file is checked with the verifier's rule (redaction record + earlier anchor), so it never aborts for an
        already-redacted record."""
        st = self._closed_two_users()
        alice, bob = {f"r{i}" for i in range(5)}, {f"r{i}" for i in range(5, 10)}
        self._redact(st, alice, ["question"])  # 1: alice, question
        self.assertTrue(logstore.verify(self.cfg)["ok"])
        res = self._redact(st, bob, ["user.display_name"])  # 2: another user, another field, on the already-redacted file
        self.assertEqual([f["new"] for f in res["files"]], ["req-2026-10-29.r2.closed.jsonl"])
        v = logstore.verify(self.cfg)
        self.assertTrue(v["ok"], v["errors"])
        recs = self._by_request("req-2026-10-29.r2.closed.jsonl")
        self.assertEqual(recs[("r0", "request")]["question"], "[redacted]")
        self.assertEqual(recs[("r0", "request")]["user"]["display_name"], "Name alice", "alice's other field: not asked yet")
        self.assertEqual(recs[("r5", "request")]["user"]["display_name"], "[redacted]")
        self.assertEqual(recs[("r5", "request")]["question"], "synthetic question 5 by bob")
        res = self._redact(st, alice, ["question_nfkc", "user.display_name"])  # 3: alice again (record redacted twice)
        self.assertEqual([f["new"] for f in res["files"]], ["req-2026-10-29.r3.closed.jsonl"])
        v = logstore.verify(self.cfg)
        self.assertTrue(v["ok"], v["errors"])
        recs = self._by_request("req-2026-10-29.r3.closed.jsonl")
        for k in ("question", "question_nfkc"):
            self.assertEqual(recs[("r0", "request")][k], "[redacted]")
        self.assertEqual(recs[("r0", "request")]["user"]["display_name"], "[redacted]")
        self.assertEqual(recs[("r5", "request")]["user"]["display_name"], "[redacted]", "bob stays redacted")
        self.assertEqual(sorted(p.name for p in self.cfg.logs.glob("req-2026-10-29.*closed.jsonl")),
                         ["req-2026-10-29.r3.closed.jsonl"], "only the newest copy is left")

    def test_16_33d3_tampering_with_an_already_redacted_record_is_caught(self):
        for recompute in (False, True):
            with self.subTest(recompute_content_sha256=recompute):
                cfg, d = H.tmp_cfg()
                self.cfg, self.d0 = cfg, self.d
                try:
                    st = self._closed_two_users()
                    self._redact(st, {"r0"}, ["question"])
                    H.anchor_now(cfg)
                    self.assertTrue(logstore.verify(cfg)["ok"])
                    new = next(cfg.logs.glob("req-2026-10-29.r1.closed.jsonl"))
                    ok_recs = logstore.read_records(new)[0]
                    ctx = logstore.RedactionCtx(logstore.read_anchors(cfg.anchor / "anchors.jsonl"), logstore._all_records(cfg))
                    self.assertTrue(logstore.chain_ok(ok_recs, ctx=ctx), "untouched: accepted through its redaction record")
                    self.assertFalse(logstore.chain_ok(ok_recs), "without a redaction record a redacted record is refused")
                    i = next(k for k, x in enumerate(ok_recs) if x.get("redacted_by") and x.get("kind") == "request")
                    recs = json.loads(json.dumps(ok_recs))
                    recs[i]["question"] = "a forged question"  # an already-redacted record changed
                    if recompute:
                        recs[i]["content_sha256"] = logstore.plain_hash(recs[i])
                    self.assertFalse(logstore.chain_ok(recs, ctx=ctx))
                    os.chmod(new, 0o600)
                    new.write_bytes(b"".join(logstore.line(x) for x in recs))
                    v = logstore.verify(cfg)
                    self.assertFalse(v["ok"])
                    self.assertTrue(any(e.get("seq") == i and "redacted record" in e.get("error", "") for e in v["errors"]), v["errors"])
                    with self.assertRaises(logstore.RedactionAborted):  # a later redaction refuses to build on it
                        logstore.redact(st, {"r5"}, ["question"], "t", "a", "o", lambda: H.anchor_now(cfg))
                    self.assertEqual([p.name for p in cfg.logs.glob("req-2026-10-29.r*.closed.jsonl")],
                                     ["req-2026-10-29.r1.closed.jsonl"])
                finally:
                    H.cleanup(d)

    def test_16_redaction_aborts_on_a_target_record_without_nonce(self):
        """A record written before the nonce existed cannot be redacted with its nonce: abort naming it, never skip."""
        from unittest import mock

        def legacy_write(store, rec):  # the pre-nonce record format
            rec = dict(rec, seq=store.seq, prev_sha256=store.prev)
            rec["sha256"] = logstore.rec_hash(rec)
            os.write(store.fd, logstore.line(rec))
            store.seq, store.prev, store.count = store.seq + 1, rec["sha256"], store.count + 1
            return rec
        st = H.store(self.cfg, self.clock)
        with mock.patch.object(logstore.LogStore, "_write", legacy_write):
            st.append({"kind": "request_start", "request_id": "r0", "user": {"username": "alice", "display_name": "Name alice"}})
            st.append(req(0))
        self.fill(st, 4, "bob", start=1)
        st.close_day()
        H.anchor_now(self.cfg)
        old = next(self.cfg.logs.glob("req-2026-10-29.closed.jsonl"))
        before = old.read_bytes()
        with self.assertRaises(logstore.RedactionAborted) as cm:
            self._redact(st, {"r0"}, ["question"])
        msg = str(cm.exception)
        self.assertIn("seq 2", msg)  # seq 1 is r0's request_start (no question field)
        self.assertIn("no nonce", msg)
        self.assertEqual(old.read_bytes(), before)
        self.assertEqual(list(self.cfg.logs.glob("*.r1.*")), [])
        self.assertTrue(logstore.verify(self.cfg)["ok"])

    def _logs_text(self) -> bytes:
        return b"".join(f.read_bytes() for f in sorted(self.cfg.logs.iterdir()) if f.is_file())

    def _assert_alice_text_gone(self):
        text = self._logs_text()
        for i in range(5):
            self.assertNotIn(f"synthetic question {i} by alice".encode(), text)
        self.assertNotIn(b"Name alice", text)
        self.assertNotIn(b"alice correction", text)

    def test_16_paused_redaction_then_retried_leaves_no_redacted_text(self):
        """Item 16 step 5: a redaction paused before its anchor leaves the older copy; a retry finishes it (deletes it
        only after the newer copy is anchored and verifies) and verify reports it meanwhile."""
        st = self._closed_two_users()
        calls = []

        def pausing():  # the first call (before the plan) anchors; the one at step 5 does not: the anchor timer is late
            calls.append(1)
            if len(calls) == 1:
                H.anchor_now(self.cfg)
        with self.assertRaises(logstore.RedactionAborted) as cm:
            logstore.redact(st, {f"r{i}" for i in range(5)}, ["question", "question_nfkc", "user.display_name",
                            "correction_text"], "t", "a", "o", pausing)
        self.assertIn("paused", str(cm.exception))
        names = sorted(p.name for p in self.cfg.logs.glob("req-2026-10-29.*closed.jsonl"))
        self.assertEqual(names, ["req-2026-10-29.closed.jsonl", "req-2026-10-29.r1.closed.jsonl"])
        v = logstore.verify(self.cfg)
        self.assertFalse(v["ok"])
        self.assertTrue(any("still present" in e.get("error", "") for e in v["errors"]), v["errors"])
        # a retry before the newer file is anchored: fail closed, nothing deleted
        with self.assertRaises(logstore.RedactionAborted) as cm:
            logstore.redact(st, {"r1"}, ["question"], "t", "a", "o", lambda: None)
        self.assertIn("not yet anchored", str(cm.exception))
        self.assertEqual(sorted(p.name for p in self.cfg.logs.glob("req-2026-10-29.*closed.jsonl")), names)
        H.anchor_now(self.cfg)  # the anchor ran late; now retry (any redaction, here the same person again)
        res = self._redact(st, {f"r{i}" for i in range(5)}, ["question", "question_nfkc", "user.display_name", "correction_text"])
        self.assertTrue(res["files"], res)
        self._assert_alice_text_gone()
        v = logstore.verify(self.cfg)
        self.assertTrue(v["ok"], v["errors"])
        self.assertEqual(len(list(self.cfg.logs.glob("req-2026-10-29.*closed.jsonl"))), 1)

    def test_16_handoff_failure_removes_the_new_file_and_a_rerun_finishes(self):
        """Round 4 review: a failed digest handoff must not leave a new file that can never be anchored (it would block
        every later redaction). The new file is removed at once, the old one kept, and a rerun redacts."""
        st = self._closed_two_users()
        real = logstore.write_handoff

        def full_disk(*a, **k):
            raise OSError(28, "No space left on device")
        logstore.write_handoff = full_disk
        try:
            with self.assertRaises(logstore.RedactionAborted) as cm:
                self._redact(st, {f"r{i}" for i in range(5)}, ["question", "question_nfkc", "user.display_name",
                                                                "correction_text"])
        finally:
            logstore.write_handoff = real
        self.assertIn("digest handoff", str(cm.exception))
        self.assertEqual(sorted(p.name for p in self.cfg.logs.glob("req-2026-10-29.*closed.jsonl")),
                         ["req-2026-10-29.closed.jsonl"])
        self.assertTrue(logstore.verify(self.cfg)["ok"])
        res = self._redact(st, {f"r{i}" for i in range(5)}, ["question", "question_nfkc", "user.display_name", "correction_text"])
        self.assertTrue(res["files"], res)
        self._assert_alice_text_gone()
        self.assertTrue(logstore.verify(self.cfg)["ok"])

    def test_16_orphan_without_digest_is_removed_on_the_next_redaction(self):
        """A redaction killed between writing the new file and the handoff (no except runs) leaves an orphan with no
        digest. The next redaction removes the orphan, keeps the old copy and redacts from it."""
        st = self._closed_two_users()
        real = logstore.write_handoff

        def killed(*a, **k):
            raise KeyboardInterrupt  # stands in for a kill; the orphan is then recreated by hand below
        logstore.write_handoff = killed
        try:
            with self.assertRaises(logstore.RedactionAborted):
                self._redact(st, {f"r{i}" for i in range(5)}, ["question", "question_nfkc", "user.display_name",
                                                                "correction_text"])
        finally:
            logstore.write_handoff = real
        old = self.cfg.logs / "req-2026-10-29.closed.jsonl"
        orphan = self.cfg.logs / "req-2026-10-29.r1.closed.jsonl"
        orphan.write_bytes(old.read_bytes())  # what a hard kill leaves: a newer copy and no digest for it
        os.chmod(orphan, 0o400)
        self.assertFalse(logstore.verify(self.cfg)["ok"])
        res = self._redact(st, {f"r{i}" for i in range(5)}, ["question", "question_nfkc", "user.display_name", "correction_text"])
        self.assertTrue(res["files"], res)
        self._assert_alice_text_gone()
        self.assertTrue(logstore.verify(self.cfg)["ok"], logstore.verify(self.cfg)["errors"])
        self.assertEqual(len(list(self.cfg.logs.glob("req-2026-10-29.*closed.jsonl"))), 1)
        self.assertEqual(res["finished_earlier"], ["req-2026-10-29.r1.closed.jsonl"])  # the removed orphan is reported

    def test_16_production_path_anchor_timeout_then_retried(self):
        """deploy.redact.anchor_waiter (the wait_anchor of the CLI) times out at step 5, then the CLI is run again."""
        from deploy import redact
        st = self._closed_two_users()
        with self.assertRaises(logstore.RedactionAborted) as cm:
            redact.redact_person(self.cfg, st, "alice", "erasure (test)", "admin1", "operator",
                                 redact.anchor_waiter(self.cfg, timeout_s=0, poll_s=0))
        self.assertIn("did not run", str(cm.exception))
        self.assertEqual(len(list(self.cfg.logs.glob("req-2026-10-29.*closed.jsonl"))), 2, "older copy kept after the timeout")
        self.assertFalse(logstore.verify(self.cfg)["ok"])
        H.anchor_now(self.cfg)
        inner = redact.anchor_waiter(self.cfg, timeout_s=0, poll_s=0)

        def timer_then_wait():  # the dexrag-anchor timer runs, then the CLI's own waiter sees everything anchored
            H.anchor_now(self.cfg)
            inner()
        res = redact.redact_person(self.cfg, st, "alice", "erasure (test)", "admin1", "operator", timer_then_wait)
        self.assertTrue(res["files"], res)
        self._assert_alice_text_gone()
        v = logstore.verify(self.cfg)
        self.assertTrue(v["ok"], v["errors"])
        self.assertEqual(len(list(self.cfg.logs.glob("req-2026-10-29.*closed.jsonl"))), 1)

    def test_33d3_redacted_record_other_fields_bound_by_its_redaction_record(self):
        st = self._closed_two_users()
        logstore.redact(st, {"r0"}, ["question", "question_nfkc"], "t", "a", "o", lambda: H.anchor_now(self.cfg))
        H.anchor_now(self.cfg)
        self.assertTrue(logstore.verify(self.cfg)["ok"])
        new = next(self.cfg.logs.glob("req-2026-10-29.r1.closed.jsonl"))
        recs = [json.loads(x) for x in new.read_bytes().splitlines()]
        i = next(k for k, x in enumerate(recs) if x.get("redacted_by") and x.get("kind") == "request")
        self.assertNotEqual(recs[i]["sha256"], logstore.rec_hash(recs[i]), "item 16: content no longer matches sha256")
        recs[i]["status"] = "error"  # a non-redacted field changed alongside the redaction
        recs[i]["content_sha256"] = logstore.plain_hash(recs[i])
        os.chmod(new, 0o600)
        new.write_bytes(b"".join(logstore.line(x) for x in recs))
        errs = logstore.verify(self.cfg)["errors"]
        self.assertTrue(any(e.get("seq") == i and "without a matching redaction record" in e["error"] for e in errs), errs)

    def test_33d_closed_file_renamed_unclosed_detected(self):
        st = H.store(self.cfg, self.clock)
        self.fill(st, 3)
        st.close_day()
        H.anchor_now(self.cfg)
        p = next(self.cfg.logs.glob("*.closed.jsonl"))
        p.rename(p.with_name(p.name.replace(".closed.", ".unclosed.")))
        v = logstore.verify(self.cfg)
        self.assertFalse(v["ok"])
        self.assertTrue(any("turned into an unclosed file" in e["error"] for e in v["errors"]), v["errors"])

    def test_33d2_close_day_refuses_existing_target_without_writing(self):
        st = H.store(self.cfg, self.clock)
        self.fill(st, 2)
        p = self.cfg.logs / "req-2026-10-29.jsonl"
        (self.cfg.logs / "req-2026-10-29.closed.jsonl").write_bytes(b"")  # taken: falls back to .s<k>.closed
        (self.cfg.logs / f"req-2026-10-29.{st.segment.split('.')[1]}.closed.jsonl").write_bytes(b"")  # also taken
        before = p.read_bytes()
        with self.assertRaises(RuntimeError):
            st.close_day()
        self.assertEqual(p.read_bytes(), before, "no day_close written when the closed name is taken")

    def test_33d5_redaction_aborts_on_unapproved_field_or_unnamed_record(self):
        for kind in ("unapproved_field", "unnamed_record"):
            with self.subTest(kind=kind):
                cfg, d = H.tmp_cfg()
                self.cfg, self.d0 = cfg, self.d
                try:
                    st = self._closed_two_users()
                    old = next(cfg.logs.glob("req-2026-10-29.closed.jsonl"))
                    before = old.read_bytes()

                    def tamper(lines, idx):
                        if kind == "unapproved_field":
                            i = next(iter(idx))
                            x = json.loads(lines[i])
                            x["status"] = "error"
                            lines[i] = logstore.line(x)
                        else:
                            j = next(i for i in range(len(lines)) if i not in idx and i > 0)
                            x = json.loads(lines[j])
                            x["question"] = "[redacted]"
                            lines[j] = logstore.line(x)
                        return lines
                    with self.assertRaises(logstore.RedactionAborted):
                        logstore.redact(st, {"r0"}, ["question"], "t", "a", "o", lambda: H.anchor_now(cfg), _tamper=tamper)
                    self.assertTrue(old.exists())
                    self.assertEqual(old.read_bytes(), before, "old file kept")
                    self.assertEqual(list(cfg.logs.glob("*.r1.closed.jsonl")), [])
                finally:
                    H.cleanup(d)

    def assert_no_hash_confirms(self, originals: dict, guesses: list[str]) -> None:
        """Decision 16: after erasure, no stored value lets a correct guess be confirmed by hashing: neither a hash of a
        guessed value, nor the guessed original record (all its kept fields + the right guesses) re-hashed."""
        import hashlib
        import re as _re
        from deploy.config import canon
        found = set()
        for root in (self.cfg.state, self.cfg.anchor, self.cfg.handoff, self.cfg.export):
            for f in (root.rglob("*") if root.exists() else []):
                if f.is_file():
                    found |= set(_re.findall(r"[0-9a-f]{64}", f.read_bytes().decode("utf-8", "replace")))
                    found |= set(_re.findall(r"[0-9a-f]{64}", f.name))
        cands = set()
        for g in guesses:
            cands |= {hashlib.sha256(g.encode()).hexdigest(), hashlib.sha256(canon(g)).hexdigest(),
                      hashlib.sha256(canon({"question": g})).hexdigest()}
        for g in self.cfg.logs.glob("*.jsonl"):
            for x in logstore.read_records(g)[0]:
                if x.get("redacted_by") and x.get("request_id") in originals:
                    o = originals[x["request_id"]]
                    guess = {k: v for k, v in x.items() if k not in ("redacted_by", "content_sha256")}
                    for k in ("question", "question_nfkc", "answer", "package_id", "user"):
                        if k in o:
                            guess[k] = o[k]  # every guess right, except the nonce, which went with the text
                    for nonce in ("[redacted]", None):
                        gg = dict(guess)
                        if nonce is None:
                            gg.pop("nonce", None)
                        cands.add(logstore.rec_hash(gg))
        hits = cands & found
        self.assertEqual(hits, set(), "a stored hash confirms a guessed name or question")

    def test_33d6_person_erasure_reaches_every_real_store(self):
        from deploy import redact
        from deploy.auth import audit_append
        from deploy.config import write_private
        st = H.store(self.cfg, self.clock)
        self.fill(st, 3, "alice")
        self.fill(st, 3, "bob", start=3)
        st.append({"kind": "request", "request_id": "ra", "user": {"username": "alice", "display_name": "Name alice"},
                   "question": "alice answer-mode question", "package_id": PID, "answer": "alice answer", "status": "ok"})
        st.append({"kind": "auth", "request_id": "auth-1", "event": "login_ok", "user": {"username": "alice", "display_name": "Name alice"}})
        self.cfg.packages.mkdir(parents=True, exist_ok=True)
        write_private(self.cfg.packages / (PID + ".json"), json.dumps({"answer_view": {"question": "alice answer-mode question"}}).encode())
        self.cfg.curation.mkdir(parents=True, exist_ok=True)
        (self.cfg.curation / "candidates.jsonl").write_text(
            json.dumps({"request_id": "r0", "masked_question": "masked alice", "status": "labelled_human_checked"}) + "\n" +
            json.dumps({"request_id": "r1", "masked_question": "masked alice 2", "status": "masked_unchecked"}) + "\n" +
            json.dumps({"request_id": "r3", "masked_question": "masked bob", "status": "masked_unchecked"}) + "\n")
        audit_append(self.cfg, {"kind": "user_level_change", "target": "alice", "reason": "Name alice moved", "old_level": "L3", "new_level": "L2"})
        audit_append(self.cfg, {"kind": "user_level_change", "target": "bob", "reason": "bob reason", "old_level": "L3", "new_level": "L2"})
        originals = {x["request_id"]: x for g in self.cfg.logs.glob("*.jsonl") for x in logstore.read_records(g)[0]
                     if (x.get("user") or {}).get("username") == "alice"}
        res = redact.redact_person(self.cfg, st, "alice", "erasure (test)", "admin1", "operator", lambda: H.anchor_now(self.cfg))
        self.assertTrue((self.cfg.logs / "req-2026-10-29.s1.r1.closed.jsonl").exists(), "active day closed out of cycle first")
        H.anchor_now(self.cfg)
        self.assert_no_hash_confirms(originals, ["Name alice", "alice answer-mode question", "alice answer", "Name alice moved"]
                                     + [f"synthetic question {i} by alice" for i in range(3)])
        self.assertTrue(logstore.verify(self.cfg)["ok"], logstore.verify(self.cfg)["errors"])
        logs = "".join(p.read_text() for p in self.cfg.logs.glob("*.jsonl"))
        self.assertNotIn("Name alice", logs.replace('"display_name":"[redacted]"', ""))
        self.assertNotIn("alice answer", logs)
        self.assertIn("synthetic question 3 by bob", logs)
        self.assertFalse((self.cfg.packages / (PID + ".json")).exists(), "the binding-hash file name is gone")
        pk = [json.loads(x.read_text()) for x in self.cfg.packages.glob("redacted-*.json")]
        self.assertEqual([x["answer_view"]["question"] for x in pk], ["[redacted]"])
        cands = [json.loads(x) for x in (self.cfg.curation / "candidates.jsonl").read_text().splitlines()]
        self.assertEqual([(c["request_id"], c["masked_question"]) for c in cands], [("r0", "[redacted]"), ("r3", "masked bob")])
        aud, _ = logstore.read_records(self.cfg.state / "audit_tiers.jsonl")
        self.assertEqual([x["reason"] for x in aud], ["[redacted]", "bob reason"])
        self.assertEqual(aud[0]["content_sha256"], logstore.plain_hash(aud[0]))
        self.assertEqual(aud[0]["nonce"], "[redacted]")
        self.assertEqual({s["store"] for s in res["stores"]},
                         {"packages", "curation_candidates", "errata_candidates", "rd_view", "auth_logs", "audit_tiers"})

    def test_33d6_active_day_redaction_closes_day_first_and_reaches_every_store(self):
        st = H.store(self.cfg, self.clock)
        self.fill(st, 3, "alice")
        self.fill(st, 3, "bob", start=3)
        touched = {}

        def other_stores(rid, ids, fields, dry):
            names = ["packages", "curation_candidates", "errata_candidates", "rd_view_examples", "auth_logs", "audit_tiers"]
            if not dry:
                touched.update({n: sorted(ids) for n in names})
            return [{"store": n, "request_ids": sorted(ids), "fields": fields} for n in names]
        res = logstore.redact(st, {"r0", "r1"}, ["question"], "erasure", "admin1", "operator", lambda: H.anchor_now(self.cfg),
                              other_stores=other_stores)
        self.assertTrue((self.cfg.logs / "req-2026-10-29.s1.r1.closed.jsonl").exists(), "active day closed out of cycle first")
        self.assertEqual(set(touched), {"packages", "curation_candidates", "errata_candidates", "rd_view_examples", "auth_logs", "audit_tiers"})
        red = [x for x in st.records_today() if x.get("kind") == "redaction"]
        self.assertEqual(len(red[0]["stores"]), 6)
        H.anchor_now(self.cfg)
        self.assertTrue(logstore.verify(self.cfg)["ok"])


if __name__ == "__main__":
    unittest.main()
