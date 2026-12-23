#!/usr/bin/env python3
"""Laptop side of the whole test suite on the GPU host, which is Linux (docs/briefs/2026-12-23/host-run.md); suite_host.sh is the other side.

  suite_pack.py COMMIT --to suite.tgz

What the host lacks and gets from here, nothing from the network:
  the checkout    .git of COMMIT alone (and of the one older commit a test reads), not the history
  the inputs      run_tests.SETUP, from the same directories as `run_tests.py --setup`
  main/           the stored runs that tests read under /data/Dexmart/rag
  pylib/          pytest and openpyxl with what they need: pure Python, from this laptop's .venv
  home/           tokenizer and configuration of the two old-index models, without the weights
A path that names a sealed or holdout set is refused."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata as md
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
import run_tests  # noqa: E402

SOURCES = [Path("C:/data/tmp/dx/cand3"), Path("C:/data/Dexmart/rag"), Path("C:/data/Dexmart/rag-post")]
MAIN_INPUTS = ["gpu_job/e1/e1/replay/matrix.jsonl", "gpu_job/flow1s2/out/matrix.jsonl", "gpu_job/reader1/a2/replay/matrix.jsonl"]
PURE = ("pytest", "pluggy", "iniconfig", "packaging", "pygments", "openpyxl", "et_xmlfile")
OLD_COMMIT = "35147f9"  # eval/a2/test_a2.py test_prompt_files compares with it
HUB = Path("C:/data/hf-cache/hub")
MODELS = ("models--ibm-granite--granite-embedding-311m-multilingual-r2", "models--Alibaba-NLP--gte-multilingual-reranker-base", "models--Alibaba-NLP--new-impl")
WEIGHTS = (".safetensors", ".bin", ".onnx", ".gguf", ".pt")


def refuse_sealed(p: Path) -> Path:
    for x in (p, p.resolve()):
        if run_tests.sealed_path(str(x).replace("C:", "")) or re.search(r"sealed|holdout", x.as_posix(), re.I):
            raise SystemExit(f"suite: refused, a sealed or holdout path: {x}")
    return p


def files(src: Path) -> list[Path]:
    return sorted(p for p in src.rglob("*") if p.is_file()) if src.is_dir() else [src]


def inputs(rels: list[str], sources: list[Path], to: str) -> list[tuple[Path, str]]:
    out = []
    for rel in rels:
        src = next((s / rel for s in sources if (s / rel).exists()), None)
        if src is None:
            raise SystemExit(f"suite: {rel}: in none of {', '.join(map(str, sources))}")
        out += [(refuse_sealed(f), f"{to}/{rel}" + (f"/{f.relative_to(src).as_posix()}" if src.is_dir() else "")) for f in files(src)]
    return out


def pylib() -> list[tuple[Path, str]]:
    out = []
    for name in PURE:
        d = md.distribution(name)
        if "none-any" not in (d.read_text("WHEEL") or ""):
            raise SystemExit(f"suite: {name} is not pure Python")
        out += [(Path(d.locate_file(f)), f"pylib/{f.as_posix()}") for f in d.files or []
                if not f.as_posix().startswith("..") and f.suffix != ".pyc" and Path(d.locate_file(f)).is_file()]
    return out


def tokenizers() -> list[tuple[Path, str]]:
    return [(f, f"home/.cache/huggingface/hub/{m}/{f.relative_to(HUB / m).as_posix()}") for m in MODELS for sub in ("refs", "snapshots")
            for f in files(HUB / m / sub) if f.suffix not in WEIGHTS and (HUB / m / sub).is_dir()]


def git_dir(commit: str, at: Path) -> None:
    def git(*args: str) -> None:
        subprocess.run(["git", "-C", str(at), *args], check=True, stdout=subprocess.DEVNULL)
    git("init", "-q")
    for k, v in (("core.autocrlf", "false"), ("core.filemode", "true"), ("core.symlinks", "true"), ("gc.auto", "0")):
        git("config", k, v)
    any_commit = "git -c uploadpack.allowAnySHA1InWant=true upload-pack"
    git("fetch", "-q", "--depth", "1", "--upload-pack", any_commit, ROOT.as_uri(), commit, rev(OLD_COMMIT))
    git("update-ref", "refs/suite/commit", commit)  # a file in refs/: tar holds files only, and without refs/ this is no repository
    git("update-ref", "--no-deref", "HEAD", commit)


def rev(name: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--verify", f"{name}^{{commit}}"], check=True, capture_output=True, text=True).stdout.strip()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("commit")
    ap.add_argument("--to", type=Path, required=True)
    a = ap.parse_args()
    commit = rev(a.commit)
    held = inputs(run_tests.SETUP, SOURCES, "data/suite/rag") + inputs(MAIN_INPUTS, SOURCES[1:2], "data/Dexmart/rag") + pylib() + tokenizers()
    for rel, want in run_tests.INDEX_SHA.items():
        got = next(f for f, name in held if name == f"data/suite/rag/{rel}")
        if hashlib.sha256(got.read_bytes()).hexdigest() != want:
            raise SystemExit(f"suite: {got} is not the index run_tests.py pins")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        git_dir(commit, Path(d))
        runner = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:eval/sys1/suite_host.sh"], check=True, capture_output=True).stdout
        Path(d, "suite_host.sh").write_bytes(runner)
        Path(d, "COMMIT").write_text(commit + "\n", newline="\n")
        held += [(f, f"data/suite/rag/.git/{f.relative_to(Path(d, '.git')).as_posix()}") for f in files(Path(d, ".git"))]
        held += [(Path(d, "suite_host.sh"), "suite_host.sh"), (Path(d, "COMMIT"), "COMMIT")]

        def plain(t: tarfile.TarInfo) -> tarfile.TarInfo:
            t.mode, t.uid, t.gid, t.uname, t.gname = 0o644, 0, 0, "", ""
            return t
        a.to.parent.mkdir(parents=True, exist_ok=True)
        with tarfile.open(a.to, "w:gz", dereference=True, compresslevel=6) as tar:
            for f, name in held:
                tar.add(f, name, recursive=False, filter=plain)
    (a.to.parent / (a.to.name + ".sha256")).write_text(f"{hashlib.sha256(a.to.read_bytes()).hexdigest()}  {a.to.name}\n", newline="\n")
    print(f"suite: {commit[:7]}, {len(held)} files, {os.path.getsize(a.to) / 1e6:.0f} MB: {a.to}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
