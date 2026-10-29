"""Package-1 (MILESTONES): one builder from a question to an Evidence Package, the only interface between retrieval and
generation; local replay on the frozen LLM-1 configuration (T48, gemma4-26b-moe r2, Gate C, LLM1.json thresholds).

Changes no retrieval result, threshold, prompt, stored output or frozen decision; edits no file in llm1.CODE (item 1).
Gate-2 is a post-decision transform, off by default, DEV CANDIDATE (item 7).
  python3 package.py --replay-dev   -> eval/results/Package1_dev.json (byte-identical on re-run; question text omitted)
  python3 package.py --show <dev id>
"""
from __future__ import annotations

import argparse
import collections
import functools
import hashlib
import json
import sys
from pathlib import Path

import gpu
import llm1
import retrieve as r

ROOT = r.ROOT
SCHEMA_VERSION = 1  # item 9; Lookup-1 bumps it
MODEL = "gemma4-26b-moe"  # item 2: LLM-ID routes and LLM-ANS of the frozen pick, revision llm1.REV
OUT = ROOT / "eval" / "results" / "Package1_dev.json"
GATE2 = "gate2"  # item 7: transform id
CLARIFY_LLM_NO, HINT_NAME_PRODUCT = "CLARIFY_LLM_NO", "name_product"
ANS_POLICY = "ANS required when pre_ans is PASS (and, with gate2, CLARIFY); no hits: ABSTAIN, ANS not used"  # item 6
WARNINGS = ("NO_PRODUCT_MULTI_PRODUCT", "PRODUCT_EXCLUDED", "ROUTE_ABANDONED", "ANS_PARSE_FAILED", "ERRATA_UNCHECKED")  # item 10, in this order
EVIDENCE_KEYS = ("rank", "chunk_id", "doc_id", "title", "section_title", "section_path", "product_id", "version", "pages",
                 "page_granularity", "text")  # item 9: the only fields of a chunk the generator sees
ANSWER_VIEW_KEYS = ("question", "products", "decision", "evidence", "citations", "warnings")
BINDING_KEYS = ("chunk_id", "source_sha256", "version", "pages", "page_granularity", "text")  # item 8
PROVENANCE_KEYS = ("source_path", "source_sha256", "section_key", "block_ids")
SEALED = ("holdout_v3.jsonl", "holdout_v4.jsonl", "holdout_v6.jsonl", "gpu-sealed", "dexmart-rag-sealed")  # item 11


def _sha(obj) -> str:
    """sha256 of canonical JSON (sorted keys, no whitespace, UTF-8)."""
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


@functools.cache
def _chunks() -> tuple:
    return tuple(r.load_chunks())


# --- refusal guards (item 3) ------------------------------------------------------------------------------------------
def guard(freeze: Path | None = None, result: Path | None = None, outputs: Path | None = None, chunks=None) -> dict:
    """Item 3 (a)-(d): refuse unless freeze part 1 holds, LLM1.json and its gemma Gate fit are the ones frozen in part 2,
    the stored outputs are the frozen ones, and the fit's corpus is the corpus in use. Returns the gemma config."""
    freeze, result = freeze or llm1.FREEZE, result or llm1.RESULT
    if llm1.freeze_part1_status(freeze) != "ok":
        raise SystemExit("Package-1 refuses: LLM1_freeze.json part 1 does not hold what is in use (3a)")
    p2 = json.loads(freeze.read_text("utf-8"))["part2"]
    res = json.loads(result.read_text("utf-8"))
    cfg = res["configs"][MODEL]
    if gpu._hash(cfg["gate_fit"]) != p2["gate_fit_sha256"][MODEL] or gpu._hash(res) != p2["llm1_sha256"]:
        raise SystemExit("Package-1 refuses: LLM1.json is not the one frozen in part 2 (3b)")
    if llm1.output_sha(outputs) != p2["dev_outputs_sha256"]:
        raise SystemExit("Package-1 refuses: the stored LLM outputs are not the frozen ones (3c)")
    if cfg["gate_fit"]["corpus"] != r.corpus_hash(list(_chunks() if chunks is None else chunks)):
        raise SystemExit("Package-1 refuses: the Gate fit is for another corpus (3d)")
    return cfg


# --- decision policy (items 5-7) --------------------------------------------------------------------------------------
def ans_required(f: dict, pre: str, gate2: bool) -> bool:
    """Item 6: ANS is required when pre_ans is PASS, with gate2 also when CLARIFY; never with no hits."""
    return bool(f["n_hits"]) and (pre == "PASS" or (gate2 and pre == "CLARIFY"))


def apply_gate2(base: tuple[str, list[str]], ans: dict | None) -> tuple[tuple[str, list[str]], str | None, list[str]]:
    """Item 7: base CLARIFY with raw verdict `no` -> ABSTAIN (CLARIFY_LLM_NO, hint name_product); nothing else changes.
    A parse failure is recorded as `answers` and never fires. Returns (final, hint, transforms)."""
    if base[0] == "CLARIFY" and ans and ans["verdict"] == "no" and not ans["parse_failed"]:
        return ("ABSTAIN", [CLARIFY_LLM_NO]), HINT_NAME_PRODUCT, [GATE2]
    return base, None, []


def policy(f: dict, t: dict, ans: dict | None, gate2: bool) -> dict:
    """Items 5-7, pure: pre_ans = decide without ans_no; base = the frozen LLM-1 decision (ans_no = verdict "no" where ANS
    applies, i.e. pre_ans PASS); final = base after gate2 when on. `ans` is the stored / model record or None."""
    pre = r.decide(r.F2_CAND, {k: v for k, v in f.items() if k != "ans_no"}, t)
    need = ans_required(f, pre[0], gate2)
    if need and ans is None:
        raise SystemExit("LLM-ANS output missing for a question that needs it")
    applied = need and ans is not None
    base = r.decide(r.F2_CAND, f | {"ans_no": ans["verdict"] == "no"}, t) if applied and pre[0] == "PASS" else pre
    final, hint, tr = apply_gate2(base, ans) if gate2 and applied else (base, None, [])
    return {"pre_ans": {"decision": pre[0], "reasons": pre[1]}, "base": {"decision": base[0], "reasons": base[1]},
            "final": {"decision": final[0], "reasons": final[1]}, "transforms": tr, "hint": hint, "required": need, "applied": applied}


# --- evidence view and binding (item 8) -------------------------------------------------------------------------------
def projection(evidence: list[dict]) -> list[dict]:
    """Item 8: the ANS input passages, in order: title, section title, text (no score, no rank)."""
    return [{"title": c["title"], "section_title": c["section_title"], "text": c["text"]} for c in evidence]


def ans_input(answer_view: dict) -> list[dict]:
    """Item 8: the LLM-ANS messages, built only from answer_view (question + evidence projection)."""
    return llm1.ans_messages(answer_view["question"], projection(answer_view["evidence"]))


def binding(question: str, products: list[str], evidence: list[dict]) -> str:
    """Item 8: binding_sha256 over the question, the final route products and the ordered evidence."""
    return _sha({"question": question, "products": list(products), "evidence": [{k: e[k] for k in BINDING_KEYS} for e in evidence]})


def verify(package: dict) -> dict:
    """Item 8 (Codex review B 1): recompute binding_sha256 from the package's current question, products, ordered evidence
    (source_sha256 from provenance) and ans_input_sha256 from answer_view via llm1.ans_messages; any mismatch with the
    stored digests refuses (an accidental-mutation safeguard, not a signature)."""
    v, tr, prov = package["answer_view"], package["trace"], package.get("provenance") or {}
    if "question" not in v:  # Package1_dev.json stores packages without the question (item 12)
        raise SystemExit("a stored package has no question: put the question back before verifying or reusing its verdict")
    ev = v["evidence"]
    ids = [e["chunk_id"] for e in ev]
    if v["citations"] != ids or sorted(prov) != sorted(ids):
        raise SystemExit("Evidence Package refused: citations / provenance do not match the evidence")
    if binding(v["question"], v["products"], [e | {"source_sha256": prov[e["chunk_id"]]["source_sha256"]} for e in ev]) != tr["binding_sha256"]:
        raise SystemExit("Evidence Package refused: binding_sha256 does not match its current contents")
    if _sha(ans_input(v)) != tr["ans_input_sha256"]:
        raise SystemExit("Evidence Package refused: ans_input_sha256 does not match its current evidence")
    return package


def accept_verdict(package: dict, verdict: dict) -> dict:
    """Item 8: a verdict is reused only for exactly the evidence it was given: the package's digests must match its current
    contents (verify) and the verdict's binding_sha256 must equal the package's."""
    verify(package)
    if verdict.get("binding_sha256") != package["trace"]["binding_sha256"]:
        raise SystemExit("verdict bound to other evidence (binding_sha256 differs): not reused")
    return verdict


def check(package: dict) -> dict:
    """Item 9: consumers reject an unknown schema_version, and a package whose digests no longer match its contents."""
    if package.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"unknown Evidence Package schema_version {package.get('schema_version')!r}")
    return verify(package)


def warnings(f: dict, route: dict, ans: dict | None) -> list[str]:
    """Item 10, deterministic order."""
    on = {"NO_PRODUCT_MULTI_PRODUCT": r._multi(f), "PRODUCT_EXCLUDED": bool(route.get("excluded")),
          "ROUTE_ABANDONED": route["kind"] == "abandoned", "ANS_PARSE_FAILED": bool(ans and ans["parse_failed"]),
          "ERRATA_UNCHECKED": True}  # D4: errata are never checked here
    return [w for w in WARNINGS if on[w]]


# --- builder (item 4) -------------------------------------------------------------------------------------------------
@functools.cache
def frozen_thresholds() -> dict:
    """Item 2: LLM1.json configs[gemma].gate_fit.thresholds (guard() checks the file against freeze part 2)."""
    return json.loads(llm1.RESULT.read_text("utf-8"))["configs"][MODEL]["gate_fit"]["thresholds"]


def build(question: str, backend, *, gate2: bool = False) -> dict:
    """Item 4: question -> Evidence Package (schema_version 1).

    Backend contract (item 4 plus what build() also reads):
      route(question) -> the llm1.route dict; top6(question, products) -> (hits, last_route, last_top);
      lane_ranks() -> {chunk_id: {lane: rank}} of the last search; ans(question, evidence_projection) ->
      {verdict, parse_failed, source: stored | model} or None;
      thresholds: the Gate thresholds used (must equal the frozen fit); ans_free: True when a verdict costs nothing (replay
      records it even when not required); normalized(question) -> {query_tokens, appended} for the trace; config() -> the
      manifest's backend block; validated: guard() (3a-3d) passed at construction; synthetic: a test / fake backend
      (exempt from validated and the threshold check; the manifest records it; replay_dev never uses one).
      A live backend (Generation-1, not implemented here) must record the sha256 of the ANS messages it actually submits
      and compare it with the package's ans_input_sha256."""
    if not getattr(backend, "synthetic", False):  # Codex review B 2: the frozen configuration at the public boundary
        if not getattr(backend, "validated", False):
            raise SystemExit("Package-1 refuses: backend not validated against the LLM-1 freeze (guard 3a-3d)")
        if backend.thresholds != frozen_thresholds():
            raise SystemExit("Package-1 refuses: backend thresholds differ from the frozen LLM1.json gemma gate_fit")
    t = backend.thresholds
    route = backend.route(question)
    hits, last_route, last_top = backend.top6(question, route["products"])
    hits = hits[:r.GATE_N]
    ranks = backend.lane_ranks()  # per-search state: read right after top6
    f = r.gate_features(question, hits, last_route, last_top, None, r.F2_SWITCHES)
    evidence = [{"rank": n, **{k: c.get(k) for k in EVIDENCE_KEYS[1:]}} for n, (_, c) in enumerate(hits, 1)]
    view = {"question": question, "products": list(route["products"]), "evidence": evidence,
            "citations": [e["chunk_id"] for e in evidence]}
    msgs = ans_input(view)
    pre = r.decide(r.F2_CAND, f, t)[0]
    need = ans_required(f, pre, gate2)
    ans = backend.ans(question, projection(evidence)) if hits and (need or backend.ans_free) else None
    d = policy(f, t, ans, gate2)
    keep = last_route["products"]
    chunks = _chunks()
    view["decision"] = {"final": d["final"]["decision"], "reasons": d["final"]["reasons"], "hint": d["hint"]}
    view["warnings"] = warnings(f, route, ans)
    bind = binding(question, view["products"], [{k: c.get(k) for k in BINDING_KEYS} for _, c in hits])
    trace = {"normalized": backend.normalized(question),
             "route": {k: route.get(k) for k in ("rule", "called", "kind", "why", "products")}
             | {"excluded": route.get("excluded", []), "not_products": (route.get("llm") or {}).get("not_products", [])},
             "filtered": last_route,
             "filters": {"before_filter": len(chunks),  # as retrieve.retrieve(): chunks the product filter keeps
                         "after_filter": sum(1 for c in chunks if not (keep and c.get("product_id") and c["product_id"] not in keep))},
             "candidates": [{"chunk_id": c["chunk_id"], "lanes": ranks.get(c["chunk_id"], {}), "base_rank": c.get("base_rank"),
                             "rrf_score": c.get("rrf_score"), "ce_score": c.get("ce_score")} for _, c in hits],
             "gate_features": f,
             "decision": {k: d[k] for k in ("pre_ans", "base", "final", "transforms")},
             "ans": {"available": ans is not None, "applied": d["applied"], "required": d["required"],
                     "model_executed": bool(ans and ans["source"] == "model"),
                     "verdict": ans["verdict"] if ans else None, "parse_failed": ans["parse_failed"] if ans else None,
                     "source": ans["source"] if ans else None},
             "binding_sha256": bind, "ans_input_sha256": _sha(msgs)}
    return {"schema_version": SCHEMA_VERSION, "answer_view": view, "trace": trace,
            "provenance": {c["chunk_id"]: {k: c.get(k) for k in PROVENANCE_KEYS} for _, c in hits}}


def transform(package: dict, gate2: bool) -> dict:
    """Item 7: off / on from the same package: final from the stored base decision and raw verdict (no rebuild)."""
    verify(package)
    tr, a = package["trace"], package["trace"]["ans"]
    base = (tr["decision"]["base"]["decision"], tr["decision"]["base"]["reasons"])
    rec = {"verdict": a["verdict"], "parse_failed": a["parse_failed"]} if a["available"] else None
    if gate2 and tr["gate_features"]["n_hits"] and base[0] == "CLARIFY" and rec is None:
        raise SystemExit("gate2 needs the LLM-ANS verdict of a CLARIFY package; this package has none (build with gate2=True)")
    final, hint, ids = apply_gate2(base, rec) if gate2 and tr["gate_features"]["n_hits"] else (base, None, [])
    return {"final": final[0], "reasons": final[1], "hint": hint, "transforms": ids}


# --- replay backend (item 4) ------------------------------------------------------------------------------------------
class ReplayBackend:
    """Item 4: stored scores (llm1.Routed(T48, gpu.load_gpu_scores)), stored gemma r2 LLM-ID / LLM-ANS outputs. Answers
    only the dev questions it was given (stored outputs are keyed by id). The live backend is an interface only."""
    name, ans_free, synthetic = "replay", True, False  # ans_free: a stored verdict costs nothing, so it is recorded even when not required

    def __init__(self, sets: dict | None = None):
        cfg = guard()  # 3a-3d once per run (Codex review B 2)
        self.validated = True
        sets = sets or llm1.dev_sets()
        self.thresholds, self.fit = cfg["gate_fit"]["thresholds"], cfg["gate_fit"]
        self.path = llm1.Routed(llm1.T48, gpu.load_gpu_scores)
        self.lanes = gpu.parse_config(llm1.T48)[0]
        self.ids = {q["question"]: q["id"] for qs in sets.values() for q in qs}
        if len(self.ids) != sum(map(len, sets.values())):
            raise SystemExit("two dev questions share one text: the replay backend cannot key outputs by question")
        self.routes = llm1.routes_of(MODEL, sets)
        self.answers = llm1._ans_parsed(MODEL, "ans")[0]

    def config(self) -> dict:
        return {"name": self.name, "path": self.fit["path"], "config": self.fit["config"], "model": MODEL, "revision": llm1.REV}

    def _id(self, question: str) -> str:
        if question not in self.ids:  # the message never carries the question (it may be a sealed one)
            raise SystemExit("the replay backend answers dev questions only")
        return self.ids[question]

    def route(self, question: str) -> dict:
        return self.routes[self._id(question)]

    def top6(self, question: str, products) -> tuple[list, dict, list]:
        hits = self.path.top6(question, products)
        return hits, self.path.ix.last_route, self.path.fused.last_top

    def lane_ranks(self) -> dict[str, dict[str, int]]:
        return {cid: {self.lanes[i]: k for i, k in sorted(v.items())} for cid, v in self.path.fused.last_ranks.items()}

    def ans(self, question: str, evidence_projection: list[dict]) -> dict | None:
        """Stored verdict (reconstructed binding, item 8: the stored key holds no input digest)."""
        a = self.answers.get(self._id(question))
        return None if a is None else a | {"source": "stored"}

    def normalized(self, question: str) -> dict:
        """Trace: the BM25 lane's query terms (tokens + appended notation terms) and the appended terms by family."""
        bm = self.path.fused.lanes[0]
        return {"query_tokens": bm.terms(question), "appended": bm.appended(question)}


# --- replay over dev (items 12-14) ------------------------------------------------------------------------------------
def blob_sha(p: Path) -> str:
    """git blob sha of a file (what `git hash-object` prints)."""
    b = p.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def manifest(backend, gate2: bool) -> dict:
    fz = json.loads(llm1.FREEZE.read_text("utf-8"))
    p2 = fz["part2"]
    return {"parent_freeze": {"part1_commit": fz["part1"]["commit"], "gate_fit_sha256": p2["gate_fit_sha256"][MODEL],
                              "llm1_sha256": p2["llm1_sha256"], "dev_outputs_sha256": p2["dev_outputs_sha256"]},
            "package_py_blob": blob_sha(Path(__file__)), "schema_version": SCHEMA_VERSION,
            "backend": backend.config() | ({"synthetic": True} if getattr(backend, "synthetic", False) else {}),
            "ans_policy": ANS_POLICY, "gate2": gate2, "corpus": r.corpus_hash(list(_chunks())),
            "llm1_prompt_sha256": llm1.prompt_sha(), "llm1_code_sha256": llm1.code_sha()}


def _row(q: dict, s: str, p: dict) -> dict:
    return {"id": q["id"], "set": s, "group": q["expected_gate"], "category": q["category"],
            "lang": r._note(q, "lang") or ("en" if s == "dev_en" else "zh"), "base": p["trace"]["decision"]["base"]["decision"],
            "on": transform(p, True)["final"], "verdict": p["trace"]["ans"]["verdict"]}


def _conf(rows: list[dict], key: str) -> dict:
    return {g: {d: sum(x["group"] == g and x[key] == d for x in rows) for d in r.GATE_GROUPS} for g in r.GATE_GROUPS}


def parity(rows: list[dict], cfg: dict) -> dict:
    """Item 13 (a): independent anchors in LLM1.json (stored data package.py did not produce), gate2 off."""
    out, diff = {"label": "13(a) independent anchors (LLM1.json); 13(b) self-consistency is test_package.py", "sets": {}}, []
    for s in ("dev", "dev_en", "dev_v5"):
        rs = [x for x in rows if x["set"] == s]
        fr = [x for x in rs if x["category"] not in r.GATE_EXCLUDED]
        tg = cfg["targets"][s]
        conf, ids = _conf(fr, "base"), sorted(x["id"] for x in fr if x["group"] == "PASS" and x["base"] == "CLARIFY")
        want_c, want_i = tg["reported"]["gate_confusion"], tg["c_answered"]["pass_clarified_ids"][s]
        out["sets"][s] = {"n": len(rs), "confusion": conf, "confusion_equal": conf == want_c, "pass_clarified_ids": ids,
                          "pass_clarified_ids_equal": ids == want_i}
        diff += [{"set": s, "field": "confusion"}] * (conf != want_c)
        diff += [{"set": s, "field": "pass_clarified_ids", "ids": sorted(set(ids) ^ set(want_i))}] * (ids != want_i)
    d = cfg["d_abstain"]
    pool = [x for x in rows if x["set"] in ("dev", "dev_v5")]  # llm1.score_config: abstain_recall(dev + dev_v5)
    ab = [x for x in pool if x["group"] == "ABSTAIN" and x["category"] not in r.GATE_EXCLUDED]
    ex = [x for x in rows if x["category"] in r.GATE_EXCLUDED]
    by = {lang: {"n": sum(x["lang"] == lang for x in ab), "k": sum(x["lang"] == lang and x["base"] == "ABSTAIN" for x in ab)}
          for lang in sorted({x["lang"] for x in ab})}
    got = {"k": sum(x["base"] == "ABSTAIN" for x in ab), "n": len(ab), "outcomes": dict(sorted(collections.Counter(x["base"] for x in ab).items())),
           "by_language_n": {k: v["n"] for k, v in by.items()},
           "by_language_rate": {k: round(v["k"] / v["n"], 4) for k, v in by.items()},
           "excluded": {"n": sum(x["set"] != "dev_en" for x in ex),
                        "outcomes": dict(sorted(collections.Counter(x["base"] for x in ex if x["set"] != "dev_en").items()))}}
    want = {"k": d["k"], "n": d["n"], "outcomes": d["outcomes"], "by_language_n": {k: v["n"] for k, v in d["by_language"].items()},
            "by_language_rate": {k: v["rate"] for k, v in d["by_language"].items()}, "excluded": d["excluded"]}
    out["d_abstain"] = {"got": got, "equal": got == want,
                        "note": "LLM1.json d_abstain holds counts and per-language rates, no per-id lists: compared as counts"}
    out["escalate_known_errata"] = {
        "n": len(ex), "aggregate_equal": got["excluded"] == d["excluded"],
        "per_id": {x["id"]: {"category": x["category"], "base": x["base"], "on": x["on"]} for x in sorted(ex, key=lambda x: x["id"])},
        "note": "LLM1.json holds no per-id decisions for these: aggregate compared (d_abstain.excluded), per-id reported, no frozen per-id anchor"}
    diff += [{"set": "dev+dev_v5", "field": f"d_abstain.{k}"} for k in sorted(want) if got[k] != want[k]]
    diff += [{"set": "dev", "field": "escalate_known_errata.aggregate"}] * (got["excluded"] != d["excluded"])
    out["differences"] = len(diff)
    if diff:  # only on a failure (a zero-difference block stays as before)
        out["diff"] = diff
    return out


def gate2_block(rows: list[dict]) -> dict:
    """Item 14: Gate-2 off / on from the same packages (dev; counts already seen; not adoption evidence)."""
    fr = [x for x in rows if x["category"] not in r.GATE_EXCLUDED]
    ex = [x for x in rows if x["category"] in r.GATE_EXCLUDED]
    ab = [x for x in fr if x["set"] in ("dev", "dev_v5") and x["group"] == "ABSTAIN"]
    moved = sorted((x for x in rows if x["base"] != x["on"]), key=lambda x: x["id"])
    trans = [{"id": x["id"], "set": x["set"], "lang": x["lang"], "group": x["group"], "category": x["category"], "off": x["base"], "on": x["on"],
              **({"tag": "classification error (COLLABORATION decision 5)"} if x["group"] == "CLARIFY" else {})} for x in moved]
    pa = lambda k: sorted(x["id"] for x in fr if x["group"] == "PASS" and x[k] == "ABSTAIN")  # noqa: E731
    return {"status": "DEV CANDIDATE, off by default; reproduces counts already seen; not adoption evidence; 未經人工核對",
            "rule_note": "dev trade-off +3 gained / -1 lost would not meet the blind-set rule gain >= loss + 3 (PIPELINE 八 14)",
            "confusion": {s: {"off": _conf([x for x in fr if x["set"] == s], "base"), "on": _conf([x for x in fr if x["set"] == s], "on")}
                          for s in ("dev", "dev_en", "dev_v5")},
            "escalate_known_errata": {"off": dict(sorted(collections.Counter(x["base"] for x in ex).items())),
                                      "on": dict(sorted(collections.Counter(x["on"] for x in ex).items()))},
            "abstain_labelled": {"n": len(ab), "off": sum(x["base"] == "ABSTAIN" for x in ab), "on": sum(x["on"] == "ABSTAIN" for x in ab)},
            "clarify_to_abstain": [x["id"] for x in moved if x["group"] == "CLARIFY" and x["on"] == "ABSTAIN"],
            "pass_to_abstain": {"off": pa("base"), "on": pa("on"), "additional": sorted(set(pa("on")) - set(pa("base")))},
            "transitions": trans,
            "transitions_by_language": {lang: dict(sorted(collections.Counter(f"{x['group']}:{x['off']}->{x['on']}" for x in trans if x["lang"] == lang).items()))
                                        for lang in sorted({x["lang"] for x in rows})}}


def replay_dev(out: Path | None = OUT, sets: dict | None = None) -> dict:
    """Item 12: every dev question (gate2 off) -> packages keyed by id (question text omitted), manifest, parity, Gate-2."""
    sets = sets or llm1.dev_sets()
    be = ReplayBackend(sets)  # runs guard() 3a-3d
    if be.synthetic or not be.validated:
        raise SystemExit("replay_dev uses only the validated replay backend")
    cfg = json.loads(llm1.RESULT.read_text("utf-8"))["configs"][MODEL]
    pk, rows = {}, []
    for s, qs in sets.items():
        for q in qs:
            p = build(q["question"], be)
            rows.append(_row(q, s, p))
            pk[q["id"]] = p | {"answer_view": {k: v for k, v in p["answer_view"].items() if k != "question"}}
    res = {"stage": "Package-1", "label": "local replay, dev only; 重建的綁定 (item 8: binding to the historical inference is "
                                          "reconstructed, not proven)", "n": {s: len(qs) for s, qs in sets.items()},
           "manifest": manifest(be, False), "parity": parity(rows, cfg), "gate2": gate2_block(rows), "packages": pk}
    if res["parity"]["differences"]:  # item 13: any difference is a stop; nothing is written (ids and fields only)
        print(json.dumps({"parity_differences": res["parity"]["differences"], "diff": res["parity"].get("diff", [])}, ensure_ascii=False))
        raise SystemExit("Package-1 stop: parity with the frozen LLM-1 result differs; Package1_dev.json not written")
    if out is not None:
        r._dump(out, res)
    return res


def show(qid: str) -> dict:
    """Item 12: one dev package (dev ids only)."""
    sets = llm1.dev_sets()
    q = next((q for qs in sets.values() for q in qs if q["id"] == qid), None)
    if q is None:
        raise SystemExit(f"{qid}: not a dev id")
    return build(q["question"], ReplayBackend(sets))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--replay-dev", action="store_true", help="dev replay -> eval/results/Package1_dev.json")
    ap.add_argument("--show", metavar="DEV_ID", help="print one dev package")
    a = ap.parse_args()
    if a.replay_dev:
        res = replay_dev()
        g = res["gate2"]
        print(json.dumps({"n": res["n"], "parity_differences": res["parity"]["differences"], "abstain_labelled": g["abstain_labelled"],
                          "clarify_to_abstain": g["clarify_to_abstain"], "pass_to_abstain_additional": g["pass_to_abstain"]["additional"]}))
    elif a.show:
        print(json.dumps(show(a.show), ensure_ascii=False, indent=1, sort_keys=True))
    else:
        ap.error("pick one flag")
    return 0


if __name__ == "__main__":
    sys.modules["package"] = sys.modules["__main__"]
    sys.exit(main())
