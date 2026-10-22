# S5 (step 5 chunking) — results

Config: adopted B1-aliases+doc_product unless stated. Ranks are within the top 6 (`None` = not in top 6). EvidenceMRR / EvidenceHit count a returned unit only if it is in a relevant section and contains the entry's `evidence` string (MILESTONES S5 rule 2). Score changes from rule 1 do not block; candidates follow rule 4.

## Rule 1: table glue and tail merge (adopted by operator decision)

Compared: eval/results/B1.json at 0d8275e (evidence metric, before rule 1) and at 847a3d3 (after rule 1).

| set | MRR | EvidenceMRR | Hit@1 | EvidenceHit@3 | ReturnedChars@6 |
|---|---|---|---|---|---|
| bv0 | 0.537 → 0.519 | 0.484 → 0.484 | 0.447 → 0.425 | 0.596 → 0.596 | 5622 → 5826 |
| holdout | 0.375 → 0.375 | 0.375 → 0.375 | 0.250 → 0.250 | 0.417 → 0.417 | 5507 → 5592 |

Per question (adopted config; B0 shows only bv0-006):
- bv0-006 (SDO abort code): section rank 1 → 2, evidence rank None → 3. The intro 「d ： Abort Code …」 now sits with the abort-code table, so a chunk holding the answer reaches the top 6. A gain in evidence, even though the section rank drops by one.
- bv0-052 (PJI78 附線): rank 3 → None, evidence 3 → None. The answer line 「Standard accessories include …」 was a 64-character chunk of its own; the tail merge put it into the 1548-character spec-table chunk of the same section, and BM25 length normalization lowers that chunk. The line belongs to that section, so the merge is correct as evidence; the ranking loss is a lexical-scoring effect for the dense lane (stage 8) and rerank (stage 13) to recover, not a reason to keep 34–83-character fragments.

Net: BV0 EvidenceMRR unchanged; section MRR drops 0.018 from these two questions.

## Rule 3 candidates vs the rule-1 chunks (rule 4 decides)

| candidate | chunks | bv0 EvidenceMRR | holdout EvidenceMRR | bv0 ReturnedChars@6 | adopt |
|---|---|---|---|---|---|
| baseline (rule 1) | 311 | 0.484 | 0.375 | 5826 | – |
| (a) soft target 800 | 348 | 0.470 | 0.378 | 4850 | no (dev −0.014) |
| (b) page split | 322 | 0.480 | 0.375 | 5787 | no (dev −0.004) |
| (c) parent/child | 251 sections | 0.442 | 0.294 | 8579 | no (dev −0.042) |

Per question, evidence rank (adopted config):
- (a) soft800: 5 BV0 changes, 0 better, 4 worse (bv0-019 6 → None, bv0-028 2 → 5, bv0-029 5 → 6, bv0-049 3 → 5); holdout ho1-004 4 → 3, ho1-002 4 → 5. Smaller chunks split context that BM25 matched together; CorrectProduct@1 rises 0.769 → 0.808 but evidence falls.
- (b) page split: 11 more chunks (TwinCAT p149–167 and similar), one change: bv0-028 2 → 3. The many-page chunks are screenshot walkthroughs no question needs split; P1 item 31 is closed with page split not adopted.
- (c) parent/child: 22 BV0 changes, 7 better (e.g. bv0-006 3 → 1, bv0-015 None → 1), 15 worse (e.g. bv0-007, bv0-012, bv0-013 → None); holdout 4 worse. Single blocks are too short for BM25: one block that repeats the query terms (a table row, a short heading) wins its section over the block that answers. With B0 the picture differs (EvidenceMRR 0.378 → 0.411), so parent/child may be worth re-testing with the dense lane (stage 8), where short children are the usual design; it also returns 47% more text.

## Observation outside S5 scope

B1 with `terms` on (B1 config) now scores BV0 EvidenceMRR 0.556 vs adopted 0.484, holdout 0.340 vs 0.375. `terms` was turned off at B1 (2026-10-20) on the pre-S4 corpus. Re-deciding it is a B1 / Planned-order decision for the operator, not a chunking change.
