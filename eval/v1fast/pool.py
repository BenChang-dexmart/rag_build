"""B4 / B6 on CPU: what a question that names no product costs, and how deep in each family's fused order the passages
sit that the S1 path keeps.

  python3 eval/v1fast/cpu_scores.py            first: the dense and colbert lanes (CPU, resumable)
  python3 eval/v1fast/pool.py count            B4: searches, encodings, colbert sweeps, reranked pairs per question
  python3 eval/v1fast/pool.py numerics         the CPU lane scores against the GPU scores stored on 2026-11-03
  python3 eval/v1fast/pool.py ranks [--out F]  B6: per N, which questions keep every passage, and what stays open
  python3 eval/v1fast/pool.py seconds          an ESTIMATE of the host's retrieval time per N

Where the numbers come from. The fused order is the service's own code (retrieve.Fused over BM25, dense, colbert) on
the CPU lane scores. The kept passages are the host's: trace.chunk_ids of the stored GPU runs (same chunks.jsonl,
checked below), i.e. the real reranker's choice among N = 50. The reranker's weights are not on this machine, so the
rest of each top 10 is unknown here; what depends on it (widen, exact) is decided by the rules in verdict() or left
open ("host"), never guessed."""
from __future__ import annotations

import argparse
import collections
import functools
import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cpu_scores import ENV  # noqa: E402  (and sys.path)

if __name__ == "__main__":
    os.environ.update(ENV)

import lookup_v3  # noqa: E402
import infer_scope  # noqa: E402
import mvp4  # noqa: E402
import retrieve  # noqa: E402

RUNS = Path("/data/Dexmart/rag/gpu_job")
MATRICES = ("run2/out/*/matrix.jsonl", "e2e/out/e2e/matrix.jsonl", "e2e/out/preflight/matrix.jsonl")
CHUNKS_SHA = "3c1f3c6e4ac60f7f1a4a8f2011ec8482763f2ed084fdbe64dcd351f685eac6a7"  # provenance.json of run2 and e2e
FULL, TOP, NS = 50, 10, (8, 12, 16, 24, 32)  # mvp3_gpu.N, the hits _retrieve_routed_chunks asks for, the candidates


class Dense(retrieve.Scored):
    """The dense lane from stored scores: as retrieve.Dense, a score <= 0 stays in."""

    def search(self, query, k=retrieve.TOP_K):
        s, keep = self.scores[retrieve.emb_key("query", query)], self.analyzer.route(query)
        self.last_route = {"products": keep, "filtered": bool(keep)}
        got = [(s[d], c) for c, d in zip(self.chunks, self.dkey) if not (keep and c["product_id"] not in keep)]
        got.sort(key=lambda sc: (-sc[0], sc[1]["chunk_id"]))
        return got[:k]


@functools.cache
def tables():
    """(questions {id: text}, dense, colbert): {query key: {chunk key: score}}."""
    with open(HERE / "cpu_scores.jsonl", encoding="utf-8") as f:
        head, rows = json.loads(f.readline()), [json.loads(x) for x in f]
    chunks = retrieve.load_chunks()
    need = {retrieve.emb_key("document", retrieve.prefix_text(c, c["text"])) for c in chunks}
    if head["corpus"] != retrieve.corpus_hash(chunks) or need != {r["k"] for r in rows}:
        raise SystemExit("cpu_scores.jsonl is incomplete or of another corpus: run cpu_scores.py")
    qk = [retrieve.emb_key("query", q) for _, q in head["questions"]]
    return (dict(head["questions"]), *({k: {r["k"]: r[lane][i] for r in rows} for i, k in enumerate(qk)} for lane in "dc"))


@functools.cache
def engine():
    """(fused lane, the one-element list holding the product filter, chunks by id)."""
    if hashlib.sha256((retrieve.INDEX / "chunks.jsonl").read_bytes()).hexdigest() != CHUNKS_SHA:
        raise SystemExit("chunks.jsonl is not the one the stored runs searched")
    chunks, (_, dense, colb), forced = retrieve.load_chunks(), tables(), [None]
    lanes = (retrieve.BM25(chunks, analyzer=retrieve.Analyzer(retrieve.DEFAULT)),
             Dense(chunks, dense, retrieve.DEFAULT), retrieve.Scored(chunks, colb, retrieve.DEFAULT))
    for lane in lanes:
        lane.analyzer.route = lambda text: list(forced[0])
    return retrieve.Fused(*lanes), forced, {c["chunk_id"]: c for c in chunks}


@functools.cache
def fused(question: str, families: tuple[str, ...]) -> list[str]:
    ix, forced, _ = engine()
    forced[0] = list(families)
    return [c["chunk_id"] for _, c in ix.search(question, FULL)]


def calls() -> list[tuple[str, ...]]:
    """The searches of one S1 question, in order: infer over every family, one per product family, the protocols."""
    products, protocols = infer_scope.s1_families()
    return [tuple(sorted(set(retrieve.doc_products().values()))), *[(f,) for f in products], tuple(protocols)]


def stored() -> dict[str, dict]:
    """id -> {ids: the passages sent, searched, seconds, set} of the stored S1 rows; an id stored twice must agree."""
    out: dict[str, dict] = {}
    for pattern in MATRICES:
        for p in sorted(RUNS.glob(pattern)):
            for r in map(json.loads, p.read_text("utf-8").splitlines()):
                t = r["fact"].get("trace") or {}
                if "s1" not in t:
                    continue
                got = out.setdefault(r["id"], {"ids": t["chunk_ids"], "searched": t["searched"], "seconds": []})
                if got["ids"] != t["chunk_ids"]:
                    raise SystemExit(f"{r['id']}: two stored runs kept different passages")
                got["seconds"].append(r["fact"]["timings"]["retrieval_s"])
    return out


def family(cid: str, by_id: dict) -> str:
    return retrieve.doc_products()[mvp4.passage(cid, by_id)["doc_id"]].casefold()


def next_id(cid: str, by_id: dict) -> str | None:
    """The chunk mvp4.widen appends to a short chunk when it is not itself a hit, else None."""
    m = re.fullmatch(r"(.*:s\d+:c)(\d+)", cid)
    nxt = m and f"{m[1]}{int(m[2]) + 1:0{len(m[2])}d}"
    return nxt if mvp4.SIBLING and m and by_id[cid]["n_chars"] <= mvp4.SHORT and nxt in by_id else None


def verdict(question: str, fam: str, kept: list[str], n: int) -> tuple[str, str]:
    """('same' | 'host' | 'changed', why) for one family's kept passages when only the first n are reranked.

    T = the old top 10 (chosen among `pool`), T' = the new one. The reranker's score of a pair is taken as unchanged
    (the batch effect is the host script's to show), so every member of T ranked <= n stays in T', in the same order;
    T' can only gain chunks of `seen` = the first max(n, 10)."""
    _, _, by_id = engine()
    pool = fused(question, (fam,))
    if len(pool) <= n:
        return "same", "pool not cut"
    first, seen = set(pool[:n]), set(pool[:max(n, TOP)])
    hits = [c for c in kept if not c.startswith("L")]
    deep = [c for c in hits if c.split("+")[0] not in first]
    if deep:
        return "changed", "kept passage below N: " + ", ".join(f"{c} rank {pool.index(c.split('+')[0]) + 1}" for c in deep)
    for c in hits:  # widen: the text of a short chunk depends on whether its next chunk is a hit
        a, *b = c.split("+")
        if b and b[0] in seen:
            return "host", f"widen: {b[0]} could become a hit, {a} would lose it"
        if not b and (nxt := next_id(a, by_id)) and nxt not in first:
            return "host", f"widen: {nxt} was a hit below N, {a} would gain it"
    if lookup_v3.keys(question):  # exact: a Lookup row goes first unless a hit holds its page
        covers = lambda c, r: any(by_id[x]["doc_id"] == r["doc_id"] and by_id[x]["pages"][0] <= r["page"] <= by_id[x]["pages"][-1]  # noqa: E731
                                  for x in (c, next_id(c, by_id)) if x)
        for r in lookup_v3.lookup(question, list(mvp4.lookup_recs().values()), {fam}):
            if r["id"] in kept:
                if any(covers(c, r) for c in seen):
                    return "host", f"exact: {r['id']}'s page could become held"
            elif any(covers(c, r) for c in pool if c not in first):
                return "host", f"exact: {r['id']}'s page may have been held below N only"
    if len(kept) < infer_scope.S1_K:  # the character cap (or no second hit) left a rank out of the trace
        return "host", "second passage not in the trace (character cap)"
    return "same", "kept passages and what they depend on are in the first N"


def ranks(out: Path) -> None:
    qs, (_, _, by_id) = tables()[0], engine()
    products, _ = infer_scope.s1_families()
    rows, seen, inside = [], collections.Counter(), collections.Counter()
    for i, s in sorted(stored().items()):
        q = qs[i]
        for cid in s["searched"]:
            if not cid.startswith("L"):
                inside[cid.split("+")[0] in fused(q, calls()[0])] += 1
        for fam in products:
            kept = [c for c in s["ids"] if family(c, by_id) == fam]
            pool = fused(q, (fam,))
            rk = [None if c.startswith("L") else pool.index(c.split("+")[0]) + 1 if c.split("+")[0] in pool else -1 for c in kept]
            rows.append({"id": i, "family": fam, "pool": len(pool), "kept": kept, "ranks": rk,
                         "n": {} if -1 in rk else {str(n): verdict(q, fam, kept, n) for n in NS}})
            seen[len(kept)] += 1
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=0) + "\n", "utf-8")
    ids = sorted({r["id"] for r in rows})
    print(f"questions {len(ids)}, question x family {len(rows)}; kept passages per family {dict(seen)}")
    print(f"infer's hits (host) inside the CPU fused top {FULL}: {inside[True]} of {sum(inside.values())}")
    print("kept passage outside the CPU fused top 50:", [(r["id"], r["family"], r["kept"]) for r in rows if -1 in r["ranks"]])
    allr = sorted((x for r in rows for x in r["ranks"] if x), reverse=True)
    print("kept passages (chunks):", len(allr), "deepest ranks:", allr[:40])
    for k in (1, 2):
        rs = sorted(r["ranks"][k - 1] or 0 for r in rows if len(r["ranks"]) >= k)
        print(f"  position {k}: median {rs[len(rs) // 2]}, p90 {rs[int(.9 * len(rs))]}, max {rs[-1]}")
    for n in NS:
        bad = {w: sorted({r["id"] for r in rows if r["n"] and r["n"][str(n)][0] == w}) for w in ("changed", "host")}
        only = [x for x in bad["host"] if x not in bad["changed"]]
        print(f"N={n}: changed {len(bad['changed'])} questions, open (host) {len(only)} more, same "
              f"{len(ids) - len(bad['changed']) - len(only)}\n   changed: {' '.join(bad['changed'])}\n   open: {' '.join(only)}")


def count() -> None:
    qs = tables()[0]
    known, sizes = stored(), {}
    for i in known:
        sizes[i] = [len(fused(qs[i], c)) for c in calls()]
    pairs = sorted(sum(v) for v in sizes.values())
    print(f"searches per question: {len(calls())} = infer 1 + product families {len(calls()) - 2} + protocol 1")
    print(f"questions {len(sizes)}; reranked pairs: min {pairs[0]}, median {pairs[len(pairs) // 2]}, max {pairs[-1]}")
    for j, c in enumerate(calls()):
        col = sorted(v[j] for v in sizes.values())
        print(f"  {'infer' if j == 0 else '+'.join(c):24s} pool {col[0]}-{col[-1]}")
    for n in NS:
        p = sorted(v[0] + v[-1] + sum(min(n, x) for x in v[1:-1]) for v in sizes.values())
        print(f"  N={n}: pairs median {p[len(p) // 2]}, max {p[-1]}")


def numerics() -> None:
    """The colbert scores the GPU stored for the Nov 3 chunk texts, against the CPU's for the texts still in the index."""
    old = {}
    for line in open("/data/Dexmart/rag/index_mvp3/embeddings/m3-colbert/scores.jsonl", encoding="utf-8"):
        r = json.loads(line)
        old[r["sha"]] = r["s"]
    qs, _, colb = tables()
    diffs, flips, pairs, n = [], 0, 0, 0
    for i, q in qs.items():
        k = retrieve.emb_key("query", q)
        if k not in old:
            continue
        n += 1
        both = [d for d in colb[k] if d in old[k]]
        diffs += [abs(colb[k][d] - old[k][d]) for d in both]
        top = sorted(both, key=lambda d: -old[k][d])[:FULL]
        mine = {d: r for r, d in enumerate(sorted(both, key=lambda d: -colb[k][d]))}
        flips += sum(mine[a] > mine[b] for a, b in zip(top, top[1:]))
        pairs += len(top) - 1
    diffs.sort()
    print(f"questions with GPU scores {n}, scores compared {len(diffs)}")
    if diffs:
        print(f"|CPU - GPU| median {diffs[len(diffs) // 2]:.6f}, p99 {diffs[int(.99 * len(diffs))]:.6f}, max {diffs[-1]:.6f}")
        print(f"neighbours in the GPU top {FULL} that the CPU orders the other way: {flips} of {pairs}")


def work(question: str, families: tuple[str, ...], n: int = FULL) -> int:
    """Characters the reranker runs for one search: batches of 16 in length order, each padded to its longest."""
    by_id = engine()[2]
    size = sorted(len(retrieve.prefix_text(by_id[c], by_id[c]["text"])) for c in fused(question, families)[:n])
    return sum(len(size[i:i + 16]) * max(size[i:i + 16]) for i in range(0, len(size), 16))


def seconds() -> None:
    """Least squares on the host's stored retrieval_s: per search + per padded character. An estimate, not a run."""
    import numpy as np
    qs, rows = tables()[0], []
    for pattern in MATRICES:
        for p in sorted(RUNS.glob(pattern)):
            for r in map(json.loads, p.read_text("utf-8").splitlines()):
                t = r["fact"].get("trace") or {}
                if r["id"] in qs and (t.get("gate") == "protocol" or "s1" in t):
                    which = calls() if "s1" in t else calls()[:1]
                    rows.append((r["id"], len(which), sum(work(qs[r["id"]], c) for c in which), r["fact"]["timings"]["retrieval_s"]))
    x, y = np.array([[r[1], r[2]] for r in rows], float), np.array([r[3] for r in rows])
    (per_search, per_char), *_ = np.linalg.lstsq(x, y, rcond=None)
    err = np.abs(x @ [per_search, per_char] - y)
    print(f"rows {len(rows)}; {per_search:.3f} s per search + {per_char * 1e6:.2f} s per million padded characters; "
          f"error median {np.median(err):.2f} s, max {err.max():.2f} s")
    s1 = sorted({r[0] for r in rows if r[1] > 1})
    real = sorted(r[3] for r in rows if r[1] > 1)
    print(f"measured S1 seconds: median {real[len(real) // 2]:.1f}, max {real[-1]:.1f}")
    for n in (FULL, *reversed(NS)):
        chars = [work(qs[i], calls()[0]) + work(qs[i], calls()[-1]) + sum(work(qs[i], c, n) for c in calls()[1:-1]) for i in s1]
        for name, k in (("every search costs as before", len(calls())), ("the repeats were the whole cost of a search", 1)):
            t = sorted(k * per_search + per_char * c for c in chars)
            print(f"  N={n:2d} {name:44s}: median {t[len(t) // 2]:.1f}, max {t[-1]:.1f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("count", "numerics", "ranks", "seconds"))
    ap.add_argument("--out", type=Path, default=HERE / "ranks.json")
    a = ap.parse_args()
    {"count": count, "numerics": numerics, "seconds": seconds, "ranks": lambda: ranks(a.out)}[a.cmd]()
