# 轉檔修正紀錄：第 10–16 章（v8-20260115-conv2）

- 日期：2026-10-20
- 依據：操作員決定（2026-10-20）以原始 PDF「DEXMART CANopen 說明-v8-20260115.pdf」為準。只修轉檔錯誤；PDF 本身的錯誤不修改。
- 對照基準：`v8-20260115/` 同名檔案（原轉檔）。下列「新行號」指 conv2 檔案的行號，「原行號」指原轉檔的行號。
- 未改動：`11-dev-can-id.md`（經查無高/中嚴重度問題）。每個檔案第一行 `<!-- source: ... -->` 都保持原樣。
- 驗證方式：逐頁 `pdftotext -layout` 抽字，以數值 token 多重集合比對、8 位 hex 值順序比對、(Sub-Index, 存取權) 列順序比對；結果見文末。

## 全域性處理（12、13、14、16 章的物件字典表格）

以下處理一律套用在 12、13、14、16 章所有以 `Index` 為表頭的表格，不再逐列重複記錄：

| # | 處理 | 原因 | 說明 |
|---|---|---|---|
| G1 | 跨頁表格合併為一張表：刪除兩頁之間的 `[圖]`（頁首 logo 佔位）、空行，以及下一頁重複出現的表頭列與分隔列 | 轉檔殘留 | PDF 是同一張表跨頁。表格前後、緊接標題或段落的 `[圖]` 保留不動 |
| G2 | PDF 中跨多列的合併儲存格（Index、Description），在每一個被跨越的列重複填入完整內容 | 欄位錯位（合併儲存格表示法） | 例：1600h 的 00h–08h 每列都填 `1600h` / `RPDO1 Mapping`。原轉檔被拆成兩列的 Description 片段（如 `RPDO2` / `Mapping`）依原順序接回（`RPDO2 Mapping`） |
| G3 | 空列被複製到三欄的內容（`unsigned32 00000000h` 同時出現在 Data Type、參考值、備註三欄），以及 Data Type 與參考值併成一格（`unsigned32 30510210h`）的情形，都拆回 Data Type = `unsigned32`、參考值 = `00000000h`（或原值）、備註 = 空白 | 重複 / 欄位錯位 | 值本身沒有變動 |
| G4 | 表頭「Data Type 參考值」「參考值 備註」「Index Description」被併成一格的，還原成 7 欄表頭 | 欄位錯位 | 表頭文字取自同一章其他頁的表頭 |
| G5 | `&#124;` 改為 Markdown 表格內的跳脫寫法 `\|` | 字元 | 位置：12 章 1003h（新第 22 行）、13 章 1001h、1003h（新第 21、24 行）、14 章 1003h（新第 24 行）。PDF 原文是「\|」 |
| G6 | 表格列改為不補空白的寫法（`\| a \| b \|`、`\|---\|`） | 格式 | 只有空白變動，內容沒變 |

## 10-dev-examples.md（PDF p52–57）

| # | 新行號 | 修正前（原行號） | 修正後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|
| 10-1 | 171、173 | 原 165–169：資料列與說明框混成一列 `\| MultiDrive-Lite \| CMD 01h \| 連續運轉，其他 \| 01h CMD 請見 Multi-Drive \| B8h 指令列表 (CMD) \| 0Bh \| X…`（01h、B8h、0Bh 依序落在 byte1、byte2、byte3） | 資料列 `\| 201h (200h+ID) \|  \|  \| 01h \| B8h \| 0Bh \| X \| X \| X \| X \| X \|`；說明框改為表格下方的段落 `MultiDrive-Lite CMD 01h = 連續運轉，其他 CMD 請見 Multi-Drive Lite 指令列表 (CMD)` | 55 | 欄位錯位（`=` 與 `Lite` 依 PDF 補回） |
| 10-2 | 202–205 | 原 204–208：byte 欄位合併成「5 6」，M2 Motor Current 落在 byte4 與 byte「5 6」，Hall Cnt 只剩 byte7；標籤被拆成 `M2:` 與 `Current Speed` 兩列 | 8 個 byte 欄。byte2–3 = `M2: Current Speed`，byte4–5 = `M2: Motor Current`，byte6–7 = `M2 Hall Cnt`（PDF 原文此處無冒號） | 56 | 欄位錯位 |
| 10-3 | 177–180 | 原 173–177：標籤被拆成 `M1:` 與 `Current Speed` 兩列 | byte2–3 = `M1: Current Speed`，byte4–5 = `M1: Motor Current`，byte6–7 = `M1: Hall Cnt`，標籤合成一列 | 55 | 欄位錯位 |
| 10-4 | 76–79、102–105、126–129、152–155 | 原 75–78、101–104、124–127、150–153：表頭寫成 `RTR DLC \| RTR DLC`；byte 欄位合併成「2 3」「4 5」；byte6 = `M1: Current Pos`、byte7 = `Encoder`；ID 被拆成 `181h` / `(180h+ID)` 兩列 | 表頭 `ID \| RTR \| DLC \| Data×8`；byte2–3 = `Mx: Current Speed`，byte4–5 = `Mx: Current Encoder Index`，byte6–7 = `Mx: Current Encoder Pos`；ID 寫成 `181h (180h+ID)`（281h 同） | 53、54、55 | 欄位錯位 |
| 10-5 | 66–72、116–122 | 原 66–71、115–120：說明框整列複製到 10 欄；byte 欄位合併成「5 6」 | byte5、6、7 各填 `X`；說明框改為表格下方段落 `MultiDrive CMD 0Ah = 連續運轉，其他 CMD 請見 Multi-drive 指令列表 (CMD)` | 53、54 | 重複 / 欄位錯位 |
| 10-6 | 90–94、140–144 | 原 89–93：byte 欄位合併成「5 6」 | byte5、6、7 各填 `X` | 53、54 | 欄位錯位 |
| 10-7 | 192–198 | 原 189–200：Hall 馬達 2 命令表跨頁被拆成兩張表，中間有 `[圖]`；第一列 ID 空白；說明框整列複製 | 合併為一張表；ID 合併儲存格 `301h (300h+ID)` 在三列都填入（PDF p55 的第一列因跨頁沒有 ID 文字，p56 才出現）；說明框改為段落 | 55–56 | 轉檔殘留 / 重複 |
| 10-8 | 同上各表 | 命令列的 ID 欄 | 每列都填 ID（合併儲存格表示法，見 G2） | 53–56 | 欄位錯位 |

未改：10.1、10.2 的 SDO 表格（數值與欄位都正確）；`## 從站回應如下：`、`## 需要確認參數` 在 PDF 中不是標題，但依規定保留。

## 12-m0x-od.md（PDF p58–65）

| # | 新行號 | 修正前（原行號） | 修正後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|
| 12-1 | 42–57 | 原 48–77：RPDO 的 02h–06h 五列被標成 `1800h 1801h 1802h 1803h / TPDO1 通訊 参數…`；1400h–1403h 的 Index 被拆成 `1400h 1401h` / `1402h 1403h` 兩列；TPDO 的 09-27 清單被拆成一列沒有 sub-index 的列，加上下一頁另一張表 | 單一表格。1400h–1403h（RPDO1–4 通訊参數）00h–06h 共 7 列，接著 1800h–1803h（TPDO1–4 通訊参數）00h–06h 共 7 列；Index、Description 在每列重複 | 59–61 | 欄位錯位（高） |
| 12-2 | 46 | 原 58–59：09-28 清單 `0…1` 留在 02h，`2 : … 其他 : TransmissionType = FEh InhibitTime…` 被移到 03h | 02h 備註包含完整的 09-28 清單（0–4、其他）；03h 備註只剩 `InhibitTime( 單位 :0.1ms ) RPDO 中無功能` | 60 | 欄位錯位 |
| 12-3 | 53 | 原 65、66、73：TPDO 02h 的 TransmissionType 說明與 09-27 清單分散在三列（含一列空白 sub-index） | 合併到 1800h 02h 的備註（PDF 中此儲存格從 p60 跨到 p61） | 60–61 | 轉檔殘留 |
| 12-4 | 68 | 原 88：`\| \| \| 01h 20h \| ~ \| Read Only \| unsigned16 XXXXh \| …`（整列右移一格） | `\| 3000h \| Dynamic Data \| 01h ~ 20h \| Read Only \| unsigned16 \| XXXXh \| Sub-Index 01h 對應 Data1 ( Modbus Address 0x0000 ) \|` | 61 | 欄位錯位（高） |
| 12-5 | 95–108 | 原 127–133：303Fh–3045h 每個物件的 00h 列和 01h~20h 列被併成一列（`00h 01h ~ 20h \| Read Only Read/Write \| unsigned8 unsigned16 \| 20h XXXXh \| …`） | 每個物件拆回兩列：00h／Read Only／unsigned8／20h／表示最大可支援的 Sub-Index；01h ~ 20h／Read/Write／unsigned16／XXXXh／Sub-Index 01h 對應參數 0N-01 ( Modbus Address … ) | 63 | 欄位錯位 |
| 12-6 | 109–114 | 原 134–136：3046h、304Ah、3048h 擠成兩列半；304Ah 的 `0x4A00` 被掛到 3048h；3048h 的描述與 `0x4800` 放進一列沒有 Index 的列 | 3046h M1 : Monitor Data（00h、01h ~ 20h → 0x4600）；304Ah M2 : Monitor Data（→ 0x4A00）；3048h 通訊 ( RS232, RS485 ) 錯 誤碼履歷（→ 0x4800），各兩列 | 63 | 欄位錯位（高） |
| 12-7 | 65–114 | 原 85–136：12.3 表格跨頁兩次 | 合併為一張表（G1），內容依 PDF p61–63 逐列重建 | 61–63 | 轉檔殘留 |
| 12-8 | 118–126 | 原 140–154：12.4 表格跨頁 | 合併為一張表；3051h、305Bh 每列都填 Index | 63–64 | 轉檔殘留 |

## 13-bvp-od.md（PDF p65–78）

| # | 新行號 | 修正前（原行號） | 修正後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|
| 13-1 | 44–59 | 原 50–79：表頭 `Index Description` 併成一格；Index 與 Description 併在同一格（`1400h 1401h RPDO1 parameter`、`1402h 1403h RPDO2 parameter…`）；RPDO4 的 `20000500h + Node-ID` 被移到下一頁另一張表的獨立列；TPDO 的 Description 被拆開（`TPDO1 parameter TPDO2` / `parameter TPDO3…`）；09-27 清單成為沒有 sub-index 的獨立列 | 單一 7 欄表格。RPDO4 值完整寫成 `RPDO4 00000500h + Node-ID 20000500h + Node-ID`；TPDO 02h 的備註接上 09-27 清單（PDF 中此儲存格從 p67 跨到 p68） | 66–68 | 欄位錯位 / 遺漏（位置錯置） |
| 13-2 | 48 | 原 61–62：09-28 清單 `2 : … other: TransmissionType = FEh` 被移到 03h | 02h 備註包含完整清單；03h 備註只剩 `InhibitTime( unit:0.1us ) No use for RPDO` | 67 | 欄位錯位 |
| 13-3 | 48、55 | `parameter 09- 28`、`parameter 09- 27` | `parameter 09-28`、`parameter 09-27` | 67、68 | 字元（PDF 換行處的連字號殘留，會影響參數號碼檢索） |
| 13-4 | 37 | 1014h 備註 `Node- ID` | `Node-ID` | 66 | 字元（換行殘留） |
| 13-5 | 228–266 | Modbus 備註 `parameter 01- 01` … `09- 01` | `parameter 01-01` … `09-01` | 75–77 | 字元（換行殘留，會影響參數號碼檢索） |
| 13-6 | 99–100、156–157、176–177、290–291 | `MultiDrive- Lite` | `MultiDrive-Lite` | 70、71、73、78 | 字元（換行殘留） |
| 13-7 | 114 | 原 241：`\| 1A01h TPDO2 Mapping \| 1A01h TPDO2 Mapping \| 00h …`（Index 欄重複放入描述） | `\| 1A01h \| TPDO2 Mapping Reserved for BVP. \| 00h …` | 73 | 重複 |
| 13-8 | 各表 | Description 欄的 `Reserved for BVP.` 原本只出現在 01h 那一列 | 依 G2 併入合併儲存格，例如 `RPDO2 Mapping Reserved for BVP.`、`M2 : Monitor Data Reserved for BVP.`、`Multi-Drive: M2 Reserved for BVP.`；PDF 的 Description 儲存格本身就是這兩行文字 | 69–78 | 欄位錯位（合併儲存格） |

## 14-omsx-od.md（PDF p78–90）

| # | 新行號 | 修正前（原行號） | 修正後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|
| 14-1 | 44–59 | 原 50–78：RPDO 的 02h–06h 五列被標成 `1800h 1801h 1802h 1803h / TPDO1 通訊 通訊 通訊 通訊`，形成錯誤說法「1800h 03h InhibitTime 0.1ms、RPDO 中無功能」；TPDO 的 00h、01h、02h 三列 Index 空白，Description 亂掉（`参數 TPDO2 参數…`） | 單一表格。1400h–1403h（RPDO1–4 通訊参數）00h–06h，接著 1800h–1803h（TPDO1–4 通訊参數）00h–06h；Index、Description 每列重複 | 79–81 | 欄位錯位（高） |
| 14-2 | 47 | 原 53、58：RPDO 01h 的參考值被截成 `… RPDO4`；`00000500h + Node-ID 20000500h + Node-ID` 跑進下一張表的表頭（`參考值 00000500h + Node-ID 20000500h + Node-ID`） | 01h 參考值完整寫成 `… RPDO4 00000500h + Node-ID 20000500h + Node-ID`；表頭還原為 `參考值` | 79–80 | 遺漏（位置錯置） |
| 14-3 | 48–49 | 原 60–61：09-28 清單 `3 : … 4 : … 其他` 被移到 03h | 02h 備註包含完整清單；03h 備註只剩 `InhibitTime( 單位 :0.1ms ) RPDO 中無功能` | 80 | 欄位錯位 |
| 14-4 | 55 | 原 67、74：TPDO 02h 的說明與 p81 的 09-27 清單分在兩張表（後者是一列沒有 sub-index 的列） | 合併到 1800h 02h 的備註 | 80–81 | 轉檔殘留 |
| 14-5 | 223–272 | 原 272–323（14.3）：3000h 的 `20h` 被擠進 3001h 的 sub-index 欄；`Address 0x0000 )` 被移到 3001h 的備註；3001h–3009h 的 00h 列與 01h~20h 列被併成一列 | 每個物件拆成 00h 與 01h ~ 20h 兩列，值依 PDF 逐格放置 | 87 | 欄位錯位（高） |
| 14-6 | 245–248 | 原 284–287：3014h 的 `00h / Read/Write` 被拆成獨立一列並附上 300Ah 的值 `0027h`；3014h 與 3033h 擠在同一格；3033h 那列沒有 Index | `\| 300Ah \| 維修命令 \| 00h \| Write Only \| unsigned16 \| 0000h 0022h 0026h 0027h \| …Configuration \|`；`\| 3014h \| Net-IO \| 00h \| Read/Write \| unsigned16 \| 0000h \| Net-IO X 狀態 \|`；`\| 3033h \| Alarm 履歷 \| 00h \| Read Only \| unsigned8 \| 20h \| … \|`，接著 3033h 01h ~ 20h | 87–88 | 欄位錯位（高） |
| 14-7 | 271–272 | 原 317、323：3048h 的描述 `通訊 ( RS232, RS485 ) 錯 誤碼履歷` 在下一頁那一列，該列沒有 Index | 3048h 兩列都填入 Index 與描述 | 88–89 | 轉檔殘留 |
| 14-8 | 191–217 | 原 239–266：mapping=1 的 1A01h–1A03h 空列，`unsigned32 00000000h` 被複製到三欄 | 依 G3 拆回 | 85–86 | 重複 / 欄位錯位 |
| 14-9 | 67–140、144–217 | 原表頭 `Data Type 參考值` 併欄、值與備註併格（如 `305B0108h Index = 305Bh…`） | 依 G3、G4 拆回 7 欄；跨頁表依 G1 合併 | 81–86 | 欄位錯位 |

## 15-multidrive-cmd.md（PDF p90–93）

| # | 新行號 | 修正前（原行號） | 修正後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|
| 15-1 | 49 | 原 54：ISTOP 作動條件 `FREE = OFF EBRAKE = OFF Motor State != Wait` | `FREE = OFF EBRAKE = OFF Motor State != Wait Motor State != STO` | 92 | 欄位錯位（高）。PDF 的作動條件是一個合併儲存格，跨 ISTOP 與 JG 兩列，依規定在兩列都填入完整內容 |
| 15-2 | 50 | 原 55：JG 作動條件 `Motor State != STO` | `FREE = OFF EBRAKE = OFF Motor State != Wait Motor State != STO` | 92 | 同上 |
| 15-3 | 30 | 原 30–35：跨頁後 IMR 那一列變成新表的表頭（下接分隔列），中間有 `[圖]` | 刪除 `[圖]`、空行與分隔列，IMR 成為 15.1 表格的資料列 | 90–91 | 轉檔殘留（IMR 列原本失去欄位歸屬） |

## 16-dexmart-pdo-mapping.md（PDF p93–104）

| # | 新行號 | 修正前（原行號） | 修正後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|
| 16-1 | 23 | 原 23–26：`0(Speed)`、`1(Duty)`、`2(MultiCMD)`、`3( 保留 )` 拆成四列，只有第一列有 `MultiCMD PDO Mapping`（1–3 看起來沒有對應 Mapping） | `\| 0(Speed) 1(Duty) 2(MultiCMD) 3( 保留 ) \| MultiCMD PDO Mapping \|  \|`（PDF 是同一個儲存格內的四行） | 93 | 欄位錯位 |
| 16-2 | 31–104、108–181 | 原 134–148、192–214：空列的 `unsigned32 00000000h` 被複製到參考值欄 | 依 G3 拆回 | 95–97 | 重複 |
| 16-3 | 31–104 | 原 78、85：1A00h 那列 Description 空白，`TPDO1 Mapping` 跑到下一頁第一列 | 依 G1、G2，1A00h 每列都填 `TPDO1 Mapping` | 94–95 | 轉檔殘留 |
| 16-4 | 全檔 | 表頭 `Data Type 參考值`、`參考值 備註` 併欄；`30460608h Index = …` 值與備註併格；跨頁表格 | 依 G1、G3、G4 處理 | 93–104 | 欄位錯位 |

未改：標題 `16.1  1. MultiCMD PDO Mapping`（PDF 印成「16.11. MultiCMD PDO Mapping」，屬編號格式問題，保留原轉檔）。

## PDF 原文疑點（未修改）

| 頁 | 位置 | 原文 | 疑點 |
|---|---|---|---|
| 60、80 | M0X、OMSX 的 RPDO 1400h 03h | `InhibitTime( 單位:0.1ms )` | 與同章 TPDO 不一致 |
| 61、81 | M0X、OMSX 的 TPDO 1800h 03h | `InhibitTime( 單位:0.1us )` | 與 RPDO 的 0.1ms 不一致 |
| 67、68 | BVP 的 RPDO 03h／TPDO 03h | `unit:0.1us`／`unit:0.1ms` | 剛好與 M0X/OMSX 相反 |
| 59–61、66–68、79–81 | 1017h、RPDO/TPDO 03h、05h | `unsigne16` | 拼字錯誤（應為 unsigned16） |
| 78 | OMSX 1008h | `"01-OMS1C-N010RE"` | OMSX 章節使用 OMS1 的範例字串 |
| 99、101 | CiA402 RPDO 04h／03h | `map taget position` | 拼字錯誤 |
| 100 | CiA402 ECat 1A03h 01h | `00000008` | 缺少 h（p99 的 1603h 寫成 `00000008h`） |
| 90、92 | 15.1 JG 寫 `10 (0Ah)`，15.2 JG 寫 `01h` | — | 兩張表是不同指令集，是原文寫法；客服回答時要分清楚 |
| 57 | DEV Rev D+ | `ID2 (SW2-2) ID1 (SW2-1)`，欄名 `Node ID`（沒有 M1） | 欄位順序與 Rev B/C 相反，是原文如此 |
| 55 | 10.8 Hall 馬達 2 命令表第一列 | ID 欄空白 | 因跨頁，ID 印在 p56 |
| 93 | 16.1 標題 | `16.11. MultiCMD PDO Mapping` | 編號格式 |
| 56 | M2 Hall 回應 byte6–7 | `M2 Hall Cnt`（沒有冒號） | 與其他標籤寫法不一致 |

## 驗證結果

1. **與原轉檔的 token 差異都有原因**，逐檔如下：
   - 10：刪去 `0Ah` ×18、`01h` ×9，是說明框整列複製所刪掉的副本（10-5、10-7）。新增 ID token（201h/181h/281h/301h…），是 ID 合併儲存格重複填入。
   - 12、14：新增 Index token（1400h–1403h、3000h–3048h、3051h、305Bh、1600h–1A03h）與 `01`–`09`（`參數 EEP/RAM: 0N-XX` 描述重複），都來自 G2 合併儲存格重複；`1800h`–`1803h` 在 12 減少 2 次，是誤標的 RPDO 列被移除；刪去 `124`（`&#124;`，G5）；14 刪去 `00000000h` ×38（G3 的三欄複製）。
   - 13：刪去 `00000000h` ×27（G3）；`09`+`28`、`09`+`27`、`0N`+`01` 合併成 `09-28`、`09-27`、`0N-01`（13-3、13-5）；Index token 增加來自 G2。
   - 16：刪去 `00000000h` ×29（G3）；Index token 增加來自 G2。
   - 15：token 沒有變化。
2. **conv2 中沒有任何數值 token 不存在於對應的 PDF 頁面**。唯一例外是 13 章的 `09-27`、`09-28`、`01-01`…`09-01`：PDF 抽字時因換行斷成 `09-` / `28`，原文本身是同一個參數號碼。
3. **PDF 頁面中有、conv2 沒有的 token**，只剩頁碼（52…104、173）、相鄰章節共用頁上的內容（例如 p65 屬於 13 章、p90 屬於 15 章），以及節號。沒有遺失任何表格數值。
4. **8 位 hex 值的順序**（12、13、14、16）：除了 PDF 雙欄抽字造成參考值與備註的 COB-ID 交錯之外，完全一致。
5. **(Sub-Index, 存取權) 列的順序**：12 = 88/88、13 = 239/239、14 = 232/232、16 = 288/288，完全一致。
