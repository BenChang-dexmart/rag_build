# Review r2：GPU --data1 啟動器複審（reviewer，Opus medium，2026-11-24 晚）

範圍：commits 56d427c、3a5f704（另讀 d08490c 計畫 §七、§八），對照 `reviews/2026-11-25-gpu-data1-launcher.md`。

結論：有阻擋問題

## 前次問題

| 前次 | 狀態 | 依據（離線，假時鐘＋ssh/scp stub，沒開機、沒連線） |
|---|---|---|
| 🔴 主機端檢查失敗不關機；開機後被拒時主機空轉 | 已修 | `flow1s2_launch.sh:181` EXIT trap 在 rc≠0 且 ≠3 時呼叫 `stop_host`（遠端 `sudo shutdown -h now`＋印 `stop-instances`）。實測停機：deadline 21:15、20:99、20:45 剩 15 分、22:40、upload_check 失敗、預檢 ssh=1、scp 失敗、最後 ssh=4、索引與 proof 不符、最後 ssh=255。主機端解壓／索引／commit 檢查包在 `if ! ( set -e; … ); then sudo shutdown -h now; exit 4`（`:417`）。`--local`、`--dry-run` 不裝 trap、不連線 |
| 🟡 deadline 分鐘沒有範圍 | 已修 | 兩支腳本改成 `^([01][0-9]|2[0-3]):[0-5][0-9]$`；20:99、20:60、24:00 被拒；dry-run cap 9、196、abc 被拒 |
| 🟡 scp 前沒有重算時間 | 已修 | `:392-398` scp 前重算（pack 前進 600 s 即拒絕、停機、不 scp）；`gpu_flow1.sh:92-95` 依 `FLOW1_NEED_MIN` 拒絕後走 finish 關機 |
| 🟡 缺題沿用判決 | 已修 | `data1_report.py:178-180` 無列、錯誤列、`llm_unreachable`、空 reply 記 `missing_ids`，不算 same、不進評審檔；FULL 列（`:235`）同；計畫 §八 已註明 |

## 修正帶出的新問題

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 必修 | `flow1s2_launch.sh:174-181`（`stop_host`／EXIT trap）；拒絕點在 `:355` exit 3 預檢之前（deadline 格式約 `:200`、估時約 `:293`、索引檢查、pack） | 「job 在跑時不關機」只在 `:355` 預檢之後成立；預檢之前的任何拒絕都無條件 ssh `sudo shutdown -h now`，破壞計畫 §七 承諾 | 19:25 job 已正常啟動；PM 20:45 重跑同一條啟動指令 → 估時拒絕 rc=1，`stop_host` 送 shutdown，正在跑的 job 被中斷，要重跑（約 US$5）。打錯 deadline（21:15）rc=2 同樣關機 | `stop_host` 遠端先看 lock：`if [ -e $HOST/out/job.lock ] && ! flock -n $HOST/out/job.lock true; then echo 'job running: not stopped'; else sudo shutdown -h now; fi`；補測試：時間被拒＋lock 被持有時不關機 |

## 其他確認
- 最後 ssh 回 3（競態）：不關機、不啟動 watcher、rc=3，由正在跑的 job 自己關機。
- 最後 ssh 斷線（255）會關機，計畫 §七 已列已知限制。
- 沒有新的上傳路徑：UP 清單與兩次 `upload_check.py` 不變，只多 `FLOW1_NEED_MIN` 環境變數。
- 舊模式：預檢 `elif` 與最後 ssh `else` 分支逐字相同；deadline 正規式變嚴只會多拒。

## 離線實測（不是 GPU 結果）
- eval/flow1 unittest 96 通過；`bash -n` 兩支通過。
- reviewer 情境 12 個（scratchpad，`TestLauncherData1` fixture）；新 🔴 在 now=20:45＋`SSH1_RC=3` → rc 1 有 shutdown、deadline 21:15＋`SSH1_RC=3` → rc 2 有 shutdown 重現。
- 真實 dry-run（`/data/tmp/dx/data1` @ 3a5f704，`--dry-run 21:00 150`，約 20:26）：估時 97 分、印出 start by 19:23／host by 19:13，依時間拒絕 rc=1，沒連線；通過路徑只由 stub 測試涵蓋。

需上機確認：ssh 執行 `sudo shutdown -h now` 的回傳碼與斷線行為；主機 `exit 4` 後到 stopped 的時間。

未檢查：`matrix.py pack/verify`、`flow1_watch.sh`、`upload_check.py` 內部、AWS 實際行為、`/data/*-sealed`。
