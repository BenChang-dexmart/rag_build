# Conversion log: pji57 / A0-20260507-p2

PDF: PJI57-T5R10N-DE-NB-EC-A0_20260507.pdf (sha256 8194166c3de62a409fdf8d5e944381df38c9cd524a0101497f33c2f3fab2352a)
Converter: docling 2.140.0 via pipeline.py convert (inherited from A0-20260507-p1; `raw/` is inherited unchanged except `raw/entry.json`, the pipeline-written corpus entry, updated to this version)
QC report: QC_REPORT.md

Approved: 2026-10-22 Ben (operator spot-checked 2 items against the PDF: PJI57 p1, p4; line written by claude_2 at the operator's instruction; rag-reviewer passed 2026-10-21)

## 產生方式（2026-10-21）

複製 `A0-20260507-p1`，只做下列「修正紀錄」中的修正；其餘內容與 A0-20260507-p1 相同；另 `raw/entry.json` 的 `source_pdf` 改為 corpus.json 的 `tech file/PJI57-T5R10N-DE-NB-EC-A0_20260507.pdf`（P1 決定 17 的檔案改名；-p1 的 `raw/entry.json` 等已簽核紀錄保留舊檔名 `… (1).pdf`）（MILESTONES P1 item 41，操作員 2026-10-21 決定「開新版本全部修」）。A0-20260507-p1 的轉檔與核對紀錄見本目錄沿用的 `CONVERSION_LOG-p1.md`（標題仍寫舊版本，內容適用本版未修改的部分）。每項修正都對照 PDF 原頁（含渲染頁面）確認後才修改；PDF 本身的內容不修正。

## 修正紀錄

表格的 `|` 在「修改前」「修改後」欄寫成 `¦`。

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| p2-1 | pji57.md | 47–55 | `DEFAULT TOLERANCE`、`0~30`、`±0.20mm`、`30~120`、`120~315`、`315~1000`、`OVER 1000`、`±0.30mm`、`±0.50mm`、`±0.80mm`、`±1.20mm MATERIAL`（各自獨立一行，範圍與公差分成兩組） | `¦ DEFAULT TOLERANCE ¦ DEFAULT TOLERANCE ¦` `¦ 0~30 ¦ ±0.20mm ¦` `¦ 30~120 ¦ ±0.30mm ¦` `¦ 120~315 ¦ ±0.50mm ¦` `¦ 315~1000 ¦ ±0.80mm ¦` `¦ OVER 1000 ¦ ±1.20mm ¦`，其後獨立一行 `MATERIAL`（原與 `±1.20mm` 黏在同一行） | 1 | 結構：圖框標題欄的一般公差表（PDF 第 1 頁，300 dpi 渲染確認）是 5 列「範圍 ／ 公差」配對：0~30 ±0.20mm、30~120 ±0.30mm、120~315 ±0.50mm、315~1000 ±0.80mm、OVER 1000 ±1.20mm，表上方標題 `DEFAULT TOLERANCE`（跨兩欄，依決定 26 在表頭兩欄重複），PDF 沒有欄名或單位列。原 Markdown 把範圍與公差拆成兩組，配對遺失；`MATERIAL` 是下一格（PDF 另一欄）的標籤，一併拆開 |
| p2-2 | pji57.md | 202–206 | `B`、`+`、`G`、`N`、`D`（`## Power` 圖之間，各自獨立一行） | `B+`（第 202 行）、`GND`（第 206 行），兩個 `<!-- image -->` 位置不動 | 4 | 字元：PDF 第 4 頁 Power 圖（XT30 接頭，250 dpi 渲染確認）下方是兩個直書標籤「B+」「GND」；文字層 `pdftotext -layout` 為 `B G / + N / D`，docling 拆成單字。比照 PJI106 -p2 第 1 項與 PJI78 Interface 的寫法 |
| p2-3 | pji57.md | 110–115 | 修訂紀錄表被拆成散行：`1.0`、`2026/05/06`、`YINGJE`，後接 `REV`、`ECO NO.`、`DATE`、`DWN`、`CHK`、`APPD`、`REVISION HISTORY`，再接 `PART`、`NO.`、`DWG`、`NO.`（`ECO NO.`、`CHK`、`APPD` 下的空資料格沒有佔位，依位置讀會把日期配到 `ECO NO.` 下） | `¦ 1.0 ¦ ¦ 2026/05/06 ¦ YINGJE ¦ ¦ ¦` `¦ REV ¦ ECO NO. ¦ DATE ¦ DWN ¦ CHK ¦ APPD ¦` `¦ REVISION HISTORY ¦ REVISION HISTORY ¦ REVISION HISTORY ¦ REVISION HISTORY ¦ REVISION HISTORY ¦ REVISION HISTORY ¦`，其後 `DWG NO.`（`DWG` 與 `NO.` 併成一行） | 1 | 結構：PDF 第 1 頁修訂紀錄表（渲染確認）是 3 列 6 欄：第 1 列 `1.0`、空、`2026/05/06`、`YINGJE`、空、空；第 2 列欄名；第 3 列 `REVISION HISTORY` 跨 6 欄（依決定 26 每欄重複）。比照 PJI106／PJI78 的寫法，空格留空、位置保持。`DWG`、`NO.` 是標題欄 `DWG NO.` 格（PDF 該格空白）的標籤，併成一行 |
| p2-4 | pji57.md | 87–91 | `SHEET`、`SCALE`、`SIZE` 與其值 `1/1`、`-`、`A3` 分成兩組（標籤與值各自成行，相隔數行） | `SHEET 1/1` `SCALE -` `SIZE A3` | 1 | 配對：PDF 第 1 頁標題欄（渲染確認）SHEET 格的值是 `1/1`、SCALE 格是 `-`、SIZE 格是 `A3`；依位置把值接在各自標籤之後 |
| p2-5 | pji57.md | 105 | `PJI57-T5R10N-DE-NB-EC-A0`（獨立一行，與其標籤 `PART` `NO.` 相隔 30 行） | `PART NO. PJI57-T5R10N-DE-NB-EC-A0` | 1 | 配對：PDF 第 1 頁標題欄 `PART NO.` 格的值是 `PJI57-T5R10N-DE-NB-EC-A0`（渲染確認）；標籤 `PART`、`NO.` 併入此行，原先獨立的 `PART` `NO.` 兩行刪除 |

## 已核對、未修改

- 圖框 `DWG NO.` 格：PDF 該格空白，Markdown 只有標籤 `DWG NO.`（第 115 行，見 p2-3）。
- 圖框其餘格（MATERIAL／FINISH／ROHS／CUSTOMER／CUSTOMER P/N／REF DWG 各自的 `-`）與 PDF 第 1 頁相符。
