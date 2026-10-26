"""GPU-1 (MILESTONES): work for the rented GPU host, and the local steps that prepare it.

  python gpu.py --anchor-ref                 local: write gpu_job/anchor_ref.json (texts and stored reference values)
  python gpu.py --anchors [--device cuda]    host (or local dry run on cpu): GPU-1 item 6 anchors -> gpu_job/out/s1.json

Run on the host from the unpacked job directory. Output is counts and pass / fail lines only (no question text).
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import embed  # noqa: E402
import retrieve  # noqa: E402
from retrieve import benchmark  # noqa: E402

JOB = ROOT / "gpu_job"
REF = JOB / "anchor_ref.json"
OUT = JOB / "out"
GRANITE = "granite"
N_VEC, N_M3, N_RR_Q, RR_TOP = 20, 20, 10, 20  # GPU-1 item 6
VEC_MIN_COS, M3_MIN_COS, M3_TOP, M3_MIN_EQUAL = 0.999, 0.99, 10, 18
N_FIVE = 5  # item 10 (S1) 5-question run
RR_PASS, RR_NEAR = (0.05, 0.99), (0.10, 0.98)  # (max |delta|, min Spearman)


# --- judgements (pure; tested) ---
def cos(a: list[float], b: list[float]) -> float:
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


def judge_vectors(got: list[list[float]], ref: list[list[float]], floor: float) -> dict:
    m = min(cos(g, r) for g, r in zip(got, ref))
    return {"min_cos": round(m, 5), "ok": m >= floor}


def spearman(a: list[float], b: list[float]) -> float:
    ra, rb = embed._ranks(a), embed._ranks(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    return num / math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))


def judge_rerank(got: list[float], ref: list[float]) -> dict:
    """GPU-1 item 6: pass / near miss (continue, labelled) / fail (stop)."""
    d, rho = max(abs(g - r) for g, r in zip(got, ref)), spearman(got, ref)
    verdict = ("pass" if d <= RR_PASS[0] and rho >= RR_PASS[1] else
               "near" if d <= RR_NEAR[0] and rho >= RR_NEAR[1] else "fail")
    return {"max_delta": round(d, 4), "spearman": round(rho, 4), "verdict": verdict}


def top_set(scores: dict[str, float], k: int = M3_TOP) -> set[str]:
    return {d for d, _ in sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:k]}


def judge_m3(got: list[dict], ref: list[list[str]]) -> dict:
    equal = sum(top_set(g) == set(r) for g, r in zip(got, ref))
    return {"top10_equal": equal, "of": len(ref), "ok": equal >= M3_MIN_EQUAL}


# --- local: reference file ---
def anchor_ref() -> Path:
    """Texts and stored values for the anchors. Questions come from v2 dev (seeded sample); nothing sealed."""
    chunks = retrieve.load_chunks()
    dev = benchmark.load_jsonl(benchmark.BENCH_V2)
    rnd = random.Random(0)
    docs = sorted({retrieve.prefix_text(c, c["text"]) for c in chunks})
    qs = [q["question"] for q in rnd.sample(dev, N_VEC)]
    gran = retrieve.load_vectors(GRANITE)
    m3v = retrieve.load_vectors("bge-m3")
    dsamp = rnd.sample(docs, N_VEC)
    k = embed.key
    m3s = {lane: retrieve.load_scores(lane, chunks) for lane in embed.M3_LANES}
    m3q = qs[:N_M3]
    rr = embed.load_rr("gte-rr", chunks)
    cand = retrieve.candidates(("granite",), RR_TOP, sets={"dev": [q for q in dev if q["question"] in set(qs[:N_RR_Q])]})["dev"]
    pairs = [(q, retrieve.prefix_text(c, c["text"])) for q, cs in cand for c in cs]
    missing = [p for p in pairs if embed.pair_key(*p) not in rr]
    if missing:
        raise SystemExit(f"{len(missing)} anchor pairs have no stored gte-rr score")
    ref = {
        "granite": {"revision": json.loads((embed.OUT / GRANITE / "meta.json").read_text("utf-8"))["revision"],
                    "documents": dsamp, "queries": qs,
                    "doc_vectors": [gran[k("document", t)] for t in dsamp],
                    "query_vectors": [gran[k("query", t)] for t in qs]},
        "bge-m3": {"revision": embed.M3["revision"], "documents": dsamp,
                   "dense": [m3v[k("document", t)] for t in dsamp],
                   "queries": m3q, "all_documents": docs,
                   "top10": {lane: [sorted(top_set(m3s[lane][k("query", q)])) for q in m3q] for lane in embed.M3_LANES}},
        "gte-rr": {"pairs": pairs, "logits": [rr[embed.pair_key(*p)][0] for p in pairs]},
    }
    JOB.mkdir(exist_ok=True)
    REF.write_text(json.dumps(ref, ensure_ascii=False) + "\n", "utf-8")
    print(f"anchor_ref: {len(dsamp)} documents, {len(qs)} questions, {len(pairs)} rerank pairs -> {REF}")
    return REF


# --- host: anchors ---
def _granite(ref: dict, device: str) -> dict:
    import torch
    from sentence_transformers import SentenceTransformer
    cfg = embed.LOCAL[GRANITE]
    m = SentenceTransformer(cfg["id"], device=device, revision=ref["revision"], model_kwargs={"torch_dtype": torch.float32})
    m.max_seq_length = cfg["max_seq_length"]
    d = m.encode_document(ref["documents"], batch_size=8, normalize_embeddings=True).tolist()
    q = m.encode_query(ref["queries"], batch_size=8, normalize_embeddings=True).tolist()
    return judge_vectors(d + q, ref["doc_vectors"] + ref["query_vectors"], VEC_MIN_COS)


def _m3(ref: dict, device: str) -> dict:
    import torch
    from huggingface_hub import hf_hub_download
    from transformers import AutoModel, AutoTokenizer
    rev = ref["revision"]
    tok = AutoTokenizer.from_pretrained(embed.M3["id"], revision=rev)
    model = AutoModel.from_pretrained(embed.M3["id"], revision=rev, dtype=torch.float32).to(device).eval()
    heads = {}
    for name, out in (("sparse", 1), ("colbert", 1024)):
        lin = torch.nn.Linear(1024, out)
        lin.load_state_dict(torch.load(hf_hub_download(embed.M3["id"], f"{name}_linear.pt", revision=rev), map_location="cpu"))
        heads[name] = lin.to(device).eval()

    def parts(text):
        enc = tok(text, return_tensors="pt", truncation=True, max_length=embed.M3["max_seq_length"]).to(device)
        with torch.inference_mode():
            h = model(**enc).last_hidden_state[0]
            w = torch.relu(heads["sparse"](h)).squeeze(-1)
            cv = torch.nn.functional.normalize(heads["colbert"](h[1:]), dim=-1)
            dense = torch.nn.functional.normalize(h[0], dim=-1)
        skip = {tok.cls_token_id, tok.eos_token_id, tok.pad_token_id, tok.unk_token_id}
        sp: dict[int, float] = {}
        for i, x in zip(enc["input_ids"][0].tolist(), w.tolist()):
            if i not in skip and x > 0:
                sp[i] = max(sp.get(i, 0.0), x)
        return sp, cv.half(), dense.float().cpu()

    dense = judge_vectors([parts(t)[2].tolist() for t in ref["documents"]], ref["dense"], M3_MIN_COS)
    docs = {embed.key("document", t): parts(t)[:2] for t in ref["all_documents"]}
    out = {"dense": dense}
    for lane, fn, i in (("m3-sparse", embed.sparse_score, 0), ("m3-colbert", embed.colbert_score, 1)):
        got = []
        for q in ref["queries"]:
            pq = parts(q)
            got.append({d: round(fn(pq[i], v[i]), 6) for d, v in docs.items()})
        out[lane] = judge_m3(got, ref["top10"][lane])
    return out


def torch_reranker(name: str, device: str, dtype_name: str = "float32"):
    """GPU-1 items 4 and 6: the pinned cross-encoder rebuilt as in Rerank amendment B, on `device`; returns
    (tokenizer, callable with the OvModel interface) so embed.rr_score can be reused unchanged."""
    import types
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    cfg = embed.RERANK[name]
    dtype = getattr(torch, dtype_name)
    if cfg["custom_code"]:
        embed.check_code(name)
    kw = {"revision": cfg["revision"]}
    extra = {"trust_remote_code": True, "code_revision": cfg["code_revision"]} if cfg["custom_code"] else {}
    tok = AutoTokenizer.from_pretrained(cfg["id"], **kw)
    loaded = AutoModelForSequenceClassification.from_pretrained(cfg["id"], **kw, **extra, dtype=dtype).eval()
    model = AutoModelForSequenceClassification.from_config(loaded.config, trust_remote_code=cfg["custom_code"], dtype=dtype)
    miss, unexp = model.load_state_dict(loaded.state_dict(), strict=False)
    if miss or unexp:
        raise SystemExit(f"{name}: rebuilt model: missing {list(miss)[:5]}, unexpected {list(unexp)[:5]}")
    if cfg.get("shim"):
        embed.shim_mask(model)
    model = model.to(device).eval()

    def call(input_ids, attention_mask):
        with torch.inference_mode():
            o = model(input_ids=torch.from_numpy(input_ids).to(device), attention_mask=torch.from_numpy(attention_mask).to(device))
        return types.SimpleNamespace(logits=o.logits.float().cpu().numpy())
    return tok, call


def _gte(ref: dict, device: str) -> dict:
    tok, call = torch_reranker("gte-rr", device)
    got = [s for s, _ in embed.rr_score(tok, call, [tuple(p) for p in ref["pairs"]])]  # max_length 512 (RR_MAXLEN)
    return judge_rerank(got, ref["logits"])


def five(ref: dict, device: str) -> dict:
    """GPU-1 item 10 (S1): 5 dev questions through granite (all chunks embedded on `device`) and the gte-rr
    rerank of the top RR_TOP. Timings only; quality is measured in S2 / S3."""
    import torch
    from sentence_transformers import SentenceTransformer
    g, docs, cfg = ref["granite"], ref["bge-m3"]["all_documents"], embed.LOCAL[GRANITE]
    m = SentenceTransformer(cfg["id"], device=device, revision=g["revision"], model_kwargs={"torch_dtype": torch.float32})
    m.max_seq_length = cfg["max_seq_length"]
    t = time.time()
    dv = m.encode_document(docs, batch_size=16, normalize_embeddings=True, convert_to_tensor=True)
    corpus_s = time.time() - t
    tok, call = torch_reranker("gte-rr", device)
    per = []
    for q in g["queries"][:N_FIVE]:
        t = time.time()
        qv = m.encode_query([q], normalize_embeddings=True, convert_to_tensor=True)[0]
        top = (dv @ qv).topk(RR_TOP).indices.tolist()
        embed.rr_score(tok, call, [(q, docs[i]) for i in top])
        per.append(time.time() - t)
    return {"questions": len(per), "chunks": len(docs), "corpus_embed_s": round(corpus_s, 1),
            "per_question_s_mean": round(sum(per) / len(per), 3), "per_question_s_max": round(max(per), 3)}


def anchors(device: str) -> dict:
    ref = json.loads(REF.read_text("utf-8"))
    res: dict = {"device": device}
    t0 = time.time()
    for name, fn in (("granite", _granite), ("bge-m3", _m3), ("gte-rr", _gte)):
        t = time.time()
        try:
            res[name] = fn(ref[name], device)
        except (Exception, SystemExit) as e:  # reported, not raised: the summary must come back (helpers raise SystemExit)
            res[name] = {"error": f"{type(e).__name__}: {e}"[:300]}
        res[name]["s"] = round(time.time() - t, 1)
        print(name, json.dumps(res[name]), flush=True)
    g, m, r = res["granite"], res["bge-m3"], res["gte-rr"]
    res["stop"] = not g.get("ok") or r.get("verdict") not in ("pass", "near")  # m3 failure is not a stop (item 6)
    if not res["stop"]:  # item 10 (S1): 5-question run of the dense + rerank path, timed
        try:
            res["five"] = five(ref, device)
        except (Exception, SystemExit) as e:
            res["five"] = {"error": f"{type(e).__name__}: {e}"[:300]}
        print("five", json.dumps(res["five"]), flush=True)
    res["m3_usable"] = bool(m.get("dense", {}).get("ok") and all(m.get(x, {}).get("ok") for x in embed.M3_LANES))
    res["total_s"] = round(time.time() - t0, 1)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "s1.json").write_text(json.dumps(res, indent=1) + "\n", "utf-8")
    print("ANCHORS", "STOP" if res["stop"] else "OK", "m3_usable" if res["m3_usable"] else "m3_unusable", flush=True)
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--anchor-ref", action="store_true")
    ap.add_argument("--anchors", action="store_true")
    ap.add_argument("--device", default="cuda")
    a = ap.parse_args()
    if a.anchor_ref:
        anchor_ref()
    if a.anchors:
        return 1 if anchors(a.device)["stop"] else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
