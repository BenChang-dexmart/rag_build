# Flow-1 step 0 — judge B notes (2026-11-10)

## Selection rule
A g2i row (`gpu_job/reason1_out/night_2026-11-06c/dev150_off_qwen3.6-27b-int4_g2i.jsonl`) is judged when
`(status, [claim texts in order])` differs from the `qwen3.6-27b-int4` row of the same id in
`eval/results/MVP4_dev_hw1_answers.jsonl` (43 rows; sorted claim lists give the same 43), plus every row routed
`reasoning` (16) or `selection` (5). Union = 53 rows (43 + 10 reasoning/selection rows whose claims match the reference).
The other 97 rows match the reference in status and claims, so they keep the reference verdict (all answered, 0 errors).
14 rows differ only in reply text: 013, 060, 090, 096, 105, 107 (judged as reasoning/selection) and 084, 241, 242, 246,
248, 257, 258, 260 (fact route, same claims/status, not judged).

## Method
Every value, mapping and cited page was checked on `corpus_v3/src/<doc>.md`. The reference reply was not used as truth.
Verdict scale: correct / partial (= mvp4 "incomplete") / wrong / no_answer_ok / no_answer_bad.
Reasoning-route "手冊依據" lines that are true but unrelated to the question (019, 053, 103, 127) count as noise, not
errors (mvp4 rubric: extra true sentences are fine). The generic line "建議檢查：核對現場情況是否符合 [1]…" states no fact.

## Totals (dev150, 150 rows)
| scoring | answered | errors |
|---|---|---|
| reference HW-1 int4 | 150 | 0 |
| g2i strict (`mvp4_score.py`) | 141 | 8 (247, 252, 255, 264, 265, 266, 269 answered CLARIFY; 271 answered ABSTAIN) |
| g2i 11-05 reading | 148 | 1 (271) |
Lost answer in both: 031 (abstained on a PASS question). Confirmed factual errors in content: 0.

## Unsure / worth a second look
- 020: correct value, but the cited page canopen-zh p87 is the OMSX OD table, while the question asks about BVP (BVP table p76, same value). I did not count it as wrong_page because the claim names no product and the page holds it.
- 019: [7] cites the same mapping from p87 (OMSX OD); same reasoning.
- 127: line [4] repeats the bvp-ss-en p6 misprint (encoder-fault text printed under code 12 Over-speed) with its 手冊不一致 note. Faithful to the printed page, but misleading and unrelated to the question.
- 271: a correct sales hand-off. It fails both scorings only because business replies use `status: "answer"` (Flow-1 item 9 would fix this).
- 252 / 264 / 265: values correct for the inferred family, but the family is not one of the gold families. They pass the 11-05 reading as written; under the stricter Fable 11-05 view of 「答錯產品」 they would fail.

## Extra checks
- The 8 text-only rows not judged: 241, 242, 246, 248, 257, 258, 260 are clarify replies that list candidate series and state no fact; 084 differs only in the wording of the misprint note on the -32767~+32768 range. All are wording only, so the reference verdicts stand.
- Decision 25.5 (EV spec sheet: zh is the authoritative edition): 264/266/269 cite ev-ss-en p3; ev-ss-zh gives the same values (85~3500 / 10~3500 r/min, 5~60 VDC, 80 mA), so the 11-05 "correct for the named family" verdict holds.

## Process disclosure
The session scratchpad root is shared with another judge process. My first input dump there was overwritten by another process's dump, and I read part of it (questions, replies, claims, advice; no verdicts) before moving to a private subfolder. My verdicts come from my own manual checks.
