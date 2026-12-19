"""Shared test fixtures for Deploy-1 1a: temporary state roots outside git, a fake clock, stub pipelines, in-process
workers. Prints ids and counts only, never question text."""
from __future__ import annotations

import datetime as dt
import os
import shutil
import tempfile
import threading
import time
from pathlib import Path

from deploy import logstore, worker
from deploy.config import TZ, Config, hr_on, t48_conf

TMP_BASE = Path(os.environ.get("DEXRAG_TEST_TMP", "/data/tmp/claude-1000/dexrag-tests"))  # outside the git tree (/data/Dexmart)


def tmp_cfg(**over) -> tuple[Config, Path]:
    TMP_BASE.mkdir(parents=True, exist_ok=True)
    d = Path(tempfile.mkdtemp(dir=TMP_BASE))
    cfg = Config(state=d / "state", handoff=d / "handoff", anchor=d / "anchor", export=d / "export", backup=d / "backup",
                 releases=d / "releases", **over)
    cfg.ensure()
    return cfg, d


def cleanup(d: Path) -> None:
    for p in d.rglob("*"):
        try:
            p.chmod(0o700 if p.is_dir() else 0o600)
        except OSError:
            pass
    shutil.rmtree(d, ignore_errors=True)


class Clock:
    """Settable aware clock; default Thursday 2026-10-29 10:00 Asia/Taipei (inside the window)."""

    def __init__(self, t: dt.datetime | None = None):
        self.t = t or dt.datetime(2026, 10, 29, 10, 0, tzinfo=TZ)
        self.lock = threading.Lock()

    def __call__(self) -> dt.datetime:
        with self.lock:
            return self.t.astimezone(dt.timezone.utc)

    def set(self, t: dt.datetime) -> None:
        with self.lock:
            self.t = t

    def advance(self, **kw) -> None:
        with self.lock:
            self.t = self.t + dt.timedelta(**kw)


def anchor_now(cfg: Config) -> int:
    from deploy import anchor
    return anchor.run(cfg.handoff, cfg.anchor / "anchors.jsonl")


def store(cfg: Config, clock=None, **kw) -> logstore.LogStore:
    return logstore.LogStore(cfg, clock=clock or Clock(), **kw)


class StubPipeline:
    """Synthetic search pipeline: FORCE_ERROR -> RuntimeError, FORCE_GUARD -> SystemExit, SLOW -> sleeps `slow` s."""
    mode = "search"

    def __init__(self, slow: float = 0.3):
        self.slow = slow
        self.calls = 0

    def warmup(self) -> None:
        pass

    def run(self, q: str, user_level: str) -> dict:
        self.calls += 1
        if "FORCE_ERROR" in q:
            raise RuntimeError("forced")
        if "FORCE_GUARD" in q:
            raise SystemExit("forced guard")
        if "SLOW" in q:
            time.sleep(self.slow)
        hit = {"rank": 1, "chunk_id": "syn-c1", "doc_id": "syn-doc", "version": "1", "pages": [1], "section_key": "syn-s1",
               "product_id": None, "score": 1.0, "lanes": {"bm25": 1}, "rrf_score": 0.03, "base_rank": 1, "ce_score": 1.0}
        return {"display": [{"rank": 1, "title": "Synthetic", "section_path": ["S"], "pages": [1], "text": "synthetic evidence",
                             "citation": "syn-c1"}],
                "log": {"query_tokens": ["x"], "route": {"products": [], "filtered": False},
                        "candidates": {"before_filter": 1, "after_filter": 1}, "identifiers": [], "hits": [hit],
                        "hit_terms": [{"chunk_id": "syn-c1", "terms": {"x": 1.0}}],
                        "gate_nonfrozen": {"decision": "UNAVAILABLE", "reasons": ["NO_FIT"], "features": {}, "label": "非固定流程，未驗證"}},
                "record_level": user_level, "timing": {"search_ms": 1.0}}


def start_worker(cfg: Config, level: str, factory, queue_depth: int = 8, name: str | None = None) -> worker.Worker:
    w = worker.Worker(level, factory, cfg.socket(level), queue_depth)
    started = threading.Event()

    def run():
        w.start()
        started.set()
        w.serve()
    threading.Thread(target=run, name=name or f"worker-{level}", daemon=True).start()
    started.wait(600)
    for _ in range(200):
        if cfg.socket(level).exists():
            break
        time.sleep(0.01)
    return w


def stub_release(cfg: Config, levels=("L3",), tiers: dict | None = None) -> dict:
    from deploy.config import sha256_file, ACCESS_LEVELS
    return {"release_id": "test-release", "mode": "search", "flags": {"gate2": False, "lookup": False}, "answer": None,
            "access_levels_sha256": sha256_file(ACCESS_LEVELS),
            "tiers": tiers or {lv: {"tier_corpus_sha256": "syn"} for lv in levels},
            "config": {"enabled_levels": list(levels), "queue_depth": cfg.queue_depth, "worker_need_gb": 3.4}}


def users(auth, spec=(("alice", "staff", "L3"),)) -> dict[str, str]:
    pw = {}
    for name, role, lv in spec:
        p = f"pw-{name}-correct-horse"
        auth.add_user(name, p, f"Display {name.title()}", role, lv)
        pw[name] = p
    return pw


def login(client, username: str, password: str) -> str:
    """TestClient login through the form (pre-session CSRF); returns the session CSRF token."""
    r = client.get("/login")
    import re
    pre = re.search(r'name="csrf" value="([^"]+)"', r.text)[1]
    r = client.post("/login", content=f"csrf={pre}&username={username}&password={password}",
                    headers={"content-type": "application/x-www-form-urlencoded"}, follow_redirects=False)
    assert r.status_code == 303, r.status_code
    return client.get("/api/session").json()["csrf"]


def report(item: str, data: dict) -> None:
    """Acceptance fragments: written to $DEXRAG_ACCEPT_OUT/<item>.json when set (deploy/acceptance.py merges them)."""
    import json
    import os
    d = os.environ.get("DEXRAG_ACCEPT_OUT")
    if d:
        Path(d).mkdir(parents=True, exist_ok=True)
        (Path(d) / f"{item}.json").write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False))


HR_OFF = {"env": {"DEXRAG_HR": None}}  # a t48 release without the hand-off: general / think are still accepted


class T48Service:
    """Prod-1: a `t48` web app plus an in-process worker around `engine`; ask(payload) -> (code, body, headers).
    `t48` overrides the release's t48 defaults (deploy.config.T48), e.g. {"budget_s": {"general": 1, "think": 240}}."""

    def __init__(self, engine, resolve=None, depth: int = 4, t48: dict | None = None,
                 accounts=(("u0", "staff", "L3"),), clock=None):
        from deploy import app as A
        from deploy.auth import Auth
        self.cfg, self.d = tmp_cfg(rate_per_min=10 ** 6, rate_per_day=10 ** 6)
        self.clock = clock or Clock()
        self.release = stub_release(self.cfg) | {"backend": "t48", "t48": t48 or {}}
        self.pipe = worker.T48Pipeline(engine, resolve=resolve, hr=hr_on(t48_conf(self.release)))
        self.w = start_worker(self.cfg, "L3", lambda: self.pipe, depth)
        self.auth = Auth(self.cfg, clock=lambda: self.clock().timestamp())
        self.pw = users(self.auth, accounts)
        self.store = store(self.cfg, self.clock)
        self.app = A.create_app(self.cfg, self.release, clock=self.clock, store=self.store, auth=self.auth)
        self.c = self.client(accounts[0][0])

    def client(self, user: str):
        from fastapi.testclient import TestClient
        c = TestClient(self.app, base_url="https://testserver")
        c.headers["x-csrf-token"] = login(c, user, self.pw[user])
        return c

    def ask(self, payload, client=None) -> tuple[int, dict, dict]:
        r = (client or self.c).post("/api/ask", json=payload)
        return r.status_code, r.json(), dict(r.headers)

    def records(self) -> list[dict]:
        out = []
        for sg in logstore.segments(self.cfg.logs):
            out += logstore.read_records(sg.path)[0]
        return [x for x in out if x.get("kind") == "request"]

    def close(self) -> None:
        self.w.stop()
        self.store.close()
        cleanup(self.d)
