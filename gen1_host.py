"""Generation-1 host workflow (MILESTONES Generation-1 items 10, 11, 16-18, 22, 24, 25). Prompts, checks and scoring live in
generate.py / answer_check.py / replies.py / g1a.py / gen1.py (local); this file runs them on the host and packs the jobs.

Host (.venv-llm; torch / vLLM / llama.cpp imported inside host functions only):
  python gen1_host.py generate --file F --build B [--deadline D]   generation requests -> gpu_job/gen1_out/<F stem>/<B>.jsonl
  python gen1_host.py requests --file F --build B [--deadline D]   plain chat requests (ID / ANS / agreement) -> same layout
  python gen1_host.py records --set S --build B [--deadline D]     live T48 path (live_backend) over a question file ->
                                                                   records.jsonl (p3 sealed: v7a / v7b / v8; p5 parity: dev)
  python gen1_host.py live-check [--deadline D]                    item 22: the 100 latency dev ids live -> gpu_job/out/gen1_live_check.jsonl
  python gen1_host.py latency --config C [--proxy d|cpu] [--ans-policy production|scoring] [--gate2]
  python gen1_host.py may-start <phase> <deadline>                 deadline guard: exit 1 if the phase estimate passes the deadline
  python gen1_host.py status-set <phase> <state>                   counts-only status file gpu_job/out/gen1_status.json
Local:
  python3 gen1_host.py pack <session>                              job tarball for one session (runs pack-check, refuses on problems)
  python3 gen1_host.py estimate <session>                          item 24/25: requests, token bound, hours per phase, download size
  python3 gen1_host.py show-status <file|->                        validate and print a status file (counts only)
  python3 gen1_host.py cleanup-proof <file>                        parse the session-end cleanup proof
  python3 gen1_host.py agreement <ref.jsonl> <other.jsonl>         item 11: identical claims JSON on >= 28 / 30
Never prints question text, decisions, verdicts or scores for sealed sets: sealed phases report completion counts only.
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import re
import statistics
import sys
import tarfile
import time
from pathlib import Path

NO_TELEMETRY = {"VLLM_NO_USAGE_STATS": "1", "DO_NOT_TRACK": "1", "HF_HUB_DISABLE_TELEMETRY": "1"}
os.environ.update(NO_TELEMETRY)

ROOT = Path(__file__).resolve().parent
JOB = ROOT / "gpu_job"
OUT = JOB / "out"
DONE = JOB / "done"
GEN_OUT = JOB / "gen1_out"
STATUS = OUT / "gen1_status.json"
ESTIMATES = JOB / "gen1_estimates.json"
DEV_QUESTIONS = JOB / "gen1_dev_questions.json"  # {id: question}, dev texts only (live check, latency, p5 parity)
LIVE_CHECK = OUT / "gen1_live_check.jsonl"
DEFAULT_DEADLINE = "21:30"  # item 24: the 22:00 auto-shutdown
SEED, MAX_LEN = 0, 16384
import gen1_sets as _GS  # noqa: E402  Benchmark-10 item 1: the sealed store keys come from gen1_sets.SEALED_STORES only
SEALED_KEYS = tuple(_GS.SEALED_STORES)
SEALED_SET = {k: s["set"] for k, s in _GS.SEALED_STORES.items()}
_KEYS_RE = "|".join(re.escape(k) for k in SEALED_KEYS)

# --- builds and configurations (item 10) -------------------------------------------------------------------------------------
# Only gemma-fp8 and qwen36-27b-fp8 are pinned (checked 2026-10-28 for LLM-1, llm1_host.MODELS). Every other repo, revision,
# file and size is "unverified" and None until claude_2 checks the official page before freeze part 1 (item 10, LLM-1 item 9);
# a build with repo None refuses to load. The llama.cpp commit is pinned the same way (item 11).
# item 11: pinned llama.cpp build (CUDA). ggml-org/llama.cpp release v0.8.0 (published 2026-10-28T12:47Z), tag commit read
# from the GitHub API on 2026-10-29. Gemma 4 support in this release is not verified locally (p0 builds it; unverified).
LLAMA_CPP_COMMIT = "8642541b255bfb5dc39cd351a178be09013a55d6"
BUILDS = {
    "gemma-fp8": {"engine": "vllm", "llm1_model": "gemma4-26b-moe", "verified": True},
    "small-fp8": {"engine": "vllm", "repo": None, "revision": None, "verified": False, "gb": None,
                  "note": "one Qwen3 4B / 8B or Gemma 4 small model, chosen before freeze part 1 (licence, zh + en, memory table)"},
    "gemma-w4a16": {"engine": "vllm", "repo": None, "revision": None, "verified": False, "gb": None,
                    "note": "official / RedHatAI W4A16 quant of google/gemma-4-26B-A4B-it if one exists (unverified)"},
    "gemma-gguf-q4km": {"engine": "llamacpp", "repo": None, "file": None, "revision": None, "verified": False, "gb": None},
    "small-gguf-q4km": {"engine": "llamacpp", "repo": None, "file": None, "revision": None, "verified": False, "gb": None},
    "gemma-gguf-qat-q4_0": {"engine": "llamacpp", "repo": "google/gemma-4-26B-A4B-it-qat-q4_0-gguf", "file": "gemma-4-26B_q4_0-it.gguf",
                            "revision": "d1c082be9cf3c8a514acf63b8761f4b41935842e", "verified": True, "gb": 14.44,
                            "sha256": "3eca3b8f6d7baf218a7dd6bba5fb59a56ee25fe2d567b6f5f589b4f697eca51d"},
    "qwen36-27b-fp8": {"engine": "vllm", "llm1_model": "qwen3.6-27b", "verified": True},
}
CONFIGS = {  # id_ans: the LLM-ID / LLM-ANS build; gen: the generator build; device of the T48 models
    "REF": {"id_ans": "gemma-fp8", "gen": "gemma-fp8", "hardware": "g6e.2xlarge (1x L40S 48 GB)", "device": "cuda", "pickable": True, "e2e": False},
    "REF-S": {"id_ans": "gemma-fp8", "gen": "small-fp8", "hardware": "g6e.2xlarge", "device": "cuda", "pickable": True, "e2e": False},
    "D": {"id_ans": "gemma-fp8", "gen": "gemma-fp8", "hardware": "cheapest L40S type (e.g. g6e.xlarge, unverified)", "device": "cuda",
          "pickable": True, "e2e": False, "proxy": "d"},
    "C": {"id_ans": "gemma-w4a16", "gen": "gemma-w4a16", "hardware": "1x L4 24 GB (g6 class)", "device": "cuda", "pickable": True, "e2e": True},
    "C-GGUF": {"id_ans": "gemma-gguf-qat-q4_0", "gen": "gemma-gguf-qat-q4_0", "hardware": "1x L4 24 GB (g6 class); T48 on CPU",
               "device": "cpu", "pickable": True, "e2e": True, "latency_label": "T48 on CPU"},
    "B": {"id_ans": "gemma-gguf-q4km", "gen": "gemma-gguf-q4km", "hardware": "CPU-only", "device": "cpu", "pickable": True, "e2e": True, "proxy": "cpu"},
    "A": {"id_ans": "gemma-gguf-q4km", "gen": "small-gguf-q4km", "hardware": "CPU-only", "device": "cpu", "pickable": True, "e2e": True, "proxy": "cpu"},
    "CEIL": {"id_ans": None, "gen": "qwen36-27b-fp8", "hardware": "REF host, requests mode only", "device": "cuda", "pickable": False, "e2e": False},
}
PROXY = {  # item 18: labelled proxies on the REF host; applied by gpu_gen1.sh (taskset / systemd-run scope / CUDA_VISIBLE_DEVICES)
    "d": {"label": "D-proxy (REF host, taskset 4 vCPU, cgroup MemoryMax 32 GiB; same GPU)", "vcpus": 4, "mem_gib": 32, "gpu": True},
    "cpu": {"label": "CPU-proxy (REF host, CUDA_VISIBLE_DEVICES='', vCPU and RAM of the candidate CPU type)", "vcpus": None,
            "mem_gib": None, "gpu": False},
}
EARLY_STOP = {"first_n": 30, "median_s": 15.0}  # item 18: CPU early stop
D1_P95_S = 15.0

# --- sessions and phases (items 24, 25) -----------------------------------------------------------------------------------------
PHASES = {
    "p0": "model-cache and leftover cleanup; venvs; pinned llama.cpp build; torch-only tests",
    "p1": "TMAX report row (rerank of the TMAX pairs; the ans-tmax requests after the local merge)",
    "p2": "live check (item 22)",
    "p3": "sealed retrieval + FP8 ID / ANS: G -> v7a, hf8 -> v7b, F -> v7c, I -> v8 (Benchmark-10; completion counts only)",
    "p4": "dev generation for the builds of this session (G0, rows-context, G1a); cpu / l4: the 30-request agreement",
    "p5": "re-quantisation parity (E2E builds: live ID / ANS over the 547 dev questions)",
    "p6": "latency for the configurations measurable here",
    "p7a": "sealed: E2E builds' own ID / ANS on the sealed sets (refused without Gen1 part 2)",
    "p7b": "sealed: generation for every eligible configuration on its sealed packages (refused without Gen1 part 2)",
}
# groups: phases run in one host start; between groups gen1_session.sh downloads, runs the local hook and uploads again
SESSIONS = {
    "boot1": {"groups": [["p0", "p1"], ["p1b", "p2", "p3", "p4", "p6"]], "hook": "tmax", "configs": ["REF"], "builds": ["gemma-fp8"]},
    "dev2": {"groups": [["p0", "p4", "p5", "p6"]], "configs": ["REF-S", "D", "B", "A"],
             "builds": ["small-fp8", "gemma-w4a16", "gemma-gguf-q4km", "small-gguf-q4km", "gemma-gguf-qat-q4_0", "qwen36-27b-fp8"]},
    "dev3": {"groups": [["p0", "p4", "p5", "p6"]], "configs": [], "builds": list(BUILDS)},
    "cpu": {"groups": [["p0", "p4", "p6"]], "configs": ["B", "A"], "builds": ["gemma-gguf-q4km", "small-gguf-q4km"]},
    "l4": {"groups": [["p0", "p4", "p6"]], "configs": ["C", "C-GGUF"], "builds": ["gemma-w4a16", "gemma-gguf-qat-q4_0"]},
    "sealed": {"groups": [["p0", "p7a"], ["p7b"]], "hook": "p7b", "configs": [], "builds": []},
}
PHASES["p1b"] = "TMAX report row: ans-tmax requests (after the local merge)"
ESTIMATE_H = {  # claude_2's planning estimates (item 25), replaced by measurement; the guard reads gpu_job/gen1_estimates.json
    "boot1": {"p0": 0.4, "p1": 0.2, "p1b": 0.1, "p2": 0.25, "p3": 0.6, "p4": 1.0, "p6": 0.5},
    "dev2": {"p0": 0.3, "p4": 2.0, "p5": 0.8, "p6": 0.9},
    "dev3": {"p0": 0.3, "p4": 2.0, "p5": 0.4, "p6": 0.3},
    "cpu": {"p0": 0.3, "p4": 0.5, "p6": 1.2},
    "l4": {"p0": 0.3, "p4": 0.2, "p6": 0.5},
    "sealed": {"p0": 0.3, "p7a": 0.8, "p7b": 1.5},
}


# --- deadline guard, markers, status (item 24) ----------------------------------------------------------------------------------
def deadline_ts(deadline: str, now: float | None = None) -> float:
    """ISO with zone (2026-10-29T21:30+08:00) or HH:MM local today."""
    if re.fullmatch(r"\d{1,2}:\d{2}", deadline):
        d = datetime.datetime.fromtimestamp(now or time.time())
        h, m = map(int, deadline.split(":"))
        return d.replace(hour=h, minute=m, second=0, microsecond=0).timestamp()
    return datetime.datetime.fromisoformat(deadline).timestamp()


def may_start(phase: str, estimate_h: float, deadline: str, now: float | None = None) -> tuple[bool, str]:
    """A phase does not start if its estimate passes the deadline (item 24)."""
    now = time.time() if now is None else now
    end = deadline_ts(deadline, now)
    if now + estimate_h * 3600 > end:
        return False, f"{phase}: not started (estimate {estimate_h} h passes the deadline)"
    return True, f"{phase}: may start"


def is_done(phase: str, done: Path = DONE) -> bool:
    return (done / phase).exists()


def mark_done(phase: str, done: Path = DONE) -> None:
    done.mkdir(parents=True, exist_ok=True)
    (done / phase).write_text(datetime.datetime.now().isoformat(timespec="seconds") + "\n", "utf-8")


def phases_to_run(phases: list[str], done: Path = DONE) -> list[str]:
    """A rerun skips the done phases (resume)."""
    return [p for p in phases if not is_done(p, done)]


STATUS_KEYS = {"session", "phase", "phases", "counts", "failures", "updated"}
FORBIDDEN_STATUS = re.compile(r"decision|verdict|score|final|answer|abstain|clarify|\bpass\b|label|correct|question", re.I)


def status_problems(obj) -> list[str]:
    """Item 24 / 27: the status file holds completion counts only. Allowed: session, phase, phases {phase: state string},
    counts {name: {done, expected}}, failures {phase: int}, updated. Any decision / verdict / score field is refused."""
    bad = []
    if not isinstance(obj, dict):
        return ["not an object"]
    bad += [f"key {k}" for k in obj if k not in STATUS_KEYS]
    for k, v in (obj.get("phases") or {}).items():
        if not isinstance(v, str) or FORBIDDEN_STATUS.search(k) or len(v) > 120 or FORBIDDEN_STATUS.search(v):
            bad.append(f"phases.{k}")
    for k, v in (obj.get("counts") or {}).items():
        if FORBIDDEN_STATUS.search(k) or not isinstance(v, dict) or set(v) - {"done", "expected"} or \
                not all(isinstance(x, int) for x in v.values()):
            bad.append(f"counts.{k}")
    for k, v in (obj.get("failures") or {}).items():
        if not isinstance(v, int):
            bad.append(f"failures.{k}")
    return bad


def write_status(session: str, phase: str, state: str, counts: dict | None = None, failures: dict | None = None,
                 path: Path = STATUS) -> dict:
    old = json.loads(path.read_text("utf-8")) if path.exists() else {}
    obj = {"session": session, "phase": phase, "phases": (old.get("phases") or {}) | {phase: state},
           "counts": (old.get("counts") or {}) | (counts or {}), "failures": (old.get("failures") or {}) | (failures or {}),
           "updated": datetime.datetime.now().isoformat(timespec="seconds")}
    bad = status_problems(obj)
    if bad:
        raise SystemExit(f"status refused (counts only): {bad}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, sort_keys=True) + "\n", "utf-8")
    return obj


# --- resumable output -------------------------------------------------------------------------------------------------------------
def done_keys(path: Path) -> set[str]:
    """Keys already written; a half-written last line after a stop is dropped (llm1_host.done_keys)."""
    import llm1_host
    return llm1_host.done_keys(path)


def append(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


# --- engines (host) ---------------------------------------------------------------------------------------------------------------
def build_spec(build: str) -> dict:
    """Repo facts of a build; gemma-fp8 / qwen36-27b-fp8 from llm1_host.MODELS (pinned for LLM-1). None repo -> refuse."""
    b = dict(BUILDS[build])
    if "llm1_model" in b:
        import llm1_host
        m = llm1_host.MODELS[b["llm1_model"]]
        b |= {"repo": m["repo"], "revision": m["revision"], "gb": m["gb"], "template": m["template"], "engine_args": m["engine"]}
    if not b.get("repo"):
        raise SystemExit(f"{build}: repo not verified yet (item 10: checked on the official page before freeze part 1); not loaded")
    return b


class VllmEngine:
    """vLLM offline engine in this process: temperature 0, fixed seed, batch 1, thinking off in the chat template,
    JSON-schema constrained when a schema is given (claims, ID, ANS, G1a), plain text otherwise (render)."""
    thread_safe = False

    def __init__(self, build: str, util: float, max_len: int = MAX_LEN):
        os.environ["VLLM_ENABLE_V1_MULTIPROCESSING"] = "0"
        from vllm import LLM
        b = build_spec(build)
        self.build, self.template = build, b.get("template", {"enable_thinking": False})
        self.llm = LLM(model=b["repo"], revision=b["revision"], tokenizer_revision=b["revision"], seed=SEED,
                       gpu_memory_utilization=util, max_model_len=max_len, max_num_seqs=1, generation_config="vllm",
                       enable_prefix_caching=True, **b.get("engine_args", {}))

    def chat(self, messages: list[dict], schema: dict | None, max_tokens: int) -> tuple[str, int, int]:
        from vllm import SamplingParams
        from vllm.sampling_params import StructuredOutputsParams
        sp = SamplingParams(temperature=0.0, seed=SEED, max_tokens=max_tokens,
                            structured_outputs=StructuredOutputsParams(json=schema) if schema else None)
        o = self.llm.chat([messages], sampling_params=[sp], use_tqdm=False, chat_template_kwargs=self.template)[0]
        return o.outputs[0].text, len(o.prompt_token_ids), len(o.outputs[0].token_ids)


class LlamaCppEngine:
    """llama.cpp server (pinned build, started by gpu_gen1.sh) over its OpenAI-compatible endpoint: temperature 0, seed 0,
    json_schema response format when a schema is given, thinking off via chat_template_kwargs."""
    thread_safe = True

    def __init__(self, build: str, url: str = "http://127.0.0.1:8088"):
        if LLAMA_CPP_COMMIT is None:
            raise SystemExit("llama.cpp commit not pinned (LLAMA_CPP_COMMIT): GGUF builds are not run")
        build_spec(build)
        self.build, self.url = build, url

    def chat(self, messages: list[dict], schema: dict | None, max_tokens: int) -> tuple[str, int, int]:
        import urllib.request
        body = {"messages": messages, "temperature": 0.0, "seed": SEED, "max_tokens": max_tokens,
                "chat_template_kwargs": {"enable_thinking": False}}
        if schema:
            body["response_format"] = {"type": "json_schema", "json_schema": {"name": "out", "schema": schema, "strict": True}}
        req = urllib.request.Request(self.url + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=600) as f:
            o = json.loads(f.read())
        u = o.get("usage") or {}
        return o["choices"][0]["message"]["content"], u.get("prompt_tokens", 0), u.get("completion_tokens", 0)


def engine_for(build: str, util: float = 0.77):
    return VllmEngine(build, util) if BUILDS[build]["engine"] == "vllm" else LlamaCppEngine(build)


def caller(engine, timings: dict | None = None):
    """generate.run's call(step, messages, schema, max_tokens) over an engine; per-step seconds added to `timings`."""
    def call(step: str, messages: list[dict], schema, max_tokens: int) -> dict:
        s = time.perf_counter()
        try:
            text, tin, tout = engine.chat(messages, schema, max_tokens)
        except ValueError as e:  # vLLM: prompt longer than max_model_len -> a recorded error, never a silent truncation (item 1)
            if "longer than" in str(e) or "context" in str(e).lower():
                import generate
                raise generate.ContextOverflow(step) from None
            raise
        dt = time.perf_counter() - s
        if timings is not None:
            timings[step] = timings.get(step, 0.0) + dt
        return {"text": text, "tokens_in": tin, "tokens_out": tout, "seconds": round(dt, 4)}
    return call


# --- generation and requests (items 4-7, 10, 11) ----------------------------------------------------------------------------------
def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text("utf-8").splitlines() if x.strip()]


def run_generation(reqs: list[dict], call, out: Path, end: float = math.inf, lookup_index=None, gen=None) -> dict:
    """Every request not yet in `out`, in file order: generate.run(package, call, setting, render). Under G1a, run() makes
    the authorisation record itself (step "g1a") with the same model. Resumable by key; stops cleanly at `end`."""
    gen = gen or __import__("generate")
    have = done_keys(out)
    todo = [x for x in reqs if x["key"] not in have]
    n = 0
    for x in todo:
        if time.time() > end:
            break
        s = time.perf_counter()
        res = gen.run(x["package"], call, setting=x["setting"], render=x["render"], lookup_index=lookup_index)
        append(out, {"key": x["key"], "build": x["build"], "qid": x["qid"], **res, "seconds_total": round(time.perf_counter() - s, 4)})
        n += 1
    left = len(todo) - n
    return {"requests": len(reqs), "stored_before": len(reqs) - len(todo), "run": n, "left": left,
            "status": "run" if not left else "not run: stopped (deadline)"}


def run_plain(reqs: list[dict], call, out: Path, end: float = math.inf) -> dict:
    """Plain chat requests {"key", "messages", "schema", "max_tokens"} (ID / ANS parity, agreement re-runs)."""
    have = done_keys(out)
    todo = [x for x in reqs if x["key"] not in have]
    n = 0
    for x in todo:
        if time.time() > end:
            break
        o = call("request", x["messages"], x.get("schema"), x["max_tokens"])
        append(out, {"key": x["key"], **o})
        n += 1
    return {"requests": len(reqs), "run": n, "left": len(todo) - n, "status": "run" if len(todo) == n else "not run: stopped (deadline)"}


def agreement(ref: list[dict], other: list[dict], need: int = 28, n: int = 30) -> dict:
    """Item 11: identical JSON of the claims step (first claims call; canonical JSON) on >= 28 / 30 fixed dev requests, else
    the build is report-only. Rows are generation output lines keyed by key."""
    def claims(row):
        c = next((x for x in row.get("calls", []) if x["step"] == "claims1"), None)
        if c is None:
            return None
        try:
            return json.dumps(json.loads(c["text"]), sort_keys=True, ensure_ascii=False)
        except ValueError:
            return c["text"]
    a, b = {x["key"]: claims(x) for x in ref}, {x["key"]: claims(x) for x in other}
    keys = sorted(set(a) & set(b))
    same = [k for k in keys if a[k] == b[k]]
    return {"n": len(keys), "expected_n": n, "identical": len(same), "need": need,
            "pickable": len(keys) == n and len(same) >= need, "different_keys": sorted(set(keys) - set(same)),
            "label": "pickable" if len(keys) == n and len(same) >= need else "report-only (item 11)"}


def agreement_ids(ids: list[str], n: int = 30, seed: int = 0) -> list[str]:
    import random
    return sorted(random.Random(seed).sample(sorted(ids), min(n, len(ids))))


# --- live records (p3 sealed, p5 parity, p7a) ---------------------------------------------------------------------------------------
def record_of(qid: str, question: str, backend) -> dict:
    """One question through package.build on the live backend (scoring ANS policy: every question with hits); only the raw
    parts sealed_replay needs are kept (no decision, no package)."""
    import package as P
    backend.last = {}
    P.build(question, backend)
    hits = backend._hits
    a, i = backend.last.get("ans"), backend.last.get("id")
    return {"id": qid, "route": backend._route, "id_output": i, "top6": hits, "last_route": backend._last_route,
            "last_top": backend._last_top, "lane_ranks": backend._ranks, "ans_output": a,
            "ans_messages_sha256": a["messages_sha256"] if a else None}


class Recording:
    """Wraps a LiveBackend so record_of() can read what build() was served (route, hits, last_route, last_top, ranks)."""

    def __init__(self, be):
        self.be = be

    def __getattr__(self, k):
        return getattr(self.be, k)

    @property
    def last(self):
        return self.be.last

    @last.setter
    def last(self, v):
        self.be.last = v

    def route(self, q):
        self._route = self.be.route(q)
        return self._route

    def top6(self, q, products):
        hits, lr, lt = self.be.top6(q, products)
        self._hits = [{"chunk_id": c["chunk_id"], "score": s, "base_rank": c.get("base_rank"), "rrf_score": c.get("rrf_score"),
                       "ce_score": c.get("ce_score")} for s, c in hits[:6]]
        self._last_route, self._last_top = lr, lt
        return hits, lr, lt

    def lane_ranks(self):
        self._ranks = self.be.lane_ranks()
        return self._ranks


def run_records(questions: dict[str, str], backend, out: Path, end: float = math.inf) -> dict:
    """Resumable records over {id: question}; counts only."""
    have = done_keys(out) if out.exists() else set()
    rb = Recording(backend)
    todo = [i for i in sorted(questions) if i not in have]
    n = fail = 0
    for i in todo:
        if time.time() > end:
            break
        try:
            row = record_of(i, questions[i], rb)
        except Exception:  # counted, never printed (sealed text may be in the message)
            fail += 1
            continue
        row["key"] = i
        append(out, row)
        n += 1
    return {"done": len(have) + n, "expected": len(questions), "failures": fail}


# --- latency (item 18) ----------------------------------------------------------------------------------------------------------
def pct(v: list[float], p: float):
    if not v:
        return None
    s = sorted(v)
    return round(s[max(0, math.ceil(p / 100 * len(s)) - 1)], 4)


def early_stop(totals: list[float], cpu: bool) -> bool:
    """Item 18: on CPU, stop if the median of the first 30 questions exceeds 15 s."""
    return cpu and len(totals) >= EARLY_STOP["first_n"] and statistics.median(totals[:EARLY_STOP["first_n"]]) > EARLY_STOP["median_s"]


def proxy_facts(proxy: str | None) -> dict:
    """What the process actually got (affinity, cgroup memory cap, visible GPUs), beside the proxy label."""
    cap = None
    for p in ("/sys/fs/cgroup/memory.max",):
        try:
            v = Path(p).read_text().strip()
            cap = None if v == "max" else round(int(v) / 1024 ** 3, 2)
        except OSError:
            pass
    return {"label": PROXY[proxy]["label"] if proxy else "measured on its own hardware", "proxy": bool(proxy),
            "vcpus": len(os.sched_getaffinity(0)), "cgroup_mem_gib": cap, "cuda_visible_devices": os.environ.get("CUDA_VISIBLE_DEVICES")}


GEN_STEPS = ("claims1", "check", "claims2", "render", "g1a")


def latency_rows(questions: list[tuple[str, str]], one, cpu: bool) -> tuple[list[dict], str | None]:
    rows = []
    for qid, q in questions:
        rows.append(one(qid, q))
        if early_stop([x["t"]["total"] for x in rows], cpu):
            return rows, "p95 > 15 s (early stop)"
    return rows, None


def latency_summary(rows: list[dict], steps) -> dict:
    return {s: {"p50": pct(x, 50), "p95": pct(x, 95), "n": len(x)} for s in steps if (x := [r["t"][s] for r in rows if s in r["t"]])}


def latency(config: str, proxy: str | None, ans_policy: str, gate2: bool, ids_file: Path = JOB / "gen1_lat_ids.json",
            setting: str = "G0") -> dict:
    """Item 18 on the host: one process holding the T48 models, LLM-ID / LLM-ANS and the generator; warm-up 10, then the 100
    LLM-1 latency ids, live end to end (live_backend + generate.run, render template). Concurrency 1 is the main figure;
    concurrency 4 only for a thread-safe engine (llama.cpp server), otherwise "not measured: offline engine is serial"."""
    import generate
    import live_backend as LB
    c = CONFIGS[config]
    if not c["pickable"] and c["id_ans"] is None:
        raise SystemExit(f"{config}: requests mode only, no latency (item 10)")
    ids = json.loads(ids_file.read_text("utf-8"))
    dev = json.loads(DEV_QUESTIONS.read_text("utf-8"))
    t0 = time.time()
    eng_ia = engine_for(c["id_ans"], 0.45 if c["gen"] != c["id_ans"] else 0.77)
    eng_g = eng_ia if c["gen"] == c["id_ans"] else engine_for(c["gen"], 0.25)
    path = LB.host_path(c["device"] if not proxy or PROXY[proxy]["gpu"] else "cpu")
    be = LB.LiveBackend(path, eng_ia, ans_policy=ans_policy)
    load_s = round(time.time() - t0, 1)

    def one(qid: str, q: str) -> dict:
        s0 = time.perf_counter()
        pkg, rec = LB.build_live(q, be, gate2=gate2, lookup=setting != "G0")
        t = dict(rec["t"])
        gt: dict = {}
        if pkg["answer_view"]["decision"]["final"] == "PASS":
            s = time.perf_counter()
            res = generate.run(pkg, caller(eng_g, gt), setting=setting, render="template")
            gen_total = time.perf_counter() - s
            t["check"] = round(gen_total - sum(gt.values()), 4)
            t |= {k: round(v, 4) for k, v in gt.items()}
            t["generate_total"] = round(gen_total, 4)
            kind = res["reply_type"]
        else:
            kind = "non_pass"
        t["total"] = round(time.perf_counter() - s0, 4)
        return {"id": qid, "llm_id": rec["id_output"] is not None, "reply": kind, "t": t}

    for i in ids["warmup"]:
        one(i, dev[i])
    rows, stop = latency_rows([(i, dev[i]) for i in ids["measure"]], one, cpu=c["device"] == "cpu" or proxy == "cpu")
    steps = ("llm_id", "encode", "bm25", "dense", "colbert_lane", "rrf_rerank", "llm_ans", *GEN_STEPS, "total")
    over = latency_summary(rows, ("total",)).get("total")
    res = {"config": config, "hardware": c["hardware"], "labels": [c["latency_label"]] if c.get("latency_label") else [],
           "proxy": proxy_facts(proxy), "ans_policy": ans_policy, "gate2": gate2,
           "setting": setting, "builds": {"id_ans": c["id_ans"], "gen": c["gen"]}, "load_s": load_s, "warmup": len(ids["warmup"]),
           "n": len(rows), "concurrency_1": {"overall": over, "steps": latency_summary(rows, steps)},
           "concurrency_4": "not measured: offline engine is serial" if not eng_g.thread_safe else "see concurrency_4_rows",
           "early_stop": stop, "p95_le_15s": None if stop else (over["p95"] <= D1_P95_S if over else None),
           "rows": rows}
    if stop:
        res["result"] = stop
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"gen1_lat_{config}_{ans_policy}{'_gate2' if gate2 else ''}.json"
    out.write_text(json.dumps(res, indent=1) + "\n", "utf-8")
    print("gen1 latency", config, json.dumps({"overall": over, "early_stop": stop, "proxy": res["proxy"]["label"]}), flush=True)
    return res


# --- pack-check (item 24) ---------------------------------------------------------------------------------------------------------
DENY_NAME = re.compile(r"holdout|dexmart-rag-sealed|gpu-sealed")
QFILE_SEALED = re.compile(r"gpu_job/gen1_(p3|p7)_(" + _KEYS_RE + r")(_[a-z0-9_-]+)?\.(json|jsonl)$")


def _texts_of(name: str, data: bytes) -> list[str]:
    """Question texts a job file carries: {id: text} maps, generation requests (package question), lat files."""
    txt = data.decode("utf-8")
    if name.endswith(".jsonl"):
        out = []
        for x in txt.splitlines():
            if x.strip():
                o = json.loads(x)
                q = ((o.get("package") or {}).get("answer_view") or {}).get("question")
                out += [q] if q else []
                out += [m["content"] for m in o.get("messages", []) if m.get("role") == "user"] if "messages" in o and not q else []
        return out
    o = json.loads(txt)
    return list(o.values()) if isinstance(o, dict) and all(isinstance(v, str) for v in o.values()) else []


def pack_check(names: list[str], files: dict[str, bytes], dev: set[str], sealed: dict[str, set[str]], deny: set[str],
               allowed_sealed: set[str]) -> list[str]:
    """Problems of a Generation-1 job (empty = ok). names: tarball listing; files: gpu_job/gen1_* job files; dev: dev
    question texts; sealed: key -> texts of each sealed set; deny: holdout_v3 / v4 / v6 texts (never anywhere);
    allowed_sealed: the sealed keys whose freezes allow them in this session's phases (p3: Gate-2 freeze for v7a + the
    Benchmark-9 brief / plan commit; p7: Gen1 part 2). Dev request files may hold dev texts only; a sealed file
    (gen1_p3_<key> / gen1_p7_<key>) only texts of its own set, only when allowed. Positions and names only, never text."""
    bad = [f"file {n}" for n in names if DENY_NAME.search(n)]
    for n, b in files.items():
        txt = b.decode("utf-8")
        if any(q in txt for q in deny):
            bad.append(f"{n}: a holdout_v3 / v4 / v6 question")
        m = QFILE_SEALED.search(n)
        texts = _texts_of(n, b)
        if m:
            key = m.group(2)
            if key not in allowed_sealed:
                bad.append(f"{n}: sealed {key} texts not allowed in this session (freeze)")
            elif any(t not in sealed.get(key, set()) for t in texts):
                bad.append(f"{n}: a text that is not a {key} question")
            continue
        for k, s in sealed.items():
            if any(t in s for t in texts) or any(q in txt for q in s if len(q) > 12):
                bad.append(f"{n}: a sealed {k} question in a non-sealed file")
                break
        if n.endswith("_requests.jsonl") or n.startswith("gpu_job/gen1_gen_") or n.endswith("gen1_dev_questions.json"):
            if any(t not in dev for t in texts):
                bad.append(f"{n}: a text that is not a dev question")
    return bad


def p3_allowed(root: Path = ROOT) -> tuple[bool, list[str]]:
    """Item 24 p3: refused without the Gate-2 freeze and the Benchmark-10 H1 / H2 commit (gen1_sets.GEN10_SHA256 and
    PLAN10_SHA256; Benchmark-10 item 22 rebinds item 0(c) from GEN9_SHA256)."""
    from retrieve import benchmark
    why = []
    if not benchmark.freeze_committed(root / "eval" / "results" / "Gate2_freeze.json", root):
        why.append("the Gate-2 freeze is not committed")
    try:
        import gen1_sets
        g, p = getattr(gen1_sets, "GEN10_SHA256", None), getattr(gen1_sets, "PLAN10_SHA256", None)
        if not g or not p:
            why.append("the Benchmark-10 H1 / H2 sha256 are not recorded (gen1_sets.GEN10_SHA256 / PLAN10_SHA256)")
        elif not benchmark.freeze_committed(root / "gen1_sets.py", root):
            why.append("gen1_sets.py (Benchmark-10 H1 / H2 sha256) is not committed")
    except ImportError:
        why.append("gen1_sets.py does not exist (Benchmark-10 brief / plan not bound)")
    return not why, why


def p7_allowed(root: Path = ROOT) -> tuple[bool, list[str]]:
    from retrieve import benchmark
    ok = benchmark.freeze_committed(root / "eval" / "results" / "Gen1_freeze.json", root, keys=("part1", "part2"))
    return ok, [] if ok else ["Generation-1 freeze part 2 is not committed"]


def sealed_texts(key: str, allowed: bool) -> set[str]:
    """Tool read of a sealed question file, only when its phase is allowed; returns texts for the check, prints nothing."""
    import sealed_replay as SR
    q = SR._questions_path(key)
    if not allowed or not q.exists():
        return set()
    from retrieve import benchmark
    return {x["question"] for x in benchmark.load_jsonl(q)}


def sealed_presence() -> dict[str, str]:
    import sealed_replay as SR
    return {k: "sealed" if SR._questions_path(k).exists() else SR.NOT_SEALED.format(set=SEALED_SET[k]) for k in SEALED_KEYS}


# --- local: pack, estimate --------------------------------------------------------------------------------------------------------
BASE_FILES = ["gen1_host.py", "gpu_gen1.sh", "gpu_boot.sh", "llm1_host.py", "gpu_llm1.sh", "requirements-gpu.txt", "requirements-llm.txt"]
CODE_GLOBS = ["*.py", "eval/*.py", "llm1_prompts", "gen1_prompts", "corpus.json", "product_registry.json", "short_refs.json",
              "terminology.json", "index/chunks.jsonl", "index/blocks.jsonl", "index/lookup.jsonl", "index/lookup.meta.json",
              "eval/results/LLM1.json", "eval/results/LLM1_freeze.json", "eval/results/GPU1_freeze.json", "gpu_job/out/s2.json",
              "eval/results/LLM1_dev_outputs"]


def _deny_texts() -> set[str]:
    from retrieve import benchmark
    return {q["question"] for f in (benchmark.HOLDOUT_V3, benchmark.HOLDOUT_V4, ROOT / "eval" / "holdout_v6.jsonl")
            if f.exists() for q in benchmark.load_jsonl(f)}


def _dev_texts() -> set[str]:
    import llm1_host
    return {q["question"] for q in llm1_host.dev_questions().values()}


def session_phases(session: str) -> list[str]:
    return [p for g in SESSIONS[session]["groups"] for p in g]


def pack(session: str, group: int = 0, out: Path | None = None) -> Path:
    """Job tarball for one session group: code + corpus + the session's request / question files, after pack-check."""
    import glob
    phases = SESSIONS[session]["groups"][group]
    allowed = set()
    if "p3" in phases:
        ok, why = p3_allowed()
        if ok:
            allowed |= set(SEALED_KEYS)
        else:
            print("p3 refused:", "; ".join(why))
    if any(p.startswith("p7") for p in phases):
        ok, why = p7_allowed()
        if ok:
            allowed |= set(SEALED_KEYS)
        else:
            print("p7 refused:", "; ".join(why))
    SESSIONS_OF_PHASES[tuple(phases)] = session
    prepare(phases, allowed)
    names = []
    for g in BASE_FILES + CODE_GLOBS:
        names += [x for x in glob.glob(str(ROOT / g)) if Path(x).exists()]
    jobfiles = sorted(glob.glob(str(JOB / "gen1_*.json*"))) + sorted(glob.glob(str(JOB / "llm1_*.json*")))
    names += jobfiles
    rel = sorted({str(Path(x).relative_to(ROOT)) for x in names})
    files = {n: (ROOT / n).read_bytes() for n in rel if n.startswith("gpu_job/gen1_") and (ROOT / n).is_file()}
    sealed = {k: sealed_texts(k, k in allowed) for k in SEALED_KEYS}
    bad = pack_check(rel, files, _dev_texts(), sealed, _deny_texts(), allowed)
    print("gen1 pack check:", json.dumps({"session": session, "group": group, "files": len(rel), "question files": len(files),
                                          "sealed allowed": sorted(allowed), "sealed presence": sealed_presence(), "problems": len(bad)}))
    for b in bad[:10]:
        print("  ", b)
    if bad:
        raise SystemExit("GEN1 JOB REFUSED")
    out = out or JOB / f"gen1_{session}_g{group}_job.tgz"
    with tarfile.open(out, "w:gz") as tf:
        for n in rel:
            tf.add(ROOT / n, arcname=n)
    return out


def prepare(phases: list[str], allowed: set[str]) -> dict:
    """Job question files: every dev question {id: text} and the latency ids (dev texts only); for p3 / p7a the sealed
    sets whose phase is allowed, {id: text} (tool read; counts only). A missing sealed set is skipped and reported."""
    import llm1
    import llm1_host
    JOB.mkdir(parents=True, exist_ok=True)
    DEV_QUESTIONS.write_text(json.dumps({i: q["question"] for i, q in sorted(llm1_host.dev_questions().items())}, ensure_ascii=False) + "\n", "utf-8")
    (JOB / "gen1_lat_ids.json").write_text(json.dumps(llm1.latency_ids()) + "\n", "utf-8")
    out = {}
    for tag in ("p3", "p7"):
        for k in SEALED_KEYS:
            f = JOB / f"gen1_{tag}_{k}.json"
            want = (tag == "p3" and "p3" in phases or tag == "p7" and "p7a" in phases) and k in allowed
            if not want:
                f.unlink(missing_ok=True)
                continue
            texts = sealed_texts_by_id(k)
            if texts is None:
                f.unlink(missing_ok=True)
                out[f"{tag}/{k}"] = f"not run: {SEALED_SET[k]} not sealed"
                continue
            f.write_text(json.dumps(texts, ensure_ascii=False) + "\n", "utf-8")
            out[f"{tag}/{k}"] = len(texts)
    if "p4" in phases:
        out |= dev_generation_requests(SESSIONS_OF_PHASES.get(tuple(phases), None))
    print("gen1 prepare:", json.dumps(out))
    return out


SESSIONS_OF_PHASES: dict = {}  # filled by pack(): phases tuple -> session (dev generation needs the session's builds)
RERUN_N = 20  # item 5: 20 dev requests re-run per build, identity reported


def dev_generation_requests(session: str | None) -> dict:
    """p4 (main thread, 2026-10-29): dev generation requests for the session's builds, from the frozen Package-1 / Lookup-1
    replay (package2, gate2 off, dev texts only):
      - G0 (lookup=False) on every final-PASS package, render "model": one run gives the deployed R5 text (template_text)
        and the report-only model render on the same verified claims (item 3);
      - rows-context (lookup=True) on the final-PASS packages that carry lookup rows only (item 1: compared with G0 on them);
      - G1a is not requested: the OA-1 spot check (D8) is not done (item 0a), so G1a is reported "not run";
      - the item 5 re-run: RERUN_N seeded G0 ids asked a second time (key suffix |rerun).
    Unverified builds (repo None) are skipped and listed; agreement files for cpu / l4 come from the agreement step."""
    import random
    import generate
    import llm1
    import package as P
    import package2 as P2
    for f in JOB.glob("gen1_gen_*.jsonl"):
        f.unlink()
    if session is None or session == "sealed":
        return {}
    builds, skipped = [], []
    for b in SESSIONS[session]["builds"]:
        spec = BUILDS[b]
        (builds if spec.get("verified") else skipped).append(b)
    if not builds:
        return {"p4": "no verified build", "p4_skipped_unverified": skipped}
    sets = llm1.dev_sets()
    be = P.ReplayBackend(sets)
    g0, rc = {}, {}
    for qs in sets.values():
        for q in qs:
            p = P2.build(q["question"], be, lookup=False)
            if p["answer_view"]["decision"]["final"] == "PASS":
                g0[q["id"]] = p
                pl = P2.build(q["question"], be, lookup=True)
                if pl["answer_view"]["lookup"]:
                    rc[q["id"]] = pl
    if session in ("cpu", "l4"):  # item 11 agreement: 30 fixed G0 requests, same keys as the REF-host (dev2) outputs
        agree = agreement_ids(sorted(g0))
        counts = {}
        for b in builds:
            path = JOB / f"gen1_gen_{session}_{b}.jsonl"
            with path.open("w", encoding="utf-8", newline="\n") as f:
                for qid in agree:
                    f.write(json.dumps({"key": f"{b}|{qid}|G0|model|r{generate.REV}", "build": b, "qid": qid, "setting": "G0",
                                        "render": "model", "package": g0[qid], "g1a": None}, ensure_ascii=False, sort_keys=True) + "\n")
            counts[b] = {"agreement": len(agree), "requests": len(agree)}
        return {"p4": counts, "p4_skipped_unverified": skipped, "p4_kind": "agreement (item 11: identical claims JSON >= 28 / 30)"}
    again = set(random.Random(0).sample(sorted(g0), min(RERUN_N, len(g0))))
    counts = {}
    for b in builds:
        path = JOB / f"gen1_gen_{session}_{b}.jsonl"
        n = 0
        with path.open("w", encoding="utf-8", newline="\n") as f:
            for qid in sorted(g0):
                for suffix in ("", "|rerun") if qid in again else ("",):
                    f.write(json.dumps({"key": f"{b}|{qid}|G0|model|r{generate.REV}{suffix}", "build": b, "qid": qid, "setting": "G0",
                                        "render": "model", "package": g0[qid], "g1a": None}, ensure_ascii=False, sort_keys=True) + "\n")
                    n += 1
            for qid in sorted(rc):
                f.write(json.dumps({"key": f"{b}|{qid}|rows-context|template|r{generate.REV}", "build": b, "qid": qid,
                                    "setting": "rows-context", "render": "template", "package": rc[qid], "g1a": None},
                                   ensure_ascii=False, sort_keys=True) + "\n")
                n += 1
        counts[b] = {"G0": len(g0), "G0_rerun": len(again), "rows_context": len(rc), "requests": n}
    return {"p4": counts, "p4_skipped_unverified": skipped, "G1a": "not run: OA-1 spot check (D8) not done (item 0a)"}


def sealed_texts_by_id(key: str) -> dict | None:
    import sealed_replay as SR
    from retrieve import benchmark
    q = SR._questions_path(key)
    return {x["id"]: x["question"] for x in benchmark.load_jsonl(q)} if q.exists() else None


def write_gen_requests(packages: dict, build: str, settings: list[str], renders: list[str], path: Path, rev: int) -> int:
    """Generation request lines (interface): key <build>|<qid>|<setting>|<render>|r<rev>; package with its question; g1a null
    (generate.run makes the G1a record itself). Only packages with final PASS are requested."""
    n = 0
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for qid in sorted(packages):
            p = packages[qid]
            if p["answer_view"]["decision"]["final"] != "PASS":
                continue
            for s in settings:
                for rd in renders:
                    f.write(json.dumps({"key": f"{build}|{qid}|{s}|{rd}|r{rev}", "build": build, "qid": qid, "setting": s, "render": rd,
                                        "package": p, "g1a": None},
                                       ensure_ascii=False, sort_keys=True) + "\n")
                    n += 1
    return n


def estimate(session: str) -> dict:
    """Items 24 / 25: per phase the request counts of the shipped files, an input-token upper bound (UTF-8 bytes of the
    messages + 16 per message, llm1_host.token_bound), hours (planning estimate, replaced by measurement), the download
    size if the model cache is empty, and the hourly price: left blank for the verified AWS public price (item 19)."""
    import llm1_host
    req = {}
    for f in sorted(JOB.glob("gen1_gen_*.jsonl")) + sorted(JOB.glob("gen1_p7_*.jsonl")):
        rows = load_jsonl(f)
        req[f.name] = {"requests": len(rows),
                       "tokens_in_bound_claims": sum(llm1_host.token_bound({"messages": [{"content": json.dumps(x["package"]["answer_view"], ensure_ascii=False)}]}) for x in rows)}
    gb = 0.0
    for b in SESSIONS[session]["builds"]:
        try:
            gb += build_spec(b).get("gb") or 0
        except SystemExit:
            pass
    est = {"session": session, "phases": {p: {"what": PHASES[p], "hours_estimate": ESTIMATE_H[session].get(p)} for p in session_phases(session)},
           "hours_total": round(sum(ESTIMATE_H[session].values()), 2), "requests": req, "download_gb_if_cache_empty": round(gb, 2),
           "hourly_price_usd": None, "price_source": "verify from the AWS public EC2 price list (ap-northeast-1) before the boot (item 19)",
           "sealed": sealed_presence()}
    ESTIMATES.parent.mkdir(parents=True, exist_ok=True)
    ESTIMATES.write_text(json.dumps({p: ESTIMATE_H[session].get(p, 0.0) for p in session_phases(session)}) + "\n", "utf-8")
    print(json.dumps(est, indent=1))
    return est


# --- cleanup proof (item 24) ------------------------------------------------------------------------------------------------------
KEEP_JOB = {".", "..", ".venv-gpu", ".venv-llm", "llama.cpp"}


def cleanup_proof(text: str) -> dict:
    """Parse the session-end proof: sections '== ls -a', '== model cache', '== ssh.socket'. ok only if the job directory
    holds nothing but the venvs / pinned llama.cpp build and ssh.socket is disabled."""
    sec, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^== (ls -a|model cache|ssh\.socket)", line.strip())
        if m:
            cur = m.group(1)
            sec[cur] = []
        elif cur and line.strip():
            sec[cur].append(line.strip())
    entries = [e for x in sec.get("ls -a", []) for e in x.split()]
    left = sorted(set(entries) - KEEP_JOB)
    sock = (sec.get("ssh.socket") or [""])[0]
    probs = []
    if "ls -a" not in sec:
        probs.append("no ls -a section")
    if left:
        probs.append(f"job directory not clean: {left}")
    if sock not in ("disabled", "masked"):
        probs.append(f"ssh.socket is {sock or 'unknown'}")
    return {"job_dir": entries, "left": left, "model_cache": sec.get("model cache", []), "ssh_socket": sock, "ok": not probs,
            "problems": probs}


# --- local: unpack results, hooks between groups -------------------------------------------------------------------------------
SEALED_RE = re.compile(r"^gpu_job/gen1_out/records_(" + _KEYS_RE + r")/([a-z0-9.-]+)/records\.jsonl$")
BACK = JOB / "gen1_back"


def route_member(name: str) -> str | None:
    """Where a result tarball member goes locally: sealed records -> index/gpu-sealed-<key>/ (FP8 at the root, E2E builds
    under <build>/; never opened here); the TMAX rerank scores -> gpu_job/llm1_gpu (llm1.py --merge); LLM-1 request
    outputs -> gpu_job/llm1_out; everything else -> gpu_job/gen1_back/ (mirror). Absolute or parent paths are refused."""
    if name.startswith("/") or ".." in Path(name).parts:
        return None
    m = SEALED_RE.match(name)
    if m:
        import sealed_replay as SR
        return str(SR.records_path(m.group(1), m.group(2)).relative_to(ROOT))
    if name.startswith(("gpu_job/llm1_gpu/", "gpu_job/llm1_out/")):
        return name
    if name.startswith("gpu_job/"):
        return str((BACK / name[len("gpu_job/"):]).relative_to(ROOT))
    return None


def unpack(tarballs: list[Path]) -> dict:
    counts: dict = {}
    for t in tarballs:
        with tarfile.open(t) as tf:
            for m in tf.getmembers():
                if not m.isfile():
                    continue
                dest = route_member(m.name)
                if dest is None:
                    counts["refused"] = counts.get("refused", 0) + 1
                    continue
                d = ROOT / dest
                d.parent.mkdir(parents=True, exist_ok=True)
                d.write_bytes(tf.extractfile(m).read())
                k = "sealed" if "gpu-sealed" in dest else dest.split("/")[1] if "/" in dest else dest
                counts[k] = counts.get(k, 0) + 1
    print("gen1 unpack:", json.dumps(counts))
    return counts


def hook(session: str, group: int) -> int:
    """Local step between host groups (gen1_session.sh). boot1: merge the TMAX rerank scores and write the ans-tmax
    requests only (llm1.py flow, filtered to the |ans-tmax| keys). sealed: the p7b generation requests, from
    gen1.sealed_generation_requests() (FORK-SCORE: needs freeze part 2 and the pick / substitution order); absent -> refused."""
    import subprocess
    name = SESSIONS[session].get("hook")
    if name == "tmax":
        py = str(ROOT / ".venv" / "bin" / "python")
        for args in (["llm1.py", "--merge"], ["llm1.py", "--ans-requests", "--tmax", "gemma4-26b-moe"]):
            if subprocess.run([py, *args], cwd=ROOT).returncode:
                print("hook tmax: failed at", " ".join(args))
                return 1
        f = JOB / "llm1_ans_requests.jsonl"
        keep = [x for x in f.read_text("utf-8").splitlines() if "|ans-tmax|" in json.loads(x)["key"]]
        f.write_text("".join(x + "\n" for x in keep), "utf-8")
        (JOB / "llm1_pairs.json").unlink(missing_ok=True)
        print("hook tmax: ans-tmax requests", len(keep))
        return 0
    if name == "p7b":
        ok, why = p7_allowed()
        if not ok:
            print("hook p7b refused:", "; ".join(why))
            return 1
        try:
            import gen1
            fn = getattr(gen1, "sealed_generation_requests")
        except (ImportError, AttributeError):
            print("hook p7b: gen1.sealed_generation_requests is not available; p7b not run")
            return 1
        print("hook p7b:", json.dumps(fn(JOB)))  # counts only
        return 0
    print("hook: nothing to do")
    return 0


# --- CLI ----------------------------------------------------------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("generate", "requests", "records", "live-check", "latency", "may-start", "status-set", "pack",
                                    "estimate", "show-status", "cleanup-proof", "agreement", "unpack", "hook", "gguf-path"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("--file", type=Path)
    ap.add_argument("--build")
    ap.add_argument("--set", dest="qset")
    ap.add_argument("--config")
    ap.add_argument("--proxy", choices=sorted(PROXY))
    ap.add_argument("--ans-policy", default="production", choices=("production", "scoring"))
    ap.add_argument("--gate2", action="store_true")
    ap.add_argument("--group", type=int, default=0)
    ap.add_argument("--session", default="")
    ap.add_argument("--deadline")
    a = ap.parse_args()
    end = deadline_ts(a.deadline) if a.deadline else math.inf
    if a.cmd == "generate":
        reqs = [x for x in load_jsonl(a.file) if x["build"] == a.build]
        st = run_generation(reqs, caller(engine_for(a.build)), GEN_OUT / a.file.stem / f"{a.build}.jsonl", end)
        print("gen1 generate", a.build, a.file.name, json.dumps(st), flush=True)
        return 0 if st["status"] == "run" else 1
    if a.cmd == "requests":
        reqs = [x for x in load_jsonl(a.file) if x.get("build", a.build) == a.build]
        st = run_plain(reqs, caller(engine_for(a.build)), GEN_OUT / a.file.stem / f"{a.build}.jsonl", end)
        print("gen1 requests", a.build, a.file.name, json.dumps(st), flush=True)
        return 0 if st["status"] == "run" else 1
    if a.cmd == "records":  # p3 (sealed, FP8), p5 (dev parity), p7a (sealed, E2E builds)
        import live_backend as LB
        qfile = JOB / f"gen1_{'p3' if a.build == 'gemma-fp8' else 'p7'}_{a.qset}.json" if a.qset in SEALED_KEYS else DEV_QUESTIONS
        if not qfile.exists():
            print(f"gen1 records {a.qset}: not run: {SEALED_SET.get(a.qset, a.qset)} not shipped / not sealed", flush=True)
            return 0
        qs = json.loads(qfile.read_text("utf-8"))
        be = LB.LiveBackend(LB.host_path("cuda" if CONFIGS_BY_BUILD(a.build) != "cpu" else "cpu"), engine_for(a.build),
                            model=a.build, ans_policy="scoring")
        st = run_records(qs, be, GEN_OUT / f"records_{a.qset}" / a.build / "records.jsonl", end)
        write_status(a.session or "?", f"records-{a.qset}-{a.build}", "done" if st["done"] == st["expected"] else "partial",
                     counts={f"{a.qset}/{a.build}": {"done": st["done"], "expected": st["expected"]}},
                     failures={f"records-{a.qset}-{a.build}": st["failures"]})
        print("gen1 records", a.qset, a.build, json.dumps(st), flush=True)  # counts only
        return 0
    if a.cmd == "live-check":
        import live_backend as LB
        dev = json.loads(DEV_QUESTIONS.read_text("utf-8"))
        ids = json.loads((JOB / "gen1_lat_ids.json").read_text("utf-8"))["measure"]
        be = LB.LiveBackend(LB.host_path("cuda"), engine_for("gemma-fp8"), ans_policy="scoring")
        have = done_keys(LIVE_CHECK)
        for i in ids:
            if i in have or time.time() > end:
                continue
            pkg, rec = LB.build_live(dev[i], be)
            pkg["answer_view"].pop("question")
            append(LIVE_CHECK, {"key": i, "id": i, "package": pkg, "record": rec, "gate2": False, "lookup": False})
        print("gen1 live-check", json.dumps({"done": len(done_keys(LIVE_CHECK)), "expected": len(ids)}), flush=True)
        return 0
    if a.cmd == "latency":
        latency(a.config, a.proxy, a.ans_policy, a.gate2)
        return 0
    if a.cmd == "may-start":
        phase, dl = a.args[0], a.args[1] if len(a.args) > 1 else DEFAULT_DEADLINE
        est = json.loads(ESTIMATES.read_text("utf-8")).get(phase, 0.0) if ESTIMATES.exists() else 0.0
        ok, msg = may_start(phase, est, dl)
        print(msg)
        return 0 if ok else 1
    if a.cmd == "status-set":
        write_status(a.session or "?", a.args[0], a.args[1])
        return 0
    if a.cmd == "pack":
        print(pack(a.args[0], a.group))
        return 0
    if a.cmd == "estimate":
        estimate(a.args[0])
        return 0
    if a.cmd == "show-status":
        txt = sys.stdin.read() if a.args[0] == "-" else Path(a.args[0]).read_text("utf-8")
        obj = json.loads(txt)
        bad = status_problems(obj)
        if bad:
            print("STATUS REFUSED (not counts only):", bad)
            return 1
        print(json.dumps({k: obj.get(k) for k in ("session", "phase", "phases", "counts", "failures", "updated")}))
        return 0
    if a.cmd == "cleanup-proof":
        res = cleanup_proof(Path(a.args[0]).read_text("utf-8"))
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res["ok"] else 1
    if a.cmd == "unpack":
        unpack([Path(x) for x in a.args])
        return 0
    if a.cmd == "hook":
        return hook(a.args[0], int(a.args[1]))
    if a.cmd == "gguf-path":
        b = build_spec(a.args[0])
        print(b["repo"], b["file"], b["revision"], b.get("sha256") or "-")
        return 0
    if a.cmd == "agreement":
        res = agreement(load_jsonl(Path(a.args[0])), load_jsonl(Path(a.args[1])))
        print(json.dumps(res))
        return 0
    return 0


def CONFIGS_BY_BUILD(build: str) -> str:
    """Device of the T48 models when a build's records are made: cpu for the GGUF (CPU) builds, else cuda."""
    return "cpu" if BUILDS[build]["engine"] == "llamacpp" else "cuda"


if __name__ == "__main__":
    sys.modules["gen1_host"] = sys.modules["__main__"]
    sys.exit(main())
