# Conversion log: canopen / v8-20260115-p4

PDF: DEXMART CANopen 說明-v8-20260115.pdf (sha256 754a173ff491b8ca9ec3c1c66f73fb20258f8b8fcf2050fdbb2ab34cc6d2e514)
Converter: docling 2.140.0 via pipeline.py convert (inherited from v8-20260115-p1 through v8-20260115-p3; `raw/` is inherited from -p3 unchanged, except `raw/entry.json`, the pipeline-written corpus entry, updated to this version)
QC report: QC_REPORT.md
QC disposition: QC_DISPOSITION.md

Approved: 2026-10-22 Ben (operator spot-checked 2 items against the PDF: CANopen p7, p149; line written by claude_2 at the operator's instruction; rag-reviewer passed 2026-10-21)

## 產生方式（2026-10-21）

複製 `v8-20260115-p3`（2026-10-21 已核准），只做下列「修正紀錄」中的修正；其餘內容與 -p3 相同（操作員決定 2026-10-21，MILESTONES P1 item 41）。-p3 的修正紀錄保留在 `CONVERSION_LOG-p3.md`；-p1／-p2 的產生方式與分章紀錄見 `../v8-20260115-p2/CONVERSION_LOG.md`、`../v8-20260115-p1/CONVERSION_LOG.md` 及本目錄沿用的 `CONVERSION_LOG-ch01-09.md`、`-ch10-16.md`、`-ch17.md`（標題仍寫 -p1，內容適用本版未修改的部分）。與這些沿用紀錄不再相符的列，列在「已被取代的舊紀錄」。每項修正都對照 PDF 原頁（含渲染頁面）確認後才修改；PDF 本身的錯字（例如 `DEV ReV D+`）不修正。

## 修正紀錄

表格的 `|` 在「修改前」「修改後」欄寫成 `¦`。

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| p4-1 | 02-2-can-bus.md | 14、16、17 | Base CAN data frame format 位元圖被拆成散落的欄位（例如 `¦ O F ¦`、`¦ Byte Byte ¦`、`¦ 0 1 Bit Bit ¦`、`¦ R ¦`、`¦ I r0 ¦`），欄位寬度、順序與 PDF 不符 | `¦ SOF ¦ Arbitration field ¦ Arbitration field ¦ Arbitration field ¦ Arbitration field ¦ Arbitration field ¦ Arbitration field ¦ Control field ¦ Control field ¦ Control field ¦ Control field ¦ Control field ¦ Control field ¦ Data field ¦ Data field ¦ Data field ¦ Data field ¦ Data field ¦ CRC field ¦ CRC field ¦ CRC field ¦ CRC field ¦ CRC field ¦ CRC field ¦` `¦  ¦ (base) ID ¦ (base) ID ¦ (base) ID ¦ (base) ID ¦ (base) ID ¦ RTR ¦ IDE ¦ r0 ¦ DLC ¦ DLC ¦ DLC ¦ DLC ¦ Byte 0 ¦ Byte 1 ¦ … ¦ Byte 6 ¦ Byte 7 ¦ Sequence ¦ Sequence ¦ Sequence ¦ Sequence ¦ Sequence ¦ Delimiter ¦` `¦  ¦ Bit 28 ¦ Bit 27 ¦ … ¦ Bit 19 ¦ Bit 18 ¦ RTR ¦ IDE ¦ r0 ¦ Bit 3 ¦ Bit 2 ¦ Bit 1 ¦ Bit 0 ¦ Byte 0 ¦ Byte 1 ¦ … ¦ Byte 6 ¦ Byte 7 ¦ Bit 14 ¦ Bit 13 ¦ … ¦ Bit 1 ¦ Bit 0 ¦ Delimiter ¦` | 7 | 表格重建：PDF 第 7 頁（已渲染、放大確認）Base 格式表為 3 列：群組列（SOF；Arbitration field 跨 (base) ID 與 RTR；Control field 跨 IDE、r0、DLC；Data field 跨 Byte 0–7；CRC field 跨 Sequence 與 Delimiter）、標籤列、位元列。欄序為 SOF、(base) ID（Bit 28、Bit 27、…、Bit 19、Bit 18）、RTR、IDE、r0、DLC（Bit 3–0）、Byte 0、Byte 1、…、Byte 6、Byte 7、Sequence（Bit 14、Bit 13、…、Bit 1、Bit 0）、Delimiter，共 24 欄。依決定 26，合併儲存格在其跨越的每欄、每列重複：群組名稱重複在跨越的各欄；(base) ID、DLC、Sequence 重複在標籤列跨越的各欄；RTR、IDE（PDF 以直排字母 R T R、I D E 顯示，文字層是單字母，這裡寫成單字 RTR、IDE）、r0、Byte 0–7、省略符號 `…` 的儲存格、Delimiter 在 PDF 是跨標籤列與位元列的單一儲存格，兩列各重複一次。SOF 在 PDF 是直排字母 S O F 的群組列儲存格，寫成 SOF，其下儲存格空白。只用 PDF 顯示的文字，未補欄位寬度或說明；省略符號是 PDF 本身所印 |
| p4-2 | 02-2-can-bus.md | 21、23、24 | Extended CAN data frame format 被拆成兩個表（第 7 頁一個 5 欄表、第 8 頁一個 22 欄表）夾一個圖片佔位，內有 `¦ S I ¦`、`¦ R R D E ¦`、`¦ T R r1 ¦`、`¦ r0 3 ¦`、`¦ … 6 ¦` 等散落欄位 | `¦ SOF ¦ Arbitration field ¦ Arbitration field ¦ Arbitration field ¦ Arbitration field ¦ Arbitration field ¦ Arbitration field ¦ Arbitration field ¦ Arbitration field ¦ Arbitration field ¦ Arbitration field ¦ Arbitration field ¦ Arbitration field ¦ Arbitration field ¦ Control field ¦ Control field ¦ Control field ¦ Control field ¦ Control field ¦ Control field ¦ Data field ¦ Data field ¦ Data field ¦ Data field ¦ Data field ¦ CRC field ¦ CRC field ¦ CRC field ¦ CRC field ¦ CRC field ¦ CRC field ¦` `¦  ¦ (base) ID ¦ (base) ID ¦ (base) ID ¦ (base) ID ¦ (base) ID ¦  ¦  ¦ (extended) ID ¦ (extended) ID ¦ (extended) ID ¦ (extended) ID ¦ (extended) ID ¦  ¦  ¦  ¦ DLC ¦ DLC ¦ DLC ¦ DLC ¦  ¦  ¦  ¦  ¦  ¦ Sequence ¦ Sequence ¦ Sequence ¦ Sequence ¦ Sequence ¦ Delimiter ¦` `¦  ¦ Bit 28 ¦ Bit 27 ¦ … ¦ Bit 19 ¦ Bit 18 ¦ SRR ¦ IDE ¦ Bit 17 ¦ Bit 16 ¦ … ¦ Bit 1 ¦ Bit 0 ¦ RTR ¦ r1 ¦ r0 ¦ Bit 3 ¦ Bit 2 ¦ Bit 1 ¦ Bit 0 ¦ Byte 0 ¦ Byte 1 ¦ … ¦ Byte 6 ¦ Byte 7 ¦ Bit 14 ¦ Bit 13 ¦ … ¦ Bit 1 ¦ Bit 0 ¦  ¦` | 7、8 | 表格重建：Extended 格式是跨頁的同一個表（第 8 頁開頭重複群組列；已渲染兩頁、放大確認）。欄序為 SOF、(base) ID（Bit 28、Bit 27、…、Bit 19、Bit 18）、SRR、IDE、(extended) ID（Bit 17、Bit 16、…、Bit 1、Bit 0）、RTR、r1、r0、DLC（Bit 3–0）、Byte 0、Byte 1、…、Byte 6、Byte 7、Sequence（Bit 14、Bit 13、…、Bit 1、Bit 0）、Delimiter，共 31 欄；群組列：Arbitration field 跨 (base) ID 到 RTR（13 欄）、Control field 跨 r1、r0、DLC（6 欄）、Data field 5 欄、CRC field 6 欄。第 7 頁的標籤列只印 (base) ID、(extended) ID、DLC、Sequence、Delimiter，其餘儲存格空白；第 8 頁的位元列印出 SRR、IDE、RTR、r1、r0、Byte 0–7 與各 Bit，如實保留，不補入第 7 頁標籤列的空白格。兩個表合併為一個，原本兩者之間的圖片佔位移到合併後的表之後（位置不影響內容）；各圖片佔位的其餘位置不變 |
| p4-3 | 28-17-11-twincat3-beckhoff-ek1100-el6751.md | 21 | `## · 設定 Node ID`（前後各一空行） | `- 設定 Node ID` | 149 | 字元與結構：PDF 第 149 頁（已渲染）`設定 Node ID` 是與 `確認參數設置`、`TwinCAT3 開新專案`、`Scan` 同層的第一層項目符號（•），不是標題；轉檔把 `•` 變成 `·` 並升為二級標題。改回清單項目，與同層項目一致（`- ` 開頭，與前後行相連、無空行） |

## 已被取代的舊紀錄
