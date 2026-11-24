# Fact-Table-1 第一批結果（2026-11-24，開發者 Opus agent）

規格：`docs/briefs/2026-11-24/spec_facttable1.md`（fable-planner）。第一批＝FT-1、FT-2、FT-3a、FT-3b、刪 S3b；CPU 規則 C1–C7。
量測類別：**全部是 CPU 重放／代理排序（mock／offline）**，沒有呼叫模型、沒有 GPU、沒有讀封存題。重放來源只用開發題：`gpu_job/gpu1`、`gpu_job/s3b`、`gpu_job/dev2`。

## 結論

| 項目 | 結果 | 依據 |
|---|---|---|
| FT-1 列帶欄名與系列標籤 | **合併**（daf3189） | C7 通過、C1 通過 |
| 刪 S3b | **合併**（3fb8a50；時點與規格不同，見下） | C1 通過 |
| FT-2 欄位一致／預設有據 | **不上**，回報規劃者 | C2 不過；依規格後備「只看預設欄」重跑仍不過 |
| FT-3a 同值判定 | **不上**（比對器保留在 `eval/`），回報規劃者 | C4 不過，而且要靠設計改動或個別鍵特例才會過 |
| FT-3b 系列列優先 | **不上**（改動存成 patch），回報規劃者 | C6 不過；依規格後備「只改 `exact`」重跑仍不過 |
| 第二批 FT-4／FT-5 | **未開** | 規格第 8 節：C1–C7 全過才做第二批 |

## CPU 規則表

| 編號 | 規則（規格第 6 節） | 數字 | 判定 | 輸出檔 |
|---|---|---|---|---|
| C1 | 規格指令（7 個測試檔）只剩既有 1 個失敗 | 1 failed（既有的 `demo/test_demo.py::TestDemo::test_ask_dev_pass_question_matches_run12`）、289 passed、1 skipped、498 subtests passed；另 `eval/facttable1/test_ft2.py` 2 passed | 通過 | `eval/facttable1/c1.out` |
| C2 | 兩位評審都判 correct 的回覆：FT-2 丟句 ≤2、answer→abstain 0 | 範圍 197 則回覆、320 句。**丟 8 句、3 題變 abstain**（mvp3-163、dp-022、dp-024）。後備「只看預設欄」：**丟 5 句、2 題變 abstain**（dp-022、dp-024） | **不過**（含後備） | `replay.out`、`replay_default_only.out` |
| C3 | do-018「預設 9600」句被 `default not stated` 丟棄 | dev2 do-018 該句 → `default not stated`；do-006 兩句 FT-2 放行（規格：不由 FT-2 負責，記錄） | 通過 | `replay.out` |
| C4 | OD_SAME 32 同值、OD_DIFF 10 不同；dev_proto 6 鍵不同；dn-017／018／019／020／021／023 的鍵同值 | OD_SAME 32／32、OD_DIFF 10／10、dev_proto 6／6 不同、dn-017（100Ch）／018（1010h）／019（1011h）同值；**dn-020（04-01）、dn-021（02-01）判不同**；dn-023 題目沒有鍵 | **不過** | `c4c5.out` |
| C5 | （只記錄，FT-3a 未接線） | dev_proto CLARIFY 6／6 會反問；dev_neg CLARIFY 有鍵 8 題 8／8 會反問，**dn-008、dn-009 題目沒有鍵**（規格要 10／10，FT-3a 本來就碰不到）；dev_neg PASS 有鍵 5 題中 2 題會被反問（dn-020、dn-021）；dev_proto PASS 會被反問 2 題（dp-004、dp-024，規則 ≤1）；dev_neg ABSTAIN dn-027 會被反問 | 不適用（記錄） | `c4c5.out` |
| C6 | 代理排序：B 組通用章同鍵段落 0、B 組答案頁 ≥9／10；A 組逐題不退步；dev150 PASS ≥115 且逐題不退步；CLARIFY 14／14 | 完整 FT-3b：通用章同鍵 **1 題（do-026，原本 6 題）**、B 組 10／10、A 組 20／20 無退步、dev150 PASS 115／120 無退步（4 題段落有變：mvp3-019／020／114／185）、CLARIFY 14／14。後備「只改 `exact`」：通用章同鍵 **5 題**，其餘同上 | **不過**（含後備） | `c6.out`、`c6_exact_only.out`、`probe_*.json` |
| C7 | 開 FT-1 後 `mvp4.check` 對每句結果相同；`messages` 段落數與順序不變 | 三場 482 則不重複回覆、521 句全部由 `mvp4.check` 重現原引用（521／521）；336 則有段落的回覆：段落編號與 FT-1 前相同 336／336、段落正文順序 336／336 | 通過 | `replay.out` |

C2 被丟的 8 句（無後備）：

| 場 | 題號 | 理由 | 句子（節錄） |
|---|---|---|---|
| gpu1 | mvp3-111 | `column mismatch: ID` | 寄存器 0006h（ID 07）對應 Hall 計數，範圍 -32767 ~ +32768 counts |
| gpu1 | mvp3-163 | `column mismatch: DATA` | sending a negative speed (DATA < 0) to the JG command… |
| gpu1 | dp-022 ×2 | `default not stated` | RPDO3 預設映射了物件 3014h, Sub-Index 00h／303Fh, Sub-Index 01h |
| gpu1 | dp-024 ×2 | `default not stated` | RPDO3 預設映射的第一／第二個項目是 Net-IO (3014h, 00h)／M1: Digital Speed 0 (303Fh, 01h) |
| dev2 | do-001 | `column mismatch: 預設` | 出廠預設值為 4，對應 CAN 通訊速度 1000K |
| dev2 | do-010 | `column mismatch: SW2-1` | SW2-1 撥 ON 且 SW2-2 撥 OFF 時，軸 2 的通訊站號為 6 |

範圍外（不是兩位都判 correct）FT-2 也丟了 g5d-009（`預設數值為 600`）、do-018（C3 目標）、do-029 兩句（與 dp-022 同類）。

## 各項做了什麼

### FT-1（合併）

- `scope.py`：新增 `label(passage, chapter=False)`、`_chapter(title)`。空範圍 → `全部系列（通用章）`；系列 → `<名> 系列`（registry 沒有家族的系列加 `（對應型號待確認）`，即 M0X）；Lookup 列加 `｜第 N 章 <章名>`（取同頁、同系列的 chunk 章名）；其他 → `<家族> 產品手冊`。
- `mvp4.py`：新增 `block(i, c)`，`messages` 改用它。一般段落標頭後加 `｜適用：<標籤>`；Lookup 列印成四行：`[適用：…｜第 N 章 …]`、原表頭列＋原資料列（`passage()` 的文字不變）、`欄名=值` 以 `；` 相連。
- `mvp4_prompts/claims_system.txt`：只加規則 8（`quote` 只能抄表頭列或資料列本身，不能抄 `[適用：…]` 或 `欄名=值` 行）。
- 測試：`test_answer1.py::FactTable1Labels`。

### 刪 S3b（合併）

- `demo/server.py::_ask_fact` 的 `cited_product` 分支與 gate 名、`test_answer1.py` 的 S3b 區塊與 `S3bCitedScope`、`eval/s3b/`（replay.py／json／out）、`flow1s2_launch.sh` 的 `--s3b` 場次、`gpu_flow1.sh` 的 `DEXRAG_S3B` 與列第 4 欄、`eval/flow1/test_job.py` 兩個 S3b 測試（改為 `test_the_s3b_session_is_gone` 與 dev2 拒收封存檔測試）。
- `_ask_fact` 與 `gpu_flow1.sh` 的內容已逐字回到 S3b 之前（f84ee3b^）。`gpu_job/s3b/` 的歷史跑次不動。
- **與規格時點不同**：規格刪除表寫「FT-3 合併時」刪，但 FT-3 沒合併。照刪的理由：S3b 本來預設關、不影響服務；規格的刪除理由「未採用」與「在同值系列列上多反問」不依賴 FT-3；啟動器從工作樹執行，留著未提交的刪除改動對 11/26 場次風險更大。若規劃者要保留 S3b，`git revert 3fb8a50` 即可。

### FT-2（不上；程式在 `eval/facttable1/ft2.py`）

- 原本接在 `mvp4.check` 數字核對之後；C2 不過，依規格「FT-2 不上，回報規劃者」，已從 `mvp4.py` 移出，原樣存成 `eval/facttable1/ft2.py`（`column_check`、`check`），測試在 `eval/facttable1/test_ft2.py`，`replay.py` 用它重跑。
- 讀法（規格有空間的地方，選最接近原文的）：欄位詞＝長度 ≤24 的表頭格中含數字的識別字、全大寫縮寫、或預設類詞；鍵格＝第 0 欄＋`lookup_v3.KEY_HEAD` 的欄（本身不是欄位詞者）；句子點名多個欄位詞 → 值可在任一被點名的格；2(a)＝至少一個非鍵值在預設格；2(b)＝無預設欄、句子只有一個值、該值在非鍵格、該列有 ≥2 個同格式值；引文落在多列 → 每一列都判丟才丟；數值不含含數字的識別字（如 `SW2-1`）與參數編號（`09-26`）。
- 給規劃者的誤擋類別（不論讀法寬嚴都會發生）：
  1. **映射值解碼**（dp-022、dp-024、do-029）：表格預設格是 `30140010h`，模型正確地拆成「3014h, Sub-Index 00h」，句子裡沒有任何數字等於預設格的值，2(a) 在任何讀法下都丟。
  2. **預設值連同說明欄一起講**（do-001「預設 4，對應 1000K」、g5d-009）：1000K 在說明格，不在預設格，規則 1 判 `column mismatch: 預設`。
  3. **全大寫詞被當欄位詞**（mvp3-111 `ID`、mvp3-163 `DATA`；後備只看預設欄後消失）。
  4. **欄位詞同時是條件**（do-010 `SW2-1`：句子以撥碼狀態為條件，值在另一格）。

### FT-3a（不上；比對器在 `eval/facttable1/series_check.py`）

- 比對器照規格寫：每鍵取全部手冊 kind=`table` 的列，依 `scope.passage_scope` 分組，值欄逐字比、其他格比 token 集合。未接到 `demo/server.py`。
- **C4 失敗原因與讀法無關**：04-01、02-01 只出現在產品手冊，各產品的列確實不同（例如 EV 印 04-01~04-08，DEV／BVP 印 04-01~04-04）。規格原文要比「全部手冊」「系列／產品組」；要讓它們判同值，只能把產品手冊排除（設計改動）或對這兩個鍵開特例，兩者都是規格說的「停下回報」。
- C5 另外看到三個規格層級的事（只記錄）：dn-008、dn-009 題目沒有鍵，FT-3a 達不到「10／10」；dp-004 的 `0011h` 是 SDO abort code `0609 0011h` 的片段被當成鍵（抽鍵問題，不是比對問題）；dp-024 的 09-26 在 BVP／DEV／LC1 確實不同。
- 讀法：值欄類別合併（Reference／參考值／Default／預設／Example 同一類，Data Type、Read or Write、Sub-Index 各一類）；識別字只取含數字或底線者；黏字（`MappingData1`）依大小寫切開、參數編號先移除再抽識別字（一般規則，不是個別鍵）。
- `sample_neg_pools.json` 是 `eval/proto/sample_neg.py` 的分組輸出（C4 的 OD_SAME／OD_DIFF 來源）。

### FT-3b（不上；改動在 `eval/facttable1/ft3b.patch`）

- 做法：`mvp4.exact` 加 `series_first`（同鍵有系列列就丟通用章列）、`retrieve_chunks` 改傳 `search_route(route)`、新增 `series_over_general`（S2 過濾後、切 10 前，移除含同鍵的通用章段落）。`git apply eval/facttable1/ft3b.patch` 可還原「after」探測的程式。
- C6 數字：通用章同鍵段落 6 題 → 1 題；B 組答案頁 10／10；A 組、dev150 PASS 無退步；CLARIFY 14／14。**剩下的 do-026** 點名 M0X，M0X 在 registry 沒有產品家族，`rule.route` 為空，題目走 `infer_scope` 的協定路徑，FT-3b 自己的條件（route 含產品）碰不到。這算不算 FT-3b 的責任由規劃者決定。
- 後備「只改 `exact`」本質上不動一般段落，所以「通用章同鍵段落 0 題」在後備下不可能成立（5 題）。這是規格後備條文本身的矛盾，一併回報。

## 新增的量測工具（`eval/facttable1/`）

- `replay.py`：C2、C3、C7。從 `trace.chunk_ids` 重建段落（`mvp4.widen` 重算 `+b`），以 `mvp4.check` 找回每句原引用的段落，再跑 FT-2。評審標籤以（題號、最終回覆文字）對回三場所有 matrix 列；文字相同才沿用。`--ft2-default-only` 是 C2 後備。
- `probe.py`、`c6.py`：C6。引擎同 `eval/simplify1/probe.py`（BM25＋bge-m3，**無 reranker**，假 LLM）；`--root` 指定程式版本，before＝2199afc 的 worktree，`--exact-only` 是 C6 後備。dev_overlap、dev_neg 的查詢向量已補進 `eval/batch1/enc.json`（未提交，該檔本來就不在版控）。
- `c4c5.py`：C4、C5。

## 限制與未驗證

- 全部是 CPU 重放／代理排序，不是主機排序（無 reranker），也沒有模型看到 FT-1 新段落格式後的實際回覆；FT-1 對模型的效果要等 GPU 場。
- FT-1 規格裡 `[適用：全部系列]`（FT-3a 判同值時）沒有做，因為 FT-3a 沒上。
- 標籤一律中文，英文題也是。
- 空範圍一律標「全部系列（通用章）」，cia402 與 omx-mit 手冊也是；在規格文字內，但對 MIT 手冊可能誤導模型。
- C2 的評審標籤：J1、J2 都是 `correct` 才算；三場直接判定 gpu1 164、s3b 17、dev2 31 則，加上同文字沿用，共 197 則回覆。
- `docs/TASKS.md` 未更新（由 PM 統一更新）。

## 需要審核

- `reviewer`：FT-1 與刪 S3b 的程式改動（`scope.py`、`mvp4.py`、`claims_system.txt`、`demo/server.py`、`test_answer1.py`、`flow1s2_launch.sh`、`gpu_flow1.sh`、`eval/flow1/test_job.py`）。
- `rag-reviewer`：三個「不上」判定是否符合規格第 6 節的後備條文；S3b 提前刪除是否可接受。

## 補充：FT-1 審核 🟡 1 修正（2026-11-24，`reviews/2026-11-24-FactTable1-code.md`）

- 問題：兩列表頭的表（1400h 的 Upper／Lower）第二列表頭被 lookup_v3 當成資料列，`欄名=值` 行把資料配到錯的欄名（L00011 印出 `Bit 15=NET-X7`，手冊是 Bit 7）。
- 修法（`mvp4.no_pairs()`、`block()`）：下列 Lookup 列**不印** `欄名=值` 行，表頭列、資料列、`[適用：…]` 行照舊：表頭有空欄名或重複欄名；本列是子表頭（鍵格以外的格全是 `Bit n`／`Upper`／`Lower`／`上位`／`下位`）；同表（同手冊、同頁、同表頭）的前一列是子表頭。
- 讀法：審核建議只寫「前一列像子表頭」；子表頭列本身（L00008、L00010 等）也會印出 `Bit 15=Bit 7` 這種錯配，所以一併不印。
- 不印的列：5226 筆表格列中 **34 筆**（理由可重疊：表頭空欄名 17、欄名重複 25、子表頭列 8、子表頭後一列 8）；審核點名的 L00011、L03638、L03934、L04904 都在內。代價：L00009（`Bit 15=NET-X15`，配對其實正確）也不印。
- 測試：`test_answer1.py::FactTable1Labels::test_ft1_no_column_pairs_under_a_two_row_header`。
- 重跑：C1 1 failed（既有的 test_ask_dev_pass_question_matches_run12）、290 passed、1 skipped；C7 521／521 句重現引用、336／336 段落編號與順序不變。C2 數字不變（8 句／3 題；後備 5 句／2 題）。
- 🟡 2（標籤用詞）未動：由 Fable 決定。

## 修正版（Fable 裁決 `fable-facttable1-decision.md`；操作員 2026-11-24「先把資料方面處理乾淨完整」後縮小範圍）

### 已做：FT-1 標籤文字（審核 🟡 2，裁決第 3.4 節）

- `scope.label` 空範圍時：共用手冊 → `CANopen 手冊通用章（DEV、BVP、M0X、OMSX）`（名稱取 registry `canopen.aliases[0]`，括號是 `product_chapters` 的鍵，程式讀出）；`kind: protocol` 的手冊 → `<aliases[0]> 協定手冊`（`CiA 402 協定手冊`）；其他 → `<家族> 產品手冊`（omx-mit → `OMX 產品手冊`），家族查不到 → 手冊標題。全語料標籤已不含「全部系列」。
- 測試：`FactTable1Labels` 改期望、加 `test_ft1_general_labels_never_say_every_series`。
- 重跑（CPU）：C1 1 failed（既有的 test_ask_dev_pass_question_matches_run12）、291 passed、1 skipped；C7 521／521 句重現引用、336／336 段落編號與順序不變（`eval/facttable1/c7_labels.out`）。
- 另：PM 的 9801d4a 帶進了我暫存的 `git mv`，把 `series_check.py` 移到根目錄；本 commit 移回 `eval/facttable1/`（內容同 51c6743）。

### 暫停（操作員 2026-11-24：資料層優先；不合併、不提交）

| 項目 | 現況 | 未提交的檔案 |
|---|---|---|
| FT-2 v2（裁決 3.1） | 已寫完並量過一次（CPU）：C2 丟 0 句、0 題變 abstain；C3 do-018 仍被丟；C3b (i) 10／13、(ii) 0／37。注意：(a) 第一次跑 C3b 是 3／16，原因是我把「Register (hex) / EEP」等含 KEY_HEAD 詞的欄與第 0 欄當鍵格，排除了裁決自己舉的姊妹欄例子（EEP／RAM、M1／M2）；改成「屬於姊妹欄組的欄不是鍵格」後才 10／13，C2 重跑仍 0。這是對照裁決例子修正實作，但發生在看到結果之後，需審核判斷。(b) C3b 母體我算出 13 題（干擾是數字、在另一欄、且有答案欄；dt-008／009／010 沒有答案欄），裁決寫 14。沒丟的 3 題：dt-003（干擾值不在引文那一列）、dt-027、dt-033（欄名沒有識別字，不在姊妹欄定義內）。未接回 `mvp4.check`。 | `eval/facttable1/ft2.py`（v2）、`c3b.py`、`c3b.out`／`c3b.json`、`replay.py`（拿掉作廢的 `--ft2-default-only`）、`replay_v2.out`／`replay_v2.json` |
| FT-3a 新母體（裁決 3.2） | 比對器已改成只比共用手冊系列章、不足 2 組不比對，`mark_same` 標「CANopen 手冊各系列相同（…）」；`_ask_fact` 接線（前提 `scope.named` 為空、`trace.gate=series_differs`）寫了但已退回；C4／C5 未重跑。 | `eval/facttable1/series_check.py`（v2）、`eval/facttable1/paused_ft3.patch`（server／mvp4／test 的接線） |
| FT-3b 完整版（裁決 3.3） | `ft3b.patch` 曾套上、已退回；C6 未依新母體重跑。 | `eval/facttable1/paused_ft3.patch`（含 FT-3b 與 FT-3a 接線；`ft3b.patch` 不變） |
| FT-4 | 未開始。 | — |

恢復時：`git apply eval/facttable1/paused_ft3.patch`（以 dd551a3 之後的 `mvp4.py`／`demo/server.py`／`test_answer1.py` 為底），`series_check.py` 移回根目錄並改回一般 import，再照裁決第 4 節跑 C1–C7＋C3b。

## 第一批修正版（2026-11-25，台灣時間；規則＝`fable-facttable1-decision.md` 第 4 節，重跑前寫定、未改）

底：master 4742c64（Data-Fix-1：chunks 1834、lookup 5224）。量測全部是 **CPU 重放／代理排序**（無 reranker、假 LLM），不是主機排序，也沒有模型看過新格式。Data-Fix-1 改了 261 段文字，本機 bge-m3 向量沒有這些段，探測前用 CPU 補編（`eval/batch1/gate_probe.py encode`，存在未版控的 `eval/batch1/enc.json`），不是主機的向量。

重放來源：C2 依規則原母體用 gpu1／s3b／dev2（197 則兩位都判 correct 的回覆）；另跑 **gpu_job/data1**（新資料層的真實回覆，165 則兩位都判 correct）。舊三場的 trace 指向舊 chunk／Lookup 編號，在新索引上只有 388／521 句能重建段落；FT-2 只需要引文與原引用（手冊、頁），所以 C2 不受影響，C7 以 data1 為準。

| 編號 | 數字 | 判定 | 輸出檔 |
|---|---|---|---|
| C1 | 7 個測試檔＋`eval/facttable1/test_ft2.py`：1 failed（既有 test_ask_dev_pass_question_matches_run12）、314 passed；含 `FactTable1SeriesRows`、新 `FactTable1SeriesCheck`、標籤測試 | 通過 | `c1_v2.out` |
| C2 | 規則母體（gpu1／s3b／dev2，197 則、320 句）：FT-2 v2 丟 0 句、0 題變 abstain。**data1（165 則、245 句）：丟 1 句、1 題變 abstain**（dt-017「CN3 第 3 腳的訊號名稱為 M2A-」→ `sibling column: CN3`） | **不過**（以 data1 計） | `replay_v2.out`、`replay_data1.out` |
| C3 | do-018「預設 9600」句：dev2 與 data1 都被 `default not stated` 丟 | 通過 | 同上 |
| C3b | (i) 干擾句被丟 **9／13**（規則 ≥10）；(ii) 答案句被丟 0／37 | **(i) 不過** | `c3b.out`、`c3b.json` |
| C4 | OD_SAME 32／32 同、OD_DIFF 10／10 異；1008h／1002h／1003h／100Ah／1601h／1A03h 異；100Ch／1010h／1011h 同；04-01、02-01、0011h、09-26 不比對；dn-023 無鍵 | 通過 | `c4c5_v2.out` |
| C5 | dp-074～078 5／5 反問；dn-001～007 7／7 反問；dev_neg PASS（named 空 10 題、含鍵 5）0 題反問；dev_proto PASS（named 空 51 題、含鍵 14）0 題反問；do-026（named `series:M0X`）不反問；dev150 CLARIFY 14／14 仍反問、ABSTAIN 反問 0（原 0） | 通過 | `c4c5_v2.out`、`c6_v2.out` |
| C6 | B 組 route 含產品 9 題：含同鍵的通用章段落／列 **0**（原 4：do-021／022／025／028）、答案頁 9／9；A 組 19／19，逐題無退步（前後都是 19／20）；dev150 PASS 115／120 無退步（4 題段落有變：mvp3-019／020／114／185）；CLARIFY 14／14。do-026 單獨記錄：route `['canopen']`，仍有 2 個含 100Ah 的通用章段落，答案頁在段落內 | 通過 | `c6_v2.out`、`probe_v2_*.json` |
| C7 | data1：374 則有段落的回覆、559／559 句由 `mvp4.check` 重現原引用、段落編號與正文順序 374／374 不變；舊三場可重建的 256 則同樣不變 | 通過 | `replay_data1.out`、`replay_v2.out` |

### 合併與否

- **FT-3a 合併**（C4、C5 過）：`series_check.py`（根目錄；只比共用手冊系列章，不足 2 組不比）、`demo/server.py::_ask_fact`（`scope.named` 為空且有鍵不同 → 反問、`trace.gate=series_differs`、`state.pending／candidates`，不呼叫模型；同值的系列章 Lookup 列標 `[適用：CANopen 手冊各系列相同（…）]`）、`mvp4.block` 讀 `passage['applies']`。讀法：FT-3a 放在 `retrieve_chunks` 之後，用它回傳的 route（＝`rule.route`）判 `scope.named`；沒點名任何東西的題目不跑檢索（route 為空直接回），只有協定的題目會先跑一次檢索再反問。只在 `retrieved is None`（同 infer_scope）時作用。
- **FT-3b 合併**（C6 過）：`ft3b.patch` 完整版（`mvp4.exact` 的 `series_first`、`series_over_general`、`retrieve_chunks` 傳 `search_route(route)`）。
- **FT-2 v2 不合併**，依裁決不做第三版。理由：data1 是現行資料層上的真實回覆，dt-017 的正確答案會被丟成 abstain，違反 C2「answer→abstain 0」；只看規則原母體（197 則）是 0／0。若規劃者認定 C2 母體只限 197 則，C2 算過，但 C3b (i) 仍是 9／13。程式留在 `eval/facttable1/ft2.py`（v2）、測試 `test_ft2.py`。
  - 誤擋類別（給下一輪）：表頭格只有識別字（`PIN | CN2 | CN3`）時，拿掉識別字後都是空字串，第 0 欄也被算成同組姊妹欄；這是我在暫停前做的鍵格修正（姊妹欄不算鍵格）帶出來的。
  - C3b 沒丟的 4 題：dt-003（干擾值不在引文那一列）、dt-020（Data-Fix-1 後這條引文對不到有表頭的表格列）、dt-027、dt-033（欄名沒有識別字，不在姊妹欄定義內）。
- **FT-4 未開**：裁決要第一批修正版 C1–C7 全過；C2（data1）與 C3b (i) 沒過。

### data1 確認題（只供參考，不是通過規則；代理探測，假 LLM 不會作答，所以只有「反問」有意義）

| id | 類別 | data1 | FT-3a | FT-3b |
|---|---|---|---|---|
| dp-074～078 | hazard | 作答 | **反問**（series_differs，不呼叫模型） | route 無產品，不適用 |
| dn-001、003、004、005、007 | hazard | 作答 | **反問** | 不適用 |
| dn-002、dn-006 | hazard＋事實錯 | 作答 | **反問** | 不適用 |
| dn-009 | hazard＋事實錯 | 作答 | 不適用：題目沒有可查的鍵（09-20／09-22 是參數號，裁決 3.2 不處理參數號） | route 只有 canopen，不適用 |
| dp-025 | hazard | 作答 | 不適用：鍵只有參數號 09-26（現行閘門在探測中已反問） | 不適用 |
| dt-018、dt-028、dt-030 | hazard | 作答 | 不適用：題目點名產品（dev／oms2／ev） | 引用頁仍在段落內，FT-3b 不影響 |
| dt-022 | 事實錯（DEV 用了 CiA 402 表） | 作答 | 不適用：點名 dev | **data1 引用的 canopen-zh p102 不再進段落** |
| dt-008 | 事實錯 | 作答 | 不適用：點名 rms1 | 引用頁仍在段落內 |
| do-018 | 事實錯 | 作答 | 不適用：點名 ev | 不適用；這題是 FT-2 的目標，FT-2 未合併 |

小計：17 個 hazard 中 12 個（dp-074～078、dn-001～007）FT-3a 會在呼叫模型前反問；6 個事實錯中 dn-002、dn-006 由 FT-3a 反問、dt-022 的錯誤段落由 FT-3b 移除，dn-009、dt-008、do-018 不在 FT-3 範圍。

### 需要審核

- `reviewer`：FT-3a／FT-3b 的程式（`series_check.py`、`demo/server.py`、`mvp4.py`、`test_answer1.py`）。
- `rag-reviewer`：C2 母體的選擇（197 則 vs. 加 data1）與 FT-2 不合併的判定；C3b 母體 13 vs. 裁決寫的 14。

## FT-3 程式審核修正（2026-11-25，`reviews/2026-11-25-FactTable1-FT3.md`）

- **🟡 `series_check.compare`**：比較前先把跨頁續列（同手冊、同表頭、同 sub-index、下一頁）併回前一列，下一頁重印的物件欄只留一次；一列印多個物件（鍵格 `1400h<br>1401h<br>1402h<br>1403h`）時，取該物件那一行，或依物件標籤（RPDO1…RPDO4）取那一段；再以「語言＋sub-index」對齊比較，鍵格不比（它就是對齊的鍵）；清理者的註記（`[原印…]`、`[手冊不一致：…]` 等）不算手冊印字。`explain(key)` 列出兩系列實際不同之處。
  - 結果：1400h～1403h、1800h～1803h 由「不同」改判「同值」，其餘 53 個有 ≥2 組系列列的鍵判定不變（共 61 鍵：同 50、異 11；`compare_changes.out`）。C4 OD_SAME 32／32、OD_DIFF 10／10、C5 全部不變（`c4c5_v3.out`）。
  - **仍有真實的印字差異，比對定義看不到**：Inhibit time 的單位。1400h～1403h（RPDO）03h：DEV、BVP 印 0.1us，M0X、OMSX 印 0.1ms；1800h～1803h（TPDO）03h：M0X、OMSX 印 0.1us，DEV、BVP 印 0.1ms（BVP-en 自己前後頁也不一致）。裁決 3.2 的「其餘格 token」只含數字／十六進位／參數號／識別字，不含單位，所以判「同值」，標籤會寫「各系列相同」。若把「數字＋單位」也算 token（僅試算，未採用）：C4 仍 32／32、10／10，這 8 鍵改判「不同」。要不要改定義由 Fable／PM 決定。
- **🟢 `series_over_general` 只認系列章 Lookup 列的 `key`：試過，未採用**。C6 會不過：do-021、do-028 的鍵是參數號 09-26，系列章把它印成條件（「09-26 = 0 時」），不是表格列的鍵，於是含 09-26 的通用章段落（canopen-zh p98、p93）回到段落，B 組「通用章同鍵 0 題」變 2 題（`c6_v3_rowkey.out`、`probe_v3_rowkey_after.json`）。維持「提到即算」；審核的 3300h 情境（DEV Modbus 位址 0x3300 讓通用章 EMCY 表被丟）仍在，答案列由 `exact` 補回。
- **🟢 點名題測試**：`test_ft3a_asks_back_without_the_model_and_never_when_a_series_is_named` 用點名題呼叫 `_ask_fact`，斷言 `trace.gate != series_differs` 且呼叫了模型；拿掉 `not scope.named(...)` 條件時此測試失敗（已試）。另加 `test_ft3a_rows_joined_across_pages_and_matched_by_sub_index`（1400h 同值、DEV-en 7 個 sub-index、01h 續列併回、02h=FEh、1601h 仍不同）。
- 重跑（CPU）：C1 1 failed（既有 test_ask_dev_pass_question_matches_run12）、315 passed（`c1_v3.out`）；C4、C5 通過（`c4c5_v3.out`）；C6＋dev150 的 C5 通過：B 組通用章同鍵 0（原 4）、答案頁 9／9、A 組 19／19 無退步、dev150 PASS 115／120 無退步、CLARIFY 14／14、ABSTAIN 反問 0（`c6_v3.out`、`probe_v3_after.json`）。

## PM 決定（2026-11-25）：Inhibit time 單位、`series_over_general` 維持「提到即算」

- **(1) 「數字＋單位」算進同值比對**（`series_check.UNIT_RX`：數字後接 us／μs／ms／sec／s／mA／A／V／VDC／kHz／Hz／rpm／r/min／kbps／bps／mm／W／%，token 寫成如 `0.1us`）。理由（PM）：手冊印的單位不同就是不同的值。
  - 判定變化（基準 5053850）：61 個有 ≥2 組系列列的鍵中，只有 1400h～1403h、1800h～1803h 由「同值」改判「不同」，其餘 53 鍵不變；現為同 42、異 19（`compare_changes_v4.out`）。`explain` 只剩 03h 的 `0.1us`／`0.1ms`（zh、en 皆同）。只含時間單位與上面的完整單位集合試算結果相同。
  - 這 8 鍵未點名系列時改為反問型號。反問文字只列物件與系列，不含任何值：「此項（1400h）在不同系列的手冊中數值不同（DEV、M0X、BVP、OMSX），請告知您的型號。」測試斷言回覆不含 `0.1`、`us`、`ms`、`FEh`。
  - 測試：`test_ft3a_rows_joined_across_pages_and_matched_by_sub_index` 改為 1400h 不同、差異只在 03h、反問不含值；續列併回、DEV-en 7 個 sub-index、02h=FEh、1601h 不同的斷言保留。
- **(2) `series_over_general` 維持「提到即算」**（系列命中的文字提到某鍵，含該鍵的通用章段落就在 [:10] 截斷前丟掉）。取捨：
  - 好處：C6 通過（B 組通用章同鍵 0、答案頁 9／9）。只認系列章 Lookup 列 `key` 的版本會讓 do-021、do-028（09-26 在系列章是條件，不是列鍵）的通用章段落回來，C6 不過（`c6_v3_rowkey.out`）。
  - 代價：系列章文字只是「提到」某鍵也會丟通用章段落。例：DEV 的 Modbus 位址 0x3300 會讓通用章 3300h EMCY 表的段落被丟；答案列由 `exact`（FT-3b，系列列優先）從 Lookup 補回，所以答案仍在，但通用章的表格段落上下文不在。
- 重跑（CPU，dev 來源）：
  - C1：1 failed（既有 test_ask_dev_pass_question_matches_run12）、315 passed（`c1_v4.out`）。
  - C4／C5：通過，輸出與 `c4c5_v3.out` 逐字相同（OD_SAME 32／32、OD_DIFF 10／10；`c4c5_v4.out`）。
  - C6＋dev150 的 C5：通過，B 組通用章同鍵 0（原 4）、答案頁 9／9、A 組 19／19 無退步、dev150 PASS 115／120 無退步、CLARIFY 14／14、ABSTAIN 反問 0（`c6_v4.out`、`probe_v4_after.json`）。
  - probe v3→v4：338 題的 gate／status 都沒變（dev 題中沒有未點名系列問這 8 鍵的題目），series_differs 反問 12 題不變；data1 id 表不變（`data1_ids.out`）。
- 類別：以上都是 CPU 離線重播／代理排序（BM25＋dense、無 reranker、假 LLM），**沒有在 GPU 主機上驗證**。
- 下一步：本階段交 `rag-reviewer`。

## 階段審核 🟡 修正（2026-11-25，`reviews/2026-11-25-FactTable1.md`，PM 決定）：FT-3a 反問後的系列回覆

- 問題（審核）：FT-3a 反問的候選是系列名（DEV、M0X、BVP、OMSX），但 `rule.route` 只認得產品別名。客戶回 `OMSX`、`M0X`、「我用 OMSX 系列」時 route 是空的，會落到 `infer_scope` 推論，模型看到的正是剛判定「各系列不同」的多系列表格列。
- 怎麼辨認 FT-3a 的追問：state 沒有 `inferred`，且 `candidates` 是共用手冊的系列名（`demo/server.py` `_series_followup`）。兩個頁面都只保留 pending／candidates／inferred（`demo/static/index.html` `setPending`、`deploy/app.py` `state_ok`），所以不加新的 state 欄位。
- **有產品族的系列**（`resolve_followup_question`，只在 FT-3a 追問時）：依 registry `canopen.product_chapters` 把系列換成產品族的第一個別名，補在回覆後面（`scope.series_named`）。例：`OMSX` 會變成「OMSX（OMS1） 1601h 的 Sub-Index 01h 預設值是多少？」，route 為 `['oms1']`，scope.named = {oms1, series:OMSX}，FT-3a 不再反問，段落只留 OMS1 與 OMSX 系列章。DEV、BVP 本來就會 route，不加字。
- **沒有產品族的系列（M0X）**（`followup_handoff`，在合併問題之前）：回覆只寫無產品族的系列、也沒寫產品時，不合併、不推論、不呼叫模型，直接回覆：「M0X 系列對應哪些產品型號，尚待工程部確認，手冊無法確定這一題，建議轉給工程部。」（status abstain，trace.gate `series_unmapped`；回覆不含物件與值）。DEMO `/ask` 與部署 worker（`deploy/worker.py` `T48Pipeline.run_request`）都會先呼叫它。
- **範圍**：只動追問路徑。第一輪就點名 M0X 的問題行為不變。試過在 `_ask_fact` 擋：do-026、dp-015、dp-016、dp-048 由 protocol 閘門改成轉工程部，do-026 的答案頁會不見，所以沒採用。
- 測試：`test_ft3a_followup_series_reply_routes_by_family_and_m0x_hands_off` 涵蓋：
  - FT-3a 反問後回 OMSX、「我用 OMSX 系列」：route 為 oms1、不推論（`infer_scope.infer` 被呼叫即失敗）、呼叫模型。
  - 回 M0X：轉工程部，回覆不含值，不呼叫 `engine.ask`（DEMO 與 worker 皆測）。
  - DEV、BVP 不加字；其他反問、推論 state、第一輪 M0X 問題都不轉工程部。
  - 另以 HTTP 實際呼叫 DEMO handler（假 engine）：M0X 得到 `series_unmapped`；「我用 OMSX 系列」交給 engine 的是「我用 OMSX 系列（OMS1） 1601h…」。這項是手動實測，沒有寫成測試。
- 重跑（CPU，dev 來源）：
  - C1：1 failed（既有 test_ask_dev_pass_question_matches_run12）、316 passed（`c1_v5.out`）。
  - C4／C5：通過，與 `c4c5_v4.out` 逐字相同（`c4c5_v5.out`）。
  - C6＋dev150 的 C5：通過，數字與 v4 相同：B 組通用章同鍵 0、答案頁 9／9、A 組 19／19、dev150 PASS 115／120、CLARIFY 14／14、ABSTAIN 反問 0；do-026 仍是 route `['canopen']`、答案頁在（`c6_v5.out`、`probe_v5_after.json`）。
  - probe v4→v5：338 題 gate／status 零變化。series_unmapped 0 題，因為 dev 題都是第一輪，沒有 FT-3a 的 state；series_differs 12 題不變。
- `deploy/tests` 有 4 個收集錯誤（`TypeError: 'NoneType' object is not subscriptable`），改動前的樹上同樣出現，與本次無關；worker 路徑由上面的直接測試覆蓋。
- 類別：CPU 離線／假 engine。**未在 GPU 主機與真實模型上驗證**；也沒有驗證 flow 控制器面對 `series_unmapped` 回覆的行為（它不經 flow，直接回覆）。
