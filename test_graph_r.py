import json
import re

import pytest

import graph_r


def _row(identity, product, doc, key, row, page=1):
    return {"id": identity, "product": product, "doc_id": doc, "page": page,
            "key": key, "header": ["ID", "Name", "Description"], "row": row}


def test_parameter_and_object_edges_keep_lookup_ids(monkeypatch):
    pages = {"manual": "01-01 First Refers to parameter 01-02.",
             "protocol": "1400h NET-IN Assigned by parameter 01-01."}
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda doc: {1: pages[doc]})
    rows = [
        _row("L1", "p1", "manual", ["01-01"], ["01-01", "First", "Refers to parameter 01-02."]),
        _row("L2", "p1", "manual", ["01-02"], ["01-02", "Second", "Value."]),
        _row("L3", "p1", "protocol", ["1400h"], ["1400h", "NET-IN", "Assigned by parameter 01-01."]),
    ]
    edges, dropped = graph_r.derive(rows, [])
    assert not dropped
    rels = {(e["rel"], e["src"]["id"], e["dst"]["id"]) for e in edges}
    assert ("mentions", "L1", "L2") in rels
    assert ("depends_on", "L3", "L1") in rels
    assert ("maps_to", "L3", "L1") not in rels
    assert ("assigned_by", "L3", "L1") in rels
    assert all(e["quote"] and e["page"] == 1 for e in edges)


def test_conditional_parameter_reference_is_depends_on(monkeypatch):
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: "01-01 Only when parameter 01-02 is set."})
    rows = [_row("L1", "p1", "manual", ["01-01"], ["01-01", "Only when parameter 01-02 is set."]),
            _row("L2", "p1", "manual", ["01-02"], ["01-02", "Setting."])]
    edges, _ = graph_r.derive(rows, [])
    assert any(e["rel"] == "depends_on" and e["src"]["id"] == "L1" and e["dst"]["id"] == "L2" for e in edges)


def test_family_models_use_model_id_and_page_quote(monkeypatch):
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: "| MODEL-X |"})
    edge_rows, dropped = graph_r.derive([], [{"kind": "universe", "product": "family-a", "model": "MODEL-X",
                                                "doc_id": "family-a-manual", "page": 1, "quote": "MODEL-X"}])
    assert not dropped
    assert edge_rows[0]["rel"] == "has_model"
    assert edge_rows[0]["dst"]["id"] == "MODEL-X"


def test_edge_dedup_never_crosses_product_families():
    base = {"src": {"kind": "param", "key": "param:01-01", "id": "L1"},
            "rel": "mentions", "dst": {"kind": "param", "key": "param:01-02", "id": "L2"},
            "doc_id": "drive-manual", "page": 3, "quote": "same quote", "text": "same"}
    a = {**base, "src": {**base["src"], "product": "family-a"}, "dst": {**base["dst"], "product": "family-a"}}
    b = {**base, "src": {**base["src"], "product": "family-b"}, "dst": {**base["dst"], "product": "family-b"}}
    assert len(graph_r._merge_exact([a, b])) == 2
    assert len(graph_r.graph1._merge_facts([a, b])) == 2


def test_general_protocol_chapter_never_borrows_family_parameter(monkeypatch, tmp_path):
    monkeypatch.setattr(graph_r.spec_v3, "SRC", tmp_path)
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: "1400h NET-IN assigned by parameter 01-01"})
    rows = [_row("O1", "canopen", "canopen-en", ["1400h"], ["1400h", "NET-IN", "assigned by parameter 01-01"]),
            _row("P1", "family-a", "a-manual", ["01-01"], ["01-01", "Setting."]),
            _row("P2", "family-b", "b-manual", ["01-01"], ["01-01", "Setting."])]
    # Even a lookup row labelled with protocol scope belongs to its chapter.
    (tmp_path / "canopen-en.md").write_text(
        "<!-- page 1 -->\n## 8 OD\n<!-- page 2 -->\n## 9 DEV OD\n", "utf-8")
    rows.append(_row("chapter-target", "canopen", "canopen-en", ["01-01"], ["01-01", "Setting."], page=2))
    edges, _ = graph_r.derive(rows, [])
    mapped = [e for e in edges if e["rel"] == "maps_to"]
    assert not mapped
    assert not edges


def test_maps_to_requires_mapping_language_and_quoted_parameter(monkeypatch):
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: "1400h NET-IN Corresponds to parameter 01-01; unrelated note 01-02."})
    row = _row("O1", "p1", "protocol", ["1400h"],
               ["1400h", "NET-IN", "Corresponds to parameter 01-01; unrelated note 01-02."])
    # Header context contains an identifier that is not in the source quote.
    row["header"] = ["ID", "Name 01-99", "Description"]
    target = _row("P1", "p1", "protocol", ["01-01"], ["01-01", "Input function"])
    edges, _ = graph_r.derive([row, target], [])
    mapped = [e["dst"]["key"] for e in edges if e["rel"] == "maps_to"]
    assert mapped == ["param:01-01"]


def test_maps_to_does_not_join_object_and_parameter_by_cooccurrence(monkeypatch):
    quote = "| 1400h | NET-IN | Related setting: parameter 01-01. |"
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: "1400h NET-IN Related setting: parameter 01-01."})
    row = _row("O1", "p1", "protocol", ["1400h"],
               ["1400h", "NET-IN", "Related setting: parameter 01-01."])
    target = _row("P1", "p1", "protocol", ["01-01"], ["01-01", "Input function"])
    edges, _ = graph_r.derive([row, target], [])
    assert not [e for e in edges if e["rel"] == "maps_to"]


def test_bad_quote_is_dropped_with_reason(monkeypatch):
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: "different content"})
    rows = [_row("L1", "p1", "manual", ["01-01"], ["01-01", "Refers to parameter 01-02."]),
            _row("L2", "p1", "manual", ["01-02"], ["01-02", "Setting."])]
    edges, dropped = graph_r.derive(rows, [])
    assert edges == []
    assert dropped and {r["reason"] for r in dropped} == {"quote not on page"}


def test_range_row_keys_and_first_cell_are_not_parameter_references(monkeypatch):
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: "Range 01-01 ~ 01-03; parameter 01-02 is available."})
    row = _row("RANGE", "p1", "manual", ["01-01", "01-02", "01-03"],
               ["01-01 ~ 01-03", "Range", "Parameter 01-02 is available."])
    targets = [_row(f"P{i}", "p1", "manual", [f"01-0{i}"], [f"01-0{i}", f"P{i}", "Setting."])
               for i in (1, 2, 3)]
    edges, _ = graph_r.derive([row, *targets], [])
    assert not [e for e in edges if e["src"]["id"] == "RANGE" and e["rel"] in {"mentions", "depends_on"}]
    assert all(e["src"]["id"] != e["dst"]["id"] for e in edges)


def test_chapter_targets_skip_reserved_and_match_printed_name(monkeypatch, tmp_path):
    monkeypatch.setattr(graph_r.spec_v3, "SRC", tmp_path)
    (tmp_path / "canopen-en.md").write_text("<!-- page 1 -->\n## 9 9 P3 OD\n", "utf-8")
    quote = "Object 1400h maps parameter 01-01 (Speed)."
    source = _row("O", "canopen", "canopen-en", ["1400h"], ["1400h", "Name", quote])
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: " ".join(source["row"])})
    rows = [source,
            _row("reserved", "p1", "manual1", ["01-01"], ["01-01", "Reserved", "N/A"]),
            _row("wrong", "p2", "manual2", ["01-01"], ["01-01", "Torque", "Setting"]),
            _row("right", "p3", "manual3", ["01-01"], ["01-01", "Speed", "Setting"])]
    edges, _ = graph_r.derive(rows, [])
    mapped = [e for e in edges if e["rel"] == "maps_to" and e["src"]["id"] == "O"]
    assert [e["dst"]["id"] for e in mapped] == ["right"]


def test_signal_labels_come_only_from_name_column_and_keep_cjk(monkeypatch):
    rows = [
        _row("named", "p1", "manual", ["1400h"], ["1400h", "數位輸入信號", "Assigned by parameter 01-01."]),
        _row("description-only", "p1", "manual", ["1400h"], ["1400h", "", "NET-IN signal assigned by parameter 01-01."]),
        _row("parameter", "p1", "manual", ["01-01"], ["01-01", "Input selection", "Setting."]),
    ]
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: " ".join(rows[0]["row"])})
    edges, _ = graph_r.derive(rows, [])
    assigned = [e for e in edges if e["rel"] == "assigned_by"]
    assert assigned
    assert {e["src"]["key"] for e in assigned} == {"signal:數位輸入信號"}
    assert all(e["src"]["id"] == "named" for e in assigned)


@pytest.mark.parametrize("doc", ["canopen-en", "canopen-zh"])
def test_object_scope_follows_family_chapters_and_resets(monkeypatch, tmp_path, doc):
    monkeypatch.setattr(graph_r.spec_v3, "SRC", tmp_path)
    source = "1400h Register Corresponds to parameter 01-01."
    chapters = {1: "## 8 OD (Object Dictionary)", 2: "## 9 9 DEV OD",
                4: "## 12 12 M0X OD", 5: "## 13 BVP OD", 6: "## 14 OMSX OD",
                7: "## 15 CMD Commands"}
    (tmp_path / f"{doc}.md").write_text("\n".join(
        f"<!-- page {page} -->\n{chapters.get(page, '### 9.2 General Communication Objects')}\n{source}"
        for page in range(1, 8)), "utf-8")
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {p: source for p in range(1, 8)})
    rows = [_row(f"O{p}", "canopen", doc, ["1400h"],
                 ["1400h", "Register", "Corresponds to parameter 01-01."], page=p)
            for p in range(1, 8)]
    rows += [_row(product, product, f"{product}-manual", ["01-01"], ["01-01", "Setting."])
             for product in ("canopen", "dev", "m0x", "bvp", "omsx", "unrelated")]
    edges, _ = graph_r.derive(rows, [])
    mapped = [e for e in edges if e["rel"] == "maps_to"]
    assert [(e["page"], e["src"]["product"]) for e in mapped] == list(enumerate(
        ["canopen", "dev", "dev", "m0x", "bvp", "omsx", "canopen"], 1))
    assert all(e["src"]["product"] == e["dst"]["product"] == e["dst"]["id"] for e in mapped)


def test_missing_chapter_target_is_dropped_instead_of_borrowing_family(monkeypatch, tmp_path):
    monkeypatch.setattr(graph_r.spec_v3, "SRC", tmp_path)
    (tmp_path / "canopen-en.md").write_text("<!-- page 1 -->\n## 12 M0X OD\n", "utf-8")
    row = _row("object", "canopen", "canopen-en", ["1400h"],
               ["1400h", "Register", "Power-on initial value set by parameter 01-01."])
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: " ".join(row["row"])})
    edges, drops = graph_r.derive([row, _row("P", "dev", "manual", ["01-01"], ["01-01", "Setting."])], [])
    assert not edges
    assert drops and {d["reason"] for d in drops} == {"target parameter record missing"}


@pytest.mark.parametrize("description", [
    "由 01-01 設定格式。", "Format set by parameter 01-01.",
    "Type set by parameter 01-01.", "Power-on initial value set by parameter 01-01.",
    "Power on default is set by parameter 01-01.", "上電初始值由參數 01-01 設定。",
    "初始數值 = 開機時從參數 01-01 讀取。", "Default = the value of parameter 01-01 when power on.",
])
def test_object_format_and_default_are_dependence(monkeypatch, description):
    row = _row("O", "p1", "manual", ["1400h"], ["1400h", "Monitor", description])
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: " ".join(row["row"])})
    target = _row("P", "p1", "manual", ["01-01"], ["01-01", "Setting."])
    edges, drops = graph_r.derive([row, target], [])
    assert not drops
    assert [(e["rel"], e["dst"]["id"]) for e in edges] == [("depends_on", "P")]


def test_parameter_address_columns_map_only_to_their_own_parameter(monkeypatch):
    row = _row("P", "p1", "manual", ["01-01", "01-02", "0100h", "0101h", "3D00h", "3D01h"],
               ["01-01<br>01-02", "Speed<br>Torque", "0100h<br>0101h", "3D00h<br>3D01h",
                "Format set by parameter 02-01."])
    row["header"] = ["ID", "Name", "Register EEP", "Register RAM", "Description"]
    target = _row("other", "p1", "manual", ["02-01"], ["02-01", "Format", "Setting."])
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: graph_r.mvp_index.ws(" ".join(row["row"]))})
    edges, _ = graph_r.derive([row, target], [])
    mapped = {(e["src"]["key"], e["dst"]["key"]) for e in edges if e["rel"] == "maps_to"}
    assert mapped == {("object:0100h", "param:01-01"), ("object:3d00h", "param:01-01"),
                      ("object:0101h", "param:01-02"), ("object:3d01h", "param:01-02")}
    assert all(e["dst"]["id"] == "P" for e in edges if e["rel"] == "maps_to")
    row["row"][2] = "0100h"
    assert ("0100h", "01-01") not in graph_r._parameter_addresses(row)


@pytest.mark.parametrize("ids,addresses,expected", [
    ("02-31", "201Eh[手冊疑似錯誤：相鄰 02-30 為 021Dh，RAM 為 3E1Fh]",
     [("201Eh", "02-31")]),
    ("02-31[中英版不一致：02-30]", "201Eh[註記：021Dh]", [("201Eh", "02-31")]),
    ("02-31<br>02-32", "201Eh[註記：021Dh]<br>201Fh[註記：3E1Eh/3E1Fh]",
     [("201Eh", "02-31"), ("201Fh", "02-32")]),
    ("02-31", "201Eh[註記：021Dh ~ 021Fh]", [("201Eh", "02-31")]),
    ("02-31", "[註記：021Dh]", []),
])
def test_parameter_addresses_ignore_editorial_notes(monkeypatch, ids, addresses, expected):
    row = _row("P", "p1", "manual", ["02-31"], [ids, "Setting", addresses])
    row["header"] = ["ID", "Name", "Register EEP"]
    monkeypatch.setattr(graph_r.spec_v3, "pages",
                        lambda _doc: {1: graph_r.mvp_index.ws(" ".join(row["row"]))})
    assert graph_r._parameter_addresses(row) == expected
    edges, _ = graph_r.derive([row], [])
    mapped = [e for e in edges if e["rel"] == "maps_to"]
    assert {(e["src"]["key"], e["dst"]["key"]) for e in mapped} == {
        ("object:" + address.lower(), "param:" + parameter) for address, parameter in expected}
    assert all(e["quote"] == graph_r._quote(row) for e in mapped)


@pytest.mark.parametrize("key", ["07-03", "6040h"])
def test_description_parameter_references_ignore_editorial_notes(monkeypatch, key):
    row = _row("source", "p1", "manual", [key],
               [key, "NET-IN", "Assigned by parameter 07-04. [註記：Assigned by parameter 07-05.]"])
    targets = [_row(f"P{i}", "p1", "manual", [f"07-0{i}"], [f"07-0{i}", "Setting", "Value."])
               for i in (4, 5)]
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: " ".join(row["row"])})
    edges, _ = graph_r.derive([row, *targets], [])
    assert edges
    assert {e["dst"]["key"] for e in edges} == {"param:07-04"}


def test_first_cell_note_does_not_suppress_real_parameter_reference(monkeypatch):
    row = _row("source", "p1", "manual", ["07-03"],
               ["07-03[註記：07-04]", "Setting", "Refers to parameter 07-04."])
    target = _row("target", "p1", "manual", ["07-04"], ["07-04", "Setting", "Value."])
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: " ".join(row["row"])})
    edges, _ = graph_r.derive([row, target], [])
    assert [(e["rel"], e["dst"]["key"]) for e in edges] == [("mentions", "param:07-04")]


@pytest.mark.parametrize("signal", ["NET-X0", "NET-X3", "NET-X14"])
def test_net_x_parameter_name_keeps_assignment_with_signal_prefix(monkeypatch, signal):
    row = _row("P", "p1", "manual", ["07-03"],
               ["07-03", f"{signal} 輸入功能", "通訊虛擬輸入功能設置，配置的功能由寄存器 1400h 對應 bit 設定。 1: START/STOP 5: FREE"])
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: " ".join(row["row"])})
    edges, drops = graph_r.derive([row], [])
    assert not drops
    assert [(e["src"]["key"], e["rel"], e["dst"]["key"]) for e in edges] == [
        ("signal:" + signal.lower(), "assigned_by", "param:07-03")]
    assert edges[0]["src"]["id"] == edges[0]["dst"]["id"] == "P"
    assert edges[0]["quote"] == f"| 07-03 | {signal} 輸入功能 |"
    enriched = graph_r._combined_link_edges(edges, [row], [])
    monkeypatch.setattr(graph_r.graph1, "_LOADED_EDGES", enriched)
    graph_r.graph1._INDEX_CACHE.clear()
    assert "signal:" + signal.lower() in graph_r.graph1.link(signal, ["p1"])
    assert "signal:" + signal.lower() not in graph_r.graph1.link("START/STOP FREE", ["p1"])


def test_assignment_range_shares_its_configuration_predicate(monkeypatch):
    row = _row("O", "p1", "manual", ["1400h"],
               ["1400h", "NET-IN", "每個 bit 的功能可由參數 01-01 ~ 01-03 設定。"])
    targets = [_row(f"P{i}", "p1", "manual", [f"01-0{i}"], [f"01-0{i}", "Input selection", "Setting."])
               for i in (1, 3)]
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: " ".join(row["row"])})
    edges, _ = graph_r.derive([row, *targets], [])
    assert {(e["rel"], e["dst"]["key"]) for e in edges} == {
        (rel, key) for rel in ("depends_on", "assigned_by") for key in ("param:01-01", "param:01-03")}


@pytest.mark.parametrize("assignment,logic", [
    ("Each bit can be assigned to an input function by parameter 01-01 ~ 01-03",
     "The active logic state of each bit can be set by parameter 01-04"),
    ("每個 bit 的功能可由參數 01-01 ~ 01-03 設定", "每個 bit 的邏輯可由參數 01-04 設定"),
    ("由參數 01-01 ~ 01-03 指定輸入功能", "邏輯由參數 01-04 設定"),
    ("由參數 01-01 ~ 01-03 分配輸入功能", "邏輯由參數 01-04 設定"),
])
@pytest.mark.parametrize("separator", [". ", "。", ";", "；", "<br>", "<br/>", "\n"])
@pytest.mark.parametrize("logic_first", [False, True])
def test_assignment_targets_stay_in_the_assigning_clause(monkeypatch, assignment, logic, separator, logic_first):
    clauses = [logic, assignment] if logic_first else [assignment, logic]
    row = _row("O", "p1", "manual", ["1400h"], ["1400h", "NET-IN", separator.join(clauses)])
    targets = [_row(f"P{i}", "p1", "manual", [f"01-0{i}"], [f"01-0{i}", "Input selection", "Setting."])
               for i in (1, 3, 4)]
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: graph_r.mvp_index.ws(" ".join(row["row"]))})
    edges, drops = graph_r.derive([row, *targets], [])
    assert not drops
    assert {e["dst"]["key"] for e in edges if e["rel"] == "assigned_by"} == {"param:01-01", "param:01-03"}
    assert {e["dst"]["key"] for e in edges if e["rel"] == "depends_on"} == {
        "param:01-01", "param:01-03", "param:01-04"}


@pytest.mark.parametrize("description", [
    "The active logic can be set by parameter 01-04.",
    "每個 bit 的邏輯可由參數 01-04 設定。",
    "每個 bit 的邏輯可由參數 01-04 設定。[註記：由參數 01-04 指定功能]",
])
def test_logic_configuration_alone_does_not_assign_a_signal(monkeypatch, description):
    row = _row("O", "p1", "manual", ["1400h"], ["1400h", "NET-IN", description])
    target = _row("P", "p1", "manual", ["01-04"], ["01-04", "Logic", "Setting."])
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: " ".join(row["row"])})
    edges, _ = graph_r.derive([row, target], [])
    assert [(e["rel"], e["dst"]["key"]) for e in edges] == [("depends_on", "param:01-04")]


def test_own_registers_do_not_depend_on_their_parameter(monkeypatch):
    row = _row("P", "p1", "manual", ["01-01", "0100h", "3D00h"],
               ["01-01", "Monitor", "0100h", "3D00h",
                "Default set by parameter 01-01; format set by parameter 01-02."])
    row["header"] = ["ID", "Name", "Register EEP", "Register RAM", "Description"]
    target = _row("other", "p1", "manual", ["01-02"], ["01-02", "Format", "Setting."])
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: " ".join(row["row"])})
    edges, drops = graph_r.derive([row, target], [])
    assert not drops
    assert {e["src"]["key"] for e in edges if e["rel"] == "maps_to"} == {"object:0100h", "object:3d00h"}
    references = [e for e in edges if e["rel"] in {"depends_on", "mentions"}]
    assert {e["src"]["key"] for e in references} == {"param:01-01", "object:0100h", "object:3d00h"}
    assert {e["dst"]["key"] for e in references} == {"param:01-02"}


@pytest.fixture(scope="module")
def full_build(tmp_path_factory):
    """Exercise the real corpus/build/export path without rewriting the index."""
    output = tmp_path_factory.mktemp("graph_r_full_build")
    assert graph_r.LOOKUP.is_file() and graph_r.SPEC.is_file()
    lookup = graph_r._read_jsonl(graph_r.LOOKUP)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(graph_r, "OUT", output / "graph_r.jsonl")
        patch.setattr(graph_r, "REPORT", output / "report.json")
        patch.setattr(graph_r, "EXPORT", output / "export")
        report = graph_r.build()
        edges = [json.loads(line) for line in graph_r.OUT.read_text("utf-8").splitlines()]
    assert edges and len(edges) == report["totals"]["kept"]
    return edges, {row["id"]: row for row in lookup}


def test_full_build_has_no_self_referencing_dependence_or_mention(full_build):
    edges, lookup = full_build
    for edge in edges:
        if edge["rel"] not in {"depends_on", "mentions"}:
            continue
        source = lookup[edge["src"]["id"]]
        # Inspect the source record, including parameter ranges and addresses;
        # endpoint ids can differ for the same parameter in another manual.
        own = {str(key).lower() for key in source["key"] if re.fullmatch(r"\d{2}-\d{2}", str(key))}
        first_cell = re.sub(r"\[[^\]]*\]", " ", str(source["row"][0]))
        own.update(re.findall(r"\d{2}-\d{2}", first_cell))
        assert edge["dst"]["key"] not in {"param:" + p for p in own}, edge
        assert edge["src"]["key"] != edge["dst"]["key"], edge


def test_full_build_assignment_targets_have_clause_evidence(full_build):
    edges, lookup = full_build
    for edge in edges:
        if edge["rel"] != "assigned_by":
            continue
        source = lookup[edge["src"]["id"]]
        parameter = edge["dst"]["key"].removeprefix("param:")
        quote = re.sub(r"\[[^\]]*\]", " ", edge["quote"])
        # A parameter's ID/name cells can explicitly name its NET-X function,
        # instead of referring to that parameter in a prose assignment clause.
        named_function = re.fullmatch(
            r"\|\s*(\d{2}-\d{2})\s*\|\s*(NET-X\d+)\s+(?:function|輸入功能)\s*\|", quote, re.I)
        if named_function:
            assert named_function.group(1) == parameter, edge
            assert edge["src"]["key"] == "signal:" + named_function.group(2).lower(), edge
            assert parameter in source["key"], edge
            assert parameter in lookup[edge["dst"]["id"]]["key"], edge
            continue
        supported = set()
        # This checks the emitted evidence independently of the extraction
        # helper, so reintroducing whole-row target collection fails here.
        for clause in re.split(r"<br\s*/?>|[;；。\n]|\.(?!\d)", quote, flags=re.I):
            if (re.search(r"\bassign(?:ed|s|ing|ment)?\b|指定|分配", clause, re.I)
                    or ("設定" in clause and "功能" in clause)):
                supported.update(re.findall(r"\d{2}-\d{2}", clause))
        assert parameter in supported, edge


def test_full_build_mapping_hex_is_printed_outside_editorial_notes(full_build):
    edges, _lookup = full_build
    for edge in edges:
        if edge["rel"] != "maps_to":
            continue
        address = edge["src"]["key"].removeprefix("object:")
        quote = re.sub(r"\[[^\]]*\]", " ", edge["quote"])
        printed = re.findall(r"(?<![A-Za-z0-9])(?:0x[0-9a-f]{1,4}|[0-9a-f]{3,4}h)(?![A-Za-z0-9])", quote, re.I)
        assert address in {value.lower() for value in printed}, edge


@pytest.mark.parametrize("label,name", [
    ("Digital input signal gain", "Digital input signal gain"),
    ("Digital input signal", "Digital input signal gain"),
    ("External command signal gain (control input gain)", "External command signal gain"),
    ("外部輸入調整信號閥值", "外部輸入調整信號閥值"),
    ("狀態信號", "Status selection"),  # A generic signal word is not an I/O name.
])
def test_parameter_names_and_non_io_labels_are_not_assigned_signals(monkeypatch, label, name):
    row = _row("O", "p1", "manual", ["1400h"], ["1400h", label, "Assigned by parameter 01-01."])
    # A different-language target comes first; rejection must inspect all names.
    targets = [_row("english", "p1", "manual", ["01-01"], ["01-01", "Other language name", "Setting."]),
               _row("P", "p1", "manual", ["01-01"], ["01-01", name, "Setting."])]
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: " ".join(row["row"])})
    edges, _ = graph_r.derive([row, *targets], [])
    assert not [e for e in edges if e["rel"] == "assigned_by"]


def test_combined_linker_normalizes_parameter_object_and_model_surfaces(monkeypatch):
    edges = [
        {"src": {"kind": "param", "key": "param:07-03", "id": "signal-row", "product": "invented"},
         "dst": {"kind": "param", "key": "param:07-04", "id": "p2", "product": "invented"},
         "rel": "mentions", "doc_id": "invented-manual", "page": 1, "quote": "P07-03 Pr07.04", "text": "", "aliases": []},
        {"src": {"kind": "protocol", "key": "object:6040h", "id": "o", "product": "invented"},
         "dst": {"kind": "param", "key": "param:07-03", "id": "signal-row", "product": "invented"},
         "rel": "maps_to", "doc_id": "invented-manual", "page": 1, "quote": "6040h", "text": "", "aliases": []},
        {"src": {"kind": "family", "key": "family:invented", "id": "invented", "product": "invented"},
         "dst": {"kind": "model", "key": "model:ZXQ-7A", "id": "ZXQ-7A", "product": "invented"},
         "rel": "has_model", "doc_id": "invented-manual", "page": 1, "quote": "ZXQ-7A", "text": "", "aliases": []},
    ]
    lookup = [_row("signal-row", "invented", "invented-manual", ["07-03"],
                   ["07-03", "Invented input", "Assigned by parameter 07-03."])]
    lookup[0]["header"] = ["Parameter", "Signal Name", "Description"]
    spec = [{"kind": "universe", "product": "invented", "model": "ZXQ-7A"}]
    enriched = graph_r._combined_link_edges(edges, lookup, spec)
    monkeypatch.setattr(graph_r.graph1, "_LOADED_EDGES", enriched)
    graph_r.graph1._INDEX_CACHE.clear()

    assert "param:07-03" in graph_r.graph1.link("07-03", ["invented"])
    assert "param:07-03" in graph_r.graph1.link("07.03", ["invented"])
    assert "param:07-03" in graph_r.graph1.link("P07-03", ["invented"])
    assert "param:07-03" in graph_r.graph1.link("Pr07.03", ["invented"])
    assert "object:6040h" in graph_r.graph1.link("0x6040", ["invented"])
    assert "object:6040h" in graph_r.graph1.link("Object 6040", ["invented"])
    assert "object:6040h" not in graph_r.graph1.link("motor speed 6040 rpm", ["invented"])
    assert "param:07-03" not in graph_r.graph1.link("motor speed 0703 rpm", ["invented"])
    model_node = next(e["src"] for e in enriched if e["src"]["kind"] == "family")
    assert "INVENTED series" not in model_node["aliases"]
    assert "INVENTED 系列" not in model_node["aliases"]
    assert "model:ZXQ-7A" in graph_r.graph1.link("ZXQ-7A", ["invented"])
    assert "param:07-03" in graph_r.graph1.link("Invented input", ["invented"])


def test_combined_loader_keeps_family_edges_and_adds_protocol_copy(monkeypatch):
    edges = []
    for family, identity in (("family-a", "P1"), ("family-b", "P2")):
        edges.append({"src": {"kind": "protocol", "key": "object:6040h", "id": "O1", "product": family},
                      "dst": {"kind": "param", "key": "param:07-03", "id": identity, "product": family},
                      "rel": "maps_to", "doc_id": "canopen-zh", "page": 1,
                      "quote": "6040h", "text": "", "aliases": []})
    enriched = graph_r._combined_link_edges(edges, [], [])
    family_edges = [e for e in enriched if e["src"]["product"] in {"family-a", "family-b"}]
    protocol_edges = [e for e in enriched if e["src"]["product"] == "canopen"]
    assert {e["src"]["product"] for e in family_edges} == {"family-a", "family-b"}
    assert len(protocol_edges) == 2
    assert all(e["src"]["product"] == e["dst"]["product"] == "canopen" for e in protocol_edges)
    assert all(e["src"]["product"] == "family-a" for e in edges[:1])

    merged = graph_r.graph1._merge_facts(enriched)
    monkeypatch.setattr(graph_r.graph1, "_LOADED_EDGES", merged)
    graph_r.graph1._INDEX_CACHE.clear()
    assert "object:6040h" in graph_r.graph1.link("Object 6040", ["family-a"])
    assert "object:6040h" in graph_r.graph1.link("Object 6040", ["family-b"])
    # Both family edges remain independently addressable after fact merging.
    assert {f["src"]["product"] for f in merged if f["rel"] == "maps_to"} == {"family-a", "family-b", "canopen"}
    assert "object:6040h" in graph_r.graph1.link("Object 6040", ["canopen"])


def test_parameter_name_links_parameter_without_matching_each_address(monkeypatch):
    row = _row("P", "invented", "invented-manual", ["07-03", "6040h"],
               ["07-03", "Invented input", "6040h"])
    row["header"] = ["ID", "Name", "Register EEP"]
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: " ".join(row["row"])})
    edges, _ = graph_r.derive([row], [])
    enriched = graph_r._combined_link_edges(edges, [row], [])
    monkeypatch.setattr(graph_r.graph1, "_LOADED_EDGES", enriched)
    graph_r.graph1._INDEX_CACHE.clear()
    assert graph_r.graph1.link("Invented input", ["invented"]) == ["param:07-03"]
    assert "object:6040h" in graph_r.graph1.link("Object 6040", ["invented"])


def test_offline_combined_measures_graph_r_edges(monkeypatch, tmp_path):
    import retrieve

    item = {"type": "reasoning", "id": "synthetic-hit", "question": "q",
            "gold": [{"doc_id": "d", "page": 1}]}
    monkeypatch.setattr(graph_r, "ROOT", tmp_path)
    monkeypatch.setattr(graph_r, "_read_jsonl", lambda _path: [item])
    monkeypatch.setattr(graph_r.reason, "resolve_products", lambda _question: ["p"])

    class Analyzer:
        def __init__(self, _config):
            pass

        def route(self, _question):
            return ["p"]

    monkeypatch.setattr(retrieve, "Analyzer", Analyzer)
    graph_state = {"combined": False}

    def fake_load(combined=False, graph1_only=False):
        graph_state["combined"] = combined and not graph1_only
        return []

    monkeypatch.setattr(graph_r, "load", fake_load)
    monkeypatch.setattr(graph_r.graph1, "pages",
                        lambda *_args: [("d", 1)] if graph_state["combined"] else [])

    result = graph_r.offline(combined=True)
    measured = result["sets"]["eval/reason1/ai_dev.jsonl"]
    assert measured["before_graph1"]["hit_all"] == 0
    assert measured["after_graph1_plus_graph_r"]["hit_all"] == 1
    assert measured["hit_all_gained"] == ["synthetic-hit"]
