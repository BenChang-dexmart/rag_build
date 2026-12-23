# 測試：一個指令重跑全套並與基準比對

## 用法

在任何含有 `run_tests.py` 的 checkout 根目錄執行。

```sh
# 1. 新的 checkout 先補件（只做一次；只複製 run_tests.py 裡 SETUP 列名的檔案，順序就是優先順序）
/data/Dexmart/rag/.venv/bin/python run_tests.py --setup /data/tmp/dx/cand3 /data/Dexmart/rag /data/Dexmart/rag-post

# 2. 跑全套並比對
/data/Dexmart/rag/.venv/bin/python run_tests.py --compare docs/testing/baseline.json
```

exit 0＝沒有新增失敗，也沒有通過的測試消失；1＝有；2＝索引不是預期的那一份，沒有執行。

| 選項 | 作用 |
|---|---|
| `--only <檔案…>` | 只跑這些測試檔，比對也只看這些檔 |
| `--jobs N` | 同時跑幾個檔，預設 3；`1` 是循序 |
| `--lock <檔案>` | 吃記憶體的檔案執行時持有這個 flock；和其他工作共用機器時用。不要在外面再包一層 `flock`，會卡死 |
| `--timeout 秒` | 每個檔的上限，預設 1200 |
| `--out`、`--log` | 結果 JSON、各檔的 pytest 輸出；不給就寫到 `/var/tmp` |

耗時：循序 23 分、`--jobs 2` 24 分（2026-12-22，都有其他工作同時在跑並等鎖）；`--jobs 3`、沒有補件、機器較空時 8 分。

更新基準：在乾淨的 commit 上跑全套，把 `--out` 的檔案存成 `docs/testing/baseline.json`，並更新下面的表。

## 執行方式

- 每個測試檔一個行程。環境變數只留帳號相關的幾個，ROS、`DEXRAG_*`、AWS、proxy 都不帶進去。離線模式，pytest 外掛不自動載入。
- `DEXRAG_MVP`：`OLD_INDEX` 列的檔案測舊索引那條路，不設；其他一律 3。
- 直譯器：`deploy/tests`、`eval/sys1`、`eval/run2/test_s5.py` 需要 fastapi，用 `deploy/.venv`；其他用 `.venv`。pytest 是系統套件，排在 venv 的套件後面。
- 暫存在 `/var/tmp/dxt-*`，跑完就刪。往上任何一層有 `.git` 就拒絕執行，因為服務不接受放在 git 樹裡的狀態目錄；`/data/tmp` 有 `.git`，不能用。
- `HEAVY` 的檔案一次只跑一個。其中 `MODEL_FILES` 會載入模型，可用記憶體不到 3 GB 時先等，最多 15 分鐘，等不到就記為 error。原因：`embed.py` 在記憶體不足 2.5 GB 時拒絕載入，看起來會像服務壞掉。

## 執行器不保證的事

- 測試行程開啟 `/data/*-sealed` 或寫入 `/data/Dexmart/rag` 會被擋下，但它再啟動的子行程不受管，移動、改名、刪除也不受管。
- `changed_by_run` 只看 `git status`；測試改到 `index/`、`index_mvp3/`、`gpu_job/` 這些被 git 忽略的檔案看不出來。索引只核對 `index_mvp3/chunks.jsonl` 與 `index/lookup_v3.jsonl` 兩個檔。
- 沒有給 `--compare` 時，有測試失敗也是 exit 0。
- `--setup` 遇到內容不同的既有檔案會印 `DIFFERS` 並保留原檔，從不覆蓋；要換新版得先自己移走舊檔。

## 基準的失敗歸因

基準：commit `34cfd45`（產品程式＝`a895b40`），2026-12-22，另開的乾淨 checkout 照本頁步驟、`--jobs 1` 循序跑一次：1812 passed、45 failed、3 error、5 skipped。

重跑比對：同一份產品程式以 `--jobs 2` 跑過一次全套（`d683881`），除了 `test_e2e.py` 5 項與 `test_ops.py` 1 項因當時執行器還不會等記憶體而失敗，其餘逐項相同；那兩個檔單獨重跑全部通過。沒有在同一個 commit 上連跑兩次全套。

| 類別 | 項數 | 原因 | 起點 | 測試 |
|---|---|---|---|---|
| 測試過期 | 18 | 舊答案路徑（Package-1）啟動前要求 LLM1 凍結檔與現行程式相同；凍結的產品辨識程式雜湊已不同，所以一律拒絕。解除後這些測試會不會有別的失敗，不知道 | `9470111`（2026-11-24，產品辨識改版） | `deploy/tests/test_answer.py`：`test_30c_33f_stub_generator_over_replay_through_web`、`test_30c_enabling_refusals`、`test_30d_each_guard_failure_keeps_answer_off_and_logs_refused_guard`<br>`test_lookup.py`：`test_no_sealed_path`<br>`test_package.py`：`test_3b_llm1_json`、`test_3c_outputs`、`test_3d_corpus`、`test_answer_view_fields`、`test_guard_ok`、`test_manifest_records_synthetic`、`test_parity_failure_writes_nothing`、`test_replay_dev_opens_no_sealed_path`、`test_self_consistency_all_dev`、`test_small_subset`、`test_thresholds_must_be_frozen`<br>`test_package2.py`：`test_freezes_ok`、`test_g0_lookup_on_changes_no_decision`、`test_lookup_off_subset_equals_package1` |
| 測試過期 | 11 | 測試的假段落叫 `manual`，現在引用頁碼時會讀 `corpus_v3/src/<文件>.md`，沒有 `manual.md` | `f8bd809`（2026-11-23） | `eval/fact3/test_fact3.py`：`test_dc24v_still_requires_numeric_support`、`test_different_tables_and_header_rows_stay_allowed`、`test_full_recheck_applies_losses_and_equal_count_swap`、`test_hex_and_equal_hex_fallback_remain`、`test_identifier_digits_are_not_numbers`、`test_page_break_repeated_header_continues_table`、`test_prose_quote_can_borrow_other_table_number`、`test_same_logical_row_across_pages_is_allowed`、`test_same_table_across_chunks_cannot_supply_number`、`test_same_table_other_row_cannot_supply_number`、`test_x5_does_not_need_other_row_voltage` |
| 測試過期 | 1 | 存檔答案引用的段落編號 `ev-ss-en…s031:c001` 在新手冊的索引裡已不存在 | 新手冊重建語料之後；`f8bd809` 前一個 commit 已失敗 | `eval/fact3/test_fact3.py`：`test_dev138_previous_row_is_forbidden_but_correct_row_supports_claim` |
| 測試過期 | 8 | 離線計數工具照 `mvp4.check` 的程式結構拆解；數字檢查加了「保留公式重算的結果」後結構不同，工具自己停下 | `503806f`（2026-11-24） | `eval/fact2/test_count_errors.py`：`test_ablation_removes_only_neighbouring_line_path`、`test_numeric_screen_preserves_sign_and_equates_hex`、`test_other_acceptance_paths_survive_ablation`、`test_prose_supplement_is_not_a_different_table_row`、`test_rejections_are_preserved`、`test_row_association_and_split_row_continuation`、`test_sealed_exception_never_emits_input_details`、`test_twins_require_same_product_and_two_languages` |
| 測試過期 | 1 | 寫死的語料表格數（55 表、404 列、91 未標）；現在是 58、416、104 | 來源表格數從 `8c83e81`（2026-11-23，換新手冊）起不同 | `eval/fact4/test_tools.py`：`test_current_corpus_counts` |
| 測試過期 | 1 | 要求送給模型的提示逐字等於 12-17 存檔；之後改了產品系列對應的章節 | `6c1262f`（2026-12-21，操作員確認的系列名稱） | `eval/e1/test_e1.py`：`test_off` |
| 測試過期 | 1 | 原型測試用字串當表格內容，正式函式要字典；從併入 S1 那個 commit 起就沒通過 | `1525272`（2026-12-08） | `eval/proto_nonanswer/test_proto_f2.py`：`test_differs_on_named_only` |
| 測試過期 | 1 | 原型的開關已併入 `DEXRAG_S1`，而 S1 改為預設開啟，「關」的情況不再存在 | `3e3ecb6`（2026-12-09） | `eval/proto_nonanswer/test_proto_f3.py`：`test_off_product_off` |
| 測試過期 | 1 | 期待 run12 存檔的「反問」；S1 預設開啟後這題回 abstain | `3e3ecb6`（2026-12-09） | `demo/test_demo.py`：`test_ask_no_product_returns_clarify` |
| 測試過期 | 1 | 期待 run12 存檔的頁碼 58，現在引用 39。同一列在原文第 39、58、78 頁都有印，引用 39 也正確 | 推測：索引重建後段落編號對到別的段落 | `demo/test_demo.py`：`test_ask_dev_pass_question_matches_run12` |
| 測試過期 | 1 | 測試用的假 `demo.server` 沒有服務現在會匯入的 `followup_handoff` | `d76572c`（2026-11-25），由提交內容判斷 | `deploy/tests/test_t48.py`：`test_8_factory_applies_the_env_pin_and_the_pinned_model_ids` |
| 測試過期 | 1 | Prod-1 的一次性啟動腳本要求引擎與 `2997be4` 相同；引擎早已改過，腳本先拒絕，到不了測試要看的那一步 | 2026-11-11 起引擎陸續修改，由提交紀錄判斷 | `deploy/tests/test_prod1_job.py`：`test_fix4_the_launcher_checks_uploads_and_unpacks_before_the_job_and_never_stops_the_demo` |
| 環境（未證實） | 1 | 缺產品索引的 bge-m3 向量、ColBERT 與重排序分數。主目錄的向量只涵蓋 1,842 段中的 1,475 段，分數屬於另一組段落，11-08 的打包檔不含向量；本機補不出來，要從 GPU 主機取回才能確認 |  | `deploy/tests/test_t48.py`：`test_11_engine_part_in_its_own_process` |
| 不穩定 | 1 | 見下方「不穩定」 |  | `test_fact2_gpu.py`：`test_script_deadline_stops_live_and_keeps_official_batch` |

項數不含 subtest；另有 16 個失敗的 subtest，都屬於第一列。

產品真的壞掉：目前沒有確認任何一項。但「測試過期」的測試現在不能保護它們原本要保護的行為，修好前不能當成那些行為正常的證據。

「起點」是用當時的程式配現在的索引重跑得到的：前一個 commit 通過、這個 commit 失敗。標「推測」的沒有這樣驗證。

### 不穩定

`test_fact2_gpu.py::HostHelpers::test_script_deadline_stops_live_and_keeps_official_batch`：單跑這個檔 5 次，3 次通過、2 次失敗（`3 != 2`）。推測是假伺服器會收到兩次 SIGTERM（`timeout` 對整組送一次、腳本的 cleanup 再送一次），第二次來得快就多記一筆。`--compare` 會另外列出它，不列入判定。

`deploy/tests/test_prod1_job.py::TestWorkerDrain::test_9_stop_lets_the_running_job_finish_before_the_queue_drains`：合併樹（`77f8bdc`，`deploy/` 與基準相同）那次失敗一次，同一天其他各次都通過。原因是測試只等 socket 檔案出現就連線，而服務先 `bind`（檔案出現）才 `listen`；機器忙時連線落在兩者之間，得到 `ConnectionRefusedError`（紀錄裡有）。同樣不列入判定，修好測試前它也不再擋得住退步。

### 跳過

| 測試 | 原因 |
|---|---|
| `demo/test_demo.py::TestDemo::test_real_path` | 要設 `DEMO_REAL=1` 並載入真的 bge-m3 |
| `deploy/tests/test_os_users.py` 4 項 | 要先由操作員執行 `install.sh`（系統帳號與 systemd 單元） |

## 補件證明

補件前的全套（所有檔案都給 `DEXRAG_MVP=3`）是 1563 passed、83 failed、26 error。下面這些補件或改對執行環境後通過，屬於環境問題，已由 `SETUP` 與上述設定解決：

| 缺的東西 | 通過的測試 |
|---|---|
| `gpu_job/mvp4_out_run12`、`mvp4_requests_run12.jsonl` | `demo/test_demo.py` 的 12 項 |
| 舊索引（`index/chunks.jsonl`、`lookup.jsonl`、`embeddings/granite` 等）與不設 `DEXRAG_MVP` | `test_app`、`test_trial_ops`、`test_tiers`、`test_answer_check`、`test_llm1`、`test_llm1_host`、`test_lookup`（除 1 項） |
| `index/rerank/gte-rr`（分數、meta、`ov/ir_sha256.json`）與 3 GB 可用記憶體 | `test_e2e` 5 項、`test_ops` 的回復演練。把可用記憶體改成 1.5 GB 重現，服務以同樣的 `start_refused` 拒絕，訊息是載入模型需要 2.5 GB |
| `gpu_job/out/s2.json` | `test_llm1_host.py` 2 項 |
| `gpu_job/reason1_out` 的 12 個檔 | `eval/test_verdict_cache.py` 3 項（原本跳過） |
| `tech file` 的 3 份舊規格書（只給比對程式的測試用，不是事實依據） | `test_verify_v3.py` 7 項 |
| fastapi（改用 `deploy/.venv`） | `eval/run2/test_s5.py`、`eval/sys1` 兩個檔 |

## 測試寫死的外部路徑

`--setup` 補不了，換機器會失敗或跳過；這次沒有改測試。

| 測試 | 路徑 |
|---|---|
| `eval/h1/test_h1.py`、`eval/k1/test_k1.py`（經 `measure.py`） | `/data/Dexmart/rag/gpu_job/e1/e1/replay/matrix.jsonl` |
| `eval/flow1/test_flow1.py` | `/data/Dexmart/rag/gpu_job/flow1s2/out/matrix.jsonl` |
| `eval/e1/test_e1.py`（經 `measure.py`） | 主目錄的 `gpu_job/reader1/a2/replay/matrix.jsonl` |
| `eval/feas1/test_feas1.py`（經 `measure.py`） | 主目錄的 `gpu_job` |
| `deploy/tests/test_prod1_job.py` | `/data/Dexmart/rag-post/gpu_job/mvp3_job_demo_2997be4.*`（沒有就跳過） |
| `eval/flow1/test_job.py` | `/data/Dexmart/rag/.venv/bin/python` |

`/data/tmp/dx/cand3` 是產品索引目前唯一列名的來源，清理前要先換地方放。
