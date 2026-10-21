# Conversion log: pji57 / A0-20260507-p1

PDF: PJI57-T5R10N-DE-NB-EC-A0_20260507 (1).pdf (sha256 8194166c3de62a409fdf8d5e944381df38c9cd524a0101497f33c2f3fab2352a)
Converter: docling 2.140.0 via pipeline.py convert
QC report: QC_REPORT.md

Approved: 2026-10-20 Ben (operator spot-checked 12 items against the PDF; line written by claude_2 at the operator's instruction; agent review against PDF + main-session check done 2026-10-20)

## 說明

- 日期：2026-10-20。
- 方法：3-way merge（`git merge-file --diff3`；ours = conv2 `sources/pji57/A0-20260507-conv2/PJI57-T5R10N-DE-NB-EC-A0_20260507.md`，base = 舊版 `sources/pji57/A0-20260507/`，theirs = docling 2.140.0 新輸出 `raw/`）。新 docling 文字與舊 base 相同處沿用 conv2 的修正；只有 docling 改變處逐一對 PDF；衝突處對 PDF 解決。單一檔案文件，不做頁首正規化。
- 涵蓋檔案：`pji57.md`（PDF 第 1–6 頁，整份）。
- 證據：`pdftotext -layout` 文字層；第 1 頁規格表（無文字層）以 110 dpi 圖片核對。
- 表格內的 `|` 寫成 `¦`。
- 結果：`pji57.md` 與 conv2 的差異只剩下表第 2–4 項的三行，以及檔尾換行。

## 修正紀錄

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| 1 | pji57.md | 309–427 | 衝突區塊：conv2 = `<!-- image -->` + 配線圖文字 117 行；old / docling-new = 只有 `<!-- image -->` | 保留 conv2 | 6 | 配線圖為點陣圖、無文字層；docling 仍漏掉圖內文字。conv2 第 5 項的手抄文字依 P1 第 10 項沿用 |
| 2 | pji57.md | 173 | `NOTE : This is a preliminary specification…`（conv2） | `NOTE: This is a preliminary specification…`（docling-new） | 2 | PDF 文字層為 `NOTE:`，冒號前無空格；conv2 沿用舊轉檔的多餘空格 |
| 3 | pji57.md | 200 | `MOTOR-OT (NTC: R 25 =10K, R 25/100 ~=4000)`（conv2） | `MOTOR-OT (NTC: R25=10K, R25/100~=4000)`（docling-new） | 3 | PDF 文字層為 `R25=10K, R25/100~=4000`；舊轉檔把下標拆成空格 |
| 4 | pji57.md | 210 | `Modbus RTU 、 115200bps`（conv2） | `Modbus RTU、115200bps`（docling-new） | 3 | PDF 文字層 `、` 前後無空格 |
| 5 | pji57.md | 43–155 | docling-new 把標題欄重新排序（`±0.20mm` 位置、`UNIT mm`、`SHEET 1/1`、`2026/05/06 YINGJE`、`REV ECO NO.`、`CHK APPD` 合併，PART/NO./DWG 搬移） | 保留 conv2 排列（不採用 docling-new） | 1 | 兩種排列的文字內容相同，都是圖面標題欄的散排，conv2 已列為「純外觀、未處理」；依規則兩邊都符合 PDF 時保留 conv2 |

## 沿用自 conv2 的修正

- conv2 第 1 項（第 1 頁尺寸標註 14 行）：存在，第 15–41 行，與 conv2 無差異。
- conv2 第 2 項（IO 表 Pin 4–9）：存在，與 conv2 無差異。
- conv2 第 3 項（`## UART` 與腳位表）：存在，與 conv2 無差異。
- conv2 第 4 項（`B+ 1 2` → `B+`）：存在，與 conv2 無差異。
- conv2 第 5 項（配線圖文字 59 行／區塊）：存在，即本表第 1 項的衝突解決結果。
- 沒有未沿用的 conv2 修正。conv2「未處理（純外觀）」三項（標題欄公差表散排、Power 腳位 `B`/`+`/`G`/`N`/`D` 散行、`IO Pin` 表頭）照舊保留。

## QC 剩餘項目

QC：`python3 qc.py "tech file/PJI57-T5R10N-DE-NB-EC-A0_20260507 (1).pdf" sources/pji57/A0-20260507-p1/pji57.md`

| 檢查 | 項目 | 判定 |
|---|---|---|
| 1 | 數值 `1.48` `10` `14` `15.5` `300` `4.7` | 誤報。全部出自第 1 頁「模組規格」表，該表在 PDF 是點陣圖、沒有文字層（`pdftotext -f 1 -l 1` 中「額定」出現 0 次）。已以 110 dpi 圖片逐列核對，數值與圖一致 |
| 3 | 中日韓字元 23 個（額定、轉矩、瞬間最大…） | 誤報，同上：規格表沒有文字層 |
| 6 | 第 6 行 `額定轉矩 (Rated Torque) [N.m]` 列內容散在不同行 | 誤報，同上：該列不在文字層，比對到的是其他位置的片段；圖片上該列為 `額定轉矩 (Rated Torque) [N.m] ¦ 5`，與 Markdown 一致 |
| 2 | 「另有 1 個片段…換行或欄位順序不同」 | 窄欄表格的換行差異，由第 4 節人工核對涵蓋 |
| 4、5 | 表格頁 p1, p3, p4, p5, p6；圖片頁 p1, p2, p5, p6 | 必須人工核對（不是誤報，是核准前的必要步驟）。本次已核對 p1 規格表；p6 配線圖文字沿用 conv2（rag-reviewer 已核） |

## PDF 原文疑點（未修改）

| PDF 頁 | 原文 | 疑點 |
|---|---|---|
| 1 | 額定轉矩 5 N.m、額定電流 4.7±10% A、轉矩常數 1.48±10% Nm/A | 5 ÷ 4.7 ≈ 1.06 Nm/A，跟轉矩常數 1.48 不一致。未查證，照原文保留（沿用 conv2）。 |
| 4 | `MBRAKE connecotor` | 拼字錯（connector），照原文保留（沿用 conv2）。 |
| 6 | 配線圖中 IO 區塊和 EtherCAT IN 區塊都標「J6」 | 接頭編號重複，照原文保留（沿用 conv2）。 |
