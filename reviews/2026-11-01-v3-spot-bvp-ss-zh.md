<!-- corpus_v3 spot check (Sonnet), all 6 pages, 2026-11-01; original report copied verbatim -->
# Spot check bvp-ss-zh
Result: 🔴 1 · 🟡 3

Pages checked: 1-6 (all tables compared cell by cell; p3 four connector tables and corner numbers; p4 circuit table checked pin by pin against 220 dpi crops; p6 ALM and revision tables). Everything else matched: no wrong row/column, merged 數位輸入規格 cell copied to both rows, p2 continued-table header repeated, p3 pin tables complete, p4 pin/label assignments correct, p6 all 16 LED rows and 7 revision rows correct.

## 🔴 1. p5 — mounting-hole callout "4-ϕ5" lost
- src.md: not present (only `[待確認：outlined labels 4-ϕ5, B-, B+, U, V, W have no text layer]`, no value).
- PDF: visible on the drawing, rotated, at the top-left mounting hole: "4 - phi5" (4 holes, 5 mm diameter).
- Impact: "mounting hole size / how many holes" cannot be answered from the corpus; the dimension table's `5` row reads as something else.

## 🟡 2. p5 — dimension rows have no identifying labels
- src.md: `|  | 240.50 max. |`, `|  | 226 +/- 0.20 |`, `|  | 180.60 |`, `|  | 140.50 max. |`, `|  | 116 +/- 0.20 |`, `|  | 71 max. |`, `|  | 5 |` (first column empty).
- PDF: 240.50 max. = overall width, 226 +/- 0.20 = hole pitch horizontal, 180.60 = body width, 140.50 max. = overall height, 116 +/- 0.20 = hole pitch vertical, 71 max. = depth, 5 = flange thickness (side view). Also `5-M5` points at the B+ terminal and is attached to nothing.
- Impact: values present, but a question like "mounting hole spacing" or "flange thickness" cannot be tied to the right number.

## 🟡 3. p4 — external A2X ground "0V" detached from its pin row
- src.md: first A2X block (`5K or 20K ohm`) ends with `| CN3 | 4 | GND |  |`; the `0V` for it is the body line after `<!-- /fig -->`.
- PDF: 0V ground symbol sits directly at the end of that block's GND pin 4 line (every other GND/0V in the figure is attached to its pin row).
- Impact: the external A2X GND pin looks unconnected to 0V; weakens a wiring answer for that block.

## 🟡 4. p1 — model-code picture not transcribed
- src.md: only the ①–⑥ legend table (⑤ 保留碼 `-`).
- PDF: picture "BVP C - F 190 C E" with ①–⑥ under the segments (second C is under ⑤, "-" is a separator), while the legend gives ⑤ = "-".
- Impact: which character of BVPC-F190CE is ⑤/⑥ (the second "C") cannot be derived; legend and picture disagree in the PDF itself, and the picture is lost.
