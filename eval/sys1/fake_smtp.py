#!/usr/bin/env python3
"""A mail server that delivers nothing: it keeps what deploy/mail.py sends and shows it on a page. Standard library only.

  python3 eval/sys1/fake_smtp.py [--smtp-port 2525] [--web-port 8802]      127.0.0.1 only; Ctrl-C ends it

Used by human_demo.py, demo_host.py and deploy/tests/test_human_mail.py. The mails are in memory and end with the process."""
from __future__ import annotations

import argparse
import email
import email.policy
import html
import http.server
import os
import socketserver
import ssl
import threading
import time

HOST = "127.0.0.1"
STYLE = """body{margin:0;background:#f7f8f8;color:#000;line-height:1.6;font-family:Calibri,"Noto Sans TC","PingFang TC","Microsoft JhengHei",system-ui,sans-serif}
header{padding:1rem 1.5rem;border-bottom:1px solid #00b4a0;background:linear-gradient(90deg,#91dfd6,#fff 80%)}h1{margin:0;font-size:1.4rem}
main{width:min(100% - 2rem,56rem);margin:1.5rem auto}article{margin-bottom:2rem;border:1px solid #bdbdbd;border-radius:.6rem;background:#fff;overflow:hidden}
h2{margin:0;padding:1rem 1.2rem .3rem;font-size:1.15rem;overflow-wrap:anywhere}dl{display:grid;grid-template-columns:max-content 1fr;gap:.1rem 1rem;margin:0;padding:0 1.2rem 1rem;border-bottom:1px solid #dedede;overflow-wrap:anywhere}
dt{color:#595959}dd{margin:0}iframe{display:block;width:100%;height:36rem;border:0}summary{padding:.7rem 1.2rem;border-top:1px solid #dedede;cursor:pointer}pre{margin:0;padding:0 1.2rem 1.2rem;white-space:pre-wrap;overflow-wrap:anywhere;font:inherit}"""
SCRIPT = "setInterval(async()=>{try{if(await(await fetch('/count')).text()!==document.body.dataset.n)location.reload()}catch(e){}},2000)"


class Mailbox(socketserver.ThreadingTCPServer):
    """`plan`: what the next connections meet, first one first: an SMTP code (RCPT is refused with it), "hang" (no greeting),
    "cut" (the mail is taken, then the line drops). After that, and by default, every mail is taken."""
    allow_reuse_address, daemon_threads = os.name != "nt", True

    def __init__(self, port: int = 0, plan=(), tls: ssl.SSLContext | None = None):
        super().__init__((HOST, port), Session)
        self.plan, self.tls = list(plan), tls
        self.mails: list[dict] = []  # {from, to, raw}
        self.logins: list[str] = []  # the AUTH lines, for the tests; never shown
        self.connections = 0

    @property
    def port(self) -> int:
        return self.server_address[1]

    def handle_error(self, request, client_address):  # a client that hung up
        pass


class Session(socketserver.StreamRequestHandler):
    def say(self, *lines: str) -> None:
        self.wfile.write("".join(x + "\r\n" for x in lines).encode())

    def handle(self) -> None:
        box = self.server
        box.connections += 1
        plan = box.plan.pop(0) if box.plan else None
        if plan == "hang":
            time.sleep(5)
            return
        self.say("220 fake")
        sender, to, secure = "", [], False
        while line := self.rfile.readline():
            text = line.decode("utf-8", "replace").strip()
            verb = text.upper()
            if verb.startswith("EHLO"):
                self.say("250-fake", *(["250-STARTTLS"] if box.tls and not secure else ["250-AUTH PLAIN"]), "250 8BITMIME")
            elif verb == "STARTTLS" and box.tls:
                self.say("220 go")
                self.request = box.tls.wrap_socket(self.request, server_side=True)
                self.rfile, self.wfile, secure = self.request.makefile("rb"), self.request.makefile("wb", 0), True
            elif verb.startswith("AUTH"):
                box.logins.append(text)
                self.say("235 ok")
            elif verb.startswith("MAIL FROM:"):
                sender, to = text[10:].split()[0].strip("<>"), []
                self.say("250 ok")
            elif verb.startswith("RCPT TO:"):
                if isinstance(plan, int):
                    self.say(f"{plan} refused {text[8:]}")
                    continue
                to.append(text[8:].split()[0].strip("<>"))
                self.say("250 ok")
            elif verb == "DATA":
                self.say("354 go")
                raw = b""
                while (x := self.rfile.readline()) not in (b".\r\n", b""):
                    raw += x[1:] if x.startswith(b".") else x
                box.mails.append({"from": sender, "to": to, "raw": raw})
                self.say("250 taken")
                if plan == "cut":
                    return
            elif verb == "QUIT":
                self.say("221 bye")
                return
            else:
                self.say("250 ok")


def parsed(mail: dict) -> email.message.EmailMessage:
    return email.message_from_bytes(mail["raw"], policy=email.policy.default)


def page(mails: list[dict]) -> str:
    e, out = html.escape, []
    for m in reversed(mails):
        msg = parsed(m)
        text, rich = (msg.get_body((k,)).get_content() for k in ("plain", "html"))
        head = (("寄件人", msg["From"]), ("收件人", ", ".join(m["to"])), ("回覆到", msg["Reply-To"]))
        out.append(f"<article><h2>{e(str(msg['Subject']))}</h2><dl>" + "".join(f"<dt>{k}</dt><dd>{e(str(v))}</dd>" for k, v in head)
                   + f'</dl><iframe sandbox title="信件內容" srcdoc="{e(rich)}"></iframe><details><summary>純文字版</summary><pre>{e(text)}</pre></details></article>')
    return (f'<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>這封信會長這樣</title><link rel="icon" href="data:,"><style>{STYLE}</style></head><body data-n="{len(mails)}">'
            f'<header><h1>這封信會長這樣</h1></header><main>{"".join(out) or "<p>目前沒有信件。</p>"}</main><script>{SCRIPT}</script></body></html>')


def viewer(box: Mailbox, port: int = 0) -> http.server.ThreadingHTTPServer:
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            local = (self.headers.get("Host") or "").rsplit(":", 1)[0] in ("127.0.0.1", "localhost")  # not through another site's name
            body = {"/": lambda: page(box.mails), "/count": lambda: str(len(box.mails))}.get(self.path) if local else None
            data = (body() if body else "not found").encode()
            self.send_response(200 if body else 404)
            for k, v in (("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(data))), ("Cache-Control", "no-store"),
                         ("X-Content-Type-Options", "nosniff")):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    class Server(http.server.ThreadingHTTPServer):
        allow_reuse_address = os.name != "nt"  # on Windows it lets a second program listen on a port in use

        def handle_error(self, request, client_address):  # a browser that hung up
            pass
    return Server((HOST, port), Handler)


def main() -> int:
    ap = argparse.ArgumentParser(description="a mail server that delivers nothing and shows what it got")
    ap.add_argument("--smtp-port", type=int, default=2525)
    ap.add_argument("--web-port", type=int, default=8802)
    a = ap.parse_args()
    box = Mailbox(a.smtp_port)
    web = viewer(box, a.web_port)
    threading.Thread(target=box.serve_forever, daemon=True).start()
    print(f"mail server {HOST}:{box.port}, page http://{HOST}:{web.server_address[1]}", flush=True)
    try:
        web.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
