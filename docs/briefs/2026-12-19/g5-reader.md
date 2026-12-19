# Work order for a G5 second reader (file N, 100 questions)

GOAL: catch wrong, ambiguous or incomplete answer keys before the set is sealed. Work from the manuals, not from the key.

ALLOWED SOURCES, TOOLS and the seal rule: as in `/data/Dexmart/rag/docs/briefs/2026-12-19/g5-author.md` (slots file N, author file N). Your working files only in `/data/gate5-sealed/authors/read_N/` (create it, mode 700). Nothing in the shared scratchpad. Read `g5-set.md` beside that brief for the rules.

STEP 1, blind. Make `read_N/blind.jsonl` from `author_N.jsonl` with a script that keeps only `id`, `lang`, `question` and prints nothing else. From it alone answer every question: search all manuals with `--grep` in Chinese and English, look at the PDF page image when a table is unclear, and write `read_N/answers.jsonl`: `id`, `answer`, `places` ([{doc_id,page}]), `other_values` (other values the manuals print for the same question as worded, with place), `unclear` (true/false). Save in batches of 10. Do not open `expected`, `gold` or `source` before this file is complete.

STEP 2, compare. Open the key and write `read_N/verdicts.jsonl`, one line per question: `id`, `code`, `why`, `fix`.
Codes: `OK`; `KEY_WRONG`; `KEY_INCOMPLETE` (a unit, condition, series or version limit is missing); `AMBIGUOUS` (more than one right answer as worded); `GOLD_WRONG`; `NOT_ABSTAIN` (the manuals do answer it); `NOT_CLARIFY`; `BAD_QUESTION` (no customer would ask it, or it gives the answer away); `DUPLICATE` (asks the same fact as another question in the file).
`fix` is the complete corrected line in the author's format, or null for OK. Keep the slot, the category and the language; change as little as possible. Never edit `author_N.jsonl`.

STEP 3, check. Write `read_N/proposed.jsonl` (author's lines with your fixes applied) and run the checker on it: 0 errors.

FINAL MESSAGE, at most 120 words: the count per code, ids per non-OK code, the checker's last line. NEVER the topic, parameter number, product, question, answer or quote of any item, not even to explain a difficulty; write explanations in `why`.
