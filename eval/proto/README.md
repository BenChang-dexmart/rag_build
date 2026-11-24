# dev_proto：只靠協定手冊回答的開發題（2026-11-24）

非封存開發題，可以照它修。依據 `reviews/2026-11-24-fable-Gate2-next.md` 第 3 點：現有開發題的協定題都寫了協定名稱，沒有「不寫產品、不寫協定名稱」或「寫了產品但答案在共用 CANopen 手冊」的題目。檔案依 PM 任務指示放在 `eval/proto/`（review 寫的是 `eval/answer1/`），題型配額也照 PM 指示，不照 review (A) 的 10 題查表／10 題計算配額。

出題時沒有讀任何 `/data/*-sealed` 檔案、`docs/gate2-miss-classes-2026-11-24.md`、grades 或 miss_classes 檔；沒有跑模型；題目只依抽到的頁面內容出，與「哪些題系統答錯」無關。

## 檔案

| 檔案 | 用途 |
|---|---|
| `dev_proto.jsonl` | 78 題（68 正例＋5 ABSTAIN＋5 CLARIFY） |
| `sample_pages.py` | 抽頁程式（固定 seed） |
| `build_dev_proto.py` | 題目原稿；產生 `dev_proto.jsonl`，並自動補上 twin 引文 |
| `check_dev_proto.py` | 引文與格式檢查，印出題型統計 |
| `pdf_spot.py` | 對 PDF 抽查 10 題 |

重產：`python3 eval/proto/build_dev_proto.py && python3 eval/proto/check_dev_proto.py`

## 抽頁方式

- 手冊：`canopen-zh`（173 頁）、`canopen-en`（169 頁）、`cia402`（55 頁），頁數取自 `corpus_v3/docs.json`。
- `random.Random(20261124)`。每本手冊切成 K 個等寬區段，每段抽 1 頁：canopen-zh 45 段、canopen-en 10 段、cia402 15 段。
- 抽到的頁正規化後少於 120 字，就改用同一段的下一頁，再不行就往前找。整段都沒有可用頁時，跳過這一段。
  - 被跳過的有 canopen-zh 第 1–3 頁與 cia402 第 1–3 頁（封面與目錄）。
- 人工替換 1 頁：canopen-zh 第 156 頁只有 TwinCAT 截圖、沒有可問的事實，改用同段的第 157 頁。這項替換寫在 `sample_pages.py` 的 `MANUAL_NEXT`，重跑會得到同樣結果。
- 結果：canopen-zh 44 頁、canopen-en 10 頁、cia402 14 頁，共 68 頁。每頁出 1 題正例，該頁是這題的第一筆 gold。

## 題型

| 項目 | 數量 |
|---|---|
| 正例（`expected_gate: PASS`、`type: fact`） | 68 |
| — 不寫產品、也不寫協定名稱（不含 `corpus_v3/product_registry.json` 裡 canopen／cia402／omx 的任何別名，包括 SDO／PDO／NMT，也不含 MIT） | 35 |
| — 不寫產品，但寫了協定名稱 | 17 |
| — 寫了產品型號，答案在共用 CANopen 手冊 | 16 |
| ABSTAIN（`type: no_data`，手冊沒寫） | 5 |
| CLARIFY（`type: fact`，答案依產品而不同，題目沒寫產品） | 5 |
| 英文題（canopen-en 10 題＋負例 2 題） | 12 |

- **寫了產品的 16 題**：都來自 canopen 手冊的產品章節（DEV／M0X／BVP／OMSX OD 與 DEV 範例）。題目用手冊裡實際出現的名稱：`DEV`、`M0X`、`BVP`、`BVPC-F190CE`、`OMS1`、`OMS1C-N010RE`。
  - 除了 `M0X`，其餘都在 `corpus_v3/product_registry.json` 的別名表裡，checker 會印出 `products_not_in_registry`。
  - 這些物件（例如 1017h、3033h、1A02h、300Ah、3046h、305Bh）以 grep 確認只出現在 canopen-zh／en，產品自己的手冊裡沒有，所以答案只在共用手冊。
- **不寫產品的題目**：只從與產品無關的章節出，包括 ch 2–8、15–17 與 cia402。產品章節的頁面一律寫產品名，不會出成沒寫產品卻其實要反問的題。
  - 第 16 章 3 題（dp-024／025／026）引用的列，已用程式逐列比對 DEV／BVP／OMSX 章節同一個 index、sub-index、09-26 子表，內容一致。
  - 但 DEV 的 RPDO3 多一項，所以 dp-024 問的是「前兩個項目」。
- **twin 引文**：canopen-zh 第 17 章與 cia402 內容重複。若引文逐字出現在另一本，會把那一頁一併列入 gold，共 34 筆，避免引用另一本被算成沒命中。
- **ABSTAIN**：題目是 LSS、CAN FD、EtherCAT Distributed Clock、SDO block transfer、匯流排長度。`abstain_terms` 的每個詞都已確認不出現在全部 28 份 `corpus_v3/src/*.md`，不分大小寫，由 checker 自動驗證。
  - 另外人工看過近似詞：「線長」只出現在剝線長度；canopen 手冊只在 abort code 表提到「block mode only」，沒有 block transfer 的段數。
- **CLARIFY**：題目是 1008h 設備名稱、1002h 參考值、1003h 錯誤碼格式、100Ah 韌體版本字串、09-26=1 時 1601h 的第一項。`gold` 列出每個候選產品各自的引文，至少來自 2 個不同頁面，內容也不同。
- 欄位：`id, question, lang, type, products, gold[{doc_id,page,quote}], expected, expected_gate, notes`，ABSTAIN 題另有 `abstain_terms`。
  - 欄位沿用 `eval/graph1/dev_g3.jsonl`／`dev_g5.jsonl`（`type: fact`），`products` 與 `no_data` 沿用 `eval/reason1/ai_dev.jsonl`。
  - 那些檔沒有反問題的慣例，所以每題都加了 `expected_gate`（PASS／ABSTAIN／CLARIFY）。

## 檢查結果（2026-11-24）

`check_dev_proto.py`：**OK，0 錯誤**。

- 128 筆 gold 引文都逐字出現在所標的頁面內。正規化方式與 `eval/check_mvp_questions.py` 的 `ws`／`page` 相同（它 import 的就是這兩個函式）。
- 其他檢查也都通過：id 從 dp-001 起連號、`lang` 與題目有無中文字一致、頁碼在範圍內、正例的第一筆 gold 都是抽到的頁、ABSTAIN 詞在全語料都沒出現、CLARIFY 的形狀正確。
- 反向測試：故意把一條引文改錯字、把一個頁碼加 1、把 ABSTAIN 詞換成 `Node-ID`，checker 分別報出 `NOT_VERBATIM`、`NOT_SAMPLED_PAGE`、`ABSTAIN_TERM_FOUND`，可見檢查有效。

`pdf_spot.py`（以同一個 seed 抽 10 題正例：dp-001、006、011、018、023、029、032、049、060、061）：

- 對 `docs.json` 的 `source_pdf` 執行 `pdftotext -f N -l N`，比對第一筆 gold 引文的關鍵詞有沒有出現。
- 10 題都是**同一頁命中最多**（例如 dp-029：前一頁 0、同頁 6／6、後一頁 0；dp-006：4／9／3），md 頁碼標記與 PDF 頁碼對齊，沒有位移。
- 我另外人工核對了幾處：
  - dp-018：PDF 第 72 頁有 BVP 的 09-26=1 表格（「Reserved for BVP」、1601h）。
  - dp-023：PDF 第 91 頁有「P.S. 目前僅 OMS1 支援此指」。
  - dp-061：PDF 第 26 頁有「超出 Position demand ± 此值會開始計…」。這裡 pdftotext 的輸出是「計圍時」、md 是「計時」，推測是 PDF 抽字的問題，未進一步確認。
- 比對看的是內容，不是逐字，因為表格經 pdftotext 排版後不會和 md 逐字相同。

## 未驗證／限制

- 題目與答案鍵（`expected`）是出題者自己寫的，還沒有經過另一位審核。
- 刻意避開手冊前後不一致的地方，因此沒出 Inhibit time 單位的題（0.1 ms 與 0.1 us 混用），也沒出 PT 模式 6071h 的單位題（千分之額定電流與額定扭矩混用）。
- `M0X` 是手冊的章節名稱（「M0X OD」），不在 `corpus_v3/product_registry.json` 的別名表裡。
  - 它的 1008h 範例是 "01-M1S-K010R"，可能就是 M1，但手冊沒有明說，所以沒有改名。
  - 因此 dp-015、dp-016、dp-048 這 3 題同時在測路由能不能辨識這個名稱，不只是測共用手冊的檢索。

# dev_neg：反問、拒答與對照題（2026-11-24）

非封存開發題，給答題閘門調整用。依據 `reviews/2026-11-24-fable-Simplify1-cpu3.md`「情況三之後」：`dev_proto.jsonl` 只有 5 題 CLARIFY、5 題 ABSTAIN，太少，用它調閘門有答錯事實的風險。本組由另一位出題者（claude_2 派出的獨立出題 agent）出題，題型照 PM 指示：16 CLARIFY、14 ABSTAIN、10 題 PASS 對照。

出題時沒有讀任何 `/data/*-sealed`、`gpu_job/`、`docs/gate2-*.md`、`docs/gpu1*`、judge 輸出，也沒有讀上面那份以外的 review；`dev_proto.jsonl` 只用來避開重複題目。沒有跑模型；題目只依手冊內容出。

## 檔案

| 檔案 | 用途 |
|---|---|
| `dev_neg.jsonl` | 40 題（16 CLARIFY＋14 ABSTAIN＋10 PASS） |
| `sample_neg.py` | 建題池並抽題（固定 seed），排除清單寫在程式裡 |
| `build_dev_neg.py` | 題目原稿；引文以 regex 從 md 取整行，產生 `dev_neg.jsonl` |
| `check_dev_neg.py` | 檢查程式（由 `check_dev_proto.py` 複製後擴充） |
| `pdf_spot_neg.py` | PDF 抽查 8 題，並在 28 份 PDF 全文搜尋拒答詞 |

重產：`python3 eval/proto/build_dev_neg.py && python3 eval/proto/check_dev_neg.py && python3 eval/proto/pdf_spot_neg.py`

- `dev_neg.jsonl` sha256：`22f6c97fab5a06d6d8b2530af61195ef6b157207073ff14015ba51c1b89c40ad`

## 抽題方式（`sample_neg.py`，`random.Random(20261125)`）

每個題池先整個洗牌，再依序取前 N 個沒有被排除的項目。因此排除一項時，只是由洗牌順序的下一項遞補，其他題池的抽法不受影響。

- **CANopen 物件字典題池（程式產生）**
  - 解析 canopen-zh 與 canopen-en 的 DEV、M0X、BVP、OMSX OD 章，以及 16.1 MultiCMD PDO Mapping。M0X 章 12.2.2 寫「參考 Dexmart PDO Mapping」，所以 16.1 同時代表 M0X 與通用章。
  - 每列的鍵是（09-26 情境, Index, Sub-Index）。跨頁斷開的列會合併。
  - OD_DIFF：參考值在系列之間不同，或 zh 各章的備註不同。依（情境, Index）分組，共 10 組，抽 8 組出 CLARIFY。
  - OD_SAME：四個系列都有這一列，存取、型別、參考值在 8 個章節都相同（忽略空白），而且下列備註都一致：
    - canopen-zh 的 zh 各章之間；
    - canopen-en 的 DEV、M0X、OMSX 章之間；
    - 兩本手冊的 BVP 章之間（BVP 章兩本都是英文）。
  - OD_SAME 依 Index 分組，共 32 組，抽 5 組出 PASS。
  - 排除（`EXCLUDE_OD`）：
    - dev_proto 已用過的物件：1002h、1003h、1008h、100Ah、1014h、1017h、3007h、304Ah、3014h、305Bh、3047h，以及 09-26=1 的 1601h；
    - 1400h、1800h：Inhibit time 單位在各章之間 0.1us 與 0.1ms 互換，像是筆誤，不是系列差異；
    - 1A03h：與 dp-025 衝突，見下文。
- **產品手冊題池（人工分類）**
  - `PRODUCT_DIFF` 10 項，抽 8 項出 CLARIFY；`PRODUCT_SAME` 8 項，抽 5 項出 PASS。
  - 每項都先在全部 28 份 src/*.md grep，讀過每一處命中，才分到 DIFF 或 SAME。
  - 抽籤前就剔除的項目寫在程式註解：過壓／低壓報警（EV 中英不一致，LC1 05-12 與規格書不符）、05-03、磁鐵厚度與直徑（RMS1 磁環不同）、09-26 預設值。
  - 抽到後才剔除、由下一項遞補的寫在 `EXCLUDE_PRODUCT`：
    - `analog_input`：DEV 規格書寫 0~5V，但參數 02-09 可選 0~10V；BVP 中英 p4 也不一致。
    - `kp_default`：「Kp」也指 MIT 與關節控制的增益，EV 的 07-02 又是另一種資料，不寫產品時答案不唯一。
- **ABSTAIN 錨點頁**：在 canopen-zh 6 段、cia402 3 段、omx-mit 2 段、oms1／oms2／omj1e 規格書各 1 段，每段抽 1 頁，頁內少於 120 字就往後換頁。
  - 每題是該頁主題的近似問題，答案手冊都沒有寫。錨點頁只記在 notes，不是 gold。

## 題型

| 項目 | 數量 |
|---|---|
| CLARIFY（`type: fact`，`products` 空） | 16 |
| — CANopen 系列章（含通用 ch16 與系列章數值不同的 7 題） | 8 |
| — 產品手冊（規格書、使用手冊、通訊手冊） | 8 |
| — 題目寫了協定名稱／沒寫 | 8 / 8 |
| ABSTAIN（`type: no_data`） | 14 |
| PASS 對照（`type: fact`，`products` 空） | 10（OD 5、產品手冊 5） |
| 英文題 | 6 |

- **CLARIFY**：`expected` 列出每個候選產品或系列及其數值。
  - gold 列出每個印出該項的地方。OD 題同時列 zh 與 en 手冊各章的對應列；產品題每份手冊至少一處。
  - 產品題另有 `coverage` 欄（regex）。checker 會重新 grep 全部 src/*.md，命中的文件必須都在 gold 裡，避免答案鍵漏掉產品。
  - 「CAN 鮑率參數」題就是通用章與產品手冊不一致的情形：CANopen 手冊的 TwinCAT 範例寫 09-22，DEV 通訊手冊是 09-20，而 DEV 的 09-22 是保留。
- **PASS 對照**：不寫產品；手冊每一處印出的值都相同，所以直接回答才對，反問就是過度保守。gold 列出每一處。
- **ABSTAIN**：`abstain_terms` 由 checker 確認不出現在任何 src/*.md，`pdf_spot_neg.py` 也確認不出現在 28 份 PDF 全文。
  - notes 寫了鄰近規則以及為什麼它不能回答本題，並附上 grep 紀錄：每個拒答詞的命中數（皆為 0）與鄰近詞在各文件的命中數。grep 紀錄由 `build_dev_neg.py` 每次重產時重新計算。例如 60A2h Jerk factor 存在，但 60A4h Profile jerk 不存在；PV 狀態字 bit 13 有 Max slippage，但沒有設定門檻的物件。
  - 有 3 題寫了產品（OMS1、OMS2、OMJ1E）。
- **協定名稱的判斷**：checker 用 dev_proto 的 `PROTO_NAME` 再加上 RPDO／TPDO／SYNC／EMCY，因為原本的 regex 認不出「RPDO2」這種寫法。本組 16 題 CLARIFY 用兩種 regex 算出的結果相同，都是 8 題寫了協定名稱。

## 檢查結果（2026-11-24）

`check_dev_neg.py`：**OK，0 錯誤**。

- 312 筆 gold 引文都逐字出現在所標的頁面，涵蓋 25 份文件。
- id 從 dn-001 起連號；`lang` 正確；題數 16／14／10。
- sample_neg 抽到的每一項都剛好用一次；OD 題的第一筆 gold 是抽到那一組的列。
- 產品題的 coverage 完整；14 題的拒答詞在全語料都沒出現。
- 反向測試：分別把一條引文改錯字、刪掉 ev-um 的 gold、把拒答詞換成 6065h、把第一筆 gold 換頁、把抽籤鍵改成別的物件。checker 依序報出 `NOT_VERBATIM`、`COVERAGE_MISSING`、`ABSTAIN_TERM_FOUND`、`FIRST_GOLD_NOT_DRAWN_ROW`、`DRAWS_MISMATCH`，可見檢查有效。

`pdf_spot_neg.py`：以同一個 seed 從 CLARIFY／PASS 抽 8 題（dn-001、002、008、011、013、015、017、018），逐筆比對 107 筆 gold 在 PDF 前一頁、同頁、後一頁的關鍵詞命中數。

- 105 筆是同頁命中最多，2 筆與鄰頁同分，0 筆找不到。同分的兩筆已人工對 PDF 確認：
  - OMJ1E p8 有「Air Gap 1~2 mm」；
  - EV-EN p2 有「Max. Peak Output Current *2 … 45」。
- 49 個拒答詞在 28 份 PDF 全文中都沒有出現。

## 發現的問題（不在本組修）

- **dp-025 與手冊不一致**：dp-025（PASS）問「MultiCMD 對應表（09-26 = 1）的 TPDO4 會回傳哪些資料」，答案是 ch16 p98 的 4 項（1A03h Sub-Index 00h = 04h）。
  - 但 DEV 章（p45、p48）與 BVP 章（p71、p74）的 1A03h Sub-Index 00h 是 05h，多一項 30460F10h（A1X）。
  - 所以這個答案只對 ch16／M0X／OMSX 成立。本組沒有改 dev_proto，也沒有出 1A03h 的題；dp-025 要不要改成 CLARIFY 或註明，請另行決定。
- canopen 手冊中，Inhibit time 單位在 DEV／BVP 與 M0X／OMSX 之間互換（RPDO 與 TPDO 剛好相反），通用章 5.2 寫 0.1 ms，看起來是筆誤，宜請工程部確認。
- LC1：通訊手冊 09-20 可設 5=230400，規格書寫 RS485 115200 bps。dn-014 的答案鍵兩者都列出。

## 未驗證／限制

- 題目與答案鍵是出題者自己寫的，還沒有經過另一位審核。
- 產品題池（`PRODUCT_DIFF`／`PRODUCT_SAME`）是人工分類後再抽籤，不像 OD 題池是程式判斷。
- OD 題池比對英文備註時，只要求各章文字相同；zh 與 en 譯文是否同義是人工看過的，程式沒有比對。
- OD 的 CLARIFY 有 7 題都是 PDO mapping 的單軸／雙軸差異，因為手冊中系列章參考值不同的地方幾乎都在這裡，題材集中。

## 修正紀錄

- 2026-11-24 第二版（審核前自查）：
  - dn-030 原題「CiA 402 最短 SYNC 週期」改為 Touch probe（60B8h）題。原因是 CSP 段寫「控制器以固定週期（通常為 1-10ms）」，TwinCAT 範例也寫 Cycle Time 2.000 ms，引用這些數字回答不算明顯錯，所以不是乾淨的拒答題。
  - ABSTAIN notes 加上程式產生的 grep 紀錄。
  - PASS 題補齊通用章的引文：dn-018、dn-019 補 zh、en 的 8.1.3；dn-020、dn-021 補 en 的 8.2。
  - dn-010 notes 註明四種關節模組驅動器的規格書 p1 都寫 for joint motor。
  - dn-037 notes 註明 05-17 是 RS-485 通訊逾時，不適用 MIT。

## 修訂

- 2026-11-24 dp-025 PASS→CLARIFY（1A03h 映射項數依系列不同：DEV／BVP 5 項，第 16 章／M0X／OMSX 4 項；dev_neg 出題者發現）；GPU 第 1 場的 dev_proto 數字以舊標籤計
- 2026-11-24 第二讀修正（`docs/briefs/2026-11-24/devkeys_second_read.md`）：
  - dn-031：題面排除 Basic Joint Control（6060h = -1），ABSTAIN 不變，notes 註明 cia402 p55 與 canopen-zh p172 只涵蓋該模式。
  - dp-076：CLARIFY `expected` 補 BVP（同 DEV 公式，canopen-zh p65），gold 補 canopen-zh p65、p78。
  - dp-078：CLARIFY `expected` 補 BVP（p72 印 305C0108h，標 Reserved for BVP），gold 補 canopen-zh p72、p96。
  - dp-025、dn-002～dn-008：`expected` 把「M0X 12.2.2 指向第 16 章」改為手冊原文（canopen-zh p61：上電時 PDO Mapping 依 Control Mode 與 09-26 決定）；dn-003、dn-007 的英文 `expected` 同步修改。
