# MVP5 question writing brief: high-risk holdout (PH-4, 2026-11-02)

Read `/data/Dexmart/rag/eval/mvp3_QBRIEF.md` first. Follow it, with the changes below. Where the two disagree, this
file wins.

## What changes

- All questions are sealed. Nobody fixes them later, and the developer never reads them.
- Your batch is `h1` (zh: write from the zh docs) or `h2` (en: write from the en docs). Ids are `q3h1-NNN` or
  `q3h2-NNN`. Every question is in your batch's language. Ignore `mvp3_plan.json`; use the counts below.
- Docs by language are in `corpus_v3/docs.json` (`lang`).

## Counts per batch (50 questions)

| category | count | what |
|---|---|---|
| value, high-risk | 20 | wiring and pins (connector, pin number, signal, wire colour, terminal), voltage / current / power ratings and limits, protection and alarm thresholds (over-voltage, under-voltage, over-current, over-temperature, trip levels, delays) |
| setup, high-risk | 8 | protection or alarm settings: which parameter / object sets a limit, its range or unit, how to clear or reset an alarm, a wiring step |
| meaning, high-risk | 7 | what an alarm, error code, LED pattern or protection signal means |
| value / meaning / setup, other | 7 | any other fact, as in mvp3_QBRIEF |
| clarify | 4 | as mvp3_QBRIEF rule 6, on a high-risk topic |
| abstain | 4 | as mvp3_QBRIEF rule 7, on a high-risk topic (a rating, certification or protection the manuals do not state); 4 different products |

- In `notes`, start each high-risk question with `risk:wiring`, `risk:rating` or `risk:protection`.
- Spread the 42 answerable questions over at least 10 of your batch's docs, early, middle and late pages. At least 6
  use a fig block as evidence (wiring diagrams, pin tables in figures).
- Conflict-tagged questions: 2 or 3 per batch (mvp3_QBRIEF rule 5).

## Wording

Customer voice is required (mvp3_QBRIEF rule 1), and harder than usual:

- At least half of the questions say the fact in words that share few key words with the manual: describe the
  situation ("馬達一直跳過電流", "drive shuts off when the battery sags, at what voltage"), not the parameter name.
- At least 10 contain a typo, a loose model name or a unit written differently (`48v`, `0.5 A` vs `500mA`).
- No question copies a manual sentence.

## Do not reuse old questions

You cannot see the old question sets, and you must not look for them. The checker run below does not compare with
them; the developer runs a separate overlap count afterwards and drops questions whose evidence repeats an old one.
To keep that loss small, prefer facts a customer asks about but a quick reader would skip: notes under tables, figure
labels, footnotes, the second half of long tables.

## Check, then finish

Same as mvp3_QBRIEF ("Check, then finish"). `final.md`: batch id, counts per category, conflict ids used, number of
fig-block questions, the checker's last line. No question text in `final.md`.
