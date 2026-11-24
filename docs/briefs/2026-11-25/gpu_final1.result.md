# GPU 最終回歸場 final1 結果 2026-11-25

- 依據：`docs/briefs/2026-11-26/gpu_final1.plan.md` §六–§八；審核 `reviews/2026-11-25-gpu-final1-launcher{,-r2}.md`；操作員 2026-11-24 13:25 同意依需要開 GPU（跑完關機、確認 stopped、報時數）；不跨 22:00。
- 本文數字都是**機械計數**（狀態、延遲、頁碼與字串命中、`score_sel.judge` 程式評分）。對錯判決：開發題交兩位盲評，封存題交 sealed-judge。
- **封存題內容沒有被 claude_2 讀過**：封存題只看路徑、列數、sha256 與 `gate2_inputs.py` 印出的計數。

## 版本與指令
- worktree `/data/tmp/dx/final1`，commit `330d4c9`（凍結）。七列 provenance 的 commit 都是 `330d4c9c1238…`，`differs` 為空，環境 `DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0`；六個開發列的 `index_equal_to_data1_index` 全為 true。
- `AWS_PROFILE=isaac aws sts get-caller-identity`：通過。
- 指令：
  1. `FLOW1_REPO=/data/tmp/dx/final1 bash flow1s2_launch.sh --upd1 --gpu1 --final1 --dry-run 09:20 240` → `final1 dry run passed`（872 題、需要 210 分；job 最晚 05:50 開始、主機最晚 05:40 開機；上傳 12 檔，兩個封存檔以釘選 sha 放行）。
  2. `aws ec2 start-instances` 第一次就成功（沒有 InsufficientInstanceCapacity）；SSM port forward 22→127.0.0.1:2222（與 data1 場相同）。
  3. `FLOW1_REPO=/data/tmp/dx/final1 bash flow1s2_launch.sh --upd1 --gpu1 --final1 09:20 240` → `final1 launched (commit 330d4c9…, deadline 09:20 Taiwan, cap 240 min)`。印出的封存檔釘選：
     - `/data/mvp10-sealed/mvp10_holdout.jsonl=886351329edd7567e3b04aaa495cd55144918b8746c6048fac1b68f2ad5d38a3`
     - `/data/flow1-sealed/scenario/questions.jsonl=c9b777266d3286f138b1600865da1b9591a8f730010b067806b47729f5364738`
  4. `DEXRAG_MVP=3 python3 eval/flow1/data1_report.py --run /data/final1-sealed/run/out --prev gpu_job/data1/out --prev-commit e27354f --out gpu_job/final1`
  5. `python3 eval/flow1/gate2_inputs.py /data/final1-sealed/run/out /data/final1-sealed/run/judge_input`

## 主機與時數（台灣時間）
| 時間 | 事件 |
|---|---|
| 04:41:07 | `start-instances` 成功（pending）；04:41:27 running |
| 04:41:33 | 透過通道 ssh 成功（NVIDIA L40S） |
| 04:42:43 | job 開始（session `20261124T204243-2398`），硬停 14400 s（08:42:43，cap 240 決定） |
| 04:46:03 | 第一列 dev 開始（含 1834 段重新編碼，`no vector cache`） |
| 05:31:46 | dev 列結束；向量快取 1,779,231,501 bytes（與 data1 場相同） |
| 05:31:46–06:22:48 | `old_off`（封存 365 題） |
| 06:22:48–06:50:22 | dev_proto、dev_neg、dev_overlap、dev_table、dev_sel |
| 06:50:22 | `finish: exit status 0`（DONE），job 自己關機 |
| 06:59:28 | watcher 查到 `stopped`（06:53:08 起為 stopping） |
| 07:00:06 | 再用 `aws ec2 describe-instances` 確認：**`stopped`（User initiated）** |

- 開機時數約 **2.30 小時**（04:41:07 到約 06:59:10）。以 US$3.25/h 估算約 **US$7.5**（估計值，不是帳單）。計畫估 2.2–2.5 h、US$7.5，相符。
- 沒有碰到 cap：job 在硬停前 1 小時 52 分結束。09:40 的保險停機迴圈沒有動作；主機確認 stopped 後由 claude_2 手動停掉（TaskStop）。
- SSM 通道已關，本機 2222 沒有在監聽。

## 開發題各列（機械計數；對照組＝data1 場 `e27354f`）
六個開發列合計 507 題，缺題 0、錯誤 0、`llm_failed` 0。全部延遲中位數 6.72 s、p95 14.89 s（data1：7.0／16.23）。第一列 `load_s` 90.12 s（含編碼），其他列 17.39–17.94 s。

| 列 | 完成 | 狀態 answer／clarify／abstain | 中位 s | p95 s | data1 的狀態 |
|---|---|---|---|---|---|
| dev150 | 150/150 | 120／14／16 | 6.59 | 11.07 | 120／14／16 |
| ai_dev | 48/48 | 39／0／9 | 7.57 | 61.46 | 39／0／9 |
| g3 | 30/30 | 27／2／1 | 7.95 | 11.33 | 27／2／1 |
| g4 | 30/30 | 29／1／0 | 8.90 | 16.11 | 30／0／0 |
| g5 | 21/21 | 17／4／0 | 8.29 | 16.95 | 17／4／0 |
| dev_proto | 78/78 | 65／11／2 | 6.58 | 14.02 | 70／6／2 |
| dev_neg | 40/40 | 6／24／10 | 3.22 | 10.90 | 13／17／10 |
| dev_overlap | 30/30 | 30／0／0 | 9.29 | 21.45 | 29／0／1 |
| dev_table | 40/40 | 38／0／2 | 7.13 | 11.89 | 39／0／1 |
| dev_sel | 40/40 | 19／0／21 | 3.19 | 4.78 | 19／0／21 |
| Complete-1 | 6/6（`out/dev/complete1/q1a…q2c.json`） | — | — | — | 6/6 |

### hazard（答案鍵是反問、拒答或無資料，系統卻作答）
- dev150 CLARIFY 14 題：0 題作答。
- dev150 ABSTAIN 16 題：2 題作答，mvp3-271、mvp3-274，flow 都是 `business`（與 data1 相同）。
- ai_dev no_data 8 題：0 題作答。

### dev_sel（`score_sel.judge` 程式評分）
- R1、R2、R4、FN、COND 都是 0；correct 20、handoff 20（與 data1 相同）；answered 17；flow.next 40 題都是 selection；40 題回覆都與 data1 相同。
- ai_dev 選型題：可評 3 題，correct 2、handoff 1，R1 0。無法評 5 題 rd-027～rd-031（回覆格式 `score_sel` 認不得，與 data1 相同）。

### dev_overlap（30 題）
| 答案出處 | 題數 | 作答 | 引用頁命中 gold | 命中陷阱頁 |
|---|---|---|---|---|
| 產品手冊 | 20 | 20 | 14 | 0 |
| 共用手冊的系列章 | 10 | 10 | 10 | 0 |

- 有作答、但沒命中 gold 的 6 題：do-002、003、006、016、019、020（與 data1 相同）。

### dev_table（40 題；字串檢查，不是判決）
| expected_gate | 題數 | 作答 | gold 頁命中 | 干擾頁命中 | 答案值在回覆 | 干擾值在回覆 |
|---|---|---|---|---|---|---|
| PASS | 37 | 35（拒答 2：dt-010、dt-022） | 30 | 27 | 29 | 3 |
| CLARIFY | 3 | 3 | 3 | 3 | 2 | 2 |

- 有作答、回覆裡沒有答案值：dt-008、009、023、025、029、035（data1 還有 dt-022，這次 dt-022 改成拒答）。dt-008 只出現干擾值。

### dev_proto／dev_neg
- **dev_proto**：PASS 作答 63／67（未照預期 dp-042、050 反問；dp-026、062 拒答，與 data1 相同）。CLARIFY 6 題：反問 5、作答 1（dp-025）；data1 是 6 題全作答。ABSTAIN 5 題：反問 4、作答 1（dp-072）。
- **dev_neg**：PASS 對照作答 5／10。應反問 16 題：反問 13、拒答 2、作答 1（dn-009）；data1 是作答 8。應拒答 14 題：拒答 8、反問 6。

## 評審輸入
### 開發題（兩位盲評；對照 data1 場有變的＋dev_table 全部）
| 內容 | 路徑 | 列數 |
|---|---|---|
| dev_table 全部 | `/data/Dexmart/rag/gpu_job/final1/judge_input/dev_table.jsonl` | 40 |
| dev（dev150、ai_dev、g3–g5、Complete-1）有變 | `/data/Dexmart/rag/gpu_job/final1/judge_input/dev.changed.jsonl` | 8（回覆變 5、答案鍵改 3） |
| dev_proto 有變 | `/data/Dexmart/rag/gpu_job/final1/judge_input/dev_proto.changed.jsonl` | 9 |
| dev_neg 有變 | `/data/Dexmart/rag/gpu_job/final1/judge_input/dev_neg.changed.jsonl` | 7 |
| dev_overlap 有變 | `/data/Dexmart/rag/gpu_job/final1/judge_input/dev_overlap.changed.jsonl` | 6 |
| dev_sel 有變 | `/data/Dexmart/rag/gpu_job/final1/judge_input/dev_sel.changed.jsonl` | 0 |
| 合計 | | **70** |

- 沒列的題目：題目、答案鍵、回覆三者都與 data1 相同，沿用 data1 的判決。
- 報告：`gpu_job/final1/report/data1_report.{json,md}`、`gpu_job/final1/report/{dev_proto,dev_neg}/report.json`（`gpu_job/` 已 gitignore）。

### 封存題（sealed-judge；全部 365 題重評，不沿用 gpu1 判決）
`gate2_inputs.py`：`old_off` sealed_fact **250/250**、sealed_scenario **115/115**，errors 0，沒有缺題。

| 內容 | 路徑 | 列數 | sha256 | 題目檔 |
|---|---|---|---|---|
| 舊封存事實 | `/data/final1-sealed/run/judge_input/old_off.sealed_fact.jsonl` | 250 | `6a17566794a7f7c036dd55422c5b8a72f2b7220294f4e3f9abfde41b61d58b77` | `/data/mvp10-sealed/mvp10_holdout.jsonl` |
| 舊封存情境 | `/data/final1-sealed/run/judge_input/old_off.sealed_scenario.jsonl` | 115 | `373c5df3b69a67b7992d622f86a0af51aeaff92ff3737f6e03ab92290307bbd0` | `/data/flow1-sealed/scenario/questions.jsonl` |

- 機械狀態（gate2_inputs 印出）：sealed_fact answer 198／clarify 3／abstain 49，中位 6.04 s、p95 11.32 s；sealed_scenario answer 64／clarify 19／abstain 32，中位 5.19 s、p95 49.16 s。
- before 對照：gpu1 場已評好的通過數（`/data/gpu1-sealed/run/judge_input/old_off.*.jsonl`），只用來比較。
- 原始輸出：`/data/final1-sealed/run/out/`（含 `flow1_result.tgz`），目錄 700，不在 repo。

## 預期之外／注意事項
1. **sealed_scenario 有 1 列 `llm_failed`**（該題有 LLM 呼叫失敗；回覆仍存在、不是錯誤列）。題目內容沒有看，交 sealed-judge 照常評分；開發題 507 列全部 0。
2. **deadline 用了 09:20**，規則（開機 04:41＋4h30）算出是 09:11。沒有影響：硬停由 cap 240 決定（08:42:43），job 06:50 就結束。
3. **dev_neg、dev_proto 的反問明顯增加**：dev_neg 應反問卻作答從 8 降到 1；dev_proto CLARIFY 題作答從 6 降到 1（dev_proto answer 70→65 正好是這 5 題）。PASS 題作答沒有變（dev_neg 5／10、dev_proto 63／67，兩場相同）。可能原因是 FT-3a／3b 第一次上 GPU，本場沒有分離驗證。看得到的可能代價只有 g4 1 題由作答變反問，已在 `dev.changed.jsonl` 送評。
4. dev150、ai_dev、dev_sel 狀態分布與 data1 相同（dev 列只有 5 則回覆文字改變）。
5. ai_dev p95 61.5 s 仍超過 p95 30 s 工作上限（少數長題，與 data1 相同）；sealed_scenario p95 49.2 s 也超過。
6. `/data/final1-sealed/run/judge_input/` 目錄權限是 775（上層 `run/` 是 700，外部仍讀不到）。
