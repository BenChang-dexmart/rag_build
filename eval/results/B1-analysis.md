# B1 ablation analysis (2026-10-20)

Scope: MILESTONES B1 item 6. Every config on Benchmark V0 (58 questions, 47 scored for Hit) and on the held-out set `eval/holdout_b1.jsonl` (12 questions, written blind after the lists were frozen in commit e9ca167). Numbers: `eval/results/B1.json` (`python3 retrieve.py --bench`). Which switches to keep is an operator decision.

Switches: `aliases` (product_registry.json), `terms` (terminology.json, 50 groups), `doc_product` (chunk carries its document's product). "Regressed" below means rank got worse **or** Contamination@6 went up, so a question can be both better ranked and regressed.

## Benchmark V0

| config | Hit@1 | Hit@3 | Hit@6 | MRR | CorrectProduct@1 | Contamination@6 | changed / better / regressed vs B0 |
|---|---|---|---|---|---|---|---|
| B0 | 0.319 | 0.489 | 0.638 | 0.435 | 0.269 | 0.138 | — |
| B1 | 0.532 | 0.681 | 0.872 | 0.639 | 0.731 | 0.161 | 26 / 20 / 6 |
| B1-aliases | 0.404 | 0.532 | 0.702 | 0.496 | 0.654 | 0.126 | 13 / 10 / 3 |
| B1-aliases+doc_product | 0.489 | 0.575 | 0.766 | 0.566 | 0.769 | 0.121 | 15 / 15 / 0 |
| B1-doc_product | 0.319 | 0.489 | 0.638 | 0.435 | 0.269 | 0.138 | 0 / 0 / 0 |
| B1-terms | 0.383 | 0.575 | 0.787 | 0.506 | 0.346 | 0.218 | 20 / 11 / 9 |

## Held-out set (12 questions)

| config | Hit@1 | Hit@3 | Hit@6 | MRR | CorrectProduct@1 | Contamination@6 | changed / better / regressed vs B0 |
|---|---|---|---|---|---|---|---|
| B0 | 0.167 | 0.333 | 0.333 | 0.236 | 0.250 | 0.062 | — |
| B1 | 0.167 | 0.417 | 0.500 | 0.312 | 0.500 | 0.062 | 4 / 3 / 1 |
| B1-aliases | 0.167 | 0.333 | 0.500 | 0.287 | 0.625 | 0.042 | 3 / 3 / 0 |
| B1-aliases+doc_product | 0.167 | 0.333 | 0.500 | 0.287 | 0.625 | 0.042 | 3 / 3 / 0 |
| B1-doc_product | 0.167 | 0.333 | 0.333 | 0.236 | 0.250 | 0.062 | 0 / 0 / 0 |
| B1-terms | 0.083 | 0.417 | 0.417 | 0.236 | 0.125 | 0.125 | 3 / 0 / 3 |

Re-based 2026-10-21 on canopen -p2 / pji106 -p2: BV0 B1-aliases+doc_product MRR 0.566 → 0.565, B1 (all) MRR 0.639 → 0.638 and Contamination@6 0.161 → 0.167, B0 CorrectProduct@1 0.269 → 0.308 (bv0-054 near-tie, see B0-analysis). Hit@k unchanged for every config; held-out unchanged. Conclusions and the kept switches are unaffected. Current numbers: `eval/results/B1.json`.

Re-based 2026-10-21 after reBot removal (MILESTONES P1 decision 20; BV0 55 questions): BV0 B1-aliases+doc_product Hit@1 0.489, Hit@6 0.766, MRR 0.565 → 0.566, CorrectProduct@1 0.769 → 0.808, Contamination@6 0.121 → 0.103 (bv0-003 rank 6 → 5; bv0-048 contamination 0 → 0.17). Held-out aliases+doc_product Hit@6 0.500 → 0.583 (ho1-004 not found → rank 2; reBot no longer outranks it), Contamination@6 0.042 → 0.062 (ho1-004: a PJI chunk of another product now fills a slot reBot held). The third_party_contamination row below is history. The kept switches are unaffected: terms still regress on the held-out set (Hit@1 0.167 → 0.083). Current numbers: `eval/results/B1.json`.

12 questions is small: one question moves Hit@1 by 0.083. Read it as direction, not as a precise number.

## Per category

All six metrics per category and config: `ablation_by_category` in B1.json.

### bv0

Cell = Hit@1 / Hit@6 / Contamination@6 (`-` = not applicable to that category).

| category | B0 | B1 | B1-aliases | B1-aliases+doc_product | B1-doc_product | B1-terms |
|---|---|---|---|---|---|---|
| alias | 0.00 / 0.25 / 0.12 | 0.25 / 0.75 / 0.12 | 0.00 / 0.50 / 0.12 | 0.00 / 0.50 / 0.08 | 0.00 / 0.25 / 0.12 | 0.25 / 0.50 / 0.25 |
| ambiguous | - / - / - | - / - / - | - / - / - | - / - / - | - / - / - | - / - / - |
| cross_product_disambiguation | 0.00 / 0.60 / 0.13 | 0.40 / 1.00 / 0.13 | 0.20 / 1.00 / 0.13 | 0.40 / 0.80 / 0.13 | 0.00 / 0.60 / 0.13 | 0.00 / 0.80 / 0.13 |
| escalation | 0.00 / 1.00 / 0.08 | 1.00 / 1.00 / 0.17 | 1.00 / 1.00 / 0.08 | 1.00 / 1.00 / 0.08 | 0.00 / 1.00 / 0.08 | 0.00 / 0.00 / 0.17 |
| exact_spec | 0.29 / 0.71 / 0.19 | 0.71 / 1.00 / 0.24 | 0.43 / 0.57 / 0.14 | 0.71 / 0.86 / 0.14 | 0.29 / 0.71 / 0.19 | 0.29 / 1.00 / 0.40 |
| known_errata | 0.33 / 0.67 / 0.33 | 0.67 / 0.67 / 0.33 | 0.33 / 0.67 / 0.33 | 0.67 / 0.67 / 0.33 | 0.33 / 0.67 / 0.33 | 0.67 / 0.67 / 0.33 |
| natural_language_paraphrase | 0.14 / 0.43 / 0.00 | 0.43 / 0.86 / 0.04 | 0.29 / 0.57 / 0.00 | 0.29 / 0.71 / 0.00 | 0.14 / 0.43 / 0.00 | 0.29 / 0.71 / 0.04 |
| protocol_howto | 0.50 / 0.70 / - | 0.50 / 0.80 / - | 0.50 / 0.70 / - | 0.50 / 0.70 / - | 0.50 / 0.70 / - | 0.50 / 0.80 / - |
| technical_identifier | 0.60 / 0.80 / 0.00 | 0.60 / 0.90 / 0.33 | 0.60 / 0.80 / 0.00 | 0.60 / 0.90 / 0.00 | 0.60 / 0.80 / 0.00 | 0.60 / 0.90 / 0.33 |
| third_party_contamination | - / - / 0.33 | - / - / 0.22 | - / - / 0.33 | - / - / 0.33 | - / - / 0.33 | - / - / 0.22 |
| unsupported | - / - / 0.00 | - / - / 0.00 | - / - / 0.00 | - / - / 0.00 | - / - / 0.00 | - / - / 0.00 |

### holdout

Cell = Hit@1 / Hit@6 / Contamination@6 (`-` = not applicable to that category).

| category | B0 | B1 | B1-aliases | B1-aliases+doc_product | B1-doc_product | B1-terms |
|---|---|---|---|---|---|---|
| alias | 0.00 / 0.00 / 0.17 | 0.33 / 0.67 / 0.17 | 0.00 / 0.67 / 0.11 | 0.00 / 0.67 / 0.11 | 0.00 / 0.00 / 0.17 | 0.00 / 0.33 / 0.33 |
| exact_spec | 0.00 / 1.00 / 0.00 | 0.00 / 1.00 / 0.00 | 0.00 / 1.00 / 0.00 | 0.00 / 1.00 / 0.00 | 0.00 / 1.00 / 0.00 | 0.00 / 1.00 / 0.00 |
| natural_language_paraphrase | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |
| protocol_howto | 0.33 / 0.67 / - | 0.00 / 0.67 / - | 0.33 / 0.67 / - | 0.33 / 0.67 / - | 0.33 / 0.67 / - | 0.00 / 0.67 / - |
| technical_identifier | 1.00 / 1.00 / - | 1.00 / 1.00 / - | 1.00 / 1.00 / - | 1.00 / 1.00 / - | 1.00 / 1.00 / - | 1.00 / 1.00 / - |

## Findings

1. **aliases + doc_product is the only config with no regression on either set.** BV0: 15 questions better, 0 worse; Hit@1 0.319 → 0.489, CorrectProduct@1 0.269 → 0.769, Contamination@6 0.138 → 0.121. Held-out: 3 better, 0 worse; Hit@6 0.333 → 0.500, CorrectProduct@1 0.250 → 0.625.
2. **doc_product alone changes nothing.** It only adds a token on the chunk side; the query gets a product token only when `aliases` is on. It works only together with `aliases`.
3. **terms looks good on BV0 but does not hold on the held-out set.** BV0 Hit@6 0.638 → 0.787, but 9 of 20 changed questions regressed and Contamination@6 rose 0.138 → 0.218. Held-out: 0 better, 3 worse, Hit@1 0.167 → 0.083. The term list was built by the implementer, who had seen the B0 failure analysis; the held-out result suggests much of the BV0 gain is fitting to those questions.
4. **Why terms raises contamination.** The three drive sections (OMJ1/OMS1/OMS2) have identical English tables. A term match (腳/pin, connector, terminal resistor) raises all three equally; without a product boost or filter (B3/B4) the wrong product's table enters the top 6 (bv0-050, bv0-051: Contamination@6 → 0.833 with terms alone).
5. **Concept tokens double-count words the query already shares literally.** bv0-009 「EMCY error code 2300h」: `emcy` and `error code` now also add `#term:emergency` and `#term:error_code`, so neighbouring EMCY sections outscore the one that has `2300h` (rank 1 → 3). Same pattern in ho1-006.
6. **Held-out misses B1 does not fix** (for B2+ or a later list revision, not changed now):
   - vocabulary not in any list: 120 歐姆 vs Terminal Resistor 120R (ho1-008), 幾度/很熱 vs Ambient temperature (ho1-009), 開始吃控制命令 vs Enter Motor Mode (ho1-005), CAN 总线 on a product without CAN (ho1-012);
   - motor spec table beats drive table when both mention the term (ho1-001 drive peak current vs motor 瞬間最大電流; ho1-003 OMJ1 drive sections beat the PJI57 motor table);
   - reBot chunks in the top 3 for generic motor/voltage questions (ho1-004, ho1-005). Access control (B4) is the fix, not ranking.

Changing the lists now to fix these held-out misses would use up the held-out set. A list revision needs a fresh held-out set.

## Regressions, all configs with terms or aliases

B1 (all switches) on BV0:

| id | rank B0 → config | Contamination@6 B0 → config |
|---|---|---|
| bv0-009 | 1 → 3 | None → None |
| bv0-021 | None → 5 | 0.167 → 0.333 |
| bv0-049 | 2 → 1 | 0.167 → 0.333 |
| bv0-051 | 4 → 1 | 0.0 → 0.333 |
| bv0-053 | None → 5 | 0.0 → 0.333 |
| bv0-054 | None → 1 | 0.0 → 0.167 |

B1-terms on BV0:

| id | rank B0 → config | Contamination@6 B0 → config |
|---|---|---|
| bv0-005 | None → 5 | 0.0 → 0.167 |
| bv0-009 | 1 → 3 | None → None |
| bv0-021 | None → None | 0.167 → 0.333 |
| bv0-024 | None → 1 | 0.0 → 0.333 |
| bv0-049 | 2 → None | 0.167 → 0.333 |
| bv0-050 | 2 → 3 | 0.333 → 0.833 |
| bv0-051 | 4 → 3 | 0.0 → 0.833 |
| bv0-053 | None → 5 | 0.0 → 0.333 |
| bv0-054 | None → 1 | 0.0 → 0.167 |

B1-aliases on BV0 (all three are top-6 losses when only the query side has a product token; they recover with doc_product):

| id | rank B0 → config | Contamination@6 B0 → config |
|---|---|---|
| bv0-022 | 5 → None | 0.333 → 0.333 |
| bv0-050 | 2 → None | 0.333 → 0.0 |
| bv0-051 | 4 → None | 0.0 → 0.0 |

B1-terms on held-out:

| id | rank B0 → config | Contamination@6 B0 → config |
|---|---|---|
| ho1-003 | None → None | 0.0 → 0.167 |
| ho1-006 | 1 → 2 | None → None |
| ho1-010 | None → 2 | 0.167 → 0.5 |

B1 (all switches) on held-out:

| id | rank B0 → config | Contamination@6 B0 → config |
|---|---|---|
| ho1-006 | 1 → 2 | None → None |

## Held-out set notes for the operator

- ho1-012 「PJI57 能不能直接走 CAN 总线？」: answer is the absence of CANBUS in the PJI57 communication table (only EtherCAT and UART). Retrieval target is right; whether the final answer should be PASS or ESCALATE (absence of information) is a Gate question for B5.
- ho1-001 asks for the drive's peak current; the PJI106 motor table also has 瞬間最大電流 (motor). Labeled answer is the drive (s3).

## Recommendation (operator decides)

Keep `aliases` + `doc_product` on. Keep `terms` off: its BV0 gain is not confirmed by the held-out set, and it raises contamination. Revisit terms only with a narrower list, a weight below 1 or no double counting, and a new held-out set.
