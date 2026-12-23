"""Deploy-1 item 35 (operations) and items 26-28: restore drill + chain check against the anchors, rollback in
<= 10 minutes with the smoke set passing, the window stop / hard stop, the refused start while a non-desktop process
holds the iGPU (simulated, and the real check on this machine now). Also the daily summary (item 25)."""
from __future__ import annotations

import datetime as dt
import json
import shutil
import ssl
import time
import unittest

from fastapi.testclient import TestClient

import embed
import llm1
from deploy import app as A
from deploy import logstore, ops, release, tiers, worker
from deploy.auth import Auth
from deploy.config import DEPLOY, TZ, sha256_obj
from deploy.tests import helpers as H


class Ops(unittest.TestCase):
    def setUp(self):
        self.cfg, self.d = H.tmp_cfg()
        self.clock = H.Clock()

    def tearDown(self):
        H.cleanup(self.d)

    def test_35_restore_drill_verifies_chain_against_anchors(self):
        st = H.store(self.cfg, self.clock)
        for i in range(20):
            st.append({"kind": "request", "request_id": f"r{i}", "user": {"username": "a", "display_name": "A"}, "status": "ok"})
        st.digest("hourly")
        st.close_day()
        st.append({"kind": "request", "request_id": "late", "status": "outside_hours"})
        H.anchor_now(self.cfg)
        st.close()
        tar = ops.backup(self.cfg, self.clock())
        dest = self.d / "restored"
        res = ops.restore(tar, dest / "state")
        self.assertTrue(res["ok"])
        from deploy.config import Config
        cfg2 = Config(state=dest / "state", handoff=self.d / "nohandoff", anchor=dest / "state" / "anchor")
        v = logstore.verify(cfg2)  # the restored copy of anchors.jsonl lives under state/anchor in the tar
        self.assertTrue(v["ok"], v["errors"])
        self.assertGreater(v["n_anchors"], 0)
        # a tampered backup is refused
        b = bytearray(tar.read_bytes())
        b[-600] ^= 1
        tar.write_bytes(bytes(b))
        with self.assertRaises(SystemExit):
            ops.restore(tar, self.d / "restored2")
        H.report("35_restore", {"files": res["files"], "chain_ok": v["ok"], "anchors": v["n_anchors"], "tamper_refused": True,
                                "off_machine_copy": "operator item O5 (backups share this machine's failure domain)"})

    @unittest.skipUnless(shutil.which("openssl"), "no openssl")
    def test_9_a_strict_client_accepts_the_certificate(self):
        crt = ops.tls(self.cfg, "localhost", "127.0.0.1")
        client, server = ssl.create_default_context(cafile=crt["ca"]), ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        client.verify_flags |= ssl.VERIFY_X509_STRICT  # the default from Python 3.13 on
        server.load_cert_chain(crt["cert"], crt["key"])
        for name, ok in (("localhost", True), ("127.0.0.1", True), ("example.com", False)):
            up, down = ssl.MemoryBIO(), ssl.MemoryBIO()
            ends = [client.wrap_bio(down, up, server_hostname=name), server.wrap_bio(up, down, server_side=True)]

            def shake():
                for _ in range(4):
                    for end in ends:
                        try:
                            end.do_handshake()
                        except ssl.SSLWantReadError:
                            pass
            if ok:
                shake()
                self.assertTrue(ends[0].getpeercert(), name)
            else:
                self.assertRaises(ssl.SSLCertVerificationError, shake)

    def test_27_backup_retention_35_days(self):
        ops.backup(self.cfg, self.clock())
        self.clock.advance(days=36)
        ops.backup(self.cfg, self.clock())
        self.assertEqual(len(list(self.cfg.backup.glob("*.tar"))), 1)

    def test_35_window_stop_2240_and_scheduler_closure(self):
        at = lambda h, m, day=29: dt.datetime(2026, 10, day, h, m, tzinfo=TZ)  # noqa: E731 (2026-10-29 is a Thursday)
        self.assertIsNone(ops.must_stop(self.cfg, at(22, 29)))
        self.assertEqual(ops.must_stop(self.cfg, at(22, 30)), "stop")
        self.assertEqual(ops.must_stop(self.cfg, at(22, 39)), "stop")
        self.assertEqual(ops.must_stop(self.cfg, at(22, 40)), "kill")
        self.assertEqual(ops.must_stop(self.cfg, at(8, 59)), "kill")
        self.assertEqual(ops.start_gate(self.cfg, at(22, 35), holders=[], avail_gb=10)[0], False)
        self.assertEqual(ops.start_gate(self.cfg, at(10, 0, 31), holders=[], avail_gb=10)[1], "outside the service window",
                         "Saturday")
        st = H.store(self.cfg, self.clock)
        state: dict = {}
        self.assertEqual(A.scheduler_tick(self.cfg, st, at(10, 5), state), ["digest"])
        self.assertEqual(A.scheduler_tick(self.cfg, st, at(10, 35), state), [])
        self.assertEqual(A.scheduler_tick(self.cfg, st, at(22, 31), state), ["close_day"])
        self.assertEqual(A.scheduler_tick(self.cfg, st, at(22, 40), state), [])
        self.assertTrue((self.cfg.logs / "req-2026-10-29.closed.jsonl").exists())
        st.close()
        # the admin alert for a worker up after the hard stop
        w = H.start_worker(self.cfg, "L3", lambda: H.StubPipeline())
        try:
            self.clock.set(at(22, 45))
            st2 = H.store(self.cfg, self.clock)
            m = A.metrics(self.cfg, st2, {"L3": self.cfg.socket("L3")}, self.clock)
            self.assertIn("iGPU window violation: worker up after the hard stop", m["alerts"])
            st2.close()
        finally:
            w.stop()
        H.report("35_window", {"stop_2230": "stop", "kill_2240": "kill", "start_refused_after_stop": True,
                               "scheduler_closes_day_at_stop": True, "violation_alert": True})

    def test_35_refused_start_while_non_desktop_holds_igpu(self):
        ok, why = ops.start_gate(self.cfg, self.clock(), holders=["gnome-shell", "Xwayland", "chrome"], avail_gb=10)
        self.assertFalse(ok)
        self.assertIn("chrome", why)
        ok2, _ = ops.start_gate(self.cfg, self.clock(), holders=["gnome-shell", "Xwayland", "mutter-x11-fram", "ibus-x11", "ptyxis"],
                                avail_gb=10)
        self.assertTrue(ok2)
        self.assertFalse(ops.start_gate(self.cfg, self.clock(), holders=[], avail_gb=4.3)[0], "memory gate: 3.4 + 1 GB")
        real_holders = embed.gpu_holders()
        real_ok, real_why = ops.start_gate(self.cfg, self.clock(), holders=None, avail_gb=None)
        ops.log_gate(self.cfg, real_ok, real_why, self.clock())
        self.assertTrue((self.cfg.run / "start-gate.log").exists())
        H.report("35_igpu_refusal", {"simulated_non_desktop_holder_refused": True,
                                     "real_check_now": {"may_start": real_ok, "reason": real_why,
                                                        "holders": real_holders}})

    def test_35_rollback_under_10_minutes_with_smoke_set(self):
        tiers.build_real(self.cfg)
        ra = release.build(self.cfg, models=[])
        self.cfg.queue_depth = 7  # a different config = a different release
        rb = release.build(self.cfg, models=[])
        self.assertNotEqual(ra, rb)
        self.assertEqual(release.verify(self.cfg, ra), {"release_id_ok": True, "access_levels_ok": True})
        release.switch(self.cfg, ra)
        self.assertEqual(release.switch(self.cfg, rb), ra)
        ids = json.loads((DEPLOY / "smoke.json").read_text())["ids"]
        by = {q["id"]: q for qs in llm1.dev_sets().values() for q in qs}
        auth = Auth(self.cfg)
        pw = H.users(auth)

        def deploy_and_smoke() -> tuple[str, int]:
            rel = worker.load_release(self.cfg)
            fac, _ = worker.build_factory(self.cfg, rel, "L3", live_rr=False)
            w = H.start_worker(self.cfg, "L3", fac)
            st = H.store(self.cfg, self.clock)
            app = A.create_app(self.cfg, rel, clock=self.clock, store=st, auth=auth)
            c = TestClient(app, base_url="https://testserver")
            self.assertEqual(c.get("/readyz").status_code, 200)
            c.headers["x-csrf-token"] = H.login(c, "alice", pw["alice"])
            ok = sum(c.post("/api/ask", json={"question": by[i]["question"]}).json()["status"] == "ok" for i in ids)
            w.stop()
            st.close()
            return rel["release_id"], ok
        cur, ok_b = deploy_and_smoke()
        self.assertEqual((cur, ok_b), (rb, 10))
        t0 = time.time()
        prev = release.switch(self.cfg, ra)  # rollback: switch the symlink back and restart
        cur, ok_a = deploy_and_smoke()
        secs = time.time() - t0
        self.assertEqual((prev, cur, ok_a), (rb, ra, 10))
        self.assertLess(secs, 600)
        m = json.loads((self.cfg.releases / ra / "manifest.json").read_text())
        self.assertEqual(sha256_obj(m), ra)
        self.assertNotIn("hmac", json.dumps(m).lower())
        H.report("35_rollback", {"seconds": round(secs, 1), "smoke_ok": ok_a, "release_from": rb[:12], "release_to": ra[:12],
                                 "note": "worker restarted in-process with the encoder already cached; a cold worker start "
                                         "adds the measured cold start"})

    def test_29_prompt_path_refuses_start_and_hmac_rotates(self):
        import builtins
        saved = builtins.input
        try:
            worker.forbid_prompt()

            def factory():
                input("Do you wish to run the custom code? [y/N] ")
            w = worker.Worker("L3", factory, self.cfg.socket("L3"))
            w.start()
            self.assertEqual((w.state, w.reason), ("error", "PromptReached"))
        finally:
            builtins.input = saved
        import os
        self.assertEqual(os.environ.get("HF_HUB_OFFLINE"), "1")
        self.assertEqual(os.environ.get("TRANSFORMERS_OFFLINE"), "1")
        from deploy.auth import rotate_key
        a = Auth(self.cfg)
        H.users(a)
        cookie, _ = a.login("alice", "pw-alice-correct-horse")
        self.assertIsNotNone(a.session(cookie))
        rotate_key(self.cfg)
        self.assertIsNone(Auth(self.cfg).session(cookie), "a new release ends every session")

    def test_25_daily_summary_numbers_only(self):
        st = H.store(self.cfg, self.clock)
        st.append({"kind": "request", "request_id": "r1", "user": {"username": "a", "display_name": "Secret Name"},
                   "question": "synthetic secret question", "status": "ok", "ts_start": "2026-10-29T02:00:00.000Z"})
        st.digest()
        H.anchor_now(self.cfg)
        p = ops.daily(self.cfg, "2026-10-29")
        t = p.read_text()
        self.assertIn("requests: 1", t)
        self.assertIn("anchors:", t)
        self.assertNotIn("secret", t.lower())
        self.assertEqual(p.stat().st_mode & 0o777, 0o600)
        st.close()


if __name__ == "__main__":
    unittest.main()
