# GPU 最終回歸重跑 final2 結果 2026-11-25

- 目的：與 final1 同內容、同啟動模式（`--upd1 --gpu1 --final1`），只換成 commit `b2cbef5`（含已審核的 check 修正 `f87460b`，`mvp4.py`；審核 `reviews/2026-11-25-CheckAC{,-r2}.md`）。
- 依據：`docs/briefs/2026-11-26/gpu_final1.plan.md` §六–§八、`docs/briefs/2026-11-25/gpu_final1.result.md`；操作員 2026-11-24 同意依需要開 GPU（跑完關機、確認 stopped、報時數），21:30 前停機。
- 本文數字都是**機械計數**，不是判決。開發題交兩位盲評，封存題交 sealed-judge。
- **封存題內容沒有被 claude_2 讀過**：只看路徑、列數、sha256、`gate2_inputs.py` 的計數，以及 drop reason 的總次數（reason 冒號後的缺少數字沒有印出）。

## 開跑前
1. **保存 final1 結果**：`mv /data/final1-sealed/run /data/final1-sealed/run_final1_330d4c9`（含 `grades/`、`grades_B/`、`judge_input/`、`out/`、`watch.log`，未刪任何檔）。啟動器以 `mkdir -p` 建立全新的 `/data/final1-sealed/run`（700）。
2. **worktree**：`/data/tmp/dx/final1` 改為 detached `b2cbef5`；`index_mvp3`、`index` 兩個 symlink 保留（指向主 repo）。
3. **index proof：沒有變，沿用已追蹤的 `eval/flow1/data1_index.json`，沒有重建**。判斷方式是靜態分析：
   - `git diff --stat 330d4c9 b2cbef5`：程式只改了 `mvp4.py`（另有 `test_mvp4.py`、`eval/final1_diag/`、文件、審核）。index 的輸入（`corpus_v3/`、`corpus.json`、`eval/reason1/`、`eval/graph1/`、`eval/flow1/`）diff 都是空的。
   - `mvp4.py` 改了 `check()`，新增 `plural_key`、`section_numbers`、`in_section`、`HEADING_HEX_RX`。`has()` 逐字相同。
   - builders（`corpus_v3/build.py`、`ingest.py`、`lookup_v3.py`、`spec_v3.py`、`cases.py`、`graph1.py`、`graph_r.py`、`graph_r2.py`）對 mvp4 只用 `mvp4.has`（`lookup_v3.py` 只是在註解提到 mvp4）。用到 reason 的只有 `reason.resolve_products`，它不會呼叫 `check`。`mvp4.check` 只出現在執行期的回答路徑：`reason.reasoning` 與 `reason._case_check`。
   - 跑完後的證據：報告 `provenance.rows` 裡六個開發列的 `index_equal_to_data1_index` 全部是 true（chunks、cases、graph1、lookup_v3、spec_v3 共 5 個檔）。主機在解壓階段沒有拒絕，job 也記到 1834 段。
4. **dry-run**（08:07，`b2cbef5`，deadline 12:42、cap 240）→ `final1 dry run passed`。結果：872 題、需要 210 分，上傳 12 檔，兩個封存檔以釘選的 sha 放行，`engine files equal the packed commit`。
5. **主機上的舊輸出（新發現的注意事項）**：主機 `/home/ubuntu/final1/out` 還留著 final1（`330d4c9`）的列。`matrix.py verify` 會因 `engine_sha256` 不同而拒絕，接著主機就關機，等於白開一次。所以開機後、啟動前先用 ssh 改名：`mv out out_final1_330d4c9`（保留，沒有刪）。之後的重跑都要做這一步。

## 版本與指令
- commit `b2cbef510707af53a4efdd981997b1dc0ab460ca`。七列 provenance 的 commit 都是它，`differs` 都是空的，環境 `DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0`。
- 啟動：`FLOW1_REPO=/data/tmp/dx/final1 bash flow1s2_launch.sh --upd1 --gpu1 --final1 12:37 240`。
  - deadline 用規則值：開機 08:07:58＋4 小時 30 分＝12:37。dry-run 用的 12:42 是開機前的預估。
  - 啟動輸出：`final1 launched (commit b2cbef5…, deadline 12:37 Taiwan, cap 240 min)`。
- 報告：`DEXRAG_MVP=3 python3 eval/flow1/data1_report.py --run /data/final1-sealed/run/out --prev /data/final1-sealed/run_final1_330d4c9/out --prev-commit 330d4c9 --out gpu_job/final2`。
  - `data1_report.py` 的 `ROWS` 只有六個開發列，不讀 `old_off`。
- 封存題輸入：`python3 eval/flow1/gate2_inputs.py /data/final1-sealed/run/out /data/final1-sealed/run/judge_input`。

## 主機與時數（台灣時間）
| 時間 | 事件 |
|---|---|
| 08:07:58 | `start-instances` 第一次就成功（沒有 InsufficientInstanceCapacity）；08:08:04 running |
| 08:08:04 | 第一次 SSM 通道失敗（`TargetNotConnected`，agent 還沒上線）。08:08:22 SSM Online 之後重開，22→127.0.0.1:2222 |
| 08:09:47 | job 開始（session `20261125T000947-2508`），硬停 14400 s，由 cap 240 決定（12:09:47）。1834 段，沒有向量快取 |
| 08:15:46–08:58:00 | dev 列（含重新編碼）。向量快取 1,779,231,501 bytes，與 final1 相同 |
| 08:58:27–09:49:05 | `old_off`（封存 365 題） |
| 09:49:31–10:16:27 | dev_proto、dev_neg、dev_overlap、dev_table、dev_sel |
| 10:16:38 | `finish: exit status 0`（DONE），job 自己關機；10:17:30 watcher 取回 DONE |
| 10:19:41 | stopping |
| 10:25:21 | `aws ec2 describe-instances`：**`stopped`（User initiated）**（watcher 在 10:25:34 也記到 stopped） |

- 開機時數約 **2.29 小時**（08:07:58 到約 10:25:20）。以 US$3.25/h 估算約 **US$7.4**（估計值，不是帳單）。
- 沒有碰到 cap，job 在硬停前 1 小時 53 分結束。12:57 的保險停機檢查沒有觸發（主機已經 stopped）。
- SSM 通道已關（TaskStop），本機 2222 沒有在監聽。

## 開發題各列（機械計數；對照組是 final1 `330d4c9`）
六個開發列合計 507 題，缺題 0、錯誤 0、`llm_failed` 0。全部延遲中位數 6.66 s、p95 14.90 s（final1 是 6.72／14.89）。第一列 `load_s` 89.52 s（含編碼）。

| 列 | 完成 | 狀態 answer／clarify／abstain | 中位 s | p95 s | final1 的狀態 |
|---|---|---|---|---|---|
| dev150 | 150/150 | 120／14／16 | 6.54 | 11.01 | 120／14／16 |
| ai_dev | 48/48 | 39／0／9 | 7.65 | 61.98 | 39／0／9 |
| g3 | 30/30 | 27／2／1 | 7.94 | 11.41 | 27／2／1 |
| g4 | 30/30 | 29／1／0 | 8.93 | 16.02 | 29／1／0 |
| g5 | 21/21 | 17／4／0 | 8.30 | 17.06 | 17／4／0 |
| dev_proto | 78/78 | 65／11／2 | 6.57 | 14.06 | 65／11／2 |
| dev_neg | 40/40 | 6／24／10 | 3.22 | 10.99 | 6／24／10 |
| dev_overlap | 30/30 | 30／0／0 | 9.24 | 21.49 | 30／0／0 |
| dev_table | 40/40 | **39**／0／**1** | 7.06 | 11.85 | 38／0／2 |
| dev_sel | 40/40 | 19／0／21 | 3.18 | 4.79 | 19／0／21 |
| Complete-1 | 6/6（`out/dev/complete1/q1a…q2c.json`） | — | — | — | 6/6 |

- 與 final1 不同的地方：
  - **dt-022 由拒答變成作答**。這是診斷文件預測修法 A 會救回的題目，對錯交盲評。dt-010 仍然拒答。
  - dev 列有 2 則回覆文字改變（g4d-018、rd-005），狀態沒有變。
  - 其他列（dev_proto、dev_neg、dev_overlap、dev_sel）回覆全部相同。
- hazard：dev150 CLARIFY 14 題，作答 0；ABSTAIN 16 題，作答 2（mvp3-271、mvp3-274，flow `business`，與 final1 相同）；ai_dev no_data 8 題，作答 0。

### 「numbers not in quote」被丟次數
定義與 `eval/final1_diag/count.py` 相同：`fact.trace.dropped` 的 reason 取冒號之前的部分，逐筆計數。

| 集 | final1（330d4c9） | final2（b2cbef5） |
|---|---|---|
| dev（279） | 3 | 3 |
| dev_neg（40） | 2 | 2 |
| dev_overlap（30） | 4 | 4 |
| dev_proto（78） | 4 | 4 |
| dev_sel（40） | 0 | 0 |
| dev_table（40） | 2 | **0** |
| old_off（封存 365，只列總數） | 12 | **11** |

- final1 的開發題數字與 `final1_drop_diag.md` 第 2 節完全相同。
- final1 的 old_off 依上面的定義是 **12**，不是診斷文件轉述的「10」。那個「10」的計數方式不明，可能是以題數計或只算其中一組。本文兩輪都用同一個定義計數。

## 評審輸入
### 開發題（兩位盲評；對照 final1 有變的題，加上 dev_table 全部）
| 內容 | 路徑 | 列數 |
|---|---|---|
| dev_table 全部 | `/data/Dexmart/rag/gpu_job/final2/judge_input/dev_table.jsonl` | 40 |
| dev（dev150、ai_dev、g3–g5、Complete-1）有變 | `/data/Dexmart/rag/gpu_job/final2/judge_input/dev.changed.jsonl` | 2（g4d-018、rd-005，都是回覆改變） |
| dev_proto、dev_neg、dev_overlap、dev_sel 有變 | `gpu_job/final2/judge_input/{dev_proto,dev_neg,dev_overlap,dev_sel}.changed.jsonl` | 各 0 |
| 合計 | | **42** |

- 報告：`gpu_job/final2/report/data1_report.{json,md}`（`gpu_job/` 已 gitignore）。報告欄名沿用 `changed_vs_dev2`，實際的對照組是 final1。

### 封存題（sealed-judge；365 題全部重評，不沿用 final1 或 gpu1 的判決）
`gate2_inputs.py`：`old_off` sealed_fact **250/250**、sealed_scenario **115/115**，errors 0，沒有缺題。

| 內容 | 路徑 | 列數 | sha256 | 題目檔 |
|---|---|---|---|---|
| 舊封存事實 | `/data/final1-sealed/run/judge_input/old_off.sealed_fact.jsonl` | 250 | `34a8eac388a35235235580c8334fac5bbf691a69151ea73e95d7f68f84568742` | `/data/mvp10-sealed/mvp10_holdout.jsonl` |
| 舊封存情境 | `/data/final1-sealed/run/judge_input/old_off.sealed_scenario.jsonl` | 115 | `2a07967b36105356c5aa77f973abb9b4b00e7020f3200049e10c0060be438d2b` | `/data/flow1-sealed/scenario/questions.jsonl` |

- 機械狀態：
  - sealed_fact：answer 199／clarify 3／abstain 48（final1 是 198／3／49），中位 6.04 s、p95 11.42 s。
  - sealed_scenario：answer 64／clarify 19／abstain 32（與 final1 相同），中位 5.16 s、p95 51.91 s。
- before 對照：final1 已評好的結果在 `/data/final1-sealed/run_final1_330d4c9/`（`grades/`、`grades_B/`、`judge_input/`），只用來比較。
- 原始輸出：`/data/final1-sealed/run/out/`（含 `flow1_result.tgz`），目錄 700，不在 repo 內。

## 注意事項
1. sealed_scenario 仍有 1 列 `llm_failed`（與 final1 相同；回覆存在，不是錯誤列），照常交 sealed-judge 評分。開發題 507 列都是 0。
2. ai_dev p95 62.0 s、sealed_scenario p95 51.9 s 仍然超過 30 s 的 p95 工作上限（與 final1 相同）。
3. `/data/final1-sealed/run/judge_input/` 目錄權限是 775，與 final1 相同。上層 `run/` 是 700，外部讀不到。
4. 主機上留著 `/home/ubuntu/final1/out_final1_330d4c9`（final1 的舊輸出）與這次的 `out/`。下次重跑前，要先把 `out/` 改名。
