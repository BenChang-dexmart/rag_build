# dev_route：跨手冊路由開發題（2026-11-25）

非封存開發題，可以照它修。每題的答案在一份「不是題目字面最直覺的那份」手冊裡，或者同一主題有好幾份手冊都在講、只有一份印出題目條件下的值。用途是量測「答案所在的文件找不找得到」（gold 可達性），不是考生成。題目都寫出區分條件（傳輸方式、09-26、控制模式、產品、版本），所以 `expected_gate` 都是 PASS。

出題者是 claude_2 派出的獨立出題 agent。出題時：

- 只讀了 `corpus_v3/src/*.md`、`corpus_v3/docs.json`、`corpus_v3/product_registry.json`，以及 `eval/sibling/README.md`、`eval/sibling/build_dev_sibling.py`、`eval/sibling/siblib.py` 和 `eval/sibling/dev_sibling.jsonl` 前 3 行（只看格式）。沒有開來源 PDF。
- 沒有讀任何 `/data/*-sealed`、`gpu_job/`、`reviews/`、`docs/`、其他 eval 題組（包括 `eval/sibling/items_sibling.py`）或任何產品程式（路由、檢索）。
- 沒有跑模型或 RAG；題目只依手冊內容出，與系統現在答對答錯無關。
- 可能和 dev_sibling 重疊：dev_sibling README 提到它考過 canopen 的 1002h／1008h、CiA 402 EtherCAT vs CAN PDO mapping、DEV SW2。本組避開 1002h／1008h 與 SW2，但 dr-001～dr-004 同樣考第 16.2／16.3 節的 mapping 差異；因為不能讀 dev_sibling 全文，沒有逐題比對。

## 檔案

| 檔案 | 用途 |
|---|---|
| `dev_route.jsonl` | 40 題（全部 PASS） |
| `items_route.py` | 題目原稿：題目、答案說明、gold／trap 的（文件、頁、該行 regex、行數[、第幾個命中]）、wrong_docs。引文由程式從 md 抽出，不手抄 |
| `build_dev_route.py` | 產生 jsonl 並檢查；任一檢查失敗就不寫檔。`--cov` 另印覆蓋報告 |

重產：`python3 eval/route/build_dev_route.py`（印 `ALL CHECKS PASS 40` 與 sha256）。引文抽取與正規化沿用 `eval/sibling/siblib.py`。

- `dev_route.jsonl` sha256：`0831d5e63b2afe7dca432b7c2ca0c1f5fa0ef6f77d3201d1f0e9e66c14793b60`

## 欄位

`id, question, lang, type, products, expected, gold[{doc_id,page,quote}], wrong_docs, trap, answer_value, trap_value, expected_gate, route_kind, notes`

- `gold`：第一筆是主要答案段落；其餘是「對題目所問的產品／條件印出同一個值」的所有段落：另一語言版本、canopen 第 17 章 ↔ `cia402`、同份手冊另一頁（例如表格與截圖）。**另一個系列印出同一個數字不算 gold**（例如 OMS1 規格書也印 XT30，但題目問 OMS2）；這類頁面寫在 `notes`。
- `wrong_docs`：單看題目裡的產品／協定字眼，路由最可能開的文件（但答案不在那裡）。
- `trap`：那個「看起來一樣、值不同」的段落，或 `null`（wrong_docs 只是沒寫這個值）。trap 可能就在 gold 同一份文件的另一章（例如 canopen 16.2 ECat vs 16.3 CAN），這時 `trap.doc_id` 不在 `wrong_docs` 裡；檢查只要求 trap 文件在 wrong_docs 或 gold 文件之中。
- `route_kind`：
  - r1 協定字 + 傳輸條件（CiA 402 over CAN vs EtherCAT、CAN vs RS485）
  - r2 題目寫產品，答案只在共用協定手冊（canopen、cia402、omx-mit）
  - r3 題目寫協定，答案只在該系列自己的手冊
  - r4 同系列規格書 vs 使用／通訊手冊（含反向）
  - r5 一題裡出現兩種協定／模式，答案在其中一份
  - r6 客戶說法（症狀、接頭、軟體名稱），不用手冊標題字

## 檢查（`build_dev_route.py`）

1. 每筆 gold／trap 引文在該頁正規化後的文字中逐字出現（兩種正規化各比一次，同 dev_sibling）。
2. 主要 gold 引文在該頁只出現一次。（twin 引文允許同頁重複，用「第幾個命中」指定，例如 canopen-en p51 的 301h 兩列相同。）
3. `answer_value` 在主要 gold 引文內（英數字邊界比對），且不在 trap 引文內；`trap_value` 在 trap 引文內；兩者不同。
4. id 不重複、剛好 40 題、所有 doc_id 都在 `docs.json`、r1～r6 各 ≥ 5 題、主要 gold 文件 ≥ 10 份。
5. 引文規則同 dev_sibling：取一行，在 corpus 編修註記（`[中英版不一致…]` 等）之前截斷，超過 160 字截斷但保留答案值。

另做非致命的覆蓋報告（`--cov`）：列出所有印出 `answer_value`（≥ 4 字元）但沒列在 gold／trap 的頁面，逐筆人工判斷，補進 gold 的有 ev-um p34、rms1-cal p4、dev-um-en p5、dev-com-zh 的「軸 2 的 ID 為軸 1 ID+1」各頁；其餘是別的系列、別的條件（例如 09-26 = 1 的表）或巧合數字。`answer_value` 少於 4 字元的題沒有自動覆蓋報告；人工 grep 只做了這幾項：dr-015 `17h` 查 dev/bvp/ev/lc1 通訊手冊、ev-um 與 canopen-zh（只有 lc1-com p28 是功能碼）；dr-016 `Multi-Drive 6`／`6 max` 查全 corpus（只有 afs-ss-en p3）；dr-022 `1A`／`1 A` 查 dev-um-zh／en（沒有抱閘電流）；dr-026 `85 ~ 3500`（含 ～、-、3,500 寫法）查 ev-um、ev-com-en（沒有命中）。dr-005、dr-007、dr-028、dr-029 的短答案（5、1、6、-1）沒有做全 corpus 查詢，gold twin 是用條件字串（01-11、09-32、6060h）找的。

**沒有跑專案自己的題目檢查器**（`eval/check_mvp_questions.py` 等在本次禁止閱讀範圍內），只跑了本目錄的 build 檢查。欄位比 dev_sibling 多 `wrong_docs`、`route_kind`，且 `trap`／`trap_value` 可為 null；照 dev_sibling 寫的讀取程式可能要調整。

## 統計

| 項目 | 數量 |
|---|---|
| 題數 | 40（全部 fact、PASS） |
| 中文／英文 | 27 / 13 |
| route_kind | r1 7、r2 7、r3 7、r4 6、r5 6、r6 7 |
| 有 trap 的題 | 17（其餘 23 題 trap = null） |
| gold 引文總數 | 94，分布在 25 份文件 |
| 主要 gold 所在手冊（19 份） | canopen-zh 8、canopen-en 6、omx-mit 4、oms2-ss 3、lc1-com 2、dev-ss 2、cia402 2、rms1-cal 2、afs-ss-en、oms1-ss、ev-um、bvp-com-zh、dev-com-en、m1-ss、lc1-ss、bvp-ss-en、ev-ss-zh、m1-um-zh、bvp-ss-zh 各 1 |
| products 欄 | OMS2 6、OMS1 5、BVP 4、DEV 4、RMS1 3、LC1 3、OMX 2、EV 2、M1 2、AFS 1；未寫產品 8（CiA 402 通用協定題） |

## 存疑項

- **dr-012（RMS1 TPDO1）**：題目寫明 01-11 = 4（CIA402 ECat），答案依 canopen 第 16 章 Control Mode 表（4 → CIA402 ECat PDO Mapping）落在 16.2 節；第 16 章本身沒有點名 RMS1。
- **dr-005／dr-007／dr-035**：都出自 canopen 17.11（TwinCAT3 + EK1100 + EL6751），截圖裝置是 01-OMS1C-N010RE，所以 products 寫 OMS1。
- **dr-013、dr-009、dr-017**：omx-mit 只在 p10 用「例：OMS2 為 31/4」點名 OMS2；把 OMS2 當成 OMX MIT 模式的適用產品是依這一句。
- **dr-016（AFS Multi-Drive 6 台）**：AFS 規格書的「Number of Connection Units」是連接台數；其他系列通訊手冊的「up to 4」是一個訊息能控制的台數。兩者不完全同義，trap 只代表「路由開錯手冊會拿到 4」。
- **dr-026（EV 85 ~ 3500 r/min）**：查了 ev-um、ev-com-en 的 `85 ~ 3500`（含 ～／-／3,500）沒有命中；更怪的寫法（例如表格拆欄）沒有窮舉。
- **dr-022（DEV 抱閘 1A）**：查了 dev-um-zh／en 的 `1A`／`1 A`，沒有抱閘電流。

## 覆蓋地圖（corpus_v3，頁碼依 md 的 `<!-- page N -->`）

### 共用協定手冊

| 文件 | 版本 | 內容與頁碼 |
|---|---|---|
| `canopen-zh` | DEXMART CANopen 說明 v8-20260115，173 頁 | 2 CAN 簡介 p7；3 Pre-defined CAN-IDs p9；4 SDO p11-21；5 PDO p22-28；6 EMCY p29；7 NMT p32-35；8 OD 通用結構 p36-38；**9 DEV OD p39-51**（9.2 PDO p40-47，9.3 Modbus 對應 p48，9.4 Multi-CMD p50）；**10 DEV CANBus 範例 p52-56**；**11 DEV CAN ID p57**；**12 M0X OD p58-64**；**13 BVP OD p65-77**（英文寫成）；**14 OMSX OD p78-89**（裝置名 01-OMS1C-N010RE）；15 Multi-drive／Multi-drive lite CMD 指令 p90-92（SO 指令僅 OMS1）；**16 Dexmart PDO Mapping p93-103**（16.1 MultiCMD p93-98，16.2 CIA402 ECat p98-101，16.3 CIA402 CAN p101-103）；**17 CIA402 p104-173**（PP p113，CSP p118，HM p124，PV p135，CSV p138，PT p142，CST p144，17.11 TwinCAT3 EK1100+EL6751 p149-170，17.12 Basic Joint Control p171-173） |
| `canopen-en` | DEXMART CANopen v8-20260611，169 頁 | 章節同 zh，頁碼前移 2～4：9 DEV OD p37-48；10 範例 p49-53；11 p54；12 M0X p55-61；13 BVP p62-74；14 OMSX p75-86；15 CMD p87-90；16 PDO Mapping p91-101（16.2 ECat p96-99，16.3 CAN p99-101）；17 CIA402 p102-169（17.11 p145，17.12 p167-169） |
| `cia402` | CIA402-v1-20260918，55 頁（中文） | 1 狀態機、物件、Controlword／Statusword p5-9；2 Factor group p10-15；3 PP p16-20；4 CSP p21-24；5 Position control p25-27；6 HM p28-36；7 PV p37-40；8 CSV p41-45；9 PT p46-48；10 CST p49-53；11 Basic Joint Control p54-55。**沒有** canopen 第 16 章的 ECat／CAN PDO mapping 表，也沒有 TwinCAT 章 |
| `omx-mit` | OMX MIT Mode Rev 10.1，2026-05-10 | 指令 FC/FD/FE、motor_id 範圍 p4；控制訊框格式與物理量範圍 p5-6；回傳訊框與錯誤碼 p7；控制律 p8；多馬達規則 p9；相關參數（01-11 含 6 = MIT_Mode，01-29/01-30 減速比「例：OMS2 為 31/4」，07-23～07-25，05-30）p10。只支援 CANBus |

canopen 第 17 章與 `cia402` 內容重疊（模式章幾乎相同；Statusword bit 9 在 cia402 p9 = canopen-zh p108 = canopen-en p106；Basic Joint Control 在 cia402 p54-55 = canopen-zh p171-173 = canopen-en p167-169）。

### 各系列手冊

| 系列 | 文件 | 通訊／介面涵蓋 |
|---|---|---|
| DEV（雙軸） | `dev-ss`（規格，中文 7 頁）、`dev-um-zh`／`dev-um-en`（使用手冊）、`dev-com-zh`／`dev-com-en`（通訊手冊：Modbus p2-10、暫存器與參數 p11-30、Multi-drive 第 4 章、Multi-drive lite 第 5 章） | 通訊手冊**沒有** CANopen 物件或範例；CANopen 在 canopen 第 9-11 章。SW2 通訊 ID 表在 dev-ss p4 |
| BVP | `bvp-ss-zh`／`bvp-ss-en`（規格 6 頁）、`bvp-com-zh`／`bvp-com-en`（Modbus、Multi-drive、Multi-drive lite） | 通訊手冊參數表有 09-22／09-26／09-29／09-32 等 CAN 參數，但 PDO 與 OD 在 canopen 第 13 章 |
| EV | `ev-ss-zh`（14 頁）／`ev-ss-en`（22 頁；兩版都有 E.00 差異附錄）、`ev-um`（中文 58 頁，含 Multi-drive 第 7 章、Multi-drive Lite 第 8 章（D.00）、Modbus 第 9 章）、`ev-com-en` | 只有 RS-485，沒有 CAN |
| LC1 | `lc1-ss`、`lc1-com`（Modbus、Multi-drive lite 第 4 章、**Multi-drive 2.0 第 5 章 p27-33**） | Multi-drive 2.0 只在 lc1-com 有協定內容 |
| M1 | `m1-ss`、`m1-um-zh`／`m1-um-en` | m1-ss 說支援 RS485／CAN／EtherCAT 與 Multi-drive 2.0，但沒有 M1 自己的通訊手冊 |
| AFS | `afs-ss-en`（15 頁） | 只有規格書；RS-485 規格 p3 |
| OMS1／OMS2／OMJ1E／RMS1 | `oms1-ss`、`oms2-ss`、`omj1e-ss`、`rms1-ss-en`、`rms1-cal`（校正手法） | 規格書只有通訊規格與接頭；OMS1/OMS2 的 CANopen OD 在 canopen 第 14 章（OMSX），MIT 模式在 omx-mit；RMS1 只有 EtherCAT（CiA402 CSP/PP/PV/CST/PT/HM），校正工具在 rms1-cal |
| M0X | 無自己的手冊 | 只在 canopen 第 12 章（裝置名範例 01-M1S-K010R） |

## 出題時注意到的手冊不一致／疑點

1. canopen 17.11（zh p149、en p145）寫 09-32 RS485/CAN 選擇「預設值 = 1」，但 DEV、BVP 通訊手冊參數表的預設欄是 0。
2. canopen 第 16 章 Control Mode 表只列 0～5（3 = 保留），omx-mit p10 的 01-11 有 6 = MIT_Mode 且預設 6；DEV／BVP／LC1／M1 手冊的 01-11 只列 0～2。
3. canopen 16.2 ECat TPDO4 Sub-Index 01h 印「00000008」，少了 h（zh p100、en p98 都一樣），RPDO4 同位置印 00000008h。
4. canopen-en p51 的 DEV CAN 範例表（10.5、10.6）資料欄只剩「0 1 2 3 4 5 6 7」，zh p54 有完整資料。
5. canopen-en p88 的 SO 指令說明是破碎的機器翻譯。
6. canopen-zh 與 canopen-en 是不同日期的版本（20260115 vs 20260611），頁數 173 vs 169。
7. m1-um-zh p23 有「使用多驅動器時，M2 ID 為 M1 ID +1」，但 M1 是單軸驅動器，看起來沿用 DEV 文字；m1-um 也多處寫 01-11/01-27。
8. BVP 過電壓：bvp-ss 寫 Over Voltage Limit 80 VDC，bvp-com 的 05-10 過電壓保護預設 8500（0.01V，= 85 V）。
9. canopen 第 17.12 節（Basic Joint Control）在中文版也是英文，表頭拼成「Descrition」；cia402 §11 同樣是英文。
10. DEV M2 報警暫存器 dev-ss p7 = 0013h，dev-um p27/28 = 0031h（corpus 已有中英版註記）。
