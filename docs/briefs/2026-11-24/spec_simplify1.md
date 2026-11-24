# Simplify-1 規格：事實路徑的路由與回答閘門（fable-planner，2026-11-24 10:30 台灣時間）

依據：操作員 2026-11-24「那就把路由和閘門的規則簡化」「不要為了達標喂答案或是刻意修改標準」。
本文在 `gpu_dev1.result.md` 出來之前寫定；第 6 節的通過規則之後不改。門檻、通過規則、封存題用法都沒有動；Gate-3 進場條件沿用 `reviews/2026-11-24-fable-Gate2-next.md`。
設計沒有用 Gate-2 的題號、頁碼或詞表；Gate-2 只用到類別計數。

**修訂（Fable 2026-11-24，依 CPU-3 結果；見 `reviews/2026-11-24-fable-Simplify1-cpu3.md`）**：
- 第 3 節「都沒點名」的第一名規則（S3）撤回，恢復批 1 的閘門（`infer_scope.py`）。CPU-3 的 dev_proto CLARIFY 規則要 5／5，量到 4／5。S1 的範圍函式、S2 與 `mvp4.exact` 的 `keep` 留下。
- 第 6 節「GPU 第 2 場」的內容改由評審結果決定，三種情況寫在上述裁決檔；A、B 兩項規則與 Gate-3 進場條件不變。
- 新增只在情況二生效的 S3b（引用範圍核對）與它的 CPU 規則，定義在裁決檔。

## 1. 結論

1. 沒寫產品的題目，現在由「前五名各家族幾票」決定能不能回答，共六種結果（`product`、`protocol`、合併協定、`multi_product`、`weak_evidence`、`product_off`）加一個環境開關。這改成一條規則：**排第一的檢索段落屬於特定產品就反問，否則只把通用協定段落交給模型。**
2. 「段落屬於哪個產品」改由一個函式回答，三條路徑（寫了產品、只寫協定、都沒寫）共用。
3. 這次順便補一個已量到的產品混用漏洞：題目同時寫產品和 CANopen（或 SDO／PDO／NMT）時，批 1 的章節過濾會失效，別的系列的物件字典會進入段落。
4. 模型的工作不變：只回「有引文的句子」或「不足」。回答、反問、拒答都由程式依規則決定，模型不決定。提示詞、`mvp4.check`、`flow.py` 都不改。
5. 誠實的預期：這次簡化不會明顯提高回答率，批 1 已經拿走協定題那一大塊。它的作用是少掉會隨題目分佈失效的規則、補上兩個會講錯的缺口。「沒寫產品、答案在產品手冊」的題目仍然反問（Gate-2 這類約 2.5 %），所以事實題 95 % 仍不能靠這次達成。

## 2. 證據（都標明量測種類）

- **真實排序、無模型（`gpu_job/gate2/dev/out/matrix.jsonl` 的 `trace.searched`，commit 4219575）**：dev150 的 14 題 CLARIFY，排第一的段落 14／14 是產品手冊；14 題合計 140 個段落裡只有 1 個通用協定段落（排第 4）。
- **CPU 代理排序（BM25＋dense、無重排、假 LLM；規劃者臨時量測，CPU-2 要重現）**，沒寫產品的 60 題：

  | 題組 | 批 1 閘門 | 第一名規則 |
  |---|---|---|
  | dev_proto 正例 38 題：送模型且答案頁在段落內 | 34 | 34 |
  | dev_proto CLARIFY 5 題：被擋下 | 0／5 | 5／5 |
  | dev150 CLARIFY 14 題：被擋下 | 14／14 | 13／14（真實排序是 14／14） |

  改看前三名都要通用時，正例掉到 31；所以只看第一名。
- **真實模型的舊回覆（同一檔，279 則）**：9 則回答引用了共用 CANopen 手冊的產品章節，而題目沒寫該系列。8 則是只寫「CANopen」的題目，1 則是寫 BVP 卻引用 OMSX 章節（mvp3-020）。9 則都沒有被判錯：dev150 的 3 題 strict 通過，dev_g4 的 6 題是 correct 或 partial，該場確認事實錯誤 0。答案鍵把這些事實當成各系列共通。
- **為什麼不做「各系列章節內容是否一致」的自動核對**：拿這 9 則的引文逐字比對四個系列章節，只有 1 則四章都找得到；BVP 章節是英文寫法，同一事實字面不同。逐字比對會把正確回答擋掉，逐列比值需要新的比對器，這次不做（見第 7 節）。
- **漏洞（CPU 代理）**：`shared_passage_ok` 在 `canopen` 也在 route 裡時直接放行。dev150＋dev_proto 有 6 題同時寫產品和 CANopen 類名稱，其中 5 題的段落含別的系列章節（mvp3-019、mvp3-020、dp-011、dp-012、dp-049）。dp-011 問的物件 1601h，在 dev_proto 的 CLARIFY 題 dp-078 已列出 DEV 與 OMSX 章節的值不同。Lookup 列（`mvp4.exact`）走同一個漏洞。

## 3. 目標設計

### 誰決定什麼

| 決定 | 由誰 | 依據 |
|---|---|---|
| 搜哪些手冊 | 規則，檢索前 | `rule.route(question)` 點名的產品與協定 |
| 沒寫產品的題目能不能進答題 | 規則，檢索後、模型前 | 排第一的段落的產品範圍 |
| 段落夠不夠回答 | 模型 | `status`：`answer` 或 `insufficient`（不變） |
| 每一句能不能留 | 程式核對 | `mvp4.check`（不變） |
| 回答、反問、拒答 | 程式 | 下表；模型不輸出反問 |

### 定義（新檔 `scope.py`，取代 `infer_scope.py`）

- 協定群組：`{canopen, cia402}` 是一組，`{omx}` 是另一組。
- `passage_scope(passage) -> frozenset[str]`，空集合代表通用：
  - 產品手冊的段落：`{family}`。
  - canopen 手冊中 `section_path[0]` 命中 registry `canopen.product_chapters` 系列名的段落：`{"series:<名稱>"}` 加上該系列對應的 family（M0X 沒有對應，只有 `series:M0X`）。
  - 其他協定手冊段落：空集合。
  - Lookup 列（`L…`）沒有 `section_path`：取同手冊同頁所有 chunk 的範圍聯集。
- `named(question, route) -> frozenset[str]`：route 裡不是協定的 family，加上題目裡出現的系列名（比對方式與現行 `_product_chapters` 相同）。
- `in_scope(passage, named) -> bool`：範圍是空集合，或與 `named` 有交集。

### 三條檢索路徑

| 題目點名 | 搜尋範圍 | 段落過濾 | `trace.gate` |
|---|---|---|---|
| 產品（可同時有協定） | 與批 1 相同：產品手冊＋route 的協定手冊＋共用 canopen | 重排後的 N 筆先用 `in_scope` 過濾再取 10；Lookup 列也過濾。**canopen 在 route 裡也照樣過濾** | `None` |
| 只有協定 | 與現在相同：該協定手冊 | 不過濾（維持現狀，見第 7 節） | `None` |
| 都沒有 | 全部手冊搜一次（現行 `retrieve_chunks_for_products`） | 見下 | `no_hits`、`top_product`、`generic` |

都沒點名時，`scope.unnamed(engine, question)` 的規則：
1. 沒有檢索結果：反問，`no_hits`。
2. 取重排後的第一筆（`_retrieval_hit` 為真的第一個段落，不算 Lookup 列）。它不 `in_scope`：反問，`top_product`，**不呼叫模型**。
3. 否則 `generic`：交給模型的段落是「與第一筆同一協定群組，且 `in_scope`」的段落，順序不變。模型因此看不到任何產品手冊段落，也看不到題目沒點名的系列章節。

### 最後的狀態

| 路徑 | 留下的句子 ≥1 | 留下 0 句 |
|---|---|---|
| 點名產品或協定 | `answer` | `abstain` |
| 沒點名，`generic` | `answer`，開頭加現行的推論說明句；手冊名稱取自被引用的文件 | `clarify` |
| 沒點名，`top_product`、`no_hits` | — | `clarify`（現行文字） |

回覆文字、`state`（`pending`、`candidates`、`inferred`）、`trace` 欄位名稱都不變，只有 `gate` 的值變成上面三種；`trace` 另記 `top`（第一筆的 chunk_id 與範圍）。

## 4. 實作項目（一位 Opus 開發者一輪，CPU／假 LLM）

- S1 `scope.py`：上面四個函式加 `unnamed` 與 `lead(families, lang)`。協定 family 的集合只定義一處，`demo/server.py` 與 `reason.py` 引用它。
- S2 `demo/server.py` `retrieve_chunks`：route 含產品時一律走過濾路徑，`mvp4.exact` 回傳的列也過 `in_scope`。空 route 仍回傳空（`reason.py` 依賴這個行為）。
- S3 `demo/server.py` `_ask_fact`：空 route 時呼叫 `scope.unnamed`，取代 `infer_scope.infer`。
- S4 測試：`test_answer1.py` 的閘門測試改成新的三種結果；新增第 5 節的範圍性質測試；`eval/simplify1/probe.py` 補上輸出第一筆的範圍與 `gate`。
- 不改：`mvp4.py`、提示詞、`flow.py`、`retrieve.py` 的規則路由、registry、`own_manual_first`、`search_route`、`reason.py` 推論路線的行為。
- 修訂（Fable 2026-11-24 下午，依 CPU-2 結果，見 `reviews/2026-11-24-fable-Simplify1-cpu2.md`）：
  - `mvp4.exact` 可加一個預設不作用的過濾參數，讓範圍過濾發生在取前 3 列之前；`mvp4.check`、`mvp4.answer`、提示詞仍不改。理由：過濾放在取前 3 列之後，範圍外的列會佔掉名額，範圍內的列被擠掉（mvp3-019）。
  - 「`reason.py` 推論路線的行為不變」這句不正確，改為：`reason.py` 的程式不改，但它經 `retrieve_chunks` 取得的段落會跟著 S2 變（只在 route 同時有產品和 canopen 時）。理由：推論路線有 4 處呼叫 `retrieve_chunks`，同一個漏洞在那條路線也要補。

### 刪除

- `infer_scope.py` 整檔：投票、`MERGED`、六種 gate、`lead` 的產品推論分支。
- 環境開關 `DEXRAG_INFER_PRODUCT` 與它的測試。之後要做產品推論，另開規格。
- `demo/server.py`：`shared_passage_ok`、`_product_chapters`、`PROTOCOL_FAMILIES`、`search == route` 的分支。
- `reason._products_from_passages`、`_passages_for_products` 這次不刪：推論路線還在用。

## 5. 防止產品混用

1. 點名產品：只搜該產品的手冊與共用手冊，共用手冊裡別的系列章節一律排除，包含 Lookup 列，也包含題目同時寫協定的情況（補漏洞）。
2. 沒點名產品：回答只可能來自通用協定章節。產品手冊與未點名的系列章節不會交給模型，所以模型無法引用它們。
3. 兩個協定群組不混：第一筆是 MIT 手冊，就不給 CANopen 段落，反之亦然。
4. 產品推論沒有開關可開。
5. 性質測試（CPU，跑全部 chunk）：對每個 registry 產品 F，`in_scope(chunk, {F})` 為真的 chunk 只有三種：F 自己的手冊、協定手冊的通用章節、對應到 F 的系列章節。`named` 為空時，為真的只有通用章節。
6. `mvp4.check` 與推論說明句照舊。

## 6. 量測與採用規則（現在寫定，跑之前不改）

比較基準是批 1＋批 2（503806f；GPU 數字用 `gpu_dev1.result.md`）。

**CPU-1 測試**：`DEXRAG_MVP=3 python3 -m pytest test_mvp4 test_reason1 test_flow test_answer1 demo/test_demo test_truth_check`，失敗只能是既有的 `test_ask_dev_pass_question_matches_run12`。

**CPU-2 閘門探測**（代理排序、假 LLM；HEAD 與修改後各跑一次 dev150＋dev_proto）：
- 點名產品或只寫協定的題目：`route` 逐題相同。段落只允許一種變化：同時寫產品和協定的題目少掉別的系列章節。
- dev150 PASS 答案頁在段落內 ≥115／120，逐題不退步；dev_proto 點名題逐題不退步。
- dev_proto CLARIFY 5／5 是 `top_product`；dev150 CLARIFY ≥13／14 是 `top_product`，其餘的題要列出。
- dev_proto 沒點名的正例 38 題：送模型且答案頁在段落內 ≥34，逐題列出少掉的。≤32 就停下回報規劃者。
- ABSTAIN 題的拒答詞出現在段落裡：0。
- 第 5 節性質測試通過。

**CPU-2b 推論路線題組**（Fable 2026-11-24 下午新增；同一支探測程式，ai_dev、dev_g3、dev_g4、dev_g5，修改前後各一次）：route 沒有同時含產品和 canopen 的題目，段落逐題相同。有任何一題不同就停下回報規劃者。

**CPU-3 真實排序重放**（無模型；等 `gpu_dev1` 輸出後做，只用開發題）：用 `trace.searched` 裡第一個不是 `L` 開頭的 id 當第一筆，重算新閘門。
- dev150 CLARIFY 14／14 反問；dev_proto CLARIFY 5／5 反問。
- dev_proto 沒點名的正例：通過新閘門的題數 ≥ 批 1 在同一場取得範圍的題數 − 2；批 1 那場評為正確、卻被新閘門擋下的題 ≤2。
- 任一不成立：不採用第一名規則（S3 退回批 1 的閘門），只留 S2 的漏洞修補，回報規劃者。

**GPU 第 2 場**（11/25 夜，內容與第 1 場相同，思考關；這一場只多 Simplify-1，不夾帶別的修改）：
- A. Gate-3 進場條件在 Simplify-1 commit 上全部成立。
- B. 與第 1 場逐組比較：確認事實錯誤每組都不增加；dev150「該反問或拒答卻回答」0；dev_proto 10 題負例錯答 0；dev_proto 可答題回答數 ≥ 基準 − 1；dev150 strict ≥ 基準；mvp10 回答率與錯誤都不比基準差；flow1 情境不比基準差；事實題 p95 ≤20 秒。
- A、B 都成立：Gate-3 凍結 Simplify-1 commit。B 不成立：退回批 1＋批 2 的 commit（它自己要符合進場條件）。兩者都不符合：不跑 Gate-3。看過第 2 場之後不再調規則、不出第三個版本。

## 7. 未驗證與已知限制

- 只寫協定名稱的題目仍可引用任一系列章節。開發題上 8 則這樣的回答都沒有被判錯，但沒有題目測「各系列數值不同」的問法。11/27 後：補約 10 題開發題，再決定要不要做逐列比值的一致性核對。
- 第一名規則在真實排序下對 dev_proto 的效果，要等 CPU-3。
- 模型只拿到通用段落時的真實回答，要等 GPU 第 2 場。
- M0X、OMSX 對應哪些產品系列，手冊沒寫；見第 9 節。
- 推論路線（`reason.ask_live` 的 reasoning）有自己的產品推論，這次沒動。
- 不在這次範圍：沒寫產品而答案在產品手冊（仍反問）、c3／c4、模型讀錯、簡單推論延遲。

## 8. 工作順序（台灣時間）

| 時間 | 誰 | 做什麼 |
|---|---|---|
| 11/24 白天 | Opus 開發者 | S1–S4、CPU-1、CPU-2，結果寫 `simplify1.result.md` |
| 11/24 `gpu_dev1` 結果出來後 | 同一位開發者 | CPU-3 重放 |
| 11/24 晚 | rag-reviewer | 一輪：核對規則沒有 Gate-2 的頁碼、詞表、題號；性質測試；刪除清單 |
| 11/25 白天 | 開發者、PM | 修審核意見；PM 依 CPU-2、CPU-3 的規則決定第 2 場跑哪個 commit |
| 11/25 夜 | Opus | GPU 第 2 場，跑完自己關機 |
| 11/26 中午前 | PM | 兩位評審評分，依 A、B 規則凍結 commit |
| 11/26 夜 | — | 進場條件成立才跑 Gate-3 |
| 11/27 | PM | 報告，Gate-2 與 Gate-3 並列 |

## 9. 規格修改與要操作員決定的事

規格修改（Fable 2026-11-24，非門檻）：
- Answer-1 A3「沒寫產品時由前五名決定範圍」改為本文第 3 節。理由：投票規則在 Gate-2 一次失效 20 題，批 1 補了一個例外後仍有 5 題應反問的開發題會送給模型。
- 批 1 b1 的章節過濾擴到「題目同時寫協定」與 Lookup 列。理由：第 2 節的漏洞。
- `DEXRAG_INFER_PRODUCT` 移除。理由：11-11 推錯家族，11/27 前本來就關，留著只是多一條沒人量的路。

要操作員決定或知悉：
1. 請工程部確認：CANopen 手冊的 M0X 與 OMSX 各包含哪些產品系列（M0X 是不是 M1；OMSX 含不含 OMS2）。確認前，M0X 章節只在題目寫「M0X」時使用，OMS2 的題目不用 OMSX 章節。
2. 知悉：沒寫產品、答案在產品手冊的題目一律反問；事實題 95 % 回答率不靠這次簡化達成。
3. 知悉：GPU 第 2 場只驗 Simplify-1。費用與先前估計相同，沒有新增場次。
