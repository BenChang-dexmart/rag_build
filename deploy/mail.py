"""A case sent to the company mailbox (docs/briefs/2026-12-23/2-human-mail.md). Two parts, standard library only:

render(case)   subject, plain text and HTML of one case; the page's preview and the mail that goes out are both this.
main()         the sender, a process of its own: `python -m deploy.mail --config FILE [--outbox DIR] [--check]`.

The web process never talks to a mail server. It puts <outbox>/<request_id>.json there (deploy/tickets.py); the sender mails
it, renames the outcome into <outbox>/results/<request_id>.json ({state, attempts, ts}, no customer text), then deletes the
waiting file. One process, one loop. An attempt is counted on disk (results/<request_id>.tries) before the server is called,
so a crash or a restart never leads to more than TRIES sends. A refused login is not an attempt: the account is wrong, not
the letter, so every case waits until it is put right. A crash after the server took the mail and before the outcome is
written sends it once more under the same Message-ID (accepted, PM 2026-12-23).

FILE: {"mail": {host, port, security (starttls | ssl | none; none: 127.0.0.1 only), sender, username, secret_file,
to {engineering, sales}, allow [addresses], per_user_daily}}. Nothing here prints an address, a password or customer text.
"""
from __future__ import annotations

import argparse
import contextlib
import email.policy
import html
import json
import os
import re
import smtplib
import ssl
import sys
import time
import unicodedata
from email.message import EmailMessage
from pathlib import Path

from deploy.config import Config, iso, utcnow, write_private

CATEGORY = {"engineering": "技術", "sales": "業務"}
DETAILS = (("model", "型號"), ("alarm", "警報碼或燈號"), ("symptom", "現象"), ("wiring", "接線或供電"))
FEEDBACK = {"wrong_fact": "內容有誤", "wrong_product": "產品不對", "missing_info": "缺少資訊", "not_in_docs": "手冊沒有", "outdated_doc": "資料過舊",
            "bad_citation": "引用不對", "unclear": "看不懂", "other": "其他"}  # as index.html names them
TRIES, WAIT_S = 4, (60, 5 * 60, 15 * 60)  # the wait after the 1st, 2nd, 3rd attempt
LOGIN_WAIT_S = 15 * 60  # after a refused login: more often could lock the account
TIMEOUT_S, POLL_S = 30, 2
TAKE_S = 10 * 60  # for the server to take the mail (RFC 5321, 4.5.3.2.6): giving up earlier would send it again
SHARED = 0o640  # the web process and the sender read each other's files through their common group
ADDRESS = re.compile(r"[A-Za-z0-9_%+'-]+(?:\.[A-Za-z0-9_%+'-]+)*@(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+[A-Za-z]{2,63}")


def is_address(text) -> bool:
    return isinstance(text, str) and len(text) <= 254 and bool(ADDRESS.fullmatch(text))


# --- the mail ---------------------------------------------------------------------------------------------------------
def one_line(text: str) -> str:
    """For a header or a one-line field: no control, format or line-separator character."""
    kind = unicodedata.category
    return " ".join("".join(" " if kind(c) in ("Cc", "Zl", "Zp") else "" if kind(c) in ("Cf", "Cs") else c for c in text).split())


def _lines(text: str) -> str:
    return "\n".join("".join(c for c in x if unicodedata.category(c) not in ("Cc", "Cf", "Cs", "Zl", "Zp"))
                     for x in text.replace("\t", " ").split("\n")).strip()


def subject(case: dict) -> str:
    model = one_line(case["details"].get("model") or "")[:40]
    marks = [f"案件 {case['request_id'][:8]}", CATEGORY[case["category"]], model, "緊急" if case["urgent"] else ""]
    return "".join(f"[{m}]" for m in marks if m) + " " + one_line(case["question"])[:40]


def _asked(question: str, cut) -> str:
    """The record holds a question up to the limit only: said here, so that nobody answers half a question as a whole one."""
    return f"（客人的原文較長，以下只有前 {len(question)} 字）\n{question}" if cut else question


def sections(case: dict) -> list[tuple[str, list[tuple[str, str]]]]:
    """(heading, [(label, text)]): what both forms of the mail are written from."""
    head = [("案件編號", case["request_id"][:8]), ("類別", CATEGORY[case["category"]])] + ([("緊急", "是")] if case["urgent"] else [])
    cited = dict.fromkeys(f"{s['title']}，{s['page']}" if s["page"] else s["title"] for t in case["turns"] for s in t["sources"])
    talk = [x for i, t in enumerate(case["turns"], 1) for x in ((f"客人 {i}", _asked(t["question"], t.get("cut"))), (f"AI {i}", t["reply"]))]
    said = case.get("feedback")
    out = [("案件", head + [("姓名", case["name"]), ("Email", case["email"])]),
           ("客人補充的資料", [(label, case["details"].get(k) or "") for k, label in DETAILS]),
           ("要處理的問題", [("", _asked(case["question"], case.get("cut")))]),
           *([("客人對答案的意見", [("評價", "沒幫助"), ("問題類別", FEEDBACK.get(said["category"]) or ""), ("意見", said["text"] or "")])] if said else []),
           ("AI 引用的手冊", [("", x) for x in cited] or [("", "沒有引用")]),
           ("完整對話", talk)]
    return [(h, [(label, _lines(text) or "未填") for label, text in rows]) for h, rows in out]


def render(case: dict) -> dict:
    secs = sections(case)
    text = "\n\n".join(f"【{h}】\n" + "\n".join((f"{label}：" + ("\n" if "\n" in v else "") if label else "") + v for label, v in rows)
                       for h, rows in secs) + "\n"
    e = html.escape
    body = "".join(f'<h3 style="margin:1.4em 0 .4em;border-bottom:2px solid #00b4a0">{e(h)}</h3>' + "".join(
        f'<div style="margin:.4em 0;white-space:pre-wrap">{"<b>" + e(label) + "：</b>" if label else ""}{e(v)}</div>' for label, v in rows)
        for h, rows in secs)
    return {"subject": subject(case), "text": text,
            "html": f'<!doctype html><html lang="zh-Hant"><body style="font-family:sans-serif;line-height:1.6;color:#000">{body}</body></html>\n'}


def message(case: dict, conf: dict) -> EmailMessage:
    if not is_address(case["email"]):
        raise ValueError("no address to reply to")
    r, m = render(case), EmailMessage(policy=email.policy.SMTP)
    m["Subject"], m["From"], m["To"], m["Reply-To"] = r["subject"], conf["sender"], conf["to"][case["category"]], case["email"]
    m["Date"] = utcnow()
    m["Message-ID"] = f"<case-{case['request_id']}@{conf['sender'].rpartition('@')[2]}>"  # one per case, whatever the attempt
    m.set_content(r["text"], cte="base64")
    m.add_alternative(r["html"], subtype="html", cte="base64")
    return m


# --- the configuration ------------------------------------------------------------------------------------------------
def load_conf(path: Path) -> dict:
    """The `mail` block, checked; SystemExit names the field, never its value. The web process reads it for per_user_daily."""
    def need(ok, what: str) -> None:
        if not ok:
            raise SystemExit(f"mail config: {what}; refusing to start")
    try:
        c = json.loads(Path(path).read_text("utf-8"))["mail"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise SystemExit(f"mail config: {path} cannot be read ({type(e).__name__}); refusing to start") from None
    need(isinstance(c, dict), "`mail` must be a table")
    c = {"username": None, "secret_file": None, "per_user_daily": 10} | c
    need(isinstance(c.get("host"), str) and c["host"], "host is missing")
    need(type(c.get("port")) is int and 0 < c["port"] < 65536, "port must be a port number")
    need(c.get("security") in ("starttls", "ssl", "none"), "security must be starttls, ssl or none")
    need(c["security"] != "none" or c["host"] == "127.0.0.1", "security none is for 127.0.0.1 only")
    need(is_address(c.get("sender")), "sender must be an address")
    need(isinstance(c.get("to"), dict) and set(c["to"]) == set(CATEGORY), "to must name engineering and sales")
    need(isinstance(c.get("allow"), list) and all(is_address(a) for a in c["allow"]), "allow must be a list of addresses")
    need(all(allowed(a, c) for a in c["to"].values()), "an address in `to` is not in `allow`")
    need((c["username"] is None) == (c["secret_file"] is None), "username and secret_file go together")
    need(type(c["per_user_daily"]) is int and c["per_user_daily"] > 0, "per_user_daily must be a whole number of at least 1")
    return c


def allowed(address, conf: dict) -> bool:
    return is_address(address) and address.casefold() in {a.casefold() for a in conf["allow"]}


def secret(conf: dict) -> str | None:
    if conf["secret_file"] is None:
        return None
    try:
        st, text = os.stat(conf["secret_file"]), Path(conf["secret_file"]).read_text("utf-8").strip()
    except OSError as e:
        raise SystemExit(f"mail config: secret_file cannot be read ({type(e).__name__}); refusing to start") from None
    if os.name != "nt" and (st.st_mode & 0o077 or st.st_uid != os.geteuid()):
        raise SystemExit("mail config: secret_file must be readable by its owner, this process's user, only; refusing to start")
    if not text:
        raise SystemExit("mail config: secret_file is empty; refusing to start")
    return text


# --- the sender -------------------------------------------------------------------------------------------------------
def send(msg: EmailMessage, conf: dict, password: str | None) -> None:
    """Returns once the server has accepted the message for the one recipient; else raises."""
    name = conf["sender"].rpartition("@")[2]  # EHLO: not this machine's name
    if conf["security"] == "ssl":
        s = smtplib.SMTP_SSL(conf["host"], conf["port"], local_hostname=name, timeout=TIMEOUT_S, context=ssl.create_default_context())
    else:
        s = smtplib.SMTP(conf["host"], conf["port"], local_hostname=name, timeout=TIMEOUT_S)
    try:
        if conf["security"] == "starttls":
            s.starttls(context=ssl.create_default_context())
        if password is not None:
            s.login(conf["username"], password)
        s.sock.settimeout(TAKE_S)
        s.send_message(msg, from_addr=conf["sender"], to_addrs=[str(msg["To"])])
        with contextlib.suppress(smtplib.SMTPException, OSError):
            s.sock.settimeout(TIMEOUT_S)
            s.quit()  # already accepted: a bad goodbye changes nothing
    finally:
        s.close()


def is_final(e: Exception) -> bool:
    """A refusal that a later attempt would only repeat: an SMTP 5xx."""
    codes = [v[0] for v in e.recipients.values()] if isinstance(e, smtplib.SMTPRecipientsRefused) else [getattr(e, "smtp_code", 0)]
    return any(500 <= c <= 599 for c in codes)


def write_shared(p: Path, obj: dict) -> None:
    write_private(p, json.dumps(obj, ensure_ascii=False).encode(), SHARED)


def step(conf: dict, password: str | None, outbox: Path, now=time.time) -> bool:
    """One pass over the waiting cases. True: the login was refused, and the pass ended there."""
    results = outbox / "results"
    for p in sorted(outbox.glob("*.json")):
        done, count = results / p.name, results / f"{p.stem}.tries"
        n, state = 0, None
        if not done.exists():  # else: a crash between the outcome and the delete
            with contextlib.suppress(OSError, ValueError, KeyError, TypeError):
                t = json.loads(count.read_text("utf-8"))
                n, due = int(t["attempts"]), float(t["next"])
                if now() < due:
                    continue
            if n >= TRIES:  # the last attempt was cut off
                state = "failed"
            else:
                n += 1
                write_shared(count, {"attempts": n, "next": now() + (*WAIT_S, 0)[n - 1]})
                state = attempt(conf, password, p, n)
                if state == "login":
                    write_shared(count, {"attempts": n - 1, "next": 0})
                    return True
                if state is None:
                    continue
            write_shared(done, {"state": state, "attempts": n, "ts": iso(utcnow())})
        p.unlink(missing_ok=True)
        count.unlink(missing_ok=True)
    return False


def attempt(conf: dict, password: str | None, p: Path, n: int) -> str | None:
    """"sent", "failed", "login" (refused: no case can go out), or None: another attempt follows."""
    why = ""
    try:
        try:
            case = json.loads(p.read_text("utf-8"))
        except FileNotFoundError:  # redacted meanwhile
            return "failed"
        to = conf["to"].get(case["category"])
        if allowed(to, conf):
            send(message(case, conf), conf, password)
            state = "sent"
        else:
            state, why = "failed", "recipient not allowed"
    except smtplib.SMTPAuthenticationError as e:
        print(f"mail: the mail server refused the login ({type(e).__name__} {e.smtp_code}); the cases keep waiting. Put username and "
              f"secret_file right and restart the sender; next try in {LOGIN_WAIT_S // 60} minutes", flush=True)
        return "login"
    except Exception as e:  # noqa: BLE001 - one case must not stop the others; the class only, a server's words may hold an address
        state, why = "failed" if is_final(e) or n >= TRIES else None, type(e).__name__
    print(f"mail: case {p.stem[:8]} attempt {n}: {state or 'will retry'}{' (' + why + ')' if why else ''}", flush=True)
    return state


def main() -> int:
    ap = argparse.ArgumentParser(description="sends the waiting cases by mail")
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--outbox", type=Path, help="default: <state root>/outbox")
    ap.add_argument("--check", action="store_true", help="check the configuration and end")
    a = ap.parse_args()
    conf = load_conf(a.config)
    password = secret(conf)
    if a.check:
        print("mail config ok")
        return 0
    outbox = a.outbox or Config.from_env().outbox
    if not (outbox / "results").is_dir():
        raise SystemExit(f"mail: {outbox / 'results'} is not a folder this process can see; refusing to start")
    with contextlib.suppress(KeyboardInterrupt):
        while True:
            refused = step(conf, password, outbox)
            time.sleep(LOGIN_WAIT_S if refused else POLL_S)
    return 0


if __name__ == "__main__":
    sys.exit(main())
