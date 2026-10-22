# Conversion log: pji78 / A0-20260507-p2

PDF: PJI78-T6R7N-DE-NB-CN-FS-A0_20260507.pdf (sha256 acff8fd708966c8e3c7254420218f7c62523d79167ace9dee4f143321c41a86f)
Converter: docling 2.140.0 via pipeline.py convert (inherited from A0-20260507-p1; `raw/` is inherited unchanged except `raw/entry.json`, the pipeline-written corpus entry, updated to this version)
QC report: QC_REPORT.md

Approved: 2026-10-22 Ben (operator spot-checked 1 item against the PDF: PJI78 p1; line written by claude_2 at the operator's instruction; rag-reviewer passed 2026-10-21)

## 產生方式（2026-10-21）

複製 `A0-20260507-p1`，只做下列「修正紀錄」中的修正；其餘內容與 A0-20260507-p1 相同；另核對 `raw/entry.json` 的 `source_pdf` 與 corpus.json 一致（`tech file/PJI78-T6R7N-DE-NB-CN-FS-A0_20260507.pdf`，無須修改）（MILESTONES P1 item 41，操作員 2026-10-21 決定「開新版本全部修」）。A0-20260507-p1 的轉檔與核對紀錄見本目錄沿用的 `CONVERSION_LOG-p1.md`（標題仍寫舊版本，內容適用本版未修改的部分）。每項修正都對照 PDF 原頁（含渲染頁面）確認後才修改；PDF 本身的內容不修正。

## 修正紀錄

表格的 `|` 在「修改前」「修改後」欄寫成 `¦`。

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| p2-1 | pji78.md | 55、58–64 | 圖框大表格第 1 格 `UNLESS OTHERWISE SPECIFIED: DO NOT SCALE DRAWING DEFAULT TOLERANCE 0~30 30~120 120~315 315~1000 OVER 1000 ±0.20mm ±0.30mm ±0.50mm ±0.80mm ±1.20mm`（範圍與公差分成兩組） | `UNLESS OTHERWISE SPECIFIED: DO NOT SCALE DRAWING`（第 55 行第 1 格）；一般公差另成獨立表：`¦ DEFAULT TOLERANCE ¦ DEFAULT TOLERANCE ¦` `¦ 0~30 ¦ ±0.20mm ¦` `¦ 30~120 ¦ ±0.30mm ¦` `¦ 120~315 ¦ ±0.50mm ¦` `¦ 315~1000 ¦ ±0.80mm ¦` `¦ OVER 1000 ¦ ±1.20mm ¦` | 1 | 結構：圖框標題欄的一般公差表（PDF 第 1 頁，300 dpi 渲染確認）是 5 列「範圍 ／ 公差」配對：0~30 ±0.20mm、30~120 ±0.30mm、120~315 ±0.50mm、315~1000 ±0.80mm、OVER 1000 ±1.20mm，表上方標題 `DEFAULT TOLERANCE`（跨兩欄，依決定 26 在表頭兩欄重複），PDF 沒有欄名或單位列。原 Markdown 把範圍與公差拆成兩組，配對遺失；PJI78 的公差原本在標題欄表格的第 1 格內，無法在格內放表，故移到該表之後成為獨立表 |
| p2-2 | pji78.md | 55 | `PART NO. DWG THIRD ANGLE PROJECTION …`（第 3 格；少一個 `NO.`） | `DWG NO. THIRD ANGLE PROJECTION` | 1 | 內容遺失：PDF 第 1 頁標題欄右下有 `PART NO.` 與 `DWG NO.` 兩格（300 dpi 渲染確認，`DWG NO.` 格內容空白；文字層 `pdftotext -layout` 末尾 `DWG` … `NO.` 確實存在），docling 漏掉 `DWG` 後的 `NO.`。依 PJI57／PJI106 的順序補回，放在 `DWG` 之後 |
| p2-3 | pji78.md | 55 | `MATERIAL - FINISH - - ROHS - CUSTOMER - CUSTOMER P/N - REF DWG`（第 2 格；FINISH 後兩個 `-`，REF DWG 後沒有） | `MATERIAL - FINISH - ROHS - CUSTOMER - CUSTOMER P/N - REF DWG -` | 1 | 配對：PDF 第 1 頁六個標籤（MATERIAL、FINISH、ROHS、CUSTOMER、CUSTOMER P/N、REF DWG）各自下方都是 `-`（渲染確認）；原文字順序讓 `-` 與標籤錯位（FINISH 後多一個、REF DWG 後缺一個），總數 6 個沒變。逐標籤配回 |
| p2-4 | pji78.md | 55 | `PART NO. DWG NO. THIRD ANGLE PROJECTION … Joint Module PJI78-T6R7N-DE-NB-CN-FS-A0`（第 3 格；`PART NO.` 的值在格尾，與標籤分開） | `PART NO. PJI78-T6R7N-DE-NB-CN-FS-A0 DWG NO. THIRD ANGLE PROJECTION` | 1 | 配對：PDF 第 1 頁標題欄 `PART NO.` 格的值是 `PJI78-T6R7N-DE-NB-CN-FS-A0`（渲染確認），`DWG NO.` 格空白；把值移到 `PART NO.` 之後，`DWG NO.` 接在其後。`SHEET 1/1 SCALE - SIZE A3` 在格內本來就依序配對，不動。（協調者原未列此項；PJI78 與 PJI57／PJI106 同樣缺陷，一併修） |


## 已核對、未修改

- Power 散字：PJI78 Interface 的 `B+`／`GND`（第 158、160 行）已在 -p1 修好（-p1 第 3 項），PDF 第 4 頁渲染確認為直書「B+」「GND」；全檔無單獨的 `B`、`+`、`G`、`N`、`D` 行。
- 其餘圖框格（SHEET 1/1、SCALE -、SIZE A3（p2-4 後 PART NO. 值已配對）、修訂紀錄表 `1.2 ¦ 修正料號`）與 PDF 第 1 頁相符。
