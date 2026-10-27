# Benchmark-6 global PJI cap in check — code review (reviewer agent, verbatim)

## Round 1

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | /data/Dexmart/rag/eval/bv2.py:595 | `_global_cap` 只排除 `dropped`，`merge_bv6`（:897）只收 `agreed`／`adjudicated`。所以 check 會把 `unsettled`（終態，compare 會跳過、merge 不收、只上操作員 sheet）也算進上限，算法和 `cap_problems` 在 merge 的結果不一致。 | H01 有 3 題 agreed 加 1 題 unsettled 列 `pji78:3`。H05 的 adjudicator 有一題正確列了 `pji78:3`，check 判它是第 5 題、「over the cap 4」。可是 merge 時這一節只有 4 題，是允許的。adjudicator 為了讓 check 過，只能 drop 這題，或把 `pji78:3` 從 relevant 拿掉。這正是這次改動要消除的「被迫刪答案 section」。 | 計數時也排除 `unsettled`，例如 `st.get(q["id"]) not in ("dropped", "unsettled")`。之後操作員裁定改成 adjudicated 的題目，由 merge 的 `cap_problems` 擋。如果是刻意從嚴，就在 docstring 寫明，並在 brief 告訴 adjudicator 這情況不要刪 section。 |
| 🟡 應修 | /data/Dexmart/rag/eval/bv2.py:590-595 | 現在每個 batch 的 check 都會解析所有其他 holdout batch 的 draft 和 `status.json`，任一個壞掉，所有 batch 的 check 都會 crash。過濾條件沒檢查 `"id"`；`_load` 也沒擋 JSON 錯誤。 | 平行執行時，H03 的 writer 寫出一行壞掉的 JSONL，或某列少了 `id`。H01 跑 check 就在 `_global_cap` 丟 `JSONDecodeError` 或 `KeyError: 'id'`。H01 的 brief 規定「never look at other batches' files」，它沒辦法修，5 次 check 全浪費，回報時沒有一次通過。另一種情況：別的 agent 正在跑 `apply`，`_set_status` 用非原子的 `write_text` 寫 `status.json`，同時 check 讀到半個檔案，同樣會 crash。 | 讀其他 batch 時，解析失敗的檔案或列直接略過，過濾條件加上 `"id" in q`，並在 check 檔寫一行「other batch unreadable, cap not fully counted」。merge 的 `cap_problems` 仍是最後的硬性關卡。 |
| 🟢 可選 | /data/Dexmart/rag/eval/bv2.py:603 | `_safe` 用第一個 `": "` 切出 id。如果 writer 寫的 id 本身含 `": "`，後半段的訊息就對不上任何前綴，evidence 原文會完整寫進 check 檔。 | 例如 id 寫成 `ho6-H01-01: a`，又有 evidence 不符：`m` 變成 `a: evidence '…原文…' not in …`，四個分支都不命中，原文進了 `WORK/check/<b>.txt`。 | 改用 `re.search(r": (evidence |doc_form |section_title |identifiers )", e)` 找訊息的起點，不要靠第一個 `": "`。 |
| 🟢 可選 | /data/Dexmart/rag/eval/benchmark.py:138-142,164; /data/Dexmart/rag/eval/benchmark.py:201; /data/Dexmart/rag/eval/bv2.py:537 | `_safe` 沒處理以下訊息，它們會原樣引用 writer 打的值：`category X`、`answerability X`、`expected_gate X`、`unknown product X`、`lang note [...]`、`ref note [...]`。 | writer 把欄位寫錯位置，例如把 answer_key 文字填進 `expected_gate`，check 檔就出現 `ho6-H02-03: expected_gate 額定電流為 6 A`，答案文字進了檔案。 | 這幾種訊息也只留欄位名，或只在值屬於合法集合時才印出值。 |

其餘查核結果：
- 上限算法：已讀 `cap_problems` 和 `_global_cap`。兩者都只算 `ref:short|none|compare` 的 PJI section，`alias` 不算；check 計入的題目集合包含 merge 的集合，所以每個 batch 的 check 都通過時，merge 不會超過 4。`merge_bv6`（:908-909）仍把 `capp` 併入 errs，超過上限就回傳 1；`test_bv6_cap_in_merge` 仍在測這件事。
- stdout：bv6 的 batch 全是 `set: holdout`，所以 check 只印 id，不會走 `:633` 的 dev 分支。新增的例外訊息（KeyError、JSONDecodeError）只帶 key 名稱或位置，不帶內容。
- `_safe` 已涵蓋的訊息：`evidence … not in`、`evidence shorter than`、`doc_form`、`identifiers not written`、`section_title`；用 `rindex` 定位，值裡含同樣字串也不會切錯。`protocol names` 只會印固定集合裡的名稱，安全。
- gen6：和 .orig 的差異只有 5 處 brief 文字，沒有新增 57／78／106 加指稱詞、指稱詞列舉、`short_refs` 或「數字＋指稱詞」。`selfcheck` 沒改；writer brief 仍有「never look at other batches' files」。
- 測試：`test_bv6.py` 11 passed（離線）。

未檢查：/home/ben/dexmart-rag-sealed/ 底下除了 gen6.py 和 .orig 以外的檔案（plan.json、drafts、status.json 的實際內容）；eval/holdout_v3.jsonl、holdout_v4.jsonl；平行 agent 實際的執行時序；`compare`、`apply` 和 sheet 流程裡 unsettled 後續怎麼處理（只看了程式碼路徑）。

## Round 2

結論：可以合併

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| — | — | 沒發現問題 | — | — |

第一輪的四項都已修好，修正本身沒有帶來新的 🔴：

1. 🟡 unsettled 被計入上限：已修好。`/data/Dexmart/rag/eval/bv2.py` 的 `_global_cap` 現在排除 `dropped` 和 `unsettled`，跟 `merge_bv6` 只收 `agreed`／`adjudicated` 的計數一致。還在等驗證的題目仍會計入，這是從嚴的方向，最後由 merge 的 `cap_problems` 把關。
2. 🟡 其他 batch 檔案讀不了時 crash：已修好。
   - 每一行都分開 try。JSON 壞掉、讀到的不是 dict、少了 `id`／`notes`／`relevant` 的行會跳過，同一檔其他正常的行照樣計入。
   - 被跳過的 batch 會在 check 檔寫一行「other batch unreadable, cap not fully counted: <batch>」，只有 batch 名稱，不含任何內容，也不印到 stdout。
   - `status.json` 讀到一半壞掉時會重試一次，失敗就當成空的。後果只是多算一些題目，算法更嚴，不會 crash。
   - `_set_status` 改成先寫 tmp 檔再 `os.replace`，同一目錄下這個換檔是原子的。
3. 🟢 id 含 `": "` 時 `_safe` 切錯：已修好。改用 `_QUOTING` 依已知的訊息開頭定位。我追了幾種 id 或 doc_id 本身含「: evidence」「: category」的寫法，最後不是只留欄位名，就是靠 `rindex` 去掉被引用的值，沒有原文漏出。
4. 🟢 `category`、`answerability`、`expected_gate`、`unknown product`、`lang note`、`ref note` 引用 writer 打的值：已修好。
   - 值不在合法集合時只留欄位名，`unknown product` 一律只留欄位名。
   - `_legal` 只放行「單一個合法字」或「全是合法字的 list repr」，所以夾帶其他文字的值過不了。
   - `lang note` 和 `ref note` 的值來自 `notes.split()`，不含空格，用 `rindex` 切尾段不會切錯。

另外，「validate 乾淨時才跑全域上限」和第一輪的流程一樣（以前也在 `errs or …` 之後），不是新行為。`test_bv6.py`：12 passed（離線）。

未檢查：/home/ben/dexmart-rag-sealed/ 底下的實際檔案；平行 agent 真實的執行時序；用 `python3 -O` 或設了 `PYTHONOPTIMIZE` 執行時，`_global_cap` 裡用 `assert` 寫的過濾會失效（brief 的指令沒有用 -O，照規則這輪不列新 🟢）；這一輪沒有重新審 gen6.py 和這次改動的其他部分。
