"""Deploy-1 items 11-15, 19: access levels, per-tier stores, the route wrap and record-level classification.

  deploy/.venv/bin/python -m deploy.tiers build [--state DIR]   -> <state>/tiers/<level>/ for every level with a chunk
  deploy/.venv/bin/python -m deploy.tiers verify [--state DIR]  -> manifest check + the L3 = full-store check (item 12)

Per-tier stores are built offline from the master stores (index/embeddings/granite, index/rerank/gte-rr); nothing at
serve time filters a shared store (R4). The master stores are only read.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import retrieve as r

from deploy.config import ACCESS_LEVELS, LEVELS, Config, level_rank, sha256_file

DENSE_MODEL, RR_MODEL = r.DEFAULT_DENSE, r.DEFAULT_RERANK[0]
TIER_FILES = ("chunks.jsonl", "vectors.jsonl", "rerank/scores.jsonl", "rerank/meta.json", "classify.json")


# --- the map (item 11) -------------------------------------------------------------------------------------------------
def load_access_map(path: Path = ACCESS_LEVELS) -> tuple[dict[str, str], str]:
    m = json.loads(path.read_text("utf-8"))
    if tuple(m["levels"]) != LEVELS:
        raise SystemExit(f"{path}: levels must be {LEVELS}")
    for d, lv in m["documents"].items():
        if lv not in LEVELS:
            raise SystemExit(f"{path}: {d} has unknown level {lv!r}")
    return dict(m["documents"]), sha256_file(path)


def doc_level(amap: dict[str, str], doc_id: str) -> str:
    """Item 11 / 32(f): a doc_id missing from the map is L4 (fail closed)."""
    return amap.get(doc_id, "L4")


def tier_chunks(chunks: list[dict], amap: dict[str, str], level: str) -> list[dict]:
    return [c for c in chunks if level_rank(level) >= level_rank(doc_level(amap, c["doc_id"]))]


def doc_key(c: dict) -> str:
    return r.emb_key("document", r.prefix_text(c, c["text"]))


def classify_table(chunks: list[dict], amap: dict[str, str], products: list[str]) -> dict:
    """Item 19 inputs, computed at build time from the full map: product -> lowest level of a document carrying it
    (a product with no document is L4); identifier sha256 -> lowest level of a chunk containing it. Identifiers are
    stored as hashes only, so a lower worker holds no higher-tier identifier text."""
    plv: dict[str, str] = {p: "L4" for p in products}
    ilv: dict[str, str] = {}
    for c in chunks:
        lv = doc_level(amap, c["doc_id"])
        if c.get("product_id"):
            p = c["product_id"]
            plv[p] = min(plv.get(p, "L4"), lv, key=level_rank)
        for ident in r.identifiers(c["text"]):
            h = hashlib.sha256(ident.encode()).hexdigest()
            ilv[h] = min(ilv.get(h, "L4"), lv, key=level_rank)
    return {"products": dict(sorted(plv.items())), "identifier_sha256": dict(sorted(ilv.items()))}


# --- build (item 12) ---------------------------------------------------------------------------------------------------
def _write(p: Path, data: bytes) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    p.chmod(0o600)


def build(out: Path, chunks: list[dict], vectors_path: Path, rr_dir: Path, amap_path: Path = ACCESS_LEVELS,
          products: list[str] | None = None, levels: tuple = LEVELS) -> dict:
    """Writes out/<level>/ for each level with at least one chunk; returns {level: manifest}."""
    amap, amap_sha = load_access_map(amap_path)
    products = sorted(json.loads(r.REGISTRY.read_text("utf-8"))["products"]) if products is None else products
    cls = json.dumps(classify_table(chunks, amap, products), sort_keys=True, ensure_ascii=False, indent=1).encode() + b"\n"
    vec_lines = vectors_path.read_bytes().splitlines(keepends=True)
    rr_lines = (rr_dir / "scores.jsonl").read_bytes().splitlines(keepends=True)
    rr_meta = json.loads((rr_dir / "meta.json").read_text("utf-8"))
    out_m = {}
    for lv in levels:
        cs = tier_chunks(chunks, amap, lv)
        if not cs:
            continue
        d = out / lv
        keys = {doc_key(c) for c in cs}
        corpus = r.corpus_hash(cs)
        _write(d / "chunks.jsonl", b"".join(json.dumps(c, ensure_ascii=False, sort_keys=True).encode() + b"\n" for c in cs))
        _write(d / "vectors.jsonl", b"".join(x for x in vec_lines if x.strip() and json.loads(x)["sha"] in keys))
        _write(d / "rerank" / "scores.jsonl", b"".join(x for x in rr_lines if x.strip() and json.loads(x)["k"][64:] in keys))
        meta = rr_meta | {"corpus": corpus}  # same settings hash; the tier's corpus (item 12)
        _write(d / "rerank" / "meta.json", (json.dumps(meta, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode())
        _write(d / "classify.json", cls)
        man = {"level": lv, "tier_corpus_sha256": corpus, "n_chunks": len(cs), "access_levels_sha256": amap_sha,
               "dense": DENSE_MODEL, "rerank": RR_MODEL, "files": {f: sha256_file(d / f) for f in TIER_FILES}}
        _write(d / "manifest.json", (json.dumps(man, sort_keys=True, indent=1) + "\n").encode())
        out_m[lv] = man
    return out_m


def build_real(cfg: Config) -> dict:
    return build(cfg.tiers, r.load_chunks(), r.EMBEDDINGS / DENSE_MODEL / "vectors.jsonl", r.ROOT / "index" / "rerank" / RR_MODEL)


def verify_manifest(d: Path, amap_sha: str | None = None) -> dict:
    """Item 25 /readyz 'tier manifest verified'; 32(g): the map in force must be the one the tier was built from."""
    man = json.loads((d / "manifest.json").read_text("utf-8"))
    for f, h in man["files"].items():
        if sha256_file(d / f) != h:
            raise SystemExit(f"tier {man['level']}: {f} does not match its manifest")
    if amap_sha is not None and man["access_levels_sha256"] != amap_sha:
        raise SystemExit(f"tier {man['level']}: built from another access_levels.json; build a new release (item 15)")
    return man


def verify_l3_full(d: Path) -> dict:
    """Item 12 / 32(h): the L3 store against the existing full stores. Chunks, rerank scores and meta: byte / content
    equality. Vectors: every corpus document vector equal to the master row; the master's other rows (query vectors of
    benchmark questions, plain-text reps, earlier chunk versions) are not tier content and are not copied."""
    full = r.load_chunks()
    cs = [json.loads(x) for x in (d / "chunks.jsonl").read_text("utf-8").splitlines()]
    rr = r.ROOT / "index" / "rerank" / RR_MODEL
    master_v = r.load_vectors(DENSE_MODEL)
    tier_v = {x["sha"]: x["v"] for x in map(json.loads, (d / "vectors.jsonl").read_text("utf-8").splitlines())}
    keys = {doc_key(c) for c in full}
    out = {"chunks_equal": cs == full,
           "rerank_scores_bytes_equal": (d / "rerank/scores.jsonl").read_bytes() == (rr / "scores.jsonl").read_bytes(),
           "rerank_meta_bytes_equal": (d / "rerank/meta.json").read_bytes() == (rr / "meta.json").read_bytes(),
           "vectors_doc_keys_equal": set(tier_v) == keys,
           "vectors_rows_equal_master": all(master_v.get(k) == v for k, v in tier_v.items()),
           "vectors_master_rows_not_copied": len(master_v) - len(tier_v)}
    out["ok"] = all(v for k, v in out.items() if k != "vectors_master_rows_not_copied")
    return out


# --- route wrap (item 12) and full-map classification (item 19) --------------------------------------------------------
class TierAnalyzer:
    """Wraps a retrieve.Analyzer: route() keeps only products with at least one tier chunk (product_registry.json is
    frozen, so the restriction lives here). `extra` = a test-only route table [(product_id, compiled regex)] (32)."""

    def __init__(self, inner: r.Analyzer, allowed: set[str], extra: list | None = None, record=None):
        self._inner, self.allowed, self.extra, self._record = inner, set(allowed), list(extra or []), record

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def route(self, text: str) -> list[str]:
        n = r.normalize(text)
        found = set(self._inner.route(text)) | {p for p, rx in self.extra if rx.search(n)}
        out = sorted(p for p in found if p in self.allowed)
        if self._record is not None:
            self._record("route", out)
        return out


class Classifier:
    """Item 19: record_level = max(asker, evidence levels, levels of products / identifiers the full-map route
    recognises in the question). Runs inside the worker for classification only; never reaches the tier search."""

    def __init__(self, table: dict, extra: list | None = None):
        self.products, self.idents = table["products"], table["identifier_sha256"]
        self.full = TierAnalyzer(r.Analyzer(r.DEFAULT), set(self.products), extra)

    def record_level(self, question: str, user_level: str, evidence_levels: list[str]) -> str:
        lv = [user_level, *evidence_levels]
        lv += [self.products.get(p, "L4") for p in self.full.route(question)]
        lv += [self.idents[h] for i in r.identifiers(question) if (h := hashlib.sha256(i.encode()).hexdigest()) in self.idents]
        return max(lv, key=level_rank)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("build", "verify"))
    ap.add_argument("--state", type=Path)
    a = ap.parse_args()
    cfg = Config.from_env(**({"state": a.state} if a.state else {}))
    if a.cmd == "build":
        cfg.ensure()
        man = build_real(cfg)
        print(json.dumps({lv: {"n_chunks": m["n_chunks"], "tier_corpus_sha256": m["tier_corpus_sha256"]} for lv, m in man.items()}))
    _, sha = load_access_map()
    for d in sorted(cfg.tiers.iterdir()):
        verify_manifest(d, sha)
    res = verify_l3_full(cfg.tiers / "L3")
    print(json.dumps(res))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
