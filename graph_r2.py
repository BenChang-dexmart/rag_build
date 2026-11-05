"""Graph-R item 2: extracted edges, deterministic regeneration, and validation.

Extracted edges live in ``eval/graph1/parts_r2/<doc_id>.jsonl`` (one file per
manual. ``--regenerate`` rebuilds bit meanings from their quoted source cells,
joins split condition/action checks, and reclassifies conditions whose bit
belongs to a different parameter. The same code validates, normalises and
measures the resulting edges.

Types and relations (docs/MILESTONES.md, Graph-R item 2):

* A  symptom -> possible alarm / state / cause   ``may_indicate``
     symptom -> what to check                     ``check``
* B  parameter bit field meaning                  ``bit_meaning``
     "only effective when X = ..."                ``effective_when``
     combined effect of two parameters            ``combined_with``

Every kept edge has a verbatim quote found on its page by
``spec_v3.pages`` + ``mvp4.has(mvp_index.ws())`` (the graph1/graph_r check),
a product taken from the manual (no cross-family nodes), lookup_v3 ``id`` for
parameter/object endpoints and ``applies_to`` models only when the quote
prints them.

  DEXRAG_MVP=3 python3 graph_r2.py --check dev-um-zh   validate one parts file
  DEXRAG_MVP=3 python3 graph_r2.py --regenerate       regenerate parts_r2
  DEXRAG_MVP=3 python3 graph_r2.py --keys dev          existing node keys of a product
  DEXRAG_MVP=3 python3 graph_r2.py --build             index/graph_r2.jsonl + report + CSV
  DEXRAG_MVP=3 python3 graph_r2.py --offline           graph1+graph_r vs +graph_r2
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import graph1
import graph_r
import lookup_v3
import mvp4
import mvp_index
import retrieve
import spec_v3

ROOT = Path(__file__).resolve().parent
PARTS = ROOT / "eval/graph1/parts_r2"
OUT = ROOT / "index/graph_r2.jsonl"
REPORT = ROOT / "index/graph_r2_report.json"
EXPORT = ROOT / "index/graph_r2_export"

TYPE_A = {"may_indicate", "check"}
TYPE_B = {"bit_meaning", "effective_when", "combined_with"}
RELATIONS = TYPE_A | TYPE_B

# Allowed endpoint key prefixes per relation.  ``param:NN-NN`` and
# ``object:XXXXh`` are parameter-like nodes and must resolve to lookup_v3.
_PARAM_LIKE = {"param", "object"}
SRC_PREFIX = {
    "may_indicate": {"symptom", "blink"},
    "check": {"symptom"},
    "bit_meaning": _PARAM_LIKE,
    "effective_when": _PARAM_LIKE | {"protocol", "signal"},
    "combined_with": _PARAM_LIKE,
}
DST_PREFIX = {
    "may_indicate": {"alarm", "state", "cause", "protection", "condition"},
    "check": {"check"},
    "bit_meaning": {"bit"},
    "effective_when": _PARAM_LIKE | {"signal", "condition", "state", "protocol"},
    "combined_with": _PARAM_LIKE,
}
KIND_OF_PREFIX = {"symptom": "symptom", "blink": "blink", "alarm": "alarm", "state": "state", "cause": "cause",
                  "protection": "protection", "condition": "condition", "check": "check",
                  "bit": "meaning", "param": "param", "object": "protocol",
                  "protocol": "protocol", "signal": "signal"}

# Possibility wording for symptom edges (the manual states a possibility,
# the graph must not state a certainty).
_POSSIBLE = re.compile(r"\b(?:may|might|possible|possibly|could)\b|可能|或許|或有", re.I)
_CHECK_CUE = re.compile(r"\b(?:check|verify|confirm|inspect|make sure)\b|檢查|確認|查核|查看", re.I)
_BIT_CUE = re.compile(r"\bbit\s*-?\s*\d|\bb\d+\b|位元|bit\s*field", re.I)
_BIT_GROUP = re.compile(r"\bbit(?:s)?\s*(\d{1,2}(?:(?:\s*[~\-–,，]\s*)\d{1,2})*)", re.I)
_BIT_LABEL = re.compile(
    r"\bbits?\s*(\d{1,2}(?:(?:\s*(?:[~\-–]|\bto\b)\s*(?:bits?\s*)?\d{1,2})|"
    r"(?:\s*[,，]\s*\d{1,2}))*)\s*(?:is\s*[01]\s*)?\)?\s*[:=：]", re.I)
_BIT_TEXT_LABEL = re.compile(
    r"\bbits?\s*(\d{1,2}(?:(?:\s*(?:[~\-–]|\bto\b)\s*(?:bits?\s*)?\d{1,2})|"
    r"(?:\s*[,，]\s*\d{1,2}))*)", re.I)
_BIT_CONDITION = re.compile(
    r"\b(?:when\s+)?(?:(?:parameter|param)\s*)?(\d{2}[-.]\d{2})\s+(?:when\s+)?bit\s*(\d{1,2})\s*"
    r"(?:(?:is\s+set\s+to|is|set\s+to)\s*[01]|設定為\s*[01](?:\s*時)?)\s*[:：]", re.I)
_SPLIT_CHECK_ACTION = re.compile(
    r"^(?:建議|請|將|更換|檢查|確認|查核|查看|測試|重設|調整|接上|斷開|保持|關閉|設定|"
    r"recommend|replace|check|inspect|verify|confirm|set|turn|disconnect|connect|ensure)", re.I)
_CONDITION_CUE = re.compile(
    r"\b(?:only|when|if|while|unless|valid|effective|enabled?|disabled?|takes? effect|requires?|must)\b|"
    r"僅|只有|只在|才|時|當|若|有效|無效|生效|需|須|必須|啟用|關閉", re.I)
PARAM_RX = re.compile(r"(?<![0-9.])(\d{2})[-.](\d{2})(?![0-9])")


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


def _fold(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", str(text)).casefold().split())


# ---------------------------------------------------------------- products

_DOC_PRODUCT: dict[str, str] | None = None


def doc_product(doc_id: str) -> str:
    """Product of a manual: lookup_v3 rows, then spec_v3 rows, then the doc stem.

    Family-wide manuals (canopen / cia402) are their own protocol scope, the
    same convention as graph_r's protocol copies.  graph1 edge products are
    not used: a product manual may carry shared protocol edges.
    """
    global _DOC_PRODUCT
    if graph_r._family_wide(doc_id):
        return doc_id.casefold().split("-", 1)[0]
    if _DOC_PRODUCT is None:
        found: dict[str, Counter] = defaultdict(Counter)
        for path in (graph_r.LOOKUP, graph_r.SPEC):
            known = set(found)  # lookup_v3 wins; spec_v3 only fills manuals it lacks
            for row in _read_jsonl(path):
                doc = str(row.get("doc_id"))
                if row.get("product") and doc not in known:
                    found[doc][str(row.get("product")).casefold()] += 1
        _DOC_PRODUCT = {doc: c.most_common(1)[0][0] for doc, c in found.items() if c}
    return _DOC_PRODUCT.get(doc_id) or doc_id.casefold().split("-", 1)[0]


def _product_docs(product: str) -> list[str]:
    docs = sorted(p.stem for p in spec_v3.SRC.glob("*.md"))
    return [d for d in docs if doc_product(d) == product]


# ------------------------------------------------------------------ lookups

_LOOKUP_ROWS: list[dict] | None = None


def _lookup_rows() -> list[dict]:
    global _LOOKUP_ROWS
    if _LOOKUP_ROWS is None:
        _LOOKUP_ROWS = _read_jsonl(graph_r.LOOKUP) or lookup_v3.load()
    return _LOOKUP_ROWS


def _norm_identifier(prefix: str, suffix: str) -> str | None:
    if prefix == "param":
        m = re.fullmatch(r"\s*(?:p(?:r)?\s*)?(\d{2})[-.](\d{2})\s*", suffix, re.I)
        return f"{m.group(1)}-{m.group(2)}" if m else None
    if prefix == "object":
        m = re.fullmatch(r"\s*(?:0x([0-9a-f]{1,4})|([0-9a-f]{3,4})h)\s*", suffix, re.I)
        if not m:
            return None
        digits = (m.group(1) or m.group(2)).upper()
        return f"{int(digits, 16):04X}h" if len(digits) >= 3 else None
    return None


def resolve_id(prefix: str, identifier: str, product: str, doc_id: str, page: int,
               rows: list[dict] | None = None) -> str | None:
    """lookup_v3 id for a parameter/object of one product (same page > doc > product)."""
    rows = _lookup_rows() if rows is None else rows
    want = identifier.casefold()
    best, rank = None, 9
    for row in rows:
        if str(row.get("product")) != product:
            continue
        keys = [str(k).casefold() for k in row.get("key", [])]
        if want not in keys:
            continue
        r = 0 if (row.get("doc_id") == doc_id and int(row.get("page", -1)) == int(page)) else \
            1 if row.get("doc_id") == doc_id else 2
        if r < rank:
            best, rank = str(row.get("id", "")), r
    return best


def _identifier_surfaces(prefix: str, identifier: str) -> list[str]:
    if prefix == "param":
        a, b = identifier.split("-")
        return [f"{a}-{b}", f"{a}.{b}"]
    digits = identifier[:-1]
    out = [f"{digits}h", f"0x{digits}"]
    if digits.startswith("0"):
        out += [f"{digits[1:]}h", f"0x{digits[1:]}"]
    return out


def _mentions(text: str, prefix: str, identifier: str) -> bool:
    folded = _fold(text)
    for s in _identifier_surfaces(prefix, identifier):
        if re.search(rf"(?<![0-9a-z]){re.escape(s.casefold())}(?![0-9a-z])", folded):
            return True
    return False


def _bit_numbers(value: str) -> list[int]:
    numbers = [int(x) for x in re.findall(r"\d{1,2}", value)]
    if len(numbers) == 2 and re.search(r"[~\-–]|\bto\b", value, re.I):
        lo, hi = numbers
        return list(range(lo, hi + 1)) if lo <= hi else []
    return numbers


def _bit_target(raw: dict) -> list[int]:
    key = str((raw.get("dst") or {}).get("key", ""))
    suffix = key.rsplit(".bit", 1)[-1]
    return _bit_numbers(suffix)


def _bit_label_numbers(value: str) -> list[int]:
    """Expand one source label such as ``0-7`` or ``0,1`` to bit numbers."""
    out = []
    for part in re.split(r"\s*[,，]\s*", re.sub(r"\bbit\s*", "", value, flags=re.I)):
        numbers = [int(x) for x in re.findall(r"\d{1,2}", part)]
        if len(numbers) == 2 and re.search(r"[~\-–]|\bto\b", part, re.I):
            lo, hi = numbers
            if lo <= hi:
                out.extend(range(lo, hi + 1))
        else:
            out.extend(numbers)
    return sorted(set(out))


def _bit_text_numbers(text: str) -> set[int]:
    found = set()
    for match in _BIT_TEXT_LABEL.finditer(text):
        # A value such as "0: 1 bit 1: 2 bits" describes bit widths; its
        # second "1" is an enum value, not another BitN label.
        before = text[:match.start()]
        after = text[match.end():]
        if (re.search(r"\b\d+\s*:\s*\d+\s*$", before)
                and re.match(r"\s*:", after)):
            continue
        found.update(_bit_label_numbers(match.group(1)))
    return found


def _bit_cell_value(raw: dict) -> str:
    """Extract only the quoted field belonging to this bit or bit group."""
    target = _bit_target(raw)
    if not target:
        raise ValueError("bit destination has no bit number")
    quote = retrieve.NOTE_RX.sub("", str(raw.get("quote", "")))
    wanted = set(target)

    # Some parameter tables express a bit's two states as "When NN-NN BitN is
    # 0/1" blocks instead of a BitN=value cell. Keep both blocks from that
    # parameter's table cell together.
    conditions = [m for m in _BIT_CONDITION.finditer(quote)
                  if int(m.group(2)) in wanted]
    if conditions:
        owners = {re.sub(r"[.]", "-", m.group(1)) for m in conditions}
        if len(owners) != 1 or wanted != {int(m.group(2)) for m in conditions}:
            raise ValueError("ambiguous conditional bit cell")
        start = conditions[0].start()
        end = quote.find("|", start)
        if end < 0:
            end = len(quote)
        value = quote[start:end].strip()
    else:
        matches = []
        for match in _BIT_LABEL.finditer(quote):
            numbers = _bit_label_numbers(match.group(1))
            if wanted.issubset(numbers):
                matches.append((match, set(numbers)))
        if not matches:
            raise ValueError("quote has no source bit cell for destination")
        exact = [(m, ns) for m, ns in matches if ns == wanted]
        candidates = exact or matches
        if len(candidates) != 1 and not exact:
            raise ValueError("quote has ambiguous source bit cells for destination")
        # Preserve the first exact cell if the source table repeats a bit
        # number; later duplicate labels are not allowed to contaminate it.
        match = candidates[0][0]
        next_label = _BIT_LABEL.search(quote, match.end())
        next_bar = quote.find("|", match.end())
        next_label_start = next_label.start() if next_label else -1
        if next_label_start >= 0:
            br_start = quote.rfind("<br", match.end(), next_label_start)
            if br_start >= 0:
                next_label_start = br_start
        ends = [p for p in (next_label_start, next_bar) if p >= 0]
        end = min(ends) if ends else len(quote)
        value = quote[match.end():end].strip()

    value = re.sub(r"(?i)<br\s*/?>", " ", value)
    value = re.sub(r"\s+", " ", value).strip(" \t\r\n,，;；|:：=")
    if not value:
        raise ValueError("source bit cell has no meaning")
    return value


def _bit_text(raw: dict) -> str:
    source = str((raw.get("src") or {}).get("key", ""))
    prefix, _, owner = source.partition(":")
    label = "Object" if prefix == "object" else "Parameter" if prefix == "param" else prefix.title()
    target = _bit_target(raw)
    bit_label = f"bit {target[0]}" if len(target) == 1 else f"bits {target[0]}-{target[-1]}"
    return f"{label} {owner} {bit_label} meaning: {_bit_cell_value(raw)}."


def _repair_conditional_bit_owner(raw: dict) -> bool:
    """Represent cross-parameter bit conditions as effective_when edges."""
    target = set(_bit_target(raw))
    if not target:
        return False
    quote = retrieve.NOTE_RX.sub("", str(raw.get("quote", "")))
    matches = [m for m in _BIT_CONDITION.finditer(quote) if {int(m.group(2))} == target]
    owners = {re.sub(r"[.]", "-", m.group(1)) for m in matches}
    if not matches or len(owners) != 1:
        return False
    owner = owners.pop()
    src = raw.setdefault("src", {})
    current = str(src.get("key", ""))
    if not current.startswith("param:") or current.partition(":")[2].replace(".", "-") == owner:
        return False
    phrases = list(dict.fromkeys(m.group(0).rstrip(":： ") for m in matches))
    bit = next(iter(target))
    raw["rel"] = "effective_when"
    raw["dst"] = {"kind": "condition", "key": f"condition:{owner}-bit{bit}-state", "aliases": phrases}
    raw["text"] = f"Parameter {current.partition(':')[2]} setting depends on parameter {owner} Bit{bit} state."
    return True


def _repair_split_check(raw: dict) -> bool:
    """Join a conditional clause and its following action into one check node."""
    quote = str(raw.get("quote", ""))
    dst = raw.get("dst") or {}
    for alias in [str(a) for a in dst.get("aliases", []) if str(a).strip()]:
        if not re.search(r"[,，:：;；]\s*$", alias):
            continue
        start = quote.find(alias)
        if start < 0:
            continue
        rest = quote[start + len(alias):]
        br = re.match(r"\s*<br\s*/?>\s*", rest, re.I)
        if not br:
            continue
        continuation = rest[br.end():]
        action = re.split(r"(?i)<br\s*/?>|\|", continuation, maxsplit=1)[0].strip()
        action_plain = re.sub(r"<[^>]*>", "", action).strip()
        if not action_plain or not _SPLIT_CHECK_ACTION.match(action_plain):
            continue
        combined_quote = alias + br.group(0).strip() + action
        display = re.sub(r"(?i)<br\s*/?>", " ", combined_quote)
        display = re.sub(r"\s+", " ", display).strip()
        dst["key"] = f"check:{display}"
        dst["aliases"] = [combined_quote if str(a) == alias else a for a in dst.get("aliases", [])]
        raw["text"] = str(raw.get("text", "")).replace(alias, display)
        raw["dst"] = dst
        return True
    return False


def regenerate_edge(raw: dict) -> tuple[dict, bool, bool]:
    """Deterministically regenerate unsafe bit text and split check nodes."""
    edge = json.loads(json.dumps(raw, ensure_ascii=False))
    owner_changed = _repair_conditional_bit_owner(edge) if edge.get("rel") == "bit_meaning" else False
    bit_changed = False
    check_changed = False
    if edge.get("rel") == "bit_meaning":
        text = _bit_text(edge)
        bit_changed = text != edge.get("text")
        edge["text"] = text
    elif edge.get("rel") == "check":
        check_changed = _repair_split_check(edge)
    return edge, bit_changed or owner_changed, check_changed


def _quote_has_bit(quote: str, bit_suffix: str) -> bool:
    """Check that the named bit or contiguous bit group is printed in quote."""
    wanted = _bit_numbers(bit_suffix)
    if not wanted:
        return False
    for match in _BIT_GROUP.finditer(quote):
        printed = _bit_numbers(match.group(1))
        if not printed:
            continue
        lo, hi = min(printed), max(printed)
        if wanted == list(range(lo, hi + 1)):
            return True
        if len(wanted) == 1 and wanted[0] in printed:
            return True
    return False


# ------------------------------------------------------------- existing keys

def existing_keys(product: str) -> dict[str, list[str]]:
    """graph1 / graph_r node keys of one product, grouped by prefix."""
    out: dict[str, set] = defaultdict(set)
    for path in (graph_r.GRAPH1, graph_r.OUT):
        for row in _read_jsonl(path):
            if (row.get("src") or {}).get("product") != product:
                continue
            for side in ("src", "dst"):
                key = str((row.get(side) or {}).get("key", ""))
                if ":" in key:
                    out[key.split(":", 1)[0]].add(key)
    return {k: sorted(v) for k, v in sorted(out.items())}


# ---------------------------------------------------------------- validation

def _page_text(doc: str, page: int) -> str | None:
    try:
        return spec_v3.pages(doc).get(int(page))
    except (OSError, KeyError, TypeError, ValueError):
        return None


def _on_page(text: str, page_text: str) -> bool:
    return bool(text) and mvp4.has(mvp_index.ws(text), page_text)


def _alias_found(alias: str, product: str, doc: str) -> bool:
    """A symptom alias must be printed in a manual of the same product."""
    q = mvp_index.ws(alias)
    if not q:
        return False
    for d in [doc] + [x for x in _product_docs(product) if x != doc]:
        try:
            pages = spec_v3.pages(d)
        except OSError:
            continue
        for text in pages.values():
            if mvp4.has(q, text) or mvp4.has(q.casefold(), text.casefold()):
                return True
    return False


def check_edge(raw: dict, rows: list[dict] | None = None) -> tuple[dict | None, str, list[str]]:
    """Return (normalised edge, '' or drop reason, notes)."""
    notes: list[str] = []
    rel = str(raw.get("rel", ""))
    if rel not in RELATIONS:
        return None, "relation not allowed", notes
    doc = str(raw.get("doc_id", ""))
    try:
        page = int(raw.get("page"))
    except (TypeError, ValueError):
        return None, "no page", notes
    quote = str(raw.get("quote", ""))
    if not quote.strip():
        return None, "no quote", notes
    page_text = _page_text(doc, page)
    if page_text is None:
        return None, "no such doc or page", notes
    if not _on_page(quote, page_text):
        return None, "quote not on page", notes
    product = doc_product(doc)
    text = str(raw.get("text", "")).strip()
    if not text:
        return None, "no text", notes

    nodes = {}
    for side, allowed in (("src", SRC_PREFIX[rel]), ("dst", DST_PREFIX[rel])):
        node = dict(raw.get(side) or {})
        key = str(node.get("key", "")).strip()
        prefix, _, suffix = key.partition(":")
        prefix = prefix.casefold()
        if not suffix.strip():
            return None, f"{side} key has no name", notes
        if prefix not in allowed:
            return None, f"{side} kind {prefix or '?'} not allowed for {rel}", notes
        given = node.get("product")
        if given and str(given) != product:
            return None, "product differs from manual (cross-family)", notes
        out = {"kind": KIND_OF_PREFIX[prefix], "key": f"{prefix}:{suffix.strip()}", "product": product}
        if prefix in _PARAM_LIKE:
            identifier = _norm_identifier(prefix, suffix)
            if identifier is None:
                return None, f"{side} identifier malformed", notes
            out["key"] = f"{prefix}:{identifier.casefold()}"
            if not _mentions(quote, prefix, identifier):
                return None, f"{side} {prefix} not in quote", notes
            identity = resolve_id(prefix, identifier, product, doc, page, rows)
            if not identity:
                return None, f"{side} {prefix} not in lookup_v3", notes
            out["id"] = identity
        if prefix == "bit":
            # bit:<param or object>.<bit> keeps the bit node scoped to its owner.
            owner = nodes.get("src", {}).get("key", "").split(":", 1)[-1]
            bit = re.sub(r"[^0-9a-z~\-,]+", "", suffix.split(".")[-1].casefold())
            bit = re.sub(r"^(?:bit|b)", "", bit)
            if not re.fullmatch(r"\d{1,2}(?:(?:[~\-]|,)\d{1,2})?", bit):
                return None, "bit key has no bit number", notes
            if not _quote_has_bit(quote, bit):
                return None, "bit number not in quote", notes
            out["key"] = f"bit:{owner}.bit{bit}"
        if prefix in {"symptom", "blink"}:
            aliases = [str(a).strip() for a in node.get("aliases", []) if str(a).strip()]
            kept = [a for a in aliases if _alias_found(a, product, doc)]
            if len(kept) < len(aliases):
                notes.append(f"symptom aliases not printed in a {product} manual: "
                             + ", ".join(a for a in aliases if a not in kept))
            if not any(_on_page(a, quote) or mvp4.has(mvp_index.ws(a).casefold(), mvp_index.ws(quote).casefold())
                       for a in kept):
                return None, "no symptom alias in quote", notes
            out["aliases"] = list(dict.fromkeys(kept))
        elif node.get("aliases"):
            out["aliases"] = [str(a) for a in node.get("aliases") if str(a).strip()]
        nodes[side] = out

    if nodes["src"]["key"] == nodes["dst"]["key"]:
        return None, "self-loop", notes
    dst_prefix = nodes["dst"]["key"].partition(":")[0]
    if dst_prefix in {"cause", "check", "condition"}:
        candidates = [nodes["dst"]["key"].partition(":")[2]]
        candidates.extend(str(a) for a in (raw.get("dst") or {}).get("aliases", []) if str(a).strip())
        folded_quote = _fold(quote)
        if not any(_fold(candidate) and _fold(candidate) in folded_quote for candidate in candidates):
            return None, f"dst {dst_prefix} name not in quote", notes
    if rel == "may_indicate" and not _POSSIBLE.search(text):
        return None, "text not worded as a possibility", notes
    if rel == "may_indicate" and nodes["dst"]["key"].startswith("alarm:"):
        alarm_code = nodes["dst"]["key"].split(":", 1)[1]
        if alarm_code.isdigit() and not re.search(rf"(?<!\d){re.escape(alarm_code)}(?!\d)", quote):
            return None, "dst alarm not in quote", notes
    if rel == "check" and not _CHECK_CUE.search(text):
        return None, "text not worded as a check", notes
    if rel == "bit_meaning":
        if not _BIT_CUE.search(quote):
            return None, "bit quote names no bit", notes
        if retrieve.NOTE_RX.search(text):
            return None, "bit text contains corpus note", notes
        target_bits = set(_bit_numbers(nodes["dst"]["key"].rsplit(".bit", 1)[-1]))
        text_bits = _bit_text_numbers(text)
        if not text_bits:
            return None, "bit text omits dst bit", notes
        if not text_bits.issubset(target_bits):
            return None, "bit text names non-dst bit", notes
        if text_bits != target_bits:
            return None, "bit text omits dst bit", notes
    if rel == "effective_when" and not _CONDITION_CUE.search(quote):
        return None, "condition quote has no condition wording", notes
    if rel == "combined_with" and not (nodes["src"]["key"].startswith(("param:", "object:"))
                                       and nodes["dst"]["key"].startswith(("param:", "object:"))):
        return None, "combined_with needs two parameters", notes

    applies = [str(m).strip() for m in raw.get("applies_to", []) if str(m).strip()]
    for model in applies:
        if not mvp4.has(mvp_index.ws(model).casefold(), mvp_index.ws(quote).casefold()):
            return None, "applies_to model not in quote", notes

    edge = {"src": nodes["src"], "rel": rel, "dst": nodes["dst"], "text": text,
            "doc_id": doc, "page": page, "quote": quote,
            "aliases": [str(a) for a in raw.get("aliases", []) if str(a).strip()],
            "type": "A" if rel in TYPE_A else "B"}
    if applies:
        edge["applies_to"] = applies
    if raw.get("condition"):
        condition = str(raw["condition"]).strip()
        if not _on_page(condition, quote):
            return None, "condition not in quote", notes
        edge["condition"] = condition
    return edge, "", notes


def validate(raw_rows: list[dict], rows: list[dict] | None = None) -> tuple[list[dict], list[dict], list[dict]]:
    kept, drops, notes = [], [], []
    seen = set()
    for raw in raw_rows:
        edge, why, extra = check_edge(raw, rows)
        for note in extra:
            notes.append({"doc_id": raw.get("doc_id", "unknown"), "rel": raw.get("rel"), "note": note})
        if edge is None:
            drops.append({"doc_id": str(raw.get("doc_id", "unknown")), "page": raw.get("page"),
                          "rel": raw.get("rel"), "src": (raw.get("src") or {}).get("key"),
                          "dst": (raw.get("dst") or {}).get("key"), "reason": why})
            continue
        key = (edge["src"]["key"], edge["src"]["product"], edge["rel"], edge["dst"]["key"],
               edge["doc_id"], edge["page"], edge["quote"])
        if key in seen:
            drops.append({"doc_id": edge["doc_id"], "page": edge["page"], "rel": edge["rel"],
                          "src": edge["src"]["key"], "dst": edge["dst"]["key"], "reason": "duplicate"})
            continue
        seen.add(key)
        kept.append(edge)
    return kept, drops, notes


def read_parts(doc: str | None = None) -> list[dict]:
    files = [PARTS / f"{doc}.jsonl"] if doc else sorted(PARTS.glob("*.jsonl"))
    out = []
    for path in files:
        for row in _read_jsonl(path):
            row.setdefault("doc_id", path.stem)
            out.append(row)
    return out


def regenerate_parts(doc: str | None = None) -> dict:
    """Rewrite extractable bit text and split condition/action checks from quotes."""
    files = [PARTS / f"{doc}.jsonl"] if doc else sorted(PARTS.glob("*.jsonl"))
    rewritten = []
    stats = Counter()
    for path in files:
        rows = _read_jsonl(path)
        updated = []
        seen = set()
        for row in rows:
            edge, bit_changed, check_changed = regenerate_edge(row)
            if edge.get("rel") != row.get("rel"):
                stats["relations_reclassified"] += 1
            if bit_changed:
                stats["bit_edges_changed"] += 1
            if check_changed:
                stats["check_edges_changed"] += 1
            key = (str((edge.get("src") or {}).get("key", "")),
                   str((edge.get("src") or {}).get("product", "")), edge.get("rel"),
                   str((edge.get("dst") or {}).get("key", "")), edge.get("doc_id", path.stem),
                   edge.get("page"), edge.get("quote"))
            if key in seen:
                stats["duplicate_edges_removed"] += 1
                continue
            seen.add(key)
            updated.append(edge)
        rewritten.append((path, updated))
    for path, rows in rewritten:
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), "utf-8")
    stats["files"] = len(rewritten)
    return dict(stats)


# --------------------------------------------------------------------- build

def build() -> dict:
    kept, drops, notes = validate(read_parts())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in kept), "utf-8")
    manuals: dict[str, dict] = defaultdict(lambda: {"kept": 0, "dropped": 0, "relations": Counter(),
                                                    "reasons": Counter(), "pages": 0})
    all_docs = sorted(p.stem for p in spec_v3.SRC.glob("*.md"))
    for doc in all_docs:
        try:
            manuals[doc]["pages"] = len(spec_v3.pages(doc))
        except (OSError, KeyError, TypeError, ValueError):
            manuals[doc]["pages"] = "無"
    for e in kept:
        manuals[e["doc_id"]]["kept"] += 1
        manuals[e["doc_id"]]["relations"][e["rel"]] += 1
    for d in drops:
        manuals[d["doc_id"]]["dropped"] += 1
        manuals[d["doc_id"]]["reasons"][d["reason"]] += 1
    parts_docs = {p.stem for p in PARTS.glob("*.jsonl")}
    nodes = {}
    for e in kept:
        for side in ("src", "dst"):
            n = e[side]
            nodes[(n.get("kind"), n.get("key"), n.get("product"))] = n
    EXPORT.mkdir(parents=True, exist_ok=True)
    with (EXPORT / "nodes.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["kind", "key", "id", "product", "aliases"])
        w.writeheader()
        for n in sorted(nodes.values(), key=lambda x: (x["product"], x["kind"], x["key"])):
            w.writerow({"kind": n["kind"], "key": n["key"], "id": n.get("id", ""), "product": n["product"],
                        "aliases": json.dumps(n.get("aliases", []), ensure_ascii=False)})
    with (EXPORT / "edges.csv").open("w", newline="", encoding="utf-8") as f:
        fields = ["type", "src_key", "src_id", "rel", "dst_key", "dst_id", "product", "doc_id", "page",
                  "text", "quote", "applies_to"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for e in kept:
            w.writerow({"type": e["type"], "src_key": e["src"]["key"], "src_id": e["src"].get("id", ""),
                        "rel": e["rel"], "dst_key": e["dst"]["key"], "dst_id": e["dst"].get("id", ""),
                        "product": e["src"]["product"], "doc_id": e["doc_id"], "page": e["page"],
                        "text": e["text"], "quote": e["quote"],
                        "applies_to": json.dumps(e.get("applies_to", []), ensure_ascii=False)})
    report = {
        "version": {"git": graph_r._git_version(), "date": dt.date.today().isoformat()},
        "inputs": {"parts": str(PARTS.relative_to(ROOT))},
        "totals": {"kept": len(kept), "dropped": len(drops),
                   "type_A": sum(e["type"] == "A" for e in kept),
                   "type_B": sum(e["type"] == "B" for e in kept)},
        "relations": dict(sorted(Counter(e["rel"] for e in kept).items())),
        "drop_reasons": dict(Counter(d["reason"] for d in drops).most_common()),
        "manuals": {k: {"pages": v["pages"], "kept": v["kept"], "dropped": v["dropped"],
                        "relations": dict(sorted(v["relations"].items())),
                        "reasons": dict(v["reasons"])} for k, v in sorted(manuals.items())},
        "manuals_without_parts": [d for d in all_docs if d not in parts_docs],
        "manuals_with_no_edges": sorted(d for d in parts_docs if not manuals.get(d, {}).get("kept")),
        "drops": drops,
        "notes": notes,
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", "utf-8")
    return report


# ---------------------------------------------------------------------- load

def edges(include_r2: bool = True, r2_rows: list[dict] | None = None) -> list[dict]:
    """graph1 + graph_r (+ graph_r2) raw edges with graph_r's combined linking."""
    rows = _read_jsonl(graph_r.GRAPH1) + _read_jsonl(graph_r.OUT)
    if include_r2:
        rows += _read_jsonl(OUT) if r2_rows is None else r2_rows
    return graph_r._combined_link_edges(rows, _lookup_rows(), _read_jsonl(graph_r.SPEC) or spec_v3.load())


def load(include_r2: bool = True, r2_rows: list[dict] | None = None) -> list[dict]:
    """Install the requested graph as graph1's loaded edge set (graph1.pages/link/chain use it)."""
    merged = graph1._merge_facts(edges(include_r2, r2_rows))
    graph1._LOADED_EDGES = merged
    graph1._INDEX_CACHE.clear()
    graph1._index_for(merged)
    return merged


SETS = ("eval/reason1/ai_dev.jsonl", "eval/graph1/dev_g3.jsonl", "eval/graph1/dev_g4.jsonl")


def _measure(items: list[dict], analyzer) -> list[tuple[str, bool, bool]]:
    import reason
    out = []
    for item in items:
        # Same routing as eval/graph1/offline_check.py and graph_r.offline.
        products = reason.resolve_products(item["question"]) or analyzer.route(item["question"])
        pages = graph1.pages(item["question"], products)
        found = {(str(r[0]), int(r[1])) for r in pages}
        first4 = {(str(r[0]), int(r[1])) for r in pages[:4]}
        gold = {(str(g["doc_id"]), int(g["page"])) for g in item.get("gold", [])
                if g.get("doc_id") is not None and g.get("page") is not None}
        out.append((item.get("id", ""), bool(found & gold), bool(first4 & gold)))
    return out


def _summary(values):
    return {"n": len(values), "hit_all": sum(v[1] for v in values), "hit_4": sum(v[2] for v in values),
            "hit_all_ids": [v[0] for v in values if v[1]], "hit_4_ids": [v[0] for v in values if v[2]]}


def offline() -> dict:
    """graph-only hit: graph1+graph_r vs the current validated parts_r2 edges."""
    import retrieve
    analyzer = retrieve.Analyzer(retrieve.DEFAULT)
    part_edges, drops, _ = validate(read_parts())
    if drops:
        raise ValueError(f"parts_r2 contains {len(drops)} invalid or duplicate edges")
    sets = {s: [r for r in _read_jsonl(ROOT / s) if r.get("type") == "reasoning"] for s in SETS}
    result = {"before": "graph1+graph_r", "after": "graph1+graph_r+graph_r2", "sets": {}}
    measured = {}
    for include in (False, True):
        load(include_r2=include, r2_rows=part_edges if include else None)
        for name, items in sets.items():
            measured[(name, include)] = _summary(_measure(items, analyzer))
    for name in sets:
        b, a = measured[(name, False)], measured[(name, True)]
        result["sets"][name] = {
            "n": b["n"],
            "before": {"hit_all": b["hit_all"], "hit_4": b["hit_4"]},
            "after": {"hit_all": a["hit_all"], "hit_4": a["hit_4"]},
            "hit_all_lost": sorted(set(b["hit_all_ids"]) - set(a["hit_all_ids"])),
            "hit_all_gained": sorted(set(a["hit_all_ids"]) - set(b["hit_all_ids"])),
            "hit_4_lost": sorted(set(b["hit_4_ids"]) - set(a["hit_4_ids"])),
            "hit_4_gained": sorted(set(a["hit_4_ids"]) - set(b["hit_4_ids"])),
        }
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", metavar="DOC", help="validate eval/graph1/parts_r2/DOC.jsonl and print drops")
    ap.add_argument("--keys", metavar="PRODUCT", help="print existing graph1/graph_r node keys of a product")
    ap.add_argument("--build", action="store_true", help="write index/graph_r2.jsonl, report and CSV")
    ap.add_argument("--regenerate", action="store_true",
                    help="regenerate bit text and join split check clauses in parts_r2")
    ap.add_argument("--offline", action="store_true", help="graph-only offline hit before/after graph_r2")
    args = ap.parse_args()
    if args.check:
        kept, drops, notes = validate(read_parts(args.check))
        print(json.dumps({"doc": args.check, "product": doc_product(args.check), "kept": len(kept),
                          "relations": dict(Counter(e["rel"] for e in kept)),
                          "dropped": drops, "notes": notes}, ensure_ascii=False, indent=1))
    if args.keys:
        print(json.dumps(existing_keys(args.keys), ensure_ascii=False, indent=1))
    if args.build:
        report = build()
        print(json.dumps({k: v for k, v in report.items() if k not in ("drops", "notes")},
                         ensure_ascii=False, indent=2))
    if args.regenerate:
        print(json.dumps(regenerate_parts(), ensure_ascii=False, indent=2))
    if args.offline:
        print(json.dumps(offline(), ensure_ascii=False, indent=2))
    if not (args.check or args.keys or args.build or args.regenerate or args.offline):
        ap.print_help()


if __name__ == "__main__":
    main()
