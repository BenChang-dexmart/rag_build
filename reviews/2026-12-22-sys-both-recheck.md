# sys-both 短複審（2026-12-22，reviewer）

範圍：35147f9（移除 both_given 與 kept）與合併 15d7f53。**判定：PASS，可以合併。**

- `both_given`、`kept` 無殘留呼叫；合併 tree 與 `git merge-tree` 重算結果 a553b79 相同。
- 12 個測試檔全過（test_both_values 111、test_conflicts 20 等）。
- 移除後只有 ds2-030、mvp3-081、mvp3-089、mvp3-136 改變；前三題重複列一次，第四題補上同頁另一規格，不誤導。G5 400 題無變化。
- 沒檢查：重放由作者產生、未重跑；未上真主機；新測試在舊版會失敗是讀程式推得；M1、DEV 的 PDF 值沿用作者核對。

另列（既有，不阻擋）：EV K045CQ／K045CQE 兩型都可用 12 V 與 24 V，規格書第 1、2 頁支持現行註記；`corpus_v3/ai_rulings.json:1991`、`:2057` 寫「K045CQE is 24 VDC, 350 W」與頁面不符，等手冊換版時一起改。
