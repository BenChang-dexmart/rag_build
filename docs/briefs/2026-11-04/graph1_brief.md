# Codex task: Graph-1 items 2–4 (build + query + Reason-1 hook)

**Role: implementing developer (same as Reason-1 rounds). Edit/create files directly, run tests, write the report. No git commit (claude_2 commits). Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl, or eval/graph1/holdout* (a sealed set being written by another agent).**

Spec: docs/MILESTONES.md "## Graph-1" (read it fully). G0 audit: eval/graph1/g0_audit.json (which pages hold alarm / I/O / protection / protocol tables per document; the 12 target misses and their gold pages).
Reuse, do not re-implement: spec_v3.py (`why_bad`, quote-on-page check via `mvp4.has`), lookup_v3.py / index/lookup_v3.jsonl (parameters and addresses), mvp_index.py (corpus_v3 chunks/pages), reason.py (`retrieve_reasoning`, `evidence`, `resolve_products`).

## Build (item 2)
- Draft edges as JSONL parts in `eval/graph1/parts/<doc_id>.jsonl` (tracked, like eval/reason1/spec_parts). You draft them yourself by reading corpus_v3/<doc>.md tables on the G0 pages: alarm/fault tables (code and/or LED blink pattern → name → cause → remedy/check), I/O signal tables (signal → function → states, e.g. EBRAKE, STOP MODE), protection conditions (trigger condition, time), protocol behaviour (broadcast → no reply, exception codes 01h/02h/03h meaning, MIT-mode gains). Cover at least every document that has such tables in G0; start with M1, DEV, BVP, EV, OMX/OMS, LC1, then the rest as time allows. Record field per edge: {"src":{"kind","key","product"}, "rel", "dst":{"kind","key"}, "text", "doc_id", "page", "quote"}. `quote` must be verbatim from that page.
- `graph1.py --build` reads parts, drops any edge whose quote is not on its page (reuse the spec_v3 check), writes index/graph1.jsonl, prints kept/dropped counts per document. Deterministic.
- Normalise keys: blink counts (「閃 5 下」「閃爍5次」「flashes five times」→ blink:5), alarm codes (「2 號」「AL-02」「alarm 2」→ alarm:2), parameter numbers via lookup_v3 format, signal names case/space/hyphen-insensitive (STOP MODE = STOP-MODE).

## Query (item 3)
- `graph1.link(question, products)`: rules only (regex + key normalisation + product resolution via reason.resolve_products), no LLM. Returns matched nodes.
- `graph1.pages(question, products, hops=2)` → list of (doc_id, page, edge text) restricted to routed products' documents.

## Reason-1 hook
- In reason.py, when DEXRAG_GRAPH=1 (default off; DEMO default path must not change), add the graph pages' chunks to the reasoning evidence (`manual`) before the reasoning step, de-duplicated, capped (e.g. 4 extra passages). Fact route unchanged.

## Tests / check
- test_graph1.py: key normalisation cases above; build drops a fake bad quote; link() finds blink:5 for M1 in rd-001-style text; pages() for each of the 12 G0 questions returns its gold (doc, page) — this is a CPU-only check against index/graph1.jsonl, report how many of 12.
- `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py` passes.

## Report
/data/tmp/claude-1000/-data-Dexmart-rag/db5f6176-db32-48f9-b137-b96ef6262211/work/graph1_report.md: edges kept/dropped per document, 12-question offline page hit, what is not covered yet.
