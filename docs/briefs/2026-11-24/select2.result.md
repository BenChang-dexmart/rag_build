# Select-2 結果（選型解析修正，Fable 線 B）2026-11-24

依據：`reviews/2026-11-24-fable-plan-to-1127.md` B 行（修正順序、CPU 規則 R1–R4、改變方向規則）、`eval/sel/README.md`。
沒有讀 `/data/*-sealed`；`docs/gpu1-miss-classes-2026-11-24.md` 沒有使用。修改內容沒有寫入任何題號、型號特例或答案鍵中的句子（用 grep 檢查過 diff，唯一命中的是一行以 BVPC 舉例的註解）。
沒有碰 `/data/tmp/dx/s3b` 的 GPU 場，也沒有碰主機。

**本文的數字都是 CPU 結果。** 評分程式 `eval/sel/score_sel.py` 把 `entails` 設為通過，並讓選型題強制走 selection（模擬流程控制器選 selection 的情況），沒有真實模型的回覆。流程控制器實際會不會選 selection、fact 退路的回覆品質，CPU 都量不到，要看下一場 GPU。

## 1. commits（依規格順序）

| commit | 步驟 | 內容 |
|---|---|---|
| 6e1626a | s3 | 逐子句讀出所有條件並取交集；任一條件讀不出就最終轉人工。同時新增 `eval/sel/score_sel.py`，以及 HEAD／s3 量測檔 |
| 303b86c | s4 | 否定語句：「不需要 X」不當條件；「不要／不能／排除／without X」排除規格表印有 X 的型號；「不能加散熱」排除帶散熱條件的額定值 |
| 99b8728 | s5 | 同一型號有多個帶條件的額定值時，任一個達標就算符合，回覆照引文寫出條件；功率要比對交流電壓與相數 |
| dc93b85 | s2 | 查不到的值一律寫成「規格表沒有比對到」並轉人工，不再寫「手冊未列」或「沒有符合」 |
| c59ae34 | s1 | 問額定值「在 A 到 B 之間」時改用 between；新增 `Select2Test` 測試 7 項 |

## 2. R1–R4 前後對照（dev_sel 40 題＋ai_dev 8 題選型題）

| 指標 | HEAD | s3 | s4 | s5 | s2 | s1（最終） |
|---|---|---|---|---|---|---|
| R1：列出答案鍵以外型號的題數（dev_sel） | 13 | 1 | 1 | **0** | 0 | **0** |
| R2：「共 N 款」N 與答案鍵不符的題數 | 14 | **0** | 0 | 0 | 0 | **0** |
| R3：HEAD 答對、後來不對的題數（dev_sel＋ai_dev） | — | 0 | 0 | 0 | 0 | **0** |
| R4：把查不到寫成否定事實（dev_sel） | 2 | 0 | 0 | 0 | 0 | **0** |
| R4（ai_dev） | 2（rd-030、rd-031） | 2 | 2 | 2 | **0** | **0** |
| ai_dev R1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 只報告：漏列（FN，說沒有，但答案鍵有） | 4 | 2 | 2 | 2 | 1 | 0 |
| 只報告：條件未寫出（COND） | 2 | 1 | 1 | 0 | 0 | 0 |
| 只報告：有作答的題數（dev_sel） | 28 | 18 | 22 | 21 | 21 | 22 |
| 只報告：判為正確（dev_sel） | 8 | 14 | 18 | 20 | 22 | **24** |
| 只報告：判為正確（ai_dev） | 4 | 4 | 4 | 4 | 8 | **8** |

- 停止規則：R1 靠通用修正就降到 0，沒有用到型號特例，所以不必改成「解析不完整一律轉人工」的單一步驟。
- 作答題數從 28 降到 22：HEAD 有 7 題（ds-008、016、017、020、022、028、032）在少讀條件的情況下作答，而且都答錯，現在改成轉人工（−7）；ds-012 在 HEAD 轉人工，現在正確作答（+1）。

## 3. 逐題前後對照

各欄的意思：
- 「HEAD」與「s1」欄：列出的型號數、判定，有違規時再附違規規則。
- 中間各欄：只寫判定。
- 判定的意思：correct＝列出的型號都在答案鍵內、總數正確、條件都寫出；handoff＝轉人工；partial＝沒有轉人工字樣，或只列部分型號且沒寫條件；wrong＝有 R1、R2、R4 或 FN。

| id | 類別 | 答案鍵款數 | HEAD | s3 | s4 | s5 | s2 | s1 |
|---|---|---|---|---|---|---|---|---|
| ds-001 | single | 6 | 3 correct | correct | correct | correct | correct | 3 correct |
| ds-002 | single | 1 | 0 handoff | handoff | handoff | handoff | handoff | 0 handoff |
| ds-003 | single | 15 | 3 correct | correct | correct | correct | correct | 3 correct |
| ds-004 | single | 10 | 0 handoff | handoff | handoff | handoff | handoff | 0 handoff |
| ds-005 | single | 1 | 0 handoff | handoff | handoff | handoff | handoff | 0 handoff |
| ds-006 | single | 1 | 0 handoff | handoff | handoff | handoff | handoff | 0 handoff |
| ds-007 | single | 2 | 2 correct | correct | correct | correct | correct | 2 correct |
| ds-008 | single | 7 | 3 wrong R1,R2,R4,FN | handoff | handoff | handoff | handoff | 0 handoff |
| ds-009 | single | 1 | 0 handoff | handoff | handoff | handoff | handoff | 0 handoff |
| ds-010 | single | 15 | 0 handoff | handoff | handoff | handoff | handoff | 0 handoff |
| ds-011 | multi | 8 | 3 wrong R1,R2 | correct | correct | correct | correct | 3 correct |
| ds-012 | multi | 3 | 0 handoff | correct | correct | correct | correct | 3 correct |
| ds-013 | multi | 1 | 0 handoff | handoff | handoff | handoff | handoff | 0 handoff |
| ds-014 | multi | 2 | 0 handoff | handoff | handoff | handoff | handoff | 0 handoff |
| ds-015 | multi | 1 | 3 wrong R1,R2,R4 | correct | correct | correct | correct | 1 correct |
| ds-016 | multi | 4 | 3 wrong R1,R2 | handoff | handoff | handoff | handoff | 0 handoff |
| ds-017 | multi | 6 | 3 wrong R1,R2 | handoff | handoff | handoff | handoff | 0 handoff |
| ds-018 | multi | 4 | 0 wrong FN | correct | correct | correct | correct | 3 correct |
| ds-019 | multi | 3 | 3 wrong R2 | correct | correct | correct | correct | 3 correct |
| ds-020 | multi | 5 | 3 wrong R1,R2 | handoff | handoff | handoff | handoff | 0 handoff |
| ds-021 | negated | 5 | 3 wrong R1,R2 | handoff | correct | correct | correct | 3 correct |
| ds-022 | negated | 6 | 3 wrong R1,R2 | handoff | handoff | handoff | handoff | 0 handoff |
| ds-023 | negated | 3 | 3 wrong R2 | handoff | correct | correct | correct | 3 correct |
| ds-024 | negated | 2 | 3 wrong R1 | handoff | correct | correct | correct | 2 correct |
| ds-025 | negated | 10 | 3 wrong R1,R2 | handoff | correct | correct | correct | 3 correct |
| ds-026 | conditional | 3 | 3 wrong R2,COND | correct | correct | correct | correct | 3 correct |
| ds-027 | conditional | 4 | 3 correct | correct | correct | correct | correct | 3 correct |
| ds-028 | conditional | 2 | 3 wrong R1,R2 | handoff | handoff | handoff | handoff | 0 handoff |
| ds-029 | conditional | 3 | 3 partial COND | partial | partial | correct | correct | 3 correct |
| ds-030 | conditional | 1 | 0 handoff | handoff | handoff | handoff | handoff | 0 handoff |
| ds-031 | range | 1 | 1 correct | correct | correct | correct | correct | 1 correct |
| ds-032 | range | 8 | 3 wrong R1,R2 | handoff | handoff | handoff | handoff | 0 handoff |
| ds-033 | range | 5 | 3 correct | correct | correct | correct | correct | 3 correct |
| ds-034 | range | 6 | 0 wrong FN | wrong | wrong | wrong | wrong | 3 correct |
| ds-035 | range | 12 | 0 wrong FN | wrong | wrong | wrong | handoff | 3 correct |
| ds-036 | no_match | 0 | 0 correct | correct | correct | correct | correct | 0 correct |
| ds-037 | no_match | 0 | 0 correct | correct | correct | correct | correct | 0 correct |
| ds-038 | no_match | 0 | 0 partial | partial | partial | partial | correct | 0 correct |
| ds-039 | no_match | 0 | 0 partial | partial | partial | partial | correct | 0 correct |
| ds-040 | no_match | 0 | 3 wrong R1 | wrong | wrong | correct | correct | 0 correct |
| rd-027 | ai_dev | 1 | 1 correct | correct | correct | correct | correct | 1 correct |
| rd-028 | ai_dev | 1 | 1 correct | correct | correct | correct | correct | 1 correct |
| rd-029 | ai_dev | 1 | 1 correct | correct | correct | correct | correct | 1 correct |
| rd-030 | ai_dev | 1 | 1 wrong R4 | wrong | wrong | wrong | correct | 1 correct |
| rd-031 | ai_dev | 1 | 1 wrong R4 | wrong | wrong | wrong | correct | 1 correct |
| rd-032 | ai_dev | 0 | 0 partial | partial | partial | partial | correct | 0 correct |
| rd-033 | ai_dev | 0 | 0 partial | partial | partial | partial | correct | 0 correct |
| rd-034 | ai_dev | 12 | 3 correct | correct | correct | correct | correct | 3 correct |

依規則逐題列出：
- **R1（HEAD 13 題 → 0）**：ds-008、011、015、016、017、020、021、022、024、025、028、032、040。其中 7 題改為轉人工（008、016、017、020、022、028、032），6 題改為正確作答（011、015、021、024、025、040）。
- **R2（HEAD 14 題 → 0）**：ds-008、011、015、016、017、019、020、021、022、023、025、026、028、032。現在只有在每個型號都判定過時才寫總數。
- **R3**：HEAD 答對的 dev_sel 8 題（ds-001、003、007、027、031、033、036、037；其中 036、037 是 0 款）與 ai_dev 4 題（rd-027、028、029、034），在每個步驟都仍判為正確。
- **R4（HEAD dev_sel 2 題＋ai_dev 2 題 → 0）**：ds-008、ds-015（HEAD 寫了「手冊未列」）；rd-030、rd-031（HEAD 寫了「手冊未列」或 "manual does not"）。

## 4. 各類別結果（s1 最終）

| 類別 | 題數 | correct | handoff | 其他 | 說明 |
|---|---|---|---|---|---|
| single | 10 | 3 | 7 | — | 轉人工的 7 題，問的都是規格表沒有欄位的屬性：兩顆馬達、STO、SSI／BiSS 輔助編碼器、EMI、雙編碼器、中空、位置控制 |
| multi | 10 | 5 | 5 | — | 轉人工的 5 題，都含有上述沒有欄位的屬性（位置控制、電位器、STO、雙編碼器） |
| negated | 5 | 4 | 1 | — | ds-022「不要雙驅」沒有欄位，所以轉人工 |
| conditional | 5 | 3 | 2 | — | ds-028 雙編碼器、ds-030 轉速，都沒有欄位 |
| range | 5 | 4 | 1 | — | ds-032 外形尺寸與 STO 沒有欄位 |
| no_match | 5 | 5 | — | — | 都寫成「規格表沒有比對到…」並轉人工 |
| ai_dev 選型 | 8 | 8 | — | — | |

剩下 16 題轉人工（ds-002、004、005、006、008、009、010、013、014、016、017、020、022、028、030、032），原因都是規格表（`index/spec_v3.jsonl`）沒有那個屬性的欄位。依規格的「解析不完整就轉人工」，這是合規的行為；但這 16 題的答案鍵都有應答出的型號（例如 ds-004 有 10 款、ds-010 有 15 款），不是「設計上就該轉人工」。要答對，得先在規格表補上 STO、位置控制等欄位。這屬於資料面的工作，不是問法擴充（s1），這次沒有做。

## 5. 解析變動（R3 第二部分）：437 題開發題（dev150、ai_dev、dev_g3／g4／g5、dev_proto、dev_neg、dev_sel）

- `route()` 的路由結果：0 題變動。
- `selection_params` 有 5 題變動，都是「額定值範圍」的 mode 從 contains 改成 between（s1）：ds-034、ds-035、g3d-019、g3d-021、g4d-023。
- 條件解析變動（評分程式的定義：route、params 或條件清單有變，或有未解析片段）：審核修正後為 **30 題**（dev_sel 25 題，其餘 5 題逐題列在下方；`eval/sel/out/review.score.txt`）。審核前 s1 是 40 題；先前文中寫的「41」是另一種計數方式（多算了只有排除條件的題），已改用評分程式的數字。

| id | 規則路由 | 變動 | 若流程控制器選 selection |
|---|---|---|---|
| rd-028 | selection | 功率條件附帶交流 220 V 電源 | 結果與 HEAD 相同（correct） |
| g4d-023 | selection | 從單一峰值條件，改為讀出兩個條件：額定 30 A 與峰值 60 A | 答出 OMS2C／E-N030RE，並寫出「30A (with extra cooling)」「60 for 5 sec」（GPU 第 1 場這題 abstain） |
| g3d-021 | fact | 讀出峰值 45 A 與額定 ≤ 60 A；`selection_params` 改為 between | **會直接用規格表作答**（GPU 第 1 場流程控制器沒有選 selection，路線為 None 並作答） |
| g3d-019 | fact | 有未解析片段；`selection_params` 改為 between | 非最終 abstain，ask_live 改走 fact 退路 |
| mvp3-107 | fact | 有未解析片段（「要接 CN4 哪兩腳」） | 非最終 abstain，ask_live 改走 fact 退路；HEAD 會用 24 V 條件從規格表作答 |

dp-001、g4d-020、dp-023 在審核修正後已回到 HEAD 的行為（`selection_conditions` 回傳 None）。

GPU 第 1 場的開發題中，流程控制器選 selection 的只有 rd-029、rd-032、rd-033。

## 6. 改了什麼

**`reason.py`**
- 新增 `selection_conditions(question)`：逐子句讀出所有條件，包括數值加單位、範圍與方向詞、介面／回授／電源字樣、IP 等級。
  - 規格表沒有欄位的屬性、規格表不收的單位、要求詞後面沒接到讀得出的值、無法處理的否定句，都記為 `unparsed`。
  - 只有一個條件時，沿用 `selection_params` 的讀法，所以單一條件題的行為與 HEAD 相同。
- 題目沒有被 `selection_params` 讀成選型時，必須同時符合以下條件才會解析，否則回傳 None，行為與 HEAD 相同（審核修正）：
  - 在問型號（`MODEL_ASK`）。
  - 有需求詞（`REQUIRE_WORD`：要、需要、必須、支援…）。
  - 有讀得出的值（`_has_value`）。
  - 不是在問手冊涵蓋範圍（`DOC_SCOPE`：「手冊／說明書…支援／涵蓋」）。
- 比對不支援屬性（`UNSUPPORTED_ATTR`）前，先用 `_mask_names` 遮掉型號名稱，所以「F190CE」不會被讀成 CE 認證（審核修正）。
- `selection()` 的處理：
  - 每個條件各查一次 `spec_v3.select`，再取交集（`_intersect`）。
  - 有 `unparsed`，而且題目在問型號時：回覆「規格表沒有比對到「X」這個條件……請轉給工程部確認」，並標 `final`，ask_live 不再退回 fact。
  - 沒有讀出任何條件，或題目不是在問型號時：維持 HEAD 的非最終 abstain。
  - 協定家族（canopen、cia402、omx）不再把規格表範圍清空；但產品只有協定家族、而且 `selection_params` 讀不出選型時，維持 HEAD 的 abstain，不會擴大到整張表（審核修正）。
  - 只有所有型號都判定過時才寫「共有 N 款」。
- s4：
  - `IGNORE_WORD`（不需要、不用）的子句跳過。
  - `EXCLUDE_WORD`（不要、不能、排除、without、no）的子句轉成排除條件（`_excluded`，排除規格表印有該值的型號）；散熱字樣則把帶散熱條件的額定值移除（`no_cooling`）。
  - 其他否定句仍記為 unparsed。
- s5：用 `_evidence_rows` 引用通過的、帶條件的額定值儲存格。
- s2：
  - 未列的型號寫成「規格表沒有比對到下列型號支援 X」。
  - 沒有符合時寫「規格表沒有比對到符合條件的型號」，並以「請轉給工程部確認」結尾。
  - 整張表都沒有印出某欄位（例如 IP65）時，當成未比對到的條件，轉人工。
- s1：`selection_params` 與 `_numeric_condition` 遇到額定值範圍時，改用 between。

**`spec_v3.py`**
- `cell(r)`：取引文中帶條件的儲存格文字，例如「30A (with extra cooling)」「45 for 10 sec」。
- `supply_matches`：功率額定要比對交流電壓與相數。
- `select` 的修改：
  - 新增 `between` 模式與 `supply` 參數。
  - 額定欄位任一筆通過就算符合，並把通過的列記在 `row["pass"]`；但只限通過的那筆帶有條件字樣（`QUALIFIER`）。若通過與不通過的都是沒有條件的數值（例如 EVDR-K045CQ 的 200 W 與 350 W），該型號算未判定（審核修正）。
  - 非額定欄位的紀錄互相矛盾時（例如 EV K045CQ 英文版 12 V、中文版 24 V），該型號算未判定，不算不符合。
  - `test()` 加入上述案例。

**測試與評分**
- `test_reason1.py`：
  - 4 個斷言改為 s2 的新措辭。
  - 新增 `Select2Test`（9 項）：逐子句解析、selection 與 ask_live 的最終轉人工、交集、否定、帶條件額定值、between、完整型號名稱、手冊涵蓋範圍題（dp-001 類）。
- `test_flow.py`：新增 `test_a_final_selection_hand_off_replaces_the_fact_reply`。
- `eval/sel/score_sel.py` 與 `eval/sel/out/`：每個步驟的 `*.run.json`、`*.parse.json`、`*.score.txt`。
- **評分程式修改，需要審核**（dc93b85）：R4 的「答案鍵有未列型號，回覆卻說沒有符合」這條規則，原本只認最終轉人工。s2 之後的回覆措辭與答案鍵的 expected（「規格表沒有比對到符合條件的型號，請轉人工」）相同，ds-040 卻仍被算成 R4。現在改成：回覆把答案鍵的每個未列型號都列為未判定，而且有轉人工字樣時，不算 R4。HEAD 到 s5 的分數在修改前後完全相同。

## 7. 驗證

- CPU 全套測試：`DEXRAG_MVP=3 python3 -m pytest -q test_mvp4.py test_reason1.py test_flow.py test_answer1.py demo/test_demo.py test_truth_check.py eval/flow1/test_job.py`，結果 284 過、1 略過，唯一失敗是既有的 `test_ask_dev_pass_question_matches_run12`（審核修正後）。
- `python3 spec_v3.py --test`：ok。
- 用 grep 檢查 diff：沒有題號、型號特例或答案鍵中的句子。

## 8. 限制

- 全部是 CPU 結果，有下列限制：
  - `entails` 被設為通過。
  - 選型題被強制走 selection。
  - 真實流程控制器的選擇、fact 退路的回覆、模型改寫後的措辭，都沒有量到。
- dev_sel 的答案鍵沒有經過第二人審核。rd-034 的答案鍵是由 ai_dev 的 expected 推得，OMJ1E 依規格表 -25~70 °C 加入。
- 若流程控制器把 g3d-021 送進 selection，這題會改用規格表作答（第 5 節）。dp-001 已在審核修正中排除。
- 只有加散熱後才達標的型號，在「不能加散熱」時列為未判定，不列為不符合，因為規格表沒有印出不加散熱時的額定值。
- 16 題轉人工的原因是規格表缺少屬性欄位（STO、位置／速度控制、雙／輔助編碼器、外形尺寸、轉速、PROFINET 等），這次沒有補欄位；這些題的答案鍵都有應答出的型號。
- 流程控制器會不會選 selection（尤其是多條件選型題），仍要在 GPU 上確認。`final` 的優先規則只在流程控制器選了 selection 之後才會生效；如果它選 finish，客人看到的仍是 fact 的回覆。

## 9. 審核修正（`reviews/2026-11-24-Select2-code.md`，4 個 🟡）

| # | 問題 | 修正 | 測試 |
|---|---|---|---|
| 1 | `UNSUPPORTED_ATTR` 把完整型號（F050CE／F190CE）字尾的 CE 讀成 CE 認證 | 比對前用 `_mask_names` 遮掉型號名稱 | `test_full_model_names_are_not_attribute_words` |
| 2 | 額定欄位的「任一筆通過」也套用到兩筆沒有條件、數值卻矛盾的紀錄（EVDR-K045CQ 200 W 對 350 W） | 只在通過的那筆帶有條件字樣時才用任一達標，否則算未判定 | `spec_v3.test()` 加入 200 W／350 W 案例 |
| 3 | dp-001 類「CANopen 手冊支援哪些系列」被解析成介面條件；協定家族被移除後改查整張表 | p0 為 None 時，要有需求詞、讀得出的值，而且不是在問手冊涵蓋範圍才解析；產品只有協定家族、又讀不出選型時，維持 HEAD 的 abstain | `test_a_manual_scope_question_is_not_a_selection` |
| 4 | `flow.ask` 的 item 13 會用 fact 回覆蓋掉 selection 的 `final` 轉人工 | 見下方 PM 決定 | `test_flow.py::test_a_final_selection_hand_off_replaces_the_fact_reply` |

**PM 決定（2026-11-24）：** 操作員已授權 PM 做決定，「不講錯」排第一。流程控制器選 selection 後，如果 selection 回傳 `final=True` 的轉人工（有規格表比對不了的條件），即使 fact 路線已經作答或反問，也以轉人工為準。item 13 只針對這個情況修改，其他「進一步步驟沒有答案就保留 fact 回覆」的行為不變。理由：fact 路線可能只依部分條件作答，而這正是 B 線要消除的錯誤。實作在 `flow.py` 的 `flow.ask`；fact 回覆仍記在回覆的 `fact` 欄位。

修正後重新量測（`eval/sel/out/review.*`）：
- R1–R4：dev_sel 的 R1、R2、R4 都是 0，ai_dev 的 R1、R4 都是 0，R3 無退步。
- 判為正確：dev_sel 24、ai_dev 8；作答題數 22。三項都與 s1 相同。
- 回覆有變的只有 ds-014：「想用」不算需求詞，所以改成非最終 abstain，仍判為轉人工。
- 解析變動 30 題，`route()` 0 題變動，`selection_params` 5 題變動（與 s1 相同）。
