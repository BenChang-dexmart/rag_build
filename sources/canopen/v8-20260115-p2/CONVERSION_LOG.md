# Conversion log: canopen / v8-20260115-p2

PDF: DEXMART CANopen 說明-v8-20260115.pdf (sha256 754a173ff491b8ca9ec3c1c66f73fb20258f8b8fcf2050fdbb2ab34cc6d2e514)
Converter: docling 2.140.0 via pipeline.py convert (inherited from v8-20260115-p1; `raw/` is a copy of the -p1 docling output, except `raw/entry.json`, the pipeline-written corpus entry, updated to this version)
QC report: QC_REPORT.md

Approved: 2026-10-21 Ben (operator spot-checked 6 items against the PDF: CANopen p11, p14, p18, p55, p40 and PJI106 p5; line written by claude_2 at the operator's instruction; rag-reviewer round 2 passed 2026-10-21)

## 產生方式（2026-10-21）

複製 `v8-20260115-p1`（操作員 2026-10-20 核准），只做下列兩類修正；其餘內容與 -p1 相同。-p1 的產生方式與分章紀錄見 `../v8-20260115-p1/CONVERSION_LOG.md` 及本目錄沿用的 `CONVERSION_LOG-ch01-09.md`、`-ch10-16.md`、`-ch17.md`（標題仍寫 -p1，內容適用本版未修改的部分）。操作員 2026-10-21 決定修正這兩項轉檔錯誤。

## 修正紀錄

### 1. ID／RTR／DLC frame 表合併儲存格（決定 26）

PDF 中 frame 表的 ID、RTR、DLC 是跨 2–3 列的合併儲存格；位元欄位表第 3 列的 `m`、`d`、`Reserved`、`Reversed`、`Seg-data` 也是從第 2 列往下合併。Markdown 續列原本留空（第 10 章後段表格 ID 已重複、RTR／DLC 留空）。依決定 26 在每個跨列重複相同內容；只填空白格，不改任何已有值。已渲染 PDF 第 11、14、15、18、55 頁確認表格形狀；其餘頁同形狀。以程式處理（同一 session scratchpad `fillmerge.py`），表格與 PDF 頁的對應以 `pdftotext -layout` 各頁「RTR／DLC」表頭數量依序比對。

| 檔案 | 修改行 | 表格（第一列 ID） | PDF 頁 |
|---|---|---|---|
| 04-4-sdo-service-data-object.md | 32, 33 | `600h + Node-ID` | 11 |
| 04-4-sdo-service-data-object.md | 40, 41 | `580h + Node-ID` | 11 |
| 04-4-sdo-service-data-object.md | 84 | `601h` | 12 |
| 04-4-sdo-service-data-object.md | 91 | `581h` | 12 |
| 04-4-sdo-service-data-object.md | 104, 105 | `600h + Node-ID` | 12 |
| 04-4-sdo-service-data-object.md | 115, 116 | `580h + Node-ID` | 13 |
| 04-4-sdo-service-data-object.md | 163 | `601h` | 13 |
| 04-4-sdo-service-data-object.md | 173 | `581h` | 14 |
| 04-4-sdo-service-data-object.md | 190, 191 | `600h + Node-ID` | 14 |
| 04-4-sdo-service-data-object.md | 198, 199 | `580h + Node-ID` | 14 |
| 04-4-sdo-service-data-object.md | 230 | `601h` | 14 |
| 04-4-sdo-service-data-object.md | 239 | `581h` | 15 |
| 04-4-sdo-service-data-object.md | 252 | `601h` | 15 |
| 04-4-sdo-service-data-object.md | 259 | `581h` | 15 |
| 04-4-sdo-service-data-object.md | 268 | `601h` | 15 |
| 04-4-sdo-service-data-object.md | 275 | `581h` | 15 |
| 04-4-sdo-service-data-object.md | 284 | `601h` | 15 |
| 04-4-sdo-service-data-object.md | 291 | `581h` | 15 |
| 04-4-sdo-service-data-object.md | 320, 321 | `600h + Node-ID` | 18 |
| 04-4-sdo-service-data-object.md | 328, 329 | `580h + Node-ID` | 18 |
| 04-4-sdo-service-data-object.md | 386 | `601h` | 20 |
| 04-4-sdo-service-data-object.md | 393 | `581h` | 20 |
| 10-10-dev-canbus.md | 20, 21 | `601h (600h+ID)` | 52 |
| 10-10-dev-canbus.md | 28, 29 | `581h (580h+ID)` | 52 |
| 10-10-dev-canbus.md | 42, 43 | `601h (600h+ID)` | 52 |
| 10-10-dev-canbus.md | 53, 54 | `581h (580h+ID)` | 53 |
| 10-10-dev-canbus.md | 68, 69 | `201h (200h+ID)` | 53 |
| 10-10-dev-canbus.md | 78 | `181h (180h+ID)` | 53 |
| 10-10-dev-canbus.md | 92, 93 | `201h (200h+ID)` | 53 |
| 10-10-dev-canbus.md | 104 | `181h (180h+ID)` | 54 |
| 10-10-dev-canbus.md | 118, 119 | `301h (300h+ID)` | 54 |
| 10-10-dev-canbus.md | 128 | `281h (280h+ID)` | 54 |
| 10-10-dev-canbus.md | 142, 143 | `301h (300h+ID)` | 54 |
| 10-10-dev-canbus.md | 154 | `281h (280h+ID)` | 55 |
| 10-10-dev-canbus.md | 169, 170 | `201h (200h+ID)` | 55 |
| 10-10-dev-canbus.md | 179 | `181h (180h+ID)` | 55 |
| 10-10-dev-canbus.md | 194, 195 | `301h (300h+ID)` | 55–56 |
| 10-10-dev-canbus.md | 204 | `281h (280h+ID)` | 56 |

第 10 章 `301h (300h+ID)`（10.8，行 193–195）在 PDF 跨第 55–56 頁，第 55 頁底部的 ID 格為空、值在合併儲存格延續處；Markdown 沿用 -p1 已有的 ID 值。

### 2. `Sub- Index` → `Sub-Index`（88 處）

PDF 窄欄把 `Sub-Index` 換行，docling 輸出成 `Sub- Index`。PDF 文字層（`pdftotext`）全文 463 處都是 `Sub-Index`，沒有 `Sub- Index`。只改內容檔：09（16）、12（5）、13（58）、14（7）、16（2）。紀錄檔與 `raw/` 不改。

## QC 重跑（2026-10-21）

`qc.py` 對本版重跑：檢查 1–3 為 0（同 -p1）。檢查 6 由 61 列變為 93 列：
- 新增 34 列全部是含 `Sub-Index` 的列（13 章 30 列、12 章 1 列等）。誤報：PDF 版面在窄欄把 `Sub-` 與 `Index` 排成兩行，QC 的列比對把 `Sub-Index` 當成一個詞，找不到同一行就判為「列內容散在不同行」。修正前的 `Sub- Index` 會拆成兩個詞，所以沒有被標。內容正確（PDF 文字為 Sub-Index）。
- 消失 2 列（09:38、14:32 `04h`）：原本就是同一個換行造成的誤報。
- 其餘 59 列與 -p1 相同，處理見分章紀錄。

## PDF 原文疑點（未修改）

同 -p1，見分章紀錄與 `docs/pdf-issues-for-engineering.md`。
