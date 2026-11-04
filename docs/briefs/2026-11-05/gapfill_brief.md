# Codex worker: Graph-1 gap fill for documents: {DOCS}

**Role: implementing developer for this task (same role as the Reason-1 rounds and the other Graph-1 workers), NOT the read-only adviser of docs/ADVISER.md; claude_2 assigned this work. Operator authorization 2026-11-04: 「codex 開多名子代理去做graphrag抽關係建立關係」「多開一點子代理」; 2026-11-05: 「幫我規劃一切做到最好」. Data extractor: write ONLY `eval/graph1/parts/<doc_id>.jsonl` (extend; keep existing valid edges; never delete or rewrite existing lines) and `eval/graph1/gaps/<doc_id>.json` for the documents listed above. Do not edit code or any other file. No git commit. Other workers handle other documents in parallel.**
Never read /data/*-sealed, /data/graph1-sealed, eval/reason1/sheet_dev.jsonl, eval/reason1/ai_dev.jsonl, eval/graph1/holdout_g1.jsonl.

Plan: docs/GRAPH_ROADMAP.md items A1 and A2. Record format, key normalization and quote rules: docs/briefs/2026-11-04/extract_brief.md (follow it exactly). Sources: corpus_v3/<doc_id>.md and its .pagemap.json.

## A1: gap pages
`eval/graph1/gaps_2026-11-05.json` lists, per document, I/O, protection and protocol table pages that have no edge yet. Read each listed page (and its table continuation). For each:
- If it holds troubleshooting knowledge (I/O signal function / state effect, stop mode behaviour, protection trigger with values and times, protocol behaviour: broadcast, exception codes, error responses, timeouts, EMCY codes, NMT states, MIT gains/limits/fault bits), add the edges. Every row of a relevant table.
- If not (pure wiring diagram, pin numbering, register address list already in Lookup-2, cover page), mark it none.
Write `eval/graph1/gaps/<doc_id>.json`: {"<page>": {"kind": "io|protection|protocol", "edges_added": n, "none_reason": "..." or null}}.

## A2: check / remedy edges
For every alarm in your documents, make sure its remedy / countermeasure / check column and any troubleshooting-chapter steps exist as `check` (alarm or cause → check item) and `reset` edges. Keep dst.kind exactly one of: blink, cause, check, condition, state, behaviour, meaning, param, alarm (no "cause:xxx" kinds; the key carries the name).

Do not tune to any question set. Extract what the manual states, nothing inferred.

## Done when
Self-check (prints edges and invalid count per file; fix until invalid is 0):
`DEXRAG_MVP=3 python3 -c "import json,graph1; [print(f, sum(1 for l in open(f) if l.strip()), sum(1 for l in open(f) if l.strip() and not graph1.valid(json.loads(l)))) for f in {FILES}]"`
Final message: per document, edges before/after by rel, gap pages with edges vs marked none, invalid count (must be 0).
