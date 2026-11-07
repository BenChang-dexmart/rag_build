"""Offline Fact-4 tooling tests. Mutating tests use temporary source fixtures only."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from eval.fact4 import dim_questions, dim_rows, merge_labels, worklist

ROOT = dim_rows.ROOT
spec = importlib.util.spec_from_file_location("verify_fact4", ROOT / "corpus_v3/verify.py")
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


def fig_table(rows, *, doc="sample-en", fig="p2-f1", header="| Dimension | Value |", kind="dimension"):
    return (f"<!-- page 2 -->\n<!-- fig doc_id={doc} page=2 id={fig} kind={kind} -->\n"
            f"[圖] Drawing\n{header}\n|---|---|\n" + "".join(f"| {a} | {b} |\n" for a, b in rows)
            + "<!-- /fig -->\n")


@pytest.mark.parametrize("header", ["| Dimension | Value |", "|尺寸|值|"])
def test_parser_rows_and_whitespace(header):
    text = fig_table([("  ", "Ø 6.00 ±0.20"), ("A", "1.20"), ("[判讀] 全寬", "4")], header=header)
    ts = dim_rows.parse_tables(text, "sample-en")
    assert dim_rows.summarize(ts)["unlabelled"] == 1
    assert [r["row"] for r in ts[0]["rows"]] == [1, 2, 3]
    assert ts[0]["rows"][0]["value"] == "Ø 6.00 ±0.20"


def test_parser_ignores_nonfig_and_other_headers():
    text = "| Dimension | Value |\n|---|---|\n| | 99 |\n"
    text += fig_table([("", "4")], header="| Pin | Value |")
    assert dim_rows.parse_tables(text, "sample-en") == []


def test_parser_multiple_tables_in_figure():
    text = fig_table([("", "1")]).replace("<!-- /fig -->", "\n|尺寸|值|\n|---|---|\n| | 2 |\n<!-- /fig -->")
    ts = dim_rows.parse_tables(text, "sample-en")
    assert [r["row"] for t in ts for r in t["rows"]] == [1, 2]


@pytest.mark.parametrize("bad", ["|---|---|", "| bad | 3 | extra |"])
def test_parser_rejects_bad_data(bad):
    text = fig_table([("", "3")]).replace("|  | 3 |", bad)
    with pytest.raises(ValueError):
        dim_rows.parse_tables(text, "sample-en")


def test_index_counts_repeated_tables_and_page_ranges(tmp_path):
    path = tmp_path / "chunks.jsonl"
    text = "|Dimension|Value|\n|---|---|\n| | 2 |\n"
    path.write_text(json.dumps({"doc_id": "x", "chunk_id": "x:1", "pages": [2, 4], "text": text + "\n" + text}))
    ts = dim_rows.index_tables(path)
    assert dim_rows.summarize(ts) == {"tables": 2, "rows": 2, "unlabelled": 2, "chunks": 1,
                                           "pages": 3, "page_ranges": 1,
                                           "per_doc": {"x": {"tables": 2, "rows": 2, "unlabelled": 2}}}


def test_questions_match_doc_and_page_once_only(tmp_path):
    path = tmp_path / "qs.jsonl"
    qs = [{"id": "a", "question": "DO NOT PRINT", "evidence": [{"doc_id": "x", "page": 2}] * 2},
          {"id": "b", "evidence": [{"doc_id": "y", "page": 2}]}, {"id": "c", "evidence": []}]
    path.write_text("\n".join(json.dumps(q) for q in qs))
    assert dim_questions.count_questions(path, {("x", 2)}) == {"ids": ["a"], "count": 1, "total": 3}


def test_questions_duplicate_ids_fail(tmp_path):
    path = tmp_path / "qs.jsonl"
    path.write_text('{"id":"a"}\n{"id":"a"}\n')
    with pytest.raises(ValueError, match="duplicate"):
        dim_questions.count_questions(path, set())


def test_questions_missing_evidence_fails_with_count_and_no_text(tmp_path):
    path = tmp_path / "qs.jsonl"
    path.write_text('\n'.join(json.dumps(q) for q in (
        {"id": "a", "question": "PRIVATE_QUESTION"},
        {"id": "b", "evidence": []}, {"id": "c"})))
    with pytest.raises(ValueError, match="2 question rows missing evidence"):
        dim_questions.count_questions(path, set())
    chunks = tmp_path / "chunks.jsonl"
    chunks.write_text("")
    result = subprocess.run([sys.executable, str(ROOT / "eval/fact4/dim_questions.py"),
                             str(path), "--chunks", str(chunks)], capture_output=True, text=True)
    assert result.returncode != 0
    assert "2 question rows missing evidence" in result.stderr
    assert not result.stdout
    assert "PRIVATE_QUESTION" not in result.stderr


def test_dev_ids_cli():
    result = subprocess.run([sys.executable, str(ROOT / "eval/fact4/dim_questions.py"),
                             str(ROOT / "eval/mvp3_dev.jsonl")], check=True, capture_output=True, text=True)
    assert json.loads(result.stdout) == {"ids": ["mvp3-064", "mvp3-095", "mvp3-139", "mvp3-148"],
                                         "count": 4, "total": 150}


def test_current_corpus_counts():
    src, idx = [dim_rows.summarize(ts) for ts in (dim_rows.source_tables(), dim_rows.index_tables())]
    assert (src["tables"], src["rows"], src["unlabelled"]) == (55, 404, 391)
    assert (idx["chunks"], idx["tables"], idx["rows"], idx["unlabelled"]) == (32, 56, 413, 400)


@pytest.fixture
def inputs(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    path = src / "sample-en.md"
    path.write_text(fig_table([("", "Ø 6.00 ±0.20"), ("", "7 max."), ("", "8"), ("A1", "9")]))
    docs = tmp_path / "docs.json"
    docs.write_text(json.dumps({"docs": {"sample-en": {"language": "en", "source_pdf": "manual.pdf"}}}))
    return src, path, docs


def reads(tmp_path, labels1, labels2):
    paths = []
    for i, labels in enumerate((labels1, labels2), 1):
        path = tmp_path / f"read{i}.json"
        path.write_text(json.dumps([{"doc": "sample-en", "fig": "p2-f1", "row": row, "label": label}
                                    for row, label in labels.items()]))
        paths.append(path)
    return paths


def test_merge_dry_run_apply_idempotence(inputs, tmp_path):
    src, path, docs = inputs
    before = path.read_bytes()
    a, b = reads(tmp_path, {1: "hole diameter", 2: "overall width", 3: None, 4: "overall depth"},
                {1: "hole diameter", 2: "overall height", 3: None, 4: "overall depth"})
    expected = {"agree12": 1, "tiebreak": 0, "empty": 2}
    assert merge_labels.merge(a, b, src=src, docs_file=docs) == expected
    assert path.read_bytes() == before
    assert merge_labels.merge(a, b, src=src, docs_file=docs, write=True) == expected
    assert "| [判讀] hole diameter | Ø 6.00 ±0.20 |" in path.read_text()
    assert "| A1 | 9 |" in path.read_text()  # printed labels preserved
    assert dim_rows.NUMBER.findall(before.decode()) == dim_rows.NUMBER.findall(path.read_text())
    after = path.read_bytes()
    assert merge_labels.merge(a, b, src=src, docs_file=docs, write=True) == expected
    assert path.read_bytes() == after


def test_merge_missing_or_null_clears_previous_inference(inputs, tmp_path):
    src, path, docs = inputs
    path.write_text(path.read_text().replace("|  | Ø", "| [判讀] hole diameter | Ø"))
    a, b = reads(tmp_path, {1: "hole diameter"}, {})
    assert merge_labels.merge(a, b, src=src, docs_file=docs, write=True) == {"agree12": 0, "tiebreak": 0, "empty": 3}
    assert "[判讀]" not in path.read_text()


@pytest.mark.parametrize("change", ["vocab", "language", "number", "unknown", "duplicate", "extra", "bool"])
def test_merge_invalid_inputs_never_write(inputs, tmp_path, change):
    src, path, docs = inputs
    a, b = reads(tmp_path, {1: "hole diameter"}, {1: "hole diameter"})
    records = json.loads(b.read_text())
    if change in ("vocab", "language", "number"):
        records[0]["label"] = {"vocab": "guess", "language": "孔徑", "number": "hole diameter 6"}[change]
    elif change == "unknown":
        records[0]["row"] = 999
    elif change == "duplicate":
        records *= 2
    elif change == "extra":
        records[0]["value"] = "6"
    elif change == "bool":
        records[0]["row"] = True
    b.write_text(json.dumps(records))
    before = path.read_bytes()
    with pytest.raises(ValueError):
        merge_labels.merge(a, b, src=src, docs_file=docs, write=True)
    assert path.read_bytes() == before


def test_merge_number_assertion_per_row(inputs, tmp_path):
    src, path, docs = inputs
    a, b = reads(tmp_path, {1: "hole diameter"}, {1: "hole diameter"})
    before = path.read_bytes()
    with patch.object(merge_labels, "replace_label", side_effect=lambda line, label: line.replace("6.00", "6.01")):
        with pytest.raises(AssertionError, match="row numbers"):
            merge_labels.merge(a, b, src=src, docs_file=docs, write=True)
    assert path.read_bytes() == before


def test_merge_chinese(inputs, tmp_path):
    src, path, docs = inputs
    docs.write_text(json.dumps({"docs": {"sample-en": {"language": "zh"}}}))
    a, b = reads(tmp_path, {1: "孔徑"}, {1: "孔徑"})
    merge_labels.merge(a, b, src=src, docs_file=docs, write=True)
    assert "[判讀] 孔徑" in path.read_text()


@pytest.mark.parametrize("left,right,third,route", [
    ("overall width", "overall height", "overall width", "tiebreak"),
    ("overall width", "overall height", "overall height", "tiebreak"),
    ("overall width", None, "overall width", "tiebreak"),
    (None, "overall height", "overall height", "tiebreak"),
    ("overall width", "overall height", "overall depth", "empty"),
    ("overall width", "overall height", None, "empty"),
    ("overall width", None, None, "empty"),
    (None, None, "overall width", "empty"),
    ("overall width", "overall width", "overall height", "agree12"),
])
def test_merge_tiebreak_routes(inputs, tmp_path, left, right, third, route):
    src, path, docs = inputs
    # An old inference must be cleared unless two non-null reads agree.
    path.write_text(path.read_text().replace("|  | Ø", "| [判讀] hole diameter | Ø"))
    before = path.read_bytes()
    a, b = reads(tmp_path, {1: left}, {1: right})
    c = tmp_path / "read3.json"
    c.write_text(json.dumps([{"doc": "sample-en", "fig": "p2-f1", "row": 1, "label": third}]))
    expected = {"agree12": 0, "tiebreak": 0, "empty": 2}
    expected[route] += 1
    assert merge_labels.merge(a, b, tiebreak=c, src=src, docs_file=docs) == expected
    assert path.read_bytes() == before
    assert merge_labels.merge(a, b, tiebreak=c, src=src, docs_file=docs, write=True) == expected
    label = "" if route == "empty" else "[判讀] " + (left if route == "agree12" else third)
    assert f"| {label} | Ø 6.00 ±0.20 |" in path.read_text()
    assert "| A1 | 9 |" in path.read_text()
    assert dim_rows.NUMBER.findall(path.read_text()) == dim_rows.NUMBER.findall(before.decode())


def test_merge_invalid_tiebreak_validated_before_any_write(inputs, tmp_path):
    src, path, docs = inputs
    a, b = reads(tmp_path, {1: "overall width"}, {1: "overall width"})
    c = tmp_path / "read3.json"
    c.write_text('[{"doc":"sample-en","fig":"p2-f1","row":1,"label":"invented"}]')
    before = path.read_bytes()
    with pytest.raises(ValueError, match="vocabulary"):
        merge_labels.merge(a, b, tiebreak=c, src=src, docs_file=docs, write=True)
    assert path.read_bytes() == before


def test_merge_tiebreak_cli_is_dry_run(inputs, tmp_path, monkeypatch, capsys):
    src, path, docs = inputs
    a, b = reads(tmp_path, {1: "overall width"}, {})
    c = tmp_path / "read3.json"
    c.write_bytes(a.read_bytes())
    before = path.read_bytes()
    real_merge = merge_labels.merge
    def fixture_merge(*args, **kwargs):
        return real_merge(*args, src=src, docs_file=docs, **kwargs)
    monkeypatch.setattr(merge_labels, "merge", fixture_merge)
    monkeypatch.setattr(sys, "argv", ["merge_labels.py", str(a), str(b), "--tiebreak", str(c)])
    merge_labels.main()
    assert json.loads(capsys.readouterr().out) == {"agree12": 0, "tiebreak": 1, "empty": 2}
    assert path.read_bytes() == before


def test_worklist_existing_crop(inputs, tmp_path):
    src, _, docs = inputs
    crop = tmp_path / "figs/sample-en/p2-f1.png"
    crop.parent.mkdir(parents=True)
    crop.touch()
    with patch.object(worklist.subprocess, "run") as run:
        items, stats = worklist.build_worklist(src, docs, tmp_path / "figs", tmp_path / "pages")
    run.assert_not_called()
    assert stats == {"tables": 1, "rows": 4, "images_found": 1, "page_images": 0, "images_rendered": 0}
    assert items[0]["images"] == [str(crop)]
    assert items[0]["rows"][0] == {"row": 1, "label": "", "value": "Ø 6.00 ±0.20"}


def test_worklist_render_fallback_and_cache(inputs, tmp_path):
    src, path, docs = inputs
    path.write_text(path.read_text() + fig_table([("", "3")], fig="p2-f2"))
    def render(cmd, **kwargs):
        assert cmd[:8] == ["pdftoppm", "-f", "2", "-l", "2", "-singlefile", "-r", "150"]
        Path(cmd[-1] + ".png").touch()
    with patch.object(worklist.subprocess, "run", side_effect=render) as run:
        items, stats = worklist.build_worklist(src, docs, tmp_path / "figs", tmp_path / "pages")
        again, cached = worklist.build_worklist(src, docs, tmp_path / "figs", tmp_path / "pages")
    assert run.call_count == 1
    assert stats == {"tables": 2, "rows": 5, "images_found": 0, "page_images": 1, "images_rendered": 1}
    assert cached["images_rendered"] == 0 and items == again
    assert items[0]["images"] == items[1]["images"]


def check_block(label="[判讀] overall width", value="6.00", *, kind="dimension", header="| Dimension | Value |", raster=False):
    b = {"doc": "x", "page": 2, "id": "p2-f1", "kind": kind,
         "lines": ["[圖] Drawing", header, "|---|---|", f"| {label} | {value} |"]}
    f = {"id": "p2-f1", "raster": raster, "words": [["6.00", 0, 0, 10, 5]]}
    out = []
    verify.check_fig_block("x", 2, b, {"p2-f1": f}, "Drawing", [], out)
    return out


@pytest.mark.parametrize("label", ["[判讀] overall width", "[判讀] 全寬"])
def test_c11_inferred_labels_pass(label):
    assert check_block(label) == []


@pytest.mark.parametrize("kwargs", [{"value": "6.01"}, {"label": "[判讀] width 99"}])
def test_c11_vector_numbers_still_checked(kwargs):
    assert any("number" in e for e in check_block(**kwargs))


@pytest.mark.parametrize("kwargs", [{"label": "overall width"}, {"kind": "wiring"},
                                    {"header": "| Pin | Value |"}, {"value": "6.00 invented"},
                                    {"label": "prefix [判讀] overall width"}])
def test_c11_other_text_still_checked(kwargs):
    assert any("token" in e or "text" in e for e in check_block(**kwargs))


def test_c11_raster_number_multiset_unchanged(tmp_path, monkeypatch):
    monkeypatch.setattr(verify, "FIGS", tmp_path)
    (tmp_path / "x").mkdir()
    (tmp_path / "x/p2-f1.read2.json").write_text('["6.00"]')
    assert check_block(raster=True) == []
    assert any("numbers differ" in e for e in check_block(value="6.01", raster=True))
    assert any("numbers differ" in e for e in check_block(label="[判讀] width 99", raster=True))


def test_c11_only_dimension_label_cell_exempt():
    lines = ["|Dimension|Value|", "|---|---|", "| [判讀] width | 6 |", "|Pin|Value|", "|---|---|",
             "| [判讀] width | 7 |", "[判讀] plain text"]
    out = verify.interpreted_labels_out(lines, "dimension")
    assert out[2] == "| | 6 |"
    assert out[5:] == lines[5:]
