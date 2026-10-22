# 檢索路線圖與風險清單（提案，2026-10-20）

狀態：操作員 2026-10-20 核准（含 B4、CLI 提前）；2026-10-21 修訂：向量檢索提前到 B4、CLI 之後，embedding 本機與 Gemini API 都試，rerank 用本機 cross-encoder，檢索全部完成後才接生成（現行順序以 `MILESTONES.md` Planned order 為準，下表第 1 節為原提案）。順序已寫入 `MILESTONES.md`；各階段的詳細需求在該階段開始時才寫進 MILESTONES。本文件不是 spec；reviewer 仍以 `MILESTONES.md` 為唯一 spec。

目標：讓 retrieval 在客戶真實問法下穩定找到正確證據，找不到時明確說找不到，並且每一步改動都能證明沒有退步。

## 0. 現況（基準）

| | Hit@1 | Hit@6 | CorrectProduct@1 | Contamination@6 |
|---|---|---|---|---|
| B0 plain BM25（BV0 58 題） | 0.319 | 0.638 | 0.269 | 0.138 |
| B1 aliases + doc_product（BV0） | 0.489 | 0.766 | 0.769 | 0.121 |
| B1 aliases + doc_product（盲測 12 題） | 0.167 | 0.500 | 0.625 | 0.042 |

B0 失敗主因（`eval/results/B0-analysis.md`）：問句通用詞蓋過重點（G）、段落沒有型號（P/S）、中文問題對英文資料（L）、口語用詞不同（V）、reBot 混入（R）。B1 解掉大部分 P/S；G、L、V 仍在。

## 1. 建議順序

與原計畫的差別：**B4 提前到 B2、B3 之前**，**CLI `--prompt` 緊接 B4**。理由：P/S 是最大一類失敗，B4 直接解；B2 只影響少數題；端到端檢查越早越好。

| 順序 | 階段 | 做什麼 | 完成條件（exit criteria） |
|---|---|---|---|
| 1 | B1 收尾 | 操作員決定開關（建議 aliases + doc_product 開、terms 關）。 | MILESTONES 記錄決定；預設 config 寫死在 `retrieve.CONFIGS`。 |
| 2 | **BV1 題庫擴充** | 由 agent 出題（操作員 2026-10-21 決定，MILESTONES P1 決定 35 (2)：不收真實客戶問題）；目標 ≥150 題。固定拆成 dev（開發用）與 held-out（只在階段結束跑一次）。含簡體、英文、錯字、混合語言、多產品比較、文件沒寫的問題。 | 每類 ≥10 題；held-out ≥40 題且實作者看不到內容；`pipeline.py update` 驗證通過。 |
| 3 | **B4 routing / metadata filtering**（提前） | corpus.json 加 `doc_type`（product_spec / protocol / third_party）與 `audience`（external / internal）。查詢先做 entity resolution（product_registry）；高信心命中產品時，候選限制為該產品文件＋協定文件（canopen、mit 對所有產品適用）；外部客戶一律排除 third_party。沒有命中產品 → 不過濾。 | 單一產品題 Contamination@6 ≈ 0；cross_product 題（兩個產品）Hit 不降；無產品題 Hit 不降；trace 記錄過濾理由。產品過濾同時是型號防混淆的一環，與搜尋層前綴搭配；BM25 側前綴在此階段做 ablation，各自做 ablation（P1 決定 38 (d)）。 |
| 4 | **CLI `--prompt` / `--trace`** | `python3 cli.py "問題"`：表格列 top-k；`--prompt` 組成完整 prompt（規則＋證據＋問題），手動貼到 Claude 試；`--trace` 印每一階段的中間結果。 | 操作員用 20 題真實問題手動試，記錄回答品質（對／錯／該拒答）；結果存 `eval/results/e2e-YYYY-MM-DD.md`。 |
| 5 | B3 exact technical scoring | 識別碼（`3014h`、`07-23`、`0x706`、型號）完整命中加分；段落提到別的產品而查詢沒提 → 扣分（conflict penalty）。 | technical_identifier Hit@1 提升；dev 與 held-out 都無退步。 |
| 6 | B2 identifier / unit normalization | `Nm`／`N.m`／`N·m`、`3014h`／`0x3014`、`μ`／`u`、參數號寫法。只在搜尋層，不改原文。 | 對應題目進步；其他題無變化。 |
| 7 | 查詢側通用詞處理（G） | 從語料統計（文件頻率）產生停用 bigram 清單，不是從失敗題挑。 | ablation 證明有效；held-out 無退步。 |
| 8 | **B5 Evidence QC / Gate** | PASS / CLARIFY / ABSTAIN / ESCALATE。輸入：top score、margin、產品是否對上、errata 命中、third_party 命中、題目是否指名多產品。errata registry 由工程確認後才生效。 | 門檻只從 dev 分數分布推導；在 held-out 上 ambiguous → CLARIFY、unsupported → ABSTAIN、errata → ESCALATE 各 ≥90%。 |
| 9 | Dense / hybrid 試驗 | 本機小型 embedding（如 bge-m3，CPU）或付費 API（需操作員解除限制）；與 B4+B3 lexical 比較；兩條真實 lane 才做 RRF。候選：embedding 側的搜尋層前綴（文件標題＋型號＋章節路徑，程式加、不用 LLM，只進搜尋表示、不改原文；MILESTONES P1 決定 38 (d)）在此階段做 ablation。 | 單獨 dense、hybrid 各有 ablation 數字；L／V 類題目改善；資料不出公司（本機）或經操作員核准（API）。 |
| 10 | 生成端 | provider 可換；prompt 規則：只依證據回答、不推算規格、引用 chunk_id、證據不足就說不確定；答案層 benchmark（人工標 50 題正確答案後才用 LLM-judge）。候選：引用檢查（引用的 ID 必須在本次檢索結果內，否則擋下；P1 決定 38 (b)）。contextual summaries 是生成端之前的獨立階段（MILESTONES Planned order 14b；只進搜尋層、不當證據；決定 38 (c)）。 | 答案正確率、拒答正確率可量測。 |
| 11 | 上線營運 | 記錄真實查詢與結果；未命中／拒答的題目回流 BV 題庫；每次新文件跑 `update` 自動跑分；每季換一批 held-out。 | 有回流流程與責任人。 |
| 12 | 圖片描述 | 整個 RAG 跑通後，用多模態模型為每張圖片（PJI 尺寸圖、接線圖、CANopen／MIT 圖）寫描述並進向量庫（操作員 2026-10-21，MILESTONES P1 決定 37）。描述只進搜尋層還是可當規格證據，到時再決定。 | 圖片內容題的 ablation。 |

## 2. 需要謹慎的地方（按嚴重度）

### 會讓檢索「看起來對、其實錯」的

1. **對著考題調整。** 盲測題被看過一次就報廢。規則：實作者不讀 held-out 失敗題；要讀就換一批。每次 ablation 同時報「變好／變差題數」，不只看平均。B1 的同義詞清單就是例子：BV0 進步、盲測退步。
2. **題庫太小做細微決定。** 58 題 1 題＝2%，12 題 1 題＝8%。差距小於 2 題的結論視為「沒差」。擴充題庫（順序 2）優先於任何演算法。
3. **過濾比排序危險。** B4 過濾錯＝正確答案被整個拿掉，分數再高也救不回。只在 alias 高信心命中時過濾；模糊時只加分（B3）不過濾；多產品題保留所有被點名的產品；trace 必記過濾理由。
4. **metadata 錯一筆，整份文件出事。** corpus.json 的 `product_id`、`doc_type`、`audience` 要在 `update` 驗證（未知值、同產品多文件、third_party 缺標）。審核者已提醒 `PRODUCT_DOCS` 一產品一文件假設。
5. **絕對分數會隨語料變。** 新增一份文件就改變 IDF，所有 BM25 分數跟著變。B5 門檻不能用絕對分數寫死；用相對量（margin、正規化分數）並在每次 `update` 重新推導、重跑 held-out。
6. **LLM 會掩蓋檢索錯誤。** 生成端接上後，答得「順」不等於證據對。Gate 在 LLM 之前；答案層評測要人工標注，不先用 LLM 當裁判。

### 會讓證據本身錯的

7. **PDF 原文錯誤未處理。** `docs/pdf-issues-for-engineering.md` 等工程確認；在 errata registry 建立前，known_errata 題一律 ESCALATE。永遠不改來源文字。
8. **轉檔品質。** 表格錯位＝數值對錯欄。P1 的 QC 檢查 6 只標出疑點，核准前仍要人對 PDF。新文件照流程：convert → QC → 人工核對 → 簽名 → update。
9. **切塊與 section 編號。** ground truth 綁 `section_index`；重新切塊會改 id。`update` 的 remap 會處理，但模糊案例要人決定，不要自動選。

### 會讓系統失去可信度的

10. **第三方資料。** （reBot 已於 2026-10-21 從語料移除；原則保留給未來的第三方文件。）第三方文件永遠不能回答 Dexmart 規格；排除要在檢索前（存取控制），不是靠排序。未來若加內部 audience，才可包含。
11. **機密外流。** PJI 規格是機密。embedding 若走外部 API 需操作員核准；本機模型優先。Gemini key 尚待更換。
12. **R1 tokenizer 已凍結。** 改它＝所有基準失效。若非改不可，從 B0 重跑整條 ablation。
13. **可重現性。** 結果檔必須 byte-identical；任何非決定性（dict 順序、浮點加總順序、時間戳）都會讓退步檢查失效。
14. **審核獨立。** rag-reviewer 只拿 milestone id 與路徑，不拿實作者摘要。

### 已知但暫不處理

15. 長表格被長度正規化稀釋（N）：不手調 `b`；若要處理，用「表格逐列切塊」做 ablation。
16. 簡繁全文轉換：先只收清單內簡體寫法；題庫有足夠簡體題再評估完整轉換表。
17. 英文提問：題庫目前無純英文題；BV1 補。
19. BV1 出題：依檢索方法的盲點出題（操作員 2026-10-22，來源：Medium〈Beyond Vanilla RAG〉的 Hybrid 一節）。BM25 弱在換句話說，dense 弱在精確 identifier。BV1 兩類都要有足夠題數，並在 `entities` 標出 identifier，讓 B3／B2（identifier）與 dense lane（paraphrase）的 ablation 各有對照題。
20. BV1 出題：比較題（操作員 2026-10-22，來源同上的 Multi-Hop 一節）。例如「PJI57 和 PJI78 額定轉矩差多少」，答案需要兩份文件的證據。查詢分解目前範圍外（MILESTONES P1 決定 38 (3)）；BV1 先出幾題，記下 baseline 能不能在 top 6 同時找回兩份證據，作為日後是否做分解的數據。題型是否另開 category、`relevant` 欄位如何表示「兩份都要」，在 BV1 spec 時由操作員決定。
18. Gemini 管線規格審查（操作員 2026-10-21，MILESTONES P1 決定 38）：parent/child chunk（歸 indexing step 5 切塊）列為候選；**不採用**：跨文件 chunk 去重（與 M1 項 9 衝突：不同文件的相同文字視為不同證據；以文字 hash 做 embedding cache 可以）、semantic cache（不同產品的相近問題會互相拿到答案）、LLM 查詢改寫／分解（檢索完成前不做）、SQL／API 路由（沒有這類來源）、語料 PII 遮罩（規格書無個資；客服對話記錄屬營運階段）。

## 3. 每個階段固定流程

實作 → dev 題庫 ablation → 測試 → `rag-reviewer` → 審核原文存 `reviews/` → 操作員決定 → held-out 跑一次 → 下一階段。每階段輸出：`eval/results/<stage>.json`（byte-identical）、`<stage>-analysis.md`（含退步題逐題原因）。

## 4. 操作員要做的事

- 決定 B1 開關；決定本路線圖是否採用（特別是 B4 提前、CLI 提前）。
- 提供真實客戶問題來源（順序 2 的關鍵；沒有真實問題，題庫只能由我們編）。
- 工程部門確認 PDF 錯誤清單（順序 8 的前提）。
- 更換 Gemini key；決定 embedding 是否允許走外部 API（順序 9）。
