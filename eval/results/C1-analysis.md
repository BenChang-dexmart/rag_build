# C1 (step 3 cleaning) — per-question score changes

Compared: eval/results at 7d78079 (before C1) and after 0e6adc3 plus follow-up (table-row space rule). Only B0 and the adopted B1-aliases+doc_product are listed. Ranks are the first relevant hit in the top 6 (`None` = not in top 6). Score changes do not block (operator 2026-10-22, 「只報告，不擋」).

| config | set | question | rank before → after | CorrectProduct@1 before → after | top-1 after |
|---|---|---|---|---|---|
| B0 | bv0 | bv0-023 | None → None | True → False | canopen s097 |
| B0 | bv0 | bv0-030 | 2 → 3 | – | canopen s167 |
| B0 | holdout | ho1-010 | 6 → 3 | True → False | canopen s074 |
| adopted | bv0 | bv0-022 | 5 → 3 | True → True | pji106 s012 |
| adopted | bv0 | bv0-023 | None → None | True → False | canopen s074 |
| adopted | bv0 | bv0-024 | 4 → None | True → False | canopen s083 |
| adopted | bv0 | bv0-030 | 2 → 3 | – | canopen s167 |
| adopted | bv0 | bv0-052 | None → 4 | True → True | pji78 s000 |
| adopted | bv0 | bv0-053 | 6 → 5 | True → True | pji78 s000 |
| adopted | holdout | ho1-001 | 5 → None | True → True | pji106 s000 |
| adopted | holdout | ho1-003 | 6 → 3 | True → True | pji57 s011 |
| adopted | holdout | ho1-010 | 4 → 1 | True → True | pji78 s002 |

Causes:
- Every changed question except bv0-030 asks about a PJI product. In the PJI documents C1 removed 14 running page headers (`OMJ1/OMS1/OMS2 - Joint Motor Servo Drive`) and 8 spaces. The headers were `##` lines, so every PJI chunk carried the product name in its heading prefix. Without them:
  - questions naming the product only by its drive name (bv0-023, bv0-024: 「OMS1 …」) lose that token match, and a CANopen chunk that mentions OMS1/OMSX ranks first (CorrectProduct@1 lost);
  - PJI chunks are shorter and sections regroup (pji78 has one section less), which moves other PJI questions up or down (bv0-022, bv0-052, bv0-053, ho1-001, ho1-003, ho1-010).
- bv0-030 (CANopen): a CANopen chunk whose fake spaces were removed now matches the query bigrams and is inserted above the relevant chunk.

Product mix-ups from removed running headers are addressed by B4 product filtering (Planned order), not by keeping page headers in the evidence.

Follow-up (655507d, a1d9a5f: orphan table separators, MIT 「Model: [Subject]」): no rank or metric changed. ho1-004 (B0 and B1-doc_product) keeps its rank; its 6th result changed from canopen s167 to mit s015, because the MIT section lost 6 header lines and one separator and is shorter, so BM25 length normalization raises it.
