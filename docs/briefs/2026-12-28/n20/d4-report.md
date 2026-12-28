# 方向 4（服務與部署）報告 — `neon-task20` Track 4

- 工作副本：`C:\data\tmp\dx\sys1\neon12b`（分支 `sys-neon12b`，起點 `master`）
- 驗證環境：Windows（`C:\data\Dexmart\rag\.venv\Scripts\python.exe`，`PYTHONUTF8=1 DEXRAG_MVP=3`；無 Linux / 無 `socket.AF_UNIX` / 無 `pwd`/`grp` / 無 `playwright-core`；有 Git Bash 可跑 `bash -n`）

---

## 一、已完成項目與設計說明

### P1：worker 啟動失敗 (`error`) 結束行程讓 systemd 重啟；`refused` 行為不變
- **根因查核**：
  - 查 `git log` 與 `deploy/worker.py`：最初 Deploy-1（search/answer 模式）設計當啟動前檢核被拒（`SystemExit`，例如 Package-1 guard 或 `HR_REFUSED`）時，`w.start()` 將 `state` 設為 `"refused"`，`main()` 仍進入 `w.serve()`，讓網頁端透過 Unix socket 取得 `refused_guard`（而非連線錯誤）。
  - 但 `w.start()` 捕捉一般例外（`except BaseException`）時把 `state` 設成 `"error"`、`reason` 設成 `type(e).__name__`，`main()` 卻仍照常呼叫 `w.serve()` 並回傳 `0`，導致行程卡在 `WorkerNotError` 永遠不會結束，systemd 的 `Restart=on-failure`（`RestartSec=5`）完全不會觸發。
  - 既有測試查核：`deploy/tests/` 中沒有任何既有測試呼叫 `worker.main()` 並期待 `state == "error"` 時繼續 `serve()`（`helpers.start_worker()` 直接呼叫 `w.start(); w.serve()`）。
- **修改**（`deploy/worker.py` L502–L509）：
  - `w.start()` 印出 `json.dumps(w.status())` 後，若 `w.state == "error"`，寫入錯誤類別至 `stderr`（`worker: start failed (<ErrorClass>); exiting`），不進入 `w.serve()`，直接 `return 1`（由 `sys.exit(main())` 以非 0 結束，交由 systemd `Restart=on-failure`、`RestartSec=5` 自動重啟）。
  - `w.state == "refused"`（`SystemExit`）與 `"ready"` 行為維持不變（照常 `w.serve()` 並回傳 `0`）。
- **網頁端（`deploy/app.py`）查核**：
  - `handle_t48`（L673–L714）：當 worker 重啟中（socket 不存在 `FileNotFoundError` 或連線被拒 `ConnectionRefusedError`），捕捉 `(OSError, ValueError, KeyError)` 並轉成 `WorkerUnavailable`，回傳 HTTP **503**、`Retry-After: 15`、`status: "WorkerUnavailable"`、訊息 **`"系統啟動中，請稍後再試"`**（英文 `"The system is starting. Please try again in a moment."`），不會出現 500 或原始 socket 錯誤。已於 `test_ops_reliability.py` 以無 socket 單元測試釘住。
  - **備註（舊版 search 後端）**：`handle_ask`（L486–L505）在 `WorkerUnavailable` 時落入 `else` 分支回傳 `500` + `MSG["error"]`；現行上線目標為 `t48` 後端，未更動舊版 search 路徑，列於待考量清單。

### P2：網頁服務重啟後不登出使用中的使用者（節流寫入 `sessions.json`）
- **根因**：`deploy/auth.py` 的 `Auth.session()` 只在記憶體更新 `s["last"] = now`，未寫回 `sessions.json`；服務重啟後從檔案讀回的 `last` 仍是登入時間，超過 8 小時的使用者全部被判閒置逾時登出。
- **修改**（`deploy/auth.py` L30, L58–L59, L185–L187, L198–L200）：
  - 新增常數 `SESSION_SAVE_INTERVAL_S = 60`（無執行緒、無計時器）。
  - `Auth.__init__` 建立記憶體紀錄 `self._saved_at`（對應各 session 上次寫入磁碟的 `last`）；`_save_sessions()` 寫檔成功後同步更新 `self._saved_at`（不改變 `sessions.json` 檔案格式；若寫檔遇 `OSError` 不更新 `_saved_at`，後續請求會再嘗試）。
  - `Auth.session()` 更新 `s["last"] = now` 後，若 `now - self._saved_at.get(k, 0.0) > SESSION_SAVE_INTERVAL_S`，呼叫 `self._save_sessions()`。
  - 登入、登出、閒置逾時（8h）與絕對逾時（12h）立即寫檔行為維持不變。

### P3：`deploy/install/install.sh` 程式碼同步加 `--checksum` 與全部 `rsync` 盤點
- **修改**（`deploy/install/install.sh` L155）：
  - step 3 程式碼同步改為 `rsync -a --checksum --delete \`。
  - 驗證：`bash -n deploy/install/install.sh` exit `0`；檔案維持 LF 換行。
- **全檔 6 處 `rsync` 盤點（只改第 1 處，其餘僅列出說明）**：

| 行號 | 步驟 | 原本指令 | 是否應加 `--checksum` | 理由 |
|---|---|---|---|---|
| L155 | step 3 程式碼同步 | `rsync -a --delete ... "$SRC/" "$APP/"` | **是（已加）** | 程式碼檔小、同一秒同大小改動容易被 mtime+size 略過，必須用內容校驗。 |
| L173 | step 4 t48 `venv-llm` 複製 | `rsync -a "$LLM_VENV/" /opt/dexmart-rag/venv-llm/` | 否 | 僅在目標不存在（`! -x .../bin/python`）時一次性複製，且體積大。 |
| L175 | step 4 t48 `/home` Python 複製 | `rsync -a "$PYBASE/" /opt/dexmart-rag/python/` | 否 | 同上，一次性初始複製。 |
| L194 | step 4 search `venv-base` 複製 | `rsync -a "$SRC/.venv/" "$VENV_BASE/"` | 否 | 僅在目標不存在時一次性複製。 |
| L213 | step 5 t48 模型 snapshot | `rsync -aL "$HF_FROM/$d/snapshots/$rev/" ...` | 否 | 數十 GB 不可變的 revision snapshot，重跑時逐檔算 checksum 成本極高且無必要。 |
| L221 | step 5 search HF cache | `rsync -aL "$srcd/" "$STATE/hf-cache/hub/models--$repo/"` | 否 | 大型權重快取，不適合每次重跑全量雜湊。 |

### P4：`deploy/tests/test_os_users.py` 依實際安裝後端比對 `.service` 檔
- **根因**：`test_26_systemd_units_installed` 直接拿 `/etc/systemd/system/*.service` 比對 `deploy/install/*.service`，但 `t48` 後端在 `install.sh` step 10 會略過 `dexmart-rag-worker-*` 並以 `deploy/install/t48/*.service` 覆蓋同名檔（`dexmart-rag-worker@.service` 與 `dexmart-rag-vllm.service`），若啟用郵件還會安裝 `deploy/install/mail/dexmart-rag-mail.service`。
- **修改**（`deploy/tests/test_os_users.py` L41–L50, L104–L112）：
  - 抽出 `_expected_services(t48: bool, mail: bool = False) -> dict[str, Path]`，完全對齊 `install.sh` step 10 規則。
  - `test_26_systemd_units_installed` 依 `/opt/dexmart-rag/t48-config.json` 或 `/etc/systemd/system/dexmart-rag-vllm.service` 判定 `t48`，並依 `/etc/dexmart-rag/mail.json` 判定 `mail`，逐一比對對應來源檔。
  - **老實聲明**：`test_os_users.py` 模組層級 `import grp, pwd`，**無法在 Windows 執行**；本機僅以 `ast.parse` 語法檢查並在 `test_ops_reliability.py` 獨立測試 `_expected_services()` 邏輯，實際 `test_os_users.py` 須在 Linux 主機驗證。

### P5：`deploy/tests/files_t48.py` 跨平台路徑比對（`pathlib` + `as_posix()`）
- **根因**：`note()` 使用 `p.startswith(f"{REPO}/")`，在 Windows 下 `REPO` 與 `os.path.abspath()` 使用反斜線 `\`，混用 `/` 導致永遠比對不到任何檔案（0 筆），使 `test_pins.py` 在 Windows 失敗。
- **修改**（`deploy/tests/files_t48.py` L11–L16, L26–L33）：
  - 使用 `_REPO = Path(os.path.abspath(REPO))` 與 `Path(os.path.abspath(os.fsdecode(args[0]))).relative_to(_REPO)`，排除 `"__pycache__" in rel.parts`，並加入 `rel.as_posix()`。Linux 輸出格式完全一致。
- **Windows 實測結果**：
  - 修改前：`T48-FILES {"files": [], ...}`（**0 個檔**）
  - 修改後：`T48-FILES {"files": ["corpus.json", ..., "typo.json"], ...}`（**47 個檔**），`test_pins.py` 由 `1 failed, 2 passed` 變為 **`3 passed`**！

### 方向 4 延伸（無人值守自動恢復）：`dexmart-rag-web.service` 補 `RestartSec=5`
- **發現**：盤點 `deploy/install/` 所有常駐服務檔時，發現 `dexmart-rag-web.service` 有 `Restart=on-failure` 但**沒有設定 `RestartSec=`**（systemd 預設 100ms，若遇短暫錯誤會在 0.5 秒內撞到 `StartLimitBurst=5` 而永久停止不再重啟）；相較之下 `t48/dexmart-rag-worker@.service`（5s）、`t48/dexmart-rag-vllm.service`（10s）、`mail/dexmart-rag-mail.service`（10s）皆有設定退避秒數。
- **修改**（`deploy/install/dexmart-rag-web.service` L13）：補上 `RestartSec=5`，並於 `test_ops_reliability.py` 新增靜態檢查釘住四支常駐服務皆含 `Restart=on-failure` 與 `RestartSec=`。

---

## 二、改動檔案清單

| 檔案 | 性質 | 摘要 |
|---|---|---|
| `deploy/worker.py` | 修改（+4） | P1：`w.state == "error"` 時寫 stderr 並 `return 1` 不進入 `serve()` |
| `deploy/auth.py` | 修改（+5） | P2：`SESSION_SAVE_INTERVAL_S = 60` 與 `_saved_at` 節流寫入 `sessions.json` |
| `deploy/install/install.sh` | 修改（+1/-1） | P3：step 3 程式碼同步 `rsync -a --checksum --delete` |
| `deploy/install/dexmart-rag-web.service` | 修改（+1） | 方向 4 延伸：補 `RestartSec=5` 防瞬斷耗盡重啟次數 |
| `deploy/tests/test_os_users.py` | 修改（+15/-2） | P4：`_expected_services(t48, mail)` 依後端比對實際安裝的服務檔 |
| `deploy/tests/files_t48.py` | 修改（+8/-3） | P5：以 `pathlib` `relative_to` + `as_posix()` 取代字串前綴比對 |
| `deploy/tests/test_ops_reliability.py` | 新增（269 行） | P1–P5 + 無人值守重啟設定的跨平台單元測試（12 測試全過） |

所有修改與新增檔案皆已確認為 **LF 換行**（無 `\r\n`）。

---

## 三、被修改或刪除的既有測試斷言

| 檔案與測試 | 原斷言 | 修改原因 |
|---|---|---|
| `deploy/tests/test_os_users.py::OsUsers::test_26_systemd_units_installed` | `for f in INSTALL.glob("*.service"): self.assertEqual((Path("/etc/systemd/system") / f.name).read_bytes(), f.read_bytes(), f.name)` | **P4 需求**：原斷言在 `t48` 主機上必敗（`t48` 實際安裝的是 `deploy/install/t48/*.service` 且不含 `dexmart-rag-worker-*`）。改為依後端呼叫 `_expected_services(t48, mail)` 比對實際安裝來源檔。 |

其餘所有既有測試斷言**完全未修改、未刪除**。

---

## 四、測試數字（修改前後對照）

指令：`PYTHONUTF8=1 DEXRAG_MVP=3 C:\data\Dexmart\rag\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider deploy/tests/<file>`

### A. Windows 可執行之 `deploy/tests/` 測試檔

| 測試檔 | 修改前 | 修改後 | 說明 |
|---|---|---|---|
| `test_ops_reliability.py`（新增） | （TDD Red: 7 failed, 5 passed） | **12 passed** (9 subtests) | 涵蓋 P1–P5 與常駐 unit `RestartSec` |
| `test_pins.py` | 1 failed, 2 passed | **3 passed** | **P5 修復生效**（`files_t48`: 0 檔 → 47 檔） |
| `test_human_mail.py` | 60 passed, 3 skipped | **60 passed, 3 skipped** | 無迴歸 |
| `test_page_lang.py` | 9 passed | **9 passed** | 無迴歸 |
| `test_parity_device.py` | 5 passed | **5 passed** | 無迴歸 |
| `test_prod1_job.py` | 24 passed, 28 skipped | **24 passed, 28 skipped** | 無迴歸（AF_UNIX 測試自動 skip） |
| `test_service_repairs.py` | 13 passed (50 subtests) | **13 passed** (50 subtests) | 無迴歸 |
| `test_usage.py` | 12 passed | **12 passed** | 無迴歸 |
| `test_curate.py` | 1 failed, 1 passed | 1 failed, 1 passed | 原有 Windows 環境失敗，無新增失敗 |
| `test_docgap.py` | 3 failed, 11 passed | 3 failed, 11 passed | 原有 Windows 環境失敗，無新增失敗 |
| `test_logstore.py` | 18 failed, 10 passed | 18 failed, 10 passed | 原有 Windows POSIX 權限/鎖失敗，無新增失敗 |
| `test_s5_pack.py` | 8 failed, 26 passed | 8 failed, 26 passed | 原有 Windows bash/路徑環境失敗，無新增失敗 |
| `test_service_model.py` | 1 failed, 4 passed | 1 failed, 4 passed | 原有 Windows 環境失敗，無新增失敗 |
| `test_trial_ops.py` | 2 failed, 6 passed, 1 skipped | 2 failed, 6 passed, 1 skipped | 原有 Windows 環境失敗，無新增失敗 |

- 額外語法檢查：`bash -n deploy/install/install.sh` → exit `0`。

### B. 本機 Windows 無法執行的測試檔（須在 Linux 主機執行）

| 測試檔 | 無法在 Windows 執行的原因 |
|---|---|
| `test_answer.py` | 啟動 worker（`socket.AF_UNIX`） |
| `test_app.py` | 啟動 worker（`socket.AF_UNIX`） |
| `test_concurrent.py` | 啟動 worker（`socket.AF_UNIX`） |
| `test_conversations.py` | `T48Service` 啟動 worker（`socket.AF_UNIX`） |
| `test_desk_service.py` | `T48Service` 啟動 worker（`socket.AF_UNIX`） |
| `test_e2e.py` | 啟動 worker（`socket.AF_UNIX`） |
| `test_ops.py` | 啟動 worker（`socket.AF_UNIX`） |
| `test_os_users.py` | `import grp, pwd`（Linux OS 使用者與 systemd 單元驗證） |
| `test_t48.py` | `T48Service` 啟動 worker（`socket.AF_UNIX`） |
| `test_tickets.py` | `T48Service` 啟動 worker（`socket.AF_UNIX`） |
| `test_tiers.py` | 啟動 worker（`socket.AF_UNIX`） |
| `test_page.py` | 需 `node` + Chrome + `playwright-core`（本機未裝齊） |

---

## 五、Linux 主機驗證清單（供 `host-kit.md` 彙整）

```bash
# 1. 語法與新舊服務單元靜態檢查 + 本次新增測試
bash -n deploy/install/install.sh deploy/install/dexrag-ctl
PYTHONUTF8=1 DEXRAG_MVP=3 pytest -q -p no:cacheprovider \
  deploy/tests/test_ops_reliability.py \
  deploy/tests/test_os_users.py \
  deploy/tests/test_pins.py \
  deploy/tests/test_app.py \
  deploy/tests/test_t48.py \
  deploy/tests/test_concurrent.py \
  deploy/tests/test_ops.py \
  deploy/tests/test_logstore.py \
  deploy/tests/test_s5_pack.py \
  deploy/tests/test_trial_ops.py

# 2. 實際 t48 主機安裝後驗證（確認 P3/P4/P1/P2）
# - 重跑 install.sh 更新同秒同大小檔案，確認 /opt/dexmart-rag/app 內容已更新
# - 跑 test_os_users.py 確認 test_26_systemd_units_installed 在 t48 主機通過
# - 確認 systemctl restart dexmart-rag-web.service 後，操作超過 61 秒的使用者 session 仍在線
```

---

## 六、全新 Linux 主機無人值守維運缺口盤點（供 `ideas.md` 彙整）

以下為審閱 `deploy/` 後發現但本次未動（避免過度改動或需操作員/PM 決定）的項目：
1. **`install.sh` 重跑未自動重啟既有的 `web` / `worker` / `vllm`**：step 10 對 `t48` 只執行 `systemctl enable --now` 或 `systemctl start`（不像 `mail.service` 會 `systemctl restart`），原地更新程式碼或 `.service` 後若未手動重啟，舊行程仍會繼續跑舊程式。
2. **`install.sh` 缺少前置指令檢查**：在全新 Linux 主機若缺 `rsync`、`nft`、`openssl`、`python3`，會跑到 step 3 / step 7 / step 8 才中斷並留下半套狀態；建議在 root 檢查後先一次檢查必備指令。
3. **`dexrag-ctl status` 未支援 `t48` 後端**：目前只查 `web` 與 `worker@L3` 並呼叫 search 專用的 `start-gate`（會因服務時段或 iGPU 誤報），未列出 `dexmart-rag-vllm.service`、`dexmart-rag-mail.service`，也缺少直接呼叫本機 `/readyz` 的健康檢查指令。
4. **`deploy/ops.py daily` 尚未納入磁碟剩餘空間與 TLS 憑證到期預警**：目前僅檢查錯誤率與 log 雜湊鏈；無人值守長期運行建議在每日報表加入磁碟使用率警戒（如 > 85%）與自簽 TLS 憑證剩餘天數（目前簽 825 天）提醒。
5. **舊版 `search` 後端 `handle_ask` 的 `WorkerUnavailable`**：回傳 500 而非 503 + `系統啟動中`（`t48` 已正確回傳 503）。

---

## 七、尚未驗證項目（老實列出）
- `deploy/tests/test_os_users.py` 整檔（含 P4 `test_26_systemd_units_installed` 在真實 t48 systemd 主機上的執行）未在 Linux 實跑。
- 所有依賴 `socket.AF_UNIX` 的測試（`test_app.py`, `test_t48.py`, `test_concurrent.py`, `test_ops.py` 等 11 檔）未在 Linux 實跑。
- systemd 實際觸發 `Restart=on-failure` + `RestartSec=5`（P1）與 `install.sh` 實際於 Linux 主機執行（P3）尚未於真主機實測。
