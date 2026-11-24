# GPU 資料場（Data-Fix-1 量測）準備：`--data1`（2026-11-24 晚準備，未開機）

- 依據：`docs/TASKS.md` 斷點 2026-11-24 19:45「接著（11/25）：GPU 場＝重新編碼＋開發題回歸（dev150、dev_proto、dev_neg、dev_overlap、dev_table、dev_sel）＋兩位盲評；時窗避開 22:00（21:30 前停機）」；`docs/briefs/2026-11-25/datafix1.result.md`（chunks 1834、253 個 chunk id 變動、快取作廢）。
- 狀態：**只準備，沒有開機、沒有執行任何 aws 指令**。下面的數字分成三類：離線實測（本機）、依 dev2 推估、尚未驗證（GPU 主機上）。

## 一、版本（pinned）

| 項目 | 值 |
|---|---|
| 啟動用 commit | `e27354f`（master；= Data-Fix-1 `00227ab` ＋ 本場 `90c4980`、`96d1649`、`3ec7499`、`becf890`、`56d427c`、`3a5f704`（審核修正）、`e27354f`（複審修正），只動啟動器、主機 job、報告與測試，不動引擎與建索引程式） |
| 啟動用 worktree | `/data/tmp/dx/data1`（detached 在 `e27354f`；`index_mvp3`、`index` 是指向主 repo 的 symlink，同 dev2 作法） |
| 索引證明 | `eval/flow1/data1_index.json`（已 commit） |

索引證明的來歷（離線實測）：在 `00227ab` 的乾淨 worktree 從頭重建（`corpus_v3/build.py` → `ingest.py` → `lookup_v3` → `spec_v3`（`--test` ok）→ `cases` → `graph1` → `graph_r` → `graph_r2`），結果與主 repo 的檔案**逐位元相同**；建置後 worktree 的追蹤檔沒有任何變動。只有 `index/graph_r_report.json`、`graph_r2_report.json` 第 3 行記錄的 git hash 不同（主 repo 是在 46e407f 建的），邊與節點資料相同；這兩個 report 不在引擎讀取清單內。

| 檔案 | 列數 | sha256（前 16 碼） |
|---|---|---|
| `index_mvp3/chunks.jsonl` | 1834 | `7238978115480722` |
| `index_mvp3/blocks.jsonl` | 4748 | `4a6a877bc54019b6` |
| `index/lookup_v3.jsonl` | 5224 | `6d6fbf20b7c0913b` |
| `index/spec_v3.jsonl` | 303 | `8fed63a587196d8d` |
| `index/graph1.jsonl` | 2380 | `27123b32e974579e` |
| `index/graph_r.jsonl` | 2369 | `be26124967d0e045` |
| `index/graph_r2.jsonl` | 817 | `43b4ee46efd93085` |
| `index/cases.jsonl` | 8 | `02a25590146b70d6` |

完整雜湊在 `eval/flow1/data1_index.json`。

## 二、這一場做什麼

1. **啟動器（本機）** `flow1s2_launch.sh --upd1 --gpu1 --data1`：
   - 本機索引必須等於 `data1_index.json`，否則拒絕（`eval/flow1/data1_index_check.py`）。
   - 打包 job、`git archive` 引擎、打包索引（chunks、blocks、report、cleaned、`index/*.json[l]`），在本機解開跑一次 `matrix.py verify`。
   - 對包內每個索引檔產生 sha256 清單（`data1_index.sha256`，45 檔）。
   - 上傳清單交給 `eval/flow1/upload_check.py` 檢查兩次：dry-run／本機檢查時一次，scp 前再一次。
2. **主機**：
   - `rm -rf index_src`，解開新索引，`sha256sum -c` 全部 45 檔，通過後才啟動 job。
   - job（`gpu_flow1.sh`，`FLOW1_DATA1=1`）先確認引擎索引裡**沒有**向量快取 `demo_m3_chunks.pt`，有就拒絕並關機。
   - 接著 vLLM（qwen3.6-27b-int4，思考關），依序跑六列：`dev`（dev150、ai_dev、g3、g4、g5＋Complete-1）→ `dev_proto` → `dev_neg` → `dev_overlap` → `dev_table` → `dev_sel`。
   - 跑完、出錯、被拒或到硬停，都會打包結果、寫 DONE 並自行關機。
3. **本機 watcher** 每 60 秒把 `/home/ubuntu/data1/out/` 拉到 `/data/Dexmart/rag/gpu_job/data1/out/`（目錄 700）。

題數：dev 279（dev150 150、ai_dev 48、g3 30、g4 30、g5 21）＋Complete-1 6；dev_proto 78；dev_neg 40；dev_overlap 30；dev_table 40（新）；dev_sel 40。合計 507 題＋6。

## 三、重新編碼與快取作廢

| 內容 | 這一場怎麼處理 | 證據 |
|---|---|---|
| bge-m3 dense＋ColBERT（引擎 live 路徑） | 第一列 `dev` 載入引擎時，對 1834 段全部重新編碼。`index_src` 每次都重建，向量快取 `demo_m3_chunks.pt` 以 corpus hash＋key 為鍵，寫在新的 `index_src` 裡；後面五列直接讀這個快取 | job 啟動前確認沒有快取（有就拒絕）；`job.log` 記錄段數與第一列後的快取大小；各列 `provenance.json` 的 `load_s`（dev2 第一列 89.6 s，其他列約 17.8 s）與 `index` 雜湊 |
| rerank（mxbai-rr-large） | 引擎即時 cross-encoder（`gpu.scorer`），沒有快取 | `demo/server.py` |
| m3-sparse | 引擎 live 路徑不用（Fused＝BM25＋dense＋ColBERT） | `demo/server.py` |
| 主機上的舊快取 | `/home/ubuntu/rag/index_mvp3` 不會被讀到（engine 連到 `$HOST/index_src`）；不帶任何以 chunk id 或 L id 為鍵的快取上機 | 啟動器 LINK 步驟 |
| 本機 `index_mvp3/embeddings/{bge-m3,m3-colbert,m3-sparse}`、`index_mvp3/gpu/mxbai-rr-large` | **本場不重建**（見下） | — |
| 本機 `eval/batch1/enc.json`、`rr_cache.json` | 不需作廢：鍵是文字內容的雜湊（`emb_key`、sha1(問題＋段落)），chunk 文字一改鍵就跟著變；`rr_cache.json` 目前是空的（`{}`） | `eval/batch1/gate_probe.py` 第 47、84 行 |

**與 `datafix1.result.md` 的差異（交 PM 決定）**：結果文件寫「`index_mvp3/embeddings`（bge-m3、m3-colbert、m3-sparse）與 rerank 快取都要重編」。
- 這些是本機 CPU 路徑與舊 T48 評估用的存檔，內容依題目而定（題目向量、每題對每段的分數），GPU 場不讀它們。
- 它們從 11/23 換語料起就已經不能用了：`load_scores`、`load_gpu_scores` 遇到 corpus hash 不符會直接拒絕，`load_vectors` 會 KeyError。所以舊值不會被靜悄悄地拿去用。
- 重建要用已封存的 `archive/MVP-3/gpu_mvp3.sh` 流程，需要 `.venv-gpu` 與 gemma4 路由檔（`mvp3_gpu.py rerank`），這些在這一場無法便宜地重現，所以本場不做。
- 如果之後的 CPU 重放需要它們，另開一個小 GPU 工作處理。

## 四、封存題保護（離線實測）

- `--data1` 與 `--gate2`、`--sealed`、`TRUTH1_SEALED` 任一同時出現就拒絕，在讀檔、打包、連線之前（exit 2）。
- `upload_check.py` 對實際上傳清單檢查以下各項，任一不符就拒絕：
  - 路徑在 `/data/*-sealed/` 底下（symlink 解開後也算），或路徑含 gate2、gate3、sealed。
  - `flow1_job.tgz`、`upd1_index.tgz` 的 json/jsonl 成員名稱含 holdout、sealed、gate2、gate3、benchmark_v、dev_v5、mvp_dev.jsonl。
  - `engine.tgz` 有任何成員不是該 commit 追蹤的檔案。
  - sets 檔指到 `$HOST/engine/eval/` 以外的位置。
- 說明：`engine.tgz` 是 `git archive`，裡面本來就有 repo 追蹤的歷史檔 `eval/holdout_v1..v7*.jsonl` 等，dev2 也一樣。這些是 repo 內的檔案，不是 `/data/*-sealed` 的封存題，所以只要求它們是 commit 追蹤的檔案。
- 實際 dry-run 的上傳清單（9 檔，`upload check passed`）：

  | 檔案 | 大小 |
  |---|---|
  | `/data/tmp/data1/flow1_job.tgz` | 72,472 bytes |
  | `/data/tmp/data1/engine.tgz` | 32,896,795 bytes |
  | `/data/tmp/data1/upd1_index.tgz` | 2,254,488 bytes |
  | `/data/tmp/data1/data1_index.sha256` | 5,108 bytes |
  | `/data/tmp/data1/sets/{dev_neg,dev_overlap,dev_proto,dev_sel,dev_table}.json` | 各 66–78 bytes，內容只有主機上 engine 內的題組路徑 |

## 五、時窗（操作員：不得跨 22:00）

- `--data1` 的 deadline 最晚 **21:00**，預設也是 21:00。
- 最壞情況：21:00 硬停（kill-after 60 s）→ summary ≤120 s → 打包 ≤120 s → 等 watcher 150 s → shutdown → stopping 約 6 分。主機約 21:15 停妥，21:30 前停機。21:15 是舊模式的上限，留給 21:30 的餘裕太小，所以 data1 改用 21:00。
- 估時不夠就拒絕啟動：需要的硬停時間 = 題數 × 9 秒（dev2 實測 473 題 70 分，從 vLLM 就緒到結束）＋ 20 分 = **97 分**。
  - 以 21:00 為 deadline，**job 最晚 19:23（台灣時間）開始**。
  - cap 預設 150 分。
- 21:00 到午夜之間啟動會被拒（剩餘時間為負）。午夜之後到 19:23 之前啟動都不會跨 22:00。本場排在 11/25 白天。
- `matrix.py sets` 印的「cap needs >= 90 min」只算 5 個附加題組，而且含 reference 列（本場沒有），請以 `data1 estimate` 那一行為準。

- 審核修正（`reviews/2026-11-25-gpu-data1-launcher.md`，2026-11-25）：
  - **任何拒絕都會關主機**：PM 先開機再啟動，所以正式啟動時只要被拒（估時、索引、上傳檢查、連線檢查、scp、主機端解壓／索引／commit 檢查），啟動器就透過 ssh 下 `sudo shutdown -h now`，並印出 `AWS_PROFILE=isaac aws ec2 stop-instances --instance-ids i-0c69a8517c63b94f1 --region ap-northeast-1` 供確認。主機端前置檢查失敗時，主機也會自己關機。唯一例外是主機上已有 job 在跑（exit 3），那個 job 會自己關機。
  - **dry-run 先檢查時間**：`--dry-run [HH:MM] [cap]` 用同一套估時、另外預留 10 分鐘開機與 tunnel，並印出「job 最晚幾點開始、主機最晚幾點開機」。所以要**在開機前**先跑 dry-run。
  - deadline 分鐘必須是 00–59（例如 `20:99` 會被拒），兩支腳本都檢查。
  - scp 前用當下時間重算一次；主機 job 收到 `FLOW1_NEED_MIN`，自己的硬停時間比估時短就拒絕（並關機）。
  - 複審修正（`reviews/2026-11-25-gpu-data1-launcher-r2.md`）：
    - 關機前先遠端檢查 job lock，有 job 在跑就不關機（印 `job running: not stopped`），避免重跑啟動指令時誤殺正在跑的場次。
    - deadline／cap 格式與估時改在任何連線之前檢查，被拒時完全不碰主機，只印出 `stop-instances` 提示（若主機是為這次啟動而開，請自行停機）。
  - 實測（2026-11-24 20:21，worktree `56d427c`）：真實 dry-run 正確拒絕（剩 29 分 < 97 分），並印出 `the job must start by 19:23 Taiwan … start the host by 19:13`。

## 六、時數與費用（依 dev2 推估）

| 段落 | dev2 實測 | data1 推估 |
|---|---|---|
| 開機到 job 開始 | 約 1.7 分 | 約 2 分 |
| vLLM 載入 | 3.3 分 | 3.3 分 |
| 各列（含第一列編碼） | 70.1 分（473 題） | 約 76 分（513 題 × 8.9 s） |
| finish 到 stopped | 約 8.5 分 | 約 8.5 分 |
| **開機總時數** | **1.39 h（約 US$4.5）** | **約 1.5 h（區間 1.5–1.7 h），約 US$5.0（區間 US$4.9–5.5），以 US$3.25/h 估** |

- AWS 回報 InsufficientInstanceCapacity 而重試的時間不開機、不收費（dev2 有 10 分鐘這種情況）。
- dev_table 的每題時間先假設與 dev_overlap 相近（dev2 中位 8.6 s）。

## 七、PM 開跑順序（11/25 白天；主機最晚 19:13 開機、job 最晚 19:23 開始）

順序：**dry-run → 開機 → 啟動**。dry-run 會檢查時間，不碰任何主機。

```bash
cd /data/Dexmart/rag
git -C /data/tmp/dx/data1 log --oneline -1          # 應為 e27354f
# 1. 開機前：本機全部檢查＋時間（最後一行應為 "data1 dry run passed"，並印出最晚開機時間）
FLOW1_REPO=/data/tmp/dx/data1 bash flow1s2_launch.sh --upd1 --gpu1 --data1 --dry-run 21:00 150
# 2. 開機與 SSM port forwarding：依 docs/GPU-RUNBOOK.md 第 35、60 行（127.0.0.1:2222），與 dev2 相同
# 3. 啟動（被拒時會自動關主機並印出 stop-instances 指令）
FLOW1_REPO=/data/tmp/dx/data1 bash flow1s2_launch.sh --upd1 --gpu1 --data1 21:00 150
```

- 成功時最後一行是 `data1 launched (commit e27354f…, deadline 21:00 Taiwan, cap 150 min); watcher log: /data/Dexmart/rag/gpu_job/data1/watch.log`。
- 啟動被拒時：看輸出的拒絕原因，並用印出的 `stop-instances` 指令與 `describe-instances` 確認主機已停。只有「a job is running」時不關機，那個 job 會自己關。
- 若 worktree 不在：`git worktree add --detach /data/tmp/dx/data1 e27354f && ln -s /data/Dexmart/rag/index_mvp3 /data/tmp/dx/data1/index_mvp3 && ln -s /data/Dexmart/rag/index /data/tmp/dx/data1/index`。
- 主 repo 有未提交的 `eval/facttable1/*.py`，所以不能直接在主 repo 啟動（啟動器會以 uncommitted changes 拒絕）。一定要用 worktree。
- 跑完確認停機：watcher 會回報 state 直到 stopped；之後再用 `AWS_PROFILE=isaac aws ec2 describe-instances` 確認一次 `stopped`，並記錄時數。
- 已知限制：啟動的最後一步 ssh 若在 job 已啟動後才斷線，啟動器仍會走關機路徑，這一場就會中斷（不會多花錢，但要重跑）。

## 八、跑完之後（本機，不需 GPU）

```bash
cd /data/Dexmart/rag
DEXRAG_MVP=3 python3 eval/flow1/data1_report.py      # 預設 --run gpu_job/data1/out --prev gpu_job/dev2/out --prev-commit dacc7ab
```

產出：
- `gpu_job/data1/report/data1_report.{json,md}`，內容包括：
  - 各題組的機械計數（狀態、缺題、錯誤、延遲）。
  - 索引是否等於 `data1_index.json`，以及編碼證據（第一列 `load_s`、job.log）。
  - hazard 機械計數。
  - dev_sel R1–R4，用 `dev2_report.sel`。
  - dev_overlap 的 gold 頁、陷阱頁命中。
  - dev_table 的 gold 頁、干擾頁命中，以及答案值、干擾值是否出現在回覆（只是字串檢查，不是判決）。
- `gpu_job/data1/report/{dev_proto,dev_neg}/`，由 `eval/proto/gpu_report.py` 產出。
- `gpu_job/data1/judge_input/`，給兩位盲評，不含版本名稱：

  | 檔案 | 內容 |
  |---|---|
  | `dev_table.jsonl` | 新題組，全部 40 題 |
  | `dev.changed.jsonl`、`dev_proto.changed.jsonl`、`dev_neg.changed.jsonl`、`dev_overlap.changed.jsonl`、`dev_sel.changed.jsonl` | 與 dev2 比：dev2 沒有的題目、**題目文字**改過、**答案鍵**改過、或**回覆文字**不同 |

  - 「答案鍵改過」的判定：題目列（不含 `notes`）與 `dacc7ab` 追蹤的版本不同，或與 dev2 評審實際拿到的列（`gpu_job/dev2/judge_input/<列>.jsonl` 內嵌的欄位；評審列沒有 `lang`，只比對評審有拿到的欄位）不同。
  - dev2 之後實際改過的題目（離線逐欄比對 `dacc7ab`→HEAD）：
    - do-018：key、gold、expected。
    - dp-025、dp-076、dp-078：expected，其中 dp-076、dp-078 也改了 gold。
    - dn-002～dn-008：expected。
    - dn-015：gold。
    - dn-031：題目文字。
  - 這 13 題就算回覆與 dev2 逐字相同，也一定送評。dev_sel、dev150 等沒有改。
  - dev_proto／dev_neg 的既有判決來自 S3b 場（aa54a7d）；aa54a7d→dacc7ab 之間這兩組沒有 commit，所以比對基準相同。
  - 沒列出的題目代表題目、答案鍵、回覆三者都與 dev2 相同，沿用該回覆既有的判決。
  - **缺題不能沿用**：本場沒有列、或列是錯誤（硬停截斷、模型端點連不上）的題目記為 `missing`，列在報告 `changed_vs_dev2.<列>.missing_ids`，不進評審檔，也不沿用 dev2 的判決；要重跑或照實報缺。
  - 冒煙（拿 dev2 輸出當本場）：changed 檔正好是上述 13 題（dev_overlap 1、dev_proto 3、dev_neg 9），其餘 0。

## 九、離線驗證（本機實測；不是 GPU 結果）

| 檢查 | 結果 |
|---|---|
| `bash -n` 兩支腳本 | 通過 |
| shellcheck 0.11 | `flow1s2_launch.sh` 3 則、`gpu_flow1.sh` 2 則，全是 HEAD 既有警告；新程式 0 則 |
| `python3 -m unittest discover -s eval/flow1 -p 'test_*.py'` | 審核修正後 96 通過（`test_job.py` 48：停機路徑、主機端失敗關機、exit 3 不關機、dry-run 估時、deadline 分鐘、scp 前重算、`FLOW1_NEED_MIN`、缺題）；修正前 92；舊模式的 37 個測試在新腳本上原樣通過 |
| 實際 dry-run（worktree `3ec7499`；審核修正後 `56d427c` 在 20:21 依時間正確拒絕，另以假時鐘 09:00 跑完整流程通過） | 通過：索引等於 proof、六列與題數、估時 97 分、pack 與 engine 一致（`engine files equal the packed commit`）、上傳清單檢查通過，沒有連線或上傳 |
| 主機索引檢查模擬 | 把 `upd1_index.tgz` 解到新目錄跑 `sha256sum -c`，45 檔全部 OK；改一個檔即 FAILED。包內 chunks 雜湊 `72389781…`，沒有向量快取 |
| 引擎 CPU 冒煙 | 在解開的 `3ec7499` engine 上，用假編碼器、假 reranker 載入 DemoEngine：1834 段，9.6 s；dev150 5 題＋dev_table 5 題都取到段落，dt-003 帶 3 筆 Lookup 列。排序沒有意義，只證明新索引能被引擎載入 |
| 報告腳本冒煙 | 拿 dev2 的真實輸出同時當本場與前一場：數字與 `gpu_dev2.result.md` 一致（dev150 answer 121／abstain 15／clarify 14；dev_sel correct 16、partial 1、handoff 23，R1/R2/R4/FN 0；dev_overlap gold 命中 14＋8、陷阱 do-029）；changed 檔正好是題目或答案鍵改過的 13 題；舊索引的 chunks、lookup、spec 正確判為「不等於 data1 proof」 |
| CAN guard | 第一版用 stdin 餵 Python（`python3 - <<PY`），guard 因此掃整份腳本並拒絕。已改成具名腳本 `data1_index_check.py`，指令本身沒有改寫；之後 dry-run 由 guard 放行，代表 PM 在 Claude 裡也能執行 |

**尚未驗證（要等 GPU 場）**：
- 主機上的 `sha256sum -c` 與 LINK 步驟。
- `FLOW1_DATA1` 在真實主機上的快取檢查與紀錄。
- 編碼實際耗時；dev_table 的延遲。
- 自行關機與 watcher 抓取（流程與 dev2 相同，未改）。

## 十、審核

需要 `reviewer`：啟動器、主機 job 與報告程式都有改動。範圍是 `flow1s2_launch.sh`、`gpu_flow1.sh`、`eval/flow1/{upload_check.py,data1_index_check.py,data1_report.py,data1_index.json,test_job.py}`，commits `90c4980`、`96d1649`、`3ec7499`、`becf890`；審核（`reviews/2026-11-25-gpu-data1-launcher.md`）的 🔴×1、🟡×3 已在 `56d427c`、`3a5f704` 修正；複審（`-r2.md`）的新 🔴 已在 `e27354f` 修正，待再審。
