# Fable 挑戰：Cloud-Trial-1 規格草稿（16 條）— 2026-11-23

對象：`docs/briefs/2026-11-23/spec_cloudtrial1.md`（Opus 起草）。只讀程式、紀錄與 Prod-1／Prod-2 條文；未跑測試、未載入引擎、未碰 GPU／AWS、未讀封存題。過關標準（門檻、通過規則、封存題使用）一字未動；本階段沒有回答品質數字。

## 結論

**縮小後開工。** 草稿把「一個月內部試用」寫成了完整產品化（乾淨主機一鍵安裝、四狀態工單、獨立 2.5 小時 GPU 驗收場、再重打包再跑一場）。依操作員「能 20 分鐘做完就不要花 4 小時」與 11/27 交付物（安裝包＋使用量紀錄＋每月費用估算），16 條分成：

| 處置 | 條號 |
|---|---|
| 保留（原文或小改） | CT-9、CT-11、CT-12、CT-13、CT-14、CT-15 |
| 修改（縮小） | CT-1、CT-3、CT-4、CT-6、CT-7、CT-8、CT-10 |
| 延後到試用期間或條件觸發 | CT-2（從零安裝：只在 IT 給裸機時）、CT-5（資料版本化：第一次試用中更新時）、CT-16（測試時鐘：試用期間） |

最大的省法只有一個：**不另開 GPU 驗收場。** 11/26 Gate-2 本來就要把 Gate-2 的 commit 裝上主機、用即時服務量封存題；安裝演練就是那一場的 install 階段，試用用的 release 就是那一場裝好的那一份，不必「PASSED 後重打包再跑 2.5 小時」。本階段額外 GPU 時間約 20–25 分鐘（11/25 場尾：裝包＋功能走一遍＋冷快取啟動計時）。

## 證據

| 草稿說法 | 實況 | 影響 |
|---|---|---|
| CT-2 乾淨主機一鍵安裝、依凍結清單重建 vLLM venv | 我們的角色只能 start／stop 現有 Isaac 主機（PENDING-DECISIONS:54）；凍結清單只在主機上（install.sh:166）、本機沒有；草稿自己列為第 2 大不確定（重建版本不同→回答可能不同） | 試用前最可能的兩條路都不需要從零裝：(a) 直接用 Isaac 主機；(b) IT 把 Isaac 的磁碟複製成專用機（AMI／快照，IT 幾分鐘）。兩條路上 `install.sh --backend t48` 已能在既有安裝上重跑（11-11 第二次 exit 0、4.5 分鐘，job.log 06:13→06:18）。從零安裝只在 IT 給裸機時才需要 |
| CT-4 新 GPU 場 2.3–2.6 小時、11 個階段 | Prod-1 11-11 全場 1 h 40 m（job.log）：install 5 分、start 50 秒、regress_dev 14 分、drills 3 分、load 23 分、soak 30 分；drills／load 都已通過，本階段不改請求路徑（只改錯誤對應與回應多一個 key） | load／soak 不重跑，11-11 數字直接寫進試用 README 當容量預期（4 人 p95 29 秒、佇列深度 4）；smoke 的「與 Update-1 回歸比 ±2」是品質階段與 Gate-2 的事，裝機演練只需 10 題 HTTP 200 |
| CT-4 `CHUNKS_SHA` 寫死 | `gpu_prod1.py:68`、`p_preflight` 拒絕其他索引（:461）；今晚 Update-1 建的新索引 sha 一定不同 | 這一改 Gate-2 也必須做，不是本階段的額外成本 |
| CT-3 reboot 階段：`sudo reboot` 後量 `/readyz` | `gpu_prod1.sh` 以 setsid nohup 跑、關機 trap 收尾；重開機後沒有東西重新拉起 job；且單元 enable 後下一場 job 的 preflight 會因 port 被占而拒跑（`p_preflight` host fix 5，:422） | 改成「停單元→清頁快取→啟動→計時」的冷快取啟動代理值（約 5 分鐘），真正的冷開機秒數由試用第一次開機免費量到（CT-10 的開機紀錄＋web 就緒時間） |
| CT-7 四狀態、流水號、reopen、recategorize、每次檢視稽核、我的工單＋佇列＋詳情三頁 | Prod-2 全文是我 11-10 的裁定，當時目標是正式系統；試用一個月要量的是「多常需要轉人工、轉了有沒有人答」 | 縮成兩個事件（created／answered）、兩頁（我的工單、處理佇列）、以 `request_id` 當編號；鏈內儲存、遮蔽欄位、L3、單一寫入者、同一題一張這些「事後補很貴」的條件保留 |
| CT-8 `Index.add` 改讀 `chunk_ids` | 只有 `cited_wrong` 用到 `index.hits`（app.py:572-574）；CT-8 本身說不送 `cited_wrong` | 不改 Index，延後 |
| CT-6 `add-bulk` 子命令＋三個測試 | `deploy.auth` 只有 `add`（stdin 一行密碼）、`set-level`（auth.py:220-245）；`add_user` 遇重複拋 `user exists`（:88） | 開帳號用一個 10 行 shell 迴圈即可；真正缺的是**重設密碼**（試用第一週一定有人忘記或鎖定），加 `set-password` 子命令比 `add-bulk` 更值 |
| CT-10 「補報前一天」要改 daily 單元邏輯＋測試 | `ops.daily` 只讀一天（ops.py:145-178）；計時器 22:45 `Persistent=true` | 改成範圍報表 `trial-report --from 試用起日 --to 昨天`，每天由同一計時器整份重算、覆寫一個檔，就沒有「漏報哪一天」的問題，也不必補報邏輯 |
| CT-10 `/admin/unanswered` 網頁＋稽核＋CSV | 多一條路由、一個模板、權限與稽核測試 | 改成 CLI（`deploy.ops unanswered --date`）寫到 `<state>/reports/`（0600），由 admin 在主機上跑；試用期間每週檢討時再決定要不要網頁 |
| CT-16 `test_e2e` 受時鐘影響 | 待修小事，不影響試用主機的任何行為 | 延後 |
| 撞檔 | Truth-1／Select-1／Answer-1 只改引擎檔；本階段改 `deploy/`、`demo/static/index.html` 一個區塊、`gpu_prod1.py`、新目錄 `cloudtrial/`、文件 | 唯一接點：`outcome()` 值域（`ticket_offer` 一個函式）與 `engine_t48.py` 的允許新增 key；index.html 以今天合併後（flow1 已拿掉 toggle，diff −74 行）的版本為基礎 |

## 四個問題的回答

**(1) 沒有就不能開始的最小集合**：CT-1'（包）、CT-3'（開機即服務，一行 enable）、CT-4'（Gate-2 場加三個旗標＋10 分鐘功能走查）、CT-6'（開帳號腳本＋重設密碼）、CT-7'（兩事件轉人工）、CT-8'（讚／倒讚）、CT-9（欄位契約測試）、CT-10'（試用報表＋答不出來清單 CLI＋開機時數）、CT-11(b)（頁面提醒）、CT-12（費用表）、CT-13（檢查清單）、CT-15（503）。
延到試用期間：CT-2 從零安裝（條件：IT 給裸機）、CT-5 資料版本化（條件：試用中第一次更新 release）、CT-16、`Index.add` chunk_ids、`/admin/unanswered` 網頁、工單 closed／reopened／recategorized、流水號、`sales` 角色、寄信。

**(2) 轉人工最小可行做法**：不是「回饋 API 加一個類別」——回饋紀錄沒有「誰來處理、答了沒」，處理人看不到待辦，提問人看不到回覆，試用就量不到「轉了有沒有用」。最小版＝新模組 `deploy/tickets.py`，鏈內兩種事件：
- `ticket_created`：`request_id`、`user`（提問人）、`actor`、`category`（engineering／sales，由 `ticket_offer` 預填、可改）、`ticket_note`；
- `ticket_answered`：同 `request_id`、`actor`（處理人）、`ticket_answer`。
狀態只有「待處理／已回覆」，由最後事件推得；編號就用 `request_id` 前 8 碼顯示。頁面：DEMO 頁每個回覆泡泡下一顆「轉人工」（`ticket_offer` 非 null 時醒目並預填類別）；Jinja 頁 `/tickets`（提問人看自己的、含回覆）與 `/rd/tickets`（`rd`／`admin`，L3，列問題、回覆、備註，一個「回覆」表單；每次載入寫一筆 `ticket_viewed` 稽核含 ids）。業務類也在同一佇列（草稿已如此）。`ticket_note`／`ticket_answer` 進 `logstore.REDACTABLE` 與 `redact.FIELDS`；關帳期間 503；同一題一張在 store 鎖內檢查。倒讚意見框旁的「建立工單」共用同一 `request_id`。
不做：closed／reopened／recategorized、流水號、詳情頁、每列稽核、寄信、`sales` 角色、`set-role`、案例匯出、徽章。

**(3) 「值不值得繼續」要的數字**（每日一列＋試用總計＋每週一列）：
1. 使用：提問數；使用人數（不重複 username）；**回訪人數**（當週有 ≥ 2 天提問、試用期有 ≥ 3 天提問的人）；每位使用者平均提問數；名單中從未提問的人數（需要名單檔）。
2. 答得如何：引擎回答率（answer ÷ status ok，可對 95 % 看）；使用者端回答率（answer ÷ 提問數）；clarify／abstain／business／「已答附轉人工」各計數；錯誤各類計數（含 `rejected_busy`）。
3. 人的評價：讚、倒讚數；倒讚佔有評價題的比例；倒讚類別分布。
4. 轉人工：建立數、已回覆數、回覆中位時間（小時）。
5. 速度：`total_ms` p50／p95／最大，按 `flow.next` 分。
6. 成本：主機開機時數（CT-10 的開機紀錄）、換算金額（時數 × 時價 ＋ EBS）；每題成本＝金額 ÷ 提問數。
前三組直接回答「有人在用嗎、用得順嗎、他們覺得準嗎」；第 6 組回答「花多少」。耗時分桶（< 10 s 等）砍掉，p50／p95 夠。

**(4) 安裝演練最省 GPU 時間**：
- 11/24 本機：`cloudtrial/pack.sh` 做出 tgz，`--check` 在本機驗；所有工單／報表／帳號／503 測試用 `FakeEngine` 跑完。
- 11/25 晚 GPU 第 3 場（本來就要開）：場尾加 20 分鐘——用 pack 跑 `install.sh --backend t48`（既有安裝上約 5 分）→ 10 題 HTTP 200 → `features` 走查（登入、拒答題出現轉人工、建單、處理人回覆、提問人看到、讚／倒讚、`trial-report` 數字＝這場題數；約 10 分）→ 冷快取啟動計時（停單元、`drop_caches`、啟動、到 `/readyz` 200 的秒數；約 5 分）→ `systemctl enable`（CT-3）→ job 照常關機。這就是「11/25 安裝演練」。
- 11/26 Gate-2 場：開機後 job 先 `systemctl stop` 已 enable 的單元（或 preflight 容許），用 Gate-2 commit 的 pack 重跑 `install.sh`（5 分），再做 Gate-2 的即時量測。這一份 release 就是試用 release，不重打、不再跑一場。開機到 `/readyz` 的真實秒數由 CT-10 的開機紀錄順便量到。
- 從零安裝、C 機型實測：只在 IT 給裸機／新機型時各加一場，列在試用期間。

## 下一步

- **誰、做什麼**（三個 Opus agent 平行，11/24 開工，檔案互不重疊）：
  - CT-a web：`deploy/tickets.py`（新）、`deploy/app.py`（`ticket_offer`、`T48_HTTP` 加 `WorkerUnavailable`→503＋`Retry-After`、掛載 tickets、`MSG`）、`deploy/logstore.py`／`redact.py`（兩個欄位）、`demo/static/index.html`（一個區塊：轉人工＋讚／倒讚＋頂部 `NOTICE`）、測試 → CT-7'、CT-8'、CT-9、CT-11(b)、CT-15。
  - CT-b 營運：`deploy/ops.py`（`trial-report`、`unanswered`、開機時數讀取）、`deploy/install/dexmart-rag-daily.service`（ExecStart 改 `trial-report`）、新單元 `dexmart-rag-uptime.service`（shell，開關機各寫一行）、`deploy/auth.py`（`set-password`）、`cloudtrial/make_accounts.sh`、測試 → CT-6'、CT-10'。
  - CT-c 打包：`cloudtrial/pack.sh`（新）、`gpu_prod1.py`／`gpu_prod1.sh`（三個旗標＋`features`／`coldstart` 階段）、`deploy/install/install.sh`（`--enable-at-boot`）、`deploy/README.md`（三級回退、試用同仁頁改 t48）、`docs/cloudtrial-checklist.md`、CT-12 表（重抓價格）→ CT-1'、CT-3'、CT-4'、CT-12、CT-13、CT-14。
  - PM 11/24 上午先在 brief 固定 CT-9 欄位表與兩種工單事件的欄位名（CT-a／CT-b 唯一共用點）。
- **怎麼量**：CPU discover 全套通過（`FakeEngine`）；`engine_t48.py` 等價 150／150、只多 `ticket_offer` key，最後跑一次；11/25 場尾 `features` 與 `coldstart` 兩階段 `complete`；11/26 Gate-2 場用 pack 裝機 exit 0。
- **何時改變方向**：
  - 11/24 傍晚 CT-a 的鏈內事件若讓 Prod-1 任一讀者（`docgap`／`curate`／`verify`／`metrics`）壞掉 → 改成獨立 `tickets.jsonl`（比照 `audit_tiers`），不硬塞主鏈（與 Prod-2 裁定同）。
  - 11/25 場尾 `install.sh` 在既有安裝上失敗且 30 分鐘內修不好 → 11/26 改用 11/25 場已裝好的 release 跑 Gate-2，打包問題列到交付報告，不擋 Gate-2。
  - IT 在 11/26 前沒有回覆主機與存取路徑 → 費用表只交 B（Isaac 上班時間）與 A（需專用機）兩方案，網址與白名單那幾條在 CT-13 標「待 IT」。

## 規格修改（全部標「Fable 11-23」，理由如上表；改後條文如下）

**CT-1 安裝包內容。** `cloudtrial/pack.sh <commit>` 在本機從乾淨 checkout 產生 `cloudtrial-<commit>.tgz`：`release.T48_CODE` 的程式、`deploy/.source_commit`、`release.T48_DATA`（Update-1 通過回歸的那份索引）、`T48_PROMPTS`、`manifest.json`（每檔 sha256；`release.engine_models` 三個模型的 repo／revision）。模型權重與 vLLM venv 不進包。凍結清單 `/opt/dexmart-rag/venv-llm.freeze.txt` 在 11/25 場取回後放進包的 `manifest.json` 當參考，不是驗收條件。包內不得含 `holdout_|-sealed|reviews/|\.pdf$`。驗收：`pack.sh --check <tgz>` sha 一致 exit 0；`tar tzf` 比對排除規則 0 筆；拿掉 `T48_DATA` 任一檔 `--check` exit 1（CPU 測試）。

**CT-2 安裝到試用主機（既有環境）。** 試用主機＝Isaac 主機本身，或 IT 由它複製出的專用機（AMI／快照，IT 的事）。安裝指令是現有的 `install.sh --backend t48 --llm-venv … --hf-from … --enable-at-boot`，不改其行為；由 `gpu_prod1.py` 的 install 階段在 11/25、11/26 兩場各跑一次，回報分鐘數。**從零安裝（`install_all.sh`：裝 `python3-venv`、依凍結清單建 venv、下載模型）移到試用期間，只在 IT 提供沒有 vLLM venv 與 HF 快取的裸機時才做**，屆時另加一場 GPU。11/27 交付物寫明「安裝包在既有環境上驗證過；裸機安裝未驗證」。

**CT-3 開機即服務。** `install.sh` t48 路徑加 `--enable-at-boot`：`systemctl enable` vLLM、web、`worker@L3`、各計時器（既有計時器已 `Persistent=true`，新單元照辦）。`gpu_prod1.py` 的 preflight 在單元已 enable 且在跑時先 `systemctl stop` 再繼續（取代 port 被占即拒）。量測：(a) 11/25 場尾 `coldstart` 階段：停三個單元→`sync; echo 3 > /proc/sys/vm/drop_caches`→啟動→到 `/readyz` 200 的秒數（冷快取代理值，不是冷開機）；(b) 真正的開機到可用秒數由 CT-10 的開機紀錄與 web 就緒紀錄在試用第一次開機時自動得到。門檻由操作員定（§8）。

**CT-4 驗收腳本。** 在 `gpu_prod1.py`／`gpu_prod1.sh` 上加旗標，不另寫驅動：`--no-sealed`（不帶封存題、不跑 `regress_sealed`）；`CHUNKS_SHA` 改從 t48 config／pack manifest 讀；`--model-name`、`--web-port` 預設現值；`--pack <tgz>`（install 階段的來源改成解開的包，仍呼叫 `install.sh`）。新階段：`smoke10`（dev150 前 10 題 HTTP 200，不比答案）、`features`（合成帳號：登入；一題拒答→轉人工按鈕→建單→處理人回覆→提問人看到；讚／倒讚；`trial-report` 的提問數＝這場送出數）、`coldstart`（CT-3）。**不重跑 load／soak／drills**（11-11 數字沿用，請求路徑未改；CT-15 的 worker 重啟→503 由 CPU stub 測試證明）。既有 `test_prod1_job.py` 不得變紅。驗收：11/25 場 `summary.json` 的 install／start／smoke10／features／coldstart 都 `complete`；主機最後 `stopped` 並確認。Gate-2 的場次沿用同一份腳本（同樣需要 `CHUNKS_SHA` 與 `--pack`）。

**CT-5 回退（版本）。** 試用只有一個 release（Gate-2 commit）。回退沿用 `deploy.release switch <previous>`，11-11 drills 已量到約 20 秒；README 寫指令。**每個 release 自帶資料副本／帶 sha 目錄，移到試用期間第一次要更新 release 時再做**（屆時索引才會有兩個版本）。

**CT-6 每人一個本地帳號。** 取捨表與建議不變。實作改為：(a) `cloudtrial/make_accounts.sh <roster.csv>`：逐列呼叫現有 `deploy.auth add`，密碼 `openssl rand`，寫 0600 檔給操作員發放；重複 username 由 `add_user` 的 `user exists` 拒絕、其他列照做；(b) `deploy.auth` 新增 `set-password <username>`（stdin 讀密碼，同 `add` 的規則，寫一筆 `audit_append` kind `user_password_reset`）——試用第一週的忘記密碼／鎖定靠它。不做 `add-bulk`、不做使用者自助改密碼。驗收（CPU）：3 列 CSV→3 個帳號、密碼檔 0600；重複列拒絕其他列不受影響；`set-password` 後新密碼能過 `/login`、舊密碼不能。

**CT-7 轉人工最小版。** 如上「(2)」：`deploy/tickets.py`，事件 `ticket_created`／`ticket_answered` 寫入既有雜湊鏈（`request_id`、`user`＝提問人、`actor`、`category`、`ticket_note`／`ticket_answer`），狀態由最後事件推得，編號顯示 `request_id` 前 8 碼；`handle_t48` 回應加 `ticket_offer`（`abstain`→engineering、`business`→sales、`answer` 且 `flow.next == "handoff"`→engineering、其他 null）；一個 `request_id` 一張，store 鎖內檢查；關帳期間 503；`ticket_note`／`ticket_answer` 加進 `logstore.REDACTABLE` 與 `redact.FIELDS`，`pii_flag` 照題目規則；頁面：DEMO 頁每個回覆一顆「轉人工」（對話框含告知文字與 `NOTICE`），Jinja `/tickets`（本人）與 `/rd/tickets`（`rd`／`admin`、L3；載入寫一筆 `ticket_viewed` 含 ids）。不做：closed／reopened／recategorized、流水號、詳情頁、每列稽核、寄信、`sales` 角色、`set-role`、匯出、徽章。驗收（CPU，`FakeEngine`）：提問→拒答→建單→處理人回覆→提問人看到；同題兩個同時建單→一張；他人 404；`staff` 進佇列 403；遮蔽後兩欄「[redacted]」；混合日誌餵 `/history`、`metrics`、`docgap rd`、`curate list`、`logstore.verify` 不出錯；`engine_t48.py` 150／150、只多 `ticket_offer`。

**CT-8 讚／倒讚＋意見。** `index.html` 每個助理泡泡下加 👍／👎，倒讚可填意見（`correction_text` ≤ 2000 字）與類別（現有 `CATEGORIES`），送現有 `POST /api/feedback`；不送 `cited_wrong`；倒讚旁「轉人工」共用 `request_id`。**不改 `Index.add`**（`hits` 只服務 `cited_wrong`，延後）。驗收同草稿前三項。

**CT-9** 不變（欄位表由 PM 在 brief 固定；「轉人工」一列改為兩種事件 kind）。

**CT-10 使用量報表。** 新增 `deploy.ops trial-report --from YYYY-MM-DD --to YYYY-MM-DD [--roster roster.csv]`，輸出「(3)」列的數字：每日一列、每週一列、總計；寫 `<state>/reports/trial-report.txt`（覆寫）＋ `.json`。`dexmart-rag-daily.service` 的 ExecStart 改為 `trial-report --from <試用起日> --to 昨天`（起日由 `/etc/dexmart-rag.env` 的 `DEXRAG_TRIAL_START` 提供），每天整份重算，所以主機晚上關機也不會漏日；現有 `daily` 保留不動。「答不出來的題目清單」改為 CLI `deploy.ops unanswered --date`，寫 `<state>/reports/unanswered-<date>.csv`（0600，欄位含題目文字，限 admin 在主機上執行，不做網頁）。開機時數：新單元 `dexmart-rag-uptime.service`（`ExecStart`／`ExecStop` 各追加一行 ISO 時間到 `<state>/run/uptime.jsonl`，shell，不用 python），web 程序就緒時也寫一行（取得「開機到可用」）；`trial-report` 讀它算每日開機時數與金額（時價來自 CT-12）。驗收（CPU）：草稿的 20 題合成例子（引擎回答率 15／19＝78.9 %、使用者端 15／20＝75.0 %、附轉人工 2、答不出來 6 列）；回訪人數例子（4 人中 2 人 ≥ 2 天）；兩段開機區間時數相符；報表檔不含任何題目／回覆／意見 ≥ 8 字子字串（Prod-1 item 5 做法）；`unanswered` 由非 admin 的 OS 使用者讀不到（0600）。

**CT-11** 不變；(b) 的「工單對話框重複一次」併入 CT-7。

**CT-12** 不變，補兩點：(a) Isaac 主機 22:00 自動停機、共用桌面，**A 方案（全天）在 Isaac 上不可行**，A 需要專用機；(b) 表加一欄「每題成本」預估（以試用第一週實際提問數回填）。

**CT-13** 保留，第 2 項改為「11/26 Gate-2 那一場用 Gate-2 commit 的 pack 裝機 exit 0，且 Gate-2 PASSED 於同一 commit」；第 6 項改為「單元已 enable；冷快取啟動秒數已記錄；真實開機秒數在試用第一次開機後補填」；第 10 項的回退演練引用 11-11 drills 的 release switch 紀錄。

**CT-14** 不變。

**CT-15** 不變（CPU stub 測試即為驗收；GPU drills 不重跑）。

**CT-16** 延後到試用期間。

**§5 量測計畫** 改為：CPU（11/24–11/25）同草稿；GPU 不另開場——11/25 第 3 場尾加 install／smoke10／features／coldstart（約 20–25 分、約 US$1.5）；11/26 Gate-2 場的 install 階段用 Gate-2 commit 的 pack。從零安裝與 C 機型各一場，條件觸發，列試用期間。

**§6 工作拆分** 改為上面「下一步」的三個 agent；撞檔分析保留。刪除「正式試用的包要在 Gate-2 PASSED 之後重打再跑一次 CT-4」。

**整體通過條件**：由操作員定（§8 第 8 項）。供參考的量：discover 全套通過；`engine_t48.py` 150／150；11/25 場五個階段 `complete`；11/26 Gate-2 場用 pack 裝機 exit 0；`rag-reviewer` 通過。開放同仁另要 CT-13 全勾。

## 要操作員決定的事

1. **主機與存取路徑（找 IT，建議 11/24 就問）**：(a) 試用在 Isaac 主機上，還是請 IT 把 Isaac 磁碟複製成專用機；(b) 同仁怎麼連（公司出口 IP 白名單／VPN／ALB）；(c) 要不要固定 IP；(d) B／C 方案的排程開關機由誰設。IT 沒回覆時，本階段交付「既有環境安裝包」，裸機安裝列試用期間。
2. **費用方案**：A 全天約 US$2,393（需專用機）、B 上班時間約 US$806、C 小機型約 US$672（要先實測一場）；上班時段。
3. **試用名單**：人數（≤ 10 人同時用才不會撞 `rejected_busy`）、誰當 `admin`、誰當 `rd`（處理轉人工）。名單 CSV 也給報表算「從未提問的人」。
4. **O2／O7**：同仁姓名與題目原文存公司 AWS 一個月、試用後保留多久、刪除或遮蔽；本機 agent 禁讀試用主機 state root 的規則由您設。這兩項在第一位真實同仁提問前要定。
5. **真實題目給 AI 看**：每週檢討答不出來清單時，先 `curate.deidentify` 再給 agent，或只給您本人。
6. **登入**：照建議用每人一個本地帳號（Google 登入延後）。
7. **通過條件與 CT-3 門檻**：上面「整體通過條件」只是建議；開機到可用的門檻（草稿建議 ≤ 15 分）等 11/25 的冷快取數字出來再定。
