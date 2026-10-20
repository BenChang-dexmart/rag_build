# 轉檔修正紀錄：第 17 章（17-*.md）

- 日期：2026-10-20
- 依據：操作員決定（2026-10-20），以原始 PDF「DEXMART CANopen 說明-v8-20260115.pdf」為準。只修正 Markdown 轉檔錯誤；PDF 本身的錯誤不修改。
- 原始檔：`sources/canopen/v8-20260115/`（未修改）。修正檔：`sources/canopen/v8-20260115-conv2/`。
- 行號指的是修正後檔案的行號。
- 「修正前」「修正後」欄裡的 `¦` 代表表格的欄位分隔符號 `|`，寫成 `¦` 是為了不破壞本表格式；實際檔案中仍是 `|`。

## 修正項目

| # | 檔案 | 新行號 | 修正前 | 修正後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| 1 | 17-03-profile-position.md | 125-130 | 速度相關物件表整列左移：Object 欄放名稱，Description 欄放資料型別，……物件索引 6081h／607Fh／6080h／6082h 被擠到最後的「重要注意事項」欄 | 依 PDF 重建：`6081h ¦ Profile velocity ( 運動速度 ) ¦ Unsigned32(rw) ¦ 加速結束後的目標速度 ¦ 使用者定義速度單位`，其餘 3 列同樣處理 | 117 | 欄位錯位 |
| 2 | 17-03-profile-position.md | 144-146 | `¦ 17.3.9.4 Object ¦ 定位選項物件 Description ¦ …`（小節標題被併進表頭） | 獨立標題 `## 17.3.9.4 定位選項物件`，表頭恢復為 `¦ Object ¦ Description ¦ …` | 118 | 轉檔殘留（標題併入表頭） |
| 3 | 17-06-homing.md | 106-115 | （缺 Method 4 動作流程） | 新增程式碼區塊，內容逐字取自 PDF：「Method 4 動作流程：／Start Position Case1：／1. 若 Home Switch = Off → 往右移動／2. 當 Home Switch 觸發 = On 時, 尋找右邊第一個 Z Pulse → 設為原點／Start Position Case2：／1. 若 Home Switch = On → 往左移動／2. 觸發 Home Switch = Off → 往右移動／3. 當 Home Switch 再次觸發 = On 時, 尋找右邊第一個 Z Pulse → 設為原點」 | 128 | 遺漏 |
| 4 | 17-06-homing.md | 129-138 | （缺 Method 6 動作流程） | 新增程式碼區塊，內容逐字取自 PDF：「Method 6 動作流程：／Start Position Case1：／1. 若 Home Switch = On → 往右移動／2. 觸發 Home Switch = Off → 往左移動／3. 當 Home Switch 再次觸發 = On 時, 尋找左邊第一個 Z Pulse → 設為原點／Start Position Case2：／1. 若 Home Switch = Off → 往左移動／2. 當 Home Switch 觸發 = On 時, 尋找左邊第一個 Z Pulse → 設為原點」 | 130 | 遺漏 |
| 5 | 17-06-homing.md | 183 | `當前位置歸原`（單獨一行，位於標題上方）＋ `## 17.6.5.9  Method 37:` | `## 17.6.5.9  Method 37: 當前位置歸原` | 134 | 轉檔殘留（標題文字被拆開） |
| 6 | 17-06-homing.md | 238 | `¦ 60FDh ¦ Digital inputs ( 數位輸入 ) Unsigned32(ro) ¦ (空) ¦ 讀取開關狀態 ¦ bit 0 …`，另有 2 列續行 | `¦ 60FDh ¦ Digital inputs ( 數位輸入 ) ¦ Unsigned32(ro) ¦ 讀取開關狀態 ¦ bit 0 : 負向限位開關 bit 1 : 正向限位開關 bit 2 : 原點開關 ¦`（續行併回同一格） | 134 | 欄位錯位 |
| 7 | 17-07-profile-velocity.md | 34 | （缺標題） | `## 17.7.4  4. 控制架構` | 136 | 遺漏 |
| 8 | 17-09-profile-torque.md | 34 | （缺標題） | `## 17.9.5  5. 控制架構` | 143 | 遺漏 |
| 9 | 17-10-cyclic-sync-torque.md | 58；原第 63 行 | 缺標題；圖後面留下一個孤立的 `4` | 新增 `## 17.10.4 4. 控制架構`，刪除孤立的 `4` | 146 | 遺漏、轉檔殘留 |
| 10 | 17-10-cyclic-sync-torque.md | 77-78 | bit12 跨頁被拆成兩張表：第二張表頭變成「說明 Target torque 1」，續列是「被忽略：驅動器跟隨命令值」 | `¦ 12 ¦ Drive follows command value ¦ 0 ：驅動器不跟隨命令值 Target torque 被忽略 1 ：驅動器跟隨命令值 Target torque 用作扭矩控制輸入 ¦`；bit13 列併回同一張表 | 146-147 | 欄位錯位 |
| 11 | 17-10-cyclic-sync-torque.md | 100 | （缺句子） | `當 Torque limitation option code (扭矩限制選項) 不為 0 時，還會用到底下物件` | 147 | 遺漏 |
| 12 | 17-10-cyclic-sync-torque.md | 129-137 | `3. 安全考量 :`／`4. o 純扭矩…`／`5. o 必須…`／`## 4. 應用範例 :`／`- o 張力控制…`… | `3. 安全考量 :` 下縮排兩個子項 `- o …`；`4. 應用範例 :` 改回清單項目（移除 `##`），下縮排三個子項；後面的 5、6 不變 | 148 | 轉檔殘留（編號與層級錯亂；PDF 中「4. 應用範例:」是清單內文，不是標題） |
| 13 | 17-12-basic-joint-control.md | 47-53 | 表頭 `Object ¦ Description Data Type ¦ Note`；Object 欄是「607Ah Target position」這種索引加名稱 | 依 PDF 改為四欄 `Object ¦ Description ¦ Data Type ¦ Note`，索引和名稱分到各自的欄 | 172 | 欄位錯位 |
| 14 | 17-12-basic-joint-control.md | 58-63 | Object 欄放名稱，……索引 303Fh／6064h／606Ch／6077h 被擠到 Note 欄，Note 內容跑到 Data Type 欄 | `303Fh ¦ Digital Data ¦ Array(rw) ¦ Unsigned16(rw) Sub-index 05h: Digital Duty ( Unit: 0.1% )` 等，依 PDF 重建 | 173 | 欄位錯位 |
| 15 | 17-06-homing.md | 165 | `## Home switch`（圖片標籤被轉成標題，使 17.6.5.8 Method 33-34 的內文被切到這個假段落） | `Home switch`（保留文字，移除 `## `） | 132-134 | 轉檔殘留（主 session 2026-10-20 修正） |
| 16 | 17-06-homing.md | 145–175（原 145、149、155、167） | `17.6.5.5 … Z Pulse 與前面幾種…`、`17.6.5.6 …`、`17.6.5.7 …`、`17.6.5.8 …` 標題與下一句併成一行內文 | 拆成 `## 17.6.5.N …` 標題行與原句兩行，文字不變 | 130–133 | 轉檔殘留（小節標題被併進內文；同章其他 Method 皆為 `## ` 標題。主 session 2026-10-20 修正） |

本次沒有用到「重複合併儲存格內容」的作法。第 17 章修正的表格裡沒有跨列合併的儲存格。

## 刻意未修改（低嚴重度，屬純格式或圖片雜訊）

- 17-02：括號和條列被打散、60A8h～60AAh 位元圖的雜訊（p110-113）。
- 17-04：§17.4.2 條列被打散（p119）。
- 17-05:35、17-07:70：表頭變成 `Object Description ¦ Object Description`，數值沒受影響。
- 17-06：§17.6.1 條列被打散；Method 3、Method 5 的程式碼區塊被壓成一行；圖內文字雜訊（Mode19、Off On、19）。
- 17-06：圖片標籤「Home switch」被轉成 `## Home switch` 標題（Method 19 圖附近），導致 17.6.5.8 的文字落在這個假標題的段落下。這屬於圖片雜訊，依指示未處理，交由操作員決定。
- 17-03:32、17-11:54、17-11:61：`&amp;`、`&gt;` 實體字元。

## PDF 原文疑點（未修改）

1. **E5：§17.1.4 statusword 位元定義表（p108；md 17-01:161）。** PDF 原表標題列有 bit 15 到 0 共 16 欄，功能列卻只有 14 個標籤，依序填成：15=ms、14=oms、13=ila、12=tr、11=rm、10=ms、9=w、8=sod、7=qs、6=ve、5=f、4=oe、3=so、2=rtso，bit1 和 bit0 空白。同一頁下方的「位元說明」條列是：bit0 rtso、bit1 so、bit2 oe、bit3 f、bit4 ve、bit5 qs、bit6 sod、bit7 w、bit8 ms、bit9 rm、bit10 tr、bit11 ila、bits12-13 oms、bits14-15 ms。也就是說，PDF 表格從 ila 往下每個標籤都比條列高 2 個 bit。md 照 PDF 表格原樣轉出，不是轉檔錯誤。正確定義應以條列為準。
2. **§17.1.2（p106）。** 「0x6000-0x67FF: 製造商專屬區」與 CiA 301/402 不符（CiA 的製造商區是 2000h-5FFFh）。
3. **17-03 速度相關物件（p117）。** 607Fh、6080h、6082h 是速度類物件，單位卻寫「使用者定義加速度單位」。
4. **6071h 資料型別不一致。** PT 章是 Unsigned16(rw)（p143），CST 章（p147）和 Basic Joint Control（p172）是 Integer16(rw)。
5. **60C2h 型別不一致。** CSP 章是 Array(rw)（p121），CSV 章（p141）和 CST 章（p147）是 Record。
6. **扭矩單位不一致。** PT/CST 物件表寫「千分之額定電流」，CSP/CSV 物件表和 §17.10.8 寫「千分之額定扭矩」，17.12 寫「0.1% Rated Torque」。
7. **重複的句子。** §17.11「每個參數有大約 10 萬次的寫入限制…」在 PDF 中重複 3 次，出現兩處（p149），照原樣保留。
8. **§17.1.4.2（p107）。** 「位元 0-6 和 9-10 用於指示所支援的運作模式」語意可疑，照原文保留。

## 驗證

- 已用 `diff` 比對修正檔與原始檔，只有 17-03、17-06、17-07、17-09、17-10、17-12 有變動，與上表一致。
- 物件索引與資料型別配對（依 PDF 頁面文字）：6 個修正檔全部吻合，資料型別一律位於第 3 欄。17-12 從原本 5/9 個配對吻合變成 9/9；17-03 的 4 個速度物件已恢復。
- 數字 token 比對（修正檔與原檔相比）：17-03、17-12 沒有增減，只是重新排列。17-06 增加的 token 全部來自補上的 Method 4/6 文字。17-07、17-09、17-10 增加的是補上的標題和句子。17-10 少掉的 `5` 是錯誤產生的編號 `5. o`；孤立的 `4` 與錯誤編號 `4. o` 被移除，同時新標題補回兩個 `4`，淨增減為零。
