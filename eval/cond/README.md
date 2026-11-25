# dev_cond：同頁條件表選錯的開發題（2026-11-25）

非封存開發題，可以照它修。每題考的是：同一頁（或同一份手冊的相鄰頁）有兩段以上幾乎一樣的表、清單或列，適用哪一段取決於一個寫明的條件；題目把條件講清楚，所以 `expected_gate` 全部是 PASS（不是 CLARIFY）。另一個條件下印的值記為 `trap`。

條件種類（`cond_kind`）：硬體／產品版本（version）、參數或開關組合選列（row_select）、軸 1／軸 2（axis）、通訊介面（interface）、運轉模式（mode）、同系列機種差異（variant）、電源電壓（power）。

## 出題方式與閱讀範圍

出題者是 claude_2 派出的獨立出題 agent，題目只依手冊內容出，和系統目前答對或答錯哪些題無關。

- 讀了：`corpus_v3/src/*.md`（oms1/oms2/omj1e/omx-mit/rms1-ss-en/rms1-cal/dev-ss/lc1-ss/m1-ss/bvp-ss-zh 讀了去掉圖說區塊後的全文；afs-ss-en 讀到 p13 開頭，長行截斷；其餘手冊依標題與關鍵字讀相關章節）、`corpus_v3/docs.json`、`corpus_v3/product_registry.json`（開頭部分）；格式參考只讀了 `eval/sibling/README.md`、`build_dev_sibling.py`、`siblib.py` 與 `dev_sibling.jsonl` 前 3 行。
- 沒有讀：任何 `/data/*-sealed`、`gpu_job/`、`reviews/`、`docs/`、其他 eval 題組（包括 `dev_sibling.jsonl` 第 4 行以後與 `items_sibling.py`），也沒有讀任何產品程式。沒有打開來源 PDF。
- 沒有跑任何模型或 RAG。
- 為了避免和 dev_sibling 重複，避開了它 README 列出的主題（DEV SW2 D 版題、CN7 A0X/A1X、DEV Duty OP1、AFS CN3/CN4/CN5-6、OMS2 CAN/ECat、RMS1 外接編碼器、CiA 402 ECat/CAN PDO、09-26 等）。唯一同主題的是 dc-004（DEV SW2），但它考的是 Rev B/C、SW2-1 OFF／SW2-2 ON，版本與撥法都和 ds2-001 相反。dc-008（M1 Duty OP1 表）和 ds2-003（DEV Duty OP1）題型相同，但手冊不同，考的是同一張表內相鄰列。

## 檔案

| 檔案 | 用途 |
|---|---|
| `dev_cond.jsonl` | 30 題（全部 PASS） |
| `items_cond.py` | 題目原稿。每題寫題目、答案說明，以及 gold／trap 的（文件、頁、該行 regex、行數、可選的段內 regex）；引文由程式從 md 抽出 |
| `build_dev_cond.py` | 產生 jsonl 並做檢查；任一檢查失敗就不寫檔。沿用 `eval/sibling/siblib.py` 的切頁與正規化 |

重產：`python3 -B eval/cond/build_dev_cond.py`（印出 `ALL CHECKS PASS 30` 與 sha256；`-B` 避免在 `eval/sibling/` 產生 `__pycache__`）

- `dev_cond.jsonl` sha256：`fc74391bf724eccc7fc1ae489f3aab0a6f30faea0c1d487236245931239eab5a`

## 欄位

`id, question, lang, type, products, expected, gold[{doc_id,page,quote}], trap{doc_id,page,quote}, answer_value, trap_value, expected_gate, notes, cond_kind`

- 欄位與 dev_sibling 相同，另加 `cond_kind`（version | row_select | axis | interface | mode | variant | power | other）。
- `gold` 第一筆是主要答案段落；其餘是另一語言版本，或另一份手冊印同一個值的段落。
- `trap` 只有一筆，和主要 gold 在同一份手冊的同頁或相鄰頁。
- `answer_value`／`trap_value` 是兩段各自引文的子字串。

## 引文規則與檢查

- 引文取自 md 的一行，正規化方式同 siblib：`<br>` 換空白、`|` 換空白、去行首 `#`、空白合併。引文在 corpus 編修註記（`[中英版不一致…]`、`[手冊不一致…]`、`[手冊疑似錯誤…]`、`[原印…]`、`[判讀]` 等）之前截斷；超過 160 字只取前 160 字（答案值一定在內）。
- 有 8 題（dc-009、019、024、025、026、028、029、030）的 gold 與 trap 在 md 的同一行，但在 md 裡是同一格內用 `<br>` 分開的兩行（例如「5000 (參數 01-25 = 41 時)<br>16384 (參數 01-25 = 553 時)」）；沒有打開 PDF 確認版面。這種題的引文只取那一行的那一段（段內 regex）。build 會檢查兩段落在不同的 `<br>`／欄位分段，而且段內沒有編修註記。純粹「同一列不同欄」的情況（例如規格表 24V／48V 兩欄）沒有出題，因為那種 gold 與 trap 是同一段引文。
- `build_dev_cond.py` 逐題檢查：
  1. 每筆 gold／trap 引文都逐字出現在該頁正規化後的文字中，用兩種正規化各比一次。
  2. 主要 gold 引文在該頁只出現一次。
  3. `answer_value` 在主要 gold 引文內、不在 trap 引文內；`trap_value` 在 trap 引文內；兩者不同；gold 引文與 trap 引文不同（以英數字邊界比對）。
  4. id 不重複，共 30 題。
  5. trap 與主要 gold 同一份手冊，頁碼相差不超過 1。
  6. 同一 md 行的 gold／trap 必須在不同的印刷分行。
  7. `cond_kind` 合法；七種條件各至少 4 題；主要 gold 至少 8 份手冊、至少 5 個產品系列；中英比例。
- 引文沒有用專案的 `eval/check_mvp_questions.py` 跑過（不在本次可讀範圍）。
- 每題都另外人工對過 md 該頁：答案值、trap 值、條件與表頭欄序（例如 D1／D0 欄序、Rev D+ 表 SW2-2 在前）。

## 統計

| 項目 | 數量 |
|---|---|
| 題數 | 30 |
| 中文／英文 | 19 / 11 |
| type / expected_gate | fact 30 / PASS 30 |
| 主要 gold 所在手冊 | 18 份 |
| gold 引文總數 | 44 |

| cond_kind | 題數 | 題號 |
|---|---|---|
| version | 4 | dc-001 EV C.02 以前預設調速、dc-002 EV 48V D.02 母線電容、dc-003 EV 變更代碼 R、dc-004 DEV Rev B/C SW2 |
| row_select | 6 | dc-005 DEV 02-14=1 CCW、dc-006 BVP 02-14=1 CW、dc-007 EV 08-15=0 CCW、dc-008 M1 Duty OP1 D1/D0、dc-009 RMS1 01-25=553 解析度、dc-010 DEV 09-17=1 的 000Ch |
| axis | 4 | dc-011 DEV M2 報警寄存器、dc-012 DEV 馬達 2 PDO COB-ID、dc-013 DEV 01-27 RAM、dc-014 DEV 01-22 RAM |
| interface | 4 | dc-015 CiA 402 CAN vs EtherCAT 控制模式、dc-016 OMS1 UART vs CAN pin 2、dc-017 M1 CN6 CAN vs RS485、dc-018 BVP CN2 RS485 vs CAN |
| mode | 4 | dc-019 M1 PWM vs PFM 增益、dc-020 M1 Duty 模式 PWM vs PFM 虛擬電壓、dc-021 OMX MIT 純力矩 vs 純速度封包、dc-022 EV PFM vs 類比 02-03 表 |
| variant | 4 | dc-023 AFS U500RA vs U400RQ 電流、dc-024 AFS 編碼器 vs 霍爾轉速範圍、dc-025 M1 02-02 編碼器 vs 霍爾、dc-026 EV 08-11 ENC vs Hall |
| power | 4 | dc-027 EV 48V vs 24V 功率、dc-028 AFS 1 相 110VAC vs 3 相 220VAC 功率、dc-029 AFS 單相輸入電流、dc-030 EV 48V vs 24V 高速輸入電源 |

| 主要 gold 手冊 | 題數 |
|---|---|
| afs-ss-en | 4 |
| ev-ss-zh、ev-um | 各 3 |
| canopen-en、dev-com-zh、m1-um-en、dev-um-zh、m1-um-zh | 各 2 |
| ev-ss-en、bvp-com-zh、ev-com-en、rms1-cal、dev-ss、canopen-zh、oms1-ss、m1-ss、bvp-ss-zh、omx-mit | 各 1 |

| products 欄 | 題數 |
|---|---|
| EV 8、DEV 7、M1 5、AFS 4、BVP 2、RMS1 1、OMS1 1、OMX 1、未寫產品 1（dc-015，CANopen 說明第 16 章通用的控制模式對 PDO Mapping 表） | 共 8 個系列 |

## 讀手冊時看到的不一致（照原文出題，沒有改 corpus）

1. **canopen 第 11 章 DEV CAN ID（zh p57／en p54）**：Rev D+ 表的欄序是 ID2 (SW2-2) 在前、ID1 (SW2-1) 在後，和 Rev B/C 表相反，所以兩表各列印出的字串一模一樣（`Off On 3 4` 等），只差欄序。dc-004 就是考這個。另外 dev-ss p4 寫「C 版以前」，canopen 寫「Rev B/C」並說 Rev A 由 09-19 設定，兩份手冊對 A 版的範圍寫法不同。
2. **canopen 第 16 章**：16.2 CIA402 ECat 與 16.3 CIA402 CAN 兩節的開頭都寫「當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時」，但同章開頭的對照表（en p91／zh p93）是用控制模式 4／5 選 Mapping；09-26 = 0 的寫法疑似從 16.1 複製。
3. **EV 通訊手冊**用參數 08-15 選位置資料格式，DEV／BVP 通訊手冊用 02-14；dc-007 題目寫的是 08-15。
4. **bvp-com-en p31**：「CW 轉兩圈又 1/4」02-14=1 的範例印成 `upper= (0000h)`，少了十進位的 0（zh p32 是 `0(0000h)`）。
5. **ev-ss-en p2**：規格表把 12V 欄的表頭也印成 `EVDR-K045CQ / EVDR-K045CQE`（與 24V 欄相同）；zh 規格書沒有 12V 欄，也沒有母線電容列（corpus 已註）。p1 版本表 D.02 只寫「7500uF 降到 4500uF」，沒提 48V 機種是 4000 → 3000uF。
6. **ev-um p3**：「產品版本 C.02 標示為 Rev:B Ver: 02」，標籤上的 Rev 字母和產品版本字母不同，容易誤讀成 B 版。
7. **afs-ss-en p2**：額定連續輸入電流兩行的條件「1/3 Phase 220VAC」與「1 Phase 110/220VAC」都包含單相 220VAC，值卻不同（例如 U400R□ 3.5 A vs 5.5 A）。dc-029 改問 110VAC 以避開。
8. **afs-ss-en p1**：型號碼 ⑤ 寫「A: Simplified Model (No Regenerative Discharge and lesser I/O)」，但產品列表 AFSDR-U500RA 的 Regenerative Brake 欄印 O。
9. **dev-com-zh p13**：0012h 列印「M1 當前轉速」，位在 M2 區塊（corpus 已註）。
10. **m1-um**：02-02 在參數表印「調速上限／Speed limit」，本文印「調速下限／Speed Lower Limit」（corpus 已註）；m1-um-zh 速度模式章 p16／p17 的「Vi n_v」「0. 1」帶多餘空白，所以 dc-020 改用 Duty 模式章 p20／p21 同樣的兩式。
11. **canopen-en p50–52**：DEV 範例（10.3–10.8）的表格在 corpus 只剩欄號 `0 1 2 3 4 5 6 7`，資料欄遺失，所以 dc-012 只用 zh 版當 gold。
12. **ev-ss-zh p1**：EVDR-K045CQ 列中英版不一致（en 印 12 VDC、200 W；corpus 已註），dc-027 問的是 48V 列，不受影響。

## 存疑與限制

- 同一格分行的 8 題（見上）不是「另一列」的 trap，而是同格另一行；quote 檢查能分辨兩段，但比整列不同的題容易。
- 版本條件題在手冊裡不多，4 題中有 3 題來自 EV（規格書與使用手冊），1 題是 DEV SW2。
- dc-002 的主要 gold 是整列（同時印 24V、12V、48V 的值與 D.02 前後值），答案 3000 在列內，trap 是 p1 版本表的 D.02 列。
- dc-015 的 products 留空：控制模式 4／5 對 PDO Mapping 的表在 CANopen 說明第 16 章，手冊沒有限定機種；OMX MIT p10 的 01-11 列為第三筆 gold。
- dc-017 的 answer_value 只放 25，CAN H 實際是 25、26 兩腳（expected 有寫）。
