# Review: Graph-R item 2 (graph_r2.py, parts_r2) — 2026-11-05

Reviewer: `reviewer` agent. Saved verbatim by PM.

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | graph_r2.py:346；資料在 eval/graph1/parts_r2/bvp-com-en.jsonl:22、bvp-com-zh.jsonl:23 等（共 118 筆，分布：dev-com-zh 35、bvp-com-zh 21、lc1-com 21、bvp-com-en 19、dev-com-en 15、ev-com-en 7） | 485 筆 `bit_meaning` 裡有 118 筆（24%）的 `text` 把前面幾個 bit 的定義也串進來，目標 bit 自己的 `BitN=` 標籤反而不見了。例如 `Object 4605h bit 1 meaning: Bit0=X1, X2.`、`0018h bit 3 meaning: Bit0=Y1, Bit1=Y2, Bit2=Y9, Y4(DIO1)`。另有 24 筆的最後一項和 quote 裡的 `BitN=` 對不上。bvp-com-en.jsonl:11 和 bvp-com-zh.jsonl:13 的 text 還夾著被截斷的 corpus 註記 `[中英版不一致：zh p13 =`。validator 只檢查 quote 裡有沒有 bit，不檢查 text。 | 實測：`graph_r2.load(include_r2=True)` 後跑 `graph1.chain("BVP 4605h bit 1 是什麼意思", ['bvp'])`，回傳的推理前提有 `Object 4605h bit 1 meaning: Bit0=X1, X2.` 和 `bit 3 meaning: Bit0=X1, Bit1=X2, Bit2=X3, X4.`。照字面讀，LLM 會回答 bit 1 = X1。過關標準 b（分層稽核錯誤率 ≤ 2%）只要稽核把 edge text 算進去，這一型一定不過。 | 從 quote 裡唯一的 `BitN=…` 那一格重新產生 text。validator 加兩條規則：text 不得出現 dst 以外的 Bit 編號；text 不得含 `retrieve.NOTE_RX` 註記。修好後再交給 agy 做稽核。 |
| 🟢 可選 | eval/graph1/parts_r2/ev-um.jsonl:10、ev-ss-zh.jsonl:10 | 原文那一格「若確認為雜訊干擾，建議將訊號線更換為隔離線」按 `<br>` 切開了，於是產生 `check:若確認為雜訊干擾`，text 是「檢查：若確認為雜訊干擾，」，沒有任何動作。真正的動作「建議將訊號線更換為隔離線」沒有任何 edge 收錄。 | 問到「馬達短暫運轉後停止」的推理前提只會拿到一句沒有動作的半句話，換隔離線的建議不見了。 | 把這一格合成一個 check 節點，或拆成「條件 + 動作」兩部分，但都要用完整原句。 |
| 🟢 可選 | graph_r2.py:340-343 | 檢查 `may_indicate` / `check` 的 dst 時，只有 `alarm:<數字>` 會核對是否出現在 quote。`cause:` / `check:` / `condition:` 的名稱完全不檢查。 | 之後重新抽取時，如果 LLM 寫出 `cause:encoder-failure` 並配上該列的 quote，只要 text 有「may」就能通過。目前資料沒有出錯：6 個英文改寫 slug（例如 `crc-mismatch` 對 "Mismatched CRC"）語意都對。 | 規定 dst 名稱或其 alias 必須出現在 quote 裡（比對前先 fold）。 |

針對呼叫方指定的檢查項：
1. **quote 是否在所引頁面**：我另寫了一支獨立檢查程式，自己讀 `corpus_v3/src/<doc>.md`、依 `<!-- page N -->` 切頁、去掉 NOTE 和表格標記，而且不用 `mvp4.has` 的 CJK 空白放寬。結果 817/817 都能嚴格找到，最短的 quote 有 24 字。另有 12 筆的 quote 在別頁也出現，不影響正確性。
2. **是否有裸的 `cause` / `check` hub 節點**：沒有。cause/check/condition 的 key 是一列一個（完整句子或 slug），沒有任何 cause/check/condition 節點被一個以上的不同 symptom 指到。bit 節點的 key 帶有所屬參數（`bit:4605h.bit13`），所以 Reserved 不會造成大量扇出。`param:01-12` 確實是 hub（123 筆 effective_when 全部指向 01-12 或 01-28），但 graph_r item 1 本來就有 90 筆指向它。我實測兩個問句，加不加 r2，link 和 pages 的結果完全一樣，所以這不是新問題。
3. **symptom slug 碰撞與跨家族合併**：沒有。`symptom:slave-no-response` 在 bvp、dev、ev 各自獨立。`_merge_facts` 用 product 當 key 的一部分。每份手冊經 `doc_product` 算出的 product 都和 graph1 對同一 doc 的 product 一致。canopen-en 用 `canopen` 範圍，和 graph1 相同。「no response」這個 alias 會把一般的「上電沒反應」問題連到 Modbus 頁，但 graph1 本身就已經這樣連了，加 r2 前後 chain 的輸出一樣，所以不算 r2 造成的問題。
4. **offline 數字**：我自己重跑 `graph_r2.py --offline`，數字和報告一致。ai_dev 19/17 → 19/18（hit@4 多了 rd-002）；dev_g3 20/19 → 20/19；dev_g4 15/11 → 16/12（多了 g4d-017）。兩組都沒有損失。baseline `edges(include_r2=False)` 的程式碼與 `graph_r.load(combined=True)` 相同（同一個 `_combined_link_edges(GRAPH1+graph_r)`、同一份 lookup/spec），19/20/15 也和 88d0aa4 的數字一致。注意：`reason.py` 目前有別的任務還沒 commit 的修改，`resolve_products` 會用到它。但前後兩組用的是同一份 `reason.py`，所以比較本身成立。
5. **測試**：`DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_graph_r.py test_graph_r2.py` 結果 60 passed。

給呼叫方的備註（不是 finding）：涵蓋範圍很窄。123 筆 effective_when 全部指向 01-12 或 01-28；Type A 只有 ev 的兩個疑難排解表加上三份 com 手冊的 Modbus no-response。symptom 的 alias 是整格長句，所以像「EV 馬達短暫運轉後停止怎麼辦」這種自然問法連不到（實測 chain 為空）。從 text 的形式看，抽取比較像是用 regex 腳本而不是 LLM，而且腳本沒有放進 repo。過關標準 a 只要求回報涵蓋範圍，所以只記錄在這裡。

未檢查：PDF 頁面影像稽核（過關標準 b，由 agy 做）、線上 GPU 跑分（過關標準 d）、沒有 parts 或 edge 的手冊（canopen-zh、cia402 等）的漏抽情形、parts 檔的產生腳本（不在 repo），以及 reason.py / demo/（依指示略過）。
