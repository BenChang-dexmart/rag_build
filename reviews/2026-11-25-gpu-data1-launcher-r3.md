# Review r3：GPU --data1 啟動器三審（reviewer，Opus medium，2026-11-24 晚）

範圍：commit e27354f（另讀 d95c89e 計畫改動），對照 `reviews/2026-11-25-gpu-data1-launcher-r2.md`。

結論：可以合併

| 前次 | 狀態 | 依據（離線：假時鐘＋ssh/scp stub；沒開機、沒連線） |
|---|---|---|
| r2 🔴：重跑時在預檢之前被拒，會關掉正在跑的 job | 已修 | (1) deadline 格式、cap 格式、估時（`NEED0`）拒絕移到 EXIT trap 之前、任何 ssh 之前，只印 `stop-instances` 提示；(2) `stop_host` 先遠端看 `$HOST/out/job.lock`，被持有就印 `job running: not stopped`、不關機。情境：20:45 重跑＋lock 被持有 → rc 1、0 個 ssh；deadline 21:15＋lock 被持有 → rc 2、0 個 ssh；新測試 upload_check 失敗＋lock 被持有 → 不關機 |

修正有沒有破壞前面的修正：
- r1 🔴：開機後才被拒（upload_check、預檢 ssh=1、scp 失敗、最後 ssh=4/255、索引不符）仍先看 lock 再遠端 shutdown、印 `stop-instances`；主機端 `exit 4` 路徑不變；exit 3 不關機、不啟動 watcher。
- 時間不夠或 deadline 打錯時不自動關機、只印停機指令，符合 r1 建議 (2)(3)；計畫 §七 已改先 dry-run 再開機。
- `NEED0` 與 `NEED` 用同一組檔案（`DATA1_FILES`），真實資料皆 507 題、97 分。
- deadline 00–59、dry-run cap 範圍、scp 前重算、`FLOW1_NEED_MIN`、報告 `missing`：程式碼未動，測試通過。
- sealed：UP 清單、兩次 `upload_check.py`、封存旗標拒絕不變；無新上傳路徑。舊模式只多 `[ -z "$DATA1" ] ||` 包住的提示行。

離線實測（不是 GPU 結果）：eval/flow1 unittest 96 通過；`bash -n` 通過；`rv_test.py` 12 通過；worktree `/data/tmp/dx/data1`（e27354f）`--dry-run 21:00 150` 印出最晚 19:23 開 job／19:13 開機並依時間拒絕（rc 1）；正式啟動（約 20:30）在任何連線前拒絕（30 < 97 分）並印 `stop-instances`（rc 1）——reviewer 於範圍外執行，事先由程式碼確認不會連線，實際也未送出任何東西。

需上機確認：遠端 `flock -n` 判斷與實際 job 是否一致；ssh 下 shutdown 的回傳碼。

未檢查：`matrix.py pack/verify`、`flow1_watch.sh`、`upload_check.py` 內部、AWS 實際行為、`/data/*-sealed`。
