"""Program-derived Graph-R edges and graph-only offline comparison.

Build with ``DEXRAG_MVP=3 python3 graph_r.py --build``.  The emitted edges
retain Graph-1's src/rel/dst/provenance shape; endpoint ``id`` fields point
back to lookup_v3/spec_v3 records rather than duplicating parameter values.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import graph1
import lookup_v3
import mvp4
import mvp_index
import reason
import spec_v3

ROOT = Path(__file__).resolve().parent
LOOKUP = ROOT / "index/lookup_v3.jsonl"
SPEC = ROOT / "index/spec_v3.jsonl"
GRAPH1 = ROOT / "index/graph1.jsonl"
OUT = ROOT / "index/graph_r.jsonl"
REPORT = ROOT / "index/graph_r_report.json"
EXPORT = ROOT / "index/graph_r_export"
PARTS = ROOT / "eval/graph1/parts_r"
PARAM_RX = re.compile(r"(?<![0-9.])([0-9]{2}-[0-9]{2})(?![0-9])")
HEX_RX = re.compile(r"(?<![A-Za-z0-9])(?:0x[0-9a-f]{1,4}|[0-9a-f]{3,4}h)(?![A-Za-z0-9])", re.I)
FAMILY_WIDE = {"canopen", "cia402"}
_MAP_CUES = re.compile(
    r"\b(?:map(?:s|ped|ping)?|correspond(?:s|ing)?|assign(?:ed|s|ing)?|"
    r"set\s+by|read\s+from|write\s+to|suppl(?:y|ies|ied)|"
    r"determin(?:e|es|ed|ing)|initial(?:ly)?|default)\b|"
    r"對應|映射|映射至|設定|指定|分配|讀取|寫入|初始(?:值)?|預設(?:值)?",
    re.I,
)


def _object_parameter_refs(quote: str) -> list[str]:
    """Return parameters explicitly related to the object in this quoted row.

    Do not inspect lookup headers: they can carry neighboring table context and
    caused unrelated object rows to inherit every parameter in a section.
    A parameter mention must also sit near a mapping/configuration predicate.
    """
    refs = []
    for match in PARAM_RX.finditer(quote):
        context = quote[max(0, match.start() - 42):min(len(quote), match.end() + 42)]
        # Conditions and influence are relations, but they do not map an
        # object to a parameter value/address.
        if re.search(r"effective\s+when|affected\s+by|僅在|只有在|受.{0,8}影響", context, re.I):
            continue
        if _MAP_CUES.search(context):
            refs.append(match.group(1).lower())
    return list(dict.fromkeys(refs))


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


def _flat(row: dict) -> str:
    return " ".join(str(x) for x in [*row.get("header", []), *row.get("row", [])])


def _quote(row: dict) -> str:
    # Markdown pipes are accepted by the same normalizer used by graph1.valid.
    return "| " + " | ".join(str(x) for x in row.get("row", [])) + " |"


def _page_ok(doc: str, page: int, quote: str) -> tuple[bool, str]:
    try:
        text = spec_v3.pages(doc).get(int(page))
    except (OSError, KeyError, TypeError, ValueError):
        return False, "no such doc"
    if text is None:
        return False, "no such page"
    if not mvp4.has(mvp_index.ws(quote), text):
        return False, "quote not on page"
    return True, ""


def _node(kind: str, key: str, identity: str, product: str | None = None) -> dict:
    result = {"kind": kind, "key": key, "id": identity}
    if product is not None:
        result["product"] = product
    return result


def _edge(src: dict, rel: str, dst: dict, row: dict, text: str, quote: str) -> dict:
    return {"src": src, "rel": rel, "dst": dst, "text": text,
            "doc_id": row["doc_id"], "page": int(row["page"]),
            "quote": quote, "aliases": []}


def _param_key(value: str) -> str:
    return "param:" + value.lower()


def _slug(value: str) -> str:
    # Keep Unicode letters (including CJK) so distinct printed labels do not
    # collapse to the same generic ASCII slug.
    value = re.sub(r"[^\w]+", "-", value.casefold(), flags=re.UNICODE).strip("-_")
    return value or "signal"


def _column_indexes(row: dict, pattern: re.Pattern[str]) -> list[int]:
    return [i for i, header in enumerate(row.get("header", []))
            if pattern.search(str(header))]


_NAME_COLUMN = re.compile(r"\bname\b|名稱|名稱/型號|參數名稱|信號名稱|訊號名稱", re.I)
_DESCRIPTION_COLUMN = re.compile(
    r"\b(?:description|contents?|remarks?|notes?|function|meaning)\b|說明|內容|備註|功能|描述|作用", re.I
)


def _parameter_surfaces(value: str) -> list[str]:
    """Search spellings for a canonical parameter number."""
    match = re.fullmatch(r"\s*(?:p(?:r)?\s*)?(\d{2})[-.]?(\d{2})\s*", value, re.I)
    if not match:
        return []
    a, b = match.groups()
    # Keep identifier-like spellings and explicitly named forms. A bare
    # 0901 alias would also match unrelated values such as 0901 rpm.
    return [f"P{a}-{b}", f"Pr{a}.{b}", f"parameter {a}-{b}", f"參數 {a}-{b}"]


def _object_surfaces(value: str) -> list[str]:
    """Search spellings for an object dictionary index."""
    token = value.strip()
    match = re.fullmatch(r"(?:0x([0-9a-f]{1,4})|([0-9a-f]{3,4})h)", token, re.I)
    if not match:
        return []
    digits = next(part for part in match.groups() if part is not None).lower()
    surfaces = [f"{digits}h", f"0x{digits}"]
    if len(digits) == 4:
        # Four-digit bare indexes are useful only when query text identifies
        # them as object-dictionary indexes. graph1 matches aliases as spans,
        # so include the cue and number together in either order.
        surfaces.extend((f"object {digits}", f"object index {digits}", f"index {digits}",
                         f"{digits} object", f"{digits} index", f"物件 {digits}",
                         f"物件{digits}", f"索引 {digits}", f"索引{digits}",
                         f"{digits} 物件", f"{digits} 索引"))
    return list(dict.fromkeys(surfaces))


def _combined_link_edges(edges: list[dict], lookup_rows: list[dict], spec_rows: list[dict]) -> list[dict]:
    """Add searchable aliases sourced from verified lookup/spec rows."""
    result = [dict(edge) for edge in edges]
    model_names: dict[str, list[str]] = defaultdict(list)
    lookup_names: dict[str, list[str]] = defaultdict(list)
    for row in lookup_rows:
        identity, name = str(row.get("id", "")), _name_cell(row)
        if identity and name:
            lookup_names[identity].append(name)
    for row in spec_rows:
        if row.get("kind") == "universe" and row.get("model"):
            model_names[str(row.get("product", ""))].append(str(row["model"]))

    protocol_copies = []
    for edge in result:
        doc = str(edge.get("doc_id", ""))
        protocol_scope = doc.casefold().split("-", 1)[0] if _family_wide(doc) else None
        if protocol_scope and (edge.get("src") or {}).get("product") != protocol_scope:
            # Preserve the family edge for product-named questions. Add a
            # shared protocol copy so protocol-only routing can also find it.
            copy = dict(edge)
            copy["src"] = dict(edge.get("src") or {})
            copy["dst"] = dict(edge.get("dst") or {})
            copy["src"]["product"] = protocol_scope
            copy["dst"]["product"] = protocol_scope
            protocol_copies.append(copy)
        for side in ("src", "dst"):
            node = dict(edge.get(side) or {})
            aliases = list(node.get("aliases") or [])
            key = str(node.get("key", ""))
            aliases.extend(lookup_names.get(str(node.get("id", "")), []))
            if key.startswith("param:"):
                aliases.extend(_parameter_surfaces(key.split(":", 1)[1]))
            elif key.startswith("object:"):
                aliases.extend(_object_surfaces(key.split(":", 1)[1]))
            elif node.get("kind") == "family":
                aliases.extend(model_names.get(str(node.get("product", "")), []))
            node["aliases"] = list(dict.fromkeys(str(alias) for alias in aliases if alias))
            edge[side] = node

    for edge in protocol_copies:
        for side in ("src", "dst"):
            node = dict(edge.get(side) or {})
            aliases = list(node.get("aliases") or [])
            key = str(node.get("key", ""))
            aliases.extend(lookup_names.get(str(node.get("id", "")), []))
            if key.startswith("param:"):
                aliases.extend(_parameter_surfaces(key.split(":", 1)[1]))
            elif key.startswith("object:"):
                aliases.extend(_object_surfaces(key.split(":", 1)[1]))
            node["aliases"] = list(dict.fromkeys(str(alias) for alias in aliases if alias))
            edge[side] = node
    return result + protocol_copies


def _name_cell(row: dict) -> str:
    cells = row.get("row", [])
    indexes = _column_indexes(row, _NAME_COLUMN)
    return str(cells[indexes[0]]).strip() if indexes and indexes[0] < len(cells) else ""


def _description_text(row: dict) -> str:
    """Text from description columns only, excluding table keys and labels."""
    cells = row.get("row", [])
    indexes = _column_indexes(row, _DESCRIPTION_COLUMN)
    name_indexes = set(_column_indexes(row, _NAME_COLUMN))
    indexes = [i for i in indexes if i < len(cells) and i not in name_indexes]
    # Lookup exports occasionally omit the final description header, or have
    # a shortened header row. In those cases the last cell is the only safe
    # description candidate; the first cell remains the key/range cell.
    if not indexes and len(cells) > 1:
        indexes = [len(cells) - 1]
    return " ".join(str(cells[i]) for i in dict.fromkeys(indexes))


def _reserved_parameter(row: dict) -> bool:
    name = re.sub(r"<[^>]*>", " ", _name_cell(row)).strip()
    return bool(re.fullmatch(r"(?:reserved|保留)(?:\s*\([^)]*\))?", name, re.I))


def _printed_parameter_name(text: str, parameter: str) -> str:
    """Return an explicit label attached to a parameter reference, if any."""
    escaped = re.escape(parameter)
    patterns = (
        rf"{escaped}\s*\(([^)]{{2,100}})\)",
        rf"(?:parameter|參數)\s+([^,;，；()\n]{{2,100}}?)\s*\(?\s*{escaped}\b",
    )
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            label = re.sub(r"<[^>]*>", " ", match.group(1)).strip(" :-")
            if label and not re.fullmatch(r"(?:parameter|參數|value|值)", label, re.I):
                return label.casefold()
    return ""


def _same_name(left: str, right: str) -> bool:
    clean = lambda value: re.sub(r"[^\w]+", "", value.casefold(), flags=re.UNICODE)
    a, b = clean(left), clean(right)
    return bool(a and b and (a == b or a in b or b in a))


def _family_wide(doc_id: str) -> bool:
    stem = doc_id.casefold().split("-", 1)[0]
    return stem in FAMILY_WIDE or doc_id.casefold() == "cia402"


def derive(lookup_rows: list[dict], spec_rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """Return candidate program edges and explicit drop records with reasons."""
    by_param: dict[tuple[str, str], list[dict]] = defaultdict(list)
    by_param_any_product: dict[str, list[dict]] = defaultdict(list)
    for row in lookup_rows:
        for key in row.get("key", []):
            if PARAM_RX.fullmatch(str(key)):
                by_param[(str(row.get("product", "")), str(key).lower())].append(row)
                by_param_any_product[str(key).lower()].append(row)

    candidates: list[dict] = []
    drops: list[dict] = []

    def offer(edge: dict, relation: str) -> None:
        src, dst = edge.get("src", {}), edge.get("dst", {})
        if src.get("kind") == dst.get("kind") and src.get("key") == dst.get("key"):
            drops.append({"doc_id": edge.get("doc_id", "unknown"), "rel": relation,
                          "reason": "self-loop"})
            return
        ok, why = _page_ok(edge["doc_id"], edge["page"], edge["quote"])
        if ok:
            candidates.append(edge)
        else:
            drops.append({"doc_id": edge.get("doc_id", "unknown"), "rel": relation, "reason": why})

    def targets_for(row: dict, product: str, parameter: str) -> list[dict]:
        if _family_wide(str(row.get("doc_id", ""))):
            targets = by_param_any_product.get(parameter, [])
            printed_name = _printed_parameter_name(_quote(row), parameter)
            if printed_name:
                targets = [target for target in targets
                           if not _reserved_parameter(target)
                           and _same_name(printed_name, _name_cell(target))]
            else:
                targets = [target for target in targets if not _reserved_parameter(target)]
            return targets
        return by_param.get((product, parameter), [])

    for row in lookup_rows:
        product = str(row.get("product", ""))
        doc = str(row.get("doc_id", ""))
        text = _description_text(row)
        quote = _quote(row)
        own_params = [str(k).lower() for k in row.get("key", []) if PARAM_RX.fullmatch(str(k))]
        # A lookup row may have been expanded from a parameter range. Its key
        # and first cell enumerate the range members, not relationships.
        source_params = set(own_params)
        cells = row.get("row", [])
        if cells:
            source_params.update(m.group(1).lower() for m in PARAM_RX.finditer(str(cells[0])))

        # A parameter record that cites another parameter creates a directed
        # relation. Conditional wording is explicit; all other references are
        # represented as mentions.
        if own_params:
            refs = list(dict.fromkeys(m.group(1).lower() for m in PARAM_RX.finditer(text)
                                       if m.group(1).lower() not in source_params))
            condition = bool(re.search(r"\b(?:only when|when|if|provided that|unless|only if|depends? on|conditional on)\b|僅當|只有|當.{0,12}(?:時|才)|依據|取決於", text, re.I))
            for source_param in own_params:
                for target_param in refs:
                    if source_param == target_param:
                        continue
                    targets = targets_for(row, product, target_param)
                    if not targets:
                        drops.append({"doc_id": doc or "unknown", "rel": "param mentions param", "reason": "target parameter record missing"})
                        continue
                    for target in targets:
                        rel = "depends_on" if condition else "mentions"
                        edge_product = str(target.get("product", product)) if _family_wide(doc) else product
                        offer(_edge(_node("param", _param_key(source_param), str(row.get("id", "")), edge_product),
                                    rel, _node("param", _param_key(target_param), str(target.get("id", "")), edge_product),
                                    row, f"Parameter {source_param} {rel.replace('_', ' ')} parameter {target_param}.", quote), rel)

        # Protocol-object keyed records can explicitly map to parameter rows.
        object_keys = [str(k) for k in row.get("key", []) if HEX_RX.fullmatch(str(k))]
        # Object mappings must be supported by the actual row quote, not a
        # repeated section/header field or mere co-occurrence in a passage.
        # Parameter mentions need explicit mapping/configuration language in
        # the quote (e.g. "initial value from parameter 09-29"). A row key on
        # its own is not enough: expanded table ranges can cross-pair every
        # address and parameter in the same row.
        mentioned_params = _object_parameter_refs(text)
        for object_key in object_keys:
            for target_param in mentioned_params:
                targets = targets_for(row, product, target_param)
                if not targets:
                    drops.append({"doc_id": doc or "unknown", "rel": "maps_to", "reason": "target parameter record missing"})
                    continue
                for target in targets:
                    edge_product = str(target.get("product", product)) if _family_wide(doc) else product
                    offer(_edge(_node("protocol", "object:" + object_key.casefold(), str(row.get("id", "")), edge_product),
                                "maps_to", _node("param", _param_key(target_param), str(target.get("id", "")), edge_product),
                                row, f"Protocol object {object_key} maps to parameter {target_param}.", quote), "maps_to")

        # NET-IN / NET-OUT and similarly named assignment rows identify a
        # signal by its printed label and the parameter that configures it.
        label = _name_cell(row)
        if not re.search(r"\b(?:NET[- ]?(?:IN|OUT)|signal|input function|output function)\b|訊號|信號|輸入功能|輸出功能", label, re.I):
            label = ""
        assignment = bool(label and (re.search(r"\b(?:assigned|assign|assignment|set by|parameter)\b|指定|分配|設定", text, re.I)))
        if assignment:
            targets = [p for p in own_params]
            # Object-key rows may state the setting parameter directly.
            targets += mentioned_params
            for target_param in dict.fromkeys(targets):
                param_rows = targets_for(row, product, target_param)
                if not param_rows:
                    drops.append({"doc_id": doc or "unknown", "rel": "assigned_by", "reason": "target parameter record missing"})
                    continue
                for target in param_rows:
                    edge_product = str(target.get("product", product)) if _family_wide(doc) else product
                    offer(_edge(_node("signal", "signal:" + _slug(label), str(row.get("id", "")), edge_product),
                                "assigned_by", _node("param", _param_key(target_param), str(target.get("id", "")), edge_product),
                                row, f"{label} is assigned by parameter {target_param}.", quote), "assigned_by")

    for row in spec_rows:
        if row.get("kind") != "universe":
            continue
        product, model = str(row.get("product", "")), str(row.get("model", ""))
        quote = str(row.get("quote", model))
        edge = _edge(_node("family", "family:" + product, product, product), "has_model",
                     _node("model", "model:" + model, model, product), row,
                     f"Product family {product} includes model {model}.", quote)
        offer(edge, "has_model")
    return candidates, drops


def _git_version() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
                              capture_output=True, text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _merge_exact(edges: list[dict]) -> list[dict]:
    """Deduplicate identical provenances without joining across product scope."""
    out, seen = [], set()
    for e in edges:
        src, dst = e.get("src", {}), e.get("dst", {})
        family = src.get("product", "")
        key = (src.get("kind"), src.get("key"), family, e.get("rel"), dst.get("kind"), dst.get("key"),
               e.get("doc_id"), e.get("page"), e.get("quote"))
        if key not in seen:
            seen.add(key)
            out.append(e)
    return out


def build() -> dict:
    lookup_rows = _read_jsonl(LOOKUP) or lookup_v3.load()
    spec_rows = _read_jsonl(SPEC) or spec_v3.load()
    candidates, drops = derive(lookup_rows, spec_rows)
    kept = _merge_exact(candidates)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in kept), "utf-8")

    counts: dict[str, dict] = defaultdict(lambda: {"kept": 0, "dropped": 0, "reasons": {}})
    rel_counts = Counter()
    for e in kept:
        counts[e["doc_id"]]["kept"] += 1
        rel_counts[e["rel"]] += 1
    for d in drops:
        info = counts[d["doc_id"]]
        info["dropped"] += 1
        info["reasons"][d["reason"]] = info["reasons"].get(d["reason"], 0) + 1

    # CSV exports include explicit node records deduced from edge endpoints.
    nodes = {}
    for e in kept:
        for side in ("src", "dst"):
            n = dict(e[side])
            nodes[(n.get("kind"), n.get("id"), n.get("key"), n.get("product"))] = n
    EXPORT.mkdir(parents=True, exist_ok=True)
    with (EXPORT / "nodes.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["kind", "id", "key", "product"])
        w.writeheader()
        for n in sorted(nodes.values(), key=lambda x: (x.get("kind", ""), x.get("product", ""), x.get("key", ""), x.get("id", ""))):
            w.writerow({k: n.get(k, "") for k in w.fieldnames})
    with (EXPORT / "edges.csv").open("w", newline="", encoding="utf-8") as f:
        fields = ["src_kind", "src_id", "src_key", "rel", "dst_kind", "dst_id", "dst_key", "doc_id", "page", "text", "quote", "aliases"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for e in kept:
            w.writerow({"src_kind": e["src"].get("kind"), "src_id": e["src"].get("id"), "src_key": e["src"].get("key"),
                        "rel": e["rel"], "dst_kind": e["dst"].get("kind"), "dst_id": e["dst"].get("id"), "dst_key": e["dst"].get("key"),
                        "doc_id": e["doc_id"], "page": e["page"], "text": e["text"], "quote": e["quote"],
                        "aliases": json.dumps(e.get("aliases", []), ensure_ascii=False)})

    report = {"version": {"git": _git_version(), "date": dt.date.today().isoformat()},
              "inputs": {"lookup": str(LOOKUP.relative_to(ROOT)), "spec": str(SPEC.relative_to(ROOT))},
              "totals": {"kept": len(kept), "dropped": len(drops)},
              "relations": dict(sorted(rel_counts.items())),
              "manuals": {k: counts[k] for k in sorted(counts)}}
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", "utf-8")
    return report


def load(combined: bool = False, graph1_only: bool = False) -> list[dict]:
    """Load edge sets through Graph-1's existing page indexing and traversal."""
    if graph1_only:
        rows = _read_jsonl(GRAPH1)
    else:
        rows = _read_jsonl(OUT)
        if combined:
            rows = _combined_link_edges(_read_jsonl(GRAPH1) + rows,
                                        _read_jsonl(LOOKUP) or lookup_v3.load(),
                                        _read_jsonl(SPEC) or spec_v3.load())
    merged = graph1._merge_facts(rows)
    graph1._LOADED_EDGES = merged
    graph1._INDEX_CACHE.clear()
    graph1._index_for(merged)
    return merged


def offline(combined: bool = False) -> dict:
    """Compare Graph-1 against Graph-1 + Graph-R with offline_check routing."""
    import retrieve
    analyzer = retrieve.Analyzer(retrieve.DEFAULT)
    # Establish the requested measurement graph before reading any set. In
    # combined mode the first pass below must observe Graph-1 + Graph-R.
    load(combined=combined)
    files = [ROOT / "eval/reason1/ai_dev.jsonl", ROOT / "eval/graph1/dev_g3.jsonl",
             ROOT / "eval/graph1/dev_g4.jsonl"]
    result = {"mode": "graph1+graph_r" if combined else "graph1", "sets": {}}
    for path in files:
        rows = _read_jsonl(path)
        measured = []
        for item in rows:
            if item.get("type") != "reasoning":
                continue
            # Match eval/graph1/offline_check.py exactly: explicit product
            # resolution first, then the DEFAULT retrieval rule router.
            products = reason.resolve_products(item["question"]) or analyzer.route(item["question"])
            pages = graph1.pages(item["question"], products)
            found = {(str(row[0]), int(row[1])) for row in pages}
            gold = {(str(row["doc_id"]), int(row["page"])) for row in item.get("gold", [])
                    if row.get("doc_id") is not None and row.get("page") is not None}
            first4 = {(str(row[0]), int(row[1])) for row in pages[:4]}
            measured.append((item.get("id", ""), bool(found & gold), bool(first4 & gold)))
        def summary(values):
            return {
                "n": len(values),
                "hit_all": sum(row[1] for row in values),
                "hit_4": sum(row[2] for row in values),
                "hit_all_ids": [row[0] for row in values if row[1]],
                "miss_all_ids": [row[0] for row in values if not row[1]],
                "hit_4_ids": [row[0] for row in values if row[2]],
                "miss_4_ids": [row[0] for row in values if not row[2]],
            }
        # Capture Graph-1 baseline and combined results using graph1.pages.
        after = summary(measured)
        if combined:
            load(graph1_only=True)
            before_rows = []
            for item in rows:
                if item.get("type") != "reasoning":
                    continue
                products = reason.resolve_products(item["question"]) or analyzer.route(item["question"])
                pages = graph1.pages(item["question"], products)
                found = {(str(row[0]), int(row[1])) for row in pages}
                gold = {(str(row["doc_id"]), int(row["page"])) for row in item.get("gold", [])
                        if row.get("doc_id") is not None and row.get("page") is not None}
                first4 = {(str(row[0]), int(row[1])) for row in pages[:4]}
                before_rows.append((item.get("id", ""), bool(found & gold), bool(first4 & gold)))
            before = summary(before_rows)
            result["sets"][str(path.relative_to(ROOT))] = {
                "before_graph1": before,
                "after_graph1_plus_graph_r": after,
                "hit_all_lost": sorted(set(before["hit_all_ids"]) - set(after["hit_all_ids"])),
                "hit_all_gained": sorted(set(after["hit_all_ids"]) - set(before["hit_all_ids"])),
                "hit_4_lost": sorted(set(before["hit_4_ids"]) - set(after["hit_4_ids"])),
                "hit_4_gained": sorted(set(after["hit_4_ids"]) - set(before["hit_4_ids"])),
            }
            load(combined=True)
        else:
            result["sets"][str(path.relative_to(ROOT))] = after
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true", help="derive edges, report, and CSV exports")
    parser.add_argument("--offline", action="store_true", help="measure graph-only offline hit rates")
    parser.add_argument("--combined", action="store_true", help="include Graph-1 when loading/measuring")
    args = parser.parse_args()
    if args.build:
        print(json.dumps(build(), ensure_ascii=False, indent=2))
    if args.offline:
        print(json.dumps(offline(args.combined), ensure_ascii=False, indent=2))
    if not args.build and not args.offline:
        parser.print_help()


if __name__ == "__main__":
    main()
