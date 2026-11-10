# MVP10 question writing brief: Flow-1 sealed set, fact part (2026-11-11)

Read `/data/Dexmart/rag/eval/mvp9_QBRIEF.md` (and through it the mvp8 / mvp7 / mvp6 / mvp5 / mvp3 briefs) and follow it,
with these changes (this file wins):

- Batches and ids: `h14` from the zh docs (ids `q10h14-NNN`), `h15` from the en docs (`q10h15-NNN`), `h16` high-risk
  only, zh and en about half each (`q10h16-NNN`), `h17` general set, zh and en docs about half each (`q10h17-NNN`).
  100 questions per batch; counts, product spread, high-risk marks, fig blocks and conflict tags exactly as in mvp8
  (`h14`, `h15`, `h17` as mvp8's general set; `h16` as mvp8's high-risk set).
- Corpus: `/data/Dexmart/rag/corpus_v3/src/<doc_id>.md` (it now holds the newer cleaning that mvp9 read from
  `rag-post`; ignore mvp9's corpus line). `docs.json`, `product_registry.json` and `CONFIRM.md` are in
  `/data/Dexmart/rag/corpus_v3/`. Quotes are copied exactly from the src page.
- Working directory: `/data/mvp10-sealed/jobs/<batch>/` (create it); write `questions.jsonl` and `final.md` there and
  nothing anywhere else.
- Prefer manual passages and pages that earlier question sets are less likely to have used (any topic): late pages,
  small tables, notes under tables, figure blocks. An overlap check against all earlier sets runs afterwards and
  drops repeats.
- Read limits of mvp8 still apply, plus: do not read `/data/mvp9-sealed/`, `/data/flow1-sealed/`, anything under
  `/data/Dexmart/rag-flow1/` other than this file, `/data/Dexmart/rag/llm1_prompts/`, `/data/Dexmart/rag/docs/`, or
  any other batch's directory under `/data/mvp10-sealed/`.
- The checker is `/data/Dexmart/rag/eval/check_mvp_questions.py` (run it from `/data/Dexmart/rag`; do not edit it).
- `final.md` and your final message: counts only (per language and category, high-risk marks, fig blocks, conflict
  ids, the checker's last line). Never repeat question text.
