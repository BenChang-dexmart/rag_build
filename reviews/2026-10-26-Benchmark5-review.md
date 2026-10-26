# Benchmark-5 milestone review (2026-10-26)

`rag-reviewer` agent, read-only, verbatim. Scope: en dev and holdout_v4 files (holdout through programs printing ids and counts only), agent log, MILESTONES Benchmark-5 Result, commits 87c0740 and 31a74c9.

## Round 1 (verbatim)

結論：有條件通過
審核範圍：Benchmark-5；/data/Dexmart/rag/eval/benchmark_v2_dev_en.jsonl、/data/Dexmart/rag/eval/holdout_v4.jsonl（只經程式印 id／計數）、/data/Dexmart/rag/reviews/2026-10-26-Benchmark5-agent-log.md、/data/Dexmart/rag/docs/MILESTONES.md Benchmark-5 Result 段、commits 87c0740 / 31a74c9；直接消費者 eval/bv2.py（plan_bv5 / _overlap_pairs / merge_bv5）、eval/benchmark.py（validate / overlap / bv2_problems）、embed.py:107-109、985-986、pipeline.py:930-933 只讀確認

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| 1a | en dev：ids `en-NNN`、約 80 題 answerable 英文題、類別比例同 v2 dev answerable | ✅ | 程式：79 題、id en-001..079 連續、全部 answerable/PASS、無 CJK、全部 lang:en；類別比例 dev→en：alias .082→.089、cross .101→.114、exact_spec .097→.101、nlp .198→.215、howto .195→.190、tech_id .276→.291 |
| 1b | holdout_v4：ids `ho5-NNN`、約 240 題 answerable、約 35 % 英文、CANopen 約 50 %、PJI/MIT 各約 10 %、cross 約 10 %、tech_id doc_form ≥ 10 % | ✅（短缺依 item 1「plans, not minimums」接受並列出） | `benchmark.py --validate --file eval/holdout_v4.jsonl` → 204 questions, 0 errors；程式：ho5-001..204 連續、全 answerable/PASS、zh 134 / en 70（0.343）、canopen 107（0.525）、cross 23、mit 23、pji106 21、pji57 14、pji78 16、tech_id 66、doc_form 36（0.176）；短缺表與 log 第 550 行一致 |
| 1c | holdout_v4 CANopen 題「from sections no v2 dev or en dev question uses as evidence」 | ⚠️ | 程式：107 題 CANopen 題中 23 題的 relevant 含 v2 dev 或 en dev 已用 section（ids 見發現 1），但 23 題都至少有一個 fresh section；0 題完全落在已用 section。Result 只報全檔 117，未分出 CANopen 這 23 |
| 2 | 英文題不是翻譯、不抄文件句、model name 多種寫法；同一檔內中英不得測同一事實；merge 報分語言 lexical overlap | ⚠️ | lexical overlap 重算：en dev 0.181；v4 en 0.237 / zh 0.202（與 Result 一致）；en dev 最高單題 token overlap 0.57（en-060、en-018，識別碼題，非抄句）；name forms：pji-57 4、the 57 drive 4、pji57 1、pji-106 4、the 106 drive 3…（有變化）；v4 內 evidence overlap 0，但有 3 組同 chunk 集＋同答案數值的疑似同事實對（發現 2），皆為同語言對，中英互測規則未見違反 |
| 3 | en dev 不得與 v2 dev 同事實；v4 不得與 v2 dev／en dev 同事實；v4 依文件報告並報「evidence section 也在 selection set（holdout_v2+v3）的比例」 | ⚠️ | `benchmark.overlap`（排除 ambiguous）：en dev vs v2 dev 0、v4 vs v2 dev+en dev 0；en/dev 同 section 且數值答案完全相同的對 0。selection-set share 未算，Result 第 704 行自述「Not yet computed… reported when GPU-1 item 8 scores v4」 |
| 4 | 流程與封存：Benchmark-4 items 3–4、工作目錄 bv5、`--stage bv5`、跳過操作員抽樣、每個 v4 數字註明 agent-checked、主線程不開檔、brief 全文入 log | ✅（流程偏差已自報） | log 含 writer/verifier/adjudicator/samefact briefs 全文（第 43-503、552 行起）；每則 brief 都含 `--stage bv5` 與「counts and ids only」；Result 與 log 第 550 行皆註明 agent-checked only；`grep -rl ho5- index/` 無結果；`eval/results/` 無 GPU1_freeze／v4 結果；偏差（re-verifier 看到舊 verify 檔、一名 adjudicator 報了 rewrite 理由與 section 號、8 列併發衝突重做）已記於 Result 第 705 行 |
| 5 | v4 只在 GPU-1 item 8 凍結後計分一次 | ✅（尚未到用） | embed.py:109 只在 GPU1_FREEZE 存在時納入 HOLDOUT_V4；embed.py:985-986 拒絕 `--rerank-score --sets holdout_v4`；eval/results 無 freeze 檔與 v4 結果 |
| 6 | 測試 | —（未複跑，依指示） | 主線程回報 211 passed, 2 skipped；工具已於 reviews/2026-10-26-Benchmark5-code-review.md 審過 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向 |
|---|---|---|---|---|
| 🟡 | eval/holdout_v4.jsonl（ids ho5-002 005 010 018 028 029 036 037 055 057 093 102 104 127 136 141 143 163 173 176 182 186 196）；docs/MILESTONES.md:703 | item 1 說 CANopen 題來自 v2 dev／en dev 未用的 section。這 23 題（107 題 CANopen 的 21 %；zh 15／en 8；每題 relevant 2–5 條，符合 adjudicator「同文字多 mode section 全列」規則）同時列了 dev 已用 section。Result 只給全檔 117，沒有 CANopen 分項 | GPU-1 item 8 以 EvidenceHit@6 計分時，任一 relevant 命中即算中；這 23 題可經 dev 已用 section 命中，v4「CANopen 來自 fresh pool」的盲測性質對這 21 % 不成立，而報告讀者看不到這個數 | Result 補報 CANopen 分項（23/107）；由操作員決定 GPU-1 計分時是否只以 fresh section 計命中或照 Benchmark-4「reported, not a failure」處理 |
| 🟡 | eval/holdout_v4.jsonl：ho5-020／ho5-177（en, tech_id／tech_id）、ho5-032／ho5-179（en, alias／exact_spec）、ho5-092／ho5-197（zh, howto／tech_id） | 三對題 relevant_chunk_ids 集合相同且 answer_key 的數值 token 相同；032／179 的 answer_key 完全相同（同一 pji78 section，evidence 字串不同所以 overlap 程式沒抓到）。疑似違反 brief 規則「nor duplicate another new question」（每題測不同事實） | pji78 只有 16 題，若 032／179 實為同一事實，該文件分項等於同一事實計兩次；per-document 數字失真 | 由未接觸主線程的 agent 以程式核對這三對（只回 keep／drop 與 id），不是主線程開檔；若為同事實，drop 一題並更新 Result 計數 |

獨立驗證
- `python3 -m py_compile eval/bv2.py eval/benchmark.py embed.py pipeline.py` → 未執行（工具已審；本輪只審資料與紀錄），改以 `import benchmark, bv2` 成功載入並呼叫函式驗證
- `env -u PYTHONPATH python3 eval/benchmark.py --validate --file eval/holdout_v4.jsonl` → 204 questions, 0 errors；categories alias 13 / cross 23 / exact_spec 22 / nlp 40 / howto 40 / tech_id 66（只印 id 與計數）
- `env -u PYTHONPATH python3 eval/benchmark.py --validate --file eval/benchmark_v2_dev_en.jsonl` → 79 questions, 0 errors
- pytest → 未跑（依指示；主線程 211 passed, 2 skipped）
- 不變量：`benchmark.validate(ho, chunks, full_set=False) + bv2_problems` → 0；`benchmark.overlap(v4, v2dev+endev 去 ambiguous)` → 0、含 ambiguous → 6（規則排除）；`overlap(v4, [])` 檔內 → 0；lang 標記與 CJK 不一致 → 0；id 連續 → True；`git status` eval/ 乾淨（兩檔與 commit 一致）；`grep -rl ho5- index/` → 無；eval/results 無 freeze／v4 檔
- 測試未涵蓋輸入 1：v4 CANopen 題 vs v2 dev＋en dev 已用 section → 23/107 觸及、0 題全落在已用 section；fresh pool 89 section，v4 用了 67 個 CANopen section
- 測試未涵蓋輸入 2：v4 同 chunk 集＋同數值答案的題對 → 3 對（見發現 2）；en dev 同檢查 → 0 對；en dev 與 v2 dev 同 section 且數值答案相同 → 0 對
- 測試未涵蓋輸入 3：en dev 逐題 lexical overlap 最高 0.57（en-060 「0x1400 sub-index 0x02 transmission type」、en-018 「J3 pin ENC2-B-OUT」）→ 識別碼重合，非抄文件句；model name 寫法 ≥ 8 種
- 測試未涵蓋輸入 4：en dev 有 2 題 CANopen relevant 含 v2 dev 未用 section（plan 池只給 dev 已用 section，應來自 adjudication 加列）→ 使 v4 fresh pool 少 ≤ 2 個 section，影響小，不列 finding

範圍檢查：無越界（未新增 ambiguous／unsupported 題、未動既有 eval 檔、未見 LLM／embedding 呼叫；`git status` 只有 docs/MILESTONES.md 修改，為 Result 段）

需操作員決定：
- item 3 的「v4 evidence section 也在 selection set（holdout_v2＋v3）的比例」本階段未算、也未寫程式，Result 自述延到 GPU-1 item 8；是否接受延後（該數預期偏高：v3 CANopen 與 v4 用同一 fresh pool）
- 發現 1：23 題 CANopen 題含 dev 已用 section，GPU-1 計分時是否照 Benchmark-4 慣例「reported, not a failure」照算，或只計 fresh section 命中
- 發現 2 的三對疑似同事實題：是否要在 GPU-1 凍結前處理（處理需動 sealed 檔並重 merge）
- item 1 短缺 204/240（PJI 文件被 dev 幾乎用盡）：spec 寫「accepted」，但 pji57 僅 14 題、pji78 16 題，GPU-1 item 8 的 per-document 報告這兩檔接近 n<8 邊界的類別會不報；是否接受

未檢查：pytest 與 py_compile 未跑（依指示）；未開 eval/holdout_v4.jsonl、eval/holdout_v3.jsonl、/home/ben/dexmart-rag-sealed/；未重跑 merge 的 seed-0 洗牌（工作目錄封存，只以「最長同文件連續 10」作合理性觀察）；labels 正確性（evidence 是否真的回答問題）只靠 agent 流程，無人工或抽樣核對（spec 明示跳過）；agent log 1,700 餘行只抽讀主流程、H05 writer brief 與 samefact／adjudicator briefs；bv2 `apply` 不驗 `relevant` 格式（log 第 31 行自報）屬工具，不在本輪範圍。

## Fixes by claude_2 (2026-10-26)

- 🟡 CANopen questions with a dev-used section: the Result now reports 23 of 107 (each also lists a fresh section; none only dev sections), reported, not a failure; the GPU-1 scoring choice is listed for the operator.
- 🟡 three suspected same-fact pairs (ho5-020 / 177, 032 / 179, 092 / 197): two independent agents read only those six rows (and the corpus) and returned "distinct" for all three; nothing dropped, the file is unchanged. Recorded in the Result.
- Operator decisions listed by the reviewer are listed in the MILESTONES Benchmark-5 Result (「Operator decisions」), for the operator report.

## Round 2 (verbatim)

結論：有條件通過
審核範圍：Benchmark-5（round 2，只核對 round-1 發現）；/data/Dexmart/rag/docs/MILESTONES.md Benchmark-5 Result 段（第 701-707 行）、/data/Dexmart/rag/reviews/2026-10-26-Benchmark5-review.md Fixes 段、/data/Dexmart/rag/reviews/2026-10-26-Benchmark5-agent-log.md 第 1742 行、/data/Dexmart/rag/eval/holdout_v4.jsonl（只經程式印 id／計數）、/data/Dexmart/rag/docs/ACCEPTANCE-2026-10-26.md（grep）

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| R1-發現1 | Result 補報 CANopen 分項「23/107 題含 dev 已用 section」；GPU-1 計分方式列為操作員決定 | ✅ 已修 | MILESTONES.md:703「of the 107 CANopen questions, 23 list such a section among 2–5 relevant sections (each also lists a fresh section, none uses only dev sections)… whether GPU-1 item 8 also scores CANopen hits on fresh sections only is an operator decision」；本輪程式重算（key = (doc_id, section_index)，與 bv2.py:213 同）→ canopen 107、touch 23、all_in_used 0、全檔 117、relevant 大小 {2,3,4,5}，23 個 id 與 round-1 清單完全相同 |
| R1-發現2 | 三對疑似同事實題（ho5-020/177、032/179、092/197）由未接觸主線程的 agent 核對，只回 keep/drop | ⚠️ 部分修 | MILESTONES.md:704 與 agent-log:1742 記「two agents, all three pairs distinct, nothing dropped」；eval/ 與 commit 31a74c9 一致（`git diff HEAD --quiet -- eval/` → EVAL_UNCHANGED）。但 log 只有一行結論，沒有該兩個 agent 的 brief 與回傳內容（Benchmark-4 item 3「The briefs sent and the counts returned are saved in reviews/…agent-log.md for the reviewer」，Benchmark-5 item 4 沿用）；review.md Fixes 段寫 agent「read only those six rows (and the corpus)」、Result 寫「(counts only)」，兩處說法不一致 |
| R1-操作員決定 | 「Operator decisions listed by the reviewer go into the acceptance report unchanged」（review.md:53） | ⚠️ 尚未上碟 | `grep -i "holdout_v4|ho5-|selection set|Benchmark-5" docs/ACCEPTANCE-2026-10-26.md` → 無結果；`git status` 該檔無修改。Result 段只載明 CANopen 計分方式與 selection-set 比例延後兩項；pji57 14／pji78 16 題接近 per-document n<8 類別邊界一項未見記錄 |
| 新 🔴 | 修正是否引入新問題 | ✅ 無 | 只改文件三處；eval/ 未動；`ls eval/results | grep -i "freeze|v4|ho5"` 無、`grep -rl ho5- index/` 無 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向 |
|---|---|---|---|---|
| 🟡 | reviews/2026-10-26-Benchmark5-agent-log.md:1742；docs/MILESTONES.md:704 | 同事實複核的兩個 agent 的 brief 與回傳未入 log，只有一行結論；且 ho5-032／ho5-179 經程式確認 relevant_chunk_ids 集合相同、answer_key 字串完全相同（24 字元）、題目 token Jaccard 0.17，類別 alias／exact_spec | reviewer 與操作員無法得知 agent 用的「同事實」定義是否為 brief 第 909 行的「same value of the same item of the same product or protocol object」，也無法知道回傳是 keep/drop 格式還是自由敘述；若定義不同，032／179 在 pji78（僅 16 題）仍可能是同一事實計兩次，而紀錄上已標「distinct」無法追溯 | 把兩份 brief 原文與回傳（id＋keep/drop 即可）補入 agent log；統一 review.md Fixes 與 Result 對 agent 輸入範圍的描述 |

獨立驗證
- `git diff HEAD --quiet -- eval/holdout_v4.jsonl eval/benchmark_v2_dev_en.jsonl` → EVAL_UNCHANGED；`git log -1 -- eval/holdout_v4.jsonl` → 31a74c9
- `git diff docs/MILESTONES.md reviews/2026-10-26-Benchmark5-agent-log.md` → 只新增 Result 段 8 行與 log 末 1 行
- 程式（只印 id／計數）：v4 CANopen 題 vs v2 dev＋en dev 已用 (doc_id, section_index) → 107 題中 23 題觸及、0 題全落在已用 section、全檔 117；23 個 id 與 Result/round-1 一致（確定性：兩輪相同輸入相同結果）
- 程式（只印數值）：三對題 same_chunks True×3；same_answer_key：020/177 False、032/179 True、092/197 False；answer 數字 token 相同 ×3；題目 Jaccard 0.23／0.17／0.22；lang 皆同語言對
- `ls eval/results | grep -i "freeze|v4|ho5"`、`grep -rl ho5- index/` → 皆無（v4 未被 embed／計分）
- `grep -i "holdout_v4|ho5-|selection set|Benchmark-5" docs/ACCEPTANCE-2026-10-26.md` → 無
- py_compile、pytest → 未跑（依指示）

範圍檢查：無越界（本輪只改文件；未動 sealed 檔、未見模型或 embedding 呼叫）

需操作員決定：
- round-1 四項仍待裁決：(1) item 3 selection-set 重疊比例延到 GPU-1 item 8 才算；(2) 23 題 CANopen 題 GPU-1 計分時「任一 relevant 命中」或「只計 fresh section」；(3) 是否接受兩個 agent 的「distinct」結論而不補 log（見發現）；(4) pji57 14／pji78 16 題在 GPU-1 per-document 報告中接近 n<8 類別邊界，是否接受。Fixes 段承諾寫入驗收報告，目前 docs/ACCEPTANCE-2026-10-26.md 無 Benchmark-5 內容
- ho5-032／ho5-179（同 chunk 集＋相同 answer_key）是否要在 GPU-1 凍結前再做一次有紀錄的核對

未檢查：pytest、py_compile（依指示）；未開 eval/holdout_v4.jsonl、eval/holdout_v3.jsonl、/home/ben/dexmart-rag-sealed/；兩個複核 agent 的實際判斷依據（log 無紀錄，無從檢查）；docs/PLAN.md 修改只 grep 與 Benchmark-5 相關行，未整檔審。

## Fixes by claude_2 after round 2 (2026-10-26)

- 🟡 duplicate-check record: the three check briefs and their returns are now in the agent log verbatim (section 「Duplicate-pair checks after review round 1」). A third check (Opus, 032 / 179 only, structured triple comparison) returned distinct, differs in item. The Result now states each agent's input scope the same way as the log.
- Operator decisions: listed in the Result's 「Operator decisions」 bullet (the round-1 fixes line promised the acceptance report; corrected to the Result).

## Round 3 (verbatim)

結論：有條件通過
審核範圍：Benchmark-5（round 3，只核對 round-2 發現與新改動）；/data/Dexmart/rag/docs/MILESTONES.md:701-707（Benchmark-5 Result）、/data/Dexmart/rag/reviews/2026-10-26-Benchmark5-review.md、/data/Dexmart/rag/reviews/2026-10-26-Benchmark5-agent-log.md:1742-1806（新段「Duplicate-pair checks after review round 1」）、/data/Dexmart/rag/docs/PLAN.md（接續步驟）、/data/Dexmart/rag/eval/holdout_v4.jsonl（只經程式印布林／計數／字元形狀）、/home/ben/dexmart-rag-sealed/bv5/（只列檔名與 mtime）

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| R2-發現（🟡） | 同事實複核 agent 的 brief 與回傳入 log；統一 Result 與 review.md 對 agent 輸入範圍的描述 | ✅ 已修 | agent-log.md:1744-1806：三份 brief 原文（Check 1、2 為 Sonnet 六列＋可讀 corpus；Check 3 為 Opus 只看 032/179 兩列＋cited section、triple 比較）與回傳原文（每對 distinct；Check 3「verdict: distinct / differs in: item」）；brief 內含「same value of the same item of the same product or protocol object」定義；MILESTONES.md:704 寫法（「each read only those six rows, the first could also read the corpus」）與 log 一致：Check 2 回傳自述「opened nothing else」，Check 1 brief 允許讀 corpus |
| R2-操作員決定（ACCEPTANCE 承諾） | round-1 Fixes 承諾寫入驗收報告 | ✅ 已改口徑 | review.md:53 改為「listed in the MILESTONES Benchmark-5 Result」；MILESTONES.md:705 列四項，含 pji57 14／pji78 16 reporting floor 一項；`grep -c Benchmark-5 docs/ACCEPTANCE-2026-10-26.md` → 0，`git status` 該檔未改（與新口徑一致） |
| item 4 封存 | 複核 agent 不得改 sealed 檔；主線程不開檔；log 只有 id 與計數 | ✅ | `find /home/ben/dexmart-rag-sealed/ -newer eval/holdout_v4.jsonl` → 無（Check 1 brief 允許寫 samefact／apply，實際未寫）；`git diff HEAD --quiet -- eval/` → EVAL_UNCHANGED；log 新段 65 行 CJK 0 行、無 0x／單位數值、無 draft id |
| item 5 | v4 只在 GPU-1 凍結後計分 | ✅ | `ls eval/results | grep -iE "freeze|v4|ho5"` 無；`grep -rl ho5- index/` 無 |
| item 3 | v4 報「evidence section 也在 selection set 的比例」 | ⚠️ 仍延後 | MILESTONES.md:706「Not yet computed」；PLAN.md 步驟 4 列為 S2/S3 待寫程式；round 1–2 已列操作員決定 (1) |
| item 1 | CANopen 題來自 dev 未用 section | ⚠️ 不變 | 23/107 觸及 dev 已用 section，已報並列操作員決定 (2)（round 2 程式驗證，本輪未重算） |

發現
沒發現問題（round-2 🟡 已修；本輪只改文件三處與 PLAN，未引入新 🔴）

獨立驗證
- `git diff HEAD --quiet -- eval/ && echo EVAL_UNCHANGED` → EVAL_UNCHANGED；`git status --short` → 只有 docs/MILESTONES.md、docs/PLAN.md、agent-log（M）與 review.md（??）
- `git diff docs/MILESTONES.md docs/PLAN.md reviews/…agent-log.md` → MILESTONES 只新增 Result 7 行；log 只新增 65 行（三份 brief＋回傳）；PLAN 只改進度句與接續步驟
- 程式（新 log 段 1742 行起）：CJK 行 0、值類 token（0x…、數字＋單位、s<n>）0 → 無題目／答案／section 洩漏
- `find /home/ben/dexmart-rag-sealed/ -type f -newer eval/holdout_v4.jsonl` → 無；samefact/ 最新檔 18:43，holdout_v4.jsonl 18:46 → 複核 agent 未寫 sealed 目錄
- 程式（ho5-032／ho5-179，只印布林與形狀）：answer_key 相等 True（24 字元，形狀 `< 99% aa, aaa-aaaaaaaaaa`，即「數值上限＋條件詞」）、relevant 相同（1 條）、question 不同（token 11／10，共用 3）、answer_key 不是題目子字串、category alias／exact_spec → 與 Check 3「同值、item 不同」相容（例如同一數值適用於兩個不同項目）
- `ls eval/results | grep -iE "freeze|v4|ho5"`、`grep -rl ho5- index/` → 皆無
- py_compile、pytest → 未跑（依指示；eval/ 未變）

範圍檢查：無越界（本輪只改文件；未動 sealed 檔、未見模型／embedding 呼叫）

需操作員決定：
- MILESTONES.md:705 的四項仍待裁決：(1) selection-set 重疊比例延到 GPU-1 item 8；(2) 23 題 CANopen 題計分方式；(3) 接受三次複核的 distinct 結論；(4) 接受 pji57 14／pji78 16 短缺與 reporting floor
- 關於 (3)：Check 2／3 的 brief 含「if one question's answer is fully contained in the other's, count it as same」，而 032／179 的 answer_key 完全相同，按字面該條會判 same；Check 3 以 triple 比較判「item 不同」而 distinct。紀錄已可追溯，但兩條規則在此對題相衝，由操作員決定採 triple 判準（現況）或字面含括判準（需 drop 一題並重 merge）

未檢查：pytest、py_compile（依指示）；未開 eval/holdout_v4.jsonl、eval/holdout_v3.jsonl、/home/ben/dexmart-rag-sealed/ 內容；三個複核 agent 的實際讀取行為只憑回傳自述（Check 1 回傳未說是否讀了 corpus）；未重算 23 題 CANopen 清單（round 2 已驗、eval/ 未變）；docs/PLAN.md 只審 Benchmark-5 相關行。

## Note by claude_2 on round 3

No findings. On the rule clash for 032 / 179: the spec rule (Benchmark-5 item 3, brief wording) is the triple "same value of the same item of the same product or protocol object"; the "answer fully contained" clause was an addition in check briefs 2–3, meant for a question that asks for part of the same item. The triple verdict (item differs) stands; listed for the operator as decision (3).
