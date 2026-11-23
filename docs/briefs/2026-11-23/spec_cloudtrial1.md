# Cloud-Trial-1 規格草稿（2026-11-23，Opus 起草，未經 fable-planner 挑戰）

起草範圍：只讀程式與紀錄。沒有跑任何會載入模型的程序，沒有碰 GPU 或 AWS，沒有改程式，也沒有 commit。
流程程式以 `/data/Dexmart/rag-flow1`（分支 `flow1`，3e6b90b）為準；語料、`deploy/` 與 Prod-1 Result 以 `/data/Dexmart/rag`（master）為準。兩邊今天合併，本規格以合併後的樹為準。
行號是 2026-11-23 讀到的版本。合併後要重新核對。

---

## 1. 目的與依據

**目的**：把採用版回答流程（Flow-1 控制器第二版）、新版手冊的索引和 Prod-1 服務外殼打包成一個安裝包，裝到公司現有的 AWS 上，讓內部同仁試用一個月。試用期間記錄每一題的使用情況，產出每日報表，並估出每月費用，讓操作員能決定要不要繼續、要用哪種開機方案。
本階段只交付「可以開給人用的東西」。真正開放給同仁要等 Gate-2 PASSED，並且操作員核准費用、試用名單和網路存取範圍（`docs/PLAN-golive-2026-11-23.md`：「階段 5 的開發……要等 Gate-2 PASSED 才開機器給人用」）。

**依據**

- 操作員 2026-11-23（TASKS「等你決定」(2)）：「新索引裝進新系統並打包給雲端試用一個月、看使用量」。
- 操作員 2026-11-23（TASKS 斷點）：「AWS 公司已經在使用這服務了」。所以 Cloud-Trial-1 用公司現有的 AWS，預算等規格出來再問。
- 路線表第 5 列（PLAN-golive）定了完成條件：
  - 打包後可以一鍵安裝；
  - 公司帳號登入；
  - 答不出來時轉人工（最小版工單）；
  - 每題記錄問題、有無回答、耗時、使用者評價；
  - 每日使用量報表；
  - 每月費用估算。
  - 要操作員做的事：「核准費用與試用名單」。
- 操作員 2026-11-04（Prod-1 Basis）：
  - 使用者先是內部客服與業務，同仁看過答案再回覆客戶；
  - 以公司 Google 帳號登入；
  - 要有工單。
- 決策 2026-10-23「正式系統不外傳」。操作員 10-26 準則一（PROJECT_CONTEXT:208）：公司資料只能送到不拿來訓練的地方，公司 AWS 在允許範圍內。
- 量測數字
  - Prod-1 全場（d0ef4e9，11-11，`gpu_job/prod1/`）：十個階段全部完成。
    - 安裝 4.5 分（主機已裝過的情況），啟動 50 秒；
    - 演練：vLLM 停掉時回 503，45 秒後恢復；worker 被殺掉後 25 秒恢復；超過預算回 504；
    - 一位使用者 p50 5.3 秒、p95 7.8 秒；兩位 p95 15.4 秒；八位時有 532 個 `rejected_busy`（佇列深度 4）；
    - 浸泡 30 分鐘，341 題，0 錯誤；
    - 雜湊鏈 10,749 筆，0 錯誤；遮蔽測試通過。
  - Flow-1 封存題（舊語料）：中位 5.63 秒、p95 13.17 秒。依路徑分：finish 6.34／10.84 秒；diagnosis 47.21／74.98 秒；sizing 29.02／30.01 秒。
  - 價格來源 `eval/results/Gen1_prices.json`，東京 on-demand，2026-10-29 抓取：
    - g6e.2xlarge US$3.25168／h；
    - g6e.xlarge US$2.699／h；
    - g6.xlarge US$1.1672／h；
    - gp3 US$0.096／GB-月。
    - 檔案本身的假設是一個月 730 小時，上班時間 242 小時（11 h × 22 天）。
- 已知待修（TASKS 斷點 11-11「待修小事」）：
  - worker 重啟期間，使用者看到 500；
  - `deploy/tests/test_e2e` 受時鐘影響。

---

## 2. 現況：服務外殼做到哪裡

### 2.1 一題怎麼走（t48 後端，合併後）

1. 瀏覽器載入 `demo/static/index.html`（`deploy/app.py` 的 `home`，t48 時直接送這頁）。頁面從 `/api/session` 取得 CSRF，再呼叫 `POST /api/ask`（index.html:786-810）。
2. `deploy/app.py` `handle_t48`（master:410-497）依序做這些事：
   - 輸入檢查：NFKC、500 字、`mode`、`state`；
   - 確認使用者等級是 L3；
   - 限流；
   - 透過 `worker.ask(workers["L3"], …, timeout=budget+10)` 交給 worker。
   - 在 flow1 上，沒帶 `mode` 時是 `auto`，預算 240 秒（`deploy/config.py` `T48_MODES`、`T48`）。
3. `deploy/worker.py` `T48Pipeline`：先做 `resolve_followup_question`，再呼叫 `engine.ask(q, None)`。這一步由 Flow-1 控制器決定走 finish、selection、sizing、diagnosis、ask_product、handoff 或 business。
4. 回到 web 端後寫一筆 `kind: "request"` 紀錄，進入雜湊鏈（`logstore`）。這筆紀錄是 schema 3（flow1 `T48_SCHEMA = 3`），欄位如下：
   - `user{username, display_name}`、`role`、`client_ip`、`ts_start`、`ts_end`；
   - `question`、`question_asked`、`mode`、`route_kind`、`outcome`、`flow{next, reason}`；
   - `reply`、`claims[{text, doc_id, pages, quote}]`、`chunk_ids`；
   - `latency_ms{…, total_ms}`、`model`、`release_id`、`pii_flag`。
   - `outcome()`（master:406）的規則：`route == "business"` 時記 `business`，否則記 `status`。
5. 錯誤對應：`T48_HTTP = {"error_llm": 503, "error_timeout": 504, "error_internal": 500}`。worker 連不上時，`error_class` 是 `WorkerUnavailable`，不在這張表裡，所以落到 500 `error_internal`（master:466-491）。**這就是「worker 重啟期間 500」的成因。**

### 2.2 已具備

| 功能 | 在哪 | 證據 |
|---|---|---|
| 個人帳號（scrypt 雜湊）、會期、CSRF、鎖定、角色 `staff/curator/rd/admin`、等級 | `deploy/auth.py`（`add`、`set-level`） | Deploy-1、Prod-1 測試 |
| 每題完整紀錄（雜湊鏈＋錨點） | `deploy/logstore.py`、`deploy/anchor.py` | Prod-1：10,749 筆 0 錯 |
| 按人或按題遮蔽 | `deploy/redact.py person`、`logstore.redact` | Prod-1 9e |
| 回饋 API：讚／倒讚、更正文字、分類 | `app.py` `handle_feedback`、`POST /api/feedback` | Deploy-1 item 18 |
| 不可變版本與回退 | `deploy/release.py build/verify/switch/list`（`current`／`previous`） | Prod-1 演練 |
| 開機時核對 pin 住的檔案雜湊 | `release.py` `T48_CODE`、`T48_DATA`、`T48_PROMPTS` | Prod-1 step (c) |
| 每日報表（只有數字）、備份（保留 35 天）、還原 | `deploy/ops.py daily/backup/restore` | Deploy-1 |
| 管理員指標 | `/admin`、`/api/admin/metrics`（只有當天） | Deploy-1 item 25 |
| t48 安裝路徑（vLLM、worker、web、計時器、nftables 讓 dexrag 只能對外連 loopback、ufw 限子網段） | `deploy/install/install.sh --backend t48`、`deploy/install/t48/*.service` | Prod-1 11-11 在主機跑到 exit 0 |
| 主機上的整場驗收驅動 | `gpu_prod1.py`＋`gpu_prod1.sh`（十個階段、可續跑、會自己關機） | `gpu_job/prod1/` |
| 健康檢查 | `/healthz`、`/readyz`（vLLM `/v1/models`） | Prod-1 item 6 |

### 2.3 缺少（本階段要補，或列為這次不做）

1. **不是一鍵安裝，也不能裝在乾淨主機上。** 實際情況如下：
   - `install.sh --backend t48` 需要**事先建好的** CUDA vLLM venv（`--llm-venv`）和**事先放好的** HF 快取（`--hf-from`），它只負責複製（install.sh:33-34、141-201）。
   - Isaac 主機沒有 `python3-venv`，vLLM venv 裡也沒有 pip（TASKS 11-11 主機備忘）。
   - `gpu_prod1.py` 寫死了幾樣東西：
     - 2997be4 的還原樹 `/home/ubuntu/rag`；
     - 舊 Fact-4 索引的 `CHUNKS_SHA`（`p_preflight` 會拒絕其他索引）；
     - `MODEL_NAME = "qwen3.6-27b-int4"`、`WEB_PORT = 8800`；
     - 必須提供 `--sealed-questions`（206 題）。
   - `deploy/acceptance.py` 是 Deploy-1 搜尋模式／iGPU 的驗收，不適用 t48。
2. **開機後服務不會自己起來。** t48 的單元只用 start、沒有 enable（install.sh:276-288 註解：「enabling is a go-live step」）。採用上班時間自動開關機的方案時，主機開機後沒有服務。
3. **轉人工完全沒有實作。** `deploy/tickets.py` 不存在，Prod-2 的 Result 是空的，`index.html` 和 `deploy/app.py` 都沒有 `ticket` 字樣。
4. **頁面沒有接回饋。** flow1 的 `demo/static/index.html` 裡 `feedback` 出現 0 次。另外，`Index.hits` 讀的是 `hits`，但 t48 紀錄只有 `chunk_ids`，所以 t48 上帶 `cited_wrong` 的回饋一律被拒（Prod-2 Fable 11-10 已指出）。
5. **每日報表的欄位不夠。** `ops.daily`（ops.py:145-178）只有：
   - 總題數與各 status 計數；
   - 回饋數與倒讚數；
   - 錯誤率、雜湊鏈檢查結果。
   - 缺少：使用人數、回答率、耗時分佈、依流程分的計數、答不出來的題目清單。
   - `/api/admin/metrics` 只看當天。
6. **沒有 Google 登入**（Prod-3 未開始；需要 IT 的 OAuth client）。另外，nftables 規則讓 `dexrag` 只能對外連 loopback（install.sh:238-251），OIDC 換 token 需要對外連線，跟這條規則衝突。
7. **沒有大量開帳號的方法，也沒有讓使用者自己改密碼的功能。** `deploy.auth` 只有 `add`（密碼從 stdin 一次一個）和 `set-level`。`app.py` 沒有改密碼的路由。
8. **DEMO 頁沒有個資提醒。** Deploy-1 的 `NOTICE` 只出現在 Jinja 的 `ask.html`。
9. **日誌沒有自動到期刪除。** 只有備份 35 天後刪除；O2（保存期限）還沒決定（deploy/README.md:114）。
10. 已知小問題：worker 重啟期間回 500（2.1 第 5 點）、`test_e2e` 受時鐘影響。
11. **主機條件。** 現有唯一的主機 `i-0c69a8517c63b94f1`（g6e.2xlarge）有以下限制：
    - 它是 Isaac 共用 DCV 工作站，一次只能一人使用；
    - 每天 22:00 由 IT 排程自動停機；
    - 8443 是遠端桌面使用的 port；
    - 我們的角色只能 start／stop，不能開新機器、不能 `ssm:SendCommand`、不能查費用（`ce:GetCostAndUsage` denied，PENDING-DECISIONS:54）。

### 2.4 問題出在哪一步（對本階段而言）

回答品質由 Truth-1、Select-1、Answer-1、Gate-2 負責，本階段不處理。本階段的缺口在「部署」和「營運紀錄」兩步：

- **部署**：安裝依賴手動準備好的主機（2.3 第 1、2、11 點）。
- **營運紀錄**：
  - 資料都已經記下來，但沒有彙整成每日報表（2.3 第 5 點）；
  - 使用者評價和轉人工沒有入口（2.3 第 3、4 點）。

---

## 3. 需求條文

共 16 條，分 A–G 七組。標「新檔」的是本階段要建立的檔案，名稱是提案，不是 repo 裡已經存在的檔案。

### A. 一鍵安裝包

**CT-1 安裝包內容。** 新檔 `cloudtrial/pack.sh`，在本機產生 `cloudtrial-<commit>.tgz`，內容如下：

- `release.T48_CODE` 列出的程式碼，從乾淨的 checkout 取出，附 `deploy/.source_commit`；
- `release.T48_DATA`（`index_mvp3/`、`index/spec_v3.jsonl`、`index/graph1.jsonl`、`index/cases.jsonl`、`index/lookup_v3.jsonl`），取自 Update-1 在新版手冊上建好、並通過回歸的那一份；
- `T48_PROMPTS`；
- 一份 `manifest.json`，內容包括：
  - 每個檔案的 sha256；
  - `release.engine_models(model_name)` 列出的三個模型（answer／embedding／reranker）的 repo 和 revision；
  - vLLM venv 的套件凍結清單。凍結清單的來源是 Prod-1 主機上的 `/opt/dexmart-rag/venv-llm.freeze.txt`（install.sh 第 4 步會寫）。本機目前沒有副本（`gpu_job/prod1/` 下找不到），所以**來源是 `UNKNOWN`**，要在第一場 GPU 時取回。
- 模型權重不放進包裡：19 GB 以上的權重留在 HF，由 CT-2 下載並對 sha。
- 包裡**不得**含有封存題、`reviews/`、PDF 或 git 歷史（比照 install.sh 第 3 步的排除規則）。

驗收：

- `bash cloudtrial/pack.sh --check <tgz>` 重新計算 sha，結果和 manifest 一致，exit 0；
- `tar tzf` 的清單和 `holdout_|-sealed|reviews/|\.pdf$` 比對，0 筆符合；
- 新增的 CPU 單元測試：拿掉 `T48_DATA` 中任何一個檔案，`--check` 就 exit 1。

**CT-2 乾淨主機一鍵安裝。** 新檔 `cloudtrial/install_all.sh`。operator 以 root 執行一次：

```
sudo bash install_all.sh --pack cloudtrial-<commit>.tgz --host <name> --ip <IP> --subnet <CIDR> --web-port <port>
```

它依序做這些事：

1. 檢查 NVIDIA 驅動：`nvidia-smi` 要能執行，顯示記憶體 ≥ 44 GiB。驅動與 AMI 本身**不由本腳本安裝**。乾淨主機要用哪個 AMI 是 `UNKNOWN`，要問 IT（見 §8）。
2. 補齊系統套件：`python3-venv`、`nftables`。
3. 依凍結清單建立 vLLM venv，**附 pip**。
4. 把三個模型下載到 `/var/lib/dexmart-rag/hf-cache/hub`，指定 revision 並核對 sha。
5. 呼叫現有的 `deploy/install/install.sh --backend t48 --llm-venv … --hf-from …`，這一步不改它的行為。

驗收：

- 在一台沒有我們任何檔案的 GPU 主機上 exit 0；
- 再跑一次也 exit 0（冪等），而且不會重新下載權重；
- 第一場 GPU 量測並回報總分鐘數。
- 如果 11/26 沒有乾淨主機，就在 Isaac 主機上清掉 `/opt/dexmart-rag`、`/var/lib/dexmart-rag`、`/etc/dexmart-rag*.env` 和 `/etc/systemd/system/dexmart-rag-*` 後再跑，結果**標「非乾淨主機」**，不算 CT-2 通過。

**CT-3 開機即服務。** `install.sh` 的 t48 路徑新增旗標 `--enable-at-boot`，加上這個旗標時會：

- `systemctl enable` vLLM、web、`worker@L3` 和各計時器；
- 確認 `dexmart-rag-backup.timer`、`dexmart-rag-daily.timer`、`dexmart-rag-docgap-*.timer` 都已經是 `Persistent=true`（已讀過：是）。新增的計時器也要設 `Persistent=true`。

驗收：

- 在主機上執行 `sudo reboot`；
- 從開機到 `GET /readyz` 回 200 的秒數由 CT-4 量出並回報（本機目前沒有冷開機的數字，所以秒數是 `UNKNOWN`）；
- 門檻建議 ≤ 15 分鐘，量到之後由操作員決定。

**CT-4 驗收腳本。** **直接在 `gpu_prod1.py`／`gpu_prod1.sh` 上加旗標，不另寫新的驅動程式。** 原因：現有的續跑、關機 trap、截止時間邏輯經過兩輪審查和多次主機修正，複製一份就要重新踩一次。新增的旗標：

- `--no-sealed`：不要 `--sealed-questions`，也不跑 `regress_sealed`；
- `CHUNKS_SHA` 改成從 CT-1 manifest 讀，不寫死；
- `--model-name`、`--web-port`：預設值是現有的 `MODEL_NAME`、`WEB_PORT`；
- 加一個 `--pack` 模式：preflight 改用 CT-2 的 `install_all.sh`，不再依賴 2997be4 還原樹 `/home/ubuntu/rag`。

既有的 Prod-1 測試（`deploy/tests/test_prod1_job.py`）不得變紅。

階段：preflight → install（CT-2）→ start → egress → smoke → drills → reboot → load → features → log。

- **smoke**：dev150 走 `POST /api/ask`，HTTP 200 要 150／150。答題數和 Update-1 回歸場次（同 commit、同索引）比較，差距 ≤ 2（Fact-2 的規則）。改變的回覆**不重新評審**，只列出題號。
- **drills**：
  - vLLM 停掉 → 503 `error_llm`；
  - worker 被殺 → **503 加上 `Retry-After`**（CT-15）；
  - 超過預算 → 504；
  - 每項演練之後，下一題都要回 200。
- **reboot**：CT-3 的開機到可用秒數。
- **load**：1、2、4 位使用者各 3 分鐘，回報 p50／p95 和 `rejected_busy`。
- **features**：用合成帳號跑一次：
  - 登入；
  - 問一題會拒答的題目 → 出現轉人工按鈕 → 建立工單 → 處理人回覆 → 提問人看得到；
  - 按讚／倒讚並留意見；
  - 產出每日報表，數字和這場送出的題數一致。
- **log**：`logstore.verify` 0 錯誤；遮蔽一題後通過 Prod-1 item 5 的 8 字子字串測試；`deploy.release verify` ok。

驗收：

- `gpu_job/cloudtrial/summary.json` 每個階段都是 `complete`，`required_met` 為 true；
- 主機最後是 `stopped`，並已確認。

**CT-5 回退（版本）。** 回退沿用 `deploy.release switch <previous>`。安裝包要保留上一版的 release 目錄，以及上一版的 `index_mvp3/`：

- 每個 release 自帶一份 data 副本；或
- 每個 release 自帶一個帶 sha 的目錄。

兩種做法由開發者擇一，並寫進 README。

驗收：在 CT-4 的 drills 裡用兩個 release 演練「切到上一版 → 問 10 題（dev150 的前 10 個 id）→ 切回來 → 再問 10 題」，四段都是 200，回報切換秒數。

### B. 登入

**CT-6 每人一個本地帳號（最小可行），並說明取捨。**

| 方案 | 使用人數、按人統計、按人遮蔽 | 回饋與「我的紀錄」 | 開發量 | 需要 IT |
|---|---|---|---|---|
| 共用通行碼 | **無法統計**（所有人都是同一個 username） | `handle_feedback` 以 `index.owner == username` 判斷回饋是不是本人的；共用帳號時任何人都能對任何題回饋，「我的工單」也會混在一起 | 小 | 否 |
| **每人一個本地帳號（建議）** | 可以 | 可以（現有功能） | 只要補大量開帳號 | 否 |
| 公司 Google 登入（Prod-3） | 可以 | 可以 | 要 OIDC，還要在 nftables 開例外 | 需要 OAuth client 和網域 |

建議：每人一個本地帳號。要補的只有一項：`deploy.auth` 新增子命令 `add-bulk <csv>`，CSV 欄位是 username、顯示名稱。這個子命令：

- 為每人產生 16 字元的隨機密碼，寫進 0600 檔案，由操作員發給同仁；
- 每建立一個帳號就寫一筆 `audit_append`（kind `user_add`）。

使用者自己改密碼列為「這次不做」。替代做法：管理員用 `add-bulk --reset <username>` 重發密碼。

驗收（CPU 單元測試，加在 `deploy/tests`）：

- 3 列 CSV → 建立 3 個帳號、3 筆 audit、密碼檔權限 0600；
- 用重複的 username 再跑一次，該列拒絕，其他列不受影響；
- 新密碼可以通過 `/login`。

### C. 轉人工（最小版）

**CT-7 轉人工最小版＝Prod-2 的子集。** 只做 Prod-2 的以下條文，條文原意不改：

- **item 1(a)(b)**：
  - 任何回覆都可以一鍵建立工單；
  - 回覆無法作答時，頁面主動「提議」建立工單，但不會自動建立；
  - `handle_t48` 在回應裡加一個欄位 `ticket_offer`，值由 `outcome()` 旁邊的一個函式算出：
    - `abstain` → `engineering`；
    - `business` → `sales`；
    - `outcome == "answer"` 且 `flow.next == "handoff"` → `engineering`（Flow-1 item 9 的 Fable 11-11 裁定）；
    - 其他 → `null`。
  - 一個 `request_id` 只能有一張工單；
  - 工單編號格式 `T-YYYYMMDD-NNN`；
  - 狀態：`created`、`answered`、`closed`、`reopened`。
- **item 2**：工單事件寫進現有的雜湊鏈，事件帶 `request_id`、`user`（提問人）、`actor`；`ticket_note` 和 `ticket_answer` 加進 `logstore.REDACTABLE` 和 `redact.FIELDS`；關帳期間寫入回 503。
- **item 3 縮小版**：
  - Jinja 頁「我的工單」；
  - **一個**處理佇列，給 `rd` 和 `admin` 用，工程和業務兩類都在這裡；
  - 不新增 `sales` 角色，也不做 `set-role`。
- **item 4**：提問人只看得到自己的工單；處理人每看一張工單就寫一筆稽核事件；L3 規則照舊。
- **item 8**：工單文字的遮蔽跟著題目一起。

新程式放在新模組 `deploy/tickets.py`，由 `create_app` 掛載。`index.html` 只改一個自成一塊的區段（Prod-2 Fable 11-10 的檔案規則）。

本階段不做：寄信、案例匯出、`sales` 角色、`set-role`、徽章輪詢。

驗收（CPU，`FakeEngine`，不載入引擎）：

- 完整流程跑通：提問 → 拒答 → 建工單 → 處理人回覆 → 提問人看到 → 關閉 → 重開；
- 兩個請求同時建立同一題的工單 → 只有一張；
- 其他提問人看不到；`staff` 角色進不了佇列；
- 遮蔽後 `ticket_note` 顯示「[redacted]」；
- `logstore.verify` 0 錯誤；
- 引擎等價測試（`deploy/tests/engine_t48.py`）跑一次，除了 `ticket_offer` 這個 key 之外不變。

**CT-8 讚／倒讚＋意見。** 實作 Prod-2 item 7 的一部分：

- `index.html` 每個助理泡泡下方加 👍／👎，倒讚時可以填意見，寫進現有的 `correction_text`（上限 2000 字），送到現有的 `POST /api/feedback`。
- 不送 `cited_wrong`。
- `Index.add` 對 schema ≥ 2 的紀錄改讀 `chunk_ids`，填進 `index.hits`。
- 倒讚的意見框旁邊提供「建立工單」（CT-7，共用同一個 `request_id`）。

驗收（CPU）：

- 讚 → 200，出現一筆 `kind: feedback`；
- 對別人的 `request_id` 回饋 → 404；
- 2001 字 → 413；
- 一份混合 schema 1 和 3 的日誌，餵給 `/history`、`metrics`、`docgap rd`、`logstore.verify`，都不出錯。

### D. 使用量紀錄

**CT-9 每題紀錄欄位（以現有紀錄為主，只補缺的）。** 下表列出每個要求欄位對應到哪裡，並由測試固定下來：

| 要求 | 來源欄位 | 狀態 |
|---|---|---|
| 時間 | `ts_start`、`ts_end` | 已有 |
| 使用者 | `user.username`、`user.display_name` | 已有 |
| 問題 | `question`；接續題合併後的問題在 `question_asked` | 已有 |
| 走哪個流程 | `flow.next`（schema 3）＋`route_kind` | 合併 flow1 後就有 |
| 有無回答 | `outcome`：answer／clarify／abstain／business，或錯誤類別 | 已有 |
| 耗時 | `latency_ms.total_ms`（web 端量）；引擎內部各段在 `timings` | 已有 |
| 引用文件 | `claims[].doc_id`、`claims[].pages`；`chunk_ids` | 已有 |
| 使用者評價 | `kind: feedback` 紀錄，用 `request_id` 對應：`rating` up／down，`correction_text` | API 已有，頁面要接（CT-8） |
| 轉人工 | 工單事件，用 `request_id` 對應 | CT-7 |

驗收：在 `deploy/tests` 新增一個測試，用 `FakeEngine` 跑完一題，檢查紀錄裡上表每個欄位都存在（不適用時值是 None），而且和回饋、工單都能用同一個 `request_id` 串起來。

**CT-10 每日報表。** 擴充 `deploy.ops daily`。一律用 `--date` 指定日期（台灣日），不讀「今天」（避免像 `test_e2e` 那樣受時鐘影響）。報表內容：

- 提問數：`kind: request`，扣掉 `rejected_input`；
- 使用人數：不重複的 `user.username`；
- **回答率**（兩種都列）：
  - **引擎回答率**＝`outcome == "answer"` 的題數 ÷ 引擎有回覆的題數（`status == "ok"`）。這和上線門檻的 Fact-2 `answered()` 一樣只看 outcome，所以可以拿來和 95 % 比。
  - **使用者端回答率**＝`outcome == "answer"` 的題數 ÷ 提問數，分母包含錯誤與 `rejected_busy`。
  - 另外列出各類計數：clarify、abstain、business、「已回答但附轉人工」（`outcome == "answer"` 且 `flow.next == "handoff"`，**另列，不從回答裡扣掉**），以及錯誤（`error_llm`／`error_timeout`／`error_internal`／`rejected_busy`／`rejected_rate`）；
- 耗時分佈：`total_ms` 的 p50、p90、p95、最大值，以及分桶（< 10 s、10–30 s、30–60 s、> 60 s），並按 `flow.next` 分開列；
- 讚與倒讚數；
- 當天新建、已回覆、仍開著的工單數；
- **答不出來的題目清單**：`outcome ∈ {abstain, clarify}` 或 `flow.next == "handoff"` 或錯誤類別的題目。報表檔裡**只放** `request_id`、時間、`outcome`、`flow.next`、引用的 `doc_id`，**不放題目文字**。題目文字只顯示在新頁面 `/admin/unanswered?date=`（限 `admin` 角色，每次查看都寫稽核事件），這一頁也提供 CSV 下載。

另加試用期總表：`deploy.ops trial-summary --from YYYY-MM-DD --to YYYY-MM-DD`，加總上面的數字，並列出每週的使用人數。

驗收（CPU）：

- 一份合成日誌，事先算好預期值，報表數字逐項相符。例子：20 題、4 人；引擎有回覆 19 題（answer 15，其中 2 題附轉人工；abstain 2；clarify 1；business 1）；`error_internal` 1 題。預期值：
  - 引擎回答率＝15／19＝78.9 %；
  - 使用者端回答率＝15／20＝75.0 %；
  - 已回答但附轉人工 2；
  - 答不出來清單 6 列：abstain 2、clarify 1、附轉人工 2、錯誤 1；
- **補報前一天**：日報表的單元目前執行 `python -m deploy.ops daily`，不帶日期（`dexmart-rag-daily.service`），計時器在 22:45 觸發，而且 `Persistent=true`。在 B／C 方案或 Isaac 主機（22:00 停機）上，計時器會在隔天開機後才補觸發，報出的是「今天」幾乎空白的一天，前一天則永遠漏報。改法：單元改成補出每一個「有紀錄、但還沒有 `daily-<date>.txt`」的已結束台灣日。CPU 測試：模擬計時器在隔天 08:05 觸發，要產出前一天的報表，而且不重複產出；
- **開機時數**：新增一個小單元，把開機和關機時間寫進 state root（`<state>/run/uptime.jsonl`），每日報表印出當天的開機時數（給 CT-12 用）。CPU 測試：餵兩段開機區間，時數相符；
- 報表檔與 `trial-summary` 輸出裡，不能出現任何題目、回覆、意見中長度 ≥ 8 字的子字串（比照 Prod-1 item 5 的測試）；
- `/admin/unanswered` 用非 admin 帳號存取 → 403。

**CT-11 個資與保存。**

**(a) 紀錄裡有哪些個資**：

- 帳號與顯示名稱；
- `client_ip`；
- 題目、意見、工單文字裡，同仁可能貼上的客戶資料（`pii_flag` 已經會標記）。

**(b) 提醒**：DEMO 頁頂部固定顯示 Deploy-1 的 `NOTICE` 文字（「請勿貼上客戶個人資料」那一句），工單對話框重複一次。

**(c) 保存**：

- 日誌留在試用主機的 EBS 上（公司 AWS 帳號內，不外傳）；
- 備份照現有規則保留 35 天，同一顆磁碟。
- 保存期限由操作員決定（O2；見 §8）。建議值：試用結束後 90 天內，由操作員決定刪除，或用現有的 `deploy.redact person` 逐人遮蔽。
- 整段刪除舊日誌（`purge-before`）**列為這次不做**（§4）。原因：刪掉開頭的日誌段，會讓雜湊鏈的 checkpoint 斷掉，`logstore.verify` 要改成接受截頭的鏈，風險高；而且要到試用結束 90 天後、O2 決定了才需要。

**(d) Claude agent 不讀試用主機的 state root**（O7 deny 規則由操作員設定）。

**(e) 試用期間每週檢討真實題目時**，先在主機上以 `curate.deidentify` 去識別，再交給任何 AI（PROJECT_CONTEXT:213）；要不要這樣做由操作員決定（§8）。

驗收（CPU）：

- `index.html` 裡有 `NOTICE` 的文字（字串比對測試）；
- 用 `deploy.redact person` 遮蔽一位合成使用者後，日誌、工單、報表檔都通過 Prod-1 item 5 的 8 字子字串測試，`logstore.verify` 0 錯誤。

### E. 費用

**CT-12 每月費用估算（估計值，不是報價）。**

假設：

- 東京 on-demand 價格，取自 `eval/results/Gen1_prices.json`（2026-10-29 抓取）；
- 一個月 730 小時；
- 上班時間＝11 h × 22 天＝242 小時（該檔的假設），實際排程由操作員決定；
- EBS gp3 每 GB-月 US$0.096，**停機時也計費**；磁碟大小 `UNKNOWN`，下表以 200 GB 試算（約 US$19.2／月）；
- 不含：Elastic IP、對外流量、ALB／VPN、快照、稅。這些金額 repo 裡沒有，是 `UNKNOWN`。

| 方案 | 機型 | 時數／月 | 主機費 | ＋EBS 200 GB | 約計 |
|---|---|---|---|---|---|
| A 全天開機 | g6e.2xlarge（L40S 48 GB、8 vCPU、64 GiB，Prod-1 量測用的機型） | 730 | US$2,373.7 | 19.2 | **≈ US$2,393** |
| B 上班時間開機（自動開關機） | g6e.2xlarge | 242 | US$786.9 | 19.2 | **≈ US$806** |
| C 較小機型 | g6e.xlarge（同一張 L40S 48 GB、4 vCPU、32 GiB）＋上班時間 | 242 | US$653.2 | 19.2 | **≈ US$672**（全天約 US$1,989） |

- C 的 32 GiB 記憶體、4 vCPU **沒有實測過**。參考數字：Prod-1 的 worker RSS 2.77 GiB，再加上 vLLM 主程序和安裝時的暖機載入。要先在 C 上跑一次 CT-4 才能選 C。
- L4 24 GB（g6.xlarge，US$1.17／h，上班時間約 US$282）**不列為方案**：HW-1 量到 27B int4 在 24／32 GB 層級、檢索常駐 GPU 的情況下載入不了；HW-2（檢索改放 CPU）沒有跑過。
- B 和 C 需要 IT 設定排程開關機，以及固定 IP（Elastic IP），否則每次開機 IP 都會變，網址和 TLS 憑證（`--ip` 寫進 SAN）會失效。
- 驗收：
  - 這張表放進 MILESTONES 的 Cloud-Trial-1；送操作員核准前，重新抓一次價格檔並更新數字；
  - 試用期間每週記錄主機實際開機時數，數字來自 CT-10 的 `uptime.jsonl`（主機上自己記錄）；`ec2 describe-instances` 只有目前狀態，沒有歷程，不能拿來算時數。實際金額由 IT 提供帳單（我們沒有 `ce` 權限）。

### F. 上線前檢查清單與回退

**CT-13 上線前檢查清單。** 新檔 `docs/cloudtrial-checklist.md`。每一項要寫證據路徑，全部打勾之後才開放給同仁：

1. Gate-2 PASSED（操作員原話）；
2. CT-4 `summary.json` 的 `required_met` 為 true，而且這一場用的是 **Gate-2 那個 commit** 打出來的包；
3. 操作員已核准費用方案、試用名單、網址與網路範圍、保存期限（§8）；
4. 帳號已建好（CT-6），密碼已發出；CA 憑證和 README「給試用同仁」那一頁已改成 t48 的內容（網址、服務時間、「本系統會產生答案，請核對引用頁」）；
5. 以試用名單外的 IP 連線 → 連不上；以名單內的帳號 → 能登入並得到答案；
6. 單元已 enable，重開機之後 `/readyz` 回 200（CT-3）；
7. 每日報表計時器已在跑，第一天的報表檔存在；
8. 備份計時器已在跑，並完成一次還原演練（`deploy.ops restore`）；
9. 確認 `dexrag` 對外只能連 loopback（egress 階段的結果）；
10. 回退演練已做過（CT-5），並指定一位聯絡人。

**CT-14 回退方式（分三級，寫進 README）。**

1. **版本回退**：`deploy.release switch <previous>`，程式和索引一起回到上一版（CT-5 量到的秒數）。
2. **停止服務**：`systemctl stop dexmart-rag-web.service`；頁面連不上，但資料保留。
3. **整台停機**：停掉 instance（`ec2 stop-instances` 是我們有的權限），EBS 保留。
   - 通知同仁的範本放在 checklist 裡。
   - 試用中止時，資料怎麼處理照 CT-11(c)。

驗收：README 有這三級的確切指令；第 1 級在 CT-4 演練過；第 2、3 級在 CT-4 結束時順帶執行過一次（job 本身就是以停機收尾）。

### G. 已知待修

**CT-15 worker 重啟期間不再回 500。**

- 在 `T48_HTTP` 加上 `WorkerUnavailable` → 503（程式裡 worker 連不上時只會產生這一個類別）；
- 回應帶 `Retry-After: 15`；
- 在 `MSG` 加一句固定訊息，例如「系統啟動中，請稍後再試」；
- 紀錄的 `outcome` 仍然寫原本的類別。

驗收：

- CPU 測試：停掉 stub worker 後送出一題 → 503，回應帶 `Retry-After`；
- CT-4 drills 的 worker 被殺那一段：0 筆 500。

**CT-16 `test_e2e` 不受時鐘影響。** 測試裡的「現在」全部由注入的時鐘提供，或固定在一個平日 10:00（台灣時間）。

驗收：

```
DEXRAG_TEST_TMP=/data/tmp/dx deploy/.venv/bin/python -m unittest discover -s deploy/tests -t .
```

在 `faketime` 或 `TZ` 改成 22:45、23:59、週六三種情況下都全部通過。如果本機沒有 `faketime`，改為直接注入時鐘的參數化測試，跑三個時間點。

**整體通過條件（建議，由操作員定）**：

- 上面這個 discover 指令全部通過，跳過的項目都說明原因；
- CT-4 `required_met` 為 true；
- `rag-reviewer` 通過；
- 操作員說 PASSED。
- 開放同仁使用另外要求 CT-13 全部打勾。

---

## 4. 這次不做

| 項目 | 原因 | 風險 |
|---|---|---|
| Google 登入（Prod-3） | 需要 IT 的 OAuth client 和網域；nftables 要開對外例外 | 同仁要多記一組密碼；離職同仁的帳號要手動停用 |
| 使用者自己改密碼 | 兩天內做不完，而且要另外寫安全測試 | 密碼由管理員發，外洩後只能由管理員重發 |
| 工單寄信、`sales` 角色、`set-role`、案例匯出 | Prod-2 item 5、3、6 要先有郵件中繼和處理人名單 | 處理人要自己上網頁看佇列；轉業務的工單也在同一個佇列 |
| 正式網域、公開憑證、ALB | 需要 IT | 每台電腦都要安裝內部 CA 憑證 |
| 監控告警往外送（Prod-5） | 需要決定通知管道 | 服務掛掉只能靠同仁回報，或靠每日報表的錯誤率 |
| 回應時間改善／SSE 進度（Prod-4） | 路線表：「回應時間：對外開放前再處理；試用期間先記錄分佈」 | 診斷類問題的 p95 約 75 秒，同仁可能以為當掉了 |
| 多輪對話、UI-1 改版 | 依試用資料再決定 | — |
| 同時處理多題（放寬引擎鎖） | Prod-1 item 7 | 4 人同時用時 p95 約 29 秒，8 人時會出現 `rejected_busy` |
| 自動開關機排程本身 | IT 的 AWS 權限 | B／C 方案要等 IT 設定才能生效 |
| 整段刪除舊日誌（`purge-before`） | 要讓 `logstore.verify` 接受截頭的雜湊鏈，風險高；而且要到試用結束 90 天後、O2 決定了才用得到 | 保存期限到期前要另開一項；在那之前只能用 `deploy.redact person` 逐人遮蔽 |

---

## 5. 量測計畫

- **CPU（本機，11/24–11/25）**：
  - 每條需求的單元測試，都用 `FakeEngine` 或 stub；
  - 只有 CT-7 最後跑一次 `deploy/tests/engine_t48.py`（會載入引擎，本機一次只能跑一個這種程序）；
  - discover 全套在三個時鐘點各跑一次（CT-16）。
  - 看的數字：通過、失敗、跳過數；等價測試 150／150；報表的預期值相不相符。
- **GPU（11/26，一場，會自己關機）**：跑 CT-4 全部階段。時間估計依 Prod-1 各階段的實際耗時推算，**是估計值**：

| 階段 | 時間 |
|---|---|
| 開機與傳包 | 20 分 |
| install_all（含下載三個模型，約 20 GB 以上；下載速度 `UNKNOWN`） | 30–45 分 |
| start | 5 分 |
| smoke dev150 | 16 分（Prod-1 regress_dev） |
| drills | 20 分 |
| reboot | 15 分 |
| load | 12 分 |
| features | 10 分 |
| log | 10 分 |
| **合計** | **約 2.3–2.6 小時，約 US$8–9** |

  - 必須在 21:30 前取回結果並確認停機。
  - 開發題用 dev150，作為 smoke 的回歸檢查；比較基準是 Update-1 在同一個索引上的回歸結果。
  - 不使用封存題。
- **C 方案（g6e.xlarge）實測**：只有操作員選了 C 才跑，再加一場約 2.5 小時（約 US$7）；也需要 IT 開新機器。

---

## 6. 工作拆分

開工條件：flow1 已併回 master（今天）。Truth-1、Select-1、Answer-1 只改引擎檔（`mvp4.py`、`reason.py`、`flow.py`、`spec_v3.py`、`lookup_v3.py`、提示詞），本階段**不碰任何引擎檔**。

| Agent | 檔案 | 需求 |
|---|---|---|
| CT-a（Opus）web | `deploy/app.py`（`handle_t48` 的 `ticket_offer`、`T48_HTTP`／`MSG`、`/admin/unanswered`、`Index.add`）、新檔 `deploy/tickets.py`、`deploy/logstore.py`（`REDACTABLE`）、`deploy/redact.py`（`FIELDS`）、`demo/static/index.html`（**只改一塊**：回饋與工單列、`NOTICE`）、對應的測試 | CT-7、8、9、15，以及 CT-10 的頁面部分 |
| CT-b（Opus 或 haiku-worker）營運 | `deploy/ops.py`（`daily` 補報、`trial-summary`、開機時數）、`deploy/install/dexmart-rag-daily.service`、新的開機時數單元、`deploy/auth.py`（`add-bulk`）、`deploy/tests/test_ops.py`、`test_e2e.py`、新的 auth 測試 | CT-6、10（檔案部分）、11、16 |
| CT-c（Opus）打包與安裝 | 新檔 `cloudtrial/pack.sh`、`cloudtrial/install_all.sh`、`gpu_prod1.py`／`gpu_prod1.sh`（只加旗標）、`deploy/tests/test_prod1_job.py`、`deploy/install/install.sh`（只加 `--enable-at-boot`）、`deploy/README.md`、新檔 `docs/cloudtrial-checklist.md` | CT-1–5、13、14 |

撞檔分析：

- CT-a 和 CT-b：`deploy/app.py` 的 `metrics()` 不改；兩邊都需要的 kind 和欄位常數，由 CT-a 先定義，CT-b 只讀日誌欄位，不 import app。**唯一的共用點是日誌欄位名稱**，開工前由 PM 在 brief 裡固定 CT-9 那張表。
- CT-c 和其他兩個 agent 沒有共用檔案。
- 跨階段：
  - `demo/static/index.html` 在 Answer-1、Truth-1 都不在範圍內，但 Flow-1 item 7 的 toggle 移除已經在 flow1 上，所以要以合併後的版本為基礎。
  - `outcome()` 和 `ticket_offer` 的值域會跟著 Flow-1 和 Answer-1 新增的 outcome 一起改；只有一個函式，衝突時以後合併的一方為準，重跑 CT-7 的測試。
- **時間點限制**：`release.T48_CODE` 會 pin 住引擎檔，所以 11/26 的包是用當天的合併 commit 打的，只用來驗證安裝流程；**正式試用的包要在 Gate-2 PASSED 之後，用那個 commit 重打，再跑一次 CT-4**（約 2.5 小時）。

---

## 7. 風險與最不確定的三件事

**最不確定的三件事**

1. **乾淨主機從哪裡來。** 我們的角色只能 start／stop 現有的 Isaac 工作站。乾淨主機需要 IT 開新的 instance，並告訴我們 AMI 和驅動版本、安全群組、IAM。11/26 很可能只能在 Isaac 主機上清空後再裝（標「非乾淨」），CT-2 的「乾淨主機」要等 IT。
   另一個問題是：如果試用就用 Isaac 主機，它是共用桌面，一次只能一人，晚上 22:00 自動停機，8443 是遠端桌面在用。這會影響 A 方案（無法全天）和服務 port。
2. **vLLM venv 能不能在乾淨主機上重建出來。** Prod-1 用的 venv 是在主機上用 uv 建的，裡面沒有 pip。凍結清單只在主機上，本機沒有副本。`--language-model-only` 這些參數也綁定特定的 vLLM 版本。重建出來的版本只要不同，回答就可能跟回歸時不一樣，smoke 的 ±2 規則可能抓不到細微的變化。
3. **同仁要怎麼連進來。** 現在只有 SSM port-forward。可行的做法有三種：
   - 公開 IP，安全群組只放公司出口 IP；
   - 公司 VPN；
   - ALB。
   每一種都要 IT 處理，也決定了 CT-13 第 5 項怎麼測、要不要 Elastic IP，以及 TLS 憑證怎麼發。這一點沒定，CT-3 和 CT-13 只能做到一半。

**其他風險**

- 上班時間開關機時，冷開機到可用的時間沒量過，需要從 EBS 讀入權重和索引，第一題也可能特別慢。B／C 方案的開機時間要提前多少，要等 CT-4 reboot 階段的數字。
- 4 人以上同時使用時 p95 約 29 秒，8 人以上會出現 `rejected_busy`。試用名單人數多的話，體驗會變差；這也是每日報表要記錄錯誤類別的原因。
- 日誌和備份在同一顆 EBS 上，磁碟壞掉就一起不見。試用一個月可以接受，但要讓操作員知道。
- 「答不出來清單」雖然只給 admin 看，題目原文仍然是同仁的個資，在 O2 決定之前不應該開放試用。

---

## 8. 要操作員決定的事（單獨一節）

1. **費用方案**：A 全天約 US$2,393／月、B 上班時間約 US$806／月、C 較小機型約 US$672／月（C 要先實測）。B／C 的上班時間要定確切時段（例如平日 08:30–19:30）。
2. **試用名單**：
   - 哪些同仁、大約幾位（影響同時使用量與排隊）；
   - 誰當 `admin`（看報表和答不出來清單）；
   - 誰當 `rd`（處理轉人工工單）。
3. **網址與網路存取範圍**：用 Isaac 主機，還是請 IT 開一台專用主機；用公開 IP 加公司出口 IP 白名單、VPN 或 ALB；要不要固定 IP 和網域（決定 TLS 方式）。這些都要找 IT（YC 已離職，要找新的 IT 窗口）。
4. **保存期限與個資（O2）**：
   - 試用紀錄（含同仁姓名和題目原文）保存多久；
   - 試用結束後刪除還是遮蔽；
   - 同仁的提問存放在公司 AWS 一個月，是否核准。10-26「可以傳，用完刪除」當時講的是手冊，不是同仁的資料。
5. **O7**：在本機 Claude Code 加 deny 規則，讓 agent 讀不到試用主機上的 state root。agent 不能自己設定這條規則。
6. **真實題目能不能給 AI 看**：試用期間每週檢討答不出來的題目時，題目要先在主機上去識別，才交給 Claude agent；或是只給操作員本人看。
7. **登入方式**：照建議用每人一個本地帳號，還是要等 IT 做 Google 登入（後者開放時間要往後延）。
8. **通過條件**：§3 末段的整體通過條件，以及 CT-3 開機到可用的門檻（建議 ≤ 15 分鐘）。
