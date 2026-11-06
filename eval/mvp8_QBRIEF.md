# MVP8 question writing brief: Fact-2 sealed set F2 (2026-11-06)

Read `/data/Dexmart/rag/eval/mvp7_QBRIEF.md` (and through it `eval/mvp6_QBRIEF.md`) and follow it, with these
changes (this file wins):

- Batches and ids:
  - `h7`: write from the zh docs. Ids `q8h7-NNN`.
  - `h8`: write from the en docs. Ids `q8h8-NNN`.
  - `h9`: high-risk only (wiring, voltage, current, protection settings), zh and en docs about half each. Ids `q8h9-NNN`.
  - 100 questions per batch.
- Spread by product, not by page count. The 12 product ids in `corpus_v3/docs.json` are afs, bvp, canopen,
  cia402, dev, ev, lc1, m1, oms1, oms2, omx, rms1 (canopen and cia402 count as products). In each batch, every
  product gets at least 3 answerable questions and no product more than 10. Where a product has a zh and an en
  manual, use both across the batches.
- Counts per batch replace the mvp5 table (100 questions each):
  - `h7` and `h8` (general set, any topic): value 48, setup 20, meaning 17, abstain 12, clarify 3. Topics as in
    `mvp3_QBRIEF`; about 10 of the answerable ones may be high-risk.
  - `h9` (high-risk set): value high-risk 48, setup high-risk 20, meaning high-risk 17 (topics as the mvp5
    high-risk rows), abstain 12 and clarify 3 on high-risk topics.
- Mark every high-risk question in `notes` with `risk:wiring`, `risk:rating` or `risk:protection` (mvp5 rule).
  At least 60 high-risk questions over the three batches.
- Use at least 15 fig blocks as evidence per batch. Conflict-tagged questions: 4 to 6 per batch (mvp3 rule 5).
- Write the way a customer types (as in mvp7). Each answerable question has one checkable fact, with the quote
  copied exactly from the cited page.
- Use only this brief chain and the corpus. Do not read any file under `/data/Dexmart/rag/reviews/`,
  `/data/Dexmart/rag/gpu_job/`, `/data/Dexmart/rag/eval/results/`, `/data/Dexmart/rag-post/`, or any
  `/data/*-sealed/` folder other than your own working directory.
