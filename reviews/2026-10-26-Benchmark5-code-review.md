# Benchmark-5 code review (2026-10-26)

`reviewer` agent, read-only, verbatim. Scope: commits 11e12cd and 61c434b (`eval/bv2.py`, `eval/benchmark.py`, `embed.py`, `pipeline.py`, `test_bv5.py`).

## Round 1 (11e12cd, verbatim)

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | eval/bv2.py `_overlap_pairs`（`if STAGE != "bv4": return benchmark.overlap(ho, ref)`） | Benchmark-5 沿用 Benchmark-4 item 2，規定證據重疊檢查要分兩類比：ambiguous 只對 ambiguous，其餘只對其餘。但這個分類只在 bv4 生效，bv5 拿全部 v2 dev 當參考，其中包括 16 題 ambiguous。我讀了 dev 檔（未封存）：這 16 題有 50 條 evidence，分布在 canopen、mit、pji57、pji78、pji106。 | 一題 answerable 的 en- 或 ho5- 題，如果它的 evidence 跟某題 ambiguous dev 題在同一 section 裡相等，或互相包含（≥8 字），`overlap` 會把它標出來，`drop_overlap dev|holdout` 就把它丟掉。照 Benchmark-4 item 2，這一對本來不該算（ambiguous 不是事實題）。PJI 和 MIT 本來就快被 dev 用光，這會讓本可保留的題目被多丟。 | bv5 也套分類，或者參考集先濾掉 `category == "ambiguous"`（bv5 新題只有 answerable）。再補一個測試：參考裡放一題 ambiguous，證據跟新題相同，不能被標出。 |
| 🟡 應修 | test_bv5.py:58 `test_bv5_dev_plan_quotas_prefix_and_refusal`，最後的 `pytest.raises(..., match="merged English dev file first")` | 這個測試沒有 monkeypatch `benchmark.BENCH_EN`，斷言能過，只是因為真的 `eval/benchmark_v2_dev_en.jsonl` 目前還不存在（已確認不存在）。 | 本階段一跑 `--stage bv5 merge dev`，真檔就會寫出來。之後在 tmp WORK 裡 `plan("holdout")` 會成功，`raises` 失敗，測試轉紅。也就是說，這個測試會被本階段自己正常的下一步弄壞。 | 在這個測試裡把 `BENCH_EN` patch 到 tmp 下一個不存在的路徑（像 `toy` fixture 那樣）。 |
| 🟡 應修（規格衝突，需主線程或操作員決定） | embed.py:106-112 `queries_v4()` 和 `queries()`；embed.py:348 `SETS["holdout_v4"]` | 有一處規格和規格之間的不一致。Benchmark-5 item 6 要 embed 在檔案存在時就納入新檔；GPU-1 item 8 卻寫明 freeze 之後「only then is holdout_v4 embedded」（本機只做 TIGPU / TCPU lanes），item 6 也要求 v4 的 pairs 寫到 `index/gpu-sealed/`。 | `merge holdout` 之後、`GPU1_freeze.json` commit 之前，只要在本機跑任何 `embed.py --model X`（例如 S2 前補嵌 en dev），就會把 ho5 題的向量寫進 `index/dense/<model>/`。若跑 m3，還會把 v4 題對 chunk 的分數寫進 `m3-*` 的 scores.jsonl。這發生在 freeze 之前，也不限於凍結的 config。另外 `--rerank-score --sets holdout_v4` 在 freeze 前沒有任何 guard，會寫進 `index/rerank/`。 | 依 rag/CLAUDE.md 這要回報差異，不自行選邊。一個做法是 `queries_v4` 和 `SETS` 只在 `GPU1_freeze.json` 存在時才納入 `HOLDOUT_V4`；另一個是 holdout 等 freeze 之後才 merge。 |
| 🟢 可選 | test_bv5.py:58 | 實作者聲稱 en dev 的 CANopen 題只用 v2 dev 已經用過的 section（bv2.py:215），程式確實這樣寫，但沒有測試鎖住。 | 日後如果 dev 的 pool 被改成也含 fresh section，holdout_v4 的 CANopen pool 會在沒人發現的情況下變小，現有測試都不會失敗。 | dev plan 測試補一條斷言：dev CANopen 的 sections ⊆ v2 dev 已用的 sections。 |

其餘對照規格檢查後沒有問題：
- **配額**：holdout 240 題，英文 84 題，CANopen 120，各 PJI / MIT 和 cross 各 24；plan 要求的 doc_form 至少 24 題；en dev 共 80 題，類別比例依 v2 dev 的 answerable PASS 題（244 題）。
- **封存**：holdout 的 check、merge 和 validate 只印 id 和數字；bv5 封鎖了 `sample` / `sheet`。
- **工作目錄與 id 前綴**：工作目錄是 `/home/ben/dexmart-rag-sealed/bv5`，前綴是 `en` 和 `ho5`，和現有 id 不衝突。
- **同事實參考集**：en dev 對 v2 dev；holdout 對 v2 dev 加已 merge 的 en dev；en dev 還沒 merge 時 holdout 的 plan 和 overlap 會拒跑；同一檔內的重疊也有檢查。
- **merge**：先用 seed 0 洗牌再編號。
- **lexical overlap**：分語言只印數字。
- **既有行為**：bv2 / bv4 不變，`_ref` 對非 bv5 仍回傳 `_v1() + _drafts("dev")`，新參數都有預設值，test_rag.py 沒有直接呼叫這些函式。`full_set()` 對既有檔案的結果等於原本的 `not sealed`。
- **embed meta**：`truncated` / `truncated_v2` 仍只讀 `queries_v1` / `queries_v2`。

Benchmark-5 item 3 要求報「v4 題的 evidence section 也出現在 selection set 裡的比例」。selection set 依 GPU-1 item 1 包含 holdout_v2 和 v3，但 merge 只算了相對 v2 dev 加 en dev 的題數。我把這條讀成 GPU-1 計分時的報告項目，所以不算本 commit 的 finding。但目前沒有任何程式碼在算它，而 holdout_v3 的 CANopen 和 v4 用的是同一個 fresh pool，所以這個比例預期會很高。

未檢查：pytest 沒跑（依指示）；`eval/holdout_v3.jsonl` 和 `/home/ben/dexmart-rag-sealed/` 沒開；`retrieve.candidates` 怎麼處理新的 SETS 鍵沒查；pipeline.py update 對新檔沒有測試，也沒實跑；gpu.py 等未追蹤檔不在範圍內；Benchmark-5 item 6 說的「pool include the new files」具體指哪個 pool 沒追查。

## Decision by claude_2 on the spec conflict

holdout_v4 is embedded and rerank-scored only once `eval/results/GPU1_freeze.json` exists; en dev whenever present. This satisfies Benchmark-5 item 6 and GPU-1 items 6 and 8 without a spec edit.

## Round 2 (61c434b, verbatim)

結論：可以合併

All four findings are fixed in 61c434b, and the fixes add no new 🔴. I only read the diff; I ran no pytest and loaded no models.

| 原 finding | 狀態 | 依據 |
|---|---|---|
| 🟡 bv5 overlap compared new questions against ambiguous v2 dev questions | 已修 | eval/bv2.py:430-431: in bv5 mode, `ref` now drops `category == "ambiguous"` before the overlap check. This matches Benchmark-4 item 2, since bv5 writes answerable questions only. test_bv5.py:139-143 adds an ambiguous reference row whose evidence equals ho5-H01-03's and asserts the pair is not flagged, in both the dev and holdout directions. |
| 🟡 test_bv5.py:58 passed only because the real en dev file did not exist yet | 已修 | test_bv5.py:87 patches `BENCH_EN` to a missing path in tmp before `plan("holdout")`. The test no longer breaks once `merge dev` writes the real file. |
| 🟡 holdout_v4 could be embedded / rerank-scored before the GPU-1 freeze (spec conflict) | 已修 | Main thread chose: holdout_v4 only after `GPU1_freeze.json` exists, en dev whenever it exists. eval/benchmark.py:32 adds `GPU1_FREEZE`. embed.py:109 adds `HOLDOUT_V4` to `queries_v4()` only when the freeze file exists; every path that reads `queries()` (want, m3, speed) goes through that function. embed.py:985-986 rejects `--rerank-score --sets holdout_v4` with `ap.error` before any candidate or model work. The test covers both states (missing / present) and the rejection. |
| 🟢 no test locked en dev CANopen sections to sections v2 dev already uses | 已修 | test_bv5.py:69-71 asserts `can_secs` is non-empty and ⊆ the sections v2 dev uses. |

需上機確認：none.

未檢查：whether `gpu.py` and the other untracked scripts read holdout_v4 before the freeze (not named in this round); test results (pytest not run as instructed); `eval/holdout_v3.jsonl` and `/home/ben/dexmart-rag-sealed/` not opened.
