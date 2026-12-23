#!/usr/bin/env python3
"""Retrieval CLI (MILESTONES S7). Prints the evidence for a question; never calls an LLM.

  .venv/bin/python cli.py "PJI57 額定扭力多少"     hits, one line each (BM25 + granite fused, S9.6)
  python3 cli.py "..." --trace                 plus why each hit was found
  python3 cli.py "..." --prompt                the full prompt a future generator would receive
"""
from __future__ import annotations

import argparse
import sys

import retrieve

RULES = """你是 Dexmart 的產品技術客服。請遵守：
1. 只根據下方「證據」回答，不使用證據以外的知識。
2. 不推估或換算規格數值；證據沒有寫的數值不要給。
3. 證據不足以回答時，直接說明無法從文件確認。
4. 引用時只能使用下方列出的 chunk_id，格式 [chunk_id]。"""


def pages(p) -> str:
    return "" if not p else (f"p{p[0]}" if p[0] == p[-1] else f"p{p[0]}-{p[-1]}")


def build_prompt(result: dict) -> str:
    parts = [RULES, "", "證據："]
    for h in result["hits"]:
        parts += ["", f"[{h['chunk_id']}] {h['title']} / {h['section_title'] or ''} {pages(h['pages'])}".rstrip(), h["text"]]
    parts += ["", f"客戶問題：{result['query']}"]
    return "\n".join(parts)


def gate_line(result: dict) -> str:
    g = result.get("gate")
    return f"gate: {g['decision']} ({', '.join(g['reasons'])}); candidate {g['candidate']}; escalate_checked {g['escalate_checked']}" if g else ""


def render(result: dict, trace: bool) -> str:
    out = [gate_line(result)] if "gate" in result else []  # Gate.6: the decision first
    if trace:
        t = result["trace"]
        route = t["route"]
        out += [f"switches: {', '.join(t['switches'])}", f"audience: {t['audience']}",
                f"query tokens: {' '.join(t['query_tokens'])}",
                f"route: {', '.join(route['products']) or '(no product named)'}; filtered: {route['filtered']}",
                f"candidates: {t['candidates']['before_filter']} -> {t['candidates']['after_filter']}"]
        if "fusion" in t:
            f = t["fusion"]
            out.append(f"fusion: RRF k={f['rrf_k']} over {' + '.join(f['lanes'])}, each lane top {f['depth']}")
        if "rerank" in t:  # Rerank.5
            rr = t["rerank"]
            out.append(f"rerank: {rr['model']} {rr['mode']}-{rr['n']}, score = {rr['score']}")
        if "identifiers" in t:  # B3.7
            out.append(f"identifiers: {', '.join(t['identifiers']) or '(none)'}")
        if "exact" in t:
            out.append(f"exact lane: {t['exact']['size']} chunk(s) contain an identifier")
        if "appended" in t:  # B2.7
            out.append("appended: " + ("; ".join(f"{f} {' '.join(v)}" for f, v in t["appended"].items() if v) or "(none)"))
        if "gate_features" in t:
            out.append("gate features: " + ", ".join(f"{k} {v}" for k, v in t["gate_features"].items()))
        out.append("")
    for h in result["hits"]:
        out.append(f"{h['rank']}. {h['score']:.3f}  {h['chunk_id']}  {h['title']} / {h['section_title'] or ''}  {pages(h['pages'])}".rstrip())
        out.append("   " + " ".join(h["text"].split())[:160])
        if trace and "lanes" in h:
            out.append("   lanes: " + ", ".join(f"{n} #{r}" if r else f"{n} -" for n, r in h["lanes"].items()))
        if trace and "ce_score" in h:
            ce = "-" if h["ce_score"] is None else f"{h['ce_score']:.3f}"
            out.append(f"   rerank: base #{h['base_rank']}, rrf_score {h['rrf_score']:.4f}, ce_score {ce}")
        if trace and h.get("appended"):
            out.append(f"   appended matched: {', '.join(h['appended'])}")
        if trace and "identifiers" in h:
            out.append(f"   identifiers: {', '.join(h['identifiers']) or '-'}" + (f"; promoted: {h['promoted']}" if "promoted" in h else ""))
        if trace:
            out.append(("   why (bm25): " if "lanes" in h else "   why: ") + ", ".join(f"{t} {v:.3f}" for t, v in h["terms"].items()))
    if not result["hits"]:
        out.append("(no hits)")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("question")
    ap.add_argument("-k", type=int, default=retrieve.TOP_K)
    ap.add_argument("--trace", action="store_true", help="show switches, tokens, route and per-hit score parts")
    ap.add_argument("--prompt", action="store_true", help="print the full prompt instead of the hit list")
    a = ap.parse_args(argv)
    if a.k < 1:
        ap.error("-k must be at least 1")
    res = retrieve.retrieve(a.question, k=a.k)
    if retrieve.MVP_VER == "3" and "gate" not in res:
        res["gate"] = retrieve.gate_live(None, {}, "", {})
    if a.prompt:
        if "gate" in res:
            print(gate_line(res), file=sys.stderr)  # the prompt text itself stays unchanged
        print(build_prompt(res))
    else:
        print(render(res, a.trace))
    return 0


if __name__ == "__main__":
    sys.exit(main())
