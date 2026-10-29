"""Generation-1 items 22 / 26 / 27 (stdlib unittest, no GPU, no torch): the live backend with fake engines and encoders,
the submitted-ANS digest, the LLM-1 gemma Gate fit, records replay with a checked binding, and the live-vs-replay check
thresholds. Prints ids only, never question text."""
import copy
import hashlib
import json
import unittest

import live_backend as LB
import llm1
import package as P
import package2 as P2
import retrieve as r
import sealed_replay as SR

_CHUNKS = None


def chunks():
    global _CHUNKS
    if _CHUNKS is None:
        _CHUNKS = r.load_chunks()
    return _CHUNKS


def vec(text: str, d: int = 8) -> list[float]:
    h = hashlib.sha256(text.encode()).digest()
    return [b / 255 - 0.5 for b in h[:d]]


class FakeEngine:
    """Answers by schema: LLM-ID -> none, LLM-ANS -> answers (or a fixed verdict)."""
    thread_safe = False

    def __init__(self, verdict="answers"):
        self.verdict, self.calls = verdict, []

    def chat(self, messages, schema, max_tokens):
        self.calls.append(schema)
        if schema is llm1.ID_SCHEMA:
            return json.dumps({"status": "none", "products": [], "not_products": [], "excluded": []}), 50, 12
        return json.dumps({"verdict": self.verdict}), 900, 5


def fake_path() -> LB.LivePath:
    cs = chunks()
    doc = {r.emb_key("document", r.prefix_text(c, c["text"])): vec(c["chunk_id"]) for c in cs}
    dk = list(doc)

    def enc(q):
        return vec(q), {k: round(abs(vec(k + q, 1)[0]), 6) for k in dk}

    def rerank(q, texts):
        return [vec(q + t, 1)[0] for t in texts]
    return LB.LivePath(cs, doc, enc, rerank)


Q_RULE = "PJI57 的額定扭矩是多少？"   # synthetic, not a dev text: rule route covers it
Q_LLM = "這台驅動器的 Node ID 怎麼設定？"  # no product named: LLM-ID is called


class LiveBackendTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = fake_path()

    def be(self, policy="production", verdict="answers"):
        return LB.LiveBackend(self.path, FakeEngine(verdict), ans_policy=policy, validate=False)

    def test_contract_members(self):
        b = self.be()
        for m in ("thresholds", "ans_free", "normalized", "config", "validated", "synthetic", "route", "top6", "lane_ranks", "ans"):
            self.assertTrue(hasattr(b, m), m)
        self.assertTrue(b.synthetic and not b.validated)

    def test_rule_route_no_llm_call(self):
        b = self.be()
        ro = b.route(Q_RULE)
        self.assertFalse(ro["called"])
        self.assertEqual(b.engine.calls, [])

    def test_llm_id_called_when_needed(self):
        b = self.be()
        self.assertTrue(llm1.needs_llm(Q_LLM))
        ro = b.route(Q_LLM)
        self.assertTrue(ro["called"])
        self.assertIs(b.engine.calls[0], llm1.ID_SCHEMA)
        self.assertEqual(len(b.last["id"]["messages_sha256"]), 64)

    def test_top6_explicit_last_route_and_filter(self):
        b = self.be()
        hits, lr, lt = b.top6(Q_RULE, ["pji57"])
        self.assertEqual(len(hits), 6)
        self.assertEqual(lr, {"products": ["pji57"], "filtered": True})
        self.assertEqual(len(lt), 3)
        self.assertTrue(all(c.get("product_id") in (None, "pji57") for _, c in hits))
        ranks = b.lane_ranks()
        self.assertTrue(set(ranks[hits[0][1]["chunk_id"]]) <= {"bm25", "bge-m3", "m3-colbert"})

    def test_build_live_digest_matches(self):
        pkg, rec = LB.build_live(Q_RULE, self.be("scoring"))
        self.assertEqual(pkg["schema_version"], 2)
        self.assertEqual(rec["submitted_ans_sha256"], pkg["trace"]["ans_input_sha256"])
        self.assertTrue(rec["digest"]["match_ans_input"])
        self.assertTrue(pkg["trace"]["ans"]["model_executed"])
        P2.check(pkg)

    def test_scoring_policy_is_ans_free(self):
        self.assertTrue(self.be("scoring").ans_free)
        self.assertFalse(self.be("production").ans_free)

    def test_validated_uses_llm1_gemma_fit(self):
        b = LB.LiveBackend(self.path, FakeEngine(), validate=True)
        self.assertTrue(b.validated and not b.synthetic)
        self.assertEqual(b.thresholds, P.frozen_thresholds())
        self.assertIn("LLM1.json", b.config()["gate_fit"])
        self.assertNotIn("Gate_fit_T48", json.dumps(b.config()))


class RecordsReplayTest(unittest.TestCase):
    """Host records (p3 / p5 / p7a) rebuild the same package locally, with the ANS binding checked."""

    def test_round_trip_and_tamper(self):
        import gen1_host as H
        path = fake_path()
        be = LB.LiveBackend(path, FakeEngine(), ans_policy="scoring", validate=False)
        live, _ = LB.build_live(Q_RULE, be)
        rec = H.record_of("x1", Q_RULE, H.Recording(be))
        rb = SR.RecordsBackend({"x1": rec}, {"x1": Q_RULE}, validate=False)
        again = P2.build(Q_RULE, rb)
        for k in ("binding_sha256", "ans_input_sha256", "decision", "gate_features"):
            self.assertEqual(again["trace"][k], live["trace"][k], k)
        self.assertEqual(again["answer_view"]["evidence"], live["answer_view"]["evidence"])
        bad = copy.deepcopy(rec)
        bad["ans_messages_sha256"] = "0" * 64
        with self.assertRaises(SystemExit):
            P2.build(Q_RULE, SR.RecordsBackend({"x1": bad}, {"x1": Q_RULE}, validate=False))


def _pkg(ids, final="PASS", ans_sha="a" * 64, verdict="answers"):
    return {"answer_view": {"evidence": [{"chunk_id": c} for c in ids], "decision": {"final": final}, "products": []},
            "trace": {"decision": {s: {"decision": final} for s in ("pre_ans", "base", "final")}, "ans": {"verdict": verdict},
                      "ans_input_sha256": ans_sha}}


def _rec(sub="a" * 64):
    return {"digest": {"match_ans_input": True, "match_full_ans_input": None}, "submitted_ans_sha256": sub, "id_output": None}


class CompareTest(unittest.TestCase):
    def setUp(self):
        self.ids = [f"d{i:03d}" for i in range(100)]
        self.live = {i: {"package": _pkg(list("abcdef")), "record": _rec()} for i in self.ids}
        self.rep = {i: _pkg(list("abcdef")) for i in self.ids}

    def test_identical_is_deploy_ready(self):
        res = LB.compare(self.live, self.rep)
        self.assertTrue(res["deploy_ready"])
        self.assertEqual(res["differences"], [])

    def test_top6_threshold_97(self):
        for i in self.ids[:3]:
            self.live[i]["package"] = _pkg(list("abcdeg"))
        self.assertTrue(LB.compare(self.live, self.rep)["i_top6_identical"]["met"])
        self.live[self.ids[3]]["package"] = _pkg(list("abcdeg"))
        res = LB.compare(self.live, self.rep)
        self.assertFalse(res["i_top6_identical"]["met"])
        self.assertFalse(res["deploy_ready"])
        self.assertIn("not deploy-ready", res["status"])
        self.assertTrue(all("top6 differs from rank 6" in d["causes"][0] for d in res["differences"]))

    def test_final_threshold_98(self):
        for i in self.ids[:2]:
            self.live[i]["package"] = _pkg(list("abcdef"), final="ABSTAIN", verdict="no")
        self.assertTrue(LB.compare(self.live, self.rep)["ii_final_identical"]["met"])
        self.live[self.ids[2]]["package"] = _pkg(list("abcdef"), final="ABSTAIN", verdict="no")
        res = LB.compare(self.live, self.rep)
        self.assertFalse(res["ii_final_identical"]["met"])
        self.assertIn("ANS verdict differs", res["differences"][0]["causes"])

    def test_digest_mismatch_zero(self):
        self.live[self.ids[0]]["package"] = _pkg(list("abcdef"), ans_sha="b" * 64)
        res = LB.compare(self.live, self.rep)
        self.assertEqual(res["iii_digest_mismatch"]["k"], 1)
        self.assertFalse(res["deploy_ready"])

    def test_short_run_not_ready(self):
        res = LB.compare({i: self.live[i] for i in self.ids[:50]}, self.rep)
        self.assertFalse(res["deploy_ready"])


if __name__ == "__main__":
    unittest.main()
