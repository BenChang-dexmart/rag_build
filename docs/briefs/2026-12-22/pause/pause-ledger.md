# 9-ledger 暫停紀錄（2026-12-22）

操作員暫停。分析未完成；`docs/briefs/2026-12-22/accuracy-ledger.md` 還沒寫。沒有改任何程式、repo 檔案。

## 已完成
- 逐題帳 94 題：`/data/tmp/dx/sys1/tmp-ledger/accuracy-ledger.jsonl`（含題文，不進 repo；由同資料夾 `save.py` 重建）。
- 現行 sys-next（worktree `sys1/tests`，產品程式 a895b40）用存檔的模型原始輸出在 CPU 重放：`tmp-ledger/next/dev.jsonl`、`tmp-ledger/g5replay/next/g5.jsonl`。只反映模型之後的步驟，不反映提示詞或檢索的改變。

## 用哪一份標籤
- 開發題：INT4 存檔回覆 `gpu_job/value-v1b/gate/matrix.jsonl`。文字有變的 311 題用 `value-v1b/judge/part{1,2}_{A,B}` ＋ `value-keys/key_v1.json`；轉人工與 K1 改動的題用 `gpu_job/h1b,h1c,h1d/judge`；其餘用 `docs/briefs/2026-12-17/e1/e1_labels.json`。mvp3-052、144、148、dl-022 照舊規則算誤轉。
- 重組結果（619 題）：完全正確 564、部分 26、不通過 29。564＋26＝590，公布值 593，差 3 題未查明。
- G5：`/data/gate5-sealed/run/final_labels.json`（375／400），分層參考 `check_C.jsonl`。
- demo：15:12 那輪（release c31a5801）與真人自己打的短題；只有我一人判讀，不是評分。

## 目前歸因（原因 / 題組 標籤：題數；人工歸類，未複核）
- NOT_YET_ATTRIBUTED / dev fail: 4
- NOT_YET_ATTRIBUTED / dev partial: 5
- answered_only_some_cases / demo : 1
- answered_only_some_cases / dev fail: 1
- answered_only_some_cases / dev partial: 1
- answered_only_some_cases / g5 : 4
- asked_back_not_needed / dev fail: 3
- asked_back_not_needed / g5 : 3
- attached_table_defect_fixed_later / g5 : 3
- dropped_by_check / demo : 1
- dropped_by_check / dev fail: 5
- dropped_by_check / dev partial: 8
- dropped_by_check / g5 : 5
- evidence_not_found / g5 : 2
- four_claim_cap_or_list_cut / demo : 1
- four_claim_cap_or_list_cut / dev partial: 12
- handoff_not_needed_or_wrong_table / demo : 1
- handoff_not_needed_or_wrong_table / dev fail: 5
- handoff_not_needed_or_wrong_table / g5 : 2
- manual_conflict_note_added_later / g5 : 1
- reader_said_insufficient / demo : 7
- reader_said_insufficient / dev fail: 9
- reader_said_insufficient / g5 : 5
- wrong_or_misread / demo : 2
- wrong_or_misread / dev fail: 3

未歸因：dc-030, dd-014, rq-019, ds2-030, mvp3-081, mvp3-116, g3d-010, g3d-014, g3d-018

## 目前發現
查證（存檔紀錄）：
- 開發題公布的「通過」含兩位都判 partial 的題，漏列在帳面上看不到。多數 partial 是列表題停在第 4 句（`maxItems: 4`）；demo 的 pd-18 也漏第 5 種。
- sys-next 的 `rest_of_list` 在重放中補齊 ls-001、010、012、016；ls-003、004、005、007、013、014 沒有觸發。
- 兩個以上表格列用換行接成一段引文時，核對判「quote not in passage」，但每一列都在該段：ds2-020、ls-023、真人題「LC1 CN3接角」。
- 重放中有句子被刪的共 54 題：通過 31、不通過 12、部分 8、未評 3。
- G5 076、218 在重放中仍是反問，因為存檔沒有證據；要跑檢索才知道結果。
- 不只 4 題真人提問：12-21 demo 紀錄另有約 20 題短題，例如「LC1 CN3街角」「MB-」「MOTOR-OT connectors」。
推論（未驗證）：
- 三邊都出現的是「模型說資料不足」「句子被核對刪掉」「只答部分情況」。
- redesign.md 沒單獨處理的一類是長列表被 4 句上限截斷；A2 的上限 8 也不夠 18 腳的表。
- 逐列核對多列引文，可能不改提示詞就救 ds2-020、ls-023、LC1 CN3；沒有做反例測試。

## 未做
第 2 題的 A1／A2／A3 對應題數、第 3 題（A2 影響估計與抽 20 題）、第 4 題的救題數、第 5 題的前三項排序；`--paths` 重放中途停止，沒有輸出。

## 下一步（操作員恢復後）
補未歸因的題，再做第 3 題的程式估計，然後寫 accuracy-ledger.md。
