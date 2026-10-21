# Conversion log: canopen / v8-20260115-p3

PDF: DEXMART CANopen 說明-v8-20260115.pdf (sha256 754a173ff491b8ca9ec3c1c66f73fb20258f8b8fcf2050fdbb2ab34cc6d2e514)
Converter: docling 2.140.0 via pipeline.py convert (inherited from v8-20260115-p1 through v8-20260115-p2; `raw/` is inherited from -p2 unchanged, except `raw/entry.json`, the pipeline-written corpus entry, updated to this version)
QC report: QC_REPORT.md

Approved: 2026-10-21 Ben (operator spot-checked 4 items against the PDF: CANopen p5, p43, p57, p116; line written by claude_2 at the operator's instruction; rag-reviewer passed 2026-10-21)

## 產生方式（2026-10-21）

複製 `v8-20260115-p2`（2026-10-21 已核准），只做下列「修正紀錄」中的修正；其餘內容與 -p2 相同（操作員決定 2026-10-21，MILESTONES P1 item 40）。-p1／-p2 的產生方式與分章紀錄見 `../v8-20260115-p2/CONVERSION_LOG.md`、`../v8-20260115-p1/CONVERSION_LOG.md` 及本目錄沿用的 `CONVERSION_LOG-ch01-09.md`、`-ch10-16.md`、`-ch17.md`（標題仍寫 -p1，內容適用本版未修改的部分）。與這些沿用紀錄不再相符的列，列在「已被取代的舊紀錄」。每項修正都對照 PDF 原頁（含渲染頁面）確認後才修改；PDF 本身的錯字（例如 `DEV ReV D+`）不修正。

## 修正紀錄

表格的 `|` 在「修改前」「修改後」欄寫成 `¦`。

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| p3-1 | 15-15-cmd.md | 21、45 | `¦ ALM- RST ¦`（兩處） | `¦ ALM-RST ¦ 8 (08h) ¦ 108 ¦ 異常 (Alarm) 解除 ¦`（行 21）、`¦ ALM-RST ¦ 08h ¦ 8 ¦ 異常 (Alarm) 解除 ¦`（行 45） | 90、92 | 字元：PDF 窄欄把指令名稱 `ALM-RST` 斷成 `ALM-`／`RST` 兩行（第 90、92 頁已渲染確認），連字號後的空白是換行殘留，會影響指令名稱檢索。-p1 紀錄 p1-15-8 宣稱已修，但 -p1、-p2 實際未修；本版才實際修改 |
| p3-2 | 11-11-dev-can-id.md | 7–10 | 第一欄空白（`¦ ¦ Off ¦ Off ¦ 1 ¦ 2 ¦` 等四列） | `¦ DEV Rev B/C ¦ Off ¦ Off ¦ 1 ¦ 2 ¦` `¦ DEV Rev B/C ¦ Off ¦ On ¦ 3 ¦ 4 ¦` `¦ DEV Rev B/C ¦ On ¦ Off ¦ 5 ¦ 6 ¦` `¦ DEV Rev B/C ¦ On ¦ On ¦ 7 ¦ 8 ¦` | 57 | 合併儲存格（決定 26）：`DEV Rev B/C` 在 PDF 是從表頭列（`ID1 (SW2-1)` 那列）往下跨 4 個資料列的合併儲存格（第 57 頁已渲染確認），Markdown 續列留空；每個跨列重複相同內容 |
| p3-3 | 11-11-dev-can-id.md | 12–15 | 第一欄空白（四列） | `¦ DEV ReV D+ ¦ Off ¦ Off ¦ 1 ¦ 2 ¦` `¦ DEV ReV D+ ¦ Off ¦ On ¦ 3 ¦ 4 ¦` `¦ DEV ReV D+ ¦ On ¦ Off ¦ 5 ¦ 6 ¦` `¦ DEV ReV D+ ¦ On ¦ On ¦ 7 ¦ 8 ¦` | 57 | 同 p3-2：`DEV ReV D+` 是跨 4 個資料列的合併儲存格；沿用 PDF 拼法 `ReV`（PDF 原文如此，不修正）。同表 `DEV Rev A` 列的 `由參數 09-19 來設定` 在 PDF 是跨 4 欄的單一合併儲存格，Markdown 已每欄重複，保持不動 |
| p3-4 | 20-17-3-profile-position-mode-pp.md | 73 | `¦ 12 ¦ Set-point acknowledge ¦ 0：等待新設定點 ¦` 加一列 `¦ ¦ ¦ 1：正在處理設定點 ¦`（Bit、名稱空白） | `¦ 12 ¦ Set-point acknowledge ¦ 0：等待新設定點 1：正在處理設定點 ¦` | 116 | 17.3.7 PP Statusword 表：PDF 第 116 頁（已渲染）Bit 12 是單一列，「功能說明」格內有兩行（0／1）；Markdown 拆成兩列、續列的 Bit／名稱留空。不是跨列合併儲存格，故不是重複而是併回同一列，與同章 17.3.6 Controlword 表（`¦ 5 ¦ Change set immediately ¦ 0：… 1：…` 在同一格）一致。其餘 Statusword 表（HM、PV、CSP、CSV、PT、CST 與 17.1.4.2 位元圖）經檢查沒有合併儲存格留空 |
| p3-5 | 09-9-dev-od.md | 86–114 | 表頭 `¦ Data Type 參考值 ¦` 為 6 欄，27 列的 `unsigned32 30510210h` 等併在同一格（Data Type 與參考值兩欄併成一欄） | `¦ Index ¦ Description ¦ Sub-Index ¦ Read or Write ¦ Data Type ¦ 參考值 ¦ 備註 ¦` `¦ 1600h ¦ RPDO1 Mapping ¦ 02h ¦ Read/Write ¦ unsigned32 ¦ 30510210h ¦` `¦ 1600h ¦ RPDO1 Mapping ¦ 03h ¦ Read/Write ¦ unsigned32 ¦ 30510310h ¦` `¦ 1600h ¦ RPDO1 Mapping ¦ 04h ¦ Read/Write ¦ unsigned32 ¦ 00000000h ¦` `¦ 1600h ¦ RPDO1 Mapping ¦ 05h ¦ Read/Write ¦ unsigned32 ¦ 00000000h ¦` `¦ 1600h ¦ RPDO1 Mapping ¦ 06h ¦ Read/Write ¦ unsigned32 ¦ 00000000h ¦` `¦ 1600h ¦ RPDO1 Mapping ¦ 07h ¦ Read/Write ¦ unsigned32 ¦ 00000000h ¦` `¦ 1600h ¦ RPDO1 Mapping ¦ 08h ¦ Read/Write ¦ unsigned32 ¦ 00000000h ¦` `¦ 1601h ¦ RPDO2 Mapping ¦ 00h ¦ Read/Write ¦ unsigned8 ¦ 03h ¦` `¦ 1601h ¦ RPDO2 Mapping ¦ 01h ¦ Read/Write ¦ unsigned32 ¦ 30520108h ¦` `¦ 1601h ¦ RPDO2 Mapping ¦ 02h ¦ Read/Write ¦ unsigned32 ¦ 30520210h ¦` `¦ 1601h ¦ RPDO2 Mapping ¦ 03h ¦ Read/Write ¦ unsigned32 ¦ 30520310h ¦` `¦ 1601h ¦ RPDO2 Mapping ¦ 04h ¦ Read/Write ¦ unsigned32 ¦ 00000000h ¦` `¦ 1601h ¦ RPDO2 Mapping ¦ 05h ¦ Read/Write ¦ unsigned32 ¦ 00000000h ¦` `¦ 1601h ¦ RPDO2 Mapping ¦ 06h ¦ Read/Write ¦ unsigned32 ¦ 00000000h ¦` `¦ 1601h ¦ RPDO2 Mapping ¦ 07h ¦ Read/Write ¦ unsigned32 ¦ 00000000h ¦` `¦ 1601h ¦ RPDO2 Mapping ¦ 08h ¦ Read/Write ¦ unsigned32 ¦ 00000000h ¦` `¦ 1602h ¦ RPDO3 Mapping ¦ 00h ¦ Read/Write ¦ unsigned8 ¦ 03h ¦` `¦ 1602h ¦ RPDO3 Mapping ¦ 01h ¦ Read/Write ¦ unsigned32 ¦ 30140010h ¦` `¦ 1602h ¦ RPDO3 Mapping ¦ 02h ¦ Read/Write ¦ unsigned32 ¦ 303F0110h ¦` `¦ 1602h ¦ RPDO3 Mapping ¦ 03h ¦ Read/Write ¦ unsigned32 ¦ 303F1110h ¦` `¦ 1602h ¦ RPDO3 Mapping ¦ 04h ¦ Read/Write ¦ unsigned32 ¦ 00000000h ¦` `¦ 1602h ¦ RPDO3 Mapping ¦ 05h ¦ Read/Write ¦ unsigned32 ¦ 00000000h ¦` `¦ 1602h ¦ RPDO3 Mapping ¦ 06h ¦ Read/Write ¦ unsigned32 ¦ 00000000h ¦` `¦ 1602h ¦ RPDO3 Mapping ¦ 07h ¦ Read/Write ¦ unsigned32 ¦ 00000000h ¦` `¦ 1602h ¦ RPDO3 Mapping ¦ 08h ¦ Read/Write ¦ unsigned32 ¦ 00000000h ¦` `¦ 1603h ¦ RPDO4 Mapping ¦ 00h ¦ Read/Write ¦ unsigned8 ¦ 04h ¦` `¦ 1603h ¦ RPDO4 Mapping ¦ 01h ¦ Read/Write ¦ unsigned32 ¦ 305B0108h ¦` | 43 | 欄位結構：9.2.2.1 的續頁表（PDF 第 43–44 頁）Data Type 與參考值是兩個獨立欄（第 43 頁已渲染確認），Markdown 併成一欄，與表頭欄數相同但欄位錯位。每列拆回兩欄：第 5 欄 Data Type、第 6 欄參考值，備註欄不變；PDF 空白的備註格維持空白。27 列的子索引、Data Type、參考值逐列與 `pdftotext -layout` 第 43 頁輸出程式比對一致（1603h 的 02h–08h 在第 44 頁，已用同一表頭與值確認，本表只含第 43 頁的 27 列） |
| p3-6 | 01-1-rev-history.md | 1、2 | `pages 6-7`；無產品範圍行 | `¦ pages 5-7 ¦` `支援產品系列: DEV、BVP、M0X、OMSX` | 5 | 內容遺失：第 5 頁（封面／目次）的 `支援產品系列: DEV、BVP、M0X、OMSX`（產品適用範圍）因章節切分從 §1 開始而被丟棄；依 PDF 文字層逐字補回，放在來源標頭行與 `## 1 REV HISTORY` 之間，標頭頁碼範圍改為 5-7 |
| p3-7 | 11-11-dev-can-id.md | 3–5 | 表頭列 `¦ DEV Rev A ¦ CAN ID - 由參數 09-19 來設定 ¦ 由參數 09-19 來設定 ¦ …`（PDF 表頭 `CAN ID` 被黏進 DEV Rev A 列的第一個值格，且該列被當成表頭） | `¦ ¦ CAN ID ¦ CAN ID ¦ CAN ID ¦ CAN ID ¦`（表頭）、`¦ DEV Rev A ¦ 由參數 09-19 來設定 ¦ 由參數 09-19 來設定 ¦ 由參數 09-19 來設定 ¦ 由參數 09-19 來設定 ¦` | 57 | 欄位結構：PDF 第 57 頁（已渲染）表頭是第一欄空白、`CAN ID` 跨 4 欄的合併儲存格；`DEV Rev A` 是第一個資料列，`由參數 09-19 來設定` 跨 4 欄。依決定 26 在表頭每欄重複 `CAN ID`，並把 `DEV Rev A` 列恢復為資料列（由主 session 修正，Sonnet 修正時回報此問題） |

## 已被取代的舊紀錄

- CONVERSION_LOG-ch01-09.md 12：該列「衝突內容」所舉的 `unsigned3230510310h`（Data Type 與參考值併格）在 -p1／-p2 的 09-9 §9.2.2.1 續頁表中仍然存在（該列「數值逐一比對」只涵蓋數值，未涵蓋欄位拆分）；本版 p3-5 拆成兩欄後該字串不再出現。

## QC 報告核對（2026-10-21，claude_2）

- 第 6 節比 -p2 多一筆 `11-11-dev-can-id.md:12 欄位順序與 PDF 不同：ID1 (SW2-1)`：PDF 第 57 頁 `DEV ReV D+` 列的順序本來就是 `ID2 (SW2-2)`、`ID1 (SW2-1)`（已渲染確認），Markdown 與 PDF 一致；是檢查 6 遇到同表上一組相同字詞時的誤報。其餘第 6 節項目與 -p2 相同（只有 20-17-3 因 p3-4 少一行而行號減一）。
- 第 7 節 4 筆：p41、p80 的 `20000500h`／`00000500h` 是跨頁表格列（RPDO COB-ID 列從第 40／79 頁延續到下一頁），Markdown 有該值，但頁碼對照檔只把該行記在第一頁；內容沒有遺失。p147 的 `1` 少 1 次：單一數字，頁上多處出現，未逐一定位。
- 第 8 節 0 筆。第 9 節 383 筆字間空格依 P1 第 40 項留給第 3 步 cleaning。第 10 節 `p1: Rev: 8` 是封面版次，與頁尾版本資訊同類，未補入 Markdown。
