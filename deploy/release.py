"""Deploy-1 item 28: immutable releases and rollback.

  deploy/.venv/bin/python -m deploy.release build [--mode search]   -> <releases>/<release_id>/ (release_id = sha256 of
                                                                       the canonical manifest)
  deploy/.venv/bin/python -m deploy.release switch <release_id>      -> `current` symlink (rollback = switch back)
  deploy/.venv/bin/python -m deploy.release list

The manifest: git commit, requirements-deploy.txt hashes, model manifest (id, revision, sha256 of every weight / IR /
remote-code / tokenizer file, precision, quantization, runtime, device class), access_levels.json and the tier manifests,
the Package-1 guard inputs when answer mode is on, the mode, gate2 / lookup flags and config. Secrets never enter it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from deploy.config import ACCESS_LEVELS, DEPLOY, REPO, Config, canon, sha256_file, sha256_obj, t48_conf

REQUIREMENTS = DEPLOY / "requirements-deploy.txt"
WORKER_NEED_GB = 3.4  # index/rerank/gte-rr/meta.json live.need_gb (granite + gte-rr process, path ['granite']); item 26 adds 1 GB


def _snapshot_files(cache: Path, repo: str, rev: str) -> dict[str, str]:
    d = cache / ("models--" + repo.replace("/", "--")) / "snapshots" / rev
    if not d.exists():
        return {}
    return {str(p.relative_to(d)): sha256_file(p.resolve()) for p in sorted(d.rglob("*")) if p.is_file() and p.suffix in
            (".json", ".safetensors", ".bin", ".py", ".model", ".txt") and "README" not in p.name}


def model_manifest(cfg: Config) -> list[dict]:
    import embed
    import retrieve as r
    from deploy.answer import device_class
    g = json.loads((embed.OUT / "granite" / "meta.json").read_text("utf-8"))
    rr = embed.RERANK["gte-rr"]
    ir = embed.ir_info("gte-rr") or {}
    return [
        {"role": "dense", "name": r.DEFAULT_DENSE, "id": embed.LOCAL["granite"]["id"], "revision": g["revision"],
         "files_sha256": _snapshot_files(cfg.hf_cache, embed.LOCAL["granite"]["id"], g["revision"]),
         "precision": g["dtype"], "quantization": None, "runtime": "sentence-transformers / torch (CPU)", "device_class": "cpu"},
        {"role": "rerank", "name": "gte-rr", "id": rr["id"], "revision": rr["revision"], "code_revision": rr["code_revision"],
         "code_sha256": rr["code_sha256"], "ir_sha256": {k: ir.get(k) for k in ("model.xml", "model.bin")},
         "tokenizer_sha256": _snapshot_files(cfg.hf_cache, rr["id"], rr["revision"]),
         "precision": "f16", "quantization": None, "runtime": "openvino-" + str(ir.get("openvino")),
         "device_class": "intel-igpu"},
        {"role": "host", "device_class": device_class()},
    ]


# Prod-1 item 8 (backend t48). The dirty check covers the spec's list plus every repository module the engine imports
# (deploy/tests/engine_t48.py checks that against sys.modules) and the corpus files mvp4 reads at run time.
T48_CODE = ("deploy", "retrieve.py", "embed.py", "mvp4.py", "reason.py", "flow.py", "mvp3_gpu.py", "llm1_host.py", "gpu.py",
            "mvp_index.py", "demo", "mvp4_prompts", "llm1_prompts", "answer_check.py", "eval/benchmark.py", "eval/bv2.py",
            "cases.py", "graph1.py", "alarm_words.py", "graph_r.py", "graph_r2.py", "llm1.py", "lookup_v3.py", "mvp_answer.py",
            "spec_v3.py", "tokenizer.py", "gen1_sets.py", "ingest.py", "corpus_v3",
            "desk.py", "confirmed_facts.json", "hr.py", "hr_registry.json",  # H1: not hr_list.json and build_hr.py, which only make the registry
            "asked.py", "turn.py", "door.py", "reply_language.py", "wish.py", "look_again.py", "show_row.py", "show_line.py", "typo.json", "scope.py", "series_check.py", "option_check.py", "strict_check.py", "infer_scope.py", "truth_check.py",
            # read by the modules above, most at import (deploy/tests/test_pins.py checks modules and files)
            "product_registry.json", "corpus.json", "terminology.json", "eval/results/GPU1_freeze.json",
            "docs/pdf-issues-firmware-mvp.md")
T48_DATA = ("index_mvp3", "index/spec_v3.jsonl", "index/graph1.jsonl", "index/cases.jsonl",
            "index/lookup_v3.jsonl")  # gitignored files the engine reads; the commit pin covers the rest
# (no index/graph_r2.jsonl: read only with DEXRAG_GRAPH2=1, which t48 pins absent, and not in the 2997be4 pack)
T48_PROMPTS = ("mvp4_prompts", "llm1_prompts/mvp3/id_system.txt", "llm1_prompts/flow")  # mvp4.py:29, mvp3_gpu.py:35, flow.py
T48_ROLES = ("answer", "embedding", "reranker")  # item 8: exactly one model each (review fix 1)
T48_RERANKER = "mxbai-rr-large"  # mvp3_gpu.RR (importing mvp3_gpu needs DEXRAG_MVP=3; engine_t48 asserts they are equal)
EDGE = 1 << 20  # start check of a large weight file: size + sha256 of its first and last MiB (Fable 11-10)
LARGE = 64 << 20


def _path(s: str) -> Path:
    p = Path(s)
    return p if p.is_absolute() else REPO / p


def _files(root: Path) -> list[Path]:
    """Every file under root except dot paths (.venv, .pytest_cache, .source_commit), __pycache__, *.pyc and *.tmp.
    The engine's encode cache index_mvp3/demo_m3_chunks.pt is included (review fix 3)."""
    if not root.is_dir():
        return [root]
    return [x for x in sorted(root.rglob("*")) if x.is_file() and not x.name.endswith((".tmp", ".pyc"))
            and not any(s.startswith(".") or s == "__pycache__" for s in x.relative_to(root).parts)]


def _edge_sha256(p: Path, size: int) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        h.update(f.read(EDGE))
        if size > EDGE:
            f.seek(max(EDGE, size - EDGE))
            h.update(f.read())
    return h.hexdigest()


def pin_paths(paths, base: Path | None = None) -> dict[str, dict]:
    """{path: {size, sha256, edge_sha256}} for every file under `paths` (keys relative to `base`, else as given / to
    the repository). A missing path refuses the build."""
    out = {}
    for s in paths:
        root = _path(str(s))
        if not root.exists():
            raise SystemExit(f"release: pinned path {s} does not exist")
        for f in _files(root):
            size = f.stat().st_size
            key = str(f.relative_to(base)) if base else (str(f.relative_to(REPO)) if f.is_relative_to(REPO) else str(f))
            out[key] = {"size": size, "sha256": sha256_file(f), "edge_sha256": _edge_sha256(f, size)}
    return out


def check_pins(pins: dict, full: bool) -> list[str]:
    """Differences between the files on disk and the release pins. Code, prompts, requirements and data files
    (index_mvp3 with the engine's encode cache included) are hashed fully at every start (PM 2026-11-10); only model
    weight files larger than LARGE are checked by size + first / last MiB, unless `full` (deploy.release verify)."""
    errs = []

    def one(path: Path, want: dict, sample: bool):
        if not path.is_file():
            return errs.append(f"{path}: missing")
        size = path.stat().st_size
        if size != want["size"]:
            return errs.append(f"{path}: size")
        ok = _edge_sha256(path, size) == want["edge_sha256"] if sample and size > LARGE else sha256_file(path) == want["sha256"]
        if not ok:
            errs.append(f"{path}: sha256")
    for group in ("code", "data", "prompts", "requirements"):
        for k, v in (pins.get(group) or {}).items():
            one(_path(k), v, False)
    for m in pins.get("models") or []:
        for k, v in m["files"].items():
            one(Path(m["path"]) / k, v, not full)
        extra = {str(f.relative_to(m["path"])) for f in _files(Path(m["path"]))} - set(m["files"]) if Path(m["path"]).is_dir() else set()
        errs += [f"{m['path']}/{k}: not in the release" for k in sorted(extra)]
    for group in ("code", "data", "prompts"):  # a file added under a pinned directory changes what the engine reads
        for root in (pins.get(f"{group}_roots") or []):
            have = {str(f.relative_to(REPO)) if f.is_relative_to(REPO) else str(f) for f in _files(_path(root))}
            errs += [f"{k}: not in the release" for k in sorted(have - set(pins[group]))]
    return errs


def t48_start_check(rel: dict, commit: str | None = None) -> None:
    """Item 8, worker start on t48: a clean commit equal to the running code, every pinned file as in the release.
    SystemExit refuses the start (the worker reports state "refused")."""
    if not rel.get("git_commit"):
        raise SystemExit("release has an empty git commit (deploy/.source_commit missing or empty); refusing to start (item 8)")
    c = rel["git_commit"]
    if c.endswith("+dirty") or c == "unknown":
        raise SystemExit(f"release commit {c} is not a clean commit; refusing to start (item 8)")
    now = git_commit(T48_CODE) if commit is None else commit
    if now != c:
        raise SystemExit(f"running code {now} is not the release commit {c}; refusing to start (item 8)")
    if not rel.get("pins"):
        raise SystemExit("t48 release without pins; refusing to start (item 8)")
    errs = check_pins(rel["pins"], full=False)
    if errs:
        raise SystemExit(f"{len(errs)} pinned file(s) differ from the release, e.g. {errs[:3]}; refusing to start (item 8)")


def git_commit(paths=("deploy", "retrieve.py", "embed.py")) -> str:
    """HEAD (+dirty when deploy/ or the search code differ; on t48 T48_CODE); in the service copy without .git,
    deploy/.source_commit written by install.sh."""
    src = DEPLOY / ".source_commit"
    if not (REPO / ".git").exists() and not (REPO.parent / ".git").exists() and src.exists():
        return src.read_text().strip()
    try:
        c = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--", *paths],
                               capture_output=True, text=True).stdout.strip()
        return c + ("+dirty" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def manifest(cfg: Config, mode: str = "search", flags: dict | None = None, answer: dict | None = None,
             amap_path: Path = ACCESS_LEVELS, enabled_levels: tuple = ("L3",), models: list | None = None) -> dict:
    tiers = {}
    for d in sorted(cfg.tiers.iterdir()) if cfg.tiers.exists() else []:
        m = json.loads((d / "manifest.json").read_text("utf-8"))
        tiers[d.name] = {"manifest_sha256": sha256_file(d / "manifest.json"), "tier_corpus_sha256": m["tier_corpus_sha256"],
                         "n_chunks": m["n_chunks"]}
    return {"schema": 1, "git_commit": git_commit(), "requirements_sha256": sha256_file(REQUIREMENTS),
            "models": model_manifest(cfg) if models is None else models,
            "access_levels": json.loads(amap_path.read_text("utf-8")), "access_levels_sha256": sha256_file(amap_path),
            "tiers": tiers, "mode": mode, "flags": {"gate2": False, "lookup": False} | (flags or {}), "answer": answer,
            "config": {"enabled_levels": list(enabled_levels), "queue_depth": cfg.queue_depth,
                       "window": {"days": list(cfg.window_days), "start": cfg.window_start, "stop": cfg.window_stop,
                                  "kill": cfg.window_kill},
                       "rate": {"per_min": cfg.rate_per_min, "per_day": cfg.rate_per_day}, "max_chars": cfg.max_chars,
                       "rr_token_cap": cfg.rr_token_cap, "worker_need_gb": WORKER_NEED_GB}}


def hf_hub() -> Path:
    """The Hugging Face cache this process (and the service, whose env file sets HF_HOME) loads models from."""
    if os.environ.get("HF_HUB_CACHE"):
        return Path(os.environ["HF_HUB_CACHE"])
    return Path(os.environ.get("HF_HOME") or Path.home() / ".cache" / "huggingface") / "hub"


def engine_models(model_name: str) -> dict[str, tuple[str, str]]:
    """role -> (repository id, revision) the engine and vLLM load: llm1_host.MODELS (answer), embed.M3 (llm1_host.m3_live),
    embed.CAUSAL[mvp3_gpu.RR] (gpu.scorer -> causal_scorer)."""
    import embed
    import llm1_host
    if model_name not in llm1_host.MODELS:
        raise SystemExit(f"t48 config: model_name {model_name!r} is not in llm1_host.MODELS")
    a, rr = llm1_host.MODELS[model_name], embed.CAUSAL[T48_RERANKER]
    return {"answer": (a["repo"], a["revision"]), "embedding": (embed.M3["id"], embed.M3["revision"]),
            "reranker": (rr["id"], rr["revision"])}


def manifest_t48(cfg: Config, conf: dict, amap_path: Path = ACCESS_LEVELS) -> dict:
    """Item 8. conf (JSON, written per host): llm_model (the id vLLM serves; /readyz checks it), model_name (the
    llm1_host.MODELS key: chat template and the reply's model field; gpu_demo.sh passes it as DEMO_MODEL_NAME), models
    [{role, id, revision, path}] (exactly answer, embedding, reranker; path = the snapshot directory in the cache the
    service loads from), vllm_args {flag: value} (the launch arguments that change answers or capacity), optional data /
    requirements path lists, rate {per_min, per_day} and t48 overrides (queue_depth, concurrency, budget_s, env, device,
    max_chars, state_max_bytes, contact)."""
    keys = ("queue_depth", "concurrency", "budget_s", "env", "device", "llm_model", "model_name", "max_chars", "state_max_bytes", "contact")
    t = t48_conf({"t48": {k: conf[k] for k in keys if k in conf}})
    if not t["llm_model"] or not t["model_name"] or not conf.get("models") or not conf.get("vllm_args"):
        raise SystemExit("t48 config needs llm_model, model_name, models and vllm_args")
    roles = sorted(m.get("role") for m in conf["models"])
    if roles != sorted(T48_ROLES):  # review fix 1
        raise SystemExit(f"t48 config: models must be exactly one each of {T48_ROLES}, got {roles}")
    # review fix 6: each pin is the snapshot the engine / vLLM really load (id + revision in the service's cache)
    hub, want = hf_hub(), engine_models(t["model_name"])
    for m in conf["models"]:
        if (m["id"], m["revision"]) != want[m["role"]]:
            raise SystemExit(f"t48 config: {m['role']} {m['id']}@{m['revision']} is not what the engine loads, {want[m['role']]}")
        snap = hub / ("models--" + m["id"].replace("/", "--")) / "snapshots" / m["revision"]
        if Path(m["path"]).resolve() != snap.resolve() or not snap.is_dir():
            raise SystemExit(f"t48 config: {m['role']} path {m['path']} is not the cache snapshot {snap}")
    if t["llm_model"] != want["answer"][0]:
        raise SystemExit(f"t48 config: llm_model {t['llm_model']} is not the answer model {want['answer'][0]}")
    t["env"] |= {"HF_HOME": str(hub.parent), "HF_HUB_CACHE": str(hub)}
    rate = conf.get("rate") or {"per_min": cfg.rate_per_min, "per_day": cfg.rate_per_day}
    data, extra_req = conf.get("data", T48_DATA), conf.get("requirements", [])
    pins = {"code": pin_paths(T48_CODE), "code_roots": [c for c in T48_CODE if _path(c).is_dir()],  # review fix 2
            "data": pin_paths(data), "data_roots": [str(d) for d in data if _path(str(d)).is_dir()],
            "prompts": pin_paths(T48_PROMPTS), "prompts_roots": [p for p in T48_PROMPTS if _path(p).is_dir()],
            "requirements": pin_paths([REQUIREMENTS, *extra_req]),
            "models": [{k: m[k] for k in ("role", "id", "revision", "path")} | {"files": pin_paths([m["path"]], base=Path(m["path"]))}
                       for m in conf["models"]]}
    return {"schema": 2, "backend": "t48", "mode": "t48", "git_commit": git_commit(T48_CODE),
            "requirements_sha256": sha256_file(REQUIREMENTS),
            "access_levels": json.loads(amap_path.read_text("utf-8")), "access_levels_sha256": sha256_file(amap_path),
            "t48": {k: t[k] for k in keys}, "pins": pins, "vllm_args": conf["vllm_args"],
            "config": {"enabled_levels": ["L3"], "queue_depth": t["queue_depth"],
                       "rate": {"per_min": int(rate["per_min"]), "per_day": int(rate["per_day"])}, "max_chars": t["max_chars"]}}


def build(cfg: Config, amap_path: Path = ACCESS_LEVELS, t48_config: dict | None = None, **kw) -> str:
    m = manifest_t48(cfg, t48_config, amap_path) if t48_config is not None else manifest(cfg, amap_path=amap_path, **kw)
    rid = sha256_obj(m)
    d = cfg.releases / rid
    if d.exists():
        return rid  # immutable: the same manifest is the same release
    tmp = cfg.releases / (rid + ".tmp")
    tmp.mkdir(parents=True)
    (tmp / "manifest.json").write_bytes(canon(m))
    (tmp / "access_levels.json").write_bytes(amap_path.read_bytes())
    for f in tmp.iterdir():
        f.chmod(0o444)
    os.rename(tmp, d)
    d.chmod(0o555)
    return rid


def switch(cfg: Config, rid: str) -> str | None:
    """Point `current` at rid; returns the previous release id (for rollback)."""
    cur = cfg.releases / "current"
    prev = cur.resolve().name if cur.is_symlink() else None
    if not (cfg.releases / rid / "manifest.json").exists():
        raise SystemExit(f"no release {rid}")
    tmp = cfg.releases / "current.tmp"
    if tmp.is_symlink() or tmp.exists():
        tmp.unlink()
    tmp.symlink_to(rid)
    os.replace(tmp, cur)
    (cfg.releases / "previous").unlink(missing_ok=True)
    if prev:
        (cfg.releases / "previous").symlink_to(prev)
    return prev


def verify(cfg: Config, rid: str) -> dict:
    d = cfg.releases / rid
    m = json.loads((d / "manifest.json").read_text("utf-8"))
    out = {"release_id_ok": sha256_obj(m) == rid,
           "access_levels_ok": sha256_file(d / "access_levels.json") == m["access_levels_sha256"]}
    if m.get("backend") == "t48":  # item 8: every pinned file hashed in full, the weights included
        errs = check_pins(m["pins"], full=True)
        out |= {"pins_ok": not errs, "pin_errors": errs}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--mode", default="search", choices=("search", "answer"))
    b.add_argument("--backend", default="search", choices=("search", "t48"))
    b.add_argument("--t48-config", metavar="JSON", help="t48 only: models, llm_model, vllm_args (see manifest_t48)")
    v = sub.add_parser("verify")
    v.add_argument("release_id")
    s = sub.add_parser("switch")
    s.add_argument("release_id")
    sub.add_parser("list")
    a = ap.parse_args()
    cfg = Config.from_env()
    if a.cmd == "build":
        if a.backend == "t48":
            if not a.t48_config:
                raise SystemExit("--backend t48 needs --t48-config")
            print(build(cfg, t48_config=json.loads(Path(a.t48_config).read_text("utf-8"))))
        else:
            print(build(cfg, mode=a.mode))
    elif a.cmd == "verify":
        print(json.dumps(verify(cfg, a.release_id)))
    elif a.cmd == "switch":
        from deploy.auth import rotate_key
        prev = switch(cfg, a.release_id)
        rotate_key(cfg)  # item 29: the HMAC key rotates on each release; restart the web process next
        print(json.dumps({"previous": prev, "current": a.release_id}))
    else:
        cur = (cfg.releases / "current").resolve().name if (cfg.releases / "current").is_symlink() else None
        for d in sorted(cfg.releases.iterdir()):
            if d.is_dir() and not d.is_symlink():
                print(("* " if d.name == cur else "  ") + d.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
