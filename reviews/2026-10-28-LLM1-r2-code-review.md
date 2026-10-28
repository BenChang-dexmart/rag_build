# reviewer: LLM-1 prompt revision 2 (amendment option A)

2026-10-28. Delegated by claude_2. Both rounds follow verbatim.

## Round 1

結論：有阻擋問題

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 必修 | /data/Dexmart/rag/llm1.py:373 (collect)、:621-624 (report) | `collect()` 只把 `called, kind, products, rule, why` 複製進 `row["route"]`，`_with_llm` (:686-690) 也只補 `outside` 和 `not_products`。`excluded` 在真實 `--score` 路徑上一直不見。 | dev 題 "OMS2E rated torque, not the OMS1"：route() 回 `excluded: ["pji78"]`，但進了 collect 之後就沒了，所以 report 的 `exclusions.n` 恆為 0、`gold_product_removed` 恆為 `[]`。修正案（item 13）承諾的「exclusions per set、gold product 被排除的題」都報不出來，連把 gold 產品排除掉的題也藏住了。`test_rule_route_with_bare_number_counts` 會過，是因為 rows 直接用 route() 組，沒經過 collect()。 | 在 collect 的 dict 加 `"excluded": ro.get("excluded", [])`。要用 `.get`，因為不呼叫 LLM 的分支和 `routes_of(None)` 沒有這個 key；直接在那個分支加 key 會讓 `test_route_not_called_and_reasons` 的整個 dict 比對失敗。補一個經過 collect（或 `_with_llm`）再算 report 的測試。 |
| 🟡 應修 | /data/Dexmart/rag/llm1.py:550 (safety)、docs/MILESTONES.md item 2 修正案 | 修正案寫「Safety (f) applies unchanged」。但 `rerouted` 的條件是 `rule and not rule <= rn`，所以任何一次正確的排除都會被算成 rerouted。gold `entities.products` 若含被排除的產品，還會再算 partial 或 harmful。 | 只要有一題正確排除 rule 產品（例如上面那題），`safety()["met"]` 就變 False，這個 config 永遠不會 dev met，排除功能自己把自己擋掉。目前沒有任何測試對有排除的 route 跑 safety()。 | 這是規格內部互相矛盾，照 rag/CLAUDE.md 列為操作員決定：排除算不算 rerouted。不要在程式裡自己選一邊。決定之後補一個 safety 測試。 |
| 🟡 應修 | /data/Dexmart/rag/llm1_prompts/r2/id_system.txt:25（另 :7） | 新範例 `"Is the 78 manual the latest version?"` 和 dev 題 ho6-106 「78 這份規格書好像寫還沒定稿？以後內容會不會變…」是同一個數字、同一個意圖（文件是不是最新版）。r1 的三個模型在 ho6-106 都輸出 `none` 加 `not_products ["78"]`，正好是這個範例要修的錯。比較弱的一例：`"57 支援哪些模式"` 對 ho6-107 「…支援哪些 CiA402 mode」。 | 這個範例如果是從 ho6-106 改寫的，就違反 item 6「examples … from the product list, never from questions」，r2 的 dev 數字（ho6-106 這類題）會被範例墊高。從 repo 無法證明範例是怎麼寫出來的。 | 確認範例的出處。最省事的改法是換成 dev 沒問過的文件或功能，例如 106 的別種配件或文件名。 |
| 🟡 應修 | /data/Dexmart/rag/llm1_prompts/r2/id_system.txt:19 對照 /data/Dexmart/rag/llm1.py:183 | prompt 說號碼放在 `excluded` 就算 covered；route() 的 coverage 只認 `products` 和 `not_products`（這部分符合規格原文），而且 `ex` 會先和 `rule` 取交集。 | 「PJI106 rated torque, not 57」：rule 是 [pji106]，結尾的 57 是 bare 號碼、沒被 rule 涵蓋，所以會叫 LLM。LLM 照 prompt 回 `named` + `products [pji106]` + `excluded [pji57]`，結果走 coverage 變 unsure，route 被 abandoned（不過濾）。這是 fail-safe，只損失 recall 和過濾，不會錯過濾。 | 改 prompt 第 19 行，讓不在 rule 上、只用來排除的號碼也放進 `not_products`；或者由操作員修改 coverage 的規格。 |

我實際檢查過、沒有問題的部分：
- route() 各分支：沒有 rule、未涵蓋的 rule 加排除、≥2 產品且已涵蓋時 none / unsure / parse failure 都走 `rule_kept`、all_excluded、named 又 excluded 的矛盾，都符合修正案。
- parse failure 仍記 `why: parse`，(g) 照算。
- r1 沒有 `excluded` 的輸出能 parse（`o.get`）。
- llm1_host.py 的 latency 路徑（id_needed、id_route、parse_id、ID_SCHEMA）介面沒變，仍可用。
- 新 prompt 範例裡的 alias 和產品對應都符合 product_registry.json（OMS2E→pji106、OMS1→pji78、OMJ1E→pji57）。
- 還沒有 freeze 檔（`eval/results/LLM1_freeze.json` 不存在），所以 code_sha 和 prompt_sha 改變不會讓既有 freeze 失效。REV=2 之後，r1 的 `LLM1.json` 不能再用目前的程式重跑出來，這是 revision 機制本來的設計。
- 範圍沒有超出 spec。
- `pytest test_llm1.py`：50 passed，純離線。

需上機確認：
- vLLM 0.32 的 structured outputs（auto）接不接受 `maxItems`：我判斷 xgrammar 近期版本有支援 minItems/maxItems；就算不支援，auto 也是 fallback 到 guidance（guidance 支援），不會拒收。但這只是推測，沒有在 0.32 驗證過。真正的風險是 ID 步驟可能悄悄改用和 r1 不同的 grammar backend，而 freeze 不會記錄實際用了哪個 backend。請在 host 的 vLLM log 看實際 backend 或 fallback 警告。
- 4 個欄位、每個 maxItems 3 時，`ID_MAX_TOKENS 128` 夠不夠：最長的合法輸出估計約 75 token，但如果 grammar 允許任意空白，模型有可能在空白上卡到上限。

未檢查：
- 操作員是否核准了這段修正案的確切文字（diff 改的是 spec 條文，需要操作員核准）。
- host 和 runtime 實際行為、r2 的 dev 輸出（還不存在）。
- holdout_v6 的結果（:937）沒有輸出 exclusions 計數。這是選做項，我沒有把它列為 finding。
- 其他沒被點名的檔案（gpu_llm1.sh、retrieve.py）。

## Round 2

結論：可以合併

這一輪只看第一輪的 4 項 finding 修好沒有，以及修正本身有沒有帶進新的 🔴。

| 第一輪 finding | 狀態 | 依據 |
|---|---|---|
| 🔴 `collect()` 把 `excluded` 弄丟 | 已修 | `/data/Dexmart/rag/llm1.py:373` 改成 `\| {"excluded": ro.get("excluded", [])}`；不呼叫 LLM 的分支和 `routes_of(None)` 走 `.get`，不會 KeyError。report 的 `exclusions` 現在讀得到真實值。有一點要知道：新測試 `test_exclusion_reaches_rows_and_is_not_a_reroute` 是在測試裡自己重組同一個 dict，並沒有真的呼叫 `collect()`，所以以後有人改 collect，這個測試抓不到。 |
| 🟡 safety (f) 把排除算成 rerouted | 已修 | `/data/Dexmart/rag/llm1.py:550` 改成 `rule - excluded <= rn`。harmful、off_label、partial 照舊，被排除的 gold 產品仍算 partial，測試有涵蓋。MILESTONES 修正案已寫明是 claude_2 的決定（操作員授權）。 |
| 🟡 few-shot 範例出自 dev 題 | 已修 | `/data/Dexmart/rag/llm1_prompts/r2/id_system.txt` 的範例和第 7 行的說明改成 顏色/colours、型錄/catalog、外箱、價格、螺絲 mm。我在 benchmark_v1_dev、v2_dev、v2_dev_en、dev_v5 搜尋：顏色、colour、型錄、catalog、外箱、包裝、螺絲、screw 都是 0 筆。價格類只有 ho2-021「OMSX 驅動器一顆大概多少錢？」一題，它沒用裸號碼，OMSX 也不是 registry alias，和 `"106 的價格"` 句型不同，算不上改寫。另外 `"106 的價格"` 裡的「的」本來就會觸發 short_ref，所以這題不會送 LLM。 |
| 🟡 coverage 和 prompt 不一致 | 已修 | `/data/Dexmart/rag/llm1.py:183` 的 coverage 改成也認 `ex_all`（包括不在 rule 上的排除產品），修正案文字和測試都對上了。 |

修正有沒有帶進新的 🔴：沒有。coverage 認 `excluded` 後多出一種情況：LLM 錯把題目要問的裸號碼放進 `excluded`，例如「PJI78 跟 57 有什麼不同」只留下 pji78。結果從原本的 abandoned（不過濾）變成錯誤過濾，但這和原本錯放進 `not_products` 的風險一樣，而且 (f) 的 partial/harmful 會把它算出來。

`pytest test_llm1.py`：51 passed，離線執行。

需上機確認：
- vLLM 0.32 auto 模式下 `maxItems` 實際是交給 xgrammar 還是 fallback 到 guidance，請看 host 的 log。

未檢查：
- host 和 runtime 的行為、r2 的實際輸出。
- 範圍外的檔案。
- 第一輪以外新冒出的 🟡/🟢（follow-up 規則不審）。
