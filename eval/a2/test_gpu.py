"""gpu_a2.sh stops the host by itself: at the end, on a failure, at the time limit, without its launcher. Everything it
could reach (ssh, rsync, sudo, shutdown, systemd, aws, git) is a fake first on PATH, and the fake host is a folder. The
script is a copy whose paths point into that folder. No AWS, no ssh, no GPU, nothing here shuts a machine down."""
import os
import signal
import subprocess as sp
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "gpu_a2.sh"
FAKE = {
    "ssh": '[[ ! -e $D/down ]] || exit 255\ncmd=${!#}\n[[ $(cat $D/mode) != no-upload || $cmd != *"tar xf"* ]] || exit 1\n'
           '[[ $(cat $D/mode) != no-ssh ]] || exit 255\ncd $D/host && exec bash -c "$cmd"',
    "rsync": '[[ ! -e $D/down ]] || exit 255\nfrom=${@: -2:1}\nexec cp -r "${from#*:}." "${!#}"',
    # what the laptop holds when the host goes down
    "sudo": 'echo "sudo $* | here: $(ls $D/out 2>/dev/null | tr "\\n" " ")" >>$D/log\n[[ $1 != shutdown ]] || touch $D/down',
    "git": 'case $1 in status) ! grep -q dirty $D/mode || echo " M x";; rev-parse) echo 0123abc;;\n'
           'archive) tar czf "$4" -C $D engine-file;; esac',
    "sleep": "exec /usr/bin/sleep 0.05",
    "date": 'if [[ $* == +%T && $TZ == Asia/Taipei ]]; then cat $D/clock; else exec /usr/bin/date "$@"; fi',
    **{name: f'echo "{name} $*" >>$D/log' for name in ("shutdown", "poweroff", "reboot", "halt", "systemd-run", "aws")},
    "systemctl": "exit 1",  # no demo unit
}
MODEL = """case $(cat $D/mode) in
fail) exit 7;;
hang) exec /usr/bin/sleep 60;;
slow) touch $D/running; /usr/bin/sleep 1.5;;
esac
echo reply >dev/off.jsonl"""


class Box:
    def __init__(self, d):
        self.d, self.env = d, {"PATH": f"{d}/bin:/usr/bin:/bin", "D": str(d), "HOME": str(d), "TMPDIR": str(d / "tmp")}
        for x in ("bin", "tmp", "host/rag/.venv-llm/bin", "laptop"):
            (d / x).mkdir(parents=True)
        (d / "engine-file").write_text("engine\n")
        for name, body in FAKE.items():
            self.program(d / "bin" / name, body)
        self.program(d / "host/rag/.venv-llm/bin/python", MODEL)
        self.program(d / "laptop/python", 'echo "{}" >"${!#}"')  # eval.a2.run rows
        text = SCRIPT.read_text("utf-8")
        for old, new in (("/home/ubuntu", f"{d}/host"), ("/data/Dexmart/rag/gpu_job/a2/", f"{d}/out/"), ("/data/Dexmart/rag/.venv/bin/python", f"{d}/laptop/python")):
            assert old in text
            text = text.replace(old, new)
        assert "/home/ubuntu" not in text and "/data/Dexmart" not in text
        (d / "laptop/gpu_a2.sh").write_text(text)
        self.mode("ok")
        self.clock("12:00:00")
        for name in FAKE:  # fail closed: a missing fake would reach the real program
            assert sp.run(["bash", "-c", f"command -v {name}"], env=self.env, capture_output=True, text=True).stdout.strip() == f"{d}/bin/{name}"

    @staticmethod
    def program(path, body):
        path.write_text("#!/bin/bash\n" + body + "\n")
        path.chmod(0o755)

    def mode(self, name):
        (self.d / "mode").write_text(name + "\n")

    def clock(self, taiwan_time):
        (self.d / "clock").write_text(taiwan_time + "\n")

    def run(self, *args, where="laptop"):
        return sp.run(["bash", "gpu_a2.sh", *map(str, args)], cwd=self.d / where, env=self.env, capture_output=True, text=True, timeout=60)

    def log(self):
        return (self.d / "log").read_text().splitlines() if (self.d / "log").exists() else []

    def stops(self):
        return [x for x in self.log() if x.startswith("sudo shutdown -h now")]

    def wait_stop(self):
        for _ in range(200):
            if self.stops():
                return
            time.sleep(.1)
        raise AssertionError("the host was never stopped")

    def unfinished_run(self, boot):
        (self.d / "host/a2/dev").mkdir(parents=True)
        (self.d / "host/a2/logs").mkdir()
        (self.d / "host/a2/BOOT").write_text(boot)


@pytest.fixture
def box(tmp_path):
    b = Box(tmp_path)
    yield b
    assert not [x for x in b.log() if x.startswith("aws")]  # as gpu_value.sh: the host shuts itself down, no AWS call


def test_a_good_run_brings_the_results_back_and_then_stops_the_host(box):
    got = box.run()
    box.wait_stop()
    assert got.returncode == 0, got.stderr
    timer, *stops = box.log()
    assert timer.startswith("sudo systemd-run") and "--on-active=5400s /usr/sbin/shutdown -h now" in timer
    assert len(stops) == 1 and "DONE" in stops[0] and "off.jsonl" in stops[0]
    assert (box.d / "out/off.jsonl").read_text() == "reply\n" and (box.d / "out/logs/driver.log").exists()


def test_a_failed_run_brings_its_logs_back_and_stops_the_host(box):
    box.mode("fail")
    assert box.run().returncode == 7
    box.wait_stop()
    assert "DONE" in box.stops()[0] and (box.d / "out/logs/driver.log").exists()


@pytest.mark.parametrize("mode, args", [("no-upload", []), ("dirty", []), ("ok", ["5"]), ("ok", ["abc"])])
def test_a_failure_before_the_job_runs_stops_the_host(box, mode, args):
    box.mode(mode)
    assert box.run(*args).returncode != 0
    assert len(box.stops()) == 1 and not list((box.d / "tmp").iterdir())


@pytest.mark.parametrize("clock, cap, runs", [
    ("20:25:00", 90, True), ("20:25:01", 90, False), ("21:45:00", 10, True), ("21:46:00", 10, False), ("08:09:09", 180, True),
    ("21:57:00", 10, False), ("22:30:00", 90, True)])  # after the daily stop at 22:00 the next one is tomorrow's
def test_a_run_that_would_end_after_2155_is_refused(box, clock, cap, runs):
    box.clock(clock)
    got = box.run(cap)
    box.wait_stop()
    assert (got.returncode == 0) is runs and (box.d / "host/a2").exists() is runs
    assert runs or got.returncode == 2 and "21:55" in got.stderr and len(box.stops()) == 1


def test_a_host_that_cannot_be_reached_is_said(box):
    box.mode("no-ssh")
    got = box.run()
    assert got.returncode != 0 and "check that the host stops" in got.stderr


def test_a_run_past_its_time_is_ended_and_the_host_stops_before_the_timer(box):
    box.mode("no-upload")
    box.run()
    host = box.d / "host/a2"
    (box.d / "log").unlink()
    (box.d / "down").unlink()
    box.mode("hang")
    for name, text in (("commit", "x"), ("rows.jsonl", "{}"), ("f", "f")):
        (host / name).write_text(text)
    sp.run("tar czf engine.tgz f; tar czf data.tgz f; sha256sum f >index.sha256; sha256sum f >inputs.sha256; cp ../../laptop/gpu_a2.sh .", shell=True, cwd=host, check=True)
    end = int(time.time()) + 183
    got = box.run("--host", end, where="host/a2")
    assert got.returncode == 124 and (host / "dev/DONE").read_text() == "124\n"
    assert len(box.stops()) == 1 and time.time() < end - 120


def test_the_host_stops_without_its_launcher_and_the_results_can_be_fetched_later(box):
    box.mode("slow")
    launcher = sp.Popen(["bash", "gpu_a2.sh"], cwd=box.d / "laptop", env=box.env, stdout=sp.DEVNULL, stderr=sp.DEVNULL, start_new_session=True)
    while not (box.d / "running").exists():
        assert launcher.poll() is None
        time.sleep(.02)
    os.killpg(launcher.pid, signal.SIGKILL)
    launcher.wait()
    assert not box.stops()
    box.wait_stop()
    assert not (box.d / "out/DONE").exists() and (box.d / "host/a2/dev/off.jsonl").exists()
    (box.d / "down").unlink()  # started again
    assert box.run("--fetch").returncode == 0 and (box.d / "out/off.jsonl").exists()
    assert len(box.stops()) == 2 and "off.jsonl" in box.stops()[1]


def test_a_run_still_going_is_left_alone(box):
    box.unfinished_run(Path("/proc/sys/kernel/random/boot_id").read_text())
    for args in ([], ["5"], ["--fetch"]):
        assert box.run(*args).returncode == 3
    assert box.log() == []


def test_the_boot_id_is_compared_by_its_text(tmp_path):
    """No host needed: line `idle` alone. A file in /proc has size 0, and cmp of diffutils 3.10 compares the sizes first."""
    line = next(x for x in SCRIPT.read_text("utf-8").splitlines() if x.startswith("idle="))
    (tmp_path / "a2/dev").mkdir(parents=True)
    (tmp_path / "boot_id").write_text("this boot\n", "utf-8", newline="\n")
    sh = """root=a2
cmp() { for x; do [[ $x != boot_id ]] || return 1; done; command cmp "$@"; }
export -f cmp
""" + line.replace("/proc/sys/kernel/random/boot_id", "boot_id") + '\nbash -c "$idle"'
    for boot, going in (("this boot\n", 3), ("another boot\n", 0), (None, 0)):
        (tmp_path / "a2/BOOT").unlink(missing_ok=True)
        if boot:
            (tmp_path / "a2/BOOT").write_text(boot, "utf-8", newline="\n")
        assert sp.run(["bash", "-c", sh], cwd=tmp_path).returncode == going, boot


def test_a_run_cut_short_by_a_power_off_does_not_block_the_next(box):
    box.unfinished_run("another boot\n")
    assert box.run("--fetch").returncode == 1 and len(box.stops()) == 1
    (box.d / "down").unlink()
    assert box.run().returncode == 0
    box.wait_stop()
    assert len(list((box.d / "host").glob("a2-*"))) == 1


def test_a_dry_run_reaches_no_host(box):
    box.mode("no-ssh")
    assert box.run("--dry-run").returncode == 0 and box.log() == []
