"""Replay run2 reader calls in input order, without constructing a retrieval engine."""
import argparse
import hashlib
import json
import multiprocessing
import os
import re
import threading
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime
from functools import partial
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("DEXRAG_MVP", "3")
from eval.run2 import assemble
from demo.server import DemoEngine
import flow
import infer_scope
import mvp4
import scope

INDEX = Path("/data/tmp/dx/cand3")
FLAGS = dict(DEXRAG_ROWPRINT="0", DEXRAG_ROWNUM="0", DEXRAG_TRUTH1="0",
             DEXRAG_ONESERIES="1", DEXRAG_S1="1")


class CompletionError(RuntimeError):
    """RuntimeError crosses the S1 fallback without becoming a clarification."""
    def __init__(self, status):
        super().__init__(status)
        self.status = status


def checked_content(raw):
    try:
        if isinstance(raw, str) and isinstance(json.loads(raw), dict):
            return raw
    except ValueError:
        pass
    raise CompletionError("parse_error")


def complete(base_url, *, extra_body, **payload):
    # OpenAI extra_body fields go at the top level of the HTTP body.
    headers = {"Content-Type": "application/json"}
    if key := os.getenv("OPENAI_API_KEY"):
        headers["Authorization"] = f"Bearer {key}"
    request = urllib.request.Request(base_url.rstrip("/") + "/chat/completions",
                                     json.dumps(payload | extra_body).encode(), headers)
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            choice = json.loads(response.read())["choices"][0]
            if not isinstance(choice, dict):
                raise CompletionError("parse_error")
            if choice.get("finish_reason") == "length":
                raise CompletionError("truncated")
            return choice["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise CompletionError("parse_error") from exc
    except urllib.error.HTTPError as exc:
        if exc.code == 400 and re.search(rb"context length|max_model_len|context_length_exceeded|maximum context",
                                         exc.read(), re.I):
            raise ContextLimit("context length exceeded") from exc
        raise


class ContextLimit(RuntimeError):
    pass


def run2_values(question, claims, passages):
    """78602c3f infer_scope.s1_reply compared checked claim texts before cand3 changed s1_values."""
    return {group: frozenset().union(*(infer_scope.s1_tokens(c["text"]) for c in group_claims))
            for group, group_claims in claims.items()}


def read_fact(question, trace, passages, titles, model, call):
    """Inject the saved retrieval outputs at the boundaries of _ask_fact."""
    route, gate = trace["route"], trace["gate"]
    saved = (route, trace["chunk_ids"], passages)
    one = gate == "one_series"
    s1 = "s1" in trace
    inferred = trace["searched"] is not None
    initial = ([], [], []) if one or inferred else saved
    engine = SimpleNamespace(lock=threading.Lock(), titles=titles, replay=None, llm_model=model,
                             call_llm=call, chunks=(), retrieve_chunks=lambda q: initial,
                             retrieve_chunks_for_products=lambda q, products: saved)
    # S1 saves its final gate, not the original reason for entering S1.
    decision = dict(scope=None if s1 else "+".join(route), families=route, passages=passages,
                    gate=infer_scope.S1_GATES[0] if s1 else gate, searched=trace["searched"])
    groups = list(dict.fromkeys(scope.passage_scope(p) for p in passages)) if s1 else []
    with patch.dict(os.environ, FLAGS), \
         patch.object(mvp4, "titles", lambda: titles), \
         patch.object(infer_scope, "one_series", lambda *_: route[0] if one else None), \
         patch.object(infer_scope, "s1_values", run2_values), \
         patch.object(infer_scope, "infer", lambda *_: decision), \
         patch.object(infer_scope, "s1_passages", lambda *_: (passages, groups)):
        fact = DemoEngine._ask_fact(engine, question)
    if s1:
        fact["trace"]["s1"]["searched_groups"] = trace["s1"]["searched_groups"]
    return fact


def finish(row, question, fact):
    ctl = row["reply"]["flow"]
    if ctl["next"] not in flow.FURTHER:
        return flow.ask(None, question, fact=fact, ctl=ctl)
    # If the further step won, flow.ask can decide again with its saved answer.
    # Otherwise the archive can only establish whether keeping fact is still valid.
    old = row["reply"]
    if "fact" in old:
        further = {k: v for k, v in old.items() if k not in ("fact", "flow")}
        with patch.object(flow.reason, "ask_live", lambda *_a, **_kw: further):
            return flow.ask(None, question, fact=fact, ctl=ctl)
    if assemble.final_reply(question, row, fact, row["fact"]["status"]) is None:
        raise ValueError("unrecorded further reply")
    return fact | {"flow": ctl}


def run_row(row, question, chunks, endpoint, model, think, fact_max_tokens=mvp4.MAX_TOKENS,
            s1_max_tokens=infer_scope.S1_MAX_TOKENS, titles=None):
    start = time.perf_counter()
    trace = row["fact"]["trace"]
    passages, missing = [], []
    ids = trace["chunk_ids"]
    # Run2 widens retrieved hits together, before inserting Lookup rows. The
    # saved trace contains only the first ID of each joined passage.
    hits = [cid for cid in ids if not cid.startswith("L") and cid in chunks]
    with patch.object(mvp4, "TWIN", False), patch.object(mvp4, "SIBLING", True):
        widened = dict(zip(hits, mvp4.widen(hits, chunks), strict=True))
    for cid in ids:
        try:
            passages.append(mvp4.passage(widened.get(cid, cid), chunks))
        except (KeyError, StopIteration):
            missing.append(cid)
    if missing:
        return {"id": row["id"], "missing": missing}
    digest = None

    def call(q, messages, schema=None, max_tokens=None):
        nonlocal digest
        encoded = json.dumps(messages, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256(encoded.encode()).hexdigest()
        if endpoint is None:
            return checked_content(trace["llm_raw"])
        extra = {"chat_template_kwargs": {"enable_thinking": think == "on"}}
        fmt = {"type": "json_schema", "json_schema": {"name": "claims", "schema": schema or mvp4.SCHEMA}}
        try:
            raw = endpoint(model=model, messages=messages, temperature=0, seed=0, extra_body=extra,
                           max_tokens=s1_max_tokens if max_tokens is not None else fact_max_tokens,
                           response_format=fmt)
            return checked_content(raw)
        except (OSError, ValueError) as exc:
            # _ask_fact otherwise converts S1 HTTP errors into ordinary clarifications.
            raise RuntimeError(str(exc)) from exc

    titles = titles or {c["doc_id"]: c["title"] for c in chunks.values()}
    fact = read_fact(question, trace, passages, titles, model, call)
    if fact["trace"]["chunk_ids"] != trace["chunk_ids"] or bool(digest) != ("llm_raw" in trace):
        raise ValueError("reader path differs from archive")
    with patch.dict(os.environ, FLAGS):
        reply = finish(row, question, fact)
    elapsed = round(time.perf_counter() - start, 4)
    reply["timings"] = dict(reply["timings"], total_s=elapsed, controller_s=0, fact_s=fact["timings"]["total_s"])
    return dict(row, fact=fact, reply=reply, replay_model=model, think=think, prompt_sha256=digest,
                wall_s=elapsed, llm_calls=int(endpoint is not None and digest is not None),
                at=datetime.now().astimezone().isoformat(timespec="seconds"))


def parse_ids(value):
    if value is None:
        return None
    if "," not in value and Path(value).is_file():
        value = Path(value).read_text(encoding="utf-8")
    return set(re.split(r"[,\s]+", value.strip())) - {""}


def replay_one(row):
    # Workers inherit the index and all temporary module patches via fork.
    # Threads would share read_fact's per-question patches.
    args, qs, chunks, endpoint, titles = _context
    if args.deadline is not None and time.time() >= args.deadline:
        return {"status": "not_run"}
    try:
        model = row["fact"]["model"] if args.dry_check else args.model
        result = run_row(row, qs[row["id"]], chunks, endpoint, model, args.think,
                         args.fact_max_tokens, args.s1_max_tokens, titles)
    except CompletionError as exc:
        result = {"error": str(exc), "status": exc.status}
    except ContextLimit as exc:
        result = {"error": str(exc), "context_limit": True}
    except (KeyError, IndexError, ValueError, RuntimeError, TypeError) as exc:
        result = {"error": repr(exc)}
    if args.deadline is not None and time.time() >= args.deadline:
        return {"status": "not_run"}
    return result


def ordered(rows, context):
    global _context
    _context = context
    args = context[0]
    try:
        if args.deadline is not None and time.time() >= args.deadline:
            for _ in rows:
                yield {"status": "not_run"}
            return
        if args.concurrency == 1 and args.deadline is None:
            yield from map(replay_one, rows)
            return
        with multiprocessing.get_context("fork").Pool(args.concurrency) as pool:
            jobs = [pool.apply_async(replay_one, (row,)) for row in rows]
            for job in jobs:
                try:
                    yield job.get(max(0, args.deadline - time.time()) if args.deadline is not None else None)
                except multiprocessing.TimeoutError:
                    yield {"status": "not_run"}
    finally:
        _context = None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix", nargs="+", action="extend", type=Path, required=True)
    parser.add_argument("--ids")
    parser.add_argument("--questions", type=Path)
    parser.add_argument("--deadline", type=int)
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--base-url")
    parser.add_argument("--model")
    parser.add_argument("--think", choices=("on", "off"), required=True)
    parser.add_argument("--fact-max-tokens", type=int, default=mvp4.MAX_TOKENS)
    parser.add_argument("--s1-max-tokens", type=int, default=infer_scope.S1_MAX_TOKENS)
    parser.add_argument("--dry-check", action="store_true")
    parser.add_argument("--index-root", type=Path, default=INDEX)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.concurrency < 1:
        parser.error("--concurrency must be positive")
    if not args.dry_check and not (args.base_url and args.model):
        parser.error("live replay requires --base-url and --model")
    if min(args.fact_max_tokens, args.s1_max_tokens) < 1:
        parser.error("--fact-max-tokens and --s1-max-tokens must be positive")
    if not (args.index_root / "index/lookup_v3.jsonl").is_file():
        parser.error("lookup index absent")
    ids = parse_ids(args.ids)
    qs = assemble.questions([args.questions] if args.questions else [assemble.ROOT / p for p in assemble.QUESTION_FILES])
    endpoint = None if args.dry_check else partial(complete, args.base_url)
    args.out.mkdir(parents=True, exist_ok=True)
    stats = defaultdict(Counter)
    seen = set()
    with assemble.other_index(args.index_root) as chunks, \
         patch.object(assemble.retrieve.benchmark, "CHUNKS", args.index_root / "index_mvp3/chunks.jsonl"), \
         (args.out / "matrix.jsonl").open("x", encoding="utf-8") as out, \
         (args.out / "issues.jsonl").open("x", encoding="utf-8") as issues:
        titles = {c["doc_id"]: c["title"] for c in chunks.values()}
        selected = [(path, row) for path in args.matrix
                    for line in path.read_text("utf-8").splitlines() if line.strip()
                    for row in [json.loads(infer_scope.as_now(line))] if ids is None or row["id"] in ids]
        results = ordered((row for _, row in selected), (args, qs, chunks, endpoint, titles))
        for (path, row), result in zip(selected, results, strict=True):
            key = row["id"]
            seen.add(key)
            counts = stats[path.parent.name]
            counts["total"] += 1
            reader = "llm_raw" in row["fact"]["trace"]
            counts["reader"] += int(reader)
            info = {"id": key, "matrix": str(path)}
            if "error" in result or result.get("status") == "not_run":
                if result.get("status") in ("truncated", "parse_error"):
                    counts[result["status"]] += 1
                if result.get("context_limit"):
                    counts["context_errors"] += 1
                counts["errors" if "error" in result else "not_run"] += 1
                print(json.dumps(info | result), file=issues, flush=True)
                continue
            if "missing" in result:
                counts["missing"] += 1
                print(json.dumps(info | result), file=issues, flush=True)
                continue
            print(json.dumps(result, ensure_ascii=False), file=out, flush=True)
            if args.dry_check:
                matches = {k: result[k]["reply"] == row[k]["reply"] for k in ("fact", "reply")}
                counts["exact"] += int(matches["reply"])
                counts["reader_exact"] += int(reader and matches["reply"])
                counts["fact_exact"] += int(reader and matches["fact"])
                if not all(matches.values()):
                    detail = {"gate": result["fact"]["trace"]["gate"],
                              "dropped": result["fact"]["trace"]["dropped"]}
                    print(json.dumps(info | matches | detail, ensure_ascii=False), file=issues)
    total = Counter()
    for group in stats.values():
        total.update(group)
    stats["ALL"] = total
    for counts in stats.values():
        counts.setdefault("missing", 0)
        counts.setdefault("errors", 0)
        counts.setdefault("truncated", 0)
        counts.setdefault("parse_error", 0)
        if args.dry_check:
            for metric, denominator in (("exact", "total"), ("reader_exact", "reader")):
                n = counts[denominator]
                counts[metric + "_pct"] = round(100 * counts[metric] / n, 3) if n else None
    report = json.dumps(stats, indent=2)
    (args.out / "summary.json").write_text(report + "\n", encoding="utf-8")
    print(report)
    if not seen or (ids and ids - seen) or stats["ALL"]["errors"]:
        raise SystemExit(f"Check issues.jsonl and selection. Unmatched ids: {(ids or set()) - seen}")


if __name__ == "__main__":
    main()
