# Brief: tidy the rag/ root folder (branch `tidy`, worktree /data/Dexmart/rag-tidy)

Read first: CLAUDE.md, AGENTS.md, docs/FILEMAP.md (the inventory and the "DEMO 後整理提案" table). Work ONLY inside /data/Dexmart/rag-tidy. Never touch /data/Dexmart/rag or /data/Dexmart/rag-post (DEMO runs today from those).
`index/`, `index_mvp/`, `index_mvp3/`, `驅動器手冊/`, `.venv/` are symlinks to shared data: do not move, rebuild or write into them.

## Goal
The root has ~106 .py/.sh files flat. The operator approved the FILEMAP proposals ("整理一下rag資料夾吧 非常凌亂", 2026-11-09). Make the root show only what is live (DEMO / Reason-1 / Fact / retrieval / Deploy dependencies); move historical-stage files into `archive/<stage>/`.

## Rules
1. Before moving anything, record a baseline: run the full root test suite (`python3 -m pytest -q -x --co` to list, then `python3 -m pytest -q` with a sensible timeout; also `python3 -m pytest -q demo/test_demo.py` and `deploy/tests` if runnable). Save pass/fail counts per file to docs/briefs/2026-11-09/tidy_baseline.txt. Tests that fail already at baseline are noted, not fixed.
2. Use `git mv` only. Delete nothing tracked. No logic changes. Allowed edits: import paths / sys.path lines, path strings in scripts, the pack manifest, docs.
3. A file stays at root if ANY live file imports or calls it (trace imports, `subprocess`/shell calls, `importlib`, string paths, the `mvp3_gpu.py` CODE/DATA globs, demo/*.sh, deploy/*). FILEMAP marks retrieve.py, embed.py, gpu.py, tokenizer.py, package.py, llm1.py, mvp3_gpu.py, mvp4.py, mvp_index.py, reason.py, cases.py, spec_v3.py, llm1_host.py as shared — verify, do not assume either way.
4. Archived files are a frozen record: they need not run from the archive. But if an archived test still passes cheaply with a small sys.path insert, add it; otherwise list it as "archived, not run" in the report.
5. Live tests (test_*.py for live modules) may move into a `tests/` folder only if the whole live suite still runs with one command; if that needs more than a conftest.py/sys.path line, leave them at root.
6. `mvp3_gpu.py` CODE uses `*.py` at root: after the move, the pack file list must still contain every file the DEMO host needs. Run `DEXRAG_MVP=3 python3 mvp3_gpu.py` in whatever dry-run/list mode it has (do NOT upload, do NOT start GPU) and diff the file list before vs after; the only allowed difference is archived files dropping out. If there is no list mode, compute the glob in a one-off python snippet and diff that.
7. Root clutter that is untracked and regenerable (`__pycache__/`, `.pytest_cache/`) may be deleted in this worktree only.
8. Shell scripts that only ran past GPU stages (gpu_s1–s5b, gpu_pack, gpu_boot if unused, gpu_llm1, gpu_gen1, gen1_session, gpu_mvp4*, gpu_hw1 …) go to archive too unless something live calls them. Keep demo_*.sh, gpu_demo.sh and whatever the current Fact/Reason runs call.

## Done means
- Root listing is short; every remaining root file is live (one line each in FILEMAP why).
- Same tests pass as baseline (archived-not-run ones listed).
- Pack file list diff shows only archived files removed.
- docs/FILEMAP.md updated to the new layout (keep it Traditional Chinese, same style); README.md path references fixed.
- Do NOT commit. Final message: moved files table (from → to), test before/after counts, pack-list diff, anything you were unsure about and left in place.
