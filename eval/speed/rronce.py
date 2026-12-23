"""DEXRAG_RRONCE off against on, on CPU with a fixed score per pair: the same bytes to the model, fewer pairs reranked.

  python3 eval/speed/rronce.py unnamed --out OUT.jsonl [--ids ID ...]   the 63 questions of the stored S1 runs
  python3 eval/speed/rronce.py named --n 60 --out OUT.jsonl             questions that name a product
  python3 eval/speed/rronce.py host --out OUT.jsonl [--dry]             GPU host, no vLLM: the real reranker; --dry: CPU, fakes

The real index, BM25 and the CPU dense / colbert scores of eval/v1fast/cpu_scores.jsonl (unnamed) order the pools; the
encoder and the reranker are stand-ins (compare_host.fake_models), so this says nothing about the reranker's own scores
in other batches (GPU host). Each question goes through DemoEngine._ask_fact, the fact route of the flow entry; call_llm records messages, schema
and max_tokens. Two score sets: one value per pair, and the same cut to 0.1 (many ties).

host: the development questions that name no product, off then on, the real encoder and reranker. Per question: the
same messages and schema or not, retrieval seconds, the largest score change of a pair between off and on, and, as the
yardstick, the largest change between two batches of the off run itself (it scores 50 pairs twice). Exit 1 on a difference."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "v1fast"), str(HERE.parents[1])]
from cpu_scores import ENV, dev_questions, unnamed  # noqa: E402

if __name__ == "__main__":
    os.environ.update({"DEXRAG_HR": "1", "DEXRAG_EVCTX": "1", "DEXRAG_EVQUOTE": "1"} | ENV)
import asked  # noqa: E402
import compare_host  # noqa: E402
import pool  # noqa: E402
import retrieve  # noqa: E402
from demo import server  # noqa: E402


def one(engine, sizes: list, sent: list, q: str, on: bool) -> dict:
    os.environ["DEXRAG_RRONCE"] = "1" if on else "0"
    engine._last_lanes = None
    sizes.clear()
    sent.clear()
    r = engine._ask_fact(q)
    r = {k: v for k, v in r.items() if k != "timings"}
    return {"sent": json.dumps(sent, ensure_ascii=False), "reply": json.dumps(r, ensure_ascii=False, sort_keys=True), "sizes": list(sizes)}


def host(engine, a) -> int:
    """See the module docstring."""
    plain, sent, seen, rows = engine.sc, [], [], []

    def sc(pairs):
        got = plain(pairs)
        seen.extend((p, s) for p, (s, _) in zip(pairs, got))
        return got
    engine.sc = sc
    engine.call_llm = lambda q, m, schema=None, max_tokens=None: sent.append([m, schema, max_tokens]) or server.INSUFFICIENT_JSON
    qs = unnamed(dev_questions())
    qs = {i: qs[i] for i in a.ids} if a.ids else dict(list(qs.items())[a.part[0]::a.part[1]])
    engine._ask_fact("預熱")
    for n, (i, q) in enumerate(qs.items()):
        got = {}
        for on in (False, True) if n % 2 == 0 else (True, False):
            os.environ["DEXRAG_RRONCE"] = "1" if on else "0"
            engine._last_lanes = None
            sent.clear()
            seen.clear()
            t0 = time.perf_counter()
            engine._ask_fact(q)
            by = {}
            for p, s in seen:
                by.setdefault(p, []).append(s)
            got[on] = json.dumps(sent, ensure_ascii=False), time.perf_counter() - t0, by, len(seen)
        off, on = got[False], got[True]
        rows.append({"id": i, "sent_same": off[0] == on[0], "seconds": [round(off[1], 3), round(on[1], 3)], "pairs": [off[3], on[3]],
                     "max_change": max((abs(x - on[2][p][0]) for p, v in off[2].items() for x in v), default=0),
                     "max_change_within_off": max((max(v) - min(v) for v in off[2].values()), default=0)})
        print(json.dumps(rows[-1]), flush=True)
        a.out.write_text("".join(json.dumps(r) + "\n" for r in rows), "utf-8")
    s1 = [r for r in rows if r["pairs"][0] != r["pairs"][1]]
    print(f"{len(rows)} questions, {len(s1)} rerank less with the switch on; messages+schema differ: {[r['id'] for r in rows if not r['sent_same']]}")
    print("largest score change off-on", max(r["max_change"] for r in rows), "; within off", max(r["max_change_within_off"] for r in rows))
    for k, name in enumerate(("off", "on")):
        t = sorted(r["seconds"][k] for r in s1)
        if t:
            print(f"  {name}: seconds median {t[len(t) // 2]:.2f}, max {t[-1]:.2f}")
    return int(any(not r["sent_same"] for r in rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("unnamed", "named", "host"))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--ids", nargs="+")
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--part", type=int, nargs=2, default=(0, 1), metavar=("K", "OF"), help="every OF-th question from K")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    if a.cmd == "host":
        sys.exit(host(server.DemoEngine(**(compare_host.fake_models() if a.dry else {"device": "cuda"})), a))
    models = compare_host.fake_models()
    fake, sizes, sent, cut = models["sc"], [], [], [6]

    def sc(pairs):
        sizes.append(len(pairs))
        return [(round(s, cut[0]), t) for s, t in fake(pairs)]
    engine = server.DemoEngine(**(models | {"sc": sc}))
    engine.call_llm = lambda q, m, schema=None, max_tokens=None: sent.append([m, schema, max_tokens]) or server.INSUFFICIENT_JSON
    if a.cmd == "unnamed":
        qs, dense, colb = pool.tables()
        qs = {i: qs[i] for i in pool.stored()}
        for q in qs.values():  # the lanes are asked with asked.searched(q); the stored scores belong to q
            for t in (dense, colb):
                t[retrieve.emb_key("query", asked.searched(q))] = t[retrieve.emb_key("query", q)]
        lanes = pool.Dense(engine.chunks, dense, retrieve.DEFAULT), retrieve.Scored(engine.chunks, colb, retrieve.DEFAULT)
        for lane in lanes:
            lane.analyzer.route = engine.bm.analyzer.route
        engine.fused.lanes = (engine.bm, *lanes)
    else:
        qs = {i: q for i, q in dev_questions().items() if engine.rule.route(q)}
        step = max(1, len(qs) // a.n)
        qs = dict(list(qs.items())[::step][:a.n])
    if a.ids:
        qs = {i: qs[i] for i in a.ids}
    qs = dict(list(qs.items())[a.part[0]::a.part[1]])
    rows = []
    for i, q in qs.items():
        for cut[0] in (6, 1):
            off, on = one(engine, sizes, sent, q, False), one(engine, sizes, sent, q, True)
            rows.append({"id": i, "digits": cut[0], "sent_same": off["sent"] == on["sent"], "reply_same": off["reply"] == on["reply"],
                         "llm_called": off["sent"] != "[]", "off": off["sizes"], "on": on["sizes"],
                         "sha": hashlib.sha256(off["sent"].encode()).hexdigest()[:16]})
    a.out.write_text("".join(json.dumps(r) + "\n" for r in rows), "utf-8")
    for d in (6, 1):
        part = [r for r in rows if r["digits"] == d]
        print(f"{a.cmd}, scores to {d} digits: {len(part)} questions, model called {sum(r['llm_called'] for r in part)}; "
              f"messages+schema differ {sum(not r['sent_same'] for r in part)}, reply differs {sum(not r['reply_same'] for r in part)}; "
              f"rerank calls differ on {sum(r['off'] != r['on'] for r in part)}; "
              f"pairs mean {statistics.mean(sum(r['off']) for r in part):.0f} -> {statistics.mean(sum(r['on']) for r in part):.0f}; "
              f"longest single call {max(max(r['off'], default=0) for r in part)} -> {max(max(r['on'], default=0) for r in part)}")
    sys.exit(any(not (r["sent_same"] and r["reply_same"]) for r in rows))
