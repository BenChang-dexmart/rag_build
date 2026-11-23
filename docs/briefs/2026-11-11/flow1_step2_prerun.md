# Flow-1 step 2 — two changes before the GPU verification (2026-11-11)

Work in the git worktree `/data/Dexmart/rag-flow1` (branch `flow1`), never in `/data/Dexmart/rag`. Spec: `docs/MILESTONES.md`, section `## Flow-1`, step 2 items 13 and 18 with their 「Fable 11-11」 amendments; the reasons are in `reviews/2026-11-11-fable-Flow1-step2.md` (evidence 7 and 「下一步」 1–2). Read `flow.py`, `test_flow.py` and `eval/flow1/matrix.py` (`Runner.step`, `Runner.run`, `summary`) first.

## Change 1 — `flow.fixed` never replaces an answered fact reply (item 13)

Today, when the fact route answered and the controller says `ask_product` or `handoff`, `flow.fixed` returns the ask-back or the hand-off wording alone and the verified answer is lost. Required:
- fact status `answer` + `ask_product` → the fact reply as it is (same as finish).
- fact status `answer` + `handoff` → the fact reply with one line appended, the way `business` appends the sales line. The line is a new constant in `flow.py`:
  - zh: `這部分需要工程部確認，建議轉給工程部。`
  - en: `This part needs confirmation from our engineering team.`
  (language by `mvp4.lang(question)`, as the other wordings).
- fact status not `answer`: unchanged (ask_product → the clarify wording unless the fact reply is already a clarify, which is kept with its `state`; handoff → the abstain wording unless already an abstain).
- `reply["flow"]["next"]` still records what the controller chose.
Tests in `test_flow.py`: both cases keep `status == "answer"` and every claim; the existing test `test_ask_product_and_handoff_use_the_fact_routes_wordings` asserts the old behaviour on an answered fact and must be rewritten (use `ABSTAIN` / `CLARIFY` facts for the wording cases).

## Change 2 — the measurement runs the fact route once per question (item 18)

`eval/flow1/matrix.py --flow` runs step `flow` (v1, `engine.ask(question)`) and step `flow2` (v2) for every question; `flow2` calls the fact route again. Required:
- `flow.py`: split the choice from the run so a caller can supply what it already has, without changing what `flow.ask(engine, question)` does when called as today:
  - `flow.choose(engine, question, fact, v2=False) -> dict` — the controller call plus (v2) the `alarm_lookup` rule; returns `{"next", "reason", ...}`.
  - `flow.ask(engine, question, v2=False, fact=None, ctl=None)` — uses the given fact reply and choice when passed, else computes them as now.
- `matrix.py` step `flow`: record the fact reply of that question in the row (`"fact": {...}` beside `"reply"`), captured by wrapping `engine._ask_fact` from outside for the duration of the step (eval-only; restore it in a `finally`; if the fact route is called more than once in the step — a further step calls `engine._ask_fact` itself — keep the first call's reply, which is the one the controller saw).
- `matrix.py` step `flow2`: take the stored fact reply of the `flow` row of the same question (a `flow2` step whose `flow` row is missing is not run and is listed in `not_run`); call `flow.choose(..., v2=True)`; when its `next` equals the v1 row's `reply["flow"]["next"]`, write the row with the v1 reply (its `flow` replaced by v2's choice and reason) and `"same_as_flow": true`, running no further step; otherwise call `flow.ask(engine, question, v2=True, fact=<stored>, ctl=<v2 choice>)`.
- The row of `flow` and `flow2` keeps `wall_s` and `llm_calls` as measured for that step (a `flow2` row therefore shows only what v2 added).
Tests in `eval/flow1/test_flow1.py` (class `TestRunner` has `test_step2_flow_only_runs_both_controller_versions_and_nothing_else`; extend or replace it): the fact route runs once per question over both steps; a `flow2` choice equal to v1 runs no further step and is marked; a different choice runs `flow.ask` with the stored fact and v2's choice; a missing `flow` row leaves `flow2` not run.

## Rules
- Edit only `flow.py`, `test_flow.py`, `eval/flow1/matrix.py`, `eval/flow1/test_flow1.py`. No prompt file, no `reason.py`, `mvp4.py`, `demo/`, `deploy/`.
- Every change has a test that fails when the change is reverted.
- Run tests from the worktree with `DEXRAG_MVP=3 /data/Dexmart/rag/.venv/bin/python -m unittest test_flow` and `DEXRAG_MVP=3 /data/Dexmart/rag/.venv/bin/python -m unittest discover -s eval/flow1 -p 'test_*.py'` (both light; today 15 and 50 tests pass). The machine has about 6 GB of RAM: never load a real model or the real engine.
- Use literal paths in shell commands (a command guard rejects program names or paths built from shell variables). git: stage explicit paths only; commit on branch `flow1` with `-c user.name=claude_2 -c user.email=claude_2@dexmart.com.tw`; end the commit message with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`; no push.

## Report (under 200 words)
What changed per file; tests added and totals; anything in the code that did not match this brief.
