"""A question handed to a person goes out by mail (deploy/mail.py, deploy/tickets.py; docs/briefs/2026-12-23/2-human-mail.md):
the web app with a fake engine, the sender and a local mail server that delivers nothing. No AF_UNIX: the engine is called in
this process. Synthetic questions, example.com addresses."""
from __future__ import annotations

import concurrent.futures as cf
import contextlib
import datetime as dt
import html
import io
import json
import os
import re
import shutil
import ssl
import stat
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

import desk
from deploy import app as A
from deploy import logstore, mail, ops, redact, tickets, worker
from deploy.auth import Auth
from deploy.config import REPO, T48, TZ, hr_on, t48_conf
from deploy.tests import helpers as H
from deploy.tests.test_t48 import fake_resolve

sys.path.insert(0, str(REPO / "eval" / "sys1"))
import demo_host  # noqa: E402
import fake_smtp  # noqa: E402
import human_demo  # noqa: E402

ON = {"env": {"DEXRAG_DESK": "1", "DEXRAG_HUMAN_MAIL": "1"}}
NAME, ADDRESS, SYMPTOM = "王合成", "customer@example.com", "合成現象子丑寅卯"
ENGINEERS, SALES = "support@example.com", "sales@example.com"
CITED = {"status": "answer", "route": "fact", "model": "fake", "flow": {"next": "finish", "reason": "x"},
         "reply": "合成答案為 24 V。（合成手冊，第 3–4 頁）",
         "claims": [{"text": "合成答案為 24 V。", "doc_id": "syn", "title": "合成手冊", "pages": [3, 4], "quote": "24 V"}]}


class Engine:
    llm_model, llm_url = "fake", "http://127.0.0.1:9"

    def retrieve_chunks(self, q):
        return ["bvp"], ["c1"], []

    def ask(self, q, mode=None):
        if "有引用" in q:
            return json.loads(json.dumps(CITED))
        if "報價" in q:
            return {"status": "answer", "route": "business", "reply": "合成業務", "claims": [], "flow": {"next": "business", "reason": "x"}}
        return {"status": "abstain", "reply": desk.ABSTAIN["zh"], "claims": [], "flow": {"next": "finish", "reason": "x"}, "trace": {"route": ["bvp"]}}


class Site:
    """The web process without its worker's socket; start() again on the same state is a restart."""

    def __init__(self, t48=ON, daily=10, port=9, accounts=(("u0", "staff", "L3"), ("u1", "staff", "L3"), ("adm", "admin", "L4"))):
        self.cfg, self.d = H.tmp_cfg(rate_per_min=10 ** 6, rate_per_day=10 ** 6)
        self.cfg.mail_config = self.d / "mail.json"
        self.conf(port, per_user_daily=daily)
        self.clock = H.Clock()
        self.release = H.stub_release(self.cfg) | {"backend": "t48", "t48": t48}
        self.pipe = worker.T48Pipeline(Engine(), resolve=fake_resolve, hr=hr_on(t48_conf(self.release)))
        self.auth = Auth(self.cfg, clock=lambda: self.clock().timestamp())
        self.pw = H.users(self.auth, accounts)
        self.store = None
        self.start()

    def conf(self, port_, **more) -> dict:
        c = {"host": "127.0.0.1", "port": port_, "security": "none", "sender": "desk@example.com",
             "to": {"engineering": ENGINEERS, "sales": SALES}, "allow": [ENGINEERS, SALES]} | more
        self.cfg.mail_config.write_text(json.dumps({"mail": c}), "utf-8")
        return c

    def start(self) -> None:
        if self.store:
            self.store.close()
        self.store = H.store(self.cfg, self.clock)
        self.app = A.create_app(self.cfg, self.release, clock=self.clock, store=self.store, auth=self.auth)
        self.c = self.client(next(iter(self.pw)))

    def client(self, user):
        c = TestClient(self.app, base_url="https://testserver")
        c.headers["x-csrf-token"] = H.login(c, user, self.pw[user])
        return c

    def ask(self, q, cid=None, client=None) -> dict:
        self.clock.advance(seconds=1)
        return (client or self.c).post("/api/ask", json={"question": q, "conversation_id": cid}).json()

    def records(self, kind=None) -> list[dict]:
        out = [x for sg in logstore.segments(self.cfg.logs) for x in logstore.read_records(sg.path)[0]]
        return [x for x in out if kind is None or x["kind"] == kind]

    def close(self) -> None:
        self.store.close()
        H.cleanup(self.d)


def asked(body, **more) -> dict:
    return {"request_id": body["request_id"], "category": body["ticket_offer"], "contact_name": NAME, "contact_email": ADDRESS,
            "case_details": {"model": "BVP", "alarm": "", "symptom": SYMPTOM, "wiring": ""}} | more


class Base(unittest.TestCase):
    t48 = ON

    def setUp(self):
        if os.name == "nt":  # a redaction there: the log would be written in text mode, and a read-only file cannot be deleted
            real = os.open
            for name, f in (("open", lambda p, flags, *a, **k: real(p, flags | os.O_BINARY, *a, **k)), ("chmod", lambda *a, **k: None)):
                q = mock.patch.object(os, name, f)
                q.start()
                self.addCleanup(q.stop)
        self.box = fake_smtp.Mailbox()
        threading.Thread(target=self.box.serve_forever, daemon=True).start()
        self.addCleanup(self.box.server_close)
        self.addCleanup(self.box.shutdown)
        self.s = Site(self.t48, port=self.box.port)
        self.addCleanup(lambda: self.s.close())
        p = mock.patch.object(A.worker, "ask", lambda sock, req, timeout=0: {"status": "ok"} | self.s.pipe.run_request(req))
        p.start()
        self.addCleanup(p.stop)
        self.now = 1000.0

    def send(self, data, client=None):
        """Preview, then send, as the page does."""
        c = client or self.s.c
        p = c.post("/api/tickets/preview", json=data)
        if p.status_code != 200:
            return p
        self.seen = p.json()
        return c.post("/api/tickets", json=data | {"preview": self.seen["preview"]})

    def step(self, after=0, conf=None):
        self.now += after
        with contextlib.redirect_stdout(io.StringIO()) as out:
            mail.step(conf or mail.load_conf(self.s.cfg.mail_config), None, self.s.cfg.outbox, lambda: self.now)
        self.printed = out.getvalue()
        for private in (ADDRESS, NAME, ENGINEERS, SYMPTOM):
            self.assertNotIn(private, self.printed)

    def state(self, client=None):
        return [x["mail"] for x in (client or self.s.c).get("/api/tickets").json()["items"]]

    def left(self) -> list[str]:
        return sorted(p.name for p in self.s.cfg.outbox.rglob("*") if p.is_file())


class TestFlow(Base):
    def test_1_the_whole_way(self):
        first = self.s.ask("BVP 警報 21 有引用 電壓多少")
        body = self.s.ask("查無 顏色是什麼", first["conversation_id"])
        self.assertEqual((body["desk"], body["ticket_offer"]), ("notfound", "engineering"))
        self.assertIn("寄給真人處理", body["text"])
        rid = body["request_id"]
        draft = self.s.c.get("/api/tickets/draft", params={"request_id": rid}).json()
        self.assertEqual(draft, {"contact_name": "Display U0", "case_details": {"model": "BVP", "alarm": "警報 21"}})
        n = len(self.s.records())
        r = self.send(asked(body, case_details=draft["case_details"] | {"symptom": SYMPTOM}))
        self.assertEqual((r.status_code, r.json()), (200, {"ok": True, "ticket": rid[:8], "mail": "pending"}))
        self.assertEqual([x["kind"] for x in self.s.records()[n:]], ["ticket_created"])  # the preview wrote nothing
        self.assertEqual((self.state(), len(self.box.mails)), (["pending"], 0))
        self.assertIn("待寄出", self.s.c.get("/tickets").text)
        env = os.environ | {"PYTHONUTF8": "1"}
        p = subprocess.Popen([sys.executable, "-m", "deploy.mail", "--config", str(self.s.cfg.mail_config), "--outbox", str(self.s.cfg.outbox)],
                             cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            for _ in range(200):
                if self.state() == ["sent"]:
                    break
                time.sleep(0.1)
        finally:
            p.kill()
            out = p.communicate()[0].decode()
        self.assertEqual(self.state(), ["sent"], out)
        self.assertNotIn("@", out)
        self.assertEqual((len(self.box.mails), self.left()), (1, []))
        got, m = self.box.mails[0], fake_smtp.parsed(self.box.mails[0])
        self.assertEqual((got["from"], got["to"]), ("desk@example.com", [ENGINEERS]))
        self.assertEqual((m["To"], m["Reply-To"], m["Message-ID"]), (ENGINEERS, ADDRESS, f"<case-{rid}@example.com>"))
        self.assertEqual(m["Subject"], f"[案件 {rid[:8]}][技術][BVP] 查無 顏色是什麼")
        text = m.get_body(("plain",)).get_content().replace("\r\n", "\n")
        self.assertEqual((m["Subject"], text, m["Reply-To"]), (self.seen["subject"], self.seen["text"], self.seen["reply_to"]))
        for part in (NAME, ADDRESS, SYMPTOM, "警報 21", "BVP 警報 21 有引用 電壓多少", "合成答案為 24 V。", "合成手冊，第 3–4 頁", "查無 顏色是什麼", "沒有找到這一題的答案"):
            self.assertIn(part, text)
        rich = html.unescape(re.sub(r"<[^>]+>", "", m.get_body(("html",)).get_content()))
        bare = lambda t: re.sub(r"[\s【】]", "", t)  # noqa: E731
        self.assertEqual(bare(rich), bare(text))
        self.assertIn("已寄出", self.s.c.get("/tickets").text)
        turn = self.s.c.get("/api/conversations/" + body["conversation_id"]).json()["turns"][1]
        self.assertEqual((turn["ticket"], turn["mail"]), (rid[:8], "sent"))
        rec, done = self.s.records("ticket_created")[0], self.s.records("ticket_mailed")
        self.assertEqual((rec["contact_name"], rec["contact_email"], rec["case_details"]["symptom"], rec["ticket_note"]), (NAME, ADDRESS, SYMPTOM, None))
        self.assertEqual([(x["request_id"], x["state"], x["attempts"], bool(x["ts"])) for x in done], [(rid, "sent", 1, True)])
        self.assertEqual(self.s.store.seq, len(logstore.read_records(self.s.store.active)[0]))
        self.s.start()
        self.assertEqual(self.state(), ["sent"])
        self.step(9999)
        self.assertEqual(len(self.box.mails), 1)

    def test_sales_and_an_accident(self):
        self.assertEqual(self.send(asked(self.s.ask("報價 多少錢"), case_details={})).status_code, 200)
        self.step()
        body = self.s.ask("馬達冒煙了")
        self.assertEqual(self.send(asked(body)).status_code, 200)
        self.step()
        self.assertEqual([m["to"] for m in self.box.mails], [[SALES], [ENGINEERS]])
        subjects = [str(fake_smtp.parsed(m)["Subject"]) for m in self.box.mails]
        self.assertIn("[業務] 報價", subjects[0])
        self.assertTrue(subjects[1].endswith("[技術][BVP][緊急] 馬達冒煙了"), subjects)

    def test_the_alarm_is_read_by_the_engines_rule(self):
        rx = tickets.alarm_words()
        for q, want in (("DEV 紅燈閃 7 下是什麼", "閃 7 下"), ("EMCY 錯誤碼 4200h", "錯誤碼 4200h"), ("出現 3 號警報", "3 號警報"),
                        ("alarm 21", "alarm 21"), ("站號 3 號怎麼設", None), ("OMS1 多重", None)):
            m = rx.search(q)
            self.assertEqual(m and m[0].strip(), want)

    def test_the_model_is_filled_in_as_the_company_spells_it(self):
        for q, want in (("bvp 查無 重量", "BVP"), ("bvp 跟 BVP 查無", "BVP"), ("oms2c-n015re 查無", "OMS2C-N015RE"), ("Evdr 查無", "EVDR")):
            body = self.s.ask(q)
            self.assertEqual(self.s.c.get("/api/tickets/draft", params={"request_id": body["request_id"]}).json()["case_details"]["model"], want)
        body = self.s.ask("bvp 查無 重量")
        seen = self.s.c.post("/api/tickets/preview", json=asked(body, case_details={"model": "my bvp"})).json()
        self.assertTrue(seen["subject"].endswith("[技術][my bvp] bvp 查無 重量"), seen["subject"])  # typed by hand: as typed

    def test_what_the_mail_shows_is_what_was_previewed(self):
        a = self.s.ask("查無 一")
        old = self.s.c.post("/api/tickets/preview", json=asked(a)).json()["preview"]
        self.s.ask("有引用 後來又問的", a["conversation_id"])
        r = self.s.c.post("/api/tickets", json=asked(a, preview=old))
        self.assertEqual((r.status_code, r.json()["error"]), (409, "changed"))
        self.assertEqual(self.s.c.post("/api/tickets", json=asked(a)).status_code, 409)
        self.assertEqual((self.left(), self.s.records("ticket_created")), ([], []))

    def text_of(self, i=-1) -> str:
        return fake_smtp.parsed(self.box.mails[i]).get_body(("plain",)).get_content().replace("\r\n", "\n")

    def test_63_the_mail_names_the_question_the_system_looked_up(self):
        first = self.s.ask("查無 顏色是什麼")
        self.s.clock.advance(seconds=1)
        body = self.s.c.post("/api/ask", json={"question": "BVP", "conversation_id": first["conversation_id"],
                                               "state": {"pending": "查無 顏色是什麼", "candidates": []}}).json()
        whole = self.s.records("request")[-1]["question_asked"]
        self.assertTrue("BVP" in whole and "顏色是什麼" in whole, whole)
        self.assertEqual(self.send(asked(body, category="engineering")).status_code, 200)
        self.step()
        text = self.text_of()
        self.assertEqual((text, str(fake_smtp.parsed(self.box.mails[0])["Subject"])), (self.seen["text"], self.seen["subject"]))
        self.assertTrue(self.seen["subject"].endswith("[BVP] " + whole), self.seen["subject"])
        self.assertIn("【要處理的問題】\n" + whole + "\n", text)
        self.assertIn("客人 2：BVP\n", text)  # the conversation: as typed

    def test_64_what_the_customer_said_is_wrong_is_in_the_mail(self):
        body = self.s.ask("有引用 電壓多少")
        case = asked(body, category="engineering", source="feedback")
        self.assertNotIn("客人對答案的意見", self.s.c.post("/api/tickets/preview", json=case).json()["text"])
        rate = lambda **k: self.assertEqual(self.s.c.post("/api/feedback", json={"request_id": body["request_id"]} | k).status_code, 200)  # noqa: E731
        rate(rating="down", category="unclear", correction_text="先寫的")
        rate(rating="down", category="wrong_fact", correction_text="實際銘牌寫四十八伏")
        with mock.patch.object(mail, "write_shared", side_effect=OSError):
            self.assertEqual(self.send(case).status_code, 200)
        self.s.clock.advance(seconds=1)
        rate(rating="up")  # after the case was sent: the mail stays as it was previewed
        self.s.start()
        self.step()
        self.assertEqual(self.text_of(), self.seen["text"])
        self.assertIn("【客人對答案的意見】\n評價：沒幫助\n問題類別：內容有誤\n意見：實際銘牌寫四十八伏\n", self.seen["text"])
        self.assertNotIn("先寫的", self.seen["text"])
        self.assertNotIn("客人對答案的意見", self.s.c.post("/api/tickets/preview", json=case).json()["text"])  # now rated helpful

    def test_64_the_names_of_the_feedback_are_those_of_the_page(self):
        page = (REPO / "demo" / "static" / "index.html").read_text("utf-8")
        listed = page.split("const FEEDBACK_CATEGORIES = ")[1].split(";")[0]
        self.assertEqual(mail.FEEDBACK, {k: said["zh"] for k, said in json.loads(listed)})

    def test_14_a_question_shown_with_the_safety_warning_is_urgent(self):
        for q, urgent in (("馬達冒煙要怎麼處理", True), ("查無 顏色是什麼", False)):
            body = self.s.ask(q)
            self.assertEqual("warning" in body, urgent)
            seen = self.s.c.post("/api/tickets/preview", json=asked(body, category="engineering")).json()
            self.assertEqual(("[緊急]" in seen["subject"], "緊急：是" in seen["text"]), (urgent, urgent), q)

    def test_16_the_alarm_of_another_product_is_not_filled_in(self):
        for before, now, want in (("DEV 警報 21 查無", "BVP 查無 額定電壓", ("BVP", "")), ("DEV 警報 21 查無", "查無 怎麼重置", ("DEV", "警報 21")),
                                  ("警報 21 查無", "BVP 查無", ("BVP", "警報 21")), ("DEV 警報 21 查無", "BVP 警報 14 查無", ("BVP", "警報 14")),
                                  ("OMS2C-N015RE 警報 21 查無", "oms2c 查無 額定", ("OMS2C", "警報 21"))):
            body = self.s.ask(now, self.s.ask(before)["conversation_id"])
            got = self.s.c.get("/api/tickets/draft", params={"request_id": body["request_id"]}).json()["case_details"]
            self.assertEqual((got["model"], got["alarm"]), want, (before, now))

    def draft(self, body) -> tuple[str, str]:
        got = self.s.c.get("/api/tickets/draft", params={"request_id": body["request_id"]}).json()["case_details"]
        return got["model"], got["alarm"]

    def marks(self, body, **details) -> tuple[bool, bool]:
        """Urgent in the subject, urgent in the text of the preview."""
        seen = self.s.c.post("/api/tickets/preview", json=asked(body, category="engineering", case_details=details)).json()
        return "[緊急]" in seen["subject"], "緊急：是" in seen["text"]

    def test_a_conversation_with_an_accident_in_it_stays_urgent(self):
        for accident in ("EV 馬達冒煙了，同事的手燙傷了", "BVP 馬達暴衝停不下來怎麼辦"):
            before = self.s.ask("BVP 查無 顏色")
            self.assertEqual(self.marks(before), (False, False))
            first = self.s.ask(accident, before["conversation_id"])
            for later in ("請幫我轉真人", "EV-N045CQE，用 48V 電池"):
                self.assertEqual(self.marks(self.s.ask(later, first["conversation_id"])), (True, True), later)
            self.assertEqual(self.marks(before), (True, True))  # the whole conversation is in its mail, the accident too
            self.assertEqual(self.marks(self.s.ask("請幫我轉真人")), (False, False))  # another conversation

    def test_an_accident_written_in_the_form_is_urgent(self):
        body = self.s.ask("DEV 有引用 額定電流多少")
        for details, urgent in (({"symptom": "驅動器冒煙，同事手被夾住了"}, True), ({"symptom": "馬達停不下來"}, True), ({"alarm": "漏電"}, True),
                                ({"symptom": "過電流，沒有冒煙"}, False), ({"wiring": "漏電斷路器 30 mA"}, False), ({}, False)):
            self.assertEqual(self.marks(body, **details), (urgent, urgent), details)

    def test_an_urgent_case_is_one_in_the_mail_the_file_and_the_engineers_list(self):
        plain, form = self.s.ask("BVP 查無 顏色"), self.s.ask("DEV 有引用 額定電流多少")
        talk = self.s.ask("請幫我轉真人", self.s.ask("馬達冒煙了")["conversation_id"])
        for body, details, urgent in ((form, {"symptom": "驅動器冒煙"}, True), (talk, {}, True), (plain, {}, False)):
            n = len(self.box.mails)
            self.assertEqual(self.send(asked(body, category="engineering", case_details=details)).status_code, 200)
            file = self.s.cfg.outbox / f"{body['request_id']}.json"
            put = json.loads(file.read_text("utf-8"))
            self.assertEqual(put["urgent"], urgent)
            self.s.ask("馬達冒煙了", body["conversation_id"])  # after the case was sent: it stays as it was previewed
            file.unlink()
            self.s.start()  # the file is put back from the log
            self.state()
            self.assertEqual(json.loads(file.read_text("utf-8")), put)
            self.step()
            self.assertEqual((len(self.box.mails), self.text_of(), str(fake_smtp.parsed(self.box.mails[-1])["Subject"])),
                             (n + 1, self.seen["text"], self.seen["subject"]))
        listed = self.s.client("adm").get("/rd/tickets").text
        order = [(m[1], bool(m[2])) for m in re.finditer(r'<div class="ev"><b>(\w{8})</b>( <b>緊急</b>)?', listed)]
        self.assertEqual(order, [(talk["request_id"][:8], True), (form["request_id"][:8], True), (plain["request_id"][:8], False)])

    def test_the_form_takes_nothing_from_what_was_asked_after_it(self):
        first = self.s.ask("EV 查無 一直報警 21")
        body = self.s.ask("請幫我轉真人", first["conversation_id"])
        self.assertEqual(self.draft(body), ("EV", "報警 21"))
        self.s.ask("LC1 查無 吃幾 V 電 警報 14", first["conversation_id"])
        self.assertEqual((self.draft(body), self.draft(first)), (("EV", "報警 21"), ("EV", "報警 21")))

    def test_the_alarm_of_an_answered_question_is_not_that_of_a_new_one(self):
        for before, now, want in (("DEV 有引用 紅燈閃 7 下是什麼問題", "DEV 查無 防水等級 IP 幾", ("DEV", "")),
                                  ("有引用 警報 21 是什麼", "DEV 查無 防水等級", ("DEV", "")),
                                  ("DEV 有引用 紅燈閃 7 下是什麼問題", "請幫我轉真人", ("DEV", "閃 7 下")),
                                  ("DEV 有引用 紅燈閃 7 下是什麼問題", "PWR 燈查無", ("DEV", "閃 7 下")),
                                  ("DEV 有引用 紅燈閃 7 下是什麼問題", "DEV 查無 警報 14", ("DEV", "警報 14"))):
            self.assertEqual(self.draft(self.s.ask(now, self.s.ask(before)["conversation_id"])), want, (before, now))

    def test_the_alarm_of_a_question_the_model_was_asked_for(self):
        with mock.patch.dict(CITED, {"status": "clarify", "reply": desk.CLARIFY["zh"], "claims": [], "flow": None}):
            first = self.s.ask("有引用 報警 21 怎麼辦")
        self.assertEqual(self.s.records("request")[-1]["outcome"], "clarify")
        self.s.clock.advance(seconds=1)
        body = self.s.c.post("/api/ask", json={"question": "DEV", "conversation_id": first["conversation_id"],
                                               "state": {"pending": "有引用 報警 21 怎麼辦", "candidates": []}}).json()
        self.assertEqual(self.draft(body), ("DEV", "報警 21"))
        self.assertEqual(self.draft(self.s.ask("DEV 查無 防水等級", first["conversation_id"])), ("DEV", ""))

    def test_a_lamp_a_terminal_or_a_command_is_not_a_model(self):
        for q, want in (("bvp 的 PWR 燈查無", "BVP"), ("Multi-Drive Lite 的 CMD 查無", ""), ("DEV 的 UVW 三條線查無", "DEV"), ("SVON 沒有亮，BVP 查無", "BVP"),
                        ("EV 按 FWD 查無", "EV"), ("OMS1 的 UART 查無", "OMS1"), ("OMS2 的 CANH 跟 CANL 查無", "OMS2"), ("DEV 的 SPD-OUT 查無", "DEV"),
                        # what the company calls its products, and what is not in its table but has a model's shape
                        ("OMS 查無", "OMS"), ("OMSX 查無", "OMSX"), ("OMJ 查無", "OMJ"), ("PJI 查無", "PJI"), ("PJI78 查無", "PJI78"), ("OMS1E 查無", "OMS1E"),
                        ("EV-N045CQE 查無", "EV-N045CQE")):
            body = self.s.ask(q)
            self.assertEqual(self.draft(body)[0], want, q)
            seen = self.s.c.post("/api/tickets/preview", json=asked(body, category="engineering", case_details={"model": want})).json()
            self.assertIn("[技術]" + (f"[{want}] " if want else " "), seen["subject"])
        with_lamp = self.s.ask("PWR 燈查無", self.s.ask("DEV 查無 警報 21")["conversation_id"])
        self.assertEqual(self.draft(with_lamp), ("DEV", "警報 21"))

    def test_18_a_tab_between_two_numbers_keeps_them_apart(self):
        with mock.patch.dict(CITED, {"reply": "欄1\t欄2\n12\t34（合成手冊，第 3–4 頁）", "claims": [CITED["claims"][0] | {"text": "欄1\t欄2\n12\t34"}]}):
            body = self.s.ask("有引用 表格")
        self.assertEqual(self.send(asked(body, category="engineering")).status_code, 200)
        self.step()
        self.assertEqual(self.text_of(), self.seen["text"])
        self.assertIn("欄1 欄2\n12 34", self.seen["text"])


class TestDelivery(Base):
    def setUp(self):
        super().setUp()
        self.body = self.s.ask("查無 顏色")
        self.assertEqual(self.send(asked(self.body)).status_code, 200)

    def test_2_a_refusal_is_final_and_the_customer_may_send_again(self):
        self.box.plan = [550]
        self.step()
        self.assertEqual((self.state(), self.left()), (["failed"], []))
        self.assertIn("寄送失敗，請稍後再試", self.s.c.get("/tickets").text)
        for _ in range(3):
            self.step(9999)
        self.assertEqual((self.box.connections, self.box.mails), (1, []))
        self.assertEqual(self.send(asked(self.body)).status_code, 200)  # the same case, asked for by the customer
        self.step()
        self.assertEqual((self.state(), len(self.box.mails), len(self.s.records("ticket_mailed"))), (["sent"], 1, 2))
        self.s.start()
        self.assertEqual((self.state(), self.left()), (["sent"], []))

    def test_2_a_timeout_and_a_4xx_are_tried_again(self):
        self.box.plan = ["hang", 451]
        with mock.patch.object(mail, "TIMEOUT_S", 0.3):
            self.step()
        self.assertEqual((self.state(), self.box.connections), (["pending"], 1))
        self.step(30)
        self.assertEqual(self.box.connections, 1)  # one minute first
        self.step(31)
        self.assertEqual((self.state(), self.box.connections), (["pending"], 2))
        self.step(299)
        self.assertEqual(self.box.connections, 2)  # then five
        self.step(2)
        self.assertEqual((self.state(), len(self.box.mails)), (["sent"], 1))
        self.assertEqual(self.s.records("ticket_mailed")[0]["attempts"], 3)

    def test_2_four_attempts_then_failed(self):
        self.box.plan = [451] * 9
        for wait in (0, 61, 301, 901, 9999, 9999):
            self.step(wait)
        self.assertEqual((self.box.connections, self.state(), self.left()), (4, ["failed"], []))

    def test_2_no_server_at_all_is_tried_again(self):
        conf = mail.load_conf(self.s.cfg.mail_config)
        with mock.patch.object(mail.smtplib, "SMTP", side_effect=ConnectionRefusedError(ENGINEERS)):
            self.step(conf=conf)
        self.assertEqual(self.state(), ["pending"])
        self.step(61)
        self.assertEqual(self.state(), ["sent"])

    def test_62_a_refused_login_loses_no_case(self):
        """The account of the installation is refused: no letter is, so none is given up, however long it takes."""
        self.assertEqual(self.send(asked(self.s.ask("查無 第二件"))).status_code, 200)

        class Refusing(fake_smtp.Session):
            def say(self, *lines):
                super().say(*("535 5.7.8 bad credentials for desk@example.com" if x == "235 ok" else x for x in lines))
        f = self.s.d / "secret"
        f.write_text("hunter2")
        conf = self.s.conf(self.box.port, username="desk-login", secret_file=str(f))
        self.box.RequestHandlerClass = Refusing
        for i in range(1, 7):
            self.now += 9999
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertTrue(mail.step(conf, "hunter2", self.s.cfg.outbox, lambda: self.now))  # main() waits before the next pass
            self.assertEqual(self.box.connections, i)  # the others would be refused too: the account is not locked by one try per case
            self.assertIn("SMTPAuthenticationError", out.getvalue())
            for private in ("hunter2", "desk-login", "@", "bad credentials"):
                self.assertNotIn(private, out.getvalue())
        self.assertEqual((self.state(), self.box.mails), (["pending", "pending"], []))
        self.box.RequestHandlerClass = fake_smtp.Session
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(mail.step(conf, "hunter2", self.s.cfg.outbox, lambda: self.now))  # the sender started again: at once
        self.assertEqual((self.state(), len(self.box.mails)), (["sent", "sent"], 2))
        self.assertEqual([x["attempts"] for x in self.s.records("ticket_mailed")], [1, 1])

    def test_60_an_outbox_that_takes_nothing_stops_no_page(self):
        other = self.s.client("u1")
        theirs = self.s.ask("查無 別人的", client=other)
        (self.s.cfg.outbox / f"{self.body['request_id']}.json").unlink()
        with mock.patch.object(mail, "write_shared", side_effect=OSError(28, "No space left on device")), contextlib.redirect_stdout(io.StringIO()) as out:
            for url in ("/api/tickets", "/tickets", "/api/conversations/" + theirs["conversation_id"]):
                self.assertEqual(other.get(url).status_code, 200, url)
            self.assertEqual(self.send(asked(theirs), other).status_code, 200)
            self.s.start()
            self.assertEqual(self.state(), ["pending"])
        self.assertIn(f"case {self.body['request_id'][:8]} not in the outbox (OSError)", out.getvalue())
        self.assertNotIn(ADDRESS, out.getvalue())
        shutil.rmtree(self.s.cfg.outbox)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.state(), ["pending"])
        self.s.start()  # both are put back
        self.step()
        self.assertEqual((self.state(), len(self.box.mails)), (["sent"], 2))

    def test_61_a_server_slow_to_take_the_mail_gets_it_once(self):
        class Slow(fake_smtp.Session):
            def say(self, *lines):
                if lines == ("250 taken",):
                    time.sleep(1)
                super().say(*lines)
        self.box.RequestHandlerClass = Slow
        with mock.patch.object(mail, "TIMEOUT_S", 0.3):
            self.step()
        self.assertEqual((self.state(), len(self.box.mails)), (["sent"], 1))

    def test_61_a_bad_goodbye_changes_nothing_and_is_not_waited_for(self):
        for n, bye in enumerate(("", "421 busy", "554 no", "nonsense")):  # "": none for three seconds
            if n:
                self.assertEqual(self.send(asked(self.s.ask(f"查無 第 {n} 件"))).status_code, 200)

            class Rude(fake_smtp.Session):
                def say(self, *lines):
                    if lines == ("221 bye",):
                        if not bye:
                            time.sleep(3)
                        lines = (bye,)
                    super().say(*lines)
            with self.subTest(bye), mock.patch.object(mail, "TIMEOUT_S", 0.3):
                self.box.RequestHandlerClass = Rude
                at = time.monotonic()
                self.step()
                self.assertLess(time.monotonic() - at, 2)
                self.assertEqual((self.state(), len(self.box.mails)), (["sent"] * (n + 1), n + 1))

    def test_5_the_page_of_the_mails_refuses_a_port_in_use(self):
        """Windows lets two programs listen on one port when both ask for it; the browser then sees the older one."""
        web = fake_smtp.viewer(self.box)
        self.addCleanup(web.server_close)
        with self.assertRaises(OSError):
            fake_smtp.viewer(self.box, web.server_address[1]).server_close()

    def test_19_the_sender_refuses_a_folder_that_is_not_there(self):
        r = subprocess.run([sys.executable, "-m", "deploy.mail", "--config", str(self.s.cfg.mail_config), "--outbox", str(self.s.d / "nowhere")],
                           cwd=REPO, capture_output=True, text=True, timeout=20)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("nowhere", r.stderr)

    def test_19_the_engineers_list_says_whether_the_mail_went_out(self):
        adm = self.s.client("adm")
        self.assertIn("信件待寄出", adm.get("/rd/tickets").text)
        self.box.plan = [550]
        self.step()
        self.assertIn("信件寄送失敗", adm.get("/rd/tickets").text)

    def test_2_a_line_that_drops_after_the_mail_was_taken_is_sent(self):
        self.box.plan = ["cut"]
        self.step()
        self.assertEqual((self.state(), len(self.box.mails)), (["sent"], 1))

    def test_2_the_sender_stops_and_starts_again(self):
        """Cut off in every place: the case is sent, never forgotten, and one Message-ID covers the accepted double."""
        class Stop(BaseException):
            pass
        real = mail.write_shared

        def stop_at(name):
            def f(p, obj):
                if p.name.endswith(name):
                    raise Stop
                real(p, obj)
            return mock.patch.object(mail, "write_shared", f)
        for name, mails in ((".tries", 0), (".json", 1)):
            with stop_at(name), self.assertRaises(Stop):
                self.step(9999)
            self.assertEqual((self.state(), len(self.box.mails)), (["pending"], mails))
        with mock.patch.object(Path, "unlink", side_effect=Stop), self.assertRaises(Stop):
            self.step(9999)
        self.assertEqual(len(self.box.mails), 2)
        self.step(9999)  # an outcome is there: only the waiting file is left to delete
        self.assertEqual((self.state(), len(self.box.mails), self.left()), (["sent"], 2, []))
        self.assertEqual(len({fake_smtp.parsed(m)["Message-ID"] for m in self.box.mails}), 1)

    def test_2_a_sender_that_dies_in_every_attempt_does_not_mail_for_ever(self):
        class Stop(BaseException):
            pass
        with mock.patch.object(mail, "attempt", side_effect=Stop) as tried:
            for _ in range(4):
                with self.assertRaises(Stop):
                    self.step(9999)
            self.step(9999)
            self.assertEqual(tried.call_count, 4)
        self.assertEqual(self.state(), ["failed"])

    def test_2_the_web_process_stops_between_the_record_and_the_file(self):
        self.step()
        body = self.s.ask("有引用 第二題")
        with mock.patch.object(mail, "write_shared", side_effect=OSError):
            self.assertEqual(self.send(asked(body, category="engineering")).status_code, 200)
        self.assertEqual(self.left(), [])
        (self.s.cfg.outbox / "x.json.tmp").write_text("cut off")
        self.s.ask("有引用 後來的問題", body["conversation_id"])
        self.s.start()
        self.assertEqual(self.left(), [body["request_id"] + ".json"])
        self.step()
        self.assertEqual((sorted(self.state()), len(self.box.mails)), (["sent", "sent"], 2))
        text = fake_smtp.parsed(self.box.mails[1]).get_body(("plain",)).get_content().replace("\r\n", "\n")
        self.assertEqual(text, self.seen["text"])  # as it was previewed

    def test_2_an_outcome_written_while_the_web_process_was_down_is_read_at_its_start(self):
        self.s.store.close()
        self.step()
        self.s.store = None
        self.s.start()
        self.assertEqual((len(self.s.records("ticket_mailed")), self.left(), self.state()), (1, [], ["sent"]))

    def test_2_an_unreadable_outcome_never_leads_to_a_second_mail(self):
        self.step()
        (self.s.cfg.outbox / "results" / (self.body["request_id"] + ".json")).write_text("{")
        self.assertEqual((self.state(), self.left()), (["pending"], [f"{self.body['request_id']}.json"]))

    def test_3_one_case_for_two_presses(self):
        self.assertEqual(self.send(asked(self.body)).json(), {"error": "exists", "ticket": self.body["request_id"][:8], "mail": "pending"})
        body = self.s.ask("查無 另一題")
        data = asked(body)
        data["preview"] = self.s.c.post("/api/tickets/preview", json=data).json()["preview"]
        with cf.ThreadPoolExecutor(4) as ex:
            codes = sorted(ex.map(lambda _: self.s.c.post("/api/tickets", json=data).status_code, range(4)))
        self.assertEqual(codes, [200, 409, 409, 409])
        self.step()
        self.step(9999)
        self.assertEqual((len(self.box.mails), len(self.s.records("ticket_created"))), (2, 2))

    def test_3_a_recipient_outside_the_list_gets_nothing(self):
        self.s.conf(self.box.port, allow=[SALES])
        with self.assertRaises(SystemExit) as e:
            mail.load_conf(self.s.cfg.mail_config)
        self.assertNotIn(ENGINEERS, str(e.exception))
        r = subprocess.run([sys.executable, "-m", "deploy.mail", "--config", str(self.s.cfg.mail_config), "--outbox", str(self.s.cfg.outbox)],
                           cwd=REPO, capture_output=True, text=True, timeout=60)
        self.assertNotEqual(r.returncode, 0)
        conf = json.loads(self.s.cfg.mail_config.read_text("utf-8"))["mail"]  # past the start check: looked at again before each mail
        self.step(conf=conf)
        self.assertEqual((self.box.connections, self.state()), (0, ["failed"]))


class TestLimit(Base):
    def test_3_the_daily_limit(self):
        self.s.close()
        self.s = Site(daily=2, port=self.box.port)
        for i in range(2):
            self.assertEqual(self.send(asked(self.s.ask(f"查無 {i}"))).status_code, 200)
        self.s.start()
        r = self.send(asked(self.s.ask("查無 3")))
        self.assertEqual((r.status_code, r.json()["error"]), (429, "daily"))
        self.assertIn("每日上限", r.json()["message"])
        self.assertNotIn("已寄出", r.json()["message"])  # 17: given to the sender is not yet sent
        other = self.s.client("u1")
        self.assertEqual(self.send(asked(self.s.ask("查無", client=other)), other).status_code, 200)
        self.s.clock.set(dt.datetime(2026, 10, 30, 0, 5, tzinfo=TZ))
        self.s.start()  # the sign-in of yesterday is over
        self.assertEqual(self.send(asked(self.s.ask("查無 4"))).status_code, 200)


class TestText(Base):
    BAD = "甲\r\nBcc: x@y.example\u2028\u0000乙"
    TAG = "<script>alert(1)</script>"

    def test_4_nothing_the_customer_writes_becomes_a_header_or_markup(self):
        body = self.s.ask(self.TAG[:8] + "\r\nBcc: x@y.example 查無 " + self.TAG)
        details = {k: self.BAD + self.TAG for k, _ in mail.DETAILS}
        for bad in ("a@example.com\r\nBcc: x@y.example", "a@example.com, x@y.example", "a b@example.com", "a@example", "", None, 5, "甲@example.com",
                    "<a@example.com>", "a@example.com\u2028x"):
            r = self.send(asked(body, contact_email=bad))
            self.assertEqual((r.status_code, r.json().get("error")), (400, "email"), bad)
        r = self.send(asked(body, contact_name=self.BAD + self.TAG, case_details=details))
        self.assertEqual(r.status_code, 200)
        self.step()
        raw, m = self.box.mails[0]["raw"], fake_smtp.parsed(self.box.mails[0])
        self.assertEqual(sorted(m.keys()), sorted(["Subject", "From", "To", "Reply-To", "Date", "Message-ID", "MIME-Version", "Content-Type"]))
        self.assertEqual((self.box.mails[0]["to"], m["Reply-To"]), ([ENGINEERS], ADDRESS))
        self.assertNotRegex(raw.split(b"\r\n\r\n")[0].decode(), r"(?im)^bcc")
        self.assertNotIn("<script", m.get_body(("html",)).get_content().lower())
        self.assertIn("&lt;script&gt;", m.get_body(("html",)).get_content())
        self.assertNotIn("<script>alert", self.s.c.get("/tickets").text)
        shown = fake_smtp.page(self.box.mails)
        self.assertNotIn("<script>alert", shown)

    def test_4_wrong_shapes_are_refused(self):
        body = self.s.ask("查無")
        for more, code in (({"category": "x"}, 400), ({"contact_name": 5}, 400), ({"case_details": []}, 200), ({"case_details": {"x": "1"}}, 400),
                           ({"case_details": {"model": 5}}, 400), ({"contact_name": "長" * 81}, 413), ({"case_details": {"model": "長" * 1001}}, 413)):
            self.assertEqual(self.s.c.post("/api/tickets/preview", json=asked(body, **more)).status_code, code, more)
        self.assertEqual(self.s.c.post("/api/tickets/preview", content=b"{").status_code, 400)

    def test_4_the_page_writes_text_never_markup(self):
        js = (REPO / "demo" / "static" / "human_mail.js").read_text("utf-8")
        self.assertNotRegex(js, r"innerHTML|insertAdjacentHTML|outerHTML|document\.write")


class TestPrivacy(Base):
    def redact(self, rid):
        """One question, as `python -m deploy.redact` does for all of a person's (the web process is stopped then)."""
        store = H.store(self.s.cfg, self.s.clock)
        try:
            return logstore.redact(store, {rid}, redact.FIELDS, "r", "a", "b", lambda: H.anchor_now(self.s.cfg),
                                   other_stores=redact.other_stores_for(self.s.cfg, "u0"))
        finally:
            store.close()

    def test_5_another_account_sees_nothing(self):
        body = self.s.ask("查無 顏色")
        other = self.s.client("u1")
        for who in (other, self.s.client("adm")):
            for r in (who.post("/api/tickets/preview", json=asked(body)), who.post("/api/tickets", json=asked(body)),
                      who.get("/api/tickets/draft", params={"request_id": body["request_id"]})):
                self.assertEqual((r.status_code, r.json()), (404, {"error": "not found"}))
        self.assertEqual(self.send(asked(body)).status_code, 200)
        self.assertEqual((self.state(other), self.state()), ([], ["pending"]))
        self.assertNotIn(body["request_id"][:8], other.get("/tickets").text)

    def test_5_csrf_and_sign_in(self):
        body = self.s.ask("查無 顏色")
        bare = {"x-csrf-token": "wrong"}
        for url in ("/api/tickets/preview", "/api/tickets"):
            self.assertEqual(self.s.c.post(url, json=asked(body), headers=bare).status_code, 403)
        out = TestClient(self.s.app, base_url="https://testserver")
        self.assertEqual(out.get("/api/tickets/draft", params={"request_id": body["request_id"]}).status_code, 401)
        self.assertEqual(out.post("/api/tickets/preview", json=asked(body)).status_code, 401)

    def test_5_the_contact_never_reaches_the_reports_or_the_engineers_list(self):
        self.send(asked(self.s.ask("查無 顏色")))
        self.assertNotIn(ADDRESS, self.s.client("adm").get("/admin").text)
        self.assertNotIn("contact_email", (REPO / "deploy" / "ops.py").read_text("utf-8") + (REPO / "deploy" / "docgap.py").read_text("utf-8"))

    def test_5_a_redacted_question_leaves_nothing_behind_and_is_never_sent(self):
        secret = "查無 要遮蔽的合成問題"
        a = self.s.ask(secret)
        b = self.s.ask("查無 同一對話的另一題", a["conversation_id"])
        self.assertEqual(self.send(asked(a, contact_name="甲合成", contact_email="gone@example.com")).status_code, 200)
        self.assertEqual(self.send(asked(b)).status_code, 200)
        (self.s.cfg.outbox / f"{a['request_id']}.json.tmp").write_text(secret, "utf-8")
        self.s.store.close()
        self.redact(a["request_id"])
        kept = "".join(p.read_text("utf-8") for p in self.s.d.rglob("*") if p.is_file() and p.suffix in (".json", ".jsonl", ".tmp", ".tries"))
        for private in (secret, "甲合成", "gone@example.com"):
            self.assertNotIn(private, kept)
        self.assertEqual(self.left(), [b["request_id"] + ".json"])
        self.s.store = None
        self.s.start()
        self.step()
        self.assertEqual(self.left()[0], b["request_id"] + ".json")
        self.assertEqual((sorted(self.state(), key=str), len(self.box.mails)), ([None, "sent"], 1))
        self.assertNotIn(secret, fake_smtp.parsed(self.box.mails[0]).as_string())
        self.assertEqual(self.left(), [])
        self.s.store.close()
        self.redact(b["request_id"])  # one that was sent
        kept = "".join(p.read_text("utf-8") for p in self.s.cfg.logs.glob("*"))
        for private in (NAME, ADDRESS, SYMPTOM):
            self.assertNotIn(private, kept)


class TestConfig(Base):
    def load(self, **more):
        self.s.conf(25, **more)
        return mail.load_conf(self.s.cfg.mail_config)

    def test_a_configuration_that_could_do_harm_is_refused(self):
        self.assertEqual(self.load()["per_user_daily"], 10)
        for bad in ({"host": "smtp.example.com"}, {"host": "localhost"}, {"security": "plain"}, {"port": "25"}, {"sender": "x"}, {"to": {"sales": SALES}},
                    {"username": "u"}, {"secret_file": "f"}, {"per_user_daily": 0}, {"allow": "support@example.com"}):
            with self.assertRaises(SystemExit, msg=str(bad)):
                self.load(**bad)
        self.assertEqual(self.load(host="smtp.example.com", security="starttls")["security"], "starttls")

    @unittest.skipIf(os.name == "nt", "file modes")
    def test_the_secret_is_for_its_owner_only(self):
        f = self.s.d / "secret"
        f.write_text("pw\n")
        conf = self.load(username="u", secret_file=str(f))
        for mode, ok in ((0o600, True), (0o400, True), (0o640, False), (0o604, False)):
            f.chmod(mode)
            if ok:
                self.assertEqual(mail.secret(conf), "pw")
            else:
                self.assertRaises(SystemExit, mail.secret, conf)

    @unittest.skipIf(os.name == "nt", "file modes")
    def test_the_files_are_shared_with_the_group_only(self):
        self.send(asked(self.s.ask("查無")))
        p = next(self.s.cfg.outbox.glob("*.json"))
        self.assertEqual(stat.S_IMODE(p.stat().st_mode), 0o640)

    def test_the_web_process_refuses_to_start_without_a_configuration_or_the_desk(self):
        self.s.cfg.mail_config.unlink()
        self.assertRaises(SystemExit, self.s.start)
        self.assertRaises(SystemExit, t48_conf, {"t48": {"env": {"DEXRAG_HUMAN_MAIL": "1"}}})

    def test_starttls_and_a_password(self):
        try:
            crt = ops.tls(self.s.cfg, "localhost", "127.0.0.1")
        except (OSError, subprocess.CalledProcessError) as e:
            self.skipTest(f"no openssl ({type(e).__name__})")
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(crt["cert"], crt["key"])
        self.box.tls = ctx
        f = self.s.d / "secret"
        f.write_text("pw")
        f.chmod(0o600)
        self.send(asked(self.s.ask("查無")))
        conf = self.load(security="starttls", username="u", secret_file=str(f)) | {"port": self.box.port}
        case = json.loads(next(self.s.cfg.outbox.glob("*.json")).read_text("utf-8"))
        with self.assertRaises(ssl.SSLCertVerificationError):  # a server that cannot prove its name gets nothing
            mail.send(mail.message(case, conf), conf, "pw")
        self.assertEqual((self.box.logins, self.box.mails), ([], []))
        trusted = ssl.create_default_context(cafile=crt["ca"])
        with mock.patch.object(mail.ssl, "create_default_context", lambda: trusted):
            mail.send(mail.message(case, conf), conf, mail.secret(conf))
        self.assertEqual((len(self.box.logins), len(self.box.mails)), (1, 1))


class TestImports(unittest.TestCase):
    def test_the_web_process_with_the_switch_on_loads_no_engine_and_opens_no_index(self):
        """As test_t48 test_2_web_process_on_t48_imports_no_engine_or_torch, with a question and its draft."""
        code = """import json, re, sys
opened = []
sys.addaudithook(lambda name, args: opened.append(str(args[0]).replace(chr(92), "/")) if name == "open" else None)
from unittest import mock
from fastapi.testclient import TestClient
from deploy import app
from deploy.auth import Auth
from deploy.tests import helpers as H
cfg, d = H.tmp_cfg()
cfg.mail_config = d / "mail.json"
cfg.mail_config.write_text(json.dumps({"mail": {"host": "127.0.0.1", "port": 9, "security": "none", "sender": "a@example.com",
                                                "to": {"engineering": "a@example.com", "sales": "a@example.com"}, "allow": ["a@example.com"]}}))
auth = Auth(cfg)
pw = H.users(auth, (("u0", "staff", "L3"),))
reply = {"status": "abstain", "reply": "x", "claims": [], "flow": None}
app.worker.ask = lambda s, req, timeout=0: {"status": "ok", "question": req.get("question"), "reply": reply}
c = TestClient(app.create_app(cfg, H.stub_release(cfg) | {"backend": "t48", "t48": {"env": {"DEXRAG_DESK": "1", "DEXRAG_HUMAN_MAIL": "1"}}}, auth=auth),
               base_url="https://testserver")
c.headers["x-csrf-token"] = H.login(c, "u0", pw["u0"])
rid = c.post("/api/ask", json={"question": "bvp 警報 21"}).json()["request_id"]
got = c.get("/api/tickets/draft", params={"request_id": rid}).json()["case_details"]
engine = ("torch", "openvino", "transformers", "sentence_transformers", "demo.server", "reason", "mvp4", "mvp3_gpu", "llm1_host", "deploy.search", "graph1", "lookup_v3")
print(json.dumps([got, sorted(m for m in engine if m in sys.modules), sorted({p for p in opened if re.search("/index[^/]*/", p)})], ensure_ascii=False))
"""
        p = subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, encoding="utf-8", timeout=120)
        self.assertEqual(json.loads(p.stdout or "null"), [{"model": "BVP", "alarm": "警報 21"}, [], []], p.stderr[-800:])


class TestPage(Base):
    def test_7_the_words_on_the_page(self):
        page = self.s.c.get("/").text
        for there in ("寄給真人處理", "以下內容會寄給公司人員", "待寄出", "已寄出", "寄送失敗，請稍後再試", "我的案件"):
            self.assertIn(there, page)
        self.assertNotRegex(page + self.s.c.get("/tickets").text, "工單|轉人工[」\"]")
        self.assertIn('send: { zh: "確認寄出"', page)  # 送出 is the button of the question box, right below on a phone
        self.assertRaises(SystemExit, tickets.mail_page, page)  # index.html changed: said at the start, not on the page

    def test_7_no_sentence_names_a_button_that_is_not_there(self):
        said = [desk.front_reply(k, q) for k in desk.FRONT for q in ("你好", "hello there")]
        said += [desk.trouble(c, q) for c in desk.TROUBLE for q in ("你好", "hello there")]
        said += [desk.packed("x", "zh", [], nxt=[x]) for x in re.findall(r'"([^"]*(?:轉人工|建立工單)[^"]*)"', (REPO / "desk.py").read_text("utf-8").split("# --- DEXRAG_HUMAN_MAIL")[0].split("FRONT = {")[1])]
        self.assertGreater(len(said), 20)
        for out in map(desk.mailed, said):
            self.assertNotRegex(json.dumps(out, ensure_ascii=False), "工單|轉人工|ticket")


class TestDemo(Base):
    def test_7_the_show_plays_what_was_recorded_and_the_rest_is_the_product(self):
        said = self.s.ask("BVP 有引用 電壓多少")
        self.s.ask("你好")
        self.s.store.close()
        plays = human_demo.recorded(self.s.cfg.logs)
        self.assertEqual([p[0] for p in plays.values()], ["BVP 有引用 電壓多少"])  # the greeting needs no recording
        d = self.s.d / "show"
        with mock.patch.object(A.worker, "ask"):
            app, pw, cfg = human_demo.build(d, plays, ["BVP 有引用 電壓多少"], self.box.port, "http://127.0.0.1:1/")
            self.addCleanup(app.state.store.close)
            c = TestClient(app, base_url="https://testserver")
            c.headers["x-csrf-token"] = H.login(c, "customer", pw["customer"])
            page = c.get("/").text
            self.assertIn("展示模式：錄製的 AI 回覆", page)
            self.assertIn("這封信會長這樣", page)
            self.assertEqual(c.get("/questions").json(), [{"question": "BVP 有引用 電壓多少"}])
            again = c.post("/api/ask", json={"question": "BVP 有引用電壓多少？"}).json()
            self.assertEqual((again["sections"], again["desk"]), (said["sections"], said["desk"]))
            other = c.post("/api/ask", json={"question": "BVP 沒有錄過的"}).json()
            self.assertEqual(other["ticket_offer"], "engineering")
            self.assertIn("沒有錄製", other["text"])
            self.assertEqual(self.send(asked(other), c).status_code, 200)
            self.step(conf=mail.load_conf(cfg.mail_config))  # the show's own outbox is another one
            self.assertEqual(len(list(cfg.outbox.glob("*.json"))), 1)
        self.assertNotIn(pw["customer"], "".join(p.read_text("utf-8") for p in d.rglob("*.json*")))


INSTALL = REPO / "deploy" / "install"


def block(name: str) -> str:
    """install.sh's own lines between two of its markers."""
    text = (INSTALL / "install.sh").read_text("utf-8")
    return text.split(f"# {name} begin\n")[1].split(f"# {name} end\n")[0]


@unittest.skipUnless(shutil.which("bash"), "no bash")
class TestInstall(unittest.TestCase):
    """The commands of install.sh: its own lines run with stand-ins for the programs that change a host."""

    def setUp(self):
        self.d = H.tmp_cfg()[1]
        self.addCleanup(H.cleanup, self.d)

    def sh(self, name, conf=None, mail_on=1, pre="") -> str:
        """stdout: one line per stand-in called, and what nft got on its standard input."""
        root = self.d.as_posix()
        (self.d / "mail.json").write_text(json.dumps({"mail": conf or {"host": "127.0.0.1", "port": 2525}}), "utf-8")
        stubs = "".join(f'{p}() {{ echo "{p} $*"; }}\n' for p in ("groupadd", "useradd", "usermod", "install", "chown", "chmod", "ln", "systemctl", "runuser"))
        text = (f'set -euo pipefail\ndie() {{ echo "REFUSED: $*" >&2; exit 1; }}\n{stubs}'
                'nft() { echo "nft $*"; if [[ "${2:-}" == - ]]; then cat; fi; }\ngetent() { return 2; }\n'
                'id() { if [[ "$1" == -nG ]]; then echo "${GROUPS_OF:-dexrag-mail}"; else return 1; fi; }\n'
                f'python3() {{ "{Path(sys.executable).as_posix()}" "$@" | tr -d "\\r"; }}\n'
                f'MAIL={mail_on} BOOT=0 OPERATOR=ben STATE=/state OUTBOX=/outbox APP="{root}" PY=py MAIL_CONFIG="{root}/mail.json" MAIL_SECRET="{root}/mail.secret"\n'
                + pre + block(name).replace("/etc/nftables.d", root))
        r = subprocess.run(["bash", "-c", text], capture_output=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def rules(self, **kw) -> tuple[str, str]:
        text = (INSTALL / "install.sh").read_text("utf-8")
        table = text.split("dexmart-rag.nft <<'EOF'\n")[1].split("EOF\n")[0]
        (self.d / "dexmart-rag.nft").write_bytes(table.encode())
        out = self.sh("mail-nft", **kw)
        return table, out

    def test_8_the_sender_reaches_this_machine_only_or_the_port_of_the_mail_server(self):
        table, out = self.rules()
        got = (self.d / "dexmart-rag.nft").read_text("utf-8")
        mine = [x.strip() for x in got.splitlines() if "dexrag-mail" in x]
        self.assertEqual(mine, ['meta skuid "dexrag-mail" oifname "lo" accept', 'meta skuid "dexrag-mail" counter drop'])
        self.assertEqual([x for x in got.splitlines() if "dexrag-mail" not in x], table.splitlines())  # the rules of dexrag are as before
        self.assertEqual(out, "nft -f -\nadd table inet dexmart_rag\ndelete table inet dexmart_rag\n" + got)
        got = self.rules(conf={"host": "smtp.example.com", "port": 587})[1]
        self.assertIn('meta skuid "dexrag-mail" oifname "lo" accept\n    meta skuid "dexrag-mail" tcp dport 587 accept\n    meta skuid "dexrag-mail" counter drop\n  }\n}\n', got)

    def test_8_without_the_file_nothing_changes(self):
        table, out = self.rules(mail_on=0)
        self.assertEqual((out.strip(), (self.d / "dexmart-rag.nft").read_text("utf-8")), (f"nft -f {self.d.as_posix()}/dexmart-rag.nft", table))
        for name in ("mail-user", "mail-files", "mail-unit"):
            self.assertEqual(self.sh(name, mail_on=0), "")

    def test_8_the_account_the_folder_and_the_unit(self):
        out = self.sh("mail-user")
        self.assertIn("useradd --system --gid dexrag-mail --home-dir /outbox --no-create-home --shell /usr/sbin/nologin dexrag-mail", out)
        self.assertIn("usermod -aG dexrag-mail dexrag\n", out)
        with self.assertRaises(AssertionError):
            self.sh("mail-user", pre='GROUPS_OF="dexrag-mail sudo"\n')
        (self.d / "mail.secret").write_text("pw")
        out = self.sh("mail-files")
        for line in ("install -d -o dexrag -g dexrag-mail -m 2770 /outbox /outbox/results", "ln -sfn /outbox /state/outbox",
                     f"chmod 0640 {self.d.as_posix()}/mail.json", f"chown dexrag-mail:dexrag-mail {self.d.as_posix()}/mail.secret",
                     f"chmod 0600 {self.d.as_posix()}/mail.secret"):
            self.assertIn(line + "\n", out)
        out = self.sh("mail-unit").splitlines()
        self.assertTrue(out[0].startswith("runuser -u dexrag-mail") and out[0].endswith("--check"), out)  # refused before it starts
        self.assertEqual(out[-1], "systemctl restart dexmart-rag-mail.service")

    def test_8_the_unit(self):
        unit = (INSTALL / "mail" / "dexmart-rag-mail.service").read_text("utf-8")
        for line in ("User=dexrag-mail", "ProtectSystem=strict", "ReadWritePaths=/var/lib/dexmart-rag-outbox", "Requires=dexmart-rag-nft.service", "CapabilityBoundingSet="):
            self.assertIn(line + "\n", unit)
        self.assertRegex(unit, "InaccessiblePaths=/var/lib/dexmart-rag ")
        self.assertIn("-/var/lib/dexmart-rag-outbox", (INSTALL / "dexmart-rag-web.service").read_text("utf-8"))


class TestHost(Base):
    """demo_host.py with DEXRAG_HUMAN_MAIL=1 against a stand-in host: HTTP goes to the app, commands are recorded."""

    def up(self, sender=True, env=ON["env"]):
        self.s.close()
        self.s = Site(port=self.box.port, accounts=[(u, "staff", "L3") for u in demo_host.ACCOUNTS])
        test, now = self, [0.0]

        class Host:
            cmds: list = []

            def now(self):
                return now[0]

            def sleep(self, s):
                now[0] += s
                if sender:
                    test.step(s)

            def sudo(self, *cmd, **kw):
                self.cmds.append(" ".join(cmd))

        class Demo(demo_host.Demo):
            def p_preflight(self):
                self.conf_path.write_text('{"web_port": 8800, "llm_model": "m", "vllm_args": {}}')
                return {}

            def p_install(self):
                self.h.cmds.append("INSTALL")
                return {}
            p_start = p_questions = lambda self: {}

            def guard(self):
                pass

            def client(self, user):
                return test.s.client(user)
        d = self.s.d
        host = Host()
        host.cmds = []
        demo = Demo(d / "work", host, time.time() + 600, d, d, d)
        try:
            demo.up(dict(env), False)
        finally:
            self.cmds = [c.replace(d.as_posix(), "D").replace(str(d), "D").replace("\\", "/") for c in host.cmds]
        return demo

    def test_8_the_demo_host_starts_the_sender_and_the_mail_server(self):
        demo = self.up()
        put = "install -D -m 0640 D/work/mail.json /etc/dexmart-rag/mail.json"
        self.assertLess(self.cmds.index(put), self.cmds.index("INSTALL"))  # install.sh finds it
        run = next(c for c in self.cmds if c.startswith("systemd-run") and "fake_smtp" in c)
        self.assertTrue(run.endswith("/usr/bin/python3 D/work/fake_smtp.py --smtp-port 2525 --web-port 8802"), run)
        self.assertEqual(self.cmds[-1], "systemctl restart dexrag-demo-mailbox.service")
        self.assertEqual(len(self.box.mails), 1)  # the check case went the whole way
        conf = mail.load_conf(demo.work / "mail.json")
        self.assertEqual((conf["host"], conf["port"], conf["security"]), ("127.0.0.1", 2525, "none"))
        self.assertTrue(all(x.endswith("@example.com") for x in conf["allow"]))

    def test_8_a_start_without_the_mail_after_one_that_failed_leaves_nothing_of_it(self):
        """install.sh installs the sender when it finds the configuration: a failure there must not come back."""
        self.up(env={"DEXRAG_DESK": "1"})
        gone = "rm -f /etc/dexmart-rag/mail.json"
        self.assertLess(self.cmds.index(gone), self.cmds.index("INSTALL"))
        self.assertTrue(any("dexmart-rag-mail.service" in c and " stop " in c for c in self.cmds))
        self.assertFalse(any("fake_smtp" in c for c in self.cmds))

    def test_8_a_sender_that_does_not_work_is_a_failure(self):
        with self.assertRaises(demo_host.G.HostError):
            self.up(sender=False)

    def test_8_the_tunnel_brings_the_page_of_the_mails(self):
        sh = (REPO / "eval" / "sys1" / "demo_up.sh").read_text("utf-8")
        self.assertIn('-L "127.0.0.1:$MAILPORT:127.0.0.1:8802"', sh)  # when it is there: eval/sys1/test_laptop_win.py
        self.assertEqual(demo_host.settings(["DEXRAG_DESK=1", "DEXRAG_HUMAN_MAIL=1"]), {"DEXRAG_DESK": "1", "DEXRAG_HUMAN_MAIL": "1"})


class TestOff(Base):
    t48 = {"env": {"DEXRAG_DESK": "1"}}

    def test_6_as_before(self):
        self.assertIsNone(T48["env"]["DEXRAG_HUMAN_MAIL"])
        self.assertIsNone(t48_conf({})["env"]["DEXRAG_HUMAN_MAIL"])
        page = re.sub(r' nonce="[^"]*"', "", self.s.c.get("/").text)
        self.assertEqual(page, (REPO / "demo" / "static" / "index.html").read_text("utf-8"))
        body = self.s.ask("查無 顏色")
        self.assertIn("請按「轉人工」建立工單", body["text"])
        for url in ("/api/tickets/preview",):
            self.assertIn(self.s.c.post(url, json=asked(body)).status_code, (404, 405))
        self.assertEqual(self.s.c.get("/api/tickets/draft", params={"request_id": body["request_id"]}).status_code, 404)
        r = self.s.c.post("/api/tickets", json=asked(body, ticket_note="n"))
        self.assertEqual((r.status_code, r.json()), (200, {"ok": True, "ticket": body["request_id"][:8]}))
        rec = self.s.records("ticket_created")[0]
        self.assertFalse({"contact_name", "contact_email", "case_details"} & set(rec))
        self.assertEqual(set(self.s.c.get("/api/tickets").json()["items"][0]),
                         {"ticket", "request_id", "ts", "category", "state", "ticket_note", "answer", "answered_ts", "question"})
        self.assertNotIn("mail", self.s.c.get("/api/conversations/" + body["conversation_id"]).json()["turns"][0])
        self.assertFalse(self.s.cfg.outbox.exists())
        self.assertIn("<h1>我的工單</h1>", self.s.c.get("/tickets").text)


if __name__ == "__main__":
    unittest.main()
