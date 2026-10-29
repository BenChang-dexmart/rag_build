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
import json
import os
import subprocess
import sys
from pathlib import Path

from deploy.config import ACCESS_LEVELS, DEPLOY, REPO, Config, canon, sha256_file, sha256_obj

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


def git_commit() -> str:
    """HEAD (+dirty when deploy/ or the search code differ); in the service copy without .git, deploy/.source_commit
    written by install.sh."""
    src = DEPLOY / ".source_commit"
    if not (REPO / ".git").exists() and not (REPO.parent / ".git").exists() and src.exists():
        return src.read_text().strip()
    try:
        c = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--", "deploy", "retrieve.py", "embed.py"],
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


def build(cfg: Config, amap_path: Path = ACCESS_LEVELS, **kw) -> str:
    m = manifest(cfg, amap_path=amap_path, **kw)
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
    return {"release_id_ok": sha256_obj(m) == rid,
            "access_levels_ok": sha256_file(d / "access_levels.json") == m["access_levels_sha256"]}


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--mode", default="search", choices=("search", "answer"))
    s = sub.add_parser("switch")
    s.add_argument("release_id")
    sub.add_parser("list")
    a = ap.parse_args()
    cfg = Config.from_env()
    if a.cmd == "build":
        print(build(cfg, mode=a.mode))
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
