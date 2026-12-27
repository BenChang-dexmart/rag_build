"""Deploy-1 items 2, 4, 5, 7, 12, 19, 26, 29: the RAG worker, one process per served tier (v1: exactly one, L3).

Loads only <state>/tiers/<level>/ plus the models; runs requests one at a time (R8; a t48 release may set `concurrency`)
from a bounded queue (default depth 8); talks to the web process over a Unix socket (mode 0600), one JSON line per request / response.
Every pipeline call is wrapped in `except BaseException` (item 7): KeyboardInterrupt re-raised, SystemExit ->
`refused_guard`, anything else -> `error` with error_class only.

  deploy/.venv/bin/python -m deploy.worker --level L3        (systemd: started only in the window, item 26)
"""
from __future__ import annotations

import argparse
import builtins
import contextvars
import json
import os
import queue
import socket
import sys
import threading
import time
import traceback
import urllib.error
import urllib.request
from http.client import HTTPException
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"  # item 29, before any model import
os.environ["TRANSFORMERS_OFFLINE"] = "1"

import asked  # noqa: E402  (no engine module either)
import look_again  # noqa: E402
import reply_language  # noqa: E402
import turn  # noqa: E402  (the chat, no engine module)
from deploy.config import Config, apply_env, hr_on, sha256_file, t48_conf  # noqa: E402

DISPLAY_N = 6  # the evidence list shows the Gate's top 6 (item 36 judges relevant-in-top-6); the log keeps every hit


HR_REFUSED = "H1 registry refused"  # a start refusal with its own reason, hr_registry


class PromptReached(RuntimeError):
    pass


def forbid_prompt() -> None:
    """Item 29: the trust_remote_code prompt path must not be reachable; reaching input() refuses the start."""
    def _no_input(*a, **k):
        raise PromptReached("an interactive prompt was reached (trust_remote_code?); refusing to start")
    builtins.input = _no_input


class SearchPipeline:
    mode = "search"

    def __init__(self, store, search, classifier, amap: dict):
        self.store, self.search, self.classifier, self.amap = store, search, classifier, amap
        self.by_id = {c["chunk_id"]: c for c in store.chunks}

    def warmup(self) -> None:
        """Loads the query encoder, and the reranker when live scoring is on (item 25 'warm-up done')."""
        self.search.dense.encode("warm-up")
        sc = self.search.scorer
        if getattr(sc, "live", False):
            sc.loader(sc.model)

    def run(self, question: str, user_level: str) -> dict:
        from deploy import search as S
        from deploy import tiers
        t0 = time.perf_counter()
        res = self.search.search(question)
        t1 = time.perf_counter()
        hits = []
        for h in res["hits"]:
            c = self.by_id[h["chunk_id"]]
            hits.append({"rank": h["rank"], "chunk_id": h["chunk_id"], "doc_id": h["doc_id"], "version": c.get("version"),
                         "pages": h["pages"], "section_key": c.get("section_key"), "product_id": c.get("product_id"),
                         "score": h["score"], "lanes": h.get("lanes"), "rrf_score": h.get("rrf_score"),
                         "base_rank": h.get("base_rank"), "ce_score": h.get("ce_score")})
        display = [{"rank": h["rank"], "title": h["title"], "section_path": self.by_id[h["chunk_id"]].get("section_path"),
                    "pages": h["pages"], "text": h["text"], "citation": h["chunk_id"]} for h in res["hits"][:DISPLAY_N]]
        tr = res["trace"]
        g = res["gate"]
        log = {"query_tokens": tr["query_tokens"], "route": tr["route"], "candidates": tr["candidates"],
               "identifiers": tr.get("identifiers"), "hits": hits,
               # matched query terms are question-derived: one top-level field so a redaction can replace it whole
               "hit_terms": [{"chunk_id": h["chunk_id"], "terms": h.get("terms")} for h in res["hits"]],
               "gate_nonfrozen": {"decision": g["decision"], "reasons": g["reasons"], "features": tr["gate_features"],
                                  "label": S.GATE_LABEL}}
        ev = [tiers.doc_level(self.amap, h["doc_id"]) for h in hits]
        rl = self.classifier.record_level(question, user_level, ev)
        return {"display": display, "log": log, "record_level": rl,
                "timing": {"search_ms": round((t1 - t0) * 1000, 1)}}


def t48_error_class(e: BaseException) -> str:
    """Prod-1 item 6: LLM unreachable / any HTTP error (4xx: it refused the
    request, e.g. one over --max-model-len) -> error_llm; a timed-out call -> error_timeout; else error_internal."""
    if isinstance(e, urllib.error.HTTPError):
        return "error_llm"
    if isinstance(e, TimeoutError) or isinstance(getattr(e, "reason", None), TimeoutError):
        return "error_timeout"
    if isinstance(e, (urllib.error.URLError, ConnectionError, HTTPException)):
        return "error_llm"
    return "error_internal"


def _connection_error(e: BaseException) -> bool:
    """Item 6: only these are retried (once): refused / reset / closed before a response."""
    if isinstance(e, urllib.error.HTTPError):
        return False
    return isinstance(e, ConnectionError) or isinstance(getattr(e, "reason", None), ConnectionError)


# Item 5: what the engine retrieved and dropped for the request being run, recorded around the engine (no engine edit).
# Each request sets its own dict; a thread the engine opens notes into it when it runs in a copy of the request's context
# (reason.generate_samples), and outside a request nothing is noted.
_CAPTURE: contextvars.ContextVar[dict | None] = contextvars.ContextVar("t48_capture", default=None)


def _instrument(engine) -> None:
    """Wrap the engine's two retrieval entry points (demo/server.py retrieve_chunks, retrieve_chunks_for_products) and
    mvp4.answer once; the wrappers return what they are given and only note chunk ids and dropped-claim counts."""
    if getattr(engine, "_t48_capture", False):
        return
    for name in ("retrieve_chunks", "retrieve_chunks_for_products"):
        orig = getattr(engine, name, None)
        if orig is not None:
            def wrapped(*a, _orig=orig, **k):
                out = _orig(*a, **k)
                if (cap := _CAPTURE.get()) is not None:
                    cap["ids"].extend(out[1])
                return out
            setattr(engine, name, wrapped)
    engine._t48_capture = True
    mvp4 = sys.modules.get("mvp4")  # loaded with the real engine only
    if mvp4 is not None and not getattr(mvp4.answer, "_t48_capture", False):
        orig_answer = mvp4.answer

        def answer(*a, **k):
            out = orig_answer(*a, **k)
            if (cap := _CAPTURE.get()) is not None:
                cap["dropped"].append(len(out.get("dropped") or []))
            return out
        answer._t48_capture = True
        mvp4.answer = answer


ASKED_FOR = 40  # characters the reply to an ask-back (a model) may add to a question that already has the full length


class T48Pipeline:
    """Prod-1 item 2: the DEMO's DemoEngine (demo/server.py) behind the worker queue. The engine gets exactly what the
    DEMO /ask hands it (server.py:452-470): the question .strip()-ed, followup_handoff, merged by resolve_followup_question, then the
    500-character check, then engine.ask(question, mode). Returns the DEMO reply JSON nested under "reply".
    With `chat` in the request (DEXRAG_TURN) turn.read says the question first, or that the message asks nothing; hand-off and
    merge run only where it does neither. With `whole` in the chat (DEXRAG_CHATWRITE) the answer is written from the chat, whoever said the question."""
    mode = "t48"
    ask_word = staticmethod(lambda question, turn, state, engine, reply: reply)  # demo.server's with the engine's own resolve

    def __init__(self, engine, model: str | None = None, resolve=None, max_chars: int = 500, handoff=None,
                 hr: bool = False):
        if resolve is None:
            from demo.server import ask_word, followup_handoff, resolve_followup_question as resolve
            handoff, self.ask_word = handoff or followup_handoff, ask_word
        # PM 2026-11-25: as the DEMO /ask, a reply naming only a series with no family after FT-3a's ask-back is handed off
        self.handoff = handoff or (lambda question, state, engine: None)
        self.engine, self.resolve, self.max_chars = engine, resolve, max_chars
        self.model = model or engine.llm_model
        self.default_mode = "auto" if hr else "general"  # H1: only the flow entry (auto) hands off to a person
        _instrument(engine)

    def warmup(self) -> None:
        pass  # DemoEngine loads its models and index at construction

    def probe(self) -> dict:
        """Item 6 /readyz: the LLM endpoint answers /v1/models with the pinned model id (the web's status call waits 2 s)."""
        try:
            with urllib.request.urlopen(self.engine.llm_url.rstrip("/") + "/v1/models", timeout=1.0) as r:
                ids = {m.get("id") for m in json.loads(r.read()).get("data", [])}
            return {"llm_ok": self.model in ids}
        except Exception:  # noqa: BLE001
            return {"llm_ok": False}

    def run_request(self, req: dict) -> dict:
        decided = reply_language.ANSWER_IN.set(req.get("lang"))  # DEXRAG_LANG, by the web process
        try:
            read = turn.read(req, self.engine)  # two model calls at most, also when the engine is asked twice; never raises
            chat = turn.talk(req, read.note, read.question)
            look_again.DEADLINE.set(req.get("deadline"))
            for attempt in (1, 2):
                cap = {"ids": [], "dropped": []}
                _CAPTURE.set(cap)
                try:
                    h = read.reply or (None if read.question else self.handoff(req["question"].strip(), req.get("state"), self.engine))
                    if h is not None:
                        return {"reply": _noted(h, read.note), "question": h.get("question") or req["question"].strip(), "chunk_ids": [], "dropped_claims": 0}
                    q, state = (read.question, read.state) if read.question else (self.resolve(req["question"].strip(), req.get("state"), self.engine), req.get("state"))
                    if not read.question and len(q) > self.max_chars + (ASKED_FOR if (req.get("state") or {}).get("pending") else 0):
                        return {"status": "rejected_input", "error_class": "chars"}
                    m = req.get("mode") or self.default_mode  # the web always sends one; Flow-1: auto = no mode, the engine picks the flow
                    if "lang" in req:
                        q = asked.unmarked(q)
                    elif chat:
                        q = turn.in_reply_language(q, req)
                    reply = self.ask_word(q, req["question"].strip(), state, self.engine, self.engine.ask(q, None if m == "auto" else m, **({"chat": chat} if chat else {})))
                    d = reply.get("dropped")  # think replies carry their own list; general: counted around mvp4.answer
                    return {"reply": _noted(reply, turn.recorded(read.note, reply) if chat else read.note), "question": q, "chunk_ids": list(dict.fromkeys(cap["ids"])),
                            "dropped_claims": len(d) if isinstance(d, list) else sum(cap["dropped"]) if cap["dropped"] else None}
                except Exception as e:  # noqa: BLE001 — SystemExit / KeyboardInterrupt stay with the executor (item 7)
                    cls = t48_error_class(e)
                    if attempt == 1 and _connection_error(e):
                        if not _past(req):
                            continue
                        cls = "error_timeout"  # review fix 1: no retry once the web side's deadline has passed
                    # item 6: the traceback goes to the service log only, every line tagged with the request_id
                    rid = req.get("request_id")
                    sys.stderr.write("".join(f"[{rid}] {ln}\n" for ln in traceback.format_exc().splitlines()))
                    sys.stderr.flush()
                    return {"status": "error", "error_class": cls}
        finally:
            _CAPTURE.set(None)
            reply_language.ANSWER_IN.reset(decided)  # this thread runs the next request too


def _noted(reply: dict, note: dict | None) -> dict:
    """What turn.read did goes into the trace, which only the record keeps."""
    return reply if note is None else {**reply, "trace": {**(reply.get("trace") or {}), "turn": note}}


def _past(req: dict) -> bool:
    """The web side's deadline for this request (wall clock, set by deploy/app.py) has passed."""
    return req.get("deadline") is not None and time.time() > req["deadline"]


class Worker:
    """state: starting -> ready | refused (a SystemExit at start: guard, manifest, map) | error."""

    def __init__(self, level: str, factory, socket_path: Path, queue_depth: int = 8, mode: str = "search",
                 banner: str | None = None, prechecks=None, concurrency: int = 1):
        self.level, self.factory, self.socket_path = level, factory, socket_path
        self.q: queue.Queue = queue.Queue(maxsize=queue_depth)
        self.state, self.reason, self.warm, self.mode, self.banner = "starting", None, False, mode, banner
        self.prechecks = prechecks or []
        self.pipeline = self.detail = None
        self._stop = threading.Event()
        self.concurrency = concurrency
        self.served, self._served_lock = 0, threading.Lock()

    def start(self) -> None:
        try:
            for chk in self.prechecks:
                chk()
            self.pipeline = self.factory()
            self.mode = getattr(self.pipeline, "mode", self.mode)
            self.pipeline.warmup()
            self.warm, self.state = True, "ready"
        except KeyboardInterrupt:
            raise
        except SystemExit as e:
            from deploy.answer import guard_id
            self.state, self.reason = "refused", (guard_id(str(e)) if "Package-1" in str(e) else
                                                  "hr_registry" if str(e).startswith(HR_REFUSED) else "start_refused")
            self.detail = str(e)[:300]
        except BaseException as e:  # noqa: BLE001 (item 7)
            self.state, self.reason = "error", type(e).__name__

    # --- server ---
    def serve(self) -> None:
        p = self.socket_path
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists():
            p.unlink()
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        old = os.umask(0o177)
        try:
            self.sock.bind(str(p))
        finally:
            os.umask(old)
        os.chmod(p, 0o600)
        self.sock.listen(64)
        for _ in range(self.concurrency):
            threading.Thread(target=self._executor, daemon=True).start()
        while not self._stop.is_set():
            try:
                conn, _ = self.sock.accept()
            except OSError:
                break
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    def stop(self) -> None:
        self._stop.set()
        try:
            self.sock.shutdown(socket.SHUT_RDWR)  # wakes a blocked accept() (close alone does not, from another thread)
        except Exception:  # noqa: BLE001
            pass
        try:
            self.sock.close()
        except Exception:  # noqa: BLE001
            pass
        try:
            self.socket_path.unlink()
        except OSError:
            pass

    def status(self) -> dict:
        probe = getattr(self.pipeline, "probe", None)  # t48: the LLM endpoint check (item 6)
        return {"state": self.state, "reason": self.reason, "detail": self.detail, "warm": self.warm,
                "level": self.level, "mode": self.mode,
                "banner": self.banner, "queue": self.q.qsize(), "queue_depth": self.q.maxsize, "served": self.served,
                "manifest_ok": self.state == "ready"} | (probe() if probe else {})

    def _handle(self, conn: socket.socket) -> None:
        try:
            f = conn.makefile("rwb")
            req = json.loads(f.readline() or b"{}")
            if req.get("op") == "status":
                return self._reply(f, self.status())
            if req.get("op") != "ask":
                return self._reply(f, {"status": "error", "error_class": "BadRequest"})
            if self.state == "refused":
                return self._reply(f, {"status": "refused_guard", "error_class": self.reason})
            if self.state != "ready":
                return self._reply(f, {"status": "error", "error_class": f"WorkerNot{self.state.title()}"})
            job = {"req": req, "f": f, "t": time.perf_counter(), "done": threading.Event()}
            try:
                self.q.put_nowait(job)
            except queue.Full:
                return self._reply(f, {"status": "rejected_busy", "error_class": None})
            job["done"].wait()
        except Exception:  # noqa: BLE001 — a broken client connection never stops the worker
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def _reply(self, f, obj: dict) -> None:
        f.write(json.dumps(obj, ensure_ascii=False).encode() + b"\n")
        f.flush()

    def _executor(self) -> None:
        while True:
            job = self.q.get()
            wait_ms = round((time.perf_counter() - job["t"]) * 1000, 1)
            req = job["req"]
            t0 = time.perf_counter()
            try:
                run_request = getattr(self.pipeline, "run_request", None)  # t48 takes the whole request (mode, state)
                if _past(req):  # review fix 1: the web side already answered 504; never start an abandoned job
                    out = {"status": "error", "error_class": "error_timeout"}
                else:
                    out = run_request(req) if run_request else self.pipeline.run(req["question"], req["user_level"])
                out = {"status": "ok", "error_class": None} | out
            except KeyboardInterrupt:
                raise
            except SystemExit:
                out = {"status": "refused_guard", "error_class": "SystemExit"}
            except BaseException as e:  # noqa: BLE001 (item 7): no evidence text, class only
                out = {"status": "error", "error_class": type(e).__name__}
            out.setdefault("timing", {})
            out["timing"] |= {"queue_ms": wait_ms, "worker_ms": round((time.perf_counter() - t0) * 1000, 1)}
            with self._served_lock:
                self.served += 1
            try:
                self._reply(job["f"], out)
            except Exception:  # noqa: BLE001
                pass
            job["done"].set()
            self.q.task_done()


def ask(socket_path: Path, payload: dict, timeout: float = 180.0) -> dict:
    """Web-side client: one request, one response."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect(str(socket_path))
        s.sendall(json.dumps(payload, ensure_ascii=False).encode() + b"\n")
        buf = b""
        while not buf.endswith(b"\n"):
            b = s.recv(1 << 16)
            if not b:
                break
            buf += b
        return json.loads(buf)
    finally:
        s.close()


# --- production entry point --------------------------------------------------------------------------------------------
def gpu_ok() -> tuple[bool, list[str]]:
    """Item 26: no holder of the render node outside embed.RR_GPU_OK."""
    import fnmatch
    import embed
    other = [h for h in embed.gpu_holders() if not any(fnmatch.fnmatch(h, p) for p in embed.RR_GPU_OK)]
    return not other, other


def memory_ok(need_gb: float) -> tuple[bool, float]:
    """Item 26: available RAM >= measured need + 1 GB (the way check_memory_gb gates the reranker)."""
    import embed
    avail = embed.mem_available_gb()
    return avail >= need_gb + 1.0, avail


def load_release(cfg: Config, name: str = "current") -> dict:
    d = cfg.releases / name
    m = json.loads((d / "manifest.json").read_text("utf-8"))
    from deploy.config import sha256_obj
    if sha256_obj(m) != d.resolve().name and name == "current":
        raise SystemExit("release manifest does not match its release_id")
    return m | {"release_id": d.resolve().name, "dir": str(d.resolve())}


def build_factory(cfg: Config, rel: dict, level: str, live_rr: bool = True):
    """The real pipeline for a release: answer mode only when allowed (item 5), else search mode with a banner."""
    from deploy import answer, search, tiers
    amap_path = Path(rel["dir"]) / "access_levels.json"
    amap, amap_sha = tiers.load_access_map(amap_path)
    ok, why = answer.answer_allowed(rel)
    banner = None if ok or rel.get("mode") != "answer" else answer.FALLBACK_BANNER.format(reason=why)

    def factory():
        if sha256_file(amap_path) != rel["access_levels_sha256"]:
            raise SystemExit("access_levels.json differs from the release; build a new release (item 15)")
        store = search.TierStore(cfg.tiers / level, amap_sha)
        if store.manifest["tier_corpus_sha256"] != rel["tiers"][level]["tier_corpus_sha256"]:
            raise SystemExit(f"tier {level} store is not the one in the release")
        clf = tiers.Classifier(store.classify)
        if ok:
            answer.run_guards(rel)  # SystemExit -> refused_guard (30(d))
            raise SystemExit("answer mode needs the Generation-1 live backend, which does not exist yet (R12)")
        return SearchPipeline(store, search.TierSearch(store, live_rr=live_rr), clf, amap)
    return factory, banner


def build_t48_factory(rel: dict):
    """Prod-1 item 2: the t48 pipeline. None of the search path's gates apply (tier stores, token caps, retrieve parity,
    the Generation-1 answer-mode refusal); they are skipped here, not deleted."""
    conf = t48_conf(rel)
    # `concurrency` executors share the engine: its lock covers retrieval and rerank, vLLM batches the LLM calls. A think
    # request (not on a hand-off release) still holds that lock through its own LLM calls (reason.ask_live).

    def factory():
        from deploy import release
        release.t48_start_check(rel)  # item 8: commit and pinned files; SystemExit -> state "refused"
        apply_env(conf["env"])  # items 1, 8: before the engine's modules import (retrieve picks its index then)
        if hr_on(conf):
            import hr
            try:
                hr.load()
            except Exception as e:  # noqa: BLE001 — unreadable or not this corpus's: no service without the hand-off
                raise SystemExit(f"{HR_REFUSED}: {e}") from e
        from demo.server import DemoEngine
        # item 8: the pinned ids, not DEMO_LLM_MODEL / DEMO_MODEL_NAME from the host environment
        engine = DemoEngine(device=conf["device"], llm_model=conf["llm_model"], model_name=conf["model_name"])
        return T48Pipeline(engine, conf["llm_model"], max_chars=conf["max_chars"], hr=hr_on(conf))
    return factory


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--level", default="L3")
    ap.add_argument("--release", default="current")
    ap.add_argument("--no-gates", action="store_true", help="test only: skip the window / iGPU / memory start gates")
    a = ap.parse_args()
    cfg = Config.from_env()
    cfg.ensure()
    forbid_prompt()
    rel = load_release(cfg, a.release)
    if a.level not in rel["config"]["enabled_levels"]:
        raise SystemExit(f"level {a.level} is not enabled in this release (v1: L3 only)")
    t48 = rel.get("backend", "search") == "t48"
    if not a.no_gates and not t48:  # t48: no window, iGPU or memory gate; it runs whenever the host is up (item 2)
        from deploy.config import utcnow
        if not cfg.in_window(utcnow()):
            raise SystemExit("outside the service window; not starting")
        g, other = gpu_ok()
        if not g:
            raise SystemExit(f"iGPU held by {other}; not starting (item 26)")
        m, avail = memory_ok(rel["config"]["worker_need_gb"])
        if not m:
            raise SystemExit(f"{avail:.1f} GB available < {rel['config']['worker_need_gb']} + 1 GB; not starting (item 26)")
        cur = os.nice(0)
        if cur < 10:
            os.nice(10 - cur)  # item 26: nice 10 (systemd Nice=10 already sets it)
    if t48:
        conf = t48_conf(rel)
        factory, banner, depth, concurrency = build_t48_factory(rel), None, conf["queue_depth"], conf["concurrency"]
    else:
        factory, banner = build_factory(cfg, rel, a.level)
        depth, concurrency = rel["config"]["queue_depth"], 1
    w = Worker(a.level, factory, cfg.socket(a.level), depth, rel.get("mode", "search"), banner,
               concurrency=concurrency)
    if t48:  # item 9: `systemctl stop` (SIGTERM) stops accepting, lets the queued and running jobs finish, then exits;
        # the unit's TimeoutStopSec (300 s) is above the think budget
        import signal
        signal.signal(signal.SIGTERM, lambda *_: w.stop())
    w.start()
    print(json.dumps(w.status()), flush=True)
    w.serve()
    if t48:
        w.q.join()
    return 0


if __name__ == "__main__":
    sys.exit(main())
