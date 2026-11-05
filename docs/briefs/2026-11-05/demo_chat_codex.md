# Step 0 (do first): follow-up resolution — last reviewer findings (demo/server.py ~414-421, index.html ~400-412)
(a) After an inferred-family answer (state.inferred=True), join "<turn> <pending>" ONLY when the turn is a product name plus filler (reuse mvp_answer's _FILLER idea; e.g. "M1", "我用的是 M1", "是 RMS1 的"). A new full question like "M1 的 CAN 鮑率怎麼設？" is a new question: clear pending, do not join.
(b) After a clarify (state.inferred=False, or the page's own clarify pending), always join the reply with the pending question, whatever it says (HEAD behaviour), e.g. "交流那台".
Tests for both with real named_products. Then do the chat page below (the chat page must keep these semantics).

# Codex task: DEMO page as a chat window (multi-turn feel)

Role: developer. No git commit. Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl. Files: demo/static/index.html (main), demo/server.py only if needed. Start from the current working tree (includes the uncommitted follow-up-correction change from noproduct_followup_codex.md — keep its behaviour).
Operator 2026-11-05: 「這是我想要的 DEMO版本」 — the DEMO should feel like a chat box, not "question box + answer panel on the right". DEMO is 11/9 for managers (docs/MILESTONES.md, memory: live Q&A on AWS GPU).
Do:
1. Layout: one conversation column. Customer turns right-aligned bubbles, assistant turns left-aligned bubbles; input box fixed at the bottom (Enter sends, Shift+Enter newline; keep the 500-char limit). Auto-scroll to the newest turn. "新對話" button clears the conversation and pending state. Prepared example questions (GET /questions) shown as clickable chips above the input when the conversation is empty (and collapsible afterwards).
2. Assistant bubble: reply text; status shown as a small tag (回答／反問／查無資料 etc., reuse current status labels and colors); citations listed under the reply (doc, page) with quotes expandable per bubble (reuse the current claims/quotes rendering and the show-quotes toggle).
3. Follow-up: the existing pending logic becomes natural conversation — after a clarify or an inferred-family answer, the next customer turn that names a product is sent as "<turn> <pending question>" (current resolve behaviour), but the bubble shows only what the customer typed. A short hint line under the assistant bubble when pending is set (current followup text). A turn without a product clears pending.
4. Loading state: a typing indicator bubble while /ask runs; disable send while waiting; show errors as an assistant bubble.
5. Keep the /ask request/response contract unchanged; no new backend features. Keep current colors/fonts; mobile width works (16px gutter, no horizontal scroll); light and dark if the current page supports them.
6. Default path: server behaviour unchanged; only the page changes.
Check: start the demo locally if possible in replay/fake mode (see demo/ and demo_up.sh for how tests or replay run without a GPU — e.g. ReplayLLM in demo/server.py) and exercise: one question, a clarify then "DEV", new conversation. Report how you checked. Done: existing tests pass (`DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py` and any demo tests). Final message: what changed, how checked, screenshot path if you took one.

## Added 2026-11-05 (operator): mode switch in the input box — 一般／思考
Operator: 「我想要再輸入框做類似模式切換（一般/思考）… 思考比較偏向推論 一般就是日常查資料」.
- UI: a two-state toggle next to the input (一般 default, 思考). The chosen mode is remembered for the conversation (localStorage wrapped in try/catch is fine) and shown as a small tag on each assistant bubble.
- /ask request gets an optional `mode` field: absent or "general" → exactly today's default path (byte-identical response); "think" → the reasoning path used by DEXRAG_REASON=1 with Graph-2 premises (reason.ask_live with DEXRAG_GRAPH2 behaviour), per request, without needing env flags. Load the reason/graph machinery lazily on the first think request (or at start if cheap); thread-safe with the existing engine lock.
- DEXRAG_REASON=1 env keeps working as now (forces think for all requests) so the measured GPU runs are unchanged.
- Follow-up pending state applies in both modes (only think mode produces inferred-family answers).
Tests: mode absent / general gives the same response as before; think routes to ask_live (fake engine); env DEXRAG_REASON=1 unchanged.
