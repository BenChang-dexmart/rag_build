# rag-reviewer — Flow-1 sealed set (2026-11-23 Result entry)

審核原文（rag-reviewer，2026-11-23）：

結論：有條件通過（審的是封存量測紀錄本身：數字可重現、無捏造；但 Flow-1 階段過關條件未達成，不能標 PASSED）
審核範圍：Flow-1 sealed set（2026-11-23 Result 條目）；`/data/Dexmart/rag-flow1/docs/MILESTONES.md`（uncommitted diff）、`/data/Dexmart/rag-flow1/eval/flow1/step2_report.py`、`/data/Dexmart/rag/gpu_job/flow1s3/report/report.{md,json}`、`/data/flow1-sealed/run/judge/{A,B}_all.jsonl`（只比對位元組與行數）、`/data/flow1-sealed/run/out/{summary,provenance}.json`（只讀計數與 hash）、`docs/briefs/2026-11-11/flow1_sealed_judge.md`

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| 1 | fresh sealed set, independent agent, fact + scenario, n ≥ 200, two `sealed-judge` instances | ✅ | 題檔 250 + 115，mtime 11-11 06:47/06:51，早於 run 08:03；judge 檔 A/B 各 250+115+9 行；brief 存在 |
| 2 | fact: answered ≥ 95 % | ❌（未達，Result 如實記錄） | 重跑 script：answered 235/250 = 94.0 %；236 含 ABSTAIN-gold 反問也只有 94.4 % |
| 3 | fact: factual errors ≤ 0.5 %（兩評審一致）、high-risk 0 | ✅ | script：confirmed []、pending []、high-risk []；題檔有 70 題帶 `risk:`，非空集合 |
| 4 | regression: dev150 與 the 206 under Fact-2 | ❌（本次未跑，Result 自述） | MILESTONES.md:4833「Regression line … not part of this session」 |
| 5 | scenario threshold（operator item） | ⚠️ 待操作員 | 提案 ≥ 85 % / 錯誤 0；量到 A 97/115 84.3 %、B 98/115 85.2 %、確認錯誤 3 |
| 6 | Result 數字與 report 一致、report 只含計數與 id | ✅ | 重跑 report 與 committed `report.md`/`report.json` cmp 相同；report.json 無 >20 字元字串（除 commit）|
| 7 | 量測在舊 corpus（11-22 更新前）、commit 2527c31、730 列、nothing cut、0 LLM failures | ✅ | provenance `corpus_v3/corpus.json` sha `dea2d6ef…` = 2527c31 = master HEAD（master 工作樹已改為 `48596979…`）；summary.json rows 730、cut null、llm_failed [] |
| 8 | 合併規則：A 的 verdict，錯誤兩方同標才確認 | ✅ | step2_report.py:233-236；B 先跑事實題結果相同、情境 36/15/9/48/7 與 Result 一致 |

發現
沒發現問題（🔴/🟡 層級）。

獨立驗證
- `python3 -m py_compile eval/flow1/step2_report.py` → OK（`.venv` 無 pytest；用系統 pytest 9.0.2）
- `python3 -m pytest -q eval/flow1/test_flow1.py eval/flow1/test_job.py` → 76 passed, 44 subtests
- `step2_report.py --sealed` A 先 ×2、B 先 ×1 → 三次 730 rows；A 兩次 report.md 相同（確定性）；與 `gpu_job/flow1s3/report/` 位元組相同
- script 每次重寫 `judge/run_chosen.jsonl`、`run_reference_diff.jsonl`（step2_report.py:363-368）→ 重跑前後 sha256 不變
- `cat A_fact A_scenario | cmp - A_all`、B 同 → 相同；行數 250+115 = 365
- 未被測試涵蓋的三項：(1) B 先跑的情境分型（alarm 16+4、reasoning 12+5、selection 4+2、sizing 3）與 Result 的 20/17/6/3 一致；(2) 題檔 `risk:` 計數 70（high-risk 0 非空洞）；(3) provenance corpus hash 對比三棵樹，確認「舊 corpus」

範圍檢查：無越界（只改 MILESTONES Result、重生 report、兩個串接檔）

需操作員決定：
- 情境題門檻（MILESTONES.md:4770）：提案文字「correct or partly correct with no factual error ≥ 85 %」，Result 用的是 step 1 的「ok」定義（含 right non-answer）。兩種讀法下本次都未達（確認錯誤 3），但分母／分子要定案。
- 事實題 94.0 % < 95 %、回歸線未跑：Flow-1 依目前數字不能 PASSED；是否接受「舊 corpus 基線」後在新 corpus 重量測（TASKS 第 4 點），由操作員決定。

未檢查：Reference 9 題「兩評審相同 correct 2 / ok 1 / wrong 2 / bad 4」只由 A/B 先後兩份 reference 表的差值確認一致，未直接計數；評審彼此 blind 與主對話未讀題無法從檔案證明；`run_chosen.jsonl` 於 11-23 被 script 重寫（內容確定性已驗證，但無法證明與 11-11 評審當時的檔案相同）。
