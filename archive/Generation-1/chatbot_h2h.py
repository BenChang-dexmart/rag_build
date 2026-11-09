"""Generation-1 item 23 (MILESTONES): chat-bot head-to-head, the operator's side (H-4). claude_2 never runs it and never
holds the key. Dev questions only (547; sending approved 2026-10-28, PIPELINE fixed rule 7 exception); nothing else is sent.

Step 1 (D5; sends no question): list the chat-bot's Gemini File Search stores and their document names.
  GEMINI_API_KEY=... python3 chatbot_h2h.py list-store [--store fileSearchStores/xxx]
    -> eval/results/H2H_store_listing.json (store and document display names only) and whether the PJI and CANopen / MIT
       documents are there. If they are not, the head-to-head is "not run (documents missing)" and the stage goes on.
Step 2 (only after step 1 shows the documents): send every dev question once, as ../chat-bot's GeminiService.ask does
(generate_content with the File Search tool over the store), resumable.
  GEMINI_API_KEY=... python3 chatbot_h2h.py send --store fileSearchStores/xxx --model gemini-3.5-flash
    -> eval/results/H2H_chatbot_raw.jsonl {"id", "answer", "sources", "model", "seconds"} (dev ids only)
Needs `pip install google-genai` (the chat-bot's SDK). Prints counts and document names only, never question text.
Judging and scoring (item 13 judges, blind, citations stripped; McNemar) are gen1.py's.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LISTING = ROOT / "eval" / "results" / "H2H_store_listing.json"
RAW = ROOT / "eval" / "results" / "H2H_chatbot_raw.jsonl"
NEEDED = {  # D5: the documents the head-to-head needs (name patterns on display names; any one pattern per document)
    "pji57": r"pji\s*-?57|omj1", "pji78": r"pji\s*-?78|oms1", "pji106": r"pji\s*-?106|oms2", "canopen": r"canopen", "mit": r"\bmit\b",
}


def _client():
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise SystemExit("set GEMINI_API_KEY in your own shell (the key is never written to a file or the repo)")
    from google import genai
    return genai.Client(api_key=key)


def coverage(names: list[str]) -> dict:
    """Which needed documents appear among the store's document names."""
    low = [n.lower() for n in names]
    found = {k: any(re.search(p, n) for n in low) for k, p in NEEDED.items()}
    return {"found": found, "documents_ok": all(found.values()), "missing": sorted(k for k, v in found.items() if not v)}


def list_store(store: str | None) -> dict:
    c = _client()
    stores = [store] if store else [s.name for s in c.file_search_stores.list()]
    out = {"date": time.strftime("%Y-%m-%d"), "stores": {}}
    names = []
    for s in stores:
        docs = [d.display_name or d.name for d in c.file_search_stores.documents.list(parent=s)]
        out["stores"][s] = sorted(docs)
        names += docs
    out |= coverage(names)
    LISTING.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", "utf-8")
    print(json.dumps({k: out[k] for k in ("documents_ok", "missing")} | {"stores": {k: len(v) for k, v in out["stores"].items()}}))
    return out


def dev_questions() -> dict[str, str]:
    import llm1
    return {q["id"]: q["question"] for qs in llm1.dev_sets().values() for q in qs}


def precondition(listing: Path = LISTING) -> None:
    if not listing.exists():
        raise SystemExit("run list-store first (D5): the head-to-head needs the store listing")
    lst = json.loads(listing.read_text("utf-8"))
    if not lst.get("documents_ok"):
        raise SystemExit(f"head-to-head not run (documents missing: {lst.get('missing')})")


def send(store: str, model: str, limit: int | None = None) -> dict:
    precondition()
    from google.genai import types
    c = _client()
    qs = dev_questions()
    done = {json.loads(x)["id"] for x in RAW.read_text("utf-8").splitlines() if x.strip()} if RAW.exists() else set()
    todo = [i for i in sorted(qs) if i not in done][:limit]
    cfg = types.GenerateContentConfig(tools=[types.Tool(file_search=types.FileSearch(file_search_store_names=[store]))])
    n = fail = 0
    for i in todo:
        t = time.time()
        try:
            r = c.models.generate_content(model=model, contents=qs[i], config=cfg)
        except Exception:  # counted; the message may echo the question, so it is not printed
            fail += 1
            continue
        src = []
        for cand in r.candidates or []:
            gm = getattr(cand, "grounding_metadata", None)
            for ch in getattr(gm, "grounding_chunks", None) or []:
                rc = getattr(ch, "retrieved_context", None)
                if rc is not None:
                    src.append(getattr(rc, "title", None) or getattr(rc, "uri", None))
        with RAW.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"id": i, "answer": r.text or "", "sources": src, "model": model, "seconds": round(time.time() - t, 2)},
                               ensure_ascii=False) + "\n")
        n += 1
    st = {"sent": n, "failures": fail, "stored": len(done) + n, "expected": len(qs)}
    print(json.dumps(st))
    return st


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("list-store", "send"))
    ap.add_argument("--store")
    ap.add_argument("--model", default="gemini-3.5-flash")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    if a.cmd == "list-store":
        list_store(a.store)
    else:
        if not a.store:
            ap.error("send needs --store")
        send(a.store, a.model, a.limit)
    return 0


if __name__ == "__main__":
    sys.exit(main())
