"""Deploy-1 operations (items 9, 25, 26, 27, 35): dexrag-ctl.

  python3 -m deploy.ops tls --host NAME --ip A.B.C.D       local CA + server certificate (openssl), keys 0600
  python3 -m deploy.ops start-gate                         exit 0 when the worker may start now (window, iGPU, memory);
                                                           every refusal is appended to <state>/run/start-gate.log
  python3 -m deploy.ops stop                               dexrag-ctl stop: stop the worker at once (systemctl)
  python3 -m deploy.ops backup | restore <tar> <dir>       nightly tar + sha256 manifest, 35 days; restore drill
  python3 -m deploy.ops daily                              <state>/reports/daily-YYYY-MM-DD.txt (numbers + anchor line)
  python3 -m deploy.ops trial-report [--from D] [--to D] [--roster CSV]
                                                           Cloud-Trial-1 CT-10': <state>/reports/trial-report.{txt,json},
                                                           numbers only, rebuilt whole every run (--from: DEXRAG_TRIAL_START,
                                                           --to: yesterday, Taiwan days)
  python3 -m deploy.ops unanswered --date D                <state>/reports/unanswered-D.csv (0600, holds question text:
                                                           admin on the host only)
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import hashlib
import io
import json
import os
import statistics
import subprocess
import sys
import tarfile
from pathlib import Path

from deploy.config import TZ, Config, iso, sha256_file, utcnow, write_private

BACKUP_PARTS = ("logs", "packages", "users.json", "sessions.json", "audit_tiers.jsonl", "curation", "errata_candidates.jsonl",
                "reports", "tiers", "run/uptime.jsonl")  # the last one: a copy without it cannot tell the hours (deploy/usage.py)


# --- TLS (item 9) ------------------------------------------------------------------------------------------------------
def tls(cfg: Config, host: str, ip: str, days: int = 825) -> dict:
    d = cfg.state / "tls"
    d.mkdir(parents=True, exist_ok=True)
    os.chmod(d, 0o700)
    run = lambda *a: subprocess.run(a, check=True, capture_output=True)  # noqa: E731
    old = os.umask(0o077)
    try:
        if not (d / "ca.key").exists():
            run("openssl", "req", "-x509", "-newkey", "rsa:3072", "-nodes", "-keyout", str(d / "ca.key"), "-out", str(d / "ca.crt"),
                "-days", "3650", "-subj", "/CN=Dexmart RAG local CA", "-addext", "basicConstraints=critical,CA:TRUE",
                "-addext", "keyUsage=critical,keyCertSign,cRLSign")
        run("openssl", "req", "-newkey", "rsa:3072", "-nodes", "-keyout", str(d / "server.key"), "-out", str(d / "server.csr"),
            "-subj", f"/CN={host}")
        ext = d / "server.ext"
        ext.write_text(f"subjectAltName=DNS:{host},IP:{ip}\nbasicConstraints=CA:FALSE\nkeyUsage=digitalSignature,keyEncipherment\n"
                       "extendedKeyUsage=serverAuth\nauthorityKeyIdentifier=keyid\n")  # Python 3.13+ refuses a certificate without it
        run("openssl", "x509", "-req", "-in", str(d / "server.csr"), "-CA", str(d / "ca.crt"), "-CAkey", str(d / "ca.key"),
            "-CAcreateserial", "-out", str(d / "server.crt"), "-days", str(days), "-extfile", str(ext))
    finally:
        os.umask(old)
    for f in ("ca.key", "server.key"):
        os.chmod(d / f, 0o600)
    return {"ca": str(d / "ca.crt"), "cert": str(d / "server.crt"), "key": str(d / "server.key")}


# --- start gate / stop (item 26) ---------------------------------------------------------------------------------------
def start_gate(cfg: Config, now: dt.datetime | None = None, holders=None, avail_gb: float | None = None,
               need_gb: float = 3.4) -> tuple[bool, str]:
    """(may start, reason). holders / avail_gb injectable for tests; defaults read embed.gpu_holders / MemAvailable."""
    import fnmatch
    import embed
    now = now or utcnow()
    if not cfg.in_window(now):
        return False, "outside the service window"
    hs = embed.gpu_holders() if holders is None else holders
    other = [h for h in hs if not any(fnmatch.fnmatch(h, p) for p in embed.RR_GPU_OK)]
    if other:
        return False, f"iGPU held by {other}"
    av = embed.mem_available_gb() if avail_gb is None else avail_gb
    if av < need_gb + 1.0:
        return False, f"{av:.1f} GB available < {need_gb} + 1 GB"
    return True, "ok"


def log_gate(cfg: Config, ok: bool, reason: str, now: dt.datetime | None = None) -> None:
    p = cfg.run / "start-gate.log"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f:
        f.write(json.dumps({"ts": iso(now or utcnow()), "start": ok, "reason": reason}) + "\n")


def must_stop(cfg: Config, now: dt.datetime) -> str | None:
    """'stop' at/after the window stop (22:30), 'kill' at/after the hard stop (22:40), else None."""
    t = now.astimezone(TZ)
    if cfg.past_kill(now):
        return "kill"
    if not cfg.in_window(now):
        return "stop"
    return None


# --- backups (item 27) -------------------------------------------------------------------------------------------------
def backup(cfg: Config, now: dt.datetime | None = None) -> Path:
    now = now or utcnow()
    cfg.backup.mkdir(parents=True, exist_ok=True)
    name = f"dexrag-{now.astimezone(TZ).strftime('%Y%m%d-%H%M%S')}"
    tar_p = cfg.backup / f"{name}.tar"
    files = {}
    with tarfile.open(tar_p, "w") as t:
        for part in BACKUP_PARTS:
            p = cfg.state / part
            if not p.exists():
                continue
            for f in sorted([p] if p.is_file() else [x for x in p.rglob("*") if x.is_file()]):
                rel = str(f.relative_to(cfg.state))
                files[rel] = sha256_file(f)
                t.add(f, arcname=rel)
        anchors = cfg.anchor / "anchors.jsonl"
        if anchors.exists():  # item 27 lists anchors; a copy only (the anchor file itself stays dexrag-anchor's)
            files["anchor/anchors.jsonl"] = sha256_file(anchors)
            t.add(anchors, arcname="anchor/anchors.jsonl")
    os.chmod(tar_p, 0o600)
    man = {"tar": tar_p.name, "tar_sha256": sha256_file(tar_p), "files": files, "created": iso(now)}
    write_private(cfg.backup / f"{name}.manifest.json", json.dumps(man, indent=1, sort_keys=True).encode())
    prune(cfg, now)
    return tar_p


def prune(cfg: Config, now: dt.datetime) -> list[str]:
    gone = []
    for m in cfg.backup.glob("dexrag-*.manifest.json"):
        created = dt.datetime.fromisoformat(json.loads(m.read_text())["created"].replace("Z", "+00:00"))
        if (now - created).days > cfg.backup_keep_days:
            (cfg.backup / m.name.replace(".manifest.json", ".tar")).unlink(missing_ok=True)
            m.unlink()
            gone.append(m.name)
    return gone


def restore(tar_p: Path, dest: Path) -> dict:
    """Restore drill (item 35): check the tar and every file against the manifest, extract into `dest` (a new state root)."""
    man = json.loads(tar_p.with_name(tar_p.name.replace(".tar", ".manifest.json")).read_text())
    if sha256_file(tar_p) != man["tar_sha256"]:
        raise SystemExit("backup tar does not match its manifest")
    dest.mkdir(parents=True, exist_ok=True)
    os.chmod(dest, 0o700)
    with tarfile.open(tar_p) as t:
        t.extractall(dest, filter="data")
    bad = [f for f, h in man["files"].items() if sha256_file(dest / f) != h]
    if bad:
        raise SystemExit(f"restored files differ from the manifest: {len(bad)}")
    return {"files": len(man["files"]), "ok": True}


# --- daily summary (item 25) -------------------------------------------------------------------------------------------
def daily(cfg: Config, date: str | None = None) -> Path:
    from deploy import anchor, logstore
    date = date or utcnow().astimezone(TZ).date().isoformat()
    recs = []
    for sg in logstore.segments(cfg.logs):
        for x in logstore.read_records(sg.path)[0]:
            ts = x.get("ts_start") or x.get("ts")
            if ts and dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(TZ).date().isoformat() == date:
                recs.append(x)
    req = [x for x in recs if x.get("kind") == "request"]
    st: dict[str, int] = {}
    for x in req:
        st[x["status"]] = st.get(x["status"], 0) + 1
    fb = [x for x in recs if x.get("kind") == "feedback"]
    v = logstore.verify(cfg)
    reached = sum(st.get(s, 0) for s in ("ok", "error", "refused_guard"))
    err = (st.get("error", 0) + st.get("refused_guard", 0)) / reached if reached else 0.0
    lines = [f"Dexmart RAG daily summary {date} (numbers only)",
             f"requests: {len(req)}; " + ", ".join(f"{k} {n}" for k, n in sorted(st.items())),
             f"feedback: {len(fb)} (down {sum(1 for x in fb if x['rating'] == 'down')})",
             f"error rate (error + refused_guard / reached the worker): {err:.4f} of {reached}",
             f"chain check: {'ok' if v['ok'] else 'FAILED (' + str(len(v['errors'])) + ' errors)'}; orphan request_start: {len(v['orphan_request_starts'])}",
             anchor.summary_line(cfg.anchor / "anchors.jsonl")]
    alerts = (["ALERT error rate > 2 %"] if err > 0.02 else []) + ([] if v["ok"] else ["ALERT chain or anchor mismatch"])
    gl = cfg.run / "start-gate.log"
    if gl.exists():
        refusals = [json.loads(x) for x in gl.read_text().splitlines() if x.strip()]
        n = sum(1 for x in refusals if not x["start"] and x["ts"][:10] == date)
        lines.append(f"worker start refusals today: {n}")
    lines += alerts
    out = cfg.reports / f"daily-{date}.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    write_private(out, ("\n".join(lines) + "\n").encode())
    return out


# --- Cloud-Trial-1 CT-10' (Fable 11-23): uptime, trial report, unanswered list ---------------------------------------
UPTIME = "uptime.jsonl"  # <state>/run/: boot / shutdown (deploy/install/dexrag-uptime), web_ready (deploy.app)
NON_QUESTION = ("rejected_input",)  # not counted as a question (the input never reached a check that could answer)
UNANSWERED_STATUS = ("error", "rejected_busy", "refused_guard")


def uptime_append(cfg: Config, event: str, now: dt.datetime, **extra) -> None:
    cfg.run.mkdir(parents=True, exist_ok=True)
    fd = os.open(cfg.run / UPTIME, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(fd, (json.dumps({"event": event, "ts": iso(now)} | extra) + "\n").encode())
    finally:
        os.close(fd)


def _ts(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def _day(s: str | None) -> str | None:
    return _ts(s).astimezone(TZ).date().isoformat() if s else None


def _days(start: str, end: str) -> list[str]:
    a, b = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    return [(a + dt.timedelta(days=i)).isoformat() for i in range((b - a).days + 1)]


def _weeks(days: list[str]) -> dict[str, list[str]]:
    weeks: dict[str, list[str]] = {}
    for d in days:
        y, w, _ = dt.date.fromisoformat(d).isocalendar()
        weeks.setdefault(f"{y}-W{w:02d}", []).append(d)
    return weeks


def uptime_events(cfg: Config) -> list[tuple[dt.datetime, str]]:
    p = cfg.run / UPTIME
    ev = []
    if p.exists():
        for ln in p.read_text("utf-8", "replace").splitlines():
            try:
                x = json.loads(ln)
                ev.append((_ts(x["ts"]), x["event"]))
            except (ValueError, KeyError, TypeError, AttributeError):
                continue  # a torn line (power loss during the write) is skipped
    ev.sort(key=lambda e: e[0])
    return ev


def uptime_intervals(cfg: Config, now: dt.datetime) -> tuple[list[tuple[dt.datetime, dt.datetime]], list[float], int]:
    """(intervals, boot-to-web_ready seconds, boots without a shutdown line). A boot without a shutdown (crash, power
    loss) ends at the last event before the next boot; the current boot ends at `now`."""
    ev = uptime_events(cfg)
    out, ready, unclosed = [], [], 0
    start = last = None
    seen_ready = False
    for t, e in ev:
        if e == "boot":
            if start is not None:
                out.append((start, last))
                unclosed += 1
            start = last = t
            seen_ready = False
        elif start is None:
            continue
        elif e == "shutdown":
            out.append((start, t))
            start = None
        else:
            last = t
            if e == "web_ready" and not seen_ready:
                ready.append((t - start).total_seconds())
                seen_ready = True
    if start is not None:
        out.append((start, max(now, last)))
    return out, ready, unclosed


def _hours_by_day(intervals) -> dict[str, float]:
    """Seconds of each interval split at Taiwan midnights, in hours per Taiwan day."""
    h: dict[str, float] = {}
    for a, b in intervals:
        a, b = a.astimezone(TZ), b.astimezone(TZ)
        while a < b:
            nxt = min(b, dt.datetime.combine(a.date() + dt.timedelta(days=1), dt.time(), TZ))
            h[a.date().isoformat()] = h.get(a.date().isoformat(), 0.0) + (nxt - a).total_seconds() / 3600
            a = nxt
    return h


def read_roster(p: Path | None) -> list[str] | None:
    """Usernames of the roster CSV (header username,display_name,role); None when there is no roster file."""
    if p is None or not p.exists():
        return None
    with open(p, encoding="utf-8-sig", newline="") as f:
        return [r["username"].strip() for r in csv.DictReader(f) if (r.get("username") or "").strip()]


def _flow_next(rec: dict) -> str:
    fl = rec.get("flow")
    if isinstance(fl, dict):
        return fl.get("next") or "none"
    return "none" if fl is None else "unknown"  # "[redacted]" after an erasure


def _all_recs(cfg: Config) -> list[dict]:
    from deploy import logstore
    out = []
    for sg in logstore.segments(cfg.logs):
        out += logstore.read_records(sg.path)[0]
    return out


def _bucket(days: set[str], q: list[dict], fb_last: dict, tk: dict, hours: dict, roster, ret_min: int | None,
            price_h: float | None, ebs_month: float | None) -> dict:
    """The numbers of Fable 11-23 (3) for the questions / feedback / tickets / uptime of `days`."""
    qs = [x for x in q if x["_day"] in days]
    users = collections.Counter(x["user"]["username"] for x in qs)
    days_of: dict[str, set] = collections.defaultdict(set)
    for x in qs:
        days_of[x["user"]["username"]].add(x["_day"])
    ok = [x for x in qs if x.get("status") == "ok"]
    oc = collections.Counter(x.get("outcome") for x in ok)
    answer = oc.get("answer", 0)
    asked = len(ok) - oc.get("desk", 0)  # the front door's own replies are no questions to the engine (desk.py)
    errs = collections.Counter(x.get("outcome") or x.get("error_class") or x.get("status") for x in qs if x.get("status") != "ok")
    rated = {rid: r for rid, r in fb_last.items() if r["_qday"] in days}
    up = sum(1 for r in rated.values() if r["rating"] == "up")
    down = [r for r in rated.values() if r["rating"] == "down"]
    created = [t for t in tk.values() if t["created_day"] in days]
    answered = [t for t in tk.values() if t["answered_day"] in days]
    waits = sorted(t["wait_h"] for t in created if t["wait_h"] is not None)
    lat: dict[str, list[float]] = collections.defaultdict(list)
    for x in ok:
        v = (x.get("latency_ms") or {}).get("total_ms")
        if isinstance(v, (int, float)):
            lat[_flow_next(x)].append(v)
    up_h = sum(hours.get(d, 0.0) for d in days)
    cost = None
    if price_h is not None:
        cost = up_h * price_h + (ebs_month or 0.0) * len(days) * 12 / 365
    pct = lambda v, p: _pctl(v, p)  # noqa: E731
    return {
        "days": len(days), "questions": len(qs), "users": len(users),
        "returning_users": sum(1 for d in days_of.values() if len(d) >= ret_min) if ret_min else None,
        "per_user": round(len(qs) / len(users), 2) if users else None,
        "roster_never": len(set(roster) - set(users)) if roster is not None and ret_min else None,
        "engine_answer_rate": round(answer / asked, 4) if asked else None,
        "user_answer_rate": round(answer / len(qs), 4) if qs else None,
        "outcomes": {"answer": answer, "clarify": oc.get("clarify", 0), "abstain": oc.get("abstain", 0),
                     "business": oc.get("business", 0), **({"desk": oc["desk"]} if oc.get("desk") else {}),
                     "answer_handoff": sum(1 for x in ok if x.get("outcome") == "answer" and _flow_next(x) == "handoff")},
        "errors": dict(sorted(errs.items())),
        "feedback_up": up, "feedback_down": len(down),
        "down_share": round(len(down) / len(rated), 4) if rated else None,
        "down_categories": dict(sorted(collections.Counter(r.get("category") or "none" for r in down).items())),
        "tickets_created": len(created), "tickets_answered": len(answered),
        "ticket_reply_median_h": round(statistics.median(waits), 2) if waits else None,
        "latency_ms": {k: {"n": len(v), "p50": pct(v, .5), "p95": pct(v, .95), "max": max(v)} for k, v in sorted(lat.items())},
        "uptime_h": round(up_h, 2),
        "cost_usd": round(cost, 2) if cost is not None else None,
        "cost_per_question_usd": round(cost / len(qs), 3) if cost is not None and qs else None,
    }


def _pctl(v: list[float], q: float) -> float | None:
    if not v:
        return None
    v = sorted(v)
    return v[min(len(v) - 1, int(round(q * (len(v) - 1))))]


def _log_events(recs: list[dict]) -> tuple[list[dict], dict[str, dict], dict[str, dict]]:
    """(questions with their Taiwan `_day`, the last rating of each request, tickets by request_id)."""
    q, req_day = [], {}
    for x in recs:
        if x.get("kind") == "request" and isinstance(x.get("user"), dict):
            d = _day(x.get("ts_start") or x.get("ts"))
            req_day[x["request_id"]] = d
            if x.get("status") not in NON_QUESTION:
                q.append(x | {"_day": d})
    fb_last = {}
    for x in recs:
        if x.get("kind") == "feedback" and x.get("request_id") in req_day:
            fb_last[x["request_id"]] = {"rating": x.get("rating"), "category": x.get("category"), "_qday": req_day[x["request_id"]]}
    tk: dict[str, dict] = {}
    for x in recs:
        k, rid = x.get("kind"), x.get("request_id")
        if k == "ticket_created":
            tk[rid] = {"created": x["ts"], "created_day": _day(x["ts"]), "answered_day": None, "wait_h": None}
        elif k == "ticket_answered" and rid in tk and tk[rid]["answered_day"] is None:
            tk[rid] |= {"answered_day": _day(x["ts"]), "wait_h": (_ts(x["ts"]) - _ts(tk[rid]["created"])).total_seconds() / 3600}
    return q, fb_last, tk


def trial_report(cfg: Config, start: str, end: str, roster: Path | None = None, now: dt.datetime | None = None,
                 price_h: float | None = None, ebs_month: float | None = None) -> tuple[Path, dict]:
    """CT-10': one row per Taiwan day, one per week (Monday first, clipped to the range) and the total, from the chained
    log and <state>/run/uptime.jsonl. Numbers, outcome / category / flow labels only: no question, reply, note or name."""
    now = now or utcnow()
    days = _days(start, end) if start <= end else []
    q, fb_last, tk = _log_events(_all_recs(cfg))
    intervals, ready, unclosed = uptime_intervals(cfg, now)
    hours = _hours_by_day(intervals)
    names = read_roster(roster)
    args = (fb_last, tk, hours, names)
    weeks = _weeks(days)
    rep = {"from": start, "to": end, "generated": iso(now), "roster_size": len(names) if names is not None else None,
           "price_per_hour_usd": price_h, "ebs_usd_month": ebs_month,
           "boot_to_ready_s": [round(s, 1) for s in ready], "boots_without_shutdown": unclosed,
           "total": _bucket(set(days), q, *args, 3, price_h, ebs_month),
           "weeks": {k: {"from": v[0], "to": v[-1]} | _bucket(set(v), q, *args, 2, price_h, ebs_month) for k, v in weeks.items()},
           "days": {d: _bucket({d}, q, *args, None, price_h, ebs_month) for d in days}}
    cfg.reports.mkdir(parents=True, exist_ok=True)
    out = cfg.reports / "trial-report.txt"
    write_private(out, _report_text(rep).encode())
    write_private(cfg.reports / "trial-report.json", json.dumps(rep, ensure_ascii=False, indent=1, sort_keys=True).encode())
    return out, rep


def _report_text(rep: dict) -> str:
    def f(v, pctv=False):
        return "-" if v is None else (f"{v * 100:.1f}%" if pctv else str(v))

    def block(name: str, b: dict) -> list[str]:
        lat = "; ".join(f"{k} n={v['n']} p50={v['p50']} p95={v['p95']} max={v['max']}" for k, v in b["latency_ms"].items())
        return [f"[{name}] days {b['days']}",
                f"  使用: questions {b['questions']}, users {b['users']}, returning {f(b['returning_users'])}, "
                f"per user {f(b['per_user'])}, roster never asked {f(b['roster_never'])}",
                f"  回答: engine answer rate {f(b['engine_answer_rate'], True)}, user answer rate {f(b['user_answer_rate'], True)}, "
                + ", ".join(f"{k} {v}" for k, v in b["outcomes"].items()),
                "  錯誤: " + (", ".join(f"{k} {v}" for k, v in b["errors"].items()) or "0"),
                f"  評價: up {b['feedback_up']}, down {b['feedback_down']}, down share {f(b['down_share'], True)}; "
                + (", ".join(f"{k} {v}" for k, v in b["down_categories"].items()) or "-"),
                f"  轉人工: created {b['tickets_created']}, answered {b['tickets_answered']}, "
                f"median reply {f(b['ticket_reply_median_h'])} h",
                f"  速度 total_ms (ok, by flow.next): {lat or '-'}",
                f"  成本: uptime {b['uptime_h']} h, cost {f(b['cost_usd'])} USD, per question {f(b['cost_per_question_usd'])} USD"]
    lines = [f"Dexmart RAG Cloud-Trial-1 report {rep['from']} .. {rep['to']} (numbers only; generated {rep['generated']})",
             f"roster {f(rep['roster_size'])}; price {f(rep['price_per_hour_usd'])} USD/h + EBS {f(rep['ebs_usd_month'])} USD/month; "
             f"boot to web ready (s): {rep['boot_to_ready_s'] or '-'}; boots without a shutdown line: {rep['boots_without_shutdown']}",
             ""] + block("total", rep["total"]) + [""]
    for k, b in rep["weeks"].items():
        lines += block(f"{k} {b['from']}..{b['to']}", b)
    lines += ["", "day         questions users engine% user% up down tickets(new/answered) uptime_h cost_usd"]
    for d, b in rep["days"].items():
        lines.append(f"{d}  {b['questions']:>9} {b['users']:>5} {f(b['engine_answer_rate'], True):>7} {f(b['user_answer_rate'], True):>6} "
                     f"{b['feedback_up']:>2} {b['feedback_down']:>4} {b['tickets_created']:>3}/{b['tickets_answered']:<3} "
                     f"{b['uptime_h']:>16} {f(b['cost_usd']):>8}")
    return "\n".join(lines) + "\n"


def _cell(v) -> str:
    """A user-typed CSV cell: a leading = + - @ tab or CR is quoted so a spreadsheet does not run it as a formula."""
    v = "" if v is None else str(v)
    return "'" + v if v[:1] in ("=", "+", "-", "@", "\t", "\r") else v


def unanswered(cfg: Config, date: str) -> Path:
    """CT-10': the day's questions without a usable answer, WITH their text: <state>/reports/unanswered-<date>.csv, 0600.
    abstain / clarify, an answer the flow handed off, and the system failures (UNANSWERED_STATUS)."""
    rows = []
    for x in _all_recs(cfg):
        if x.get("kind") != "request" or _day(x.get("ts_start") or x.get("ts")) != date:
            continue
        st, oc, nxt = x.get("status"), x.get("outcome"), _flow_next(x)
        if not ((st == "ok" and (oc in ("abstain", "clarify") or nxt == "handoff")) or st in UNANSWERED_STATUS):
            continue
        claims = x.get("claims") if isinstance(x.get("claims"), list) else []
        docs = sorted({c.get("doc_id") for c in claims if isinstance(c, dict) and c.get("doc_id")})
        rows.append([x["request_id"], x.get("ts_start") or x.get("ts"), _cell((x.get("user") or {}).get("username")),
                     oc or x.get("error_class") or st, nxt, " ".join(docs), _cell(x.get("question"))])
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["request_id", "ts_start", "username", "outcome", "flow_next", "doc_ids", "question"])
    w.writerows(rows)
    out = cfg.reports / f"unanswered-{date}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    write_private(out, buf.getvalue().encode("utf-8"))
    return out


def _env_float(name: str) -> float | None:
    v = os.environ.get(name)
    return float(v) if v else None


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tls")
    t.add_argument("--host", required=True)
    t.add_argument("--ip", required=True)
    sub.add_parser("start-gate")
    sub.add_parser("stop")
    sub.add_parser("backup")
    r = sub.add_parser("restore")
    r.add_argument("tar", type=Path)
    r.add_argument("dest", type=Path)
    sub.add_parser("daily")
    tr = sub.add_parser("trial-report")
    tr.add_argument("--from", dest="start", default=os.environ.get("DEXRAG_TRIAL_START") or None)
    tr.add_argument("--to", dest="end", default=None)
    tr.add_argument("--roster", type=Path, default=None)
    un = sub.add_parser("unanswered")
    un.add_argument("--date", required=True)
    a = ap.parse_args()
    cfg = Config.from_env()
    if a.cmd == "tls":
        print(json.dumps(tls(cfg, a.host, a.ip)))
    elif a.cmd == "start-gate":
        ok, why = start_gate(cfg)
        log_gate(cfg, ok, why)
        print(why)
        return 0 if ok else 1
    elif a.cmd == "stop":
        return subprocess.run(["systemctl", "stop", "dexmart-rag-worker@L3.service"]).returncode
    elif a.cmd == "backup":
        print(backup(cfg))
    elif a.cmd == "restore":
        print(json.dumps(restore(a.tar, a.dest)))
    elif a.cmd == "daily":
        print(daily(cfg))
    elif a.cmd == "trial-report":
        if not a.start:
            print("trial-report: no --from and DEXRAG_TRIAL_START is not set", file=sys.stderr)
            return 2
        end = a.end or (utcnow().astimezone(TZ).date() - dt.timedelta(days=1)).isoformat()
        roster = a.roster or Path(os.environ.get("DEXRAG_TRIAL_ROSTER") or cfg.state / "trial" / "roster.csv")
        out, _ = trial_report(cfg, dt.date.fromisoformat(a.start).isoformat(), dt.date.fromisoformat(end).isoformat(), roster,
                              price_h=_env_float("DEXRAG_PRICE_PER_HOUR"), ebs_month=_env_float("DEXRAG_EBS_USD_MONTH"))
        print(out)
    elif a.cmd == "unanswered":
        print(unanswered(cfg, dt.date.fromisoformat(a.date).isoformat()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
