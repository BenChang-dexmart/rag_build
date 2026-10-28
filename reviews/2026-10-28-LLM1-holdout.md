# rag-reviewer: LLM-1 holdout stage (holdout_v6 scored once)

2026-10-28. Delegated by claude_2. The review text follows verbatim.

結論：有條件通過
審核範圍：LLM-1 holdout stage（item 7 scoring、items 10–13）；`/data/Dexmart/rag/eval/results/LLM1_v6.json`、`/data/Dexmart/rag/eval/results/LLM1_latency/r2_holdout_session/`、`/data/Dexmart/rag/eval/results/LLM1_latency/r2/`、`/data/Dexmart/rag/index/gpu-sealed-v6/`（只看 meta、行數、LLM 輸出 JSON 的欄位與 verdict 計數，未開題目文字）、`/data/Dexmart/rag/llm1.py`（`_v6_guard`、`run_v6`、`abstain_recall`、`v6_safety`、`collect`）、`/data/Dexmart/rag/retrieve.py:1889-1904`（`decide`）、`/data/Dexmart/rag/embed.py`（057ca5d diff）、`/data/Dexmart/rag/test_llm1.py`、`/data/Dexmart/rag/test_llm1_host.py`、`/data/Dexmart/rag/docs/MILESTONES.md:797-856`、commits 057ca5d、73e5426。

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| 7 | holdout_v6 is read only after both freeze parts are committed; scored once | ✅ | `llm1.py:836-842, 906-907`；`committed('part1','part2')` True；`run_v6()` 再呼叫 → `SystemExit: LLM1_v6.json exists: holdout_v6 is scored once`；sealed store 檔案 mtime 20:09–21:28，d1cba38 於 18:03:37；`git diff --stat 60fa877 HEAD -- eval/holdout_v6.jsonl` 空 |
| 7 | 結果 `eval/results/LLM1_v6.json`，aggregates only；pairs in `index/gpu-sealed-v6/` | ✅ | 檔案無 rows/ids；`n.cells` 與 `llm1.py:62 V6_EXPECT` 相同（total 113）；sealed rerank 5687 行 = `llm1_keys.txt` 5687 行；rr meta `settings`/`corpus`/`config` 與 `index/gpu/mxbai-rr-large/meta.json` 相同 |
| 7 | Floors: (d) 只在 ABSTAIN ≥ 30 判；LLM-ID recall 只在 short ≥ 30、compare ≥ 10；n < 8 不報 | ✅ | `d_abstain.n 38, met false`；`llm_id_recall.judged false, ref_short_n 21, ref_compare_n 1`；`compare\|zh n 1 reported false` |
| 0(d) | Denominator `expected_gate: ABSTAIN`，escalation/known_errata 排除並計數；只有 ABSTAIN 算中；per language n<8 不判；bootstrap | ✅（結果未達） | `llm1.py:498-514`；`k 21 / n 38 = 0.5526`，`excluded n 0`，`outcomes {ABSTAIN 21, CLARIFY 17}`，`interval [0.3947, 0.7105]`，zh n 25 0.72 / en n 13 0.2308 皆 judged |
| 4 | LLM-ANS 對每題存輸出，只在 Gate PASS 套用；"no" 把 PASS 變 ABSTAIN | ✅ | ans.jsonl 113 行；`retrieve.py:1898-1902` CLARIFY 先於 `ans_no` 判定；探針 P1（多產品無指名 + "no"）→ CLARIFY，P2（指名 + "no"）→ ABSTAIN |
| 4 | Reported: verdict counts per gold label；ABSTAIN judged "partial" share；input tokens | ✅ | `reported.llm_ans.confusion`（ABSTAIN\|no 38 …）、`abstain_partial_share 0.0`、`tokens_in p50 2076 / p95 5709 / max 8908` |
| 5 | Holdout LLM outputs under `index/gpu-sealed-v6/llm/`，sha256 in the result file | ✅ | 重算 `id.jsonl`、`ans.jsonl` sha256 與 `llm_outputs_sha256` 相符（MATCH ×2） |
| 0(a)(b)(c) on holdout | (a) ≤ 0.01；(b) worse ≤ better；(c) ≥ 0.95 | ✅ | `a_contamination.gate_passed mean 0.0 n 37`；`b_evidence.evidence_hit6 same 70 worse 0 better 0`；`c_answered rate 1.0 n 75` |
| 0(a) | Also reported: (a) over the questions the Gate passed before LLM-ANS | ❌ | `LLM1_v6.json` 無此欄位（dev 的 `LLM1.json` 有 `a_before_llm_ans`；`llm1.py:928-937` 的 holdout 輸出未包含）→ 發現 1 |
| 0(f)(g) on holdout | (f) reported with upper bounds；(g) 0 | ✅ | `f_safety` 每格有 `upper`（Wilson）；`g_parse.holdout_v6 {ans 0, id 0}` |
| 2/13 | Reported: exclusions per set、gold product excluded、multi-product rule routes sent | ❌ | `LLM1_v6.json.reported` 只有 kinds / outside_ids / fallbacks / llm_ans；sealed `id.jsonl` 內有 1 筆 `status none` 且 `excluded` 長度 1 → 發現 1 |
| 1/11/13 | TMAX: one report row with the picked model, dev only; runs in the holdout session | ❌ | Result 行（`docs/MILESTONES.md:856`）自述未完成；`LLM1.json` 自 d1cba38 起 byte-identical，無 TMAX row → 發現 2 |
| 8/11 | Latency run every session；100 fixed dev ids；overall / LLM-ID-called p95；memory ≤ 48 GB | ✅ | `r2_holdout_session/*.json`：`rows` ids == freeze part1 `latency_ids.measure`（3 個模型皆 True）；gemma p95 2.2626 / id-called 2.5475、qwen3-14b 3.5956 / 4.125、qwen3.6-27b 5.3662 / 6.2721；`fits_48 True`；與 Result 行數字一致 |
| 8 | `ans_policy: "all"`、Filter-2 Gate thresholds（operator 2026-10-28 accepted） | ✅ | 三檔 `ans_policy: 'all'`；`approx[0]` 用 `Gate_fit_T48.json` |
| 11 | Before each boot claude_2 prints questions, pairs bound, hours, download size; recorded | ⚠️ | Result holdout 行未記任何估計數字；`grep` MILESTONES/reviews 無 v6 estimate 記錄（runbook :284 有指令） |
| 11 | Session end: host data deleted, sshd stopped, instance stopped and confirmed | ⚠️ | 只有 Result 行自述（`ls -a` 結果、stopped）；repo 無法驗證 |
| 12 | LLM1.json / LLM1_freeze.json 於 part 2 後不變；r2/ 不變 | ✅ | `git show d1cba38:<f> \| cmp - <f>` 五個檔案全部 identical（含 r2/ 三檔，雖 mtime 21:59） |
| 10 | If holdout_v6 misses, reported and the operator decides | ✅ | Result 行末「Per item 10 the (d) miss goes to the operator」 |
| — | embed.py 一行修正不影響 dev store | ✅ | diff 只改 `embed.py:326-327` 迴圈變數；`index/embeddings/{bge-m3,m3-colbert}` mtime 09:44 / 09:52（修正前），sealed v6 emb 的 revision / corpus 與 dev store 相同 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🟡 | `/data/Dexmart/rag/llm1.py:928-937`、`/data/Dexmart/rag/eval/results/LLM1_v6.json` | holdout 報告缺 spec 要求的欄位：0(a)「(a) over the questions the Gate passed before LLM-ANS」、item 2/13「exclusions per set、gold product excluded、multi-product rule routes sent to the LLM」。 | 本次 holdout 38 題 ABSTAIN 全部 LLM-ANS "no"，21 題最終 ABSTAIN，其中多少是 Gate PASS 被 "no" 翻掉（`decide` 在 `t_lex None` 下只在零命中才自行 ABSTAIN）、這些題的 contamination 多少，檔案沒有；sealed `id.jsonl` 有 1 筆 `excluded` 非空，報告看不到它是否動到 gold product。操作員要判 (d) 未達的成因時少這兩組數字。 | 這些是 report 欄位，不影響已算出的 (a)–(g)；但 holdout 已 scored once，補報告需操作員決定是否允許從同一組 sealed 輸出重算報表（不改分數）。 |
| 🟡 | `/data/Dexmart/rag/docs/MILESTONES.md:856`、`/data/Dexmart/rag/eval/results/LLM1.json` | TMAX report row（item 1、11、13）未產生；Result 行自述要再開一次機（`--pairs --tmax` …），但 item 11 的 session 上限是「3 dev + 1 holdout」，已用完。 | item 13 的「TMAX row」報告缺；補跑等於第 5 個 session。 | 操作員裁決：接受缺 TMAX row 結案，或核准一次額外短 session。 |
| 🟡 | `/data/Dexmart/rag/docs/MILESTONES.md:856` | item 11「Before each boot … recorded」：holdout session 的開機前估計（題數、pairs 上限、時數、下載量）沒有記錄。 | r1 行有估計 vs 實測的比較，holdout 行沒有，無法核對估計是否再度偏差十倍。 | 若 `llm1_host.py estimate --v6` 的輸出仍在終端或日誌，補記到 Result；否則註明未記錄。 |
| 🟢 | `/data/Dexmart/rag/eval/results/LLM1_latency/r2_holdout_session/*.json` `approx[0]` | 文字寫「the LLM-1 refit does not exist yet」，但 holdout session 時 refit 已凍結在 part 2（d1cba38）。 | 讀者會以為 holdout session 的 latency 是在 refit 之前量的；實際是沿用 Filter-2 門檻（spec item 8 允許）。 | 註明該句是 r2 dev 的沿用字串，或在 Result 行加一句。 |

獨立驗證
- `python3 -m py_compile llm1.py llm1_host.py embed.py test_llm1.py test_llm1_host.py` → COMPILE_OK
- `python3 -m pytest test_llm1.py test_llm1_host.py -q` → 83 passed, 1 skipped in 0.69s
- `git show d1cba38:<f> | cmp - <f>` for `eval/results/LLM1.json`、`LLM1_freeze.json`、`LLM1_latency/r2/{gemma4-26b-moe,qwen3-14b,qwen3.6-27b}.json` → 全部 identical；`git status` clean
- sha256 of `index/gpu-sealed-v6/llm/gemma4-26b-moe/r2/{id,ans}.jsonl` vs `LLM1_v6.json.llm_outputs_sha256` → MATCH ×2
- 不變量：從 sealed `ans.jsonl` 的 `text` 重算 verdict → `no 38 / answers 67 / partial 8`，與 `reported.llm_ans.confusion` 總和（no 38、answers 67、partial 8）一致；`id.jsonl` 70 行 named 7 / none 63 與 `reported.kinds` 一致；70 called + 43 rule = 113
- `llm1.run_v6()` on current repo → `SystemExit: LLM1_v6.json exists: holdout_v6 is scored once`；`llm1.committed('part1','part2')` → True
- 測試未涵蓋的輸入（`retrieve.decide('C', f, {'t_lex': None})`，即凍結門檻）：P1 `n_hits 6, names False, products 2, ans_no True` → `CLARIFY [NO_PRODUCT_MULTI_PRODUCT]`（(d) 17 題 miss 的機制）；P2 `names True, ans_no True` → `ABSTAIN [LLM_ANSWERABILITY_NO]`；P3 `n_hits 0` → `ABSTAIN [NO_HITS]`；P4 單產品、ans answers → `PASS`
- `llm1.abstain_recall` 以 2 題 ABSTAIN + 1 escalation + 1 known_errata → `k 1 / n 2`，`excluded {n 2, outcomes {ABSTAIN 1, PASS 1}}`，zh n 2 `reported false`，`met false`（floor 30）
- `cmp r2/<m>.json r2_holdout_session/<m>.json` → 三檔皆不同（第 17 列起；load_s / p95 不同），r2/ 為凍結檔
- sealed v6 rr meta `settings`、`corpus`、`config` == `index/gpu/mxbai-rr-large/meta.json`；sealed emb meta `revision`、`corpus` == `index/embeddings/{bge-m3,m3-colbert}/meta.json`
- `git show 73e5426 --stat` → 只有 MILESTONES.md（+1 行）、LLM1_v6.json、r2_holdout_session/ 三檔；`git show 057ca5d -- embed.py` → 只改 :326-327 迴圈變數

範圍檢查：無越界。本次變更只有 holdout 評分、latency 檔、一行 embed 修正與 Result 行；`retrieve.DEFAULT`、prompts（`llm1_prompts/` 仍 r1、r2）、dev 結果皆未動；無 answer generation / 外部 API。

需操作員決定：
- (d) 0.553 未達（item 10 自動交操作員）：根據 `LLM1_v6.json`，Result 行的解讀成立——38 題 LLM-ANS 全部 "no"，最終 ABSTAIN 21 / CLARIFY 17 / PASS 0；17 題 miss 全是 Gate CLARIFY（多產品、無指名），item 4 不讓 LLM-ANS 翻 CLARIFY。是否按現狀結案、或改 spec（例如 CLARIFY 也套 LLM-ANS）屬下一階段決定。
- TMAX row 缺：接受缺列結案，或核准第 5 個（短）session。
- 是否允許從同一組 sealed 輸出重算 `LLM1_v6.json` 的報表欄位（`a_before_llm_ans`、exclusions、multi_rule_called），分數不變；以及 holdout 上 LLM-ID「precision」（item 13 字面要求）是否也要報（item 7 floors 只提 recall）。
- holdout session 的開機前估計與 host 清理 / 停機確認只存在 Result 自述；請操作員確認並補記。

未檢查：未重跑 `run_v6` 做 byte-identical 確定性驗證（spec「scored once」且本次指示不開 holdout 文字；用 sha256 + verdict 計數不變量代替）；`index/gpu-sealed-v6/` 內任何題目或 chunk 文字；host 端行為（vLLM、清理、停機）；`r.f2_targets` 與 Filter-2 contamination 定義本身（Filter-2 已審）；`gpu_job/llm1_out_v6`、`llm1-v6-*_job.tgz` 等本機 job 檔的內容與保留政策（gitignored，spec 未規範）；`docs/GPU-RUNBOOK.md` v6 段落。
