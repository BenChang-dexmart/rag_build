# agy task: write eval/graph1/dev_g4.jsonl (~30 visible dev questions for Graph-R)

Read docs/MILESTONES.md section "Graph-R" and eval/graph1/dev_g3.jsonl (copy its field format exactly). Manuals: corpus_v3/<doc_id>.md with <doc_id>.md.pagemap.json for pages.
Write ~30 customer-style questions (zh 20, en 10), ~6 per class: (1) parameter depends on / combines with another parameter or bit field; (2) which parameter assigns or configures an I/O signal function; (3) symptom described without a code ("motor does not turn", 「通電沒反應」) → possible alarms / checks; (4) which models of a family a fact applies to / which models have a feature; (5) protocol object ↔ drive parameter mapping (e.g. object index vs parameter number). Spread over at least 8 manuals and several product families.
Each question: gold doc_id, page(s), gold quote copied verbatim from that page, expected answer. Every quote must be found on its page (check by program: strip whitespace and compare). Do not copy questions from eval/ files; never read /data/*-sealed or eval/reason1/sheet_dev.jsonl.
Final message: count per class, per language, manuals used, quote-check failures (must be 0).
