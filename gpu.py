"""GPU-1 (MILESTONES): work for the rented GPU host, and the local steps that prepare it.

  python gpu.py --anchor-ref                 local: write gpu_job/anchor_ref.json (texts and stored reference values)
  python gpu.py --anchors [--device cuda]    host (or local dry run on cpu): GPU-1 item 6 anchors -> gpu_job/out/s1.json

Run on the host from the unpacked job directory. Output is counts and pass / fail lines only (no question text).
"""
from __future__ import annotations

import argparse
import functools
import itertools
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


# --- S2 / S3 (GPU-1 items 3-7, 10): stores, scorers, measurements, scoring --------------------------------------
GPU_OUT, GPU_SEALED = ROOT / "index" / "gpu", ROOT / "index" / "gpu-sealed"  # item 6: never index/rerank/
GPU_MAXLEN, EMB_BATCH, RR_GPU_BATCH = 2048, 32, 16  # items 4 and 7
QUERIES = JOB / "queries.json"  # question texts for the host: the selection-set files (holdout_v4 only after the freeze)
TIMING = JOB / "timing.json"  # item 7: the Rerank item-0 sample, each question with the base first stage's top 50 (keys)
PAIRS = JOB / "pairs.json"  # item 5: the S3 pair list (keys only)
PAIRS_EXTRA = JOB / "pairs_extra.json"  # TMAX (operator 2026-10-27): pairs of lanes outside pairs.json, added to S3
STORED_DENSE = ("granite", "qwen3", "bge-m3", "harrier", "emb-gemma", "arctic-l2", "e5-large-i")  # item 3, timed on CUDA
RR_ORDER = ("gte-rr", "qwen3-rr-0.6b", "mxbai-rr-base", "bge-rr-m3", "qwen3-rr-4b", "mxbai-rr-large", "bge-rr-gemma",
            "qwen3-rr-8b")  # item 4 scoring order; the last is the quality ceiling (v2 dev + en dev, base, N = 20)
CEILING = "qwen3-rr-8b"
S3_HOURS = 6.0  # item 10 budget (about US$20)


def gpu_dir(name: str, sealed: bool = False, root: Path | None = None) -> Path:
    """Item 6: the CUDA stores; holdout_v4 pairs go to the sealed tree (Filter-2 S5b: `root`, index/gpu-sealed-v5/)."""
    d = (root or (GPU_SEALED if sealed else GPU_OUT)) / name
    if embed.RR_OUT in d.parents or d == embed.RR_OUT:
        raise SystemExit("the CUDA path never writes index/rerank/")
    return d


def _hash(obj) -> str:
    import hashlib
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def dense_settings(name: str) -> dict:
    c = embed.GPU_DENSE[name]
    return {"id": c["id"], "revision": c["revision"], "dtype": c["dtype"], "max_seq_length": GPU_MAXLEN,
            "representation": "prefix", "prompts": "sentence-transformers config of the card", "normalize": True}


def rr_gpu_settings(name: str) -> dict:
    """Everything that changes a stored GPU score (item 4): weights, dtype, max_length, the causal table row."""
    if name in embed.CAUSAL:
        c = embed.CAUSAL[name]
        return {k: c[k] for k in sorted(c) if k not in ("license", "params", "sources")} | \
            {"max_length": GPU_MAXLEN, "dtype": "bfloat16", "final_logits": "float32", "batch": RR_GPU_BATCH}
    c = embed.RERANK[name]
    return {"id": c["id"], "revision": c["revision"], "code_revision": c.get("code_revision"), "shim": c.get("shim"),
            "max_length": GPU_MAXLEN, "truncation": "only_second", "dtype": "float32", "activation": "identity",
            "representation": "prefix", "batch": RR_GPU_BATCH}


def store_meta(d: Path, settings: dict, chunks: list[dict]) -> dict:
    """meta.json of a CUDA store; refuses other settings or another chunk set (a clean directory is needed)."""
    p = d / "meta.json"
    meta = json.loads(p.read_text("utf-8")) if p.exists() else {}
    want = {"settings": _hash(settings), "corpus": retrieve.corpus_hash(chunks)}
    for k, v in want.items():
        if k in meta and meta[k] != v:
            raise SystemExit(f"{d.name}: store made with other {k}; use a clean directory")
    return meta | want | {"config": settings}


def save_meta(d: Path, meta: dict) -> None:
    d.mkdir(parents=True, exist_ok=True)
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, sort_keys=True, indent=1) + "\n", "utf-8")


def load_gpu_scores(name: str, chunks: list[dict], sealed: bool = False, d: Path | None = None) -> dict[str, tuple[float, bool]]:
    """pair key -> (score, truncated) of a CUDA rerank store (or the store at `d`, Filter-2 S5a returned scores);
    refuses other settings or another chunk set."""
    d = d or gpu_dir(name, sealed)
    store_meta(d, rr_gpu_settings(name), chunks)
    p = d / "scores.jsonl"
    out = {}
    lines = p.read_text("utf-8").splitlines() if p.exists() else []
    for i, line in enumerate(lines):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            if i == len(lines) - 1:  # a half-written last line after a stop; the pair is scored again
                break
            raise
        out[r["k"]] = (r["s"], bool(r.get("t")))
    return out


def gpu_append(d: Path, rows: list[tuple[str, float, bool]]) -> None:
    d.mkdir(parents=True, exist_ok=True)
    with (d / "scores.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        for k, s, t in rows:
            f.write(json.dumps({"k": k, "s": s} | ({"t": 1} if t else {})) + "\n")
        f.flush()


def texts(*files: Path) -> tuple[dict[str, str], dict[str, str]]:
    """Host: question key -> text (queries.json, or the given files) and chunk key -> prefix text (index/chunks.jsonl)."""
    qs = [q for f in (files or (QUERIES,)) for q in json.loads(f.read_text("utf-8"))]
    docs = {embed.key("document", retrieve.prefix_text(c, c["text"])): retrieve.prefix_text(c, c["text"])
            for c in retrieve.load_chunks()}
    return {embed.key("query", q): q for q in qs}, docs


# scorers: callable(pairs) -> [(score rounded to 6 decimals, chunk truncated)] in input order
def cross_scorer(name: str, device: str):
    tok, call = torch_reranker(name, device)
    return lambda pairs: embed.rr_score(tok, call, pairs, GPU_MAXLEN)


def causal_ids(tok, c: dict, q: str, d: str, max_length: int = GPU_MAXLEN) -> tuple[list[int], bool]:
    """Item 4: the card's prompt for one pair as token ids (embed.CAUSAL); only the chunk segment is cut, from its
    end, so that the suffix survives."""
    fill = {"query": q, "doc": d, "instruction": c.get("instruction") or ""}
    segs = [tok(x.format(**fill), add_special_tokens=False)["input_ids"] for x in c["segments"]]
    fixed = sum(len(x) for i, x in enumerate(segs) if i != c["cut"]) + bool(c.get("bos"))
    room = max_length - fixed
    if room <= 0:
        raise ValueError("question and template leave no room for the chunk")
    cut = len(segs[c["cut"]]) > room
    segs[c["cut"]] = segs[c["cut"]][:room]
    return ([tok.bos_token_id] if c.get("bos") else []) + [t for x in segs for t in x], cut


def causal_scorer(name: str, device: str):
    """Item 4: bf16 weights; the last position's hidden state times the positive (and negative) lm_head rows in fp32;
    score = logit(positive) - logit(negative), or logit(positive) when the card has no negative token."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    c = embed.CAUSAL[name]
    tok = AutoTokenizer.from_pretrained(c["id"], revision=c["revision"])
    model = AutoModelForCausalLM.from_pretrained(c["id"], revision=c["revision"], dtype=torch.bfloat16).to(device).eval()
    tid = lambda s: tok(s, add_special_tokens=False)["input_ids"]  # noqa: E731
    pos = tid(c["positive"])
    neg = tid(c["negative"]) if c.get("negative") else None
    if len(pos) != 1 or (neg is not None and len(neg) != 1):
        raise SystemExit(f"{name}: the positive / negative strings are not single tokens")
    rows = model.get_output_embeddings().weight[[pos[0], *(neg or [])]].float()
    cap = getattr(model.config, "final_logit_softcapping", None)
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id

    def score(pairs):
        order = sorted(range(len(pairs)), key=lambda i: len(pairs[i][1]))
        out: list = [None] * len(pairs)
        for s in range(0, len(order), RR_GPU_BATCH):
            idx = order[s:s + RR_GPU_BATCH]
            built = [causal_ids(tok, c, *pairs[i]) for i in idx]
            n = max(len(x) for x, _ in built)
            ids = torch.tensor([[pad] * (n - len(x)) + x for x, _ in built], device=device)  # left padding
            mask = torch.tensor([[0] * (n - len(x)) + [1] * len(x) for x, _ in built], device=device)
            posn = (mask.cumsum(1) - 1).clamp(min=0)
            with torch.inference_mode():
                h = model.get_decoder()(input_ids=ids, attention_mask=mask, position_ids=posn,
                                       use_cache=False).last_hidden_state[:, -1].float()
                lg = h @ rows.T
                if cap:
                    lg = torch.tanh(lg / cap) * cap
                v = (lg[:, 0] - lg[:, 1]) if neg else lg[:, 0]
            vals = [float(x) for x in v.cpu()]
            if not all(math.isfinite(x) for x in vals):
                raise ValueError("non-finite rerank score; nothing stored")
            for i, x, (_, t) in zip(idx, vals, built):
                out[i] = (round(x, 6), t)
        return out
    return score


def scorer(name: str, device: str):
    return causal_scorer(name, device) if name in embed.CAUSAL else cross_scorer(name, device)


def smoke(score) -> dict:
    """Item 4: on the 8 fixed triples (Rerank amendment B), relevant must score above irrelevant in all 8."""
    s = [x for x, _ in score([p for q, rel, irr in embed.RR_CHECK_TRIPLES for p in ((q, rel), (q, irr))])]
    ok = sum(s[2 * i] > s[2 * i + 1] for i in range(len(embed.RR_CHECK_TRIPLES)))
    return {"relevant_above": ok, "of": len(embed.RR_CHECK_TRIPLES), "ok": ok == len(embed.RR_CHECK_TRIPLES)}


def _free():
    import gc
    import torch
    gc.collect()
    if torch.cuda.is_available():  # the local CPU dry run has no CUDA
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()


def _gb() -> float:
    import torch
    return round(torch.cuda.max_memory_reserved() / 1024 ** 3, 2) if torch.cuda.is_available() else None


def dense_maxlen(name: str) -> int:
    """Item 7: 2048, or the model's own limit when smaller (e5-large-i: 512 positions)."""
    return min(GPU_MAXLEN, (embed.LOCAL.get(name) or {}).get("max_seq_length") or GPU_MAXLEN)


def dense_model(name: str, device: str):
    import torch
    from sentence_transformers import SentenceTransformer
    if name in embed.GPU_DENSE:
        c = embed.GPU_DENSE[name]
        rev, dtype, prompts = c["revision"], c["dtype"], None
    else:
        c = embed.LOCAL[name]
        meta = json.loads((embed.OUT / name / "meta.json").read_text("utf-8"))
        rev, dtype, prompts = meta["revision"], meta["dtype"], c["prompts"]
    m = SentenceTransformer(c["id"], device=device, revision=rev, model_kwargs={"torch_dtype": getattr(torch, dtype)})
    m.max_seq_length = dense_maxlen(name)
    m[0].auto_model.config.use_cache = False  # no KV cache in a scoring pass (it would inflate the item-7 memory)
    if prompts is not None:
        m.prompts = dict(prompts)
    return m


def _timed(fn) -> float:
    import torch
    sync = torch.cuda.synchronize if torch.cuda.is_available() else (lambda: None)
    sync()
    t = time.perf_counter()
    fn()
    sync()
    return time.perf_counter() - t


def measure_dense(name: str, device: str, sample: list[str], docs: list[str]) -> dict:
    """Item 7: warm-up batch of EMB_BATCH (longest chunks), then the median seconds to embed one question."""
    import statistics
    _free()
    m = dense_model(name, device)
    m.encode_document(sorted(docs, key=len)[-EMB_BATCH:], batch_size=EMB_BATCH, normalize_embeddings=True)
    enc = m.encode_query
    times = [_timed(lambda q=q: enc([q], normalize_embeddings=True)) for q in sample]
    out = {"gb": _gb(), "query_median_s": round(statistics.median(times), 4), "n": len(times), "max_length": dense_maxlen(name),
           "attn": getattr(m[0].auto_model.config, "_attn_implementation", None)}
    return out  # the model is freed when this frame ends; s2() calls _free() after every step


def measure_rr(name: str, score, timing: list[tuple[str, list[str]]]) -> dict:
    """Item 7: one warm-up batch, then per N the median added seconds per question; seconds per pair from N = 50."""
    import statistics
    q0, d0 = timing[0]
    score([(q0, d) for d in d0[:RR_GPU_BATCH]])
    med, total, npairs = {}, 0.0, 0
    for n in retrieve.RERANK_N:
        times = [_timed(lambda q=q, ds=ds: score([(q, d) for d in ds[:n]])) for q, ds in timing]
        med[str(n)] = round(statistics.median(times), 4)
        if n == max(retrieve.RERANK_N):
            total, npairs = sum(times), sum(min(n, len(ds)) for _, ds in timing)
    return {"gb": _gb(), "median_s": med, "s_per_pair": round(total / npairs, 5), "n": len(timing)}


def embed_lane(name: str, device: str, qtext: dict[str, str], docs: dict[str, str]) -> dict:
    """S2: a new GPU lane's vectors of every chunk (prefix) and every shipped question, appended (resumable)."""
    chunks = retrieve.load_chunks()
    d = gpu_dir(name)
    meta = store_meta(d, dense_settings(name), chunks)
    have = embed.load_store(d / "vectors.jsonl")
    m = dense_model(name, device)
    tok = m.tokenizer
    for kind, items in (("document", docs), ("query", qtext)):
        todo = sorted((t for k, t in items.items() if k not in have), key=len)
        enc = m.encode_document if kind == "document" else m.encode_query
        for s in range(0, len(todo), EMB_BATCH):
            batch = todo[s:s + EMB_BATCH]
            d.mkdir(parents=True, exist_ok=True)
            embed.append(d / "vectors.jsonl", [(embed.key(kind, t), v) for t, v in
                                               zip(batch, enc(batch, batch_size=EMB_BATCH, normalize_embeddings=True))])
        print(f"{name} {kind}: {len(todo)} new, {len(items)} total", flush=True)
    pr = m.prompts.get("query", "")
    over = [k for k, t in docs.items() if len(tok(t)["input_ids"]) > GPU_MAXLEN]
    c = embed.GPU_DENSE[name]
    meta.update({"model_id": c["id"], "revision": c["revision"], "license": c["license"], "dtype": c["dtype"],
                 "max_seq_length": GPU_MAXLEN, "dim": m.get_embedding_dimension(), "prompt_names": sorted(m.prompts),
                 "truncated": {"prefix": len(over), "query": sum(len(tok(pr + q)["input_ids"]) > GPU_MAXLEN for q in qtext.values())},
                 "truncated_keys": sorted(over), "backend": "cuda-torch"})
    save_meta(d, meta)
    del m
    _free()
    return {"documents": len(docs), "queries": len(qtext), "truncated": meta["truncated"]}


def s2(device: str, only: set | None = None, limit: int | None = None) -> dict:
    """Session S2 on the host: new-lane vectors, item-7 measurements of every dense model and reranker, smoke checks."""
    qtext, docs = texts()
    tm = json.loads(TIMING.read_text("utf-8"))[:limit]
    sample = [qtext[k] for k, _ in tm]
    timing = [(qtext[k], [docs[x] for x in ds]) for k, ds in tm]
    if limit:  # local dry run (item 10): a few questions
        qtext = dict(list(qtext.items())[:limit])
    res: dict = {"device": device, "embed": {}, "dense": {}, "rerank": {}}
    t0 = time.time()
    keep = lambda n: only is None or n in only  # noqa: E731  (dry run: the small models only)
    steps = [("embed", n, lambda n=n: embed_lane(n, device, qtext, docs)) for n in embed.GPU_DENSE if keep(n)]
    steps += [("dense", n, lambda n=n: measure_dense(n, device, sample, list(docs.values())))
              for n in (*STORED_DENSE, *embed.GPU_DENSE) if keep(n)]
    for name in filter(keep, RR_ORDER):
        def rr(name=name):
            _free()
            sc = scorer(name, device)
            out = {"smoke": smoke(sc)}
            out |= measure_rr(name, sc, timing)
            return out
        steps.append(("rerank", name, rr))
    for part, name, fn in steps:
        t = time.time()
        try:
            res[part][name] = fn()
        except (Exception, SystemExit) as e:  # reported, not raised: the other models still run
            res[part][name] = {"error": f"{type(e).__name__}: {e}"[:300]}
        res[part][name]["s"] = round(time.time() - t, 1)
        _free()
        print(part, name, json.dumps(res[part][name]), flush=True)
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "s2.json").write_text(json.dumps(res, indent=1) + "\n", "utf-8")  # partial results survive a stop
    res["total_s"] = round(time.time() - t0, 1)
    (OUT / "s2.json").write_text(json.dumps(res, indent=1) + "\n", "utf-8")
    bad = [f"{p}:{n}" for p in ("embed", "dense", "rerank") for n, x in res[p].items() if "error" in x]
    print("S2", "OK" if not bad else "ERRORS " + ",".join(bad), flush=True)
    return res


def plan_models(order: list[str], n_pairs: dict[str, int], s_per_pair: dict[str, float], hours: float) -> dict:
    """Item 10 budget rule: models in item-4 order; a model whose estimate does not fit what is left of the budget is
    dropped (and every later model is still tried). Returns model -> estimated hours or None (dropped)."""
    left, out = hours, {}
    for m in order:
        h = n_pairs[m] * s_per_pair[m] / 3600 if m in s_per_pair else None
        out[m] = round(h, 3) if h is not None and h <= left + 1e-9 else None
        if out[m] is not None:
            left -= h
    return out


def _repair(path: Path) -> None:
    """Drop a half-written last line (a stop during a write) so the next append starts on a fresh line."""
    if path.exists() and path.stat().st_size:
        data = path.read_bytes()
        if not data.endswith(b"\n"):
            path.write_bytes(data[:data.rfind(b"\n") + 1])


def s3_model(name: str, device: str, pairs: list, qtext: dict, docs: dict, m2: dict, end: float, chunks: list,
             sealed: bool = False, root: Path | None = None) -> dict:
    """One reranker of S3 (S4: `sealed`, the holdout_v4 pairs into index/gpu-sealed/; Filter-2 S5b: `root`); returns its
    status record."""
    st = {"pairs": len(pairs)}
    if "error" in m2 or not (m2.get("smoke") or {}).get("ok"):
        return st | {"run": "not run: " + ("pipeline suspect (smoke check)" if m2.get("smoke") else "no S2 measurement")}
    d = gpu_dir(name, sealed, root)
    _repair(d / "scores.jsonl")
    have = load_gpu_scores(name, chunks, d=d)
    back = {embed.pair_key(qtext[q], docs[c]): (qtext[q], docs[c]) for q, c in pairs}
    todo = sorted(set(back) - set(have))
    if not todo:
        return st | {"scored": len(back), "run": "run"}
    est = len(todo) * m2["s_per_pair"]
    if time.time() + est > end:
        return st | {"run": f"not run: estimate {est / 3600:.2f} h does not fit the remaining budget"}
    save_meta(d, store_meta(d, rr_gpu_settings(name), chunks) | {"license": (embed.CAUSAL.get(name) or embed.RERANK[name])["license"]})
    sc = scorer(name, device)
    st["smoke"] = smoke(sc)
    if not st["smoke"]["ok"]:
        return st | {"run": "not run: pipeline suspect (smoke check)"}
    todo.sort(key=lambda k: len(back[k][1]))  # globally by chunk length
    step = RR_GPU_BATCH * 8
    for s in range(0, len(todo), step):
        if time.time() > end:
            break
        ks = todo[s:s + step]
        gpu_append(d, [(k, *v) for k, v in zip(ks, sc([back[k] for k in ks]))])
        if s % (step * 25) == 0:
            print(f"{name}: {s + len(ks)}/{len(todo)}", flush=True)
    done = len(set(load_gpu_scores(name, chunks, d=d)) & set(back))
    return st | {"scored": done, "run": "run" if done == len(back) else f"not run: stopped at {done}/{len(back)} (budget)"}


def s3(device: str, hours: float, deadline: float | None, limit: int | None = None) -> dict:
    """Session S3 on the host: every reranker scores its pairs once (item-4 order), length-sorted, appended per batch
    (resumable by key); stops at `hours` of wall time counted from the first start (kept in out/s3.json across
    restarts) or the deadline; a model not finished, or one that raises, is `not run` and the next model runs."""
    qtext, docs = texts()
    plan, extra = json.loads(PAIRS.read_text("utf-8")), load_extra()
    s2r = json.loads((OUT / "s2.json").read_text("utf-8"))["rerank"]
    chunks = retrieve.load_chunks()
    prev = json.loads((OUT / "s3.json").read_text("utf-8")) if (OUT / "s3.json").exists() else {}
    t0 = prev.get("start", time.time())
    end = min(t0 + hours * 3600, deadline or float("inf"))
    res: dict = {"device": device, "hours": hours, "start": t0, "models": {}}
    OUT.mkdir(parents=True, exist_ok=True)
    for name in RR_ORDER:
        pairs = (plan["ceiling"] if name == CEILING else plan["pairs"])[:limit]
        try:
            st = s3_model(name, device, pairs, qtext, docs, s2r.get(name) or {}, end, chunks)
        except (Exception, SystemExit) as e:  # reported, not raised: the next model still runs
            st = {"pairs": len(pairs), "run": f"not run: error {type(e).__name__}: {e}"[:300]}
        res["models"][name] = st
        _free()
        print(name, json.dumps(st), flush=True)
        (OUT / "s3.json").write_text(json.dumps(res, indent=1) + "\n", "utf-8")
    if extra["pairs"] or extra["ceiling_full"]:  # TMAX: own status, so an unfinished extra run never touches T48 / T24
        res["models_extra"] = {}
        for name in RR_ORDER:
            if name == CEILING and not extra["ceiling_full"]:
                continue
            pairs = (plan["pairs"] + extra["pairs"] if name == CEILING else extra["pairs"])[:limit]
            try:
                st = s3_model(name, device, pairs, qtext, docs, s2r.get(name) or {}, end, chunks)
            except (Exception, SystemExit) as e:
                st = {"pairs": len(pairs), "run": f"not run: error {type(e).__name__}: {e}"[:300]}
            res["models_extra"][name] = st
            _free()
            print(f"{name}.extra", json.dumps(st), flush=True)
            (OUT / "s3.json").write_text(json.dumps(res, indent=1) + "\n", "utf-8")
    res["total_s"] = round(time.time() - t0, 1)
    (OUT / "s3.json").write_text(json.dumps(res, indent=1) + "\n", "utf-8")
    print("S3 done", {m: x["run"] for m, x in res["models"].items()}, flush=True)
    return res


# --- local: S2 inputs, tier limits, the S3 pair list (GPU-1 items 2, 5) -------------------------------------------
CUDA_TIERS = {"T48": {"gb": 16.0, "s": 1.0}, "T24": {"gb": 6.0, "s": 0.4},  # item 2 (claude_2's limits)
              "TMAX": {"gb": float("inf"), "s": float("inf")}}  # operator 2026-10-27: no hardware limit, quality only
PAIR_TIERS = ("T48", "T24")  # tiers that set the S3 pair list (pairs.json); TMAX lanes outside it come from PAIRS_EXTRA
CONTEXT_GB = 0.5  # item 7: one CUDA context per config
LOCAL_TIERS = ("TIGPU", "TCPU")  # item 2: Dense-2 live limits (retrieve.LIVE_GB, LIVE_S) on the stored lanes
NO_TIER = ("qwen3-4b",)  # item 3: GGUF, CPU only, reported, eligible in no tier


def lanes_all() -> tuple[str, ...]:
    return (*STORED_DENSE, *retrieve.LANE_MODEL, "qwen3-4b", *embed.GPU_DENSE)


def first_stage(lanes: tuple[str, ...]) -> dict[str, tuple]:
    """Item 5: Dense-2 item 4 (b) BM25 + one lane, (c) BM25 + two lanes, (d) BM25 + the three bge-m3 outputs."""
    out = {retrieve._cname(("bm25", m)): ("bm25", m) for m in lanes}
    out |= {retrieve._cname(("bm25", a, b)): ("bm25", a, b) for a, b in itertools.combinations(lanes, 2)}
    if {"bge-m3", *retrieve.LANE_MODEL} <= set(lanes):
        out[retrieve._cname(("bm25", "bge-m3", *retrieve.LANE_MODEL))] = ("bm25", "bge-m3", *retrieve.LANE_MODEL)
    return out


def models_of(lanes: tuple) -> list[str]:
    """Item 7: distinct models (BM25 counts 0; bge-m3 dense, sparse and colbert are one model)."""
    return sorted({retrieve.LANE_MODEL.get(x, x) for x in lanes if x != "bm25"})


def cuda_cost(lanes: tuple, dense: dict, rr: str | None = None, n: int | None = None, rmeas: dict | None = None):
    """Item 7: (GB, seconds) of a config = sums over its distinct models + one context; None when a model has no
    CUDA measurement (GGUF qwen3-4b, an S2 error)."""
    ms = models_of(lanes)
    if any(m in NO_TIER or dense.get(m, {}).get("gb") is None for m in ms):  # error, or a CPU dry run
        return None
    gb, s = sum(dense[m]["gb"] for m in ms) + CONTEXT_GB, sum(dense[m]["query_median_s"] for m in ms)
    if rr:
        x = (rmeas or {}).get(rr) or {}
        if x.get("gb") is None or str(n) not in (x.get("median_s") or {}):
            return None
        gb, s = gb + x["gb"], s + x["median_s"][str(n)]
    return round(gb, 2), round(s, 4)


def in_tier(tier: str, cost) -> bool:
    lim = CUDA_TIERS[tier]
    return cost is not None and cost[0] <= lim["gb"] + 1e-9 and cost[1] <= lim["s"] + 1e-9


def local_live() -> dict:
    """Dense-2 item-0 measurements (meta.json `live`) of the stored lanes that TIGPU / TCPU may use."""
    out = {}
    for m in STORED_DENSE:
        lv = json.loads((embed.OUT / m / "meta.json").read_text("utf-8")).get("live")
        if lv:
            out[m] = {"need_gb": lv["need_gb"], "query_median_s": lv["query_median_s"]}
    return out


def local_ok(lanes: tuple, live: dict) -> bool:
    """TIGPU / TCPU first stage: stored lanes only (no GGUF, no live path for the m3 heads), Dense-2 live limits."""
    if any(x not in live for x in lanes if x != "bm25"):
        return False
    return retrieve.live(lanes[1:], live)["eligible"]


def eligible_lanes(dense: dict, live: dict) -> list[str]:
    """Item 5: lanes of some first-stage config inside some tier's limits."""
    keep = set()
    for ls in first_stage(lanes_all()).values():
        c = cuda_cost(ls, dense)
        if any(in_tier(t, c) for t in PAIR_TIERS) or local_ok(ls, live):
            keep |= set(ls[1:])
    return sorted(keep)


def selection_sets() -> dict[str, list[dict]]:
    """Item 1: v2 dev, en dev, holdout_v2, holdout_v3 (all seen; holdout_v4 is not part of it)."""
    files = {"dev": benchmark.BENCH_V2, "dev_en": benchmark.BENCH_EN, "holdout_v2": benchmark.HOLDOUT_V2,
             "holdout_v3": benchmark.HOLDOUT_V3}
    return {s: benchmark.load_jsonl(f) for s, f in files.items() if f.exists()}


def answerable(q: dict) -> bool:
    return q.get("answerability") == "answerable"


def s2_inputs() -> None:
    """Local, before S2: the question texts for the host and the item-7 timing sample (keys)."""
    qs = sorted(set(embed.queries()))  # holdout_v4 only after the freeze (embed.queries_v4)
    JOB.mkdir(exist_ok=True)
    QUERIES.write_text(json.dumps(qs, ensure_ascii=False) + "\n", "utf-8")
    cand = retrieve.candidates(retrieve.path_dense(), max(retrieve.RERANK_N), sets={"dev": retrieve.rr_sample()})["dev"]
    tm = [[embed.key("query", q), [embed.key("document", retrieve.prefix_text(c, c["text"])) for c in cs]] for q, cs in cand]
    TIMING.write_text(json.dumps(tm) + "\n", "utf-8")
    print(f"s2 inputs: {len(qs)} questions, timing sample {len(tm)} questions -> {QUERIES.name}, {TIMING.name}")


def lane_obj(m: str, chunks: list[dict], sw: tuple):
    if m == "bm25":
        return retrieve.Cached(retrieve.BM25(chunks, analyzer=retrieve.Analyzer(sw)))
    if m in retrieve.LANE_MODEL:
        return retrieve.Cached(retrieve.Scored(chunks, retrieve.load_scores(m, chunks), sw))
    store = embed.load_store(gpu_dir(m) / "vectors.jsonl") if m in embed.GPU_DENSE else retrieve.load_vectors(m)
    return retrieve.Cached(retrieve.Dense(chunks, store, prefix=True, switches=sw))


def build_pairs(limit: int | None = None, sw: tuple = retrieve.DEFAULT) -> dict:
    """Local, after S2: item 5 pair list. Per selection-set answerable question, the union of every eligible lane's own
    top 50 (BM25 included); the base first stage's top 50 for the non-answerable questions of dev, holdout_v2 and
    holdout_v3; the ceiling model's list (v2 dev + en dev, base, N = 20). Keys only; counts and hours printed."""
    chunks = retrieve.load_chunks()
    s2r = json.loads((OUT / "s2.json").read_text("utf-8"))
    lanes = ["bm25", *eligible_lanes(s2r["dense"], local_live())]
    dk = lambda c: embed.key("document", retrieve.prefix_text(c, c["text"]))  # noqa: E731
    base = retrieve.Cached(retrieve.path_lane(chunks, ("granite",), sw))
    objs = {m: lane_obj(m, chunks, sw) for m in lanes}
    pairs, ceiling = set(), set()
    for s, qs in selection_sets().items():
        for q in qs[:limit]:
            qk = embed.key("query", q["question"])
            if answerable(q):
                for lane in objs.values():
                    pairs |= {(qk, dk(c)) for _, c in lane.search(q["question"], retrieve.RRF_DEPTH)}
            elif s != "dev_en":
                pairs |= {(qk, dk(c)) for _, c in base.search(q["question"], retrieve.RRF_DEPTH)}
            if s in ("dev", "dev_en"):
                ceiling |= {(qk, dk(c)) for _, c in base.search(q["question"], 20)}
    out = {"lanes": lanes, "pairs": sorted(pairs), "ceiling": sorted(ceiling)}
    PAIRS.write_text(json.dumps(out) + "\n", "utf-8")
    rmeas = s2r["rerank"]
    spp = {m: x["s_per_pair"] for m, x in rmeas.items() if "s_per_pair" in x and (x.get("smoke") or {}).get("ok")}
    n = {m: len(out["ceiling"] if m == CEILING else out["pairs"]) for m in RR_ORDER}
    plan = plan_models(list(RR_ORDER), n, spp, S3_HOURS)
    print(f"pairs: {len(pairs)} (ceiling list {len(ceiling)}), lanes {len(lanes) - 1}: {', '.join(lanes[1:])}")
    for m in RR_ORDER:
        est = round(n[m] * spp[m] / 3600, 3) if m in spp else None
        print(f"  {m}: {n[m]} pairs, estimate {est} h, {'planned' if plan[m] is not None else 'dropped'}")
    print(f"  planned total {sum(h for h in plan.values() if h):.2f} h of {S3_HOURS} h")
    return out


# --- local: --gpu1 selection (GPU-1 items 0, 8, 9, 11) -----------------------------------------------------------
TARGET_HIT, TARGET_MIN, TARGET_CONT = 0.98, 0.97, 0.01  # item 0 (claude_2's numbers)
GUARD_TOP, BOOT_N, OPT_N = 20, 10000, 200  # item 8
REPORT_MIN_N = 8  # item 11: categories with n < 8 are not reported
METRICS = ("EH1", "EH6", "EH8", "EH10", "EH12", "EMRR", "Hit1", "C6", "R50")  # per-question vector rows
GPU1_RESULTS = ROOT / "eval" / "results" / "GPU1.json"


def q_metrics(q: dict, hits: list, first50: list) -> list[float]:
    """Item 0: one question's 0/1 (or fraction) metrics. EvidenceHit@k for k in 8 / 10 / 12 comes from this function,
    not from benchmark.KS; C6 is NaN when the question has no forbidden product; R50 = evidence in the config's own
    first-stage top 50 (config_recall@50)."""
    ranked = [c for _, c in hits[:12]]
    e = benchmark.evidence_rank(ranked, q["relevant"])
    r = benchmark.first_rank(ranked[:6], {(x["doc_id"], x["section_index"]) for x in q["relevant"]})
    forb = benchmark.forbidden_docs(q)
    hit = lambda k: float(e is not None and e <= k)  # noqa: E731
    c6 = sum(c["doc_id"] in forb for c in ranked[:6]) / 6 if forb else float("nan")
    r50 = float(benchmark.evidence_rank([c for _, c in first50], q["relevant"]) is not None)
    return [hit(1), hit(6), hit(8), hit(10), hit(12), 1.0 / e if e and e <= 6 else 0.0, float(r == 1), c6, r50]


_IDX: dict = {}


def boot_idx(n: int, b: int = BOOT_N, seed: int = 0):
    """Resample indexes, one fixed matrix per sample size (seeded): every interval of a size uses the same draws."""
    import numpy as np
    if (n, b, seed) not in _IDX:
        _IDX[(n, b, seed)] = np.random.default_rng(seed).integers(0, n, size=(b, n))
    return _IDX[(n, b, seed)]


def paired(a, b) -> dict:
    """Item 8: paired bootstrap 95 % interval of mean(a - b) over the questions where both are defined, with the
    exact paired counts (better / worse / same)."""
    import numpy as np
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = ~(np.isnan(a) | np.isnan(b))
    d = (a - b)[ok]
    if not len(d):
        return {"interval": None, "n": 0, "better": 0, "worse": 0, "same": 0, "mean": None}
    means = np.sort(d[boot_idx(len(d))].mean(axis=1))
    return {"interval": [round(float(means[int(0.025 * BOOT_N)]), 4), round(float(means[int(0.975 * BOOT_N) - 1]), 4)],
            "n": int(len(d)), "mean": round(float(d.mean()), 4),
            "better": int((d > 0).sum()), "worse": int((d < 0).sum()), "same": int((d == 0).sum())}


def guards(cfg, base, en_mask) -> dict:
    """Item 8 guards against the tier's base: Contamination@6 (interval wholly above 0 = fail) and English
    EvidenceHit@6 on en dev (interval wholly below 0 = fail; reported, not applied, without en dev)."""
    i, j = METRICS.index("C6"), METRICS.index("EH6")
    cont = paired(cfg[i], base[i])
    en = paired(cfg[j][en_mask], base[j][en_mask]) if en_mask.any() else None
    c_fail = cont["interval"] is not None and cont["interval"][0] > 0
    e_fail = en is not None and en["interval"] is not None and en["interval"][1] < 0
    return {"contamination": cont, "english": en, "english_applied": en is not None,
            "pass": not c_fail and not e_fail,
            "reason": "; ".join(r for r, bad in (("Contamination@6 above base", c_fail), ("English EvidenceHit@6 below base", e_fail)) if bad)}


def order_key(c: str, info: dict) -> tuple:
    """Item 8 order: pooled EvidenceHit@6, then EvidenceMRR (both higher first), fewer distinct models, fewer parameters,
    less time, name."""
    x = info[c]
    return (-x["EH6"], -x["EMRR"], x["n_models"], x["params"], x["s"], c)


def select_tier(pool: list[str], info: dict, vec: dict, base: str, en_mask) -> dict:
    """Item 8: the first config in the order that passes both guards; guards for the first GUARD_TOP and the base;
    `recommendation` = the simplest config of the tie group (EvidenceHit@6 interval against the selection includes 0)
    among the guarded configs that pass."""
    order = sorted(pool, key=lambda c: order_key(c, info))
    top = order[:GUARD_TOP]
    g = {c: guards(vec[c], vec[base], en_mask) for c in dict.fromkeys([*top, base])}
    verdict = next((c for c in top if g[c]["pass"]), None)
    out = {"pool": len(pool), "order": top, "guards": g, "verdict": verdict,
           "reason": None if verdict else ("empty pool" if not pool else f"no eligible config (all {len(top)} guarded configs fail)")}
    if verdict:
        j = METRICS.index("EH6")
        vs = {c: paired(vec[c][j], vec[verdict][j]) for c in top if c != verdict}
        tied = [verdict] + [c for c in top if c != verdict and g[c]["pass"] and vs[c]["interval"][0] <= 0 <= vs[c]["interval"][1]]
        out["vs_selection"] = vs
        out["tie_group"] = tied
        out["recommendation"] = min(tied, key=lambda c: (info[c]["n_models"], info[c]["params"], info[c]["s"], c))
        out["recommendation_note"] = "claude_2 reading: simplest inside the tie group; the verdict is the rule"
    return out


def optimism(mat, n: int = OPT_N, seed: int = 0) -> dict:
    """Item 8: argmax of pooled EvidenceHit@6 on bootstrap resamples (integer weights); the mean drop of the chosen
    config from its in-bag to its out-of-bag score. mat: configs x questions (0/1)."""
    import numpy as np
    mat = np.asarray(mat, float)
    rng = np.random.default_rng(seed)
    q = mat.shape[1]
    drops = []
    for _ in range(n):
        w = np.bincount(rng.integers(0, q, size=q), minlength=q)
        oob = w == 0
        if not oob.any():
            continue
        inbag = mat @ w / w.sum()
        best = int(np.argmax(inbag))
        drops.append(inbag[best] - mat[best, oob].mean())
    return {"resamples": len(drops), "mean_drop": round(float(np.mean(drops)), 4) if drops else None, "seed": seed}


def target_label(hit: float | None, cont: float | None) -> str:
    """Item 0: met (>= 0.98 and <= 0.01), minimum (>= 0.97 and <= 0.01), or not met."""
    if hit is None:
        return "not scored"
    ok_c = cont is None or cont <= TARGET_CONT + 1e-9
    return "met" if hit >= TARGET_HIT - 1e-9 and ok_c else "minimum met" if hit >= TARGET_MIN - 1e-9 and ok_c else "not met"


def freeze_committed(path: Path | None = None) -> bool:
    """Item 6: GPU1_freeze.json exists, is tracked by git and has no uncommitted change."""
    return benchmark.freeze_committed(path, ROOT)


def load_sealed_scores(name: str, chunks: list[dict]) -> dict:
    """Item 6: holdout_v4 pairs; refused until the freeze file is committed."""
    if not freeze_committed():
        raise SystemExit("index/gpu-sealed/ is read only after eval/results/GPU1_freeze.json is committed")
    return load_gpu_scores(name, chunks, sealed=True)


def seal_cats(by: dict[str, dict]) -> dict:
    """Item 11: categories (or documents) with n < REPORT_MIN_N are not reported."""
    return {k: (v if v.get("n", 0) >= REPORT_MIN_N else {"n": v.get("n", 0), "reported": False}) for k, v in by.items()}


OV = "gte-rr-ov"  # TIGPU / TCPU base store: index/rerank/gte-rr (OpenVINO f16, 512)
TIGPU_N, RR_LOCAL_S, RR_LOCAL_GB = (10, 20), 5.0, 4.0  # item 2 (Rerank live limits)


def fast_scorer(store: dict, dkey: dict[str, str]):
    """retrieve.stored_scorer with the chunk keys precomputed (the same pair keys, hashed once)."""
    qk = functools.lru_cache(maxsize=None)(lambda q: embed.key("query", q))

    def score(q: str, cs: list[dict]) -> list[float]:
        k = qk(q)
        try:
            return [store[k + dkey[c["chunk_id"]]][0] for c in cs]
        except KeyError:
            raise retrieve.NotScored("rerank score not stored") from None
    return score


def params_of(m: str) -> float:
    if m in embed.GPU_DENSE:
        return embed.GPU_DENSE[m]["params"]
    if m in embed.CAUSAL:
        return embed.CAUSAL[m]["params"]
    if m in embed.RERANK:
        return embed.RERANK[m]["params"]
    return retrieve.DENSE[m][1]


def tier_cost(tier: str, ls: tuple, rr: tuple | None, dense: dict, rmeas: dict, live: dict, local_rr: dict):
    """(GB, seconds, reason) of a config in a tier; reason None = inside the limits."""
    m, mode, n = rr or (None, None, None)
    if tier in CUDA_TIERS:
        if m == OV:
            return None, None, "OpenVINO store is for TIGPU / TCPU"
        c = cuda_cost(ls, dense, m, n, rmeas)
        if c is None:
            return None, None, "not measured on CUDA or no tier (GGUF)"
        lim = CUDA_TIERS[tier]
        why = "; ".join(r for r, bad in ((f"{c[0]} GB > {lim['gb']}", c[0] > lim["gb"] + 1e-9),
                                          (f"{c[1]} s > {lim['s']}", c[1] > lim["s"] + 1e-9)) if bad)
        return c[0], c[1], why or None
    if not local_ok(ls, live):
        return None, None, "first stage outside the Dense-2 live limits or not a stored lane"
    lv = retrieve.live(ls[1:], live)
    if m is None:
        return lv["gb"], lv["query_s"], None
    if tier == "TCPU" or m != OV:
        return None, None, "no reranker in TCPU" if tier == "TCPU" else "CUDA store is for T48 / T24"
    if n not in TIGPU_N:
        return None, None, f"N {n} > 20 on TIGPU"
    combo = retrieve._cname(ls)
    gb = (local_rr.get("combined_gb") or {}).get(combo)
    s = (local_rr.get("median_s") or {}).get(str(n))
    if gb is None or s is None:
        return None, None, "combined peak not measured"
    why = "; ".join(r for r, bad in ((f"{gb} GB > {RR_LOCAL_GB}", gb > RR_LOCAL_GB + 1e-9),
                                      (f"rerank {s} s > {RR_LOCAL_S}", s > RR_LOCAL_S + 1e-9)) if bad)
    return gb, round(lv["query_s"] + s, 4), why or None


def usable_models(status: dict[str, str]) -> list[str]:
    """Item 5: a model that is `not run` or partly scored (S3 status other than `run`) is excluded wholly; the ceiling
    model is reported apart."""
    return [m for m in RR_ORDER if m != CEILING and status.get(m) == "run"]


def usable_extra(status_x: dict[str, str], usable: list[str], ceiling_full: bool) -> list[str]:
    """TMAX: models that also scored the extra pairs (S3 `models_extra`); the ceiling model only on the full list."""
    return [m for m in RR_ORDER if status_x.get(m) == "run" and (m in usable or (m == CEILING and ceiling_full))]


def rr_models(lanes: tuple, main: set, extra: set, usable: list[str], usable_x: list[str]) -> list[str]:
    """Rerankers whose stores cover a first stage: lanes in pairs.json -> the S3 models (and the full-list ceiling
    model); lanes needing pairs_extra.json -> only models whose extra run finished; other lanes -> none."""
    ls = set(lanes) - {"bm25"}
    if ls <= main:
        return usable + [m for m in usable_x if m == CEILING]
    return list(usable_x) if ls <= main | extra else []


def load_extra() -> dict:
    """TMAX: the extra S3 pairs (lanes outside pairs.json) and whether the ceiling model scored the full list."""
    x = json.loads(PAIRS_EXTRA.read_text("utf-8")) if PAIRS_EXTRA.exists() else {}
    return {"lanes": x.get("lanes", []), "pairs": x.get("pairs", []), "ceiling_full": bool(x.get("ceiling_full"))}


def build_pairs_extra(ceiling_full: bool, sw: tuple = retrieve.DEFAULT) -> dict:
    """Local, TMAX: per selection-set answerable question, the own top 50 of each lane outside pairs.json that has
    vectors (qwen3-8b-bf16), minus the pairs already in pairs.json. pairs.json (S3's list) is never rewritten."""
    chunks = retrieve.load_chunks()
    plan = json.loads(PAIRS.read_text("utf-8"))
    lanes = [m for m in embed.GPU_DENSE if m not in plan["lanes"] and (gpu_dir(m) / "vectors.jsonl").exists()]
    have = {tuple(p) for p in plan["pairs"]}
    dk = lambda c: embed.key("document", retrieve.prefix_text(c, c["text"]))  # noqa: E731
    objs = [lane_obj(m, chunks, sw) for m in lanes]
    new = set()
    for qs in selection_sets().values():
        for q in filter(answerable, qs):
            qk = embed.key("query", q["question"])
            for o in objs:
                new |= {(qk, dk(c)) for _, c in o.search(q["question"], retrieve.RRF_DEPTH)} - have
    out = {"lanes": lanes, "pairs": sorted(new), "ceiling_full": ceiling_full}
    PAIRS_EXTRA.write_text(json.dumps(out) + "\n", "utf-8")
    print(f"pairs extra: {len(new)} pairs, lanes {', '.join(lanes)}, ceiling full list {ceiling_full}")
    return out


def licence_of(m: str) -> str | None:
    m = "gte-rr" if m == OV else m
    c = embed.CAUSAL.get(m) or embed.RERANK.get(m) or embed.GPU_DENSE.get(m)
    return c["license"] if c else json.loads((embed.OUT / m / "meta.json").read_text("utf-8")).get("license")


def auc(pos: list[float], neg: list[float]) -> float | None:
    """Mann-Whitney AUC (ties count half)."""
    if not pos or not neg:
        return None
    return round(sum((p > x) + 0.5 * (p == x) for p in pos for x in neg) / (len(pos) * len(neg)), 4)


def run_gpu1(sw: tuple = retrieve.DEFAULT) -> dict:
    """Items 0-11 from stored scores: every first-stage config x {none, rr-N, rrf-N} on the selection set, tier pools,
    the item-8 cascade per tier, item 9. Holdout data leave this function as aggregates only."""
    import numpy as np
    chunks = retrieve.load_chunks()
    dkey = {c["chunk_id"]: embed.key("document", retrieve.prefix_text(c, c["text"])) for c in chunks}
    sets = selection_sets()
    qs = [(s, q) for s in sets for q in sets[s] if answerable(q)]
    sname = np.array([s for s, _ in qs])
    en_mask = sname == "dev_en"
    s2r = json.loads((OUT / "s2.json").read_text("utf-8"))
    s3r = json.loads((OUT / "s3.json").read_text("utf-8"))
    dense, rmeas, live = s2r["dense"], s2r["rerank"], local_live()
    rr_meta = json.loads((embed.RR_OUT / "gte-rr" / "meta.json").read_text("utf-8"))
    local_rr = {"median_s": (rr_meta.get("live") or {}).get("median_s"), "combined_gb": rr_meta.get("combined_gb") or {}}
    if "need_gb" in (rr_meta.get("live") or {}):
        local_rr["combined_gb"].setdefault(retrieve._cname(("bm25", "granite")), rr_meta["live"]["need_gb"])  # Rerank item 0
    status = {m: (s3r["models"].get(m) or {}).get("run", "not run") for m in RR_ORDER}
    extra = load_extra()
    usable = usable_models(status)
    status_x = {m: (s3r.get("models_extra", {}).get(m) or {}).get("run", "not run") for m in RR_ORDER}
    usable_x = usable_extra(status_x, usable, extra["ceiling_full"]) if extra["pairs"] or extra["ceiling_full"] else []
    res: dict = {"label": "selection set = seen data, not a blind test", "target": {"EvidenceHit@6": TARGET_HIT,
                 "minimum": TARGET_MIN, "Contamination@6": TARGET_CONT}, "sets": {s: int((sname == s).sum()) for s in sets},
                 "english_n": int(en_mask.sum()), "rerank_status": status,
                 "excluded_models": {m: status[m] for m in RR_ORDER if m not in usable and m != CEILING},
                 "rerank_status_extra": status_x, "usable_extra": usable_x}
    stores = {m: load_gpu_scores(m, chunks) for m in {*usable, *usable_x}} | {OV: embed.load_rr("gte-rr", chunks)}
    v4k = {embed.key("query", q["question"]) for q in benchmark.load_jsonl(benchmark.HOLDOUT_V4)} \
        if benchmark.HOLDOUT_V4.exists() else set()  # S4 adds v4 pairs to the OpenVINO store; keep this file unchanged
    s5k = {m: s5a_keys(m) for m in stores}  # Filter-2 S5a pairs appended later; keep this file unchanged
    res["truncation"] = {"rerank_pairs": {m: sum(t for k, (_, t) in st.items() if k[:64] not in v4k and k not in s5k[m])
                                          for m, st in stores.items()},
                         "dense": {m: json.loads((gpu_dir(m) / "meta.json").read_text("utf-8")).get("truncated")
                                   for m in embed.GPU_DENSE if (gpu_dir(m) / "meta.json").exists()},
                         "dense_max_length": {m: dense_maxlen(m) for m in (*STORED_DENSE, *embed.GPU_DENSE)}}
    main_lanes = set(json.loads(PAIRS.read_text("utf-8"))["lanes"]) - {"bm25"}
    extra_lanes = set(extra["lanes"]) if usable_x else set()
    res["outside_pair_list"] = sorted(set(lanes_all()) - main_lanes - extra_lanes)  # first stages with these lanes: no CUDA rerank
    have = [m for m in lanes_all() if m in embed.GPU_DENSE and (gpu_dir(m) / "vectors.jsonl").exists()
            or m not in embed.GPU_DENSE]
    fsc = first_stage(tuple(have))
    objs = {m: lane_obj(m, chunks, sw) for m in {"bm25", *have}}
    vec, cfg = {}, {}
    for fname, ls in fsc.items():
        fused = retrieve.Cached(retrieve.Fused(*(objs[x] for x in ls)))
        r50 = [benchmark.evidence_rank([c for _, c in fused.search(q["question"], retrieve.RRF_DEPTH)], q["relevant"]) is not None
               for _, q in qs]
        rms = rr_models(ls, main_lanes, extra_lanes, usable, usable_x)  # item 5: stores cover only these first stages
        variants = [None] + [(m, mode, n) for m in rms for mode in retrieve.RR_MODES for n in retrieve.RERANK_N]
        variants += [(OV, mode, n) for mode in retrieve.RR_MODES for n in TIGPU_N] if local_ok(ls, live) else []
        for rr in variants:
            name = fname if rr is None else f"{fname}+{rr[0]}:{rr[1]}-{rr[2]}"
            ix = fused if rr is None else retrieve.Reranked(fused, fast_scorer(stores[rr[0]], dkey), rr[1], rr[2])
            rows = []
            for (_, q), hit50 in zip(qs, r50):
                try:
                    hits = ix.search(q["question"], 12)
                except retrieve.NotScored:
                    raise SystemExit(f"{name}: a needed pair is missing from the {rr[0]} store (item 5 coverage check); "
                                     + ("run gpu.py --tigpu" if rr[0] == OV else "the model is marked run")) from None
                m = q_metrics(q, hits, [])
                m[-1] = float(hit50)
                rows.append(m)
            vec[name] = np.array(rows).T
            cfg[name] = (ls, rr)
    res["configs"] = len(vec)
    mean = lambda v, mask=None: (None if not np.isfinite(x := v[mask] if mask is not None else v).any()  # noqa: E731
                                 else round(float(np.nanmean(x)), 4))
    cats = np.array([q["category"] for _, q in qs])

    def agg(name: str) -> dict:
        v = vec[name]
        o = {"pooled": {k: mean(v[i]) for i, k in enumerate(METRICS)}}
        o["by_set"] = {s: {k: mean(v[i], sname == s) for i, k in enumerate(METRICS)} for s in sets}
        o["by_category_EH6"] = seal_cats({c: {"n": int((cats == c).sum()), "EH6": mean(v[1], cats == c)} for c in sorted(set(cats))})
        o["target_label"] = target_label(o["pooled"]["EH6"], o["pooled"]["C6"])
        return o

    bases = {t: retrieve._cname(("bm25", "granite")) + ("+gte-rr:rr-10" if t in CUDA_TIERS else f"+{OV}:rr-10")
             for t in (*CUDA_TIERS, *LOCAL_TIERS)}
    res["tiers"] = {}
    for tier, base in bases.items():
        if base not in vec:
            res["tiers"][tier] = {"base": base, "reason": "base not scored (gte-rr not run)"}
            continue
        info, why = {}, {}
        for name, (ls, rr) in cfg.items():
            gb, s, reason = tier_cost(tier, ls, rr, dense, rmeas, live, local_rr)
            if reason:
                why[name] = reason
                continue
            ms = models_of(ls) + ([rr[0]] if rr else [])
            info[name] = {"EH6": mean(vec[name][1]), "EMRR": mean(vec[name][5]), "n_models": len(ms),
                          "params": sum(params_of("gte-rr" if m == OV else m) for m in ms), "s": s, "gb": gb}
        pool = sorted(info)
        sel = select_tier(pool, info, vec, base, en_mask)
        j = METRICS.index("EH6")
        t = {"base": base, "base_result": agg(base), **sel,
             "table": {c: {**info[c], **agg(c), "vs_base_EH6": paired(vec[c][j], vec[base][j]),
                           "licence": sorted({licence_of(m) for m in models_of(cfg[c][0]) + ([cfg[c][1][0]] if cfg[c][1] else [])})}
                       for c in sel["order"]},
             "optimism": optimism(np.array([vec[c][j] for c in pool])) if pool else None,
             "excluded_reasons": dict(sorted({r: sum(1 for x in why.values() if x == r) for r in set(why.values())}.items()))}
        if sel["verdict"]:
            t["verdict_target_label"] = t["table"][sel["verdict"]]["target_label"]
        res["tiers"][tier] = t
    # item 9: ceiling and abstention input
    union_lanes = [objs[m] for m in objs]
    res["union_recall@50"] = {s: mean(np.array([float(benchmark.evidence_rank(
        list({c["chunk_id"]: c for lane in union_lanes for _, c in lane.search(q["question"], retrieve.RRF_DEPTH)}.values()),
        q["relevant"]) is not None) for x, q in qs if x == s])) for s in sets}
    allv = np.array([vec[c][1] for c in vec])
    res["oracle_EH6"] = {s: mean(allv.max(axis=0), sname == s) for s in sets}
    base_fs = retrieve.Cached(retrieve.path_lane(chunks, ("granite",), sw))
    res["abstention_auc"] = {}
    for m in [*usable, OV]:
        sc = fast_scorer(stores[m], dkey)
        top1 = {"answerable": [], "unanswerable": [], "ambiguous": []}
        try:
            for s in ("dev", "holdout_v2", "holdout_v3"):
                for q in sets.get(s, []):
                    top1[q["answerability"]].append(max(sc(q["question"], [c for _, c in base_fs.search(q["question"], 20)]), default=0.0))
        except retrieve.NotScored:
            res["abstention_auc"][m] = "pairs missing"
            continue
        res["abstention_auc"][m] = {"vs_unsupported": auc(top1["answerable"], top1["unanswerable"]),
                                    "vs_ambiguous": auc(top1["answerable"], top1["ambiguous"]),
                                    "n": {k: len(v) for k, v in top1.items()}}
    if status[CEILING] == "run":  # item 4: quality ceiling, v2 dev + en dev, base first stage, N = 20
        st8 = load_gpu_scores(CEILING, chunks)
        ix = retrieve.Reranked(base_fs, fast_scorer(st8, dkey), "rr", 20)
        mask = np.isin(sname, ["dev", "dev_en"])
        try:
            v8 = np.array([q_metrics(q, ix.search(q["question"], 12), []) for (s, q) in qs if s in ("dev", "dev_en")]).T
            b = vec[bases["T48"]][:, mask]
            res["ceiling"] = {"config": f"base+{CEILING}:rr-20", "EH6": mean(v8[1]), "EMRR": mean(v8[5]),
                              "vs_T48_base_EH6": paired(v8[1], b[1]), "n": int(mask.sum())}
        except (retrieve.NotScored, KeyError):
            res["ceiling"] = "pairs missing"
    met = [t for t, x in res["tiers"].items() if t != "TMAX" and x.get("verdict_target_label") == "met"]
    if not met:
        best = max((x["table"][x["verdict"]]["pooled"]["EH6"] for t, x in res["tiers"].items() if t != "TMAX" and x.get("verdict")), default=None)
        res["gap"] = {"best_verdict_EH6": best, "to_target": round(TARGET_HIT - best, 4) if best is not None else None}
        v = res["tiers"].get("T48", {})
        if v.get("verdict"):  # the dev categories that carry the gap: misses per category on v2 dev + en dev
            miss = 1 - vec[v["verdict"]][1]
            dm = np.isin(sname, ["dev", "dev_en"])
            res["gap"]["dev_misses_by_category"] = {c: int(miss[dm & (cats == c)].sum()) for c in sorted(set(cats[dm]))}
    return res


def tigpu_pairs(limit: int | None = None, dry: bool = False, sw: tuple = retrieve.DEFAULT) -> list[tuple[str, str]]:
    """Item 5 (TIGPU): the top 20 of each TIGPU-eligible first-stage config for the selection-set answerable questions,
    and the base top 20 of the non-answerable questions (item 9), scored locally with gte-rr OpenVINO f16 into
    index/rerank/gte-rr (same settings). Not 22:00-23:00 (operator's GPU time)."""
    import datetime
    if not dry and datetime.datetime.now().hour == 22:
        raise SystemExit("22:00-23:00: the operator uses this machine's GPU; run --tigpu later")
    chunks, live = retrieve.load_chunks(), local_live()
    fsc = {n: ls for n, ls in first_stage(tuple(STORED_DENSE)).items() if local_ok(ls, live)}
    objs = {m: lane_obj(m, chunks, sw) for m in {x for ls in fsc.values() for x in ls}}
    fused = {n: retrieve.Fused(*(objs[x] for x in ls)) for n, ls in fsc.items()}
    base = retrieve.path_lane(chunks, ("granite",), sw)
    pairs = set()
    for s, qs in selection_sets().items():
        for q in qs[:limit]:
            ixs = fused.values() if answerable(q) else ([base] if s != "dev_en" else [])
            for ix in ixs:
                pairs |= {(q["question"], retrieve.prefix_text(c, c["text"])) for _, c in ix.search(q["question"], 20)}
    print(f"tigpu: {len(fsc)} first-stage configs, {len(pairs)} pairs")
    todo = sorted(pairs)
    step = 256  # about 1-2 min per call at 0.3-0.5 s per pair (review round 2: stop close to 22:00); the model loads per call
    for s in range(0, len(todo), step) if not dry else ():
        if datetime.datetime.now().hour == 22:  # stop at the operator's GPU time
            print("tigpu: stopped at 22:00 (resumable: run --tigpu again after 23:00)")
            break
        embed.run_rerank("gte-rr", todo[s:s + step], chunks)
    return todo


def write_freeze(res: dict) -> Path:
    """Item 8 freeze: the four tier selections and the base, with the commit hash; commit the file before any
    holdout_v4 work (freeze_committed)."""
    import subprocess
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    sel = {t: {"verdict": x.get("verdict"), "base": x["base"], "recommendation": x.get("recommendation")}
           for t, x in res["tiers"].items()}
    out = {"tiers": sel, "commit": head, "results_sha256": _hash(res)}
    benchmark.GPU1_FREEZE.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", "utf-8")
    print(f"freeze written: {benchmark.GPU1_FREEZE} (commit it before scoring holdout_v4)")
    return benchmark.GPU1_FREEZE


# --- Filter-2 item 6: freeze part 1 (before S5a) ---------------------------------------------------------------
F2_FREEZE = ROOT / "eval" / "results" / "Filter2_freeze.json"


def detector_hash() -> str:
    """Filter-2.6: sha256 of the detector's source (inspect.getsource) and its fixed regex constants."""
    import hashlib
    import inspect
    a = retrieve.Analyzer
    src = "".join(inspect.getsource(f) for f in (retrieve.detect_short_refs, retrieve.sr_occurrences, retrieve.short_ref_words,
                                                 a.__init__, a.short_ref, a._claimed, a.route))
    src += json.dumps([retrieve._SR_STANDALONE, retrieve._SR_SEP, retrieve._SR_NOT_AFTER], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(src.encode()).hexdigest()


F2_CODE = ("retrieve.py", "gpu.py", "short_refs.json", "eval/benchmark.py", "ingest.py", "gpu_pack.sh", "gpu_s5a.sh")  # the commit part 1 records must hold them


def write_f2_freeze1(path: Path = F2_FREEZE) -> dict:
    """Filter-2.6 part 1: the two path names, the short_refs.json hash, the detector source hash, the code commit.
    Written once; part 2 is added later. Commit the file before S5a."""
    import subprocess
    if path.exists():
        raise SystemExit(f"{path.name} exists; part 1 is written once")
    dirty = subprocess.run(["git", "status", "--porcelain", *F2_CODE], cwd=ROOT, capture_output=True, text=True).stdout
    if dirty.strip():
        raise SystemExit(f"commit the Filter-2 code first; uncommitted: {' '.join(l[3:] for l in dirty.splitlines())}")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    out = {"part1": {"paths": dict(retrieve.PATHS), "short_refs_sha256": _hash(json.loads(retrieve.SHORT_REFS.read_text("utf-8"))),
                     "detector_sha256": detector_hash(), "commit": head}}
    path.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", "utf-8")
    print(f"freeze part 1 written: {path} (commit it before S5a)")
    return out


def f2_committed(*parts: str, path: Path | None = None) -> bool:
    """Filter-2.6: Filter2_freeze.json committed with these parts."""
    return benchmark.freeze_committed(path or F2_FREEZE, ROOT, keys=parts)


def f2_check_part1(path: Path | None = None) -> None:
    """Filter-2.6: the detector and short_refs.json in use are the ones part 1 froze (paths too); refuses otherwise."""
    p1 = json.loads((path or F2_FREEZE).read_text("utf-8"))["part1"]
    now = {"paths": dict(retrieve.PATHS), "short_refs_sha256": _hash(json.loads(retrieve.SHORT_REFS.read_text("utf-8"))),
           "detector_sha256": detector_hash()}
    bad = [k for k, v in now.items() if p1.get(k) != v]
    if bad:
        raise SystemExit(f"Filter2_freeze.json part 1 froze another {', '.join(bad)}; the detector is frozen")


def write_f2_freeze2(path: Path | None = None) -> dict:
    """Filter-2.6 part 2 (after the Gate fits, before S5b): the two fit hashes (_hash of the parsed JSON) and each path's
    dev verdict, read from Filter2.json, whose fit hashes must equal the files'. Refused until part 1 is committed."""
    path = path or F2_FREEZE
    if not f2_committed("part1", path=path):
        raise SystemExit(f"{path.name}: commit freeze part 1 first")
    f2_check_part1(path)
    fz = json.loads(path.read_text("utf-8"))
    if "part2" in fz:
        raise SystemExit(f"{path.name}: part 2 is written once")
    if not retrieve.FILTER2.exists():
        raise SystemExit("run python3 retrieve.py --filter2 first (Gate fits and dev verdicts)")
    res = json.loads(retrieve.FILTER2.read_text("utf-8"))
    fits = {n: _hash(json.loads(retrieve.GATE_FIT_PATH[n].read_text("utf-8"))) for n in retrieve.PATHS}
    if any(res["paths"][n]["gate_fit_sha256"] != h for n, h in fits.items()):
        raise SystemExit("Filter2.json was made with other Gate fit files; re-run python3 retrieve.py --filter2")
    fz["part2"] = {"gate_fit_sha256": fits, "dev_verdict": {n: res["paths"][n]["dev_verdict"] for n in retrieve.PATHS}}
    path.write_text(json.dumps(fz, indent=1, sort_keys=True) + "\n", "utf-8")
    print(f"freeze part 2 written: {path} (commit it before S5b)", fz["part2"]["dev_verdict"])
    return fz


GPU_SEALED_V5 = ROOT / "index" / "gpu-sealed-v5"  # Filter-2.6: v5 pairs; not index/gpu-sealed/ (GPU-1's guard)


def v5_questions() -> list[dict]:
    """Filter-2.6: holdout_v5 is read only with both freeze parts committed."""
    if not f2_committed("part1", "part2"):
        raise SystemExit("holdout_v5 is read only after eval/results/Filter2_freeze.json is committed with both parts")
    return benchmark.load_jsonl(benchmark.HOLDOUT_V5)


def load_v5_scores(name: str, chunks: list[dict]) -> dict:
    """Filter-2.6: index/gpu-sealed-v5/ is read only with both freeze parts committed."""
    if not f2_committed("part1", "part2"):
        raise SystemExit("index/gpu-sealed-v5/ is read only after eval/results/Filter2_freeze.json is committed with both parts")
    return load_gpu_scores(name, chunks, d=GPU_SEALED_V5 / name)


# --- Filter-2 item 7, session S5a (dev only): the paths' rerank pairs under both routings ------------------------
S5A_QUERIES, S5A_PAIRS = JOB / "s5a_queries.json", JOB / "s5a_pairs.json"  # dev texts and CUDA pair keys for the host
S5A_BACK = JOB / "s5a_gpu"  # the host's index/gpu/ as it comes back (gpu_s5a.sh); merged by --s5a-merge
S5A_KEYS = "s5a_keys.txt"  # per CUDA store: keys appended by --s5a-merge (run_gpu1 leaves them out of its truncation count)


LLM1_KEYS = "llm1_keys.txt"  # LLM-1: keys appended by llm1.py (dev_v5 copy, LLM-routed pairs); also left out of the count


def s5a_keys(name: str) -> set[str]:
    """Keys appended to index/gpu/<name> after GPU-1 (Filter-2 S5a and LLM-1); run_gpu1 leaves them out of its truncation count."""
    return {k for f in (S5A_KEYS, LLM1_KEYS) if (p := GPU_OUT / name / f).exists() for k in p.read_text("utf-8").split()}


def s5a_questions() -> list[dict]:
    """Every question of v2 dev and en dev, answerable or not."""
    return benchmark.load_jsonl(benchmark.BENCH_V2) + benchmark.load_jsonl(benchmark.BENCH_EN)


def s5a_pairs() -> dict:
    """Local, after freeze part 1 is committed: per path (retrieve.PATHS), its first stage's fused top N (rr-50) under
    both routings (F2_SWITCHES and B2-adopted), minus the pairs already in the CUDA store. Host files; counts printed."""
    if not f2_committed("part1"):
        raise SystemExit("S5a needs eval/results/Filter2_freeze.json part 1 committed (python3 gpu.py --f2-freeze1, commit)")
    f2_check_part1()
    qs, chunks = s5a_questions(), retrieve.load_chunks()
    need: dict[str, set] = {}
    for name, cfg in retrieve.PATHS.items():
        for sw in (retrieve.F2_SWITCHES, retrieve.CONFIGS["B2-adopted"]):
            for m, ps in s4_need({name: {"verdict": cfg}}, qs, sw).items():
                need.setdefault(m, set()).update(ps)
    todo = {}
    for m, ps in sorted(need.items()):
        have = load_gpu_scores(m, chunks)
        todo[m] = sorted([q, c] for q, c in ps if q + c not in have)
    S5A_QUERIES.write_text(json.dumps(sorted({q["question"] for q in qs}), ensure_ascii=False) + "\n", "utf-8")
    S5A_PAIRS.write_text(json.dumps({"pairs": todo}) + "\n", "utf-8")
    spp = {m: x.get("s_per_pair") for m, x in json.loads((OUT / "s2.json").read_text("utf-8"))["rerank"].items()}
    print(f"s5a pairs: {len(qs)} questions")
    for m in todo:
        h = round(len(todo[m]) * spp[m] / 3600, 3) if spp.get(m) else None
        print(f"  {m}: {len(need[m])} needed, {len(need[m]) - len(todo[m])} stored, {len(todo[m])} to score, estimate {h} h")
    return {"pairs": todo}


def s5_host(tag: str, qfile: Path, pfile: Path, root: Path | None, device: str, deadline: float | None,
            limit: int | None = None) -> dict:
    """Sessions S5a / S5b on the host: the pair file's pairs into index/gpu/ (S5a) or `root` (S5b: index/gpu-sealed-v5/),
    resumable; status in out/<tag>.json. Counts only."""
    qtext, docs = texts(qfile)
    res: dict = {"device": device, "start": time.time(), "models": {}}
    score_plan(json.loads(pfile.read_text("utf-8"))["pairs"], device, qtext, docs,
               json.loads((OUT / "s2.json").read_text("utf-8")), deadline or float("inf"), retrieve.load_chunks(), res,
               OUT / f"{tag}.json", limit=limit, root=root)
    res["total_s"] = round(time.time() - res["start"], 1)
    (OUT / f"{tag}.json").write_text(json.dumps(res, indent=1) + "\n", "utf-8")
    print(f"{tag.capitalize()} done", {m: x["run"] for m, x in res["models"].items()}, flush=True)
    return res


def s5a(device: str, deadline: float | None, limit: int | None = None) -> dict:
    """Session S5a on the host: the s5a_pairs.json pairs into index/gpu/."""
    return s5_host("s5a", S5A_QUERIES, S5A_PAIRS, None, device, deadline, limit)


def s5_merge(tag: str, pfile: Path, back: Path, root: Path, keys_name: str) -> dict:
    """Local, after an S5a / S5b result is unpacked: the returned scores of the planned pairs are appended to
    root/<model> (same settings and chunk set, keys not stored yet), their keys to keys_name. Stores are never overwritten."""
    chunks = retrieve.load_chunks()
    plan, out = json.loads(pfile.read_text("utf-8"))["pairs"], {}
    for m, pairs in plan.items():
        want = {q + c for q, c in pairs}
        got = load_gpu_scores(m, chunks, d=back / m) if (back / m / "meta.json").exists() else {}
        d = gpu_dir(m, root=root)
        have = load_gpu_scores(m, chunks, d=d)
        rows = [(k, *got[k]) for k in sorted(want & set(got) - set(have))]
        d.mkdir(parents=True, exist_ok=True)
        if rows and not (d / "meta.json").exists():  # S5b: a new store takes the returned meta (settings checked above)
            save_meta(d, json.loads((back / m / "meta.json").read_text("utf-8")))
        with (d / keys_name).open("a", encoding="utf-8", newline="\n") as f:  # keys first: an interrupted merge never
            f.writelines(k + "\n" for k, *_ in rows)  # leaves an appended pair unrecorded
        gpu_append(d, rows)
        out[m] = {"planned": len(want), "appended": len(rows), "missing": len(want - set(got) - set(have))}
    print(f"{tag} merge:", out)
    return out


def s5a_merge(back: Path | None = None) -> dict:
    """Local, after the S5a result is unpacked: into index/gpu/<model>, keys to S5A_KEYS. The S3 stores are never overwritten."""
    return s5_merge("s5a", S5A_PAIRS, back or S5A_BACK, GPU_OUT, S5A_KEYS)


# --- Filter-2 item 7, session S5b (dev-met paths only): holdout_v5 pairs into index/gpu-sealed-v5/ ---------------
S5B_QUERIES, S5B_PAIRS = JOB / "s5b_queries.json", JOB / "s5b_pairs.json"  # v5 texts the pairs need, CUDA pair keys
S5B_BACK = JOB / "s5b_gpu"  # the host's index/gpu-sealed-v5/ as it comes back (gpu_s5b.sh); merged by --s5b-merge
S5B_KEYS = "s5b_keys.txt"


def dev_met() -> dict[str, str]:
    """Filter-2 items 4 / 6: the dev-met paths of freeze part 2 (name -> config); refused unless both parts are committed
    and the detector in use is the one part 1 froze."""
    if not f2_committed("part1", "part2"):
        raise SystemExit("S5b needs eval/results/Filter2_freeze.json committed with both parts (python3 gpu.py --f2-freeze2, commit)")
    f2_check_part1()
    v = json.loads(F2_FREEZE.read_text("utf-8"))["part2"]["dev_verdict"]
    return {n: cfg for n, cfg in retrieve.PATHS.items() if v.get(n) == "dev met"}


def v5_lanes() -> set[str]:
    """The first-stage lanes (BM25 aside) of the dev-met paths: the only lanes holdout_v5 is embedded for."""
    return {x for cfg in dev_met().values() for x in parse_config(cfg)[0] if x != "bm25"}


def s5b_pairs() -> dict:
    """Local, after both freeze parts are committed and holdout_v5 is embedded for v5_lanes(): per dev-met path, its first
    stage's fused top N (rr-50) of every v5 question under both routings, minus the pairs already in index/gpu-sealed-v5/.
    Host files: the v5 texts those pairs need and the pair keys. Counts printed (no ids, no text)."""
    paths = dev_met()
    if not paths:
        raise SystemExit("no path is dev met (freeze part 2): holdout_v5 stays sealed, no S5b")
    qs, chunks = v5_questions(), retrieve.load_chunks()
    need: dict[str, set] = {}
    for name, cfg in paths.items():
        for sw in (retrieve.F2_SWITCHES, retrieve.CONFIGS["B2-adopted"]):
            for m, ps in s4_need({name: {"verdict": cfg}}, qs, sw).items():
                need.setdefault(m, set()).update(ps)
    todo = {}
    for m, ps in sorted(need.items()):
        have = load_v5_scores(m, chunks) if (GPU_SEALED_V5 / m / "meta.json").exists() else {}
        todo[m] = sorted([q, c] for q, c in ps if q + c not in have)
    qk = {q for ps in todo.values() for q, _ in ps}
    S5B_QUERIES.write_text(json.dumps(sorted({q["question"] for q in qs if embed.key("query", q["question"]) in qk}),
                                      ensure_ascii=False) + "\n", "utf-8")
    S5B_PAIRS.write_text(json.dumps({"pairs": todo}) + "\n", "utf-8")
    spp = {m: x.get("s_per_pair") for m, x in json.loads((OUT / "s2.json").read_text("utf-8"))["rerank"].items()}
    print(f"s5b pairs: {len(qs)} questions, {len(qk)} to send, paths {len(paths)}")
    for m in todo:
        h = round(len(todo[m]) * spp[m] / 3600, 3) if spp.get(m) else None
        print(f"  {m}: {len(need[m])} needed, {len(need[m]) - len(todo[m])} stored, {len(todo[m])} to score, estimate {h} h")
    return {"pairs": todo}


def s5b(device: str, deadline: float | None, limit: int | None = None) -> dict:
    """Session S5b on the host: the s5b_pairs.json pairs into index/gpu-sealed-v5/ (never index/gpu/ or index/gpu-sealed/)."""
    return s5_host("s5b", S5B_QUERIES, S5B_PAIRS, GPU_SEALED_V5, device, deadline, limit)


def s5b_merge(back: Path | None = None) -> dict:
    """Local, after the S5b result is unpacked: into index/gpu-sealed-v5/<model>, keys to S5B_KEYS first; refused unless
    both freeze parts are committed (the store is sealed)."""
    if not f2_committed("part1", "part2"):
        raise SystemExit("index/gpu-sealed-v5/ is written only after eval/results/Filter2_freeze.json is committed with both parts")
    return s5_merge("s5b", S5B_PAIRS, back or S5B_BACK, GPU_SEALED_V5, S5B_KEYS)


# --- S4 (GPU-1 item 8 after the freeze; item 7 one-process check): holdout_v4 for the frozen configs only ----------
S4_QUERIES, S4_PAIRS = JOB / "s4_queries.json", JOB / "s4_pairs.json"  # v4 texts and CUDA pair keys for the host
GPU1_V4 = ROOT / "eval" / "results" / "GPU1_v4.json"  # not GPU1.json: its hash is in the committed freeze
V4_EXPECT = {"n": 204, "lang": {"en": 70, "zh": 134}, "doc": {"canopen": 107, "cross": 23, "mit": 23, "pji106": 21,
             "pji57": 14, "pji78": 16}, "devsec": 117, "canopen_devsec": 23}  # Benchmark-5 Result: labels self-check


def parse_config(name: str) -> tuple[tuple, tuple | None]:
    """Config name -> (first-stage lanes, (reranker store, mode, N) or None)."""
    fs = first_stage(lanes_all())
    head, _, tail = name.rpartition("+")
    if ":" in tail:
        m, spec = tail.split(":")
        mode, n = spec.rsplit("-", 1)
        return fs[head], (m, mode, int(n))
    return fs[name], None


def frozen(path: Path | None = None) -> dict[str, dict]:
    """Item 8: tier -> verdict / recommendation / base from the committed freeze file."""
    if not freeze_committed(path):
        raise SystemExit("holdout_v4 work needs eval/results/GPU1_freeze.json committed")
    return json.loads((path or benchmark.GPU1_FREEZE).read_text("utf-8"))["tiers"]


def frozen_names(tiers: dict) -> list[str]:
    return sorted({x[r] for x in tiers.values() for r in ("verdict", "recommendation", "base") if x.get(r)})


def v4_questions() -> list[dict]:
    if not freeze_committed():
        raise SystemExit("holdout_v4 is read only after eval/results/GPU1_freeze.json is committed")
    return [q for q in benchmark.load_jsonl(benchmark.HOLDOUT_V4) if answerable(q)]


def s4_need(tiers: dict, qs: list[dict], sw: tuple = retrieve.DEFAULT) -> dict[str, set]:
    """Per reranker store, the pairs the frozen configs need on v4: each config's own first-stage top N. CUDA stores
    get (question key, chunk key); the OpenVINO store gets (question, prefix text) for embed.run_rerank."""
    chunks = retrieve.load_chunks()
    dk = lambda c: embed.key("document", retrieve.prefix_text(c, c["text"]))  # noqa: E731
    objs, need = {}, {}
    for name in frozen_names(tiers):
        ls, rr = parse_config(name)
        if rr is None:
            continue
        for x in ls:
            objs.setdefault(x, lane_obj(x, chunks, sw))
        fused = retrieve.Cached(retrieve.Fused(*(objs[x] for x in ls)))
        got = need.setdefault(rr[0], set())
        for q in qs:
            try:
                top = [c for _, c in fused.search(q["question"], rr[2])]
            except KeyError:
                raise SystemExit(f"{name}: a question is not embedded in one of {ls[1:]} (run embed.py first; S5b: --v5)") from None
            got |= ({(q["question"], retrieve.prefix_text(c, c["text"])) for c in top} if rr[0] == OV
                    else {(embed.key("query", q["question"]), dk(c)) for c in top})
    return need


def s4_pairs() -> dict:
    """Local, after the freeze and the local v4 embedding: the host files (v4 texts, CUDA pair keys, the T48 / T24
    verdicts for the item-7 one-process check). Counts only."""
    tiers, qs = frozen(), v4_questions()
    need = s4_need(tiers, qs)
    S4_QUERIES.write_text(json.dumps(sorted({q["question"] for q in qs}), ensure_ascii=False) + "\n", "utf-8")
    out = {"pairs": {m: sorted(map(list, v)) for m, v in need.items() if m != OV},
           "one_process": {t: tiers[t]["verdict"] for t in PAIR_TIERS if tiers.get(t, {}).get("verdict")}}
    S4_PAIRS.write_text(json.dumps(out) + "\n", "utf-8")
    print(f"s4 pairs: {len(qs)} questions;", {m: len(v) for m, v in need.items()}, "| one process:", out["one_process"])
    return out


def one_process(name: str, device: str, timing: list[tuple[str, list[str]]], s2r: dict, docs: list[str]) -> dict:
    """Item 7: the config's models loaded together in one process; per question the dense query passes plus the rerank
    of its top N (the Rerank item-0 sample, base top 50); peak memory reserved and the median seconds. bge-m3 dense
    stands for the m3 model (dense, sparse and colbert are one forward pass)."""
    import statistics
    ls, rr = parse_config(name)
    _free()
    encs = [dense_model(m, device) for m in models_of(ls)]
    sc = scorer(rr[0], device) if rr else None
    q0, d0 = timing[0]
    for e in encs:
        e.encode_document(sorted(docs, key=len)[-EMB_BATCH:], batch_size=EMB_BATCH, normalize_embeddings=True)  # as S2
    if sc:
        sc([(q0, d) for d in d0[:RR_GPU_BATCH]])

    def one(q, ds):
        for e in encs:
            e.encode_query([q], normalize_embeddings=True)
        if sc:
            sc([(q, d) for d in ds[:rr[2]]])
    times = [_timed(lambda q=q, ds=ds: one(q, ds)) for q, ds in timing]
    gb = _gb()
    return {"config": name, "gb_reserved": gb, "gb_with_context": round(gb + CONTEXT_GB, 2) if gb is not None else None,
            "median_s": round(statistics.median(times), 4), "n": len(times),
            "sum_estimate": cuda_cost(ls, s2r["dense"], *((rr[0], rr[2]) if rr else (None, None)), rmeas=s2r["rerank"])}


def score_plan(plan: dict[str, list], device: str, qtext: dict, docs: dict, s2r: dict, end: float, chunks: list, res: dict,
               out: Path, sealed: bool = False, limit: int | None = None, root: Path | None = None) -> None:
    """S4 / Filter-2 S5a on the host: each reranker of the plan (item-4 order) scores its pairs with s3_model; status into
    res["models"] and `out` after each model. Counts only."""
    OUT.mkdir(parents=True, exist_ok=True)
    for name in [m for m in RR_ORDER if m in plan]:
        pairs = plan[name][:limit]
        try:
            st = s3_model(name, device, pairs, qtext, docs, s2r["rerank"].get(name) or {}, end, chunks, sealed=sealed, root=root)
        except (Exception, SystemExit) as e:
            st = {"pairs": len(pairs), "run": f"not run: error {type(e).__name__}: {e}"[:300]}
        res["models"][name] = st
        _free()
        print(name, json.dumps(st), flush=True)
        out.write_text(json.dumps(res, indent=1) + "\n", "utf-8")


def s4(device: str, deadline: float | None, limit: int | None = None) -> dict:
    """Session S4 on the host: the v4 pairs of each CUDA reranker into index/gpu-sealed/ (resumable), then the item-7
    one-process check of the T48 / T24 verdicts. Counts only."""
    qtext, docs = texts(QUERIES, S4_QUERIES)
    plan = json.loads(S4_PAIRS.read_text("utf-8"))
    s2r = json.loads((OUT / "s2.json").read_text("utf-8"))
    chunks, end = retrieve.load_chunks(), deadline or float("inf")
    res: dict = {"device": device, "start": time.time(), "models": {}, "one_process": {}}
    score_plan(plan["pairs"], device, qtext, docs, s2r, end, chunks, res, OUT / "s4.json", sealed=True, limit=limit)
    tm = json.loads(TIMING.read_text("utf-8"))[:limit]
    timing = [(qtext[k], [docs[x] for x in ds]) for k, ds in tm]
    for tier, name in plan["one_process"].items():
        try:
            res["one_process"][tier] = one_process(name, device, timing, s2r, list(docs.values())) | {"limit": CUDA_TIERS[tier]}
        except (Exception, SystemExit) as e:
            res["one_process"][tier] = {"config": name, "error": f"{type(e).__name__}: {e}"[:300]}
        _free()
        print("one_process", tier, json.dumps(res["one_process"][tier]), flush=True)
        (OUT / "s4.json").write_text(json.dumps(res, indent=1) + "\n", "utf-8")
    res["total_s"] = round(time.time() - res["start"], 1)
    (OUT / "s4.json").write_text(json.dumps(res, indent=1) + "\n", "utf-8")
    print("S4 done", {m: x["run"] for m, x in res["models"].items()}, flush=True)
    return res


def s4_local(limit: int | None = None) -> None:
    """Local: the OpenVINO gte-rr pairs of the frozen TIGPU / TCPU configs on v4 (not 22:00-23:00)."""
    import datetime
    pairs = sorted(s4_need(frozen(), v4_questions()).get(OV, set()))[:limit]
    print(f"s4 local: {len(pairs)} OpenVINO pairs")
    for s in range(0, len(pairs), 256):
        if datetime.datetime.now().hour == 22:
            print("s4 local: stopped at 22:00 (resumable: run --s4-local again after 23:00)")
            return
        embed.run_rerank("gte-rr", pairs[s:s + 256], retrieve.load_chunks())


def v4_doc(q: dict) -> str:
    """Benchmark-5 per-document label: cross for cross_product_disambiguation, else the evidence document."""
    return "cross" if q["category"] == "cross_product_disambiguation" else q["relevant"][0]["doc_id"]


def secs_of(files, only_answerable: bool = False) -> set:
    return {(r["doc_id"], r["section_index"]) for f in files if f.exists() for q in benchmark.load_jsonl(f)
            if answerable(q) or not only_answerable for r in q["relevant"]}


def run_v4(sw: tuple = retrieve.DEFAULT) -> dict:
    """Item 8 blind check, scored once: every frozen config on holdout_v4; aggregates only (pooled, language, document
    with CANopen apart, category; n < 8 hidden); finding = paired (selection - base) EH6 interval wholly below 0.
    Benchmark-5: item 3 share and both scorings of the CANopen questions with a dev-used section."""
    import numpy as np
    import bv2
    tiers, qs = frozen(), v4_questions()
    chunks = retrieve.load_chunks()
    dkey = {c["chunk_id"]: embed.key("document", retrieve.prefix_text(c, c["text"])) for c in chunks}
    dev_used = secs_of((benchmark.BENCH_V2, benchmark.BENCH_EN))
    ho_used = secs_of((benchmark.HOLDOUT_V2, benchmark.HOLDOUT_V3), only_answerable=True)  # item 1: answerable only
    sel_used = ho_used | secs_of((benchmark.BENCH_V2, benchmark.BENCH_EN), only_answerable=True)
    doc = np.array([v4_doc(q) for q in qs])
    lang = np.array([bv2._lang(q) for q in qs])
    cat = np.array([q["category"] for q in qs])
    uses = lambda q, used: any((r["doc_id"], r["section_index"]) in used for r in q["relevant"])  # noqa: E731
    devsec = np.array([uses(q, dev_used) for q in qs])
    got = {"n": len(qs), "lang": {k: int((lang == k).sum()) for k in sorted(set(lang))},
           "doc": {k: int((doc == k).sum()) for k in sorted(set(doc))}, "devsec": int(devsec.sum()),
           "canopen_devsec": int((devsec & (doc == "canopen")).sum())}
    if got != V4_EXPECT:  # a labelling bug, found before any metric is computed
        raise SystemExit(f"v4 labels do not match the Benchmark-5 Result: {got}")
    fresh = [q | {"relevant": [r for r in q["relevant"] if (r["doc_id"], r["section_index"]) not in dev_used]}
             if d == "canopen" and u else q for q, d, u in zip(qs, doc, devsec)]
    if any(not q["relevant"] for q in fresh):
        raise SystemExit("a CANopen v4 question has no fresh section")
    stores = {}
    objs = {}
    vec, vfresh = {}, {}
    for name in frozen_names(tiers):
        ls, rr = parse_config(name)
        for x in ls:
            objs.setdefault(x, lane_obj(x, chunks, sw))
        ix = retrieve.Cached(retrieve.Fused(*(objs[x] for x in ls)))
        if rr:
            if rr[0] not in stores:
                stores[rr[0]] = embed.load_rr("gte-rr", chunks) if rr[0] == OV else load_sealed_scores(rr[0], chunks)
            ix = retrieve.Reranked(ix, fast_scorer(stores[rr[0]], dkey), rr[1], rr[2])
        rows, frows = [], []
        for q, f in zip(qs, fresh):
            try:
                hits = ix.search(q["question"], 12)
            except (retrieve.NotScored, KeyError):
                raise SystemExit(f"{name}: a v4 pair or vector is missing (S4 / --s4-local / embed.py)") from None
            rows.append(q_metrics(q, hits, []))
            frows.append(q_metrics(f, hits, [])[1])
        vec[name], vfresh[name] = np.array(rows).T, np.array(frows)
    mean = lambda v: None if not np.isfinite(v).any() else round(float(np.nanmean(v)), 4)  # noqa: E731
    keep = ("EH1", "EH6", "EH8", "EH10", "EH12", "EMRR", "Hit1", "C6")

    def agg(name: str) -> dict:
        v = vec[name]
        m = lambda mask: {k: mean(v[METRICS.index(k)][mask]) for k in keep} | {"n": int(mask.sum())}  # noqa: E731
        allq = np.ones(len(qs), bool)
        return {"pooled": m(allq), "target_label": target_label(mean(v[1]), mean(v[METRICS.index("C6")])),
                "by_language": seal_cats({k: m(lang == k) for k in sorted(set(lang))}),
                "by_document": seal_cats({k: m(doc == k) for k in sorted(set(doc))} | {"not_canopen": m(doc != "canopen")}),
                "by_category_EH6": seal_cats({c: {"n": int((cat == c).sum()), "EH6": mean(v[1][cat == c])} for c in sorted(set(cat))}),
                "fresh_only_EH6": {"pooled": mean(vfresh[name]), "canopen": mean(vfresh[name][doc == "canopen"])}}
    res = {"label": "holdout_v4 blind check, scored once after the freeze (aggregates only)", "n": got,
           "item3_share": {"devsec_v2dev_endev": round(float(devsec.mean()), 3),
                           "holdout_v2_v3": round(float(np.mean([uses(q, ho_used) for q in qs])), 3),
                           "selection_set": round(float(np.mean([uses(q, sel_used) for q in qs])), 3)},
           "configs": {n: agg(n) for n in vec}, "tiers": {}}
    j = METRICS.index("EH6")
    for t, x in tiers.items():
        out = {"base": x["base"]}
        for role in ("verdict", "recommendation"):
            if x.get(role):
                pi = paired(vec[x[role]][j], vec[x["base"]][j])
                out[role] = {"config": x[role], "vs_base_EH6": pi, "finding": pi["interval"][1] < 0}
        res["tiers"][t] = out
    GPU1_V4.write_text(json.dumps(res, indent=1, sort_keys=True, ensure_ascii=False) + "\n", "utf-8")
    print(f"v4: {GPU1_V4} ({len(vec)} configs)")
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--anchor-ref", action="store_true")
    ap.add_argument("--anchors", action="store_true")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--s2-inputs", action="store_true", help="local: questions and the timing sample for the host")
    ap.add_argument("--s2", action="store_true", help="host: new-lane vectors, item-7 measurements, smoke checks")
    ap.add_argument("--pairs", action="store_true", help="local, after S2: the S3 pair list and hour estimate")
    ap.add_argument("--s3", action="store_true", help="host: reranker scoring of the pair list")
    ap.add_argument("--pairs-extra", action="store_true", help="local, TMAX: pairs of lanes outside pairs.json")
    ap.add_argument("--ceiling-full", action="store_true", help="with --pairs-extra: the ceiling model scores the full list")
    ap.add_argument("--tigpu", action="store_true", help="local, after S2: TIGPU pairs scored with gte-rr OpenVINO")
    ap.add_argument("--s4-pairs", action="store_true", help="local, after the freeze: the S4 host files (v4)")
    ap.add_argument("--s4", action="store_true", help="host: v4 pairs into index/gpu-sealed/, item-7 one-process check")
    ap.add_argument("--s4-local", action="store_true", help="local: v4 pairs of the TIGPU / TCPU configs (OpenVINO)")
    ap.add_argument("--v4", action="store_true", help="local: the holdout_v4 blind check (scored once)")
    ap.add_argument("--freeze", action="store_true", help="local: write GPU1_freeze.json from eval/results/GPU1.json")
    ap.add_argument("--f2-freeze1", action="store_true", help="local: Filter-2 freeze part 1 -> Filter2_freeze.json")
    ap.add_argument("--f2-freeze2", action="store_true", help="local: Filter-2 freeze part 2 (fit hashes, dev verdicts)")
    ap.add_argument("--s5a-pairs", action="store_true", help="local, after freeze part 1: the Filter-2 S5a host files (dev)")
    ap.add_argument("--s5a", action="store_true", help="host: the S5a pairs into index/gpu/")
    ap.add_argument("--s5a-merge", action="store_true", help="local: append the returned S5a scores to index/gpu/")
    ap.add_argument("--s5b-pairs", action="store_true", help="local, after both freeze parts: the S5b host files (holdout_v5)")
    ap.add_argument("--s5b", action="store_true", help="host: the S5b pairs into index/gpu-sealed-v5/")
    ap.add_argument("--s5b-merge", action="store_true", help="local: append the returned S5b scores to index/gpu-sealed-v5/")
    ap.add_argument("--hours", type=float, default=S3_HOURS)
    ap.add_argument("--only", help="dry run: comma-separated models (S2)")
    ap.add_argument("--limit", type=int, help="dry run: questions per set (S2, pairs) or pairs per model (S3)")
    ap.add_argument("--deadline", help="with --s3: ISO time with zone, e.g. 2026-10-28T21:30+08:00")
    a = ap.parse_args()
    if a.s2_inputs:
        s2_inputs()
    if a.s2:
        r = s2(a.device, set(a.only.split(",")) if a.only else None, a.limit)
        return 1 if any("error" in x for p in ("embed", "dense", "rerank") for x in r[p].values()) else 0
    if a.tigpu:
        tigpu_pairs(a.limit)
    if a.freeze:
        write_freeze(json.loads(GPU1_RESULTS.read_text("utf-8")))
    if a.f2_freeze1:
        write_f2_freeze1()
    if a.f2_freeze2:
        write_f2_freeze2()
    if a.s5a_pairs:
        s5a_pairs()
    if a.s5a:
        import datetime
        s5a(a.device, datetime.datetime.fromisoformat(a.deadline).timestamp() if a.deadline else None, a.limit)
    if a.s5a_merge:
        s5a_merge()
    if a.s5b_pairs:
        s5b_pairs()
    if a.s5b:
        import datetime
        s5b(a.device, datetime.datetime.fromisoformat(a.deadline).timestamp() if a.deadline else None, a.limit)
    if a.s5b_merge:
        s5b_merge()
    if a.pairs:
        build_pairs(a.limit)
    if a.pairs_extra:
        build_pairs_extra(a.ceiling_full)
    if a.s3:
        import datetime
        s3(a.device, a.hours, datetime.datetime.fromisoformat(a.deadline).timestamp() if a.deadline else None, a.limit)
    if a.s4_pairs:
        s4_pairs()
    if a.s4:
        import datetime
        s4(a.device, datetime.datetime.fromisoformat(a.deadline).timestamp() if a.deadline else None, a.limit)
    if a.s4_local:
        s4_local(a.limit)
    if a.v4:
        run_v4()
    if a.anchor_ref:
        anchor_ref()
    if a.anchors:
        return 1 if anchors(a.device)["stop"] else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
