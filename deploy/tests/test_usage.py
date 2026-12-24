"""deploy.usage: the weekly report on use and effect, from the request log alone. Synthetic records written straight to a
temporary log; no engine. The questions here are made up for the test."""
from __future__ import annotations

import contextlib
import csv
import datetime as dt
import io
import json
import unittest

from deploy import ops, usage
from deploy.config import REPO, TZ, Config, iso
from deploy.tests import helpers as H

MON = dt.date(2026, 11, 30)
U = usage.UNKNOWN


def t(day: int, h: int, m: int = 0) -> dt.datetime:
    return dt.datetime.combine(MON + dt.timedelta(days=day), dt.time(h, m), TZ)


class Usage(unittest.TestCase):
    def setUp(self):
        self.cfg, self.d = H.tmp_cfg()
        self.clock = H.Clock(t(0, 9))
        self.st = H.store(self.cfg, self.clock)
        self.n = 0
        self.roster = self.d / "customers.csv"
        self.roster.write_text("username,display_name,role\nc1,客一,\nc2,客二,staff\nc3,客三,\neng,工程,rd\n", "utf-8-sig")

    def tearDown(self):
        self.st.close()
        H.cleanup(self.d)

    def ask(self, day, user="c1", shown="answer", outcome="answer", s=2.0, conv="k1", status="ok", question="合成題目甲", h=10, **kw):
        self.n += 1
        rid, at = f"r{self.n}", t(day, h, self.n % 60)
        self.clock.set(at)
        self.st.append({"kind": "request", "request_id": rid, "user": {"username": user, "display_name": user}, "ts_start": iso(at),
                        "ts_end": iso(at), "status": status, "outcome": outcome, "question": question, "reply": "引擎原文",
                        "flow": {"next": "finish", "reason": "r"}, "latency_ms": {"total_ms": s * 1000}, "conversation_id": conv,
                        "view": {"code": 200, "body": {"desk": shown, "text": f"畫面回覆{self.n}"}, "shown": ["reply"]}} | kw)
        return rid

    def event(self, kind, rid, day, **kw):
        self.clock.set(t(day, 11))
        self.st.append({"kind": kind, "request_id": rid, "user": {"username": "c1"}, "ts": iso(t(day, 11))} | kw)

    def up(self, *events):
        for e, day, h in events:
            ops.uptime_append(self.cfg, e, t(day, h))

    def report(self, price=None, start=None, end=None, manifest=None, cfg=None):
        rep = usage.report(cfg or self.cfg, self.roster, price, start, end, manifest)
        return rep, {r[usage.PERIOD]: r for r in rep["rows"]}

    def test_the_states_are_what_the_customer_saw_and_add_up(self):
        for shown, outcome in (("answer", "answer"), ("confirmed", "abstain"), ("model", "abstain"), ("detail", "abstain"), ("notfound", "abstain"),
                               ("highrisk", "abstain"), ("engineer", "abstain"), ("human", "desk"), ("hello", "desk")):
            self.ask(0, shown=shown, outcome=outcome)
        self.ask(0, status="rejected_busy", outcome="rejected_busy", shown="trouble")
        self.ask(0, status="rejected_input", outcome="rejected_input", shown="rejected")  # empty or too long: no question
        _, rows = self.report()
        r = rows["合計"]
        self.assertEqual([r[c] for c in (usage.QUESTIONS, *usage.STATES)], [10, 2, 2, 1, 3, 1, 1, 0])

    def test_an_erased_question_is_unknown_not_not_found(self):
        gone = "[redacted]"
        self.ask(0, outcome="abstain", question=gone, reply=gone, flow=gone, view=gone)
        self.ask(0, outcome="answer", question=gone, reply=gone, flow=gone, view=gone)
        rep, rows = self.report()
        self.assertEqual((rows["合計"][usage.GONE], rows["合計"][usage.ANSWERED], rows["合計"][usage.NOT_FOUND]), (1, 1, 0))
        self.assertEqual(rep["questions"][0][2:4], ["（已依要求刪除）"] * 2)

    def test_customers_conversations_votes_hand_overs_and_seconds(self):
        a = self.ask(0, s=1, conv="k1")
        b = self.ask(0, s=3, conv="k1", shown="notfound", outcome="abstain")
        self.ask(1, user="c2", s=20, conv="k2")
        self.ask(1, user="c2", s=0.003, conv="k2", shown="hello", outcome="desk")  # the front door does not make the seconds look good
        self.event("feedback", a, 1, rating="down")
        self.event("feedback", a, 1, rating="up")  # the last one counts, on the day of the question
        self.event("feedback", b, 1, rating="down")
        self.event("ticket_created", b, 1)
        rep, rows = self.report()
        got = lambda k: [rows[k][c] for c in (usage.CUSTOMERS, usage.QUESTIONS, usage.TALKS, usage.HANDED, usage.UP, usage.DOWN,  # noqa: E731
                                              usage.HALF, usage.P95)]
        self.assertEqual(got("合計"), [2, 4, 2, 1, 1, 1, 3.0, 20.0])
        self.assertEqual(got("2026-11-30"), [1, 2, 1, 1, 1, 1, 1.0, 3.0])
        self.assertEqual(got("2026-12-01"), [1, 2, 1, 0, 0, 0, 20.0, 20.0])
        self.assertEqual([x[4:] for x in rep["questions"]], [["有回答", "讚", ""], ["找不到資料", "倒讚", "是"], ["有回答", "", ""], [usage.SMALL_TALK, "", ""]])

    def test_only_customers_of_the_list_count_and_the_others_are_told(self):
        r = self.ask(0)
        x = self.ask(0, user="accept1", question="測試帳號的題目")
        self.ask(0, user="eng", question="同事的題目")
        self.event("feedback", x, 0, rating="up")
        self.event("ticket_created", x, 0)
        rep, rows = self.report()
        self.assertEqual([rows["合計"][c] for c in (usage.CUSTOMERS, usage.QUESTIONS, usage.UP, usage.HANDED)], [1, 1, 0, 0])
        self.assertEqual(rep["left_out"], {"accept1": 1, "eng": 1})
        self.assertEqual([q[1] for q in rep["questions"]], ["c1"])
        self.assertTrue(r)

    def test_hours_and_cost(self):
        self.up(("boot", 0, 8), ("shutdown", 0, 18), ("boot", 1, 8), ("shutdown", 1, 13))
        self.ask(0), self.ask(0), self.ask(1), self.ask(1), self.ask(1)
        _, rows = self.report(price=2.0)
        self.assertEqual([rows["2026-11-30"][c] for c in (usage.HOURS, usage.COST, usage.EACH)], [10.0, 20.0, 10.0])
        self.assertEqual([rows["2026-W49"][c] for c in (usage.HOURS, usage.COST, usage.EACH)], [15.0, 30.0, 6.0])
        _, rows = self.report()  # no rate given
        self.assertEqual([rows["合計"][c] for c in (usage.HOURS, usage.COST, usage.EACH)], [15.0, U, U])

    def test_hours_the_files_do_not_tell_are_unknown(self):
        self.ask(0)
        _, rows = self.report(price=2.0)  # a copy of the logs without run/uptime.jsonl
        self.assertEqual([rows["合計"][c] for c in (usage.HOURS, usage.COST, usage.EACH)], [U, U, U])
        self.up(("boot", 0, 8), ("web_ready", 0, 9), ("boot", 1, 8), ("shutdown", 1, 10))  # no shutdown line on the first day
        self.ask(1)
        _, rows = self.report(price=2.0)
        self.assertEqual(rows["2026-11-30"][usage.HOURS], U)
        self.assertEqual(rows["合計"][usage.HOURS], U)

    def test_a_backup_of_a_running_host_counts_up_to_when_it_was_made_or_not_at_all(self):
        self.up(("boot", 0, 8))
        self.ask(0, h=12)
        self.ask(1, h=12)
        tar = ops.backup(self.cfg, t(1, 23))
        ops.restore(tar, self.d / "copy")
        copy, manifest = Config(state=self.d / "copy"), tar.with_name(tar.name.replace(".tar", ".manifest.json"))
        cells = lambda rows, k: [rows[k][c] for c in (usage.HOURS, usage.COST, usage.EACH)]  # noqa: E731
        _, rows = self.report(price=2.0, cfg=copy)
        self.assertEqual(cells(rows, "2026-11-30"), [16.0, 32.0, 32.0])  # it was still on the day after
        for k in ("2026-12-01", "2026-W49", "合計"):
            self.assertEqual(cells(rows, k), [U, U, U], k)
        _, rows = self.report(price=2.0, cfg=copy, manifest=manifest)
        self.assertEqual(cells(rows, "2026-12-01"), [23.0, 46.0, 46.0])
        self.assertEqual(cells(rows, "2026-W49"), [39.0, 78.0, 39.0])
        self.ask(1, h=13)  # the state has gone on: this manifest is of an older backup
        with self.assertRaises(ValueError):
            self.report(manifest=manifest)
        man = json.loads(manifest.read_text("utf-8"))
        manifest.write_text(json.dumps({k: v for k, v in man.items() if k != "created"}), "utf-8")
        self.assertEqual(self.report(cfg=copy, manifest=manifest)[1]["2026-12-01"][usage.HOURS], U)

    def test_a_day_without_questions_is_zero_only_when_the_log_proves_it(self):
        self.ask(0)
        self.ask(3)  # the log closes Monday and goes on from it on Thursday
        rep, rows = self.report(end=(MON + dt.timedelta(days=5)).isoformat())
        self.assertEqual([rows[f"2026-12-0{d}"][usage.QUESTIONS] for d in (1, 2, 3)], [0, 0, 1])
        self.assertEqual([rows["2026-12-05"][c] for c in (usage.QUESTIONS, usage.HALF, usage.UP)], [U, U, U])
        self.assertEqual((rows["2026-12-01"][usage.HALF], rows["2026-W49"][usage.DAYS], rows["2026-W49"][usage.SPAN]), ("-", 4, 6))
        (self.cfg.logs / "req-2026-11-30.closed.jsonl").chmod(0o600)
        (self.cfg.logs / "req-2026-11-30.closed.jsonl").unlink()  # the same days, with a file missing
        _, rows = self.report(start=MON.isoformat())
        self.assertEqual([rows[k][usage.QUESTIONS] for k in ("2026-11-30", "2026-12-01", "2026-12-03")], [U, U, 1])

    def test_conversations_are_unknown_when_the_log_has_none(self):
        self.ask(0, conv=None)
        self.assertEqual(self.report()[1]["合計"][usage.TALKS], U)

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = usage.main(["--state", str(self.cfg.state), "--customers", str(self.roster), *args])
        return code, out.getvalue()

    def test_the_command_writes_two_files_apart(self):
        self.ask(0, question='=HYPERLINK("http://x","y")')
        self.ask(0, question="第一行\n第二行，有逗號")
        code, said = self.run_cli("--out", str(self.d / "out"), "--price", "2")
        self.assertEqual(code, 0, said)
        numbers = self.d / "out" / "usage-2026-11-30_2026-11-30.csv"
        words = self.d / "out" / usage.WORDS / "questions-2026-11-30_2026-11-30.csv"
        for p in (numbers, words):
            self.assertTrue(p.read_bytes().startswith(b"\xef\xbb\xbf"), p.name)
        with open(words, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], list(usage.QUESTION_COLUMNS))
        self.assertEqual([r[2] for r in rows[1:]], ['\'=HYPERLINK("http://x","y")', "第一行\n第二行，有逗號"])
        self.assertEqual(rows[1][3], "畫面回覆1")  # the reply as the page showed it
        text = numbers.read_text("utf-8-sig")
        with open(numbers, encoding="utf-8-sig", newline="") as f:
            table = list(csv.reader(f))
        self.assertEqual(table[1][2:4], ["1", "1"])  # not 1/1, which Excel turns into a date
        under = [r[0] for r in table[table.index([]):] if r]
        self.assertTrue(any("工程師" in x and usage.PERSON in x and "關機" in x for x in under), under)
        for word in ("HYPERLINK", "第二行", "畫面回覆", "c1"):
            self.assertNotIn(word, text)
        self.assertNotIn("第二行", said)

    def test_the_command_refuses_without_a_customer_list_and_inside_git(self):
        self.ask(0)
        self.roster.unlink()
        code, said = self.run_cli("--out", str(self.d / "out"))
        self.assertEqual((code, (self.d / "out").exists()), (2, False), said)
        self.roster.write_text("username,display_name,role\nc1,客一,\n", "utf-8")
        code, said = self.run_cli("--out", str(REPO / "reports-of-customers"))
        self.assertEqual((code, (REPO / "reports-of-customers").exists()), (2, False), said)

    def test_a_restored_backup_still_knows_the_hours(self):
        self.up(("boot", 0, 8), ("shutdown", 0, 18))
        self.ask(0)
        ops.restore(ops.backup(self.cfg, t(0, 23)), self.d / "copy")
        self.assertEqual([json.loads(x)["event"] for x in (self.d / "copy" / "run" / ops.UPTIME).read_text("utf-8").splitlines()],
                         ["boot", "shutdown"])


if __name__ == "__main__":
    unittest.main()
