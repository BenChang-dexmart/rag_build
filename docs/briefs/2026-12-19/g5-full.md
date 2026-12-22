# Work order: full re-read of the G5 set (part N of 4, 100 questions each)

Why: the spot check of 40 found 3 defective keys (line 1), so every question is read again against the PDF page image.

Rules, tools, allowed sources and codes: `g5-set.md`, `g5-author.md`, `g5-reader.md` beside this file. Your folder `/data/gate5-sealed/authors/full_N/` holds `blind.jsonl` and `key.jsonl`. Working files only there. Keep command output short (under 20 kB a call): long output is auto-saved outside the sealed folder.

For every question, in batches of 10, saved after each batch:
1. From `blind.jsonl` find the answer yourself: `--grep` all manuals in Chinese and English, then open the PDF page image of the place.
2. Then read its line in `key.jsonl` and judge every clause of `expected` separately, side statements included (what other series or versions do, what is not written, units, limits). A clause that is not proven by a page you saw is removed or corrected.
3. Ask what else a correct system could answer to this wording: another series, axis, version, language edition, or section with another value. If there is one, the question must name the limit, or `expected` must accept it in words.
4. Write `verdicts.jsonl`: `id`, `code`, `pages_seen`, `why`, `fix` (the full corrected line or null).
Then write `final.jsonl` (100 lines, fixes applied) and run the checker on it: 0 errors.

FINAL MESSAGE, at most 100 words: count per code, ids of non-OK, checker's last line. Never a topic, product, parameter, question, answer or quote.
