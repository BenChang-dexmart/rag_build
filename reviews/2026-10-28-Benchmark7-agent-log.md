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
- Verifiers H21–H29 done. Unsupported batches H27/H28/H29: verifier empty on 13/14, 13/13, 13/13 (H27-09 named two sections, flagged as no derating curve).
- compare, all 29: agreed 120, disputes 55 in 17 batches (H01 5, H02 1, H03 3, H04 2, H05 1, H07 2, H08 2, H09 3, H10 5, H15 2, H17 8, H18 5, H19 8, H20 3, H21 2, H25 2, H27 1).
- Round-1 adjudicator briefs generated for those 17 batches; adjudicators launched (Sonnet).
- Round-1 adjudication done, 17 batches: dropped 3 (ho7-H07-04; ho7-H10-01, ho7-H10-03: written from sections already at the PJI cap), rewritten 5 (ho7-H08-02, ho7-H09-04, ho7-H17-04, ho7-H17-05, ho7-H18-02), rest kept (several with alt tokens). Some adjudicators applied twice after a failing check (H07, H09, H10, H17-13); final check all 29 batches: 0 problems, 172 rows.
- H01 adjudicator saw a transient cap problem on ho7-H01-10 (pji57:6) while H10 was mid-adjudication; cleared after H10-01 was dropped.
- Re-verify of the 5 rewritten ids: H08-02, H09-04, H17-04, H17-05 agreed; ho7-H18-02 still disputed, round-2 adjudicator launched. (The H18-02 re-verifier reported the verify file already held its set and left it unchanged; it had access to its own earlier output file, which the brief tells it to update.)
- Developer agent building holdout_v6 session tooling (v6 dense embed, v6 pack phases, host runner, runbook, tests); sealed files off limits.
- ho7-H18-02 round 2: keep; check 0 problems. Adjudication complete.
- overlap (advisory): 102 holdout ids share evidence with another question.
- samefact launched in 6 groups (H01-H02, H03/H04/H07, H05/H06/H08/H09, H10-H16, H17-H18, H19-H26); neardup on unsupported H27-H29 (Sonnet).
- samefact H17-H18: H17 dropped 4 (01, 02, 11, 13), H18 dropped 2 (03, 07), rewrote ho7-H18-04; check 0.
- neardup H27-H29: replaced 7 / 4 / 10, dropped 0; check 0. Re-verifiers launched for ho7-H18-04 and the 21 replaced unsupported ids.
- Re-verify after neardup: H27, H28, H29 all agreed (empty sets). ho7-H18-04 disputed again (verifier adds one canopen section); round-3 adjudicator launched.
- ho7-H18-04 round 3: keep with alt; check 0.
- samefact H03/H04/H07: H03 replaced 4, dropped 6 (5 left of 13); H04 replaced 3, dropped 4 (3 of 7); H07 replaced 2, dropped 1 (3 of 9). Re-verifiers launched for the replaced ids.
- Re-verify H03/H04/H07: H04 agreed; ho7-H03-06 and ho7-H07-01 disputed (adjudicator rounds 2 / 3 launched).
- samefact H01-H02: H01 replaced 4, dropped 7 (5 of 12 left); H02 replaced 3, dropped 8 (3 of 11), three of them because other groups' concurrent replacements tested the same fact, two over the cap.
- Count after four of six samefact groups: 135 rows; ref:short 30 (zh 17, en 13), compare 6, none 5, alias 15, probe 15, ABSTAIN 40, CLARIFY 5. Item 7 floors: short >= 30 and compare >= 10 for judged LLM-ID recall, >= 30 ABSTAIN for (d). Below a floor the number is reported, not judged (spec); no top-up step in the Benchmark-7 spec, so claude_2 does not add one.
- ho7-H03-06 round 2: keep. Re-verify H02: agreed.
- samefact H10-H16: replaced 14, dropped 3 (H10 now 0 rows), kept 1 (ho7-H15-01). Re-verifiers launched for the 14.
- ho7-H07-01 round 3: keep. H01 re-verified.
- samefact H05/H06/H08/H09: rows now 4/6, 1/8, 2/6, 1/11; replaced 6, dropped 16 (five after rewriting, because concurrent groups had written the same facts; one for the pji78:1 cap). Re-verifiers for the 6 replaced.
- samefact H19-H26: replaced 13, dropped 6 (H25 and H26 now 0 rows; their replacements collided with concurrent rewrites elsewhere).
- Re-verify H11-H16: H11 and H15 one dispute each; rest agreed. H05/H06/H08/H09: H05 and H06 one dispute each.
- All six samefact groups done. Count: 115 rows (planned 190). ref:short 21 (zh 13, en 8), compare 1, none 5, alias 15, probe 15, ordinary 58; ABSTAIN 40, CLARIFY 5, PASS 70. overlap re-run: 24 ids still listed (judged "different" by their groups, or rewritten after their group's last run).
- Main-thread reads of sealed drafts so far (Benchmark-6 precedent): ids, notes tokens (ref, lang), expected_gate, category, the `relevant` doc/section ids for the pji57:6 cap check, per-cell counts; no question text, answer or evidence.
- Rewrite re-verifiers could read their own earlier entries in the verify file (several said so; the H18-02 one kept its old set). Adjudication settled those ids; later re-verify prompts tell the verifier not to reuse earlier entries.
- Re-verify H19-H23 (13 ids) and adjudicators H05 r2, H06 r1, H11 r1, H15 r2 launched. Plan: one serial samefact agent over the batches still listed by overlap, then re-verify, then audit (never concurrent with samefact on a batch).
- Operator 2026-10-28 (AskUserQuestion, shown 115 rows, short 21, compare 1): 「照規格接受」: no top-up; below-floor recall reported, not judged.
- Adjudication: H05-06, H06-07, H11-02, H15-02 keep. Re-verify H19-H23 done.
- holdout_v6 tooling agent done (72 passed, 1 skipped); reviewer launched on the diff.
- Adjudication: H19-01/03/08, H21-02, H23-01 keep. All disputes settled.
- reviewer on v6 tooling: 可以合併, no findings (reviews/2026-10-28-LLM1-v6-tooling-review.md). Open for the operator: TMAX row in the v6 session re-runs all models' T48 ANS requests (left as is; dev paths unchanged); no host-facts check for v6.
- Final serial samefact over 12 batches: replaced 8, dropped 0, judged different 10; overlap now lists only judged ids. Re-verify 8 ids launched. llm1-id repacked from 68ec884: sha256 36c0cc7c…e111, 0 problems.
- Final re-verify: H04, H11, H12, H13, H16 all agreed; no disputes left. Audit launched: H07+H08 (CLARIFY), H27, H28+H29 (ABSTAIN).
- Audit: H07/H08 CLARIFY 5 correct, no change; H27 dropped ho7-H27-09 (answer partly in corpus); H28 rewrote ho7-H28-10 (re-verify launched); H29 no change. ABSTAIN now 39.
- ho7-H28-10: audit rewrite was answerable (verifier found pji57 s12); adjudicator rewrote it again; re-verify launched.
- neardup H27/H28 re-run: H28-11 duplicated H28-10 and was rewritten (re-verify launched); H27 no change.
- ho7-H28-11 rewrite: verifier found 2 answering sections. claude_2: adjudicate; if the corpus answers it, drop (no third rewrite; ABSTAIN stays >= 30).
- ho7-H28-11 dropped (adjudicator: corpus answers it). H28 neardup marker refreshed by claude_2 with an empty decision file: the only change since the last neardup check was this drop, which cannot create a near duplicate.
- merge holdout: eval/holdout_v6.jsonl 113 questions (planned 190), 0 errors. Cells (ref|lang|gate): -|en|ABSTAIN 13, -|en|PASS 6, -|zh|ABSTAIN 25, -|zh|PASS 12, alias en 6 / zh 9, compare zh 1, none en 2 / zh 3 (CLARIFY), probe en 5 / zh 10, short en 8 / zh 13. Evidence overlap 11 (all judged "different"); 60 questions use a section a dev set uses (reported). Max per PJI section 4 (3 of 19 at the cap). Lexical overlap en 0.236, zh 0.203.
- Floors (item 7): ABSTAIN 38 >= 30, (d) judged; ref:short 21 < 30 and ref:compare 1 < 10, so LLM-ID holdout recall is reported, not judged (operator 「照規格接受」).
- V6_EXPECT set in llm1.py from bv7/v6_expect.json (doc dimension summed); not part of code_sha().
