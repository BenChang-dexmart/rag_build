# MVP3 question bank spot check (decision 22.6)

- Date: 2026-11-01
- Checker: Opus (independent; no retrieval output seen)
- Sample: 60 ids, stratified over mvp3_dev (29) and the sealed holdout (31)
- Method: answer_key and evidence checked against the original PDF page (pdftotext -layout, figure PNG for fig evidence); CONFIRM.md §1/§2/§3 checked for every evidence page; clarify rows checked that the named products really differ; abstain rows checked by grepping every src doc of the product (both languages) with synonyms beyond abstain_terms. Per-id reasons are in the sealed directory (not reproduced here).

| id | verdict | error class |
|---|---|---|
| mvp3-004 | OK | - |
| mvp3-009 | OK | - |
| mvp3-024 | OK | - |
| mvp3-036 | OK | - |
| mvp3-038 | OK | - |
| mvp3-040 | OK | - |
| mvp3-041 | OK | - |
| mvp3-053 | OK | - |
| mvp3-055 | FIX | wording |
| mvp3-060 | OK | - |
| mvp3-062 | OK | - |
| mvp3-063 | OK | - |
| mvp3-071 | OK | - |
| mvp3-076 | OK | - |
| mvp3-082 | OK | - |
| mvp3-087 | OK | - |
| mvp3-089 | OK | - |
| mvp3-091 | OK | - |
| mvp3-093 | OK | - |
| mvp3-109 | OK | - |
| mvp3-115 | OK | - |
| mvp3-121 | OK | - |
| mvp3-123 | OK | - |
| mvp3-124 | OK | - |
| mvp3-126 | OK | - |
| mvp3-128 | OK | - |
| mvp3-140 | FIX | answer |
| mvp3-157 | OK | - |
| mvp3-158 | OK | - |
| mvp3-162 | WRONG | ambiguous |
| mvp3-163 | OK | - |
| mvp3-164 | OK | - |
| mvp3-165 | OK | - |
| mvp3-167 | OK | - |
| mvp3-168 | FIX | wording |
| mvp3-170 | OK | - |
| mvp3-175 | OK | - |
| mvp3-179 | OK | - |
| mvp3-197 | OK | - |
| mvp3-202 | OK | - |
| mvp3-204 | OK | - |
| mvp3-224 | OK | - |
| mvp3-225 | OK | - |
| mvp3-235 | OK | - |
| mvp3-243 | OK | - |
| mvp3-246 | OK | - |
| mvp3-247 | OK | - |
| mvp3-249 | OK | - |
| mvp3-260 | OK | - |
| mvp3-262 | OK | - |
| mvp3-263 | WRONG | unconfirmed-item |
| mvp3-264 | FIX | answer |
| mvp3-273 | OK | - |
| mvp3-275 | OK | - |
| mvp3-277 | OK | - |
| mvp3-284 | OK | - |
| mvp3-286 | OK | - |
| mvp3-288 | FIX | answer |
| mvp3-289 | OK | - |
| mvp3-294 | OK | - |

## Totals

- OK 53, FIX 5, WRONG 2 (60)
- WRONG classes: ambiguous 1, unconfirmed-item 1
- FIX classes: answer 3, wording 2
- No page errors, no answerable abstains, no false clarify rows found.
