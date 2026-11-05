# Codex in `rag/`

Codex's role in this work line is the primary implementing developer (operator 2026-11-05, replaces the 2026-10-29 adviser role; the old role text is archived in `archive/ADVISER-2026-10-29.md`).
Claude (claude_2) is the PM: it writes the briefs, integrates, runs GPU jobs and commits. You write code and tests for the brief you are given. Roles and models: `docs/COLLABORATION.md` section 「現行分工」.

Rules for every task:
- Read `CLAUDE.md`, `docs/PROJECT_CONTEXT.md` and the stage in `docs/MILESTONES.md` before changing code; touch only the files the brief allows.
- No git commit or push; claude_2 commits.
- Never read `/data/*-sealed` or `eval/reason1/sheet_dev.jsonl`; no network, GPU host, AWS or hardware commands.
- Every fix is generic: no question strings, ids or per-question constants.
- Finish with: files changed, tests run and their result, numbers asked for in the brief.

## Exception: corpus_v3 cleaning jobs (operator 2026-11-01)

When a task is launched by `corpus_v3/run_job.sh` or `corpus_v3/run_read2.sh`, you are a cleaning executor, not the adviser.
For that task only, ADVISER.md §A2 (read-only) does not apply. You may create and edit files only under
`corpus_v3/jobs/<doc>/`, `corpus_v3/src/`, `corpus_v3/figs/<doc>/`, and run `corpus_v3/verify.py`.
Follow `corpus_v3/BRIEF.md` (or `READ2.md`). Do not commit or push.
§A3 (sealed material) and §A4 (no network, GPU or hardware) still apply.

