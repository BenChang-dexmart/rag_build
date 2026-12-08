"""S1 C6 (spec_s1_gate.md, F13): the size of the item-2 request and an ESTIMATE of the fact-question p95 with S1 on.
Nothing here ran on the host; every number below is derived from pre1 timings (gpu_job/pre1, 48 GB host, Qwen3.6-27B
int4) and the CPU proxy passages of probe.py groups. Token counts use the Qwen3 tokenizer of Qwen3-Embedding-0.6B
(hf-cache; same vocabulary family as the served model, not the served model's own file): an estimate.

Model of the time of one item-2 question:
  retrieval = its recorded pre1 retrieval_s (the all-family search infer() already runs)
            + calls x one routed retrieval (pre1 routed retrieval_s, p50 and p95 per call)
  llm       = a + b * prompt_tokens + c * output_claims, least squares on the 511 pre1 fact rows (prompt rebuilt from
              trace.chunk_ids with mvp4.messages; claims = kept + dropped)
  claims    = typical: the number of product families the question's gold lists (>= 1); worst: maxItems (the groups)
The other fact rows keep their pre1 total. p95 over the 511 fact rows, as pre1's fact.timings.total_s.

  python3 eval/s1_gate/c6_estimate.py [groups.json] [k] > eval/s1_gate/c6_estimate.out"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
os.environ.setdefault("DEXRAG_MVP", "3")
import mvp4  # noqa: E402
import qs  # noqa: E402
import retrieve  # noqa: E402
import infer_scope  # noqa: E402
from tokenizers import Tokenizer  # noqa: E402

TOK = Tokenizer.from_file(next(Path("/data/hf-cache/hub/models--Qwen--Qwen3-Embedding-0.6B/snapshots").glob("*/tokenizer.json")).as_posix())


def ntok(messages: list[dict]) -> int:
    return sum(len(TOK.encode(m["content"]).ids) for m in messages)


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))]


def lstsq(X, y):
    """Normal equations for 3 unknowns (no numpy needed)."""
    n = len(X[0])
    A = [[sum(r[i] * r[j] for r in X) for j in range(n)] for i in range(n)]
    b = [sum(r[i] * t for r, t in zip(X, y)) for i in range(n)]
    for i in range(n):  # Gauss-Jordan
        piv = A[i][i]
        A[i], b[i] = [v / piv for v in A[i]], b[i] / piv
        for j in range(n):
            if j != i:
                f = A[j][i]
                A[j], b[j] = [u - f * v for u, v in zip(A[j], A[i])], b[j] - f * b[i]
    return b


def main(groups_path: Path, k: str) -> None:
    rows = qs.pre1_rows()
    fact = {i: r for i, r in rows.items() if r["set"] != "dev_sel" and not i.startswith("rd-")}
    questions = {q["id"]: q for q in qs.questions()}
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    X, y = [], []
    for i, r in fact.items():
        f = r["fact"]
        if not f["timings"]["llm_s"] or not f["trace"]["chunk_ids"]:
            continue
        msgs = mvp4.messages(questions[i]["question"], [mvp4.passage(c, by_id) for c in f["trace"]["chunk_ids"]])
        X.append([1.0, ntok(msgs) / 1000, len(f.get("claims") or []) + len(f["trace"].get("dropped") or [])])
        y.append(f["timings"]["llm_s"])
    a, b, c = lstsq(X, y)
    pre_tok = sorted(x[1] * 1000 for x in X)
    print(f"pre1 fact rows with a model call: {len(X)}; prompt tokens p50 {pct(pre_tok, .5):.0f} max {pre_tok[-1]:.0f}")
    print(f"llm_s ~ {a:.2f} + {b:.2f} x kTokens + {c:.2f} x claims")
    routed = [r["fact"]["timings"]["retrieval_s"] for r in fact.values()
              if r["fact"]["trace"].get("route") and not r["fact"]["trace"].get("searched")]
    per_call = {"p50": pct(routed, .5), "p95": pct(routed, .95)}
    print(f"one routed retrieval (pre1): p50 {per_call['p50']:.2f} s, p95 {per_call['p95']:.2f} s")
    calls = len(infer_scope.s1_families()[0]) + 1
    print(f"item-2 retrievals per question: {calls} (one per product family + one over the protocol manuals)")
    groups = {r["id"]: r for r in json.loads(groups_path.read_text("utf-8"))}
    fam = {d: (f or "").casefold() for d, f in retrieve.doc_products().items()}
    est, sizes = {}, []
    for i, g in groups.items():
        kk = g["k"][k]
        toks = ntok(kk["request_text"])
        n_groups = len({p["group"] for p in kk["passages"] if p["sent"]})
        typical = max(1, len({fam.get(x["doc_id"]) for x in questions[i].get("gold") or []} - {"canopen", "cia402", "omx"}))
        sizes.append((toks, kk["request_chars"], n_groups))
        base = fact[i]["fact"]["timings"]["retrieval_s"]
        for case, pc, claims in (("typical", "p50", typical), ("worst", "p95", n_groups)):
            est.setdefault(case, {})[i] = base + calls * per_call[pc] + a + b * toks / 1000 + c * claims
    toks = sorted(s[0] for s in sizes)
    print(f"k = {k}: request tokens p50 {pct(toks, .5)} max {toks[-1]} (vLLM --max-model-len 24576, reply budget "
          f"{infer_scope.S1_MAX_TOKENS}); request chars max {max(s[1] for s in sizes)}; groups sent max {max(s[2] for s in sizes)}")
    over = [s for s in sizes if s[0] + infer_scope.S1_MAX_TOKENS > 24576]
    print(f"requests that would not fit 24576 with the reply budget: {len(over)}")
    base_tot = {i: r["fact"]["timings"]["total_s"] for i, r in fact.items()}
    print(f"pre1 fact p95 total_s {pct(list(base_tot.values()), .95):.2f} s (511 rows)")
    for case in ("typical", "worst"):
        tot = {**base_tot, **est[case]}
        e = sorted(est[case].values())
        print(f"{case}: item-2 questions {len(e)} p50 {pct(e, .5):.1f} s max {e[-1]:.1f} s; "
              f"fact p95 with S1 {pct(list(tot.values()), .95):.1f} s -> {'<= 30 s' if pct(list(tot.values()), .95) <= 30 else '> 30 s'}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if sys.argv[1:] else HERE / "groups_k234.json", sys.argv[2] if sys.argv[2:] else str(infer_scope.S1_K))
