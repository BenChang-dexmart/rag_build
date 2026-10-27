# Filter-2 detector and plumbing — code review (reviewer agent, verbatim)

## Round 1

結論：需要修改

沒有 🔴，有 2 個 🟡。

**檢查結果**
- `test_filter2.py`：26 passed。
- `filter2_routes()` 我寫到 scratchpad，沒有覆寫 repo 內的檔，再跟 `eval/results/Filter2_routes.json` 比，`cmp` 結果 IDENTICAL。內容是 new_routes 25，harmful、off_label、partial、rerouted 都是 0，label_gaps 只有 en-030 和 en-069。
- 偵測器另外試了 46 個句子。每一句的 lane analyzer 路由（`ROUTE_SWITCHES` 子集）都和 `Analyzer(F2_SWITCHES)` 一致，所以 BM25、Dense、Scored 三種 lane 的路由相同，`Fused` 的路由也一致。
- `gpu.py` 的六個入口都只透過 `lane_obj(m, chunks, sw)` 建 lane，沒有寫死 `DEFAULT` 的 helper。
- 沒有加 `#product:` term：test 比對了 `terms`，`BM25.terms` 只有 `bare_model` 會加。
- `short_ref` 關閉時：`Analyzer`、`route`、`names_product`、`gate_features` 的預設行為我逐行讀過，沒有改變。
- `freeze_committed(keys=)` 的語意沒問題：工作區的檔要含全部 key，而且 `diff HEAD` 要乾淨，兩者合起來等於已 commit 的內容含有這些 key。
- freeze part 1 檔已存在時會拒絕寫入。
- 五個實作選擇：
  - (1)「alias 範圍內的數字排除」是規格正例 `PJI78 跟 57 那顆` 逼出來的，否則這句會被放棄。
  - (3) 分隔符的空白規則：規格沒有寫，試過的句子結果都合理。
  - (5) 依檔案分語言：v2 dev 300 題的 `bv2._lang` 全部是 `?`，只能依檔案分。
  - (2) 見下表第一列。
  - (4) 見下表 🟢 那一列。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | `/data/Dexmart/rag/retrieve.py:226`、`/data/Dexmart/rag/test_filter2.py:34` | 選擇 (2)「有的觸發、有的沒觸發才算 abandoned」和規格不一致。規格 item 9 把 "the 78 and 0x57 drive" 列為 abandoned，2(b) 也寫沒觸發的情況要「counted as abandoned」。測試卻放寬成 `in ("abandoned", None)`，等於沒有驗這個向量。 | "the 78 and 0x57 drive"、`57 和 PJI78 那顆`、`57 and pji78 joint` 的 status 都是 `None`。這幾句正是 abandoned 計數要抓的「只認出一半的比較題」，結果沒有計入。到 holdout 時 abandoned 會少算（路由本身不受影響）。 | 文件和程式不一致，依 `rag/CLAUDE.md` 要回報給操作員決定，不能自己選一邊。定義必須讓規格列的向量都成立（有定義可以做到），測試改成斷言固定的值。這要在 freeze part 1 之前定案。 |
| 🟡 應修 | `/data/Dexmart/rag/test_filter2.py`（整個檔） | 規格 item 1 寫「GPU1.json、GPU1_v4.json、B1.json、Gate_fit.json、Gate.json stay byte-identical (tests)」，item 9 也列了這些 byte-identical 測試和 `--gate`。這次改動沒有加任何一個。`test_rag.py:3025` 只檢查 Gate.json 和 Gate_fit.json 彼此一致，不會重跑後和已 commit 的檔比。現有測試也沒有拿 `gpu._hash(run_gpu1())` 去和 `results_sha256` 6527061f… 比。 | 以後若有人改了 `Analyzer.route` 或 `names_product`，使 `short_ref` 關閉時的預設路徑路由改變，現有測試抓不到。GPU-1 和 Gate 的凍結結果會默默失效。 | 補上規格列的 byte-identical 測試。和 S5a 有關的 `--gpu1` 那條可以等 S5a 再做。 |
| 🟢 可選 | `/data/Dexmart/rag/gpu.py:1259` | `write_f2_freeze1` 沒檢查工作區是否乾淨就記下 `git rev-parse HEAD`。GPU-1 的 `write_freeze` 也沒有這個檢查。另外 `detector_hash` 沒有涵蓋 `Analyzer.__init__`，也就是 `_numbers` 和 `_sr_word` 的建法。 | 現在 `retrieve.py`、`gpu.py` 尚未 commit，`short_refs.json` 未追蹤。這時跑 `--f2-freeze1`，`commit` 會記成 806b238，那個 commit 裡還沒有偵測器。 | 加 `git status --porcelain retrieve.py gpu.py short_refs.json` 檢查，有輸出就拒絕寫入。或者至少先 commit 程式碼再跑 freeze。 |

**依規格的行為（不是問題，列進驗收清單給操作員看）：**
- 「的」只排除後面接 時候、話、範圍 的情況，所以這幾種 CANopen 寫法都會觸發：`站號 57 的 SDO 怎麼讀`、`Node ID 57 的設定`、`把 Node ID 設成 57 的步驟`、`1 到 106 的值`、"node 78 drive"、"set node 57 drive to op"。
  - 影響有限：canopen 的 251 個 chunk、mit 的 18 個 chunk 都沒有 `product_id`，一定會保留，只會濾掉另外兩顆 PJI 的 chunk。
  - 但 `names_product` 會變成 True，這些題就不會 CLARIFY。
  - holdout 的 `ref:probe` 會量到這件事。
- `Node ID 設成 57 的 時候`（「的」後面有空白）會觸發，符合規格「directly followed」的字面意思。
- `57，78 馬達`：NFKC 會把全形逗號轉成 `,`，於是 78 不算 standalone，結果沒有路由。這是規格的反例 `15,106 的` 逼出來的，對 `ref:compare` 的召回會有損失。
- 兩個以上的空白（`the 57  drive`）不會觸發，因為 `normalize` 不會合併空白。

需上機確認：無（這次不涉及硬體）。

未檢查：
- `short_ref` 關閉時 GPU1.json、Gate_fit.json、Gate.json、B1.json 實際重跑的 byte-identity：只有讀程式碼，沒有重跑，因為重跑會讀到不能開的 holdout。
- 完整測試套件（依指示沒跑；開發者回報 241 passed）。
- `retrieve.py:2155`、`2319` 呼叫 `gate_features` 時沒傳 `switches`：屬於 Gate refit 的範圍。
- `eval/bv2.py`、`test_bv6.py`、`benchmark.NEW_V5`（不同的改動）。
- S5a、Gate refit、item 10。

我的探測腳本：/data/tmp/claude-1000/-data-Dexmart-rag/be996952-3b8b-43fe-a3ff-91ac8c0e127d/scratchpad/probe.py

## Round 2

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 沒發現問題 | | 修正本身沒有帶進新的 🔴 | | |

**第一輪 findings 逐項狀態**

1. 🟡 abandoned 的定義（`/data/Dexmart/rag/retrieve.py` `detect_short_refs`；`/data/Dexmart/rag/test_filter2.py` `test_negatives`、`test_abandoned`）：**已修正**
   - 現在的判定：某個出現在 alias 範圍外的 registry 數字「看起來像指稱」，也就是後面接了指稱詞，或經由分隔符接到一個看起來像指稱的數字或 alias，而且並非每個數字都觸發，就算 `abandoned`。
   - 我實際跑出來的結果：
     - `"the 78 and 0x57 drive"`、`"How does the 78 differ from the 57 joint?"`、`"57 and pji78 joint"`、`57 和 PJI78 那顆` 都是 `abandoned`。
     - `57 mm` 和單獨的 `57` 是 `None`。
     - 測試改用完整的 dict `==` 斷言。
   - 路由沒有變。我在 scratchpad 跑 `filter2_routes(fused=False)`，結果和 `eval/results/Filter2_routes.json` 除了 `fused_top50_changed` 以外完全相同。計數：new_routes 25，rerouted、harmful、off_label、partial 都是 0，label_gaps 2，abandoned_ids 1（ho2-035）。
   - 有一處列給操作員看：規格 2(b) 字面寫的是「否則丟棄（counted as abandoned）」，照字面 `57 mm`、單獨 `57` 也算 abandoned。現在的較窄定義是 claude_2 的解讀（docstring 有記），應列入驗收清單。這只影響回報的計數，不影響路由。

2. 🟡 byte-identical 測試：**部分修正**
   - 已補上三個測試，都用 `RAG_SLOW=1` 保護：
     - `test_b1_byte_identical`
     - `test_gate_byte_identical`：照抄 `run_gate` 的 fresh fit 加上報告流程，沒有直接呼叫 `--gate`。我讀過 `gate_collect`、`gate_report`，兩者都沒有讀 `GATE_FIT`，也沒有呼叫 git，所以 monkeypatch 到 tmp 路徑不會改變輸出。
     - `test_gpu1_hash_equals_freeze`
   - 缺的是 `GPU1_v4.json`。規格 item 1 明列「GPU1.json, GPU1_v4.json, B1.json, Gate_fit.json and Gate.json stay byte-identical (tests)」，第一輪的問題欄也列了它；第一輪只同意 S5a 的 `--gpu1` 可以延後，沒有同意 v4 延後。
   - `gpu.run_v4` 沒有「檔案已存在就拒絕」的保護（`gpu.py:1501` 直接寫檔），所以技術上可以寫一個 slow 測試。但這個測試要重新讀已計分過的 sealed holdout_v4。要補測試，還是把這條改成操作員決定，由主線或操作員定；在這之前不算已修正。

3. 🟢 freeze 的 dirty 檢查與 hash 範圍（`/data/Dexmart/rag/gpu.py` `write_f2_freeze1`、`detector_hash`）：**已修正**
   - `git status --porcelain` 檢查涵蓋 `retrieve.py`、`gpu.py`、`short_refs.json`（未追蹤時顯示 `??`，也會擋）和 `eval/benchmark.py`。我實際跑了這條指令，目前四個都有輸出，所以現在跑 `--f2-freeze1` 會被拒絕。
   - `detector_hash` 已加入 `Analyzer.__init__`。
   - 測試走過 dirty 分支（monkeypatch），也驗了常數改變時 hash 會跟著變。

**ho2-035 是否符合規格 2(b)**
- 題目原文是「我想外接電磁煞車，57 那顆的煞車線…」。
- 規格 2(b) 在 normalise 之後的 query 上判定。NFKC 把全形「，」轉成 `,`，而 `,` 在「前面不得緊接」的字元集合裡，所以 57 不是 standalone，也就不觸發。
- 後面接了「那顆」，屬於「看起來像指稱但沒有全部觸發」，所以是 `abandoned`。不論照規格字面還是照現行定義，都符合。
- 路由前後都是 `[]`，B2-adopted 也是 `[]`。
- 代價：這題標了 `entities.products: [pji57]`、`forbidden_products: [pji78, pji106]`，卻一直沒有路由，可能算進 Contamination@6 的混入。原因和第一輪的 `57，78 馬達` 相同：規格的反例 `15,106 的` 逼出了 `,` 這條規則。
- 要不要改規則（例如只有 `,` 前面是數字時才排除），是操作員決定。如果要改，要先改 MILESTONES 條文並註明日期，而且必須在 `--f2-freeze1`（detector hash 會固定下來）和看到任何 dev 分數（2(d)）之前完成。

測試：`test_filter2.py` 28 passed，3 skipped（slow）。

需上機確認：無（這次不涉及硬體）。

未檢查：
- `RAG_SLOW=1` 的三個 slow 測試只讀了程式，沒有跑（6 GB 記憶體，依指示）。
- `GPU1_v4.json` 的重跑。
- `filter2_fused`（dense lane）的重算。
- 完整測試套件。
- holdout_v3、holdout_v4 和 sealed 目錄依指示沒有開。
- 第一輪以外的新 🟡、🟢 依 follow-up 規則不審。

我的探測腳本：/data/tmp/claude-1000/-data-Dexmart-rag/be996952-3b8b-43fe-a3ff-91ac8c0e127d/scratchpad/probe2.py

## Round 3 (2026-10-28; comma variant, item 10, S5a code, Gate refit, --filter2, --filter2-v5, freeze part 2)

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | `/data/Dexmart/rag/retrieve.py` `run_filter2_v5`（`qs = gpu.v5_questions()` 在讀 `p2["dev_verdict"]` 之前） | 兩條路徑都沒有 dev met 時，程式不會拒絕執行。 | 兩條路徑都「not met」，part 2 也照常 commit（`write_f2_freeze2` 不擋）。之後有人跑 `python3 retrieve.py --filter2-v5`：程式讀進 holdout_v5，用 holdout 標籤算出 `f2_detector`（偵測器的 recall／precision），再寫出 `Filter2_v5.json`。這違反 item 4「neither path meets dev → the holdout stays sealed for the next attempt」。而且檔案一旦存在，下一次嘗試會被「exists」擋住。現有測試只測了一條 met、一條 not met 的情況。 | 在 `v5_questions()` 之前先讀 part 2，沒有任何 `"dev met"` 就 `SystemExit`。補一個 neither-met 的 toy 測試，斷言 `v5_questions` 沒被呼叫、檔案沒產生。 |
| 🟡 應修 | `/data/Dexmart/rag/retrieve.py` `f2_row`（`named = sum(per) / len(per)`）、`f2_targets` `b["named_share"]` | (b) 的第二條判準用「每題命名產品裡，有證據的比例」（0、0.5、1）。規格括號寫的是「every named product has evidence in the top 6」，也就是全部命名產品都要有證據，每題 0 或 1。兩種定義會給出不同的判定。 | 兩題的例子：Q2 在 ref 下 [A✓,B✓]、new 下 [A✓,B✗]；Q3 在 ref 下 [✗,✗]、new 下 [A✓,B✗]。用比例算：worse 1、better 1，判定 met。用「全部都有」算：worse 1、better 0，判定 not met。也就是說，同一份資料用比例定義會讓 dev 目標放寬到判定 met。 | 規格和程式不一致，依 `rag/CLAUDE.md` 要回報操作員，不能自己選一邊。最省事的做法：兩種都算出來，判定用規格括號的「全部都有」版本，比例版本只列在旁邊。必須在 freeze part 1 之前定案。 |
| 🟢 可選 | `/data/Dexmart/rag/retrieve.py` `run_filter2`、`/data/Dexmart/rag/gpu.py` `write_f2_freeze2`、`s5a_pairs` | part 1 記下的 `short_refs_sha256`、`detector_sha256`、`commit`，之後沒有任何地方再拿來比對。 | 看過 S5a 的 dev 分數後改了 `short_refs.json`，再刪掉 `Gate_fit_*.json` 重跑 `--filter2`，part 2 照樣寫得進去。holdout 會用一個沒凍結的偵測器去評分，程式不會報錯。 | 在上面三個地方比對 `detector_hash()` 和 `_hash(short_refs)` 是否等於 part 1，不同就拒絕。 |
| 🟢 可選 | `/data/Dexmart/rag/gpu.py` `s5a_merge`（先 `gpu_append`，後寫 `s5a_keys.txt`） | 兩次寫入的順序會讓 GPU1.json 的保護失效。 | 兩次寫入之間中斷（例如 Ctrl-C 或磁碟滿），分數已經 append 進去，key 還沒記下。重跑時 `have` 已含這些分數，所以 key 永遠不會補記。這時只要其中有 `t=1`（被截斷）的組，`run_gpu1` 的 `truncation.rerank_pairs` 就會變，GPU1.json 不再 byte-identical。 | 先寫 key，再 append 分數。或者 key 改用「`want` 中出現在本機 store 的組」來記，不要用本次 append 的 rows。 |
| 🟢 可選 | `/data/Dexmart/rag/retrieve.py` `f2_detector` `rec` | `ref:compare` 允許兩個產品都用 alias 命名，這種題沒有裸數字，偵測器 status 是 `None`，會被算成 recall 失敗。 | 例如「PJI57 跟 PJI78 差在哪」：路由完整，卻讓 `compare|zh` 的 recall 被低估。 | 只對含裸數字的題計 recall，或者改成「route ⊇ entities」並另外標明。 |

本輪重點逐項確認：
- Round 2 的 `GPU1_v4.json`：已補 `test_gpu1_v4_byte_identical`（RAG_SLOW）。`run_v4` 寫檔用的是模組全域變數 `GPU1_V4`，monkeypatch 有效，不會蓋到已 commit 的檔。只讀過程式，沒有跑。
- GPU1.json 在 S5a 之後是否 byte-identical：
  - 讀過 `run_gpu1`：rr／rrf 只查固定的 first-stage top N。
  - `abstention_auc` 用的是已經存好的 granite-base 組；`ceiling` 本來就已算出（EH6 0.9464）。新增的組不會讓任何「pairs missing」分支翻轉。
  - 唯一會受影響的是 truncation 計數，已用 `s5a_keys` 排除（順序風險見上表）。
- 封存資料：
  - `HOLDOUT_V5` 的讀取點只有 `gpu.v5_questions`，`gpu-sealed-v5` 的讀取點只有 `load_v5_scores`，兩處都要求 part1＋part2 已 commit。
  - not-met 路徑不會讀 sealed store。
  - not-met 時仍會讀 holdout 本身，見第一條 🟡。
- S5a 送到主機的文字：
  - `s5a_questions` 只含 BENCH_V2＋BENCH_EN。
  - `gpu_pack.sh s5a` 會檢查 part 1 已 commit，且題目文字是 dev 的子集。
  - holdout 檔名會被 `\.jsonl?$` 白名單擋下。
  - 打包多帶的 `GPU1_freeze.json` 只有設定名稱和 hash。
- 合併時不會蓋掉本機 store：
  - 主機結果經 `--transform` 解到 `gpu_job/s5a_gpu/`。
  - merge 只 append 計畫內、本機還沒有的組。
  - 兩邊都經過 `store_meta` 檢查設定和 chunk 集合。
  - `want & set(got) - set(have)` 的運算子優先序結果正確。
- 逗號規則：`(?<![0-9],)` 和修訂後的 2(b) 一致。我逐一推過這些向量：「…煞車，57 那顆」觸發；"57, 78 馬達" 兩個都觸發；「57，78 馬達」、"1,57 那顆"、`15,106 的` 是 abandoned。`Filter2_routes.json` 的 counts 是 new_routes 26、abandoned 0、harmful／off-label／partial 0，和規格記載相符。
- 測試：`test_filter2.py test_gpu1.py` 跑出 68 passed、4 skipped（slow），3.8 s。

開發者的 13 項決定：caller 沒給清單，我在程式註解和 docstring 裡也找不到編號清單，以下是我從程式辨認出的 13 項，逐項判定：
1. (c) CV 的 answered rate 用 `(cv_PASS·n_PASS + cv_CLARIFY·n_CLARIFY)/(n_PASS+n_CLARIFY)`：正確。`cv()` 每個 repeat 都在全部 fold 上合併計算，所以這個線性組合是精確的，只差 4 位小數的四捨五入。
2. (b) 用比例作為 per-named-product share：和規格括號的「全部命名產品都有證據」不一致，要由操作員決定（見 🟡）。
3. (a) n = 0 算 not met：保守，符合「zero-event 證明不了 1 %」的精神。可接受，列入驗收清單。
4. 偵測器 recall = fired 而且 entities ⊆ route：用在 ref:short 合理；用在只有 alias 的 ref:compare 會低估（見 🟢）。
5. 偵測器 precision = fired 的產品 ⊆ entities：合理，probe 和 none 題觸發都算錯。
6. `V5_EXPECT` 的 cell 用 `ref|lang|expected_gate`，拿掉 doc：符合 item 5「quotas by ref × language × expected_gate」，可接受。
7. `Filter2.json` 的 route counts 放在最上層，不分路徑：analyzer 本來就和路徑無關，可接受。但 item 8 寫的是「per path … route counts」，而 `--filter2` 用 `fused=False` 跑，每條路徑的 fused top 50 變動數只出現在 `Filter2_routes.json`，要列給操作員看。
8. S5b 的 pair builder 還沒寫：可接受。寫的時候必須加上 part1＋part2 已 commit 的保護，而且只處理 dev met 的路徑。
9. abandoned 採較窄的定義（第 2 輪）：沒有變動，仍列入驗收清單。
10. GPU-1 定義的混入率 = 有 forbidden set 的可回答題，忽略 Gate：和 GPU-1 用 nanmean 的算法等價，正確。
11. reference row 的 (c) 用 fitted 值，不用 cv：只是參考列，可接受。
12. 「refit = 刪檔，限 part 2 之前」：程式沒有強制「part 2 之前」這個條件，但 `run_filter2_v5` 會比對 part 2 記下的 fit hash，所以 holdout 不會用到被換過的 fit。可接受。
13. `run_gpu1` 的 truncation 排除 `s5a_keys`：對 GPU1.json 正確，寫入順序有風險（見 🟢）。

需上機確認：
- 主機上 GNU tar 的 `--transform` 是否把 `index/gpu` 正確改名成 `gpu_job/s5a_gpu`（我沒有實際打包，也沒有在主機上跑）。

未檢查：
- RAG_SLOW 的 4 個 slow 測試只讀了程式，沒跑（6 GB 記憶體，依指示）。
- 完整測試套件。
- `gpu_pack.sh s5a` 的實際打包。
- 主機端 `s3_model` 的實際評分。
- `retrieve()` 對 PATHS 回傳 `UNAVAILABLE / OTHER_PATH`（沒有改動，沒追）。
- `filter2_fused` 的重算。
- `eval/bv2.py`、`test_bv6.py`、Benchmark-6 agent log 的內容。
- holdout_v3、holdout_v4 和 `/home/ben/dexmart-rag-sealed/` 依指示沒有開。

claude_2 decision (2026-10-28, operator delegated spec details 「照你的判斷做」): (b) follows the spec text as written — the judged share is "every named product has evidence in the top 6" (0 or 1 per question); the proportion is reported beside it only. No spec change. All five findings sent back to the developer.

## Round 4

結論：可以合併

第 3 輪的五項都已修好，修正本身沒有帶進新的 🔴；偵測器拆出 `sr_occurrences` 之後，dev 路由和 `Filter2_routes.json` 完全相同。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 沒發現問題 | | | | |

**第 3 輪五項的狀態**

1. 🟡 沒有 dev met 路徑時仍讀 holdout_v5（`/data/Dexmart/rag/retrieve.py` `run_filter2_v5`）：**已修正**
   - 現在的檢查順序：先擋 `FILTER2_V5` 已存在，再要求 `f2_committed("part1","part2")`，接著跑 `f2_check_part1()`，然後讀 part 2；只要沒有任何 `"dev met"` 就 `SystemExit`。這一切都在 `gpu.v5_questions()` 之前。
   - 新測試 `test_v5_neither_met_stays_sealed` 斷言 `v5_questions` 和 collect 都沒被呼叫，也沒有產生檔案。

2. 🟡 (b) 的判定定義（`f2_row`、`f2_targets`）：**已修正**
   - 判定改用 `named`：每個命名產品都有證據才是 1，否則 0（`float(all(per))`），對應 `b["named_all"]`，`b["met"]` 只讀它和 EH6。
   - 比例版本 `named_proportion` 只列在旁邊，不參與判定。
   - 測試用我上一輪的兩題例子，斷言 worse 1、better 0、`met is False`。
   - 依 `rag/CLAUDE.md`，這個定義是 claude_2 的決定，仍要列在操作員驗收清單。

3. 🟢 part 1 記下的值沒有再比對：**已修正**
   - `gpu.f2_check_part1` 比對 `PATHS`、`short_refs_sha256`、`detector_sha256` 三項。
   - 四處都有呼叫：`run_filter2`、`write_f2_freeze2`、`s5a_pairs`、`run_filter2_v5`，而且都在讀任何分數或 holdout 之前。
   - `commit` 沒有比對。這可以接受，因為寫 part 1 時的 dirty check 已經保證當時的程式和那個 commit 一致。

4. 🟢 `s5a_merge` 的寫入順序：**已修正**
   - 現在先寫 `s5a_keys.txt`，再 `gpu_append`。
   - 中斷時最壞的結果是記了 key 但分數沒寫進去，重跑會補上分數，key 重複一行也不影響（讀成 set）。
   - 這種多記的 key 不在 store 裡，所以 `run_gpu1` 的截斷計數不受影響，GPU1.json 不會變。

5. 🟢 alias-only 比較題拉低偵測器 recall（`f2_detector`）：**已修正**
   - recall 只算 `has_bare_number` 為真的題。
   - 兩個產品都用 alias 的 compare 題另列在 `compare_alias_only.route_covers`，也經過 `_small`（n < 8 不報）。

**修正本身的檢查**

- **重構後路由不變**：
  - `sr_occurrences` 的 regex 和 alias 範圍的排除條件，和原本寫在 `detect_short_refs` 裡的完全一樣；`_claimed` 也和原本 inline 的寫法一樣。
  - 我實際跑了 `filter2_routes(fused=False)`，結果和 `/data/Dexmart/rag/eval/results/Filter2_routes.json`（扣掉 `fused_top50_changed`）完全相同：new_routes 26、abandoned 0、rerouted、harmful、off_label、partial 都是 0、label_gaps 2。
- **`detector_hash`**：新加入 `sr_occurrences` 和 `Analyzer._claimed`。`Filter2_freeze.json` 還沒產生，所以 hash 改變不會讓任何已凍結的值失效。`has_bare_number` 不在 hash 裡，它只影響回報用的 recall，不影響路由。
- **快速測試**：`test_filter2.py test_gpu1.py` 共 73 passed、4 skipped（slow），3.7 s，和開發者回報的數字一致。

未檢查：
- RAG_SLOW 的 slow 測試沒有跑：開發者回報 47 passed，我沒重現（6 GB 記憶體，依指示）。
- `filter2_fused`（dense lane 的 `fused_top50_changed`）沒有重算。
- 完整測試套件。
- 依 follow-up 規則，五項以外的新 🟡、🟢 不審。
- holdout_v3、holdout_v4 和 `/home/ben/dexmart-rag-sealed/` 依指示沒有開。
