# Dexmart 客服 RAG 交件包（2026-10-27）

數字截至 commit `175dc98`；詳細驗收見 `docs/ACCEPTANCE-2026-10-26.md`，規格見 `docs/MILESTONES.md`。Gate 與 Benchmark-4 計分的審核仍在進行；本交件包不宣稱它們的結論。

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
| Rerank 要用內顯 | 沒有事先存分數的問題，rerank 要在 iGPU 上算：載入約 5 秒，之後每題約 2.5 秒（前 10 筆）。預設 `retrieve()` 因此需要 iGPU；部分測試依賴不進 git 的 `index/rerank/gte-rr/scores.jsonl` |
| Rerank 只讀 512 token | 824 個候選對被截斷，較長段落後半部讀不到；證據全被截掉的 dev 題得 0.685（其餘 0.831）。內顯用 f16，與 fp32 有微小差 |
| Rerank 只比了 1 個可上線模型 | bge-rr-m3 轉換檢查未過、jina-rr 與 `transformers` 5.20.2 不相容且不可商用，皆跳過 |
| Rerank 提升的證據強度 | v2 上區間不跨 0；v3 上 +0.051 的區間跨過 0；cross_product_disambiguation 在 v3 變差（0.767 → 0.672，n = 15） |
| 題庫 | 只有 5 份文件、909 個段落；題庫由 agent 依文件出題，不是真實客服紀錄。v3 需反問題只有 19 題（計畫 30），CLARIFY 比例區間很寬 |
| 路由 | 未註冊的產品家族（OMSX、DEV、M0X、BVP）不會觸發產品路由，Gate 視為「沒指名產品」 |
| 表格 | 表格表頭沒有跟著每段複製（Structuring 已知限制） |
| 保留題 | holdout_v3 用過一次後不再是「沒看過」；下次重新推導門檻要換一批新題 |

## 下一步

1. **14b 與 15**（Context 段落摘要、Generation 寫答案與引用檢查）：需要 GPU 主機與本地 LLM。這也是補 Gate 缺口（CLARIFY／ABSTAIN）的主要手段。
2. 在 GPU 主機上重跑本機排除的候選：bge-rr-m3、qwen3-4b＋m3-colbert 等 Dense-2／Rerank 的「品質參考」候選。
3. **ESCALATE**：等工程部確認 errata 清單之後做。
4. 上線後：查詢紀錄、回饋進題庫、保留題輪替（換新題重新推導 Gate 門檻）。
