<!-- corpus_v3 pilot spot check, 2026-11-01; original report copied verbatim -->
# Spot check m1-ss (8 pages, all compared against rendered PNGs)

Result: 2 red, 4 yellow. Tables on p1-3, p6-8 (specs, pinouts, I/O, parameters, alarms, revisions) match the PDF cell by cell. Dimension numbers on p5-6 are all present and correct.

## Red
1. p4 fig p4-f1 (raster) - wrong value. src: `(Ex: DC24V搭配62Ω)` (src.md line 294). PDF: `(Ex: DC24V搭配6Ω)` (regen-resistor example, 4A Max, 50~100W). 24V/4A = 6 ohm; "62" is a misread. A support answer on regen resistor selection would be wrong.
2. p4 fig p4-f1 - printed labels dropped. Missing from src: `EtherCAT HOST` (on the ET-IN side) and `EtherCAT SLAVE` (ET-OUT side); `CANBUS Host (CNAOPEN)` at CN6 pins 23/25 (notes.md claims it was kept, but it is not in src.md); `R2` on both Y0 and Y1 output resistors; second `+5VDC` (Y0/Y1 output supply; only one +5VDC is kept); second `*120R 需要終端電阻時使用` (the CAN terminator between CANL/CANH; the diagram prints it twice, src has it once, next to RS485, so the CAN 120R is lost). A question like "does CAN need a 120R terminator" or "which end is EtherCAT host" cannot be answered.

## Yellow
3. p4 fig p4-f1 - structure lost. After the pin table, the circuit annotations are an unordered list. These values are present but attached to nothing: `5 ~ 40VDC 15mA` (belongs to the Y0/Y1 output supply), `6.2k ohm` + `5 ~ 30VDC 5mA max` (STO-OUT pin 8 / STO-OUT RETURN pin 10 optocoupler side), `5 ~ 30VDC` (STO1 pin 13 / STO2 pin 15 supply), `0 ~ 5VDC` (A0X pin 9 / GND 11), `*120R` (RS485 pins 18/20; host bus is on 17/19/21), UART `RXD/TXD` crossing (UART RXD wired to pin 27 TXD, TXD to pin 28 RXD), fuse `58VDC 20A` on B+ and `58VDC 1A` on DC+. A retrieved chunk with "5 ~ 30VDC" cannot be told apart between STO-OUT and STO1/2.
4. p2 CN1 table region - the printed spec block beside the pinout is split: values `14AWG`, `2.5~4mm2 (14~12AWG)`, `10 ~ 12 mm` sit inside fig block p2-f2 with no label; the labels `壓接端子接線規格: / 適用導線: / 剝線長度:` sit in body text after the block. PDF: 壓接端子接線規格: 14AWG; 適用導線: 2.5~4mm2 (14~12AWG); 剝線長度: 10 ~ 12 mm. A chunk break between them gives a bare number with no meaning.
5. p3 figs p3-f1 / p3-f2 - the CN6 and ET connector figures are tables with empty Signal cells (`1,2,27,28` and `1,8`), carrying no information. The real layout (CN6: odd pins 1..27 top row, even pins 2..28 bottom row; CN4: 11..1 top, 12..2 bottom, pin 1 top right; ET connector pin 1 left, pin 8 right) is not stated. Low impact because the pin tables on the same page are correct.
6. p8 alarm table, first row - src: `| | 2 | | 施加附載超過轉矩限制 X 秒以上。(X 因參數設定而不同)。 |` (code 2 copied, LED state and 保護功能 empty). PDF: the cell is a continuation of 閃爍 2 次 / 過負載 (row split by page break). Copying only the code leaves the page-8 chunk without "過負載"; the second overload condition cannot be linked to the alarm name. R6f says copy the identifying cell; the LED-count and protection name should also be filled (or none).

## Not flagged (low value)
- p1 model-code picture (M1 C - N 016 R E with circled numbers 1-6): fig block has only `[圖]` line. Position 5 is printed as letter R in the picture while the legend says 保留碼 "-". Minor.
- p5/p6 dimension tables have empty label cells (allowed by R7 when no label is printed), so the 12 values on p5-f1 cannot be assigned to width/height/hole pitch without the drawing. Values themselves are correct and complete.

Pattern: raster wiring figure p4-f1 was transcribed from the crop as a flat bag of tokens: one digit misread (6 -> 62), and labels that appear twice or are tied to a diagram block (EtherCAT HOST/SLAVE, CANBUS Host, R2, second 120R, second +5VDC) were dropped, against "text printed twice stays twice". Everything else is clean.
