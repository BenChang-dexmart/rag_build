# cand3 內部試用 6a 與 Gate-4 基準量測（2026-12-17）

起點為 cand3 的 `3299915`，沒有提交。依 PLAN 九-17，這場只量內部基準。未開 GPU、未連 AWS、未讀封存題內容。下列輸出都在 `/data/tmp/dx/cand3/gpu_job/s5-check/`（本機忽略目錄）。

## A　S5 的兩個 FAIL

**run 3 沒有測到 2 秒逾時。** 舊資料重判為服務層恢復 PASS、逾時與 LLM 不可用 FAIL。三個 200 都不算 504。新演練仍須在真機證實。

原版 `eval/run2/s5.py:48,52` 把兩個項目都連到一個布林值。

```python
("服務重啟與故障恢復（服務層）", (("drills", "passed"),), ""),
("逾時與 LLM 不可用處理", (("drills", "passed"),), ""),
```

S5 繼承 `gpu_prod1.py:650` 的 `Session.p_drills`。實際使總判定為假的是第 712 行後半段。

```python
and out["worker_kill"]["next_request_http"] == 200 and [504, "error_timeout"] in codes
```

- `/data/Dexmart/rag/gpu_job/run3/out/s5/drills/result.json` 記錄 vLLM 停機為 503 error_llm、fixed_message 為 true、readyz 503、60.5 秒後下一問 200。worker 的 NRestarts 從 0 變 1，28.1 秒後下一問 200。切回原版下一問也為 200。只有 codes 全是 [200, "answer"]。同層 results.md 記兩項 FAIL，log/result.json 的稽核鏈與 release 驗證通過，沒有逐問耗時。
- `gpu_prod1.py:688` 設定 `{"budget_s": {"general": 2, "think": 240}}`，第 700 行只送 `json={"question": q}`。`deploy/app.py:447` 為 `mode = "auto" if data.get("mode") is None else data["mode"]`，第 481 行取 `budget = t48c["budget_s"][mode]`。`deploy/config.py:34,47` 逐鍵合併後 auto 仍是 240 秒。服務第 490–491 行會把超時的正常回答轉成 error_timeout，第 53 行對應 504。
- CPU 對照用同一套 t48 app、同一假引擎延遲 2.1 秒及原演練預算。省略 mode 得 200 answer，透過修後的 DrillClient 得 504 error_timeout。另跑 TestT48Budget 兩項均通過。見 `budget-probe` 和 `probe-command.txt`。因此是演練用錯模式，沒有證據指出服務違反預算。

`eval/run2/s5.py` 只在 drills 階段對未指定模式的 ask 補 general。依 MILESTONES Prod-1 9c，兩項都核對 vLLM 503、error_llm、訊息存在、未就緒和恢復後 200。恢復項另核對 worker 下一問，逾時項另核對 504 error_timeout 與切回後下一問。原始 passed 保留。沒有修改 deploy、Prod-1 或服務預算。

`eval/run2/test_s5.py` 新增模式與舊證據分項回歸測試，含反向案例。修前 `red` 為缺少 mode 和恢復誤判，修後 `green` 兩項通過。直接用新 verdicts 讀真機原檔見 `replay`。CPU 假負載視窗由 0.6 秒延至 2.4 秒，讓測試登入後有時間發問，正式負載設定與門檻未改。

**執行環境限制。** 指定裸命令 `DEXRAG_MVP=3 /data/Dexmart/rag/.venv/bin/python -m unittest eval.run2.test_s5` 前後均缺 fastapi（`s5-before`、`s5-native-after`）。加入 deploy 與主 venv 的 site-packages 後，允許寫入的位置全在 Git 樹內（`s5-env2`），沙盒亦拒絕 Unix socket bind（`s5-isolated-before`）。`inproc-command.txt` 保存完整替代命令。僅該測試程序對暫存測試目錄模擬樹外狀態、用記憶體佇列替代 worker socket 並縮短 selector 輪詢間隔，保留 app、worker、測試斷言。結果 `s5-final` 為 11/11 OK，未驗證原生 socket 或真機重啟。

## B　Gate-4

從 `da4010a` 移植 `flow1s2_launch.sh`、`gpu_flow1.sh`、`eval/flow1/upload_check.py`、`eval/flow1/test_job.py`。解決 launcher 的模式說明與選項清單衝突，保留 run 3 的 rn 列、探測與估時。Gate-4 保留舊兩檔釘選、兩份 facts 分開傳送、外部取回路徑、拒絕及清理流程和本次 gpumem。沿用 cand2_index.json（9 檔、1842 chunks）。

- cand3 按九-17 改用 W1 關、W2 開、C 關。驗證解包引擎，三列依序為 g4_facts、g3_facts、old_off。主機清除 DEXRAG_ROWNUM、DEXRAG_ROWPRINT 和殘留 FLOW1_RUN3，設 DEXRAG_ONESERIES=1。新增測試從相反環境啟動，逐列驗證並確認沒有 C 探測且列後啟動 S5。
- `gate4`、`run3` 是指定兩個 dry-run 的輸出，均通過。預覽可在未提交工作樹打包現有 job，engine 仍是 HEAD。真實封存路徑的 Gate-4 預覽採原準備報告公布的 200 + 200 + 250 + 115 題，只驗證非封存上傳檔及目標路徑。實際啟動仍要求乾淨提交，重新解析、計數及核對舊檔雜湊。未提交的 S5 修正要等 PM 提交後才會進入 engine。
- **保守估時 230 分鐘**，765 題估 187 分鐘，另加 S5 計畫 43 分鐘。原預設 210 不足，改用既有上限 240，最晚截止 21:00。預估值沿用 run 2 的算法，主機另在剩餘時間扣除 5 分鐘收尾與 6 分鐘 TERM 緩衝，列若超時仍可能裁切 S5。run 3 預估 202 分鐘。

## 驗證與失敗 ID

- `DEXRAG_MVP=3 /data/Dexmart/rag/.venv/bin/python -B -m unittest eval.flow1.test_job` 91 項 OK，見 `job-pass`。原有 Run1 測試把 shell glob 的語系排序寫死，改為該案例指定 LC_ALL=C 並照同一順序比對完整清單。bash -n 兩支腳本與 git diff --check 均通過。
- 非 deploy 全套以 `suite-command.txt` 的兩批 pytest 跑根目錄、demo/test_demo.py 和 eval，排除 archive。主 venv 缺 pytest，從系統 dist-packages 載入並停用外掛自動載入。此組合的 typing_extensions 缺 sentinel，導致 S5 收集錯誤。另把主 venv 套件排在系統套件之前補跑整個 eval（`eval-before`、`eval-after`），34 failed / 248 passed / 4 errors 變成 33 failed / 259 passed / 4 errors，各跳過 3 項。九個 S5 舊案例在這批均遇 StateRootRefused。逐 ID 見 `eval-before.ids` 與 `eval-after.ids`，只有 Run1 排序失敗消失，新增 0。
- 主比較的舊版組前後各 120 failed、126 passed、9 errors（含缺少 index/chunks.jsonl），見 `legacy-before`、`legacy-final`。MVP3 組從 25 failed、870 passed、20 errors 到 24 failed、879 passed、20 errors，前後各跳過 3 項，見 `mvp-before`、`mvp-final`。
- **新增失敗 ID 為空**。含子測試和收集錯誤共 174 → 173。兩份完整清單為 `before.ids` 與 `after.ids`。以下列共同項與差集，保留 pytest 的案例名稱。

僅改前失敗

```text
FAILED eval/flow1/test_job.py::TestLauncherRun1::test_run1_rows_s1_on_then_sibling2_then_two_tier_rows_under_its_own_root_with_nothing_sealed
```

前後共同失敗

```text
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
ERROR eval/run2/test_s5.py
ERROR eval/run3/test_probe.py::Probe::test_a_reply_within_the_schema_passes_and_the_request_carries_the_anyof
ERROR eval/run3/test_probe.py::Probe::test_an_error_or_a_reply_outside_the_schema_stops_the_job
ERROR eval/run3/test_probe.py::Probe::test_the_validator_agrees_with_jsonschema
ERROR eval/run3/test_probe.py::Probe::test_without_rownum_the_probe_refuses
ERROR test_lookup.py::Item7::test_a
ERROR test_lookup.py::Item7::test_b
ERROR test_lookup.py::Item7::test_c
ERROR test_lookup.py::Item7::test_clean
ERROR test_lookup.py::Item7::test_d
ERROR test_lookup.py::Item7::test_e
ERROR test_lookup.py::Item7::test_f
ERROR test_lookup.py::Item7::test_g_stale_load
ERROR test_lookup.py::Item7::test_stored_index_matches_rebuild
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_ablation_removes_only_neighbouring_line_path
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_numeric_screen_preserves_sign_and_equates_hex
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_other_acceptance_paths_survive_ablation
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_prose_supplement_is_not_a_different_table_row
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_rejections_are_preserved
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_row_association_and_split_row_continuation
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_sealed_exception_never_emits_input_details
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_twins_require_same_product_and_two_languages
FAILED eval/fact3/test_fact3.py::Evidence::test_dc24v_still_requires_numeric_support
FAILED eval/fact3/test_fact3.py::Evidence::test_different_tables_and_header_rows_stay_allowed
FAILED eval/fact3/test_fact3.py::Evidence::test_full_recheck_applies_losses_and_equal_count_swap
FAILED eval/fact3/test_fact3.py::Evidence::test_hex_and_equal_hex_fallback_remain
FAILED eval/fact3/test_fact3.py::Evidence::test_identifier_digits_are_not_numbers
FAILED eval/fact3/test_fact3.py::Evidence::test_page_break_repeated_header_continues_table
FAILED eval/fact3/test_fact3.py::Evidence::test_prose_quote_can_borrow_other_table_number
FAILED eval/fact3/test_fact3.py::Evidence::test_same_logical_row_across_pages_is_allowed
FAILED eval/fact3/test_fact3.py::Evidence::test_same_table_across_chunks_cannot_supply_number
FAILED eval/fact3/test_fact3.py::Evidence::test_same_table_other_row_cannot_supply_number
FAILED eval/fact3/test_fact3.py::Evidence::test_x5_does_not_need_other_row_voltage
FAILED eval/fact3/test_fact3.py::PublicRegression::test_dev138_previous_row_is_forbidden_but_correct_row_supports_claim
FAILED eval/fact4/test_tools.py::test_current_corpus_counts
FAILED eval/flow1/test_flow1.py::TestSealedSets::test_run_refuses_a_missing_file_before_the_engine_loads_and_sets_needs_flow
FAILED eval/proto_nonanswer/test_proto_f2.py::F2::test_differs_on_named_only
FAILED eval/proto_nonanswer/test_proto_f3.py::F3::test_off_product_off
FAILED test_answer_check.py::C1::test_no_citation
FAILED test_answer_check.py::C1::test_not_in_citations
FAILED test_answer_check.py::C1::test_pass
FAILED test_answer_check.py::C1::test_support_not_in_evidence
FAILED test_answer_check.py::C2::test_attribute_in_other_cell_fails
FAILED test_answer_check.py::C2::test_attribute_only_in_heading
FAILED test_answer_check.py::C2::test_condition_in_span_passes
FAILED test_answer_check.py::C2::test_condition_term_absent_fails
FAILED test_answer_check.py::C2::test_hex_and_param_forms
FAILED test_answer_check.py::C2::test_quote_form
FAILED test_answer_check.py::C2::test_quote_only_in_title_or_section_path
FAILED test_answer_check.py::C2::test_statement_token_missing
FAILED test_answer_check.py::C2::test_sub_index_form
FAILED test_answer_check.py::C2::test_table_header_other_column_fails
FAILED test_answer_check.py::C2::test_table_header_own_column_passes
FAILED test_answer_check.py::C2::test_value_not_in_quote
FAILED test_answer_check.py::C2::test_value_unit_split_across_quotes
FAILED test_answer_check.py::C3::test_null_product_citing_product_chunk
FAILED test_answer_check.py::C3::test_product_not_in_route
FAILED test_answer_check.py::C3::test_protocol_claim_naming_product_fails
FAILED test_answer_check.py::C45::test_c5_blocked
FAILED test_answer_check.py::C45::test_condition_other_family_or_section
FAILED test_answer_check.py::C45::test_default_keyword_and_reference
FAILED test_answer_check.py::C45::test_every_restriction_code_requires_qualification
FAILED test_answer_check.py::C45::test_field_by_header_and_index_duplicate_header
FAILED test_answer_check.py::C45::test_g1a_digest_binding
FAILED test_answer_check.py::C45::test_lookup_quote_not_row_text
FAILED test_answer_check.py::C45::test_pass_with_valid_g1a
FAILED test_answer_check.py::C45::test_qualification_from_record
FAILED test_answer_check.py::C45::test_unqualified_and_product
FAILED test_answer_check.py::C45::test_variants_one_record_and_same_context
FAILED test_answer_check.py::C67::test_lang_rule
FAILED test_answer_check.py::C67::test_parse_lang_dup
FAILED test_answer_check.py::C67::test_policy
FAILED test_answer_check.py::R5::test_no_claim_text_only_checked_fields
FAILED test_answer_check.py::WholeSegment::test_bv0_001_negation_fragment_fails
FAILED test_answer_check.py::WholeSegment::test_bv0_001_range_cell_value
FAILED test_answer_check.py::WholeSegment::test_long_sentence_clause
FAILED test_answer_check.py::WholeSegment::test_row_and_sentence_whole
FAILED test_answer_check.py::WholeSegment::test_unit_from_label_cell
FAILED test_llm1.py::test_run_score_toy_byte_identical
FAILED test_llm1_host.py::test_estimate_bounds_from_id_requests
FAILED test_llm1_host.py::test_estimate_upper_bound
FAILED test_llm1_host.py::test_estimate_v6_guarded_with_bounds
FAILED test_llm1_host.py::test_latency_wiring_with_stubs
FAILED test_lookup.py::Eligible::test_file_reproduces
FAILED test_lookup.py::Matching::test_area_rows_never_match
FAILED test_lookup.py::Matching::test_labels_and_no_derived_number
FAILED test_lookup.py::Matching::test_no_record
FAILED test_lookup.py::Matching::test_order_cia402_overview_first
FAILED test_lookup.py::Matching::test_range_only_without_exact
FAILED test_lookup.py::Matching::test_round_robin_and_caps
FAILED test_lookup.py::Matching::test_value_conflict_6071
FAILED test_lookup.py::Parser::test_context_rows_and_area_rows
FAILED test_lookup.py::Parser::test_continued_table_cites_own_chunk
FAILED test_lookup.py::Parser::test_ellipsis_not_expanded
FAILED test_lookup.py::Parser::test_escaped_pipe_kept
FAILED test_lookup.py::Parser::test_lookup11_merged_header_split
FAILED test_lookup.py::Parser::test_merged_cell_value_cells_whole
FAILED test_lookup.py::Parser::test_overlap_dedupe
FAILED test_lookup.py::Sealed::test_no_sealed_path
FAILED test_lookup.py::SpotSample::test_strata_and_merged
FAILED test_package.py::AllowList::test_answer_view_fields
FAILED test_package.py::AllowList::test_schema_version_rejected
FAILED test_package.py::Binding::test_any_change_changes_binding
FAILED test_package.py::Boundary::test_manifest_records_synthetic
FAILED test_package.py::Boundary::test_thresholds_must_be_frozen
FAILED test_package.py::Guards::test_3c_outputs
FAILED test_package.py::Guards::test_3d_corpus
FAILED test_package.py::Guards::test_guard_ok
FAILED test_package.py::MutatedPackage::test_mutations_refused
FAILED test_package.py::Parity::test_self_consistency_all_dev
FAILED test_package.py::Parity::test_small_subset
FAILED test_package.py::ParityStop::test_parity_failure_writes_nothing
FAILED test_package.py::Sealed::test_replay_dev_opens_no_sealed_path
FAILED test_package.py::TraceOnly::test_trace_fields_leave_ans_input
FAILED test_package.py::TruthTable::test_build_and_transform_agree
FAILED test_package.py::TruthTable::test_no_hits
FAILED test_package.py::TruthTable::test_stored_package_without_question_refused
FAILED test_package.py::TruthTable::test_warnings
FAILED test_package2.py::AllowList::test_lookup_off_empty
FAILED test_package2.py::AllowList::test_lookup_view_fields
FAILED test_package2.py::Binding::test_full_ans_input
FAILED test_package2.py::Binding::test_full_binding_iff_empty
FAILED test_package2.py::Binding::test_mutation_refused
FAILED test_package2.py::Binding::test_verdict_rules
FAILED test_package2.py::ClaimRestrictions::test_codes
FAILED test_package2.py::Freeze::test_freezes_ok
FAILED test_package2.py::IndexCache::test_changed_source_refuses_then_reloads
FAILED test_package2.py::IndexCache::test_rebuilt_index_files_reload
FAILED test_package2.py::IndexCache::test_supplied_index_checked_each_use
FAILED test_package2.py::LookupViewIntegrity::test_field_mutations
FAILED test_package2.py::LookupViewIntegrity::test_removal_and_reorder_with_consistent_digests
FAILED test_package2.py::LookupViewIntegrity::test_rows_added_to_lookup_off_package
FAILED test_package2.py::Parity::test_stored_files
FAILED test_package2.py::Versions::test_v1_rejects_v2
FAILED test_package2.py::Versions::test_v2_rejects_v1
FAILED test_verify_v3.py::test_fig_block_id_and_shape
FAILED test_verify_v3.py::test_fig_near_miss_values
FAILED test_verify_v3.py::test_planted_fig_block
FAILED test_verify_v3.py::test_planted_table_cell
FAILED test_verify_v3.py::test_regression_v2_sources[bvp]
FAILED test_verify_v3.py::test_regression_v2_sources[dev]
FAILED test_verify_v3.py::test_regression_v2_sources[ev]
SUBFAILED(id='bv0-001') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='bv0-001') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='bv0-040') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='bv0-040') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='bv0-041') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='bv0-041') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='bv2-075') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='bv2-075') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='bv2-146') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='bv2-146') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='en-010') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='en-010') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='ho6-020') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='ho6-020') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(mut='fit') test_package.py::Guards::test_3b_llm1_json
SUBFAILED(mut='top') test_package.py::Guards::test_3b_llm1_json
```
