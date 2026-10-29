# Deploy-1 1a round 3 — rag-reviewer（2026-10-29，commit 4eeb6ed）

原文由 claude_2 照 reviewer 回覆存檔（reviewer 不在 `rag/` 內寫檔），未刪改。

---

結論：有條件通過
審核範圍：Deploy-1 phase 1a round 3（commit 4eeb6ed）；/data/Dexmart/rag/deploy/logstore.py、deploy/parity.py、deploy/acceptance.py、deploy/tests/test_logstore.py、deploy/tests/test_parity_device.py、eval/results/Deploy1_1a.json、eval/results/Deploy1_1a_parity.json、docs/MILESTONES.md Deploy-1 Result（:3813-3823）；spec 為 docs/MILESTONES.md item 16（:3418-3457）、17（:3472）、30(a)（:3605）

需求核對（round 2 發現之追蹤）
| # | 需求（引自 MILESTONES.md） | 狀態 ✅/⚠️/❌ | 證據（file:line 或命令結果） |
|---|---|---|---|
| R2-🔴 | 16 步驟 1-5：已關閉並 anchored 的檔可再次遮蔽；步驟 4「The old file's records must still verify against the old anchors」 | ✅ 已修 | logstore.py:365-412 `RedactionCtx` / `record_check` 成為 verifier 與 `redact()` 舊檔檢查共用的單一規則；:673 `old_ctx` 以本次之前的 anchors 與 redaction records 建立；:695 `chain_ok(old_recs, ctx=old_ctx)`。test_logstore.py:254-283 `test_16_33d3_redaction_repeated_on_the_same_closed_file`（同檔三次：alice、bob、alice 再次）通過。Probe A（`.s1` 段落連續兩次 → `s1.r2`，verify ok）、Probe B（兩個日檔、三次遮蔽 → `10-28.r2`、`10-29.r3`，verify ok，alice 文字全數消失）皆通過 |
| R2-🟡 | 16 步驟 4「Any other difference aborts, keeps the old file and reports」：缺 `nonce` 的目標不可靜默略過 | ✅ 已修 | logstore.py:644-647 缺 `nonce` 的目標紀錄 → `RedactionAborted`，訊息含 seq、segment、request_id；test_logstore.py:320-346 通過（舊檔 bytes 不變、無 `.r1`、verify ok） |
| R2-🟢 | 30(a)「Run on this machine with the iGPU」：`live_igpu` 應由 parity 執行本身記錄 | ✅ 已修 | parity.py:27-38 `record_reranker_device` 包裝 `embed.reranker`，:86 輸出 `reranker_device`；acceptance.py:111-119 `igpu_status` 只看 parity 檔，:153、:176-178 `met` 需 `n_differences 0` 且 `live_igpu is True`；test_parity_device.py 3 項通過（merge 時 `live_allowed` / `gpu_ok` 被 mock 為 AssertionError 仍通過）。Deploy1_1a_parity.json（mtime 20:03:40）`reranker_device.device_name = "Intel(R) UHD Graphics (iGPU)"`，與 round 2 的 parity_live.json 除 `seconds`（516.5 vs 516.0）與新欄位外逐鍵相同；embed.py:731-738 `_igpu` 對非 Intel GPU 直接 SystemExit |
| R2-決定 5 | Deploy-1 Result 段應記錄裁定 | ✅ 已更新 | MILESTONES.md:3815-3823 記錄 round 1/2、30(a)、claude_2 依 decision 16 的裁定 1-5；deploy/README.md:34 指向 decision 16 |
| R2-決定 1-3 | item 17 狀態集合、item 6 NFKC、item 16 步驟 4 欄位清單 | ⚠️ 規格條文未改（claude_2 裁定記在 Result，條文仍為舊文） | MILESTONES.md:3472 仍為六個 status；:3442 欄位例子無 `nonce`；`git log -- docs/MILESTONES.md` 本輪只動 Result 段 |
| R2-決定 4 | 1a 驗收狀態 | ⚠️ 依裁定 4 尚未標記 | Deploy1_1a.json items：`33d4 pending`、`33g3 pending`、`34 partial (load reported; 8-hour soak pending)`；4 skip 仍為 OS 使用者未建立 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🟡 | /data/Dexmart/rag/deploy/logstore.py:707-709（`wait_anchor()` 後的「redaction paused … old file kept」）與 :136-148 `segments()`（同一 segment 只保留最高 `r`） | 遮蔽在「新檔已寫、anchor 尚未到」時中止後，新檔 `.r<n+1>` 保留在磁碟，舊檔 `.r<n>` 永遠不會再被刪除：之後 `segments()` 只看最高 `r`，重試時以 `.r<n+1>` 為舊檔，`.r<n>` 連同被遮蔽者的原文留在 logs 目錄；`verify` 不報告、重試回傳成功。非本輪修正引入（:709 與 `segments()` 未變），但 round 2 時第二次遮蔽必失敗，此路徑現在才可達。production 路徑 redact.py:152-160 `wait_anchor` 25 分鐘逾時同樣在 :707 拋出，狀態相同 | Probe C：alice 遮蔽完成（`r1`）；bob 遮蔽時 `wait_anchor` 為 no-op → `redaction paused: req-2026-10-29.r2.closed.jsonl not anchored yet; old file kept`；anchor 後重試 → `files [{old: r2, new: r3}]`、`verify ok True`；但 `req-2026-10-29.r1.closed.jsonl`（0400）仍含 `synthetic question 3 by bob` 與 `Name bob`，`segments()` 未列出該檔 | 中止時要嘛刪除未 anchored 的新檔（讓重試從舊檔重做），要嘛重試／`verify` 要發現並處理同 segment 較低 `r` 的殘留檔；加「paused 後重試」測試，斷言舊檔的文字不再存在於 logs 目錄任何檔案 |
| 🟢 | /data/Dexmart/rag/deploy/acceptance.py:111-119 `igpu_status`、:166-175 | `met` 只要求 parity 檔 `reranker_device.device_name` 非空，不檢查是否為 Intel GPU；`--parity` 重用檔的內容未以 sha256 綁進 Deploy1_1a.json，`source` 字串宣稱「the standalone run used the code hashed below」但 hash 取自 merge 當下的檔案 | Probe D：`igpu_status({"reranker_device": {"device_name": "CPU", ...}})` → `(True, "... ran on CPU (None)")`；一個由改過的 parity.py／embed.py 產生或手改的 `--parity` 檔即可讓 30(a) 標 `met`。本次實際檔案為 `Intel(R) UHD Graphics (iGPU)`，未發生 | 比照 embed.py:731-738 檢查 `Intel` 與 GPU；在 parity 輸出記錄 parity.py／search.py 的 sha256 與時間，merge 時比對而非重算 |

獨立驗證
- `python3 -m py_compile deploy/*.py deploy/tests/*.py` → COMPILE_OK
- `deploy/.venv/bin/python -W ignore -m unittest discover -s deploy/tests -t .`（pytest 未裝）→ Ran 83 tests in 68.5s, OK (skipped=4)；與 Deploy1_1a.json `tests {n:83, pass:79, fail:0, skip:4}` 一致
- 不變量：Deploy1_1a_parity.json 與 round 2 的 parity_live.json 逐鍵比對 → 只有 `seconds`（516.5 vs 516.0）不同、新增 `reranker_device`；`n 547, compared 547, n_differences 0, dense_live_encoded 547`，dev_v5 `needs_igpu 0`
- `sha256sum deploy/search.py deploy/tiers.py deploy/parity.py` → 與 Deploy1_1a.json `30a.result.code_sha256` 三者相同（082a8660…、c0b821de…、a6fc0c72…）
- Probe A（測試未涵蓋：out-of-cycle `.s1` 段落連續兩次遮蔽，不同人、不同欄位）→ `s1.r1` → `s1.r2`，`targets 6`，verify ok，`Name bob` 不存在於任何檔
- Probe B（測試未涵蓋：跨兩個日檔、三次遮蔽、redaction record 落在第三天的檔）→ `10-28.r2`、`10-29.r3`，verify ok，舊檔皆刪除
- Probe C（測試未涵蓋：第二次遮蔽 paused 後重試）→ 見發現 🟡
- Probe E（測試未涵蓋：平凡紀錄偽造 `redacted_by` 為真實 redaction id 並重算 `content_sha256`）→ `verify ok False`，`(10, 'redacted record without a matching redaction record')` 加檔案 hash 不符；正確拒絕
- `git show --stat 4eeb6ed` → 只動 caller 所列 7 個檔案；`git status` clean；無新依賴（parity.py 只加 wrapper）

範圍檢查：無越界（無 LLM／外部 API／新模型；retrieve.py、package.py、llm1.CODE 未變；parity.py 的包裝只記錄 embed.py 已有的 `device_name`／`device_architecture`，不設定裝置）。

需操作員決定：
- 1. item 17 status 集合（`rejected_rate`）、item 6 NFKC、item 16 步驟 4 `nonce`：claude_2 已依 decision 16 裁定並記在 Result（:3818-3821），但 MILESTONES 規格條文（:3442、:3472）仍與程式不一致；rag/CLAUDE.md 規定條文只有操作員核准才能改，故仍待操作員決定是否核准條文修訂。
- 2. 發現 🟡 的「paused」路徑 spec 未定義（item 16 步驟 5 只說 anchor 後刪舊檔）：是否要求在 1a 內補齊，或列入 1b 前修正清單。
- 3. 30(a) 的 iGPU 執行本身我無法重跑（指示不載入 reranker）；證據為 parity 檔記錄的裝置名稱與 embed.py 無 CPU fallback。是否接受此證據等級。
- 4. 1a 驗收：依裁定 4，8 小時 soak（34）、33(d4)/(g3) 仍 pending；本輪無 🔴，是否可讓 claude_2 在 soak 與 install.sh 項目完成後標「claude_2 ACCEPTED（待最終驗收）」。

未檢查：iGPU 即時 rerank 路徑（依指示未載入）；`unclosed` 段落的重複遮蔽；redact.py 步驟 6 其他文字存放區的重複遮蔽；docgap.py / curate.py / tiers.py / release.py / ops.py 內部；install/ 與 systemd；8 小時 soak；round 1、2 已 ✅ 的其他需求未重審。

Probe scripts (read-only, synthetic temp stores): /data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/probe_r3.py and /data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/probe_c2.py; unittest summary at /data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/r3_tests.txt.
