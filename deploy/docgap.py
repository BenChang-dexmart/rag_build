"""Deploy-1 items 21a, 21b, 23: the doc-gap RD view (access-controlled, never given to an AI agent), the AI-allowlisted
monthly aggregate export, and errata candidates. Runs as `dexrag`, locally and deterministically: the same logs give
byte-identical output.

  python -m deploy.docgap rd --level L3 --week-end YYYY-MM-DD   -> <state>/reports/rd/rd-<level>-<YYYY>-W<ww>.json
  python -m deploy.docgap export --month YYYY-MM                -> <export>/<YYYY-MM>.csv (once; immutable)

Inputs: only closed day files (logstore segment state "closed"). The RD view reads every closed file; the AI export reads
only closed files whose current bytes are anchored (a day_close or redaction anchor with that file_sha256).

Interpretations (stated, not silently chosen):
- Clusters and the export count requests with status "ok" (the ones with evidence); rejected / error / outside-hours
  requests carry no evidence and are not documentation signal.
- Feedback: the latest feedback record (by ts) per request counts (item 18). n_correction = latest feedback with a
  non-empty correction_text. 👎 rate = n_down / n (all requests of the cluster), with a two-sided 95 % Wilson interval.
- Mode is part of the cluster key, so each cluster has one mode.
- Export period = the calendar month of the request's ts_start (Asia/Taipei). The export digest records the segments
  it read; a re-run of an anchored month reads exactly those (byte-identical). A late request (ts in month M, in a
  segment the anchored export of M did not read; none expected) is counted in the next month exported ("late records
  go to the next month"). The export of M is refused before M has ended and while an open segment holds a request of M.
- The export is not split by level (21b names no level column); only L3 serves real users in v1.
- errata_candidates (item 23): requests whose latest feedback category is wrong_fact / outdated_doc / bad_citation.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import math
import os
import sys
from pathlib import Path

from deploy import logstore
from deploy.config import TZ, Config, level_rank, sha256_file, utcnow

NA_SEARCH = "n/a（搜尋模式）"
NOTE = "群組只是建議，未經人工核對"
REPEAT_TITLE = "多人重複詢問"
ERRATA_CATEGORIES = ("wrong_fact", "outdated_doc", "bad_citation")
PI_CATEGORIES = ("not_in_docs", "missing_info")
EXPORT_COLUMNS = ("period", "mode", "doc_id", "section_key", "evidence_product_id", "requests", "down", "corrections",
                  "abstain", "clarify", "errata_candidates")
COUNT_COLUMNS = EXPORT_COLUMNS[5:]
ANSWER_ONLY = ("abstain", "clarify")


# --- reading ------------------------------------------------------------------------------------------------------------
def closed_files(cfg: Config, anchored_only: bool = False) -> list[tuple[logstore.Segment, list[dict]]]:
    anchored = {a.get("file_sha256") for a in logstore.read_anchors(cfg.anchor / "anchors.jsonl") if a.get("file_sha256")}
    out = []
    for sg in logstore.segments(cfg.logs):
        if sg.state != "closed":
            continue
        if anchored_only and sha256_file(sg.path) not in anchored:
            continue
        out.append((sg, logstore.read_records(sg.path)[0]))
    return out


def latest_feedback(recs: list[dict]) -> dict[str, dict]:
    """Item 18: per request_id, the latest feedback by ts (ties: the later record in chain order)."""
    out: dict[str, dict] = {}
    for x in recs:
        if x.get("kind") == "feedback":
            cur = out.get(x["request_id"])
            if cur is None or x.get("ts", "") >= cur.get("ts", ""):
                out[x["request_id"]] = x
    return out


def local_date(ts: str) -> dt.date:
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(TZ).date()


def wilson(k: int, n: int, z: float = 1.96) -> list[float | None]:
    if not n:
        return [None, None]
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(c - h, 0.0), 4), round(min(c + h, 1.0), 4)]


def _top_hit(req: dict) -> dict | None:
    hits = req.get("hits") or []
    if req.get("mode") == "answer" and req.get("citations"):
        by = {h["chunk_id"]: h for h in hits}
        h = by.get(req["citations"][0])
        if h is not None:
            return h
        return None
    return hits[0] if hits else None


def cluster_key(req: dict, fb: dict | None) -> tuple:
    """Item 21a cluster key."""
    final = ((req.get("decision") or {}).get("final")) if req.get("mode") == "answer" else None
    pi = (fb is not None and fb.get("rating") == "down" and fb.get("category") in PI_CATEGORIES) or \
         (fb is not None and bool(fb.get("correction_text")))
    if req.get("mode") == "answer" and final in ("ABSTAIN", "CLARIFY"):
        pi = True
    if pi:
        return (req.get("mode"), "products+identifiers", tuple(sorted((req.get("route") or {}).get("products") or [])),
                tuple(sorted(req.get("identifiers") or [])))
    h = _top_hit(req)
    if h is not None:
        return (req.get("mode"), "section", h.get("doc_id"), h.get("section_key"))
    return (req.get("mode"), "unmatched")


def section_lookup() -> dict[str, dict]:
    import retrieve as r
    out: dict[str, dict] = {}
    for c in r.load_chunks():
        e = out.setdefault(c["section_key"], {"title": c.get("title"), "section_path": c.get("section_path") or [],
                                              "pages": set()})
        p = c.get("pages")
        if isinstance(p, list):
            e["pages"].update(p)
        elif p is not None:
            e["pages"].add(p)
    return {k: v | {"pages": sorted(v["pages"], key=str)} for k, v in out.items()}


# --- 21a RD view --------------------------------------------------------------------------------------------------------
def _clusters(reqs: list[dict], fbs: dict[str, dict], lookup: dict) -> list[dict]:
    by: dict[tuple, list[dict]] = collections.defaultdict(list)
    for q in reqs:
        by[cluster_key(q, fbs.get(q["request_id"]))].append(q)
    out = []
    for key, qs in by.items():
        mode = key[0]
        fl = [fbs.get(q["request_id"]) for q in qs]
        n = len(qs)
        up = sum(1 for f in fl if f and f.get("rating") == "up")
        down = sum(1 for f in fl if f and f.get("rating") == "down")
        corr = sum(1 for f in fl if f and f.get("correction_text"))
        cats = collections.Counter(f["category"] for f in fl if f and f.get("category"))
        finals = [((q.get("decision") or {}).get("final")) for q in qs]
        n_abs, n_cla = finals.count("ABSTAIN"), finals.count("CLARIFY")
        c = {"key": list(key), "mode": mode, "n": n, "distinct_users": len({q["user"]["username"] for q in qs}),
             "up": up, "down": down, "down_rate": round(down / n, 4), "down_rate_wilson95": wilson(down, n),
             "n_correction": corr, "corrections_by_category": dict(sorted(cats.items())),
             "abstain_rate": round(n_abs / n, 4) if mode == "answer" else NA_SEARCH,
             "clarify_rate": round(n_cla / n, 4) if mode == "answer" else NA_SEARCH,
             "score": down + corr + (n_abs + 0.5 * n_cla if mode == "answer" else 0)}
        if key[1] == "section":
            s = lookup.get(key[3]) or {}
            c |= {"doc_id": key[2], "section_key": key[3], "title": s.get("title"), "section_path": s.get("section_path"),
                  "pages": s.get("pages")}
        elif key[1] == "products+identifiers":
            c |= {"products": list(key[2]), "identifiers": list(key[3])}
        out.append(c)
    out.sort(key=lambda c: (-c["score"], -c["n"], json.dumps(c["key"], ensure_ascii=False)))
    for i, c in enumerate(out, 1):
        c["rank"] = i
    return out


def rd_data(cfg: Config, level: str, week_end: dt.date, lookup: dict | None = None) -> dict:
    lookup = section_lookup() if lookup is None else lookup
    monday = week_end - dt.timedelta(days=week_end.weekday())
    week = (monday, monday + dt.timedelta(days=6))
    roll = (monday - dt.timedelta(weeks=7), week[1])
    recs = [x for _, rs in closed_files(cfg) for x in rs]
    fbs = latest_feedback(recs)
    reqs = [x for x in recs if x.get("kind") == "request" and x.get("status") == "ok"
            and level_rank(x.get("record_level", "L4")) <= level_rank(level)]

    def window(a, b):
        return [q for q in reqs if a <= local_date(q["ts_start"]) <= b]
    w8 = window(*roll)
    c8 = _clusters(w8, fbs, lookup)
    iso = week_end.isocalendar()
    return {"level": level, "week": f"{iso.year}-W{iso.week:02d}", "note": NOTE,
            "windows": {"week": {"from": week[0].isoformat(), "to": week[1].isoformat(),
                                 "clusters": _clusters(window(*week), fbs, lookup)},
                        "rolling_8_weeks": {"from": roll[0].isoformat(), "to": roll[1].isoformat(), "clusters": c8}},
            REPEAT_TITLE: [{"key": c["key"], "distinct_users": c["distinct_users"], "n": c["n"]}
                           for c in c8 if c["distinct_users"] >= 3]}


def rd_view(cfg: Config, level: str, week_end_date: dt.date | str, chunks_by_section: dict | None = None) -> bytes:
    """Writes <state>/reports/rd/rd-<level>-<YYYY>-W<ww>.json (mode 0600) and returns its bytes."""
    if isinstance(week_end_date, str):
        week_end_date = dt.date.fromisoformat(week_end_date)
    data = rd_data(cfg, level, week_end_date, chunks_by_section)
    b = (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode("utf-8")
    cfg.rd.mkdir(parents=True, exist_ok=True)
    p = cfg.rd / f"rd-{level}-{data['week']}.json"
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, b)
    finally:
        os.close(fd)
    return b


# --- 21b AI export ------------------------------------------------------------------------------------------------------
def bucket(n: int) -> str:
    if n < 5:
        return ""
    if n < 10:
        return "5–9"
    if n < 20:
        return "10–19"
    if n < 50:
        return "20–49"
    return "50+"


def _month_end(month: str) -> dt.date:
    y, m = map(int, month.split("-"))
    return (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))


def _month(ts: str) -> str:
    return local_date(ts).isoformat()[:7]


def _exports(cfg: Config) -> dict[str, dict]:
    return {a["month"]: a for a in logstore.read_anchors(cfg.anchor / "anchors.jsonl") if a.get("kind") == "export"}


def _inputs(cfg: Config, month: str) -> tuple[list[tuple[logstore.Segment, list[dict]]], list[str]]:
    """The closed, anchored files the export of `month` reads: once its export is anchored, exactly the segments that
    export recorded (so a re-run is byte-identical even after later files arrive)."""
    files = closed_files(cfg, anchored_only=True)
    done = _exports(cfg).get(month)
    if done is not None:
        keep = set(done.get("segments") or [])
        files = [(sg, rs) for sg, rs in files if rs and rs[0].get("segment") in keep]
    return files, sorted(rs[0].get("segment") for _, rs in files if rs)


def render_export(cfg: Config, month: str) -> bytes:
    """Pure: the CSV bytes of `month`. A request counts in the month of its ts_start (Asia/Taipei). A late request (ts in
    an earlier month whose export is anchored, in a segment that export did not read) counts in this month instead."""
    files, _ = _inputs(cfg, month)
    exports = _exports(cfg)
    recs_all = [x for _, rs in files for x in rs]
    fbs = latest_feedback(recs_all)
    counts: dict[tuple, collections.Counter] = collections.defaultdict(collections.Counter)
    for sg, rs in files:
        seg = rs[0].get("segment") if rs else None
        for q in rs:
            if q.get("kind") != "request" or q.get("status") != "ok" or "ts_start" not in q:
                continue
            m = _month(q["ts_start"])
            late = m < month and m in exports and seg not in set(exports[m].get("segments") or [])
            if m != month and not late:
                continue
            h = _top_hit(q)
            if h is None:
                continue
            key = (month, q.get("mode"), h.get("doc_id") or "", h.get("section_key") or "", h.get("product_id") or "")
            f = fbs.get(q["request_id"])
            c = counts[key]
            c["requests"] += 1
            c["down"] += bool(f and f.get("rating") == "down")
            c["corrections"] += bool(f and f.get("correction_text"))
            c["errata_candidates"] += bool(f and f.get("category") in ERRATA_CATEGORIES)
            if q.get("mode") == "answer":
                final = (q.get("decision") or {}).get("final")
                c["abstain"] += final == "ABSTAIN"
                c["clarify"] += final == "CLARIFY"
    lines = [",".join(EXPORT_COLUMNS)]
    for key in sorted(counts):
        c = counts[key]
        if c["requests"] < 5:  # row omitted entirely
            continue
        cells = [bucket(c[k]) if not (k in ANSWER_ONLY and key[1] != "answer") else "" for k in COUNT_COLUMNS]
        lines.append(",".join([*(_csv(v) for v in key), *cells]))
    return ("\n".join(lines) + "\n").encode("utf-8")


def _csv(v: str) -> str:
    v = str(v)
    return '"' + v.replace('"', '""') + '"' if any(ch in v for ch in ',"\n') else v


class ExportRefused(SystemExit):
    pass


def ai_export(cfg: Config, month: str, today: dt.date | None = None) -> Path:
    """Publishes <export>/<month>.csv once (0644) and hands its sha256 to the anchor. Refuses a month whose export is
    anchored, a month not yet ended, and a month with a segment still open."""
    today = today or utcnow().astimezone(TZ).date()
    if any(a.get("kind") == "export" and a.get("month") == month
           for a in logstore.read_anchors(cfg.anchor / "anchors.jsonl")):
        raise ExportRefused(f"export {month} is already anchored; a closed month is never re-issued")
    if today <= _month_end(month):
        raise ExportRefused(f"export {month}: the month has not ended")
    for sg in logstore.segments(cfg.logs):
        if sg.state == "open" and any(x.get("kind") == "request" and "ts_start" in x and _month(x["ts_start"]) == month
                                      for x in logstore.read_records(sg.path)[0]):
            raise ExportRefused(f"export {month}: a segment holding requests of the month is not closed yet")
    b = render_export(cfg, month)
    _, segs = _inputs(cfg, month)
    cfg.export.mkdir(parents=True, exist_ok=True)
    p = cfg.export / f"{month}.csv"
    if p.exists() and p.read_bytes() != b:
        raise ExportRefused(f"export {month}: a different file already exists")
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_bytes(b)
    os.chmod(tmp, 0o644)
    os.replace(tmp, p)
    logstore.write_handoff(cfg.handoff, {"kind": "export", "month": month, "file": p.name, "file_sha256": sha256_file(p),
                                        "segments": segs})
    return p


# --- item 23 errata candidates ------------------------------------------------------------------------------------------
def add_errata_candidate(cfg: Config, feedback: dict, request: dict) -> dict | None:
    """Appends a candidate for a wrong_fact / outdated_doc / bad_citation feedback. No correction text (item 23)."""
    if feedback.get("category") not in ERRATA_CATEGORIES:
        return None
    ids = list(feedback.get("cited_wrong") or []) or [h["chunk_id"] for h in request.get("hits") or []]
    rec = {"request_id": feedback["request_id"], "cited_ids": ids, "category": feedback["category"],
           "status": "candidate", "ts": feedback.get("ts")}
    p = cfg.state / "errata_candidates.jsonl"
    fd = os.open(p, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(fd, (json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n").encode())
        os.fsync(fd)
    finally:
        os.close(fd)
    return rec


def errata_from_feedback(cfg: Config) -> list[dict]:
    """Rebuild view: the candidates implied by every feedback record in closed files (for checks; not appended)."""
    recs = [x for _, rs in closed_files(cfg) for x in rs]
    reqs = {x["request_id"]: x for x in recs if x.get("kind") == "request"}
    out = []
    for f in recs:
        if f.get("kind") == "feedback" and f.get("category") in ERRATA_CATEGORIES:
            q = reqs.get(f["request_id"], {})
            out.append({"request_id": f["request_id"], "category": f["category"], "status": "candidate",
                        "cited_ids": list(f.get("cited_wrong") or []) or [h["chunk_id"] for h in q.get("hits") or []]})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("rd")
    a1.add_argument("--level", required=True)
    a1.add_argument("--week-end", required=True)
    a2 = sub.add_parser("export")
    a2.add_argument("--month", required=True)
    a = ap.parse_args()
    cfg = Config.from_env()
    if a.cmd == "rd":
        b = rd_view(cfg, a.level, a.week_end)
        print(f"rd view written ({len(b)} bytes)")
    else:
        p = ai_export(cfg, a.month)
        print(f"export written: {p} sha256 {sha256_file(p)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
