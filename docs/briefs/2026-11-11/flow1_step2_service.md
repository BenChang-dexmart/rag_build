# Flow-1 step 2 — service side of the single entry (2026-11-11)

Work in the git worktree `/data/Dexmart/rag-flow1` (branch `flow1`), never in `/data/Dexmart/rag` (master; a GPU session is being verified from it). Spec: `docs/MILESTONES.md`, section `## Flow-1`, step 2 item 7. The engine side is done and committed (6bf8cbf): `DemoEngine.ask(question)` with no mode runs `flow.ask` (fact route → one controller call → at most one further step); `mode="general"` and `mode="think"` force a path; any other mode raises `ValueError`. The reply of the flow carries `reply["flow"] = {"next": <choice>, "reason": <text>}` and, when a further step ran, `reply["fact"]`.

## What to change (these four files and their tests; nothing else)

1. `deploy/config.py` — `T48["budget_s"]` gets `"auto": 240` (the controller may escalate, so the single entry has the think budget); `t48_conf` refuses a release without a positive budget for any of `general`, `think`, `auto`.
2. `deploy/app.py` `handle_t48` — a request without `mode` is `"auto"` (was `"general"`); accepted modes are `auto`, `general`, `think` (the two explicit ones stay as evaluation switches); `mode_log` follows the same list; the budget is `budget_s[mode]`. The request record gets one new field `flow` (`None` unless the reply carries it; then the reply's `flow` object, which is `{"next", "reason"}`), and `T48_SCHEMA` becomes 3. `flow.reason` is model-written text about the question: treat it as a text field wherever the record's text fields are listed for redaction (see `deploy/redact.py` and the comment "Text fields (redactable whole)") so a redaction removes it too.
3. `deploy/worker.py` `T48Pipeline.run_request` — mode `auto` calls `self.engine.ask(q, None)`; `general` / `think` as today; a missing mode stays `general` (the worker's own default; the web always sends one).
4. `demo/static/index.html` — remove the 一般／思考 switch (markup, its CSS, its JS state and localStorage use). The page sends no `mode`. While waiting, the label is 「正在查閱手冊」 with the hint 「（複雜問題可能需要 1–2 分鐘）」. The tag that used to read 「思考模式」 is shown only on a reply whose `flow.next` is `selection`, `sizing` or `diagnosis`, and reads 「已進一步分析」. Keep everything else on the page as it is (layout decided 2026-11-08).

## Rules
- Do not edit `flow.py`, `reason.py`, `mvp4.py`, `demo/server.py`, `retrieve.py` or any prompt. Do not touch `gpu_prod1.py`, `gpu_prod1.sh`, `prod1_*.sh` or `deploy/install/`.
- Every change has a test that fails when the change is reverted. Tests live in `deploy/tests/` (`test_t48.py` covers the t48 web path with the stub engine `deploy/tests/engine_t48.py`; extend the stub only as far as needed: no-mode call returns a reply with a `flow` field).
- Run tests with `/data/Dexmart/rag/deploy/.venv/bin/python -m unittest deploy.tests.test_t48 deploy.tests.test_app` from the worktree, with `DEXRAG_TEST_TMP=/data/tmp/dx`. The machine has about 6 GB of RAM: run one test process at a time and never load the real engine or a model.
- Existing tests that assert the old default (`absent = general`) or the toggle are updated to the new behaviour; say which ones in the report.
- git: stage explicit paths only (never `git add .` / `-A`); commit on branch `flow1` with `-c user.name=claude_2 -c user.email=claude_2@dexmart.com.tw`; no push.

## Report (under 200 words)
Files changed; tests added and the count that pass; which existing tests changed and why; anything in the four files that did not match this brief.
