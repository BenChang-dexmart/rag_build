"""Single-card replay session. Run from the unpacked reader1 root."""
import importlib.metadata
import json
import math
import os
from pathlib import Path
import shlex
import signal
import subprocess as sp
import sys
import time
import urllib.request
from typing import NamedTuple

import llm1_host as h

INT4 = h.MODELS["qwen3.6-27b-int4"]
FP8 = "Qwen/Qwen3.8-27B-FP8"
E1_REVISION = "c3a462cc3d38cf351f3b26cbd763469eeb74ef81"
BIN = "/home/ubuntu/rag/.venv-llm/bin/"
URL = "http://127.0.0.1:8000"
GATE = Path("/home/ubuntu/gate4")
SETS = ("g3", "dev")
G3_OUT = "/data/gate4-sealed/run/reader/v1-int4/"  # where gpu_value.sh --g3 fetches the replies and logs
# --controller (docs/briefs/2026-12-21/fix-round.md, 甲): eval/fixround/controller.py instead of the reader replay; its rows
# hold text of G5 questions
CONTROLLER_OUT = "/data/gate5-sealed/run/fix/controller/"
# --value (docs/briefs/2026-12-19/model-value-spec.md): dev only; v2 runs on a vLLM of its own, never on .venv-llm
V2_BIN = "/home/ubuntu/value/.venv-v2/bin/"
V2_VLLM = "0.35.0"


class Candidate(NamedTuple):
    repo: str
    revision: str
    bin: str
    language_model_only: bool
    free_gib: int  # free on / before anything is downloaded: the weights, and for v2 also v1's weights and the new venv
    extra: tuple[str, ...] = ()  # more vllm serve arguments


VALUE = {"v1": Candidate("RedHatAI/Qwen3.8-27B-INT4", "23af0959d2c3a48290e57392f450dfcdce98246f", BIN, True, 25,
                         # its config asks for an 8-bit KV cache, which rules out FlashAttention; the host has no nvcc for FlashInfer
                         ("--kv-cache-dtype", "bfloat16")),
         "v2": Candidate("openbmb/MiniCPM5-15B-A2.5B-GPTQ", "5f1cb9bfee0a7fbb373f0afd1d17ab69c507ce42", V2_BIN, False, 45)}


class Budget(NamedTuple):
    model_len: int
    fact: int
    s1: int


BUDGETS = {"off": Budget(24576, 2000, 4000), "on": Budget(32768, 16000, 16000)}


def serve(repo, revision, think, *, bin=BIN, lmo=False, extra=()):
    command = [bin+"vllm", "serve", repo, "--revision", revision, "--tokenizer-revision", revision,
               "--seed", "0", "--generation-config", "vllm", "--port", "8000", "--host", "127.0.0.1",
               "--max-model-len", str(BUDGETS[think].model_len), "--max-num-seqs", "16", "--gpu-memory-utilization", "0.92"]
    if lmo or bin == BIN and (repo == FP8 or INT4["engine"]["language_model_only"]):
        command.append("--language-model-only")
    return command + list(extra)


def replay_command(dataset, out, repo, think, deadline, *, group=None):
    if dataset == "controller":
        return [BIN+"python", "-m", "eval.fixround.controller", "run", "--input", "controller_input.jsonl", "--base-url", URL,
                "--model", repo, "--deadline", str(deadline), "--out", str(out)]
    inputs = ([str(GATE/"out/g3_facts/matrix.jsonl"), "--questions", str(GATE/"sealed/facts.jsonl")]
              if dataset == "g3" else sorted(map(str, Path.cwd().glob("*/matrix.jsonl"))))
    prefix = ["env", "DEXRAG_EVCTX=1"] if group in ("e1", *VALUE) else []
    return prefix + [BIN+"python", "-m", "eval.replay.replay", "--matrix", *(inputs or ["*/matrix.jsonl"]),
            "--index-root", ".", "--base-url", URL+"/v1", "--model", repo, "--think", think,
            "--fact-max-tokens", str(BUDGETS[think].fact), "--s1-max-tokens", str(BUDGETS[think].s1),
            "--concurrency", "16", "--deadline", str(deadline), "--out", str(out)]


def download(e1=False):
    os.environ.pop("HF_HUB_OFFLINE", None)
    import importlib.util
    if importlib.util.find_spec("hf_transfer"):
        os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "1"
    from huggingface_hub import HfApi, snapshot_download
    revision = E1_REVISION if e1 else HfApi().model_info(FP8).sha
    snapshot_download(FP8, revision=revision)
    Path("dev/fp8.sha").write_text(revision)


def serving(c):
    return dict(bin=c.bin, lmo=c.language_model_only, extra=c.extra)


def prepare(group):
    """Download a --value candidate at its pinned revision; v2 first gets its venv."""
    c = VALUE[group]
    if c.bin != BIN:
        venv = str(Path(c.bin).parent)
        uv = str(Path.home()/".local/bin/uv")
        sp.run([uv, "venv", "--python", BIN+"python", venv], check=True)
        sp.run([uv, "pip", "install", "--python", c.bin+"python", "--torch-backend", "auto", f"vllm=={V2_VLLM}"], check=True)
        sp.run([c.bin+"python", "-c", f"import vllm; assert vllm.__version__ == '{V2_VLLM}', vllm.__version__"], check=True)
    os.environ.pop("HF_HUB_OFFLINE", None)
    from huggingface_hub import snapshot_download
    snapshot_download(c.repo, revision=c.revision)


def weight_hashes(repo, revision):
    """HF cache symlinks name LFS blobs by their SHA-256."""
    try:
        from huggingface_hub.constants import HF_HUB_CACHE
    except ImportError:
        return {}
    root = Path(HF_HUB_CACHE)/("models--"+repo.replace("/", "--"))/"snapshots"/revision
    return {str(p.relative_to(root)): p.resolve().name for p in root.rglob("*.safetensors")
            if p.is_symlink() and len(p.resolve().name) == 64}


def smoke(repo, think):
    from eval.run3 import probe
    from eval.replay.replay import complete
    os.environ["DEXRAG_ROWNUM"] = "1"
    payload, schema = probe.request(repo)
    payload.pop("chat_template_kwargs")
    payload["max_tokens"] = BUDGETS[think].fact
    extra = {"chat_template_kwargs": {"enable_thinking": think == "on"}}
    raw = complete(URL+"/v1", extra_body=extra, **payload)
    if not probe.valid(json.loads(raw), schema):
        raise ValueError("invalid anyOf completion")


def stop(proc):
    if proc is None:
        return
    try:
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(timeout=5)
        except sp.TimeoutExpired:
            pass
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    proc.wait()


def metrics(times, seconds, csv):
    times.sort()
    def percentile(p):
        return times[math.ceil(len(times)*p)-1] if times else None
    samples = [line.split(",")[-1].strip() for line in csv.read_text().splitlines()]
    return dict(completed=len(times), elapsed_s=seconds, per_min=60*len(times)/seconds if seconds else 0,
                p50_wall_s=percentile(.5), p95_wall_s=percentile(.95),
                peak_mib=max((int(x) for x in samples if x.isdigit()), default=None))


def group_summary(batches):
    counts = {key: sum(batch.get(key, 0) for batch in batches)
              for key in ("total", "truncated", "parse_error", "errors", "not_run", "missing")}
    if counts["truncated"] * 100 > counts["total"] * 2:
        counts["warning"] = "truncated > 2%"
    return counts


def run_group(group, repo, revision, think, deadline, skip, *, sets=SETS, private_root="g3"):
    candidate = VALUE.get(group)
    command = serve(repo, revision, think, **(serving(candidate) if candidate else {}))
    out = Path("dev")/group
    private = Path(private_root)/group
    for folder in (out, private):
        folder.mkdir()
    csv = out/"gpumem.csv"
    csv.touch()
    record = dict(repo=repo, revision=revision, sha=revision, think=think, engine=Path("commit").read_text().strip(),
                  vllm=importlib.metadata.version("vllm"), serve=None, attempts=[], status=skip or "not_run")
    if candidate and candidate.bin == V2_BIN:
        record["vllm"] = None if skip else V2_VLLM  # prepare() checked the installed version
    if group == "e1" or candidate:
        record.update(evctx=1, index={name: digest for digest, name in
                                     (line.split() for line in Path("index.sha256").read_text().splitlines())})
    sampler = server = None
    seconds, times = 0, []
    try:
        if skip or time.time() >= deadline:
            return
        with csv.open("w") as f:
            sampler = sp.Popen(["nvidia-smi", "--query-gpu=timestamp,memory.used", "--format=csv,noheader,nounits",
                                "-l", "5"], stdout=f, start_new_session=True)
        budget = BUDGETS[think]
        attempt = dict(max_model_len=budget.model_len, fact_max_tokens=budget.fact, s1_max_tokens=budget.s1)
        record["attempts"].append(attempt)
        with (private/"vllm.log").open("a") as log:
            record["serve"] = command
            server = sp.Popen(command, stdout=log, stderr=sp.STDOUT, start_new_session=True)
        ready_by = min(deadline, time.time()+900)
        while time.time() < ready_by and server.poll() is None:
            try:
                with urllib.request.urlopen(URL+"/v1/models", timeout=5) as response:
                    if repo in [m["id"] for m in json.load(response)["data"]]:
                        break
            except OSError:
                pass
            time.sleep(3)
        else:
            raise RuntimeError("vLLM unavailable")
        probe = sp.run([sys.executable, "-m", "eval.replay.reader", "smoke", repo, think],
                       timeout=max(1, min(300, deadline-time.time())))
        if probe.returncode:
            raise RuntimeError("anyOf smoke failed")
        record["status"] = "ok"
        for dataset in sets:
            target = Path(dataset)/group/"replay"
            start = time.time()
            result = sp.run(replay_command(dataset, target, repo, think, deadline, group=group))
            seconds += time.time()-start
            summary = json.loads((target/"summary.json").read_text())["ALL"]
            attempt[dataset] = summary
            if result.returncode or summary["missing"]:
                record["status"] = "issues"
            if summary.get("not_run"):
                record["status"] = "deadline"
            times.extend(json.loads(line)["wall_s"] for line in (target/"matrix.jsonl").read_text().splitlines())
    except Exception as exc:
        record["status"] = "failed"
        record["reason"] = str(exc)
    finally:
        stop(server)
        stop(sampler)
        batches = []
        for dataset in sets:
            target = Path(dataset)/group/"replay"
            if not (target/"summary.json").exists():
                if target.exists():
                    target.rename(target.with_name("partial"))
                sp.run(replay_command(dataset, target, repo, think, 1, group=group), check=True)
            batches.append(json.loads((target/"summary.json").read_text())["ALL"])
        record.update(group_summary(batches))
        record.update(metrics(times, seconds, csv))
        record["file_sha256"] = weight_hashes(repo, revision) if revision else {}
        (out/"provenance.json").write_text(json.dumps(record, indent=2)+"\n")


def session(dry, deadline, *, e1=False):
    groups = {}
    pending = skip = None
    revision = E1_REVISION if e1 else "<HF-commit>"
    try:
        if not dry:
            free = int(sp.check_output(["df", "-B1", "--output=avail", "/"]).split()[-1])
            if free < 40*1024**3:
                skip = f"free bytes {free} below 40 GiB"
            else:
                cmd = [sys.executable, "-m", "eval.replay.reader", "download"]
                pending = sp.Popen(cmd + (["--e1"] if e1 else []), start_new_session=True)
        for i in ((2,) if e1 else range(4)):
            group = "e1" if e1 else f"a{i}"
            repo = INT4["repo"] if i < 2 else FP8
            think = "on" if i % 2 else "off"
            if i == 2 and pending:
                try:
                    if pending.wait(timeout=max(0, deadline-time.time())):
                        skip = "HF download failed"
                    else:
                        revision = Path("dev/fp8.sha").read_text().strip()
                except sp.TimeoutExpired:
                    skip = "download deadline"
            rev = INT4["revision"] if i < 2 else revision
            if dry:
                print(group, shlex.join(serve(repo, rev, think)), "then anyOf smoke")
                for dataset in SETS:
                    print(shlex.join(replay_command(dataset, Path(dataset)/group/"replay", repo, think, deadline, group=group)))
            else:
                run_group(group, repo, None if rev == "<HF-commit>" else rev, think, deadline, skip if i >= 2 else None)
                record = json.loads((Path("dev")/group/"provenance.json").read_text())
                groups[group] = {key: value for key, value in record.items() if key not in ("attempts", "file_sha256")}
                Path("dev/summary.json").write_text(json.dumps(groups, indent=2)+"\n")
    finally:
        if pending and pending.poll() is None:
            stop(pending)


def value_session(dry, deadline, only=None, *, g3=False, controller=False):
    """v1, then v2 (or only the named one), on the dev rows, or on the sealed g3 set with its logs beside the replies, or
    the two controller prompts on the stored fact replies (controller), logs beside them too. Each candidate is prepared on its own: what fails skips that group only."""
    groups, pending = {}, {}
    candidates = {only: VALUE[only]} if only else VALUE
    dataset, private_root = ("g3", "g3") if g3 else ("controller", "controller") if controller else ("dev", "logs")
    if dry:
        for group, c in candidates.items():
            print(group, "prepare:", f"new venv {Path(c.bin).parent} with vllm=={V2_VLLM}," if c.bin != BIN else "",
                  f"snapshot {c.repo}@{c.revision}; needs {c.free_gib} GiB free")
            print(group, shlex.join(serve(c.repo, c.revision, "off", **serving(c))), "then anyOf smoke")
            print(shlex.join(replay_command(dataset, Path(dataset)/group/"replay", c.repo, "off", deadline, group=group)))
        return
    if g3:
        for name in ("out/g3_facts/matrix.jsonl", "sealed/facts.jsonl"):
            if not (GATE/name).is_file():
                sys.exit(f"missing on the host: {GATE/name}")
    free = int(sp.check_output(["df", "-B1", "--output=avail", "/"]).split()[-1])
    try:
        for group, c in candidates.items():
            if free >= c.free_gib*1024**3:
                with Path(f"{private_root}/prepare_{group}.log").open("w") as log:
                    pending[group] = sp.Popen([sys.executable, "-m", "eval.replay.reader", "prepare", group],
                                              stdout=log, stderr=sp.STDOUT, start_new_session=True)
        for group, c in candidates.items():
            skip = None
            if group not in pending:
                skip = f"free bytes {free} below {c.free_gib} GiB"
            else:
                try:
                    if pending[group].wait(timeout=max(0, min(1500, deadline-time.time()))):
                        skip = f"install or download failed ({private_root}/prepare)"
                except sp.TimeoutExpired:
                    skip = "install or download timed out"
            run_group(group, c.repo, c.revision, "off", deadline, skip, sets=(dataset,), private_root=private_root)
            record = json.loads((Path("dev")/group/"provenance.json").read_text())
            groups[group] = {key: value for key, value in record.items() if key not in ("attempts", "file_sha256")}
            Path("dev/summary.json").write_text(json.dumps(groups, indent=2)+"\n")
    finally:
        for process in pending.values():
            if process.poll() is None:
                stop(process)


if __name__ == "__main__":
    mode = sys.argv[1]
    e1 = "--e1" in sys.argv[2:]
    if mode == "download":
        download(e1)
    elif mode == "smoke":
        smoke(*sys.argv[2:])
    elif mode == "prepare":
        prepare(sys.argv[2])
    elif mode == "g3-out":
        print(G3_OUT)
    elif mode == "controller-out":
        print(CONTROLLER_OUT)
    elif "--value" in sys.argv[1:]:
        only = sys.argv[sys.argv.index("--value")+1:]
        g3, controller = only[1:] == ["--g3"], only[1:] == ["--controller"]
        if g3 or controller:
            only.pop()
        if len(only) > 1 or only and only[0] not in VALUE:
            sys.exit(f"--value takes at most one of {', '.join(VALUE)}")
        if g3 and only != ["v1"]:
            sys.exit("--g3 takes v1 only")
        if controller and only != ["v1"]:
            sys.exit("--controller takes v1 only")
        value_session(mode == "--dry-run", "<epoch>" if mode == "--dry-run" else int(mode), *only, g3=g3, controller=controller)
    elif mode == "--dry-run":
        session(True, "<epoch>", e1=e1)
    else:
        session(False, int(mode), e1=e1)
