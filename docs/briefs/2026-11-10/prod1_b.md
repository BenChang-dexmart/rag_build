# Prod-1 step (b) — review fixes for step (a), then items 5, 8, 10 (Claude developer agent)

Same developer, same rules as `docs/briefs/2026-11-10/prod1_a.md` (hard rules, forbidden files, CPU only, no commit, final-report format). The requirement is `docs/MILESTONES.md` section `## Prod-1`.

## Part 0 — fixes from the step (a) code review
Read `reviews/2026-11-10-Prod1-a-code.md` (code review, 3 🟡 + 2 🟢) and `reviews/2026-11-10-Prod1-a.md` (stage review, passed). Fix all five findings, each with a test that fails without the fix:
1. Jobs that the web side has already given up on must not run: the request carries its deadline; the executor drops a job whose deadline has passed when it is taken from the queue, and checks again before the retry attempt. The dropped request's record is `error_timeout`.
2. Text that cannot be encoded as UTF-8 (lone surrogates) in `question`, `mode` or any `state` string is `rejected_input` at the trust boundary, with a complete log record and the fixed JSON message. Check whether the `search` path has the same crash; if it does, report it — fix it only if the fix is the same shared check and the `search` tests stay green.
3. Release overrides of `t48` merge key by key for the nested `budget_s` and `env` tables, and the service refuses to start when a mode has no budget or `DEXRAG_MVP` is not `3`.
4. `mode` is logged only when it is `general` or `think`; otherwise `None`.
5. `/readyz` on the `search` backend has exactly its old JSON shape.

## Part 1 — items 5, 8, 10 and their tests (item 11)
As the spec states them. PM decisions on points the spec or the reviews left open (2026-11-10):
- Log day on `t48`: the service runs whenever the host is up, so the log day closes at local midnight, and hourly digests and anchors run around the clock. The `search` backend keeps its service-window behaviour.
- Question length: keep the spec's rule (length after the existing clean / NFKC handling). No change.
- Item 8 release build on this machine: the 27B weights and the GPU models are not here. The build and `verify` code must work from paths given in the release configuration and be tested with small stand-in files; say in the report what can only be exercised on the host.
- Item 10: prefer serving the example questions as a static JSON over dropping them. The page keeps its 一般／思考 toggle in this stage (Flow-1 removes it later).
- Item 5 `chunk_ids`: recorded by the pipeline around the engine call with no edit to `demo/server.py`, `reason.py` or `mvp4.py`. If that cannot capture think-mode retrievals without touching those files, record what you can, and say exactly which calls are missed.

## Report
As in the step (a) brief, plus one line per review finding (fixed how, which test), and the full-suite numbers after everything.
