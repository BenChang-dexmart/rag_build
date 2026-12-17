# run2 讀證據重放驗證

feas1 4fd4f2f，新增 `eval/replay/{replay.py,test_replay.py,README.md,result.md}`。未改產品、索引、量測腳本，未呼叫真實模型。

## 重現

從 worktree 根目錄執行。其他參數及更換模型的指令見 [README](README.md)。

```sh
/data/Dexmart/rag/.venv/bin/python -m eval.replay.replay --dry-check \
  --matrix /data/Dexmart/rag/gpu_job/run2/out/*/matrix.jsonl --out /tmp/run2-verify
```

## 逐字比對

指定八組合計 **275/276（99.638%）**。15 組有 llm_raw 的最終回覆 **715/717（99.721%）**，另核對 fact.reply 也是 715/717。12 題 series_differs 無模型呼叫，固定回覆均相同。全體 727/729（99.726%），缺 chunk **0/729**，執行錯誤 0。直接比較字串，含標點、空白及換行。729 列的頂層欄位、ID、route、searched、chunk_ids 與 llm_raw 均已核對，兩個 cand3 索引檔的 SHA-256 均符合全部 15 份 provenance。

| 目錄 | 有 llm_raw 的逐字相同數 | 比例 | 全部逐字相同數 | 缺 chunk |
|---|---:|---:|---:|---:|
| dev_cond | 30/30 | 100.000% | 30/30 | 0 |
| dev_default | 40/40 | 100.000% | 40/40 | 0 |
| dev_layout | 30/30 | 100.000% | 30/30 | 0 |
| dev_list | 30/30 | 100.000% | 30/30 | 0 |
| dev_neg | 33/33 | 100.000% | 40/40 | 0 |
| dev_noprod | 30/30 | 100.000% | 30/30 | 0 |
| dev_overlap | 30/30 | 100.000% | 30/30 | 0 |
| dev_proto | 72/73 | 98.630% | 77/78 | 0 |
| dev_rowq | 40/40 | 100.000% | 40/40 | 0 |
| dev_scope | 24/24 | 100.000% | 24/24 | 0 |
| dev_sibling | 41/42 | 97.619% | 41/42 | 0 |
| dev_sibling2 | 24/24 | 100.000% | 24/24 | 0 |
| dev_table | 40/40 | 100.000% | 40/40 | 0 |
| dev_unstated | 20/20 | 100.000% | 20/20 | 0 |
| s1pop | 231/231 | 100.000% | 231/231 | 0 |
| ALL | 715/717 | 99.721% | 727/729 | 0 |

## 差異與適用範圍

兩題的第 1 段都是短段。原版 `mvp4.widen` 能接上同節下一段，但 `mvp4.passage` 合併後沿用第一段 ID。以下引文經獨立檢查都在下一段，重放沒有加入該段。兩題都由 answer 轉為 abstain，核對理由為 `quote not in passage`。

| ID | 存檔第 1 段 | 未記錄的下一段 | 引文數 |
|---|---|---|---:|
| dp-024 | canopen-zh:CANopen-rev8-20260115:s077:c000 | 同節 c001 | 2 |
| ds2-004 | dev-com-en:UM-01-S0605-rev1.0:s040:c000 | 同節 c001 | 1 |

另以 run2 的 TWIN 關閉設定檢查 widen 規則，普通 fact 路徑有 25 題符合併段條件（含上列兩題）。即使回覆相同也無法證明 prompt 相同。S1 未記錄各次原始候選清單。建議未來在 trace 另存每段完整來源 ID（含 + 後段）及原始 messages 的雜湊，若需無損重放則一併保存 messages。現有 run2 要做模型對照，可對兩個模型都用本工具產生輸入並逐題核對 prompt_sha256。

- 原樣使用 `DemoEngine._ask_fact`、`mvp4.messages/answer`、`infer_scope.s1_messages/s1_reply` 與 `flow.ask`。透過暫時注入存檔結果繞過查詢與路由。S1 只保存最終 gate，入口使用既有 S1 分支，最終 gate 由本次輸出重算。cand3 的 s1_values 已改比表格內容，故重放時套用 run2 78602c3f 的一行群組聚合規則，對已通過核對的 claim 文字呼叫 s1_tokens。直接使用 cand3 時另有 9 題差異。若需取消此相容層，可讓 s1_reply 接受比對函式參數。
- 原 call_llm 綁定服務端設定。重放使用相同 JSON Schema 和取樣設定，另以 urllib 送出參數化請求。controller 固定，14 題有後續步驟，其中 5 題保存了後續回覆，另外 9 題沿用 run2 assemble.final_reply 的可組裝性判斷。當新結果需要未記錄的後續回覆時記錯。建議 trace 保存後續步驟的完整輸出。

## 測試

先寫測試時因 replay 模組尚未建立而收集失敗。venv 本身缺 pytest，使用系統套件後重放測試 **7 passed**。首次全目錄收集含 archive 有 24 個錯誤。以下用同一組參數在改動前後執行現行非 deploy 測試，保留收集錯誤並繼續執行。

```sh
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=/usr/lib/python3/dist-packages DEXRAG_MVP=3 HF_HUB_OFFLINE=1 \
  /data/Dexmart/rag/.venv/bin/python -m pytest --assert=plain -q --ignore=deploy --ignore=archive \
  -k 'not deploy' --tb=line --continue-on-collection-errors
```

改前 698 passed，改後 705 passed。兩次都是 121 failed、47 errors、3 skipped、628 subtests passed。逐項比較失敗與錯誤名稱，新增 0、消失 0。既有問題包括 worktree 缺少 index、index_mvp3、gpu_job 測試資料、系統 pytest 與 Python 3.14 相容性錯誤、權限及既有斷言失敗。

<details>
<summary>改前與改後共用的完整失敗及錯誤清單（168 項）</summary>

```text
SUBFAILED(turn='M1') demo/test_demo.py::TestFollowupAndModes::test_inferred_followup_requires_only_product_and_filler
SUBFAILED(turn='我用的是 M1') demo/test_demo.py::TestFollowupAndModes::test_inferred_followup_requires_only_product_and_filler
SUBFAILED(turn='是 RMS1 的') demo/test_demo.py::TestFollowupAndModes::test_inferred_followup_requires_only_product_and_filler
SUBFAILED(turn='I use DEV') demo/test_demo.py::TestFollowupAndModes::test_inferred_followup_requires_only_product_and_filler
SUBFAILED(turn='we use M1') demo/test_demo.py::TestFollowupAndModes::test_inferred_followup_requires_only_product_and_filler
SUBFAILED(turn='our model is RMS1') demo/test_demo.py::TestFollowupAndModes::test_inferred_followup_requires_only_product_and_filler
FAILED demo/test_demo.py::TestFollowupAndModes::test_inferred_full_question_stays_new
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
FAILED eval/fact3/test_fact3.py::PublicRegression::test_operator_approved_cross_table_case
FAILED eval/fact4/test_tools.py::test_dev_ids_cli
FAILED eval/fact4/test_tools.py::test_current_corpus_counts
FAILED eval/flow1/test_flow1.py::TestB0::test_default_link_is_the_graph_lexicon
FAILED eval/flow1/test_flow1.py::TestCompose::test_fix6_the_composer_uses_the_sessions_b0_and_c_choices_and_refuses_a_foreign_engine
FAILED eval/flow1/test_flow1.py::TestRunner::test_cut_by_the_deadline_then_resume_skips_what_exists
FAILED eval/flow1/test_flow1.py::TestRunner::test_fix1_a_half_written_last_line_breaks_neither_the_resume_nor_the_summary_nor_the_composer
FAILED eval/flow1/test_flow1.py::TestRunner::test_fix2_one_failing_complete1_question_is_recorded_redone_on_resume_and_the_matrix_runs
FAILED eval/flow1/test_flow1.py::TestRunner::test_fix4_an_unreachable_endpoint_cuts_the_run_only_after_the_probe_fails_and_says_why
FAILED eval/flow1/test_flow1.py::TestRunner::test_forced_route_call_counts_and_restore
FAILED eval/flow1/test_flow1.py::TestRunner::test_gate2_think_row_asks_the_think_mode_once_per_question_and_nothing_else
FAILED eval/flow1/test_flow1.py::TestSealedSets::test_run_refuses_a_missing_file_before_the_engine_loads_and_sets_needs_flow
FAILED eval/flow1/test_job.py::TestRun1Report::test_changed_unchanged_missing_gates_switch_and_judge_rows
FAILED eval/flow1/test_job.py::TestUploadCheck::test_index_proof_write_refuses_a_commit_that_is_not_head
FAILED eval/flow1/test_job.py::TestData1Report::test_only_new_items_and_changed_question_or_reply_texts_are_sent
FAILED eval/flow1/test_job.py::TestPre1Report::test_new_set_mechanics_and_missing_items
FAILED eval/proto_nonanswer/test_proto_f2.py::F2::test_differs_on_named_only
FAILED eval/proto_nonanswer/test_proto_f3.py::F3::test_off_product_off
FAILED test_graph1.py::test_named_alarm_aliases_survive_words_and_hour_notation
FAILED test_graph1.py::test_numbered_alarm_three_links_real_alarm_not_equipment_numbers
FAILED test_graph1.py::test_modbus_dev_question_keeps_zero_alarm_or_blink_premises
FAILED test_graph1.py::test_no_products_produces_no_graph_evidence_or_premises
FAILED test_graph1.py::test_ev_alarm_three_chain_excludes_other_alarm_codes
FAILED test_llm1_host.py::test_estimate_upper_bound
FAILED test_llm1_host.py::test_estimate_bounds_from_id_requests
FAILED test_llm1_host.py::test_keys_match_llm1
FAILED test_llm1_host.py::test_latency_wiring_with_stubs
FAILED test_llm1_host.py::test_cmd_pack_check_v6_needs_the_committed_freeze
FAILED test_llm1_host.py::test_v6_paths_match_llm1
FAILED test_llm1_host.py::test_estimate_v6_guarded_with_bounds
FAILED test_lookup.py::Parser::test_context_rows_and_area_rows
FAILED test_lookup.py::Parser::test_continued_table_cites_own_chunk
FAILED test_lookup.py::Parser::test_ellipsis_not_expanded
FAILED test_lookup.py::Parser::test_escaped_pipe_kept
FAILED test_lookup.py::Parser::test_lookup11_merged_header_split
FAILED test_lookup.py::Parser::test_merged_cell_value_cells_whole
FAILED test_lookup.py::Parser::test_overlap_dedupe
FAILED test_lookup.py::Matching::test_area_rows_never_match
FAILED test_lookup.py::Matching::test_labels_and_no_derived_number
FAILED test_lookup.py::Matching::test_no_record
FAILED test_lookup.py::Matching::test_order_cia402_overview_first
FAILED test_lookup.py::Matching::test_range_only_without_exact
FAILED test_lookup.py::Matching::test_round_robin_and_caps
FAILED test_lookup.py::Matching::test_value_conflict_6071
FAILED test_lookup.py::Eligible::test_file_reproduces
FAILED test_lookup.py::SpotSample::test_strata_and_merged
FAILED test_lookup.py::Sealed::test_no_sealed_path
FAILED test_mvp4.py::ExistingChecks::test_mvp4_self_checks
FAILED test_reason1.py::Reason1Test::test_candidate_wide_selection_answers_from_full_table
FAILED test_reason1.py::Reason1Test::test_case_leakage
FAILED test_reason1.py::Reason1Test::test_entailment_drops_partial_fact_and_selection
FAILED test_reason1.py::Reason1Test::test_explicit_model_bypasses_generic_clarify
FAILED test_reason1.py::Reason1Test::test_fact_fallback_and_clarify_reuse_retrieval
FAILED test_reason1.py::Reason1Test::test_full_model_code_does_not_expand_shared_suffix
FAILED test_reason1.py::Reason1Test::test_general_principle_checked_and_used_as_premise
FAILED test_reason1.py::Reason1Test::test_gold_evidence_replaces_retrieval
FAILED test_reason1.py::Reason1Test::test_graph2_alone_leaves_fact_route_byte_identical
FAILED test_reason1.py::Reason1Test::test_graph2_flag_off_fact_route_output_identity
FAILED test_reason1.py::Reason1Test::test_live_premise_checker_always_thinks
FAILED test_reason1.py::Reason1Test::test_rd027_reaches_rated_current_threshold
FAILED test_reason1.py::Reason1Test::test_reason_unset_is_exact_fact_path
FAILED test_reason1.py::Reason1Test::test_reasoning_evidence_logging_does_not_change_model_passages
FAILED test_reason1.py::Reason1Test::test_reasoning_fallback_preserves_dropped_diagnostics
FAILED test_reason1.py::Reason1Test::test_reasoning_keeps_checked_fact_claims
FAILED test_reason1.py::Reason1Test::test_router_and_selection
FAILED test_reason1.py::Reason1Test::test_selection_modes_units_and_missing_fields
FAILED test_reason1.py::Reason1Test::test_thinking_sizing_calculates_after_empty_llm
FAILED test_reason1.py::SingleSpecConditionTest::test_feedback
FAILED test_reason1.py::SingleSpecConditionTest::test_interface_words_need_a_support_question
FAILED test_reason1.py::SingleSpecConditionTest::test_interfaces
FAILED test_reason1.py::SingleSpecConditionTest::test_phase
FAILED test_reason1.py::SingleSpecConditionTest::test_supply_ac_dc_mismatch
FAILED test_reason1.py::SingleSpecConditionTest::test_supply_unit_in_its_own_cell
FAILED test_reason1.py::SingleSpecConditionTest::test_supply_voltage_in_range
FAILED test_reason1.py::Select2Test::test_a_manual_scope_question_is_not_a_selection
FAILED test_reason1.py::Select2Test::test_ask_live_keeps_the_final_hand_off
FAILED test_reason1.py::Select2Test::test_conditional_rating_states_its_condition
FAILED test_reason1.py::Select2Test::test_full_model_names_are_not_attribute_words
FAILED test_reason1.py::Select2Test::test_intersection_lists_only_models_meeting_every_condition
FAILED test_reason1.py::Select2Test::test_negation
FAILED test_reason1.py::Select2Test::test_rating_inside_a_range
FAILED test_reason1.py::Select2Test::test_unparsed_condition_is_a_final_hand_off
FAILED test_reason1.py::Select3Test::test_a_selection_request_the_table_cannot_answer_is_a_final_hand_off
FAILED test_reason1.py::Select3Test::test_an_attribute_input_voltage_is_not_the_supply
FAILED test_reason1.py::Select3Test::test_an_exclusion_nobody_prints_says_nothing_about_the_others
FAILED test_reason1.py::Select3Test::test_flow_does_not_ask_for_the_product_on_a_selection_request
FAILED test_reason1.py::Select3Test::test_new_attributes_list_only_printed_yes
FAILED test_verify_v3.py::test_regression_v2_sources[dev]
FAILED test_verify_v3.py::test_regression_v2_sources[bvp]
FAILED test_verify_v3.py::test_regression_v2_sources[ev]
FAILED test_verify_v3.py::test_planted_table_cell
FAILED test_verify_v3.py::test_planted_fig_block
FAILED test_verify_v3.py::test_fig_block_id_and_shape
FAILED test_verify_v3.py::test_fig_near_miss_values
ERROR eval/facttable1/test_ft2.py
ERROR eval/run2/test_assemble.py
ERROR eval/run2/test_s5.py
ERROR eval/run3/test_assemble3.py
ERROR test_answer1.py
ERROR test_answer_check.py
ERROR test_llm1.py
ERROR test_oneseries.py
ERROR test_package.py
ERROR test_package2.py
ERROR test_rownum.py
ERROR test_rowprint.py
ERROR test_rowprint_server.py
ERROR test_s1_gate.py
ERROR test_s1_same.py
ERROR test_truth_check.py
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
ERROR eval/run3/test_probe.py::Probe::test_a_reply_within_the_schema_passes_and_the_request_carries_the_anyof
ERROR eval/run3/test_probe.py::Probe::test_an_error_or_a_reply_outside_the_schema_stops_the_job
ERROR eval/run3/test_probe.py::Probe::test_the_validator_agrees_with_jsonschema
ERROR eval/run3/test_probe.py::Probe::test_without_rownum_the_probe_refuses
ERROR test_graph_r.py::test_full_build_has_no_self_referencing_dependence_or_mention
ERROR test_graph_r.py::test_full_build_assignment_targets_have_clause_evidence
ERROR test_graph_r.py::test_full_build_mapping_hex_is_printed_outside_editorial_notes
ERROR test_lookup.py::Item7::test_a
ERROR test_lookup.py::Item7::test_b
ERROR test_lookup.py::Item7::test_c
ERROR test_lookup.py::Item7::test_clean
ERROR test_lookup.py::Item7::test_d
ERROR test_lookup.py::Item7::test_e
ERROR test_lookup.py::Item7::test_f
ERROR test_lookup.py::Item7::test_g_stale_load
ERROR test_lookup.py::Item7::test_stored_index_matches_rebuild

```
</details>
