結論：需要修改

範圍：`git diff -- retrieve.py embed.py .gitignore`，新檔 mvp_index.py、test_mvp_index.py。沒有 🔴；PASS（沒有 🔴 項目）。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | embed.py:1249-1253（queries_v5 / queries_v6 / `--rerank-score --sets`）| MVP 模式只擋了 `queries()`；明確的 holdout 旗標仍然有效，而且這幾條路徑沒有導向 MVP。| `DEXRAG_MVP=1 embed.py --model m3 --v6`：queries_v6 會開 holdout_v6（llm1.v6_questions）。`out = llm1.V6_EMB` 是 PJI 的 sealed store，run_m3 卻是對 index_mvp 的 chunks 算分數，結果附加到 PJI 的 v6 store，還把 MVP 的 corpus hash 寫進它的 meta.json，之後 PJI v6 的 load_scores 會因為「another chunk set」而停下。`--v5`（holdout_v5）、`--rerank-score --sets holdout_v2/v3/v4`（寫到沒導向的 ROOT/index/rerank）也一樣。這違反了「embed.py 在 MVP 模式下絕不開 holdout 檔」，test_mvp_index 只測了 `queries()`。| 在 embed.main 開頭加：`if retrieve.MVP and (a.v5 or a.v6 or a.rerank_score or a.rerank_measure or a.rerank_convert or a.live): ap.error(...)` |
| 🟢 可選 | retrieve.py:149、1871、2358；mvp_index.py:9 | docstring 說 cli.py 可以在 DEXRAG_MVP=1 下使用，但 retrieve() 在 MVP 下遇到沒有產品的問題會崩潰。| GATE_ADOPTED=True，所以 retrieve() 一定會呼叫 gate_features → names_product。route 沒有產品時（CLARIFY 類，dev 有 8 題）會建立 `Analyzer(GATE_SWITCHES)`（bare_model），`re.search(r"[0-9]+", "dev")[0]` → TypeError（已實測：MVP 模式 `Analyzer(GATE_SWITCHES)` 丟出 `TypeError 'NoneType' object is not subscriptable`）。mvp_index 的評測不經過 retrieve()，所以結果數字不受影響。| 要嘛把 docstring 裡的 cli.py 拿掉，要嘛在 MVP 下讓 `_numbers` 跳過沒有數字的產品 id |
| 🟢 可選 | mvp_index.py:107、126 | `--eval` 不帶 `--label` 時，會把結果檔已記錄的 corpus_label 覆蓋成 null。| 實測：依任務說明跑 `python3 mvp_index.py --eval`，結果檔只差在 `"corpus_label": "corpus_v2 as of 2026-10-31 03:50 (Codex second pass in progress; not final)"` → `null`（其餘都一樣）。我已從備份還原原檔。| 沒給 `--label` 時沿用舊檔的 corpus_label，或者讓 `--label` 成為必填 |

已核對（沒有問題）：
- 預設路徑：unset 時 INDEX、REGISTRY、MANIFEST、EMBEDDINGS、embed.OUT、DEFAULT_DENSE/RERANK 都跟原本相同，benchmark.CHUNKS 不變；新增的只有 `import os`。test_default_paths_unchanged 有覆蓋。
- MVP 下 `queries()`/`queries_v1()`/`queries_v2()` 只讀 mvp_dev.jsonl，test 用 open/read_text hook 驗證過沒碰到 holdout。drift_check 與 run_m3 的 probe 取自 queries_v2() → []，所以不讀 PJI 檔。
- run_m3 的 dense check 讀 index_mvp/embeddings/bge-m3（MVP 是 fp32 prefix），key 一致。load_scores 會檢查 corpus_hash，所以 index 過期時會停下，不會靜靜算錯。
- 命中規則：80 個 PASS evidence 中，79 個在 chunk 裡可達；不可達的 1 個（mvp-145 item 3，p.13）任何 chunk 都找不到這段文字，已寫在 evidence_unreachable，all@6 也算它 miss。最短的 evidence（8–12 字元，例如「0 ~ 1000 ms」）加上頁碼限制後，每個只命中 1 個 chunk（mvp-022 命中 2 個），沒有因為太寬鬆而灌水。366 個 chunk 都有 pages。
- Routing：PASS 60 題、ABSTAIN 7 題都有 product；CLARIFY 8 題沒有 product → want=[]，符合規格。75/75。
- 測試：`pytest test_mvp_index.py test_bv9.py` 45 passed。`--eval` 重跑的數字與結果檔相同（只有 label 不同，見上表）。

需上機確認：無（純 CPU 離線，沒有硬體）。

未檢查：完整 build（ingest + embed，沒跑）；index_mvp 是否就是目前 corpus_v2 的版本（label 寫著 Codex second pass 進行中，結果檔用 report.json 的 sha256 記錄它的來源）；PJI terminology.json（terms switch）套到 MVP 的效果；mvp_answer.py、corpus_v2/ 內容；sealed holdout 與 eval/holdout*（依指示沒開）；deploy/tests 的既有失敗。


## claude_2 處理（2026-10-31）

- 🟡 已修：DEXRAG_MVP=1 時，embed.py 拒絕 --v5／--v6／--rerank-*／--live／--speed。測試：test_mvp_index.py::test_mvp_numberless_ids_and_embed_guard。
- 🟢 已修，但換了做法：一開始改的是 Analyzer._numbers，但 Analyzer.__init__ 的原始碼雜湊被 LLM1_freeze 鎖住（gpu.detector_hash），改了之後 test_gen1、test_package 等出現 stale，所以已還原。現在改成 MVP 模式下 retrieve() 跳過 Gate：index_mvp 沒有擬合過的 Gate，原本也只會回 UNAVAILABLE。cli 遇到 CLARIFY 題已實測不會崩潰。測試：test_mvp_index.py::test_mvp_no_product_question_and_embed_guard。
- 🟢 已修：--eval 沒帶 --label 時，沿用結果檔原本的 corpus_label。
