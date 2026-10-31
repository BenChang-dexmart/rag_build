# Spot check afs-ss-en
Result: 🔴 1 · 🟡 2

Pages checked: 1-15 (all), every fig block (p4-f1/f2/f3, p5-f1, p6-f1/f2/f3, p7-f1/f2/f3, p8-f1/f2, p9-f1, p10-f1, p11-f1, p12-f1, p14-f1, p15-f1) against the page images (110/200/220 dpi) and figure crops. All 25 waiver reasons in waivers/afs-ss-en.json confirmed on the image (190 max., Protective Earth, 6, 68 Max., AWG/terminal labels, stacked 2/3, I/O header, twisted-pair sentence, Setting speed, p15 caption 2s vs drawing 0.2s/0.2s/1s). Everything else (power/control/product tables, pin tables, wiring R1/R2 placement, parameter table 02-01..02-10, alarm table, operation data table, revision history) matched cell by cell.

## 🔴 1. p13 Input Functions: merged Description cell spanning 4 rows is sliced, not copied (R6a)
- src.md: START/STOP (SC mode) = "SC mode: ... START/STOP is ON ... OFF, motor stops."; FWD (CC mode) = "Operation direction set by CCW/CW, stop method set by STOP-MODE."; CCW/CW (SC mode) = "CC mode: When FWD is ON, motor start CW operation. When REV is ON, motor start CW operation."; REV (CC mode) = "When FWD and REV are both ON and parameter 08-07 is 1, motor stops. When FWD and REV are both OFF, motor stops Stop method set by STOP-MODE."
- PDF: one Description cell spans all four rows (No 1 START/STOP + FWD, No 2 CCW/CW + REV) and holds the whole text: "SC mode: ... CC mode: When FWD is ON ... When REV is ON ... both ON and 08-07 is 1 ... both OFF ...". No divider inside the cell.
- Impact: the FWD row has no "When FWD is ON, motor start CW" and the REV row has no "When REV is ON" text; the CC-mode behaviour is attached to the CCW/CW (SC mode) row, so a question on FWD/REV (CC mode) or CCW/CW gets the wrong or incomplete description.

## 🟡 2. p1-p2 Product Version: split row lost its identifying cells (R6f)
- src.md (p2, first row): `|  |  | FREE Input can release MBRAKE-OUT output when in alarm status. [待確認：Ver. and Mark cells empty in PDF] |`
- PDF: the C.00 row ends at the bottom of p1 and the table resumes on p2 with an empty Ver./Mark row holding this sentence; it reads as the second part of the C.00 row (same cell continuing), not a new version.
- Impact: the version that added "FREE input can release MBRAKE-OUT in alarm" is blank in the index, so "which version added this" cannot be answered (C.00 expected; the cleaner flagged the doubt but did not apply R6f).

## 🟡 3. p8 CN7 / CN8 tables: default-function shading not carried, only its legend
- src.md: `*1. is default setting.` (both tables) with no marking on any row.
- PDF: Function [NO.] cells are shaded blue on the default rows. CN7: pins 2-7 (START/STOP, CCW/CW, M0, EBRAKE/RUN, ALM-RST, NC (PULSE-INPUT)), not pins 1 and 8. CN8: pin 2 Speed command, pin 3 NC, pins 5-6 BUSY-OUT, pins 7-8 ALM-OUT, pin 9 SPD-OUT; not pins 1, 4, 10.
- Impact: the legend line points at nothing, so "which function is the default on this pin" cannot be read from the table; partly recoverable from the p2/p3 "[ ]: Default" lists and the p8 header "Description (Default Function)".
