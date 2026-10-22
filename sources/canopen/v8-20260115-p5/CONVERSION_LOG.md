# Conversion log: canopen / v8-20260115-p5

PDF: DEXMART CANopen 說明-v8-20260115.pdf (sha256 754a173ff491b8ca9ec3c1c66f73fb20258f8b8fcf2050fdbb2ab34cc6d2e514)
Converter: docling 2.140.0 via pipeline.py convert (inherited from v8-20260115-p1 through v8-20260115-p4; `raw/` is inherited from -p4 unchanged, except `raw/entry.json`, the pipeline-written corpus entry, updated to this version)
QC report: QC_REPORT.md
QC disposition: QC_DISPOSITION.md

Approved: (pending — to be signed by an approver listed in corpus.json)

## 產生方式（2026-10-22）

複製 `v8-20260115-p4`（2026-10-22 已核准；`*.pagemap.json` 不複製，由 `pipeline.py pages` 重新產生），只做下列「修正紀錄」中的修正；其餘內容與 -p4 相同（操作員決定 2026-10-22，MILESTONES P1 item 42：「3 個 🟡＋轉檔類 🟢」）。-p4 的修正紀錄保留在 `CONVERSION_LOG-p4.md`；-p3 的在 `CONVERSION_LOG-p3.md`；-p1／-p2 的產生方式與分章紀錄見 `../v8-20260115-p2/CONVERSION_LOG.md`、`../v8-20260115-p1/CONVERSION_LOG.md` 及本目錄沿用的 `CONVERSION_LOG-ch01-09.md`、`-ch10-16.md`、`-ch17.md`（標題仍寫 -p1，內容適用本版未修改的部分）。與這些沿用紀錄不再相符的列，列在「已被取代的舊紀錄」。每項修正都對照 PDF 原頁（含渲染頁面）確認後才修改；PDF 本身的錯字（例如 `DEV ReV D+`）不修正。

本版的依據與系統性核對：

- `ingest.py` 把每一行 `## ` 當成新章節與 chunk 的 section title。因此不是標題的 `##` 行會把內容從它所屬的標題切開，是標題卻寫成一般文字的行會讓內容留在上層章節。
- PDF 是 Word 輸出的標籤式（tagged）PDF，結構樹有 H1–H5 標題標籤（`pdfinfo -struct-text`）。結構樹共 233 個標題：第一個是封面標題 `DEXMART CANopen 說明`（不在任何 Markdown），其餘 232 個；本版 29 個 Markdown 的 `## ` 行共 232 行，逐行比對（去除空白）內容與順序完全相同，沒有多也沒有少。-p4 有 276 行 `##`（232 − 26 本版新增的標題 + 70 本版改成一般行的 `##` 行，含 `## 特點：`）。
- 每一處也都渲染 PDF 頁面確認：標題是編號的灰色小字或粗體大字（例如 `17.2.3.1  1. Position Encoder Resolution (608Fh)`），被改成一般行的是粗體標籤、圖說、虛線框內文字或說明句，沒有編號。
- 候選（全部 29 檔）：Markdown 中所有行首為 `^\d+(\.\d+)+` 的非標題行（26 行，其中 `17.1.4.2` 與後面一句話併在同一行）、所有非編號的 `##` 行（70 行，含 `## 特點：`），以及 PDF 文字層中所有行首為編號、但 Markdown 沒有 `##` 的行；反向也核對：Markdown 每個編號 `##` 行在 PDF 都有同編號、同文字的行。

## 修正紀錄

表格的 `|` 在「修改前」「修改後」欄寫成 `¦`。「PDF 頁」都已渲染確認。

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| p5-1 | 23-17-6-home-mode-hm.md | 185 | `## 特點：` | `特點：` | 134 | 審核 🟡-1：PDF 第 134 頁（已渲染）`特點：` 與其下四點（不需運動、不需要在 Operation Enabled 狀態、歸原完成後 Position actual value = Home offset、適用於絕對編碼器或手動對位）是 17.6.5.10 標題下的虛線框內文字，不是標題（結構樹也不是 H）。改為一般行，內容留在 `## 17.6.5.9` 與 `## 17.6.5.10` 這兩個相連標題形成的章節（見 p5-8；ingest 把中間沒有內文的連續標題合成一個章節，title 為 `17.6.5.9 Method 37… > 17.6.5.10 Method 35…`），使「不需要在 Operation Enabled」帶著 Method 37／35 一起切塊 |
| p5-2 | 09-9-dev-od.md | 76、171 | `9.2.2.1 當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時 , PDO Mapping 如下`、`9.2.2.2 當參數 09-26 CANOpen PDO Mapping 選擇 = 1 時 , PDO Mapping 如下`（一般行） | `## 9.2.2.1 當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時, PDO Mapping 如下` `## 9.2.2.2 當參數 09-26 CANOpen PDO Mapping 選擇 = 1 時, PDO Mapping 如下` | 42、45 | 審核 🟡-2：PDF 第 42、45 頁（已渲染）`9.2.2.1`、`9.2.2.2` 是有編號的第 4 層標題（H4，與 9.2.2 同樣的標題樣式），兩組 PDO mapping 表分屬這兩個小節。標題文字依 PDF 文字層寫成（`時, PDO`，PDF 文字層逗號前沒有空格；原轉檔多一個空格） |
| p5-3 | 13-13-bvp-od.md | 64、141 | `13.2.2.1  The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 0`、`13.2.2.2  The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 1`（一般行） | `## 13.2.2.1 The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 0` `## 13.2.2.2 The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 1` | 68、71 | 同 p5-2：PDF 第 68、71 頁（已渲染）為編號標題 13.2.2.1、13.2.2.2（H4） |
| p5-4 | 14-14-omsx-od.md | 64、141 | `14.2.2.1 當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時 , PDO Mapping 如下`、`14.2.2.2 當參數 09-26 CANOpen PDO Mapping 選擇 = 1 時 , PDO Mapping 如下`（一般行） | `## 14.2.2.1 當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時, PDO Mapping 如下` `## 14.2.2.2 當參數 09-26 CANOpen PDO Mapping 選擇 = 1 時, PDO Mapping 如下` | 81、84 | 同 p5-2：PDF 第 81、84 頁（已渲染）為編號標題 14.2.2.1、14.2.2.2（H4）。M0X（12 章）的 PDF 沒有 12.2.2.x 小節，故 `12-12-m0x-od.md` 不需要這類標題 |
| p5-5 | 18-17-1-1-cia-402.md | 108、150、152 | `17.1.4.1  6040h - Controlword ( 控制字 )`（一般行）；`17.1.4.2  6041h - Statusword ( 狀態字 ) 狀態字用於提供 PDS FSA 的狀態。位元 0-6 和 9-10 用於指示所支援的運作模式。`（標題與內文併成一行） | `## 17.1.4.1  6040h - Controlword ( 控制字 )` `## 17.1.4.2  6041h - Statusword ( 狀態字 )` `狀態字用於提供 PDS FSA 的狀態。位元 0-6 和 9-10 用於指示所支援的運作模式。` | 107 | PDF 第 107 頁（已渲染）17.1.4.1、17.1.4.2 是編號標題（H4）；17.1.4.2 的說明句在標題下一行，是內文，不屬標題文字，所以拆成標題一行、內文一行（行內文字不變） |
| p5-6 | 19-17-2-factor-group.md | 4、10、18、20、30、46、64、80、93、120 | `17.2.1 1. 概述`、`17.2.2.1 為什麼需要 Factor Group?`、`17.2.2.2 基本轉換公式`、`17.2.2.2.1 位置單位轉換`、`17.2.3.1  1. Position Encoder Resolution (608Fh)`、`17.2.3.2  2. Gear Ratio (6091h)`、`17.2.3.3  3. Feed Constant (6092h)`、`17.2.3.4 4. Velocity Factor (6096h)`、`17.2.4.1 範例 : 線性平台配置`、`17.2.5.1 Q1: 為什麼需要分開設定 Position 和 Velocity Encoder Resolution?`（皆為一般行） | `## 17.2.1 1. 概述` `## 17.2.2.1 為什麼需要 Factor Group?` `## 17.2.2.2 基本轉換公式` `## 17.2.2.2.1 位置單位轉換` `## 17.2.3.1  1. Position Encoder Resolution (608Fh)` `## 17.2.3.2  2. Gear Ratio (6091h)` `## 17.2.3.3  3. Feed Constant (6092h)` `## 17.2.3.4 4. Velocity Factor (6096h)` `## 17.2.4.1 範例 : 線性平台配置` `## 17.2.5.1 Q1: 為什麼需要分開設定 Position 和 Velocity Encoder Resolution?` | 109、110、111 | PDF 第 109–111 頁（已渲染）這些都是編號標題（17.2.1 為 H3，其餘 H4／H5；同一頁的 17.2.2、17.2.2.2.2、17.2.3 等已是 `##`）。17.2.1 也在目錄（PDF 第 3 頁）；其餘不在目錄（目錄只到第 3 層）。標題文字不變 |
| p5-7 | 22-17-5-position-control-function.md | 32 | `17.5.2.1 位置控制與監控物件`（一般行） | `## 17.5.2.1 位置控制與監控物件` | 123 | PDF 第 123 頁（已渲染）編號標題 17.5.2.1（H4）；其下是 6063h–60FCh 物件表 |
| p5-8 | 23-17-6-home-mode-hm.md | 13、28、183、197、206、212 | `17.6.1.1 為何需要 Homing？`、`17.6.2.1 依訊號源分類`、`17.6.5.10 Method 35: 基於相容性需求，目前採用與 Method 37 相同的實作方式。`、`17.6.6.1 核心物件`、`17.6.6.2 支援方法查詢`、`17.6.6.3 數位輸入物件（用於開關檢測）`（皆為一般行） | `## 17.6.1.1 為何需要 Homing？` `## 17.6.2.1 依訊號源分類` `## 17.6.5.10 Method 35: 基於相容性需求，目前採用與 Method 37 相同的實作方式。` `## 17.6.6.1 核心物件` `## 17.6.6.2 支援方法查詢` `## 17.6.6.3 數位輸入物件（用於開關檢測）` | 124、134 | PDF 第 124、134 頁（已渲染）都是編號標題（H4）。17.6.5.10 是與 17.6.5.9 同層的標題，標題文字本身就是一句話（含「與 Method 37 相同」），PDF 原文如此，未改；它與 17.6.5.9 之間沒有內文，ingest 合成一個章節，`特點：` 框（p5-1）落在這個章節 |
| p5-9 | 24-17-7-profile-velocity-mode-pv.md | 66 | `17.7.8.1 核心控制物件`（一般行） | `## 17.7.8.1 核心控制物件` | 137 | PDF 第 137 頁（已渲染）編號標題 17.7.8.1（H4） |
| p5-10 | 02-2-can-bus.md | 6、12、19、28 | `## CAN Bus的硬體線路如下：`、`## Base CAN data frame format`、`## Extended CAN data frame format`、`## 簡化如下：` | `CAN Bus的硬體線路如下：` `Base CAN data frame format` `Extended CAN data frame format` `簡化如下：` | 7、8 | PDF 第 7、8 頁（已渲染）是說明句與圖表名稱（無編號，結構樹不是 H）；改為一般行，位元圖表格與其說明留在 `## 2 CAN BUS 簡介` 章節 |
| p5-11 | 03-3-pre-defined-can-ids.md | 8 | `## 底下為 Pre-defined CAN-IDs：` | `底下為 Pre-defined CAN-IDs：` | 9 | PDF 第 9 頁（已渲染）是表格前的說明句（粗體字，無編號） |
| p5-12 | 04-4-sdo-service-data-object.md | 185、402 | `## SDO Upload segment 通訊格式如下：`、`## 步驟如下：` | `SDO Upload segment 通訊格式如下：` `步驟如下：` | 14、20 | PDF 第 14、20 頁（已渲染）是表格前的說明句（無編號）；第 20 頁 `步驟如下：` 原本接在 `## 4.5 SDO 讀取 FWVersion` 之後，兩行被 ingest 併成一個標題，現在 4.5 只剩自己的標題 |
| p5-13 | 06-6-emcy-emergency-object.md | 19、23、42、48、94 | `## 狀態圖如下：`、`## EMCY 封包如下：`、`## 其中 EMCY Object Data 如下：`、`## 其中 EMCY Error Code 如下：`、`## Error Register 如下：` | `狀態圖如下：` `EMCY 封包如下：` `其中 EMCY Object Data 如下：` `其中 EMCY Error Code 如下：` `Error Register 如下：` | 29、30、31 | PDF 第 29–31 頁（已渲染）是圖或表格前的說明句（無編號），表格與圖都屬 `## 6 EMCY ( Emergency Object )` |
| p5-14 | 09-9-dev-od.md | 4 | `## CANopen Object Dictionary of DEV drives.` | `CANopen Object Dictionary of DEV drives.` | 39 | PDF 第 39 頁（已渲染）是 `9 DEV OD` 標題下藍框內的一句話與連結清單，不是標題 |
| p5-15 | 10-10-dev-canbus.md | 23、58、73、82、108、123、132、149、158、174、183、199 | `## 從站回應如下：`（23、73、123、149、174、199）、`## 需要確認參數`（58、82、108、132、158、183） | `從站回應如下：` `需要確認參數` | 52–56 | PDF 第 52–56 頁（已渲染）`從站回應如下：` 是說明句，`需要確認參數` 是藍框內的文字與兩、三項參數清單（無編號）。原本每個 10.x 範例被這些假標題切成數段，參數前提（`參數 01-11 = 2`、`參數 09-26 = 0`）離開了 `10.3`～`10.8` 標題；改為一般行後留在各自的 10.x 章節。（沿用紀錄 `CONVERSION_LOG-ch10-16.md` 說「10 章 `## 從站回應如下：`、`## 需要確認參數` 保留為標題」不再成立，見「已被取代的舊紀錄」） |
| p5-16 | 12-12-m0x-od.md | 4 | `## CANopen Object Dictionary of M0X drives.` | `CANopen Object Dictionary of M0X drives.` | 58 | 同 p5-14（PDF 第 58 頁，已渲染） |
| p5-17 | 13-13-bvp-od.md | 4 | `## CANopen Object Dictionary of BVP drives.` | `CANopen Object Dictionary of BVP drives.` | 65 | 同 p5-14（PDF 第 65 頁，已渲染） |
| p5-18 | 14-14-omsx-od.md | 4 | `## CANopen Object Dictionary of OMSX drives.` | `CANopen Object Dictionary of OMSX drives.` | 78 | 同 p5-14（PDF 第 78 頁，已渲染） |
| p5-20 | 18-17-1-1-cia-402.md | 6、20、35、45、82、93、112、118、130、143、154、162、179、192 | `## 主要特點:`、`## 主要狀態說明 :`、`## 各狀態功能支援 :`、`## 狀態轉換路徑與動作 :`、`## 核心控制物件:`、`## 支援的運作模式包括 :`、`## 控制字位元定義 :`、`## 位元說明 :`（118、162）、`## 命令編碼表 :`、`## 註 :`、`## 狀態字位元定義 :`、`## 狀態編碼表 :`、`## 重要說明 :` | `主要特點:` `主要狀態說明 :` `各狀態功能支援 :` `狀態轉換路徑與動作 :` `核心控制物件:` `支援的運作模式包括 :` `控制字位元定義 :` `位元說明 :` `命令編碼表 :` `註 :` `狀態字位元定義 :` `狀態編碼表 :` `重要說明 :` | 104–108 | PDF 第 104–108 頁（已渲染）這些是粗體標籤（無編號、結構樹不是 H），其下是清單或表格；改為一般行後，17.1.x 的內容不再被切成一段一段。154 行的 `狀態字位元定義 :` 是 p5-5 拆行後的新行號 |
| p5-21 | 19-17-2-factor-group.md | 32、48、57、59、66、71、73、82、95、102、138、144 | `## 編碼器解析度`、`## 齒輪比`、`## Gear Ratio = Motor shaft revolutions / Driving shaft revolutions`、`## 範例: 5:1 減速機`、`## 進給常數`、`## 計算公式 :`、`## Feed Constant = Feed / Driving shaft revolutions`、`## 速度因子`、`## 系統規格:`、`## 設定:`、`## 1. 確認機械規格`、`## 2. 計算 Factor 參數` | `編碼器解析度` `齒輪比` `Gear Ratio = Motor shaft revolutions / Driving shaft revolutions` `範例: 5:1 減速機` `進給常數` `計算公式 :` `Feed Constant = Feed / Driving shaft revolutions` `速度因子` `系統規格:` `設定:` `1. 確認機械規格` `2. 計算 Factor 參數` | 109–111 | PDF 第 109–111 頁（已渲染）：前 10 行是編號標題（17.2.3.1 等）下的粗體標籤、藍框內公式或粗體小標；`1. 確認機械規格`、`2. 計算 Factor 參數` 是 17.2.6 下的粗體編號清單第 1、2 項（第 3、4 項本來就是一般行）。`1.`、`2.` 保留，PDF 原文即有此編號 |
| p5-22 | 20-17-3-profile-position-mode-pp.md | 84、97 | `## 操作流程：`（兩處） | `操作流程：` | 116 | PDF 第 116 頁（已渲染）是 17.3.8.1、17.3.8.2 兩個虛線框內的第一行字（框內有特點、應用、操作流程），不是標題；兩個框都留在各自的 17.3.8.x 標題下 |
| p5-23 | 22-17-5-position-control-function.md | 10、16、22 | `## Position control function`、`## Following error (functional overview)`、`## Position reached (functional overview)` | `Position control function` `Following error (functional overview)` `Position reached (functional overview)` | 122 | PDF 第 122 頁（已渲染）是三張功能方塊圖的粗體圖名（無編號，結構樹不是 H） |
| p5-24 | 23-17-6-home-mode-hm.md | 21、68、80 | `## 對於絕對型編碼器（多圈）：`、`## 動作流程：`（兩處） | `對於絕對型編碼器（多圈）：` `動作流程：` | 124、125、126 | PDF 第 124 頁 `對於絕對型編碼器（多圈）：` 是 17.6.1.1 下的說明句；第 125、126 頁 `動作流程：` 是 Method 1、Method 2 標題下虛線框內的第一行（已渲染）。原本框內步驟與 `17.6.1.1`、`17.6.5.1`、`17.6.5.2` 被切開 |
| p5-25 | 25-17-8-cyclic-synchronous-velocity-mode-cs.md | 8 | `## 與 PV Mode 的主要差異:` | `與 PV Mode 的主要差異:` | 138 | PDF 第 138 頁（已渲染）是 17.8.1 下的一句話與兩項清單，無編號、結構樹不是 H |
| p5-26 | 27-17-10-cyclic-synchronous-torque-mode-cst.md | 8、110 | `## 與其他扭矩模式的主要差異 :`、`## Torque Limitation Option Code (60CAh) 詳細說明` | `與其他扭矩模式的主要差異 :` `Torque Limitation Option Code (60CAh) 詳細說明` | 144、148 | PDF 第 144、148 頁（已渲染）是粗體句子／表名（無編號、結構樹不是 H） |
| p5-27 | 07-7-network-management-nmt.md | 40、41 | `6. (9), (10) and (11) NMT switch to Application reset`、`7. (12), (13) and (14) NMT switch to Communication reset` | `- (9), (10) and (11) NMT switch to Application reset` `- (12), (13) and (14) NMT switch to Communication reset` | 33 | 審核 🟢-3：PDF 第 33 頁（已渲染）狀態轉換清單是 (1)–(15) 十五行，沒有 `6.`、`7.` 編號（也沒有項目符號）；轉檔把中間兩行寫成有序清單。改成與同清單其他 13 行一致的 `- ` 開頭，PDF 自己的 `(1)`–`(15)` 標籤不動 |
| p5-28 | 04-4-sdo-service-data-object.md | 149 | `¦ 回應 Data 0 描述 ¦ 回應 Data 0 描述 ¦ 備註 ¦` | `¦ 回應 Data 0 ¦ 描述 ¦ 備註 ¦` | 13 | 審核 🟢-4：PDF 第 13 頁（已渲染）表頭三欄為 `回應 Data 0`、`描述`、`備註`；轉檔把前兩欄併成 `回應 Data 0 描述` 並重複。資料列（4Fh、4Bh、47h、43h、41h、80h）不變，備註 `正常回應` 依決定 26 已在跨列各列重複 |
| p5-29 | 04-4-sdo-service-data-object.md | 355–357 | `¦ 0602 0000h ¦ Object does not exist in the object dictionary. ¦`（表頭列）後接分隔線，無 `Abort code ¦ Description` | `¦ Abort code ¦ Description ¦` `¦ 0602 0000h ¦ Object does not exist in the object dictionary. ¦` | 18、19 | 審核 🟢-5：Abort code 表從第 18 頁延續到第 19 頁，第 19 頁（已渲染）以 `0602 0000h` 列開頭，PDF 該頁沒有重複表頭；轉檔把這一列當成延續表的表頭。依決定 26 的做法為跨頁延續的表補上第 18 頁表自己的表頭（第 18 頁 `Abort code`／`Description`），`0602 0000h` 回到資料列。表頭是從第 18 頁複製的，不是第 19 頁印出的文字 |
| p5-30 | 24-17-7-profile-velocity-mode-pv.md | 52 | `¦ 8 ¦ Halt ¦ 0：執行或繼續運動 ¦` 加一列 `¦ ¦ ¦ 1：根據 halt option code 停止軸 ¦` | `¦ 8 ¦ Halt ¦ 0：執行或繼續運動 1：根據 halt option code 停止軸 ¦` | 136 | 審核 🟢-8：PDF 第 136 頁（已渲染）17.7.6 Controlword 表 Bit 8 是單一列，「功能說明」格內兩行（0／1）；Markdown 拆成兩列、續列 Bit／名稱留空。併回同一列，同 -p3 的 p3-4 |
| p5-31 | 25-17-8-cyclic-synchronous-velocity-mode-cs.md | 68 | 同 p5-30 的兩列 | `¦ 8 ¦ Halt ¦ 0：執行或繼續運動 1：根據 halt option code 停止軸 ¦` | 140 | PDF 第 140 頁（已渲染）17.8.6 Controlword 表 Bit 8，同 p5-30 |
| p5-32 | 26-17-9-profile-torque-mode-pt.md | 44 | 同 p5-30 的兩列 | `¦ 8 ¦ Halt ¦ 0：執行或繼續運動 1：根據 halt option code 停止軸 ¦` | 143 | PDF 第 143 頁（已渲染）17.9.6 Controlword 表 Bit 8，同 p5-30 |
| p5-33 | 27-17-10-cyclic-synchronous-torque-mode-cst.md | 65 | 同 p5-30 的兩列（欄名 `說明`） | `¦ 8 ¦ Halt ¦ 0：執行或繼續運動 1：根據 halt option code 停止軸 ¦` | 146 | PDF 第 146 頁（已渲染）17.10.5 Controlword 表 Bit 8，同 p5-30 |

16 章的 4 行「當參數 09-26 CANOpen PDO Mapping 選擇 = 0／= 1 時 , PDO Mapping 如下」（第 28、105、184、263 行，PDF p93、96、98、101）保留為 `## ` 標題，不改（原 p5-19 撤回，列號空出）。PDF 標題樹沒有這 4 行（是粗體句），但它們是後面整組 mapping 表的適用條件；改成一般文字會讓 16.1 的 = 0 與 = 1 兩組表落在同一節、切塊後失去條件，正是稽核 🟡-2 的同類錯誤。因此本版 `## ` 行數為 232＋4＝236，多出的 4 行就是這 4 行（主 session 決定，2026-10-22，MILESTONES P1 第 42 項）。

## 已被取代的舊紀錄

沿用紀錄中，修改後文字不再出現在 Markdown 的表格列：無（QC 第 8 節 0 筆）。下面兩項是沿用紀錄的敘述句（不是表格列），與本版不再相符：

- CONVERSION_LOG-ch10-16.md 敘述（非表格列）：「conv2 修正的沿用情形」第 3 點說 10 章 `## 從站回應如下：`、`## 需要確認參數` 保留為標題；本版 p5-15 已改為一般行（PDF 第 52–56 頁這些不是標題）。
- CONVERSION_LOG-ch17.md 敘述（非表格列）：「採用的 docling-new 變更」一節的 `19:59 ## 範例: 5:1 減速機` 以標題形式列出；本版 p5-21 已改為一般行（`範例: 5:1 減速機`，PDF 第 110 頁是粗體小標，不是標題）。
