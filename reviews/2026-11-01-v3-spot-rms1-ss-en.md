# Spot check rms1-ss-en

Result: 🔴 0 · 🟡 2

Pages checked: 1-8 (all). Tables on p1-p3, p5-p6, p7 RS485 table, p8 magnet table compared cell by cell against the rendered pages: no value under the wrong row/column, no merged-cell value missing, no dropped rows. p4 dimension numbers (57, 18, 22.57, 130°, Ø2.7, Ø2.4 x2, 20.85, 26, 13.48, 79°, 151°) all match the drawing. p7 wiring digits (pins, 3K3, +5VDC, 24/48V, Fuse ~20A, 5 ~ 30VDC, 0 to 5V, 3.3VDC) match. Pin tables on p5/p6 match their pin-number figures.

## 🟡 1. p7 wiring diagram: the 5 ~ 30VDC supply is attached only to STO1
- src.md: `| 8 | STO1 | 5 ~ 30VDC |` and `| 7 | STO2 |  |` (STO2 Parts cell empty).
- PDF: one external 5 ~ 30VDC source feeds both switches (STO1 and STO2 share the same node and supply).
- Impact: a question about STO2's input voltage finds no rating in the diagram block (p2 Digital input text does give "STO1、STO2 (5~30VDC)", so partially covered).

## 🟡 2. p4 dimension blocks: values have no label
- src.md: p4-f1 `| | 57 |`, `| | 18 |`; p4-f3 `| | 22.57 |`; p4-f4 `| | 20.85 |`, `| | 26 |`, `| | 13.48 |` (label column empty).
- PDF: the drawing gives no text names either (only the numbers on dimension lines); 57 is the board outer width, 18 the center hole, 22.57 the side-view height. Only the unit (mm) is in the page title.
- Impact: "what is the board height / hole diameter?" cannot be answered from the block alone; context is only in the geometry, which the PDF itself does not name. Nothing is lost relative to the source.
