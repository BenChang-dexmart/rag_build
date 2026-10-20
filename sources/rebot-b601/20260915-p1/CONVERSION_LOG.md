# Conversion log: rebot-b601 / 20260915-p1

PDF: reBot_B601-DM_規格與架構分析.pdf (sha256 019e35e0489d199c79920f00949da633cb13610e3bacd5b276dfdbb21daf9cbd)
Converter: docling 2.140.0 via pipeline.py convert
QC report: QC_REPORT.md

Approved: 2026-10-20 Ben (operator spot-checked 12 items against the PDF; line written by claude_2 at the operator's instruction; agent review against PDF + main-session check done 2026-10-20)

## 說明

- 日期：2026-10-20。
- 方法：第三方文件，沒有 conv2，不做合併。直接以 docling 2.140.0 新輸出（`raw/`）為底，對照前一版 `sources/rebot-b601/20260915/reBot_B601-DM_規格與架構分析.md`（舊 docling 輸出，從未審核）的差異與 QC 報告，逐項對 PDF 修正轉換錯誤。
- 涵蓋檔案：`rebot-b601.md`（PDF 第 1–3 頁，整份）。
- 證據：第 1、3 頁用 `pdftotext -layout` 文字層（破折號字元以 `od -c` 確認碼位）；第 2 頁是點陣圖、沒有文字層，以 130 dpi 全頁與 260 dpi 局部圖片逐列核對。
- 表格內的 `|` 寫成 `¦`。

### 與前一版（20260915）的差異

- 新版把標題 `## reBot Arm B601-DM` / `## 硬體規格與通訊架構分析` 放回檔首（舊版錯放在第 2 節表格之後），符合 PDF 第 1 頁順序。
- 新版去掉舊版在全形標點前後多加的空格（如 `（ 6 軸 + 夾爪）`、`（ Python ， 500Hz ）`、`J2:- 220°`），與 PDF 文字層一致。
- 新版把 `3D 印件、規格、CAD 檔:` 併回連結文字（舊版連結文字只剩 `: https://…`）。
- 新版的 `黃品岳20260911`、`(詳見git repo)`、`3D印件、規格、CAD檔` 卻少了 PDF 有的空格（見下表第 1、7、8 項）。
- 第 2 頁兩張馬達規格表新舊版相同，舊版的 OCR 錯誤（下表第 9–13 項）一併修正。

## 修正紀錄

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| 1 | rebot-b601.md | 1 | `黃品岳20260911` | `黃品岳 20260911` | 1 | 文字層有空格；docling 刪掉 |
| 2 | rebot-b601.md | 23 | `¦ joint1-3（底座/肩/肘，承 重最大） ¦` | `¦ joint1–3（底座/肩/肘，承重最大） ¦` | 1 | 字元錯：PDF 為 en dash `–`（U+2013）；`承 重` 是儲存格換行插入的空格 |
| 3 | rebot-b601.md | 24 | `¦ joint4-6+gripper ¦` | `¦ joint4–6+gripper ¦` | 1 | 字元錯：PDF 為 en dash `–`（U+2013） |
| 4 | rebot-b601.md | 84 | `500Hz）-- 算出` | `500Hz）—— 算出` | 3 | 字元錯：PDF 為兩個 em dash `——`（U+2014） |
| 5 | rebot-b601.md | 85 | `未開源）-- 量化編碼成` | `未開源）—— 量化編碼成` | 3 | 同上 |
| 6 | rebot-b601.md | 94、95 | `整體運動規劃(IK、軌跡規 劃、重力補償)`；`控制迴圈固定頻率持續送 出各關節的控制命令` | `軌跡規劃`；`持續送出` | 3 | 儲存格換行插入的空格 |
| 7 | rebot-b601.md | 96 | `pip 套件 motorbridge(詳見git repo)` | `pip 套件 motorbridge(詳見 git repo)` | 3 | 文字層有空格 |
| 8 | rebot-b601.md | 105 | `[3D印件、規格、CAD檔: https://…]` | `[3D 印件、規格、CAD 檔: https://…]` | 3 | 文字層有空格 |
| 9 | rebot-b601.md | 111 | 連結文字 `https://www.foxtechrobotics.com/damiao-dm-j4340p-2ec-mit-driven-brushless-servo-`（PDF 換行處截斷） | 連結文字改為完整網址（與連結目標相同：`…brushless-servo-joint-motor-with-dual-encoders-amp-gear-reduction-for-robotic-arms.html`） | 3 | 歸屬錯：網址後半段被併到下一個連結的文字 |
| 10 | rebot-b601.md | 113 | 連結文字 `joint-motor-with-dual-encoders-amp-gear-reduction-for-robotic-arms.html https://store.foxtech.com/…-joint-motorwith-dual-…?srsltid=AfmBOoqInTCbg…` | 連結文字改為連結目標網址 `https://store.foxtech.com/dm-j4310-2ec-v1-1-mit-driven-brushless-servo-joint-motor-with-dual-encoders-gear-reduction-for-robotic-arms/?srsltid=AfmBOoqIn-TCbgRNsmQOJgRnNYIZh76qJIC7eh51-tneV6CgzGGCnOBu` | 3 | 歸屬錯（前一網址的尾段混入）＋ PDF 換行處的 `-` 被刪（`motorwith`、`AfmBOoqInTCbg`）；以 PDF 連結註記的目標網址為準 |
| 11 | rebot-b601.md | 56 | `¦ 24V/24-48V ¦` | `¦ 24V / 24-48V ¦` | 2 | 圖片上斜線前後有空格（同頁 J4340P 表同寫法） |
| 12 | rebot-b601.md | 63 | `200 rpm (24V) /400 rpm (48V)` | `200 rpm (24V) / 400 rpm (48V)` | 2 | 圖片上斜線後有空格 |
| 13 | rebot-b601.md | 71 | `¦ Encoder Resolution ¦ TECH.COM 14-bit ¦` | `¦ Encoder Resolution ¦ 14-bit ¦` | 2 | OCR 雜訊：`TECH.COM` 是圖上 `FOXTECH.COM` 浮水印 |
| 14 | rebot-b601.md | 78 | `Exits "Enable Mode* when`（3 處） | `Exits "Enable Mode" when` | 2 | OCR 錯：圖上是右引號 |
| 15 | rebot-b601.md | 78 | `no CAN command is receivedwithin the preset period` | `no CAN command is received within the preset period` | 2 | OCR 錯：圖上 `received` 在行尾、`within` 在下一行 |

## 沿用自 conv2 的修正

不適用：本文件沒有 conv2 修正版。

## QC 剩餘項目

QC：`python3 qc.py "tech file/reBot_B601-DM_規格與架構分析.pdf" sources/rebot-b601/20260915-p1/rebot-b601.md`

| 檢查 | 項目 | 判定 |
|---|---|---|
| 1 | 數值 21 個（`0.85` `0.88` `100` `120` `14` `2.5` `200` `24` `3.0` `3.7` `345` `36` `360` `37` `400` `46` `48` `52` `56.5` `57` `7.2`） | 誤報。全部出自第 2 頁兩張馬達規格表；第 2 頁是點陣圖，文字層 0 字。已以 260 dpi 圖片逐列核對，數值與圖一致 |
| 3 | 無 | — |
| 6 | 第 42、72 行 `Number of Encoders ¦ 2` 列內容散在不同行 | 誤報：該列在第 2 頁圖片內，不在文字層；比對到的是第 1、3 頁其他位置的 `2`。圖片上兩表該列都是 `2` |
| 2 | 「另有 1 個片段…換行或欄位順序不同」 | 窄欄表格的換行差異，由第 4 節人工核對涵蓋 |
| 4、5 | 表格頁 p1, p3；圖片頁 p2（0 字） | 必須人工核對（核准前的必要步驟）。本次已核對 p1、p3 表格與 p2 兩張表 |

### 未修改（請人工判斷）

- 第 46 行 `MIT Mode / Speed Mode / Position Mode / Force-Position Hybrid Mode` 在圖片上是跨兩欄的一列，Markdown 在兩格重複同一內容，符合決定 26。
- 第 47 行 `≥120℃`（單一字元 ℃）與第 48 行 `≤100°C`：圖片解析度下無法區分 `℃` 與 `°C`，照 docling 輸出保留。
- 第 77 行 `MIT Mode Speed Mode Position Mode`：圖片上是同格三行，照 docling 輸出合成一行。
- 第 107 行 `Motorbridge repo: …` 與 `運動控制程式: …` 在 PDF 是兩行，docling 併成一行；文字無誤，未拆。

## PDF 原文疑點（未修改）

| PDF 頁 | 原文 | 疑點 |
|---|---|---|
| — | 無 | 未發現 PDF 原文錯誤。 |
