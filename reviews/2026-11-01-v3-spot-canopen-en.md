# Spot check canopen-en (pages 1-85)
Result: 🔴 3 · 🟡 5

Pages checked: 1–85, every page rendered at 110 dpi and compared with src.md. The tables were compared cell by cell. The 17 fig blocks (p7–p33) were compared against their crops. Pages 34–85 were split between two parallel checkers, and I confirmed the p54 finding myself on the image.

## Findings

1. 🔴 **p20 (5.1 PDO communication parameters): the merged Index cell is split row by row (R6a)**
   - src.md: `| 1401h：RPDO2 | 01h | COB-ID |`, `| 1800h：TPDO1 | 04h | Reserved |`, `| 19FFh：TPDO512 |  |  |  |`, and so on. Each row pairs one index with one sub-index.
   - PDF: one merged Index cell (RPDO：1400h…15FFh, 1800h…19FFh) spans all the sub-index rows 00h–06h.
   - Impact: the chunk reads as if TPDO1 (1800h) had only sub-index 04h "Reserved" and COB-ID belonged only to 1401h, so questions like "what is 1800h sub 01h" go wrong. The cleaner listed this as an open question in notes.md, and src.md is still wrong.

2. 🔴 **p25 (5.4 PDO Mapping Parameters): the same R6a break, not mentioned in notes.md**
   - src.md: `| RPDO： | 00h | Number of entries |`, `| 1600h：RPDO1 | 01h | Mapping Parameter 1 |` … `| 1BFFh：TPDO512 | 08h | Mapping Parameter 8 |`.
   - PDF: one merged Index cell (1600h…17FFh, 1A00h…1BFFh) spans sub-index 00h–08h.
   - Impact: each mapping object appears to own a single sub-index (for example 1A00h ↔ "Mapping Parameter 5" only). This contradicts the p26 example, where 1A00h has 00h–05h.

3. 🔴 **p54 (11 DEV CAN ID): the switch table is attached to Rev A, which has no switch table**
   - src.md: `DEV Rev A Parameter 09-19 toSetting` is followed by the full ID1/ID2 → Node ID grid (Off/Off→1/2 … On/On→7/8). The same grid is then repeated under `DEV Rev B/C`.
   - PDF: one table with a row-label column. The Rev A row holds only "Parameter 09-19 toSetting". The Off/On grid belongs to Rev B/C, and the column-swapped grid belongs to Rev D+.
   - Impact: a Rev A user would be told to set the Node ID with DIP switches. The manual says Rev A uses parameter 09-19.

4. 🟡 **p40 and p58 (DEV 9.2.1 and M0X 12.2.1, TPDO 1800h–1803h): the continuation row lacks its Sub-Index (R6f)**
   - src.md: `| 1800h…1803h | TPDO1…TPDO4 |  | Read/Write | unsigned8 | FEh | 上電初始值由參數 09-27 …`. The Sub-Index cell is empty.
   - PDF: this row continues sub-index 02h (Transmission type) from the previous page.
   - Impact: the 09-27 trigger list is not tied to 1800h sub-index 02h, which weakens answers to "which sub-index does 09-27 set".

5. 🟡 **p50–p53 (10.3–10.8 slave-response example frames, 6 tables): the byte positions are lost**
   - src.md: a header `0 1 2 3 4 5 6 7`, then the field list `M1: Motor State; M1: Alarm Code; M1: Current Speed; …` with no byte positions.
   - PDF: each field sits under its bytes: 0 = Motor State, 1 = Alarm Code, 2–3 = Current Speed, 4–5 = Current Encoder Index, 6–7 = Current Encoder Pos. The Hall examples (Motor Current, Hall Cnt) lose the same layout.
   - Impact: "which bytes of the 181h response are the speed?" cannot be answered from the example. It can only be derived from the 9.2.2 mapping sizes.

6. 🟡 **p74 (13.3, 304Ah M2 : Monitor Data, row 01h ~ 20h): "Reserved for BVP." is not copied into this row (R6a)**
   - src.md: the 00h row has `M2 : Monitor Data<br>Reserved for BVP.`. The row `| 304Ah | M2 : Monitor Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | … ( Modbus Address 0x4A00 ) |` has no note.
   - PDF: "Reserved for BVP." sits in the merged Description cell, level with the 01h ~ 20h row.
   - Impact: the data row (Modbus 0x4A00) does not say it is reserved on BVP, so an answer could tell a BVP user to read it.

7. 🟡 **p11 (4.3.1 SDO Upload Initiate request): bit fields are mis-assigned**
   - src.md: the 5-field header from the response table (`7~5 | 4 | 3~2 | 1 | 0`) with `ccs = 2 | x |  |  | `.
   - PDF: the request has two fields: 7~5 = `ccs = 2`, 4~0 = `x`.
   - Impact: bits 3~0 look undefined instead of "not used, 0", and x is attached to bit 4 only.

8. 🟡 **p60/p61: row 3051h 03h (M1: MultiDrive Data2) is stored twice, and one copy is on the wrong page**
   - src.md: the row ends the p60 table and also opens the p61 table.
   - PDF: it is printed only at the top of p61.
   - Impact: no value is lost, but a citation can point to p60. The same pattern occurs on p58/p59 with 3001h 01h~20h (identical values).

## Waivers in range (confirmed on image)
- **p8, C10 (DLC/Data):** true. DLC and Data are in the Item column. The checker matched the words in the sentence "ID + RTR + DLC + Data" above the table.
- **p19, C11:** true. The glyph after "cea" in the hex Device Index reads as the digit 1 in the crop.
- **p61, C10 (02h):** true. The last row's 02h (305Bh) is in the Sub-Index column. The 02h in Reference Value belongs to the 00h row.
- **p78, C10 (02h):** true. 02h is in the Sub-Index column of the TPDO continuation row. The other 02h is inside the Remarks text "TransmissionType = 02h".

## Cleaner's changes confirmed
- p45 (single table)
- p48 (3051h 03h restored)
- p59/p60 (303Dh/303Eh moved to p59; the PDF's p60 starts with 303Fh)
- p21 ("Transmission type = 0" is printed above the diagram and removed from the fig block; the value is still in the body sentence, so nothing is lost)

## What I checked
- **p6–p18:** revision table; CAN frame formats (p7→p8 continuation); Item table; CAN-ID table (19 rows); all SDO download/upload/segment/abort frame tables and examples. The Data0 summary's merged Remarks is copied to all 4 rows. All 31 abort codes. The p17→p18 split example row has ID/RTR/DLC filled. Firmware-version steps.
- **p20, p25, p26:** PDO communication and mapping parameter tables.
- **p28–p33:** EMCY data, 35 error codes, error register; NMT state, heartbeat and command tables.
- **p34–p59:** OD overview and ranges; DEV general objects (merged 1003h/1010h/1011h sub-rows, 1017h); DEV PDO settings; every 1600h–1603h / 1A00h–1A03h mapping row for 09-26 = 0 and = 1 (sub-index, R/W, type, reference value against Remarks); p44→p45→p46 splits; Modbus mapping; Multi-CMD; DEV CANBus examples (frames, the 096Eh = 2414 result, prerequisites 01-11/01-12/01-27/01-28/09-26); p54 CAN ID; M0X general objects, PDO settings, Modbus mapping and ParameterRAM.
- **p60–p85:**
  - p60–p61: ParameterRAM and 12.4 Multi-CMD.
  - p62–p74: BVP general objects, PDO setting and trigger lists, all mapping tables for = 0 and = 1, Modbus mapping, Multi-CMD (3052h and 305Ch copied correctly).
  - p75–p85: OMSX general objects, PDO setting, all mapping tables (including 1A03h 00h = 04h), Modbus mapping.
  - Row splits p63→p64, p64→p65, p76→p77 and p77→p78 keep their identifying cells. The p85→p86 boundary has no split row.
- **Fig blocks (all in p7–p33):** p7-f1, p15-f1 (all labels and both CS lists), p19-f1 (fields and all 10 log rows), p21-f1, p22-f1, p23-f1, p24-f1, p24-f2, p25-f1, p25-f2, p26-f1 (11 table rows and 8 bytes), p27-f1, p28-f1, p31-f1, p32-f1, p32-f2, p33-f1. Every block was compared with its crop. None has a missing printed label or value, or text that is not in the figure.

---

# Spot check canopen-en (pages 86-169)

Result: 🔴 0 · 🟡 3

Pages checked: 86-169 (all 84 rendered at 110 dpi and compared with src.md; four sub-checkers, each sampled again by the lead: p110, p111, p124-f1, p153-f1 checked again on the image).

## Findings

### 1. 🟡 p147-p166: fig captions name the next step in the TwinCAT walkthrough
- src.md: the `[圖]` caption of each screenshot block is the step bullet printed *below* the figure, but that bullet is the next step. Examples: p153 `[圖] Create link for Statusword`, but the block's content is the "Attach Variable nDataIn1 (Input)" dialog with `Position Actual Value > IB 3.0, DINT [4.0]` selected. p157 `[圖] Create link for Target Velocity` sits on the nDataOut1 / `Target Position > QB 3.0` dialog. p159 `[圖] Create link for Controlword` sits on the `Target Velocity > QB 7.0` dialog. p161 `[圖] Set OP Mode to 8 (CSP) during connection` sits on the `Controlword > QB 0.0, UINT [2.0]` dialog. p147 `[圖] Select and open the file` sits on the Load-PDOs-from-EDS menu. p148 `[圖] Right-click on MOTION → Add New Item...` sits on the EDS open-file dialog and the "Old PDOs will be deleted" prompt.
- PDF: each step's text is printed above the screenshot that shows it. The text below a screenshot starts the next step. Affected: p147, p148, p149-p159, p161, p164-f1, p166. Captions that fit: p160, p162, p163, p164-f2, p165. The values inside the blocks are correct.
- Impact: a chunk retrieved for one variable link (for example Statusword) brings back the previous variable's dialog and process-image offset, so a step-by-step answer can pair a variable with the wrong IB/QB offset.

### 2. 🟡 p129: the Method 33-34 drawing is filed under the Method 17-30 figure
- src.md: one block `p129-f1`, captioned `17.6.5.7 Method 17-30: ...`, holds both the Method 19 drawing and the 33/34 drawing (`33`, `34`, `Index Pulse`). The heading `17.6.5.8 Method 33-34: Using Z Pulse only` and "The actions are approximately as shown below:" come after the block, with no figure content under them.
- PDF: the 17.6.5.8 heading is printed between the two drawings. The 33/34 drawing (33 goes negative, 34 goes positive, each to the nearest index pulse) is below it.
- Impact: a question about homing method 33/34 retrieves a heading that promises a figure and shows nothing; the 33/34 content sits in a chunk labelled Method 17-30. (The waiver for p129 is true; this finding is about where the content sits, not the C11 count.)

### 3. 🟡 p110: the three SI-unit bit diagrams were not transcribed
- src.md: `[待確認：the three SI unit bit diagrams are images and are not listed in figures.json; not transcribed]`, then only the three titles `Object 60A8h/60A9h/60AAh: SI unit ...`.
- PDF: bit-field diagrams with fields 31-24 `FDh (means 10^-3)`, 23-16 `01h (means m)`, 15-8 `00h` / `03h (means s)` / `57h (means s^2)`, 7-0 `reserved (00h)`, and MSB/LSB.
- Impact: the 17.2.7.4 chunk has no values. All the values are repeated in the p111 table, which src.md copies correctly, so nothing is lost from the document; only the context is weaker. figures.json is missing these three images.

## Not findings (PDF copied verbatim or already flagged)
- p105 Statusword table: the Function labels are printed two columns off in the PDF itself; src.md copies them and flags the row `[待確認]`. The bit description list gives the correct mapping.
- p142 figure prints `Torque slope (60B7h)` (the tables say 6087h); src.md copies the PDF.
- p130 `609Ah` FunctionDescription `Deceleration`, as printed (already flagged 待確認).

## Waivers (pages in range)
All true on the image:
- p121: the "Position window time (6068h)" label is cut off at the top of the crop; the block keeps it.
- p129: the crop includes the 17.6.5.8 heading and sentence; 33 and 34 are each printed once.
- p132, p139: the crop contains the section heading, which the block keeps as its caption. The waiver says "clips", but the crop actually includes the heading; the reason holds either way.
- p148: the faint taskbar text EK1100_OMS1_Demo - TcXaeShell is present.
- p156: the address field is clipped at `296 (` plus half a glyph.
- p160: nCtrl2 is partly hidden by the context menu.
- p162: the TxPDO 4 row is cut off at the bottom.
- p166: the Kv-Factor value is highlighted and one glyph wide, so it cannot be read.

## Checked
### p86-106
- Pages 86-106, each rendered at 110 dpi and compared with src.md cell by cell.
- p86 table 14.4 (3051h/305Bh): merged Index/Description cells copied to every row; sub-index, access, type and value all match.
- p87-88 table 15.1 Multi-drive commands (ISTOP…NULL): Echo/NoEcho codes, conditions, DATAn-1/n-2. The split across p87/p88 repeats the header; every row is self-identifying.
- p89 table 15.2: the merged motionCondition cell (ISTOP+JG) is copied to both rows, and the merged DATA cell is correct. Notes FC 67h/43h are present. The p89→p90 continuation list (2 items) sits on the correct page.
- p91 Control Mode→Mapping table (merged 0-3 cell is correct).
- p91-96 MultiCMD PDO mapping (09-26=0 and =1): 1600-1603h and 1A00-1A03h, all sub-indices 00-08h, all hex reference values and remarks. Split rows at p91/92, 92/93, 93/94, 94/95 and 95/96 all carry Index/Description (R6f OK).
- p96-98 CiA402 EtherCAT PDO mapping: all values, including `00000008` (no h, as printed) on p98 1A03h:01. Splits at p96/97 and p97/98 are OK.
- p99-101 CiA402 CAN PDO mapping: all values. Splits at p99/100 and p100/101 are OK.
- p102 fig block p102-f1 vs crop: every state label (9 boxes incl. Start) and every transition number 0-16 is present. The block has no text that is not printed in the figure.
- p103 State function support table (5 rows × 8 states + remarks) and transitions 0-12. The p104 continuation 13-16 sits on the correct page.
- p104 object dictionary ranges, modes of operation (1,3,4,6,8,9,10), Controlword bit table.
- p105 command encoding table (8 rows, bits and transitions), Statusword table (see note), bit descriptions.
- p106 state encoding table (8 patterns), important notes.
- Waivers: canopen-en.json has no entries in pages 86-106. Its waiver pages are 8, 19, 61, 78, 121, 129, 132, 139, 148, 156, 160, 162 and 166.

### p107-127
- Pages 107-127: all rendered at 110 dpi and compared with src.md, page markers in the right places.
- Formula/example text p107-108 (608Fh, 6091h, 6092h, 6096h, linear stage example values 2048/1/1/1/5/1): match.
- Tables: p109 position objects (607Ah, 607Dh, 607Fh, 6080h, 608Fh) and 6091h; p110 split row 6091h "Example 5:1 → 5/1" (R6f: id carried over) plus 6092h; p110 6096h/6097h/60A2h; p111 60A8h/60A9h/60AAh bit fields and examples; p114 PP controlword/statusword bits 4,5,6,8,9 / 10,12,13; p115-116 PP object tables (607Ah, 607Dh, 6062h, 6064h, 60FCh, 6081h, 607Fh, 6080h, 6082h, 6083h, 6084h, 6085h, 60C5h, then the split table on p116 with 60C6h); 60F2h bit fields; p116-117 PP vs CSP table split across pages; p118-119 CSP statusword bits 10/12/13 (split across pages); p119 CSP core objects (607Ah, 60B0h, 60B1h, 60B2h Integer16, 60C2h, 607Dh, 6064h, 6085h, 6080h, 6072h Unsigned16); p121-122 position-control objects (6063h, 6064h, 6065h, 6066h ms, 6067h, 6068h ms, 60F4h, 60FAh, 60FCh); p122 homing classification (Methods 1, 2, 3-14, 17-30, 33-34, 37); p123 HM controlword and the statusword truth table (7 rows, bits 13/12/10): all match.
- Fig blocks checked against the page images, both ways: p112-f1, p113-f1, p117-f1, p118-f1, p120-f1, p120-f2, p121-f1, p124-f1, p124-f2, p125-f1, p126-f1, p127-f1. Every printed label and value is in its block, the blocks hold nothing that is not printed, and the On/Off order and circled method numbers are right.
- Waiver p121 (C11): true. The page prints "Position window time (6068h)" above the line into the Timer, and the crop p121-f1.png cuts it off at the top edge. The block keeps the label.

### p128-148
- Pages 128-148: every page rendered and compared with src.md.
- Tables: p130 (6098h/607Ch/6099h/609Ah, 60E3h, 60FDh), p132 PV controlword, p133 PV statusword + core objects (10 rows), p134 continuation (607Fh, 6080h), p136 CSV controlword, p137 CSV statusword + core objects (10 rows), p139 PT controlword/statusword/core objects, p140 continuation (9 rows, merged notes cells for mA/mV rows read correctly), p142-143 CST statusword split row bit 12 (R6f, identifying cells repeated), p143 CST core objects (13 rows), p144 60CAh split row (R6f, 4: allRangeLimit kept with 60CAh), extra objects (8 rows), 60CAh value table 0-4. All values match.
- Fig blocks against crops, both directions: p128-f1, p129-f1, p132-f1, p135-f1, p136-f1, p139-f1, p142-f1, p146-f1, p147-f1, p148-f1. Labels and object indices all present, and no invented text. The only issues are the placement and caption problems above.
- Waivers in range: p129 (crop includes the 17.6.5.8 heading and sentence; 33 and 34 printed once each): true. p132 and p139 (crop contains the section heading, which the block keeps as its caption; "clips" here means "includes"): true. p148 (faint taskbar text "EK1100_OMS1_Demo - TcXaeShell" under the dialog): true.

### p149-169
- Pages 149-169 rendered at r110, all viewed. p162 SDO tables also checked at r250.
- Fig blocks compared with page/crop both ways: p149-f1, p150-f1, p151-f1, p152-f1, p153-f1, p154-f1, p155-f1 (all 18 IB offsets/types), p156-f1, p157-f1 (QB offsets), p158-f1, p159-f1, p160-f1, p161-f1, p162-f1 (both SDO tables: 21 rows, idx/sub/len/dec/hex all match; Edit SDO Entry 0x6060/0/1/8), p163-f1 (encoder parameter table incl. 0.00005, 0x00FFFFFF), p164-f1 and p164-f2 (dynamics tables 25/30/250/250/25/25/250/30/30/25/10/5), p165-f1 (ERR 0x1024), p166-f1, p167-f1 (scope readouts checked against the crop: 680mV, 485.080000ms, AX/AY/BX/BY/Δ, 497.5 Hz, channel scales), p167-f2 (all object indices 60B2h/6071h/60FFh/607Ah/6077h/606Ch/6064h, 303Fh sub 05h).
- Text tables: p168 RPDO1 1600h, RPDO2 1601h, TPDO1 1A00h (every mapping value, Subindex 0 counts, 0.1 % notes); Core Object table split across p168→p169 (each row on p169 has its own Object ID; nothing lost at the break, no merged cells dropped).
- Body steps on p161 (SDO Index/Subindex/Length/Value) and p163 (axis parameters) match the page.
- Waivers in range confirmed true on the image: p156 (296 ( + half glyph), p160 (nCtrl2 hidden by menu), p162 (TxPDO 4 row cut at bottom), p166 (Kv-Factor value highlighted, not legible).

## Fixes applied 2026-11-01 (claude_2)
All 3 🔴 and 8 🟡 fixed in src after checking each on the page image; image-only additions and R6f carry-overs waived page by page (18 entries; old p129 C11 waiver replaced). verify PASS, figcheck 0.

## Independent recheck of 🔴 fixes 2026-11-01
A separate Sonnet checker compared the current src with the page images: canopen-zh all 6 🔴 fixed, canopen-en all 3 🔴 fixed; no new errors. Details kept locally (confidential).
