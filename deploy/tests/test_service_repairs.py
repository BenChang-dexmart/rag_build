"""Five repairs of the service (docs/briefs/2026-12-24/fix-service.md, K7 K9 K10 K11 K12): what a customer gets when a file
operation, the disk or the model fails. The web app of test_human_mail (fake engine, no AF_UNIX), synthetic questions."""
from __future__ import annotations

import contextlib
import errno
import io
import json
import os
import re
import unittest
import urllib.error
import urllib.parse
from unittest import mock

import desk
from deploy import config, logstore, mail
from deploy.auth import AuthError
from deploy.tests import helpers as H
from deploy.tests import test_human_mail as M

FULL = OSError(errno.ENOSPC, "synthetic: no space left")
REAL = {n: getattr(os, n) for n in ("open", "write", "fsync", "rename", "chmod")}


class Nth:
    """The n-th of the file operations a store does fails: `how` is an exception, or "part" (a write that takes half)."""

    def __init__(self, n: int, how):
        self.n, self.how, self.count, self.fds = n, how, 0, []

    def __call__(self, name):
        def op(*a, **k):
            self.count += 1
            if self.count == self.n:
                if name == "write" and self.how != FULL:  # half of the line is on the disk
                    REAL["write"](a[0], a[1][:len(a[1]) // 2])
                    if self.how == "part":
                        return len(a[1]) // 2
                if self.how != "part":
                    raise self.how
            out = REAL[name](*a, **k)
            if name == "open":
                self.fds.append(out)
            return out
        return op

    def __enter__(self):
        self.p = [mock.patch.object(os, n, self(n)) for n in REAL]
        for p in self.p:
            p.start()
        return self

    def __exit__(self, *a):
        for p in self.p:
            p.stop()


@contextlib.contextmanager
def full_disk():
    """Every write takes half of what it is given, as at the moment a disk becomes full; nothing raises by itself."""
    with mock.patch.object(os, "write", lambda fd, data: REAL["write"](fd, data[:len(data) // 2])):
        yield


def req(i: int) -> dict:
    return {"kind": "request", "request_id": f"r{i}", "user": {"username": "a", "display_name": "A"}, "status": "ok"}


def kept(cfg) -> list[str]:
    return [x["request_id"] for sg in logstore.segments(cfg.logs) for x in logstore.read_records(sg.path)[0] if x["kind"] == "request"]


class TestDayChange(unittest.TestCase):
    """K9."""

    def each(self, how, run) -> int:
        """run(cfg, clock, fail) with the 1st, 2nd, ... file operation failing, until the day change has no more of them."""
        for n in range(1, 60):
            cfg, d = H.tmp_cfg()
            fail = Nth(n, how)
            try:
                with self.subTest(operation=n, how=str(how)), contextlib.redirect_stdout(io.StringIO()):
                    run(cfg, H.Clock(), fail)
                if fail.count < n:
                    return n - 1
            finally:
                H.cleanup(d)
        self.fail("no end")

    def test_k9_one_failure_at_any_step_and_the_service_goes_on(self):
        def run(cfg, clock, fail):
            st, want = H.store(cfg, clock), ["r1"]
            st.append(req(1))
            clock.advance(days=1)
            with fail:
                try:
                    st.append(req(2))
                    want.append("r2")
                except OSError:  # its own line could not be written: said, and nothing of it is left
                    pass
            self.assertTrue(st.accepting)
            st.append(req(3))
            clock.advance(days=1)
            st.append(req(4))  # the next day change
            want += ["r3", "r4"]
            self.assertEqual(kept(cfg), want)
            closed = {sg.path.name for sg in logstore.segments(cfg.logs) if sg.state == "closed"}
            self.assertEqual([sg.path for sg in logstore.segments(cfg.logs) if sg.state == "open"], [st.active])
            self.assertEqual({h["file"] for h in logstore.read_handoff(cfg.handoff) if h["kind"] == "day_close"}, closed)
            H.anchor_now(cfg)
            self.assertEqual(logstore.verify(cfg)["errors"], [])
            st.close()
            H.store(cfg, clock).close()  # and a restart
            self.assertEqual((kept(cfg), logstore.verify(cfg)["errors"]), (want, []))
        for how in (FULL, "part"):
            self.assertGreater(self.each(how, run), 10)

    def test_k9_a_process_that_dies_at_any_step_loses_no_record(self):
        def run(cfg, clock, fail):
            st, want = H.store(cfg, clock), ["r1"]
            fds = [st.fd]
            st.append(req(1))
            clock.advance(days=1)
            with fail:
                try:
                    st.append(req(2))
                    want.append("r2")
                except logstore.CrashInjected:
                    pass
            for fd in fds + fail.fds:
                with contextlib.suppress(OSError):
                    os.close(fd)
            st = H.store(cfg, clock)
            st.append(req(3))
            st.close()
            got = kept(cfg)
            self.assertEqual([x for x in got if x != "r2"], ["r1", "r3"])
            self.assertLessEqual({"r2"} & set(want), set(got))
            H.anchor_now(cfg)
            self.assertEqual(logstore.verify(cfg)["errors"], [])
        self.assertGreater(self.each(logstore.CrashInjected("died"), run), 10)

    def test_k9_the_failure_is_in_the_service_log(self):
        cfg, d = H.tmp_cfg()
        self.addCleanup(H.cleanup, d)
        clock = H.Clock()
        st = H.store(cfg, clock)
        self.addCleanup(st.close)
        clock.advance(days=1)
        with contextlib.redirect_stdout(io.StringIO()) as out, mock.patch.object(os, "fsync", side_effect=FULL):
            with contextlib.suppress(OSError):
                st.append(req(1))
        self.assertIn("2026-10-29", out.getvalue())
        self.assertIn("OSError", out.getvalue())


class TestFullDisk(unittest.TestCase):
    """K10, the files."""

    def setUp(self):
        self.cfg, d = H.tmp_cfg()
        self.addCleanup(H.cleanup, d)
        self.clock = H.Clock()

    def test_k10_half_a_line_never_reaches_the_records_after_it(self):
        for cut_off in (True, False):  # False: the half line cannot be taken back at once either
            with self.subTest(cut_off=cut_off):
                st = H.store(self.cfg, self.clock)
                n = len(kept(self.cfg))
                st.append(req(1))
                with full_disk(), contextlib.nullcontext() if cut_off else mock.patch.object(os, "ftruncate", side_effect=FULL):
                    self.assertRaises(OSError, st.append, req(2))
                st.append(req(3))
                st.close()
                self.assertEqual((kept(self.cfg)[n:], logstore.verify(self.cfg)["errors"]), (["r1", "r3"], []))
                st = H.store(self.cfg, self.clock)  # a restart goes on in the same file
                self.assertEqual(st.recovery, [])
                st.close()

    def test_k10_the_files_beside_the_log_stay_whole(self):
        p = self.cfg.state / "users.json"
        config.write_private(p, b'{"u0": 1}')
        with full_disk():
            self.assertRaises(OSError, config.write_private, p, b'{"u0": 2, "u1": 3}')
            self.assertRaises(OSError, logstore.write_handoff, self.cfg.handoff, {"kind": "hourly"}, self.clock)
        self.assertEqual((p.read_bytes(), logstore.read_handoff(self.cfg.handoff)), (b'{"u0": 1}', []))
        logstore.write_handoff(self.cfg.handoff, {"kind": "hourly"}, self.clock)
        with full_disk():
            self.assertRaises(OSError, H.anchor_now, self.cfg)
        self.assertEqual(H.anchor_now(self.cfg), 1)
        self.assertEqual(len(logstore.read_anchors(self.cfg.anchor / "anchors.jsonl")), 1)

    def test_k10_an_erasure_stops_at_a_file_with_records_after_a_damaged_line(self):
        st = H.store(self.cfg, self.clock)
        for i in (1, 2, 3, 4):
            st.append(req(i))
        st.close()
        tear(st.active, b'"r2"')
        self.clock.advance(days=1)
        st = H.store(self.cfg, self.clock)
        self.addCleanup(st.close)
        with self.assertRaisesRegex(logstore.RedactionAborted, "damaged line"):
            logstore.redact(st, {"r4"}, ["user.display_name"], "t", "a", "o", lambda: H.anchor_now(self.cfg))


def tear(p, mark: bytes) -> None:
    """The line with `mark` as a full disk left it before this repair: half of it, and the next record on the same line."""
    out = []
    for x in p.read_bytes().splitlines(keepends=True):
        out.append(x[:len(x) // 2] if mark in x else x)
    p.write_bytes(b"".join(out))


class TestCustomer(M.Base):
    def open(self, cid):
        return self.s.c.get(f"/api/conversations/{cid}")

    def questions(self, cid) -> list[str]:
        r = self.open(cid)
        self.assertEqual(r.status_code, 200)
        return [t["question"] for t in r.json()["turns"]]

    def test_k9_questions_after_a_failed_day_change_are_answered(self):
        cid = self.s.ask("BVP 有引用 電壓多少")["conversation_id"]
        self.s.clock.advance(days=1)
        with mock.patch.object(os, "rename", side_effect=FULL), contextlib.redirect_stdout(io.StringIO()):
            self.s.c = self.s.client("u0")  # the first record of the day
            self.assertEqual(self.s.ask("BVP 有引用 電流多少", cid)["desk"], "answer")
        self.assertEqual(self.s.ask("馬達冒煙了", cid)["desk"], "danger")
        self.s.clock.advance(days=1)
        self.s.c = self.s.client("u0")
        self.assertEqual(self.s.ask("BVP 有引用 重量多少", cid)["desk"], "answer")
        self.assertEqual(self.questions(cid), ["BVP 有引用 電壓多少", "BVP 有引用 電流多少", "馬達冒煙了", "BVP 有引用 重量多少"])

    def test_k10_an_accident_on_a_full_disk_and_the_conversation_afterwards(self):
        cid = self.s.ask("BVP 有引用 電壓多少")["conversation_id"]
        with full_disk(), contextlib.redirect_stdout(io.StringIO()) as out:
            for q, lg in (("馬達冒煙了", "zh"), ("馬達冒煙要怎麼處理", "zh"), ("the driver is on fire", "en")):
                body = self.s.ask(q, cid)
                self.assertEqual((body["warning"], body["text"].count(desk.SAFETY[lg])), (desk.SAFETY[lg], 1))
            waits = {"pending": "馬達冒煙了 是哪一型", "candidates": ["DEV"], "inferred": False}
            self.assertIn("warning", self.s.c.post("/api/ask", json={"question": "DEV", "state": waits, "conversation_id": cid}).json())
            r = self.s.c.post("/api/ask", json={"question": "BVP 有引用 電流多少", "conversation_id": cid})
            for bad in (None, [], "x", {"question": 3, "state": 4}, {"question": "\ud800"}):
                self.assertEqual(self.s.c.post("/api/ask", content=json.dumps(bad)).status_code, 503)
        body = r.json()
        self.assertEqual((r.status_code, body["desk"]), (503, "trouble"))
        self.assertNotIn("warning", body)
        self.assertNotIn("request_id", body)  # nothing to rate or to send to a person: the page shows no such button
        self.assertIn("沒有存下來", body["text"])
        for untrue in ("已保留", "寄給真人", "轉人工", "24 V"):
            self.assertNotIn(untrue, body["text"])
        self.assertNotIn("冒煙", out.getvalue())
        self.assertIn("could not be recorded", out.getvalue())
        self.s.ask("BVP 有引用 重量多少", cid)
        want = ["BVP 有引用 電壓多少", "BVP 有引用 重量多少"]
        self.assertEqual(self.questions(cid), want)
        self.s.start()
        self.assertEqual(self.questions(cid), want)

    def test_k10_an_answer_that_could_not_be_recorded_is_not_given(self):
        with mock.patch.object(self.s.store, "append", side_effect=[{}, FULL]), contextlib.redirect_stdout(io.StringIO()):
            body = self.s.ask("BVP 有引用 電壓多少")
        self.assertIn("沒有存下來", body["text"])
        self.assertNotIn("24 V", json.dumps(body, ensure_ascii=False))

    def test_k10_a_log_damaged_before_the_repair_opens(self):
        cid = self.s.ask("第一題 有引用")["conversation_id"]
        self.s.ask("第二題 有引用", cid)
        gone = self.s.records("request_start")[-1]["request_id"]
        self.s.ask("第三題 有引用", cid)
        other = self.s.ask("第四題 有引用")["conversation_id"]
        self.s.store.close()
        tear(self.s.store.active, gone.encode())
        self.s.start()
        self.assertEqual(self.questions(cid)[0], "第一題 有引用")
        self.assertEqual(self.questions(cid)[-1], "第三題 有引用")
        self.assertEqual(self.questions(other), ["第四題 有引用"])
        v = logstore.verify(self.s.cfg)
        self.assertTrue(v["unclosed"] and v["unclosed_damage"])  # the audit still shows the damage

    def test_k7_a_question_cut_at_the_limit_says_so_in_the_preview_and_in_the_mail(self):
        note = "只有前 500 字"
        for q, times in (("BVP " + "很長的說明" * 120, 2), ("馬達冒煙了 " + "很長的說明" * 120, 2), ("BVP 有引用 電壓多少", 0)):
            with self.subTest(q[:8]):
                body = self.s.ask(q)
                data = M.asked(body | {"ticket_offer": "engineering"})
                self.assertEqual(self.send(data).status_code, 200)
                self.assertEqual(self.seen["text"].count(note), times)  # 要處理的問題, 完整對話
                self.assertNotIn(note, self.seen["subject"])
                case = json.loads((self.s.cfg.outbox / f"{body['request_id']}.json").read_text("utf-8"))
                self.assertEqual(mail.render(case)["text"], self.seen["text"])
                self.assertEqual(mail.render(case)["html"].count(note), times)

    def test_k11_a_question_the_model_refuses_can_be_sent_to_a_person(self):
        with mock.patch.object(M.Engine, "ask", side_effect=urllib.error.HTTPError("http://x", 400, "synthetic", {}, None)), \
                contextlib.redirect_stderr(io.StringIO()):
            r = self.s.c.post("/api/ask", json={"question": "BVP 電壓多少"})
        body = r.json()
        self.assertEqual((r.status_code, body["status"], body["desk"], body["ticket_offer"]), (503, "error_llm", "trouble", "engineering"))
        for said in ("系統目前沒辦法產生回答", "您的問題已保留", "寄給真人處理"):
            self.assertIn(said, body["text"])
        self.assertEqual(self.questions(body["conversation_id"]), ["BVP 電壓多少"])
        self.assertEqual(self.send(M.asked(body)).status_code, 200)

    def test_k12_blanks_around_the_account_name(self):
        def login(name, password) -> int:
            self.s.c.cookies.clear()
            pre = re.search(r'name="csrf" value="([^"]+)"', self.s.c.get("/login").text)[1]
            return self.s.c.post("/login", content=urllib.parse.urlencode({"csrf": pre, "username": name, "password": password}),
                                 headers={"content-type": "application/x-www-form-urlencoded"}, follow_redirects=False).status_code
        good = self.s.pw["u0"]
        for name in ("u0", "u0 ", " u0", "\tu0\u3000"):
            self.assertEqual(login(name, good), 303, repr(name))
        self.assertEqual(self.s.records("auth")[-1]["user"]["username"], "u0")
        self.assertEqual(login("u0", good + " "), 401)  # the password is taken as typed
        for _ in range(self.s.cfg.lock_after - 1):
            login("u0 ", "wrong")
        self.assertRaisesRegex(AuthError, "locked", self.s.auth.login, "u0", good)


if __name__ == "__main__":
    unittest.main()
