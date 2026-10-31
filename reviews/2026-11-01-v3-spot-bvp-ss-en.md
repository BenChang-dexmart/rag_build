# Spot check bvp-ss-en

Result: 🔴 0 · 🟡 4

Pages checked: 1-6 (all), rendered at 110 dpi (p4 also at 170 dpi) and compared cell by cell with src/bvp-ss-en.md. Every table value on p1, p2, p3 (CN1-CN4) and p6 (ALM LED, alarm register, revision history) matches the PDF. No dropped rows, no value under the wrong row or column, no raster digits (the document has no raster figures). The ALM LED rows 7/8/10/12/13 are printed exactly this way in the PDF, so the src is faithful there.

## 🟡 Findings

1. p5, fig p5-f1 `| | 240.50 max. |` ... `| | 116 +/- 0.20 |` ... `| | 4-phi5 |`
   - src.md: the Dimension column is empty on all 9 rows, so each value has no label.
   - PDF: each value is a dimension line with a position. 240.50 max. is the overall width and 140.50 max. the overall height. 226 +/- 0.20 and 116 +/- 0.20 are the horizontal and vertical mounting-hole spacing. 180.60 is the front-window width. 71 max. is the depth. 5 is the flange thickness. 5-M5 is the terminal thread. 4-phi5 is the mounting hole diameter.
   - Impact: "what is the mounting hole spacing / panel cutout" can only be answered by guessing which number is which.

2. p4, fig p4-f1 `| Main Power | | B+ | *Standard model only |`
   - src.md: "*Standard model only" sits in the B+ row's Notes column.
   - PDF: the note labels the small diode symbol between B+ and B-, not the B+ terminal.
   - Impact: it could be read as "B+ exists only on the standard model".

3. p4, fig p4-f1 `| CN7 | 13 | GND | 5 - 60 VDC 25 mA max |`
   - src.md: the rating is in the GND row's Notes column (the R2*1 values are on the Y1, Y2, Y3 and DIO1 rows).
   - PDF: it is the load supply rating for the whole Y1/Y2/Y3/DIO1 output group, drawn beside the group. It is not a GND spec. The block is labelled CN7 in the PDF although these pins are CN4 pins 10/12/11/6/13.
   - Impact: weak context; "GND rating 25 mA" is a possible misread. The CN7/CN4 naming is not flagged in notes.md.

4. p3, fig p3-f3 (CN3 and CN4 pin diagrams merged)
   - src.md: one block holds pins 6/2/5/1 (the CN3 connector) and 18/2/17/1 (the CN4 connector). It sits under the CN3 table, and the caption "3.0mm pitch Mating Connector" is repeated for both.
   - PDF: two separate connector drawings, one beside the CN3 table and one beside the CN4 table.
   - Impact: pin-number orientation is shared across two connectors. A question like "where is CN4 pin 18" may be attributed to CN3. The values themselves are not lost.

## Note (not counted: src matches the PDF, but the PDF is inconsistent with itself)

p4 figure rows `| CN4 | 8 | XH2- |` and `| CN4 | 8 | Differential- |`, against p3 CN4 table `| 9 | XH2- |` and `| 8 | X6-KEY-IN |`. The src copies the figure as printed. A support answer should not assume the figure's pin 8 is right for XH2-.
