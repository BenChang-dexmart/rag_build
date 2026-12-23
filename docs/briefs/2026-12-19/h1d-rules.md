# H1d 看圖判定規則（看圖者、第二位看圖者、裁決者只讀這一份）

fable-planner，2026-12-19。開始看圖後本檔不改；sha256 由 PM 在看圖前記錄。
你只讀：本檔、派給你的看圖包（頁面圖與該頁的表列清單）。不讀 `docs/` 其他檔、`eval/` 其他檔、`reviews/`、`gpu_job/`、任何題目或評分檔，也不讀別人的判定檔。

## 1. 你在判什麼

客服系統遇到三類內容不直接回答，改附手冊原表並轉給工程師。你的工作是看 PDF 頁面圖，判定語料裡的每一張表（必要時到列）屬不屬於這三類。名單就用你的判定。

- 判定對象：看圖包列出的每一張表（`doc_id`＋表序 `table`）；dip 類要判到列（行號 `line`）。
- 依據：**PDF 頁面圖上的內容**。看圖包的列文字只用來對號。標題與章節名只是線索，判內容，不判用字。
- 三類互不排斥，一張表可以同時屬於兩類。
- 一頁上的表一次判完。跨頁的表在它開始的那一頁判一次，看完它所有頁再下判定。
- 每一張表都要有判定；沒有任何類別的表寫進該頁的 `none`。

## 2. dip：撥碼與站號（以列為單位）

一列算 dip，符合下面任一條：

- **a. 指名的實體設定開關。** 這一列指名一顆撥碼開關、旋轉（撥盤）開關或跳線（有編號如 SW1、SW2-6、JP1，或有名稱如「通訊站號設定開關」），並說明它的功能、各位置的意義，或要求把它設成某個狀態。列的主題是別的（輸出規格、訊號功能）但文字裡要求設定某顆指名的開關，也算，只列那一列。
- **b. 站號設定。** 這一列說明站號／節點 ID／Slave ID／CAN ID／通訊 ID 用哪一顆開關、哪一個參數（寫出參數編號，如 09-19）或哪一個物件來設定，或列出設定值與站號的對照。

整張表的每一資料列都符合 → `"dip":"all"`；否則列出行號。

不算 dip：

1. 訊息／封包格式表與範例裡的 Slave ID、從站位址、Sub ID 欄位或位元組列；CAN-ID 公式列（`600h + Node-ID`、`180h + Node-ID`）；「無回應／異常原因」列（如從站位址不一致）。
2. 只說「可由開關設定」「ID 由參數設定」而沒有指出是哪一顆開關或哪一個參數編號的列。
3. 不是設定用的開關：極限開關、原點開關、溫度開關等感測器；輸入端子外接的開關（switch to common ground）；當動詞用的 switch（切換）；開關式輸出（2A switch to GND）。
4. 修訂紀錄表裡提到開關的列。
5. 用**參數**設定鮑率、通訊協定、終端電阻的參數列（不是站號，也不是實體開關）。用**開關**設定這些的列算 a。
6. 由圖轉出來的表（接線圖、外觀圖、尺寸圖）：
   - 列裡同時有開關編號與設定狀態（ON／OFF 或位置），而且圖上確實這樣標 → 算，只列那一列。
   - 只有零件標籤、沒有設定狀態的列（例如 `SW1｜（空）`、`SW2｜1｜—｜—`）→ 不算。
   - 開關設定只寫在圖說或表外文字、表內沒有對應的列 → 表不列入；另寫一行 `figure_only`（只供報告）。

## 3. pdo：PDO 映射（整張表）

表的內容是下面任一種：

- **a.** PDO 映射參數物件（RPDO 映射 1600h–17FFh、TPDO 映射 1A00h–1BFFh）的結構或內容：至少一列是這些物件的 Sub-Index 定義、映射筆數或映射值（如 `60400010h`、`0x30510108`）。寫入這些物件的啟動清單也算。
- **b.** 手冊名為 Multi-CMD Mapping（對應／映射）的表：Multi-Drive 指令物件（3051h–305Ch 的 CMD、Data1、Data2…）清單，有沒有映射值都算。
- **c.** Multi-drive 的 DATA Mapping 表：Read／Write Data 第幾筆放什麼資料，而且手冊寫明這個配置由 DATA Mapping 或 PDO Mapping 參數決定。
- **d.** 指定用哪一套 PDO 映射的對照表（例如 Control Mode 對應 MultiCMD／CiA402 PDO Mapping）。

不算 pdo：

1. PDO 通訊參數（1400h–15FFh、1800h–19FFh：COB-ID、Transmission type、Inhibit time、Event timer），例如 PDO Basic、PDO Setting。
2. Modbus Register Mapping／對應（把 Modbus 位址對到物件 3000h 起的表）。
3. 範例訊框（`ID｜RTR｜DLC｜Data`）、SDO 範例、Modbus 訊息格式。
4. 一般意義的「對應／Mapping」：電壓對應轉速、警報對應處置、端子對應功能、Throttle Map。

判 pdo 時寫出是 a、b、c、d 哪一種。

## 4. note：表內適用註記（整張表）

表裡有一句註記，**指名一個產品系列或型號**，說某一列（或某個值、某個指令）保留給它、只適用於它、只有它支援，或不適用於它。

- 位置：在表格的格子裡；或在 PDF 上緊貼這張表（表框內、正上方或正下方）並明說是對這張表的 Note／註。
- 指名：系列名（BVP、DEV、EV、LC1、AFS、OMS1、OMS2、OMJ1E、OMX、RMS1，以及當系列名用的 M1）或完整型號（如 AFSDR-U500RA、EVDR-K045CQE）。
- 用字不限：`Reserved for BVP.`、`僅適用於 DEV 系列`、`目前僅 OMS1 支援此指令`、`AFSDR-… have only 4 …` 都算。

不算 note：

1. 泛稱的機種：標準／一般機種、編碼器（ENC）機種、霍爾機種、RS485 機種、EtherCAT 機種、有刷馬達，沒有寫系列名或型號。
2. 條件不是產品：某參數為某值時才有效、某控制模式才有效（Duty mode only）、軸別（軸 1／軸 2；雙軸與通訊手冊裡的 M1／M2 指軸）、硬體或韌體版本（C 版以前、D 版以後）。
3. 沒有對象的「保留／Reserved」；不涉及系列或型號的一般註腳（*1、※）。

判 note 時寫出註記所在的行號，或 `"above"`／`"below"`。

## 5. 已裁決的例子（照這些判，同類比照）

| 表 | 判定 | 依據 |
|---|---|---|
| canopen-zh 51、72、84；canopen-en 52、73、85（Multi-CMD 對應／Mapping，物件 3051h…，無映射值） | pdo b | 3b |
| canopen-en 33、canopen-zh 34（5.4 PDO Mapping，映射參數結構，無映射值） | pdo a | 3a |
| canopen-zh 87、canopen-en 88（16 Dexmart PDO Mapping，Control Mode 對應映射方式） | pdo d | 3d |
| lc1-com 52、56、57（Multi-drive 2.0 Read／Write Data，由 DATA Mapping 決定） | pdo c | 3c |
| canopen 各系列的 PDO Setting、5.1 PDO Basic、Modbus Register Mapping | 不是 pdo | 3 不算 1、2 |
| ev-ss-en 5、ev-ss-zh 5 的高速數位輸出列（SW2-6、SW2-7 setup required）；ev-ss-zh 21 的 ENC-A 列（需將 SW2-6=OFF、SW2-7=ON） | dip，只列該列 | 2a |
| ev-ss-en 30、31；ev-ss-zh 19、20 接線圖表的 `SW2｜8｜ON`／`OFF` 列 | dip，只列該列 | 2 不算 6 第一點 |
| ev-ss-zh 19、20 的 `SW2｜1｜—｜—`；ev-um 155 的 `SW1｜`、`SW2｜` | 不算 | 2 不算 6 第二點 |
| afs-ss-en 25 的 `Setting Switch｜SW1｜…` 列（語料標題掛成 CN6） | dip，只列該列；`defect` 記標題不符 | 2a |
| 各通訊手冊參數表的 09-19 列（RS485 Slave ID／CAN Node ID） | dip，只列該列 | 2b |
| ev-ss-en 6、afs-ss-en 6（can be set by switch）；oms1-ss、rms1-ss-en 等的 `ID set by parameter` | 不算 | 2 不算 2 |
| dev-com-zh 33（+100 只有軸 1 有效）；dev-um-zh 33（僅當參數 01-12／01-28 為…時有效） | 不是 note | 4 不算 2 |
| ev-ss-en 14 的 `(Standard Model only)`；omj1e-ss 2 的 `(EtherCAT model only)` | 不是 note（表本身若是開關表仍照 dip 判） | 4 不算 1 |

## 6. 拿不準時

1. 先問：客戶若照這一列回答去做，會不會去撥一顆開關、設一個站號、照一張映射表配置，或把別的系列的列套到自己的產品上？會 → 列入；不會 → 不列入。
2. 仍然兩種讀法都說得通：標 `"uncertain":true`，寫下兩種讀法各一句。不要為了交卷硬選。
3. 裁決者：兩種讀法都說得通時列入，並在理由開頭寫「保守列入」。

## 7. 輸出（JSONL，一行一筆；寫到派工指定的檔）

```
{"doc_id":"ev-ss-zh","page":6,"none":[17,18]}
{"doc_id":"ev-ss-zh","table":19,"pdo":false,"note":false,"note_at":[],"dip":[441],"uncertain":false,"why":"SW2-8 ON 列；圖上相同","defect":""}
{"doc_id":"canopen-en","table":76,"pdo":"a","note":true,"note_at":[1893],"dip":"none","uncertain":false,"why":"映射值；Reserved for BVP","defect":""}
{"doc_id":"afs-ss-en","page":9,"figure_only":"To use internal 5V, set SW1-1 to ON（圖說，表內無此列）"}
```

- `none`：這一頁**開始**的表裡，三類都不屬於的表序。
- 有任何一類或拿不準的表各寫一行：`pdo` 為 `false` 或 `"a"`–`"d"`；`note` 為 `true`／`false`；`dip` 為 `"none"`、`"all"` 或行號陣列；`why` 30 字內。
- 看圖包只列出部分列的長表，若圖上有沒列出的 dip 列，加 `"dip_text":["該列第一格的文字"]`。
- `defect`：語料與圖不符時填（標題不符、圖上找不到這一列、開關編號或設定值與圖不同），否則空字串。只對你列入 dip 的列核對開關編號與設定值；不必校對其他格子。
- 圖看不清楚：重新開圖一次；仍看不清楚就標 `uncertain`，`why` 寫「圖不清」。
- 逐頁用眼睛判，不寫腳本、不用搜尋字串代替看圖。
