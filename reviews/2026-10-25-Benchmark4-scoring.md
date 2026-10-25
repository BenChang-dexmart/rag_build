# Benchmark-4 scoring — rag-reviewer, round 1, 2026-10-25 (verbatim)

結論：有條件通過
審核範圍：Benchmark-4 item 5（holdout_v3 單次計分）；/data/Dexmart/rag/eval/results/Bench4.json（commit 7c5c7a3）、/data/Dexmart/rag/retrieve.py:2273-2422（bench4_lane / bench4_specs / bench4_summary / bench4_vs_base / gate_fit_commit / run_bench4）、/data/Dexmart/rag/test_rag.py:3040-3160、docs/MILESTONES.md:646-659 Result 段（commit 175dc98）

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| 1 | 「scored once, after Dense-2 and Rerank have chosen the path and after the Gate thresholds are committed (commit hash quoted in the Result)」 | ✅ | `git log -- eval/results/Bench4.json` 只有 7c5c7a3（21:52:25）；Gate_fit.json 最後 commit 1c25f5f（21:40:49），`git diff --stat 1c25f5f HEAD -- eval/results/Gate_fit.json` 空；`index/rerank/gte-rr/scores.jsonl` mtime 21:50:51（在 1c25f5f 之後）；Bench4.json:14 `gate_fit_commit` = 1c25f5f…；MILESTONES.md:659 Result 引 `1c25f5f` |
| 2 | 「on `bm25+granite` (base), the Dense-2 selection, the Rerank selection, and `bm25+bge-m3` (record only); if Dense-2 switched the path, also base + the Rerank selection」 | ✅ | Bench4.json `paths` 四條：base、`dense2:bm25(B2-adopted)+emb-gemma`（Dense2.json `selection.selected` 一致）、`bm25+granite+gte-rr:rr-10`（Rerank.json `verdict.config` 一致）、`bm25+bge-m3` role record_only；Dense-2 `switched: false`，故無第五條（retrieve.py:2309, 2327-2329） |
| 3 | 「aggregates only (no rows, no per-question decisions, no failing-id lists, `retrieve.seal`)」 | ✅ | retrieve.py:2338 經 `seal`；in-process 重跑輸出不含 `rows`/`top`/`non_answerable`，不含字串 `ho4-` |
| 4 | 「categories with fewer than 8 questions listed as "n < 8, not reported"」 | ✅ | retrieve.py:2276-2277, 2341（`>= 8` 才報）；實際 alias n=8 有報，符合「fewer than 8」；test_rag.py:3075 覆蓋 n=3 |
| 5 | 「`n_answerable_scored` as scored」 | ✅ | 每條 overall 與各類別皆有 `n_answerable_scored`（111） |
| 6 | 「A finding … EvidenceHit@6 of the chosen path below the base by more than one question's share, or the paired bootstrap 95 % interval of the EvidenceMRR difference (chosen − base) wholly below 0」 | ✅ | retrieve.py:2344-2352；chosen EvidenceHit@6 102/111 vs base 100/111（+2）、interval [-0.0116, 0.1138]，`findings: []`；`paired_interval` 為 S9 同一函式，10000 次、seed 0（retrieve.py:1276） |
| 7 | 「no retrieval choice is changed from these numbers」 | ✅ | `git status` 乾淨（除未追蹤 docs/ACCEPTANCE-2026-10-26.md）；retrieve.py:58-59 `DEFAULT_RERANK`/`DEFAULT_DENSE` 未變 |
| 8 | item 1：「Bench4 reports CANopen separately」 | ❌ | retrieve.py:2273-2400 無 CANopen 分組（grep 0 筆）；Bench4.json 只有 by_category，無 CANopen 與其他文件分開的數字 |
| 9 | item 6 測試：「Bench4.json sealing with the n < 8 rule」 | ✅ | test_rag.py:3062-3082；pytest 198 passed |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🟡 | retrieve.py:2336-2341、eval/results/Bench4.json | 規格 item 1 明言 CANopen 題（取自 dev 未用的章節，表格片段可能偏多）要在 Bench4 分開報告；輸出只有 category 分組，CANopen 約 50 題混在 technical_identifier / protocol_howto 等類別中 | 操作員想判斷「v3 上的 +0.051 是否來自 CANopen 表格片段過度代表」時，Bench4.json 無法回答；Result 段也未給 CANopen 子集數字 | 以 `relevant[].doc_id` 是否為 canopen 文件把 answerable 題分成 CANopen / 其他兩組，在每條 path 加一個 aggregates-only 的子表（n、EvidenceMRR、EvidenceHit@1/6）；這是在已看過結果後補報表欄位，不改任何檢索選擇，但要在 Result 註明是事後補的 |
| 🟢 | retrieve.py:2355-2361 | `gate_fit_commit()` 只回傳「最後一次 touch Gate_fit.json 的 commit」，不檢查工作樹檔案是否與該 commit 一致 | 若 Gate_fit.json 在本機被改過但未 commit，再跑 `--bench4`，JSON 仍會引用 1c25f5f，門檻「已 commit 在前」的證明失真。本次無此情況（diff 為空） | 同時記錄 Gate_fit.json 的 sha256，或在 dirty 時寫 `None` / 標註 |

獨立驗證
- `python3 -m py_compile retrieve.py eval/benchmark.py embed.py pipeline.py` → COMPILE_OK
- `PYTHONPATH=$PWD/.venv/lib/python3.14/site-packages python3 -m pytest -q test_rag.py` → 198 passed, 2 skipped in 156.57s
- 確定性：in-process `retrieve.run_bench4()`（僅讀 stored vectors / stored rerank scores，未寫檔、未印題目）與已 commit 的 Bench4.json 做 dict 比較 → `True`（完全相同）；輸出不含 `rows`/`top`/`ho4-`
- 路徑一致性（測試未涵蓋，真實語料 + dev 300 題）：`bench4_lane` base spec 在 dev 上 EvidenceMRR 0.7433（= Dense2/B2 base）；`bench4_lane` 加 `["gte-rr","rr",10]` 在 dev 上 0.8022（= Rerank.json 的 dev 數字），證明 Bench4 計分的路徑與前兩階段相同
- `bench4_specs(Dense2.json 實檔, Rerank.json 改成 adopt=False)` → specs = {bm25+bge-m3, bm25+granite, dense2:…emb-gemma}，chosen = bm25+granite（未採用時正確退回 base）
- 真實 dev 題 `dev[0]` 上 reranked lane 與 base lane 比較 → top-10 集合相同、第 11–20 名順序不變（rr-N 只重排前 N 的不變量成立）
- `retrieve.gate_fit_commit()` → 1c25f5f9bdc84f1c5dac5e34fedfda6b3b719f03
- Result 段（MILESTONES.md:659）四組數字與 Bench4.json 逐一相符（0.7533/0.6486/0.9009、0.8044/0.7207/0.9189、0.8051/0.7297/0.9099、0.8002/0.7117/0.9369；+0.0511）

範圍檢查：無越界（HEAD 只新增 Bench4.json 與 Gate.json；未改 retrieve 預設、未改 holdout 檔、無外部 API）

需操作員決定：
- Dense-2 selection `bm25+emb-gemma`（規則因 dev S6 check (b) 未採用）在 v3 上 EvidenceMRR 0.8051，paired interval vs base [0.015, 0.0916] 整段大於 0，與已採用的 reranked 路徑 0.8044 相當且省掉每題約 2.5 s 的 iGPU 重排；規格說這些數字不改任何檢索選擇，是否重新考慮屬操作員決定（Dense-2 Result 已列為操作員項目）。
- holdout_v3 實際 ambiguous 19 / unsupported 55（Bench4.json、Gate Result），規格 item 1 計畫 30 / 45，Gate item 5 也寫「30 ambiguous, 45 unsupported」；ambiguous 低於計畫 37 %（>10 % 門檻應觸發 H12 補批）。此屬 items 1–4（已另審），本次未查 agent log 是否跑過 H12，請操作員確認。
- Result 段引用 `reviews/2026-10-25-Benchmark4-scoring.md`，該檔目前不存在（應為本次審核存檔後產生）。

未檢查：eval/holdout_v3.jsonl 內容與 /home/ben/dexmart-rag-sealed/（依指示未開啟）；GPU rerank 計分本身（`embed.py --rerank-score`）未重跑，只確認其 stored scores 的 mtime 與用途；Gate.json 的 v3 數字（屬 Gate 階段）；Benchmark-4 items 1–4。

## Round 2, 2026-10-25 (verbatim)

結論：通過
審核範圍：Benchmark-4 item 5，round 2（只複查 round 1 發現與 commit 4bead93 的 Bench4 部分）；/data/Dexmart/rag/retrieve.py:2345-2356（`bench4_by_document`）、:2402、/data/Dexmart/rag/eval/results/Bench4.json、/data/Dexmart/rag/test_rag.py:3162-3175、docs/MILESTONES.md:659 Result 段、docs/PENDING-DECISIONS.md

需求核對（round 1 發現的狀態）
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| 1 | 🟡 item 1「Bench4 reports CANopen separately」 | ✅ 已修 | retrieve.py:2345-2356 依「任一 relevant section 在 doc `canopen`」分 canopen / other，經 `benchmark.aggregate`，n < 8 只列不報；Bench4.json 每條 path 新增 `by_document`（canopen n=51、other n=60，合計 111）；`git diff 7c5c7a3 4bead93 -- eval/results/Bench4.json` 僅 80 行新增、0 刪除；Result 段（MILESTONES.md:659）數字與 JSON 相符（CANopen base 0.7507→reranked 0.8529、emb-gemma 0.7948；other 0.7556→0.7631、0.8139），並註明事後補、未改任何選擇 |
| 2 | 🟢 `gate_fit_commit()` 不檢查 dirty tree | 未改（已列操作員） | PENDING-DECISIONS.md:47；本次計分時 tree 乾淨、Gate.json 另記 fit_sha256；非阻擋 |
| 3 | 操作員項目（emb-gemma on v3、ambiguous 19 vs 30 / H12、review 檔路徑） | ✅ 已登錄 | PENDING-DECISIONS.md:3, 11, 43, 46；`reviews/2026-10-25-Benchmark4-scoring.md` 已存在 |

發現
沒發現問題（修正未引入新 🔴）

獨立驗證
- `python3 -m py_compile retrieve.py` → COMPILE_OK
- `PYTHONPATH=… python3 -m pytest -q test_rag.py -k bench4` → 5 passed（含新 test_bench4_by_document_splits_canopen_and_lists_small_groups）；round 1 全套 198 passed, 2 skipped（本 commit 只改 bench4 區塊與 Gate stale 檢查一行）
- 確定性：in-process `retrieve.run_bench4()`（只讀 stored vectors / scores，未寫檔）與 commit 4bead93 的 Bench4.json dict 相等 → True；輸出不含 `ho4-`
- 不變量：去掉 `by_document` 後，每條 path 的 aggregates 與 7c5c7a3 版本完全相同；頂層欄位（chosen、findings、gate_fit_commit…）相同 → True
- 測試未涵蓋輸入（真實語料、dev 300 題，base lane）：`bench4_by_document` 分組 canopen 120 + other 137 = 257 = answerable 總數（無漏題、無重複計）；dev 中 relevant 同時含 canopen 與產品文件的題 1 題（歸 canopen 組，與 docstring 定義一致）
- `bench4_by_document([], dev)` → 兩組皆 "n < 8, not reported"（空組不會 crash）
- `git status --short` → 乾淨

範圍檢查：無越界（4bead93 的 Bench4 部分只加報表欄位與測試；路徑、預設、holdout 檔未動）

需操作員決定：
- 無新增；round 1 三項已在 docs/PENDING-DECISIONS.md。附帶一提：by_document 顯示 Rerank 在 v3 的增益幾乎全來自 CANopen 題（+0.102），非 CANopen 題僅 +0.008，而 emb-gemma 在非 CANopen 題較強（0.814 vs 0.763）；這是 PENDING-DECISIONS.md:46 該項的佐證，供合併驗收時參考。

未檢查：Gate 部分的修正（fit hash、holdout_v2 stale 檢查）屬 Gate 審核；eval/holdout_v3.jsonl 內容與 sealed 目錄未開啟；GPU 計分未重跑。
