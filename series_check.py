"""Fact-Table-1 FT-3a (docs/briefs/2026-11-24/spec_facttable1.md section 3 as amended by
docs/briefs/2026-11-24/fable-facttable1-decision.md section 3.2, Fable 2026-11-24): a question that names no product
family and no series of the shared manual (scope.named empty) but names a CANopen object (lookup_v3.keys) is first looked
up in the series chapters of the shared manual. When every key is printed the same in >= 2 series, the fact route
answers as before and those Lookup rows are labelled 各系列相同; when a key differs between >= 2 series, the reply asks
for the model and lists the series, without calling the model.

Rows: the Lookup-2 rows (kind table) of the key whose scope.passage_scope holds a series (series:<name>); product
manuals and the general chapters are not compared (a product manual's parameter numbers are that family's own names). A
key with series rows in fewer than 2 groups is not compared (None). Same value: every series group has the same number
of rows and, row by row in corpus order,
  - the key cell and the value cells (a header naming Reference / 參考值 / Default / 預設 / Example, Data Type,
    Read or Write, Sub-Index) are equal letter for letter, spaces dropped and <br> read as a space;
  - the other cells together print the same set of numbers, hex values, parameter numbers and identifiers.
Reading of the spec, recorded in docs/briefs/2026-11-24/facttable1.result.md:
  - Reference / 參考值 / Default / 預設 / Example are one value class (the BVP chapter's header says Example Value where
    the other chapters say Reference Value / 參考值); Data Type, Read or Write and Sub-Index are each their own class.
  - an identifier counts only when it holds a digit or an underscore (error_reg_m0, M2, RPDO3): plain words are the
    manual's language. An identifier is first cut at a lower-to-upper case change and a parameter number is taken out
    of it (canopen-en glues words: "MappingData1" for "Data1", "toParameter01-01")."""
from __future__ import annotations

import collections
import functools
import json
import re

import lookup_v3
import mvp4
import scope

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
    """{'same': True / False, or None when the key has series rows in fewer than 2 series; 'groups': the series names
    with rows, corpus order}."""
    groups: dict[frozenset[str], list[dict]] = {}
    for r in _by_key().get(key, ()):
        sc = row_scope(r)
        if any(x.startswith("series:") for x in sc):
            groups.setdefault(sc, []).append(r)
    names = list(dict.fromkeys(name(sc) for sc in groups))
    if len(groups) < 2:
        return {"same": None, "groups": names}
    return {"same": len({tuple(signature(r) for r in rows) for rows in groups.values()}) == 1, "groups": names}


def verdict(question: str) -> dict | None:
    """None when the question names no key; else {'keys', 'differs' (keys whose rows differ between series), 'series'
    (the series of the differing keys), 'same' (key -> its series, for the keys printed the same in >= 2 series)}."""
    keys = lookup_v3.keys(question)
    if not keys:
        return None
    res = {k: compare(k) for k in keys}
    differs = [k for k in keys if res[k]["same"] is False]
    series = list(dict.fromkeys(n for k in differs for n in res[k]["groups"]))
    return {"keys": keys, "differs": differs, "series": series,
            "same": {k: res[k]["groups"] for k in keys if res[k]["same"] is True}}


def ask_back(v: dict, lang: str) -> str:
    """The reply when the item differs between series: the series are named, the values are not."""
    if lang == "en":
        return (f"This item ({', '.join(v['differs'])}) has different values in the manuals of different series "
                f"({', '.join(v['series'])}). Please tell me your model.")
    return f"此項（{'、'.join(v['differs'])}）在不同系列的手冊中數值不同（{'、'.join(v['series'])}），請告知您的型號。"


def mark_same(passages: list[dict], v: dict | None) -> list[dict]:
    """The Lookup rows of a series chapter whose key is printed the same in every series it appears in get the label
    [適用：CANopen 手冊各系列相同（DEV、BVP…）] (mvp4.block reads passage['applies']); copies, the rest unchanged."""
    if not v or not v["same"]:
        return passages
    out = []
    for p in passages:
        row = mvp4.lookup_recs().get(p.get("chunk_id") or "") if str(p.get("chunk_id") or "").startswith("L") else None
        hit = [k for k in (row["key"] if row else []) if k in v["same"]]
        if hit and any(x.startswith("series:") for x in scope.passage_scope(p)):
            p = {**p, "applies": f"{scope.shared_name()} 手冊各系列相同（{'、'.join(v['same'][hit[0]])}）"}
        out.append(p)
    return out


def demo() -> None:
    v = verdict("1601h 的 Sub-Index 00h 預設值是多少？")
    assert v and v["differs"] == ["1601h"] and {"DEV", "BVP", "OMSX"} <= set(v["series"]), v
    v = verdict("Guard time（100Ch）的參考值是多少？")
    assert v and not v["differs"] and list(v["same"]) == ["100Ch"], v
    assert verdict("CANopen 心跳出廠預設是開還是關？") is None
    assert compare("04-01")["same"] is None  # product manuals only: not compared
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
