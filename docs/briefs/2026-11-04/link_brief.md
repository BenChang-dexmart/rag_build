# Codex task: Graph-1 generic entity linking (graph1.py only)

**Role: implementing developer. Edit graph1.py and test_graph1.py only (another worker edits reason.py in parallel; do not touch it; seven other workers are writing eval/graph1/parts/*.jsonl right now — do not edit parts). No git commit.** Never read /data/*-sealed, /data/graph1-sealed, eval/reason1/sheet_dev.jsonl.

Spec: docs/MILESTONES.md "## Graph-1" item 3. Current graph1.py `normalize`/`link` hardcode the 12 dev questions' terms (EBRAKE, STOP MODE, MIT-mode, broadcast, 02h). Replace with generic, data-driven linking:
- Parts records now carry `src.key` normalized as alarm:<n>, blink:<n|pattern>, signal:<UPPER>, param:<lookup_v3 form>, protocol:<kebab>, protection:<kebab>, plus `aliases` (customer phrasings). Build an index at load: every src key and every alias (normalized: case, width (全形/半形), spaces, hyphens) → node.
- link(question, products): (a) rule extractors for numeric families — blink counts (閃 5 下/閃爍五次/flashes five times/5 blinks), alarm codes (AL-05, 5 號, alarm 5, 錯誤碼 5, E05 where the doc uses it), parameter numbers via lookup_v3.keys, hex exception/EMCY codes (02h, 0x02, 2310h); (b) alias / signal-name matching from the index (longest match first, word-boundary for Latin). Restrict to routed products when given. No LLM.
- pages(): 1–2 hops as now, ranked: direct src match first, then its neighbours; dedupe (doc,page).
- Keep the CLI and `--build` output format. Keep DEXRAG_GRAPH behaviour.
Tests (test_graph1.py, synthetic records, independent of current parts): Chinese numerals (閃五下), full-width digits (５號), English words, hex forms, alias matching, product restriction, no hardcoded question terms left in graph1.py (assert the strings 'EBRAKE' and 'broadcast' do not appear in graph1.py source outside comments). `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py` passes.
Report: /data/tmp/claude-1000/-data-Dexmart-rag/db5f6176-db32-48f9-b137-b96ef6262211/work/link_report.md
