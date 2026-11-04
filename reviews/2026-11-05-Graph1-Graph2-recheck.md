# rag-reviewer — Graph-1 / Graph-2 re-check (2026-11-05 約 04:40 台灣時間, fix commit 4099d84)

（審核原文，claude_2 未改字句）

結論：有條件通過
審核範圍：Graph-1 / Graph-2 追蹤（上次 reviews/2026-11-05-Graph1-Graph2.md，修正 commit 4099d84）；graph1.py、reason.py（889–1040）、test_graph1.py、test_reason1.py（740–805）、eval/graph1/offline_check.py、index/graph1.jsonl、docs/MILESTONES.md Graph-1/Graph-2 段。只查前次發現是否解決與修正是否引入新問題；未讀 sealed 題目或回覆、未讀 eval/reason1/sheet_dev.jsonl。

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| 前次 🔴 fact/selection route 圖使用（Graph-2 Out of scope「fact-route use」；Graph-1 item 3「Fact route unchanged unless measured」） | ✅ 已修 | reason.py:893 與 :981 改讀 `DEXRAG_GRAPH2_FACT`；`grep -rn GRAPH2_FACT` 只出現在 reason.py、test_reason1.py、brief/TASKS，無任何 .sh／mvp3_gpu.py 設定它；`test_graph2_alone_leaves_fact_route_byte_identical` 以 `graph1.link/passages/chain` 皆 AssertionError 且 `DEXRAG_GRAPH2=1` 跑 fact 題，輸出與 off 相同且無 `evidence` 鍵（test_reason1.py:783-805，通過） |
| 前次 🟡 無 routed product 時擴成所有產品 | ✅ 已修 | graph1.py:255、301、360 `if not products: return []`；探針 `LED 閃 5 下是什麼意思`, products `[]` → link `['blink:5','alarm:5']`、pages 0、chain 0（前次 30 頁／8 條跨 afs/bvp/dev）；同題 products `['ev']` → 4 頁全 ev，chain 8 條全 alarm:5 |
| 前次 🟡 chain 走 4 hops 把其他 alarm 擠進 cap | ✅ 已修 | graph1.py:310-333 `linked_codes` 阻擋非連結 alarm/blink/signal 為 src 的事實、`range(3)` 與 pages() 同深度、排序先距離後 rel、:335-343 cap 外有 reset 時換入；探針 `EV 驅動器 ALM 燈閃 3 下的原因與檢查` `['ev']` → chain 8 條全 alarm:3，含 `reset`（ev-ss-zh p10），無 alarm:1/2（前次 3 條 alarm:1/2、reset 被擠出） |
| 前次 🟡 未知 dst.kind 預設標成 cause | ✅ 已修 | graph1.py:49-60 先依 key 前綴對應，未映射回 None；build 丟棄並計數（:179-181）：重建 `total kept 2417, dropped 4 (kind 4)`，丟棄為 oms1-ss p4 label、oms2-ss p5 connector_pin ×3；index 內 kind 分布 behaviour 584／meaning 543／cause 401／blink 256／state 186／condition 176／check 128／alarm 96／protocol 30／param 17，bvp-com-en p46 的 16 條 alarm→protection 現為 `condition`，`product:oms2 supports protocol:canopen` 為 `protocol` |
| Graph-2 item 1「Offline graph-only numbers must not drop」 | ✅ | `eval/graph1/offline_check.py` 重跑：targets 11/12、9/12；reasoning hit@all 17/26、hit@4 15/26（與前次相同） |

發現
沒發現問題（修正未引入新的 🔴／🟡）

獨立驗證
- `python3 -m py_compile graph1.py reason.py test_graph1.py test_reason1.py eval/graph1/offline_check.py` → OK
- `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py` → 79 passed, 2 subtests passed
- `graph1.build()` 改 OUT 到 `/data/tmp/g1rev2.ZQd3` 跑兩次 → 兩次 cmp 相同，且與 `index/graph1.jsonl` byte-identical（2,417 行；確定性＋索引可重現）
- 兩個獨立 process 各跑 4 題 `pages()`+`chain()`（EV 閃 3、DEV 閃 2、BVP alarm 3、BVP TB1）→ JSON cmp 相同（chain 確定性）
- 測試未涵蓋的輸入（均含 routed product）：`DEV 驅動器 ALM 燈閃 2 下要檢查什麼` `['dev']` → 7 頁全 dev，chain 8 條全 alarm:2 含 check 與 2 條 reset；`BVP alarm 3 是什麼保護` `['bvp']` → 4 頁，chain 含 `means protection:motor-feedback-fault`（kind condition）與 reset；`AFS 驅動器出現 alarm 1 要怎麼處理` `['afs']` → 1 頁 afs-ss-en p15，chain 4 條（含 protection→alarm:1 方向，未被 linked_codes 擋掉）
- `grep -rn GRAPH2_FACT` → 無 .sh／GPU 腳本設定；`git status` 只有未追蹤 `docs/briefs/2026-11-05/link3_brief.md`

範圍檢查：無越界（`DEXRAG_GRAPH2=1` 現只作用 reasoning route；fact/selection 圖使用程式碼仍在 reason.py:889-908、981-989，但只在未被任何腳本設定的 `DEXRAG_GRAPH2_FACT=1` 下啟用，預設與 `DEXRAG_GRAPH2=1` 均不觸發）

需操作員決定：
- reason.py 保留的 `DEXRAG_GRAPH2_FACT` fact/selection 圖使用路徑（Graph-2 Out of scope 項）是要留作 GRAPH_ROADMAP stage B 的實驗旗標，還是移除。
- Graph-2 Result 行仍寫「fact-route graph use behind the same flag」且 g2b/g2c（20/26、19/26、factual errors 1/0）是在 fact route 圖開啟下量的；修正後未重跑 item 3 比較。是否接受既有數字（reasoning-cited 只計 reasoning rows，理論上不受 fact-route 改動影響）或要求重測。
- 前次列的兩項未變：Graph-1 item 2 edge 集合與實作 rel 集合不同；item 5 未達標而 gold 等價頁是否算 hit。

未檢查：GPU 線上輸出未重跑（本次只查離線函式與單元測試）；Codex/agy 判讀與 sealed 計數未複核。
