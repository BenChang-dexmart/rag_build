# rag-reviewer — Benchmark-10 run 6 neardup canary fix (2026-10-30)

Verdict: 有條件通過 (🔴 0, 🟡 2). Both 🟡 fixed by claude_2 the same day (gen10 c83b8f5c…b0c2): the comparison canary writer reads refs/reserved.jsonl and every draft in draft/; a negative must avoid every reference and every draft; the voided audit reads every draft for a neardup canary. Pilot not rerun (claude_2: the change only widens what a negative must avoid; canary stop rules still apply in the full run).

---

結論：有條件通過
審核範圍：Benchmark-10（run 6 neardup canary fix）；commits 8d1b008..61d49db（docs/MILESTONES.md、gen1_sets.py、test_bv10.py、reviews/2026-10-29-Benchmark10-agent-log.md、reviews/drafts/2026-10-30-Benchmark10-pilot-orchestrator.md）；/home/ben/dexmart-rag-sealed/bv10/gen10.py vs scratchpad/gen10.before_neardup.py；eval/bv10.py 的 canary_judge / canary_void / _canary_id / _within_ids / cmd_compare_input / cmd_audit_sample（直接消費者，唯讀）

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 ✅/⚠️/❌ | 證據（file:line 或命令結果） |
|---|---|---|---|
| 1 | 6(c)「Negative near-miss: the same item with a different attribute or condition; it must be marked UNUSED / different」 | ⚠️ | gen10.py:363 neg 條件改為「not asked by that reference, by any other reference, or by any draft row of the batch」；但 canary writer 只讀 bundle + draft/（gen10.py:355），讀不到 reserved.jsonl，且條件只限「of the batch」；neardup agent 比對範圍是 bundle + reserved + 「every other draft in draft/」（gen10.py:422）。見發現 1、2 |
| 2 | 6(c)「A batch that misjudges a canary is voided … A second failure stops that batch」 | ✅ | bv10.py:1376-1391 canary_void（voids ≥ 2 → stopped）；agent log run 6：void1 → void2 → `stopped: 1` |
| 3 | 2513-2514 ruling：voided canary 由 item 5d spot-check 歸責 writer 或 marker | ⚠️ | gen10.py:254/258 voided audit 對 neardup key 讀該 batch draft 並以之判 negative；但判定範圍（本 batch draft、bundle）仍窄於 neardup agent 被要求比對的範圍（reserved、他 batch draft），同類誤歸責仍會發生 |
| 4 | Timeline 1「H1: gen10 sha256 committed」 | ✅ | `sha256sum gen10.py` = 8b0c33e2…e1e7 = gen1_sets.py:72 GEN10_SHA256；pre-edit copy = dc4d2337…adcb = 8d1b008 的值 |
| 5 | 2151「Every command refuses on a mismatch until a dated unlock is recorded」 | ✅ | agent log run 7：commit 92e5d3d 後未記 unlock，`sections` 被拒 `lock_mismatch, n: 2`；之後「dated unlock and re-lock recorded（locked: 1, files: 17）」才重跑。工具擋住了，無資料影響 |
| 6 | 2060「every Benchmark-10 sub-agent … is Sonnet on high effort」 | ✅ | orchestrator draft（未提交版）「effort "high" on every Agent call」；agent log run 7「Every sub-agent call: model sonnet, effort high」 |
| 7 | 6(d) pilot「reconciles under item 6e, and the light recheck drops at most 2 of 10」 | ✅（僅依 log） | agent log run 7：`reconcile: ok, problems: 0` / `pilot: pass, recheck_dropped: 0` / `dry: 1, rows: 10`；pilot dir 在 sealed 目錄，未開啟 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🟡 | gen10.py:355（comparison canary 讀取清單）vs gen10.py:363、:422、:402 | 修正把 negative 條件擴成「any other reference」，但 comparison canary writer 的讀取清單仍只有 bundle.jsonl + draft/，沒有 refs/reserved.jsonl（hf8 12 + held 19 = 31 列）；recheck / neardup agent 與 voided audit 都讀 reserved。writer 無法對它看不到的 reference 守規 | 全量 run 某 neardup（或 recheck）batch 的 negative 恰與 reserved 列同問 → agent 正確 drop（matched_ref 為 reserved id，apply 接受：bv10.py:2699 valid 含 reserved）→ `canary_judge` 判 neg hit → void；voided audit 讀 bundle 判 CORRECT → 歸責 agent；第二次同樣 → batch stopped、run 停。與 run 6 同一類「正確 agent 被 void」 | 讓 comparison canary writer 與 mark canary writer 一樣讀 bundle + reserved（MILESTONES 2517 已對 mark canary 這樣做）；voided audit 的 negative 規則明寫含 reserved |
| 🟡 | gen10.py:363「by any draft row of the batch」、gen10.py:258「no draft row of that batch」 | neardup agent 的規則是對「another new row」含「every other draft in draft/」（跨 batch 的 within-set），但 negative 條件與 voided audit 只限本 batch 的 draft。同一 section 的 sibling draft 常落在不同 writer batch | 全量 run：W001 的 negative 與 W002 某 draft 同問 → neardup agent 正確 drop（matched_ref=W002 row id，`_within_ids()` 含所有 batch draft，apply 接受）→ void；audit 只讀 W001 draft 判 CORRECT → 歸責 agent → 第二次 stopped。pilot 只有 1 個 batch 所以 run 7 不會觸發 | negative 條件與 voided audit 的 draft 範圍改成與 neardup agent 相同（所有 live draft），或在 brief 明訂 neardup 只對本 batch 內 new rows 比對 |

獨立驗證
- `python3 -m py_compile gen1_sets.py test_bv10.py` + `compile()` gen10.py → OK
- `python3 -m pytest -q test_bv10.py test_sealed_guards.py` → 127 passed, 93 subtests passed
- `sha256sum gen10.py` → 8b0c33e2…e1e7 = GEN10_SHA256；pre-edit copy dc4d2337…adcb = 8d1b008 值；`diff -u` 只有 2 個 brief 字串差異（voided audit 讀取/規則、canary neg 條件）
- 確定性：`g.build("markaudit",["voided"])` 連續兩次 byte-equal → True；`selfcheck("canary", …)` 通過
- 測試未涵蓋輸入 1：`g.build("canary", ["recheck:W001"|"neardup:W001"|"topic:W001"])` → 三者都含 draft 條款、都不含 reserved.jsonl；`g.build("recheck"|"neardup"|"topic", ["W001"])` → 三者都讀 reserved.jsonl（發現 1）
- 測試未涵蓋輸入 2：`canary_judge({"P011": neg}, {"P011": {"action":"drop","matched_ref":"hf8-003"}}, listed_only=True)` → P011 misjudged（negative 對 reserved 列的正確 drop 會 void）
- 測試未涵蓋輸入 3：`_canary_id(Random(s), ["P001".."P010"], set())` 200 個 seed → 全部 > P010（P011–P049），canary id 永遠排在 batch id 之後，neardup「drop the id that sorts later」不會讓 canary 拖掉真 draft
- `git diff 30ad1a3..61d49db -- agent-log` → run 6/7 段只有 id、count、sha、reason code，無題目文字

範圍檢查：無越界（變更限 2 個 brief 字串、H1 hash、1 個測試、文件）

需操作員決定：
- 無

未檢查：bv10/lock.json 與 pilot dir 內容（sealed 目錄，不得開啟；run 7 的 6(d) 通過只依 agent log）；run 6 void2 的實際 canary 文字（claude_2 亦未讀，僅 id 推論）
