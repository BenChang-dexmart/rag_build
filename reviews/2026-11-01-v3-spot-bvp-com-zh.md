<!-- corpus_v3 spot check (Opus), 46 pages sampled, 2026-11-01; original report copied verbatim -->
# Spot check bvp-com-zh
Result: 🔴 5 · 🟡 3

Pages checked against the rendered PDF (110 dpi), cell by cell: 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 28, 30, 31, 32, 33, 34, 35, 37, 38, 39, 40, 41, 43, 44, 45 (38 pages).
I also read src.md for pages 1–3, 27, 29, 36, 42 and 46 against the PDF text layer.
Figure blocks: p4-f1, p4-f2, p30-f1…f4, p38-f1 (labels complete; no findings).

## Findings

### 1. 🔴 p14 (+p15): Dynamic-data continuation rows sit under the wrong register addresses and IDs
- src.md p14: `| 000Ch | 13 | 2 | 指令位置 Pos |`, `| 000Dh | 14 | 0 | 平均電流 |`, `| 000Dh | 14 | 1 | A1X 輸入電壓 |`, `| 000Eh | 15 | 0 | 轉矩限制 |`, `| 000Fh | 16 | 2/3 | 當前位置 Index |`, `| 0012h | 19 | 0 | 直接 IO 輸入(Xn)點狀態 H |`, `| 0012h | 19 | 3 | 直接 IO 輸出(Yn)點狀態 Bit |`, `| 0015h | 22 | 1 | A2X 輸入電壓 |`. It also lists 0018h–001Fh as all 保留, which contradicts p15.
- PDF p14: `000Bh 12`: 1 = 保留 (this row is dropped in src), 2 = 指令位置 Pos. `000Ch 13`: 0 平均電流, 1 A1X 輸入電壓, 2 當前指令位置 Index, 3 指令位置 Index. `000Dh 14`: 0 轉矩限制, 1 保留, 2 當前指令位置 Pos, 3 指令位置 Pos. `000Eh 15` 2/3 當前位置 Index. `000Fh 16` 2/3 當前位置 Pos. `0010h–0017h (17–24)` 保留. `0018h 25`: 0 IO 輸入 H, 1 IO 輸出 H, 2 保留, 3 IO 輸出 Bit. A2X 輸入電壓 is at `001Ch 29` (p15), not 0015h.
- Impact: almost every monitor value on this page answers with the wrong register address (off by one, or 0012h/0015h instead of 0018h/001Ch).

### 2. 🔴 p9 (also p11): 06h write example: descriptions attached to the wrong rows; register-address description lost
- src.md p9 (query): header `| 網域名稱 | 網域名稱 | 資料 | 說明 |`. The rows `寄存器位址(上位) | 3Fh |` and `(下位) | 00h |` have no description. The row `寄存器數 (下位) | 2Ch | 執行寫入的寄存器位址` carries the address description. `| 資料 | 寫入的資料值 |` is a separate row that puts the text in the 資料 (value) column. The response table has the same shift. The p11 10h response repeats the pattern (`| 資料 | 與詢問值相同 |` row).
- PDF p9: 3Fh/00h → 「執行寫入的寄存器位址」(merged). 01h/2Ch → 「寫入的資料值」(merged). All rows sit under the 資料 group label.
- Impact: the example says 2Ch is the register address and drops the fact that 3F00h is the target address. A wrong answer for anyone building an 06h frame.

### 3. 🔴 p6: exception-code table: merged 通訊錯誤代碼 not copied (R6a)
- src.md: `| 02h |  | 不正確資料位址 | ... |`
- PDF: the cell 88h is merged across 01h and 02h.
- Impact: "which communication error code does EC 02h log?" has no answer (it should be 88h).

### 4. 🔴 p16: Monitor-data 4604h 當前轉速 range lost (R6a)
- src.md: `| 4604h | 5 | 當前轉速 | 馬達轉速。 |  |`
- PDF: the range 「反轉 ~ 正轉 = -32767 ~ +32768 r/min / 0 = 停止」 is merged across 4603h and 4604h.
- Impact: the signed range and sign convention for the actual-speed register are missing. 4604h is the main speed-feedback register.

### 5. 🔴 p18: alarm and comm-error history: merged content and range not copied; the code list is in the wrong column and row
- src.md: `| 4802h | 03 | 通訊錯誤履歷 3 | 132(84h): 通訊封包格式錯誤或 LRC 錯誤。<br>133(85h)…141(8Dh)… |  |`. The 範圍 cell is empty for 4800h–4809h. Rows 4803h–4809h have empty 內容. In 3.3.4, the 內容 of 3302h–3309h is empty and the 範圍 of 3301h–3309h is empty.
- PDF: the code list 132/133/136/140/141 is the 範圍 column merged over 4800h–4809h. 「顯示通訊異常履歷近期 2~10 筆」 is merged over 4801h–4809h. In 3.3.4, 「顯示報警履歷近期 2~10 筆」 is merged over 3301h–3309h and 「請參閱"A1 -保護功能"」 over 3300h–3309h.
- Impact: the meaning of a value read from 4800h (latest error) or 3301h–3309h is not attached to those registers, and the code list looks like it belongs to 4802h only.

### 6. 🟡 p13, p16, p40: the leading “+” is dropped from sign legends
- src.md: `輸出%<br>: 輸出轉矩方向與馬達轉向相同<br>-: …` (000Bh on p13, 4608h on p16). In JG on p40: `Signed int (16bits)<br> : CW 運轉<br>- : CCW 運轉`.
- PDF: `+: 輸出轉矩方向與馬達轉向相同` and `+ : CW 運轉`.
- Impact: the positive-sign meaning can only be inferred from the "-" line, so it is easy to misread.

### 7. 🟡 p22: 02-14 位置命令格式: option numbers separated from their meanings
- src.md: `0:<br>1:<br>Index(turns) + pulse<br>若 10,000 steps/r: …<br>Step(上位) + Step(下位)<br>若 10,000 PPR: …`
- PDF: `0: Index(turns) + pulse (若 10,000 steps/r: -32,768 ~ +32,767 index, 0 ~ 10,000 steps)` / `1: Step(上位) + Step(下位) (若 10,000 PPR: -327,680,000 ~ +327,670,000 steps)`
- Impact: which setting (0 or 1) selects which position format has to be inferred from order alone.

### 8. 🟡 p21–p24 (and p8): table delimiter rows do not match their headers, so the tables do not parse as Markdown tables
- src.md lines 535, 562, 588, 610: a 9-cell header (`… | 描述 | 範圍 | 預設 | 生效 | 模式 |`, with a 範圍 column the PDF does not print) over a 10-cell `|---|` row. The p8 詢問/應答 tables have a 3-cell header over a 2-cell `|---|---|`.
- PDF: 8-column parameter tables (no 範圍 column); 3-column field tables.
- Impact: a table-aware chunker or renderer treats parameters 01-14 (cont.), 02-13…02-32, 03-13…03-32 and the 03h example as plain text. The values are still in order, but row and column association is weaker.

Not reported (as printed or no value impact): 03-25…03-32 duplicate registers 0310h–0317h, `033`, `-300 r/mi`, the `to 10.0 sec` range (p38), and the typos listed in notes.md. Also p33: the blank Modbus group cell is filled with 「功能碼」 (minor label issue).
