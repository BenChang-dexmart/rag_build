#!/usr/bin/env python3
"""BM25 retriever with ablation switches (MILESTONES B0, B1). Pure stdlib, deterministic; the S9.6 live query encoder is loaded from embed.py (.venv) only for new questions.

Indexes chunk `text` from index/chunks.jsonl with the frozen R1 tokenizer.
B0 = plain BM25, the baseline every later stage is measured against.
B1 switches add concept tokens to the search representation only (source text
and R1 tokens are never changed):
  aliases      product aliases from product_registry.json  -> "#product:<id>"
  terms        equivalent-term groups from terminology.json -> "#term:<group>"
  doc_product  each chunk of a document with a product_id gets "#product:<id>" once

  python3 retrieve.py --bench     # write eval/results/B0.json and eval/results/B1.json
  python3 retrieve.py --gate      # Gate: fit on dev once (Gate_fit.json), then holdout aggregates (Gate.json); --refit refits
"""
from __future__ import annotations

import argparse
import bisect
import collections
import difflib
import functools
import hashlib
import itertools
import json
import math
import os
import random
import re
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "eval"))
import asked  # noqa: E402
import benchmark  # noqa: E402
from tokenizer import normalize, tokenize  # noqa: E402

K1, B = 1.2, 0.75  # Lucene defaults; fixed, not tuned on the benchmark (operator 2026-10-20)
TOP_K = max(benchmark.KS)
RESULTS = ROOT / "eval" / "results" / "B0.json"
RESULTS_B1 = ROOT / "eval" / "results" / "B1.json"
HOLDOUT = ROOT / "eval" / "holdout_v1.jsonl"  # sealed (MILESTONES BV1 rule 7): only aggregates are written
MVP_VER = os.environ.get("DEXRAG_MVP") if os.environ.get("DEXRAG_MVP") in ("1", "3") else None  # firmware MVP: 1 = decision 21
# (corpus_v2 -> index_mvp/, the comparison baseline), 3 = decision 22.7 (corpus_v3 -> index_mvp3/); unset = PJI index/
MVP = MVP_VER is not None
INDEX = ROOT / {"1": "index_mvp", "3": "index_mvp3"}.get(MVP_VER, "index")  # retrieve / embed / cli follow it; lookup, gpu, gen1, llm1 stay on index/
MVP_DEV = ROOT / "eval" / ("mvp3_dev.jsonl" if MVP_VER == "3" else "mvp_dev.jsonl")
if MVP_VER == "3" and os.environ.get("DEXRAG_QFILE"):  # MVP-4 item 5: the sealed run on the host reads its packed question file
    MVP_DEV = Path(os.environ["DEXRAG_QFILE"]).resolve()
if MVP:
    benchmark.CHUNKS = INDEX / "chunks.jsonl"  # eval/benchmark.py is frozen (test_bv9); its loaders read this attribute
_CORPUS = ROOT / {"1": "corpus_v2", "3": "corpus_v3"}.get(MVP_VER, "") if MVP else ROOT  # the MVP registry and manifest
REGISTRY = _CORPUS / "product_registry.json"
TERMS = ROOT / "terminology.json"
MANIFEST = _CORPUS / "corpus.json"
SWITCHES = ("aliases", "terms", "doc_product")
PRE_S6 = ("aliases", "doc_product")  # kept after the B1 ablation (operator 2026-10-20); terms off
CONFIGS = {"B0": (), "B1-aliases": ("aliases",), "B1-terms": ("terms",), "B1-doc_product": ("doc_product",),
           "B1-aliases+doc_product": ("aliases", "doc_product"), "B1": SWITCHES,  # doc_product alone adds no query token
           "S4-B0+path": ("path",), "S4-adopted+path": ("aliases", "doc_product", "path"),  # S4.2 ablation
           "S6-adopted": ("aliases", "doc_product", "terms", "product_filter"),  # reported by every update
           "S7-adopted": ("aliases", "doc_product", "terms", "product_filter", "prefix")}
B2_FAMILIES = ("hex", "param", "model")  # B2.3 candidates; also the tie order of the B2.4 fallback
CONFIGS.update({f"B2-{f}": CONFIGS["S7-adopted"] + (f,) for f in B2_FAMILIES})
CONFIGS["B2-bare_model"] = CONFIGS["S7-adopted"] + ("model", "bare_model")  # B2.1: measured only, never adopted
CONFIGS["B2-combined"] = CONFIGS["S7-adopted"] + ("hex", "model")  # B2.4: the families that passed alone (B2.json)
CONFIGS["B2-adopted"] = CONFIGS["S7-adopted"] + ("hex", "model")  # B2.4: the rule's verdict in eval/results/B2.json
DEFAULT = CONFIGS["B2-adopted"]  # S7-adopted (S6 result + S7.1 prefix) + the B2.4 verdict (S9 decision 10)
ROUTE_SWITCHES = ("product_filter", "model", "bare_model", "short_ref")  # the switches a lane's router depends on (B2.2, Filter-2.1)
F2_SWITCHES = CONFIGS["B2-adopted"] + ("short_ref",)  # Filter-2.1: the GPU-1 paths with short-reference routing; not in CONFIGS
PATHS = {f"GPU1-{t}": json.loads(benchmark.GPU1_FREEZE.read_text("utf-8"))["tiers"][t]["verdict"]
         for t in ("TMAX", "T48")}  # Filter-2.1: the frozen GPU-1 verdicts, outside CONFIGS (run_ablation, B1.json unchanged)
SHORT_REFS = ROOT / "short_refs.json"  # Filter-2.2 (a): hand-maintained reference words
DEFAULT_RERANK = None if MVP else ("gte-rr", "rr", 10)  # MVP: mxbai needs the GPU, no CPU reranker; Rerank.5 verdict 2026-10-25 (Rerank.json); was None. Rerank.5: (model, mode, N), e.g. ("gte-rr", "rr", 20), when the rule adopts; None = no rerank
DEFAULT_DENSE = "bge-m3" if MVP else "granite"  # MVP: the T48 dense lane (index_mvp has no granite); S9.6: bm25+granite fused, adopted by the rule (operator 2026-10-24: rule verdict switches)


def _phrase(p: str) -> str:
    """Regex for one listed phrase; ASCII edges must sit on a token boundary."""
    p = normalize(p)
    rx = "".join(_join_rx(*t) for t in _phrase_parts(p))
    if p[0].isascii() and p[0].isalnum():
        rx = r"(?<![0-9a-z])" + rx
    if p[-1].isascii() and p[-1].isalnum():
        rx += r"(?![0-9a-z])"
    return rx


def _script(c: str) -> str | None:
    return None if not c.isalnum() else "latin" if c.isascii() else "cjk"


def _phrase_parts(p: str) -> list[tuple[str, bool]]:
    """Answer-1 A2: (text, optional space after it) pieces of p. A space between a Latin and a CJK letter, or no space
    there, both match either way ('MIT 模式' = 'MIT模式'); other characters match as written."""
    parts: list[tuple[str, bool]] = []
    buf, i = "", 0
    while i < len(p):
        c = p[i]
        nxt = p[i + 1] if i + 1 < len(p) else ""
        if c == " " and buf and nxt and {_script(buf[-1]), _script(nxt)} == {"latin", "cjk"}:
            parts.append((buf, True))
            buf = ""
        else:
            buf += c
            if nxt and {_script(c), _script(nxt)} == {"latin", "cjk"}:
                parts.append((buf, True))
                buf = ""
        i += 1
    return parts + [(buf, False)]


def _join_rx(text: str, space: bool) -> str:
    return re.escape(text) + (" ?" if space else "")


_MODEL = re.compile(r"([a-z]+)([0-9]+[a-z]*)")


def model_variants(alias: str) -> list[str]:
    """B2.1 `model`: an alias of letters + digits (+ letters) also written with one hyphen or one space between."""
    m = _MODEL.fullmatch(normalize(alias))
    return [alias, f"{m[1]}-{m[2]}", f"{m[1]} {m[2]}"] if m else [alias]


def load_concepts(switches=SWITCHES) -> list[tuple[str, re.Pattern]]:
    """(concept token, pattern) per product / term group; rejects a phrase listed twice (B2: variants included)."""
    groups = []
    if "aliases" in switches:
        prods = json.loads(REGISTRY.read_text("utf-8"))["products"]
        if "model" in switches:  # a variant equal to an alias of its own product is not a second claim
            groups += [(f"#product:{k}", list({normalize(p): p for a in v["aliases"] for p in model_variants(a)}.values()))
                       for k, v in prods.items()]
        else:
            groups += [(f"#product:{k}", v["aliases"]) for k, v in prods.items()]
    if "terms" in switches:
        groups += [(f"#term:{k}", v["terms"]) for k, v in json.loads(TERMS.read_text("utf-8"))["groups"].items()]
    seen: dict[str, str] = {}
    out = []
    for tok, phrases in groups:
        for p in phrases:
            n = normalize(p)
            if n in seen:
                raise ValueError(f"phrase {p!r} listed in {seen[n]} and {tok}")
            seen[n] = tok
        alts = sorted({_phrase(p) for p in phrases}, key=lambda r: (-len(r), r))  # longest first
        out.append((tok, re.compile("|".join(alts))))
    return out


def doc_products() -> dict[str, str]:
    """doc_id -> product_id for current revisions; product_id must exist in the registry."""
    products = json.loads(REGISTRY.read_text("utf-8"))["products"]
    out = {}
    for e in json.loads(MANIFEST.read_text("utf-8"))["documents"]:
        if e.get("is_current") and e.get("enabled", True) and "product_id" in e:
            if e["product_id"] not in products:
                raise ValueError(f"{e['doc_id']}: unknown product_id {e['product_id']!r}")
            out[e["doc_id"]] = e["product_id"]
    return out


def route_excludes() -> dict[str, re.Pattern]:
    """Batch-1 d1 (2026-11-24): product -> one pattern of the registry's route_exclude regexes (on normalised text).
    They name protocol-manual codes spelled like a model (the EMCY "M1 / M2 alarm code" bytes, the controlword bit EV);
    an alias match inside one of them is not a product named by the question."""
    products = json.loads(REGISTRY.read_text("utf-8"))["products"]
    return {k: re.compile("|".join(f"(?:{x})" for x in v["route_exclude"])) for k, v in products.items() if v.get("route_exclude")}


def route_withs() -> dict[str, tuple[re.Pattern, list[str]]]:
    """Product -> (pattern, products) of the registry's route_with: a question that writes an alias of the product, even
    inside a route_exclude match, and matches the pattern also routes to those products (MIT beside CiA 402 content)."""
    products = json.loads(REGISTRY.read_text("utf-8"))["products"]
    return {k: (re.compile(v["route_with"]["pattern"]), v["route_with"]["add"]) for k, v in products.items() if v.get("route_with")}


def prefix_text(c: dict, text: str) -> str:
    """S6.5 / S8.2 search-only prefix: document title + section path before the text."""
    return "\n".join([c.get("title") or "", *(c.get("section_path") or []), text])


class Analyzer:
    """R1 tokens plus the concept tokens of the enabled B1 switches."""

    def __init__(self, switches=()):
        self.concepts = load_concepts(switches) if {"aliases", "terms"} & set(switches) else []
        self.products = doc_products() if "doc_product" in switches else {}
        self.path = "path" in switches  # S4.2: section_path titles added to the search text, never to evidence
        self.prefix = "prefix" in switches  # S6.5: document title + section path before the text, search only
        model = ("model",) if "model" in switches else ()  # B2.1: the router sees the same variants as the concepts
        self.router = load_concepts(("aliases",) + model) if "product_filter" in switches else []  # S6.4
        self._exclude = route_excludes() if self.router else {}  # Batch-1 d1: protocol codes printed like a model
        self._with = route_withs() if self.router else {}
        self.hex, self.param, self.bare = "hex" in switches, "param" in switches, "bare_model" in switches
        self.notation = self.hex or self.param or self.bare  # B2 families that append query terms (BM25.terms)
        self.short = "short_ref" in switches  # Filter-2.2: number + reference word routes, union with the aliases
        if self.bare or self.short:
            self._numbers = {re.search(r"[0-9]+", p)[0]: p for p in json.loads(REGISTRY.read_text("utf-8"))["products"]}
        if self.bare:
            self._aliases = load_concepts(("aliases", "model"))
        if self.short:
            self._sr_word = short_ref_words(json.loads(SHORT_REFS.read_text("utf-8")))

    def query(self, text: str) -> list[str]:
        toks = tokenize(text)
        if self.concepts:
            n = normalize(text)
            for tok, rx in self.concepts:
                toks += [tok] * len(rx.findall(n))
        return toks

    def chunk(self, c: dict) -> list[str]:
        text = c["text"] + ("\n" + "\n".join(c.get("section_path") or []) if self.path else "")
        if self.prefix:
            text = prefix_text(c, text)
        toks = self.query(text)
        if c.get("doc_id") in self.products:
            toks.append(f"#product:{self.products[c['doc_id']]}")
        return toks


    def route(self, text: str) -> list[str]:
        """S6.4: product ids named in the query (registry aliases only); empty = no filter."""
        text = asked.names(text)
        n = normalize(text)
        out = sorted(tok.split(":", 1)[1] for tok, rx in self.router if self._routes(tok.split(":", 1)[1], rx, n))
        for tok, rx in self.router:
            also, add = self._with.get(tok.split(":", 1)[1], (None, []))
            if also and rx.search(n) and also.search(n):
                out = sorted({*out, *add})
        if self.short:
            out = sorted(set(out) | set(self.short_ref(text)["products"]))
        if not out and self.bare and (p := self.bare_product(text)):
            out = [p]
        return out

    def _routes(self, product: str, rx: re.Pattern, n: str) -> bool:
        """An alias match routes unless it lies inside a match of the product's route_exclude (Batch-1 d1)."""
        ex = self._exclude.get(product)
        if ex is None:
            return rx.search(n) is not None
        spans = [m.span() for m in ex.finditer(n)]
        return any(not any(a <= m.start() and m.end() <= b for a, b in spans) for m in rx.finditer(n))

    def bare_product(self, text: str) -> str | None:
        """B2.1 `bare_model` (measured only): the one registry number in a query with no alias, followed by
        那顆 / 這顆 / 那台 (one optional space), with no ASCII letter, digit, '.' or '-' before it."""
        n = normalize(text)
        if any(rx.search(n) for _, rx in self._aliases):
            return None
        nums = [x for x in self._numbers if re.search(rf"(?<![0-9]){x}(?![0-9])", n)]
        if len(nums) != 1:
            return None
        return self._numbers[nums[0]] if re.search(rf"(?<![0-9a-z.\-]){nums[0]} ?(?:那顆|這顆|那台)", n) else None


    def short_ref(self, text: str) -> dict:
        """Filter-2.2 (b) on the normalised query; registry numbers inside an alias match (pji78, pji-57) are the alias's."""
        n = normalize(text)
        return detect_short_refs(n, self._numbers, self._sr_word, self._claimed(n))

    def _claimed(self, n: str) -> list[tuple[int, int]]:
        return [m.span() for _, rx in self.router for m in rx.finditer(n)]

    def has_bare_number(self, text: str) -> bool:
        """Filter-2.5: the question holds a registry number outside every alias match."""
        n = normalize(text)
        return bool(sr_occurrences(n, self._numbers, self._claimed(n)))


_SR_STANDALONE = r"(?<![0-9A-Za-z.\-])(?<![0-9],)"  # Filter-2.2 (b): no ASCII letter, digit, '.' or '-' directly before,
# and no ',' that has a digit directly before it (claude_2 2026-10-28, delegated by the operator: 「…煞車，57 那顆」 fires; 15,106 does not)
_SR_SEP = r"(?: ?(?:和|跟|與|及|、|,|/) ?| (?:and|or|vs\.?) )"  # separators of the right-to-left closure
_SR_NOT_AFTER = {"的": ("時候", "話", "範圍")}  # a zh word that does not fire when directly followed by these


def short_ref_words(refs: dict) -> re.Pattern:
    """Filter-2.2 (b): what may follow a registry number: at most one space + a zh word, or one space + an en word
    at a word boundary (plural s allowed). Group zh / en = the word that fired."""
    def zh(w: str) -> str:
        w = normalize(w)
        return re.escape(w) + (f"(?!{'|'.join(map(re.escape, _SR_NOT_AFTER[w]))})" if w in _SR_NOT_AFTER else "")
    zhs = sorted(map(normalize, refs["zh"]), key=lambda w: (-len(w), w))
    ens = sorted(map(normalize, refs["en"]), key=lambda w: (-len(w), w))
    return re.compile(rf"(?: ?(?P<zh>{'|'.join(zh(w) for w in zhs)})| (?P<en>{'|'.join(map(re.escape, ens))})s?(?![0-9a-z]))")


def sr_occurrences(n: str, numbers: dict[str, str], claimed=()) -> list[re.Match]:
    """Filter-2.2 (b): registry numbers not adjacent to another digit, outside alias spans (the bare numbers)."""
    return [m for m in re.finditer(rf"(?<![0-9])(?:{'|'.join(sorted(numbers, key=lambda x: (-len(x), x)))})(?![0-9])", n)
            if not any(a <= m.start() < b for a, b in claimed)]


def detect_short_refs(n: str, numbers: dict[str, str], word: re.Pattern, claimed: list[tuple[int, int]] = ()) -> dict:
    """Filter-2.2 (b). Occurrences = registry numbers not adjacent to another digit, outside alias spans. One fires when
    standalone and followed by a reference word, or (right to left) by a separator and the next occurrence that fires.
    products only when every occurrence fires. One "looks like a reference" (standalone or not) when followed by a word,
    or by a separator and the next occurrence that looks, or an alias match followed by a word (main thread 2026-10-27,
    code review round 1).
    status "fired" (all fire), "abandoned" (some look, not all fire) or None (none looks)."""
    occ = sr_occurrences(n, numbers, claimed)
    alias_ref = {a for a, b in claimed if word.match(n, b)}  # starts of alias matches followed by a reference word
    fire, look, words, nxt = [False] * len(occ), [False] * len(occ), [None] * len(occ), None
    for i in range(len(occ) - 1, -1, -1):
        m = occ[i]
        standalone = re.compile(_SR_STANDALONE).match(n, m.start()) is not None
        s = re.compile(_SR_SEP).match(n, m.end())
        to_next = bool(s) and nxt is not None and s.end() == occ[nxt].start()
        if w := word.match(n, m.end()):
            look[i], fire[i], words[i] = True, standalone, w["zh"] or w["en"]
        elif to_next and look[nxt]:
            look[i], fire[i], words[i] = True, standalone and fire[nxt], words[nxt]
        elif s and s.end() in alias_ref:
            look[i] = True
        nxt = i
    status = "fired" if occ and all(fire) else "abandoned" if any(look) else None
    return {"products": sorted({numbers[m.group()] for m in occ}) if status == "fired" else [],
            "status": status, "words": sorted({w for w in words if w})}  # the words of the occurrences that look


NOTE_RX = re.compile(r"[ \t]*\[(?:(?:待確認|來源遮擋|手冊不一致|手冊疑似錯誤|中英版不一致)[:：]|原印 |截圖印 |依新版規格書 )[^\]]*\]")  # corpus_v3 inline notes (verify.UNCERTAIN; 截圖印 / 依新版規格書: e8c6c8e, not in UNCERTAIN yet)
ORIG_RX = re.compile(r"\[原印 ([^\]]*?)(?:[，,]\s*依[^\]]*)?\]")  # operator 2026-11-23: "[原印 X，依 Y 修正]" after a corrected value


@functools.lru_cache(maxsize=4096)
def printed_reading(line: str) -> str:
    """The line as the manual prints it: before each [原印 X，…] note, the corrected value is put back to X (each 「…」
    piece of X on its own), notes dropped. The corrected value is in the cell text before the note: the whole cell
    when X is printed inside it (the fix added words), else the span closest to X by edit distance (<br> read as a
    space; no space or tag piece at either end; on a tie the length nearest X's, then the nearest to the note); no
    span of a usable length: the whole cell. Operator 2026-11-23: a quote may give either reading."""
    out, pos = "", 0
    for m in ORIG_RX.finditer(line):
        before = line[pos:m.start()]
        cut = max(before.rfind("|") + 1, before.rfind("]") + 1)
        head, cell = before[:cut], before[cut:]
        for x in re.findall(r"「([^」]*)」", m[1]) or [m[1].strip()]:
            cell = _put_back(cell, x)
        out, pos = out + head + cell, m.end()
    return NOTE_RX.sub("", out + line[pos:])


def _edits(a: str, b: str) -> int:
    row = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, cb in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (ca != cb))
    return row[-1]


def _put_back(cell: str, x: str) -> str:
    core = cell.strip()
    if not x or not core:
        return cell
    whole = cell.replace(core, x, 1)
    if x in cell:
        return whole
    tag = {i for m in re.finditer(r"<br>", cell) for i in range(m.start(), m.end())}
    best = None
    for a in range(len(cell)):
        if cell[a].isspace() or a in tag:
            continue
        for b in range(a + max(1, len(x) // 2), len(cell) + 1):
            span = cell[a:b].replace("<br>", " ")
            if len(span) > 2 * len(x) + 2:
                break
            if cell[b - 1].isspace() or b - 1 in tag:
                continue
            key = (_edits(span, x), abs(len(span) - len(x)), -b)
            if best is None or key < best[0]:
                best = (key, a, b)
    return cell[:best[1]] + x + cell[best[2]:] if best else whole


def printed(text: str) -> str:
    """text with every line that holds a [原印 …] note read as the manual prints it."""
    return "\n".join(printed_reading(ln) if "[原印 " in ln else ln for ln in text.split("\n"))


READING_SEP = "\n\x00\n"  # a quote never holds NUL, so no quote spans two readings
NEWER_RX = re.compile(r"\[(依新版規格書 [^\]]*)\]")  # e8c6c8e: the newer spec sheet's value, the one that applies


def opened(text: str) -> str:
    """[依新版規格書 …] notes read as text (a quote may copy the note, with or without its brackets)."""
    return NEWER_RX.sub(lambda m: " " + m[1] + " ", text)


def with_printed(text: str) -> str:
    """text, then (only when it holds such notes) its printed reading for [原印 …] notes and its reading with each
    [依新版規格書 p…：Y] note opened (brackets dropped, label and Y kept), so a quote matches whether it gives the corrected, the printed or the newer
    spec sheet's value; every reading is a whole text, a quote that runs across lines works in each."""
    out = [text]
    if "[原印 " in text:
        out.append(printed(text))
    if "[依新版規格書 " in text:
        out.append(opened(text))
    return READING_SEP.join(out)


V3_DOC_TYPES = ("product_spec", "user_manual", "communication_manual", "protocol_manual", "procedure")  # corpus_v3/corpus.json


def visible(chunks: list[dict], audience: str = "external") -> list[dict]:
    """S6.3 access control before retrieval; every index build goes through here. Fail closed:
    an external query sees only chunks marked external and not third_party."""
    if audience != "external":
        raise ValueError(f"only external queries exist so far, got {audience!r}")
    if MVP_VER == "3":  # decision 22 / 21.2: internal staff only (客服, 工程師): the corpus_v3 doc types, internal (confidential-notice) docs too
        return [c for c in chunks if c.get("audience") in ("external", "internal") and c.get("doc_type") in V3_DOC_TYPES]
    return [c for c in chunks if c.get("audience") == "external" and c.get("doc_type") in ("product_spec", "protocol")]


def load_chunks(audience: str = "external") -> list[dict]:
    return visible(benchmark.load_jsonl(benchmark.CHUNKS), audience)


_HEX = re.compile(r"0x([0-9a-f]{1,8})|((?=[0-9a-f]*[0-9])[0-9a-f]{3,8})h")  # B2.1, whole R1 token; h form 3+ digits (B2 acceptance 3: not 24h)
_PARAM_TOK = re.compile(r"p(0[1-9]|1[01])[.-]([0-9]{2})")  # B2.1: pNN.NN / pNN-NN as one R1 token
_PARAM_TXT = re.compile(r"(?:參數|(?<![0-9a-z_])param(?:eter)?) ?(0[1-9]|1[01])([0-9]{2})(?![0-9a-z_])")


def _hexval(tok: str) -> int | None:
    m = _HEX.fullmatch(tok)
    return int(m[1] or m[2], 16) if m else None


class BM25:
    def __init__(self, chunks: list[dict], k1: float = K1, b: float = B, analyzer: Analyzer | None = None):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.analyzer = analyzer or Analyzer()
        self.tf = [collections.Counter(self.analyzer.chunk(c)) for c in chunks]
        self.len = [sum(t.values()) for t in self.tf]
        self.avgdl = sum(self.len) / len(self.len)
        df = collections.Counter(t for tf in self.tf for t in tf)
        n = len(chunks)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}  # never negative

    def score(self, i: int, terms: list[str]) -> float:
        tf, norm = self.tf[i], self.k1 * (1 - self.b + self.b * self.len[i] / self.avgdl)
        return sum(self.idf[t] * tf[t] * (self.k1 + 1) / (tf[t] + norm) for t in terms if t in tf)

    def explain(self, i: int, terms: list[str]) -> list[tuple[str, float]]:
        """Per matched query token, its share of score(i, terms), largest first (S7 trace)."""
        tf, norm = self.tf[i], self.k1 * (1 - self.b + self.b * self.len[i] / self.avgdl)
        part = collections.Counter()
        for t in terms:
            if t in tf:
                part[t] += self.idf[t] * tf[t] * (self.k1 + 1) / (tf[t] + norm)
        return sorted(part.items(), key=lambda tv: (-tv[1], tv[0]))

    @functools.cached_property
    def _hexmap(self) -> dict[int, list[str]]:
        """B2.1 `hex`: index vocabulary tokens of a hex form, by value."""
        out = collections.defaultdict(list)
        for t in sorted(self.idf):
            if (v := _hexval(t)) is not None:
                out[v].append(t)
        return out

    def appended(self, query: str, toks: list[str] | None = None) -> dict[str, list[str]]:
        """B2.1 notation expansion, query side only: per family, the index-vocabulary terms appended to the query
        (sorted; once per distinct source; never the source token itself). Chunks are never touched."""
        a, out = self.analyzer, {}
        if not a.notation:
            return out
        toks = a.query(query) if toks is None else toks
        if a.hex:
            out["hex"] = sorted({y for t in set(toks) for y in self._hexmap.get(_hexval(t), ())} - set(toks))  # once, never a query token
        if a.param:
            src = {t: f"{m[1]}-{m[2]}" for t in toks if (m := _PARAM_TOK.fullmatch(t))}
            src |= {m.group(): f"{m[1]}-{m[2]}" for m in _PARAM_TXT.finditer(normalize(query))}
            out["param"] = sorted({x for x in src.values() if x in self.idf} - set(toks))  # B2.1: once, like hex
        if a.bare and a.router:
            p = a.bare_product(query)
            out["bare_model"] = [f"#product:{p}"] if p and f"#product:{p}" in self.idf else []
        return out

    def terms(self, query: str) -> list[str]:
        """BM25 query terms: analyzer tokens plus the sorted B2 expansion (every lane takes its terms from here)."""
        query = asked.reading(query) if MVP_VER == "3" else asked.names(query)
        toks = self.analyzer.query(query)
        if not self.analyzer.notation:
            return toks
        return toks + sorted(t for v in self.appended(query, toks).values() for t in v)

    def search(self, query: str, k: int = TOP_K) -> list[tuple[float, dict]]:
        terms = self.terms(query)  # repeated query terms count once per occurrence, as in classic BM25
        keep = self.analyzer.route(query) if self.analyzer.router else []
        self.last_route = {"products": keep, "filtered": bool(keep)}
        scored = [(s, c) for i, c in enumerate(self.chunks)
                  if not (keep and c.get("product_id") and c["product_id"] not in keep)  # filter before the top-k cut
                  and (s := self.score(i, terms)) > 0]
        scored.sort(key=lambda sc: (-sc[0], sc[1]["chunk_id"]))  # ties by chunk_id: deterministic
        return scored[:k]


def run_benchmark() -> dict:
    index = BM25(load_chunks())
    res = benchmark.run(index.search)
    res["config"] = {"stage": "B0", "k1": K1, "b": B, "top_k": TOP_K, "field": "text",
                     "n_chunks": len(index.chunks), "avgdl": round(index.avgdl, 4)}
    return res


def _dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1) + "\n", encoding="utf-8", newline="\n")


SUMMARY = ("Hit@1", "Hit@3", "Hit@6", "MRR", "CorrectProduct@1", "Contamination@6",
           "EvidenceHit@1", "EvidenceHit@3", "EvidenceHit@6", "EvidenceMRR", "ReturnedChars@6")


def seal(result: dict) -> dict:
    """MILESTONES BV1 rule 7: a holdout result keeps only aggregate numbers (overall, per category)."""
    return {k: v for k, v in result.items() if k not in ("rows", "non_answerable")}


def run_ablation() -> dict:
    """Every config on BV0 and the held-out set; per-question rank changes vs B0."""
    chunks = load_chunks()
    sets = {"dev": benchmark.load_jsonl(benchmark.BENCH)}
    if HOLDOUT.exists():
        sets["holdout"] = benchmark.load_jsonl(HOLDOUT)
    out = {"configs": {}, "ablation": {}, "ablation_by_category": {}, "changes_vs_B0": {}, "inputs": {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()[:16] for p in (REGISTRY, TERMS, MANIFEST)}}
    for name, sw in CONFIGS.items():
        if name.startswith("B2-"):  # B1.json stays as closed (B2 is scored on v2 by run_b2)
            continue
        ix = BM25(chunks, analyzer=Analyzer(sw))
        out["configs"][name] = {"switches": list(sw), **{s: benchmark.run(ix.search, qs) for s, qs in sets.items()}}
    for s in sets:
        out["ablation"][s] = {n: {k: r[s]["overall"].get(k) for k in SUMMARY} for n, r in out["configs"].items()}
        cats = sorted(out["configs"]["B0"][s]["by_category"])
        out["ablation_by_category"][s] = {c: {n: {k: r[s]["by_category"][c].get(k) for k in SUMMARY}
                                              for n, r in out["configs"].items()} for c in cats}
        base = {r["id"]: r for r in out["configs"]["B0"][s]["rows"]}
        for n, r in out["configs"].items():
            if n == "B0":
                continue
            ch = []
            for row in r[s]["rows"]:
                b = base[row["id"]]
                br, nr = b.get("rank"), row.get("rank")
                bc, nc = (b["contamination"] or {}).get(6), (row["contamination"] or {}).get(6)
                if br != nr or bc != nc:
                    worse = (nr or 99) > (br or 99) or (nc or 0) > (bc or 0)
                    ch.append({"id": row["id"], "rank": [br, nr], "contamination@6": [bc, nc], "regression": worse})
            out["changes_vs_B0"].setdefault(s, {})[n] = ch
    if "holdout" in sets:  # sealed: counts only, no question ids or rows
        out["changes_vs_B0"]["holdout"] = {n: {"changed": len(ch), "regressions": sum(c["regression"] for c in ch)}
                                           for n, ch in out["changes_vs_B0"]["holdout"].items()}
        for r in out["configs"].values():
            r["holdout"] = seal(r["holdout"])
    return out


def write_results() -> dict:
    """Run the benchmark and write eval/results/B0.json; returns the overall scores."""
    res = run_benchmark()
    _dump(RESULTS, res)
    ab = run_ablation()
    _dump(RESULTS_B1, ab)
    return {"B0": res["overall"], "ablation": ab["ablation"]}


# ------------------------------------------------------------- S5 chunking
S5_RESULTS = ROOT / "eval" / "results" / "S5.json"
S5_CONFIGS = {"B0": (), "adopted": PRE_S6}  # frozen so S5.json stays reproducible
S5_VARIANTS = {"soft800": ["--soft", "800"], "page_split": ["--page-split"]}  # S5 rule 3 (a), (b)
S5_MAX_CHARS = 6 * 3000  # S5 rule 4: parent/child may return at most what 6 hard-limit chunks can


def section_units(chunks: list[dict]) -> dict[tuple[str, int], dict]:
    """One unit per section: its chunks joined in order with each overlap block removed."""
    out: dict[tuple[str, int], dict] = {}
    for c in chunks:
        key = (c["doc_id"], c["section_index"])
        if key not in out:
            out[key] = {"chunk_id": c["chunk_id"].rsplit(":c", 1)[0], "doc_id": c["doc_id"], "version": c["version"],
                        "section_index": c["section_index"], "text": c["text"]}
            continue
        u, text = out[key], c["text"]
        if c.get("overlap_block_id"):  # the chunk opens with the overlap block, then "\n\n"
            text = text[c["overlap_chars"] + 2:]
        u["text"] += "\n\n" + text
    return out


def children(chunks: list[dict], blocks: list[dict]) -> tuple[dict, list[dict]]:
    """S5 rule 3(c) children: one heading run per section plus every non-excluded block of a visible section."""
    units = section_units(chunks)
    heads: dict[tuple[str, int], str] = {}
    for c in chunks:
        heads.setdefault((c["doc_id"], c["section_index"]), "\n".join(c.get("section_headings") or []))
    # children inherit product_id (product_filter), title and section_path (S8 prefix representation)
    meta = {(c["doc_id"], c["section_index"]): {"product_id": c.get("product_id"), "title": c.get("title"),
                                                  "section_path": c.get("section_path")} for c in chunks}
    kids = [{"chunk_id": f"{units[k]['chunk_id']}:h", "doc_id": k[0], "section_index": k[1], "text": t, **meta[k]}
            for k, t in heads.items() if t]
    kids += [{"chunk_id": f"{units[k]['chunk_id']}:{b['block_id']}", "doc_id": b["doc_id"],
              "section_index": b["section_index"], "text": b["text"], **meta[k]}
             for b in blocks if not b["excluded"] and (k := (b["doc_id"], b["section_index"])) in units]
    return units, kids


class ParentChild:
    """S5 rule 3(c): blocks and heading runs are children; the best child per section returns the whole section."""

    def __init__(self, chunks: list[dict], blocks: list[dict], analyzer: Analyzer | None = None, lane=None):
        self.units, kids = children(chunks, blocks)
        self.lane = lane(kids) if lane else BM25(kids, analyzer=analyzer)  # S8.6: a dense lane over the same children

    def search(self, query: str, k: int = TOP_K) -> list[tuple[float, dict]]:
        out, seen = [], set()
        hits = self.lane.search(query, k=len(self.lane.chunks))
        self.last_route = getattr(self.lane, "last_route", None)  # _run_ix records the route of every index
        for s, c in hits:
            key = (c["doc_id"], c["section_index"])
            if key not in seen:
                seen.add(key)
                out.append((s, self.units[key]))
                if len(out) == k:
                    break
        return out


def run_s5(work: Path) -> dict:
    """S5 rule 3/4: each candidate vs the adopted chunks, B0 and adopted config, BV0 and holdout."""
    import subprocess
    sets = {"dev": benchmark.load_jsonl(benchmark.BENCH), "holdout": benchmark.load_jsonl(HOLDOUT)}
    base_chunks = load_chunks()
    blocks = benchmark.load_jsonl(benchmark.CHUNKS.with_name("blocks.jsonl"))
    retrievers = {"baseline": lambda sw: BM25(base_chunks, analyzer=Analyzer(sw)).search,
                  "parent_child": lambda sw: ParentChild(base_chunks, blocks, Analyzer(sw)).search}
    for name, args in S5_VARIANTS.items():
        out = work / name
        subprocess.run([sys.executable, str(ROOT / "ingest.py"), "--out", str(out), *args], check=True,
                       stdout=subprocess.DEVNULL)
        ch = visible(benchmark.load_jsonl(out / "chunks.jsonl"))
        retrievers[name] = lambda sw, ch=ch: BM25(ch, analyzer=Analyzer(sw)).search
    res: dict = {"variants": {}, "adoption": {}, "changes_vs_baseline": {}}
    for v, make in retrievers.items():
        res["variants"][v] = {}
        for cfg, sw in S5_CONFIGS.items():
            search = make(sw)
            res["variants"][v][cfg] = {s: benchmark.run(search, qs) for s, qs in sets.items()}
    for v in retrievers:
        if v == "baseline":
            continue
        for cfg in S5_CONFIGS:
            for s in sets:
                base = {r["id"]: r for r in res["variants"]["baseline"][cfg][s]["rows"]}
                res["changes_vs_baseline"].setdefault(v, {}).setdefault(cfg, {})[s] = [
                    {"id": r["id"], "rank": [base[r["id"]].get("rank"), r.get("rank")],
                     "evidence_rank": [base[r["id"]].get("evidence_rank"), r.get("evidence_rank")]}
                    for r in res["variants"][v][cfg][s]["rows"]
                    if (r.get("rank"), r.get("evidence_rank")) != (base[r["id"]].get("rank"), base[r["id"]].get("evidence_rank"))]
        res["adoption"][v] = adoption(res["variants"]["baseline"]["adopted"], res["variants"][v]["adopted"], v)
        for cfg in S5_CONFIGS:  # sealed holdout: counts only
            ch = res["changes_vs_baseline"][v][cfg]["holdout"]
            res["changes_vs_baseline"][v][cfg]["holdout"] = {
                "changed": len(ch), "evidence_worse": sum((c["evidence_rank"][1] or 99) > (c["evidence_rank"][0] or 99) for c in ch)}
    for v in res["variants"].values():  # rows stay in the per-question change lists; overall and per category are kept
        for cfg in v.values():
            for name in cfg:
                cfg[name] = seal(cfg[name])
    return res


def adoption(base: dict, cand: dict, name: str) -> dict:
    """S5 rule 4, fixed before any run."""
    g = lambda r, s, k: r[s]["overall"][k]  # noqa: E731
    dev_gain = g(cand, "dev", "EvidenceMRR") - g(base, "dev", "EvidenceMRR")
    ho_drop = g(base, "holdout", "EvidenceMRR") - g(cand, "holdout", "EvidenceMRR")
    mrr_gain = g(cand, "dev", "MRR") - g(base, "dev", "MRR")
    one_question = 1 / base["holdout"]["overall"]["n_answerable_scored"]  # 「不退步超過一題」 at the holdout's size
    ok = dev_gain > 0 and mrr_gain > 0 and ho_drop <= one_question + 1e-4  # 1e-4: the means are rounded to 4 places; both dev numbers must improve (operator 「兩個都要變好」)
    out = {"dev_EvidenceMRR_gain": round(dev_gain, 4), "dev_MRR_gain": round(mrr_gain, 4),
           "holdout_EvidenceMRR_drop": round(ho_drop, 4), "holdout_one_question": round(one_question, 4)}
    if name == "parent_child":
        chars = g(cand, "dev", "ReturnedChars@6")
        out["dev_ReturnedChars@6"] = chars
        ok = ok and chars <= S5_MAX_CHARS
    out["adopt"] = ok
    return out


# ------------------------------------------------------------- S6 B4 routing
S6_RESULTS = ROOT / "eval" / "results" / "S6.json"


def _group(q: dict) -> str:
    n = len(q["entities"]["products"])
    return "none" if n == 0 else ("single" if n == 1 else "multi")


def _cont(rows: list[dict], ids: set[str]) -> float:
    v = [r["contamination"][6] for r in rows if r["id"] in ids and r.get("contamination")]
    return sum(v) / len(v) if v else 0.0


def safety(pre: list[dict], base: list[dict], cand: list[dict], qs: list[dict], filtered: bool) -> dict:
    """S6 rule 6 checks (a)-(c) on one set; numbers only, no question text."""
    grp = {q["id"]: _group(q) for q in qs}
    want = {q["id"]: set(q["entities"]["products"]) for q in qs}
    ids = lambda g: {i for i, x in grp.items() if x == g}  # noqa: E731
    b = {r["id"]: r for r in base}
    single, multi, none = ids("single"), ids("multi"), ids("none")
    out = {"single_Contamination@6": [round(_cont(pre, single), 4), round(_cont(cand, single), 4)]}
    ok_a = _cont(cand, single) <= _cont(pre, single) + 1e-9
    if filtered:  # every single-product question whose product the router found is clean
        found = [r for r in cand if r["id"] in single and want[r["id"]] <= set(r["route"]["products"])]
        out["single_routed"] = len(found)
        out["single_routed_contaminated"] = sum(bool(r.get("contamination") and r["contamination"][6]) for r in found)
        ok_a = ok_a and out["single_routed_contaminated"] == 0
    out["multi_worse"] = sum((r.get("evidence_rank") or 99) > (b[r["id"]].get("evidence_rank") or 99)
                             for r in cand if r["id"] in multi)
    ev = lambda rows: [r["evidence_rr"] for r in rows if r["id"] in none and r.get("evidence_rr") is not None]  # noqa: E731
    mean = lambda v: sum(v) / len(v) if v else 0.0  # noqa: E731
    out["none_EvidenceMRR"] = [round(mean(ev(base)), 4), round(mean(ev(cand)), 4)]
    out["a"], out["b"], out["c"] = ok_a, out["multi_worse"] == 0, mean(ev(cand)) >= mean(ev(base)) - 1e-4
    return out


def _run_routed(chunks: list[dict], sets: dict, sw: tuple) -> dict:
    """Benchmark one config on every set; each row also records its route."""
    return _run_ix(BM25(chunks, analyzer=Analyzer(sw)), sets)


def _judge(res: dict, r: dict, cfg: dict, sets: dict, b: str, c: str) -> dict:
    """S5 rule plus S6 checks (a)-(c) for config c against base b; (a) is referenced to r["pre_s6"]."""
    a = adoption(r[b], r[c], c)
    sf = {s: safety(r["pre_s6"][s]["rows"], r[b][s]["rows"], r[c][s]["rows"], sets[s], "product_filter" in cfg[c])
          for s in sets}
    res["safety"][f"{c} vs {b}"] = sf
    a["safety_ok"] = all(x[k] for x in sf.values() for k in "abc")
    a["adopt"] = a["adopt"] and a["safety_ok"]
    return a


def _sets() -> dict:
    return {"dev": benchmark.load_jsonl(benchmark.BENCH), "holdout": benchmark.load_jsonl(HOLDOUT)}


def run_s6() -> dict:
    """S6: terms re-test (rule 1), then product filter / prefix / both against the base (rules 4-6)."""
    chunks = load_chunks()
    sets = _sets()
    run = lambda sw: _run_routed(chunks, sets, sw)  # noqa: E731
    res: dict = {"configs": {}, "adoption": {}, "safety": {}, "changes": {}}
    cfg = {"pre_s6": PRE_S6, "terms": PRE_S6 + ("terms",)}
    r = {n: run(sw) for n, sw in cfg.items()}
    res["adoption"]["terms"] = adoption(r["pre_s6"], r["terms"], "terms")
    base = "terms" if res["adoption"]["terms"]["adopt"] else "pre_s6"
    for n, extra in (("filter", ("product_filter",)), ("prefix", ("prefix",)), ("filter+prefix", ("product_filter", "prefix"))):
        cfg[n] = cfg[base] + extra
        r[n] = run(cfg[n])

    judge = lambda b, c: _judge(res, r, cfg, sets, b, c)  # noqa: E731

    for c in ("filter", "prefix"):
        res["adoption"][c] = judge(base, c)
    final = list(cfg[base])
    if res["adoption"]["filter"]["adopt"] and res["adoption"]["prefix"]["adopt"]:
        res["adoption"]["filter+prefix"] = judge("filter", "filter+prefix")
        final += ["product_filter"] + (["prefix"] if res["adoption"]["filter+prefix"]["adopt"] else [])
    else:
        final += [c2 for c, c2 in (("filter", "product_filter"), ("prefix", "prefix")) if res["adoption"][c]["adopt"]]
    res["base"], res["final_switches"] = base, final
    fin = next((n for n, sw in cfg.items() if sorted(sw) == sorted(final)), None)
    res["final_vs_pre_s6_Contamination@6"] = {s: [r["pre_s6"][s]["overall"]["Contamination@6"],
                                                  r[fin][s]["overall"]["Contamination@6"] if fin else None] for s in sets}
    for n in cfg:
        if n == "pre_s6":
            continue
        b = "pre_s6" if n == "terms" else base
        for s in sets:
            old = {x["id"]: x for x in r[b][s]["rows"]}
            ch = [{"id": x["id"], "rank": [old[x["id"]].get("rank"), x.get("rank")],
                   "evidence_rank": [old[x["id"]].get("evidence_rank"), x.get("evidence_rank")],
                   "contamination@6": [(old[x["id"]].get("contamination") or {}).get(6), (x.get("contamination") or {}).get(6)],
                   "route": x["route"]["products"]}
                  for x in r[n][s]["rows"]
                  if (x.get("rank"), x.get("evidence_rank"), (x.get("contamination") or {}).get(6)) !=
                     (old[x["id"]].get("rank"), old[x["id"]].get("evidence_rank"), (old[x["id"]].get("contamination") or {}).get(6))]
            if s == "holdout":  # sealed: counts only
                ch = {"changed": len(ch), "evidence_worse": sum((c["evidence_rank"][1] or 99) > (c["evidence_rank"][0] or 99) for c in ch)}
            res["changes"].setdefault(n, {})[s] = ch
    for n, sw in cfg.items():
        res["configs"][n] = {"switches": list(sw), "dev": r[n]["dev"], "holdout": seal(r[n]["holdout"])}
    return res


# ------------------------------------------------------------- S7 prefix re-test, entry point
S7_RESULTS = ROOT / "eval" / "results" / "S7.json"


def run_s7() -> dict:
    """S7.1: prefix on top of the adopted config, rule fixed by the S6 operator decision."""
    chunks, sets = load_chunks(), _sets()
    cfg = {"pre_s6": PRE_S6, "S6-adopted": CONFIGS["S6-adopted"], "S6-adopted+prefix": CONFIGS["S6-adopted"] + ("prefix",)}
    r = {n: _run_routed(chunks, sets, sw) for n, sw in cfg.items()}
    res: dict = {"safety": {}}
    res["adoption"] = {"prefix": _judge(res, r, cfg, sets, "S6-adopted", "S6-adopted+prefix")}
    key = lambda x: (x.get("rank"), x.get("evidence_rank"), (x.get("contamination") or {}).get(6))  # noqa: E731
    old = {x["id"]: x for x in r["S6-adopted"]["dev"]["rows"]}
    res["changes_dev"] = [{"id": x["id"], "rank": [old[x["id"]].get("rank"), x.get("rank")],
                           "evidence_rank": [old[x["id"]].get("evidence_rank"), x.get("evidence_rank")]}
                          for x in r["S6-adopted+prefix"]["dev"]["rows"] if key(x) != key(old[x["id"]])]
    oh = {x["id"]: x for x in r["S6-adopted"]["holdout"]["rows"]}
    ch = [x for x in r["S6-adopted+prefix"]["holdout"]["rows"] if key(x) != key(oh[x["id"]])]
    res["changes_holdout"] = {"changed": len(ch), "evidence_worse": sum(  # sealed: counts only
        (x.get("evidence_rank") or 99) > (oh[x["id"]].get("evidence_rank") or 99) for x in ch)}
    res["configs"] = {n: {"switches": list(sw), "dev": r[n]["dev"], "holdout": seal(r[n]["holdout"])}
                      for n, sw in cfg.items()}
    return res


# ------------------------------------------------------------- S8 dense lanes
S8_RESULTS = ROOT / "eval" / "results" / "S8.json"
EMBEDDINGS = INDEX / "embeddings"
# S8.5: provider groups; parameter counts break ties toward the smaller model (model cards)
DENSE = {"e5-small": ("local", 118e6), "bge-m3": ("local", 568e6), "qwen3": ("local", 596e6), "harrier": ("local", 596e6),
         "granite": ("local", 312e6), "gemini": ("api", None)}
S8_MODELS = ("e5-small", "bge-m3", "qwen3", "gemini")  # S8 is closed: later models (S9) never change its result
REPS = ("text", "prefix")  # S8.2 (a) chunk text, (b) title + section path + text; a tie keeps "text" (shorter input)


def emb_key(kind: str, text: str) -> str:
    """Store key: the store holds sha256 hashes and vectors only, never text (S8.3)."""
    return hashlib.sha256(f"{kind}\0{text}".encode("utf-8")).hexdigest()


def load_vectors(model: str) -> dict[str, list[float]]:
    path = EMBEDDINGS / model / "vectors.jsonl"
    return {r["sha"]: r["v"] for r in map(json.loads, path.read_text("utf-8").splitlines()) if r}


def _unit(v: list[float]) -> list[float]:
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]


class Dense:
    """S8.4: cosine over stored vectors. Same product filter as BM25, applied before the top-k cut; ties by chunk_id."""

    def __init__(self, chunks: list[dict], store: dict[str, list[float]], prefix: bool = False,
                 product_filter: bool = True, encode=None, switches: tuple | None = None):
        self.chunks, self.store, self.encode = chunks, store, encode
        self.vecs = [_unit(store[emb_key("document", prefix_text(c, c["text"]) if prefix else c["text"])])
                     for c in chunks]  # KeyError = text not embedded yet: run embed.py
        if switches is None:  # as before B2
            switches = ("product_filter",) if product_filter else ()
        self.analyzer = Analyzer(tuple(s for s in switches if s in ROUTE_SWITCHES))  # B2.2: routes as the BM25 lane

    def search(self, query: str, k: int = TOP_K) -> list[tuple[float, dict]]:
        v = self.store.get(emb_key("query", query))
        if v is None:
            if self.encode is None:
                raise KeyError(f"query not embedded and no encoder: {query!r}")
            v = self.encode(query)  # S9.6: a live question, embedded locally
        q = _unit(v)
        keep = self.analyzer.route(query) if self.analyzer.router else []
        self.last_route = {"products": keep, "filtered": bool(keep)}
        scored = [(sum(x * y for x, y in zip(q, v)), c) for c, v in zip(self.chunks, self.vecs)
                  if not (keep and c.get("product_id") and c["product_id"] not in keep)]
        scored.sort(key=lambda sc: (-sc[0], sc[1]["chunk_id"]))
        return scored[:k]


def _run_ix(ix, sets: dict) -> dict:
    """Benchmark one index on every set; each row also records its route."""
    out = {}
    for s, qs in sets.items():
        routes = []
        res = benchmark.run(lambda q: (r := ix.search(q), routes.append(ix.last_route))[0], qs)
        for row, rt in zip(res["rows"], routes):
            row["route"] = rt
        out[s] = res
    return out


def _found(row: dict) -> bool:
    return row.get("evidence_rank") is not None  # evidence within the top 6


def run_s8() -> dict:
    """S8.4-S8.6 on every model whose vectors embed.py has stored."""
    chunks, sets = load_chunks(), _sets()
    blocks = benchmark.load_jsonl(benchmark.CHUNKS.with_name("blocks.jsonl"))
    models = [m for m in S8_MODELS if (EMBEDDINGS / m / "meta.json").exists()]
    r = {"bm25:S7-adopted": _run_routed(chunks, sets, CONFIGS["S7-adopted"])}
    res: dict = {"models": {}, "selected": {}, "complementarity": {}, "bv0-052_evidence_rank": {}}
    stores = {}
    for m in models:
        meta = json.loads((EMBEDDINGS / m / "meta.json").read_text("utf-8"))
        meta.pop("speed_fp32", None)  # measured in S9; S8.json stays as closed
        meta.pop("truncated_v2", None)  # BV2
        res["models"][m] = {**meta, "group": DENSE[m][0], "params": DENSE[m][1]}
        stores[m] = load_vectors(m)
        for rep in REPS:
            r[f"{m}:{rep}"] = _run_ix(Dense(chunks, stores[m], prefix=rep == "prefix"), sets)
    bm = r["bm25:S7-adopted"]
    for n in r:
        dev = {x["id"]: x for x in r[n]["dev"]["rows"]}
        res["bv0-052_evidence_rank"][n] = dev["bv0-052"].get("evidence_rank")
        if n == "bm25:S7-adopted":
            continue
        comp = {}
        for s in sets:
            b = {x["id"]: _found(x) for x in bm[s]["rows"]}
            only_dense = [x["id"] for x in r[n][s]["rows"] if _found(x) and not b[x["id"]]]
            only_bm25 = [x["id"] for x in r[n][s]["rows"] if not _found(x) and b[x["id"]]]
            comp[s] = ({"dense_only": len(only_dense), "bm25_only": len(only_bm25)} if s == "holdout"  # sealed
                       else {"dense_only": only_dense, "bm25_only": only_bm25})
        res["complementarity"][n] = comp
    for g in ("local", "api"):  # S8.5, fixed before any run: highest dev EvidenceMRR; ties to the smaller model, then "text"
        cand = [(m, rep) for m in models if DENSE[m][0] == g for rep in REPS]
        if cand:
            m, rep = min(cand, key=lambda c: (-r[f"{c[0]}:{c[1]}"]["dev"]["overall"]["EvidenceMRR"],
                                              DENSE[c[0]][1] or 0, REPS.index(c[1])))
            res["selected"][g] = f"{m}:{rep}"
    sel = res["selected"].get("local")
    if not sel or not res["models"][sel.split(":")[0]].get("children"):  # S8.6 never skipped silently
        res["parent_child"] = {"tested": False, "reason": f"{sel} has no child vectors: run embed.py --model "
                               f"{sel.split(':')[0]} --children" if sel else "no local model embedded"}
    else:
        m, rep = sel.split(":")
        lane = lambda kids: Dense(kids, stores[m], prefix=rep == "prefix")  # noqa: E731
        r["parent_child"] = _run_ix(ParentChild(chunks, blocks, lane=lane), sets)
        res["parent_child"] = adoption(r[f"{m}:{rep}"], r["parent_child"], "parent_child")
        res["parent_child"].update(tested=True, base=f"{m}:{rep}")
    res["configs"] = {n: {"dev": x["dev"], "holdout": seal(x["holdout"])} for n, x in r.items()}
    for x in res["configs"].values():
        for row in x["dev"]["rows"]:
            row.pop("route", None)  # every dense lane routes like BM25; keep the file small
    return res


# ------------------------------------------------------------- S9 fusion (RRF)
S9_RESULTS = ROOT / "eval" / "results" / "S9.json"
S9_LOCAL = ("qwen3", "bge-m3", "harrier", "granite")  # S9.4 candidates, prefix representation only
RRF_K, RRF_DEPTH = 60, 50  # S9.3: published defaults, never tuned on the benchmark


class Fused:
    """S9.3: Reciprocal Rank Fusion of ranked lanes; each lane already applies access control and the product filter."""

    def __init__(self, *lanes):
        self.lanes = lanes

    def search(self, query: str, k: int = TOP_K) -> list[tuple[float, dict]]:
        score: dict[str, float] = collections.defaultdict(float)
        chunk, ranks, tops = {}, collections.defaultdict(dict), []
        for n, lane in enumerate(self.lanes):
            found = lane.search(query, k=RRF_DEPTH)
            tops.append(found[0][0] if found else 0.0)
            for rank, (_, c) in enumerate(found, 1):
                score[c["chunk_id"]] += 1 / (RRF_K + rank)
                chunk[c["chunk_id"]], ranks[c["chunk_id"]][n] = c, rank
        routes = [lane.last_route for lane in self.lanes]
        if any(r != routes[0] for r in routes):  # B2.2: a lane with other switches must not undo the filter
            raise ValueError(f"lanes route differently: {routes}")
        self.last_route = routes[0]
        self.last_ranks = ranks  # trace: per chunk, its rank in each lane
        self.last_top = tops  # Gate.1: each lane's own top-1 score (tops[0] = the BM25 lane's)
        hits = sorted(score.items(), key=lambda kv: (-kv[1], kv[0]))[:k]
        return [(s, chunk[cid]) for cid, s in hits]


def _rr(rows: list[dict]) -> dict[str, float]:
    return {r["id"]: r["evidence_rr"] for r in rows if r.get("evidence_rr") is not None}


def tie_group(dev_rows: dict[str, list[dict]], n: int = 10000, seed: int = 0) -> dict:
    """S9.5: the best config by dev EvidenceMRR, and per other config the paired bootstrap 95% interval of
    its per-question EvidenceRR minus the best's; an interval that includes 0 is a tie."""
    rr = {c: _rr(rows) for c, rows in dev_rows.items()}
    best = max(sorted(rr), key=lambda c: sum(rr[c].values()) / len(rr[c]))
    out = {"best": best, "intervals": {}, "tied": [best]}
    for c in sorted(rr):
        if c == best:
            continue
        d = [rr[c][q] - rr[best][q] for q in sorted(rr[best])]
        rng = random.Random(seed)
        means = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(n))
        lo, hi = means[int(0.025 * n)], means[int(0.975 * n) - 1]
        out["intervals"][c] = [round(lo, 4), round(hi, 4)]
        if lo <= 0 <= hi:
            out["tied"].append(c)
    out["tied"].sort()
    return out


def run_s9() -> dict:
    """S9.3-S9.8: BM25 alone, each local dense lane alone and fused with BM25, Gemini fused as a reference."""
    chunks, sets = load_chunks(), _sets()
    cfg = {"pre_s6": PRE_S6, "S7-adopted": CONFIGS["S7-adopted"]}
    r = {n: _run_routed(chunks, sets, sw) for n, sw in cfg.items()}
    bm = lambda: BM25(chunks, analyzer=Analyzer(CONFIGS["S7-adopted"]))  # noqa: E731
    res: dict = {"models": {}, "safety": {}, "rrf": {"k": RRF_K, "depth": RRF_DEPTH, "weights": "equal"}}
    for m in (*S9_LOCAL, "gemini"):
        meta = json.loads((EMBEDDINGS / m / "meta.json").read_text("utf-8"))  # FileNotFoundError: run embed.py first
        res["models"][m] = {k: meta.get(k) for k in ("model_id", "revision", "license", "dtype", "dim", "truncated",
                                                      "speed_fp32", "prompt_names")} | {"params": DENSE[m][1]}
        lane = lambda: Dense(chunks, load_vectors(m), prefix=True)  # noqa: E731
        if m != "gemini":
            r[f"{m}:prefix"] = _run_ix(lane(), sets)
        r[f"bm25+{m}"] = _run_ix(Fused(bm(), lane()), sets)
        cfg[f"bm25+{m}"] = CONFIGS["S7-adopted"]  # same routing switches; safety check (a) uses the filter rule
    fused = [f"bm25+{m}" for m in S9_LOCAL]
    ties = tie_group({c: r[c]["dev"]["rows"] for c in fused})
    speed = lambda c: (res["models"][c[5:]].get("speed_fp32") or {}).get("query_median_s", float("inf"))  # noqa: E731
    sel = min(ties["tied"], key=lambda c: (DENSE[c[5:]][1], speed(c), c))  # S9.5: smallest, then faster
    res["selection"] = {**ties, "selected": sel}
    res["adoption"] = _judge(res, r, cfg, sets, "S7-adopted", sel)
    old = {x["id"]: x for x in r["S7-adopted"]["dev"]["rows"]}
    key = lambda x: (x.get("rank"), x.get("evidence_rank"))  # noqa: E731
    res["changes_dev"] = [{"id": x["id"], "evidence_rank": [old[x["id"]].get("evidence_rank"), x.get("evidence_rank")]}
                          for x in r[sel]["dev"]["rows"] if key(x) != key(old[x["id"]])]
    oh = {x["id"]: x for x in r["S7-adopted"]["holdout"]["rows"]}
    ch = [x for x in r[sel]["holdout"]["rows"] if key(x) != key(oh[x["id"]])]
    res["changes_holdout"] = {"changed": len(ch), "evidence_worse": sum(  # sealed: counts only
        (x.get("evidence_rank") or 99) > (oh[x["id"]].get("evidence_rank") or 99) for x in ch)}
    res["complementarity"] = {}  # as in S8: dev question ids, holdout counts only (sealed)
    for c in (*fused, "bm25+gemini"):
        for s in sets:
            b = {x["id"]: _found(x) for x in r["S7-adopted"][s]["rows"]}
            fused_only = [x["id"] for x in r[c][s]["rows"] if _found(x) and not b[x["id"]]]
            bm25_only = [x["id"] for x in r[c][s]["rows"] if not _found(x) and b[x["id"]]]
            res["complementarity"].setdefault(c, {})[s] = (
                {"fused_only": len(fused_only), "bm25_only": len(bm25_only)} if s == "holdout"
                else {"fused_only": fused_only, "bm25_only": bm25_only})
    res["configs"] = {n: {"dev": x["dev"], "holdout": seal(x["holdout"])} for n, x in r.items()}
    for x in res["configs"].values():
        for row in x["dev"]["rows"]:
            row.pop("route", None)
    return res


BV2_RESULTS = ROOT / "eval" / "results" / "BV2.json"


def run_bv2() -> dict:
    """BV2 item 11: the S9 configs re-scored on the v2 sets; S9 item 5 selection; a different winner is judged
    against the current answer path bm25+granite (S9 decision 10). Gemini stops (decision 11)."""
    chunks = load_chunks()
    sets = {"dev": benchmark.load_jsonl(benchmark.BENCH_V2), "holdout": benchmark.load_jsonl(benchmark.HOLDOUT_V2)}
    cfg = {"pre_s6": PRE_S6, "S7-adopted": CONFIGS["S7-adopted"]}
    r = {n: _run_routed(chunks, sets, sw) for n, sw in cfg.items()}
    res: dict = {"models": {}, "safety": {}, "rrf": {"k": RRF_K, "depth": RRF_DEPTH, "weights": "equal"},
                 "sets": {s: len(q) for s, q in sets.items()}}
    for m in S9_LOCAL:
        meta = json.loads((EMBEDDINGS / m / "meta.json").read_text("utf-8"))
        res["models"][m] = {k: meta.get(k) for k in ("model_id", "revision", "dtype", "truncated_v2", "speed_fp32")}
        lane = lambda: Dense(chunks, load_vectors(m), prefix=True)  # noqa: E731
        r[f"{m}:prefix"] = _run_ix(lane(), sets)
        r[f"bm25+{m}"] = _run_ix(Fused(BM25(chunks, analyzer=Analyzer(CONFIGS["S7-adopted"])), lane()), sets)
        cfg[f"bm25+{m}"] = CONFIGS["S7-adopted"]
    fused = [f"bm25+{m}" for m in S9_LOCAL]
    ties = tie_group({c: r[c]["dev"]["rows"] for c in fused})
    speed = lambda c: (res["models"][c[5:]].get("speed_fp32") or {}).get("query_median_s", float("inf"))  # noqa: E731
    sel = min(ties["tied"], key=lambda c: (DENSE[c[5:]][1], speed(c), c))
    cur = f"bm25+{DEFAULT_DENSE}"
    res["selection"] = {**ties, "selected": sel, "current": cur}
    res["switch"] = _judge(res, r, cfg, sets, cur, sel) if sel != cur else {"adopt": False, "reason": "selected = current"}
    res["fusion_vs_bm25"] = _judge(res, r, cfg, sets, "S7-adopted", cur)  # does fusion still beat BM25 on v2?
    new = lambda x: x["id"].startswith(benchmark.NEW_V2)  # noqa: E731
    res["dev_subsets"] = {c: {"v1_origin": benchmark.aggregate([x for x in r[c]["dev"]["rows"] if not new(x)]),
                              "new": benchmark.aggregate([x for x in r[c]["dev"]["rows"] if new(x)])}
                          for c in ("S7-adopted", *fused)}
    res["configs"] = {n: {"dev": x["dev"], "holdout": seal(x["holdout"])} for n, x in r.items()}
    for x in res["configs"].values():
        for row in x["dev"]["rows"]:
            row.pop("route", None)
    return res


# ------------------------------------------------------------- B3 exact technical identifiers
B3_RESULTS = ROOT / "eval" / "results" / "B3.json"
_TB, _TE = r"(?<![0-9a-z_])", r"(?![0-9a-z_])"  # whole token: no ASCII letter, digit or _ on either side
IDENT = re.compile(_TB + "(?:" + "|".join((
    r"0x[0-9a-f]{2,8}",                                      # (i)
    r"(?=[0-9a-f]*\d)[0-9a-f]{3,8}h",                        # (ii) 3046h, 601h, 60cb0020h; not each, 7fh
    r"(?<!bit )(?<!bits )(?<!method )(?:0[1-9]|1[01])-\d\d",  # (iii) parameter numbers, not bit ranges
    r"(?:[0-9a-f]{2} ){2,}[0-9a-f]{2}")) + ")" + _TE)       # (iv) byte strings, 3+ groups
_BYTES = re.compile(r"(?:[0-9a-f]{2} )+[0-9a-f]{2}")
_norm = functools.lru_cache(maxsize=None)(normalize)  # ponytail: unbounded, the corpus is a few hundred chunks
B3_NAMES = {None: "bm25+granite", "exact": "bm25+granite+exact", "promote": "bm25(promoted)+granite"}  # B3.3
DEFAULT_B3 = None  # B3.4: set to the rule's verdict in eval/results/B3.json (S9 decision 10)


def identifiers(text: str) -> list[str]:
    """B3.1: technical identifiers in a query, normalized, in order of first occurrence. No notation conversion (B2)."""
    return list(dict.fromkeys(m.group() for m in IDENT.finditer(_norm(text))))


@functools.lru_cache(maxsize=None)
def _ident_rx(ident: str) -> re.Pattern:
    rx = re.escape(ident)
    if _BYTES.fullmatch(ident):  # a run of whole groups: no 2-hex-digit group directly before or after
        rx = r"(?<!(?<![0-9a-z_])[0-9a-f]{2} )" + rx + r"(?! [0-9a-f]{2}(?![0-9a-z_]))"
    return re.compile(_TB + rx + _TE)


def contains(text: str, ident: str) -> bool:
    """B3.1: the chunk text holds the identifier as a whole token (byte strings: as whole groups)."""
    return _ident_rx(ident).search(_norm(text)) is not None


def _n_ids(c: dict, ids: list[str]) -> int:
    return sum(contains(c["text"], i) for i in ids)


class Exact:
    """B3.2 (a): chunks containing a query identifier, after access control and the product filter (those of the
    BM25 index); ordered by distinct identifiers contained, then BM25 score, then chunk_id. Empty without identifiers."""

    def __init__(self, bm25: BM25):
        self.bm, self.chunks = bm25, bm25.chunks

    def search(self, query: str, k: int = TOP_K) -> list[tuple[float, dict]]:
        ids = identifiers(query)
        keep = self.bm.analyzer.route(query) if self.bm.analyzer.router else []
        self.last_route = {"products": keep, "filtered": bool(keep)}
        terms = self.bm.terms(query) if ids else []
        hits = [(n, self.bm.score(i, terms), c) for i, c in enumerate(self.chunks)
                if not (keep and c.get("product_id") and c["product_id"] not in keep) and (n := _n_ids(c, ids))]
        hits.sort(key=lambda t: (-t[0], -t[1], t[2]["chunk_id"]))
        self.last = {"identifiers": ids, "size": len(hits)}  # size before the depth cut (trace, B3.8)
        return [(float(n), c) for n, _, c in hits[:k]]


class Promoted:
    """B3.2 (b): the full BM25 ranking with chunks containing a query identifier first (same order key as Exact),
    then cut. Without identifiers this is exactly the BM25 ranking."""

    def __init__(self, bm25: BM25):
        self.bm, self.chunks, self.analyzer = bm25, bm25.chunks, bm25.analyzer

    def search(self, query: str, k: int = TOP_K) -> list[tuple[float, dict]]:
        hits = self.bm.search(query, k=len(self.chunks))
        self.last_route = self.bm.last_route
        ids = identifiers(query)
        n = {c["chunk_id"]: _n_ids(c, ids) for _, c in hits} if ids else {}
        if ids:  # stable sort: BM25 order (score, chunk_id) kept within each count
            hits = sorted(hits, key=lambda sc: -n[sc[1]["chunk_id"]])
        self.last_promoted = {cid for cid, x in n.items() if x}
        return hits[:k]


def b3_lane(bm: BM25, dense: Dense, b3: str | None):
    """The fused answer path with one B3 setting: None (S9), 'exact' (a) or 'promote' (b)."""
    if b3 is None:
        return Fused(bm, dense)
    if b3 == "exact":
        return Fused(bm, dense, Exact(bm))
    if b3 == "promote":
        return Fused(Promoted(bm), dense)
    raise ValueError(f"unknown B3 setting {b3!r}")


def b3_groups(qs: list[dict], chunks: list[dict]) -> dict[str, int]:
    """B3.4 (iii), evaluation only: 1 = an extracted identifier is in a gold evidence section as written,
    2 = extracted but not contained, 3 = none extracted."""
    sec = collections.defaultdict(list)
    for c in chunks:
        sec[(c["doc_id"], c["section_index"])].append(c)
    out = {}
    for q in qs:
        ids = identifiers(q["question"])
        gold = [c for r in q["relevant"] for c in sec[(r["doc_id"], r["section_index"])]]
        out[q["id"]] = 3 if not ids else (1 if any(_n_ids(c, ids) for c in gold) else 2)
    return out


def b3_guard(base: list[dict], cand: list[dict], groups: dict[str, int]) -> dict:
    """B3.4 (iii): per group better / worse by evidence rank (None = 99; None -> None unchanged), the worse ids,
    the group 1 worse among questions found in the base, and how many group 3 rows differ at all."""
    b = {r["id"]: r for r in base}
    rk = lambda r: r.get("evidence_rank") or 99  # noqa: E731
    out = {g: {"n": 0, "better": 0, "worse": 0} for g in (1, 2, 3)}
    worse, g1_found_worse, g3_changed = [], 0, 0
    for r in cand:
        g, o = groups[r["id"]], b[r["id"]]
        out[g]["n"] += 1
        out[g]["better"] += rk(r) < rk(o)
        if rk(r) > rk(o):
            out[g]["worse"] += 1
            worse.append(r["id"])
            g1_found_worse += g == 1 and rk(o) <= 6
        g3_changed += g == 3 and (r["top"], r["top_score"], r["score_margin"]) != (o["top"], o["top_score"], o["score_margin"])
    return {"groups": {str(g): v for g, v in out.items()}, "worse_ids": sorted(worse),
            "group1_found_worse": g1_found_worse, "group3_changed": g3_changed}


def _tech_hit1(rows: list[dict]) -> int:
    return sum(r["evidence_hit"][1] for r in rows if r["category"] == "technical_identifier" and "evidence_hit" in r)


def _median(v: list[float]):
    v = sorted(x for x in v if x is not None)
    if not v:
        return None
    m = len(v) // 2
    return round(v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2, 4)


def _conflict(rows: list[dict], qs: list[dict]) -> dict:
    """B3.6: single-product questions, routed / unrouted, and how many of each are contaminated (counts)."""
    want = {q["id"]: set(q["entities"]["products"]) for q in qs if len(q["entities"]["products"]) == 1}
    sp = [x for x in rows if x["id"] in want]
    dirty = lambda x: bool(x.get("contamination") and x["contamination"][6])  # noqa: E731
    routed = [x for x in sp if want[x["id"]] <= set(x["route"]["products"])]
    un = [x for x in sp if x not in routed]
    return {"single": len(sp), "routed": len(routed), "routed_contaminated": sum(map(dirty, routed)),
            "unrouted": len(un), "unrouted_contaminated": sum(map(dirty, un))}


def run_b3(switches: tuple = CONFIGS["S7-adopted"]) -> dict:
    """B3.3-B3.8 on the v2 sets: the answer path bm25+granite and the two candidates, adoption, model re-comparison.
    B2.5: `switches` is the BM25 lane's tuple (default S7-adopted = B3.json); every lane routes with it."""
    chunks = load_chunks()
    sets = {"dev": benchmark.load_jsonl(benchmark.BENCH_V2), "holdout": benchmark.load_jsonl(benchmark.HOLDOUT_V2)}
    bm = BM25(chunks, analyzer=Analyzer(switches))
    stores = {m: load_vectors(m) for m in S9_LOCAL}
    run = lambda m, b3: _run_ix(b3_lane(bm, Dense(chunks, stores[m], prefix=True, switches=switches), b3), sets)  # noqa: E731
    r = {"pre_s6": _run_routed(chunks, sets, PRE_S6)}
    cfg = {"pre_s6": PRE_S6}
    for b3, n in B3_NAMES.items():
        r[n], cfg[n] = run("granite", b3), switches
    base = B3_NAMES[None]
    groups = {s: b3_groups(qs, chunks) for s, qs in sets.items()}
    res: dict = {"sets": {s: len(q) for s, q in sets.items()}, "rrf": {"k": RRF_K, "depth": RRF_DEPTH, "weights": "equal"},
                 "safety": {}, "candidates": {}}
    rows = lambda n, s: r[n][s]["rows"]  # noqa: E731
    res["measured"] = {}  # Measured paragraph, re-measured: groups overall and within technical_identifier
    for s in sets:
        tech = [x for x in rows(base, s) if x["category"] == "technical_identifier"]
        res["measured"][s] = {
            "groups": {str(g): sum(v == g for v in groups[s].values()) for g in (1, 2, 3)},
            "technical_identifier": {"n": len(tech), "EvidenceHit@1": _tech_hit1(tech),
                                     "by_group": {str(g): {"n": sum(groups[s][x["id"]] == g for x in tech),
                                                           "miss_rank1": sum(groups[s][x["id"]] == g and not x["evidence_hit"][1] for x in tech)}
                                                  for g in (1, 2, 3)}}}
    for b3 in ("exact", "promote"):
        n = B3_NAMES[b3]
        c = {"S5_S6": _judge(res, r, cfg, sets, base, n)}  # (i)
        hit = {s: [_tech_hit1(rows(base, s)), _tech_hit1(rows(n, s))] for s in sets}
        c["technical_identifier_EvidenceHit@1"] = hit
        c["ii"] = hit["dev"][1] - hit["dev"][0] >= 2 and hit["holdout"][1] >= hit["holdout"][0]
        g = {s: b3_guard(rows(base, s), rows(n, s), groups[s]) for s in sets}
        hg = g["holdout"]
        c["guard"] = {"dev": g["dev"], "holdout": {"groups": hg["groups"], "worse_total": len(hg["worse_ids"]),
                                                   "group3_changed": hg["group3_changed"]}}  # sealed: counts only
        c["iii"] = (g["dev"]["group1_found_worse"] == 0 and g["dev"]["groups"]["2"]["worse"] == 0
                    and g["dev"]["groups"]["3"]["worse"] == 0 and g["dev"]["group3_changed"] == 0
                    and len(hg["worse_ids"]) <= 1 and hg["groups"]["3"]["worse"] == 0)
        c["i"] = c["S5_S6"]["adopt"]
        c["adopt"] = c["i"] and c["ii"] and c["iii"]
        res["candidates"][b3] = c
    ok = [b3 for b3 in ("exact", "promote") if res["candidates"][b3]["adopt"]]
    if len(ok) == 2:  # (a) only if it beats (b) on dev technical_identifier Hit@1 by at least 2 questions
        h = lambda b3: res["candidates"][b3]["technical_identifier_EvidenceHit@1"]["dev"][1]  # noqa: E731
        verdict = "exact" if h("exact") - h("promote") >= 2 else "promote"
    else:
        verdict = ok[0] if ok else None
    res["verdict"], res["verdict_config"] = verdict, B3_NAMES[verdict]
    # B3.5: the four local models with the adopted setting, S9 item 5 rule on v2 dev
    mc = {}
    for m in S9_LOCAL:
        n = f"bm25+{m}" + {None: "", "exact": "+exact", "promote": "(promoted)"}[verdict]
        mc[m] = n
        if m != "granite":
            r[n], cfg[n] = run(m, verdict), switches
    mc["granite"] = B3_NAMES[verdict]
    speed = {m: (json.loads((EMBEDDINGS / m / "meta.json").read_text("utf-8")).get("speed_fp32") or {})
             .get("query_median_s", float("inf")) for m in S9_LOCAL}
    ties = tie_group({mc[m]: rows(mc[m], "dev") for m in S9_LOCAL})
    by_name = {v: m for m, v in mc.items()}
    sel = min(ties["tied"], key=lambda c: (DENSE[by_name[c]][1], speed[by_name[c]], c))
    res["models"] = {**ties, "selected": sel, "current": mc["granite"],
                     "bm25+bge-m3": {s: r[mc["bge-m3"]][s]["overall"]["EvidenceMRR"] for s in sets}}
    res["models"]["switch"] = (_judge(res, r, cfg, sets, mc["granite"], sel) if sel != mc["granite"]
                               else {"adopt": False, "reason": "selected = current"})
    # B3.6: contamination of single-product questions on the final path (routed / unrouted)
    fin = B3_NAMES[verdict]
    res["conflict"] = {s: _conflict(rows(fin, s), qs) for s, qs in sets.items()}
    # B3.8: Gate-side score report, lane size, extractor recall
    res["scores_non_answerable"] = {}
    for n in B3_NAMES.values():
        for s in sets:
            out = {}
            for cat in ("unsupported", "ambiguous", "escalation"):
                for has, lab in ((True, "extracted"), (False, "none")):
                    v = [x for x in rows(n, s) if x["category"] == cat
                         and bool(groups[s][x["id"]] != 3) == has]
                    out[f"{cat}/{lab}"] = {"n": len(v), "median_top1": _median([x["top_score"] for x in v]),
                                           "median_margin": _median([x["score_margin"] for x in v])}
            res["scores_non_answerable"].setdefault(n, {})[s] = out
    res["lane_size"], res["extractor_recall"] = {}, {}
    for s, qs in sets.items():
        idents = sorted({i for q in qs for i in identifiers(q["question"])})
        size = [sum(contains(c["text"], i) for c in chunks) for i in idents]
        res["lane_size"][s] = {"identifiers": len(idents), "max_chunks": max(size, default=0),
                               "over_depth": sum(x > RRF_DEPTH for x in size), "n_chunks": len(chunks)}
        ent = [(q, e) for q in qs for e in q["entities"]["identifiers"]]
        hit = lambda q, e: bool(set(identifiers(e)) & set(identifiers(q["question"])))  # noqa: E731
        withe = [q for q in qs if q["entities"]["identifiers"]]
        res["extractor_recall"][s] = {
            "entities": len(ent), "entities_matched": sum(hit(q, e) for q, e in ent),
            "questions_with_entities": len(withe),
            "questions_matched": sum(any(hit(q, e) for e in q["entities"]["identifiers"]) for q in withe),
            "rule": "an entities.identifiers string matches when the extractor finds in it an identifier it also finds in the question"}
    old = {x["id"]: x for x in rows(base, "dev")}
    res["changes_dev"] = {B3_NAMES[b3]: [{"id": x["id"], "group": groups["dev"][x["id"]],
                                          "evidence_rank": [old[x["id"]].get("evidence_rank"), x.get("evidence_rank")]}
                                         for x in rows(B3_NAMES[b3], "dev")
                                         if x.get("evidence_rank") != old[x["id"]].get("evidence_rank")]
                          for b3 in ("exact", "promote")}
    res["configs"] = {n: {"dev": x["dev"], "holdout": seal(x["holdout"])} for n, x in r.items()}
    for x in res["configs"].values():
        for row in x["dev"]["rows"]:
            row.pop("route", None)
    return res


# ------------------------------------------------------------- B2 identifier and model-name notation
B2_RESULTS = ROOT / "eval" / "results" / "B2.json"


def b2_effect(base: list[dict], cand: list[dict], affected: set[str]) -> dict:
    """B2.4 (ii)-(iv) on one set, counts only. Evidence rank None counts as 99; worse = a higher rank."""
    b = {r["id"]: r for r in base}
    rk = lambda r: r.get("evidence_rank") or 99  # noqa: E731
    same = lambda r, o: (r["top"], r["top_score"], r["score_margin"]) == (o["top"], o["top_score"], o["score_margin"])  # noqa: E731
    ans = [r for r in cand if "evidence_rr" in r]
    aff = [r for r in ans if r["id"] in affected]
    un = [r for r in cand if r["id"] not in affected]
    return {"affected": sum(r["id"] in affected for r in cand), "affected_answerable": len(aff),
            "better": sum(rk(r) < rk(b[r["id"]]) for r in aff), "worse": sum(rk(r) > rk(b[r["id"]]) for r in aff),
            "unaffected": len(un), "unaffected_identical": sum(same(r, b[r["id"]]) for r in un),
            "worse_all": sum(rk(r) > rk(b[r["id"]]) for r in ans),
            "found_worse": sum(rk(r) > rk(b[r["id"]]) and rk(b[r["id"]]) <= 6 for r in ans)}


def b2_routes(base: list[dict], cand: list[dict], qs: list[dict]) -> dict:
    """B2.4 (v), counts: routed questions that lose their route; new wrong routes (a product outside
    entities.products); new partial routes (a non-empty strict subset for a question naming two or more)."""
    want = {q["id"]: set(q["entities"]["products"]) for q in qs}
    old = {r["id"]: set(r["route"]["products"]) for r in base}
    wrong = lambda i, rt: bool(rt - want[i])  # noqa: E731
    part = lambda i, rt: len(want[i]) >= 2 and bool(rt) and rt < want[i]  # noqa: E731
    out = {"lost": 0, "new_wrong": 0, "new_partial": 0}
    for r in cand:
        i, rt = r["id"], set(r["route"]["products"])
        out["lost"] += bool(old[i]) and not rt
        out["new_wrong"] += wrong(i, rt) and not wrong(i, old[i])
        out["new_partial"] += part(i, rt) and not part(i, old[i])
    return out


def b2_rule(name: str, c: dict) -> dict:
    """B2.4 checks (i)-(v) from a candidate's S5_S6, effect and (for `model`) routes blocks. `bare_model` never adopts."""
    e = c["effect"]
    out = {"i": c["S5_S6"]["adopt"], "holdout_testable": e["holdout"]["affected"] >= 5}
    out["ii"] = e["dev"]["better"] >= 2 and e["holdout"]["better"] >= e["holdout"]["worse"] and out["holdout_testable"]
    out["iii"] = all(x["unaffected_identical"] == x["unaffected"] for x in e.values())
    out["iv"] = e["dev"]["found_worse"] == 0 and e["holdout"]["worse_all"] <= 1
    out["v"] = all(not any(x.values()) for x in (c.get("routes") or {}).values())
    out["adopt"] = "bare_model" not in name and all(out[k] for k in ("i", "ii", "iii", "iv", "v"))
    return out


def b2_verdict(single: dict[str, dict], combined: dict | None) -> tuple[str, ...]:
    """B2.4: every family that passed alone if their combination passes; otherwise the one with the highest dev
    EvidenceMRR gain (ties: hex, param, model); none passed = ()."""
    ok = [f for f in B2_FAMILIES if single[f]["adopt"]]
    if len(ok) < 2:
        return tuple(ok)
    if combined and combined["adopt"]:
        return tuple(ok)
    return (min(ok, key=lambda f: (-single[f]["S5_S6"]["dev_EvidenceMRR_gain"], B2_FAMILIES.index(f))),)


def run_b2() -> dict:
    """B2.3-B2.8 on the v2 sets: each family on the answer path bm25+granite (base S7-adopted, B3 off), the
    combination, bare_model for the record, adoption; then the B3 runner re-run on the adopted switches."""
    chunks = load_chunks()
    sets = {"dev": benchmark.load_jsonl(benchmark.BENCH_V2), "holdout": benchmark.load_jsonl(benchmark.HOLDOUT_V2)}
    store = load_vectors("granite")
    base, s7 = "bm25+granite", CONFIGS["S7-adopted"]
    r, cfg, ix = {"pre_s6": _run_routed(chunks, sets, PRE_S6)}, {"pre_s6": PRE_S6}, {}

    def run(name: str, sw: tuple) -> None:
        ix[name] = BM25(chunks, analyzer=Analyzer(sw))
        r[name] = _run_ix(Fused(ix[name], Dense(chunks, store, prefix=True, switches=sw)), sets)
        cfg[name] = sw

    rows = lambda n, s: r[n][s]["rows"]  # noqa: E731
    res: dict = {"sets": {s: len(q) for s, q in sets.items()}, "base": {"name": base, "switches": list(s7)},
                 "safety": {}, "candidates": {}}

    def judge(c: str, b: str = base) -> dict:
        aff = {s: {q["id"] for q in qs if ix[c].terms(q["question"]) != ix[b].terms(q["question"])
                   or ix[c].analyzer.route(q["question"]) != ix[b].analyzer.route(q["question"])} for s, qs in sets.items()}
        out = {"switches": list(cfg[c]), "against": b, "S5_S6": _judge(res, r, cfg, sets, b, c),
               "effect": {s: b2_effect(rows(b, s), rows(c, s), aff[s]) for s in sets}}
        if "model" in cfg[c]:
            out["routes"] = {s: b2_routes(rows(b, s), rows(c, s), qs) for s, qs in sets.items()}
        out |= b2_rule(c, out)
        old = {x["id"]: x for x in rows(b, "dev")}
        out["changes_dev"] = [{"id": x["id"], "evidence_rank": [old[x["id"]].get("evidence_rank"), x.get("evidence_rank")]}
                              for x in rows(c, "dev") if x.get("evidence_rank") != old[x["id"]].get("evidence_rank")]
        out["affected_dev"] = sorted(aff["dev"])  # dev ids; the holdout has counts only (effect)
        return out

    run(base, s7)
    for f in B2_FAMILIES:
        run(f"B2-{f}", CONFIGS[f"B2-{f}"])
        res["candidates"][f] = judge(f"B2-{f}")
    run("B2-bare_model", CONFIGS["B2-bare_model"])
    res["bare_model"] = {"vs " + b: judge("B2-bare_model", b) for b in (base, "B2-model")}  # record only
    ok = [f for f in B2_FAMILIES if res["candidates"][f]["adopt"]]
    res["combined_switches"] = list(s7 + tuple(ok))
    combined = None
    if len(ok) >= 2:
        run("B2-combined", s7 + tuple(ok))
        combined = res["combined"] = judge("B2-combined")
    verdict = b2_verdict(res["candidates"], combined)
    res["verdict"], res["verdict_switches"] = list(verdict), list(s7 + verdict)
    res["conflict"] = {n: {s: _conflict(rows(n, s), qs) for s, qs in sets.items()}  # routed / unrouted (B3.6)
                       for n in (base, "B2-model", "B2-bare_model", *(["B2-combined"] if combined else []))}
    vocab = set(ix[base].idf)
    res["measured"] = {s: {"technical_identifier": sum(q["category"] == "technical_identifier" for q in qs),
                           **{f: sum(bool(ix[f"B2-{f}"].appended(q["question"]).get(f)) for q in qs) for f in ("hex", "param")},
                           "model_variant_routed": sum(ix["B2-model"].analyzer.route(q["question"]) != ix[base].analyzer.route(q["question"]) for q in qs),
                           "bare_model_fires": sum(bool(ix["B2-bare_model"].appended(q["question"]).get("bare_model")) for q in qs)}
                       for s, qs in sets.items()}
    res["index_unchanged"] = all(ix[n].tf == ix[base].tf and ix[n].idf == ix[base].idf and ix[n].avgdl == ix[base].avgdl
                                 for n in ix) and len(vocab) > 0  # B2.1: query side only
    res["b3_on_b2"] = run_b3(s7 + verdict)  # B2.5: unchanged B3 runner on the adopted BM25 lane
    res["configs"] = {n: {"dev": x["dev"], "holdout": seal(x["holdout"])} for n, x in r.items()}
    for x in res["configs"].values():
        for row in x["dev"]["rows"]:
            row.pop("route", None)
    return res


# ------------------------------------------------------------- Dense-2 more local lanes
DENSE2_RESULTS = ROOT / "eval" / "results" / "Dense2.json"
DENSE2_NEW = ("emb-gemma", "arctic-l2", "e5-large-i", "qwen3-4b", "m3-sparse", "m3-colbert")  # Dense-2.1
DENSE.update({"emb-gemma": ("local", 308e6), "arctic-l2": ("local", 568e6), "e5-large-i": ("local", 560e6),
              "qwen3-4b": ("local", 4.02e9), "m3-sparse": ("local", 568e6), "m3-colbert": ("local", 568e6)})
LANE_MODEL = {"m3-sparse": "bge-m3", "m3-colbert": "bge-m3"}  # Dense-2.5 (iii): the bge-m3 forward pass
LIVE_GB, LIVE_S = 4.0, 2.0  # Dense-2.5: summed peak memory and summed median query time of a config's models


class Scored(Dense):
    """Dense-2.2: a lane from stored per-question chunk scores (bge-m3 sparse / multi-vector); benchmark only."""

    def __init__(self, chunks: list[dict], scores: dict[str, dict[str, float]], switches: tuple):
        self.chunks, self.scores, self.encode = chunks, scores, None
        self.dkey = [emb_key("document", prefix_text(c, c["text"])) for c in chunks]
        self.analyzer = Analyzer(tuple(x for x in switches if x in ROUTE_SWITCHES))

    def search(self, query: str, k: int = TOP_K) -> list[tuple[float, dict]]:
        s = self.scores[emb_key("query", query)]  # KeyError = not scored yet: run embed.py --model m3
        keep = self.analyzer.route(query) if self.analyzer.router else []
        self.last_route = {"products": keep, "filtered": bool(keep)}
        scored = [(s[d], c) for c, d in zip(self.chunks, self.dkey) if s[d] > 0  # zero: no evidence, as BM25
                  and not (keep and c.get("product_id") and c["product_id"] not in keep)]
        scored.sort(key=lambda sc: (-sc[0], sc[1]["chunk_id"]))
        return scored[:k]


class Cached:
    """Dense-2: one search per question at RRF depth, shared by every config that uses the lane."""

    def __init__(self, lane):
        self.lane, self.memo = lane, {}

    def search(self, query: str, k: int = TOP_K) -> list[tuple[float, dict]]:
        if query not in self.memo:
            self.memo[query] = (self.lane.search(query, max(k, RRF_DEPTH)), self.lane.last_route)
        hits, self.last_route = self.memo[query]
        return hits[:k]


def corpus_hash(chunks: list[dict]) -> str:
    """Dense-2.2: the visible prefix texts a stored-score lane was computed on; a re-ingest makes it stale."""
    return hashlib.sha256("\n".join(sorted(emb_key("document", prefix_text(c, c["text"])) for c in chunks)).encode()).hexdigest()


def load_scores(lane: str, chunks: list[dict] | None = None) -> dict[str, dict[str, float]]:
    meta = json.loads((EMBEDDINGS / lane / "meta.json").read_text("utf-8"))
    if chunks is not None and meta.get("corpus") != corpus_hash(chunks):
        raise SystemExit(f"{lane}: stored scores are for another chunk set; re-run embed.py --model m3")
    path = EMBEDDINGS / lane / "scores.jsonl"
    return {r["sha"]: r["s"] for r in map(json.loads, path.read_text("utf-8").splitlines()) if r}


def paired_interval(a: dict[str, float], b: dict[str, float], n: int = 10000, seed: int = 0) -> list[float]:
    """Paired bootstrap 95% interval of mean(a - b) over b's questions (S9.5 method)."""
    d = [a[q] - b[q] for q in sorted(b)]
    rng = random.Random(seed)
    means = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(n))
    return [round(means[int(0.025 * n)], 4), round(means[int(0.975 * n) - 1], 4)]


def live(lanes: tuple, models: dict, suspect: frozenset = frozenset()) -> dict:
    """Dense-2.5: eligibility of a config from its distinct models' item-0 measurements (meta.json `live`)."""
    ms = sorted({LANE_MODEL.get(x, x) for x in lanes if x != "bm25"})
    gb = sum(models[m]["need_gb"] for m in ms)
    sec = sum(models[m]["query_median_s"] for m in ms)
    why = [r for r, bad in (("no live path", any(x in LANE_MODEL for x in lanes)),
                            ("pipeline suspect", any(x in suspect for x in lanes)),
                            (f"memory {gb:.1f} GB > {LIVE_GB}", gb > LIVE_GB + 1e-9),
                            (f"query {sec:.2f} s > {LIVE_S}", sec > LIVE_S + 1e-9)) if bad]
    return {"models": ms, "gb": round(gb, 2), "query_s": round(sec, 3), "params": sum(DENSE[m][1] for m in ms),
            "eligible": not why, "reason": "; ".join(why)}


def simplest(tied: list[str], lanes: dict[str, tuple], lv: dict[str, dict]) -> str:
    """Dense-2.6 (i): fewer lanes (BM25 counts), then fewer parameters, then faster query time, then name."""
    return min(tied, key=lambda c: (len(lanes[c]), lv[c]["params"], lv[c]["query_s"], c))


def select(dev_rows: dict[str, list[dict]], base: str, lanes: dict[str, tuple], lv: dict[str, dict]) -> dict:
    """Dense-2.6 (i): best of the eligible pool, its tie group; the base stays when it is inside the tie."""
    pool = sorted(c for c in dev_rows if lv[c]["eligible"])
    ties = tie_group({c: dev_rows[c] for c in pool})
    keep = base in ties["tied"]
    return {**ties, "pool": len(pool), "base_in_tie": keep, "selected": base if keep else simplest(ties["tied"], lanes, lv)}


B2A = "bm25(B2-adopted)"  # Dense-2.4: config names carry the BM25 setting


def _cname(lanes: tuple) -> str:
    return "+".join(B2A if x == "bm25" else x for x in lanes) if len(lanes) > 1 else f"{lanes[0]}:prefix"


def run_dense2() -> dict:
    """Dense-2.3-2.7 on the v2 sets: each lane alone, BM25 + one or two lanes, BM25 + the three bge-m3 outputs,
    two re-weighting controls; eligibility from the item-0 measurements; base-first selection."""
    chunks = load_chunks()
    sets = v2_sets()
    sw = CONFIGS["B2-adopted"]
    base = f"{B2A}+granite"
    r, cfg = {"pre_s6": _run_routed(chunks, sets, PRE_S6)}, {"pre_s6": PRE_S6}
    res: dict = {"sets": {s: len(q) for s, q in sets.items()}, "base": base, "switches": list(sw), "safety": {},
                 "rrf": {"k": RRF_K, "depth": RRF_DEPTH, "weights": "equal"}, "models": {}}
    names = [m for m in (*S9_LOCAL, *DENSE2_NEW) if (EMBEDDINGS / m / "meta.json").exists()]
    res["skipped"] = [m for m in (*S9_LOCAL, *DENSE2_NEW) if m not in names]  # Dense-2.1: could not run
    lane = {"bm25": Cached(BM25(chunks, analyzer=Analyzer(sw)))}
    meta = {}
    for m in names:
        meta[m] = json.loads((EMBEDDINGS / m / "meta.json").read_text("utf-8"))
        res["models"][m] = {k: meta[m].get(k) for k in ("model_id", "revision", "license", "dtype", "dim",
                                                         "max_seq_length", "truncated", "truncated_v2", "live",
                                                         "dense_check_min_cos", "prompt_names", "backend", "weights", "colbert_dtype")}
        lane[m] = Cached(Scored(chunks, load_scores(m, chunks), sw) if m in LANE_MODEL else
                         Dense(chunks, load_vectors(m), prefix=True, switches=sw))
    inf = {"need_gb": float("inf"), "query_median_s": float("inf")}  # Dense-2.0: no measurement, not eligible
    models = {m: {k: (meta[m].get("live") or inf)[k] for k in inf} for m in names if m not in LANE_MODEL}
    res["live_models"] = models
    combos = {_cname((m,)): (m,) for m in names} | {_cname(("bm25", m)): ("bm25", m) for m in names}
    combos |= {_cname(("bm25", a, b)): ("bm25", a, b) for a, b in itertools.combinations(names, 2)}
    if {"bge-m3", *LANE_MODEL} <= set(names):
        combos[_cname(("bm25", "bge-m3", *LANE_MODEL))] = ("bm25", "bge-m3", *LANE_MODEL)
    controls = {f"{B2A}+granite+granite": ("bm25", "granite", "granite"), f"{B2A}+{B2A}+granite": ("bm25", "bm25", "granite")}
    combos |= controls
    res["bm25_alone"] = "bm25:B2-adopted"
    r[res["bm25_alone"]] = _run_ix(lane["bm25"], sets)
    for c, ls in combos.items():
        r[c] = _run_ix(lane[ls[0]] if len(ls) == 1 else Fused(*(lane[x] for x in ls)), sets)
        cfg[c] = sw
    alone = lambda m: r[_cname((m,))]["dev"]["overall"]["EvidenceMRR"]  # noqa: E731
    suspect = frozenset(m for m in names if m == "qwen3-4b" and "qwen3" in names and alone(m) < alone("qwen3") - 0.05)
    res["pipeline_suspect"] = sorted(suspect)
    fused = [c for c, ls in combos.items() if ls[0] == "bm25" and c not in controls]
    lv = {c: live(combos[c][1:], models, suspect) for c in fused}
    lv |= {c: {**live(combos[c][1:], models, suspect), "eligible": False, "reason": "control"} for c in controls}
    res["live"] = lv
    sel = select({c: r[c]["dev"]["rows"] for c in fused}, base, combos, lv)
    res["selection"] = {**sel, "lanes": list(combos[sel["selected"]]),
                        "bonferroni_interval_vs_base": None}
    if sel["selected"] != base:
        rb, rc = _rr(r[base]["dev"]["rows"]), _rr(r[sel["selected"]]["dev"]["rows"])
        d = [rc[q] - rb[q] for q in sorted(rb)]
        rng, n, a = random.Random(0), 10000, 0.05 / max(sel["pool"], 1)
        means = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(n))
        res["selection"]["bonferroni_interval_vs_base"] = [round(means[int(a / 2 * n)], 4), round(means[int((1 - a / 2) * n) - 1], 4)]
        res["verdict"] = _judge(res, r, cfg, sets, base, sel["selected"])
    else:
        res["verdict"] = {"adopt": False, "reason": "base inside the tie group" if sel["base_in_tie"] else "selected = base"}
    rb = {s: _rr(r[base][s]["rows"]) for s in sets}
    pooled = lambda c: paired_interval({f"{s}:{q}": v for s in sets for q, v in _rr(r[c][s]["rows"]).items()},  # noqa: E731
                                       {f"{s}:{q}": v for s in sets for q, v in rb[s].items()})
    res["table"] = {}
    for c in combos:
        o = {s: r[c][s]["overall"] for s in sets}
        row = {f"{s}_{k}": o[s][k] for s in sets for k in ("EvidenceMRR", "MRR", "EvidenceHit@1", "EvidenceHit@6",
                                                           "Contamination@6")}
        row["lanes"] = list(combos[c])
        row["truncated"] = {m: res["models"][m].get("truncated") for m in combos[c] if m in res["models"]}
        if c in lv:
            row |= {k: lv[c][k] for k in ("models", "params", "gb", "query_s", "eligible", "reason")}
            row["licence"] = sorted({str(meta[m].get("license")) for m in lv[c]["models"]})
        if c != base and combos[c][0] == "bm25":
            row["interval_dev"] = paired_interval(_rr(r[c]["dev"]["rows"]), rb["dev"])
            row["interval_pooled_seen_data"] = pooled(c)
        res["table"][c] = row
    elig = [c for c in fused if lv[c]["eligible"]]
    inel = [c for c in fused if not lv[c]["eligible"]]
    dev_e = lambda c: r[c]["dev"]["overall"]["EvidenceMRR"]  # noqa: E731
    if inel and elig:
        bi, be = max(sorted(inel), key=dev_e), max(sorted(elig), key=dev_e)
        res["best_ineligible"] = {"config": bi, "reason": lv[bi]["reason"], "dev_EvidenceMRR": dev_e(bi),
                                  "vs_best_eligible": be, "interval": paired_interval(_rr(r[bi]["dev"]["rows"]),
                                                                                      _rr(r[be]["dev"]["rows"]))}
    best_all = max(sorted(fused), key=dev_e)
    res["recommendation"] = {"best_overall_dev": best_all, "dev_EvidenceMRR": dev_e(best_all),
                             "interval_pooled_seen_data": pooled(best_all) if best_all != base else None,
                             "note": "claude_2 reading, not the rule; see verdict"}
    res["by_category_dev"] = {c: {k: v["EvidenceMRR"] for k, v in r[c]["dev"]["by_category"].items()}
                              for c in sorted(set(elig) | {base, best_all})}
    res["controls"] = {c: round(dev_e(c) - dev_e(base), 4) for c in controls}
    g = json.loads((ROOT / "eval" / "results" / "gemini_v2.json").read_text("utf-8"))
    res["gemini_reference"] = {n: {s: x[s]["EvidenceMRR"] for s in sets if s in x}
                               for n, x in g.get("configs", {}).items() if "gemini" in n}
    gold = {q["id"]: {emb_key("document", prefix_text(c, c["text"])) for c in chunks if c["chunk_id"] in set(q.get("relevant_chunk_ids") or [])}
            for q in sets["dev"]}
    res["truncation_split_dev"] = {}
    for m in names:
        if m in LANE_MODEL:
            continue
        tk = set(meta[m].get("truncated_keys") or [])
        rows = r[_cname((m,))]["dev"]["rows"]
        hit = [x for x in rows if x.get("evidence_rr") is not None and gold.get(x["id"], set()) & tk]
        rest = [x for x in rows if x.get("evidence_rr") is not None and not gold.get(x["id"], set()) & tk]
        mean = lambda v: round(sum(x["evidence_rr"] for x in v) / len(v), 4) if v else None  # noqa: E731
        res["truncation_split_dev"][m] = {"n_truncated_evidence": len(hit), "EvidenceMRR_truncated": mean(hit),
                                          "EvidenceMRR_rest": mean(rest)}
    res["complementarity"] = {}
    bd = {s: {x["id"]: _found(x) for x in r[res["bm25_alone"]][s]["rows"]} for s in sets}
    for m in names:
        c = _cname(("bm25", m))
        res["complementarity"][c] = {
            "dev": {"fused_only": [x["id"] for x in r[c]["dev"]["rows"] if _found(x) and not bd["dev"][x["id"]]],
                    "bm25_only": [x["id"] for x in r[c]["dev"]["rows"] if not _found(x) and bd["dev"][x["id"]]]},
            "holdout": {"fused_only": sum(_found(x) and not bd["holdout"][x["id"]] for x in r[c]["holdout"]["rows"]),
                        "bm25_only": sum(not _found(x) and bd["holdout"][x["id"]] for x in r[c]["holdout"]["rows"])}}
    res["configs"] = {n: {"dev": x["dev"], "holdout": seal(x["holdout"])} for n, x in r.items()}
    for x in res["configs"].values():
        for row in x["dev"]["rows"]:
            row.pop("route", None)
    return res


# ------------------------------------------------------------- Rerank
RERANK_RESULTS = ROOT / "eval" / "results" / "Rerank.json"
RERANK_N = (10, 20, 50)  # Rerank.3: not tuned; N = 10 and 20 re-use the first stored scores of N = 50
RR_MODELS = ("bge-rr-m3", "gte-rr", "jina-rr")
RR_MODES = ("rr", "rrf")
RR_LIVE_S, RR_LIVE_GB, RR_GUARD_MIN = 5.0, 4.0, 20  # Rerank.4 (claude_2's limits), Rerank.5 category guard size


def path_dense() -> tuple:
    """The dense lanes of the answer path (DEFAULT_DENSE may become a tuple after Dense-2)."""
    d = DEFAULT_DENSE
    return (d,) if isinstance(d, str) else tuple(d or ())


def path_lane(chunks: list[dict], lanes: tuple, sw: tuple | None = None):
    """The fused answer-path lane for dense lanes `lanes` (BM25 always first), every lane routed with sw (DEFAULT)."""
    sw = DEFAULT if sw is None else sw
    dense = [Scored(chunks, load_scores(m, chunks), sw) if m in LANE_MODEL else
             Dense(chunks, load_vectors(m), prefix=True, switches=sw) for m in lanes]
    return Fused(BM25(chunks, analyzer=Analyzer(sw)), *dense)


def v2_sets() -> dict:
    return {"dev": benchmark.load_jsonl(benchmark.BENCH_V2), "holdout": benchmark.load_jsonl(benchmark.HOLDOUT_V2)}


def candidates(lanes: tuple, n: int = max(RERANK_N), sets: dict | None = None) -> dict[str, list[tuple[str, list[dict]]]]:
    """Rerank.2: per set, each question with the top n chunks of the answer path (after access control and filter)."""
    chunks = load_chunks()
    lane = path_lane(chunks, lanes)
    sets = sets or v2_sets()
    return {s: [(q["question"], [c for _, c in lane.search(q["question"], n)]) for q in qs] for s, qs in sets.items()}


def rr_sample() -> list[dict]:
    """Rerank.0: the 50 dev v2 questions of the measurements (seeded)."""
    by = {q["id"]: q for q in benchmark.load_jsonl(benchmark.BENCH_V2)}
    return [by[i] for i in random.Random(0).sample(sorted(by), 50)]


def pair_key(q: str, doc: str) -> str:
    """Rerank.2: score store key, hashes of the question and the chunk text only (64 + 64 hex)."""
    return emb_key("query", q) + emb_key("document", doc)


class NotScored(KeyError):
    pass


def stored_scorer(store: dict):
    """Benchmark variant: the stored raw logit of every (question, prefix text) pair; a missing pair raises."""
    def score(q: str, cs: list[dict]) -> list[float]:
        try:
            return [store[pair_key(q, prefix_text(c, c["text"]))][0] for c in cs]
        except KeyError:
            raise NotScored("rerank score not stored: run embed.py --rerank-score") from None
    return score


@functools.lru_cache(maxsize=1)
def _rr_model(model: str):
    import embed
    return embed.reranker(model)  # memory gate (need_gb of meta.json) and offline load live in embed.py


@functools.lru_cache(maxsize=2)
def _rr_scorer(model: str):
    """Live variant for retrieve(): a stored score when the pair has one, else the local cross-encoder (loaded once)."""
    import embed
    store = dict(embed.load_rr(model, load_chunks()))

    def score(q: str, cs: list[dict]) -> list[float]:
        texts = [prefix_text(c, c["text"]) for c in cs]
        miss = [i for i, t in enumerate(texts) if pair_key(q, t) not in store]
        if miss:
            tok, m = _rr_model(model)
            for i, x in zip(miss, embed.rr_score(tok, m, [(q, texts[i]) for i in miss])):
                store[pair_key(q, texts[i])] = x
        return [store[pair_key(q, t)][0] for t in texts]
    return score


class Reranked:
    """Rerank.2-3: the top N of a Fused lane reordered by cross-encoder score (`rr`: ties by base rank) or by RRF of the
    base rank and the cross-encoder rank (`rrf`, k 60, equal weights, ties by base rank); chunks outside the top N keep
    their base order after the N. Every hit is a copy of its chunk with base_rank, rrf_score (the base fused score) and
    ce_score (raw logit; None outside the top N). The score returned is ce_score for `rr`, the RRF of two for `rrf`."""

    def __init__(self, base, score, mode: str, n: int):
        if mode not in RR_MODES:
            raise ValueError(f"unknown rerank mode {mode!r}")
        self.base, self.score, self.mode, self.n = base, score, mode, n

    def search(self, query: str, k: int = TOP_K) -> list[tuple[float, dict]]:
        hits = self.base.search(query, max(k, self.n))
        self.last_route = self.base.last_route
        self.last_ranks = getattr(self.base, "last_ranks", {})
        head, tail = hits[:self.n], hits[self.n:]
        ce = self.score(query, [c for _, c in head])
        self.last_ce = max(ce, default=None)  # Gate D: the best cross-encoder score of the pool
        by_ce = sorted(range(len(head)), key=lambda i: (-ce[i], i))
        ce_rank = {i: r for r, i in enumerate(by_ce, 1)}
        out = []
        for i, ((base_s, c), x) in enumerate(zip(head, ce)):
            mix = 1 / (RRF_K + i + 1) + 1 / (RRF_K + ce_rank[i])
            out.append((x if self.mode == "rr" else mix, i,
                        {**c, "base_rank": i + 1, "rrf_score": base_s, "ce_score": x}))
        out.sort(key=lambda t: (-t[0], t[1]))
        out = [(s, c) for s, _, c in out]
        return (out + [(s, {**c, "base_rank": len(head) + j, "rrf_score": s, "ce_score": None})
                       for j, (s, c) in enumerate(tail, 1)])[:k]


def rr_eligibility(metas: dict, skipped: dict | None = None) -> dict:
    """Rerank.4: per model and N, from meta.json (`live`, licence) alone: commercial licence, median added seconds and
    combined peak GB within the limits. Written before any dev question is scored and not changed afterwards."""
    out = {}
    for m in RR_MODELS:
        meta, skip = metas.get(m) or {}, (skipped or {}).get(m)
        lv, lic = meta.get("live") or {}, meta.get("license")
        commercial = bool(lic) and "-nc" not in lic.lower()
        out[m] = {}
        for n in RERANK_N:
            sec, gb = (lv.get("median_s") or {}).get(str(n)), lv.get("need_gb")
            early = sec is None and n > (lv.get("stopped_after_n") or max(RERANK_N))  # item 0 stopped at a smaller N
            why = [r for r, bad in ((f"skipped: {skip}", bool(skip)),
                                    ("not measured: over the limit at a smaller N" if early else "not measured",
                                     sec is None or gb is None),
                                    (f"licence {lic} is not for commercial use", not commercial),
                                    (f"{sec} s > {RR_LIVE_S}", sec is not None and sec > RR_LIVE_S + 1e-9),
                                    (f"{gb} GB > {RR_LIVE_GB}", gb is not None and gb > RR_LIVE_GB + 1e-9)) if bad]
            out[m][str(n)] = {"seconds": sec, "gb": gb, "licence": lic, "commercial": commercial,
                              "eligible": not why, "reason": "; ".join(why)}
    return out


def rr_tier(el: dict) -> int:
    """Rerank.2 tiers: 1 live-eligible at some N, 2 licence-eligible only (quality), 3 not for commercial use (reference)."""
    if not all(e["commercial"] for e in el.values()):
        return 3
    return 1 if any(e["eligible"] for e in el.values()) else 2


def rr_guard(base_rows: list[dict], rows: list[dict]) -> dict:
    """Rerank.5 category guard (dev): a category with >= RR_GUARD_MIN answerable questions fails when the paired
    bootstrap interval of (config - base) per-question EvidenceRR lies wholly below 0; others are reported, not gated."""
    cats, ok = {}, True
    for cat in sorted({x["category"] for x in rows}):
        pick = lambda rs: {x["id"]: x["evidence_rr"] for x in rs if x["category"] == cat and x.get("evidence_rr") is not None}  # noqa: E731
        a, b = pick(rows), pick(base_rows)
        if not a:  # None category: no answerable question
            cats[cat] = {"n": 0, "gated": False, "interval": None, "fail": False}
            continue
        iv = paired_interval(a, b)
        gated = len(a) >= RR_GUARD_MIN
        cats[cat] = {"n": len(a), "gated": gated, "interval": iv, "fail": gated and iv[1] < 0}
        ok = ok and not cats[cat]["fail"]
    return {"passed": ok, "categories": cats}


def rr_select(rr: dict[str, dict[str, float]], pool: list[str], base: str) -> dict:
    """Rerank.5: best of the pool (equal means: by name); tied = the pool configs, and the base, whose paired interval
    of the per-question EvidenceRR difference against the best includes 0 (Dense-2 item 6 (i))."""
    if not pool:
        return {"best": None, "tied": [], "base_in_tie": None, "intervals": {}}
    best = max(sorted(pool), key=lambda c: sum(rr[c].values()) / len(rr[c]))
    iv = {c: paired_interval(rr[c], rr[best]) for c in [*sorted(pool), base] if c != best}
    inside = lambda c: iv[c][0] <= 0 <= iv[c][1]  # noqa: E731
    return {"best": best, "tied": sorted(c for c in pool if c == best or inside(c)), "base_in_tie": base == best or inside(base),
            "intervals": iv}


def rr_cost(table: dict, c: str) -> tuple:
    """Rerank.5 cost order of tied configs: smaller N, `rr` before `rrf` (a cost rule), fewer parameters, faster, name."""
    t = table[c]
    return (t["n"], t["mode"] != "rr", t["params"], t["live"]["seconds"] or float("inf"), c)


def _failing(a: dict, sf: dict) -> list[str]:
    """Which S5 / S6 check a config failed (numbers are in the same record)."""
    out = [n for n, bad in (("S5 dev EvidenceMRR gain > 0", a["dev_EvidenceMRR_gain"] <= 0),
                            ("S5 dev MRR gain > 0", a["dev_MRR_gain"] <= 0),
                            ("S5 holdout EvidenceMRR drop <= one question",
                             a["holdout_EvidenceMRR_drop"] > a["holdout_one_question"] + 1e-4)) if bad]
    return out + [f"S6 ({k}) on {s}" for s, x in sf.items() for k in "abc" if not x[k]]


def run_rerank_stage() -> dict:
    """Rerank.0-6 on the v2 sets: eligibility from meta.json, 3 models x {rr, rrf} x N in (10, 20, 50) from stored
    scores (dev; holdout for the base and the tied group only), category guard, base-first selection with the cost
    cascade through the S5 rule and S6 checks, and a dev-only quality verdict over the licence-eligible configs."""
    import embed
    chunks, sets, sw = load_chunks(), v2_sets(), DEFAULT
    lanes = path_dense()
    base = _cname(("bm25", *lanes))
    metas = {m: json.loads(p.read_text("utf-8")) if (p := embed.RR_OUT / m / "meta.json").exists() else {} for m in RR_MODELS}
    metas = {m: {"license": embed.RERANK[m]["license"]} | metas[m] for m in RR_MODELS}  # licence from the card (item 1)
    skipped = {m: embed.RERANK[m].get("skipped") or ("conversion check failed (amendment B)"
               if (metas[m].get("conversion_check") or {}).get("ok") is False else None) for m in RR_MODELS}
    el = rr_eligibility(metas, skipped)
    tiers = {m: rr_tier(el[m]) for m in RR_MODELS}
    stores = {m: embed.load_rr(m, chunks) for m in RR_MODELS}
    res: dict = {"sets": {s: len(q) for s, q in sets.items()}, "base": base, "switches": list(sw), "lanes": list(lanes),
                 "rrf": {"k": RRF_K, "weights": "equal", "N": list(RERANK_N)}, "safety": {},
                 "score": {"rr": "ce_score (raw logit)", "rrf": "RRF of base rank and cross-encoder rank"},
                 "limits": {"seconds": RR_LIVE_S, "gb": RR_LIVE_GB, "guard_min_answerable": RR_GUARD_MIN},
                 "live": el, "tiers": tiers, "models": {}}
    for m in RR_MODELS:
        c = embed.RERANK[m]
        res["models"][m] = {"model_id": c["id"], "revision": c["revision"], "code_revision": c.get("code_revision"),
                            "license": c["license"], "params": c["params"], "tier": tiers[m], "skipped": skipped[m],
                            "code_sha256": metas[m].get("code_sha256"), "live_measurement": metas[m].get("live"),
                            "truncated_pairs_stored": metas[m].get("truncated_pairs"),
                            "truncated_chunks": len(metas[m].get("truncated_keys") or [])}
    cached = Cached(path_lane(chunks, lanes))
    r, cfg = {"pre_s6": _run_routed(chunks, sets, PRE_S6)}, {"pre_s6": PRE_S6, base: sw}
    r[base] = _run_ix(cached, sets)
    dev, bdev = sets["dev"], r[base]["dev"]
    rb = _rr(bdev["rows"])
    gold = {q["id"]: {emb_key("document", prefix_text(c, c["text"])) for c in chunks if c["chunk_id"] in set(q.get("relevant_chunk_ids") or [])}
            for q in dev}
    mean = lambda v: round(sum(v) / len(v), 4) if v else None  # noqa: E731
    table, make = {}, {}
    for m in RR_MODELS:
        for mode in RR_MODES:
            for n in RERANK_N:
                c = f"{m}:{mode}-{n}"
                make[c] = lambda s, m=m, mode=mode, n=n: _run_ix(Reranked(cached, stored_scorer(stores[m]), mode, n), s)
                row = {"model": m, "mode": mode, "n": n, "tier": tiers[m], "live": el[m][str(n)], "params": embed.RERANK[m]["params"],
                       "score": "ce_score" if mode == "rr" else "rrf2", "revision": embed.RERANK[m]["revision"],
                       "code_revision": embed.RERANK[m].get("code_revision"), "licence": embed.RERANK[m]["license"]}
                try:
                    r[c] = make[c]({"dev": dev})
                except NotScored:
                    table[c] = row | {"run": "not run"}
                    continue
                cfg[c] = sw
                rows, ov = r[c]["dev"]["rows"], r[c]["dev"]["overall"]
                tk = {k[64:] for k, (_, t) in stores[m].items() if t}
                tp = {k for k, (_, t) in stores[m].items() if t}
                hit_ids = {x["id"] for x in rows if x.get("evidence_rr") is not None and gold[x["id"]] and gold[x["id"]] <= tk}
                hit = [x for x in rows if x["id"] in hit_ids]
                rest = [x for x in rows if x.get("evidence_rr") is not None and x["id"] not in hit_ids]
                old = {x["id"]: x for x in bdev["rows"]}
                table[c] = row | {
                    "run": "run", "dev": {k: ov[k] for k in ("EvidenceMRR", "MRR", "Hit@1", "EvidenceHit@1", "EvidenceHit@6", "Contamination@6")},
                    "by_category_dev_EvidenceMRR": {k: v["EvidenceMRR"] for k, v in r[c]["dev"]["by_category"].items()},
                    "interval_dev_vs_base": paired_interval(_rr(rows), rb), "guard": rr_guard(bdev["rows"], rows),
                    "truncation": {"candidate_pairs_truncated": sum(pair_key(q["question"], prefix_text(h, h["text"])) in tp
                                                                    for q in dev for _, h in cached.search(q["question"], n)),
                                   "dev_questions_evidence_all_truncated": len(hit),
                                   "EvidenceMRR_on_those": mean([x["evidence_rr"] for x in hit]),
                                   "EvidenceMRR_on_rest": mean([x["evidence_rr"] for x in rest])},
                    "changes_dev": {"better": [x["id"] for x in rows if x.get("evidence_rr") is not None and x["evidence_rr"] > old[x["id"]]["evidence_rr"]],
                                    "worse": [x["id"] for x in rows if x.get("evidence_rr") is not None and x["evidence_rr"] < old[x["id"]]["evidence_rr"]]}}
    ran = sorted(c for c, t in table.items() if t["run"] == "run")
    ok = lambda c: table[c]["guard"]["passed"]  # noqa: E731
    cost = lambda c: rr_cost(table, c)  # noqa: E731
    rr = {c: _rr(r[c]["dev"]["rows"]) for c in [base, *ran]}
    pool = [c for c in ran if table[c]["live"]["eligible"] and ok(c)]
    res["pool"] = len(pool)
    res["pool_configs"] = pool
    res["selection"] = sel = rr_select(rr, pool, base)
    # holdout: the base and the tied group only (sealed aggregates)
    res["base_result"] = {"dev": {"overall": bdev["overall"], "by_category": bdev["by_category"]}}
    for c in sel["tied"]:
        try:
            r[c] |= make[c]({"holdout": sets["holdout"]})
            table[c]["holdout"] = seal(r[c]["holdout"])
        except NotScored:
            table[c]["holdout"] = "not run"
    res["base_result"]["holdout"] = seal(r[base]["holdout"])
    res["holdout_needed"] = [{"model": m, "n": n} for m, n in
                             sorted({(table[c]["model"], table[c]["n"]) for c in sel["tied"] if table[c]["holdout"] == "not run"})]
    note = "concerns a 512-token reranker on this machine's iGPU (OpenVINO f16) and its limits, not rerankers in general"
    # tier 1 must be complete before any selection (spec item 2): a live-eligible config without dev scores blocks the verdict
    res["tier1_missing"] = sorted(c for c, t in table.items() if t["run"] == "not run" and t["live"]["eligible"])
    if res["tier1_missing"]:
        res["verdict"] = {"result": "pending", "adopt": False, "config": None, "note": note,
                          "reason": "live-eligible configs without dev scores: see tier1_missing"}
    elif not pool:
        res["verdict"] = {"result": "no rerank", "adopt": False, "config": None, "note": note,
                          "reason": "no live-eligible config with dev scores passes the category guard"}
    elif sel["base_in_tie"]:
        res["verdict"] = {"result": "no rerank", "adopt": False, "config": None, "note": note, "reason": "base inside the tie group"}
    else:
        tried, res["verdict"] = {}, None
        for c in sorted(sel["tied"], key=cost):
            if table[c]["holdout"] == "not run":
                res["verdict"] = {"result": "pending", "adopt": False, "config": None, "note": note, "tried": tried,
                                  "reason": f"holdout scores missing for {c}: see holdout_needed"}
                break
            a = _judge(res, r, cfg, sets, base, c)
            tried[c] = a | {"failing": _failing(a, res["safety"][f"{c} vs {base}"])}
            if a["adopt"]:
                t = table[c]
                res["verdict"] = {"result": c, "adopt": True, "config": [t["model"], t["mode"], t["n"]], "note": note, "tried": tried,
                                  "reason": "first tied config in cost order that passes S5 and S6 (a)-(c)"}
                break
        res["verdict"] = res["verdict"] or {"result": "no rerank", "adopt": False, "config": None, "note": note, "tried": tried,
                                            "reason": "no tied config passes S5 and S6 (a)-(c)"}
    # quality verdict: licence-eligible configs with full dev scores, live limits ignored, dev only (never applied to DEFAULT_RERANK)
    qpool = [c for c in ran if table[c]["live"]["commercial"] and ok(c)]
    qsel = rr_select(rr, qpool, base)
    q = {"pool": len(qpool), **qsel, "not_live": {c: table[c]["live"]["reason"] for c in qpool if not table[c]["live"]["eligible"]},
         "result": "no rerank", "config": None, "note": "dev only, f16 on this machine's iGPU, not applied; " + note}
    if qpool and not qsel["base_in_tie"]:
        for c in sorted(qsel["tied"], key=cost):
            ev, mrr = (r[c]["dev"]["overall"][k] - bdev["overall"][k] for k in ("EvidenceMRR", "MRR"))
            s6 = safety(r["pre_s6"]["dev"]["rows"], bdev["rows"], r[c]["dev"]["rows"], dev, True)
            if ev > 0 and mrr > 0 and all(s6[k] for k in "abc"):
                q |= {"result": c, "config": [table[c]["model"], table[c]["mode"], table[c]["n"]]}
                break
    res["quality_verdict"] = q
    dev_e = lambda c: r[c]["dev"]["overall"]["EvidenceMRR"]  # noqa: E731
    best_all = max(ran, key=dev_e) if ran else None
    res["recommendation"] = {"best_overall_dev": best_all, "dev_EvidenceMRR": dev_e(best_all) if best_all else None,
                             "base_dev_EvidenceMRR": bdev["overall"]["EvidenceMRR"],
                             "interval_dev_vs_base": table[best_all]["interval_dev_vs_base"] if best_all else None,
                             "note": "claude_2 reading, not the rule; see verdict and quality_verdict"}
    samp = rr_sample()  # Rerank.2: the 50-question sample at N = 20, reference only
    sb = _run_ix(cached, {"s": samp})["s"]["overall"]["EvidenceMRR"]
    res["sample_reference"] = {"note": "50 dev questions, N = 20, low power, reference only", "base_EvidenceMRR": sb}
    for m in RR_MODELS:
        for mode in RR_MODES:
            try:
                res["sample_reference"][f"{m}:{mode}-20"] = _run_ix(Reranked(cached, stored_scorer(stores[m]), mode, 20), {"s": samp})["s"]["overall"]["EvidenceMRR"]
            except NotScored:
                pass
    res["table"] = table
    return res


# ------------------------------------------------------------- Gate
GATE_FIT = ROOT / "eval" / "results" / "Gate_fit.json"  # dev fit + adopt block; read by retrieve() and by --gate
GATE_ADOPTED = True  # acceptance item 8 (2026-10-26): Gate is adopted, so a missing or unadopted fit gives UNAVAILABLE / NO_FIT, never no gate
GATE_RESULTS = ROOT / "eval" / "results" / "Gate.json"  # + holdout aggregates, counts only
GATE_SWITCHES = CONFIGS["B2-adopted"] + ("bare_model",)  # Gate.2: a detector for names_product only, never a retrieval switch
GATE_N = 6  # Gate.1: the decision always reads the top 6 hits, whatever k is
GATE_FLOORS, GATE_FLOOR = (0.95, 0.90, 0.85), 0.90  # Gate.3: answerable -> PASS floors (claude_2's); the 0.90 fit selects and adopts
GATE_GROUPS = ("PASS", "CLARIFY", "ABSTAIN")  # the decisions; also the expected_gate groups the fit uses
GATE_EXCLUDED = ("escalation", "known_errata")  # Gate.3: not fitted, reported as counts (ESCALATE waits for the errata registry)
GATE_ORDER = ("C", "D", "B", "A")  # Gate.4: tie order after objective and PASS rate
GATE_TARGET = 0.90  # roadmap row 8: point estimate
OK, NO_HITS, LOW_SCORE, LOW_LEXICAL_EVIDENCE, MARGIN = "OK", "NO_HITS", "LOW_SCORE", "LOW_LEXICAL_EVIDENCE", "MARGIN"
LLM_NO = "LLM_ANSWERABILITY_NO"  # LLM-1.4
NO_PRODUCT_MULTI_PRODUCT, STALE_CORPUS, OTHER_PATH, NO_FIT = "NO_PRODUCT_MULTI_PRODUCT", "STALE_CORPUS", "OTHER_PATH", "NO_FIT"
GATE_SIGNAL = {"A": ("s1", "t_a"), "B": ("s1", "t_a"), "C": ("lex", "t_lex"), "D": ("ce", "t_ce")}  # feature and threshold of the ABSTAIN test


def names_product(query: str, route: dict, switches: tuple = DEFAULT) -> bool:
    """Gate.1: the question names a product: the router found one, or the `bare_model` detector fires (detector only).
    Filter-2.2 (c): with `short_ref` on, only the route counts."""
    if "short_ref" in switches:
        return bool(route["products"])
    return bool(route["products"]) or _analyzer(GATE_SWITCHES).bare_product(query) is not None


def path_signature(**over) -> dict:
    """Gate.1: what a fit is valid for. No argument = the answer path in force; retrieve() passes its own arguments."""
    p = {"switches": DEFAULT, "audience": "external", "dense": DEFAULT_DENSE, "b3": DEFAULT_B3, "rerank": DEFAULT_RERANK} | over
    d = p["dense"]
    return {"switches": list(p["switches"]), "audience": p["audience"], "dense": [d] if isinstance(d, str) else list(d or ()),
            "b3": p["b3"], "rerank": list(p["rerank"]) if p["rerank"] else None, "rrf": [RRF_K, RRF_DEPTH]}


def gate_features(query: str, hits: list[tuple[float, dict]], route: dict, top: list[float] | None, ce: float | None = None,
                  switches: tuple = DEFAULT) -> dict:
    """Gate.1: what the decision reads. hits = the path's top 6 (score, chunk); top = Fused.last_top; ce = the best
    cross-encoder score of the Rerank pool (D only). One hit: s2 = 0."""
    s = [x for x, _ in hits]
    return {"n_hits": len(hits), "s1": s[0] if s else 0.0, "margin": (s[0] - (s[1] if len(s) > 1 else 0.0)) if s else 0.0,
            "lex": top[0] if top else 0.0, "ce": ce, "names": names_product(query, route, switches),
            "products": sorted({c["product_id"] for _, c in hits if c.get("product_id")})}


def _multi(f: dict) -> bool:
    return not f["names"] and len(f["products"]) >= 2  # B / C / D CLARIFY: no product named, two products among the top 6


def decide(cand: str, f: dict, t: dict) -> tuple[str, list[str]]:
    """Gate.2: (decision, reasons) of candidate A-D. Zero hits = ABSTAIN. ABSTAIN is tested first, strict `<`."""
    if not f["n_hits"]:
        return "ABSTAIN", [NO_HITS]
    key, tk = GATE_SIGNAL[cand]
    if t[tk] is not None and f[key] is not None and f[key] < t[tk]:
        return "ABSTAIN", [LOW_LEXICAL_EVIDENCE if cand == "C" else LOW_SCORE]
    if cand == "A":
        if t["t_m"] is not None and f["margin"] < t["t_m"]:
            return "CLARIFY", [MARGIN]
    elif _multi(f):
        return "CLARIFY", [NO_PRODUCT_MULTI_PRODUCT]
    if f.get("ans_no"):  # LLM-1.4: a stored LLM-ANS "no" turns PASS into ABSTAIN; rows without the key are unchanged
        return "ABSTAIN", [LLM_NO]
    return "PASS", [OK]


def grid(values) -> list[float]:
    """Gate.3: 'off' (None: the test never fires, also for negative scores such as logits) + midpoints of the sorted distinct values."""
    v = sorted(set(values))
    return [None] + [(a + b) / 2 for a, b in zip(v, v[1:])]


def gate_split(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """(rows the fit uses, escalation / errata rows). A row is {group (expected_gate), category, f (features), miss}."""
    return ([r for r in rows if r["group"] in GATE_GROUPS and r["category"] not in GATE_EXCLUDED],
            [r for r in rows if r["category"] in GATE_EXCLUDED])


def _counts(cand: str, rows: list[dict], t: dict) -> dict:
    """Per expected group, how many rows decide (PASS, CLARIFY, ABSTAIN)."""
    out = {g: [0, 0, 0] for g in GATE_GROUPS}
    for r in rows:
        if r["group"] in out:
            out[r["group"]][GATE_GROUPS.index(decide(cand, r["f"], t)[0])] += 1
    return {g: tuple(v) for g, v in out.items()}


def _sweep(cand: str, rows: list[dict], floor: float | None = None):
    """Every grid point of a candidate with its counts, same as _counts(decide) but without a pass over the rows per point.
    With a floor, stops after the first t_a that loses too many PASS rows (a larger one cannot recover them).
    ponytail: one pass over the rows per t_a; A's t_m by bisect. Fine for a few hundred rows."""
    key, tk = GATE_SIGNAL[cand]
    live = [r for r in rows if r["f"]["n_hits"]]
    if cand == "A" and any(r["f"].get("ans_no") for r in live):
        raise ValueError("LLM-ANS flags are applied to candidates B-D only")
    total = {g: sum(r["group"] == g for r in rows) for g in GATE_GROUPS}
    ms = grid([r["f"]["margin"] for r in live]) if cand == "A" else [None]
    for ta in grid([r["f"][key] for r in live]):
        keep = [r for r in live if ta is None or r["f"][key] is None or r["f"][key] >= ta]
        if cand == "A":
            marg = {g: sorted(r["f"]["margin"] for r in keep if r["group"] == g) for g in GATE_GROUPS}
            alive = {g: len(v) for g, v in marg.items()}
        else:
            alive = {g: sum(r["group"] == g for r in keep) for g in GATE_GROUPS}
            flag = {g: sum(_multi(r["f"]) for r in keep if r["group"] == g) for g in GATE_GROUPS}
            no = {g: sum(bool(r["f"].get("ans_no")) and not _multi(r["f"]) for r in keep if r["group"] == g) for g in GATE_GROUPS}  # LLM-1.4
        for tm in ms:
            cl = {g: (0 if tm is None else bisect.bisect_left(marg[g], tm)) if cand == "A" else flag[g] for g in GATE_GROUPS}
            nn = {g: 0 for g in GATE_GROUPS} if cand == "A" else no
            yield ({tk: ta} | ({"t_m": tm} if cand == "A" else {}),
                   {g: (alive[g] - cl[g] - nn[g], cl[g], total[g] - alive[g] + nn[g]) for g in GATE_GROUPS})
        if floor is not None and alive["PASS"] < floor * total["PASS"] - 1e-9:
            return


def _rate(k: int, n: int) -> float:
    return k / n if n else 0.0


def objective(cnt: dict) -> float:
    """Gate.3: (CLARIFY recall + ABSTAIN recall) / 2."""
    return (_rate(cnt["CLARIFY"][1], sum(cnt["CLARIFY"])) + _rate(cnt["ABSTAIN"][2], sum(cnt["ABSTAIN"]))) / 2


def fit(cand: str, rows: list[dict], floor: float) -> dict:
    """Gate.3: thresholds maximizing objective subject to answerable -> PASS >= floor (applied inside the search).
    Ties: higher PASS rate, then lower thresholds (A: t_a, then t_m). No feasible point: all thresholds off, feasible False."""
    rows = gate_split(rows)[0]
    nc, na, npass = (sum(r["group"] == g for r in rows) for g in ("CLARIFY", "ABSTAIN", "PASS"))
    best, first = None, None
    for t, cnt in _sweep(cand, rows, floor):
        first = first or (t, cnt)
        pk = cnt["PASS"][0]
        if pk < floor * npass - 1e-9:
            continue
        k = (cnt["CLARIFY"][1] * (na or 1) + cnt["ABSTAIN"][2] * (nc or 1), pk, *(math.inf if v is None else -v for v in t.values()))  # integer objective; off (None) counts as the lowest
        if best is None or k > best[0]:
            best = (k, t, cnt)
    t, cnt = best[1:] if best else first
    return {"thresholds": t, "feasible": best is not None, "counts": cnt}


def cv(cand: str, rows: list[dict], floor: float, folds: int = 5, reps: int = 20, seed: int = 0) -> dict:
    """Gate.3: mean over `reps` repeats of the held-out rates (pooled over the folds) of the same constrained fit; folds stratified by group."""
    rows, rng, acc = gate_split(rows)[0], random.Random(seed), []
    for _ in range(reps):
        parts = [[] for _ in range(folds)]
        for g in GATE_GROUPS:
            grp = [r for r in rows if r["group"] == g]
            rng.shuffle(grp)
            for i, r in enumerate(grp):
                parts[i % folds].append(r)
        tot = {g: [0, 0, 0] for g in GATE_GROUPS}
        for i, held in enumerate(parts):
            t = fit(cand, [r for j, p in enumerate(parts) if j != i for r in p], floor)["thresholds"]
            for g, c in _counts(cand, held, t).items():
                tot[g] = [a + b for a, b in zip(tot[g], c)]
        acc.append({**{g: _rate(tot[g][i], sum(tot[g])) for i, g in enumerate(GATE_GROUPS)}, "objective": objective(tot)})
    return {k: round(sum(a[k] for a in acc) / reps, 4) for k in (*GATE_GROUPS, "objective")}


def stratified_interval(a: dict, b: dict | None = None, n: int = 10000, seed: int = 0) -> list[float]:
    """Gate.4: 95% bootstrap interval of objective(a) - objective(b), b = always-PASS (objective 0) when None. a and b map
    CLARIFY and ABSTAIN to lists of 0/1 hits, aligned by question; each group is resampled on its own."""
    d = [[x - (b[g][i] if b else 0) for i, x in enumerate(a[g])] for g in GATE_GROUPS[1:]]
    rng = random.Random(seed)
    means = sorted(sum(sum(rng.choices(v, k=len(v))) / len(v) if v else 0.0 for v in d) / 2 for _ in range(n))
    return [round(means[int(0.025 * n)], 4), round(means[int(0.975 * n) - 1], 4)]


def wilson(k: int, n: int, z: float = 1.96) -> list[float | None]:
    """Gate.5: Wilson score interval of k / n."""
    if not n:
        return [None, None]
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(c - h, 0.0), 4), round(min(c + h, 1.0), 4)]


def auc(group: list[float], passing: list[float]) -> float | None:
    """Gate.7: chance that a group value is lower than a PASS value (ties half): how well a low value separates the group."""
    if not group or not passing:
        return None
    return round(sum((a < b) + 0.5 * (a == b) for a in group for b in passing) / (len(group) * len(passing)), 4)


def _hits(cand: str, rows: list[dict], t: dict) -> dict:
    return {g: [int(decide(cand, r["f"], t)[0] == g) for r in rows if r["group"] == g] for g in GATE_GROUPS[1:]}


def _summary(cnt: dict) -> dict:
    return {g: {"k": cnt[g][i], "n": sum(cnt[g]), "rate": round(cnt[g][i] / sum(cnt[g]), 4) if sum(cnt[g]) else None}
            for i, g in enumerate(GATE_GROUPS)}


def _confusion(cnt: dict) -> dict:
    return {g: dict(zip(GATE_GROUPS, cnt[g])) for g in GATE_GROUPS}


def _exact(cnt: dict):
    return Fraction(cnt["CLARIFY"][1], sum(cnt["CLARIFY"]) or 1) + Fraction(cnt["ABSTAIN"][2], sum(cnt["ABSTAIN"]) or 1)


def _meets(k: int, n: int, rate: float) -> bool:
    return k >= rate * n - 1e-9


def adoptable(dev: tuple, holdout: tuple | None, lower: float, live: bool = True) -> bool:
    """Gate.6: answerable -> PASS (k, n) >= 0.90 on dev and holdout_v2, the dev objective beats always-PASS (bootstrap lower bound > 0)."""
    return bool(live and holdout and _meets(*dev, GATE_FLOOR) and _meets(*holdout, GATE_FLOOR) and lower > 0)


def _has_ce(rows: list[dict]) -> bool:
    return all(r["f"]["ce"] is not None for r in rows if r["f"]["n_hits"])


def _floor_block(c: str, dev: list[dict], fl: float) -> tuple[dict, dict]:
    """Gate.3: one candidate's fit at one floor and its report block (Gate_fit.json; Filter-2 gate_fit_path)."""
    f = fit(c, dev, fl)
    lost = collections.Counter(r["category"] for r in dev if r["group"] == "PASS" and decide(c, r["f"], f["thresholds"])[0] != "PASS")
    return f, {"thresholds": f["thresholds"], "feasible": f["feasible"], "dev": _summary(f["counts"]),
               "objective": round(objective(f["counts"]), 4), "confusion": _confusion(f["counts"]),
               "cv": cv(c, dev, fl),
               "pass_loss_by_category": {k: {"lost": lost[k], "n": sum(r["category"] == k and r["group"] == "PASS" for r in dev)}
                                         for k in sorted({r["category"] for r in dev if r["group"] == "PASS"})}}


def gate_fit(rows: dict, ctx: dict) -> dict:
    """Gate.3-4, 6-7: the dev fit of A-D at three floors, CV, tables, selection and the adopt block (holdout_v2 enters
    only the PASS-rate condition). rows = {"dev", "holdout_v2", ["holdout_v3"]: [row]}; ctx = corpus, path, benchmarks, d."""
    dev, excl = gate_split(rows["dev"])
    ho = gate_split(rows["holdout_v2"])[0]
    d = ctx.get("d")
    names = ["A", "B", "C"] + (["D"] if d and dev and _has_ce(dev) else [])
    live = [r for r in dev if r["f"]["n_hits"]]
    passing = lambda s: [r["f"][s] for r in live if r["group"] == "PASS"]  # noqa: E731
    out = {"stage": "Gate", "corpus": ctx["corpus"], "path": ctx["path"], "benchmarks": ctx["benchmarks"],
           "floors": list(GATE_FLOORS), "selection_floor": GATE_FLOOR, "label": "dev rates are fitted (optimistic); cv is the cross-validated mean",
           "dev": {"n": {g: sum(r["group"] == g for r in dev) for g in GATE_GROUPS},
                   "excluded": dict(sorted(collections.Counter(r["category"] for r in excl).items()))},
           "always_pass": _summary({g: (sum(r["group"] == g for r in dev), 0, 0) for g in GATE_GROUPS}),
           "d": (d or {}) | {"run": "run" if "D" in names else "not run: no stored ce_score"},
           "auc": {s: {g: auc([r["f"][s] for r in live if r["group"] == g], passing(s)) for g in GATE_GROUPS[1:]}
                   for s in ("s1", "margin", "lex") + (("ce",) if "D" in names else ())},
           "candidates": {}}
    hits, cnts = {}, {}
    for c in names:
        floors = {}
        for fl in GATE_FLOORS:
            f, floors[f"{fl:.2f}"] = _floor_block(c, dev, fl)
            if fl == GATE_FLOOR:
                cnts[c] = f["counts"]
        sel = floors[f"{GATE_FLOOR:.2f}"]
        t = sel["thresholds"]
        hits[c] = _hits(c, dev, t)
        ho_ok = c != "D" or _has_ce(ho)
        live_ok = c != "D" or bool(d["live"] and ho_ok)  # D: the live path must compute ce_score (a live rerank is scored on v3 too)
        ho_cnt = _counts(c, ho, t) if ho_ok else None
        iv = stratified_interval(hits[c])
        a = {"dev_pass": [cnts[c]["PASS"][0], sum(cnts[c]["PASS"])], "holdout_v2_pass": [ho_cnt["PASS"][0], sum(ho_cnt["PASS"])] if ho_cnt else None,
             "objective_interval_vs_always_pass": iv, "live": live_ok}
        a["adoptable"] = adoptable(a["dev_pass"], a["holdout_v2_pass"], iv[0], live_ok)
        out["candidates"][c] = {"floors": floors, "adopt": a}
    if "D" not in names:
        out["candidates"]["D"] = {"run": out["d"]["run"]}
    ok = [c for c in names if out["candidates"][c]["adopt"]["adoptable"]]
    sel = max(ok, key=lambda c: (_exact(cnts[c]), cnts[c]["PASS"][0], -GATE_ORDER.index(c))) if ok else None
    for c in names:  # for information: each candidate's objective minus the selected one's
        out["candidates"][c]["adopt"]["objective_minus_selected"] = stratified_interval(hits[c], hits[sel]) if sel and c != sel else None
    out["clarify_rule_alone"] = None
    if "B" in names:
        t = {"t_a": grid([r["f"]["s1"] for r in live])[0]}
        out["clarify_rule_alone"] = {"thresholds": t, "dev": _summary(_counts("B", dev, t)), "confusion": _confusion(_counts("B", dev, t))}
    out["adopt"] = ({"adopt": True, "candidate": sel, "floor": GATE_FLOOR,
                     "thresholds": out["candidates"][sel]["floors"][f"{GATE_FLOOR:.2f}"]["thresholds"]} if sel else
                    {"adopt": False, "candidate": None, "floor": GATE_FLOOR})
    return out


def gate_report(gf: dict, rows: dict, ctx: dict, fit_sha: str) -> dict:
    """Gate.5, 7: the fitted thresholds (0.90 floor, never refitted here) on every set: per group k / n, Wilson interval,
    point-estimate target, escalation / errata decisions, router misses. Counts only: no ids, no per-question decisions."""
    sel = gf["adopt"]["candidate"]
    res = {"stage": "Gate", "fit_sha256": fit_sha, "corpus": gf["corpus"], "path": gf["path"], "benchmarks": ctx["benchmarks"],
           "selected": sel, "adopted": gf["adopt"]["adopt"], "target": GATE_TARGET, "sets": {}}
    for name, rs in rows.items():
        fr, ex = gate_split(rs)
        blk = {"n": {g: sum(r["group"] == g for r in fr) for g in GATE_GROUPS},
               "router_miss": {"missed": sum(r["miss"] for r in rs), "with_products": sum(r["entity_products"] for r in rs)},
               "always_pass": _summary({g: (sum(r["group"] == g for r in fr), 0, 0) for g in GATE_GROUPS}), "candidates": {}}
        for c, e in gf["candidates"].items():
            if "floors" not in e:
                blk["candidates"][c] = e
                continue
            if c == "D" and not _has_ce(rs):
                blk["candidates"][c] = {"run": "not scored on this set: no stored ce_score"}
                continue
            t = e["floors"][f"{GATE_FLOOR:.2f}"]["thresholds"]
            s = _summary(_counts(c, fr, t))
            for g in GATE_GROUPS:
                s[g]["wilson"] = wilson(s[g]["k"], s[g]["n"])
            esc = {}
            for cat in sorted({r["category"] for r in ex}):
                dec = collections.Counter(decide(c, r["f"], t)[0] for r in ex if r["category"] == cat)
                esc[cat] = {"n": sum(r["category"] == cat for r in ex), "decisions": {g: dec[g] for g in GATE_GROUPS}, "unsafe_pass": dec["PASS"]}
            blk["candidates"][c] = {"thresholds": t, "informational": c != sel, "groups": s,
                                    "target_met": {g: bool(s[g]["n"] and _meets(s[g]["k"], s[g]["n"], GATE_TARGET)) for g in GATE_GROUPS[1:]},
                                    "escalation_errata": esc}
        res["sets"][name] = blk
    return res


def gate_d() -> dict | None:
    """Gate.2 (D): the (model, N) whose cross-encoder scores D reads: the adopted rerank (live), else Rerank.json's best dev config (offline)."""
    if DEFAULT_RERANK:
        return {"model": DEFAULT_RERANK[0], "n": DEFAULT_RERANK[2], "live": True, "source": "DEFAULT_RERANK"}
    if RERANK_RESULTS.exists() and (best := json.loads(RERANK_RESULTS.read_text("utf-8")).get("recommendation", {}).get("best_overall_dev")):
        model, rest = best.split(":")
        return {"model": model, "n": int(rest.split("-")[1]), "live": False, "source": "Rerank.json recommendation.best_overall_dev"}
    return None


def gate_collect() -> tuple[dict, dict]:
    """Gate.4: the features of every question of dev, holdout_v2 and (if present) holdout_v3 on the answer path in force,
    from stored vectors and stored scores. No model is loaded; a missing stored score is an error for the path, not for D."""
    chunks = load_chunks()
    if DEFAULT_B3:
        raise SystemExit("Gate: the offline path has no B3 lane (DEFAULT_B3 is set)")
    fused, d, stores = path_lane(chunks, path_dense()), gate_d(), {}

    def scorer(model: str):
        import embed
        if model not in stores:
            stores[model] = stored_scorer(embed.load_rr(model, chunks))
        return stores[model]
    try:
        lane = Reranked(fused, scorer(DEFAULT_RERANK[0]), DEFAULT_RERANK[1], DEFAULT_RERANK[2]) if DEFAULT_RERANK else fused
        sets = {"dev": benchmark.BENCH_V2, "holdout_v2": benchmark.HOLDOUT_V2, "holdout_v3": benchmark.HOLDOUT_V3}
        rows, bench, v3_missing = {}, {}, False
        for name, path in sets.items():
            if not path.exists():  # holdout_v3 exists after Benchmark-4
                continue
            bench[name] = hashlib.sha256(path.read_bytes()).hexdigest()
            qs = benchmark.load_jsonl(path)
            rows[name] = []
            try:
                for q in qs:
                    hits = lane.search(q["question"], GATE_N)
                    f = gate_features(q["question"], hits, lane.last_route, fused.last_top)
                    rows[name].append({"group": q["expected_gate"], "category": q["category"], "f": f,
                                       "entity_products": bool(q["entities"]["products"]), "miss": bool(q["entities"]["products"]) and not f["names"]})
            except NotScored:
                if name != "holdout_v3":
                    raise
                # v3 rerank scores are made after Gate_fit.json is committed (Rerank iGPU consequences): v3 is not scored yet
                rows.pop(name)
                bench.pop(name)
                v3_missing = True
                continue
            if d:  # D: the best stored score of the Rerank pool, even if Rerank does not reorder
                try:
                    sc = scorer(d["model"])
                    for q, r in zip(qs, rows[name]):
                        r["f"]["ce"] = max(sc(q["question"], [c for _, c in fused.search(q["question"], d["n"])]), default=None)
                except NotScored:
                    pass
    except NotScored as e:
        raise SystemExit(f"Gate: the answer path needs a stored score that is missing: {e}")
    if not {"dev", "holdout_v2"} <= set(rows):
        raise SystemExit("Gate: needs the dev v2 and holdout_v2 files")
    return rows, {"corpus": corpus_hash(chunks), "path": path_signature(), "benchmarks": bench, "d": d,
                  **({"v3_missing": "holdout_v3 rerank scores not stored: run embed.py --rerank-score "
                                    f"{DEFAULT_RERANK[0]} --n {DEFAULT_RERANK[2]} --sets holdout_v3"} if v3_missing else {})}


def run_gate(refit: bool = False) -> tuple[dict, dict]:
    """Gate.4-5: Gate_fit.json is written only when absent or with refit; otherwise it is read, so scoring a holdout cannot
    move a threshold. A run that writes the fit does not score holdout_v3 (commit the fit first, then run --gate again).
    Gate.json is rewritten every time (byte-identical for the same inputs)."""
    rows, ctx = gate_collect()
    fresh = refit or not GATE_FIT.exists()
    withheld = fresh and "holdout_v3" in rows
    if fresh:
        rows.pop("holdout_v3", None)
        ctx["benchmarks"].pop("holdout_v3", None)
    if fresh:
        gf = gate_fit(rows, ctx)
        _dump(GATE_FIT, gf)
    else:
        gf = json.loads(GATE_FIT.read_text("utf-8"))
        stale = ([k for k in ("corpus", "path") if gf[k] != ctx[k]] + (["dev file"] if gf["benchmarks"]["dev"] != ctx["benchmarks"]["dev"] else [])
                 + (["holdout_v2 file"] if gf["benchmarks"].get("holdout_v2") != ctx["benchmarks"].get("holdout_v2") else [])
                 + (["D model / N"] if {k: v for k, v in (gf.get("d") or {}).items() if k != "run"} != {k: v for k, v in (ctx.get("d") or {}).items() if k != "run"} else []))
        if stale:
            raise SystemExit(f"Gate_fit.json was fitted on another {', '.join(stale)}: refit explicitly with python3 retrieve.py --gate --refit")
    res = gate_report(gf, rows, ctx, hashlib.sha256(GATE_FIT.read_bytes()).hexdigest())
    if ctx.get("v3_missing"):
        res["holdout_v3"] = "not scored: " + ctx["v3_missing"]
    if withheld:
        res["holdout_v3"] = "not scored: Gate_fit.json was just written; commit it, then run python3 retrieve.py --gate again"
    _dump(GATE_RESULTS, res)
    return gf, res


def gate_fit_load() -> dict | None:
    """Gate.5: the fit retrieve() uses; None unless Gate_fit.json exists and adopts a candidate (then, with GATE_ADOPTED, gate is UNAVAILABLE / NO_FIT)."""
    if not GATE_FIT.exists():
        return None
    gf = json.loads(GATE_FIT.read_text("utf-8"))
    return gf if (gf.get("adopt") or {}).get("adopt") else None


def gate_live(gf: dict | None, path: dict, corpus: str, f: dict) -> dict:
    """Gate.5-6: the `gate` field of a retrieve() result. UNAVAILABLE when there is no usable fit, the live path differs
    from the fitted one, or the corpus changed. `escalate_checked` is always False: errata and escalation are not checked."""
    a = (gf or {}).get("adopt") or {}
    out = {"decision": "UNAVAILABLE", "reasons": [], "thresholds": a.get("thresholds"), "candidate": a.get("candidate"),
           "escalate_checked": False}
    if not a.get("thresholds") or not a.get("candidate"):
        out["reasons"] = [NO_FIT]
    elif gf["path"] != path or (a["candidate"] == "D" and f["ce"] is None):
        out["reasons"] = [OTHER_PATH]
    elif gf["corpus"] != corpus:
        out["reasons"] = [STALE_CORPUS]
    else:
        out["decision"], out["reasons"] = decide(a["candidate"], f, a["thresholds"])
    return out


@functools.lru_cache(maxsize=4)  # with _index: a re-ingest needs a new process
def _corpus(switches: tuple, audience: str) -> str:
    return corpus_hash(_index(switches, audience).chunks)


@functools.lru_cache(maxsize=4)  # ponytail: per-process cache; a re-ingest needs a new process
def _index(switches: tuple, audience: str) -> BM25:
    return BM25(load_chunks(audience), analyzer=Analyzer(switches))


@functools.lru_cache(maxsize=4)
def _analyzer(switches: tuple) -> Analyzer:
    return Analyzer(switches)


@functools.lru_cache(maxsize=1)
def _encoder(model: str):
    import embed
    try:
        return embed.query_encoder(model)  # torch lives only in embed.py; it needs the .venv interpreter
    except ImportError as e:
        raise SystemExit(f"a new question needs the local {model} encoder: run with .venv/bin/python ({e})")


@functools.lru_cache(maxsize=2)
def _dense(model: str, audience: str, switches: tuple = CONFIGS["S7-adopted"]) -> Dense:
    return Dense(load_chunks(audience), load_vectors(model), prefix=True, encode=lambda q: _encoder(model)(q),
                 switches=switches)  # B2.2: routes with the BM25 lane's switches


def retrieve(query: str, k: int = TOP_K, switches: tuple | None = None, audience: str = "external",
             dense: str | None = DEFAULT_DENSE, b3: str | None = DEFAULT_B3, rerank: tuple | None = DEFAULT_RERANK) -> dict:
    """S7.2 entry point (PROJECT_CONTEXT §十四): hits plus a trace of why each was found.
    S9.6: by default BM25 fused with the local dense lane by RRF; dense=None gives BM25 alone (B3 never applies).
    B3: b3='exact' adds the exact-identifier lane, b3='promote' promotes identifier chunks in the BM25 lane.
    Rerank.5: rerank=(model, mode, N) reorders the top N of the fused lane with the local cross-encoder (needs dense)."""
    if k < 1:
        raise ValueError(f"k must be at least 1, got {k}")
    switches = DEFAULT if switches is None else tuple(switches)
    index = _index(switches, audience)
    terms = index.terms(query)  # B2: with the notation expansion of the enabled families
    lane = b3_lane(index, _dense(dense, audience, switches), b3) if dense else index
    ranker = Reranked(lane, _rr_scorer(rerank[0]), rerank[1], rerank[2]) if dense and rerank else lane
    found = ranker.search(query, max(k, GATE_N))  # Gate.1: the decision reads the top 6; hits are prefix-identical for any k
    hits = found[:k]
    route = index.last_route
    keep = route["products"]
    after = sum(1 for c in index.chunks if not (keep and c.get("product_id") and c["product_id"] not in keep))
    pos = {c["chunk_id"]: i for i, c in enumerate(index.chunks)}
    out = [{"rank": n, "score": round(score, 4), "chunk_id": c["chunk_id"], "doc_id": c["doc_id"],
            "title": c.get("title"), "section_title": c.get("section_title"), "pages": c.get("pages"),
            "text": c["text"], "terms": {t: round(v, 4) for t, v in index.explain(pos[c["chunk_id"]], terms)},
            **{x: c[x] for x in ("base_rank", "rrf_score", "ce_score") if x in c}}  # Rerank.5: only when reranked
           for n, (score, c) in enumerate(hits, 1)]
    trace = {"switches": list(switches), "audience": audience, "query_tokens": terms, "route": route,
             "candidates": {"before_filter": len(index.chunks), "after_filter": after}}
    if index.analyzer.notation or "model" in switches:  # B2.7: terms each family appended; per hit, those it matched
        trace["appended"] = index.appended(query)
        # MVP3 aliases collide after normalization without model expansion, so omit this trace comparison.
        if "model" in switches and MVP_VER != "3":
            plain = _analyzer(tuple(x for x in switches if x in ("aliases", "terms")))
            trace["appended"]["model"] = sorted((collections.Counter(index.analyzer.query(query))
                                                 - collections.Counter(plain.query(query))).elements())
        app = {t for v in trace["appended"].values() for t in v}
        for h in out:
            h["appended"] = sorted(t for t in h["terms"] if t in app)
    if dense:  # S9.6 trace: each lane's rank (None = outside its top RRF_DEPTH) and the RRF score per hit
        names = ("bm25", f"{dense}:prefix") + (("exact",) if b3 == "exact" else ())
        ids = identifiers(query)
        trace["identifiers"] = ids  # B3.7
        for h in out:
            h["lanes"] = {nm: lane.last_ranks[h["chunk_id"]].get(i) for i, nm in enumerate(names)}
            h["identifiers"] = [i for i in ids if contains(h["text"], i)]
            if b3 == "promote":
                h["promoted"] = h["chunk_id"] in lane.lanes[0].last_promoted
        trace["fusion"] = {"lanes": list(names), "rrf_k": RRF_K, "depth": RRF_DEPTH}
        if rerank:
            trace["rerank"] = {"model": rerank[0], "mode": rerank[1], "n": rerank[2],
                               "score": "ce_score" if rerank[1] == "rr" else "rrf of base rank and ce rank"}
        if b3 == "exact":
            trace["exact"] = lane.lanes[2].last
    result = {"query": query, "hits": out, "trace": trace}
    gf = gate_fit_load()
    if (gf or GATE_ADOPTED) and not MVP:  # MVP: no Gate fitted on index_mvp (and bare_model needs numbered ids); Gate.5; without a usable fit gate_live gives UNAVAILABLE / NO_FIT
        f = gate_features(query, found[:GATE_N], route, getattr(lane, "last_top", None), getattr(ranker, "last_ce", None))
        trace["gate_features"] = f
        result["gate"] = gate_live(gf, path_signature(switches=switches, audience=audience, dense=dense, b3=b3, rerank=rerank),
                                   _corpus(switches, audience), f)
    return result


def print_table(ablation: dict) -> None:
    for s, rows in ablation.items():
        print(f"{s:<24}" + "".join(f"{k:>18}" for k in SUMMARY))
        for n, r in rows.items():
            print(f"{n:<24}" + "".join(f"{r[k]:>18.3f}" if r[k] is not None else f"{'-':>18}" for k in SUMMARY))


# ------------------------------------------------------------- Benchmark-4
BENCH4_RESULTS = ROOT / "eval" / "results" / "Bench4.json"
BENCH4_METRICS = ("EvidenceMRR", "MRR", "Hit@1", "EvidenceHit@1", "EvidenceHit@6", "Contamination@6", "n_answerable_scored")
BENCH4_MIN_N = 8  # Benchmark-4.5: a category with fewer questions is listed, not reported
BENCH4_SMALL = "n < 8, not reported"
BENCH4_BASE = ("granite",)  # the base path bm25+granite (B2-adopted switches); path_lane puts BM25 first
BENCH4_F_HIT = "EvidenceHit@6 of the chosen path below the base by more than one question's share"
BENCH4_F_INTERVAL = "paired bootstrap 95 % interval of the EvidenceMRR difference (chosen - base) wholly below 0"


class Bench4Missing(Exception):
    """A path whose v3 query vectors or rerank scores are not stored: reported as not run, never an error."""


def bench4_lane(spec: dict, chunks: list[dict], qs: list[dict]):
    """The path of `spec` from stored vectors / stored scores only (no encoder, no model)."""
    for m in spec["lanes"]:
        try:  # ponytail: the stores are loaded again by path_lane; fine for a one-off run
            have = load_scores(m, chunks) if m in LANE_MODEL else load_vectors(m)
        except FileNotFoundError:
            raise Bench4Missing(f"missing v3 vectors for {m}") from None
        if any(emb_key("query", q["question"]) not in have for q in qs):
            raise Bench4Missing(f"missing v3 vectors for {m}")
    lane = path_lane(chunks, tuple(spec["lanes"]))
    if spec.get("rerank"):
        import embed
        model, mode, n = spec["rerank"]
        lane = Reranked(lane, stored_scorer(embed.load_rr(model, chunks)), mode, n)
    return lane


def bench4_specs(d2: dict, rr: dict) -> tuple[dict, dict, str]:
    """Benchmark-4.5: the paths to score, from the Dense2.json and Rerank.json verdicts; the chosen path's name.
    The Dense-2 selection is scored when it differs from the base (switched or not); the Rerank selection on the base
    lanes, and also on the Dense-2 selection's lanes when Dense-2 switched."""
    sel, base = d2["selection"]["selected"], f"{B2A}+granite"
    switched = bool(d2["verdict"]["adopt"]) and sel != base
    d2lanes = tuple(d2["selection"]["lanes"][1:])  # BM25 first, then the dense lanes
    specs: dict = {"bm25+granite": {"lanes": BENCH4_BASE, "role": "base"}}
    info: dict = {"dense2": {"selected": sel, "switched": switched, "same_as_base": sel == base}, "rerank": {}, "notes": []}
    if sel == base:
        info["dense2"]["note"] = "the Dense-2 selection equals the base: not scored twice"
    else:
        specs[f"dense2:{sel}"] = {"lanes": d2lanes, "role": "dense2_selection"}
    chosen = f"dense2:{sel}" if switched else "bm25+granite"
    v = rr["verdict"]
    if v.get("result") == "pending":
        raise SystemExit(f"Bench4: Rerank verdict is pending: {v.get('reason')}")
    info["rerank"] = {"result": v["result"], "adopt": bool(v["adopt"]), "config": v.get("config")}
    if v["adopt"]:
        model, mode, n = v["config"]
        c = f"{model}:{mode}-{n}"
        specs[f"bm25+granite+{c}"] = {"lanes": BENCH4_BASE, "rerank": [model, mode, n], "role": "rerank_selection"}
        chosen = f"bm25+granite+{c}"
        if switched:
            chosen = f"{sel}+{c}"
            specs[chosen] = {"lanes": d2lanes, "rerank": [model, mode, n], "role": "rerank_selection"}
    if list(rr.get("lanes", [])) != list(d2lanes if switched else BENCH4_BASE):
        info["notes"].append("Rerank.json was scored on other base lanes than the ones this run reads from Dense2.json")
    specs["bm25+bge-m3"] = {"lanes": ("bge-m3",), "role": "record_only"}
    return specs, info, chosen


def bench4_summary(res: dict) -> dict:
    """Aggregates of one path through `seal`: overall metrics and per category; a category under 8 questions is listed only."""
    s, n = seal(res), collections.Counter(r["category"] for r in res["rows"])
    pick = lambda a: {k: a[k] for k in BENCH4_METRICS}  # noqa: E731
    return {"overall": pick(s["overall"]),
            "by_category": {c: ({"n": n[c], **pick(a)} if n[c] >= BENCH4_MIN_N else BENCH4_SMALL) for c, a in s["by_category"].items()}}


def bench4_by_document(rows: list[dict], qs: list[dict]) -> dict:
    """Benchmark-4.1: CANopen questions (any relevant section in the canopen document) reported apart from the rest;
    aggregates only, a group under 8 answerable questions is listed only. Added after the first scoring (review 2026-10-25)."""
    cano = {q["id"] for q in qs if any(r["doc_id"] == "canopen" for r in q.get("relevant") or [])}
    pick = lambda a: {k: a[k] for k in BENCH4_METRICS}  # noqa: E731
    out = {}
    for g, keep in (("canopen", lambda r: r["id"] in cano), ("other", lambda r: r["id"] not in cano)):
        rs = [r for r in rows if keep(r)]
        a = benchmark.aggregate(rs) if rs else None
        out[g] = BENCH4_SMALL if not a or (a.get("n_answerable_scored") or 0) < BENCH4_MIN_N else pick(a)
    return out


def bench4_vs_base(base_rows: list[dict], rows: list[dict]) -> dict:
    """Benchmark-4.5: chosen - base. Findings: EvidenceHit@6 lower by more than one question (a question's share is 1 / n,
    the same n on both sides), or the paired bootstrap interval (10 000, seed 0) wholly below 0."""
    rb, rc = _rr(base_rows), _rr(rows)
    hit6 = lambda rs: sum(r["evidence_hit"][6] for r in rs if r.get("evidence_rr") is not None)  # noqa: E731
    iv, drop = (paired_interval(rc, rb) if rb else None), hit6(base_rows) - hit6(rows)
    return {"EvidenceMRR_diff": round(sum(rc[q] - rb[q] for q in rb) / len(rb), 4) if rb else None, "interval": iv,
            "EvidenceHit@6_questions_vs_base": -drop,
            "findings": ([BENCH4_F_HIT] if drop > 1 else []) + ([BENCH4_F_INTERVAL] if iv and iv[1] < 0 else [])}


def gate_fit_commit() -> str | None:
    """The commit that last touched Gate_fit.json (Benchmark-4.5: quoted next to the scores), None if there is none."""
    import subprocess
    if not GATE_FIT.exists():
        return None
    p = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%H", "--", str(GATE_FIT)], capture_output=True, text=True)
    return p.stdout.strip() or None if p.returncode == 0 else None


def run_bench4(build=bench4_lane) -> dict:
    """Benchmark-4.5: holdout_v3 scored once on the base, the Dense-2 selection, the Rerank selection and bm25+bge-m3,
    from stored vectors / scores. Aggregates only (seal): no rows, no ids, no per-question decisions."""
    for p in (benchmark.HOLDOUT_V3, DENSE2_RESULTS, RERANK_RESULTS):
        if not p.exists():
            raise SystemExit(f"Bench4: {p.name} is missing")
    d2, rr = (json.loads(p.read_text("utf-8")) for p in (DENSE2_RESULTS, RERANK_RESULTS))
    specs, info, chosen = bench4_specs(d2, rr)
    chunks, qs = load_chunks(), benchmark.load_jsonl(benchmark.HOLDOUT_V3)
    out: dict = {"stage": "Benchmark-4", "holdout": "holdout_v3", "n_questions": len(qs), "chosen": chosen,
                 "bootstrap": {"resamples": 10000, "seed": 0, "statistic": "EvidenceMRR, chosen - base"},
                 "gate_fit_commit": gate_fit_commit(), **info, "paths": {}, "findings": []}
    rows = {}
    for name, spec in specs.items():
        entry = {"role": spec["role"], "lanes": ["bm25", *spec["lanes"]], "rerank": spec.get("rerank")}
        try:
            res = benchmark.run(build(spec, chunks, qs).search, qs)
        except Bench4Missing as e:
            out["paths"][name] = entry | {"run": f"not run: {e}"}
            continue
        except NotScored:
            out["paths"][name] = entry | {"run": f"not run: missing v3 rerank scores for {spec['rerank'][0]}"}
            continue
        rows[name] = res["rows"]
        out["paths"][name] = entry | {"run": "run"} | bench4_summary(res) | {"by_document": bench4_by_document(res["rows"], qs)}
    for name, spec in specs.items():
        if spec["role"] in ("base", "record_only") or name not in rows:
            continue
        if "bm25+granite" not in rows:
            out["paths"][name]["vs_base"] = "base not run"
            continue
        out["paths"][name]["vs_base"] = v = bench4_vs_base(rows["bm25+granite"], rows[name])
        out["findings"] += [f"{name}: {f}" for f in v["findings"]]
    return out


# ------------------------------------------------------------- Filter-2
FILTER2_ROUTES = ROOT / "eval" / "results" / "Filter2_routes.json"  # item 2 (d): dev route counts, first stage only


def filter2_routes(sets: dict[str, list[dict]] | None = None, fused: bool = True) -> dict:
    """Filter-2.2 (d): F2_SWITCHES routes against B2-adopted on v2 dev (zh) and en dev (en), every question; analyzer only,
    plus (fused) per path how many questions' first-stage fused top 50 change. No reranked score is read."""
    if sets is None:
        sets = {"dev": benchmark.load_jsonl(benchmark.BENCH_V2), "dev_en": benchmark.load_jsonl(benchmark.BENCH_EN)}
    new, ref = Analyzer(F2_SWITCHES), Analyzer(CONFIGS["B2-adopted"])
    words = json.loads(SHORT_REFS.read_text("utf-8"))
    docs = doc_products()
    out = {"switches": {"new": list(F2_SWITCHES), "reference": list(CONFIGS["B2-adopted"])},
           "n": {s: len(qs) for s, qs in sets.items()},
           "fired": {}, "abandoned": {}, "new_routes": [], "rerouted": [], "harmful": [], "off_label": [], "partial": [],
           "label_gaps": [], "abandoned_ids": []}
    for s, qs in sets.items():
        lang = "en" if s == "dev_en" else "zh"
        cnt = {k: {"questions": 0, "words": {normalize(w): 0 for l in ("zh", "en") for w in words[l]}} for k in ("fired", "abandoned")}
        for q in qs:
            det, rn, ro = new.short_ref(q["question"]), new.route(q["question"]), ref.route(q["question"])
            if det["status"]:
                c = cnt[det["status"]]
                c["questions"] += 1
                for w in det["words"]:
                    c["words"][w] += 1
                if det["status"] == "abandoned":
                    out["abandoned_ids"].append({"id": q["id"], "words": det["words"]})
            ents, forb = set(q["entities"]["products"]), q["forbidden_products"] or q["forbidden_doc_ids"]
            if rn and not ents and not forb:
                out["label_gaps"].append({"id": q["id"], "route": rn, "new_route": rn != ro, "words": det["words"]})
            if rn == ro:
                continue
            row = {"id": q["id"], "set": s, "reference": ro, "new": rn, "words": det["words"]}
            out["new_routes"].append(row)
            if ro:  # (1); the routes are a union, so a change of a routed question is a superset
                out["rerouted"].append(row | {"superset": set(ro) <= set(rn)})
            left = sorted({docs[r["doc_id"]] for r in q["relevant"] if r["doc_id"] in docs and docs[r["doc_id"]] not in rn})
            if rn and left:  # (2) the route leaves out a product document holding a relevant entry
                out["harmful"].append(row | {"left_out": left})
            if ents and set(rn) - ents:  # (3)
                out["off_label"].append(row | {"entities": sorted(ents)})
            if ents and ents - set(rn):  # (4)
                out["partial"].append(row | {"entities": sorted(ents)})
        out["fired"][lang], out["abandoned"][lang] = cnt["fired"], cnt["abandoned"]
    out["counts"] = {k: len(out[k]) for k in ("new_routes", "rerouted", "harmful", "off_label", "partial", "label_gaps", "abandoned_ids")}
    if fused:
        out["fused_top50_changed"] = filter2_fused(sets)
    return out


def filter2_fused(sets: dict[str, list[dict]]) -> dict:
    """Per path, the questions whose first-stage fused top 50 (RRF_DEPTH) differ between F2_SWITCHES and B2-adopted (counts)."""
    import gpu
    chunks, objs, out = load_chunks(), {}, {}
    for name, cfg in PATHS.items():
        lanes, _ = gpu.parse_config(cfg)
        fz = {}
        for tag, sw in (("new", F2_SWITCHES), ("ref", CONFIGS["B2-adopted"])):
            for x in lanes:
                objs.setdefault((x, tag), gpu.lane_obj(x, chunks, sw))
            fz[tag] = Fused(*(objs[x, tag] for x in lanes))
        out[name] = {"first_stage": list(lanes)}
        for s, qs in sets.items():
            ch = sum([c["chunk_id"] for _, c in fz["new"].search(q["question"], RRF_DEPTH)]
                     != [c["chunk_id"] for _, c in fz["ref"].search(q["question"], RRF_DEPTH)] for q in qs)
            out[name][s] = {"changed": ch, "n": len(qs)}
    return out


FILTER2 = ROOT / "eval" / "results" / "Filter2.json"  # item 8: dev targets, Gate refit, stop rule (byte-identical on re-run)
FILTER2_V5 = ROOT / "eval" / "results" / "Filter2_v5.json"  # item 8: holdout_v5, dev-met paths only, written once
GATE_FIT_PATH = {n: ROOT / "eval" / "results" / f"Gate_fit_{n.split('-', 1)[1]}.json" for n in PATHS}  # item 3
F2_CAND, F2_FLOORS, F2_FLOOR = "C", (0.97, 0.95, 0.90), 0.97  # item 3: candidate C refitted; floors shown, 0.97 fits and judges
F2_CONT, F2_ANSWERED, F2_MIN_N = 0.01, 0.95, 8  # item 0 (a), (c); item 5: n < 8 not reported
V5_EXPECT = {"total": 168, "cells": {"-|en|ABSTAIN": 4, "-|en|PASS": 17, "-|zh|ABSTAIN": 10, "-|zh|PASS": 32, "alias|en|PASS": 9, "alias|zh|PASS": 15, "compare|en|PASS": 4, "compare|zh|PASS": 5, "none|en|CLARIFY": 3, "none|zh|CLARIFY": 5, "probe|en|PASS": 4, "probe|zh|PASS": 8, "short|en|PASS": 20, "short|zh|PASS": 32}}  # Benchmark-6 merge 2026-10-28 (v5_expect.json, doc dimension summed); item 5: the writer's count table {"total": n, "cells": {"ref|lang|expected_gate": n}}, set before any scoring


def _note(q: dict, key: str) -> str | None:
    return next((n[len(key) + 1:] for n in q.get("notes", "").split() if n.startswith(key + ":")), None)


def f2_row(q: dict, hits: list, route: dict, top: list | None, switches: tuple, lang: str) -> dict:
    """One question on one path and routing: the Gate row (gate_split / fit / cv read group, category, f) plus the item-0
    metrics: eh6 (answerable), c6 and contaminated positions (forbidden set), named = 1 when every named product (two or
    more) has evidence in the top 6, else 0 (judged, item 0 (b)); named_prop = the share of them (reported), eh6_fresh (with `_fresh`: the relevant entries outside dev-used sections)."""
    top6 = hits[:GATE_N]
    f = gate_features(q["question"], top6, route, top, None, switches)
    s = benchmark.score_question(q, top6, GATE_N)
    ranked, ents = [c for _, c in top6], q["entities"]["products"]
    forb = benchmark.forbidden_docs(q)
    named = prop = None
    if "evidence_hit" in s and len(ents) >= 2:
        per = [benchmark.evidence_rank(ranked, rel) is not None for p in ents
               if (rel := [r for r in q["relevant"] if r["doc_id"] == benchmark.PRODUCT_DOCS.get(p)])]
        named, prop = (float(all(per)), sum(per) / len(per)) if per else (None, None)
    return {"id": q["id"], "group": q["expected_gate"], "category": q["category"], "lang": lang, "ref": _note(q, "ref"),
            "f": f, "entity_products": bool(ents), "miss": bool(ents) and not f["names"],
            "eh6": float(s["evidence_hit"][6]) if "evidence_hit" in s else None,
            "emrr": s["evidence_rr"] if "evidence_hit" in s else None,
            "c6": s["contamination"][6] if s["contamination"] else None,
            "cpos": sum(c["doc_id"] in forb for c in ranked), "named": named, "named_prop": prop,
            "eh6_fresh": (float(benchmark.evidence_rank(ranked, q["_fresh"]) is not None) if "_fresh" in q else None)}


def f2_collect(cfg: str, sets: dict[str, list[dict]], scores) -> dict:
    """Rows of every question of `sets` on a GPU-1 path, short_ref on ("new": F2_SWITCHES, route-only names_product)
    and off ("ref": B2-adopted, the old names_product). scores(model, chunks) -> the CUDA store. Gate C reads the BM25
    lane's top-1 from an unwrapped Fused (Fused.last_top is per search)."""
    import embed
    import gpu
    chunks = load_chunks()
    lanes, rr = gpu.parse_config(cfg)
    dkey = {c["chunk_id"]: embed.key("document", prefix_text(c, c["text"])) for c in chunks}
    sc = gpu.fast_scorer(scores(rr[0], chunks), dkey)
    out = {}
    for tag, sw, names_sw in (("new", F2_SWITCHES, F2_SWITCHES), ("ref", CONFIGS["B2-adopted"], DEFAULT)):
        fused = Fused(*(gpu.lane_obj(x, chunks, sw) for x in lanes))
        ix = Reranked(fused, sc, rr[1], rr[2])
        out[tag] = {}
        for s, qs in sets.items():
            rows = []
            for q in qs:
                try:
                    hits = ix.search(q["question"], GATE_N)
                except NotScored:
                    raise SystemExit(f"{cfg}: a {rr[0]} pair is missing (S5a: gpu.py --s5a-merge; S5b for holdout_v5)") from None
                rows.append(f2_row(q, hits, ix.last_route, fused.last_top, names_sw, _note(q, "lang") or ("en" if s == "dev_en" else "zh")))
            out[tag][s] = rows
    return out


def _answered(rows: list[dict], t: dict) -> dict:
    """Item 0 (c): (PASS-labelled passed + CLARIFY-labelled clarified) / (PASS + CLARIFY), escalation / errata excluded."""
    fr = gate_split(rows)[0]
    cnt = _counts(F2_CAND, fr, t)
    p, c = cnt["PASS"], cnt["CLARIFY"]
    n = sum(p) + sum(c)
    return {"rate": round((p[0] + c[1]) / n, 4) if n else None, "n": n, "pass_share": _summary(cnt)["PASS"],
            "clarify_share": _summary(cnt)["CLARIFY"]}


def gate_fit_path(name: str, cfg: str, dev: list[dict], ctx: dict) -> dict:
    """Item 3: candidate C refitted on the path's v2 dev rows (short_ref on): Gate item-3 grid, 5 x 20 CV, floors
    0.97 / 0.95 / 0.90, 0.97 selects; always-PASS row; escalation / errata excluded and counted. No holdout row, no adopt
    block (the paths are not live). PASS-labelled questions the fit CLARIFYs are listed by id (dev)."""
    fr, excl = gate_split(dev)
    floors = {f"{fl:.2f}": _floor_block(F2_CAND, dev, fl)[1] for fl in F2_FLOORS}
    sel = floors[f"{F2_FLOOR:.2f}"]
    n = {g: sum(r["group"] == g for r in fr) for g in GATE_GROUPS}
    cvv = sel["cv"]
    t = sel["thresholds"]
    return {"stage": "Filter-2", "path": name, "config": cfg, "switches": list(F2_SWITCHES), "candidate": F2_CAND,
            "corpus": ctx["corpus"], "benchmarks": ctx["benchmarks"], "floors": list(F2_FLOORS), "selection_floor": F2_FLOOR,
            "label": "dev rates are fitted (optimistic); cv is the cross-validated mean",
            "dev": {"n": n, "excluded": dict(sorted(collections.Counter(r["category"] for r in excl).items()))},
            "always_pass": _summary({g: (n[g], 0, 0) for g in GATE_GROUPS}), "fits": floors, "thresholds": t,
            "answered": {"fitted": _answered(dev, t)["rate"],  # cv: each repeat holds every row out once, so this is exact
                         "cv": round((cvv["PASS"] * n["PASS"] + cvv["CLARIFY"] * n["CLARIFY"]) / ((n["PASS"] + n["CLARIFY"]) or 1), 4)},
            "pass_clarified_ids": sorted(r["id"] for r in fr if r["group"] == "PASS" and decide(F2_CAND, r["f"], t)[0] == "CLARIFY")}


def _cont(rows: list[dict]) -> dict:
    """Item 0 (a): mean share of the top 6 in a forbidden document, positions, questions, bootstrap 95 % over questions."""
    import gpu
    import numpy as np
    x = np.array([r["c6"] for r in rows], float)
    if not len(x):
        return {"n": 0, "mean": None, "positions": 0, "questions": 0, "interval": None}
    means = np.sort(x[gpu.boot_idx(len(x))].mean(axis=1))
    iv = [round(float(means[int(0.025 * gpu.BOOT_N)]), 4), round(float(means[int(0.975 * gpu.BOOT_N) - 1]), 4)]
    return {"n": len(x), "mean": round(float(x.mean()), 4), "positions": sum(r["cpos"] for r in rows),
            "questions": sum(r["cpos"] > 0 for r in rows), "interval": iv, "upper": iv[1]}


def _small(d: dict) -> dict:
    """Item 5: cells with n < 8 are not reported (holdout)."""
    return {k: (v if v.get("n", 0) >= F2_MIN_N else {"n": v.get("n", 0), "reported": False}) for k, v in d.items()}


def f2_targets(rows: dict[str, list[dict]], t: dict, judge: str, ref: dict | None = None, cv: float | None = None,
               ids: bool = True, small: bool = False) -> dict:
    """Item 0 on one row set {set: rows} with thresholds t: (a) Contamination@6 on Gate-passed questions with a forbidden
    set (not escalation / errata) <= 0.01, with the GPU-1 definition beside it; (b) EvidenceHit@6 worse <= better against
    `ref` (same questions, short_ref off), and the same on the per-named-product share; (c) the answered rate of `judge`
    (the cv figure when given) >= 0.95. `ref` None = the reference row ((b) not applicable). Reported beside: ABSTAIN rate,
    EvidenceMRR, per-category / per-language EvidenceHit@6, Gate confusion by expected_gate, misses by category."""
    import gpu
    pool = [r for rs in rows.values() for r in rs]
    langs = sorted({r["lang"] for r in pool})
    cut = _small if small else (lambda d: d)
    passed = lambda r: decide(F2_CAND, r["f"], t)[0] == "PASS"  # noqa: E731
    a_rows = [r for r in pool if passed(r) and r["c6"] is not None and r["category"] not in GATE_EXCLUDED]
    g_rows = [r for r in pool if r["eh6"] is not None and r["c6"] is not None]
    a = {"gate_passed": _cont(a_rows), "by_language": cut({l: _cont([r for r in a_rows if r["lang"] == l]) for l in langs}),
         "gpu1_definition": _cont(g_rows), "gpu1_by_language": cut({l: _cont([r for r in g_rows if r["lang"] == l]) for l in langs})}
    a["met"] = a["gate_passed"]["mean"] is not None and a["gate_passed"]["mean"] <= F2_CONT + 1e-9
    out = {"a_contamination": a}
    if ref is not None:
        rp = {r["id"]: r for rs in ref.values() for r in rs}
        ans = [r for r in pool if r["eh6"] is not None]
        b = {"evidence_hit6": gpu.paired([r["eh6"] for r in ans], [rp[r["id"]]["eh6"] for r in ans]),
             "by_language": cut({l: gpu.paired([r["eh6"] for r in ans if r["lang"] == l], [rp[r["id"]]["eh6"] for r in ans if r["lang"] == l])
                                 for l in langs})}
        nm = [r for r in pool if r["named"] is not None and rp[r["id"]]["named"] is not None]
        b["named_all"] = gpu.paired([r["named"] for r in nm], [rp[r["id"]]["named"] for r in nm])  # judged: every named product
        b["named_proportion"] = gpu.paired([r["named_prop"] for r in nm], [rp[r["id"]]["named_prop"] for r in nm])  # reported only
        b["met"] = all(x["worse"] <= x["better"] for x in (b["evidence_hit6"], b["named_all"]))
        out["b_evidence"] = b
    c = _answered(rows[judge], t) | {"set": judge}
    c["fitted"], c["judged"] = c["rate"], cv if cv is not None else c["rate"]
    c["met"] = c["judged"] is not None and c["judged"] >= F2_ANSWERED - 1e-9
    c["apart"] = {s: _answered(rs, t)["rate"] for s, rs in rows.items() if s != judge}
    if ids:
        c["pass_clarified_ids"] = {s: sorted(r["id"] for r in rs if r["group"] == "PASS" and decide(F2_CAND, r["f"], t)[0] == "CLARIFY")
                                   for s, rs in rows.items()}  # per set; en dev apart (e.g. en-010)
    out["c_answered"] = c
    fr = [r for r in pool if r["group"] in GATE_GROUPS and r["category"] not in GATE_EXCLUDED]
    cnt = _counts(F2_CAND, fr, t)
    mean = lambda xs: round(sum(xs) / len(xs), 4) if xs else None  # noqa: E731
    ans = [r for r in pool if r["eh6"] is not None]
    out["reported"] = {
        "abstain_rate": _summary(cnt)["ABSTAIN"], "gate_confusion": _confusion(cnt),
        "evidence_mrr": mean([r["emrr"] for r in ans]), "evidence_hit6": mean([r["eh6"] for r in ans]),
        "by_language_EH6": cut({l: {"n": sum(r["lang"] == l for r in ans), "EH6": mean([r["eh6"] for r in ans if r["lang"] == l])} for l in langs}),
        "by_category_EH6": cut({k: {"n": sum(r["category"] == k for r in ans), "EH6": mean([r["eh6"] for r in ans if r["category"] == k])}
                                for k in sorted({r["category"] for r in ans})})}
    rp = {r["id"]: r for rs in (ref or {}).values() for r in rs}
    jr = [r for r in rows[judge] if r["category"] not in GATE_EXCLUDED]
    out["misses_by_category"] = {k: {
        "contaminated_questions": sum(r["cpos"] > 0 for r in a_rows if r["category"] == k),
        "eh6_worse": sum(r["eh6"] < rp[r["id"]]["eh6"] for r in ans if r["category"] == k and r["id"] in rp),
        "eh6_better": sum(r["eh6"] > rp[r["id"]]["eh6"] for r in ans if r["category"] == k and r["id"] in rp),
        "pass_not_passed": sum(r["group"] == "PASS" and not passed(r) for r in jr if r["category"] == k),
        "clarify_not_clarified": sum(r["group"] == "CLARIFY" and decide(F2_CAND, r["f"], t)[0] != "CLARIFY" for r in jr if r["category"] == k)}
        for k in sorted({r["category"] for r in pool})}
    if small:
        out["misses_by_category"] = {k: v for k, v in out["misses_by_category"].items()
                                     if sum(r["category"] == k for r in pool) >= F2_MIN_N}
    out["met"] = all(out[k]["met"] for k in ("a_contamination", "b_evidence", "c_answered") if k in out)
    return out


def _text(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1) + "\n"  # what _dump writes


def run_filter2(collect=None) -> dict:
    """Items 3, 4, 8: per path, rows on v2 dev + en dev (S5a scores), the Gate refit (Gate_fit_<tier>.json; an existing
    file must equal a fresh fit, so a re-run never moves a threshold), the reference row first (short_ref off, old
    names_product, the new thresholds), then the short_ref row, and the dev stop rule. Needs freeze part 1 committed."""
    import gpu
    if not gpu.f2_committed("part1"):
        raise SystemExit("Filter-2: commit eval/results/Filter2_freeze.json part 1 before any reranked dev score is read")
    gpu.f2_check_part1()
    collect = collect or (lambda cfg, sets: f2_collect(cfg, sets, gpu.load_gpu_scores))
    files = {"dev": benchmark.BENCH_V2, "dev_en": benchmark.BENCH_EN}
    sets = {s: benchmark.load_jsonl(f) for s, f in files.items()}
    ctx = {"corpus": corpus_hash(load_chunks()), "benchmarks": {"dev": hashlib.sha256(files["dev"].read_bytes()).hexdigest()}}
    res = {"stage": "Filter-2", "targets": {"contamination6": F2_CONT, "answered": F2_ANSWERED, "evidence": "worse <= better"},
           "routes": filter2_routes(sets, fused=False), "paths": {}}
    for name, cfg in PATHS.items():
        rows = collect(cfg, sets)
        gf = gate_fit_path(name, cfg, rows["new"]["dev"], ctx)
        fp = GATE_FIT_PATH[name]
        if fp.exists() and fp.read_text("utf-8") != _text(gf):
            raise SystemExit(f"{fp.name} differs from a fresh fit on these inputs; it is not rewritten (refit = delete it, before freeze part 2 only)")
        _dump(fp, gf)
        t = gf["thresholds"]
        new = f2_targets(rows["new"], t, "dev", ref=rows["ref"], cv=gf["answered"]["cv"])
        res["paths"][name] = {"config": cfg, "gate_fit_sha256": gpu._hash(gf), "thresholds": t,
                              "rows": [{"row": "reference (short_ref off, old names_product, new thresholds)"} | f2_targets(rows["ref"], t, "dev"),
                                       {"row": "short_ref"} | new],
                              "dev_verdict": "dev met" if new["met"] else "not met"}
    met = [n for n, x in res["paths"].items() if x["dev_verdict"] == "dev met"]
    res["stop_rule"] = {"dev_met": met, "holdout": "scored for the dev-met paths only (after freeze part 2)" if met
                        else "stop: no path meets dev; holdout_v5 stays sealed"}
    _dump(FILTER2, res)
    return res


def v5_counts(qs: list[dict]) -> dict:
    """Item 5: the count table the scorer checks against V5_EXPECT before any metric."""
    return {"total": len(qs), "cells": dict(sorted(collections.Counter(
        f"{_note(q, 'ref') or '-'}|{_note(q, 'lang') or '?'}|{q['expected_gate']}" for q in qs).items()))}


def f2_detector(qs: list[dict]) -> dict:
    """Item 5: detector recall on ref:short / ref:compare questions holding a bare registry number (fired and the route
    holds every named product; alias-only compare questions apart, route covers the entities), firing per word on
    ref:probe and on questions with empty entities.products and no alias route, precision of the firing short references."""
    new, ref = Analyzer(F2_SWITCHES), Analyzer(CONFIGS["B2-adopted"])
    det = [(q, new.short_ref(q["question"])) for q in qs]
    rec = {}
    alias_only = {}
    covers = lambda q: set(q["entities"]["products"]) <= set(new.route(q["question"]))  # noqa: E731
    for k in ("short", "compare"):
        for l in sorted({_note(q, "lang") for q in qs}):
            g = [(q, d) for q, d in det if _note(q, "ref") == k and _note(q, "lang") == l]
            bare = [(q, d) for q, d in g if new.has_bare_number(q["question"])]  # recall only where a bare number names a product
            rec[f"{k}|{l}"] = {"n": len(bare), "recall": round(sum(d["status"] == "fired" and covers(q) for q, d in bare) / len(bare), 4) if bare else None}
            if k == "compare":  # both products named by alias: no short reference to detect; route covers the entities
                al = [q for q, _ in g if not new.has_bare_number(q["question"])]
                alias_only[f"{k}|{l}"] = {"n": len(al), "route_covers": round(sum(map(covers, al)) / len(al), 4) if al else None}

    def firing(g):
        w = collections.Counter(x for _, d in g if d["status"] == "fired" for x in d["words"])
        return {"n": len(g), "fired": sum(d["status"] == "fired" for _, d in g), "words": dict(sorted(w.items()))}
    fired = [(q, d) for q, d in det if d["status"] == "fired"]
    return {"recall": _small(rec), "compare_alias_only": _small(alias_only), "probe": firing([(q, d) for q, d in det if _note(q, "ref") == "probe"]),
            "no_product_no_alias": firing([(q, d) for q, d in det if not q["entities"]["products"] and not ref.route(q["question"])]),
            "precision": {"fired": len(fired), "correct": sum(set(d["products"]) <= set(q["entities"]["products"]) for q, d in fired)}}


def run_filter2_v5(collect=None) -> dict:
    """Items 5, 6, 8: holdout_v5 scored once per dev-met path (freeze part 2 verdicts), aggregates only (zh / en apart, by
    category and ref, n < 8 not reported); both scorings of the CANopen questions with a dev-used section. Refused when
    Filter2_v5.json exists; stops on a V5_EXPECT mismatch before any metric; a not-met path never reads its store."""
    import gpu
    if FILTER2_V5.exists():
        raise SystemExit(f"{FILTER2_V5.name} exists: holdout_v5 is scored once")
    if not gpu.f2_committed("part1", "part2"):
        raise SystemExit("holdout_v5 is scored only after eval/results/Filter2_freeze.json is committed with both parts")
    gpu.f2_check_part1()
    p2 = json.loads(gpu.F2_FREEZE.read_text("utf-8"))["part2"]
    if "dev met" not in p2["dev_verdict"].values():  # item 4: the holdout stays sealed for the next attempt
        raise SystemExit("no path is dev met (freeze part 2): holdout_v5 stays sealed")
    qs = gpu.v5_questions()
    got = v5_counts(qs)
    if V5_EXPECT is None or got != V5_EXPECT:
        raise SystemExit(f"holdout_v5 counts do not match V5_EXPECT (set from the writer's table): {got}")
    collect = collect or (lambda cfg, sets: f2_collect(cfg, sets, gpu.load_v5_scores))
    dev_used = gpu.secs_of((benchmark.BENCH_V2, benchmark.BENCH_EN))
    qs = [q | {"_fresh": [r for r in q["relevant"] if (r["doc_id"], r["section_index"]) not in dev_used]}
          if q["answerability"] == "answerable" and gpu.v4_doc(q) == "canopen"
          and any((r["doc_id"], r["section_index"]) in dev_used for r in q["relevant"]) else q for q in qs]
    res = {"stage": "Filter-2 holdout_v5", "label": "scored once, dev-met paths only (aggregates only)", "n": got,
           "detector": f2_detector(qs), "paths": {}}
    for name, cfg in PATHS.items():
        if p2["dev_verdict"][name] != "dev met":
            res["paths"][name] = {"config": cfg, "scored": False, "reason": "dev not met"}
            continue
        gf = json.loads(GATE_FIT_PATH[name].read_text("utf-8"))
        if gpu._hash(gf) != p2["gate_fit_sha256"][name]:
            raise SystemExit(f"{GATE_FIT_PATH[name].name} is not the fit frozen in part 2")
        rows = collect(cfg, {"holdout_v5": qs})
        rs = rows["new"]["holdout_v5"]
        fresh = [r for r in rs if r["eh6_fresh"] is not None]
        mean = lambda xs: round(sum(xs) / len(xs), 4) if xs else None  # noqa: E731
        res["paths"][name] = {"config": cfg, "scored": True, "thresholds": gf["thresholds"],
                              "rows": [{"row": "reference"} | f2_targets(rows["ref"], gf["thresholds"], "holdout_v5", ids=False, small=True),
                                       {"row": "short_ref"} | f2_targets(rows["new"], gf["thresholds"], "holdout_v5", ref=rows["ref"], ids=False, small=True)],
                              "by_ref_EH6": _small({k: {"n": sum(r["ref"] == k for r in rs if r["eh6"] is not None),
                                                        "EH6": mean([r["eh6"] for r in rs if r["ref"] == k and r["eh6"] is not None])}
                                                    for k in sorted({r["ref"] or "-" for r in rs})}),
                              "canopen_devsec": _small({"canopen": {"n": len(fresh), "EH6_all": mean([r["eh6"] for r in fresh]),
                                                                    "EH6_fresh_only": mean([r["eh6_fresh"] for r in fresh])}})["canopen"]}
    _dump(FILTER2_V5, res)
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bench", action="store_true", help="score the benchmark; write eval/results/B0.json and B1.json")
    ap.add_argument("--s5", metavar="WORKDIR", help="S5 chunking ablation; variant indexes go to WORKDIR")
    ap.add_argument("--s6", action="store_true", help="S6 terms re-test, product filter and prefix ablation")
    ap.add_argument("--s7", action="store_true", help="S7 prefix re-test on top of the adopted config")
    ap.add_argument("--s8", action="store_true", help="S8 dense lanes from the vectors embed.py stored")
    ap.add_argument("--s9", action="store_true", help="S9 RRF fusion of BM25 with each local dense lane")
    ap.add_argument("--bv2", action="store_true", help="BV2: S9 configs re-scored on the v2 sets")
    ap.add_argument("--b3", action="store_true", help="B3: exact technical identifier candidates on the v2 sets")
    ap.add_argument("--b2", action="store_true", help="B2: identifier and model-name notation families on the v2 sets")
    ap.add_argument("--dense2", action="store_true", help="Dense-2: more local lanes and three-lane fusion on the v2 sets")
    ap.add_argument("--rerank", action="store_true", help="Rerank: cross-encoder configs from stored scores on the v2 sets")
    ap.add_argument("--gpu1", action="store_true", help="GPU-1: per-tier dense + rerank selection from stored GPU scores -> GPU1.json")
    ap.add_argument("--gate", action="store_true", help="Gate: fit on dev (unless Gate_fit.json exists), then the holdout aggregates -> Gate.json")
    ap.add_argument("--bench4", action="store_true", help="Benchmark-4: holdout_v3 scored once on the chosen paths -> Bench4.json (aggregates only)")
    ap.add_argument("--refit", action="store_true", help="Gate: refit Gate_fit.json explicitly (implies --gate)")
    ap.add_argument("--filter2-routes", action="store_true", help="Filter-2 2(d): dev route counts, first stage only -> Filter2_routes.json")
    ap.add_argument("--filter2", action="store_true", help="Filter-2: Gate refit per path, dev targets, stop rule -> Filter2.json")
    ap.add_argument("--filter2-v5", action="store_true", help="Filter-2: holdout_v5 once, dev-met paths -> Filter2_v5.json")
    a = ap.parse_args()
    if a.filter2 or a.filter2_v5:
        res = run_filter2() if a.filter2 else run_filter2_v5()
        print(json.dumps({n: x.get("dev_verdict", x.get("scored")) for n, x in res["paths"].items()}, ensure_ascii=False))
        return 0
    if a.filter2_routes:
        res = filter2_routes()
        _dump(FILTER2_ROUTES, res)
        print(json.dumps({k: res[k] for k in ("counts", "fired", "abandoned", "fused_top50_changed")}, ensure_ascii=False, indent=1))
        return 0
    if a.bench4:
        res = run_bench4()
        _dump(BENCH4_RESULTS, res)
        print(json.dumps({"chosen": res["chosen"], "findings": res["findings"], "paths": {n: p.get("overall", p["run"]) for n, p in res["paths"].items()}},
                         ensure_ascii=False, indent=1))
        return 0
    if a.gate or a.refit:
        gf, res = run_gate(a.refit)
        kn = lambda g: {x: f"{v['k']}/{v['n']}" for x, v in g.items()}  # noqa: E731
        print(json.dumps({"adopt": gf["adopt"], "d": gf["d"]["run"], "holdout_v3": res.get("holdout_v3", "scored" if "holdout_v3" in res["sets"] else "no file"),
                          "dev_floor_0.90": {c: {"dev": kn(e["floors"]["0.90"]["dev"]), "cv": e["floors"]["0.90"]["cv"], "adopt": e["adopt"]}
                                             if "floors" in e else e for c, e in gf["candidates"].items()},
                          "sets": {n: {c: kn(e["groups"]) if "groups" in e else e for c, e in b["candidates"].items()}
                                   for n, b in res["sets"].items()}}, ensure_ascii=False, indent=1))
        return 0
    if a.gpu1:  # GPU-1 items 8-11; the code lives in gpu.py (amended 2026-10-26)
        import gpu
        res = gpu.run_gpu1()
        _dump(gpu.GPU1_RESULTS, res)
        print(json.dumps({t: {k: x.get(k) for k in ("base", "pool", "verdict", "reason", "recommendation", "verdict_target_label")}
                          for t, x in res["tiers"].items()}, indent=1))
        return 0
    if a.rerank:
        res = run_rerank_stage()
        _dump(RERANK_RESULTS, res)
        print(json.dumps({k: res.get(k) for k in ("sets", "base", "tiers", "pool", "selection", "holdout_needed", "verdict",
                                                  "quality_verdict", "recommendation")}, indent=1))
        return 0
    if a.dense2:
        res = run_dense2()
        _dump(DENSE2_RESULTS, res)
        print_table({s: {n: c[s]["overall"] for n, c in res["configs"].items()} for s in ("dev", "holdout")})
        print(json.dumps({k: res.get(k) for k in ("sets", "skipped", "pipeline_suspect", "selection", "verdict",
                                                  "recommendation", "best_ineligible", "controls", "live_models")}, indent=1))
        return 0
    if a.b2:
        res = run_b2()
        _dump(B2_RESULTS, res)
        print_table({s: {n: c[s]["overall"] for n, c in res["configs"].items()} for s in ("dev", "holdout")})
        pick = ("i", "ii", "iii", "iv", "v", "holdout_testable", "adopt", "effect", "routes")
        print(json.dumps({k: res[k] for k in ("sets", "measured", "verdict", "verdict_switches", "index_unchanged")} |
                         {"candidates": {f: {k: c.get(k) for k in pick} for f, c in res["candidates"].items()},
                          "combined": {k: res["combined"].get(k) for k in pick} if "combined" in res else None,
                          "bare_model": {b: {k: c.get(k) for k in pick} for b, c in res["bare_model"].items()},
                          "b3_on_b2": {"verdict": res["b3_on_b2"]["verdict"],
                                       "models": {k: res["b3_on_b2"]["models"][k] for k in ("best", "tied", "selected", "bm25+bge-m3")}}},
                         indent=1))
        return 0
    if a.b3:
        res = run_b3()
        _dump(B3_RESULTS, res)
        print_table({s: {n: c[s]["overall"] for n, c in res["configs"].items()} for s in ("dev", "holdout")})
        print(json.dumps({k: res[k] for k in ("sets", "measured", "verdict")} |
                         {"candidates": {b: {k: c[k] for k in ("i", "ii", "iii", "adopt", "technical_identifier_EvidenceHit@1")}
                                         for b, c in res["candidates"].items()},
                          "models": {k: res["models"][k] for k in ("best", "tied", "selected", "bm25+bge-m3")}}, indent=1))
        return 0
    if a.bv2:
        res = run_bv2()
        _dump(BV2_RESULTS, res)
        print_table({s: {n: c[s]["overall"] for n, c in res["configs"].items()} for s in ("dev", "holdout")})
        print(json.dumps({k: res[k] for k in ("sets", "selection", "switch", "fusion_vs_bm25")}, indent=1))
        return 0
    if a.s9:
        res = run_s9()
        _dump(S9_RESULTS, res)
        print_table({s: {n: c[s]["overall"] for n, c in res["configs"].items()} for s in ("dev", "holdout")})
        print(json.dumps({k: res[k] for k in ("selection", "adoption", "changes_holdout")}, indent=1))
        return 0
    if a.s8:
        res = run_s8()
        _dump(S8_RESULTS, res)
        print_table({s: {n: c[s]["overall"] for n, c in res["configs"].items()} for s in ("dev", "holdout")})
        print(json.dumps({k: res.get(k) for k in ("selected", "parent_child", "bv0-052_evidence_rank")}, indent=1))
        return 0
    if a.s7:
        res = run_s7()
        _dump(S7_RESULTS, res)
        print_table({s: {n: c[s]["overall"] for n, c in res["configs"].items()} for s in ("dev", "holdout")})
        print(json.dumps({k: res[k] for k in ("adoption", "safety", "changes_holdout")}, indent=1))
        return 0
    if a.s6:
        res = run_s6()
        _dump(S6_RESULTS, res)
        print_table({s: {n: c[s]["overall"] for n, c in res["configs"].items()} for s in ("dev", "holdout")})
        print(json.dumps({k: res[k] for k in ("adoption", "safety", "base", "final_switches", "final_vs_pre_s6_Contamination@6")}, indent=1))
        return 0
    if a.s5:
        res = run_s5(Path(a.s5))
        _dump(S5_RESULTS, res)
        for v, r in res["variants"].items():
            print_table({f"{s} {v}": {c: r[c][s]["overall"] for c in r} for s in ("dev", "holdout")})
        print(json.dumps(res["adoption"], indent=1))
        return 0
    if not a.bench:
        ap.error("only --bench exists in B0; the query CLI is a later milestone")
    print_table(write_results()["ablation"])
    return 0


if __name__ == "__main__":
    sys.modules["retrieve"] = sys.modules["__main__"]  # embed.py (imported lazily by --rerank) must not load a second copy
    sys.exit(main())
