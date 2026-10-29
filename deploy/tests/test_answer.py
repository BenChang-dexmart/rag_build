"""Deploy-1 30(c), 30(d), 33(f): the answer-mode contract with a stub generator over ReplayBackend packages for 30 dev
questions (15 zh, 15 en), the enabling refusals and the Package-1 guard refusals. Prints ids only."""
from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

import llm1
import package
import retrieve as r
from deploy import answer, logstore, tiers, worker
from deploy import app as A
from deploy.auth import Auth
from deploy.tests import helpers as H

ACCEPTED_MD = ("## Generation-1 (test)\n\n### Result\n\n- `stub-gen-cfg`: claude_2 ACCEPTED（待最終驗收） (synthetic test text)\n\n## Next\n")


def dev30() -> list[dict]:
    """The fixed 30 dev questions of 30(b)/(c): the first 15 of `dev` (zh) and of `dev_en` (en) by id."""
    s = llm1.dev_sets()
    return sorted(s["dev"], key=lambda q: q["id"])[:15] + sorted(s["dev_en"], key=lambda q: q["id"])[:15]


def manifest(**over) -> dict:
    m = {"mode": "answer", "flags": {"gate2": False, "lookup": False},
         "answer": {"generation_config": "stub-gen-cfg", "device_class": answer.device_class()}}
    return m | over


class AnswerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.backend = package.ReplayBackend()
        cls.qs = dev30()

    def test_30c_enabling_refusals(self):
        self.assertEqual(answer.answer_allowed(manifest(), milestones_text=ACCEPTED_MD), (True, None))
        self.assertEqual(answer.answer_allowed(manifest())[1], "generation_not_accepted", "the real MILESTONES has none yet")
        self.assertEqual(answer.answer_allowed(manifest(), dev_class="x86_64|other|ram64g|igpu:no", milestones_text=ACCEPTED_MD)[1],
                         "device_class_mismatch")
        self.assertEqual(answer.answer_allowed(manifest(flags={"gate2": True, "lookup": False}), milestones_text=ACCEPTED_MD)[1],
                         "flag_not_adopted:gate2")
        self.assertEqual(answer.answer_allowed(manifest(flags={"gate2": False, "lookup": True}), milestones_text=ACCEPTED_MD)[1],
                         "flag_not_adopted:lookup")
        self.assertEqual(answer.answer_allowed(manifest(mode="search"))[1], "no_generation_config")
        not_yet = ACCEPTED_MD.replace("claude_2 ACCEPTED（待最終驗收）", "pending")
        self.assertIsNone(answer.generation_status("stub-gen-cfg", not_yet))
        loose = ACCEPTED_MD.replace("- `stub-gen-cfg`: claude_2", "- stub-gen-cfg is not yet claude_2")
        self.assertIsNone(answer.generation_status("stub-gen-cfg", loose), "only the exact marker line counts")
        # the production factory never enables answer mode today (falls back to search with a banner)
        cfg, d = H.tmp_cfg()
        try:
            tiers.build_real(cfg)
            from deploy import release
            rid = release.build(cfg, models=[], mode="answer", answer=manifest()["answer"])
            rel = worker.load_release(cfg, rid)
            fac, banner = worker.build_factory(cfg, rel, "L3", live_rr=False)
            self.assertIn("generation_not_accepted", banner)
        finally:
            H.cleanup(d)

    def test_30c_33f_stub_generator_over_replay_through_web(self):
        cfg, d = H.tmp_cfg(rate_per_min=10 ** 6, rate_per_day=10 ** 6)
        try:
            chunks = {c["chunk_id"]: c for c in r.load_chunks()}
            amap = tiers.load_access_map()[0]
            pipe = answer.AnswerPipeline(self.backend, answer.stub_generator, False, cfg.packages, None, amap)
            w = H.start_worker(cfg, "L3", lambda: pipe)
            auth = Auth(cfg)
            pw = H.users(auth)
            st = H.store(cfg, H.Clock())
            rel = H.stub_release(cfg) | {"mode": "answer"}
            app = A.create_app(cfg, rel, clock=H.Clock(), store=st, auth=auth)
            c = TestClient(app, base_url="https://testserver")
            c.headers["x-csrf-token"] = H.login(c, "alice", pw["alice"])
            ok = 0
            for q in self.qs:
                resp = c.post("/api/ask", json={"question": q["question"]}).json()
                self.assertEqual(resp["status"], "ok", q["id"])
                p = package.build(q["question"], self.backend)
                self.assertEqual(resp["citations"], p["answer_view"]["citations"], q["id"])
                self.assertEqual(resp["package_id"], p["trace"]["binding_sha256"], q["id"])
                ok += 1
            recs = [x for sg in logstore.segments(cfg.logs) for x in logstore.read_records(sg.path)[0] if x.get("kind") == "request"]
            self.assertEqual(len(recs), 30)
            for x, q in zip(recs, self.qs):
                p = package.build(q["question"], self.backend)
                self.assertEqual(x["package_id"], p["trace"]["binding_sha256"], q["id"])
                self.assertTrue((cfg.packages / f"{x['package_id']}.json").exists())
                # 33(f): a package rebuilt from the logged ids reproduces package_id
                self.assertEqual(answer.rebind(x, chunks), x["package_id"], q["id"])
            w.stop()
            st.close()
            type(self).n_30c = ok
        finally:
            H.cleanup(d)

    def test_30d_each_guard_failure_keeps_answer_off_and_logs_refused_guard(self):
        src = {"freeze": llm1.FREEZE, "result": llm1.RESULT}
        for g in ("3a", "3b", "3c", "3d"):
            with self.subTest(guard=g):
                cfg, d = H.tmp_cfg()
                try:
                    gi = {}
                    if g == "3a":
                        fz = json.loads(src["freeze"].read_text())
                        fz["part1"]["llm_code_sha256"] = "0" * 64
                        fz["part1"]["registry_sha256"] = "0" * 64
                        p = d / "freeze.json"
                        p.write_text(json.dumps(fz))
                        gi["freeze"] = str(p)
                    elif g == "3b":
                        res = json.loads(src["result"].read_text())
                        res["tampered"] = True
                        p = d / "LLM1.json"
                        p.write_text(json.dumps(res))
                        gi["result"] = str(p)
                    elif g == "3c":
                        out = d / "outputs"
                        shutil.copytree(llm1.RESULT.parent / "LLM1_dev_outputs", out)
                        f = sorted(x for x in out.rglob("*") if x.is_file())[0]
                        f.write_bytes(f.read_bytes() + b"\n")
                        gi["outputs"] = str(out)
                    rel = manifest() | {"answer": manifest()["answer"] | {"guard_inputs": gi}}

                    def factory():
                        with mock.patch.object(package, "_chunks", (lambda: tuple(r.load_chunks()[1:]))) if g == "3d" else _null():
                            answer.run_guards(rel)
                        return answer.AnswerPipeline(self.backend, answer.stub_generator, False, cfg.packages)
                    w = H.start_worker(cfg, "L3", factory)
                    self.assertEqual((w.state, w.reason), ("refused", f"guard_{g}"))
                    auth = Auth(cfg)
                    pw = H.users(auth)
                    st = H.store(cfg, H.Clock())
                    app = A.create_app(cfg, H.stub_release(cfg) | {"mode": "answer"}, clock=H.Clock(), store=st, auth=auth)
                    c = TestClient(app, base_url="https://testserver")
                    c.headers["x-csrf-token"] = H.login(c, "alice", pw["alice"])
                    resp = c.post("/api/ask", json={"question": self.qs[0]["question"]})
                    self.assertEqual((resp.status_code, resp.json()["status"]), (503, "refused_guard"))
                    self.assertNotIn("answer", resp.json())
                    rec = [x for x in st.records_today() if x.get("kind") == "request"]
                    self.assertEqual([(x["status"], x["error_class"]) for x in rec], [("refused_guard", f"guard_{g}")])
                    rz = c.get("/readyz")
                    self.assertEqual(rz.status_code, 503)
                    self.assertEqual(rz.json()["workers"]["L3"]["reason"], f"guard_{g}")
                    w.stop()
                    st.close()
                finally:
                    H.cleanup(d)


class _null:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


if __name__ == "__main__":
    unittest.main()
