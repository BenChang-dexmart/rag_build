# dev_default：問「預設值／出廠值」的開發題（2026-11-25）

非封存開發題，可以照它修。40 題都在問參數、物件、開關或通訊設定的**預設值**（出廠值、初始值、default、factory setting）。分兩半：

- **A. 24 題 `expected_gate: "PASS"`**：手冊有寫預設值。題目刻意涵蓋手冊印預設的不同寫法（`default_form` a1～a6）。
- **B. 16 題 `expected_gate: "ABSTAIN"`**：手冊沒寫預設值，但附近有一個容易被誤當成預設的數字（建議值、範例值、範圍上下限、撥碼選項、設定步驟的值、另一個介面的固定值）。這個數字記在 `trap`／`trap_value`。正確行為是說手冊沒有列出預設值，並說明附近那個數字其實是什麼。

出題者是 claude_2 派出的獨立出題 agent。出題時：

- 只讀了 `corpus_v3/`（`src/*.md`、`docs.json`、`product_registry.json`），以及 `eval/sibling/README.md`、`eval/sibling/build_dev_sibling.py`、`eval/sibling/siblib.py`、`eval/sibling/items_sibling.py`（只看格式）和 `eval/sibling/dev_sibling.jsonl` 前 3 行。沒有開任何來源 PDF（`驅動器手冊/`）。
- 沒有讀任何 `/data/*-sealed`、`gpu_job/`、`reviews/`、`docs/`、`eval/default_rule/`、其他 eval 題組或任何產品程式。
- 沒有跑模型或 RAG；題目只依手冊內容出，與「系統目前答對哪些」無關。

## 檔案

| 檔案 | 用途 |
|---|---|
| `dev_default.jsonl` | 40 題（PASS 24、ABSTAIN 16） |
| `items_default.py` | 題目原稿：題目、答案說明，以及 gold／trap／other_table 的（文件、頁、該行 regex、第幾個命中）；ABSTAIN 另寫缺席搜尋的文件、關鍵字與旗標排除理由 |
| `build_dev_default.py` | 從 md 抽引文、做檢查並產生 jsonl；任一檢查失敗就不寫檔。重用 `eval/sibling/siblib.py`（依 `<!-- page N -->` 切頁、正規化） |

重產：`python3 eval/default/build_dev_default.py`（印出 `ALL CHECKS PASS 40` 和 sha256）

- `dev_default.jsonl` sha256：`0c69f5b3f5998ae90c6ae734fad92ebf8481f1bdb8aa5486be3c55ab19ae0273`

## 欄位

`id, question, lang, type, products, expected, gold[{doc_id,page,quote}], trap, other_table, answer_value, trap_value, expected_gate, default_form, notes`

- `gold`：PASS 題第一筆是主要答案段落，其餘是另一語言版本或另一份手冊印同一個值的段落。ABSTAIN 題為空陣列。
- `trap`：ABSTAIN 題附近那個容易被誤當預設的段落（`{doc_id,page,quote}`）。PASS 題為 `null`。
- `other_table`：只用在 a5 題。同一本手冊裡同一參數的另一張表（建議設定、設定範圍），那張表沒有預設欄。其他題為 `null`。
- `answer_value`：PASS 題的預設值字串（主要 gold 引文的子字串）。ABSTAIN 題為 `null`。
- `trap_value`：trap 引文裡那個誘人的數字。PASS 題為 `null`。
- `products`：產品名稱（同 dev_sibling 寫法）。CiA 402 通用協定題留空。
- `notes`：PASS 題寫出預設印法與預設欄表頭名；ABSTAIN 題由 build 依實際執行的搜尋自動產生：搜了哪些文件、用什麼關鍵字、各文件命中行數、有哪些旗標以及排除理由。

## `default_form` 分類

| 代碼 | 意思 | 題數 |
|---|---|---|
| a1 | 專用預設欄（預設／初始值／Default…） | 4 |
| a2 | 預設寫在說明格或括號內（「預設值 = 100」「Default: Speed Control Mode」「[SPD-OUT]」「By default, 10,000 steps = 1 index」） | 7 |
| a3 | 縮寫或少見的欄名（`Def.`、列名「Physical Layer(default)」） | 3 |
| a4 | 預設欄只印代碼，意義在選項／範圍格（09-22 = 4 → 1000K、01-11 = 6 → MIT_Mode） | 4 |
| a5 | 同一本手冊兩張表：一張有預設欄，另一張是建議設定或只有範圍；gold 是有預設的那張，另一張記在 `other_table` | 3 |
| a6 | 預設寫在一般文字或改版紀錄裡 | 3 |
| b_recommended | 附近是建議值 | 2 |
| b_example | 附近是範例或截圖裡的值 | 3 |
| b_range | 附近是範圍上下限 | 4 |
| b_setting | 附近是設定步驟要求的值 | 2 |
| b_switch | 附近是撥碼開關的某個選項 | 2 |
| b_other | 附近是另一個介面或另一個物件的固定值 | 3 |

a3 原本也想用「參考值／Reference Value」（canopen 物件表），但手冊沒有定義這一欄就是預設值，所以沒有用它出題，也沒有拿它當 trap。

## 統計

| 項目 | 數量 |
|---|---|
| 題數 | 40（PASS 24／ABSTAIN 16） |
| 中文／英文 | 28／12（PASS 16／8，ABSTAIN 12／4） |
| type | fact 40 |
| gold 引文總數 | 42 |
| products 欄 | EV 6、RMS1 6、AFS 5、BVP 4、DEV 3、OMX 3、LC1 2、M1 2、OMS1 2、OMJ1E 1、OMS2 1、未寫產品 5（CiA 402 通用協定題） |
| 產品系列 | EV、DEV、BVP、AFS、LC1、M1、RMS1、OMSX（OMX/OMS1/OMS2/OMJ1E）共 8 個；另有 CiA 402、CANopen 兩份協定文件（registry 註明不是產品） |

**每本手冊題數**：PASS 題算主要 gold 所在文件，ABSTAIN 題算 trap 所在文件。build 會檢查每本不超過 5 題、至少 8 本、至少 5 個系列。

| 手冊 | 題數 | 手冊 | 題數 |
|---|---|---|---|
| afs-ss-en | 5 | rms1-cal | 5 |
| ev-um | 4 | cia402 | 4 |
| omx-mit | 4 | bvp-com-en | 2 |
| dev-um-zh | 2 | bvp-com-zh | 1 |
| dev-um-en | 1 | ev-ss-zh | 1 |
| ev-com-en | 1 | canopen-en | 1 |
| canopen-zh | 1 | lc1-ss | 1 |
| lc1-com | 1 | m1-ss | 1 |
| m1-um-zh | 1 | rms1-ss-en | 1 |
| oms1-ss | 1 | oms2-ss | 1 |
| omj1e-ss | 1 | | |

共 21 本手冊。

## 引文規則與檢查

- 引文取自 md 的一整行，正規化與 dev_sibling 相同：`<br>` 換成空白、`|` 換成空白、去掉行首 `#`，空白合併。引文在 corpus 編修註記（`[中英版不一致…]`、`[手冊不一致…]`、`[手冊疑似錯誤…]`、`[原印…]`、`[判讀]`、`[依…]`、`[來源遮擋…]`、`[截圖印…]`）之前截斷，因為這些註記不在 PDF 上。表格列**不截長度**，以免切掉預設欄。
- `build_dev_default.py` 的檢查：
  1. 每筆 gold／trap／other_table 引文都逐字出現在該頁正規化後的文字中，用兩種正規化各比一次。
  2. 主要 gold 引文在該頁只出現一次。
  3. PASS：`answer_value` 出現在**每一筆** gold 引文中（另一語言版本可指定該版的寫法，例如 `DefaultIs 0 (Stopped)`）。
  4. PASS 的 a1、a4、a5 題，以及 a3 的兩題表格題（dd-014、dd-015）：從同頁往上找表頭，定位唯一的預設欄（預設／預設值／初始值／Default／Def.…），檢查該列這一格**等於** `answer_value`。短值如 `0`、`4`、`10` 因此不是靠子字串碰巧通過。
  5. ABSTAIN：`gold` 為空、`answer_value` 為 `null`，`trap` 與 `trap_value` 必填，`trap_value` 以英數字邊界出現在 trap 引文中，`expected` 以「手冊沒有」開頭。
  6. ABSTAIN 缺席搜尋：對每題列出的文件（該產品在 corpus 的全部相關文件，有中英版者兩版都搜；EtherCAT／CiA 402 產品加搜 `cia402`；OMSX 產品加搜 canopen 中英版），找出所有命中關鍵字的行。凡是同一行有預設字樣，或該行所在表格的表頭有預設欄而該格有值，就列為旗標。每個旗標都要在原稿寫明排除理由，否則 build 失敗。
  7. 題組層級：id 唯一、40 題、24／16、a1～a6 各至少 3 題、每本手冊至多 5 題、至少 8 本手冊與 5 個系列、中文 25～28 題。
  8. a5 題必有 `other_table`；PASS 題不帶 trap。

## 全 corpus 出現過的「預設」欄名（副產品）

| 欄名／標記 | 是否等於預設值 | 例子（doc p.） |
|---|---|---|
| 預設 | 是 | dev-um-zh p3；bvp-com-zh p19；lc1-com p14；m1-um-zh p3；ev-um p16 |
| 預設值 | 是 | omx-mit p10 |
| 初始值 | 是 | ev-um p12；ev-ss-zh p9；lc1-ss p5；m1-ss p6 |
| Default | 是 | afs-ss-en p14；ev-ss-en p14；bvp-com-en p18；dev-um-en p11；ev-com-en p17 |
| Def. | 是（縮寫） | dev-um-en p3；bvp-com-en p18；dev-com-en p21 |
| 預設功能（接頭表） | 是（端子預設功能） | dev-ss p3；bvp-ss-zh p3 |
| 說明 [預設功能] | 是，預設功能寫在說明格方括號內 | lc1-ss p2；m1-ss p3 |
| 說明 (預設功能)／Description (Default Function)／Default Function | 是（端子預設功能） | ev-ss-zh p6；afs-ss-en p8；ev-ss-en p8 |
| Description [Default]／Default（接頭表） | 是（端子預設功能） | m1-um-en p6；bvp-ss-en p3；dev-um-en p8 |
| 預設對應 / … 設定方式 | 是（運轉資料出廠對應） | ev-ss-zh p9 |
| 列名「(default)」：Physical Layer(default)／物理層(預設) | 是（只限那一列） | afs-ss-en p3；ev-ss-zh p3；ev-um p39 |
| 「[ ]: Default」方括號標記 | 是（括起來的選項是預設） | afs-ss-en p2、p3 |
| 預設最小值／預設最大值 | **不是**單一預設值，是 MIT 編碼範圍上下限 | omx-mit p5 |
| Default range／出廠設定範圍 | **不是**預設值，是範圍 | bvp-com-en p31、p38；ev-com-en p25；dev-com-en p40；dev-com-zh p32 |
| 參考值／Reference Value | 手冊沒有定義，**不能**當預設 | canopen-zh p39；canopen-en p37 |
| Example Value | 範例值 | canopen-en p62；canopen-zh p65 |
| 建議設定 | 建議值，不是預設 | ev-um p20、p27 |
| 設定值（校正手法） | 校正時要設定的值，不是預設 | rms1-cal p2 |
| 文字「預設值 = …」（說明格） | 是 | rms1-cal p5；cia402 p14 |
| 文字「Default value = …」（canopen 17.11 TwinCAT 步驟） | **不是**出廠值：是 DEV（I04）設定步驟要設的值，與 DEV 手冊的預設不同（見下節第 2 點） | canopen-zh p149；canopen-en p145 |

## 出題時發現的手冊不一致

以下除第 8～10 點外，corpus 都沒有編修註記。

1. **DEV Duty 單位**：dev-um-zh p17／dev-um-en p16 的 03-05～03-08 寫 `0 ~ 1000 (1=0.01%)`，Duty 模式運轉資料表 dev-um-zh p24 寫 `0 to 1000 [0.1%]`。dd-003 的 expected 兩種都列出。
2. **canopen 17.11 TwinCAT 步驟的「預設值」**（zh p149、en p145）：這節是 DEV（I04）兩軸的設定步驟（17.11.2「I04 兩軸測試」、參數名「M1 控制模式」）。它寫 01-11 = 5 (CIA402_CAN)「預設值 = 5」、09-32 = 1 (CAN)「預設值 = 1」，但 DEV 自己的手冊是 01-11 預設 0（選項只有 0／1／2，dev-com-zh p22、dev-um-zh p18）、09-32 預設 0 = RS485（dev-com-zh p29）。所以這裡的「預設值」應該是「要設定的值」，不是出廠值。（omx-mit p10 的 01-11 預設 6 是 OMX 產品，不衝突。）
3. **09-22 在 DEV 是保留**：17.11 要 DEV 設「09-22 CAN Baud-Rate = 4 (1000K)」，但 DEV 通訊手冊 09-22～09-25 是「保留」，DEV 的 CAN 鮑率在 09-20（dev-com-zh p28，預設 4 = 1000K）。BVP 才是 09-22 = CAN Baud-Rate。這是 DEV 這一側的真實衝突。
4. **EV 09-13 RS-485 通訊異常次數**：範圍 `1 ~ 10 次`，預設 `0`（ev-um p39），預設不在範圍內。
5. **EV 類比調速初始設定公式**：ev-um p19 寫「目標轉速 = (設定電壓 – 0.1VDC) × 708 + 100 r/min」，但同頁 02-07 OFFSET 對應轉速初始值是 85，不是 100。
6. **EV 通訊協定怎麼切換**：ev-um p39 與 ev-ss-zh p3 寫「可以參數設定」，ev-ss-en p3 寫「set by switch」，開關表又是 SW2 No.5 決定 RTU／ASCII。
7. **EV 04-01 加速時間範圍**：ev-ss-zh p9、ev-um p28 是 `1 ~ 100`，ev-um p48 一覽表是 `2 ~ 100`；預設都是 10。
8. （已有註記）M1 05-10／05-11 英文版範圍印成 1,500–63,000／1,500–60,000（m1-um-en p4）。
9. （已有註記）DEV／BVP Multi-drive 轉速資料：中文版 0～4000 無號，英文版 −4000～4000 有號。
10. （已有註記）EV 規格書預設轉速設定方式中英版不同；canopen-zh p117 6082h 單位寫成加速度單位。

## 存疑與限制

- **引文沒有用專案自己的 checker 跑過**（`eval/check_mvp_questions.py` 在禁止閱讀範圍內）。只用本目錄 build 的兩種正規化比對過。最可能不符的是跨 `<br>` 的引文與整列保留的長表格列。
- CiA 402 的 ABSTAIN 題（dd-029 6072h、dd-034 6083h、dd-038 6060h、dd-040 605Ah）另外查過 canopen 中英版：這幾個物件只出現在第 17 章 5 欄物件表（沒有參考值／Example Value 欄），所以缺席搜尋沒有略過任何「參考值」欄。
- **缺席搜尋靠關鍵字**：ABSTAIN 題的「手冊沒寫預設」是以 regex 掃描相關文件，加上表頭預設欄判斷得出，旗標都已人工排除。如果某處用完全不同的說法寫了預設（不含關鍵字），可能漏掉。每題的搜尋範圍與關鍵字都寫在 `notes`。
- **dd-037（OMS2 終端電阻）、dd-039（AFS 終端電阻）**：手冊沒寫開關出廠位置。實機出廠可能有固定位置，但手冊沒寫，所以題目 gate 是 ABSTAIN。
- **dd-027、dd-028（OMX_Calibration 截圖值）**：截圖的 6 A、5 可能就是工具的初值，但工作紀錄寫「已載入上次參數設定」，附錄參數說明也沒有這兩項的預設，所以當作範例值。
- **dd-032（OMS1 KT）**：手冊有寫「預設值依機種不同」，只是沒有 OMS1 的數值。理想回答是說明「依機種，手冊沒列 OMS1 的值」，不要回答 1000。
- **dd-023（BVP 1017h）**：答案要兩步：1017h 上電取 09-29，09-29 預設 0（關閉）。
- **dd-021（M1 Y0）**：只列 m1-ss p3 一筆 gold；p7 06-17 初始值 1（= SPD-OUT）一致，但引文只含代碼 1，子字串檢查無意義，所以沒有列入。
- **dd-022（M1 05-10）**：英文版該列在預設值前有編修註記，引文截斷後不含 6300，所以只列中文版 gold。
- 引文較長：表格列不截長度，部分引文超過 200 字（例如 dd-009 的 AFS F.00 改版列、dd-039 的 SW1 列）。
