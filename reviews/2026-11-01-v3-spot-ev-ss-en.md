# Spot check ev-ss-en
Result: 🔴 2 · 🟡 5
Pages checked: all 22 (every table, all 23 fig blocks against crops/page images, all 15 waivers in waivers/ev-ss-en.json).

## Findings

1. 🔴 p10 and p11, fig p10-f1 / p11-f1 (RS-232 wiring)
   - src.md: `CN4 | 2 | RS232_TXD | ... RS 232; TXD` and `CN4 | 3 | RS232_RXD | ... RS 232; RXD`.
   - PDF: the lines between CN4 pins 2/3 and the external device cross. Drive RS232_TXD (pin 2) goes to the device RXD, and drive RS232_RXD (pin 3) goes to the device TXD.
   - Impact: a wiring answer would say pin 2 goes to device TXD (straight-through), which is the wrong connection.

2. 🔴 p20, top drawing (E.00 Horizontal Installation dimensions) is missing from src.md
   - src.md: page 20 has no block for this drawing. p19 ends with the "Horizontal Installation" bullet and nothing follows. The notes say the drawing was "not written".
   - PDF: the printed values are 176.50, 167.20 ±0.30, 145.70, (2.00), 49.30 ±0.30, 102.80, Ø 6.00, (28.90), 45.50. These are legible at 110 dpi.
   - Impact: the E.00 horizontal mounting dimensions are lost. The only 167.20/49.30 values in src.md are on p5, which belongs to the pre-E.00 drawing (it shows (27.80), (6.00), "2.00 max.").

3. 🟡 p3, High Current Outputs row (Common Specifications)
   - src.md: `Internal Power: 24VDC 2A max.` sits under "Speed / Duty" and `Internal Power: 48VDC 2A max.` under "Position".
   - PDF: the cell splits into two halves, 24VDC and 48VDC. The split matches the 12/24V vs 48V model columns (K vs N), not obviously Speed/Duty vs Position (the same cell is merged in the other rows).
   - Impact: a retrieved answer may say position mode supplies 48VDC and speed mode 24VDC. The voltage should be tied to the model voltage.

4. 🟡 p5 (p5-f1) and p19 (p19-f1), dimension tables
   - src.md: `| (blank) | 167.20 ±0.30 |`, `| (blank) | 49.30 ±0.30 |`, and so on. The Dimension column is empty on every row.
   - PDF: each value is a dimension line for a specific feature (overall width, hole pitch, hole offset, height, hole diameter).
   - Impact: the values are present but cannot be tied to a feature, so a question like "mounting hole spacing" cannot be answered with confidence.

5. 🟡 p10, fig p10-f1, Y1- row
   - src.md: `CN5 | 10 | Y1- | R1 *1`.
   - PDF (sink logic): R1 is in series with Y1+ (pin 9) and with Y2+ (pin 14). Y1- (pin 10) has no resistor. In the p11 source-logic figure R1 is on Y1- and Y2-, so the p11 rows are correct.
   - Impact: sink-logic wiring puts R1 on the wrong pin.

6. 🟡 p1 footer (Revision 5.3, Release Date 26 August 2024) not in src.md
   - src.md: the footer is removed under R3(a). The Revision History table (p22) lists 5.3 as 20240814.
   - PDF: the p1 footer shows "Revision: 5.3, Release Date: 26 August 2024". The notes already flag this as undecided.
   - Impact: "release date / revision of this datasheet" gets 20240814 or nothing, not 26 August 2024.

7. 🟡 p19, fig p19-f1
   - src.md: includes the text line `P A S`.
   - PDF: the drawing prints the LED labels PWR / ALM / STA (rotated, tiny). "P A S" is not printed in the figure.
   - Impact: low. It is a stray fragment in the block, not a value.

## Checked, no issue
- p1: Product Line (rows, merged Voltage/Power/Current cells, motor part numbers) and Product Version table.
- p2: Product Number Code legend and the Specifications table. 350/200/750, 24/12/48, 38/38/62, 18/8/30, and 7500/4500 and 4000/3000 (D.02) match the page. The Control Specifications table and the Common Specifications rows also match.
- p3: Digital/High-Speed I/O rows (X5 PULSE-INPUT vs NC split is genuinely per mode), the RS-485 table, and the Speed Control table. p3→p4 row split is OK (the header is repeated).
- p4: Acceleration/Deceleration, Position Control, Torque Limit and General tables match.
- p5: all 21 dimension values match the drawing.
- p6: SW1 list (4 side-by-side tables merged correctly), SW2 baud/YH/termination/protocol tables, and VR table. LED rows split across p6→p7: p7 repeats STA with (Orange), and the Status/Blink/OFF text matches.
- p7: CN1–CN4 pin tables, including the RS232 TXD/RXD descriptions as printed, and the figs p7-f2 and p7-f4 against the pin labels.
- p8: CN5 pins 1–15 and default functions (merged cells copied). CN6 pins 1–12 and footnote *1. Fig p8-f1 and p8-f2 labels match.
- p9: connection table. p10 and p11: rest of the wiring tables (fuse 30A, 6.2kΩ, 24VDC 20–27, 48VDC 30–53, 20.0kΩ B type, 5–60 VDC 80 mA, SW2-8 ON/OFF).
- p12: all 16 rows of the Digital Input Functions table (merged START/STOP/FWD and CCW/CW/REV descriptions copied to both rows, ON/OFF settings correct per row).
- p13: M0–M2 truth table (8 rows), Digital Output Functions and High Current Output tables, and the 02-03 setting table.
- p14: 02-04…03-02 (IDs, ranges, defaults 0/708/10/85/3600/85, ENC/Hall ranges), formula, and the p14-f2 labels.
- p15: all 16 alarm rows, including the as-printed duplicate "Blink 4 times" for code 6.
- p16–p18: truth tables (SC 4 rows, CC 8 rows) and the fig labels, including the p18 3000/1000 r/min callouts.
- p19: vertical E.00 dimensions (176.50, 3.10, 145.70, (2.00), 102.80, (28.90), Ø6.00, 45.50, 22.50 ±0.20).
- p20: Interface labels and the CN1 table.
- p21: CN3 E.00 table (DC+/B+&B- connector info, NOTE).
- p22: connection table and the Revision History (8 rows).

## Waivers in corpus_v3/waivers/ev-ss-en.json (15 entries)
All 15 reasons are true on the page images. Two small gaps, no change in verdict:
- The p9 waiver says the fig block records "the other callouts". The block has no label for the motor itself (the printed "Motor" caption under it); p22-f1 does record it.
- The p7 and p10 label claims were confirmed (RXD 3 is in the p7-f4 block; SW2 Setting and DC Power Supply are in the p10-f1 block).

## Fixes applied 2026-11-01 (claude_2)
🔴 1: CN4 pins 2/3 rows now name the device-side label each line reaches (RXD / TXD, crossed). 🔴 2: p20 E.00 horizontal dimensions added as a table (image-only; page-limited waivers). 🟡 5: R1 removed from Y1- (p10). 🟡 7: stray "P A S" removed. 🟡 3 rejected on the image (split matches the Speed/Duty | Position columns). 🟡 4 not changed (names are not printed). 🟡 6 kept out under R3(a). verify PASS.
