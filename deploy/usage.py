"""The weekly report on use and effect, for a manager, and the list of questions behind it, for the operator. Read from a copy
of the state folder (deploy.ops restore <tar> <folder>) or of its logs/; nothing is sent, nothing in the copy is changed.

  python -m deploy.usage --state COPY --customers customers.csv --out FOLDER [--price US$_PER_HOUR] [--from D] [--to D]
                         [--manifest dexrag-<time>.manifest.json]   the file next to the tar: it says when the backup was made

  FOLDER/usage-<from>_<to>.csv                       numbers only: the whole range, each week (Monday first), each Taiwan day
  FOLDER/customer-words/questions-<from>_<to>.csv    one line per question, with the customers' words

customers.csv is the list the accounts were made from (cloudtrial/make_accounts.sh: username,display_name,role). Only its accounts
with the role empty or `staff` are customers; every other account is left out, and how many were is said. What the files do not
tell is UNKNOWN: a day with a log file missing, hours without run/uptime.jsonl or without a shutdown line, a cost without a rate.
The nightly backup is made while the host is on, so the hours of its last day are known only with --manifest.
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import io
import json
import sys
from pathlib import Path

from deploy import logstore, ops
from deploy.config import TZ, Config, inside_git_tree, sha256_file

UNKNOWN, NONE = "UNKNOWN", "-"  # not in the files / nothing to work it out from (no question that day)
WORDS = "customer-words"

ANSWERED, ASKED_BACK, NOT_FOUND, PERSON, FAILED, SMALL_TALK, GONE = STATES = (
    "有回答", "反問客人", "找不到資料", "須由人處理", "系統沒答成", "招呼、離題等", "狀態不明")
SHOWN = {kind: state for state, kinds in {  # what the page showed (desk.py, `desk` of the reply)
    ANSWERED: "answer confirmed", ASKED_BACK: "model detail", NOT_FOUND: "notfound",
    PERSON: "engineer highrisk sales human danger complaint",
    SMALL_TALK: "hello thanks offtopic unclear nomodel about translate"}.items() for kind in kinds.split()}
BY_OUTCOME = {"answer": ANSWERED, "clarify": ASKED_BACK, "business": PERSON}  # a record without the page: erased, or no service desk

PERIOD, DATES, DAYS, SPAN, CUSTOMERS, QUESTIONS, TALKS = "期間", "日期", "有紀錄的天數", "期間的天數", "提問的客人數", "問題數", "對話數"
HANDED, UP, DOWN, HALF, P95 = "客人送出轉真人", "讚", "倒讚", "回答秒數（一半的題目以內）", "回答秒數（95% 的題目以內）"
HOURS, COST, EACH = "主機開機小時", "主機費用（美元）", "平均每題費用（美元）"
COLUMNS = (PERIOD, DATES, DAYS, SPAN, CUSTOMERS, QUESTIONS, TALKS, *STATES, HANDED, UP, DOWN, HALF, P95, HOURS, COST, EACH)
QUESTION_COLUMNS = ("時間（台灣）", "帳號", "客人的問題", "系統的回覆", "狀態", "評價", "轉真人")


def customers(p: Path) -> set[str]:
    with open(p, encoding="utf-8-sig", newline="") as f:
        rows = [{k: (v or "").strip() for k, v in r.items() if isinstance(k, str) and not isinstance(v, list)} for r in csv.DictReader(f)]
    return {r["username"] for r in rows if r.get("username") and r.get("role", "") in ("", "staff")}


def _local(t: dt.datetime) -> str:
    return t.astimezone(TZ).date().isoformat()


def _read(cfg: Config) -> tuple[list[dict], dt.datetime, set[str]]:
    """(records, the last moment the files tell of, the days whose log is complete). Each file names the one before it, so the days
    between two linked files had no question; the days before a missing file are not known."""
    recs, whole, prev = [], set(), None
    for sg in logstore.segments(cfg.logs):
        rs = logstore.read_records(sg.path)[0]
        if not rs:
            continue
        recs += rs
        if prev and rs[0].get("prev_segment") == prev[0]:
            whole |= set(ops._days(prev[1], sg.date)[1:])
        else:
            whole.discard(str(rs[0].get("prev_segment"))[:10])  # the missing file's day
            (whole.add if rs[0]["segment"].endswith(".s1") else whole.discard)(sg.date)
        prev = rs[0]["segment"], sg.date
    if prev is None:
        raise ValueError(f"找不到紀錄檔：{cfg.logs}")
    as_of = max([ops._ts(x[k]) for x in recs for k in ("ts", "ts_start", "ts_end") if x.get(k)] + [t for t, _ in ops.uptime_events(cfg)])
    if prev[1] in whole:
        whole |= set(ops._days(prev[1], _local(as_of)))
    return recs, as_of, whole


def _made(cfg: Config, manifest: Path) -> dt.datetime | None:
    """When the backup behind this copy was made. A manifest that does not know the copy's newest files is of another backup."""
    man = json.loads(manifest.read_text("utf-8"))
    newest = cfg.run / ops.UPTIME, logstore.segments(cfg.logs)[-1].path
    if any(p.exists() and sha256_file(p) not in man.get("files", {}).values() for p in newest):
        raise ValueError(f"這個 manifest 不是這份備份的：{manifest}")
    return ops._ts(man["created"]) if man.get("created") else None


def _hours(cfg: Config, as_of: dt.datetime, made: dt.datetime | None) -> dict[str, float]:
    """Hours the host was on, for the days run/uptime.jsonl tells them: not from a boot whose shutdown line is missing to the next,
    and not the last day of a host still on, unless it is known when the backup was made."""
    lost, first, on = set(), None, None
    for t, event in ops.uptime_events(cfg):
        if event == "boot":
            first = first or t
            lost |= set(ops._days(_local(on), _local(t))) if on else set()
            on = t
        elif event == "shutdown":
            on = None
    if on and made:
        as_of = max(as_of, made)
    elif on:
        lost.add(_local(as_of))
    h = ops._hours_by_day(ops.uptime_intervals(cfg, as_of)[0])
    return {d: h.get(d, 0.0) for d in ops._days(_local(first), _local(as_of)) if d not in lost} if first else {}


def _state(x: dict) -> str:
    if x.get("status") != "ok":
        return FAILED
    page = x["view"]["body"].get("desk") if isinstance(x.get("view"), dict) else None
    return SHOWN.get(page, GONE) if page else BY_OUTCOME.get(x.get("outcome"), GONE)


def _reply(x: dict) -> str | None:
    page = x["view"]["body"] if isinstance(x.get("view"), dict) else {}
    return page.get("text") or x.get("reply") or page.get("message")


def _row(period: str, dates: str, days: list[str], whole: set[str], q: list[dict], votes: dict, handed: set[str], hours: dict,
         price: float | None) -> dict:
    known = whole & set(days)
    row = dict.fromkeys(COLUMNS, UNKNOWN) | {PERIOD: period, DATES: dates, DAYS: len(known), SPAN: len(days)}
    if not known:
        return row
    b = ops._bucket(known, q, votes, {}, hours, None, None, price, None)
    qs = [x for x in q if x["_day"] in known]
    talks = {x.get("conversation_id") for x in qs if x.get("status") == "ok"}
    states = collections.Counter(_state(x) for x in qs)
    took = [ms for x in qs if x.get("status") == "ok" and x.get("outcome") != "desk"
            and isinstance(ms := (x.get("latency_ms") or {}).get("total_ms"), (int, float))]
    row |= {CUSTOMERS: b["users"], QUESTIONS: b["questions"], HANDED: sum(x["request_id"] in handed for x in qs),
            UP: b["feedback_up"], DOWN: b["feedback_down"]} | {s: states[s] for s in STATES}
    row |= {k: round(ops._pctl(took, p) / 1000, 1) if took else NONE for k, p in ((HALF, .5), (P95, .95))}
    if None not in talks:
        row[TALKS] = len({x["conversation_id"] for x in qs if x.get("conversation_id")})
    if known <= hours.keys():
        row[HOURS] = b["uptime_h"]
        if price is not None:
            row |= {COST: b["cost_usd"], EACH: b["cost_per_question_usd"] if qs else NONE}
    return row


def report(cfg: Config, roster: Path, price: float | None = None, start: str | None = None, end: str | None = None,
           manifest: Path | None = None) -> dict:
    who = customers(roster)
    if not who:
        raise ValueError(f"客人名單裡沒有客人帳號：{roster}")
    recs, as_of, whole = _read(cfg)
    start, end = start or min(whole, default=_local(as_of)), end or _local(as_of)
    if start > end:
        raise ValueError(f"開始日期 {start} 晚於結束日期 {end}")
    every, votes, tickets = ops._log_events(recs)
    every = [x for x in every if start <= x["_day"] <= end]
    q = sorted((x for x in every if x["user"].get("username") in who), key=lambda x: x.get("ts_start") or x["ts"])
    ids = {x["request_id"] for x in q}
    votes = {rid: v for rid, v in votes.items() if rid in ids}
    args = whole, q, votes, set(tickets), _hours(cfg, as_of, _made(cfg, manifest) if manifest else None), price
    days = ops._days(start, end)
    short = lambda d: d[5:].replace("-", "/")  # noqa: E731
    rows = [_row("合計", f"{start} 到 {end}", days, *args)]
    rows += [_row(k, f"{short(v[0])} 到 {short(v[-1])}", v, *args) for k, v in ops._weeks(days).items()]
    rows += [_row(d, "週" + "一二三四五六日"[dt.date.fromisoformat(d).weekday()], [d], *args) for d in days]
    say = lambda v: "（已依要求刪除）" if v == logstore.REDACTED else ops._cell(v)  # noqa: E731
    lines = [[ops._ts(x.get("ts_start") or x["ts"]).astimezone(TZ).strftime("%Y-%m-%d %H:%M"), ops._cell(x["user"]["username"]),
              say(x.get("question")), say(_reply(x)), _state(x), {"up": "讚", "down": "倒讚"}.get(votes.get(x["request_id"], {}).get("rating"), ""),
              "是" if x["request_id"] in tickets else ""] for x in q]
    left_out = collections.Counter(x["user"].get("username") for x in every if x["user"].get("username") not in who)
    return {"from": start, "to": end, "as_of": as_of, "customers": len(who), "price": price, "rows": rows, "questions": lines,
            "left_out": dict(left_out)}


def notes(rep: dict) -> list[str]:
    left = rep["left_out"]
    return [
        f"紀錄到 {rep['as_of'].astimezone(TZ):%Y-%m-%d %H:%M}（台灣時間）為止。",
        f"只算客人名單上的 {rep['customers']} 個帳號；名單以外有 {len(left)} 個帳號、{sum(left.values())} 題，沒有算進來。",
        f"{UNKNOWN}：手上的紀錄看不出來，沒有推估。{NONE}：沒有題目可以算。",
        "有紀錄的天數：其他欄位只算這幾天。",
        "問題數等於後面七種狀態相加；空白或太長而沒有受理的輸入不算。",
        f"{ANSWERED}：系統給了答案，不代表答案正確。{NOT_FOUND}：系統沒有找到，不代表手冊沒有寫。",
        f"{PERSON}：系統請客人找人處理。{HANDED}：客人真的送出的件數，不分題目是哪一種狀態。",
        f"頁面回答要由工程師判斷的題目也算在「{PERSON}」，其中可能有手冊沒有寫到的內容；主機關機時中斷的題目不在表裡。",
        f"{FAILED}：系統忙碌、逾時、出錯或暫停服務。{GONE}：內容已依要求刪除，或紀錄沒有寫明。",
        "讚、倒讚：每一題只算最後一次評價，算在提問那一天。",
        "回答秒數：不含招呼、離題與系統沒答成的題目。",
        ("主機費用：沒有給每小時單價。" if rep["price"] is None else
         f"主機費用：開機小時乘以每小時 {rep['price']:g} 美元；不含硬碟與網路，不是帳單。") + "整台主機的開機時間都算，包含沒有人提問的時候。"]


def _csv(rows: list) -> bytes:
    buf = io.StringIO()
    csv.writer(buf).writerows(rows)
    return buf.getvalue().encode("utf-8-sig")  # with the mark that makes Excel read it as UTF-8


def write(rep: dict, out: Path) -> list[Path]:
    span = f"{rep['from']}_{rep['to']}.csv"
    numbers, words = out / f"usage-{span}", out / WORDS / f"questions-{span}"
    out.mkdir(parents=True, exist_ok=True)
    words.parent.mkdir(mode=0o700, exist_ok=True)
    numbers.write_bytes(_csv([COLUMNS, *([r[c] for c in COLUMNS] for r in rep["rows"]), [], *([n] for n in notes(rep))]))
    words.write_bytes(_csv([QUESTION_COLUMNS, *rep["questions"]]))
    return [numbers, words]


def main(argv: list[str] | None = None) -> int:
    day = lambda s: dt.date.fromisoformat(s).isoformat()  # noqa: E731
    ap = argparse.ArgumentParser(prog="python -m deploy.usage")
    ap.add_argument("--state", type=Path, required=True)
    ap.add_argument("--customers", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--price", type=float)
    ap.add_argument("--from", dest="start", type=day)
    ap.add_argument("--to", dest="end", type=day)
    ap.add_argument("--manifest", type=Path)
    a = ap.parse_args(argv)
    try:
        if inside_git_tree(a.out):
            raise ValueError(f"輸出資料夾在 git 裡面，不能放客人的資料：{a.out}")
        rep = report(Config(state=a.state), a.customers, a.price, a.start, a.end, a.manifest)
        numbers, words = write(rep, a.out)
    except UnicodeDecodeError:
        print("讀不懂客人名單：請在 Excel 另存成「CSV UTF-8」。", file=sys.stderr)
        return 2
    except (ValueError, OSError) as e:  # OSError: no such list, or the last report is still open in Excel
        print(f"沒有產生報表：{e}", file=sys.stderr)
        return 2
    print(f"給主管看的數字：{numbers}\n客人的問題與回覆（含客人原文，不要轉寄）：{words}")
    if rep["left_out"]:
        print("沒有算進來的帳號（題數）：" + "、".join(f"{u}（{n}）" for u, n in sorted(rep["left_out"].items(), key=str)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
