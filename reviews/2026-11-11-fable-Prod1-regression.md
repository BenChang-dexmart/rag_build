# Prod-1 卡關裁定：9b 的 206 題回歸（Fable planner，2026-11-11）

範圍：Prod-1 item 9b；證據全部來自 `gpu_job/prod1/`、`gpu_job/flow1/`、`/data/Dexmart/rag-post/gpu_job/fact4/dev_fix2/`、`gpu_fact4.sh`、`llm1_host.py`、`gpu_prod1.py`、`deploy/`、MILESTONES（Fact-2／Fact-4／HW-1／DEMO-1／Prod-1）。封存題檔只用 PM 轉述的數量與題號（本機分類器擋掉我對 `/data/hw1-sealed` 的任何讀取，連只印欄位名都擋）。不改過關門檻、通過規則與封存題使用。

## 結論

1. **9b 照條文未達標**：206 題 197／206（95.6 %）、新確認事實錯誤 1 題（q6h3-037，兩位評審一致，`manual_fact`）。Fact-2 回歸規則的「對基準無新確認事實錯誤」不成立；回答數 199→197 在 ±2 內。
2. **原因不在 Prod-1 的程式（服務外殼）**，在「基準的產生方式」與「正式服務的產生方式」不同：
   - 基準（Fact-4 11/8，`hw1_fix2`）：`gpu_fact4.sh` 用 `mvp3_gpu.rerank` 批次檢索、`llm1_host.py requests --batch 8` 用 vLLM 離線 `LLM` 類一次 8 題生成、`fact2_gpu.render` 離線核對，再套 fix 2 的離線 recheck。
   - 正式服務：同一個 `DemoEngine`，逐題檢索、`vllm serve`（`--max-num-seqs 8`、seed 0、temperature 0、同 revision、同 `--max-model-len 24576`）一次一題。
   - 同參數、不同批次組成與不同檢索執行路徑 → 同一題 token 可以不同。這是 dev150 28／150、206 52／206 回覆文字變動的來源（C1 當時 live 對 batch 也是 37／211）。
3. **外殼本身的證據是乾淨的**：(a) 服務回覆與同夜直接呼叫引擎的事實路線在 dev150 逐字相同 0／150 差；(b) 兩場服務（7053d43、d0ef4e9）356 題全部逐字相同；(c) CPU 等價測試 150／150 請求雜湊相同。我在 11-10 挑戰時列的第一懷疑（服務層輸入轉換、vLLM 參數與 release pin 不一致）兩項都已排除。
4. **基準本身不可重現，正式服務反而可重現**：HW-1／DEMO-1 已量到批次路徑跨場次檢索順序不同（54／136 清單、其中 37 同集合不同順序；PH-11 198 對 HW-1 196「同程式」）。今晚 live 對 live 是 0／356。所以「回答不變」若指「逐字等於批次基準」，任何正式服務都做不到；若指「同一正式服務跨場次不變」，Prod-1 已做到。
5. 用操作員 10-26 的兩個數字看正式服務本身：206 題 95.6 % ≥ 95 %、錯誤 0.49 % ≤ 0.5 %，**達標但零餘裕**（再 1 錯就超過）。

## 證據（可查）

- `gpu_job/prod1/regress_sealed/result.json`、`regress_dev/result.json`：206／206、150／150 皆 HTTP 200，狀態計數與基準相同（answer 170／abstain 30／clarify 6；dev 119／17／14）。
- `gpu_job/prod1/dev/answers.jsonl` 對 `rag-post/gpu_job/fact4/dev_fix2/answers.jsonl`：122 同文、28 變動、1 題狀態翻轉（mvp3-031 answer→abstain）；變動題 claims 數差：0 條 24 題、+1 兩題、−1、−2 各一題。
- `gpu_job/prod1/dev/answers.jsonl` 對 `gpu_job/flow1/out/matrix.jsonl`（set dev150、step fact）：0／150 差。Flow-1 評審檔（`gpu_job/flow1/judge/J1_p*.jsonl`）dev150 106 列 `factual_error` 全 False。
- 模型：基準欄位 `qwen3.6-27b-int4`，服務欄位 `Lorbus/Qwen3.6-27B-int4-AutoRound`，`llm1_host.py:68` 同一 repo 同 revision c3aea2d。
- 生成方式差：`llm1_host.py:149-161`（離線 `LLM(..., max_num_seqs=batch)`，`SamplingParams(temperature=0, seed=0)`，`gpu_fact4.sh:284` `--batch 8`）對 `demo/server.py:318-337`（HTTP、一次一題）＋`gpu_prod1.py:465-466`（serve 參數）。
- **缺的證據**：(i) 服務的回覆檔沒有 `chunk_ids`／`topk_ids`（`gpu_prod1.py:536-539` 只寫 id／status／reply／claims／route／model），而基準檔有；worker 其實有回傳（`deploy/worker.py:176`）、請求紀錄也有（`app.py:478`）。因此 Fact-2 規則要求的「每題翻轉附層別標籤、top-10 是否相同」這一輪寫不出來。(ii) 沒有「同程式、同場次、批次對 live」的對照；也沒有同程式批次對批次在 206 上經評審的錯誤數對照。

## 下一步

**第 1 步（今天，CPU，不開 GPU）— 封存可讀的 agent 分類 52 題變動，只回報類別與題號。**
- 誰：一位 `sealed-judge`（Opus high）或同權限的唯讀 agent；PM 與我不讀題。
- 做什麼：對 52 題變動，每題標：引用的（doc, page）集合與基準相同／不同；claims 數增減；q6h3-037 的錯誤句屬於「引文支持但敘述錯（生成）」還是「數字或關鍵詞不在引文（核對漏擋）」；q3h2-012、q6h3-009 的類別；q6h3-037 是否帶 `risk:` 註記。
- 怎麼量：類別計數＋題號。
- 何時改變方向：引用頁集合不同的題占 52 題多數 → 差異主要在檢索排序（fp16 ColBERT／重排批次效應），Fact-2 item 3 保留的「精度／批次實驗」才值得開；引用頁多數相同 → 是生成批次非確定性，檢索層沒有東西可修，只剩重定基準。q6h3-037 若是「核對漏擋」→ 列為 Fact-5 的通用規則候選、只在新盲測量；若是「生成敘述錯」→ 單一案例，記錄不修（決策 23.6）。

**第 2 步（小修，Claude 開發 agent，不碰引擎檔）**
- `gpu_prod1.py regress()` 每題多寫 `chunk_ids`（只有 id，不含文字；來源 worker 結果或請求紀錄），讓下一次回歸能寫層別標籤。
- 答案檔綁 commit（TASKS 已記的缺陷）。
- 量法：CPU 測試；不需要 GPU 驗。

**第 3 步（操作員決定，見下節）— 重定基準。** 我的建議：從 Prod-1 起，事實路線的回歸基準改為「同一 release 經 `/api/ask` 跑出的 live 回覆檔」（本場 `gpu_job/prod1/dev/answers.jsonl`、`/data/hw1-sealed/prod1/answers.jsonl`），批次程式（`mvp3_gpu.py`＋`llm1_host.py`）不再用來出驗收分數；q6h3-037 列為已知錯誤，開 Fact-5 修、在新盲測（F4）量。理由：產品就是 live；live 可重現、batch 不可；每次 GPU 回歸省掉一條平行管線。

**第 4 步（有條件，≈1 h GPU、≈US$4）— 只在操作員要保留條文原意時才做。** 同一次開機：批次 206（`gpu_fact4.sh` hw1 段）＋live 206。預期批次今天≠批次 11/8（基準不可重現），結論仍回到第 3 步；若批次今天逐字＝11/8（出乎預期），差異就純粹是 batch 對 live，也還是要重新為 live 定基準。這一步買到的只是操作員的信心，不是新方向，所以不列為預設。

**不建議**：為了讓 live 逐字等於批次而改引擎或服務架構（例如服務改走離線 `LLM` 類）——這會改回答路徑、違反 Prod-1「不改回答」的規則，而且追的是一個自己也不可重現的基準。

## 規格修改（Fable 11-11，非門檻）

1. Prod-1 item 9b 補一句：「回歸工作的每題回覆檔附 `chunk_ids`（只有 id）；沒有它，Fact-2 規則的每題層別標籤寫不出來，這一場就是如此。」理由：本場無法套用規則的每題條款。
2. Prod-1 item 9b「What this cannot separate」補一句：「也分不開批次管線基準與 live 管線的差異——基準用 `llm1_host.py` 離線批次 8 題生成，服務一次一題；逐字『回答不變』只在 live 對 live 可比（本場兩場 356／356 相同）。」理由：記錄量到的事實，供後續階段引用。
3. Prod-1 Result 的歸因句維持（「不是外殼、不是場次雜訊、是 batch 對 live」），加註本檔路徑。
4. 不改：Fact-2 回歸規則、Prod-1 pass 條文、基準檔的指定（指定哪個檔當基準＝通過規則的一部分，屬操作員）。

## 要操作員決定的事（白話）

1. **哪個數字才算「正式數字」。** 核准過的 199／206、0 錯，是用一支批次程式跑出來的，不是客人會用到的服務；正式服務跑出來是 197／206、1 題答錯（0.49 %）。兩者都達到你定的 ≥95 %／≤0.5 %，但「對舊數字不能有新錯」這條沒過。請選：(A) 以後都以正式服務的結果當基準（今晚兩場完全相同，可重現），這 1 題錯另開小項修、用新盲測驗；或 (B) 要先讓服務對上批次數字才算過——那 Prod-1 自己關不了，要先花約 1 小時 GPU 做對照（第 4 步），且結論大概率仍回到 (A)。
2. **Prod-1 能不能先結案。** 外殼的 10 個項目都過了，9b 記「未達標，原因在外殼之外」。使用者是內部客服／業務且回覆前會檢查（Prod-1 Basis）。要不要讓 Prod-1 以此狀態交 `rag-reviewer`、由你決定 PASSED，而 1 題錯進 Fact-5？
3. **封存題使用。** 206 題今晚在服務上已跑兩次（結果相同）；若開 Fact-5 修 q6h3-037，修正效果只在新盲測 F4 量、不再拿 206 當分數。請確認。
4. **餘裕提醒。** 206 題上 1 錯＝0.49 %，是這個題數能量到的最小刻度；要有餘裕得靠更大的新盲測，或接受「0 錯」作為內部目標（這是門檻，由你定）。
