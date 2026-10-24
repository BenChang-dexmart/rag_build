# Memory gate for the live query encoder (BV2 acceptance decision 4), 2026-10-24

Change: commit 99a3497 (`embed.check_memory`, shared by `run_local` and `query_encoder`; test `test_live_encoder_refuses_when_memory_is_short`). Accepted together with B3 (operator 2026-10-24).

## rag-reviewer (verbatim)

結論：通過
審核範圍：BV2 Operator decisions at acceptance item 4（live query encoder memory gate）；/data/Dexmart/rag/embed.py、/data/Dexmart/rag/test_rag.py，及直接消費者 /data/Dexmart/rag/retrieve.py `_encoder`、/data/Dexmart/rag/cli.py `main`（commit b94c1e9..99a3497）

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| 1 | 「refuse … when available memory is below the model's need」 | ✅ | embed.py:91-100 `check_memory`：`avail = (virtual_memory().available + Process().memory_info().rss)/GB`，`avail < need_gb` → `SystemExit`；query_encoder 在 `import torch` 前呼叫（embed.py:142）。探測 P2：harrier 3.9 GB → 拒絕；P2b：3.9 + 0.2 rss → 接受 |
| 2 | 「refuse with a message」（「記憶體不夠就拒絕並提示」） | ✅ | P6：在 .venv 以未儲存的新問題走 `cli.main` → `SystemExit("refusing to load ibm-granite/…: 0.5 GB available to this process, needs 2.5 GB (close other programs and ask again)")`，cli.py:83 `sys.exit(main())` 會把訊息印到 stderr。`retrieve._encoder` 只攔 `ImportError`（retrieve.py:759-764），記憶體訊息原樣送出，且 lru_cache 未被汙染（P3 `currsize=0`，可「ask again」） |
| 3 | 「as `embed.py` does」 | ✅ | 同一個 `check_memory` 被批次路徑 `run_local`（embed.py:108）與 `query_encoder`（embed.py:142）共用，同一量測、同一 `need_gb` 表 |
| 4 | 「built and reviewed separately」 | ✅ | `git diff b94c1e9..99a3497 --stat`：僅 embed.py (+13/−6)、test_rag.py (+10)；無 B3 內容 |
| 5 | 測試 | ✅ | test_rag.py:1468-1475 `test_live_encoder_refuses_when_memory_is_short`，以 monkeypatch 使 available=0、rss=0 → 期待 `SystemExit` 配對訊息 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向 |
|---|---|---|---|---|
| 🟢 | test_rag.py:1471 | 新測試在模組內直接 `import psutil`，與相鄰 `test_s96_live_encoder_matches_stored_vectors` 的 `skipif` 作法不一致 | 系統 python3 沒有 psutil 的機器（psutil 只釘在 requirements-convert.txt 的 .venv）跑 `python3 -m pytest` → 此測試 ERROR 而非 skip。本機系統 python 有 psutil 7.1.0，所以目前通過 | 與 s96 測試同樣用 `find_spec` skipif，或在 .venv 跑 |

獨立驗證
- `python3 -m py_compile embed.py test_rag.py retrieve.py cli.py` → OK
- `python3 -m pytest -q -x test_rag.py` → 114 passed, 1 skipped（skipped 為既有的 s96 live-encoder 測試，需 .venv；.venv 無 pytest，與本次變更無關），55.8 s
- 確定性：.venv 下 `embed.query_encoder("granite")` 載入 14.4 s，同一新問題編碼兩次 `a == b` True，dim 768（真實記憶體 available 3 GB ≥ 2.5）
- 測試未涵蓋的輸入：
  - P1 邊界：available 恰等於 2.5 GB → granite 接受（`<` 非 `<=`，與 run_local 原行為一致）
  - P2/P2b：harrier 3.9 GB → 拒絕；3.9 GB + rss 0.2 GB → 接受（rss 計入，與 docstring 相符）
  - P3：經 `retrieve._encoder("granite")` 在 0.1 GB → 收到記憶體訊息（非 .venv 訊息），cache `currsize=0`
  - P6：.venv 內 `cli.main([未儲存的新問題])` 在 0.5 GB → SystemExit 帶完整提示訊息
  - P4/P5：五個 LOCAL 模型在 100 GB 全部接受；未知名稱 → `KeyError`（與 `LOCAL[name]` 既有行為相同）
- `git status --short` → clean；`git log` 最新即 99a3497

範圍檢查：無越界（只抽出 `check_memory` 並在 `query_encoder` 加一次呼叫；無新依賴、無 B3、無 retriever/threshold 變動）

需操作員決定：
- `need_gb` 門檻沿用批次嵌入的全程序峰值（granite 2.5 GB、harrier 4.0 GB；S9.2 量的是 8 個長 chunk 批次編碼）。單一問題的即時編碼實際需求較低（granite fp32 權重約 1.2 GB），所以 available 在約 1.5–2.5 GB 之間時 CLI 會拒絕回答，雖然其實可能跑得動。spec 寫「as `embed.py` does」，故本實作合規；若要為即時路徑另量一個較低門檻，需操作員決定。

未檢查：`.venv/bin/python -m pytest`（venv 無 pytest）；真實低記憶體（非 monkeypatch）下的拒絕；bge-m3 / qwen3 / harrier 的即時載入；pipeline.py 是否會在新問題路徑觸發此 gate。

## Handling (claude_2)

- 🟢 finding: one-line `skipif(find_spec("psutil") is None)` guard added, same pattern as the neighbouring test. A mechanical guard with no behaviour change, so it was applied without a separate triage agent.
- Lower threshold for the live path: not built. The operator chose "as embed.py does"; a separate, lower measured threshold is offered at B3 acceptance as an option, not a default.
