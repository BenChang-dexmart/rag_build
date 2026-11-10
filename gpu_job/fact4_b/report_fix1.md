# Fact-4 fix round 1 — post-demo

Implemented the seven PM decisions from the 2026-11-07 brief. No commit or push.

Files changed in this round:

- `mvp4.py`, `test_mvp4.py`: strip every leading section-number token, exclude identifier digits from heading values, and reject heading-only identifier support when the quote has a conflicting number.
- `eval/fact4/dim_questions.py`, `eval/fact4/test_tools.py`: reject missing-evidence rows with their count; retain valid empty evidence lists.
- `eval/fact4/merge_labels.py`, `eval/fact4/test_tools.py`: optional `--tiebreak`; counts are `agree12`, `tiebreak`, and `empty`. All reads are validated before any writes.
- `gpu_fact4.sh`, `test_fact4_gpu.py`: private stage traceback for ingest/embed/rerank/prepare/render failures, including nonzero SystemExit; public message contains only fixed text and exception class.
- `fact4_watch.sh`, `test_fact4_gpu.py`: each AWS stop/wait operation is limited to 30 attempts, 120 seconds between failures; exhaustion writes WATCH_FAILED with UTC time and the last diagnostic line, removes the lock, and exits 1. Successful stop is not repeated while retrying wait.
- `gpu_job/fact4_b/recheck_runs.py`: optional artifact suffix, plus counts/IDs comparison against the previous Fact-4 B output.

Validation:

- `DEXRAG_MVP=3 PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q test_mvp4.py eval/fact3/test_fact3.py eval/fact4/test_tools.py test_fact4_gpu.py`: 115 passed, 99 subtests passed (32.03 s); `pytest_fix1.log`.
- After adding SystemExit coverage, `DEXRAG_MVP=3 PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q test_fact4_gpu.py`: 16 passed, 18 subtests passed (29.39 s); `pytest_gpu_fix1.log`.
- Shell syntax checked for both edited shell scripts; AST syntax checked for all seven edited Python files; `git diff --check` passed.
- All orchestration execution uses temporary fixtures and stubs. No real AWS, SSH, SCP, GPU or hardware commands were executed.
- No merge CLI `--write` was run. Source-writing test cases use temporary fixtures only; corpus source, labels JSON and index directories were not changed.

Offline replay: `PYTHONDONTWRITEBYTECODE=1 python3 gpu_job/fact4_b/recheck_runs.py --suffix _fix1`.

Each row compares the saved pre-Fact-4 baseline against one enabled rule or both rules. Changed counts are replies; gained/lost counts are claims.

| Run | Replies | Rule | Changed | Gained | Lost | Changed IDs | Gained IDs | Lost IDs |
|---|---:|---|---:|---:|---:|---|---|---|
| dev_run12 | 150 | rule_i | 0 | 0 | 0 | [] | [] | [] |
| dev_run12 | 150 | rule_ii | 0 | 0 | 0 | [] | [] | [] |
| dev_run12 | 150 | both | 0 | 0 | 0 | [] | [] | [] |
| dev_hw1_int4 | 150 | rule_i | 0 | 0 | 0 | [] | [] | [] |
| dev_hw1_int4 | 150 | rule_ii | 0 | 0 | 0 | [] | [] | [] |
| dev_hw1_int4 | 150 | both | 0 | 0 | 0 | [] | [] | [] |
| dev_c1_twin0 | 150 | rule_i | 0 | 0 | 0 | [] | [] | [] |
| dev_c1_twin0 | 150 | rule_ii | 0 | 0 | 0 | [] | [] | [] |
| dev_c1_twin0 | 150 | both | 0 | 0 | 0 | [] | [] | [] |
| hw1_c1_twin0 | 206 | rule_i | 0 | 0 | 0 | [] | [] | [] |
| hw1_c1_twin0 | 206 | rule_ii | 0 | 0 | 0 | [] | [] | [] |
| hw1_c1_twin0 | 206 | both | 0 | 0 | 0 | [] | [] | [] |
| f2_c1_twin0 | 211 | rule_i | 1 | 1 | 0 | q8h7-001 | q8h7-001 | [] |
| f2_c1_twin0 | 211 | rule_ii | 1 | 1 | 0 | q8h9-026 | q8h9-026 | [] |
| f2_c1_twin0 | 211 | both | 2 | 2 | 0 | q8h7-001, q8h9-026 | q8h7-001, q8h9-026 | [] |

Total: 867 stored replies. Both disabled switches match the saved baseline, and both enabled switches replay identically, on all five runs. Every previous-to-fix1 comparison has zero changed replies, gained claims, and lost claims. F2 answer status count remains 160 baseline -> 162 with both rules.

`q8h9-026` still gains under rule (ii). `q8h7-001` still gains under rule (i). The review examples for repeated prefixes, CN3 supplying 3 V, and Method 1 against Method 2 are rejected in synthetic regression tests.

Artifacts use `_fix1` in the existing folders: three dev-run directories under `gpu_job/fact4_b/`, plus `fact4_b/` within each of the two authorized sealed run directories. Original outputs are preserved. The aggregate `summary_fix1.json` and `recheck_fix1.log` contain counts/IDs and provenance only; sealed question/reply content stays in its run-local output directory.

The local `docs/MILESTONES.md` has no Fact-4 section, as the D review already noted. This round follows the supplied brief and PM decisions; milestone documentation was not edited. Independent correctness judging of the two gained IDs remains PM work.
