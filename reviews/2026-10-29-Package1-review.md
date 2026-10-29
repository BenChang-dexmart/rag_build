# Package-1 — rag-reviewer round 1 (2026-10-29, commit 224d269)

結論：有條件通過

需求核對：1–12、13(b)、14 ✅；13(a) ⚠️（LLM1.json `d_abstain` 無 per-id 清單，改比 counts 並註明；22 題 ESCALATE/known_errata 無 per-id 錨點，aggregate 相等、per-id 已列出）；15 ⚠️（既有測試 393 passed / 11 skipped / 4 failed，4 個失敗全是本機無 torch 的 `ModuleNotFoundError`，與本 commit 無關）。

發現：
- 🟢 package.py:206,217 `ReplayBackend.route`/`ans` 的 `self.ids[question]`：非 dev 題目丟 `KeyError`，訊息是題目全文（`build("<holdout_v6 題目>", ReplayBackend())` 會印出封存題目）。建議改為不含題目文字的明確錯誤。
- 🟢 package.py:175-181 `transform`：`ans_free=False` 的 backend、`pre_ans` CLARIFY 且 gate2 關閉時無 ANS；`transform(p, True)` 靜默回 CLARIFY，而 `build(gate2=True)` 可能 ABSTAIN。建議 `transform` 在需要 ANS 但不存在時拒絕，與 `policy` 一致。Replay 不受影響。

獨立驗證：py_compile OK；test_package 17 passed + 42 subtests；replay byte-identical；`package_py_blob` 相符；547 筆不變量（products、citations、provenance、corpus 文字／頁碼／版本、transforms 全空、model_executed 全 false、not_products）0 差異；額外輸入 bv2-075、ho6-103、bv0-003、ho6-999、bv0-045 binding 重算皆符合。

範圍檢查：無越界。

需操作員決定（reviewer 列出）：
- 13(a)「the d_abstain lists」：接受以 counts 取代 per-id 錨點？（32 題 per-id 只有 13(b) 自洽性保證）
- 4 個 torch 相依既有測試是否需在 GPU 主機補跑。
- Item 4 backend 契約未列 `thresholds`、`ans_free`、`normalized`（package.py:137,149,156）；Generation-1 live backend 必須提供，建議在 Result 或契約記錄。

未檢查：Codex review B；PIPELINE／COLLABORATION 依據條文；llm1.py 未被呼叫部分；`gpu._hash`、`llm1.output_sha` 內部；GPU 主機上的既有測試。

## claude_2 處理（2026-10-29）

- 兩項 🟢 已修（`ReplayBackend._id` 拒絕非 dev 題目且訊息不含題目；`transform` 在 gate2 需要 ANS 而 package 沒有時拒絕），各加一個測試；18 passed；`--replay-dev` 重跑，只有 `package_py_blob` 改變，parity 0、Gate-2 數字不變。
- 三項「需操作員決定」由 claude_2 判斷為紀錄事項，不是規格變更：(1) 規格寫錯——LLM1.json 從來沒有 per-id `d_abstain` 清單，counts 比對加上 13(b) 547 題自洽性是可得的最強錨點，記入 Result；(2) torch 測試未改動相關檔案，記入 Result，Generation-1 開機時順便在主機補跑；(3) backend 契約的三個額外成員記入 Result，Generation-1 live backend 規格須列入。
