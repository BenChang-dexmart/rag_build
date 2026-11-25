# Pre1 分層歸因（layer report）— 2026-11-25

**這是機械計數，不是判定。** 每一題只看 pre1 的紀錄（`reply` + `fact.trace`）與題目檔的 gold (doc_id, page)，依固定順序歸到一個「卡在哪一層」的桶。對錯只看最後一節兩位評審的結果。

- 程式：`eval/flow1/layer_report.py`；測試：`eval/flow1/test_layer_report.py`（14 項，`python3 -m unittest eval/flow1/test_layer_report.py`）
- 輸出：`gpu_job/pre1/report/layer_report.json`（每題一筆）；markdown 摘要印在 stdout
- 資料：`gpu_job/pre1/out/<row>/matrix.jsonl`，9 個 row 共 599 題（commit `727215a`）。`index_mvp3/chunks.jsonl` 與 `index/lookup_v3.jsonl` 的 sha256 跟 pre1 provenance 一致，而且 727215a 之後沒有改過產品程式，所以直接沿用現在的產品函式（`retrieve.doc_products`、`demo/server.search_route`、`mvp4.passage`/`widen`）是有效的。

## 各桶的意思（依序判斷，取第一個成立的）

| 桶 | 意思 |
|---|---|
| no_gold | 題目沒有 gold 頁，例如 ABSTAIN 題，或整組沒有 gold 的 dev_unstated |
| route_miss | 路由（`fact.trace.route` 經 `search_route` 換成可搜文件）不含任何 gold 文件；route 為 `[]` 也算 |
| retrieval_miss | gold 文件可搜，但給模型的段落裡沒有 gold 頁 |
| not_cited | gold 頁在段落裡，狀態是 answer，但引用的都是別頁 |
| dropped_by_check | gold 頁在段落裡，沒有回答（abstain/clarify），trace 有檢查剔除的紀錄 |
| not_answered_other | 其餘沒回答的；answer 但沒有 claim（例如 business）也歸這裡 |
| cited_gold | answer，且引用到 gold 頁 |

## 各組計數

| set | n | no_gold | route_miss | retrieval_miss | not_cited | dropped_by_check | not_answered_other | cited_gold |
|---|---|---|---|---|---|---|---|---|
| dev150 | 150 | 16 | 14 | 1 | 22 | 1 | 1 | 95 |
| ai_dev | 48 | 11 | 3 | 1 | 11 | 0 | 3 | 19 |
| dev_g3 | 30 | 0 | 2 | 0 | 6 | 1 | 0 | 21 |
| dev_g4 | 30 | 0 | 1 | 0 | 7 | 0 | 0 | 22 |
| dev_g5 | 21 | 0 | 4 | 0 | 5 | 0 | 0 | 12 |
| dev_proto | 78 | 5 | 7 | 1 | 18 | 2 | 0 | 45 |
| dev_neg | 40 | 14 | 18 | 0 | 0 | 1 | 1 | 6 |
| dev_overlap | 30 | 0 | 0 | 1 | 5 | 0 | 0 | 24 |
| dev_table | 40 | 0 | 0 | 0 | 5 | 0 | 1 | 34 |
| dev_sel | 40 | 2 | 37 | 0 | 1 | 0 | 0 | 0 |
| dev_sibling | 42 | 0 | 1 | 0 | 2 | 0 | 0 | 39 |
| dev_unstated | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 |
| dev_layout | 30 | 0 | 1 | 0 | 3 | 2 | 0 | 24 |
| **合計** | 599 | 68 | 88 | 4 | 85 | 7 | 6 | 341 |

沒有 gold 的：dev_unstated 整組 20 題（只有 `near`，不是 gold），另有 48 題 gold 是空的（dev150 16、ai_dev 11、dev_proto 5、dev_neg 14、dev_sel 2）。

## 主要發現

1. **route_miss 88 題，幾乎都是 route `[]`（84 題）。** 這不等於 88 個路由錯誤：
   - 47 題最後走選型路徑（dev_sel 37、其他組 10）。選型用的是規格表，不經 fact 路由，所以 fact 路由本來就是空的。它們引用 gold 頁時，gold 頁不在 fact 段落裡，因此 sanity 計數列出的 11 題全是 ds-*。
   - 另有 27 題不是選型，但答案鍵本來就要求 CLARIFY（大多在 dev_neg），反問是對的。
   - 扣掉這兩類，真正值得看的是 14 題，答案鍵是 PASS 或推理題，fact 路由是空的或錯的（stdout 的 route_miss 分解列）：
     - route `[]`，infer_scope 回 `product_off`/`multi_product`/`series_differs`/`weak_evidence` 後反問：g3d-011、g3d-020、g4d-026、g5d-018～021、dp-042、dp-050、dn-022、dn-025、dn-026。其中 g5d 是 M1 手冊題，dp/g4d 是 CANopen 題，題目沒寫產品，infer 也沒選出範圍。
     - route `["cia402"]` 但 gold 在 canopen-zh/en：ds2-012、dl-012。只寫協定、沒寫產品時，`search_route` 不會加入共用的 CANopen 手冊。dl-012 兩位評審都判 factual_error。
   - 依 trace gate：product_off 43、multi_product 22、series_differs 13、weak_evidence 6、其他 4。
2. **retrieval_miss 只有 4 題**（mvp3-013、rd-018、dp-019、do-006），每題都是 gold 文件的別頁有進段落、gold 頁本身沒進。其中只有 do-006 兩位評審都判 wrong（J2 另標 factual_error）。
3. **not_cited 85 題裡，83 題兩位評審都判通過。** 依引用的頁分成四類（stdout 的「not_cited by what is cited」）：
   - 31 題引用同一本手冊的另一語言版（依 doc_id 的 -zh/-en 字尾判斷，屬於推測），31 題都通過。
   - 26 題引用 gold 文件的別頁，24 題通過。
   - 27 題引用其他手冊，27 題都通過。
   - 1 題同時引用 gold 文件別頁與其他手冊。
   
   前兩類多半是 gold 清單缺了同內容的頁；第三類（引用其他手冊）的原因這裡沒有驗證。未通過的 2 題：dp-053（兩位評審都判 wrong）、dp-063（兩位評審都判 factual_error）。
4. **dropped_by_check 7 題全部被評審判為 no_answer_bad**（mvp3-098、g3d-022、dp-026、dp-062、dn-008、dl-003、dl-007）。剔除原因：`numbers not in quote` 8 次、`quote is a heading` 2 次、`quote not in passage` 1 次。gold 已在段落裡，是檢查把答案擋掉。
5. 全部剔除原因（所有題）：numbers not in quote 19、unsafe advice wording 17、quote not in passage 16、quote does not entail whole claim 14、其他各 ≤5。

## 分層 × 評審（judge/ + judge_full/ 全部 10 個檔，599 題都有兩位評審）

| bucket | 兩位都通過 | 兩位都判 factual_error | 其他未通過 |
|---|---|---|---|
| no_gold | 56 | 2 | 10 |
| route_miss | 52 | 1 | 35 |
| retrieval_miss | 3 | 0 | 1 |
| not_cited | 83 | 1 | 1 |
| dropped_by_check | 0 | 0 | 7 |
| not_answered_other | 4 | 0 | 2 |
| cited_gold | 335 | 4 | 2 |

通過的標籤為 correct、partial、no_answer_ok、clarify_ok。先看 factual_error：兩位都標 factual_error 的題算「兩位都判 factual_error」，即使標籤是通過的標籤。例如 dp-063 兩位都標 partial，但兩位也都標了 factual_error，所以算在 factual_error 欄。同一題在 judge/ 與 judge_full/ 都出現時，以 judge_full/ 為準。

## 方法限制

- gold 清單可能不完整：只算列出的頁，沒列出的 twin、其他語言版、同內容的別頁都算「別頁」（見發現 3）。dev_overlap 的 `gold_twins` 不算 gold，另外記在 `twin_*` 欄位（本次沒有落在 miss 桶的 twin 題）。
- 段落只能從 trace 重建。trace 遇到 widen 合併的 `a+b` 段落只記 a 的 id，所以對每個 id 重新套用 `mvp4.widen` 規則；這可能把 twin 或 exact 段落的下一個 chunk 多算進來（會高估候選，不會低估）。重建只改變了 dp-024 一題的歸桶，已確認它引用的那句確實在被合併進來的 `s077:c001`（p93–94）內文中。推理步驟另外加上 `reply.evidence.retrieved` 的頁。
- 選型（selection）、business、handoff 這幾條路徑不使用 fact 路由，但仍依 fact 路由歸桶；請看 stdout 的「path x bucket」表。
- route_miss 只在文件層判斷，不判斷 `scope.in_scope` 的系列章節過濾；那一層的影響會算在 retrieval_miss。
- 這是純紀錄計數，沒有重跑任何模型。評審欄位只是 join 既有的評審檔：程式只以唯讀方式開啟，讀的是執行當下的內容，各檔筆數記在 `meta.judge_files`。
