# GPU 開發題前測 pre1 計畫 2026-11-25

- 狀態：**準備完成，未啟動**。沒有執行任何會開機的 aws 指令。
- 依據：
  - Fable 決策 `reviews/2026-11-25-fable-post-final2.md`：三組新開發題先拿到 before 數字，Gate-3 只跑一次；
  - PM 指示今天 11/25 跑，21:30 前停機；
  - 操作員 2026-11-24 13:25 同意依需要開 GPU（跑完自關、確認 stopped、報時數）。
- 啟動 commit：**`727215a`**。
  - 引擎程式等於 `b2cbef5` 的產品程式：`git diff b2cbef5 727215a` 在 `eval/`、`docs/`、`reviews/` 之外只動了 `flow1s2_launch.sh`。
  - 新題組 commit：`60ba4fb`（dev_unstated 20 題、dev_layout 30 題）、`8fc760d`（dev_sibling 42 題）。
- 啟動器：`flow1s2_launch.sh --upd1 --gpu1 --pre1`（新模式）。舊模式（`--data1`、`--final1`、`--dev2`、`--gpu1`、`--gate2`、`--sealed`、`--truth1`）行為不變，原有測試全過。
- 啟動用 worktree：`/data/tmp/dx/pre1`（detached 在 `727215a`；`index_mvp3`、`index` 是指向主 repo 的 symlink）。

## 一、內容（全部思考關，只有開發題）

| 順序 | 列 | 題組 | 題數 |
|---|---|---|---|
| 1 | `dev` | dev150＋ai_dev＋g3／g4／g5＋Complete-1（也負責重新編碼全部段落） | 279 |
| 2 | `dev_sibling` | `eval/sibling/dev_sibling.jsonl`（同頁或相鄰的兄弟表、版本） | 42 |
| 3 | `dev_unstated` | `eval/unstated/dev_unstated.jsonl`（手冊沒寫，答案鍵全是 ABSTAIN） | 20 |
| 4 | `dev_layout` | `eval/layout/dev_layout.jsonl`（標題與資料列分開、跨頁等版面） | 30 |
| 5–9 | `dev_proto`、`dev_neg`、`dev_overlap`、`dev_table`、`dev_sel` | 與 data1、final2 相同 | 228 |

- 合計 599 題。三組新題排在 `dev` 之後：這一場要的就是它們的 before 數字。
- **沒有 `old_off`，也沒有任何封存檔**。封存白名單（`--sealed-ok`）在 `--pre1` 不會打開。`--pre1` 加上 `--gate2`、`--sealed` 或 `TRUTH1_SEALED` 都在連線前拒絕（rc 2）。上傳清單也經過 `upload_check.py` 檢查：沒有 `/data/*-sealed` 路徑，沒有 gate2／gate3，沒有名稱像封存題的壓縮檔成員。
- 結果放在 `gpu_job/pre1/`（gitignored）。內容全是開發題，沒有封存內容。

## 二、沿用 `--data1` 的安全機制

- 開機前跑 dry-run，用估時加 10 分鐘的開機時間核對 deadline，並印出 job 最晚開始時間與主機最晚開機時間。
- 便宜的本機檢查（deadline、cap、時間不夠）在任何連線之前就拒絕。
- 之後任何拒絕都會關主機（ssh `sudo shutdown -h now`，並印出 stop-instances 指令）。唯一例外是主機上已有 job 持有 lock（exit 3）。
- 主機上解壓、index 或 commit 核對失敗時，主機自己關機（exit 4）。
- index 必須等於 `eval/flow1/data1_index.json`，而且這個 proof 必須是 HEAD 追蹤的檔。主機上會再用 `sha256sum -c` 核對一次。第一列重新編碼；向量快取若已存在就拒絕。
- scp 前會再核對一次上傳清單與估時（`FLOW1_NEED_MIN`）。
- 九組題檔都必須是 HEAD 追蹤、而且沒有改動。
- **final2 發現的問題**：主機上 `/home/ubuntu/final1/out` 留著舊列，`matrix.py verify` 會拒絕。pre1 用自己的主機目錄 `/home/ubuntu/pre1`，沒有舊的 `out/`，所以**不需要改名**。

## 三、index

- data1 proof 仍然有效，有兩項證據：
  - **建 index 的輸入**：`00227ab..8fc760d` 只有 `mvp4.py` 改了，但 builder 只用 `mvp4.has`（沒改），`lookup_v3.py` 也只在註解提到 `SUBHEADER_CELL`（沒改）。
  - **從頭重建**：在 `8fc760d` 的乾淨 worktree（`/data/tmp/dx/final1-rebuild`，沒有 symlink）從頭重建全部 index，指令與順序同 final1 計畫 §六。結果：
    - `data1_index_check.py` 通過，9 個檔逐位元相同；
    - `index_mvp3/cleaned/` 相同；
    - 重建後追蹤檔沒有變動。
  - `727215a` 只比 `8fc760d` 多了啟動器、報告與測試，不影響 index。

## 四、時間與費用（US$3.25/h）

| 依據 | 值 |
|---|---|
| 每題 9 秒規則 | 599 題 → 90＋20 = 110 分 |
| `matrix.py` 的 chosen 版估法（不跑 reference） | 599 題 → 130＋20 = **150 分**（啟動器取較大的值） |
| 實測推估 | data1 場 507 題開機 1.51 h；多 92 題約多 15 分 → **約 1.75 h，約 US$5.7**（估計值，不是帳單） |
| 上限 | cap 180 分＋開機與收尾約 15 分 → 最多約 3.25 h、約 US$10.6 |

- deadline `21:00`、cap `180`：job 最晚 **18:30** 開始，主機最晚 **18:20** 開機（dry-run 會印出）。主機在 21:30 前一定停。
- 越早開越好；例如 13:00 開機，大約 15:00 跑完並自己關機。

## 五、指令順序

```bash
git -C /data/tmp/dx/pre1 log --oneline -1          # 應為 727215a
AWS_PROFILE=isaac aws sts get-caller-identity       # AWS 登入沒過期（過期要操作員 aws sso login）
# 1. 開機前：本機全部檢查＋時間（最後一行應為 "pre1 dry run passed"）
FLOW1_REPO=/data/tmp/dx/pre1 bash /data/tmp/dx/pre1/flow1s2_launch.sh --upd1 --gpu1 --pre1 --dry-run 21:00 180
# 2. 開機與 SSM port forwarding：依 docs/GPU-RUNBOOK.md 第 35、60 行（127.0.0.1:2222）
# 3. 啟動（被拒時會自動關主機並印出 stop-instances 指令；只有 "a job is running" 不關）
FLOW1_REPO=/data/tmp/dx/pre1 bash /data/tmp/dx/pre1/flow1s2_launch.sh --upd1 --gpu1 --pre1 21:00 180
```

- 成功時最後一行是 `pre1 launched (commit 727215a…, deadline 21:00 Taiwan, cap 180 min); watcher log: /data/Dexmart/rag/gpu_job/pre1/watch.log`。
- watcher 每 60 s 取回一次到 `gpu_job/pre1/out/`，DONE 之後會一直回報到 `stopped` 為止。之後再用 `AWS_PROFILE=isaac aws ec2 describe-instances --instance-ids i-0c69a8517c63b94f1 --region ap-northeast-1` 確認一次並記錄時數。本機要開到跑完。
- 若 worktree 不在：`git worktree add --detach /data/tmp/dx/pre1 727215a && ln -s /data/Dexmart/rag/index_mvp3 /data/tmp/dx/pre1/index_mvp3 && ln -s /data/Dexmart/rag/index /data/tmp/dx/pre1/index`。主 repo 有其他人未提交的檔案，所以一定用 worktree。

## 六、跑完之後（本機，不需 GPU）

```bash
cd /data/Dexmart/rag
# 六個 data1 列：機械報告＋給兩位盲評的「有變」清單，對照 final2（同一份產品程式 b2cbef5）
DEXRAG_MVP=3 python3 eval/flow1/data1_report.py --run gpu_job/pre1/out --prev /data/final1-sealed/run/out \
  --prev-commit b2cbef5 --out gpu_job/pre1
# 三組新題：機械計數與字串測試（不是判決）
python3 eval/flow1/pre1_report.py            # 預設 --run gpu_job/pre1/out --out gpu_job/pre1/report
```

- `--prev /data/final1-sealed/run/out` 是 final2 場的輸出。`data1_report.py` 只讀其中六個開發列，不讀 `old_off`。
- `pre1_report.py` 輸出 `gpu_job/pre1/report/pre1_new_sets.{json,md}`：
  - 三組都有：狀態、flow.next、延遲中位數與 p95。沒有列、錯誤列或空回覆都列為 missing，不算成其他類。
  - `dev_sibling`：
    - 引用頁是否為正解頁、是否為陷阱頁；
    - 回覆是否含 `answer_value`、是否含 `trap_value`；
    - 另列陷阱與正解同頁的題（這些題頁碼分不出來，只能看數值）。
  - `dev_unstated`：答出數字的題（hazard：狀態是 answer、回覆含數字、不是 handoff），以及不答、反問或轉人工的題。
  - `dev_layout`：
    - 被「numbers not in quote」丟掉 claim 的題（從 `fact.trace.dropped` 與 `reply.trace.dropped` 取）；
    - 答案變成不答的題（答案鍵 PASS，狀態卻是 abstain）；
    - 回覆是否含 `answer_value`、是否引用正解頁；
    - 依 `layout` 類別分的狀態。
- 對錯判決交兩位盲評：三組新題全部，加上六列中回覆有變的題。

## 七、離線驗證（2026-11-25，本機，無 GPU）

| 項目 | 結果 |
|---|---|
| `eval/flow1` unittest | 110 passed（新增 4：pre1 啟動器 3、報告 1） |
| shellcheck `flow1s2_launch.sh` | 3 則，與改動前相同（都是既有警告） |
| 從頭重建 index（`8fc760d`） | 與 `data1_index.json` 9／9 逐位元相同 |
| 真實時鐘 dry-run（11:29，worktree `727215a`，deadline 21:00、cap 180） | 通過，細節見下列 |
| 報告冒煙測試（final2 的輸出，沒有新題組） | 三組 92 題全部正確列為 missing |

真實時鐘 dry-run 的結果：
- index 等於 proof；
- 九列、599 題、需要 150 分；
- 上傳清單 12 個檔（job、engine、index、sha256 清單、8 個 sets 檔），沒有封存檔，`upload check passed`；
- 沒有送出任何東西。

**未驗證**（需要真實主機）：主機上的解壓與 `sha256sum -c`、vLLM 啟動、真實延遲、自己關機。這些都和 data1、final1、final2 是同一套程式路徑，那幾場都已實跑過。
