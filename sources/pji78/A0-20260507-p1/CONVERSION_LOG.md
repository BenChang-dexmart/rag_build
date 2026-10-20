# Conversion log: pji78 / A0-20260507-p1

PDF: PJI78-T6R7N-DE-NB-CN-FS-A0_20260507.pdf (sha256 acff8fd708966c8e3c7254420218f7c62523d79167ace9dee4f143321c41a86f)
Converter: docling 2.140.0 via pipeline.py convert
QC report: QC_REPORT.md

Approved: 2026-10-20 Ben (operator spot-checked 12 items against the PDF; line written by claude_2 at the operator's instruction; agent review against PDF + main-session check done 2026-10-20)

## 說明

- 日期：2026-10-20。
- 方法：3-way merge（`git merge-file --diff3`；ours = conv2 `sources/pji78/A0-20260507-conv2/PJI78-T6R7N-DE-NB-CN-FS-A0_20260507.md`，base = 舊版 `sources/pji78/A0-20260507/`，theirs = docling 2.140.0 新輸出 `raw/`）。新 docling 文字與舊 base 相同處沿用 conv2 的修正；只有 docling 改變處逐一對 PDF；衝突處對 PDF 解決。單一檔案文件，不做頁首正規化。
- 涵蓋檔案：`pji78.md`（PDF 第 1–5 頁，整份）。
- 證據：`pdftotext -layout` 文字層；第 1 頁規格表（無文字層）以 150 dpi 圖片核對。
- 表格內的 `|` 寫成 `¦`。
- 結果：`pji78.md` 與 conv2 的差異只剩下表第 6–9 項的四行，以及檔尾換行。

## 修正紀錄

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| 1 | pji78.md | 53–57 | 衝突區塊：conv2 = `## 接頭形式依不同驅動器搭配不同型式為主` + 標題欄大表格（已刪格內 `<!-- image -->`）；old = 同一段但格內帶兩個 `<!-- image -->`；docling-new = 空（docling-new 把同一段移到修訂紀錄表之後，見第 2 項） | 保留 conv2 | 1 | conv2 第 11 項（決定 28）已刪除格內 image 殘留；docling-new 的版本仍帶殘留 |
| 2 | pji78.md | （刪除；原 p1 第 73–77 行） | 修訂紀錄表之後由 docling-new 帶入的第二份 `## 接頭形式依不同驅動器搭配不同型式為主` + 標題欄表格（格內仍有 `<!-- image -->  <!-- image -->`） | 刪除 | 1 | 與第 1 項保留的 conv2 段落重複；格內殘留同決定 28 |
| 3 | pji78.md | 150–152 | 衝突區塊：conv2 = `B+` / `GND`；old = `G` / `+`；docling-new = `+` | 保留 conv2 | 4 | conv2 第 10 項：PDF 圖下直排文字為 `B+`、`GND`，docling 仍把它拆成散字 |
| 4 | pji78.md | 156 | 衝突區塊：conv2 = `Connector : GHR-08V-S`；old = `N`；docling-new = `G` / `N` | 保留 conv2 | 4 | conv2 第 6 項：PDF `IO - J2` 旁為 `Connector : GHR-08V-S`；`G`、`N` 是 Power 腳位 `GND` 的散字（conv2 第 10 項） |
| 5 | pji78.md | 214 | 衝突區塊：conv2 = `<!-- image -->`；old / docling-new = `Connector : GHR-02V-S`、`Terminal : SSHL-002T-P0.2`、`<!-- image -->` | 保留 conv2 | 5 | conv2 第 9 項已把這兩行移到 `## CANBUS - J4` 底下（第 191–193 行）；docling 仍放在 SW1 之後 |
| 6 | pji78.md | 81 | `NOTE : This is a preliminary specification…`（conv2） | `NOTE: This is a preliminary specification…`（docling-new） | 2 | PDF 文字層為 `NOTE:`，冒號前無空格 |
| 7 | pji78.md | 106 | `2 pts: STO1 、 STO2 (5~30VDC) 1 pt: MOTOR-OT (NTC: R 25 =10K, R 25/100 ~=4000)`（conv2） | `2 pts: STO1、STO2 (5~30VDC) 1 pt: MOTOR-OT (NTC: R25=10K, R25/100~=4000)`（docling-new） | 3 | PDF 文字層為 `STO1、STO2`、`R25=10K, R25/100~=4000` |
| 8 | pji78.md | 107 | `5 pts: ENC1-A 、 ENC1-B 、 ENC2-A 、 ENC2-B 、 STO-OUT`（conv2） | `5 pts: ENC1-A、ENC1-B、ENC2-A、ENC2-B、STO-OUT`（docling-new） | 3 | PDF 文字層 `、` 前後無空格 |
| 9 | pji78.md | 116 | `Modbus RTU 、 115200bps`（conv2） | `Modbus RTU、115200bps`（docling-new） | 3 | PDF 文字層 `、` 前後無空格 |

## 沿用自 conv2 的修正

- conv2 第 1、2 項（`電壓`、`電流` 繁體）：存在，第 3、9 行，與 conv2 無差異；全檔無 `电`、`压`。
- conv2 第 3 項（第 1 頁尺寸標註 15 行）：存在，與 conv2 無差異。
- conv2 第 4 項（`Standard accessories include Power line 15cm*1 / CAN line 15cm*1`）：存在，第 138 行。
- conv2 第 5 項（`Connector : XT30UD-F / XT30UPB-F` 在 `## Power - J1` 下）：存在，與 conv2 無差異。
- conv2 第 6 項（IO - J2 接頭／端子）：存在，第 156–158 行，即本表第 4 項。
- conv2 第 7 項（IO 第 7、8 列併回表格）：存在，與 conv2 無差異。
- conv2 第 8 項（UART - J3 接頭與腳位表）：存在，第 179 行起。
- conv2 第 9 項（CANBUS - J4 接頭與腳位表）：存在，第 191 行起；舊位置的重複行已依本表第 5 項移除。
- conv2 第 10 項（`B+`、`GND`）：存在，第 150–152 行，即本表第 3、4 項。
- conv2 第 11 項（標題欄格內 image 殘留）：存在，即本表第 1、2 項。
- 沒有未沿用的 conv2 修正。

## QC 剩餘項目

QC：`python3 qc.py "tech file/PJI78-T6R7N-DE-NB-CN-FS-A0_20260507.pdf" sources/pji78/A0-20260507-p1/pji78.md`

| 檢查 | 項目 | 判定 |
|---|---|---|
| 1 | 數值 `2.5` `400` `5000` `7.75` | 誤報。全部出自第 1 頁「規格」表，該表在 PDF 是點陣圖、沒有文字層（`pdftotext -f 1 -l 1` 中「額定」出現 0 次）。已以 150 dpi 圖片逐列核對 10 列，數值與圖一致 |
| 3 | 中日韓字元 20 個（額定、轉速、瞬間最大、解析度…） | 誤報，同上 |
| 6 | 第 6 行 `6`、第 8 行 `瞬間最大轉矩 (Peak Torque) [Nm]` 列內容散在不同行 | 誤報，同上：這兩列不在文字層；圖片上為 `額定轉矩 (Rated Torque) [Nm] ¦ 6`、`瞬間最大轉矩 (Peak Torque) [Nm] ¦ 18`，與 Markdown 一致 |
| 2 | 「另有 1 個片段…換行或欄位順序不同」 | 窄欄表格的換行差異，由第 4 節人工核對涵蓋 |
| 4、5 | 表格頁 p1, p3, p4, p5；圖片頁 p1, p2, p4 | 必須人工核對（核准前的必要步驟）。本次已核對 p1 規格表與 p4 接頭段落 |

## PDF 原文疑點（未修改）

| PDF 頁 | 原文 | 疑點 |
|---|---|---|
| 1 | `無載轉速 (No Load Speed) [A]` | 轉速的單位應為 RPM，PDF 寫成 [A]。照原文保留（沿用 conv2）。 |
| 1 | 額定轉矩 6 Nm／額定電流 2.5 A；瞬間最大轉矩 18 Nm／瞬間最大電流 20 A | 換算約 2.4 Nm/A 對 0.9 Nm/A，前後不一致。未查證，照原文保留（沿用 conv2）。 |
| 3 | `CANOpen, 1Mps` | 應為 1Mbps，照原文保留（沿用 conv2）。 |
