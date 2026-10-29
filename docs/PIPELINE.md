# 固定 RAG 流程（rev 2，操作員 2026-10-29 核准；D5 待 store 文件列表）

> claude_2 2026-10-29 草擬，依操作員「先不處理上線 先把未來RAG流程固定」。rev 2 依挑錯審核 19 項修正（見文末）。
> 本檔不改 `docs/PROJECT_CONTEXT.md` 與 `docs/MILESTONES.md` 的條文；核准後，各階段規格仍逐段寫進 MILESTONES。
> 範圍：從客人問題到答案的處理流程與評估方式。不含上線部署（API 服務、正式主機、k8s）。
> 標「提案」的內容由第七節的操作員決定（2026-10-29）處理；決定結果見第七節「決定」欄。

## 一、流程

依據 PROJECT_CONTEXT §一.4（Customer → … → Customer / Human）、§七、§九，以及 MILESTONES Planned order 第 14–17 項。

路徑：Filter-2 驗收（3）起以 T48（48 GB 卡）為主路徑，LLM-1 沿用；GPU-1 的主結果是 TMAX。哪一條是固定流程的目標，以及整條流程的延遲預算（LLM-1 的 3 秒或目標收斂的 15 秒），是操作員決定 D1。下表以 T48 填寫。

| # | 步驟 | 做法 | 程式／檔案 | 依據 | 狀態 |
|---|---|---|---|---|---|
| 0 | 請求情境 | 對外客人（`audience: external`）；繁中、英文 | `retrieve.visible` | 目標收斂 | 已做（單輪）；多輪見 D7 |
| 1 | 問題正規化 | R1 斷詞；B2 寫法統一（hex、model）；用語表 | `tokenizer.py`、`terminology.json`、`retrieve.CONFIGS["B2-adopted"]` | Tokenizer、BM25-4 | 已做 |
| 2 | 問題理解 | 規則產品辨識＋短代號；規則不足時 LLM-ID（gemma4-26b-moe）補判，含 `excluded` 機制 | `retrieve.py`（short_ref）、`short_refs.json`、`llm1.py` | Filter-2、LLM-1（含 amendment A） | 已做：離線（已存輸出）與主機延遲測試 |
| 3 | 分流 | 問題含參數或物件編號 → 也走確定查表；兩邊結果分開帶入證據包（**提案**，分流規則 D8） | — | PROJECT_CONTEXT §七、§九 | 未做 |
| 4 | 確定查表 | 權威證據，帶頁碼或頁碼範圍；**不和檢索結果做 RRF**。範圍只限手冊實際定義的表（D8） | 現有 `~/.claude/skills/dexmart-can/lookup.py`（17 參數、26 物件、COB、MIT 錯誤碼），未接進 rag | PROJECT_CONTEXT §七 | 未做 |
| 5 | 產品過濾 | 辨識到產品只搜該產品文件；協定文件不受過濾 | `retrieve.py` route | Filter、Filter-2 | 已做 |
| 6 | 候選檢索 | BM25（B2-adopted）＋ bge-m3 ＋ m3-colbert | `retrieve.PATHS["GPU1-T48"]` | GPU-1 | 離線分數＋主機延遲測試 |
| 7 | 合併 | RRF | `retrieve.py` | Fusion | 同上 |
| 8 | 重新排序 | mxbai-rr-large 重排前 50 | 同上 | GPU-1 | 同上 |
| 9 | 證據品質檢查 | 命中已知勘誤 → 附警告，原文不改，Gate 決定。勘誤登錄要工程部確認後才採用；機器狗 bench 實測不得當客戶證據 | 未建；草稿來源 skill `errata-and-pitfalls.md` E1–E5、PROJECT_CONTEXT §八 | PROJECT_CONTEXT §八、Planned order 14、操作員 2026-10-25 (3) | 未做；**需 RD**（D4） |
| 10 | 證據選取 | Gate 讀前 6 筆；送生成的證據範圍與截斷規則在 Generation-1 規格決定 | — | Gate.1 | 未定 |
| 11 | 證據把關 | LLM-1 選定設定：`eval/results/LLM1.json` 的 gemma4-26b-moe `gate_fit`（`t_lex: None`，詞彙拒答關閉）；ABSTAIN = 沒有命中或 LLM-ANS 說「沒答案」；「部分」視為 PASS（LLM-1 item 4）。待驗證：「反問＋沒答案 → 拒答並附提示」（LLM-1 驗收帶入）。ESCALATE 等勘誤登錄確認 | `eval/results/LLM1.json`、`llm1.py`；`retrieve.decide` | LLM-1、Filter-2 | PASS／CLARIFY／ABSTAIN 已做（離線）；ESCALATE 未做 |
| 12 | 證據包 | 檢索與生成之間唯一介面：問題、正規化結果、實體、產品、路由、過濾、候選紀錄、分數、選出的證據與出處、警告、把關結果、信心與診斷。生成層不需要知道 BM25、向量、RRF | `retrieve()` 回傳 hits＋trace，格式未固定；GPU 路徑的 gate 回 `UNAVAILABLE/OTHER_PATH` | PROJECT_CONTEXT §九 | 格式未定 |
| 13 | 寫答案 | 本地 LLM 只根據證據包寫答案，每個事實附引用（chunk id＋頁碼或頁碼範圍，不製造假精準）。模型在 Generation-1 用答案題庫比較候選後選（gemma4-26b-moe 是候選之一）。客人看到的拒答、反問文字延後（目標收斂） | — | Planned order 15、PROJECT_CONTEXT §十六 | 未做 |
| 14 | 答案檢查 | (a) 每個引用的 id 必須在該題的檢索結果裡，否則擋下（Planned order 15）；(b) **提案**：答案裡的數字、單位、型號、物件編號都要出現在引用證據；不通過時怎麼處理見 D9 | — | Planned order 15、P1 item 38 (b) | 未做 |
| 15 | 輸出 | 第一版給內部客服看過再回客人 | — | 目標收斂 | 延後（上線範圍外） |

其他已核准但不在主流程表的項目：14b 段落背景摘要（只用於搜尋，在 15 之前，D6）；16 營運（查詢紀錄、回饋、保留題輪替）與 17 圖片描述（整條流程跑通之後）。

現有的現場路徑：`llm1_host.latency` 已在主機上把新問題現場跑過 LLM-ID → bge-m3／colbert／BM25 → RRF → mxbai 重排 → Gate → LLM-ANS（但用 Filter-2 的 Gate 擬合，不是 LLM-1 的；見第四節）。單一流程函式以它為基礎，本機模式只能重播已存分數的題目。

## 二、固定規則

1. 原文證據不改；搜尋用的表示法另外加（§一.5）。
2. 能用規則、查表解決的，不交給 LLM（§一.3）。
3. 查表結果是權威證據，不和檢索結果做 RRF（§七）。
4. 勘誤只附警告，不改原文；Gate 決定；登錄經工程部確認才採用（§八、Planned order 14）。
5. 沒有證據不回答；PASS、CLARIFY、ABSTAIN、ESCALATE 分開（§一.2）。
6. 生成層只讀證據包（§九）。
7. 只用本地模型，公司資料不送外部 API（操作員 2026-10-23、10-26）。例外：dev 題可送舊 chat-bot 一次做對照（Planned order，2026-10-28）。
8. 生成供應者可替換（§十六、Planned order 15）。
9. 每個新元件都要在 dev 量到效果才採用；每段用封存題判一次。

## 三、評估方式

- **判定寫法**：D2（流程問題 #2，尚未核准）。
- **題庫**：dev 用 v2 dev、en dev、dev_v5（共 547 題）。階段封存題從 CANopen 與 MIT 手冊出（Benchmark-8，操作員 2026-10-29 B1）。後果：產品辨識、短代號，以及 PJI 產品的答案，在封存題裡沒有新題，只在 dev 判定。
- **最終驗收**：目標收斂的「≥ 600 題真實客服／業務問題，工程部核對答案」仍是核准的最終驗收，目前無法進行。Benchmark-8 只是階段封存題，不是最終驗收。
- **答案評分**：Planned order 15 要求「先有人工標註的答案題庫，才能用 LLM 評分」。目前沒有 RD 協助，是否免除這一條是 D3。`answer_key` 是自由文字，和它比對實際上就是 LLM 評分。
- **能量到什麼程度**：數字、型號錯誤可以用確定性檢查抓；「文件沒寫卻答」只能靠拒答題和 LLM 評分。在信賴區間判法下，要證明事實錯誤 ≤ 0.5 %，需要約 765 題全對（雙尾 95 % Wilson）。出題、寫答案、檢查都是同一家模型（流程問題 #7）。

### 操作員 2026-10-29 追加（GPT 五點建議全部採用，`docs/COLLABORATION.md` 操作員決定 4、5、7）

1. **依嚴重度的驗收標準。** 高嚴重度失敗用計數判定、零容忍：答錯產品的事實答案、捏造技術數值、捏造引用；每項報 k／n 並註明「0 次觀察到不代表真實失敗率是 0」。其他指標（例如 CLARIFY 與 ABSTAIN 分錯）照 D2 的三種結果或允許錯 k 題。
2. **Gate 完整混淆矩陣。** Gate 相關階段報 PASS／CLARIFY／ABSTAIN（／ESCALATE）對標準答案的完整矩陣，特別列出 CLARIFY → ABSTAIN、ABSTAIN → CLARIFY、PASS → ABSTAIN；32 題該拒答與 21 題該反問兩邊都要保護。**Gate 正確性與客人端安全分開呈現**：例如 CLARIFY → ABSTAIN＋「請指定產品」是安全的行為錯誤，但仍是分類錯誤。
3. **獨立的 Gate 行為盲測題。** Gate-2 是看了 holdout_v6 才設計的，v6 不再是它的獨立證據。Benchmark-8 另外出一批 Gate 行為題（PJI 沒指定產品的反問題、沒指定產品且文件沒寫的題目），測的是行為不是事實，所以免同事實檢查；題數在 Benchmark-8 規格決定。
4. **生成四段評估。** GEN-1 證據包 → 答案；GEN-2 事實是否忠於證據；GEN-3 引用驗證與正確性；GEN-4 回答政策（PASS／CLARIFY／ABSTAIN／ESCALATE）。量生成時檢索與證據包凍結，除非實驗標明 E2E。
5. **結構化 claims。** 生成先輸出機器可讀的 claims（產品、屬性、數值、單位、條件、證據 id），程式驗證後才產生客人看的文字；簡單事實可用固定模板產生文字。
6. **功能採用流程。** dev 達標 → DEV ACCEPTED（採用候選）→ 盲測通過 → 建議採用 → 操作員核准 → ADOPTED。實驗可以在實驗設定暫時開啟，但不成為預設。

## 四、和現況的差異（給操作員）

1. **程式預設仍是筆電路徑**：`retrieve.DEFAULT_DENSE = "granite"`、`DEFAULT_RERANK = ("gte-rr", "rr", 10)`；PROJECT_CONTEXT §二與 `docs/PLAN.md` 也這樣寫。
2. **T48 有兩份 Gate 擬合**：LLM-1 選定的是 `LLM1.json` 裡的 gemma 擬合（詞彙拒答關閉）；主機延遲測試用的是 Filter-2 的 `Gate_fit_T48.json`（`t_lex` 10.23）。固定流程用前者；延遲測試因此是上限。
3. **GPU 路徑在本機只能重播**：`retrieve()` 對 GPU 路徑回傳 gate `UNAVAILABLE/OTHER_PATH`；新問題只能在主機上跑。
4. **查表資料很小**，手冊不一定有完整參數表（skill 註明其他參數意義未知）；MIT 只有 COB 與錯誤碼查詢。

## 五、剩下的工作：誰能做

| 工作 | claude_2 自己（本機） | 需要操作員開 GPU 主機 | 需要 RD 或目前做不到 |
|---|---|---|---|
| Gate-2：「反問＋沒答案 → 拒答」在 dev 驗證（547 題都有 LLM-ANS 輸出） | ✓ | | ~~盲測判定靠 chat-bot 對打題（D5）~~ 操作員 2026-10-29 更正：盲測判定是 Benchmark-8 A 部（第八節 3、12–16） |
| Package-1：證據包格式、單一流程函式（本機重播，主機現場） | ✓ 寫程式與重播 | ✓ 現場驗證 | |
| Lookup-1：確定查表 | ✓ 抽表與接線 | | 抽出的表要對照 PDF（D8） |
| QC-1：勘誤登錄 | ✓ 只能起草 | | 採用要工程部確認（D4） |
| Benchmark-8：CANopen／MIT 封存題 | ✓（子代理） | | |
| Generation-1：寫答案＋答案檢查，候選模型比較 | ✓ 寫程式 | ✓ dev 與封存題 | 人工答案題庫（D3） |
| 與舊 chat-bot 對打 | ✓ 準備題目與評分 | | 公平性待確認（D5） |
| TMAX 報告列、模型快取清理（下次開機先做） | | ✓ | |
| 最終驗收（真實問題＋工程部核對） | | | ✓ |
| 正式硬體與延遲判定 | | | 操作員／IT 決定前，延遲只報（流程問題 #6） |

## 六、建議執行順序（一次核准整串，比照 2026-10-25「1B」）

> 操作員 2026-10-29（方向討論 1，見第八節）改為：Gate-2 不再單獨一段，改成 Package-1 裡預設關閉的決策後轉換；Gate 盲測在 Package-1 後、只走文件路徑。下列 1、2 依此解讀。

1. Gate-2（本機；併入 Package-1，見第八節）。
2. Package-1（本機重播；主機現場驗證併入第 7 步生成的開機）。
3. Lookup-1（本機）。
4. QC-1 草稿（本機；採用等 RD）。
5. Benchmark-8（子代理，與 1–4 並行）。
6. 14b 段落背景摘要（若 D6 選做）。
7. Generation-1：寫答案＋答案檢查＋候選模型比較＋chat-bot 對打；開機第一步是模型快取清理，順便補 TMAX 報告列。

每段照原流程：規格 → 挑錯審核 → 實作與測試 → `rag-reviewer` → 審核原文存 `reviews/` → 最後一次交操作員驗收；標 PASSED 要操作員的話。

## 七、操作員決定

| # | 問題 | 選項 | claude_2 建議 | 決定（操作員 2026-10-29） |
|---|---|---|---|---|
| D1 | 固定流程的目標路徑與延遲預算 | T48＋3 秒／T48＋15 秒／TMAX＋15 秒 | T48＋15 秒：沿用已驗證的 T48，延遲用目標收斂的 15 秒（寫答案會超過 3 秒） | T48＋15 秒 |
| D2 | 判定寫法 | A 照舊比實測值＋最少題數／B 區間整個過門檻才算過／C 三種結果 | C，細節：雙尾 95 % Wilson；「≤」目標看上界、「≥」目標看下界；每個目標事先定最少題數，不足只報；n = 0 算未達（同 Filter-2）；混入率維持 bootstrap、證據率維持「變差 ≤ 變好」、延遲只報 | C 三種結果（細節同建議） |
| D3 | 沒有人工答案題庫時，是否免除 Planned order 15「先人工標註才用 LLM 評分」 | 免除，改用 LLM 評分＋確定性檢查＋錯題逐題列出／不免除，Generation-1 等人工標註 | 免除，並在每份報告標明「未經人工核對」 | 免除；每份報告標明「未經人工核對」 |
| D4 | 勘誤登錄沒有 RD 確認 | 只起草、不採用，ESCALATE 繼續不做／操作員自己對照 PDF 確認 | 只起草；Evidence QC 等 RD | 只起草不採用；Evidence QC 與 ESCALATE 等 RD |
| D5 | 和舊 chat-bot 對打 | 先送 5 題 dev 題測 chat-bot 有沒有收錄 PJI／CANopen 文件／取消對打 | 先送 5 題測 | 改為先列 chat-bot store 文件（不送題）；待操作員以真金鑰執行列表 |
| D6 | 14b 段落背景摘要 | 在 Generation-1 前做／延後 | 延後：檢索已到 0.98，先做生成 | 延後 |
| D7 | 多輪對話 | 列為新需求，Generation-1 之後／不列 | 不在這次固定流程裡，之後再議 | 延後 |
| D8 | 確定查表的範圍與核對 | 只做手冊實際定義的表，操作員抽查 PDF／不做查表 | 只做手冊有定義的表；操作員抽查 10 筆 | 只做手冊有定義的表；操作員抽查 10 筆後採用 |
| D9 | 答案檢查不通過時 | 改成 ABSTAIN／重寫一次再檢查／兩者 | 重寫一次，仍不通過就 ABSTAIN | 重寫一次，仍不通過就 ABSTAIN |

| D10 | PJI 規格書標 confidential 卻對外可見 | 標錯、可公開／可給客人看但不能公開散布／只能內部 | （操作員提問後新增） | 可給客人看，不能公開散布：上線時要有登入與客戶權限（上線範圍外，記為上線前置條件）；現階段 `audience`／`classification` 不改 |

## 八、操作員決定（方向討論 1＋grilling，2026-10-29）

來源：`reviews/deliberation-2026-10-29-direction/05-operator-package.md` 與其後的逐題確認。

**順序**
1. 下一個 milestone 是 Package-1，Benchmark-8 同時準備（子代理）。
2. Gate-2 寫成決策後轉換（不改 `_sweep`），放在 Package-1、預設關閉；狀態 DEV CANDIDATE。
3. Gate 盲測在 Package-1 之後，只走文件路徑；Lookup-1 完成後重查受影響的題。
4. Package-1 只做本機重播；主機現場驗證併入 Generation-1 開機。
5. Codex 顧問審查 A、B 都用 high（操作員「codex 用high當adviser」）。

**Gate 盲測題組（Benchmark-8 的 Gate 部分）**
6. 四類（CLARIFY／ABSTAIN／跨產品陷阱／PASS 控制組），每類約 40，共約 160。
7. 中英各半；每章節每類最多 2 題。
8. CLARIFY 類至少 15 題是「只有部分產品有答案」的難題。
9. ABSTAIN 類至少 12 題沒指定產品、泛稱 the drive／驅動器，中英各半。
10. 出題前記錄出題說明（brief）的 sha256；出題時不看 Gate-2 結果。
10a. B1 的範圍（操作員 2026-10-29「B1 只管事實題，Gate 題可用 PJI」）：B1（只從 CANopen／MIT 出題）只適用事實題組；Gate 盲測題可以用 PJI 規格書（問沒寫或因產品而異的內容），但不重複 dev／舊 holdout 已問過的事實。

**Benchmark-8 規格審查後的決定（操作員 2026-10-29，挑錯 `reviews/2026-10-29-Benchmark8-spec.md`、Codex A `reviews/2026-10-29-Benchmark8-codexA.md`）**
10b. 反問類的題組上限改以「屬性」計：同一屬性（跨產品，例如額定扭矩）每類最多 2 題；仍不足約 40 題時，反問類指標只報，Gate-2 損失規則（第 12 項）照算。
10c. 10a 的「不重複已問過的事實」：反問／拒答題比「問法／主題」，不可重複 dev 與舊 holdout 的同一問法（holdout_v6 必查）；回答類與陷阱類的回答題做完整同事實檢查。
10d. Gate 盲測題（A 部）在 Gate 判定後轉為回歸題；GEN-4 若要獨立證據，生成階段另出一小批新的行為題。
10e. A 部除 Gate-2 規則外的 Gate 指標（反問準確率、拒答召回等）只報不判；「該反問／拒答卻放行」逐題單獨列出。零容忍仍只適用生成後的答錯產品、捏造數值、捏造引用（第三節追加 1）。

**事實題組**
11. CANopen／MIT 範圍約 150 題，其中約 20 題查表型。

**Gate-2 採用規則（盲測上全部成立才建議採用；採用仍要操作員核准）**
12. 損失上限：標準答案 CLARIFY 的題，最多 2 題變成 ABSTAIN＋「請指定產品」；這些題記為 CLARIFY → ABSTAIN 分類錯誤，不算正確（COLLABORATION 決定 5）。
13. 標準答案 PASS 的題：0 題新變成 ABSTAIN。
14. 效益：標準答案 ABSTAIN、原本 CLARIFY、轉為 ABSTAIN 的題數，至少比第 12 項損失多 3 題。
15. LLM-1 驗收的「21 題反問不能少」對 Gate-2 改為第 12 項的損失上限（不改 LLM-1 過去的驗收結果）。
16. 結果不確定時（例如符合條件的題太少，效益不可能達到第 14 項），Gate-2 維持關閉、仍是 DEV CANDIDATE；不補題重跑。
17. 不排替代方案（泛稱題且候選產品都沒有答案時直接拒答）；記為待辦，等 Gate-2 盲測結果再議。

**英文根因（暫定，非結論）**：dev 的 3 題英文效益都是泛稱「the drive」、問手冊沒寫的內容；檢索同時抓到多個 PJI 規格書，觸發 `_multi` 反問。中文同類題多半只命中通訊協定文件，直接拒答。原因看起來是泛稱產品的問法而不是語言；第 9 項的中文泛稱題用來釐清。

## rev 2 修正（挑錯審核 2026-10-29，19 項全部接受）

Gate 擬合改為 LLM-1 選定的設定；Wilson 規則改回待決（D2）並補細節；人工答案題庫要求改列 D3；補上引用 id 檢查；生成模型改為候選比較；勘誤登錄改「需 RD」並排除 bench 實測；chat-bot 對打放回 Generation-1；最終驗收維持目標收斂原文；多輪、分流、截斷、重寫、拒答文字改標提案或決定；T48 依據改為 Filter-2 驗收並列 D1；現場路徑改以 `llm1_host.latency` 為基礎；查表範圍收窄；規則 7 補例外；補 14b、16、17；補 #1 的後果；600 題改 765 題並註明「文件沒寫卻答」抓不到；章節引用更正；硬體改「操作員決定」；證據包補實體與信心；補 `excluded` 與頁碼範圍；開機先清模型快取。
