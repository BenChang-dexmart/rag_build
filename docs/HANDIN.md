# Dexmart 客服 RAG 交件包（2026-10-27）

數字截至 commit `175dc98`；詳細驗收見 `docs/ACCEPTANCE-2026-10-26.md`，規格見 `docs/MILESTONES.md`。四個階段的審核都已通過；操作員 2026-10-26 的決定見驗收報告「操作員決定」段。

## 一頁總結

目標：只用本地模型，從公司 5 份技術文件（909 個段落）找出回答客服問題的**證據段落**，並判斷證據夠不夠可靠（放行／反問／拒答）。生成答案的 LLM 是下一階段，需要 GPU 主機。

### 流程

```
PDF ──Parsing──> Markdown ──Cleaning──> 乾淨文字 ──Structuring──> 章節 ──Chunking──> 段落（chunk）
                                                                                    │
                       ┌────────────────────────────────────────────────────────────┘
                       ▼
問題 ──斷詞／同義詞／型號寫法統一──> 產品路由（問到哪個產品就只搜它）
                       │
          ┌────────────┴────────────┐
          ▼                         ▼
     BM25 關鍵字               向量搜尋（granite，本地）
          └──────── RRF 合併 ───────┘
                       ▼
     Rerank：gte-rr（cross-encoder），在本機 Intel iGPU 上（OpenVINO f16）重排前 10 筆
                       ▼
     Gate（候選 C）：PASS／CLARIFY／ABSTAIN
       · BM25 最高分 < 11.49 → ABSTAIN（文件沒寫）
       · 沒指名產品，且前 6 筆跨 2 個以上產品 → CLARIFY（先問是哪個產品）
       · 其餘 PASS；沒有 ESCALATE（轉人工）
                       ▼
        證據段落 ＋ trace（每筆命中的原因）──> （下一階段）本地 LLM 寫答案
```

### 名詞

| 名詞 | 白話 |
|---|---|
| EvidenceMRR | 正確證據排第 1 得 1 分、第 2 得 0.5、…、沒進前 6 得 0，所有題目平均；越接近 1 越好 |
| dev／holdout | dev 題可看可調；holdout 封存只看總分。holdout_v2 已被多階段把關過；holdout_v3 是交件前新寫、只計分一次的題目 |
| BM25／RRF／rerank | 關鍵字搜尋／把兩種搜尋的名次合併／用較慢較準的模型把前幾筆重排 |
| iGPU | 這台機器 CPU 內建的 Intel 顯示晶片，不是獨立 GPU |

### 每階段成績（EvidenceMRR；「→」為該階段前 → 後）

v3 欄只有最終路徑與 base 計過分（保留題只計一次），其餘階段留空。

| 階段 | v2 dev | holdout_v2 | holdout_v3（新封存題，111 題可回答） |
|---|---|---|---|
| Fusion（BM25＋granite） | 0.663 → 0.726 | 0.603 → 0.671 | — |
| BM25-4 寫法統一（採用；現在的 base） | 0.726 → 0.743 | 0.671 → 0.698 | 0.753 |
| Dense-2（比 8 個向量模型；規則不換） | 0.743（不變） | 0.698（不變） | 0.753（不變） |
| 　其中規則選出但未採用的 emb-gemma | 0.758 | 0.726 | 0.805 |
| Rerank：gte-rr 前 10 筆（採用） | 0.743 → 0.802 | 0.698 → 0.755 | 0.753 → 0.804（差距 95 % 區間 [-0.012, 0.114]，跨過 0） |

Gate 是判斷而不是排名，所以另列（k／n；放行率越高越好，CLARIFY／ABSTAIN 目標各 90 %）：

| Gate（候選 C） | v2 dev | holdout_v2 | holdout_v3 |
|---|---|---|---|
| 可回答 → PASS | 229/244 | 224/246 | 109/111（98 %） |
| 需反問 → CLARIFY | 11/16 | 3/15 | 8/19（42 %） |
| 文件沒寫 → ABSTAIN | 9/18 | 6/16 | 14/55（25 %） |

**Gate 的兩個 90 % 目標在 holdout_v3 都沒達到**（見已知限制）。

### 對照最終品質目標（操作員 2026-10-26）

目標：可回答題作答率 ≥ 95 %，事實錯誤 ≤ 0.5 %；最終以真實客服紀錄（≥ 600 題、工程部核對）驗收。現在還沒有生成答案，所以只能看檢索端的上限（holdout_v3）：

| 項目 | 現在 | 對目標 |
|---|---|---|
| 正確證據在前 6 段內（LLM 讀得到答案的上限） | 91.9 % | 低於 95 %，**未達** |
| 正確證據排第 1 | 72.1 % | — |
| 文件沒寫時拒答 | 25 % | 錯答 ≤ 0.5 % 需要接近全部攔下，**未達** |
| 需反問時反問 | 42 % | **未達** |

結論：目前不是高品質；四個階段完成但**未標 PASSED**。

## 如何執行 CLI 示範

```
cd /data/Dexmart/rag
.venv/bin/python cli.py "PJI57 額定扭力多少"          # 證據段落，一行一筆；最前面印 Gate 決定
.venv/bin/python cli.py "PJI57 額定扭力多少" --trace  # 加上斷詞、路由、每筆分數來源、rerank 分數
.venv/bin/python cli.py "PJI57 額定扭力多少" --prompt # 下一階段 LLM 會收到的完整提示（Gate 決定印在 stderr）
.venv/bin/python cli.py "馬達怎麼歸零"                # 沒說哪個產品：Gate 可能顯示 CLARIFY
.venv/bin/python cli.py "PJI57 額定扭力多少" -k 3     # 只看前 3 筆（預設 6）
python3 test_rag.py                                   # 測試
python3 retrieve.py --dense2 / --rerank / --gate / --bench4   # 重算各階段結果（只印總分）
```

- 旗標已對照 `cli.py`（`question`、`-k`、`--trace`、`--prompt`）與 `retrieve.py`（`--dense2`、`--rerank`、`--gate`、`--bench4`、`--refit`）；`--refit` 會重新擬合 Gate 門檻，示範時不要用。
- 若出現 `refusing to load … needs 2.5 GB`，是記憶體保護：關掉其他程式再試（granite 需 2.3 GB，gte-rr 需 3.4 GB，這台共 6.9 GB）。
- 命令前加 `env -u PYTHONPATH` 與 `docs/PLAN.md` 的做法一致。
- **未驗證**：撰寫此文件時本機可用記憶體只有約 2 GB，CLI 被記憶體保護擋下，所以這裡沒有實際輸出；交件前請在空閒狀態跑一次上面前四行。

## 已知限制

| 限制 | 說明 |
|---|---|
| Gate 沒達目標 | holdout_v3：需反問 → CLARIFY 8/19（42 %），文件沒寫 → ABSTAIN 14/55（25 %），都低於 90 %。Gate 只看檢索分數與產品比對，能放行好答案（98 %）但分不出多數沒寫或需反問的問題；補救需要 14b／15 的 LLM 答案檢查。門檻沒有在 v3 上重調 |
| Gate 沒有 ESCALATE | 要等工程部確認錯誤清單（errata）。dev 上 escalation 題 12/14、known_errata 8/8 被放行 |
| 沒有獨立 GPU | 這台機器只有 6.9 GB 記憶體與 Intel 內顯（iGPU）。大模型只能列為「品質參考」，不能放進即時路徑（例如總分最高的 qwen3-4b＋m3-colbert，dev 0.812／holdout_v2 0.767，需 9.2 GB） |
| Rerank 要用內顯 | 沒有事先存分數的問題，rerank 要在 iGPU 上算：載入約 5 秒，之後每題約 2.5 秒（前 10 筆）。預設 `retrieve()` 因此需要 iGPU（沒有內顯時會明確報錯停止，不會改用未重排的結果）；部分測試依賴不進 git 的 `index/rerank/gte-rr/scores.jsonl` |
| Rerank 只讀 512 token | 824 個候選對被截斷，較長段落後半部讀不到；證據全被截掉的 dev 題得 0.685（其餘 0.831）。內顯用 f16，與 fp32 有微小差 |
| Rerank 只比了 1 個可上線模型 | bge-rr-m3 轉換檢查未過、jina-rr 與 `transformers` 5.20.2 不相容且不可商用，皆跳過 |
| Rerank 提升的證據強度 | v2 上區間不跨 0；v3 上 +0.051 的區間跨過 0；cross_product_disambiguation 在 v3 變差（0.767 → 0.672，n = 15） |
| 題庫 | 只有 5 份文件、909 個段落；題庫由 agent 依文件出題，不是真實客服紀錄。v3 需反問題只有 19 題（計畫 30），CLARIFY 比例區間很寬 |
| 路由 | 未註冊的產品家族（OMSX、DEV、M0X、BVP）不會觸發產品路由，Gate 視為「沒指名產品」 |
| 表格 | 表格表頭沒有跟著每段複製（Structuring 已知限制） |
| 保留題 | holdout_v3 用過一次後不再是「沒看過」；下次重新推導門檻要換一批新題 |
| 保留題未人工抽查 | holdout_v3 的 28 題抽查，操作員決定略過（2026-10-26）；v3 的所有數字都以未經人工抽查的題目與答案為準 |
| Gate 防呆 | Gate 已採用；門檻檔 `Gate_fit.json` 遺失或未採用時，結果的 gate 是 `UNAVAILABLE`／`NO_FIT`（不會靜默消失） |

## 下一步

目前最大的限制是硬體：這台筆電只有 6.9 GB 記憶體和 Intel 內顯。分數最高的組合（BM25＋qwen3-4b＋m3-colbert，dev 0.812／holdout_v2 0.767）需要 9.2 GB，只能列為品質參考。下一步的重點是 GPU 主機（一張 24–48 GB 的顯卡就夠，例如 RTX 4090 或 L40S）。下面列的模型都是本地開源模型，正式使用前要逐一確認授權可以商用。

**已確認可用的 GPU 主機（2026-10-25）**：公司的 Isaac Sim 雲端工作站（AWS 東京區，`g6e.2xlarge`：1 張 NVIDIA L40S 48 GB、8 vCPU、64 GB 記憶體），透過 `isaac` 啟動器以遠端桌面使用。限制：同一時間只能一人使用、按小時計費（用完要關機）；操作員 2026-10-26 決定：可以把文件放上這台機器，用完刪除（`docs/PENDING-DECISIONS.md`）。下表 GPU 主機的項目都放得進這台機器。

### 1. 本機還能先做的事（不用新硬體）

- 試 **emb-gemma＋gte-rr 重排**：rerank 的強項是 CANopen（v3 0.853），emb-gemma 的強項是其他文件（v3 0.814），兩者可能互補。這只能用 dev 和 holdout_v2 判斷，因為 v3 已經用過一次。
- bge-rr-m3 改用合理的轉換檢查後，再轉換一次（見 docs/PENDING-DECISIONS.md）。

### 2. GPU 主機（依 2026-10-26 收斂的順序）

先選 **dense 與 rerank 模型**（目標：正確證據進入 LLM 讀的段落 ≥ 95 % 以上，且不混入別的產品），按 48 GB／24 GB／純 CPU 三種上線硬體各報最佳組合；之後才是本地 LLM 的答案檢查與生成。下表是候選清單。

| 順序 | 層 | 候選 | 理由與預期 |
|---|---|---|---|
| 1 | 重排（rerank） | Qwen3-Reranker-4B／8B、bge-reranker-v2-m3（fp32）、bge-reranker-v2-gemma；以 gte-rr 為比較基準 | 以 LLM 為基礎的 reranker 通常比小型 cross-encoder 準；預期改善最大，特別是 alias、natural_language_paraphrase 這兩類目前的弱項 |
| 1 | 把關（14b／15） | Qwen3-32B、Qwen3-30B-A3B（MoE，較快）、Gemma 3 27B：讀前 6 段證據，判斷文件是否真的回答了問題 | 補 Gate 的缺口：v3 上 ABSTAIN 只有 25%、CLARIFY 只有 42% |
| 2 | 生成（15） | 同上的 LLM，寫答案並附引用段落 | 讓系統真正會回答問題；目前只找得到證據 |
| 2 | 段落上下文 | 用 LLM 替每個段落補一句「這段講哪個產品的哪一部分」 | 解決「表格表頭沒有跟著段落」這個 Structuring 已知限制 |
| 3 | 找候選（dense） | Qwen3-Embedding-8B、Qwen3-Embedding-4B 完整精度（本機跑的是 Q4 壓縮版）、bge-m3 dense＋sparse＋colbert 全開；BM25 保留 | 本機分數最高的就是 qwen3-4b＋colbert，8B 版本很可能再更好；型號、參數代碼這類精確查詢還是 BM25 最穩 |
| 3 | 候選數 | rerank 前的候選從 10 提高到 50–100 | GPU 上 rerank 夠快，給 reranker 更多段落挑選 |

GPU 上 rerank 每題預估不到 1 秒（本機內顯取前 10 名約 2.5 秒）。每一層都照現在的流程做：先寫規格，dev 比較，封存保留題只看總分，審核通過才採用。

### 3. 硬體解決不了的事

- **真實客服問題**：目前的題目是代理依文件出的。上線後收集真實查詢、回饋進題庫，並輪替保留題（換新題後要重新推導 Gate 門檻）。真實問題的分數一定會變，這也是知道系統哪裡弱的唯一方法。
- **文件規模**：目前只有 5 份文件、909 個段落。文件變多以後，產品之間互相干擾會變成主要問題，產品路由比模型大小更重要；未註冊的產品家族（OMSX、DEV、M0X、BVP）要先登記。
- **切段落和表格處理**：這是資料處理的問題，換更大的模型解決不了。
- **ESCALATE（轉人工）**：等工程部確認 errata 清單之後做。
