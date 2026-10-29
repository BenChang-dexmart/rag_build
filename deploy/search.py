"""Deploy-1 item 4: search mode over one tier's stores, composing frozen pieces (nothing frozen is edited).

Composition (item 4): BM25(tier_chunks, Analyzer(DEFAULT)) and Dense(tier_chunks, tier_vectors, prefix=True,
encode=retrieve._encoder(DEFAULT_DENSE)), both routed through the tier route wrap, retrieve.b3_lane(..., DEFAULT_B3),
retrieve.Reranked(lane, TierScorer, mode, N) with DEFAULT_RERANK; gate_features / gate_live / path_signature give the
logged `gate_nonfrozen` (never shown). Private helpers used: _encoder, _rr_model, b3_lane, prefix_text, emb_key,
pair_key — a signature change in any of them breaks parity (30(a)).

The output dict has the structure of retrieve.retrieve(); for L3 (tier store = the full stores) it must equal it.
"""
from __future__ import annotations

import collections
import json
from pathlib import Path

import retrieve as r

from deploy import tiers

GATE_LABEL = "非固定流程，未驗證"  # item 4 / R2
BANNER = "搜尋模式：只列出文件段落，不產生答案；請核對原文"  # item 4


class TierScorer:
    """The logic of retrieve._rr_scorer over the tier's rerank store: a stored pair when present, otherwise
    embed.reranker -> embed.rr_score on the iGPU. The tier meta.json is checked as embed.rr_meta does, against the tier
    corpus hash (item 12). live=False refuses a miss (used when the iGPU may not be loaded)."""

    def __init__(self, d: Path, model: str, tier_corpus: str, live: bool = True, loader=None, record=None):
        import embed
        meta = json.loads((d / "meta.json").read_text("utf-8"))
        if meta.get("settings") != embed.rr_settings(model):
            raise SystemExit(f"tier rerank store {d}: made with other settings; refusing")
        if meta.get("corpus") != tier_corpus:
            raise SystemExit(f"tier rerank store {d}: made for another chunk set; refusing")
        self.model, self.live, self.loader, self.record = model, live, loader or r._rr_model, record
        self.store = {x["k"]: (x["s"], bool(x.get("t"))) for x in map(json.loads, (d / "scores.jsonl").read_text("utf-8").splitlines()) if x}
        self.misses = 0

    def __call__(self, q: str, cs: list[dict]) -> list[float]:
        import embed
        if self.record is not None:
            self.record("scorer", [c["chunk_id"] for c in cs])
        texts = [r.prefix_text(c, c["text"]) for c in cs]
        miss = [i for i, t in enumerate(texts) if r.pair_key(q, t) not in self.store]
        if miss:
            if not self.live:
                raise r.NotScored("rerank pair not stored and live scoring is off")
            self.misses += len(miss)
            tok, m = self.loader(self.model)
            for i, x in zip(miss, embed.rr_score(tok, m, [(q, texts[i]) for i in miss])):
                self.store[r.pair_key(q, texts[i])] = x
        return [self.store[r.pair_key(q, t)][0] for t in texts]


class TierStore:
    def __init__(self, d: Path, amap_sha: str | None = None):
        self.dir = d
        self.manifest = tiers.verify_manifest(d, amap_sha)
        self.level = self.manifest["level"]
        self.chunks = [json.loads(x) for x in (d / "chunks.jsonl").read_text("utf-8").splitlines() if x]
        self.vectors = {x["sha"]: x["v"] for x in map(json.loads, (d / "vectors.jsonl").read_text("utf-8").splitlines()) if x}
        self.classify = json.loads((d / "classify.json").read_text("utf-8"))
        self.corpus = r.corpus_hash(self.chunks)
        if self.corpus != self.manifest["tier_corpus_sha256"]:
            raise SystemExit(f"tier {self.level}: chunk set does not match its manifest corpus hash")


class TierSearch:
    """switches / dense / b3 / rerank are the answer path in force (retrieve.DEFAULT*)."""

    def __init__(self, store: TierStore, encode=None, scorer=None, extra_routes: list | None = None, record=None,
                 live_rr: bool = True):
        self.store, self.record = store, record
        sw, self.switches = r.DEFAULT, r.DEFAULT
        self.dense_name, self.b3, self.rerank = r.DEFAULT_DENSE, r.DEFAULT_B3, r.DEFAULT_RERANK
        cs = store.chunks
        allowed = {c["product_id"] for c in cs if c.get("product_id")}  # item 12: products with a tier chunk
        if record is not None:
            record("bm25", [c["chunk_id"] for c in cs])
            record("dense", [c["chunk_id"] for c in cs])
        self.index = r.BM25(cs, analyzer=tiers.TierAnalyzer(r.Analyzer(sw), allowed, extra_routes, record))
        enc = encode if encode is not None else (lambda q: r._encoder(self.dense_name)(q))
        self.dense = r.Dense(cs, store.vectors, prefix=True, encode=enc, switches=sw)
        self.dense.analyzer = tiers.TierAnalyzer(self.dense.analyzer, allowed, extra_routes)  # same routes as BM25 (Fused checks)
        self.lane = r.b3_lane(self.index, self.dense, self.b3)
        self.scorer = scorer or TierScorer(store.dir / "rerank", self.rerank[0], store.corpus, live=live_rr)
        self.ranker = r.Reranked(self.lane, self.scorer, self.rerank[1], self.rerank[2])
        self.gate_fit = r.gate_fit_load()

    def search(self, query: str, k: int = r.TOP_K) -> dict:
        """retrieve.retrieve(query, k) with the defaults, over the tier store. Same keys; `gate` holds gate_live."""
        if k < 1:
            raise ValueError(f"k must be at least 1, got {k}")
        switches, index, lane, ranker, dense, b3, rerank = (self.switches, self.index, self.lane, self.ranker,
                                                            self.dense_name, self.b3, self.rerank)
        terms = index.terms(query)
        found = ranker.search(query, max(k, r.GATE_N))
        hits = found[:k]
        route = index.last_route
        keep = route["products"]
        after = sum(1 for c in index.chunks if not (keep and c.get("product_id") and c["product_id"] not in keep))
        pos = {c["chunk_id"]: i for i, c in enumerate(index.chunks)}
        out = [{"rank": n, "score": round(score, 4), "chunk_id": c["chunk_id"], "doc_id": c["doc_id"],
                "title": c.get("title"), "section_title": c.get("section_title"), "pages": c.get("pages"),
                "text": c["text"], "terms": {t: round(v, 4) for t, v in index.explain(pos[c["chunk_id"]], terms)},
                **{x: c[x] for x in ("base_rank", "rrf_score", "ce_score") if x in c}}
               for n, (score, c) in enumerate(hits, 1)]
        trace = {"switches": list(switches), "audience": "external", "query_tokens": terms, "route": route,
                 "candidates": {"before_filter": len(index.chunks), "after_filter": after}}
        if index.analyzer.notation or "model" in switches:
            trace["appended"] = index.appended(query)
            if "model" in switches:
                plain = r._analyzer(tuple(x for x in switches if x in ("aliases", "terms")))
                trace["appended"]["model"] = sorted((collections.Counter(index.analyzer.query(query))
                                                     - collections.Counter(plain.query(query))).elements())
            app = {t for v in trace["appended"].values() for t in v}
            for h in out:
                h["appended"] = sorted(t for t in h["terms"] if t in app)
        names = ("bm25", f"{dense}:prefix") + (("exact",) if b3 == "exact" else ())
        ids = r.identifiers(query)
        trace["identifiers"] = ids
        for h in out:
            h["lanes"] = {nm: lane.last_ranks[h["chunk_id"]].get(i) for i, nm in enumerate(names)}
            h["identifiers"] = [i for i in ids if r.contains(h["text"], i)]
            if b3 == "promote":
                h["promoted"] = h["chunk_id"] in lane.lanes[0].last_promoted
        trace["fusion"] = {"lanes": list(names), "rrf_k": r.RRF_K, "depth": r.RRF_DEPTH}
        trace["rerank"] = {"model": rerank[0], "mode": rerank[1], "n": rerank[2],
                           "score": "ce_score" if rerank[1] == "rr" else "rrf of base rank and ce rank"}
        if b3 == "exact":
            trace["exact"] = lane.lanes[2].last
        result = {"query": query, "hits": out, "trace": trace}
        f = r.gate_features(query, found[:r.GATE_N], route, getattr(lane, "last_top", None), getattr(ranker, "last_ce", None))
        trace["gate_features"] = f
        result["gate"] = r.gate_live(self.gate_fit, r.path_signature(switches=switches, audience="external", dense=dense,
                                                                     b3=b3, rerank=rerank), self.store.corpus, f)
        result["_found"] = found  # for the worker (section keys, versions); dropped before any comparison
        return result


def parity_view(res: dict) -> dict:
    """What 30(a) compares: everything retrieve() returns (hits, trace, gate), minus the worker-only key."""
    return {k: v for k, v in res.items() if k != "_found"}
