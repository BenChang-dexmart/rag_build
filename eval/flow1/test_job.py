#!/usr/bin/env python3
"""Flow-1 step 1: the job, launcher and watcher scripts themselves, run against temporary directories with PATH stubs
(sudo / timeout / setsid / sleep / date / ssh / scp / rsync / aws). No GPU, no network, no host.
  python3 -m unittest discover -s eval/flow1 -p 'test_*.py'"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import signal
import subprocess
import tarfile
import tempfile
import time
import unittest
from pathlib import Path

if os.name != "nt":
    import fcntl

linux_host = unittest.skipIf(os.name == "nt", "Linux host simulation requires POSIX shell and tools")

REPO = Path(__file__).resolve().parents[2]
TW = dt.timezone(dt.timedelta(hours=8))


def tw(h: int, m: int, s: int = 0) -> int:
    return int(dt.datetime(2026, 11, 11, h, m, s, tzinfo=TW).timestamp())


def stubs(d: Path, **bodies: str) -> dict:
    """Commands on a PATH in front of the system's: each logs '<name> <args>' (one line) to $STUB_LOG, then its body."""
    b = d / "bin"
    b.mkdir(exist_ok=True)
    for name, body in bodies.items():
        f = b / name
        f.write_text(f'#!/bin/bash\necho "{name} ${{*//$\'\\n\'/ }}" >> "$STUB_LOG"\n{body}\n')
        f.chmod(0o755)
    return {"PATH": f"{b}:/usr/bin:/bin", "STUB_LOG": str(d / "stub.log"), "HOME": str(d)}


# honours TZ=... and the format, at a chosen instant. NO_TZDATA=1 is a host without tzdata: glibc then reads a zone
# name such as Asia/Taipei as UTC without a word, while a POSIX offset such as UTC-8 needs no data
DATE = r'''[ -z "${NO_TZDATA:-}" ] || case "${TZ:-}" in */*) export TZ=UTC;; esac
exec /usr/bin/date -d "@$(cat "$FAKE_NOW_FILE")" "$@"'''
VLLM = "exec /usr/bin/setsid /usr/bin/sleep 300"  # the vLLM this job starts: alive, in its own process group
SLEEP = 'echo $(( $(cat "$FAKE_NOW_FILE") + ${1%.*} )) > "$FAKE_NOW_FILE"'  # sleeping moves the clock


def calls(d: Path, skip=("date",)) -> list[str]:
    f = d / "stub.log"
    return [x for x in f.read_text().splitlines() if x.split()[0] not in skip] if f.exists() else []


def gone(pid: int) -> bool:
    for _ in range(50):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        if Path(f"/proc/{pid}/stat").read_text().split(") ")[-1][0] == "Z":
            return True
        time.sleep(0.1)
    return False


TIMEOUT = r'''case "$*" in
  *"tar czf"*) [ "${TAR_RC:-0}" = 0 ] || exit "$TAR_RC"; shift 2; exec "$@";;
  *"flow1_manifest.json"*"commit"*) echo stub-commit;;
  *"matrix.py verify"*) exit "${VERIFY_RC:-0}";;
  *"systemctl stop"*) exit "${STOP_RC:-0}";;
  *llm1_host*)  # MODEL_REAL: the real lines of gpu_flow1.sh on the engine's own files, with a stand-in torch of the L40S
    [ -z "${MODEL_REAL:-}" ] || { shift 3; PYTHONPATH=$MODEL_REAL exec /data/Dexmart/rag/.venv/bin/python -B "$@"; }
    echo "${MODEL_LINE-service-model org/model rev1 0.61 24576 8 --language-model-only}"; exit "${MODEL_RC:-0}";;
  *urlopen*) [ -z "${READY_ADVANCE:-}" ] || echo $(( $(cat "$FAKE_NOW_FILE") + READY_ADVANCE )) > "$FAKE_NOW_FILE"
    # READY_FAIL_FROM=n: the n-th vLLM this job starts (and every later one) never answers
    [ -z "${READY_FAIL_FROM:-}" ] || [ "$(grep -c '^setsid' "$STUB_LOG")" -lt "$READY_FAIL_FROM" ] || exit 1
    [ -z "${WAIT_FOR:-}" ] || while [ "$(wc -l < "$WAIT_FOR" 2>/dev/null || echo 0)" -lt 2 ]; do /usr/bin/sleep 0.05; done
    if [ -n "${WAIT_GONE:-}" ]; then  # answer only once the process named there has ended
      while [ ! -s "$WAIT_GONE" ]; do /usr/bin/sleep 0.05; done
      while kill -0 "$(cat "$WAIT_GONE")" 2>/dev/null; do /usr/bin/sleep 0.05; done
    fi
    exit "${READY_RC:-0}";;
  *"session.py parity"*)  # PARITY_REAL: the real check, on the environment the job built
    [ -n "${PARITY_REAL:-}" ] || exit "${PARITY_RC:-0}"; shift 3; exec /data/Dexmart/rag/.venv/bin/python "$@";;
  *"session.py preflight"*) exit "${PREFLIGHT_RC:-0}";;
  *"replay.py gate"*) exit "${GATE_RC:-0}";;
  *"run3/probe.py"*) echo "probe ROWNUM=${DEXRAG_ROWNUM-unset} $*" >> "$FLOW1_ROOT/probe.log"; exit "${PROBE_RC:-0}";;
  *"matrix.py run"*) echo '{"id":"a","step":"fact"}' >> "$FLOW1_ROOT/out/matrix.jsonl"
    echo "${*: -1} S1=${DEXRAG_S1:-} ENC=${FLOW1_ENC_DEVICE:-} RR=${FLOW1_RR_DEVICE:-}" >> "$FLOW1_ROOT/rowenv.log"
    echo "${*: -1} ROWNUM=${DEXRAG_ROWNUM-unset} ROWPRINT=${DEXRAG_ROWPRINT-unset} ONESERIES=${DEXRAG_ONESERIES-unset}" \
      >> "$FLOW1_ROOT/c_env.log"; exit "${RUN_RC:-0}";;
  *"matrix.py pool"*) echo "${POOL_LINE-0.4712 21.85}"; exit "${POOL_RC:-0}";;
  *"matrix.py summary"*) [ "${SUMMARY_RC:-0}" = 0 ] || exit "$SUMMARY_RC"; echo '{}' > "$FLOW1_ROOT/out/summary.json";;
esac'''


class TestJob(unittest.TestCase):
    """gpu_flow1.sh itself."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.root = self.d / "flow1"
        (self.root / "job" / "eval" / "flow1").mkdir(parents=True)
        (self.root / "job" / "flow1_manifest.json").write_text("{}\n")
        (self.root / "job" / "eval" / "flow1" / "matrix.py").write_text("#\n")
        (self.d / "engine").mkdir()
        self.out = self.root / "out"
        self.env = os.environ | stubs(self.d, sudo="", sleep=SLEEP, timeout=TIMEOUT, date=DATE, setsid=VLLM) | {
            "FLOW1_ROOT": str(self.root), "FLOW1_ENGINE": str(self.d / "engine"), "FAKE_NOW_FILE": str(self.d / "now")}

    def tearDown(self):
        shutil.rmtree(self.d)

    def job(self, *args, now=(18, 0), cwd=None, **env):
        (self.d / "stub.log").unlink(missing_ok=True)
        (self.d / "now").write_text(str(tw(*now)))
        return subprocess.run(["bash", str(REPO / "gpu_flow1.sh"), *args], cwd=cwd or self.root / "job", env=self.env | env,
                              capture_output=True, text=True, timeout=60)

    def done(self) -> dict:
        return json.loads((self.out / "DONE").read_text())

    def log(self) -> str:
        return (self.out / "job.log").read_text()

    @linux_host
    def test_host_fix_a_demo_unit_that_does_not_exist_is_nothing_to_stop(self):
        """host_facts 2026-11-10: the DEMO install was purged; `systemctl stop` of a missing unit fails with status 5."""
        stubs(self.d, systemctl="exit 1")  # systemctl cat: no such unit
        r = self.job("21:15", "195", "mvp3_gpu.py", "demo_switch.py", STOP_RC="5")
        self.assertEqual(r.returncode, 0, r.stderr)
        c = calls(self.d)
        self.assertIn("systemctl cat dexmart-demo", c)
        self.assertTrue([x for x in c if "matrix.py run" in x])  # the session went on
        self.assertIn("no such unit on this host", self.log())
        self.assertNotIn("refused", self.log())

    @linux_host
    def test_a_full_run_in_order_then_done_wait_and_shutdown_at_once(self):
        r = self.job("21:15", "195", "mvp3_gpu.py", "demo_switch.py")
        self.assertEqual(r.returncode, 0, r.stderr)
        c = [x for x in calls(self.d) if not x.startswith("setsid")]  # vLLM starts in the background: its line may come late
        py = "/home/ubuntu/rag/.venv-llm/bin/python eval/flow1/matrix.py"
        self.assertEqual(c[0], f"timeout --kill-after=10s 300s {py} verify --engine {self.d}/engine --manifest flow1_manifest.json "
                               f"--out {self.out} --allow-diff mvp3_gpu.py --allow-diff demo_switch.py")
        self.assertEqual(c[1], "timeout --kill-after=10s 120s sudo systemctl stop dexmart-demo")  # after the verification
        self.assertIn("llm1_host", c[2])
        self.assertIn("urlopen", c[3])
        self.assertEqual(c[4], f"timeout --signal=TERM --kill-after=60s 11700s {py} run --out {self.out} --engine {self.d}/engine "
                               f"--manifest flow1_manifest.json --deadline {tw(18, 0) + 11700 - 180}")  # 18:00: the 3h15m cap
        self.assertEqual(c[5], "sleep 10")  # finish: vLLM's group gets TERM, then KILL
        self.assertTrue(c[6].startswith(f"timeout --kill-after=10s 120s {py} summary --out {self.out}"))
        self.assertTrue(c[7].startswith("timeout --kill-after=10s 120s tar czf"))
        self.assertEqual(c[8:], ["sleep 150", "sudo shutdown -h now"])  # DONE first, two watcher rounds, then at once
        vllm = [x for x in calls(self.d) if x.startswith("setsid")]
        self.assertEqual(vllm, ["setsid /home/ubuntu/rag/.venv-llm/bin/vllm serve org/model --revision rev1 --tokenizer-revision rev1 "
                                "--seed 0 --generation-config vllm --port 8000 --max-model-len 24576 --max-num-seqs 8 "
                                "--gpu-memory-utilization 0.61 --language-model-only"])
        self.assertEqual((self.done()["session"], self.done()["exit_status"]), ((self.out / "STARTED").read_text().strip(), 0))
        with tarfile.open(self.out / "flow1_result.tgz") as t:
            names = set(t.getnames())
        self.assertLessEqual({"./matrix.jsonl", "./summary.json", "./job.log", "./STARTED"}, names)
        self.assertFalse({n for n in names if "DONE" in n or "lock" in n or n.startswith("./log") or "tgz" in n})
        text = (REPO / "gpu_flow1.sh").read_text()
        self.assertNotIn("shutdown -h +", text)  # no scheduled shutdown: its nologin blocks the watcher's logins
        self.assertLess(text.index("trap finish EXIT"), text.index("flock -n 9"))
        self.assertLess(text.index("trap finish EXIT"), text.index("DEADLINE=${1"))

    @linux_host
    def test_the_sealed_session_passes_its_sets_file_to_run_and_summary_and_a_missing_one_is_refused_first(self):
        sets = self.d / "sealed" / "sets.json"
        sets.parent.mkdir()
        sets.write_text("[]\n")
        r = self.job(FLOW1_FLOW="1", FLOW1_SETS=str(sets))
        self.assertEqual(r.returncode, 0, r.stderr)
        run, summary = ([x for x in calls(self.d) if f"matrix.py {cmd}" in x][0] for cmd in ("run", "summary"))
        self.assertTrue(run.endswith(f"--flow --sets {sets}"), run)
        self.assertTrue(summary.endswith(f"--flow --sets {sets}"), summary)
        sets.unlink()
        r = self.job(FLOW1_FLOW="1", FLOW1_SETS=str(sets))
        self.assertEqual((r.returncode, calls(self.d)[-1]), (1, "sudo shutdown -h now"))
        # before the verification, the DEMO stop and vLLM (finish still summarises the rows of the first run)
        self.assertFalse([x for x in calls(self.d) if "matrix.py run" in x or "matrix.py verify" in x or "systemctl" in x or "setsid" in x])
        self.assertIn(f"the question-set file {sets} is not there", self.log())

    @linux_host
    def test_gate2_runs_each_row_in_its_own_folder_off_rows_first(self):
        r = self.job("21:15", "195", FLOW1_FLOW="1", FLOW1_GATE2="1")
        self.assertEqual(r.returncode, 0, r.stderr)
        py = "/home/ubuntu/rag/.venv-llm/bin/python eval/flow1/matrix.py"
        runs = [x for x in calls(self.d) if f"{py} run" in x]
        verifies = [x for x in calls(self.d) if f"{py} verify" in x]
        names = ["dev", "old_off", "g2_off", "old_scen_on", "g2_simple_on", "old_fact_on"]
        self.assertEqual([x.split("--out ")[1].split()[0] for x in runs], [f"{self.out}/{n}" for n in names])
        self.assertEqual([x.split("--out ")[1].split()[0] for x in verifies], [str(self.out)] + [f"{self.out}/{n}" for n in names])
        sealed = self.root / "sealed"
        self.assertTrue(runs[0].endswith("--flow"), runs[0])
        self.assertTrue(runs[1].endswith(f"--flow --sets {sealed}/old.json"), runs[1])
        self.assertTrue(runs[2].endswith(f"--flow --sets {sealed}/g2.json"), runs[2])
        self.assertTrue(runs[3].endswith(f"--flow --sets {sealed}/old_scen.json --think"), runs[3])
        self.assertTrue(runs[4].endswith(f"--flow --sets {sealed}/g2_simple.json --think"), runs[4])
        self.assertTrue(runs[5].endswith(f"--flow --sets {sealed}/old_fact.json --think"), runs[5])
        self.assertEqual(calls(self.d)[-1], "sudo shutdown -h now")

    @linux_host
    def test_gate2_rows_from_flow1_rows(self):
        """GPU dev run 1: FLOW1_ROWS replaces the Gate-2 row list; thinking off only."""
        r = self.job("21:15", "195", FLOW1_FLOW="1", FLOW1_GATE2="1",
                     FLOW1_ROWS="dev::,dev_proto:dev_proto.json:,old_off:old.json:")
        self.assertEqual(r.returncode, 0, r.stderr)
        runs = [x for x in calls(self.d) if "eval/flow1/matrix.py run" in x]
        sealed = self.root / "sealed"
        self.assertEqual([x.split("--out ")[1].split()[0] for x in runs], [f"{self.out}/{n}" for n in ("dev", "dev_proto", "old_off")])
        self.assertTrue(runs[0].endswith("--flow"), runs[0])
        self.assertTrue(runs[1].endswith(f"--flow --sets {sealed}/dev_proto.json"), runs[1])
        self.assertTrue(runs[2].endswith(f"--flow --sets {sealed}/old.json"), runs[2])
        self.assertFalse([x for x in runs if "--think" in x])
        self.assertEqual(calls(self.d)[-1], "sudo shutdown -h now")

    @linux_host
    def test_truth1_replays_before_the_matrix_and_only_skips_it(self):
        """Truth-1 T7: FLOW1_TRUTH1 replays the dev input (and a sealed one under <root>/sealed) after vLLM is ready."""
        (self.d / "engine" / "eval" / "truth1").mkdir(parents=True)
        (self.d / "engine" / "eval" / "truth1" / "dev_input.jsonl").write_text('{"id": "a"}\n')
        py = "/home/ubuntu/rag/.venv-llm/bin/python"
        r = self.job("21:15", "195", FLOW1_FLOW="1", FLOW1_TRUTH1="1")
        self.assertEqual(r.returncode, 0, r.stderr)
        c = calls(self.d)
        replay = [i for i, x in enumerate(c) if "replay.py run" in x]
        self.assertEqual(len(replay), 1)  # no sealed input: the dev side only
        self.assertTrue(c[replay[0]].startswith(f"timeout --signal=TERM --kill-after=30s 1500s {py} {self.d}/engine/eval/truth1/replay.py run "
                                                f"--input {self.d}/engine/eval/truth1/dev_input.jsonl --out {self.out}/truth1 "
                                                "--url http://127.0.0.1:8000 --model org/model --deadline "), c[replay[0]])
        run = [i for i, x in enumerate(c) if "matrix.py run" in x]
        self.assertTrue(run and replay[0] < run[0] and max(i for i, x in enumerate(c) if "urlopen" in x) < replay[0])
        (self.root / "sealed").mkdir()
        (self.root / "sealed" / "truth1_input.jsonl").write_text('{"id": "s"}\n')
        r = self.job("21:15", "195", FLOW1_FLOW="1", FLOW1_TRUTH1="only")
        self.assertEqual(r.returncode, 0, r.stderr)
        c = calls(self.d)
        self.assertEqual([x.split("--out ")[1].split()[0] for x in c if "replay.py run" in x], [f"{self.out}/truth1", f"{self.out}/truth1_sealed"])
        self.assertFalse([x for x in c if "matrix.py run" in x])
        self.assertEqual(c[-1], "sudo shutdown -h now")
        self.assertIn("Truth-1 only: no matrix", self.log())

    @linux_host
    def test_truth1_t8_runs_the_matrix_off_then_on_only_when_the_gate_holds(self):
        (self.d / "engine" / "eval" / "truth1").mkdir(parents=True)
        (self.d / "engine" / "eval" / "truth1" / "dev_input.jsonl").write_text('{"id": "a"}\n')
        r = self.job("21:15", "150", FLOW1_FLOW="1", FLOW1_TRUTH1="t8")
        self.assertEqual(r.returncode, 0, r.stderr)
        c = calls(self.d)
        first = lambda key: next(i for i, x in enumerate(c) if key in x)  # noqa: E731
        self.assertLess(first("replay.py run"), first("replay.py gate"))
        self.assertLess(first("replay.py gate"), first("matrix.py run"))
        runs = [x for x in c if "matrix.py run" in x]
        self.assertEqual(len(runs), 2)
        self.assertIn(f"--out {self.out} ", runs[0])
        self.assertIn(f"--out {self.out}/t8_on ", runs[1])
        self.assertTrue(any(f"matrix.py verify --engine {self.d}/engine --manifest flow1_manifest.json --out {self.out}/t8_on" in x for x in c))
        self.assertTrue(any(f"matrix.py summary --out {self.out}/t8_on" in x for x in c))
        first_stop = int(runs[0].split("--deadline ")[1].split()[0])
        self.assertLess(first_stop, int(runs[1].split("--deadline ")[1].split()[0]))  # the off row gets half the time
        self.assertIn("T8 switch on (lenient)", self.log())
        self.assertIn("DEXRAG_TRUTH1=1 DEXRAG_TRUTH1_RULE=lenient", (REPO / "gpu_flow1.sh").read_text())
        r = self.job("21:15", "150", FLOW1_FLOW="1", FLOW1_TRUTH1="t8", GATE_RC="3")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse([x for x in calls(self.d) if "matrix.py run" in x])
        self.assertIn("no T8", self.log())
        self.assertEqual(calls(self.d)[-1], "sudo shutdown -h now")

    @linux_host
    def test_the_time_limit_is_the_smaller_of_the_cap_and_the_time_to_the_deadline_on_any_host_clock(self):
        for now, args, limit in (((18, 0), (), 11700), ((20, 0), (), 4500), ((20, 0), ("21:00",), 3600),
                                 ((18, 0), ("21:15", "60"), 3600), ((8, 30), ("21:15", "090"), 5400), ((21, 5), (), 600)):
            for zone in ("UTC", "America/New_York", "Asia/Taipei"):
                with self.subTest(now=now, args=args, zone=zone):
                    self.assertEqual(self.job(*args, now=now, TZ=zone).returncode, 0)
                    run = [x for x in calls(self.d) if "matrix.py run" in x][0]
                    self.assertIn(f" {limit}s ", run)
                    self.assertTrue(run.endswith(f"--deadline {tw(*now) + limit - 180}"))  # no step starts in the last 180 s

    @linux_host
    def test_a_cap_above_195_only_for_the_final_regression(self):
        r = self.job("21:15", "240")
        self.assertEqual(r.returncode, 1)
        self.assertIn("cap is 10 to 195", self.log())
        r = self.job("21:15", "241", FLOW1_FINAL1="1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("cap is 10 to 240", self.log())
        r = self.job("21:15", "240", FLOW1_FINAL1="1")
        self.assertEqual(r.returncode, 0, self.log())

    def run3(self, rows: str, *args, **env):
        (self.root / "c_env.log").unlink(missing_ok=True)
        r = self.job(*(args or ("21:00", "240")), now=(14, 0), FLOW1_FLOW="1", FLOW1_GATE2="1", FLOW1_RUN2="1",
                     FLOW1_ROWS=rows, DEXRAG_ROWNUM="1", DEXRAG_ROWPRINT="1", DEXRAG_ONESERIES="0", **env)
        f = self.root / "c_env.log"
        return r, (f.read_text().splitlines() if f.exists() else [])

    @linux_host
    def test_gate4_rows_never_set_rownum_and_run_s5(self):
        r = self.job("21:00", "240", now=(14, 0), FLOW1_FLOW="1", FLOW1_GATE2="1", FLOW1_FINAL1="1",
                     FLOW1_GATE3="1", FLOW1_GATE4="1", FLOW1_ROWS=G4_ROWS, FLOW1_RUN3="1",
                     DEXRAG_ROWNUM="1", DEXRAG_ROWPRINT="1", DEXRAG_ONESERIES="0")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.root / "c_env.log").read_text().splitlines(),
                         [f"{self.root}/sealed/{name}.json ROWNUM=unset ROWPRINT=unset ONESERIES=1"
                          for name in ("g4_facts", "g3_facts", "old")])
        self.assertFalse((self.root / "probe.log").exists())
        self.assertTrue(any("eval/run2/s5.py run" in c for c in calls(self.d)))

    @linux_host
    def test_run3_rn_rows_run_with_c_on_and_the_others_with_c_off(self):
        """GPU run 3 (C row numbers): an `rn` row runs with DEXRAG_ROWNUM=1, every other row with it unset (cand2); W1
        off and W2 on in both, whatever the caller's environment holds."""
        sealed = self.root / "sealed"
        _r, env = self.run3("dev_rowq:dev_rowq.json:,dev_rowq_rn:dev_rowq.json::rn", FLOW1_RUN3="1")
        self.assertEqual(env, [f"{sealed}/dev_rowq.json ROWNUM=unset ROWPRINT=unset ONESERIES=1",
                               f"{sealed}/dev_rowq.json ROWNUM=1 ROWPRINT=unset ONESERIES=1"], self.log())
        self.assertIn("cap 240 min", self.log())

    @linux_host
    def test_run3_probes_the_c_schema_once_before_the_rows_and_a_failed_probe_stops_the_host(self):
        """PM round 3 (4): one fact request with fact_schema() (anyOf) before the 729 rows, with C on; an HTTP error or a
        reply outside the schema (probe exit != 0) refuses the session: no row runs, DONE says 1, the host shuts down."""
        rows = "dev_rowq_rn:dev_rowq.json::rn"
        (self.root / "probe.log").unlink(missing_ok=True)
        _r, env = self.run3(rows, FLOW1_RUN3="1")
        probe = (self.root / "probe.log").read_text().splitlines()
        self.assertEqual(len(probe), 1, self.log())
        self.assertTrue(probe[0].startswith("probe ROWNUM=1 "), probe)
        self.assertIn("--model", probe[0])
        c = calls(self.d)
        self.assertLess(next(i for i, x in enumerate(c) if "run3/probe.py" in x), next(i for i, x in enumerate(c) if "matrix.py run" in x))
        self.assertEqual(len(env), 1)
        r, env = self.run3(rows, FLOW1_RUN3="1", PROBE_RC="1")
        self.assertEqual(r.returncode, 1)
        c = calls(self.d)
        self.assertEqual(env, [])
        self.assertFalse([x for x in c if "matrix.py run" in x or "s5.py" in x])
        self.assertEqual((c[-1], self.done()["exit_status"]), ("sudo shutdown -h now", 1))
        self.assertIn("refused: run3 probe", self.log())
        (self.root / "probe.log").unlink(missing_ok=True)
        self.run3("dev_rowq:dev_rowq.json:")  # run 2: no probe
        self.assertFalse((self.root / "probe.log").exists())

    def e2e(self, kind="dev", **env):
        real = f"qwen3.8-27b-int4 RedHatAI/Qwen3.8-27B-INT4 {'c' * 40} 0.62 24576 8 --language-model-only --kv-cache-dtype bfloat16"
        session = self.d / "engine" / "eval" / "g5" / "session.py"
        session.parent.mkdir(parents=True, exist_ok=True)
        if not session.exists():
            session.symlink_to(REPO / "eval" / "g5" / "session.py")
        for k in [k for k in self.env if k.startswith("DEXRAG_")]:
            del self.env[k]
        last = "g5_facts:g5_facts.json:" if kind == "g5" else "e2e:e2e.json:"
        switches = {"DEXRAG_EVCTX": "1", "DEXRAG_EVQUOTE": "1", "DEXRAG_HR": "1", "DEXRAG_DEVICE": "cuda"}
        env = {"FLOW1_FLOW": "1", "FLOW1_GATE2": "1", "FLOW1_E2E": kind, "FLOW1_ROWS": f"preflight:preflight.json:,{last}",
               "MODEL_LINE": real, "PARITY_REAL": "1"} | switches | env
        r = self.job("21:00", "240", **{k: v for k, v in env.items() if v is not None})
        c = calls(self.d)
        return r, c, [x.split("--out ")[1].split()[0].rsplit("/", 1)[1] for x in c if "matrix.py run" in x]

    @linux_host
    def test_e2e_runs_the_preflight_then_the_sample_then_s5_and_g5_runs_no_s5(self):
        r, c, rows = self.e2e()
        self.assertEqual((r.returncode, rows), (0, ["preflight", "e2e"]), self.log())
        at = lambda what: next(i for i, x in enumerate(c) if what in x and not x.startswith("setsid"))
        order = [at("session.py parity"), at("urlopen"), at("matrix.py run"), at("session.py preflight"),
                 at("session.py latency"), at("s5.py run"), at("shutdown")]
        self.assertEqual(order, sorted(order))
        self.assertIn("--single-user 4", c[at("s5.py run")])
        self.assertTrue((self.out / "gpumem").is_dir())
        shutil.rmtree(self.out)
        r, c, rows = self.e2e("g5")
        self.assertEqual((r.returncode, rows), (0, ["preflight", "g5_facts"]), self.log())
        self.assertFalse([x for x in c if "s5.py" in x])
        self.assertLess(next(i for i, x in enumerate(c) if "matrix.py sets" in x), next(i for i, x in enumerate(c) if "urlopen" in x))
        self.assertEqual(c[-1], "sudo shutdown -h now")

    SERVED = {  # fp8: as cc84c7d started it (the host's vllm.log of 2026-12-19: gpu_memory_utilization 0.7406)
        "qwen3.8-27b-fp8": "Qwen/Qwen3.8-27B-FP8 --revision c3a462cc3d38cf351f3b26cbd763469eeb74ef81 --tokenizer-revision "
                           "c3a462cc3d38cf351f3b26cbd763469eeb74ef81 --seed 0 --generation-config vllm --port 8000 --max-model-len 24576 "
                           "--max-num-seqs 8 --gpu-memory-utilization 0.7406 --language-model-only",
        "qwen3.8-27b-int4": "RedHatAI/Qwen3.8-27B-INT4 --revision 23af0959d2c3a48290e57392f450dfcdce98246f --tokenizer-revision "
                            "23af0959d2c3a48290e57392f450dfcdce98246f --seed 0 --generation-config vllm --port 8000 --max-model-len 24576 "
                            "--max-num-seqs 8 --gpu-memory-utilization 0.6252 --language-model-only --kv-cache-dtype bfloat16"}

    @linux_host
    def test_e2e_and_g5_start_vllm_with_the_arguments_of_the_service_model(self):
        """The model settings read for real from llm1_host.py and deploy/config.py; changing SERVICE_MODEL alone is the rollback."""
        engine = self.d / "engine"
        (engine / "llm1_host.py").symlink_to(REPO / "llm1_host.py")
        (engine / "deploy").mkdir()
        (engine / "deploy" / "__init__.py").touch()
        (self.d / "torch.py").write_text("class cuda:\n    mem_get_info = staticmethod(lambda: (45456 * 2**20, 45456 * 2**20))\n")
        stubs(self.d, setsid='for a in "$@"; do echo "$a" >> "$FLOW1_ROOT/argv"; done\n' + VLLM)
        text = (REPO / "deploy" / "config.py").read_text()
        line = 'SERVICE_MODEL = "qwen3.8-27b-int4"\n'
        self.assertEqual(text.count(line), 1)
        for name, want in self.SERVED.items():
            (engine / "deploy" / "config.py").write_text(text.replace(line, f'SERVICE_MODEL = "{name}"\n'))
            for kind in ("dev", "g5"):
                with self.subTest(name=name, kind=kind):
                    shutil.rmtree(self.out, ignore_errors=True)
                    (self.root / "argv").unlink(missing_ok=True)
                    # the parity check itself reads the repository's config: not this test's subject
                    self.e2e(kind, MODEL_REAL=str(self.d), PARITY_REAL="")
                    self.assertEqual((self.root / "argv").read_text().split("\n"),
                                     ["/home/ubuntu/rag/.venv-llm/bin/vllm", "serve", *want.split(" "), ""], self.log())

    @linux_host
    def test_e2e_g5_every_refusal_sends_no_further_question_and_shuts_down(self):
        line = "qwen3.6-27b-int4 Lorbus/Qwen3.6-27B-int4-AutoRound r 0.73 24576 8 --language-model-only"
        for kind in ("dev", "g5"):
            for kw, why, ran in (({"MODEL_LINE": line}, "is not the T48 service", []),  # another model than the service's
                                 ({"DEXRAG_EVQUOTE": None}, "is not the T48 service", []),  # one switch missing
                                 ({"DEXRAG_HR": None}, "is not the T48 service", []),
                                 ({"DEXRAG_ROWPRINT": "1"}, "is not the T48 service", []),  # one the service does not set
                                 ({"READY_RC": "1"}, "vLLM was not ready", []),
                                 ({"PREFLIGHT_RC": "1"}, "the preflight lines do not hold", ["preflight"])):
                if kind == "dev" and "PREFLIGHT_RC" in kw:
                    continue  # development questions only: see the next test
                with self.subTest(kind=kind, kw=kw):
                    shutil.rmtree(self.out, ignore_errors=True)
                    r, c, rows = self.e2e(kind, **kw)
                    self.assertEqual((r.returncode, rows), (1, ran), self.log())
                    self.assertIn(why, self.log())
                    self.assertEqual(c[-1], "sudo shutdown -h now")
                    if "T48" in why:
                        self.assertFalse([x for x in c if x.startswith("setsid")])  # vLLM is not even started

    @linux_host
    def test_e2e_goes_on_after_a_failed_preflight(self):
        r, _c, rows = self.e2e(PREFLIGHT_RC="1")
        self.assertEqual((r.returncode, rows), (0, ["preflight", "e2e"]), self.log())
        self.assertIn("the lines do not hold", self.log())

    @linux_host
    def test_an_earlier_boots_preflight_is_put_aside(self):
        for kind in ("dev", "g5"):
            shutil.rmtree(self.out, ignore_errors=True)
            old = self.out / "preflight" / "matrix.jsonl"
            old.parent.mkdir(parents=True)
            old.write_text("old\n")
            r, _c, rows = self.e2e(kind)
            self.assertEqual((r.returncode, rows[0]), (0, "preflight"), self.log())
            self.assertFalse(old.exists() and old.read_text().startswith("old"))

    @linux_host
    def test_rn_rows_and_cap_240_are_run3_only(self):
        _r, env = self.run3("dev_rowq_rn:dev_rowq.json::rn", "21:00", "235")
        self.assertEqual(env, [])
        self.assertIn("gate2 dev_rowq_rn: mode rn is for GPU run 3 only, not started", self.log())
        _r, env = self.run3("dev_rowq:dev_rowq.json:", "21:00", "240")
        self.assertIn("cap is 10 to 235", self.log())

    RUN1_ROWS = ("dev:::s1,dev_table:dev_table.json::s1,sib2_off:dev_sibling2.json::,"
                 "cpu_ret_t32:cpu_ret.json::t32rr,cpu_ret_t24:cpu_ret.json::t24")

    def run1(self, *args, now=(14, 0), **env):
        (self.root / "rowenv.log").unlink(missing_ok=True)
        r = self.job(*(args or ("21:00", "270")), now=now, FLOW1_FLOW="1", FLOW1_GATE2="1", FLOW1_RUN1="1",
                     FLOW1_ROWS=env.pop("ROWS", self.RUN1_ROWS), **env)
        f = self.root / "rowenv.log"
        return r, (f.read_text().splitlines() if f.exists() else [])

    @linux_host
    def test_run1_s1_rows_get_the_switch_and_tier_rows_restart_vllm_with_their_pool_and_cpu_retrieval(self):
        r, env = self.run1(FLOW1_TIER_NEED_MIN="44")
        self.assertEqual(r.returncode, 0, self.log())
        sealed = self.root / "sealed"
        self.assertEqual(env, ["--flow S1=1 ENC= RR=", f"{sealed}/dev_table.json S1=1 ENC= RR=",
                               f"{sealed}/dev_sibling2.json S1=0 ENC= RR=", f"{sealed}/cpu_ret.json S1=0 ENC=cpu RR=cuda",
                               f"{sealed}/cpu_ret.json S1=0 ENC=cpu RR=cuda"])
        c = calls(self.d)
        vllm = [x for x in c if x.startswith("setsid")]
        self.assertEqual([x.split("--gpu-memory-utilization ")[1] for x in vllm],
                         ["0.61 --language-model-only", "0.4712 --language-model-only", "0.4712 --language-model-only"])
        self.assertTrue(all("--max-model-len 24576 --max-num-seqs 8" in x for x in vllm))  # only the pool changes
        pools = [x for x in c if "matrix.py pool" in x]
        self.assertEqual([x.split("pool ")[1] for x in pools],
                         [f"--tier 32 --rr-on-card --engine {self.d}/engine", f"--tier 24 --engine {self.d}/engine"])
        # the earlier vLLM is stopped (TERM, 10 s, KILL) before each restart: the pool, then 'sleep 10', then setsid
        order = [x for x in c if x.startswith(("setsid", "sleep 10")) or "matrix.py pool" in x]
        self.assertEqual([("pool" if "pool" in x else x.split()[0]) for x in order][:7],
                         ["setsid", "pool", "sleep", "setsid", "pool", "sleep", "setsid"])
        for name, tier in (("cpu_ret_t32", 32), ("cpu_ret_t24", 24)):
            t = json.loads((self.out / name / "tier.json").read_text())
            self.assertEqual((t["tier"], t["rr_on_card"], t["util"], t["pool_gib"], t["loaded"]),
                             (tier, tier == 32, 0.4712, 21.85, True))
        self.assertIn("gate2 cpu_ret_t32: vLLM at tier 32 (reranker on the card), util 0.4712, pool 21.85 GiB, ready", self.log())
        self.assertEqual(c[-1], "sudo shutdown -h now")

    @linux_host
    def test_run1_a_tier_vllm_cannot_load_in_is_recorded_and_the_job_goes_on(self):
        r, env = self.run1(READY_FAIL_FROM="2", FLOW1_TIER_NEED_MIN="44")  # the first restart (tier 32) never answers
        self.assertEqual((r.returncode, self.done()["exit_status"]), (0, 0), self.log())
        t = json.loads((self.out / "cpu_ret_t32" / "tier.json").read_text())
        self.assertEqual((t["loaded"], t["tier"]), (False, 32))
        self.assertIn("vLLM was not ready", t["why"])
        self.assertIn("gate2 cpu_ret_t32: did not load: vLLM at tier 32", self.log())
        # R3 ran no matrix; R4 was tried (it fails too here: every later start never answers)
        self.assertEqual(len([x for x in calls(self.d) if x.startswith("setsid")]), 3)
        self.assertEqual(len(env), 3)
        self.assertEqual(calls(self.d)[-1], "sudo shutdown -h now")

    @linux_host
    def test_run1_tier_rows_start_only_with_their_estimate_left_r4_cut_first(self):
        # 14:00 + cap 270 min; the stub rows take no time, so set the time left through the deadline
        r, env = self.run1("16:00", "270", now=(14, 0), FLOW1_TIER_NEED_MIN="130")  # 120 min left: no tier row
        self.assertEqual(r.returncode, 0, self.log())
        self.assertEqual(len(env), 3)
        self.assertIn("gate2 cpu_ret_t32: ", self.log())
        self.assertIn("< 130 min, not started", self.log())
        self.assertEqual(len([x for x in calls(self.d) if x.startswith("setsid")]), 1)
        r, env = self.run1("16:00", "270", now=(14, 0), FLOW1_TIER_NEED_MIN="110", ROWS="cpu_ret_t32:cpu_ret.json::t32rr,"
                           "cpu_ret_t24:cpu_ret.json::t24")
        self.assertEqual(len(env), 2, self.log())  # each row's restart moves the clock by 10 s only: both start

    @linux_host
    def test_gate3_a_start_after_2230_runs_to_the_next_days_deadline_and_the_finish_still_waits_for_the_watcher(self):
        r = self.job("21:00", "180", now=(22, 40), FLOW1_GATE3="1", FLOW1_FLOW="1", FLOW1_GATE2="1",
                     FLOW1_ROWS="g3_facts:g3_facts.json:,old_off:old.json:")
        self.assertEqual(r.returncode, 0, self.log())
        self.assertIn("hard stop in 10800s", self.log())  # the cap, not the 21:00 behind the clock
        env = (self.root / "rowenv.log").read_text().splitlines()
        self.assertEqual(env, [f"{self.root}/sealed/g3_facts.json S1= ENC= RR=", f"{self.root}/sealed/old.json S1= ENC= RR="])
        self.assertIn("sleep 150", calls(self.d))  # after 22:30: the watcher gets its two rounds
        self.assertEqual(calls(self.d)[-1], "sudo shutdown -h now")
        for now, env in (((22, 40), {}), ((22, 10), {"FLOW1_GATE3": "1"}), ((21, 45), {"FLOW1_GATE3": "1"})):
            with self.subTest(now=now, env=env):  # other modes, and gate3 inside 21:30-22:30: refused
                r = self.job("21:00", "180", now=now, **env)
                self.assertIn("refused: less than 10 min before the 21:00 deadline", self.log())
                self.assertFalse([x for x in calls(self.d) if "matrix.py run" in x])
                self.assertEqual(calls(self.d)[-1], "sudo shutdown -h now")

    @linux_host
    def test_gate3_and_gate4_jobs_collect_this_boots_gpu_memory_log_and_other_modes_do_not(self):
        """PLAN 九-8 (review 2026-12-16-gate4-prep): --gate3 / --gate4 send FLOW1_GATE3=1; the finish copies gpumem_*.csv."""
        src = self.d / "home"
        src.mkdir()
        (src / "gpumem_20261216.csv").write_text("t,used\n")
        rows = "g4_facts:g4_facts.json:,g3_facts:g3_facts.json:,old_off:old.json:"
        r = self.job("21:00", "210", now=(14, 0), FLOW1_FINAL1="1", FLOW1_GATE3="1", FLOW1_FLOW="1", FLOW1_GATE2="1",
                     FLOW1_ROWS=rows, FLOW1_GPUMEM_SRC=str(src))
        self.assertEqual(r.returncode, 0, self.log())
        self.assertEqual((self.out / "gpumem" / "gpumem_20261216.csv").read_text(), "t,used\n")
        self.assertEqual(calls(self.d)[-1], "sudo shutdown -h now")
        shutil.rmtree(self.out / "gpumem")
        r = self.job("21:00", "210", now=(14, 0), FLOW1_FINAL1="1", FLOW1_FLOW="1", FLOW1_GATE2="1", FLOW1_ROWS=rows,
                     FLOW1_GPUMEM_SRC=str(src))  # --final1: no copy
        self.assertEqual(r.returncode, 0, self.log())
        self.assertFalse((self.out / "gpumem").exists())

    @linux_host
    def test_run1_modes_need_flow1_run1_and_a_known_mode_and_the_cap_goes_to_300_only_there(self):
        r = self.job("21:00", "195", FLOW1_FLOW="1", FLOW1_GATE2="1", FLOW1_ROWS="dev:::s1,x:x.json::t32rr")
        self.assertEqual(r.returncode, 0, self.log())
        self.assertFalse([x for x in calls(self.d) if "matrix.py run" in x])
        self.assertIn("gate2 dev: mode s1 is for GPU run 1 only, not started", self.log())
        r, env = self.run1(ROWS="a:a.json::t48,b:b.json::s2")
        self.assertEqual(env, [])
        self.assertIn("gate2 a: unknown mode t48, not started", self.log())
        r, env = self.run1(ROWS="a:a.json::t32", POOL_LINE="nan GiB")
        self.assertEqual(env, [])
        self.assertIn("gate2 a: the pool of tier 32 is not a fraction (nan GiB), not started", self.log())
        r = self.job("21:15", "241", FLOW1_FINAL1="1")
        self.assertIn("cap is 10 to 240", self.log())
        r, _ = self.run1("21:00", "301")
        self.assertEqual(r.returncode, 1)
        self.assertIn("cap is 10 to 300", self.log())
        r, env = self.run1("21:00", "300", ROWS="dev:::s1")
        self.assertEqual((r.returncode, env), (0, ["--flow S1=1 ENC= RR="]))

    @linux_host
    def test_refusals_write_done_and_shut_down_and_the_early_ones_leave_the_demo_alone(self):
        for args, kw, msg in ((("21:20",), {}, "21:15 at the latest"), (("9:15",), {}, "21:15 at the latest"),
                              (("21:15", "5"), {}, "cap is 10 to 195"), (("21:15", "x"), {}, "cap is 10 to 195"),
                              ((), {"now": (21, 6)}, "less than 10 min before the 21:15 deadline"),
                              ((), {"now": (23, 0)}, "less than 10 min"), ((), {"cwd": self.d}, "run from the unpacked job archive"),
                              ((), {"VERIFY_RC": "1"}, "not the packed commit")):
            with self.subTest(msg=msg, args=args):
                r = self.job(*args, **kw)
                self.assertEqual(r.returncode, 1)
                c = calls(self.d)
                self.assertFalse([x for x in c if "systemctl" in x or "setsid" in x or "matrix.py run" in x])
                self.assertEqual(c[-1], "sudo shutdown -h now")
                self.assertTrue(c[-2].startswith("sleep "))
                self.assertEqual(self.done()["exit_status"], 1)
                self.assertIn(msg, self.log())
        for args, kw, msg in (((), {"STOP_RC": "1"}, "dexmart-demo did not stop"),
                              ((), {"MODEL_RC": "1"}, "model settings could not be read"),
                              ((), {"MODEL_LINE": ""}, "model settings are incomplete"),
                              ((), {"READY_RC": "1", "VLLM_EXITS": "1"}, "vLLM exited before it was ready"),
                              (("21:15", "10"), {"READY_ADVANCE": "400"}, "less than 5 min left after the model load")):
            with self.subTest(msg=msg):
                stubs(self.d, setsid="exit 0" if kw.pop("VLLM_EXITS", "") else VLLM, systemctl="exit 0")  # the unit exists
                r = self.job(*args, **kw)
                self.assertEqual(r.returncode, 1)
                c = calls(self.d)
                self.assertFalse([x for x in c if "matrix.py run" in x])
                self.assertEqual((c[-1], self.done()["exit_status"]), ("sudo shutdown -h now", 1))
                self.assertIn(msg, self.log())

    @linux_host
    def test_fix3_the_wait_for_vllm_ends_five_minutes_before_the_hard_stop(self):
        # vLLM hangs while loading (alive, connection refused): 10 min plan -> the wait may last 5 min, not 180 tries
        r = self.job("21:15", "10", READY_RC="1")
        self.assertEqual((r.returncode, calls(self.d)[-1]), (1, "sudo shutdown -h now"))
        self.assertEqual(calls(self.d).count("sleep 5"), 60)
        self.assertIn("vLLM was not ready 5 min before the hard stop", self.log())
        self.assertFalse([x for x in calls(self.d) if "matrix.py run" in x])
        # the port is bound but silent: each try costs its 10 s as well; the wait still ends at the same time
        r = self.job("21:15", "10", now=(21, 5), READY_RC="1", READY_ADVANCE="10")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(calls(self.d).count("sleep 5"), 20)
        self.assertIn("vLLM was not ready 5 min before the hard stop", self.log().splitlines()[-2])
        ended = dt.datetime.fromisoformat(self.done()["ended_taiwan"]).replace(tzinfo=TW)
        self.assertLess(ended.timestamp() + 150, tw(21, 30))  # DONE, the watcher wait, and the shutdown before 21:30

    @linux_host
    def test_fix3_a_foreign_service_on_the_port_does_not_pass_for_the_vllm_this_job_started(self):
        pid = self.d / "vllm.pid"
        stubs(self.d, setsid=f'echo $$ > "{pid}"; exit 1')  # this job's vLLM dies at once (the port is taken)
        r = self.job(WAIT_GONE=str(pid))  # ... and something else answers /v1/models
        self.assertEqual((r.returncode, calls(self.d)[-1]), (1, "sudo shutdown -h now"))
        self.assertIn("port 8000 answers but the vLLM this job started is not running", self.log())
        self.assertFalse([x for x in calls(self.d) if "matrix.py run" in x])  # nothing was measured on the foreign service
        self.assertEqual(self.done()["exit_status"], 1)

    @linux_host
    def test_fix9_times_do_not_depend_on_tzdata(self):
        for zone in ("UTC", "Asia/Taipei"):
            r = self.job(now=(20, 0), TZ=zone, NO_TZDATA="1")
            self.assertEqual(r.returncode, 0, r.stderr)
            run = [x for x in calls(self.d) if "matrix.py run" in x][0]
            self.assertIn(" 4500s ", run)  # 21:15 - 20:00 Taiwan; read as UTC it would be the full 11700 s cap
            self.assertTrue(self.done()["ended_taiwan"].startswith("2026-11-11T20:0"), self.done())
            self.assertRegex(self.log().splitlines()[0], r"^20:00:00 start: ")
            self.job(now=(21, 29, 0), TZ=zone, NO_TZDATA="1")
            self.assertEqual(calls(self.d)[-2:], ["sleep 60", "sudo shutdown -h now"])
            (self.out / "job.log").unlink()
        self.assertNotIn("Asia/Taipei", (REPO / "gpu_flow1.sh").read_text())

    @linux_host
    def test_nothing_runs_past_21_30(self):
        for now, wait in (((21, 29, 0), "sleep 60"), ((21, 40), "sleep 0"), ((21, 20), "sleep 150")):
            self.job(now=now)  # refused: the deadline has passed
            self.assertEqual(calls(self.d)[-2:], [wait, "sudo shutdown -h now"])
        # the latest start that runs: hard stop 21:15, kill grace 60 s, vLLM 10 s, summary and pack 130 s each, 150 s wait
        self.assertLess(tw(21, 15) + 60 + 10 + 130 + 130 + 150, tw(21, 30))

    @linux_host
    def test_data1_refuses_a_vector_cache_already_in_the_engine_index_and_logs_the_encode_once(self):
        """Data-Fix-1 (FLOW1_DATA1): the first row must encode every chunk anew; other sessions are unchanged."""
        ix = self.d / "engine" / "index_mvp3"
        ix.mkdir()
        (ix / "chunks.jsonl").write_text("{}\n{}\n{}\n")
        rows = "dev::,dev_table:dev_table.json:"
        r = self.job("21:00", "150", FLOW1_FLOW="1", FLOW1_GATE2="1", FLOW1_ROWS=rows, FLOW1_DATA1="1")
        self.assertEqual(r.returncode, 0, r.stderr)
        runs = [x for x in calls(self.d) if "eval/flow1/matrix.py run" in x]
        self.assertEqual([x.split("--out ")[1].split()[0] for x in runs], [f"{self.out}/dev", f"{self.out}/dev_table"])
        self.assertTrue(runs[1].endswith(f"--flow --sets {self.root}/sealed/dev_table.json"), runs[1])
        self.assertIn("Data-Fix-1: 3 chunks, no vector cache: the first row encodes them all", self.log())
        self.assertEqual(self.log().count("Data-Fix-1: vector cache after row dev: not written"), 1)
        (ix / "demo_m3_chunks.pt").write_text("old")
        r = self.job("21:00", "150", FLOW1_FLOW="1", FLOW1_GATE2="1", FLOW1_ROWS=rows, FLOW1_DATA1="1")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.done()["exit_status"], 1)
        self.assertIn("refused: Data-Fix-1: a chunk vector cache is already in the engine index", self.log())
        c = calls(self.d)
        self.assertFalse([x for x in c if "matrix.py run" in x or "systemctl" in x or x.startswith("setsid")])
        self.assertEqual(c[-1], "sudo shutdown -h now")
        r = self.job("21:00", "150", FLOW1_FLOW="1", FLOW1_GATE2="1", FLOW1_ROWS=rows)  # without FLOW1_DATA1: as before
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len([x for x in calls(self.d) if "eval/flow1/matrix.py run" in x]), 2)

    @linux_host
    def test_data1_job_refuses_a_hard_stop_below_the_estimate_and_a_bad_deadline(self):
        for args, env in ((("21:00", "150"), {"FLOW1_NEED_MIN": "97"}), (("20:99", "150"), {})):
            with self.subTest(args=args):
                r = self.job(*args, now=(20, 0), FLOW1_FLOW="1", FLOW1_GATE2="1", FLOW1_ROWS="dev::", **env)
                self.assertEqual((r.returncode, self.done()["exit_status"]), (1, 1))
                c = calls(self.d)
                self.assertFalse([x for x in c if "matrix.py run" in x or x.startswith("setsid")])
                self.assertEqual(c[-1], "sudo shutdown -h now")
        self.assertIn("refused: hard stop 3600s < the estimate of 97 min", (self.out / "job.log").read_text())
        r = self.job("21:00", "150", now=(19, 0), FLOW1_FLOW="1", FLOW1_GATE2="1", FLOW1_ROWS="dev::", FLOW1_NEED_MIN="97")
        self.assertEqual(r.returncode, 0, r.stderr)

    @linux_host
    def test_a_failed_or_killed_run_and_failed_packing_still_end_in_done_and_shutdown(self):
        r = self.job(RUN_RC="124")  # timeout's status when the hard stop ends the run
        self.assertEqual((r.returncode, self.done()["exit_status"], calls(self.d)[-1]), (124, 124, "sudo shutdown -h now"))
        self.assertTrue((self.out / "summary.json").exists())  # written by finish when the run could not
        self.assertIn("finish: exit status 124", self.log())
        (self.out / "flow1_result.tgz").unlink()
        (self.out / "summary.json").unlink()
        r = self.job(TAR_RC="2", SUMMARY_RC="1")
        self.assertEqual((r.returncode, self.done()["exit_status"], calls(self.d)[-1]), (0, 0, "sudo shutdown -h now"))
        self.assertEqual([p.name for p in self.root.rglob("flow1_result*")], [])  # no empty or half archive is left
        self.assertIn("flow1_result.tgz not written", self.log())
        self.assertIn("summary.json not written", self.log())

    @linux_host
    def test_a_second_start_leaves_the_running_job_alone(self):
        (self.out / "log").mkdir(parents=True)
        fd = os.open(self.out / "job.lock", os.O_CREAT | os.O_WRONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            for args in ((), ("25:99",)):  # the lock is checked before anything else can refuse
                r = self.job(*args)
                self.assertEqual(r.returncode, 1)
                self.assertEqual(calls(self.d), [])  # no DEMO stop, no shutdown under the running job
                self.assertFalse((self.out / "DONE").exists())
                self.assertIn("a job is already running", self.log())
        finally:
            os.close(fd)

    @linux_host
    def test_a_rerun_after_a_reboot_starts_everything_again_and_appends(self):
        self.job()
        first = self.done()["session"]
        r = self.job(now=(19, 0))
        self.assertEqual(r.returncode, 0, r.stderr)
        c = calls(self.d)
        for part in ("matrix.py verify", "systemctl stop dexmart-demo", "vllm serve", "matrix.py run"):
            self.assertEqual(len([x for x in c if part in x]), 1, part)
        self.assertNotEqual(self.done()["session"], first)
        self.assertEqual(self.done()["session"], (self.out / "STARTED").read_text().strip())
        self.assertEqual(len((self.out / "matrix.jsonl").read_text().splitlines()), 2)  # appended, never truncated

    @linux_host
    def test_vllm_and_its_children_are_killed_as_a_group(self):
        pids = self.d / "pids"
        setsid = f'echo $$ > "{pids}"; exec /usr/bin/setsid /bin/bash -c \'/usr/bin/sleep 300 & echo $! >> "{pids}"; wait\''
        stubs(self.d, setsid=setsid)
        try:
            r = self.job(RUN_RC="1", WAIT_FOR=str(pids))  # "ready" once vLLM and its worker are up
            self.assertEqual((r.returncode, calls(self.d)[-1]), (1, "sudo shutdown -h now"))
            parent, child = (int(x) for x in pids.read_text().split())
            self.assertTrue(gone(parent) and gone(child))
        finally:
            for pid in pids.read_text().split() if pids.exists() else ():
                try:
                    os.kill(int(pid), signal.SIGKILL)
                except OSError:
                    pass


PACK = r'''case "$*" in
  *"matrix.py pack"*) [ "${PACK_RC:-0}" = 0 ] || exit "$PACK_RC"; echo tgz > "$FLOW1_TMP/flow1_job.tgz"
    printf '{\n "commit": "%s"\n}\n' "${FAKE_COMMIT-0123456789abcdef0123456789abcdef01234567}" > "$FLOW1_TMP/flow1_job.manifest.json"; exit 0;;
esac
exec /usr/bin/python3 "$@"'''
SSH = 'n=$(grep -c "^ssh " "$STUB_LOG"); if [ "$n" = 1 ]; then exit "${SSH1_RC:-0}"; fi; exit "${SSH2_RC:-0}"'


class TestLauncher(unittest.TestCase):
    """flow1_launch.sh itself: local checks, read-only host check, upload, and only then anything on the host."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.env = os.environ | stubs(self.d, ssh=SSH, scp='exit "${SCP_RC:-0}"', setsid="", date=DATE, python3=PACK) | {
            "FLOW1_TMP": str(self.d / "tmp"), "FAKE_NOW_FILE": str(self.d / "now")}

    def tearDown(self):
        shutil.rmtree(self.d)

    def launch(self, *args, now=(17, 0), **env):
        (self.d / "stub.log").unlink(missing_ok=True)
        (self.d / "now").write_text(str(tw(*now)))
        r = subprocess.run(["bash", str(REPO / "flow1_launch.sh"), *args], env=self.env | env, capture_output=True, text=True,
                           timeout=60)
        if r.returncode == 0:
            for _ in range(50):  # the watcher is started in the background
                if [x for x in calls(self.d) if x.startswith("setsid")]:
                    break
                time.sleep(0.1)
        return r, calls(self.d, skip=("date", "python3"))

    @linux_host
    def test_refused_when_the_plan_does_not_fit_before_21_30_unless_a_shorter_plan_is_given(self):
        r, c = self.launch(now=(18, 1))  # 209 min left; the full plan needs 3 h 30 min
        self.assertEqual((r.returncode, c), (1, []))
        self.assertIn("209 min left before 21:30 Taiwan; a 195 min plan needs 210", r.stdout)
        self.assertFalse((self.d / "tmp").exists())  # refused before the pack
        r, c = self.launch(now=(18, 0))
        self.assertEqual((r.returncode, len(c)), (0, 4), r.stderr)
        r, c = self.launch("21:15", "120", now=(19, 16))  # 134 min left, the 120 min plan needs 135
        self.assertEqual((r.returncode, c), (1, []))
        r, c = self.launch("21:15", "120", now=(19, 15))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("bash gpu_flow1.sh '21:15' '120' ", c[2])
        r, c = self.launch("--check", "60", now=(20, 0))
        self.assertEqual((r.returncode, c), (0, []))  # --check: no host contact

    @linux_host
    def test_fix9_the_launch_rule_does_not_depend_on_tzdata(self):
        r, c = self.launch(now=(18, 1), NO_TZDATA="1")  # read as UTC it would be 10:01 and the launch would go ahead
        self.assertEqual((r.returncode, c), (1, []))
        self.assertIn("209 min left before 21:30 Taiwan", r.stdout)

    @linux_host
    def test_bad_arguments_and_a_failed_pack_never_reach_the_host(self):
        for args, kw, rc in ((("21:30",), {}, 2), (("21:15", "500"), {}, 2), (("21:15", "195", "a;reboot"), {}, 2),
                             ((), {"PACK_RC": "1"}, 1), ((), {"FAKE_COMMIT": ""}, 1)):
            with self.subTest(args=args, kw=kw):
                r, c = self.launch(*args, **kw)
                self.assertEqual((r.returncode, c), (rc, []))

    @linux_host
    def test_nothing_changes_on_the_host_until_the_checks_and_the_upload_succeeded(self):
        r, c = self.launch(SSH1_RC="1")
        self.assertEqual((r.returncode, [x.split()[0] for x in c]), (1, ["ssh"]))  # nothing uploaded, nothing started
        self.assertIn("nothing changed on the host", r.stdout)
        for word in ("mkdir", "rm ", "tar ", "gpu_flow1.sh", "systemctl", ">"):
            self.assertNotIn(word, c[0])  # the first contact only reads
        r, c = self.launch(SCP_RC="1")
        self.assertEqual((r.returncode, [x.split()[0] for x in c]), (1, ["ssh", "scp"]))  # nothing unpacked, no job, no watcher
        r, c = self.launch(SSH2_RC="1")
        self.assertEqual((r.returncode, [x.split()[0] for x in c]), (1, ["ssh", "scp", "ssh"]))  # no watcher for a job that did not start

    @linux_host
    def test_the_job_is_unpacked_checked_and_started_last_and_the_demo_is_never_touched_here(self):
        r, c = self.launch("21:15", "195", "mvp3_gpu.py", "demo_switch.py")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([x.split()[0] for x in c], ["ssh", "scp", "ssh", "setsid"])
        self.assertTrue(c[1].endswith(f"{self.d}/tmp/flow1_job.tgz ubuntu@127.0.0.1:/home/ubuntu/flow1_job.tgz"))
        start = c[2]
        order = ["set -e;", "flock -n out/job.lock true", "rm -rf job", "tar xzf /home/ubuntu/flow1_job.tgz -C job",
                 'grep -q \'"commit": "0123456789abcdef0123456789abcdef01234567"\' job/flow1_manifest.json',
                 "setsid nohup bash gpu_flow1.sh '21:15' '195' mvp3_gpu.py demo_switch.py </dev/null"]
        self.assertEqual([start.index(x) for x in order], sorted(start.index(x) for x in order))
        self.assertFalse([x for x in c if "dexmart-demo" in x or "shutdown" in x])  # the job does both, under its trap
        self.assertIn("flow1_watch.sh", c[3])


COMMIT = "0123456789abcdef0123456789abcdef01234567"
GIT = r'''case "$1" in
  cat-file) case "$3" in *dev_neg*) [ -n "${GIT_DEV_NEG:-}" ] || exit 128;; esac
    case "$3" in *"${GIT_MISSING:-@none@}"*) exit 128;; esac;;
  status) [ -z "${GIT_DIRTY:-}" ] || echo " M flow.py";;
  rev-parse) echo 0123456789abcdef0123456789abcdef01234567;;
  archive) echo tgz > "$4";;
esac'''
PY_S2 = r'''case "$*" in
  *"matrix.py pack"*) echo tgz > "$FLOW1_TMP/flow1_job.tgz"
    printf '{\n "commit": "0123456789abcdef0123456789abcdef01234567"\n}\n' > "$FLOW1_TMP/flow1_job.manifest.json";;
  *"matrix.py verify"*) exit "${VERIFY_RC:-0}";;
  *"replay.py run"*) exit "${REPLAY_RC:-0}";;
  *) exec /data/Dexmart/rag/.venv/bin/python "$@";;
esac'''
SETSID_ENV = 'echo "env FLOW1_LOCAL=$FLOW1_LOCAL FLOW1_HOST_OUT=$FLOW1_HOST_OUT" >> "$STUB_LOG"'


class TestLauncherS2(unittest.TestCase):
    """flow1s2_launch.sh itself, both sessions: the dev sets and --sealed (invented question files)."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.fact, self.scen = self.d / "sealed" / "mvp10_holdout.jsonl", self.d / "sealed" / "questions.jsonl"
        self.fact.parent.mkdir()
        self.fact.write_text("".join(json.dumps({"id": f"f{i}", "question": "invented fact", "expected_gate": g}) + "\n"
                                     for i, g in enumerate(("PASS", "PASS", "ABSTAIN"))))
        self.scen.write_text(json.dumps({"id": "s1", "question": "invented scenario", "type": "no_data"}) + "\n")
        self.fetch = self.d / "fetch"
        self.env = os.environ | stubs(self.d, ssh=SSH, scp='exit "${SCP_RC:-0}"', setsid=SETSID_ENV, git=GIT, tar="", ln="",
                                      python3=PY_S2, date=DATE) | {
            "FAKE_NOW_FILE": str(self.d / "now"), "FLOW1_TMP": str(self.d / "tmp"), "FLOW1_FACT": str(self.fact),
            "FLOW1_SCENARIO": str(self.scen), "FLOW1_FETCH": str(self.fetch)}

    def tearDown(self):
        shutil.rmtree(self.d)

    def launch(self, *args, now=(17, 0), **env):
        (self.d / "stub.log").unlink(missing_ok=True)
        (self.d / "now").write_text(str(tw(*now)))
        r = subprocess.run(["bash", str(REPO / "flow1s2_launch.sh"), *args], env=self.env | env, capture_output=True,
                           text=True, timeout=60)
        if r.returncode == 0 and "--local" not in args and "--dry-run" not in args:
            for _ in range(50):  # the watcher is started in the background
                if [x for x in calls(self.d) if x.startswith("env ")]:
                    break
                time.sleep(0.1)
        return r, calls(self.d)

    @linux_host
    def test_dev_local_check_is_unchanged_and_never_reads_question_files_or_the_host(self):
        r, c = self.launch("--local")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"flow1s2 local check passed (commit {COMMIT})", r.stdout)
        self.assertFalse([x for x in c if "matrix.py sets" in x or x.split()[0] in ("ssh", "scp", "setsid", "env")])
        self.assertEqual([x.split()[:3] for x in c if x.startswith("py")],
                         [["python3", "eval/flow1/matrix.py", "pack"], ["python3", "eval/flow1/matrix.py", "verify"]])

    @linux_host
    def test_sealed_local_checks_the_question_files_and_prints_counts_only(self):
        r, c = self.launch("--sealed", "--local")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("sealed_fact: 3 questions; {'ABSTAIN': 1, 'PASS': 2}", r.stdout)
        self.assertIn("sealed_scenario: 1 questions; {'no_data': 1}", r.stdout)
        self.assertIn("ids unique across 2 files (4 questions); estimate", r.stdout)
        self.assertIn("flow1s3 local check passed", r.stdout)
        self.assertNotIn("invented", r.stdout + r.stderr)
        self.assertFalse([x for x in c if x.split()[0] in ("ssh", "scp", "env")])
        self.assertEqual(sorted(p.name for p in (self.d / "tmp").iterdir() if p.is_file()),
                         ["engine.tgz", "flow1_job.manifest.json", "flow1_job.tgz", "sets.json", "sets.local.json"])
        self.fact.unlink()
        r, c = self.launch("--sealed", "--local")
        self.assertEqual(r.returncode, 1)
        self.assertIn(f"question file missing: {self.fact}", r.stderr)
        self.assertFalse([x for x in c if "matrix.py pack" in x])  # refused before the pack
        self.fact.write_text("{}\n")
        r, _ = self.launch("--sealed", "--local")
        self.assertIn("line 1 has no id or question", r.stderr)
        self.fact.write_text(json.dumps({"id": "s1", "question": "x", "expected_gate": "PASS"}) + "\n")
        r, _ = self.launch("--sealed", "--local")
        self.assertEqual(r.returncode, 1)
        self.assertIn("not unique across the set files: ['s1']", r.stderr)

    @linux_host
    def test_sealed_launch_refuses_a_cap_below_the_estimate_and_a_dirty_tree_before_the_host(self):
        r, c = self.launch("--sealed", "21:15", "17")  # 4 questions: 4 * 8.5 + 2 * 55 s = 144 s -> 3 min + 15
        self.assertEqual(r.returncode, 1)
        self.assertIn("cap 17 min < estimate 3 + 15 min", r.stderr)
        self.assertFalse([x for x in c if x.split()[0] in ("ssh", "scp") or "matrix.py pack" in x])
        for args, kw, rc in ((("--sealed", "21:30"), {}, 2), (("--sealed", "21:15", "500"), {}, 2), (("21:15", "9"), {}, 2),
                             (("--sealed",), {"GIT_DIRTY": "1"}, 1), ((), {"GIT_DIRTY": "1"}, 1)):
            with self.subTest(args=args, kw=kw):
                r, c = self.launch(*args, **kw)
                self.assertEqual(r.returncode, rc)
                self.assertFalse([x for x in c if x.split()[0] in ("ssh", "scp")])

    @linux_host
    def test_sealed_launch_checks_the_estimate_against_the_hard_stop_not_only_the_cap(self):
        # 4 questions need 18 min; cap 60, but at 20:58 only 17 min are left before 21:15: the job would be cut
        r, c = self.launch("--sealed", "21:15", "60", now=(20, 58))
        self.assertEqual(r.returncode, 1)
        self.assertIn("cap 17 min < estimate 3 + 15 min", r.stderr)
        self.assertIn("17 min = the smaller of cap 60 and the 17 min left before 21:15 Taiwan", r.stdout)
        self.assertFalse([x for x in c if x.split()[0] in ("ssh", "scp") or "matrix.py pack" in x])
        for zone in ("UTC", "Asia/Taipei"):  # one rule on any local clock
            r, _ = self.launch("--sealed", "21:15", "60", now=(20, 57), TZ=zone)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("--cap 18", [x for x in calls(self.d) if "matrix.py sets" in x][0])
        r, c = self.launch("21:15", "150", now=(21, 6))  # the dev session too: less than 10 min left
        self.assertEqual((r.returncode, c), (1, []))
        self.assertIn("9 min left before the 21:15 deadline", r.stdout)

    @linux_host
    def test_sealed_launch_uploads_the_question_files_into_a_closed_folder_and_passes_the_sets_file(self):
        r, c = self.launch("--sealed", "21:15", "60")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([x.split()[0] for x in c if x.split()[0] in ("ssh", "scp", "env")], ["ssh", "scp", "ssh", "env"])
        check, scp, start = (x for x in c if x.split()[0] in ("ssh", "scp"))
        self.assertIn("/home/ubuntu/flow1s3/out/job.lock", check)
        tmp = self.d / "tmp"
        self.assertTrue(scp.endswith(f"{tmp}/flow1_job.tgz {tmp}/engine.tgz {self.fact} {self.scen} {tmp}/sets.json "
                                     "ubuntu@127.0.0.1:/home/ubuntu/"), scp)
        order = ["cd /home/ubuntu/flow1s3;", "flock -n out/job.lock true", "rm -rf job engine", "mkdir -m 700 sealed",
                 "mv /home/ubuntu/mvp10_holdout.jsonl /home/ubuntu/questions.jsonl /home/ubuntu/sets.json sealed/",
                 "chmod 600 sealed/*", "tar xzf /home/ubuntu/flow1_job.tgz -C job", f'grep -q \'"commit": "{COMMIT}"\'',
                 "FLOW1_ROOT=/home/ubuntu/flow1s3 FLOW1_ENGINE=/home/ubuntu/flow1s3/engine FLOW1_FLOW=1 "
                 "FLOW1_SETS=/home/ubuntu/flow1s3/sealed/sets.json setsid nohup bash gpu_flow1.sh '21:15' '60' </dev/null"]
        self.assertEqual([start.index(x) for x in order], sorted(start.index(x) for x in order))
        self.assertEqual(json.loads((tmp / "sets.json").read_text()),
                         [["sealed_fact", "/home/ubuntu/flow1s3/sealed/mvp10_holdout.jsonl"],
                          ["sealed_scenario", "/home/ubuntu/flow1s3/sealed/questions.jsonl"]])
        self.assertIn(f"env FLOW1_LOCAL={self.fetch} FLOW1_HOST_OUT=/home/ubuntu/flow1s3/out", c)
        self.assertEqual(oct(self.fetch.stat().st_mode & 0o777), "0o700")
        self.assertIn(f"watcher log: {self.fetch}/watch.log", r.stdout)
        self.assertFalse([p for p in tmp.rglob("*.jsonl")])  # no question file is staged in /data/tmp
        r, c = self.launch("--sealed", "21:15", "60", SCP_RC="1")
        self.assertEqual((r.returncode, [x.split()[0] for x in c if x.split()[0] in ("ssh", "scp", "env")]), (1, ["ssh", "scp"]))

    @linux_host
    def test_truth1_launch_runs_under_its_own_root_and_carries_a_sealed_input_into_a_closed_folder(self):
        r, c = self.launch("--truth1", "--dry-run")
        self.assertEqual((r.returncode, c), (2, []))  # --truth1 only with --upd1
        r, c = self.launch("--upd1", "--truth1", "--sealed", "--dry-run")
        self.assertEqual((r.returncode, c), (2, []))  # no sealed matrix under the repository's gpu_job/truth1
        r, c = self.launch("--upd1", "--truth1", "--dry-run", TRUTH1_SEALED=str(self.d / "missing.jsonl"))
        self.assertEqual((r.returncode, c), (2, []))
        sealed = self.d / "sealed" / "truth1_input.jsonl"
        sealed.write_text('{"id": "s1"}\n')
        r, c = self.launch("--upd1", "--truth1", "21:15", "150", TRUTH1_SEALED=str(sealed))
        self.assertEqual(r.returncode, 0, r.stderr)
        check, scp, start = (x for x in c if x.split()[0] in ("ssh", "scp"))
        self.assertIn("/home/ubuntu/truth1/out/job.lock", check)
        self.assertIn(f" {sealed} ubuntu@127.0.0.1:/home/ubuntu/", scp)
        order = ["cd /home/ubuntu/truth1;", "mkdir -m 700 sealed", "mv /home/ubuntu/truth1_input.jsonl sealed/truth1_input.jsonl",
                 "chmod 600 sealed/*", "FLOW1_ROOT=/home/ubuntu/truth1 FLOW1_ENGINE=/home/ubuntu/truth1/engine FLOW1_FLOW=1 "
                 "FLOW1_NO_REF=1 FLOW1_TRUTH1=1 setsid nohup bash gpu_flow1.sh '21:15' '150' </dev/null"]
        self.assertEqual([start.index(x) for x in order], sorted(start.index(x) for x in order))
        self.assertIn("env FLOW1_LOCAL=gpu_job/truth1 FLOW1_HOST_OUT=/home/ubuntu/truth1/out", c)
        replays = [x for x in c if "replay.py run" in x]  # the fake replay on the unpacked engine, before the host
        self.assertEqual([x.split("--input ")[1].split()[0] for x in replays],
                         [f"{self.d}/tmp/check/engine/eval/truth1/dev_input.jsonl", str(sealed)])
        self.assertLess(c.index(replays[-1]), c.index(check))
        r, c = self.launch("--upd1", "--truth1", "21:15", "150", REPLAY_RC="1")
        self.assertEqual((r.returncode, [x for x in c if x.split()[0] in ("ssh", "scp")]), (1, []))
        r, c = self.launch("--upd1", "--truth1-only", "21:15", "150")
        self.assertEqual(r.returncode, 0, r.stderr)
        start = [x for x in c if x.split()[0] == "ssh"][-1]
        self.assertIn("FLOW1_NO_REF=1 FLOW1_TRUTH1=only setsid nohup bash gpu_flow1.sh", start)
        self.assertNotIn("sealed", start)

    @linux_host
    def test_dev2_launch_runs_four_dev_sets_then_dev_and_carries_no_sealed_file(self):
        repo = self.d / "repo"
        for d in ("proto", "sel", "overlap"):
            (repo / "eval" / d).mkdir(parents=True)
        (repo / "eval" / "flow1").symlink_to(REPO / "eval" / "flow1")
        (repo / "index_mvp3").mkdir()
        (repo / "index_mvp3" / "chunks.jsonl").write_text("{}\n")
        sets = (("sel", "dev_sel"), ("overlap", "dev_overlap"), ("proto", "dev_proto"), ("proto", "dev_neg"))
        for d, s in sets:
            (repo / "eval" / d / f"{s}.jsonl").write_text(json.dumps({"id": f"{s}-0", "question": "invented", "expected_gate": "PASS"}) + "\n")
        self.fact.unlink()
        self.scen.unlink()
        r, c = self.launch("--upd1", "--dev2", "--dry-run", FLOW1_REPO=str(repo))
        self.assertEqual((r.returncode, c), (2, []))  # --dev2 only after --gpu1
        r, c = self.launch("--upd1", "--gpu1", "--dev2", "21:15", "180", FLOW1_REPO=str(repo), GIT_DEV_NEG="1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        check, scp, start = (x for x in c if x.split()[0] in ("ssh", "scp"))
        self.assertIn("/home/ubuntu/dev2/out/job.lock", check)
        self.assertNotIn("mvp10", start + scp)
        self.assertNotIn("s3b", start)
        self.assertIn("FLOW1_ROWS=dev_sel:dev_sel.json:,dev_overlap:dev_overlap.json:,dev_proto:dev_proto.json:,"
                      "dev_neg:dev_neg.json:,dev:: setsid nohup bash gpu_flow1.sh '21:15' '180'", start)
        self.assertEqual(json.loads((self.d / "tmp" / "sets" / "dev_overlap.json").read_text()),
                         [["dev_overlap", "/home/ubuntu/dev2/engine/eval/overlap/dev_overlap.jsonl"]])
        self.assertIn(f"env FLOW1_LOCAL={self.fetch} FLOW1_HOST_OUT=/home/ubuntu/dev2/out", c)
        for args in (("--upd1", "--gpu1", "--dev2", "--sealed", "21:15", "180"), ("--upd1", "--gate2", "--gpu1", "--dev2", "21:15", "180")):
            r, c = self.launch(*args, FLOW1_REPO=str(repo), GIT_DEV_NEG="1")
            self.assertEqual(r.returncode, 2, r.stdout)
            self.assertFalse([x for x in c if x.split()[0] in ("ssh", "scp")])

    @linux_host
    def test_dev2_launch_refuses_every_sealed_part_before_anything_runs(self):
        sealed = self.d / "sealed" / "truth1_input.jsonl"
        sealed.write_text('{"id": "s1"}\n')
        for args, kw in ((("--upd1", "--gpu1", "--dev2", "--sealed", "21:15", "180"), {}),
                         (("--upd1", "--gate2", "--gpu1", "--dev2", "21:15", "180"), {}),
                         (("--upd1", "--gate2", "--gpu1", "--dev2", "--sealed", "--local"), {}),
                         (("--upd1", "--gpu1", "--dev2", "21:15", "180"), {"TRUTH1_SEALED": str(sealed)})):
            with self.subTest(args=args, kw=kw):
                r, c = self.launch(*args, **kw)
                self.assertEqual((r.returncode, c), (2, []), r.stdout + r.stderr)  # nothing read, packed or sent
        r, _ = self.launch("--upd1", "--gpu1", "--dev2", "--sealed", "21:15", "180")
        self.assertIn("launch refused: --dev2 carries no sealed file", r.stdout)

    @linux_host
    def test_the_s3b_session_is_gone(self):
        """Fact-Table-1 (2026-11-24) removed S3b: --s3b is no session flag any more, so nothing is sent."""
        r, c = self.launch("--upd1", "--gpu1", "--s3b", "--dry-run")
        self.assertNotIn("s3b", r.stdout)
        self.assertFalse([x for x in c if x.split()[0] in ("ssh", "scp")])

    @linux_host
    def test_dev_launch_has_no_sealed_part(self):
        r, c = self.launch("21:15", "150")
        self.assertEqual(r.returncode, 0, r.stderr)
        check, scp, start = (x for x in c if x.split()[0] in ("ssh", "scp"))
        self.assertTrue(scp.endswith(f"{self.d}/tmp/flow1_job.tgz {self.d}/tmp/engine.tgz ubuntu@127.0.0.1:/home/ubuntu/"), scp)
        self.assertNotIn("sealed", start)
        self.assertIn("FLOW1_ROOT=/home/ubuntu/flow1s2 FLOW1_ENGINE=/home/ubuntu/flow1s2/engine FLOW1_FLOW=1 setsid nohup bash "
                      "gpu_flow1.sh '21:15' '150' </dev/null", start)
        self.assertIn("env FLOW1_LOCAL=gpu_job/flow1s2 FLOW1_HOST_OUT=/home/ubuntu/flow1s2/out", c)
        self.assertFalse([x for x in c if "matrix.py sets" in x])
        r, _ = self.launch("--dry-run")
        self.assertNotIn("sealed", r.stdout)
        r, _ = self.launch("--sealed", "--dry-run")
        self.assertIn("FLOW1_SETS=/home/ubuntu/flow1s3/sealed/sets.json", r.stdout)


PY_D1 = PY_S2.replace("  *) exec", """  *upload_check.py*) exit "${UPLOAD_RC:-0}";;
  *rowprint_on*) exit "${SWITCH_RC:-0}";;
  *) exec""").replace('*"matrix.py pack"*) ', '''*"matrix.py pack"*) [ -z "${PACK_ADVANCE:-}" ] || echo $(( $(cat "$FAKE_NOW_FILE") + PACK_ADVANCE )) > "$FAKE_NOW_FILE"
    ''')
SHUTDOWN = "sudo shutdown -h now"
D1_ROWS = ("dev::,dev_proto:dev_proto.json:,dev_neg:dev_neg.json:,dev_overlap:dev_overlap.json:,dev_table:dev_table.json:,"
           "dev_sel:dev_sel.json:")


class TestLauncherData1(unittest.TestCase):
    """flow1s2_launch.sh --upd1 --gpu1 --data1 (Data-Fix-1, 2026-11-25), on an invented repository."""
    launch = TestLauncherS2.launch

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.fetch = self.d / "fetch"
        self.env = os.environ | stubs(self.d, ssh=SSH, scp='exit "${SCP_RC:-0}"', setsid=SETSID_ENV, git=GIT, tar="", ln="",
                                      python3=PY_D1, date=DATE) | {
            "FAKE_NOW_FILE": str(self.d / "now"), "FLOW1_TMP": str(self.d / "tmp"), "FLOW1_FETCH": str(self.fetch),
            "FLOW1_REPO": str(self.d / "repo"), "GIT_DEV_NEG": "1"}
        self.repo = repo = self.d / "repo"
        (repo / "eval" / "flow1").mkdir(parents=True)
        for f in (REPO / "eval" / "flow1").iterdir():  # the real code, an invented index proof
            if f.is_file() and f.name != "data1_index.json":
                (repo / "eval" / "flow1" / f.name).symlink_to(f)
        sets = ["sel/dev_sel", "overlap/dev_overlap", "proto/dev_proto", "proto/dev_neg", "table/dev_table", "mvp3_dev",
                "reason1/ai_dev", "graph1/dev_g3", "graph1/dev_g4", "graph1/dev_g5"]
        for i, s in enumerate(sets):
            f = repo / "eval" / f"{s}.jsonl"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps({"id": f"q{i}", "question": "invented", "expected_gate": "PASS"}) + "\n")
        for f in ("index_mvp3/chunks.jsonl", "index/lookup_v3.jsonl"):
            (repo / f).parent.mkdir(exist_ok=True)
            (repo / f).write_text('{"id": 1}\n')
        import hashlib
        sha = {f: hashlib.sha256((repo / f).read_bytes()).hexdigest() for f in ("index_mvp3/chunks.jsonl", "index/lookup_v3.jsonl")}
        (repo / "eval" / "flow1" / "data1_index.json").write_text(json.dumps(
            {"candidate_chunks_sha256": sha["index_mvp3/chunks.jsonl"], "chunks": 1, "files": sha}))

    def tearDown(self):
        shutil.rmtree(self.d)

    def py(self, c: list[str], what: str) -> list[str]:
        return [x for x in c if x.startswith("python3") and what in x]

    @linux_host
    def test_data1_launch_runs_dev_then_five_dev_sets_with_dev_table_checks_the_index_and_carries_no_sealed_file(self):
        r, c = self.launch("--upd1", "--gpu1", "--data1", "21:00", "150")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("data1 estimate: 10 questions -> 2 min + 20", r.stdout)
        check, scp, start = (x for x in c if x.split()[0] in ("ssh", "scp"))
        self.assertIn("/home/ubuntu/data1/out/job.lock", check)
        tmp = self.d / "tmp"
        up = (f"{tmp}/flow1_job.tgz {tmp}/engine.tgz {tmp}/upd1_index.tgz {tmp}/data1_index.sha256 "
              + " ".join(f"{tmp}/sets/{s}.json" for s in ("dev_neg", "dev_overlap", "dev_proto", "dev_sel", "dev_table")))
        self.assertTrue(scp.endswith(up + " ubuntu@127.0.0.1:/home/ubuntu/"), scp)
        self.assertNotIn("mvp10", scp + start)
        self.assertNotIn("questions.jsonl", scp + start)
        checks = self.py(c, "upload_check.py")  # the list proven before the host, and again as it is sent
        self.assertEqual(len(checks), 2)
        self.assertTrue(all(x.endswith(f"--host /home/ubuntu/data1 -- {up}") for x in checks), checks)
        self.assertLess(c.index(checks[0]), c.index(check))
        self.assertLess(c.index(checks[1]), c.index(scp))
        self.assertIn("--index-proof eval/flow1/data1_index.json", self.py(c, "matrix.py pack")[0])
        order = ["rm -rf index_src", "tar xzf /home/ubuntu/upd1_index.tgz -C index_src",
                 "(cd index_src && sha256sum --quiet -c /home/ubuntu/data1_index.sha256)",
                 f"FLOW1_GATE2=1 FLOW1_ROWS={D1_ROWS} FLOW1_DATA1=1 FLOW1_NEED_MIN=22 setsid nohup bash gpu_flow1.sh '21:00' '150' </dev/null"]
        self.assertEqual([start.index(x) for x in order], sorted(start.index(x) for x in order))
        self.assertIn("FLOW1_ROOT=/home/ubuntu/data1 FLOW1_ENGINE=/home/ubuntu/data1/engine FLOW1_FLOW=1 FLOW1_NO_REF=1", start)
        self.assertEqual(json.loads((tmp / "sets" / "dev_table.json").read_text()),
                         [["dev_table", "/home/ubuntu/data1/engine/eval/table/dev_table.jsonl"]])
        self.assertIn(f"env FLOW1_LOCAL={self.fetch} FLOW1_HOST_OUT=/home/ubuntu/data1/out", c)
        self.assertNotIn("FLOW1_FINAL1", start)
        self.assertNotIn("rm -f /home/ubuntu/mvp10_holdout.jsonl", start)
        r, c = self.launch("--upd1", "--gpu1", "--data1", "21:00", "240")
        self.assertEqual((r.returncode, c), (2, []))
        self.assertIn("cap is minutes, 10 to 195", r.stdout)

    @linux_host
    def test_data1_dry_run_builds_and_checks_the_upload_list_and_sends_nothing(self):
        r, c = self.launch("--upd1", "--gpu1", "--data1", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(f"FLOW1_ROWS={D1_ROWS} FLOW1_DATA1=1", r.stdout)
        self.assertIn("data1 dry run passed", r.stdout)
        self.assertEqual(len(self.py(c, "upload_check.py")), 1)
        self.assertFalse([x for x in c if x.split()[0] in ("ssh", "scp", "setsid", "env")])
        r, c = self.launch("--upd1", "--gpu1", "--data1", "--dry-run", UPLOAD_RC="1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("data1 launch refused: the upload list", r.stdout)

    @linux_host
    def test_data1_refusals_reach_neither_the_host_nor_the_upload(self):
        sealed = self.d / "truth1_input.jsonl"
        sealed.write_text('{"id": "s1"}\n')
        for args, kw in ((("--upd1", "--data1", "21:00", "150"), {}),
                         (("--upd1", "--gpu1", "--dev2", "--data1", "21:00", "150"), {}),
                         (("--upd1", "--gpu1", "--data1", "--sealed", "21:00", "150"), {}),
                         (("--upd1", "--gate2", "--gpu1", "--data1", "21:00", "150"), {}),
                         (("--upd1", "--gpu1", "--data1", "21:00", "150"), {"TRUTH1_SEALED": str(sealed)})):
            with self.subTest(args=args, kw=kw):
                r, c = self.launch(*args, **kw)
                self.assertEqual((r.returncode, c), (2, []), r.stdout + r.stderr)  # nothing read, packed or sent
        r, c = self.launch("--upd1", "--gpu1", "--data1", "21:15", "150")
        self.assertIn("deadline is HH:MM (Taiwan), 21:00 at the latest", r.stdout)

    def stopped(self, c: list[str], r) -> bool:
        """The launch stopped the host it was given: ssh shutdown, and the stop command printed."""
        looked = [x for x in c if x.startswith("ssh ") and "job.lock" in x and x.endswith("exit 3; fi")]
        return bool(looked and [x for x in c if x.startswith("ssh ") and x.endswith(SHUTDOWN)]) and "aws ec2 stop-instances" in r.stdout

    @linux_host
    def test_data1_cheap_refusals_never_connect_and_later_ones_stop_the_host_unless_a_job_holds_it(self):
        for args, kw, rc in ((("21:15", "150"), {}, 2), (("20:99", "150"), {}, 2), (("21:00", "9"), {}, 2),  # format
                             (("21:00", "150"), {"now": (20, 45)}, 1),  # 15 min left < 22 needed
                             (("21:00", "150"), {"now": (22, 40)}, 1)):  # no start that spans 22:00
            for held in ("", "3"):  # review r2: a mistyped or late re-run beside a running job never touches the host
                with self.subTest(args=args, kw=kw, held=held):
                    r, c = self.launch("--upd1", "--gpu1", "--data1", *args, SSH1_RC=held or "0", **kw)
                    self.assertEqual((r.returncode, c), (rc, []), r.stdout + r.stderr)  # nothing packed or sent
                    self.assertIn("nothing was sent to the host", r.stdout)
                    self.assertIn("aws ec2 stop-instances", r.stdout)
        for args, kw, rc in ((("21:00", "150"), {"UPLOAD_RC": "1"}, 1), (("21:00", "150"), {"SSH1_RC": "1"}, 1),
                             (("21:00", "150"), {"SCP_RC": "1"}, 1), (("21:00", "150"), {"SSH2_RC": "4"}, 4)):
            with self.subTest(args=args, kw=kw):
                r, c = self.launch("--upd1", "--gpu1", "--data1", *args, **kw)
                self.assertEqual(r.returncode, rc, r.stdout + r.stderr)
                self.assertTrue(self.stopped(c, r), c)
                self.assertFalse([x for x in c if x.startswith("env ")])  # no watcher
        # a later refusal while a data1 job holds the lock: stop_host looks first and leaves the host alone
        r, c = self.launch("--upd1", "--gpu1", "--data1", "21:00", "150", UPLOAD_RC="1", SSH1_RC="3")
        self.assertEqual(r.returncode, 1)
        self.assertIn("job running: not stopped", r.stdout)
        self.assertFalse([x for x in c if x.endswith(SHUTDOWN)])
        r, c = self.launch("--upd1", "--gpu1", "--data1", "21:00", "150", SSH1_RC="3")  # the precheck sees the job
        self.assertEqual(r.returncode, 3)
        self.assertIn("a job is running on the host", r.stdout)
        self.assertFalse([x for x in c if x.endswith(SHUTDOWN)] or [x for x in c if x.startswith("scp ")])
        r, c = self.launch("--upd1", "--gpu1", "--data1", "21:00", "150")  # success: the job owns the shutdown
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse([x for x in c if x.endswith(SHUTDOWN)])
        (self.repo / "index" / "lookup_v3.jsonl").write_text('{"id": 2}\n')  # not the pinned index
        r, c = self.launch("--upd1", "--gpu1", "--data1", "21:00", "150")
        self.assertEqual(r.returncode, 1)
        self.assertIn("index differs from data1_index.json: ['index/lookup_v3.jsonl']", r.stderr)
        self.assertFalse([x for x in c if x.startswith("scp ") or "matrix.py pack" in x])
        self.assertTrue(self.stopped(c, r))

    @linux_host
    def test_data1_host_side_checks_shut_the_host_down_and_the_estimate_is_rechecked_before_the_upload(self):
        r, c = self.launch("--upd1", "--gpu1", "--data1", "21:00", "150")
        start = [x for x in c if x.startswith("ssh ")][-1]
        order = ["if [ -e out/job.lock ] && ! flock -n out/job.lock true; then", "exit 3; fi; if ! ( set -e; rm -rf job engine",
                 "sha256sum --quiet -c /home/ubuntu/data1_index.sha256", "test -s job/gpu_flow1.sh ); then",
                 "sudo shutdown -h now; exit 4; fi; cd /home/ubuntu/data1/job;", "FLOW1_NEED_MIN=22 setsid nohup bash gpu_flow1.sh"]
        self.assertEqual([start.index(x) for x in order], sorted(start.index(x) for x in order))
        r, c = self.launch("--upd1", "--gpu1", "--data1", "21:00", "150", now=(20, 30), PACK_ADVANCE="600")
        self.assertEqual(r.returncode, 1)  # 30 min left at the start, 20 after the pack: < 22
        self.assertIn("refused before the upload: hard stop 20 min", r.stdout)
        self.assertFalse([x for x in c if x.startswith("scp ")])
        self.assertTrue(self.stopped(c, r))

    @linux_host
    def test_data1_dry_run_checks_the_estimate_before_the_host_is_started(self):
        r, c = self.launch("--upd1", "--gpu1", "--data1", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("data1: the job must start by 20:38 Taiwan (deadline 21:00, 22 min needed); start the host by 20:28", r.stdout)
        r, c = self.launch("--upd1", "--gpu1", "--data1", "--dry-run", now=(20, 25))  # 35 - 10 = 25 left: fits
        self.assertEqual(r.returncode, 0, r.stdout)
        r, c = self.launch("--upd1", "--gpu1", "--data1", "--dry-run", now=(20, 40))  # 20 - 10 = 10 left
        self.assertEqual(r.returncode, 1)
        self.assertIn("data1 dry run refused: hard stop 10 min", r.stdout)
        self.assertFalse([x for x in c if x.split()[0] in ("ssh", "scp")])  # a dry run never touches a host
        r, c = self.launch("--upd1", "--gpu1", "--data1", "--dry-run", "20:99")
        self.assertEqual((r.returncode, [x for x in c if x.split()[0] in ("ssh", "scp")]), (2, []))


F1_ROWS = ("dev::,old_off:old.json:,dev_proto:dev_proto.json:,dev_neg:dev_neg.json:,dev_overlap:dev_overlap.json:,"
           "dev_table:dev_table.json:,dev_sel:dev_sel.json:")


class TestLauncherFinal1(unittest.TestCase):
    """flow1s2_launch.sh --upd1 --gpu1 --final1 (final regression, 2026-11-26): --data1 + the old sealed pair."""
    launch = TestLauncherS2.launch
    tearDown = TestLauncherData1.tearDown
    py = TestLauncherData1.py
    stopped = TestLauncherData1.stopped

    def setUp(self):
        import hashlib
        TestLauncherData1.setUp(self)
        self.fact, self.scen = self.d / "sealed" / "mvp10_holdout.jsonl", self.d / "sealed" / "questions.jsonl"
        self.fact.parent.mkdir()
        self.fact.write_text("".join(json.dumps({"id": f"f{i}", "question": "invented fact", "expected_gate": "PASS"}) + "\n"
                                     for i in range(3)))
        self.scen.write_text(json.dumps({"id": "s1", "question": "invented scenario", "type": "no_data"}) + "\n")
        self.sha = {f: hashlib.sha256(f.read_bytes()).hexdigest() for f in (self.fact, self.scen)}
        self.env |= {"FLOW1_FACT": str(self.fact), "FLOW1_SCENARIO": str(self.scen),
                     "FLOW1_FACT_SHA": self.sha[self.fact], "FLOW1_SCENARIO_SHA": self.sha[self.scen]}

    @linux_host
    def test_final1_runs_dev_then_the_old_pair_thinking_off_then_the_dev_sets_and_the_pair_travels_pinned(self):
        r, c = self.launch("--upd1", "--gpu1", "--final1", "06:00", "180", now=(0, 30))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        # 10 dev + 3 fact + 1 scenario: 9 s each = 3 min; matrix.py's chosen version (7.5 s, + 55 s on 2) = 4 min: the larger
        self.assertIn("final1 estimate: 14 questions -> 4 min + 20", r.stdout)
        self.assertIn(f"final1 sealed pair: {self.fact}={self.sha[self.fact]}", r.stdout)
        self.assertIn("sealed_fact: 3 questions", r.stdout)  # counts only
        self.assertNotIn("invented", r.stdout + r.stderr)
        check, scp, start = (x for x in c if x.split()[0] in ("ssh", "scp"))
        self.assertIn("/home/ubuntu/final1/out/job.lock", check)
        tmp = self.d / "tmp"
        up = (f"{tmp}/flow1_job.tgz {tmp}/engine.tgz {tmp}/upd1_index.tgz {tmp}/data1_index.sha256 "
              + " ".join(f"{tmp}/sets/{s}.json" for s in ("dev_neg", "dev_overlap", "dev_proto", "dev_sel", "dev_table", "old"))
              + f" {self.fact} {self.scen}")
        self.assertTrue(scp.endswith(up + " ubuntu@127.0.0.1:/home/ubuntu/"), scp)
        oks = f"--sealed-ok {self.fact}={self.sha[self.fact]} --sealed-ok {self.scen}={self.sha[self.scen]}"
        checks = self.py(c, "upload_check.py")
        self.assertEqual(len(checks), 2)
        self.assertTrue(all(x.endswith(f"--host /home/ubuntu/final1 {oks} -- {up}") for x in checks), checks)
        self.assertEqual(json.loads((tmp / "sets" / "old.json").read_text()),
                         [["sealed_fact", "/home/ubuntu/final1/sealed/mvp10_holdout.jsonl"],
                          ["sealed_scenario", "/home/ubuntu/final1/sealed/questions.jsonl"]])
        order = ["mkdir -m 700 sealed", "mv dev_neg.json dev_overlap.json dev_proto.json dev_sel.json dev_table.json old.json "
                 "mvp10_holdout.jsonl questions.jsonl /home/ubuntu/final1/sealed/", "chmod 600 sealed/*",
                 "test -s sealed/$f; done", "sha256sum --quiet -c /home/ubuntu/data1_index.sha256",
                 f"FLOW1_GATE2=1 FLOW1_ROWS={F1_ROWS} FLOW1_DATA1=1 FLOW1_FINAL1=1 FLOW1_NEED_MIN=24 setsid nohup bash gpu_flow1.sh '06:00' '180'"]
        self.assertEqual([start.index(x) for x in order], sorted(start.index(x) for x in order))
        self.assertNotIn("think", start.split("FLOW1_ROWS=")[1].split()[0])  # every row: thinking off
        self.assertIn("--index-proof eval/flow1/data1_index.json", self.py(c, "matrix.py pack")[0])
        self.assertIn(f"env FLOW1_LOCAL={self.fetch} FLOW1_HOST_OUT=/home/ubuntu/final1/out", c)

    @linux_host
    def test_final1_refuses_gate_and_other_sealed_parts_and_a_start_before_midnight_without_connecting(self):
        sealed = self.d / "truth1_input.jsonl"
        sealed.write_text('{"id": "s1"}\n')
        for args, kw in ((("--upd1", "--gpu1", "--final1", "--sealed", "06:00", "180"), {}),
                         (("--upd1", "--gate2", "--gpu1", "--final1", "06:00", "180"), {}),
                         (("--upd1", "--gpu1", "--dev2", "--final1", "06:00", "180"), {}),
                         (("--upd1", "--final1", "06:00", "180"), {}),
                         (("--upd1", "--gpu1", "--final1", "06:00", "180"), {"TRUTH1_SEALED": str(sealed)}),
                         (("--upd1", "--gpu1", "--final1", "21:15", "180"), {})):
            with self.subTest(args=args, kw=kw):
                r, c = self.launch(*args, now=(0, 30), **kw)
                self.assertEqual((r.returncode, c), (2, []), r.stdout + r.stderr)
        r, _ = self.launch("--upd1", "--gate2", "--gpu1", "--final1", "06:00", "180")
        self.assertIn("--final1 carries the old sealed pair only", r.stdout)
        r, c = self.launch("--upd1", "--gpu1", "--final1", "06:00", "180", now=(22, 40))  # spans 22:00: never
        self.assertEqual((r.returncode, c), (1, []), r.stdout)
        self.assertIn("nothing was sent to the host", r.stdout)

    @linux_host
    def test_final1_a_changed_or_renamed_sealed_file_stops_the_launch_and_the_host(self):
        r, c = self.launch("--upd1", "--gpu1", "--final1", "06:00", "180", now=(0, 30), FLOW1_FACT_SHA="0" * 64, UPLOAD_RC="1")
        self.assertEqual(r.returncode, 1)
        self.assertIn(f"--sealed-ok {self.fact}={'0' * 64}", self.py(c, "upload_check.py")[0])
        self.assertFalse([x for x in c if x.startswith("scp ")])
        self.assertTrue(self.stopped(c, r))
        other = self.d / "sealed" / "holdout.jsonl"
        other.write_text(self.fact.read_text())
        r, c = self.launch("--upd1", "--gpu1", "--final1", "06:00", "180", now=(0, 30), FLOW1_FACT=str(other))
        self.assertEqual(r.returncode, 1)
        self.assertIn("the old pair is mvp10_holdout.jsonl and questions.jsonl", r.stdout)
        self.assertFalse([x for x in c if x.startswith("scp ")])

    @linux_host
    def test_final1_runs_on_the_built_in_pair_only_outside_the_tests(self):
        """Review 2026-11-25 🟡: without the tests' marker (FLOW1_TMP) any other path or sha is refused, before anything."""
        for kw in ({"FLOW1_SCENARIO": "/data/flow1-sealed/scenario/a/questions.jsonl"}, {"FLOW1_FACT_SHA": "0" * 64},
                   {"FLOW1_FACT": str(self.fact)}, {"FLOW1_SCENARIO_SHA": self.sha[self.scen]}):
            with self.subTest(kw=kw):
                env = {"FLOW1_FACT": "", "FLOW1_SCENARIO": "", "FLOW1_FACT_SHA": "", "FLOW1_SCENARIO_SHA": ""} | kw
                r, c = self.launch("--upd1", "--gpu1", "--final1", "--dry-run", "06:00", "180", FLOW1_TMP="", **env)
                self.assertEqual((r.returncode, c), (2, []), r.stdout + r.stderr)
                self.assertIn("--final1 runs on the pinned old pair only", r.stdout)
        r, _ = self.launch("--upd1", "--gpu1", "--final1", "--dry-run", "06:00", "180", now=(0, 10))  # the marker: allowed
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    @linux_host
    def test_final1_needs_a_tracked_index_proof_and_takes_a_cap_up_to_240(self):
        r, c = self.launch("--upd1", "--gpu1", "--final1", "06:00", "180", now=(0, 30),
                           FLOW1_INDEX_PROOF="eval/flow1/mine.json", GIT_MISSING="mine.json")
        self.assertEqual(r.returncode, 1)
        self.assertIn("the index proof eval/flow1/mine.json is not a file HEAD tracks", r.stdout)
        self.assertFalse([x for x in c if x.startswith("scp ") or "matrix.py pack" in x])
        self.assertTrue(self.stopped(c, r))
        r, c = self.launch("--upd1", "--gpu1", "--final1", "06:00", "240", now=(0, 30))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("gpu_flow1.sh '06:00' '240'", [x for x in c if x.startswith("ssh ")][-1])
        r, c = self.launch("--upd1", "--gpu1", "--final1", "06:00", "241", now=(0, 30))
        self.assertEqual((r.returncode, c), (2, []))
        self.assertIn("cap is minutes, 10 to 240", r.stdout)

    @linux_host
    def test_final1_a_refusal_on_the_host_removes_the_pair_scp_left_in_home(self):
        r, c = self.launch("--upd1", "--gpu1", "--final1", "06:00", "180", now=(0, 30))
        start = [x for x in c if x.startswith("ssh ")][-1]
        rm = "rm -f /home/ubuntu/mvp10_holdout.jsonl /home/ubuntu/questions.jsonl; "
        self.assertIn(f"a job is running'; {rm}exit 3; fi", start)
        self.assertIn(f"shutting the host down'; {rm}rm -rf sealed; sudo shutdown -h now; exit 4", start)
        r, c = self.launch("--upd1", "--gpu1", "--final1", "06:00", "180", now=(0, 30), SCP_RC="1")
        self.assertEqual(r.returncode, 1)
        self.assertTrue([x for x in c if x.startswith("ssh ") and rm + "if [ -e /home/ubuntu/final1/out/job.lock" in x])
        self.assertTrue(self.stopped(c, r))
        r, c = self.launch("--upd1", "--gpu1", "--final1", "06:00", "180", now=(0, 30), SCP_RC="1", SSH2_RC="3")  # the 2nd ssh: stop_host
        self.assertIn("job running: not stopped", r.stdout)  # the running job keeps its host; the stray copies still go
        self.assertTrue([x for x in c if x.startswith("ssh ") and rm in x])
        self.assertFalse([x for x in c if x.endswith(SHUTDOWN)])

    @linux_host
    def test_final1_dry_run_after_midnight_passes_and_sends_nothing(self):
        r, c = self.launch("--upd1", "--gpu1", "--final1", "--dry-run", "06:00", "180", now=(0, 10))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("final1: the job must start by 05:36 Taiwan (deadline 06:00, 24 min needed); start the host by 05:26", r.stdout)
        self.assertIn(f"FLOW1_ROWS={F1_ROWS} FLOW1_DATA1=1 FLOW1_FINAL1=1 FLOW1_NEED_MIN=24", r.stdout)
        self.assertIn("final1 dry run passed", r.stdout)
        self.assertIn("--sealed-ok", self.py(c, "upload_check.py")[0])
        self.assertFalse([x for x in c if x.split()[0] in ("ssh", "scp", "setsid", "env")])
        r, c = self.launch("--upd1", "--gpu1", "--final1", "--dry-run", "06:00", "180", now=(23, 50))
        self.assertEqual(r.returncode, 1)  # before midnight: the deadline is behind the clock
        self.assertFalse([x for x in c if x.split()[0] in ("ssh", "scp")])


P1_ROWS = ("dev::,dev_sibling:dev_sibling.json:,dev_unstated:dev_unstated.json:,dev_layout:dev_layout.json:,"
           "dev_proto:dev_proto.json:,dev_neg:dev_neg.json:,dev_overlap:dev_overlap.json:,dev_table:dev_table.json:,"
           "dev_sel:dev_sel.json:")


class TestLauncherPre1(unittest.TestCase):
    """flow1s2_launch.sh --upd1 --gpu1 --pre1 (dev-only pretest, 2026-11-25): --data1 + three new dev sets, nothing sealed."""
    launch = TestLauncherS2.launch
    tearDown = TestLauncherData1.tearDown
    py = TestLauncherData1.py
    stopped = TestLauncherData1.stopped

    def setUp(self):
        TestLauncherData1.setUp(self)
        for i, s in enumerate(("sibling/dev_sibling", "unstated/dev_unstated", "layout/dev_layout")):
            f = self.repo / "eval" / f"{s}.jsonl"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps({"id": f"n{i}", "question": "invented", "expected_gate": "PASS"}) + "\n")

    @linux_host
    def test_pre1_runs_dev_then_the_three_new_sets_then_data1_sets_under_its_own_root_with_nothing_sealed(self):
        r, c = self.launch("--upd1", "--gpu1", "--pre1", "21:00", "180")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("pre1 estimate: 13 questions -> 4 min + 20", r.stdout)  # 9 s: 2 min; matrix.py chosen: 4 min
        self.assertNotIn("sealed pair", r.stdout)
        check, scp, start = (x for x in c if x.split()[0] in ("ssh", "scp"))
        self.assertIn("/home/ubuntu/pre1/out/job.lock", check)
        tmp = self.d / "tmp"
        up = (f"{tmp}/flow1_job.tgz {tmp}/engine.tgz {tmp}/upd1_index.tgz {tmp}/data1_index.sha256 "
              + " ".join(f"{tmp}/sets/{s}.json" for s in ("dev_layout", "dev_neg", "dev_overlap", "dev_proto", "dev_sel",
                                                          "dev_sibling", "dev_table", "dev_unstated")))
        self.assertTrue(scp.endswith(up + " ubuntu@127.0.0.1:/home/ubuntu/"), scp)
        for x in ("mvp10", "questions.jsonl", "sealed-ok", "FLOW1_FINAL1", "rm -f /home/ubuntu/mvp10"):
            self.assertNotIn(x, scp + start + " ".join(self.py(c, "upload_check.py")))
        checks = self.py(c, "upload_check.py")
        self.assertEqual(len(checks), 2)
        self.assertTrue(all(x.endswith(f"--host /home/ubuntu/pre1 -- {up}") for x in checks), checks)
        self.assertIn(f"FLOW1_GATE2=1 FLOW1_ROWS={P1_ROWS} FLOW1_DATA1=1 FLOW1_NEED_MIN=24 setsid nohup bash gpu_flow1.sh '21:00' '180'", start)
        self.assertIn("cd /home/ubuntu/pre1", start)
        self.assertEqual(json.loads((tmp / "sets" / "dev_layout.json").read_text()),
                         [["dev_layout", "/home/ubuntu/pre1/engine/eval/layout/dev_layout.jsonl"]])
        self.assertIn("--index-proof eval/flow1/data1_index.json", self.py(c, "matrix.py pack")[0])
        self.assertIn(f"env FLOW1_LOCAL={self.fetch} FLOW1_HOST_OUT=/home/ubuntu/pre1/out", c)

    @linux_host
    def test_pre1_refuses_every_sealed_part_an_untracked_set_or_proof_and_a_late_deadline(self):
        sealed = self.d / "truth1_input.jsonl"
        sealed.write_text('{"id": "s1"}\n')
        for args, kw in ((("--upd1", "--gpu1", "--pre1", "--sealed", "21:00", "180"), {}),
                         (("--upd1", "--gate2", "--gpu1", "--pre1", "21:00", "180"), {}),
                         (("--upd1", "--gpu1", "--dev2", "--pre1", "21:00", "180"), {}),
                         (("--upd1", "--pre1", "21:00", "180"), {}),
                         (("--upd1", "--gpu1", "--pre1", "21:00", "180"), {"TRUTH1_SEALED": str(sealed)}),
                         (("--upd1", "--gpu1", "--pre1", "21:15", "180"), {}),
                         (("--upd1", "--gpu1", "--pre1", "21:00", "200"), {})):
            with self.subTest(args=args, kw=kw):
                r, c = self.launch(*args, **kw)
                self.assertEqual((r.returncode, c), (2, []), r.stdout + r.stderr)
        r, _ = self.launch("--upd1", "--gpu1", "--pre1", "--sealed", "21:00", "180")
        self.assertIn("--pre1 carries no sealed file", r.stdout)
        for miss, want in (("dev_layout", "HEAD does not track eval/layout/dev_layout.jsonl"),
                           ("data1_index.json", "the index proof eval/flow1/data1_index.json is not a file HEAD tracks")):
            with self.subTest(miss=miss):
                r, c = self.launch("--upd1", "--gpu1", "--pre1", "21:00", "180", GIT_MISSING=miss)
                self.assertEqual(r.returncode, 1)
                self.assertIn(want, r.stdout)
                self.assertFalse([x for x in c if x.startswith("scp ")])
                self.assertTrue(self.stopped(c, r))

    @linux_host
    def test_pre1_dry_run_checks_time_and_the_upload_list_and_sends_nothing(self):
        r, c = self.launch("--upd1", "--gpu1", "--pre1", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("pre1: the job must start by 20:36 Taiwan (deadline 21:00, 24 min needed); start the host by 20:26", r.stdout)
        self.assertIn(f"FLOW1_ROWS={P1_ROWS} FLOW1_DATA1=1 FLOW1_NEED_MIN=24", r.stdout)
        self.assertIn("pre1 dry run passed", r.stdout)
        self.assertNotIn("sealed-ok", self.py(c, "upload_check.py")[0])
        self.assertFalse([x for x in c if x.split()[0] in ("ssh", "scp", "setsid", "env")])
        r, c = self.launch("--upd1", "--gpu1", "--pre1", "--dry-run", now=(20, 30))
        self.assertEqual(r.returncode, 1)
        self.assertIn("pre1 dry run refused", r.stdout)


R1_ROWS = ("dev:::s1,dev_sibling:dev_sibling.json::s1,dev_unstated:dev_unstated.json::s1,dev_layout:dev_layout.json::s1,"
           "dev_proto:dev_proto.json::s1,dev_neg:dev_neg.json::s1,dev_overlap:dev_overlap.json::s1,dev_table:dev_table.json::s1,"
           "dev_sel:dev_sel.json::s1")
RUN1_ROWS = (R1_ROWS + ",sib2_off:dev_sibling2.json::,cpu_ret_t32:cpu_ret.json::t32rr,cpu_ret_t24:cpu_ret.json::t24")


class TestLauncherRun1(unittest.TestCase):
    """flow1s2_launch.sh --upd1 --gpu1 --run1 (GPU run 1, 2026-12-08): --pre1's rows with S1 on, dev_sibling2, two S3 tier
    rows; nothing sealed."""
    launch = TestLauncherS2.launch
    tearDown = TestLauncherData1.tearDown
    py = TestLauncherData1.py
    stopped = TestLauncherData1.stopped

    def setUp(self):
        TestLauncherPre1.setUp(self)
        f = self.repo / "eval" / "sibling2" / "dev_sibling2.jsonl"
        f.parent.mkdir(parents=True)
        f.write_text(json.dumps({"id": "ds3-001", "question": "invented", "type": "fact"}) + "\n")

    @linux_host
    def test_run1_rows_s1_on_then_sibling2_then_two_tier_rows_under_its_own_root_with_nothing_sealed(self):
        r, c = self.launch("--upd1", "--gpu1", "--run1", "21:00", "270", LC_ALL="C")  # deterministic shell glob order
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("run1 estimate: 14 questions -> 4 min + 20", r.stdout)  # R1 (13) + R2 (1)
        self.assertIn("run1 estimate: R3 and R4 11 min each (10 min vLLM restart and engine load + 12 s a question): all four rows 46 min", r.stdout)
        check, scp, start = (x for x in c if x.split()[0] in ("ssh", "scp"))
        self.assertIn("/home/ubuntu/run1/out/job.lock", check)
        tmp = self.d / "tmp"
        up = (f"{tmp}/flow1_job.tgz {tmp}/engine.tgz {tmp}/upd1_index.tgz {tmp}/data1_index.sha256 "
              + " ".join(f"{tmp}/sets/{s}.json" for s in ("cpu_ret", "dev_layout", "dev_neg", "dev_overlap", "dev_proto", "dev_sel",
                                                          "dev_sibling", "dev_sibling2", "dev_table", "dev_unstated")))
        self.assertTrue(scp.endswith(up + " ubuntu@127.0.0.1:/home/ubuntu/"), scp)
        for x in ("mvp10", "questions.jsonl", "sealed-ok", "FLOW1_FINAL1"):
            self.assertNotIn(x, scp + start + " ".join(self.py(c, "upload_check.py")))
        checks = self.py(c, "upload_check.py")
        self.assertEqual(len(checks), 2)
        self.assertTrue(all(x.endswith(f"--host /home/ubuntu/run1 -- {up}") for x in checks), checks)
        self.assertIn(f"FLOW1_GATE2=1 FLOW1_ROWS={RUN1_ROWS} FLOW1_DATA1=1 FLOW1_RUN1=1 FLOW1_TIER_NEED_MIN=11 FLOW1_NEED_MIN=24 "
                      "setsid nohup bash gpu_flow1.sh '21:00' '270'", start)
        self.assertIn("cd /home/ubuntu/run1", start)
        self.assertEqual(json.loads((tmp / "sets" / "cpu_ret.json").read_text()),
                         [["dev150", "/home/ubuntu/run1/engine/eval/mvp3_dev.jsonl"],
                          ["dev_table", "/home/ubuntu/run1/engine/eval/table/dev_table.jsonl"]])
        self.assertEqual(json.loads((tmp / "sets" / "dev_sibling2.json").read_text()),
                         [["dev_sibling2", "/home/ubuntu/run1/engine/eval/sibling2/dev_sibling2.jsonl"]])
        self.assertIn(f"env FLOW1_LOCAL={self.fetch} FLOW1_HOST_OUT=/home/ubuntu/run1/out", c)
        r, c = self.launch("--upd1", "--gpu1", "--pre1", "21:00", "180")  # --pre1 is unchanged
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(f"FLOW1_ROWS={P1_ROWS} FLOW1_DATA1=1 FLOW1_NEED_MIN=24 setsid", [x for x in c if x.startswith("ssh")][-1])

    @linux_host
    def test_run1_refuses_every_sealed_part_an_untracked_set_and_a_late_deadline_or_big_cap(self):
        sealed = self.d / "truth1_input.jsonl"
        sealed.write_text('{"id": "s1"}\n')
        for args, kw in ((("--upd1", "--gpu1", "--run1", "--sealed", "21:00", "270"), {}),
                         (("--upd1", "--gate2", "--gpu1", "--run1", "21:00", "270"), {}),
                         (("--upd1", "--run1", "21:00", "270"), {}),
                         (("--upd1", "--gpu1", "--run1", "21:00", "270"), {"TRUTH1_SEALED": str(sealed)}),
                         (("--upd1", "--gpu1", "--run1", "21:15", "270"), {}),
                         (("--upd1", "--gpu1", "--run1", "21:00", "301"), {})):
            with self.subTest(args=args, kw=kw):
                r, c = self.launch(*args, **kw)
                self.assertEqual((r.returncode, c), (2, []), r.stdout + r.stderr)
        r, _ = self.launch("--upd1", "--gpu1", "--run1", "--sealed", "21:00", "270")
        self.assertIn("--run1 carries no sealed file", r.stdout)
        r, c = self.launch("--upd1", "--gpu1", "--run1", "21:00", "270", GIT_MISSING="dev_sibling2")
        self.assertEqual(r.returncode, 1)
        self.assertIn("HEAD does not track eval/sibling2/dev_sibling2.jsonl", r.stdout)
        self.assertFalse([x for x in c if x.startswith("scp ")])
        self.assertTrue(self.stopped(c, r))
        r, c = self.launch("--upd1", "--gpu1", "--run1", "21:00", "270", now=(20, 40))  # 20 min < the R1 + R2 estimate
        self.assertEqual(r.returncode, 1)
        self.assertIn("run1 launch refused: hard stop 20 min", r.stdout)
        self.assertFalse([x for x in c if x.split()[0] in ("ssh", "scp")])

    @linux_host
    def test_run1_dry_run_prints_both_latest_boot_times_and_sends_nothing(self):
        r, c = self.launch("--upd1", "--gpu1", "--run1", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("run1: all four rows: the job must start by 20:14 Taiwan (deadline 21:00, 46 min needed); start the host by 20:04", r.stdout)
        self.assertIn("run1: R1 + R2 only (R4, then R3 cut): run1: the job must start by 20:36 Taiwan (deadline 21:00, 24 min needed); "
                      "start the host by 20:26", r.stdout)
        self.assertIn("run1: now all four rows fit", r.stdout)
        self.assertIn(f"FLOW1_ROWS={RUN1_ROWS} FLOW1_DATA1=1 FLOW1_RUN1=1 FLOW1_TIER_NEED_MIN=11 FLOW1_NEED_MIN=24", r.stdout)
        self.assertIn("run1 dry run passed", r.stdout)
        self.assertFalse([x for x in c if x.split()[0] in ("ssh", "scp", "setsid", "env")])
        r, c = self.launch("--upd1", "--gpu1", "--run1", "--dry-run", now=(20, 10))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("run1: now R1-R3 fit (hard stop 40 min); R4 will not start", r.stdout)
        r, c = self.launch("--upd1", "--gpu1", "--run1", "--dry-run", now=(20, 20))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("run1: now R1 + R2 fit (hard stop 30 min); R3 and R4 will not start", r.stdout)
        r, c = self.launch("--upd1", "--gpu1", "--run1", "--dry-run", now=(20, 30))
        self.assertEqual(r.returncode, 1)
        self.assertIn("run1 dry run refused", r.stdout)


G3_ROWS = "g3_facts:g3_facts.json:,old_off:old.json:"


class TestLauncherGate3(unittest.TestCase):
    """flow1s2_launch.sh --upd1 --gpu1 --gate3 (S4 Gate-3 acceptance, 2026-12-09): --final1's checks, the Gate-3 facts and
    the old pair, no dev row, the s4 index proof, night starts after 22:30."""
    launch = TestLauncherS2.launch
    tearDown = TestLauncherData1.tearDown
    py = TestLauncherData1.py
    stopped = TestLauncherData1.stopped

    def setUp(self):
        TestLauncherFinal1.setUp(self)
        g3 = self.d / "gate3-sealed"
        g3.mkdir()
        self.g3f = g3 / "facts.jsonl"
        self.g3f.write_text("".join(json.dumps({"id": f"g{i}", "question": "invented gate3", "type": "fact"}) + "\n"
                                    for i in range(5)))
        (g3 / "simple.jsonl").write_text('{"id": "s", "question": "invented simple"}\n')
        proof = self.repo / "eval" / "flow1" / "s4_index.json"
        proof.unlink()
        proof.write_text((self.repo / "eval" / "flow1" / "data1_index.json").read_text())
        self.run1dir = self.d / "run1"
        self.env |= {"FLOW1_GATE3_DIR": str(g3), "FLOW1_RUN1_DIR": str(self.run1dir)}

    @linux_host
    def test_gate3_rows_facts_then_the_old_pair_thinking_off_no_dev_row_and_the_files_travel_to_sealed(self):
        r, c = self.launch("--upd1", "--gpu1", "--gate3", "21:00", "180")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("gate3 estimate: 9 questions -> 3 min + 20", r.stdout)  # 5 Gate-3 + 3 mvp10 + 1 scenario
        self.assertIn("g3_facts: 5 questions", r.stdout)  # counts only
        self.assertNotIn("invented", r.stdout + r.stderr)
        self.assertIn("index = s4_index.json", r.stdout)
        check, gpumem, scp, start = (x for x in c if x.split()[0] in ("ssh", "scp"))
        self.assertIn("/home/ubuntu/gate3/out/job.lock", check)
        self.assertTrue(gpumem.endswith(f"ubuntu@127.0.0.1:/home/ubuntu/run1_gpumem.csv {self.run1dir}/"), gpumem)
        tmp = self.d / "tmp"
        up = (f"{tmp}/flow1_job.tgz {tmp}/engine.tgz {tmp}/upd1_index.tgz {tmp}/data1_index.sha256 "
              f"{tmp}/sets/g3_facts.json {tmp}/sets/old.json {self.fact} {self.scen} {self.g3f}")
        self.assertTrue(scp.endswith(up + " ubuntu@127.0.0.1:/home/ubuntu/"), scp)
        self.assertNotIn("simple", scp + start)
        oks = f"--sealed-ok {self.fact}={self.sha[self.fact]} --sealed-ok {self.scen}={self.sha[self.scen]} --gate3-facts {self.g3f}"
        checks = self.py(c, "upload_check.py")
        self.assertEqual(len(checks), 2)
        self.assertTrue(all(x.endswith(f"--host /home/ubuntu/gate3 {oks} -- {up}") for x in checks), checks)
        self.assertEqual(json.loads((tmp / "sets" / "g3_facts.json").read_text()),
                         [["g3_facts", "/home/ubuntu/gate3/sealed/facts.jsonl"]])
        order = ["mkdir -m 700 sealed", "mv g3_facts.json old.json mvp10_holdout.jsonl questions.jsonl facts.jsonl "
                 "/home/ubuntu/gate3/sealed/", "chmod 600 sealed/*", "sha256sum --quiet -c /home/ubuntu/data1_index.sha256",
                 f"FLOW1_GATE2=1 FLOW1_ROWS={G3_ROWS} FLOW1_DATA1=1 FLOW1_FINAL1=1 FLOW1_GATE3=1 FLOW1_NEED_MIN=23 "
                 "setsid nohup bash gpu_flow1.sh '21:00' '180'"]
        self.assertEqual([start.index(x) for x in order], sorted(start.index(x) for x in order))
        self.assertIn("rm -f /home/ubuntu/mvp10_holdout.jsonl /home/ubuntu/questions.jsonl /home/ubuntu/facts.jsonl; ", start)
        self.assertNotIn("s1", start.split("FLOW1_ROWS=")[1].split()[0])  # no row mode: S1 as shipped
        self.assertNotIn("think", start.split("FLOW1_ROWS=")[1].split()[0])
        self.assertIn("--index-proof eval/flow1/s4_index.json", self.py(c, "matrix.py pack")[0])
        self.assertIn(f"env FLOW1_LOCAL={self.fetch} FLOW1_HOST_OUT=/home/ubuntu/gate3/out", c)
        r, c = self.launch("--upd1", "--gpu1", "--gate3", "21:00", "180", SCP_RC="1")  # every scp fails: gpumem only noted
        self.assertIn("run1_gpumem.csv not fetched", r.stdout)
        self.assertEqual(r.returncode, 1)
        self.assertTrue(self.stopped(c, r))

    @linux_host
    def test_gate3_refuses_other_sealed_parts_another_gate3_path_and_the_2130_2230_gap_without_connecting(self):
        sealed = self.d / "truth1_input.jsonl"
        sealed.write_text('{"id": "s1"}\n')
        for args, kw in ((("--upd1", "--gpu1", "--gate3", "--sealed", "21:00", "180"), {}),
                         (("--upd1", "--gate2", "--gpu1", "--gate3", "21:00", "180"), {}),
                         (("--upd1", "--gate3", "21:00", "180"), {}),
                         (("--upd1", "--gpu1", "--gate3", "21:00", "180"), {"TRUTH1_SEALED": str(sealed)}),
                         (("--upd1", "--gpu1", "--gate3", "21:15", "180"), {}),
                         (("--upd1", "--gpu1", "--gate3", "21:00", "241"), {})):
            with self.subTest(args=args, kw=kw):
                r, c = self.launch(*args, **kw)
                self.assertEqual((r.returncode, c), (2, []), r.stdout + r.stderr)
        r, _ = self.launch("--upd1", "--gpu1", "--gate3", "--sealed", "21:00", "180")
        self.assertIn("--gate3 carries the Gate-3 facts and the old sealed pair only", r.stdout)
        r, c = self.launch("--upd1", "--gpu1", "--gate3", "--dry-run", FLOW1_TMP="", FLOW1_FACT="", FLOW1_SCENARIO="",
                           FLOW1_FACT_SHA="", FLOW1_SCENARIO_SHA="")  # outside the tests: only /data/gate3-sealed
        self.assertEqual((r.returncode, c), (2, []))
        self.assertIn("--gate3 runs on /data/gate3-sealed/facts.jsonl only", r.stdout)
        for now in ((21, 40), (22, 20)):  # the 22:00 auto-stop: no start between 21:30 and 22:30
            with self.subTest(now=now):
                r, c = self.launch("--upd1", "--gpu1", "--gate3", "21:00", "180", now=now)
                self.assertEqual((r.returncode, c), (1, []), r.stdout)
                self.assertIn("nothing was sent to the host", r.stdout)
        r, c = self.launch("--upd1", "--gpu1", "--gate3", "21:00", "180", GIT_MISSING="s4_index.json")
        self.assertEqual(r.returncode, 1)
        self.assertIn("the index proof eval/flow1/s4_index.json is not a file HEAD tracks", r.stdout)
        self.assertTrue(self.stopped(c, r))

    @linux_host
    def test_gate3_a_night_start_after_2230_runs_to_the_next_days_deadline(self):
        r, c = self.launch("--upd1", "--gpu1", "--gate3", "21:00", "180", now=(22, 35))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("gpu_flow1.sh '21:00' '180'", [x for x in c if x.startswith("ssh ")][-1])
        r, c = self.launch("--upd1", "--gpu1", "--final1", "21:00", "180", now=(22, 35))  # --final1 is unchanged
        self.assertEqual((r.returncode, c), (1, []))

    @linux_host
    def test_gate3_dry_run_prints_the_day_and_night_boot_times_and_sends_nothing(self):
        r, c = self.launch("--upd1", "--gpu1", "--gate3", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("gate3: the job must start by 20:37 Taiwan (deadline 21:00, 23 min needed); start the host by 20:27", r.stdout)
        self.assertIn("gate3: night: start the host at or after 22:30 Taiwan; started at 22:30 the job ends by about 23:03; "
                      "the latest boot of that night window is 20:27 the next day (deadline 21:00)", r.stdout)
        self.assertIn("host: first (read-only): /home/ubuntu/run1_gpumem.csv", r.stdout)
        self.assertIn(f"FLOW1_ROWS={G3_ROWS} FLOW1_DATA1=1 FLOW1_FINAL1=1 FLOW1_GATE3=1 FLOW1_NEED_MIN=23", r.stdout)
        self.assertIn("gate3 dry run passed", r.stdout)
        self.assertIn("--gate3-facts", self.py(c, "upload_check.py")[0])
        self.assertFalse([x for x in c if x.split()[0] in ("ssh", "scp", "setsid", "env")])
        r, c = self.launch("--upd1", "--gpu1", "--gate3", "--dry-run", now=(20, 40))
        self.assertEqual(r.returncode, 1)
        self.assertIn("gate3 dry run refused", r.stdout)


G4_ROWS = "g4_facts:g4_facts.json:," + G3_ROWS


class TestLauncherGate4(unittest.TestCase):
    """flow1s2_launch.sh --upd1 --gpu1 --gate4 (Gate-4 acceptance, 2026-12-16): --gate3's checks; the Gate-4 facts first
    (the formal numbers), then the Gate-3 facts and the old pair as guards; the cand2 index proof; W1 and C off, W2 on; the Gate-4 file by a scp of its own; fetched outside the repository."""
    launch = TestLauncherS2.launch
    tearDown = TestLauncherData1.tearDown
    py = TestLauncherData1.py
    stopped = TestLauncherData1.stopped

    def setUp(self):
        TestLauncherGate3.setUp(self)
        g4 = self.d / "gate4-sealed"
        g4.mkdir()
        self.g4f = g4 / "facts.jsonl"
        self.g4f.write_text("".join(json.dumps({"id": f"h{i}", "question": "invented gate4", "type": "fact"}) + "\n"
                                    for i in range(7)))
        (g4 / "simple.jsonl").write_text('{"id": "s", "question": "invented simple"}\n')
        proof = self.repo / "eval" / "flow1" / "cand2_index.json"
        proof.unlink()
        proof.write_text((self.repo / "eval" / "flow1" / "data1_index.json").read_text())
        self.env |= {"FLOW1_GATE4_DIR": str(g4)}

    @linux_host
    def test_gate4_rows_g4_first_then_the_guards_and_the_g4_file_travels_by_its_own_scp(self):
        r, c = self.launch("--upd1", "--gpu1", "--gate4", "21:00", "210")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("gate4 estimate: 16 questions -> 4 min + 20", r.stdout)  # 7 Gate-4 + 5 Gate-3 + 3 mvp10 + 1 scenario
        self.assertIn("g4_facts: 7 questions", r.stdout)  # counts only
        self.assertIn("g3_facts: 5 questions", r.stdout)
        self.assertNotIn("invented", r.stdout + r.stderr)
        self.assertIn("index = cand2_index.json", r.stdout)
        self.assertIn(f"gate4 sealed pair: {self.fact}={self.sha[self.fact]}", r.stdout)
        check, scp, scp4, start = (x for x in c if x.split()[0] in ("ssh", "scp"))  # no run1 gpumem fetch
        self.assertIn("/home/ubuntu/gate4/out/job.lock", check)
        tmp = self.d / "tmp"
        up = (f"{tmp}/flow1_job.tgz {tmp}/engine.tgz {tmp}/upd1_index.tgz {tmp}/data1_index.sha256 "
              f"{tmp}/sets/g3_facts.json {tmp}/sets/g4_facts.json {tmp}/sets/old.json {self.fact} {self.scen} {self.g3f}")
        self.assertTrue(scp.endswith(up + " ubuntu@127.0.0.1:/home/ubuntu/"), scp)
        self.assertTrue(scp4.endswith(f" {self.g4f} ubuntu@127.0.0.1:/home/ubuntu/g4_facts.jsonl"), scp4)
        self.assertNotIn("simple", scp + scp4 + start)
        oks = (f"--sealed-ok {self.fact}={self.sha[self.fact]} --sealed-ok {self.scen}={self.sha[self.scen]} "
               f"--gate3-facts {self.g3f} --gate4-facts {self.g4f}")
        checks = self.py(c, "upload_check.py")
        self.assertEqual(len(checks), 2)
        self.assertTrue(all(x.endswith(f"--host /home/ubuntu/gate4 {oks} -- {up} {self.g4f}") for x in checks), checks)
        self.assertEqual(json.loads((tmp / "sets" / "g4_facts.json").read_text()),
                         [["g4_facts", "/home/ubuntu/gate4/sealed/g4_facts.jsonl"]])
        self.assertEqual(json.loads((tmp / "sets" / "g3_facts.json").read_text()),
                         [["g3_facts", "/home/ubuntu/gate4/sealed/facts.jsonl"]])
        switch = self.py(c, "rowprint_on")
        self.assertEqual(len(switch), 1)
        self.assertIn("one_series_on", switch[0])
        self.assertIn("rownum_on", switch[0])
        self.assertLess(c.index(self.py(c, "matrix.py verify")[0]), c.index(switch[0]))
        self.assertLess(c.index(switch[0]), c.index(checks[0]))
        order = ["mkdir -m 700 sealed", "mv g3_facts.json g4_facts.json old.json mvp10_holdout.jsonl questions.jsonl facts.jsonl "
                 "g4_facts.jsonl /home/ubuntu/gate4/sealed/", "chmod 600 sealed/*",
                 "sha256sum --quiet -c /home/ubuntu/data1_index.sha256",
                 f"FLOW1_GATE2=1 FLOW1_ROWS={G4_ROWS} FLOW1_DATA1=1 FLOW1_FINAL1=1 FLOW1_GATE3=1 FLOW1_GATE4=1 FLOW1_NEED_MIN=70 "
                 "setsid nohup bash gpu_flow1.sh '21:00' '210'"]
        self.assertEqual([start.index(x) for x in order], sorted(start.index(x) for x in order))
        self.assertIn("rm -f /home/ubuntu/mvp10_holdout.jsonl /home/ubuntu/questions.jsonl /home/ubuntu/facts.jsonl "
                      "/home/ubuntu/g4_facts.jsonl; ", start)
        self.assertNotIn("s1", start.split("FLOW1_ROWS=")[1].split()[0])  # no row mode: everything as shipped
        self.assertNotIn("DEXRAG_", start)  # W1 / W2 / S1 as shipped: no switch travels
        self.assertIn("--index-proof eval/flow1/cand2_index.json", self.py(c, "matrix.py pack")[0])
        self.assertIn(f"env FLOW1_LOCAL={self.fetch} FLOW1_HOST_OUT=/home/ubuntu/gate4/out", c)
        self.assertFalse(self.run1dir.exists())
        self.assertIn(" FLOW1_GATE3=1 ", start)  # the host job then copies gpumem_*.csv into out/gpumem/ (TestJob)

    @linux_host
    def test_gate4_a_failed_upload_of_either_scp_stops_the_host_and_removes_the_sealed_copies(self):
        r, c = self.launch("--upd1", "--gpu1", "--gate4", "21:00", "210", SCP_RC="1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("the upload failed", r.stdout)
        self.assertTrue(self.stopped(c, r))
        self.assertTrue([x for x in c if x.startswith("ssh ") and "/home/ubuntu/facts.jsonl /home/ubuntu/g4_facts.jsonl;" in x])
        bin_scp = self.d / "bin" / "scp"  # the first scp passes, the Gate-4 one fails
        bin_scp.write_text(bin_scp.read_text().replace('exit "${SCP_RC:-0}"', 'case "$*" in *g4_facts.jsonl) exit 1;; esac'))
        r, c = self.launch("--upd1", "--gpu1", "--gate4", "21:00", "210")
        self.assertEqual(r.returncode, 1)
        self.assertIn("the upload of the Gate-4 facts failed", r.stdout)
        self.assertTrue(self.stopped(c, r))
        self.assertFalse([x for x in c if "setsid nohup" in x])

    @linux_host
    def test_gate4_refuses_without_the_shipped_switches_other_sealed_paths_an_in_repo_fetch_and_the_gap(self):
        r, c = self.launch("--upd1", "--gpu1", "--gate4", "21:00", "210", SWITCH_RC="1")  # wrong engine switches
        self.assertEqual(r.returncode, 1)
        self.assertIn("expected W1 off, W2 on, C off", r.stdout)
        self.assertFalse(self.py(c, "upload_check.py"))
        self.assertFalse([x for x in c if x.startswith("scp ")])
        self.assertTrue(self.stopped(c, r))
        sealed = self.d / "truth1_input.jsonl"
        sealed.write_text('{"id": "s1"}\n')
        for args, kw in ((("--upd1", "--gpu1", "--gate4", "--sealed", "21:00", "210"), {}),
                         (("--upd1", "--gate2", "--gpu1", "--gate4", "21:00", "210"), {}),
                         (("--upd1", "--gate4", "21:00", "210"), {}),
                         (("--upd1", "--gpu1", "--gate4", "21:00", "210"), {"TRUTH1_SEALED": str(sealed)}),
                         (("--upd1", "--gpu1", "--gate4", "21:15", "210"), {}),
                         (("--upd1", "--gpu1", "--gate4", "21:00", "241"), {}),
                         (("--upd1", "--gpu1", "--gate4", "21:00", "210"), {"FLOW1_FETCH": "/data/Dexmart/rag/gpu_job/gate4"}),
                         (("--upd1", "--gpu1", "--gate4", "21:00", "210"), {"FLOW1_FETCH": "gpu_job/gate4"}),
                         (("--upd1", "--gpu1", "--gate4", "21:00", "210"), {"FLOW1_FETCH": "/data/gate4-sealed/../Dexmart/x"})):
            with self.subTest(args=args, kw=kw):
                r, c = self.launch(*args, **kw)
                self.assertEqual((r.returncode, c), (2, []), r.stdout + r.stderr)
        r, _ = self.launch("--upd1", "--gpu1", "--gate4", "--sealed", "21:00", "210")
        self.assertIn("--gate4 carries the Gate-4 and Gate-3 facts and the old sealed pair only", r.stdout)
        r, _ = self.launch("--upd1", "--gpu1", "--gate4", "21:00", "210", FLOW1_FETCH="/data/Dexmart/rag/gpu_job/gate4")
        self.assertIn("never into the repository", r.stdout)
        for kw, what in (({"FLOW1_GATE4_DIR": ""}, "--gate3 runs on /data/gate3-sealed/facts.jsonl only"),
                         ({"FLOW1_GATE3_DIR": ""}, "--gate4 runs on /data/gate4-sealed/facts.jsonl only")):
            with self.subTest(kw=kw):  # outside the tests (no FLOW1_TMP): only the real sealed paths ("" = the real one)
                env = {"FLOW1_TMP": "", "FLOW1_FACT": "", "FLOW1_SCENARIO": "", "FLOW1_FACT_SHA": "", "FLOW1_SCENARIO_SHA": ""}
                r, c = self.launch("--upd1", "--gpu1", "--gate4", "--dry-run", **(env | kw))
                self.assertEqual((r.returncode, c), (2, []), r.stdout)
                self.assertIn(what, r.stdout)
        for now in ((21, 40), (22, 20)):  # the 22:00 auto-stop: no start between 21:30 and 22:30
            with self.subTest(now=now):
                r, c = self.launch("--upd1", "--gpu1", "--gate4", "21:00", "210", now=now)
                self.assertEqual((r.returncode, c), (1, []), r.stdout)
                self.assertIn("nothing was sent to the host", r.stdout)
        r, c = self.launch("--upd1", "--gpu1", "--gate4", "21:00", "210", GIT_MISSING="cand2_index.json")
        self.assertEqual(r.returncode, 1)
        self.assertIn("the index proof eval/flow1/cand2_index.json is not a file HEAD tracks", r.stdout)
        self.assertTrue(self.stopped(c, r))

    @linux_host
    def test_gate4_a_night_start_after_2230_runs_to_the_next_days_deadline(self):
        r, c = self.launch("--upd1", "--gpu1", "--gate4", "21:00", "210", now=(22, 35))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("gpu_flow1.sh '21:00' '210'", [x for x in c if x.startswith("ssh ")][-1])

    @linux_host
    def test_gate4_dry_run_lists_the_upload_and_the_boot_times_and_sends_nothing(self):
        r, c = self.launch("--upd1", "--gpu1", "--gate4", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("gate4: the job must start by 19:50 Taiwan (deadline 21:00, 70 min needed); start the host by 19:40", r.stdout)
        self.assertIn("gate4: night: start the host at or after 22:30 Taiwan; started at 22:30 the job ends by about 23:50; "
                      "the latest boot of that night window is 19:40 the next day (deadline 21:00)", r.stdout)
        self.assertNotIn("run1_gpumem", r.stdout)
        self.assertIn(f"then {self.g4f} -> /home/ubuntu/g4_facts.jsonl (a scp of its own)", r.stdout)
        self.assertIn(f"FLOW1_ROWS={G4_ROWS} FLOW1_DATA1=1 FLOW1_FINAL1=1 FLOW1_GATE3=1 FLOW1_GATE4=1 FLOW1_NEED_MIN=70", r.stdout)
        self.assertIn(f"local: FLOW1_LOCAL={self.fetch} ", r.stdout)
        self.assertIn("DEXRAG_ROWNUM unset, DEXRAG_ROWPRINT unset, DEXRAG_ONESERIES=1", r.stdout)
        self.assertIn("gate4 dry run passed", r.stdout)
        self.assertIn("--gate4-facts", self.py(c, "upload_check.py")[0])
        self.assertFalse([x for x in c if x.split()[0] in ("ssh", "scp", "setsid", "env")])
        r, c = self.launch("--upd1", "--gpu1", "--gate4", "21:00", "66")
        self.assertEqual(r.returncode, 1)
        self.assertIn("< 70 min", r.stdout)
        self.assertFalse([x for x in c if x.startswith(("ssh ", "scp "))])
        r, c = self.launch("--upd1", "--gpu1", "--gate4", "--dry-run", now=(20, 40))
        self.assertEqual(r.returncode, 1)
        self.assertIn("gate4 dry run refused", r.stdout)
        r, c = self.launch("--upd1", "--gpu1", "--gate4", "--dry-run", "21:00", "241")
        self.assertEqual(r.returncode, 2)


class TestLauncherE2E(unittest.TestCase):
    """flow1s2_launch.sh --upd1 --gpu1 --e2e | --g5 (release-fp8, 2026-12-19): the preflight row first; --g5 carries the one
    sealed file, an invented set of 400 here."""
    launch = TestLauncherS2.launch
    tearDown = TestLauncherData1.tearDown
    py = TestLauncherData1.py
    stopped = TestLauncherData1.stopped
    SWITCHES = "DEXRAG_EVCTX=1 DEXRAG_EVQUOTE=1 DEXRAG_HR=1 DEXRAG_DEVICE=cuda"

    def setUp(self):
        TestLauncherData1.setUp(self)
        proof = self.repo / "eval" / "flow1" / "cand2_index.json"
        proof.unlink()
        proof.write_text((self.repo / "eval" / "flow1" / "data1_index.json").read_text())
        (self.repo / "eval" / "g5").mkdir()
        for name in ("preflight", "e2e"):
            (self.repo / "eval" / "g5" / f"{name}.jsonl").symlink_to(REPO / "eval" / "g5" / f"{name}.jsonl")
        # tar is a stub, so the unpacked engine is empty: python3 runs the real session.py in its place. The launcher starts
        # it under env -i (no STUB_LOG); a file named drop removes one switch first
        py3 = self.d / "bin" / "python3"
        py3.write_text(py3.read_text().replace('"$STUB_LOG"', f'"${{STUB_LOG:-{self.d}/stub.log}}"').replace("\n", f"""
case "$*" in *"session.py parity"*) [ ! -e {self.d}/drop ] || unset "$(cat {self.d}/drop)"
  exec /data/Dexmart/rag/.venv/bin/python {REPO}/eval/g5/session.py parity --env-only;; esac
""", 1))
        g5 = self.d / "gate5-sealed"
        g5.mkdir()
        self.g5f = g5 / "facts.jsonl"
        self.g5f.write_text("".join(json.dumps({"id": f"x{i}", "question": "invented gate5", "type": "fact"}) + "\n" for i in range(400)))
        self.env |= {"FLOW1_GATE5_DIR": str(g5)}

    @linux_host
    def test_e2e_carries_dev_questions_only_and_the_services_switches(self):
        r, c = self.launch("--upd1", "--gpu1", "--e2e", "21:00", "240")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("e2e estimate: 180 questions x 17 s + 20 min (vLLM load, encode, margin) + 53 min S5 = a hard stop of 124 min needed", r.stdout)
        start = [x for x in c if x.startswith("ssh ")][-1]
        self.assertIn("FLOW1_GATE2=1 FLOW1_ROWS=preflight:preflight.json:,e2e:e2e.json: FLOW1_DATA1=1 FLOW1_E2E=dev "
                      f"{self.SWITCHES} FLOW1_NEED_MIN=124 setsid nohup bash gpu_flow1.sh '21:00' '240'", start)
        sent = " ".join(x for x in c if x.split()[0] in ("ssh", "scp"))
        self.assertNotIn("gate5", sent)
        self.assertNotIn("facts", sent)
        self.assertIn(f"env FLOW1_LOCAL={self.fetch} FLOW1_HOST_OUT=/home/ubuntu/e2e/out", c)

    @linux_host
    def test_g5_carries_the_one_sealed_file_by_its_exact_path(self):
        r, c = self.launch("--upd1", "--gpu1", "--g5", "21:00", "240")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("invented", r.stdout + r.stderr)
        self.assertIn("g5 estimate: 467 questions x 17 s + 20 min (vLLM load, encode, margin) = a hard stop of 153 min needed", r.stdout)
        scp = next(x for x in c if x.startswith("scp "))
        self.assertTrue(scp.endswith(f" {self.g5f} ubuntu@127.0.0.1:/home/ubuntu/"), scp)
        self.assertEqual(scp.count("-sealed/"), 1)
        self.assertTrue(all(f"--gate5-facts {self.g5f} --" in x for x in self.py(c, "upload_check.py")))
        start = [x for x in c if x.startswith("ssh ")][-1]
        self.assertIn(f"FLOW1_ROWS=preflight:preflight.json:,g5_facts:g5_facts.json: FLOW1_DATA1=1 FLOW1_E2E=g5 {self.SWITCHES} ", start)
        self.assertIn("facts.jsonl /home/ubuntu/g5/sealed/; cd /home/ubuntu/g5; chmod 600 sealed/*", start)
        self.assertEqual(json.loads((self.d / "tmp" / "sets" / "g5_facts.json").read_text()), [["g5_facts", "/home/ubuntu/g5/sealed/facts.jsonl"]])
        r, c = self.launch("--upd1", "--gpu1", "--g5", "21:00", "240", SCP_RC="1")
        self.assertEqual(r.returncode, 1)
        self.assertTrue(self.stopped(c, r))
        self.assertTrue([x for x in c if x.startswith("ssh ") and "rm -f /home/ubuntu/facts.jsonl;" in x])

    @linux_host
    def test_dry_runs_pass_and_send_nothing(self):
        for mode in ("--e2e", "--g5"):
            with self.subTest(mode=mode):
                r, c = self.launch("--upd1", "--gpu1", mode, "--dry-run")
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn(f"{mode[2:]} dry run passed", r.stdout)
                self.assertNotIn("invented", r.stdout + r.stderr)
                self.assertFalse([x for x in c if x.split()[0] in ("ssh", "scp", "setsid", "env")])

    @linux_host
    def test_refusals(self):
        for mode in ("--e2e", "--g5"):
            (self.d / "drop").write_text("DEXRAG_HR")  # one switch fewer than the service
            r, c = self.launch("--upd1", "--gpu1", mode, "21:00", "240")
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("DEXRAG_HR: the session has None, the service '1'", r.stderr)
            self.assertFalse([x for x in c if x.startswith("scp ")])
            self.assertTrue(self.stopped(c, r))
            (self.d / "drop").unlink()
            for args in (("--sealed", "21:00", "240"), ("21:15", "240"), ("21:00", "241")):
                r, c = self.launch("--upd1", "--gpu1", mode, *args)
                self.assertEqual((r.returncode, c), (2, []), r.stdout)
        r, c = self.launch("--upd1", "--gpu1", "--g5", "21:00", "240", UPLOAD_RC="1")  # upload_check refuses the path (TestUploadCheck)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertFalse([x for x in c if x.startswith("scp ")])
        self.assertTrue(self.stopped(c, r))
        for kw in ({"FLOW1_FETCH": ""}, {"FLOW1_GATE5_DIR": ""}):  # outside the tests: the real path and the real fetch only
            r, c = self.launch("--upd1", "--gpu1", "--g5", "--dry-run", FLOW1_TMP="", **kw)
            self.assertEqual((r.returncode, c), (2, []), r.stdout)
            self.assertIn("--g5 runs on /data/gate5-sealed/facts.jsonl and fetches to /data/gate5-sealed/run only", r.stdout)


class TestRun1Engine(unittest.TestCase):
    """matrix.py pool_util / build_engine (GPU run 1 S3 rows: bge-m3 on the CPU), with invented engine parts."""

    def setUp(self):
        import importlib
        import sys
        import types
        sys.path.insert(0, str(REPO / "eval" / "flow1"))
        self.m = importlib.import_module("matrix")
        self.d = Path(tempfile.mkdtemp())
        self.saved = {k: sys.modules.get(k) for k in ("retrieve", "torch")}
        sys.modules["retrieve"] = types.SimpleNamespace(INDEX=self.d)
        sys.modules["torch"] = types.SimpleNamespace(get_num_threads=lambda: 8)

    def tearDown(self):
        import sys
        for k, v in self.saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
        shutil.rmtree(self.d)

    class Vec:
        def __init__(self, dtype="torch.float16"):
            self.dtype = dtype

        def float(self):
            return TestRun1Engine.Vec("torch.float32")

    def engine_cls(self, cache_loads=True):
        made = []

        class Engine:
            def __init__(self, device, sc=None):
                made.append((device, sc))
                self.sc = sc if sc is not None else "fallback"
                self.colb_vecs = [TestRun1Engine.Vec(), TestRun1Engine.Vec()] if cache_loads else None
                self.enc = lambda text: ([0.1], TestRun1Engine.Vec())
        return Engine, made

    def test_pool_of_a_card_with_bge_m3_on_the_cpu(self):
        total = 44.39  # an L40S as torch sees it
        util, gib = self.m.pool_util(32, total, True, 0.5)
        self.assertEqual(gib, round(32e9 / 2 ** 30 - 0.5 - self.m.RR_CARD_GIB, 2))
        self.assertEqual(util, round(gib / total, 4))
        util, gib = self.m.pool_util(24, total, False, 0.5)
        self.assertEqual(gib, round(24e9 / 2 ** 30 - 0.5, 2))  # 21.85: the LLM alone on a 24 GB card
        self.assertGreater(gib, 19.0e9 / 2 ** 30)  # the 27B int4 weights (19.0 GB) fit; the KV cache is what vLLM checks
        self.assertLess(self.m.pool_util(24, total, True, 0.5)[1], 19.0e9 / 2 ** 30)  # with the reranker they do not

    def test_both_switches_unset_build_the_engine_as_before(self):
        cls, made = self.engine_cls()
        engine, info = self.m.build_engine(cls, scorer=object(), env={})
        self.assertEqual((made, info), ([("cuda", None)], {"enc_device": "cuda", "rr_device": "cuda"}))
        self.assertEqual(engine.sc, "fallback")

    def test_cpu_encoder_takes_the_reranker_built_here_and_float32_vectors_and_refuses_every_fallback(self):
        sc = object()
        (self.d / "demo_m3_chunks.pt").write_text("cache")
        cls, made = self.engine_cls()
        engine, info = self.m.build_engine(cls, scorer=sc, env={"FLOW1_ENC_DEVICE": "cpu", "FLOW1_RR_DEVICE": "cuda"})
        self.assertEqual(made, [("cpu", sc)])
        self.assertIs(engine.sc, sc)
        self.assertEqual({v.dtype for v in engine.colb_vecs}, {"torch.float32"})
        self.assertEqual(engine.enc("q")[1].dtype, "torch.float32")
        self.assertEqual(info, {"enc_device": "cpu", "rr_device": "cuda", "chunk_cache": "loaded",
                                "colbert_dtype": "torch.float32", "torch_threads": 8})
        cls, made = self.engine_cls(cache_loads=False)  # the cache did not load: stored vectors would stand in
        with self.assertRaisesRegex(SystemExit, "did not load"):
            self.m.build_engine(cls, scorer=sc, env={"FLOW1_ENC_DEVICE": "cpu"})
        with self.assertRaisesRegex(SystemExit, "cpu or cuda"):
            self.m.build_engine(cls, scorer=sc, env={"FLOW1_ENC_DEVICE": "gpu"})
        (self.d / "demo_m3_chunks.pt").unlink()
        cls, made = self.engine_cls()
        with self.assertRaisesRegex(SystemExit, "is not there"):
            self.m.build_engine(cls, scorer=sc, env={"FLOW1_ENC_DEVICE": "cpu"})
        self.assertEqual(made, [])  # refused before the engine loads


class TestRun1Report(unittest.TestCase):
    """run1_report.py on invented rows: unchanged / changed / missing against pre1 by reply text, the s1_* gate count
    and the switch check, the judge rows (R2: all), tier.json."""

    def test_changed_unchanged_missing_gates_switch_and_judge_rows(self):
        import importlib
        import sys
        sys.path.insert(0, str(REPO / "eval" / "flow1"))
        m = importlib.import_module("run1_report")
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        run, pre = d / "run", d / "pre"
        qs = {s: {} for s in m.SETS}
        qs["dev150"] = {i: {"id": i, "question": f"q {i}", "expected_gate": "PASS", "notes": "x"} for i in ("a", "b", "c")}
        qs["dev_table"] = {"t": {"id": "t", "question": "q t", "answer_value": "5"}}
        qs["dev_sibling2"] = {"s": {"id": "s", "question": "q s"}}

        def row(i, s, text, gate=None, wall=5.0):
            return {"id": i, "set": s, "wall_s": wall, "reply": {"status": "answer", "reply": text, "flow": {"next": "finish"},
                    "timings": {"retrieval_s": 1.0, "llm_s": 3.0}, "trace": {"gate": gate}, "claims": []}}

        def put(base, name, rows, env=None, **extra):
            (base / name).mkdir(parents=True, exist_ok=True)
            (base / name / "matrix.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
            if env is not None:
                (base / name / "provenance.json").write_text(json.dumps({"env": env, **extra}))
        put(pre, "dev", [row("a", "dev150", "same"), row("b", "dev150", "old"), row("c", "dev150", "x")])
        put(pre, "dev_table", [row("t", "dev_table", "five")])
        put(run, "dev", [row("a", "dev150", "same"), row("b", "dev150", "new", "s1_same"),
                         {"id": "c", "set": "dev150", "error": "cut"}], {"DEXRAG_S1": "1"})
        put(run, "dev_table", [row("t", "dev_table", "five", "s1_differ")], {"DEXRAG_S1": "1"})
        put(run, "sib2_off", [row("s", "dev_sibling2", "sib")], {})
        put(run, "cpu_ret_t32", [row("a", "dev150", "same", wall=9.0), row("b", "dev150", "old"), row("t", "dev_table", "5 V")],
            {}, retrieval={"enc_device": "cpu"})
        (run / "cpu_ret_t32" / "tier.json").write_text(json.dumps({"tier": 32, "loaded": True}))
        (run / "cpu_ret_t24").mkdir()
        (run / "cpu_ret_t24" / "tier.json").write_text(json.dumps({"tier": 24, "loaded": False, "why": "vLLM exited", "vllm_log_tail": "x" * 5000}))
        rep, judge = m.report(run, pre, qs)
        dev = rep["rows"]["dev"]["sets"]["dev150"]
        self.assertEqual((dev["unchanged"], dev["changed_ids"], dev["missing_ids"]), (1, ["b"], ["c"]))
        self.assertEqual(rep["rows"]["dev_table"]["sets"]["dev_table"]["unchanged"], 1)
        self.assertEqual(rep["s1_gates_r1_total"], 2)
        self.assertTrue(all(v["ok"] for k, v in rep["switch_check"].items() if k != "r1_has_s1_gates"), rep["switch_check"])
        self.assertTrue(rep["switch_check"]["r1_has_s1_gates"])
        t32 = rep["rows"]["cpu_ret_t32"]
        self.assertEqual((t32["sets"]["dev150"]["changed_ids"], t32["sets"]["dev150"]["missing_ids"]), ([], ["c"]))
        self.assertEqual(t32["sets"]["dev_table"]["changed_ids"], ["t"])
        self.assertEqual((t32["tier"]["loaded"], t32["provenance"]["retrieval"]), (True, {"enc_device": "cpu"}))
        self.assertEqual(t32["latency"]["wall"]["n"], 3)
        self.assertEqual(rep["rows"]["cpu_ret_t24"]["tier"]["loaded"], False)
        self.assertLessEqual(len(rep["rows"]["cpu_ret_t24"]["tier"]["vllm_log_tail"]), 2000)
        self.assertEqual([x["id"] for x in judge["dev"]], ["b"])
        self.assertEqual([x["id"] for x in judge["sib2_off"]], ["s"])
        self.assertEqual([x["id"] for x in judge["cpu_ret_t32"]], ["t"])
        self.assertEqual(judge["cpu_ret_t32"][0]["answer_value"], "5")  # dev_table rows keep their key fields
        self.assertNotIn("notes", json.dumps(judge))
        put(run, "sib2_off", [row("s", "dev_sibling2", "sib", "s1_none")], {"DEXRAG_S1": "1"})  # the switch leaked into R2
        rep, _ = m.report(run, pre, qs)
        self.assertFalse(rep["switch_check"]["sib2_off"]["ok"])


class TestUploadCheck(unittest.TestCase):
    """eval/flow1/upload_check.py on real archives and a real git commit."""

    def test_windows_sealed_dirs(self):
        for path in (r"C:\data\mock-sealed\f", "D:/DATA/Mock-Sealed/f", r"\data\mock-sealed\f",
                     r"\\?\C:\Data\mock-SEALED\f", "//?/C:/data/mock-sealed/f"):
            with self.subTest(path=path):
                self.assertRegex(path, self.uc.SEALED_DIR)
        self.assertNotRegex(r"C:\data\mock-sealed-copy\f", self.uc.SEALED_DIR)

    def setUp(self):
        import sys
        sys.path.insert(0, str(REPO / "eval" / "flow1"))
        import upload_check
        self.uc = upload_check
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)  # Handles read-only Git objects on Windows.
        self.d = Path(tmp.name)
        self.repo = self.d / "repo"
        (self.repo / "eval").mkdir(parents=True)
        (self.repo / "flow.py").write_text("#\n")
        (self.repo / "eval" / "holdout_v1.jsonl").write_text("{}\n")  # a tracked historical file
        (self.repo / "docs").mkdir()
        (self.repo / "docs" / "手冊問題.md").write_text("x\n")  # git quotes such names unless -z
        g = ["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        subprocess.run(g + ["add", "."], check=True)
        subprocess.run(g + ["commit", "-qm", "x"], check=True)
        self.commit = subprocess.check_output(g + ["rev-parse", "HEAD"], text=True).strip()
        self.up = self.d / "up"
        self.up.mkdir()
        subprocess.run(g + ["archive", "--format=tar.gz", "-o", str(self.up / "engine.tgz"), "HEAD"], check=True)
        self.tgz("flow1_job.tgz", "eval/flow1/matrix.py", "eval/mvp3_dev.jsonl", "flow1_manifest.json")
        self.tgz("upd1_index.tgz", "index_mvp3/chunks.jsonl", "index/lookup_v3.jsonl")
        (self.up / "data1_index.sha256").write_text("")
        (self.up / "dev_sel.json").write_text(json.dumps([["dev_sel", "/home/ubuntu/data1/engine/eval/sel/dev_sel.jsonl"]]))

    def tgz(self, name: str, *members: str) -> Path:
        src = self.d / "src" / name
        for m in members:
            (src / m).parent.mkdir(parents=True, exist_ok=True)
            (src / m).write_text("{}\n")
        with tarfile.open(self.up / name, "w:gz") as t:
            for m in members:
                t.add(src / m, arcname=m)
        return self.up / name

    def check(self, *extra: Path, drop: str = "") -> list[str]:
        files = [f for f in sorted(self.up.iterdir()) if f.name != drop] + list(extra)
        return self.uc.check(files, self.commit, "/home/ubuntu/data1", self.repo)

    def test_the_session_list_passes_and_the_cli_says_so(self):
        self.assertEqual(self.check(), [])
        r = subprocess.run(["python3", str(REPO / "eval/flow1/upload_check.py"), "--commit", self.commit, "--host",
                            "/home/ubuntu/data1", "--repo", str(self.repo), "--", *sorted(self.up.iterdir())],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("upload check passed: 5 files", r.stdout)

    @unittest.skipIf(os.name == "nt", "Creating the test symlink requires Windows symlink privileges")
    def test_sealed_paths_gate_sets_and_sealed_members_are_refused(self):
        link = self.d / "innocent.jsonl"
        link.symlink_to("/data/mvp10-sealed/mvp10_holdout.jsonl")
        gate = self.d / "gate3_x"
        gate.mkdir()
        (gate / "q.jsonl").write_text("{}\n")
        for extra, want in ((Path("/data/mvp10-sealed/mvp10_holdout.jsonl"), "under a /data/*-sealed folder"),
                            (link, "under a /data/*-sealed folder"),
                            (gate / "q.jsonl", "names gate2 / gate3 / gate4 / sealed")):
            with self.subTest(extra=extra):
                self.assertTrue([b for b in self.check(extra) if want in b], self.check(extra))
        self.tgz("flow1_job.tgz", "eval/flow1/matrix.py", "sealed/questions.jsonl")
        self.assertTrue([b for b in self.check() if "flow1_job.tgz: members named like a sealed" in b])
        self.tgz("flow1_job.tgz", "eval/flow1/matrix.py")
        self.tgz("upd1_index.tgz", "index/gate2_facts.jsonl")
        self.assertTrue([b for b in self.check() if "upd1_index.tgz: members named like a sealed" in b])
        self.tgz("upd1_index.tgz", "index_mvp3/chunks.jsonl")
        self.tgz("engine.tgz", "flow.py", "eval/holdout_v1.jsonl", "eval/extra.jsonl")  # not git archive of the commit
        self.assertTrue([b for b in self.check() if "1 members the commit does not track" in b])
        (self.up / "engine.tgz").unlink()
        self.assertTrue([b for b in self.check() if "archives missing" in b])
        bad = self.d / "dev_bad.json"
        bad.write_text(json.dumps([["x", "/data/mvp10-sealed/mvp10_holdout.jsonl"]]))
        self.assertTrue([b for b in self.check(bad) if "not a sets file" in b])

    def test_gate3_facts_travel_only_by_their_exact_path_and_nothing_else_of_gate3(self):
        """--gate3 (S4, 2026-12-09): facts.jsonl of a gate3-sealed folder, by exact path; simple / advanced and Gate-2
        stay refused; a sets file may point at <host>/sealed/facts.jsonl only then."""
        g3 = self.d / "gate3-sealed"
        g3.mkdir()
        for n in ("facts.jsonl", "simple.jsonl"):
            (g3 / n).write_text('{"id": "x", "question": "invented"}\n')
        sets = self.d / "g3_facts.json"
        sets.write_text(json.dumps([["g3_facts", "/home/ubuntu/gate3/sealed/facts.jsonl"]]))
        ok = str((g3 / "facts.jsonl").resolve())
        files = [f for f in sorted(self.up.iterdir()) if f.name != "dev_sel.json"]  # its host is data1
        chk = lambda extra, g=ok: self.uc.check(files + extra, self.commit, "/home/ubuntu/gate3", self.repo, None, g)
        self.assertEqual(chk([g3 / "facts.jsonl", sets]), [])
        self.assertTrue([b for b in chk([g3 / "simple.jsonl"]) if "names gate2 / gate3 / gate4 / sealed" in b])
        self.assertTrue([b for b in chk([sets], None) if "not a sets file" in b])  # without the flag: refused
        self.assertTrue([b for b in chk([g3 / "facts.jsonl"], None) if "names gate2 / gate3 / gate4 / sealed" in b])
        self.assertTrue([b for b in chk([g3 / "simple.jsonl"], str(g3 / "simple.jsonl")) if "--gate3-facts is" in b])
        g2 = self.d / "gate2-sealed"
        g2.mkdir()
        (g2 / "facts.jsonl").write_text("{}\n")
        self.assertTrue([b for b in chk([g2 / "facts.jsonl"], str(g2 / "facts.jsonl")) if "--gate3-facts is" in b])
        r = subprocess.run(["python3", str(REPO / "eval/flow1/upload_check.py"), "--commit", self.commit, "--host",
                            "/home/ubuntu/gate3", "--repo", str(self.repo), "--gate3-facts", str(g3 / "facts.jsonl"), "--",
                            *files, g3 / "facts.jsonl", sets], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("the Gate-3 facts file at its exact path", r.stdout)
        self.assertNotIn("invented", r.stdout + r.stderr)

    def test_gate4_facts_travel_only_by_their_exact_path_and_beside_the_gate3_facts(self):
        """--gate4 (2026-12-16): facts.jsonl of a gate4-sealed folder, by exact path, as <host>/sealed/g4_facts.jsonl;
        every other gate4 path is refused, and neither --gate3-facts nor --gate4-facts takes the other gate's file."""
        g3, g4 = self.d / "gate3-sealed", self.d / "gate4-sealed"
        for g in (g3, g4):
            g.mkdir()
            for n in ("facts.jsonl", "simple.jsonl"):
                (g / n).write_text('{"id": "x", "question": "invented"}\n')
        host = "/home/ubuntu/gate4"
        sets3, sets4 = self.d / "g3_facts.json", self.d / "g4_facts.json"
        sets3.write_text(json.dumps([["g3_facts", f"{host}/sealed/facts.jsonl"]]))
        sets4.write_text(json.dumps([["g4_facts", f"{host}/sealed/g4_facts.jsonl"]]))
        ok3, ok4 = (str((g / "facts.jsonl").resolve()) for g in (g3, g4))
        files = [f for f in sorted(self.up.iterdir()) if f.name != "dev_sel.json"]  # its host is data1
        chk = lambda extra, a=ok3, b=ok4: self.uc.check(files + extra, self.commit, host, self.repo, None, a, b)
        self.assertEqual(chk([g4 / "facts.jsonl", g3 / "facts.jsonl", sets3, sets4]), [])
        self.assertTrue([b for b in chk([g4 / "simple.jsonl"]) if "names gate2 / gate3 / gate4 / sealed" in b])
        self.assertTrue([b for b in chk([g4 / "facts.jsonl"], ok3, None) if "names gate2 / gate3 / gate4 / sealed" in b])
        self.assertTrue([b for b in chk([sets4], ok3, None) if "not a sets file" in b])  # without the flag: refused
        self.assertTrue([b for b in chk([], ok3, ok3) if "--gate4-facts is" in b])  # the Gate-3 file is not Gate-4's
        self.assertTrue([b for b in chk([], ok4, ok4) if "--gate3-facts is" in b])  # and the other way round
        self.assertTrue([b for b in chk([], ok3, str(g4 / "simple.jsonl")) if "--gate4-facts is" in b])
        other = self.d / "gate3-sealed" / "x" / "gate4-sealed"
        other.mkdir(parents=True)
        (other / "facts.jsonl").write_text("{}\n")
        self.assertTrue([b for b in chk([], ok3, str(other / "facts.jsonl")) if "--gate4-facts is" in b])
        self.assertTrue([b for b in self.uc.check(files + [g4 / "facts.jsonl"], self.commit, host, self.repo,
                                                   {ok4: "0" * 64}, None, None) if "names gate2 / gate3 / gate4" in b])
        r = subprocess.run(["python3", str(REPO / "eval/flow1/upload_check.py"), "--commit", self.commit, "--host", host,
                            "--repo", str(self.repo), "--gate3-facts", ok3, "--gate4-facts", ok4, "--",
                            *files, g3 / "facts.jsonl", sets3, sets4, g4 / "facts.jsonl"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"upload: {g4 / 'facts.jsonl'} (", r.stdout)  # path and size only
        self.assertIn("the Gate-4 facts file at its exact path", r.stdout)
        self.assertNotIn("invented", r.stdout + r.stderr)

    def test_gate5_facts_travel_only_by_their_exact_path_and_alone(self):
        g5 = self.d / "gate5-sealed"
        g5.mkdir()
        for n in ("facts.jsonl", "other.jsonl"):
            (g5 / n).write_text('{"id": "x", "question": "invented"}\n')
        host, ok = "/home/ubuntu/g5", str((g5 / "facts.jsonl").resolve())
        sets = self.d / "g5_facts.json"
        sets.write_text(json.dumps([["g5_facts", f"{host}/sealed/facts.jsonl"]]))
        files = [f for f in sorted(self.up.iterdir()) if f.name != "dev_sel.json"]
        chk = lambda extra, g=ok, **kw: self.uc.check(files + extra, self.commit, host, self.repo, gate5_facts=g, **kw)
        self.assertEqual(chk([g5 / "facts.jsonl", sets]), [])
        self.assertTrue([b for b in chk([g5 / "facts.jsonl"], None) if "the path names" in b])
        self.assertTrue([b for b in chk([sets], None) if "not a sets file" in b])
        self.assertTrue([b for b in chk([g5 / "other.jsonl"]) if "the path names" in b])
        for wrong in (str(g5 / "other.jsonl"), str(self.d / "gate4-sealed" / "facts.jsonl"), str(self.d / "facts.jsonl")):
            self.assertTrue([b for b in chk([], wrong) if "--gate5-facts is" in b], wrong)
        self.assertTrue([b for b in chk([], sealed_ok={"/x": "0" * 64}) if "--gate5-facts is" in b])  # with no other sealed file

    def test_index_proof_write_refuses_a_commit_that_is_not_head(self):
        out = self.d / "p.json"
        cli = ["python3", str(REPO / "eval/flow1/data1_index_check.py"), "--write", str(out)]
        r = subprocess.run(cli + ["00227ab"], cwd=REPO, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("00227ab is not HEAD", r.stderr)
        self.assertFalse(out.exists())
        r = subprocess.run(cli + ["no-such-commit"], cwd=REPO, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        head = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, text=True).strip()
        r = subprocess.run(cli + [head], cwd=REPO, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(out.read_text())["built_at_commit"], head)

    def test_final1_allows_exactly_the_pinned_pair_and_nothing_else_sealed(self):
        import hashlib
        pair = self.d / "x-sealed"
        pair.mkdir()
        fact, scen = pair / "mvp10_holdout.jsonl", pair / "questions.jsonl"
        fact.write_text("{}\n")
        scen.write_text("{}\n\n")
        ok = {str(f.resolve()): hashlib.sha256(f.read_bytes()).hexdigest() for f in (fact, scen)}
        old = self.d / "old.json"
        old.write_text(json.dumps([["sealed_fact", "/home/ubuntu/data1/sealed/mvp10_holdout.jsonl"],
                                   ["sealed_scenario", "/home/ubuntu/data1/sealed/questions.jsonl"]]))
        files = sorted(self.up.iterdir()) + [old, fact, scen]
        self.assertEqual(self.uc.check(files, self.commit, "/home/ubuntu/data1", self.repo, ok), [])
        self.assertTrue([b for b in self.check(old, fact) if "not a sets file" in b or "names gate2 / gate3 / gate4 / sealed" in b])
        bad = dict(ok, **{str(fact.resolve()): "0" * 64})
        self.assertTrue([b for b in self.uc.check(files, self.commit, "/home/ubuntu/data1", self.repo, bad)
                         if "sha256 is not the pinned one" in b])
        for extra, want in ((Path("/data/gate2-sealed/facts.jsonl"), "under a /data/*-sealed folder"),
                            (Path("/data/flow1-sealed/scenario/other.jsonl"), "under a /data/*-sealed folder")):
            self.assertTrue([b for b in self.uc.check(files + [extra], self.commit, "/home/ubuntu/data1", self.repo, ok)
                             if want in b])
        gate = self.d / "gate3" / "mvp10_holdout.jsonl"  # allowed by path, still refused for its gate name
        gate.parent.mkdir()
        gate.write_text("{}\n")
        g_ok = {str(gate.resolve()): hashlib.sha256(gate.read_bytes()).hexdigest()}
        self.assertTrue([b for b in self.uc.check([*self.up.iterdir(), gate], self.commit, "/home/ubuntu/data1", self.repo, g_ok)
                         if "names gate2 / gate3" in b])
        stray = self.d / "stray.json"
        stray.write_text(json.dumps([["x", "/home/ubuntu/data1/sealed/facts.jsonl"]]))
        self.assertTrue([b for b in self.uc.check(files + [stray], self.commit, "/home/ubuntu/data1", self.repo, ok)
                         if "stray.json: not a sets file" in b])
        cli = ["python3", str(REPO / "eval/flow1/upload_check.py"), "--commit", self.commit, "--host", "/home/ubuntu/data1",
               "--repo", str(self.repo)]
        r = subprocess.run(cli + [f"--sealed-ok={fact}={ok[str(fact.resolve())]}", f"--sealed-ok={scen}={ok[str(scen.resolve())]}",
                                  "--", *map(str, files)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("2 allowed sealed file(s) at their pinned sha256", r.stdout)
        r = subprocess.run(cli + [f"--sealed-ok={fact}=abc", "--", *map(str, files)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


class TestData1Report(unittest.TestCase):
    """eval/flow1/data1_report.changed: what goes to the judges against dev session 2."""

    def test_only_new_items_and_changed_question_or_reply_texts_are_sent(self):
        import sys
        sys.path.insert(0, str(REPO / "eval" / "flow1"))
        import data1_report as d1
        q = lambda i, text: {"id": i, "question": text, "expected_gate": "PASS", "notes": "n"}
        r = lambda text: {"set": "dev_neg", "reply": {"status": "answer", "reply": text, "flow": {"next": "finish"}, "claims": []}}
        now = {"dev_neg": {"a": q("a", "Q"), "b": q("b", "Q2 edited"), "c": q("c", "Q"), "d": q("d", "Q")}}
        prev_q = {"dev_neg": {"a": q("a", "Q"), "b": q("b", "Q2"), "c": q("c", "Q")}}
        got = {"a": r("same"), "b": r("same"), "c": r("new text"), "d": r("x")}
        prev = {"a": r("same"), "b": r("same"), "c": r("old text")}
        now["dev_neg"]["e"], prev_q["dev_neg"]["e"] = q("e", "Q"), q("e", "Q") | {"expected_gate": "ABSTAIN"}  # key fixed
        now["dev_neg"]["f"], prev_q["dev_neg"]["f"] = q("f", "Q"), q("f", "Q") | {"notes": "only the notes"}
        now["dev_neg"]["g"], prev_q["dev_neg"]["g"] = q("g", "Q"), q("g", "Q")  # key fixed after dev2 ran, before judging
        got.update(e=r("same"), f=r("same"), g=r("same"))
        prev.update(e=r("same"), f=r("same"), g=r("same"))
        judged = {"g": q("g", "Q") | {"expected_gate": "CLARIFY", "status": "answer", "reply": "same"}}
        items, why = d1.changed("dev_neg", got, prev, now, prev_q, judged)
        self.assertEqual(why, {"same": 2, "question_changed": 1, "reply_changed": 1, "new": 1, "key_changed": 2})
        self.assertEqual([x["id"] for x in items], ["b", "c", "d", "e", "g"])
        now["dev_neg"]["h"], prev_q["dev_neg"]["h"], prev["h"] = q("h", "Q"), q("h", "Q"), r("same")  # cut: no row
        now["dev_neg"]["i"], prev_q["dev_neg"]["i"], prev["i"] = q("i", "Q"), q("i", "Q"), r("same")
        got["i"] = {"id": "i", "set": "dev_neg", "error": "deadline"}  # an error row is no reply
        items, why = d1.changed("dev_neg", got, prev, now, prev_q, judged)
        self.assertEqual((why["missing"], why["missing_ids"], why["same"]), (2, ["h", "i"], 2))  # never "same"
        self.assertNotIn("h", [x["id"] for x in items] + [x["id"] for x in items])
        self.assertNotIn("notes", items[0])
        self.assertEqual({k: items[1][k] for k in ("status", "next", "reply", "cited")},
                         {"status": "answer", "next": "finish", "reply": "new text", "cited": []})


RSYNC = r'''[ -n "${RSYNC_HOLD:-}" ] && { touch "$RSYNC_HOLD"; /usr/bin/sleep 30; }
[ "${RSYNC_RC:-0}" = 0 ] || exit "$RSYNC_RC"
cp -a "$FAKE_HOST/." "${@: -1}"'''
WATCH_SLEEP = SLEEP + r'''
[ -z "${DONE_ON_SLEEP:-}" ] || printf '{"session":"%s","exit_status":0}\n' "$(cat "$FAKE_HOST/STARTED")" > "$FAKE_HOST/DONE"'''
AWS = r'''[ "${AWS_RC:-0}" = 0 ] || { echo "Error when retrieving token from sso: Token has expired" >&2; exit "$AWS_RC"; }
n=$(grep -c "^aws " "$STUB_LOG")
if [ "$n" -ge "${STOPPED_AT:-1}" ]; then echo stopped; else echo stopping; fi'''


class TestPre1Report(unittest.TestCase):
    """eval/flow1/pre1_report.py on invented rows for the real question ids (their fields only, no verdict)."""

    def test_new_set_mechanics_and_missing_items(self):
        import sys
        sys.path.insert(0, str(REPO / "eval" / "flow1"))
        import pre1_report as pr
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        qs = {n: pr.questions(rel) for n, rel in pr.SETS.items()}
        sib = next(q for q in qs["dev_sibling"].values() if q.get("trap") and pr.value_in(q.get("trap_value"), "") is False
                   and pr.value_in(q.get("answer_value"), "") is False and (q["trap"]["doc_id"], q["trap"]["page"]) not in pr.gold(q))
        both = next(q for q in qs["dev_sibling"].values() if q["id"] != sib["id"] and pr.value_in(q.get("trap_value"), "") is False
                    and pr.value_in(q.get("answer_value"), "") is False)
        short = qs["dev_sibling"]["ds2-033"]  # trap W: a string test cannot tell
        uns = list(qs["dev_unstated"])[:4]
        lay = next(q for q in qs["dev_layout"].values() if q.get("expected_gate") == "PASS")
        lay4 = qs["dev_layout"]["dl-022"]  # answer 4: 不可測

        def row(i, status, text, claims=(), dropped=(), nxt="finish"):
            return {"id": i, "reply": {"status": status, "reply": text, "claims": list(claims), "flow": {"next": nxt},
                                       "trace": {"dropped": list(dropped)}}, "fact": {"trace": {"dropped": list(dropped)}},
                    "wall_s": 5.0}
        trap = sib["trap"]
        rows = {"dev_sibling": [row(sib["id"], "answer", f"值是 {sib['trap_value']}",
                                    [{"doc_id": trap["doc_id"], "pages": [trap["page"], trap["page"]], "quote": "q"}]),
                                row(both["id"], "answer", f"新版 {both['answer_value']}，舊版 {both['trap_value']}"),
                                row(short["id"], "answer", "U V W 三相")],
                "dev_unstated": [row(uns[0], "answer", "孔徑 3 mm"), row(uns[1], "abstain", "手冊沒有寫"),
                                 row(uns[2], "answer", "請洽工程部", nxt="handoff"), row(uns[3], "answer", "接頭是 JST GH 系列")],
                "dev_layout": [row(lay["id"], "abstain", "找不到", dropped=[{"reason": "numbers not in quote: 30461610h", "text": "t"}]),
                               row(lay4["id"], "answer", "第 4 頁有 4 個")]}
        for name, rs in rows.items():
            (d / name).mkdir()
            (d / name / "matrix.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rs))
        rep = pr.report(d)
        s = rep["dev_sibling"]
        self.assertEqual((s["trap_page_hit"], s["gold_page_hit"]), ([sib["id"]], []))
        self.assertEqual(len(s["missing_ids"]), len(qs["dev_sibling"]) - 3)  # no row: missing, never a pass
        self.assertEqual((s["trap_only_in_reply"], s["both_in_reply"], s["answer_only_in_reply"]), ([sib["id"]], [both["id"]], []))
        self.assertEqual(s["value_untestable"], ["ds2-033"])  # "U V W" is not a trap hit
        same = sorted(i for i, q in qs["dev_sibling"].items() if (q["trap"]["doc_id"], q["trap"]["page"]) in pr.gold(q))
        self.assertEqual(s["trap_on_a_gold_page"], same)  # there a page hit cannot tell them apart: the values do
        u = rep["dev_unstated"]
        self.assertEqual(u["answered_with_number"], [uns[0]])
        self.assertEqual(u["abstain_or_handoff"], sorted(uns[1:3]))  # by status / next
        self.assertEqual(u["answered_without_number"], [uns[3]])
        l = rep["dev_layout"]
        self.assertEqual((l["answer_to_abstain"], l["numbers_not_in_quote_drops"]), ([lay["id"]], {lay["id"]: 1}))
        self.assertEqual(l["answer_value_in_reply"], [])
        self.assertEqual(l["value_untestable"], ["dl-022"])
        self.assertNotIn(lay["id"], l["missing_ids"])
        (d / "dev_layout" / "matrix.jsonl").write_text(json.dumps({"id": lay["id"], "error": "cut"}) + "\n")
        self.assertIn(lay["id"], pr.report(d)["dev_layout"]["missing_ids"])  # an error row is missing too


class TestWatcher(unittest.TestCase):
    """flow1_watch.sh itself: it fetches, reports the instance state, and never changes the host."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.host = self.d / "host"
        (self.host / "complete1").mkdir(parents=True)
        (self.host / "matrix.jsonl").write_text('{"id":"a"}\n')
        (self.host / "STARTED").write_text("20261111T180000-22\n")
        self.local = self.d / "local"
        self.env = os.environ | stubs(self.d, rsync=RSYNC, sleep=WATCH_SLEEP, date=DATE, aws=AWS) | {
            "FAKE_HOST": str(self.host), "FAKE_NOW_FILE": str(self.d / "now"), "FLOW1_LOCAL": str(self.local)}
        (self.d / "now").write_text(str(tw(19, 0)))

    def tearDown(self):
        shutil.rmtree(self.d)

    def watch(self, *args, **env):
        return subprocess.run(["bash", str(REPO / "flow1_watch.sh"), *args], env=self.env | env, capture_output=True, text=True,
                              timeout=60)

    def wlog(self) -> str:
        return (self.local / "watch.log").read_text()

    @linux_host
    def test_a_done_of_an_earlier_session_does_not_end_it_and_the_state_is_reported_until_stopped(self):
        (self.local / "out").mkdir(parents=True)
        (self.local / "out" / "DONE").write_text('{"session":"20261110T180000-11","exit_status":0}\n')  # the last session's
        r = self.watch(DONE_ON_SLEEP="1", STOPPED_AT="3")
        self.assertEqual(r.returncode, 0, self.wlog())
        c = calls(self.d)
        self.assertEqual(c.count("sleep 60"), 1)  # one more round: the fetch that brought this session's DONE
        self.assertEqual(json.loads((self.local / "out" / "DONE").read_text())["session"], "20261111T180000-22")
        self.assertEqual((self.local / "out" / "matrix.jsonl").read_text(), '{"id":"a"}\n')
        log = self.wlog()
        self.assertEqual((log.count("instance state: stopping"), log.count("instance state: stopped")), (2, 1))
        aws = [x for x in c if x.startswith("aws")]
        self.assertTrue(len(aws) == 3 and all(" ec2 describe-instances " in x for x in aws))  # it reads the state, nothing else
        self.assertTrue(all("--exclude=job.lock" in x and x.endswith(f"{self.local}/out/") for x in c if x.startswith("rsync")))

    @linux_host
    def test_an_unreadable_or_running_state_is_never_reported_as_stopped(self):
        (self.host / "DONE").write_text('{"session":"20261111T180000-22"}\n')
        r = self.watch(AWS_RC="255")
        self.assertEqual(r.returncode, 2)
        log = self.wlog()
        self.assertEqual(log.count("instance state UNKNOWN (aws failed: Error when retrieving token from sso: Token has expired)"), 20)
        self.assertNotIn("instance state: ", log)
        self.assertIn("HOST NOT CONFIRMED STOPPED after 10 min", log)
        (self.local / "watch.log").unlink()
        r = self.watch(STOPPED_AT="999")
        self.assertEqual((r.returncode, self.wlog().count("instance state: stopping")), (2, 20))
        self.assertNotIn("instance state: stopped", self.wlog())

    @linux_host
    def test_a_dropped_tunnel_is_retried_and_given_up_after_30_minutes_or_at_22_05(self):
        r = self.watch(RSYNC_RC="255")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(calls(self.d).count("sleep 60"), 30)
        self.assertIn("no connection for 30 min", self.wlog())
        self.assertIn("instance state: stopped", self.wlog())  # what AWS says, so the PM knows whether to boot for the fetch
        (self.d / "now").write_text(str(tw(22, 4)))
        (self.d / "stub.log").unlink()
        r = self.watch(NO_TZDATA="1")  # connected, the job never finishes: the schedule has stopped the host
        self.assertEqual((r.returncode, calls(self.d).count("sleep 60")), (1, 1))
        self.assertIn("past 22:05 Taiwan", self.wlog())

    @linux_host
    def test_a_night_session_after_2230_is_not_ended_by_the_2205_rule(self):
        """S4 (2026-12-09): the rule holds 22:05-22:30 only; a --gate3 night session starts at or after 22:30."""
        for h, m, ends_at_2205 in ((22, 10, True), (22, 40, False), (1, 0, False)):
            with self.subTest(at=(h, m)):
                (self.d / "now").write_text(str(tw(h, m)))
                (self.d / "stub.log").unlink(missing_ok=True)
                (self.local / "watch.log").unlink(missing_ok=True)
                r = self.watch(RSYNC_RC="255")  # no connection: only the 30-minute rule may end it after 22:30
                self.assertEqual(r.returncode, 1)
                self.assertEqual("past 22:05 Taiwan" in self.wlog(), ends_at_2205, self.wlog())
                self.assertEqual("no connection for 30 min" in self.wlog(), not ends_at_2205)

    @linux_host
    def test_once_fetches_what_is_on_the_host_disk_and_says_when_it_could_not(self):
        r = self.watch("--once", STOPPED_AT="999")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn(f"fetched to {self.local}/out/", r.stdout)
        self.assertIn("instance state: stopping", r.stdout)
        self.assertTrue((self.local / "out" / "matrix.jsonl").exists())
        r = self.watch("--once", RSYNC_RC="12")
        self.assertEqual(r.returncode, 1)
        self.assertIn("fetch failed", r.stdout)
        self.assertNotIn("fetched to", r.stdout)
        self.assertEqual(self.watch("--bogus").returncode, 2)

    @linux_host
    def test_a_killed_watcher_does_not_block_the_next_one(self):
        (self.host / "DONE").write_text('{"session":"20261111T180000-22"}\n')
        hold = self.d / "holding"
        first = subprocess.Popen(["bash", str(REPO / "flow1_watch.sh")], env=self.env | {"RSYNC_HOLD": str(hold)},
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            for _ in range(100):
                if hold.exists():
                    break
                time.sleep(0.1)
            self.assertTrue(hold.exists())
            r = self.watch()
            self.assertEqual((r.returncode, r.stdout.strip()), (1, "flow1 watcher already running"))  # a live one holds the lock
            os.kill(first.pid, signal.SIGKILL)  # kill -9: no exit trap runs; its rsync child is still running
            first.wait(10)
            r = self.watch()
            self.assertEqual(r.returncode, 0, r.stdout)
        finally:
            try:
                os.killpg(first.pid, signal.SIGKILL)
            except OSError:
                pass


if __name__ == "__main__":
    unittest.main()
