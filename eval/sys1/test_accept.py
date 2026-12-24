"""accept.py against a made-up service on 127.0.0.1 (http.server): no demo host, no network."""
import collections
import contextlib
import io
import json
import re
import sys
import tempfile
import threading
import time
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import accept

PASSWORDS = {f"accept{i}": f"Secret-{i}-pässword" for i in range(1, 5)}
QS = {"q1": "DEV 過壓報警是幾伏", "q2": "LC1 吃幾 V 電", "q3": "過壓報警是幾伏", "q4": "M1 的 X2 預設是啥功能"}


def claim(doc, text, quote, page=2):
    return {"doc_id": doc, "pages": [page, page], "quote": quote, "text": text, "title": doc}


class Service(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), Handler)
        self.lock = threading.Lock()
        self.sessions, self.asked, self.logins = {}, [], collections.Counter()
        self.act = {}  # question -> f(server, user, data) -> (code, body) or None for the plain answer
        self.running = collections.Counter()  # user -> questions running now
        self.most = 0  # the most questions ever running at once
        self.url = f"http://127.0.0.1:{self.server_address[1]}"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, headers=()):
        raw = body.encode() if isinstance(body, str) else json.dumps(body).encode()
        self.send_response(code)
        for k, v in headers:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        with contextlib.suppress(OSError):
            self.wfile.write(raw)

    def session(self):
        m = re.search(r"dexrag_session=(\w+)", self.headers.get("Cookie") or "")
        return self.server.sessions.get(m[1]) if m else None

    def do_GET(self):
        if self.path == "/login":
            return self.send(200, '<input type="hidden" name="csrf" value="pre">')
        s = self.session()
        if self.path == "/api/session":
            return self.send(200, s) if s else self.send(401, {"error": "login"})
        self.send(200, "home")

    def do_POST(self):
        srv, data = self.server, self.rfile.read(int(self.headers["Content-Length"]))
        if self.path == "/login":
            f = {k: v[0] for k, v in urllib.parse.parse_qs(data.decode()).items()}
            if PASSWORDS.get(f["username"]) != f["password"] or f["csrf"] != "pre":
                return self.send(401, "no")
            with srv.lock:
                srv.logins[f["username"]] += 1
                sid = f"s{sum(srv.logins.values())}"
                srv.sessions[sid] = {"username": f["username"], "csrf": "c" + sid}
            return self.send(303, "", [("Location", "/"), ("Set-Cookie", f"dexrag_session={sid}; HttpOnly; Secure; SameSite=Strict; Path=/")])
        s = self.session()
        if s is None or self.headers.get("x-csrf-token") != s["csrf"]:
            return self.send(401, {"error": "login"})
        d, user = json.loads(data), s["username"]
        with srv.lock:
            srv.asked.append((user, d))
            srv.running[user] += 1
            srv.most = max(srv.most, sum(srv.running.values()))
        try:
            q = d["question"]
            code, body = (srv.act[q](srv, user, d) if q in srv.act else None) or (200, {})
        finally:
            with srv.lock:
                srv.running[user] -= 1
        plain = {"request_id": "r", "release_id": "rel1", "question": q, "status": "answer", "route": None, "reply": "答 " + q,
                 "claims": [], "conversation_id": "conv", "state": None}
        self.send(code, plain | body if code == 200 else body)


class Accept(unittest.TestCase):
    def setUp(self):
        self.srv = Service()
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d, self.out = Path(d.name), Path(d.name) / "out"
        self.login = self.d / "login.txt"
        self.login.write_text("".join(f"帳號: {u}\n密碼: {p}\n" for u, p in PASSWORDS.items()), "utf-8")
        self.files([{"id": i, "question": q, "expect": "e " + i, "kind": "lookup"} for i, q in QS.items()])
        self.jsonl("pairs.jsonl", [{"id": "g1", "variant": v, "question": q} for v, q in (("original", "DEV 幾伏"), ("lower", "dev 幾伏"), ("upper", "DEV 幾 V"))])
        self.stop_at = time.time() + 60

    def jsonl(self, name, rs):
        (self.d / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rs), "utf-8")

    def files(self, probe):
        self.jsonl("probe.jsonl", probe)

    def go(self, *args, parts="probe", timeout="20"):
        buf = io.StringIO()
        with mock.patch.object(accept, "stop_time", lambda until: self.stop_at), contextlib.redirect_stdout(buf):
            code = accept.main(["run", "--out", str(self.out), "--until", "23:59", "--url", self.srv.url, "--login", str(self.login), "--parts", parts,
                                "--timeout", timeout, "--probe", str(self.d / "probe.jsonl"), "--pairs", str(self.d / "pairs.jsonl"), *args])
        self.said = buf.getvalue()
        return code

    def lines(self, part="probe"):
        return accept.rows(self.out / f"{part}.jsonl")[0]

    def report(self, old=()):
        rec = self.d / "records" / "var"
        rec.mkdir(parents=True, exist_ok=True)
        (rec / "req-2026-12-21.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in old), "utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            code = accept.main(["report", "--out", str(self.out), "--old", str(self.d / "records"), "--probe", str(self.d / "probe.jsonl"),
                                "--pairs", str(self.d / "pairs.jsonl")])
        self.assertEqual(code, 0)
        return json.loads((self.out / "report.json").read_text("utf-8")), (self.out / "report.md").read_text("utf-8")

    # --- run ---
    def test_all_parts_with_their_accounts_and_nothing_again(self):
        for q in QS.values():
            self.srv.act[q] = lambda *_: time.sleep(0.3)
        self.assertEqual(self.go(parts="probe,pairs,four"), 0)
        self.assertEqual([len(self.lines(p)) for p in accept.PARTS], [4, 3, 4])
        self.assertEqual({r["account"] for r in self.lines()}, {"a1", "a2"})
        self.assertEqual({r["account"] for r in self.lines("four")}, {"a1", "a2", "a3", "a4"})
        self.assertEqual(self.srv.most, 4)
        self.assertFalse(any("conversation_id" in d or "state" in d for _, d in self.srv.asked))  # each its own conversation
        r = self.lines()[0]
        self.assertEqual((r["http"], r["question"], r["body"]["reply"]), (200, QS[r["id"]], "答 " + QS[r["id"]]))
        self.assertLess(r["started"], r["ended"])
        n = len(self.srv.asked)
        self.assertEqual(self.go(parts="probe,pairs,four"), 0)
        self.assertEqual(len(self.srv.asked), n)

    def test_goes_on_after_a_write_that_was_cut(self):
        self.go()
        f = self.out / "probe.jsonl"
        whole = f.read_text("utf-8").splitlines()
        f.write_text("\n".join(whole[:2]) + "\n" + whole[2][:40], "utf-8")
        have = {json.loads(x)["key"] for x in whole[:2]}
        self.srv.asked.clear()
        self.assertEqual(self.go(), 0)
        self.assertEqual({d["question"] for _, d in self.srv.asked}, {q for i, q in QS.items() if i not in have})
        self.assertEqual({r["key"] for r in self.lines()}, set(QS))
        s, _ = self.report([])
        self.assertEqual((s["parts"]["probe"]["missing"], s["unreadable_lines"]["probe"]), ([], 1))

    def test_500_and_timeout_are_lines_and_the_rest_goes_on(self):
        self.srv.act[QS["q1"]] = lambda *_: (500, {"status": "error_internal", "message": "系統錯誤"})
        self.srv.act[QS["q2"]] = lambda *_: time.sleep(2.5)
        self.assertEqual(self.go(timeout="1"), 1)
        got = {r["key"]: r for r in self.lines()}
        self.assertEqual((got["q1"]["http"], got["q1"]["body"]["status"]), (500, "error_internal"))
        self.assertEqual((got["q2"]["http"], got["q2"]["error"], got["q2"]["body"]), (0, "timeout", None))
        self.assertEqual([got[i]["http"] for i in ("q3", "q4")], [200, 200])
        s, _ = self.report([])
        self.assertEqual((s["parts"]["probe"]["error_internal"], sorted(s["parts"]["probe"]["not_200"])), (["q1"], ["q1", "q2"]))
        # the next run asks the one without an answer; the 500 is a result, and only --retry-failed asks it again
        self.srv.act.clear()
        self.srv.asked.clear()
        self.assertEqual(self.go(), 0)
        self.assertEqual([d["question"] for _, d in self.srv.asked], [QS["q2"]])
        self.go("--retry-failed")
        s, md = self.report([])
        x = s["parts"]["probe"]
        self.assertEqual((x["answered_200"], x["attempts_without_result"], x["errors_asked_again"]), (4, 1, ["q1 500 error_internal"]))
        self.assertIn("q1 500 error_internal", md)

    def test_nothing_is_sent_after_the_stop(self):
        for q in QS.values():
            self.srv.act[q] = lambda *_: time.sleep(1.2)
        self.stop_at = time.time() + 0.9
        self.assertEqual(self.go(), 1)
        self.assertEqual([r["http"] for r in self.lines()], [200, 200])  # the two that were running ended normally
        self.assertEqual(self.go(), 1)
        self.assertEqual(len(self.srv.asked), 2)

    def at(self, day, clock):
        return accept.dt.datetime.fromisoformat(f"2026-12-{day} {clock}+08:00").timestamp()

    def test_the_stop_is_five_minutes_before_the_next_until_in_taiwan(self):
        for now, until, stop in (("20:50:00", "21:30", (24, "21:25:00")), ("20:50:59", "21:50", (24, "21:45:00")), ("22:05:00", "23:30", (24, "23:25:00")),
                                 ("22:05:00", "01:30", (25, "01:25:00")), ("23:50:00", "00:02", (24, "23:57:00")), ("00:30:00", "02:00", (24, "01:55:00")),
                                 ("22:00:00", "04:00", (25, "03:55:00")), ("15:50:00", "21:50", (24, "21:45:00"))):
            with self.subTest(now=now, until=until):
                self.assertEqual(accept.stop_time(until, self.at(24, now)), self.at(*stop))
        for now, until, why in (("20:50:00", "21:55", "22:00"), ("20:50:00", "01:30", "22:00"), ("21:55:00", "22:30", "22:00"), ("21:59:59", "22:30", "22:00"),
                                ("22:05:00", "04:30", "6 hours"), ("21:31:00", "21:30", "6 hours"), ("00:30:00", "00:10", "6 hours")):
            with self.subTest(now=now, until=until), self.assertRaisesRegex(SystemExit, why):
                accept.stop_time(until, self.at(24, now))
        self.assertLess(accept.TIMEOUT_S, accept.RESERVE_S)
        with self.assertRaises(SystemExit):
            accept.stop_time("2130")

    def test_a_run_from_2350_goes_on_after_midnight(self):
        real = time.time
        start, t0 = self.at(24, "23:50:00"), real()
        clock = lambda: start + (real() - t0) * 600  # a second is ten minutes: midnight is one second away, the stop at 01:25 is 9.5
        asked_at = []
        for q in QS.values():
            self.srv.act[q] = lambda *_: asked_at.append(clock()) or time.sleep(1.2)
        self.stop_at = accept.stop_time("01:30", start)
        with mock.patch.object(accept.time, "time", clock):
            self.assertEqual(self.go(), 0)
        self.assertEqual(len(self.lines()), 4)
        self.assertLess(min(asked_at), self.at(25, "00:00:00"))
        self.assertGreater(max(asked_at), self.at(25, "00:00:00"))

    def test_logs_in_again_once_when_the_session_ended(self):
        gone, both = threading.Event(), threading.Event()

        def wait_for_both(srv, *_):
            if sum(srv.logins.values()) == 4:
                both.set()
            both.wait(10)

        def ended(srv, user, d):
            srv.act[QS["q1"]] = wait_for_both  # holds the account of q1, so that a question is left for the other one
            srv.sessions.clear()
            gone.set()
            return 401, {"error": "login"}
        self.srv.act = {QS["q1"]: ended, QS["q2"]: lambda *_: gone.wait(10) and None, QS["q3"]: wait_for_both, QS["q4"]: wait_for_both}
        self.assertEqual(self.go(), 0)
        self.assertEqual([r["http"] for r in self.lines()], [200] * 4)
        self.assertEqual(sum(self.srv.logins.values()), 4)

    def test_a_login_that_is_refused_stops_that_account_not_the_run(self):
        def out(srv, user, d):
            srv.sessions = {k: v for k, v in srv.sessions.items() if v["username"] != user}
            PASSWORDS[user] += "x"
            self.addCleanup(PASSWORDS.__setitem__, user, PASSWORDS[user][:-1])
            srv.act.clear()
            return 401, {"error": "login"}
        self.srv.act[QS["q1"]] = out
        self.assertEqual(self.go(), 1)
        self.assertEqual(collections.Counter(r["http"] for r in self.lines()), {200: 3, 401: 1})
        self.assertNotIn("Secret", self.said)

    def test_a_follow_up_is_asked_in_the_conversation_of_its_first_question(self):
        self.files([{"id": "f", "question": "6097 呢", "after": "6096h 預設多少", "expect": "e"}])
        pending = {"pending": "6096h 預設多少", "candidates": ["canopen"], "inferred": True}
        self.srv.act["6096h 預設多少"] = lambda *_: (200, {"state": pending})
        self.srv.act["6097 呢"] = lambda s, u, d: (200, {"question": "6096h 預設多少 6097 呢"})
        self.assertEqual(self.go(), 0)
        self.assertEqual([d for _, d in self.srv.asked], [{"question": "6096h 預設多少"}, {"question": "6097 呢", "conversation_id": "conv", "state": pending}])
        s, md = self.report([])
        self.assertEqual((s["mixups"]["probe"]["suspects"], [x["key"] for x in s["mixups"]["probe"]["rewritten"]]), ([], ["f"]))
        self.assertIn("對得回", md)

    def test_no_password_in_the_output(self):
        self.srv.act[QS["q1"]] = lambda *_: (500, {"status": "error_internal"})
        self.go(parts="probe,pairs,four")
        self.report([])
        kept = b"".join(f.read_bytes() for f in self.out.rglob("*") if f.is_file()) + self.said.encode()
        self.assertGreater(len(kept), 1000)
        for u, p in PASSWORDS.items():
            for x in (p, json.dumps(p)[1:-1], urllib.parse.quote_plus(p), u):
                self.assertNotIn(x.encode(), kept)

    def test_refusals_before_any_question(self):
        self.login.write_text("帳號: accept1\n密碼: x\n", "utf-8")
        for args in ((), ("--url", "http://10.0.0.1:8810"), ("--parts", "nosuch")):
            with self.assertRaises(SystemExit):
                self.go(*args)
        self.assertEqual(self.srv.asked, [])

    # --- report ---
    def test_a_mixed_up_reply_is_found(self):
        meet = threading.Barrier(2, timeout=10)
        dev = [claim("dev-um-zh", "DEV 過壓報警為 60 V。", "過壓報警 60V")]

        def together(body):
            return lambda *_: (meet.wait(), (200, body))[1]
        self.files([{"id": "q1", "question": QS["q1"]}, {"id": "q2", "question": QS["q2"]}])
        self.srv.act[QS["q1"]] = together({"claims": dev})
        self.srv.act[QS["q2"]] = together({"claims": dev, "question": QS["q2"]})  # LC1 answered from the DEV manual
        self.go()
        s, md = self.report([])
        sus = s["mixups"]["probe"]["suspects"]
        self.assertEqual([(x["key"], x["why"], x.get("products"), x.get("other"), x.get("also_in_reference")) for x in sus],
                         [("q2", "product", ["dev"], "q1", False)])
        self.assertIn("同時間的 q1 問的是它", md)

    def test_a_reply_to_another_question_is_found(self):
        self.srv.act[QS["q1"]] = lambda *_: (200, {"question": QS["q2"]})
        self.srv.act[QS["q3"]] = lambda *_: (200, {"request_id": None})
        self.go(parts="four")
        s, _ = self.report([])
        self.assertEqual(sorted((x["key"], x["why"]) for x in s["mixups"]["four"]["suspects"]), [("q1", "question"), ("q3", "no request_id")])

    def test_replies_swapped_between_two_spellings_are_found(self):
        self.srv.act["DEV 幾伏"] = lambda *_: (200, {"question": "dev 幾伏"})
        self.srv.act["dev 幾伏"] = lambda *_: (200, {"question": "DEV 幾伏"})
        self.go(parts="pairs")
        s, md = self.report([])
        x = s["mixups"]["pairs"]
        self.assertEqual(sorted((b["key"], b["why"]) for b in x["suspects"]), [("g1/lower", "question"), ("g1/original", "question")])
        self.assertEqual(x["rewritten"], [])
        self.assertIn("送出「DEV 幾伏」，回應寫「dev 幾伏」", md)

    def test_a_longer_question_is_a_rewrite_only_after_a_first_question(self):
        self.files([{"id": "q3", "question": QS["q3"]}, {"id": "f", "question": "DEV 呢", "after": "過壓幾伏"}])
        self.srv.act[QS["q3"]] = lambda *_: (200, {"question": QS["q1"]})  # q1 holds the words of q3
        self.srv.act["DEV 呢"] = lambda *_: (200, {"question": "dev 呢（上一題：過壓幾伏）"})
        self.go()
        s, _ = self.report([])
        self.assertEqual(sorted((b["key"], b["why"]) for b in s["mixups"]["probe"]["suspects"]), [("f", "question"), ("q3", "question")])

    def test_spellings_of_one_question_are_never_asked_together(self):
        together, now, lock = [], collections.Counter(), threading.Lock()

        def slow(i):
            def act(*_):
                with lock:
                    now[i] += 1
                    together.append(dict(+now))
                time.sleep(0.15)
                with lock:
                    now[i] -= 1
            return act
        ts = [{"id": i, "variant": v, "question": f"{i} {v}"} for i in ("g1", "g2", "g3") for v in ("original", "lower", "upper")]
        self.jsonl("pairs.jsonl", ts)
        self.srv.act = {t["question"]: slow(t["id"]) for t in ts}
        self.assertEqual(self.go(parts="pairs"), 0)
        self.assertEqual(len(self.lines("pairs")), 9)
        self.assertEqual(max(n for x in together for n in x.values()), 1)
        self.assertEqual(self.srv.most, 2)  # two accounts still ask at once

    def test_seconds_say_what_they_leave_out(self):
        self.srv.act[QS["q1"]] = lambda *_: (500, {"status": "error_internal"})
        self.srv.act[QS["q2"]] = lambda *_: time.sleep(1.5)
        self.go(timeout="1")
        s, md = self.report([])
        self.assertEqual((s["parts"]["probe"]["answered_200"], s["parts"]["probe"]["not_in_seconds"]), (2, 2))
        self.assertIn("只算 200", md)
        self.assertEqual(s["parts"]["four"]["not_in_seconds"], 4)

    def test_old_and_new_side_by_side(self):
        def rec(q, ts, release, outcome, claims, status="ok"):
            return {"kind": "request", "status": status, "question": q, "ts_start": ts, "release_id": release, "outcome": outcome, "route_kind": None,
                    "claims": claims, "reply": "舊 " + ts, "latency_ms": {"total_ms": 1500}}
        same = claim("dev-um-zh", "60 V", "a | b")
        rel = accept.OLD_RELEASE + "f" * 52
        old = [rec(QS["q1"], "1", rel, "abstain", []), rec(QS["q1"], "2", rel, "answer", [same]), rec(QS["q1"], "3", "other", "answer", []),
               rec(QS["q2"], "1", rel, "answer", [same]), rec(QS["q3"], "1", "other", "answer", [])]
        self.srv.act[QS["q1"]] = lambda *_: (200, {"claims": [same | {"text": "六十"}]})
        self.srv.act[QS["q2"]] = lambda *_: (200, {"status": "abstain", "route": "hr_handoff"})
        self.go()
        s, md = self.report(old)
        got = {x["key"]: x for x in s["probe"]}
        self.assertEqual((got["q1"]["old"]["reply"], got["q1"]["old"]["earlier_states"], got["q1"]["changed"]), ("舊 2", ["abstain"], []))
        self.assertEqual(got["q2"]["changed"], ["state", "citations"])
        self.assertEqual((s["old"]["not_from_that_release"], s["old"]["not_in_records"]), (["q3"], ["q4"]))
        self.assertIn("a \\| b", md)
        self.assertIn("e q1", md)

    def test_pairs_ignore_case_and_show_the_rest(self):
        a = [claim("dev-um-zh", "DEV 為 15 A，代碼 FFFFh。", "Rated 15A")]
        b = [claim("dev-um-zh", "dev 為 15A，代碼 ffffh。", "rated  15A")]
        c = [claim("dev-um-zh", "DEV 為 16 A。", "Rated 15A", page=3)]
        self.assertEqual(accept.pair_diff({"state": "answer", "claims": a, "reply": "DEV x"}, {"state": "answer", "claims": b, "reply": "dev X"}), {})
        for q, x in (("DEV 幾伏", a), ("dev 幾伏", b), ("DEV 幾 V", c)):
            self.srv.act[q] = lambda *_, x=x: (200, {"claims": x, "reply": "同"})
        self.go(parts="pairs")
        s, md = self.report([])
        d = s["pairs"][0]
        self.assertEqual((d["result"], d["diff"]["lower"], sorted(d["diff"]["upper"])), ("different", {}, ["citations", "values"]))
        self.assertEqual(d["diff"]["upper"]["values"], {"only_first": ["15a", "ffffh"], "only_second": ["16a"]})
        self.assertIn("16a", md)

    def test_four_against_probe(self):
        x = [claim("lc1-ss", "24 V", "24V")]
        self.srv.act[QS["q2"]] = lambda *_: (200, {"claims": x})
        self.go(parts="probe")
        x[0]["pages"] = [9, 9]
        self.go(parts="four")
        s, _ = self.report([])
        self.assertEqual([f["key"] for f in s["four"] if f["changed"]], ["q2"])

    # --- host ---
    def test_accounts_print_a_file_that_run_can_read(self):
        class Session:
            def __init__(self):
                self.cr, self.made = {"demo": "x"}, []

            def creds(self):
                return self.cr

            def ensure_user(self, cr, user, display, role, level):
                self.made.append((user, role, level))
                cr[user] = "pw " + user
        s, buf = Session(), io.StringIO()
        with contextlib.redirect_stdout(buf):
            accept.accounts(None, s)
        self.login.write_text(buf.getvalue(), "utf-8")
        self.assertEqual(accept.read_logins(self.login), [(u, "pw " + u) for u in accept.HOST_ACCOUNTS])
        self.assertEqual(s.made, [(u, "staff", "L3") for u in accept.HOST_ACCOUNTS])


if __name__ == "__main__":
    unittest.main()
