# Codex task: two review findings (reviews/2026-11-05-Graph1-item5-acceptance.md)

Role: developer. No git commit. Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl.

1. reason.py `_prefer_graph_premise_citations` (~855) reads premise `page`, but ask_live builds chain claims with `pages`/`cite` (~1142-1144) so it is a no-op on the live path. Make it read the shape ask_live actually builds; change the test (test_reason1.py ~816) to use that real shape. Verify with a real `graph1.chain('EV 驅動器 ALM 燈閃 3 下的原因與檢查',['ev'])` built like ask_live.
2. No-product inference candidates (`_all_product_ids` ~786 / `_products_from_passages`) include protocol families canopen, cia402 (and omx if present). Exclude non-product families from inference (they must never become the inferred product or a 「以下依 X 系列手冊」 scope line). Probe: 「Heartbeat 時間怎麼設定」, 「控制字 0x6040 要寫什麼才能啟動」 — report before/after families. Keep protocol rule routes unchanged.
Default DEMO path unchanged. Done: `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py` passes. Final message: per finding what changed, probes, tests.
