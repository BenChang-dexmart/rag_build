# Flow-1 step 2 — the chosen version: controller v2 plus the non-answer rule (2026-11-11)

Work in the git worktree `/data/Dexmart/rag-flow1` (branch `flow1`), never in `/data/Dexmart/rag` (a GPU session is being verified from master). Spec: `docs/MILESTONES.md`, section `## Flow-1`, step 2 items 13 and 16(c) with their 「Fable 11-11」 amendments; ruling `reviews/2026-11-11-fable-Flow1-step2.md` 「裁定三」. Read `flow.py`, `test_flow.py`, `eval/flow1/matrix.py` (steps `flow`, `flow2`) and `eval/flow1/step2_report.py` first.

Background: the dev run (`/data/Dexmart/rag/gpu_job/flow1s2/out/matrix.jsonl`: 279 questions, step `flow` = v1 through `engine.ask`, step `flow2` = v2 on v1's stored fact reply) showed v2 fixing its four target questions but sending four ask-back questions (mvp3-246, 247, 257, 258) to the selection step, which gave no answer, so the reply became the hand-off wording instead of the ask-back. Fable ruled: v2 with one flow rule goes to the sealed set; v1 stays runnable as a reference.

## Change 1 — the rule (`flow.ask`, item 13)
When the further step's reply is not an `answer`:
- fact status `answer` → the fact reply (already so);
- fact status `clarify` → the fact reply (new: the customer is asked for the product, with the fact route's `state` if it has one);
- fact status `abstain` → the further step's reply (it may say what is missing, item 10).
A further step that raised keeps the fact reply in every case (already so). `reply["flow"]["next"]` still records the controller's choice, and the reason says the fact reply was kept.

## Change 2 — the chosen version is the default
- `flow.ask(engine, question)` and therefore `DemoEngine.ask(question)` run controller v2 (`controller_v2.txt` + `alarm_lookup`) with the rule. v1 (the prompt measured in step 1, `controller.txt`, no `alarm_lookup`) stays callable as the reference: keep one boolean on `flow.ask` / `flow.choose`, named for what it is (for example `reference=True` selects v1); the rule of change 1 applies to both.
- `eval/flow1/matrix.py --flow`: step `flow` stays "the entry as the service calls it" (`engine.ask(question)`, now the chosen version); step `flow2` becomes the reference (v1) on the stored fact reply, with the same reuse logic as today. Update the wording of comments, `summary` and tests accordingly; `eval/flow1/step2_report.py` labels: step `flow` = 「chosen (v2 + rule)」, step `flow2` = 「reference (v1)」 — but it must still read the existing dev run correctly, where `flow` was v1 and `flow2` was v2 as measured: add an explicit switch (`--dev-run`) for that layout instead of guessing.
- `test_flow.py`: the test that pins the v1 prompt hash stays (it is the reference); add the pin of `controller_v2.txt` (sha256 `46a91dd9ec3326e6bda0112032238fb22800ea209c939395c8dbe08558bed055`).

## Change 3 — CPU replay of the dev run through the real `flow.ask` (Fable's condition; no GPU)
A script `eval/flow1/step2_replay.py` (and a test that runs it when the data is there, skipped when it is not): for each of the 279 questions take the stored fact reply (`flow` row, field `fact`), v2's stored choice (`flow2` row, `reply["flow"]`), and — where the dev run executed a further step for v2 (a `flow2` row without `same_as_flow`) or for v1 with the same choice (`same_as_flow`: the `flow` row's reply) — that stored further-step reply, served through a stand-in for `reason.ask_live`. Call the real `flow.ask(engine, question, fact=…, ctl=…)` (a minimal engine object; no model, no index) and write one row per question as step `flow3` to an output `matrix.jsonl` beside a copy of the `flow` / `flow2` rows.
Assert: every reply equals v2's stored reply in status and text, except the rows where the rule applies, which equal the stored fact reply. Report the list of rule rows (expected: mvp3-246, mvp3-247, mvp3-257, mvp3-258, rd-034) and fail if a row differs for any other reason. Note: the stored `flow2` reply of a further step already holds the `fact` and `flow` fields that `flow.ask` adds — strip them when serving it as `ask_live`'s return value.
`step2_report.py --dev-run` then reports three versions for the dev run: v1 (`flow`), v2 as measured (`flow2`), v2 + rule (`flow3` when present).

## Change 4 — one count the report lacks (item 17, Fable)
`step2_report.py`: per version, the number (and ids) of replies whose step was `selection` and that cite the older side of a paired specification sheet (`mvp4.NEWER` names the newer language per document pair; a claim citing the other language's doc of such a pair is the older side).

## Rules
- Edit only `flow.py`, `test_flow.py`, `eval/flow1/matrix.py`, `eval/flow1/test_flow1.py`, `eval/flow1/step2_report.py`, new `eval/flow1/step2_replay.py`, and `demo/test_demo.py` / `deploy/tests/*` only if a test there breaks because the default version changed (say which). No prompt file, no `reason.py`, `mvp4.py`, `demo/server.py`, `deploy/*.py`.
- Every change has a test that fails when the change is reverted.
- Tests, one process at a time, from the worktree: `DEXRAG_MVP=3 /data/Dexmart/rag/.venv/bin/python -m unittest test_flow`; `... -m unittest discover -s eval/flow1 -p 'test_*.py'`; `... -m unittest demo.test_demo`. About 6 GB of RAM: never load a real model or the real engine (do not run `deploy.tests.test_t48 -k test_11`).
- Then run the replay and the report on the real dev run and put the outputs in `/data/Dexmart/rag/gpu_job/flow1s2/replay/` and `/data/Dexmart/rag/gpu_job/flow1s2/report3/` (verdict files: `--verdicts /data/Dexmart/rag/gpu_job/flow1s2/judge/J1.jsonl /data/Dexmart/rag/gpu_job/flow1s2/judge/J2.jsonl`). These two folders under `/data/Dexmart/rag/gpu_job/flow1s2/` are the only places outside the worktree you may write.
- Literal paths in shell commands (a command guard rejects program names or paths built from shell variables). git: stage explicit paths only; commit on branch `flow1` with `-c user.name=claude_2 -c user.email=claude_2@dexmart.com.tw`; end the commit message with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`; no push.

## Report (under 250 words)
What changed per file; test totals; the replay result (rows equal, rule rows, anything else that differed); the three-version table's headline numbers from `report3/report.md` (dev150 strict / 11-05, hazard, scenario ok, further steps, median and p95 latency) and the selection count; anything that did not match this brief.
