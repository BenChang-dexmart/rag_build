# Benchmark-6 alt-section cap reading — code review (reviewer agent, verbatim)

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | eval/bv2.py:580-585、596；/home/ben/dexmart-rag-sealed/bv6/gen6.py:153（adjud brief） | 程式碼無法知道題目「寫自哪個 section」。上限只要求每個具名產品至少有一個非 alt 的 section，所以 alt 可以標在真正的出題 section 上，計數就轉到另一個 section。 | adjudicator 跑 `check`，`check/<b>.txt` 寫出 `<id>: PJI section pji57:1 is over the cap 4`。brief 同時寫了「alt sections do not count toward the 4-per-section cap」，也要它照 check 的訊息修到 0 問題。如果這題的 relevant 也列了 pji57:2，在 keep 的 notes 加 `alt:pji57:1` 就能消掉錯誤，pji57:1 實際出題數因此超過 4。測試 `test_bv6_alt_sections_skip_the_cap_and_are_checked` 裡的 `fifth` 正是這個情形，而且被判為通過。影響範圍：每題對每個具名產品仍至少占一個計數 slot，總量「每份文件 ≤ 4 × section 數」不會被突破。失去的只是「單一 section 被寫出 ≤ 4 題」這個保證。這個做法只對「同產品另有一個真正含答案的 section」的題目有效，規模大約是已知 ≤19 題那一類，所以不到 🔴。 | 最便宜的做法：在 adjud／samefact／audit 的 brief 加一句「cap problem 點名的 section 就是出題 section，不可標 alt」。程式防線（選項）：在 `bv6_problems` 有 `batch` 時（check），要求非 alt 的 PJI section 必須在 `batch["slots"]` 內。注意舊 draft 是在上限改成全域（2d62ca0）之前寫的，要先對現有 draft 確認不會大量誤報。不要改成「alt 只能標 keep 新增的 section」，那會擋掉兩個 section 本來就都列著的正當情形。 |

其餘各項，檢查結果都沒問題：
- 上限語意：`cap_problems` 是 merge 與 `_global_cap` 共用的同一個函式，扣掉 `_alts(q)` 後才計數。`bv6_problems` 的兩條新規則：alt 必須在 relevant 內；每個具名產品（`ref:none` 為三個 PJI）至少要有一個非 alt。merge（bv2.py:993-994）把 `bv6_problems(new)` 與 `capp` 一起算進 errs，處理方式與舊的 cap 一樣，沒有新的漏網路徑。
- 對計數與計分無影響：`v5_counts`／`V5_EXPECT` 的 cell 只由 `ref|lang|expected_gate` 組成（retrieve.py:2783）。`_note`、`_ref_note`、`_lang`、benchmark.py:199/206 都是以 token 前綴解析，`alt:` token 不會被讀成 ref、lang 或 doc_form。alt section 仍留在 relevant，計分把它當一般 relevant。gpu.py、embed.py、cli.py、qc.py 沒有讀 notes；pipeline.py 裡的 `notes` 是另一個無關的變數。
- `apply` 的 notes 檢查：keep 只接受「去掉 `alt:` token 後，token 序列與原列完全相同」的 notes。非字串、id 不在 draft 中、改動任何非 alt token 都會在寫入前被拒。改 lang 被拒有測試涵蓋。
- 錯誤訊息：新訊息只含 id，以及經 `benchmark.PRODUCT_DOCS` 映射出的固定 doc id，不引用 writer 文字，也不會被 `_QUOTING` 誤切。
- gen6 selfcheck：把 diff 新增的三行送進 `gen6.selfcheck` 測過，可以通過。writer brief 沒有改動。
- 測試：`pytest -q test_bv6.py test_filter2.py` 結果是 64 passed, 4 skipped。

未檢查：被跳過的 4 個測試（test_filter2.py:145/152/169/175，需要 `RAG_SLOW=1`，會重跑 --bench/--gate/--gpu1）；`eval/holdout_v5.jsonl` 與封存 draft（依指示未開）；現有 draft 是否符合上面建議的 `batch["slots"]` 防線；docs/MILESTONES.md 的條文改動；那 ≤19 題實際補回 alt section 後的 merge 結果。

---
claude_2 follow-up (2026-10-28): took the cheapest fix. adjud / samefact / audit briefs in gen6.py now add: "Never mark a section alt to clear a cap problem: the section a cap problem names is the one the question was written from." The restore round brief only adds back verifier-named sections as alt and never marks an existing section alt. test_bv6.py 17 passed. The code guard (non-alt sections inside batch slots) is not added: drafts written before 2d62ca0 would raise false problems.
