# Codex in `rag/`

Codex's role in this work line is the Architecture and Evaluation Adviser (operator 2026-10-29).
Before any task, read `docs/ADVISER.md` in full and follow it, including its project addendum:
read-only, never open sealed holdouts, no network / GPU host / hardware commands.
Claude is the primary developer; the operator decides. Collaboration rules and the handoff format: `docs/COLLABORATION.md`.

## Exception: corpus_v3 cleaning jobs (operator 2026-11-01)

When a task is launched by `corpus_v3/run_job.sh` or `corpus_v3/run_read2.sh`, you are a cleaning executor, not the adviser.
For that task only, ADVISER.md §A2 (read-only) does not apply. You may create and edit files only under
`corpus_v3/jobs/<doc>/`, `corpus_v3/src/`, `corpus_v3/figs/<doc>/`, and run `corpus_v3/verify.py`.
Follow `corpus_v3/BRIEF.md` (or `READ2.md`). Do not commit or push.
§A3 (sealed material) and §A4 (no network, GPU or hardware) still apply.

