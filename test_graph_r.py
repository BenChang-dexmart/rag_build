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
    assert ("maps_to", "L3", "L1") in rels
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


def test_family_wide_manual_can_link_each_product_scope(monkeypatch):
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: "1400h NET-IN assigned by parameter 01-01"})
    rows = [_row("O1", "canopen", "canopen-en", ["1400h"], ["1400h", "NET-IN", "assigned by parameter 01-01"]),
            _row("P1", "family-a", "a-manual", ["01-01"], ["01-01", "Setting."]),
            _row("P2", "family-b", "b-manual", ["01-01"], ["01-01", "Setting."])]
    edges, _ = graph_r.derive(rows, [])
    mapped = [e for e in edges if e["rel"] == "maps_to"]
    assert {e["src"]["product"] for e in mapped} == {"family-a", "family-b"}


def test_maps_to_requires_mapping_language_and_quoted_parameter(monkeypatch):
    quote = "| 1400h | NET-IN | Assigned by parameter 01-01; unrelated note 01-02. |"
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: "1400h NET-IN Assigned by parameter 01-01; unrelated note 01-02."})
    row = _row("O1", "p1", "protocol", ["1400h"],
               ["1400h", "NET-IN", "Assigned by parameter 01-01; unrelated note 01-02."])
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


def test_family_wide_targets_skip_reserved_and_match_printed_name(monkeypatch):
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
        _row("named", "p1", "manual", ["01-01"], ["01-01", "數位輸入信號", "Assigned by parameter 01-01."]),
        _row("description-only", "p1", "manual", ["01-01"], ["01-01", "", "NET-IN signal assigned by parameter 01-01."]),
    ]
    monkeypatch.setattr(graph_r.spec_v3, "pages", lambda _doc: {1: " ".join(rows[0]["row"])})
    edges, _ = graph_r.derive(rows, [])
    assigned = [e for e in edges if e["rel"] == "assigned_by"]
    assert assigned
    assert {e["src"]["key"] for e in assigned} == {"signal:數位輸入信號"}
    assert all(e["src"]["id"] == "named" for e in assigned)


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
