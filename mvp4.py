#!/usr/bin/env python3
"""MVP-4: end-to-end answers on corpus_v3 (decision 23). The LLM writes claims with exact quotes; a claim whose quote is not
in its passage, or whose numbers are not in its quote, is dropped; the reply and its page citations are built from the
surviving claims by code, so every cited page holds its quote.

Host or laptop:  DEXRAG_MVP=3 python3 mvp4.py requests [--questions FILE]   T48 top k (6, 10) per question -> gpu_job/mvp4_requests.jsonl
Host:            .venv-llm/bin/python llm1_host.py requests --file gpu_job/mvp4_requests.jsonl --model M --out-dir gpu_job/mvp4_out
Laptop:          DEXRAG_MVP=3 python3 mvp4.py merge                         gpu_job/mvp4_result.tgz (gpu_mvp4.sh) into index_mvp3/ and gpu_job/
Laptop:          DEXRAG_MVP=3 python3 mvp4.py answers [--questions FILE]    outputs -> eval/results/MVP4_<set>_answers.jsonl

A question whose product route is empty gets the clarify reply without an LLM call (no product named).
"""
from __future__ import annotations

import argparse
import functools
import json
import os
import re
import sys
from pathlib import Path

import mvp3_gpu as m3  # exits without DEXRAG_MVP=3
import mvp_index
import retrieve

ROOT = m3.ROOT
PROMPTS = ROOT / "mvp4_prompts"
REQ, OUT = m3.JOB / "mvp4_requests.jsonl", m3.JOB / "mvp4_out"
KS = (6, 10)  # decision 23.3: measured on dev, the lower error rate wins
MODELS = ("gemma4-26b-moe", "qwen3-14b", "qwen3.6-27b")  # the LLM1 candidates (llm1_host.MODELS)
MAX_TOKENS = 2000
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["status", "claims"],
          "properties": {"status": {"type": "string", "enum": ["answer", "insufficient"]},
                         "claims": {"type": "array", "maxItems": 4, "items": {
                             "type": "object", "additionalProperties": False, "required": ["text", "passage", "quote"],
                             "properties": {"text": {"type": "string"}, "passage": {"type": "integer"},
                                            "quote": {"type": "string"}}}}}}
CLARIFY = {"zh": "請問您使用的是哪一個產品型號（例如 BVP、DEV、EV、M1、OMS、PJI）？確認型號後我再查對應手冊。",
           "en": "Which product model are you using (for example BVP, DEV, EV, M1, OMS, PJI)? I will check its manual once I know."}
ABSTAIN = {"zh": "手冊裡沒有找到這個問題的答案，建議轉給工程部確認。",
           "en": "The manuals do not answer this question; please ask our engineering team to confirm."}
NUM_RX = re.compile(r"(?<![0-9A-Za-z])\d[0-9A-Fa-f]*h(?![0-9A-Za-z])|\d+(?:\.\d+)?")
UNITS = r"(?:kHz|Hz|mA|A|kW|W|mV|V|VDC|VAC|ms|us|µs|s|rpm|r/min|mm|N·m|Nm|kΩ|Ω|°C|%|bits?|bps|pulses?|counts?)"
NUM_UNIT_RX = re.compile(r"(?:(?<![0-9A-Za-z])\d[0-9A-Fa-f]*h(?![0-9A-Za-z])|\d+(?:\.\d+)?)(?:\s?" + UNITS + r"(?![A-Za-z]))?")


def lang(text: str) -> str:
    return "zh" if re.search(r"[一-鿿]", text) else "en"


def questions(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text("utf-8").splitlines() if x.strip()]


def messages(question: str, chunks: list[dict]) -> list[dict]:
    passages = "\n\n".join(f"[{i}] {c['title']} / {c.get('section_title') or ''} (pages {c['pages'][0]}-{c['pages'][-1]})\n{c['text']}"
                           for i, c in enumerate(chunks, 1))
    name = "Traditional Chinese" if lang(question) == "zh" else "English"
    return [{"role": "system", "content": (PROMPTS / "claims_system.txt").read_text("utf-8").replace("{{LANG_NAME}}", name)},
            {"role": "user", "content": (PROMPTS / "claims_user.txt").read_text("utf-8")
             .replace("{{QUESTION}}", question).replace("{{PASSAGES}}", passages)}]


def retrieved(qs: list[dict]) -> dict[str, list[dict] | None]:
    """Question id -> T48 top max(KS) chunks under the gemma route; None when the route is empty (clarify)."""
    gem = m3.gemma_routes()
    if missing := [q["id"] for q in qs if q["id"] not in gem]:
        sys.exit(f"mvp4: no gemma route for {len(missing)} questions (e.g. {missing[:3]})")
    forced, _, t48 = m3.t48_lanes(retrieve.load_chunks())
    out = {}
    for q in qs:
        forced[0] = gem[q["id"]]
        out[q["id"]] = [c for _, c in t48.search(q["question"], max(KS))] if gem[q["id"]] else None
        forced[0] = None
    return out


def requests(qs: list[dict], path: Path = REQ, models=MODELS, ks=KS) -> int:
    got = retrieved(qs)
    rows = [{"key": f"{mdl}|{q['id']}|k{k}", "model": mdl, "messages": messages(q["question"], got[q["id"]][:k]),
             "schema": SCHEMA, "max_tokens": MAX_TOKENS, "chunk_ids": [c["chunk_id"] for c in got[q["id"]][:k]]}
            for mdl in models for k in ks for q in qs if got[q["id"]]]
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    print(f"mvp4 requests: {len(rows)} ({sum(v is None for v in got.values())} clarify without LLM)", flush=True)
    return len(rows)


@functools.cache
def pages_of(doc: str) -> dict[int, str]:
    """Page number -> normalized page text of corpus_v3/src/<doc>.md (split at <!-- page N --> markers)."""
    parts = re.split(r"<!-- page (\d+) -->", (ROOT / "corpus_v3" / "src" / f"{doc}.md").read_text("utf-8"))
    return {int(parts[i]): mvp_index.ws(parts[i + 1]) for i in range(1, len(parts), 2)}


def num_tokens(text: str) -> set[str]:
    """Numbers with the unit letters right after them, spaces dropped: '48 V' -> '48V', 'CiA 402' -> '402'."""
    return {re.sub(r"\s+", "", m) for m in NUM_UNIT_RX.findall(text)}


def check(claim: dict, chunks: list[dict], question: str = "") -> tuple[str, int, int] | str:
    """(doc_id, first page, last page) of a valid claim, else the reason it is dropped. A number in the claim text must be
    in the quote; it may also be a number the question states, with the same unit (restating it adds no fact).
    The pages are the single page that holds the quote, else the chunk pages it spans."""
    if not 1 <= claim["passage"] <= len(chunks):
        return "passage out of range"
    c = chunks[claim["passage"] - 1]
    quote = mvp_index.ws(claim["quote"].replace("\\n", " "))  # models sometimes write a cell break as a literal \n
    if not quote or quote not in mvp_index.ws(c["text"]):
        return "quote not in passage"
    in_quote, in_q = set(NUM_RX.findall(quote)), num_tokens(question)
    in_q |= {t + "h" for t in in_q if t.isdigit()}  # "FC 10" in a question is function code 10h
    if missing := {t for t in num_tokens(claim["text"]) if NUM_RX.findall(t)[0] not in in_quote and t not in in_q}:
        return f"numbers not in quote: {sorted(missing)[:3]}"
    pages = pages_of(c["doc_id"])
    hit = [p for p in range(c["pages"][0], c["pages"][-1] + 1) if quote in pages.get(p, "")]
    return (c["doc_id"], hit[0], hit[0]) if hit else (c["doc_id"], c["pages"][0], c["pages"][-1])


def answer(q: dict, out: dict | None, chunks: list[dict] | None) -> dict:
    lg = lang(q["question"])
    if chunks is None:
        return {"status": "clarify", "reply": CLARIFY[lg], "claims": [], "dropped": []}
    try:
        o = json.loads(out["text"]) if out else None
        claims = o["claims"] if o and o["status"] == "answer" else []
    except (ValueError, KeyError, TypeError):
        o, claims = None, []
    kept, dropped = [], []
    for cl in claims:
        r = check(cl, chunks, q["question"])
        (dropped if isinstance(r, str) else kept).append(cl | {"reason": r} if isinstance(r, str) else cl | {"cite": list(r)})
    if not kept:
        return {"status": "abstain", "reply": ABSTAIN[lg], "claims": [], "dropped": dropped, "parse_failed": out is not None and o is None}
    title = {c["doc_id"]: c["title"] for c in chunks}

    def where(doc: str, a: int, b: int) -> str:
        span = str(a) if a == b else f"{a}–{b}"
        return f"{title[doc]}，第 {span} 頁" if lg == "zh" else f"{title[doc]}，p. {span}"  # same text as the judged dev replies
    reply = "\n".join(f"{cl['text']}（{where(*cl['cite'])}）" for cl in kept)
    return {"status": "answer", "reply": reply, "claims": kept, "dropped": dropped}


def answers(qs: list[dict], name: str) -> Path:
    got = retrieved(qs)
    reqs = {r["key"]: r["chunk_ids"] for r in map(json.loads, REQ.read_text("utf-8").splitlines())}
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    rows = []
    for mdl in MODELS:
        f = OUT / f"{mdl}.jsonl"
        outs = {r["key"]: r for r in map(json.loads, f.read_text("utf-8").splitlines())} if f.exists() else {}
        if not outs:
            print(f"mvp4 answers: {mdl}: no outputs, skipped")
            continue
        want = {f"{mdl}|{q['id']}|k{k}" for k in {int(x.rsplit("|k", 1)[1]) for x in outs} for q in qs if got[q["id"]] is not None}
        if lost := want - outs.keys():
            print(f"mvp4 answers: {mdl}: {len(lost)} of {len(want)} outputs missing, skipped")
            continue
        for k in sorted({int(x.rsplit("|k", 1)[1]) for x in outs}):
            for q in qs:
                key = f"{mdl}|{q['id']}|k{k}"
                chunks = None if got[q["id"]] is None else [by_id[c] for c in reqs[key]]
                rows.append({"model": mdl, "k": k, "id": q["id"]} | answer(q, outs.get(key), chunks))
    path = ROOT / "eval" / "results" / f"MVP4_{name}_answers.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    print(f"mvp4 answers: {len(rows)} rows -> {path.relative_to(ROOT)}")
    return path


def merge(tgz: Path = m3.JOB / "mvp4_result.tgz") -> None:
    import tarfile
    with tarfile.open(tgz) as t:
        names = t.getnames()
        ok = re.compile(r"(index_mvp3/(embeddings|gpu)|gpu_job/(mvp3_out|mvp4_out|out|mvp4_requests\.jsonl))(/|$)")
        if bad := [n for n in names if not ok.match(n) or ".." in n]:
            sys.exit(f"REFUSED: unexpected paths in the result: {bad[:5]}")
        t.extractall(ROOT, filter="data")
    print("merged", len(names), "entries")


SEALED_DIR = Path("/data/mvp3-sealed")
SEALED_Q = SEALED_DIR / "mvp3_holdout.jsonl"


def pack_sealed(out: Path = SEALED_DIR / "mvp4_sealed_job.tgz") -> None:
    """MVP-4 item 5, laptop: the MVP-3 job files plus corpus_v3/src and the sealed questions, written outside the repository.
    The sealed texts go only into the tarball (sealed/questions.jsonl and its gemma ID requests); nothing is printed."""
    import hashlib
    import io
    import tarfile
    qs = questions(SEALED_Q)
    ids = [{"key": f"{m3.ID_MODEL}|{q['id']}|id", "model": m3.ID_MODEL, "messages": m3.id_messages(q["question"]),
            "schema": m3.id_schema(), "max_tokens": 96} for q in qs]
    skip = {"eval/mvp3_dev.jsonl", "gpu_job/mvp3_id_requests.jsonl"}
    names = sorted({str(p.relative_to(ROOT)) for g in m3.CODE + m3.DATA + ["corpus_v3/src/*.md"] for p in ROOT.glob(g)} - skip)
    if bad := [n for n in names if n.endswith((".json", ".jsonl")) and m3.SEALED_RX.search(n)]:
        sys.exit(f"REFUSED: question files in the job: {bad[:5]}")
    extra = {"sealed/questions.jsonl": SEALED_Q.read_bytes(),
             "gpu_job/mvp3_id_requests.jsonl": "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in ids).encode()}
    with tarfile.open(out, "w:gz") as t:
        for n in names:
            t.add(ROOT / n, arcname=n)
        for n, b in extra.items():
            ti = tarfile.TarInfo(n)
            ti.size, ti.mode = len(b), 0o600
            t.addfile(ti, io.BytesIO(b))
    out.chmod(0o600)
    print(out, len(names) + len(extra), "files,", round(out.stat().st_size / 2**20, 1), "MB, questions", len(qs))
    print("sha256", hashlib.sha256(out.read_bytes()).hexdigest())


def merge_sealed(run: str, tgz: Path = SEALED_DIR / "mvp4_sealed_result.tgz") -> None:
    """Unpack into /data/mvp3-sealed/<run>/; an existing run is never overwritten (decision 23.6 keeps run 1)."""
    import tarfile
    dest = SEALED_DIR / run
    if not re.fullmatch(r"run\d+", run) or dest.exists():
        sys.exit(f"REFUSED: {dest} exists or is not run<N>; give a new --run")
    with tarfile.open(tgz) as t:
        names = t.getnames()
        ok = re.compile(r"(eval/results/MVP4_sealed_answers\.jsonl|gpu_job/(mvp3_out|out)(/.*)?)$")
        if bad := [n for n in names if not ok.match(n) or ".." in n]:
            sys.exit(f"REFUSED: unexpected paths in the result: {bad[:5]}")
        dest.mkdir(mode=0o700)
        t.extractall(dest, filter="data")
    print("merged", len(names), "entries into", dest)


def demo() -> None:
    """Self-check of the claim filter (no index needed beyond pages_of on a real doc)."""
    ch = [{"chunk_id": "x", "doc_id": "ev-um", "title": "T", "pages": [19, 19], "text": "外部直流電壓連接至 A1、GND。"}]
    ok = check({"text": "接 A1 與 GND。", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}, ch)
    assert ok == ("ev-um", 19, 19), ok
    assert check({"text": "接 A2。", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}, ch).startswith("numbers")
    assert check({"text": "x", "passage": 1, "quote": "不存在的句子"}, ch) == "quote not in passage"
    assert check({"text": "x", "passage": 2, "quote": "外部直流電壓連接至 A1、GND。"}, ch) == "passage out of range"
    q = {"question": "EVDR 外接 DC 電壓要接哪兩點？"}
    a = answer(q, {"text": json.dumps({"status": "answer", "claims": [{"text": "接 A1 與 GND。", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}]})}, ch)
    assert a["status"] == "answer" and "第 19 頁" in a["reply"], a
    assert answer(q, {"text": "not json"}, ch)["status"] == "abstain"
    assert answer(q, None, None)["status"] == "clarify"
    assert check({"text": "Each axis uses this value.", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}, ch) == ("ev-um", 19, 19)
    assert NUM_RX.findall("設定6040h為控制字 which") == ["6040h"]
    noted = [{"chunk_id": "y", "doc_id": "ev-um", "title": "T", "pages": [19, 19], "text": "額定 48V [手冊不一致：p3 印 24V]"}]
    assert check({"text": "額定 24V。", "passage": 1, "quote": "額定 48V [手冊不一致：p3 印 24V]"}, noted).startswith("numbers")
    assert check({"text": "CiA 402 的 CST 值為 10。", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}, ch, "CiA 402 CST 值？") \
        .startswith("numbers")  # 10 is not in the quote
    assert check({"text": "CiA 402 接 A1。", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}, ch, "CiA 402 怎麼接？") == ("ev-um", 19, 19)
    assert check({"text": "x", "passage": 1, "quote": "外部直流電壓連接至\\nA1、GND。"}, ch) == ("ev-um", 19, 19)
    # rag-reviewer 2026-11-02: a question number with another unit, and a section-title number, do not pass
    assert check({"text": "最大輸出電流為 48 A。", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}, ch,
                 "EVDR 在 48V 供電時最大輸出電流是多少？").startswith("numbers")
    titled = [dict(ch[0], section_title="3.2 電源規格")]
    assert check({"text": "額定電壓 3.2 V。", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}, titled).startswith("numbers")
    span = [{"chunk_id": "z", "doc_id": "ev-um", "title": "T", "pages": [19, 20], "text": "甲乙丙"}]
    assert check({"text": "x", "passage": 1, "quote": "甲乙丙"}, span) == ("ev-um", 19, 20)  # no single page holds it
    assert check({"text": "FC 10h writes registers.", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}, ch, "FC 10 request?") \
        == ("ev-um", 19, 19)
    print("mvp4 demo ok")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("requests", "merge", "answers", "demo", "pack-sealed", "merge-sealed"))
    ap.add_argument("--questions", type=Path, default=retrieve.MVP_DEV)
    ap.add_argument("--models", nargs="+", default=list(MODELS), choices=MODELS)
    ap.add_argument("--ks", nargs="+", type=int, default=list(KS))
    ap.add_argument("--run", help="merge-sealed: new run directory under /data/mvp3-sealed/, e.g. run2")
    a = ap.parse_args()
    if a.cmd == "demo":
        demo()
    elif a.cmd == "merge":
        merge()
    elif a.cmd == "pack-sealed":
        pack_sealed()
    elif a.cmd == "merge-sealed":
        merge_sealed(a.run)
    elif a.cmd == "requests":
        requests(questions(a.questions), models=tuple(a.models), ks=tuple(a.ks))
    else:
        answers(questions(a.questions), "sealed" if os.environ.get("DEXRAG_QFILE") else "dev")
    return 0


if __name__ == "__main__":
    sys.exit(main())
