# GPU 開發題前測 pre1 結果 2026-11-25

- 目的：依 `docs/briefs/2026-11-25/gpu_pre1.plan.md` §五–§六，在 commit `727215a` 上跑六個 data1 開發列，加上三組新的開發題（`dev_sibling`、`dev_unstated`、`dev_layout`）。**沒有封存題**。
- 依據：操作員 2026-11-24 同意依需要開 GPU（跑完關機、確認 stopped、報時數），21:30 前停機。啟動器審核：`reviews/2026-11-25-gpu-pre1-launcher.md`（啟動器沒有問題；`pre1_report.py` 另外修，本文**沒有跑** `pre1_report.py`）。
- 本文數字都是**機械計數**，不是判決。對錯交兩位盲評。

## 開跑前
1. worktree `/data/tmp/dx/pre1` 位於 `727215a`；`index_mvp3`、`index` 兩個 symlink 指向主 repo。
2. `AWS_PROFILE=isaac aws sts get-caller-identity`：通過，登入沒有過期。
3. **dry-run**（11:35，deadline 16:07、cap 180）印出 `pre1 dry run passed`。
   - 共 599 題，需要 150 分；job 最晚 13:37 開始。
   - 上傳 12 個檔，`upload check passed: 12 files, no other /data/*-sealed path, no gate2 / gate3, no sealed member`。
   - `engine files equal the packed commit`。
4. **主機上的舊輸出**：開機後用 ssh 查看，`/home/ubuntu/pre1` 不存在，所以沒有舊的 `out/`，不需要改名。

## 版本與指令
- commit `727215a2bfc030c8983ab6fd4d99a939f39c20b5`。
  - 九個題組目錄的 provenance（data1 六列＋三組新題）commit 都是它，`differs` 都是空的。
  - 環境 `DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0`。
  - 六個開發列的 `index_equal_to_data1_index` 都是 true（5 個檔）。
- 啟動：`FLOW1_REPO=/data/tmp/dx/pre1 bash flow1s2_launch.sh --upd1 --gpu1 --pre1 16:08 180`。
  - deadline 依規則計算：開機 11:38＋4 小時 30 分＝16:08，沒有超過 21:00 的上限。
  - 啟動輸出：`pre1 launched (commit 727215a…, deadline 16:08 Taiwan, cap 180 min)`。
- 報告：`DEXRAG_MVP=3 python3 eval/flow1/data1_report.py --run gpu_job/pre1/out --prev /data/final1-sealed/run/out --prev-commit b2cbef5 --out gpu_job/pre1`。
  - 對照組是 final2（同一份產品程式 `b2cbef5`）。
  - `data1_report.py` 只讀六個開發列，不讀 `old_off`。claude_2 自己的計數也只讀 `--prev` 裡的開發列目錄，沒有打開任何封存檔。
- 主機上的題組目錄名稱是 `/home/ubuntu/pre1/sealed/`，這是啟動器沿用的目錄名稱，裡面只放 8 個開發題組檔（就是 dry-run 列出的那 8 個 `sets/*.json`）。

## 主機與時數（台灣時間）
| 時間 | 事件 |
|---|---|
| 11:35:24–11:37:37 | `start-instances` 前 3 次都是 InsufficientInstanceCapacity，每 60 s 重試一次 |
| 11:38:45 | 第 4 次成功開機（LaunchTime 03:38:45Z），11:39:03 進入 running |
| 11:39:17 | SSM 顯示 Online，開 port forwarding：主機 22 → 127.0.0.1:2222 |
| 11:40:44 | job 開始（session `20261125T034044-2405`），硬停 10800 s（cap 180，也就是 14:40:44）；1834 段，沒有向量快取 |
| 11:44:04–12:29:48 | dev 列（含重新編碼）；向量快取 1,779,231,501 bytes，與 final2 相同 |
| 12:29:49–12:41:55 | dev_sibling、dev_unstated、dev_layout |
| 12:41:55–13:09:36 | dev_proto、dev_neg、dev_overlap、dev_table、dev_sel |
| 13:09:36 | `finish: exit status 0`；job 自己關機。13:10:23 watcher 取回 DONE |
| 13:12:36 | stopping |
| 13:18:30 | watcher 記到 `stopped` |
| 13:18:50 | `aws ec2 describe-instances`：**`stopped`（User initiated）** |

- 開機時數約 **1.66 小時**（11:38:45 到 13:18:30）。以 US$3.25/h 估算約 **US$5.4**。這是估計值，不是帳單。
- 沒有碰到 cap，job 在硬停前 1 小時 31 分結束。16:28 的保險停機檢查還沒觸發就取消了，因為主機已經 stopped。
- SSM 通道已關，本機 2222 沒有在監聽。

## 各列結果（機械計數）
九個題組目錄合計 599 題：dev 279（dev150、ai_dev、g3–g5）＋dev_proto 等五組 228＋三組新題 92。
- 缺題 0、錯誤列 0、空回覆 0、`llm_failed` 0。
- data1 報告的六列（dev 與五組舊開發題組）共 507 題：延遲中位數 6.76 s、p95 14.98 s（final2 是 6.66／14.90）。
- 第一列 `load_s` 90.42 s（含編碼）。
- 模型是 `Lorbus/Qwen3.6-27B-int4-AutoRound`，與 final2 相同。dev_unstated 有部分列記成別名 `qwen3.6-27b-int4`。

| 列 | 完成 | 狀態 answer／clarify／abstain | 中位 s | p95 s | final2 的狀態 |
|---|---|---|---|---|---|
| dev150 | 150/150 | 120／14／16 | 6.53 | 10.98 | 120／14／16 |
| ai_dev | 48/48 | 39／0／9 | 7.76 | 61.44 | 39／0／9 |
| g3 | 30/30 | 27／2／1 | 8.02 | 11.72 | 27／2／1 |
| g4 | 30/30 | 29／1／0 | 9.35 | 16.35 | 29／1／0 |
| g5 | 21/21 | 17／4／0 | 8.13 | 16.99 | 17／4／0 |
| Complete-1 | 6/6（`out/dev/complete1/`） | — | — | — | 6/6 |
| **dev_sibling（新）** | 42/42 | 42／0／0 | 7.09 | 12.38 | — |
| **dev_unstated（新）** | 20/20 | 1／0／19 | 4.37 | 5.98 | — |
| **dev_layout（新）** | 30/30 | 28／0／2 | 8.34 | 12.45 | — |
| dev_proto | 78/78 | 65／11／2 | 6.69 | 13.89 | 65／11／2 |
| dev_neg | 40/40 | 6／24／10 | 3.22 | 11.20 | 6／24／10 |
| dev_overlap | 30/30 | 30／0／0 | 9.22 | 21.52 | 30／0／0 |
| dev_table | 40/40 | 39／0／1 | 7.16 | 12.04 | 39／0／1 |
| dev_sel | 40/40 | 19／0／21 | 3.20 | 4.78 | 19／0／21 |

延遲取 `wall_s`，算法與 `data1_report.py` 相同。三組新題的數字是 claude_2 從 `matrix.jsonl` 自己算的，因為 `pre1_report.py` 沒有跑。

- 與 final2 不同的地方：
  - dev 列有 2 則回覆文字改變（g4d-018、rd-005），狀態沒有變。final2 對 final1 時也是這兩題在變，看起來是同一批題目的生成結果不穩定。這只是推測，沒有驗證。
  - dev_table 40 題的回覆與 final2 逐字相同（報告仍然把它當作新題組，全部列出）。
  - dev_proto、dev_neg、dev_overlap、dev_sel 的回覆全部相同。
- 三組新題的 flow.next：
  - dev_sibling：finish 42。
  - dev_unstated：finish 16、handoff 3、selection 1。唯一作答的是 du-017（finish）。
  - dev_layout：finish 30。不答的是 dl-003、dl-007。
- hazard（`data1_report.py`）：
  - dev150 CLARIFY 14 題，作答 0。
  - dev150 ABSTAIN 16 題，作答 2（mvp3-271、mvp3-274，flow `business`，與 final2 相同）。
  - ai_dev no_data 8 題，作答 0。

### 「numbers not in quote」被丟次數
定義與 `eval/final1_diag/count.py` 相同：取 `fact.trace.dropped` 的 reason 冒號前面的部分，逐筆計數。

| 集 | final2（b2cbef5） | pre1（727215a） |
|---|---|---|
| dev（279） | 3 | 3 |
| dev_sibling（42） | — | 0 |
| dev_unstated（20） | — | 0 |
| dev_layout（30） | — | 1 |
| dev_proto（78） | 4 | 4 |
| dev_neg（40） | 2 | 2 |
| dev_overlap（30） | 4 | 4 |
| dev_table（40） | 0 | 0 |
| dev_sel（40） | 0 | 0 |

這裡只算了 `fact.trace.dropped`。計畫裡 dev_layout 要另外看的 `reply.trace.dropped`，等 `pre1_report.py` 修好後由它計算。

## 評審輸入（兩位盲評）
| 內容 | 路徑 | 列數 |
|---|---|---|
| dev_table 全部 | `/data/Dexmart/rag/gpu_job/pre1/judge_input/dev_table.jsonl` | 40 |
| dev（dev150、ai_dev、g3–g5、Complete-1）有變 | `/data/Dexmart/rag/gpu_job/pre1/judge_input/dev.changed.jsonl` | 2（g4d-018、rd-005） |
| dev_proto、dev_neg、dev_overlap、dev_sel 有變 | `/data/Dexmart/rag/gpu_job/pre1/judge_input/{dev_proto,dev_neg,dev_overlap,dev_sel}.changed.jsonl` | 各 0 |
| dev_sibling 全部（原始輸出） | `/data/Dexmart/rag/gpu_job/pre1/out/dev_sibling/matrix.jsonl` | 42 |
| dev_unstated 全部（原始輸出） | `/data/Dexmart/rag/gpu_job/pre1/out/dev_unstated/matrix.jsonl` | 20 |
| dev_layout 全部（原始輸出） | `/data/Dexmart/rag/gpu_job/pre1/out/dev_layout/matrix.jsonl` | 30 |
| 合計 | | **134**（42＋92） |

- 三組新題目前沒有 judge_input 格式的檔案；`data1_report.py` 不處理這三組。新題組的機械報告由操作員跑修好的 `pre1_report.py` 產生，輸出在 `gpu_job/pre1/report/pre1_new_sets.{json,md}`。
- 報告：`gpu_job/pre1/report/data1_report.json`（`gpu_job/` 已 gitignore）。欄名沿用 `changed_vs_dev2`，實際的對照組是 final2。
- 原始輸出：`gpu_job/pre1/out/`（含 `flow1_result.tgz`、`job.log`、`provenance.json`），watcher log 在 `gpu_job/pre1/watch.log`。

## 注意事項
1. ai_dev 的 p95 61.4 s 仍然超過 30 s 的 p95 工作上限，與 final2 相同。
2. 主機上留著這次的 `/home/ubuntu/pre1/out/`。下次在 `--pre1` 重跑之前，要先把它改名。
3. 沒有驗證的項目：
   - 三組新題的對錯（交給盲評）；
   - `pre1_report.py` 的 sibling、layout 字串測試（操作員會跑）；
   - 實際帳單金額。
