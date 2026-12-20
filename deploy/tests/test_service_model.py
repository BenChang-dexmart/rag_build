"""The service model (deploy/config.py SERVICE_MODEL) and what `vllm serve` gets from it: the installed service's env file
and gpu_demo.sh here, gpu_flow1.sh --e2e / --g5 in eval/flow1/test_job.py. CPU only; nothing is started."""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from deploy import config, release
from deploy.config import REPO

sys.path.insert(0, str(REPO / "eval" / "run2"))

import gpu_prod1  # noqa: E402
import llm1_host  # noqa: E402
import s5  # noqa: E402

TOTAL = 45456 / 1024  # GiB, torch on the L40S
FP8_REV, INT4_REV = "c3a462cc3d38cf351f3b26cbd763469eeb74ef81", "23af0959d2c3a48290e57392f450dfcdce98246f"
# fp8: exactly what cc84c7d wrote and started
ARGS = {"qwen3.8-27b-fp8": ("Qwen/Qwen3.8-27B-FP8", f"--revision {FP8_REV} --tokenizer-revision {FP8_REV} --seed 0 --generation-config vllm "
                            "--max-model-len 24576 --max-num-seqs 8 --gpu-memory-utilization 0.7406 --language-model-only"),
        "qwen3.8-27b-int4": ("RedHatAI/Qwen3.8-27B-INT4", f"--revision {INT4_REV} --tokenizer-revision {INT4_REV} --seed 0 "
                             "--generation-config vllm --max-model-len 24576 --max-num-seqs 8 --gpu-memory-utilization 0.6252 "
                             "--language-model-only --kv-cache-dtype bfloat16")}
LINE = 'SERVICE_MODEL = "qwen3.8-27b-int4"\n'


class PreflightHost:
    """The GPU host as preflight sees it: facts without a problem, tier_util run for real on the card's size."""

    def facts(self, *a):
        return {"need_models": 0, "need_venv": 0, "free_var_lib": 2 ** 40, "free_opt": 2 ** 40, "same_fs": True, "nft": True,
                "devices_missing": [], "home_paths": [], "devices_present_not_allowed": []}

    def run(self, cmd, **kw):
        code = cmd[-1].replace("llm1_host.device_gb()['total']", str(TOTAL))
        return subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True, check=True)


class TestServiceModel(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)

    def test_the_service_runs_int4_and_the_rollback_is_one_line(self):
        self.assertEqual(config.SERVICE_MODEL, "qwen3.8-27b-int4")
        text = (REPO / "deploy" / "config.py").read_text()
        self.assertEqual(text.count(LINE), 1)
        (self.d / "rolled_back.py").write_text(text.replace(LINE, 'SERVICE_MODEL = "qwen3.8-27b-fp8"\n'))
        r = subprocess.run([sys.executable, "-B", "-c", "import rolled_back as c; print(c.SERVICE_TIER_GB)"], cwd=self.d,
                           capture_output=True, text=True, check=True)
        self.assertEqual((config.SERVICE_TIER_GB, r.stdout.strip()), (40, "45.5"))

    def test_the_kv_cache_type_is_written_once(self):
        held = [p for p in subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "*.py", "*.sh", "*.service"], cwd=REPO, capture_output=True,
                                          text=True, check=True).stdout.splitlines()
                if "test_" not in p and (REPO / p).is_file() and re.search(r"kv.cache.dtype[\"', :]+\w", (REPO / p).read_text("utf-8", "replace"))]
        # eval/replay/reader.py keeps the candidates as they were replayed (2026-12-20)
        self.assertEqual(sorted(set(held) - {"eval/replay/reader.py"}), ["llm1_host.py"])
        from eval.replay import reader
        v1, m = reader.VALUE["v1"], llm1_host.MODELS["qwen3.8-27b-int4"]
        self.assertEqual((m["repo"], m["revision"]), (v1.repo, v1.revision))
        self.assertEqual(config.serve_flags(m["engine"]), {"--language-model-only": "", v1.extra[0]: v1.extra[1]})

    def test_models_stays_literal_for_the_cloud_trial_pack(self):
        node = next(n for n in ast.parse((REPO / "llm1_host.py").read_text()).body
                    if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "MODELS")
        self.assertEqual(ast.literal_eval(node.value), llm1_host.MODELS)

    def env_file(self, session_cls, name: str) -> str:
        """The vLLM unit's env file: preflight's t48 config through install.sh's own line."""
        d = self.d / name / session_cls.__module__
        hub, src = d / "hub", d / "src"
        for repo, rev in release.engine_models(name).values():
            (hub / ("models--" + repo.replace("/", "--")) / "snapshots" / rev).mkdir(parents=True)
        for f in ("index_mvp3/chunks.jsonl", *gpu_prod1.INDEX_FILES):
            for root in (src, d / "index_from"):
                (root / f).parent.mkdir(parents=True, exist_ok=True)
                (root / f).write_text("{}\n")
        q = d / "q.jsonl"
        q.write_text('{"id": "a", "question": "q"}\n')
        G = s5.G if session_cls is s5.S5 else gpu_prod1
        if session_cls is s5.S5:
            s = s5.S5(d / "work", PreflightHost(), time.time() + 60, src, hub, self.d)
        else:
            s = gpu_prod1.Session(d / "work", PreflightHost(), time.time() + 60, q, q, d / "index_from", hub, self.d, src)
        with mock.patch.object(G, "MODEL_NAME", name), mock.patch.object(G, "TIER_GB", config.TIER_GB[name]), \
                mock.patch.object(G, "CHUNKS_SHA", G.sha256_file(src / "index_mvp3" / "chunks.jsonl")):
            s.p_preflight()
        line = next(x for x in (REPO / "deploy" / "install" / "install.sh").read_text().splitlines() if '"VLLM_ARGS="' in x)
        out = d / "vllm.env"
        line = line.replace("/etc/dexmart-rag-vllm.env", '"$OUT"')
        subprocess.run(["bash", "-euc", line], env=os.environ | {"T48_CONFIG": str(s.conf_path), "OUT": str(out)}, check=True)
        return out.read_text()

    def test_the_service_env_file(self):
        for name, (repo, args) in ARGS.items():
            for cls in (s5.S5, gpu_prod1.Session):
                with self.subTest(name=name, cls=cls.__module__):
                    self.assertEqual(self.env_file(cls, name), f"VLLM_MODEL={repo}\nVLLM_ARGS={args}\n")

    def test_gpu_demo(self):
        (self.d / ".venv-llm" / "bin").mkdir(parents=True)
        (self.d / "demo").mkdir()
        (self.d / "deploy").mkdir()
        (self.d / "deploy" / "__init__.py").touch()
        (self.d / "demo" / "server.py").write_text("")
        (self.d / "torch.py").write_text("class cuda:\n    mem_get_info = staticmethod(lambda: (45456 * 2**20, 45456 * 2**20))\n")
        (self.d / "llm1_host.py").symlink_to(REPO / "llm1_host.py")
        for name, body in (("vllm", 'printf "%s\\n" "$@" > argv.tmp; mv argv.tmp argv; exec sleep 60'),
                           ("python", f'case "$*" in *urlopen*) test -s argv; exit;; esac\nPYTHONPATH={self.d} exec {sys.executable} -B "$@"')):
            p = self.d / ".venv-llm" / "bin" / name
            p.write_text(f"#!/bin/bash\n{body}\n")
            p.chmod(0o755)
        text = (REPO / "deploy" / "config.py").read_text()
        for service, argv in (("qwen3.8-27b-int4", []), ("qwen3.8-27b-fp8", []), ("qwen3.8-27b-int4", ["qwen3.8-27b-fp8"])):
            with self.subTest(service=service, argv=argv):
                (self.d / "deploy" / "config.py").write_text(text.replace(LINE, f'SERVICE_MODEL = "{service}"\n'))
                (self.d / "argv").unlink(missing_ok=True)
                r = subprocess.run(["bash", str(REPO / "gpu_demo.sh"), *argv], cwd=self.d, capture_output=True, text=True, timeout=60)
                self.assertEqual(r.returncode, 0, r.stderr)
                repo, args = ARGS[argv[0] if argv else service]
                args = args.replace("--max-model-len", "--port 8000 --max-model-len")
                self.assertEqual((self.d / "argv").read_text().splitlines(), ["serve", repo, *args.split(" ")])


if __name__ == "__main__":
    unittest.main()
