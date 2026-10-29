# Deploy-1 1a round 5 — rag-reviewer（2026-10-29，commit 9e39284）

原文由 claude_2 照 reviewer 回覆存檔（reviewer 不在 `rag/` 內寫檔），未刪改。

---

結論：通過
審核範圍：Deploy-1 phase 1a round 5（follow-up，commit 9e39284，HEAD 對 deploy/ 與 Deploy1_1a.json 無再更動）；/data/Dexmart/rag/deploy/logstore.py、/data/Dexmart/rag/deploy/tests/test_logstore.py、/data/Dexmart/rag/eval/results/Deploy1_1a.json；只核對 round 4 的一項 🟡 與修正是否引入新 🔴。spec 為 docs/MILESTONES.md item 16 步驟 4–5（:3440-3449）。

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 ✅/⚠️/❌ | 證據（file:line 或命令結果） |
|---|---|---|---|
| R4-🟡 | item 16 步驟 5「anchors it, and only then is the old file deleted」／步驟 4「aborts, keeps the old file and reports」：handoff 失敗後的孤兒新檔永久阻塞後續所有遮蔽 | ✅ 已修 | logstore.py:761-774 `chmod`+`fsync_dir`+`write_handoff` 包在 `try`，`except BaseException` 時 `out.unlink(missing_ok=True)`、fsync 目錄、改拋 `RedactionAborted("digest handoff … failed (…); new file removed, old file kept; run it again")`；:566-583 `finish_superseded()` 讀 `read_handoff`，新檔「無 anchor 且無任何帶 `redaction_id` 的 handoff」→ 視為孤兒刪除（:584-586 chmod 0600 後 unlink），同 segment 的舊檔保留（:588-590 跳過）；有 handoff 但未 anchor → 訊息改為「redaction paused … has a handed-off digest but is not yet anchored … run it again after the next anchor」；anchored 但不驗證 → 另一訊息；:594-595 刪孤兒後遞迴一次處理「孤兒底下已完成的 pair」。anchor.py:17-30 只依 handoff 檔名複製、不刪 handoff 檔，所以「無 handoff」判定不會因 anchor 消耗 handoff 而誤判。test_logstore.py:386-409、:411-434 兩項新測試（handoff 拋 OSError(28)→新檔不存在、verify ok、重跑成功；手工孤兒→下次遮蔽移除、alice 文字消失、verify ok、只剩 1 檔）皆通過。Probe J／K／L／M／N（見下）皆符合預期 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🟢 | /data/Dexmart/rag/deploy/logstore.py:688（`finish_superseded(cfg, anchors)` 回傳值被丟棄）、:800（回傳 dict 只含本次 `files`） | `finish_superseded` 刪掉的孤兒檔與完成前次 pair 時刪掉的舊檔，都不出現在 `redact()` 的回傳（CLI 輸出）中；操作員只看到 verify 的「superseded … still present」錯誤消失，不知道是哪個檔、為何被刪 | Probe K：anchor 後重跑 bob r3 → 輸出 `files` 只有 `[{old: 10-28.closed, new: 10-28.r1}]`，但同一次呼叫也刪了孤兒 `10-28.r1`（舊）與完成 10-29 pair 的 `10-29.closed`，輸出不提；Probe L 同樣（`10-28.r2` 孤兒被刪未回報）。無資料遺失（舊檔完整、verify ok），純回報完整性 | 把 `finish_superseded` 的回傳併入 `redact()` 回傳（例如 `finished`／`orphans_removed` 欄位）供 CLI 列印 |

獨立驗證
- `python3 -m py_compile deploy/logstore.py deploy/tests/test_logstore.py` → COMPILE_OK
- `deploy/.venv/bin/python -W ignore -m unittest discover -s deploy/tests -t .`（pytest 未裝）→ Ran 89 tests in 147.5s, OK (skipped=4)；與 Deploy1_1a.json `tests {n:89, pass:85, fail:0, skip:4}` 一致（round 4 為 87）
- `git diff 9e39284 HEAD --stat -- deploy/ eval/results/Deploy1_1a.json` → 空（HEAD 與受審 commit 相同）；`git status` clean
- 不變量（fail-closed、舊檔不動）：Probe M（測試未涵蓋）孤兒內容為非 JSON 垃圾 `{"garbage": tr` → 下次 bob r9 遮蔽把孤兒刪除，`10-28.closed` 仍在且 sha256 不變，`verify ok True`
- Probe J（測試未涵蓋：alice 跨兩個日檔，10-28 handoff 成功並 anchor，10-29 的 handoff 拋 OSError(28)）→ 訊息「digest handoff for req-2026-10-29.r1.closed.jsonl failed (OSError); new file removed, old file kept」；檔案 `10-28.r1`、`10-29.closed`（無 r1）；handoff 只有 10-28.r1；`verify ok True`；重跑 alice → `10-28.r2`、`10-29.r1`，targets 12，`verify ok True`，alice 文字全數消失
- Probe K（測試未涵蓋：10-28 有無 handoff 的孤兒 r1，同時 10-29 有已 handoff 未 anchor 的 r1）→ 未 anchor 重跑 → 「redaction paused … has a handed-off digest but is not yet anchored」、五個檔案皆不動（fail closed，孤兒亦暫留）；anchor 後重跑 bob r3 → 孤兒刪除、10-29.closed 刪除、新的 10-28.r1 產生，最終 `10-28.r1`、`10-29.r1`，`verify ok True`，alice 10-29 文字消失、未被指定的 alice 10-28 文字仍在
- Probe L（測試未涵蓋：已 anchor 的 r1 之上出現孤兒 r2，r0 已不存在）→ verify 先報 superseded；bob r9 遮蔽後 r2 孤兒刪除、遞迴無殘留，`verify ok True`；再對 alice r1 遮蔽 → `10-28.r2`，r0/r1 `question` 皆 `[redacted]`，`verify ok True`
- Probe N（測試未涵蓋：handoff 期間 KeyboardInterrupt）→ 呼叫端收到 `RedactionAborted`（`__cause__` KeyboardInterrupt），新檔已移除、handoff 目錄無 redaction 項
- Probe script：/data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/probe_r5.py（唯讀、合成暫存 store）

範圍檢查：無越界（commit 只動 caller 所列 3 個檔案加 reviews/ 存檔；無新依賴、無 LLM／外部 API；retrieve/package/embed 未變）。依指示未載入 iGPU reranker。

需操作員決定：
- 無（round 4 決定 1「是否要求 1a 內補齊」已由本輪修正落實；round 3 決定 1 依 claude_2 裁定列入最終驗收清單，本輪未再檢查）。

未檢查：`unclosed` 狀態段落的孤兒路徑（`superseded_files` 依 state 分組，邏輯相同但未以 unclosed 檔實測）；`write_handoff` 本身在 ENOSPC 下留下半行 JSON handoff 檔時 `read_handoff` 的行為（既有風險，close_day :306 同樣依賴，非本輪引入）；iGPU 即時 rerank；redact.py 步驟 6 其他文字存放區；Deploy1_1a.json 其他欄位（只核對 tests 計數）；round 1–4 已 ✅ 的其他需求未重審。
