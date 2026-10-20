# Conversion log: pji106 / A0-20260507-p1

PDF: PJI106-T10R9N-DE-NB-CN-FS-A0_20260507.pdf (sha256 bdd9d98fb8796c0bf5cb42c0975e7b810a4de61b6066935d64a340e86879ea0d)
Converter: docling 2.140.0 via pipeline.py convert
QC report: QC_REPORT.md

Approved: 2026-10-20 Ben (operator spot-checked 12 items against the PDF; line written by claude_2 at the operator's instruction; agent review against PDF + main-session check done 2026-10-20)

## 說明

- 日期：2026-10-20。
- 方法：3-way merge（`git merge-file --diff3`；ours = conv2 `sources/pji106/A0-20260507-conv2/PJI106-T10R9N-DE-NB-CN-FS-A0_20260507.md`，base = 舊版 `sources/pji106/A0-20260507/`，theirs = docling 2.140.0 新輸出 `raw/`）。新 docling 文字與舊 base 相同處沿用 conv2 的修正；只有 docling 改變處逐一對 PDF；衝突處對 PDF 解決。單一檔案文件，不做頁首正規化。
- 涵蓋檔案：`pji106.md`（PDF 第 1–6 頁，整份）。
- 證據：`pdftotext -layout` 文字層；第 1 頁規格表（無文字層）以 150 dpi 圖片核對。
- 表格內的 `|` 寫成 `¦`。
- 結果：`pji106.md` 與 conv2 的差異只剩下表第 2–5 項的四行，以及檔尾換行。
- 本檔標頭（前 7 行）依 `pipeline.py` 的 LOG_TEMPLATE 與 PDF 的 sha256 重建（填寫時不慎覆寫了範本，內容與 pipeline.py 產生的相同）。

## 修正紀錄

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| 1 | pji106.md | 328–472 | 衝突區塊：conv2 = `<!-- image -->` + 配線圖文字；old = 空行 + 檔尾 `B`；docling-new = 空 | 保留 conv2 | 6、1 | 配線圖為點陣圖、無文字層；conv2 第 6 項的手抄文字依 P1 第 10 項沿用。檔尾 `B` 是第 1 頁圖面標記（conv2 第 5 項已刪除並放入尺寸列表），docling-new 也沒有它 |
| 2 | pji106.md | 181 | `NOTE : This is a preliminary specification…`（conv2） | `NOTE: This is a preliminary specification…`（docling-new） | 2 | PDF 文字層為 `NOTE:`，冒號前無空格 |
| 3 | pji106.md | 208 | `2 pts: STO1 、 STO2 (5~30VDC) 1 pt: MOTOR-OT (NTC: R 25 =10K, R 25/100 ~=4000)`（conv2） | `2 pts: STO1、STO2 (5~30VDC) 1 pt: MOTOR-OT (NTC: R25=10K, R25/100~=4000)`（docling-new） | 3 | PDF 文字層為 `STO1、STO2`、`R25=10K, R25/100~=4000` |
| 4 | pji106.md | 209 | `5 pts: ENC1-A 、 ENC1-B 、 ENC2-A 、 ENC2-B 、 STO-OUT`（conv2） | `5 pts: ENC1-A、ENC1-B、ENC2-A、ENC2-B、STO-OUT`（docling-new） | 3 | PDF 文字層 `、` 前後無空格 |
| 5 | pji106.md | 219 | `Modbus RTU 、 115200bps`（conv2） | `Modbus RTU、115200bps`（docling-new） | 3 | PDF 文字層 `、` 前後無空格 |
| 6 | pji106.md | 65–163 | docling-new 把標題欄重新排序（`接頭形式依不同驅動器搭配不同型式為主` 上移、THIRD ANGLE…`- ※ 本文件…` 區塊搬到公差表後、`±0.20mm` 位置、`UNIT mm`／`SHEET 1/1` 合併） | 保留 conv2 排列（不採用 docling-new） | 1 | 兩種排列的文字內容相同，都是圖面標題欄的散排，conv2 已列為「純外觀、未處理」；依規則兩邊都符合 PDF 時保留 conv2 |
| 7 | pji106.md | 255–257 | docling-new 把 `## Interface` / `Power - J1 / J2` 下第 4 個 `<!-- image -->` 從 `+` 之前移到 `IO - J3` 之後 | 保留 conv2 順序 | 4 | 只有圖片 placeholder 的位置不同，無法從 PDF 判定哪個較好；保留 conv2 |

## 沿用自 conv2 的修正

- conv2 第 1 項（第 1 頁尺寸標註 18 行）：存在，第 15–49 行，與 conv2 無差異。
- conv2 第 2 項（`Standard accessories include … OR ETH line 15cm*2`）：存在，與 conv2 無差異。
- conv2 第 3 項（`UART - J4`）、第 4 項（`CANBUS - J5 / J6`）：存在，與 conv2 無差異。
- conv2 第 5 項（刪除檔尾 `B`）：存在，即本表第 1 項的衝突解決結果。
- conv2 第 6 項（配線圖文字 72 行）：存在，即本表第 1 項。
- 沒有未沿用的 conv2 修正。conv2「未處理（純外觀）」的標題欄公差表散排照舊保留。
- 另注意：`## Interface` 下 Power / IO 的散字 `B`、`+`、`N`、`D`（第 253–265 行）是 conv2 就有的狀況，這次沒有改動（PJI78 conv2 第 10 項曾修過同類問題；是否比照處理由操作員決定）。

## QC 剩餘項目

QC：`python3 qc.py "tech file/PJI106-T10R9N-DE-NB-CN-FS-A0_20260507.pdf" sources/pji106/A0-20260507-p1/pji106.md`

| 檢查 | 項目 | 判定 |
|---|---|---|
| 1 | 數值 `0.275` `0.39` `17` `175` `2.36` `200` `5.2` `60` | 誤報。全部出自第 1 頁「模組規格」表，該表在 PDF 是點陣圖、沒有文字層（`pdftotext -f 1 -l 1` 中「額定」出現 0 次）。已以 150 dpi 圖片逐列核對 13 列，數值與圖一致 |
| 3 | 中日韓字元 26 個（額定、轉矩、反電動勢、線電阻、線電感…） | 誤報，同上 |
| 6 | 無 | — |
| 2 | 「另有 1 個片段…換行或欄位順序不同」 | 窄欄表格的換行差異，由第 4 節人工核對涵蓋 |
| 4、5 | 表格頁 p1, p3, p4, p5, p6；圖片頁 p1, p2, p5, p6 | 必須人工核對（核准前的必要步驟）。本次已核對 p1 規格表；p6 配線圖文字沿用 conv2（rag-reviewer 已核） |

## PDF 原文疑點（未修改）

| PDF 頁 | 原文 | 疑點 |
|---|---|---|
| 3 | `CANOpen, 1Mp` | 應為 1Mbps，照原文保留（沿用 conv2）。 |
| 4 | Communication connectors 只列 CANBUS 和 UART | 文件有 EtherCAT 機型，但沒有列 EtherCAT 接頭料號。照原文保留（沿用 conv2）。 |
| 6 | 配線圖 EtherCAT 區塊用 J3／J4 | 跟第 5 頁的 IO - J3、UART - J4 編號衝突。照原文保留（沿用 conv2）。 |
| 1 | Note 2：「a load of 20 N·m」 | 額定轉矩是 10 Nm（Note 1）。是否刻意的超載條件無法從 PDF 判斷，照原文保留（沿用 conv2）。 |
