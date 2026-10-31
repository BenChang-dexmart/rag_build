<!-- corpus_v3 spot check (Opus), pages 16-47, 2026-11-01; original report copied verbatim -->
# Spot check dev-com-en

Result: 🔴 2 · 🟡 2

Pages checked: 16–47 (every page, every table row, compared against the PDF text layer and 110 dpi renders; merged cells checked on the renders), plus the earlier 🟡 fixes on p3, p11–p14.

Earlier fixes confirmed:
- p11→p12 and p13→p14 split rows carry register, ID, 09-17 setting and field name (0000h/01/0 to 3/M1 motor state; 0016h/23/3/M2 Hall count).
- p13: the "opposite." continuation row of 000Bh/12 now comes first.
- p3-f1 lists both the Unicast and the Broadcast diagram.

## Findings

### 1. 🔴 p28–29: merged description cell not copied to NET-X8 to NET-X14 (R6a)
- src.md: rows 09-09 to 09-13 (p28) and 09-14, 09-15 (p29) have an **empty** Description cell. Rows 09-01 to 09-08 do have the full list.
- PDF: one merged Description cell covers 09-01 to 09-15 and runs across the page break ("NET-X input function setting … 0: NC1: START/STOP (FWD) … 21: EXT-ERROR … Function value + 100/+200 … Ex: 102 is ALM-OUT for M1 only.").
- Impact: a question about the setting values of parameters 09-09 to 09-15 (NET-X8 to X14 function) finds no allowed values.

### 2. 🔴 p41: Use condition of ISTOP lost (R6a)
- src.md: `| ISTOP | 00h | 0 | Stop immediately. |  | 0 |`, so the Use condition is empty.
- PDF: one merged Use-condition cell, "Drive enable (Enable ON) / FREE = OFF / EBRAKE = OFF", covers both ISTOP and JG.
- Impact: the Multi-drive lite ISTOP command loses its precondition, so an answer could say ISTOP has no conditions.

### 3. 🟡 p44: printed binary value silently changed (Slave 2 response, Example 1)
- src.md: Echo-BITF1 (upper/lower) 00h/23h, description `0000 0010 0011b<br>Return motor state, hall count, and main voltage.`
- PDF: `0000 0000 0011b` / "Return motor state, hall count, and main voltage."
- Impact: the src value matches 23h and is probably what was meant. But it is an unflagged edit of a printed value: it breaks the verbatim rule and is missing from notes.md "PDF text that appears wrong". Keep the PDF value and add a note, or record the correction.

### 4. 🟡 p31 and p39: "Communication Timing" heading dropped, so the timing diagram reads as Example 3
- src.md: "Example 3 / 4 slaves. No slaves respond." is followed straight by the fig block `[圖] Communication Timing` (p31-f3, p39-f3). There is no `Communication Timing` heading, unlike p3, which has `### Communication Timing`.
- PDF: Example 3 has its own diagram (Master / Query / Slave / No Response). Then comes a separate bold heading "Communication Timing", the timing diagram, and the Tb1/Tb2/Tb3/C3.5 table.
- Impact: chunks near "Example 3" now pair "no slaves respond" with a diagram that shows a slave Response. The missing Example 3 diagram itself is already logged in notes.md as a gate issue.

## Note (not counted: the source PDF is wrong, src.md copies it faithfully)
Monitor-data register addresses on p16–18 are misprinted in the PDF itself, and src.md copies them verbatim: 4061h (M1 Alarm No., expected 4601h; p46 says 4601h), 4A61h (expected 4A01h), 411h, M2 rows 4612h–4615h (expected 4A12h–4A15h), and 4A616h. notes.md does not list them. Support answers about these registers will repeat the misprints; the operator should decide whether to annotate them.
