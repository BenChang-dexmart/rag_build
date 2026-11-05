# Codex task: last reviewer finding on chat/mode (demo/server.py, demo/test_demo.py only)
Role: developer. No git commit. Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl. Do not touch graph_r2.py / test_graph_r2.py / eval/graph1/parts_r2 / reason.py.

Review: reviews/2026-11-05-demo-chat.md (🟡 item 1).
1. demo/server.py env branch (DEXRAG_REASON=1): restore HEAD call exactly `reason.ask_live(self, question)` — no thinking/graph2 kwargs.
2. think-mode branch: pass only `graph2_enabled=True`; do NOT pass `thinking=` (so reason.ask_live reads DEXRAG_REASON_THINK, default off, and the checker keeps thinking=True as measured in gpu_reason1.sh).
3. Update demo/test_demo.py assertions at ~258, 268, 361, 369 that check `thinking=` so they assert thinking is not passed.
Check: `cd demo && DEXRAG_MVP=3 python3 -m pytest -q test_demo.py` (HTTP tests may fail in sandbox on socket bind; run the non-HTTP ones) and `git diff --check`. Report the diff of server.py hunks touched.
