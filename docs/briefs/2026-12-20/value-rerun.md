Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
（實作：Claude Opus 5.5 agent；驗收由 reviewer。）

GOAL: 讓性價比比較能只重跑 v1（INT4），並補上缺的啟動參數。為什麼：v1 上次在 vLLM 啟動時失敗，原因見 `docs/briefs/2026-12-19/model-value-spec.md` 執行紀錄。

FILES: worktree `/data/tmp/dx/h1`，分支 h1，起點 beb4f2a。改 `eval/replay/reader.py`、`eval/replay/test_reader.py`、`gpu_value.sh`。其他檔不改。上次紀錄（只讀）`/data/Dexmart/rag/gpu_job/value/`。

ACCEPTANCE:
1. `Candidate` 加一個額外啟動參數欄位；v1 為 `--kv-cache-dtype bfloat16`，v2 與 FP8 的指令逐字不變。先寫會失敗的測試。實際使用的 serve 指令寫進 provenance.json。
2. 可只跑一組：`reader.py --value v1`（不給組名＝兩組，照舊）；`gpu_value.sh --only v1 [HH:MM] [cap]`，只跑 v1 時不建 v2 的 venv、不下載 v2。
3. 主機上 `/home/ubuntu/value` 已存在且 `dev/DONE` 存在時，改名為 `value-<DONE 的時間戳>` 保留後再建新的（v2 的 venv 有絕對路徑，改名後不能用沒關係）；沒有 DONE 時照舊拒絕（exit 3）。
4. 本機 `gpu_job/value/` 已有上次結果：`--only` 時取回到 `gpu_job/value-v1b/`，不得覆蓋或讓上次的 DONE 被當成這次的。
5. `bash gpu_value.sh --dry-run --only v1 21:00 60` 印出含新參數的 v1 指令且不含 v2；`bash gpu_value.sh --dry-run` 仍是兩組。`bash -n` 過。測試 `/data/Dexmart/rag/.venv/bin/python -m pytest -q eval/replay eval/h1` 無新增失敗。

CONSTRAINTS: 只在 `/data/tmp/dx/h1` 改；不 commit、不 push；不得讀 `/data/*-sealed`；不開 GPU、不碰 AWS、不連 127.0.0.1:2222；程式名稱寫全路徑；不改提示詞、取樣參數、時限機制與自動關機邏輯；不開其他 agent。手冊 PDF 唯一來源 `/data/Dexmart/rag/驅動器手冊2/驅動器手冊/`（本任務用不到）。

DELIVER: 最後回覆 100 字內：改了哪些、測試結果、dry-run 的 v1 指令。
