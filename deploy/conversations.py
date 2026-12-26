"""Each account's own conversations on the service desk (operator 2026-12-21). The request record is the only store: it
carries `conversation_id` and `view`, the reply as the page got it, because its other fields cannot rebuild the screen
(claims without titles, no attached tables, and the layout's sentences change with the release). Kept, closed and redacted
with the log (logstore.py). This module holds the index in memory (ids, titles, times), rebuilt from the log at start like
app.Index, and reads a conversation's replies from the log when it is opened.

Every way in goes through `mine`: the owner, not removed, and an account level that still covers every record in it. Anything
else is one and the same 404, for an admin too. `conversation_removed` takes a conversation off its owner's list; the request
records stay as they are.
"""
from __future__ import annotations

import datetime as dt
import threading
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from deploy import logstore
from deploy.config import TZ, iso, level_rank

REMOVED = "conversation_removed"
PAGE, PAGE_MAX, TITLE_MAX = 30, 100, 80
IN_RECORD = ("request_id", "schema_version", "release_id", "reply", "flow")  # shown, and already in the record itself
NOT_FOUND = {"error": "not found"}


def view(code: int, body: dict) -> dict:
    return {"code": code, "body": {k: v for k, v in body.items() if k not in IN_RECORD}, "shown": [k for k in IN_RECORD if k in body]}


def shown(rec: dict) -> dict:
    return {k: rec[k] for k in rec["view"]["shown"]} | rec["view"]["body"]


def local_day(ts: str) -> str:
    return dt.datetime.fromisoformat(ts).astimezone(TZ).date().isoformat()


def records(store, x: dict, u: dict, n: int = 0) -> list[dict]:
    """The request records of the account's conversation `x`, the oldest first; `n`: only its last n."""
    recs = [r for r in store.read_at(list(x["at"])[-n:]) if r.get("conversation_id") == x["id"] and r["user"]["username"] == u["username"]]
    return sorted(recs, key=lambda r: r["ts_start"])


class Conversations:
    def __init__(self):
        self.lock = threading.Lock()
        self.c: dict[str, dict] = {}
        self.of: dict[str, list[str]] = {}  # username -> its conversation ids

    def add(self, rec: dict, segment: str) -> None:
        cid = rec.get("conversation_id")
        if not cid:
            return
        with self.lock:
            if rec["kind"] == REMOVED:
                if cid in self.c:
                    self.c[cid]["removed"] = True
            elif rec["kind"] == "request" and isinstance(rec.get("view"), dict):  # a redacted record has no reply left
                who = rec["user"]["username"]
                if cid not in self.c:
                    self.c[cid] = {"id": cid, "owner": who, "title": " ".join(rec["question"].split())[:TITLE_MAX],
                                   "ts": rec["ts_start"], "level": rec["record_level"], "removed": False, "at": [], "last": ("", None)}
                    self.of.setdefault(who, []).append(cid)
                x = self.c[cid]
                x["ts"] = max(x["ts"], rec["ts_start"])
                x["level"] = max(x["level"], rec["record_level"], key=level_rank)
                x["at"].append((segment, rec["seq"]))
                # the question a short follow-up leans on (asked.follow_up): not small talk (a confirmed company fact is an
                # answer), not one that failed (it is retried)
                kind = str(rec.get("route_kind") or "")
                if rec.get("status") == "ok" and rec.get("question_asked") and (kind == "desk_confirmed" or not kind.startswith("desk_")) \
                        and rec["ts_start"] >= x["last"][0]:
                    x["last"] = (rec["ts_start"], rec["question_asked"])

    def load(self, logs) -> None:
        for sg in logstore.segments(logs):
            recs = logstore.read_records(sg.path)[0]
            for x in recs:
                if "segment" in recs[0]:  # else its checkpoint is damaged: read_at cannot find a record of it
                    self.add(x, recs[0]["segment"])

    def mine(self, u: dict, cid) -> dict | None:
        x = self.c.get(cid) if isinstance(cid, str) else None
        ok = x and x["owner"] == u["username"] and not x["removed"] and level_rank(u["level"]) >= level_rank(x["level"])
        return x if ok else None

    def page(self, u: dict, before: str | None, limit: int, today: str) -> dict:
        """The account's conversations, the last used first; `next` is the `before` of the following page."""
        with self.lock:
            own = [(x["ts"] + "_" + cid, x) for cid in self.of.get(u["username"], ()) if (x := self.mine(u, cid))]
        own.sort(key=lambda k: k[0], reverse=True)
        rest = [k for k in own if not before or k[0] < before]
        got = rest[:min(max(limit, 1), PAGE_MAX)]
        yesterday = (dt.date.fromisoformat(today) - dt.timedelta(days=1)).isoformat()
        items = []
        for key, x in got:
            day = local_day(key.split("_")[0])
            items.append({"id": x["id"], "title": x["title"], "date": day,
                          "group": "today" if day >= today else "yesterday" if day == yesterday else "earlier"})
        return {"items": items, "next": got[-1][0] if len(rest) > len(got) else None}


def mount(app: FastAPI, *, store: logstore.LogStore, index, tickets, clock, need) -> Conversations:
    C = Conversations()
    C.load(store.cfg.logs)
    app.state.conversations = C

    def gone() -> JSONResponse:
        return JSONResponse(NOT_FOUND, status_code=404)

    @app.get("/api/conversations")
    def listed(request: Request, before: str | None = None, limit: int = PAGE):
        u, s, err = need(request)
        return err or C.page(u, before, limit, clock().astimezone(TZ).date().isoformat())

    @app.get("/api/conversations/{cid}")
    def opened(request: Request, cid: str):
        u, s, err = need(request)
        if err:
            return err
        x = C.mine(u, cid)
        if x is None:
            return gone()
        tickets.reconcile()
        recs = records(store, x, u)
        return {"id": cid, "title": x["title"], "turns": [
            {"question": r["question"], "state": r["state"], "code": r["view"]["code"], "reply": shown(r),
             "ticket": r["request_id"][:8] if r["request_id"] in tickets.t else None,
             "rating": index.rating.get(r["request_id"])}
            | ({"mail": tickets.t[r["request_id"]]["mail"]} if "mail" in tickets.t.get(r["request_id"], ()) else {}) for r in recs]}

    def remove(u: dict, cid: str) -> JSONResponse:
        with store.lock:  # the check and the write together, as tickets.create
            if C.mine(u, cid) is None:
                return gone()
            if not store.accepting:
                return JSONResponse({"error": "closed"}, status_code=503, headers={"Retry-After": "60"})
            rec = store.append({"kind": REMOVED, "request_id": "conv-" + uuid.uuid4().hex, "conversation_id": cid,
                                "user": {"username": u["username"], "display_name": u["display_name"]}, "ts": iso(clock())})
            C.add(rec, store.segment)
        return JSONResponse({"ok": True})

    @app.post("/api/conversations/{cid}/remove")
    async def removed(request: Request, cid: str):
        u, s, err = need(request, request.headers.get("x-csrf-token"))
        return err or await run_in_threadpool(remove, u, cid)

    return C
