# Review: GPU --data1 launcher (reviewer，Opus medium，2026-11-24 晚)

範圍：commits 90c4980、96d1649、3ec7499、becf890；`flow1s2_launch.sh`、`gpu_flow1.sh`、`eval/flow1/{upload_check.py,data1_index_check.py,data1_report.py,data1_index.json,test_job.py}`；計畫 `docs/briefs/2026-11-25/gpu_data1.plan.md`。

結論：有阻擋問題

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 必修 | `flow1s2_launch.sh:354`（最後一次 `ssh "set -e; …; $LINK; …; setsid nohup bash gpu_flow1.sh"`）、`:333`（data1 的 `sha256sum --quiet -c`） | 主機上的索引檢查失敗後主機不會關機：檢查在 `gpu_flow1.sh` 啟動之前，`trap finish` 還沒裝上，沒有 DONE、watcher、shutdown；啟動器沒有 `stop-instances` 或遠端 `shutdown` 路徑；不在 `if` 裡，`set -e` 直接結束、不印 `launch refused`。本機端拒絕（估時不足、`data1_index_check`、`upload_check`、cap／deadline）依計畫 §七 也都在 PM 開機之後 | 例一：解壓不完整或任一索引檔不符 → job 沒啟動，L40S 空轉到 AWS 22:00 自動停機，違反「21:30 前停機」，多花約 US$7–8。例二：19:30 照 §七 開機後再啟動，被 19:23 估時規則拒絕，結果相同 | (1) 遠端指令失敗時 `sudo shutdown -h now`；(2) ssh 之後的任何拒絕都印出停機指令；(3) §七 改成先 dry-run 再開機，dry-run 也檢查估時 |
| 🟡 應修 | `flow1s2_launch.sh:181`、`gpu_flow1.sh:82-83` | deadline 只用正規式和字串比較，分鐘不限範圍；`[[ 20:99 > 21:00 ]]` 為假 | 打錯成 `20:99`，19:30 啟動、cap 150，LEFT 129 ≥ 97 放行；硬停換算 21:39，約 21:55 停妥 | 檢查分鐘 < 60，或換算分鐘數後數值比較 |
| 🟡 應修 | `flow1s2_launch.sh:255-262` | 估時拒絕用啟動器起跑那一刻的 `LEFT`；打包、verify、scp 用掉的時間主機不重檢 | 19:22 啟動通過，job 約 19:30 開始，`dev_sel` 在 21:00 被截斷，要重跑 | scp 前用當下時間重算，或把 `NEED` 傳給主機讓 `gpu_flow1.sh` 拒絕 |
| 🟡 應修 | `eval/flow1/data1_report.py:175`、計畫 §八 | `changed()` 只走本場有的題目；缺題不在 changed 檔，§八 卻寫「沒列出的題目沿用判決」 | 列被截斷，缺題被當成和 dev2 相同、沿用舊判決，結果被高估 | prev 有、本場沒有的 id 記 `missing` 並寫進報告；§八 註明缺題不能沿用 |

離線實測（不是 GPU 結果）：unittest 92 通過；worktree `3ec7499` 的 `--dry-run` 通過（索引等於 proof，估時 97 分，上傳 9 檔，`upload check passed`，沒連線）；`upd1_index.tgz` 無 sealed 成員；報告冒煙 changed 正好 13 題（do-018；dp-025/076/078；dn-002～008、dn-015、dn-031）；封存旗標各組合在讀檔與連線前拒絕；舊模式上限仍 21:15；主機改動只在 `FLOW1_DATA1` 生效；向量快取以 corpus_hash＋keys 為鍵、`index_src` 每次重建；`TZ=UTC-8` 正確；21:00 硬停後最壞收尾約 8 分＋停機約 6 分。

需上機確認：主機 `sha256sum -c` 45 檔與 LINK；1834 段重新編碼耗時與快取位置；dev_table 每題延遲；watcher 抓 DONE 與 shutdown 到 stopped 的時間。

未檢查：`matrix.py pack/verify` 內部、`flow1_watch.sh`、`dev2_report`／`gpu_report` 計算、`engine.tgz` 內 `docs/gate2-*.md`（計畫 §四 已接受）、AWS 實際行為、`/data/*-sealed`。
