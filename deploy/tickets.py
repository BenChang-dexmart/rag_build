"""Cloud-Trial-1 CT-7' (Fable 11-23): hand-off to a person, minimal version.

Two events in the chained log (the web process is the single writer): `ticket_created` (the asker, on one of their own
replies) and `ticket_answered` (an `rd` / `admin` user of level >= L3). The state is pending / answered, from the last
event; the shown number is the first 8 characters of the request_id; one ticket per request_id, checked under the store
lock. Pages: /tickets (the asker's own) and /rd/tickets (the queue; every load writes one `ticket_viewed` record with
the listed ids). Field names: docs/briefs/2026-11-23/ct_fields.md.

With DEXRAG_HUMAN_MAIL=1 (docs/briefs/2026-12-23/2-human-mail.md) the asker also gives a name, an address and what is known of
the fault, sees the mail first, and the case goes to the sender (deploy/mail.py) through <state>/outbox. `ticket_created`
then carries contact_name, contact_email, case_details, urgent; `ticket_mailed` carries the outcome. reconcile() is the one place that
moves outcomes into the log and puts back a waiting file that is missing: at start and whenever a state is asked for.
"""
from __future__ import annotations

import collections
import contextlib
import hashlib
import json
import re
import uuid
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.concurrency import run_in_threadpool

import asked
import desk
from alarm_words import ALARM_NUMBER, BLINK_WORDS, NUM_PATTERN
from deploy import conversations, inputs, logstore, mail
from deploy.config import REPO, iso, level_rank

CREATED, ANSWERED, VIEWED, MAILED = "ticket_created", "ticket_answered", "ticket_viewed", "ticket_mailed"
MAIL_STATE = {"pending": "待寄出", "sent": "已寄出", "failed": "寄送失敗，請稍後再試"}
MAIL_STATE_RD = {"pending": "信件待寄出", "sent": "信件已寄出", "failed": "信件寄送失敗"}
NAME_MAX, DETAIL_MAX = 80, 1000
CATEGORIES = ("engineering", "sales")
CATEGORY_LABEL = {"engineering": "技術（工程）", "sales": "業務"}
SOURCES = ("reply", "feedback")
NOTE_MAX, ANSWER_MAX = 2000, 4000
HANDLERS = ("rd", "admin")
SAID = {  # error -> what the page shows for it, in the language the page asks for (DEXRAG_LANG: that of the newest reply)
    "closed": {"zh": "系統結帳中，請稍後再試", "en": "The system is closing the day's records; please try again in a moment"},
    "invalid": {"zh": "資料格式不正確，請重新填寫。", "en": "The form could not be read; please fill it in again."},
    "email": {"zh": "請填寫正確的 Email，公司人員才能回信給您。", "en": "Please enter a valid email address so that our staff can reply to you."},
    "too long": {"zh": "內容太長：姓名上限 {name} 字，其他每欄上限 {detail} 字。",
                 "en": "Too long: a name has at most {name} characters, every other field at most {detail}."},
    "daily": {"zh": "今天已送出 {n} 次，已達每日上限，請明天再試。", "en": "You have already sent {n} today, the most for one day; please try again tomorrow."},
    "changed": {"zh": "內容和預覽不同，請重新預覽。", "en": "The content is no longer that of the preview; please preview it again."}}


def refused(error: str, data, **values) -> dict:
    """The body of a refusal; `data`: the request, whose `lang` is that of the page."""
    lg = "en" if isinstance(data, dict) and data.get("lang") == "en" else "zh"
    return {"error": error, "message": SAID[error][lg].format(**values)}


TEMPLATES = {
    "tickets.html": """<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ '我的案件' if mail else '我的工單' }}｜技術支援助理</title><link rel="icon" href="data:,"><style nonce="{{ nonce }}">{% include "brand.css" %}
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
<main><h1>{{ '我的案件' if mail else '我的工單' }}</h1><p class="fine">{{ notice }}</p><div class="list">{% if not items %}<p class="none">目前沒有{{ '案件' if mail else '工單' }}。</p>{% endif %}
{% for t in items %}<article class="ticket"><p class="meta"><b>{{ mail[t.mail] if mail and t.mail else '已回覆' if t.state == 'answered' else '待處理' }}</b>　{{ t.ticket }}　{{ labels.get(t.category, t.category) }}　<span>{{ t.ts|local }}</span></p>
<h2>{{ t.question or '' }}</h2>{% if t.ticket_note %}<p class="note">補充說明：{{ t.ticket_note }}</p>{% endif %}
{% if t.answer %}<div class="reply"><small>回覆　{{ t.answered_ts|local }}</small>{{ t.answer }}</div>{% endif %}</article>{% endfor %}</div></main></div></body></html>""",
    "rd_tickets.html": """{% extends "base.html" %}{% block body %}<h1>轉人工處理佇列</h1>
{% if not items %}<p>目前沒有工單。</p>{% endif %}{% for t in items %}<div class="ev"><b>{{ t.ticket }}</b>{% if t.urgent %} <b>緊急</b>{% endif %}
（{{ labels.get(t.category, t.category) }}，{{ '已回覆' if t.state == 'answered' else '待處理' }}{% if mail and t.mail %}，{{ mail[t.mail] }}{% endif %}）{{ t.ts }}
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

    def __init__(self, by_mail: bool = False):
        self.by_mail = by_mail
        self.t: dict[str, dict] = {}
        self.offer: dict[str, str] = {}
        self.urgent: set[str] = set()  # request ids of a reported accident (desk.py); by mail also of one that may be
        self.settled: set[str] = set()  # request ids answered, or asked back for the model, and not handed to a person
        self.reply: dict[str, str] = {}  # request_id -> the recorded reply, for the engineer's queue
        self.asked: dict[str, str] = {}  # request_id -> the question with the one before it, when that is not what was typed
        self.conv: dict[str, str] = {}  # request_id -> its conversation
        self.mailed_on: collections.Counter = collections.Counter()  # (username, local day) -> cases given to the sender
        self.reconcile = lambda: None  # mount() sets it when cases go by mail

    def add(self, rec: dict) -> None:
        k, rid = rec.get("kind"), rec.get("request_id")
        if k == "request":
            off = ticket_offer(rec.get("outcome"), rec.get("flow"))
            if off:
                self.offer[rid] = off
            elif rec.get("outcome") in ("answer", "clarify"):
                self.settled.add(rid)
            if rec.get("route_kind") == "desk_danger" or (  # the page showed the safety warning (desk.layout)
                    self.by_mail and desk.warned(rec.get("question_asked") or rec.get("question") or "", rec.get("trace"))):
                self.urgent.add(rid)
            if rec.get("conversation_id"):
                self.conv[rid] = rec["conversation_id"]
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
                           "answered_by": None, "first_answer_ts": None, "urgent": bool(rec.get("urgent"))}
            if "contact_email" in rec:  # by mail; a redacted case has no state to show and nothing left to send
                self.t[rid] |= {"name": rec["contact_name"], "email": rec["contact_email"], "details": rec["case_details"],
                                "mail": None if rec["contact_email"] == logstore.REDACTED else "pending"}
                self.mailed_on[u.get("username"), conversations.local_day(rec["ts"])] += 1
        elif k == MAILED and self.t.get(rid, {}).get("mail"):
            self.t[rid]["mail"] = rec["state"]
        elif k == ANSWERED and rid in self.t:
            x = self.t[rid]
            x |= {"state": "answered", "answer": rec.get("ticket_answer"), "answered_ts": rec.get("ts"),
                  "answered_by": rec.get("actor")}
            x["first_answer_ts"] = x["first_answer_ts"] or rec.get("ts")

    def load(self, logs: Path) -> None:
        for sg in logstore.segments(logs):
            for x in logstore.read_records(sg.path)[0]:
                self.add(x)


def mount(app: FastAPI, *, store: logstore.LogStore, index, clock, need, page, form, read_body, notice: str,
          mail_conf: dict | None = None) -> Tickets:
    """Routes on `app`; `need` / `page` / `form` / `read_body` are create_app's helpers, `index` its app.Index.
    `mail_conf`: cases go by mail (mail.load_conf); None = the ticket queue only."""
    T = Tickets(mail_conf is not None)
    T.load(store.cfg.logs)
    app.state.tickets = T

    def question_of(rid: str, username: str | None) -> str | None:
        return next((h.get("question") for h in index.history.get(username, []) if h["request_id"] == rid), None)

    def closed(data: dict) -> tuple[int, dict, dict]:
        return 503, refused("closed", data), {"Retry-After": "60"}

    def create(u: dict, data) -> tuple[int, dict, dict]:
        data = data if isinstance(data, dict) else {}
        if mail_conf is not None:
            return create_case(u, data)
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
                return closed(data)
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
                return closed(data)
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
        T.reconcile()
        out = [{k: x[k] for k in OWN_KEYS} | {"question": question_of(x["request_id"], x["username"])}
               | ({"mail": x.get("mail")} if mail_conf is not None else {})
               for x in T.t.values() if x["username"] == u["username"]]
        return sorted(out, key=lambda x: x["ts"] or "", reverse=True)

    def queue(u: dict) -> list[dict]:
        T.reconcile()
        out = [x | {"question": question_of(x["request_id"], x["username"]), "reply": T.reply.get(x["request_id"]),
                    "question_asked": T.asked.get(x["request_id"]),
                    "urgent": x["urgent"] or x["request_id"] in T.urgent}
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

    if mail_conf is not None:
        create_case = mount_mail(app, T, store=store, index=index, clock=clock, need=need, json_body=json_body,
                                 question_of=question_of, closed=closed, daily=mail_conf["per_user_daily"])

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
        return page(request, "tickets.html", user=u, csrf=s["csrf"], items=own(u), labels=CATEGORY_LABEL, notice=notice,
                    mail=MAIL_STATE if mail_conf is not None else None)

    @app.get("/rd/tickets")
    def queue_page(request: Request):
        u, s, err = handler(request)
        if err:
            return err
        items = queue(u)
        return page(request, "rd_tickets.html", user=u, csrf=s["csrf"], items=items, labels=CATEGORY_LABEL,
                    mail=MAIL_STATE_RD if mail_conf is not None else None)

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


# --- cases by mail ----------------------------------------------------------------------------------------------------
PAGE_STYLE = """  .trial-box input { width: 100%; border: 1px solid var(--edge); border-radius: .4rem; background: #fff; padding: .45rem .6rem; }
  .mail-form, .mail-sheet { display: grid; gap: .35rem; min-width: 0; }
  .mail-note { font-weight: 600; }
  .mail-subject { padding: .5rem .8rem; border: 1px solid var(--line-strong); border-radius: .4rem; background: #fff; font-weight: 600; }
  .mail-text { max-height: 24rem; overflow-y: auto; padding: .6rem .8rem; border: 1px solid var(--line-strong); border-radius: .4rem; background: #fff; font-size: .95rem; white-space: pre-wrap; }
  .mail-say:not(:empty) { color: var(--err); font-weight: 600; }
</style>"""
PAGE_EDITS = (  # (what index.html has, what the page has instead)
    ("</style>", PAGE_STYLE),
    ('tr(data.ticket_offer && !data.sections ? TEXT.handAdvised : TEXT.hand)', 'tr(TEXT.hand)'),
    ('data.route === "hr_handoff" && !data.sections ? tr(TEXT.notHanded) : ""', '""'),
    ("""      msg.textContent = tr(TEXT.ticketMade, data);
      hand.disabled = true;
""", "      mailState(data.mail, data.ticket);\n"),
    ("{ ticket: t.ticket, rating: t.rating }", "{ ticket: t.ticket, mail: t.mail, rating: t.rating }"),
    ('<a href="/tickets">我的工單</a>', '<a href="/tickets">我的案件</a>'))


def mail_page(html: str) -> str:
    """demo/static/index.html with the hand-off by mail. The file itself is not touched: with the switch off its bytes are
    the page. A piece that is not there exactly once refuses the start."""
    box = re.findall(r"^    function ticketBox\(source\) \{\n.*?^    \}\n", html, re.S | re.M)
    texts = re.findall(r"^  Object\.assign\(TEXT, \{.*?^  \}\);\n", html, re.S | re.M)
    mail_texts, script = (REPO / "demo" / "static" / "human_mail.js").read_text("utf-8").split("\n\n", 1)
    for old, new in ((box[0] if len(box) == 1 else "function ticketBox", script),
                     (texts[0] if len(texts) == 1 else "Object.assign(TEXT", mail_texts + "\n"), *PAGE_EDITS):
        if html.count(old) != 1 or len(box) != 1 or len(texts) != 1:
            raise SystemExit(f"mail page: index.html has changed at {old[:60]!r}; fix deploy/tickets.py PAGE_EDITS")
        html = html.replace(old, new)
    return html


def alarm_words() -> re.Pattern:
    """An alarm code or a blink count as the customer wrote it, by the engine's own rule (graph1.link)."""
    blink = rf"(?:閃(?:爍)?|{BLINK_WORDS})"
    return re.compile(rf"{ALARM_NUMBER}h?|\d{{1,4}}\s*號\s*(?:警報|異警)|{blink}\s*{NUM_PATTERN}\s*(?:下|次|times?)?|"
                      rf"{NUM_PATTERN}\s*{blink}(?:\s*times?)?", re.I)


def official(model: str) -> str:
    """bvp -> BVP, oms2c-n015re -> OMS2C-N015RE: the company's spelling when the name, or what is before the first -, is in its table."""
    head = model.partition("-")[0]
    name = {n.casefold(): n for n in asked.registry_names()}.get(head.casefold())
    return name + model[len(head):].upper() if name else model


def product_words(text: str) -> list[str]:
    """What desk.models takes for a model, without the words of letters only that no product or series begins with (PWR, CMD, UVW).
    OMSX is a series in the registry's chapters only; OMS and PJI are what the site itself gives as examples of a model."""
    chapters = json.loads(desk.REGISTRY.read_text("utf-8"))["products"]["canopen"]["product_chapters"]
    names = {n.casefold() for n in (*asked.registry_names(), *chapters, *desk.models(desk.CLARIFY["zh"]))}
    return [w for w in desk.models(text) if re.search(r"\d", w) or any(n.startswith(w.partition("-")[0].casefold()) for n in names)]


def turn(rec: dict) -> dict:
    """One question and its reply as the page showed it, with the manuals it cites."""
    r = conversations.shown(rec)
    return {"request_id": rec["request_id"], "question": rec["question"], "cut": bool(rec.get("question_truncated")),
            "reply": r.get("text") or r.get("reply") or r.get("message") or "",
            "sources": [{"title": s["title"], "page": s["page"]} for s in (r.get("sections") or {}).get("sources") or []]}


def mount_mail(app: FastAPI, T: Tickets, *, store: logstore.LogStore, index, clock, need, json_body, question_of, closed, daily: int):
    """The draft and preview routes and T.reconcile; returns what POST /api/tickets does with a case."""
    outbox, results = store.cfg.outbox, store.cfg.outbox / "results"
    results.mkdir(parents=True, exist_ok=True)
    alarm = alarm_words()

    def turns(rid: str, username: str, until: str) -> list[dict]:
        """The conversation of `rid` up to `until`, redacted turns left out."""
        talk = app.state.conversations.c.get(T.conv.get(rid))
        recs = store.read_at(list(talk["at"])) if talk and talk["owner"] == username else []
        got = [turn(r) for r in sorted(recs, key=lambda r: r["ts_start"]) if isinstance(r["view"], dict) and r["ts_start"] <= until]
        if all(t["request_id"] != rid for t in got):  # kept without its conversation (a day closure, before the desk was on)
            got.append({"request_id": rid, "question": question_of(rid, username) or "", "reply": T.reply.get(rid) or "", "sources": []})
        return got

    def feedback(rid: str, username: str, until: str) -> dict | None:
        """What the asker said is wrong with the reply: their last word up to `until`, when that is "not helpful"."""
        if rid not in index.rating:
            return None
        asked_on = next((conversations.local_day(h["ts"]) for h in index.history[username] if h["request_id"] == rid), "")
        with store.lock:  # as store.records_today
            said = [x for sg in logstore.segments(store.cfg.logs) if sg.date >= asked_on for x in logstore.read_records(sg.path)[0]
                    if x.get("kind") == "feedback" and x["request_id"] == rid and x["ts"] <= until]
        return {"category": said[-1]["category"], "text": said[-1]["correction_text"]} if said and said[-1]["rating"] == "down" else None

    def case_of(rid: str, username: str, category: str, name: str, email: str, details: dict, until: str) -> dict:
        talk = turns(rid, username, until)
        urgent = any(t["request_id"] in T.urgent for t in talk) or any(desk.danger(v) for v in details.values())  # said in the conversation, or in the form
        return {"request_id": rid, "category": category, "urgent": urgent, "name": name, "email": email, "details": details,
                "question": T.asked.get(rid) or question_of(rid, username) or "",  # as it was looked up: "BVP" alone says nothing
                "cut": any(t["request_id"] == rid and t.get("cut") for t in talk),
                "feedback": feedback(rid, username, until), "turns": talk}

    def put(case: dict) -> None:
        for left in (f"{case['request_id']}.json", f"{case['request_id']}.tries"):  # of an earlier mail that failed
            (results / left).unlink(missing_ok=True)
        mail.write_shared(outbox / f"{case['request_id']}.json", case)

    def reconcile() -> None:
        with store.lock:
            if not store.accepting:
                return
            waiting = {p.stem for p in outbox.glob("*.json")}  # before the outcomes: the sender writes one, then deletes the other
            for p in results.glob("*.json"):
                x = T.t.get(p.stem, {})
                try:
                    r = json.loads(p.read_text("utf-8"))
                    state, attempts = r["state"], int(r["attempts"])
                except (OSError, ValueError, KeyError, TypeError):
                    waiting.add(p.stem)  # there is an outcome: never a second mail
                    continue
                if x.get("mail") == "pending" and state in ("sent", "failed"):
                    T.add(store.append({"kind": MAILED, "request_id": p.stem, "state": state, "attempts": attempts, "ts": iso(clock()),
                                        "user": {"username": x["username"], "display_name": x["display_name"]}}))
                with contextlib.suppress(OSError):  # left over: deleted the next time
                    (outbox / p.name).unlink(missing_ok=True)
                    p.unlink()
            for p in outbox.glob("*.tmp"):  # a write that was cut off
                p.unlink(missing_ok=True)
            for rid, x in T.t.items():
                if x.get("mail") == "pending" and rid not in waiting:
                    case = case_of(rid, x["username"], x["category"], x["name"], x["email"], x["details"], x["ts"])
                    try:
                        put(case)
                    except OSError as e:  # it stays "pending" and is put back the next time; the pages do not depend on it
                        print(f"tickets: case {rid[:8]} not in the outbox ({type(e).__name__}); tried again", flush=True)
    T.reconcile = reconcile

    def wanted(u: dict, data) -> tuple[tuple | None, dict]:
        """(what is wrong with the request, or None; the case it asks for)."""
        data = data if isinstance(data, dict) else {}
        rid = data.get("request_id")
        if not isinstance(rid, str) or index.owner.get(rid) != u["username"]:
            return (404, {"error": "not found"}, {}), {}
        name, email, given = data.get("contact_name") or "", data.get("contact_email"), data.get("case_details") or {}
        if (data.get("category") not in CATEGORIES or not isinstance(name, str) or not isinstance(given, dict)
                or any(k not in dict(mail.DETAILS) or not isinstance(v, str) for k, v in given.items())):
            return (400, refused("invalid", data), {}), {}
        email = email.strip() if isinstance(email, str) else ""
        if not mail.is_address(email):
            return (400, refused("email", data), {}), {}
        name, details = mail.one_line(name), {k: mail.one_line(given.get(k, "")) for k, _ in mail.DETAILS}
        if len(name) > NAME_MAX or any(len(v) > DETAIL_MAX for v in details.values()):
            return (413, refused("too long", data, name=NAME_MAX, detail=DETAIL_MAX), {}), {}
        return None, case_of(rid, u["username"], data["category"], name, email, details, iso(clock()))

    def seen(case: dict) -> dict:
        """The mail as the sender will write it, and the mark of exactly this content."""
        r = mail.render(case)
        return {"subject": r["subject"], "text": r["text"], "reply_to": case["email"],
                "preview": hashlib.sha256((case["category"] + "\n" + r["subject"] + "\n" + r["text"]).encode()).hexdigest()}

    def preview(u: dict, data) -> tuple[int, dict, dict]:
        err, case = wanted(u, data)
        return err or (200, seen(case), {})

    def create_case(u: dict, data: dict) -> tuple[int, dict, dict]:
        with store.lock:
            if not store.accepting:
                return closed(data)
            err, case = wanted(u, data)
            if err:
                return err
            rid, src = case["request_id"], data.get("source") or "reply"
            if src not in SOURCES:
                return 400, {"error": "invalid"}, {}
            T.reconcile()
            x = T.t.get(rid)
            if x and (x.get("mail") != "failed" or x["state"] == "answered"):
                return 409, {"error": "exists", "ticket": rid[:8], "mail": x.get("mail")}, {}
            ts = iso(clock())
            if T.mailed_on[u["username"], conversations.local_day(ts)] >= daily:
                return 429, refused("daily", data, n=daily), {}
            if data.get("preview") != seen(case)["preview"]:  # nothing goes out that the asker has not seen
                return 409, refused("changed", data), {}
            T.add(store.append({"kind": CREATED, "request_id": rid, "user": {"username": u["username"], "display_name": u["display_name"]},
                                "actor": u["username"], "category": case["category"], "ticket_note": None, "contact_name": case["name"],
                                "contact_email": case["email"], "case_details": case["details"], "urgent": case["urgent"],
                                "pii_flag": True, "offer": T.offer.get(rid), "source": src, "ts": ts}))
            with contextlib.suppress(OSError):  # the case is in the log: reconcile() puts the file back
                put(case)
        return 200, {"ok": True, "ticket": rid[:8], "mail": "pending"}, {}

    @app.get("/api/tickets/draft")
    def draft_api(request: Request, request_id: str):
        """What the form starts with: the model and the alarm the conversation already names (fixed rules, no model call)."""
        u, s, err = need(request)
        if err:
            return err
        if index.owner.get(request_id) != u["username"]:
            return JSONResponse({"error": "not found"}, status_code=404)
        texts = turns(request_id, u["username"], iso(clock()))
        texts = texts[[t["request_id"] for t in texts].index(request_id)::-1]  # this one, then the ones before it, the latest first
        models = next((m for t in texts if (m := list(dict.fromkeys(official(x) for x in product_words(t["question"]))))), [])
        now = T.asked.get(request_id) or texts[0]["question"]
        old = [t["question"] for t in texts[1:] if not (product_words(now) and t["request_id"] in T.settled)]  # a new question, not that alarm
        series = lambda names: {n.partition("-")[0].casefold() for n in names}  # noqa: E731
        same = [q for q in (now, *old) if not (named := series(product_words(q))) or named & series(models)]  # not the alarm of another product
        return {"contact_name": u["display_name"], "case_details": {"model": "、".join(models),
                "alarm": next((m[0].strip() for q in same if (m := alarm.search(q))), "")}}

    @app.post("/api/tickets/preview")
    async def preview_api(request: Request):
        u, s, err = need(request, request.headers.get("x-csrf-token"))
        if err:
            return err
        data = await json_body(request)
        if data is None:
            return JSONResponse({"error": "bad json"}, status_code=400)
        code, body, hdr = await run_in_threadpool(preview, u, data)
        return JSONResponse(body, status_code=code, headers=hdr)

    return create_case
