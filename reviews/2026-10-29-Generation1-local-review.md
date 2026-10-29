# Generation-1 (local build up to boot 1) — rag-reviewer（2026-10-29，commit 36e2c88）

原文由 claude_2 照 reviewer 回覆存檔（reviewer 不在 `rag/` 內寫檔）。結論與發現逐字保留如下。

---

結論：不通過
審核範圍：Generation-1（local build up to boot 1，commit 36e2c88）；`answer_check.py`、`generate.py`、`replies.py`、`g1a.py`、`gen1.py`（configs / memory table / wilson）、`gen1_sets.py`、`sealed_replay.py`、`live_backend.py`（item 22 相關行）、`pipeline.py` diff、`eval/results/Generation1_local.json`、`eval/results/Gen1_prices.json`、七個 `test_*.py`、`docs/MILESTONES.md` 1914–2653 行

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| 0a | Lookup-1 status recorded; headline `lookup=False` | ✅ | `Generation1_local.json` preconditions.0a status met；`generate.py:94-95` G0 拒絕帶 lookup rows 的 package |
| 0b | Benchmark-8 parts A and B sealed, `V8A_EXPECT`/`V8B_EXPECT` committed | ❌（已如實記錄） | `Generation1_local.json` 0b "not met: eval/holdout_v7_gate.jsonl absent"；MILESTONES:2651 同樣記錄 |
| 0c | Benchmark-9 brief and plan sha256 committed before boot 1 | ✅ | `gen1_sets.bv9_bound()` → `{'gen9': True, 'plan9': True, 'committed': True, 'bound': True}`（但見發現 2，readiness 檔仍寫 not met） |
| 0d | `freeze_part1_status()=="ok"`、`f2_check_part1()` passes | ✅ | 命令結果：`freeze_part1_status: ok`、`f2_check_part1` 無例外 |
| 0e | Gate-2 freeze committed | ❌（已如實記錄；受 0b 牽制） | `ls eval/results` 無 `Gate2_freeze.json`；readiness 0e "absent / not met" |
| 1 | Generator reads only `answer_view`; no trace / rows under G0 | ✅ | `generate.py:86-105` 只投影 answer_view 欄位；`test_generate.py` 通過 |
| 1 | Generator called only when `final == PASS` | ✅ | `generate.py:182-185`；dry run `generator_called_on_non_pass: 0`（547 題） |
| 2 | 「A quote is one line, one sentence … or one markdown table row」 | ❌ | `answer_check.py:132-138` `find_segment` 以 normalised 子字串比對，任意片段皆通過（見發現 1） |
| 2 | value claim 恰一個 quote 帶 value | ✅ | `answer_check.py:314-315` `C2_VALUE_ONE_QUOTE` |
| 2 | `lang`: zh if ≥ 2 Han chars | ✅ | `generate.py:80-82`；`answer_check.py:219-220` C7_LANG |
| 3 | R5 只輸出 checked fields / verbatim quotes，不輸出 `claim.text` | ✅ | `replies.py:82-102`；`generate.py:325` dry run 斷言 model render 不進 text |
| 5 | Determinism（temperature 0、seed、max tokens 768/512、hit 計數） | ⚠️ | `generate.py:30,33,189-191` 有設定與 hit_max 記錄；20 題 re-run 比對是 host 工作，本地只驗證 `run()` 兩次結果相同 |
| 6 | C1–C7 deterministic, no LLM | ✅（C2 quote form 除外） | `answer_check.py` 全檔無模型呼叫；`test_answer_check.py` 通過 |
| 7 | D9：一次 rewrite，第二次失敗 → `ANSWER_CHECK_FAILED` | ✅ | `generate.py:206-217`；dry run `G0/bad` → 468 `PASS->R1:ANSWER_CHECK_FAILED`、`G0/bad-then-good` → 468 answer |
| 9 | R1–R3 模板、`{products}` 取 first alias、footer | ✅ | `replies.py:16-35`；真實 CLARIFY 題 bv0-035 → R2「（例如：PJI78、PJI57、PJI106）」；bv0-038 ABSTAIN → R1 |
| 10 | Memory table；不合者 dropped and listed；W4A16 若無則 C 不可用 | ✅ | `gen1.memory_table()` → `dropped: ['C', 'REF-S']`，C 標 "gemma-w4a16: no qualifying model file" |
| 14 | Wilson 表 = Benchmark-8 item 16（73 / 765） | ✅ | `gen1.wilson_table()` → `met_reachable_from_n: 73` / `765` |
| 16/17/21 | `v7a` 需 Gate-2 freeze + part 2；`v7b`/`v8` 需 part 2；part A loader 拒 `v7b` | ✅ | `sealed_replay.guard` 三個 key 全部 SystemExit；`load_part_a("v7b")` 拒絕 |
| 19 | 價格：URL、日期、sha256、每型 hourly | ✅ | `Gen1_prices.json` source URL、fetched 2026-10-29、sha256、hourly 含 g6e.2xlarge 3.25168 |
| 22 | live backend 用 LLM-1 gemma `gate_fit`，記錄 ANS digest | ⚠️ | `live_backend.py:6-7,109,167-168` 已實作；boot 1 live-vs-replay check 尚未跑（spec 允許） |
| 26 | `package.py`/`package2.py`/`lookup.py`/`llm1.CODE` byte-unchanged | ✅ | `git diff 36e2c88~1 36e2c88 --stat` 對這些檔無輸出；`pipeline.py` 不在 `llm1.CODE` |
| 27 | Tests；existing suites still pass | ✅ | 184 passed（七個 Gen1 測試檔） |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🔴 | `answer_check.py:132-138`（`find_segment`），連帶 `replies.py:98`（R5 statement） | C2 把「quote 出現在 body」實作成 normalised 子字串包含，任何截斷片段都算 verbatim；spec item 2 定義 quote 為一整行／一整句／一整列。測試只檢查換行與 >300 字（`test_answer_check.py:141-142`），沒有片段案例 | 真實 dev package bv0-001，chunk `pji57:A0-20260507-p3:s001:c000` 原文「不得揭露、複製或用於」；statement claim quote 給「得揭露、複製或用於」→ `check()` 回 `ok=True, codes=[]`，部署用 R5 輸出 `文件原文：「得揭露、複製或用於」〔pji57:A0-20260507-p3:s001:c000 pp. 1-2〕`，意思反轉卻被標為「文件原文」。item 8 承認「negation can pass」是指 claim 文字，不是指被宣稱 verbatim 的引文本身 | 要求 quote 經 normalisation 後等於某個 segment（line / sentence / row）全文，而非子字串；若要允許長句截斷（>300 字），列為操作員決定並在 item 2 明文 |
| 🟡 | `eval/results/Generation1_local.json` preconditions.0c | 同一 commit 內的 readiness 檔寫 0c `"status": "not met", "bound": false, "committed": false`，而 MILESTONES:2651 Result 寫「0c met by this commit」；`gen1_sets.bv9_bound()` 現在回 bound True | 讀 readiness 檔的人（或下游工具）會得到「0c 未滿足」的過時結論，與 Result 段矛盾 | commit 後重新產生 readiness 檔，或在檔內註明其生成時點早於 commit |

獨立驗證
- `python3 -m py_compile answer_check.py generate.py replies.py g1a.py gen1.py gen1_judge.py live_backend.py sealed_replay.py gen1_host.py gen1_sealed.py gen1_sets.py gen1_readiness.py chatbot_h2h.py eval/bv2.py pipeline.py` → COMPILE_OK
- `python3 -m pytest -q test_answer_check.py test_generate.py test_gen1.py test_g1a.py test_live_backend.py test_gen1_host.py test_bv9.py` → 184 passed in 11.65s
- `llm1.freeze_part1_status()` / `gpu.f2_check_part1()` → ok / 無例外（item 0d）
- `git diff 36e2c88~1 36e2c88 --stat -- package.py package2.py lookup.py eval/benchmark.py llm1.py retrieve.py tokenizer.py` → 無輸出（byte-unchanged）
- 確定性：`AC.check(o, pk)` 兩次結果相等；`generate.run(pk, StubCaller)` 兩次 JSON 相等（bv0-001）
- 測試未涵蓋輸入 1：bv0-001 真實 package、statement quote 片段「得揭露、複製或用於」（原文「不得揭露…」）→ `ok=True`，R5 輸出該片段為「文件原文」（發現 1）
- 測試未涵蓋輸入 2：bv0-001 同 chunk 表列 `| 0~30 | ±0.20mm |`（header 兩欄皆 `DEFAULT TOLERANCE`），value claim attribute「DEFAULT TOLERANCE」value「0」unit「mm」→ `ok=True`，R5 輸出「PJI57的DEFAULT TOLERANCE：0 mm」（value 取自範圍欄、unit 取自相鄰欄；spec 以整列為 quote，故合規，列入操作員決定）
- 測試未涵蓋輸入 3：真實 CLARIFY 題 bv0-035（`NO_PRODUCT_MULTI_PRODUCT`）→ `replies.non_pass` 回 R2 並列三個 first alias；真實 ABSTAIN 題 bv0-038（`LLM_ANSWERABILITY_NO`）→ R1
- `has_value('15 ms','5')`、`has_value('0.5 s','5')`、`has_value('6040h','40')` → 皆 False（數字不被子字串誤判）；`has_value('0~30','0')` → True
- `sealed_replay.guard("v7a"|"v7b"|"v8")` → 三者皆 SystemExit（v7a 因 Gate-2 freeze 缺；v7b/v8 因 part 2 缺）；`load_part_a("v7b")` → 拒絕
- `gen1_sets.bv9_bound()` → bound True；`gen1.memory_table()` → dropped ['C', 'REF-S']；`gen1.wilson_table()` → 73 / 765
- `Generation1_local.json` dry runs：547 題 468 PASS / 48 ABSTAIN / 31 CLARIFY，`generator_called_on_non_pass: 0`

範圍檢查：無越界。未見 retrieval、threshold、LLM-ID/ANS prompt、Gate fit 變動；`chatbot_h2h.py` 只在使用者 shell 提供 `GEMINI_API_KEY` 時才送出；`eval/bv2.py` 的 bv9 路徑屬 item 26 允許的 edits；未見 G1b、query rewriting 或新 context selection。

需操作員決定：
- Config C：spec item 10 規定 C 為 gemma W4A16 on L4；實作因無 W4A16 build 將 C dropped（合規），但 Result 段又寫「cheap-GPU option re-specified with a GGUF 4-bit build (open item)」。GGUF-on-L4 不在 item 10 的表內，是否納入需裁決。
- Quote 形式（與發現 1 相關）：若嚴格要求整句，長於 300 字的句子將無法被引用；是否允許子句截斷、以何種界線，spec 未定。
- C2 表列 quote：spec 說「one single quote must contain value and unit」且 quote 可為整列，故 value 與 unit 落在同列不同格（含範圍格 `0~30` 供出 `0`）會通過；是否要求 value 與 unit 同格、或排除範圍格，spec 未定（item 8 已聲明 co-location 不等於語意支持，由 judges 承接）。

未檢查：`gen1_host.py`、`gpu_gen1.sh`、`gen1_session.sh` 內部邏輯（只憑 `test_gen1_host.py` 29 個測試）；`gen1_judge.py` 與 `gen1_judge/*.md`、`gen1_prompts/r1/*` 的內容；`gen1.py` item 20 screen / S1–S3 / Newcombe / McNemar 實作（只憑測試）；`eval/bv2.py` bv9 新增段落（只憑 `test_bv9.py`）；`docs/GEN1-HOST.md`、`docs/GPU-RUNBOOK.md`；`live_backend.py` 對真實模型的行為；`chatbot_h2h.py` 送出邏輯；未追蹤的 `deploy/` 目錄與 `.gitignore` 修改（不在本次 commit）。
