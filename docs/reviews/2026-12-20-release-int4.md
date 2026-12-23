# 審查：服務改用 INT4 與 S5 修正（reviewer，2026-12-20）

第一輪結論：需要修改。
- 🟡 `eval/run2/s5.py`：單人列漏看 `users_died`；3 題快答後斷線仍判 PASS（已重現）。→ 原實作者修正，claude_2 用同一情境複驗為 FAIL，`test_s5.py` 22 項過。
- 開機前必做（既有機制）：移走主機 `/home/ubuntu/e2e/out`，否則 `matrix.py verify` 拒跑並關機；本機取回到新資料夾。

其餘沒發現問題：四條路徑的 vLLM 參數、FP8 回滾、tier 40 算式（KV 約 8.3 GiB、餘裕 5.8 GiB，推算）、12-19 存檔重放新列為 FAIL、`bash -n` 與 `--e2e --dry-run`。測試 1 個失敗（`test_fix4_the_launcher_checks…`），起因是 HEAD 的引擎差異，與本次無關。

需上機確認：INT4 在 tier 40 能否啟動、S5 再複製一份權重的磁碟空間、是否真的逼出 OOM。
未檢查：占用行程的額外 SIGTERM／SIGKILL 實測被 guard 擋下；`--g5 --dry-run` 拒收假檔路徑，只跑單元測試；未另跑 cc84c7d 的測試基準。
