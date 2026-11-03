#!/usr/bin/env python3
"""DEMO-1 item 5: dev parity check of live T48 + replay LLM vs MVP4_dev_run12_answers.jsonl."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("DEXRAG_MVP", "3")
os.environ.setdefault("HF_HUB_OFFLINE", "1")

from demo.server import DEMO_DIR, DemoEngine, mvp3_gpu, mvp4  # noqa: E402

PARITY_RESULT = DEMO_DIR / "parity_result.json"
RUN12_ANSWERS = ROOT / "eval" / "results" / "MVP4_dev_run12_answers.jsonl"


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


def run_parity(
    device: str = "cpu",
    model_name: str = "qwen3.6-27b",
    replay_path: Path | None = None,
    requests_path: Path | None = None,
) -> dict:
    if replay_path is None:
        replay_path = mvp4.OUT / f"{model_name}.jsonl"
    engine = DemoEngine(device=device, replay=replay_path, model_name=model_name)

    reqs = {
        r["key"]: r["chunk_ids"]
        for r in _load_jsonl(requests_path or mvp4.REQ)
        if r.get("key", "").startswith(f"{model_name}|")
    }
    run12 = {r["id"]: r for r in _load_jsonl(RUN12_ANSWERS)}
    dev_qs = mvp3_gpu.dev()

    chunk_diff_ids: list[str] = []
    live_ids: dict[str, list[str]] = {}  # differing questions only: the live list, for diagnosis
    reply_diff_ids: list[str] = []
    status_diff_ids: list[str] = []
    routed_n = 0
    routed_chunks_ok = 0

    for q in dev_qs:
        qid = q["id"]
        question = q["question"]
        route, ids, passages = engine.retrieve_chunks(question)
        if not route:
            ans = mvp4.answer({"id": "live", "question": question}, None, None)
        else:
            messages = mvp4.messages(question, passages)
            llm_text = engine.call_llm(question, messages)
            ans = mvp4.answer({"id": "live", "question": question}, {"text": llm_text}, passages)

        key = f"{model_name}|{qid}|k10"
        want_ids = reqs.get(key, [])
        if route:
            routed_n += 1
            if ids == want_ids:
                routed_chunks_ok += 1
        if ids != want_ids:
            chunk_diff_ids.append(qid)
            live_ids[qid] = ids

        want_ans = run12[qid]
        if ans["reply"] != want_ans["reply"]:
            reply_diff_ids.append(qid)
        if ans["status"] != want_ans["status"]:
            status_diff_ids.append(qid)

    total = len(dev_qs)
    chunks_ok = total - len(chunk_diff_ids)
    replies_ok = total - len(reply_diff_ids)
    rate_all = round(chunks_ok / total, 4) if total else 0.0
    rate_routed = round(routed_chunks_ok / routed_n, 4) if routed_n else 0.0

    out = {
        "model": model_name,
        "device": device,
        "questions": total,
        "routed_questions": routed_n,
        "chunks_identical": chunks_ok,
        "chunks_identical_rate": rate_all,
        "routed_chunks_identical": routed_chunks_ok,
        "routed_chunks_identical_rate": rate_routed,
        "target_rate": 0.95,
        "target_met": rate_all >= 0.95 and rate_routed >= 0.95,
        "chunk_diff_ids": chunk_diff_ids,
        "chunk_diff_same_set": sum(set(live_ids[i]) == set(reqs.get(f"{model_name}|{i}|k10", [])) for i in live_ids),
        "live_chunk_ids": live_ids,
        "replies_identical": replies_ok,
        "reply_diff_ids": reply_diff_ids,
        "status_diff_ids": status_diff_ids,
    }
    PARITY_RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"parity: {chunks_ok}/{total} chunk lists identical ({rate_all:.4f}), "
        f"{replies_ok}/{total} replies identical; "
        f"chunk_diff_ids={chunk_diff_ids} reply_diff_ids={reply_diff_ids}",
        flush=True,
    )
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="DEMO-1 dev parity check")
    ap.add_argument("--device", choices=("cuda", "cpu"), default="cpu")
    ap.add_argument("--model", default="qwen3.6-27b")
    ap.add_argument("--replay", default=None, metavar="FILE")
    ap.add_argument("--requests", default=None, metavar="FILE", help="stored dev requests (default mvp4.REQ)")
    args = ap.parse_args(argv)
    run_parity(
        device=args.device,
        model_name=args.model,
        replay_path=Path(args.replay) if args.replay else None,
        requests_path=Path(args.requests) if args.requests else None,
    )


if __name__ == "__main__":
    main()
