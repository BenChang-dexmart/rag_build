# GPU-1 S4 code — code review (reviewer agent, verbatim)

## Round 1

結論：有阻擋問題

我審了 `/data/Dexmart/rag` 這次未 commit 的改動：`gpu.py`、`gpu_pack.sh`、`gpu_s4.sh`、`test_gpu1.py`、`docs/GPU-RUNBOOK.md`。`test_gpu1.py` 跑過，29 passed，全是離線測試。有一個 🔴 要先修，其餘是 🟢。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 必修 | gpu.py:1075（`run_gpu1`），觸發點在 gpu.py:1380（`s4_local`） | `truncation.rerank_pairs` 把整個 store 的 truncated 旗標加總，OV store（`index/rerank/gte-rr`）也算在內。`--s4-local` 會把 v4 的 OpenVINO pairs 寫進同一個 store。 | 實測 store 有 30103 pairs，其中 10452 被截斷；`GPU1.json` 現在記的 `gte-rr-ov` 也是 10452。`--s4-local` 會加進約 204×(20+10) 個 v4 pair（top 20 與 top 10 重疊，實際數量較少），被截斷的比例大約也是三成多。之後任何一次 `retrieve.py --gpu1`（item 11 本來就預期凍結後還會再跑一次）：(1) 輸出不再 byte-identical，違反 item 11 與 GPU-1 Result 的承諾；(2) 無法用重跑重現凍結檔的 `results_sha256` 6527061f…；(3) 一個由 v4 算出的總數會寫進不是 v4 的結果檔。 | 截斷數只算選擇集會查的 key，例如排除 v4 題的 query key，讓數字維持 10452。或者讓 v4 OV pairs 寫進別的 store。修好後，在 `--s4-local` 前後各跑一次 `--gpu1`，確認 `gpu._hash` 都還是 6527061f…。 |
| 🟢 可選 | test_gpu1.py:384 | `frozen` 被 patch 成 `{}`，`frozen_names` 是空的，檢索迴圈根本不會跑，所以 `lane_obj` 這個哨兵永遠碰不到。另外 `run_v4` 的彙總（n<8、文件與語言分組、finding 正負號、fresh-only 重標）和 `s4_need` 都沒有測試。 | 如果有人把 `V4_EXPECT` 檢查搬到迴圈後面，這個測試照樣通過。v4 只打一次分，彙總的 bug 要等看到 v4 數字後才會發現，那時只能重打第二次。 | 測試改用一個非空的 tiers，例如一個 config。再補一個玩具資料的 `run_v4`／`s4_need` 測試，檢查 seal、finding、fresh。 |
| 🟢 可選 | gpu.py:1402、1451（`secs_of`，gpu.py:1388） | `item3_share.holdout_v2_v3` 和 `selection_set` 把非 answerable 題的 `relevant` 也算進去；item 1 的選擇集只含 answerable 題。v2 dev 有 16 題、holdout_v2 有 15 題非 answerable 題帶 `relevant`（holdout_v3 依指示沒開）。 | 如果某題 v4 唯一重疊的 section 只出現在這些非 answerable 題，item 3 比例會被高估。只是報告數字。`devsec` 的 117 跟 Benchmark-5 `_ref("holdout")` 的算法一致（全部題目），這部分沒問題。 | `ho_used`，以及 `selection_set` 用的 dev 部分，只取 answerable 題的 sections。`devsec`（label check 用的）維持現在的算法。 |
| 🟢 可選 | gpu.py:1320（`one_process`） | dense 暖機只用 timing[0] 那 50 個 chunk 裡最長的 32 個；S2 `measure_dense` 用的是整個語料最長的 32 個。所以 `gb_reserved` 和 `sum_estimate` 的 dense 部分不是同一種量法。 | 單一程式的 GB 偏低，有一部分只是暖機輸入比較短，並不是一起載入省下的。T24 的 verdict 只有 dense，影響最大。不會改變 T48 的判斷（12.2 GB 對 16 GB）。 | 把 `list(docs.values())` 傳進 `one_process` 給暖機用。 |

其他你要我確認的項目，查過沒發現問題：
- **封存**：
  - `v4_questions`、`frozen` 和 `load_sealed_scores` 都會先檢查 `freeze_committed`。
  - 主機路徑（`s4` → `s3_model(sealed=True)`、`load_gpu_scores(sealed=True)`、`texts`、`one_process`、`parse_config`、`cuda_cost`）都不會呼叫 git。
  - 輸出只有計數和 hash key。KeyError 的訊息用 `from None` 換掉了，不會帶出題目文字。
  - 測試確認不會寫到 `index/gpu`。
  - `gpu_pack.sh` 的 s4 guard 放在 tar 之後，但 `s4_queries.json` 只有在 `frozen()` 通過後才產生得出來，所以這一點不構成問題。
- **重打分**：`GPU1_v4.json` 會被直接覆蓋，但輸出是決定性的：`boot_idx` 有固定 seed、`sort_keys`。缺 pair 或缺向量時會在寫檔前就 SystemExit，22:00 停下的 `--s4-local` 也一樣。所以輸入沒變的情況下，意外重跑結果逐 byte 相同。我找不到兩次之間會變的輸入，不列為問題。
- **`parse_config`**：凍結檔裡每個名稱都能正確解析並還原，測試涵蓋。`Reranked` 的 head 就是 `Cached` depth-50 的前 N，跟 `s4_need` 的 `fused.search(q, N)` 一致。
- **標籤檢查**：`V4_EXPECT` 和 Benchmark-5 Result 的數字一致。用 `v4_doc` 對 en dev 重算，得到 canopen 34、cross 9、mit 10、pji106 8、pji57 9、pji78 9，和 en dev 記錄的數字一樣，所以文件分組的算法是對的。
- **記憶體／時間語意**：`sum_estimate` 是 `cuda_cost`（含 0.5 GB context），`gb_with_context` 是實測值加 0.5，兩者可以直接比。時間是每題 dense 加 rerank 的中位數，對應 item 7 的加總。scorer 沒有全域快取，前面跑過的模型不會留在記憶體裡。

要列給操作員的規格與程式差異，目前 MILESTONES 都還沒寫：
- (i) item 11 規定 v4 結果放在 `GPU1.json`，入口是 `retrieve.py --gpu1`；程式寫到 `GPU1_v4.json`，入口是 `gpu.py --v4`。
- (ii) item 8 寫「S4 on the host: every lane of the frozen T48 / T24 configs」做 embedding；程式改成在本機用 `embed.py` 做。
- (iii) item 7 的單一程式檢查只量 T48／T24 的 verdict，recommendation 沒量。

需上機確認：
- `one_process` 重設 peak 之前，前面 S4 跑過的 reranker（qwen3-rr-8b 24 GB）的顯存是否已完全釋放。
- T48／T24 實際的單一程式 GB 與秒數，是否在 16 GB／1.0 s、6 GB／0.4 s 以內。
- runbook 寫的 S4 大約 45 分鐘、US$3 是否準確。

未檢查：主機實際行為；`embed.py --model` 處理 v4 的路徑（沒有執行）；`eval/holdout_v3.jsonl`、`eval/holdout_v4.jsonl`、`/home/ben/dexmart-rag-sealed/` 依指示沒開；`gpu_boot.sh` 只讀了前 40 行，沒有讀完。

## Round 2

結論：可以合併

這是第二輪複審，只看上一輪的 4 項有沒有修好，以及修正本身有沒有帶進新的 🔴。四項都已修好，沒有新的 🔴。`test_gpu1.py` 30 個測試全部通過（離線）。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| — | — | 沒發現問題 | — | — |

各項狀態：
1. **🔴 `GPU1.json` 截斷數，已修好**（`gpu.py` `run_gpu1` truncation，約 1075 行）。
   - pair key 的組成是 `emb_key("query", q) + emb_key("document", doc)`（`retrieve.py:1475`），所以 `k[:64]` 就是題目的 key，跟 `embed.key("query", ...)` 對得上。
   - v4 題目的 pair 不再計入，`--s4-local` 寫進 OV store 的 pair 不會改變這個數字。
   - 你重跑後 hash 仍是 6527061f…。這表示 v4 題目和既有 store 裡的題目沒有同字串重疊；如果有重疊，數字現在就會變。
   - 修正本身：`run_gpu1` 現在不經凍結檢查就讀 `holdout_v4.jsonl` 的題目文字，但只拿來算 hash 排除截斷數，不影響任何選擇或指標，凍結檔也早已 commit，所以不算問題。
2. **🟢 測試覆蓋，已修好**（`test_gpu1.py:380` 起）。
   - label 測試改用非空的 tiers。如果有人把 `V4_EXPECT` 檢查搬到迴圈後面，`lane_obj` 會丟 AssertionError 而不是 SystemExit，測試會失敗，現在真的測到「先檢查、再算指標」。
   - 新增的 `test_run_v4_aggregates_seal_split_and_finding` 測到了 n<8 隱藏、語言與文件分組（含 `not_canopen`）、fresh-only 重標、finding 正負號、item3 比例，以及輸出不含 id。
3. **🟢 item3 比例，已修好**。`secs_of(only_answerable=True)` 用在 `ho_used` 和 `sel_used`。給 label 檢查用的 `devsec` 仍算全部題目，和 Benchmark-5 `_ref("holdout")` 的算法一致。
4. **🟢 `one_process` 暖機，已修好**。改成用全部 chunk 文字裡最長的 32 個，和 S2 `measure_dense` 一樣。唯一的呼叫點 `gpu.py:1361` 已同步，傳入 `list(docs.values())`。

文件：`docs/MILESTONES.md` 只改了 Result 段（claude_2 可直接更新），規格與程式的差異 (i)–(iii) 已列給操作員。

待確認（不是問題，現在不用修）：
- `--s4-local` 跑完後再跑一次 `retrieve.py --gpu1`，確認 `gpu._hash` 仍是 6527061f…（你說會再檢查）。
- 上一輪的需上機確認仍然有效：`one_process` 重設 peak 前，qwen3-rr-8b 的顯存是否已完全釋放；T48／T24 單一程式量到的實際 GB 與秒數。

未檢查：主機實際行為；`embed.py` 處理 v4 的路徑；依指示沒有開 `eval/holdout_v3.jsonl`、`eval/holdout_v4.jsonl`、`/home/ben/dexmart-rag-sealed/`；`docs/GPU-RUNBOOK.md` 本輪的變動。
