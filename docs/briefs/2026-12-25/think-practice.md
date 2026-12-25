# 別人怎麼解同樣的問題，哪些合我們的限制（practice，2026-12-25）

只讀程式與紀錄、查公開文件；沒有改 repo、沒有開主機、沒有載入模型或索引。腳本與中間檔都在 `C:/data/tmp/dx/sys1/think/practice/`。
標示：**事實**＝我自己從檔案或紀錄數出來的；**推論**＝從事實推的；**猜測**＝沒有量過。外部文件的句子：Anthropic 的防幻覺、Citations、提示指南三頁和微軟那一頁，是我直接讀到的頁面原文；其餘（arXiv 各篇、Contextual Retrieval、Cohere、vLLM、LlamaIndex、模型卡、兩篇統計文章）是抓取工具從該頁摘出的句子，我沒有再對 PDF。

## 一、結論（最重要的先講）

1. **「手冊有卻沒答」主要不是搜尋的問題，是寫答案那一步和核對那一步丟掉的。**（事實）第 8 場短對話、長對話、條件題共 53 則「沒答」：34 則是模型自己寫「不夠」（`insufficient`），19 則是模型答了、程式核對把每一句都刪掉。53 則裡 36 則（68 %）答案就在交給模型的段落裡：20 則確定（答案鍵引的那一行在裡面），16 則近似（答案鍵的代碼與數字全部出現）；再加 5 則是「300h＋站號」這種算出來的值，共 41 則（77 %）。看起來真的沒搜到的約 9 則，其中 5 則是改寫句把題目弄丟造成的。（`miss2.py`、`present.py`）
2. 所以公開做法裡「加強搜尋」那一整類（改索引、每段加說明、切小塊、假想答案搜尋）現在救不到多數；而且都要重建索引，現在不能做。**該先動的是寫答案那一步怎麼讀、怎麼引用。**
3. 我們的寫法有三處和有文件的做法相反，三處都不用多一次模型呼叫（細節在第四節）：
   - 模型第一個字就要決定「有答案／不夠」，之後才寫引文（事實：1,207 次輸出的欄位順序全部是 `status` → `claims`，每條先 `text` 後 `quote`；`noise.py`）。公開做法是先抄出相關原文、再作答。
   - 問題放在段落**前面**（事實：`mvp4_prompts/claims_user.txt`；甲的對話也放在同一位置）。公開做法是長文件放前面、問題放最後。
   - 一句話只能引**一列**，數字要全部在那一列裡（事實：`mvp4.py` `SCHEMA`、提示詞規則 1、2）。被刪的 140 條裡 115 條是「數字不在引文裡」（`dropped.py`）。公開做法是一句話可以有多個引用。
4. 接著問這一類：公開做法是「改寫句只拿去搜尋，作答讀整段對話」。第 8 場的設計只給作答一句改寫，偏離了；已寫好的甲（`DEXRAG_CHATWRITE`）正是標準做法，方向對。
5. **量法本身拖住進度。**（事實＋推論）每次改動都用一批新題開 2.5 到 4 小時主機，場與場之間不能比（審查報告自己寫了）。幾條過關線就算真的達標也常常不過：「387 題危險最多 3 則」，真實比例 1 % 時過關機率只有 46 %；要十次過九次，真實比例要到 0.45 %。「227 句弄丟最多 11 句」要十次過九次，真實比例要 3.5 % 以下（`grader.py`）。線只有操作員能改，我不動；但每條線旁邊應該寫上這個機率。

## 二、我們現在怎麼做（事實，讀 `sys-cand8` `610b2ec`）

| 步驟 | 做法 | 出處 |
|---|---|---|
| 模型 | 三個步驟共用一個：`RedHatAI/Qwen3.8-27B-INT4`（4 位元），vLLM；`--max-model-len 24576`、`--max-num-seqs 8`、`--seed 0`；每次呼叫 `temperature 0`、`seed 0`、不開思考、輸出受 JSON 格式限制 | `deploy/config.py:37,45,52`、`llm1_host.py:78`、`demo/server.py:701` |
| 理解（`TURN`） | 讀整段對話（最多 16,000 字），寫出一句完整問題；程式檢查型號、數字、語言；不過就再問一次，最多 2 次 | `turn.py` |
| 搜尋 | 用**那一句**搜：BM25＋bge-m3 向量＋bge-m3 逐字比對，三路用名次合併（k＝60、各取 50），`mxbai-rr-large` 重排前 50，留型號範圍內前 10；太短的段落帶下一段；題目裡的代碼另找最多 3 列表格列 | `mvp3_gpu.py:32,223`、`retrieve.py:948`、`demo/server.py:534`、`mvp4.py:178,216` |
| 作答 | 問題在前、約 10 段在後；輸出 `status`、最多 8 條（一句話＋第幾段＋照抄的一列）；上限 3,500 token | `mvp4.py:39-47`、`mvp4_prompts/` |
| 核對 | 規則式：引文要在段落裡、句子裡的數字要在引文裡，另有算式、鄰列、單位等例外；不過的句子刪掉，全刪就回「查無、轉真人」 | `mvp4.py:1124-1228`（全檔 3,004 行） |
| 控制器 | 每題再呼叫一次模型選下一步；正式版只查資料，實際只會結束、反問型號、轉真人、轉業務 | `flow.py` |
| 索引 | 1,842 段、166 萬字、28 份手冊；最小的規格書 4,275 字，最大 28 萬字 | `docs.py` |

第 8 場實際數字（事實，1,261 則，4 人同時）：整題一半 22.4 秒、95 % 在 46.8 秒內；作答的模型時間一半 13.4 秒、搜尋 3.7 秒、控制器 1.3 秒、理解 6.4 秒（`cost.py`）。小試驗 200 次作答：輸入一半 7,299 token（95 % 15,688、最大 18,296），輸出一半 135 token；迴歸：每千個輸入 token 0.38 秒、每個輸出 token 59 毫秒、固定 1.75 秒（`w9.py`；那場同時幾題＝UNKNOWN）。**所以多寫 100 個字的代價遠大於多讀 1,000 個字。** 輸出的字有 29 % 是照抄的引文（`w9.py`）。
模型卡建議不思考時用 `temperature 0.7、top_p 0.8、presence_penalty 1.5`（https://huggingface.co/Qwen/Qwen3.8-27B ），我們用 0。影響＝UNKNOWN；為了能重放，我不建議改。

## 三、我量到的其他事實（都是第 8 場紀錄）

- 沒答 140 則：模型說不夠 99、整則被核對刪光 25、附表規則轉真人 16。模型寫了 2,080 句，被刪 140 句（6.7 %）：數字不在引文 115、引文不在段落 16、引到標題 7、其他 2。照抄引文本身很少出錯（16／2,080）。（`dropped.py`）
- **答案所在段落排得越後面，模型越容易說沒有。** 答案那一列確定在段落裡的 194 則：排第 1 到 3 段時沒答 5.9 %（6／102），第 4 到 6 段 8.7 %（4／46），第 7 段以後 21.7 %（10／46）。可能是位置造成，也可能是那些題本來就難，兩者分不開（推論）。（`rank.py`）
- 模型說不夠而答案就在段落裡的例子，是同一種：要讀表頭或代號（生效欄的 C、02-03＝7 那一列的組合）、要拿客人講的值去對範圍（填 50，手冊印只能 0 或大於 100）、要拿一個印出的事實回答是非題（輸出是 5 V 單端，問能不能接 24 V）。這不是推論題，手冊印了；模型在不許思考、第一個字就要下結論的格式下選了「不夠」（後半句是推論）。
- 危險回答（電氣 448 則，兩位評分都判危險的 18 則）：10 則是「對自己引的那一列說少了或說多了」，4 則條件在別頁，2 則少了版本或模式，2 則型號或接頭拿錯。
- 評分工具可靠：兩位評分者 698 則有 683 則同分（97.9 %）。危險的判定較不穩：一位 22、另一位 23、兩位都判的 18。
- 系統本身重複性高：同一版裡同一題（對話第一句）重問 13 次，回覆 13 次逐字相同（`noise2.py`；樣本小）。所以場與場之間的起伏主要來自換題目，不是模型在擲骰子（推論）。
- 接著問的句子在同一段對話裡互相牽連（35 句弄丟落在 60 段裡的 24 段）。照對話分組算，15.4 % 的 95 % 範圍是 9.6 % 到 21.3 %，比當成 227 句各自獨立寬 1.24 倍（`rank.py`）。

## 四、公開做法逐項（來源、原句、合不合我們）

秒數用第二節的數字估，沒在主機量過的都標「估」。「一次開機」指第六節那一場。

### (1) 接著問的訊息

| 做法 | 來源與原句 | 犯不犯操作員的決定 | 取代什麼 | 代價 | 一次開機怎麼試 |
|---|---|---|---|---|---|
| A 改寫成一句只給**搜尋**；作答拿原話整段＋段落 | MTRAG（IBM，2025）https://arxiv.org/html/2501.03468 ：搜尋「the query rewriting strategy consistently outperforms using only the last turn」「Using the full conversation… consistently under-performed」；作答「we send to the model the following information: the question, preceding turns, N passages, and instructions」 | 不犯；正是「讀整段、不壓縮」 | 第 8 場「作答只看改寫句」 | 輸入 +約 400 token、+0.8 秒（事實：小試驗 12.3→13.2 秒） | 已有甲，照原訂新對話量 |
| B 保留原話，多個查詢一起搜 | 微軟 RAG 指南 https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/rag/rag-information-retrieval ：「When you augment a query, you maintain the original query but add more context. Don't remove or alter the original query」；Cohere https://docs.cohere.com/docs/retrieval-augmented-generation-rag ：「The tool can generate zero, one or multiple search queries」；LLM4CS https://arxiv.org/abs/2303.06573 ：「generate multiple query rewrites and hypothetical responses」再合併 | 不犯（查詢是當下從對話產生，不是預先寫的問題） | 「只用一句改寫搜」。改寫錯時搜尋跟著錯，53 則沒答裡約 5 則是這樣 | 多搜一次＋多重排 50 對：估 +1.5 到 3.7 秒；段落總數維持 10，作答不變慢 | 重放弄丟的句子：改寫句、客人最後兩句各搜一次，名次合併，數答案那一列有沒有進前 10 |
| C 讓模型自己多次呼叫搜尋 | 微軟同頁：「an AI agent decides which searches to run, evaluates intermediate results, and iterates until it gathers sufficient context」；Anthropic https://www.anthropic.com/engineering/building-effective-agents ：「Agentic systems often trade latency and cost for better task performance」「finding the simplest solution possible」 | 不犯規則，但程式守的型號範圍要重做 | 理解＋搜尋整段 | 每多一輪估 +10 秒（理解 6.4＋搜尋 3.7），每題都付 | **不試**（第五節） |

背景數字：同一篇的公開系統，第一句答案段落進前 5 的比例 0.89，後面的句子 0.47。接著問在別人那裡也是最難的一段。

### (2) 確保答案有依據

| 做法 | 來源與原句 | 犯不犯 | 取代什麼 | 代價 | 怎麼試 |
|---|---|---|---|---|---|
| D 先抄出相關原文，再作答；問題放最後 | Anthropic https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations ：「ask Claude to extract word-for-word quotes first before performing its task」；提示指南 https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices ：「Queries at the end can improve response quality by up to 30 percent in tests」；Liu 等 2023 https://arxiv.org/abs/2307.03172 ：「significantly degrades when models must access relevant information in the middle of long contexts」；Tam 等 2024 https://arxiv.org/abs/2408.02442 ：「stricter format constraints generally lead to greater performance degradation in reasoning tasks」。前兩句是對 Claude 量的，對 Qwen 有沒有效＝UNKNOWN | 不犯 | 提示詞裡的順序與輸出欄位順序；不加呼叫 | 「先列有講到的段號」約 +10 到 20 個輸出 token，估 +0.6 到 1.2 秒；問題移到最後 0 秒 | 重放第 8 場 99 則「不夠」＋對照，見第六節 |
| E 引用用**指標**（第幾段第幾列），原文由程式取；一句話可有多個引用 | Anthropic Citations https://platform.claude.com/docs/en/build-with-claude/citations ：「citations are guaranteed to contain valid pointers to the provided documents」「`cited_text` does not count toward your output tokens」；vLLM https://docs.vllm.ai/en/latest/features/structured_outputs.html ：`choice`「the output will be exactly one of the choices」（可用來保證列號一定存在） | 不犯 | 照抄一列的 `quote`；「數字只對一列」的核對（乙已在做「合在一起看」那一半） | 輸出少約 29 %（估：一半的題省 2 到 3 秒）；段落每行加編號，輸入估 +500 到 800 token（+0.3 秒） | 乙照已寫定的線離線重放；指標版是之後的另一件 |
| F 第二次呼叫當檢查者，**只能刪、不能寫** | Anthropic 同頁：「verify each claim by finding a supporting quote… If it can't find a quote, it must retract the claim」；CoVe https://arxiv.org/abs/2309.11495 ：「answers those questions independently so the answers are not biased by other responses」；MiniCheck https://arxiv.org/abs/2404.10774 | 接近「不為追 0 加新機制」；也不是我們試過的那種（那次會寫新句子，新句危險 5） | 可併進控制器那次呼叫，不加次數 | 估 +0.5 到 1 秒 | 現在不排；要試就拿第 8 場已評分的錯句與對句，數抓到幾句、誤刪幾句 |
| G 規則式核對數字 | 沒有找到哪份主要文件把它當主要手段；公開做法分三層：指標保證引文存在、模型判斷句子與引文相不相符、程式只管算術 | — | — | — | 我們把三層都壓在規則上，這是刪掉對的句子（115 句）的來源（推論） |

### (3) 手冊有卻沒答

| 做法 | 來源與原句 | 犯不犯 | 合不合 |
|---|---|---|---|
| H 關鍵字＋向量＋重排 | Anthropic https://www.anthropic.com/news/contextual-retrieval ：向量加關鍵字（兩邊都含「每段加說明」）失敗率 −49 %，再重排 −67 %；微軟同頁的四步（廣取、名次合併、模型重排、截斷） | 不犯 | **已經有**，而且多一路逐字比對。不是缺口 |
| I 寫的人說不夠時，換手冊的說法再搜一次 | CRAG https://arxiv.org/abs/2401.15884 ：「a lightweight retrieval evaluator… returning a confidence degree based on which different knowledge retrieval actions can be triggered」；HyDE https://arxiv.org/abs/2212.10496 ；Ma 等 2023 https://arxiv.org/abs/2305.14283 ：「there is inevitably a gap between the input text and the needed knowledge in retrieval」 | 不犯（當下產生，不進索引）。假想答案裡的數字只能拿去搜，不能進答案 | 合。只有約 8 % 的題會走（99／1,207），那些題估 +16 到 22 秒，平均每題 +1.5 秒。我們自己第 5 場量過：救回 9、部分 1、答錯 1（`TASKS.md` 12-24 20:23），當時擱下 |
| J 命中後讀前後段（小塊搜、大塊讀） | LlamaIndex https://developers.llamaindex.ai/python/framework/optimizing/production_rag/ ：「decouple chunks used for retrieval with those that are used for synthesis」 | 讀鄰段不用重建索引；切小塊要重建，現在不行 | 部分已有（短段帶下一段）。53 則裡我沒找到「答案在鄰段」的例子，不排 |
| K 多給段落（前 20） | Anthropic 同頁：「Passing the top-20 chunks to the model is more effective than just the top-10 or top-5」 | 不犯 | **不合**：10 段時輸入已到 18,296 token（上限 24,576 扣 3,500）；而且我們量到排後面的段落更常被漏看 |
| L 每段加一句來源說明再算向量；表格逐列建索引；每段預先產生問題 | Anthropic 同頁（Contextual Retrieval） | 前兩項要重建索引；「預先產生問題」違反「不放預先寫的問題」 | 現在不做 |
| M 小手冊整本給 | Anthropic 同頁：「If your knowledge base is smaller than 200,000 tokens…」可整份放進提示 | 不犯 | 6 份小手冊只有 4 到 7 千字，本來就幾乎整本給了：c8-01 那題 OMS1 規格書 13 段給了 10 段，模型還是說不夠。問題在讀，不在搜 |

### (4) 少了條件的錯值（危險回答）

操作員已定：不用追 0、不為它加新機制。公開文件裡沒有「一招解決」的做法，只有三種一般手段，我們各自的狀況：
- 作答看得到客人講過的條件（＝做法 A）：小試驗 100 句危險 1→0，樣本太小，只能當方向。
- 把引的那一列原樣附上，讓人自己看到條件：已離線量過，25 則只擋得住 8 則（`TASKS.md` 12-25 08:55），當時決定不做。
- 模型不確定就不答：Google 2024 https://arxiv.org/html/2411.06037 ：「when given instances without sufficient context, models tend to hallucinate more than they abstain」，用「段落夠不夠」加上自評信心來決定不答，答的部分正確率 +2 到 10 %。這是多一次判斷的新機制，而且我們現在的毛病相反（該答的沒答），不排。
建議只做一件：危險比例固定用「兩位評分都判」的算法報，並在線旁邊寫過關機率（第一節第 5 點）。

### (5) 怎麼量，才不會一改就燒一天

| 做法 | 來源與原句 | 我們現在 | 改成 |
|---|---|---|---|
| 同一批題成對比較 | Miller 2024 https://arxiv.org/abs/2411.00640 ／ https://www.anthropic.com/research/statistical-approach-to-model-evals ：「Paired-difference analysis thus represents a "free" variance reduction technique」 | 每場換新題，場與場不能比 | 固定一份重放集（存下來的請求，段落不變），每個改動和原樣比同一批；只有變了的回覆送評分（第 8 場對 557 題已這樣做過一次） |
| 先量雜訊 | 同上：報標準誤；「clustered standard errors… can be over three times as large as naive standard errors」 | 沒有同版跑兩次的數字；我只找到 13 次重問 | 每次開機先把重放集原樣跑兩遍，數不同的則數；對話題照對話分組算範圍 |
| 先算這個題數分不分得出來 | 同上：「calculate the number of questions that an eval should have in order to test this hypothesis」 | 小試驗的線訂了才發現對照沒量；「16 句要 10 句」這種線，9 句的 95 % 範圍是 33 % 到 77 % | 訂線前先算；每條線附「真的達標時過關的機率」 |
| 搜尋和作答分開量 | 微軟同頁：Recall at K；Anthropic 用「1 minus recall@20」 | 只有整題對錯 | 每場跑完在筆電算三個不用評分的數：模型說不夠的比例、被刪句子的原因、答案列排第幾段（我的腳本幾分鐘算完） |
| 題數多、自動評 | Anthropic https://platform.claude.com/docs/en/test-and-evaluate/develop-tests ：「Prioritize volume over quality」；ARES https://arxiv.org/abs/2311.09476 ：用「a few hundred human annotations」校正自動評分 | 兩人評＋裁決（同分 97.9 %，可靠但慢） | 維持；重放集的答案鍵已經有，變了的回覆才送人 |

## 五、我會試的五件（照順序，一次只開一件的產品程式）

1. **作答讀整段對話（甲），搜尋多帶客人原話一起搜（B）。** 甲已審過；B 是搜尋那邊的小改，蓋住「改寫錯、搜尋跟著錯」。這是眼前這一件的收尾，不是新路線。
2. **固定重放集，開機先原樣跑兩遍量雜訊。** 不動產品。它讓第 3、4、5 件在同一次開機各試一輪，不必各燒一場。
3. **先找再下結論**（D）：問題移到段落後面；輸出先寫「哪幾段有講到」（只寫段號），再寫句子與引文，最後才寫有沒有答案。對的是最大的一類（99 則不夠；已評分的 34 則「不夠」裡約 24 則答案就在段落裡，14 則確定、10 則近似）。不加呼叫，估 +1 秒以內。有沒有效＝猜測，所以先重放、線先寫。
4. **一句話可以引好幾列，數字對全部引的列一起核對，算術由程式算**（乙，進行中）。這是 115 句被刪的那一類。乙沒過的話，下一步不是第三版規則，而是引用改成列號（E）：引文一定存在、輸出少三成。
5. **模型說不夠時才再搜一次**（I）：讓模型寫出「手冊大概怎麼稱呼這件事」，用它再搜、再寫一次，核對不變。只碰約 8 % 的題。對的是真的沒搜到的那幾則（53 則裡約 9 則）和詞彙對不上的題（「正反轉定義反了」對「CW 定義」）。

**不採用的：**
- 模型自由多次呼叫搜尋（C）：每題多 10 到 20 秒，程式守的型號範圍要重做，這個 4 位元模型用工具的表現沒量過。第 5 件是它有上限的版本。
- 整段對話直接當搜尋句：MTRAG 量到比只用最後一句還差。
- 改索引的各種做法（L、切小塊）：現在不能重建；而且資料說缺口不在搜尋。「每段預先產生問題」另外違反操作員的決定。
- 多給段落（K）：放不下，而且我們量到越後面的段落越容易被漏看。
- 開思考模式：11-23 量過 95 % 70 秒（`TASKS.md`，我沒重算）；模型卡還要求思考時不能用固定輸出，會讓重放失效。第 3 件是便宜的替代。
- 同一題跑多次取多數（Anthropic 同頁的 Best-of-N）：秒數乘幾倍，而且溫度 0 時每次一樣。
- 讓模型重寫被刪的句子、答完再讀一次補句子：我們自己試過兩次都沒過（`AGAIN`；新句子危險 5）。只剩「只能刪」的檢查者（F）沒試，但它屬於為危險回答加機制，現在不排。
- 另外放一個小的查核模型（MiniCheck 這類）：同一張卡要多放一個模型，訓練資料是英文文章，不是中文表格。
- 用「段落夠不夠」的判斷來多拒答：我們的問題是該答沒答，方向相反。

## 六、一次開機怎麼排（原本就要為甲、乙開的那一場，前面加約 50 分鐘，估多 US$3）

都用試驗腳本（比照 `write9/replay9.py`），不改產品；過了線才寫產品程式。
- 重放集（亂數種子先寫定）：第 8 場模型說不夠的 99 則＋整則被刪光的 25 則＋答對的 100 則當對照，共 224 則存下來的作答請求，段落不變。一輪估 11 分鐘（224 × 12 秒 ÷ 4）。
- 第 0 輪：原樣跑兩遍，數不同的則數（雜訊）。和第 8 場紀錄不同的超過 2 % 的話，後面的線要放寬，先寫明。
- 第 1 輪：只把問題移到段落後面。第 2 輪：再加「先寫段號、結論最後」。
- 第 3 輪：99 則不夠的，照第 5 件再搜一次、再寫（要搜尋引擎，放最後；時間不夠就不跑）。
- 看結果前要寫定的線（數字由 PM 定）：99 則裡多答出幾則、其中對照答案鍵對幾則；對照 100 則裡變了的回覆送盲評，變差不超過幾則、新的危險 0。
- 之後照原訂跑甲、乙的新對話。不用開機就能先做的：把重放集挑好、把三個不用評分的數（第四節 (5) 第 4 列）跑在乙的離線重放上。

## 七、我沒有查的

- 口語 387 題裡「沒答」的 21 則沒有逐則分類（評分檔只有變動的 63 題）；第一節的 53 則是短對話、長對話、條件題。
- 「答案在不在段落裡」是兩種比對：答案鍵引的那一行在不在（可靠），以及答案鍵裡的代碼和數字是不是都出現（只是近似）。同一個事實常印在好幾本手冊，所以「不在」的那一邊不可靠，我只用「在」的那一邊當下限。
- 「排後面更容易漏看」沒有分開位置和題目難度；第 3 件的第 1 輪就是為了分開它。
- 三個提示詞順序的做法，在 12 月的 `TASKS.md`、PLAN、12-2x 的 briefs 與 reviews 裡沒找到試過的紀錄；更早的沒有搜。
- `DEXRAG_ROWPRINT`（程式印手冊原列）第 8 場是關的（事實：1,933 條引用裡 0 條帶原列）；為什麼關、之前量到什麼，沒有查。
- 外部文件：arXiv 等頁面的引句是抓取工具摘的，沒有逐句對原文 PDF；MTRAG 的 0.89／0.47 與各表數字同樣來自摘出的內容。Anthropic 的數字是對 Claude 量的；MTRAG 是英文、較大的模型；沒有一篇用 4 位元 27B 模型或中文表格。搬到我們這裡都只是有依據的假設，要靠第六節的重放確認。
- 小試驗那場同時跑幾題、迴歸的三個係數在別的負載下準不準，沒有驗。第 8 場那一版 worker 同時幾題，我只看到 `speed-brief.md` 寫展示主機裝成 4，沒有看發行檔。
- `C:/data/tmp/dx/sys1/chatwrite` 未提交的乙沒有讀；`bank/`、封存題、憑證都沒有開。帳單沒有查。
