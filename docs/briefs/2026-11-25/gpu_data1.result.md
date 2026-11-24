# GPU 資料場 data1（Data-Fix-1 重新編碼＋開發題回歸）結果 2026-11-25

- 依據：`docs/briefs/2026-11-25/gpu_data1.plan.md` §七（dry-run → 開機 → 啟動）；操作員 2026-11-24 13:25 同意依需要開 GPU（跑完關機、確認 stopped、報時數）。
- 時窗：午夜後執行，deadline 05:30、cap 150 分，不跨 22:00。
- 範圍：只有開發題。上傳清單 9 檔，`upload check passed`（沒有 `/data/*-sealed` 路徑、沒有 gate2／gate3、沒有 sealed 成員）。
- 本文數字都是**機械計數**（真實 GPU 回覆的狀態、延遲、頁碼與字串命中），以及 `score_sel.judge` 的**程式評分**；對錯判決交兩位盲評。

## 版本與指令
- 啟動用 worktree `/data/tmp/dx/data1`，commit `e27354f`。六列 provenance 的 commit 都是 `e27354f`，`differs` 為空，環境是 `DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0`。
- 索引：六列的 chunks、lookup_v3、spec_v3、graph1、cases 都等於 `eval/flow1/data1_index.json`（報告 `index_equal_to_data1_index` 全為 true）。
- 指令：
  1. `FLOW1_REPO=/data/tmp/dx/data1 bash flow1s2_launch.sh --upd1 --gpu1 --data1 --dry-run 05:30 150` → `data1 dry run passed`。估時 507 題，需要 97 分；job 最晚 03:53 開始，主機最晚 03:43 開機。
  2. `aws ec2 start-instances` 第一次就成功，沒有遇到 InsufficientInstanceCapacity。接著開 SSM port forward（`AWS-StartPortForwardingSession`，22→127.0.0.1:2222），與 runbook 第 60 行相同。
  3. `FLOW1_REPO=/data/tmp/dx/data1 bash flow1s2_launch.sh --upd1 --gpu1 --data1 05:30 150` → `data1 launched`。
  4. `DEXRAG_MVP=3 python3 eval/flow1/data1_report.py`（預設 `--prev gpu_job/dev2/out --prev-commit dacc7ab`）。

## 主機與時數（台灣時間）
| 時間 | 事件 |
|---|---|
| 01:33:04 | `start-instances` 成功（pending）；01:33:25 進入 running |
| 01:33:34 | 透過通道 ssh 成功（NVIDIA L40S） |
| 01:34:41 | job 開始（session `20261124T173441-2400`），硬停設在 9000 s 後（04:04:41） |
| 01:38:01 | vLLM 就緒，開始跑第一列 dev |
| 02:24:17 | dev 列結束；向量快取 1,779,231,501 bytes |
| 02:54:53 | 六列跑完，exit 0（`DONE`）；job 自己關機 |
| 03:03:43 | watcher 查到 `stopped` |
| 03:04:11 | 再用 `aws ec2 describe-instances` 確認：`stopped`（User initiated） |

- 開機時數約 **1.51 小時**（01:33:04 到約 03:03:30）。以 US$3.25/h 估算約 **US$4.9**（估計值，不是帳單）。計畫估 1.5 h、US$5.0，與實際相符。
- SSM 通道已關，本機 2222 沒有在監聽。

## 編碼證據
- job.log：`Data-Fix-1: 1834 chunks, no vector cache: the first row encodes them all`。
- 第一列 `load_s` 90.24 s（含 1834 段重新編碼）；其他五列 17.96–18.04 s，讀的是快取。dev2 的數字是 89.6／約 17.8 s。

## 各列結果（機械計數）
六列合計 507 題，缺題 0、錯誤 0。全部題目的延遲中位數 7.0 s、p95 16.23 s（dev2：7.29／16.87）。

| 列 | 完成 | 狀態 answer／clarify／abstain | 中位 s | p95 s | dev2 的狀態 |
|---|---|---|---|---|---|
| dev150 | 150/150 | 120／14／16 | 6.51 | 11.07 | 121／14／15 |
| ai_dev | 48/48 | 39／0／9 | 7.65 | 62.44 | 39／1／8 |
| g3 | 30/30 | 27／2／1 | 8.07 | 11.68 | 27／2／1 |
| g4 | 30/30 | 30／0／0 | 9.30 | 16.23 | 29／0／1 |
| g5 | 21/21 | 17／4／0 | 8.10 | 16.92 | 17／4／0 |
| dev_proto | 78/78 | 70／6／2 | 7.00 | 14.88 | 71／5／2 |
| dev_neg | 40/40 | 13／17／10 | 4.70 | 18.05 | 11／17／12 |
| dev_overlap | 30/30 | 29／0／1 | 9.08 | 21.46 | 29／0／1 |
| dev_table（新） | 40/40 | 39／0／1 | 7.19 | 12.01 | — |
| dev_sel | 40/40 | 19／0／21 | 3.21 | 4.84 | 15／16／9 |
| Complete-1 | 6/6（`out/dev/complete1/q1a…q2c.json`） | — | — | — | 6/6 |

### hazard（答案鍵是反問、拒答或無資料，系統卻作答）
- dev150 CLARIFY 14 題：0 題作答。
- dev150 ABSTAIN 16 題：2 題標成作答，是 mvp3-271、mvp3-274，flow 都走 `business`（轉業務）。dev2 的 step2 報告同樣有 business 2 題。
- ai_dev no_data 8 題：0 題作答。

### dev_sel（`score_sel.judge` 程式評分）
- R1、R2、R4、FN、COND 都是 0。
- 判定：correct 20、handoff 20、partial 0。dev2 是 correct 16、handoff 23、partial 1。
- answered 17；40 題的 flow.next 都是 selection。
- ai_dev 選型題：可評 3 題，correct 2、handoff 1，R1 0。另有 **5 題無法評**：rd-027、028、029、030、031。原因都是回覆行的格式 `score_sel` 認不得（`unclassified reply line(s) naming a model`）。dev2 時只有 3 題無法評。

### dev_overlap（30 題）
| 答案出處 | 題數 | 作答 | 引用頁命中 gold | 命中陷阱頁 |
|---|---|---|---|---|
| 產品手冊 | 20 | 20 | 14 | 0 |
| 共用手冊的系列章 | 10 | 9 | 9 | 0 |

- 有作答、但引用頁沒有命中 gold 的 6 題：do-002、003、006、016、019、020。dev2 是 7 題，而且有 1 題（do-029）只命中陷阱頁。

### dev_table（新題組 40 題；只是字串檢查，不是判決）
| expected_gate | 題數 | 作答 | gold 頁命中 | 干擾頁命中 | 答案值出現在回覆 | 干擾值出現在回覆 |
|---|---|---|---|---|---|---|
| PASS | 37 | 36（拒答 1） | 30 | 27 | 29 | 3 |
| CLARIFY | 3 | 3 | 3 | 3 | 2 | 2 |

- 有作答、但回覆裡沒有答案值的 7 題：dt-008、009、022、023、025、029、035。
- 其中 dt-008 只出現干擾值。

### dev_proto／dev_neg（`gpu_job/data1/report/{dev_proto,dev_neg}/report.json`）
- **dev_proto**：
  - PASS 作答 63／67。未照預期的是 dp-042、050（反問）與 dp-026、062（拒答）。
  - CLARIFY 6 題全部作答。
  - ABSTAIN 5 題：反問 4、作答 1（dp-072）。
- **dev_neg**：
  - PASS 對照作答 5／10。
  - 應反問的 16 題：作答 8、反問 6、拒答 2。
  - 應拒答的 14 題：拒答 8、反問 6。
  - 作答的反例是 dn-001～007、dn-009。dn-002～dn-008 這次的 expected 有改過。

## 評審輸入（兩位盲評；沒有版本名稱）
| 內容 | 路徑 | 列數 |
|---|---|---|
| dev_table 全部（新題組） | `/data/Dexmart/rag/gpu_job/data1/judge_input/dev_table.jsonl` | 40 |
| 開發題（dev150、ai_dev、g3–g5）有變的 | `/data/Dexmart/rag/gpu_job/data1/judge_input/dev.changed.jsonl` | 95 |
| dev_proto 有變的 | `/data/Dexmart/rag/gpu_job/data1/judge_input/dev_proto.changed.jsonl` | 38（回覆變 35、答案鍵改 3） |
| dev_neg 有變的 | `/data/Dexmart/rag/gpu_job/data1/judge_input/dev_neg.changed.jsonl` | 13（回覆變 4、答案鍵改 8、題目改 1） |
| dev_overlap 有變的 | `/data/Dexmart/rag/gpu_job/data1/judge_input/dev_overlap.changed.jsonl` | 17（回覆變 16、答案鍵改 1） |
| dev_sel 有變的 | `/data/Dexmart/rag/gpu_job/data1/judge_input/dev_sel.changed.jsonl` | 25（回覆變 25） |
| 合計 | | **228** |

- 沒列在評審檔的題目：題目、答案鍵、回覆三者都與 dev2 相同，沿用既有判決。各列筆數：dev 184、dev_proto 40、dev_neg 27、dev_overlap 13、dev_sel 15。
- 缺題 0，沒有 `missing_ids`。
- 原始輸出在 `gpu_job/data1/out/<列>/matrix.jsonl`；報告在 `gpu_job/data1/report/data1_report.{json,md}`。`gpu_job/` 已 gitignore。

## 預期之外／注意事項
1. **dev_sel 的狀態分布大幅改變**：dev2 是 answer 15／clarify 16／abstain 9，這場變成 19／0／21。原本的反問全部變成拒答或作答。程式評分 correct 從 16 升到 20，R1–R4 仍為 0。原因可能是 Data-Fix-1 改了資料，這裡沒有分辨。25 則改變的回覆已送評。
2. **dev 開發題的回覆有 95 題文字改變**（dev2 對 S3b 場只有 6 題）。合理原因是 253 個 chunk id 改變、段落重新編碼，檢索到的內容不同。全部送評。
3. **ai_dev 無法評的選型題從 3 題增加到 5 題**（新增 rd-029、rd-031）。原因仍是回覆格式 `score_sel` 認不得；已列在報告的 `unscorable`，沒有丟掉。
4. **dev_proto 應反問的 6 題全部作答，與 dev2 相同。** 其中 dp-025、076、078 的答案鍵這次有改，已送評。
5. 主機上 sets 檔的目錄名稱是 `/home/ubuntu/data1/sealed/`。這是啟動器沿用的目錄名稱，裡面只有指向 engine 內開發題的 sets 檔，沒有封存題。上傳檢查已確認這一點。
6. 操作上的小事：關通道時 `pkill -f AWS-StartPortForwardingSession` 連同下指令的 shell 一起結束（exit 144），所以報告改成另外再跑一次。主機在這之前已確認 stopped，不影響結果。
7. ai_dev 的 p95 是 62.4 s（dev2 是 60.0 s），超過操作員的 p95 30 s 工作上限。這是少數長題拉高的，與 dev2 情況相同。
