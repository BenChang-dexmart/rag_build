# rag-reviewer: LLM-1 item 7, Benchmark-7 (holdout_v6)

2026-10-28. Delegated by claude_2. The review text follows verbatim.

結論：有條件通過
審核範圍：LLM-1 item 7（Benchmark-7 / holdout_v6）；/data/Dexmart/rag/eval/holdout_v6.jsonl（只讀 metadata）、/data/Dexmart/rag/llm1.py（V6_EXPECT、_v6_guard、run_v6）、/data/Dexmart/rag/eval/bv2.py（bv7 路徑）、/data/Dexmart/rag/test_bv7.py、/data/Dexmart/rag/test_llm1.py、/data/Dexmart/rag/reviews/2026-10-28-Benchmark7-agent-log.md、/home/ben/dexmart-rag-sealed/bv7/（plan.json、status.json、idmap.json、v6_expect.json、overlap*.json、neardup_done.json、gen7.py 的 sha256 與 brief 句子）；commits 066a4ef、4b8254c、b271c3f、8a352bc、68ec884、60fa877。

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| 1 | item 7「Process as Benchmark-6 … main thread sees ids and counts only」 | ✅ | agent log 全文只有 id／計數；log 自述主線讀過的 sealed 欄位（ids、notes tokens、expected_gate、category、relevant doc/section ids）；H07 寫手回報曾說出被丟棄候選題的 topic（未進 holdout），log 已記錄 |
| 2 | item 7「cap 4 per section counting the written-from section, within v6 only」 | ✅ | `bv2.cap_problems(holdout_v6)` → 0 problems，max 4，19 個 PJI section 中 3 個達上限；cap 只計 short/none/compare（alias 免計，Result 段已記為 claude_2 決定，見「需操作員決定」） |
| 3 | item 7「`V6_EXPECT`」、Benchmark-6「the scorer stops when the file's counts differ」 | ✅ | llm1.py:62 V6_EXPECT；llm1.py:893-894 `got != V6_EXPECT → SystemExit`；`retrieve.v5_counts(holdout_v6) == V6_EXPECT` → True；bv7/v6_expect.json 依 doc 加總 == V6_EXPECT → True；test_llm1.py:208 |
| 4 | item 7「same-fact checks run against v2 dev, en dev and dev_v5 for every question including PJI ones」 | ✅ | bv2.py:870-876 `_ref` 在 bv7 回傳 v1+en dev+dev_v5（reference 547 題，含 168 個 ho6-）；bv2.py:912 bv7 不走 PJI 豁免分支；test_bv7_pji_questions_are_not_exempt |
| 5 | item 7「unsupported questions also get a near-duplicate check against the unsupported questions of v2 dev and dev_v5」 | ✅ | bv2.py:787-788、1079-1085 merge 無 neardup marker 即拒絕；neardup_done.json = {H27,H28,H29}（plan 中 nonanswerable 批次正好 3 個）；test_bv7_merge_refuses_unsupported_batch_without_neardup |
| 6 | item 7「Writer brief: the Benchmark-6 brief text plus one sentence … Its sha256 is recorded in this spec's Result before dev_v5 is read」 | ✅ | `sha256sum gen7.py` = 18241e85…67d 與 MILESTONES.md:851 一致；記錄 commit 066a4ef 11:33:22 早於 dev_v5 commit 4b8254c 11:51:29；gen7.py:14 COMPARE_SENTENCE 恰出現 1 次；test_gen7_writer_brief_is_gen6_plus_one_compare_sentence |
| 7 | item 7「Composition asked of the writers: about 200; ref:short about 60, compare about 20, none about 20, probe about 15, alias about 15, unsupported about 40 (at least 8 en)」 | ⚠️ | 實得 113／plan 190：short 21（zh 13, en 8）、compare 1、none 5、probe 15、alias 15、unsupported 38（en 13）、ordinary 18。short 21 < 30、compare 1 < 10 低於 item 7 floors → holdout 上 LLM-ID recall 只能報不能判（run_v6 `llm_id_recall.judged` 依 short≥30 且 compare≥10）。log 稱操作員「照規格接受」，此為 log 自述，我無法獨立驗證 |
| 8 | item 7「Floors: (d) judged only with at least 30 ABSTAIN」 | ✅ | ABSTAIN 38（en 13, zh 25）≥ 30；run_v6 `abstain_recall(..., floor=30)` |
| 9 | item 7「Ids `ho7-`. File `eval/holdout_v6.jsonl` … holdout_v6 is read only after both freeze parts are committed; scored once」 | ✅ | 113 題、id 唯一、ho7-001..ho7-113；`benchmark.sealed()` True；llm1.py:817-828 `_v6_guard` 要求 part1+part2 committed 且 pick 非空；run_v6 遇既有 LLM1_v6.json 即拒絕；embed.py:124-130、llm1_host.py:515 同守衛；test_v6_guards、test_v6_embed_refuses_before_freeze_then_only_t48_lanes 通過；`eval/results/LLM1_freeze.json` 尚不存在 |
| 10 | item 6「`eval/dev_v5.jsonl` … copied unchanged」；Result「plan and merge also refuse without a dev_v5 identical to the committed holdout_v5」 | ✅ | `cmp eval/dev_v5.jsonl eval/holdout_v5.jsonl` 相同；bv2.py:871-875 blob 比對；test_bv7_dev_v5_must_be_the_committed_holdout_v5 |
| 11 | Result「overlap.json is advisory … dropped only when judged the same fact」 | ✅ | bv2.py:960-966、1086-1089；merged 檔上 `_overlap_pairs` = 11 對、10 個 v6 id，經 idmap 回查 overlap_verdicts.json 全為 `different`；test_bv7_flagged_same_fact_is_dropped / _flagged_but_different_fact_is_kept |
| 12 | 標籤與欄位（12 個 `benchmark.FIELDS`、lang note、ref note） | ✅ | 全部 113 題 keys == FIELDS；`benchmark.validate(full_set=False)+bv2_problems` 0 錯；`bv2.bv6_problems`（STAGE=bv7，含 compare「number only」規則）0 錯；answerable 題 relevant / relevant_chunk_ids 皆非空；unsupported 題 relevant 皆空；每個 relevant section 都在 index/chunks.jsonl |

發現
沒發現問題

獨立驗證
- `python3 -m py_compile llm1.py eval/bv2.py llm1_host.py embed.py` → OK
- `python3 -m pytest -q test_bv7.py test_llm1.py test_llm1_host.py` → 84 passed, 1 skipped（0.71 s）
- `git status --short` → 空（holdout_v6.jsonl 與 commit 60fa877 一致）
- `cmp eval/dev_v5.jsonl eval/holdout_v5.jsonl` → 相同
- `sha256sum /home/ben/dexmart-rag-sealed/bv7/gen7.py` → 18241e85…67d，與 MILESTONES.md:851 相同；`git log -S18241e85` → 066a4ef 11:33，早於 dev_v5 commit 4b8254c 11:51
- 測試未涵蓋的真實輸入 1：`retrieve.v5_counts(load(holdout_v6))` → == llm1.V6_EXPECT；v6_expect.json 依 doc 加總 → == V6_EXPECT
- 測試未涵蓋的真實輸入 2：`bv2.cap_problems(holdout_v6)` → 0 problems，max 4，3/19 達上限（自算含 alias 的 pji57 s1 = 7 題：2 short + 2 none + 3 alias，見下）
- 測試未涵蓋的真實輸入 3：`bv2.bv6_problems(holdout_v6)`（STAGE=bv7）+ `benchmark.validate`+`bv2_problems` → 0 錯
- 測試未涵蓋的真實輸入 4：`bv2._overlap_pairs(holdout_v6,"holdout")` → 11 對／10 id，全部對手為 dev 題，idmap→overlap_verdicts 全 `different`
- 不變量：113 id 唯一、連號 001–113、全 ho7-；idmap.json 113 筆、目標唯一；status.json adjudicated 85 + agreed 28 = 113，dropped 62；plan.json 29 批、quotas 合計 190
- 類別／gate 計數：unsupported 38（en 13）、ambiguous 5、PASS 70 / CLARIFY 5 / ABSTAIN 38；expected_gate 無 ESCALATE

範圍檢查：無越界（變動僅 bv7 工具路徑、V6_EXPECT、v6 session 守衛與測試；未改 `retrieve.DEFAULT`，未加 LLM／外部 API 呼叫）

需操作員決定：
- Composition 嚴重短缺：short 21/約 60、compare 1/約 20、none 5/約 20、總數 113/約 200。依 item 7 floors，holdout_v6 無法「判定」LLM-ID recall（LLM-1 主要目標），只能報數字。log 記載操作員已「照規格接受」且不補題；若操作員要的是能判定的 holdout，需另決定是否補一輪寫題（spec 無 top-up 條文）。
- Cap 的計算範圍：LLM-1 item 7 寫「cap 4 per section」，程式沿 Benchmark-6 只計 short/none/compare，alias 免計（Result 段記為 claude_2 決定）。實例：pji57 section 1 共 7 題引用（2 short + 2 none + 3 alias）。是否接受此解讀。
- H28 的 neardup marker 由 claude_2 以空決定檔手動刷新（理由：唯一變動是刪除 ho7-H28-11，刪除不會產生新近似重複），未再跑 neardup agent。邏輯成立，但屬流程偏離，請確認。
- MILESTONES.md LLM-1 Result 段尚未記錄 Benchmark-7 結果（113 題、各 cell 短缺、floors 狀態）；目前只有 tooling 一行與 commit 訊息。是否要求補記（CLAUDE.md 允許 claude_2 直接更新 Result）。

未檢查：holdout_v6 題目文字、answer、evidence 內容（封存）；寫手／驗證者／裁決者實際對話（只看 log）；操作員「照規格接受」的原始回答；gen7.py 的 brief 全文與 gen6 逐字比對（僅靠 test_gen7_writer_brief_is_gen6_plus_one_compare_sentence 與 grep）；RAG_SLOW 慢速測試；commit 68ec884 的 v6 session 工具（embed --v6、llm1_host v6 phases、gpu_pack.sh）之行為正確性，只確認其守衛與測試通過；index/gpu-sealed-v6/ 尚不存在。
