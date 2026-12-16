# W1 CPU 複驗 · 2026-12-16

**未達 GPU 前門檻。** 725e56d 工作樹，保留嚴格對列。420/471（89.17%），至少需 448，差 28。即使 24 個替代讀法重複案例全部可回收，444/471（94.27%）仍不足。未改 prompt、模型、檢索、語料、索引或加答案過濾。

## Review 回歸

以 725e56d 模組重現 Review 七測，含子測試共 8 failures、1 error（舊版無 rebuild_final）。另重現舊測試封鎖 torch 即匯入失敗。修後封鎖 torch 的 test_rowprint 23/23。

|項目|先失敗的測試|修正與複驗|
|---|---|---|
|B1|test_passage_occurrence|check 用同一 has 在引文段內定位唯一行，再按完整各格找唯一來源。afs-ss-en:SS-01-S0340-rev2.1:s010:c000 的 protect 不再跳到第 87 行，重複行也回原數字檢查。|
|B2|test_narrow_quote_preserves_range_warning、test_displayed_annotation_without_shared_digits|逐行讀列的所有註記，含跨頁兩段。dev-com-zh:466 只引 4603h 仍帶 -32767 ~ +32768 警告。續作另先重現註記數字與格值無交集時遺失，再移除整列路徑的數字相關性限制，兩測過。|
|B3|test_note_marker、test_numbered_and_general_notes、test_numbered_markers_are_exact|afs-ss-en:65 無 MOQ，66 有。星號、※ 與編號精確配對，無標記表註保留原文另行一次。|
|B4|test_consumers、伺服器 trace 測試|check 綁列時直接改 text，原句只留模型 trace，移除 rows 覆寫及 reason 二次替換。dev-ss 第 247 行搭配「ID 為 9」在切回 OFF 的 render、reason、Truth lenient/strict、flow 提示及 finish、伺服器答覆均無 9。S1 保留數字檢查並丟棄該句。|
|S1|test_replay_does_not_copy_final_or_prefix|依存檔決策和保留 claims 重建整段含前綴與固定分流，無法重建標未驗，見第 1 項。|
|S2|封鎖 torch 匯入舊 test_rowprint|伺服器測試移到 test_rowprint_server，延後匯入。純測試與伺服器整合均過。|

## 五、CPU 驗收

1. OFF 共 583，重建 542，逐字相同 542，差異 0。另 41 沿用未驗（後續推理或 S1 分組缺資料，ID 見 summary.json）。未證明 583/583。沿用控制器決策，未重跑模型。
2. ON 排除 4 個 S1 回覆，保留 652 句，表列 471，407 單段、13 多段一致、51 回舊路。302 個 fact 改變，其中 6 個最終答覆未驗。run1 缺 passage 序號，採所有相容段一致。
3. 表身分 1,403（跨頁合併，原報告另計 1,672 表頭區塊，規格 1,644 未對齊）。可印 1,332，排除 71（缺表頭 25、空欄名 45、子表頭 1，見 binding_excluded_tables.json）。12,293 列印 11,874，違反 0，空鍵 380、跨表 1、併印第二段 38。lookup_v3 比 5,072，同 5,040、異 32，另 17 未印。
4. 標記 620/620 逐格相同，另排除 15。種子 20261215。續作前已有 marker_sample40_pdfcheck.md，記錄 PDF 文字比對 40 正確、0 誤標、0 漏、7 處範圍提醒。未獨立確認另一 agent 的 PDF 視覺驗收（需 ≥39、誤標 ≤1）。
5. 相鄰換列 30/30，失敗 0、跳過 0。
6. ds2-001，dev-ss:SS-01-S0571-rev1.7:s015:c000 p4 L247 `|5|6|0|1|`，兩句合印，SW2-1=0、SW2-2=1。ds3-018，ev-ss-zh:SS-01-S0264-rev6.4:s034:c000 p9 L703 `| 07-01 ~ 07-08 | 數位轉矩限制 No.0 ~ 數位轉矩限制 No.7 | 轉矩限制數位設定 | 0 ~ 2000 (1=0.1%) | 2000 |`，範圍與條件保留。僅驗結構。
7. DEXRAG_MVP=3，使用 /data/Dexmart/rag/.venv/bin/python 與 .w1-run/run.py 唯讀映射 index。純測試 23/23，另 test_rowprint_server、test_oneseries、test_answer1、test_flow、test_reason1、test_truth_check、test_s1_gate、test_mvp4 合跑 299/299。demo.test_demo 8 中 1 error，缺 gpu_job/mvp4_requests_run12.jsonl。中斷前兩種 MVP 設定配對紀錄仍有其他套件與 fixture 錯誤，末次修正後未重跑全庫，未證明全綠。未做修後獨立 reviewer、GPU、救回 6/10 與 3/5、S1 ≥487/511、事實錯誤及危害評分。未經人工核對。

## 51 句逐因分類

對每個未綁定 claim 按 replay.bind 的首個失敗原因計一次。分別在原始 passage 及 with_printed 全文逐行用 has 比對。33 次「quote on several lines」都是多行各自命中，真正跨行才湊齊 0。

|原因|句數|依據|
|---|---:|---|
|僅其他位置有完整引文|2|dp-024 引 p94，canopen-zh:CANopen-rev8-20260115:s077:c004 及 s070:c000 在 p96–97、81–82 命中，非所引頁。|
|段落邊界|1|ds2-004，dev-com-en:UM-01-S0605-rev1.0:s040:c000 止於 + 100.，整列 L1102 在段外。若只計從列中間截斷則 0。|
|表頭不足|13|6 無表頭（如 lc1-ss:SS-01-S0699-rev1.4:s002:c000），7 空欄名（如 dev-ss:SS-01-S0571-rev1.7:s011:c000）。|
|其他，替代讀法複製同一行|24|原段 1 行，with_printed 後 2 行逐字相同，如 dev-com-zh:UM-01-S0577-rev1.5:s015:c000 的 460Eh。|
|其他，原段重複|9|8 不同行含相同片段，如 ev-ss-zh:SS-01-S0264-rev6.4:s033:c000 的 04-01 與 04-09 兩列。1 同文重複，omj1e-ss:OMJ1E-rev1.1-20260414:s009:c000。|
|其他，來源列不唯一|2|ev-ss-zh p4 的 Ø 6.00、canopen-zh p54 的 281h (280h+ID)。|

## W2 與交付

eval/w2_noprod/check.py 採現行 fixture，unique 19/19、control 11/11，錯 0。np-020 的 02-27 涵蓋 bvp、dev、lc1，未路由。run1 改路由 0/583。僅驗路由。

變更在 mvp4.py、reason.py、demo/server.py、test_rowprint.py、test_rowprint_server.py、eval/w1_rowprint/ 的 replay.py 與輸出、eval/w2_noprod/decisions.json 及本報告。保留 .w1-run/（misses、detail 為查核紀錄）與既有 PDF 核對稿。未提交。

## Round 2 (acceptance fixes)

**444/471（94.27%），增加 24 句，距 448 尚差 4 句。** 交 PM／fable-planner 決定下一步。保留來源唯一性與既有門檻。上文數字及 eval/w1_rowprint 下的輸出均為第一輪。

### 先重現再修正

- A · `Review.test_labelled_footnotes`：修前 7 個子測失敗。bvp-ss-en L87、166、168、169、170 誤印，bvp-ss-zh L91、92 多出 NOTE。修後全過，英文 L86、165、167 保留完整原註，中文僅 L91 有 *1 註。只在辨識標記時移除標籤，略過空標籤。另測 8 種標籤與 *1、*、※、(1) 的 32 組配對。
- B · `Review.test_with_printed_identical_hits`：修前 dev-com-zh:UM-01-S0577-rev1.5:s015:c000 的 460Eh 經 fact 檢查沒有 row，修後綁到首格 460Eh。只對命中的原始行去重。test_passage_occurrence 的第二行改差一個空格，仍拒絕。前後逐筆比較，8 個不同行多重命中全數仍回退。
- B1–B4 均未再現。protect 仍拒絕 999999 並移除外加 row。4603h 短句及含範圍句均附警告。AFS L65 無 MOQ、L66 有。Truth lenient／strict 及切回 OFF 的 render 無 9，OFF 直接回答該句 abstain，rows=True 已無此參數。開關 ON 時 test_truth_check 原為 13 過 1 敗（Switch.test_on_no_and_partial_reach_the_reply_claims_and_trace），僅把該測試的 lenient 呼叫固定 OFF 後 14/14。

### CPU 重播

同上輪環境與 run1，執行 eval/w1_rowprint/replay.py，攔截 Path.write_text，保留原有輸出檔。OFF 移除環境變數，583 中重建 **542/542 逐字相同**，差異 0，另 41 沿用未驗。ON 排除 S1 4 筆，652 句中表列 471，單段 431、多段一致 13。317 個 fact 改變，6 個最終答覆未驗。11,874 列印出，綁定違反 **0**，標記 **620/620**，相鄰換列 **30/30**（另 3 個鄰列引文不唯一，未計）。重播退出碼 1，匹配率及全 583 重建兩條件未達。未重跑模型、GPU、PDF 目視或人工評分。

|未綁定原因|句數|例證|
|---|---:|---|
|空欄名|7|dev-ss:SS-01-S0571-rev1.7:s011:c000|
|缺表頭|6|lc1-ss:SS-01-S0699-rev1.4:s002:c000|
|不同行命中|8|ev-ss-zh:SS-01-S0264-rev6.4:s033:c000，04-01 與 04-09|
|來源不唯一|3|上輪 2 句及 omj1e-ss:OMJ1E-rev1.1-20260414:s009:c000，段內去重後仍有 L124、147 兩個來源|
|無相符引文段|3|上輪 dp-024 引頁外 2 句、ds2-004 段落邊界 1 句|

### 非部署測試

封鎖 torch 的 test_rowprint 25/25。使用 /data/Dexmart/rag/.venv/bin/python、系統 pytest、停用外掛自動載入及快取，沿用 .w1-run/run.py 唯讀映射。根目錄 test*.py 除 test_demo_switch.py，另含 demo/test_demo.py。ROWPRINT 未設。舊版組（answer_check、llm1、llm1_host、lookup、mvp_answer、mvp_index、package、package2）未設 MVP，其他設 3。第一輪比較程序先載入 MVP 3 模組，舊版組在修改後啟動，未直接引用本次改動模組。

另封鎖 mvp4 匯入重跑舊版組，結果與失敗 ID 一致。

|組別|修改前 過／敗／錯誤|修改後 過／敗／錯誤|
|---|---|---|
|MVP 3|549／9／15|551／9／15|
|舊版|210／30／0|210／30／0|
|合計|759／39／15|761／39／15|

前後失敗與錯誤清單逐項相同，新增 0、消失 0。以下合列兩次清單（pytest 含 16 個 SUBFAILED）。demo 缺 run12 請求檔，Fact4 的暫存假資料寫入被路徑保護擋下，verify_v3 缺測試指定的 PDF，舊版組有 fixture、子程序索引路徑及 freeze 差異。

```text
FAILED test_fact4_gpu.py::Fact4Tests::test_pack_list_does_not_open_question_files
FAILED test_fact4_gpu.py::Fact4Tests::test_pack_self_contained_regular_files_private_no_overwrite
FAILED test_verify_v3.py::test_regression_v2_sources[dev]
FAILED test_verify_v3.py::test_regression_v2_sources[bvp]
FAILED test_verify_v3.py::test_regression_v2_sources[ev]
FAILED test_verify_v3.py::test_planted_table_cell
FAILED test_verify_v3.py::test_planted_fig_block
FAILED test_verify_v3.py::test_fig_block_id_and_shape
FAILED test_verify_v3.py::test_fig_near_miss_values
ERROR demo/test_demo.py::TestDemo::test_ask_dev_pass_question_matches_run12
ERROR demo/test_demo.py::TestDemo::test_ask_no_product_returns_clarify
ERROR demo/test_demo.py::TestDemo::test_ask_overlong_question_refused
ERROR demo/test_demo.py::TestDemo::test_clarify_followup_always_joins_the_reply
ERROR demo/test_demo.py::TestDemo::test_general_mode_matches_the_default_path
ERROR demo/test_demo.py::TestDemo::test_get_routes
ERROR demo/test_demo.py::TestDemo::test_inferred_followup_joins_only_a_product_and_filler
ERROR demo/test_demo.py::TestDemo::test_inferred_followup_with_a_new_question_does_not_join
ERROR demo/test_demo.py::TestDemo::test_real_path
ERROR demo/test_demo.py::TestDemo::test_reason_environment_still_forces_reasoning_for_general_requests
ERROR demo/test_demo.py::TestDemo::test_replay_llm
ERROR demo/test_demo.py::TestDemo::test_resolved_pending_question_is_length_checked
ERROR demo/test_demo.py::TestDemo::test_retrieval_markers_do_not_leak_between_requests
ERROR demo/test_demo.py::TestDemo::test_think_mode_keeps_operator_enabled_thinking
ERROR demo/test_demo.py::TestDemo::test_think_mode_routes_to_reason_with_graph2_for_one_request
FAILED test_llm1_host.py::test_estimate_upper_bound
FAILED test_llm1_host.py::test_estimate_bounds_from_id_requests
FAILED test_lookup.py::Sealed::test_no_sealed_path
FAILED test_package.py::AllowList::test_answer_view_fields
FAILED test_package.py::Boundary::test_manifest_records_synthetic
FAILED test_package.py::Boundary::test_thresholds_must_be_frozen
FAILED test_package.py::ParityStop::test_parity_failure_writes_nothing
SUBFAILED(mut='fit') test_package.py::Guards::test_3b_llm1_json
SUBFAILED(mut='top') test_package.py::Guards::test_3b_llm1_json
FAILED test_package.py::Guards::test_3c_outputs
FAILED test_package.py::Guards::test_3d_corpus
FAILED test_package.py::Guards::test_guard_ok
FAILED test_package.py::Sealed::test_replay_dev_opens_no_sealed_path
FAILED test_package.py::Parity::test_self_consistency_all_dev
FAILED test_package.py::Parity::test_small_subset
FAILED test_package2.py::Freeze::test_freezes_ok
SUBFAILED(id='bv0-040') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='bv0-041') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='bv2-146') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='bv2-075') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='ho6-020') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='bv0-001') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='en-010') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='bv0-040') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='bv0-041') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='bv2-146') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='bv2-075') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='ho6-020') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='bv0-001') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='en-010') test_package2.py::Parity::test_lookup_off_subset_equals_package1

```

本輪修改 mvp4.py、test_rowprint.py、test_truth_check.py 與本報告。未提交。
