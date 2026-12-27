"""Deploy-1 web process (items 2, 6, 8, 10, 13, 15, 17, 18, 20, 25): FastAPI on uvicorn, HTTPS only.

Login, sessions, pages, feedback; the single log writer. Does not import torch or OpenVINO (test: 30 web-imports).
The level used for a request is the session user's level read server-side at each request (item 13).

  deploy/.venv/bin/python -m deploy.app            (reads <releases>/current, serves https on cfg.port)
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import secrets
import threading
import time
import urllib.parse
import uuid
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")  # item 29
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from starlette.concurrency import run_in_threadpool
from jinja2 import DictLoader, Environment
from markupsafe import Markup, escape

import asked
import desk
import door
import reply_language
import turn
import wish
from deploy import conversations, docgap, inputs, logstore, mail, tickets, worker
from deploy.auth import COOKIE, PRE_COOKIE, ROLES, Auth, AuthError
from deploy.config import LEVELS, REPO, TZ, Config, iso, level_rank, T48_MODES, desk_on, hr_on, human_mail_on, pageline_on, t48_conf, turn_on, chatwrite_on, door_on, held_on, keep_on, lang_on, nowabout_on, utcnow

CATEGORIES = ("wrong_fact", "wrong_product", "missing_info", "not_in_docs", "outdated_doc", "bad_citation", "unclear", "other")
ERRATA_CATEGORIES = ("wrong_fact", "outdated_doc", "bad_citation")  # item 23
NOTICE = "提問會連同您的姓名記錄，用於改善技術文件；請勿貼上客戶個人資料。"  # item 20
LOGIN_FAILED = "帳號或密碼不正確，或嘗試次數過多。請重新輸入；仍無法登入時，請於 15 分鐘後再試。"  # one text: a lock is not told apart
MAX_BODY = 16 * 1024  # item 10: a request body larger than this is refused before parsing
_GET = object()


class BodyTooLarge(Exception):
    pass


MSG = {"rejected_input": "問題太長，請縮短", "empty": "請輸入問題", "outside_hours": "服務時間外",
       "rejected_busy": "系統忙碌中，請稍後再試", "rate": "提問次數過多，請稍後再試", "refused_guard": "服務暫停，請稍後再試",
       "error": "系統錯誤，請稍後再試",
       # Prod-1 (t48) fixed messages, zh only (item 6); nothing from an exception reaches the client
       "invalid": "輸入格式不正確", "level": "您的帳號權限無法使用此服務",
       "error_llm": "語言模型暫時無法連線，請稍後再試", "error_timeout": "回答逾時，請稍後再試", "error_internal": "系統錯誤，請稍後再試",
       "conversation": "這段對話已不在清單中，請按「新對話」再問一次。",
       "WorkerUnavailable": "系統啟動中，請稍後再試"}  # Cloud-Trial-1 CT-15
MSG_EN = {"rejected_input": "The question is too long; please shorten it.", "empty": "Please type a question.", "outside_hours": "The service is closed right now.",
          "rejected_busy": "The system is busy. Please try again in a moment.", "rate": "Too many questions in a short time. Please try again in a moment.",
          "refused_guard": "The service is paused. Please try again later.", "invalid": "The input could not be read.",
          "level": "Your account has no access to this service.", "error_llm": "The language model cannot be reached. Please try again in a moment.",
          "error_timeout": "The answer took too long. Please try again in a moment.", "error_internal": "A system error. Please try again in a moment.",
          "conversation": "This conversation is no longer in the list. Please press \"New chat\" and ask again.",
          "WorkerUnavailable": "The system is starting. Please try again in a moment."}  # DEXRAG_LANG; the same keys as t48 uses of MSG


def msg(key: str) -> str:
    return (MSG_EN if reply_language.ANSWER_IN.get() == "en" else MSG)[key]


T48_SCHEMA = 3  # the t48 response / record schema (item 5 completes the record; 3: Flow-1 adds `flow`)
T48_HTTP = {"error_llm": 503, "error_timeout": 504, "error_internal": 500, "WorkerUnavailable": 503}
# CT-15: the worker cannot be reached (restarting) or answers that it is not ready yet (WorkerNot<State>, worker.py) ->
# 503 + Retry-After, never 500; the record keeps the original error_class
WORKER_RETRY_AFTER = "15"
UNRECORDED = {"zh": ("系統暫時無法儲存資料。", "這一題沒有存下來，也沒有轉給人員。"),
              "en": ("the system cannot store data right now.", "This question was not saved and was not passed to our staff.")}
# Cloud-Trial-1 (Answer-1 review): engine-internal reply keys, kept in the record and never sent to the user
INTERNAL_REPLY_KEYS = ("trace", "truth")
# item 17: every request record carries all of these keys (None when not applicable)
REQUEST_FIELDS = ("request_id", "user", "user_level", "role", "client_ip", "ts_start", "ts_end", "question", "question_nfkc",
                  "n_tokens_rr", "pii_flag", "mode", "release_id", "tier_map_sha256", "tier_corpus_sha256", "query_tokens",
                  "route", "candidates", "identifiers", "hits", "hit_terms", "gate_nonfrozen", "package_id", "schema_version",
                  "decision", "answer", "answer_products", "citations", "answer_check", "warnings", "models", "latency_ms",
                  "status", "error_class", "record_level", "question_truncated")
HISTORY_SAID = {"ok": "已回覆", "error": "系統錯誤", "rejected_busy": "系統忙碌", "rejected_rate": "提問過於頻繁", "rejected_input": "輸入未受理",
                "outside_hours": "服務時間外", "refused_guard": "服務暫停", "refused_level": "權限不足"}  # a record's status on the asker's page
MINIMAL_FIELDS = ("request_id", "user", "ts", "status")  # outside_hours (item 2)

TEMPLATES = {
    "base.html": """<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dexmart 技術文件查詢</title><style nonce="{{ nonce }}">body{font-family:sans-serif;max-width:60rem;margin:1rem auto;padding:0 1rem}
.banner{background:#fff4d6;padding:.5rem;border:1px solid #e0c060}.ev{border-top:1px solid #ccc;padding:.5rem 0}table{border-collapse:collapse}
td{border:1px solid #ccc;padding:2px 4px}.notice{color:#555;font-size:.9rem}.hidden{display:none}</style></head><body>
{% if user %}<form method="post" action="/logout"><input type="hidden" name="csrf" value="{{ csrf }}">{{ user.display_name }}（{{ user.role }}）
<a href="/">查詢</a> <a href="/history">我的紀錄</a>{% if user.role == 'admin' %} <a href="/admin">管理</a>{% endif %}
{% if user.role in ('curator','rd') %} <a href="/rd">文件缺口</a>{% endif %} <a href="/tickets">我的工單</a>
{% if user.role in ('rd','admin') %} <a href="/rd/tickets">轉人工佇列</a>{% endif %} <button>登出</button></form>{% endif %}
{% block body %}{% endblock %}</body></html>""",
    # the company look (docs/briefs/2026-12-22/15-look-brand.md), shared by the login page and the asker's tickets page
    "brand.css": """:root{color-scheme:light;--teal:#00b4a0;--tint:#e0f6f3;--fade:linear-gradient(90deg,#91dfd6 0%,#b7eae4 20%,#d4f2ef 40%,#eaf9f7 60%,#f8fdfc 80%,#fff 100%);
--soft:#f7f8f8;--line:#dedede;--edge:#767676;--ink:#000;--ink2:#333;--mute:#595959;--red:#9b2525;
--head:"Gill Sans","Gill Sans MT","Source Han Sans TC","Noto Sans TC","Noto Sans CJK TC","PingFang TC","Microsoft JhengHei",system-ui,sans-serif;font-size:16px}
@media (min-width:1700px){:root{font-size:20px}}
*{box-sizing:border-box}[hidden]{display:none!important}html,body{margin:0;height:100%}h1,h2,p{margin:0}h1,h2{font-family:var(--head)}
body{background:#fff;color:var(--ink);font-family:Calibri,"Source Han Sans TC","Noto Sans TC","Noto Sans CJK TC","PingFang TC","Microsoft JhengHei",system-ui,sans-serif;line-height:1.6;overflow-wrap:anywhere}
button,input{font:inherit;color:inherit}button{cursor:pointer}:focus-visible{outline:3px solid var(--ink);outline-offset:2px}.logo{display:block;width:auto}""",
    "logo.svg": '''<svg xmlns="http://www.w3.org/2000/svg" class="logo" role="img" aria-label="DEXMART" viewBox="0 0 559.57 130.18"><path fill="#000000" d="M 10.61 79.43 L 23.42 79.43 C 30.72 79.43 35.90 78.31 38.95 76.08 C 41.99 73.84 43.52 70.15 43.52 65.00 C 43.52 60.42 42.25 56.95 39.72 54.58 C 37.19 52.22 33.45 51.04 28.51 51.04 L 10.61 51.04 Z M 0.00 87.88 L 0.00 43.02 L 28.43 43.02 C 36.79 43.02 43.22 44.94 47.72 48.79 C 52.22 52.64 54.47 58.10 54.47 65.17 C 54.47 69.36 53.59 73.13 51.84 76.48 C 50.09 79.84 47.61 82.47 44.42 84.40 C 42.44 85.62 39.97 86.50 37.03 87.05 C 34.08 87.60 30.30 87.88 25.71 87.88 Z M 0.00 87.88 "/><path fill="#000000" d="M 526.99 87.88 L 537.67 87.88 L 537.67 51.17 L 559.57 51.17 L 559.57 43.02 L 505.09 43.02 L 505.09 51.17 L 526.99 51.17 Z M 526.99 87.88 "/><path fill="#000000" d="M 168.23 73.46 L 155.33 87.87 L 140.99 87.88 L 161.06 65.45 L 140.99 43.02 L 155.32 43.02 L 168.23 57.44 L 181.13 43.02 L 195.46 43.02 L 175.39 65.45 L 195.46 87.88 L 181.12 87.87 Z M 168.23 73.46 "/><path fill="#000000" d="M 81.17 69.52 L 81.17 79.73 L 124.96 79.73 L 124.96 87.88 L 70.49 87.88 L 70.49 43.02 L 124.96 43.02 L 124.96 51.17 L 81.17 51.17 L 81.17 61.37 L 115.18 61.37 L 115.18 69.52 Z M 81.17 69.52 "/><path fill="#000000" d="M 309.56 43.02 L 309.56 87.88 L 298.95 87.88 L 298.95 57.43 L 280.79 83.80 L 278.79 83.80 L 260.62 57.43 L 260.62 87.88 L 250.01 87.88 L 250.01 43.02 L 260.62 43.02 L 279.79 70.88 L 298.95 43.02 Z M 309.56 43.02 "/><path fill="#000000" d="M 409.54 87.88 L 421.79 87.88 L 396.68 43.02 L 386.00 43.02 L 360.90 87.88 L 373.14 87.88 L 378.86 77.66 L 403.82 77.66 Z M 399.27 69.51 L 383.42 69.51 L 391.34 55.35 Z M 399.27 69.51 "/><path fill="#000000" d="M 231.96 109.25 C 221.24 97.64 214.70 82.13 214.70 65.09 C 214.70 29.14 243.84 0.00 279.79 0.00 C 296.82 0.00 312.34 6.55 323.94 17.27 L 316.38 24.82 C 306.71 16.03 293.86 10.66 279.79 10.66 C 249.77 10.66 225.35 35.08 225.35 65.09 C 225.35 79.17 230.72 92.01 239.52 101.69 Z M 231.96 109.25 "/><path fill="#00B4A0" d="M 235.74 113.02 C 247.33 123.68 262.80 130.18 279.79 130.18 C 315.73 130.18 344.88 101.04 344.88 65.09 C 344.88 48.11 338.37 32.64 327.71 21.05 L 320.25 28.72 C 328.93 38.37 334.22 51.12 334.22 65.09 C 334.22 95.11 309.80 119.53 279.79 119.53 C 265.76 119.53 252.96 114.20 243.30 105.46 Z M 235.74 113.02 "/><path fill="#000000" d="M 447.41 70.40 L 464.48 70.40 L 477.78 87.88 L 491.21 87.88 L 477.84 70.40 L 481.79 70.40 C 485.92 70.40 489.27 67.05 489.27 62.92 L 489.27 50.50 C 489.27 46.36 485.92 43.02 481.79 43.02 L 436.73 43.02 L 436.73 87.88 L 447.41 87.88 Z M 447.41 62.25 L 447.41 51.17 L 476.04 51.17 C 477.45 51.17 478.59 52.30 478.59 53.71 L 478.59 59.71 C 478.59 61.11 477.45 62.25 476.04 62.25 Z M 447.41 62.25 "/></svg>''',
    "login.html": """<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>登入｜技術支援助理</title><link rel="icon" href="data:,"><style nonce="{{ nonce }}">{% include "brand.css" %}
.login{min-height:100vh;min-height:100dvh;display:grid;grid-template-columns:minmax(0,46fr) minmax(0,54fr)}
.cover{background:var(--fade);display:flex;flex-direction:column;justify-content:space-between;padding:3rem 3.4rem}.cover .logo{height:4rem;align-self:flex-start}
.big{font-family:var(--head);font-size:2.9rem;font-weight:700;line-height:1.3}.co{font-size:1.15rem;margin-top:.6rem;font-weight:500}.fine{color:var(--ink2);font-size:1rem}
.card{align-self:center;justify-self:center;width:min(100% - 3rem,24rem)}h1{font-size:1.9rem}
.field{margin-top:1.1rem}.field label{display:block;font-weight:600;font-size:.95rem;margin-bottom:.35rem}
.box{display:flex;border-bottom:2px solid var(--edge)}.box:focus-within{border-color:var(--ink);box-shadow:0 2px 0 var(--ink)}
.box input{flex:1;min-width:0;border:0;outline:0;background:transparent;padding:.7rem .1rem;font-size:1.05rem}.box:has([aria-invalid]){border-color:var(--red)}
.box button{border:0;background:transparent;padding:0 .95rem;font-weight:600;font-size:.9rem}
.go{width:100%;margin-top:1.6rem;padding:.8rem;border:0;border-radius:.5rem;background:var(--teal);font-weight:600;font-size:1.05rem}.go:hover{background:#91dfd6}
.alert{margin-top:1.1rem;padding:.65rem .85rem;border-radius:.5rem;background:#fcebeb;color:var(--red);border:1px solid #e9b9b9;font-size:.95rem;font-weight:600}
.alert.info{background:var(--soft);color:var(--ink);border-color:var(--edge)}
@media (max-width:760px){.login{grid-template-columns:1fr;grid-template-rows:auto 1fr}.cover{border-bottom:1px solid var(--teal);padding:1.6rem 1.5rem 1.8rem;gap:1.4rem}
.cover .logo{height:2rem}.big{font-size:1.7rem}.co{font-size:.95rem;margin-top:.2rem}.cover .fine{display:none}.card{align-self:start;margin:2rem 0}h1{font-size:1.4rem}}
</style></head><body><div class="login"><section class="cover">{% include "logo.svg" %}
<div><p class="big">技術支援助理</p><p class="co">創盟電子工業股份有限公司</p></div><p class="fine">答案依據產品手冊，規格以原廠手冊為準</p></section>
<main class="card"><h1>登入</h1>{% if error %}<p class="alert" id="login-alert" role="alert">{{ error }}</p>
{% elif expired %}<p class="alert info" id="login-alert" role="status">登入已逾時，請重新登入。</p>{% endif %}
<form method="post" action="/login"><input type="hidden" name="csrf" value="{{ pre }}">
<div class="field"><label for="username">帳號</label><div class="box"><input id="username" name="username" value="{{ username or '' }}" autocomplete="username" autocapitalize="none" spellcheck="false" required
{% if error %}aria-invalid="true" aria-describedby="login-alert"{% else %}autofocus{% endif %}></div></div>
<div class="field"><label for="password">密碼</label><div class="box"><input type="password" id="password" name="password" autocomplete="current-password" required
{% if error %}aria-invalid="true" aria-describedby="login-alert" autofocus{% endif %}><button type="button" id="show-pw" aria-label="顯示密碼" aria-pressed="false">顯示</button></div></div>
<button type="submit" class="go">登入</button></form></main></div>
<script nonce="{{ nonce }}">(function(){var p=document.getElementById('password'),b=document.getElementById('show-pw');
function show(on){p.type=on?'text':'password';b.textContent=on?'隱藏':'顯示';b.setAttribute('aria-pressed',String(on));b.setAttribute('aria-label',on?'隱藏密碼':'顯示密碼');}
b.addEventListener('click',function(){show(p.type==='password');p.focus();});
p.form.addEventListener('submit',function(){show(false);});})();</script></body></html>""",
    "ask.html": """{% extends "base.html" %}{% block body %}<p class="banner">{{ banner }}</p>{% if extra_banner %}<p class="banner">{{ extra_banner }}</p>{% endif %}
<p class="notice">{{ notice }}</p><form method="post" action="/ask"><input type="hidden" name="csrf" value="{{ csrf }}">
<textarea name="question" rows="3" cols="60" maxlength="2000">{{ question or '' }}</textarea><button>查詢</button></form>
{% if message %}<p>{{ message }}</p>{% endif %}
{% if result %}{% for e in result.evidence %}<div class="ev"><b>{{ e.rank }}. {{ e.title }}</b> — {{ e.section_path|join(' › ') }}，頁 {{ e.pages|join(', ') }}
<small>［{{ e.citation }}］</small><div>{{ render(e.text) }}</div></div>{% endfor %}
{% if result.request_id %}<form method="post" action="/feedback"><input type="hidden" name="csrf" value="{{ csrf }}"><input type="hidden" name="request_id" value="{{ result.request_id }}">
<button name="rating" value="up">👍</button><button name="rating" value="down" id="down">👎</button>
<div id="corr" class="hidden"><select name="category"><option value="">類別</option>{% for c in categories %}<option>{{ c }}</option>{% endfor %}</select>
<textarea name="correction_text" maxlength="2000"></textarea><button name="rating" value="down">送出更正</button></div></form>
<script nonce="{{ nonce }}">document.getElementById('down').addEventListener('click',function(e){var c=document.getElementById('corr');if(c.className){e.preventDefault();c.className='';}});</script>
{% endif %}{% endif %}{% endblock %}""",
    "history.html": """<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>我的紀錄｜技術支援助理</title><link rel="icon" href="data:,"><style nonce="{{ nonce }}">{% include "brand.css" %}
.top{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem 1.2rem;background:var(--fade);border-bottom:1px solid var(--teal);padding:.9rem 1.5rem}.top .logo{height:1.8rem;margin-right:auto}
.top a{color:var(--ink)}.top button{border:0;background:transparent;padding:0;text-decoration:underline}
main{width:min(100% - 2rem,62rem);margin:0 auto;padding:2rem 0 3rem}h1{font-size:1.9rem}.list{margin-top:1.2rem;border-top:2px solid var(--teal)}
.list div{padding:.8rem 0;border-bottom:1px solid var(--line)}.meta{color:var(--mute);font-size:.95rem}</style></head><body>
<form class="top" method="post" action="/logout"><input type="hidden" name="csrf" value="{{ csrf }}">{% include "logo.svg" %}<a href="/">回到對話</a>
<a href="/tickets">{{ '我的案件' if mail else '我的工單' }}</a><span>{{ user.display_name }}</span><button>登出</button></form>
<main><h1>我的紀錄</h1><section class="list">{% for h in items %}<div><p class="meta">{{ h.ts|local }}　{{ said.get(h.status, '未回覆') }}{% if h.rating %}　{{ '有幫助' if h.rating == 'up' else '沒幫助' }}{% endif %}</p>
<p>{{ h.question or '' }}</p></div>{% else %}<div>目前沒有紀錄。</div>{% endfor %}</section></main></body></html>""",
    "admin.html": """{% extends "base.html" %}{% block body %}<h1>管理</h1><pre>{{ metrics }}</pre>{% endblock %}""",
    "rd.html": """{% extends "base.html" %}{% block body %}<h1>文件缺口（{{ level }}）</h1>{% for name, body in views %}<h2>{{ name }}</h2><pre>{{ body }}</pre>{% endfor %}{% endblock %}""",
}


def render_text(text: str) -> Markup:
    """Item 8: evidence text escaped; Markdown table rows become <table><tr><td> with escaped cells only."""
    out, rows = [], []

    def flush():
        if rows:
            out.append("<table>" + "".join("<tr>" + "".join(f"<td>{escape(c)}</td>" for c in r) + "</tr>" for r in rows) + "</table>")
            rows.clear()
    for ln in text.split("\n"):
        s = ln.strip()
        if s.startswith("|") and s.endswith("|") and len(s) > 1:
            cells = [c.strip() for c in s[1:-1].split("|")]
            if not all(set(c) <= set("-: ") for c in cells):
                rows.append(cells)
            continue
        flush()
        out.append(f"{escape(ln)}<br>")
    flush()
    return Markup("".join(out))


class RateLimiter:
    def __init__(self, per_min: int, per_day: int, clock=time.time):
        self.per_min, self.per_day, self.clock = per_min, per_day, clock
        self.hits: dict[str, collections.deque] = collections.defaultdict(collections.deque)
        self.open: collections.Counter = collections.Counter()  # login -> its questions not answered yet
        self.lock = threading.Lock()

    def enter(self, login: str, most: int) -> bool:
        """A place for one more question of this login, given back with leave(); False: it already has `most`."""
        with self.lock:
            if self.open[login] >= most:
                return False
            self.open[login] += 1
            return True

    def leave(self, login: str) -> None:
        with self.lock:
            self.open[login] -= 1
            self.open += collections.Counter()  # drops the logins at zero

    def allow(self, user: str) -> bool:
        now = self.clock()
        with self.lock:
            d = self.hits[user]
            while d and now - d[0] > 86400:
                d.popleft()
            if len(d) >= self.per_day or sum(1 for t in d if now - t < 60) >= self.per_min:
                return False
            d.append(now)
            return True


class Index:
    """In-memory request_id -> owner / own history, rebuilt from the logs at start (web process = dexrag)."""

    def __init__(self):
        self.owner: dict[str, str] = {}
        self.history: dict[str, list[dict]] = collections.defaultdict(list)
        self.rating: dict[str, str] = {}
        self.hits: dict[str, list[str]] = {}

    def add(self, rec: dict) -> None:
        if rec.get("kind") == "request" and rec.get("user"):
            u = rec["user"]["username"]
            self.owner[rec["request_id"]] = u
            self.hits[rec["request_id"]] = [h["chunk_id"] for h in rec.get("hits") or []]
            self.history[u].append({"request_id": rec["request_id"], "ts": rec.get("ts_start") or rec.get("ts"),
                                    "question": rec.get("question"), "status": rec["status"]})
        elif rec.get("kind") == "feedback":
            self.rating[rec["request_id"]] = rec["rating"]

    def load(self, logs: Path) -> None:
        for sg in logstore.segments(logs):
            for x in logstore.read_records(sg.path)[0]:
                self.add(x)


def create_app(cfg: Config, release: dict, *, clock=utcnow, checker=None, workers: dict | None = None,
               store: logstore.LogStore | None = None, auth: Auth | None = None, scheduler: bool = False) -> FastAPI:
    """release: the manifest dict (+ release_id). workers: {level: socket path}; default = cfg.socket(level) for every
    enabled level (v1: L3)."""
    cfg.ensure()
    store = store or logstore.LogStore(cfg, clock=clock)
    auth = auth or Auth(cfg)
    t48 = release.get("backend", "search") == "t48"  # Prod-1 item 2; the search path below is unchanged
    t48c = t48_conf(release) if t48 else None  # refuses a release without a budget per mode or DEXRAG_MVP=3 (review fix 3)
    desk_c = t48c["contact"] if t48 and desk_on(t48c) else None  # the service desk (desk.py), its contact lines; None = off
    mail_conf = mail.load_conf(cfg.mail_config) if t48 and human_mail_on(t48c) else None  # cases go by mail; None = off
    doors = t48 and door_on(t48c)  # what a message is, read by the model (door.py)
    langs = t48 and lang_on(t48c)  # the language of the reply is decided once (reply_language.py)
    buttons = (desk.MAILED if mail_conf else ()) + (desk.ENGLISH if langs else ())
    say = lambda reply: desk.mailed(reply, buttons)  # noqa: E731 — its sentences name the buttons of the page
    modes = ("auto",) if t48 and hr_on(t48c) else T48_MODES  # H1: general / think would pass the hand-off by
    # t48: no Checker (gte-rr / granite tokenizers, absent on the GPU host) and no search import (item 2)
    checker = checker or (None if t48 else inputs.Checker(cfg.hf_cache, cfg.max_chars, cfg.rr_token_cap))
    enabled = release["config"]["enabled_levels"]
    workers = workers if workers is not None else {lv: cfg.socket(lv) for lv in enabled}
    rate = release["config"].get("rate") if t48 else None  # t48: the release's pinned limits (item 8); search: cfg
    limiter = RateLimiter(*((rate["per_min"], rate["per_day"]) if rate else (cfg.rate_per_min, cfg.rate_per_day)),
                          clock=lambda: clock().timestamp())
    index = Index()
    index.load(cfg.logs)
    env = Environment(loader=DictLoader(TEMPLATES | tickets.TEMPLATES), autoescape=True)
    env.globals["render"] = render_text
    env.filters["local"] = lambda ts: dt.datetime.fromisoformat(ts).astimezone(TZ).strftime("%Y/%m/%d %H:%M") if ts else ""
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.store, app.state.auth, app.state.index, app.state.release = store, auth, index, release

    if t48:
        banner = None
    else:
        from deploy import search as S
        banner = S.BANNER

    @app.middleware("http")
    async def headers(request: Request, call_next):
        request.state.nonce = secrets.token_urlsafe(16)
        resp = await call_next(request)
        n = request.state.nonce
        resp.headers["Content-Security-Policy"] = (f"default-src 'self'; script-src 'nonce-{n}'; style-src 'nonce-{n}'; "
                                                   "img-src 'self' data:; "  # the page's logo is a data: PNG
                                                   "frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Cache-Control"] = "no-store"
        return resp

    def page(request: Request, name: str, code: int = 200, **kw) -> HTMLResponse:
        return HTMLResponse(env.get_template(name).render(nonce=request.state.nonce, **kw), status_code=code)

    async def read_body(request: Request) -> bytes:
        """At most MAX_BODY bytes (item 10); a larger body raises BodyTooLarge before any parsing or tokenizing."""
        if int(request.headers.get("content-length") or 0) > MAX_BODY:
            raise BodyTooLarge()
        out = b""
        async for chunk in request.stream():
            out += chunk
            if len(out) > MAX_BODY:
                raise BodyTooLarge()
        return out

    async def form(request: Request) -> dict:
        body = (await read_body(request)).decode("utf-8", "replace")
        return {k: v[0] for k, v in urllib.parse.parse_qs(body, keep_blank_values=True).items()}

    @app.exception_handler(BodyTooLarge)
    async def too_large(request: Request, exc: BodyTooLarge):
        return JSONResponse({"status": "rejected_input", "message": MSG["rejected_input"]}, status_code=413)

    def current(request: Request) -> tuple[dict | None, dict | None]:
        s = auth.session(request.cookies.get(COOKIE))
        if s is None:
            return None, None
        u = auth.user(s["user"])  # level read server-side at every request (items 13, 15)
        return (u, s) if u else (None, None)

    def ip(request: Request) -> str:
        return request.client.host if request.client else ""

    def auth_event(event: str, username: str, display: str | None, request: Request) -> None:
        index_rec = store.append({"kind": "auth", "request_id": "auth-" + uuid.uuid4().hex, "event": event,
                                  "user": {"username": username, "display_name": display}, "client_ip": ip(request),
                                  "ts": iso(clock())})
        return index_rec

    def set_cookie(resp: Response, name: str, value: str, max_age: int | None = None) -> None:
        resp.set_cookie(name, value, max_age=max_age, httponly=True, secure=True, samesite="strict", path="/")

    # --- health ---
    @app.get("/healthz")
    def healthz():
        return {"ok": True}

    def ready_status() -> tuple[dict, bool]:
        out, ok = {"log_writable": False, "workers": {}}, True
        try:
            out["log_writable"] = store.fd is not None and store.active.exists()
        except Exception:  # noqa: BLE001
            pass
        ok &= out["log_writable"]
        for lv, sp in workers.items():
            try:
                st = worker.ask(sp, {"op": "status"}, timeout=5)
            except (OSError, ValueError):
                st = {"state": "down"}
            keys = ("state", "reason", "warm", "manifest_ok", "mode", "queue") + (("llm_ok",) if t48 else ())  # review fix 5
            out["workers"][lv] = {k: st.get(k) for k in keys}
            ok &= st.get("state") == "ready" and bool(st.get("warm")) and bool(st.get("manifest_ok"))
            ok &= not t48 or st.get("llm_ok") is True  # item 6: the worker probes the LLM endpoint
        out["ready"] = bool(ok)
        return out, bool(ok)

    @app.get("/readyz")
    def readyz():
        out, ok = ready_status()
        return JSONResponse(out, status_code=200 if ok else 503)

    def mark_ready_once(state: dict) -> bool:
        """CT-10': the first time this process is ready, one `web_ready` line in <state>/run/uptime.jsonl (boot -> usable)."""
        if state.get("done") or not ready_status()[1]:
            return False
        from deploy import ops
        ops.uptime_append(cfg, "web_ready", clock(), pid=os.getpid())
        state["done"] = True
        return True
    app.state.mark_ready_once = mark_ready_once

    # --- login ---
    def login_form(request: Request, code: int = 200, **kw) -> HTMLResponse:
        pre = auth.pre_token()
        resp = page(request, "login.html", code, pre=pre, **kw)
        set_cookie(resp, PRE_COOKIE, pre, 600)
        return resp

    @app.get("/login")
    def login_page(request: Request):
        # a session cookie without a session: idle or too old (a logout deletes the cookie)
        if current(request)[0] is not None:  # the browser's Back: a login form would look like a logout
            return RedirectResponse("/", status_code=303)
        return login_form(request, expired=bool(request.cookies.get(COOKIE)))

    @app.post("/login")
    async def login(request: Request):
        f = await form(request)
        if not auth.check_pre(request.cookies.get(PRE_COOKIE), f.get("csrf")):
            return login_form(request, 403, expired=True)  # most often a login page left open for more than 10 minutes
        username = f.get("username", "").strip()  # a blank taken along by copy or by a phone's keyboard; the password stays as typed
        u = auth.user(username)
        try:
            cookie, _ = await run_in_threadpool(auth.login, username, f.get("password", ""))
        except AuthError as e:
            auth_event("locked" if str(e) == "locked" else "login_fail", username if u else "(unknown)",
                       u["display_name"] if u else None, request)
            return login_form(request, 401, username=username, error=LOGIN_FAILED)
        auth_event("login_ok", username, u["display_name"], request)
        resp = RedirectResponse("/", status_code=303)
        set_cookie(resp, COOKIE, cookie)
        resp.delete_cookie(PRE_COOKIE, path="/")
        return resp

    def need(request: Request, csrf: str | None | object = _GET, roles: tuple = ROLES):
        """csrf: the token sent with a state-changing request (required, even when absent); _GET for read-only pages."""
        u, s = current(request)
        if u is None:
            return None, None, JSONResponse({"error": "login"}, status_code=401)
        if csrf is not _GET and not (isinstance(csrf, str) and csrf
                                     and secrets.compare_digest(csrf.encode("utf-8"), s["csrf"].encode("utf-8"))):
            return None, None, JSONResponse({"error": "csrf"}, status_code=403)
        if u["role"] not in roles:
            return None, None, JSONResponse({"error": "forbidden"}, status_code=403)
        return u, s, None

    @app.post("/logout")
    async def logout(request: Request):
        f = await form(request)
        u, s, err = need(request, f.get("csrf"))
        if err:  # no session left: nothing to end. The cookie stays: a post from another site comes without it (SameSite)
            return RedirectResponse("/login", status_code=303) if err.status_code == 401 else err
        await run_in_threadpool(auth.logout, request.cookies.get(COOKIE))
        auth_event("logout", u["username"], u["display_name"], request)
        resp = RedirectResponse("/login", status_code=303)
        resp.delete_cookie(COOKIE, path="/")
        return resp

    # --- ask ---
    def worker_banner(lv: str) -> str | None:
        try:
            return worker.ask(workers[lv], {"op": "status"}, timeout=2).get("banner")
        except (OSError, KeyError):
            return None

    def handle_ask(u: dict, raw: str, client_ip: str) -> tuple[int, dict, dict]:
        rid = str(uuid.uuid4())  # one request_id per submission, at receipt (item 17)
        t0 = clock()
        pt0 = time.perf_counter()
        who = {"username": u["username"], "display_name": u["display_name"]}
        lv = u["level"]
        rel = release
        if not cfg.in_window(t0) or not store.accepting:
            rec = {"kind": "request", "request_id": rid, "user": who, "ts": iso(t0), "status": "outside_hours"}
            store.append(rec)
            index.add(rec)
            return 503, {"request_id": rid, "status": "outside_hours", "message": MSG["outside_hours"], "evidence": []}, {"Retry-After": "3600"}
        store.append({"kind": "request_start", "request_id": rid, "user": who, "user_level": lv, "role": u["role"],
                      "client_ip": client_ip, "ts_start": iso(t0), "mode": rel.get("mode", "search"), "release_id": rel["release_id"]})
        rec = dict.fromkeys(REQUEST_FIELDS) | {"kind": "request", "request_id": rid, "user": who, "user_level": lv,
                                               "role": u["role"], "client_ip": client_ip, "ts_start": iso(t0),
                                               "mode": rel.get("mode", "search"), "release_id": rel["release_id"],
                                               "tier_map_sha256": rel["access_levels_sha256"],
                                               "tier_corpus_sha256": (rel["tiers"].get(lv) or {}).get("tier_corpus_sha256"),
                                               "record_level": lv}
        if inputs.utf8_ok(raw):
            chk = checker.check(raw)
        else:  # review fix 2: lone surrogates are rejected at the trust boundary, the record keeps a loggable copy
            q_bad = inputs.clean(inputs.utf8_safe(raw))
            chk = {"question": q_bad, "question_nfkc": inputs.nfkc(q_bad), "n_tokens_rr": None, "ok": False, "reason": "encoding"}
        q_log, n_log = chk["question"], chk["question_nfkc"]
        if chk["reason"] == "chars":  # an over-long rejected input is not stored whole
            q_log, n_log = q_log[:cfg.max_chars], n_log[:cfg.max_chars]
            rec["question_truncated"] = True
        rec |= {"question": q_log, "question_nfkc": n_log, "n_tokens_rr": chk["n_tokens_rr"],
                "pii_flag": inputs.pii_flag(n_log)}
        lat = {"input_check_ms": round((time.perf_counter() - pt0) * 1000, 1)}
        code, body, hdr = 200, {"request_id": rid, "evidence": [], "banner": banner}, {}
        if not chk["ok"]:
            rec |= {"status": "rejected_input", "error_class": chk["reason"]}
            code, body = (400 if chk["reason"] in ("empty", "encoding") else 413), body | {
                "status": "rejected_input", "message": MSG[{"empty": "empty", "encoding": "invalid"}.get(chk["reason"], "rejected_input")]}
        elif not limiter.allow(u["username"]):
            rec |= {"status": "rejected_rate", "error_class": "RateLimit"}
            code, body, hdr = 429, body | {"status": "rejected_rate", "message": MSG["rate"]}, {"Retry-After": "60"}
        else:
            sp = workers.get(lv)
            try:
                if sp is None:
                    raise ConnectionError("no worker for this level")
                resp = worker.ask(sp, {"op": "ask", "request_id": rid, "question": chk["question"], "user_level": lv})
            except (OSError, ValueError):
                resp = {"status": "error", "error_class": "WorkerUnavailable"}
            st = resp.get("status", "error")
            rec |= {"status": st, "error_class": resp.get("error_class")}
            lat |= resp.get("timing") or {}
            if st == "ok":
                log = resp["log"]
                rec |= {k: log.get(k) for k in log if k in REQUEST_FIELDS} | {"record_level": resp["record_level"]}
                body |= {"status": "ok", "evidence": resp["display"]}
                if resp.get("answer") is not None:
                    body |= {"answer": resp["answer"], "citations": resp["citations"], "package_id": log.get("package_id")}
                if resp.get("banner"):
                    body["extra_banner"] = resp["banner"]
            elif st == "rejected_busy":
                code, body, hdr = 503, body | {"status": st, "message": MSG["rejected_busy"]}, {"Retry-After": "5"}
            elif st == "refused_guard":
                code, body = 503, body | {"status": st, "message": MSG["refused_guard"]}
            else:
                code, body = 500, body | {"status": "error", "message": MSG["error"]}
        t1 = clock()
        lat["total_ms"] = round((time.perf_counter() - pt0) * 1000, 1)
        rec |= {"ts_end": iso(t1), "latency_ms": lat}
        store.append(rec)
        index.add(rec)
        return code, body, hdr

    def state_ok(st) -> bool:
        """Item 3: null, or an object with only the engine's keys and types (reason.py:1105, 1155, 1332, 1338), <= 2 KB."""
        if st is None:
            return True
        types = {"pending": str, "candidates": list, "inferred": bool, "last": str}  # last: the question before this one
        return (isinstance(st, dict) and all(k in types and isinstance(v, types[k]) for k, v in st.items())
                and all(isinstance(c, str) for c in st.get("candidates", []))
                and len(json.dumps(st, ensure_ascii=False).encode("utf-8")) <= t48c["state_max_bytes"])

    def outcome(reply: dict) -> str | None:
        """Item 5: answer / clarify / abstain / business (the think route's hand-off is status "answer")."""
        return "business" if reply.get("route") == "business" else reply.get("status")

    def front_door(rec: dict, kind: str, q: str, st, read: bool = False) -> dict:
        """A turn that is no question for the manuals (desk.front): its reply, recorded like the engine's."""
        reply = say(desk.front_reply(kind, q, desk_c, st, read))
        rec |= {"status": "ok", "question_asked": q[:t48c["max_chars"]], "route_kind": reply["route"], "outcome": outcome(reply),
                "reply": reply["reply"], "claims": [], "flow": reply["flow"]}
        return reply | {k: rec[k] for k in ("request_id", "schema_version", "release_id")} | {
            "question": q, "ticket_offer": tickets.ticket_offer(rec["outcome"], rec["flow"])}

    def accident(rec: dict, q: str, st) -> dict:
        """The reply to an accident, recorded, with the button that says it is none; `st`: the state before it."""
        body = front_door(rec, "danger", q, None)
        offer = desk.not_an_accident(q, st)
        if len(q) <= t48c["max_chars"] and state_ok(offer["state"]):
            body |= offer
        elif st and st.get("pending"):  # too long to be looked up, or for the state: only the question that waited is kept
            body["state"] = st
        return body

    def told(u: dict, talk: dict | None) -> list[dict]:
        """The records of the conversation, the redacted ones left out."""
        return [r for r in conversations.records(store, talk, u) if logstore.REDACTED not in (r.get(k) for k in ("question", "question_asked", "trace", "view"))] if talk else []

    def at_the_door(u: dict, talk: dict | None, q: str, hazard: bool) -> tuple[dict, object]:
        """DEXRAG_DOOR: (what the model says the message is, for the record too; the call where it is still running after the wait, else None).
        `hazard`: an accident by the rules, answered as one when the wait is over: its call ends with the wait."""
        wait = door.HURRY_S if desk.danger(q) else door.CALM_S
        try:
            call = door.ask(t48c["llm_model"], told(u, talk), q, wait if hazard else door.LATE_S)
        except Exception as e:  # noqa: BLE001 — read without the chat, a report that goes on could pass for a question
            return {"said": None, "why": type(e).__name__, "s": 0}, None
        said = door.read(call, wait)
        return (said, None) if said else ({"said": None, "why": "TimeoutError", "s": wait}, None if hazard else call)

    def answer_in(recs: list[dict], q: str, wished: dict) -> dict:
        """DEXRAG_LANG: the language of the reply decided, for all that is said in this request; the note for the record."""
        lg, cannot = reply_language.decide(recs, q, wished["wish"])
        reply_language.ANSWER_IN.set(lg)
        return wished | {"in": lg} | ({"cannot": True} if cannot else {})

    def chat_of(u: dict, talk: dict | None, q: str, st, hurt: bool) -> dict | None:
        """DEXRAG_TURN: what the worker is given of the conversation (turn.chat). None, and the request is as without the switch:
        nothing was asked before (with DEXRAG_HELD: nor said to the front desk), the turn may report an accident (`hurt`: it is looked up by
        itself), a model was picked under an older reply of the page (it answers that question, not the last one), or the records cannot be read. A redacted
        record is left out, and so is `last` when it is that one's."""
        pending = (st or {}).get("pending")
        if not turn_on(t48c) or talk is None or not (talk["last"][1] or pending or held_on(t48c)) or hurt:
            return None
        try:
            recs = told(u, talk)
            if not (talk["last"][1] or pending or any(str(r.get("route_kind")).startswith("desk_") for r in recs)):
                return None
            ts, last = talk["last"]
            left = next((r["view"]["body"].get("state") or {} for r in reversed(recs) if (r["ts_start"], r.get("question_asked")) == (ts, last)), None)
            if left is None:
                last, left = None, {}
            if not recs or pending and pending not in (last, left.get("pending")):
                return None
            return (turn.chat(recs, last, st) | ({"whole": turn.whole(recs, q)} if chatwrite_on(t48c) else {}) | ({"held": turn.held(recs)} if held_on(t48c) else {})
                    | ({"now": turn.held(recs)} if nowabout_on(t48c) else {}) | ({"keep": turn.keep(recs)} if keep_on(t48c) else {}))
        except Exception:  # noqa: BLE001 — the turn is then read by the rules
            return None

    def newest(u: dict, talk: dict | None, st) -> bool:
        """The state came back from the last reply of the conversation, not from an older one of the page."""
        try:
            recs = conversations.records(store, talk, u, 1) if talk else []
            return bool(recs) and recs[-1]["view"]["body"].get("state") == st
        except Exception:  # noqa: BLE001 — as chat_of: the records cannot be read
            return False

    def handle_t48(u: dict, data, client_ip: str, login: str) -> tuple[int, dict, dict]:
        """Prod-1 items 2-6: checks here, the follow-up merge and the engine in the worker. The raw question goes to
        the worker (it applies .strip() like demo/server.py); clean / NFKC serve the checks and the log only."""
        rid = str(uuid.uuid4())
        t0 = clock()
        pt0 = time.perf_counter()
        who = {"username": u["username"], "display_name": u["display_name"]}
        lv = u["level"]
        base = {"request_id": rid, "schema_version": T48_SCHEMA, "release_id": release["release_id"]}
        reply_language.ANSWER_IN.set(None)
        if not store.accepting:  # only during a day closure (no service window on t48)
            rec = {"kind": "request", "request_id": rid, "user": who, "ts": iso(t0), "status": "outside_hours"}
            store.append(rec)
            index.add(rec)
            said = data.get("question") if isinstance(data, dict) else None
            hurt = desk_c is not None and isinstance(said, str) and desk.danger(said)
            if langs:
                said = inputs.clean(inputs.utf8_safe(said)) if isinstance(said, str) else ""
                base |= {"lang": answer_in([], said, wish.read(None, said, 0))["in"]}
            return 503, base | {"status": "outside_hours", "message": desk.SAFETY[desk.lang(said)] if hurt else msg("outside_hours")}, {"Retry-After": "60"}
        data = data if isinstance(data, dict) else {}
        raw, st = data.get("question"), data.get("state")
        mode = "auto" if data.get("mode") is None else data["mode"]  # Flow-1 item 7: absent = auto (engine.ask(q, None))
        enc_ok = inputs.utf8_ok([raw, mode, st])  # review fix 2: lone surrogates cannot be logged or sent on
        typed, sent, after_all = raw, st, None  # what the page sent, for the record
        if desk_c is not None and enc_ok and state_ok(st):  # after the reply to an accident: the state before it; its button: that message
            after_all, st = desk.after_accident(raw, st)
            raw = after_all or raw
        raw_text = (raw if enc_ok else inputs.utf8_safe(raw)) if isinstance(raw, str) else ""
        q = inputs.clean(raw_text)
        n = inputs.nfkc(q)
        mx = t48c["max_chars"]
        why = ("encoding" if not enc_ok else "empty" if inputs.is_empty(n)
               else "chars" if max(len(n), len(raw_text.strip())) > mx
               else "mode" if mode not in modes else "state" if not state_ok(st) else None)
        opened = st["pending"] if desk_c is not None and enc_ok and state_ok(st) and st and st.get("pending") else ""  # an ask-back's question
        ask_lang = f"{n[:mx]} {opened}" if opened else n[:mx]
        taken = desk.front(q) if desk_c is not None and why in (None, "chars") and not after_all else None
        fixed = taken in door.FIXED
        if taken == "thanks" and desk.accepts(q, st):  # 好 after 您是指 DEV 嗎
            taken = None
        cid = data.get("conversation_id") if talks is not None else None
        talk = talks.mine(u, cid) if cid is not None else None
        recs, wishes, speaks, no_rule = [], None, None, langs and taken is None and not (desk.TRADE.search(q) or desk.HUMAN.search(q))
        if langs:
            try:
                recs = told(u, talk)
            except Exception:  # noqa: BLE001 — as at_the_door; the language is then that of this message
                pass
            wishes = wish.ask(t48c["llm_model"], recs, q) if wish.names_one(q) and why in (None, "chars") else None  # beside the door's call
        read, call, person, asks_person, or_person = {"after_all": True} if doors and after_all else None, None, False, False, False
        if doors and not after_all and not fixed and why in (None, "chars"):  # before the 404, the limits and the worker's queue: an accident waits for none of them
            read, call = at_the_door(u, talk, q, taken == "danger")
            if read["said"] == "accident":
                taken = "danger"
            elif read["said"] and taken == "danger" and why is None and (cid is None or talk) and level_rank(lv) >= level_rank("L3"):
                taken = None  # it can be looked up, the safety sentence first
            if read["said"] == "person" and taken in (None, "human", "sales"):
                person = not door.about_a_machine(q)
                asks_person = not person
            # DEXRAG_HELD: the label alone wants a person, no rule of the desk does: a message the chat makes a question for the manuals is looked up
            if person and held_on(t48c) and why is None and taken is None and not (desk.TRADE.search(q) or desk.danger(q)) and chat_of(u, talk, q, st, False):
                asks_person = or_person = True
            elif person:
                taken = "sales" if taken == "sales" or desk.TRADE.search(q) else "human"
        if langs:  # the reply to an accident waits for no wish
            speaks = answer_in(recs, q, wish.read(wishes, q, 0 if taken == "danger" else wish.WAIT_S - (time.perf_counter() - pt0)))
            base |= {"lang": speaks["in"]}
            mere = bool(asked.language_alone(asked.half(q)))
            if speaks["wish"] != reply_language.NONE and no_rule and taken != "danger" and why is None and (person or mere):
                # no form for a wish for a language: what was asked is answered again in it, by the worker (turn.py). The label may still be right, so
                # the reply offers a person beside it, unless the message is seen to be the wish alone
                asks_person = person and not mere
                person = or_person = False
                taken = None if talk and talk["last"][1] or chat_of(u, talk, q, st, False) else "language"
        if taken == "danger":
            why = None  # answered whatever its length, the account's level or the rate limit
        if cid is not None and talk is None:
            if taken != "danger":
                return 404, base | conversations.NOT_FOUND | {"status": "not_found", "message": msg("conversation")}, {}
            cid = None  # an accident is answered all the same, in a conversation of its own
        if talks is not None and cid is None and not inputs.is_empty(n):
            cid = str(uuid.uuid4())
        mode_log = mode if mode in T48_MODES else None  # review fix 4: never the client's other text
        store.append({"kind": "request_start", "request_id": rid, "user": who, "user_level": lv, "role": u["role"],
                      "client_ip": client_ip, "ts_start": iso(t0), "mode": mode_log, "release_id": release["release_id"]})
        # item 5, schema 3. Text fields (redactable whole): question, question_nfkc, question_asked, state, reply, claims,
        # flow (Flow-1: {"next", "reason"}; reason is model-written text about the question).
        shown_q = inputs.clean(typed) if after_all else q
        shown_n = inputs.nfkc(shown_q)
        rec = {"kind": "request", "request_id": rid, "schema_version": T48_SCHEMA, "user": who, "user_level": lv,
               "role": u["role"], "client_ip": client_ip, "ts_start": iso(t0), "mode": mode_log,
               "release_id": release["release_id"], "record_level": lv, "question": shown_q[:mx], "question_nfkc": shown_n[:mx],
               "question_truncated": True if len(shown_q) > mx else None, "pii_flag": inputs.pii_flag(n[:mx]),
               "state": sent if why is None else None, "question_asked": None, "route_kind": None, "outcome": None,
               "reply": None, "claims": None, "flow": None, "dropped_claims": None, "chunk_ids": None, "timings": None, "model": None,
               "trace": None, "truth": None}  # Cloud-Trial-1: engine-internal, record only (INTERNAL_REPLY_KEYS)
        lat = {"input_check_ms": round((time.perf_counter() - pt0) * 1000, 1)}
        waited = max((read or {}).get("s", 0), (speaks or {}).get("s", 0))
        noted = {k: v for k, v in (("door", read), ("lang", speaks)) if v}  # what was read of the message here, for the record's trace
        if noted:
            rec["trace"] = dict(noted)
        if read:
            lat |= {"door_ms": round(read["s"] * 1000, 1)} if "s" in read else {}
        code, body, hdr = 200, dict(base), {}
        before, unanswered = st if enc_ok and state_ok(st) else None, rec | {"state": sent}
        if taken == "danger":
            body = accident(rec, q, before)
        elif why:
            rec |= {"status": "rejected_input", "error_class": why}
            code = 413 if why == "chars" else 400
            body |= {"status": "rejected_input", "message": msg({"empty": "empty", "chars": "rejected_input"}.get(why, "invalid"))}
            body |= desk.rejected(why, ask_lang, mx) if desk_c is not None else {}
        elif level_rank(lv) < level_rank("L3"):  # item 4: t48 serves L3 only
            rec |= {"status": "refused_level", "error_class": None}
            code, body = 403, body | {"status": "refused_level", "message": msg("level")}
        elif not limiter.allow(u["username"]):
            rec |= {"status": "rejected_rate", "error_class": "RateLimit"}
            code, body, hdr = 429, body | {"status": "rejected_rate", "message": msg("rate")}, {"Retry-After": "60"}
        elif taken:
            # OK and thanks take the language of the last question looked up here, or of the conversation's first turn
            open_ = (st or {}).get("pending") or not talk
            body = front_door(rec, taken, q, st if open_ else {"last": talk["last"][1] or talk["title"]}, person)
        else:
            budget = t48c["budget_s"][mode]
            # it moves and does not stop, said to an ask-back: asked alone, joined neither to the question that waits nor to the last
            hurt = bool(desk.danger(q)) and not (read or {}).get("said")
            alone = desk_c is not None and st and st.get("pending") and not st.get("inferred") and hurt
            ask_st = None if alone else desk.joined(q, st) if desk_c is not None else st
            if talks is not None and not alone and not (ask_st or {}).get("pending"):
                last = talk["last"][1] if talk else None  # from the conversation's own records, never from the page
                ask_st = {"last": last} if last else None
            chat = chat_of(u, talk, q, st, hurt)
            if or_person:
                chat = (chat or {}) | {"person": True}
            if chat and speaks and speaks["wish"] != reply_language.NONE:
                chat["wish"] = True
            # one login (pages reloaded and asked again leave questions behind) never holds more than half of the places
            seated = limiter.enter(login, max(1, (t48c["concurrency"] + t48c["queue_depth"]) // 2))
            try:  # item 6: the budget is the socket deadline (+10 s for the worker's reply); the worker drops the job
                # once `deadline` has passed (review fix 1)
                resp = worker.ask(workers["L3"], {"op": "ask", "request_id": rid, "question": raw, "mode": mode,
                                                  "state": ask_st,
                                                  "user_level": lv, "deadline": time.time() + budget - waited}
                                  | ({"chat": chat} if chat else {}) | ({"lang": speaks["in"]} if speaks else {}), timeout=budget - waited + 10
                                  ) if seated else {"status": "rejected_busy"}
            except TimeoutError:
                resp = {"status": "error", "error_class": "error_timeout"}
            except (OSError, ValueError, KeyError):
                resp = {"status": "error", "error_class": "WorkerUnavailable"}
            finally:
                if seated:
                    limiter.leave(login)
            if resp.get("status") == "ok" and time.perf_counter() - pt0 > budget:
                resp = {"status": "error", "error_class": "error_timeout"}  # answered, but over the budget
            s_ = resp.get("status", "error")
            lat |= resp.get("timing") or {}
            handed = or_person and (s_ != "ok" or resp["reply"].get("status") == "person")  # it asks nothing, or nobody could look
            rec |= {"status": s_ if s_ in ("ok", "rejected_input", "rejected_busy", "refused_guard") else "error",
                    "error_class": resp.get("error_class")}
            if handed:
                rec |= {"error_class": None, "trace": ((resp.get("reply") or {}).get("trace") or {}) | noted}
                body = front_door(rec, "human", q, st, True)
            elif s_ == "ok":
                reply = resp["reply"]
                if noted:
                    reply = {**reply, "trace": {**(reply.get("trace") or {}), **noted}}
                rec |= {"question_asked": resp["question"], "pii_flag": rec["pii_flag"] or inputs.pii_flag(inputs.nfkc(resp["question"])),
                        "route_kind": reply.get("route"), "outcome": outcome(reply),
                        "reply": reply.get("reply"),
                        "claims": [{k: c.get(k) for k in ("text", "doc_id", "pages", "quote")} for c in reply.get("claims") or []],
                        "dropped_claims": resp.get("dropped_claims"), "chunk_ids": resp.get("chunk_ids"),
                        "timings": reply.get("timings"), "model": reply.get("model"), "flow": reply.get("flow"),
                        "trace": reply.get("trace"), "truth": reply.get("truth")}
                body = ({k: v for k, v in reply.items() if k not in INTERNAL_REPLY_KEYS} | base
                        | {"question": resp["question"], "ticket_offer": tickets.ticket_offer(rec["outcome"], rec["flow"]) or ("engineering" if (reply.get("trace") or {}).get("showrow") else None)})
                if reply.get("status") == "desk":  # turn.read: the message asks nothing; the front door's reply, laid out already
                    body = say(body)
                elif desk_c is not None:
                    new = ((reply.get("trace") or {}).get("turn") or {}).get("other") == "new"  # turn.read: the question that waited is not this one
                    again = st if st and st.get("pending") and not new and resp["question"].strip() != raw_text.strip() else None
                    body |= say(desk.layout(reply, resp["question"], again=again, pageline=pageline_on(t48c), held=held_on(t48c)))
                    if rec["outcome"] == "answer" and (rec["flow"] or {}).get("next") == "business":  # facts and a sales line
                        body["ticket_offer"] = "sales"
                    if "warning" in body:  # it may be an accident: a person is one press away
                        body["ticket_offer"] = "engineering"
                    if after_all and st and not st["inferred"] and not (body.get("state") or {}).get("pending") and newest(u, talk, sent):
                        body["state"] = st  # the question that waited before that message still does
            elif s_ == "rejected_input":  # the merged question is over the limit (checked in the worker)
                code, body = 413, body | {"status": s_, "message": msg("rejected_input")}
                body |= desk.rejected("chars", ask_lang, mx) if desk_c is not None else {}
            elif s_ == "rejected_busy":
                code, body, hdr = 503, body | {"status": s_, "message": msg("rejected_busy")}, {"Retry-After": "5"}
            elif s_ == "refused_guard":
                code, body = 503, body | {"status": s_, "message": msg("refused_guard")}
            else:
                raw_cls = resp.get("error_class") or ""
                cls = ("WorkerUnavailable" if raw_cls.startswith("WorkerNot") else raw_cls) if raw_cls in T48_HTTP \
                    or raw_cls.startswith("WorkerNot") else "error_internal"
                code, body = T48_HTTP[cls], body | {"status": cls, "message": msg(cls)}
                if cls == "WorkerUnavailable":
                    hdr = {"Retry-After": WORKER_RETRY_AFTER}
        if call:  # DEXRAG_DOOR: the label had not come when the wait was over; this is the last look at it
            late = door.read(call, 0) or {"said": None, "why": "TimeoutError"}
            read["late"] = late | {"used": late["said"] == "accident"}
            call.cancel()  # one that has not begun
            if read["late"]["used"]:  # answered and recorded as one in time: what was looked up is neither shown nor kept
                rec = unanswered
                code, body, hdr = 200, accident(rec, q, before), {}
        if wishes and speaks["by"] == "rule" and (late := door.read(wishes, 0)) and late["wish"]:
            speaks |= {"wish": late["wish"], "by": "late"}  # too late for this reply: the next message goes by it
        if desk_c is not None and body.get("status") in desk.TROUBLE:  # the question is in the record: a ticket can be opened on it
            body |= say(desk.trouble(body["status"], ask_lang)) | {"ticket_offer": "engineering"}
        if body.get("desk") in ("trouble", "rejected") and (desk.danger(q) or desk.danger(opened)):  # as desk.layout, without the engine
            warning = desk.safety(body["lang"], rec["trace"])
            body |= {"warning": warning, "text": warning + "\n\n" + body["text"]}
            if read:  # DEXRAG_DOOR: what the rules take for an accident got this far, and the desk's `rejected` offers nobody
                body["ticket_offer"] = body.get("ticket_offer") or "engineering"
        elif read and (read.get("said") or after_all) and (desk.danger(q) or after_all) and "warning" not in body and body.get("desk") not in (None, "danger"):
            warning = desk.safety(body["lang"], rec["trace"])  # a reply without the engine: a person, nothing to look up
            body |= {"warning": warning, "text": warning + "\n\n" + body["text"], "ticket_offer": body.get("ticket_offer") or "engineering"}
        if speaks and "cannot" in speaks and body.get("desk") not in (None, "danger"):
            body = desk.only_two(body)
        if asks_person and rec["status"] == "ok" and not body.get("ticket_offer"):
            body["ticket_offer"] = "engineering"
        if rec["status"] not in ("ok",):
            rec["outcome"] = rec["error_class"] if rec["status"] == "error" else rec["status"]
        lat["total_ms"] = round((time.perf_counter() - pt0) * 1000, 1)
        rec |= {"ts_end": iso(clock()), "latency_ms": lat}
        if talks is None:
            store.append(rec)
        else:
            rec |= {"conversation_id": cid, "view": conversations.view(code, body)}
            with store.lock:  # the record and the segment it went to
                talks.add(store.append(rec), store.segment)
            body |= {"conversation_id": cid}
        index.add(rec)
        ticket_state.add(rec)  # the reply's ticket_offer, recorded with the ticket when the asker opens one
        return code, body, hdr

    def unrecorded(data, e: OSError) -> tuple[int, dict, dict]:
        """The log took no record of the turn (a full disk). Nothing is answered without one, the safety sentence apart, and
        the reply says that the question was not kept. No request_id: there is nothing to rate or to send to a person."""
        print(f"app: a question could not be recorded ({type(e).__name__}); not answered", flush=True)
        body = {"schema_version": T48_SCHEMA, "release_id": release["release_id"], "status": "error_internal", "message": MSG["error_internal"]}
        if desk_c is not None:
            data = data if isinstance(data, dict) else {}
            st = data["state"] if isinstance(data.get("state"), dict) else {}
            said = [inputs.clean(inputs.utf8_safe(x)) for x in (data.get("question"), st.get("pending")) if isinstance(x, str)]
            if langs:  # the conversation's records may be what cannot be read
                first = said[0] if said else ""
                answer_in([{"question": x} for x in said[1:]], first, wish.read(None, first, 0))
                body["message"] = msg("error_internal")
            lg = desk.lang(" ".join(said))
            body |= say(desk.packed("trouble", lg, [desk.CANNOT[lg] + UNRECORDED[lg][0]], [UNRECORDED[lg][1], *desk._contact(desk_c, lg)], nxt=[desk.RETRY[lg]]))
            if any(desk.danger(x) for x in said):
                body |= {"warning": desk.SAFETY[lg], "text": desk.SAFETY[lg] + "\n\n" + body["text"]}
        return 503, body, {"Retry-After": "60"}

    page_html = (REPO / "demo" / "static" / "index.html").read_text("utf-8") if t48 else None
    if mail_conf:
        page_html = tickets.mail_page(page_html)
    examples = (REPO / "demo" / "questions.json").read_bytes() if t48 else None

    def questions(request: Request):
        """Item 10: the page's example list, a static JSON file of the release's code (demo/questions.json)."""
        u, s = current(request)
        return Response(examples, media_type="application/json") if u else JSONResponse({"error": "login"}, status_code=401)
    if t48:
        app.get("/questions")(questions)

    @app.get("/")
    def home(request: Request):
        u, s = current(request)
        if u is None:
            return RedirectResponse("/login", status_code=303)
        if t48:  # item 10: the DEMO page; its inline style / script carry the CSP nonce of this response
            n = request.state.nonce
            return HTMLResponse(page_html.replace("<style>", f'<style nonce="{n}">').replace("<script>", f'<script nonce="{n}">'))
        extra = MSG["outside_hours"] if not t48 and not cfg.in_window(clock()) else worker_banner(u["level"])
        return page(request, "ask.html", user=u, csrf=s["csrf"], banner=banner, notice=NOTICE, categories=CATEGORIES,
                    extra_banner=extra)

    @app.post("/ask")
    async def ask_form(request: Request):
        if t48:  # the t48 page uses /api/ask (item 10)
            return JSONResponse({"error": "not found"}, status_code=404)
        f = await form(request)
        u, s, err = need(request, f.get("csrf"))
        if err:
            return err
        code, body, hdr = await run_in_threadpool(handle_ask, u, f.get("question", ""), ip(request))
        r = page(request, "ask.html", code, user=u, csrf=s["csrf"], banner=banner, notice=NOTICE, categories=CATEGORIES,
                 question=f.get("question", ""), message=body.get("message"), result=body, extra_banner=body.get("extra_banner"))
        r.headers.update(hdr)
        return r

    @app.post("/api/ask")
    async def ask_api(request: Request):
        u, s, err = need(request, request.headers.get("x-csrf-token"))
        if err:
            return err
        try:
            data = json.loads(await read_body(request))
        except ValueError:
            return JSONResponse({"error": "bad json"}, status_code=400)
        if t48:
            try:
                code, body, hdr = await run_in_threadpool(handle_t48, u, data, ip(request), s["key"])
            except OSError as e:  # the log's: those of the worker's socket are answered inside
                code, body, hdr = await run_in_threadpool(unrecorded, data, e)
            return JSONResponse(body, status_code=code, headers=hdr)
        code, body, hdr = await run_in_threadpool(handle_ask, u, str(data.get("question", "")), ip(request))
        return JSONResponse(body, status_code=code, headers=hdr)

    @app.get("/api/session")
    def session_info(request: Request):
        u, s = current(request)
        if u is None:
            return JSONResponse({"error": "login"}, status_code=401)
        return ({"username": u["username"], "display_name": u["display_name"], "role": u["role"], "csrf": s["csrf"]}
                | ({"modes": list(modes)} if t48 else {}) | ({"desk": True} if desk_c is not None else {}) | ({"lang": True} if langs else {}))  # what /api/ask accepts; deploy.load reads it

    # --- feedback (item 18) ---
    def handle_feedback(u: dict, f: dict) -> tuple[int, dict]:
        rid = f.get("request_id", "")
        if index.owner.get(rid) != u["username"]:
            return 404, {"error": "not found"}
        if f.get("rating") not in ("up", "down"):
            return 400, {"error": "rating"}
        cat = f.get("category") or None
        if cat is not None and cat not in CATEGORIES:
            return 400, {"error": "category"}
        text = (f.get("correction_text") or "").strip() or None
        if text and len(text) > 2000:
            return 413, {"error": "correction too long"}
        cited = f.get("cited_wrong") or []
        if isinstance(cited, str):
            cited = [c for c in cited.split(",") if c]
        own_hits = set(index.hits.get(rid, []))
        if not isinstance(cited, list) or any(not isinstance(c, str) or c not in own_hits for c in cited):
            return 400, {"error": "cited_wrong must name evidence of this request"}
        rec = {"kind": "feedback", "request_id": rid, "user": {"username": u["username"], "display_name": u["display_name"]},
               "rating": f["rating"], "correction_text": text, "category": cat, "cited_wrong": list(cited)[:20], "ts": iso(clock())}
        store.append(rec)
        index.add(rec)
        if cat in ERRATA_CATEGORIES:
            docgap.add_errata_candidate(cfg, rec, {"hits": [{"chunk_id": c} for c in index.hits.get(rid, [])]})
        return 200, {"ok": True}

    @app.post("/feedback")
    async def feedback_form(request: Request):
        f = await form(request)
        u, s, err = need(request, f.get("csrf"))
        if err:
            return err
        code, body = await run_in_threadpool(handle_feedback, u, f)
        return RedirectResponse("/history", status_code=303) if code == 200 else JSONResponse(body, status_code=code)

    @app.post("/api/feedback")
    async def feedback_api(request: Request):
        u, s, err = need(request, request.headers.get("x-csrf-token"))
        if err:
            return err
        try:
            data = json.loads(await read_body(request))
        except ValueError:
            return JSONResponse({"error": "bad json"}, status_code=400)
        text = [data.get(k) for k in ("request_id", "rating", "category", "correction_text")] if isinstance(data, dict) else [0]
        if any(x is not None and not isinstance(x, str) for x in text) or not inputs.utf8_ok(text):
            return JSONResponse({"error": "invalid"}, status_code=400)
        code, body = await run_in_threadpool(handle_feedback, u, data)
        return JSONResponse(body, status_code=code)

    # --- own history ---
    def own(u: dict) -> list[dict]:
        return [h | {"rating": index.rating.get(h["request_id"])} for h in index.history.get(u["username"], [])]

    @app.get("/history")
    def history(request: Request):
        u, s = current(request)
        if u is None:
            return RedirectResponse("/login", status_code=303)
        return page(request, "history.html", user=u, csrf=s["csrf"], items=own(u), said=HISTORY_SAID, mail=bool(mail_conf))

    @app.get("/api/history")
    def history_api(request: Request):
        u, s, err = need(request)
        return err or {"items": own(u)}

    # --- admin metrics (item 25) ---
    @app.get("/admin")
    def admin(request: Request):
        u, s, err = need(request, roles=("admin",))
        if err:
            return err
        return page(request, "admin.html", user=u, csrf=s["csrf"], metrics=json.dumps(metrics(cfg, store, workers, clock, t48), ensure_ascii=False, indent=1))

    @app.get("/api/admin/metrics")
    def admin_api(request: Request):
        u, s, err = need(request, roles=("admin",))
        return err or metrics(cfg, store, workers, clock, t48)

    # --- RD view (item 21a): curator / rd only, the view of the user's own level ---
    @app.get("/rd")
    def rd(request: Request):
        u, s, err = need(request, roles=("curator", "rd"))
        if err:
            return err
        lv = u["level"]
        views = [(p.name, p.read_text("utf-8")) for p in sorted(cfg.rd.glob(f"*{lv}*"))] if cfg.rd.exists() else []
        return page(request, "rd.html", user=u, csrf=s["csrf"], level=lv, views=views)

    ticket_state = tickets.mount(app, store=store, index=index, clock=clock, need=need, page=page, form=form,
                                 read_body=read_body, notice=NOTICE, mail_conf=mail_conf)
    talks = conversations.mount(app, store=store, index=index, tickets=ticket_state, clock=clock, need=need) if desk_c is not None else None
    ticket_state.reconcile()  # needs the conversations

    if scheduler:
        threading.Thread(target=_scheduler, args=(cfg, store, clock, t48), daemon=True).start()
        threading.Thread(target=_ready_watch, args=(mark_ready_once,), daemon=True).start()
    return app


def _pct(v: list[float], q: float) -> float | None:
    if not v:
        return None
    v = sorted(v)
    return v[min(len(v) - 1, int(round(q * (len(v) - 1))))]


def metrics(cfg: Config, store: logstore.LogStore, workers: dict, clock=utcnow, t48: bool = False) -> dict:
    """Item 25: numbers only, from today's records. t48 (Prod-1 item 2): no service window, so no window alerts."""
    recs = [x for x in store.records_today() if x.get("kind") == "request"]
    st = collections.Counter(x["status"] for x in recs)
    lat = collections.defaultdict(list)
    for x in recs:
        for k, v in (x.get("latency_ms") or {}).items():
            if isinstance(v, (int, float)):
                lat[k].append(v)
    fb = list({x["request_id"]: x for x in store.records_today() if x.get("kind") == "feedback"}.values())  # the last one of each reply
    down = sum(1 for x in fb if x["rating"] == "down")
    reached = sum(st[s] for s in ("ok", "error", "refused_guard"))
    chain = logstore.verify(cfg)
    wst = {}
    for lv, sp in workers.items():
        try:
            wst[lv] = worker.ask(sp, {"op": "status"}, timeout=2)
        except OSError:
            wst[lv] = {"state": "down"}
    now = clock()
    alerts = []
    if reached and (st["error"] + st["refused_guard"]) / reached > 0.02:
        alerts.append("error rate > 2 %")
    if (t48 or cfg.in_window(now)) and any(w.get("state") != "ready" for w in wst.values()):
        alerts.append("worker down in the window")
    if not chain["ok"]:
        alerts.append("chain or anchor mismatch")
    if not t48 and cfg.past_kill(now) and any(w.get("state") not in ("down", None) for w in wst.values()):
        alerts.append("iGPU window violation: worker up after the hard stop")
    return {"count": len(recs), "status": dict(st), "error_rate": round((st["error"] + st["refused_guard"]) / reached, 4) if reached else None,
            "latency_ms": {k: {"p50": _pct(v, .5), "p95": _pct(v, .95), "max": max(v)} for k, v in sorted(lat.items())},
            "queue": {lv: w.get("queue") for lv, w in wst.items()}, "rejected_busy": st["rejected_busy"], "rejected_rate": st["rejected_rate"],
            "down_rate": round(down / len(fb), 4) if fb else None, "chain_ok": chain["ok"], "alerts": alerts}


def scheduler_tick(cfg: Config, store: logstore.LogStore, now: dt.datetime, state: dict, t48: bool = False) -> list[str]:
    """One scheduler step: an hourly digest in the window; the day closure once the window stop has passed (item 16).
    t48 (no service window, claude_2 2026-11-10): an hourly digest around the clock; the day closes at local midnight."""
    from deploy.config import TZ
    loc, done = now.astimezone(TZ), []
    if t48:
        if loc.hour != state.get("hour"):
            store.digest("hourly")
            state["hour"] = loc.hour
            done.append("digest")
        if store.close_if_before(loc.date().isoformat()):  # compared and closed under the store lock (review fix 4)
            done.append("close_day")
        return done
    if cfg.in_window(now) and loc.hour != state.get("hour"):
        store.digest("hourly")
        state["hour"] = loc.hour
        done.append("digest")
    # closure follows the log itself, not memory: the active segment is today's service day and the window stop passed
    if (not cfg.in_window(now) and loc.weekday() in cfg.window_days and loc.time() >= cfg._hm(cfg.window_stop)
            and store.active is not None and store.active.name[4:14] == loc.date().isoformat()):
        store.close_day()
        done.append("close_day")
    return done


def _ready_watch(mark_ready_once, every_s: float = 5.0) -> None:
    state: dict = {}
    while not state.get("done"):
        try:
            mark_ready_once(state)
        except Exception:  # noqa: BLE001 — a failed write is retried on the next tick
            pass
        time.sleep(every_s)


def _scheduler(cfg: Config, store: logstore.LogStore, clock, t48: bool = False) -> None:
    state: dict = {}
    while True:
        try:
            scheduler_tick(cfg, store, clock(), state, t48)
        except BaseException:  # noqa: BLE001 — incl. SystemExit from a refusal; the next tick retries, recover() at start
            pass
        time.sleep(30)


def main() -> int:
    import uvicorn
    cfg = Config.from_env()
    cfg.ensure()
    rel = worker.load_release(cfg)
    app = create_app(cfg, rel, scheduler=True)
    uvicorn.run(app, host=cfg.host, port=cfg.port, ssl_keyfile=str(cfg.state / "tls" / "server.key"),
                ssl_certfile=str(cfg.state / "tls" / "server.crt"), proxy_headers=False, server_header=False,
                log_level="warning", access_log=False)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
