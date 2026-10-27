# Filter-2 item 5 (Benchmark-6 holdout_v5) — rag-reviewer before scoring (verbatim)

結論：有條件通過
審核範圍：Filter-2 item 5（Benchmark-6, sealed holdout_v5，計分前）；`/data/Dexmart/rag/eval/bv2.py`（bv6 路徑：`bv6_problems`、`cap_problems`、`_global_cap`、`merge_bv6`、`_overlap_pairs`、sample/sheet 拒絕）、`/data/Dexmart/rag/retrieve.py`（`V5_EXPECT`、`v5_counts`、`--filter2-v5` 守門）、`/data/Dexmart/rag/eval/benchmark.py`（`NEW_V5`、`overlap`）、`/data/Dexmart/rag/test_bv6.py`、`test_filter2.py`（v5 部分）、四份 reviews、`docs/MILESTONES.md` Filter-2 item 5 與 Result、`/home/ben/dexmart-rag-sealed/bv6/gen6.py`（含 .orig diff）、`briefs/restore-round2.txt`、`v5_expect.json`、`overlap.json`。`eval/holdout_v5.jsonl` 只以程式讀取並輸出計數，未看任何題目、答案或 evidence 文字。

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| 1 | `eval/holdout_v5.jsonl`, ids `ho6-NNN`, about 200 | ⚠️ | `wc -l` 168；ids 唯一、全部 `ho6-\d{3}`、ho6-001..168 |
| 2 | written by agents that see only the documents…Sonnet writers per section, blind verifier, adjudicator, audit of every CLARIFY and unsupported label | ✅ | agent-log:3,13,28,43（audit 22 題 = none 8 + unsupported 14，與合併後 cell 數一致）；gen6.py:115 writer 禁開 `{R}` 下任何檔；verifier 只讀 blind/ 與 corpus.txt |
| 3 | the main thread sees ids and counts only | ✅ | agent-log:47 列出所有讀取（states、batch metadata、ids、counts、一個空 check 檔） |
| 4 | the operator sheet goes to `/home/ben/dexmart-rag-sealed/` | ❌ | bv2.py:1116 在 bv6 對 `sample`/`sheet` 直接 `SystemExit`；`ls /home/ben/dexmart-rag-sealed/` 無 Benchmark-6 sheet；MILESTONES:791 (7) 自承未產出 |
| 5 | Same-fact pass…CANopen, MIT and cross against v2 dev and en dev; PJI product-identification questions only inside v5 | ✅ | 依 bv2.py:795-803 的 bv6 規則重算 `benchmark.overlap` → 0 pairs（dev ref 225 題） |
| 6 | at most 4 questions per section | ✅（字面） | `cap_problems(rows)` → 0 問題，37 個 PJI section，最大 4，7 個達上限，0 超過 |
| 7 | `ref:short` about 55 (zh 35, en 20) | ✅ | 52（zh 32, en 20） |
| 8 | `ref:none` about 25 (zh 15, en 10) | ❌ | 8（zh 5, en 3），32 % |
| 9 | `ref:compare` about 20 (zh 13, en 7) | ⚠️ | 9（zh 5, en 4），45 % |
| 10 | each PJI document 8 by alias；CANopen about 45, MIT 10, cross 6；about 12 `ref:probe`；`unsupported` 15；zh : en about 2 : 1 | ✅ | alias 24（每文件 8）；一般 PASS 49 + probe 12 = 61（v5_expect.json：canopen 35+10 probe、mit 8+2 probe、cross 6）；unsupported 14；一般 PASS zh:en 32:17 |
| 11 | No `escalation`, no `known_errata` | ✅ | category/answerability 計數無此二類；`bv6_problems` 0 |
| 12 | 各 ref 的標籤規則（short 一產品＋另二 forbidden；none CLARIFY、無 forbidden、每產品 section；compare 第三者 forbidden；probe `products: []`、PASS） | ✅ | 自寫 count-only 不變量檢查 0 違反；`bv6_problems(rows)` 0；`benchmark.validate` 0；`bv2_problems` 0 |
| 13 | Writer brief: "a customer names a product in natural spoken language by its model number"; no word list, no rule text, no example with a reference word | ✅ | gen6.py:56 原句；`selfcheck` (gen6.py:15-33) 拒絕數字＋14 詞、詞表並列、`short_refs`；`diff gen6.py.orig gen6.py` 僅 5 處 brief 流程文字，無指稱詞 |
| 14 | `ho6-` joins `benchmark.NEW_V5`；`lang:` 與 `ref:` note | ✅ | `NEW_V5 = ('en-','ho5-','ho6-')`；168 題皆有 lang，105 題有 ref（一般題無 ref，與 `V5_EXPECT` 的 `-` 一致） |
| 15 | count table written as `V5_EXPECT` before any scoring; the scorer stops when the file's counts differ | ✅ | retrieve.py:2574 常數；`retrieve.v5_counts(rows) == retrieve.V5_EXPECT` → True；retrieve.py:2828 在任何 metric 前 `SystemExit`；test_filter2 `-k "v5 or expect or sealed"` 4 passed |
| 16 | Shortfalls listed per cell; n < 8 not reported | ✅ | agent-log:45-46；MILESTONES:789 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🟡 | agent-log:20-27,49；bv2.py:577-586 `cap_problems` | 程式把上限讀成「一個 section 最多被 4 題列進 `relevant`」，adjudicator／restore 因此從 ≤19 個 id 的 `relevant` 移除 blind verifier 點名、確實含答案的 section；合併後 168 題中究竟幾題受影響「was not re-counted」。這些標籤已知不完整，違反 writer brief 自訂的 relevant 定義（gen6.py:126 "every section that answers it"）。 | 對 (a)(c) 無影響（被移除的是同產品 section，forbidden 是另兩產品；(c) 只看 expected_gate）。對 (b)：`short_ref` 路徑把產品過濾到單一產品後，top 6 可能呈現被移除的 section 而非列入的 section → 兩個 routing 都記 miss；若 reference routing 剛好呈現列入的 section，paired count 多一個「worse」，來源是標籤缺口而非檢索。log 寫「paired comparisons unaffected」未經證明。 | 計分前用 idmap（只看 id）算出受影響 id 在 168 題中的實際清單，寫進 Result 與 Filter2_v5 報告；上限解讀交操作員（見下）。若改解讀，被移除的 section 是 verifier 點名過的，恢復不需重新盲驗，但必須在 S5b 計分前做。 |
| 🟡 | agent-log:5,9,22,24,39；gen6.py.orig:109-111 | `ref:none` 8 / 約 25、`ref:compare` 9 / 約 20。第一輪寫題時 brief 用「每 batch slot 預算」（比操作員的全域上限更嚴），寫完後才改成全域上限（2d62ca0），writers 未在新規則下補寫；同事實 pass 又因上限再 drop 8 題。 | (c) 在 holdout 的 CLARIFY 分母只有 8 題（zh 5 / en 3，皆低於 n < 8），一題 Gate 誤判 = 12.5 個百分點；操作員 2026-10-27「no product named and mixed candidates → CLARIFY」的裁決只由 8 題檢驗。 | 操作員決定接受 168 題或在全域上限下補寫 none／compare（37 個 PJI section 只有 7 個達上限，仍有容量；補寫需重跑 verifier／adjudicator／audit 並更新 `V5_EXPECT`，必須在計分前）。 |
| 🟡 | bv2.py:1116；MILESTONES:774 | spec 寫 operator sheet 進封存目錄，程式在 bv6 拒絕 `sample`/`sheet`，sheet 未產出。 | 操作員驗收時沒有抽樣表可核對標籤（BV1、BV2、Benchmark-4 都有：封存目錄下三份 operator-check 檔）；上述 ≤19 個標籤不完整的 id 和 8 題 CLARIFY 標籤沒有操作員眼睛看過。 | 交操作員：改 spec 跳過，或由子代理寫 bv6 版 sheet 到封存目錄（只含 id＋題文，不影響計分，計分前後皆可）。 |
| 🟢 | MILESTONES:789 | Result 寫「compare 9 / 17, none 8 / 17」，分母是 plan 分配後的 17，不是 spec 的 about 20 / 25。 | 操作員讀成 47–53 % 短缺，實際對 spec 是 55–68 %。 | Result 同時列 spec 數字（agent-log:5 已有）。 |

獨立驗證
- `python3 -m py_compile eval/bv2.py retrieve.py test_bv6.py eval/benchmark.py gpu.py` → COMPILE_OK
- `python3 -m pytest -q test_bv6.py` → 15 passed
- `python3 -m pytest -q test_filter2.py -k "v5 or expect or sealed"` → 4 passed, 47 deselected
- `retrieve.v5_counts(rows) == retrieve.V5_EXPECT`（不變量） → True；`wc -l eval/holdout_v5.jsonl` → 168
- `bv2.cap_problems(rows)` → 0 問題；37 section，最大 4，7 個達上限，0 超過（未涵蓋於測試：真實合併檔）
- `benchmark.validate` / `bv2_problems` / `bv6_problems` 對真實合併檔 → 0 / 0 / 0
- bv6 規則 `benchmark.overlap`（rest vs v2 dev + en dev、none vs none、ident 內部、ident vs rest）對真實合併檔 → 0 pairs；`overlap.json` → `[]`
- count-only 不變量（short/none/compare/probe/alias 的 products、forbidden、expected_gate、none 的 relevant 涵蓋 3 文件） → 0 違反；none 的 relevant 長度 3×6、4×2
- `diff gen6.py.orig-2026-10-27 gen6.py` → 僅 5 處 brief 文字（上限改全域、check 原因檔、禁直接改 draft），無指稱詞；`grep` 14 詞只出現在 `selfcheck` 的 `WORDS`
- `git status --short` → 乾淨；holdout 提交 dd66e5f 在 freeze part 1（394b919）之後

範圍檢查：無越界（item 5 無 LLM／embedding；S5b 工具屬 item 7，未審）。

需操作員決定：
- 「每個 section 最多 4 題」的解讀：程式＝一個 section 最多被 4 題列進 `relevant`（列多個 section 的題每個都算）；另一讀法＝最多 4 題「從該 section 出題」。前者造成 ≤19 題標籤刻意不完整與 none／compare 塌縮。必須在 S5b 計分前裁定，計分後不能再動標籤。
- 接受 168 題（none 8、compare 9）直接計分，或補寫後再計分。
- operator sheet：改 spec 跳過，或補寫 bv6 sheet。
- Result (5)：`V5_EXPECT` 去掉 `doc` 維度——spec 寫 `ref` × language × `expected_gate`，與程式一致，看來不需裁決，列出供確認。

未檢查：任何題目／答案／evidence 文字；`idmap.json`、`plan.json`、drafts、`status.json` 的內容（只看 states 計數的形狀）；≤19 個 cap-limited id 有幾個留在 168 題中；agent 實際執行時序與 verifier 偏差（agent-log:35）的實質影響；`test_filter2.py` 其餘 47 項與慢速 byte-identity 測試；`gpu.py` S5b 工具與 freeze part 2 守門（item 6/7）；holdout_v3／v4。
