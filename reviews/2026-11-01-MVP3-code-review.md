# MVP-3 code review (2026-11-01)

Reviewer: `reviewer` agent (Opus, read-only), one pass (decision 19). Scope: uncommitted changes to retrieve.py, embed.py,
mvp_index.py, test_mvp_index.py; new mvp3_gpu.py, gpu_mvp3.sh, llm1_prompts/mvp3/id_system.txt, eval/mvp3_split.py.
The reviewer could not write files; claude_2 saved its reply below verbatim.

---

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | /data/Dexmart/rag/mvp3_gpu.py:130 | `merge` 的白名單 regex 要求前綴後面接 `/`，但 tarfile 讀出的目錄成員名稱不帶結尾斜線 | `gpu_mvp3.sh:41` 用 `tar czf … index_mvp3/embeddings index_mvp3/gpu gpu_job/mvp3_out gpu_job/out` 打包。我在 scratch 用 GNU tar 實測，`getnames()` 給出 `index_mvp3/embeddings`、`index_mvp3/gpu`、`gpu_job/mvp3_out`、`gpu_job/out` 這 4 個名稱，全部不符合 regex，所以 `merge` 每次都會 `REFUSED`，主機結果合併不回來。這是 fail closed，資料不會遺失，tgz 還在 | 改成 `r"(index_mvp3/(embeddings\|gpu)\|gpu_job/(mvp3_out\|out))(/\|$)"`，原本的 `".."` 檢查和 `filter="data"` 保留 |
| 🟡 應修 | /data/Dexmart/rag/mvp3_gpu.py:100（`retrieve.candidates` → `path_lane` → 各 lane 的 `Analyzer.route`） | 送 mxbai 評分的 top 50 是用規則路由（registry aliases）過濾的。T48 第一階段用的是 gemma product-ID 路由（`llm1.build_pairs` 用 `routes_of(m,…)` 的 products），而 `gpu_mvp3.sh` 又把 gemma 排在 rerank 之後才跑 | 以 prompt 自己的例子 `"what does 6041h statusword bit 3 mean"` 實測：v3 下 `Analyzer(DEFAULT).route` 回 `[]`，所以候選是不過濾的 top 50；gemma 的預期答案是 `["cia402"]`，T48 路徑取的是只限 cia402 的 top 50，排在不過濾 top 50 之外的 cia402 chunk 就沒有 mxbai 分數。這次 diff 還沒有程式讀 gemma 路由，所以失敗會出現在之後的 MVP3 T48 評估：`stored_scorer` 丟出 `NotScored`，或者要多開一次付費 GPU session 補分數 | 在 `gpu_mvp3.sh` 把 product ID 移到 rerank 之前（vLLM process 結束後會釋放 GPU）。`rerank()` 讀 `gpu_job/mvp3_out/gemma4-26b-moe.jsonl`，對每題的規則路由 top 50 和 gemma 路由 top 50 取聯集後評分 |
| 🟡 應修 | /data/Dexmart/rag/mvp_index.py:94, :114 | `rows` 多了 `"lang"`，輸出多了 `"by_lang"`，而且 MVP=1 也會受影響 | 重跑 `python3 mvp_index.py --eval`（MVP=1）會改寫已追蹤的 `eval/results/MVP_retrieval_dev.json`，多出 `by_lang: {"zh": …}`。這違反「MVP=1 byte-for-byte 不變」，也和 MILESTONES 22.7 第 6 項「kept unchanged as the comparison baseline」不符。檢索數字本身不變 | 兩個 key 都只在 `V3` 時加 |
| 🟢 可選 | /data/Dexmart/rag/eval/mvp3_split.py:229-245 | 重跑 split 會整份重新發牌，並直接覆寫 sealed 檔 | 修 batch 時只要改了一列的 `category` 或 `product`，seeded RNG 的消耗順序就會變，之後每個 cell 都重新分配，id 也重新編號。結果是已經看過結果的 dev 題可能落進 `/data/mvp3-sealed/mvp3_holdout.jsonl`，sealed 半邊就被污染了 | `SEALED` 已存在時拒絕寫入，要改需要明確 flag |

已查過、沒有問題的項目：
- **MVP=1 和預設路徑**：`retrieve` 的 INDEX、MVP_DEV、_CORPUS、visible 不變。`embed.m3_parts` 的 `.to(model.device)` 和 `.cpu()` 在 CPU 上都是 no-op。`mvp_index.build` 在 v3 下只會 rmtree `index_mvp3`。
- **`embed.RR_OUT` 在 MVP=1 改成 `index_mvp/rerank`**：我查了 cli.py 和 retrieve.py，`DEFAULT_RERANK` 在 MVP 下是 None，embed 的 rerank flag 也被 1228 行擋掉，所以走不到，不算 finding。
- **embed 的 m3 pass**：heads 和 model 都在 DEVICE 上，回傳的 cv 和 dense 已搬回 CPU；dense check 和 `colbert_score` 都在 CPU 上算。v3 下 `queries()` 只取 mvp3_dev，`queries_v2()` 是 `[]`，所以不會做 drift probe。
- **gpu 相關**：`gpu_dir(root=index_mvp3/gpu)` 不在 `RR_OUT` 底下，guard 會通過。`store_meta`、`load_gpu_scores`、`gpu_append` 的參數和 tuple 形狀都對。在 scratch staging 裡，`retrieve`、`embed`、`gpu`、`mvp3_gpu` 都能在只有打包檔案的情況下 import，v3 可見 chunk 是 1844 個。
- **`llm1_host` requests 契約**：每行有 `key`、`model`、`messages`、`schema`、`max_tokens`，model 在 `MODELS` 裡；key 不重複；out_dir 由 `run_requests` 自己 mkdir。
- **sealed 隔離**：打包清單裡沒有 holdout、sealed 類的資料檔（符合的只有 .py），`/data/mvp3-sealed` 在 repo 外，glob 抓不到；`pack_check` 也檢查 user 內容必須是 mvp3_dev 的子集。
- **其他**：corpus_v3 的 27 份文件，doc_type 全部在 `V3_DOC_TYPES` 裡；chunk 都帶 `audience` 和 `doc_type`。`product` 欄位是單一字串，所以 `[q["product"]]` 沒問題。
- **測試**：`pytest -q test_mvp_index.py eval/test_check_mvp_questions.py` 結果 12 passed。

需上機確認：
- bge-m3 在 CUDA 上算的 fp32 文件向量，和筆電 CPU 編碼的 query 向量之間的數值飄移（未來 live 路徑會遇到）。
- vLLM 0.32 的 structured outputs 是否支援 `maxItems` 和含 `□` 的 enum。
- bge-m3 整個 repo 的 snapshot_download 要多少下載時間和磁碟空間。

未檢查：主機實際執行（CUDA、vLLM）、gpu_boot.sh 安裝流程、`eval/mvp3_dev.jsonl` 內容（檔案還不存在）、docs/MILESTONES.md 的 diff、未列出的檔案；sealed 題檔與 eval/holdout_*、eval/mvp_dev.jsonl 依指示沒有開。

---

## claude_2 disposition (2026-11-01)

- 🟡 1 fixed: merge regex accepts the directory entries (`(/|$)`).
- 🟡 2 fixed: `gpu_mvp3.sh` runs gemma before rerank; `mvp3_gpu.candidates()` scores the union of the rule-route and gemma-route top 50 (stub-lane smoke test: union 50–69 chunks, gemma output parse incl. a garbage line).
- 🟡 3 fixed: `lang` / `by_lang` only under `DEXRAG_MVP=3`.
- 🟢 4 fixed: `mvp3_split.py` refuses to overwrite the sealed file without `--force`.
