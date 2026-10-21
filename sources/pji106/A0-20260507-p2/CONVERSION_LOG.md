# Conversion log: pji106 / A0-20260507-p2

PDF: PJI106-T10R9N-DE-NB-CN-FS-A0_20260507.pdf (sha256 bdd9d98fb8796c0bf5cb42c0975e7b810a4de61b6066935d64a340e86879ea0d)
Converter: docling 2.140.0 via pipeline.py convert (inherited from A0-20260507-p1; `raw/` is a copy of the -p1 docling output, except `raw/entry.json`, the pipeline-written corpus entry, updated to this version)
QC report: QC_REPORT.md

Approved: 2026-10-21 Ben (operator spot-checked 6 items against the PDF: CANopen p11, p14, p18, p55, p40 and PJI106 p5; line written by claude_2 at the operator's instruction; rag-reviewer round 2 passed 2026-10-21)

## 產生方式（2026-10-21）

複製 `A0-20260507-p1`（操作員 2026-10-20 核准），只做下列修正；其餘內容與 -p1 相同。-p1 的轉檔與核對紀錄見 `../A0-20260507-p1/CONVERSION_LOG.md`。操作員 2026-10-21 決定修正這項轉檔錯誤。

## 修正紀錄

| # | 檔案 | 行 | 原文（-p1） | 修正後 | PDF 頁 | 依據 |
|---|---|---|---|---|---|---|
| 1 | pji106.md | 253–261 | `B`、`+`（Power - J1 / J2 圖下）與 `N`、`D`（`IO - J3` 之後） | `B+`、`GND`（都在 Power - J1 / J2 圖下，`IO - J3` 之前） | 5 | PDF 圖上兩個直書標籤「B+」「GND」；文字層 `pdftotext -layout` 為 `B G / + N / D`，docling 拆成單字且漏掉 G。寫法比照 PJI78 Interface。 |

## PDF 原文疑點（未修改）

同 -p1。
