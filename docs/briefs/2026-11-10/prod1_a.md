# Prod-1 step (a) — test baseline, then the `t48` backend on CPU (Claude developer agent)

You are the developer for step (a) of stage Prod-1 in /data/Dexmart/rag (branch master). You write code and tests. You do not grade your own work: a separate reviewer reads it afterwards.

## Read first
1. `CLAUDE.md` (project rules), then `docs/MILESTONES.md` section `## Prod-1` (search the heading; it runs to `## Planned order`). The spec is the requirement. Lines marked 「Fable 11-10」 are corrections from a code-reading challenge and are binding.
2. `reviews/2026-11-10-fable-Prod1.md` for the evidence behind those corrections.
3. `deploy/README.md`, then the code you will touch: `deploy/app.py`, `deploy/worker.py`, `deploy/config.py`, `deploy/inputs.py`, `deploy/release.py`, `deploy/tests/helpers.py`, `demo/server.py` (the engine and `resolve_followup_question`), `demo/test_demo.py`, `demo/parity.py`.

## Scope of step (a)
Spec items 1, 2, 3, 4, 6, 7, and the part of item 11 that tests them. Items 5 (log schema 2), 8 (release pins), 9 (install, GPU), 10 (page) are later steps: do not start them, but do not block them either (for example, keep the place where the log record is built easy to extend). Where item 2 or 6 needs a value that item 8 will later pin in the release (backend, budgets, queue depth, the engine's environment values), read it from the existing config / release objects with a default, so step (b) only has to pin it.

## Order of work
0. Test baseline first, before any product change. `deploy/tests/helpers.py` hard-codes `TMP_BASE`; let an environment variable override it (keep the current default). Run `deploy/.venv/bin/python -m unittest discover -s deploy/tests -t .` and `python3 -m unittest demo.test_demo`. Expected: Deploy-1 baseline 85 pass / 4 skip, DEMO 22 OK (1 skipped). The stray empty `/data/tmp/.git` that made the state-root check refuse was removed today. If the baseline is not reached, stop and report what fails and why; do not paper over it.
1. Items 1–4, 6, 7 as the spec states them.
2. Tests (item 11) for those items, in `deploy/tests`, unittest style like the existing ones.

## Hard rules
- Answers do not change. No edit to `mvp4.py`, `reason.py`, `mvp3_gpu.py`, `llm1_host.py`, `retrieve.py`, `embed.py`, `gpu.py`, `mvp_index.py`, prompts, or anything under `index*/`, `corpus_v3/`, `eval/`. `demo/server.py` may change only for item 1 (re-export, no behaviour change). `eval/complete1/` belongs to another task: never touch or stage it.
- The `search` backend code path stays as it is and its tests pass unchanged. `t48` is added beside it.
- The web process must not import torch or the engine (spec item 2); the engine lives in the worker.
- Reuse what the shell already has (queue, statuses, `MSG` table, rate limiter, session and CSRF checks). No new dependency. No new abstraction with one implementation beyond the backend switch itself. Shortest diff that meets the spec.
- CPU only. No GPU, AWS, ssh, or network command. Do not read anything under `/data/*-sealed`. Do not commit; leave the work tree for review.
- The web process runs in `deploy/.venv` (no torch). The engine needs the interpreter the DEMO uses (`python3 -m unittest demo.test_demo` works with system `python3`; `/data/Dexmart/rag/.venv` also exists). Tests that need the engine may skip with a clear reason when it is not importable in the running interpreter, but then say in your report which command runs them and run it.
- Path equivalence (item 11): for every dev150 question, the LLM request captured by wrapping `engine.call_llm` is the same (sha256 of messages plus the fixed payload fields) through `/api/ask` as through `demo/server.py` `/ask`, and with the replay LLM the reply JSON is equal field by field. Think mode: 10 dev_g3 questions through a recording stub HTTP LLM on loopback. If loading the engine on CPU for 150 questions is slow, that is acceptable; report the run time. If some input (a replay file, dev_g3 questions) cannot be found, say exactly what is missing rather than shrinking the test silently.

## When the spec and the code disagree
Report it; do not pick a side silently. If one of the spec's statements about the code is wrong, quote file:line. If an item cannot be done without editing a forbidden file, stop that item and say so.

## Final report (under 500 words)
- Baseline numbers before your changes, and the full test numbers after (exact commands, pass / fail / skip counts, run time).
- Path equivalence result: n equal / n total for general and think; any difference with the question id.
- Files changed, with one line each.
- Each spec item of this step: done / partly / not done, and what remains.
- Every place you deviated from the spec or made a choice the spec left open.
- Known weaknesses a reviewer should look at first.
