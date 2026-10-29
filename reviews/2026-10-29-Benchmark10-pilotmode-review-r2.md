# Benchmark-10 pilot-mode fix round 2 — reviewer（2026-10-29，commit 4391c92）

原文由 claude_2 照 reviewer 回覆存檔（reviewer 唯讀），未刪改。

---

結論：可以合併

判定：通過。前次四項都已修好，本次修正沒有帶進新的 🔴。

| 前次項目 | 狀態 | 證據 |
|---|---|---|
| 🟡 `proposal_yields` 分子要依 `_src` 計算，k > n 要拒絕 | 已修 | /data/Dexmart/rag/eval/bv10.py:1038-1042。ABSTAIN 只數 `_src == "gate/abstain.<scope>.jsonl"` 的列。I-ABSTAIN 只數 `_src == "gate/iabstain.jsonl"` 且 `doc_id == scope` 的列。k > n 時 raise `refused: assignable_exceeds_proposed, scope: <s>`；`exceeds` 已加進 VOCAB（bv10.py:155）。`_src` 是 `cmd_gate_add` 原樣寫入的 path（bv10.py:962-963），和 `cmd_proposal_volume` 讀的檔名（bv10.py:1068、1072）一致。測試在 /data/Dexmart/rag/test_bv10.py:1369（含標錯的 scope、沒有 `_src` 的系統性列、ABSTAIN 列的 `doc_id` 不算 scope）和 test_bv10.py:1388（k > n 被拒，且 `relay_ok` 接受這句拒絕訊息）。 |
| 🟡 `cmd_pool` 在 pilot 模式要在任何寫入前拒絕 | 已修 | /data/Dexmart/rag/eval/bv10.py:2529-2530。`lock_check()` 之後立刻 `if PILOT: raise Refused("refused: pilot")`，排在 `_hf8()` 和任何寫入之前。測試在 test_bv10.py:1409：把 `_hf8` mock 成一被呼叫就 AssertionError，`BENCH10_POOL` 指到 tmp，最後確認 tmp 底下沒有任何檔案。 |
| 🟢 `proposed: 0` 要和 `exhausted` 分開報 | 已修 | bv10.py:1055 的 `"exhausted": bool(n) and k == 0`。bv10.py:1088-1093：n = 0 時只印 head（含 `proposed: 0`），不印 `exhausted` 或 `count`；n > 0 且 k = 0 時才印 `exhausted: 1`。測試在 test_bv10.py:1396，同時檢查輸出行和 proposal_volume.json。`volume_plan` 和 `proposal_volume.json` 在 bv10.py 裡沒有其他使用者。 |
| 🟢 要有 Fraction 才算對的測試案例 | 已修 | test_bv10.py:1299-1300：`v(20, Fraction(16, 17)) == 25`，旁邊另一行 assert 示範 naive float 會得 26。我另外確認：拿掉 Fraction、改用 float 公式算 t=20、y=16/17，結果是 26，所以這個案例分辨得出兩者。 |

**新 🔴：** 沒有。本次 diff 只動了 yield 分子與拒絕條件、輸出欄位、pool 的提前拒絕，以及測試。沒有新增寫入路徑，也沒有放寬任何限制。

**lock_check：** full 模式與 `BV10_PILOT=1` 都通過：`unlocked False`，17 個檔案，0 個 mismatch。最後兩筆歷史是 unlock 20:34:35（reason `pilot-review-fix`）、lock 20:35:32，commit 時間 20:36。eval/、test_bv10.py、gen1_sets.py 工作樹乾淨。`sha256(gen10.py)` 等於 `gen1_sets.GEN10_SHA256`，gen10.py 沒有改動。

**測試：** `.venv/bin/python -m unittest test_bv10 test_sealed_guards test_gen1_host test_gen1` 共 176 個測試，結果 OK。

未檢查：gen10.py 內容（只比對 hash）、其他 sealed 檔與 holdout 檔、orchestrator 實際傳給 gate-add 的 path 形式（若傳 `./gate/...` 這類寫法，該 scope 的 k 會變 0，結果是報 exhausted、偏保守，不會把 yield 算高）、這次沒動到的命令、任何真實 agent run。
