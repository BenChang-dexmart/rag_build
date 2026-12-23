Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
（實作：Claude Opus 5.5 agent；驗收由另一位 reviewer。）

GOAL: 服務、`--e2e`、`--g5` 改用 INT4（`RedHatAI/Qwen3.8-27B-INT4`），並讓 S5 把單人速度不過的情況報成不過，補上 GPU OOM 檢查。為什麼：INT4 品質過線且較快（`docs/briefs/2026-12-20/model-value-verdict.md`），下一步要在真主機量端到端速度；S5 現在單人 p95 41.3 秒仍顯示「併發與穩定性 PASS」。

FILES:
- worktree `/data/tmp/dx/v1fast`，分支 v1fast，起點 cc84c7d。
- 改：`llm1_host.py`（`MODELS` 加一筆）、`deploy/config.py`（`SERVICE_MODEL`、`SERVICE_TIER_GB`、`vllm_args` 能帶模型自己的參數）、`eval/run2/s5.py` 與測試、`eval/g5/README.md`；以及為了讓參數真的傳到 vLLM 而必須改的啟動器（`gpu_flow1.sh`、`flow1s2_launch.sh`、`gpu_demo.sh`、`gpu_prod1.py`、`cloudtrial/pack.py`、`deploy/install/` 內寫 env 的地方）與測試。
- 不改：`flow.py`、`demo/server.py`、`infer_scope.py`、`mvp4.py`、`hr.py`、`retrieve.py`、提示詞、`eval/v1fast/`、`eval/h1/`（另一位正在審）。
- 參考：`eval/replay/reader.py` 的 `VALUE["v1"]`（revision 與 `--kv-cache-dtype bfloat16`），上次啟動紀錄 `/data/Dexmart/rag/gpu_job/value-v1b/logs/v1/vllm.log` 與 `v1/gpumem.csv`，FP8 的 `/data/Dexmart/rag/gpu_job/e2e/out/log/vllm.log`，S5 結果 `/data/Dexmart/rag/gpu_job/e2e/out/s5/`。

ACCEPTANCE:
1. `SERVICE_MODEL` 指向新的 INT4 一筆；改回 `qwen3.8-27b-fp8` 一行即可回滾，FP8 產生的 vLLM 參數與 cc84c7d 逐字相同。先寫會失敗的測試。
2. `--kv-cache-dtype bfloat16` 只寫在一處（模型那一筆），並出現在服務的 env 檔、`--e2e`、`--g5`、DEMO 四條路徑實際送給 vLLM 的指令裡；每條路徑各有一個測試或乾跑輸出為證。少了它 vLLM 會在沒有 `nvcc` 的主機上起不來。
3. 記憶體：用上次 INT4 的實測（權重 16.5 GiB、KV 數字在 vllm.log）重算 `SERVICE_TIER_GB`。目標：KV 至少容納 4 個 24,576 token 的滿長度請求，且整卡（46,068 MiB）扣掉檢索模型峰值與基線後餘裕至少 3 GiB。算式寫進 README 第 3 節，標明實測與推算。
4. S5：新增獨立一列「單人速度（p95 ≤30 秒）」，依 `single_user` 判 PASS／FAIL；沒量到是 UNTESTED。15 秒只印數字不判定。「併發與穩定性」照舊。整體狀態碼包含新列。用 12-19 存檔的 `s5/load/result.json` 重放，新列必須是 FAIL（41.3 秒）。
5. S5：新增 GPU OOM 演練：另一個行程占住 GPU 記憶體，使檢索端真的丟出 CUDA out of memory；期間發一題，要求服務回明確的錯誤或忙線（不得回答案、不得當掉、不得洩漏 traceback 給客戶）；釋放後下一題在時限內正常作答，worker 與 vLLM 的 PID 不變或有記錄的自動重啟。占用行程一定要在 finally 清掉。離線用假件測流程；真的 OOM 標「待主機」。
6. 重開機後恢復：這次不做，維持 UNTESTED。
7. `--e2e --dry-run` 與 `--g5 --dry-run`（400 題假檔，不得碰 `/data/*-sealed`）在臨時複本通過；列出時間與費用估計。
8. 測試：改動範圍內的測試，改前改後失敗名單相同。`.venv` 沒有 pytest，用 `.venv` 的 Python 載入系統 pytest（做法見 `eval/v1fast/result.md`「測試」）。

CONSTRAINTS:
- 只在 `/data/tmp/dx/v1fast` 改；不 commit、不 push、不合併。不得讀 `/data/*-sealed`。不開 GPU、不碰 AWS、不連 127.0.0.1:2222。程式名稱寫全路徑；被 guard 擋下就回報，不要繞過。
- 不改門檻、提示詞、取樣參數、自動關機邏輯；不加執行緒、鎖、佇列到服務本身。
- `index/`、`index_mvp3/` 是 symlink，不要改。手冊 PDF 唯一來源 `/data/Dexmart/rag/驅動器手冊2/驅動器手冊/`（本任務用不到）。
- 不開其他 agent。

DELIVER: `/data/tmp/dx/v1fast/eval/g5/README.md` 更新（含指令，路徑改為 v1fast）。最後回覆 150 字內：tier 與 KV／餘裕數字、四條路徑是否都有參數、S5 重放結果、測試新增失敗數、e2e 估計分鐘、未驗證項目。
