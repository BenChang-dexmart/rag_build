"""Deploy-1 operations (items 9, 25, 26, 27, 35): dexrag-ctl.

  python3 -m deploy.ops tls --host NAME --ip A.B.C.D       local CA + server certificate (openssl), keys 0600
  python3 -m deploy.ops start-gate                         exit 0 when the worker may start now (window, iGPU, memory);
                                                           every refusal is appended to <state>/run/start-gate.log
  python3 -m deploy.ops stop                               dexrag-ctl stop: stop the worker at once (systemctl)
  python3 -m deploy.ops backup | restore <tar> <dir>       nightly tar + sha256 manifest, 35 days; restore drill
  python3 -m deploy.ops daily                              <state>/reports/daily-YYYY-MM-DD.txt (numbers + anchor line)
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
from pathlib import Path

from deploy.config import TZ, Config, iso, sha256_file, utcnow, write_private

BACKUP_PARTS = ("logs", "packages", "users.json", "sessions.json", "audit_tiers.jsonl", "curation", "errata_candidates.jsonl",
                "reports", "tiers")


# --- TLS (item 9) ------------------------------------------------------------------------------------------------------
def tls(cfg: Config, host: str, ip: str, days: int = 825) -> dict:
    d = cfg.state / "tls"
    d.mkdir(parents=True, exist_ok=True)
    os.chmod(d, 0o700)
    run = lambda *a: subprocess.run(a, check=True, capture_output=True)  # noqa: E731
    old = os.umask(0o077)
    try:
        if not (d / "ca.key").exists():
            run("openssl", "req", "-x509", "-newkey", "rsa:3072", "-nodes", "-keyout", str(d / "ca.key"), "-out", str(d / "ca.crt"),
                "-days", "3650", "-subj", "/CN=Dexmart RAG local CA", "-addext", "basicConstraints=critical,CA:TRUE",
                "-addext", "keyUsage=critical,keyCertSign,cRLSign")
        run("openssl", "req", "-newkey", "rsa:3072", "-nodes", "-keyout", str(d / "server.key"), "-out", str(d / "server.csr"),
            "-subj", f"/CN={host}")
        ext = d / "server.ext"
        ext.write_text(f"subjectAltName=DNS:{host},IP:{ip}\nbasicConstraints=CA:FALSE\nkeyUsage=digitalSignature,keyEncipherment\n"
                       "extendedKeyUsage=serverAuth\n")
        run("openssl", "x509", "-req", "-in", str(d / "server.csr"), "-CA", str(d / "ca.crt"), "-CAkey", str(d / "ca.key"),
            "-CAcreateserial", "-out", str(d / "server.crt"), "-days", str(days), "-extfile", str(ext))
    finally:
        os.umask(old)
    for f in ("ca.key", "server.key"):
        os.chmod(d / f, 0o600)
    return {"ca": str(d / "ca.crt"), "cert": str(d / "server.crt"), "key": str(d / "server.key")}


# --- start gate / stop (item 26) ---------------------------------------------------------------------------------------
def start_gate(cfg: Config, now: dt.datetime | None = None, holders=None, avail_gb: float | None = None,
               need_gb: float = 3.4) -> tuple[bool, str]:
    """(may start, reason). holders / avail_gb injectable for tests; defaults read embed.gpu_holders / MemAvailable."""
    import fnmatch
    import embed
    now = now or utcnow()
    if not cfg.in_window(now):
        return False, "outside the service window"
    hs = embed.gpu_holders() if holders is None else holders
    other = [h for h in hs if not any(fnmatch.fnmatch(h, p) for p in embed.RR_GPU_OK)]
    if other:
        return False, f"iGPU held by {other}"
    av = embed.mem_available_gb() if avail_gb is None else avail_gb
    if av < need_gb + 1.0:
        return False, f"{av:.1f} GB available < {need_gb} + 1 GB"
    return True, "ok"


def log_gate(cfg: Config, ok: bool, reason: str, now: dt.datetime | None = None) -> None:
    p = cfg.run / "start-gate.log"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f:
        f.write(json.dumps({"ts": iso(now or utcnow()), "start": ok, "reason": reason}) + "\n")


def must_stop(cfg: Config, now: dt.datetime) -> str | None:
    """'stop' at/after the window stop (22:30), 'kill' at/after the hard stop (22:40), else None."""
    t = now.astimezone(TZ)
    if cfg.past_kill(now):
        return "kill"
    if not cfg.in_window(now):
        return "stop"
    return None


# --- backups (item 27) -------------------------------------------------------------------------------------------------
def backup(cfg: Config, now: dt.datetime | None = None) -> Path:
    now = now or utcnow()
    cfg.backup.mkdir(parents=True, exist_ok=True)
    name = f"dexrag-{now.astimezone(TZ).strftime('%Y%m%d-%H%M%S')}"
    tar_p = cfg.backup / f"{name}.tar"
    files = {}
    with tarfile.open(tar_p, "w") as t:
        for part in BACKUP_PARTS:
            p = cfg.state / part
            if not p.exists():
                continue
            for f in sorted([p] if p.is_file() else [x for x in p.rglob("*") if x.is_file()]):
                rel = str(f.relative_to(cfg.state))
                files[rel] = sha256_file(f)
                t.add(f, arcname=rel)
        anchors = cfg.anchor / "anchors.jsonl"
        if anchors.exists():  # item 27 lists anchors; a copy only (the anchor file itself stays dexrag-anchor's)
            files["anchor/anchors.jsonl"] = sha256_file(anchors)
            t.add(anchors, arcname="anchor/anchors.jsonl")
    os.chmod(tar_p, 0o600)
    man = {"tar": tar_p.name, "tar_sha256": sha256_file(tar_p), "files": files, "created": iso(now)}
    write_private(cfg.backup / f"{name}.manifest.json", json.dumps(man, indent=1, sort_keys=True).encode())
    prune(cfg, now)
    return tar_p


def prune(cfg: Config, now: dt.datetime) -> list[str]:
    gone = []
    for m in cfg.backup.glob("dexrag-*.manifest.json"):
        created = dt.datetime.fromisoformat(json.loads(m.read_text())["created"].replace("Z", "+00:00"))
        if (now - created).days > cfg.backup_keep_days:
            (cfg.backup / m.name.replace(".manifest.json", ".tar")).unlink(missing_ok=True)
            m.unlink()
            gone.append(m.name)
    return gone


def restore(tar_p: Path, dest: Path) -> dict:
    """Restore drill (item 35): check the tar and every file against the manifest, extract into `dest` (a new state root)."""
    man = json.loads(tar_p.with_name(tar_p.name.replace(".tar", ".manifest.json")).read_text())
    if sha256_file(tar_p) != man["tar_sha256"]:
        raise SystemExit("backup tar does not match its manifest")
    dest.mkdir(parents=True, exist_ok=True)
    os.chmod(dest, 0o700)
    with tarfile.open(tar_p) as t:
        t.extractall(dest, filter="data")
    bad = [f for f, h in man["files"].items() if sha256_file(dest / f) != h]
    if bad:
        raise SystemExit(f"restored files differ from the manifest: {len(bad)}")
    return {"files": len(man["files"]), "ok": True}


# --- daily summary (item 25) -------------------------------------------------------------------------------------------
def daily(cfg: Config, date: str | None = None) -> Path:
    from deploy import anchor, logstore
    date = date or utcnow().astimezone(TZ).date().isoformat()
    recs = []
    for sg in logstore.segments(cfg.logs):
        for x in logstore.read_records(sg.path)[0]:
            ts = x.get("ts_start") or x.get("ts")
            if ts and dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(TZ).date().isoformat() == date:
                recs.append(x)
    req = [x for x in recs if x.get("kind") == "request"]
    st: dict[str, int] = {}
    for x in req:
        st[x["status"]] = st.get(x["status"], 0) + 1
    fb = [x for x in recs if x.get("kind") == "feedback"]
    v = logstore.verify(cfg)
    reached = sum(st.get(s, 0) for s in ("ok", "error", "refused_guard"))
    err = (st.get("error", 0) + st.get("refused_guard", 0)) / reached if reached else 0.0
    lines = [f"Dexmart RAG daily summary {date} (numbers only)",
             f"requests: {len(req)}; " + ", ".join(f"{k} {n}" for k, n in sorted(st.items())),
             f"feedback: {len(fb)} (down {sum(1 for x in fb if x['rating'] == 'down')})",
             f"error rate (error + refused_guard / reached the worker): {err:.4f} of {reached}",
             f"chain check: {'ok' if v['ok'] else 'FAILED (' + str(len(v['errors'])) + ' errors)'}; orphan request_start: {len(v['orphan_request_starts'])}",
             anchor.summary_line(cfg.anchor / "anchors.jsonl")]
    alerts = (["ALERT error rate > 2 %"] if err > 0.02 else []) + ([] if v["ok"] else ["ALERT chain or anchor mismatch"])
    gl = cfg.run / "start-gate.log"
    if gl.exists():
        refusals = [json.loads(x) for x in gl.read_text().splitlines() if x.strip()]
        n = sum(1 for x in refusals if not x["start"] and x["ts"][:10] == date)
        lines.append(f"worker start refusals today: {n}")
    lines += alerts
    out = cfg.reports / f"daily-{date}.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    write_private(out, ("\n".join(lines) + "\n").encode())
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tls")
    t.add_argument("--host", required=True)
    t.add_argument("--ip", required=True)
    sub.add_parser("start-gate")
    sub.add_parser("stop")
    sub.add_parser("backup")
    r = sub.add_parser("restore")
    r.add_argument("tar", type=Path)
    r.add_argument("dest", type=Path)
    sub.add_parser("daily")
    a = ap.parse_args()
    cfg = Config.from_env()
    if a.cmd == "tls":
        print(json.dumps(tls(cfg, a.host, a.ip)))
    elif a.cmd == "start-gate":
        ok, why = start_gate(cfg)
        log_gate(cfg, ok, why)
        print(why)
        return 0 if ok else 1
    elif a.cmd == "stop":
        return subprocess.run(["systemctl", "stop", "dexmart-rag-worker@L3.service"]).returncode
    elif a.cmd == "backup":
        print(backup(cfg))
    elif a.cmd == "restore":
        print(json.dumps(restore(a.tar, a.dest)))
    elif a.cmd == "daily":
        print(daily(cfg))
    return 0


if __name__ == "__main__":
    sys.exit(main())
