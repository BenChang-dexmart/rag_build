# MVP9 question writing brief: Fact-4 sealed set F3 (2026-11-07)

Read `/data/Dexmart/rag/eval/mvp8_QBRIEF.md` (and through it the mvp7 / mvp6 / mvp3 briefs) and follow it, with these
changes (this file wins):

- Batches and ids: `h10` from the zh docs (ids `q9h10-NNN`), `h11` from the en docs (`q9h11-NNN`), `h12` high-risk
  only, zh and en about half each (`q9h12-NNN`). 100 questions per batch; counts, product spread, high-risk marks,
  fig blocks and conflict tags exactly as in mvp8.
- Corpus: use `/data/Dexmart/rag-post/corpus_v3/src/<doc_id>.md` instead of `/data/Dexmart/rag/corpus_v3/src/`
  (same manuals, newer cleaning). `docs.json`, `product_registry.json` and `CONFIRM.md` stay in
  `/data/Dexmart/rag/corpus_v3/`. Quotes are copied exactly from the rag-post src page.
- Read nothing else under `/data/Dexmart/rag-post/` (only `corpus_v3/src/`). The other read limits of mvp8 still
  apply, plus: do not read `/data/mvp8-sealed/`.
- Extra batch (2026-11-08, after the overlap drop left 171 < 200): `h13`, general set like `h10`/`h11` but zh and en
  docs about half each, ids `q9h13-NNN`, 100 questions, same counts and spread rules. Prefer manual passages and
  pages that earlier question sets are less likely to have used (any topic); the overlap check against all earlier
  sealed sets still runs afterwards.
