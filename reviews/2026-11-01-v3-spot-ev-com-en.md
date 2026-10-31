<!-- corpus_v3 spot check (Opus), 38 of 39 pages, 2026-11-01; original report copied verbatim -->
# Spot check ev-com-en
Result: 🔴 3 · 🟡 3

Pages checked (PDF rendered at 110 dpi, compared cell by cell with src.md): 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39 (38 of 39; page 1 is the cover).
Figure crops checked: p3-f1, p3-f2 (on page 3), p24-f1 (on page 24).
Covered: every split table (p11→12→13 dynamic data, p14→15 monitor data, p18→19 I/O params, p22→23 comm params, p33→34 echo bit field) and every merged-cell table.

## Findings

### 1. 🔴 p5: exception-code table, merged COMM Error Code cell not copied to row 02h (R6a)
- src.md: `| 02h |  | Invalid register address | The register address is out of range, |`
- PDF: the COMM Error Code cell `88h` is merged across rows 01h and 02h, so 02h → 88h.
- Impact: a question like "which COMM error code goes with exception 02h?" gets no answer; the value is lost for that row.

### 2. 🔴 p28, p29, p30: Multi-drive slave responses, extra byte in DATA lower (6 tables)
- src.md (Slave 1 and Slave 2 responses on all three pages): `| DATA lower | 00h<br>15h<br>7Ch | Motor position Step = 5500 |`
- PDF: DATA upper = `00h`, `64h`; DATA lower = `15h`, `7Ch` (2 bytes, 157Ch = 5500).
- Impact: the response frame now shows 3 bytes for a 2-byte field (the frame bytes are wrong). A customer building or parsing the 66h response byte by byte would get the wrong frame.

### 3. 🔴 p38: A2 operation-data-source table, row 02-03 = 7 / data No. 1 has the wrong values (R6a)
- src.md: `| 7 | 1 | Digital indexing | Digital indexing | Digital indexing | Digital indexing |`
- PDF: the Speed/Duty `A1`, Accel `A2` and Decel `A2` cells are merged across data No. 0 and 1. Only the Torque limit for No. 1 is `Digital indexing` (merged with the 2 to 7 row). Correct row: `| 7 | 1 | A1 | A2 | A2 | Digital indexing |`.
- Impact: the support answer for 02-03 = 7, No. 1 would say the speed and accel/decel come from digital indexing instead of A1/A2. That is wrong.

### 4. 🟡 p14: monitor data 4603h/4604h, merged Range cell split between the two rows
- src.md: `| 4603h | Command speed | … | Positive for CW operation, negative for CCW operation. |` and `| 4604h | Motor speed | … | -32767 ~ +32768 r/min<br>0 = stop |`
- PDF: one merged Range cell covers both rows: "Positive for CW operation, negative for CCW operation. -32767 ~ +32768 r/min 0 = stop".
- Impact: 4603h loses its numeric range and units, and 4604h loses its sign convention (CW/CCW).

### 5. 🟡 p14→p15: monitor data row 4605h split across the page break without its identifying cells (R6f)
- src.md p14: `| 4605h | Direct I/O status | A binary bit field that each bit as an I/O state. | 0 = OFF |`. p15 starts with loose text outside any table: `bit0=X1, … bit10~15=NA.` / `1 = ON`
- PDF: the p15 continuation row (empty Register/Field cells) belongs to 4605h.
- Impact: in a page-15 chunk, the bit map and "1 = ON" are not tied to register 4605h.

### 6. 🟡 p19: AOI parameters 06-06 to 06-08, merged Description cell only partly copied to 06-06 (R6a)
- src.md: `| 06-06 | Always ON input 1 (AOI1) | … | The state of the input function assigned to these virtual inputs will be ON. |` (no NOTE). Rows 06-07 and 06-08 carry the NOTE.
- PDF: one merged cell for all three rows, including "NOTE: Do not assign START/STOP, FWD, REV to these inputs unless you do it on purpose to make the motor start running right after power on."
- Impact: a safety note (the motor starts at power-on) is missing from the AOI1 row, the row most likely to be retrieved for "Always ON input 1".

## Checked, no finding
Register addresses, defaults, ranges and CRC bytes on pp. 2–13, 16–23, 25–27, 31–37 and 39 match the PDF. The typos listed in notes.md are verbatim (for example `033`, `8Dj`, `5800` in the Duty defaults, `NET-X75`, `4061h`, `4009h`). The figure blocks p3-f1, p3-f2 and p24-f1 match their crops.
