# Conversion log: pji106 / A0-20260507-p3

PDF: PJI106-T10R9N-DE-NB-CN-FS-A0_20260507.pdf (sha256 bdd9d98fb8796c0bf5cb42c0975e7b810a4de61b6066935d64a340e86879ea0d)
Converter: docling 2.140.0 via pipeline.py convert (inherited from A0-20260507-p2; `raw/` is inherited unchanged except `raw/entry.json`, the pipeline-written corpus entry, updated to this version)
QC report: QC_REPORT.md

Approved: 2026-10-22 Ben (operator spot-checked 1 item against the PDF: PJI106 p1; line written by claude_2 at the operator's instruction; rag-reviewer passed 2026-10-21)

## 產生方式（2026-10-21）

複製 `A0-20260507-p2`，只做下列「修正紀錄」中的修正；其餘內容與 A0-20260507-p2 相同；另核對 `raw/entry.json` 的 `source_pdf` 與 corpus.json 一致（`tech file/PJI106-T10R9N-DE-NB-CN-FS-A0_20260507.pdf`，無須修改）（MILESTONES P1 item 41，操作員 2026-10-21 決定「開新版本全部修」）。A0-20260507-p2 的轉檔與核對紀錄見本目錄沿用的 `CONVERSION_LOG-p2.md`（標題仍寫舊版本，內容適用本版未修改的部分）。每項修正都對照 PDF 原頁（含渲染頁面）確認後才修改；PDF 本身的內容不修正。

## 修正紀錄

表格的 `|` 在「修改前」「修改後」欄寫成 `¦`。

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| p3-1 | pji106.md | 106–114 | `DEFAULT TOLERANCE`、`0~30`、`±0.20mm`、`30~120`、`120~315`、`315~1000`、`OVER 1000`、`±0.30mm`、`±0.50mm`、`±0.80mm`、`±1.20mm MATERIAL`（各自獨立一行，範圍與公差分成兩組）；順序也不對（`0~30 ±0.20mm 30~120 120~315 …`） | `¦ DEFAULT TOLERANCE ¦ DEFAULT TOLERANCE ¦` `¦ 0~30 ¦ ±0.20mm ¦` `¦ 30~120 ¦ ±0.30mm ¦` `¦ 120~315 ¦ ±0.50mm ¦` `¦ 315~1000 ¦ ±0.80mm ¦` `¦ OVER 1000 ¦ ±1.20mm ¦`，其後獨立一行 `MATERIAL`（原與 `±1.20mm` 黏在同一行） | 1 | 結構：圖框標題欄的一般公差表（PDF 第 1 頁，300 dpi 渲染確認）是 5 列「範圍 ／ 公差」配對：0~30 ±0.20mm、30~120 ±0.30mm、120~315 ±0.50mm、315~1000 ±0.80mm、OVER 1000 ±1.20mm，表上方標題 `DEFAULT TOLERANCE`（跨兩欄，依決定 26 在表頭兩欄重複），PDF 沒有欄名或單位列。原 Markdown 把範圍與公差拆成兩組，配對遺失；順序在 -p2 為 0~30、±0.20mm、30~120、120~315、315~1000、OVER 1000、±0.30mm…，範圍與公差交錯，現依 PDF 重排。`MATERIAL` 是下一格的標籤，一併拆開 |
| p3-2 | pji106.md | 80–84 | `SHEET`、`SCALE`、`SIZE` 與其值 `1/1`、`-`、`A3` 分成兩組（標籤與值各自成行，相隔數行） | `SHEET 1/1` `SCALE -` `SIZE A3` | 1 | 配對：PDF 第 1 頁標題欄（渲染確認）SHEET 格的值是 `1/1`、SCALE 格是 `-`、SIZE 格是 `A3`；依位置把值接在各自標籤之後 |
| p3-3 | pji106.md | 98、138 | `PJI106-T10R9N-DE-NB-CN-FS-A0`（獨立一行，與其標籤 `PART` `NO.` 相隔約 40 行）；`DWG`、`NO.` 各自成行 | `PART NO. PJI106-T10R9N-DE-NB-CN-FS-A0`（第 98 行）、`DWG NO.`（第 138 行；PDF 該格空白） | 1 | 配對：PDF 第 1 頁標題欄 `PART NO.` 格的值是 `PJI106-T10R9N-DE-NB-CN-FS-A0`（渲染確認）；標籤併入該行，原先獨立的 `PART` `NO.` 兩行刪除；`DWG` `NO.` 併成一行 |

## 已核對、未修改

- 圖框 `DWG NO.` 格：PDF 該格空白，Markdown 只有標籤 `DWG NO.`（第 138 行，見 p3-3）。Power 的 `B+`／`GND` 已在 -p2 第 1 項修好，本版不動。修訂紀錄表（第 65–68 行）是完整 Markdown 表格（含空格），與 PDF 相符。
- 圖框其餘格（MATERIAL／FINISH／ROHS／CUSTOMER／CUSTOMER P/N／REF DWG 各自的 `-`）與 PDF 第 1 頁相符。
