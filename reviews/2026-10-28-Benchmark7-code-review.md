# reviewer：Benchmark-7（holdout_v6）出題工具程式審核

2026-10-28，claude_2 委派（reviewer agent）。範圍：eval/bv2.py `--stage bv7`、eval/benchmark.py、test_bv7.py、/home/ben/dexmart-rag-sealed/bv7/gen7.py。

## 第 1 輪原文

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | /home/ben/dexmart-rag-sealed/bv7/gen7.py:14（及 test_bv7.py `test_gen7_writer_brief_is_gen6_plus_one_compare_sentence`） | 加進 brief 的 compare 句子跟規格引號內的原文不一樣。規格 LLM-1 item 7 是 "refer to at least one product by its model number only"，程式是 "Refer to at least one of the compared products by its model number only." | 依規格，brief 的 sha256 要在讀 dev_v5 前記進 Result；writer 一跑，這份 brief 就改不回來了。到時記下的是一份跟核准條文不同的 brief，而 test 斷言的是程式的字樣，等於把這個差異鎖死，沒在檢查規格。依 rag/CLAUDE.md，文件跟程式不一致要回報，不能自己挑一邊。 | 改用規格原文，或讓操作員核准新字樣，然後 test 改成比對規格原文。 |
| 🟡 應修 | eval/bv2.py:864、gen7.py:164 `_dev_v5()` | 只檢查 dev_v5「存在」，沒檢查它是不是 holdout_v5 原樣複製的那份。 | `eval/dev_v5.jsonl` 是 0 byte 或截斷的檔（例如複製失敗、有人 `touch`）時，plan / overlap / drop_overlap / merge 跟 samefact / neardup brief 全都照跑。same-fact 參考集就少了 dev_v5 的 168 題，CANopen pool 和 alias `prefer` 也會把 dev_v5 用過的 section 當成沒用過。結果 holdout_v6 可能重複 LLM-1 調 prompt 用的 dev_v5 事實，而且沒有任何地方會發現。 | 比對 `git hash-object eval/dev_v5.jsonl` 和 `git rev-parse HEAD:eval/holdout_v5.jsonl`（兩者都不讀內容到 stdout），或至少檢查 168 列、全部是 `ho6-`。 |
| 🟢 可選 | gen7.py:66-69（rules compare） | gen6 原本的句子 "in a few questions one or both are named by a product code name" 跟新加的句子、以及 bv2.py:576 的 bv7 check 互相矛盾。 | writer 照著寫「兩個都用 code name」的題目會被 check 擋掉，得在 5 次 check 內改寫，否則就少題。bv6 的 compare 只拿到 9/20，而 LLM-ID recall 要 compare ≥10 才能下判斷。這是規格「bv6 brief＋一句」帶來的結果，不是程式 bug。 | 在 Result 註明，或請操作員決定要不要調整那句。 |
| 🟢 可選 | eval/bv2.py `merge_bv6`（bv7 分支 1054-1059） | merge 只把 overlap verdict 當關卡，沒有任何紀錄能證明 unsupported 批次跑過 `neardup`。 | 協調者漏跑 neardup 時，跟 v2 dev / dev_v5 ABSTAIN 題近似重複的 unsupported 題照樣被 merge，沒有提示。 | 在 apply 寫入 neardup 已完成的標記，merge 檢查每個 nonanswerable 批次都有這個標記。 |

已核對（沒發現問題）：
- bv6 plan 的輸出 byte-identical。我在 scratchpad 拿 HEAD 版和工作版的 bv2.py 各跑一次 `--stage bv6 plan holdout`，plan.json、src/*.txt、corpus.txt 的 hash 和 stdout 都一樣。
- BV7 配額加總：short 60（38/22）、none 20、compare 20、alias 15、probe 15、unsupported 40（en 13）、一般題 30，合計 200，符合 item 7。
- `_overlap_pairs` 在 bv7 對所有題目（含 PJI）比對 v2 dev＋en dev＋dev_v5，ambiguous 跟 ambiguous 比、其他跟其他比。
- overlap 只作參考：只有判為 "same" 的才 drop；merge 遇到沒判、判決過期（row hash 變了）或 compared 沒涵蓋所有 partner 的列會拒絕；apply 會在寫入任何東西之前，先擋掉 compared 不完整的 verdict。
- cap 不算 `alt:`（bv2.py:605-611，HEAD 已經這樣）。
- 主執行緒的輸出只有 id 和數字。
- NEW_V5 加入 `ho7-` 只影響 lang-note 檢查。
- 測試：`pytest -q test_bv6.py test_bv7.py test_bv5.py` 36 passed，沒有 skip。
- 目前 `eval/dev_v5.jsonl` 還不存在，所以 bv7 現在會拒絕執行。

規格／程式順序問題（請操作員決定，不是要修的 finding）：規格要求 writer brief 的 sha256 在讀 dev_v5「之前」記錄。但 gen7 `writer()` 要讀 plan.json，而 bv7 的 plan 沒有 dev_v5 就拒絕（它透過 `_ref("holdout")` 讀 dev_v5 來算 `used`、CANopen pool 和 `prefer`）。如果要 hash 的是每個批次的 brief，照這份程式碼做不到這個順序；如果 hash 的是 gen7.py 或 rules 範本，就沒問題。

未檢查：dev_v5 存在後實際的 CANopen pool 大小和 alias `prefer` 清單（測試用的是空的 dev_v5，holdout_v5 我不能開）；holdout_v6 的讀取／計分 guard（屬於計分階段，不在這次 diff）；bv6 在 plan 以外（check / apply / merge）是否 byte-identical，這部分只靠 test_bv6 通過；gen7 的 brief 實際交給 agent 後的行為；其他沒點名的未提交檔案。

claude_2 處理：兩個 🟡 與 neardup 🟢 交開發子代理修正；gen6 compare 句保留（規格「bv6 brief＋一句」），驗收時記錄；brief 的 sha256 以 gen7.py 檔案（含全部 brief 範本）記錄。

## 第 2 輪原文

結論：可以合併

這是第 2 輪複審，只核對第 1 輪的四項是否修好，以及修正本身有沒有帶進新的 🔴。三項已修好，gen6 那句照決定保留，沒有新的 🔴。

| 第 1 輪項目 | 狀態 | 依據 |
|---|---|---|
| 🟡 compare 句子跟規格原文不一致 | 已修 | 句子在 /home/ben/dexmart-rag-sealed/bv7/gen7.py:14，現在是 "Refer to at least one product by its model number only."，跟規格只差句首大寫。test_bv7.py:208 也改成斷言這段文字。 |
| 🟡 dev_v5 只檢查存在 | 已修 | 兩處都會比對 dev_v5 的 git blob hash 和 `HEAD:eval/holdout_v5.jsonl`：/data/Dexmart/rag/eval/bv2.py 的 `_ref`，以及 /home/ben/dexmart-rag-sealed/bv7/gen7.py 的 `_dev_v5`（第 179 行）。`git rev-parse` 失敗時 `_head_blob` 回傳空字串，必定判為不符，所以會拒絕執行（fail-closed）。`_blob` 跟 `git hash-object` 的結果一致有測試（test_bv7.py:100），也沒有內容輸出到 stdout。 |
| 🟢 neardup 沒有強制執行 | 已修 | `apply <batch> neardup` 只接受 bv7 的 nonanswerable 批次（bv2.py:787）。apply 完會在 WORK/neardup_done.json 寫入批次 hash（id 加 question）。merge 時只要有一個 unsupported 批次缺 marker，或 hash 已經不是現在的版本，就拒絕。之後只要 samefact 或 audit 改寫了題目，hash 就會變，必須重跑 neardup。neardup 跟 samefact 現在用不同目錄，原本兩者互相覆寫同一個檔案的情境也一併沒了。 |
| 🟢 gen6 compare 那句跟 bv7 的規則矛盾 | 依決定不改 | claude_2 決定保留，在驗收時記錄。這項是 🟢，不影響結論。 |

修正本身沒有新的 🔴：新加的路徑出錯時都是拒絕執行（blob 不符、marker 缺少或過期）。

測試：`pytest -q test_bv6.py test_bv7.py test_bv5.py` 38 passed，沒有 skip。

未檢查：依第 2 輪範圍，除了上面四項和新 🔴，這輪的其餘改動沒有重審；dev_v5 實際建立後 blob 比對能不能通過（檔案目前不存在）；holdout_v6 的讀取和計分 guard；四個點名檔案以外的未提交檔案。
