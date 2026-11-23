# Flow-1 step 2 item 17 — the revision filter, the decision-25 notes and one hand-off wording on the further steps (2026-11-11)

Work in the git worktree `/data/Dexmart/rag-flow1` (branch `flow1`), never in `/data/Dexmart/rag`. Another developer is editing `flow.py`, `test_flow.py`, `eval/flow1/matrix.py` and `eval/flow1/test_flow1.py` in the same worktree right now: do not touch those four files, and stage only your own paths.

Spec: `docs/MILESTONES.md`, section `## Flow-1`, step 2 items 9 and 17 (with the 「Fable 11-11」 amendment), and `docs/COLLABORATION.md` decision 25 (the newer manual version answers; the older one is noted). Reason for doing it now: `reviews/2026-11-11-fable-Flow1-step2.md` evidence 7 — what the GPU verification measures must be what ships.

## Facts (measured offline by the PM on the 220 stored further-step replies of step 1, `/data/Dexmart/rag/gpu_job/flow1/out/matrix.jsonl`, steps `think:reasoning` / `think:selection` / `think:fact`)
- Today the revision filter (`mvp4.filter_revisions`) and the notes (`mvp4.notes`, written into the reply by `mvp4.render`) run only inside the fact route (`mvp4.answer`). The further steps of `reason.ask_live` (the reasoning route `reason.reasoning`, the selection route `reason.selection`) print their own 「手冊依據」 lines without either.
- `mvp4.filter_revisions` over the manual claims of those replies would drop a claim in 1 row: g4d-011 (`think:reasoning`) states the older bvp-com-zh value 「最多 32 筆」 for Modbus 03h and 10h although the reply also holds the newer English edition's claim.
- A note that `mvp4.notes` produces for a cited claim is absent from the reply text in about 8 rows (7 reasoning, 1 selection: rd-029, mvp3-247, g3d-020, rd-011, g4d-005, g4d-008, g4d-011, g5d-011).
- The reasoning route's hand-off wording is `reason.HANDOFF` (「手冊與案例查無資料，建議轉工程師」 / its English twin in `reason.handoff`); the fact route's is `mvp4.ABSTAIN`.

## What to change
1. `mvp4.py` — make the notice collection of `render()` callable from outside without changing a byte of what `render()` returns: extract the per-claim block (the `notes(lg, cl, pair_keys)` call, the `revision_notices` handling, the `pair_keys` de-duplication key) into one function (for example `claim_notices(lg, cl) -> list[tuple[key, text]]`), and have `render()` use it. No other change in `mvp4.py`; its self-checks and every existing test must pass unchanged.
2. `reason.py` `reasoning()` — after the advice loop has finished and before the reply is rendered (and before the 「nothing kept」 early return, so a reply whose only manual claim is superseded behaves as one without it):
   - run `mvp4.filter_revisions` over the kept claims that cite a manual (not the 工程案例 ones); a superseded claim leaves `kept` and `by_index`, goes to `dropped` with the filter's reason, and every advice item that cites its number as a premise is dropped too (through the existing `decide(...)` record, reason 「premise superseded by the newer revision」);
   - when the 「手冊依據」 lines are written, each manual claim's notices follow its line, each notice once per reply (the same de-duplication key as `render()`).
3. `reason.py` `selection()` — the same notices under its 「手冊依據」 lines (its claims come from the specification table; apply the filter too if the claims have the shape it needs, and say in the report if they do not).
4. `reason.py` — one hand-off wording: `reason.handoff(question)` returns `mvp4.ABSTAIN[mvp4.lang(question)]`; `reason.HANDOFF` goes if nothing else needs it. Tests that assert the old sentence are updated to the new one (list them in the report).
5. Nothing else changes: the fact branch of `ask_live` already goes through `mvp4.answer`; do not touch retrieval, prompts, the claim checks, `flow.py`, `demo/` or `deploy/`.

## Tests
- A test with the g4d-011 shape (two claims on the same quantity, one from the older bvp-com-zh page and one from the newer bvp-com-en page — take the real claim texts, quotes and cites from the stored row) showing that the reasoning reply no longer prints the superseded claim, prints the notice once, and drops an advice item that rested on the superseded premise. A test that a claim with a note (take one of the eight rows) carries the note line in the reasoning reply and in the selection reply. A test that `render()` output is unchanged (compare with the pre-change function on a handful of stored fact replies, or rely on the existing byte-level tests if they cover notices — say which).
- Each change has a test that fails when the change is reverted.
- Existing suites that must stay green: find them (`test_reason1.py`, `test_mvp4*.py`, `python mvp4.py`-style self-checks, anything that imports `reason` or `mvp4`). Run them from the worktree with `DEXRAG_MVP=3 /data/Dexmart/rag/.venv/bin/python -m unittest <module>`; one test process at a time (about 6 GB of RAM; never load a real model or the real engine — if a suite needs one, do not run it and say so).
- Then replay the offline count: over the 220 stored rows, recompute what the new code would print for the manual claims (filter + notices) and report how many rows change (expected: the 1 + about 8 above; list ids).

## Rules
- Use literal paths in shell commands (a command guard rejects program names or paths built from shell variables). git: stage explicit paths only; commit on branch `flow1` with `-c user.name=claude_2 -c user.email=claude_2@dexmart.com.tw`; end the commit message with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`; no push.

## Report (under 250 words)
What changed per file; tests added and suite totals; the old-wording tests you updated; the replayed count with ids; anything that did not match this brief (especially the shape of the selection route's claims).
