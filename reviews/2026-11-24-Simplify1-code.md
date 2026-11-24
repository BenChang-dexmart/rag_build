# Simplify-1 程式審核（reviewer，Opus，2026-11-24；審 d4447b2、474446f）

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | `demo/server.py:288` | S2 的 `in_scope` 過濾放在 `mvp4.exact` 之後。`exact` 先排除已在段落內的頁面，接著取前 `LOOKUP_MAX`=3 列（`mvp4.py:104`），最後才過濾。因此在範圍內的 Lookup 列可能被範圍外的列擠掉名額，過濾後一起不見。這也是 CPU-2「點名題段落只允許一種變化」不過的原因。 | mvp3-019（route `bvp`＋`canopen`）：OMSX 章節被濾掉以後，它那一頁的 `L02443` 不再算「已在段落內」，於是佔走第 3 個名額，接著被 S2 濾掉，在範圍內的 `L00139`（bvp-com-en p.20）就沒有名額。如果三個名額全被別系列的列佔走，點名產品的題目會拿不到任何 Lookup 列。`reason.py` 的 4 處 `retrieve_chunks` 也走同一條路徑。這個情境在 mvp3-019 有實測，答案頁仍在段落內。 | 要讓過濾在取 3 列之前生效，例如 `mvp4.exact` 加一個 `keep` 參數，先過濾再截斷。規格 §4 寫明 `mvp4.py` 不改，所以要先由規劃者決定改 `mvp4.py`，或以註明日期的方式接受 CPU-2 這條不過，再跑 GPU 第 2 場。 |
| 🟢 可選 | `eval/simplify1/compare.out:23` | 最後一行「附加檢查」不是 `compare.py` 印出來的，也沒有提交產生它的程式。 | 有人重跑 `compare.py BEFORE AFTER` 時不會得到這一行，無法驗證。我從 `after.json` 和 `before.json` 自己重算了一次，三項確實都是 0：點名產品題範圍外段落 0、`generic` 題跨群組或範圍外 0、沒點名的 60 題 `top10` 前後都相同。 | 把這三項計算放進 `compare.py`，再重新產生 `compare.out`。 |

已核對、沒有問題的部分：
- **跑過的離線測試**：CPU-1 跑出 229 passed、1 failed、1 skipped，唯一失敗是既有的 `test_ask_dev_pass_question_matches_run12`，與作者回報一致。
- **跨頁混用**：用全部 chunk 離線檢查，`canopen` 手冊沒有一頁同時含兩個系列章節，也沒有一頁混著通用與系列章節。因此 Lookup 列「同頁範圍聯集」不會把別系列的值帶進點名產品的答案。`widen` 和 `twins` 也不會改變段落範圍（0 例）。
- **規格解讀**：作者把「第一筆」定為第一個不是 `L` 開頭的段落，而不照規格的 `_retrieval_hit`。理由成立：擴寬後的 `a+b` id 對不到 `hit_meta`，照字面會跳到第二名。
- **刪除清單**：清乾淨了。程式碼裡已沒有 `infer_scope`、`DEXRAG_INFER_PRODUCT`、`shared_passage_ok`、`_product_chapters`、`server.PROTOCOL_FAMILIES`。只剩舊的 eval 輸出 JSON 裡還有舊 gate 值，那些是紀錄。
- **封存題**：改動的程式、測試和 eval 腳本都沒有引用封存題或 Gate-2。`before.json`、`after.json` 只含 mvp3_dev 150 題和 dev_proto 78 題。

需上機確認：
- CANopen 手冊裡 M0X、OMSX 各包含哪些產品系列，目前是 UNKNOWN。registry 現在寫的是 `M0X: []`、`OMSX: ["oms1"]`，等工程部確認。
- 「第一名規則」在主機真實排序（有重排）下的效果，要等 CPU-3 重放。

未檢查：
- CPU-3 和 GPU 第 2 場都還沒有輸出。CPU-2 用的是代理排序，不是主機排序。
- 規格和程式有一處不一致，要給規劃者，不算缺陷：§4 寫「不改 `reason.py` 推論路線的行為」，但 S2 會作用到 `reason.py:1081,1233,1311,1333` 的 `retrieve_chunks`。推論路線拿到的段落因此會變：產品＋協定題少掉別系列章節，Lookup 列也被過濾。這部分沒有離線量測，GPU 第 2 場的 flow1／mvp10 數字可能會動。
- `reason.subqueries` 由 LLM 產生的子查詢如果自己寫出「OMSX」或「M0X」，`scope.named` 會打開該系列章節。這取決於模型行為，沒有量測。
- 沒有讀 `/data/*-sealed`。
