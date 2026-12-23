"""Deploy-1 items 10, 13, 15: local accounts (admin-created, scrypt), server-side sessions (secrets + HMAC cookie),
lockout, CSRF, roles, user levels and the chained user-level audit (audit_tiers.jsonl).

  python3 -m deploy.auth add <username> --display-name N --role staff|curator|rd|admin --level L3   (password on stdin)
  python3 -m deploy.auth set-level <username> L3 --actor A --confirmed-by B --reason TEXT
  python3 -m deploy.auth set-password <username> [--actor A]   (password on stdin; Cloud-Trial-1 CT-6': reset + unlock)
  python3 -m deploy.auth show <username>   (JSON: exists, role, level; never the password hash)
"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import hmac
import json
import os
import secrets
import sys
import contextlib
from deploy.file_lock import exclusive
import threading
import time
from pathlib import Path

from deploy import logstore
from deploy.config import LEVELS, Config, iso, utcnow, write_private

ROLES = ("staff", "curator", "rd", "admin")  # item 10 (+ `rd`, which item 21a names as a reader of the RD view)
SCRYPT = {"n": 2 ** 15, "r": 8, "p": 1, "maxmem": 64 * 1024 * 1024, "dklen": 32}  # item 10 (maxmem 64 MiB)
COOKIE, PRE_COOKIE = "dexrag_session", "dexrag_pre"
NOBODY = {"salt": "00" * 16, "hash": "", "n": SCRYPT["n"], "r": SCRYPT["r"], "p": SCRYPT["p"]}  # no password matches it


def hash_password(pw: str, salt: bytes | None = None) -> dict:
    salt = salt or secrets.token_bytes(16)
    h = hashlib.scrypt(pw.encode("utf-8"), salt=salt, **SCRYPT)
    return {"salt": salt.hex(), "hash": h.hex(), "n": SCRYPT["n"], "r": SCRYPT["r"], "p": SCRYPT["p"]}


def check_password(pw: str, rec: dict) -> bool:
    h = hashlib.scrypt(pw.encode("utf-8"), salt=bytes.fromhex(rec["salt"]), n=rec["n"], r=rec["r"], p=rec["p"],
                       maxmem=SCRYPT["maxmem"], dklen=SCRYPT["dklen"])
    return hmac.compare_digest(h.hex(), rec["hash"])


class AuthError(Exception):
    pass


class Auth:
    """State: <state>/users.json, <state>/sessions.json, <state>/secret/hmac.key (all 0600)."""

    def __init__(self, cfg: Config, clock=time.time):
        self.cfg, self.clock = cfg, clock
        self.lock = threading.RLock()
        self.users_path, self.sessions_path = cfg.state / "users.json", cfg.state / "sessions.json"
        kp = cfg.state / "secret" / "hmac.key"
        if not kp.exists():
            kp.parent.mkdir(parents=True, exist_ok=True)
            write_private(kp, secrets.token_bytes(32))
        self.key = kp.read_bytes()
        self.sessions = json.loads(self.sessions_path.read_text()) if self.sessions_path.exists() else {}

    @contextlib.contextmanager
    def _locked(self):
        """Thread lock plus an flock on <state>/users.lock: the web process and the admin CLI both rewrite users.json."""
        with self.lock:
            fd = os.open(self.cfg.state / "users.lock", os.O_RDWR | os.O_CREAT, 0o600)
            try:
                with exclusive(fd):
                    yield
            finally:
                os.close(fd)

    # --- users ---
    def users(self) -> dict:
        return json.loads(self.users_path.read_text("utf-8")) if self.users_path.exists() else {}

    def _save_users(self, u: dict) -> None:
        write_private(self.users_path, json.dumps(u, ensure_ascii=False, sort_keys=True, indent=1).encode())

    def add_user(self, username: str, password: str, display_name: str, role: str = "staff", level: str = "L3") -> None:
        if role not in ROLES or level not in LEVELS:
            raise AuthError("unknown role or level")
        if len(password) < self.cfg.password_min:
            raise AuthError(f"password must have at least {self.cfg.password_min} characters")
        with self._locked():
            u = self.users()
            if username in u:
                raise AuthError("user exists")
            # an account's history is found by its name, so a name with records would show them to the new person
            if any((x.get("user") or {}).get("username") == username for sg in logstore.segments(self.cfg.logs)
                   for x in logstore.read_records(sg.path)[0]):
                raise AuthError(f"{username} already has records of an earlier account; choose another username")
            u[username] = {"display_name": display_name, "role": role, "level": level, "scrypt": hash_password(password),
                           "failed": 0, "locked_until": 0, "created": iso(utcnow())}
            self._save_users(u)

    def set_password(self, username: str, password: str, actor: str) -> dict:
        """CT-6' (Fable 11-23): an admin resets a password (forgotten or locked out); the lock and failure count are
        cleared. Sessions already open stay open (the web process holds them). Recorded in audit_tiers.jsonl."""
        if len(password) < self.cfg.password_min:
            raise AuthError(f"password must have at least {self.cfg.password_min} characters")
        with self._locked():
            u = self.users()
            if username not in u:
                raise AuthError("unknown user")
            u[username] |= {"scrypt": hash_password(password), "failed": 0, "locked_until": 0}
            rec = audit_append(self.cfg, {"kind": "user_password_reset", "actor": actor, "ts": iso(utcnow()), "target": username})
            self._save_users(u)
            return rec

    def user(self, username: str) -> dict | None:
        x = self.users().get(username)
        return None if x is None else {k: v for k, v in x.items() if k != "scrypt"} | {"username": username}

    def set_level(self, username: str, new: str, actor: str, confirmed_by: str, reason: str, log=None) -> dict:
        """Item 15: a user-level change needs a second admin; recorded in audit_tiers.jsonl (chained, digest handed off)."""
        with self._locked():
            u = self.users()
            if new not in LEVELS or username not in u:
                raise AuthError("unknown user or level")
            if actor == confirmed_by or any(u.get(a, {}).get("role") != "admin" for a in (actor, confirmed_by)):
                raise AuthError("a level change needs two different admins")
            old = u[username]["level"]
            u[username]["level"] = new
            rec = audit_append(self.cfg, {"kind": "user_level_change", "actor": actor, "ts": iso(utcnow()), "target": username,
                                          "old_level": old, "new_level": new, "reason": reason, "confirmed_by": confirmed_by})
            self._save_users(u)
            return rec

    # --- login / sessions ---
    def _sign(self, s: str) -> str:
        return s + "." + hmac.new(self.key, s.encode(), hashlib.sha256).hexdigest()

    def _unsign(self, v: str | None) -> str | None:
        if not v or "." not in v:
            return None
        s, _ = v.rsplit(".", 1)
        return s if hmac.compare_digest(self._sign(s).encode("utf-8"), v.encode("utf-8")) else None

    def pre_token(self) -> str:
        """Login CSRF (no session yet): a signed random token, sent as a cookie and as a form field."""
        return self._sign(secrets.token_urlsafe(24))

    def check_pre(self, cookie: str | None, form: str | None) -> bool:
        return bool(cookie and form and hmac.compare_digest(cookie.encode("utf-8"), form.encode("utf-8")) and self._unsign(cookie))

    def login(self, username: str, password: str) -> tuple[str, str]:
        """Returns (cookie value, csrf). A new session id every login (no fixation). Lock 15 min after 5 failures.
        The password is worked out before the lock is taken (every request needs the lock), once for any account: unknown,
        locked or not. It counts only under the lock, against the account as it is then: guesses sent together are still
        counted one by one, and the right password does not open an account they locked."""
        seen = self.users().get(username, {}).get("scrypt")
        right = check_password(password, seen or NOBODY)
        with self._locked():
            u = self.users()
            rec = u.get(username)
            now = self.clock()
            if rec is None:
                raise AuthError("login failed")
            if rec["locked_until"] > now:
                raise AuthError("locked")
            if rec["scrypt"] != seen:  # reset meanwhile
                right = check_password(password, rec["scrypt"])
            if not right:
                rec["failed"] += 1
                if rec["failed"] >= self.cfg.lock_after:
                    rec["locked_until"], rec["failed"] = now + self.cfg.lock_s, 0
                self._save_users(u)
                raise AuthError("locked" if rec["locked_until"] > now else "login failed")
            rec["failed"] = 0
            self._save_users(u)
            sid, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
            self.sessions[hashlib.sha256(sid.encode()).hexdigest()] = {"user": username, "created": now, "last": now, "csrf": csrf}
            self._save_sessions()
            return self._sign(sid), csrf

    def session(self, cookie: str | None) -> dict | None:
        """Session for a cookie, or None (unknown, forged, idle > 8 h, older than 12 h). Touches `last`."""
        sid = self._unsign(cookie)
        if sid is None:
            return None
        with self.lock:
            k = hashlib.sha256(sid.encode()).hexdigest()
            s = self.sessions.get(k)
            now = self.clock()
            if s is None:
                return None
            if now - s["last"] > self.cfg.session_idle_s or now - s["created"] > self.cfg.session_abs_s:
                del self.sessions[k]
                self._save_sessions()
                return None
            s["last"] = now
            return dict(s, key=k)

    def logout(self, cookie: str | None) -> None:
        sid = self._unsign(cookie)
        if sid:
            with self.lock:
                self.sessions.pop(hashlib.sha256(sid.encode()).hexdigest(), None)
                self._save_sessions()

    def _save_sessions(self) -> None:
        write_private(self.sessions_path, json.dumps(self.sessions, sort_keys=True).encode())


def rotate_key(cfg: Config) -> None:
    """Item 29: a new session HMAC key on each release (every session ends; users log in again)."""
    cfg.ensure()  # the first switch on a fresh host runs before any service has created the state tree
    write_private(cfg.state / "secret" / "hmac.key", secrets.token_bytes(32))
    write_private(cfg.state / "sessions.json", b"{}")


# --- audit_tiers.jsonl (item 15): append-only, chained, digest to the handoff directory --------------------------------
def audit_append(cfg: Config, rec: dict) -> dict:
    p = cfg.state / "audit_tiers.jsonl"
    lk = os.open(cfg.state / "audit_tiers.lock", os.O_RDWR | os.O_CREAT, 0o600)
    try:
        with exclusive(lk):
            return _audit_append(cfg, p, rec)
    finally:
        os.close(lk)


def _audit_append(cfg: Config, p, rec: dict) -> dict:
    prev, seq = logstore.GENESIS, 0
    if p.exists():
        recs, _ = logstore.read_records(p)
        if recs:
            prev, seq = recs[-1]["sha256"], recs[-1]["seq"] + 1
    rec = dict(rec, seq=seq, prev_sha256=prev, segment="audit_tiers", nonce=secrets.token_hex(16))
    rec["sha256"] = logstore.rec_hash(rec)
    fd = os.open(p, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(fd, logstore.line(rec))
        os.fsync(fd)
    finally:
        os.close(fd)
    logstore.write_handoff(cfg.handoff, {"kind": "audit_tiers", "segment": "audit_tiers", "file": p.name, "seq": seq,
                                         "sha256": rec["sha256"], "count": seq + 1})
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("add")
    a1.add_argument("username")
    a1.add_argument("--display-name", required=True)
    a1.add_argument("--role", default="staff", choices=ROLES)
    a1.add_argument("--level", default="L3", choices=LEVELS)
    a2 = sub.add_parser("set-level")
    a2.add_argument("username")
    a2.add_argument("level", choices=LEVELS)
    a2.add_argument("--actor", required=True)
    a2.add_argument("--confirmed-by", required=True)
    a2.add_argument("--reason", required=True)
    a3 = sub.add_parser("set-password")
    a3.add_argument("username")
    a3.add_argument("--actor", default=os.environ.get("SUDO_USER") or os.environ.get("USER") or "unknown")
    a4 = sub.add_parser("show")
    a4.add_argument("username")
    a = ap.parse_args()
    cfg = Config.from_env()
    cfg.ensure()
    au = Auth(cfg)
    if a.cmd == "add":
        pw = getpass.getpass("password: ") if sys.stdin.isatty() else sys.stdin.readline().rstrip("\n")
        au.add_user(a.username, pw, a.display_name, a.role, a.level)
        print(json.dumps({"added": a.username, "role": a.role, "level": a.level}))
    elif a.cmd == "show":
        u = au.user(a.username)
        print(json.dumps({"exists": False} if u is None else {"exists": True, "role": u["role"], "level": u["level"]}))
    elif a.cmd == "set-password":
        pw = getpass.getpass("new password: ") if sys.stdin.isatty() else sys.stdin.readline().rstrip("\n")
        r = au.set_password(a.username, pw, a.actor)
        print(json.dumps({"password_reset": a.username, "seq": r["seq"]}))
    else:
        r = au.set_level(a.username, a.level, a.actor, a.confirmed_by, a.reason)
        print(json.dumps({"seq": r["seq"], "old": r["old_level"], "new": r["new_level"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
