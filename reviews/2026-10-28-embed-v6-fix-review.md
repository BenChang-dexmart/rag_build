# reviewer: embed.py run_m3 shadowed `out` (holdout_v6 m3-colbert embedding)

2026-10-28. Delegated by claude_2. The review text follows verbatim.

結論：可以合併

沒發現問題

- diff 只有 /data/Dexmart/rag/embed.py:326-327 這一處：迴圈變數由 `out` 改名為 `dim`，並加了一行註解。沒有其他改動。
- run_m3 裡，迴圈之後只有 :355 一處用到 `out`：`(out / lane / "scores.jsonl")`。改名後這裡拿到的是 Path 參數，不再是 int 1024。沒有任何地方需要那個 int。
- :336（`OUT / "bge-m3"` 的 dense 比對）和 :343（`OUT / "m3-colbert"` 的 drift 探測）刻意讀 module 層級的 `OUT`，也就是 dev store，與這次修改無關。這和 :1244 註解寫的「drift-check probes stay as they are」一致。
- 寫入目錄：
  - dev 路徑：:1241 設 `out = OUT`，寫到 `OUT/<lane>/scores.jsonl`。
  - v6 路徑：:1244 設 `out = llm1.V6_EMB`，:1249 lanes 只有 `("m3-colbert",)`，:1251 先 mkdir。scores 寫到 V6_EMB，:1262 的 meta.json 也寫到 V6_EMB。
  - meta 的初值在 :1256 從 dev 的 `OUT/m3-sparse/meta.json` 讀取，這是既有設計（註解寫明要保留已記錄的欄位），不在 diff 內。
- 修改前，`--v6 --model m3` 在 :355 一定會丟 TypeError。修改前 :355 開檔就失敗，迴圈還沒寫入任何一行，所以先前失敗的 v6 run 不會留下半截的 scores。

未檢查：實際執行 run_m3（要下載模型、跑 GPU/CPU 推論）、llm1.py 讀取 V6_EMB 的程式（:862-886），以及 diff 以外的 embed.py 其他部分。
