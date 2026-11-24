"""Fact-Table-1 FT-3a (docs/briefs/2026-11-24/spec_facttable1.md, Fable 2026-11-24), NOT in the service: CPU rule C4
failed (eval/facttable1/c4c5.out: dn-020's 04-01 and dn-021's 02-01 are printed only in the product manuals, where
they differ), and by the spec a comparator that passes only with a design change or a per-key exception stops and
goes back to the planner. Kept here so the comparator and C4 / C5 can be rerun.

A question that names no product
but names a parameter or object (lookup_v3.keys) is first looked up in every manual's tables. When the item has the same
value in every series / product that prints it, the fact route answers as before; when it differs, the reply asks for
the model and lists the series, without calling the model.

Rows: every Lookup-2 row (kind table) keyed by the identifier, grouped by scope.passage_scope (a Lookup row: the union
over the chunks on its manual page). A group with an empty scope is the general group and is not compared. Same value:
every series / product group has the same number of rows and, row by row in corpus order,
  - the key cell and the value cells (a header naming Reference / 參考值 / Default / 預設 / Example, Data Type,
    Read or Write, Sub-Index) are equal letter for letter, spaces dropped and <br> read as a space;
  - the other cells together print the same set of numbers, hex values, parameter numbers and identifiers.
Reading of the spec, recorded in docs/briefs/2026-11-24/facttable1.result.md:
  - Reference / 參考值 / Default / 預設 / Example are one value class (the BVP chapter's header says Example Value where
    the other chapters say Reference Value / 參考值); Data Type, Read or Write and Sub-Index are each their own class.
  - an identifier counts only when it holds a digit or an underscore (error_reg_m0, M2, RPDO3): plain words are the
    manual's language, and the spec's 1017h example (zh and en remarks differ, both name only 09-29) needs that. An
    identifier is first cut at a lower-to-upper case change and a parameter number is taken out of it (canopen-en glues
    words: "MappingData1" for "Data1", "toParameter01-01").
  - groups are the passage_scope sets themselves (a product manual {dev} and the DEV chapter {series:DEV, dev} are two
    groups)."""
from __future__ import annotations

import collections
import functools
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import lookup_v3  # noqa: E402
import mvp4  # noqa: E402  (exits without DEXRAG_MVP=3)
import scope  # noqa: E402

VALUE_HEAD = (("value", re.compile(r"reference|參考值|default|預設|example", re.I)),
              ("type", re.compile(r"data\s*type", re.I)),
              ("rw", re.compile(r"read\s*or\s*write", re.I)),
              ("sub", re.compile(r"sub-?index", re.I)))
PARAM_RX = re.compile(lookup_v3.PARAM)


def _exact(cell: str) -> str:
    return re.sub(r"\s+", "", cell.replace("<br>", " "))


def tokens(text: str) -> frozenset[str]:
    """Numbers, hex values, parameter numbers and identifiers with a digit or an underscore."""
    text = text.replace("<br>", " ")
    out = set(mvp4.NUM_RX.findall(text)) | {m[0].lower() for m in mvp4.HEX_RX.finditer(text)}
    out |= {m[0] for m in PARAM_RX.finditer(text)}
    text = PARAM_RX.sub(" ", text)  # counted above; en glues it to a word ("toParameter01-01")
    # a word glued to the identifier by the text extraction (en "MappingData1" where another chapter prints "Data1")
    # is cut off at a lower-to-upper case change
    out |= {part for m in mvp4.IDENTIFIER_RX.finditer(text) for part in re.split(r"(?<=[a-z])(?=[A-Z])", m[0])
            if re.search(r"[\d_]", part)}
    return frozenset(out)


def signature(row: dict) -> tuple:
    """(key cell, value cells by class, token set of the other cells) of one Lookup row."""
    cells, head = row["row"], row["header"]
    values, rest = {}, set()
    for j, cell in enumerate(cells):
        if j == 0:
            continue
        h = head[j] if j < len(head) else ""
        cls = next((c for c, rx in VALUE_HEAD if rx.search(h)), None)
        if cls:
            values.setdefault(cls, []).append(_exact(cell))
        else:
            rest |= tokens(cell)
    return _exact(cells[0]) if cells else "", tuple(sorted((k, tuple(v)) for k, v in values.items())), frozenset(rest)


@functools.cache
def _by_key() -> dict[str, tuple[dict, ...]]:
    out: dict[str, list[dict]] = collections.defaultdict(list)
    for r in mvp4.lookup_recs().values():  # kind table only, corpus order
        for k in r["key"]:
            out[k].append(r)
    return {k: tuple(v) for k, v in out.items()}


def row_scope(row: dict) -> frozenset[str]:
    return scope.passage_scope({"chunk_id": row["id"], "doc_id": row["doc_id"], "pages": [row["page"], row["page"]]})


def name(sc: frozenset[str]) -> str:
    """A group's display name: its series (registry canopen.product_chapters), else its product family."""
    series = sorted(x.split(":", 1)[1] for x in sc if x.startswith("series:"))
    return "／".join(series) if series else "／".join(sorted(f.upper() for f in sc))


@functools.cache
def compare(key: str) -> dict:
    """{'same': bool, 'groups': [display names of the series / product groups, corpus order], 'general': bool}."""
    groups: dict[frozenset[str], list[dict]] = {}
    general = False
    for r in _by_key().get(key, ()):
        sc = row_scope(r)
        if not sc:
            general = True
            continue
        groups.setdefault(sc, []).append(r)
    sigs = [tuple(signature(r) for r in rows) for rows in groups.values()]
    same = len(set(sigs)) <= 1
    names = list(dict.fromkeys(name(sc) for sc in groups))
    return {"same": same, "groups": names, "general": general}


def verdict(question: str) -> dict | None:
    """None when the question names no identifier; else {'keys', 'differs' (keys whose value differs), 'series' (the
    groups of the differing keys), 'all_series' (keys that are the same in >= 2 series / product groups, or printed in
    the general chapters only: their Lookup rows are labelled 全部系列)}."""
    keys = lookup_v3.keys(question)
    if not keys:
        return None
    res = {k: compare(k) for k in keys}
    differs = [k for k in keys if not res[k]["same"]]
    series = list(dict.fromkeys(n for k in differs for n in res[k]["groups"]))
    all_series = [k for k in keys if res[k]["same"] and (len(res[k]["groups"]) >= 2 or (res[k]["general"] and not res[k]["groups"]))]
    return {"keys": keys, "differs": differs, "series": series, "all_series": all_series}


def ask_back(v: dict, lang: str) -> str:
    """The reply when the item differs between series: the series are named, the values are not."""
    keys, series = "、".join(v["differs"]), "、".join(v["series"])
    if lang == "en":
        return (f"This item ({', '.join(v['differs'])}) has different values in the manuals of different series "
                f"({', '.join(v['series'])}). Please tell me your model.")
    return f"此項（{keys}）在不同系列的手冊中數值不同（{series}），請告知您的型號。"


def applies_all(passage: dict, v: dict | None) -> bool:
    """A Lookup row of a key that is the same in every series (verdict all_series)."""
    if not v or not str(passage.get("chunk_id") or "").startswith("L"):
        return False
    row = mvp4.lookup_recs().get(passage["chunk_id"])
    return bool(row and set(row["key"]) & set(v["all_series"]))


def demo() -> None:
    v = verdict("1601h 的 Sub-Index 00h 預設值是多少？")
    assert v and v["differs"] == ["1601h"] and {"DEV", "BVP", "OMSX"} <= set(v["series"]), v
    v = verdict("Guard time（100Ch）的參考值是多少？")
    assert v and not v["differs"] and v["all_series"] == ["100Ch"], v
    assert verdict("CANopen 心跳出廠預設是開還是關？") is None
    assert "1601h" in ask_back(verdict("1601h 是什麼"), "zh") and "DEV" in ask_back(verdict("1601h 是什麼"), "en")
    print("series_check demo ok")


if __name__ == "__main__":
    import sys
    if sys.argv[1:]:
        for q in sys.argv[1:]:
            print(json.dumps({"question": q, "verdict": verdict(q), "per_key": {k: compare(k) for k in lookup_v3.keys(q)}},
                             ensure_ascii=False))
    else:
        demo()
