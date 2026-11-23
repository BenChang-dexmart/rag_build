# Cloud-Trial-1 欄位與介面契約（CT-a web＋CT-b 營運，2026-11-23）

依 `reviews/2026-11-23-fable-CloudTrial1-spec.md` 的改後條文（CT-6'、7'、8'、9、10'、11(b)、15）。打包 agent（CT-c）與 `gpu_prod1.py` 的 `features` 階段讀這份。程式碼為準；這份與程式不一致時回報差異。

## 1. 新檔與要進包的檔

| 檔 | 用途 | 進包方式 |
|---|---|---|
| `deploy/tickets.py` | 轉人工（CT-7'） | `release.T48_CODE` 含整個 `deploy/`，自動進包 |
| `deploy/install/dexmart-rag-uptime.service` | 開關機時數（CT-10'） | install.sh 的 `deploy/install/*.service` glob 會裝到 `/etc/systemd/system/`；**不會自動 enable／start** |
| `deploy/install/dexrag-uptime` | 上面單元呼叫的 shell（`/bin/sh`，不用 python） | 在 `deploy/` 內，隨 app 進 `/opt/dexmart-rag/app/deploy/install/` |
| `cloudtrial/make_accounts.sh` | 從名單 CSV 開帳號（CT-6'） | 打包時請放進 tgz（不在 `T48_CODE`） |

**給 CT-c（install.sh `--enable-at-boot`）**：要 `systemctl enable --now dexmart-rag-uptime.service`（它是 oneshot＋`RemainAfterExit=yes`，開機時寫一行 `boot`、停止時寫一行 `shutdown`）。沒 enable 就沒有開機時數，`trial-report` 的成本欄會是 null。

## 2. 請求紀錄（`kind: request`，schema 3，CT-9）

每筆 t48 請求紀錄一定有下列 key（不適用時值為 null）。新增的只有 `trace`、`truth`（引擎內部資料，**只進紀錄、不送使用者端**）。

| 要求 | 欄位 |
|---|---|
| 時間 | `ts_start`、`ts_end`（UTC ISO，`Z` 結尾） |
| 使用者 | `user.username`、`user.display_name`、`role`、`user_level` |
| 問題 | `question`（清理後）、`question_nfkc`；接續題合併後 `question_asked` |
| 流程 | `flow.next`（`flow` 為 `{"next","reason"}` 或 null；遮蔽後是字串 `"[redacted]"`）、`route_kind` |
| 有無回答 | `outcome`：`answer`／`clarify`／`abstain`／`business`；非 ok 時是錯誤類別（`error_llm`、`error_timeout`、`error_internal`、`WorkerUnavailable`）或狀態（`rejected_input`、`rejected_busy`、`rejected_rate`、`refused_level`、`refused_guard`、`outside_hours`） |
| 狀態 | `status`（`deploy.config.STATUSES`）、`error_class` |
| 耗時 | `latency_ms.total_ms`（web 端量）；引擎各段在 `timings` |
| 引用 | `claims[].doc_id`、`claims[].pages`；`chunk_ids` |
| 內部 | `trace`（Answer-1 A4：route、gate、chunk_ids、dropped 句）、`truth`（Truth-1 核對結果） |
| 評價 | `kind: feedback`，同 `request_id` |
| 轉人工 | `kind: ticket_created`／`ticket_answered`，同 `request_id` |

可遮蔽欄位（`logstore.REDACTABLE`＝`redact.FIELDS`）新增：`trace`、`ticket_note`、`ticket_answer`。

## 3. `/api/ask`（t48）回應的變化

- `status == ok` 的回應：引擎回覆 **去掉 `trace`、`truth`**，加 `ticket_offer`：
  - `"engineering"`：`outcome == abstain`，或 `outcome == answer` 且 `flow.next == "handoff"`；
  - `"sales"`：`outcome == business`；
  - 其他 `null`。
- 錯誤回應的 key 不變（`request_id`、`schema_version`、`release_id`、`status`、`message`）。
- **CT-15**：worker 連不上（重啟中）→ HTTP **503**，`Retry-After: 15`，`status: "WorkerUnavailable"`，`message: "系統啟動中，請稍後再試"`；紀錄 `status: error`、`error_class`／`outcome`：`WorkerUnavailable`。

## 4. 回饋（CT-8'，現有 API，未改）

`POST /api/feedback`，header `X-CSRF-Token`，JSON `{"request_id", "rating": "up"|"down", "category"?: app.CATEGORIES 之一, "correction_text"?: ≤2000 字}` → 200 `{"ok": true}`；別人的 `request_id` 404；>2000 字 413。頁面不送 `cited_wrong`。同一題可評多次，報表取最後一次。

紀錄：`kind: feedback`，`request_id`、`user`、`rating`、`correction_text`、`category`、`cited_wrong`、`ts`。

## 5. 轉人工（CT-7'，`deploy/tickets.py`）

### 鏈內事件（寫進同一條雜湊鏈，web 程序是唯一寫入者）

| kind | 欄位 |
|---|---|
| `ticket_created` | `request_id`（提問的那題）、`user` {`username`,`display_name`}（提問人）、`actor`（建單者 username，＝提問人）、`category`（`engineering`／`sales`）、`ticket_note`（≤2000 字或 null）、`pii_flag`、`offer`（當時的 `ticket_offer`）、`source`（`reply`／`feedback`）、`ts` |
| `ticket_answered` | `request_id`、`user`（提問人，複製自建單）、`actor`（處理人 username）、`ticket_answer`（1–4000 字）、`pii_flag`、`ts` |
| `ticket_viewed` | `request_id`（`view-<hex>`，稽核用合成 id）、`actor`、`ticket_ids`（該次頁面列出的 request_id 清單）、`ts` |

狀態只有 `pending`／`answered`（由最後事件推得）；顯示編號＝`request_id` 前 8 碼。一題只能一張（store 鎖內檢查）。

### 端點

| 方法 路徑 | 誰 | 輸入 | 結果 |
|---|---|---|---|
| `POST /api/tickets` | 提問人本人（任何角色） | header `X-CSRF-Token`；JSON `{"request_id","category","ticket_note"?, "source"?}` | 200 `{"ok":true,"ticket":"<8碼>"}`；已有 409 `{"error":"exists"}`；別人的或不存在 404；類別錯 400；note >2000 字 413；關帳期間 503（`Retry-After: 60`） |
| `GET /api/tickets` | 本人 | — | `{"items":[{"ticket","request_id","ts","category","state","question","ticket_note","answer","answered_ts"}]}` |
| `GET /tickets` | 本人 | — | HTML「我的工單」（含回覆） |
| `GET /rd/tickets` | `rd`／`admin`，等級 ≥ L3 | — | HTML 處理佇列（題目、回覆、備註、回覆表單）；每次載入寫一筆 `ticket_viewed`。其他角色 403 |
| `POST /rd/tickets/answer` | `rd`／`admin`，≥ L3 | form：`csrf`、`request_id`、`ticket_answer` | 303 → `/rd/tickets` |
| `POST /api/rd/tickets/answer` | 同上 | header `X-CSRF-Token`；JSON `{"request_id","ticket_answer"}` | 200 `{"ok":true}`；沒有這張單 404；空白 400；>4000 字 413；關帳 503 |

## 6. 頁面（`demo/static/index.html`，CT-8'、11(b)）

- 頂部固定顯示 `app.NOTICE`（「提問會連同您的姓名記錄……請勿貼上客戶個人資料。」）與「我的工單」連結；只有登入（拿得到 `/api/session` 的 csrf）時顯示，`demo/server.py` 直接開頁時不顯示。
- 每個助理回覆下：👍／👎；👎 展開類別＋意見框；「轉人工」按鈕（`ticket_offer` 非 null 時醒目並預填類別），對話框內再顯示一次 `NOTICE`。

## 7. 營運（CT-6'、10'）

### 環境變數（`/etc/dexmart-rag.env`）

| 變數 | 用途 | 未設時 |
|---|---|---|
| `DEXRAG_TRIAL_START` | 試用起日 `YYYY-MM-DD`（台灣日），`trial-report` 的 `--from` 預設 | `trial-report` 沒給 `--from` 就 exit 2；每日單元那一行以 `-` 前綴，失敗不影響 `daily` |
| `DEXRAG_TRIAL_ROSTER` | 名單 CSV 路徑 | `<state>/trial/roster.csv`（不存在則「從未提問人數」為 null）。須在 state root 底下（單元 `ProtectHome=yes`） |
| `DEXRAG_PRICE_PER_HOUR` | 主機每小時 USD（CT-12 表） | 金額與每題成本為 null |
| `DEXRAG_EBS_USD_MONTH` | EBS 每月 USD | 不加 EBS |

### 名單 CSV（`make_accounts.sh` 與 `trial-report --roster` 共用）

UTF-8，第一列是表頭：`username,display_name,role`（`role` 可空，預設 `staff`；可用 `staff`／`curator`／`rd`／`admin`）。等級一律 L3。

### 指令

- `python -m deploy.ops trial-report [--from D] [--to D] [--roster CSV]`：`--to` 預設台灣昨天。寫 `<state>/reports/trial-report.txt` 與 `.json`（0600、整份覆寫）。只有數字，不含題目、回覆、意見、使用者名稱。
- `python -m deploy.ops unanswered --date D`：寫 `<state>/reports/unanswered-D.csv`（0600），欄位 `request_id,ts_start,username,outcome,flow_next,doc_ids,question`；列入條件：`outcome ∈ {abstain, clarify}`、或 `flow.next == handoff`、或 `status ∈ {error, rejected_busy, refused_guard}`。含題目文字，限 admin 在主機上跑。
- `python -m deploy.auth set-password <username>`（stdin 一行密碼，同 `add` 的長度規則）：重設密碼並解鎖（`failed`、`locked_until` 歸零），寫 `audit_tiers.jsonl` 一筆 `kind: user_password_reset`。已登入的 session 不會被踢掉（web 程序記憶體裡）。
- `cloudtrial/make_accounts.sh <roster.csv> [out.txt]`：逐列 `deploy.auth add`（密碼 `openssl rand`，經 stdin），成功的列寫進 0600 的 `out.txt`（預設 `accounts-<日期>.txt`，`username,password`）；重複 username 該列失敗、其他照做，結尾列出失敗數，有失敗 exit 1。以 dexrag 身分跑：`sudo -u dexrag env $(cat /etc/dexmart-rag.env | xargs) PY=/opt/dexmart-rag/venv/bin/python APP=/opt/dexmart-rag/app bash make_accounts.sh roster.csv`。

### `trial-report` 的數字（每日一列、每週一列〔週一起、台灣日〕、總計）

`questions`（`kind: request` 扣 `rejected_input`）、`users`、`returning_users`（週：≥2 天提問；總計：≥3 天）、`per_user`、`roster_never`、`engine_answer_rate`（answer ÷ status ok）、`user_answer_rate`（answer ÷ questions）、`outcomes`（clarify／abstain／business／`answer_handoff`）、`errors`（各錯誤類別與 rejected_* 計數）、`feedback_up`、`feedback_down`、`down_share`、`down_categories`、`tickets_created`、`tickets_answered`、`ticket_reply_median_h`、`latency_ms`（依 `flow.next`：p50／p95／max，只算 status ok）、`uptime_h`、`boot_to_ready_s`、`cost_usd`、`cost_per_question_usd`。

### 開機時數 `<state>/run/uptime.jsonl`

每行一個 JSON：`{"event":"boot"|"shutdown","ts":"…Z"}`（`dexrag-uptime` 由單元寫）、`{"event":"web_ready","ts":"…Z","pid":N}`（web 程序第一次就緒時寫一次）。`boot` 之後沒有 `shutdown`（當機或斷電）時，算到下一次 `boot` 前的最後一筆事件；最後一次開機未關則算到產報時間；跨午夜依台灣日切開。

## 進度斷點（2026-11-23 17:30，CT-a／CT-b 開發者）

- **已完成並 commit（f7788d4）**：CT-7'（`deploy/tickets.py`、`ticket_offer`、`/tickets`、`/rd/tickets`）、CT-8'（頁面讚／倒讚）、CT-9（紀錄欄位測試）、CT-11(b)（頁面 `NOTICE`）、CT-15（503＋`Retry-After: 15`）、`trace`／`truth` 不送使用者端（紀錄保留，`trace` 可遮蔽）、CT-10'（`trial-report`、`unanswered`、`dexmart-rag-uptime.service`、web_ready）、CT-6'（`set-password`、`cloudtrial/make_accounts.sh`）。
- **測試（本機 CPU、FakeEngine）**：新增 `test_tickets` 14、`test_trial_ops` 8 全過；`test_app`、`test_t48`（略過 test_11 引擎）、`test_logstore`、`test_docgap`、`test_curate`、`test_os_users`、`test_answer`、`test_parity_device` 與基準相同。基準原本就紅：`test_ops` test_35、`test_prod1_job` fix4、`test_tiers`／`test_e2e`（本機記憶體不足拒載模型）。
- **改了既有測試**：`test_t48.ADDED` 加 `ticket_offer`；`engine_t48.same()` 比對時去掉 `trace`／`truth`（demo 端）與 `ticket_offer`（服務端）。
- **未驗證**：`engine_t48.py` 150／150 等價（要載入引擎，本機不能跑；下次 GPU 場或有記憶體時跑）；頁面按鈕只做語法檢查（`node --check`）與字串測試，沒有在瀏覽器實際點過。
- **下一步**：`reviewer` 審核結果（進行中）有 🔴 就修；CT-c 在 install.sh `--enable-at-boot` 加 `dexmart-rag-uptime.service`；`gpu_prod1.py` 的 `features` 階段依本文件第 5 節端點走一遍。
- **17:23 更新**：`reviewer` 結論「需要修改」，沒有 🔴；兩個 🟡（`make_accounts.sh` 寫不了密碼檔時要停、`unanswered` CSV 擋公式開頭）和一個 🟢（`/api/tickets` 只回第 5 節列的 key）已在 919e552 修好，`test_tickets` 14、`test_trial_ops` 9 全過。reviewer 誤跑了 `test_t48.test_11`（會載入真引擎），結果失敗；看不到 stderr，不知道是 `engine_t48.same()` 改動還是記憶體造成。要在記憶體夠的機器上跑 `DEXRAG_MVP=3 … -m unittest deploy.tests.engine_t48` 確認。要上機確認的兩件事：AWS 停機時 uptime 單元的 `ExecStop` 有沒有寫出；daily 計時器 22:45 晚於 22:00 停機，要靠 `Persistent=true` 在下次開機補跑。
