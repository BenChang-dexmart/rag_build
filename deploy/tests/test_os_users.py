"""Deploy-1 tests that need the real OS users / install (33(d4), 33(g3), item 9, item 26), plus static checks of the
install files that always run. No sudo: OS-user tests check ownership / modes statically, and attempt real opens only
when this process already runs as the user in question. They skip with a reason until deploy/install/install.sh ran."""
from __future__ import annotations

import configparser
import grp
import os
import pwd
import stat
import subprocess
import unittest
from pathlib import Path

INSTALL = Path(__file__).resolve().parent.parent / "install"
STATE = Path("/var/lib/dexmart-rag")
HANDOFF = Path("/var/lib/dexmart-rag-handoff")
ANCHOR = Path("/var/lib/dexmart-rag-anchor")
EXPORT = Path("/var/lib/dexmart-rag-export/ai")


def _user(name: str):
    try:
        return pwd.getpwnam(name)
    except KeyError:
        return None


def _groups(name: str) -> set[str]:
    u = _user(name)
    if u is None:
        return set()
    out = {g.gr_name for g in grp.getgrall() if name in g.gr_mem}
    try:
        out.add(grp.getgrgid(u.pw_gid).gr_name)
    except KeyError:
        pass
    return out


def need_install(*users: str):
    missing = [u for u in users if _user(u) is None]
    if missing:
        return unittest.skip(f"OS user(s) {missing} absent: install.sh not run yet (operator, 1b preparation)")
    if not STATE.exists():
        return unittest.skip(f"{STATE} absent: install.sh not run yet")
    return lambda f: f


class OsUsers(unittest.TestCase):
    @need_install("dexrag", "dexrag-anchor")
    def test_33d4_anchor_cannot_read_state_root(self):
        st = STATE.stat()
        self.assertEqual(pwd.getpwuid(st.st_uid).pw_name, "dexrag")
        self.assertEqual(stat.S_IMODE(st.st_mode), 0o700)
        self.assertNotIn("dexrag", _groups("dexrag-anchor"))
        h = HANDOFF.stat()
        self.assertEqual(grp.getgrgid(h.st_gid).gr_name, "dexrag-anchor")
        self.assertEqual(stat.S_IMODE(h.st_mode), 0o2750)
        a = (ANCHOR / "anchors.jsonl").stat()
        self.assertEqual(pwd.getpwuid(a.st_uid).pw_name, "dexrag-anchor")
        self.assertEqual(stat.S_IMODE(a.st_mode) & 0o022, 0, "anchors.jsonl writable by group/other")
        me = pwd.getpwuid(os.geteuid()).pw_name
        if me == "dexrag-anchor":
            with self.assertRaises(PermissionError):
                os.listdir(STATE)
            os.listdir(HANDOFF)  # it reads the handoff directory
        elif me == "dexrag":
            with self.assertRaises(PermissionError):
                open(ANCHOR / "anchors.jsonl", "a")

    @need_install("dexrag")
    def test_33g3_ben_cannot_read_state_root_or_rd_view(self):
        me = pwd.getpwuid(os.geteuid()).pw_name
        if me != "ben":
            self.skipTest(f"runs as {me}, not ben")
        with self.assertRaises(PermissionError):
            os.listdir(STATE)
        with self.assertRaises(PermissionError):
            open(STATE / "users.json")
        with self.assertRaises(PermissionError):
            os.listdir(STATE / "reports" / "rd")
        for p in EXPORT.glob("*.csv"):
            p.read_bytes()  # the AI-allowlisted export is readable
        os.listdir(EXPORT)

    @need_install("dexrag")
    def test_9_dexrag_not_in_dialout_can_sudo(self):
        g = _groups("dexrag")
        self.assertFalse(g & {"dialout", "can", "sudo", "plugdev", "adm"}, sorted(g))
        self.assertIn(_user("dexrag").pw_shell, ("/usr/sbin/nologin", "/sbin/nologin", "/bin/false"))
        self.assertNotIn("ben", grp.getgrnam("dexrag").gr_mem)

    def test_26_systemd_units_installed(self):
        installed = Path("/etc/systemd/system/dexmart-rag-worker@.service")
        if not installed.exists():
            self.skipTest("systemd units not installed (install.sh not run yet)")
        for f in INSTALL.glob("*.service"):
            self.assertEqual((Path("/etc/systemd/system") / f.name).read_bytes(), f.read_bytes(), f.name)


class StaticInstallFiles(unittest.TestCase):
    def _units(self):
        return sorted(INSTALL.glob("*.service")) + sorted(INSTALL.glob("*.timer"))

    def _parse(self, p: Path) -> configparser.ConfigParser:
        c = configparser.ConfigParser(strict=False, interpolation=None)
        c.optionxform = str
        c.read_string(p.read_text())
        return c

    def test_units_parse(self):
        self.assertGreaterEqual(len(self._units()), 10)
        for p in self._units():
            c = self._parse(p)
            self.assertIn("Unit", c, p.name)
            self.assertIn("Service" if p.suffix == ".service" else "Timer", c, p.name)

    def test_no_af_can_anywhere(self):
        for p in self._units():
            self.assertNotIn("AF_CAN", p.read_text(), p.name)
            self.assertNotIn("dialout", p.read_text(), p.name)

    def test_worker_unix_only_and_gated(self):
        c = self._parse(INSTALL / "dexmart-rag-worker@.service")["Service"]
        self.assertEqual(c["RestrictAddressFamilies"].split(), ["AF_UNIX"])
        self.assertEqual(c["User"], "dexrag")
        self.assertIn("deploy.ops start-gate", c["ExecStartPre"])
        self.assertEqual(c["Nice"], "10")

    def test_web_no_gpu(self):
        t = (INSTALL / "dexmart-rag-web.service").read_text()
        self.assertNotIn("/dev/dri", t)
        self.assertNotIn("render", t)

    def test_anchor_cannot_reach_state_root(self):
        c = self._parse(INSTALL / "dexmart-rag-anchor.service")["Service"]
        self.assertEqual(c["User"], "dexrag-anchor")
        self.assertIn("/var/lib/dexmart-rag", c["InaccessiblePaths"].split())
        self.assertNotIn("EnvironmentFile", c)  # no state-root path handed to it

    def test_stop_and_kill_times(self):
        self.assertIn("22:30:00", (INSTALL / "dexmart-rag-worker-stop.timer").read_text())
        self.assertIn("22:40:00", (INSTALL / "dexmart-rag-worker-kill.timer").read_text())
        self.assertIn("KILL", (INSTALL / "dexmart-rag-worker-kill.service").read_text())

    def test_scripts_parse(self):
        for f in ("install.sh", "dexrag-ctl"):
            r = subprocess.run(["bash", "-n", str(INSTALL / f)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
