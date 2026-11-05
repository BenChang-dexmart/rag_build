# Review: Graph-R audit fix (graph_r.py maps_to / assigned_by / chapter product) — 2026-11-05

Reviewer: `reviewer` agent. Saved verbatim by PM.

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | graph_r.py:350-352（`_parameter_addresses`） | 位址欄用 `HEX_RX.findall(cell)` 抓整格，連 corpus 的編輯註記 `[手冊疑似錯誤：…]`／`[中英版不一致：…]` 裡的 hex 也算進去；ID 格只有一個參數時，每個 hex 都配給這個參數（`len(params) == 1` 分支）。 | bvp-com-en p23 的 02-31 列，EEP 格是 `201Eh[手冊疑似錯誤：…相鄰 02-30 為 021Dh，同列 RAM 為 3E1Eh/3E1Fh…]`，結果產生 `object:021dh maps_to 02-31`（021Dh 其實是 02-30 的位址）、`3e1fh maps_to 02-31`（02-32 的 RAM）、`201eh/021dh/3e1eh maps_to 02-32`。bvp-com-en p20 的 01-04 也從註記產生 `0113h`／`3D13h maps_to 01-04`。實測 index/graph_r.jsonl 有 **14 條** maps_to 的物件 hex 只出現在註記裡（bvp-com-en 8 條、bvp-com-zh 6 條），查 021Dh 會被連到錯的參數。quote-on-page 照樣通過，因為比對的是 corpus 頁文字（含註記），不是 PDF。這和之前 6,937 條的錯誤同一類（hex 張冠李戴），只是規模小很多（0.7%）。 | 抽 hex 前先 `re.sub(r"\[[^\]]*\]", "", cell)` 去掉註記；補一個測試：位址格含 `[… 021Dh …]` 時不能產生 021Dh 的邊。 |
| 🟢 可選 | graph_r.py:484 | 「signal 就是參數名稱」這條規則也丟掉了真的 I/O 訊號：bvp-com-zh p27-28、dev-com-zh p28、lc1-com p20-21 的 `NET-Xn 輸入功能` → 09-01…09-15，共 44 條唯一邊。83→19 少掉的邊裡只有這組是真的訊號指定；其餘被丟的（External command signal gain、油門信號最大值、XH PWM 信號 OFFSET 等）都不是 I/O 訊號，丟得對。 | 資料中台查「NET-X3 由哪個參數指定」→ 圖裡沒有 assigned_by；只剩 1400h NET-IN → 09-01／09-15／09-16。範圍 `09-01 ~ 09-15` 只取到兩端點，這是原本就有的問題。離線三組都沒有掉分。 | 名稱等於參數名、但開頭符合 `NET-X\d+` 時，取前綴 `NET-Xn` 當 signal key 保留邊。不改也行，brief 的規則確實寫了要丟。 |
| 🟢 可選 | index/graph_r.jsonl（depends_on，src 為 `(bvp\|dev, object:1400h)`） | 同一產品下，CANopen 1400h（RPDO1 通訊參數，canopen-en p39／p64）和 Modbus 1400h（NET-IN 暫存器，bvp-com-en／dev-com-en p11）共用同一個節點 key。HEAD 就已經這樣，這次沒有新增，maps_to 也沒有這種碰撞。 | 從 09-28 走到 object:1400h 再到 09-01，會把 RPDO 傳輸型別和 NET-IN bit 指定串成一條關係。目前的範圍外有 agentic graph walk，所以現在不會觸發。 | 等之後要做 graph walk 時，protocol 節點 key 再加協定前綴（例如 `canopen:` 或 `modbus:`）。 |

查核結果（依 focus 順序）：
1. maps_to 2,071 條：全部來自參數列自己的 ID 欄加位址欄（用 `_parameter_addresses` 重算，0 條例外）。cue 路徑在輸出裡沒有產生 maps_to，canopen-en／zh 的 maps_to 是 0。每條邊的 src／dst product 都和文件的 product 一致，沒有跨產品。同一產品內「一個物件對到多個參數」共 28 組：14 條邊屬於上面的註記問題，其餘照手冊原樣：3D1Ch 印給 01-29 和 01-30；bvp-com-zh 的 03-17 和 03-25 都印 0310h；dev-um-en 印 02-01 Max duty 0206h，dev-com-en 印 02-07。隨機抽 15 條都對。沒有重演 6,937 條那種一對多擴散，HEAD build 重建是 422 條，符合回報的 before 數字。
2. 章節 product：canopen-en 的頁 1–36 是 canopen、37–54 dev、55–61 m0x、62–74 bvp、75–86 omsx、87 之後 canopen；canopen-zh 相同結構，分界在 39／58／65／78／90。每個章節標題都在新頁的開頭，沒有一頁跨兩章的問題。M0X／OMSX 找不到目標參數時是 drop，不會借用其他家族；by_param 以章節 product 為 key，沒有跨家族 fallback。canopen 的 24 條邊都是 depends_on，dev 和 bvp 各自連到自己的 09-27／09-28／09-29。
3. assigned_by：見上面第一個 🟢。
4. 離線結果：`graph_r.py --offline --combined` 是 ai_dev 19/17、dev_g3 20/19、dev_g4 15/12，相對 Graph-1 沒有掉任何 ID。`graph_r2.py --offline` 是 ai_dev 19/18、dev_g3 20/19、dev_g4 16/13，和 brief 列的 HEAD 數字（19/18、20/19、16/12）比，只有 dev_g4 hit@4 +1，跟回報一致。我想在 scratchpad 跑 HEAD 做逐 ID 比對，但結果不可信（HEAD 全部是 0），所以不採用；逐 ID「沒有損失」只確認到同一次執行裡 before／after 的比較。
- 邊總數 2,338 = 2,071 + 171 + 49 + 28 + 19，每條都經過 `offer` 的 `_page_ok` 檢查。
- `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_graph_r.py test_graph_r2.py`：85 passed。

未檢查：PDF 頁圖的實際內容（註記問題是用 corpus 文字判斷的）；HEAD 和現在的逐 ID 離線差異；index/graph_r_export 和 report 的內容；graph1.py 的 `_merge_facts` 和 link 的內部實作；sealed 集與 eval/reason1/sheet_dev.jsonl 沒有讀。
