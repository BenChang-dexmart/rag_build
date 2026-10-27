# Benchmark-6 tooling (bv6) — code review (reviewer agent, verbatim)

## Round 1

結論：有阻擋問題

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 必修 | /home/ben/dexmart-rag-sealed/bv6/gen6.py:153 | samefact brief 說 ref:alias（與 short / compare / none 一起）「只和其他 bv6 drafts 比，never with dev files」。這跟主線的解讀衝突，也跟 `bv2._overlap_pairs` 衝突：bv2.py:692 把 alias 放在 `rest`，與 v2 dev + en dev 比對。 | 一題 ref:alias（例如「OMJ1 的額定電流」）和 dev 題考同一事實，但 evidence 字串不同，或不在同一 section。程式的 overlap.json 抓不到，agent 又被禁止讀 dev，於是同事實題併進 holdout_v5，違反 Benchmark-5 的同事實規則。Benchmark-5 的紀錄寫著「122 題由程式標出，more by the agents」，可見 agent 這一關確實會多抓到題目。 | 把 alias 從這句移除。alias 批次要讀兩個 dev 檔，跟 CANopen / MIT / cross 一樣。 |
| 🔴 必修 | gen6.py:150-157（`samefact(group)`） | 一個 group 可以混入 PJI 辨識批次（short / compare / none）和一般批次。brief 叫 agent 讀 `{R}/eval/benchmark_v2_dev.jsonl` 和 `_en.jsonl`，接著用「same way of naming the product」改寫題目。`selfcheck` 只掃 brief 文字，看不到 brief 指向的檔案。 | 例如 `gen6.py samefact ho6-H01 <canopen 批次>`。我實測 dev 有 36 題含「57/78/106＋指稱詞」。agent 讀過這些，再改寫 ref:short 題，指稱詞範例就漏進 v5 的寫題端，違反「no example with a reference word」。 | `samefact()` 拒絕把 short/compare/none 批次和其他批次放在同一 group。PJI 辨識批次 group 的 brief 完全不出現 dev 路徑。修好第一列後 alias 會讀 dev，所以 alias 也不可和 short/compare/none 同組。 |
| 🔴 必修 | eval/bv2.py:536-539；test_bv6.py:154 | ref:short 只檢查「自己產品的 alias」和「自己的數字」，不擋第二個產品。實測 `57 跟 78 哪個電流大` 回傳 `[]`。測試還明文斷言 `57 比 OMS1 大嗎` 要通過。spec 寫的是「names exactly one product」。 | 這題標 short，products=[pji57]，forbidden=[pji78, pji106]。偵測器取 alias 與短指稱的聯集，把 pji78 也路由進來，pji78 的 chunk 進 top 6，就被算成 Contamination（目標 (a)）。但題目本來就點名了 pji78，標籤錯，混入率被灌高。 | short 題出現其他產品的 alias，或其他兩個 PJI 號碼，就拒收。改掉 test_bv6.py:154 的斷言。 |
| 🟡 應修 | eval/bv2.py:692-697 | bv6 的同事實分組是互斥的：short/compare 只互比，alias/cross/probe 只在 `rest` 內比。v5 內部 short↔alias、compare↔cross 從不比對。實測一題 short 和一題 alias 用完全相同的 evidence（pji57:1），`_overlap_pairs` 回傳 `[]`。 | 同一事實在 v5 出現兩次，一題 alias、一題 short，程式不標。spec 寫「PJI product-identification questions only inside v5」，v5 內部重複應該被抓。 | 加上 `benchmark.overlap(pji_non_ambiguous, rest)`（rest 內不含 dev 題）。 |
| 🟡 應修 | eval/bv2.py:543-549 | ref:none 只擋 alias，不擋裸數字。實測 `57 的額定電流是多少` 標 none 回傳 `[]`。 | 標 CLARIFY 的題目其實點名了產品。偵測器觸發、Gate PASS，(c) 被算成損失。只有 audit agent 這一關會擋。 | 加上 `any(_has_number(q["question"], n) for n in BV6_NUM.values())` 就拒收。 |
| 🟡 應修 | eval/bv2.py:1009-1010；test_bv6.py:336-339 | bv6 拒絕 `sample` / `sheet`（訊息寫「Benchmark-6 operator sample is skipped」），但 Filter-2 item 5 寫「the operator sheet goes to `/home/ben/dexmart-rag-sealed/`」。spec 沒說 v5 跳過抽樣。 | 照 spec 跑 `sheet` 會直接 SystemExit。spec 與 code 不一致（CLAUDE.md 要求明確回報，不自行選一版）。 | 列給操作員決定：跳過（改 spec），或把 sample/sheet 改寫成 bv6 版。現在的版本讀 HOLDOUT_V2/V3，不能直接放行。 |
| 🟢 可選 | eval/bv2.py:540-542, 553 | ref:compare 不檢查兩個產品都有在題目裡點名；ref:alias 不檢查題目真的含 alias。實測「這兩款哪個電流大」（compare）、`57 的額定電流`（alias）都回傳 `[]`。 | 用裸數字寫成的 alias 題不受 4 題上限限制，也不算進 short 的偵測器 recall。 | compare：每個產品要有 alias 或自己的數字。alias：`_names_alias(question, product)` 必須為真。 |
| 🟢 可選 | gen6.py:16-27, 107 | `selfcheck` 只抓「數字＋0/1 個 ASCII 空格＋詞」，以及兩個字面字串。抓不到不帶數字的詞表（如「那顆、這顆」）、規則改寫、全形空格或連字號（`57-drive`）。writer brief 開頭的「motor drives and joint modules」已經帶出 6 個英文指稱詞裡的 4 個（drive / motor / joint / module）。 | 現在的模板沒有詞表。但以後改 brief 時，詞表可以通過 selfcheck；開頭那句也可能讓 writer 偏向寫出會觸發的英文詞，holdout 的偵測器 recall 偏樂觀。 | selfcheck 另外拒收「兩個以上指稱詞並列」的寫法；開頭改成不帶這些詞的中性產品描述。 |

已確認沒問題的項目：
- **4 題上限在建構時就成立**：`_deal_slots` 每個 section 只發 4 次 slot；`check` 逐批檢查 slot 預算，沒有 slot 的 section 預算為 0；`merge_bv6` 用 `cap_problems` 對 short/none/compare 再檢查一次，alias 不計，符合主線解讀。`cap_problems` 的 docstring 寫有 alias，但程式不計 alias，只是文字不一致。
- **`v5_expect.json`**：以 `ref|lang|gate|doc` 計數，經 toy 測試驗過。merge 有錯誤時照樣寫檔，這和 `merge_bv5` 的做法相同，不算 finding。
- **bv2/bv4/bv5 行為不變**：bv6 的改動都以 STAGE 為條件；bv5 只有拒絕訊息的文字變了。`NEW_V5` 加入 `ho6-` 之後，`bv2_problems` 才會對 ho6 id 檢查 lang 和 evidence；不加的話 ho6 題整個被跳過，所以這個改動是必要的。
- **測試**：`pytest -q test_bv6.py test_bv5.py` 19 passed。

需上機確認：無（這批改動不涉及硬體）。

未檢查：未來 `V5_EXPECT` 計分器要能只從 jsonl 重建 `doc` 欄（目前取自 plan 的批次值 `pji` / `cross` / `-`），計分器還沒寫，無從檢查；`eval/benchmark.py` 中 `NEW_V5` 以外的改動、`retrieve.py`、`gpu.py`（依指示略過）；holdout_v3/v4 與封存目錄內 `gen6.py` 以外的檔案；實際 agent 執行流程。

## Round 2

結論：可以合併

第一輪的 8 項都已修好，修正本身沒有帶進新的 🔴。`PYTHONPATH=$PWD/.venv/lib/python3.14/site-packages python3 -m pytest -q test_bv6.py test_bv5.py`：19 passed。第一輪的失敗情境我都在程式內重跑過一次，不寫任何檔案。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| — | — | 沒發現問題 | — | — |

逐項狀態：
1. 🔴 alias 的 samefact 不讀 dev：已修好。只要 group 裡有非辨識批次（含 alias），brief 就會給出 `{R}/eval/benchmark_v2_dev.jsonl` 和 `_en.jsonl` 兩個路徑，見 /home/ben/dexmart-rag-sealed/bv6/gen6.py 的 `samefact()`。這和 `_overlap_pairs` 讓 alias 跟 dev 比對的做法一致。
2. 🔴 混合 group 讓 dev 內容漏給辨識題的改寫者：已修好。只要 group 同時有 `IDENT = ("short", "compare", "none")` 批次和其他批次，`samefact()` 就 `raise ValueError`。純辨識 group 的 brief 不含任何 dev 路徑。
3. 🔴 ref:short 收第二個產品：已修好。新增 `_names_other`（eval/bv2.py），其他產品的 alias 或號碼都會拒收。實測 `57 跟 78 哪個電流大` 被擋（「names a second product」）。test_bv6.py:154 也改成斷言拒收。
4. 🟡 v5 內辨識題沒跟其他題比對：已修好。加了 `benchmark.overlap(ident, rest)`。實測 short 和 alias 用同一段 evidence，會回報 `ho6-H01-01: ho6-H20-01`，而且這組比對不碰 dev。
5. 🟡 ref:none 收裸數字：已修好。題目裡出現 57、78 或 106 任一個就拒收。實測 `57 的額定電流是多少` 被擋。
6. 🟡 sample/sheet 和 spec 不一致：已處理到要求的程度。bv6 仍然拒絕執行，錯誤訊息會說明 spec 和 code 不一致、由操作員決定。這一項本身還是要交給操作員裁決。
7. 🟢 compare 和 alias 沒檢查點名：已修好。實測「這兩款哪個電流大」（compare）和 `57 的額定電流`（alias）都被擋。
8. 🟢 selfcheck 範圍太窄、writer brief 開頭句帶指稱詞：已修好。實測 `那顆、這顆`、`57-drive`、`57　那顆`（全形空格）、`drive, joint or module` 都被拒。writer brief 開頭改成「Dexmart robot servo products」。用真實 registry 跑測試時，五種 role 的 brief 都能建出來，沒有被誤擋。

需上機確認：無（這次改動不涉及硬體）。

未檢查：實際 agent 執行流程；封存目錄裡 gen6.py 以外的檔案；holdout_v3/v4；`eval/benchmark.py` 中 `NEW_V5` 以外的改動，以及 `retrieve.py`、`gpu.py`（依指示略過）；未來 `V5_EXPECT` 計分器能否只從 jsonl 重建 `doc` 欄（計分器還沒寫）。
