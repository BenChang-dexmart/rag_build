# Gate amendment 2026-10-26 (acceptance item 8): reviews, verbatim

Commit under review: `5eaa69e`.

## rag-reviewer

結論：通過
審核範圍：Gate（amendment 2026-10-26, acceptance item 8）＋驗收紀錄；commit `5eaa69e`：`/data/Dexmart/rag/retrieve.py`（`GATE_ADOPTED`、`gate_fit_load`、`gate_live`、`retrieve()` 尾段）、`/data/Dexmart/rag/test_rag.py`（autouse fixture、新測試）、`/data/Dexmart/rag/cli.py`（`gate` 的直接消費者）、`docs/MILESTONES.md` Gate 段、`docs/ACCEPTANCE-2026-10-26.md`、`docs/HANDIN.md`、`docs/PLAN.md`、`docs/PROJECT_CONTEXT.md` §二

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| 1 | Amendment item 6：「Gate is adopted (`retrieve.GATE_ADOPTED = True`), so a missing `Gate_fit.json` or one that adopts no candidate gives `result["gate"]` = `UNAVAILABLE` with reason `NO_FIT`, never an absent field」 | ✅ | retrieve.py:1770 `GATE_ADOPTED = True`；retrieve.py:2261 `if gf or GATE_ADOPTED`；探測 P1（4 題，含 0 hits）、P3（adopt 無 thresholds）、P4（adopt 無 candidate）皆 `UNAVAILABLE ['NO_FIT']` |
| 2 | Gate item 1：「no fit gives UNAVAILABLE / NO_FIT … a different live path … gives `UNAVAILABLE` / `OTHER_PATH`」優先序 | ✅ | gate_live retrieve.py:2168-2171 先查 NO_FIT 再查 path；探測 P5（真實 fit、`dense=None`）→ `OTHER_PATH`，P1（無 fit、`dense=None`）→ `NO_FIT` |
| 3 | Gate 段：「Gate never changes the hits」；amendment「Thresholds, candidates and outputs of `--gate` unchanged」 | ✅ | 探測 P1 四題 `GATE_ADOPTED` 開／關 hits 相同；`git show 5eaa69e -- retrieve.py` 只動常數與 `retrieve()` 尾段兩行，`run_gate` 未改 |
| 4 | Amendment：「Test: `test_gate_adopted_without_usable_fit_is_unavailable_not_absent`」 | ✅ | test_rag.py:2835-2848 存在，涵蓋遺失檔與 `adopt: false` 兩情境；`pytest -k gate` 26 passed |
| 5 | Gate item 6：「`cli.py` prints the decision first, and in `--prompt` mode on stderr」對 UNAVAILABLE 仍成立 | ✅ | cli.py:34-40, 93；探測 P1 `cli.gate_line` → `gate: UNAVAILABLE (NO_FIT); candidate None; escalate_checked False`，無例外 |
| 6 | CLAUDE.md：「只有操作員核准後才能修改 `docs/MILESTONES.md` 的規格條文，並註明日期」 | ⚠️ | MILESTONES.md:685 註明日期與引用操作員「全部按照你認為可以達到企業級RAG去建議跟設計」；ACCEPTANCE 第 8 項寫明原建議「交件後」被 claude_2 改為「現在做」。這是概括授權而非對本條修訂的明示核准，見「需操作員決定」 |
| 7 | ACCEPTANCE 第 3 項聲稱：內顯不可用時 `retrieve()` 明確報錯不靜默降級 | ✅ | embed.py:485 `raise SystemExit("no OpenVINO GPU device …")` |
| 8 | HANDIN.md:3 聲稱「四個階段的審核都已通過」 | ✅ | reviews/2026-10-25-{Dense2,Rerank,Benchmark4-scoring,Gate}.md 各有最終「結論：通過」行（第 2 輪） |

發現
沒發現問題

獨立驗證
- `python3 -m py_compile retrieve.py test_rag.py cli.py` → COMPILED
- `python3 -m pytest test_rag.py -q -k gate` → 26 passed, 176 deselected (20.8 s)
- `python3 -m pytest test_rag.py -q` → 196 passed, 6 skipped (99 s)
- `git status --short` → 乾淨；`eval/results/Gate_fit.json` 在磁碟上 `adopt: True, candidate C, t_lex 11.492`
- 確定性（P2）：同一題 `retrieve()` 兩次，`json.dumps(sort_keys=True)` 完全相同（含 `gate`、`trace.gate_features`）
- 測試未涵蓋輸入（`GATE_FIT` 指向不存在檔、`GATE_ADOPTED=True`、`dense=None, rerank=None`）：
  - 「CANopen Heartbeat 時間怎麼設定」→ `UNAVAILABLE ['NO_FIT']`，n_hits 6，開／關 hits 相同
  - 「MIT 模式 Kp Kd 範圍」→ 同上
  - 「OMS2 外接電源 J1 腳位」（alias 路徑）→ 同上
  - 「zzzz qqqq xyzxyz」（0 hits）→ `UNAVAILABLE ['NO_FIT']`，`gate_features` 不崩潰，n_hits 0
- `Gate_fit.json = {"adopt":{"adopt":true,"candidate":"C"}}`（無 thresholds）→ `NO_FIT`；`candidate: null` 有 thresholds → `NO_FIT`
- 真實 fit、`dense=None` → `UNAVAILABLE ['OTHER_PATH']`；真實 fit、預設路徑（rerank scorer 以測試 fixture 方式替代）「PJI57 的額定轉矩是多少？」→ `PASS ['OK']` candidate C
- `Gate_fit.json` 內容為 `{not json` → `retrieve()` 拋 `JSONDecodeError`（見需操作員決定）

範圍檢查：無越界。diff 僅加一常數、改一條件、一句 docstring、一則測試與 fixture 一行；未動門檻、候選、`run_gate`、檢索路徑。

需操作員決定：
- Spec 條文修訂的授權基礎：Gate item 6 原文「Otherwise Gate is reported, not adopted, and `result["gate"]` is absent」被 amendment 覆寫，依據是操作員對 13 項的概括回覆「全部按照你認為可以達到企業級RAG去建議跟設計」，且 claude_2 自行把第 8 項從「交件後」改成「現在做」。是否視為對 MILESTONES 規格條文的核准，請操作員確認。
- `Gate_fit.json` 存在但損毀（非合法 JSON、或缺 `adopt` 以外的 `path`/`corpus` 鍵而 `adopt.adopt` 為 true）時 `retrieve()` 直接拋例外中止，不是 `UNAVAILABLE`。Spec 只規定「missing」與「adopts no candidate」兩情境；「損毀 fit 應中止還是 UNAVAILABLE」未定義。
- PROJECT_CONTEXT 與程式不一致（本 commit 只更新了 reranker 一行）：PROJECT_CONTEXT.md:202 仍寫 dense lane「只用於 benchmark，尚未融合、未進答案路徑（`retrieve.DEFAULT` 仍是 BM25）」，而 retrieve.py:59 `DEFAULT_DENSE = "granite"` 已在預設答案路徑融合（S9 PASSED）；PROJECT_CONTEXT.md:205-206「6GB RAM／無 GPU」與 HANDIN「6.9 GB、Intel 內顯跑 rerank」亦不一致。是否同步更新由操作員決定。
- `test_gate_retrieve_hits_unchanged_k_independent_and_escalate_checked_false`（test_rag.py:2832）仍斷言「not adopted → `gate` 不在結果」，只在 fixture 把 `GATE_ADOPTED` 關掉時成立；生產常數為 True 時此行為不存在。是否保留該斷言作為「旗標關閉」情境的測試，或改寫，由操作員決定（非失敗，僅語意）。

未檢查：未重跑 `python3 retrieve.py --gate` 驗證 `Gate_fit.json`／`Gate.json` 逐位元組不變（會寫入 `rag/eval/results/`，超出唯讀規則；以 diff 確認 `run_gate` 未改作替代）；未在真實 iGPU 上跑 gte-rr（探測以 fixture 同款的確定性替代 scorer 取代）；未核對 ACCEPTANCE 第 1–13 項中與 Gate amendment 無關的決定內容（第 4、5、6、9、10、13 項）；HANDIN/PLAN 其餘數字未逐一對 `eval/results/*.json` 覆核。

## Code review (reviewer agent)

結論：可以合併

沒發現問題

我核對過的地方：
- `gate_live(None, ...)`（/data/Dexmart/rag/retrieve.py:2162-2177）：`a = {}`，`thresholds` 和 `candidate` 都是 None，所以回傳 `UNAVAILABLE` / `[NO_FIT]`，`escalate_checked False`。Gate_fit.json 存在但 `adopt.adopt` 為 False 時，`gate_fit_load()` 會回 None（retrieve.py:2154-2159），走的是同一條路。我實際跑出 `{'decision': 'UNAVAILABLE', 'reasons': ['NO_FIT'], 'thresholds': None, 'candidate': None, 'escalate_checked': False}`。
- hits：retrieve.py:2260-2265 只多了 `trace["gate_features"]` 和 `result["gate"]`，`out` 和 `found` 都沒動。所以 hits 不變，新測試也有比對。trace 唯一的差別是：沒有 fit 時現在也會多 `gate_features`。這跟原本「有 fit」時的行為一樣，`cli --trace` 會多印一行 `gate features: ...`，符合預期。
- `--gate`、Gate_fit.json、Gate.json：整個 repo 只有 retrieve.py:1770 和 retrieve.py:2261 用到 `GATE_ADOPTED`。`run_gate`、`gate_collect`、`gate_report` 都不呼叫 `retrieve()`（retrieve.py 裡沒有其他地方呼叫它），所以這三個輸出不會變。
- cli.py 處理 UNAVAILABLE gate：`gate_line`（cli.py:34-36）印出 `gate: UNAVAILABLE (NO_FIT); candidate None; escalate_checked False`，我實際跑過。`render`（cli.py:40）和 `--prompt` 時寫到 stderr（cli.py:93-94）都只看 `"gate" in res`，不會出錯。整個 repo 裡呼叫 `retrieve()` 的只有 cli.py。
- fixture（test_rag.py:25）會被它蓋掉的情況：其他測試都在 `GATE_ADOPTED=False` 下跑，所以 test_rag.py:2812 和 test_rag.py:2832 的 `"gate" not in` 檢查的是正式環境已經不會發生的分支。正式環境的情況（fit 遺失、fit 未採用）由新測試 test_rag.py:2835-2848 補上，兩個分支都有測到，我找不到會因此漏掉的失敗情境。
- 測試：我只跑了 `-k "gate_adopted_without or gate_retrieve_hits_unchanged or gate_cli or s7_cli_output"`，4 passed。整套 200 passed / 2 skipped 是你的說法，我沒有重跑。

未檢查：整套測試沒重跑；docs/ 底下的文件內容（MILESTONES Gate item 6 修訂條文的核准程序），只比對了它和程式行為一致；`gate_features` 本身的特徵計算是舊程式，沒有重審；模型、iGPU 載入的實際執行。
