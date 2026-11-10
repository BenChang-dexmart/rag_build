# Prod-1 GPU job, host-fact fix round — code review (`reviewer`, Opus 5.5 high), 2026-11-11

Scope: uncommitted change after b4f0837 — `gpu_restore_2997be4.sh` (new), `gpu_prod1.sh`, `gpu_prod1.py`, `prod1_launch.sh`, `deploy/install/install.sh`, `deploy/config.py`, `deploy/release.py`, `deploy/tests/test_prod1_job.py`. Summary by claude_2 of the reviewer's findings (the full text is in the session record); the reviewer is read-only.

結論：有阻擋問題（1 🔴、1 🟡、2 🟢）。

- 🔴 `gpu_prod1.sh:23`（`umask 077`）→ `gpu_restore_2997be4.sh` → `gpu_prod1.py` preflight copy → `install.sh` steps 3 and 9：還原出來的樹與分階段複製的索引是 700/600，`rsync -a` 保留權限，`install.sh` 只做 `chown root`＋`chmod go-w`，服務使用者 `dexrag` 讀不到 `$APP/index_mvp3` 與 `$APP/index`；release build（runuser dexrag）失敗，install 是致命階段，每次付費 session 都在安裝結束。`index/` 這一半在這輪之前就有。建議：`chmod -R a+rX,go-w "$APP"`，還原腳本開頭 `umask 022`。
- 🟡 `gpu_prod1.sh:50-61`：`LIMIT` 在 DEMO stop 與還原之前就算好，還原不在 `timeout` 底下，還可能等 `flock -w 900`；晚啟動時這些秒數會延到 21:30 之後，tar 卡住時永遠到不了 `timeout`。建議：`LIMIT` 移到還原之後，還原包在 `timeout` 裡。
- 🟢 截斷 pack 的測試只打到 Python 預掃描，`tar` 失敗與搬移中途失敗的路徑沒測到。
- 🟢 還原腳本標頭寫「pack 沒有的名稱不會被動」，實際只對頂層名稱成立；pack 有的頂層目錄整個換新，1.8 GB 編碼快取會消失（引擎下次載入重建）。

已核對、沒有問題：用真的 2997be4 pack 模擬主機現狀（venv 為 symlink、`index_mvp3` 內有快取、多出的頂層檔）rc=0、787 files verified、3.6 s，venv symlink 與多出的頂層檔保留；成員安全檢查看不出能逃出目錄的路徑；trap 仍在所有檢查之前；DEMO unit 各種 `LoadState` 值都是 fail-closed；GPU 允許清單是檔名完全相等比對，38,147 MiB 與 `tier_util` 一致；每個階段都用設定的 web port，`search` 後端的 port 與 ufw 規則不變；`index/graph_r2.jsonl` 在引擎路徑上沒有讀取者；install 的順序正確（release 在快取存在後才 build）。

需上機確認：只有 drop-in 目錄時 `systemctl show -p LoadState --value dexmart-demo` 的實際輸出；`nvidia-smi --query-compute-apps` 的 process_name；有人連上桌面時 dcvagent 用的 GPU 記憶體；編碼快取重建時間；系統 python3 版本。

## Resolution (claude_2, 2026-11-11 00:40)

Fixed by the main thread directly (operator 2026-11-11: use the model fully; small fixes no longer go through a hand-off):
- 🔴 `install.sh` steps 3 and 9 now `chmod -R a+rX,go-w`; `gpu_restore_2997be4.sh` sets `umask 022`. Test `test_host_review_a_restore_under_umask_077_stays_readable_for_the_service_user` (red when the umask line is reverted — checked).
- 🟡 the restore runs under `timeout --kill-after=30s 600s`, and `LIMIT` is computed again after it (the early check before the DEMO stop stays). Test `test_host_review_the_restore_is_bounded_and_the_limit_is_taken_after_it`.
- 🟢 header text corrected. The mid-move failure test is not added.
- Host facts already measured on 2026-11-11 00:04: the encode cache rebuild took about one minute; `nvidia-smi` lists `/usr/lib/x86_64-linux-gnu/dcv/dcvagent`.
`deploy.tests.test_prod1_job`: 43 tests OK.
