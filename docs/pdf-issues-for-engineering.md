# 原始 PDF 疑點：待工程確認清單

2026-10-20 整理，來源是 PDF 與轉檔版的逐頁比對（`reviews/conversion-audit/`）與各 `sources/*/*-conv2/CONVERSION_LOG*.md`。

這些都是**原始 PDF 本身**的疑點，不是轉檔錯誤。依 MILESTONES 決定 20、23，RAG 的 evidence 一律照 PDF 原文保留，不自行修改。工程確認後，正確值寫進勘誤表（errata registry），由 Evidence QC（B5）使用；確認前，客服遇到這些點應轉工程（ESCALATE）。

「已有證據」欄：E1、E3 已有公式重算或實機紀錄；其餘只是文件內前後不一致，**未查證**，也可能是我們理解錯誤。

## A. 會讓客戶照錯的值寫程式或接線（優先）

| # | 文件 | PDF 頁 | 原文 | 疑點 | 已有證據 |
|---|---|---|---|---|---|
| A1 | MIT v7 範例 2 | 6 | `Data: 92 25 80 03 33 66 68 00` | 依同框 uint 值與 §2.2 位元排列，應為 `A0 26 7F F3 33 66 67 FF`（dexmart-can 勘誤 E1） | 公式重算＋測試 |
| A2 | CANopen v8 §4.5 讀 FWVersion | 20 | 初始回應 `41 0A 10 1C 00 …` | size 應在 Byte4：`41 0A 10 00 1C 00 00 00`（E3） | OMS2 實機紀錄 |
| A3 | CANopen v8 §4.4 abort 範例 | 20 | 回應 `80 00 32 21 …` | index byte 應 echo 請求的 `00 30`（E2） | 同頁請求 |
| A4 | CANopen v8 §4.5 結論 | 20 | `FW Version = M01VDU1_V0301b 2025090910Test` | 與同頁四段回應的 ASCII 組成不符（E4） | 同頁資料 |
| A5 | CANopen v8 §17.1.4 statusword 位元表 | 108 | 表格 16 欄只填 14 個標籤，從 ila 起每個標籤高 2 bit（ila 在 bit13、rtso 在 bit2，bit0–1 空白） | 同頁條列為 bit0 rtso … bit11 ila、12–13 oms、14–15 ms。dexmart-can 勘誤 E5 把它列為「轉檔錯誤」，比對結果是 **PDF 本身就錯** | 同頁條列 |
| A6 | CANopen v8 InhibitTime 單位 | 41、60–61、67–68、80–81 | DEV RPDO 寫 0.1us；M0X/OMSX 的 RPDO 0.1ms、TPDO 0.1us；BVP 剛好相反（RPDO 0.1us、TPDO 0.1ms）；§5.1 寫 0.1ms | 哪個才對 | 文件內不一致 |
| A7 | PJI57 配線圖 | 6 | IO 區塊和 EtherCAT IN 區塊都標「J6」 | 接頭編號重複 | 文件內不一致 |
| A8 | PJI106 配線圖 | 6 | EtherCAT 區塊用 J3／J4 | 與第 5 頁 IO - J3、UART - J4 編號衝突 | 文件內不一致 |
| A9 | CANopen v8 6071h 資料型別 | 143、147、172 | PT 章 Unsigned16(rw)；CST 章與 Basic Joint Control 為 Integer16(rw) | 哪個才對 | 文件內不一致 |

## B. 規格數值或單位疑點

| # | 文件 | PDF 頁 | 原文 | 疑點 |
|---|---|---|---|---|
| B1 | PJI78 規格表 | 1 | `無載轉速 (No Load Speed) [A]` | 單位應為 RPM（benchmark bv0-045 已當勘誤題） |
| B2 | PJI57 規格表 | 1 | 額定轉矩 5 N.m、額定電流 4.7±10% A、轉矩常數 1.48±10% Nm/A | 5 ÷ 4.7 ≈ 1.06 Nm/A，與 1.48 不一致 |
| B3 | PJI78 規格表 | 1 | 6 Nm／2.5 A；18 Nm／20 A | 約 2.4 Nm/A 對 0.9 Nm/A |
| B4 | PJI106 Note 2 | 1 | 「a load of 20 N·m」 | 額定 10 Nm；是否刻意寫的超載條件 |
| B5 | CANopen v8 §17.3 | 117 | 607Fh、6080h、6082h 單位寫「使用者定義加速度單位」 | 這三個是速度類物件 |
| B6 | CANopen v8 扭矩單位 | 143、147、172 等 | PT/CST「千分之額定電流」；CSP/CSV/§17.10.8「千分之額定扭矩」；§17.12「0.1% Rated Torque」 | 單位基準不一致 |
| B7 | CANopen v8 60C2h | 121、141、147 | CSP 章 Array(rw)；CSV/CST 章 Record | 型別不一致 |
| B8 | CANopen v8 §17.1.2 | 106 | 「0x6000-0x67FF: 製造商專屬區」 | 依 CiA 301，製造商區是 2000h–5FFFh |
| B9 | PJI78 / PJI106 | 3 | `CANOpen, 1Mps`／`1Mp` | 應為 1Mbps |
| B10 | PJI106 規格表 | 4 | 通訊接頭只列 CANBUS、UART | 有 EtherCAT 機型卻沒列 EtherCAT 接頭料號 |
| B11 | CANopen v8 OMSX 1008h | 78 | `"01-OMS1C-N010RE"` | OMSX 章節使用 OMS1 的範例字串 |
| B12 | CANopen v8 CiA402 ECat 1A03h | 100 | `00000008` | 少了 h（1603h 寫 `00000008h`） |

## B2. BV1 出題時發現（2026-10-22）

### canopen（DEXMART CANopen 說明）：InhibitTime 單位前後矛盾（頁碼待補）

涉及章節（RAG section 編號）：5.1 PDO Basic（s12）、9.2.1 PDO Setting（DEV，s36）、13.2.1 PDO Setting（BVP，s60）、12.2.1 PDO Setting（M0X，s54）、14.2.1 PDO Setting（OMSX，s68）。

衝突內容：
- 5.1 PDO Basic、9.2.1（DEV）、13.2.1（BVP）：TPDO 1800h~1803h sub-index 03h InhibitTime 單位為 0.1ms；RPDO 1400h~1403h sub-index 03h 寫 0.1us（同時註明「RPDO 中無功能」）。
- 12.2.1（M0X）、14.2.1（OMSX）：欄位相反，RPDO 1400h sub-index 03h 寫 0.1ms，TPDO 1800h sub-index 03h 寫 0.1us。

判斷：標準 CANopen 只有 TPDO 有 inhibit time，且 5.1 PDO Basic 寫 0.1ms，TPDO 單位應為 0.1ms。疑似 12.2.1 與 14.2.1 兩表的 RPDO/TPDO 單位寫反；9.2.1 與 13.2.1 的 RPDO 0.1us 亦為誤植（RPDO 無此功能）。
請工程部確認各機種實際單位並修正文件。

## C. 拼字與排版（不影響數值，順便修）

- `unsigne16`（CANopen p40–42、59–61、66–68、79–81）
- `map taget position`（CANopen p99、101）
- `MBRAKE connecotor`（PJI57 p4）
- `05-30: MIT Mode Protecttion`（MIT p11）
- `16.11. MultiCMD PDO Mapping` 編號（CANopen p93）
- 重複句：CANopen §17.11「10 萬次寫入限制」×3（p149）、MIT §1.4「Node ID 設定超過 0x6F」×3（p4）、abort code 表 `0800 0024h` 描述重複代碼（p19）
- CANopen p36–42 混用簡體字（用于、系统、参數）
- CANopen §17.1.4.2（p107）「位元 0-6 和 9-10 用於指示所支援的運作模式」語意可疑

## 另需通知

- dexmart-can skill（四足工作線使用）的 `guides/errata-and-pitfalls.md` 把 E5 列為轉檔錯誤，比對結果是 PDF 錯誤；四足工作線若依該 skill 的轉檔版寫程式，statusword 表照抄就會錯。rag 這邊沒有修改那個 skill。
- dexmart-can skill 的 CANopen 轉檔版有大量表格錯位（`reviews/conversion-audit/`），rag 已改用自己的修正版 `sources/canopen/v8-20260115-conv2/`。四足工作線若查表，也受這些錯位影響。
