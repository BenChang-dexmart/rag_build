# Filter-2 S5b code — code review (reviewer agent, verbatim)

結論：可以合併

沒發現問題

依你的五項優先順序逐項看過：

1. **v5 文字、向量、分數的取得**
   - `embed.py --v5` 在讀任何 store、載入任何模型之前，就呼叫 `queries_v5`，路徑是 `gpu.v5_lanes` → `dev_met`，依序檢查 `f2_committed("part1","part2")` 和 `f2_check_part1`。
   - `v5_questions`、`load_v5_scores`、`s5b_pairs`、`s5b_merge` 各自也有兩段凍結的檢查。
   - lane 只取 dev 達標路徑的第一階段 lane（BM25 除外）：只有 TMAX 達標時，`--model m3` 會被拒絕。
   - `s5b_pairs` 只對 `dev_met()` 裡的路徑呼叫 `s4_need`。`s5b_queries.json` 只放 pair 用得到的題目。
   - `gpu_pack.sh s5b` 會再驗一次：兩段凍結都已 commit、題目都屬於 v5、題目 key 等於 pair 用到的 key、模型只屬於 dev 達標路徑。不符就刪掉打包檔。
2. **S5b 寫入位置**
   - 主機端走 `s5_host(root=GPU_SEALED_V5)` → `score_plan(root=)` → `s3_model(root=)` → `gpu_dir(name, False, root)`，只寫 `index/gpu-sealed-v5/<model>`。
   - 回傳的打包用 `--transform`，解開在 `gpu_job/s5b_gpu/`，不進 `index/`。
   - `s5b_merge` 只 append 到 `GPU_SEALED_V5`。
   - 測試 `test_s5b_host_and_merge_target_gpu_sealed_v5` 有驗 `GPU_OUT` 和 `GPU_SEALED` 都沒被建立。
3. **S5a 重構的行為**
   - `root=None` 時，`gpu_dir` 解析成和原本一樣的目錄。`load_gpu_scores(d=d)` 等同舊的 `sealed` 參數。S4 的 `sealed=True` 路徑也不變。
   - `"s5a".capitalize()` 仍是 `S5a`，符合 `gpu_s5a.sh` 的 grep。
   - `s5_merge` 新增的 `save_meta` 只在目標沒有 `meta.json` 時才執行；`index/gpu/qwen3-rr-8b` 和 `index/gpu/mxbai-rr-large` 都已經有 `meta.json`，所以這一支不會觸發。
   - `GPU1.json` 的計算不讀 `peak_gb`，只讀本機 meta 的 `live`，`index/gpu/` 也沒被 S5b 動到。
4. **`embed.py --v5` 對 store 與結果檔的影響**
   - truncated 的計數仍只算 v1、v2 題目。
   - `peak_gb` 早就存在於 bge-m3（2 處）、emb-gemma（2 處）、m3-colbert（1 處）的 meta，屬於既有行為。
   - 測試只雜湊已 commit 的 `S8.json`、`S9.json`，不會重跑。
   - `--model m3 --v5` 也會把 v5 分數寫進 m3-sparse（它不屬於任何路徑）。runbook 有寫明，而且要兩段凍結之後才會發生，屬 S4 前例，不算 finding。
5. **輸出內容**
   - `s5b_pairs`、embed、主機端都只印數字。
   - 測試有驗畫面上沒有題目文字和 key。
   - 主機上的 `short_refs.json` 只在 `Analyzer` 帶 `short_ref` 時才讀（`retrieve.py:145`），主機路徑不會碰到，所以打包檔沒帶它不成問題。

測試結果：`test_filter2.py` 加 `test_gpu1.py`，77 passed、4 skipped。

**`s5a_job.tgz` 不用重新打包。**
- 打包檔裡的 `gpu.py`、`retrieve.py` 等於 4051b4e，也就是凍結第一段記錄的 commit。
- HEAD 的 `retrieve.py` 只多了 `V5_EXPECT`，只有評分程式會讀，主機用不到。
- 打包檔的 `embed.py`、`gpu_s5a.sh`、`eval/benchmark.py` 都等於 HEAD。
- 本機合併走新的 `s5_merge`，對 `index/gpu/` 的行為和原本一樣。
- `gpu_pack.sh` 打包的是工作目錄的 `*.py`，在這次修改 commit 前重新打包，反而會送出未 commit 的程式碼。

需上機確認：
- AWS 主機上實際執行 `gpu_s5b.sh`，以及回傳打包的 `--transform` 是否正確。
- `--s5b-pairs` 印出的實際 pair 數與時數，要對照約 0.6 小時（約 US$2）的停止門檻。

未檢查：4 個 RAG_SLOW 跳過的測試（包含 `--gpu1` 重跑的 hash 比對）；`--filter2-v5` 讀 `index/gpu-sealed-v5/` 的程式（不在這次修改範圍）；本機實際的嵌入與 drift check（沒有執行任何模型）；`eval/holdout_v5.jsonl` 及其他封存檔沒有打開。

---
claude_2 follow-up (2026-10-28): RAG_SLOW=1 test_filter2.py run after the review: 51 passed in 222 s (B1, Gate, GPU1 hash = freeze, GPU1_v4 byte-identical). s5a_job.tgz kept as packed (reviewer: host code equals the part-1 commit).
