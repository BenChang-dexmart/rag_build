"""LLM-1 local side with fake LLM outputs (no model): routing, parse fallbacks, coverage, Gate folds with LLM-ANS,
guards, merge, determinism. holdout_v5 / holdout_v6 / sealed stores are never opened: every path is a tmp fixture."""
import json
import random

import pytest

import gpu
import llm1
import retrieve as r
from retrieve import benchmark


def out(status="named", products=(), notp=(), excluded=()):
    return llm1.parse_id(json.dumps({"status": status, "products": list(products), "not_products": list(notp),
                                     "excluded": list(excluded)}))


# ---------------------------------------------------------------- routing (item 2)
def test_coverage_check():
    assert llm1.needs_llm("PJI78 跟 57 有什麼不同") and llm1._an().route("PJI78 跟 57 有什麼不同") == ["pji78"]
    assert llm1.needs_llm("PJI78 的 Node ID 設成 57")
    assert not llm1.needs_llm("57 那顆的額定電流") and not llm1.needs_llm("PJI57 的額定電流")  # rule route covers every number
    assert llm1.needs_llm("額定電流是多少")  # no rule route: called even without a number
    assert llm1.standalone("0x57 和 ISO-78") == [] and llm1.standalone("57 mm") == ["57"] and llm1.standalone("15,106 的 57") == ["57"]  # comma rule
    assert llm1.standalone("我想外接電磁煞車，57 那顆") == ["57"]


@pytest.mark.parametrize("q, o, kind, products", [
    ("PJI78 跟 57 有什麼不同", out("named", ["pji57"]), "named", ["pji57", "pji78"]),  # union with the rule route
    ("PJI78 跟 57 有什麼不同", out("unsure"), "abandoned", []),  # partial rule route + unsure: no filter
    ("PJI78 跟 57 有什麼不同", out("none"), "abandoned", []),  # none leaving 57 uncovered: coverage -> unsure
    ("PJI78 的 Node ID 設成 57", out("named", ["pji78"], ["57"]), "named", ["pji78"]),
    ("PJI78 的 Node ID 設成 57", out("none", [], ["57"]), "none", ["pji78"]),  # the only missed number is a value
    ("PJI78 的 Node ID 設成 57", out("named", ["pji78"]), "abandoned", []),  # 57 neither product nor value
    ("額定電流是多少", out("none"), "none", []),
    ("額定電流是多少", out("named", []), "unsure", []),  # contradiction
    ("57 跟 78 差在哪", out("named", ["pji57", "pji78"]), "named", ["pji57", "pji78"]),
    ("57 跟 78 差在哪", out("named", ["pji57"], ["57"]), "unsure", []),  # 57 both product and value
    ("57 跟 78 差在哪", out("none", ["pji57"]), "unsure", []),  # none with products
    ("57 跟 78 差在哪", llm1.parse_id("not json"), "unsure", []),
])
def test_route_cases(q, o, kind, products):
    ro = llm1.route(q, o)
    assert ro["called"] and ro["kind"] == kind and ro["products"] == products
    assert llm1.id_route(q, [], o) == products


@pytest.mark.parametrize("q, o, kind, products, excluded", [  # r2 amendment 2026-10-28
    ("PJI106 的型錄，不是 PJI57 的", out("named", ["pji106"], [], ["pji57"]), "named", ["pji106"], ["pji57"]),
    ("PJI106 的型錄，不是 PJI57 的", out("named", ["pji106"]), "named", ["pji106", "pji57"], []),  # nothing excluded
    ("PJI57 跟 PJI78 差在哪", out("unsure"), "rule_kept", ["pji57", "pji78"], []),  # multi-product check only: rule kept
    ("PJI57 跟 PJI78 差在哪", out("none"), "rule_kept", ["pji57", "pji78"], []),
    ("PJI57 跟 PJI78 差在哪", llm1.parse_id("{"), "rule_kept", ["pji57", "pji78"], []),  # parse failure counts, rule kept
    ("PJI57 跟 PJI78 差在哪", out("named", ["pji57"], [], ["pji57"]), "rule_kept", ["pji57", "pji78"], []),  # contradiction
    ("PJI57 跟 PJI78 差在哪", out("named", ["pji57"], [], ["pji57", "pji78"]), "rule_kept", ["pji57", "pji78"], []),
    ("PJI57 跟 PJI78 差在哪", out("named", ["pji78"], [], ["pji57", "pji106"]), "named", ["pji78"], ["pji57"]),  # 106 not on rule
    ("PJI78 跟 57 有什麼不同", out("named", ["pji57"], [], ["pji78"]), "named", ["pji57"], ["pji78"]),
])
def test_route_exclusion(q, o, kind, products, excluded):
    ro = llm1.route(q, o)
    assert ro["called"] and ro["kind"] == kind and ro["products"] == products and ro["excluded"] == excluded
    assert llm1.id_route(q, [], o) == products


def test_exclusion_reaches_rows_and_is_not_a_reroute():
    q = {"id": "x1", "question": "PJI106 的型錄，不是 PJI57 的", "entities": {"products": ["pji106"]}, "relevant": [],
         "notes": "lang:zh"}
    ro = llm1.route(q["question"], out("named", ["pji106"], [], ["pji57"]))
    row = {"id": "x1", "route": {k: ro[k] for k in ("called", "kind", "products", "rule", "why")} | {"excluded": ro["excluded"]}}
    s = llm1.safety({"dev": [row]}, {"x1": q})
    assert s["met"] and s["dev"]["rerouted"]["n"] == 0
    q2 = q | {"entities": {"products": ["pji57"]}}  # gold product excluded: partial
    assert not llm1.safety({"dev": [row]}, {"x1": q2})["met"]
    # a bare number whose product is excluded counts as covered
    assert llm1.route("PJI106 的型錄，不是 57", out("named", ["pji106"], [], ["pji57"]))["products"] == ["pji106"]


def test_multi_product_rule_route_calls_llm():
    assert llm1.needs_llm("PJI57 跟 PJI78 差在哪") and not llm1.needs_llm("PJI57 的額定電流")
    assert llm1.ID_SCHEMA["required"] == ["status", "products", "not_products", "excluded"]
    assert llm1.ID_SCHEMA["properties"]["excluded"]["items"]["enum"] == sorted(llm1.REGISTRY)
    p = llm1.parse_id('{"status": "named", "products": ["pji57"], "not_products": [], "excluded": ["pji78", "pji99"]}')
    assert p["excluded"] == ["pji78"] and p["outside"] == ["pji99"]
    assert llm1.parse_id('{"status": "named", "products": [], "not_products": [], "excluded": "pji78"}')["parse_failed"]


def test_route_not_called_and_reasons():
    assert llm1.route("57 那顆的額定電流", None) == {"rule": ["pji57"], "called": False, "kind": "rule", "products": ["pji57"], "why": []}
    with pytest.raises(KeyError):
        llm1.route("額定電流是多少", None)
    assert llm1.route("57 跟 78 差在哪", llm1.parse_id("{"))["why"] == ["parse"]
    assert llm1.route("57 跟 78 差在哪", out("named", ["pji57"]))["why"] == ["coverage"]
    assert llm1.route("額定電流是多少", out("none", ["pji57"]))["why"] == ["contradiction"]


# ---------------------------------------------------------------- parse fallbacks, schemas, messages (items 0 (g), 5)
def test_parse_fallbacks():
    bad = {"status": "unsure", "products": [], "not_products": [], "excluded": [], "outside": [], "parse_failed": True}
    for t in ("", "nope", "[]", '{"status": "maybe", "products": [], "not_products": []}', '{"status": "named"}',
              '{"status": "named", "products": "pji57", "not_products": []}'):
        assert llm1.parse_id(t) == bad
    p = llm1.parse_id('{"status": "named", "products": ["pji99", "pji57"], "not_products": [57]}')
    assert p == {"status": "named", "products": ["pji57"], "not_products": ["57"], "excluded": [], "outside": ["pji99"], "parse_failed": False}
    assert llm1.parse_ans('{"verdict": "no"}') == {"verdict": "no", "parse_failed": False}
    for t in ("", '{"verdict": "maybe"}', "[1]", '{"v": 1}'):
        assert llm1.parse_ans(t) == {"verdict": "answers", "parse_failed": True}


def test_schemas_and_messages():
    assert llm1.ID_SCHEMA["properties"]["products"]["items"]["enum"] == ["pji106", "pji57", "pji78"]
    assert llm1.ID_SCHEMA["properties"]["not_products"]["items"]["enum"] == ["57", "78", "106"]
    assert llm1.ANS_SCHEMA["properties"]["verdict"]["enum"] == ["answers", "partial", "no"]
    m = llm1.id_messages("57 那顆的電流")
    assert [x["role"] for x in m] == ["system", "user"] and m[1]["content"] == "57 那顆的電流"
    assert "pji57: PJI57, OMJ1, OMJ1E; 57" in m[0]["content"] and "那顆" in m[0]["content"] and "{{" not in m[0]["content"]
    chunks = [{"title": f"T{i}", "section_title": f"S{i}", "text": f"text {i}", "doc_id": "d"} for i in range(8)]
    a = llm1.ans_messages("q?", chunks)
    assert "text 5" in a[1]["content"] and "text 6" not in a[1]["content"] and "[1] T0 / S0" in a[1]["content"]
    assert llm1.ans_messages("q?", [c | {"ce_score": 9.0, "base_rank": 3} for c in chunks]) == a  # scores never sent
    assert set(llm1.prompt_sha()) == {"ans_system.txt", "ans_user.txt", "id_system.txt"}


# ---------------------------------------------------------------- Gate with LLM-ANS (items 3, 4)
def _row(i, group="PASS", lex=10.0, names=True, prods=("pji57",), ans_no=False, cat="spec", lang="zh"):
    f = {"n_hits": 6, "s1": 1.0, "margin": 0.1, "lex": lex, "ce": None, "names": names, "products": sorted(prods), "ans_no": ans_no}
    return {"id": i, "group": group, "category": cat, "lang": lang, "ref": None, "f": f}


def test_sweep_matches_decide_with_ans_flags():
    rng = random.Random(1)
    rows = [_row(f"q{i}", rng.choice(r.GATE_GROUPS), lex=rng.choice((1.0, 2.0, 3.0, 4.0)), names=rng.random() < 0.5,
                 prods=rng.choice((("pji57",), ("pji57", "pji78"))), ans_no=rng.random() < 0.3) for i in range(80)]
    for t, cnt in r._sweep("C", rows):
        assert cnt == r._counts("C", rows, t), t
    with pytest.raises(ValueError):
        list(r._sweep("A", rows))


def test_ans_no_turns_pass_into_abstain_in_fit_and_folds():
    rows = [_row(f"p{i}") for i in range(40)] + [_row(f"a{i}", "ABSTAIN", ans_no=True) for i in range(10)]
    rows += [_row(f"c{i}", "CLARIFY", names=False, prods=("pji57", "pji78"), ans_no=True) for i in range(5)]
    assert r.decide("C", rows[-1]["f"], {"t_lex": None})[0] == "CLARIFY"  # multi: the Gate never said PASS
    assert r.decide("C", rows[40]["f"], {"t_lex": None}) == ("ABSTAIN", [r.LLM_NO])
    f = r.fit("C", rows, 0.97)
    assert f["counts"]["ABSTAIN"] == (0, 0, 10) and f["counts"]["PASS"] == (40, 0, 0)
    assert r.cv("C", rows, 0.97)["ABSTAIN"] == 1.0  # every held-out fold reads the same stored flags
    plain = [x | {"f": {k: v for k, v in x["f"].items() if k != "ans_no"}} for x in rows]
    assert r.cv("C", plain, 0.97)["ABSTAIN"] == 0.0
    d = llm1.abstain_recall(rows + [_row("e", "ESCALATE", cat="escalation")], {"t_lex": None})
    assert (d["k"], d["n"], d["met"], d["excluded"]) == (10, 10, True, {"n": 1, "outcomes": {"PASS": 1}})


def test_pick_rule():
    c = lambda met, v5c, d: {"dev_verdict": "dev met" if met else "not met",  # noqa: E731
                             "targets": {"dev_v5": {"c_answered": {"judged": v5c}}}, "d_abstain": {"rate": d}}
    assert llm1.pick({"qwen3-14b": c(True, 0.95, 0.8), "qwen3.6-27b": c(True, 0.96, 0.8), "gemma4-26b-moe": c(False, 1, 1)}) == "qwen3.6-27b"
    assert llm1.pick({"qwen3-14b": c(True, 0.96, 0.8), "qwen3.6-27b": c(True, 0.96, 0.8)}) == "qwen3-14b"  # smaller
    assert llm1.pick({"qwen3-14b": c(True, 0.96, 0.8), "qwen3.6-27b": c(True, 0.96, 0.9)}) == "qwen3.6-27b"  # then (d)
    assert llm1.pick({"qwen3-14b": c(False, 1, 1), "qwen3.6-27b": {"run": "no outputs"}}) is None


# ---------------------------------------------------------------- dev_v5 and guards (items 6, 7, 12)
def _q(i, text="57 那顆的額定電流", gate="PASS", ref="short", lang="zh", ents=("pji57",), forb=("pji78", "pji106"), cat="exact_spec"):
    return {"id": i, "question": text, "category": cat, "answerability": "answerable" if gate == "PASS" else "unanswerable",
            "entities": {"products": list(ents)}, "relevant": [{"doc_id": "pji57", "section_index": 1, "evidence": "E"}] if gate == "PASS" else [],
            "relevant_chunk_ids": [], "forbidden_products": list(forb), "forbidden_doc_ids": [], "expected_gate": gate,
            "answer_key": "", "notes": f"lang:{lang}" + (f" ref:{ref}" if ref else "")}


def _jsonl(p, rows):
    p.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), "utf-8")


def test_dev_v5_no_holdout_handling(tmp_path, monkeypatch):
    dev5 = tmp_path / "dev_v5.jsonl"
    _jsonl(dev5, [_q("ho6-001")])
    monkeypatch.setattr(llm1, "DEV_V5", dev5)
    fail = lambda *a, **k: pytest.fail("a holdout guard or sealed store was touched")  # noqa: E731
    for f in ("v5_questions", "load_v5_scores", "load_sealed_scores", "f2_committed"):
        monkeypatch.setattr(gpu, f, fail)
    assert llm1.dev_sets()["dev_v5"][0]["id"] == "ho6-001" and "ho6-001".startswith(benchmark.NEW_V5)
    assert not benchmark.sealed(llm1.DEV_V5) and benchmark.sealed(benchmark.HOLDOUT_V5)  # holdout_v5 keeps its handling


def test_holdout_v5_keeps_guard(tmp_path, monkeypatch):
    monkeypatch.setattr(gpu, "F2_FREEZE", tmp_path / "none.json")
    with pytest.raises(SystemExit, match="both parts"):
        gpu.v5_questions()


def test_make_dev_v5_toy(tmp_path, monkeypatch):
    ho, dev5, fv5 = tmp_path / "holdout_v5.jsonl", tmp_path / "dev_v5.jsonl", tmp_path / "Filter2_v5.json"
    ho.write_bytes(b'{"id": "ho6-001"}\n')
    monkeypatch.setattr(benchmark, "HOLDOUT_V5", ho)
    monkeypatch.setattr(llm1, "DEV_V5", dev5)
    monkeypatch.setattr(llm1, "JOB", tmp_path)
    monkeypatch.setattr(r, "FILTER2_V5", fv5)
    monkeypatch.setattr(r, "load_chunks", lambda *a, **k: [])
    monkeypatch.setattr(gpu, "GPU_OUT", tmp_path / "gpu")
    monkeypatch.setattr(gpu, "GPU_SEALED_V5", tmp_path / "v5")
    monkeypatch.setattr(gpu, "f2_committed", lambda *p, **k: False)
    with pytest.raises(SystemExit, match="spent"):
        llm1.make_dev_v5()
    monkeypatch.setattr(gpu, "f2_committed", lambda *p, **k: True)
    with pytest.raises(SystemExit, match="spent"):
        llm1.make_dev_v5()  # Filter2_v5.json missing: the holdout is not spent
    fv5.write_text("{}")
    m = "mxbai-rr-large"
    k = lambda c: "q" * 64 + c * 64  # noqa: E731
    meta = {"settings": gpu._hash(gpu.rr_gpu_settings(m)), "corpus": r.corpus_hash([])}
    for d in (tmp_path / "gpu" / m, tmp_path / "v5" / m):
        gpu.save_meta(d, meta)
    gpu.gpu_append(tmp_path / "gpu" / m, [(k("a"), 1.0, False)])
    gpu.gpu_append(tmp_path / "v5" / m, [(k("a"), 9.0, False), (k("b"), 2.0, True)])
    res = llm1.make_dev_v5()
    assert dev5.read_bytes() == ho.read_bytes() and res == {m: {"planned": 2, "appended": 1, "missing": 0}}
    assert gpu.load_gpu_scores(m, []) == {k("a"): (1.0, False), k("b"): (2.0, True)}  # stored pair never overwritten
    assert gpu.s5a_keys(m) == {k("b")}  # run_gpu1 leaves the copied pairs out of its truncation count
    with pytest.raises(SystemExit, match="exists"):
        llm1.make_dev_v5()
    dev5.unlink()  # as after an interrupted run: the pairs are in, the file is not; a re-run finishes it
    assert llm1.make_dev_v5() == {m: {"planned": 2, "appended": 0, "missing": 0}} and dev5.read_bytes() == ho.read_bytes()


def test_s5a_keys_reads_both_files(tmp_path, monkeypatch):
    monkeypatch.setattr(gpu, "GPU_OUT", tmp_path)
    (tmp_path / "m").mkdir()
    (tmp_path / "m" / gpu.S5A_KEYS).write_text("a\n")
    (tmp_path / "m" / gpu.LLM1_KEYS).write_text("b\n")
    assert gpu.s5a_keys("m") == {"a", "b"}


def test_v6_guards(tmp_path, monkeypatch):
    monkeypatch.setattr(llm1, "FREEZE", tmp_path / "LLM1_freeze.json")
    monkeypatch.setattr(llm1, "HOLDOUT_V6", tmp_path / "missing_v6.jsonl")
    monkeypatch.setattr(llm1, "V6_RESULT", tmp_path / "LLM1_v6.json")
    for f in (llm1.v6_questions, lambda: llm1.load_v6_scores("mxbai-rr-large", []), llm1.v6_requests, llm1.run_v6):
        with pytest.raises(SystemExit, match="both parts"):
            f()
    llm1.FREEZE.write_text(json.dumps({"part1": {}, "part2": {"pick": None}}))
    monkeypatch.setattr(llm1, "committed", lambda *p, **k: True)
    with pytest.raises(SystemExit, match="stays sealed"):
        llm1.v6_questions()
    llm1.FREEZE.write_text(json.dumps({"part1": {}, "part2": {"pick": "qwen3-14b"}}))
    _jsonl(llm1.HOLDOUT_V6, [_q("ho7-001")])
    monkeypatch.setattr(llm1, "HOLDOUT_V6", llm1.HOLDOUT_V6)
    with pytest.raises(SystemExit, match="V6_EXPECT"):
        llm1.run_v6()  # count table not set: stops before any metric
    llm1.V6_RESULT.write_text("{}")
    with pytest.raises(SystemExit, match="scored once"):
        llm1.run_v6()


def test_v6_report_refresh_keeps_scores(tmp_path, monkeypatch):
    monkeypatch.setattr(llm1, "V6_RESULT", tmp_path / "LLM1_v6.json")
    with pytest.raises(SystemExit, match="v6-score first"):
        llm1.v6_report_refresh()
    old = {"targets": {"met": True}, "d_abstain": {"rate": 0.5}, "label": "scored once", "reported": {"kinds": {}}}
    llm1.V6_RESULT.write_text(json.dumps(old))
    new = {"targets": {"met": True}, "d_abstain": {"rate": 0.6}, "label": "scored once", "reported": {"kinds": {}, "exclusions": {}}, "a_before_llm_ans": {}}
    monkeypatch.setattr(llm1, "_v6_compute", lambda path_of=None: json.loads(json.dumps(new)))
    with pytest.raises(SystemExit, match="d_abstain"):  # a score differs: nothing written
        llm1.v6_report_refresh()
    assert json.loads(llm1.V6_RESULT.read_text()) == old
    new["d_abstain"] = {"rate": 0.5}
    res = llm1.v6_report_refresh()
    got = json.loads(llm1.V6_RESULT.read_text())
    assert res == {"refreshed": ["exclusions", "a_before_llm_ans"], "scores_unchanged": True}
    assert got["d_abstain"] == old["d_abstain"] and got["label"].startswith("scored once; report fields refreshed") and "a_before_llm_ans" in got


def test_freeze_parts(tmp_path, monkeypatch):
    f = tmp_path / "LLM1_freeze.json"
    monkeypatch.setattr(llm1, "OUTPUTS", tmp_path / "out")
    with pytest.raises(SystemExit, match="host facts missing"):
        llm1.write_freeze1(f)
    with pytest.raises(SystemExit, match="commit freeze part 1"):
        llm1.write_freeze2(f)
    f.write_text("{}")
    with pytest.raises(SystemExit, match="written once"):
        llm1.write_freeze1(f)


def test_latency_ids_deterministic():
    sets = {"dev": [{"id": f"bv2-{i:03d}"} for i in range(300)], "dev_v5": [{"id": f"ho6-{i:03d}"} for i in range(168)]}
    a = llm1.latency_ids(sets)
    assert a == llm1.latency_ids(sets) and len(a["warmup"]) == 10 and len(a["measure"]) == 100
    assert not set(a["warmup"]) & set(a["measure"]) and sum(x.startswith("ho6-") for x in a["measure"]) == 50


def test_latency_reader(tmp_path, monkeypatch):
    monkeypatch.setattr(llm1, "LATENCY", tmp_path)
    assert llm1.latency("qwen3-14b") == {"run": "not measured", "met": False}
    rows = [{"id": f"x{i}", "llm_id": i % 2 == 0, "gate": "PASS", "ans_tokens_in": 100 + i, "t": {"total": 1.0 + i / 100, "llm_ans": 0.5}}
            for i in range(100)]
    lat = tmp_path / f"r{llm1.REV}" / "qwen3-14b.json"
    lat.parent.mkdir()
    stamp = {"rev": llm1.REV, "prompt_sha": llm1.prompt_sha()}
    lat.write_text(json.dumps({"rows": rows, "rev": 0, "prompt_sha": stamp["prompt_sha"]}))
    assert llm1.latency("qwen3-14b")["run"].startswith("stale") and not llm1.latency("qwen3-14b")["met"]
    lat.write_text(json.dumps({"rows": rows} | stamp))
    e = llm1.latency("qwen3-14b", {"measure": [x["id"] for x in rows]})
    assert e["met"] and e["p95"] == 1.94 and e["id_called"]["n"] == 50 and e["frozen_ids"]
    assert not llm1.latency("qwen3-14b", {"measure": ["other"]})["met"]
    for x in rows[-6:]:
        x["t"]["total"] = 9.0
    lat.write_text(json.dumps({"rows": rows} | stamp))
    assert llm1.latency("qwen3-14b")["p95"] == 9.0  # 6 of 100 over: p95 misses


# ---------------------------------------------------------------- requests and merge (item 4)
def test_id_requests_and_merge(tmp_path, monkeypatch):
    sets = {"dev": [_q("bv2-001", "57 那顆的額定電流"), _q("bv2-002", "額定電流是多少", "CLARIFY", None, ents=(), forb=())]}
    p = tmp_path / "req.jsonl"
    rows = llm1.id_requests(sets, ("qwen3-14b", "gemma4-26b-moe"), p, rerun=False)
    assert [x["key"] for x in rows] == [f"qwen3-14b|bv2-002|id|r{llm1.REV}", f"gemma4-26b-moe|bv2-002|id|r{llm1.REV}"]  # covered question not sent
    assert [json.loads(x)["key"] for x in p.read_text().splitlines()] == sorted(x["key"] for x in rows)
    assert rows[0]["schema"] == llm1.ID_SCHEMA and rows[0]["max_tokens"] == llm1.ID_MAX_TOKENS
    back, root = tmp_path / "back", tmp_path / "store"
    back.mkdir()
    ret = lambda k, t: {"key": k, "text": t, "tokens_in": 10, "tokens_out": 3, "seconds": 0.1}  # noqa: E731
    _jsonl(back / "qwen3-14b.jsonl", [ret(f"qwen3-14b|bv2-002|id|r{llm1.REV}", '{"status": "none", "products": [], "not_products": []}'),
                                      ret(f"qwen3-14b|bv2-001|ans|r{llm1.REV}", '{"verdict": "no"}')])
    c = llm1.merge_llm(back, root, {"bv2-001", "bv2-002"})
    assert c == {"qwen3-14b/ans": {"returned": 1, "new": 1, "stored": 1}, "qwen3-14b/id": {"returned": 1, "new": 1, "stored": 1}}
    first = {x: x.read_bytes() for x in root.rglob("*.jsonl")}
    assert llm1.merge_llm(back, root, {"bv2-001", "bv2-002"})["qwen3-14b/id"]["new"] == 0
    assert {x: x.read_bytes() for x in root.rglob("*.jsonl")} == first  # idempotent, sorted
    assert llm1.load_outputs("qwen3-14b", "id", root)["bv2-002"]["text"].startswith('{"status"')
    assert llm1._have_id("qwen3-14b", sets, root) and not llm1._have_id("gemma4-26b-moe", sets, root)
    ro = llm1.routes_of("qwen3-14b", sets, root)
    assert ro["bv2-001"]["kind"] == "rule" and ro["bv2-002"]["kind"] == "none"
    _jsonl(back / "qwen3-14b.jsonl", [ret(f"qwen3-14b|bv2-002|id|r{llm1.REV}", '{"status": "unsure", "products": [], "not_products": []}')])
    with pytest.raises(SystemExit, match="never overwritten"):
        llm1.merge_llm(back, root, {"bv2-001", "bv2-002"})
    _jsonl(back / "qwen3-14b.jsonl", [ret(f"qwen3-14b|ho7-001|id|r{llm1.REV}", "{}")])
    with pytest.raises(SystemExit, match="question set"):
        llm1.merge_llm(back, root, {"bv2-001", "bv2-002"})  # dev store takes dev ids only


# ---------------------------------------------------------------- scoring end to end on a fake path (items 0, 3, 10, 13)
class FakePath:
    """Top 6 by route: a routed question gets its product's evidence chunk; an unrouted one also a forbidden chunk."""

    def __init__(self, cfg):
        self.ix, self.fused = self, self
        self.last_top = [10.0]

    def top6(self, q, products):
        self.last_route = {"products": list(products), "filtered": bool(products)}
        ev = {"doc_id": "pji57", "section_index": 1, "text": "E", "product_id": "pji57", "chunk_id": "a"}
        other = {"doc_id": "pji78", "section_index": 1, "text": "x", "product_id": "pji78", "chunk_id": "b"}
        lex = 1.0 if "unsupported" in q else 10.0
        self.last_top = [lex]
        return [(1.0, ev)] * 6 if products else [(1.0, ev)] * 3 + [(0.5, other)] * 3


def test_run_score_toy_byte_identical(tmp_path, monkeypatch):
    dev = [_q(f"bv2-{i:03d}", "57 那顆的額定電流") for i in range(20)]
    dev += [_q(f"bv2-1{i:02d}", f"unsupported 問題 {i}", "ABSTAIN", None, ents=(), forb=(), cat="unsupported") for i in range(5)]
    v5 = [_q(f"ho6-{i:03d}", "57 的額定電流是多少？") for i in range(10)]  # 「57 的」 fires: rule route, no LLM
    v5 += [_q(f"ho6-1{i:02d}", f"編號 57 規格 {i}") for i in range(10)]  # 57 not followed by a word: LLM called
    v5 += [_q(f"ho6-2{i:02d}", f"unsupported en {i}", "ABSTAIN", None, "en", ents=(), forb=(), cat="unsupported") for i in range(5)]
    sets = {"dev": dev, "dev_en": [_q("en-001", "the 57 drive current", lang="en")], "dev_v5": v5}
    dev5 = tmp_path / "dev_v5.jsonl"
    _jsonl(dev5, v5)
    for name, val in (("DEV_V5", dev5), ("OUTPUTS", tmp_path / "out"), ("RESULT", tmp_path / "LLM1.json"),
                      ("FREEZE", tmp_path / "LLM1_freeze.json"), ("LATENCY", tmp_path)):
        monkeypatch.setattr(llm1, name, val)
    m = "qwen3-14b"
    od = llm1.out_dir(m)
    od.mkdir(parents=True)
    need = [q for s in sets.values() for q in s if llm1.needs_llm(q["question"])]
    assert len(need) == 5 + 10 + 5  # no rule route (unsupported) or a bare 57 the rule does not fire on
    row = lambda k, t: {"key": k, "text": t, "tokens_in": 50, "tokens_out": 3, "seconds": 0.1}  # noqa: E731
    ids = [row(llm1.key(m, q["id"], "id"), json.dumps({"status": "named", "products": ["pji57"], "not_products": []})
               if "57" in q["question"] else json.dumps({"status": "none", "products": [], "not_products": []})) for q in need]
    ans = [row(llm1.key(m, q["id"], "ans"), json.dumps({"verdict": "no" if q["expected_gate"] == "ABSTAIN" else "answers"}))
           for s in sets.values() for q in s]
    _jsonl(od / "id.jsonl", sorted(ids, key=lambda x: x["key"]))
    _jsonl(od / "ans.jsonl", sorted(ans, key=lambda x: x["key"]))
    monkeypatch.setattr(r, "GATE_FIT_PATH", {"GPU1-T48": tmp_path / "f2fit.json"})
    (tmp_path / "f2fit.json").write_text(json.dumps({"thresholds": {"t_lex": None}}))
    res = llm1.run_score(sets, FakePath)
    first = llm1.RESULT.read_bytes()
    assert llm1.run_score(sets, FakePath) and llm1.RESULT.read_bytes() == first  # byte-identical on re-run
    c = res["configs"][m]
    assert res["configs"]["qwen3.6-27b"] == {"run": "no outputs"}
    assert c["d_abstain"]["k"] == 10 and c["d_abstain"]["met"]  # LLM-ANS "no" turns the Gate-PASS unsupported into ABSTAIN
    assert res["reference"]["d_abstain"]["k"] == 0
    assert c["targets"]["dev_v5"]["a_contamination"]["gate_passed"]["mean"] == 0.0  # LLM routes filter the 57 questions
    ref5 = res["reference"]["targets"]["dev_v5"]
    assert ref5["a_contamination"]["gpu1_definition"]["mean"] > 0 and ref5["c_answered"]["pass_clarified_ids"]["dev_v5"]  # unrouted: mixed, CLARIFY
    assert c["targets"]["dev_v5"]["b_evidence"]["met"] and c["f_safety"]["met"] and c["g_parse"]["met"]
    assert c["reported"]["kinds"]["dev_v5"] == {"named": 10, "none": 5, "rule": 10}
    assert c["lines"]["e"] is False and c["dev_verdict"] == "not met" and res["pick"] is None  # latency not measured
    assert c["gate_fit"]["stage"] == "LLM-1" and c["gate_fit_sha256"] == gpu._hash(c["gate_fit"])
    # latency measured, part 1 in place -> picked; part 2; then the TMAX row leaves LLM1.json and the frozen hashes alone
    lat = [{"id": f"x{i}", "llm_id": True, "gate": "PASS", "ans_tokens_in": 900, "t": {"total": 2.0}} for i in range(100)]
    (tmp_path / f"r{llm1.REV}").mkdir()
    (tmp_path / f"r{llm1.REV}" / "qwen3-14b.json").write_text(json.dumps({"rows": lat, "memory_gb": {"fits_48": True}, "rev": llm1.REV,
                                                                 "prompt_sha": llm1.prompt_sha()}))
    llm1.FREEZE.write_text(json.dumps({"part1": llm1._part1_now()}))
    monkeypatch.setattr(llm1, "committed", lambda *p, **k: True)
    res = llm1.run_score(sets, FakePath)
    assert res["pick"] == m and res["freeze_part1"] == "ok"
    fz = llm1.write_freeze2(llm1.FREEZE)["part2"]
    tm = [row(llm1.key(m, q["id"], "ans-tmax"), json.dumps({"verdict": "answers"})) for s in sets.values() for q in s]
    _jsonl(od / "ans-tmax.jsonl", sorted(tm, key=lambda x: x["key"]))
    monkeypatch.setattr(llm1, "TMAX_RESULT", tmp_path / "LLM1_tmax.json")
    t = llm1.run_tmax(sets, FakePath)
    assert t["model"] == m and "e" not in t["lines"] and llm1.TMAX_RESULT.exists()
    assert gpu._hash(json.loads(llm1.RESULT.read_text("utf-8"))) == fz["llm1_sha256"] and llm1.output_sha() == fz["dev_outputs_sha256"]


# ---------------------------------------------------------------- reviewer round 1: label gaps, rerun, code hash, latency copy
def test_label_gaps_only_filter2_ids():
    assert llm1.label_gaps() == {"en-030", "en-069"}
    q = _q("bv2-900", "Node ID 設成 57 的時候", ref=None, ents=(), forb=())
    ro = llm1.route(q["question"], out("named", ["pji57"]))
    assert ro["called"] and ro["products"] == ["pji57"]
    f = llm1.safety({"dev": [{"id": q["id"], "route": ro}]}, {q["id"]: q})
    assert f["dev"]["no_product_no_alias"]["ids"] == ["bv2-900"] and not f["met"]  # not a label gap: counted
    gq = _q("en-030", "the drive current", ref=None, lang="en", ents=(), forb=())  # called (no rule route)
    f = llm1.safety({"dev_en": [{"id": "en-030", "route": llm1.route(gq["question"], out("named", ["pji57"]))}]}, {"en-030": gq})
    assert f["dev_en"]["label_gaps"]["ids"] == ["en-030"] and f["met"]  # listed, not counted


def test_rule_route_with_bare_number_counts():
    q1 = _q("a", "PJI78 的 Node ID 設成 57")
    q2 = _q("b", "PJI78 跟 57 有什麼不同")
    rows = {"dev": [{"id": "a", "route": llm1.route(q1["question"], out("none", [], ["57"])), "f": {"lex": 1.0}, "ref": None, "lang": "zh", "group": "PASS"},
                    {"id": "b", "route": llm1.route(q2["question"], out("unsure")), "f": {"lex": 1.0}, "ref": None, "lang": "zh", "group": "PASS"}]}
    rep = llm1.report(rows, {"a": q1, "b": q2}, {"t_lex": None}, [])
    assert rep["rule_route_with_bare_number"] == {"abandoned": 1, "kept_with_value": 1}


def test_rerun_requests_merge_and_report(tmp_path):
    sets = {"dev": [_q(f"bv2-{i:03d}", f"額定電流 {i}", "PASS", None, ents=(), forb=()) for i in range(30)]}
    ids = llm1.rerun_ids(sets)
    assert ids == llm1.rerun_ids(sets) and len(ids["id"]) == len(ids["ans"]) == llm1.RERUN_N
    rows = llm1.id_requests(sets, ("qwen3-14b",), tmp_path / "req.jsonl")
    assert sum(x["key"].split("|")[2] == "id-rerun" for x in rows) == 20 and len(rows) == 50
    back, root = tmp_path / "back", tmp_path / "store"
    back.mkdir()
    ret = lambda k, t: {"key": k, "text": t, "tokens_in": 1, "tokens_out": 1, "seconds": 0.1}  # noqa: E731
    none = '{"status": "none", "products": [], "not_products": []}'
    first = [ret(llm1.key("qwen3-14b", q["id"], "id"), none) for q in sets["dev"]]
    again = [ret(llm1.key("qwen3-14b", i, "id-rerun"), none if n else '{"status": "unsure", "products": [], "not_products": []}')
             for n, i in enumerate(ids["id"])]
    _jsonl(back / "qwen3-14b.jsonl", first + again)
    llm1.merge_llm(back, root, {q["id"] for q in sets["dev"]})
    _jsonl(back / "qwen3-14b.jsonl", [ret(llm1.key("qwen3-14b", ids["id"][0], "id-rerun"), "{}")])
    llm1.merge_llm(back, root, {q["id"] for q in sets["dev"]})  # a differing re-run text never stops; the first stays
    rep = llm1.rerun_report("qwen3-14b", root)
    assert rep["id"] == {"n": 20, "identical": 19, "different": [ids["id"][0]], "no_first": 0} and rep["ans"]["n"] == 0
    assert llm1._have_id("qwen3-14b", sets, root)


def test_part1_code_hash_stale(tmp_path, monkeypatch):
    f = tmp_path / "fz.json"
    f.write_text(json.dumps({"part1": llm1._part1_now()}))
    assert llm1.freeze_part1_status(f) == "ok" and "llm_code_sha256" in llm1._part1_now()
    monkeypatch.setattr(llm1, "code_sha", lambda: "other")
    assert llm1.freeze_part1_status(f) == "stale" and llm1.freeze_part1_status(tmp_path / "none") == "absent"


def test_merge_copies_latency(tmp_path, monkeypatch):
    dev5 = tmp_path / "dev_v5.jsonl"
    _jsonl(dev5, [_q("ho6-001")])
    for n, v in (("DEV_V5", dev5), ("OUTPUTS", tmp_path / "out"), ("LAT_SRC", tmp_path / "host"), ("LATENCY", tmp_path / "lat")):
        monkeypatch.setattr(llm1, n, v)
    (tmp_path / "host").mkdir()
    (tmp_path / "host" / "llm1_lat_qwen3-14b.json").write_text('{"rows": []}')
    res = llm1.merge(tmp_path / "no_back", tmp_path / "no_rr")
    assert res["latency_copied"] == ["qwen3-14b"] and (tmp_path / "lat" / f"r{llm1.REV}" / "qwen3-14b.json").read_text() == '{"rows": []}'


# ---------------------------------------------------------------- holdout_v6 session tooling (item 7): toy files only
def _fake_freeze(tmp_path, monkeypatch, pick="qwen3-14b", n=2):
    """A committed freeze with a pick, a toy holdout_v6 and a tmp sealed tree (never the real files)."""
    monkeypatch.setattr(llm1, "FREEZE", tmp_path / "LLM1_freeze.json")
    llm1.FREEZE.write_text(json.dumps({"part1": {}, "part2": {"pick": pick}}))
    monkeypatch.setattr(llm1, "committed", lambda *p, **k: True)
    monkeypatch.setattr(llm1, "HOLDOUT_V6", tmp_path / "holdout_v6.jsonl")
    _jsonl(llm1.HOLDOUT_V6, [_q(f"ho7-00{i}", f"toy v6 question {i}") for i in range(1, n + 1)])
    monkeypatch.setattr(llm1, "SEALED_V6", tmp_path / "sealed_v6")
    monkeypatch.setattr(llm1, "V6_EMB", tmp_path / "sealed_v6" / "emb")


def test_v6_lanes_are_t48_dense():
    assert llm1.v6_lanes() == {"bge-m3", "m3-colbert"}


def test_v6_embed_refuses_before_freeze_then_only_t48_lanes(tmp_path, monkeypatch):
    import embed
    monkeypatch.setattr(llm1, "FREEZE", tmp_path / "LLM1_freeze.json")
    monkeypatch.setattr(llm1, "HOLDOUT_V6", tmp_path / "absent.jsonl")
    for m in ("bge-m3", "m3"):
        with pytest.raises(SystemExit, match="both parts"):
            embed.queries_v6(m)
        with pytest.raises(SystemExit, match="both parts"):
            llm1.load_v6_queries()
    _fake_freeze(tmp_path, monkeypatch)
    with pytest.raises(SystemExit, match="not a T48 first-stage lane"):
        embed.queries_v6("emb-gemma")
    assert embed.queries_v6("bge-m3") == embed.queries_v6("m3") == ["toy v6 question 1", "toy v6 question 2"]


def test_v6_embed_main_writes_only_the_sealed_store(tmp_path, monkeypatch):
    import sys
    import embed
    dev = tmp_path / "embeddings"
    (dev / "bge-m3").mkdir(parents=True)
    (dev / "bge-m3" / "meta.json").write_text(json.dumps({"revision": "pinned", "truncated": {}, "truncated_keys": []}))
    (dev / "bge-m3" / "vectors.jsonl").write_text(json.dumps({"sha": "dev", "v": [1.0]}) + "\n")
    before = {p: p.read_bytes() for p in dev.rglob("*")  if p.is_file()}
    monkeypatch.setattr(embed, "OUT", dev)
    monkeypatch.setattr(llm1, "FREEZE", tmp_path / "LLM1_freeze.json")
    seen = []

    def fake_run(name, todo, path, meta, probe=None):
        seen.append((path, probe, meta.get("revision")))
        embed.append(path, [(embed.key(k, t), [0.5]) for k, ts in todo.items() for t in ts])
    monkeypatch.setattr(embed, "run_local", fake_run)
    monkeypatch.setattr(sys, "argv", ["embed.py", "--model", "bge-m3", "--v6"])
    with pytest.raises(SystemExit, match="both parts"):
        embed.main()  # refused before any store is read or model loaded
    assert not seen
    _fake_freeze(tmp_path, monkeypatch)
    assert embed.main() == 0
    sealed = llm1.V6_EMB / "bge-m3" / "vectors.jsonl"
    assert seen == [(sealed, dev / "bge-m3" / "vectors.jsonl", "pinned")]  # drift probe on the dev store, pinned revision
    assert {r["sha"] for r in benchmark.load_jsonl(sealed)} == {embed.key("query", f"toy v6 question {i}") for i in (1, 2)}
    assert {p: p.read_bytes() for p in dev.rglob("*") if p.is_file()} == before  # dev store untouched
    assert set(llm1.load_v6_queries()["bge-m3"]) == {embed.key("query", f"toy v6 question {i}") for i in (1, 2)}
    assert llm1.load_v6_queries()["m3-colbert"] == {}


def test_routed_takes_v6_queries_and_never_prints_text(monkeypatch):
    import embed
    monkeypatch.setattr(r, "load_chunks", lambda: [])
    monkeypatch.setattr(gpu, "parse_config", lambda cfg: (("bge-m3", "m3-colbert"), ("mxbai-rr-large", "rr", 50)))
    dev_store, dev_scores = {"d": [1.0]}, {"d": {}}
    lanes = {"bge-m3": r.Dense([], dev_store, prefix=True, switches=r.F2_SWITCHES),
             "m3-colbert": r.Scored([], dev_scores, r.F2_SWITCHES)}
    monkeypatch.setattr(gpu, "lane_obj", lambda x, chunks, sw: r.Cached(lanes[x]))
    qk = embed.key("query", "toy v6 question")
    p = llm1.Routed(llm1.T48, queries={"bge-m3": {qk: [1.0]}, "m3-colbert": {qk: {}}})
    assert p.first50("toy v6 question", []) == []  # both lanes find the v6 question
    assert dev_store == {"d": [1.0]} and dev_scores == {"d": {}}  # the dev stores are not changed
    with pytest.raises(SystemExit) as e:
        p.first50("secret sealed text", [])
    assert "secret" not in str(e.value) and "not embedded" in str(e.value)


def test_v6_requests_phases_use_v6_queries(tmp_path, monkeypatch):
    _fake_freeze(tmp_path, monkeypatch)
    monkeypatch.setattr(llm1, "V6", {k: tmp_path / "job" / p.name for k, p in llm1.V6.items()})
    (tmp_path / "job").mkdir()
    qv = {"bge-m3": {"k": [1.0]}, "m3-colbert": {}}
    monkeypatch.setattr(llm1, "load_v6_queries", lambda chunks=None: qv)
    calls = []
    monkeypatch.setattr(llm1, "id_requests", lambda sets, models, path, rerun: calls.append(("id", models, path)))
    have = {"id": False, "pairs": [["q", "c"]]}
    monkeypatch.setattr(llm1, "_have_id", lambda m, sets, root=None: have["id"])

    def pairs(sets, plan, stored, pfile, qfile, root, queries):
        calls.append(("pairs", plan, queries is qv))
        return {"pairs": {"mxbai-rr-large": have["pairs"]}}
    monkeypatch.setattr(llm1, "build_pairs", pairs)
    monkeypatch.setattr(llm1, "ans_requests", lambda *a, **k: calls.append(("ans", k["queries"] is qv, k["rerun"])))
    assert llm1.v6_requests()["phase"] == "id" and calls[-1] == ("id", ("qwen3-14b",), llm1.V6["id"])
    have["id"] = True
    assert llm1.v6_requests()["phase"] == "pairs"  # built on the first call after LLM-ID (no pair file yet)
    assert calls[-1] == ("pairs", [(llm1.T48, "qwen3-14b"), (llm1.T48, None)], True)
    have["pairs"] = []
    llm1.V6["pairs"].write_text(json.dumps({"pairs": {"mxbai-rr-large": []}}))
    llm1.V6["queries"].write_text("[]")
    assert llm1.v6_requests()["phase"] == "ans" and calls[-1] == ("ans", True, False)
    assert not llm1.V6["pairs"].exists() and not llm1.V6["queries"].exists()  # all merged: the ans job ships no pairs
    ret = lambda k: {"key": k, "text": '{"verdict": "answers"}', "tokens_in": 1, "tokens_out": 1, "seconds": 0.1}  # noqa: E731
    d = llm1.out_dir("qwen3-14b", llm1.SEALED_V6 / "llm")
    d.mkdir(parents=True)
    _jsonl(d / "ans.jsonl", [ret(llm1.key("qwen3-14b", "ho7-001", "ans"))])
    assert llm1.v6_requests()["phase"] == "ans"  # one LLM-ANS output missing: not complete
    _jsonl(d / "ans.jsonl", [ret(llm1.key("qwen3-14b", f"ho7-00{i}", "ans")) for i in (1, 2)])
    assert llm1.v6_requests()["phase"] == "complete: --v6-score"


def test_v6_embed_m3_writes_only_sealed_colbert(tmp_path, monkeypatch):
    import sys
    import embed
    dev = tmp_path / "embeddings"
    for lane in embed.M3_LANES:
        (dev / lane).mkdir(parents=True)
        (dev / lane / "meta.json").write_text(json.dumps({"corpus": "c", "from": "dev"}))
        (dev / lane / "scores.jsonl").write_text(json.dumps({"sha": "dev", "s": {}}) + "\n")
    before = {p: p.read_bytes() for p in dev.rglob("*") if p.is_file()}
    monkeypatch.setattr(embed, "OUT", dev)
    _fake_freeze(tmp_path, monkeypatch)
    seen = []

    def fake_m3(todo_q, meta, out, lanes):
        seen.append((len(todo_q), meta.get("from"), out, lanes))
        for lane in lanes:
            (out / lane / "scores.jsonl").write_text("".join(json.dumps({"sha": embed.key("query", q), "s": {}}) + "\n" for q in todo_q))
    monkeypatch.setattr(embed, "run_m3", fake_m3)
    monkeypatch.setattr(sys, "argv", ["embed.py", "--model", "m3", "--v6"])
    assert embed.main() == 0
    assert seen == [(2, "dev", llm1.V6_EMB, ("m3-colbert",))]
    assert sorted(p.name for p in llm1.V6_EMB.iterdir()) == ["m3-colbert"]
    assert {p: p.read_bytes() for p in dev.rglob("*") if p.is_file()} == before
    monkeypatch.setattr(sys, "argv", ["embed.py", "--model", "m3", "--v5", "--v6"])
    with pytest.raises(SystemExit):
        embed.main()
