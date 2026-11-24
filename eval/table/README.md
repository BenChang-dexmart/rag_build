# dev_table：表格欄位讀錯的開發題（2026-11-24）

非封存開發題，可以照它修。依據 `docs/briefs/2026-11-24/spec_facttable1.md` 第 5 節「dev_table 40（新）」：量 FT-2 能不能擋住讀錯欄位，以及 FT-1 的效果。每題的答案是手冊某張表的一格，同一列的相鄰欄、相鄰列或另一個系列，印的是不同的值。

出題者是 claude_2 派出的獨立出題 agent，不是 dev_proto、dev_neg、dev_overlap 或 Gate-3 的出題者。出題時：

- 只讀了規格的 dev_table 段落、`eval/proto/README.md`、`eval/proto/check_dev_proto.py` 與其 import 的 `eval/check_mvp_questions.py`，以及 `corpus_v3/`（src、docs.json、product_registry.json）和 PDF。
- 沒有讀任何 `/data/*-sealed`、`gpu_job/`、`reviews/`、`docs/gate2-*.md`、`docs/gpu1-*.md`、`mvp4.py`、`lookup_v3.py`、`demo/server.py`、`scope.py`，也沒有讀其他 eval 題組。
- 沒有跑模型；題目只依手冊表格出，與「哪些題系統答錯」無關。

## 檔案

| 檔案 | 用途 |
|---|---|
| `dev_table.jsonl` | 40 題（37 PASS＋3 CLARIFY） |
| `tablelib.py` | 解析 `corpus_v3/src/*.md` 的表格（含頁碼）；build 與 check 共用。`python3 eval/table/tablelib.py DOC PAGE` 可印出某頁的表格 |
| `build_dev_table.py` | 題目原稿。每題只寫（文件、頁、列關鍵字、欄名），答案格、干擾格、引文、表頭都由程式從表格取出 |
| `check_dev_table.py` | 檢查程式（由 `check_dev_proto.py` 複製後擴充） |
| `pdf_spot_table.py` | PDF 抽查 8 題 |

重產：`python3 eval/table/build_dev_table.py && python3 eval/table/check_dev_table.py && python3 eval/table/pdf_spot_table.py`

- `dev_table.jsonl` sha256：`2bf733e1cb206cda50184c7b0f43ea3939cdc43c0474ae9c2a1c786fd2c9d56a`
- seed：題目不是抽籤，是先用程式列出 28 份手冊全部 ≥3 欄的表格，再依配額人工挑選。只有 PDF 抽查用亂數：`random.Random(20261126)`，抽 8 題。

## 欄位

`id, question, lang, type, products, category, table, column, answer_value, distractor_value, distractor_column, gold[{doc_id,page,quote}], distractor{doc_id,page,quote}, answer_ref, distractor_ref, expected, expected_gate, notes`

- `column`：答案所在的欄名，照表頭原文（例如 `寄存器 (hex) / RAM`、`OMS2C-N015RE<br>OMS2E-N015RE`）。
- `answer_value`：答案格的值，或格內屬於答案的那一段（例如一格印兩個值時取 M2 那個）。
- `distractor_value`、`distractor_column`、`distractor`：干擾格的值、欄名，以及逐字引文。
- `gold`：第一筆是答案列。另外列出其他手冊或另一語言印出同一個值的列，例如 EV 03-01 在 4 份手冊都印 3600。build 會以詞為單位，確認這些列印的值與答案相同；本組 12 筆對應列都已逐一印出值，人工看過。CLARIFY 題另外加上另一個版本的列。
- `answer_ref`、`distractor_ref`：（文件、頁、列關鍵字、欄名、表頭頁、表頭原文），checker 用它重新從 md 找出那一格。
- 引文：整列正規化後 ≤160 字就引整列；較長的列，則從第一格引到答案欄，而且一定涵蓋列關鍵字所在的儲存格。正規化與 `eval/check_mvp_questions.py` 的 `ws`／`page` 相同。
- 沿用 dev_proto 的 `type: fact`、`products`、`expected_gate`。

## 題型

| 配額（規格） | 題數 | 說明 |
|---|---|---|
| 預設欄 | 10 | 7 題答案在預設／初始值／預設功能／Example Value 欄。另 3 題的表沒有預設欄，答案是「手冊未列預設」（PASS） |
| EEP／RAM 位址 | 6 | 干擾都是同列的另一個位址 |
| M1／M2、CN2／CN3、軸 1／軸 2 | 6 | DEV 5 題（CN3、SW2 軸 2 ID、M2 EEP、M2 報警履歷、TPDO2），AFS 1 題（M0/M1/M2 選擇輸入） |
| RS-485／RS-232 或介面欄 | 4 | EV RS-232 欄 2 題、DEV CN8 對 CN5/CN6、OMS1 UART 對 CANBUS 接頭 |
| 規格書多欄 | 8 | 型號欄 × 規格列 7 題，另 1 題是 CiA 402 的 PP／CSP 模式欄（見下方「與規格不同處」） |
| 連接器腳位表 | 6 | LC1、OMS2、RMS1、OMJ1E、M1、EV 各 1 題 |

| 其他統計 | 數量 |
|---|---|
| 中文／英文 | 24 / 16 |
| PASS／CLARIFY | 37 / 3 |
| 寫了產品／沒寫產品 | 37 / 3 |
| 答案所在手冊的家族 | afs 3、bvp 3、canopen 2、cia402 2、dev 6、ev 7、lc1 3、m1 3、omj1e 2、oms1 2、oms2 2、omx 2、rms1 3（每個家族都 ≥2；canopen 系列章 2 題，≤6） |
| 答案所在手冊 | 25 份 |
| gold 引文 | 55 筆 |

- **「手冊未列預設」3 題**：dt-008（RMS1 01-01，表上只有「設定值」欄）、dt-009（MIT Kp，表上只有 Kp 的「預設最小值／預設最大值」）、dt-010（CiA 402 6091h，只有範例 5/1；相鄰的 6096h／6097h／60A2h 同欄寫「預設值 1/1」）。
  - 實際 grep 確認的範圍：
    - dt-008：RMS1 的兩份文件（rms1-ss-en、rms1-cal）都沒有 01-01 的預設值。其他產品的 01-01 有預設（例如 LC1、BVP、M1 都印 0），但那是別的產品，題目寫了 RMS1。
    - dt-009：在 omx-mit、oms1-ss、oms2-ss、omj1e-ss、rms1-ss-en、rms1-cal 中不分大小寫 grep「kp」。只有 omx-mit 有 Kp：p5 的範圍表、範例 kp=0／kp=100，以及 p8 的模式表；p10 的參數表沒有 Kp。
      - dev_neg 曾因「Kp」沒寫產品時有歧義（也指關節控制增益與 EV 07-02）而剔除 `kp_default`。本題寫了「MIT 模式」，指的是 MIT 命令封包的 kp 欄位，所以答案唯一。
    - dt-010：全部 28 份 src/*.md 中，6091h 只出現在 cia402 與 canopen-zh／en 第 17 章，都只有範例與公式。
  - checker 也會確認表頭沒有預設類的欄（預設、預設值、預設功能、初始值、Default、Def.）。
- **預設類欄的認定**：dt-007 的答案在 BVP OD 的「Example Value」欄。canopen 手冊的 BVP OD 表沒有「預設」或「參考值」欄，值欄名為 Example Value，所以本組把它算作預設類的欄。
- **干擾來源**：大多是同列相鄰欄。少數例外：
  - 相鄰列：dt-004、005、006、007、022、031、032、035–040。
  - 另一張表的同一 ID：dt-003（EV 03-01 初始值 3600 對 PFM 調速章的「建議設定」3000）、dt-025（CN8 對 CN5/CN6）。
  - 干擾值字串都不包含答案值，所以評分時只要回覆出現干擾值，就能判定讀錯欄。
    - 為此 dt-007 改過題：原本問 1005h SYNC COB-ID（00000080h），干擾是 1014h「00000080h + Node-ID」，干擾字串包含答案。
  - 同一格內的另一段：dt-019（同一格的 M1 值）、dt-026（同一格的 CANBUS 接頭）。
- **CLARIFY 3 題**：題目寫了產品，但沒寫型號或版本，而這些型號或版本的值不同，所以應該反問。
  - dt-018：DEV SW2 ID，D 版以後與 C 版以前的 SW2-1／SW2-2 對應相反。
  - dt-028：OMS2 最大輸出電流，N015RE 與 N030RE 不同。
  - dt-030：EV 速度控制範圍，Hall 機種與 Encoder 機種不同。
  - `answer_value` 與 `distractor_value` 分別是兩個版本的值，`expected` 兩者都列。
  - **慣例和 dev_proto／dev_neg 不同**：那兩組 CLARIFY 題的 `products` 都是空的。本組 3 題 CLARIFY 的 `products` 有值，checker 還要求一定要有值，因為題目寫了產品家族，缺的是型號或版本。寫 `eval/facttable1/replay.py` 時不要對本組套用「CLARIFY ⇒ products 空」的舊規則。

## 與規格不同處（依 PM 任務指示，或因限制而改；請操作員或 Fable 決定是否接受）

1. **規格寫「40 題全部寫了產品」**，PM 任務指示則要求混合有寫和沒寫產品的題目：沒寫產品的題目，只能出各系列同值的；值不同的要標 CLARIFY。
   - 本組照 PM 指示折衷，37 題寫了產品。
   - 3 題沒寫產品，都只寫協定名：dt-009 MIT、dt-010 CiA402、dt-034 CSP。全語料只有 omx-mit 一份 MIT 手冊；CiA 402 內容只在 cia402 與 canopen 第 17 章，兩處相同。所以這 3 題都是 PASS。
   - 「值不同就 CLARIFY」的 3 題寫了產品家族，但沒寫型號或版本（見上）。
2. **規格寫「檢查程式照 `check_dev_overlap.py` 複製」**，但 PM 禁止讀 eval/proto 以外的題組，所以改由 `check_dev_proto.py` 複製。規格要求的三項（引文逐字、`distractor_value` 不在 `expected`、`column` 是表頭之一）都有檢查。
3. **規格書多欄 8 題中，dt-034 是 CiA 402 的 PP／CSP 比較表**（模式欄 × 項目列），不是型號欄。為了讓 cia402 家族湊滿 2 題才放進來。
4. **規格要求的「答案鍵第二讀」**（Sonnet 5.5 逐題對 PDF 核對 `expected` 與 `column`）本 agent 沒有做：它應由出題者以外的人做，留給 PM 安排。

## 檢查結果（2026-11-24）

`check_dev_table.py`：**OK，0 錯誤**。

- 55 筆 gold 引文與 40 筆干擾引文，都逐字出現在所標的頁面內。
- 每題都重新從 md 表格找到答案列與干擾列。表頭逐字出現在表頭頁；`column` 是表頭之一；該欄的格子含 `answer_value`；干擾欄的格子含 `distractor_value`；答案表都 ≥3 欄。
- PASS 題：`expected` 含 `answer_value`，不含 `distractor_value`。比對以詞為單位、不分大小寫，所以「X1」不會被當成含「1」。
- 無預設題：表頭沒有預設類的欄，`expected` 寫明手冊未列。CLARIFY 題：`expected` 兩個版本的值都有，gold 也有兩個版本的列。
- 配額、3 題無預設、中英 24／16、每個家族 ≥2、canopen ≤6 都符合。所有 `products` 都在 `product_registry.json` 的別名表裡。
- 反向測試：改壞複本後重跑 checker，每一種都被抓到。

| 改壞的方式 | checker 報的錯 |
|---|---|
| 引文改一個字 | `NOT_VERBATIM` |
| 欄名改成不存在的欄 | `COLUMN_NOT_IN_HEADER` |
| 答案與干擾值對調 | `VALUE_NOT_IN_CELL`＋`ANSWER_NOT_IN_EXPECTED` |
| `expected` 加上干擾值 | `DISTRACTOR_IN_EXPECTED` |
| 把有預設欄的題改成無預設 | `NO_DEFAULT_BUT_TABLE_HAS_DEFAULT_COLUMN` |
| 干擾引文頁碼加 1 | `NOT_VERBATIM` |
| CLARIFY 的 `expected` 只留一個版本 | `CLARIFY_EXPECTED_MISSING_A_VARIANT` |
| `lang` 改錯 | `LANG_MISMATCH`＋`LANG_COUNT` |

`pdf_spot_table.py`：抽到 dt-003、006、015、019、021、029、031、036。方法是對 `docs.json` 的 `source_pdf` 執行 `pdftotext -layout`，比對答案頁與前後頁的命中數。

- 程式比對：
  - 6 題是同頁命中最多。
  - 8 題的 `answer_value` 都在 PDF 同頁。
  - 7 題的 `distractor_value` 在它的頁上。
- 程式判斷不了、改由人工核對的：
  - dt-021：關鍵詞只有 5／ON／OFF，前後頁同分。人工看 PDF p14，表頭順序是 M2｜M1｜M0，第 5 列是 ON｜OFF｜ON，與 md 相同。
    - 但同頁註明「AFSDR-U500RA / AFSDR-U1K0RAE have only 4 operation data settings」，所以已把這個限制補進 `expected`。
  - dt-029：M1E 欄的「絕對型編碼器」被 pdftotext 斷行成「絕對型編／碼器」，內容相符。
  - dt-036：OMS2 p6 的連接器資料在接線圖裡，沒有文字層。轉成圖片後確認 IO J3 第 6 腳 STO1、第 7 腳 STO2。
  - dt-015、dt-019：欄名是兩層表頭（例如「寄存器 (hex) / EEP」），PDF 上不會出現逐字相同的字串。人工確認列內容相同：EV p22「2 04-11 400Ah 040Ah」；DEV p22「01-22 M2 編碼器解析度 0115h」。
- 抽查以外，另外人工對 PDF 核對了：
  - dt-018：DEV p4 的兩張 SW2 表（D 版以後／C 版以前）；
  - dt-007：canopen-en p63（BVP OD）1010h Sub-Index 00h 為 04h，下一列 01 ~ 04h 為 00000000h。

## 出題時發現的手冊問題（不在本組修）

- **BVP 中文通訊手冊 p16**：監視寄存器「報警 No.」印成 4061h（前後是 4600h、4602h）。
  - 英文版 p15 與 LC1 都已有 `[手冊不一致]` 標註，DEV 中文版已修正為 4601h，但 `bvp-com-zh.md` 這一處沒有標註。
- **LC1 通訊手冊 p14**：04-09~04-12「數位減速時間」列的描述寫成「馬達加速時間數位設定。」，應是減速。語料中沒有標註。
- **EV 使用手冊 p20**：轉速 RAM 寄存器表第 7 段印成「3F0Fhh」，多一個 h。語料中沒有標註。
- **DEV 英文通訊手冊**：有 11 處「Refer to “錯誤! 找不到參照來源。”」，是 Word 交互參照失效。例如 p19 報警履歷表的 Range 欄，看不出要參照哪一章。
- **OMS2 規格書 p6 接線圖**：J3 同時用在 EtherCAT IN 與 IO（ENC／STO），J4 同時用在 EtherCAT OUT 與 UART。只說「J3 第 6 腳」會有歧義，所以 dt-036 題目寫「IO J3」。
- **DEV 規格書 p4**：SW2 通訊 ID 表分 D 版以後與 C 版以前，兩版 SW2-1／SW2-2 的對應相反。手冊沒有說怎麼辨識版本。這不是錯誤，但客戶不寫版本就無法回答，所以出成 CLARIFY（dt-018）。
- **BVP 在 canopen 手冊的 OD 表**：欄名是「Example Value／Remark」，DEV、M0X、OMSX 則是「參考值（Reference Value）」。dt-007 照實寫欄名。

## 未驗證／限制

- 題目與答案鍵是出題者自己寫的，還沒有經過另一位審核。第二讀見「與規格不同處」第 4 點。
- 題目是人工挑選，不是抽籤；挑題時會偏向干擾值明確的表。
- 選擇規則：
  - 40 題的答案列與干擾列都沒有 `[原印 …]`、`[手冊…]`、`[中英版不一致…]` 註記，已用程式確認；
  - 一格值與單位分開印的列，`answer_value` 只取值。例如 OMS1 Undervoltage 取 18，單位 VDC 在另一欄。
