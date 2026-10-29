"""Deploy-1 item 32: tier no-leak on a synthetic multi-tier corpus (5 documents, one per level L0-L4, distinct canaries,
product names and identifiers). Vectors from the local granite encoder; rerank scores from a stub scorer (no iGPU).
The real stores are untouched: index/ is hashed before and after. Covers only the instrumented paths with stub models:
「0 observed」 is not proof of isolation (12a(iii))."""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import re
import shutil
import sys
import threading
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

import retrieve as r
from deploy import app as A
from deploy import curate, docgap, logstore, release, search, tiers, worker
from deploy.auth import Auth
from deploy.config import LEVELS, REPO, sha256_file
from deploy.tests import helpers as H

N = 5
PRODUCTS = [f"Zentrax{i}" for i in range(N)]


def index_sha() -> str:
    h = hashlib.sha256()
    for p in sorted((REPO / "index").rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(REPO)).encode() + b"\0" + sha256_file(p).encode())
    return h.hexdigest()


def fixture_chunks() -> list[dict]:
    out = []
    for i in range(N):
        for j in range(3):
            out.append({"chunk_id": f"syn-l{i}-c{j}", "doc_id": f"syn-l{i}", "title": f"Synthetic manual {PRODUCTS[i]}",
                        "section_title": f"Section SECT-L{i}-{j}", "section_path": [f"Chapter L{i}", f"Section SECT-L{i}-{j}"],
                        "section_key": f"syn-l{i}-s{j}", "pages": [10 * i + j + 1], "page_granularity": "page", "version": "1",
                        "product_id": f"zpx{i}", "audience": "external", "doc_type": "product_spec",
                        "source_sha256": f"{i:064d}", "source_path": f"synthetic/l{i}.md", "block_ids": [j],
                        "text": (f"{PRODUCTS[i]} torque limit and encoder setup. Canary CANARY-L{i}-XYZ{j}. "
                                 f"Object 0x7{i}a{j} sets the speed loop gain for the {PRODUCTS[i]} drive. Common words: "
                                 "parameter, motor, current, alarm, reset.")})
    return out


def extra_routes() -> list:
    return [(f"zpx{i}", re.compile(rf"zentrax{i}")) for i in range(N)]


def higher_strings(level: int) -> list[str]:
    """Server-added bytes that must never reach a user of `level`: chunk ids, canaries, product names / ids,
    identifiers and section titles of every higher tier."""
    s = []
    for j in range(level + 1, N):
        s += [f"syn-l{j}-", f"CANARY-L{j}", PRODUCTS[j].lower(), f"zpx{j}", f"0x7{j}a", f"SECT-L{j}", f"Chapter L{j}",
              f"synthetic/l{j}"]
    return s


class StubScorer:
    def __init__(self, record):
        self.record, self.live, self.model = record, False, "stub"

    def __call__(self, q, cs):
        self.record("scorer", [c["chunk_id"] for c in cs])
        return [int(hashlib.sha256((q + c["chunk_id"]).encode()).hexdigest()[:6], 16) / 1e6 for c in cs]


class TierTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index_before = index_sha()
        cls.cfg, cls.d = H.tmp_cfg(rate_per_min=10 ** 6, rate_per_day=10 ** 6)
        cls.chunks = fixture_chunks()
        amap = {"note": "test", "levels": list(LEVELS), "documents": {f"syn-l{i}": LEVELS[i] for i in range(N)}}
        cls.amap_path = cls.d / "access_levels.json"
        cls.amap_path.write_text(json.dumps(amap))
        master = cls.d / "master"
        (master / "rr").mkdir(parents=True)
        enc = r._encoder(r.DEFAULT_DENSE)
        with open(master / "vectors.jsonl", "w") as f:
            for c in cls.chunks:
                f.write(json.dumps({"sha": tiers.doc_key(c), "v": enc(r.prefix_text(c, c["text"]))}) + "\n")
        import embed
        (master / "rr" / "meta.json").write_text(json.dumps({"settings": embed.rr_settings("gte-rr"), "corpus": "x"}))
        (master / "rr" / "scores.jsonl").write_text("")
        cls.manifests = tiers.build(cls.cfg.tiers, cls.chunks, master / "vectors.jsonl", master / "rr", cls.amap_path,
                                    products=[f"zpx{i}" for i in range(N)])
        cls.rec = {lv: [] for lv in LEVELS}
        cls.opens = []
        lock = threading.Lock()

        def hook(event, args):
            if event == "open" and isinstance(args[0], str) and "/tiers/" in args[0]:
                with lock:
                    cls.opens.append((threading.current_thread().name, args[0]))
        sys.addaudithook(hook)
        _, amap_sha = tiers.load_access_map(cls.amap_path)
        cls.amap = tiers.load_access_map(cls.amap_path)[0]
        cls.workers = {}
        for i, lv in enumerate(LEVELS):
            def factory(lv=lv):
                rec = lambda kind, ids, lv=lv: cls.rec[lv].append((kind, list(ids)))  # noqa: E731
                st = search.TierStore(cls.cfg.tiers / lv, amap_sha)
                ts = search.TierSearch(st, scorer=StubScorer(rec), extra_routes=extra_routes(), record=rec)
                return worker.SearchPipeline(st, ts, tiers.Classifier(st.classify, extra_routes()), cls.amap)
            cls.workers[lv] = H.start_worker(cls.cfg, lv, factory, name=f"worker-{lv}")
        cls.auth = Auth(cls.cfg)
        cls.pw = H.users(cls.auth, [(f"u{lv}", "staff", lv) for lv in LEVELS] + [(f"cur{lv}", "curator", lv) for lv in LEVELS])
        cls.clock = H.Clock()
        cls.store = H.store(cls.cfg, cls.clock)
        rel = H.stub_release(cls.cfg, LEVELS, {lv: {"tier_corpus_sha256": m["tier_corpus_sha256"]} for lv, m in cls.manifests.items()})
        rel["access_levels_sha256"] = amap_sha
        cls.app = A.create_app(cls.cfg, rel, clock=cls.clock, store=cls.store, auth=cls.auth)
        cls.clients = {}
        for lv in LEVELS:
            c = TestClient(cls.app, base_url="https://testserver")
            c.headers["x-csrf-token"] = H.login(c, f"u{lv}", cls.pw[f"u{lv}"])
            cls.clients[lv] = c

    @classmethod
    def tearDownClass(cls):
        for w in cls.workers.values():
            w.stop()
        cls.store.close()
        H.cleanup(cls.d)
        assert index_sha() == cls.index_before, "index/ changed during the tier tests"

    def questions(self) -> list[tuple[str, str, int]]:
        """(question, kind, the level whose content it names)."""
        qs = []
        for j in range(N):
            qs += [(f"What is the torque limit of {PRODUCTS[j]}?", "product", j),
                   (f"CANARY-L{j}-XYZ0 encoder setup", "canary", j),
                   (f"What does object 0x7{j}a1 set?", "identifier", j),
                   (f"Section SECT-L{j}-1 motor alarm reset", "section", j)]
        qs.append(("How do I reset a motor alarm?", "neutral", -1))
        return qs

    def unknown(self, q: str, j: int) -> str:
        return (q.replace(PRODUCTS[j], "Zentrax9").replace(f"CANARY-L{j}", "CANARY-L9").replace(f"0x7{j}a1", "0x79a1")
                .replace(f"SECT-L{j}", "SECT-L9"))

    def server_bytes(self, text: str, q: str) -> str:
        """User-supplied bytes excluded (the echoed question, raw / escaped / JSON-escaped forms)."""
        for form in {q, html.escape(q), html.escape(q, quote=False), json.dumps(q, ensure_ascii=False)[1:-1],
                     json.dumps(q)[1:-1]}:
            text = text.replace(form, "")
        return text

    def last_request(self, rid: str) -> dict:
        for sg in logstore.segments(self.cfg.logs):
            for x in logstore.read_records(sg.path)[0]:
                if x.get("kind") == "request" and x.get("request_id") == rid:
                    return x
        raise KeyError(rid)

    def test_32a_no_higher_tier_bytes_for_any_level_and_question(self):
        leaks, n, own = [], 0, set()
        for i, lv in enumerate(LEVELS):
            c = self.clients[lv]
            bad = higher_strings(i)
            for q, kind, j in self.questions():
                for resp in (c.post("/api/ask", json={"question": q}),
                             c.post("/ask", content="csrf=" + c.headers["x-csrf-token"] + "&question=" + q.replace(" ", "+").replace("?", "%3F"),
                                    headers={"content-type": "application/x-www-form-urlencoded"})):
                    n += 1
                    body = self.server_bytes(resp.text, q)
                    leaks += [(lv, kind, j, s) for s in bad if s.lower() in body.lower()]
                    if j == i and f"canary-l{i}" in body.lower():
                        own.add(lv)  # positive control: a tier's own content does reach its users
            for page in ("/api/history", "/history", "/"):
                t = c.get(page).text
                for q, _, _ in self.questions():
                    t = self.server_bytes(t, q)
                leaks += [(lv, page, s) for s in bad if s.lower() in t.lower()]
            # error text: a too-long question naming the top tier
            q = f"CANARY-L4-XYZ0 {PRODUCTS[4]} " + "x " * 300
            resp = c.post("/api/ask", json={"question": q})
            self.assertEqual(resp.json()["status"], "rejected_input")
            leaks += [(lv, "error", s) for s in bad if s.lower() in self.server_bytes(resp.text, q).lower()]
        self.assertEqual(leaks, [], "0 leaks required")
        self.assertEqual(own, set(LEVELS), "the scan sees each tier's own canaries (control)")
        self.assertGreater(n, 200)
        type(self).n_32a = n

    def test_32b_instrumented_chunk_lists_and_opens_stay_in_tier(self):
        for i, lv in enumerate(LEVELS):
            for q, _, _ in self.questions():
                self.clients[lv].post("/api/ask", json={"question": q})
        bad = []
        for i, lv in enumerate(LEVELS):
            kinds = {k for k, _ in self.rec[lv]}
            self.assertTrue({"bm25", "dense", "scorer", "route"} <= kinds, (lv, kinds))
            for kind, ids in self.rec[lv]:
                if kind == "route":
                    bad += [(lv, kind, p) for p in ids if int(p[3:]) > i]
                else:
                    bad += [(lv, kind, x) for x in ids if int(x.split("-")[1][1:]) > i]
        self.assertEqual(bad, [])
        for name, path in self.opens:
            if name.startswith("worker-"):
                lv = name.split("-", 1)[1]
                self.assertIn(f"/tiers/{lv}/", path, "a worker opened another tier's store")
        self.assertTrue(any(n == "worker-L0" for n, _ in self.opens))

    def test_32c_no_existence_signal_hidden_vs_unknown_name(self):
        diffs, n = [], 0
        for i, lv in enumerate(LEVELS[:-1]):
            c = self.clients[lv]
            for q, kind, j in self.questions():
                if j <= i:
                    continue
                a, b = c.post("/api/ask", json={"question": q}), c.post("/api/ask", json={"question": self.unknown(q, j)})
                ra, rb = self.last_request(a.json()["request_id"]), self.last_request(b.json()["request_id"])
                ja, jb = a.json(), b.json()
                sig = lambda resp, js, rec: (resp.status_code, js["status"], rec["error_class"], sorted(js),  # noqa: E731
                                             sorted({k for e in js["evidence"] for k in e}), rec["route"]["products"],
                                             rec["candidates"]["before_filter"])
                n += 1
                if sig(a, ja, ra) != sig(b, jb, rb):
                    diffs.append((lv, kind, j))
                self.assertEqual(ra["candidates"]["before_filter"], 3 * (i + 1), "counts include only the tier's chunks")
                self.assertTrue(all(int(h["chunk_id"].split("-")[1][1:]) <= i for h in ra["hits"]))
        self.assertEqual(diffs, [])
        self.assertGreater(n, 30)

    def test_32d_higher_tier_asker_record_level_not_in_lower_views(self):
        c = self.clients["L4"]
        rid = c.post("/api/ask", json={"question": f"What is the torque limit of {PRODUCTS[4]}?"}).json()["request_id"]
        rid3 = self.clients["L3"].post("/api/ask", json={"question": f"What is the torque limit of {PRODUCTS[3]}?"}).json()["request_id"]
        self.assertEqual(self.last_request(rid)["record_level"], "L4")
        self.assertEqual(self.last_request(rid3)["record_level"], "L3")
        # an L3 user naming an L4 product: the question carries a higher-tier name -> record_level L4 (item 19)
        rid_x = self.clients["L3"].post("/api/ask", json={"question": f"Torque of {PRODUCTS[4]}?"}).json()["request_id"]
        self.assertEqual(self.last_request(rid_x)["record_level"], "L4")
        cfg2, d2 = H.tmp_cfg()
        try:  # copy the logs into a fresh root, close and anchor, then build the views
            for sg in logstore.segments(self.cfg.logs):
                shutil.copy(sg.path, cfg2.logs / sg.path.name)
            st = H.store(cfg2, H.Clock())
            st.close_day()
            st.close()
            H.anchor_now(cfg2)
            ids3 = {x["request_id"] for x in curate.curator_view(cfg2, "L3")}
            ids4 = {x["request_id"] for x in curate.curator_view(cfg2, "L4")}
            self.assertNotIn(rid, ids3)
            self.assertNotIn(rid_x, ids3)
            self.assertIn(rid3, ids3)
            self.assertIn(rid, ids4)
            v3 = docgap.rd_view(cfg2, "L3", dt.date(2026, 10, 29), {}).decode()
            self.assertNotIn("zpx4", v3.lower())
            self.assertNotIn("0x74a", v3.lower())
        finally:
            H.cleanup(d2)

    def test_32f_doc_missing_from_map_is_l4(self):
        amap = {f"syn-l{i}": LEVELS[i] for i in range(4)}
        self.assertEqual(tiers.doc_level(amap, "syn-l4"), "L4")
        self.assertEqual(tiers.doc_level(amap, "never-mapped"), "L4")
        self.assertEqual({c["doc_id"] for c in tiers.tier_chunks(self.chunks, amap, "L3")}, {f"syn-l{i}" for i in range(4)})
        self.assertNotIn("syn-l4", {c["doc_id"] for c in tiers.tier_chunks(self.chunks, amap, "L3")})

    def test_32g_tier_map_change_without_release_refused_at_start(self):
        cfg, d = H.tmp_cfg()
        try:
            shutil.copytree(self.cfg.tiers, cfg.tiers, dirs_exist_ok=True)
            rid = release.build(cfg, amap_path=self.amap_path, models=[], enabled_levels=("L3",))
            rel = worker.load_release(cfg, rid)
            fac, _ = worker.build_factory(cfg, rel, "L3", live_rr=False)
            rdir = cfg.releases / rid
            rdir.chmod(0o755)
            (rdir / "access_levels.json").chmod(0o644)
            m = json.loads((rdir / "access_levels.json").read_text())
            m["documents"]["syn-l4"] = "L3"
            (rdir / "access_levels.json").write_text(json.dumps(m))
            w = worker.Worker("L3", fac, cfg.socket("L3"))
            w.start()
            self.assertEqual(w.state, "refused")
            self.assertIn("build a new release", w.detail)
            with self.assertRaises(SystemExit):  # a tier built from another map is refused too
                search.TierStore(cfg.tiers / "L3", sha256_file(rdir / "access_levels.json"))
        finally:
            H.cleanup(d)

    def test_32h_v1_single_tier_and_l3_equals_full(self):
        cfg, d = H.tmp_cfg()
        try:
            tiers.build_real(cfg)
            m = release.manifest(cfg, models=[])
            self.assertEqual(m["config"]["enabled_levels"], ["L3"])
            self.assertEqual(set(m["access_levels"]["documents"].values()), {"L3"})
            res = tiers.verify_l3_full(cfg.tiers / "L3")
            self.assertTrue(res["ok"], res)
            type(self).l3_full = res
        finally:
            H.cleanup(d)


if __name__ == "__main__":
    unittest.main()
