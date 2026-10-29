"""Generation-1 item 27 (stdlib unittest, no GPU): the D9 truth table, templates for every reason (zh / en, {products}),
non-PASS never calls the generator, the input allow-list (no trace; no rows under G0), rows-context marking, the render check
and the R5 fallback, deterministic replay of stored calls. Synthetic packages only; prints no question text."""
import copy
import json
import unittest

import generate as G
import replies
from test_answer_check import pkg, cid, claim, out, lk_pkg


class Script:
    """A caller returning scripted texts per step, counting calls."""

    def __init__(self, **texts):
        self.texts, self.steps = texts, []

    def __call__(self, step, messages, schema, max_tokens):
        self.steps.append(step)
        t = self.texts[step]
        return {"text": t if isinstance(t, str) else json.dumps(t, ensure_ascii=False), "tokens_in": 10, "tokens_out": 5, "seconds": 0.0}


def good(p):
    c0 = cid(p, 0)
    return out(claim(product="pji57", attribute="額定扭矩", value="3.2", unit="Nm", evidence=[c0],
                     support=[{"id": c0, "quote": "額定扭矩為 3.2 Nm。"}]))


BAD = out(claim(evidence=[], support=[]))


class D9(unittest.TestCase):
    def setUp(self):
        self.p = pkg()

    def test_truth_table(self):
        g, ins = good(self.p), out(status="insufficient")
        rows = [  # (claims1, claims2, reply_type, reason, rewrite)
            (g, None, "answer", None, False),
            (BAD, g, "answer", None, True),
            (BAD, BAD, "R1", "ANSWER_CHECK_FAILED", True),
            (ins, None, "R1", "GEN_INSUFFICIENT", False),
            (BAD, ins, "R1", "GEN_INSUFFICIENT", True),
            ("{not json", g, "answer", None, True),
        ]
        for c1, c2, rt, reason, rw in rows:
            s = Script(claims1=c1, claims2=c2)
            res = G.run(self.p, s)
            self.assertEqual((res["reply_type"], res["reason"], res["check"]["rewrite"]), (rt, reason, rw))
            self.assertEqual(s.steps, ["claims1", "claims2"] if rw else ["claims1"])
            if rt == "R1":
                self.assertEqual(res["claims"], [])
                self.assertEqual(res["text"], replies.TEMPLATES["R1"]["zh"])

    def test_rewrite_carries_failures(self):
        seen = []

        def call(step, msgs, schema, mt):
            seen.append(msgs)
            return {"text": json.dumps(BAD if step == "claims1" else good(self.p)), "tokens_in": 1, "tokens_out": 1, "seconds": 0}
        G.run(self.p, call)
        self.assertEqual(seen[1][:2], seen[0])
        self.assertIn("C1_NO_EVIDENCE", seen[1][-1]["content"])

    def test_hit_max_reported(self):
        def call(step, msgs, schema, mt):
            return {"text": json.dumps(good(self.p)), "tokens_in": 1, "tokens_out": mt, "seconds": 0}
        self.assertTrue(G.run(self.p, call)["calls"][0]["hit_max"])


class NonPass(unittest.TestCase):
    def test_never_calls_generator_and_templates(self):
        for final, reasons, hint, want in (("ABSTAIN", ["NO_HITS"], None, "R1"), ("ABSTAIN", ["LLM_ANSWERABILITY_NO"], None, "R1"),
                                           ("CLARIFY", ["NO_PRODUCT_MULTI_PRODUCT"], None, "R2"),
                                           ("ABSTAIN", ["CLARIFY_LLM_NO"], "name_product", "R3")):
            for q, lang in (("額定扭矩是多少？", "zh"), ("What is the rated torque?", "en")):
                p = copy.deepcopy(pkg(question=q))
                p["answer_view"]["decision"].update(final=final, reasons=reasons, hint=hint)
                s = Script()
                res = G.run(p, s)
                self.assertEqual(s.steps, [])
                self.assertEqual(res["reply_type"], want)
                self.assertNotIn(reasons[0], res["text"])  # internal reasons never in customer text
                if want in ("R2", "R3"):
                    self.assertIn("PJI57", res["text"])
                    self.assertNotIn("PJI78", res["text"])
                self.assertEqual(res["footer"], replies.FOOTER[lang])

    def test_products_all_three_when_no_product_evidence(self):
        p = copy.deepcopy(pkg(products=(), prods=[None] * 6))
        p["answer_view"]["decision"].update(final="CLARIFY", reasons=["X"], hint=None)
        self.assertIn("PJI57、PJI78、PJI106", G.run(p, Script())["text"])
        self.assertIn("PJI57, PJI78, PJI106", replies.non_pass(p["answer_view"], "en")[1])

    def test_escalate_unreachable(self):
        p = copy.deepcopy(pkg())
        p["answer_view"]["decision"]["final"] = "ESCALATE"
        with self.assertRaises(AssertionError):
            G.run(p, Script())


class Input(unittest.TestCase):
    FORBIDDEN = ("trace", "provenance", "manifest", "score", "rank", "rrf", "ce_", "binding", "verdict", "gate")

    def keys(self, o, acc):
        if isinstance(o, dict):
            for k, v in o.items():
                acc.add(k)
                self.keys(v, acc)
        elif isinstance(o, list):
            for v in o:
                self.keys(v, acc)
        return acc

    def test_allow_list(self):
        gi = G.generator_input(pkg())
        for k in self.keys(gi, set()):
            self.assertFalse(any(f in k for f in self.FORBIDDEN), k)
        msgs = G.claims_messages(pkg())
        self.assertNotIn("binding_sha256", json.dumps(msgs))

    def test_g0_has_no_rows_and_refuses_row_packages(self):
        self.assertEqual(G.generator_input(pkg())["lookup"], [])
        with self.assertRaises(SystemExit):
            G.generator_input(lk_pkg("6071h 的單位是什麼？"), "G0")

    def test_rows_context_marking(self):
        p = lk_pkg("6071h 的單位是什麼？")
        m = G.claims_messages(p, "rows-context")
        self.assertIn("僅供參考，不可引用", m[1]["content"])
        self.assertIn("Never cite them", m[0]["content"])
        self.assertIn(p["answer_view"]["lookup"][0]["record_id"], m[1]["content"])

    def test_untruncated_six_chunks(self):
        p = pkg(texts=["額定扭矩為 3.2 Nm。" + "長" * 5000, "b", "c", "d", "e", "f"])
        m = G.claims_messages(p)[1]["content"]
        self.assertIn("長" * 5000, m)
        self.assertEqual(sum(cid(p, i) in m for i in range(6)), 6)


class Render(unittest.TestCase):
    def setUp(self):
        self.p = pkg()
        self.claims = good(self.p)["claims"]

    def test_render_check(self):
        self.assertEqual(replies.render_check("額定扭矩為 3.2 Nm。[c1]", self.claims), [])
        self.assertTrue(replies.render_check("額定扭矩為 3.2 Nm。", self.claims))  # untagged number
        self.assertTrue(replies.render_check("額定扭矩為 3.5 Nm。[c1]", self.claims))  # token not in claim
        self.assertTrue(replies.render_check("見 [c9]。", self.claims))  # unknown tag

    def test_model_render_and_fallback(self):
        ok = G.run(self.p, Script(claims1=good(self.p), render="PJI57 的額定扭矩是 3.2 Nm。[c1]"), render="model")
        self.assertFalse(ok["render_fallback"])
        self.assertNotIn("[c1]", ok["text"])
        self.assertIn(f"〔{cid(self.p, 0)} p. 0〕", ok["text"])
        bad = G.run(self.p, Script(claims1=good(self.p), render="額定扭矩是 9.9 Nm。[c1]"), render="model")
        self.assertTrue(bad["render_fallback"])
        self.assertEqual(bad["text"], replies.template_reply(self.claims, self.p["answer_view"], "zh"))

    def test_template_is_default_and_has_no_model_call(self):
        s = Script(claims1=good(self.p))
        res = G.run(self.p, s)
        self.assertEqual(s.steps, ["claims1"])
        self.assertEqual(res["render"], "template")


class Replay(unittest.TestCase):
    def test_replay_reproduces_and_refuses_changed_input(self):
        p = pkg()
        a = G.run(p, Script(claims1=BAD, claims2=good(p)))
        b = G.run(p, G.ReplayCaller(a["calls"]))
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
        p2 = pkg(texts=["額定扭矩為 3.2 Nm。改", "b", "c", "d", "e", "f"])
        with self.assertRaises(SystemExit):
            G.run(p2, G.ReplayCaller(a["calls"]))


class G1aRun(unittest.TestCase):
    def test_g1a_call_only_with_rows_and_pass(self):
        p = lk_pkg("6071h 的單位是什麼？")
        s = Script(g1a={"verdict": "no", "attribute": "", "condition": None, "record_ids": []}, claims1=out(status="insufficient"))
        res = G.run(p, s, setting="G1a")
        self.assertEqual(s.steps, ["g1a", "claims1"])
        self.assertEqual(res["g1a"]["verdict"], "no")
        s2 = Script(claims1=good(pkg()))
        G.run(pkg(), s2, setting="G1a")
        self.assertEqual(s2.steps, ["claims1"])


if __name__ == "__main__":
    unittest.main()


class MergeGeneration(unittest.TestCase):
    """gen1.merge_generation: host lines are replayed locally on the frozen dev packages; any difference refuses."""

    def test_replay_identity_and_refusal(self):
        import tempfile
        from pathlib import Path
        import gen1
        import llm1
        import package as P
        import package2 as P2
        sets = llm1.dev_sets()
        be = P.ReplayBackend(sets)
        q = next(q for qs in sets.values() for q in qs
                 if P2.build(q["question"], be, lookup=False)["answer_view"]["decision"]["final"] == "PASS")
        pk = P2.build(q["question"], be, lookup=False)
        res = G.run(pk, G.StubCaller(pk, "bad-then-good"), render="model")
        line = {"key": f"gemma-fp8|{q['id']}|G0|model|r1", "build": "gemma-fp8", "qid": q["id"], **res, "seconds_total": 0.1}
        with tempfile.TemporaryDirectory() as d:
            back, out = Path(d) / "back", Path(d) / "out"
            (back / "gen1_gen_boot1_gemma-fp8").mkdir(parents=True)
            f = back / "gen1_gen_boot1_gemma-fp8" / "gemma-fp8.jsonl"
            f.write_text(json.dumps(line, ensure_ascii=False) + "\n", "utf-8")
            got = gen1.merge_generation(back, out)
            self.assertEqual(list(got.values())[0]["replay_identical"], 1)
            self.assertTrue((out / "gemma-fp8" / "r1.jsonl").exists())
            bad = dict(line, text=line["text"] + "x")
            f.write_text(json.dumps(bad, ensure_ascii=False) + "\n", "utf-8")
            with self.assertRaises(SystemExit):
                gen1.merge_generation(back, Path(d) / "out2")
