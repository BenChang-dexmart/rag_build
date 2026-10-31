# Spot check ev-ss-zh
Result: 🔴 0 · 🟡 2

Pages checked: 1-14 (all), rendered at 110 dpi and compared cell by cell with src/ev-ss-zh.md. All 22 fig blocks checked, including p4 and p13 dimension values against the drawings (vertical: 176.50, 3.10, 145.70, 2.00 max / (2.00), 102.80, (27.80) / (28.90), (6.00), 167.20 ±0.30, Ø6.00, 45.50, 22.50 ±0.20; horizontal adds 49.30 ±0.30). Specs, I/O function table (p8-9, with merged-cell copies and the p9 continuation header), M0-M2 data table, parameter tables (02-04..07-08), ALM LED codes, SC-mode table, troubleshooting, CN1-CN6 pin tables and colors, SW2 tables, and the revision history all match the PDF. No wrong row/column, no lost merged value, no dropped figure label found.

## 🟡 1. p4 and p13: dimension values have no name for what they measure
- src.md: dimension tables with an empty first column, e.g. `| | 167.20 ±0.30 |`, `| | 49.30 ±0.30 |`, `| | (28.90) |`, `| | 22.50 ±0.20 |`.
- PDF: each value is attached to a specific dimension line in the drawing (mounting-hole span, hole position, overall width, etc.) with no text label. A reader cannot tell which number is which.
- Impact: a question such as "what is the mounting hole pitch?" can only be answered by guessing among 167.20 / 49.30 / 22.50 / 45.50; values are correct but unattributed. Also (27.80) on p4 vs (28.90) on p13 differ per the PDF (E.00 vs. earlier), which the src does not state beyond the page.

## 🟡 2. p10 SC-mode run/stop table: each row's meaning depends on its 3-row group
- src.md: 12 flat rows, e.g. `| START/STOP | OFF | 馬達減速停止。 |`, `| START/STOP | OFF | 馬達瞬間停止。 |`.
- PDF: four blocks of three conditions (START/STOP, EBRAKE/RUN, STOP-MODE); the result applies to the combination (all OFF = decelerate stop; STOP-MODE ON = instant stop; EBRAKE/RUN ON = instant stop).
- Impact: R6a copy repeats the result on each row, but if a chunk contains one row alone, the same START/STOP=OFF row reads as both "decelerate stop" and "instant stop"; the other two conditions are not in that row.
