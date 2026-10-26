# 客服 RAG 計畫總覽

規格以 `docs/MILESTONES.md` 為準；本頁是給操作員看的白話摘要，每次驗收後更新。階段名稱 2026-10-24 改為「英文名-序號（中文說明）」，舊代號寫在括號內，內文、程式設定名、審核檔名、commit 仍用舊代號。

**進度（2026-10-25 22:05）：📍 Dense-2 → Rerank → Benchmark-4 計分 → Gate 全部跑完。Rerank 採用 gte-rr:rr-10（內顯）；holdout_v3 EvidenceMRR 0.753 → 0.804；Gate 採用 C，v3 上 CLARIFY 8/19、ABSTAIN 14/55（目標未達）。驗收報告 docs/ACCEPTANCE-2026-10-26.md、交件包 docs/HANDIN.md。審核全部通過；CLI 示範已實跑。2026-10-26：操作員對 13 項待決的決定已記錄（驗收報告「操作員決定」段；抽查 28 題略過；Gate 防呆 `GATE_ADOPTED` 已加）。四段完成但未標 PASSED：品質目標（作答率 ≥ 95 %、事實錯誤 ≤ 0.5 %）未達。2026-10-26 晚：Benchmark-5 英文開發題 79 題、封存題 holdout_v4 204 題完成。下一步：GPU 主機選 dense＋rerank 模型（S1 程式已備好，等操作員一起開機）。**

## 已完成的階段

分數說明：EvidenceMRR 越接近 1 越好。dev = 開發題（可以看、可以調）；holdout = 保留題（只看總分，用來確認沒有調過頭）。v1 = 152 題題庫，v2 = 598 題題庫，兩者分數不能直接比。

| 階段（新名，舊代號） | 做什麼（一句） | 狀態 | 成績 |
|---|---|---|---|
| Parsing 讀 PDF（舊 M1-ING、P1） | 把 PDF 轉成 Markdown，人工對照 PDF 檢查後簽核 | 通過 2026-10-20 | 現行 5 份文件（reBot 已移除） |
| Cleaning 清理（舊 C1） | 清掉頁首、假空格、內部連結等雜訊 | 通過 2026-10-22 | 5 項清理規則，檢索分數只報告不擋 |
| Structuring 分章節（舊 S4） | 依標題把文件切成章節結構 | 通過 2026-10-22 | 結構規則；表格表頭列為已知限制 |
| Chunking 切段落（舊 S5） | 把章節切成適合搜尋的段落（chunk） | 通過 2026-10-22 | 311 個 chunk；3 種替代切法都沒有更好，不採用 |
| Benchmark-1 第一版考題（舊 BV0） | 第一份考題，涵蓋 10 類客服問題 | 完成，併入後續題庫 | 55 題 |
| Benchmark-2 150 題（舊 BV1） | 擴充到 152 題，分 dev 與 holdout | 通過 2026-10-22 | dev 102 題、holdout 50 題 |
| Benchmark-3 600 題（舊 BV2） | 再擴充，由只看文件的 agent 出題 | 通過 2026-10-24 | dev 300 題、holdout 298 題 |
| Tokenizer 斷詞（舊 R1） | 中文兩字一組、型號整串保留 | 通過、凍結 2026-10-20 | 無分數（工具） |
| BM25-1 基本關鍵字（舊 B0） | 純關鍵字搜尋的起點 | 通過 2026-10-20 | BV0：Hit@1 0.319、Hit@6 0.638、MRR 0.435 |
| BM25-2 同義詞、術語（舊 B1） | 產品別名（PJI57＝OMJ1）與文件所屬產品 | 通過 2026-10-20 | BV0：Hit@1 0.319 → 0.489、MRR 0.435 → 0.566 |
| Filter 依產品過濾（舊 S6） | 問到某產品就只搜該產品；加入用語表與產品過濾 | 通過 2026-10-22 | v1 EvidenceMRR dev 0.511 → 0.583、holdout 0.589 → 0.651；污染率 dev 0.194 → 0.028 |
| Trace 查詢工具（舊 S7） | 命令列查詢，印出證據與每筆命中的原因 | 通過 2026-10-22 | 加章節前綴：v1 dev 0.583 → 0.675、holdout 0.651 → 0.665 |
| Dense-1 語意搜尋（舊 S8） | 用本地向量模型搜「意思相近」的段落 | 通過 2026-10-24 | v1 向量單獨：qwen3 dev 0.771、holdout 0.662（關鍵字 0.675／0.665） |
| Fusion 合併兩種搜尋（舊 S9） | 把關鍵字與向量排名用 RRF 合併，已接上答案路徑（BM25＋granite） | 通過 2026-10-24 | v1 dev 0.675 → 0.753、holdout 0.665 → 0.716；v2 dev 0.663 → 0.726、holdout 0.603 → 0.671 |
| BM25-3 型號精確比對（舊 B3） | 查詢含技術識別碼時額外加分 | 通過 2026-10-24，不採用 | dev 0.726 → 0.755，但 holdout 0.671 → 0.664 且 5 題變差，所以不用 |
| BM25-4 寫法統一（舊 B2） | `0x3047`＝`3047h`、`PJI-57`＝`PJI57` 視為同一個 | 通過 2026-10-24，採用 hex＋model | v2 dev 0.726 → 0.743、holdout 0.671 → 0.698 |
| BM25-5 問句常見字（舊 G） | 把「什麼、怎麼」這類字從關鍵字查詢拿掉 | 通過 2026-10-24，量測後不採用 | dev 兩種做法都沒過規則（0.743 → 0.744，但 MRR 下降）；結果留給 Rerank 參考 |
| Dense-2 本地向量擴充 | 比 8 個本地向量模型與 68 種組合，看能不能換掉 granite | 完成 2026-10-25，規則判定不換 | v2 dev／holdout：granite 0.743／0.698；最佳可上線組合 BM25＋qwen3＋emb-gemma 0.781／0.727，但規則選出的 BM25＋emb-gemma（0.758／0.726）在 dev 有 1 題多產品問題變差，未過安全檢查；最佳但本機跑不動：BM25＋qwen3-4b＋bge-m3 多向量 0.812／0.767（9.2 GB） |

## 接下來

這幾段連跑，最後一次驗收（操作員 2026-10-25）；每段都並排比較多個候選。交件期限下週二。

1. **Dense-2 本地向量擴充**：已完成（見上表）。
2. **Rerank 重新排序**：已在本機內顯（OpenVINO f16）完成，規則採用 gte-rr:rr-10（操作員 2026-10-25 恢復，改用內顯，不移到 GPU 主機）。程式與規格保留。
3. **Benchmark-4 新保留題**：寫一份全新的封存保留題。理由：現在的 holdout_v2 已經被 BM25-3、BM25-4 等階段用來把關，不再「沒看過」。放在 Gate 之前。 已完成：185 題（可回答 111、需反問 19、文件沒寫 55）；需反問比計畫少 11 題，記入待決清單。
4. **Gate 把關**：判斷找到的資料夠不夠可靠，決定直接回答、反問、拒答。先做 PASS／CLARIFY／ABSTAIN；ESCALATE（轉人工）等工程確認錯誤清單後再做。

交件後（需要 GPU 主機與本地 LLM，交件後）：

- Context 段落背景摘要：由 LLM 為每段寫背景說明，只用於搜尋。
- Generation 寫答案：本地 LLM 依證據寫回答，並檢查引用。
- Ops 上線維運：查詢紀錄、回饋進題庫、保留題輪替。
- Image 圖片描述：多模態模型描述文件圖片，放進向量庫。

## 名詞解釋

- **BM25**：傳統關鍵字搜尋，詞出現得越稀有、越集中，段落分數越高。
- **dense／embedding（向量）**：把一段文字變成一串數字，意思相近的文字數字也相近，可以搜到用字不同但意思相同的段落。
- **RRF fusion（合併）**：把兩種搜尋各自的名次換成分數（1／(60＋名次)）加起來，兩邊都排前面的段落會排最前。
- **rerank（重新排序）**：用較慢但較準的模型，把前面找到的少數候選重新排名。
- **Gate（把關）**：決定搜到的資料夠不夠好；不夠就反問或拒答，而不是硬答。
- **dev 題／保留題（holdout）**：dev 題可以看、可以調；保留題封存，只看總分，用來確認沒有調過頭。
- **EvidenceMRR**：正確證據段落排第 1 得 1 分、第 2 得 0.5 分、依此類推、沒進前 6 得 0，所有題目取平均。
- **Hit@k**：正確段落出現在前 k 名的題目比例（Hit@1 = 第一名就對）。
- **chunk**：切好的段落，是搜尋與引用的最小單位。
- **ablation**：一次只開一個功能、其他不變，量這個功能到底有沒有用。

## 接續步驟（下次 session 從這裡開始）

2026-10-26 晚間狀態：Benchmark-5 題目寫完。英文開發題 `eval/benchmark_v2_dev_en.jsonl` 79 題（87c0740）；封存保留題 `eval/holdout_v4.jsonl` 204 題（計畫 240，PJI 文件大多已被開發題用掉，短缺照規格接受；31a74c9）。結果段已寫進 MILESTONES；rag-reviewer 審核中，原文會存 `reviews/2026-10-26-Benchmark5-review.md`。GPU 主機未開機。這台筆電只有 6 GB 記憶體：載入模型的工作與完整 pytest 一次只跑一個。

1. 先讀 rag/CLAUDE.md、docs/PROJECT_CONTEXT.md（「目標收斂」）、docs/MILESTONES.md（Benchmark-5 Result、GPU-1）、本檔。
2. 若 Benchmark-5 審核還沒存檔：重跑 `rag-reviewer`（只給階段名與變更路徑），原文存 `reviews/2026-10-26-Benchmark5-review.md`；未通過先修。
3. S1（要操作員在場）：照 docs/GPU-RUNBOOK.md 第 0–8 步，第 0 步重新打包：`.venv/bin/python gpu.py --anchor-ref && ./gpu_pack.sh`。開機、關機由 claude_2 執行（`aws ec2 start-instances / stop-instances --instance-ids i-0c69a8517c63b94f1 --profile isaac --region ap-northeast-1`）。結果 `gpu_job/s1_result.tgz` 帶回後解開看 `out/s1.json`。本機 CPU 試跑已通過（`ANCHORS OK m3_usable`）。
4. S2 / S3 程式（新 dense lane、因果 reranker 分數表、TIGPU、`--gpu1` 選擇與凍結、v4 證據章節與 selection set 重疊比例）尚未寫。holdout_v4 只在 `eval/results/GPU1_freeze.json` 存在後才 embed／計分。
5. 封存：主線程不開 `eval/holdout_v3.jsonl`、`eval/holdout_v4.jsonl`、`/home/ben/dexmart-rag-sealed/`；agent 回報只給數字與 id。
6. 審核原文：reviews/2026-10-26-GPU1-S1-code-review.md、reviews/2026-10-26-Benchmark5-code-review.md；寫題紀錄 reviews/2026-10-26-Benchmark5-agent-log.md。

測試：`PYTHONPATH=$PWD/.venv/lib/python3.14/site-packages python3 -m pytest -q test_rag.py test_bv5.py`
