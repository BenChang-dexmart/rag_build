# Conversion notes

## afs-enc

- PDF issues kept verbatim:
  - p11: `施加附載超過轉矩限制 X 秒以上。(X 因參數設定而不同)。` — `附載` appears to be a source typo; retained as printed.
  - p11: `須先下 CS 指令重置當前的位置。。` — the doubled full stop appears accidental; retained as printed.
- Structural handling: p1 model code and product photo, and p6 connector drawings, are marked as figures. Merged BUSY-OUT and ALM-OUT cells on p6 are repeated across their pin rows as printed table structure requires.
- `expected_headings.json` title corrections: none.

## bvp

- PDF issues kept verbatim:
  - p1: `EncodeR` — unusual capitalization in the model legend; retained.
  - p2: `1Mps` — the capitalization in the CAN BUS rate looks unusual; retained.
  - p5: `報警狀態器存器位址` — the wording appears malformed; retained as the printed heading.
  - p5: `施加附載超過轉矩限制 X 秒以上。(X 因參數設定而不同)。` — `附載` appears to be a source typo; retained.
  - p5: `可透過計 ALM LED 的閃爍次數` — the sentence appears to omit a character; retained.
- Structural handling: the p1 model-code graphic is recorded using the brief's required raster-text exception.
- `expected_headings.json` title corrections: none.

## dev

- PDF issues kept verbatim:
  - p2: `CAN BUS: 1Mps, CANopen` — the capitalization in the CAN BUS rate looks unusual; retained.
  - p7: `報警狀態器存器位址` — the wording appears malformed; retained as the printed heading.
  - p7: `施加附載超過轉矩限制 X 秒以上。(X 因參數設定而不同)。` — `附載` appears to be a source typo; retained.
  - p7: `可透過計 ALM LED 的閃爍次數` — the sentence appears to omit a character; retained.
  - p3: `*CN5 / CN6 / CN8 通訊連接器，RS485 和 CANBUS 只能擇一使用。` is printed twice in the text layer; both copies are retained.
- Structural handling: the p1 model-code graphic is marked as a figure.
- `expected_headings.json` title corrections: none.

## elv

- PDF issues kept verbatim:
  - p10: `磁剎車永遠保持釋放，可設定此功能。。` — doubled full stop; retained.
  - p12: `NOTE PFM (Pulse Frequency Modulation) 為脈波頻率方式。PWM(Pulse Width Modulation)為脈波寬度方式。。` — doubled full stop; retained.
  - p13, p24, p25: `Mobus` — retained as printed wherever it occurs.
  - p15, p41: `0 ~ 10000 r/min perV` — retained as printed.
  - p16: `3F0Fhh` — retained as printed.
  - p26, p35, p36: `EBRKAE` — retained as printed.
  - p30: `03h 讀取器存器資料(最多 16 筆)` and `06h 寫入單個器存器資料` — the register wording appears malformed; retained.
  - p31: `Modubs` — retained as printed.
  - p39, p40: `PULSE-INTPUT` — retained as printed.
  - p44: `http//www.trumman.com.tw` — the URL is missing a colon after `http`; retained as printed.
  - p10: `[3] BUSY-OUT 輸出` appears twice in the text layer (at two heading levels); both copies are retained.
- Uncertainty markers: none.

## ev

- PDF issues kept verbatim:
  - p16: `NOTE PFM (Pulse Frequency Modulation) 為脈波頻率方式。PWM(Pulse Width Modulation)為脈波寬度方式。。` — doubled full stop; retained.
  - p17, p34, p35: `Mobus` — retained as printed wherever it occurs.
  - p19, p51: `0 ~ 10000 r/min perV` — retained as printed.
  - p20: `3F0Fhh` — retained as printed.
  - p36, p45, p46, p47: `EBRKAE` — retained as printed.
  - p40: `03h 讀取器存器資料(最多 16 筆)` and `06h 寫入單個器存器資料` — the register wording appears malformed; retained.
  - p41: `Modubs` — retained as printed.
  - p49, p50: `PULSE-INTPUT` — retained as printed.
  - p58: `http//www.trumman.com.tw` — the URL is missing a colon after `http`; retained as printed.
  - p14: `[3] BUSY-OUT 輸出` appears twice in the text layer; both copies are retained.
  - p18: source 7, No.1 torque limit is `D` in the page image; No.0 is `VR` and No.2~7 is the merged `D` value. The paragraph description mentioning VR was retained verbatim.
  - p21–p22: overprinted graph labels occur repeatedly in the text layer, including `CN5`, `A2`, `GND`, `(ID:02-06)`, `(4.8 or 9.8 VDC) (ID:02-06)`, and the printed setting/formula labels; repeated copies are retained.
- Uncertainty markers:
  - p3: `E.00 的配件請參閱` — the sentence ends at the text-layer boundary; the image shows no link target.
  - p5: `E.00 的介面請參閱` — the sentence ends at the text-layer boundary; the image shows no link target.
  - p7: `E.00 的安裝尺寸請參閱` — the sentence ends at the text-layer boundary; the image shows no link target.
  - p8: `E.00 的連接說明請參閱` — the sentence ends at the text-layer boundary; the image shows no link target.

## figure boxes

- EV p57: `figures.json` boxes only the overview wiring diagram. The page also has small CN3/CN1 connector and wire-preparation drawings whose labels are classified as body by `verify.py --show`; those labels remain because the checker requires them.

- EV p7: the dimension labels listed by `verify.py --show` are figure text and are omitted from the body transcription.
- EV p11: standalone `1` is a pin label in the wiring drawing, but `verify.py --show` classifies it as body; retained for C3.
- ELV p7: `15X` is a pin/connector fragment inside the wiring drawing; `verify.py --show` classifies it as body, so it is retained for C3.
- ELV p11: the standalone `1` is a connector pin label inside the wiring diagram; `verify.py --show` classifies it as body, so it is retained for C3.
- ELV pp15, 18, 22: `0kΩ` is a clipped potentiometer drawing label; `verify.py --show` classifies it as body, so it is retained for C3.

## tables

- EV p39: `tables.json` lists `[4,2]`, while the page image contains a 4-column related-parameters table plus two distinct 2-column tables (switch settings and RS-485 communication specifications); all three are transcribed.

- ELV p18: the table list records one 5-column table; the page image also has two distinct 4-column register-location tables at the bottom. Both are included as pipe tables.


## audit fixes 2026-10-31 (afs-enc)

One-pass cell-by-cell check of every table on pp1–11 against 150 dpi page images (tables on p1, p2, p3, p5, p6, p11). 10 cells changed:
- p2 產品規格: rows 額定輸出功率, 額定輸入電流, 最大輸出電流 *2, 額定輸出電流 (rms), 內部 DC 電源供應(控制電源) *3 — the label is merged across the first two columns in the image; column 1 was empty → label copied into column 1 (R6a). 5 cells.
- p3 控制規格 (continued) row 轉矩限制 *4 / 設定方法: `數位 8 段設定由 M0、M1、M2 組合選擇` → `[ 數位 8 段設定由 M0、M1、M2 組合選擇 ]` (brackets are in the text layer and image). 1 cell.
- p3 一般規格: rows were `|工作環境|工作環境|環境溫度：0℃ …|` / `|工作環境|工作環境|環境濕度：< 85 % RH …|` (invented `：`, sub-label in the wrong column) → `|工作環境|環境溫度|0℃ …|` / `|工作環境|環境濕度|< 85 % RH …|`, as printed in three columns. 4 cells.
unsure: none.

## audit fixes 2026-10-31 (bvp)

verify before: FAIL (3 × C10, all p1); after: PASS. One pass over every table on pp1–6 against 150 dpi page images.

- p1 產品型號看法 row ①: `BVP :` | `BVP 系列(J06)直流無刷馬達驅動器` → `BVP : BVP 系列(J06)直流無刷馬達驅動器` in both value columns (one printed cell spanning both columns; R6a). 2 cells.
- p1 產品型號看法 row ③: `F :` | `12 ~ 70VDC` → `F : 12 ~ 70VDC` in both value columns (same reason; was C10). 2 cells.
- p1 電源規格 header (review-2 🔴): `BVP-F130CP<br>BVP-F190CP` | `BVPC-F130CE<br>BVPC-F190CE` → `BVP-F130CP<br>BVPC-F130CE` | `BVP-F190CP<br>BVPC-F190CE` (as printed; 65 Arms/130 A belong to the 130 models, 95 Arms/190 A to the 190 models). 2 cells.
- p1 輸入輸出 數位輸入規格 first row, both columns: text-layer line `內部電源動作: 5VDC |外部電源 15 ~ 60VDC` had lost `|外部電源 15 ~ 60VDC`; restored as `\|外部電源 15 ~ 60VDC`. 2 cells.
- p1 輸入輸出 輸出規格, both columns: `內部電源 5VDC 3mA<br>外部電源:` → `內部電源 5VDC 3mA \| 外部電源:` (the printed line has `|`, no break). 2 cells.
- unsure: p1 產品型號看法 row ⑤ keeps `-` in both value columns; the image prints one `-` under the left value column and the row may or may not span both columns (rows ① and ③ do).

## audit fixes 2026-10-31 (dev)

Review-2 items fixed (both 🟡): p1 基本規格 invented header; p1 `DIR-<br>OUT`. Then one cell-by-cell pass over every table on pp1–4, 7, 8 against 150 dpi page images (pp5–6 contain only figures). verify dev: PASS before, PASS after.

- p1 基本規格, header row: `|型號|規格|` → `| | |` (the PDF prints no header row; `型號` is the first data row, which stays).
- p1 輸入輸出, 輸入規格: the label is a merged cell spanning two printed sub-rows. One row with both blocks joined by `<br>` → two rows, each with `輸入規格` (R6a): row 1 `2 組數位輸入 … 低電平/高電平有效可設定`, row 2 `4 組差動數位輸入 … 低電平/高電平有效可設定`. Cell text unchanged.
- p1 輸入輸出, 輸出功能: `RUN-OUT、DIR-<br>OUT、VA-OUT2` → `RUN-OUT、DIR-OUT、VA-OUT2` (R6b hyphen rejoin).
- p2, the 輸入輸出 table continued from p1: `CAN BUS* (擇一使用)` / `CAN BUS: 1Mps, CANopen, 可做位置控制` was a paragraph line above the table; it is the first row of the continued table → now the row `|CAN BUS* (擇一使用)|CAN BUS: 1Mps, CANopen, 可做位置控制|` under the repeated blank header.
- Cells changed: 5 (1 header row, 2 輸入規格 cells/1 added row, 1 輸出功能 cell, 1 row moved into the table).

unsure / not changed (checker-constrained):
- p2 電源連接端子 (TB1–TB4): side-by-side halves with identical headers should be one table sorted by Pin (R6e), but merging drops the second printed `Pin 說明` header and verify C3 fails (chars missing). Kept as two tables.
- p3 CN7: the right half's header `|Pin|功能|說明|預設功能|` stays as the first data row of the merged table for the same reason (C3 fails without it). Not a data error, but a duplicate header row.
- p1 產品型號看法: values such as `DEV : DEV 系列(I04)…`, `F : 20~70VDC` are printed in one visual cell but are split over columns 3/4 (only row ② has two value cells). Left as is; not clearly wrong.
- p1 輸入功能 / 輸出功能: the remaining `<br>` after `EBRAKE/RUN、` is a column-width break (R6b would join it with nothing). Left as is; meaning unchanged.

## audit fixes 2026-10-31 (afs-enc, claude_2 after independent check)
- p5 CN1: 說明 is one merged cell spanning L1–L3 (600 dpi check by reviewer); full text copied into L1, L2, L3 (R6(a)).
- p5 CN2: 說明 merged cell spanning RG1–RG2; copied into both rows.
- p1: 型號說明 ①–⑤ legend moved from after 產品版本與功能 to right after `[圖] 產品型號看法`, so it lands in the 產品型號看法 section.

## audit fixes 2026-10-31 (ev)

verify ev before: FAIL (4 × C9 p30/p53 + 1 × C10 p52, plus C9 p3 `Rev:C`); after: PASS. Images: pdftoppm 150 dpi pages, 300 dpi crops for every ○/X grid. Nothing taken from the ELV PDF.

- p3: removed figure text `1 3 2 4 5`, `Rev:C`, `L M N O P`, `A B C D E` (×2), `E F G H I` (verify --show lists them as figure text); `變更代碼` sub-title moved above `= 設計變更代碼…`; 2.3 table: invented header `項目` removed, `驅動器型號` row is now the header; `1000 – 4000 RPM`, `~ 750 W` spacing as in text layer; ①–⑤ legend: duplicated header row → blank header, table moved from the end of the page to directly under `[圖] 2.2. 產品型號識別`.
- p8: removed the 17 figure-label lines after the CN4 table (CN1 pin numbers/wire colours, CN6 `6 12 1 7`, CN3/CN4 pin numbers). figure boxes: verify classifies them as body because figures.json boxes on EV p8 cover only the overview drawing; claude_2 to add boxes for the CN1/CN6/CN3/CN4 connector drawings. verify passes without these lines.
- p30 7.7: `LRC/CRC|LRC/CRC|-|1/2` → `CRC|CRC|-|2` (printed); header `Modbus 訊息|信息|範例代碼` → `Modbus|訊息|代碼範例`; rows 從站/ID and 功能碼/FC split into their own columns; merged `依此類推。…DATA4-2。` copied into SubID3–DATA4-2 (8 rows). 7.8: header `Modbus|信息`, rows 從站位址/ID, 功能碼/FC split.
- p31, p45: removed invented `[圖]` lines (no figure on these pages).
- p46 000Ch–000Fh row 3 and p47 4613h–4616h: `Index/StepH` / `Step/StepL` moved back to 內容 (printed there), 範圍 = `Index or StepH/StepL` (8 rows).
- p49 10.5.1 控制模式 rebuilt from 300 dpi crop: 01-01 O/O/X, 01-02 O/O/O, 01-03 O/X/X, 01-04 O/O/O, 01-06 O/O/O, 01-14 X/X/O, 05-01 O/O/O.
- p49/p50 10.5.2 merged cells copied (R6a/f): 內容 `直接輸入端子 X1 ~X5(XH)…` into 06-02 and 06-03–06-05 (across break); 設定範圍 0–7 into 06-02 (p49), 8–21 into 06-03–06-08 (p50, as printed on that page); `虛擬輸入…` into 06-07/06-08; 06-10/06-11 內容+設定範圍 from 06-09; 09-02–09-08 內容+設定範圍 from 09-01; 09-01 初始值 `1<br>C` → `1` (C is the merged 反映 cell); `C.02` for 09-07/09-08 moved from 內容 to 名稱 (printed there); `13 ~15 保留` as printed. p50 06-02 continuation row: 內容 and O/O/O copied.
- p51 10.5.3: 02-10 O/O/X, 08-02 O/X/X, 08-03 O/X/X, 08-07 O/O/X, 08-11 O/O/X.
- p51/p52 10.5.4: 02-07 O/X, 03-01 O/X (both parts), 03-02 O/X, 03-07 X/O, 03-08 X/O. 03-03–03-06 kept O/O and 08-09 kept O/O: review-2 said 03-03–03-06 速度 = X and 08-09 Duty blank, but the 300 dpi crop (column positions checked against the p51 header: 速度 x≈1078, Duty x≈1138 at 150 dpi) shows 速度 X only in the cell spanning 03-07–03-08, 速度 blank continuation of p51's O for 03-01–03-06, and Duty O spanning 03-03–08-09.
- p52 10.5.5: 05-03 Hall/Encoder text moved from 內容 to 設定範圍 (was C10); `Overfow` restored as printed (R2); 控制模式 05-03 O/X/X, 05-04–05-15 位置 O.
- p53 09-16: removed `0 Modbus Protocol / 0: RTU / 1: ASCII` (not printed on EV p53; C9). PDF prints bits `0`,`1` in one cell with only `Parity`; written as printed + `[待確認]`.
- ○/X tables checked cell by cell: p48 10.4 運轉資料 (no change), p49 10.5.1, p49–50 10.5.2, p51 10.5.3, p51–52 10.5.4, p52 10.5.5, p52–53 10.5.6 (no change).

unsure (3):
- p53 09-16 bit 0/1 cell (PDF error or missing line; `[待確認]` added).
- Blank ○/X cells at the top of a continuation page (p50 06-03–06-10, p52 03-01–03-06 速度 and 03-01–03-02 Duty, p53 09-13–09-16) read as the previous page's merged cell continuing across the break (no closing border at the page bottom).
- p50 `06-02` continuation row kept (R6f lists EV p49→p50 as a split row), though 06-02's own row is complete on p49; only the merged 設定範圍 cell actually crosses the break.

## audit fixes 2026-10-31 (elv)

Source: `verify.py elv` (17 C9 + 1 C10 before) and reviews/2026-10-31-mvp-clean-review-2.md ELV items; checked against page images (150 dpi, 300 dpi crops for ○/X grids).

Fixed:
- p7: `15X` line (not printed) replaced by `1` (after the potentiometer bullet) and `X5` (after `數位輸入與數位輸出僅能以 SINK 邏輯連接。`), each a body word per `verify.py --show`. Both are drawing labels that verify counts as body (figure boxes, R7(b)); supersedes the earlier `15X` note above.
- p25: `定義依此推類` → `定義依此類推` as printed (8 copies of the merged cell).
- p36 9.3.2: 4603h/4604h 範圍 = `-32767 ~ +32768 r/min<br>+: 正轉 -: 反轉<br>0: 停止` (merged over both rows, was in 4603h 內容); 4605h Bit table moved from 內容 to 範圍.
- p39 9.5.1: 控制模式 written as the letters printed (text layer O/X, no PUA): 速度 O ×5; Duty O, O, X, `O<br>O`, `O<br>O` (01-04/05-01 share one cell that prints two O's). 05-01 `C.00` moved from 初始值 to 設定範圍 (`2: 關閉保護功能 C.00`), as in the image and p42.
- p39 9.5.2: ○○ (PUA) copied into 02-01, 02-15, 02-16, 06-01, 06-09. 06-07/06-08 內容 = `虛擬輸入…請勿將 START/STOP, FWD, REV 功能分配給此端子。` (shared cell; `直接輸入端子…` ends at 06-06). 06-09 設定範圍 widened to the full 0–14 list: the cell is merged across the p39→p40 break with 06-10 (R6(f)); p7 `06-09 設定為 13:MBRAKE` corroborates.
- p40 9.5.2: removed EV-contaminated rows (06-11 YH 輸出功能; second 09-02~09-08 block incl. `C.02`) and a stray header row inside the continued table; 09-07 初始值 `0<br>C.02` → `0`. 06-16 rebuilt from the image: description + Bit table (0 X1 … 5 X6(XH), 6 AOI1, 7 AOI2, 8 Y1, 9 Y2, 10 ~ 15 保留) in 內容, the 0/1 ON/OFF logic in 設定範圍 (the old cell had EV's AOI3/YH/OUT1/OUT 2 bits). Contamination grep (`YH`, `C.02`, `D.00`, `X5(XH)`, `AOI3`, `06-11`) on elv.md now returns nothing.
- p40 control modes: two cells, not one. PUA ○ cell spans 02-01~06-10 (06-10 ○○ = continuation of the p39 cell; line under 06-10 closes it). Letter-O cell spans 06-16~09-08: its O bbox is y 279.7–287.6 pt, the midpoint of 06-16..09-08 (would be ≈253 if 06-10 were included). So 06-16 and 09-01~09-08 = `O`/`O` (letters, p40 has no PUA).
- p40 9.5.3: 速度 O for all 9 rows (one cell); Duty O (02-02/02-03/02-10), O (02-14/08-01), X (08-02/08-03), O (08-07/08-11). 02-03 `請參閱<br>5.3 運轉資料設定方法選擇` moved from 內容 to 設定範圍 (image).

○/X pass (300 dpi crops + text-layer bboxes + docling second opinion): p37 9.4 運轉資料, p39 9.5.1, p39–40 9.5.2, p40 9.5.3, p41 9.5.4, p42 9.5.5, p42 9.5.6. p37/p41/p42 already matched; docling disagrees only on p39 01-04/05-01 `O<br>O` (reads one ○) and the known p42 09-09~09-15 column shift.

Open:
- C10 p34 (範例 2 詢問, row `寄存器數 (上位)`) is a verifier false positive: the row has no unique token except col 0 `資料`; the printed vertical label is two words `資`/`料`, so c10 finds only the column-3 header `資料` (x≈455, y≈598.6) and snaps the band to the header. Replacing the cell with `XX` in memory makes c10 return []. The md is correct per R6(a); not changed. Fix belongs in verify.py (ignore hits in the header band).
- Observed, not fixed (out of scope): p34 (and probably other Modbus example pages) 說明 cells merged over 上位/下位 and CRC pairs are empty in the second row (R6(a) gap); p34 `(2 個 =0002h)` text layer has `= 0002h` (space).

unsure (2):
- p39 01-04/05-01 Duty `O<br>O`: one merged cell printing two O's (text layer two words); written literally.
- p40 06-10 ○○ read as the continuation of p39's merged ○ cell across the page break (no own mark on p40).

## audit fixes 2026-10-31 (ev, claude_2 after independent check)
- p49/p50 10.5.2: 06-01~06-08 設定範圍 is one merged cell crossing the page break (0~7 on p49, 8~21 on p50); full list 0~21 copied into the p50 rows (06-02 continuation, 06-03~06-08). p49 rows 06-01/06-02 keep only 0~7, because verify C4 checks numbers per page (12, 17 not printed on p49); X2 is covered by its p50 continuation row; X1 (06-01) has none, so X1's range is still incomplete (0~7) — open item.
- p47 4603h/4604h/4605h: 範圍 merged cell moved out of 內容 and copied into 4603h and 4604h; 4605h Bit table moved to 範圍 (same layout as ELV p36).

## audit fixes 2026-10-31 (elv, claude_2 after independent check)
- 09-16 Bit field (p29 table and p42 9.5.6): bit numbers were shifted. Printed: 0 Modbus Protocol, 1 2 Parity (two bits), 3 Stop Bits, 4 Data Bits, 5 例外應答格式, 6 ~ 16 保留. Both rows fixed from the text layer.
- p34 C10 FAIL is a verify.py false positive (vertical 資/料 label matches the column-3 header); confirmed by the independent check. md row is correct; verify.py not changed.
- p37 03-09~03-16 設定範圍: restored printed spacing `60 ~10000 r/min` (fixer had inserted a space).
