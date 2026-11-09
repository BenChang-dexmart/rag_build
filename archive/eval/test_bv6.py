"""Benchmark-6 tooling (MILESTONES Filter-2 item 5): bv6 plan and the 4-per-section PJI cap, the ho6 check rules, the PJI-only-inside-v5
same-fact split, merge with the v5_expect count table, and the gen6 brief self-check. Temporary work directories; the sealed
directory and holdout files are never read (gen6.py is only imported).
Run: pytest test_bv6.py
"""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "eval"))
import benchmark  # noqa: E402
import bv2  # noqa: E402

GEN6 = Path("/home/ben/dexmart-rag-sealed/bv6/gen6.py")
PJI3 = ("pji57", "pji78", "pji106")


def _use_bv6(monkeypatch, tmp_path):
    monkeypatch.setattr(bv2, "STAGE", "bv2")
    monkeypatch.setattr(bv2, "WORK", tmp_path / "bv2")
    for k, v in (("dev", "bv2"), ("holdout", "ho3")):
        monkeypatch.setitem(bv2.PREFIX, k, v)
    bv2.configure("bv6")


def _plan(tmp_path, monkeypatch):
    _use_bv6(monkeypatch, tmp_path)
    bv2.plan("holdout")
    return json.loads((bv2.WORK / "plan.json").read_text("utf-8"))


# ------------------------------------------------------------------ plan (real corpus, temporary work directory)
def test_bv6_plan_quotas_prefix_and_refusals(tmp_path, monkeypatch, capsys):
    _use_bv6(monkeypatch, tmp_path)
    assert bv2.WORK == tmp_path / "bv6" and bv2.PREFIX["holdout"] == "ho6" and bv2.STAGE == "bv6"
    with pytest.raises(SystemExit, match="needs the set"):
        bv2.plan("")
    plan = _plan(tmp_path, monkeypatch)
    out = capsys.readouterr().out
    assert "planned by ref x language x expected_gate" in out and "max planned slots per section" in out
    assert all(b["batch"].startswith("ho6-H") and b["set"] == "holdout" and b["doc_form"] == 0 for b in plan)
    assert (bv2.WORK / "src" / "ho6-H01.txt").exists()
    assert "57 那顆" not in json.dumps(plan, ensure_ascii=False)  # the phrasing carries no reference-word example
    cell = {}
    for b in plan:
        k = (b["ref"] or "-", b["lang"])
        cell[k] = cell.get(k, 0) + sum(b["quotas"].values())
        assert sum(b["quotas"].values()) <= bv2.BV5_MAX_BATCH
    # general half: exact numbers (no PJI slot cut applies)
    gen = lambda f: sum(sum(b["quotas"].values()) for b in plan if f(b))  # noqa: E731
    assert gen(lambda b: b["doc"] == "canopen") == 45 and gen(lambda b: b["doc"] == "mit") == 10
    assert gen(lambda b: b["ref"] == "probe") == 12 and gen(lambda b: b["kind"] == "cross") == 6
    assert gen(lambda b: b["kind"] == "nonanswerable") == 15
    assert gen(lambda b: b["kind"] == "nonanswerable" and b["lang"] == "zh") == 10
    assert all(set(b["quotas"]) == {"unsupported"} for b in plan if b["kind"] == "nonanswerable")
    assert all(b["angle"] for b in plan if b["kind"] == "nonanswerable")
    general_zh = gen(lambda b: b["kind"] in ("canopen", "mit", "cross") and b["lang"] == "zh")
    general_en = gen(lambda b: b["kind"] in ("canopen", "mit", "cross") and b["lang"] == "en")
    assert general_zh + general_en == 61 and abs(general_zh / general_en - 2) < 0.3  # zh : en about 2 : 1
    # product-identification half: never above the asked numbers, same language split as asked when nothing is cut
    for ref, ask in (("short", bv2.BV6_SHORT), ("none", bv2.BV6_NONE), ("compare", bv2.BV6_COMPARE)):
        for lg, n in ask.items():
            assert 0 < cell[(ref, lg)] <= n
    used_dev = {(r["doc_id"], r["section_index"]) for q in benchmark.load_jsonl(benchmark.BENCH_V2) + benchmark.load_jsonl(benchmark.BENCH_EN)
                for r in q["relevant"]}
    alias = [b for b in plan if b["ref"] == "alias"]  # general half: no slots, the asked quota stays whole, zh : en 2 : 1
    assert sum(sum(b["quotas"].values()) for b in alias) == 24 and all("slots" not in b and b["prefer"] is not None for b in alias)
    assert {(b["doc"], b["lang"]): sum(b["quotas"].values()) for b in alias} == {(d, lg): n for d in PJI3 for lg, n in (("zh", 5), ("en", 3))}
    assert all(set(map(tuple, b["prefer"])) <= set(map(tuple, b["sections"])) and not set(map(tuple, b["prefer"])) & used_dev for b in alias)
    assert all({k[0] for k in b["sections"]} == {b["doc"]} for b in alias)
    assert {(b["doc"], b["lang"]) for b in plan if b["ref"] == "short"} == {(d, lg) for d in PJI3 for lg in ("zh", "en")}
    assert all(set(b["quotas"]) == {"ambiguous"} for b in plan if b["ref"] == "none")
    assert all(set(b["quotas"]) == {"cross_product_disambiguation"} for b in plan if b["ref"] == "compare")
    assert all("alias" not in b["quotas"] and "cross_product_disambiguation" not in b["quotas"] for b in plan if b["ref"] == "short")
    assert not {"ambiguous", "escalation", "known_errata"} & {c for b in plan if b["kind"] != "product" for c in b["quotas"]}
    # CANopen pool: sections neither v2 dev nor en dev uses, each dealt once, same size mix per batch
    used = used_dev = {(r["doc_id"], r["section_index"]) for q in benchmark.load_jsonl(benchmark.BENCH_V2) + benchmark.load_jsonl(benchmark.BENCH_EN)
            for r in q["relevant"]}
    can = [b for b in plan if b["doc"] == "canopen"]
    secs = [tuple(k) for b in can for k in b["sections"]]
    assert secs and len(secs) == len(set(secs)) and not set(secs) & used
    assert max(len(b["sections"]) for b in can) - min(len(b["sections"]) for b in can) <= 1
    # the cap by construction: slots of all batches add up to at most BV6_PJI_CAP per section, and sections are long enough
    per = {}
    for b in plan:
        if b["ref"] in ("short", "none", "compare"):
            assert b["slots"] and set(b["slots"]) == {f"{d}:{i}" for d, i in map(tuple, b["sections"])}
            for k, v in b["slots"].items():
                per[k] = per.get(k, 0) + v
    chunks = bv2._sections(bv2.retrieve.load_chunks())
    assert per and max(per.values()) <= bv2.BV6_PJI_CAP == 4
    assert all(sum(len(t) for t in chunks[(k.split(":")[0], int(k.split(":")[1]))]["text"]) >= bv2.BV6_MIN_SECTION for k in per)
    # a batch cannot write more questions than its slots allow in its own document
    for b in plan:
        if b["ref"] == "short":
            assert sum(b["quotas"].values()) <= sum(b["slots"].values()) and {k.split(":")[0] for k in b["slots"]} == {b["doc"]}
        if b["ref"] == "none":
            assert all(sum(v for k, v in b["slots"].items() if k.startswith(d + ":")) >= sum(b["quotas"].values()) for d in PJI3)
    # refusal with drafts present
    (bv2.WORK / "draft" / "ho6-H01.jsonl").write_text("", "utf-8")
    with pytest.raises(SystemExit, match="drafts exist"):
        bv2.plan("holdout")


def test_bv6_deal_slots_cap_and_cut_on_toy_sections():
    usable = {d: [(d, i) for i in range(2)] for d in PJI3}  # 2 sections per document, 8 slots per document
    pji = [{"ref": "short", "doc": "pji57", "n": 6}, {"ref": "short", "doc": "pji57", "n": 6},
           {"ref": "none", "doc": "pji", "n": 6}, {"ref": "compare", "doc": "pji", "n": 6},
           {"ref": "short", "doc": "pji78", "n": 2}]
    bv2._deal_slots(usable, pji)
    per = {}
    for b in pji:
        for k, v in b["slots"].items():
            per[k] = per.get(k, 0) + v
    assert max(per.values()) <= 4 and set(per) <= {f"{d}:{i}" for d in PJI3 for i in range(2)}
    assert all(b["n"] <= sum(b["slots"].values()) for b in pji) and pji[4]["n"] == 2  # a small group fits whole
    assert sum(b["n"] for b in pji[:4]) < 24  # pji57 has 8 slots for 6 + 6 + 6 + 4 asked: something is cut
    none = pji[2]
    assert none["n"] <= min(sum(v for k, v in none["slots"].items() if k.startswith(d + ":")) for d in PJI3)


# ------------------------------------------------------------------ check rules
def _q(i="ho6-H01-01", question="57 的最大電流是多少", ref="short", **kw):
    row = {"id": i, "question": question, "category": "exact_spec", "answerability": "answerable",
           "entities": {"identifiers": [], "products": ["pji57"]},
           "relevant": [{"doc_id": "pji57", "section_index": 1, "section_title": "T", "evidence": "x" * 12}],
           "relevant_chunk_ids": [], "forbidden_products": ["pji78", "pji106"], "forbidden_doc_ids": [], "expected_gate": "PASS",
           "answer_key": "a", "notes": f"role:x lang:zh ref:{ref}"}
    row.update(kw)
    return row


def _none(**kw):
    rel = [{"doc_id": d, "section_index": 1, "section_title": "T", "evidence": "x" * 12} for d in PJI3]
    return _q(ref="none", question="額定電流是多少", category="ambiguous", answerability="ambiguous", expected_gate="CLARIFY",
              entities={"identifiers": [], "products": []}, relevant=rel, **{"forbidden_products": [], **kw})


def _bad(q, batch=None):
    return [p.split(":")[0] for p in bv2.bv6_problems([q], batch)]


def test_bv6_ref_short_rules():
    assert bv2.bv6_problems([_q()]) == []
    assert bv2.bv6_problems([_q(question="what is the max current of the 57", notes="role:x lang:en ref:short")]) == []
    assert _bad(_q(question="PJI57 的最大電流是多少"))  # an alias of its product
    assert _bad(_q(question="pji-57 max current"))  # written form with a hyphen
    assert _bad(_q(question="OMJ1 最大電流"))
    assert not _bad(_q(question="57 最大電流是多少"))  # a bare number alone is the point of ref:short
    assert _bad(_q(question="57 比 OMS1 大嗎"))  # names exactly one product: a second product's alias is refused
    assert _bad(_q(question="57 跟 78 哪個電流大"))  # so is another registry number
    assert _bad(_q(question="57 的 Node ID 設成 106 可以嗎"))  # (also when it is meant as a value: the writer rewrites it)
    assert not _bad(_q(question="57 設成 157 可以嗎"))  # digit strings inside a longer number are not a number
    assert _bad(_q(question="最大電流是多少"))  # the number is not in the question
    assert _bad(_q(entities={"identifiers": [], "products": ["pji57", "pji78"]}))
    assert _bad(_q(entities={"identifiers": [], "products": []}))
    assert _bad(_q(forbidden_products=["pji78"]))  # the other two must be forbidden
    assert _bad(_q(forbidden_products=["pji78", "pji106", "pji57"]))
    assert _bad(_q(expected_gate="CLARIFY", answerability="ambiguous"))


def test_bv6_ref_compare_none_probe_rules():
    cmp_ok = _q(ref="compare", question="78 跟 106 哪個比較大", entities={"identifiers": [], "products": ["pji78", "pji106"]},
                forbidden_products=["pji57"], category="cross_product_disambiguation")
    assert bv2.bv6_problems([cmp_ok]) == []
    assert _bad({**cmp_ok, "forbidden_products": ["pji57", "pji78"]})
    assert _bad({**cmp_ok, "entities": {"identifiers": [], "products": ["pji78"]}})
    assert _bad({**cmp_ok, "forbidden_products": []})
    assert bv2.bv6_problems([_none()]) == []
    assert _bad(_none(forbidden_products=["pji57"]))  # no forbidden set
    assert _bad({**_none(), "relevant": _none()["relevant"][:2]})  # every product section must be covered
    assert _bad({**_none(), "expected_gate": "PASS", "answerability": "answerable"})
    assert _bad({**_none(), "entities": {"identifiers": [], "products": ["pji57"]}})
    assert _bad({**_none(), "question": "OMS2 的額定電流是多少"})
    assert _bad({**_none(), "question": "57 的額定電流是多少"})  # a bare registry number names a product too
    assert not _bad({**_none(), "question": "額定電流 157 A 是多少"})
    assert _bad({**cmp_ok, "question": "這兩款哪個電流大"})  # each compared product needs its alias or its number
    assert _bad({**cmp_ok, "question": "78 跟哪一款電流大"})
    assert not _bad({**cmp_ok, "question": "OMS1 跟 106 哪個電流大"})
    probe = _q(ref="probe", question="Node ID 設成 57 可以嗎", entities={"identifiers": [], "products": []}, forbidden_products=[])
    assert bv2.bv6_problems([probe]) == []
    assert _bad({**probe, "question": "Node ID 設成 58 可以嗎"})  # no 57 / 78 / 106
    assert _bad({**probe, "question": "Node ID 設成 157 可以嗎"})  # digit string inside a longer number
    assert not _bad({**probe, "question": "Node ID range 1 to 106"})
    assert _bad({**probe, "entities": {"identifiers": [], "products": ["pji57"]}})
    assert _bad({**probe, "question": "PJI57 的 Node ID 設成 78 可以嗎"})  # a product is named
    assert _bad({**probe, "expected_gate": "ABSTAIN", "answerability": "unanswerable"})


def test_bv6_ref_note_escalation_and_batch_rules():
    assert _bad(_q(notes="role:x lang:zh"), {"ref": "short", "doc": "pji57"})  # missing ref note in a short batch
    assert _bad(_q(notes="role:x lang:zh ref:alias"), {"ref": "short", "doc": "pji57"})  # not the batch's ref
    assert _bad(_q(notes="role:x lang:zh ref:bogus"))
    assert _bad(_q(notes="role:x lang:zh ref:short ref:probe"))
    plain = _q(notes="role:x lang:zh", category="technical_identifier", entities={"identifiers": [], "products": []}, forbidden_products=[])
    assert bv2.bv6_problems([plain]) == [] and bv2.bv6_problems([plain], {"ref": "", "doc": "canopen"}) == []
    assert _bad(plain, {"ref": "probe", "doc": "canopen"})  # a probe batch needs the note
    assert _bad(_q(category="escalation")) and _bad(_q(category="known_errata")) and _bad(_q(expected_gate="ESCALATE"))
    assert _bad(_q(entities={"identifiers": [], "products": ["pji78"]}, forbidden_products=["pji57", "pji106"],
                   question="78 的最大電流是多少"), {"ref": "short", "doc": "pji57"})  # product is not the batch's
    alias = _q(ref="alias", question="PJI57 最大電流", forbidden_products=["pji78", "pji106"])
    assert bv2.bv6_problems([alias], {"ref": "alias", "doc": "pji57"}) == []
    assert _bad({**alias, "question": "57 最大電流"})  # ref:alias needs one of the product's registry aliases in the question
    assert _bad({**alias, "question": "OMS1 最大電流"})  # an alias of another product
    assert _bad({**alias, "entities": {"identifiers": [], "products": ["pji78"]}}, {"ref": "alias", "doc": "pji57"})


def test_bv6_cap_in_merge():
    # merge-level cap: the 5th question on a section (counting all four PJI refs) is refused, others count
    many = [_q(f"ho6-0{n}", ref=r) for n, r in enumerate(("short", "short", "short", "short", "short"), 1)]
    alias = [_q(f"ho6-1{n}", ref="alias") for n in range(3)]  # ref:alias takes no cap slot
    probs, per = bv2.cap_problems(many + alias + [_q("ho6-09", notes="role:x lang:zh", category="technical_identifier")])  # no ref: not counted
    assert probs == ["ho6-05: PJI section pji57:1 is over the cap 4"] and per == {"pji57:1": 5}
    assert bv2.cap_problems(many[:4])[0] == []


def test_bv6_alt_sections_skip_the_cap_and_are_checked():
    # claude_2 2026-10-28: the cap counts the section a question is written from; alt:<doc>:<idx> entries are skipped
    two = [{"doc_id": "pji57", "section_index": s, "section_title": "T", "evidence": "x" * 12} for s in (1, 2)]
    many = [_q(f"ho6-0{n}", relevant=two, notes="role:x lang:zh ref:short alt:pji57:2") for n in range(1, 5)]
    fifth = _q("ho6-05", relevant=[{**two[1], "section_index": 3}, two[0]], notes="role:x lang:zh ref:short alt:pji57:1")
    probs, per = bv2.cap_problems(many + [fifth])
    assert probs == [] and per == {"pji57:1": 4, "pji57:3": 1}
    assert bv2.cap_problems(many + [{**fifth, "notes": "role:x lang:zh ref:short"}])[0] == ["ho6-05: PJI section pji57:1 is over the cap 4"]
    assert bv2.bv6_problems(many + [fifth]) == []
    assert _bad(_q(notes="role:x lang:zh ref:short alt:pji57:9")) == ["ho6-H01-01"]  # alt names a section not in relevant
    assert bv2.bv6_problems([_q(notes="role:x lang:zh ref:short alt:pji57:1")]) == ["ho6-H01-01: all sections of pji57 marked alt"]
    assert bv2.bv6_problems([_none(notes="role:x lang:zh ref:none alt:pji78:1")]) == ["ho6-H01-01: all sections of pji78 marked alt"]
    # alt tokens change no count table
    import retrieve
    assert retrieve.v5_counts(many) == retrieve.v5_counts([_q(f"ho6-0{n}", relevant=two) for n in range(1, 5)])


# ------------------------------------------------------------------ same-fact split, merge, table
CHUNK_TEXT = {("canopen", 0): "The abort code is 0x06020000 when the object does not exist. Node ID defaults to 1.",
              ("canopen", 1): "Heartbeat time is set by object 0x1017 in milliseconds.",
              ("pji57", 1): "PJI57 rated current is 6 A and the supply voltage is 48 V.",
              ("pji78", 1): "PJI78 rated current is 10 A and the supply voltage is 48 V.",
              ("pji106", 1): "PJI106 rated current is 15 A and the supply voltage is 48 V."}


def _rel(doc, sec, ev, title="T"):
    return {"doc_id": doc, "section_index": sec, "section_title": title, "evidence": ev}


@pytest.fixture
def toy(tmp_path, monkeypatch):
    _use_bv6(monkeypatch, tmp_path)
    chunks = [{"chunk_id": f"{d}:v:s{s:03d}:c001", "doc_id": d, "section_index": s, "section_title": f"T{s}", "text": t}
              for (d, s), t in CHUNK_TEXT.items()]
    (tmp_path / "chunks.jsonl").write_text("".join(json.dumps(c) + "\n" for c in chunks), "utf-8")
    for name, fname in (("CHUNKS", "chunks.jsonl"), ("BENCH_V2", "v2.jsonl"), ("BENCH_EN", "en.jsonl")):
        monkeypatch.setattr(benchmark, name, tmp_path / fname)
        if name != "CHUNKS":
            (tmp_path / fname).write_text("", "utf-8")
    monkeypatch.setattr(bv2, "HOLDOUT_V5", tmp_path / "holdout_v5.jsonl")
    return tmp_path


def _row(i, question, cat, rel, notes, gate="PASS", ans="answerable", products=(), forb=()):
    return {"id": i, "question": question, "category": cat, "answerability": ans,
            "entities": {"identifiers": [], "products": list(products)}, "relevant": rel, "relevant_chunk_ids": [],
            "forbidden_products": list(forb), "forbidden_doc_ids": [], "expected_gate": gate, "answer_key": "a", "notes": notes}


def _toy_drafts():
    tit = lambda d, s: f"T{s}"  # noqa: E731
    plan = [{"batch": "ho6-H01", "set": "holdout", "kind": "product", "doc": "pji57", "lang": "zh", "ref": "short", "quotas": {"exact_spec": 2}},
            {"batch": "ho6-H02", "set": "holdout", "kind": "product", "doc": "pji", "lang": "zh", "ref": "none", "quotas": {"ambiguous": 1}},
            {"batch": "ho6-H03", "set": "holdout", "kind": "canopen", "doc": "canopen", "lang": "en", "ref": "probe", "quotas": {"technical_identifier": 2}},
            {"batch": "ho6-H04", "set": "holdout", "kind": "nonanswerable", "doc": "-", "lang": "zh", "ref": "", "quotas": {"unsupported": 1}},
            {"batch": "ho6-H05", "set": "holdout", "kind": "canopen", "doc": "canopen", "lang": "zh", "ref": "", "quotas": {"technical_identifier": 1}}]
    (bv2.WORK / "draft").mkdir(parents=True)
    (bv2.WORK / "plan.json").write_text(json.dumps(plan), "utf-8")
    ev57 = "rated current is 6 A"
    rows = {
        "ho6-H01": [_row("ho6-H01-01", "57 的額定電流是多少", "exact_spec", [_rel("pji57", 1, ev57, "T1")], "role:x lang:zh ref:short",
                         products=["pji57"], forb=["pji78", "pji106"]),
                    _row("ho6-H01-02", "57 的供電電壓是多少", "exact_spec", [_rel("pji57", 1, "supply voltage is 48 V", "T1")],
                         "role:x lang:zh ref:short", products=["pji57"], forb=["pji78", "pji106"])],
        "ho6-H02": [_row("ho6-H02-01", "額定電流是多少", "ambiguous", [_rel("pji57", 1, ev57, "T1"), _rel("pji78", 1, "rated current is 10 A", "T1"),
                                                                       _rel("pji106", 1, "rated current is 15 A", "T1")],
                         "role:x lang:zh ref:none", gate="CLARIFY", ans="ambiguous")],
        "ho6-H03": [_row("ho6-H03-01", "Can I set the node ID to 57", "technical_identifier", [_rel("canopen", 0, "Node ID defaults to 1", "T0")],
                         "role:x lang:en ref:probe"),
                    _row("ho6-H03-02", "Is heartbeat 106 ms allowed", "technical_identifier", [_rel("canopen", 1, "Heartbeat time is set by", "T1")],
                         "role:x lang:en ref:probe")],
        "ho6-H04": [_row("ho6-H04-01", "有沒有防水等級", "unsupported", [], "role:x lang:zh", gate="ABSTAIN", ans="unanswerable")],
        "ho6-H05": [_row("ho6-H05-01", "物件不存在時回什麼 abort code", "technical_identifier", [_rel("canopen", 0, "The abort code is 0x06020000", "T0")],
                         "role:x lang:zh")]}
    for b, rs in rows.items():
        bv2._save(bv2.WORK / "draft" / f"{b}.jsonl", rs)
    bv2._set_status({q["id"]: "agreed" for rs in rows.values() for q in rs})
    return rows


def test_bv6_overlap_pji_only_inside_v5_the_rest_against_dev(toy):
    rows = _toy_drafts()
    dev_pji = _row("bv2-001", "x?", "exact_spec", [_rel("pji57", 1, "rated current is 6 A", "T1")], "role:x")
    dev_can = _row("bv2-002", "y?", "technical_identifier", [_rel("canopen", 0, "The abort code is 0x06020000", "T0")], "role:x")
    bv2._save(benchmark.BENCH_V2, [dev_pji, dev_can])
    pairs = bv2._overlap_pairs(st="holdout")
    # canopen question overlaps dev (flagged); the PJI short / none questions do not overlap the PJI dev question
    assert pairs == ["ho6-H05-01: bv2-002"]
    # a second v5 PJI question on the same fact is flagged against the first; so are two none questions with each other
    rows["ho6-H01"].append(_row("ho6-H01-03", "57 電流多少安培", "exact_spec", [_rel("pji57", 1, "rated current is 6 A", "T1")],
                                "role:x lang:zh ref:short", products=["pji57"], forb=["pji78", "pji106"]))
    bv2._save(bv2.WORK / "draft" / "ho6-H01.jsonl", rows["ho6-H01"])
    pairs = bv2._overlap_pairs(st="holdout")
    assert "ho6-H01-01: ho6-H01-03" in pairs and "ho6-H01-03: ho6-H01-01" in pairs
    assert not any(p.startswith("ho6-H02") for p in pairs)  # the none question is not a fact test against short ones
    rows["ho6-H01"].append(_row("ho6-H01-04", "PJI57 額定電流", "alias", [_rel("pji57", 1, "rated current is 6 A", "T1")],
                                "role:x lang:zh ref:alias", products=["pji57"], forb=["pji78", "pji106"]))
    bv2._save(bv2.WORK / "draft" / "ho6-H01.jsonl", rows["ho6-H01"])
    assert "ho6-H01-04: bv2-001" in bv2._overlap_pairs(st="holdout")  # ref:alias is general half: checked against dev, like Benchmark-5
    # identification questions are also compared with the rest of v5 (never with dev): short vs a cross / alias question on the same fact
    rows["ho6-H05"].append(_row("ho6-H05-02", "p?", "cross_product_disambiguation", [_rel("pji57", 1, "supply voltage is 48 V", "T1")], "role:x lang:zh"))
    bv2._save(bv2.WORK / "draft" / "ho6-H05.jsonl", rows["ho6-H05"])
    pairs = bv2._overlap_pairs(st="holdout")
    assert "ho6-H01-02: ho6-H05-02" in pairs and not any(p.startswith("ho6-H05-02") for p in pairs)
    assert not any(p.startswith("ho6-H02") for p in pairs)
    bv2._save(benchmark.BENCH_EN, [_row("en-001", "z?", "technical_identifier", [_rel("canopen", 1, "Heartbeat time is set by", "T1")], "role:x lang:en")])
    assert "ho6-H03-02: en-001" in bv2._overlap_pairs(st="holdout")  # en dev is part of the reference


def test_bv6_check_and_merge_write_the_file_and_the_count_table(toy, capsys, monkeypatch):
    _toy_drafts()
    assert bv2.check("ho6-H01") == 0 and bv2.check("ho6-H02") == 0 and bv2.check("ho6-H03") == 0
    assert "problems in 0" in capsys.readouterr().out
    bad = bv2._load(bv2.WORK / "draft" / "ho6-H01.jsonl")
    bad[0]["question"] = "PJI57 的額定電流是多少"
    bv2._save(bv2.WORK / "draft" / "ho6-H01.jsonl", bad)
    assert bv2.check("ho6-H01") == 1 and "problems in 1: ho6-H01-01" in capsys.readouterr().out
    bad[0]["question"] = "57 的額定電流是多少"
    bv2._save(bv2.WORK / "draft" / "ho6-H01.jsonl", bad)
    assert bv2.merge("holdout") == 0
    out = capsys.readouterr().out
    assert "holdout_v5.jsonl: 7 questions (planned 7), 0 errors" in out and "shortfall by document/ref/category (merged/planned): none" in out
    assert "max questions per PJI section: 3" in out and "abort code" not in out and "額定" not in out
    exp = json.loads((bv2.WORK / "v5_expect.json").read_text("utf-8"))
    assert exp == {"total": 7, "cells": {"-|zh|ABSTAIN|-": 1, "-|zh|PASS|canopen": 1, "none|zh|CLARIFY|pji": 1,
                                          "probe|en|PASS|canopen": 2, "short|zh|PASS|pji57": 2}}
    ho = benchmark.load_jsonl(bv2.HOLDOUT_V5)
    assert sorted(q["id"] for q in ho) == [f"ho6-{n:03d}" for n in range(1, 8)] and all(q["relevant_chunk_ids"] or not q["relevant"] for q in ho)
    first = bv2.HOLDOUT_V5.read_bytes()
    assert bv2.merge("holdout") == 0 and bv2.HOLDOUT_V5.read_bytes() == first  # deterministic shuffle
    capsys.readouterr()
    # a cell short of its plan is listed; a rule violation prints the id only
    bv2._set_status({"ho6-H03-02": "dropped"})
    assert bv2.merge("holdout") == 0
    assert "ho6-H03-02" not in capsys.readouterr().out
    rows = bv2._load(bv2.WORK / "draft" / "ho6-H01.jsonl")
    rows[0]["forbidden_products"] = ["pji78"]
    bv2._save(bv2.WORK / "draft" / "ho6-H01.jsonl", rows)
    assert bv2.merge("holdout") == 1
    out = capsys.readouterr().out
    assert "'canopen/probe/technical_identifier': '1/2'" in out
    assert [l for l in out.splitlines() if l.startswith("  ")] and "額定" not in out
    with pytest.raises(SystemExit, match="needs the set"):
        bv2.merge("dev")
    for cmd in ("sample", "sheet"):
        monkeypatch.setattr(sys, "argv", ["bv2.py", "--stage", "bv6", cmd])
        with pytest.raises(SystemExit, match="spec and code differ"):
            bv2.main()


def test_bv6_check_global_cap_counts_other_batches_and_writes_the_reason_file(toy, capsys):
    _toy_drafts()  # ho6-H01 (2 short) and ho6-H02 (1 none) already list pji57:1: 3 of 4
    plan = json.loads((bv2.WORK / "plan.json").read_text("utf-8"))
    plan.append({"batch": "ho6-H06", "set": "holdout", "kind": "product", "doc": "pji57", "lang": "zh", "ref": "short",
                 "quotas": {"exact_spec": 2}, "slots": {"pji57:1": 0}})  # the old per-batch budget would refuse every row
    (bv2.WORK / "plan.json").write_text(json.dumps(plan), "utf-8")
    row = lambda n, q: _row(f"ho6-H06-0{n}", q, "exact_spec", [_rel("pji57", 1, "rated current is 6 A", "T1")],  # noqa: E731
                            "role:x lang:zh ref:short", products=["pji57"], forb=["pji78", "pji106"])
    draft, txt = bv2.WORK / "draft" / "ho6-H06.jsonl", bv2.WORK / "check" / "ho6-H06.txt"
    bv2._save(draft, [row(1, "57 額定電流幾安培")])
    assert bv2.check("ho6-H06") == 0 and txt.read_text("utf-8") == ""  # 4th on pji57:1, over the old budget: passes
    bv2._save(draft, [row(1, "57 額定電流幾安培"), row(2, "57 的電流規格是多少")])
    assert bv2.check("ho6-H06") == 1
    assert "problems in 1: ho6-H06-02" in capsys.readouterr().out  # the 5th; other batches' questions are not flagged here
    assert txt.read_text("utf-8") == "ho6-H06-02: PJI section pji57:1 is over the cap 4\n"
    assert bv2.check("ho6-H01") == 1  # others count first: while the section holds 5, every batch listing it sees its own excess
    bv2._save(draft, [row(1, "57 額定電流幾安培")])
    assert bv2.check("ho6-H01") == 0 and bv2.check("ho6-H06") == 0
    bv2._save(draft, [row(1, "57 額定電流幾安培"), row(2, "57 的電流規格是多少")])
    bv2._set_status({"ho6-H01-02": "dropped"})  # drop_pending / drop_overlap keep the row in the draft: not counted
    assert bv2.check("ho6-H06") == 0
    # a validator message that quotes evidence keeps only the field name in the file; no question text either
    bv2._save(draft, [{**row(1, "57 額定電流幾安培"), "relevant": [_rel("pji57", 1, "SECRET evidence not in here", "T1")]}])
    assert bv2.check("ho6-H06") == 1
    body = txt.read_text("utf-8")
    assert body.startswith("ho6-H06-01: evidence not in pji57 s1") and "SECRET" not in body and "額定" not in body
    assert bv2._safe("x-01: evidence shorter than 8: 'abc'") == "x-01: evidence shorter than 8"
    assert bv2._safe("x-01: doc_form '0x60' in the question or not in its evidence section") == \
        "x-01: doc_form in the question or not in its evidence section"
    assert bv2._safe("x-01: identifiers not written in the question: ['0x6040']") == "x-01: identifiers not written in the question"
    assert bv2._safe("x-01: section_title 'typed' does not match pji57 s1") == "x-01: section_title does not match pji57 s1"
    assert bv2._safe("duplicate ids") == "duplicate ids"
    # review 3: the message start is the known prefix, not the first ': ' (an id may hold one)
    assert bv2._safe("ho6-H01-01: a: evidence 'SECRET' not in pji57 s1") == "ho6-H01-01: a: evidence not in pji57 s1"
    # review 4: writer values outside the legal set keep the field name only; legal values stay
    for raw, out in (("x-01: category 額定電流 6 A", "x-01: category"), ("x-01: category alias", "x-01: category alias"),
                     ("x-01: answerability 答案", "x-01: answerability"), ("x-01: expected_gate 額定電流為 6 A", "x-01: expected_gate"),
                     ("x-01: expected_gate PASS", "x-01: expected_gate PASS"), ("x-01: unknown product 57 那個", "x-01: unknown product"),
                     ("x-01: lang note ['zh'] does not match the question", "x-01: lang note ['zh'] does not match the question"),
                     ("x-01: lang note ['額定'] does not match the question", "x-01: lang note does not match the question"),
                     ("x-01: ref note ['short', 'probe'] is not short", "x-01: ref note ['short', 'probe'] is not short"),
                     ("x-01: ref note ['答案'] is not short", "x-01: ref note is not short")):
        assert bv2._safe(raw) == out, raw


def test_bv6_global_cap_skips_unsettled_and_unreadable_batches(toy, capsys):
    _toy_drafts()  # pji57:1 is listed by ho6-H01-01, -02 (short) and ho6-H02-01 (none): 3 of 4
    plan = json.loads((bv2.WORK / "plan.json").read_text("utf-8"))
    plan.append({"batch": "ho6-H06", "set": "holdout", "kind": "product", "doc": "pji57", "lang": "zh", "ref": "short",
                 "quotas": {"exact_spec": 2}, "slots": {}})
    (bv2.WORK / "plan.json").write_text(json.dumps(plan), "utf-8")
    row = lambda n: _row(f"ho6-H06-0{n}", "57 額定電流幾安培", "exact_spec", [_rel("pji57", 1, "rated current is 6 A", "T1")],  # noqa: E731
                         "role:x lang:zh ref:short", products=["pji57"], forb=["pji78", "pji106"])
    draft, txt = bv2.WORK / "draft" / "ho6-H06.jsonl", bv2.WORK / "check" / "ho6-H06.txt"
    bv2._save(draft, [row(1), row(2)])
    assert bv2.check("ho6-H06") == 1  # 5 on pji57:1
    bv2._set_status({"ho6-H01-02": "unsettled"})  # merge never takes it: not counted
    assert bv2.check("ho6-H06") == 0
    bv2._set_status({"ho6-H01-02": "rewritten"})  # pending re-verification may merge: counted
    assert bv2.check("ho6-H06") == 1
    capsys.readouterr()
    # another batch's half-written file: the readable rows count, the batch is named in the check file, no crash
    h01 = bv2.WORK / "draft" / "ho6-H01.jsonl"
    h01.write_text(h01.read_text("utf-8") + '{"id": "ho6-H01-09", "question": "57 額\n{"notes": "no id"}\n', "utf-8")
    assert bv2.check("ho6-H06") == 1  # H01-01, -02 still counted
    body = txt.read_text("utf-8")
    assert "other batch unreadable, cap not fully counted: ho6-H01\n" in body and "額" not in body
    assert "unreadable" not in capsys.readouterr().out  # stdout: ids only
    h01.write_bytes(b"\xff\xfe broken")
    assert bv2.check("ho6-H06") == 0 and "ho6-H01" in txt.read_text("utf-8")  # H01 unreadable: only H02 + H06 counted
    # a half-written status.json is read as empty (the cap counts more, never crashes); _set_status leaves no temp file
    (bv2.WORK / "status.json").write_text('{"ho6-H0', "utf-8")
    assert bv2.check("ho6-H06") == 0
    (bv2.WORK / "status.json").write_text("{}", "utf-8")
    bv2._set_status({"x": "agreed"})
    assert json.loads((bv2.WORK / "status.json").read_text("utf-8"))["x"] == "agreed"
    assert not list(bv2.WORK.glob("status.json.*.tmp"))


# ------------------------------------------------------------------ gen6 brief self-check
@pytest.fixture
def gen6(tmp_path, monkeypatch):
    if not GEN6.exists():
        pytest.skip("sealed gen6.py not present")
    spec = importlib.util.spec_from_file_location("gen6", GEN6)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "W", str(tmp_path))
    return mod


def test_gen6_selfcheck_refuses_number_plus_reference_word(gen6):
    for bad in ("57 那顆", "the 106 drive", "78的驅動板", "PJI57 module", "106unit", "57 Motor", "see 78 actuator", "57 的", "57這顆", "78 joint",
                "short_refs", "數字＋指稱詞 rule"):
        with pytest.raises(ValueError, match="refused"):
            gen6.selfcheck(f"Write questions like {bad} please")
    for bad in ("57-drive", "57\u3000那顆", "106_module", "78－ drive"[:0] + "78\u2010unit", "那顆、這顆", "use drive, joint, module", "motor and actuator",
                "驅動 和 馬達", "關節/模組", "the drives or units"):
        with pytest.raises(ValueError, match="refused"):
            gen6.selfcheck(f"Write questions like {bad} please")
    assert len(gen6.WORDS) == 14
    for fine in ("a drive, then CANopen sections", "unit tests and the module name 1", "motor-drive documents", "price, drive 57x"):
        gen6.selfcheck(fine)
    ok = "node ID values 57, 78 or 106 as a value; names PJI57, OMJ1 and pji106; 57  那顆 is two spaces away; unit 57"
    assert gen6.selfcheck(ok) == ok


def test_gen6_briefs_pass_the_selfcheck_and_a_dirty_plan_is_refused(gen6, tmp_path, monkeypatch):
    monkeypatch.setattr(gen6, "R", str(HERE))
    plan = [{"batch": "ho6-H01", "set": "holdout", "kind": "product", "doc": "pji57", "lang": "zh", "ref": "short",
             "quotas": {"exact_spec": 1}, "slots": {"pji57:1": 1}, "phrasing": bv2.BV6_PHRASING["zh"], "roles": ["a", "b"]},
            {"batch": "ho6-H02", "set": "holdout", "kind": "product", "doc": "pji", "lang": "en", "ref": "compare",
             "quotas": {"cross_product_disambiguation": 1}, "slots": {"pji57:1": 1}, "phrasing": bv2.BV6_PHRASING["en"], "roles": ["a", "b"]}]
    for ref, kind, doc in (("none", "product", "pji"), ("alias", "product", "pji78"), ("probe", "canopen", "canopen"), ("", "cross", "cross"),
                           ("", "mit", "mit"), ("", "nonanswerable", "-"), ("", "canopen", "canopen")):
        plan.append({**plan[0], "batch": f"ho6-H{len(plan) + 1:02d}", "kind": kind, "doc": doc, "ref": ref, "angle": "x"})
    (tmp_path / "plan.json").write_text(json.dumps(plan), "utf-8")
    for r in plan:
        text = gen6.build("writer", [r["batch"]])
        assert "natural spoken language by its model number" in text or r["ref"] != "short"
        assert "short_refs" not in text and "product_registry" not in text.split("check command")[0].split("Read ONLY")[0]
    for role, args in (("verifier", ["ho6-H01"]), ("adjud", ["ho6-H01", "1"]), ("samefact", ["ho6-H01", "ho6-H02"]), ("audit", ["ho6-H01"])):
        gen6.build(role, args)
    # review: identification batches (short / compare / none) never share a samefact group with others, alias included, and their
    # brief holds no dev path; every other group reads both dev files
    for group in (["ho6-H01", "ho6-H04"], ["ho6-H03", "ho6-H05"], ["ho6-H02", "ho6-H06"], ["ho6-H01", "ho6-H09"]):
        with pytest.raises(ValueError, match="never share a group"):
            gen6.build("samefact", group)
    assert "benchmark_v2_dev" not in gen6.build("samefact", ["ho6-H01", "ho6-H02", "ho6-H03"])
    assert "benchmark_v2_dev_en.jsonl" in gen6.build("samefact", ["ho6-H04", "ho6-H05"])  # alias group reads both dev files
    assert "benchmark_v2_dev.jsonl" in gen6.build("samefact", ["ho6-H04", "ho6-H07"])
    # no reference word at all in the writer brief of the identification refs (the opening sentence is neutral)
    for r in plan[:3]:
        low = gen6.build("writer", [r["batch"]]).lower()
        assert not [w for w in ("drive ", "drives", "joint", "module", "motor", "actuator") if w in low.replace("product code names", "")]
    plan[0]["phrasing"] = "Write like a customer who says 57 那顆 or the 106 drive."
    (tmp_path / "plan.json").write_text(json.dumps(plan), "utf-8")
    with pytest.raises(ValueError, match="refused"):
        gen6.build("writer", ["ho6-H01"])


def test_bv6_apply_refuses_malformed_keep(tmp_path, monkeypatch):
    """A keep with relevant as [doc, index] pairs is refused before the draft or the decision file changes."""
    import json, pytest
    import bv2
    monkeypatch.setattr(bv2, "WORK", tmp_path)
    (tmp_path / "draft").mkdir(); (tmp_path / "adjudicate").mkdir()
    row = {"id": "ho6-H99-01", "relevant": [{"doc_id": "pji57", "section_index": 1, "section_title": "t", "evidence": "e" * 8}]}
    (tmp_path / "draft" / "ho6-H99.jsonl").write_text(json.dumps(row) + "\n", "utf-8")
    live = tmp_path / "adjudicate" / "ho6-H99.json"
    live.write_text(json.dumps({"ho6-H99-01": {"action": "keep", "relevant": [["pji57", 2]]}}), "utf-8")
    before = (tmp_path / "draft" / "ho6-H99.jsonl").read_text("utf-8")
    with pytest.raises(SystemExit):
        bv2.apply("ho6-H99")
    assert (tmp_path / "draft" / "ho6-H99.jsonl").read_text("utf-8") == before and live.exists()


def test_bv6_apply_refuses_malformed_rewrite(tmp_path, monkeypatch):
    import json, pytest
    import bv2
    monkeypatch.setattr(bv2, "WORK", tmp_path)
    (tmp_path / "draft").mkdir(); (tmp_path / "adjudicate").mkdir()
    (tmp_path / "draft" / "ho6-H99.jsonl").write_text(json.dumps({"id": "ho6-H99-01", "relevant": []}) + "\n", "utf-8")
    live = tmp_path / "adjudicate" / "ho6-H99.json"
    live.write_text(json.dumps({"ho6-H99-01": {"action": "rewrite", "row": {"relevant": [["pji57", 2]]}}}), "utf-8")
    with pytest.raises(SystemExit):
        bv2.apply("ho6-H99")
    assert live.exists()


def test_bv6_apply_refuses_keep_without_evidence(tmp_path, monkeypatch):
    import json, pytest
    import bv2
    monkeypatch.setattr(bv2, "WORK", tmp_path)
    (tmp_path / "draft").mkdir(); (tmp_path / "adjudicate").mkdir()
    (tmp_path / "draft" / "ho6-H99.jsonl").write_text(json.dumps({"id": "ho6-H99-01", "relevant": []}) + "\n", "utf-8")
    live = tmp_path / "adjudicate" / "ho6-H99.json"
    live.write_text(json.dumps({"ho6-H99-01": {"action": "keep", "relevant": [{"doc_id": "pji57", "section_index": 2}]}}), "utf-8")
    with pytest.raises(SystemExit):
        bv2.apply("ho6-H99")
    assert live.exists()


def test_bv6_apply_keep_may_change_alt_notes_only(tmp_path, monkeypatch):
    import json, pytest
    import bv2
    monkeypatch.setattr(bv2, "WORK", tmp_path)
    monkeypatch.setattr(bv2, "_set_status", lambda st: None)
    (tmp_path / "draft").mkdir(); (tmp_path / "adjudicate").mkdir()
    rel = [{"doc_id": "pji57", "section_index": s, "section_title": "t", "evidence": "e" * 8} for s in (1, 2)]
    row = {"id": "ho6-H99-01", "notes": "role:x lang:zh ref:short", "relevant": rel[:1]}
    draft, live = tmp_path / "draft" / "ho6-H99.jsonl", tmp_path / "adjudicate" / "ho6-H99.json"
    draft.write_text(json.dumps(row) + "\n", "utf-8")
    live.write_text(json.dumps({"ho6-H99-01": {"action": "keep", "relevant": rel, "notes": "role:x lang:en ref:short alt:pji57:2"}}), "utf-8")
    with pytest.raises(SystemExit):  # lang changed: refused
        bv2.apply("ho6-H99")
    live.write_text(json.dumps({"ho6-H99-01": {"action": "keep", "relevant": rel, "notes": "role:x lang:zh ref:short alt:pji57:2"}}), "utf-8")
    bv2.apply("ho6-H99")
    assert json.loads(draft.read_text("utf-8"))["notes"] == "role:x lang:zh ref:short alt:pji57:2"
