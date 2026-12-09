# S5 打包與安裝：結果（2026-12-09，分支 `s5-pack`）

依據：`docs/PLAN-2026-12-08-golive.md` §S5、`docs/briefs/2026-11-23/spec_cloudtrial1.md` 的 CT-1／CT-2／CT-3。沒有新增功能，只補計畫列為缺的三項。

## 做了什麼

| 項目 | 檔案 | 內容 |
|---|---|---|
| CT-1 打包 | `cloudtrial/pack.sh`、`cloudtrial/pack.py` | 從指定 commit 用 `git archive` 取 `T48_CODE`／`T48_PROMPTS`（只含已提交的檔案，工作樹未提交的內容不會進包），加 `cloudtrial/`、`T48_DATA` 的索引檔、`deploy/.source_commit`、`meta/models.json`（answer／embedding／reranker 的 repo 與 revision）、選用的 vLLM 凍結清單、t48 設定、proof 檔，以及 `manifest.json`（每檔 sha256）和 `.sha256`。兩次打包 sha 相同。`--check` 重算全部 sha，並檢查禁止清單（封存題、`reviews/`、PDF、`eval/` 內非 `.py` 檔、金鑰與帳號檔）與白名單。 |
| CT-2 安裝 | `cloudtrial/install_all.sh`、`cloudtrial/fetch_models.py` | 驗包 → 檢查 NVIDIA 驅動與記憶體 ≥ 44 GiB（不安裝驅動）→ 補系統套件 → 解包到 `/opt/dexmart-rag/packs/<commit>` → vLLM venv（沿用現有的，沒有就依凍結清單建）→ 只下載缺的模型快照 → `install.sh --backend t48 --enable-at-boot` → 確認每個單元都 enabled。重跑不會重新解包、重新下載或重建 venv。 |
| CT-3 開機自動啟動 | `deploy/install/install.sh`（新增 `--enable-at-boot`）、`dexmart-rag-web.service`、`t48/dexmart-rag-vllm.service`、`t48/dexmart-rag-worker@.service` | 原因：t48 的 vLLM 與 worker 模板沒有 `[Install]`，本來就不能 enable；install.sh 的 t48 路徑只 start。現在：兩者加 `WantedBy=multi-user.target`；web 與 vLLM 加 `Wants=network-online.target`；worker 在 vLLM 與 web 之後並 `Wants` 它們；旗標會 enable 全部服務、計時器、uptime 單元和新的 `dexmart-rag-nft.service`（重開機後載入 dexrag 的對外限制規則；不 enable 主機自己的 `nftables.service`，因為它的 `flush ruleset` 與 ufw 載入順序不固定，可能清掉 ufw 規則）。沒給旗標時行為不變（只 start）。 |
| 說明 | `deploy/README.md` | 新增一節。 |

## 測試

- 新增 `deploy/tests/test_s5_pack.py`：33 項，全部通過，約 9 秒。離線：假 repo、假索引、假的 `nvidia-smi`／`dpkg`／`apt-get`／`systemctl` 和假 install.sh，不載入引擎或模型。
  - 內容白名單：封存題誘餌、`eval/` 題目檔、`.env`、金鑰、PDF 放在已提交的程式目錄裡，全部被排除並列在 manifest；索引資料夾裡有 `holdout_*` 檔會拒絕打包。
  - `--check`：事後塞進 sealed／eval／PDF／金鑰檔（即使 manifest 同步改寫）、包外路徑、`../` 路徑、內容被改、sha 檔不符、拿掉 `T48_DATA` 的檔案，都 exit 1。
  - 安裝冪等：第一次與第二次都 exit 0；第二次不解包、不呼叫 apt、不下載，install.sh 再跑一次；GPU 記憶體不足、包被竄改、單元未 enable、沒有 venv 也沒有凍結清單、下載後快照仍缺，各自拒絕。
  - 單元：install.sh 要 enable 的每個單元都有 `[Install]`；web／vLLM 在 network-online 之後；worker 在 vLLM 與 web 之後；計時器 `Persistent=true`。把三個單元檔改回舊版，測試會變紅（已試）。
  - `install.sh --dry-run` 接受新旗標。
- 既有 deploy 測試：`test_prod1_job` 45 項中 1 項失敗（`TestFix4Launcher`，引擎 diff 超過 2997be4），沒有我的變更時同樣失敗；其餘模組（app、e2e、t48、answer 等）在這個 worktree 的失敗名單與沒有我的變更時完全相同（`test_answer` 在 import 時就 `Package-1 refuses`，也是原本就有）。判斷：不是這次引入。
- 用真實 repo 在 `fcfc0e5` 打了一個試包（模型欄位是假值，只為看內容）：904 個檔案、37.8 MB、自檢通過、沒有禁止清單命中。這個包沒有保留，也不能用。

## 還需要真實主機才能確認（未驗證）

1. 從零安裝：裸機上 `install_all.sh` 是否 exit 0（apt 套件、依凍結清單建 vLLM venv、模型下載；PyTorch CUDA wheel 是否需要 `--pip-extra-index-url` 是 UNKNOWN）。凍結清單本機沒有副本，要在第一場 GPU 取回 `/opt/dexmart-rag/venv-llm.freeze.txt`。
2. 重開機自動恢復：`sudo reboot` 後各單元是否起來、`/readyz` 回 200 的秒數（UNKNOWN）、worker 在 vLLM 載入完成前是否會有一段 503（預期會，由 `Restart=on-failure` 和 web 的 503 處理）。`ufw` 是否啟用（install.sh 只加規則）也要確認。
3. 150 題開發題的回答與驗收版一致。
4. 故障演練。
5. 模型 manifest：`--models` 需要一份 `{role: [id, revision]}` JSON（用 `release.engine_models()` 在能 import 引擎的機器上產生）；本機沒有跑，因為不載入引擎。

## 需要你決定／注意

- `T48_CODE` 包含整個 `corpus_v3/`（738 個檔案，含 `CONFIRM_*.csv` 等工作文件，沒有 PDF 與封存題）。這是現有規格的範圍；若不想把這些送上主機，要另外縮小 `T48_CODE`，那是引擎側的檔案，這條線沒有動。
- `demo/questions.json`（展示頁範例題）與 `deploy/smoke.json` 是執行時需要的檔案，已明確列為允許；它們不是 `eval/` 的題目檔。
- 預設把模型下載到 `/opt/dexmart-rag/hf-download`，再由 install.sh 複製進服務的快取，所以暫時用兩倍磁碟（約 19 GB 以上的權重）。
- 全域 guard 在我最後用 shell 直接跑 `pack.sh --check` 時以「`pack.sh` 內有以變數作為指令名稱的寫法」擋下；測試是透過 subprocess 跑的，沒有受影響。我沒有為了通過 guard 改寫腳本。

## 審核（`reviewer`，一輪，作者與審核者為不同 agent）

結論原為「有阻擋問題」，已全部處理並重跑測試（`test_s5_pack` 33 項通過；`test_prod1_job` 仍是原本那 1 項失敗）：

- 🔴 `--proof`／`--freeze`／`--t48-config` 只檢查檔名，封存目錄裡的普通檔名會進包且 `--check` 通過。已改為檢查來源完整路徑，禁止清單改成含 `sealed` 的任何路徑；新增測試（`regress-sealed`、`gpu-sealed-v6`、`sealed`、`holdout_v7` 目錄）。
- 🟡 下載中斷後半個快照被當成已完成。已改為下載完成才寫 `.complete` 標記，沒有標記就再叫 `snapshot_download`（會續傳）；新增中斷測試。
- 🟡 enable 主機的 `nftables.service` 會與 ufw 競爭。已改用只載入自己 table 的 `dexmart-rag-nft.service`；新增測試。
- 🟢 資料部分遇到 symlink 現在拒絕打包。
- 需上機確認，已處理一部分：重跑時 `install.sh` 的 `rsync --delete` 會刪掉引擎快取並再做一次 CUDA 暖載，所以 `install_all.sh` 現在先停掉舊的 vLLM／web／worker 再呼叫 install.sh（重跑時有一段停機）。未處理：worker 只排在 vLLM 行程之後、不等 vLLM 就緒，兩者開機時會同時佔 GPU 記憶體，是否反覆重啟要在真主機重開機時看。
- 未檢查（審核者範圍外）：真實主機行為、`demo/questions.json` 的題目來源與封存題的比對（依規定不讀封存資料；請你或 `sealed-judge` 確認這個檔不含封存題）。

