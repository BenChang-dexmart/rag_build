# GPU 最終回歸場 final1 計畫（改為 11/25 白天）2026-11-25

- 狀態：**準備完成，未啟動**。沒有執行任何會開機的 aws 指令。
- **凍結 commit＝啟動 commit：`330d4c9`**（master `63b9721` 之後只加了啟動器與它的審核修正：`4e786aa`、`835af4f`、`330d4c9`，以及文件）。
  - PM 2026-11-25：不會再有程式變更（FT-4／5 不開，已合併項目都審過），凍結改成現在。
  - 本場改在今天 11/25 白天跑，21:30 前停機。
- 啟動器：`flow1s2_launch.sh --upd1 --gpu1 --final1`。舊模式（`--data1`、`--dev2`、`--gpu1`、`--gate2`、`--sealed`、`--truth1`）行為不變，原有測試全過。
- 審核：`reviews/2026-11-25-gpu-final1-launcher.md`（需要修改：🟡 1、🟢 1、估時、殘留檔）→ 已在 `330d4c9` 修正，待複審。
- 依據：
  - PM 的最終回歸指示與 11/25 的時程變更；
  - 操作員 2026-11-24「10 點主機會自動關機，要避開前後時間」（TASKS 第 86 行：21:30 前停機，或 22:30 以後才開）；
  - 操作員 2026-11-24 13:25 同意依需要開 GPU（跑完自關、確認 stopped、報時數）。

## 一、內容（全部思考關）

| 順序 | 列 | 題組 | 題數 | 來源 |
|---|---|---|---|---|
| 1 | `dev` | dev150＋ai_dev＋g3／g4／g5＋Complete-1（第一列也負責重新編碼全部段落） | 279 | 引擎內 `eval/` |
| 2 | `old_off` | 舊封存組：mvp10 事實＋flow1 情境（與 gpu1 場 `old_off` 相同） | 250＋115 | `/data/mvp10-sealed/mvp10_holdout.jsonl`、`/data/flow1-sealed/scenario/questions.jsonl` |
| 3–7 | `dev_proto`、`dev_neg`、`dev_overlap`、`dev_table`、`dev_sel` | 與 data1 相同 | 228 | 引擎內 `eval/` |

- 合計 872 題（開發 507＋封存 365；封存題數只由 `matrix.py sets` 數出，沒有讀內容）。
- `old_off` 排第二：before/after 報告最需要它，所以在開發題之前跑。
- 思考關：`FLOW1_ROWS` 每列第三欄都空白，也就是單一入口 `engine.ask(question)`。`DEXRAG_REASON_THINK` 沒設，與 Gate-2 夜、gpu1 場相同。

## 二、封存題處理（照既有 sealed 流程，只當不透明路徑）

- **允許**上傳的封存檔只有兩個，以「完整路徑＋釘選的 sha256」放行（`eval/flow1/upload_check.py --sealed-ok`）：
  - mvp10：`886351329edd7567e3b04aaa495cd55144918b8746c6048fac1b68f2ad5d38a3`
  - flow1 情境：`c9b777266d3286f138b1600865da1b9591a8f730010b067806b47729f5364738`
  - 這兩個值和 gpu1 場 `old_off/provenance.json` 記錄的相同。檔案若有任何改動 sha 就不同，啟動會被拒（並關機），不會悄悄改釘。
- 釘選寫在程式裡（審核 🟡 修正）：
  - 路徑與 sha 是 `flow1s2_launch.sh` 的內建值。`FLOW1_FACT`、`FLOW1_SCENARIO`、`FLOW1_FACT_SHA`、`FLOW1_SCENARIO_SHA` 和內建值不同就拒絕（rc 2，不連線）。
  - 只有設了 CPU 測試的標記 `FLOW1_TMP` 時才允許不同值。
  - 啟動與 dry-run 都會印出實際使用的 `path=sha` 兩行。
- **拒絕**：
  - 其他 `/data/*-sealed` 路徑；
  - 路徑含 gate2／gate3 的任何檔，即使在白名單上也拒；
  - 名稱像封存或 holdout 的壓縮檔成員；
  - 指向 `engine/eval/` 或 `sealed/<兩個允許檔>` 以外的 sets 檔。
  - Gate-2、Gate-3 封存組**不上傳**。`--final1` 加上 `--gate2`、`--sealed` 或 `TRUTH1_SEALED` 會直接拒絕，不連線。
- 主機上只放在 `/home/ubuntu/final1/sealed/`（目錄 700、檔案 600），不放在 `out/`。
- 結果取回到 `/data/final1-sealed/run/`（700，**不在 repo 內**），沿用 Gate-2 審核 🔴 的規則。repo 內只放開發題的報告（`gpu_job/final1/`）。
- PM 與 claude_2 都不開封存題內容。封存題的對錯由 sealed-judge 評。

## 三、沿用 `--data1` 的安全機制（全部適用）

- 開機前跑 dry-run，用估時加 10 分鐘的開機時間核對 deadline，並印出「job 最晚幾點開始、主機最晚幾點開機」。
- 便宜的本機檢查（deadline、cap 格式、時間不夠）在**任何連線之前**就拒絕，並印出 stop-instances 指令。
- 之後任何拒絕都會關主機（`ssh sudo shutdown -h now`，並印出 stop-instances 指令）。唯一例外是主機上已有 job 持有 lock（exit 3），那個 job 會自己關機。
- 主機上解壓、index 或 commit 核對失敗時，主機自己關機（exit 4）。
- index 必須等於 proof（預設 `eval/flow1/data1_index.json`，1834 段）。主機上 `sha256sum -c` 會再核對一次。第一列重新編碼；向量快取若已存在就拒絕（`FLOW1_DATA1`）。
- scp 前會再核對一次上傳清單與估時。job 的硬停時間短於估時（`FLOW1_NEED_MIN`）就拒絕並關機。
- 缺題標記：沒有列、錯誤列或空回覆都記成 `missing_ids`，不沿用舊判決（`data1_report.py`）。
- 審核修正（`330d4c9`）：
  - **index proof**：必須是 HEAD 追蹤、而且沒有改動的檔（`git cat-file -e HEAD:<proof>`，加上原有的未提交變更檢查）。
  - **`data1_index_check.py --write`**：COMMIT 不是 HEAD 就拒絕。
  - **scp 之後被拒時，刪掉留在 `/home/ubuntu/` 的兩個封存檔**。涵蓋三種情況：主機上因 job lock 被拒、解壓失敗那條路（還會刪掉 `sealed/`）、`stop_host`。主機上有 job 在跑時也會刪，但不關機。

## 四、時窗：今天 11/25 白天，21:30 前停機

- 啟動器的白天規則：deadline 最晚 21:00，硬停 = min(cap, 到 deadline 剩的分鐘)。job 跑到 deadline 會收尾並自己關機，所以主機在 21:30 前停。
- **建議：deadline `11:30`、cap `240`**（PM 例），07:00 左右開機。
  - dry-run 會印出：job 最晚 08:00 開始，主機最晚 07:50 開機。
  - 預計 07:10 啟動、09:30 前後跑完並自己關機。
- 若比 07:50 晚才開機：把 deadline 改成「開機時間＋4 小時 30 分」，最晚 `21:00`（也就是 16:20 前開機）。cap 維持 240。dry-run 會用同一條規則再核一次。

## 五、估時與費用（US$3.25/h）

| 依據 | 值 |
|---|---|
| 每題 9 秒規則（dev2 實測） | 872 題 → 131＋20 = 151 分 |
| `matrix.py` 的 chosen 版估法（7.5 s／題＋10 % 題目多一步 55 s；`FLOW1_NO_REF` 不跑 reference，所以不算 reference） | 872 題 → 190＋20 = **210 分**（啟動器取兩者較大的值；審核修正） |
| 實測加總 | data1 場開機 1.51 h（507 題，含開機、編碼、收尾）＋gpu1 場 `old_off` 47.7 分（365 題） |
| **預估開機時數** | **約 2.3 h（2.2–2.5 h），約 US$7.5**（估計值，不是帳單） |
| 上限 | cap 240 分＋開機與收尾約 15 分 → 最多約 4.25 h、約 US$13.8 |

- 審核提到：`matrix.py sets` 印的「estimate」含 reference 時間（舊封存組 120 分＝chosen 79.5＋reference 40），本場不跑 reference，所以啟動器用 chosen 部分。若把 reference 也算進去會是 283 分，cap 240 放不下。

## 六、凍結（已完成，2026-11-25 04:30 前後，本機）

- 凍結 commit `330d4c9`。啟動用 worktree `/data/tmp/dx/final1` 已在 `330d4c9`，`index_mvp3`、`index` 是指向主 repo 的 symlink。
- **index proof：在凍結 commit 的乾淨 worktree 從頭重建**（`/data/tmp/dx/final1-rebuild`，沒有 symlink）。
  - 指令都是 `DEXRAG_MVP=3`，依序：
    - `corpus_v3/build.py`
    - `ingest.py --manifest corpus_v3/corpus.json --out index_mvp3`
    - `lookup_v3.py --build`（5224 筆）
    - `spec_v3.py --build` 與 `--test`（ok）
    - `cases.py --build`（8 筆）
    - `graph1.py --build`（2380 筆）
    - `graph_r.py --build`
    - `graph_r2.py --build`
  - 結果：proof 的 9 個檔與 `eval/flow1/data1_index.json` **逐位元相同**（`data1_index_check.py` 通過；`cmp` 與主 repo 9／9 相同），`index_mvp3/cleaned/` 也相同，重建後追蹤檔沒有變動。
  - 所以 proof 沿用已追蹤的 `eval/flow1/data1_index.json`（不需要 `FLOW1_INDEX_PROOF`）。
- 輸入清單核對（2026-11-25）：
  - builder 讀 `corpus_v3/`（含 `product_registry.json`）、`corpus.json`、`eval/reason1/{spec_parts,sheet_dev.jsonl,cases_seed.jsonl}`、`eval/graph1/{parts,parts_r,parts_r2}`。
  - builder import `ingest`、`verify`、`mvp4`、`mvp_index`、`retrieve`、`reason`、`spec_v3`、`lookup_v3`、`graph1`、`graph_r`。
  - 00227ab 之後只有 `mvp4.py` 改了，而且改的不是 builder 用到的 `mvp4.has`。上面的從頭重建也直接證明 index 沒變。
- FT-3a／3b 程式第一次上 GPU：`series_check.py`、`scope.py` 只讀 `corpus_v3/product_registry.json`（git 追蹤，跟著 engine.tgz 走）。`e27354f..330d4c9` 的引擎程式沒有新增 `index_mvp3/`、`index/` 路徑。
- 若 worktree 不在：`git worktree add --detach /data/tmp/dx/final1 330d4c9 && ln -s /data/Dexmart/rag/index_mvp3 /data/tmp/dx/final1/index_mvp3 && ln -s /data/Dexmart/rag/index /data/tmp/dx/final1/index`。
- 主 repo 有其他人未提交的檔案（例如 `eval/facttable1/*.py`），啟動器會以 uncommitted changes 拒絕，所以**一定用 worktree**。

## 七、今天的指令順序（不開機的部分已驗證；開機由 PM 執行）

```bash
git -C /data/tmp/dx/final1 log --oneline -1          # 應為 330d4c9
AWS_PROFILE=isaac aws sts get-caller-identity         # AWS 登入沒過期（過期要操作員 aws sso login）
# 1. 開機前：本機全部檢查＋時間（最後一行應為 "final1 dry run passed"，並印出 path=sha 兩行與最晚開機時間 07:50）
FLOW1_REPO=/data/tmp/dx/final1 bash /data/tmp/dx/final1/flow1s2_launch.sh --upd1 --gpu1 --final1 --dry-run 11:30 240
# 2. 開機與 SSM port forwarding：依 docs/GPU-RUNBOOK.md 第 35、60 行（127.0.0.1:2222），與 data1 場相同
# 3. 啟動（被拒時會自動關主機並印出 stop-instances 指令；只有 "a job is running" 不關）
FLOW1_REPO=/data/tmp/dx/final1 bash /data/tmp/dx/final1/flow1s2_launch.sh --upd1 --gpu1 --final1 11:30 240
```

- 成功時最後一行是 `final1 launched (commit 330d4c9…, deadline 11:30 Taiwan, cap 240 min); watcher log: /data/final1-sealed/run/watch.log`。
- watcher 每 60 s 取回一次，DONE 之後會一直回報主機狀態到 `stopped` 為止。之後再用 `AWS_PROFILE=isaac aws ec2 describe-instances --instance-ids i-0c69a8517c63b94f1 --region ap-northeast-1` 確認一次並記錄時數。
- 本機要開到跑完：watcher 與 SSM tunnel 都在這台。
- 已知限制（同 data1 場）：啟動的最後一步 ssh 若在 job 已經開始後才斷線，啟動器仍會走關機路徑，這一場就會中斷（不會多花錢，但要重跑）。

## 八、跑完之後（本機，不需 GPU）

```bash
cd /data/Dexmart/rag
# 開發題：機械報告＋給兩位盲評的「有變」清單（對照 data1 場；只讀六個開發列，不讀 old_off）
DEXRAG_MVP=3 python3 eval/flow1/data1_report.py --run /data/final1-sealed/run/out --prev gpu_job/data1/out \
  --prev-commit e27354f --out gpu_job/final1
# 封存題：給 sealed-judge 的輸入（只有 id 與系統輸出，沒有題目與答案鍵），留在封存目錄
python3 eval/flow1/gate2_inputs.py /data/final1-sealed/run/out /data/final1-sealed/run/judge_input
```

- 報告與輸入的欄位名沿用 data1 場的寫法（`changed_vs_dev2`），這裡的實際對照組是 data1 場。`dev_table` 整組再交評一次。
- `gate2_inputs.py` 印出的 `old_off` 要是 `sealed_fact` 250/250、`sealed_scenario` 115/115，錯誤 0。不是的話，在報告寫明少了幾題。
- **封存題全部重評，不沿用 gpu1 的判決**：sealed-judge 對 365 題逐題評分。
  - 判定規則寫進 sealed-judge 的 brief：題目檔裡的 id，若沒有列、是錯誤列或回覆是空的，就列為 missing，算未答。
  - 只有 sealed-judge 讀題目檔，所以 missing id 清單只能由它產出；PM 只看數字與 id。
- sealed-judge 的輸入：
  - `/data/final1-sealed/run/judge_input/old_off.sealed_fact.jsonl`（250 列），題目檔 `/data/mvp10-sealed/mvp10_holdout.jsonl`；
  - `/data/final1-sealed/run/judge_input/old_off.sealed_scenario.jsonl`（115 列），題目檔 `/data/flow1-sealed/scenario/questions.jsonl`；
  - before／after 的「before」是 gpu1 場（`/data/gpu1-sealed/run/judge_input/old_off.*.jsonl`）**已評好的通過數**，只用來比較，不沿用到本場任何一題。
- Gate-3 不在本場。只有在進場條件全部成立、而且操作員同意時，才另開一場。

## 九、離線驗證（2026-11-25，本機，無 GPU）

| 項目 | 結果 |
|---|---|
| `eval/flow1` unittest | 106 passed（原 96；final1 第一版 +5；審核修正 +5：釘選、proof 追蹤與 cap 240、殘留檔、job cap、`--write` 要 HEAD） |
| shellcheck | `flow1s2_launch.sh` 3 則、`gpu_flow1.sh` 2 則，與改動前相同（都是既有警告） |
| 從頭重建 index（`330d4c9`） | 與 `data1_index.json` 9／9 逐位元相同 |
| 真實時鐘 dry-run（04:36，`330d4c9`，deadline 11:30、cap 240） | 通過，細節見下列 |
| 先前假時鐘 dry-run（`835af4f`，固定 11/27 00:30，deadline 06:00） | 通過 |

真實時鐘 dry-run 的結果：
- 印出 path=sha 兩行，值與釘選相同；
- index 等於 `data1_index.json`（9 個檔、1834 段）；
- 872 題、需要 210 分，job 最晚 08:00 開始、主機最晚 07:50 開機；
- 上傳清單 12 個檔，兩個封存檔以釘選的 sha 放行；
- `upload check passed`，沒有送出任何東西。

**未驗證**（需要真實主機）：主機上的解壓與 `sha256sum -c`、vLLM 啟動、真實延遲、cap 240 的硬停、自己關機。除了 cap 上限，這些都和 data1 場是同一套程式路徑，data1 場已經實跑過一次。
