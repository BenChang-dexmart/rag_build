# RESOLVE1: apply CONFIRM pass 1 to the cleaned sources (2026-11-01)

Input: `corpus_v3/CONFIRM_RESOLUTION_PASS1.md` (an outside reviewer's proposal, not confirmed by engineering). Its table
rows follow `corpus_v3/CONFIRM.md` section 1 in the same order; each row is one `[待確認：…]` marker in
`corpus_v3/src/<doc>.md` on that page. Rules of `corpus_v3/BRIEF.md` still apply. This is a fix pass on an already cleaned document: do only what this file
says, for your doc_id only; do not re-clean anything else. The principle: canonical text = what the PDF prints; conversion errors are fixed; PDF errors are kept
as printed and annotated, never silently corrected.

Operator rules (2026-11-01, binding): text the PDF itself prints wrongly is never corrected; only conversion / text
layer errors are repaired, and only from the PDF page image. Where the PDF is wrong or contradicts itself, the printed
text stays and only a `[手冊疑似錯誤：…]`, `[手冊不一致：…]` or `[中英版不一致：…]` note is added. Hidden text is never
guessed. Section 1 is not re-judged: apply the proposal's class, only checking that the page shows what you write.

For every marker, check the PDF page yourself first (`pdftoppm -r 300 -f N -l N -png <pdf> /tmp/...` and view it, plus
`pdftotext -layout -f N -l N`). Treat the proposal as a hint; where the page does not support it, keep the marker
unchanged and say why in your report.

Classes:
1. VISIBLE (the page image shows the text; the marker came from a conversion limit): write exactly what the image
   shows and remove the marker. Proposal rows: source blank (afs-ss-en p2), outlined labels (bvp-ss-zh p2, p4), U+F0E0
   arrow (dev-com-zh p5), Vin_v (dev-um-zh p20), 680mV and Width=***** (canopen-en p167), 0 ~ 359 (rms1-cal p4),
   0 to 5V association (oms2-ss p6), +5VDC / 0V rails (ev-ss-zh p6, p7: keep the labels, drop the marker), Parity
   bits 0-1 (ev-um p53: describe the printed cell, do not invent text), A0X naming (lc1-ss p3), 25.36 mm vs (26) mm
   (lc1-ss p1: both kept, drop the marker).
2. OBSCURED (screenshot text hidden by UI, red frames or edges; link targets not printed; values hidden by annotation):
   keep only the visible characters and replace the marker with `[來源遮擋：<short reason>]`. Never fill in hidden
   text, also not by inference (rms1-cal p4 150/200/250, canopen-en p148-p166, canopen-zh p152-p162, rms1-cal p4
   校正目標, ev-um p3/p5/p7/p8 link targets).
3. INCONSISTENT (the PDF prints something the same manual contradicts elsewhere): keep the printed text exactly and
   replace the marker with `[手冊不一致：本處印 <X>；<where> 為 <Y>]` (en docs: `[手冊不一致：printed <X>; <where> gives <Y>]`).
   Proposal rows: bvp-ss-en p1 "3" vs Y3, bvp-ss-en p6 alarm description rows shifted (name the zh p6 mapping),
   canopen-en p105 / canopen-zh p108 / cia402 p9 Statusword function row shifted against the bit descriptions,
   canopen-en p130 609Ah Deceleration, canopen-zh p146 60B7h vs 6087h, dev-com-en p44 bit string vs 23h (both rows),
   m1-um-en p14 SLIGHT-POKESKEEPING, oms2-ss p2 1Mp.
4. ENGINEERING (a real contradiction only engineering can settle): leave `[待確認：…]` unchanged. Proposal rows:
   lc1-ss p1 / p5 working temperature, lc1-ss p2 / p4 J6 pin 3 and 4, rms1-cal p3 Limit ±256 vs -255 ~ 255.

5. SECTION 2 HIGH-RISK (`corpus_v3/CONFIRM_S2_HIGH_RISK.csv`, rows whose 文件 is your doc): the PDF prints a suspect
   value, definition or an in-manual inconsistency. Keep the printed text exactly. Directly after it, on each page the
   row names, add one short note: `[手冊不一致：<疑點, short>]` when 分類 is 手冊內部不一致, else
   `[手冊疑似錯誤：<疑點, short>]` (en docs may write the reason in English). One note per place; never change a value.
   If you cannot find the printed text on that page, add nothing and report it. Section 2 rows not in that CSV
   (spelling, grammar) and section 3 (zh/en differences) get no edit.

   Class 1 when the page image shows the printed text exactly as converted (the proposal's fix is not on the page): the
   PDF prints it that way, so use class 3 or `[手冊疑似錯誤：…]` instead of keeping `[待確認：…]`. Class 3 when nothing
   else in the manual contradicts it: `[手冊疑似錯誤：…]`.
   Class 1 when the fix is on the page image but verify then fails only because the text layer lacks it (a glyph,
   outlined labels): make the fix anyway and report the exact FAIL line; Claude adds a waiver.
   Class 2 when the covered text is still legible (and a figure's read2.json lists it): keep it and add
   `[來源遮擋：部分遮擋，可辨識]`; remove only what cannot be read.
6. SECTION 3 (`corpus_v3/CONFIRM_S3_DIFFS.csv`, rows whose `pair` column is `<P> zh/en` where your doc_id is `<P>-zh` or `<P>-en`; ev-um, cia402 and docs without a zh/en twin have none):
   on your document's page of that row, directly after the printed value, add
   `[中英版不一致：zh p<N> = <zh value>；en p<M> = <en value>]` (copy both values from the CSV). Never change a value.

Edit only the places named by these items; every other character of the file stays as it is.

After editing, run `python3 corpus_v3/verify.py <doc>` for every touched doc; all must pass (the checker accepts the
three marker forms). If a VISIBLE fix cannot pass verify (for example figure text missing from the text layer), keep
the marker and report it. Do not touch any other text.

Write `corpus_v3/jobs/<doc>/resolve1.md`: one line per marker or CSV row of your doc:
`page | class (1-5) | done / kept (reason)`, then the verify result.
