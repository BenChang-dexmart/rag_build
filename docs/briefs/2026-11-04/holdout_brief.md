# agy task: Graph-1 sealed acceptance set (write only the files named below)

Repo /data/Dexmart/rag. Spec: docs/MILESTONES.md "## Graph-1" item 5. This set is SEALED from claude_2: claude_2 will only count lines and ids. Do not print question text in your final message.
Never read /data/*-sealed or eval/reason1/sheet_dev.jsonl. Do not read eval/reason1/ai_dev.jsonl questions (avoid copying them); you may read its format from the first line only.

Write 30 new customer-style troubleshooting questions grounded in corpus_v3 manuals (corpus_v3/<doc_id>.md; page via <doc>.md.pagemap.json; check the PDF page image if unsure). Mix:
- 10 alarm / LED-blink scenarios, 6 I/O signal or stop-mode behaviour, 5 protection trigger conditions, 6 protocol behaviour (Modbus/RS-485/CANopen/MIT), 3 parameter interplay.
- Spread over at least 7 different products/documents; about 20 Traditional Chinese, 10 English; scenario style (site symptom, what to check), like a field engineer would ask; some name the model code, some only the series.
- Each must be answerable from 1–2 manual pages.

Each line in /data/Dexmart/rag/eval/graph1/holdout_g1.jsonl:
{"id":"g1h-001","type":"reasoning","lang":"zh|en","question":...,"expected":"<one-sentence expected answer>","gold":[{"doc_id":...,"page":n,"quote":"<verbatim text from that page>"}],"entity_kind":"alarm|io|protection|protocol|parameter"}
Verify every quote is verbatim on that page. Final message: only the count per entity_kind and per language, and the file path.
