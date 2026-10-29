# Package-1 — rag-reviewer round 2 (2026-10-29, commits 2112b16, 85312e9)

結論：有條件通過

先前發現追蹤：round 1 🟢 #1（非 dev 題目訊息含題目）已修；round 1 🟢 #2（transform 靜默回 CLARIFY）已修；Codex B 1（verdict 重用不重算）已修，MutatedPackage 6 種突變皆拒絕，另測 provenance source_sha256 竄改、citations 反序、跨 package verdict 皆拒絕；Codex B 2（build 不檢查 freeze、thresholds 可覆寫）已修；Codex B 3（parity 有差異仍寫檔）已修。

需求核對：3、4、7、8、9、12、13 ✅（13(a) d_abstain per-id 錨點同 round 1 ⚠️）；15 ⚠️（同 round 1：4 個 torch 相依測試本機無法跑，兩 commit 未改動）。

發現：
- 🟢 package.py:116,121 `verify`：需要 `answer_view.question`，但 Package1_dev.json 依 item 12 省略 question；對存檔 package 呼叫 `check()` 得到 `KeyError` 而不是明確拒絕。建議給明確訊息並在 Result 記錄。

獨立驗證：py_compile OK；test_package 24 passed + 50 subtests；其他 393 passed / 11 skipped / 4 failed（torch）；replay differences 0、byte-identical；224d269 與 85312e9 的 Package1_dev.json 除 package_py_blob 外全部相等；547 個存檔 package 補回 question 後全部通過 check()；真實 package 探測：source_sha256 竄改→拒絕；citations 反序→拒絕；跨 package verdict→拒絕；竄改 trace.decision.base 與 answer_view.decision.final → check() 通過、transform 跟隨竄改（決策欄位不在 binding 內）；provenance source_path/block_ids 竄改→通過（不在 item 8 BINDING_KEYS）；synthetic backend t_lex=1.0 → build 通過、manifest 記錄 synthetic: True。

範圍檢查：無越界。

需操作員決定（reviewer 列出）：13(a) counts 取代 per-id 錨點；torch 測試是否主機補跑；binding 範圍不含決策欄位與 provenance source_path/block_ids（實作符合現行條文，要綁需改 item 8）；存檔 package 不含 question，消費者須補回。

未檢查：recording fake live backend；llm1.ans_messages 內部；PIPELINE／COLLABORATION；Benchmark-8 草稿；GPU 主機既有測試。

## claude_2 處理（2026-10-29）

🟢 已修：`verify` 對缺 question 的 package 明確拒絕（SystemExit），加測試；25 passed；replay parity 0、Gate-2 數字不變。其餘項目記入 MILESTONES Package-1 Result，交操作員驗收。
