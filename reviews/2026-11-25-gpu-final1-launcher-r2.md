# 審核 r2：GPU --final1 啟動器修正（reviewer，Opus medium；330d4c9；HEAD baefcf4 只改文件）

結論：可以合併

| 上輪發現 | 狀態 | 依據（離線，非 GPU 主機） |
|---|---|---|
| 🟡 封存題路徑與 sha 釘選值可被環境變數覆寫（flow1s2_launch.sh:157-158） | 已修 | 釘選值寫死（FACT0/SCEN0/*_SHA0）；沒設 FLOW1_TMP 時任一值不同即 rc 2 拒絕（讀檔、連線之前）；啟動印出實際 path=sha。實測 (A) mvp9-sealed/jobs/h12/questions.jsonl 加其 SHA、(B) 只改 FLOW1_FACT_SHA、(C) symlink 路徑皆 rc 2。 |
| 🟢 FLOW1_INDEX_PROOF 可用未追蹤檔；--write 不檢查 commit | 已修 | 要求 git cat-file -e HEAD:$IDXPROOF；改過未 commit 由 uncommitted 檢查擋。未追蹤絕對路徑、../ 相對路徑 rc 1；--write 給非 HEAD 的 2e4019e rc 1、不寫檔。 |

修正沒有帶進新的 🔴：
- 清除殘留封存檔（只在 --final1）：lock 被持有拒絕（exit 3）時只刪 /home/ubuntu/ scp 副本，不碰執行中 job 的 $HOST/sealed/；解壓失敗時 rm -rf sealed 在 $HOST（PUT 在子 shell），此時 lock 已確認未持有；stop_host 先刪副本再依 lock 判斷關機。
- cap 上限 240 只在 --final1；deadline 最晚 21:00，硬停取 cap 與剩餘時間較小值。
- 舊模式：--data1 cap 上限仍 195（200 被拒）；--data1 dry-run 06:00 150 通過（507 題、97 分），不帶 FLOW1_FINAL1。

離線驗證：eval/flow1 unittest Ran 106 OK；bash -n 兩腳本通過；fake-clock（00:30）06:00 240 rc 0（872 題、210 分、02:30 前啟 job／02:20 前開機、2 個釘選封存檔通過上傳檢查），06:00 241 拒，03:00 240 拒（140 < 210）；無 ssh／scp／aws；封存內容未讀。

需上機確認：872 題實際時間與 210 分估計、240 分 cap；主機上各拒絕情況 rm 的實際效果。

未檢查：GPU 主機行為；baefcf4 計畫文件其他內容；本輪依規則不再找新的 🟡／🟢。
