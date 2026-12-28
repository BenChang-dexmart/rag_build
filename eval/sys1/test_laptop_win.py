"""gpu_up.sh and demo_up.sh under Git Bash on the Windows laptop, with fake aws and ssh. No real AWS, no real ssh.

The fakes keep the shape of the real programs: `aws ssm start-session` runs a child ("the plugin") that holds the
local port, and `ssh -N -L` holds its forward port while its connection to the SSM port lives. Tunnel windows are real
console windows (conhost.exe); they show up on the desktop while a test runs.
    .venv/Scripts/python.exe -m pytest eval/sys1/test_laptop_win.py
"""
import ctypes
import ctypes.wintypes as W
import datetime as dt
import os
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
from pathlib import Path

if os.name != "nt":
    raise unittest.SkipTest("requires Windows Git Bash")

import psutil

REPO = Path(__file__).resolve().parents[2]
BASH = Path.home() / "AppData/Local/Programs/Git/usr/bin/bash.exe"
PY = Path(sys.executable)  # a worktree has no .venv of its own
GPU_UP, DEMO_UP, SUITE_HOST = REPO / "gpu_up.sh", REPO / "eval/sys1/demo_up.sh", REPO / "eval/sys1/suite_host.sh"
TW = dt.timezone(dt.timedelta(hours=8))
TUNNELS = {"dexmart-ssh22": (2222,), "dexmart-demo-tunnel": (2223, 8810, 8812)}
EXCLUDED = {"index/blocks.jsonl", "index/chunks.jsonl", "index/lookup.jsonl", "index/lookup.meta.json", "index/report.json"}

PLUGIN = """import socket, sys, time
s = socket.socket(); s.bind(("127.0.0.1", int(sys.argv[1]))); s.listen(8); held = []
while True: held.append(s.accept()[0])
"""
FORWARD = """import socket, sys, time, select
lps, sp = [int(x) for x in sys.argv[1].split(",")], int(sys.argv[2])
for _ in range(60):
    try: up = socket.create_connection(("127.0.0.1", sp)); break
    except OSError: time.sleep(0.5)
else: sys.exit(255)
ls, held = [socket.create_server(("127.0.0.1", lp)) for lp in lps], []
while True:
    r, _, _ = select.select([*ls, up], [], [])
    if up in r and not up.recv(1): sys.exit(255)  # the SSM side went away: ssh -N ends
    held += [s.accept()[0] for s in ls if s in r]
"""
FAKES = {
    "aws": r'''echo "FAKE-AWS $*" >>"$FAKE/calls"
case "$*" in
  *--version*) echo fake-aws ;;
  *"ec2 stop-instances"*) if [ "$FAKE_MODE" = expired ]; then echo "Token has expired" >&2; exit 255; fi ;;
  *"ec2 wait instance-stopped"*) if [ "$FAKE_MODE" = wait_fail ]; then exit 255; fi ;;
  *"sts get-caller-identity"*) [ "$FAKE_MODE" = expired ] && { echo "Token has expired" >&2; exit 255; }
      [ "$FAKE_MODE" = one_miss ] && [ ! -e "$FAKE/missed" ] && { touch "$FAKE/missed"; echo "Could not connect to the endpoint URL" >&2; exit 255; }; echo '{}' ;;
  *"ec2 start-instances"*) case "$FAKE_MODE" in
      capacity) echo "An error occurred (InsufficientInstanceCapacity) when calling StartInstances" >&2; exit 254 ;;
      capacity_once) if [ -e "$FAKE/asked" ]; then echo pending; else touch "$FAKE/asked"
        echo "An error occurred (InsufficientInstanceCapacity) when calling StartInstances" >&2; exit 254; fi ;;
      other) echo "An error occurred (UnauthorizedOperation) when calling StartInstances" >&2; exit 254 ;;
      running) echo running ;; *) echo pending ;; esac ;;
  *"ssm describe-instance-information"*) echo Online ;;
  *"ssm start-session"*) p="$*"; p=${p##*localPortNumber=}; p=${p%% *}; "$FAKE_PY" "$FAKE/plugin.py" "$p" ;;
  *) : ;;
esac''',
    "ssh": r'''echo "FAKE-SSH $*" >>"$FAKE/calls"
if [ "$FAKE_MODE" = records ]; then exec tar cz -C "$FAKE/records" .; fi
if [ "$FAKE_MODE" = extend ]; then exit 0; fi
p=22 L= last=${!#}
while [ $# -gt 0 ]; do case "$1" in -p) p=$2; shift ;; -L) l=${2#127.0.0.1:}; L=$L${L:+,}${l%%:*}; shift ;; esac; shift; done
if [ -n "$L" ]; then exec "$FAKE_PY" "$FAKE/forward.py" "$L" "$p"; fi
[ -e "$FAKE/ssh_dead" ] && exit 255
if [ "$FAKE_MODE" = install_fails ]; then printf '12:00:00 install: start\nfailed (install)\n'; exit 0; fi
case "$FAKE_MODE:$last" in line_lost:cat*|upload_once:cat*)  # the installation's log: no answer until the window was opened anew
  if [ "$FAKE_MODE" = line_lost ]; then n=$(cat "$FAKE/asked" 2>/dev/null || echo 0); echo $((n + 1)) >"$FAKE/asked"; [ "$n" -ge 4 ] || exit 255; fi
  printf '12:00:00 install: start\nfailed (install)\n'; exit 0 ;; esac
if [ "$FAKE_MODE" = refused ]; then printf '12:00:00 preflight: complete\nfailed (Refused)\n'; exit 0; fi
exec "$FAKE_PY" -c "import socket,sys; socket.create_connection(('127.0.0.1', $p), 2)" 2>/dev/null''',
    "scp": '''echo "FAKE-SCP $*" >>"$FAKE/calls"
case "$FAKE_MODE" in install_fails|refused|line_lost) exit 0 ;; upload_once) [ -e "$FAKE/sent" ] && exit 0; touch "$FAKE/sent" ;; esac; exit 1''',
    # keeps a copy of what demo_up.sh packs (its trap removes the pack directory)
    "sha256sum": 'mkdir -p "$FAKE/keep"; cp -- *.tgz "$FAKE/keep/" 2>/dev/null; exec /usr/bin/sha256sum "$@"',
}

user32 = ctypes.windll.user32


def tunnel_procs(name):
    """Processes of a tunnel window: those whose command line carries `--tunnel-run NAME`, and their descendants."""
    mark, out = f"--tunnel-run {name}", {}
    for p in psutil.process_iter(["cmdline"]):
        try:
            if mark in " ".join(p.info["cmdline"] or []):
                out[p.pid] = p
                out.update((k.pid, k) for k in p.children(recursive=True))
        except psutil.Error:
            pass
    return out


def holder(port):
    return next((c.pid for c in psutil.net_connections("tcp") if c.status == psutil.CONN_LISTEN and c.laddr.port == port),
                None)


def window_titles(pids):
    titles = []

    @ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def each(h, _):
        pid, buf, cls = W.DWORD(), ctypes.create_unicode_buffer(256), ctypes.create_unicode_buffer(64)
        user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        user32.GetClassNameW(h, cls, 64)
        if pid.value in pids and cls.value == "ConsoleWindowClass" and user32.IsWindowVisible(h):
            user32.GetWindowTextW(h, buf, 256)
            titles.append((h, buf.value))
        return True
    user32.EnumWindows(each, 0)
    return titles


def wait(cond, s=30):
    end = time.time() + s
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.5)
    return False


class Laptop(unittest.TestCase):
    def setUp(self):
        for name in TUNNELS:
            self.assertFalse(tunnel_procs(name), f"a {name} window is already open; close it before testing")
        for port in (2222, 2223, 8810, 8812):
            self.assertIsNone(holder(port), f"port {port} is in use")
        self.d = Path(tempfile.mkdtemp(prefix="laptopwin."))
        b = self.d / "bin"
        b.mkdir()
        for n, body in FAKES.items():
            (b / n).write_text(f"#!/bin/bash\n{body}\n", newline="\n")
        (self.d / "plugin.py").write_text(PLUGIN)
        (self.d / "forward.py").write_text(FORWARD)
        (self.d / "calls").write_text("")
        (self.d / "empty").write_text("")
        self.env = os.environ | {
            "PATH": f"{b}{os.pathsep}{os.environ['PATH']}", "FAKE": str(self.d), "FAKE_PY": str(PY), "FAKE_MODE": "",
            "AWS_CONFIG_FILE": str(self.d / "empty"), "AWS_SHARED_CREDENTIALS_FILE": str(self.d / "empty"),
            "GPU_UP_RETRY_S": "0", "GPU_UP_WAIT_S": "0"}
        self.addCleanup(self.close_all)

    def fakes_left(self):
        """Every fake aws, ssh and plugin carries this test's folder on its command line, whoever its parent is."""
        left = []
        for p in psutil.process_iter(["name"]):
            try:
                if p.info["name"].lower() in ("bash.exe", "python.exe") and self.d.name in " ".join(p.cmdline()):
                    left.append((p.pid, p.cmdline()))
            except psutil.Error:
                pass
        return left

    def close_all(self):
        rc, out = self.sh(DEMO_UP, "--tunnel-close")
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.fakes_left(), [])
        for name in TUNNELS:
            self.assertFalse(tunnel_procs(name), f"{name} left processes")
        for port in (2222, 2223, 8810, 8812):
            self.assertIsNone(holder(port), f"port {port} still held")

    def sh(self, script, *args, mode="", timeout=300):
        p = subprocess.run([str(BASH), str(script), *args], capture_output=True, text=True, timeout=timeout,
                           env=self.env | {"FAKE_MODE": mode}, cwd=REPO, encoding="utf-8", errors="replace")
        return p.returncode, p.stdout + p.stderr

    def clock(self, at):
        """The scripts' `date` stands at this time in Taiwan (HH:MM or HH:MM:SS)."""
        (self.d / "bin/date").write_text(
            '#!/bin/bash\n'
            'if [ "$1 $2" = "-d +90 min" ]; then set -- -d "@$((FAKE_NOW + 5400))" "${@:3}"\n'
            'elif [ "$1" = -d ]; then set -- -d "$(/usr/bin/date -d "@$FAKE_NOW" +%F) $2" "${@:3}"\n'
            'else set -- -d "@$FAKE_NOW" "$@"; fi\nexec /usr/bin/date "$@"\n', encoding="utf-8", newline="\n")
        self.env["FAKE_NOW"] = str(int(dt.datetime.fromisoformat(f"2026-12-24 {at}").replace(tzinfo=TW).timestamp()))

    def calls(self):
        return (self.d / "calls").read_text()

    def assert_down(self, name, ports):
        """The tunnel ended by itself: its ports are free, the window stays and says DOWN, nothing else runs in it."""
        self.assertTrue(wait(lambda: all(holder(p) is None for p in ports)), f"{ports} not released")
        self.assertTrue(wait(lambda: any("DOWN" in t for _, t in window_titles(set(tunnel_procs(name))))),
                        window_titles(set(tunnel_procs(name))))
        self.assertEqual(self.fakes_left(), [])

    # gpu_up.sh

    def test_gpu_up_exit_codes(self):
        rc, out = self.sh(GPU_UP, mode="expired")
        self.assertEqual(rc, 2, out)
        self.assertNotIn("start-instances", self.calls())
        self.assertIn("FAKE-AWS", self.calls())  # the fake, not the real aws, answered
        rc, out = self.sh(GPU_UP, "00:00", mode="one_miss")  # one lost call is not an expired login
        self.assertEqual((rc, "expired" in out), (0, False), out)
        self.assertEqual(self.sh(DEMO_UP, "--tunnel-close")[0], 0)
        rc, out = self.sh(GPU_UP, "00:00", mode="capacity")
        self.assertEqual((rc, "gave up" in out), (1, True), out)
        rc, out = self.sh(GPU_UP, mode="other")
        self.assertEqual((rc, "UnauthorizedOperation" in out), (3, True), out)
        self.assertEqual(self.sh(GPU_UP, "25:99")[0], 3)
        (self.d / "ssh_dead").write_text("")
        rc, out = self.sh(GPU_UP)
        self.assertEqual((rc, "ssh never came up" in out), (4, True), out)
        self.assertEqual(out.count("tunnel dexmart-ssh22 opened"), 1, out)  # a live window is not reopened
        (self.d / "ssh_dead").unlink()
        rc, out = self.sh(GPU_UP)
        self.assertEqual((rc, "host up" in out), (0, True), out)
        self.assertIsNotNone(holder(2222))
        self.assertIn("nvidia-smi", self.calls())

    def test_gpu_tunnel_plugin_killed_then_reopened(self):
        self.assertEqual(self.sh(GPU_UP)[0], 0)
        psutil.Process(holder(2222)).kill()
        self.assert_down("dexmart-ssh22", (2222,))
        rc, out = self.sh(GPU_UP, "--tunnel")
        self.assertEqual(rc, 0, out)
        self.assertIsNotNone(holder(2222))
        self.assertEqual(len(window_titles(set(tunnel_procs("dexmart-ssh22")))), 1)  # the DOWN window was closed

    # demo_up.sh tunnel

    def open_demo(self, mail=False):
        """The laptop's note of what the running demo has is in OUT: a folder of the test's own."""
        folder = tempfile.TemporaryDirectory(prefix="demoup.")  # not self.d: the window's command line would count as a fake
        self.addCleanup(folder.cleanup)
        script = self.launcher_copy(DEMO_UP, folder=Path(folder.name))
        (self.d / "demo").mkdir(exist_ok=True)
        if mail:
            (self.d / "demo/mail-page").write_text("")
        rc, out = self.sh(script, "--tunnel")
        self.assertEqual(rc, 0, out)
        self.assertTrue(wait(lambda: holder(2223) and holder(8810) and (holder(8812) or not mail)), out)
        self.assertEqual(holder(8812) is not None, mail)

    def test_the_page_of_the_mails_is_forwarded_again_after_a_lost_line(self):
        self.open_demo(mail=True)
        psutil.Process(holder(8810)).kill()
        self.assert_down("dexmart-demo-tunnel", (2223, 8810, 8812))
        self.open_demo(mail=True)

    def test_a_redeploy_without_the_mail_that_fails_ends_the_note_of_it(self):
        """The host ends the mail before its install; refused before that, the earlier demo still runs with its mail."""
        folder = tempfile.TemporaryDirectory(prefix="demoup.", dir=REPO / "eval")  # as deep as the script's own folder: it finds the commit
        self.addCleanup(folder.cleanup)
        script, note = self.launcher_copy(DEMO_UP, folder=Path(folder.name)), self.d / "demo/mail-page"
        note.parent.mkdir()
        for mode, stays in (("refused", True), ("install_fails", False)):
            note.write_text("")
            rc, out = self.sh(script, "--redeploy", "HEAD", "--set", "DEXRAG_DESK=1", mode=mode)
            self.assertEqual((rc, "demo: failed (" in out, note.exists()), (1, True, stays), out)

    def test_a_lost_line_is_opened_again_while_a_start_waits(self):
        """The upload that fails once is sent again; an installation that stops answering is asked through a new window."""
        folder = tempfile.TemporaryDirectory(prefix="demoup.", dir=REPO / "eval")
        self.addCleanup(folder.cleanup)
        script = self.launcher_copy(DEMO_UP, folder=Path(folder.name))
        for mode, uploads in (("upload_once", 2), ("line_lost", 1)):
            (self.d / "calls").write_text("")
            rc, out = self.sh(script, "--redeploy", "HEAD", "--set", "DEXRAG_DESK=1", mode=mode)
            self.assertEqual((rc, "demo: failed (install)" in out), (1, True), out)  # the fake host's own result was read
            self.assertEqual((self.calls().count("FAKE-SCP"), out.count("the line to the host was lost")), (uploads, 1), out)

    def test_port_8812_matters_only_with_the_mail(self):
        p = subprocess.Popen([str(PY), str(self.d / "plugin.py"), "8812"])
        self.addCleanup(lambda: [k.kill() for k in (*psutil.Process(p.pid).children(recursive=True), p)] if p.poll() is None else None)
        self.assertTrue(wait(lambda: holder(8812)))
        # the repository's own script: a copy finds no commit
        rc, out = self.sh(DEMO_UP, "--redeploy", "HEAD", "--set", "DEXRAG_DESK=1", "--set", "DEXRAG_HUMAN_MAIL=1", "--dry-run")
        self.assertEqual((rc, "local port 8812 is in use" in out), (1, True), out)
        out = self.sh(DEMO_UP, "--redeploy", "HEAD", "--dry-run")[1]
        self.assertNotIn("is in use", out)
        self.assertIn("demo: redeploy ", out)  # past the check
        script = self.launcher_copy(DEMO_UP)
        rc, out = self.sh(script, "--tunnel")
        self.assertEqual((rc, holder(8810) is not None), (0, True), out)
        for k in (*psutil.Process(p.pid).children(recursive=True), p):
            k.kill()
        self.assertTrue(wait(lambda: holder(8812) is None))

    def test_demo_tunnel_ssh_killed(self):
        self.open_demo()
        psutil.Process(holder(8810)).kill()
        self.assert_down("dexmart-demo-tunnel", (2223, 8810, 8812))
        self.open_demo()  # the one command the window shows

    def test_demo_tunnel_plugin_killed(self):
        self.open_demo()
        psutil.Process(holder(2223)).kill()
        self.assert_down("dexmart-demo-tunnel", (2223, 8810, 8812))

    def test_demo_tunnel_window_closed(self):
        """WM_CLOSE to the console window is what its close button sends."""
        self.open_demo()
        wins = window_titles(set(tunnel_procs("dexmart-demo-tunnel")))
        self.assertEqual(len(wins), 1, wins)
        user32.PostMessageW(wins[0][0], 0x0010, 0, 0)
        self.assertTrue(wait(lambda: not tunnel_procs("dexmart-demo-tunnel")))
        self.assertTrue(wait(lambda: holder(2223) is None and holder(8810) is None and holder(8812) is None))
        self.assertTrue(wait(lambda: not self.fakes_left()), self.fakes_left())

    def test_marker_in_command_text_survives_close(self):
        with subprocess.Popen([str(BASH), "-c", "echo ready; read -r x # gpu_up.sh --tunnel-run dexmart-ssh22"],
                              creationflags=subprocess.CREATE_NEW_CONSOLE, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, text=True) as p:
            self.assertEqual(p.stdout.readline().strip(), "ready")
            rc, out = self.sh(DEMO_UP, "--tunnel-close")
            self.assertEqual(rc, 0, out)
            self.assertIsNone(p.poll())

    def launcher_copy(self, script, missing=False, folder=None):
        body = script.read_text().replace("OUT=/data/Dexmart/rag/gpu_job/sys1/demo", 'OUT="$(cygpath -u "$FAKE")/demo"')
        if missing:
            body = body.replace("/data/Dexmart/rag/laptop_win.sh", '"$FAKE/missing.sh"')
        copy = (folder or self.d) / script.name
        copy.write_text(body, newline="\n")
        return copy

    def test_platform(self):
        uname = self.d / "bin/uname"
        uname.write_text("#!/bin/bash\necho Linux\n", encoding="utf-8", newline="\n")
        self.addCleanup(uname.unlink)
        for script, args, code in ((GPU_UP, (), 4), (DEMO_UP, ("--tunnel-close",), 1),
                                   (DEMO_UP, ("HEAD", "--dry-run"), 1)):
            rc, out = self.sh(script, *args)
            self.assertEqual(rc, code, out)
            self.assertIn("requires Git Bash on Windows", out)
        self.assertEqual(self.calls(), "")
        rc, out = self.sh(self.launcher_copy(DEMO_UP), "--down")
        self.assertEqual(rc, 1, out)
        self.assertIn("journalctl", self.calls())
        self.assertIn("ec2 stop-instances", self.calls())
        self.assertIn("ec2 wait instance-stopped", self.calls())
        self.assertIn("the host is stopped", out)

    def test_records(self):
        script = self.launcher_copy(DEMO_UP)
        self.assertIn('OUT="$(cygpath -u "$FAKE")/demo"', script.read_text(encoding="utf-8"))
        for file in ("service/web.log", "var/lib/dexmart-rag/logs/seg.jsonl"):
            path = self.d / "records" / file
            path.parent.mkdir(parents=True)
            path.write_text("{}\n", encoding="utf-8")
        # Windows mode bits cannot verify POSIX permissions. Check the requested mode and paths.
        (self.d / "bin/chmod").write_text(
            '#!/bin/bash\necho "chmod $*" >>"$FAKE/calls"\nexec /usr/bin/chmod "$@"\n',
            encoding="utf-8", newline="\n")
        rc, out = self.sh(script, "--down", mode="records")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("NOT FETCHED", out)
        self.assertIn("ec2 stop-instances", self.calls())
        self.assertRegex(self.calls(), r"chmod 700 (.+/demo) \1/records-\d+-\d+")
        for name in ("web.log", "seg.jsonl"):
            self.assertEqual(len(list((self.d / "demo").rglob(name))), 1)

    def test_until_is_the_next_such_time_in_taiwan(self):
        """The minutes the host gets are its safety net. It is stopped from outside at 22:00: nothing may lie across that."""
        for now, until, minutes in (("20:50", "21:30", 40), ("20:50:59", "21:50", 59), ("15:50", "21:50", 360), ("22:00", "23:30", 90),
                                    ("22:05", "23:30", 85), ("22:05", "01:30", 205), ("22:05", "04:05", 360), ("23:58", "00:08", 10),
                                    ("00:30", "02:00", 90), ("08:08", "09:09", 61)):
            with self.subTest(now=now, until=until):
                self.clock(now)
                (self.d / "calls").write_text("")
                rc, out = self.sh(DEMO_UP, "--extend", until, mode="extend")
                self.assertEqual((rc, f"stops itself at {until}" in out), (0, True), out)
                self.assertRegex(self.calls(), rf"sudo shutdown -h \+{minutes}\n")
                self.assertIn("suite: no ", self.suite(until))  # past the time check, at the next one
        (self.d / "calls").write_text("")
        for now, until, why in (("20:50", "21:55", "after 21:50"), ("20:50", "01:30", "after 21:50"), ("21:50:01", "21:59", "after 21:50"),
                                ("21:55", "22:30", "after 21:50"), ("21:59:59", "22:30", "after 21:50"), ("22:05", "04:30", "more than 6 hours"),
                                ("22:05", "04:06", "more than 6 hours"), ("20:50", "20:40", "more than 6 hours"), ("00:30", "00:10", "more than 6 hours"),
                                ("23:58", "00:02", "under"), ("20:50", "24:00", "HH:MM"), ("20:50", "x", "HH:MM")):
            with self.subTest(now=now, until=until):
                self.clock(now)
                for args in (("--extend", until), ("HEAD", "--until", until, "--dry-run")):
                    rc, out = self.sh(DEMO_UP, *args, mode="extend")
                    self.assertEqual((rc, why in out), (1, True), out)
                self.assertIn(why, self.suite(until))
        self.assertEqual(self.calls(), "")

    def suite(self, until):
        self.env["SUITE_VENV"] = "/nowhere"
        rc, out = self.sh(SUITE_HOST, "start", "--until", until)
        self.assertNotEqual(rc, 0, out)
        return out

    def test_extend_without_a_host(self):
        self.clock("12:00")
        (self.d / "ssh_dead").write_text("", encoding="utf-8")
        rc, out = self.sh(DEMO_UP, "--extend", "12:30")
        self.assertEqual(rc, 1, out)
        self.assertIn("NOT extended", out)

    def test_gpu_up_waits_for_a_free_host_past_midnight(self):
        """Its own limit is 90 minutes from now, also when that is tomorrow."""
        self.clock("23:00")
        rc, out = self.sh(GPU_UP, mode="capacity_once")
        self.assertEqual((rc, "host pending" in out), (0, True), out)

    def test_gpu_missing_helper(self):
        rc, out = self.sh(self.launcher_copy(GPU_UP, missing=True), mode="expired")
        self.assertNotEqual(rc, 0, out)
        self.assertEqual(self.calls(), "")

    def test_down_missing_helper(self):
        rc, out = self.sh(self.launcher_copy(DEMO_UP, missing=True), "--down")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("FAKE-SSH", self.calls())
        self.assertIn("ec2 stop-instances", self.calls())
        self.assertIn("ec2 wait instance-stopped", self.calls())
        self.assertIn("the host is stopped", out)
        self.assertIn("tunnel windows must be closed by hand", out)

    def test_down_unconfirmed(self):
        for mode in ("expired", "wait_fail"):
            with self.subTest(mode=mode):
                (self.d / "calls").write_text("")
                rc, out = self.sh(self.launcher_copy(DEMO_UP), "--down", mode=mode)
                self.assertNotEqual(rc, 0, out)
                self.assertIn("ec2 stop-instances", self.calls())
                self.assertEqual("ec2 wait instance-stopped" in self.calls(), mode == "wait_fail")
                self.assertRegex(out, r"HOST NOT CONFIRMED STOPPED; by hand: aws .* ec2 stop-instances --instance-ids i-\w+")

    def test_down_stops_the_host_and_both_tunnels(self):
        self.assertEqual(self.sh(GPU_UP)[0], 0)
        self.open_demo()
        (self.d / "ssh_dead").write_text("")  # records cannot be fetched; the stop goes on
        rc, out = self.sh(DEMO_UP, "--down")
        self.assertEqual((rc, "NOT FETCHED" in out), (0, True), out)
        self.assertIn("ec2 stop-instances", self.calls())
        for name in TUNNELS:
            self.assertFalse(tunnel_procs(name), name)
        for port in (2222, 2223, 8810, 8812):
            self.assertIsNone(holder(port), port)

    def test_a_failure_before_the_service_is_ready_stops_the_host(self):
        """The upload fails: a host this run started (`pending`) is stopped, one that was running is not."""
        self.clock("23:50")
        rc, out = self.sh(DEMO_UP, "HEAD", "--until", "01:30")
        self.assertNotEqual(rc, 0, out)
        self.assertRegex(self.calls(), r"sudo shutdown -h \+100\n")
        self.assertIn("FAKE-SCP", self.calls(), out)
        self.assertIn("ec2 stop-instances", self.calls(), out)
        self.assertIn("the host is stopped", out)
        for name in TUNNELS:
            self.assertFalse(tunnel_procs(name), name)
        (self.d / "calls").write_text("")
        rc, out = self.sh(DEMO_UP, "HEAD", "--until", "01:30", mode="running")
        self.assertEqual((rc, "already running" in out), (1, True), out)
        self.assertNotIn("stop-instances", self.calls())

    def test_gpu_up_refuses_a_taken_port_before_the_host_starts(self):
        p = subprocess.Popen([str(PY), str(self.d / "plugin.py"), "2222"])
        self.addCleanup(lambda: [k.kill() for k in (*psutil.Process(p.pid).children(recursive=True), p)] if p.poll() is None else None)
        self.assertTrue(wait(lambda: holder(2222)))
        rc, out = self.sh(GPU_UP)
        self.assertEqual((rc, "held by another program" in out), (4, True), out)
        self.assertNotIn("start-instances", self.calls())
        self.assertIsNotNone(holder(2222))
        for k in (*psutil.Process(p.pid).children(recursive=True), p):
            k.kill()
        self.assertTrue(wait(lambda: holder(2222) is None))

    def test_a_foreign_listener_is_not_killed(self):
        p = subprocess.Popen([str(PY), str(self.d / "plugin.py"), "8810"])
        self.addCleanup(p.kill)
        self.assertTrue(wait(lambda: holder(8810)))
        rc, out = self.sh(DEMO_UP, "--tunnel-close")
        self.assertNotEqual(rc, 0)
        self.assertIn("8810", out)
        self.assertIsNone(p.poll())
        for k in (*psutil.Process(p.pid).children(recursive=True), p):
            k.kill()
        self.assertTrue(wait(lambda: holder(8810) is None))

    # demo_up.sh arguments and the dry run

    def test_bad_arguments_stop_before_anything(self):
        self.clock("20:00")
        for args, why in ((["HEAD"], "--until HH:MM is needed"), (["HEAD", "--until", "23:00"], "after 21:50"),
                          (["nope", "--until", "21:00"], "no such commit"), (["HEAD", "--what"], "unknown option")):
            rc, out = self.sh(DEMO_UP, *args, "--dry-run")
            self.assertNotEqual(rc, 0, out)
            self.assertIn(why, out)
        self.assertNotIn("FAKE-AWS", self.calls())

    def test_until_is_taiwan_time(self):
        """With the real clock: 17 minutes ahead is under 30. Read as UTC it would be about 497 minutes."""
        until = dt.datetime.now(TW) + dt.timedelta(minutes=17)
        if "21:33" <= dt.datetime.now(TW).strftime("%H:%M") < "22:00":
            self.skipTest("the host's stop at 22:00 is what refuses now")
        rc, out = self.sh(DEMO_UP, "HEAD", "--until", f"{until:%H:%M}", "--dry-run")
        self.assertEqual((rc, "under 30 minutes" in out), (1, True), out)

    def test_dry_run_packs_the_main_index(self):
        self.clock("22:05")
        rc, out = self.sh(DEMO_UP, "HEAD", "--until", "01:30", "--dry-run")
        self.assertEqual(rc, 0, out)
        self.assertIn("demo dry run passed", out)
        self.assertNotIn("FAKE-AWS", self.calls())
        with tarfile.open(self.d / "keep/index.tgz") as t:
            names = {n.removeprefix("./") for n in t.getnames()}
            t.extractall(self.d / "check", filter="data")
        self.assertFalse(names & EXCLUDED, names & EXCLUDED)
        self.assertIn("index_mvp3/blocks.jsonl", names)
        p = subprocess.run([str(PY), str(REPO / "eval/flow1/data1_index_check.py"), str(REPO / "eval/flow1/cand2_index.json")],
                           cwd=self.d / "check", capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        with tarfile.open(self.d / "keep/engine.tgz") as t:
            sh = t.extractfile("eval/sys1/demo_up.sh").read()
        self.assertNotIn(b"\r\n", sh)  # the host gets LF


class TunnelPy(unittest.TestCase):
    """Deterministic tests for _TUNNEL_PY in laptop_win.sh when a process exits between tree() and p.name()."""

    DRIVER = r"""
import atexit, json, os, subprocess, sys, types, psutil
code, act, spec_json = sys.argv[1], sys.argv[2], sys.argv[3]
spec = json.loads(spec_json)
killed = []
atexit.register(lambda: print("KILLED=" + json.dumps(killed)))

EXC = {"NoSuchProcess": psutil.NoSuchProcess, "AccessDenied": psutil.AccessDenied, "ZombieProcess": psutil.ZombieProcess}

class FakeProc:
    def __init__(self, pid, info):
        self.pid = pid
        self._info = info
    def name(self):
        err = self._info.get("name_err")
        if err in EXC:
            raise EXC[err](self.pid)
        if err == "RuntimeError":
            raise RuntimeError("unexpected")
        return self._info["name"]
    def cmdline(self):
        return self._info.get("cmdline", [])
    def is_running(self):
        return True
    def children(self, recursive=True):
        return []
    def kill(self):
        killed.append(self.pid)

fake_procs = {int(pid): FakeProc(int(pid), info) for pid, info in spec["procs"].items()}
real_process = psutil.Process
stub = types.SimpleNamespace(**psutil.__dict__)
stub.Process = lambda pid=None: fake_procs[pid] if pid in fake_procs else real_process(pid)
stub.process_iter = lambda attrs=None: [fake_procs[pid] for pid in spec["iter_pids"]]
stub.wait_procs = lambda procs, timeout=None: (list(procs), [])
sys.modules["psutil"] = stub
subprocess.run = lambda *a, **k: types.SimpleNamespace(stdout=" ".join(str(p) for p in spec["console_pids"]))
os.environ["TUNNEL_NAME"] = "dexmart-ssh22"
sys.argv = ["-c", act, *spec.get("args", [])]
exec(compile(code, "<tunnel_py>", "exec"), {"__name__": "__main__"})
"""

    def run_tunnel_py(self, act, procs, console_pids, args=()):
        import json
        text = (REPO / "laptop_win.sh").read_text(encoding="utf-8")
        start = text.index("_TUNNEL_PY='\n") + len("_TUNNEL_PY='\n")
        end = text.index("\n'\n", start)
        code = text[start:end]
        spec = {
            "procs": {str(pid): info for pid, info in procs.items()},
            "iter_pids": [1001],
            "console_pids": list(console_pids),
            "args": list(args),
        }
        p = subprocess.run([str(PY), "-c", self.DRIVER, code, act, json.dumps(spec)],
                           capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace")
        killed = None
        for line in p.stdout.splitlines():
            if line.startswith("KILLED="):
                killed = json.loads(line.removeprefix("KILLED="))
        return p.returncode, p.stdout, p.stderr, killed

    def base_procs(self):
        return {
            1001: {"name": "bash.exe", "cmdline": ["bash.exe", "gpu_up.sh", "--tunnel-run", "dexmart-ssh22"]},
            1002: {"name": "conhost.exe", "cmdline": ["conhost.exe"]},
        }

    def test_alive_ignores_exited_process_when_another_runs(self):
        procs = self.base_procs() | {
            1003: {"name_err": "NoSuchProcess"},
            1004: {"name": "ssh.exe"},
        }
        rc, _, err, _ = self.run_tunnel_py("alive", procs, (1001, 1002, 1003, 1004))
        self.assertEqual(rc, 0, err)
        self.assertEqual(err, "")

    def test_alive_returns_not_alive_when_only_exited_process_seen(self):
        for err_kind in ("NoSuchProcess", "AccessDenied", "ZombieProcess"):
            with self.subTest(err_kind=err_kind):
                procs = self.base_procs() | {1003: {"name_err": err_kind}}
                rc, _, err, _ = self.run_tunnel_py("alive", procs, (1001, 1002, 1003))
                self.assertEqual(rc, 1, err)
                self.assertEqual(err, "")

    def test_reap_ignores_exited_process_and_kills_remaining(self):
        procs = self.base_procs() | {
            1003: {"name_err": "NoSuchProcess"},
            1004: {"name": "ssh.exe"},
        }
        rc, _, err, killed = self.run_tunnel_py("reap", procs, (1001, 1002, 1003, 1004))
        self.assertEqual(rc, 0, err)
        self.assertEqual(err, "")
        self.assertEqual(killed, [1004])

    def test_alive_does_not_swallow_non_psutil_error(self):
        procs = self.base_procs() | {1003: {"name_err": "RuntimeError"}}
        rc, _, err, _ = self.run_tunnel_py("alive", procs, (1001, 1002, 1003))
        self.assertNotEqual(rc, 0)
        self.assertIn("RuntimeError: unexpected", err)


if __name__ == "__main__":
    unittest.main()
