# MVP-3 eval code review (reviewer agent, 2026-11-02)

Scope: `mvp3_gpu.py` `evaluate()` and helpers (commit ae1c224), first real run `eval/results/MVP3_T48_dev.json`. Verbatim report below.

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | /data/Dexmart/rag/mvp3_gpu.py:189（並見 :96-106、:126） | `g = gem.get(q["id"], rule.route(q["question"]))` 在缺少 gemma 輸出時會悄悄改用 rule route。這和 `gemma_routes` 自己的 docstring（:97「missing → []」）不符。 | 主機上 `llm1_host.py` 失敗或碰到 deadline 時，`gpu_mvp3.sh` 印出 `PRODUCT ID FAILED`（FAIL=1），但照樣打包 `mvp3_result.tgz`。這時 `gemma4-26b-moe.jsonl` 不存在或缺了部分題目，`gemma_routes()` 回傳 `{}` 或少了那些 id。`evaluate()` 對這些題目用的是 rule route，結果 `first_stage_gemma`、`t48`、`gemma_route_ok`、`routing.gemma` 都掛著 gemma 的名字，數字其實是 rule route 的，沒有任何警告。 | 要明確失敗：`len(gem) != len(dev())` 就 `sys.exit`，或把缺少的 id 寫進輸出、讓 `t48` 標成 not run。不能直接改成 `.get(id, [])`：主機上的 `candidates()`（:126）對缺少的 id 只算了 rule route 的 pair，強制用 `[]` 會要求沒算過的 pair，然後丟出 `NotScored`。雖然也會失敗，但失敗原因是錯的。 |

本次執行沒有觸發這個 fallback，所以 eval/results/MVP3_T48_dev.json 的數字成立：
- `gemma4-26b-moe.jsonl` 有 150 行，key 不重複，id 集合和 `eval/mvp3_dev.jsonl` 完全一致。gemma 回了 136 題 `named`、14 題 `none`，沒有無法解析的輸出。
- 離線重算確認 gemma 和 rule 的 route 只在 mvp3-203 不同：rule 是 `['omx']`，gemma 是 `['canopen','omx']`。另有 5 題兩邊都回了多產品，結果相同（019/020/084/090/208），所以 routing 是 gemma 144/150、rule 145/150。
- route forcing 確實有作用：在 mvp3-203 上，`None` 和 `['omx']` 都是 16 個候選，`['canopen','omx']` 和 `[]` 都是 50 個，`last_route` 也跟著改變。兩個 route 下 `first_rank` 都是 1，所以 first_stage_rule 和 first_stage_gemma 在 120 題上全部相同，這是預期結果，不是 forcing 失效。

已確認、沒有問題的部分：
- forcing 不會在 lane 之間或題目之間外洩。三個 lane 各有自己的 `Analyzer`，lambda 用 `orig=orig` 綁定各自的原始 route。`forced[0]` 每題結束後重設為 None。`rule` 是另一個沒被 patch 的 `Analyzer`。`evaluate()` 沒有包 `Cached`（不像 `mvp_index.evaluate`），所以不會有以 query 為 key 的 memo 讓 route 在三欄之間外洩。三個 lane 的 router 都會被呼叫（DEFAULT 含 product_filter）。`Fused` 會檢查三個 lane 的 route 一致。
- 缺少 rerank 分數時 `retrieve.stored_scorer`（retrieve.py:1573）會丟出 `NotScored`，不會被悄悄補值。eval 能跑完，代表每個 pair 都在 store 裡：6993/6993，和主機 log `mvp3 rerank: {'pairs': 6993, 'scored': 6993, 'status': 'run'}` 一致。`embed.pair_key` 就是 `retrieve.pair_key`，兩端都用 `prefix_text(c, c["text"])`。
- `Reranked` 的 n = k = 50，沒有 tail，所以不會出現 `ce_score=None` 的列。Dense 和 Scored 缺 query 向量或分數時會丟出 KeyError。
- hit 定義（`mvp_index.matches` / `first_rank`）沒問題：`first_rank` 從 1 起算，`<= k` 正確，`min((x for x in per if x))` 不會把 rank 0 排除錯。PASS 題目都有 evidence，每筆 evidence 都有 text（空字串會讓任何同頁 chunk 都算命中，但這種情況不存在）。`Reranked` 回傳的 copy 保留了 `doc_id`、`pages`、`text`。
- 分母都對得上：PASS 共 120 題；zh 60 + en 60 = 120；value 72 + meaning 30 + setup 18 = 120，資料裡只有這些語言和類別。routing 的分母是全部 150 題，CLARIFY 的 14 題 product 是 None，期望 route 為 `[]`。

未檢查：mxbai 分數本身的品質，以及主機端 `gpu.scorer` 和 `embed.py` 的正確性；74 個截斷 pair 的分數（`stored_scorer` 忽略截斷旗標，和先前的 rerank benchmark 做法一致）；`llm1_host.py`；/data/mvp3-sealed/（依指示沒有開）；caller 沒有點名的其他模組。

## Fix (claude_2, 2026-11-02)

🟡 fixed: `evaluate()` exits when any dev id has no gemma output; the rule-route fallback is removed. Re-run gives the same numbers.
