# Rerank iGPU backend: code review (reviewer agent, Opus), 2026-10-25, verbatim

Fixes by claude_2 after this review: (1) measure_rerank stamps meta.json right after the reranker loads; (2) reranker() refuses an IR without conversion_check.ok true (fail closed); (3) one conversion attempt per model, an 'attempt started' record written first; (4) Rerank.json marks a failed conversion as skipped. Test added: test_rerank_reranker_refuses_ir_without_passed_conversion_check. Suite: 196 passed, 4 skipped.

結論：有阻擋問題

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 必修 | /data/Dexmart/rag/embed.py:399, :462-466 | `measure_rerank` 不再於開頭 stamp `settings`（註解說 `rr_summary` 會 stamp），但 `rr_summary` 第一行先呼叫 `load_rr` → `rr_meta`。這時 `scores.jsonl` 已存在而 meta 沒有 `settings`，所以直接 `SystemExit`。 | 我在 scratchpad 用 `gte-rr` 的實際 meta.json 副本離線重現了：`gte-rr/meta.json` 現在沒有 `settings`，`rr_append(name, [])` 即使 0 列也會建立 `scores.jsonl`，所以停在 N=10 時也一樣，接著 `rr_summary` 丟出 "scores.jsonl without settings in meta.json; refusing to use it"。結果：item 0 整段量測（timing、parity、need_gb）全部丟失，`live` 沒寫入。已 append 的 N=20 分數留在 store 裡，之後 `--rerank-measure` 會在 :399、`--rerank-score` 和 live `_rr_scorer` 會在 `load_rr` 被拒，直到操作員手動刪掉 `scores.jsonl`。正在跑的 bge 轉換（PID 91821）成功後存的 meta 也沒有 `settings`，所以兩個模型下一次 item 0 都必定出錯。 | 在 `tok, model = reranker(name)` 之後加一行 `rr_save(name, rr_meta(name, chunks, stamp=True))`（和 `run_rerank` 同順序：轉換沒成功就不會留下 stamp），並修正 :399 的註解。再補一個離線測試：fake reranker 加 `_fake_ir`，跑完 `measure_rerank` 的尾段。 |
| 🔴 必修 | /data/Dexmart/rag/embed.py:318-329, :168-173 | 轉換器在檢查之前就寫入 `ir_sha256.json`。`reranker()` 只核對 hash，不看 `conversion_check.ok`，等於 fail-open。 | 程序在 :318（寫 json）到 :329（rmtree）之間被 SIGKILL 或 OOM killer 殺掉時，`except BaseException` 攔不到。結果是 IR 留在磁碟上、hash 對得上、meta 裡沒有 `conversion_check`。之後 `reranker()` 會照常載入這個沒通過檢查的 f16 IR，item 0、各 tier 和 live 都用它計分並寫進 store，沒有任何訊息，違反 spec B「A failed check: the IR is removed and the model is skipped」。write-once 規則還會擋住重新轉換。這個空窗現在就存在：`bge-rr-m3/ov/ir_sha256.json` 20:19 已寫入、沒有 meta.json，轉換程序 RSS 約 3.4 GB（約占記憶體 48.6%）。 | 在 `reranker()` 的 hash 檢查之後加：`if (rr_meta(name).get("conversion_check") or {}).get("ok") is not True: raise SystemExit(...)`，不需要 import openvino，gte-rr 的 `ok` 是 true 會通過。可再把 `ir_sha256.json` 的寫入移到 `ok` 之後。`_fake_ir` 系列測試要同時寫入含 `conversion_check: {"ok": true}` 的 meta。 |
| 🟡 應修 | /data/Dexmart/rag/embed.py:268-303, :327-331 | spec「One conversion attempt per model; a failed check means skipped」沒有落實：失敗後 IR 被刪，再跑一次 `--rerank-convert` 不會被擋，`conversion_check` 會被覆寫。:291-303 的 rebuild 檢查（missing/unexpected、buffer、code path）失敗時直接 `SystemExit`，不寫 `conversion_check`。 | bge 轉換失敗後有人重跑：第一次失敗的紀錄被覆蓋，等於重試了一次。或者 rebuild 檢查失敗時 meta 裡什麼都沒留，「reported」的要求沒做到。 | 開頭 `meta.get("conversion_check")` 已存在就拒絕（需操作員處理）。把 :291-303 的失敗也寫成 `conversion_check={"ok": False, "error": ...}` 再結束。 |
| 🟡 應修 | /data/Dexmart/rag/retrieve.py:1631 | `run_rerank_stage` 判斷 skipped 只看 `embed.RERANK[m]["skipped"]`，轉換失敗（`conversion_check.ok` 為 False）的模型不會標成 skipped。 | bge 轉換失敗後，Rerank.json 對它顯示 "not measured"、tier 2，而不是 "skipped: conversion check failed"，與 spec B「the model is skipped, reported」不符。 | skipped 改成 `RERANK[m].get("skipped") or ("conversion check failed" if metas[m].get("conversion_check", {}).get("ok") is False else None)`。 |

已查無問題：IR hash 檢查的 mismatch 和缺 json 都會拒絕；`rr_settings`／`rr_config` 不 import openvino（只讀 `ir_sha256.json`）；store 路徑不碰 openvino（有測試）；`rr_score` 遇到 non-finite 時在 append 之前就 raise；`rr_summary` 會拒絕含 non-finite 的 store；`conversion_ok` 的 shape、NaN、順序、0.1、Spearman 判斷正確；`rr_need_gb` 取較大值並向上取整；early stop 與 `rr_eligibility` 的 reason 一致；parity 在 N=10 或 N=20 時取的切片和 per-question 分數一致；`run_rerank` 先呼叫 `reranker()` 再 stamp。

需上機確認：
- 編譯後的 IR 是否接受 tokenizer 的 int64 numpy 輸入，以及 batch 和長度是否為 dynamic shape（convert 時 example 是 batch 2）。
- bge-rr-m3 實際的 f16 conversion_check 和 parity 數值。
- `gpu_holders` 看不到其他使用者的程序（`/proc/<pid>/fd` 遇到 PermissionError 會被跳過）。
- MemAvailable 的 drop 是否完整涵蓋 iGPU 的 shared memory。

未檢查：
- 實際 GPU、OpenVINO 行為與真實模型（沒跑）。
- `test_rag.py:2389` 的 truncation/numpy 測試：system python 缺 tokenizers 被 skip，這次的修改實際沒跑到。.venv 沒有 pytest；其餘 23 個 rerank 測試用 system python 通過。
- 正在跑的 PID 91821（`--rerank-convert bge-rr-m3`）跑的就是這版程式碼，沒有去動它。上面兩個 🔴 要在 item 0 之前修好。
- 沒有 trace 這次修改以外的 `retrieve.py` 模組。
- 離線重現腳本：/data/tmp/claude-1000/-data-Dexmart-rag/1fade3ae-b7eb-4b99-9ef9-290206c58d4c/scratchpad/sim.py
