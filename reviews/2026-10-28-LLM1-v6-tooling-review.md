# reviewer: LLM-1 holdout_v6 session tooling (round 1)

2026-10-28. Delegated by claude_2. The review text follows verbatim.

結論：可以合併

沒發現問題

六項檢查都通過。測試 `env -u PYTHONPATH python3 -m pytest -q test_llm1.py test_llm1_host.py` 結果是 72 passed、1 skipped。被跳過的是 `test_llm1_host.py:175`，原因是本機沒有 `torch`，這個跳過在這次修改前就有。

1. **凍結前碰不到 holdout_v6**：每個入口第一步都先過 `_v6_guard`，在讀檔、載模型、寫檔、打包之前就檢查。入口有 `embed.queries_v6`、`load_v6_queries`、`v6_requests`、`run_v6`、`estimate_v6`，以及 `cmd_pack_check` 的 `llm1-v6-*` phase。
   - `gpu_pack.sh` 的 pack-check 一失敗就刪掉打包檔，`llm1-v6-id` 和 `llm1-v6-ans` 都只會打包 `gpu_job/llm1_v6_*`。
   - `embed.py --v6` 的參數順序也確認過：先跑 guard，才進入 `measure_live` 或讀 store。`--model` 有 choices 限制，`gemini` 也不在 T48 lane，所以 v6 題目不會送到外部服務。
   - dev phase 的 pack-check 遇到 `llm1_v6_*` 檔名或 v6 題目一律拒絕。

2. **dev 路徑行為不變**：
   - `code_sha()` 拿 HEAD 版和工作區版各算一次，結果相同（`bddaf8adf06d…`）。
   - `Routed`、`build_pairs`、`ans_requests` 沒傳 `queries` 時不會改到任何 lane。
   - `embed.py` dev 路徑：`probe` 等於 `path`，`src` 等於 `meta_path`。`run_m3` 照 `M3_LANES` 順序寫 sparse 再寫 colbert，輸出和以前一樣。
   - dev 的 pack-check 仍然排除 `gpu_job/llm1_pairs.json`，`_queries.json` 那條分支在 dev 只會對到 `llm1_queries.json`。

3. **沒有題目文字外洩**：`Dense.search` 的 KeyError 訊息裡有題目，現在 `first50` 和 `top6` 都把它接住，改成 `NOT_EMBEDDED`。其他輸出只印數量、檔名或行號。

4. **主機輸出路徑和 `llm1.V6` 一致**：
   - LLM 輸出 `--out-dir gpu_job/llm1_out$V` 對應 `V6["llm_back"]`。
   - 主機 `index/gpu-sealed-v6` 打包時轉成 `gpu_job/llm1_gpu_v6`，對應 `V6["rr_back"]`。
   - `s5_host` 的 tag `llm1_v6` 寫到 `gpu_job/out/llm1_v6.json`，打包時有帶。
   - 結果檔名是 `llm1_v6_{id,ans}_result.tgz`，dev 的 `llm1_lat_result.tgz` 也沒變。

5. **測試證明了它聲稱的內容**：`test_v6_requests_phases_use_v6_queries` 在舊程式碼上會失敗兩處：
   - pair 檔不存在時，舊程式碼根本不會呼叫 `build_pairs`。
   - 只有一筆 ans 輸出時，舊程式碼就判定完成。

   KeyError 的測試會檢查例外訊息裡沒有題目，也會確認 dev store 沒被改。

6. **ans phase 重送已答題目不是問題**：ans phase 每次都重送全部題目，但主機的 `run_requests` 會跳過已有的 key（`done_keys`），同一次開機裡重送不會重跑。

需上機確認：
- 主機的 `tar --transform "s,^index/gpu-sealed-v6,gpu_job/llm1_gpu_v6,"` 實際產生的路徑，以及取回本機解開後的結構。
- 第二次上傳 v6-ans 時，主機上舊的 `gpu_job/llm1_v6_pairs.json` 還在（`tar xzf` 不會刪檔），所以會再跑一次重排。`s5_host` 照設計會跳過已存的分數，實際只花多少時間要上機看。
- vLLM 在 L40S 上用 `--out-dir gpu_job/llm1_out_v6` 跑的實際輸出和 meta 檔。

未檢查：`gpu.score_plan` 和 `gpu_boot.sh` 內部細節、真實的 holdout 檔與 `/home/ben/dexmart-rag-sealed/`（依指示沒開）、主機與 GPU 上的實際行為、runbook 5c 以後的 dev 段落、`reviews/2026-10-28-Benchmark7-agent-log.md`。
