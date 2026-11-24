# dev_sel：選型開發題（2026-11-24）

非封存開發題，給選型路由（Reason-1 選型）修改時對答案鍵用。依據 `reviews/2026-11-24-fable-plan-to-1127.md` 的 B 線：約 40 題，單一條件 10、多條件 10、否定語句 5、同型號多個帶條件額定值 5、範圍或至少 5、手冊沒有的值 5。

出題者是 claude_2 派出的獨立出題 agent。出題時讀過的資料：
- 規格與語料：計畫檔的 B 線列與規格修改段、`eval/proto/{README.md, check_dev_proto.py, dev_proto.jsonl}`、`corpus_v3/{src/*.md, docs.json, product_registry.json}`，以及 PDF。
- 沒有讀：`reason.py`、`spec_v3.py` 與任何選型程式、`index/`、`/data/*-sealed`、`gpu_job/`、`docs/gate2-*.md`、`docs/gpu1-*.md`、上列以外的 `eval/` 檔與 review。
- 沒有跑模型。
- 檢查程式 import `eval/check_mvp_questions.py` 的 `ws`／`page`，用法同 `check_dev_proto.py`，沒有讀它的原始碼。

## 檔案

| 檔案 | 用途 |
|---|---|
| `dev_sel.jsonl` | 40 題 |
| `build_dev_sel.py` | 引文表（`EV`）、型號屬性表（`MODELS`）、條件函式、題目原稿；產生 `dev_sel.jsonl` |
| `check_dev_sel.py` | 引文、格式、配額、答案鍵完整性檢查 |
| `pdf_spot_sel.py` | 以固定 seed 抽 8 題，逐筆引文對 PDF 抽查 |

重產：`python3 eval/sel/build_dev_sel.py && python3 eval/sel/check_dev_sel.py && python3 eval/sel/pdf_spot_sel.py`

- `dev_sel.jsonl` sha256：`66659664cdcc01aa91535724e31c3cd330ca4a50fab99f7c7b1b55df9d38ec4f`
- seed：`20261124`（`pdf_spot_sel.py` 的 `random.Random`）。題目與門檻是人工設計，沒有抽籤；seed 只用來抽 PDF 抽查題。

## 欄位

沿用 dev_proto 的 `id, question, lang, type, products, gold[{doc_id,page,quote}], expected, expected_gate, notes`，另外加了下列欄位：

- `models`（符合的型號，完整清單）與 `count`（等於 `len(models)`）。
- `sel_type`：`single`／`multi`／`negated`／`conditional`／`range`／`no_match`。
- `conditions[{tag,text}]`：本題的條件。標 `exclude` 的是純排除條件。
- `model_conditions`：型號的額定值要附條件時寫在這裡，例如「30 A（with extra cooling）」「350 W（1 相 110VAC）」，`expected` 必須寫出同樣的條件。
- gold 每筆多三個欄位：
  - `models`：這筆引文證明哪些型號；
  - `cond`：證明哪個條件；
  - `role`：`qualifies`（證明符合）或 `near_miss`（說明某型號為什麼不符，附 `why`）。
- `type`：正例為 `selection`，手冊沒有的值為 `no_data`。
- `expected_gate`：正例 `PASS`，手冊沒有的值 `ABSTAIN`（意思是轉人工）。
- `no_match` 題另有 `abstain_terms`（關鍵詞不在語料中的題目）或 `unlisted_models`（規格表沒有印出該條件下數值的型號）。

## 型號範圍與判定規則（答案鍵怎麼寫）

**型號範圍**：23 款，都是 corpus_v3 規格書表格中印出的型號，拼法與 `product_registry.json` 的別名一致。

- DEV□-F050CE、BVPC-F190CE、LC1R-L025R
- M1C-N016RE、M1E-N016RE
- OMS1C-N010RE、OMS2C/E-N015RE、OMS2C/E-N030RE、OMJ1E-N006RE、RMS1E-N012RE
- EVDR-K045CQ／K045CQE／N045CQ／N045CQE、EVER-N045CQE
- AFSDR-U400RQ／U400RT／U500RA／U1K0RQ／U1K0RT／U1K0RAE

只出現在 registry、規格書沒有印出的名稱（BVP-F130CP、BVP-F190CP、BVPC-F130CE）不列入；EVM5 馬達也不列入。

**符合的定義**：任何一個印出的額定值達到要求就算符合，上下限都包含。

- 該額定值有條件時，必須寫出條件，例如加強散熱、持續秒數、電源相數與電壓、回授種類。
- 連續電流取「最大連續輸出電流／Rated output current (rms)」。
- 峰值取「峰值電流／Maximum output current」，連同時間限制。
- 型號代碼裡的電流（050、190、016…）不採用，因為各系列對代碼電流的定義不同。
- DEV 的「雙輸出可並連驅動單馬達(雙輸出電流)」沒有印出數值，不計入。

**規格表沒有印出的屬性**：當作「沒有證明符合」，不列入答案。這不表示該型號不支援，答案鍵與題目都不把它寫成否定事實。

**三態判定**：屬性分成成立／不成立／不確定（UNK）。

- 不確定的情形：只印在系列層級、沒有對應到型號，或中英版互相矛盾。
- 若某型號是否入選取決於不確定的屬性，`build_dev_sel.py` 會直接中止，所以每一題都設計成由其他條件決定這些型號。
- 目前標為不確定的屬性：
  - OMS2 的 C／E 對應 CANBUS／EtherCAT：規格書只寫「CANBUS model only」「EtherCAT model only」，沒有對應到型號。因此本組沒有題目靠 CAN／EtherCAT 決定 OMS2 是否入選。
  - EV 編碼器機種（CQE）與 AFSDR-U1K0RAE 是否接受霍爾：規格書只寫編碼器。U1K0RAE 的轉速欄另有 Hall 範圍。
  - AFSDR-U1K0 在單相 220 VAC 的額定輸出功率：只印了三相 220 VAC 與單相 110 VAC 兩種情形。

**M1 的通訊介面**：以 M1 規格書印出的型號代碼表為準，代碼表寫「C : RS485/CAN BUS」「E : EtherCat」，所以 CAN 題只列 M1C。

**EV 的電壓**：以中文版 p2 的「額定輸入電壓 24／48 VDC」與「容許範圍 ±15%」判斷。

- 範圍題的 40.8 ~ 55.2 V 是換算值。
- 英文版 p1 把 EVDR-K045CQ 印成 12 VDC 200 W，英文版 p2 另有 12 V 欄，中文版沒有。因此本組沒有 12 V 的題目。

**語料標註**：含 `[手冊…`、`[中英版…`、`[原印…`、`[判讀]` 標註的文字一律不當引文，checker 會擋。因此也沒有出這兩類題目：

- 工作溫度題：M1 規格書 p1 原印 -20 ~ 45 ℃，md 依 p5 改成 0 ~ 40 ℃。
- LC1 尺寸題。

**尺寸**：取規格表印出的外形最長邊。

- OMS1／OMS2 印的是上限「< (…)」，所以只出「不超過」的題目。
- LC1 尺寸欄有不一致標註，EV／AFS 只有圖，這三系列的尺寸標為不確定，ds-032 由 STO 或電源條件把它們排除。

**否定語句**：

- 「不要／不能 X」視為排除條件。例如「不要編碼器機種」排除 AE；「不能加額外散熱」排除只有加強散熱才達到的額定值。
- 「不需要 X」不是篩選條件。ds-025「不需要 STO」：有 STO 的機型照樣符合。

**手冊沒有的值**：`models` 為空，`count` 為 0，`expected` 寫「規格表沒有比對到…請轉人工」，不寫「不支援」或「手冊未列」。

## 題型與數量

| sel_type | 題數 | 每題型號數 |
|---|---|---|
| single 單一條件 | 10 | 1、1、1、1、2、6、7、10、15、15 |
| multi 多條件 | 10 | 1、1、2、3、3、4、4、5、6、8 |
| negated 否定語句 | 5 | 2、3、5、6、10 |
| conditional 同型號多個帶條件額定值 | 5 | 1、2、3、3、4 |
| range 範圍或至少 | 5 | 1、5、6、8、12 |
| no_match 手冊沒有的值 | 5 | 0 |

- 合計 40 題，其中英文 4 題。
- 23 款型號都至少在一題的答案出現過；答案中的型號共 167 次。
- 12 題的答案帶條件註記。
- gold 引文共 282 筆，其中 near-miss 52 筆，來自 10 份規格書。
- 條件涵蓋：
  - 電源：DC 電壓、範圍涵蓋、AC 與相數；
  - 連續與峰值電流、額定輸出功率；
  - 通訊：CANopen 用在 ds-012，EtherCAT 用在 ds-015；
  - 回授：霍爾、雙編碼器、SSI／BiSS 輔助編碼器；
  - STO、位置控制、雙馬達、環形中空、EMI 版本、轉矩限制方式、低速範圍、散熱；
  - 尺寸用在 ds-032。

手冊沒有的值有 5 題：

- PROFINET、IP65：關鍵詞不在全部 28 份 src/*.md。
- 三相 380 VAC：AC 機種只到 240 VAC。
- 連續 150 A：最大是 95 Arms。
- 單相 220 VAC 額定輸出 ≥ 800 W：U1K0 在這個電源下的額定值沒有印出，應轉人工，不能判定符不符合。

## 檢查結果（2026-11-24）

`check_dev_sel.py`：**OK，0 錯誤**。檢查項目如下：

- 282 筆引文逐字出現在所標頁面，正規化方式同 `check_dev_proto.py`；引文不含語料標註。
- id 連號、`lang` 正確、`count == len(models)`、型號都在型號範圍內、配額為 10／10／5／5／5／5。
- 每個入選型號在每個非排除條件下，都有一筆 `qualifies` 引文；near-miss 的型號不在答案中。
- 依屬性表重算每題的符合集合，與 `models` 相同，`unlisted_models` 也一致。
- 帶條件的額定值有寫進 `expected`。
- 否定題含否定詞；no_match 題的措辭正確，沒有否定事實的字眼；拒答詞在語料中都沒有出現。

反向測試：把資料各改壞一處，checker 都報錯。

| 改壞的地方 | checker 報出 |
|---|---|
| 引文改一個數字 | `NOT_VERBATIM` |
| 頁碼加 1 | `NOT_VERBATIM` |
| 刪掉某型號的引文 | `NO_GOLD` |
| 多列一個型號 | `NEAR_MISS_IN_MODELS`、`TABLE_MISMATCH` |
| count 加 1 | `COUNT_MISMATCH` |
| 答案寫「手冊未列」 | `NEGATIVE_FACT_WORDING` |
| 加入範圍外型號 | `OUTSIDE_UNIVERSE` |
| 刪掉加強散熱的條件 | `CONDITION_NOT_IN_EXPECTED` |
| 加入帶標註的引文 | `ANNOTATED_QUOTE` |
| 拒答詞換成 CANopen | `ABSTAIN_TERM_FOUND` |

`pdf_spot_sel.py`（seed 20261124）抽到 8 題：ds-003、011、013、021、027、035、039、040，六種題型都有。

- 共 63 筆引文，每筆都對 `docs.json` 所列的 PDF 執行 `pdftotext -layout`，比對所標頁與前後頁的關鍵詞命中數。PDF 的 sha256 與 `docs.json` 一致。
- 結果：63 筆都是所標頁命中最多，而且命中 ≥ 70%，0 筆失敗。
- 2 筆與鄰頁同分，已人工對 PDF 確認：
  - AFS 英文版 PDF p1 第 49 行有「AE: Encoder Model」，p2 沒有，p2 的命中只是 encoder／model 這兩個常見字；
  - EV 中文版 PDF p2 第 16 行有「最大輸出電流 *2 … A … 45」（PDF 是兩欄合併的一格，md 寫成「45 45」）。
- 依 advisor 建議補覆蓋時，換掉了 2 題：
  - 原 ds-015「雙馬達＋CAN＋24V」與 ds-002 重複，改成「EtherCAT＋霍爾」；
  - 原 ds-032「涵蓋 20 ~ 60 VDC」與 ds-031 一樣只有 BVP，改成尺寸題。
- seed 抽到的 8 題不變。新的 ds-015、ds-032 另用同一方法逐筆比對 PDF：19 筆都是所標頁命中最多，而且命中 ≥ 70%，0 筆失敗。

## 給 R1 評分程式（11/25）

- 答案鍵用規格表印出的型號字串。
- `DEV□-F050CE` 同時代表 DEVR 與 DEVC；CAN 題要求 C 型（RS485/CAN BUS），`expected` 已註明。
- 答案鍵是型號層級。回覆只寫系列名，例如「OMS2」「AFS U1K0」，或用 `□` 概括時，評分程式要事先決定算法。建議：
  - 該系列在答案鍵中的型號全部入選，才算命中；
  - 只入選一部分時（例如 ds-021 的 AFS 不含 U1K0RAE、ds-012 的 M1 只有 M1C），只寫系列名算多列，計入 R1。
- `model_conditions` 有值的型號，回覆必須寫出條件（加強散熱、持續秒數、電源相數與電壓、回授種類），這是 R2／R4 以外的另一項檢查點。

## 未驗證／限制

- 屬性表與答案鍵都是同一位出題者寫的。依屬性表重算答案，只能證明兩者一致，不能證明讀對了手冊。獨立於出題者的驗證只有 PDF 抽查（8／40 題）。另一位審核者還沒看過。
- 引文是規格書表格的列。表格只有系列層級欄位時（例如 OMS2 的電源列、AFS 的 U1K0R□□ 欄），引文本身不會寫出型號，型號由 gold 的 `models` 標記。
- 「規格表沒有印出就不列入」是本組的判定規則。若某型號其實支援某項功能，但只寫在使用手冊或通訊手冊，本組會把它列為不符合。STO 是例外：DEV 的 STO 是從規格書 p3 的腳位表取得，不是從基本規格表。
- 磁編碼器（OMS／OMJ1E 的 12+ bit、RMS1E 的 14+bit）是增量型還是絕對型，規格書沒有寫，所以本組沒有出「增量／絕對編碼器」的題目。
- 發現、但沒有在本組處理的手冊問題（給工程部）：
  - OMS2 規格書沒有寫 C／E 代碼對應哪種通訊；
  - EV K045CQ 中英版電壓不一致（24 VDC 與 12 VDC）；
  - AFS U500RA 的型號代碼寫「Simplified Model (No Regenerative Discharge…)」，但產品列表的 Regenerative Brake 欄是 O。
