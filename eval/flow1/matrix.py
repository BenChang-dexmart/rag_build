#!/usr/bin/env python3
"""Flow-1 step 1: the measurement matrix (MILESTONES ## Flow-1, step 1 items 2, 5, 6).

One row per (question, step) in <out>/matrix.jsonl, flushed as written; a step whose row exists is skipped, so a
run can be resumed. Steps: fact (general mode), class (reason.route), ctrl (candidate B's call), think:fact /
think:reasoning / think:selection (engine.ask(mode="think") with reason.route forced from outside). Step 2 (--flow):
flow (engine.ask(question), the chosen version as the service calls it) and flow2 (the reference controller v1 on the
flow row's fact reply). The engine is driven from outside; no engine file is edited.

  matrix.py run      --out DIR --deadline EPOCH [--engine DIR] [--manifest FILE] [--ids a,b]   host: all phases
  matrix.py summary  --out DIR [--engine DIR] [--ids a,b]  what the plan wanted and what was not run (no model)
  (run / summary --flow --sets FILE: the questions come from the files FILE names, JSON [["name", "path"], ...],
   instead of the five dev sets: the sealed session; provenance.json records each file's name, rows and sha256)
  (run / summary --flow --think, Gate-2 session 2026-11-24: step think = engine.ask(question, mode="think"), the
   classifier-first reasoning entry, instead of flow; one row per question, no reference)
  matrix.py sets     --sets FILE [--cap MIN]   the files parse, ids unique; counts per set and label and the
                                               session estimate only (no question text); refuses a cap too short
  matrix.py verify   --engine DIR --manifest FILE --out DIR [--allow-diff PATH ...]   installed engine == packed commit
  matrix.py pack     --out FILE [--allow-dirty] [--demo-manifest FILE]                laptop: the job archive
  matrix.py pool     --tier GB [--rr-on-card] [--engine DIR]   GPU run 1 (2026-12-08): the vLLM gpu_memory_utilization
                                               of a TIER GB card with bge-m3 on the CPU (prints util and pool GiB)
  (run: FLOW1_ENC_DEVICE / FLOW1_RR_DEVICE, GPU run 1 S3 rows: where bge-m3 (and the chunks' colbert vectors) and the
   reranker run; both unset = DemoEngine(device="cuda") as before. See build_engine.)
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import math
import os
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOB = HERE.parent.parent  # the repository locally, the unpacked job directory on the host
SETS = (("dev150", "eval/mvp3_dev.jsonl"), ("ai_dev", "eval/reason1/ai_dev.jsonl"),
        ("dev_g3", "eval/graph1/dev_g3.jsonl"), ("dev_g4", "eval/graph1/dev_g4.jsonl"),
        ("dev_g5", "eval/graph1/dev_g5.jsonl"))
COMPLETE1 = "eval/complete1/queries.json"
PHASE2 = ("fact", "class", "ctrl", "think:fact")
B_CAP = 40  # spec item 2: B's extra further steps
TW = dt.timezone(dt.timedelta(hours=8))
# Tracked files the engine runs on; the job proves the installed copies equal the packed commit's (the index-build
# side files corpus_v3/*.md.*.json are not read when answering and are left out).
ENGINE_FILES = ("*.py", "demo/*.py", "eval/*.py", "deploy/config.py", "eval/reason1/*.py", "mvp4_prompts/*.txt", "llm1_prompts/mvp3/*", "llm1_prompts/flow/*",
                "hr_list.json", "hr_registry.json", "terminology.json", "short_refs.json", "product_registry.json", "corpus.json",
                "eval/results/GPU1_freeze.json", "eval/reason1/cases_seed.jsonl", "eval/reason1/spec_parts/*.jsonl",
                "eval/graph1/parts/*.jsonl", "corpus_v3/src/*.md",  # of corpus_v3 only what is read at answer time
                "corpus_v3/corpus.json", "corpus_v3/product_registry.json", "corpus_v3/docs.json", "corpus_v3/ai_rulings.json",
                "corpus_v3/page_conflicts.json")
INDEX_FILES = ("index_mvp3/chunks.jsonl", "index/graph1.jsonl", "index/spec_v3.jsonl", "index/lookup_v3.jsonl",
               "index/cases.jsonl")
PACKED = ("gpu_flow1.sh", "eval/flow1/matrix.py", "eval/flow1/controller.py", "llm1_prompts/flow/controller.txt",
          "llm1_prompts/flow/controller_v2.txt",
          *(f for _, f in SETS))


def jsonl(path: Path) -> list[dict]:
    """The rows of a JSONL file. A last line without its newline that does not parse is a write cut by a kill: it is
    left out here and said on stderr (Runner cuts it off before it appends). A broken line anywhere else is an error."""
    raw = Path(path).read_bytes()
    lines = [s for s in raw.split(b"\n") if s.strip()]
    rows = []
    for i, s in enumerate(lines):
        try:
            rows.append(json.loads(s))
        except ValueError:  # JSONDecodeError, or UnicodeDecodeError for a cut inside a character
            if i < len(lines) - 1 or raw.endswith(b"\n"):
                raise
            print(f"{path}: half-written last line left out ({len(s)} bytes)", file=sys.stderr)
    return rows


def repair(path: Path) -> int:
    """Cut a file that does not end in a newline back to its last complete line; returns the bytes removed."""
    raw = path.read_bytes() if path.exists() else b""
    if not raw or raw.endswith(b"\n"):
        return 0
    keep = raw.rfind(b"\n") + 1
    with path.open("r+b") as stream:
        stream.truncate(keep)
    return len(raw) - keep


def note(out: Path, text: str) -> None:
    """One line for whoever reads the run: stdout (log/driver.out on the host) and out/job.log."""
    print(text, flush=True)
    with (out / "job.log").open("a", encoding="utf-8") as stream:
        stream.write(f"{dt.datetime.now(TW):%H:%M:%S} matrix: {text}\n")


def unreachable(exc: BaseException) -> bool:
    """The endpoint could not be reached at all (refused, reset, closed): not a timeout and not an HTTP status."""
    return isinstance(getattr(exc, "reason", exc), ConnectionError) and not isinstance(exc, urllib.error.HTTPError)


def probe_models(url: str) -> str | None:
    """None when GET <url>/v1/models answers, else the error."""
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/v1/models", timeout=10) as resp:
            resp.read()
        return None
    except Exception as exc:
        return f"{type(exc).__name__}: {exc}"[:200]


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def atomic(path: Path, value) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", "utf-8")
    tmp.replace(path)


def read_sets(path: Path) -> list[tuple[str, Path]]:
    """--sets FILE: JSON [["name", "path"], ...], names unique."""
    try:
        value = json.loads(Path(path).read_text("utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"REFUSED: the sets file {path} cannot be read ({type(exc).__name__})")
    if not (isinstance(value, list) and value and all(isinstance(v, list) and len(v) == 2 and all(isinstance(x, str) for x in v)
                                                      for v in value) and len({v[0] for v in value}) == len(value)):
        raise SystemExit(f'REFUSED: the sets file {path} is not [["name", "path"], ...] with unique names')
    return [(name, Path(rel)) for name, rel in value]


def question_file(path: Path) -> list[dict]:
    """A question file outside the repository (sealed), strictly: missing, a line that does not parse, or a row
    without id / question is a refusal that names the path and the line number, never the line."""
    if not path.is_file():
        raise SystemExit(f"REFUSED: question file missing: {path}")
    rows = []
    for i, line in enumerate(path.read_bytes().split(b"\n"), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            raise SystemExit(f"REFUSED: {path} line {i} does not parse") from None
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or "question" not in row:
            raise SystemExit(f"REFUSED: {path} line {i} has no id or question")
        rows.append(row)
    return rows


def questions(ids: set[str] | None = None, sets: list[tuple[str, Path]] | None = None) -> list[dict]:
    """The five sets in order; label = dev150's expected gate, the other sets' type. sets: the files of a sealed
    session instead (read strictly; ids must be unique across them, rows are keyed by id)."""
    out = []
    for name, rel in sets or SETS:
        for q in question_file(JOB / rel) if sets else jsonl(JOB / rel):
            if ids is None or q["id"] in ids:
                out.append({"id": q["id"], "set": name, "question": q["question"],
                            "label": q.get("expected_gate") or q.get("type")})
    if sets and len({q["id"] for q in out}) < len(out):
        seen = Counter(q["id"] for q in out)
        raise SystemExit(f"REFUSED: question ids not unique across the set files: {sorted(i for i, n in seen.items() if n > 1)}")
    return out


def set_info(sets: list[tuple[str, Path]]) -> list[dict]:
    """What provenance.json records of a sealed session's files: name, rows, sha256 (no path, no content)."""
    return [{"set": name, "file": Path(rel).name, "rows": len(question_file(JOB / rel)), "sha256": sha(JOB / rel)}
            for name, rel in sets]


def record_sets(out: Path, sets: list[tuple[str, Path]]) -> None:
    """The set files into provenance.json; rows made with other set files are never resumed."""
    info = set_info(sets)
    prov = json.loads((out / "provenance.json").read_text("utf-8")) if (out / "provenance.json").exists() else {}
    if prov.get("sets") not in (None, info):
        raise SystemExit(f"REFUSED: {out} holds rows of other question files (move the folder away to start again)")
    out.mkdir(parents=True, exist_ok=True)
    atomic(out / "provenance.json", {**prov, "sets": info})


ESTIMATE = {"chosen_s": 7.5, "reference_s": 1.0, "further_s": 55.0, "further_share": 0.10}  # brief 2026-11-11


def estimate_min(n: int) -> dict:
    """The sealed session's length from its row count: the chosen version ~7.5 s per question, the reference ~1 s (its
    controller call), and ~55 s for each further step of each version on an assumed 10 % of the questions (the reference's
    share, where its choice differs from the chosen version's, is not known before the run: 10 % assumed as well)."""
    e, further = ESTIMATE, math.ceil(n * ESTIMATE["further_share"])
    chosen = n * e["chosen_s"] + further * e["further_s"]
    reference = n * e["reference_s"] + further * e["further_s"]
    total = math.ceil((chosen + reference) / 60)
    return {"questions": n, "further_each": further, "chosen_min": round(chosen / 60, 1),
            "reference_min": round(reference / 60, 1), "total_min": total, "cap_min_needed": total + 15}


def check_sets(sets: list[tuple[str, Path]], cap: int | None = None) -> dict:
    """matrix.py sets: counts per set and label, and the estimate; a cap below estimate + 15 min is refused."""
    qs = questions(sets=sets)
    counts = {name: dict(sorted(Counter(str(q["label"]) for q in qs if q["set"] == name).items())) for name, _ in sets}
    for name, labels in counts.items():
        print(f"{name}: {sum(labels.values())} questions; {labels}")
    est = estimate_min(len(qs))
    print(f"ids unique across {len(sets)} files ({len(qs)} questions); estimate {est['total_min']} min (chosen "
          f"{est['chosen_min']} + reference {est['reference_min']}, {est['further_each']} further steps each assumed); "
          f"a cap needs >= {est['cap_min_needed']} min")
    if est["cap_min_needed"] > 195:
        raise SystemExit(f"REFUSED: the session needs a {est['cap_min_needed']} min cap; the job allows 195 at most")
    if cap is not None and cap < est["cap_min_needed"]:
        raise SystemExit(f"REFUSED: cap {cap} min < estimate {est['total_min']} + 15 min")
    return {"counts": counts, **est}


def read_rows(path: Path) -> dict[tuple[str, str], dict]:
    """(id, step) -> row. A row with an error, or whose every LLM request found the endpoint unreachable, is a record,
    not a result: the step runs again on resume."""
    return {(r["id"], r["step"]): r for r in (jsonl(path) if path.exists() else [])
            if "error" not in r and not r.get("llm_unreachable")}


def by_step(rows: dict, qid: str) -> dict[str, dict]:
    return {step: row for (i, step), row in rows.items() if i == qid}


def plan(qs: list[dict], rows: dict, b_cap: int = B_CAP) -> tuple[list[tuple[int, dict, str]], list[dict]]:
    """Phases 3-7 of item 6 from the phase 2 rows: (phase, question, step) in running order, each step once, and
    B's picks beyond the cap. A capped pick stays available to a later phase."""
    import controller
    ready = [(q, by_step(rows, q["id"])) for q in qs if (q["id"], "fact") in rows]
    out, seen, capped = [], set(), []

    def add(phase: int, q: dict, step: str | None) -> None:
        if not step or (q["id"], step) in seen:
            return
        if phase == 4 and sum(p == 4 for p, _, _ in out) >= b_cap:
            capped.append({"id": q["id"], "step": step})
            return
        seen.add((q["id"], step))
        out.append((phase, q, step))

    for cand, phase in (("A", 3), ("B", 4)):
        for q, r in ready:
            add(phase, q, controller.FURTHER.get(controller.choice(cand, q["question"], r)))
    # C: the ABSTAIN hazard first (dev150 gold ABSTAIN, then gold CLARIFY), then the rest in set order.
    c = [(q, r) for q, r in ready if controller.choice("C", q["question"], r) == "diagnosis"]
    for q, _ in sorted(c, key=lambda t: {"ABSTAIN": 0, "CLARIFY": 1}.get(t[0]["label"], 2)):
        add(5, q, "think:reasoning")
    for q, r in ready:
        add(6, q, controller.FURTHER.get(controller.choice("B0", q["question"], r)))
    for q, _ in ready:
        if q["set"] != "dev150":
            add(7, q, "think:reasoning")
    return out, capped


def summary(qs: list[dict], rows: dict, out: Path, flow_only: bool = False, think: bool = False) -> dict:
    """What was wanted and what is missing; `not_run` is what the report lists as 「not run」. Also what only the
    session's own engine and index can say: B0's and C's choices (the composer uses these, it does not recompute), why
    the run was cut, the rows that hold failed LLM sub-requests, and the state of the six Complete-1 files."""
    import controller
    if flow_only:  # step 2: one row per question and controller version (flow = chosen, flow2 = reference)
        steps = ("think",) if think else ("flow",) if os.environ.get("FLOW1_NO_REF") == "1" else ("flow", "flow2")
        result = {"questions": len(qs), "rows": len(rows), "flow_only": True, "think": think,
                  "not_run": [{"phase": 8, "id": q["id"], "step": s} for s in steps for q in qs
                              if (q["id"], s) not in rows],
                  "cut": json.loads((out / "cut.json").read_text("utf-8")) if (out / "cut.json").exists() else None,
                  "llm_failed": [{"id": r["id"], "step": r["step"], "failed": len(r["llm_failed"]), "of": r["llm_calls"]}
                                 for r in rows.values() if r.get("llm_failed")]}
        atomic(out / "summary.json", result)
        return result
    wanted, capped = plan(qs, rows)
    choices = {cand: {q["id"]: controller.choice(cand, q["question"], by_step(rows, q["id"]))
                      for q in qs if (q["id"], "fact") in rows} for cand in ("B0", "C")}
    cut = json.loads((out / "cut.json").read_text("utf-8")) if (out / "cut.json").exists() else None
    done = {p.stem: "error" if "error" in json.loads(p.read_text("utf-8")) else "ok" for p in (out / "complete1").glob("*.json")}
    complete = {q["id"]: done.get(q["id"], "not run") for q in json.loads((JOB / COMPLETE1).read_text("utf-8"))}
    missing = [{"phase": 2, "id": q["id"], "step": s} for q in qs for s in PHASE2
               if (q["id"], s) not in rows and (s != "think:fact" or rows.get((q["id"], "fact"), {}).get("twin"))]
    missing += [{"phase": p, "id": q["id"], "step": s} for p, q, s in wanted if (q["id"], s) not in rows]
    phases = {}
    for r in rows.values():
        n = phases.setdefault(str(r.get("phase")), {"rows": 0, "wall_s": 0.0, "llm_calls": 0})
        n["rows"] += 1
        n["wall_s"] = round(n["wall_s"] + r["wall_s"], 1)
        n["llm_calls"] += r["llm_calls"]
    result = {"questions": len(qs), "rows": len(rows), "by_phase": phases,
              "planned": {str(p): sum(x == p for x, _, _ in wanted) for p in range(3, 8)},
              "not_run": missing, "b_capped": capped, "cut": cut, "complete1": complete, "choices": choices,
              "llm_failed": [{"id": r["id"], "step": r["step"], "failed": len(r["llm_failed"]), "of": r["llm_calls"]}
                             for r in rows.values() if r.get("llm_failed")]}
    atomic(out / "summary.json", result)
    return result


class Runner:
    """Wraps the engine from outside: counts LLM calls, forces the route, keeps the no-product retrieval."""

    def __init__(self, engine, out: Path, deadline: float, clock=time.time, probe=None):
        import llm1_host
        import reason
        self.engine, self.reason, self.deadline, self.clock, self.out = engine, reason, deadline, clock, out
        self.probe = probe or (lambda: probe_models(engine.llm_url))
        self.path = out / "matrix.jsonl"
        if removed := repair(self.path):  # the job was killed inside a write: the next row must not join that line
            note(out, f"matrix.jsonl: {removed} bytes of a half-written last line removed; that step runs again")
        (out / "cut.json").unlink(missing_ok=True)  # the last session's reason
        self.rows = read_rows(self.path)
        self.stream = self.path.open("a", encoding="utf-8")
        # per step in progress: one entry per LLM request, and the requests that raised (list.append is thread-safe)
        self.calls: list[int] = []
        self.errors: list[BaseException] = []
        self.dead: list[dict] = []  # steps in a row whose every LLM request found the endpoint unreachable
        self.forced, self.pool, self.cut = None, None, False
        self.saved = (reason.endpoint_llm, reason.route, reason._retrieve_all_products, engine.call_llm)
        endpoint, self.route, retrieve_all, call = self.saved

        def counted(fn):
            def wrapper(*args, **kwargs):
                self.calls.append(1)
                try:
                    return fn(*args, **kwargs)
                except Exception as exc:  # reason.route and other helpers swallow this and fall back
                    self.errors.append(exc)
                    raise
            return wrapper

        def kept(eng, question):
            found = retrieve_all(eng, question)
            self.pool = found[2]
            return found

        reason.endpoint_llm, engine.call_llm = counted(endpoint), counted(call)
        reason.route = lambda question, llm: self.forced or self.route(question, llm)
        reason._retrieve_all_products = kept
        template = llm1_host.MODELS.get(engine.model_name, {}).get("template", {"enable_thinking": False})
        # As ask_live builds it: temperature 0, seed 0, thinking off.
        self.llm = lambda messages, schema: reason.endpoint_llm(messages, schema, engine.llm_url, engine.llm_model, template)

    def close(self) -> None:
        r = self.reason
        r.endpoint_llm, r.route, r._retrieve_all_products, self.engine.call_llm = self.saved
        self.stream.close()

    def mixed(self, question: str) -> bool:
        return bool(self.reason.BUSINESS.search(question)) and bool(self.reason.FIELD_WORD.search(question))

    def inferred(self) -> list[str]:
        """The product families ask_live infers from the retrieval it just ran (its own three lines)."""
        r, passages = self.reason, self.pool
        found = r._products_from_passages(passages)
        if len(r._families_in_top(passages)) > 3:
            found = r._families_in_top(passages)
        return found if found and (len(found) > 3 or r._inference_evidence_ok(passages, found)) else []

    def step(self, q: dict, name: str) -> tuple[dict, dict]:
        import controller
        question, engine, r = q["question"], self.engine, self.reason
        if name == "fact":
            # twin: where ask_live's fact branch is not the general fact step (no product routed, or a sales line).
            return engine.ask(question, mode="general"), {"named": r.named_products(question, engine),
                                          "twin": not engine.rule.route(question) or self.mixed(question)}
        if name == "flow":  # step 2: the single entry end to end (flow.ask), as the service calls it
            facts, saved = [], engine._ask_fact

            def kept_fact(*args, **kwargs):  # eval-only: the fact reply the controller saw, for flow2 (item 18)
                facts.append(saved(*args, **kwargs))
                return facts[-1]

            engine._ask_fact = kept_fact
            try:
                reply = engine.ask(question)
            finally:
                engine._ask_fact = saved
            return reply, ({"fact": facts[0]} if facts else {})  # a further step may call the fact route again
        if name == "think":  # Gate-2 (2026-11-24): the reasoning entry as the DEMO's think mode calls it, no route forced
            return engine.ask(question, mode="think"), {}
        if name == "flow2":  # step 2 items 16 + 18: the reference (v1) over the flow row's fact reply; no second fact route
            import flow
            base = self.rows[(q["id"], "flow")]
            ctl = flow.choose(engine, question, base["fact"], reference=True)
            if ctl["next"] == base["reply"].get("flow", {}).get("next"):
                return {**base["reply"], "flow": {"next": ctl["next"], "reason": ctl["reason"]}}, {"same_as_flow": True}
            return flow.ask(engine, question, reference=True, fact=base["fact"], ctl=ctl), {}
        if name == "class":
            label, mixed = self.route(question, self.llm)
            return {"route": label, "mixed": mixed}, {}
        if name == "ctrl":
            fact = self.rows[(q["id"], "fact")]["reply"]
            return controller.b_parse(self.llm(controller.b_messages(question, fact), controller.B_SCHEMA)), {}
        kind = name.split(":", 1)[1]
        self.forced = (kind, kind == "fact" and self.mixed(question))
        try:
            reply = engine.ask(question, mode="think")
        finally:
            self.forced = None
        return reply, ({"inferred": self.inferred()} if self.pool is not None else {})

    def stop(self, reason: str, rows: list[dict] | None = None) -> None:
        """No further step is started; why is kept for the summary (cut.json) and said in the log."""
        self.cut = True
        atomic(self.out / "cut.json", {"reason": reason, "at": dt.datetime.now(TW).isoformat(timespec="seconds"),
                                       "rows": rows or []})
        note(self.out, f"run cut: {reason}")

    def do(self, q: dict, name: str, phase: int) -> dict | None:
        key = (q["id"], name)
        if key in self.rows:
            return self.rows[key]
        if self.cut:
            return None
        if self.clock() >= self.deadline:
            return self.stop("deadline: no step is started in the last 180 s before the hard stop")
        if len(self.dead) >= 5:  # not in the spec, so narrow: only unreachable-endpoint steps count, and the probe decides
            if error := self.probe():
                return self.stop(f"LLM endpoint unreachable: {len(self.dead)} steps in a row without one successful LLM "
                                 f"request (connection errors), and /v1/models failed too ({error})", list(self.dead))
            note(self.out, f"{len(self.dead)} steps in a row found the LLM endpoint unreachable, but /v1/models answers: going on")
            self.dead.clear()
        self.calls.clear()
        self.errors.clear()
        self.pool = None
        row = {"id": q["id"], "set": q["set"], "step": name, "phase": phase}
        t0 = self.clock()
        try:
            reply, extra = self.step(q, name)
            row.update(reply=reply, **extra)  # the engine's reply is the row, whatever sub-request failed on the way
        except Exception as exc:  # one failed step must not end a three-hour session
            row["error"] = f"{type(exc).__name__}: {exc}"[:500]
        if self.errors:
            row["llm_failed"] = [f"{type(exc).__name__}: {exc}"[:200] for exc in self.errors]
        if self.calls and len(self.errors) == len(self.calls) and all(unreachable(exc) for exc in self.errors):
            row["llm_unreachable"] = True  # no request got through: an outage, not the engine's answer (run again on resume)
            self.dead.append({"id": q["id"], "step": name})
        elif len(self.errors) < len(self.calls):  # a request succeeded: the endpoint is there
            self.dead.clear()
        row.update(wall_s=round(self.clock() - t0, 3), llm_calls=len(self.calls),
                   at=dt.datetime.now(TW).isoformat(timespec="seconds"))
        self.stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        self.stream.flush()
        os.fsync(self.stream.fileno())
        if "error" in row or row.get("llm_unreachable"):
            return None
        self.rows[key] = row
        return row

    def run(self, qs: list[dict], flow_only: bool = False, think: bool = False) -> None:
        if think:  # Gate-2 (2026-11-24): the think-mode row, one step per question, no reference
            for q in qs:
                self.do(q, "think", 8)
            return
        if flow_only:  # step 2 item 18: one row per question, nothing composed
            for q in qs:  # the chosen version first: it is the shipped path and the comparison's base
                self.do(q, "flow", 8)
            if os.environ.get("FLOW1_NO_REF") == "1":  # Update-1 (2026-11-23): the chosen version only
                return
            for q in qs:  # the reference needs the flow row's fact reply: without it it is not run (summary: not_run)
                if "fact" in self.rows.get((q["id"], "flow"), {}):
                    self.do(q, "flow2", 8)
            return
        for q in qs:  # phase 2: fact route, classifier, controller label, and the fact twin where it differs
            fact = self.do(q, "fact", 2)
            self.do(q, "class", 2)
            if fact:
                self.do(q, "ctrl", 2)
                if fact.get("twin"):
                    self.do(q, "think:fact", 2)
        for phase, q, name in plan(qs, self.rows)[0]:  # phases 3-7
            self.do(q, name, phase)


def complete1(engine, queries: list[dict], out: Path, deadline: float, clock=time.time) -> None:
    """Item 5: per phrasing the reranker's order of the pool of 50, the final context, the raw model output before
    the claim check, and the reply after it. One file per phrasing; a finished file is kept. Each phrasing is tried
    on its own: a failure writes an error record (a resume tries it again) and the next one runs."""
    out.mkdir(parents=True, exist_ok=True)
    saved = engine.ix.score, engine.retrieve_chunks, engine.call_llm
    score, chunks, call = saved
    seen: dict = {}

    def scored(question, hits):  # the reranker's own input: the chunks themselves, so the ids are theirs
        scores = score(question, hits)
        seen["pool"] = [{"base_rank": i, "chunk_id": c["chunk_id"], "score": x} for i, (c, x) in enumerate(zip(hits, scores), 1)]
        return scores

    def retrieve_chunks(question):
        seen["route"], seen["context_ids"], seen["passages"] = chunks(question)
        return seen["route"], seen["context_ids"], seen["passages"]

    def call_llm(question, messages, **kw):  # kw: the C row-number schema (DEXRAG_ROWNUM=1), passed on
        seen["messages"] = messages
        seen["raw"] = call(question, messages, **kw)
        return seen["raw"]

    engine.ix.score, engine.retrieve_chunks, engine.call_llm = scored, retrieve_chunks, call_llm
    try:
        for q in queries:
            path = out / f"{q['id']}.json"
            if clock() >= deadline or (path.exists() and "error" not in json.loads(path.read_text("utf-8"))):
                continue
            seen.clear()
            t0 = clock()
            try:
                reply = engine.ask(q["question"], mode="general")
                pool = seen.get("pool", [])
                record = {**q, "route": seen.get("route"), "rr_pool": pool,
                          "reranked": sorted(pool, key=lambda p: (-p["score"], p["base_rank"])),  # as retrieve.Reranked
                          "context_ids": seen.get("context_ids"), "passages": seen.get("passages"),
                          "messages": seen.get("messages"), "raw": seen.get("raw"), "reply": reply}
            except Exception as exc:  # one phrasing must not end the session before the matrix starts
                record = {**q, "error": f"{type(exc).__name__}: {exc}"[:500]}
                note(out.parent, f"Complete-1 {q['id']} failed ({record['error'][:150]}); a resume tries it again")
            atomic(path, {**record, "wall_s": round(clock() - t0, 3)})
    finally:
        engine.ix.score, engine.retrieve_chunks, engine.call_llm = saved


def verify(engine: Path, manifest: dict, allow: list[str], out: Path) -> list[str]:
    """Installed engine files against the packed commit, byte for byte. Returns the differences not allowed.
    Rows made with other engine files or another controller prompt are never resumed: refused before any write."""
    pinned = {"engine_sha256": hashlib.sha256(json.dumps(manifest["engine"], sort_keys=True).encode()).hexdigest(),
              "controller_b_sha256": manifest["packed"]["llm1_prompts/flow/controller.txt"]}
    old = json.loads((out / "provenance.json").read_text()) if (out / "provenance.json").exists() else {}
    if old and any(old.get(k) != v for k, v in pinned.items()):
        return [f"{out}: rows of another engine version or controller prompt (move the folder away to start again)"]
    differs = sorted(p for p, h in manifest["engine"].items() if (engine / p).is_file() and sha(engine / p) != h)
    index = {p: sha(engine / p) for p in INDEX_FILES if (engine / p).is_file()}
    if manifest.get("chunks_sha256") and index.get(INDEX_FILES[0]) != manifest["chunks_sha256"]:
        differs.append(INDEX_FILES[0])
    demo = engine / "demo_manifest.json"
    out.mkdir(parents=True, exist_ok=True)
    atomic(out / "provenance.json", {
        "commit": manifest["commit"], "commits": sorted({*old.get("commits", []), manifest["commit"]}), **pinned,
        "engine_files": manifest["engine"],
        "dirty": manifest["dirty"], "packed": manifest["packed"],
        "engine_root": str(engine), "engine_files_checked": len(manifest["engine"]), "differs": differs,
        "allowed": sorted(allow), "missing_on_host": sorted(p for p in manifest["engine"] if not (engine / p).is_file()),
        "index": index, "installed_pack": (engine / ".demo_pack").read_text().strip() if (engine / ".demo_pack").exists() else None,
        "installed_revision": json.loads(demo.read_text()).get("revision") if demo.exists() else None,
        "env": {k: v for k, v in os.environ.items() if k.startswith(("DEXRAG_", "DEMO_"))},
        **({"sets": old["sets"]} if "sets" in old else {})})  # record_sets compares them on a resume
    return sorted(set(differs) - set(allow))


def tracked(patterns) -> list[str]:
    names = subprocess.check_output(["git", "ls-files"], cwd=JOB, text=True).splitlines()
    return [n for n in names if not Path(n).name.startswith("test_") and any(
        n.count("/") == p.count("/") and fnmatch.fnmatchcase(n, p) for p in patterns)]


def pack(out: Path, allow_dirty: bool, demo_manifest: Path | None, index_proof: Path | None = None) -> None:
    """The job archive: this stage's code, the five question files, the six Complete-1 phrasings and the manifest
    that ties the run to a commit. No engine file, no index and no sealed file travels."""
    engine = tracked(ENGINE_FILES)
    paths = list(PACKED) + engine
    dirty = subprocess.check_output(["git", "status", "--porcelain", "--", *paths], cwd=JOB, text=True).splitlines()
    if dirty and not allow_dirty:
        raise SystemExit("REFUSED: commit these first (the run must be one recorded version):\n" + "\n".join(dirty))
    proof = index_proof or JOB / "gpu_job/demo_2997be4/index_proof.json"  # Update-1 (2026-11-23): the new corpus's proof
    if index_proof and not (proof.exists() and json.loads(proof.read_text()).get("candidate_chunks_sha256")):
        raise SystemExit(f"REFUSED: {proof} is missing or holds no candidate_chunks_sha256")
    manifest = {"commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=JOB, text=True).strip(),
                "dirty": dirty, "packed": {p: sha(JOB / p) for p in (*PACKED, COMPLETE1)},
                "engine": {p: sha(JOB / p) for p in engine},
                "chunks_sha256": json.loads(proof.read_text())["candidate_chunks_sha256"] if proof.exists() else None}
    if demo_manifest:  # what the installed pack holds: tells before the boot which --allow-diff the launch needs
        installed = json.loads(demo_manifest.read_text())["files"]
        print("differs from the installed pack:", sorted(p for p, h in manifest["engine"].items()
                                                         if p in installed and installed[p] != h) or "nothing")
    out.parent.mkdir(parents=True, exist_ok=True)
    atomic(out.with_suffix(".manifest.json"), manifest)
    with tarfile.open(out, "w:gz") as archive:
        for p in (*PACKED, COMPLETE1):
            archive.add(JOB / p, arcname=p, recursive=False)
        archive.add(out.with_suffix(".manifest.json"), arcname="flow1_manifest.json")
    print(f"{out} {out.stat().st_size} bytes sha256 {sha(out)} commit {manifest['commit'][:7]}"
          f"{' DIRTY' if dirty else ''}; engine files listed: {len(engine)}")


def session(engine, qs: list[dict], out: Path, deadline: float, clock=time.time, flow_only: bool = False,
            think: bool = False) -> dict:
    """Phase 1 (Complete-1), then phases 2-7; the summary is written however the run ends. flow_only (step 2):
    the single entry end to end (the chosen version), the reference controller beside it, nothing else."""
    out.mkdir(parents=True, exist_ok=True)
    if not flow_only or os.environ.get("FLOW1_COMPLETE1") == "1":  # Gate-2: also before the dev flow row
        try:
            complete1(engine, json.loads((JOB / COMPLETE1).read_text("utf-8")), out / "complete1", deadline, clock)
        except Exception as exc:  # whatever happens to the side measurement, the matrix runs
            note(out, f"Complete-1 not measured ({type(exc).__name__}: {exc}); the matrix runs")
    runner = Runner(engine, out, deadline, clock)
    try:
        runner.run(qs, flow_only, think)
    finally:
        runner.close()
        result = summary(qs, runner.rows, out, flow_only, think)
        print(f"matrix: {result['rows']} rows, not run {len(result['not_run'])}, cut {runner.cut}", flush=True)
    return result


# GPU run 1 S3 (2026-12-08): the reranker resident on the card with its peak work and its process's CUDA context
# (bf16 weights 2.9 GiB; LLM-1 latency r2 / DEMO rehearsal 2026-11-04: about 2.3-3 GiB more at rerank, 0.5 context)
RR_CARD_GIB = 7.0


def pool_util(tier: int, total_gib: float, rr_on_card: bool, driver_gib: float) -> tuple[float, float]:
    """(gpu_memory_utilization, pool GiB) that leave vLLM the pool of a `tier` GB card when bge-m3 runs on the CPU:
    the card less the driver, and less the reranker when it shares the card (llm1_host.tier_util also takes off
    RETRIEVAL_GIB, every retrieval model on the card)."""
    pool = min(tier * 1e9 / 2 ** 30, total_gib) - driver_gib - (RR_CARD_GIB if rr_on_card else 0.0)
    return round(pool / total_gib, 4), round(pool, 2)


def build_engine(engine_cls, scorer=None, env=os.environ):
    """The engine of a row, and what provenance records of its retrieval. FLOW1_ENC_DEVICE and FLOW1_RR_DEVICE unset:
    engine_cls(device="cuda"), unchanged. Either set (GPU run 1 S3 rows): bge-m3 and the colbert vectors on
    FLOW1_ENC_DEVICE (default cuda), the reranker built here on FLOW1_RR_DEVICE (default cuda) and handed in, so
    DemoEngine's CPU fallbacks to stored scores can never stand in for it; the chunk vector cache an earlier row wrote
    must be there and load (refused otherwise: on the CPU DemoEngine would fall back to stored vectors); on the CPU the
    colbert vectors and the query's are float32 (half-precision matmuls have no fast CPU path)."""
    enc_dev, rr_dev = env.get("FLOW1_ENC_DEVICE") or "", env.get("FLOW1_RR_DEVICE") or ""
    if not enc_dev and not rr_dev:
        return engine_cls(device="cuda"), {"enc_device": "cuda", "rr_device": "cuda"}
    enc_dev, rr_dev = enc_dev or "cuda", rr_dev or "cuda"
    if {enc_dev, rr_dev} - {"cpu", "cuda"}:
        raise SystemExit(f"REFUSED: FLOW1_ENC_DEVICE / FLOW1_RR_DEVICE are cpu or cuda, not {enc_dev!r} / {rr_dev!r}")
    import retrieve
    cache = retrieve.INDEX / "demo_m3_chunks.pt"
    if not cache.exists():
        raise SystemExit(f"REFUSED: {cache} is not there (an earlier row on the GPU writes it); stored vectors would stand in")
    if scorer is None:
        import gpu
        import mvp3_gpu
        scorer = gpu.scorer(mvp3_gpu.RR, rr_dev)
    engine = engine_cls(device=enc_dev, sc=scorer)
    if engine.colb_vecs is None or engine.sc is not scorer:
        raise SystemExit("REFUSED: the chunk vector cache did not load, or the reranker is not the one built here")
    if enc_dev == "cpu":
        engine.colb_vecs = [v.float() for v in engine.colb_vecs]
        enc = engine.enc
        engine.enc = lambda text: (lambda d, c: (d, c.float()))(*enc(text))
    import torch
    return engine, {"enc_device": enc_dev, "rr_device": rr_dev, "chunk_cache": "loaded",
                    "colbert_dtype": str(engine.colb_vecs[0].dtype) if engine.colb_vecs else None,
                    "torch_threads": torch.get_num_threads()}


def run(a) -> None:
    """Host: load the engine once, then the session."""
    os.environ["FLOW1_ENGINE"] = str(a.engine)
    sets = read_sets(a.sets) if a.sets else None
    if sets:  # before the engine loads: a missing or changed question file is refused at once
        questions(sets=sets)
        record_sets(a.out, sets)
    sys.path.insert(0, str(a.engine))
    if os.environ.get("DEXRAG_REASON") == "1" or os.environ.get("DEXRAG_GRAPH2_FACT") == "1":
        raise SystemExit("REFUSED: DEXRAG_REASON / DEXRAG_GRAPH2_FACT must be unset (the DEMO service environment)")
    import controller  # noqa: F401  (imports reason and mvp4 from the engine)
    import llm1_host
    from demo.server import DemoEngine
    engine, retrieval = build_engine(DemoEngine)
    if a.manifest:  # every engine module actually loaded is a file the manifest covers
        listed = json.loads(a.manifest.read_text())["engine"]
        files = [Path(m.__file__).resolve() for m in list(sys.modules.values()) if getattr(m, "__file__", None)]
        loaded = sorted({str(f.relative_to(a.engine)) for f in files if f.is_relative_to(a.engine)
                         and not f.is_relative_to(HERE) and not any(part.startswith(".venv") for part in f.parts)})
        if unlisted := [p for p in loaded if p not in listed]:
            raise SystemExit(f"REFUSED: engine modules outside the manifest: {unlisted}")
        prov = json.loads((a.out / "provenance.json").read_text())
        if sha(JOB / "llm1_prompts" / "flow" / "controller.txt") != prov["controller_b_sha256"]:
            raise SystemExit("REFUSED: controller_b.txt is not the packed one")
        atomic(a.out / "provenance.json", {**prov, "loaded_modules": loaded, "llm_model": engine.llm_model,
                                           "model_name": engine.model_name,
                                           "model_revision": llm1_host.MODELS.get(engine.model_name, {}).get("revision"),
                                           "hr_list_sha256": sha(a.engine / "hr_list.json"), "load_s": engine.load_s, "retrieval": retrieval})
    session(engine, questions(set(a.ids.split(",")) if a.ids else None, sets), a.out, a.deadline, flow_only=a.flow,
            think=a.think)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("run", "summary", "verify", "pack", "sets", "pool"))
    ap.add_argument("--out", type=Path)
    ap.add_argument("--engine", type=Path, default=JOB)
    ap.add_argument("--manifest", type=Path)
    ap.add_argument("--deadline")
    ap.add_argument("--ids")
    ap.add_argument("--flow", action="store_true", help="step 2: run only the single entry (flow = chosen, flow2 = reference)")
    ap.add_argument("--think", action="store_true", help="with --flow: step think = engine.ask(mode=\"think\") (Gate-2)")
    ap.add_argument("--allow-diff", action="append", default=[])
    ap.add_argument("--allow-dirty", action="store_true")
    ap.add_argument("--demo-manifest", type=Path)
    ap.add_argument("--index-proof", type=Path, help="pack: the index proof whose candidate_chunks_sha256 the host must hold")
    ap.add_argument("--sets", type=Path, help="question files of a sealed session: JSON [[name, path], ...] (with --flow)")
    ap.add_argument("--cap", type=int, help="sets: the session cap in minutes, refused when shorter than the estimate + 15")
    ap.add_argument("--tier", type=int, choices=(24, 32, 40, 48), help="pool: the card size in GB")
    ap.add_argument("--rr-on-card", action="store_true", help="pool: the reranker shares the card")
    a = ap.parse_args()
    a.engine = a.engine.resolve()
    if a.sets and a.cmd in ("run", "summary") and not a.flow:
        raise SystemExit("REFUSED: --sets is for the single-entry session (--flow)")
    if a.think and not a.flow:
        raise SystemExit("REFUSED: --think is a single-entry session row (--flow --think)")
    if a.cmd == "verify":
        if bad := verify(a.engine, json.loads(a.manifest.read_text()), a.allow_diff, a.out):
            raise SystemExit("REFUSED: the installed engine differs from the packed commit in:\n" + "\n".join(bad)
                             + "\n(--allow-diff PATH accepts a named difference and records it)")
        print("engine files equal the packed commit" + (f" except allowed {a.allow_diff}" if a.allow_diff else ""))
    elif a.cmd == "pool":
        if not a.tier:
            raise SystemExit("REFUSED: pool needs --tier")
        sys.path.insert(0, str(a.engine))
        import llm1_host
        util, gib = pool_util(a.tier, llm1_host.device_gb()["total"], a.rr_on_card, llm1_host.DRIVER_GIB)
        print(util, gib)
    elif a.cmd == "pack":
        pack(a.out.resolve(), a.allow_dirty, a.demo_manifest, a.index_proof)
    elif a.cmd == "sets":
        if not a.sets:
            raise SystemExit("REFUSED: sets needs --sets FILE")
        check_sets(read_sets(a.sets), a.cap)
    elif a.cmd == "summary":
        os.environ["FLOW1_ENGINE"] = str(a.engine)
        result = summary(questions(set(a.ids.split(",")) if a.ids else None, read_sets(a.sets) if a.sets else None),
                         read_rows(a.out / "matrix.jsonl"), a.out, a.flow, a.think)
        print(f"rows {result['rows']}, not run {len(result['not_run'])}, B capped {len(result.get('b_capped', []))}")
    else:
        a.deadline = float(a.deadline)
        run(a)


if __name__ == "__main__":
    main()
