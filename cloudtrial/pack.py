#!/usr/bin/env python3
"""Cloud-Trial-1 CT-1: build and check the release tarball. Called by pack.sh; standard library only, so the check also
runs on a bare host.

  pack.py build <commit> --models FILE [--src REPO] [--data-root DIR] [--out DIR] [--freeze FILE]
                         [--t48-config FILE] [--proof FILE ...]
  pack.py check <tgz>

Content (a whitelist, not a copy of the tree):
  - code: the paths in deploy/release.py T48_CODE / T48_PROMPTS taken with `git archive <commit>` (committed files only, so a
    dirty working tree cannot leak in), plus cloudtrial/ (the installer itself);
  - data: release.T48_DATA from --data-root (the gitignored index files the engine reads);
  - meta/: models (id and revision per role), optional frozen vLLM package list, optional t48 config, proof/ files;
  - deploy/.source_commit, manifest.json (sha256 and size of every other file).
Never in a pack: sealed sets, reviews, PDFs, eval question files, secrets, git history, model weights. A denied path in the
code part is dropped and listed in manifest["excluded"]; a denied path in the data part, or in any --proof / meta file,
refuses the build. `check` repeats the denial and whitelist tests on the finished tarball.
"""
from __future__ import annotations

import argparse
import ast
import gzip
import hashlib
import io
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path, PurePosixPath

SCHEMA = 1
ROLES = ("answer", "embedding", "reranker")  # deploy.release.T48_ROLES
DENY = re.compile(
    r"holdout_|sealed|(^|/)reviews/|\.pdf$|\.step$|"          # sealed sets, review texts, source manuals
    r"(^|/)\.env(\.|$)|\.pem$|\.key$|(^|/)id_[rd]sa|(^|/)credentials|"    # secrets
    r"(^|/)accounts-[^/]*\.txt$|(^|/)roster[^/]*\.csv$|\.bak(-|$)|\.swp$|"  # account lists, backups
    r"(^|/)\.git(/|$)|(^|/)\.venv/|(^|/)__pycache__/|\.pyc$", re.I)
# eval/ may carry code only (T48_CODE lists eval/benchmark.py and eval/bv2.py); any other eval/ file is a question file
EVAL_NON_CODE = re.compile(r"(^|/)eval/(?!.*\.py$)")
# runtime files that are not code and not in T48_DATA, kept on purpose: the demo page's sample questions (demo/server.py
# reads them) and the deploy smoke set (deploy/smoke.json, release smoke check). Both predate this tool.
ALLOWED_NON_CODE = ("demo/questions.json", "deploy/smoke.json",
                    "eval/results/GPU1_freeze.json")  # retrieve.py reads it at import
HOST_WRITTEN = ("index_mvp3/demo_m3_chunks.pt",)  # the engine's encode cache: install.sh step 9 writes it on the host
FIXED = ("manifest.json", "deploy/.source_commit")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def denied(path: str) -> bool:
    return bool(DENY.search(path)) or (bool(EVAL_NON_CODE.search(path)) and path not in ALLOWED_NON_CODE)


def git(src: Path, *args: str, text: bool = True) -> str | bytes:
    r = subprocess.run(["git", "-C", str(src), *args], capture_output=True, text=text)
    if r.returncode:
        raise SystemExit(f"pack: git {' '.join(args[:2])} failed: {(r.stderr if text else r.stderr.decode()).strip()}")
    return r.stdout


def release_lists(src: Path, commit: str) -> dict[str, tuple[str, ...]]:
    """T48_CODE, T48_DATA, T48_PROMPTS as committed in deploy/release.py (read as literals, nothing imported)."""
    text = git(src, "show", f"{commit}:deploy/release.py")
    out = {}
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", "") in (
                "T48_CODE", "T48_DATA", "T48_PROMPTS"):
            out[node.targets[0].id] = tuple(ast.literal_eval(node.value))
    missing = {"T48_CODE", "T48_DATA", "T48_PROMPTS"} - set(out)
    if missing:
        raise SystemExit(f"pack: deploy/release.py at {commit} lacks {sorted(missing)}")
    return out


def service_model(src: Path, commit: str) -> dict[str, str]:
    """The answer model the commit pins: deploy/config.py SERVICE_MODEL, a key of llm1_host.py MODELS (literals only)."""
    got = {}
    for path, name in (("deploy/config.py", "SERVICE_MODEL"), ("llm1_host.py", "MODELS")):
        for node in ast.parse(git(src, "show", f"{commit}:{path}")).body:
            if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == name:
                got[name] = ast.literal_eval(node.value)
    if got.get("SERVICE_MODEL") not in got.get("MODELS", {}):
        raise SystemExit(f"pack: deploy/config.py at {commit} names no model of llm1_host.py")
    m = got["MODELS"][got["SERVICE_MODEL"]]
    return {"id": m["repo"], "revision": m["revision"]}


def models_from(path: Path) -> dict[str, dict]:
    """--models FILE: a t48 config ({"models": [{role, id, revision, ...}]}) or {role: [id, revision]} (what
    deploy.release.engine_models returns)."""
    raw = json.loads(path.read_text("utf-8"))
    if isinstance(raw, dict) and "models" in raw:
        got = {m["role"]: {"id": m["id"], "revision": m["revision"]} for m in raw["models"]}
    else:
        got = {role: {"id": v[0], "revision": v[1]} for role, v in raw.items()}
    if sorted(got) != sorted(ROLES) or not all(v["id"] and v["revision"] for v in got.values()):
        raise SystemExit(f"pack: models must be exactly {ROLES}, each with id and revision; got {sorted(got)}")
    return {r: got[r] for r in ROLES}


def data_files(root: Path, paths) -> dict[str, Path]:
    out = {}
    for s in paths:
        p = root / s
        if not p.exists():
            raise SystemExit(f"pack: data path {s} does not exist under {root}")
        for f in sorted([p] if p.is_file() else p.rglob("*")):
            rel = f.relative_to(root)
            if f.is_symlink():
                raise SystemExit(f"pack: data file {rel} is a link; refusing")
            if not f.is_file() or f.name.endswith(".tmp") or any(x.startswith(".") or x == "__pycache__" for x in rel.parts):
                continue
            key = rel.as_posix()
            if key in HOST_WRITTEN:
                continue
            if denied(key):
                raise SystemExit(f"pack: data file {key} matches the deny list; refusing")
            out[key] = f
    return out


def code_members(src: Path, commit: str, paths) -> tuple[dict[str, bytes], list[str]]:
    """{path: bytes} of the committed files under `paths` (git archive), and the paths dropped by the deny list."""
    raw = git(src, "archive", "--format=tar", commit, "--", *paths, text=False)
    files, dropped = {}, []
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as t:
        for m in t:
            if not m.isfile():
                if m.issym() or m.islnk():
                    raise SystemExit(f"pack: {m.name} is a link; refusing")
                continue
            if denied(m.name):
                dropped.append(m.name)
            else:
                files[m.name] = t.extractfile(m).read()
    return files, sorted(dropped)


def build(a) -> int:
    src = Path(a.src).resolve()
    commit = git(src, "rev-parse", "--verify", f"{a.commit}^{{commit}}").strip()
    lists = release_lists(src, commit)
    models = models_from(Path(a.models))
    configs = [models] + ([models_from(Path(a.t48_config))] if a.t48_config and Path(a.t48_config).is_file() else [])
    pinned = service_model(src, commit)
    if any(m["answer"] != pinned for m in configs):
        raise SystemExit(f"pack: the answer model is not the one {commit[:12]} pins ({pinned['id']}@{pinned['revision']}, deploy/config.py)")
    files: dict[str, bytes | Path] = {}
    code_paths = sorted(set(lists["T48_CODE"]) | set(lists["T48_PROMPTS"]) | {"cloudtrial"})
    code, dropped = code_members(src, commit, code_paths)
    files.update(code)
    droot = Path(a.data_root).resolve() if a.data_root else src
    data = data_files(droot, lists["T48_DATA"])
    files.update(data)
    meta = {}
    if a.freeze:
        meta["meta/venv-llm.freeze.txt"] = Path(a.freeze)
    if a.t48_config:
        meta["meta/t48-config.json"] = Path(a.t48_config)
    for p in a.proof or []:
        meta[f"meta/proof/{Path(p).name}"] = Path(p)
    for k, p in meta.items():
        if not p.is_file():
            raise SystemExit(f"pack: {p} is not a file")
        if denied(k) or denied(str(p.resolve())) or denied(str(p)):  # the source path counts, not only the file name
            raise SystemExit(f"pack: {p} matches the deny list; refusing")
        files[k] = p
    files["deploy/.source_commit"] = (commit + "\n").encode()
    files["meta/models.json"] = (json.dumps(models, indent=1, sort_keys=True) + "\n").encode()
    for must in ("deploy/release.py", "deploy/install/install.sh", "cloudtrial/install_all.sh"):
        if must not in files:
            raise SystemExit(f"pack: {must} is not in the pack (is it committed at {commit[:12]}?)")

    table = {}
    for k, v in sorted(files.items()):
        b = v if isinstance(v, bytes) else None
        table[k] = {"size": len(b) if b is not None else v.stat().st_size, "sha256": sha256_bytes(b) if b is not None else sha256_file(v)}
    freeze_lines = Path(a.freeze).read_text("utf-8").split() if a.freeze else None
    commit_time = git(src, "show", "-s", "--format=%cI", commit).strip()
    manifest = {"schema": SCHEMA, "commit": commit, "commit_time": commit_time, "models": models,
                "code_roots": code_paths, "data_roots": list(lists["T48_DATA"]), "data_files": sorted(data),
                "data_exact": [r for r in lists["T48_DATA"] if (droot / r).is_file()],
                "venv_llm_freeze": freeze_lines, "excluded": dropped, "files": table}
    mbytes = (json.dumps(manifest, indent=1, sort_keys=True) + "\n").encode()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    tgz = out / f"cloudtrial-{commit[:12]}.tgz"
    tmp = tgz.with_suffix(".tgz.tmp")
    with open(tmp, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as gz, \
            tarfile.open(fileobj=gz, mode="w", format=tarfile.PAX_FORMAT) as t:
        for k in sorted([*files, "manifest.json"]):
            v = mbytes if k == "manifest.json" else files[k]
            ti = tarfile.TarInfo(k)
            ti.mtime = 0
            ti.mode = 0o755 if k.endswith((".sh", "dexrag-ctl", "dexrag-uptime")) else 0o644
            ti.uname = ti.gname = "root"
            if isinstance(v, bytes):
                ti.size = len(v)
                t.addfile(ti, io.BytesIO(v))
            else:
                ti.size = v.stat().st_size
                with open(v, "rb") as f:
                    t.addfile(ti, f)
    tmp.replace(tgz)
    (out / (tgz.name + ".sha256")).write_text(f"{sha256_file(tgz)}  {tgz.name}\n")
    errs = check_tgz(tgz)
    if errs:
        tgz.unlink()
        raise SystemExit("pack: the finished tarball fails its own check: " + "; ".join(errs[:5]))
    print(f"{tgz} {tgz.stat().st_size} bytes, {len(files) + 1} files, commit {commit}, excluded {len(dropped)}")
    return 0


def check_tgz(tgz: Path) -> list[str]:
    """Problems found in a pack (empty list = good): sidecar sha, member set == manifest, sha256 and size of every file,
    deny list, whitelist (every file under a manifest root or a fixed name), required data files and models."""
    errs: list[str] = []
    side = tgz.with_name(tgz.name + ".sha256")
    if side.is_file():
        if side.read_text().split()[0] != sha256_file(tgz):
            errs.append("tarball sha256 differs from its .sha256 file")
    seen: dict[str, tuple[int, str]] = {}
    manifest = None
    with tarfile.open(tgz, "r:gz") as t:
        for m in t:
            p = PurePosixPath(m.name)
            if m.name.startswith("/") or ".." in p.parts:
                errs.append(f"unsafe member name {m.name}")
                continue
            if m.isdir():
                continue
            if not m.isfile():
                errs.append(f"{m.name}: not a regular file")
                continue
            data = t.extractfile(m).read()
            if m.name == "manifest.json":
                manifest = json.loads(data)
            else:
                seen[m.name] = (len(data), sha256_bytes(data))
    if manifest is None:
        return errs + ["no manifest.json"]
    want = manifest["files"]
    for k in sorted(set(want) - set(seen)):
        errs.append(f"{k}: in the manifest, not in the tarball")
    for k in sorted(set(seen) - set(want)):
        errs.append(f"{k}: in the tarball, not in the manifest")
    for k, (size, h) in seen.items():
        if k in want and (want[k]["size"] != size or want[k]["sha256"] != h):
            errs.append(f"{k}: size or sha256 differs from the manifest")
    roots = tuple(manifest["code_roots"]) + tuple(manifest["data_roots"]) + ("meta/", "cloudtrial")
    for k in seen:
        if denied(k):
            errs.append(f"{k}: matches the deny list")
        elif k not in FIXED and not any(k == r or k.startswith(r.rstrip("/") + "/") for r in roots):
            errs.append(f"{k}: outside the whitelist")
    for k in manifest["data_files"]:
        if k not in seen:
            errs.append(f"{k}: data file missing")
    have = set(manifest["data_files"]) | set(seen)
    for r in manifest["data_roots"]:  # a listed file must be there; a listed directory must hold at least one file
        if not any(k == r or k.startswith(r.rstrip("/") + "/") for k in have):
            errs.append(f"{r}: no file of this data root is in the pack")
        elif r in manifest.get("data_exact", []) and r not in seen:
            errs.append(f"{r}: data file missing")
    if sorted(manifest.get("models", {})) != sorted(ROLES):
        errs.append("manifest models are not exactly answer / embedding / reranker")
    sc = seen.get("deploy/.source_commit")
    if sc is None or sc[1] != sha256_bytes((manifest["commit"] + "\n").encode()):
        errs.append("deploy/.source_commit is not the manifest commit")
    return errs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("commit")
    b.add_argument("--models", required=True, metavar="FILE", help="t48 config or {role: [id, revision]} JSON")
    b.add_argument("--src", default=str(Path(__file__).resolve().parent.parent))
    b.add_argument("--data-root", help="where the gitignored T48_DATA files are (default: --src)")
    b.add_argument("--out", default=".")
    b.add_argument("--freeze", metavar="FILE")
    b.add_argument("--t48-config", metavar="FILE")
    b.add_argument("--proof", action="append", metavar="FILE")
    c = sub.add_parser("check")
    c.add_argument("tgz")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        return build(a)
    errs = check_tgz(Path(a.tgz))
    for e in errs[:50]:
        print("CHECK FAIL:", e, file=sys.stderr)
    print("pack check:", "ok" if not errs else f"{len(errs)} problem(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
