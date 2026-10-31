# Spot check canopen-zh (pages 1-86)

Result: 🔴 3 · 🟡 5

Pages checked: 1-86 (all tables cell by cell; all 17 fig blocks p7-f1 … p35-f1 against their crops; waivers p2, p7, p28, p37, p40, p41, p42, p59, p60, p61, p81 on the image). Four segment checks; 🔴 items re-confirmed against src.md by the lead.

## Summary of findings
1. 🔴 p12: the merged 備註 cell of the SDO write-size table (2Fh/2Bh/27h/23h) is split across rows instead of copied into each row (R6a). Rows lose their success/failure codes.
2. 🔴 p53-56: in 6 TPDO response tables (10.3-10.8), 2-byte fields (bytes 2-3, 4-5, 6-7) are written as single bytes shifted left, so Encoder Pos / Hall Cnt / Current etc. end up at the wrong byte positions.
3. 🔴 p84-86: OMSX 14.2.2.x mapping tables. In mapping = 1, 1A03h 05h-08h are lost; a stray 1601h group sits in the mapping = 0 table; the 1A00h/1A02h rows are on the wrong pages.
4. 🟡 p33 fig p33-f1: the NMT transition numbers (1)-(15) are written as a number bag, so they are not tied to their arrows.
5. 🟡 p23/p34/p35 figs: printed figure titles are dropped (Transmission type = 0, Heartbeat protocol, NMT message protocol).
6. 🟡 p67/p80: the RPDO 01h continuation row has 備註 text the PDF does not print (11-/29-bit labels blurred).
7. 🟡 p66/p79: 參考值 values printed on the next page are duplicated onto this page.
8. 🟡 p76: the 3045h 01h~20h row is printed only on p77 but is duplicated onto p76.

## Waiver notes (no value impact)
- C3 p37/p40/p41/p59: the reason ("image shows traditional 參/數") is not accurate. On the image these pages print mixed forms (保存參数, 恢復默認参數), the same as the text layer. No value is lost; the reason should be reworded.
- C10 p61/p81 (also p42): the 02h Sub-Index cell is blank on the image. 02h is copied from the previous page per R6f, not "printed in its own column". The content is correct; only the reason wording is off.
- p2, p7, p28: the reasons are true on the image.

## Segment details
### Spot check canopen-zh — part 1 (PDF p1–22, tag a)

#### Pages checked
- p1: title / Rev — OK.
- p2–4: TOC — empty in src; waiver p2 (C3, TOC title 內容 dropped per R3(b)) confirmed on image.
- p5: product line + section link list — OK.
- p6: REV HISTORY table — OK.
- p7: fig p7-f1 (3 nodes × MCU/Transfer/Receiver/CAN Transceiver/CAN High/CAN Low) vs crop — all labels present; waiver p7 (C11, node label repeated per row) confirmed. Base/extended frame-format tables — generic CAN bit layout, flattened; no Dexmart values lost.
- p8: extended frame table cont., ID/RTR/DLC/Data table — OK.
- p9–10: Pre-defined CAN-ID table (incl. continuation row 701h–77Fh on p10) — all IDs, specs, Yes/No OK.
- p11: SDO Basic table, Download initiate / response bit-layout tables — OK.
- p12: Data 0 write-size table, 03-01 write example + response — **finding 1**; example frames OK.
- p13: Upload response layout, Data 0 response table (merged 正常回應 copied to 4Fh…41h correctly), 3000h/0Ah request — OK.
- p14: response 4Bh … 6E 09h, segment layouts, 3082h request — OK.
- p15: all six segment frames + t/n/c notes — OK.
- p16: serial number byte list / 2036I04A0020 — OK.
- p17: fig p17-f1 flow chart vs crop — every message, Data 0 value and both CS lists (0Dh…01h / 1Dh…11h) OK.
- p18–19: Abort layouts, abort-code table across page break (0503 0000h … 0800 0024h) — all codes/descriptions OK (PDF itself prints "0800 0024h" twice in last row; src faithful).
- p20: abort example (PDF prints 32h in Data 2; src faithful), FWVersion steps 1–5 table, FW Version string — OK.
- p21: fig p21-f1 InnoMaker screenshot vs 400-dpi crop — settings and all 10 log rows (incl. 0X41 0A 10 00 1C …) OK.
- p22: PDO comm-parameter table (merged Index list copied to every sub-index row 00h–06h) — OK.

#### Findings (1)

1. 🔴 p12 — table "傳送 Data 0 / 描述 / 備註". The 備註 column is ONE merged cell spanning all four rows (2Fh, 2Bh, 27h, 23h); src split its lines across rows instead of copying the whole text into each row (R6a).
   - src.md: `| 2Fh | 寫 1 個 Byte 資料 | 是否成功寫入可以看回應封包的 Data 0 |` / `| 2Bh | 寫 2 個 Bytes 資料 | 寫入成功：Data 0 = 60h |` / `| 27h | … | 寫入失敗：Data 0 = 80h<br>( 請參考 Abort SDO transfer protocol ) |` / `| 23h | … | 寫入失敗：Data 0 = 80h<br>( 請參考 … ) |`
   - PDF: every row (2Fh, 2Bh, 27h, 23h) shares 備註 = 是否成功寫入可以看回應封包的 Data 0<br>寫入成功：Data 0 = 60h<br>寫入失敗：Data 0 = 80h<br>( 請參考 Abort SDO transfer protocol )
   - Impact: 2Fh row loses the success/failure codes, 2Bh loses the 80h failure code, and 27h/23h read as if those writes always fail (no 60h success code), so an answer to "what does a 2Fh/23h write return" could come out wrong.


### Spot check canopen-zh — part 2 (tag b), PDF p23–43 (+ p44 top)

#### Pages checked
- p23: body text, fig p23-f1 against crop and page.
- p24: fig p24-f1 (SYNC protocol), body text.
- p25: fig p25-f1 (three waveforms, SYNC Counter labels), body.
- p26: figs p26-f1, p26-f2, body.
- p27: figs p27-f1, p27-f2; PDO Mapping table (merged Index cell copied into all 9 rows; TPDO list sits under the "RPDO：" label as printed).
- p28: continuation header plus empty row (waiver C2 confirmed on the image); fig p28-f1 (1A00h/3046h tables, PDO data field bytes all match).
- p29: EMCY text; fig p29-f1 state diagram (1–5).
- p30: fig p30-f1; EMCY data byte table; error code table 0000h–8000h.
- p31: error codes 8100h–FF00h; Error Register bits 0–7.
- p32: NMT state list; service/state O-matrix (all cells match).
- p33: fig p33-f1 plus the (1)–(15) legend; Boot-up ID/Data.
- p34: heartbeat table; figs p34-f1, p34-f2.
- p35: NMT command table 01h/02h/80h/81h/82h; fig p35-f1.
- p36–38: OD overview, communication profile area, general communication objects (types), Dexmart drive parameter ranges/type/R/W: all values match.
- p39–40: DEV general comm objects (1003h/1010h/1011h sub-index rows carry their own index); PDO Setting 1400h 00h/01h.
- p41–42: rows split across the p40/41 and p41/42 breaks carry index, description and sub-index (01h, 02h) on the second page (R6f OK). All defaults, types and access match. Waivers C3 p40/p41 and C10 p42 checked.
- p42–43: PDO Mapping 1600h–1603h 01h: every mapping value and remark matches.
- p44 top: no row is split at the p43/p44 break. The 1603h group continues on p44 and every row there keeps 1603h / RPDO4 Mapping and its own sub-index. OK.

#### Findings (2)

1. 🟡 p33, fig p33-f1. src.md: `Initializing … Stopped` followed by one bag line `(1) (2) (3) … (15)`. PDF: each number labels a specific transition arrow, e.g. (3) Pre-Operational→Operational, (4) Operational→Pre-Operational, (5) Pre-Op→Stopped, (6) Stopped→Operational, (7) Stopped→Pre-Op, (8) Operational→Stopped, (2) Communication Reset→Pre-Op, (9)(10)(11) into Application Reset, (12)(13)(14) into Communication Reset, (15) exit. Impact: the legend gives only the target state, so the source state of each transition is lost. This is the "number bag" R7 forbids.

2. 🟡 p23 / p34 / p35, fig titles dropped. The p23-f1 title `Transmission type = 0` sits above the crop bbox and is in neither the fig block nor the body. The p34-f1 title `Heartbeat protocol` and the `NMT message protocol` titles of p34-f2 and p35-f1 are inside the crops but missing from the blocks. p24-f1 and p30-f1 keep their equivalent titles. Impact: low. The body prose and caption lines cover the context, but these printed labels are lost.

#### Waiver note (no severity)
- C3 p37/p40/p41: the reason is inaccurate. At 300 dpi the image shows exactly what the text layer has: `保存參数` (traditional 參 + simplified 数) and `恢復默認参數` (simplified 参 + traditional 數). src.md writes `保存参數` / `恢復默認参數`, so the cleaner changed glyphs instead of following the image. No value is lost and support answers are unaffected, but the waiver's justification ("image shows 參/數") is false.

#### Not findings (checked, fine)
- The p23-f1 block sits before `其中，同步封包訊號 ( SYNC ) 如下：`; on the page that sentence follows the figure. The p34 heartbeat fig is printed above the 7.3 heading and p34-f2 above the 7.4 heading. Order only.
- The p36 1400h–1BFFh sub-ranges are written as separate rows with the range in the Index Range column (PDF prints them inside the description cell). All values are kept.


### canopen-zh spot check — part 3 (PDF p44–65, + p66 top) — tag c

#### Pages checked
- p44: OD table cont. (1603h RPDO4 02h–08h, 1A00h, 1A01h, 1A02h 00h) — all cells match; 1A02h desc carried from p45 OK.
- p45: 1A02h/1A03h TPDO mapping + 9.2.2.2 (09-26=1) 1600h 00h–06h — match.
- p46: 1600h–1603h RPDO mapping — match.
- p47: 1603h 08h, 1A00h–1A02h (Hall Cnt / Shunt I variants) — match.
- p48: 1A02h/1A03h end + 9.3 Modbus Register table 3000h–3005h — match.
- p49: 3005h–3042h incl. 300Ah multi-value row — match.
- p50: 3042h–3048h + 9.4 Multi-CMD 3051h/3052h/305Bh — match.
- p51: 305Ch — match.
- p52: 10.1/10.2 SDO read/write frame tables, 096Eh (2414), EEPROM note — match.
- p53: SDO write response; 10.3 cmd frame (0Ah, B8h 0Bh) — match; 10.3 TPDO response table — FINDING 1.
- p54: 10.4 response, 10.5 cmd + response, 10.6 cmd — cmd frames match; responses — FINDING 1.
- p55: 10.6 response, 10.7 Hall cmd (01h B8h 0Bh) + response, 10.8 cmd row split p55/p56 (ID/RTR/DLC copied, OK) — responses FINDING 1.
- p56: 10.8 cmd second part + response — response FINDING 1.
- p57: 11 DEV CAN ID table (Rev A / B/C / D+ with swapped ID1/ID2 header order) — match.
- p58: 12.1 M0X general objects 1000h–100Ch — match.
- p59: 100Dh–1017h, 12.2.1 1400h–1403h 00h/01h — match. Waiver C3 p59 checked (see note).
- p60: 1400h 02h–06h, 1800h 00h–02h (first part) — match. Waiver C3 p60: OK.
- p61: 1800h 02h second part (options 1–15, EventTime values) + 03h–06h; 12.2.2 text; 12.3 3000h/3001h — match. Waiver C10 p61 checked (see note).
- p62–p63: 12.3 Modbus Register 3001h–3048h; 12.4 3051h 00h — match.
- p64: 3051h 01h–03h, 305Bh — match (no 3052h/305Ch on M0X, as printed).
- p65: 13 BVP OD, 13.1 1000h–1009h — match.
- p66 top: p65 ends with complete 1009h row; p66 starts new row 100Ah — no split row at this break, nothing to copy. OK.
- No figures in range.

#### Findings

1. 🔴 p53, p54 (×2), p55 (×2), p56 — TPDO response tables in 10.3–10.8: multi-byte fields put one byte column each, shifting them left.
   - src.md (e.g. p53 181h): `| Data / 0 M1: Motor State | Data / 1 M1: Alarm Code | Data / 2 M1: Current Speed | Data / 3 M1: Current Encoder Index | Data / 4 M1: Current Encoder Pos | Data / 5 (empty) | Data / 6 (empty) | Data / 7 (empty) |`
   - PDF: byte 0 Motor State, byte 1 Alarm Code, **bytes 2–3** Current Speed (merged), **bytes 4–5** Current Encoder Index (merged), **bytes 6–7** Current Encoder Pos (merged). Hall tables (p55 10.7, p56 10.8): bytes 2–3 Current Speed, 4–5 Motor Current, 6–7 Hall Cnt.
   - Same error in all 6 response tables (181h p53, 181h p54, 281h p54, 281h p55, 181h p55 Hall, 281h p56 Hall).
   - Impact: answer to "which byte(s) hold Current Speed / Encoder Pos / Hall Cnt in TPDO1/2" comes out wrong (e.g. Encoder Pos = byte 4 instead of bytes 6–7; bytes 5–7 look unused). Fix per R6a: write each merged value into both of its byte columns.

#### Waiver notes (no value impact)
- C3 p59: reason says cleaned text uses the traditional 參 shown on the image; at 300 dpi the image itself prints simplified 参 in 1010h 「保存参數」 and 1011h 「恢復默認参數」, and src.md keeps 参 there (matching the image). Content is correct; the waiver reason is not exactly accurate for p59.
- C10 p61: reason says the Sub-Index cell 02h is printed in its own column on the image; on p61 the 02h row is the continuation of the p60 split row and its Sub-Index cell is blank on the image — 02h was copied per R6f. Content correct; reason wording inaccurate.
- C3 p60: fine.

#### Out of range, seen in passing (for whoever has p66–67)
- p66 bottom / p67 top: the 1400h 01h row is split across the break; src.md p66 參考值 already lists `RPDO4 00000500h + Node-ID<br>20000500h + Node-ID`, while on the p66 image the 參考值 cell ends at `00000500h + Node-ID` (20000500h is on p67). Check there.


### Spot check canopen-zh — part 4 (tag d): PDF pages 66–86

#### Pages checked
- p66: 13.1 general objects tail (100Ah–1017h) + 13.2.1 RPDO setting 00h/01h — every cell.
- p67: RPDO 01h continuation, 02h–06h; TPDO 00h–02h — every cell.
- p68: TPDO 02h continuation (09-27 option list 0–15), 03h–06h; 13.2.2 note; 13.2.2.1 1600h 00h–02h.
- p69–p70: 1600h–1603h, 1A00h, 1A01h 00h–04h (mapping = 0) — values, sub-indices, BVP notes.
- p71: 1A01h 05h–08h, 1A02h, 1A03h; 13.2.2.2 1600h 00h.
- p72–p74: mapping = 1 tables 1600h–1A03h — every value.
- p75–p77: 13.3 Modbus register mapping (3000h–3048h, Modbus addresses), 13.4 Multi-CMD (3051h–305Ch).
- p78–p79: 14 OMSX OD intro, 14.1 general objects (1000h–1017h), 14.2.1 RPDO 00h/01h.
- p80: RPDO continuation 01h, 02h–06h; TPDO 00h–02h.
- p81: TPDO 02h continuation (09-27 list), 03h–06h; 14.2.2 note; 14.2.2.1 1600h 00h/01h. Waiver C10 p81 checked on image: 02h in Sub-Index column is the R6f-repeated sub-index of the continuation row (the PDF cell on p81 is blank; 02h is printed on p80). Correct value, no loss; waiver wording ("in its own column on the image") is slightly off but harmless.
- p82–p83: OMSX mapping = 0, 1600h–1A02h.
- p84–p86: OMSX 1A03h (mapping = 0), 14.2.2.2 mapping = 1 tables 1600h–1A03h.
- No figures in range.

#### Findings (4)

1. 🔴 **p84–p86 (OMSX 14.2.2.x mapping tables): rows reordered, misplaced, and 1A03h rows lost.**
   - src p86 (14.2.2.2, mapping = 1) has `1A03h | TPDO4 Mapping` only for 00h–04h, placed *before* 1A00h; sub-indices 05h, 06h, 07h, 08h (`unsigned32 | 00000000h`) are missing. They are not anywhere else in the mapping = 1 table.
   - PDF p86: 1A00h 08h (continuation), 1A01h 00h–08h, 1A02h 00h–08h, **1A03h 00h–08h** (05h–08h = 00000000h).
   - Also src p84 puts a block `1601h | RPDO2 Mapping | 00h…08h` inside the 14.2.2.1 (mapping = 0) table between 1A02h and 1A03h. The PDF p84 has no such rows there; 1601h belongs to the mapping = 1 table on p84 (00h–06h) and p85 (07h–08h). In src the mapping = 1 1601h rows are on p85, after 1A00h. src p86 repeats 1A00h 00h–08h, but PDF p86 prints only the 08h continuation row. src p83 holds 1A02h 07h/08h, which PDF prints on p84.
   - Impact: in mapping = 1, 1A03h sub-indices 05h–08h are lost. The mapping = 0 table has an extra 1601h group, and page citations for p84–p86 rows are off. The values are the same as the real ones (zeros), so a wrong answer is unlikely, but rows are lost and attached to the wrong table.

2. 🟡 **p67 and p80: continuation row of RPDO 01h has Remark text that the PDF does not print.**
   - src p67: `| 01h | … | 00000500h + Node-ID<br>20000500h + Node-ID | RPDO4 00000500h + Node-ID<br>20000500h + Node-ID |`. src p80 has the same with 備註 `RPDO4 00000500h + Node-ID<br>20000500h + Node-ID`.
   - PDF p67 / p80: the Remark/備註 cell is empty on the continuation row. The Example/參考值 cell prints only `20000500h + Node-ID` on p67, and `00000500h + Node-ID 20000500h + Node-ID` on p80.
   - Impact: invented remark text without the 11Bits/29Bits labels, so the 11-bit vs 29-bit meaning is blurred. The values are right.

3. 🟡 **p66 and p79: Example values printed on the next page are copied onto this page too.**
   - src p66 Example cell ends `…RPDO4 00000500h + Node-ID<br>20000500h + Node-ID`. PDF p66 ends at `00000500h + Node-ID`; `20000500h + Node-ID` is printed on p67.
   - src p79 參考值 ends `RPDO4 00000500h + Node-ID<br>20000500h + Node-ID`. PDF p79 ends at the `RPDO4` label; both values are printed on p80.
   - Impact: a duplicate value on the wrong page, so the page citation is off. No value is lost.

4. 🟡 **p76: row printed only on p77 is duplicated onto p76.**
   - src p76 ends with `| 3045h | Parameter RAM: 09-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 09-01 ( Modbus Address 0x4500 ) |`. That row also appears correctly on p77.
   - PDF p76 ends at `3045h … 00h … 20h`; the `01h ~ 20h` row is printed only on p77.
   - Impact: the row is duplicated and its page citation is off. No value is lost.

Everything else in pp66–86 matched the images cell by cell: indices, sub-indices, access, data types, example values, mapping codes, and Modbus addresses. Merged Index/Description cells are repeated on every row.

---

# Spot check canopen-zh (pages 87-173)

Result: 🔴 3 · 🟡 5

Pages checked: 87–173. Each page was rendered at 110 dpi and compared with src.md. Each fig block was compared with its crop and with the page.

## Findings

### 🔴 1. p128, Method 4 homing steps: the step text is split between the prose and the fig block
- src.md: the prose keeps only the Chinese half of each step ("若 往右移動 / 當 觸發 時, 尋找右邊第一個 設為原點 …"). Fig block p128-f1 keeps only the English half ("1. Home Switch = Off →", "2. Home Switch = On Z Pulse →"). The line also carries a [待確認] marker.
- PDF: each step is one line in a code box, e.g. "1. 若 Home Switch = Off → 往右移動" and "2. 當 Home Switch 觸發 = On 時, 尋找右邊第一個 Z Pulse → 設為原點". Case 2 steps 1–3 are printed the same way.
- Impact: no chunk ties a switch state to a direction or an edge, so a support answer for Method 4 would be wrong or impossible.

### 🔴 2. p130, Method 6 homing steps: same split
- src.md: the prose has "若 往右移動 / 觸發 往左移動 / 當 再次觸發 時, 尋找左邊第一個 設為原點 …". Fig block p130-f1 has "1. Home Switch = On →" etc.
- PDF: "1. 若 Home Switch = On → 往右移動 / 2. 觸發 Home Switch = Off → 往左移動 / 3. 當 Home Switch 再次觸發 = On 時, 尋找左邊第一個 Z Pulse → 設為原點".
- Impact: the Method 6 procedure is lost.

### 🔴 3. p133, top figure (Method 19) not transcribed
- src.md: only the marker `[待確認：p133 頁首上方的圖（Method 19，無文字層）未列於 gates figures.json，無法建立圖塊，未轉錄]`. There is no fig block.
- PDF: a figure printing "Mode19: Start Position Case1", "19", "Mode19: Start Position Case2", "19", and "Home switch" with Off / On. It shows Method 19 homing to the switch edge from either start side.
- Impact: the only figure for the no-Z-pulse methods is lost. The root cause is that the figure is missing from gates figures.json, so the gate must add it before the block can be created.

### 🟡 4. p87, rows on the wrong page and out of order
- src.md: p87 opens with nine rows, `1A03h TPDO4 Mapping 00h…08h`. src p86 already has 00h–04h, so those rows appear twice. Inside the §14.3 table, `300Ah 維修命令 / 3014h Net-IO / 3033h Alarm 履歷 00h` sit before 3000h.
- PDF: all of 1A03h 00h–08h is printed on p86. On p87, 300Ah / 3014h / 3033h are printed after 3009h, at the bottom of the page.
- Impact: 1A03h 05h–08h is cited to the wrong page. No value is wrong.

### 🟡 5. p88–89, duplicated rows; 3048h has no description on p88 (R6f)
- src.md: p88 repeats 300Ah / 3014h / 3033h and includes the `3048h … 01h ~ 20h … 0x4800` row. Both 3048h rows on p88 have an empty Description (`| 3048h |  | 00h |`). p89 repeats 3046h M1 : Monitor Data and 304Ah M2 : Monitor Data.
- PDF: p88 shows only 3048h 00h. Its merged description "通訊 ( RS232, RS485 ) 錯誤碼履歷" is printed on p89, together with the 01h~20h continuation row and then §14.4.
- Impact: the p88 chunk shows object 3048h with no meaning, and several rows are cited to the wrong page. Every value is still present somewhere in src.

### 🟡 6. p104, fig p104-f1 (CiA 402 state machine): the transitions are missing
- src.md: the block lists every state name and the numbers 0–16, but does not say which number connects which two states.
- PDF: the arrows give the direction of each transition. For example, 8: Operation enabled → Ready to switch on; 9: Operation enabled → Switch on disabled; 10: Switched on → Switch on disabled; 12: Quick stop active → Switch on disabled; 13: any state → Fault reaction active.
- Impact: the transition table on p105–106 gives only the trigger and action, so a question like "where does transition N lead" cannot be answered.

### 🟡 7. p122, red note above fig p122-f1 dropped
- src.md: absent from both the fig block and the prose, because the crop excludes it.
- PDF: "when the output of the position control is not a velocity demand value, the object control effort (see object 60FAh) can not be used".
- Impact: the condition under which 60FAh cannot be used is lost.

### 🟡 8. p123, fig p123-f1: the timer input label appears only inside a marker
- src.md: the block has only `[待確認：頁面上方標籤 Position window time (6068h) 位於 figures.json 圖框外，未列入圖塊]`.
- PDF: "Position window time (6068h)" is printed as the timer input.
- Impact: the figure no longer says which object feeds the timer. The 6068h row of the p124 table still carries the value.

## What I checked
- p87–89: §14.3 Modbus Register table and §14.4 Multi-CMD table.
- p90–92: §15.1 Multidrive command table (the row split across p90→91) and §15.2 table with its notes.
- p93: Control Mode table.
- p93–98: MultiCMD PDO mapping for 09-26 = 0 / 1 (1600h–1603h, 1A00h–1A03h).
- p98–103: CIA402 ECat and CAN PDO mapping.
- p104: fig p104-f1.
- p105–108: state-support and transition tables, controlword and statusword bit tables, command and state encoding tables.
  - p108: the statusword table's two-bit shift is printed that way on the page and is kept with a [待確認] marker; the bit list on the page gives the correct bits.
  - p100: `00000008` without a trailing h is as printed.
- p111–113: factor group tables (the 607D row split across p111→112) and the SI unit table with its bit diagrams.
- p116–125: tables for PP, the PP vs CSP comparison (split across p118→119), CSP statusword and core objects, position-control objects 6063–60FC, the homing method table (split across p124→125), and HM controlword/statusword.
- p134: 6098h / 607Ch / 6099h / 609Ah / 60E3h / 60FDh.
- p136–148: PV, CSV, PT and CST controlword/statusword and object tables, including the rows split across p137→138, p143→144 and p146→147, and the 60CAh option-code table.
  - p146→147: the R6f copy of CST statusword bit 12 is correct.
  - p146: "60B7h" in the figure vs 6087h in the table is a PDF inconsistency, already marked [待確認].
- p149: parameters 01-11, 09-32, 09-22 and 09-19 (Index, SubIndex, default).
- p150–170: TwinCAT steps and screenshots, including the SDO steps on p165 and the scaling/axis values on p167.
- p172–173: RPDO1 1600h, RPDO2 1601h, TPDO1 1A00h and the Core Object table (the p173 continuation repeats its header, so every row keeps its index).
- Fig blocks checked against crops:
  - p104-f1, p114-f1, p115-f1, p119-f1, p120-f1, p122-f1, p122-f2, p123-f1, p126-f1, p126-f2, p128-f1, p130-f1
  - p131-f1, p132-f1, p133-f1, p136-f1, p139-f1, p140-f1, p143-f1, p146-f1, p150-f1–p170-f1, p168-f2, p171-f1, p171-f2
  - Outside the findings above, there are no number bags and no text that the figure does not print.

## Waivers (in range)
- p136, p143, p146: true. Each crop starts with the section heading 17.7.4 / 17.9.5 / 17.10.4, which the block uses as its caption line.
- p152: true. Faint EK1100_OMS1_Demo - TcXaeShell / <Local> ghost text shows behind the dialog, and the block marks it 待確認.
- p160: true. The Address field prints "296 (" and the next glyph is cut at the crop edge.
- p166: true. The <0x1403> sub 2 row (2 1 254 0xFE) is half under the red box but readable, and the block keeps it with a 待確認 marker.

## Outside range (for the p1–86 checker)
- src p86 has 1A00h TPDO1 01h–08h and 1A03h 00h–04h rows that the PDF p86 does not print as placed. Worth checking together with finding 4.

## Fixes applied 2026-11-01 (claude_2)
All 6 🔴 and 10 🟡 (both halves) fixed in src after checking each on the page image; image-only additions waived page by page (11 entries). Waiver reasons for C3 p37/40/41/59/60 and C10 p42/61/81 corrected as noted. verify PASS, figcheck 0.

## Independent recheck of 🔴 fixes 2026-11-01
A separate Sonnet checker compared the current src with the page images: canopen-zh all 6 🔴 fixed, canopen-en all 3 🔴 fixed; no new errors. Details kept locally (confidential).
