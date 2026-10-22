# S4 (step 4 document structuring) — per-question score changes

Compared: eval/results at 9ebba63 (S4 spec, before any S4 code) and at 7d3a5bd (end of S4, after both review rounds; section ids in the top-3 column are from that commit). Only the adopted config B1-aliases+doc_product is listed. Ranks are the first relevant hit in the top 6 (`None` = not in top 6). Score changes do not block (MILESTONES S4 rule 12).

Overall, adopted config, before → after:

| set | Hit@1 | Hit@3 | Hit@6 | MRR | CorrectProduct@1 | Contamination@6 |
|---|---|---|---|---|---|---|
| bv0 | 0.532 → 0.447 | 0.596 → 0.638 | 0.723 → 0.702 | 0.585 → 0.537 | 0.846 → 0.769 | 0.122 → 0.147 |
| holdout | 0.250 → 0.250 | 0.500 → 0.417 | 0.583 → 0.583 | 0.382 → 0.375 | 0.625 → 0.625 | 0.062 → 0.104 |

| set | question | rank before → after | CorrectProduct@1 before → after | top-3 after |
|---|---|---|---|---|
| bv0 | bv0-003 PJI78 減速比 | 1 → 2 | True → False | mit s017, pji78 s000, canopen s118 |
| bv0 | bv0-007 參數 09-26 | 4 → 2 | – | canopen s097, s076, s037 |
| bv0 | bv0-012 07-23 單位 | 4 → 3 | – | canopen s191, s089, mit s017 |
| bv0 | bv0-024 OMS1 電源接頭 | None → None | False → True | pji78 s002, canopen s083, s074 |
| bv0 | bv0-025 PJI57 最大扭力 | 1 → None | True → True | pji57 s001, canopen s040, s056 |
| bv0 | bv0-031 PJI57 減速比 | 1 → 2 | True → False | mit s017, pji57 s000, canopen s118 |
| bv0 | bv0-034 OMS1/OMS2 額定電流 | None → None | True → True | pji106 s000, pji57 s000, canopen s177 |
| bv0 | bv0-049 PJI57 20 Nm 連續 | 1 → 3 | True → False | pji78 s000, pji106 s002, pji57 s000 |
| bv0 | bv0-050 PJI57 UART 第 2 腳 | 1 → 1 | True → True | (Contamination@6 0 → 0.17) |
| bv0 | bv0-051 PJI57 IO 第 8 腳 | 1 → 1 | True → True | (Contamination@6 0 → 0.17) |
| bv0 | bv0-052 PJI78 附線 | 4 → 3 | True → True | pji78 s001, s004, s007 |
| holdout | ho1-002 PJI57 減速比 | 2 → 4 | False → False | canopen s118, pji57 s001, canopen s157 |
| holdout | ho1-003 OMJ1 連續扭力 | 3 → 2 | True → True | pji57 s013, s000, canopen s021 |
| holdout | ho1-004 PJI78 24V | 4 → 4 | False → False | (Contamination@6 0.17 → 0.33) |

Causes:
- Every regression is a PJI spec-table question (bv0-003, bv0-025, bv0-031, bv0-049, ho1-002). Before S4 the spec table shared one preamble chunk with the drawing title block, which contains the part number (`PART NO. PJI57-T5R10N-…`). The question's product token (`PJI57`, `PJI78`) matched that part number, so the spec chunk won. S4.3 (operator 「前言區規則」) puts the title block in the 「圖面」 section, so the spec-table chunk no longer has the product token:
  - the MIT 「相關參數」 chunk (also about 減速比) ranks above it (bv0-003, bv0-031);
  - for bv0-025 the drawing chunk, which has the part number, ranks first and the spec table falls out of the top 6;
  - bv0-049 and ho1-002 move down for the same reason.
- The product token was an accident of page layout, not evidence about the spec table. The fix is B4 (product filter, and the BM25-side document/product prefix ablation, P1 item 38 (d)), not putting the title block back into the spec evidence.
- Gains: bv0-007 (S4.5: the ch16 TOC list no longer dilutes its section), bv0-012 and bv0-052 (smaller, more focused sections after S4.3/S4.4), bv0-024 (the PJI78 「接頭形式…」 section now ranks first, so CorrectProduct@1 is right, though it is not the ground-truth section).
- Contamination@6 rises on bv0-050, bv0-051 and ho1-004: the new spec-table and drawing chunks of the other PJI products enter the top 6. B4 product filtering removes them.

Section path in the search text (S4.2 ablation, config S4-adopted+path vs adopted):

| set | Hit@1 | Hit@3 | Hit@6 | MRR | Contamination@6 |
|---|---|---|---|---|---|
| bv0 | 0.447 → 0.447 | 0.638 → 0.638 | 0.702 → 0.702 | 0.537 → 0.535 | 0.147 → 0.154 |
| holdout | 0.250 → 0.167 | 0.417 → 0.417 | 0.583 → 0.583 | 0.375 → 0.333 | 0.104 → 0.083 |

Per question: bv0-007 2 → 3, bv0-015 None → 4, bv0-019 6 → None, ho1-007 1 → 2. With B0 the path also lowers BV0 MRR (0.424 → 0.415) and holdout Hit@6 (0.417 → 0.333). The path is not adopted; it stays chunk metadata. The 12-question holdout makes one question about 0.08, so the holdout change alone would be noise, but no set shows a gain.
