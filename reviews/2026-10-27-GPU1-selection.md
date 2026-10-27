# GPU-1 selection and freeze — rag-reviewer (verbatim)

結論：有條件通過
審核範圍：GPU-1（selection and freeze；S4 / holdout_v4 盲測不在本次）；/data/Dexmart/rag/gpu.py、gpu_s3.sh、gpu_pack.sh、test_gpu1.py、docs/MILESTONES.md（GPU-1 item 2 TMAX 修訂與 Result）、docs/PLAN.md、eval/results/GPU1.json、eval/results/GPU1_freeze.json、reviews/2026-10-27-GPU1-TMAX-code-review.md；本機 gpu_job/out/s3.json、s3_run1.json、gpu_job/pairs.json、pairs_extra.json、index/gpu/（只讀）。

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| 1 | item 2 TMAX「no hardware limit: every CUDA config, quality only, GB and seconds reported; the main GPU-1 result. Its base is the T48 base」 | ✅ | gpu.py:655-657 `CUDA_TIERS["TMAX"]` inf；gpu.py:1121 bases 含 TMAX 用 CUDA base；GPU1.json TMAX pool 3283 = 3343 − 48（OpenVINO store）− 12（GGUF），verdict gb 30.7 / s 3.6681；base `bm25(B2-adopted)+granite+gte-rr:rr-10` |
| 2 | item 2「The S3 pair list (`gpu_job/pairs.json`) stays as T48 / T24 set it; the pairs of lanes outside it (`qwen3-8b-bf16`, 1792 pairs) go to `gpu_job/pairs_extra.json` and are scored by a resumed S3」 | ✅ | gpu.py:657 `PAIR_TIERS=("T48","T24")`、gpu.py:723 `eligible_lanes` 只用 PAIR_TIERS；pairs.json lanes 不含 qwen3-8b-bf16、105058 pairs；pairs_extra.json lanes `['qwen3-8b-bf16']`、1792 pairs、與 pairs.json 重疊 0；s3.json `models` 8 模型 105058/105058（與 s3_run1.json 相同），`models_extra` 8 模型 1792/1792 |
| 3 | item 2「`qwen3-rr-8b` enters TMAX only if it scores the full list (`ceiling_full`); … only if `base+qwen3-rr-8b:rr-20` has a higher pooled EvidenceHit@6 than `base+qwen3-rr-4b:rr-20` on v2 dev + en dev, and it finishes before 21:30」 | ✅ | pairs_extra.json `ceiling_full: true`；s3.json `models_extra.qwen3-rr-8b` 106850 = 105058 + 1792；gpu.py:992-994 `usable_extra` 與 1109-1115 `rr_models` 只在 ceiling_full 時讓 CEILING 進 pool；我用 store 重算：qwen3-rr-4b 0.9405、qwen3-rr-8b 0.9464、2 better / 0 worse / 334 same（n 336），與 Result 相符；s3.json 檔案時間 16:01 < 21:30 |
| 4 | item 8「Order = pooled EvidenceHit@6 …; equal: higher EvidenceMRR, then fewer distinct models, then fewer parameters, then less time, then name. Selection = the first config … that passes both guards … `recommendation` … simpler config inside the tie group … Optimism … 200 bootstrap resamples」 | ✅ | GPU1.json 五個 tier：`order` 皆等於按 (−EH6, −EMRR, n_models, params, s, name) 排序；verdict 皆為 order[0] 且 guards pass；recommendation = tie_group 中 (n_models, params, s, name) 最小；tie_group 每項 pass 且 vs_selection 區間含 0；optimism resamples 200 seed 0 |
| 5 | item 8 Freeze「the four tier selections and the base are written to `eval/results/GPU1_freeze.json` and committed」 | ✅ | GPU1_freeze.json 五 tier（含 TMAX）verdict/base/recommendation 與 GPU1.json 一致；`gpu.freeze_committed()` → True；commit 1e5c6b7；gpu.py:1223-1233 |
| 6 | item 7「The T48 and T24 selections are then measured as one process each to confirm the sum」 | ❌ | MILESTONES.md:749 自述「Not yet written: … item 7 one-process confirmation」；主機已關機（PLAN.md 16:30 狀態）；freeze 已 commit |
| 7 | item 9「`union_recall@50` … oracle … per reranker … AUC … If no tier meets the target line, the report gives the gap and the dev categories」 | ✅ | GPU1.json `union_recall@50` 四集合 1.0、`oracle_EH6`、`abstention_auc` 8 模型（含 gte-rr-ov）、`gap.dev_misses_by_category`；`ceiling` 0.9464 vs T48 base +0.0506 [0.0268, 0.0774] |
| 8 | item 11「per tier the pool size, the first 20 configs … GB and seconds, licence, truncation counts, per-category EvidenceHit@6, intervals and paired counts …, the target-line label, the optimism estimate, `verdict` and `recommendation`」；n < 8 不報 | ✅ | GPU1.json 每 tier table 20 項（T24/TCPU 12、TIGPU 16 = pool 全部）含 gb/s/licence/by_category_EH6/vs_base_EH6（better/worse/same）/target_label；`truncation` rerank 與 dense；by_category n<8 皆 `reported: false` |
| 9 | item 12 Tests | ✅ | `test_gpu1.py` 26 passed（見下） |
| 10 | Out of scope「adopting a new path into `retrieve.DEFAULT`」；item 6 `index/gpu-sealed/` 在 freeze 前不讀 | ✅ | retrieve.py 自 9d81ecd 未改；retrieve.py:56-59 DEFAULT / DEFAULT_RERANK=("gte-rr","rr",10) / DEFAULT_DENSE="granite"；`index/gpu-sealed` 不存在；`git diff --stat 4059b33..HEAD` 只有列出的 9 個檔 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向 |
|---|---|---|---|---|
| 🟡 | docs/MILESTONES.md:727（item 7）、:749；eval/results/GPU1_freeze.json | item 7 的 T48 / T24 選中組合「one process 量測確認加總」未做，freeze 已 commit、主機已停。 | T48 verdict `bm25+bge-m3+m3-colbert+mxbai-rr-large:rr-50` 報 12.24 GB（2.65 + 9.09 + 0.5 加總，s2.json）；若單一 process 實測峰值（兩模型共用 allocator、activation 同時存在）超過 16 GB，freeze 內已命名一個不在 tier 限制內的組合，而 spec 說 freeze 後不改選擇。T24 verdict 無 reranker（bge-m3 單模型 2.65 GB），風險低。 | 在 S4 開機時補量 T48 選中組合的單 process 峰值與時間，寫進 Result 並列在 freeze 旁；若超限，列為操作員決定（維持 verdict 或改用 recommendation）。 |
| 🟢 | gpu.py:267-269、:1230；MILESTONES.md:744「results sha256 6527061f…」 | freeze 的 `results_sha256` 是 `sha256(json.dumps(res, sort_keys=True))`，不是檔案位元組。 | 操作員或下一位 reviewer 跑 `sha256sum eval/results/GPU1.json` 得 a7aa38e7…，與 freeze 的 6527061f… 不符，會誤判結果在 freeze 後被改過（本次審核即先遇到此情況，後以 `gpu._hash` 確認一致）。 | Result 文字註明這是 dict hash（或改記檔案 hash）。不影響 code guard。 |

獨立驗證
- `python3 -m py_compile gpu.py test_gpu1.py retrieve.py embed.py` → COMPILE_OK
- `python3 -m pytest test_gpu1.py -q`（無 venv PYTHONPATH）→ 2 failed（`No module named 'torch'`，環境問題）；依 PLAN.md 指令 `PYTHONPATH=$PWD/.venv/lib/python3.14/site-packages python3 -m pytest test_gpu1.py -q` → 26 passed in 1.92s
- 不變量：`gpu._hash(json.load(GPU1.json)) == freeze.results_sha256` → True；freeze 五 tier 的 verdict/base/recommendation == GPU1.json → True；`gpu.freeze_committed()` → True
- 不變量：TMAX verdict GB = bge-m3 2.65 + emb-gemma 3.44 + qwen3-rr-8b 24.11 + 0.5 = 30.70（GPU1.json 30.7）；s = 0.0129 + 0.0351 + 3.6201 = 3.6681（一致）；T48 verdict 2.65 + 9.09 + 0.5 = 12.24（一致）
- 測試未涵蓋輸入 1（真實資料）：以 granite base + 儲存的 qwen3-rr-4b / qwen3-rr-8b store 重算 pre-registered rule（v2 dev + en dev 336 題、rr-20）→ 0.9405 / 0.9464，2 better / 0 worse / 334 same；與 Result 一致
- 測試未涵蓋輸入 2：五個 tier 的 `order` 是否符合 item 8 排序 key、verdict 是否為 order 內第一個 pass、recommendation 是否為 tie_group 內最簡 → 全部 True；TMAX verdict guards：Contamination 區間 [−0.003, 0.0119] 含 0（pass）、English [0.1013, 0.2658]；T24 top-20 中 4 個 config 因 guard 失敗（例 `bm25+granite` Contamination@6 above base）
- 測試未涵蓋輸入 3：T24「no reranker fits 6 GB with a lane」：最小 reranker qwen3-rr-0.6b 3.33 + 最小 lane bge-m3 2.65 + 0.5 = 6.48 > 6.0；GPU1.json T24 excluded_reasons 全為 `> 6.0` 項、pool 12 皆無 reranker（一致）
- `git diff --stat 4059b33..HEAD` → 9 個檔，retrieve.py / embed.py / eval/benchmark.py 未動；`ls index/gpu-sealed` → 不存在
- s3.json：`models` 8 模型 105058/105058（qwen3-rr-8b 主清單 7580 = ceiling 清單）；`models_extra` 8 模型 1792/1792、qwen3-rr-8b 106850/106850、smoke 8/8；`hours: 11.0`、`total_s` 20583.9

範圍檢查：無越界。差異僅在 gpu.py（TMAX / pairs_extra / usable_extra / rr_models）、兩個 shell、測試與結果檔；無 S4 程式、無 holdout_v4 讀取、無 retrieve.DEFAULT 變更。

需操作員決定：
- gpu.py:1182-1185 `met` 與 `gap.best_verdict_EH6` 排除 TMAX（依 code review 🟢 所改），但修訂後的 item 2 稱 TMAX 為「the main GPU-1 result」；目前 gap 報 T48 的 0.9759 → 差 0.0041，而 TMAX 已達 EH6 ≥ 0.98（只缺 Contamination）。gap 段要以哪些 tier 為準。
- item 10 S3 預算「6 hours (about US$20)」未隨 TMAX 修訂；實際 `--hours 11`、主機 09:20–16:18、約 US$23（Result 自述）。是否追認。
- 所有 tier 皆「not met」（Contamination@6 ≤ 0.01 無人達標，base 0.045）；spec 只要求報 gap，是否調整 target line 或下一步，spec 未定。

未檢查：`retrieve.py --gpu1` 的位元組重現（受本機 6 GB / 「只跑 test_gpu1.py」限制未重跑；只驗證 seeded bootstrap、`_hash` 一致）；主機端 S1/S2 anchors 與 smoke 的原始 log 內容；`docs/GPU-RUNBOOK.md`；`eval/holdout_v3.jsonl`、`eval/holdout_v4.jsonl`、`/home/ben/dexmart-rag-sealed/`（依指示未開）；S4 與 v4 盲測（未寫）；GPU1.json 內 T48/T24 以外 tier 的逐 config 數值正確性（只驗排序、guard 與 cost 結構）。

---
claude_2 follow-up (2026-10-27): 🟢 noted in the GPU-1 Result (dict hash, not file hash); 🟡 recorded under "Not yet written" (measured in the S4 session, operator decision if over the T48 limit). Operator decisions listed in the report to the operator.
