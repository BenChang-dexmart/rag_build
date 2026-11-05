# Codex task: protocol families — exclude from counting only, not from the retrieval pool

Role: developer. No git commit. Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl.
Reviewer finding on your uncommitted reason.py change: `_all_product_ids` (~786) now drops canopen/cia402/omx from the retrieval pool used by `_retrieve_all_products`, so product-manual passages fill the top 5 and a protocol question gets inferred as products. CPU probe (DemoEngine cpu, DEXRAG_MVP=3): 「控制字 0x6040 要寫什麼才能啟動」 top5 was [cia402, canopen, canopen, cia402, canopen]; after your change [lc1, dev, bvp, dev, lc1] -> answers labelled LC1 and DEV.
PM decision: `_all_product_ids` returns all families again (retrieval pool unchanged); keep the exclusion only in `_products_from_passages` counting (protocol passages count toward nobody). Expected: 0x6040 -> [] -> clarify; Heartbeat -> report what it gives.
Add a test: top5 dominated by protocol passages -> no inferred product -> clarify. Done: `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py` passes. Final message: diff summary, both probes before/after (CPU DemoEngine), tests.
