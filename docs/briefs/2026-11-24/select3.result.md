# Select-3 結果（選型題不再反問型號＋規格表補欄位）2026-11-24

- 依據：協調者 2026-11-24 的 Select-3 指示；`docs/briefs/2026-11-24/select2.result.md`、`gpu_dev2.result.md`、`eval/sel/README.md`；兩位盲評 `gpu_job/dev2/judge/J{1,2}.jsonl`（只看開發題）。
- 操作員 2026-11-24 的優先順序：查資料要好；推論和選型寧可轉人工，不要猜；不拿正確率換回答率。
- 沒有讀 `/data/*-sealed`，也沒有用封存文件的題號或數值。scratchpad 舊目錄 `head/index/gpu-sealed*` 沒有打開。
- 沒有開 GPU，也沒有碰主機。

**本文的數字分三類，不能混為一談：**
- **CPU 評分**：`eval/sel/score_sel.py`，`entails` 一律通過。
- **流程重播**：在 CPU 上用 GPU 開發場 2 的真實紀錄（fact 回覆、流程控制器的選擇），重跑 `flow.ask` → `ask_live` → `selection`。`entails` 分成全部通過（yes）、全部不通過（no）兩種跑。
- **GPU 真實**：只有開發場 2 的原始結果。Select-3 之後的版本還沒在 GPU 上跑過。

## 結論

1. **問題 A：選型題被反問「哪個型號」，已修好，在 GPU 紀錄重播上選型題的反問數是 0。**
   - dev_sel 有 16 題被反問（協調者列的 15 題，加上 ds-036 PROFINET）。
   - 這 16 題流程控制器其實都選了 selection。問題出在選型步驟回了「非最終」的拒答，`flow.ask` 第 13 條就保留了 fact 路線的反問。
   - 現在「選型請求」的任何非回答，都改成最終轉人工，並用規格表的措辭說明原因。
   - 結果（選型題的反問數）：
     - GPU 開發場 2（真實）：16。
     - HEAD 重播 entails=yes：9（第 1 類），Select-3 重播：0。
     - HEAD 重播 entails=no：27（dev_sel 26＋rd-034），Select-3 重播：0。
   - 仍是反問的只有 7 題事實題（mvp3-246、247、257、258，dn-012、016、024）。這幾題反問是對的，沒有改變。
2. **問題 B：從規格書原文補了 6 種屬性，共 47 筆紀錄，每筆都附型號與來源頁。**
   - 6 種屬性：STO、位置控制、雙編碼器、雙驅、轉速範圍、外形尺寸。
   - 沒有印出的一律保持未知，不推論。
   - 「不是雙驅」沒有任何規格書印出，所以 ds-022 仍轉人工。這是規則要的結果。
3. **CPU 評分，dev_sel 40 題：**
   - 判為正確 24 → 35。
   - R1 0、R2 0、R4 0、FN 0。
   - R3：沒有退步。原本正確的 dev_sel 24 題、ai_dev 8 題都仍正確。
4. **待 GPU 確認：** entails=yes 時，原本被反問的 7 題會答對（ds-001、018、021、023、025、027、029）。但這 7 題在開發場 2，真實模型的 `entails` 拒絕了所有引文，所以下一場 GPU 它們最可能變成「最終轉人工」，而不是答對。這是本次沒有處理的 `entails` 問題，見第 7 節。

## 1. commits

| commit | 內容 |
|---|---|
| f916d33 | B 資料：`eval/reason1/spec_attrs.py` 產生 `spec_parts/attrs.jsonl`，共 47 筆；`spec_v3` 新增欄位與判定規則。這一步選型回覆完全不變（CPU 評分 0 題變動、重播 0／52）。 |
| d6bdc96 | B 解析：`selection_conditions` 讀得懂新屬性、轉速、外形；新增重播工具 `eval/sel/replay_flow.py`；3 個 Select-2 測試的例子從 STO 改成 EMI。 |
| 4e58449 | A：新增 `selection_request()`；選型請求的非回答一律為最終轉人工；新增 `Select3Test`；量測檔 `eval/sel/out/select3*`。 |

這三步的分數：

| 指標（CPU，dev_sel 40＋ai_dev 8） | HEAD（= Select-2 review） | 步驟 1：資料 | 步驟 2：解析 | 步驟 3：A |
|---|---|---|---|---|
| R1：列出答案鍵以外的型號 | 0 | 0 | 0 | **0** |
| R2：總數寫錯 | 0 | 0 | 0 | **0** |
| R4：寫成否定事實 | 0 | 0 | 0 | **0** |
| FN：說沒有符合，答案鍵卻有 | 0 | 0 | 1（ds-022） | **0** |
| R3：原本正確、現在不正確 | — | 0 | 0 | **0** |
| 判為正確（dev_sel） | 24 | 24 | 35 | **35** |
| 判為正確（ai_dev） | 8 | 8 | 8 | **8** |
| 有作答的題數（只報告） | 22 | 22 | 34 | 32 |

步驟 3 的作答題數少了 2 題（ds-022、ds-040），原因是措辭改了：
- 舊措辭：「規格表沒有比對到符合條件的型號」。
- 新措辭：「規格表無法確認任何型號符合全部條件」。
- 適用情況：沒有型號符合全部條件，但有型號無法判定。這時不能說「沒有符合」，因為有些型號根本無法判斷。兩題都仍判為正確或轉人工。

## 2. 問題 A：原因與修正

### 原因（證據：`gpu_job/dev2/out/dev_sel/matrix.jsonl`；重播結果與 GPU 一致）

16 題的 `flow.reason` 結尾都是「further step gave no answer; fact reply kept」。選型步驟沒有給出答案的原因分兩類：

| 類別 | 題目 | 機制 | 證據 |
|---|---|---|---|
| 1 | ds-002、004、005、006、008、009、010、014、036 | `selection_conditions` 回傳 None，或只讀到規格表比對不了的條件，`selection()` 回非最終拒答 | `llm_calls`=1（只有流程控制器） |
| 2 | ds-001、018、021、023、025、027、029 | 規格表比對到型號，但真實模型的 `entails` 拒絕了前 3 款的引文，沒有任何 claim，結果一樣是非最終拒答 | `llm_calls`=4（控制器 1＋entails 3）。**這是推論**：log 沒有記下每次 entails 的判定 |

- 兩類都會再經過 `flow.ask` 第 13 條：fact 回覆是反問時，進一步步驟沒有答案，就保留反問。
- 重播驗證：
  - 52 列 selection 的 GPU 狀態，每一列都等於 entails=yes 或 entails=no 的重播結果。
  - 46／52 列的回覆文字逐字相同。
- 第 2 類的線索：同一句 BVPC 引文「| Power Supply Voltage | 12VDC ~ 70VDC |」，在 ds-003 通過、在 ds-029 沒有通過，兩者唯一的差別是 payload 裡的問題。另外，AFS 的引文只有儲存格，沒有列名，例如「單/三相 100 ~ 240」。

### 修正（`reason.py`）

- `selection_request(question)`：問的是哪些型號（`MODEL_ASK`），不是問手冊涵蓋範圍（`DOC_SCOPE`），也不是警報題，而且題目設了條件。「設了條件」指下列任一種：
  - `selection_params` 讀得到；
  - 有規格表沒有欄位的屬性字（中空、PROFINET、電位器…）；
  - Select-2 原本的閘：需求詞加上讀得到的值。
- 在 437 題開發題中，成立的只有 dev_sel 40 題，以及 rd-032、033、034、g4d-023。g4d-020（「手冊規定應選用哪一類型的型號機種」）維持 Select-2 審核時排除的狀態。
- `selection()`：題目是選型請求時，下列情況都改成最終轉人工，並寫明原因：
  - 有條件讀不出來 → 「規格表沒有比對到「X」這個條件」。
  - 讀不出任何可比對的條件 → 「規格表無法從題目讀出可比對的條件」。
  - 比對到型號但引文確認沒通過 → 「規格表比對到的型號，引文確認沒有通過，這次無法列出」。
- 套用的是 Select-2 PM 已核准的 `final` 規則，所以 `flow.py` 不用改。
- 不是選型請求的題目，例如被送進 selection 的事實題，維持非最終，fact 回覆照舊。
- 沒有型號符合全部條件、又有型號無法判定時，改寫「規格表無法確認任何型號符合全部條件」，不寫「沒有比對到符合」。`_selection_no_match` 也認得這句。

## 3. 問題 B：新增欄位（`eval/reason1/spec_attrs.py` → `spec_parts/attrs.jsonl`）

- 每筆紀錄都要通過下列條件才寫入：
  - 引文是該頁某一行的原文子字串；
  - 那一行沒有語料標註（[手冊不一致…]、[原印 …]、[判讀] 等）；
  - `spec_v3.why_bad` 保留。
- 其中一條不成立，產生程式就拒絕，不寫檔。
- `spec_v3.why_bad` 對新欄位也會擋標註行。舊紀錄有 42 筆引用標註行，只列出筆數，行為不變。

| 欄位 | 印出「有」的型號（來源） | 印出「無」 | 保持未知 |
|---|---|---|---|
| sto | DEV（dev-ss p3 腳位表）、BVPC（bvp-ss-en／zh p1）、M1C／M1E（m1-ss p2）、OMS1C（oms1-ss p4 腳位表）、OMS2 四款（oms2-ss p5 腳位表）、RMS1E（rms1-ss-en p2） | — | OMJ1E、LC1、EV 5 款、AFS 6 款。OMS1／OMS2 p2 的 Digital input 行有標註，所以改用腳位表 |
| position_control | DEV（dev-ss p2 運轉功能）、BVPC（bvp-ss-en p2）、M1 兩款（m1-ss p2）、OMS1、OMS2、OMJ1E、RMS1（各 p2「Mode of operation」）、EVDR-K045CQE／N045CQE（ev-ss-zh p2 編碼器欄）、AFSDR-U1K0RAE（afs-ss-en p2） | AFSDR-U400RQ／U400RT／U1K0RQ／U1K0RT（afs-ss-en p1「Position Control」欄印 X） | AFSDR-U500RA：p1 印 X，p2 印「Simple Position Control」，兩者矛盾，算不判定。EV 標準機種：模式清單沒有列出，不等於印出「無」。EVER-N045CQE：只在有標註的 p1 列出現。LC1 |
| dual_encoder | OMS1、OMS2、OMJ1E、RMS1（各 p1「servo drive with dual encoder」） | — | 其餘 |
| dual_motor | DEV（dev-ss p1「DEV 系列雙驅直流無刷馬達驅動器」） | — | 其餘 22 款。沒有任何規格書寫「單驅」 |
| speed_range（r/min，預設範圍） | AFS 6 款 Hall 100 ~ 3500；U1K0RAE 另有 Encoder 10 ~ 3500（afs-ss-en p3，欄位順序依 p2 表頭）；EV CQ 85 ~ 3500、CQE 10 ~ 3500（ev-ss-zh p2） | 不判「不符合」：兩份規格書都註明可用參數改範圍，所以不涵蓋也只算不判定 | EVER、DC 伺服系列（它們的「Operation data: Speed 1 to 6,000 RPM」是速度資料範圍，不是速度控制範圍） |
| size_mm（最長邊） | DEV 190、BVPC 240.5、M1 90、OMJ1E 50（OD）、RMS1E 60；OMS1 < 56、OMS2 < 75（印的是上限，只能用在「不超過」） | — | LC1（尺寸行有標註）、EV、AFS（只有圖） |

- `index/spec_v3.jsonl`：`fb4b8c4f20b977dc6e1a88b7431339ca0d77ebe31ee1d271084135a0f06bd24a` → `8fed63a587196d8ddf92d5238fc7901cdaf0c2afb469b5dd11f511b46b26fc68`。
  - 紀錄數 256 → 303。
  - 原有 256 筆逐位元相同，順序也不變。
  - dropped 為空。
- 只用來對照、沒有用來產生資料：用建好的表重算單一屬性題的符合集合，與答案鍵比對（STO 10／10、雙編碼器 7／7、雙驅 1／1、位置控制 14／15）。
  - 表內有、答案鍵沒有的型號：0。
  - 答案鍵有、表內沒有的型號：只有 EVER-N045CQE，原因是未知。
- `spec_v3.select` 的新規則：
  - 是／否欄位：印 X 算不符合；同一型號又有「有」又有「X」算不判定。
  - 轉速：任一印出的範圍涵蓋就算符合，並引用該格，例如「Encoder: 10 ~ 3500 r/min」；不涵蓋算不判定。
  - 外形「<」：用 `at_least` 時算未知。
- `selection_conditions`：
  - 新屬性字當成條件。
  - r/min 當轉速條件；mm／cm 要有尺寸字和方向詞才算外形條件。
  - 「不要雙驅」當排除條件。
  - 已讀成條件的同類字（安裝空間／外形、轉速／速度控制、減速機端）不再列為讀不出的條件。
  - `selection_params`、`route()` 都沒有改。

## 4. 逐題前後對照（dev_sel 40 題）

欄位：
- 「GPU」：開發場 2 的真實回覆，用 score_sel 規則評分，ask-back＝被反問型號。
- 「HEAD／Select-3 CPU」：score_sel，`entails` 通過。
- 「重播」：GPU 紀錄的流程重播。

| 欄 | correct | handoff | ask-back |
|---|---|---|---|
| GPU 開發場 2（真實） | 16 | 8 | 16 |
| HEAD CPU | 24 | 16 | — |
| Select-3 CPU | **35** | 5 | — |
| 重播 HEAD entails=yes ／ no | 23 ／ 4 | 8 ／ 9（各含 ds-036 partial 1） | 9 ／ 26（no 另有 ds-024 無法評分） |
| 重播 Select-3 entails=yes ／ no | **35** ／ 5 | 5 ／ 35 | **0 ／ 0** |

| id | 類別 | 答案鍵款數 | GPU 開發場 2（真實） | HEAD CPU | Select-3 CPU | 重播 entails=yes | 重播 entails=no |
|---|---|---|---|---|---|---|---|
| ds-001 | single | 6 | ask-back | 3 correct | 3 correct | 3 correct | handoff |
| ds-002 | single | 1 | ask-back | handoff | 1 correct | 1 correct | handoff |
| ds-003 | single | 15 | 3 correct | 3 correct | 3 correct | 3 correct | handoff |
| ds-004 | single | 10 | ask-back | handoff | 3 correct | 3 correct | handoff |
| ds-005 | single | 1 | ask-back | handoff | handoff | handoff | handoff |
| ds-006 | single | 1 | ask-back | handoff | handoff | handoff | handoff |
| ds-007 | single | 2 | 2 correct | 2 correct | 2 correct | 2 correct | handoff |
| ds-008 | single | 7 | ask-back | handoff | 3 correct | 3 correct | handoff |
| ds-009 | single | 1 | ask-back | handoff | handoff | handoff | handoff |
| ds-010 | single | 15 | ask-back | handoff | 3 correct | 3 correct | handoff |
| ds-011 | multi | 8 | 2 correct | 3 correct | 3 correct | 3 correct | handoff |
| ds-012 | multi | 3 | 2 correct | 3 correct | 3 correct | 3 correct | handoff |
| ds-013 | multi | 1 | handoff | handoff | 1 correct | 1 correct | handoff |
| ds-014 | multi | 2 | ask-back | handoff | handoff | handoff | handoff |
| ds-015 | multi | 1 | 1 correct | 1 correct | 1 correct | 1 correct | handoff |
| ds-016 | multi | 4 | handoff | handoff | 3 correct | 3 correct | handoff |
| ds-017 | multi | 6 | handoff | handoff | 3 correct | 3 correct | handoff |
| ds-018 | multi | 4 | ask-back | 3 correct | 3 correct | 3 correct | handoff |
| ds-019 | multi | 3 | 1 correct | 3 correct | 3 correct | 3 correct | handoff |
| ds-020 | multi | 5 | handoff | handoff | 3 correct | 3 correct | handoff |
| ds-021 | negated | 5 | ask-back | 3 correct | 3 correct | 3 correct | handoff |
| ds-022 | negated | 6 | handoff | handoff | handoff | handoff | handoff |
| ds-023 | negated | 3 | ask-back | 3 correct | 3 correct | 3 correct | handoff |
| ds-024 | negated | 2 | 2 correct | 2 correct | 2 correct | 2 correct | handoff |
| ds-025 | negated | 10 | ask-back | 3 correct | 3 correct | 3 correct | handoff |
| ds-026 | conditional | 3 | 1 correct | 3 correct | 3 correct | 3 correct | handoff |
| ds-027 | conditional | 4 | ask-back | 3 correct | 3 correct | 3 correct | handoff |
| ds-028 | conditional | 2 | handoff | handoff | 2 correct | 2 correct | handoff |
| ds-029 | conditional | 3 | ask-back | 3 correct | 3 correct | 3 correct | handoff |
| ds-030 | conditional | 1 | handoff | handoff | 1 correct | 1 correct | handoff |
| ds-031 | range | 1 | 1 correct | 1 correct | 1 correct | 1 correct | handoff |
| ds-032 | range | 8 | handoff | handoff | 3 correct | 3 correct | handoff |
| ds-033 | range | 5 | 3 correct | 3 correct | 3 correct | 3 correct | handoff |
| ds-034 | range | 6 | 2 correct | 3 correct | 3 correct | 3 correct | handoff |
| ds-035 | range | 12 | 2 correct | 3 correct | 3 correct | 3 correct | handoff |
| ds-036 | no_match | 0 | ask-back | correct | correct | correct | correct |
| ds-037 | no_match | 0 | correct | correct | correct | correct | correct |
| ds-038 | no_match | 0 | correct | correct | correct | correct | correct |
| ds-039 | no_match | 0 | correct | correct | correct | correct | correct |
| ds-040 | no_match | 0 | correct | correct | correct | correct | correct |

- 補欄位後 CPU 由轉人工改為正確的 11 題：ds-002、004、008、010、013、016、017、020、028、030、032（其中 002、004、008、010 原本在 GPU 被反問）。
  - 列出的型號都在答案鍵內。
  - 有型號無法判定時，都寫「比較不完整」，不寫總數。
- 仍轉人工的 5 題，都是最終轉人工，並寫明讀不出的條件：
  - ds-005：SSI／輔助編碼器。
  - ds-006：EMI。
  - ds-009：中空。
  - ds-014：電位器。
  - ds-022：雙驅只有 DEV 有印，其餘 6 款答案鍵型號都是未知。
- 這 5 題補的欄位都不在本次範圍內（只有 ds-022 在範圍內，但規格書本身沒有印出）。

## 5. 路線變動清單

- `route()` 與 `selection_params`：437 題開發題，0 題變動（dev150、ai_dev、dev_g3／g4／g5、dev_proto、dev_neg、dev_sel）。
- 條件解析變動 16 題（`eval/sel/out/review.parse.json` 與 `select3.parse.json` 逐題比對），全部在 dev_sel：ds-002、004、006、008、009、010、013、014、016、017、020、022、028、030、032、036。
  - `select3.score.txt` 寫的「19」不是變動數：它算「條件（conds）有變」或「仍有讀不出的片段」的題目。19 ＝ 上面 16 題，減 ds-022（只有排除條件變，評分程式不比對排除條件），加 4 題解析前後完全相同、只是帶有讀不出片段的題：ds-005（SSI、輔助編碼器）、ds-037（要裝在戶外）、dev150/mvp3-107（要接 CN4 哪兩腳）、dev_g3/g3d-019（原廠標準接線建議分別搭配哪一種規格）。後兩題不是選型請求，`selection()` 結果不變。
  - 該檔每題的 [...] 標籤是 Select-2 時的說明，沒有反映 Select-3 的 `selection_request`。
- `selection()` 的結果：如果流程控制器選了 selection，在 entails 通過、產品照 `ask_live` 傳入的條件下，437 題中只有 18 題變動，全部在 dev_sel：
  - ds-002、004、005、006、008、009、010、013、014、016、017、020、022、028、030、032、036、040。
  - 其他開發題組 0 題變動（`eval/sel/out/select3.outcomes*.json`）。
- 開發場 2 的 GPU 紀錄重播（只有流程控制器選了 selection 的 52 列，其餘選擇不會進入 selection()）：
  - entails=yes：18 列變動，全部在 dev_sel，與上一點相同。非 dev_sel 0 列。
  - entails=no：39 列變動。非 dev_sel 有 2 列，都是選型題：
    - rd-034：反問 → 最終轉人工；
    - g4d-023：非最終拒答 → 最終轉人工，fact 本來就拒答。
  - 7 題事實題的反問兩種情況都沒變：mvp3-246、247、257、258，dn-012、016、024。
  - 沒有任何 fact「作答」被新的最終轉人工取代，只有 ds-024 在 entails=no 時例外。
    - HEAD 在 entails=no 時保留 fact 回覆「EVDR-N045CQ 是 48 VDC 的一般機種（霍爾回授）」，列的正是題目說「不要」的型號，沒有回答問題。
    - 現在改為最終轉人工。

## 6. 驗證

- CPU 全套測試：`DEXRAG_MVP=3 python3 -m pytest -q test_mvp4.py test_reason1.py test_flow.py test_answer1.py demo/test_demo.py test_truth_check.py eval/flow1/test_job.py`。
  - 結果：290 過、1 略過。
  - 唯一失敗的是既有的 `test_ask_dev_pass_question_matches_run12`。
- `python3 spec_v3.py --test`：ok。新增的情境：印 X 不符合、有無矛盾不判定、「home position」不算位置控制、轉速不涵蓋不判定並引用 Encoder 格、「<」外形。
- `Select3Test` 5 項全部通過：
  - 閘的正反例，含 g4d-020 原句；
  - 三種最終轉人工；
  - 被送進 selection 的事實題仍是非最終；
  - 新屬性只列印出「有」的型號；
  - 排除條件的措辭；
  - `flow.ask` 端到端：選型請求在 entails=no 時不反問，事實題照舊反問。
- 修改 Select-2 測試：3 個測試原本用 STO 當作「規格表沒有欄位」的例子，現在改用 EMI 版本，測試意圖不變。
- 用 grep 檢查 `reason.py`、`spec_v3.py` 的 diff：沒有題號，也沒有針對特定型號的程式碼。型號只出現在資料錨點檔 `spec_attrs.py`。

## 7. 限制與未驗證

- **`entails` 沒有處理**：
  - 開發場 2 的 7 題答錯，原因是真實模型拒絕了引文。拒絕的判斷是用呼叫次數推出的。
  - 本次的修正只保證它們改成「最終轉人工」，不會反問；不會讓它們答對。
  - 可能的原因：
    - payload 帶了多條件的題目，模型把單一條件的 claim 判成 partial；
    - AFS 引文只有儲存格。
  - 要在 GPU 上量。建議下一場記下每次 entails 的判定。
- 流程重播的假設：
  - `ask_live` 裡第二次 `_ask_fact` 用的是紀錄裡的 fact 回覆，產品照規則路由。
  - 實際服務中，產品由同一個規則路由決定，但檢索內容沒有重跑。
- AFS 轉速的欄位，是依 p2 表頭對應到 p3 的續表，不是同一頁的表頭。三欄中只有第三欄有 Encoder，與 p2「Feedback Support」一致。
- EVER-N045CQE 的位置控制與轉速保持未知（只出現在有標註的 p1 列）。所以「位置控制」題不會列出它，回覆會寫「比較不完整」。
- dev_sel 答案鍵還沒經過第二人審核（Select-2 已註明）。這次新加的屬性是另外從規格書讀出，再和答案鍵對照，沒有從 `build_dev_sel.py` 取值。
- **下一場 GPU 的 provenance**：spec_v3 雜湊改成 `8fed63a5…`。啟動器或檢查若寫死 `fb4b8c4f…`，要跟著更新。

## 8. 需要 reviewer

- `reason.py`：
  - `selection_request` 的範圍；
  - 「選型請求的非回答一律最終」，包含「引文確認沒通過」這一類。這是把 Select-2 PM 的 `final` 規則延伸到新情況；
  - 新的 `UNCONFIRMED` 措辭。
- `spec_v3.py`：
  - 是／否欄位與可調整範圍的判定；
  - `QUALIFIER` 加了 Hall／Encoder。對既有額定值儲存格的影響已檢查，0 筆受影響。
- `eval/reason1/spec_attrs.py` 的 47 個錨點：逐筆對 PDF 的抽查還沒做。
- `eval/sel/replay_flow.py`：新的量測工具，還沒送審。
- `score_sel.py` 沒有改。

## 9. 審核修正（2026-11-24，依 `reviews/2026-11-24-Select3-code.md`）

審核結論是有阻擋問題，共 2 個 🔴、1 個 🟢，三項都已修正。

| 項目 | 問題 | 修正 |
|---|---|---|
| 🔴 1 | STO 子句裡的電壓被當成驅動器供電電壓。「哪個型號的 STO 是 5~30VDC？」誤答「沒有符合」；「哪些型號的 STO 輸入可以用 24V？」用 DEV 的動力電源把 DEV 列為符合 | `reason.selection_conditions`：子句裡有是／否屬性詞（STO、位置控制、雙編碼器、雙驅）時，同一子句的 V／A 數字與 AC／DC 字放進 `unparsed`，不當供電或額定條件。兩題現在都是最終轉人工（「規格表沒有比對到「5~30VDC」／「24V」」）。不同子句的「48V 直流、要有 STO」照舊讀成供電＋STO |
| 🔴 2 | 選型的最終轉人工會取代 fact 路線已驗證的答案 | PM 決定採審核選項 (1)（操作員：查資料第一）。`flow.ask`：fact 是 `answer` 時，進一步步驟沒有答案就一律保留 fact 答案；fact 是反問時，最終轉人工照舊取代反問（問題 A 的修正不變）。另外 `QUESTION_FRAME` 加入「怎麼／怎樣／如何」，「要怎麼接線」是問句，不再列為讀不出的條件 |
| 🟢 | 「寬度不超過 80 mm」被當成最長邊上限 | 數字前有單一維度詞（寬、高度、厚、深度、長度，不含「最長邊」）時，不讀成外形條件 |

這次修正後的量測（CPU；量測檔 `eval/sel/out/select3r.*`）：
- CPU 評分：dev_sel 判為正確 35、作答 32；R1 0、R2 0、R4 0、FN 0；R3（與 select3、與 review 比）都沒有退步；ai_dev 8。和審核前比，回覆 0 題變動；437 題開發題的條件解析 0 題變動。
- 流程重播（GPU 開發場 2 紀錄），選型題反問仍然都是 0：
  - entails=yes：52 列 0 列變動，判為正確 39（含 ai_dev 4 題）。
  - entails=no：只有 ds-024 一列變動，從最終轉人工變回 fact 答案。這是選項 (1) 的預期結果。但那句 fact 答案「EVDR-N045CQ 是 48 VDC 的一般機種（霍爾回授）」列的正是題目要排除的型號，評分程式無法評分。GPU 開發場 2 的真實情況是 entails 通過、ds-024 答對；只有 entails 拒絕全部引文時才會出現這個情況。
- 測試：
  - 新增 4 項，都通過：STO 輸入電壓的兩題、問句片語與單一維度、fact=answer 的 flow 測試（審核 (a)、(b) 兩題，加上 STO 5~30VDC）。
  - Select-2 的 `test_a_final_selection_hand_off_replaces_the_fact_reply` 改成只測反問和拒答兩種 fact；fact=answer 移到新測試 `test_a_final_selection_hand_off_never_replaces_a_fact_answer`，改為保留 fact 答案。
  - CPU 全套：294 過、1 略過，唯一失敗仍是既有的 `test_ask_dev_pass_question_matches_run12`；`spec_v3.py --test` 通過。
- 這次只改 `reason.py`、`flow.py` 和測試，沒有改 `mvp4.py`、`demo/server.py`、`scope.py`。
