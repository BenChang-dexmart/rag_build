# Codex task: Fact-2 item 2 — two general claim-check rules (branch post-demo)

Role: developer. Work only in /data/Dexmart/rag-post (git worktree, branch post-demo). No git commit. Do not rebuild anything under index/ (symlink shared with the DEMO checkout; read only). Do not touch demo/, reason.py, graph*.py.
Spec: /data/Dexmart/rag/docs/MILESTONES.md section "## Fact-2", item 2. Evidence table: /data/Dexmart/rag/reviews/2026-11-06-fable-Fact2.md section "HW-1 int4 封存 206 題的 7 題沒答".

Rules to add in the claim check used by `mvp4.answer` (find where the reason codes `numbers not in quote` and `quote not in passage` are produced):
(a) Hex numbers compare without leading zeros: `0080h` = `080h` = `80h` (also `0x0080` = `0x80`). Keep whole-token matching; `80h` must not match inside `180h`.
(b) A table-cell quote (cells joined by `|`) matches when every cell appears, in order, on one line of its passage (extends PH-8 item 1's whitespace / unit normalisation to table rows). Only this; no fuzzy match.
Both rules may only let more claims through; nothing that passes today may fail.

Tests: add unit tests for (a) and (b), including the negative cases (`80h` vs `180h`; cells out of order; cells on different lines). Run `DEXRAG_MVP=3 python3 -m pytest -q` on the existing mvp4 / check tests.

Measure offline with `python3 mvp4.py recheck` (see mvp4.py ~L568) on:
1. dev run12 (eval/results/MVP4_dev_run12_answers.jsonl and its gpu_job/mvp4_out_run12 source),
2. HW-1 int4 dev answers,
3. the 206 sealed replies under /data/hw1-sealed/run1/ (int4). For the sealed set report counts and question ids only: never print or copy question text, reply text or quotes from /data/*-sealed into your report or any file outside /data/hw1-sealed.
Write recheck outputs for the sealed set inside /data/hw1-sealed/run1/fact2_recheck/ and for dev under gpu_job/fact2_recheck/.

Report: diff summary, test counts, per set how many replies gain claims and their ids, and confirmation that no reply lost a claim.
If the sandbox blocks writing under /data/hw1-sealed, skip set 3 and say so; do not write sealed outputs anywhere else.
