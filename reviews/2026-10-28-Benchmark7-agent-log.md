# Benchmark-7 agent log (2026-10-28)

Main thread: claude_2 (Opus 5.5). Writers: Sonnet 5.5, general-purpose. Briefs from `/home/ben/dexmart-rag-sealed/bv7/gen7.py` (sha256 18241e85…, recorded in MILESTONES LLM-1 Result before dev_v5 was read). Agent reports are counts and ids only.

dev_v5 created by `llm1.py --make-dev-v5` (git blob equal to HEAD:eval/holdout_v5.jsonl; v5 pairs copied to index/gpu, missing 0), committed before `plan`.
plan holdout: 29 batches (ho7-H01..H29), 190 planned of 200 asked; PJI cap 4, 143 of 148 slots dealt; PJI questions 90 of 100 (short 57/60, compare 18/20, none 15/20); unsupported 40/40 (en 13); probe 15, alias 15, ordinary 30.
29 writer briefs generated; main-thread grep: the only path string is the `eval/bv2.py` command (as in Benchmark-6).
writers H01-H10 launched (Sonnet); H11-H29 wait for free slots.
writers H11-H20 launched. done: H05 6/6, H06 8/8 (check 0 problems).
done: H04 7/7 (check 0). writers H21, H22 launched.
done: H01 12/12 (2 check runs; cap and short evidence fixed), H08 2/6 (ref:none: cap on pji78:0 / pji106:0 / pji57:0 and too few facts that differ across products). writers H24, H25 launched.
done (check 0, no shortfall): H11 3/3, H12 2/2, H13 3/3, H14 2/2, H15 3/3, H16 2/2, H22 1/1. writers H26-H29 launched.
done (check 0, no shortfall): H18 7/7 (2 runs), H19 8/8, H20 4/4, H21 3/3 (writer ran ls on draft/, opened no other batch). H18, H21 note: products [] (CANopen/MIT rows).
done: H03 11/13 (2 exact_spec dropped: pji106:5 over the global cap), H23 2/2.
done: H24 1/1, H25 4/4 (check 0).
done: H17 13/13 (check 0).
done: H02 11/11 (plan spec_n 12, quotas sum 11; 5 check runs, cap replacements), H26 2/2.
done: H09 8/11 (3 dropped: global PJI cap), H10 5/7 (2 dropped: cap; 5 check runs).
done: H07 5/9 (ref:none; 4 short: global PJI cap). Its report named topics of dropped candidates (not in the holdout); no kept-question text reached the main thread.
done: H27 14/14 unsupported (check 0).
done: H28 13/13, H29 13/13 unsupported (check 0; H29 writer opened the first line of draft/ho7-H01.jsonl to see the field format, says not used for content). All 29 writers done: 175 of 190 planned.
- Stripped all 29 batches; 29 verifier briefs generated, no failures.
- Blind verifiers H01–H20 done (Sonnet); every question has a non-empty section set. Notes: H10 left out joint-module spec tables for two current-rating questions (motor rated current, not drive); H19 read 57/78/106 as node IDs / values (general canopen). Compare stage decides.
- Verifiers H21–H29 launched.
- Slow test (test_filter2.py test_llm1.py, RAG_SLOW) after dev_v5 pair copy: 85 passed.
- gpu_pack.sh llm1-id: 6 files, 0 problems; gpu_job/llm1-id_job.tgz sha256 5c877f14…9fce4.
