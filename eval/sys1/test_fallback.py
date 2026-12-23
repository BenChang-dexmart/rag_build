"""The fallback page of a live show (fallback.py), with made-up records.

DEXRAG_FALLBACK_RECORDS=<path>  the browser test plays real records instead (not in git) and clicks every question
DEXRAG_PAGE_SHOTS=<dir>         screenshots"""
from __future__ import annotations

import contextlib
import http.client
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE), str(ROOT)]

from deploy import conversations  # noqa: E402
from deploy.tests import test_page as P  # noqa: E402

import desk  # noqa: E402
import fallback  # noqa: E402


def record(n: int, question: str, text: str = "合成回答", cid: str | None = None, **more) -> dict:
    body = {"request_id": f"r{n}", "schema_version": 3, "release_id": "x", "reply": text, "flow": None, "question": question,
            "status": "answer", "desk": "answer", "lang": "zh", "options": [], "text": text, "ticket_offer": None,
            "claims": [{"text": text, "title": "合成手冊", "doc_id": "d", "pages": [3, 3], "quote": "合成項目 | 5 A"}],
            "sections": {"answer": [{"text": text, "refs": [1]}], "notes": [], "next": [], "sources": [{"n": 1, "title": "合成手冊", "page": "第 3 頁"}]}}
    return {"kind": "request", "status": "ok", "question": question, "question_asked": question, "state": None, "ts_start": f"2026-12-21T0{n}:00:00.000Z",
            "conversation_id": cid or f"c{n}", "view": conversations.view(200, body)} | {k: body[k] for k in conversations.IN_RECORD} | more


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)

    def write(self, *recs) -> Path:
        f = self.d / "logs" / "req-2026-12-21.jsonl"
        f.parent.mkdir(exist_ok=True)
        f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs))
        return self.d

    def serve(self, path: Path) -> int:
        srv = fallback.server(fallback.load(path)[0], 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.assertEqual(srv.server_address[0], "127.0.0.1")
        return srv.server_address[1]


class TestRecords(Case):
    def test_same_question(self):
        for a, b in (("BVP 的電壓是多少？", "bvp的電壓 是多少"), ("ＯＭＳ２，防水等級", "oms2 防水等級!"), ("09-22 預設值", "09－22預設值。"), ("「M1」電流～", "m1電流"),
                     ("LC1 RS-485 的 A B 線", "lc1 rs485的AB線")):
            self.assertEqual(fallback.key(a), fallback.key(b), (a, b))
        for a, b in (("1.5 A 可以嗎", "15 A 可以嗎"), ("LC1 MB+", "LC1 MB-"), ("-10 度可以用嗎", "10 度可以用嗎"), ("OMS1 電壓", "OMS2 電壓"), ("50% 負載", "50 負載")):
            self.assertNotEqual(fallback.key(a), fallback.key(b), (a, b))

    def test_what_is_played(self):
        got, skipped, _ = fallback.load(self.write(
            record(1, "BVP 電壓", "舊的回答"), record(3, "bvp電壓？", "新的回答"), record(2, "BVP 額定功率", cid="c"),
            record(4, "那 DEV 呢", cid="c"), record(5, "DEV", state={"pending": "電壓多少"}), record(6, "M1 電流", cid="c"),
            {"kind": "request_start", "ts_start": "x"}, {k: v for k, v in record(7, "沒有留下畫面的題目").items() if k != "view"}))
        self.assertEqual([r["question"] for r in got.values()], ["BVP 額定功率", "bvp電壓？", "M1 電流"])
        self.assertEqual((skipped, got[fallback.key("BVP 電壓")]["reply"]["reply"]), (2, "新的回答"))

    def test_the_reply_is_the_recorded_one(self):
        rec = record(1, "BVP 電壓")
        self.assertEqual(fallback.load(self.write(rec))[0][fallback.key("BVP 電壓")]["reply"], conversations.shown(rec))

    def test_an_unreadable_line_is_skipped_and_counted(self):
        d = self.write(record(1, "BVP 電壓"), record(2, "DEV 電壓"))
        f = d / "logs" / "req-2026-12-21.jsonl"
        lines = f.read_bytes().split(b"\n")
        no_reply = {k: v for k, v in record(3, "M1 電壓").items() if k != "reply"}
        f.write_bytes(b"\n".join([lines[0], b'{"kind": "request", "status": "ok", "quest', b"[1]", b"\xff\xfe{}", json.dumps(no_reply).encode(),
                                  json.dumps(record(4, "LC1 電壓") | {"ts_start": "x"}).encode(), b"", lines[1]]))
        got, skipped, unread = fallback.load(d)
        self.assertEqual(([r["question"] for r in got.values()], skipped, unread), (["BVP 電壓", "DEV 電壓"], 0, 5))
        self.assertIn("5 行讀不出來", fallback.started(got, None, [], skipped, unread, 8813))
        self.assertNotIn("讀不出來", fallback.started(got, None, [], skipped, 0, 8813))

    def test_no_button_and_no_sentence_about_one(self):
        def reply(kind, nxt, options=(), answer="合成回答", **more):
            r = record(1, "BVP 電壓")
            r["view"]["body"] |= desk.packed(kind, "zh", [answer], nxt=nxt, options=options) | {"ticket_offer": "engineering"} | more
            got = fallback.load(self.write(r))[0]
            return got[fallback.key("BVP 電壓")]["reply"] if got else None
        pending = {"pending": "BVP 電壓", "candidates": ["EV", "M1"], "inferred": False}
        got = reply("model", ["請點選或輸入型號。", desk.TICKET["zh"]], ["EV", "M1"], state=pending)
        self.assertEqual((got["options"], got["sections"]["next"], got["state"], got["ticket_offer"]), ([], [], None, None))
        self.assertEqual(got["text"], "【答案】\n合成回答")
        keep = "要查其他型號或項目，請直接輸入。"
        got = reply("answer", [keep, desk.TICKET["zh"]])
        self.assertEqual((got["sections"]["next"], got["text"]), ([keep], "【答案】\n合成回答\n\n【下一步】\n・" + keep))
        self.assertEqual(reply("highrisk", ["Press 轉人工 and create a ticket (建立工單); an engineer will confirm it."])["sections"]["next"], [])
        self.assertIsNone(reply("human", [desk.FORM["zh"]], answer=desk.FRONT["human"]["zh"][0], status="desk"))  # nothing but the ticket form
        # every sentence of the service desk that names a button
        said = [x for by in (desk.TICKET, desk.FORM, desk.RETRY) for x in by.values()]
        said += [x for by in desk.FRONT.values() for _, nxt in by.values() for x in nxt if "工單" in x]
        said += re.findall(r'"([^"]*(?:按「|點選|Press |Select )[^"]*)"', (ROOT / "desk.py").read_text("utf-8"))
        self.assertGreater(len(said), 12)
        self.assertEqual([x for x in said if not fallback.BUTTON.search(x)], [])

    def test_the_list_of_questions_to_show(self):
        got = fallback.load(self.write(record(1, "BVP 電壓"), record(2, "DEV 電壓"), record(3, "M1 電壓")))[0]
        f = self.d / "show.txt"
        f.write_text("\ufeff# 說明\nm1電壓？\n\n沒有錄的題\nBVP 電壓\nM1 電壓\n", "utf-8")
        shown, missing = fallback.listed(got, f)
        self.assertEqual((shown, missing), (["M1 電壓", "BVP 電壓"], ["沒有錄的題"]))
        html = fallback.page(got, fallback.PAGE.read_text("utf-8"), shown)
        self.assertIn('"questions": ["M1 電壓", "BVP 電壓"]', html)
        self.assertNotIn("DEV 電壓", html)
        self.assertIn("沒有錄的題", fallback.started(got, shown, missing, 0, 0, 8813))
        f.write_text("沒有錄的題\n")
        r = subprocess.run([sys.executable, str(HERE / "fallback.py"), str(self.d), "--list", str(f)], capture_output=True, text=True, timeout=30)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("none of the questions", r.stderr)

    def test_no_recording_and_a_page_that_changed_stop_the_start(self):
        r = subprocess.run([sys.executable, str(HERE / "fallback.py"), str(self.write({"kind": "genesis"}))], capture_output=True, text=True, timeout=30)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no recorded reply", r.stderr)
        with self.assertRaises(SystemExit):
            fallback.page({"a": {"question": "a", "day": "2026-12-21"}}, "<body></body>")


class TestServer(Case):
    def test_answers_and_misses(self):
        port = self.serve(self.write(record(1, "BVP 電壓")))

        def call(method, path, body=None, **headers):
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            c.request(method, path, body if body is None else json.dumps(body), headers)
            r = c.getresponse()
            return r.status, r.read().decode()
        ask = lambda q: (lambda r: (r[0], json.loads(r[1])))(call("POST", "/ask", {"question": q, "state": None}))
        self.assertEqual(ask("ｂｖｐ 電壓？")[1]["reply"], "合成回答")
        for q in ("DEV 電壓", "你好", "？"):
            code, got = ask(q)
            self.assertEqual((code, got["status"], got["reply"], got["claims"]), (200, "desk", fallback.MISS, []))
        self.assertEqual(call("POST", "/ask", {"question": 5})[0], 400)
        self.assertEqual(call("GET", "/api/session")[0], 404)
        self.assertEqual(call("GET", "/", Host="example.com")[0], 404)

    def test_a_second_one_on_the_same_port_says_so_and_ends(self):
        """Windows lets two programs listen on one port when both ask for it; the browser then sees the older one."""
        path = self.write(record(1, "BVP 電壓"))
        srv = fallback.server(fallback.load(path)[0], 0)
        port = srv.server_address[1]
        r = subprocess.run([sys.executable, str(HERE / "fallback.py"), str(path), "--port", str(port)], capture_output=True, text=True, timeout=30)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(f"port {port} is in use", r.stderr)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        with contextlib.closing(http.client.HTTPConnection("127.0.0.1", port, timeout=10)) as c:
            c.request("GET", "/")
            c.getresponse().read()
        srv.shutdown()
        srv.server_close()
        fallback.server(fallback.load(path)[0], port).server_close()  # closed and opened again at once

    def test_the_product_has_no_trace_of_it(self):
        files = subprocess.run(["git", "-C", str(ROOT), "ls-files", "deploy", "demo", "*.py", ":!eval", ":!deploy/tests"], capture_output=True, text=True, check=True).stdout.splitlines()
        self.assertIn("demo/static/index.html", files)
        for f in files:
            if f.endswith((".py", ".html", ".js", ".json", ".sh")):
                text = (ROOT / f).read_text("utf-8")
                self.assertFalse("備援頁" in text or "sys1/fallback" in text or "fallback-banner" in text, f)


@unittest.skipUnless(P.shutil.which("node") and P.CORE and P.CHROME, "node, Chrome or playwright-core is not installed")
class TestPage(Case):
    def test_banner_list_answer_and_miss(self):
        real = os.environ.get("DEXRAG_FALLBACK_RECORDS")
        path = Path(real) if real else self.write(record(1, "BVP 電壓"), *(record(n, f"第 {n} 題") for n in range(2, 9)))
        recorded = fallback.load(path)[0]
        answered = next(r["question"] for r in recorded.values() if r["reply"].get("desk") == "answer" and r["reply"]["claims"])
        spec = self.d / "spec.json"
        spec.write_text(json.dumps({"url": f"http://127.0.0.1:{self.serve(path)}/", "core": P.CORE, "chrome": P.CHROME, "shots": os.environ.get("DEXRAG_PAGE_SHOTS"),
                                    "answered": answered, "missing": "這一題從來沒有問過", "miss": fallback.MISS, "all": bool(real)}))
        r = subprocess.run(["node", str(HERE / "fallback_browser.js"), str(spec)], capture_output=True, text=True, timeout=170)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        if real:
            print(len(recorded), "recorded questions;", r.stdout.strip())


if __name__ == "__main__":
    unittest.main()
