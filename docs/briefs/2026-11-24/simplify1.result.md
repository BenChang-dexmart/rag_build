# Simplify-1 結果（Opus 開發者，2026-11-24，台灣時間）

規格：`docs/briefs/2026-11-24/spec_simplify1.md`（Fable，2bfecb3）。本檔只含 CPU／假 LLM 的量測（S1–S4、CPU-1、CPU-2）。**CPU-3 沒做**：`gpu_dev1.result.md` 與 GPU 第 1 場輸出還沒產出，等結果出來再重放。沒有開 GPU、沒有碰 `/data/tmp/dx/gpu1` 與 GPU 主機。

## 做了什麼

- **S1 新檔 `scope.py`**：`PROTOCOL_FAMILIES`（唯一定義處）、`passage_scope`、`named`、`in_scope`、`unnamed`、`lead`。系列與 family 的對應只從 registry `canopen.product_chapters` 讀（見下方 M0X／OMSX）；系列名比對用與舊 `_product_chapters` 相同的 regex（大小寫相符、前後不接英數）。
- **S2 `demo/server.py` `retrieve_chunks`**：route 含產品時一律走過濾路徑：重排後的 `mvp3_gpu.N` 筆先過 `scope.in_scope` 再取 10，`mvp4.exact` 回傳的 Lookup 列也過 `in_scope`。route 同時有 canopen 也照樣過濾（補漏洞）。只寫協定時維持 `ix.search(question, 10)`、不過濾。空 route 仍回傳空。
- **S3 `demo/server.py` `_ask_fact`**：空 route 時呼叫 `scope.unnamed`，gate 只剩 `no_hits`、`top_product`、`generic`；`trace` 加 `top`（`{chunk_id, scope}`，點名路徑為 `None`）。
- **`reason.py`**：`_NON_PRODUCT_FAMILIES = scope.PROTOCOL_FAMILIES`；推論路線的行為沒動。
- **S4 測試 `test_answer1.py`**：A3 閘門測試改成新的三種結果（產品第一筆反問且不呼叫模型、通用第一筆只送協定段落、推論說明句取自被引用手冊、兩個協定群組不混、系列章節只在題目寫系列名時使用、Lookup 列不當第一筆、0 句改反問、`no_hits`、`DEXRAG_INFER_PRODUCT=1` 已無作用）；批 1 章節測試改用 `scope`，新增「產品＋CANopen 題仍濾掉別系列章節與 Lookup 列」「只寫協定不過濾」「協定 family 只定義一處」；新增 `ScopeProperty`（第 5 節第 5 點，跑全部 chunk 與全部 Lookup 列）。
- **`eval/simplify1/probe.py`**：多輸出 `top` 與 `chunk_ids`；新增 `eval/simplify1/compare.py` 逐條計算 CPU-2 規則。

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
| 修改後 | 229 | 1 | 1 |

唯一失敗仍是既有的 `test_ask_dev_pass_question_matches_run12`，修改前後的斷言訊息逐字相同。→ **PASS**。test_answer1 由 27 項變 32 項：A3 刪舊測試 9 項、新增 9 項、改寫 2 項；批 1 章節測試改寫 1 項、新增 3 項；新增性質測試 2 項；A4 改寫 2 項。

### CPU-2 閘門探測（代理排序：BM25＋bge-m3 dense、無重排、假 LLM；HEAD 2bfecb3 快照 vs 修改後；dev150＋dev_proto 228 題）

比較基準：HEAD 與 503806f 的引擎程式相同（兩者之間只改了 `eval/flow1/test_job.py`）。原始輸出 `eval/simplify1/before.json`、`after.json`，規則計算 `eval/simplify1/compare.out`。

| 規則 | 量測值 | 結果 |
|---|---|---|
| 點名題 route 逐題相同 | 168／168 | PASS |
| 點名題段落只允許「產品＋協定題少掉別系列章節」 | 變動 5 題：4 題合規（mvp3-020、dp-011、dp-012、dp-049）；mvp3-019 另外少了一筆在範圍內的 Lookup 列 | **FAIL**（見下） |
| dev150 PASS 答案頁在段落內 ≥115／120，逐題不退步 | 115→115，退步 0 | PASS |
| dev_proto 點名題逐題不退步 | 30 題，退步 0 | PASS |
| dev_proto CLARIFY 5／5 是 `top_product` | 5／5（批 1 是 0／5，都送模型） | PASS |
| dev150 CLARIFY ≥13／14 是 `top_product`，其餘列出 | 13／14；mvp3-264 是 `generic`（第一筆是 canopen-en 17.11 TwinCAT3 章節，通用） | PASS |
| dev_proto 沒點名正例 38 題：送模型且答案頁在段落內 ≥34（≤32 停下） | 34→34，少掉 0、新增 0；dp-048（第一筆 BVP OD 章節）與 dp-050（第一筆 ev 手冊）改為 `top_product`，兩題批 1 時答案頁本來就不在段落內 | PASS |
| ABSTAIN 題拒答詞出現在段落裡 | 0（之前 0） | PASS |
| 第 5 節性質測試 | `ScopeProperty` 2 項通過（全部 chunk＋全部 Lookup 列 × registry 全部產品 family） | PASS |

**附加檢查（不是通過規則）**：對修改後輸出逐段核對最終段落（含 Lookup 列與 twins）：點名產品的題目沒有範圍外段落（0）；`generic` 題的段落都在同一協定群組且在範圍內（0 例外）；沒點名題的檢索前十名與 HEAD 逐題相同（0 題不同），即只改閘門、不改檢索。

**mvp3-019 的 FAIL 原因**（「CANopen 文件裡 BVP 的 3001h:01h…」，route `bvp`＋`canopen`）：別系列章節（DEV、M0X、OMSX OD）都如預期被濾掉；但 Lookup 列 `L00139`（bvp-com-en 第 20 頁，是段落中 `L00398` bvp-com-zh 第 20 頁的英文版）也不見了。機制：`mvp4.exact` 先把「頁面已在段落內」的列排除、再取前 3 列（`LOOKUP_MAX`），S2 之後才過濾。OMSX 章節段落被濾掉後，OMSX 頁上的 `L02443` 不再被排除，佔走第 3 個名額，再被 S2 濾掉，於是 `L00139` 沒有名額。答案頁仍在段落內（True→True）。照字面這是第二種段落變化，所以判 FAIL；要修得讓 `mvp4.exact` 在取前 3 列之前先過濾，但規格寫明這次不改 `mvp4.py`，所以沒有修，請規劃者決定。

### CPU-3 真實排序重放

**沒做**：GPU 第 1 場（`gpu_dev1`）的輸出還沒產出。等結果出來後，用 `trace.searched` 裡第一個不是 `L` 開頭的 id 重算新閘門，依第 6 節規則判定。

## 沒做／已知限制

- CPU-3（同上）、GPU 第 2 場（11/25 夜，不在這一輪）。
- **與規格不一致處（請審核與規劃者知悉）**：規格說 `reason.py` 推論路線的行為不變，但 `reason.py` 有 4 處呼叫 `retrieve_chunks`，S2 的過濾也作用在這些呼叫上（產品＋協定題與 Lookup 列），所以推論路線拿到的段落也會變；GPU 第 2 場的 flow1／mvp10 數字可能因此移動。這次沒有另外量。
- 第 7 節的限制都照舊：只寫協定的題目仍可引用任一系列章節；推論路線（`reason.ask_live`）的產品推論沒動。
- CPU-2 是代理排序（無重排），不是主機排序。
- 沒有用到 Gate-2 的題號、頁碼或詞表；沒有讀封存題。

## 改動路徑

`scope.py`（新）、`infer_scope.py`（刪）、`demo/server.py`、`reason.py`、`test_answer1.py`、`eval/simplify1/probe.py`、`eval/simplify1/compare.py`（新）、`eval/simplify1/before.json`、`after.json`、`compare.out`、本檔、`docs/TASKS.md`。
