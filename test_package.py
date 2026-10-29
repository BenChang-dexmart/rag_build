"""Package-1 item 15 (stdlib unittest, no GPU): answer_view allow-list, ANS / Gate-2 truth table, binding, trace-only
fields, refusal guards 3(a)-(d), sealed paths during --replay-dev, a fixed small-subset parity and the 13(b)
self-consistency against llm1.collect (a recording adapter around Routed.top6; frozen code unmodified).
Runs under `python3 -m unittest test_package` and pytest. Prints ids only, never question text."""
import copy
import json
import shutil
import subprocess
import sys
import tempfile
import contextlib
import io
import unittest
from pathlib import Path
from unittest import mock

import llm1
import package as P
import retrieve as r

_BE = None


def replay() -> P.ReplayBackend:
    global _BE
    if _BE is None:
        _BE = P.ReplayBackend()
    return _BE


def dev_q(qid: str) -> dict:
    return next(q for qs in llm1.dev_sets().values() for q in qs if q["id"] == qid)


def chunk(i: int, product="pji57", text=None) -> dict:
    return {"chunk_id": f"doc:v1:s{i:03d}:c000", "doc_id": "doc", "title": "T", "section_title": f"S{i}", "section_path": [f"S{i}"],
            "product_id": product, "version": "v1", "pages": [i, i], "page_granularity": "page", "text": text or f"text {i}",
            "source_path": f"sources/doc/{i}.md", "source_sha256": f"{i:064x}", "section_key": f"k{i}", "block_ids": [f"s{i:03d}:b000"],
            "base_rank": i, "rrf_score": 0.03, "ce_score": 1.5}


class Fake:
    """A backend from fixed parts: route, hits ((score, chunk) pairs), last_route, last_top, lane ranks, ANS record."""
    name, ans_free, synthetic = "fake", False, True

    def __init__(self, hits, products=("pji57",), top=(9.0, 0.5, 0.4), verdict="answers", parse_failed=False, ranks=None,
                 thresholds=None, kind="rule", excluded=()):
        self.hits, self.products, self.top, self.ranks = hits, list(products), list(top), ranks or {}
        self.verdict, self.parse_failed, self.kind, self.excluded = verdict, parse_failed, kind, list(excluded)
        self.thresholds = thresholds or {"t_lex": None}
        self.ans_calls = 0

    def route(self, q):
        return {"rule": self.products, "called": False, "kind": self.kind, "products": self.products, "why": [], "excluded": self.excluded}

    def top6(self, q, products):
        return list(self.hits), {"products": list(products), "filtered": bool(products)}, self.top

    def lane_ranks(self):
        return self.ranks

    def ans(self, q, proj):
        self.ans_calls += 1
        return {"verdict": self.verdict, "parse_failed": self.parse_failed, "source": "stored"}

    def normalized(self, q):
        return {"query_tokens": q.split(), "appended": {}}


def hits(n=6, product="pji57", start=0):
    return [(10.0 - i, chunk(i, product)) for i in range(start, start + n)]


class AllowList(unittest.TestCase):
    FORBIDDEN = ("score", "rrf", "ce_", "base_rank", "terms", "lanes", "tokens", "bm25", "rank_internal", "lex", "margin", "s1")

    def keys(self, o, out):
        if isinstance(o, dict):
            for k, v in o.items():
                out.add(k)
                self.keys(v, out)
        elif isinstance(o, list):
            for v in o:
                self.keys(v, out)
        return out

    def test_answer_view_fields(self):
        for p in (P.build("PJI57 額定電流", Fake(hits())), P.build(dev_q("ho6-064")["question"], replay())):
            v = p["answer_view"]
            self.assertEqual(set(v), set(P.ANSWER_VIEW_KEYS))
            self.assertEqual(set(v["decision"]), {"final", "reasons", "hint"})
            for e in v["evidence"]:
                self.assertEqual(set(e), set(P.EVIDENCE_KEYS))
            self.assertEqual(v["citations"], [e["chunk_id"] for e in v["evidence"]])
            bad = {k for k in self.keys(v, set()) if any(f in k.lower() for f in self.FORBIDDEN)}
            self.assertEqual(bad, set(), "score / rank-internal / BM25-term / RRF fields in answer_view")
            self.assertEqual([e["rank"] for e in v["evidence"]], list(range(1, len(v["evidence"]) + 1)))

    def test_schema_version_rejected(self):
        p = P.build("q", Fake(hits()))
        self.assertIs(P.check(p), p)
        for bad in (2, None, "1"):
            with self.assertRaises(ValueError):
                P.check(p | {"schema_version": bad})


class TruthTable(unittest.TestCase):
    T = {"t_lex": 1.0}
    F = {"PASS": {"n_hits": 6, "s1": 1.0, "margin": 0.1, "lex": 2.0, "ce": None, "names": True, "products": ["pji57"]},
         "CLARIFY": {"n_hits": 6, "s1": 1.0, "margin": 0.1, "lex": 2.0, "ce": None, "names": False, "products": ["pji57", "pji78"]},
         "ABSTAIN": {"n_hits": 6, "s1": 1.0, "margin": 0.1, "lex": 0.5, "ce": None, "names": True, "products": ["pji57"]}}
    VERDICTS = {"answers": ("answers", False), "partial": ("partial", False), "no": ("no", False), "parse_failed": ("answers", True)}

    def test_table(self):
        for pre, f in self.F.items():
            for vname, (v, pf) in self.VERDICTS.items():
                for g2 in (False, True):
                    with self.subTest(pre=pre, verdict=vname, gate2=g2):
                        d = P.policy(f, self.T, {"verdict": v, "parse_failed": pf, "source": "stored"}, g2)
                        self.assertEqual(d["pre_ans"]["decision"], pre)
                        need = pre == "PASS" or (g2 and pre == "CLARIFY")
                        self.assertEqual((d["required"], d["applied"]), (need, need))
                        base = "ABSTAIN" if pre == "PASS" and vname == "no" else pre
                        self.assertEqual(d["base"]["decision"], base)
                        if pre == "PASS" and vname == "no":
                            self.assertEqual(d["base"]["reasons"], [r.LLM_NO])
                        fire = g2 and pre == "CLARIFY" and vname == "no"
                        self.assertEqual(d["final"]["decision"], "ABSTAIN" if fire else base)
                        self.assertEqual(d["transforms"], ["gate2"] if fire else [])
                        self.assertEqual(d["hint"], "name_product" if fire else None)
                        if fire:
                            self.assertEqual(d["final"]["reasons"], ["CLARIFY_LLM_NO"])
                        if pre == "PASS" and vname == "partial":
                            self.assertEqual(d["final"]["decision"], "PASS")  # partial stays PASS

    def test_no_hits(self):
        f = {"n_hits": 0, "s1": 0.0, "margin": 0.0, "lex": 0.0, "ce": None, "names": False, "products": []}
        for g2 in (False, True):
            d = P.policy(f, self.T, None, g2)
            self.assertEqual((d["pre_ans"]["decision"], d["base"]["decision"], d["final"]["decision"]), ("ABSTAIN",) * 3)
            self.assertEqual(d["final"]["reasons"], [r.NO_HITS])
            self.assertFalse(d["required"] or d["applied"])
            fb = Fake([], verdict="no")
            p = P.build("q", fb, gate2=g2)
            self.assertEqual(fb.ans_calls, 0)  # ANS not used with no hits
            self.assertEqual(p["answer_view"]["decision"]["final"], "ABSTAIN")
            self.assertFalse(p["trace"]["ans"]["available"] or p["trace"]["ans"]["applied"] or p["trace"]["ans"]["model_executed"])

    def test_missing_required_ans_refuses(self):
        with self.assertRaises(SystemExit):
            P.policy(self.F["PASS"], self.T, None, False)
        with self.assertRaises(SystemExit):
            P.policy(self.F["CLARIFY"], self.T, None, True)
        self.assertEqual(P.policy(self.F["CLARIFY"], self.T, None, False)["final"]["decision"], "CLARIFY")

    def test_build_and_transform_agree(self):
        """build(gate2) and transform() of the gate2-off package give the same final (Gate-2 from the same packages)."""
        cl = hits(3, "pji57") + hits(3, "pji78", 3)  # two products, none named: CLARIFY
        for v, pf in self.VERDICTS.values():
            for hs, prods in ((hits(), ["pji57"]), (cl, [])):
                off = P.build("q", Fake(hs, products=prods, verdict=v, parse_failed=pf, thresholds=self.T))
                on = P.build("q", Fake(hs, products=prods, verdict=v, parse_failed=pf, thresholds=self.T), gate2=True)
                self.assertEqual(P.transform(off, False)["final"], off["answer_view"]["decision"]["final"])
                if off["trace"]["ans"]["available"]:
                    self.assertEqual(P.transform(off, True)["final"], on["answer_view"]["decision"]["final"])
                elif off["trace"]["decision"]["base"]["decision"] == "CLARIFY":  # reviewer: refuse, never a silent CLARIFY
                    with self.assertRaises(SystemExit):
                        P.transform(off, True)
                self.assertEqual("ANS_PARSE_FAILED" in on["answer_view"]["warnings"], pf)
                self.assertFalse(on["trace"]["ans"]["model_executed"])

    def test_stored_package_without_question_refused(self):
        """Reviewer round 2: a package without its question (as stored in Package1_dev.json) is refused explicitly."""
        p = P.build("q", Fake(hits(), products=["pji57"], verdict="answers", parse_failed=False, thresholds=self.T))
        del p["answer_view"]["question"]
        with self.assertRaises(SystemExit):
            P.check(p)

    def test_replay_rejects_non_dev_without_echo(self):
        """Reviewer: a non-dev question is refused with a message that never carries the question text."""
        b = P.ReplayBackend.__new__(P.ReplayBackend)
        b.ids, b.routes = {}, {}
        with self.assertRaises(SystemExit) as e:
            b.route("SECRET-QUESTION-TEXT")
        self.assertNotIn("SECRET", str(e.exception.code))

    def test_warnings(self):
        cl = hits(3, "pji57") + hits(3, "pji78", 3)
        p = P.build("q", Fake(cl, products=[], kind="abandoned", parse_failed=True))
        self.assertEqual(p["answer_view"]["warnings"], ["NO_PRODUCT_MULTI_PRODUCT", "ROUTE_ABANDONED", "ERRATA_UNCHECKED"])
        p = P.build("q", Fake(hits(), kind="named", excluded=["pji78"], parse_failed=True))
        self.assertEqual(p["answer_view"]["warnings"], ["PRODUCT_EXCLUDED", "ANS_PARSE_FAILED", "ERRATA_UNCHECKED"])


class Binding(unittest.TestCase):
    def test_any_change_changes_binding(self):
        base = P.build("PJI57 額定電流", Fake(hits()))
        b0 = base["trace"]["binding_sha256"]
        variants = {}
        h = hits()
        h[2] = (h[2][0], h[2][1] | {"text": "changed"})
        variants["text"] = ("PJI57 額定電流", h)
        h = hits()
        h[0], h[1] = h[1], h[0]
        variants["order"] = ("PJI57 額定電流", h)
        h = hits()
        h[3] = (h[3][0], h[3][1] | {"chunk_id": "doc:v1:other"})
        variants["chunk_id"] = ("PJI57 額定電流", h)
        h = hits()
        h[4] = (h[4][0], h[4][1] | {"pages": [99, 99]})
        variants["pages"] = ("PJI57 額定電流", h)
        variants["question"] = ("PJI57 額定電壓", hits())
        for name, (q, hs) in variants.items():
            with self.subTest(change=name):
                p = P.build(q, Fake(hs))
                self.assertNotEqual(p["trace"]["binding_sha256"], b0)
                with self.assertRaises(SystemExit):
                    P.accept_verdict(p, {"verdict": "answers", "binding_sha256": b0})  # a verdict carrying the old binding
        self.assertEqual(P.accept_verdict(base, {"verdict": "answers", "binding_sha256": b0})["verdict"], "answers")


class MutatedPackage(unittest.TestCase):
    """Codex review B 1: an already-built package changed in place, its stored digests and verdict kept, is refused by
    accept_verdict, transform and check."""

    def mutations(self):
        def text(v): v["evidence"][2]["text"] += " x"
        def pages(v): v["evidence"][1]["pages"] = [99, 99]
        def question(v): v["question"] += "?"
        def products(v): v["products"] = ["pji78"]
        def order(v): v["evidence"][0], v["evidence"][1] = v["evidence"][1], v["evidence"][0]
        def title(v): v["evidence"][3]["title"] = "Other"
        return {f.__name__: f for f in (text, pages, question, products, order, title)}

    def test_mutations_refused(self):
        p = P.build("PJI57 額定電流", Fake(hits()))
        verdict = {"verdict": "answers", "binding_sha256": p["trace"]["binding_sha256"]}
        self.assertIs(P.check(p), p)
        self.assertEqual(P.accept_verdict(p, verdict), verdict)
        self.assertEqual(P.transform(p, True)["final"], "PASS")
        for name, mut in self.mutations().items():
            with self.subTest(mutation=name):
                m = copy.deepcopy(p)
                mut(m["answer_view"])
                if name == "order":  # citations follow the evidence, so only the digests can catch it
                    m["answer_view"]["citations"] = [e["chunk_id"] for e in m["answer_view"]["evidence"]]
                for call in (lambda: P.accept_verdict(m, verdict), lambda: P.transform(m, True), lambda: P.check(m)):
                    with self.assertRaises(SystemExit):
                        call()


class Boundary(unittest.TestCase):
    """Codex review B 2: the frozen configuration is enforced at build(), not only by guard()."""

    def test_stale_freeze_refuses_backend(self):
        with mock.patch.object(llm1, "freeze_part1_status", lambda *a, **k: "stale"), self.assertRaisesRegex(SystemExit, "3a"):
            P.ReplayBackend()

    def test_unvalidated_backend_refused(self):
        class NotSynthetic(Fake):
            synthetic = False
        for be in (NotSynthetic(hits()), P.ReplayBackend.__new__(P.ReplayBackend)):
            with self.subTest(backend=type(be).__name__), self.assertRaisesRegex(SystemExit, "not validated"):
                P.build("q", be)

    def test_thresholds_must_be_frozen(self):
        q = dev_q("ho6-064")["question"]
        be = copy.copy(replay())
        self.assertEqual(P.build(q, be)["answer_view"]["decision"]["final"], "CLARIFY")
        be.thresholds = {"t_lex": 1.0}
        with self.assertRaisesRegex(SystemExit, "thresholds"):
            P.build(q, be)

    def test_manifest_records_synthetic(self):
        class F(Fake):
            def config(self):
                return {"name": "fake"}
        self.assertTrue(P.manifest(F(hits()), False)["backend"]["synthetic"])
        self.assertNotIn("synthetic", P.manifest(replay(), False)["backend"])


class ParityStop(unittest.TestCase):
    def test_parity_failure_writes_nothing(self):
        """Codex review B 3: an injected parity difference stops replay_dev before the writer; ids / fields printed only."""
        bad = {"differences": 1, "diff": [{"set": "dev", "field": "pass_clarified_ids", "ids": ["ho1-007"]}]}
        dumped = []
        with tempfile.TemporaryDirectory() as d, mock.patch.object(P, "parity", lambda rows, cfg: bad), \
                mock.patch.object(r, "_dump", lambda *a: dumped.append(a)), contextlib.redirect_stdout(io.StringIO()) as so:
            out = Path(d) / "p.json"
            with self.assertRaisesRegex(SystemExit, "parity"):
                P.replay_dev(out=out)
            self.assertFalse(out.exists())
        self.assertEqual(dumped, [])
        printed = json.loads(so.getvalue().strip())
        self.assertEqual(printed, {"parity_differences": 1, "diff": bad["diff"]})


class TraceOnly(unittest.TestCase):
    def test_trace_fields_leave_ans_input(self):
        a = P.build("PJI57 額定電流", Fake(hits(), top=(9.0, 0.5, 0.4)))
        h = [(s * 3 - 1, c | {"base_rank": 40 - i, "rrf_score": 0.9, "ce_score": -7.0}) for i, (s, c) in enumerate(hits())]
        b = P.build("PJI57 額定電流", Fake(h, top=(3.0, 0.1, 0.2), ranks={c["chunk_id"]: {"bm25": 1} for _, c in h}))
        self.assertNotEqual(a["trace"]["gate_features"], b["trace"]["gate_features"])
        self.assertNotEqual(a["trace"]["candidates"], b["trace"]["candidates"])
        self.assertEqual(a["trace"]["ans_input_sha256"], b["trace"]["ans_input_sha256"])
        self.assertEqual(a["trace"]["binding_sha256"], b["trace"]["binding_sha256"])
        self.assertEqual(a["answer_view"], b["answer_view"])
        c = copy.deepcopy(a)
        c["trace"]["candidates"][0]["ce_score"] = 123.0
        c["trace"]["normalized"]["query_tokens"].append("x")
        self.assertEqual(P._sha(P.ans_input(c["answer_view"])), a["trace"]["ans_input_sha256"])


class Guards(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_guard_ok(self):
        self.assertIn("gate_fit", P.guard())

    def test_3a_freeze_part1(self):
        fz = json.loads(llm1.FREEZE.read_text("utf-8"))
        fz["part1"]["path"] = "other"
        (self.tmp / "f.json").write_text(json.dumps(fz), "utf-8")
        with self.assertRaisesRegex(SystemExit, r"3a"):
            P.guard(freeze=self.tmp / "f.json")

    def test_3b_llm1_json(self):
        res = json.loads(llm1.RESULT.read_text("utf-8"))
        for mut in ("fit", "top"):
            x = copy.deepcopy(res)
            if mut == "fit":
                x["configs"][P.MODEL]["gate_fit"]["thresholds"] = {"t_lex": 1.0}
            else:
                x["pick"] = "qwen3-14b"
            (self.tmp / "l.json").write_text(json.dumps(x), "utf-8")
            with self.subTest(mut=mut), self.assertRaisesRegex(SystemExit, r"3b"):
                P.guard(result=self.tmp / "l.json")

    def test_3c_outputs(self):
        root = self.tmp / "out"
        shutil.copytree(llm1.OUTPUTS, root)
        P.guard(outputs=root)  # an unchanged copy passes
        f = root / P.MODEL / f"r{llm1.REV}" / "ans.jsonl"
        f.write_text(f.read_text("utf-8") + "\n", "utf-8")
        with self.assertRaisesRegex(SystemExit, r"3c"):
            P.guard(outputs=root)

    def test_3d_corpus(self):
        ch = [dict(c) for c in P._chunks()]
        ch[0]["text"] += " x"
        with self.assertRaisesRegex(SystemExit, r"3d"):
            P.guard(chunks=ch)


HOOK = r"""
import sys
seen = []
def hook(ev, args):
    if ev in ("open", "os.listdir", "os.scandir") and args and isinstance(args[0], (str, bytes)):
        seen.append(args[0] if isinstance(args[0], str) else args[0].decode("utf-8", "replace"))
sys.addaudithook(hook)
sys.path.insert(0, sys.argv[1])
import package
package.replay_dev(out=__import__("pathlib").Path(sys.argv[2]))
import json
print(json.dumps(seen))
"""


class Sealed(unittest.TestCase):
    def test_replay_dev_opens_no_sealed_path(self):
        """Item 11 / 15: an audit hook on open (installed before `import package`) during --replay-dev, in a subprocess;
        the output goes to a temporary file. Also: a second run in this process gives the same bytes (item 12)."""
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "p.json"
            res = subprocess.run([sys.executable, "-c", HOOK, str(P.ROOT), str(out)], cwd=P.ROOT, capture_output=True, text=True, timeout=600)
            self.assertEqual(res.returncode, 0, res.stderr[-2000:])
            seen = json.loads(res.stdout.strip().splitlines()[-1])
            self.assertTrue(any(p.endswith("chunks.jsonl") for p in seen) and any("LLM1_dev_outputs" in p for p in seen))
            bad = sorted({p for p in seen if any(s in p for s in P.SEALED)})
            self.assertEqual(bad, [], "sealed paths opened during --replay-dev")
            self.assertEqual(out.read_text("utf-8"), r._text(P.replay_dev(out=None)))


# fixed small subset: id -> (base decision, Gate-2 final), from LLM1.json lists and the frozen Gate-2 counts
SUBSET = {"ho6-020": ("CLARIFY", "ABSTAIN"), "ho6-064": ("CLARIFY", "ABSTAIN"), "ho6-110": ("CLARIFY", "ABSTAIN"),
          "ho6-135": ("CLARIFY", "ABSTAIN"), "ho1-007": ("CLARIFY", "CLARIFY"), "en-010": ("CLARIFY", "CLARIFY"),
          "ho6-047": ("CLARIFY", "CLARIFY"), "bv2-075": ("ABSTAIN", "ABSTAIN"), "en-047": ("ABSTAIN", "ABSTAIN"),
          "bv0-048": ("ABSTAIN", "ABSTAIN"), "bv0-045": ("PASS", "PASS")}


def recorded_collect(be: P.ReplayBackend, sets: dict) -> tuple[dict, dict]:
    """13(b) adapter: the hits llm1.collect passes to f2_row (via a wrapper on this Routed instance's top6) and its
    llm1._decision per id. Frozen code is not modified."""
    path, seen = be.path, {}
    orig = path.top6

    def rec(q, products):
        hs = orig(q, products)
        seen[q] = [c for _, c in hs[:r.GATE_N]]
        return hs
    path.top6 = rec
    try:
        rows = llm1.collect(path, sets, be.routes, be.answers)
    finally:
        del path.top6
    qs = {q["id"]: q["question"] for s in sets.values() for q in s}
    return ({x["id"]: seen[qs[x["id"]]] for rs in rows.values() for x in rs},
            {x["id"]: llm1._decision(x, be.thresholds) for rs in rows.values() for x in rs})


class Parity(unittest.TestCase):
    def test_small_subset(self):
        sets = {"sub": [dev_q(i) for i in sorted(SUBSET)]}
        hs, dec = recorded_collect(replay(), sets)
        for q in sets["sub"]:
            with self.subTest(id=q["id"]):
                p = P.build(q["question"], replay())
                self.assertEqual(p["trace"]["decision"]["base"]["decision"], SUBSET[q["id"]][0])
                self.assertEqual(dec[q["id"]], SUBSET[q["id"]][0])
                self.assertEqual(P.transform(p, True)["final"], SUBSET[q["id"]][1])
                self.assertEqual(p["answer_view"]["citations"], [c["chunk_id"] for c in hs[q["id"]]])

    def test_self_consistency_all_dev(self):
        """13(b), labelled self-consistency: evidence ids in order and base decisions equal what llm1.collect gives, on all
        547; the ANS input from answer_view equals ans_messages on the raw top 6 (what ans_requests sent); build(gate2=True)
        equals transform() of the gate2-off package."""
        sets = llm1.dev_sets()
        be = replay()
        hs, dec = recorded_collect(be, sets)
        diff = {"evidence": [], "base": [], "ans_input": [], "gate2": []}
        n = 0
        for qs in sets.values():
            for q in qs:
                n += 1
                p = P.build(q["question"], be)
                if p["answer_view"]["citations"] != [c["chunk_id"] for c in hs[q["id"]]]:
                    diff["evidence"].append(q["id"])
                if p["trace"]["decision"]["base"]["decision"] != dec[q["id"]]:
                    diff["base"].append(q["id"])
                if p["trace"]["ans_input_sha256"] != P._sha(llm1.ans_messages(q["question"], hs[q["id"]])):
                    diff["ans_input"].append(q["id"])
                if P.build(q["question"], be, gate2=True)["answer_view"]["decision"]["final"] != P.transform(p, True)["final"]:
                    diff["gate2"].append(q["id"])
        self.assertEqual(n, 547)
        self.assertEqual(diff, {k: [] for k in diff})


if __name__ == "__main__":
    unittest.main()
