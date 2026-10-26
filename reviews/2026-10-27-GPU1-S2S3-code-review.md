# GPU-1 S2 / S3 code review (2026-10-27)

`reviewer` agent, read-only, verbatim. Scope: uncommitted gpu.py, embed.py, retrieve.py (`--gpu1`), gpu_boot.sh, gpu_s1.sh, gpu_s2.sh, gpu_s3.sh, gpu_pack.sh, test_gpu1.py, docs/GPU-RUNBOOK.md.

## Round 1 (verbatim)

結論：有阻擋問題

我依規定沒有跑 pytest、沒有載入任何模型，也沒有開 holdout_v3、holdout_v4 或 sealed 目錄。以下各項都來自讀程式碼，加上唯讀查看本機 `.venv` 裡 transformers 5.20.2 的原始碼、HF 快取裡的 e5 config 和 scratchpad 的參考原始碼。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 必修 | gpu.py:428 (`dense_model`)、`measure_dense` | 已存的 lane 一律設成 `m.max_seq_length = 2048`。`e5-large-i` 是 XLM-R large，`max_position_embeddings` 為 514（HF 快取 config 已確認），LOCAL 也記 512。 | S2 依 `STORED_DENSE` 順序量到第 7 個 e5-large-i 時，warm-up 是最長的 32 個 chunk（遠超過 512 token；gte-rr 在 512 已有 truncated_pairs），position id 超出範圍。在 CUDA 上這是 device-side assert，而且錯誤會一直留在 process 裡。之後同一個 process 的 qwen3-4b-bf16、qwen3-8b-bf16 量測和 8 個 reranker 的 smoke 與量測全部變成 error。`s2()` 的 try/except 救不回 CUDA context，S2 得付費重跑。就算錯誤沒有留存，e5-large-i 也會沒有 CUDA 量測：`cuda_cost` 回 None，這個 lane 默默被排除在 T48/T24 之外。 | 改成 `min(GPU_MAXLEN, LOCAL[name]["max_seq_length"])`，或依 `max_position_embeddings` 設上限，並把截斷數記下來。spec 差異：item 7 寫「`max_length` 2048 for every model」，這個模型做不到。 |
| 🔴 必修 | gpu.py:990、999（`run_gpu1` 的 `have`／`variants`） | pair list 只涵蓋 `eligible_lanes`。`run_gpu1` 卻對 `lanes_all()` 的全部 lane 做 first stage，並替每個 first stage 接上每個 usable reranker。 | `qwen3-4b`（`NO_TIER`）一定不在 pair list 裡；qwen3-8b-bf16 在 T48 超過 16 GB 時也會被丟掉（test_gpu1.py:92 自己就測了這種丟法）。結果像 `bm25+qwen3-4b+gte-rr:rr-10` 這種設定，只要 fused top N 裡有一個只被 qwen3-4b 撈到的 chunk，就會 `NotScored` 然後 `SystemExit`。`--gpu1` 產不出 GPU1.json，錯誤訊息還寫「the model is marked run」，會引人去 GPU 補打分（付費）。item 12 要的「real-data coverage check refuses a missing pair」測試也不存在，`test_fast_scorer` 只用 toy 資料。 | 只對 lane 全部在 `pairs.json["lanes"]` 裡的 first stage 接 CUDA reranker，其餘標上 reason「outside the pair list」。補一個用真實 lane 的 coverage 測試。 |
| 🟡 應修 | gpu.py:378；`measure_dense` 經由 sentence-transformers | 呼叫 `get_decoder()(...)` 沒有傳 `use_cache=False`。transformers 5.20.2 的 `merge_with_config_defaults` 會從 config 取 `use_cache`（8 個 Qwen/mxbai config 都是 true），`Qwen3Model.forward` 因此會建 `DynamicCache`。ST 的 Qwen3 embedder 也一樣。 | `max_memory_reserved` 會把 KV cache 算進去。粗估：Qwen3-Embedding-4B 在 warm-up 32×2048 時約多 9.7 GB（36 層 × 8 KV heads × 128 × 2 bytes × K/V），qwen3-rr-0.6b 在 16×2048 時約多 3.8 GB。qwen3-4b-bf16 可能因此被算成超過 T48 的 16 GB，qwen3-rr-0.6b 加 granite 可能超過 T24 的 6 GB。這樣 tier pool 會默默錯掉；被丟掉的 lane 也不會進 S3 pair list，之後要付費重跑才補得回來。 | causal 的 decoder 呼叫傳 `use_cache=False`；ST 模型載入後設 `auto_model.config.use_cache = False`。 |
| 🟡 應修 | gpu.py `s3()`，約 579–600 行 | 每個模型的打分迴圈沒有包 try/except（`s2` 有）。 | 4B/8B 在最長的 16×2048 batch（S3 依長度升冪排序，最長的在最後，S2 的 timing 樣本不一定碰得到）發生 OOM，或觸發 non-finite 的 `ValueError`，整個 S3 就會中止。後面的模型全都不跑，主機在背景空轉計費，直到有人看到。 | 每個模型包 try/except，把錯誤記成 `not run: error ...`，再繼續下一個模型。 |
| 🟡 應修 | gpu.py:560（`t0 = time.time()`） | 6 小時預算在每次啟動時都從 0 開始算，runbook 卻寫「中斷後重跑同一行會從斷點接續」。 | 09:00 開始，14:00 中斷後重跑，這次的 end = min(20:00, 21:30)，S3 合計約 11 小時，遠超過 item 10 的 6 小時（約 US$20）。 | 把第一次的開始時間寫進 `out/s3.json`（或 `--start` 參數），續跑時沿用。 |
| 🟡 應修 | gpu.py:1107（`tigpu_pairs`） | 22:00–23:00 只在啟動那一刻檢查一次。 | 21:00 開始，要打幾千個 OpenVINO pair（實測 0.25–0.5 s/pair），一路跑進操作員 22:00 的 GPU 時間，以及 23:00 換 OS 關機。 | 在 `run_rerank` 的批次迴圈裡檢查時間，到點就停（可續跑）。 |
| 🟡 應修 | gpu.py:938、980–982（spec vs code） | 沒有任何程式寫入 `combined_gb`，只補進 `bm25+granite` 一個組合。item 5 寫 TIGPU 這一步要包含「combined-peak measurements for unmeasured TIGPU combinations」。 | 除了 `bm25+granite` 以外，所有 TIGPU 加 gte-rr-ov 的設定都會被排除，理由是「combined peak not measured」。TIGPU 的重排選擇實際上只剩 base 的 first stage。 | spec 與程式不一致，請操作員／claude_2 決定要補量測還是修 spec。 |
| 🟡 應修 | gpu.py:973、`q_metrics`（spec vs code） | C6 guard 只算 answerable 題。item 0 寫「Contamination@6 … as `benchmark.aggregate`」，而 `aggregate` 也把有 forbidden 文件的 unanswerable 題算進去（BM25-1 decision 6）；item 0 印出的 base 0.036 就是用這個定義算的。 | `third_party_contamination` 這類 unanswerable 題上把 reBot chunk 拉進 top 6 的設定，guard 看不到；target label 拿來比的 C6 也和 spec 引用的 base 數字不是同一個定義。spec item 1 又規定 non-answerable 只對 base 打分，兩條 spec 本身互相衝突。 | spec 與程式不一致，請決定。 |
| 🟡 應修 | embed.py:109、gpu_pack.sh 最後的檢查（spec vs code） | holdout_v4 是看 `GPU1_FREEZE.exists()` 才放行，不是看檔案是否已 commit（item 6/8 寫的是「exists and is committed」，`freeze_committed` 也已經有了）。 | 跑了 `gpu.py --freeze`、還沒 commit 時（或凍結檔內容有錯時）跑 `--s2-inputs` 或 `embed.py`，holdout_v4 題目就會進 `queries.json`／打包檔或本機向量檔，pack 的檢查也會被跳過。 | 改用 `gpu.freeze_committed()`。 |
| 🟢 可選 | gpu.py:541 `plan_models`、579（spec vs code） | 不合預算的模型直接跳過，後面的模型照試（符合 item 10：「a model starts only if its estimate fits」）。item 5 則寫「dropped from the end of the item-4 order」。 | 例如 qwen3-rr-4b 不合預算被跳過，排在它後面的 mxbai-rr-large 卻照跑。依 item 5，應該從尾端開始丟。 | spec 兩處寫法不同，請決定。 |
| 🟢 可選 | gpu.py:595、`load_gpu_scores` | 讀檔時會把每一行都拿去 `json.loads`，殘缺的最後一行會讓讀取失敗。 | 寫入途中被 SIGKILL 或主機關機，留下半行；續跑時 `load_gpu_scores` 拋 JSONDecodeError，S3 一啟動就失敗。 | 讀取時略過最後一個解析失敗的行。 |

item 11/12 還沒做到的部分（spec 與程式不一致，只列出）：
- GPU1.json 裡的 truncation counts。
- 依 document、language 分開的 sealing 及其測試。
- 「pair store 與直接用 Cached 算出的同一設定相等」的測試。
- causal 分數「uses the table's tokens」的測試（目前只測了 ids）。
- 「`DEFAULT`／`DEFAULT_RERANK`／`Gate_fit.json` 未改變」的測試（我沒有翻 test_rag.py 去確認）。
- item 7「T48/T24 selections measured as one process」。
- v4 blind check（S4）。

模板已和參考原始碼核對，沒發現問題：mxbai v2 與 `mx_mxbai_rerank_v2.py` 相符（prefix／sep／task_prompt／suffix，"1"/"0"，左側 padding）；bge-gemma 與 FlagEmbedding 相符（bos + "A: q"，"\n" + "B: p"，"\n" + prompt，只取 "Yes"）；Qwen3 的 pair 在同一個 segment 裡，從尾端只會先切到文件。C6、EMRR@6、Hit1 的定義與 benchmark 一致。holdout 只以聚合數值離開 `run_gpu1`。

需上機確認：
- 各模型在 L40S 上實際的 GB 與秒數，以及 S2 的 s/pair 估計在 S3 依長度排序批次下是否準確。
- gte new-impl remote code 和各個 causal 模型實際用的是不是 sdpa。
- transformers 5.20.2 裡 `get_decoder()` 對 Qwen2/Qwen3/Gemma 是否回傳經過 final norm 的 base model（smoke check 會抓到明顯錯誤）。
- gte-rr 在 2048 時重建後的 rotary buffer 是否正確（S1 anchor 只驗了 512）。

未檢查：
- 硬體實跑與模型行為；沒跑 pytest。
- `embed.run_rerank`、`check_code`、`shim_mask` 的內部。
- test_rag.py 裡既有的 anchor 與 DEFAULT 測試。
- S1 部分（anchors／`judge_rerank`）。
- `requirements-gpu.txt`。
- holdout_v3、holdout_v4 與 sealed 目錄的內容（依指示沒有開啟）。

## Round 2 (verbatim)

結論：可以合併

這輪的修正沒有帶進新的 🔴。round 1 的兩個 🔴 和程式面的 🟡 都已修好；TIGPU 22:00 防護是部分修正，最多還會跑進 22:00 約 5–8 分鐘。spec 差異已記在 MILESTONES 的 Result 段落，程式沒改，等操作員決定。審查依規定只讀程式碼：沒跑 pytest、沒載模型、沒開 sealed 檔。

| 原 finding | 狀態 | 依據 |
|---|---|---|
| 🔴 e5-large-i 用 2048 長度會觸發 CUDA device-side assert，害後面的 S2 步驟全掛 | 已修正 | gpu.py:427 的 `dense_maxlen` 取 `min(2048, LOCAL max_seq_length)`，e5-large-i 變成 512；gpu.py:443 用它；GPU1.json 的 `truncation.dense_max_length` 會列出；有 `test_dense_maxlen_respects_a_model_limit` |
| 🔴 `run_gpu1` 把 CUDA reranker 接到 pair list 沒涵蓋的 lane，會缺 pair 而 `SystemExit` | 程式已修正；真實資料的 coverage 測試還沒寫（已記在 MILESTONES Result） | gpu.py:1016–1017 從 `pairs.json["lanes"]` 讀出 lane 清單；`inside = set(ls[1:]) <= paired_lanes`，不在清單內就不接 CUDA reranker，並寫進 `res["outside_pair_list"]`。m3 lane 的名稱和 `eligible_lanes` 寫入的一致。OV 那一條仍由 `local_ok` 決定，和 `tigpu_pairs` 的條件一致 |
| 🟡 KV cache 灌大 item-7 的記憶體量測 | 已修正 | causal decoder 在 gpu.py:388 傳 `use_cache=False`。ST 在 gpu.py:444 設 `auto_model.config.use_cache = False`；transformers 5.20.2 的 `merge_with_config_defaults` 讀的就是同一個 config 物件，所以 Qwen3Model 不會再建 `DynamicCache` |
| 🟡 S3 某個模型出錯會中止整個 S3 | 已修正 | 改成 `s3_model`，每個模型各自 `try/except (Exception, SystemExit)`，出錯記為 `not run: error …` 後換下一個；部分打分的模型由 `usable_models` 整個排除；有 `test_s3_model_error_is_reported_and_next_model_runs` |
| 🟡 S3 續跑時 6 小時預算重新計時 | 已修正 | `start` 存進 `out/s3.json`，續跑時沿用（gpu.py:619）。runbook 的續跑指令只解開 tgz 和清空 log，s3.json 會留著，s3_job.tgz 裡也沒有它；有測試 |
| 🟡 TIGPU 只在啟動時檢查 22:00 | 部分修正 | gpu.py:1152–1156 改成每批 1024 pair 前檢查一次，但一批約 5–8 分鐘（程式註解的估計）。21:5x 開始的那批仍會跑進 22:00 幾分鐘。要完全守住，請在 `embed.run_rerank` 每 256 pair 的迴圈裡檢查 |
| 🟡 TIGPU 的 `combined_gb` 從沒寫入（spec 差異） | 已記錄，程式未改 | MILESTONES GPU-1 Result 的 Spec-vs-code 段落，待操作員決定 |
| 🟡 C6 guard 只算 answerable 題，和 `benchmark.aggregate` 的定義不同（spec 差異） | 已記錄，程式未改 | MILESTONES Result 第 (b) 點 |
| 🟡 holdout_v4 只看凍結檔是否存在，不看是否已 commit | 已修正 | 新增 `benchmark.freeze_committed`，`embed.queries_v4`、embed.py:1204、gpu_pack.sh:30 和 `gpu.load_sealed_scores` 都改用它。主機上沒有 `.git`，git 失敗時回傳 False，會擋住 v4；test_bv5 補了「已存在但未 commit 時仍拒絕」 |
| 🟢 `plan_models` 跳過放不下的模型，和 item 5 寫的「從尾端丟」不同（spec 差異） | 已記錄，程式未改 | MILESTONES Result |
| 🟢 半寫的最後一行讓續跑失敗 | 已修正 | `s3_model` 開頭先跑 `_repair`，把不完整的最後一行截掉；`load_gpu_scores` 只容忍最後一行壞掉，其他行壞掉照樣報錯；有測試 |

需上機確認：
- `use_cache=False` 之後 L40S 上實際的 GB 數。
- 單批 1024 pair 在內顯上的實際耗時，這決定 22:00 會超過多少。

未檢查：
- 這輪以外的改動，例如 `test_gpu1_leaves_the_answer_path_alone` 的內容、runbook 和 MILESTONES 其他文字。
- 硬體行為。
- pytest 實跑結果（沒跑）。

## Fix after round 2 (claude_2)

- TIGPU: 256 pairs per `run_rerank` call (about 1–2 min each), hour checked before each call.
