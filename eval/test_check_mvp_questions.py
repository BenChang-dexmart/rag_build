import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import check_mvp_questions as c

DEV = {"doc_id": "dev-ss", "page": 1, "text": "最大連續輸出電流 25 A (單路)"}
M1 = {"doc_id": "m1-ss", "page": 1, "text": "STO 功能(Safe torque off)"}


def row(i, **kw):
    r = dict(id=f"q3t-{i:03d}", lang="zh", question=f"測試問題{i}", product="dev", category="value", expected_gate="PASS",
             answer_key="25 A", evidence=[DEV], conflict=None, abstain_terms=[], notes="")
    r.update(kw)
    return r


def run(tmp_path, capsys, *rows):
    f = tmp_path / "b.jsonl"
    f.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    rc = c.main([str(f), "--quiet"])
    return rc, capsys.readouterr().out


def test_good_value(tmp_path, capsys):
    rc, out = run(tmp_path, capsys, row(1))
    assert rc == 0 and out.strip().endswith("1 rows, 0 problems -> PASS")


def test_not_verbatim_and_wrong_page(tmp_path, capsys):
    rc, out = run(tmp_path, capsys, row(1, evidence=[dict(DEV, text="最大連續輸出電流 99 A (單路)")]))
    assert rc == 1 and "NOT_VERBATIM dev-ss p1" in out
    rc, out = run(tmp_path, capsys, row(2, evidence=[dict(DEV, page=2)]))
    assert rc == 1 and "NOT_VERBATIM dev-ss p2" in out


def test_clarify_single_product(tmp_path, capsys):
    ok = row(1, product=None, category="clarify", expected_gate="CLARIFY", evidence=[DEV, M1])
    assert run(tmp_path, capsys, ok)[0] == 0
    rc, out = run(tmp_path, capsys, dict(ok, id="q3t-002", question="另一題", evidence=[DEV, dict(DEV, page=2, text="B+ 主電源輸入 (TB1)")]))
    assert rc == 1 and "CLARIFY_NEEDS_2_PRODUCTS" in out


def test_abstain_hit(tmp_path, capsys):
    ab = dict(lang="en", category="abstain", expected_gate="ABSTAIN", product="oms1", evidence=[])
    rc, out = run(tmp_path, capsys, row(1, question="What is zzqq?", abstain_terms=["zzqq", "yyxx"], **ab))
    assert rc == 0
    rc, out = run(tmp_path, capsys, row(2, question="What is it?", abstain_terms=["zzqq", "PRODUCT summary"], **ab))
    assert rc == 1 and "ABSTAIN_HIT term#2 n=" in out


def test_conflicts(tmp_path, capsys):
    cid = "C3-bvp-com-03"
    item, pair, zp, ep = c.conflicts()[cid]
    assert pair == "bvp-com" and zp == [5, 8] and ep == [4, 7] and "FC 03h" in item
    zh = {"doc_id": "bvp-com-zh", "page": 5, "text": "讀取器存器資料(最多 32 筆)"}
    en = {"doc_id": "bvp-com-en", "page": 4, "text": "Read from holding registers (1 to 16)."}
    good = row(1, product="bvp", evidence=[zh, en], conflict=cid)
    assert run(tmp_path, capsys, good)[0] == 0
    rc, out = run(tmp_path, capsys, dict(good, id="q3t-002", question="x2 題", conflict="C3-bvp-com-99"))
    assert rc == 1 and "BAD_CONFLICT" in out
    rc, out = run(tmp_path, capsys, dict(good, id="q3t-003", question="x3 題", evidence=[zh]))
    assert rc == 1 and "CONFLICT_NO_EN_EVIDENCE" in out


def test_conflict_count():
    assert len(c.conflicts()) == 76  # CONFIRM.md C3 rows after Corpus-Update-1 and R5/R6 (38af7cb, 2026-11-23; was 81)


def test_markup_in_evidence_fails(tmp_path, capsys):
    """Heading markers in evidence are rewritten by corpus_v3/build.py, so no chunk holds them."""
    rc, out = run(tmp_path, capsys, row(1, evidence=[dict(DEV, text="### " + DEV["text"])]))
    assert rc == 1 and "MARKUP dev-ss p1" in out
