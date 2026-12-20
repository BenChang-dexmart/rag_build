"""B6 input: the two model lanes of the fused order, computed on CPU for the development questions that name no product.

  python3 eval/v1fast/cpu_scores.py [--out eval/v1fast/cpu_scores.jsonl]     resumable: one line per chunk

The same encoder and the same formulas as demo/server.py (_retrieve_routed_chunks): bge-m3 fp32 (llm1_host.m3_live),
dense = cosine of the CLS vectors, colbert = mean over the question tokens of the best chunk token, float16 products,
rounded to 6 digits. The GPU host computes the same numbers on CUDA; `pool.py numerics` compares these with the GPU
scores stored in index_mvp3/embeddings. All questions are scored against a chunk while its token vectors are in
memory: the vectors of all 1842 chunks do not fit in this machine's 6 GB.

Line 1: {"questions": [[id, question], ...], "corpus": hash}; then {"k": chunk key, "d": [...], "c": [...]} per chunk."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ENV = {"DEXRAG_MVP": "3", "DEXRAG_TWIN": "0", "DEXRAG_ROUTE": "rule", "HF_HUB_OFFLINE": "1"}  # the service's
if __name__ == "__main__":  # an import (a test) leaves the process's environment alone
    os.environ.update(ENV, CUDA_VISIBLE_DEVICES="")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]

SETS = ("eval/mvp3_dev.jsonl", "eval/reason1/ai_dev.jsonl", "eval/reason1/sheet_dev.jsonl", "eval/graph1/dev_g3.jsonl",
        "eval/graph1/dev_g4.jsonl", "eval/graph1/dev_g5.jsonl", "eval/proto/dev_proto.jsonl", "eval/proto/dev_neg.jsonl",
        "eval/overlap/dev_overlap.jsonl", "eval/table/dev_table.jsonl", "eval/sel/dev_sel.jsonl",
        "eval/sibling/dev_sibling.jsonl", "eval/sibling2/dev_sibling2.jsonl", "eval/unstated/dev_unstated.jsonl",
        "eval/layout/dev_layout.jsonl", "eval/noprod/dev_noprod.jsonl", "eval/scope/dev_scope.jsonl",
        "eval/default/dev_default.jsonl", "eval/cond/dev_cond.jsonl", "eval/rowq/dev_rowq.jsonl", "eval/rowq/dev_list.jsonl")


def dev_questions() -> dict[str, str]:
    """id -> question of the firmware development sets; two texts under one id are refused."""
    out: dict[str, str] = {}
    for rel in SETS:
        if not (ROOT / rel).exists():  # a host pack may carry fewer sets
            print("not in this tree, left out:", rel, file=sys.stderr)
            continue
        for line in (ROOT / rel).read_text("utf-8").splitlines():
            if line.strip():
                q = json.loads(line)
                if out.setdefault(q["id"], q["question"]) != q["question"]:
                    raise SystemExit(f"{q['id']}: two question texts")
    return out


def unnamed(questions: dict[str, str]) -> dict[str, str]:
    """The questions _ask_fact sends to infer_scope.infer: no route, no FT-3a ask-back, no W2 family."""
    import infer_scope
    import retrieve
    import scope
    import series_check
    chunks, rule, out = retrieve.load_chunks(), retrieve.Analyzer(retrieve.DEFAULT), {}
    for i, q in questions.items():
        route = rule.route(q)
        if route:
            continue
        v = None if scope.named(q, route) else series_check.verdict(q)
        if (v and v["differs"]) or infer_scope.one_series(q, chunks):
            continue
        out[i] = q
    return out


def main(out: Path) -> None:
    import torch
    import llm1_host
    import retrieve
    torch.set_num_threads(10)
    chunks, qs = retrieve.load_chunks(), list(unnamed(dev_questions()).items())
    head = {"questions": [list(x) for x in qs], "corpus": retrieve.corpus_hash(chunks)}
    done = set()
    if out.exists():
        lines = out.read_text("utf-8").splitlines(keepends=True)
        if json.loads(lines[0]) != head:
            raise SystemExit(f"{out}: other questions or corpus; remove it to start again")
        if not lines[-1].endswith("\n"):  # the process was stopped inside a write
            lines.pop()
            out.write_text("".join(lines), "utf-8")
        done = {json.loads(x)["k"] for x in lines[1:]}
    else:
        out.write_text(json.dumps(head, ensure_ascii=False) + "\n", "utf-8")
    enc = llm1_host.m3_live("cpu")
    unit = lambda v: torch.nn.functional.normalize(torch.tensor(v, dtype=torch.float64), dim=-1)  # noqa: E731
    qd, qc = [], []
    for _, q in qs:
        d, c = enc(q)
        qd.append(unit(d))
        qc.append(c.float())
    QD, QC, sizes = torch.stack(qd), torch.cat(qc), [len(c) for c in qc]
    print("questions", len(qs), "chunks", len(chunks), "done", len(done), flush=True)
    with out.open("a", encoding="utf-8") as f:
        for n, c in enumerate(sorted(chunks, key=lambda c: len(c["text"])), 1):
            text = retrieve.prefix_text(c, c["text"])
            k = retrieve.emb_key("document", text)
            if k in done:
                continue
            done.add(k)
            d, v = enc(text)
            best = (QC @ v.float().T).half().float().amax(-1)
            f.write(json.dumps({"k": k, "d": [round(x, 9) for x in (QD @ unit(d)).tolist()],
                                "c": [round(float(x.mean()), 6) for x in best.split(sizes)]}) + "\n")
            f.flush()
            if n % 50 == 0:
                print(n, flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE / "cpu_scores.jsonl")
    main(ap.parse_args().out)
