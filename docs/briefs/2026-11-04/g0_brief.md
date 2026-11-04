# agy task: Graph-1 G0 coverage audit (read-only except one output file)

Repo /data/Dexmart/rag. Spec: docs/MILESTONES.md section "## Graph-1" item 1. Never read /data/*-sealed or eval/reason1/sheet_dev.jsonl.

Inputs:
- eval/reason1/ai_dev.jsonl — dev questions with gold quotes (doc_id, page).
- The 12 reasoning questions whose gold page live retrieval missed: rd-001, rd-002, rd-003, rd-005, rd-006, rd-008, rd-012, rd-016, rd-018, rd-019, rd-025, rd-026.
- corpus_v3/<doc_id>.md (cleaned manual text; `<doc>.md.pagemap.json` maps lines to PDF pages).
- index/lookup_v3.jsonl — Lookup-2 records (identifier-keyed table rows: parameter numbers, hex addresses, codes) with doc_id and page.

Task A (per question, the 12 above): which entity in the question would lead to the gold page (model code, alarm code, LED blink count, parameter number, I/O signal name, stop mode, protocol term)? Is the gold page a table/section keyed by that entity? Does lookup_v3 already have a record for it on the gold page? Verdict: `reachable_by_entity` true/false, and how (lookup_v3 existing / needs new alarm-table edge / needs new I/O or protocol edge / not entity-shaped).

Task B (per corpus_v3 document, 27 docs): count tables or sections of each kind — alarm/fault (code or LED blink → cause → remedy), parameter, I/O signal, protection condition, protocol behaviour (exception codes, broadcast, response rules) — with page lists.

Write /data/Dexmart/rag/eval/graph1/g0_audit.json:
{"questions":[{"id","entity","entity_kind","gold_doc","gold_page","gold_is_entity_keyed":bool,"lookup_v3_hit":bool,"reachable_by_entity":bool,"needs":"lookup_v3|alarm_edge|io_edge|protocol_edge|protection_edge|none","note"}],
 "documents":[{"doc_id","alarm":[pages],"parameter":[pages],"io":[pages],"protection":[pages],"protocol":[pages]}],
 "summary":{"reachable":n,"of":12,"by_need":{...}}}
Create the directory if missing. Write nothing else. Final message: the summary.
