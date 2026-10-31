# Spot check dev-ss

Result: 🔴 0 · 🟡 0

Pages checked: 1-7 (all). Rendered every page at 110 dpi and compared against src/dev-ss.md; p5 re-viewed at 220 dpi in three crops.

Checked, no discrepancy found:
- p1: type-code table (circled 1-6), basic specs, I/O table (every row), rows continued on p2 (protection / operation functions) are on the right page.
- p2: TB1-TB4 two-half table merged correctly (each Pin keeps its own TB tag); CN1 MB pins and CN4 R+/R- with copied pitch / connector cells (R6a).
- p3: CN7 26 rows (left and right halves interleaved correctly, function / description / default columns all match), CN5/CN6 and CN8 tables, footnotes.
- p4: CN2/CN3 12 rows, LED table (ALM-M1/M2 row complete), SW1, both SW2 ID tables (D and C versions not swapped: D = 3->1,0 / 5->0,1; C = 3->0,1 / 5->1,0).
- p5: wiring labels and all pin numbers present, including X0/X1 external-24V block, XH0-XH3 24V and 5V differential blocks, Y0/Y1/YH0-3 blocks, A0X/A1X, STO1/STO2, CN1 brake and CN4 regen labels; no dropped label found.
- p6: all 8 + 2 + 8 + 10 dimension values present with correct tolerances; both 3.0 values and 185.0 / 185.00 / 120.80 present.
- p7: alarm register addresses (M1 0003h, M2 0013h), all 16 ALM LED rows with codes, STO row, revision table 1.0-1.7.

No finding meets the bar.
