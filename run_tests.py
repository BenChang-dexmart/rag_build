"""Run every test file of this checkout, one process per file, and compare the result with a baseline.

  /data/Dexmart/rag/.venv/bin/python run_tests.py --setup <source dir>...     copy the listed git-ignored inputs (once)
  /data/Dexmart/rag/.venv/bin/python run_tests.py --compare docs/testing/baseline.json

See docs/testing/README.md."""
import argparse
import fcntl
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAIN = Path("/data/Dexmart/rag")
PY = str(MAIN / ".venv/bin/python")
PY_DEPLOY = str(MAIN / "deploy/.venv/bin/python")  # has fastapi
DEPLOY_FILES = ("deploy/tests/", "eval/run2/test_s5.py", "eval/sys1/")  # path prefixes that need PY_DEPLOY
# Files that test the path on the old index (index/chunks.jsonl) run with DEXRAG_MVP unset; all others get 3.
OLD_INDEX = ("deploy/tests/test_answer.py", "deploy/tests/test_app.py", "deploy/tests/test_e2e.py",
             "deploy/tests/test_ops.py", "deploy/tests/test_t48.py", "deploy/tests/test_tiers.py",
             "deploy/tests/test_trial_ops.py", "test_answer_check.py", "test_llm1.py", "test_llm1_host.py",
             "test_lookup.py", "test_package.py", "test_package2.py")
# Files whose processes reach 450 MB or more (measured; peak_mb in the result): one at a time. The others stay under 420 MB.
HEAVY = ("deploy/tests/test_app.py", "deploy/tests/test_e2e.py", "deploy/tests/test_ops.py", "deploy/tests/test_pins.py",
         "deploy/tests/test_t48.py", "deploy/tests/test_tiers.py", "deploy/tests/test_trial_ops.py")
# Files that load a model: embed.py refuses to load one with less than 2.5 GB available, which looks like a broken service.
MODEL_FILES, MODEL_FREE_GB = ("deploy/tests/test_e2e.py", "deploy/tests/test_ops.py", "deploy/tests/test_tiers.py"), 3.0
# Tests that pass and fail on the same commit (README): --compare shows them apart and never counts them.
UNSTABLE = ("test_fact2_gpu.py::HostHelpers::test_script_deadline_stops_live_and_keeps_official_batch",
            "deploy/tests/test_prod1_job.py::TestWorkerDrain::test_9_stop_lets_the_running_job_finish_before_the_queue_drains")
INDEX_SHA = {"index_mvp3/chunks.jsonl": "3c1f3c6e4ac60f7f1a4a8f2011ec8482763f2ed084fdbe64dcd351f685eac6a7",
             "index/lookup_v3.jsonl": "30bfa88fed918a3b72187081ce2afccb1f0d33f67f83d3478f38ec9839652c75"}
# Git-ignored inputs of the tests. --setup copies each from the first source directory that has it.
SETUP = ["index_mvp3/blocks.jsonl", "index_mvp3/chunks.jsonl", "index_mvp3/report.json", "index_mvp3/cleaned",
         "index/cases.jsonl", "index/graph1.jsonl", "index/graph_r.jsonl", "index/graph_r2.jsonl",
         "index/graph_r2_export", "index/graph_r2_report.json", "index/graph_r_export", "index/graph_r_report.json",
         "index/lookup_v3.jsonl", "index/spec_v3.dropped.jsonl", "index/spec_v3.jsonl",
         # the old index
         "index/blocks.jsonl", "index/chunks.jsonl", "index/cleaned", "index/report.json", "index/lookup.jsonl",
         "index/lookup.meta.json", "index/embeddings/granite", "index/rerank/gte-rr/meta.json", "index/rerank/gte-rr/scores.jsonl",
         "index/rerank/gte-rr/ov/ir_sha256.json",
         # stored host runs
         "gpu_job/mvp4_out/qwen3.6-27b.jsonl", "gpu_job/mvp4_out_run12", "gpu_job/mvp4_requests_run12.jsonl", "gpu_job/fact2_recheck", "gpu_job/out/s2.json",
         *(f"gpu_job/reason1_out/night_2026-11-06{night}/{qs}_{name}.jsonl" for qs in ("ai_dev", "dev_g3", "dev_g4")
           for night, run in (("", "g2g"), ("c", "g2i")) for name in (f"off_qwen3.6-27b-int4_{run}", f"{run}.verdict")),
         # test_verify_v3.py compares these older spec sheets; they are no source of facts
         *(f"tech file/{n}.pdf" for n in ("BVP-SpecSheet_SS-01-S0595", "DEV-SpecSheet_SS-01-S0571", "EV-UserManual_UM-01-S0271"))]


def sha(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout.rstrip("\n")


# ---- setup

def setup(sources: list[Path]) -> int:
    bad = 0
    for rel in SETUP:
        src = next((s / rel for s in sources if (s / rel).exists()), None)
        if src is None:
            print(f"MISSING  {rel}: in none of the sources")
            bad = 1
            continue
        size = 0
        for f in sorted(p for p in src.rglob("*") if p.is_file()) if src.is_dir() else [src]:
            dst = ROOT / rel / f.relative_to(src) if src.is_dir() else ROOT / rel
            size += f.stat().st_size
            if dst.exists():
                if sha(dst) != sha(f):
                    print(f"DIFFERS  {dst} is not {f}; left as it is")
                    bad = 1
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, dst)
        print(f"{size / 1e6:8.1f} MB  {rel}  <- {src}")
    return bad


# ---- child: one test file, one JSON line per event

def child(test_file: str, out: str) -> int:
    sys.path.append("/usr/lib/python3/dist-packages")  # pytest is a system package; last, so the venv's own packages win
    import pytest
    log = open(out, "a", encoding="utf-8")

    def emit(**kw) -> None:
        log.write(json.dumps(kw, ensure_ascii=False) + "\n")
        log.flush()

    def guard(event, args) -> None:
        """A test in this process may not open a sealed file nor write into the main directory."""
        if event != "open" or not isinstance(args[0], (str, os.PathLike)):
            return
        path = os.path.abspath(os.fspath(args[0]))
        if isinstance(path, str) and re.match(r"/data/[^/]*-sealed/", path):
            raise PermissionError(f"run_tests: sealed path {path}")
        if isinstance(path, str) and ROOT != MAIN and path.startswith(f"{MAIN}/") and (args[2] or 0) & (os.O_WRONLY | os.O_RDWR):
            raise PermissionError(f"run_tests: write to the main directory {path}")

    def first_line(rep) -> str:
        crash = getattr(rep.longrepr, "reprcrash", None)
        if crash:
            return crash.message.split("\n")[0][:300]
        lines = [x for x in str(rep.longrepr).splitlines() if x.strip()]
        marked = [x[1:].strip() for x in lines if x.startswith("E ")]
        return (marked or lines or [""])[-1 if not marked else 0][:300]

    class Plugin:
        def pytest_collectreport(self, report):
            if report.failed:
                emit(id=f"{report.nodeid or test_file} (collect)", status="error", error=first_line(report))
            elif report.skipped:
                emit(id=f"{report.nodeid or test_file} (collect)", status="skipped", error=first_line(report))

        def pytest_runtest_logstart(self, nodeid):
            emit(start=nodeid)

        def pytest_runtest_logreport(self, report):
            context = getattr(report, "context", None)
            if context is not None:  # a subtest: only failures are kept
                if report.failed:
                    args = ", ".join(f"{k}={v!r}" for k, v in context.kwargs.items())
                    emit(id=f"{report.nodeid} SUBTEST({' '.join(filter(None, (context.msg, args)))})", parent=report.nodeid,
                         status="failed", error=first_line(report))
            elif report.failed:
                emit(id=report.nodeid, status="failed" if report.when == "call" else "error", error=first_line(report))
            elif report.skipped:
                emit(id=report.nodeid, status="skipped", error=str(report.longrepr[2] if isinstance(report.longrepr, tuple) else "xfail"))
            elif report.when == "call":
                emit(id=report.nodeid, status="passed")

    sys.addaudithook(guard)
    code = pytest.main([test_file, "-q", "--tb=short", "-p", "no:cacheprovider", "-c", "/dev/null", f"--rootdir={ROOT}",
                        f"--basetemp={os.environ['TMPDIR']}/pt"], plugins=[Plugin()])
    import resource
    peak = max(resource.getrusage(w).ru_maxrss for w in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)) // 1024
    emit(exit=int(code), peak_mb=peak, torch="torch" in sys.modules)
    return int(code)


# ---- parent

def scratch_base() -> Path:
    base = Path(os.environ.get("DEXRAG_TEST_TMP", "/var/tmp")).resolve()
    for p in (base, *base.parents):
        if (p / ".git").exists():
            sys.exit(f"{base}: {p}/.git exists; the service refuses a state directory inside a git tree. Set DEXRAG_TEST_TMP elsewhere.")
    return base


def test_env(test_file: str, tmp: str) -> dict:
    """Nothing of the caller's shell but the account; ROS, DEXRAG_*, AWS and proxy settings stay out."""
    env = {k: os.environ[k] for k in ("HOME", "USER", "LOGNAME", "SHELL") if k in os.environ}
    keep = [p for p in os.environ.get("PATH", "").split(":") if "/.claude/rm-guard/" in p]  # Claude's rm guard stays first
    if test_file not in OLD_INDEX:
        env["DEXRAG_MVP"] = "3"
    return env | {"PATH": ":".join([*keep, "/usr/local/bin", "/usr/bin", "/bin"]), "LANG": "C.UTF-8", "TMPDIR": tmp,
                  "DEXRAG_TEST_TMP": tmp, "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
                  "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1"}


def remove(tmp: str) -> None:
    for d, _, _ in os.walk(tmp):  # tests leave read-only directories
        os.chmod(d, 0o700)
    shutil.rmtree(tmp, ignore_errors=True)


def available_gb() -> float:
    return int(re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())[1]) / 1e6


def run_file(test_file: str, timeout: int, base: Path) -> tuple[dict, str, dict]:
    began = time.monotonic()
    tmp = tempfile.mkdtemp(prefix="dxt-", dir=base)  # short: a unix socket path has a length limit
    events, console = Path(tmp, "events.jsonl"), Path(tmp, "console.txt")
    python = PY_DEPLOY if test_file.startswith(DEPLOY_FILES) else PY
    try:
        with console.open("wb") as f:
            p = subprocess.Popen([python, str(ROOT / "run_tests.py"), "--child", test_file, str(events)], cwd=ROOT,
                                 env=test_env(test_file, tmp), stdin=subprocess.DEVNULL, stdout=f, stderr=f, start_new_session=True)
            try:
                p.wait(timeout)
                end = f"process ended with {p.returncode} before pytest finished"
            except subprocess.TimeoutExpired:
                end = f"timeout after {timeout} s"
            finally:
                try:
                    os.killpg(p.pid, signal.SIGKILL)  # also what a test left running
                except ProcessLookupError:
                    pass
                p.wait()
        text = console.read_text("utf-8", "replace")
        results, running, exit_code, cost = {}, None, None, {}
        for e in map(json.loads, events.read_text("utf-8").splitlines() if events.exists() else []):
            if "exit" in e:
                exit_code = e["exit"]
                cost = {"peak_mb": e["peak_mb"], "torch": e["torch"]}
            elif "start" in e:
                running = e["start"]
            else:
                old = results.get(e["id"], {}).get("status")
                if old in ("failed", "error") and e["status"] in ("passed", "skipped"):
                    continue
                results[e["id"]] = {k: e[k] for k in ("status", "error") if k in e}
                if "parent" in e:
                    results[e["parent"]] = {"status": "failed", "error": "a subtest failed"}
        if exit_code is None:
            tail = (text.strip().splitlines() or [""])[-1][:200]
            results[running or f"{test_file} (process)"] = {"status": "error", "error": f"{end}; last output: {tail}"}
        elif not results:
            results[f"{test_file} (process)"] = {"status": "error", "error": f"no test ran (pytest exit {exit_code})"}
        # The scratch directory has a new name in every run.
        for r in results.values():
            if "error" in r:
                r["error"] = r["error"].replace(tmp, "<tmp>")
        return {k.replace(tmp, "<tmp>"): v for k, v in results.items()}, text, {"seconds": round(time.monotonic() - began, 1)} | cost
    finally:
        remove(tmp)


def compare(base: dict, now: dict, only: list[str] | None) -> int:
    old = {i: r["status"] for i, r in base["tests"].items() if i not in UNSTABLE and (only is None or re.split(r"::| \(", i)[0] in only)}
    new = {i: r["status"] for i, r in now["tests"].items() if i not in UNSTABLE}
    bad = ("failed", "error")
    groups = {
        "新增失敗": [i for i, s in new.items() if s in bad and old.get(i) not in bad],
        "通過的測試消失或改成跳過": [i for i, s in old.items() if s == "passed" and new.get(i) in (None, "skipped")],
        "變好（失敗改為通過）": [i for i, s in old.items() if s in bad and new.get(i) == "passed"],
        "其他消失（原本失敗或跳過）": [i for i, s in old.items() if s != "passed" and i not in new],
        "新增的通過或跳過": [i for i, s in new.items() if s not in bad and i not in old],
    }
    print(f"\n與基準比對（基準 commit {base['commit'][:7]}）")
    for name, ids in groups.items():
        print(f"{name}: {len(ids)}")
        for i in sorted(ids):
            print(f"  {i}  [{old.get(i)} -> {new.get(i)}] {now['tests'].get(i, {}).get('error', '')}")
    for i in UNSTABLE:
        if i in now["tests"]:
            print(f"不穩定，不列入判定: {i}  [{base['tests'].get(i, {}).get('status')} -> {now['tests'][i]['status']}]")
    return 1 if groups["新增失敗"] or groups["通過的測試消失或改成跳過"] else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--setup", nargs="+", type=Path, metavar="DIR", help="copy the inputs listed in SETUP; first directory that has one wins")
    ap.add_argument("--only", nargs="+", metavar="FILE", help="run only these test files")
    ap.add_argument("--compare", type=Path, metavar="BASELINE")
    ap.add_argument("--out", type=Path, help="result JSON (default: a new file in /var/tmp)")
    ap.add_argument("--log", type=Path, help="append each file's pytest output here")
    ap.add_argument("--timeout", type=int, default=1200, help="seconds per file")
    ap.add_argument("--lock", type=Path, help="hold this flock file while a heavy test file runs")
    ap.add_argument("--jobs", type=int, default=3, help="test files at the same time (1 = serial)")
    a = ap.parse_args()
    if a.setup:
        return setup([s.resolve() for s in a.setup])

    index = {rel: sha(ROOT / rel) for rel in INDEX_SHA}
    for rel, want in INDEX_SHA.items():
        if index[rel] != want:
            print(f"索引不符，未執行：{rel}\n  預期 {want}\n  實際 {index[rel] or '檔案不存在'}\n先跑 --setup，見 docs/testing/README.md")
            return 2
    found = sorted(f for f in git("-c", "core.quotepath=off", "ls-files", "--cached", "--others", "--exclude-standard").splitlines()
                   if re.search(r"(^|/)test_[^/]*\.py$", f) and not f.startswith("archive/") and (ROOT / f).exists())
    files = found
    if a.only:
        files = [str(Path(f).resolve().relative_to(ROOT)) for f in a.only]
        if missing := sorted(set(files) - set(found)):
            sys.exit(f"not a test file of this checkout: {missing}")
    base = scratch_base()
    baseline = json.loads(a.compare.read_text("utf-8")) if a.compare else None
    out = a.out or Path(tempfile.mkstemp(prefix="dexrag-tests-", suffix=".json", dir=base)[1])
    dirty = git("status", "--porcelain").splitlines()
    result = {"commit": git("rev-parse", "HEAD"), "clean": not dirty, "index": index, "only": files if a.only else None,
              "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "counts": {}, "files": {}, "tests": {}}

    def heavy(f: str):
        with open(a.lock or os.devnull, "a") as g:
            if a.lock:
                fcntl.flock(g, fcntl.LOCK_EX)
            until = time.monotonic() + 900
            while f in MODEL_FILES and available_gb() < MODEL_FREE_GB:
                if time.monotonic() > until:
                    error = f"not run: {available_gb():.1f} GB available, needs {MODEL_FREE_GB} GB"
                    return {f"{f} (process)": {"status": "error", "error": error}}, error + "\n", {"seconds": 0}
                time.sleep(5)
            return run_file(f, a.timeout, base)

    began = time.monotonic()
    # One worker for the heavy files, the others for the light ones; --jobs 1 is a serial run.
    with ThreadPoolExecutor(1) as one, ThreadPoolExecutor(max(1, a.jobs - 1)) as rest:
        jobs = {one.submit(heavy, f) if f in HEAVY else (rest if a.jobs > 1 else one).submit(run_file, f, a.timeout, base): f for f in files}
        for n, job in enumerate(as_completed(jobs), 1):
            f = jobs[job]
            tests, text, result["files"][f] = job.result()
            result["tests"].update(tests)
            if a.log:
                with a.log.open("a", encoding="utf-8") as g:
                    g.write(f"\n===== {f}\n{text}")
            c = [r["status"] for r in tests.values()]
            print(f"[{n}/{len(files)}] {f}: " + ", ".join(f"{c.count(s)} {s}" for s in ("passed", "failed", "error", "skipped") if s in c)
                  + f" ({result['files'][f]['seconds']} s)", flush=True)
    status = [r["status"] for i, r in result["tests"].items() if " SUBTEST(" not in i]
    result["counts"] = {s: status.count(s) for s in ("passed", "failed", "error", "skipped")}
    result["counts"]["failed_subtests"] = sum(" SUBTEST(" in i for i in result["tests"])
    result["changed_by_run"] = sorted(set(git("status", "--porcelain").splitlines()) - set(dirty))
    result["tests"] = dict(sorted(result["tests"].items()))
    result["files"] = dict(sorted(result["files"].items()))
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"\n{result['counts']}  {time.monotonic() - began:.0f} s\n結果：{out}")
    if result["changed_by_run"]:
        print(f"注意：測試改動了工作樹：{result['changed_by_run']}")
    return compare(baseline, result, result["only"]) if baseline else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        sys.exit(child(*sys.argv[2:4]))
    sys.exit(main())
