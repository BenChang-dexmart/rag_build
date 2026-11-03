# HW-1 sealed + DEMO-1 item 5 review — rag-reviewer, 2026-11-04 (verbatim)

結論：有條件通過
審核範圍：HW-1 item 3（sealed 部分）、item 5；DEMO-1 item 5；commits 44bad26 / 64ca092 / e5e43d5 / d7de55b：`gpu_mvp4_sealed.sh`、`demo/parity.py`、`mvp3_gpu.py`、`demo/questions.json`、`docs/MILESTONES.md`、`docs/GPU-RUNBOOK.md`；資料 `/data/hw1-sealed/run1/MVP4_sealed_score.json`、`/data/hw1-sealed/run1/gpu_job/out/demo_parity.json`（只讀 keys / counts / ids）

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| HW-1 3 | only the dev survivors on the 206 sealed; errors 0 or not above baseline, no ABSTAIN-expected answered, answered within 2 points | ✅ | score.json：27b int4 199/206 err 0（+1.46 pt）pass；35B-A3B 191/206 err 2（−2.43 pt）fail；baseline 196/206 err 1（q6h4-030）。`eval/mvp4_score.py:85-87` 把 answered-an-ABSTAIN/CLARIFY 計為 error，三個 config 的 `errors` 清單中無此類項目 |
| HW-1 5 | table tier × candidate and the cheapest tier that passes item 3 | ✅ | MILESTONES.md:4227-4249 dev 表 + sealed 表；答案 27b int4 @ 48 GB |
| DEMO-1 5 | parity on the host; live top-10 == stored request; target ≥ 95 % identical; every difference listed by id | ⚠️ | demo_parity.json：70/150（46.7 %）、routed 56/136、`target_met=false`；80 個 diff id 已列出。機制跑了，目標未達；claude_2 歸因為跨 session 順序雜訊（我獨立驗證：host batch vs run12 54/136 不同，其中 37 同集合不同序；80 個 live diff 中 49 落在這 54 題）。是否以此結案是操作員決定 |
| DEMO-1 4 | prepared questions file | ✅ | 10 題對應 dev id 059/103/140/104/199/185/231/233/021/241，均不在 chunk_diff / reply_diff / status_diff 清單 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向 |
|---|---|---|---|---|
| 🟡 | `demo/test_demo.py:135`；`gpu_job/mvp4_out/qwen3.6-27b.jsonl` | 本機 `mvp4.OUT` 已被 HW-1 dev 主機輸出（11-03 21:25）覆蓋，demo 的 replay LLM 讀它，但測試與 run12 answers 比對 | `DEXRAG_MVP=3 pytest demo/test_demo.py` → 1 failed（mvp3-002 reply 文字不同；該題 request chunk 順序 run12 == host，差異純來自 LLM 重跑）。DEMO-1 Result 仍寫「Laptop tests pass」；item 6 筆電 smoke 模式現在回放的是 HW-1 文字而非 run12 | run12 輸出仍在 `gpu_job/mvp4_out_run12/`，無資料遺失；讓 replay/測試指向 run12 檔，或更新 Result 說明 |
| 🟡 | `docs/MILESTONES.md:4253` | 「Not done yet: survivors (27b int4, 35B-A3B) on the 206 sealed questions」與同節 4239-4249 的 sealed 結果自相矛盾 | 操作員讀 Result 會以為 sealed 未跑 | 刪除或改寫該行（Result 段 claude_2 可直接改） |

獨立驗證
- `python3 -m py_compile demo/parity.py mvp3_gpu.py mvp4.py; bash -n gpu_mvp4_sealed.sh` → OK
- `python3 -m pytest -q demo/ test_sealed_guards.py test_mvp_answer.py` → 20 passed, 6 errors（demo 測試未設 `DEXRAG_MVP=3` 時 `mvp3_gpu` 直接 exit）；`DEXRAG_MVP=3 pytest demo/test_demo.py` → 1 failed, 4 passed, 1 skipped（見發現 1）
- 不變量：demo_parity.json `chunks_identical_rate`、`routed_chunks_identical_rate` 與 counts 一致；`status_diff_ids ⊆ reply_diff_ids`；每個 reply_diff 都伴隨 chunk diff（無「同 chunk 但 reply 不同」的題）
- 未被測試涵蓋的輸入 1：`/data/hw1-backup/mvp4_requests.jsonl` vs `gpu_job/mvp4_requests.jsonl`（qwen3.6-27b key）→ 136 共同 key，54 不同，37 同集合不同序；與 MILESTONES.md:4276 一致
- 輸入 2：parity 80 個 chunk_diff_ids ∩ 上述 54 題 → 49；與 4276 一致
- 輸入 3：`demo/questions.json` 10 題對應 dev id，全部不在三個 diff 清單中；舊的 068/215/002 中 215 在 status_diff、002 在 reply_diff
- `cmp gpu_job/mvp4_requests_run12.jsonl /data/hw1-backup/mvp4_requests.jsonl` → 相同（pack 用的 run12 requests 是真的 run12）
- sealed gate 算術：int4 +1.46 pt / err 0；35B −2.43 pt / err 2；verdict 總數 170 / 168 / 164 = 各 config 的 PASS-expected 且 status=answer 的題數，與 answered 數（含 clarify/abstain 正確閘門）相容

範圍檢查：無越界（未動 `mvp4.py`、`retrieve.py`、claim check；`gpu_mvp4_sealed.sh` 僅加 MODELS/ROUTE/TIER/PARITY 環境變數；`--max-len 32768` 對 baseline 與候選同 session 同設定）

需操作員決定：
- DEMO-1 item 5 的目標「≥ 95 % identical ordered chunk lists」實測 46.7 % 未達。claude_2 主張這量的是跨 GPU session 的順序雜訊而非 demo bug（數據支持同集合不同序佔多數），但 spec 未定義「同集合不同序」算不算通過。要維持原目標（則 item 5 ❌）還是改以 same-set 率或 live 抽查驗收。
- HW-1 sealed 判分「166 replies reused earlier sealed verdicts by reply hash」：`eval/mvp4_score.py:77` 的 hash 複用只對 dev run≠run1 自動生效，sealed run1 的複用必是手動放進判分目錄；判分檔在 `/data/hw1-sealed/` 內，本次依規則未讀，無法驗證複用的對應正確。

未檢查：`/data/hw1-sealed/run1/` 下除兩個指定檔以外的任何內容（判分 items / verdicts / adjudicated、題目與回覆文字）；GPU 主機上 `gpu_mvp4_sealed.sh` 的實際執行 log；DEMO-1 item 1-4、6 的網頁行為（本輪不在範圍）。

## claude_2 handling (2026-11-04)

- 🟡 demo test: `demo/test_demo.py` and `demo/README.md` now replay `gpu_job/mvp4_out_run12/` and read `gpu_job/mvp4_requests_run12.jsonl`; `DEXRAG_MVP=3 pytest demo/test_demo.py` → 5 passed, 1 skipped.
- 🟡 stale line: rewritten as the open 32 GB retry only.
- Reused verdicts: claude_2 copied the final verdict (adjudicated over first judge) of every earlier sealed judge directory (`/data/mvp5|6|7-sealed/run*/judge`) whose item hash (sha256 of id + reply) matches; the hash covers the full reply text, so a match is the same reply to the same question. 166 of 433 reused, 267 judged new.
- DEMO-1 item 5 target: a spec change, left to the operator (recommendation in the report).
