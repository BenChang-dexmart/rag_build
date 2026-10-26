# 驗收報告：Dense-2 → Rerank → Benchmark-4 → Gate（2026-10-26）

數字來源：`docs/MILESTONES.md` 各階段 Result、`eval/results/{Dense2,Rerank,Bench4,Gate}.json`（只有總分）、`docs/PENDING-DECISIONS.md`、`reviews/`。程式狀態：commit `175dc98`。保留題只看總分，沒有打開任何 `holdout_*.jsonl` 或封存目錄。

## 摘要

四段連跑完成。**Dense-2**：比了 8 個本地向量模型、68 種組合，規則判定不換，答案路徑仍是 BM25＋granite。**Rerank**：改在本機內顯（Intel iGPU）跑，採用 `gte-rr` 重排前 10 筆（`gte-rr:rr-10`），v2 dev EvidenceMRR 0.743 → 0.802、holdout_v2 0.698 → 0.755；全新保留題 holdout_v3 上 0.753 → 0.804，但這個差距的 95 % 區間 [-0.012, 0.114] 跨過 0，不能說已被證明。**Benchmark-4**：新封存保留題 185 題（可回答 111、需反問 19、文件沒寫 55）。**Gate**：採用候選 C；答得出來的問題 98 % 放行（109/111），但**兩個 90 % 目標都沒達到**：需反問 → CLARIFY 8/19（42 %）、文件沒寫 → ABSTAIN 14/55（25 %）。這在規格寫下時就預期會發生；補救要靠 14b／15 的本地 LLM 答案檢查，需要 GPU 主機。四個階段的審核都已通過（Rerank、Gate、Benchmark-4 計分各兩輪；Dense-2 兩輪）。

## 名詞（第一次出現時的白話）

| 名詞 | 意思 |
|---|---|
| EvidenceMRR | 正確證據段落排第 1 得 1 分、第 2 得 0.5、…、沒進前 6 得 0，所有題目平均。越接近 1 越好 |
| EvidenceHit@1／@6 | 正確證據在第 1 名／前 6 名內的題目比例 |
| dev／holdout | dev 可看可調；holdout 封存只看總分，用來確認沒調過頭。holdout_v2 已被多個階段把關過，不再「沒看過」；holdout_v3 是這次新寫的 |
| BM25／dense／RRF | 關鍵字搜尋／向量（語意）搜尋／把兩種名次合併 |
| rerank（cross-encoder） | 用較慢較準的模型，把前幾筆候選逐一與問題比對後重排 |
| iGPU／OpenVINO f16 | 本機 CPU 內建顯示晶片；OpenVINO 是 Intel 的推論工具，f16 是半精度數字（較快，略損精度） |
| Gate：PASS／CLARIFY／ABSTAIN／ESCALATE | 放行回答／先反問用戶是哪個產品／文件沒寫就拒答／轉人工（尚未做） |
| Wilson 區間／bootstrap 區間 | 對小樣本比例／分數差的 95 % 不確定範圍；區間跨過 0 代表差距可能只是運氣 |
| errata | 文件已知錯誤清單，等工程部確認 |

## Dense-2（本地向量擴充）

**結果：不換。** 規則比 68 種組合（8 個模型，無一跳過，12 個符合上線條件：記憶體 ≤ 4.0 GB、每題 ≤ 2.0 s）。

| 候選（皆含 BM25） | v2 dev | holdout_v2 | 每題秒 | 記憶體 GB | 授權 | 上線資格 |
|---|---|---|---|---|---|---|
| **granite（現行，base）** | 0.7433 | 0.6982 | 0.10 | 2.3 | Apache-2.0 | 是 |
| emb-gemma（規則選出，未採用） | 0.7581 | 0.7262 | 0.37 | 1.4 | Gemma（權重 `unverified`） | 是 |
| qwen3＋emb-gemma（上線資格內最高） | 0.7813 | 0.7274 | 1.79 | 3.0 | Apache-2.0＋Gemma | 是 |
| bge-m3（紀錄用） | 0.7663 | 0.7362 | 0.54 | 3.7 | MIT | 是 |
| arctic-l2 | 0.7643 | 0.7206 | 0.39 | 2.2 | Apache-2.0 | 是 |
| qwen3 | 0.7641 | 0.7148 | 1.43 | 1.6 | Apache-2.0 | 是 |
| harrier | 0.7558 | 0.7007 | 0.45 | 3.9 | MIT | 是 |
| e5-large-i | 0.7428 | 0.6903 | 0.57 | 3.7 | MIT | 是 |
| qwen3-4b＋m3-colbert（總分最高） | 0.8123 | 0.7673 | 3.49 | 9.2 | Apache-2.0＋MIT | 否（太大太慢；給 GPU 主機） |

- **採用**：無。base 不在最佳的並列組內，所以規則選「最簡單的並列者」`bm25+emb-gemma`，但它在 dev 有 1 題多產品問題變差，沒過安全檢查 S6 (b)，因此不採用。
- **變好**：（若採用 emb-gemma）dev +0.015、holdout_v2 +0.028。**變差**：1 題多產品 dev 題；qwen3 單獨每題 1.43 s，比更大的模型還慢。
- **風險**：emb-gemma 的權重來源是鏡像（`weights: unverified`），授權需確認；總分最高的組合本機跑不動。
- **審核**：`reviews/2026-10-25-Dense2.md`：round 1 不通過（1 項阻擋：`weights: unverified` 欄位缺漏），修好後 round 2 **通過**。規格審查：`reviews/2026-10-25-Dense2-spec.md`、`reviews/2026-10-25-Dense2-spec-triage.md`。

## Rerank（重新排序）

先在 CPU 上試，bge-rr-m3 跑 82 分鐘仍未完成，操作員 10:15 叫停；改用內顯後恢復（操作員「好，恢復 Rerank，改用內顯」）。上線條件：每題增加 ≤ 5.0 s、記憶體 ≤ 4.0 GB、可商用。

| 候選 | v2 dev | holdout_v2 | 每題增加秒 | 記憶體 GB | 授權 | 狀態 |
|---|---|---|---|---|---|---|
| base（不重排） | 0.7433 | 0.6982 | — | — | — | — |
| **gte-rr 前 10 筆，用 cross-encoder 分數重排（rr-10）** | **0.8022** | **0.7550** | 2.45 | 3.4 | Apache-2.0 | **採用** |
| gte-rr rr-20 | 0.8018 | 0.7505 | 4.94 | 3.4 | Apache-2.0 | 並列，較慢 |
| gte-rr rrf-10（重排名次再與原名次合併） | 0.7888 | 0.7486 | 2.45 | 3.4 | Apache-2.0 | 並列 |
| gte-rr rrf-20 | 0.7977 | 0.7578 | 4.94 | 3.4 | Apache-2.0 | 並列，較慢 |
| gte-rr 前 50 筆 | 未跑 | 未跑 | 10.57 | 3.4 | Apache-2.0 | 超過 5.0 s，不符資格 |
| bge-rr-m3 | 未跑 | 未跑 | 未量 | — | Apache-2.0 | 跳過：f16 轉換檢查 Spearman 0.980 < 0.99 |
| jina-rr | 未跑 | 未跑 | 未量 | — | CC-BY-NC-4.0（不可商用） | 跳過：與 `transformers` 5.20.2 不相容 |

- **採用**：`gte-rr:rr-10`（並列組中成本最低且過安全檢查者）；dev 提升的區間 [0.020, 0.099]，不跨 0。EvidenceHit@1 dev 0.650 → 0.732、holdout_v2 0.597 → 0.671。
- **變差**：dev escalation 0.900 → 0.667（n = 5）；holdout_v2 alias 0.441 → 0.333（n = 14）、cross_product 0.903 → 0.868、known_errata 0.917 → 0.889；holdout_v3 cross_product 0.767 → 0.672（n = 15，見 Benchmark-4）。
- **風險**：
  - 只比了 1 個可上線模型，不是目標要求的 3 個（bge-rr-m3 與 jina-rr 跳過）。
  - 模型最多讀 512 token：824 個候選對被截斷；證據段全被截掉的 50 題 dev 題得 0.685，其餘 0.831。
  - 內顯用 f16，與 fp32 有微小差（gte-rr 轉換檢查：最大差 0.017、Spearman 0.999）。
  - 沒有存分數的問題要用內顯：載入約 5 秒，之後每題約 2.5 秒。
  - gte-rr 需要 `embed.py` 裡的 `transformers` 5.20.2 相容補丁（不在審過的遠端程式碼內）。
- **審核**：`reviews/2026-10-25-Rerank.md`：round 1 有條件通過、round 2 **通過**。程式審查：`reviews/2026-10-25-Rerank-igpu-code-review.md`（有阻擋問題，4 項修正已做，後續由 Rerank.md 覆蓋）、`reviews/2026-10-25-Rerank-code-review.md`（遠端程式碼安全審查：僅安全面「有條件可離線跑」）。規格審查：`reviews/2026-10-25-Rerank-spec.md`、`-spec-triage.md`、`-igpu-spec.md`、`-igpu-spec-triage.md`。

## Benchmark-4（新保留題 holdout_v3）

為什麼要有：holdout_v2 已被多階段把關過；需要一份沒人看過的題目，做端到端檢查並檢驗 Gate。題目由只看文件的 agent 寫，另有盲驗證 agent 與第三位裁決。

**題目**（來源：PLAN、`PENDING-DECISIONS.md`、`reviews/2026-10-25-Benchmark4-agent-log.md`）

| 項目 | 數字 |
|---|---|
| 總題數 | 185（計畫 186） |
| 可回答／需反問（ambiguous）／文件沒寫（unsupported） | 111 ／ 19（計畫 30，少 37 %）／ 55（計畫 45） |
| 草擬題與 v2 dev 證據重疊 | 64／186，已用同事實檢查替換或剔除 |
| 與 v2 dev 證據重疊（最終） | 0 |
| Gate 兩類的獨立稽核 | 文件沒寫／需反問第一輪稽核 62 題，無改寫、無剔除；H12 補題稽核 20 題，改寫 5、剔除 2 |
| 封存失誤 | 兩份 agent 回報提到 6 題的主題（沒有答案或證據） |
| 操作員抽查表 | 28 題在封存目錄（`/home/ben/dexmart-rag-sealed/2026-10-25-Benchmark4-operator-check-holdout.md`，我沒有打開）；規格：抽查錯超過 3 題要重做該批 |

**計分**（`Bench4.json`，只計一次，在 Gate 門檻 commit `1c25f5f` 之後；111 題可回答）

| 路徑 | EvidenceMRR | EvidenceHit@1 | EvidenceHit@6 |
|---|---|---|---|
| base：BM25＋granite | 0.753 | 0.649 | 0.901 |
| **採用路徑：base＋gte-rr:rr-10** | **0.804** | **0.721** | **0.919** |
| Dense-2 規則選出 emb-gemma（未採用） | 0.805 | 0.730 | 0.910 |
| BM25＋bge-m3（紀錄） | 0.800 | 0.712 | 0.937 |

- **變好**：Rerank 的提升在新題上也出現（+0.051）。各類別：technical_identifier 0.767 → 0.848、protocol_howto 0.748 → 0.820、exact_spec 0.683 → 0.750、paraphrase 0.881 → 0.929、alias 0.438 → 0.563（n = 8）。
- **變差**：cross_product_disambiguation 0.767 → 0.672（n = 15）。
- **要誠實說的**：採用路徑相對 base 的 bootstrap 95 % 區間是 [-0.012, 0.114]，跨過 0；規格定義的「發現」（Hit@6 低於 base 或區間完全 < 0）沒有觸發，`findings` 為空。emb-gemma 在 v3 上與採用路徑一樣好（0.805 vs 0.804，且更快更省記憶體），但規格規定不依 v3 改選擇，所以只作為資訊。
- **風險**：需反問只有 19 題，Gate 的 CLARIFY 比例區間很寬；holdout_v3 已用過一次，下次推導門檻需換新題。
- **審核**：Benchmark-4 計分審核：見 reviews/2026-10-25-Benchmark4-scoring.md（round 1 有條件通過、round 2 通過；新增 CANopen 分開報告：rerank 的 v3 進步幾乎全來自 CANopen 題，0.751 → 0.853；其他文件 0.756 → 0.763，emb-gemma 0.814）。規格審查：`reviews/2026-10-25-Benchmark4-spec.md`、`reviews/2026-10-25-Benchmark4-spec-triage.md`；agent 紀錄：`reviews/2026-10-25-Benchmark4-agent-log.md`。

## Gate（把關）

**兩個目標（90 %）在 holdout_v3 都沒達到。**

| 目標 | 結果（點估計，Wilson 95 % 區間） | 達標 |
|---|---|---|
| 需反問 → CLARIFY | 8/19 = 42 %（23–64 %） | 否 |
| 文件沒寫 → ABSTAIN | 14/55 = 25 %（16–38 %） | 否 |
| 可回答 → PASS（不能擋太多好答案） | 109/111 = 98 % | 是（目標 ≥ 90 %） |

**為什麼沒達到**：Gate 只看檢索分數與產品比對。這能讓好答案順利通過（很少誤擋），但分不出大多數文件沒寫的問題（它們的檢索分數跟一般問題差不多），也分不出大多數需要反問的問題。dev 上 CLARIFY 的天花板本來就只有 11/16（規格：5 題需反問 dev 題的前 6 筆沒有任何產品文件）。這個缺口要靠 14b／15 的答案檢查（本地 LLM，需 GPU 主機）。規格在跑分數之前就預告「90 % 目標預期達不到」（dev 交叉驗證：CLARIFY 約 0.63、ABSTAIN 約 0.1–0.4）。門檻沒有在 v3 上重調（路線圖規則 1）。

| 候選 | dev PASS／CLARIFY／ABSTAIN | holdout_v2 | holdout_v3 |
|---|---|---|---|
| 不設 Gate（一律 PASS） | 244/244、0/16、0/18 | 246/246、0/15、0/16 | 111/111、0/19、0/55 |
| A 只看分數與名次差（對照） | 222/244、5/16、2/18 | 218/246、0/15、1/16 | 98/111、6/19、2/55 |
| B 分數＋產品 | 235/244、12/16、3/18 | 234/246、3/15、2/16 | 106/111、8/19、3/55 |
| **C B＋用 BM25 最高分判斷 ABSTAIN（採用，門檻 `t_lex` 11.49）** | 229/244、11/16、9/18 | 224/246、3/15、6/16 | 109/111、8/19、14/55 |
| D B＋用 cross-encoder 分數判斷 ABSTAIN（只能離線） | 235/244、12/16、3/18 | 234/246、3/15、2/16 | 106/111、8/19、3/55 |

- **採用**：C（dev 目標函數最高；規則允許採用：dev 與 holdout_v2 可回答放行 ≥ 90 %，且勝過「一律 PASS」）。門檻檔 `Gate_fit.json` commit `1c25f5f`，sha256 `0647ae8e…a23dca`，先於 v3 計分。
- **變好**：v3 上多攔下 14/55 沒寫的問題與 8/19 需反問題，同時只誤擋 2/111 好題。**變差**：dev 的 ABSTAIN 9/18（50 %）到 holdout_v2 6/16、v3 14/55（25 %）逐步下降，dev 數字偏樂觀；holdout_v2 誤擋 22/246。
- **風險**：
  - ESCALATE（轉人工）沒做：dev 上 escalation 題 12/14、known_errata 8/8 被放行（等工程部確認 errata 清單）。
  - 未註冊產品家族（OMSX、DEV、M0X、BVP）算「沒指名產品」，是已知漏失。
  - 需要重新推導門檻時（文件更新後），`python3 retrieve.py --gate` 前 Gate 會回 `UNAVAILABLE`。
- **審核**：Gate 審核：見 reviews/2026-10-25-Gate.md（round 1 有條件通過、round 2 通過）。規格審查：`reviews/2026-10-25-Gate-spec.md`、`reviews/2026-10-25-Gate-spec-triage.md`。

## 審核檔一覽（2026-10-25）

| 檔案 | 內容／結論 |
|---|---|
| `reviews/2026-10-25-Dense2.md` | rag-reviewer：round 1 不通過 → round 2 通過 |
| `reviews/2026-10-25-Rerank.md` | rag-reviewer：round 1 有條件通過 → round 2 通過 |
| `reviews/2026-10-25-Rerank-igpu-code-review.md` | 程式審查：有阻擋問題，已修 |
| `reviews/2026-10-25-Rerank-code-review.md` | 遠端程式碼安全審查：僅安全面有條件可離線跑 |
| `reviews/2026-10-25-Benchmark4-agent-log.md` | 出題 agent 簡報與回報計數（含封存失誤） |
| `reviews/2026-10-25-{Dense2,Rerank,Rerank-igpu,Benchmark4,Gate}-spec.md` 與 `-spec-triage.md` | 規格前的找錯與分流（不是階段結論） |
| Gate、Benchmark-4 計分 | 審核進行中，尚無檔案，不宣稱結論 |

## 需要操作員決定（去重；括號為 claude_2 建議）

| # | 決定 | 選項 | 建議 |
|---|---|---|---|
| 1 | Dense-2：emb-gemma 沒過 S6 (b)（1 題多產品 dev 題變差），要不要仍然採用 | 採用／照規則不換 | **不換**，交件版維持 granite；emb-gemma 列為下一個候選（v3 上與採用路徑同分、更便宜）。若之後要用，先確認 Gemma 授權與權重來源 |
| 2 | Rerank 只比 1 個可上線模型：bge-rr-m3 的 Spearman 檢查太嚴（失敗原因是不相關段落分數全擠在 -11.03，f16 解析度重排了這一群），要不要核准修改檢查並再試一次 | 接受現況／改檢查再轉換一次（約 3 分鐘轉換＋約 70 分鐘 dev 計分） | **接受現況**；規則是失敗後不調整，且週二交件前時間緊；bge-rr-m3 與 jina-rr 留給 GPU 主機 |
| 3 | 預設 `retrieve()` 現在需要內顯（沒存分數的問題載入約 5 秒＋每題約 2.5 秒），部分測試依賴不進 git 的 `index/rerank/gte-rr/scores.jsonl` | 接受／改回不重排 | **接受**，寫進已知限制 |
| 4 | Rerank 資格表「先於任何 dev 計分寫入」的順序，無法由 git 證明（Rerank.json 只 commit 過一次，meta.json 吻合） | 接受／下次要求另存資格快照 | **接受**，下次先存快照 |
| 5 | Benchmark-4 需反問題只有 19/30，Gate 的 CLARIFY 以 n = 19 衡量 | 交件後補第二批／維持 | **維持**；補題只會縮小區間，不會讓門檻變準，且 v3 已用過，下次推導門檻本來就要新題 |
| 6 | Benchmark-4 封存失誤：6 題的主題被主線程看到（無答案） | 接受／該 6 題從 v3 剔除重算 | **接受**；沒有任何檢索或 Gate 選擇依它們而定，審核者有 id 清單 |
| 7 | 操作員抽查 28 題（封存表）：誰看、何時看 | 交件前看完／略過 | **交件前看完**；錯超過 3 題要重做該批並重新計分（本報告沒有看到抽查已完成的紀錄） |
| 8 | Gate 規格 item 1（無門檻檔 → `UNAVAILABLE`／`NO_FIT`）與 item 6（未採用 → `result["gate"]` 不存在）互相矛盾；程式照 item 6，採用的 `Gate_fit.json` 若被刪，結果會靜默沒有 gate | 接受／加一個程式常數標示「已採用」 | **交件後再加常數**；現在不改程式 |
| 9 | Gate 的「關閉」門檻用 `None` 表示，不是規格寫的 0（因為 cross-encoder logit 可為負） | 接受 | **接受**（程式審查已看過） |
| 10 | Gate 設計取捨：誤 CLARIFY 只多問客人一句、誤 PASS 會靜默答錯產品；放行下限 0.90；用絕對分數而非相對分數；使用 B2 沒採用於檢索的 `bare_model` 偵測；dev 標籤 bv2-119／bv2-121 有爭議 | 接受／改 | **接受**；都是 claude_2 的數字，已寫在規格並由審核者看過 |
| 11 | Gate 目標未達，仍標示為「已完成並採用 C」嗎 | 標 PASSED 並揭露未達／等 14b／15 後再驗 | **標 PASSED 並明寫未達**（這是量測結果，不是工程缺陷）；PASSED 一詞只有操作員能下 |
| 12 | `docs/PROJECT_CONTEXT.md` §二仍寫「目前沒有 reranker」 | 改字／不改 | **改**，建議一句：「reranker：gte-rr，本機內顯，前 10 筆重排，已在答案路徑」（措辭由操作員決定） |
| 13 | Dense-2 規格 item 0 的「8 個段落在 10–100 % 長度」實作成 30–100 % | 接受 | **接受** |

## 建議與下一步

1. ~~等兩份審核~~：已完成，兩份都在第 2 輪通過（`7ef79db`、`a288a16`）。
2. **交件前**：確認機器空閒記憶體（granite 需 2.3 GB、gte-rr 需 3.4 GB），在乾淨狀態跑一次 CLI 示範；填好 `docs/HANDIN.md`；操作員看完抽查 28 題。
3. **交件時對外說法**：檢索端比 base 好（v3 +0.051，但區間跨 0）；Gate 能放行好答案但攔不住多數無依據或需反問的問題，需要 LLM 答案檢查。
4. **交件後（需 GPU 主機與本地 LLM）**：14b Context 摘要、15 Generation 寫答案與引用檢查（這是補 Gate 缺口的主要手段）；重跑本機排除的候選（bge-rr-m3、qwen3-4b＋m3-colbert 等）；工程部確認 errata 後做 ESCALATE；換一批新保留題再推導 Gate 門檻。
5. **若要再提升排名**：考慮 emb-gemma 加 gte-rr 的組合（未測；規格禁止依 v3 改選擇，要在新保留題上先預先登記再測）。


## 操作員決定（2026-10-26）

操作員對 13 項的回覆：「全部按照你認為可以達到企業級RAG去建議跟設計」；第 7 項：「略過」。claude_2 依「企業級」重新檢查每一項建議：理由是既定規則的維持原建議，理由只是交件時間的重新判斷。PASSED 一詞仍待操作員親口說。

| # | 決定 |
|---|---|
| 1 | 照規則不換；emb-gemma 列為下一個候選（先確認 Gemma 授權與權重來源） |
| 2 | 接受現況；bge-rr-m3、jina-rr 留給 GPU 主機 |
| 3 | 接受，寫進已知限制。已確認：內顯不可用且分數沒存時，`retrieve()` 會明確停止並報錯（`embed.py`：no OpenVINO GPU device），不會靜默改用不重排的結果 |
| 4 | 接受；下一階段起，資格表在任何 dev 計分前另存快照並 commit |
| 5 | 維持 |
| 6 | 接受 |
| 7 | **略過**（操作員）。holdout_v3 的題目與答案沒有經過人工抽查；所有 v3 數字都以未抽查的標籤為準，交件包寫明 |
| 8 | **改為現在做**（原建議「交件後」只是因為時間）：Gate 已採用，所以 `Gate_fit.json` 遺失或未採用時，`retrieve()` 回傳 `gate` = `UNAVAILABLE`／`NO_FIT`，不再靜默沒有 gate。程式常數 `retrieve.GATE_ADOPTED`；規格 Gate item 6 的修訂寫在 MILESTONES Gate 段 |
| 9 | 接受 |
| 10 | 接受 |
| 11 | 建議標 PASSED 並明寫目標未達；**待操作員回「PASSED」** |
| 12 | 改：PROJECT_CONTEXT §二的 reranker 一行加註現況（2026-10-26） |
| 13 | 接受 |

## CLI 示範實測（2026-10-25 22:05）

`.venv/bin/python cli.py "PJI57 額定扭力多少"`：Gate PASS（candidate C），第 1 筆為 PJI57 模組規格表；含載入 granite 與內顯 rerank 共 24.6 秒（首次載入）。載入 gte-rr 的 tokenizer 時 transformers 會印出一行 `Do you wish to run the custom code? [y/N]`，不需輸入、會自動繼續（外觀問題，列入待決）。

## CLI 示範重跑（2026-10-26 16:41，Gate 防呆修改之後）

`.venv/bin/python cli.py "PJI57 額定扭力多少"`，真實內顯 rerank（沒有替代 scorer）：`gate: PASS (OK); candidate C; escalate_checked False`，第 1 筆仍是 PJI57 模組規格表（`pji57:A0-20260507-p3:s000:c000`）。
