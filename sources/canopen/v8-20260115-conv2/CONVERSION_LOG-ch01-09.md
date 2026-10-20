# 轉檔修正紀錄：第 01–09 章（DEXMART CANopen 說明-v8-20260115.pdf，第 6–52 頁）

- 日期：2026-10-20
- 依據：操作員決定（2026-10-20），以原始 PDF 為準；只修正轉檔錯誤，PDF 原文錯誤不改。
- 原檔：`../v8-20260115/`；修正檔：本目錄。
- 修改的檔案：`04-sdo.md`、`05-pdo.md`、`06-emcy.md`、`09-dev-od.md`。
- 未修改的檔案：`01`、`02`、`03`、`07`、`08`。#15（07 的編號）屬純格式問題，依指示略過。
- 每個檔案第一行的 source header 都沒有改。
- 新增文字都取自 PDF 原文（以 pdftotext 抽出的頁面文字為準）。依 PDF 改寫的行，標點改為 PDF 原樣的全形「，」「：」，前後不加空格。
- 下表的「新行號」指修正後檔案的行號。

## 修正清單

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| 1 | 04-sdo.md | 44–69 | scs／n／e／s／m／d／x 的標籤和說明被拆成不同行，順序也錯，例如 `scs ：`、`n`、`Server command specified…`、`：只有 e = 1…` | 依 PDF 順序合併成「標籤：說明」，0／1 的子項改為清單 | 11–12 | 轉檔殘留（文字順序錯亂） |
| 2 | 04-sdo.md | 80–92 | 寫入範例的說明句被拆散塞進 frame 表格，例如 `03-01 2Bh`、`Sub-Index B8`、`01h ) 0B`、`設定為 3000 00h`；表中還夾著一列重複的「從站回應如下：」 | 先放說明句「ex：想要把 Node-ID = 1 的驅動器，參數 03-01 的 EEP 數值 ( Index = 3003h，Sub-Index = 01h ) 設定為 3000 ( 0BB8h )」，再接 601h frame（`2Bh 03h 30h 01h B8 0B 00h 00h`）、「從站回應如下：」、581h frame（`60h 03h 30h 01h 00h 00h 00h 00h`） | 12 | 欄位錯位／重複 |
| 3 | 04-sdo.md | 119–146 | Upload initiate 的欄位說明順序錯亂，例如 `Initiate upload request )` 出現在 `ccs` 前面；`( Byte 數` 的右括號 `)` 單獨落在段落尾端 | 依 PDF 順序重排；「e = 0，s = 1：d 包含回傳資料大小的資訊 ( Byte 數 )」恢復完整 | 13 | 轉檔殘留（文字順序錯亂） |
| 4 | 04-sdo.md | 249–308 | 讀序號的分段上傳範例被合成一張 11 欄大表，說明文字在每一欄重複一次；殘缺句子 `0 ID｜…因此繼續使用 RTR`、`0 ， n = 1｜…｜n = 5｜…7 -` | 依 PDF 版面拆成 7 張 frame 表，說明文字放在表與表之間。補回「c = 0，表示還有資料需要回傳，因此繼續使用 SDO Upload segment ( t = 0 )」「t = 0，n = 5，c = 1」「…只有 7 - 5 = 2 Bytes 為回傳資料」。所有 byte 值不變 | 14–15 | 欄位錯位／重複／遺漏 |
| 5 | 04-sdo.md | 350–352 | `m：…Sub-Index x ：沒有使用，數值為 0 。`（兩項併成一行） | 分成 m、x 兩行 | 18 | 轉檔殘留 |
| 6 | 04-sdo.md | 400–414 | abort 範例的請求和回應在同一張表，中間夾一列重複的「從站回應如下：」；缺少結論兩行 | 拆成兩張 frame 表；補上「cs = 4，表示中斷 SDO 傳輸」「中斷代碼 = 0602 0000h ( Object does not exist in the object dictionary )」 | 20 | 遺漏／重複 |
| 7 | 05-pdo.md | 27–35 | 通訊參數表：Index 清單被拆到各列；`03h 04h｜Inhibit time Reserved｜unsigned 16` 兩列被合成一列 | Index 在 PDF 是跨全部列的合併儲存格，依規則在每列重複完整內容；03h（Inhibit time, unsigned 16）與 04h（Reserved，Data Type 留空）分成兩列 | 22 | 欄位錯位（合併儲存格以重複呈現） |
| 8 | 05-pdo.md | 37–63 | Transmission type 等定義的標籤和說明被拆開；`FDh ：`、`FEh ：` 兩個標籤相鄰，說明另起兩行，容易配錯；「若此值不為 / 0 ，方有效」被斷開 | 依 PDF 合併成「標籤：說明」清單，例如「FDh：RTR asynchronous 遠程異步 ( 不支援 )」「FEh：Asynchronous 異步，製造商特定事件」 | 22–23 | 轉檔殘留（對應關係錯亂） |
| 9 | 05-pdo.md | 164–165 | §5.3.2 底下只有 `[圖]` | 在 `[圖]` 前補上「當 Transmission type 為 Asynchronous 異步時，收到 RPDO 封包，會馬上拿來使用」 | 27 | 遺漏 |
| 10 | 05-pdo.md | 172–182 | PDO Mapping 參數表：Index 清單被拆到各列，例如 `1A00h：TPDO1 1A01h：TPDO2` 落在 05h 列 | Index 是合併儲存格，在每列重複完整內容 | 27 | 欄位錯位（合併儲存格以重複呈現） |
| 11 | 05-pdo.md | 原 218–221（刪除） | `## Index`，加上一行 `Sub-Index Description Data Type` | 刪除。這是 PDF 第 28 頁頂端換頁後的空白表格續頁表頭，不是章節標題 | 28 | 轉檔殘留（假標題） |
| 12 | 05-pdo.md | 187–193 | `Number of entries ：` 與說明被拆開；`Index` 與 `Bit 16 ~ 31 ：` 錯位；`Bit 0 ~ 7 ：` 與 `Bit 數` 被拆開 | 「Number of entries：PDO Mapping 參數數量 ( Dexmart drive 最多只到 8 )」；「Bit 16 ~ 31：Index」「Bit 8 ~ 15：Sub-Index」「Bit 0 ~ 7：Bit 數 ( Dexmart drive 僅支援 8 或 16 Bits )」 | 28 | 欄位錯位 |
| 13 | 06-emcy.md | 31–41 | 只有 `[圖]` | 在第 30 頁的 `[圖]` 後逐字補上圖中文字：EMCY Object protocol／Producer／Consumer(s)／DLC = 8數據長度為8／EMCY Object Data／CAN-ID = 0080h  + Node-ID | 30 | 遺漏（只存在於圖中的文字） |
| 14 | 06-emcy.md | 45–47 | 表頭 `Byte｜0 1｜2｜3｜4 5 6｜7`，內容整欄錯位，看起來 M1 Alarm Code 在 Byte 4-6 | 改成 9 欄：Byte 0 = EMCY Error Code L、1 = EMCY Error Code H、2 = Error Register、3／4／5 = Reserved、6 = M1 Alarm Code、7 = M2 Alarm Code（已看圖確認） | 30 | 欄位錯位 |
| 15 | 09-dev-od.md | 50–65 | PDO Setting：Index 被拆成 `1400h 1401h`（00h 列）與 `1402h 1403h`（01h 列）；RPDO4 COB-ID 的 `20000500h + Node-ID` 落在跨頁後的空白列；09-28 對照表的「3 / 4 / 其他」跑到 03h 列；TPDO 02h 的 09-27 對照表落在空白列 | 合成一張表。Index（1400h–1403h、1800h–1803h）和 Description 是合併儲存格，在每列重複；`20000500h + Node-ID` 併回 01h 列的參考值；完整的 09-28 對照表放回 RPDO 02h 列備註，03h 列只留「InhibitTime( 單位 :0.1us ) RPDO 中無功能」；09-27 對照表併回 TPDO 02h 列備註。兩個換頁的 `[圖]` 移到表格後面 | 40–42 | 欄位錯位（跨頁列拆開） |
| 16 | 09-dev-od.md | 89–329、353–354 | 9.2.2 到 9.4 各表：同一物件跨頁或跨列時，續列的 Index／Description 是空的；Description 被拆成「RPDO2」與「Mapping」兩格；1A02h 的「TPDO3 Mapping」在下一頁 | Index 與 Description 是合併儲存格，依規則在該物件每列重複，Description 片段合併，例如「RPDO2 Mapping」「TPDO3 Mapping」。數值欄沒有改 | 42–51 | 欄位錯位（合併儲存格以重複呈現） |
| 17 | 09-dev-od.md | 297 | 300Ah 拆成兩列：第二列參考值為 `0022h 0026h 0027h`，備註為 `Reset 0027h = Configuration`，第一列備註截斷在「Com Error History」 | 合成一列：參考值「0000h 0022h 0026h 0027h」，備註「0000h = Alarm Reset 0022h = Alarm History Reset 0026h = Com Error History Reset 0027h = Configuration」 | 49 | 欄位錯位 |

## PDF 原文疑點（未修改）

| 項目 | 檔案 / 位置 | 內容 | PDF 頁 |
|---|---|---|---|
| E2 | 04-sdo.md abort 範例回應 | `80 00 32 21 …`：index byte 應 echo 請求的 `00 30` | 20 |
| E3 | 04-sdo.md §4.5 Step 1 | `41 0A 10 1C 00 …`：size 應在 Byte4 | 20 |
| E4 | 04-sdo.md §4.5 結論 | `FW Version = M01VDU1_V0301b 2025090910Test`：與四段 ASCII 實際組成不符 | 20 |
| 0.1us | 09-dev-od.md RPDO 03h | `InhibitTime( 單位:0.1us )`；同表 TPDO 與 §5.1 都寫 0.1ms。看圖確認 PDF 原文就是 0.1us。不在 errata 清單中，需操作員確認 | 41 |
| unsigne16 | 09-dev-od.md 多處 | Data Type 拼字錯誤，PDF 原文如此 | 40–42 |
| 0800 0024h 重複 | 04-sdo.md abort code 表 | 「0800 0024h No data available」的描述欄重複了代碼，PDF 原文如此 | 19 |
| 簡體字 | 08-object-dictionary.md 等 | 例如「用于」「系统」「参數」，PDF 原文如此 | 36–42 |

## 驗證

- 每個修改檔都已和 `../v8-20260115/` 做過 diff。
- 數值 token（hex、NN-NN、數字＋單位）的 multiset 比對結果：
  - 沒有出現 PDF 頁面中不存在的 token。06 的 `0080h`、`8` 是刻意補的圖中文字；09 的 `124` 是原本就有的 `&#124;` 實體。
  - 04 補回了 `0602`、`0000h`、`5`、`4`、`2`（遺漏的句子）。
  - 數量減少的都是原本重複的儲存格：`0`、`1`、`41h`、`10h`，以及重複的表頭 `601h`、`581h`、`8`。
  - 數量增加的都是合併儲存格的重複（05、09 的 index）。
- 第 28 頁 mapping 範例圖、第 27 頁時序圖等的圖中文字沒有補。
