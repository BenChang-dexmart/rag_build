"""Firmware MVP answer rules (decision 21 item 9): clarify, one product follow-up, not-found, cited one-sentence answer,
known manual conflicts (docs/pdf-issues-firmware-mvp.md section A), errata hook. No model, no network: the caller passes
`model(prompt) -> text`.

  q = resolve(turn, state)                         # before retrieval: "EV" after a CLARIFY -> "EV <pending question>"
  out = answer(q, state, router, evidence, model)  # -> {"decision", "reply", "prompt", "state", "conflict"}
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import answer_check as AC

ROOT = Path(__file__).resolve().parent
ISSUES = ROOT / "docs" / "pdf-issues-firmware-mvp.md"
ERRATA = ROOT / "errata.json"
NOT_FOUND = "手冊沒有寫到這一點，建議轉工程部確認。"
CONFLICT_NOTE = "手冊前後不一致，請洽工程部。"
DOC_NAME = {"afs-enc": "AFS-ENC 規格書", "bvp": "BVP 規格書", "dev": "DEV 規格書", "elv": "ELV 使用手冊", "ev": "EV 使用手冊"}
ALIASES = {"afs-enc": ("AFS-ENC", "AFS"), "bvp": ("BVP",), "dev": ("DEV",), "elv": ("ELV",), "ev": ("EV",)}
_ALIAS_RX = [re.compile(AC.bv2._alias_re(a).pattern + r"[A-Za-z0-9-]*", re.I) for al in ALIASES.values() for a in al]  # blocks a preceding letter: "DEV" never names EV; eats a full model code (EVDR-N045CQ)
_FILLER = re.compile(r"那台|這台|我用|用的|驅動器|系列|機種|型號|產品|的|是|啦|喔|呢|吧|啊|[\W_]")
VALUE_KEYS = ("hex", "param", "num")  # units left out: "8 V" vs "8 VDC" is not a wrong number
MIN_QUOTE = 4  # normalised chars; shorter conflict quotes ("0", "1 C" in A07) match almost any chunk on that page
RULES = """你是 Dexmart 驅動器的客服。請遵守：
1. 只根據下方證據回答，不使用證據以外的知識；不推估、不換算數值。
2. 用繁體中文一句話回答；答案裡不要寫文件名或頁碼。
3. 只輸出一個 JSON：{"not_found": false, "answer": "一句話答案", "cites": [{"id": "E1", "page": 頁碼}]}
   cites 列出答案用到的證據編號，page 必須是該證據標示的頁碼之一。
4. 證據沒有寫到答案時只輸出：{"not_found": true, "answer": "", "cites": []}"""


def products_named(text: str) -> list[str]:
    return sorted(p for p, al in ALIASES.items() if any(AC.bv2._alias_re(a).search(text) for a in al))


def resolve(turn: str, state: dict | None) -> str:
    """Rule 2: a turn that only names a product while a CLARIFY is pending becomes '<turn> <pending question>'."""
    pending = (state or {}).get("pending")
    if pending and products_named(turn):
        rest = turn
        for rx in _ALIAS_RX:
            rest = rx.sub("", rest)
        if not _FILLER.sub("", rest):
            return f"{turn.strip()} {pending}"
    return turn


def _pages(chunk: dict) -> list[int]:
    return [int(p) for p in chunk.get("pages") or []]


def load_conflicts(path: Path = ISSUES) -> list[dict]:
    """Section A rows: {id, doc, pages, text (verbatim cell, backticks removed), quotes}."""
    sec = path.read_text("utf-8").split("\n## A.", 1)[1].split("\n## B.", 1)[0]
    code = {"AFS": "afs-enc", "BVP": "bvp", "DEV": "dev", "ELV": "elv", "EV": "ev"}
    out = []
    for line in sec.splitlines():
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]
        if len(cells) < 5 or not re.fullmatch(r"A\d\d", cells[0]):
            continue
        pages = set()
        for a, b in re.findall(r"(\d+)(?:\s*[–-]\s*(\d+))?", cells[2]):
            pages |= set(range(int(a), int(b or a) + 1))
        out.append({"id": cells[0], "doc": code[cells[1].split()[0]], "pages": pages,
                    "text": cells[3].replace("`", ""), "quotes": re.findall(r"`([^`]+)`", cells[3])})
    return out


def load_errata(path: Path = ERRATA) -> list[dict]:
    return json.loads(path.read_text("utf-8")) if path.exists() else []


CONFLICTS = load_conflicts()


def _squash(s: str) -> str:
    return AC.norm(s).replace(" ", "")


def _values(text: str, raw: bool = True) -> set:
    """Value forms (hex, parameter, number) plus every digit run of the normalised text: the tokenizer misses glued
    units such as 4.7kΩ."""
    f = AC.forms(text)
    digits = {("raw", float(n)) for n in re.findall(r"\d+(?:\.\d+)?", AC.norm(text))} if raw else set()
    return {(k, v) for k in VALUE_KEYS for v in f[k]} | digits


def find_conflict(answer: str, cited: list[tuple[dict, int]], conflicts: list[dict]) -> dict | None:
    """Rule 5: a conflict item whose doc and page the answer cites and one of whose quotes is in the cited chunk text. An
    answer with digits must share a value form that not every quote prints (the disputed value), so an unrelated answer on the same page keeps its value."""
    ans = _values(answer, raw=False)  # raw digit runs share too easily ("1", hex "0") with unrelated quotes
    has_digits = bool(_values(answer))
    for item in conflicts:
        quotes = [q for q in item["quotes"] if len(_squash(q)) >= MIN_QUOTE]
        qv = [_values(q, raw=False) for q in item["quotes"]]
        disputed = set().union(*qv) - set.intersection(*qv) if qv else set()  # values not printed in every quote
        if has_digits and not ans & disputed:
            continue
        for chunk, page in cited:
            if item["doc"] in (chunk.get("doc_id"), chunk.get("product_id")) and page in item["pages"] \
                    and any(_squash(q) in _squash(chunk.get("text", "")) for q in quotes):
                return item
    return None


def build_prompt(question: str, evidence: list[dict]) -> str:
    parts = [RULES, "", "證據："]
    for i, c in enumerate(evidence, 1):
        pg = "、".join(f"p{p}" for p in _pages(c))
        parts += ["", f"[E{i}] {DOC_NAME.get(c.get('product_id'), c.get('doc_id', ''))} {pg} {' > '.join(c.get('section_path') or [])}".rstrip(),
                  c.get("text", "")]
    parts += ["", f"客戶問題：{question}"]
    return "\n".join(parts)


def _parse(text: str) -> dict | None:
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        o = json.loads(m.group()) if m else None
    except json.JSONDecodeError:
        return None
    return o if isinstance(o, dict) else None


def answer(question: str, state: dict | None, router: dict, evidence: list[dict], model, *,
           conflicts: list[dict] | None = None, errata: list[dict] | None = None) -> dict:
    conflicts = CONFLICTS if conflicts is None else conflicts
    errata = load_errata() if errata is None else errata
    out = {"decision": "NOT_FOUND", "reply": NOT_FOUND, "prompt": None, "state": {}, "conflict": None}
    prods = sorted({c["product_id"] for c in evidence if c.get("product_id")})
    # ponytail: "different answers" is not detected; any unnamed multi-product evidence asks. Ask the model if it over-asks.
    if not (router or {}).get("products") and len(prods) > 1:
        return {**out, "decision": "CLARIFY", "reply": f"請問是哪一個產品？（{'、'.join(p.upper() for p in prods)}）",
                "state": {"pending": question, "candidates": prods}}
    if not evidence:
        return out
    out["prompt"] = build_prompt(question, evidence)
    o = _parse(model(out["prompt"]))
    ans = str((o or {}).get("answer") or "").strip()
    cites = (o or {}).get("cites") if o else None
    if not o or o.get("not_found") is not False or not ans or not isinstance(cites, list) or not cites:
        return out
    cited = []
    for c in cites:
        m = re.fullmatch(r"E(\d+)", str(c.get("id", ""))) if isinstance(c, dict) else None
        if not m or not 1 <= int(m[1]) <= len(evidence):
            return out
        chunk = evidence[int(m[1]) - 1]
        try:
            page = int(c.get("page"))
        except (TypeError, ValueError):
            return out
        if page not in _pages(chunk):
            return out
        cited.append((chunk, page))
    if not _values(ans) <= _values(" ".join(ch.get("text", "") for ch, _ in cited)):
        return out
    src = "；".join(dict.fromkeys(f"{DOC_NAME.get(ch.get('product_id'), ch.get('doc_id', ''))} p{p}" for ch, p in cited))
    reply = f"{ans.rstrip('。')}（{src}）"
    if item := find_conflict(ans, cited, conflicts):
        fix = next((e for e in errata if e.get("item_id") == item["id"]), None)
        if fix:
            reply = f"{fix['correct']}（{src}）工程部 {fix['date']} 確認。"
        else:
            listing = item["text"] if re.match(r"p\d", item["text"]) else \
                f"p{'、'.join(map(str, sorted(item['pages'])))}：{item['text']}"
            reply = f"{DOC_NAME.get(item['doc'], item['doc'])}這點前後寫法不同：{listing}。{CONFLICT_NOTE}"
        out["conflict"] = item["id"]
    return {**out, "decision": "ANSWER", "reply": reply}
