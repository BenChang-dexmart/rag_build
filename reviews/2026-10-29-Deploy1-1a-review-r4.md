# Deploy-1 1a round 4 — rag-reviewer（2026-10-29，commit 93d354a）

原文由 claude_2 照 reviewer 回覆存檔（reviewer 不在 `rag/` 內寫檔），未刪改。

---

結論：有條件通過
審核範圍：Deploy-1 phase 1a round 4（follow-up，commit 93d354a）；/data/Dexmart/rag/deploy/logstore.py、deploy/redact.py、deploy/parity.py、deploy/acceptance.py、deploy/tests/test_logstore.py、deploy/tests/test_parity_device.py、eval/results/Deploy1_1a.json、eval/results/Deploy1_1a_parity.json；spec 為 docs/MILESTONES.md item 16 步驟 4–5（:3440-3449）、30(a)（:3605）。只核對 round 3 的兩項發現與修正是否引入新 🔴。

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 ✅/⚠️/❌ | 證據（file:line 或命令結果） |
|---|---|---|---|
| R3-🟡 | item 16 步驟 5「`dexrag-anchor` anchors it, and only then is the old file deleted」：paused 後的舊檔 `.r<n>` 殘留、`verify` 不報、重試不處理 | ✅ 已修 | logstore.py:151-165 `superseded_files()` 列出同 segment 較低 `r` 的檔；:484-486 `verify` 對每個殘留檔加 error「superseded by … but still present」；:558-581 `finish_superseded()` 只在較新檔有 `redaction_id` 的 anchor（檔名與 sha256 相符）且 `chain_ok` 通過時刪除舊檔，否則 `RedactionAborted`（fail closed）；:672 `redact()` 在 `wait_anchor()` 後、建 plan 前呼叫。redact.py:140-157 `anchor_waiter` 逾時訊息改為「finished by running it again」。test_logstore.py:353-384、:386-407 兩項新測試通過。Probe F／G／I（見下）皆通過：殘留檔刪除、verify ok、alice 文字不存在於 logs 目錄任何檔 |
| R3-🟢 | 30(a)「Run on this machine with the iGPU」：`met` 應檢查 Intel GPU；parity 檔內容未以 hash 綁進 Deploy1_1a.json；code hash 取自 merge 當下 | ✅ 已修 | acceptance.py:112-125 `igpu_status` 要求 `"Intel" in name` 且 `arch.startswith("GPU")`，與 embed.py:731-738 `_igpu` 同規則；parity.py:24、:48-49、:94-96 在執行前 hash `parity.py/search.py/tiers.py` 並寫 `code_sha256`、`run_started/finished`；acceptance.py:128-146 `code_status`／`parity_status` 以記錄值比對現行檔案；:201-204 寫 `parity_file_sha256`、`code_sha256_recorded`、`code_sha256_current`。test_parity_device.py:47-78 兩項新測試通過（CPU／NVIDIA／Intel CPU → False；缺 hash 或任一檔 hash 不符 → pending）。實際檔案：`sha256sum` 三檔 = parity 檔 `code_sha256` = Deploy1_1a.json `code_sha256_recorded` = `code_sha256_current`；`parity_file_sha256` c68eb9cb… = `sha256sum eval/results/Deploy1_1a_parity.json`；parity 為重跑（run 20:16:23–20:24:51，`seconds` 507.9，commit 20:26），除新欄位與 `seconds` 外與 round 3 檔逐鍵相同（547/547、0 差異、`Intel(R) UHD Graphics (iGPU)`） |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🟡 | /data/Dexmart/rag/deploy/logstore.py:558-581 `finish_superseded()` 與 :735-751（新檔寫入、`chmod 0400` 之後才 `write_handoff`） | 本輪修正引入的新路徑：若新檔 `.r<n+1>` 已寫入但 `write_handoff` 失敗（磁碟滿、handoff 目錄不可寫、process 被 kill），新檔沒有 digest，永遠不會被 anchor；之後**任何**遮蔽（包含不相干的人、不相干的檔）都在 `finish_superseded` 被 `RedactionAborted` 擋下，且訊息「not yet anchored or does not verify」暗示等 anchor 即可，實際上等再久也不會解；沒有自動或文件化的恢復路徑。舊檔保留、verify 有報告（符合步驟 4「aborts, keeps the old file and reports」），無資料遺失，但 erasure／retention（item 20）遮蔽從此全部阻塞直到有人手動刪除孤兒檔 | Probe H：`write_handoff` 改為拋 `OSError(28)` 後遮蔽 alice r0 → 檔案 `10-28.closed` + `10-28.r1.closed`（無 handoff）；之後兩次對 bob r9（另一個日檔）的遮蔽、中間各跑一次 anchor，皆 `redaction aborted: req-2026-10-28.r1.closed.jsonl replaced an older copy … not yet anchored`；alice r0 原文仍在磁碟 | 新檔寫入後、handoff 之前失敗時，在 `except` 裡把新檔一併 unlink（與 :741-743 check 失敗時相同處理），或讓 `finish_superseded` 對「無 handoff 且無 anchor」的孤兒檔改為刪除新檔讓重試從舊檔重做；訊息要區分「handoff 已寫、等 anchor」與「無 handoff、不會自解」；補一個 handoff 失敗後重試的測試 |

獨立驗證
- `python3 -m py_compile deploy/*.py deploy/tests/*.py` → COMPILE_OK
- `deploy/.venv/bin/python -W ignore -m unittest discover -s deploy/tests -t .`（pytest 未裝）→ Ran 87 tests in 70.9s, OK (skipped=4)；與 Deploy1_1a.json `tests {n:87, pass:83, fail:0, skip:4}` 一致（round 3 為 83，新增 4 項）
- `unittest` 單跑 2 項新 logstore 測試 + test_parity_device（7 項）→ OK
- 不變量：`sha256sum deploy/parity.py deploy/search.py deploy/tiers.py` → 36522dbd…、082a8660…、c0b821de…，三者 = Deploy1_1a_parity.json `code_sha256` = Deploy1_1a.json `code_sha256_recorded` = `code_sha256_current`；`sha256sum eval/results/Deploy1_1a_parity.json` c68eb9cb… = Deploy1_1a.json `parity_file_sha256`；`git diff HEAD~1 HEAD -- Deploy1_1a_parity.json` 只有 `seconds` 516.5→507.9 與新增 `code_sha256`/`run_started`/`run_finished`；30(a) `status met`、`live_igpu True`、`needs_igpu 0`
- Probe F（測試未涵蓋：alice 跨兩個日檔，10-28 完成、10-29 在 step 5 paused；未 anchor 就重試 → 正確 abort「not yet anchored」、檔案不變；anchor 後由 bob r3 的不相干遮蔽觸發）→ `10-29.closed` 刪除、`files [{old: 10-28.r1, new: 10-28.r2}]`，`verify ok True`，alice 文字全數消失
- Probe G（測試未涵蓋：paused 後含 redaction record 的當日檔先 close+anchor，隔天再由 carol 的 out-of-cycle 遮蔽觸發）→ 殘留 `10-29.closed` 刪除，`verify ok True`，alice 文字消失
- Probe I（測試未涵蓋：out-of-cycle `.s1` 段落在 step 5 paused，anchor 後重試）→ `s1.closed` 刪除、`s1.r2`，`verify ok True`，alice 文字消失
- Probe H（測試未涵蓋：handoff 寫入失敗）→ 見發現 🟡
- `git show --stat 93d354a` → 只動 caller 所列 8 個檔案；`git status` clean；acceptance.py 新增 `from deploy.parity import CODE_FILES`（parity.py 頂層只 import deploy.config，embed 仍在 `run()` 內延遲載入），無新第三方依賴

範圍檢查：無越界（無 LLM／外部 API／新模型；parity.py 只加 hash 與時間記錄；retrieve.py、package.py、embed.py 未變）。依指示未載入 iGPU reranker。

需操作員決定：
- 1. 發現 🟡（handoff 失敗後的孤兒新檔永久阻塞後續遮蔽）：spec 未定義遮蔽本身的 crash recovery，只定義 abort 要保留舊檔並回報（已做到）。是否要求在 1a 內補齊，或列入 1b 前修正清單。
- 2. round 3 決定 1（item 17 status 集合、item 6 NFKC、item 16 `nonce` 條文）依 claude_2 裁定已列入最終驗收清單；本輪未再檢查。

未檢查：iGPU 即時 rerank 路徑（依指示未載入）；`unclosed` 狀態檔的 paused／retry；redact.py 步驟 6 其他文字存放區在 paused 後重試時是否重複套用；docgap.py / curate.py / tiers.py / release.py / ops.py 內部；install/ 與 systemd；8 小時 soak；round 1–3 已 ✅ 的其他需求未重審。

Probe script（唯讀、合成暫存 store）：/data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/probe_r4.py；unittest 全文：/data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/r4_tests.txt
