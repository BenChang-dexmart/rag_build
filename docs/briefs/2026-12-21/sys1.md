Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md（五段；Claude Opus 5.5 agent 實作）

# 系統工作第 1 批：同時回答、LINE 接口（claude_2，2026-12-21）

依據：操作員 2026-12-21「你先專注搞系統 我認為查表這功能你用有點久了」。PLAN 9.15 原訂 LINE 在 Gate-4 之後開工，順序由這句話改變；回答核心與過關門檻不變。

GOAL: 讓服務能同時回答多位客戶，並備好可接 LINE 官方帳號的通道，回答內容與單人時相同。

FILES:
- 工作 A（同時回答）：worktree `/data/tmp/dx/sys1/conc`，分支 sys-conc，起點 fa6b501。改 `deploy/worker.py`，需要時 `demo/server.py`、`deploy/config.py` 的 t48 設定與對應測試。
- 工作 B（LINE）：worktree `/data/tmp/dx/sys1/line`，分支 sys-line，起點 fa6b501。新檔 `deploy/line.py`、`deploy/tests/test_line.py`、`deploy/LINE.md`；`deploy/app.py`、`deploy/config.py` 只加掛載與設定的最少行。不改 `deploy/worker.py`、`demo/server.py`。
- 只讀：主目錄 `gpu_job/e2e-int4/out/`（12-20 壓測：4 人 p50 33.7、p95 76.7 秒；單人 p95 25.9 秒）、`deploy/load.py`、`eval/run2/s5.py`。

ACCEPTANCE（先寫會失敗的測試）:
A：
1. worker 可設定同時處理數（設定鍵放 t48 設定，預設 1＝現在的行為；目標值 4）。佇列、忙線、逾時丟棄、SIGTERM 收尾行為不變。
2. `_CAPTURE` 改成每題各自一份；引擎內若另開執行緒，紀錄仍歸到正確的題。測試：4 題交錯執行，每題的 chunk_ids、dropped_claims 只含自己的。
3. 查清 DemoEngine、檢索、重排、`mvp4`、`flow`、`hr` 的共用可變狀態（模組層變數、快取、模型物件、暫時改掉模組屬性的寫法），逐項列出檔案:行與「可同時用／需要鎖／已改」。GPU 檢索與重排用一把鎖，鎖的範圍只包模型計算，不包 LLM 等待。
4. 同一批題（假 LLM、真檢索程式路徑，本機能跑多少算多少）同時數 1 與 4 的回覆逐字相同。
5. 用 12-20 的分段計時（檢索、重排、LLM）做簡單推算：同時數 4 時 4 人同問的 p50、p95，標明是推算。真主機量測另開一場，把 `deploy/load.py`／`s5.py` 需要的指令寫好。
B：
1. LINE 的行為先查官方文件（developers.line.biz）再寫：簽章驗證、reply token 的使用限制、push 與 reply 的差別與計費、訊息長度與則數上限、webhook 重送、等待動畫。`deploy/LINE.md` 逐條附網址；查不到寫 UNKNOWN。
2. webhook：簽章不對回 4xx 且不處理；事件重送只處理一次；先回 200 再背景作答；只處理一對一文字訊息，其他類型回固定一句。
3. 問題走與網頁相同的入口檢查、限流、稽核紀錄與 worker；不得另寫一條答題路。追問用的 state 依使用者保存，有期限。
4. 回覆轉成 LINE 純文字：不含 markdown 表格符號，保留手冊名與頁碼；表格轉成「欄名：值」逐列；超長時依官方上限分則，放不下就給頁碼，不截斷數值。轉人工與答不出：回固定句並開工單（用現有 `tickets.py`）。
5. LINE 使用者 id 在紀錄與工單只存 HMAC 代號；金鑰、token 只從環境或設定檔讀，不進 repo、不進紀錄。
6. 預設關閉；關閉時服務行為與現在相同。測試全部用假的 LINE 端點，不得對 LINE 送出任何請求。

CONSTRAINTS:
- 只改自己的 worktree；不 push、不合併。每件工作 1–3 個 commit（`git commit -- <明確路徑>`，作者用最近一筆 commit 的 name／email，結尾 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`）。
- 不改回答核心的提示詞、核對規則、門檻、corpus、索引（`index`、`index_mvp3` 是 symlink，不要動）。
- 不得讀 `/data/*-sealed`。不開 GPU、不碰 AWS。不得把公司、專案或使用者資料寫進對外請求。
- 指令 guard 不接受「程式名稱來自變數」：寫 `/data/Dexmart/rag/deploy/.venv/bin/python` 全路徑；被擋就停下回報，不換寫法。
- 測試：`DEXRAG_MVP=3 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 DEXRAG_TEST_TMP=<自己的暫存夾> PYTHONPATH=/usr/lib/python3/dist-packages /data/Dexmart/rag/deploy/.venv/bin/python -m pytest -p no:cacheprovider -q <檔案>`。`deploy/tests` 有些檔在本機環境本來就跑不起來，先記下改動前的失敗清單；互不相依的測試檔在同一次呼叫裡同時跑（最多 3 組，記憶體約 4 GB 可用）。
- 改動越小越好，不加沒有要求的功能；若需要新的鎖或佇列以外的機制，先停下說明。

DELIVER: commit、改了哪些檔、每條 ACCEPTANCE 的結果與測試數字、本機沒能驗證的部分。最後回覆繁體中文，300 字以內。
