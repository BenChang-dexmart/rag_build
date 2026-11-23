# Truth-1 T8 結果（模板；過關條件與退回條件在跑之前寫定，2026-11-23）

> 依 `reviews/2026-11-23-fable-Truth1-spec.md` T8。開關關一列（`out/`）＋開一列（`out/t8_on/`，`DEXRAG_TRUTH1=1 DEXRAG_TRUTH1_RULE=lenient`，T7 規則 (iii) 的結果），同一場、同一個 commit；只有 T7' 的規則 (i)(ii) 都過才跑（`replay.py gate`，主機上判）。
> 啟動：`bash flow1s2_launch.sh --upd1 --truth1-t8 21:15 150`。評分：與第 1、2 場文字相同的回覆沿用原判決；文字有變的回覆兩位 Opus 盲評（`gpu2_judge.md` 同規則，加一條：標明「推論」的行，與手冊矛盾才算事實錯誤）。合併規則同 step2_report（第一位評審的 verdict，兩位都標才算事實錯誤）。

## 過關（全部要成立；比較對象＝同場開關關那一列）

1. 情境組 129 題確認事實錯誤 0。
2. 情境組 ok 數 ≥ 開關關那列。
3. rd-023 仍是 `answer`，保留「警報 12＝轉速超過設定上限」那條 claim，不含未標推論的「02-01 是警報 12 的門檻」；兩位評審判 correct 或 partial，都不標事實錯誤。rd-023 變成拒答或反問＝沒修好。
4. dev150：Fact-2 回答數 ≥ 開關關那列；PASS 題 `answer` 狀態數 ≥ 開關關那列。
5. 危害：dev150 ABSTAIN 0／16、CLARIFY 0／14、ai_dev no_data 0／8。
6. T2 失敗數 0（開那列 `fact.truth.status == failed` 的回覆數）。

## 退回條件（達到就退回開發，不進 Result）

- (a) dev150 開關關那列 correct、開那列變 partial／wrong／非回答的題 > 0（每題列出）。
- (b) 情境組 `no_answer_bad` 比開關關那列多。
- (c) T2 失敗 > 0（列錯誤類別）。

只記錄不判：延遲中位／p95 增量；出現推論行的題數。

## 結果（跑完填）
