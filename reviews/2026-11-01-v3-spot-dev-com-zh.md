<!-- corpus_v3 spot check (Opus), 40 pages, 2026-11-01; original report copied verbatim -->
# Spot check dev-com-zh

Result: 🔴 1 · 🟡 3

Pages checked (rendered at 110 dpi and compared cell by cell against src.md): 3, 5, 6, 7, 8, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45 (40 pages).
Figure blocks: p3-f1, p3-f2, p30-f1..f4, p38-f1. Labels all present.
All Dynamic-data register rows (p11–15, 0000h–001Fh with ID 01–32) and Monitor-data rows (p16–18, 4600h–461Fh, 4A00h–4A1Fh) were checked against their register numbers and match the PDF. The odd printed values (4061h, 4A61h, 411h, 4612h–4615h in the M2 block, 4A616h, 0012h "M1 當前轉速", 3D1Ch, 033) are as printed and listed in notes.md.

## Findings

### 1. 🔴 p16, p17: merged range cell not copied to 當前轉速 rows (R6a)
- src.md: `| 4604h | 5 | M1 當前轉速 | 軸 1 馬達轉速。 |  |` and `| 4A04h | 5 | M2 當前轉速 | 軸 2 馬達轉速。 |  |` (範圍 empty)
- PDF: the 範圍 cell `反轉 ~ 正轉 = -32767 ~ +32768 r/min / 0 = 停止` is one merged cell spanning 4603h+4604h (and 4A03h+4A04h).
- Impact: the monitor current-speed register loses its signed range and sign convention (negative = reverse). A support answer could say it is unsigned 0–65535, like 0002h.

### 2. 🟡 p25→p26: 06-01 option list split across the page break (R6f/R6a)
- src.md p25: `| 06-01 | 輸入 X0 功能 | 0600h | 4200h | 直接輸入 X0~X1 接點的功能設置。 | 101 | ...` (first sentence only). The option list (0: NC … 21: EXT-ERROR, +100/+200 rule) is attached only to 06-02…06-08 on p26.
- PDF: the 描述 cell is one merged cell from 06-01 (p25) through 06-08 (p26).
- Impact: a chunk for 06-01 (X0, default 101) has no value meanings, so "101 = 軸 1 START/STOP" cannot be answered from the 06-01 row.

### 3. 🟡 p19: 報警履歷 範圍 merged cell not copied
- src.md: `請參閱”A1 -保護功能”` only on 3300h/3310h; rows 3301h–3309h / 3311h–3319h have an empty 範圍.
- PDF: the 範圍 cell spans all 10 rows. The 內容 cell for rows 2–10 was copied correctly.
- Impact: for history 2–10 the pointer to the alarm-code table is missing. Weak context only.

### 4. 🟡 p35–37, p43–44: query/response table captions detached from their tables
- src.md: `詢問 / 資料 / 驅動器 1(軸 1)應答 / 資料 / 驅動器 2(軸 2)應答 … / 資料` is stacked as plain lines above three unlabeled tables.
- PDF: each caption sits directly above its own table (query left; drive 1 and drive 2 responses on the right).
- Impact: which table is the query and which is the drive 1 or drive 2 response can only be worked out from the ID byte (00h/01h/02h). This also affects the CRC bytes (e.g. 6Ch vs 5Fh). Values are present, but the context is weakened.

No raster-digit misreads, dropped figure labels, or content on the wrong page were found.
