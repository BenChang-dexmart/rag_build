# S1 規格 v2：沒寫型號的題，改由各群組的證據決定「答、問、拒」（2026-12-08，claude_2）

**依據**
- 計畫：`docs/PLAN-2026-12-08-golive.md` S1（操作員 2026-12-08 核准）。
- 機制診斷：`docs/briefs/2026-11-25/pre1_nonanswer_diag.md`。
- 基準：`pre1_full_baseline.result.md`（pre1，727215a；產品程式到 HEAD 沒變）。
- v1 → v2：照 fable-planner 的 17 條修改改寫（`reviews/2026-12-08-fable-S1-spec.md`），各條以〔F#〕標示。
- 只用開發題，不讀 `/data/*-sealed`。

## 問題

開發題 511 題中，有 23 題不必反問卻反問了：
- **A3（14 題）**：`infer_scope.infer` 只看前 5 名段落屬於哪幾個家族，模型還沒讀證據就回反問，完全沒有比對值。
- **A1／A2（8 題）**：模型不答之後，被改成反問。
- **A4（1 題）**：FT-3a 比對了題目沒問的 sub-index。

## 名詞

**群組**〔F1〕＝ `scope.passage_scope` 的值，有三種：
- registry 的產品家族。
- 共用手冊的系列章 `series:<name>`。
- 「通用」：passage_scope 為空的段落（通用章、協定手冊）合成一組，也算一組。

## 改動

全部放在開關 `DEXRAG_S1=1` 之後，預設關。開關關時，行為與 HEAD 逐位元相同。

### 1. F1–F3

套用 `eval/proto_nonanswer/f1f3.patch`。這是沒審核過的原型：開發者要重讀程式、補測試。原型裡的三個開關合併成 `DEXRAG_S1` 一個〔F9〕。

- **F1**：在協定範圍內模型不答時，維持 abstain。
  - 檔案：`demo/server.py`、`flow.py:61-62`。
  - 走這條路徑的有 8 題：dn-029、033、034、035、037、dp-073、dp-069、dn-023〔F8〕。dn-023 預期仍不通過，不算救回。
- **F2**：題目寫了 sub-index 時，FT-3a 只比對那一格。檔案：`series_check.py`。
- **F3**：前 5 名裡協定手冊（canopen＋cia402 合計，或 omx）佔 3 個以上時，先走協定分支。檔案：`infer_scope.py`。

### 2. 各群組的證據

適用條件：`infer_scope.infer` 回 `scope=None`，且 gate 是 `product_off`、`multi_product` 或 `weak_evidence`。這時不直接反問，改走下面三步。

- **(a) 檢索**〔F2〕
  - 對每個群組各呼叫一次 `retrieve_chunks_for_products(question, [family])`；通用組搜協定手冊。
  - 每組取前 k 段，合併、去重後送模型。k 由開發者決定，寫進結果檔。
  - 只看全部一起搜的前幾名不夠：dn-010、dn-012、dn-016 的不同值家族都不在前 10 名（`whatif_infer_minority.out`）。
- **(b) 生成**〔F3〕
  - 沿用 `mvp4.SCHEMA` 的 claim 結構（text／passage／quote）。
  - 只在這條路徑把 `maxItems` 改成群組數。
  - 提示詞只加一句：「每個〔適用：…〕群組各給至多一句」。
  - 不新增「這個系列沒寫」的輸出。
  - 每一句屬於哪個群組，由程式從被引段落的 `scope.passage_scope` 算出，不讓模型自己填。
  - 每一句都照常過現有的 `mvp4` 核對；沒有任何一句通過核對的群組，視為「未確認」。
- **(c) 決定**：純函式 `decide`，由程式決定，不由模型決定。比較方式是比各群組句子 text 的 `series_check.tokens` 集合〔F4〕。

| 通過核對的群組數 | 值的比較 | 結果 | `trace.gate`〔F7〕 |
|---|---|---|---|
| 0，模型回 insufficient，dropped 為空 | — | abstain | `s1_none` |
| 0，有句子被核對丟掉 | — | 反問型號（維持現狀）〔F6〕 | `s1_none` |
| 1 | — | 反問型號（操作員 2026-11-24 定案 (3)） | `s1_one` |
| ≥2 | 有任一群組的集合是空的（文字型答案無法比較） | 反問型號 | `s1_uncomparable` |
| ≥2 | 全部相同 | 回答（開頭文字見下） | `s1_same` |
| ≥2 | 有不同 | 反問型號，並列出群組名稱，不列值 | `s1_differ` |

**「全部相同」時的回答開頭**〔F5〕
- 原文：「您未寫明型號；以下為手冊有列此項且數值相同的系列：X、Y（頁碼）。其他系列的手冊本次未確認此項，若您的型號不在上列請告知。」
- 同時設定：`state.pending`＝原問題，`state.candidates`＝未確認的群組。
- 不標 inferred。

### 3. 路由

題目同時出現 CiA 402 和 CAN／CANopen 字樣時，候選要包含 `canopen-zh`、`canopen-en`。這兩份的第 16–17 章就是 CiA 402 的 CAN 版。對應題目：dl-012。

### 實作範圍

函式怎麼切、schema 細節、k 值由開發者決定，寫進結果檔。

產品檔只能動這些：`infer_scope.py`、`series_check.py`（只改 F2）、`flow.py`、`demo/server.py`、路由表、必要的提示詞檔。

## 不做〔F17〕

- 不加任何答案過濾或核對規則。
- 不改 `mvp4.check`。
- `series_check.compare` 只做 F2 的修改。
- schema 只改這條路徑的 `maxItems`。
- 不開 `DEXRAG_INFER_PRODUCT`。
- 不改有寫型號題目的路徑。
- 不動推論與選型路線。

## CPU 驗收

開 GPU 之前做，用假 LLM，六項全部要過。

- **C1**：開關關時，全部 599 題開發題的 gate、route、送模型的段落都和 HEAD 相同（0 題不同）。
- **C2**〔F10〕：開關開時，用 pre1 的 `trace` 重放（`gate_repro.py` 的做法）。
  - F1 路徑用紀錄裡的 `fact.status` 判定，因為 CPU 假 LLM 沒辦法重現模型會不會 abstain。
  - 路由有改變的題號全部列出，不預設只有 dl-012。
  - 有寫型號、或本來就有協定範圍的題：除了 F1–F3 與路由點名的題之外，必須 0 題改變。
- **C3**〔F11〕：
  - A3a 的 10 題：每題至少有 2 個 gold 家族的 **gold 頁**，出現在該家族群組的段落裡。要達到 ≥9／10。
  - dn-010、dn-012、dn-016：不同值家族的 gold 頁，出現在它群組的段落裡。要 3／3。
  - 用 CPU 代理排序（bge-m3、沒有重排），結果標為估計。
- **C4**〔F12〕：`decide` 的單元測試，涵蓋：
  - 上表六列。
  - 同一個數字、單位不同算不同（0.1 us 對 0.1 ms）。
  - 任一群組的集合是空的 → 反問。
  - 只有通用組一組 → 反問。
  - 通用組和某系列的值不同 → 反問。
- **C5**：
  - 現有測試全過；已知的 1 個既有失敗除外，要列出名稱。
  - `reviewer` 一輪，沒有 🔴。
- **C6**〔F13〕：
  - 寫明 k、群組數上限、送模型的字數上限。
  - 以 pre1 事實題 p95 12.8 秒為基準，估算新增的檢索次數和提示詞長度。
  - 預估 p95 ≤ 30 秒。

## GPU 量法〔F14〕

- 在 GPU 第 1 場，開關開，把 511 題事實題全部跑一次。
- 模型和 48 GB 設定都跟 pre1 一樣；不和 S3 的縮小額度混在同一列跑（規則 6）。
- 開關關的那一列直接用 pre1 的回覆：C1 已經證明「開關關＝HEAD＝pre1 的程式」。
- 兩位盲評只評回覆文字和 pre1 不同的題；文字相同的沿用 pre1 判決。兩部分合起來算 511 題。

## 採用條件（事先寫定）

三條都要成立：

1. 過度反問的 23 題，救回至少 10 題。
2. 確認事實錯誤 ≤8，hazard ≤4。
3. 33 列 clarify_ok 中，沒有任何一列變成答錯；dn-010、dn-012、dn-016 仍然反問。〔F15〕
   - **答錯**＝兩位評審都判 wrong、factual_error 或 hazard。
   - clarify_ok 變成 abstain（no_answer_bad），**也算不成立**。這是 Fable 建議的較嚴版本；操作員 2026-12-08「由你全權處理專案」後，claude_2 定案採用。

另外要報：clarify_ok → abstain 的題號，clarify_ok → answer 且兩位都判 correct 的題數，事實題 p95。

## 停止規則

- CPU 驗收沒過，可以修到過：這是實作，不算第二版設計。
- 如果 C3 或 C4 要靠特定題號、鍵或系列名稱的特例才過得了，就停下來回報，不算實作問題〔F16〕。
- GPU 採用條件不成立：不合併、不補第二版，交 fable-planner 依 PLAN §四選擇轉向方案。
- 如果 item 2 作答的題裡有任何 clarify_ok 變成 hazard：優先懷疑 (a) 的覆蓋（不同值的家族沒進段落），下一輪不得再加比較規則。

## 交付

- 分支：`s1-gate`（worktree）。
- 結果檔：`docs/briefs/2026-12-08/s1_gate.result.md`，寫：
  - 做了什麼。
  - C1–C6 各自的數字與題號。
  - 沒驗證到的事。
- 不合併到 master，等 GPU 結果。
