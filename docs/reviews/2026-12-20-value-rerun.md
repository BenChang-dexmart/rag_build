# 審查：INT4 單組重跑（reviewer，2026-12-20）

結論：可以合併。沒有本次改動引入、會擋住這次執行的缺陷。`bash -n` 過，兩種 dry-run 符合規格，`eval/replay`＋`eval/h1` 71 passed（離線、stub）。
- 關機：讀碼判斷，改名失敗或本機已有結果時 EXIT trap 仍會關機，計時器在上傳前設好；路徑模擬被 guard 擋下，沒有重跑。
- `--only v1` 一路傳到 serve 指令；舊 DONE 已隔離；兩組預設與 e1／reader 不變。
- 上機要確認：`/` 可用空間（不扣已快取的權重，不足會略過 v1）；vLLM 0.32.0 是否讓 `--kv-cache-dtype bfloat16` 蓋過 `kv_cache_scheme`。
