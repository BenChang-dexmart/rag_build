"""Generation-1 item 22 (MILESTONES): the live backend of the Package-1 item 4 contract, and the boot-1 live check.

The backend runs the frozen T48 path live in one process: LLM-ID (rule first, live call when llm1.needs_llm), bge-m3 query
pass (dense + colbert), BM25 + dense + colbert lanes, RRF top 50, mxbai rerank, top 6 (as llm1_host.latency computes it,
with last_route / last_top returned explicitly), lane ranks, live LLM-ANS. It calls the unchanged package.build /
package2.build. Gate fit: the LLM-1 gemma gate_fit in LLM1.json (package.frozen_thresholds), never Gate_fit_T48.json.
Every submitted ANS message list is hashed; build_live() compares that digest with ans_input_sha256 /
full_ans_input_sha256 of the package it produced.

Engines (torch, vLLM, llama.cpp) are host-only and imported inside host functions; the logic here runs locally with fakes.
  python3 live_backend.py --compare gpu_job/out/gen1_live_check.jsonl     (local, after boot 1: live vs replay, item 22 i-iv)
Prints ids and counts only, never question text.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import llm1
import package as P
import retrieve as r

ROOT = r.ROOT
ANS_POLICIES = ("production", "scoring")  # item 18: production = ANS when the policy needs it; scoring = every question with hits
CHECK = {"top6_identical_min": 97, "final_identical_min": 98, "digest_mismatch_max": 0, "n": 100}  # item 22, pre-set
CHECK_OUT = ROOT / "eval" / "results" / "Gen1_live_check.json"


def sha_messages(msgs: list[dict]) -> str:
    return P._sha(msgs)


class Timed:
    """A lane whose search time is added to t[key] (as llm1_host.Timed; Fused reads last_route after search)."""

    def __init__(self, lane, t: dict, key: str):
        self.lane, self.t, self.key = lane, t, key
        self.analyzer = lane.analyzer

    def search(self, query: str, k: int):
        s = time.perf_counter()
        out = self.lane.search(query, k)
        self.t[self.key] = self.t.get(self.key, 0.0) + time.perf_counter() - s
        self.last_route = self.lane.last_route
        return out


class LivePath:
    """The T48 path live, built as llm1_host.latency builds it. Injected parts (host: real models; tests: fakes):
      doc_dense: {emb_key("document", prefix_text(c)): vector} for every chunk (encoded at load);
      query_encoder(question) -> (dense vector, {document key: colbert MaxSim score});
      rerank(question, [prefix texts]) -> [cross-encoder scores]."""

    def __init__(self, chunks: list[dict], doc_dense: dict, query_encoder, rerank, cfg: str | None = None):
        import gpu
        cfg = cfg or llm1.T48
        lanes, rr = gpu.parse_config(cfg)
        if lanes != ("bm25", "bge-m3", "m3-colbert"):
            raise SystemExit(f"the live path is built for the T48 lanes, not {lanes}")
        self.cfg, self.lane_names, self.rr = cfg, lanes, rr
        sw = r.F2_SWITCHES
        self.t: dict = {}
        self.bm = r.BM25(chunks, analyzer=r.Analyzer(sw))
        self.dense = r.Dense(chunks, doc_dense, prefix=True, switches=sw)
        self.colb = r.Scored(chunks, {}, sw)  # live: its scores are set per question
        self.fused = r.Fused(Timed(self.bm, self.t, "bm25"), Timed(self.dense, self.t, "dense"), Timed(self.colb, self.t, "colbert_lane"))
        self.ix = r.Reranked(self.fused, lambda q, cs: list(rerank(q, [r.prefix_text(c, c["text"]) for c in cs])), rr[1], rr[2])
        self.encoder = query_encoder
        self.products: list | None = None
        for a in (self.bm.analyzer, self.dense.analyzer, self.colb.analyzer):
            a.route = (lambda orig: lambda q: list(self.products) if self.products is not None else orig(q))(a.route)

    def top6(self, question: str, products) -> tuple[list, dict, list]:
        self.products = list(products)
        qk = r.emb_key("query", question)
        s = time.perf_counter()
        qd, qc = self.encoder(question)
        self.dense.store, self.colb.scores = {qk: qd}, {qk: qc}
        self.t["encode"] = time.perf_counter() - s
        s = time.perf_counter()
        hits = self.ix.search(question, r.GATE_N)
        self.t["first_stage_rerank"] = time.perf_counter() - s
        self.t["rrf_rerank"] = self.t["first_stage_rerank"] - sum(self.t.get(k, 0.0) for k in ("bm25", "dense", "colbert_lane"))
        return hits, self.ix.last_route, self.fused.last_top

    def lane_ranks(self) -> dict[str, dict[str, int]]:
        return {cid: {self.lane_names[i]: k for i, k in sorted(v.items())} for cid, v in self.fused.last_ranks.items()}


class LiveBackend:
    """Package-1 item 4 contract, live. Members (Package-1 Result): thresholds, ans_free, normalized, config, validated,
    synthetic. `engine.chat(messages, schema, max_tokens) -> (text, tokens_in, tokens_out)` serves LLM-ID and LLM-ANS.
    ans_policy "scoring" sets ans_free (ANS on every question with hits, Package-1 item 6 / Benchmark-8); "production"
    calls ANS only where package.build needs it (pre_ans PASS; with gate2 also CLARIFY)."""
    name = "live"

    def __init__(self, path: LivePath, engine, *, model: str = P.MODEL, ans_policy: str = "production", validate: bool = True):
        if ans_policy not in ANS_POLICIES:
            raise ValueError(f"ans_policy is one of {ANS_POLICIES}")
        self.path, self.engine, self.model, self.ans_policy = path, engine, model, ans_policy
        self.ans_free = ans_policy == "scoring"
        if validate:
            cfg = P.guard()  # 3a-3d: the frozen LLM-1 configuration
            self.fit = cfg["gate_fit"]
            self.thresholds, self.validated, self.synthetic = self.fit["thresholds"], True, False
        else:  # tests and fakes only: the manifest records synthetic
            self.fit = {"path": path.cfg, "config": "synthetic", "thresholds": {"t_lex": None}}
            self.thresholds, self.validated, self.synthetic = self.fit["thresholds"], False, True
        self.t = path.t
        self.last: dict = {}

    def config(self) -> dict:
        return {"name": self.name, "path": self.fit.get("path"), "config": self.fit.get("config"), "model": self.model,
                "revision": llm1.REV, "ans_policy": self.ans_policy, "gate_fit": "LLM1.json configs[gemma4-26b-moe].gate_fit"}

    def _chat(self, step: str, msgs: list[dict], schema: dict, max_tokens: int) -> dict:
        s = time.perf_counter()
        text, tin, tout = self.engine.chat(msgs, schema, max_tokens)
        dt = time.perf_counter() - s
        self.t[step] = self.t.get(step, 0.0) + dt
        return {"text": text, "tokens_in": tin, "tokens_out": tout, "seconds": round(dt, 4), "messages_sha256": sha_messages(msgs),
                "hit_max": tout >= max_tokens}

    def route(self, question: str) -> dict:
        """Rule first; the live LLM-ID call only when llm1.needs_llm (the frozen coverage check)."""
        self.last = {"id": None, "ans": None}
        if not llm1.needs_llm(question):
            return llm1.route(question, None)
        out = self._chat("llm_id", llm1.id_messages(question), llm1.ID_SCHEMA, llm1.ID_MAX_TOKENS)
        self.last["id"] = out
        parsed = llm1.parse_id(out["text"])
        return llm1.route(question, parsed) | {"llm": parsed}

    def top6(self, question: str, products) -> tuple[list, dict, list]:
        return self.path.top6(question, products)

    def lane_ranks(self) -> dict[str, dict[str, int]]:
        return self.path.lane_ranks()

    def ans(self, question: str, evidence_projection: list[dict]) -> dict:
        msgs = llm1.ans_messages(question, evidence_projection)
        out = self._chat("llm_ans", msgs, llm1.ANS_SCHEMA, llm1.ANS_MAX_TOKENS)
        self.last["ans"] = out
        return llm1.parse_ans(out["text"]) | {"source": "model"}

    def normalized(self, question: str) -> dict:
        return {"query_tokens": self.path.bm.terms(question), "appended": self.path.bm.appended(question)}


def build_live(question: str, backend: LiveBackend, *, gate2: bool = False, lookup: bool = False) -> tuple[dict, dict]:
    """One live package (package2.build, schema 2) plus the live record: raw ID / ANS outputs and the digest comparison
    (item 22: the submitted ANS message digest vs ans_input_sha256, and vs full_ans_input_sha256 when it is the same input)."""
    import package2 as P2
    backend.t.clear()
    s = time.perf_counter()
    pkg = P2.build(question, backend, gate2=gate2, lookup=lookup)
    total = time.perf_counter() - s
    tr = pkg["trace"]
    a = backend.last.get("ans")
    sub = a["messages_sha256"] if a else None
    rec = {"id_output": backend.last.get("id"), "ans_output": a, "submitted_ans_sha256": sub,
           "digest": {"ans_input_sha256": tr["ans_input_sha256"], "full_ans_input_sha256": tr["full_ans_input_sha256"],
                      "match_ans_input": None if sub is None else sub == tr["ans_input_sha256"],
                      "match_full_ans_input": None if sub is None or tr["full_ans_input_sha256"] != tr["ans_input_sha256"]
                      else sub == tr["full_ans_input_sha256"]},
           "t": {k: round(v, 4) for k, v in backend.t.items()} | {"package_total": round(total, 4)}}
    return pkg, rec


# --- item 22 check: live vs replay on the 100 latency dev ids (local, after boot 1) ----------------------------------------
def _top6(p: dict) -> list[str]:
    return [e["chunk_id"] for e in p["answer_view"]["evidence"]]


def compare(live: dict[str, dict], replay: dict[str, dict], stored_id: dict[str, str] | None = None) -> dict:
    """live: qid -> {"package": live package, "record": build_live record}; replay: qid -> ReplayBackend package (same
    gate2 / lookup); stored_id: qid -> the stored gemma r2 LLM-ID text (frozen outputs). Pre-set thresholds (item 22):
    (i) ordered top-6 identical >= 97 / 100, (ii) final identical >= 98 / 100, (iii) 0 digest mismatches where the evidence
    is identical, (iv) LLM-ID JSON identity reported. Every difference listed by id with its cause (ids only)."""
    stored_id = stored_id or {}
    ids = sorted(set(live) & set(replay))
    diffs, top_same, fin_same, dig_bad, id_same, id_n = [], 0, 0, 0, 0, 0
    for i in ids:
        lp, rec, rp = live[i]["package"], live[i]["record"], replay[i]
        causes = []
        same_ev = _top6(lp) == _top6(rp)
        top_same += same_ev
        if not same_ev:
            lt, rt = _top6(lp), _top6(rp)
            k = next((n for n, (a, b) in enumerate(zip(lt, rt), 1) if a != b), min(len(lt), len(rt)) + 1)
            causes.append(f"top6 differs from rank {k}" + (" (route products differ)" if lp["answer_view"]["products"] != rp["answer_view"]["products"] else ""))
        lf, rf = lp["answer_view"]["decision"]["final"], rp["answer_view"]["decision"]["final"]
        fin_same += lf == rf
        if lf != rf:
            stages = [s for s in ("pre_ans", "base", "final") if lp["trace"]["decision"][s]["decision"] != rp["trace"]["decision"][s]["decision"]]
            causes.append("final differs (first stage differing: " + (stages[0] if stages else "final") + ")")
            if lp["trace"]["ans"]["verdict"] != rp["trace"]["ans"]["verdict"]:
                causes.append("ANS verdict differs")
        d = rec["digest"]
        bad = d["match_ans_input"] is False or d["match_full_ans_input"] is False
        if same_ev and lp["trace"]["ans_input_sha256"] != rp["trace"]["ans_input_sha256"]:
            bad = True
            causes.append("ans_input_sha256 differs although the evidence is identical")
        if bad:
            dig_bad += 1
            if d["match_ans_input"] is False or d["match_full_ans_input"] is False:
                causes.append("submitted ANS messages digest differs from the package digest")
        if rec.get("id_output") is not None and i in stored_id:
            id_n += 1
            same = json.loads(rec["id_output"]["text"]) == json.loads(stored_id[i]) if _js(rec["id_output"]["text"]) and _js(stored_id[i]) \
                else rec["id_output"]["text"] == stored_id[i]
            id_same += same
            if not same:
                causes.append("LLM-ID JSON differs from the stored r2 output")
        if causes:
            diffs.append({"id": i, "causes": causes})
    n = len(ids)
    res = {"n": n, "expected_n": CHECK["n"], "thresholds": CHECK,
           "i_top6_identical": {"k": top_same, "n": n, "met": top_same >= CHECK["top6_identical_min"]},
           "ii_final_identical": {"k": fin_same, "n": n, "met": fin_same >= CHECK["final_identical_min"]},
           "iii_digest_mismatch": {"k": dig_bad, "met": dig_bad <= CHECK["digest_mismatch_max"]},
           "iv_llm_id_json_identical": {"k": id_same, "n": id_n, "reported_only": True},
           "differences": diffs}
    res["deploy_ready"] = n == CHECK["n"] and all(res[k]["met"] for k in ("i_top6_identical", "ii_final_identical", "iii_digest_mismatch"))
    res["status"] = "live path deploy-ready (item 22)" if res["deploy_ready"] else \
        "not deploy-ready for Deploy-1: scoring continues on the frozen replay packages (item 22)"
    return res


def _js(t: str) -> bool:
    try:
        json.loads(t)
        return True
    except (ValueError, TypeError):
        return False


def compare_file(path: Path, out: Path | None = CHECK_OUT) -> dict:
    """Local: read the host's live-check file (dev ids only), rebuild the replay packages for those ids, compare."""
    import package2 as P2
    rows = [json.loads(x) for x in path.read_text("utf-8").splitlines() if x.strip()]
    sets = llm1.dev_sets()
    qs = {q["id"]: q for xs in sets.values() for q in xs}
    if any(x["id"] not in qs for x in rows):
        raise SystemExit("live-check file holds a non-dev id")
    be = P.ReplayBackend(sets)
    live, replay = {}, {}
    for x in rows:
        q = qs[x["id"]]["question"]
        pkg = x["package"]
        pkg["answer_view"]["question"] = q  # the host file stores packages without the question text
        live[x["id"]] = {"package": pkg, "record": x["record"]}
        replay[x["id"]] = P2.build(q, be, gate2=x.get("gate2", False), lookup=x.get("lookup", False))
    stored = {i: o["text"] for i, o in llm1.load_outputs(P.MODEL, "id").items()}
    res = compare(live, replay, stored)
    if out is not None:
        r._dump(out, res)
    return res


# --- host: the real path ------------------------------------------------------------------------------------------------------
def host_path(device: str = "cuda", chunks: list[dict] | None = None) -> LivePath:
    """Host only (torch): bge-m3 (fp32, colbert head, CLS dense) and mxbai-rr-large as llm1_host.latency loads them; the
    chunk-side dense and colbert vectors are encoded at load (excluded from latency)."""
    import torch
    import gpu
    import llm1_host
    enc = llm1_host.m3_live(device)
    chunks = chunks or r.load_chunks()
    sc = gpu.scorer(gpu.parse_config(llm1.T48)[1][0], device)
    dk = [r.emb_key("document", r.prefix_text(c, c["text"])) for c in chunks]
    docs = {k: enc(r.prefix_text(c, c["text"])) for k, c in zip(dk, chunks)}
    L = max(v.shape[0] for _, v in docs.values())
    D = torch.zeros(len(dk), L, 1024, dtype=torch.float16, device=device)
    mask = torch.zeros(len(dk), L, dtype=torch.bool, device=device)
    for i, k in enumerate(dk):
        v = docs[k][1]
        D[i, :len(v)], mask[i, :len(v)] = v, True

    def query_encoder(q: str):
        qd, qc = enc(q)
        s = torch.einsum("qd,nld->nql", qc, D).float().masked_fill(~mask[:, None, :], -math.inf).amax(-1).mean(-1)
        return qd, dict(zip(dk, (round(x, 6) for x in s.tolist())))

    def rerank(q: str, texts: list[str]):
        return [s for s, _ in sc([(q, t) for t in texts])]
    return LivePath(chunks, {k: docs[k][0] for k in dk}, query_encoder, rerank)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--compare", type=Path, help="host live-check file -> eval/results/Gen1_live_check.json")
    a = ap.parse_args()
    if not a.compare:
        ap.error("pick --compare")
    res = compare_file(a.compare)
    print(json.dumps({k: res[k] for k in ("n", "i_top6_identical", "ii_final_identical", "iii_digest_mismatch",
                                          "iv_llm_id_json_identical", "deploy_ready")}))
    for d in res["differences"]:
        print("  ", d["id"], "; ".join(d["causes"]))
    return 0


if __name__ == "__main__":
    sys.modules["live_backend"] = sys.modules["__main__"]
    sys.exit(main())
