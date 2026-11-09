"""Generation-1 items 11, 16, 17, 21, 24, 27 (stdlib unittest; no GPU, no ssh / aws / scp): phase markers and resume, the
deadline refusal, pack-check deny rules, the cleanup-proof parser, the counts-only status file, p3 / p7 refusals, sealed
store guards (v7a without part 2 even with the Gate-2 freeze), the part A loader, the diagnostics guard, a missing part A,
result routing, resumable generation, the item 11 agreement rule and the sealed-path audit hook over the local CLIs."""
import json
import subprocess
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path
from unittest import mock

import gen1_host as H
import gen1_sealed
import sealed_replay as SR

ROOT = Path(__file__).resolve().parent


def git_repo(files: dict[str, str], commit: bool = True) -> Path:
    d = Path(tempfile.mkdtemp())
    for n, t in files.items():
        (d / n).parent.mkdir(parents=True, exist_ok=True)
        (d / n).write_text(t)
    run = lambda *a: subprocess.run(["git", *a], cwd=d, capture_output=True, check=True)  # noqa: E731
    run("init", "-q")
    run("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "init")
    if commit and files:
        run("add", *files)
        run("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "f")
    return d


G2 = "eval/results/Gate2_freeze.json"
G1 = "eval/results/Gen1_freeze.json"


class DeadlineAndMarkers(unittest.TestCase):
    def test_deadline_refusal(self):
        now = time.mktime((2026, 10, 30, 20, 0, 0, 0, 0, -1))
        self.assertTrue(H.may_start("p4", 1.0, "21:30", now)[0])
        ok, msg = H.may_start("p4", 2.0, "21:30", now)
        self.assertFalse(ok)
        self.assertIn("not started", msg)
        self.assertFalse(H.may_start("p0", 0.1, "2026-10-30T20:00+08:00", H.deadline_ts("2026-10-30T20:00+08:00"))[0])

    def test_markers_and_resume(self):
        d = Path(tempfile.mkdtemp()) / "done"
        self.assertEqual(H.phases_to_run(["p0", "p1", "p2"], d), ["p0", "p1", "p2"])
        H.mark_done("p0", d)
        H.mark_done("p2", d)
        self.assertEqual(H.phases_to_run(["p0", "p1", "p2"], d), ["p1"])

    def test_sessions_phases_and_default_deadline(self):
        self.assertEqual(H.DEFAULT_DEADLINE, "21:30")
        self.assertEqual(set(H.SESSIONS), {"boot1", "dev2", "dev3", "cpu", "l4", "sealed"})
        self.assertEqual(H.session_phases("boot1"), ["p0", "p1", "p1b", "p2", "p3", "p4", "p6"])
        for s, e in H.ESTIMATE_H.items():
            self.assertEqual(set(e), set(H.session_phases(s)), s)

    def test_shell_scripts(self):
        g, s = (ROOT / "gpu_gen1.sh").read_text(), (ROOT / "gen1_session.sh").read_text()
        for x in ("gpu_job/done/$p", "may-start", "gen1_${p}_result.tgz", "VLLM_NO_USAGE_STATS=1"):
            self.assertIn(x, g)
        for x in ("ServerAliveInterval=30", "systemd-run --user", "nohup", "is-enabled ssh.socket", "ls -a ~/rag", "huggingface/hub",
                  "show-status", "cleanup-proof", "pack"):
            self.assertIn(x, s)
        for f in ("gpu_gen1.sh", "gen1_session.sh"):
            self.assertEqual(subprocess.run(["bash", "-n", str(ROOT / f)]).returncode, 0)


class StatusCountsOnly(unittest.TestCase):
    def test_counts_only_status_accepted(self):
        p = Path(tempfile.mkdtemp()) / "s.json"
        H.write_status("boot1", "p3", "running", counts={"v7b/gemma-fp8": {"done": 3, "expected": 150}}, failures={"p3": 0}, path=p)
        H.write_status("boot1", "p3", "not run: part A not sealed", path=p)
        obj = json.loads(p.read_text())
        self.assertEqual(H.status_problems(obj), [])
        self.assertEqual(obj["counts"]["v7b/gemma-fp8"], {"done": 3, "expected": 150})

    def test_decision_or_verdict_rejected(self):
        base = {"session": "boot1", "phase": "p3", "phases": {"p3": "running"}, "counts": {}, "failures": {}, "updated": "x"}
        for bad in ({"decision": {"PASS": 3}}, {"counts": {"v7b": {"done": 1, "expected": 2, "verdict": "no"}}},
                    {"counts": {"final_pass": {"done": 1, "expected": 2}}}, {"phases": {"p3": "ABSTAIN 4"}},
                    {"counts": {"v7b": {"done": "PASS", "expected": 2}}}):
            self.assertTrue(H.status_problems(base | bad), bad)
        with self.assertRaises(SystemExit):
            H.write_status("boot1", "p3", "3 PASS / 2 ABSTAIN", path=Path(tempfile.mkdtemp()) / "s.json")

    def test_show_status_cli_refuses(self):
        r = subprocess.run([sys.executable, "gen1_host.py", "show-status", "-"], cwd=ROOT, capture_output=True, text=True,
                           input=json.dumps({"phase": "p3", "verdict": {"no": 3}}))
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("no\": 3", r.stdout)


class PackCheck(unittest.TestCase):
    DEV = {"dev q one", "dev q two"}
    SEALED = {"v7b": {"sealed b question one"}, "v8": {"sealed nine question"}}
    DENY = {"old holdout question"}

    def chk(self, files, allowed=frozenset(), names=None):
        names = names if names is not None else list(files)
        return H.pack_check(names, {k: v.encode() for k, v in files.items()}, self.DEV, self.SEALED, self.DENY, set(allowed))

    def test_dev_only_ok(self):
        files = {"gpu_job/gen1_dev_questions.json": json.dumps({"d1": "dev q one"}),
                 "gpu_job/gen1_gen_r1.jsonl": json.dumps({"key": "k", "package": {"answer_view": {"question": "dev q two"}}})}
        self.assertEqual(self.chk(files), [])

    def test_deny_rules(self):
        self.assertTrue(self.chk({}, names=["eval/holdout_v7_fact.jsonl"]))
        self.assertTrue(self.chk({}, names=["index/gpu-sealed-v7b/records.jsonl"]))
        self.assertTrue(self.chk({"gpu_job/gen1_dev_questions.json": json.dumps({"x": "old holdout question"})}))
        self.assertTrue(self.chk({"gpu_job/gen1_dev_questions.json": json.dumps({"x": "not a dev text"})}))
        self.assertTrue(self.chk({"gpu_job/gen1_gen_r1.jsonl": json.dumps({"package": {"answer_view": {"question": "sealed b question one"}}})}))

    def test_sealed_only_when_allowed_and_own_set(self):
        f = {"gpu_job/gen1_p3_v7b.json": json.dumps({"hf8-001": "sealed b question one"})}
        self.assertTrue(self.chk(f))  # freeze not allowing
        self.assertEqual(self.chk(f, {"v7b"}), [])
        self.assertTrue(self.chk({"gpu_job/gen1_p3_v7b.json": json.dumps({"x": "sealed nine question"})}, {"v7b", "v8"}))


class CleanupProof(unittest.TestCase):
    def test_parser(self):
        ok = "== ls -a\n.  ..  .venv-gpu  .venv-llm\n== model cache\nmodels--BAAI--bge-m3\n== ssh.socket\ndisabled\n"
        self.assertTrue(H.cleanup_proof(ok)["ok"])
        bad = H.cleanup_proof(ok.replace(".venv-llm", ".venv-llm gpu_job").replace("disabled", "enabled"))
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["left"], ["gpu_job"])
        self.assertFalse(H.cleanup_proof("nothing")["ok"])


class P3P7Refusals(unittest.TestCase):
    def test_p3_refused_without_gate2_freeze(self):
        d = git_repo({"gen1_sets.py": "GEN10_SHA256 = 'a'\nPLAN10_SHA256 = 'b'\n"})
        with mock.patch.dict(sys.modules, {"gen1_sets": types.SimpleNamespace(GEN10_SHA256="a", PLAN10_SHA256="b")}):
            ok, why = H.p3_allowed(d)
        self.assertFalse(ok)
        self.assertTrue(any("Gate-2" in w for w in why))

    def test_p3_refused_without_benchmark10_commit(self):
        d = git_repo({G2: "{}"})
        with mock.patch.dict(sys.modules, {"gen1_sets": types.SimpleNamespace(GEN10_SHA256=None, PLAN10_SHA256=None)}):
            ok, why = H.p3_allowed(d)
        self.assertFalse(ok)
        self.assertTrue(any("Benchmark-10" in w for w in why))
        d2 = git_repo({G2: "{}", "gen1_sets.py": "x"}, commit=True)
        (d2 / "gen1_sets.py").write_text("changed")  # uncommitted change
        with mock.patch.dict(sys.modules, {"gen1_sets": types.SimpleNamespace(GEN10_SHA256="a", PLAN10_SHA256="b")}):
            self.assertFalse(H.p3_allowed(d2)[0])
        d3 = git_repo({G2: "{}", "gen1_sets.py": "x"})
        with mock.patch.dict(sys.modules, {"gen1_sets": types.SimpleNamespace(GEN10_SHA256="a", PLAN10_SHA256="b")}):
            self.assertTrue(H.p3_allowed(d3)[0])

    def test_p7_refused_without_part2(self):
        self.assertFalse(H.p7_allowed(git_repo({G1: json.dumps({"part1": {}})}))[0])
        self.assertTrue(H.p7_allowed(git_repo({G1: json.dumps({"part1": {}, "part2": {}})}))[0])

    def test_records_missing_part_a_not_run(self):
        if (ROOT / "gpu_job" / "gen1_p3_v7a.json").exists():
            self.skipTest("a shipped part A file exists in this working tree")
        r = subprocess.run([sys.executable, "gen1_host.py", "records", "--set", "v7a", "--build", "gemma-fp8"], cwd=ROOT,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn("not run: part A", r.stdout)


class SealedGuards(unittest.TestCase):
    def test_v7a_needs_part2_even_with_gate2(self):
        d = git_repo({G2: "{}", G1: json.dumps({"part1": {}})})
        with self.assertRaises(SystemExit) as e:
            SR.guard("v7a", root=d, gen1_freeze=d / G1, gate2_freeze=d / G2)
        self.assertIn("part 2", str(e.exception))

    def test_v7a_needs_gate2(self):
        d = git_repo({G1: json.dumps({"part1": {}, "part2": {}})})
        with self.assertRaises(SystemExit) as e:
            SR.guard("v7a", root=d, gen1_freeze=d / G1, gate2_freeze=d / G2)
        self.assertIn("Gate-2", str(e.exception))
        SR.guard("v7b", root=d, gen1_freeze=d / G1, gate2_freeze=d / G2)  # part B needs part 2 only

    def test_v7b_v8_need_part2(self):
        d = git_repo({G2: "{}", G1: json.dumps({"part1": {}})})
        for k in ("v7b", "v8"):
            with self.assertRaises(SystemExit):
                SR.guard(k, root=d, gen1_freeze=d / G1, gate2_freeze=d / G2)

    def test_part_a_loader_refuses_other_keys(self):
        for k in ("v7b", "v8"):
            with self.assertRaises(SystemExit) as e:
                SR.load_part_a(k)
            self.assertIn("part A loader refuses", str(e.exception))

    def test_diagnostics_refuses_part_b_before_part2(self):
        d = git_repo({G1: json.dumps({"part1": {}})})
        with self.assertRaises(SystemExit):
            SR.diagnostics_guard("v7b", root=d, gen1_freeze=d / G1, gate2_freeze=d / G2)

    def test_missing_part_a_reported_not_failed(self):
        d = git_repo({G2: "{}", G1: json.dumps({"part1": {}, "part2": {}})})
        st = SR.status(root=d, gen1_freeze=d / G1, gate2_freeze=d / G2)
        self.assertEqual(st["v7a"]["note"], "not run: part A not sealed")
        self.assertEqual(st["v7a"]["guard"], "ok")
        with self.assertRaises(SystemExit) as e:
            SR.SealedReplayBackend("v7a", root=d, gen1_freeze=d / G1, gate2_freeze=d / G2)
        self.assertIn("not run: part A not sealed", str(e.exception))

    def test_real_repo_guards_refuse_now(self):
        for k in ("v7a", "v7b", "v8"):
            with self.assertRaises(SystemExit):
                SR.guard(k)


class Routing(unittest.TestCase):
    def test_route_member(self):
        self.assertEqual(H.route_member("gpu_job/gen1_out/records_v7b/gemma-fp8/records.jsonl"), "index/gpu-sealed-v7b/records.jsonl")
        self.assertEqual(H.route_member("gpu_job/gen1_out/records_v8/gemma-gguf-q4km/records.jsonl"),
                         "index/gpu-sealed-v8/gemma-gguf-q4km/records.jsonl")
        self.assertEqual(H.route_member("gpu_job/llm1_gpu/mxbai-rerank-large-v2/x.jsonl"), "gpu_job/llm1_gpu/mxbai-rerank-large-v2/x.jsonl")
        self.assertEqual(H.route_member("gpu_job/out/gen1_live_check.jsonl"), "gpu_job/gen1_back/out/gen1_live_check.jsonl")
        self.assertIsNone(H.route_member("../etc/passwd"))
        self.assertIsNone(H.route_member("/etc/passwd"))
        self.assertIsNone(H.route_member("generate.py"))


class Generation(unittest.TestCase):
    def test_resume_and_deadline(self):
        calls = []

        class Gen:
            @staticmethod
            def run(package, call, setting, render, lookup_index=None):
                calls.append(package["id"])
                return {"reply_type": "R1", "calls": []}
        reqs = [{"key": f"b|q{i}|G0|template|r1", "build": "b", "qid": f"q{i}", "setting": "G0", "render": "template",
                 "package": {"id": i}} for i in range(4)]
        out = Path(tempfile.mkdtemp()) / "b.jsonl"
        st = H.run_generation(reqs[:2], None, out, gen=Gen)
        self.assertEqual(st["run"], 2)
        st = H.run_generation(reqs, None, out, gen=Gen)
        self.assertEqual((st["stored_before"], st["run"]), (2, 2))
        self.assertEqual(calls, [0, 1, 2, 3])
        st = H.run_generation(reqs + [dict(reqs[0], key="b|q9|G0|template|r1")], None, out, end=time.time() - 1, gen=Gen)
        self.assertEqual(st["status"], "not run: stopped (deadline)")

    def test_agreement_rule(self):
        def rows(n_same, n=30):
            a = [{"key": f"k{i}", "calls": [{"step": "claims1", "text": json.dumps({"status": "answer", "x": i})}]} for i in range(n)]
            b = [{"key": f"k{i}", "calls": [{"step": "claims1", "text": json.dumps({"x": i, "status": "answer" if i < n_same else "insufficient"})}]}
                 for i in range(n)]
            return a, b
        self.assertTrue(H.agreement(*rows(28))["pickable"])
        self.assertEqual(H.agreement(*rows(27))["label"], "report-only (item 11)")
        self.assertFalse(H.agreement(*rows(30, 29))["pickable"])
        self.assertEqual(len(H.agreement_ids([f"d{i}" for i in range(100)])), 30)

    def test_early_stop(self):
        self.assertTrue(H.early_stop([16.0] * 30, cpu=True))
        self.assertFalse(H.early_stop([16.0] * 29, cpu=True))
        self.assertFalse(H.early_stop([16.0] * 30, cpu=False))
        rows, stop = H.latency_rows([(f"q{i}", "t") for i in range(100)], lambda i, q: {"t": {"total": 20.0}}, cpu=True)
        self.assertEqual((len(rows), stop), (30, "p95 > 15 s (early stop)"))

    def test_unverified_builds_refuse(self):
        for b in ("small-fp8", "gemma-w4a16", "gemma-gguf-q4km", "small-gguf-q4km"):
            with self.assertRaises(SystemExit):
                H.build_spec(b)
        self.assertTrue(H.build_spec("gemma-fp8")["repo"].startswith("RedHatAI/"))
        self.assertFalse(H.CONFIGS["CEIL"]["pickable"])


class SealedPathAudit(unittest.TestCase):
    """Item 27 sealing: the local CLIs' functions open no sealed path (stat only), with nothing committed for the freezes."""

    def test_local_functions_open_nothing_sealed(self):
        with gen1_sealed.watch() as hits:
            H.sealed_presence()
            H.p3_allowed()
            H.p7_allowed()
            SR.status()
            for k in ("v7a", "v7b", "v8"):
                H.sealed_texts(k, allowed=False)
            H.pack_check([], {}, set(), {}, set(), set())
            try:
                SR.diagnostics_guard("v7b")
            except SystemExit:
                pass
        self.assertEqual(hits, [])

    def test_cli_status_opens_nothing_sealed(self):
        code = ("import gen1_sealed, sealed_replay, gen1_host, contextlib, io\n"
                "with gen1_sealed.watch() as h:\n"
                "    with contextlib.redirect_stdout(io.StringIO()):\n"
                "        sealed_replay.status(); gen1_host.sealed_presence()\n"
                "print(len(h))")
        r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), "0", r.stderr[-500:])


if __name__ == "__main__":
    unittest.main()
