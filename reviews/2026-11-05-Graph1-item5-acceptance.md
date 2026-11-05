# rag-reviewer — Graph-1 item 5 acceptance (2026-11-05)

結論：有條件通過

需求核對
| # | 需求 | 狀態 | 證據 |
|---|---|---|---|
| 1 | pass 規則；g4 ≥ 85 %（單次） | ✅ | sealed_g4_g2e.verdict.jsonl pass 27/30（correct 27、no_answer_bad 2、no_answer_ok 1），factual_error 全 False；agy_fe 30 筆全 False；(a) 自行核對 27 列 0 失敗 |
| 2 | ai_dev reasoning ≥ 22/26 | ✅ | ai_dev_g2e.verdict.jsonl pass 25/26（correct 16、partial 10、factual_error 1 manual_fact）；(a) 25 列 0 失敗 |
| 3 | factual errors not above Reason-1's | ⚠️ | ai_dev g2e 事實錯誤 1；Reason-1 Result 未記 baseline |
| 4 | dev150 no regressions；sheet families once | ❌ | TASKS:62 未做；無 dev150／sheet 輸出 |
| 5 | 沒寫型號：一個產品直接答；多個逐產品；只在衝突時反問 | ⚠️ | 程式路徑與測試在；無「衝突」判斷；五個 g2e 輸出 scope line 0 次（功能在量測中未觸發） |
| 6 | 量測與驗收程式一致 | ⚠️ | GPU 輸出 10:45，f944595 10:58 才改推論規則；HEAD 沒型號行為無線上數據 |
| 7 | graph 只在 reasoning route | ✅ | DEXRAG_GRAPH2_FACT 守門；byte-identical 測試通過 |

發現
| 嚴重度 | 位置 | 問題 | 建議 |
|---|---|---|---|
| 🟡 | reason.py:855 vs 1142–1144 | `_prefer_graph_premise_citations` 要 `page` 鍵，ask_live 的 chain_claims 只有 `pages`/`cite` → 線上 no-op；測試用 `page` 鍵沒抓到 | 統一鍵名，測試用 ask_live 實際形狀 |
| 🟡 | reason.py:801–810（f944595）與 g2e | 驗收數字是 be9eee4 規則量的，該規則 0 次觸發；HEAD 會讓 clarify 題改推論作答，無線上證據 | 操作員決定：以 g2e 數字驗收 HEAD，或先在 dev 集重量 |
| 🟡 | reason.py:786、824 | 家族清單含 canopen、cia402；route [] 的協定題可推論，回覆「以下依 CIA402 系列手冊」 | 推論候選排除非產品家族 |
| 🟡 | TASKS:62；item 5 後半 | dev150 不退步、sheet families 未跑；Reason-1 事實錯誤 baseline 未記 | 補跑或操作員明示豁免 |

獨立驗證：py_compile OK；pytest 93 passed；(a) 核對 0 失敗；chain 確定性 cmp 相同；真實 Analyzer 探針（ALM 燈閃 3 下 can_infer True；SDO abort route canopen；Heartbeat／0x6040 route [] can_infer True）；五個 g2e scope line 0 次；git 時間 be9eee4 09:43、GPU 10:45、f944595 10:58。

需操作員決定：HEAD 與 g2e 程式不同是否以 g2e 驗收或先 dev 集重量；「衝突」定義；dev150／sheet 是否豁免、Reason-1 baseline；協定文件可否作推論產品。

未檢查：GPU 線上未重跑；sealed-judge／agy 判讀未複核；DEMO 預設路徑只靠測試；graph1.chain 1 條 reset 事實（ev-ss-zh p10）chunk 層級找不到 quote。
