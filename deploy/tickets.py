"""Cloud-Trial-1 CT-7' (Fable 11-23): hand-off to a person, minimal version.

Two events in the chained log (the web process is the single writer): `ticket_created` (the asker, on one of their own
replies) and `ticket_answered` (an `rd` / `admin` user of level >= L3). The state is pending / answered, from the last
event; the shown number is the first 8 characters of the request_id; one ticket per request_id, checked under the store
lock. Pages: /tickets (the asker's own) and /rd/tickets (the queue; every load writes one `ticket_viewed` record with
the listed ids). Field names: docs/briefs/2026-11-23/ct_fields.md.
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.concurrency import run_in_threadpool

from deploy import inputs, logstore
from deploy.config import iso, level_rank

CREATED, ANSWERED, VIEWED = "ticket_created", "ticket_answered", "ticket_viewed"
CATEGORIES = ("engineering", "sales")
CATEGORY_LABEL = {"engineering": "技術（工程）", "sales": "業務"}
SOURCES = ("reply", "feedback")
NOTE_MAX, ANSWER_MAX = 2000, 4000
HANDLERS = ("rd", "admin")
CLOSED_MSG = "系統結帳中，請稍後再試"

TEMPLATES = {
    "tickets.html": """<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>我的工單｜技術支援助理</title><link rel="icon" href="data:,"><style nonce="{{ nonce }}">{% include "brand.css" %}
.app{display:grid;grid-template-columns:18rem minmax(0,1fr);min-height:100%}
.rail{position:sticky;top:0;height:100vh;height:100dvh;background:var(--fade);border-right:1px solid var(--teal);display:flex;flex-direction:column;gap:.5rem;padding:1.4rem 1rem 1rem}
.rail .logo{height:2.1rem;margin:0 .6rem;align-self:flex-start}.t{font-size:1.15rem;font-weight:600;margin:.5rem .6rem .6rem}
.go{border:1px solid var(--teal);border-radius:.45rem;background:#fff;font-weight:700;padding:.55rem;text-align:center;color:var(--ink);text-decoration:none}.go:hover{background:var(--tint)}
.more{padding:.4rem .6rem;color:var(--ink)}.foot{margin-top:auto;display:flex;align-items:center;gap:.9rem;border-top:1px solid var(--teal);padding:.9rem .7rem 0;font-size:.95rem}
.foot span{margin-right:auto}.foot button{border:0;background:transparent;padding:.1rem 0;text-decoration:underline;text-underline-offset:.25em}
main{width:min(100% - 5rem,62rem);margin:0 auto;padding:2.4rem 0 3rem}h1{font-size:1.9rem;line-height:1.35}.fine{color:var(--mute);font-size:.9rem;margin-top:.4rem}
.list{margin-top:1.3rem;border-top:2px solid var(--teal)}.ticket{padding:1.1rem 0 1.2rem;border-bottom:1px solid var(--line)}.none{padding:1.1rem 0}
.ticket h2{font-size:1.2rem;line-height:1.5}.meta{color:var(--mute);font-size:.95rem}.meta b{color:var(--ink)}.meta span{white-space:nowrap}.note{margin-top:.4rem;color:var(--ink2);white-space:pre-wrap}
.reply{margin-top:.7rem;padding:.7rem .9rem;background:var(--tint);border-left:4px solid var(--teal);white-space:pre-wrap}.reply small{display:block;color:var(--ink2);font-size:.9rem}
@media (max-width:760px){.app{display:block}.rail{position:static;height:auto;flex-flow:row wrap;align-items:center;gap:.5rem .75rem;border:0;border-bottom:1px solid var(--teal);padding:.8rem 1rem}
.rail .logo{height:1.4rem;margin:.2rem 0}.t{display:none}.go{margin-left:auto;padding:.25rem .7rem;font-size:.9rem}.more{padding:0}.foot{width:100%;margin:0;padding:.5rem 0 0}
main{width:calc(100% - 2rem);padding:1.2rem 0 2rem}h1{font-size:1.4rem}.ticket h2{font-size:1.08rem}}
</style></head><body><div class="app"><nav class="rail">{% include "logo.svg" %}<p class="t">技術支援助理</p><a class="go" href="/">回到對話</a>
<a class="more" href="/history">我的紀錄</a>
{% if user.role in ('rd','admin') %}<a class="more" href="/rd/tickets">轉人工佇列</a>{% endif %}{% if user.role in ('curator','rd') %}<a class="more" href="/rd">文件缺口</a>{% endif %}
{% if user.role == 'admin' %}<a class="more" href="/admin">管理</a>{% endif %}
<form class="foot" method="post" action="/logout"><input type="hidden" name="csrf" value="{{ csrf }}"><span>{{ user.display_name }}</span><button>登出</button></form></nav>
<main><h1>我的工單</h1><p class="fine">{{ notice }}</p><div class="list">{% if not items %}<p class="none">目前沒有工單。</p>{% endif %}
{% for t in items %}<article class="ticket"><p class="meta"><b>{{ '已回覆' if t.state == 'answered' else '待處理' }}</b>　{{ t.ticket }}　{{ labels.get(t.category, t.category) }}　<span>{{ t.ts|local }}</span></p>
<h2>{{ t.question or '' }}</h2>{% if t.ticket_note %}<p class="note">補充說明：{{ t.ticket_note }}</p>{% endif %}
{% if t.answer %}<div class="reply"><small>回覆　{{ t.answered_ts|local }}</small>{{ t.answer }}</div>{% endif %}</article>{% endfor %}</div></main></div></body></html>""",
    "rd_tickets.html": """{% extends "base.html" %}{% block body %}<h1>轉人工處理佇列</h1>
{% if not items %}<p>目前沒有工單。</p>{% endif %}{% for t in items %}<div class="ev"><b>{{ t.ticket }}</b>{% if t.urgent %} <b>緊急</b>{% endif %}
（{{ labels.get(t.category, t.category) }}，{{ '已回覆' if t.state == 'answered' else '待處理' }}）{{ t.ts }}
提問人：{{ t.display_name or t.username }}<div>題目：{{ t.question or '' }}</div>{% if t.question_asked %}<div>連同前文：{{ t.question_asked }}</div>{% endif %}{% if t.reply %}<div>系統回覆：{{ render(t.reply) }}</div>{% endif %}{% if t.ticket_note %}<div>備註：{{ t.ticket_note }}</div>{% endif %}
{% if t.answer %}<div>回覆（{{ t.answered_by }}，{{ t.answered_ts }}）：{{ t.answer }}</div>{% endif %}
<form method="post" action="/rd/tickets/answer"><input type="hidden" name="csrf" value="{{ csrf }}">
<input type="hidden" name="request_id" value="{{ t.request_id }}"><textarea name="ticket_answer" rows="2" cols="60" maxlength="4000"></textarea>
<button>回覆</button></form></div>{% endfor %}{% endblock %}""",
}


def ticket_offer(outcome, flow) -> str | None:
    """CT-7': abstain -> engineering; business -> sales; an answer the flow hands off -> engineering; else None.
    `flow` may be None or "[redacted]" (a redacted record) as well as {"next", "reason"}."""
    if outcome == "abstain":
        return "engineering"
    if outcome == "business":
        return "sales"
    if outcome == "desk" and isinstance(flow, dict):  # the front door (desk.py): a person or sales asked for, an accident
        return {"handoff": "engineering", "business": "sales"}.get(flow.get("next"))
    if outcome == "answer" and isinstance(flow, dict) and flow.get("next") == "handoff":
        return "engineering"
    return None


class Tickets:
    """In-memory request_id -> ticket, rebuilt from the log at start (like app.Index)."""

    def __init__(self):
        self.t: dict[str, dict] = {}
        self.offer: dict[str, str] = {}
        self.urgent: set[str] = set()  # request ids of a reported accident (desk.py)
        self.reply: dict[str, str] = {}  # request_id -> the recorded reply, for the engineer's queue
        self.asked: dict[str, str] = {}  # request_id -> the question with the one before it, when that is not what was typed

    def add(self, rec: dict) -> None:
        k, rid = rec.get("kind"), rec.get("request_id")
        if k == "request":
            off = ticket_offer(rec.get("outcome"), rec.get("flow"))
            if off:
                self.offer[rid] = off
            if rec.get("route_kind") == "desk_danger":
                self.urgent.add(rid)
            if rec.get("reply"):
                self.reply[rid] = rec["reply"]
            whole = rec.get("question_asked")
            if whole and inputs.clean(whole) != rec.get("question"):
                self.asked[rid] = whole
        elif k == CREATED:
            u = rec.get("user") if isinstance(rec.get("user"), dict) else {}
            self.t[rid] = {"request_id": rid, "ticket": rid[:8], "ts": rec.get("ts"), "username": u.get("username"),
                           "display_name": u.get("display_name"), "category": rec.get("category"),
                           "ticket_note": rec.get("ticket_note"), "state": "pending", "answer": None, "answered_ts": None,
                           "answered_by": None, "first_answer_ts": None}
        elif k == ANSWERED and rid in self.t:
            x = self.t[rid]
            x |= {"state": "answered", "answer": rec.get("ticket_answer"), "answered_ts": rec.get("ts"),
                  "answered_by": rec.get("actor")}
            x["first_answer_ts"] = x["first_answer_ts"] or rec.get("ts")

    def load(self, logs: Path) -> None:
        for sg in logstore.segments(logs):
            for x in logstore.read_records(sg.path)[0]:
                self.add(x)


def mount(app: FastAPI, *, store: logstore.LogStore, index, clock, need, page, form, read_body, notice: str) -> Tickets:
    """Routes on `app`; `need` / `page` / `form` / `read_body` are create_app's helpers, `index` its app.Index."""
    T = Tickets()
    T.load(store.cfg.logs)
    app.state.tickets = T

    def question_of(rid: str, username: str | None) -> str | None:
        return next((h.get("question") for h in index.history.get(username, []) if h["request_id"] == rid), None)

    def closed() -> tuple[int, dict, dict]:
        return 503, {"error": "closed", "message": CLOSED_MSG}, {"Retry-After": "60"}

    def create(u: dict, data) -> tuple[int, dict, dict]:
        data = data if isinstance(data, dict) else {}
        rid = data.get("request_id")
        if not isinstance(rid, str) or index.owner.get(rid) != u["username"]:
            return 404, {"error": "not found"}, {}
        cat, src, note = data.get("category"), data.get("source") or "reply", data.get("ticket_note")
        if cat not in CATEGORIES or src not in SOURCES or not (note is None or isinstance(note, str)):
            return 400, {"error": "category" if cat not in CATEGORIES else "invalid"}, {}
        note = inputs.clean(note) if note else None
        note = note or None
        if note and len(note) > NOTE_MAX:
            return 413, {"error": "note too long"}, {}
        with store.lock:  # one ticket per request_id: the check and the write under the store lock
            if not store.accepting:
                return closed()
            if rid in T.t:
                return 409, {"error": "exists", "ticket": rid[:8]}, {}
            rec = store.append({"kind": CREATED, "request_id": rid,
                                "user": {"username": u["username"], "display_name": u["display_name"]},
                                "actor": u["username"], "category": cat, "ticket_note": note,
                                "pii_flag": inputs.pii_flag(inputs.nfkc(note)) if note else False,
                                "offer": T.offer.get(rid), "source": src, "ts": iso(clock())})
            T.add(rec)
        return 200, {"ok": True, "ticket": rid[:8]}, {}

    def answer(u: dict, data) -> tuple[int, dict, dict]:
        data = data if isinstance(data, dict) else {}
        rid, text = data.get("request_id"), data.get("ticket_answer")
        if not isinstance(rid, str) or rid not in T.t:
            return 404, {"error": "not found"}, {}
        text = inputs.clean(text) if isinstance(text, str) else ""
        if not text:
            return 400, {"error": "empty"}, {}
        if len(text) > ANSWER_MAX:
            return 413, {"error": "answer too long"}, {}
        with store.lock:
            if not store.accepting:
                return closed()
            x = T.t[rid]
            rec = store.append({"kind": ANSWERED, "request_id": rid,
                                "user": {"username": x["username"], "display_name": x["display_name"]},
                                "actor": u["username"], "ticket_answer": text,
                                "pii_flag": inputs.pii_flag(inputs.nfkc(text)), "ts": iso(clock())})
            T.add(rec)
        return 200, {"ok": True}, {}

    OWN_KEYS = ("ticket", "request_id", "ts", "category", "state", "ticket_note", "answer", "answered_ts")  # ct_fields §5

    def own(u: dict) -> list[dict]:
        """The asker's tickets (contract keys only: never the handler's username)."""
        out = [{k: x[k] for k in OWN_KEYS} | {"question": question_of(x["request_id"], x["username"])}
               for x in T.t.values() if x["username"] == u["username"]]
        return sorted(out, key=lambda x: x["ts"] or "", reverse=True)

    def queue(u: dict) -> list[dict]:
        out = [x | {"question": question_of(x["request_id"], x["username"]), "reply": T.reply.get(x["request_id"]),
                    "question_asked": T.asked.get(x["request_id"]),
                    "urgent": x["request_id"] in T.urgent}
               for x in T.t.values()]
        out.sort(key=lambda x: x["ts"] or "", reverse=True)
        out.sort(key=lambda x: (x["state"] != "pending", not x["urgent"]))  # pending first, accidents first, then newest
        store.append({"kind": VIEWED, "request_id": "view-" + uuid.uuid4().hex, "actor": u["username"],
                      "ticket_ids": [x["request_id"] for x in out], "ts": iso(clock())})
        return out

    def handler(request: Request, *csrf):
        """rd / admin of level >= L3 (CT-7'); (user, session, error response). `csrf`: the token of a POST (required,
        even when None); none given for the read-only page."""
        u, s, err = need(request, *csrf, roles=HANDLERS)
        if err:
            return u, s, err
        if level_rank(u["level"]) < level_rank("L3"):
            return None, None, JSONResponse({"error": "forbidden"}, status_code=403)
        return u, s, None

    async def json_body(request: Request):
        try:
            return json.loads(await read_body(request))
        except ValueError:
            return None

    @app.post("/api/tickets")
    async def create_api(request: Request):
        u, s, err = need(request, request.headers.get("x-csrf-token"))
        if err:
            return err
        data = await json_body(request)
        if data is None:
            return JSONResponse({"error": "bad json"}, status_code=400)
        code, body, hdr = await run_in_threadpool(create, u, data)
        return JSONResponse(body, status_code=code, headers=hdr)

    @app.get("/api/tickets")
    def own_api(request: Request):
        u, s, err = need(request)
        return err or {"items": own(u)}

    @app.get("/tickets")
    def own_page(request: Request):
        u, s, err = need(request)
        if err:
            return RedirectResponse("/login", status_code=303) if err.status_code == 401 else err
        return page(request, "tickets.html", user=u, csrf=s["csrf"], items=own(u), labels=CATEGORY_LABEL, notice=notice)

    @app.get("/rd/tickets")
    def queue_page(request: Request):
        u, s, err = handler(request)
        if err:
            return err
        items = queue(u)
        return page(request, "rd_tickets.html", user=u, csrf=s["csrf"], items=items, labels=CATEGORY_LABEL)

    @app.post("/rd/tickets/answer")
    async def answer_form(request: Request):
        f = await form(request)
        u, s, err = handler(request, f.get("csrf"))
        if err:
            return err
        code, body, hdr = await run_in_threadpool(answer, u, f)
        return RedirectResponse("/rd/tickets", status_code=303) if code == 200 else JSONResponse(body, status_code=code, headers=hdr)

    @app.post("/api/rd/tickets/answer")
    async def answer_api(request: Request):
        u, s, err = handler(request, request.headers.get("x-csrf-token"))
        if err:
            return err
        data = await json_body(request)
        if data is None:
            return JSONResponse({"error": "bad json"}, status_code=400)
        code, body, hdr = await run_in_threadpool(answer, u, data)
        return JSONResponse(body, status_code=code, headers=hdr)

    return T
