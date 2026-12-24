#!/usr/bin/env python3
"""Acceptance run against the demo service (demo_up.sh; http://127.0.0.1:8810): asks, stores every reply as it comes, reports.

  accept.py accounts                                      GPU host (docs/briefs/2026-12-23/host-run.md): sets up accept1-4, prints their login file
  accept.py run --out DIR --until HH:MM [--parts P,P]     laptop. The same command again goes on where it stopped
  accept.py report --out DIR --old RECORDS                laptop, no network: DIR/report.md and DIR/report.json

Parts: probe (50 questions, 2 accounts at once), pairs (20 questions in 3 spellings, 2 accounts, never
two spellings of one question at once), four (the 50, 4 accounts).
Every question starts a conversation of its own; one with `after` asks that first, in the same conversation, as the page does.
DIR/<part>.jsonl gets one line per question. A question without an HTTP answer (tunnel down, timeout) or refused for want of a
login (401) is asked again by the next run; every other answer counts, a 500 too (--retry-failed asks those again as well; the
earlier lines stay). From RESERVE_S before --until no question is sent. Exit 1: questions are left.
--until is the next time the clock in Taiwan shows it, with the limits of demo_up.sh: 6 hours ahead, not across 22:00.
The report puts things side by side and lists differences. It does not say what is right.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import http.client
import http.cookiejar
import json
import os
import re
import statistics
import sys
import threading
import time
import unicodedata
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DEXRAG_MVP", "3")  # the registry of corpus_v3 (report: which product a question names)
from deploy import load  # noqa: E402

DEMO = Path("C:/data/Dexmart/rag/gpu_job/sys1/demo")
PROBE = [DEMO / "probe-drives.jsonl", DEMO / "probe-protocol.jsonl"]
PAIRS = [Path("C:/data/tmp/dx/sys1/tmp-case/host-pairs.jsonl")]
PARTS = {"probe": 2, "pairs": 2, "four": 4}  # accounts asking at once
TW = dt.timezone(dt.timedelta(hours=8))
RESERVE_S = 300
TIMEOUT_S = 280  # the service gives up at 250 s (budget 240 + 10), and the last question still ends before --until
# 32d5961 has no field in the log. up3.log and up4.log deployed it, and nothing else, from 15:11 on 2026-12-21; this is the
# release_id of every record since then
OLD_COMMIT, OLD_RELEASE = "32d5961", "c31a5801b978"
HOST_ACCOUNTS = [f"accept{i}" for i in range(1, 5)]


def rows(p: Path) -> tuple[list[dict], int]:
    """The lines of a .jsonl file and how many could not be read (a run stopped inside a write)."""
    out, bad = [], 0
    for line in p.read_text("utf-8").splitlines() if p.exists() else []:
        try:
            out += [json.loads(line)] if line.strip() else []
        except ValueError:
            bad += 1
    return out, bad


def tasks(part: str, a) -> list[dict]:
    out = []
    for f in a.pairs if part == "pairs" else a.probe:
        got, bad = rows(f)
        if bad or not got:
            raise SystemExit(f"accept: {f}: missing, empty or not readable")
        out += [q | {"key": "/".join(x for x in (q["id"], q.get("variant")) if x)} for q in got]
    if len({t["key"] for t in out}) != len(out):
        raise SystemExit(f"accept: {part}: a question id is there twice")
    return out


def has_result(r: dict) -> bool:
    return r["http"] not in (0, 401)


def final(part: str, todo: list[dict], out: Path) -> tuple[dict[str, dict], list[dict]]:
    """key -> the last line with a result, else the last line; and the attempts beside it: every line without a result, and
    every error that a later line took the place of. A line whose question text is no longer the file's is another question's."""
    text, got, beside = {t["key"]: t["question"] for t in todo}, {}, []
    for r in rows(out / f"{part}.jsonl")[0]:
        if text.get(r["key"]) != r["question"]:
            continue
        if not has_result(r):
            beside.append(r)
        if has_result(r) or not has_result(got.get(r["key"], r)):
            was = got.get(r["key"])
            if was and has_result(was) and was["http"] != 200:
                beside.append(was)
            got[r["key"]] = r
    return got, beside


# --- run ---
class LoginFailed(Exception):
    pass


class Account:
    def __init__(self, url: str, label: str, name: str, password: str, timeout: float):
        self.url, self.label, self.timeout, self._who = url, label, timeout, (name, password)
        self.login()

    def login(self) -> None:
        c = load.Client(self.url, None, timeout=self.timeout)
        # the cookies are Secure; a browser accepts them from http://127.0.0.1 as well (demo_bridge.check)
        jar = http.cookiejar.CookieJar(http.cookiejar.DefaultCookiePolicy(secure_protocols=("http", "https")))
        c.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(jar))
        try:
            load.login(c, *self._who)
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError) as e:
            raise LoginFailed(f"{self.label}: no login ({type(e).__name__})") from None
        self.c = c

    def post(self, payload: dict) -> dict:
        """http 0: no HTTP answer. A session that has ended is opened again once."""
        t0, r, error = time.time(), None, None
        try:
            r = self.c.post("/api/ask", json=payload)
            if r.status_code == 401:
                self.login()
                r = self.c.post("/api/ask", json=payload)
        except LoginFailed:
            error = "login"
        except (OSError, http.client.HTTPException) as e:
            r = None
            why = getattr(e, "reason", None)
            error = "timeout" if isinstance(e, TimeoutError) or isinstance(why, TimeoutError) else type(why if isinstance(why, Exception) else e).__name__
        try:
            body = r.json() if r else None
        except ValueError:
            body = {"not_json": r.text[:2000]}
        t1 = time.time()
        return {"http": r.status_code if r else 0, "error": error, "body": body, "started": round(t0, 3), "ended": round(t1, 3),
                "wall_s": round(t1 - t0, 3)}

    def ask(self, q: dict) -> dict:
        row = {k: q[k] for k in ("key", "id", "variant", "question", "after") if q.get(k)} | {"account": self.label}
        more = {}
        if q.get("after"):
            first = self.post({"question": q["after"]})
            row["first"] = {"question": q["after"]} | first
            b = first["body"] if isinstance(first["body"], dict) else {}
            if first["http"] != 200:
                return row | {k: first[k] for k in ("http", "body", "started", "ended", "wall_s")} | {"error": first["error"] or "first question failed"}
            state = b.get("state") if isinstance(b.get("state"), dict) else {}
            more = {k: v for k, v in (("conversation_id", b.get("conversation_id")), ("state", state if state.get("pending") else None)) if v}
        return row | self.post({"question": q["question"]} | more)


def clock(ts: float) -> str:
    return dt.datetime.fromtimestamp(ts, TW).strftime("%H:%M:%S")


def run_part(part: str, todo: list[dict], accounts: list[Account], out: Path, stop_at: float) -> None:
    lock, left, asking, total, n = threading.Lock(), list(todo), set(), len(todo), 0
    f = out / f"{part}.jsonl"
    if f.exists() and f.read_bytes()[-1:] not in (b"", b"\n"):  # stopped inside a write: the next line starts on its own
        with open(f, "ab") as g:
            g.write(b"\n")

    def user(acc: Account) -> None:
        nonlocal n
        while time.time() < stop_at:
            with lock:
                if not left:
                    return
                # never two spellings of one question at once: a mix-up between them would be the hardest to see
                q = next((t for t in left if t["id"] not in asking), None)
                if q:
                    left.remove(q)
                    asking.add(q["id"])
            if q is None:
                time.sleep(0.1)
                continue
            r = acc.ask(q)
            r = {"part": part} | r | {"at": clock(r["ended"])}
            with lock:
                asking.discard(q["id"])
                with open(f, "a", encoding="utf-8", newline="\n") as g:
                    g.write(json.dumps(r, ensure_ascii=False) + "\n")
                n += 1
                said = r["body"].get("status") if isinstance(r["body"], dict) else None
                print(f"{r['at']} {part} {n}/{total} {r['key']}: http {r['http']}, {r['error'] or said}, {r['wall_s']:.1f} s", flush=True)
            if r["error"] == "login":
                print(f"accept: {acc.label} cannot log in again and stops", flush=True)
                return
    th = [threading.Thread(target=user, args=(x,), daemon=True) for x in accounts]
    for t in th:
        t.start()
    while any(t.is_alive() for t in th):  # short joins: Ctrl-C works on Windows
        for t in th:
            t.join(0.2)


def read_logins(p: Path) -> list[tuple[str, str]]:
    """Every account of a file in the format of demo/login.txt (`帳號: `, `密碼: `, one pair after the other)."""
    got = [x.split(": ", 1) for x in p.read_text("utf-8").splitlines() if ": " in x] if p.exists() else []
    return list(zip([v for k, v in got if k == "帳號"], [v for k, v in got if k == "密碼"]))


def stop_time(until: str, now: float | None = None) -> float:
    """RESERVE_S before the next `until` in Taiwan; the rule is minutes_left in demo_up.sh."""
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", until):
        raise SystemExit("accept: --until HH:MM (Taiwan time)")
    now = time.time() if now is None else now
    h, m = map(int, until.split(":"))
    day = (now + 8 * 3600) % 86400  # seconds since midnight in Taiwan
    ahead = (h * 3600 + m * 60 - day) % 86400
    if ahead > 6 * 3600:
        raise SystemExit(f"accept: the next {until} in Taiwan is more than 6 hours away (a time already past counts as tomorrow's)")
    if ahead > ((22 * 3600 - day) % 86400 or 86400) - 600:
        raise SystemExit(f"accept: {until} is after 21:50, and the host's schedule stops it at 22:00")
    return now + ahead - RESERVE_S


def run(a) -> int:
    if not re.fullmatch(r"http://127\.0\.0\.1:\d+", a.url):
        raise SystemExit("accept: --url must be http://127.0.0.1:PORT")
    stop_at = stop_time(a.until)
    work = {}
    for part in a.parts:
        todo = tasks(part, a)
        got, _ = final(part, todo, a.out)
        work[part] = [t for t in todo if not (t["key"] in got and has_result(got[t["key"]]) and not (a.retry_failed and got[t["key"]]["http"] != 200))]
        print(f"accept: {part}: {len(work[part])} of {len(todo)} questions to ask", flush=True)
    need = max((PARTS[p] for p, t in work.items() if t), default=0)
    if need and time.time() >= stop_at:
        print(f"accept: no question is sent after {clock(stop_at)}")
        return 1
    who = read_logins(a.login)
    if len(who) < need:
        raise SystemExit(f"accept: {a.login} has {len(who)} accounts, {need} are needed (accept.py accounts, on the host)")
    a.out.mkdir(parents=True, exist_ok=True)
    try:
        accounts = [Account(a.url, f"a{i}", *w, a.timeout) for i, w in enumerate(who[:need], 1)]
    except LoginFailed as e:
        raise SystemExit(f"accept: {e}") from None
    left = 0
    for part, todo in work.items():
        if todo:
            t0 = time.time()
            run_part(part, todo, accounts[:PARTS[part]], a.out, stop_at)
            got, _ = final(part, todo, a.out)
            miss = [t["key"] for t in todo if not has_result(got.get(t["key"], {"http": 0}))]
            left += len(miss)
            print(f"accept: {part}: {(time.time() - t0) / 60:.1f} min, {len(miss)} without a result", flush=True)
    print(f"accept: {'run the same command again for the questions that are left' if left else 'complete'}; {a.out}")
    return int(left > 0)


# --- report ---
def norm(s) -> str:
    return " ".join(unicodedata.normalize("NFKC", str(s or "")).casefold().split())


def cites(claims) -> set[tuple]:
    return {(c.get("doc_id"), tuple(c.get("pages") or ()), norm(c.get("quote"))) for c in claims or []}


# a number (with its unit) or a code: 24, -22500, 15a, 02-14, 6083h, OMS2C, 0xA, and hex digits that end in h (FFFFh)
VALUE = re.compile(r"(?<![a-z0-9])[-+±]?(?:(?=[a-z]*\d)[a-z0-9]+(?:[.,/_-][a-z0-9]+)*(?:%|°c|k?ω)?|[a-f]+h(?![a-z0-9]))")
UNIT = re.compile(r"(?<=\d) (?=(?:%|°c|k?ω|(?:[mk]?v|v[da]c|[mk]?a|[mk]?w|[mkg]?hz|[kmg]?bps|rpm|[mμ]?s|sec|k?g|[mcμ]?m|nm|mh|mbit/s|kbit/s)(?![a-z0-9])))")


def values(claims) -> set[str]:
    return {v for c in claims or [] for v in VALUE.findall(UNIT.sub("", norm(c.get("text")).replace("−", "-")))}


def state(status, route) -> str:
    return "business" if route == "business" else f"{status} ({route})" if route else str(status)


def seen(r: dict) -> dict:
    """What a stored line says, in the shape the comparisons use."""
    b = r["body"] if isinstance(r["body"], dict) else {}
    s = state(b.get("status"), b.get("route")) if b.get("status") else r["error"] or f"http {r['http']}"
    return {"state": s, "claims": b.get("claims") or [], "reply": b.get("reply") or b.get("message") or "", "seconds": r["wall_s"], "http": r["http"]}


def old_answers(records: Path, release: str) -> dict[str, dict]:
    """question -> its last answer in the request log, from `release` when there is one (else from any, and it says so)."""
    by = collections.defaultdict(list)
    files = sorted(records.rglob("req-*.jsonl"))
    if not files:
        raise SystemExit(f"accept: no req-*.jsonl under {records}")
    for f in files:
        for r in rows(f)[0]:
            if r.get("kind") == "request" and r.get("status") == "ok":
                by[r["question"]].append(r)
    out = {}
    for q, rs in by.items():
        rs.sort(key=lambda r: r["ts_start"])
        mine = [r for r in rs if str(r.get("release_id")).startswith(release)]
        r, all_ = (mine or rs)[-1], mine or rs
        states = [state(x["outcome"], x.get("route_kind")) for x in all_]
        out[q] = {"state": states[-1], "claims": r.get("claims") or [], "reply": r.get("reply") or "", "seconds": round(r["latency_ms"]["total_ms"] / 1000, 1),
                  "ts": r["ts_start"], "release_found": bool(mine), "times_asked": len(all_), "earlier_states": sorted(set(states) - {states[-1]})}
    return out


def differs(a: dict, b: dict) -> list[str]:
    return [w for w, x, y in (("state", a["state"], b["state"]), ("citations", cites(a["claims"]), cites(b["claims"]))) if x != y]


def pair_diff(a: dict, b: dict) -> dict:
    """b against a; letter case never counts. `text` alone: the same state, values and citations in other words."""
    d = {}
    if a["state"] != b["state"]:
        d["state"] = [a["state"], b["state"]]
    for name, f in (("values", values), ("citations", cites)):
        x, y = f(a["claims"]), f(b["claims"])
        if x != y:
            d[name] = {"only_first": sorted(x - y, key=str), "only_second": sorted(y - x, key=str)}
    if not d and norm(a["reply"]) != norm(b["reply"]):
        d["text"] = [a["reply"], b["reply"]]
    return d


class Products:
    """The products a text names and a manual belongs to: the service's own rules and registry (no index is read)."""

    def __init__(self):
        import retrieve
        import scope
        self.route, self.protocol = retrieve.Analyzer(retrieve.DEFAULT).route, scope.PROTOCOL_FAMILIES
        self.docs = retrieve.doc_products()

    def named(self, *texts) -> set[str]:
        return {f for t in texts if t for f in self.route(t)} - self.protocol

    def answered(self, claims) -> set[str]:
        return ({self.docs.get(c.get("doc_id")) for c in claims} - {None} - self.protocol) | self.named(*(c.get("text") for c in claims))


def mixups(got: dict[str, dict], names: Products, reference) -> tuple[list[dict], list[dict]]:
    """(suspects, rewritten questions). A suspect: no request id, a reply to another question, or a product in the answer that
    another question asked at the same time names and this one does not. reference(key): the claims of the same question
    elsewhere; when they show that product too, the other question is not the likely cause.
    The service gives back a question without a conversation before it as it came, letter case and width too (demo/server.py
    resolve_followup_question): any other text is a suspect, `dev` for `DEV` as well. Only a question asked after a first one
    may come back longer (asked.follow_up), with the words sent in it as they were."""
    bad, rewritten, ok = [], [], [r for r in got.values() if r["http"] == 200 and isinstance(r["body"], dict)]
    asked = {r["key"]: names.named(r["question"], r.get("after")) for r in got.values()}
    start = {r["key"]: (r.get("first") or r)["started"] for r in got.values()}
    for r in ok:
        for q, b in [(r["question"], r["body"])] + ([(r["after"], r["first"]["body"])] if r.get("first") else []):
            back = str(b.get("question"))
            if not b.get("request_id"):
                bad.append({"key": r["key"], "why": "no request_id"})
            if back.strip() != q.strip():
                led = r.get("first") and b is r["body"]
                (rewritten if led and q.strip() in back else bad).append({"key": r["key"], "why": "question", "sent": q, "returned": back})
        foreign = names.answered(r["body"].get("claims") or []) - asked[r["key"]]
        for o in got.values() if foreign else []:
            both = o["account"] != r["account"] and start[r["key"]] < o["ended"] and start[o["key"]] < r["ended"]
            if both and (x := foreign & asked[o["key"]]):
                bad.append({"key": r["key"], "why": "product", "products": sorted(x), "other": o["key"],
                            "also_in_reference": x <= names.answered(reference(r["key"]))})
    return bad, rewritten


def numbers(todo: list[dict], got: dict[str, dict], beside: list[dict]) -> dict:
    ok = [r["wall_s"] for r in got.values() if r["http"] == 200]
    said = {k: seen(r)["state"] for k, r in got.items()}
    return {"questions": len(todo), "answered_200": len(ok), "missing": [t["key"] for t in todo if t["key"] not in got],
            "not_200": {k: f"{r['http']} {said[k]}" for k, r in got.items() if r["http"] != 200},
            "error_internal": [k for k, r in got.items() if r["http"] == 500 or said[k] == "error_internal"],
            "attempts_without_result": sum(not has_result(r) for r in beside),
            "errors_asked_again": [f"{r['key']} {r['http']} {seen(r)['state']}" for r in beside if has_result(r)], "median_s": round(statistics.median(ok), 1) if ok else None,
            "p95_s": round(load.pct(ok, .95), 1) if ok else None, "not_in_seconds": len(todo) - len(ok), "max_s": round(max(ok), 1) if ok else None}


def build(a) -> dict:
    todo = {p: tasks(p, a) for p in PARTS}
    data = {p: final(p, t, a.out) for p, t in todo.items()}
    got, names = {p: d[0] for p, d in data.items()}, Products()
    old = old_answers(a.old, a.old_release)
    nothing = {"state": None, "claims": [], "reply": ""}
    view = {p: {k: seen(r) for k, r in g.items()} for p, g in got.items()}

    def usable(part: str, key: str) -> dict | None:
        return view[part][key] if got[part].get(key, {}).get("http") == 200 else None

    probe = []
    for t in todo["probe"]:
        new, was = view["probe"].get(t["key"]), old.get(t["question"])
        probe.append({"key": t["key"], "question": t["question"], "after": t.get("after"), "kind": t.get("kind"), "expect": t.get("expect"),
                      "manual": t.get("manual"), "page": t.get("page"), "old": was, "new": new,
                      "changed": differs(was, new) if was and new else None})
    pairs, by = [], collections.defaultdict(dict)
    for t in todo["pairs"]:
        by[t["id"]][t["variant"]] = t
    for i, v in by.items():
        base = usable("pairs", v["original"]["key"])
        diff = {x: pair_diff(base, o) if base and (o := usable("pairs", t["key"])) else None for x, t in v.items() if x != "original"}
        pairs.append({"id": i, "question": v["original"]["question"], "diff": diff,
                      "result": "not compared" if None in diff.values() else "same" if not any(diff.values())
                      else "text only" if all(set(d) <= {"text"} for d in diff.values()) else "different"})
    four = []
    for t in todo["four"]:
        x, y = usable("probe", t["key"]), usable("four", t["key"])
        four.append({"key": t["key"], "question": t["question"], "changed": differs(x, y) if x and y else None,
                     "probe": x and x["state"], "four": y and y["state"]})
    variants = {t["key"]: [o["key"] for o in by[t["id"]].values() if o is not t] for t in todo["pairs"]}
    text = {t["key"]: t["question"] for t in todo["probe"]}
    refs = {"probe": lambda k: old.get(text[k], nothing)["claims"], "four": lambda k: view["probe"].get(k, nothing)["claims"],
            "pairs": lambda k: [c for o in variants[k] for c in view["pairs"].get(o, nothing)["claims"]]}
    mixed = {p: dict(zip(("suspects", "rewritten"), mixups(got[p], names, refs[p]))) for p in PARTS}
    releases = collections.Counter(r["body"].get("release_id") for g in got.values() for r in g.values() if r["http"] == 200 and isinstance(r["body"], dict))
    return {"parts": {p: numbers(todo[p], *data[p]) for p in PARTS}, "releases": dict(releases), "unreadable_lines": {p: rows(a.out / f"{p}.jsonl")[1] for p in PARTS},
            "old": {"records": str(a.old), "commit": OLD_COMMIT if a.old_release == OLD_RELEASE else None, "release_id": a.old_release,
                    "not_from_that_release": [t["key"] for t in todo["probe"] if t["question"] in old and not old[t["question"]]["release_found"]],
                    "not_in_records": [t["key"] for t in todo["probe"] if t["question"] not in old]},
            "probe": probe, "pairs": pairs, "four": four, "mixups": mixed}


def cell(s) -> str:
    return str("—" if s in (None, "", [], {}) else s).replace("\\", "\\\\").replace("|", "\\|").replace("\n", "<br>")


def shown(x: dict | None) -> str:
    if not x:
        return "沒有"
    refs = "\n".join(f"・{c.get('doc_id')} p.{'-'.join(str(p) for p in dict.fromkeys(c.get('pages') or []))}：{c.get('quote')}" for c in x["claims"])
    return f"【{x['state']}】{x['seconds']:.1f} 秒\n{x['reply']}" + (f"\n{refs}" if refs else "")


ZH = {"state": "狀態", "citations": "引用", "values": "數值", "text": "文字", "same": "一致", "text only": "只有文字不同", "different": "不一致",
      "not compared": "無法比對"}


def markdown(s: dict) -> str:
    j = lambda x: "、".join(x) or "無"  # noqa: E731
    md = ["# 主機驗收結果", "", "只整理差異，不判對錯。秒數由筆電端量，含通道時間；中位數、p95、最大只算 200 的回答，錯誤、逾時、缺漏的題不在內（看「未計入」）。", "",
          "| 部分 | 題數 | 有回答（200） | 缺漏 | 非 200 | 內部錯誤 | 沒收到回應的嘗試 | 中位數秒（只算 200） | p95 秒（只算 200） | 最大秒（只算 200） | 秒數未計入題數 |", "|" + "---|" * 11]
    for p, x in s["parts"].items():
        md.append(f"| {p} | {x['questions']} | {x['answered_200']} | {len(x['missing'])} | {len(x['not_200'])} | {len(x['error_internal'])} | "
                  f"{x['attempts_without_result']} | {cell(x['median_s'])} | {cell(x['p95_s'])} | {cell(x['max_s'])} | {x['not_in_seconds']} |")
    for p, x in s["parts"].items():
        for name, v in (("缺漏", j(x["missing"])), ("非 200", j([f"{k}（{e}）" for k, e in x["not_200"].items()])), ("內部錯誤", j(x["error_internal"])),
                        ("曾出錯、重問過", j(x["errors_asked_again"]))):
            md += [f"- {p} {name}：{v}"] if v != "無" else []
    md += ["", f"服務版本 release_id：{j([str(k)[:12] + f'（{n} 題）' for k, n in s['releases'].items()])}"]
    md += ["**不只一個版本，各題不能直接互相比較。**"] if len(s["releases"]) > 1 else []
    md += [f"讀不出來的列：{s['unreadable_lines']}"] if any(s["unreadable_lines"].values()) else []
    md += ["", "## 混題檢查", ""]
    for p, x in s["mixups"].items():
        for b in sorted(x["suspects"], key=lambda b: b.get("also_in_reference", False)):
            md.append(f"- {p} {b['key']}：" + {"no request_id": "回應沒有 request_id", "question": f"送出「{b.get('sent')}」，回應寫「{b.get('returned')}」",
                      "product": f"回答提到 {j(b.get('products', []))}，同時間的 {b.get('other')} 問的是它"
                                 + ("（同題在對照的回答裡也有，不像混題）" if b.get("also_in_reference") else "")}[b["why"]])
        md += [f"- {p} {b['key']}：伺服器改寫題目「{b['sent']}」→「{b['returned']}」（對得回）" for b in x["rewritten"]]
    md += ["- 沒有可疑題"] if not any(x["suspects"] for x in s["mixups"].values()) else []
    diff = [x for x in s["four"] if x["changed"]]
    md += ["", "## 4 人同時對 2 人同時（four 對 probe）", "", f"比對 {sum(x['changed'] is not None for x in s['four'])} 題，不同 {len(diff)} 題。", ""]
    md += ["| 題號 | 題目 | 不同處 | probe | four |", "|---|---|---|---|---|"] if diff else []
    md += [f"| {x['key']} | {cell(x['question'])} | {j([ZH[c] for c in x['changed']])} | {x['probe']} | {x['four']} |" for x in diff]
    n = collections.Counter(x["result"] for x in s["pairs"])
    md += ["", "## 大小寫（pairs）", "", f"{len(s['pairs'])} 組：" + "、".join(f"{ZH[k]} {v}" for k, v in n.items()) + "。", ""]
    bad = [x for x in s["pairs"] if x["result"] != "same"]
    md += ["| 題號 | 原題 | 結果 | 與原題不同處 |", "|---|---|---|---|"] if bad else []
    for x in bad:
        lines = []
        for v, d in x["diff"].items():
            lines += [f"{v}：無法比對"] if d is None else [f"{v} {ZH[k]}：" + (f"{e[0]} → {e[1]}" if isinstance(e, list) else
                                                      f"只在原題 {e['only_first']}；只在 {v} {e['only_second']}") for k, e in d.items()]
        md.append(f"| {x['id']} | {cell(x['question'])} | {ZH[x['result']]} | {cell(chr(10).join(lines))} |")
    o, ch = s["old"], [x["key"] for x in s["probe"] if x["changed"]]
    md += ["", "## 新舊回答（probe）", "", f"舊回答：{o['records']}，取 {'commit ' + o['commit'] + '，' if o['commit'] else ''}release {o['release_id']} 的最後一次"
           "（紀錄沒有 commit 欄，用部署紀錄對到 release_id）。", f"- 不是這一版，改取最後一次：{j(o['not_from_that_release'])}", f"- 舊紀錄沒有：{j(o['not_in_records'])}",
           f"- 狀態或引用改變 {len(ch)} 題：{j(ch)}", "", "| 題號 | 題目 | 預期 | 舊回答 | 新回答 | 改變 |", "|---|---|---|---|---|---|"]
    for x in s["probe"]:
        q = (f"（先問：{x['after']}）\n" if x["after"] else "") + x["question"]
        was = shown(x["old"]) + (f"\n（問過 {x['old']['times_asked']} 次，先前狀態：{j(x['old']['earlier_states'])}）" if x["old"] and x["old"]["earlier_states"] else "")
        md.append(f"| {x['key']} | {cell(q)} | {cell(x['expect'])} | {cell(was)} | {cell(shown(x['new']))} | "
                  f"{'無法比對' if x['changed'] is None else j([ZH[c] for c in x['changed']])} |")
    return "\n".join(md) + "\n"


def report(a) -> int:
    s = build(a)
    (a.out / "report.json").write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n", "utf-8")
    (a.out / "report.md").write_text(markdown(s), "utf-8")
    print(f"accept: {a.out / 'report.md'}")
    print(json.dumps({p: {k: v if not isinstance(v, (list, dict)) else len(v) for k, v in x.items()} for p, x in s["parts"].items()}, indent=1))
    return 0


# --- host ---
def accounts(a, session=None) -> int:
    """The demo's own way to make an account (gpu_prod1 ensure_user): added, or given a new password when the store has it."""
    if session is None:
        sys.path.insert(0, str(ROOT / "eval" / "sys1"))
        import demo_host
        session = demo_host.Demo(a.work, demo_host.G.Host(ROOT, a.work / "private"), 0, ROOT, Path(), Path())
    cr = session.creds()
    for i, u in enumerate(HOST_ACCOUNTS, 1):
        session.ensure_user(cr, u, f"Acceptance {i}", "staff", "L3")
    print("".join(f"帳號: {u}\n密碼: {cr[u]}\n" for u in HOST_ACCOUNTS), end="")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r, p, h = sub.add_parser("run"), sub.add_parser("report"), sub.add_parser("accounts")
    for x in (r, p):
        x.add_argument("--out", type=Path, required=True)
        x.add_argument("--probe", type=Path, nargs="+", default=PROBE)
        x.add_argument("--pairs", type=Path, nargs="+", default=PAIRS)
    r.add_argument("--until", required=True, metavar="HH:MM")
    r.add_argument("--parts", type=lambda s: s.split(","), default=list(PARTS))
    r.add_argument("--login", type=Path, default=DEMO / "accept-login.txt")
    r.add_argument("--url", default="http://127.0.0.1:8810")
    r.add_argument("--timeout", type=float, default=TIMEOUT_S)
    r.add_argument("--retry-failed", action="store_true")
    p.add_argument("--old", type=Path, required=True)
    p.add_argument("--old-release", default=OLD_RELEASE)
    h.add_argument("--work", type=Path, default=Path("/home/ubuntu/sys1demo/work"))
    a = ap.parse_args(argv)
    if a.cmd == "run" and (bad := set(a.parts) - set(PARTS)):
        raise SystemExit(f"accept: no such part: {', '.join(sorted(bad))}")
    return {"run": run, "report": report, "accounts": accounts}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
