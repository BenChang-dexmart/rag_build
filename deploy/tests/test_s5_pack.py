"""S5 (host and deploy packaging): cloudtrial/pack.sh (CT-1), cloudtrial/install_all.sh (CT-2) and the boot behaviour of the
systemd units (CT-3). Offline: a fake repository and fake index in a temporary directory, stub commands (nvidia-smi, dpkg,
apt-get, systemctl, a stub install.sh) on PATH, no engine, no model, no network, no root."""
from __future__ import annotations

import configparser
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import unittest
from pathlib import Path

from deploy.config import REPO
from deploy.tests import helpers as H

CT = REPO / "cloudtrial"
INSTALL_DIR = REPO / "deploy" / "install"
DENY_TEXT = re.compile(r"holdout_|-sealed|reviews/|\.pdf$")  # the spec's acceptance regexp (CT-1)
MODELS = {"answer": ["org/answer-model", "a" * 40], "embedding": ["org/embed-model", "b" * 40],
          "reranker": ["org/rerank-model", "c" * 40]}
RELEASE_PY = '''T48_CODE = ("deploy", "retrieve.py", "eval", "corpus_v3", "demo")
T48_DATA = ("index_mvp3", "index/spec_v3.jsonl")
T48_PROMPTS = ("mvp4_prompts",)
'''
STUB_INSTALL = '''#!/usr/bin/env bash
echo "install.sh $*" >> "$IA_LOG"
test -s "$(dirname "$0")/../.source_commit" || { echo "no source commit" >&2; exit 1; }
'''


def git(cwd: Path, *a: str) -> str:
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    return subprocess.run(["git", "-C", str(cwd), *a], check=True, capture_output=True, text=True, env=env).stdout.strip()


def write(root: Path, rel: str, text: str | bytes = "x\n", mode: int | None = None) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text if isinstance(text, bytes) else text.encode())
    if mode:
        p.chmod(mode)


def make_repo(root: Path) -> str:
    """A fake repo: the real cloudtrial/ scripts, a stub deploy/install/install.sh, decoys that must never be packed."""
    root.mkdir(parents=True)
    git(root, "init", "-q")
    (root / "cloudtrial").mkdir()
    for f in ("pack.sh", "pack.py", "install_all.sh", "fetch_models.py", "make_accounts.sh"):
        shutil.copy(CT / f, root / "cloudtrial" / f)
    write(root, "deploy/release.py", RELEASE_PY)
    write(root, "deploy/install/install.sh", STUB_INSTALL, 0o755)
    write(root, "deploy/install/dexrag-ctl", "#!/bin/sh\n", 0o755)
    write(root, "deploy/app.py", "APP = 1\n")
    write(root, "deploy/smoke.json", "[]\n")
    write(root, "deploy/config.py", 'SERVICE_MODEL = "m"\n')
    write(root, "llm1_host.py", f'MODELS = {{"m": {{"repo": "{MODELS["answer"][0]}", "revision": "{MODELS["answer"][1]}"}}}}\n')
    write(root, "retrieve.py", "R = 1\n")
    write(root, "demo/server.py", "S = 1\n")
    write(root, "demo/questions.json", "[]\n")
    write(root, "mvp4_prompts/a.txt", "prompt\n")
    write(root, "eval/benchmark.py", "B = 1\n")
    write(root, "corpus_v3/README.md", "corpus\n")
    # decoys inside committed T48_CODE roots: all must be dropped and reported
    for d in ("eval/dev150.jsonl", "eval/holdout_v7_q.jsonl", "corpus_v3/x-sealed/a.md", "corpus_v3/reviews/r.md",
              "corpus_v3/manual.pdf", "deploy/.env", "deploy/accounts-20261209.txt", "deploy/server.key", "demo/id_rsa"):
        write(root, d, "secret-or-question\n")
    git(root, "add", "-A", "-f")
    git(root, "commit", "-qm", "fake")
    return git(root, "rev-parse", "HEAD")


def make_data(root: Path) -> None:
    write(root, "index_mvp3/chunks.jsonl", '{"c": 1}\n')
    write(root, "index_mvp3/embeddings/v/vectors.jsonl", '{"v": 1}\n')
    write(root, "index_mvp3/demo_m3_chunks.pt", "host cache\n")  # written on the host, never packed
    write(root, "index/spec_v3.jsonl", '{"s": 1}\n')
    write(root, "index/gpu-sealed/q.jsonl", "sealed decoy\n")   # not in T48_DATA
    write(root, "index/graph1.jsonl", "not listed\n")


def members(tgz: Path) -> set[str]:
    with tarfile.open(tgz, "r:gz") as t:
        return {m.name for m in t if m.isfile()}


def tamper(src: Path, dst: Path, add: dict[str, bytes] | None = None, drop=(), fix_manifest: bool = True) -> Path:
    """Copy a pack with files added / removed; with fix_manifest the manifest is rewritten to agree (a malicious or sloppy
    packer, not a corrupt file)."""
    import hashlib
    with tarfile.open(src, "r:gz") as t:
        files = {m.name: t.extractfile(m).read() for m in t if m.isfile()}
    files = {k: v for k, v in files.items() if k not in drop}
    files.update(add or {})
    man = json.loads(files["manifest.json"])
    if fix_manifest:
        man["files"] = {k: {"size": len(v), "sha256": hashlib.sha256(v).hexdigest()} for k, v in files.items() if k != "manifest.json"}
        man["data_files"] = [k for k in man["data_files"] if k in files]
        files["manifest.json"] = json.dumps(man).encode()
    with tarfile.open(dst, "w:gz") as t:
        for k, v in sorted(files.items()):
            ti = tarfile.TarInfo(k)
            ti.size = len(v)
            t.addfile(ti, io.BytesIO(v))
    return dst


class Base(unittest.TestCase):
    def setUp(self):
        H.TMP_BASE.mkdir(parents=True, exist_ok=True)
        import tempfile
        self.d = Path(tempfile.mkdtemp(dir=H.TMP_BASE, prefix="s5-"))
        self.repo = self.d / "repo"
        self.commit = make_repo(self.repo)
        self.data = self.d / "data"
        make_data(self.data)
        self.models = self.d / "models.json"
        self.models.write_text(json.dumps(MODELS))
        self.out = self.d / "out"

    def tearDown(self):
        H.cleanup(self.d)

    def pack(self, *extra, commit=None, data=None, models=None, check=True):
        r = subprocess.run(["bash", str(self.repo / "cloudtrial" / "pack.sh"), commit or self.commit, "--src", str(self.repo),
                            "--data-root", str(data or self.data), "--out", str(self.out), "--models", str(models or self.models), *extra],
                           capture_output=True, text=True)
        if check:
            self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def check(self, tgz: Path):
        return subprocess.run(["bash", str(self.repo / "cloudtrial" / "pack.sh"), "--check", str(tgz)], capture_output=True, text=True)

    @property
    def tgz(self) -> Path:
        return self.out / f"cloudtrial-{self.commit[:12]}.tgz"


class PackContents(Base):
    def test_whitelist_and_deny(self):
        self.pack()
        names = members(self.tgz)
        want = {"manifest.json", "deploy/.source_commit", "meta/models.json", "deploy/release.py", "deploy/app.py", "deploy/smoke.json", "deploy/config.py",
                "deploy/install/install.sh", "deploy/install/dexrag-ctl", "retrieve.py", "demo/server.py", "demo/questions.json",
                "mvp4_prompts/a.txt", "eval/benchmark.py", "corpus_v3/README.md", "index_mvp3/chunks.jsonl",
                "index_mvp3/embeddings/v/vectors.jsonl", "index/spec_v3.jsonl", "cloudtrial/pack.sh", "cloudtrial/pack.py",
                "cloudtrial/install_all.sh", "cloudtrial/fetch_models.py", "cloudtrial/make_accounts.sh"}
        self.assertEqual(names, want)
        self.assertEqual([n for n in names if DENY_TEXT.search(n)], [])
        man = json.loads(subprocess.run(["tar", "xzOf", str(self.tgz), "manifest.json"], capture_output=True, text=True).stdout)
        self.assertEqual(man["commit"], self.commit)
        self.assertEqual(man["models"]["answer"], {"id": "org/answer-model", "revision": "a" * 40})
        self.assertEqual(set(man["excluded"]), {"eval/dev150.jsonl", "eval/holdout_v7_q.jsonl", "corpus_v3/x-sealed/a.md",
                                                "corpus_v3/reviews/r.md", "corpus_v3/manual.pdf", "deploy/.env",
                                                "deploy/accounts-20261209.txt", "deploy/server.key", "demo/id_rsa"})
        self.assertEqual(self.check(self.tgz).returncode, 0)
        self.assertTrue((self.out / (self.tgz.name + ".sha256")).is_file())

    def test_source_commit_and_reproducible(self):
        self.pack()
        first = (self.out / (self.tgz.name + ".sha256")).read_text()
        with tarfile.open(self.tgz) as t:
            self.assertEqual(t.extractfile("deploy/.source_commit").read().decode(), self.commit + "\n")
        self.pack()
        self.assertEqual((self.out / (self.tgz.name + ".sha256")).read_text(), first)

    def test_uncommitted_changes_never_enter(self):
        write(self.repo, "deploy/app.py", "APP = 'dirty'\n")
        write(self.repo, "deploy/untracked.py", "U = 1\n")
        self.pack()
        with tarfile.open(self.tgz) as t:
            self.assertEqual(t.extractfile("deploy/app.py").read(), b"APP = 1\n")
        self.assertNotIn("deploy/untracked.py", members(self.tgz))

    def test_denied_data_file_refuses_the_build(self):
        write(self.data, "index_mvp3/holdout_v9_scores.jsonl", "q\n")
        r = self.pack(check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("deny list", r.stderr)
        self.assertFalse(self.tgz.exists())

    def test_missing_data_path_and_bad_models_refuse(self):
        shutil.rmtree(self.data / "index_mvp3")
        self.assertNotEqual(self.pack(check=False).returncode, 0)
        make_data(self.data)
        bad = self.d / "bad.json"
        bad.write_text(json.dumps({k: v for k, v in MODELS.items() if k != "reranker"}))
        self.assertNotEqual(self.pack(models=bad, check=False).returncode, 0)

    def test_an_answer_model_the_commit_does_not_pin_refuses(self):
        other = self.d / "other.json"
        other.write_text(json.dumps(MODELS | {"answer": ["org/other-model", "a" * 40]}))
        for r in (self.pack(models=other, check=False), self.pack("--t48-config", str(other), check=False)):
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("the answer model is not the one", r.stderr)
        self.assertFalse(self.tgz.exists())

    def test_proof_file_from_a_sealed_directory_refuses(self):
        for dirname in ("regress-sealed", "gpu-sealed-v6", "sealed", "holdout_v7"):
            sd = self.d / dirname
            sd.mkdir()
            (sd / "answers.jsonl").write_text("{}")
            r = self.pack("--proof", str(sd / "answers.jsonl"), check=False)
            self.assertNotEqual(r.returncode, 0, dirname)
            self.assertFalse(self.tgz.exists(), dirname)
        for opt in ("--freeze", "--t48-config"):
            sd = self.d / "x-sealed"
            sd.mkdir(exist_ok=True)
            (sd / "f.json").write_text("{}")
            self.assertNotEqual(self.pack(opt, str(sd / "f.json"), check=False).returncode, 0, opt)

    def test_symlink_in_data_refuses(self):
        outside = self.d / "elsewhere.jsonl"
        outside.write_text("x")
        (self.data / "index_mvp3" / "link.jsonl").symlink_to(outside)
        r = self.pack(check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("link", r.stderr)

    def test_denied_proof_file_refuses(self):
        p = self.d / "holdout_proof.json"
        p.write_text("{}")
        self.assertNotEqual(self.pack("--proof", str(p), check=False).returncode, 0)
        ok = self.d / "proof.json"
        ok.write_text("{}")
        self.pack("--proof", str(ok))
        self.assertIn("meta/proof/proof.json", members(self.tgz))


class PackCheck(Base):
    def setUp(self):
        super().setUp()
        self.pack()

    def test_sneaked_sealed_and_eval_files_fail_even_with_a_matching_manifest(self):
        for name in ("index/gpu-sealed/q.jsonl", "corpus_v3/holdout_v7.json", "eval/dev150.jsonl", "deploy/x.pdf",
                     "reviews/2026-12-09.md", "deploy/.env", "meta/accounts-1.txt"):
            bad = tamper(self.tgz, self.d / "bad.tgz", add={name: b"x"})
            r = self.check(bad)
            self.assertEqual(r.returncode, 1, name)
            self.assertIn(name, r.stderr)

    def test_file_outside_every_root_fails(self):
        r = self.check(tamper(self.tgz, self.d / "bad.tgz", add={"home/ben/note.txt": b"x"}))
        self.assertEqual(r.returncode, 1)
        self.assertIn("outside the whitelist", r.stderr)

    def test_removed_data_file_fails(self):
        for name in ("index_mvp3/chunks.jsonl", "index/spec_v3.jsonl", "index_mvp3/embeddings/v/vectors.jsonl"):
            self.assertEqual(self.check(tamper(self.tgz, self.d / "a.tgz", drop=[name], fix_manifest=False)).returncode, 1, name)
        # a rewritten manifest hides one file of a directory root, but not a listed single file or an emptied root
        self.assertEqual(self.check(tamper(self.tgz, self.d / "b.tgz", drop=["index/spec_v3.jsonl"])).returncode, 1)
        gone = [n for n in members(self.tgz) if n.startswith("index_mvp3/")]
        self.assertEqual(self.check(tamper(self.tgz, self.d / "c.tgz", drop=gone)).returncode, 1)

    def test_changed_content_fails(self):
        r = self.check(tamper(self.tgz, self.d / "bad.tgz", add={"deploy/app.py": b"APP = 2\n"}, fix_manifest=False))
        self.assertEqual(r.returncode, 1)
        self.assertIn("deploy/app.py", r.stderr)

    def test_wrong_tarball_sha_fails(self):
        side = self.out / (self.tgz.name + ".sha256")
        side.write_text("0" * 64 + "  x\n")
        self.assertEqual(self.check(self.tgz).returncode, 1)

    def test_unsafe_member_name_fails(self):
        self.assertEqual(self.check(tamper(self.tgz, self.d / "bad.tgz", add={"../evil": b"x"})).returncode, 1)


# ---- install_all.sh ------------------------------------------------------------------------------------------------

FAKE_PY = '''#!/usr/bin/env bash
# stub for the vLLM venv python: logs, and runs fetch_models.py with a fake downloader (no network)
echo "python $*" >> "$IA_LOG"
if [[ "${1:-}" == *fetch_models.py ]]; then
  exec python3 -B -c "
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(sys.argv[1]).parent)); import fetch_models as f
a = dict(zip(sys.argv[2::2], sys.argv[3::2]))
def dl(repo_id, revision, cache_dir):
    open('$IA_LOG', 'a').write('download ' + repo_id + '\\n')
    d = f.snapshot_dir(pathlib.Path(cache_dir), repo_id, revision); d.mkdir(parents=True, exist_ok=True); (d / 'w.safetensors').write_text('w')
for r in f.fetch(json.load(open(a['--config'])), pathlib.Path(a['--dest']), dl): print(*r)
" "$@"
fi
'''


class InstallAll(Base):
    def setUp(self):
        super().setUp()
        self.pack("--t48-config", str(self.write_conf()))
        self.opt = self.d / "opt"
        self.bin = self.d / "bin"
        self.log = self.d / "ia.log"
        self.log.touch()
        self.apt_state = self.d / "apt-installed"
        for name, body in {
            "nvidia-smi": 'echo "${FAKE_GPU_MIB:-49152}"\n',
            "dpkg": '[[ -e "$IA_APT_STATE" ]] && exit 0; exit 1\n',
            "apt-get": 'echo "apt-get $*" >> "$IA_LOG"; [[ "$*" == *install* ]] && touch "$IA_APT_STATE"; exit 0\n',
            "systemctl": 'if [[ "$1" == is-enabled ]]; then [[ "$2" == "${FAKE_DISABLED:-}" ]] && echo disabled || echo enabled; fi; exit 0\n',
        }.items():
            write(self.bin, name, "#!/usr/bin/env bash\n" + body, 0o755)
        self.venv = self.d / "llm-venv"
        write(self.venv, "bin/python", FAKE_PY, 0o755)
        self.hf = self.d / "hf"
        self.env = dict(os.environ, DEXRAG_IA_OPT=str(self.opt), PATH=f"{self.bin}:{os.environ['PATH']}", IA_LOG=str(self.log),
                        IA_APT_STATE=str(self.apt_state))

    def write_conf(self) -> Path:
        p = self.d / "t48.json"
        p.write_text(json.dumps({"llm_model": MODELS["answer"][0], "web_port": 8443, "vllm_args": {},
                                 "models": [{"role": r, "id": v[0], "revision": v[1], "path": "/x"} for r, v in MODELS.items()]}))
        return p

    def run_ia(self, *extra, tgz=None, env=None):
        args = ["bash", str(CT / "install_all.sh"), "--pack", str(tgz or self.tgz), "--host", "h", "--ip", "10.0.0.5",
                "--subnet", "10.0.0.0/24", "--llm-venv", str(self.venv), "--hf-from", str(self.hf), *extra]
        return subprocess.run(args, capture_output=True, text=True, env=env or self.env)

    def lines(self, prefix: str) -> list[str]:
        return [x for x in self.log.read_text().splitlines() if x.startswith(prefix)]

    def test_first_run_then_idempotent_second_run(self):
        r = self.run_ia()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        stage = self.opt / "packs" / self.commit[:12]
        self.assertEqual((stage / "deploy" / ".source_commit").read_text().strip(), self.commit)
        self.assertEqual(len(self.lines("apt-get install")), 1)
        self.assertEqual(sorted(x.split()[1] for x in self.lines("download")), sorted(v[0] for v in MODELS.values()))
        inst = self.lines("install.sh")
        self.assertEqual(len(inst), 1)
        for token in ("--backend t48", "--enable-at-boot", f"--src {stage}", "--llm-venv " + str(self.venv), "--hf-from " + str(self.hf),
                      "--host h", "--ip 10.0.0.5", "--subnet 10.0.0.0/24"):
            self.assertIn(token, inst[0])
        marker = (self.opt / "packs" / (self.commit[:12] + ".sha256")).stat().st_mtime_ns
        # second run: same exit code, nothing extracted / installed / downloaded again, install.sh runs again
        r2 = self.run_ia()
        self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
        self.assertIn("already extracted", r2.stdout)
        self.assertEqual(len(self.lines("apt-get install")), 1)
        self.assertEqual(len(self.lines("download")), 3)
        self.assertEqual(len(self.lines("install.sh")), 2)
        self.assertEqual((self.opt / "packs" / (self.commit[:12] + ".sha256")).stat().st_mtime_ns, marker)
        self.assertEqual(sorted(p.name for p in (self.opt / "packs").iterdir()), [self.commit[:12], self.commit[:12] + ".sha256"])

    def test_web_port_rewrites_the_config_install_sh_reads(self):
        self.assertEqual(self.run_ia("--web-port", "9443").returncode, 0)
        conf = re.search(r"--t48-config (\S+)", self.lines("install.sh")[0]).group(1)
        self.assertEqual(json.loads(Path(conf).read_text())["web_port"], 9443)

    def test_small_gpu_refused_before_anything_changes(self):
        r = self.run_ia(env=self.env | {"FAKE_GPU_MIB": "24576"})
        self.assertEqual(r.returncode, 1)
        self.assertIn("below 44 GiB", r.stderr)
        self.assertFalse((self.opt / "packs").exists())
        self.assertEqual(self.lines("install.sh"), [])

    def test_tampered_pack_refused(self):
        bad = tamper(self.tgz, self.d / "bad.tgz", add={"index/gpu-sealed/q.jsonl": b"x"})
        r = self.run_ia(tgz=bad)
        self.assertEqual(r.returncode, 1)
        self.assertFalse((self.opt / "packs").exists())
        self.assertEqual(self.lines("install.sh"), [])

    def test_unit_not_enabled_fails_the_install(self):
        r = self.run_ia(env=self.env | {"FAKE_DISABLED": "dexmart-rag-vllm.service"})
        self.assertEqual(r.returncode, 1)
        self.assertIn("not enabled: dexmart-rag-vllm.service", r.stderr)

    def test_no_venv_and_no_freeze_list_refused(self):
        r = subprocess.run(["bash", str(CT / "install_all.sh"), "--pack", str(self.tgz), "--host", "h", "--ip", "1.2.3.4", "--subnet",
                            "1.2.3.0/24", "--hf-from", str(self.hf)], capture_output=True, text=True, env=self.env)
        self.assertEqual(r.returncode, 1)
        self.assertIn("frozen package list", r.stderr)

    def test_missing_snapshot_after_download_is_an_error(self):
        write(self.venv, "bin/python", '#!/usr/bin/env bash\necho "python $*" >> "$IA_LOG"\n', 0o755)  # downloads nothing
        r = self.run_ia()
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(self.lines("install.sh"), [])

    def test_root_required_without_the_test_hook(self):
        if os.geteuid() == 0:
            self.skipTest("running as root")
        env = {k: v for k, v in self.env.items() if k != "DEXRAG_IA_OPT"}
        r = self.run_ia(env=env)
        self.assertEqual(r.returncode, 1)
        self.assertIn("run as root", r.stderr)

    def test_dry_run_changes_nothing(self):
        r = self.run_ia("--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(self.opt.exists())
        self.assertEqual(self.log.read_text(), "")


class FetchModels(unittest.TestCase):
    def test_present_snapshot_is_not_downloaded_again(self):
        sys.path.insert(0, str(CT))
        try:
            import fetch_models as f
        finally:
            sys.path.remove(str(CT))
        import tempfile
        H.TMP_BASE.mkdir(parents=True, exist_ok=True)
        d = Path(tempfile.mkdtemp(dir=H.TMP_BASE, prefix="s5-"))
        try:
            calls = []

            def dl(repo_id, revision, cache_dir):
                calls.append(repo_id)
                s = f.snapshot_dir(Path(cache_dir), repo_id, revision)
                s.mkdir(parents=True, exist_ok=True)
                (s / "w").write_text("w")
            conf = {"models": [{"role": "answer", "id": "o/a", "revision": "r1"}, {"role": "embedding", "id": "o/b", "revision": "r2"}]}
            self.assertEqual([x[1] for x in f.fetch(conf, d, dl)], ["downloaded", "downloaded"])
            self.assertEqual([x[1] for x in f.fetch(conf, d, dl)], ["present", "present"])
            self.assertEqual(calls, ["o/a", "o/b"])
            def broken(repo_id, revision, cache_dir):  # writes one file, then dies (network lost)
                s = f.snapshot_dir(Path(cache_dir), repo_id, revision)
                s.mkdir(parents=True, exist_ok=True)
                (s / "part").write_text("p")
                raise OSError("connection lost")
            conf2 = {"models": [{"role": "answer", "id": "o/d", "revision": "r4"}]}
            with self.assertRaises(OSError):
                f.fetch(conf2, d, broken)
            self.assertEqual([x[1] for x in f.fetch(conf2, d, dl)], ["downloaded"])  # no marker: asked again, not "present"
            self.assertEqual(calls[-1], "o/d")
            with self.assertRaises(SystemExit):  # a download that leaves nothing behind
                f.fetch({"models": [{"role": "x", "id": "o/c", "revision": "r3"}]}, d, lambda **k: None)
        finally:
            H.cleanup(d)


# ---- units and install.sh: services come back after a reboot ---------------------------------------------------------

def unit(path: Path) -> configparser.ConfigParser:
    cp = configparser.ConfigParser(strict=False, interpolation=None, delimiters=("=",))
    cp.optionxform = str
    cp.read_string(path.read_text())
    return cp


def values(cp, section, key) -> set[str]:
    return set(cp.get(section, key, fallback="").split())


class Units(unittest.TestCase):
    T48 = INSTALL_DIR / "t48"

    def test_every_unit_install_sh_enables_has_an_install_section(self):
        sh = (INSTALL_DIR / "install.sh").read_text()
        block = re.search(r"T48_UNITS=\((.*?)\)\n", sh, re.S).group(1)
        names = block.split() + ["dexmart-rag-uptime.service"]
        self.assertGreaterEqual(len(names), 9)
        for n in names:
            base = re.sub(r"@\w+\.service$", "@.service", n)
            f = self.T48 / base if (self.T48 / base).exists() else INSTALL_DIR / base
            self.assertTrue(f.exists(), n)
            cp = unit(f)
            self.assertTrue(cp.has_section("Install"), f"{n} cannot be enabled: no [Install]")
            want = "timers.target" if n.endswith(".timer") else "multi-user.target"
            self.assertIn(want, values(cp, "Install", "WantedBy"), n)

    def test_web_and_vllm_wait_for_the_network(self):
        for f in (INSTALL_DIR / "dexmart-rag-web.service", self.T48 / "dexmart-rag-vllm.service"):
            cp = unit(f)
            self.assertIn("network-online.target", values(cp, "Unit", "After"), f.name)
            self.assertIn("network-online.target", values(cp, "Unit", "Wants"), f.name)

    def test_t48_worker_starts_after_vllm_and_web(self):
        cp = unit(self.T48 / "dexmart-rag-worker@.service")
        for dep in ("dexmart-rag-vllm.service", "dexmart-rag-web.service"):
            self.assertIn(dep, values(cp, "Unit", "After"))
            self.assertIn(dep, values(cp, "Unit", "Wants"))
        self.assertIn("network-online.target", values(cp, "Unit", "After"))
        self.assertEqual(cp.get("Service", "Restart"), "on-failure")

    def test_web_and_vllm_restart_on_failure(self):
        for f in (INSTALL_DIR / "dexmart-rag-web.service", self.T48 / "dexmart-rag-vllm.service"):
            self.assertEqual(unit(f).get("Service", "Restart"), "on-failure", f.name)

    def test_timers_that_must_catch_up_after_a_stopped_host_are_persistent(self):
        for n in ("backup", "daily", "docgap-rd", "docgap-export"):
            cp = unit(INSTALL_DIR / f"dexmart-rag-{n}.timer")
            self.assertEqual(cp.get("Timer", "Persistent"), "true", n)
            self.assertIn("timers.target", values(cp, "Install", "WantedBy"))

    def test_uptime_unit_wanted_by_multi_user(self):
        cp = unit(INSTALL_DIR / "dexmart-rag-uptime.service")
        self.assertIn("multi-user.target", values(cp, "Install", "WantedBy"))

    def test_nft_unit_loads_only_its_own_table_before_the_network(self):
        cp = unit(INSTALL_DIR / "dexmart-rag-nft.service")
        self.assertIn("network-pre.target", values(cp, "Unit", "Before"))
        self.assertIn("multi-user.target", values(cp, "Install", "WantedBy"))
        text = (INSTALL_DIR / "dexmart-rag-nft.service").read_text()
        self.assertNotIn("flush", text.replace("`flush ruleset`", ""))
        self.assertNotIn("enable nftables.service", (INSTALL_DIR / "install.sh").read_text())

    def test_install_sh_syntax_and_flag(self):
        sh = INSTALL_DIR / "install.sh"
        self.assertEqual(subprocess.run(["bash", "-n", str(sh)]).returncode, 0)
        for f in ("install_all.sh", "pack.sh"):
            self.assertEqual(subprocess.run(["bash", "-n", str(CT / f)]).returncode, 0)
        self.assertIn("--enable-at-boot) BOOT=1", sh.read_text())

    def test_install_sh_dry_run_accepts_the_flag_and_says_so(self):
        import tempfile
        H.TMP_BASE.mkdir(parents=True, exist_ok=True)
        d = Path(tempfile.mkdtemp(dir=H.TMP_BASE, prefix="s5-"))
        try:
            conf = d / "c.json"
            conf.write_text('{"web_port": 9443}')
            (d / "venv" / "bin").mkdir(parents=True)
            py = d / "venv" / "bin" / "python"
            py.write_text("#!/bin/sh\n")
            py.chmod(0o755)
            (d / "hf").mkdir()
            base = ["bash", str(INSTALL_DIR / "install.sh"), "--backend", "t48", "--t48-config", str(conf), "--llm-venv", str(d / "venv"),
                    "--hf-from", str(d / "hf"), "--host", "h", "--ip", "1.1.1.1", "--subnet", "1.1.1.0/24", "--dry-run"]
            for flag, word in (([], "not enabled at boot"), (["--enable-at-boot"], "enabled at boot (--enable-at-boot)")):
                r = subprocess.run(base + flag, capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn(word, r.stdout)
        finally:
            H.cleanup(d)


if __name__ == "__main__":
    unittest.main()
