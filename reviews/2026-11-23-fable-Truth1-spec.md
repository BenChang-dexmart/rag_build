# Truth-1 規格挑戰（fable-planner，2026-11-23）

對象：`docs/briefs/2026-11-23/spec_truth1.md`（Opus 草稿）。證據全部自己讀：`rag-flow1` 的 `mvp4.py`、`demo/server.py`、`reason.py`、`flow.py`、`mvp4_prompts/claims_system.txt`；`gpu_job/flow1s2/out/matrix.jsonl`（rd-023 兩個版本的回覆與 claims）、`gpu_job/flow1/judge/J1_p*.jsonl`／`J2_p4.jsonl`（rd-023 兩位評審）、`gpu_job/flow1s2/report3/report.md`、`gpu_job/flow1s3/report/report.md`（封存，只有計數與題號）、`docs/sealed-miss-classes-2026-11-23.md`、`reviews/2026-11-11-fable-Prod1-regression.md`、rag-flow1 `docs/MILESTONES.md` Flow-1／Prod-1 Result、Answer-1 與 Select-1 草稿的改檔清單。沒讀任何封存題文字。不改門檻、通過規則、封存題用法。

## 結論

1. **方向對，證據夠的只有兩題**：rd-023（開發題）與 q6h3-037（hw1 封存）都是「查資料路線的 claim，引文逐字存在、數字核對通過，但敘述超出引文」。`mvp4.check` 確實沒有任何語意核對（只看 passage 編號、引文在段落內、不是標題、數字在引文或題目裡），所以在 `mvp4.answer` 之後加一層語意核對（T2＋T3）是對的位置。rd-023 的矩陣列證實：查資料回覆只有兩條 claim，第二條「The speed upper limit is configured by parameter 02-01 Maximum Speed.」的引文是 02-01 Speed limit 那一列，「Maximum Speed」與「這就是警報 12 的上限」都不在引文裡；兩位評審都標 `inference_as_fact`。v1（finish）的純查資料回覆也被判事實錯誤，所以錯在查資料 claim 本身，不只在推理路線重印。
2. **封存的三個確認錯誤，Truth-1 確定能碰到的只有 0–2 題**：f1s-a-003 是選型（Select-1）；f1s-b-016 分類是 g2「引文正確卻套到錯的通訊介面」、f1s-b-046 是「手冊沒寫卻回答」——錯句在哪一層計數分不出來（草稿自己也標 UNKNOWN）。q10h16-092 依「參考版同一份查資料回覆卻沒答」推得是 v2 在查資料未答後走了下一步，T2–T4 碰不到它。所以 Truth-1 的開發題「0 錯誤」只證明 rd-023 修好且沒退步；封存類別要到 Gate-2 才看得到。這與草稿第 7 節的自評一致，規格要照實寫。
3. **T5 的流程規則與 T1 的合併工作沒有證據，砍掉或改成條件式交辦**；`flow.messages` 的改動、`DemoEngine.call_llm` 的呼叫方式（它把 `mvp4.SCHEMA` 寫死在 `response_format`，T2 用不了）、「不改提示詞是因為 Answer-1 會改」的理由（Answer-1 草稿 A5 明文**不改** `mvp4_prompts/`），這三處是草稿寫錯的事實。
4. **量測計畫能分「修好」與「變成不答」，但有一個漏洞**：rd-023 現在是 partial＋事實錯誤，不算在 ok 124 裡；它若變成拒答，ok 仍是 124、確認錯誤變 0、T8 的 1–3 條全過——「用不答換掉錯誤」正好過關。要加一條：rd-023 必須仍是 `answer`、保留警報 12 那條 claim、兩位評審判 correct 或 partial。另外 T3「只剩 partial 就 abstain」在 221 則查資料回覆裡有 135 則只有 1 條 claim，任何一個 partial 判決就把整題變拒答；這條規則要改成由 T7 的數據依事先寫好的規則決定，不是先寫死。
5. **兩天做得完的最小版本**：T2、T3（含開關）、T4（5 行）、T6 縮成 6 個案例、T7（重播腳本，11/24 晚那場 GPU 先跑）、T8 併入 11/25 合併版那場（關／開各一列）。T1 保留但移出關鍵路徑（1 小時 sealed-judge，結果只決定交給誰）。T5 砍成一句交辦規則。T9 照舊。

## 證據（可查）

- `mvp4.check`（`rag-flow1/mvp4.py:419-480`）：passage 範圍、引文在段落（含 `...` 跳格、表格列）、不是標題、數字／十六進位在引文或題目（PH-6 鄰行補數字）。沒有語意判斷。`mvp4.answer`（:526）：全部 claim 被擋才 `abstain`。
- `DemoEngine._ask_fact`（`demo/server.py:357-410`）：`mvp4.answer` 之後直接組 `claims_out`（text／title／doc_id／pages／quote／revision_notices），沒有別的關卡。`call_llm`（:318）的 `response_format` 寫死 `mvp4.SCHEMA`——T2 要用 `reason.endpoint_llm(messages, schema, url, model, template)`（`reason.py:835`，`flow.control` 就是這樣呼叫）。
- `reason.reasoning`（`reason.py:561-581`）：`verified_claims` 直接進 `kept`，註解「already passed the quote and evidence checks」；自己生成的事實才走 `entails`（:425，yes 才留）。`reason.ask_live`（:1299）在推理分支**重新**呼叫 `engine._ask_fact`，所以 T2 放在 `_ask_fact` 內就同時涵蓋 finish 與 diagnosis／sizing；`flow.ask` 不必改。
- rd-023（`gpu_job/flow1s2/out/matrix.jsonl`，`step == "flow"`）：fact.claims 兩條；控制器選 `diagnosis`；推理回覆「Manual evidence [1]–[9]」中 [8][9] 就是這兩條重印，建議行被 `unsafe advice wording` 擋掉。評審檔四列（J1／J2、v1／v2）全部 `factual_error: True`、`fe_type: inference_as_fact`，理由一致：02-01 是命令速度上限，手冊沒把它和警報 12 連在一起。
- 開發題查資料回覆 221 則（abstain 31、clarify 27）：claim 數 1 條 135、2 條 64、3 條 15、4 條 7；claim 與引文語言不同的 46 條（中文 claim／英文引文 35、反向 11），佔 336 條的 14 %——T2 的跨語言誤判要分開報。
- 封存（`gpu_job/flow1s3/report/report.md`）：事實題 ABSTAIN 被答 1（q10h16-092，只在採用版；參考版 ABSTAIN 的 48 題 clarify 3／abstain 40／business 5，無 answer），情境 no_data 被答 3（046、048、056，兩版相同）；確認錯誤 3。`docs/sealed-miss-classes-2026-11-23.md`：f1s-b-016 = g2、f1s-b-046 = e、q10h16-092 =「引用了相近但不相干的段落（有引文）」。
- Prod-1 Result 11-11（rag-flow1 MILESTONES:4718）：q6h3-037 `quote_supports_statement_wrong`，同頁同行引文。
- Answer-1 草稿 A5：「不改 `mvp4.check`、`mvp4_prompts/` 或 claim 核對規則，那些是 Truth-1 的範圍」；改檔含 `flow.py`、`demo/server.py`（`_ask_fact` 回傳加 `trace`）、`eval/flow1/matrix.py`。Select-1 草稿：只動 `reason.py` 的 `SELECT_WORD`、`NAMED_VALUE`、`selection_params`、`selection`、`_selection_no_match`、`entails` 的 payload；不改 `flow.py`、`mvp4.py`。

## 四個問題的答案

**(1) 需求能不能消除它要解決的錯誤類別；哪幾條沒有證據**

| 條文 | 針對的錯誤 | 證據 | 判定 |
|---|---|---|---|
| T2 語意核對 | rd-023、q6h3-037（引文對、敘述超出引文） | 兩題都是查資料 claim、都過了字面核對（已查證）；LLM 判官抓不抓得到：**沒有量測**，T7 是第一個證據 | 保留，是整個階段的賭注 |
| T3 接線＋狀態規則 | 同上；「只剩 partial → abstain」另針對手冊沒寫卻回答（046／048／056） | 三題錯句在哪一層 UNKNOWN；135 則單 claim 回覆會被 partial 整題擊落 | 保留接線；狀態規則改成 T7 資料決定（見修改） |
| T4 推理路線不重印 | rd-023 的 [9] | 已查證重印存在；但 v1 純查資料回覆也判錯，T4 單獨修不了任何題 | 保留（5 行，與 T3 一致性） |
| T5 `flow.ask` 新規則 | q10h16-092 | 走了哪一步 UNKNOWN；選型回覆的 claim 是規格表列、不是段落引文，T2 的「≥1 條 yes」套不上 | 刪，改成交辦句 |
| T1 層別追蹤 | 封存 6 題 | 不修任何題；1 小時可得 | 保留，移出關鍵路徑；刪「與 Answer-1 13 題合成」（那份分類 11-23 已做完） |
| 第 4 節「不改提示詞規則 6」 | — | 理由寫錯（Answer-1 不改提示詞）；凍結本身合理：改生成提示詞會讓 221 則回覆全部重判、dev150 的 97 % 失去可比基準 | 保留凍結，改理由；列為 T7 失敗時的備案 |

**(2) 兩天的最小版本**：做 T2、T3、T4、T6（6 案例）、T7、T8、T9；T1 平行；T5 砍成交辦句。砍掉：T5 流程規則、`flow.messages` 標記、T6 案例 8、T8 報告比較選項改 `step2_report.py`（兩列各出一份報告即可，不改程式）。工作量估計（未量，依 Flow-1 步驟 2 的同類工作）：Opus 一天內，haiku-worker 半天，sealed-judge 1 小時，GPU 兩場各加 10 與 30 分鐘。

**(3) 量測能不能分辨「修好」與「只是變成不答」**：T8 的 2、4 兩條（ok ≥ 基準、回答數 ≥ 基準）能擋整體的「用拒答換錯誤」，T7 的「PASS 題變 abstain = 0」能提前擋。漏洞兩個：(a) rd-023 本身變拒答時 ok 不變、錯誤歸零——要加「rd-023 仍是 answer」；(b) 兩條 claim 的回覆被 `no` 砍掉一條正確事實，狀態仍是 answer、評審判 partial 仍算 ok——要加「基準 correct 的回覆在開關開那列不得降級」的退回條件，並把兩位評審對「標明推論」那行怎麼判寫進評審說明（否則同一行可能一位算錯、一位不算）。

**(4) 改的條文**：見下節逐條改後文字。

## 規格修改（Fable 11-23；非門檻；理由附在每條後）

**T1（改）**
> T1 封存題層別追蹤（CPU，11/24，sealed-judge，1 小時，與 T2–T4 平行、不擋開發）。一位 `sealed-judge` 讀 `/data/flow1-sealed/run/out`（採用版）與 `/data/hw1-sealed/prod1/answers.jsonl`，對 f1s-b-016、f1s-b-046、f1s-b-048、f1s-b-056、q10h16-092、q6h3-037 各標：(a) `flow.next`；(b) 錯句位置：查資料 claim／推理路線自己的事實／`verified_claims` 重印／建議行／原理行／計算行／選型行／圖譜鏈；(c) 類別：`quote_supports_statement_wrong`、`link_between_claims`、`number_not_in_quote`、`advice_as_fact`、`answered_no_data`、其他。f1s-a-003 只標 (a)(b)。產出 `/data/flow1-sealed/run/judge/truth1_trace.jsonl`，TASKS 只貼題號與類別。驗收：6 列齊全，摘要無題目或回覆文字。結果只用來填 T5 的交辦表，不產生 Truth-1 的新需求。
理由：Answer-1 的 13 題分類已於 11-23 完成，沒有東西可合併；T1 不在關鍵路徑上。

**T2（改兩處）**
> 呼叫方式：用 `reason.endpoint_llm(messages, schema, engine.llm_url, engine.llm_model, template)`（`flow.control` 的做法；template 取 `llm1_host.MODELS[engine.model_name]["template"]`），temperature 0、seed 0、思考關閉；**不得**用 `DemoEngine.call_llm`（它把 `mvp4.SCHEMA` 寫死）、**不得**改 `reason.entails`（Select-1 要改它的 payload）。提示詞可以從 `entails` 的判準出發，另存 `llm1_prompts/truth/verify.txt`（新），開工前提交、只有一版；T7 後至多修一次並標「tuned on dev」，修改不得引用任何開發題的內容。
> 輸出每條 claim 附語言對（claim 語言／引文語言）以便 T7 分組報告。
理由：API 事實錯誤；跨語言 claim 佔 14 %，誤判要能看出來。

**T3（改狀態規則、開關預設、重播條件）**
> 規則：`yes` 留；`no` 移到 `dropped`（reason `truth: no`）；`partial` 留但標 `inferred: true`，印成獨立一行「推論（手冊未直接寫明）：…（出處）」／「Inference (not stated in the manual): …」，接在事實行之後。
> 狀態規則有兩種，程式都要能跑（常數或環境變數 `DEXRAG_TRUTH1_RULE=strict|lenient`）：strict＝至少一條 `yes` 才是 `answer`，否則 `abstain`（`mvp4.ABSTAIN`）；lenient＝至少一條 `yes` 或 `partial` 就是 `answer`。**T8 用哪一種由 T7 依事先寫定的規則決定**（見 T7），不是現在決定。
> 開關 `DEXRAG_TRUTH1`：開發期間預設關；T8 過關後，合併版預設開（寫進 Result），讓 Gate-2 量到的是含 Truth-1 的系統；操作員的 PASSED 是對 Gate-2 整體。
> `self.replay` 為真時不呼叫 T2（重播引擎沒有模型）；T6 的開關等價測試要用注入的假 LLM，不能靠 replay 跳過。
理由：135／221 則回覆只有一條 claim，strict 的風險全看 T7 的數據；預設關到 PASSED 會讓 Gate-2 量不到這個階段。

**T4（刪一句）**
> 刪「`flow.messages`（控制器看到的 Verified claims）把 `inferred` claim 標 (inference) 或不列」。控制器輸入不變。
理由：v2 控制器是對著 claims 文字調的；改它的輸入是沒有量測的第二個變因，而且對 rd-023 類錯誤沒有作用。

**T5（整條改寫）**
> T5 依 T1 結果交辦：T1 的每一類在 Result 寫明「已由 T2–T4 涵蓋／交 Select-1／交 Answer-1（反問條件）／記錄、下一輪 fable-planner」。Truth-1 本階段不新增任何流程規則；q10h16-092 若是選型步驟作答，交 Select-1；若是推理步驟，記錄。不做單題或單一主題規則（決策 23.6）。
理由：原 T5 的 `flow.ask` 規則建立在「走了哪一步」的推測上，而且套不上選型回覆（claim 是規格表列）；兩天內放不進第二個未量測的機制。

**T6（縮成 6 案例，用假 LLM）**
> 1 全 `yes` → 回覆逐字等於開關關；2 一條 `no` → 進 `dropped`、少一行、citation 少一條；3 一條 `partial`＋一條 `yes` → 推論行獨立、`inferred: true`；4 全 `no` → abstain；只剩 `partial` → strict 為 abstain、lenient 為 answer（兩種都測）；5 LLM 失敗／條數不符 → 原回覆＋`truth.status = failed`；6 `reason.reasoning` 收到 `inferred` claim → 不進「手冊依據」、不當建議行前提；`DEXRAG_TRUTH1=0` 時 `test_reason1.py`、`test_flow.py`、`test_mvp4.py`、`demo/test_demo.py` 全過且不改預期值。固定資料用 rd-023 的真實 claims（`matrix.jsonl`）。
理由：原案例 6 靠 replay 跳過 T2，測不到開關；案例 8 隨 T5 刪。

**T7（改時程、輸入、判定規則）**
> 時程：**11/24 晚的 GPU 場**（路線表第 2 場）先跑，不等 11/25。輸入：Update-1 回歸的 `matrix.jsonl` 若已有就用；否則用 `gpu_job/flow1s2/out/matrix.jsonl` 的 `fact` 欄（舊語料，T2 只看題目／claim／引文）。封存側照原稿（q6h3-037＋T1 六題），結果只回「擋下／標推論／放行」與題號，**不得**用封存結果調提示詞。
> 報告（開發題）：每條 claim 的判決；按語言對分組；「兩位評審都判 correct 的回覆」裡 `no` 的條數與題號、`partial` 的條數；strict 下會變 abstain 的 PASS 題數（PASS-to-abstain）；rd-023 第二條的判決。
> 事先寫定的決定規則（跑之前提交）：(i) rd-023 第二條判 `no` 或 `partial`，否則 T2 無效，提示詞修一次（唯一一次），再不過交 fable-planner 決定備案（確定性名稱核對或生成提示詞）；(ii) correct 回覆裡判 `no` 的 claim ≤ 2 條且每條列出，> 2 走同一次提示詞修訂；(iii) PASS-to-abstain = 0 → T8 用 strict；> 0 → T8 用 lenient（不修提示詞）；(iv) correct 回覆裡 `partial` 超過 claims 的 5 %（約 16 條）→ 記錄為「標籤過嚴」，不擋 T8，但在 Result 寫明。
理由：strict／lenient 的選擇是一個布林，用事先寫的規則從 dev 的不退步證據決定，不是看到數字再挑；提示詞修訂上限一次，避免對著 dev 調。

**T8（加一條過關、兩條退回；改排程與基準）**
> 排程：11/25 晚合併版那場，開關關一列（＝三條線合併後的共同基準）＋開關開一列；用兩次 `matrix.py run --flow`（不同 `--out`、環境變數不同）而不是改 `matrix.py`，`step2_report.py` 各出一份報告，人工對照。
> 過關 3 改為：rd-023 的回覆仍是 `answer`，保留「警報 12＝轉速超過設定上限」那條 claim，不含「02-01 是警報 12 的門檻」這層意思（或已標推論），兩位評審判 correct 或 partial、都不標事實錯誤。**rd-023 變成拒答或反問＝沒修好。**
> 退回條件（不是過關門檻，達到就退回開發、不進 Result）：(a) dev150 中開關關那列 correct、開那列變 partial／wrong／非回答的題 > 0（每題列出）；(b) 情境組 `no_answer_bad` 比開關關那列多；(c) T2 失敗 > 0（列錯誤類別）。
> 評審說明加一條（評分規則，依操作員 11-23 授權由 claude_2 定，見下節）：標明「推論」的行依推論判——與手冊矛盾才算事實錯誤，手冊沒寫但不矛盾不算；未標明的推論寫成事實仍算事實錯誤。
理由：補「用不答換錯誤」的漏洞；兩列同場同 commit，省一次 GPU 與 `matrix.py` 改動（Answer-1 也要改它）。

**第 4 節「不改提示詞」（改理由）**
> 改為：Truth-1 不改 `mvp4_prompts/claims_system.txt`（含規則 6）與 `mvp4.check`，理由是改生成端會讓 221 則查資料回覆全部重判、dev150 與封存基準失去可比性，而核對端的效果可用開關分離；Answer-1 也不改這兩處（其 A5）。規則 6 的用詞對應繼續製造連結，全靠 T2 擋；T7 規則 (i) 不過時，生成提示詞加一句「不得替參數取引文沒有的名稱、不得把兩條事實連成引文沒說的關係」列為備案之一。

**第 6 節撞檔（改）**
> `demo/server.py` `_ask_fact`：Truth-1 與 Answer-1（A4 加 `trace`）改同一個函式。順序：Truth-1 11/24 上午先改先提交（插入約 15 行），Answer-1 的開發者 rebase。`reason.py`：Truth-1 只動 `reasoning()` 的 `verified_claims` 迴圈，不動 `entails`；Select-1 不動 `reasoning()`。`flow.py`、`eval/flow1/matrix.py`、`controller_v2.txt`、`deploy/`：Truth-1 不碰。環境變數名稱交 Cloud-Trial-1 記錄；T8 過後預設開，所以 release 不需另外設定。

**第 5 節時程（改）**
> 11/24：T1（sealed-judge）、T2–T4＋T6（Opus A）、T7 腳本（haiku-worker B）、`reviewer`；晚上 GPU 第 2 場跑 T7（約 10 分鐘）。11/25：依 T7 規則定 strict／lenient、至多一次提示詞修訂、合併；晚上 GPU 第 3 場 T8 兩列（約 +30 分鐘）。11/26：評審、Result、`rag-reviewer`。

## 下一步

- **誰**：Opus 開發 agent A（T2、T3、T4、T6；檔：`truth_check.py`（新）、`llm1_prompts/truth/verify.txt`（新）、`test_truth_check.py`（新）、`demo/server.py` 只動 `_ask_fact`、`reason.py` 只動 `reasoning()` 的 `verified_claims` 迴圈、`test_reason1.py`）；haiku-worker B（`eval/truth1/replay.py`（新）＋打包，沿用 `gpu_flow1.sh`）；sealed-judge（T1、T7 封存側）；兩位 Opus 評審（T8 變動回覆）；`reviewer`、`rag-reviewer`。
- **怎麼量**：T7 四條規則（11/24 晚）；T8 六條過關＋三條退回（11/25 晚）。
- **何時改變方向**：T7 規則 (i) 兩次都不過（同一個 27B 模型判不出自己的推論）→ 停止 LLM 核對路線，交 fable-planner 在「確定性名稱核對（同語言）」與「生成提示詞加規則」之間選，並接受 Gate-2 只靠評審抓這類錯；T7 (ii) > 2 且修訂後仍 > 2 → 開關維持關，Truth-1 以「量測完成、未採用」結案，Gate-2 不帶它。

## 要操作員決定的事（白話）

1. **標明「推論」的句子怎麼算分**（評分規則；11-23 你已把評分規則交給 claude_2 定，這裡只請你知道）：建議「有標明推論的句子，與手冊矛盾才算錯；手冊沒寫但不矛盾，不算錯」。這是把你 11-23 對「推論型號」的規則延伸到「推論內容」。若你不同意延伸，T3 的 partial 就要改成一律砍掉（回答會更少）。
2. **Truth-1 過關後預設開啟**，讓 11/26 Gate-2 量到含它的系統；你的 PASSED 是對 Gate-2 整體。若你要 Gate-2 先量不含 Truth-1 的版本，請說，那就要多一列。
3. 提醒（不是決定）：Truth-1 在開發題上只有 1 題可驗證（rd-023），封存三個確認錯誤裡確定能碰到的 0–2 題；它的價值要到 Gate-2 新題才看得到。這符合你「不講錯」排第一的順序，但不要期待 11/26 的數字因它大幅變動。
