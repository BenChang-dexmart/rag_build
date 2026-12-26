"""The customer's page in a real browser when something fails (page_browser.js; operator 2026-12-22): what is said, that
the question stays, that it can go on. Needs node, Chrome and an installed playwright-core (PLAYWRIGHT_CORE=<its directory>,
else the npx cache); nothing is downloaded. Skipped without them.

DEXRAG_PAGE=<html>          another page file, to see the tests fail on it
DEXRAG_PAGE_REPLIES=<json>  real replies as [{kind, question, code, body}], not in git (customers' questions)
DEXRAG_PAGE_SHOTS=<dir>     screenshots, desktop and phone width"""
from __future__ import annotations

import functools
import glob
import http.server
import json
import os
import re
import shutil
import socket
import subprocess
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import desk
import retrieve
from deploy import app as A
from deploy.config import REPO
from deploy.tests import helpers as H
from deploy.tests.test_desk_service import ON, DeskEngine
from deploy.tests.test_t48 import fake_resolve

DRIVER = Path(__file__).with_name("page_browser.js")
PAGE = Path(os.environ.get("DEXRAG_PAGE") or REPO / "demo" / "static" / "index.html").resolve()
CORE = os.environ.get("PLAYWRIGHT_CORE") or next(iter(sorted(glob.glob(str(Path.home() / ".npm/_npx/*/node_modules/playwright-core")))), None)
CHROME = shutil.which("google-chrome") or shutil.which("chromium")
REPLIES = os.environ.get("DEXRAG_PAGE_REPLIES")
TAGS = {"rejected_busy": "系統忙碌", "rejected_rate": "提問過於頻繁", "refused_guard": "服務暫停", "error_llm": "暫時無法回答",
        "error_timeout": "回答逾時", "error_internal": "系統錯誤", "WorkerUnavailable": "系統啟動中"}


def errors() -> list[dict]:
    """The service's error bodies as handle_t48 sends them, with the service desk and without it."""
    out = []
    for cls, tag in TAGS.items():
        code = A.T48_HTTP.get(cls, 429 if cls == "rejected_rate" else 503)
        body = {"request_id": "r-" + cls, "status": cls, "message": A.MSG["rate" if cls == "rejected_rate" else cls]}
        out += [{"name": cls, "code": code, "tag": tag, "retry": True, "body": body},
                {"name": "desk " + cls, "code": code, "tag": tag, "retry": True, "body": body | desk.trouble(cls, "問題") | {"ticket_offer": "engineering"}}]
    long = {"request_id": "r", "status": "rejected_input", "message": A.MSG["rejected_input"]}
    return out + [{"name": "too long", "code": 413, "tag": "請重新輸入", "body": long},
                  {"name": "desk too long", "code": 413, "tag": "請重新輸入", "body": long | desk.rejected("chars", "問題", 500)},
                  {"name": "level", "code": 403, "tag": "無使用權限", "body": {"status": "refused_level", "message": A.MSG["level"]}}]


@unittest.skipUnless(shutil.which("node") and CORE and CHROME, "node, Chrome or playwright-core is not installed")
class Browser(unittest.TestCase):
    def drive(self, only: list[str], timeout: int = 170, **spec) -> dict:
        d = H.TMP_BASE / f"page-{os.getpid()}"
        d.mkdir(parents=True, exist_ok=True)
        self.addCleanup(shutil.rmtree, d, True)
        f = d / "spec.json"
        f.write_text(json.dumps({"page": str(PAGE), "core": CORE, "chrome": CHROME, "shots": os.environ.get("DEXRAG_PAGE_SHOTS"), "only": only} | spec))
        r = subprocess.run(["node", str(DRIVER), str(f)], capture_output=True, text=True, timeout=timeout)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        got = {x["name"]: x for x in map(json.loads, r.stdout.splitlines())}
        self.assertEqual(sorted(got), sorted(only))
        for name in only:
            with self.subTest(name):
                self.assertTrue(got[name]["ok"], got[name].get("why"))
        return got


class TestRemarks(unittest.TestCase):
    def test_the_page_knows_every_remark_of_the_corpus(self):
        """The page takes our remarks off a quote (REMARK in index.html): the ones the engine reads as remarks, and no bracket of a manual."""
        found = re.findall(r"const REMARK = /(.+)/g;", PAGE.read_text("utf-8"))
        self.assertEqual(found, [retrieve.NOTE_RX.pattern])
        left = {m for f in (REPO / "corpus_v3" / "src").glob("*.md") for m in re.findall(r"\[[^\[\]]*(?:原印|不一致|疑似|遮擋|待確認|依新版|截圖印)[^\[\]]*\]",
                                                                                   re.sub(found[0], "", f.read_text("utf-8")))}
        self.assertEqual(left, set())


class TestFailures(Browser):
    def test_a_reply_that_cannot_be_shown_is_not_a_connection_error(self):
        self.drive(["broken_replies"])

    def test_each_error_of_the_service_is_named_and_can_be_retried(self):
        self.drive(["service_errors"], errors=errors())

    def test_the_service_cannot_be_reached(self):
        self.drive(["unreachable_and_back", "retry_is_in_sight", "an_earlier_question_retried_after_another", "sent_again_from_the_box", "gateway_page_and_broken_off_reply", "back_but_not_ready", "page_moved_on"])

    def test_session_and_login(self):
        self.drive(["session_unknown_at_load", "token_renewal_while_down", "login_expired_and_reload"])

    def test_conversations(self):
        self.drive(["conversation_taken_off_the_list", "opening_a_conversation"])

    def test_the_button_under_the_reply_to_an_accident(self):
        reply = desk.front_reply("danger", "LC1 的端子腳壓斷了") | desk.not_an_accident("LC1 的端子腳壓斷了", None) | {"request_id": "r1", "ticket_offer": "engineering"}
        self.drive(["an_accident_that_is_none"], accident=reply)

    def test_what_stands_out(self):
        self.drive(["one_filled_button", "wide_table_and_growing_input_on_a_phone", "the_selected_quote_is_bold"])

    def test_the_manual_beside_the_answer(self):
        self.drive(["the_cited_sentence_is_in_sight", "rows_quoted_on_one_line", "our_remarks_are_not_the_manuals_words"])

    def test_what_the_customer_typed_is_not_lost(self):
        self.drive(["a_rating_keeps_the_open_form", "too_long_is_said", "typed_text_stays_when_another_conversation_is_opened"])

    def test_a_low_window(self):
        self.drive(["a_low_window"])

    def test_waiting(self):
        self.drive(["waiting_and_a_dead_connection", "an_answer_that_came_while_another_was_waited_for"])

    def test_the_mail_form(self):
        from deploy import tickets
        d = H.TMP_BASE / f"page-mail-{os.getpid()}"
        d.mkdir(parents=True, exist_ok=True)
        self.addCleanup(shutil.rmtree, d, True)
        (d / "mail.html").write_text(tickets.mail_page(PAGE.read_text("utf-8")), "utf-8")
        self.drive(["mail_form"], page=str(d / "mail.html"))

    def test_a_long_answer_is_waited_for(self):
        got = self.drive(["long_answer"], wait_s=95)
        self.assertGreaterEqual(got["long_answer"]["info"]["waited_s"], 95)

    @unittest.skipUnless(REPLIES, "DEXRAG_PAGE_REPLIES is not set (the real replies are not in git)")
    def test_every_real_reply_is_shown(self):
        got = self.drive(["real_replies"], timeout=400, replies=str(Path(REPLIES).resolve()))
        print("real replies:", got["real_replies"].get("info"))


class Llm(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"data": [{"id": DeskEngine.llm_model}]}).encode())

    def log_message(self, *a):
        pass


class TestWithTheService(Browser):
    """The same page behind the real web process (login, CSP, stored conversations), through a proxy that is cut."""

    def test_a_lost_answer_is_found_and_not_asked_again(self):
        import uvicorn
        llm = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Llm)  # /readyz asks it whether it is there
        threading.Thread(target=llm.serve_forever, daemon=True).start()
        self.addCleanup(llm.server_close)
        self.addCleanup(llm.shutdown)
        engine = DeskEngine(f"http://127.0.0.1:{llm.server_address[1]}")
        read = Path.read_text
        page = functools.partialmethod(lambda p, *a, **k: read(PAGE if p == REPO / "demo" / "static" / "index.html" else p, *a, **k))
        with mock.patch.object(Path, "read_text", page):
            svc = H.T48Service(engine, resolve=fake_resolve, t48=ON)
        self.addCleanup(svc.close)
        log = svc.d / "calls.txt"
        log.touch()
        ask = engine.ask

        def counted(q, mode=None):
            with log.open("a") as f:
                f.write(q + "\n")
            return ask(q, mode)
        engine.ask = counted
        sock = socket.create_server(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(svc.app, log_level="error"))
        th = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        th.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.05)
            self.drive(["lost_first_answer", "lost_answer_by_retry", "reload_while_waiting", "login_gone"],
                       service={"port": sock.getsockname()[1], "user": "u0", "password": svc.pw["u0"], "calls": str(log)})
        finally:
            server.should_exit = True
            th.join(10)


if __name__ == "__main__":
    unittest.main()
