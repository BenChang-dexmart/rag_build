Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
先讀同資料夾 common.md（CONSTRAINTS 的一部分）。

GOAL: 一個指令就能重跑全套測試並與基準比對，讓「有沒有新增失敗」有可信答案；並把現有每一項失敗歸因。

FILES: worktree `/data/tmp/dx/sys1/tests`，分支 sys-base，起點 a895b40（＝sys-next，最新產品程式），`index`、`index_mvp3` 已放好實體副本。新增 `run_tests.py`（或你判斷更合適的單一檔）、`docs/testing/baseline.json`、`docs/testing/README.md`。可參考既有跑法：`eval/g5/README.md` 第 8 節、`eval/replay/result.md`「測試」、`eval/v1fast/result.md`「測試」。唯讀素材：主目錄 `/data/Dexmart/rag/gpu_job/`、`index/`、`index_mvp/`。

ACCEPTANCE:
1. `/data/Dexmart/rag/.venv/bin/python run_tests.py` 在任何 checkout 都能跑全套（archive 除外；deploy/tests 用 deploy/.venv）。每個測試檔一個行程、循序執行、有逾時；清掉 ROS 環境變數、關外掛自動載入、離線模式；`DEXRAG_TEST_TMP` 在 git 樹以外（注意 `/data/tmp/.git` 存在，會造成一百多個假失敗；先確認你選的位置往上沒有 .git）。
2. 輸出 JSON：commit、工作樹是否乾淨、索引兩個 sha、每個 test id 的結果（passed／failed／error／skipped、subtest 失敗、收集錯誤都要），另有錯誤首行。索引 sha 與預期不符就先停下並說明。
3. `--compare <基準>` 逐 test id 比對：新增失敗、消失的測試、變好的，各列名；有新增失敗或通過的測試消失就 exit 1。`--only <檔案…>` 可只跑部分。
4. 跑 sys-next 全套，再缺什麼補什麼（索引、gpu_job 的指定檔案、舊 index 的特定子目錄）。補件方式要能重做：由 `run_tests.py --setup <來源目錄>` 之類的步驟複製「列名的檔案」，不要 symlink 整個主目錄 gpu_job，測試不得寫到主目錄。缺件補上後變成通過，才可以叫「環境缺東西」。
5. 剩下的失敗每一項都有原因，寫進 README 的表：環境（缺什麼、為何不補）／測試過期（哪個 commit 或決定使前提失效）／產品真的壞（附重現）／不穩定（重跑幾次的結果）。同一原因的可以併成一列但要列出 test id。產品壞掉的不要自己修，只回報；測試過期的也先不改，列清單。
6. 同一 commit 連跑兩次，結果差異要說明（找出不穩定的測試）。最後的結果存成 `docs/testing/baseline.json`。
7. 在另一個乾淨 checkout（自己新建、用完移除）照 README 從頭做一次，結果與基準相同。

CONSTRAINTS: common.md 全部。不改產品程式與既有測試。執行器保持小而簡單，不做平行、不做網頁報告。
DELIVER: commit；README 含一個指令的用法、耗時、失敗歸因表。最後回覆繁中 250 字內：總數（passed／failed／error）、各類原因的數量、產品真的壞掉的逐條列、未解釋的逐條列。
