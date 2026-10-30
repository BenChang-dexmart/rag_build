結論：需要修改

範圍：/data/Dexmart/rag/mvp_answer.py、/data/Dexmart/rag/test_mvp_answer.py、/data/Dexmart/rag/errata.json（`[]`）。對照 docs/COLLABORATION.md 決定 21 第 9 項與 docs/pdf-issues-firmware-mvp.md A 節。`env -u PYTHONPATH python3 -m unittest test_mvp_answer`：10 tests OK。目前沒有程式呼叫 mvp_answer。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | mvp_answer.py:87-88, :97 | 矛盾判定（規則 5）太容易觸發，把正確答案換成無關的矛盾清單。`_values()` 把正規化後文字裡的每一段數字都算進去（hex 經 `norm` 變成 `0x606` 後會多出 raw `0`），而且只要求答案和 quotes 共有任何一個值。像 0、1、2、6 這種小數字幾乎每個 quote 都有，所以參數表頁上的答案幾乎一定過關。答案沒有數值時（`ans` 為空）則完全不檢查共有值。 | 已用合成 chunk 重現。(a) EV p50 參數表 chunk（含 06-01、06-06/0605h、06-07/0606h 列），問「EV 06-01 初始值」，模型答「06-01 X1 輸入端子功能的初始值是 1」並引用 E1 p50，結果 `conflict=A08`，回覆換成 Always ON Input 的矛盾清單。(b) EV p9，問數位輸入電流，答「數位輸入電流需要 50mA 以上」，結果 `conflict=A04`，回覆變成 53V／50V 電壓矛盾加「請洽工程部」。現有測試 `test_5_unrelated_answer_on_conflict_page_kept` 沒抓到，是因為 4.7 剛好和 A04 的數字沒有交集。 | 共有值只比對 `hex`／`param`／`num`，不比對 raw 數字段；或者改成要求答案裡出現的是矛盾的那個值（各 quote 之間不同的值）。加一個測試：答案和 quote 只共有小數字，不能觸發。 |
| 🟡 應修 | mvp_answer.py:145 | `cites` 的元素不是 dict 時會讓程式丟例外，不會回到 NOT_FOUND。 | 模型輸出 `{"not_found": false, "answer": "18 VDC", "cites": ["E1"]}`（小模型常見的偏差）時，`("E1" or {}).get` 丟出 `AttributeError`，`answer()` 直接崩潰，聊天流程中斷（已重現）。 | 不是 dict 的 cite 一律回 `out`（NOT_FOUND）。 |
| 🟡 應修 | mvp_answer.py:24, :46 | 規則 2 的接續只接受「別名＋填充詞」。補完整型號、或常見的口語說法都不會接上待答問題。決定 21 第 9 項原文是「客服補型號後系統記住上一題重答」。 | 已重現。待答問題存在時，`resolve("EVDR-N045CQ")`、`resolve("EV 那台")`、`resolve("我用 EV")` 都原樣回傳，沒有接上待答問題。檢索只拿型號去查，答案會變成手冊沒寫或答非所問，而且 `answer()` 回傳 `state={}`，待答問題遺失。 | 先拿掉所有別名命中的整段型號 token（例如 `[A-Za-z0-9-]+`），再判斷剩下的字；或者改成：剩下的字裡沒有疑問詞或數字就視為接續。為 EVDR-N045CQ 加測試。 |
| 🟢 可選 | mvp_answer.py:156 | 數字檢查也檢查答案中「從問題照抄」的數字，造成誤判手冊沒寫。 | 問「EV 48V 機種數位輸入電源範圍」，模型答「48V 機種的數位輸入電源是 30 ~ 53 VDC」，引用 p9。p9 原文沒有 48，結果回 NOT_FOUND，壓低 ≥90 % 回答率。這個方向是保守的，不會答錯。 | 允許數字出現在問題本身，或在 prompt 裡要求答案不要重述問題中的數字。 |

未檢查：corpus_v2 實際 chunk 的大小（禁止開啟，所以第一項在真實語料中的觸發頻率未量測）；真實模型的輸出格式；router 與 retrieval 的整合（目前沒有呼叫端）；eval/holdout*、index/、sealed 目錄。
