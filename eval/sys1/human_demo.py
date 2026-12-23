#!/usr/bin/env python3
"""The hand-off to a person, shown on one machine: the real site and the real sender, with recorded AI replies and a mail
server that delivers nothing. One command; Ctrl-C ends all of it (a closed window can leave the folder below behind). Works on
Windows. Nothing leaves 127.0.0.1.

  DEXRAG_MVP=3 python eval/sys1/human_demo.py RECORDS [--list FILE] [--port 8814] [--mail-port 8815]

RECORDS: a req-<day>.jsonl, or a folder with some below it (as eval/sys1/fallback.py). They are customers' questions: never
commit them. The recorded questions are printed in this window, not on the page; FILE: print these only, one per line.
The accounts, their passwords, the log and the outbox are in a new folder under the system's temp folder, deleted at the end.

Only the answers are recorded. The front door, the four sections, the case, the preview, the outbox, the sender and the state
are the product's own code (deploy.app, deploy.tickets, deploy.mail)."""
import argparse
import json
import os
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]
os.environ["DEXRAG_MVP"] = "3"  # the product list of the service
import fake_smtp  # noqa: E402
import fallback  # noqa: E402
from deploy import app as site  # noqa: E402
from deploy import conversations, tickets  # noqa: E402
from deploy.auth import Auth  # noqa: E402
from deploy.config import ACCESS_LEVELS, Config, sha256_file  # noqa: E402

BANNER = "展示模式：錄製的 AI 回覆"
MISS = "這一題沒有錄製，展示模式只能播放錄下的回答。"
STYLE = """  body { display: flex; flex-direction: column; }
  #demo-banner { flex: none; position: relative; z-index: 60; padding: .55rem 1.25rem; background: var(--ink); color: #fff; font-size: 1rem; line-height: 1.5; }
  #demo-banner a { margin-left: 1.5em; color: var(--teal-light); }
  .app { flex: 1; height: auto; min-height: 0; }
  .evidence, .rail, .scrim { top: 2.7rem !important; }
</style>"""
BODY = '<body class="side-docked">'
COOKIES = ("dexrag_show", "dexrag_show_pre")  # a browser keeps one jar for all ports of 127.0.0.1: a login here must not end that of the real page
ACCOUNTS = (("customer", "展示客戶"), ("customer2", "另一位客戶"))


def recorded(path: Path) -> dict[tuple[str, str], tuple[str, str, dict]]:
    """{(question, the open question it replies to): (as typed, as asked, the engine's reply)}; the latest recording counts.
    A question that only means something after the one before it is left out, as on the fallback page."""
    out, before = {}, {}
    for f in [path] if path.is_file() else sorted(path.rglob("req-*.jsonl")):
        for line in f.read_bytes().split(b"\n"):  # bytes: half a line may end inside a character
            try:
                r = json.loads(line)
            except ValueError:  # half a line of a host that went down
                continue
            if r.get("kind") != "request" or r.get("status") != "ok" or not isinstance(r.get("view"), dict) or r["view"]["code"] != 200:
                continue
            cid, pending = r.get("conversation_id"), (r.get("state") or {}).get("pending") or ""
            last, before[cid] = before.get(cid), r.get("question_asked") or r["question"]
            if r.get("model") is None and r["outcome"] == "desk" or not pending and last and fallback.asked.follow_up(r["question"], last):
                continue  # the front door answers by itself
            out[fallback.key(r["question"]), fallback.key(pending)] = (
                r["question"], r["question_asked"], conversations.shown(r) | {k: r[k] for k in ("trace", "flow", "timings", "model", "truth")})
    return out


def replay(plays: dict):
    """What stands in for the worker process (deploy.worker.ask)."""
    def ask(socket, req: dict, timeout: float = 0) -> dict:
        if req["op"] != "ask":
            return {"status": "ok", "banner": None}
        q = req["question"].strip()
        k = fallback.key(q)
        got = plays.get((k, fallback.key((req.get("state") or {}).get("pending") or ""))) or plays.get((k, ""))
        if got is None:
            return {"status": "ok", "question": q, "reply": {"status": "abstain", "reply": MISS, "claims": [], "flow": None}}
        return {"status": "ok", "question": got[1], "reply": json.loads(json.dumps(got[2]))}
    return ask


def build(state: Path, plays: dict, questions: list[str], smtp_port: int, mail_page: str):
    """(the app, {account: password}, the configuration)."""
    cfg = Config(state=state / "state", handoff=state / "handoff", anchor=state / "anchor", export=state / "export",
                 backup=state / "backup", releases=state / "releases", mail_config=state / "mail.json")
    cfg.ensure()
    to = "support@example.com"
    cfg.mail_config.write_text(json.dumps({"mail": {
        "host": fake_smtp.HOST, "port": smtp_port, "security": "none", "sender": "assistant@example.com",
        "to": {"engineering": to, "sales": to}, "allow": [to]}}), "utf-8")
    auth, passwords = Auth(cfg), {}
    for name, shown in ACCOUNTS:
        passwords[name] = secrets.token_urlsafe(12)
        auth.add_user(name, passwords[name], shown)
    site.worker.ask = replay(plays)
    real = tickets.mail_page

    def page(html: str) -> str:
        bar = f'<div id="demo-banner" role="note">{BANNER}<a href="{mail_page}" target="_blank" rel="noopener">這封信會長這樣</a></div>'
        html = real(html)
        for old, new in (("</style>", STYLE), (BODY, BODY + bar)):
            if html.count(old) != 1:
                raise SystemExit(f"human_demo: the page has changed ({old}); fix eval/sys1/human_demo.py")
            html = html.replace(old, new)
        return html
    tickets.mail_page = page
    try:
        app = site.create_app(cfg, {
            "release_id": "human-demo", "backend": "t48", "mode": "t48", "access_levels_sha256": sha256_file(ACCESS_LEVELS),
            "config": {"enabled_levels": ["L3"], "queue_depth": cfg.queue_depth},
            "t48": {"env": {"DEXRAG_DESK": "1", "DEXRAG_HUMAN_MAIL": "1"}}}, auth=auth)
    finally:
        tickets.mail_page = real

    @app.middleware("http")
    async def offered(request, call_next):
        if request.url.path == "/questions":
            return site.JSONResponse([{"question": q} for q in questions])
        return await call_next(request)
    return app, passwords, cfg


def main() -> int:
    import uvicorn
    ap = argparse.ArgumentParser(description="展示：寄給真人處理")
    ap.add_argument("records", type=Path, help="req-<day>.jsonl, or a folder with some below it")
    ap.add_argument("--list", type=Path, help="text file with the questions to print here, one per line (default: every recorded one)")
    ap.add_argument("--port", type=int, default=8814)
    ap.add_argument("--mail-port", type=int, default=8815)
    a = ap.parse_args()
    for f in (a.records, a.list):
        if f and not f.exists():
            raise SystemExit(f"human_demo: {f} does not exist")
    plays = recorded(a.records)
    if not plays:
        raise SystemExit(f"human_demo: no recorded reply in {a.records}")
    first = {k: v[0] for (k, pending), v in plays.items() if not pending}
    if a.list:
        wanted = [x.strip() for x in a.list.read_text("utf-8-sig").splitlines() if x.strip() and not x.lstrip().startswith("#")]
        questions = [first[fallback.key(x)] for x in wanted if fallback.key(x) in first]
        for x in wanted:
            if fallback.key(x) not in first:
                print("清單裡沒有錄到：" + x)
    else:
        questions = list(first.values())
    for name in ("SIGTERM", "SIGBREAK"):  # as Ctrl-C
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), signal.default_int_handler)
    state = Path(tempfile.mkdtemp(prefix="dexrag-human-demo-"))
    app = sender = None
    site.COOKIE, site.PRE_COOKIE = COOKIES
    try:
        box = fake_smtp.Mailbox()
        web = fake_smtp.viewer(box, a.mail_port)
        for s in (box, web):
            threading.Thread(target=s.serve_forever, daemon=True).start()
        mails = f"http://127.0.0.1:{web.server_address[1]}/"
        app, passwords, cfg = build(state, plays, questions, box.port, mails)
        sender = subprocess.Popen([sys.executable, "-m", "deploy.mail", "--config", str(cfg.mail_config), "--outbox", str(cfg.outbox)], cwd=ROOT)
        login = state / "login.txt"
        login.write_text("".join(f"帳號: {n}\n密碼: {p}\n" for n, p in passwords.items()), "utf-8")
        print(f"網站 http://127.0.0.1:{a.port}/\n信件 {mails}　（這封信會長這樣）\n帳號與密碼 {login}\n"
              f"已錄製 {len(first)} 題：\n" + "".join(f"  {q}\n" for q in questions)
              + "用 Ctrl-C 結束，暫存資料才會一併刪除；不要直接關視窗。", flush=True)
        uvicorn.run(app, host="127.0.0.1", port=a.port, log_level="warning", access_log=False, server_header=False)
    except KeyboardInterrupt:
        pass
    finally:
        if sender:
            sender.terminate()
            sender.wait(10)
        if app:
            app.state.store.close()
        shutil.rmtree(state, ignore_errors=True)
    if state.exists():
        print(f"請自行刪除 {state}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
