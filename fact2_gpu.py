#!/usr/bin/env python3
"""C1 host helpers. Public stdout is counts only; requests/replies remain in the job.

The CPU-only `twin-count` command reads public dev stored requests. All other
commands are invoked by gpu_fact2.sh on the host, never by the local dry run.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import os
from pathlib import Path
import sys
import time

MODEL = "qwen3.6-27b-int4"
STAGES = ("twin0/dev", "twin0/hw1", "twin0/f2", "twin0/live",
          "twin1/dev", "twin1/hw1", "twin1/f2")


def preflight(root, port, vllm_port):
    """Check isolation before any output/model operation; no DEMO files are opened."""
    demo = Path("/home/ubuntu/rag")
    root = root.resolve()
    if root.is_relative_to(demo) or demo.is_relative_to(root):
        raise SystemExit("fact2 refused: use a separate job directory, e.g. /home/ubuntu/fact2-c1")
    # A dereferenced pack has no links. Reject links that could redirect writes or
    # imports into the installed DEMO (including nested output/index links).
    if any(p.is_symlink() for p in root.rglob("*")):
        raise SystemExit("fact2 refused: unpack a regular-file archive into a fresh job directory (no symlinks)")
    if port == vllm_port or 8800 in (port, vllm_port) or not all(1024 <= p <= 65535 for p in (port, vllm_port)):
        raise SystemExit("fact2 refused: use distinct unprivileged ports other than DEMO port 8800")
    import socket
    for p in (port, vllm_port):
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", p))
            except OSError:
                raise SystemExit("fact2 refused: a C1 server port is already in use") from None


def rows(path):
    return [json.loads(s) for s in Path(path).read_text("utf-8").splitlines() if s.strip()]


def emit(path, values):
    with Path(path).open("x", encoding="utf-8") as f:
        for value in values:
            f.write(json.dumps(value, ensure_ascii=False) + "\n")


def counts(values):
    return {"n": len(values), "statuses": dict(collections.Counter(r["status"] for r in values))}


def topk(row):
    # Historical requests have exactly ten retrieved passages, after optional lookup
    # prepending and sibling joining. New requests retain the actual pre-expansion list.
    return row.get("topk_ids", [c.split("+")[0] for c in row.get("chunk_ids") or []
                                if not c.startswith("L")][:10])


def compare(left, right):
    a, b = ({r["id"]: topk(r) for r in rs} for rs in (left, right))
    keys = sorted(a.keys() & b.keys())
    routed = [k for k in keys if a[k] and b[k]]
    return {"common": len(keys), "routed_both": len(routed),
            "same_set": sum(set(a[k]) == set(b[k]) for k in routed),
            "same_order": sum(a[k] == b[k] for k in routed)}


def twin_count(paths):
    import mvp4 as m
    by = {c["chunk_id"]: c for c in m.retrieve.load_chunks()}
    dev = {q["id"] for q in m.m3.dev()}
    reports = []
    for path in paths:
        found = {}
        selected = []
        for row in rows(path):
            _, qid, k = row["key"].split("|")
            if qid not in dev or k != "k10":
                continue
            selected.append(qid)
            extra = m.twins(row["chunk_ids"], by)
            if extra:
                found[qid] = extra
        report = {"file": str(path), "dev_questions": len(dev), "stored_questions": len(set(selected)),
                  "questions_with_extra": len(found), "extra_chunks": sum(map(len, found.values())),
                  "ids": sorted(found), "chunks_by_id": dict(sorted(found.items()))}
        reports.append(report)
    print(json.dumps(reports, ensure_ascii=False, indent=2))


def prepare(qfile, work):
    import mvp4 as m
    m.requests(rows(qfile), work / "requests.jsonl", models=(MODEL,), ks=(10,))


def render(qfile, work):
    import mvp4 as m
    reqs = {r["key"]: r for r in rows(work / "requests.jsonl")}
    outputs = {r["key"]: r for r in rows(work / "llm" / (MODEL + ".jsonl"))}
    if reqs.keys() != outputs.keys():
        raise ValueError("incomplete outputs")
    by = {c["chunk_id"]: c for c in m.retrieve.load_chunks()}
    answers = []
    for q in rows(qfile):
        key = f"{MODEL}|{q['id']}|k10"
        request = reqs.get(key)
        chunks = [m.passage(c, by) for c in request["chunk_ids"]] if request else None
        answers.append({"id": q["id"], "model": MODEL, "k": 10,
                        "chunk_ids": request["chunk_ids"] if request else None,
                        "topk_ids": request["topk_ids"] if request else [],
                        **m.answer(q, outputs.get(key), chunks)})
    emit(work / "answers.jsonl", answers)
    print("fact2 batch " + json.dumps(counts(answers)), flush=True)


def serve(port):
    """Use the real demo handler and fact engine; capture retrieval before widening.

    Instrumentation adds trace fields to the HTTP result, without replacing retrieval,
    generation, check, render, or the /ask handler. Only one client request is in flight.
    """
    from demo.server import DemoEngine, create_server
    engine = DemoEngine(device="cuda")
    search, ask = engine.ix.search, engine.ask
    trace = []

    def traced_search(question, k):
        hits = search(question, k)
        trace[:] = [c["chunk_id"] for _, c in hits]
        return hits

    def traced_ask(question, mode=None):
        if mode != "general" or os.environ.get("DEXRAG_REASON"):
            raise ValueError("fact mode required")
        trace.clear()
        result = ask(question, mode=mode)
        return result | {"topk_ids": list(trace)}

    engine.ix.search, engine.ask = traced_search, traced_ask
    server = create_server("127.0.0.1", port, engine)
    print("fact2 live ready", flush=True)
    server.serve_forever()


def live(qfile, work, port, end):
    import urllib.request
    output = work / "answers.jsonl"
    # No retries or resume: even a failed/partial first F2 pass must remain visible.
    with output.open("x", encoding="utf-8") as f:
        for q in rows(qfile):
            remaining = end - time.time()
            if remaining <= 0:
                raise TimeoutError("deadline")
            payload = json.dumps({"question": q["question"], "mode": "general"}).encode()
            request = urllib.request.Request(f"http://127.0.0.1:{port}/ask", data=payload,
                                             headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(request, timeout=remaining) as response:
                    result = json.load(response)
                if not isinstance(result, dict) or result.get("status") not in ("answer", "abstain", "clarify"):
                    raise ValueError("invalid live response")
            except Exception as error:
                # Error messages/bodies can contain sealed text. Keep only the class;
                # this question has had its single attempt, so continue without retry.
                result = {"status": "error", "error_class": type(error).__name__}
            f.write(json.dumps({"id": q["id"], **result}, ensure_ascii=False) + "\n")
            f.flush()
    print("fact2 live " + json.dumps(counts(rows(output))), flush=True)


def summary(work):
    result = {"model": MODEL, "tier": 40, "max_model_len": 24576,
              "official_F2": "twin0/f2", "comparison_F2": "twin1/f2", "stages": {}}
    for name in STAGES:
        part = work / name
        complete = (part / "COMPLETE").exists()
        result["stages"][name] = {"state": "complete" if complete else
                                  "incomplete" if part.exists() else "not_started"}
        if (part / "answers.jsonl").exists():
            result["stages"][name].update(counts(rows(part / "answers.jsonl")))
    for twin in (0, 1):
        if result["stages"][f"twin{twin}/dev"]["state"] == "complete":
            result[f"twin{twin}_dev_vs_hw1_top10"] = compare(rows(work / f"twin{twin}/dev/answers.jsonl"),
                                                              rows("baseline/dev_hw1_int4_answers.jsonl"))
    if all(result["stages"][n]["state"] == "complete" for n in ("twin0/f2", "twin0/live")):
        result["F2_live_vs_batch_top10"] = compare(rows(work / "twin0/live/answers.jsonl"),
                                                   rows(work / "twin0/f2/answers.jsonl"))
    result["judging"] = "answered correctness and errors await independent judges"
    # A deadline during an update leaves the last complete summary readable.
    pending = work / "summary.json.tmp"
    pending.write_text(json.dumps(result, indent=2) + "\n")
    pending.replace(work / "summary.json")
    print("fact2 summary " + json.dumps(result), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cmd", choices=("twin-count", "prepare", "render", "serve", "live", "summary", "preflight"))
    ap.add_argument("--requests", type=Path, nargs="+")
    ap.add_argument("--questions", type=Path)
    ap.add_argument("--work", type=Path)
    ap.add_argument("--port", type=int, default=8801)
    ap.add_argument("--vllm-port", type=int, default=8001)
    ap.add_argument("--deadline")
    a = ap.parse_args()
    if a.cmd == "twin-count":
        twin_count(a.requests)
    elif a.cmd == "prepare":
        prepare(a.questions, a.work)
    elif a.cmd == "render":
        render(a.questions, a.work)
    elif a.cmd == "serve":
        serve(a.port)
    elif a.cmd == "live":
        live(a.questions, a.work, a.port, datetime.datetime.fromisoformat(a.deadline).timestamp())
    elif a.cmd == "summary":
        summary(a.work)
    elif a.cmd == "preflight":
        preflight(Path.cwd(), a.port, a.vllm_port)


if __name__ == "__main__":
    # Library/runtime errors can embed sealed texts. Only a fixed message reaches logs.
    try:
        main()
    except Exception:
        print("fact2 failed", file=sys.stderr, flush=True)
        sys.exit(1)
