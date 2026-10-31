<!-- corpus_v3 pilot spot check, 2026-11-01; original report copied verbatim -->
# Spot-check: lc1-com (LC1-通訊手冊_UM-01-S0702), pages 2–15

I rendered pages 2–15 at 110 dpi and compared each one with `jobs/lc1-com/src.md`. Every table cell, frame byte and CRC on pages 3–8 and 12–15 matches the PDF.

## Checker doubts (C10, p5 and p12)
- **p5**: the query and response tables are correct. `網域名稱` is a merged header and was copied into both cells, as R6a requires. Every byte matches the PDF (03h/00h/00h/02h, CRC C4h/4Fh, 0Bh/B8h ×2, CRC 7Fh/70h), and the address/value columns in the first table are correct. The C10 warning is a false positive.
- **p12**: the Monitor Data continuation (4607h–461Fh) and the alarm-history table (3300h–3309h) are correct row by row. The p12 table has no printed header, so the repeated header came from R6f. The C10 warning is a false positive.

## Findings

1. 🔴 **p11, Monitor Data 4604h (No.5 當前轉速)**
   - src.md: the 範圍 cell is empty: `| 4604h | 5 | 當前轉速 | 馬達轉速。 | |`
   - PDF: one merged 範圍 cell covers both 4603h and 4604h: `反轉 ~ 正轉 = -32767 ~ +32768 r/min / 0 = 停止`.
   - Impact: the range and sign convention for the current-speed register are lost. A support answer about "the sign or range of 4604h" would find nothing. The 0002h Dynamic-data row says `0 ~ 65535` (unsigned), which could mislead it. R6a (copy a merged value into every cell it spans) was applied to the headers but not to this data cell.

2. 🟡 **p9→p10, Dynamic data 0008h / ID 09 / 09-17=1 (row split across the page break)**
   - src.md: the row is split into two rows.
     - The p9 row is named `直接 IO 輸出(Yn)`, has range `0=OFF/1=ON` and has a cut-off description ("每個位數表示 1").
     - The p10 row is named only `點狀態 L`, has an empty range and holds the actual digit map (`個位=Y0, 十位=Y1, 百位=YH0, 千位=YH1, 萬位=YH2`).
   - PDF: this is one logical row. The name is "直接 IO 輸出(Yn) 點狀態 L", and the digit map belongs to it.
   - Impact: if the p10 row lands in its own chunk, the Y-output digit map sits under a bare name `點狀態 L`. That name matches the *input* row (09-17=0, `直接 IO 輸入(Xn) 點狀態 L`), so a lookup of the X-input digit map could return the Y map. The fix is to merge the continuation, or to repeat the full name and range in the p10 row.
   - The same pattern appears at p14→p15 for 03-13. There the ID is repeated, so the risk is lower; the continuation row has empty 名稱, 寄存器 and 預設 cells.

3. 🟡 **p2, figure p2-f1**
   - src.md: one block labelled `[圖] Unicast 模式` lists both sequences: "主站 詢問 從站 應答" and then "主站 詢問 從站 無 應答".
   - PDF: these are two separate diagrams, one for Unicast (with a response) and one for Broadcast (no response).
   - Impact: under the Unicast label it reads as if Unicast sometimes gets no reply. The body text right above it states the rule correctly, so the risk is low.

## No issues found
- p3: FC table and CRC steps.
- p4: exception-code table, including the merged 88h cell copied to 01h/02h, and the 06h exception example.
- p6–8: 06h and 10h frames, including CRC 6Ch/0Ah across the page break and the response CDh/EDh.
- p8: NET-IO bit map.
- p10: rows 0009h–000Fh.
- p11: motor-state table.
- p13: communication-error history, with the merged range copied to all 10 rows.
- p14–15: run-data, torque-limit, advanced and motor-parameter tables. All addresses, defaults and effectiveness codes match.
- No content was dropped or placed under the wrong heading on p2–15.
- The PDF typos listed in notes.md (033, 4061h, X2, 餐數, the duplicated 加速 description, the overlapping 0404h range) are reproduced faithfully.

## Pattern
R6a (copy a merged cell's value into every row it spans) was applied to headers and to most merged data cells, but it was missed for the 4603h/4604h range cell. Rows split across a page break are kept as separate rows that only partly repeat their identifying cells.
