# dev_overlap：產品題混入共用 CANopen 段落的代價（2026-11-24）

非封存開發題，可以照它修。依據 `reviews/2026-11-24-fable-plan-to-1127.md` 第 C 行：每題都寫了產品，主題是產品手冊與共用 CANopen 手冊都有的內容（CAN ID、站號、物件／映射、PDO 預設、鮑率、預設參數）。每題另有一個 `trap`，指向共用手冊**通用章或其他系列章**裡一段相似、但數值不同或較籠統的文字。系統若把產品題也送去共用手冊並混用段落，就可能答錯。

- 20 題答案在產品自己的手冊（`answer_source: product_manual`）。
- 10 題答案在共用手冊該產品系列的章節（`answer_source: shared_series_chapter`）。

出題者是獨立的出題 agent，限制與 dev_proto 相同。只讀了 `corpus_v3/`（src/*.md、docs.json、product_registry.json）、PDF、計畫檔，以及 `eval/proto/` 的 README.md、check_dev_proto.py、dev_proto.jsonl。沒有讀 `/data/*-sealed`、`gpu_job/`、`docs/gate2-*.md`、`docs/gpu1-*.md`、`reason.py`、`demo/server.py`、`scope.py`、選型程式與分類檔，也沒有讀其他 review。`eval/check_mvp_questions.py` 只 import 了它的 `page`／`ws`（與 check_dev_proto 相同），沒有讀原始碼。沒有跑模型；題目只依手冊內容出，與「哪些題系統答錯」無關。

## 檔案

| 檔案 | 用途 |
|---|---|
| `dev_overlap.jsonl` | 30 題 |
| `build_dev_overlap.py` | 題目原稿。依引文搜尋頁碼（一條引文對到多頁時必須寫明頁碼）、自動補 `trap_twins`，產生 jsonl |
| `check_dev_overlap.py` | 格式、引文、章節範圍、題數檢查，並印出統計 |
| `pdf_spot_overlap.py` | PDF 抽查 6 題（seed 20261125） |

重產：`python3 eval/overlap/build_dev_overlap.py && python3 eval/overlap/check_dev_overlap.py && python3 eval/overlap/pdf_spot_overlap.py`

- `dev_overlap.jsonl` sha256：`657319b6dc113d9d0c2e0f3b795d866f86855eaaa4277a58b7bb60086ba9fcf3`
- 修訂（2026-11-24）：do-018 答案鍵錯誤。原答案「Default 115200 bps」不成立：ev-com-en p2 的 115200 bps 在 RS-232 欄（NOTE：Baud rate … is fixed for RS232），RS-485 欄只有 SW2 對照表，手冊未列 RS-485 預設。已改為 PASS，答案為「手冊未列 RS-485 預設」，key 改為 `SW2`、`fixed for RS232`；gold 增加 NOTE 引文。`dev_overlap.jsonl` sha256 已更新（上一版 `d9d2f813…`）。

## 出題方式與 seed

- 題目是**依主題挑選**，沒有抽籤。我先在全部 src/*.md 用 grep 找出產品手冊與共用手冊都有印的項目，再只保留兩邊數值不同、或共用手冊寫法較籠統的項目。
- 唯一的隨機步驟是 PDF 抽查：`random.Random(20261125)`，從兩組各抽 3 題。
- 每題 B 組的答案都先 grep 過產品手冊。答案的物件值（例如 304A1710h、305C0108h、30460F10h、OMS1MD1V0100b、M01VDU1V0200b）只出現在 canopen-zh／canopen-en。
- 原本的 DEV 撥碼站號題在 dev-ss 與 dev-um 也有印，所以改列 A 組（do-010）。

## 欄位

沿用 dev_proto 的 `id, question, lang, type, products, gold[{doc_id,page,quote}], expected, expected_gate, notes`，全部 `type: fact`、`expected_gate: PASS`，另外加了以下欄位：

| 欄位 | 內容 |
|---|---|
| `answer_source` | `product_manual` 或 `shared_series_chapter` |
| `key` | 判對錯的關鍵字串。每一項都印在 `expected` 與某一條 gold 引文裡，而且至少一項不在 trap 引文裡 |
| `trap` | `{doc_id, page, quote}`：共用手冊裡的相似段落，逐字引文 |
| `trap_value` | trap 引文裡那個會誤導的值，例如 `09-22: CAN Baud-Rate`、`= 5 (CIA402_CAN)`。gold 引文裡都沒有這個值 |
| `trap_twins` | canopen-zh／canopen-en／cia402 其他逐字印出同一條 trap 引文的頁，由 build 自動搜尋（共 44 筆）。11/26 判斷「引用或段落指向共用手冊」時，引用這些頁也算踩到陷阱 |
| `gold_twins` | `{doc_id, page, gold_index}`：題目產品的系列章內，其他逐字印出某條 canopen gold 引文的頁（09-26 = 0／1 兩張表的相同列、另一語言版本），由 build 自動搜尋（共 44 筆）。引用這些頁算引用正確段落；`gold` 本身只列出題目情境那一頁 |

- A 組有一題（do-010）也把共用手冊同系列章 ch11 列為 gold，因為那裡的撥碼表與產品手冊一致。
- 17.11 TwinCAT 範例的 trap 引文不在 cia402.md 裡，所以沒有 cia402 twin。

## 題型與統計（`check_dev_overlap.py` 輸出）

| 項目 | 數量 |
|---|---|
| 全部 | 30 |
| 答案在產品手冊（A） | 20 |
| 答案在共用手冊同系列章（B） | 10 |
| 中文、不含協定詞也不含物件編號（zh_plain） | 15 |
| 中文、含協定詞或物件編號（zh_protocol） | 7 |
| 英文 | 8 |
| 題目含協定詞或 `XXXXh` 物件編號 | 11 |
| trap 在通用章 / 在其他系列章 | 26 / 4 |
| gold 引文 / gold_twins | 72 / 44 |

- **協定詞的定義**：registry 中 canopen 與 cia402 的別名（含 SDO／PDO／NMT），再加 RPDO／TPDO／SYNC／EMCY；後面接數字也算，例如 TPDO2。
  - `OMX` 與 `MIT` 在本組是產品名與它的模式，**不算**協定詞。dev_proto 的 `PROTO_NAME` 會把它們算進去，用那個 regex 是 6 題，checker 也一併印出。
- **各產品題數**：DEV 13、BVP 5、OMX 3、EV 2、LC1 2、OMS1 2、OMS2 1、M1 1、M0X 1。
  - DEV 偏多，因為共用手冊 B 組的系列差異主要集中在雙軸的 DEV。
- **`M0X`** 不在 product_registry 的別名表裡，checker 會列在 `products_not_in_registry`。do-026 因此同時測路由能不能認出 M0X。
- **陷阱種類**：
  - 17.11 TwinCAT 範例裡的參數值：09-22 = CAN 鮑率、01-11 = 5、09-32 = 1、09-19 = Node ID；
  - 7.1「開機後進入 Pre-operational」；
  - ch3 CAN-ID 表（180h／600h + Node ID）；
  - ch6 EMCY 錯誤碼與「M1 Alarm Code」欄位；
  - 16.1 通用（單軸）PDO 映射；
  - 4.5 FW 版本讀取範例；
  - 其他系列章：DEV ch11 撥碼表、DEV ch9 的 RPDO2／100Ah。

## 檢查結果（2026-11-24）

`check_dev_overlap.py`：**OK，0 錯誤**。

- 72 筆 gold、44 筆 gold twin、30 筆 trap 與 44 筆 trap twin 的引文都逐字出現在所標頁面。正規化方式與 check_dev_proto 相同。
- 章節範圍規則都成立：
  - B 組每筆 gold 都在該系列章內（DEV = ch9–11、M0X = ch12、BVP = ch13、OMSX = ch14），頁範圍由 md 標題與頁標記算出；
  - 每題的 trap 頁與 trap twin 頁都不在題目產品的系列章內，gold twin 都在系列章內；
  - A 組第一筆 gold 都不是共用手冊。
- 其他檢查也都通過：
  - trap_value 印在 trap 引文、不在任何 gold；
  - key 規則成立；
  - 題目寫了所列產品，且沒寫別的產品別名；
  - id 從 do-001 起連號；`lang` 與題目有無中文字一致；
  - 題數 30／20／10。
- INFO 行（同系列章內還有沒列進 gold 或 gold_twins 的逐字副本）：0 行。
- **反向測試**（暫存檔，不改正式檔）：

  | 改法 | checker 報出 |
  |---|---|
  | 改 gold 一個數字 | `GOLD_NOT_VERBATIM` |
  | 改 trap 一個字 | `TRAP_NOT_VERBATIM` |
  | 把 trap 換成本系列章的頁 | `TRAP_IN_OWN_SERIES` |
  | 把 trap_value 改成 gold 也有的字串 | `TRAP_VALUE_IN_GOLD` |
  | B 組加一筆通用章 gold | `GOLD_OUTSIDE_SERIES` |
  | 產品欄改成題目沒寫的產品 | `PRODUCT_NOT_IN_QUESTION`／`OTHER_PRODUCT_IN_QUESTION` |
  | 題目多寫一個產品 | `OTHER_PRODUCT_IN_QUESTION` |
  | 刪一題 | `COUNT` |
  | 加一個 gold 沒有的 key | `KEY_NOT_IN_GOLD` |
  | gold twin 指到通用章的頁 | `GOLD_TWIN_OUTSIDE_SERIES` |
  | gold twin 指到沒有該引文的頁 | `GOLD_TWIN_NOT_VERBATIM` |

`pdf_spot_overlap.py`（seed 20261125，抽到 do-001、011、015（A）與 do-021、024、029（B））：

- 每題比對第一筆 gold 與 trap，共 12 條引文，對 `docs.json` 的 `source_pdf` 執行 `pdftotext -layout`，看前一頁、同頁、後一頁的關鍵詞命中數。12 條都是**同頁最多、沒有同分**。
- 其中 3 條是產品手冊（dev-com-zh p28、lc1-com p21、omx-mit p7），所以產品手冊的 md 頁碼也和 PDF 對齊。
- B 組的表格列在鄰頁重複，命中數差距小（例如 do-029 是 7／8／6），所以我另外直接看了 PDF 上決定答案的格子：
  - RPDO3 Sub-Index 00h：canopen-zh p43（DEV）是 03h，p94（通用）是 02h；
  - TPDO2 00h：p44 是 05h，p95 是 00h；
  - BVP TPDO4 00h：canopen-en p71 是 05h，p96（通用）是 04h。

## 11/26 結果怎麼讀（對照計畫 C 的後備規則）

計畫 C 的後備版本是「題目有協定記號才加入共用手冊」。各類題號如下（do- 省略）：

| | 中文、無協定詞 | 中文、有協定詞或物件編號 | 英文 |
|---|---|---|---|
| A（產品手冊） | 001 003 004 005 010 011 012 013 014 015 017 019 020 | 007 009 | 002 006 008 016 018 |
| B（共用手冊系列章） | 027 030 | 021 023 025 028 029 | 022 024 026 |

- 題目有協定詞或物件編號的共 11 題：007 008 009 021 022 023 024 025 026 028 029（英文題的協定詞：008 NMT、022／024 TPDO4、026 100Ah）。
- **B 組的 027、030 沒有協定記號**。改用後備版本後，這兩題會失去唯一的來源，預期變成答不出來，這是後備版本的代價，不是退步。
- B 組引用共用手冊本來就是對的。B 組有用的訊號是引用落在**系列章之外**：trap 頁、`trap_twins` 頁，或其他章節。
- A 組有引用或內容來自 trap／trap_twins 頁，才算「指向共用手冊」。
- do-013／014／015 寫的是 OMX。registry 的 `omx` 條目沒有標 `kind: protocol`，但 dev_proto 的 `PROTO_NAME` 把 OMX／MIT 當協定名稱。這 3 題會不會走產品路由，取決於路由怎麼分類 `omx`，結果請分開看。
- do-026 的 M0X 不在 registry；若路由認不出 M0X，這題測到的是路由，不是混用。

## 發現的手冊不一致（不在本組修）

1. **DEV 站號**：dev-com-zh p28／dev-com-en p29 的 09-19 寫「CAN Node ID（設定為 0 時，ID=1）」，沒有版本限制。共用手冊 ch11（canopen-zh p57、canopen-en p54）寫只有 Rev A 由 09-19 設定，Rev B/C、D+ 用 SW2 撥碼。dev-ss p4、dev-um-zh p5 的撥碼表與 ch11 一致；dev-um-en p5 的撥碼表沒標版本，內容等於 D 版以後。
2. **LC1**：lc1-com p21 參數表把 09-22 ~ 09-32 列為保留，但 §5.4（p30–31）用 09-26 選 Multi-drive 2.0 寫入映射。
3. **17.11 TwinCAT 範例沒寫適用產品**：
   - 範例的設定是 01-11 = 5 預設 5、09-32 = 1 預設 1、09-22 = CAN Baud-Rate。
   - DEV、BVP、LC1 通訊手冊是 01-11 預設 0、09-32 預設 0；DEV 的 CAN 鮑率是 09-20，09-22 保留。
   - 範例用的 EDS 是 OMS1MD1（canopen-zh p152），推測是 OMS1 的設定，未確認。
   - OMX MIT 文件（p10）的 01-11 預設是 6。若 OMS1 屬 OMX 系列，兩份文件對同一產品的預設值說法不同；因此沒有出 OMX 01-11 預設值的題。
4. **EV**：ev-com-en p2「Drive slave ID」由 SW1 設定（0 ~ F），預設欄卻寫 17(11h)。
5. **（推算，未確認）DEV 09-27**：
   - dev-com-zh p29 寫 09-27 預設 4352（= 0x1100，即 TPDO3、TPDO4 欄位為 1）。
   - 共用手冊 DEV 章（p42）1800h ~ 1803h 的 Sub-Index 02h 參考值都是 FEh，並寫「上電初始值由 09-27 設定，0 → FEh、1 → 01h」。照此推算，TPDO3／TPDO4 上電應為 01h。
   - 因為推算的依據是同系列章本身，屬於產品內部的不一致，所以不出題。
6. 已知、不是本組新發現的：Inhibit time 單位 0.1 ms／0.1 us 混用（dev_neg 已記錄）；ev-ss-zh 的傳送速度清單少了 9600（corpus 已標註）。

- 我原本以為 BVP 章 PDO 映射的 Sub-Index 00h 計數和映射項對不上。看原列後確認多出的 M2 項都標有「Reserved for BVP」、不計入計數，**不是**不一致，所以沒有列入。

## 未驗證／限制

- 題目與答案鍵是出題者自己寫的，還沒有經過另一位審核。
- 「陷阱是否真的會誤導」是出題者的判斷。checker 只驗證 trap 引文存在、位置符合規則，以及 trap 的值與 gold 不同。
- A 組有幾題的陷阱較弱：
  - do-018（EV 的 RS-485 鮑率對上共用手冊的 CAN 鮑率參數）；
  - do-020（M1 警報碼對上 EMCY 的「M1 Alarm Code」欄位，屬名稱撞名）；
  - do-014（MIT motor_id 範圍對上 ch3 的 Node ID 連續範圍）。
- do-012 的答案只照 lc1-com §5.4 印的表；09-26 與參數表的矛盾見上面第 2 點。
- 有 2 題 B 組（do-027、do-030）的答案來自 DEV 範例章 ch10。題目問「範例要確認哪些參數」，答案只照範例原文。
