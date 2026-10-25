# Dexmart 客服 RAG 交件包（草稿；成績欄待 Dense-2／Rerank／Gate 跑完後填）

## 一頁總結

目標：只用本地模型，從公司 5 份技術文件中找出回答客服問題的證據段落；生成答案（LLM）是下一階段，需要 GPU 主機。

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
     BM25 關鍵字               向量搜尋（{DENSE}）
          └──────── RRF 合併 ───────┘
                       ▼
               {RERANK}
                       ▼
          Gate：PASS／CLARIFY／ABSTAIN（{GATE}）
                       ▼
        證據段落 ＋ trace（每筆命中的原因）──> （下一階段）本地 LLM 寫答案
```

### 每階段成績變化（v2 題庫，EvidenceMRR）

| 階段 | dev | holdout_v2 | holdout_v3（新封存題） |
|---|---|---|---|
| Fusion（BM25＋granite） | 0.663 → 0.726 | 0.603 → 0.671 | {B4_BASE} |
| BM25-4 寫法統一（採用） | 0.726 → 0.743 | 0.671 → 0.698 | |
| Dense-2 | {D2} | | |
| Rerank | {RR} | | |
| Gate（判斷，不是排名） | {GATE_ROWS} | | |

## 如何執行 CLI 示範

```
cd /data/Dexmart/rag
.venv/bin/python cli.py "PJI57 額定扭力多少"          # 證據段落，一行一筆
.venv/bin/python cli.py "PJI57 額定扭力多少" --trace  # 加上斷詞、路由、每筆分數來源
.venv/bin/python cli.py "PJI57 額定扭力多少" --prompt # 下一階段 LLM 會收到的完整提示
.venv/bin/python cli.py "馬達怎麼歸零"                # 沒說哪個產品：Gate 會顯示 CLARIFY（若採用）
python3 test_rag.py                                   # 測試
python3 retrieve.py --dense2 / --rerank / --gate / --bench4   # 重算各階段結果（只印總分）
```

## 已知限制

- 只有 5 份文件、909 個段落；題庫由 agent 依文件出題，不是真實客服紀錄。
- 未註冊的產品家族（OMSX、DEV、M0X、BVP）不會觸發產品路由。
- 表格表頭沒有跟著每段複製（Structuring 已知限制）。
- 重新排序模型最多讀 512 token，較長段落後半部讀不到。
- Gate 的 ESCALATE（轉人工）還沒做，要等工程部確認錯誤清單（errata）。
- 這台機器只有 6.9 GB 記憶體、沒有 GPU：大模型只能列為「品質參考」，不能放進即時路徑。
- 保留題 holdout_v3 用過一次後就不再是「沒看過」；下次重新推導門檻要換一批新題。

## 下一步

1. 14b 與 15（Context 段落摘要、Generation 寫答案）：需要 GPU 主機與本地 LLM。
2. 在 GPU 主機上重跑 Rerank／Dense-2 的「品質參考」候選（本機因記憶體或速度排除者）。
3. 工程部確認 errata 後做 ESCALATE。
4. 上線後：查詢紀錄、回饋進題庫、保留題輪替。
