# GPU-1 TMAX tier — code review (reviewer agent, verbatim)

Change: TMAX tier (operator 2026-10-27, 「好，加 TMAX」), `gpu.py`, `gpu_s3.sh`, `gpu_pack.sh`, `test_gpu1.py`. After round 2, claude_2 also applied the round-1 🟢 on `gap.best_verdict_EH6` (TMAX excluded); the other two 🟢 were left as they are and are noted in the report.

## Round 1

結論：有阻擋問題

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 必修 | gpu.py:625-626、gpu.py:608、gpu.py:1036-1038 | 每個模型只有一個 S3 status，卻同時涵蓋 pairs.json 和 extras 兩份清單。`s3_model` 要整份合併清單都打完分才標 `run`，而 `usable_models` 會把非 `run` 的模型從**所有** tier 整個排除。所以 extras 一旦沒做完，T48/T24 的結果也跟著變，違反「T48/T24 不變」的約束。 | (a) `start` 從 run 1 沿用（gpu.py:620）。續跑時沒給 hours，或把 hours 當成「再加幾小時」（例如 `1`；gpu_s3.sh:4 的 `[hours, default 6]` 沒寫明這是從第一次啟動起算的總時數），就會 `end ≤ now`。每個有 extras 的模型都得到 `not run: estimate ... does not fit`，gte-rr 也一樣，base `bm25+granite+gte-rr:rr-10` 不在 `vec` 裡，T48/T24/TMAX 全部變成 "base not scored"。(b) budget 或 deadline 在模型 k 打 extras 時用完：模型 k 和之後所有模型就算 pairs.json 已打完，也從 T48/T24 消失。另外 `todo` 是兩份清單混在一起按長度排序，extras 會先吃掉 run 1 沒打完的 pairs.json 的時間。(c) run 1 的 `s3.json` status 會被覆寫（分數還在，紀錄沒了）。(d) 本機已有 `gpu_job/pairs_extra.json`（1792 pairs，lanes `qwen3-8b-bf16`）。若用 run 1 的 `s3.json` 跑 `--gpu1`，`paired_lanes` 會含 qwen3-8b-bf16，rerank variants 遇到 `NotScored` 就 `SystemExit`，T48/T24 要等 extras 回來才算得出來。(e) `ceiling_full: true` 時，CEILING 清單變成整份 pairs。只要沒打完，`status[CEILING] != "run"`，第 1140 行的 item 4/9 ceiling 報告就會消失，即使 ceiling 清單其實已經打完。 | s3 先照原樣跑 pairs.json／ceiling 的迴圈（status 不變），之後第二個迴圈只打 extras（CEILING 在 `ceiling_full` 時打「整份減已有」），status 存在另一個 key（例如 `models_extra`）。run_gpu1：只在 pairs.json lanes 裡的 config 用原 status；碰到 extra lanes 的 config 還要 extras status 為 `run`；item 9 ceiling 看 ceiling 清單的 status，選拔 pool 看全清單的 status。補一個測試：續跑時帶 extras 且 budget 已用完，pairs.json 的 status 仍要是 `run`。 |
| 🟢 可選 | gpu.py:1151-1159 | `met` 已把 TMAX 算進去 | TMAX verdict met、T48/T24 沒 met 時，整個 `gap` 區塊（含 T48 的 `dev_misses_by_category`）不輸出 | `met` 只看 T48/T24/TIGPU/TCPU，或另外報 TMAX |
| 🟢 可選 | gpu.py:1042 | `excluded_models` 永遠濾掉 CEILING | `ceiling_full` 時 CEILING 是 pool 候選；它中途停掉時不會列在 `excluded_models`，只看得到 `rerank_status` | 改成 `m != CEILING or extra["ceiling_full"]` |
| 🟢 可選 | gpu.py:1123-1124 | `oracle_EH6`／`configs` 會變 | extras 回來後，qwen3-8b-bf16 的 first stage 多了 rerank variants，oracle 和 config 數跟著變；這是 TMAX 以外的輸出改變 | 在報告註明 oracle 含 TMAX configs，或分開報 |

我查過、沒有問題的部分：
- `gpu_job/pairs.json` sha256 `37a75065…` 和 `gpu_job/s3_job.tgz` 裡的那份相同，沒被重寫。
- `pairs_extra.json` 是 1792 pairs，`['qwen3-8b-bf16']`，`ceiling_full` 為 False，和 change 的說明一致。
- `eligible_lanes` 只用 `PAIR_TIERS`。
- `tier_cost` 的原因字串只在超限時才印 limit，所以 inf 不會進 JSON；`info` 的 gb/s 都是實測值。
- `ceiling_full` 為 False 時，CEILING 仍只打 `plan["ceiling"]`。
- gpu_pack.sh 的 `[ -f ] && EXTRA+=` 在 `set -e` 下不會退出（實測過）。檔名也符合 `gpu_job/[a-z0-9_/]+\.json` 白名單。
- `${2:+--hours "$2"}` 在 `set -u` 下沒問題。
- `test_gpu1.py`：26 passed。兩個 s3 測試都 patch 了 `PAIRS_EXTRA`。但沒有任何測試涵蓋 CEILING 在 `ceiling_full` true/false 時的 pair 組成，也沒有測 run_gpu1 的 `paired_lanes`/`usable`。

需上機確認：
- 續跑 S3 時剩下的 budget 夠不夠打 1792 extras × 8 個模型（看各模型的 s_per_pair）。
- `ceiling_full` 時 qwen3-rr-8b 整份 pairs 的實際時數。

未檢查：主機上正在跑的 S3 實際狀態、`retrieve.py --gpu1` 寫檔外層、S4／freeze 之後的 TMAX v4 流程（還沒寫）、`select_tier`／`optimism` 內部、`docs/GPU-RUNBOOK.md` 是否已更新續跑步驟、holdout／sealed 檔案（依指示沒開）。

## Round 2

結論：可以合併

Round 2 只看上一輪 🔴 的修正，以及修正本身有沒有帶進新的 🔴。上一輪的 🔴 已修好，修正沒有新增 🔴。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| — | — | 沒發現問題 | — | — |

**上一輪 🔴（gpu.py:625-626、1036-1038）：已修正**
- **主迴圈還原：** `s3()` 主迴圈（gpu.py:624-633）和原版一樣：CEILING 打 `plan["ceiling"]`，其他模型打 `plan["pairs"]`，status 寫在 `models`。
- **extras 獨立：** extras 的第二個迴圈在主迴圈之後才跑，status 另存 `models_extra`，不會再吃掉 pairs.json 的 budget。
- **續跑沒給 hours：** 如果 `end ≤ now`，已經打完的模型因為 `todo` 是空的，會在 gpu.py:587-589 的估時檢查之前就回傳 `run`，T48/T24 不受影響。
- **item 9 ceiling：** 仍然看主迴圈的 `status[CEILING]`，store 裡有 ceiling 清單，`ceiling_full` 失敗不會讓它消失。
- **本機 `--gpu1` 遇到舊的 `s3.json`：** 沒有 `models_extra` 時 `usable_x` 是空的，`extra_lanes` 也是空的，qwen3-8b-bf16 的 config 走 `rr_models` 回傳 `[]`，不會 rerank，也不會 `SystemExit`。
- **CEILING 只進 TMAX：** `rr_models` 只在主 lanes 加入 full-list CEILING；它 16.4 GB 加 context 超過 T48/T24 的限制，所以只會進 TMAX。
- **`excluded_models` 和 `abstention_auc`：** 都和原版一樣。
- **測試：** 26 passed。`gpu_job/pairs.json` sha256 還是 `37a75065…`，沒變。

**上一輪 🟢 狀況**（這輪不重新評，只記錄）：
- `met` 已排除 TMAX，但 `gap.best_verdict_EH6`（gpu.py 的 `best = max(...)`）仍會取到 TMAX 的 verdict。
- `excluded_models` 和 `oracle_EH6` 沒有改。

**附註，不算 finding：** 新測試最後一段把 pairs 寫成 `[q1, "new"]`。`"new"` 不在 `docs` 裡，所以 `s3_model` 拋的是 `KeyError`，被包成 `not run: error ...`。這段測的是錯誤路徑，不是 budget 用完。另外 `deadline=0.0` 會被 `deadline or float("inf")` 當成沒有 deadline，這是原本就有的行為。斷言「extras 沒完成時，pairs.json 的 status 不受影響」仍然成立。

需上機確認：
- 續跑時，剩下的 budget 夠不夠讓 `models_extra` 的每個模型跑完 1792 pairs。
- `ceiling_full` 時 qwen3-rr-8b 打整份清單的實際時數。

未檢查：主機上 S3 實際狀態；run_gpu1 端到端（只靠單元測試，沒跑 `--gpu1`）；`docs/GPU-RUNBOOK.md` 的續跑步驟；S4 和 freeze 之後的流程；上一輪 🟢 有沒有修好。
