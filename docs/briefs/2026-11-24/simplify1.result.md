# Simplify-1 結果（Opus 開發者，2026-11-24，台灣時間）

規格：`docs/briefs/2026-11-24/spec_simplify1.md`（Fable，2bfecb3；第 4、6 節於 65dca55 由 Fable 修訂，見 `reviews/2026-11-24-fable-Simplify1-cpu2.md`）。本檔只含 CPU／假 LLM 的量測（S1–S4、CPU-1、CPU-2、CPU-2b）。CPU-3 已用 GPU 第 1 場 trace 重放（見下），**一條不成立**。沒有開 GPU、沒有碰 `/data/tmp/dx/gpu1` 與 GPU 主機。

修正輪（2026-11-24 下午）：依 Fable 裁決，`mvp4.exact` 加預設不作用的 `keep` 參數，S2 的 Lookup 列過濾移到取前 3 列之前；CPU-2 重跑九條全過；新增 CPU-2b；附加檢查移進 `compare.py`；更正 `L02443` 的章節。

## 退回 S3（Fable 2026-11-24，`reviews/2026-11-24-fable-Simplify1-cpu3.md`）— 現在的狀態

CPU-3 的 dev_proto CLARIFY 規則量到 4／5，依規格第 6 節不採用第一名規則。這一輪：
- **恢復**：`infer_scope.py` 原樣取回 503806f 版本（含預設關閉的 `DEXRAG_INFER_PRODUCT` 開關）；`demo/server.py` `_ask_fact` 空 route 的分支與 503806f 逐字相同（`trace` 沒有 `top` 欄位）；`test_answer1.py` 的 A3、A4 測試恢復為 503806f 原文。
- **保留**：S1 範圍函式（`scope.passage_scope`／`named`／`in_scope`、`PROTOCOL_FAMILIES` 唯一定義）、S2（點名產品路徑的過濾，含產品＋CANopen 漏洞修補）、`mvp4.exact` 的 `keep`，以及它們的測試與性質測試。
- **刪除**：`scope.unnamed`、`scope.lead`、`scope.LABEL`（只有 S3 使用，退回後是死碼；`GROUPS`／`_group` 仍被 `eval/simplify1` 腳本使用，保留）。
- **因此下方「做了什麼」中的 S3、A3 新測試、`trace.top` 已不在程式裡**；以下各段保留為紀錄。

退回後的量測（CPU，代理排序、無重排、假 LLM；`eval/simplify1/revert.json`、`revert2b.json`、`revert.out`，由 `compare.py --revert` 計算）：

| 條件 | 量測值 | 結果 |
|---|---|---|
| CPU-1（`DEXRAG_MVP=3 python3 -m pytest test_mvp4 test_reason1 test_flow test_answer1 demo/test_demo test_truth_check`） | 230 過、1 失敗（既有 `test_ask_dev_pass_question_matches_run12`）、1 略過 | PASS |
| 沒點名的 60 題：gate、route、段落逐題等於 `before.json`（HEAD 2bfecb3） | 不同 0／60 | PASS |
| 點名的 168 題：逐題等於修正輪 `after.json` | 不同 0／168 | PASS |
| CPU-2b：route 不同時含產品與 canopen 的 129 題，gate、route、段落逐題等於 `before2b.json` | 不同 0／129 | PASS |
| 第 5 節性質測試 | `ScopeProperty` 2 項通過（含在 CPU-1） | PASS |

沒有開 GPU。第 2 場依 Fable 裁決的三種情況等評審結果決定。

## 做了什麼（第一輪與修正輪，紀錄）

- **S1 新檔 `scope.py`**：`PROTOCOL_FAMILIES`（唯一定義處）、`passage_scope`、`named`、`in_scope`、`unnamed`、`lead`。系列與 family 的對應只從 registry `canopen.product_chapters` 讀（見下方 M0X／OMSX）；系列名比對用與舊 `_product_chapters` 相同的 regex（大小寫相符、前後不接英數）。
- **S2 `demo/server.py` `retrieve_chunks`**：route 含產品時一律走過濾路徑：重排後的 `mvp3_gpu.N` 筆先過 `scope.in_scope` 再取 10；Lookup 列以 `mvp4.exact(..., keep)` 在取前 3 列之前過濾（修正輪），範圍外的列不佔名額。route 同時有 canopen 也照樣過濾（補漏洞）。只寫協定時維持 `ix.search(question, 10)`、不過濾。空 route 仍回傳空。
- **`mvp4.exact`（修正輪，Fable 2026-11-24 允許）**：加 `keep=None`（row id → bool），在「頁已在段落內」排除時一併套用，再排序、取 3 列。不傳參數時結果與之前相同（測試 `test_lookup_rows_left_out_take_no_place` 斷言）；只有 S2 傳入。`mvp4.check`、`mvp4.answer`、提示詞沒改。
- **S3 `demo/server.py` `_ask_fact`**：空 route 時呼叫 `scope.unnamed`，gate 只剩 `no_hits`、`top_product`、`generic`；`trace` 加 `top`（`{chunk_id, scope}`，點名路徑為 `None`）。
- **`reason.py`**：`_NON_PRODUCT_FAMILIES = scope.PROTOCOL_FAMILIES`；程式沒有其他修改。經 `retrieve_chunks` 取得的段落會跟著 S2 變（規格第 4 節 65dca55 修訂後的寫法）。
- **S4 測試 `test_answer1.py`**：A3 閘門測試改成新的三種結果（產品第一筆反問且不呼叫模型、通用第一筆只送協定段落、推論說明句取自被引用手冊、兩個協定群組不混、系列章節只在題目寫系列名時使用、Lookup 列不當第一筆、0 句改反問、`no_hits`、`DEXRAG_INFER_PRODUCT=1` 已無作用）；批 1 章節測試改用 `scope`，新增「產品＋CANopen 題仍濾掉別系列章節與 Lookup 列」「只寫協定不過濾」「協定 family 只定義一處」；新增 `ScopeProperty`（第 5 節第 5 點，跑全部 chunk 與全部 Lookup 列）。
- **`eval/simplify1/probe.py`**：多輸出 `top` 與 `chunk_ids`；新增 `eval/simplify1/compare.py` 逐條計算 CPU-2 規則、三項附加檢查（修正輪移入，reviewer 🟢）與 CPU-2b（`--cpu2b`）。

## 刪除

- `infer_scope.py` 整檔（投票、`MERGED`、六種 gate、`lead` 的產品推論分支）。
- 環境開關 `DEXRAG_INFER_PRODUCT` 與它的測試（`ON`、`test_product_inference_is_off_by_default…`、`test_one_product_answers…` 等）。
- `demo/server.py`：`shared_passage_ok`、`_product_chapters`、`PROTOCOL_FAMILIES`、`search == route` 分支。
- 依規格保留：`reason._products_from_passages`、`_passages_for_products`。

## M0X／OMSX（待操作員確認，第 9 節第 1 點）

只有一個資料項：`corpus_v3/product_registry.json` 的 `canopen.product_chapters`（`M0X: []`、`OMSX: ["oms1"]`），程式不寫系列名。目前效果：M0X 章節的範圍只有 `series:M0X`，只在題目寫「M0X」時使用；OMSX 章節對 `oms1`、`series:OMSX` 有效，OMS2 題目不用。工程部確認後只要改這一項（例：`"M0X": ["m1"]`、`"OMSX": ["oms1", "oms2"]`），性質測試會跟著 registry 重算。registry 這次沒改。

## 規格不明確處的解讀（照字面最接近的讀法）

1. **「第一筆」**：規格寫「`_retrieval_hit` 為真的第一個段落」，但 `_retrieve_routed_chunks` 用擴寬後的 id（`a+b`）比對 `hit_meta`，第一名若被擴寬會標成 False，字面實作會跳到第二名。改用「第一個不是 `L` 開頭的段落」：Lookup 列排在前、twins 排在後，所以這就是重排後第一筆，也與 CPU-3 的定義（`trace.searched` 裡第一個不是 `L` 的 id）相同。`_retrieval_hit` 本身沒改（`reason.py` 依賴它）。
2. **`unnamed` 的 `named`**：用 `named(question, [])`，所以題目寫出系列名（M0X、OMSX 都不是 registry alias，會走沒點名路徑）時該系列章節可用，否則不可用。
3. **`generic` 的 `route`**：設為交給模型的段落的 family（依群組順序，例如 `["canopen", "cia402"]`）；`state.candidates` 與推論說明句用被引用文件的 family（沒有引用時退回段落 family）。
4. **Lookup 列的範圍**：同手冊同頁 chunk 範圍的聯集；測試確認每一列的頁面都有 chunk。

## 第 6 節通過規則（量測值）

### CPU-1 測試（`DEXRAG_MVP=3 python3 -m pytest test_mvp4 test_reason1 test_flow test_answer1 demo/test_demo test_truth_check`）

| | 通過 | 失敗 | 略過 |
|---|---|---|---|
| 修改前（2bfecb3） | 224 | 1 | 1 |
| 修改後（d4447b2） | 229 | 1 | 1 |
| 修正輪 | 230 | 1 | 1 |

唯一失敗仍是既有的 `test_ask_dev_pass_question_matches_run12`，修改前後的斷言訊息逐字相同。→ **PASS**。test_answer1 由 27 項變 33 項：A3 刪舊測試 9 項、新增 9 項、改寫 2 項；批 1 章節測試改寫 1 項、新增 4 項（含修正輪的 `test_lookup_rows_left_out_take_no_place`：用 mvp3-019 的題目確認範圍外的列不佔名額、且舊的「先取 3 列再過濾」確實會少列）；新增性質測試 2 項；A4 改寫 2 項。

### CPU-2 閘門探測（代理排序：BM25＋bge-m3 dense、無重排、假 LLM；HEAD 2bfecb3 快照 vs 修正輪；dev150＋dev_proto 228 題）

比較基準：HEAD 與 503806f 的引擎程式相同（兩者之間只改了 `eval/flow1/test_job.py`）。原始輸出 `eval/simplify1/before.json`、`after.json`，規則計算 `eval/simplify1/compare.out`。

| 規則 | 量測值 | 結果 |
|---|---|---|
| 點名題 route 逐題相同 | 168／168 | PASS |
| 點名題段落只允許「產品＋協定題少掉別系列章節」 | 變動 5 題全部合規（mvp3-019、mvp3-020、dp-011、dp-012、dp-049）：少掉的都是別系列章節或別系列 Lookup 列，補進的都在範圍內（「補進」的讀法見 Fable 裁決，請 reviewer 表示意見） | PASS（d4447b2 時 FAIL） |
| dev150 PASS 答案頁在段落內 ≥115／120，逐題不退步 | 115→115，退步 0 | PASS |
| dev_proto 點名題逐題不退步 | 30 題，退步 0 | PASS |
| dev_proto CLARIFY 5／5 是 `top_product` | 5／5（批 1 是 0／5，都送模型） | PASS |
| dev150 CLARIFY ≥13／14 是 `top_product`，其餘列出 | 13／14；mvp3-264 是 `generic`（第一筆是 canopen-en 17.11 TwinCAT3 章節，通用） | PASS |
| dev_proto 沒點名正例 38 題：送模型且答案頁在段落內 ≥34（≤32 停下） | 34→34，少掉 0、新增 0；dp-048（第一筆 BVP OD 章節）與 dp-050（第一筆 ev 手冊）改為 `top_product`，兩題批 1 時答案頁本來就不在段落內 | PASS |
| ABSTAIN 題拒答詞出現在段落裡 | 0（之前 0） | PASS |
| 第 5 節性質測試 | `ScopeProperty` 2 項通過（全部 chunk＋全部 Lookup 列 × registry 全部產品 family） | PASS |

**附加檢查（不是通過規則，`compare.py` 計算）**：對修正輪輸出逐段核對最終段落（含 Lookup 列與 twins）：點名產品的題目範圍外段落 0；`generic` 題跨群組或範圍外 0；沒點名的 60 題檢索前十名與 HEAD 逐題相同（0／60 不同），即只改閘門、不改檢索。

**mvp3-019 原本 FAIL 的原因與修正**（「CANopen 文件裡 BVP 的 3001h:01h…」，route `bvp`＋`canopen`）：d4447b2 時別系列章節（DEV、M0X、OMSX OD）都濾掉了，但在範圍內的 Lookup 列 `L00139`（bvp-com-en 第 20 頁，`L00398` 的英文版）也不見。機制：`mvp4.exact` 先排除「頁已在段落內」的列、取前 3 列，S2 之後才過濾；DEV OD 章節段落被濾掉後，canopen-zh 第 48 頁（DEV OD 章節）上的 `L02443` 不再被排除，佔走第 3 個名額再被濾掉。（更正：前一版寫成 OMSX 頁，實為 DEV OD 章節，Fable 指出。）修正輪把過濾移到取 3 列之前後，mvp3-019 保有 `L00139`，前後只差別系列章節；mvp3-020 少掉 DEV 列 `L02461`、補進 BVP 範圍內的 `L00617`。

### CPU-2b 推論路線相關題組（Fable 2026-11-24 新增；同一探測、HEAD 2bfecb3 vs 修正輪；ai_dev 48、dev_g3 30、dev_g4 30、dev_g5 21 題）

規則：route 沒有同時含產品和 canopen 的題目，段落逐題相同；任何一題不同就停下。輸出 `eval/simplify1/before2b.json`、`after2b.json`，計算 `eval/simplify1/compare2b.out`。查詢向量先用 CPU bge-m3 編碼（`eval/batch1/gate_probe.py encode`，129 題）。

| 題組 | 題數 | 產品＋canopen 題 | 其他題段落不同 |
|---|---|---|---|
| ai_dev | 48 | 0 | 0 |
| dev_g3 | 30 | 0 | 0 |
| dev_g4 | 30 | 0 | 0 |
| dev_g5 | 21 | 0 | 0 |

→ **PASS**：129 題段落與 route 逐題相同（點名的 118 題、沒點名的 11 題都是）。另外列出（不是規則）：沒點名的 11 題只有 gate 名稱照規格第 3 節改變（`product_off`／`multi_product`／`weak_evidence` → `top_product`：rd-032、rd-033、rd-034、rd-042、rd-044、g3d-011、g3d-020、g5d-018～021），前後都是反問、都沒送模型。這只量到題目本身的 route；推論路線用模型子查詢再檢索的那一段，CPU 上量不到（Fable 裁決已註明）。

### CPU-3 真實排序重放（GPU 第 1 場 trace，有重排；commit 8f3343a＝批 1＋批 2；只用開發題）

做法：`eval/simplify1/replay3.py` 讀 `gpu_job/gpu1/dev/out/matrix.jsonl` 與 `gpu_job/gpu1/dev_proto/out/matrix.jsonl` 的 `fact.trace.searched`，取第一個不是 `L` 開頭的 id 當第一筆，用 `scope.in_scope(第一筆, scope.named(題目, []))` 重算新閘門；不呼叫模型。輸出 `eval/simplify1/replay3.json`、`replay3.out`。沒點名的題目每題都有 `searched`（0 缺）。沒讀任何 `/data/*-sealed`。

| 規則 | 量測值 | 結果 |
|---|---|---|
| dev150 CLARIFY 14／14 反問 | 14／14（第一筆都是產品手冊或別系列章節） | PASS |
| dev_proto CLARIFY 5／5 反問 | 4／5：**dp-078 會送模型**（第一筆 `canopen-zh:…:s077:c004`，第 16 章「Dexmart PDO Mapping」第 96–97 頁，通用章節，範圍空集合） | **FAIL** |
| dev_proto 沒點名正例：通過新閘門 ≥ 批 1 同場取得範圍 − 2 | 38 題中 37 通過新閘門；批 1 取得範圍 37 → 37 ≥ 35 | PASS |
| 批 1 那場評為正確、卻被新閘門擋下 ≤2 | dev_proto 評審還沒出，用上界：批 1 取得範圍又被新閘門擋下的 0 題 → 必然 ≤2 | PASS（上界） |

**依規格第 6 節：CPU-3 有一條不成立 → 不採用第一名規則（S3 退回批 1 的閘門），只留 S2 的漏洞修補，回報規劃者。** 本輪照協調者指示停在這裡，程式沒有改；退回 S3 要等規劃者決定。

dp-078 的情況：題目「09-26 設 1 的時候，RPDO2（1601h）預設映射的第一項是什麼？」，答案依產品不同（DEV 與 OMSX 不同）。真實排序的第一筆是共用手冊的通用章節「16 Dexmart PDO Mapping」，所以第一名規則判為通用；後面第 3、4、6 筆才是 DEV OD、OMSX OD 章節。CPU-2 的代理排序（無重排）第一筆是產品章節，所以那裡判 `top_product`。第一名規則在真實排序下對「通用章節也印了值、但值依產品不同」的題目會失效。

**協調者指定的 10 題（run 1 → Simplify-1 的閘門，真實排序）**：

| 題 | 應為 | 題目 route | run 1 閘門／狀態 | Simplify-1 新閘門 | 第一筆範圍 |
|---|---|---|---|---|---|
| dp-074 | CLARIFY | 空 | protocol／answer | `top_product`（反問） | DEV OD 章節 |
| dp-075 | CLARIFY | 空 | protocol／answer | `top_product`（反問） | DEV OD 章節 |
| dp-076 | CLARIFY | 空 | protocol／answer | `top_product`（反問） | OMSX OD 章節（oms1） |
| dp-077 | CLARIFY | 空 | protocol／answer | `top_product`（反問） | BVP OD 章節 |
| dp-078 | CLARIFY | 空 | protocol／answer | **`generic`（送模型）** | 通用（第 16 章） |
| dp-069 | ABSTAIN | `canopen` | 點名／clarify | 不適用：只寫協定，路徑與段落和 run 1 相同 | — |
| dp-070 | ABSTAIN | 空 | multi_product／clarify | `top_product`（反問） | bvp 手冊 |
| dp-071 | ABSTAIN | 空 | protocol／clarify | `generic`（送模型；只給 CANopen／CiA 402 通用段落） | 通用（CIA402 章） |
| dp-072 | ABSTAIN | `canopen` | 點名／answer | 不適用：只寫協定，S2 不過濾，段落和 run 1 相同，所以仍會作答 | — |
| dp-073 | ABSTAIN | 空 | protocol／clarify | `top_product`（反問） | bvp 手冊 |

說明：dp-074–077 從作答改為反問；dp-078 仍送模型。dp-071 送模型的段落會變（產品章節拿掉），模型 0 句時仍是反問，真實回覆要等 GPU。dp-069、dp-072 只寫協定名稱，Simplify-1 不改這條路徑（規格第 7 節的已知限制），所以 dp-072 仍會作答。dp-070／071／073 是 ABSTAIN 題，新閘門不會讓它們變成「手冊沒寫」的拒答。

## 沒做／已知限制

- CPU-3 已做，一條 FAIL（dp-078）；依規格不採用第一名規則，等規劃者決定。GPU 第 2 場依協調者指示在 CPU-3 通過前不跑。
- **推論路線**：`reason.py` 有 4 處呼叫 `retrieve_chunks`，S2 的過濾也作用在這些呼叫上；規格第 4 節已由 Fable 修訂為「程式不改，段落跟著 S2 變」。CPU-2b 量到題目本身的 route 沒有變化；模型子查詢那一段要等 GPU 第 2 場。
- 第 7 節的限制都照舊：只寫協定的題目仍可引用任一系列章節；推論路線（`reason.ask_live`）的產品推論沒動。
- CPU-2 是代理排序（無重排），不是主機排序。
- 沒有用到 Gate-2 的題號、頁碼或詞表；沒有讀封存題。

## 改動路徑

`scope.py`（新）、`infer_scope.py`（刪）、`demo/server.py`、`reason.py`、`test_answer1.py`、`eval/simplify1/probe.py`、`eval/simplify1/compare.py`（新）、`eval/simplify1/before.json`、`after.json`、`compare.out`、本檔、`docs/TASKS.md`；修正輪另有 `mvp4.py`、`eval/simplify1/before2b.json`、`after2b.json`、`compare2b.out`、`reviews/2026-11-24-Simplify1-code.md`。
