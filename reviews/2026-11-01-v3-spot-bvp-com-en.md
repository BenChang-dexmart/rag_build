<!-- corpus_v3 spot check (Opus), pages 3-47, 2026-11-01; original report copied verbatim -->
# Spot check bvp-com-en

Result: 🔴 5 · 🟡 2

Pages checked (PDF rendered at 110 dpi and compared cell by cell with src.md): 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47 (45 of 47; pages 1–2 are the cover and overview text). That covers every split or merged-cell table (register, parameter and command tables on pp. 11–28, 31–34, 38–40) and the raster figures p3-f1, p29-f1/f2/f3 and p37-f1/f2/f3. The figures hold only timing labels (Tb1/Tb2/Tb3/C3.5) and slave numbers, and those labels are present. Page 40 was also checked against the `pdftotext` layer.

## Findings

### 1. 🔴 p15: merged Range cell not copied to 4604h Speed (R6a)
- src.md: `| 4604h | 5 | Speed | The current speed of motor. | |`
- PDF: one Range cell spans 4603h CMD Speed and 4604h Speed: "CCW ~ CW = -32767 ~ +32768 r/min / 0 = Stop".
- Impact: the range and sign convention for the actual-speed monitor register 4604h are lost (src gives it only for CMD Speed).

### 2. 🔴 p24–25: option "26: CCW-LIMIT" missing for inputs 06-01 … 06-09 (R6a + R6f)
- src.md: rows 06-01 … 06-09 list options that end at `25: CW-LIMIT`. Only the p25 continuation row for 06-10 has `26: CCW-LIMIT`.
- PDF: one merged Description cell covers 06-01 … 06-10. It continues onto p25 with "26: CCW-LIMIT", so the option applies to all ten inputs.
- Impact: a question like "can X1–X9 be set to CCW-LIMIT (26)?" would get the wrong answer (no).

### 3. 🔴 p26–27: NET-X function option list split between 09-01…09-04 and 09-05…09-15 (R6a + R6f)
- src.md: 09-01 … 09-04 list only `0: NC, 1: START/STOP (FWD), 2: CCW/CW (REV), 5: FREE`. 09-05 … 09-15 list only `6: STOP-MODE … 26: CCW-LIMIT`, with no description sentence and no options 0/1/2/5.
- PDF: one merged Description cell covers 09-01 … 09-15 across the page break: the full sentence about register 1400h, then options 0, 1, 2, 5, 6 … 26.
- Impact: for example, 09-04 NET-X4 has default 8 (ALM-RST), but its row does not list option 8. 09-05…09-15 lose options 0–5 and the link to register 1400h.

### 4. 🔴 p40: Multi-drive lite ISTOP use condition is wrong
- src.md: `| 00h | 0 | ISTOP | Stop immediately. | Any operation | 0<br>0<br>0 |`
- PDF (image and text layer): the Use condition cell is merged across ISTOP and JG: "Drive enable (Enable ON) / FREE = OFF / EBRAKE = OFF". The text "Any operation" does not appear for ISTOP (it is the value in the Multi-drive table on p33).
- Impact: the support answer would state that ISTOP works in any state. The manual gives enable / FREE / EBRAKE conditions.

### 5. 🔴 p40: SVOFF and ALM-RST condition missing its value "0"
- src.md: `| 07h | 7 | SVOFF | … | Parameter 01-10 is not | 0 |` and `| 08h | 8 | ALM-RST | Reset alarm. | Parameter 01-10 is not | 0 |`
- PDF: "Parameter 01-10 is not 0" (the "0" wraps to a second line). DATA column = 0.
- Impact: the condition value is lost. The answer cannot say which 01-10 setting enables SVOFF or ALM-RST.

### 6. 🟡 p25–26: second half of 06-29 MBRAKE description left outside its row
- src.md: the p25 row 06-29 ends `Thousand/hundreds digit: Starting time in 0.1`. On p26 the remainder `sec<br>Setting Example:<br>50: … 2050: … *Do not change this setting …` is a loose line before the next table, with no ID.
- PDF: this text is the continuation of the 06-29 Description cell.
- Impact: the unit (0.1 sec) and the 50/2050 setting examples are detached from parameter 06-29 and may not be retrieved with it.

### 7. 🟡 p14: dynamic-data rows 001Ah / 001Bh have empty identifying cells (R6f)
- src.md: `| 001Ah | 27 | | | | |` and `| 001Bh | 28 | | | | |`
- PDF: the "0 to 3 / Reserved / - / -" cells of 0019h (p13) continue across the page break over 001Ah and 001Bh.
- Impact: registers 001Ah/001Bh have no meaning in src (they are Reserved). This is minor, but the setting is undefined in src.
