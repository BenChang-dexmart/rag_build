# 轉檔修正紀錄：第 01–09 章（DEXMART CANopen 說明-v8-20260115.pdf，第 6–52 頁）

- 日期：2026-10-20
- 依據：操作員決定 20–28 與 P1 第 10 項；以原始 PDF 為準，只修正轉檔錯誤，PDF 原文錯誤不改；合併儲存格在每個跨列重複完整內容（決定 26）。
- 方法：本目錄（`-p1`）由 docling 2.140.0 重新轉檔後，以 `git merge-file --diff3` 三方合併產生：ours = `../v8-20260115-conv2/`（人工核對過的修正）、base = `../v8-20260115/`（conv2 的修正基底）、theirs = 新 docling 文字。合併前新文字先比照舊基底正規化（移除頁首 `## DEXMART CANopen 說明`、`<!-- image -->` 改寫為 `[圖]`）。新文字與舊基底相同處，conv2 修正直接帶入；只有 docling 改變處採用新文字；兩邊都改處留下衝突標記，本次逐一對 PDF 解決。
- 涵蓋檔案：`01-1-rev-history.md` 到 `09-9-dev-od.md`。有衝突的檔案：`04`（21 個）、`05`（7 個）、`06`（1 個）、`09`（12 個），共 41 個衝突，全部取 conv2 側。
- 每個檔案第一行的 source header 都沒有改。
- 表格儲存格內的 `|` 寫成 `¦`。
- 「新行號」指本次修正後檔案的行號；「合併行號」指三方合併後、解決衝突前的檔案行號。

## 修正與衝突解決清單

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| 1 | 04-4-sdo-service-data-object.md | 43–68 | 合併行號 43–134 的 7 個衝突：Download initiate 欄位說明（ccs／scs／n／e／s／m／d／x）。docling-new 側文字相同，但 0／1 子項沒有清單符號，且因 hunk 錯位，各衝突兩側的段落對不上（例如 conv2 側為 `- 0：封包內…`，docling-new 側為 `m：Multiplexer…`） | 全部取 conv2 側（conv2 #1 的清單格式）。兩側內容都符合 PDF，依規則保留 conv2 措辭；混用兩側會造成重複或遺漏 | 11–12 | 衝突解決（取 conv2） |
| 2 | 04-4-sdo-service-data-object.md | 72–77 | `¦ 2Fh ¦ … ¦ 是否成功寫入可以看回應封包的Data 0 ¦`、`¦ 2Bh ¦ … ¦ 寫入成功：Data 0 = 60h ¦`、`¦ 27h ¦ … ¦ 寫入失敗：Data 0 = 80h ¦`、`¦ 23h ¦ … ¦ ( 請參考 Abort SDO transfer protocol ) ¦`（備註被拆到各列；QC 檢查 6 標出 23h 列） | 四列的備註都改為完整內容「是否成功寫入可以看回應封包的Data 0 寫入成功：Data 0 = 60h 寫入失敗：Data 0 = 80h ( 請參考 Abort SDO transfer protocol )」 | 12 | 欄位錯位（以 200 dpi 看圖確認：備註欄在 2Fh 與 2Bh 之間沒有橫線，四行文字同屬一個跨 2Fh–23h 四列的合併儲存格，依決定 26 重複；conv2 未修，舊基底同樣錯） |
| 3 | 04-4-sdo-service-data-object.md | 79–98 | 合併行號 136–189 的 2 個衝突：寫入範例。docling-new 側又把說明句拆進 frame 表格（`03-01 2Bh`、`3003h，Sub-Index 01h` 等），並有一列重複的「從站回應如下：」 | 取 conv2 側（conv2 #2：說明句、601h frame、從站回應、581h frame） | 12 | 衝突解決（取 conv2；docling-new 側欄位錯位） |
| 4 | 04-4-sdo-service-data-object.md | 118–147 | 合併行號 216–317 的 9 個衝突：Upload initiate 欄位說明。docling-new 側文字相同但無清單符號，且 hunk 錯位 | 全部取 conv2 側（conv2 #3） | 13 | 衝突解決（取 conv2） |
| 5 | 04-4-sdo-service-data-object.md | 225–296 | 合併行號 319–388、466–591 的 2 個衝突：讀序號的分段上傳範例。docling-new 側又合成 11 欄大表，說明句在每欄重複，並有殘缺句 `ID¦0，表示還有資料需要回傳，因此繼續使用RTR`、`0，n=¦11，表示資料已全部傳回…` | 取 conv2 側（conv2 #4：7 張 frame 表，說明句在表間，byte 值不變） | 14–15 | 衝突解決（取 conv2；docling-new 側欄位錯位／重複） |
| 6 | 04-4-sdo-service-data-object.md | 333–335 | 合併行號 631–639 的衝突，加上衝突前一行非衝突的 docling-new 文字 `m：Multiplexer ( 多功器 )，前兩個Byte為 Index …`；取 conv2 側後 m 行出現兩次 | 取 conv2 側（m、x 分兩行，conv2 #5），並刪除衝突前重複的 docling-new m 行 | 18 | 衝突解決（取 conv2）＋刪除合併造成的重複行 |
| 7 | 05-5-pdo-process-data-object.md | 26–34 | 合併行號 26–100 的衝突：通訊參數表。docling-new 側 Index 清單又拆到各列，`03h 04h ¦ Inhibit time Reserved` 併成一列 | 取 conv2 側（conv2 #7：Index 合併儲存格每列重複，03h／04h 分列） | 22 | 衝突解決（取 conv2） |
| 8 | 05-5-pdo-process-data-object.md | 35–62 | 合併行號 104–182 的 2 個衝突：Transmission type、Inhibit time、Event time、SYNC start value 定義。docling-new 側文字相同但無清單符號 | 取 conv2 側（conv2 #8） | 22–23 | 衝突解決（取 conv2） |
| 9 | 05-5-pdo-process-data-object.md | 64–66 | 取 conv2 側後，`## 5.2 一、TPDO` 與 `Transmission type 可以設定為` 兩行消失（只在 docling-new 側的衝突尾端；conv2 側對應文字在衝突外，已被新文字取代） | 在「…第一個 SYNC 封包。」之後補回「## 5.2 一、TPDO」「Transmission type 可以設定為」 | 23 | 合併造成的遺漏 |
| 10 | 05-5-pdo-process-data-object.md | 155–176 | 合併行號 271–358 的 4 個衝突：PDO Mapping 參數表、第 28 頁表格續頁假標題 `## Index`、Number of entries 與 Bit 欄說明。docling-new 側 Index 清單又拆到各列，假標題 `## Index` 與 `Sub-Index Description Data Type` 再次出現，Bit 說明無清單符號 | 取 conv2 側（conv2 #10、#11、#12） | 27–28 | 衝突解決（取 conv2） |
| 11 | 06-6-emcy-emergency-object.md | 28–40 | 合併行號 30–48 的衝突：第 30 頁 `[圖]`。docling-new 側只有 `[圖]` | 取 conv2 側（conv2 #13：圖中文字） | 30 | 衝突解決（取 conv2；docling-new 側遺漏圖中文字） |
| 12 | 09-9-dev-od.md | 49–355 | 合併行號 49–811 的 12 個衝突：PDO Setting 與 9.2.2–9.4 各表。docling-new 側 Index／Description 又拆開或留空（例如 `1400h 1401h` 只在 00h 列、`¦¦Mapping¦01h¦`），數值欄併格（例如 `unsigned3230510310h`），跨頁列又拆開 | 全部取 conv2 側（conv2 #15、#16、#17）。數值逐一比對，conv2 側與 PDF 一致 | 40–52 | 衝突解決（取 conv2；docling-new 側欄位錯位） |

### 衝突以外的差異（conv2 與 p1 逐行 diff）

- `01`、`02`、`03`、`07`、`08`：conv2 這幾章沒有修正（等於舊基底）；p1 採用新 docling 文字。差異只有空白（例如 `CAN Bus 的` → `CAN Bus的`、`Reserved 保留` → `Reserved保留`）與換行合併：02 的「詳細內容請參考：成大資工 Wiki - CAN」合為一行連結；07 §7.4 的 `ID ：`／`000h`、`Data`／`：資料為 2 個 Byte`、`Byte0`／`：命令`、`Byte1`／`： Node-ID` 合為「ID：000h」「Data：資料為2個Byte」「- Byte0：命令」「- Byte1：Node-ID」。逐一對 PDF 第 7、9–10、32–35、36–39 頁，文字與 PDF 一致，未修改。
- `04`：衝突外的新文字把 Upload segment 欄位說明（`scs：`／`Server command…`、`t：`／`Toggle bit`、`c`／`：用來指示…`、`Seg-data`／`：單次最多…`）與「底下是從站 Abort SDO 通訊格式：」合回一行，與 PDF 第 14、18 頁一致，保留。
- `05`：衝突外的新文字把 TPDO Transmission type 清單（`00h：`／`Acyclic synchronous…` 等）、「PDO 內容會依照 Event timer 之設定來更新以及傳送。」、RPDO「Synchronous 同步：00 ~ F0h」「Asynchronous 異步：FEh ~ FFh」合回一行，與 PDF 第 23、26 頁一致，保留。
- `06`、`09`：解決衝突後與 conv2 只差空白。
- 其餘差異只有空白與表格欄寬。

## conv2 修正帶入情形

- conv2 log（`../v8-20260115-conv2/CONVERSION_LOG-ch01-09.md`）#1–#17 全部存在於 p1：
  - 直接帶入（新文字等於舊基底，無衝突）：#6（abort 範例拆表與兩行結論，04 第 380–397 行）、#14（EMCY 9 欄 Byte 表，06 第 44–46 行）、#9（§5.3.2 補句，05 第 147 行），以及 #4、#16 的部分段落。
  - 經衝突解決取 conv2 側帶入：#1、#2、#3、#4、#5、#7、#8、#10、#11、#12、#13、#15、#16、#17。
- 沒有 conv2 修正未帶入。
- 新增一項 conv2 沒有的修正：本表 #2（04 Data 0 整理表的合併備註）。

## QC 剩餘項目

QC 指令：`python3 qc.py "tech file/DEXMART CANopen 說明-v8-20260115.pdf" sources/canopen/v8-20260115-p1/[0-9]*.md`（本章範圍以外的項目由其他章節負責）。檢查 2（PDF 有、Markdown 沒有的片段）：0 項。

| 檢查 | 檔案:行 | 標記內容 | 判斷 |
|---|---|---|---|
| 1 | 02-2-can-bus.md | `91914534` | 誤報：連結網址（Confluence page id）中的數字，不在 PDF 文字層 |
| 1 | 06-6-emcy-emergency-object.md | `0080h`、`8` | 誤報：conv2 #13 刻意補上的第 30 頁圖中文字（CAN-ID = 0080h + Node-ID、DLC = 8），圖中文字不在文字層 |
| 3 | 06-6-emcy-emergency-object.md | 度據數長 | 誤報：同上，圖中文字「數據長度為8」 |
| 3 | 01、02、03、08、09 | 圖 | 誤報：正規化產生的 `[圖]` 佔位符 |
| 6 | 04-4-sdo-service-data-object.md:376 | `0800 0024h` | 誤報：PDF 原文描述欄就重複了代碼（見下方疑點），不是欄位錯位 |
| 6 | 09-9-dev-od.md:38 | `04h`（1010h 00h 列） | 誤報：備註「表示最大可支援的 Sub- Index」在 PDF 換行，列內容分在兩行 |
| 6 | 09-9-dev-od.md:53、60 | `02h / unsigned8 / FEh` | 誤報：02h 列備註含 conv2 #15 併入的 09-28／09-27 對照表，在 PDF 上跨很多行，列內容因而分在不同行；數值與 PDF 第 41、42 頁一致 |
| 6 | 09-9-dev-od.md:55、62 | `Read Only`（04h 列） | 誤報：同上，Index 合併儲存格在 PDF 的其他行 |
| 6 | 09-9-dev-od.md:191、192 | `305C0108h`、`305C0210h` | 誤報：`305C0108h`、`305C0210h` 在第 46 頁也出現在 1603h 的 03h／04h 列，檢查 6 可能對到錯的 PDF 行；本列（1601h 01h／02h）數值與 PDF 第 46 頁頂端一致 |
| 6 | 09-9-dev-od.md:222 | `1603h`（08h 列） | 誤報：該列在 PDF 第 47 頁頂端，1603h 在第 46 頁（跨頁列） |
| 6 | 09-9-dev-od.md:287 | `3005h`（01h ~ 20h 列） | 誤報：跨頁列，3005h 在第 48 頁底、01h ~ 20h 列在第 49 頁頂 |
| 6 | 09-9-dev-od.md:316 | `3042h`（01h ~ 20h 列） | 誤報：跨頁列，3042h 在第 49 頁底、01h ~ 20h 列在第 50 頁頂 |

## PDF 原文疑點（未修改）

沿用 conv2 log 的疑點，本次未發現新的 PDF 原文錯誤。

| 項目 | 檔案 / 位置 | 內容 | PDF 頁 |
|---|---|---|---|
| E2 | 04 abort 範例回應 | `80 00 32 21 …`：index byte 應 echo 請求的 `00 30` | 20 |
| E3 | 04 §4.5 Step 1 | `41 0A 10 1C 00 …`：size 應在 Byte4 | 20 |
| E4 | 04 §4.5 結論 | `FW Version = M01VDU1_V0301b 2025090910Test`：與四段 ASCII 實際組成不符 | 20 |
| 0.1us | 09 RPDO 03h | `InhibitTime( 單位:0.1us )`；同表 TPDO 與 §5.1 都寫 0.1ms，需操作員確認 | 41 |
| unsigne16 | 09 多處 | Data Type 拼字錯誤，PDF 原文如此 | 40–42 |
| 0800 0024h 重複 | 04 abort code 表 | 「0800 0024h No data available」描述欄重複了代碼 | 19 |
| 簡體字 | 08 等 | 例如「用于」「系统」「参數」，PDF 原文如此 | 36–42 |

## 待人工決定

- 04 的 SDO frame 表（ID／RTR／DLC 在 PDF 是跨 2–3 列的合併儲存格，Markdown 續列留空）：conv2 與 p1 都沒有依決定 26 在續列重複。本次未改，因為 conv2 已核准的寫法如此，且影響本章十多張表；是否要套用決定 26 請操作員決定。
