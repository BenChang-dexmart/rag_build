# GPU 最終回歸場 final1（11/26 夜）計畫 2026-11-25

- 狀態：**準備完成，未啟動**。沒有執行任何會開機的 aws 指令。
- 啟動器：`flow1s2_launch.sh --upd1 --gpu1 --final1`（新模式；`4e786aa`＋`835af4f`）。舊模式（`--data1`、`--dev2`、`--gpu1`、`--gate2`、`--sealed`、`--truth1`）行為不變，原有測試全過。
- 依據：PM 11/26 最終回歸指示；操作員 2026-11-24「10 點主機會自動關機，要避開前後時間」（TASKS 第 86 行：21:30 前停機，或 22:30 以後才開）；操作員 2026-11-24 13:25 同意依需要開 GPU（跑完自關、確認 stopped、報時數）。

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

## 四、時窗：11/27 00:00 以後才開（跨 22:00 不行）

- 啟動器的時間規則是白天窗（deadline ≤ 21:00，硬停 = min(cap, 到 deadline 剩的分鐘)），不處理跨午夜。
  - 22:30–24:00 啟動時，`06:00` 這種隔天的 deadline 會被算成已經過了，所以**一定拒絕**（測試 `test_final1_refuses_…_a_start_before_midnight…`）。
  - 本場因此排在 **11/27 00:00 以後**開機。這符合「22:30 以後才開」，也和 Gate-2 夜（00:41）、data1 場（01:33）的實際做法相同，不需要新增跨午夜的程式。
  - 代價是比 22:30 晚開約 1.5 小時。
- 建議：00:15 dry-run，00:20 開機，00:30 啟動，deadline `06:00`，cap `180`。
  - 估時：job 最晚 03:29 開始，主機最晚 03:19 開機（dry-run 會印出）。
  - 預計 02:50 左右跑完並自己關機，離 22:00 很遠。

## 五、估時與費用（US$3.25/h）

| 依據 | 值 |
|---|---|
| 啟動器規則（dev2 實測 9 s／題＋20 分） | 872 題 → 131＋20 = **硬停至少 151 分** |
| 實測加總 | data1 場開機 1.51 h（507 題，含開機、編碼、收尾）＋gpu1 場 `old_off` 47.7 分（365 題，10:34:15→11:21:57） |
| **預估開機時數** | **約 2.3 h（2.2–2.5 h），約 US$7.5**（估計值，不是帳單） |
| 上限 | cap 180 分＋開機與收尾約 15 分 → 最多約 3.25 h、約 US$10.6 |

## 六、11/26 12:00 凍結時（本機，不需 GPU）

```bash
cd /data/Dexmart/rag
FREEZE=$(git rev-parse master)          # 記下這個 commit
APPROVED=<reviewer 判「可以合併」的啟動器 commit>   # 目前是 835af4f；審核若有修正就換成最後通過的那個
git merge-base --is-ancestor "$APPROVED" "$FREEZE" && echo "has the approved launcher"
# 1. index 會不會變：建 index 的資料與程式，從 data1 的 index（00227ab）到凍結點的改動
git diff --stat 00227ab "$FREEZE" -- corpus.json corpus_v3 ingest.py lookup_v3.py spec_v3.py cases.py graph1.py graph_r.py graph_r2.py \
  mvp4.py mvp_index.py retrieve.py reason.py verify.py eval/reason1/spec_parts eval/reason1/sheet_dev.jsonl \
  eval/reason1/cases_seed.jsonl eval/graph1/parts eval/graph1/parts_r eval/graph1/parts_r2
# 2b. 引擎在主機上會不會讀到 tgz 以外的 index 檔：e27354f 之後新增的 index 路徑（空 = 沒有）
git diff e27354f "$FREEZE" -- '*.py' ':!eval' | grep -E '^\+' | grep -E 'index_mvp3/|index/'
python3 eval/flow1/data1_index_check.py   # 主 repo 的 index 仍等於 data1_index.json（應印 "index = data1_index.json (9 files, 1834 chunks)"）
# 3. 啟動用 worktree 移到凍結點（index_mvp3、index 是指向主 repo 的 symlink）
git -C /data/tmp/dx/final1 checkout -q --detach "$FREEZE"
git -C /data/tmp/dx/final1 log --oneline -1
# 4. 凍結點的本機全套檢查（不看時間、不連線；最後一行應為 "final1 local check passed"）
FLOW1_REPO=/data/tmp/dx/final1 bash /data/tmp/dx/final1/flow1s2_launch.sh --upd1 --gpu1 --final1 --local
```

- **啟動器審核要在 11/26 12:00 前結案**。若到時審核還有修正沒合併，由 PM 決定能不能在凍結後只合併啟動器的修正（`flow1s2_launch.sh`、`gpu_flow1.sh`、`eval/flow1/*`），不能讓 12:00 的 master 默默少了審核過的修正。
- 第 1 步的清單是依 builder 實際開啟的輸入與 import 整理的（2026-11-25 查）。
  - builder 讀的資料：`corpus_v3/`（含 `product_registry.json`）、`corpus.json`、`eval/reason1/{spec_parts,sheet_dev.jsonl,cases_seed.jsonl}`、`eval/graph1/{parts,parts_r,parts_r2}`。
  - builder import 的模組：`ingest`、`verify`、`mvp4`、`mvp_index`、`retrieve`、`reason`、`spec_v3`、`lookup_v3`、`graph1`、`graph_r`。
  - 只有 `mvp4.py`、`mvp_index.py`、`retrieve.py`、`reason.py`、`verify.py` 有改動時：builder 只用 `mvp4.has` 等少數函式。先確認被改的函式 builder 沒用到；有用到就照下面重建比對。
  - 2026-11-25 在 HEAD `63b9721` 查過：只有 `mvp4.py` 改了（FT-3a／3b：`exact()` 新增一個預設關閉的參數、回答時 `block()` 的標籤），builder 只呼叫 `mvp4.has`，沒有改到。所以 index 不變，`data1_index_check` 也通過。
- 第 2b 步（這是 FT-3a／3b 程式第一次上 GPU）：主機的 `index_src` 只有 tgz 那幾個檔（`index_mvp3/{chunks,blocks}.jsonl`、`report.json`、`cleaned/`、`index/*.json[l]`）。
  - 2026-11-25 在 `63b9721` 查過：新程式 `series_check.py`、`scope.py` 只讀 `corpus_v3/product_registry.json`（git 追蹤、跟著 engine.tgz 走），沒有新的 index 路徑。
  - 凍結點若有輸出，先確認那個檔在 tgz 清單裡，不在就不能開。
- 若 worktree 不在：`git worktree add --detach /data/tmp/dx/final1 "$FREEZE" && ln -s /data/Dexmart/rag/index_mvp3 /data/tmp/dx/final1/index_mvp3 && ln -s /data/Dexmart/rag/index /data/tmp/dx/final1/index`。
- 主 repo 有其他人未提交的檔案（例如 `eval/facttable1/*.py`），啟動器會以 uncommitted changes 拒絕，所以**一定用 worktree**。
- 若第 1 步的 diff **不是空的**（凍結點改了語料或建 index 的程式）：
  1. 在 `$FREEZE` 的乾淨 worktree 從頭重建，順序照 data1 計畫第 14 行：`corpus_v3/build.py` → `ingest.py` → `lookup_v3` → `spec_v3` → `cases` → `graph1` → `graph_r` → `graph_r2`。
  2. 在那個 worktree 執行 `python3 eval/flow1/data1_index_check.py --write eval/flow1/final1_index.json <FREEZE 短碼>`，再 commit 這個 proof。
  3. 之後的指令都加上 `FLOW1_INDEX_PROOF=eval/flow1/final1_index.json`，並用重建後的 index 取代 symlink。
  4. 這屬於凍結後的變更，要先交 reviewer。

## 七、11/27 00:00 以後的指令順序

- 23:30 前：`AWS_PROFILE=isaac aws sts get-caller-identity` 確認 AWS 登入沒過期（11/24 夜曾提醒 SSO 可能在夜裡過期；過期要操作員 `aws sso login`）。
- 本機整晚要開著：watcher、SSM tunnel 都在這台。

```bash
git -C /data/tmp/dx/final1 log --oneline -1          # 應為 $FREEZE
# 1. 開機前：本機全部檢查＋時間（最後一行應為 "final1 dry run passed"，並印出最晚開機時間）
FLOW1_REPO=/data/tmp/dx/final1 bash /data/tmp/dx/final1/flow1s2_launch.sh --upd1 --gpu1 --final1 --dry-run 06:00 180
# 2. 開機與 SSM port forwarding：依 docs/GPU-RUNBOOK.md 第 35、60 行（127.0.0.1:2222），與 data1 場相同
# 3. 啟動（被拒時會自動關主機並印出 stop-instances 指令；只有 "a job is running" 不關）
FLOW1_REPO=/data/tmp/dx/final1 bash /data/tmp/dx/final1/flow1s2_launch.sh --upd1 --gpu1 --final1 06:00 180
```

- 成功時最後一行是 `final1 launched (commit …, deadline 06:00 Taiwan, cap 180 min); watcher log: /data/final1-sealed/run/watch.log`。
- watcher 每 60 s 取回一次，DONE 之後會一直回報主機狀態到 `stopped` 為止。之後再用 `AWS_PROFILE=isaac aws ec2 describe-instances --instance-ids i-0c69a8517c63b94f1 --region ap-northeast-1` 確認一次並記錄時數。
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
| `eval/flow1` unittest | 101 passed（原 96＋新 5：final1 啟動器 4、上傳檢查白名單 1） |
| shellcheck `flow1s2_launch.sh` | 3 則，與改動前相同（都是既有警告） |
| 真實時鐘 dry-run（04:14，deadline 06:00） | 正確拒絕：剩 95 分（扣開機 10 分）< 151 分；沒有連線 |
| 假時鐘 dry-run（`date` shim 固定在 2026-11-27 00:30，worktree `835af4f`） | 通過，細節見下列 |
| proof 產生器 `--write` | 在目前的 index 上產出的檔案雜湊、行數、chunks sha 與 `data1_index.json` 相同 |

假時鐘 dry-run 的結果：
- index 等於 `data1_index.json`（9 個檔、1834 段）；
- 列順序與題數 872，job 最晚 03:29 開始、主機最晚 03:19 開機；
- 上傳清單 12 個檔，兩個封存檔以釘選的 sha 放行；
- `upload check passed`，沒有送出任何東西。

**未驗證**（需要真實主機）：主機上的解壓與 `sha256sum -c`、vLLM 啟動、真實延遲、自己關機。這些都和 data1 場是同一套程式路徑，data1 場已經實跑過一次。
