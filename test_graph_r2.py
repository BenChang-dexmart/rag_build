import json

import pytest

import graph_r2


PAGE = {
    ("manual-a", 1): "| 05-15 | Protection | Bit0: over-current setting<br>0: keep rated output<br>1: Alarm |",
    ("manual-a", 2): "| 02-23 | Scale max | Only effective when parameter 01-12 is set to 7. | 1000 |",
    ("manual-a", 3): "When EBRAKE is ON the motor cannot run. Check that EBRAKE is OFF. Model ZX-100 only.",
    ("manual-a", 4): "When 05-15 Bit1 = 1 and 03-13 = 0, overload protection starts at the torque limit.",
    ("manual-a", 5): "| Blink 3 times | 3 | Motor feedback fault | The hall sensor is disconnected. |",
}


def _lookup(identity, product, doc, key, page=1):
    return {"id": identity, "product": product, "doc_id": doc, "page": page, "key": [key],
            "header": ["ID", "Name"], "row": [key, "x"]}


ROWS = [_lookup("L1", "fam-a", "manual-a", "05-15"), _lookup("L2", "fam-a", "manual-a", "02-23", 2),
        _lookup("L3", "fam-a", "manual-a", "01-12", 2), _lookup("L4", "fam-a", "manual-a", "03-13", 4),
        # The same parameter number in another family must never be used.
        _lookup("X9", "fam-b", "manual-b", "07-07")]


@pytest.fixture(autouse=True)
def fake_corpus(monkeypatch):
    def pages(doc):
        out = {p: graph_r2.mvp_index.ws(t) for (d, p), t in PAGE.items() if d == doc}
        if not out:
            raise OSError(doc)
        return out
    monkeypatch.setattr(graph_r2.spec_v3, "pages", pages)
    monkeypatch.setattr(graph_r2, "_DOC_PRODUCT", {"manual-a": "fam-a", "manual-b": "fam-b"})
    monkeypatch.setattr(graph_r2, "_product_docs", lambda product: ["manual-a"] if product == "fam-a" else ["manual-b"])


def _check(raw):
    return graph_r2.check_edge(raw, ROWS)


def test_bit_meaning_uses_lookup_id_and_owner_scoped_bit_key():
    edge, why, _ = _check({"rel": "bit_meaning", "src": {"key": "param:05-15"}, "dst": {"key": "bit:bit0"},
                           "text": "05-15 bit 0: over-current setting.", "doc_id": "manual-a", "page": 1,
                           "quote": "| 05-15 | Protection | Bit0: over-current setting<br>0: keep rated output<br>1: Alarm |"})
    assert why == ""
    assert edge["src"] == {"kind": "param", "key": "param:05-15", "product": "fam-a", "id": "L1"}
    assert edge["dst"]["key"] == "bit:05-15.bit0" and edge["dst"]["kind"] == "meaning"
    assert edge["type"] == "B"


def test_bit_text_is_regenerated_from_the_dst_bit_cell():
    raw = {"rel": "bit_meaning", "src": {"key": "param:05-15"}, "dst": {"key": "bit:05-15.bit1"},
           "text": "Object 05-15 bit 1 meaning: Bit0=X1, X2.", "doc_id": "manual-a", "page": 1,
           "quote": "| 05-15 | Protection | Bit0=X1, Bit1=X2, Bit2=X3 |"}
    edge, bit_changed, check_changed = graph_r2.regenerate_edge(raw)
    assert bit_changed and not check_changed
    assert edge["text"] == "Parameter 05-15 bit 1 meaning: X2."


def test_bit_text_rejects_other_bit_labels_and_corpus_notes():
    raw = {"rel": "bit_meaning", "src": {"key": "param:05-15"}, "dst": {"key": "bit:05-15.bit0"},
           "text": "Parameter 05-15 bit 0 meaning: Bit1=wrong.", "doc_id": "manual-a", "page": 1,
           "quote": PAGE[("manual-a", 1)]}
    assert _check(raw)[1] == "bit text names non-dst bit"
    raw["text"] = "Parameter 05-15 bit 0 meaning: X1 [手冊疑似錯誤: note]."
    assert _check(raw)[1] == "bit text contains corpus note"


def test_bit_meaning_quote_must_name_the_source_parameter_and_bit():
    raw = {"rel": "bit_meaning", "src": {"key": "param:05-15"}, "dst": {"key": "bit:05-15.bit1"},
           "text": "05-15 bit 1 means torque limit protection action.", "doc_id": "manual-a", "page": 1,
           "quote": "Bit0: over-current setting"}
    assert _check(raw)[1] == "src param not in quote"
    raw["quote"] = "| 05-15 | Protection | Bit0: over-current setting"
    assert _check(raw)[1] == "bit number not in quote"


def test_quote_must_be_on_the_cited_page():
    _, why, _ = _check({"rel": "bit_meaning", "src": {"key": "param:05-15"}, "dst": {"key": "bit:05-15.bit0"},
                        "text": "x", "doc_id": "manual-a", "page": 2,
                        "quote": "Bit0: over-current setting"})
    assert why == "quote not on page"


def test_only_two_types_of_relations_are_accepted():
    _, why, _ = _check({"rel": "mentions", "src": {"key": "param:02-23"}, "dst": {"key": "param:01-12"},
                        "text": "x", "doc_id": "manual-a", "page": 2, "quote": "Only effective when parameter 01-12"})
    assert why == "relation not allowed"


def test_effective_when_needs_both_parameters_in_quote():
    good = {"rel": "effective_when", "src": {"key": "param:02-23"}, "dst": {"key": "param:01-12"},
            "condition": "parameter 01-12 is set to 7", "text": "02-23 is only effective when 01-12 = 7.", "doc_id": "manual-a",
            "page": 2, "quote": "| 02-23 | Scale max | Only effective when parameter 01-12 is set to 7."}
    edge, why, _ = _check(good)
    assert why == "" and edge["dst"]["id"] == "L3" and edge["condition"] == "parameter 01-12 is set to 7"
    _, why, _ = _check({**good, "quote": "Only effective when parameter 01-12 is set to 7."})
    assert why == "src param not in quote"
    _, why, _ = _check({**good, "condition": "01-12 is set to 8"})
    assert why == "condition not in quote"


def test_parameters_resolve_only_inside_the_manual_family():
    _, why, _ = _check({"rel": "combined_with", "src": {"key": "param:05-15"}, "dst": {"key": "param:07-07"},
                        "text": "x", "doc_id": "manual-a", "page": 4,
                        "quote": "When 05-15 Bit1 = 1 and 03-13 = 0"})
    assert why.startswith("dst param not in")
    _, why, _ = _check({"rel": "combined_with", "src": {"key": "param:05-15", "product": "fam-b"},
                        "dst": {"key": "param:03-13"}, "text": "x", "doc_id": "manual-a", "page": 4,
                        "quote": "When 05-15 Bit1 = 1 and 03-13 = 0"})
    assert why == "product differs from manual (cross-family)"
    edge, why, _ = _check({"rel": "combined_with", "src": {"key": "param:05-15"}, "dst": {"key": "param:03-13"},
                           "text": "With 05-15 Bit1 = 1 and 03-13 = 0 overload protection starts at the torque limit.",
                           "doc_id": "manual-a", "page": 4,
                           "quote": "When 05-15 Bit1 = 1 and 03-13 = 0, overload protection starts at the torque limit."})
    assert why == "" and {edge["src"]["product"], edge["dst"]["product"]} == {"fam-a"}


def test_symptom_edges_are_possibilities_with_printed_aliases():
    raw = {"rel": "may_indicate",
           "src": {"key": "symptom:motor-cannot-run", "aliases": ["the motor cannot run", "馬達無法運轉"]},
           "dst": {"key": "state:ebrake-on"}, "text": "If the motor cannot run, EBRAKE may be ON.",
           "doc_id": "manual-a", "page": 3, "quote": "When EBRAKE is ON the motor cannot run."}
    edge, why, notes = _check(raw)
    assert why == ""
    # The Chinese wording is not printed in any manual of this family: removed.
    assert edge["src"]["aliases"] == ["the motor cannot run"] and notes
    _, why, _ = _check({**raw, "text": "If the motor cannot run, EBRAKE is ON."})
    assert why == "text not worded as a possibility"
    _, why, _ = _check({**raw, "text": "Check EBRAKE, which is ON."})
    assert why == "text not worded as a possibility"
    _, why, _ = _check({**raw, "src": {"key": "symptom:x", "aliases": ["Model ZX-100 only"]}})
    assert why == "no symptom alias in quote"


def test_alarm_table_edges_reuse_blink_and_alarm_keys():
    raw = {"rel": "may_indicate", "src": {"key": "blink:3", "aliases": ["Blink 3 times"]},
           "dst": {"key": "alarm:3"}, "text": "Blinking 3 times may indicate alarm 3.",
           "doc_id": "manual-a", "page": 5,
           "quote": "| Blink 3 times | 3 | Motor feedback fault | The hall sensor is disconnected. |"}
    edge, why, _ = _check(raw)
    assert why == "" and edge["src"]["kind"] == "blink" and edge["dst"]["key"] == "alarm:3"
    assert _check({**raw, "dst": {"key": "alarm:7"}})[1] == "dst alarm not in quote"


def test_check_edges_need_check_nodes():
    raw = {"rel": "check", "src": {"key": "symptom:motor-cannot-run", "aliases": ["the motor cannot run"]},
           "dst": {"key": "check:ebrake-off", "aliases": ["Check that EBRAKE is OFF."]},
           "text": "Check that EBRAKE is OFF.", "doc_id": "manual-a", "page": 3,
           "quote": "When EBRAKE is ON the motor cannot run. Check that EBRAKE is OFF."}
    assert _check(raw)[1] == ""
    assert _check({**raw, "dst": {"key": "param:05-15"}})[1].startswith("dst kind param not allowed")


def test_split_conditional_check_keeps_the_action_with_its_condition():
    raw = {"rel": "check", "src": {"key": "symptom:short-run-then-stops"},
           "dst": {"key": "check:若確認為雜訊干擾", "aliases": ["若確認為雜訊干擾，"]},
           "text": "馬達短暫運轉後停止時，檢查：若確認為雜訊干擾，", "doc_id": "manual-a", "page": 3,
           "quote": "若確認為雜訊干擾，<br>建議將訊號線更換為隔離線。"}
    edge, bit_changed, check_changed = graph_r2.regenerate_edge(raw)
    assert check_changed and not bit_changed
    assert edge["dst"]["aliases"] == ["若確認為雜訊干擾，<br>建議將訊號線更換為隔離線。"]
    assert "建議將訊號線更換為隔離線" in edge["text"]
    assert graph_r2._fold(edge["dst"]["aliases"][0]) in graph_r2._fold(edge["quote"])


@pytest.mark.parametrize("rel,dst_key,alias,text,quote", [
    ("may_indicate", "cause:encoder-failure", "When EBRAKE is ON", "The motor may stop when EBRAKE is ON.",
     "When EBRAKE is ON the motor cannot run."),
    ("check", "check:encoder-failure", "Check that EBRAKE is OFF.", "Check that EBRAKE is OFF.",
     "When EBRAKE is ON the motor cannot run. Check that EBRAKE is OFF."),
    ("effective_when", "condition:encoder-enabled", "parameter 01-12 is set to 7",
     "The scale depends on this condition.", "| 02-23 | Scale max | Only effective when parameter 01-12 is set to 7. |"),
])
def test_cause_check_condition_dst_name_or_alias_must_be_in_quote(rel, dst_key, alias, text, quote):
    src = {"key": "param:02-23"} if rel == "effective_when" else {
        "key": "symptom:motor-cannot-run", "aliases": ["the motor cannot run"]}
    page = 2 if rel == "effective_when" else 3
    raw = {"rel": rel, "src": src, "dst": {"key": dst_key}, "text": text,
           "doc_id": "manual-a", "page": page, "quote": quote}
    assert _check(raw)[1] == f"dst {dst_key.partition(':')[0]} name not in quote"
    raw["dst"]["aliases"] = [alias]
    assert _check(raw)[1] == ""


def test_applies_to_only_when_the_quote_names_the_model():
    raw = {"rel": "check", "src": {"key": "symptom:motor-cannot-run", "aliases": ["the motor cannot run"]},
           "dst": {"key": "check:ebrake-off", "aliases": ["Check that EBRAKE is OFF."]},
           "text": "Check that EBRAKE is OFF.", "doc_id": "manual-a", "page": 3,
           "quote": "the motor cannot run. Check that EBRAKE is OFF. Model ZX-100 only.", "applies_to": ["ZX-100"]}
    edge, why, _ = _check(raw)
    assert why == "" and edge["applies_to"] == ["ZX-100"]
    assert _check({**raw, "applies_to": ["ZX-200"]})[1] == "applies_to model not in quote"


def test_family_wide_manuals_keep_protocol_scope():
    assert graph_r2.doc_product("canopen-zh") == "canopen"
    assert graph_r2.doc_product("cia402") == "cia402"


def test_validate_deduplicates_and_reports_reasons():
    raw = {"rel": "bit_meaning", "src": {"key": "param:05-15"}, "dst": {"key": "bit:05-15.bit0"},
           "text": "Parameter 05-15 bit 0 meaning: X1.", "doc_id": "manual-a", "page": 1,
           "quote": "| 05-15 | Protection | Bit0: over-current setting<br>0: keep rated output<br>1: Alarm |"}
    kept, drops, _ = graph_r2.validate([raw, dict(raw), {**raw, "page": 9}], ROWS)
    assert len(kept) == 1
    assert sorted(d["reason"] for d in drops) == ["duplicate", "no such doc or page"]


def test_merged_facts_never_cross_families():
    a = {"src": {"kind": "symptom", "key": "symptom:no-response", "product": "fam-a"}, "rel": "may_indicate",
         "dst": {"kind": "alarm", "key": "alarm:7"}, "doc_id": "manual-a", "page": 3, "quote": "q", "text": "t"}
    b = {**a, "src": {**a["src"], "product": "fam-b"}, "doc_id": "manual-b"}
    assert len(graph_r2.graph1._merge_facts([a, b])) == 2


def test_loader_includes_graph_r2_only_when_asked(tmp_path, monkeypatch):
    def write(path, rows):
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), "utf-8")
    base = {"src": {"kind": "alarm", "key": "alarm:1", "product": "fam-a"}, "rel": "caused_by",
            "dst": {"kind": "cause", "key": "cause:1"}, "doc_id": "manual-a", "page": 1, "quote": "q", "text": "t",
            "aliases": []}
    extra = {**base, "src": {"kind": "symptom", "key": "symptom:no-response", "product": "fam-a"},
             "rel": "may_indicate", "dst": {"kind": "alarm", "key": "alarm:1"}}
    write(tmp_path / "g1.jsonl", [base]); write(tmp_path / "gr.jsonl", []); write(tmp_path / "gr2.jsonl", [extra])
    monkeypatch.setattr(graph_r2.graph_r, "GRAPH1", tmp_path / "g1.jsonl")
    monkeypatch.setattr(graph_r2.graph_r, "OUT", tmp_path / "gr.jsonl")
    monkeypatch.setattr(graph_r2.graph_r, "SPEC", tmp_path / "spec.jsonl")
    monkeypatch.setattr(graph_r2, "OUT", tmp_path / "gr2.jsonl")
    monkeypatch.setattr(graph_r2, "_LOOKUP_ROWS", [])
    monkeypatch.setattr(graph_r2.spec_v3, "load", lambda: [])
    monkeypatch.setattr(graph_r2.graph1, "_LOADED_EDGES", None)
    rels = lambda: {f["rel"] for f in graph_r2.graph1._LOADED_EDGES}
    graph_r2.load(include_r2=False)
    assert rels() == {"caused_by"}
    graph_r2.load(include_r2=True)
    assert rels() == {"caused_by", "may_indicate"}
    monkeypatch.setattr(graph_r2.graph1, "_LOADED_EDGES", None)
    graph_r2.graph1._INDEX_CACHE.clear()


def test_extracted_parts_all_pass_the_page_check(monkeypatch):
    """Every committed parts_r2 line holds: quote on its page, allowed relation, resolved ids."""
    monkeypatch.undo()
    raw = graph_r2.read_parts()
    if not raw:
        pytest.skip("no parts_r2 files")
    kept, drops, _ = graph_r2.validate(raw)
    assert not drops, drops[:5]
    assert {e["rel"] for e in kept} <= graph_r2.RELATIONS
    for e in kept:
        for side in ("src", "dst"):
            if e[side]["key"].startswith(("param:", "object:")):
                assert e[side].get("id")
