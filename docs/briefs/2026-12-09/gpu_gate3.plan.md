# S4 Gate-3 驗收場（gate3）計畫 2026-12-09

- 狀態：**準備完成，未啟動**。沒有開機、沒有 ssh、沒有執行任何會啟動或改動主機的 `aws` 指令。
- 依據：`docs/PLAN-2026-12-08-golive.md` S4 與規則 6（驗收測的必須是要上線的那一套）；`docs/briefs/2026-12-08/gpu_run1.result.md`；`reviews/2026-11-24-fable-Gate2-next.md`（Gate-3 只跑一次、不重跑、不延長、結果照實報）；操作員 2026-11-24（`docs/TASKS.md` 第 92 行：PASSED 只看 facts 三門檻，flow1 情境只當不退步守門）。
- **只跑一次**。Gate-3 題組用掉之後不再拿來修或挑設定。
- 分支 `s4-gate3`，worktree `/data/tmp/dx/s4-gate3`。啟動 commit：見第八節（審核修正後的最後一個 commit）。未合併到 master、未 push。

## 一、這一場跑的是「要上線的那一套」

| 項目 | 設定 | 依據 |
|---|---|---|
| 程式 | 本分支 HEAD：S1 閘門**預設開**（`DEXRAG_S1` 不設＝開；`DEXRAG_S1=0` 才是 S1 之前的行為）。`deploy/` 的 worker 把 `DEXRAG_S1` 釘成「不設」，所以上線服務與這一場相同 | 3e3ecb6 |
| 語料 | ev-ss-zh p7 修正：R1 在 Y1-／Y2-（pin 10、15）；SW2-8 列改成 OFF（「ON ↑」是撥桿方向標示）。已對 PDF 第 7 頁 200 dpi 圖核對 | 638064e |
| index | 在 638064e 從頭重建（不是 symlink），proof `eval/flow1/s4_index.json`（HEAD 追蹤）。和 `data1_index.json` 比，只有 `index_mvp3` 的 chunks／blocks／report 不同：1 段文字、ev-ss-zh 49 段的 `source_sha256`；段落 id 不變。`candidate_chunks_sha256` 7238978… → **bebaea5…** | d010186 |
| 模型與主機額度 | `qwen3.6-27b-int4`，vLLM 額度與 run1 R1 相同（48 GB 主機的預設 tier 40；`--max-model-len 24576 --max-num-seqs 8`）；bge-m3 與重排模型在卡上 | run1 R3／R4 的縮小額度回覆逐字相同，所以不另選額度 |
| 思考 | 全部關 | 操作員 11-24 |
| 列的開關 | 兩列都**沒有**模式欄位，沒有任何 `DEXRAG_S1` 環境變數（主機 `gpu_flow1.sh` 先 unset，等於上線的預設） | 規則 6 |

## 二、內容

| 順序 | 列 | 題組 | 題數（dry-run 計數） | 用途 |
|---|---|---|---|---|
| 1 | `g3_facts` | `/data/gate3-sealed/facts.jsonl`（封存，只上傳這一個檔） | 200（fact 175、fact-figure 15、fact-unwritten 10） | **正式驗收數字**；這一列也負責在主機上重新編碼全部段落 |
| 2 | `old_off` | `/data/mvp10-sealed/mvp10_holdout.jsonl`＋`/data/flow1-sealed/scenario/questions.jsonl`（路徑與 sha256 釘死，與 final1 相同） | 250＋115 | 只當不退步守門 |

- 合計 565 題。不跑開發題、不跑 Gate-3 的 simple／advanced。
- **要 PM 知道的差異**：
  1. 操作員 11-24 說「simple／advanced 只報數字」，但 PLAN 2026-12-08 S4 與這次的 brief 只列事實 200 題。這一場照 brief 不跑 simple／advanced；要跑的話是另一個決定（會多約 140 題、約 40 分鐘）。
  2. 結果取回到 `gpu_job/gate3/`（brief 指定；gitignored、目錄 700）。之前的封存場（Gate-2、final1）是放在 `/data/*-sealed/run/`，repo 外面。內容是封存題的題目與回覆，其他 agent 在主 repo 裡看得到 `gpu_job/`；PM 若要沿用舊做法，啟動時加 `FLOW1_FETCH=/data/gate3-sealed/run`（只改取回位置，其他不變）。
  3. PLAN S5 寫「deploy 新加的部分在真主機驗一次，併入 GPU 第 1 場或 S4 那場」：這一場沒有包含，需要的話另外決定。

## 三、沿用的安全機制（`--gate3` = `--final1` 的全部檢查，加上下面幾點）

- 封存白名單**只在這個模式**打開：
  - mvp10 與情境題：路徑＋sha256 都要對（`upload_check.py --sealed-ok`，與 final1 相同）；
  - Gate-3：只有 `<…>/gate3-sealed/facts.jsonl` 這一個路徑（`upload_check.py --gate3-facts`）。不讀內容、不算雜湊、不印內容，只印大小。simple／advanced 與任何 gate2 路徑一律拒絕。
  - 在測試以外，`FLOW1_GATE3_DIR` 不能指到別的地方（拒絕）。
  - 其他模式（`--run1`、`--pre1`、`--data1`）照舊拒絕任何封存檔。
- 本機便宜的拒絕（deadline 格式與上限 21:00、cap 10–240、時間不夠）在任何連線之前；之後任何拒絕都會關主機（ssh `sudo shutdown -h now`，並印 stop-instances 指令）；唯一例外是主機上已有 job 持有 lock（exit 3，那個 job 會自己關機）。
- index：本機必須等於 `s4_index.json`（HEAD 追蹤）；主機解壓後再 `sha256sum -c` 一次；向量快取已存在就拒絕（第一列重新編碼）。
- 上傳清單在 dry-run 檢查一次，scp 前再檢查一次；scp 前再核對一次估時；主機 job 的硬停時間短於估時就拒絕並關機（`FLOW1_NEED_MIN`）。
- 主機上解壓、index 或 commit 核對失敗：刪掉留在 `/home/ubuntu` 的三個封存檔副本、刪 `sealed/`、關機。封存檔在主機上只放在 `/home/ubuntu/gate3/sealed/`（目錄 700、檔 600）。
- job 結束（成功、錯誤、拒絕、到時）一律收尾、打包、寫 DONE、等 watcher 150 秒、關機。
- 新增：上傳前先把 GPU 第 1 場留在主機上的 `/home/ubuntu/run1_gpumem.csv` 取回到 `/data/Dexmart/rag/gpu_job/run1/`（失敗只記一行，不擋啟動）。

## 四、時間窗與費用（US$3.25/h；都是估計，不是帳單）

主機每天 22:00（台灣時間）自動關機，所以一場不能跨過 22:00：

- **白天窗**：job 的 deadline 最晚 21:00，收尾後主機在 21:30 前停。
- **夜間窗**：22:30 以後開機。`--gate3` 在 22:30 以後啟動時，把 deadline 當成隔天的（launcher 的 `left_min`、主機 `FLOW1_GATE3`）；實際硬停由 cap 決定。21:30–22:30 之間啟動一律拒絕。watcher 在 22:05–22:30 之外不會自己結束。

| 依據 | 值 |
|---|---|
| 啟動器估時（保守，取 9 秒／題與 matrix.py 估法的較大值） | 565 題 → **143 分**（含 20 分載入、編碼與餘裕） |
| 實測推估 | run1 R1 開 S1 時 599 題約 105 分（約 10.5 秒／題）→ 565 題約 100 分。加開機與通道 10 分、收尾與停機約 8 分 → 開機約 **2.0 h、約 US$6.5** |
| 上限 | cap 180 分＋開機與收尾約 20 分 → 最多約 3.3 h、約 **US$10.8** |

**最晚開機時間**（dry-run 實印，deadline 21:00、cap 180）：

- **今天白天窗**：job 最晚 **18:37** 開始，主機最晚 **18:27** 開機。
- **22:30 開機的夜間窗**：22:30 開機，job 約 22:40 開始，估計約 **01:03** 結束（上限約 01:40）；夜間窗之後最晚的開機時間是隔天 **18:27**（同一條 21:00 規則）。

## 五、指令（PM 執行）

```bash
# 0. worktree 與 index（index_mvp3/、index/ 是 638064e 從頭重建的實體目錄，不是 symlink；不要刪）
cd /data/tmp/dx/s4-gate3 && git log --oneline -1        # 應為第八節的啟動 commit
# 1. 開機前：本機全部檢查＋時間（最後一行應為 "gate3 dry run passed"）
FLOW1_REPO=/data/tmp/dx/s4-gate3 bash /data/tmp/dx/s4-gate3/flow1s2_launch.sh --upd1 --gpu1 --gate3 --dry-run 21:00 180
# 2. 開機（AWS 登入檢查、容量不足每 90 秒重試到給定時間、SSM 通道、GPU 記憶體記錄）
#    白天窗：bash gpu_up.sh 18:27      夜間窗（22:30 以後執行）：bash gpu_up.sh 23:30
bash /data/tmp/dx/s4-gate3/gpu_up.sh 18:27
# 3. 啟動（被拒時會自動關主機並印 stop-instances 指令；只有 "a job is running" 不關）
FLOW1_REPO=/data/tmp/dx/s4-gate3 bash /data/tmp/dx/s4-gate3/flow1s2_launch.sh --upd1 --gpu1 --gate3 21:00 180
```

- 夜間窗也用 `21:00 180`：22:30 以後 deadline 自動算成隔天的 21:00，硬停＝cap 180 分。
- 成功時最後一行：`gate3 launched (commit …, deadline 21:00 Taiwan, cap 180 min); watcher log: /data/Dexmart/rag/gpu_job/gate3/watch.log`。watcher 每 60 秒取回到 `gpu_job/gate3/out/`，DONE 之後回報到主機 `stopped`。本機要開到跑完。

## 六、停機與確認

1. job 跑完自己關機；watcher log 最後應記到 `instance state: stopped`。
2. PM 再確認：
   ```bash
   AWS_PROFILE=isaac aws ec2 describe-instances --instance-ids i-0c69a8517c63b94f1 --region ap-northeast-1 \
     --query 'Reservations[0].Instances[0].[State.Name,StateTransitionReason,LaunchTime]' --output text
   ```
   應為 `stopped`；開機時數＝LaunchTime 到 stopped，寫進 TASKS。
3. 白天窗 21:30（夜間窗 cap＋30 分）還沒 stopped：`AWS_PROFILE=isaac aws ec2 stop-instances --instance-ids i-0c69a8517c63b94f1 --region ap-northeast-1`，再確認一次。
4. 關 SSM 通道：`systemctl --user stop dexmart-ssh22`；`ss -ltn | grep 2222` 應沒有輸出。
5. `gpu_up.sh` 在主機上另開的 `/home/ubuntu/gpumem_<日期>.csv` 不會自動取回，下次開機再取（或 PM 在 DONE 前手動 scp）。

## 七、上傳到主機的東西（dry-run 實際列出的 9 個檔）

| 檔 | 內容 |
|---|---|
| `flow1_job.tgz` | `gpu_flow1.sh`、`eval/flow1/matrix.py`、controller 與提示詞、開發題檔（本場不跑）、Complete-1 句子、manifest |
| `engine.tgz` | `git archive` 啟動 commit（引擎程式、`corpus_v3` 手冊文字、開發題檔） |
| `upd1_index.tgz`、`data1_index.sha256` | index（`index_mvp3` 段落、`index/*.json[l]`）與 sha256 清單 |
| `sets/g3_facts.json`、`sets/old.json` | 兩列的題組路徑（指向主機 `gate3/sealed/`），只有路徑 |
| `mvp10_holdout.jsonl`、`questions.jsonl` | 舊封存兩組（路徑＋sha256 釘死） |
| `facts.jsonl` | Gate-3 事實 200 題（只有這一個 Gate-3 檔） |

- 手冊上傳依操作員 2026-10-26 的決定（可以傳，用完刪除）。封存題上 AWS 與 Gate-2 場相同做法。

## 八、離線驗證（2026-12-09，本機，沒有 GPU）

- **啟動 commit＝分支 `s4-gate3` 的 HEAD**（本計畫檔的 commit；程式與 `b85baa5` 相同，只多這份文件）。commit 順序：
  - `3e3ecb6` S1 預設開
  - `638064e` 語料 ev-ss-zh p7
  - `d010186` index proof `s4_index.json`
  - `87f48dd` `--gate3` 模式＋取回 `run1_gpumem.csv`
  - `11dd8d8` 測試
  - `b85baa5` 審核修正
  - 本計畫檔
- 舊模式（`--run1`、`--pre1`、`--final1` 等）的行為不變，原有測試全過。唯一的例外是 `--run1` 裡原本「S1 關」的列，現在明寫 `DEXRAG_S1=0`，量的東西和 run1 當時相同。

| 項目 | 結果 |
|---|---|
| `eval/flow1` unittest | **142 過**（原 135；新增 7 個：啟動器 4、主機夜間窗 1、上傳檢查 1、watcher 1） |
| 產品測試（`.venv`，unittest）：`test_s1_gate` 39、`test_flow` 20、`test_answer1` 49、`test_reason1` 112、`test_mvp4` 58、`test_truth_check` 14、`test_answer_check` 41、`test_fact2_gpu` 29、`test_fact4_gpu` 16、`test_mvp_answer` 10 | 全過 |
| 和 master（28988e1）逐一對照同一組指令 | 失敗清單完全相同，沒有新增失敗：`demo/test_demo` setUpClass（`gpu_job/mvp4_requests_run12.jsonl` 不存在，即既有的 run12 失敗）；pytest 風格模組在 unittest 下載入錯誤（`test_verify_v3`、`test_graph_r`、`test_graph_r2`、`test_llm1`、`test_llm1_host`、`test_package*`）；`deploy/.venv` 的既有環境錯誤 |
| S1 預設 | `ShippedDefault`：不設＝`DEXRAG_S1=1`；`=0` 在五個 S1 位置都等於 S1 之前的行為；deploy 把它釘成不設 |
| 語料 | `corpus_v3/verify.py ev-ss-zh` PASS；PDF 第 7 頁 200 dpi 目視核對 R1 與 SW2-8 |
| index | 從頭重建；`data1_index_check.py eval/flow1/s4_index.json` 通過 |
| `reviewer` 審核（Opus） | 「需要修改」：0 🔴、1 🟡、1 🟢。🟡 結果放在 repo 內（見第二節第 2 點，交 PM 決定；檔頭說明已改成允許 `FLOW1_FETCH`）；🟢 watcher 新時段沒有測試（已補）。審核要求上機確認的事見下 |
| shellcheck | 本機沒有安裝，沒跑 |

引用 ev-ss-zh p7 的開發題：只有 `ds3-014`（`eval/sibling2/dev_sibling2.jsonl`，引 p6–7；答案來自 p7 的 GND 註記，與 R1 位置無關）。

**沒有驗證、需要真實主機的事：**

- 夜間窗：AWS 每天 22:00 的自動停機是否只在 22:00 觸發。若開機時會補觸發，22:30 以後的夜間場可能被提早停。夜間場 watcher 那台本機要整夜開著。
- 主機上第一列重新編碼 1834 段、S1 預設開在 Gate-3 題上的延遲（估時沿用 run1 R1 的實測推估）。
- `run1_gpumem.csv` 是否還在主機上（取回失敗只記一行）。
