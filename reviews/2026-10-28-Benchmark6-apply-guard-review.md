# Benchmark-6 apply guard — code review (reviewer agent, verbatim)

結論：可以合併

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟢 可選 | /data/Dexmart/rag/eval/bv2.py:738-742 | 只檢查 `keep`。`rewrite` 的 `row["relevant"]` 沒檢查形狀，`apply` 仍會先 rename 決定檔，再整列覆寫 draft（bv2.py:754） | round-1 adjudicator 或 samefact agent（gen6.py:176/186 只產生 `rewrite`/`drop`）寫 `{"action":"rewrite","row":{...,"relevant":[["pji57",2]]}}` → draft 列被覆寫成 pair 形狀 → `check` 的 `resolve_chunk_ids`/`bv2_problems` 遇到 pair 就出錯，跟這次要防的情況一樣。可以重新寫一份 rewrite 再 apply 救回來，所以不會遺失資料 | 同一個 `bad` 條件也套用到 `a == "rewrite"` 的 `d["row"].get("relevant")` |

說明（不是 finding）：
- 新的失敗模式：沒有。samefact 決定只用 `rewrite`/`drop`（gen6.py:176、186），不會被擋。`keep` 的 `relevant: []` 會通過（`all([])` 為 True），unsupported 題的空 relevant 不受影響。決定的格式不對（不是 dict，或缺 `action`）時，現在在 rename 之前就失敗，以前是 rename 之後才失敗，所以變好了。
- 拒絕的範圍是整份決定檔，連不在 draft 裡的 id 也算。結果是什麼都沒寫入，可以修好決定檔再重跑，不會造成部分寫入。
- 測試 `test_bv6_apply_refuses_malformed_keep`：拿掉這次的檢查，就不會有 `SystemExit`，而且 `live` 會被 rename 掉，所以這個測試真的檢查得到它要擋的行為。
- 我跑了 `PYTHONPATH=$PWD/.venv/lib/python3.14/site-packages python3 -m pytest -q test_bv6.py`：13 passed。

未檢查：`section_index` 的型別（字串或 int）在 apply 階段沒驗，這部分交給 `check`/`benchmark.validate`，我沒有追進 `benchmark.py`；`/home/ben/dexmart-rag-sealed/bv6/` 內除了 `gen6.py` 以外的檔案沒有打開；沒有用真實的 adjudicate/samefact 決定檔跑 apply。

---
claude_2 follow-up (2026-10-28): 🟢 applied — the same check now covers `rewrite` rows; test `test_bv6_apply_refuses_malformed_rewrite`; test_bv6.py 14 passed.

claude_2 follow-up 2 (2026-10-28): an adjudicator wrote keep rows with only doc_id and section_index; check then crashed with KeyError evidence after apply had overwritten the row. The guard now requires doc_id, section_index, section_title and evidence on every keep / rewrite relevant row; test `test_bv6_apply_refuses_keep_without_evidence`; test_bv6.py 15 passed. Same guard, stricter field set, so no new review round.
