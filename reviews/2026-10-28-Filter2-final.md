# rag-reviewer：Filter-2 final（S5a dev、freeze part 2、S5b holdout_v5）

2026-10-28，claude_2 委派；以下為審核原文。

結論：有條件通過
審核範圍：Filter-2（S5a dev 結果、Gate 重定、freeze part 2、S5b holdout_v5 評分）；`/data/Dexmart/rag/eval/results/Filter2.json`、`Gate_fit_TMAX.json`、`Gate_fit_T48.json`、`Filter2_freeze.json`、`Filter2_v5.json`、`retrieve.py`（`run_filter2` / `run_filter2_v5` / 偵測器）、`gpu.py`（freeze / sealed guard）、`test_filter2.py`、`docs/MILESTONES.md` Filter-2 段；commits 6e0e52b、db8e6f6、0bcef07。未開啟任何 holdout 題目文字。

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| 0(a) | Contamination@6 ≤ 0.01 over Gate-passed questions；報 n、positions、questions、bootstrap 95% interval 與 upper、GPU-1 definition、per language | ✅ | Filter2.json `paths.*.rows[1].a_contamination`：TMAX mean 0.0 n 135 upper 0.0；T48 同；`gpu1_definition`、`by_language` 均在；reference row 0.0248 / 0.0191 |
| 0(b) | EvidenceHit@6 不劣化，paired 10 000 resamples，worse ≤ better，named-product share | ✅ | TMAX worse 0 / better 0 / same 336；T48 worse 0 / better 1 / same 335；`named_all`、`named_proportion` n 3 |
| 0(c) | Answered ≥ 0.95，dev 以 5×20 CV mean 判定，fitted 併列；en dev 另報不併入；PASS-only / CLARIFY share；PASS→CLARIFY ids | ✅ | Filter2.json rows[1].c_answered：judged 0.9608 = Gate_fit `answered.cv`，fitted 0.9654，`apart.dev_en` 0.9747 / 0.962，`pass_clarified_ids` dev ['ho1-007'] dev_en ['en-010','en-065'] |
| 3 | Gate 每路徑重定：Candidate C、v2 dev only、escalation/known_errata 排除且計數、always-PASS row、floors 0.97/0.95/0.90、選 0.97、無 holdout_v2 row、無 adopt block；reference row 用新門檻 | ✅ | Gate_fit_TMAX/T48.json keys 無 `adopt`、無 holdout；`dev.excluded` {escalation 14, known_errata 8}；`floors [0.97,0.95,0.9]`、`selection_floor 0.97`；兩路徑 t_lex 皆 10.2255（spec 預期近同）；Filter2.json rows[0].row = "reference (short_ref off, old names_product, new thresholds)" |
| 4 | Dev stop rule：三目標皆達才進 holdout | ✅ | Filter2.json `stop_rule.dev_met` ['GPU1-TMAX','GPU1-T48']；兩路徑 `dev_verdict` "dev met" |
| 6 | Freeze part 2 = 兩 fit hash（`gpu._hash`）＋ dev verdict；v5 只在兩部分皆 committed 後讀；v5 pairs 進 `index/gpu-sealed-v5/`；holdout 每路徑評一次、aggregates only、zh/en apart、n<8 不報 | ⚠️ | hash 與 verdict 以 `gpu._hash` 重算相符（見獨立驗證）；`index/gpu-sealed-v5/{mxbai-rr-large,qwen3-rr-8b}` 10-28 10:23 寫入，`index/gpu-sealed/` 最後寫入 10-27 17:14（未動）；Filter2_v5.json 無 question id、`reported: false` 於 n<8。缺：holdout 的 (c) answered rate 未分 zh/en（`c_answered` 無 by_language，只有 a、b、EH6 有） |
| 7 | S5a：dev 全部問題兩種 routing 的 fused top 50 進 `index/gpu/`；S5b 只對 dev-met 路徑 | ✅（本地可查部分） | `index/gpu/qwen3-rr-8b/s5a_keys.txt` 719 行、`mxbai-rr-large/s5a_keys.txt` 825 行，與 Result 段「719 / 825 pairs」一致；host 端刪除與 instance 停止無法本地驗證 |
| 8 | `--filter2` 寫 Filter2.json 且 re-run byte-identical；reference row 先；route counts、2(d) counts、Gate confusion；`--filter2-v5` 檔案存在即拒跑 | ✅ | 重跑至 scratch 後 `cmp` 三檔皆 IDENTICAL；`python3 retrieve.py --filter2-v5` → "Filter2_v5.json exists: holdout_v5 is scored once" exit 1（retrieve.py:2819） |
| 5 | V5_EXPECT 與檔案計數相符才評分；偵測器 recall（short/compare）、probe 與無產品無 alias 題的 firing per word | ✅ | Filter2_v5.json `n` = retrieve.py:2574 `V5_EXPECT`（total 168，14 cells 相同）；`detector.recall` short|zh 0.625 (n 32)、short|en 0.75 (n 20)；compare recall n 0（9 題皆 alias，`compare_alias_only`）；probe fired 0/12；no_product_no_alias fired 0/67；precision 35/35 |
| 9 | 測試 | ⚠️ | `test_*.py` 296 passed、10 skipped、5 failed；其中 4 個為系統 python 無 torch，用 `.venv` site-packages 重跑 4 passed；`test_rag.py::test_bv2_status_flow` 真實失敗（見發現） |
| Result 段 | 各階段 Result 段為紀錄，claude_2 可直接更新 | ⚠️ | MILESTONES.md:790 仍寫「S5a packed … Not yet run」；S5a/S5b 已跑、dev met、holdout 已花費（0bcef07），Result 段無 dev / holdout 數字、無 freeze part 2 紀錄；`git status` clean，無未提交版本 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向 |
|---|---|---|---|---|
| 🟡 | `/data/Dexmart/rag/test_rag.py:1555` ↔ `/data/Dexmart/rag/eval/bv2.py:762` | `test_bv2_status_flow` 在 HEAD 失敗：`bv2.apply("bv2-D01")` 被 1578100 新增的 guard（keep 的 notes 只能差 `alt:` token）拒絕 | `python3 -m pytest test_rag.py::test_bv2_status_flow` → `SystemExit: bv2-D01: keep / rewrite need relevant as a list of row objects … bv2-D01-02`。此 commit 在 freeze part 1 之後、本輪三個 commit 之前；不在 Filter-2 結果產生路徑上，但 repo 測試套件在 HEAD 不是全綠 | 判定是 guard 過嚴（會擋住正常的 keep 流程）還是 fixture 過時，二擇一修正；不要在 Filter-2 結果檔上動 |
| 🟡 | `/data/Dexmart/rag/eval/results/Filter2_v5.json` `paths.*.rows[*].c_answered` | 項 6「aggregates only, zh / en apart」：holdout 的 answered rate 只有 pooled 0.857，無 zh / en 分列 | 操作員無法從結果檔看出 0.857 的缺口來自 zh（偵測 recall 0.625）還是 en（0.75）；(a)、(b)、EH6 都有 by_language，唯 (c) 沒有 | 在 `f2_targets` 的 holdout 分支補 (c) 的 by_language；只是報表欄位，不改判定 |
| 🟡 | `/data/Dexmart/rag/docs/MILESTONES.md:785-791` | Result 段停在「S5a … Not yet run」，與 6e0e52b / db8e6f6 / 0bcef07 的事實不符；holdout 已花費但紀錄未寫 | 操作員按 CLAUDE.md 讀 MILESTONES 作為狀態來源，會認為 S5a 尚未跑、holdout 仍 sealed | 更新 Result 段：S5a / S5b 已跑、dev met、freeze part 2 commit、holdout 數字與「a、c not met」 |

獨立驗證
- `python3 -m py_compile *.py` → OK
- `python3 -m pytest -q test_*.py` → 296 passed, 10 skipped, 5 failed（4 個 `ModuleNotFoundError: torch`；`PYTHONPATH=.venv/lib64/python3.14/site-packages` 重跑該 4 個 → 4 passed；`test_bv2_status_flow` 仍失敗）
- 確定性：在 process 內把 `retrieve.FILTER2` 與 `GATE_FIT_PATH` 改指到 scratch 後呼叫 `run_filter2()`，`cmp` 三個輸出與 committed 檔 → `Filter2.json IDENTICAL`、`Gate_fit_TMAX.json IDENTICAL`、`Gate_fit_T48.json IDENTICAL`；`git status` 仍 clean
- 不變量：`gpu._hash(Gate_fit_*.json)` == `Filter2_freeze.json.part2.gate_fit_sha256` 兩路徑 True；Filter2.json `gate_fit_sha256` / `dev_verdict` == freeze part2 True；`gpu.detector_hash()`、`gpu._hash(short_refs.json)`、`retrieve.PATHS` == part1 True
- `python3 retrieve.py --filter2-v5` → 拒跑（檔案存在）exit 1；`ls index/gpu-sealed/*/` 最後寫入 10-27 17:14（S5b 未寫入 GPU-1 sealed store）
- 偵測器測試未涵蓋輸入（`Analyzer(F2_SWITCHES).route`）：
  - 「106 那台的額定電流是多少」→ ['pji106']（那台 在 dev 從未 fire，首次驗證）
  - "What is the peak torque of the 57 actuator?" → ['pji57']（actuator 同上）
  - "The 78 Drive" → ['pji78']（大小寫經 normalize）
  - "setting 0x4F on the 106 and the 57 drives" → []（第二個 the 打斷 closure，abandoned，不會只濾一個產品）
  - 「Node ID 78 的設定」→ ['pji78']（「的」接 設定 不在三個排除詞內，依 2(b) 設計 fire；見需操作員決定）
  - 「CiA 402 的 Node ID 設 106 的話」→ []

範圍檢查：無越界。`retrieve.DEFAULT` / `DEFAULT_DENSE` / `DEFAULT_RERANK` 未改（test_paths_outside_configs、B1 / Gate / GPU1 byte-identity 測試通過）；無 LLM 生成、無 Gate adopt、無外部 API。

需操作員決定：
- Holdout_v5 結果（兩路徑皆 holdout 未達標，spec 說 PASSED 需操作員）：TMAX short_ref row Contamination@6 0.0117（n 71，upper 0.0305）、answered 0.857、(b) met；T48 0.0211（upper 0.0493）、0.857、met。reference row 0.0476 / 0.0409，answered 0.714 / 0.740。Dev→holdout answered 落差 0.10，遠大於 item 3 預先記錄的 0.02–0.03；主因是 `ref:short` 偵測 recall zh 0.625 / en 0.75（16 題 PASS→CLARIFY）。spec 2(d) 已預告「dev recall 不是證據」；是否結案或開下一輪（加詞、放寬規則）是操作員的。
- 「Node ID 78 的設定」這類「數字為值＋的」句型依 2(b) 會 route 到 pji78（holdout 12 題 probe 均未 fire，但 probe 題型未必涵蓋此句型）。spec 只排除 時候/話/範圍；是否擴大排除清單屬下一輪規格。
- 偵測器 recall 的 compare cell 為 n 0（9 題 compare 全用 alias），spec 要求「detector recall on ref:short and ref:compare」在本 holdout 無法測得；是否補題屬操作員。
- Result 段的 10 項「For the operator at acceptance」（comma rule、abandoned 定義、named-share 判定、n=0 視為 not met、V5_EXPECT 去掉 doc 維度、無 bv6 operator sheet 等）仍待操作員裁決。

未檢查：holdout_v5 / v3 / v4 題目文字與 `/home/ben/dexmart-rag-sealed/`；AWS host 端是否已刪除題目文字、instance 是否停止、US$ 成本；`index/gpu-sealed-v5/` 分數內容與 host 輸出的對應（只看了檔案存在與時間）；Gate_fit 的 5×20 CV 數值未自行重算（只驗 byte-identical 重跑）；`reviews/` 內各次 code review 的內容。
