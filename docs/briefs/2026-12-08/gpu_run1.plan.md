# GPU 第 1 場（run1）計畫 2026-12-08

- 狀態：**準備完成，未啟動**。沒有執行任何會開機或改動主機的 `aws` 指令，也沒有 ssh 到主機。
- 依據：
  - `docs/PLAN-2026-12-08-golive.md`「GPU 第 1 場」；
  - `docs/briefs/2026-12-08/spec_s1_gate.md` §GPU 量法；
  - `docs/briefs/2026-12-08/s2_measure_first.md`（master）；
  - 操作員 2026-11-24：依需要開 GPU，跑完自己關機、確認 stopped、回報時數。
- 啟動 commit：**`fd1ab71`**（分支 `s1-gate`；`bd39357` 加上審核後的一行修正：重開 vLLM 前等舊的 process group 結束）。
  - 產品程式與 `ddb36d1` 相同。`git diff ddb36d1 fd1ab71` 只動了：
    - 啟動與量測：`flow1s2_launch.sh`、`gpu_flow1.sh`、`eval/flow1/`；
    - 題組：`eval/sibling2/`（從 master `7b74b35` 複製，第二讀之後的版本）。
  - 打包時印出 `engine files listed: 135`、`engine files equal the packed commit`。
- 啟動器：`flow1s2_launch.sh --upd1 --gpu1 --run1`（新模式）。
  - 沿用 `--pre1` 的全部檢查。
  - 舊模式（`--pre1`、`--data1`、`--final1` 等）行為不變，原有測試全過。
- 啟動用 worktree：`/data/tmp/dx/run1`，detached 在 `fd1ab71`；`index_mvp3`、`index` 是指向主 repo 的 symlink。

## 一、內容（全部思考關，只有開發題，沒有任何封存檔）

| 順序 | 列 | 開關 | 題組 | 題數 | 目的 |
|---|---|---|---|---|---|
| R1 | `dev`、`dev_sibling`、`dev_unstated`、`dev_layout`、`dev_proto`、`dev_neg`、`dev_overlap`、`dev_table`、`dev_sel`（與 pre1 同名同序） | `DEXRAG_S1=1`；模型與 48 GB 設定同 pre1 | 與 pre1 相同的 599 題 | 599 | S1 對 pre1 的量測；dev_sel、ai_dev 不退步 |
| R2 | `sib2_off` | S1 關，同設定 | `eval/sibling2/dev_sibling2.jsonl` | 24 | S2 基準（dev_sibling 42 題的基準直接用 pre1 的回覆） |
| R3 | `cpu_ret_t32` | S1 關；32 GB 卡 | dev150＋dev_table | 190 | S3：32 GB 主機品質是否不變 |
| R4 | `cpu_ret_t24` | S1 關；24 GB 卡 | dev150＋dev_table | 190 | S3：24 GB 主機品質是否不變 |

- 合計 1003 題次。
- 第一列（R1 的 `dev`）負責在主機上重新編碼全部段落，並寫下向量快取。R3、R4 讀這份快取。
- 時間不夠時的刪減順序：先刪 R4，再刪 R3。
  - 主機上，tier 列要剩下至少 `FLOW1_TIER_NEED_MIN`（48 分）才會開始；不夠就記「not started」，job 照常收尾關機。
- 封存題：上傳清單經 `upload_check.py` 檢查，沒有 `/data/*-sealed` 路徑，沒有 gate2／gate3，壓縮檔裡也沒有名稱像封存題的成員。
  - `--run1` 加上 `--sealed`、`--gate2` 或 `TRUTH1_SEALED`，都在連線前拒絕（rc 2）。

### R3、R4 和原本寫法的差別（要 PM 知道）

**原本的寫法：** 「檢索模型全部放 CPU」。

**這次沒有照原寫法跑，原因是重排模型在 CPU 上太慢（估計）：**
- 重排模型是 `mxbai-rerank-large-v2`，1.54B 參數，bf16，每題要打 50 對。
- 段落平均 904 字，每對約 600 tokens，每題約 3 萬 tokens。以每 token 約 3.1 GFLOP 計，每題約 93 TFLOP。
- 本機 CPU（i5-12450H）實測：
  - fp32 矩陣乘法 161 GFLOP/s：每題約 9–10 分鐘；
  - bf16 只有 1.2 GFLOP/s（沒有硬體支援）：每題要好幾小時。
- 主機是 8 vCPU，數量級相同。R3 加 R4 共 380 題，照原寫法要 30 小時以上。
- 這是推論，不是主機實測；沒有在主機上試跑 CPU 重排。

**實際做法：**

| 列 | bge-m3（dense＋colbert） | 重排模型 | vLLM 額度 | 代表的主機 |
|---|---|---|---|---|
| R3 `t32rr` | CPU（fp32） | 卡上，計入 32 GB | 32 GB − 0.5（driver）− 7.0（重排模型常駐＋尖峰＋它的 CUDA context）＝ **22.3 GiB** | 一張 32 GB 卡，放 LLM＋重排 |
| R4 `t24` | CPU（fp32） | 卡上，但不計入 24 GB | 24 GB − 0.5 ＝ **21.85 GiB** | 一張 24 GB 卡只放 LLM，重排模型要另一個裝置 |

- vLLM 的其他設定不變：`--max-model-len 24576 --max-num-seqs 8`，同一個模型 `qwen3.6-27b-int4`。只改 `--gpu-memory-utilization`。
- 27B int4 權重約 16.7 GiB。兩列額度都放得下權重；放不放得下 24576 長度的 KV 快取，由 vLLM 啟動時判斷。
- 額度載不進去時，記為「did not load」：寫在 `out/<列>/tier.json`，附 vLLM log 最後 40 行，job 繼續下一列。
- 24 GB 卡如果連重排模型也要放：額度只剩 14.85 GiB，小於權重，**不用跑就知道放不下**（`test_job.py` 有這個算式的測試）。
- `RR_CARD_GIB = 7.0` 是推估：bf16 權重 2.9 GiB；DEMO 預演（2026-11-04）記錄重排時再多約 2.3–3 GiB；context 0.5 GiB。沒有在主機上量過。
- PM 若仍要「全部放 CPU」：現有開關是 `FLOW1_RR_DEVICE=cpu`（`matrix.py build_engine`）。但 tier 列目前固定 `FLOW1_RR_DEVICE=cuda`，要改 `gpu_flow1.sh` 一行；照上面的估計會被時間刪掉，所以不建議。

### 為 CPU 檢索加的程式（只在 `eval/flow1/matrix.py`，產品程式沒改）

- `FLOW1_ENC_DEVICE`、`FLOW1_RR_DEVICE` 兩個都沒設時：照舊建立 `DemoEngine(device="cuda")`。R1、R2 都是這樣。
- 有設時（R3、R4）：
  - 重排模型在 `matrix.py` 裡建好再傳進去。這樣 `DemoEngine` 在 CPU 分支「載不到就改用存好的分數」這條退路用不到；
  - 向量快取不存在、或沒載入，就拒絕（不會退回存好的向量）；
  - CPU 上把 colbert 向量和題目向量轉成 float32（fp16 在 CPU 沒有快速路徑）；
  - `provenance.json` 記錄 `retrieval`：兩個裝置、快取已載入、dtype、torch 執行緒數。
- 測試：`TestRun1Engine`（兩個開關沒設時照舊、CPU 時用這裡建的重排模型並轉 float32、三種退路都拒絕、額度算式）。

## 二、沿用 `--pre1` 的安全機制

- 開機前跑 dry-run：用估時加 10 分鐘的開機時間核對 deadline，並印出 job 最晚開始時間與主機最晚開機時間。
  - `--run1` 會印兩組時間：四列全跑一組，只跑 R1＋R2 一組。
- 便宜的本機檢查（deadline、cap、時間不夠）在任何連線之前就拒絕。
  - 啟動只要求 R1＋R2 的估時放得下（156 分）。
- 之後任何拒絕都會關主機（ssh `sudo shutdown -h now`，並印出 stop-instances 指令）。
  - 唯一例外是主機上已有 job 持有 lock（exit 3）：那個 job 會自己關機。
- 主機上解壓、index 或 commit 核對失敗時，主機自己關機（exit 4）。
- index 必須等於 `eval/flow1/data1_index.json`，這個 proof 必須是 HEAD 追蹤的檔；主機上再用 `sha256sum -c` 核對一次。
  - 第一列重新編碼；向量快取若已存在就拒絕。
- scp 前再核對一次上傳清單與估時。主機上的 job 若硬停時間短於 R1＋R2 估時，就拒絕並關機（`FLOW1_NEED_MIN`）。
- 十組題檔（九組 pre1 加 dev_sibling2）都必須是 HEAD 追蹤、而且沒有改動。
- 主機目錄是新的 `/home/ubuntu/run1`，沒有舊的 `out/`。
- vLLM 重開時，先送 TERM、等 10 秒、再送 KILL 給上一個 vLLM 的整個 process group。job 結束時（成功、錯誤、拒絕或到時）一律收尾、打包、寫 DONE、關機。

## 三、時間與費用（US$3.25/h，都是估計值，不是帳單）

| 依據 | 值 |
|---|---|
| 啟動器估時（保守） | R1＋R2 623 題 → 156 分；R3、R4 各 48 分（重開 vLLM 與載入 10 分＋每題 12 秒）；合計 **252 分** |
| 實測推估 | pre1 599 題 job 89 分。R1 有 35 題會走 S1 路徑（pre1 的 gate 是 product_off 18、multi_product 12、weak_evidence 5），每題約多 25 秒，約多 15 分 → R1 約 105 分。R2 約 4 分。R3、R4 各約 37 分。job 約 **3.0 h**；加上開機與通道 10 分、收尾與停機約 8 分，開機時數約 **3.4 h、約 US$11** |
| 上限 | cap 270 分＋開機與收尾約 20 分 → 最多約 4.8 h、約 US$15.7 |

- deadline `21:00`、cap `270`：
  - **四列全跑**：job 最晚 **16:48** 開始，主機最晚 **16:38** 開機；
  - **只跑 R1＋R2**（R4、R3 被刪）：job 最晚 18:24 開始，主機最晚 **18:14** 開機。
- 主機在 21:30 前一定停：job 的硬停時間是 cap 和 21:00 兩者較早的那個；收尾最多 150 秒，然後關機。
- 越早開越好。例如 15:40 開機，約 18:50 跑完並自己關機。

## 四、會上傳到主機的東西（dry-run 實際列出的 14 個檔）

| 檔 | 內容 |
|---|---|
| `flow1_job.tgz` | `gpu_flow1.sh`、`eval/flow1/matrix.py`、controller 與提示詞、dev150／ai_dev／g3–g5 題檔、Complete-1 六句、manifest |
| `engine.tgz` | `git archive fd1ab71`（引擎程式、`corpus_v3` 的手冊文字、開發題檔） |
| `upd1_index.tgz`、`data1_index.sha256` | index（`index_mvp3` 段落、`index/*.json[l]`）與它的 sha256 清單 |
| `sets/*.json` 10 個 | 每列的題組路徑（指向主機 `engine/eval/...`），只有路徑，沒有題目 |

- 手冊上傳依操作員 2026-10-26 的決定（可以傳，用完刪除）。

## 五、指令順序（PM 執行）

```bash
# 0. 準備 worktree（若不在）
git -C /data/tmp/dx/s1-gate worktree add --detach /data/tmp/dx/run1 fd1ab71   # 已建好
ln -s /data/Dexmart/rag/index_mvp3 /data/tmp/dx/run1/index_mvp3; ln -s /data/Dexmart/rag/index /data/tmp/dx/run1/index
git -C /data/tmp/dx/run1 log --oneline -1          # 應為 fd1ab71
AWS_PROFILE=isaac aws sts get-caller-identity       # AWS 登入沒過期（過期要操作員 aws sso login）
# 1. 開機前：本機全部檢查＋時間（最後一行應為 "run1 dry run passed"）
FLOW1_REPO=/data/tmp/dx/run1 bash /data/tmp/dx/run1/flow1s2_launch.sh --upd1 --gpu1 --run1 --dry-run 21:00 270
# 2. 開機（InsufficientInstanceCapacity 時每 60 秒重試）並等 running
AWS_PROFILE=isaac aws ec2 start-instances --instance-ids i-0c69a8517c63b94f1 --region ap-northeast-1
AWS_PROFILE=isaac aws ec2 wait instance-running --instance-ids i-0c69a8517c63b94f1 --region ap-northeast-1
# 3. SSM port forwarding（另一個終端機，整場開著；docs/GPU-RUNBOOK.md 第 4 步）
aws ssm start-session --target i-0c69a8517c63b94f1 --profile isaac --region ap-northeast-1 \
  --document-name AWS-StartPortForwardingSession --parameters 'portNumber=22,localPortNumber=2222'
# 4. 啟動（被拒時會自動關主機並印出 stop-instances 指令；只有 "a job is running" 不關）
FLOW1_REPO=/data/tmp/dx/run1 bash /data/tmp/dx/run1/flow1s2_launch.sh --upd1 --gpu1 --run1 21:00 270
```

- 成功時最後一行是：`run1 launched (commit fd1ab71…, deadline 21:00 Taiwan, cap 270 min); watcher log: /data/Dexmart/rag/gpu_job/run1/watch.log`。
- watcher 每 60 秒取回一次，放到 `/data/Dexmart/rag/gpu_job/run1/out/`（已 gitignore）。DONE 之後會一直回報，直到主機 `stopped`。本機要開到跑完。

## 六、停機與確認

1. job 跑完會自己關機。watcher log 最後應記到 `stopped`。
2. PM 再確認一次：
   ```bash
   AWS_PROFILE=isaac aws ec2 describe-instances --instance-ids i-0c69a8517c63b94f1 --region ap-northeast-1 \
     --query 'Reservations[0].Instances[0].[State.Name,StateTransitionReason,LaunchTime]' --output text
   ```
   應為 `stopped`。開機時數＝LaunchTime 到 watcher 記到 stopped 的時間，寫進 TASKS。
3. 21:30 還沒 stopped：`AWS_PROFILE=isaac aws ec2 stop-instances --instance-ids i-0c69a8517c63b94f1 --region ap-northeast-1`，再確認一次。
4. 關掉 SSM 通道；`ss -ltn | grep 2222` 應沒有輸出。

## 七、跑完之後（本機，不需 GPU）

```bash
cd /data/tmp/dx/run1
python3 eval/flow1/run1_report.py --run /data/Dexmart/rag/gpu_job/run1/out \
  --pre /data/Dexmart/rag/gpu_job/pre1/out --out /data/Dexmart/rag/gpu_job/run1
```

輸出 `gpu_job/run1/report/run1_report.{json,md}` 與 `gpu_job/run1/judge_input/`，內容：

- 每組題對 pre1：
  - 回覆文字相同的題（沿用 pre1 判決）、不同的題（送盲評）、missing 的題（不沿用判決，另列）；
  - 兩邊的狀態計數。
- S1 閘門：各列 `trace.gate` 計數，R1 的 `s1_*` 合計。
- 開關核對（`switch_check`）：
  - R1 每列 provenance 有 `DEXRAG_S1=1`；
  - R2–R4 沒有，而且 `s1_*` 是 0；
  - R1 合計 `s1_*` 大於 0。
- 每列延遲 p50／p95：`wall_s`，以及回覆裡的 `retrieval_s`、`llm_s`。
- R3、R4：
  - `tier.json`（是否載入、額度）；
  - provenance 的 `retrieval`（兩個裝置、快取已載入）；
  - 對 pre1 的有變／沒變題號。
- 盲評輸入：
  - R1 各列、R3、R4：回覆和 pre1 不同的題，`<列>.changed.jsonl`；
  - R2：24 題全部，`sib2_off.jsonl`；
  - 題目列不含 `notes`，也不含場次或列名。
- 對錯判決交兩位盲評。S1 的採用條件見 `spec_s1_gate.md`。S2 的判讀規則見 `s2_measure_first.md`；dev_sibling 42 題用 pre1 的回覆。

## 八、離線驗證（2026-12-08，本機，沒有 GPU）

| 項目 | 結果 |
|---|---|
| `eval/flow1` unittest | **135 passed**（原 124＋新 11：job 4、啟動器 3、引擎 3、報告 1） |
| 報告冒煙測試（pre1 的輸出當 run1，對 pre1） | R1 九列 599 題全部「沒變」；R2–R4 全部 missing；計數與 `gpu_pre1.result.md` 相同 |
| shellcheck | 本機沒有安裝，沒跑 |
| `reviewer` 審核（Opus） | 可以合併，沒有問題；建議的「等舊 vLLM 結束」已加入 `fd1ab71` |
| 真實時鐘 dry-run | 通過，摘要見下 |

真實時鐘 dry-run（15:23，worktree `/data/tmp/dx/run1` 在 `fd1ab71`，deadline 21:00、cap 270）：

```
index = data1_index.json (9 files, 1834 chunks)
ids unique across 9 files (344 questions)
run1 estimate: 623 questions -> 136 min + 20 (model load, encode, rows, margin) = a hard stop of 156 min needed for R1 + R2
run1 estimate: R3 and R4 48 min each (10 min vLLM restart and engine load + 12 s a question): all four rows 252 min
run1: all four rows: the job must start by 16:48 Taiwan (deadline 21:00, 252 min needed); start the host by 16:38
run1: R1 + R2 only (R4, then R3 cut): run1: the job must start by 18:24 Taiwan (deadline 21:00, 156 min needed); start the host by 18:14
run1: now all four rows fit (hard stop 270 min)
flow1_job.tgz ... commit fd1ab71; engine files listed: 135
engine files equal the packed commit
upload check passed: 14 files, no other /data/*-sealed path, no gate2 / gate3, no sealed member
run1 dry run passed (commit fd1ab71603f8700405346074e7b650216fb0674e; nothing sent)
```

**沒有驗證的項目（需要真實主機）：**
- vLLM 在 22.3／21.85 GiB 額度能不能載入 24576 長度；
- 主機重開 vLLM 時，GPU 記憶體有沒有釋放乾淨（job 最多等 60 秒；沒釋放時 `tier.json` 會記成 did not load，要看 log 最後 40 行分辨）；
- CPU 上 bge-m3 與 colbert 的實際延遲；
- `RR_CARD_GIB = 7.0` 夠不夠（不夠時 R3 會在重排時 OOM，那一列記成錯誤列）；
- 真實 `DemoEngine(device="cpu")` 讀主機向量快取的路徑。本機記憶體不夠重建快取，只用假引擎測過。

其他部分（解壓、`sha256sum -c`、第一列編碼、自己關機）和 pre1 是同一套程式路徑，pre1 已實跑過。
