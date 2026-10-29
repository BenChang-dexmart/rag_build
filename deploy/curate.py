"""Deploy-1 item 22: real questions -> dev / regression candidates, by a human curator, with this local CLI (role `curator`,
run as `dexrag` on this machine). De-identification by program first; the human then checks the masked text, rewrites
if needed and writes the gold label from the documents (not from the system answer).

  python -m deploy.curate list --level L3            masked questions of requests with record_level <= level
  python -m deploy.curate add <request_id> --level L3
  python -m deploy.curate show <request_id>
  python -m deploy.curate label <request_id> --decision PASS --gold c1,c2 --answer-key "..." [--rewrite "..."]

Candidates live in <state>/curation/candidates.jsonl (0600), outside git. Nothing here writes into the repo (the state
root is refused inside a git work tree), opens a sealed set, or calls any AI. Promotion into eval/ is operator item O3.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

from deploy import logstore
from deploy.config import Config, check_state_root, iso, level_rank, utcnow

MASK = {"url": "[網址]", "email": "[電子郵件]", "id": "[身分證號]", "phone": "[電話]", "name": "[姓名]"}
_URL = re.compile(r"(?i)\b(?:https?://|ftp://|www\.)[^\s<>\"'，。、）)]+")
_EMAIL = re.compile(r"(?i)[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}")
_TWID = re.compile(r"(?<![A-Za-z0-9])[A-Za-z][12]\d{8}(?![A-Za-z0-9])")
_PHONE = re.compile("|".join((
    r"(?<![0-9A-Za-z])\+\d{1,3}[\s\-]?\(?\d{1,4}\)?(?:[\s\-]?\d{2,4}){2,4}(?![0-9A-Za-z])",  # international
    r"(?<![0-9A-Za-z])09\d{2}[\s\-]?\d{3}[\s\-]?\d{3}(?![0-9A-Za-z])",  # TW mobile
    r"(?<![0-9A-Za-z])\(0\d{1,2}\)\s?\d{3,4}[\s\-]?\d{4}(?![0-9A-Za-z])",  # (02) 2345-6789
    r"(?<![0-9A-Za-z])0[2-8]\d?[\s\-]\d{3,4}[\s\-]?\d{4}(?![0-9A-Za-z])",  # 02-2345-6789
    r"(?<![0-9A-Za-z])0[2-8]\d{7,8}(?![0-9A-Za-z])",  # 0223456789
)))


def deidentify(text: str, display_names) -> str:
    """Masks URLs, e-mail addresses, Taiwan ID numbers, phone numbers and every known user's display name. Technical
    identifiers (0x6041, 3046h, 01-23, byte strings) and product names are kept."""
    t = _URL.sub(MASK["url"], text)
    t = _EMAIL.sub(MASK["email"], t)
    t = _TWID.sub(MASK["id"], t)
    t = _PHONE.sub(MASK["phone"], t)
    for n in sorted({n for n in display_names if n and n.strip()}, key=len, reverse=True):
        t = re.sub(re.escape(n), MASK["name"], t, flags=re.IGNORECASE)
    return t


def _records(cfg: Config) -> list[dict]:
    return [x for sg in logstore.segments(cfg.logs) if sg.state in ("closed", "open")
            for x in logstore.read_records(sg.path)[0]]


def known_names(cfg: Config, recs: list[dict] | None = None) -> set[str]:
    names = {((x.get("user") or {}).get("display_name")) for x in (recs if recs is not None else _records(cfg))}
    users = cfg.state / "users.json"
    if users.exists():
        try:
            u = json.loads(users.read_text("utf-8"))
            names |= {v.get("display_name") for v in (u.values() if isinstance(u, dict) else u) if isinstance(v, dict)}
        except ValueError:
            pass
    return {n for n in names if isinstance(n, str) and n.strip() and n != logstore.REDACTED}


def curator_view(cfg: Config, level: str) -> list[dict]:
    """Requests visible to a curator of `level`: record_level <= level (item 19 / 32(d)), masked."""
    recs = _records(cfg)
    names = known_names(cfg, recs)
    out = []
    for x in recs:
        if x.get("kind") != "request" or "question" not in x or x.get("status") != "ok":
            continue
        if level_rank(x.get("record_level", "L4")) > level_rank(level):
            continue
        out.append({"request_id": x["request_id"], "record_level": x["record_level"], "ts": x.get("ts_start"),
                    "masked_question": deidentify(x["question"], names),
                    "evidence": [h["chunk_id"] for h in x.get("hits") or []]})
    return out


def _cand_path(cfg: Config) -> Path:
    check_state_root(cfg.state)
    cfg.curation.mkdir(parents=True, exist_ok=True)
    return cfg.curation / "candidates.jsonl"


def load_candidates(cfg: Config) -> dict[str, dict]:
    p = _cand_path(cfg)
    out: dict[str, dict] = {}
    if p.exists():
        for x in p.read_text("utf-8").splitlines():
            if x.strip():
                r = json.loads(x)
                out[r["request_id"]] = r
    return out


def _save(cfg: Config, cands: dict[str, dict]) -> None:
    p = _cand_path(cfg)
    tmp = p.with_name(p.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, "".join(json.dumps(c, ensure_ascii=False, sort_keys=True) + "\n" for c in cands.values()).encode())
        os.fsync(fd)
    finally:
        os.close(fd)
    os.replace(tmp, p)


def add(cfg: Config, request_id: str, level: str) -> dict:
    v = {x["request_id"]: x for x in curator_view(cfg, level)}
    if request_id not in v:
        raise SystemExit("request not found among the requests this level may curate")
    cands = load_candidates(cfg)
    c = cands.get(request_id) or {"request_id": request_id, "record_level": v[request_id]["record_level"],
                                  "masked_question": v[request_id]["masked_question"], "status": "masked_unchecked",
                                  "decision": None, "gold_chunk_ids": [], "answer_key": None, "created": iso(utcnow())}
    cands[request_id] = c
    _save(cfg, cands)
    return c


def label(cfg: Config, request_id: str, decision: str, gold: list[str], answer_key: str, rewrite: str | None = None,
          curator: str | None = None) -> dict:
    cands = load_candidates(cfg)
    if request_id not in cands:
        raise SystemExit("no such candidate; add it first")
    if decision not in ("PASS", "CLARIFY", "ABSTAIN"):
        raise SystemExit("decision must be PASS, CLARIFY or ABSTAIN")
    c = cands[request_id]
    if rewrite is not None:
        c["masked_question"] = deidentify(rewrite, known_names(cfg))
    c |= {"decision": decision, "gold_chunk_ids": gold, "answer_key": answer_key, "status": "labelled_human_checked",
          "curator": curator, "labelled": iso(utcnow())}
    _save(cfg, cands)
    return c


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("list")
    s.add_argument("--level", required=True)
    s = sub.add_parser("add")
    s.add_argument("request_id")
    s.add_argument("--level", required=True)
    s = sub.add_parser("show")
    s.add_argument("request_id")
    s = sub.add_parser("label")
    s.add_argument("request_id")
    s.add_argument("--decision", required=True)
    s.add_argument("--gold", default="")
    s.add_argument("--answer-key", required=True)
    s.add_argument("--rewrite")
    s.add_argument("--curator")
    a = ap.parse_args()
    cfg = Config.from_env()
    if a.cmd == "list":
        out = curator_view(cfg, a.level)
    elif a.cmd == "add":
        out = add(cfg, a.request_id, a.level)
    elif a.cmd == "show":
        out = load_candidates(cfg).get(a.request_id)
    else:
        out = label(cfg, a.request_id, a.decision, [g for g in a.gold.split(",") if g], a.answer_key, a.rewrite, a.curator)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
