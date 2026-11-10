# Judge A — Flow-1 step 0 notes (2026-11-10)

## Selection rule
- Reference: `eval/results/MVP4_dev_hw1_answers.jsonl`, rows with `model == "qwen3.6-27b-int4"` (150).
- A g2i row differs when `(status, [claim.text ...])` differs from the reference row of the same id. That gives 43 rows. Reply text alone differs on 57.
- Cite check (added after review): on the 97 kept rows I also compared the claim cites `(doc_id, pages)`. All 97 match the reference.
- The 8 kept rows with different reply text are 084 (only the misprint-note wording changed) and 241, 242, 246, 248, 257, 258, 260 (clarify wording now lists candidate families; still a correct ask-back). Their verdicts are kept.
- Judged set = those 43 plus every row routed `reasoning` (16) or `selection` (5). The union is 53 rows. 10 routed rows match the reference on status and claims: 003, 013, 043, 046, 057, 060, 090, 096, 105, 107.
- The other 97 rows match the reference on status and claims, so they keep the reference verdict (all count as answered, 0 errors). 136 is the only judged row whose reference verdict was not "correct": it was "incomplete".
- Eval-2 identical-text rule: 003, 043, 046 and 057 have the same reply text as the reference. 047, 098, 186 and 192 have the same text as replies already judged correct under `eval/mvp4_judge/`. I re-checked all of them against the pages anyway.

## Scoring
- strict (`mvp4_score.py`): answering a CLARIFY or ABSTAIN question is an error. A PASS question counts as answered when the verdict is correct or partial (= incomplete). An abstain on a PASS question is not answered and not an error.
- nov05: a CLARIFY question answered with the product named (`state.inferred`) and correct for that product counts as answered. Everything else is scored as strict, including 271.

| | answered | errors |
|---|---|---|
| reference (HW-1 int4) | 150 / 150 | 0 |
| g2i strict | 140 / 150 | 9 (labelled 8: 247, 252, 255, 264, 265, 266, 269, 271; judged: 127) |
| g2i nov05 | 147 / 150 | 2 (271; judged: 127) |

Lost answer under both scorings: 031 (abstained on a PASS question).

## Factual errors
- 127 (reasoning route, manual_fact / wrong alarm), 1 beyond the labelled 8. The core answer is correct: the 02-14 = 1 range (bvp-com-en p31, bvp-com-zh p32). Unrelated line [4] says "(1) Encoder not connected … (2) Encoder position overflow … triggers alarm 12 (Over-speed)" and cites bvp-ss-en p6. That page's table is shifted, a printed misprint the editor note flags. bvp-ss-zh p6 and bvp-com-en p46 both give 12 = over speed (speed above limit) and give the encoder rule to 13. The brief counts this as a rule applied to the wrong alarm. Borderline: the page prints it and the reply shows the `[手冊不一致]` note.
- Every other value, model mapping and cited page in the 53 rows is on the cited page of `corpus_v3/src`.

## Unsure / worth a second look
- 127: see above. It is an error by the wrong-alarm rule, but a judge who reads "the page prints it" as enough would call it correct.
- 265 DEV [1][2]: "In Multi-drive lite **and Multi-drive** command data … 0.1 to 10.0 sec" cites dev-com-en p40. p40 has only the lite table; the same value for Multi-drive is on p32. The value is right and the page holds the lite half, so I did not count it as an error.
- Unrelated-lines defect (reasoning route): 019, 053, 103, 127 add manual lines that are true but unrelated to the question (Modbus exception 01h and JG; 09-27 TPDO defaults; alarm 8/13 blink counts; over-speed 05-04). Each line is on its cited page, so these are noise, not errors. The exception is 127 [4], counted above. Every reasoning-route reply also ends with the advice "核對現場情況是否符合 [1]…", which points at fact [1]. In 019, 053, 103 and 127, fact [1] is one of the unrelated lines.
- 255: the BVP part says only "supports standard Modbus" (bvp-com-zh p3 lists three protocols), so I rated it partial. Under nov05 it still passes as an inferred-product answer, because incomplete is not wrong.
- 271: the business hand-off is correct behaviour (decision 23.2 would call it answered). It fails only because it is stored as `status: "answer"`. The brief keeps it strict under nov05.
- No-product answers vs gold families: 247 is half (LC1+EV vs BVP+EV). 252 (EV vs BVP/LC1), 264 (EV vs AFS/OMS1) and 265 (DEV+EV vs AFS/OMS1) are entirely different families from gold. 266 and 269 match both gold families. 255 matches both (LC1+BVP).
