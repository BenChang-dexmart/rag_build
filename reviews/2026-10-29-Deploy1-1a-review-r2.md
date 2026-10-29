# Deploy-1 1a round 2 — rag-reviewer（2026-10-29，commits 10879e0、b1ebce3）

原文由 claude_2 照 reviewer 回覆存檔（reviewer 不在 `rag/` 內寫檔），未刪改。

---

結論：不通過
審核範圍：Deploy-1 phase 1a round 2（commit 10879e0、b1ebce3）；/data/Dexmart/rag/deploy/logstore.py、redact.py、inputs.py、app.py、acceptance.py、config.py、auth.py、load.py、deploy/tests/、deploy/README.md、/data/Dexmart/rag/eval/results/Deploy1_1a.json；spec 為 docs/MILESTONES.md:3237-3735（item 6 :3343、16 :3418-3457、17 :3459、30(a) :3605、33 :3639、34 :3669）

需求核對（round 1 發現與操作員決定項目之追蹤）
| # | 需求（引自 MILESTONES.md） | 狀態 ✅/⚠️/❌ | 證據（file:line 或命令結果） |
|---|---|---|---|
| R1-發現1 | 16 步驟 3「adds `redacted_by` and `content_sha256`」；步驟 4「The added keys may be only `redacted_by` and `content_sha256`」；末項 verifier 接受「content no longer matches its sha256」須有 redaction record 且符合步驟 4 | ✅ 已修（但引入新 🔴，見發現 1） | logstore.py:40-46（`redacted_fields` 移除，`rec_hash` 回到單純 content hash）、:222（每筆 `nonce`）、:612（nonce 隨文字一起遮蔽）、:459-470（verifier 以 redaction record 的 `old_sha256`/`new_content_sha256` + 較早 anchor 接受）；test_33d6 `assert_no_hash_confirms` 通過（test_logstore.py:316-346） |
| R1-發現2 | 30(a)「on all 547 dev questions … 0 differences. Run on this machine with the iGPU」 | ✅ 已修 | scratchpad/parity_live.json（2026-10-29 19:38）：`compared 547, n_differences 0, dense_live_encoded 547`，by_set dev_v5 `compared 168, needs_igpu 0`；embed.py:732-737 reranker 無 CPU fallback（非 Intel GPU 直接 SystemExit），故 168 題 rerank 分數只可能來自 iGPU。附註：來源檔在 session scratchpad 而非 repo；Deploy1_1a.json `live_igpu: true` 是 claude_2 手改（acceptance.py:129 的 `live_allowed` 在 merge 時查 GPU holder，工具原本寫 false） |
| R1-發現3 | 6 只含 Cf 字元的問題應視為空 | ✅ 已修 | inputs.py:37-39 `is_empty`、:79；test_30h 新增 `"​"`、`" ​⁠ "`、`"﻿　"` → 400 且不進 worker |
| R1-決定2 | 6「Questions are NFKC-normalized … then two checks run」；送入搜尋的文字 | ⚠️ 未變更（claude_2 以 decision 16 裁定，只記在 README.md:36-38 與 Deploy1_1a.json `rulings_decision16`） | inputs.py:6-9、:76-78：search 收 `clean(raw)`（未 NFKC） |
| R1-決定3 | 17 `status` 集合「`ok`, `error`, `rejected_busy`, `rejected_input`, `refused_guard`, `outside_hours`」 | ⚠️ 實作新增集合外的 `rejected_rate`（config.py:17-18、app.py:344-345、load.py:128、metrics） | spec 17 條文未改；MILESTONES.md 自 8c1edce 後無變更（`git log -- docs/MILESTONES.md`） |
| R1-決定4 | 34「8-hour soak … growth > 25 % fails」；33(d4)/(g3) 真實 OS 使用者 | ⚠️ 未變更 | Deploy1_1a.json items：`33d4 pending`、`33g3 pending`、`34 partial (load reported; 8-hour soak pending)`、load `live_igpu_rerank: False`；unittest 4 skipped |
| 16 步驟 1「…`.r<n>.closed.jsonl`」、步驟 2-5 可對已關閉並 anchored 的檔案做遮蔽 | 16 | ❌ 第二次遮蔽同一檔案必失敗（發現 1） | probe B2 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🔴 | /data/Dexmart/rag/deploy/logstore.py:655-657（`check_redaction` 後 `chain_ok(old_recs)`）與 :370-375 `chain_ok` | round 2 改為「被遮蔽紀錄不再重現 sha256」後，`chain_ok` 對任何已含遮蔽紀錄的 `.r<n>` 檔都回 False；`redact()` 把這當成「舊檔不驗證」而中止。同一天檔只能遮蔽一次，之後任何人的 erasure／retention 遮蔽（item 16、20）都做不到。此為 round 2 修正引入的回歸（round 1 的設計會重現原 hash，故不觸發） | probe B2：alice、bob 同在 `req-2026-10-29.closed.jsonl`；先遮蔽 alice（verify ok, 檔名 `.r1.closed.jsonl`），再遮蔽 bob → `RedactionAborted: redaction aborted: the old file does not verify`（RedactionAborted 繼承 SystemExit）；`logstore.chain_ok(r1 檔)` → False，而同時 `verify(cfg)["ok"]` → True。bob 的文字仍留在 log。無測試涵蓋連續兩次遮蔽 | 舊檔完整性檢查應改用與 verifier 相同的規則（已遮蔽紀錄以其 redaction record 與較早 anchor 驗證），並加「同檔第二次遮蔽（另一人、另一欄位）」測試 |
| 🟡 | /data/Dexmart/rag/deploy/logstore.py:612 `idx = {i: f + [NONCE] … if f and NONCE in recs[i]}` | 沒有 `nonce` 鍵的目標紀錄被靜默排除在遮蔽計畫外，回傳的 `targets` 數與結果不提示任何略過 | probe A2：一筆以 round 2 之前格式（無 nonce）寫入、鏈完整的 alice 紀錄 r9，`verify` ok；`redact({"r0","r9"})` 回 `targets: 2`（r0 的 start+request），`synthetic question 9 by alice` 仍在 log，verify 仍 ok。目前尚無正式 state root，影響限於 round 2 之前建立的任何 store | 目標紀錄缺 nonce 時應中止並回報（或在不含 nonce 的情況下照常遮蔽），不可靜默略過 |
| 🟢 | /data/Dexmart/rag/deploy/acceptance.py:129、:157 | 30(a) 的 `live_igpu` 由 merge 當下 `live_allowed()` 查 GPU holder 決定，不是 parity 執行時的實況；parity.py 輸出也沒有裝置欄位 | 本次實際發生：standalone 跑完後 merge 時 chrome 持有 renderD128 → 工具寫 `live_igpu: false`，claude_2 手改為 true（Deploy1_1a.json `live_reason`）。驗收檔的關鍵欄位靠人工修正 | 由 parity 執行本身記錄 reranker 的 `device_name`（embed.py:748 已有）並由 merge 沿用 |

獨立驗證
- `python3 -m py_compile deploy/*.py deploy/tests/*.py` → COMPILE_OK
- `deploy/.venv/bin/python -W ignore -m unittest discover -s deploy/tests -t .`（pytest 未裝）→ Ran 77 tests in 68.5s, OK (skipped=4)；與 Deploy1_1a.json `tests {n:77, pass:73, fail:0, skip:4}` 一致；4 skip 仍為 OS 使用者未建立
- probe B2（不變量：同一閉檔連續兩次遮蔽）→ 第二次 `RedactionAborted: the old file does not verify`；`chain_ok(.r1 檔)=False` 而 `verify ok=True`（兩套規則不一致）
- probe A2（測試未涵蓋輸入：無 nonce 的目標紀錄）→ 靜默未遮蔽，`targets: 2`，verify ok
- probe C（測試未涵蓋輸入：真實題 `﻿PJI57 的 CANopen 節點 ID 預設值`、`​PJI106 最大電流`）→ `clean()` 保留 BOM/ZWSP，但 `Analyzer(('aliases','terms','doc_product')).query` 的 tokens 與無前綴相同（`['pji57','的','canopen','節點','id','預設','設值','#product:pji57']`）；無問題
- `python3 … parity_live.json` → `n 547, compared 547, n_differences 0, dense_live_encoded 547, seconds 516`，dev_v5 `needs_igpu 0`；檔案位於 /data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/parity_live.json（不在 repo）
- `git log --oneline -3 -- docs/MILESTONES.md` → 最後一次 8c1edce（Benchmark-10）；10879e0 未改 MILESTONES，Deploy-1 Result（:3813）仍為「(pending.)」。caller 所述「docs/MILESTONES.md (Deploy-1 Result)」變更不存在
- `git show --stat 10879e0 / b1ebce3` → 只動 deploy/ 與 eval/results/Deploy1_1a.json；無新外部依賴（logstore 只新增 `import secrets`）

範圍檢查：無越界（無 LLM／外部 API／新模型；retrieve.py、package.py、llm1.CODE 未變）。

需操作員決定：
- 1. item 17 狀態集合外新增 `rejected_rate`（HTTP 429）：claude_2 以 decision 16 裁定，但 MILESTONES item 17 條文未改；是否核准修改條文（含 item 25/34/36 計數定義）。
- 2. item 6 NFKC：送入搜尋的仍是未 NFKC 原文（只有檢查與紀錄用 NFKC），同 round 1 決定 2；已記入 README 與 Deploy1_1a.json `rulings_decision16`，條文未改。
- 3. item 16 步驟 4「only the approved fields may differ」：實作把 `nonce` 列入每筆 redaction record 的 fields 並一併遮蔽（spec 的欄位例子無此項）；是否接受並補進條文。
- 4. 1a 驗收狀態：30(a) 已達 547/547，但 8 小時 soak、33(d4)/(g3)（install.sh）仍 pending；且 30(a) 來源檔在 session scratchpad、`live_igpu` 為手改。是否可標「claude_2 ACCEPTED（待最終驗收）」。
- 5. Deploy-1 Result 段仍為「(pending.)」，round 1 與本輪的裁定只存在 README／結果檔；是否要求 claude_2 更新 Result。

未檢查：docgap.py / curate.py / tiers.py / release.py / ops.py 內部邏輯；install/ 與 systemd 單元；TLS／ufw；30(f) audit hook；requirements-deploy.txt hash；iGPU 即時 rerank 路徑（依指示未載入）；redact.py 步驟 6 的 package 改名流程只看測試結果；round 1 已 ✅ 的其他需求未重審。
