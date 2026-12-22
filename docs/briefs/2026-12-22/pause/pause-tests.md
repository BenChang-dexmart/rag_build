# 工作 1（測試執行器）暫停紀錄 2026-12-22

worktree `/data/tmp/dx/sys1/tests`，分支 sys-base，最後 commit `3381b5c`（只新增 `run_tests.py`），工作樹乾淨。我啟動的程序已全部停止，`/var/tmp/dxt-*` 暫存已清空。停止等待迴圈時用了 `pkill -f "^sleep 175$"`，若別的 agent 剛好有同樣的 `sleep 175` 也會被停，未查證。

## 完成
- `run_tests.py`：逐檔一行程、循序、逾時、環境變數白名單、索引 sha 檢查、`--setup`、`--only`、`--compare`、`--out`、`--log`、`--lock`（逐檔持鎖，不要再外包 flock）。
- 實跑過的只有一般執行、`--only`、`--lock`、`--out`、`--log`。**`--setup`、`--compare`、逾時、索引不符停止都還沒試過。**
- 暫存預設 `/var/tmp`，往上沒有 .git（2026-12-22 查過）。

## 數字（不完整，不能當基準）
補件前的全套只跑到 10/82 檔就停：79 passed、13 failed、17 error。沒有結果 JSON（跑完才寫），紀錄在 `/data/tmp/dx/sys1/tmp-tests/run0.{out,log}`。
耗時主要在等共用鎖；鎖內最久的是 test_concurrent.py 133.2 s。

## 目前看到的失敗（都還沒補件重跑，原因未證實）
- demo/test_demo.py 15 error：缺 `gpu_job/mvp4_requests_run12.jsonl`，主目錄有。
- deploy/tests/test_app.py 13 failed：log 有 13 行缺 `index_mvp3/embeddings/granite/meta.json`。主目錄 index_mvp3 也沒有 granite，只有舊 `index/embeddings/granite`。推測這些檔要用 DEXRAG_MVP 不設＋舊 index。另有一行 `'' != '[]'`，未逐題對應。
- deploy/tests/test_answer.py、test_e2e.py 各 1 個收集錯誤：test_answer 是 `llm1.py:71` 在 DEXRAG_MVP=3 下 NoneType；test_e2e 同一錯誤類型。推測同上。

## 下一步
1. 決定逐檔的 DEXRAG_MVP：現在一律給 3。`test_fact4_gpu.py:111` 有一段要求它不存在；失敗的檔改成不設再試。
2. 擴充 SETUP 清單。產品索引來自 `/data/tmp/dx/cand3`（要排在來源第一個，主目錄的 lookup_v3／graph 較舊）；主目錄的 `index/{chunks,blocks,lookup}.jsonl`、`index/embeddings/granite`、`gpu_job` 指定檔；`gpu_job/fact2_recheck` 只在 `/data/Dexmart/rag-post`。
3. 重跑全套（先不補件、再補件），歸因，同 commit 連跑兩次，寫 baseline.json 與 README，最後用乾淨 checkout 驗證。

## 待注意
- 有些測試寫死主目錄或 rag-post 路徑（eval/h1/test_h1.py、eval/flow1/test_flow1.py、deploy/tests/test_prod1_job.py），`--setup` 補不了。
- 防寫主目錄與防讀 sealed 只擋測試行程本身，不擋子行程。停止時查主目錄，比開始時間新的只有 docs/briefs/2026-12-22 的 5 個 md，不是測試產物。
- 尚未確認任何產品真的壞掉的項目；不穩定的測試也還沒查。
