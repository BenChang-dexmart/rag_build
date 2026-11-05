# Fable 決定：Graph-R 稽核條件 b 未過，下一步 — 2026-11-05

## 結論

錯誤全部是程式規則的系統性類別，不是隨機雜訊；每一輪隨機抽樣只會「再發現一個類別」，修一類、漏一類。下一步不是再抽一次，而是：先把兩個已知類別用規則修掉並加「全母體不變量」測試（程式查全部邊，不靠抽樣），再做一次新鮮的 100 條分層稽核當終審。項目 2（LLM／表格抽取）79/79 沒有錯，不用重抽；項目 1 的小型別（depends_on、assigned_by、mentions、has_model）是失敗集中處，終審配額往那裡放。型別連續兩輪修不好就不產出該型別（記在 build report），不再無限迴圈。

## 證據

- 第 1 輪（100 條，修前）：9 錯全在項目 1 — maps_to 7/7（canopen 章節產品錯 4、「格式由 02-14 設定」當 maps_to 3）、assigned_by 2/5（訊號＝參數名稱）。項目 2 五型 79/79 正確。
- 修 1 後第 2 輪（45 條，只抽 maps_to／assigned_by／depends_on）：maps_to 20/20 正確；assigned_by 3/10 錯，同一類：`1400h NET-IN` 列的描述有兩句「由 09-01 ~ 09-15 指定功能」「邏輯極性由 09-16 設定」，規則把整列提到的參數都當 assigned_by 目標（graph_r.py `targets += mentioned_params`，沒限定在含「assigned／指定」的子句）；depends_on 1/15 錯：`050Eh —depends_on→ 05-15`，050Eh 是 05-15 自己的暫存器，物件迴圈沒有像參數迴圈那樣排除 `source_params`。
- 母體核對（index/graph_r.jsonl 17:12，fix2 已落地）：assigned_by→09-16 共 5 條（bvp/dev-com-en/zh、lc1-com）＝ 94 條的 5.3 %；depends_on 自指（物件同時 maps_to 同一參數）共 4 條（050Eh／410Eh→05-15，dev-com-zh、lc1-com）＝ 171 條的 2.3 %。兩類修掉後，已知系統性錯誤為 0。
- 抽樣為什麼收斂慢：項目 1 的 2,398 條邊來自少數規則；protocol depends_on 84 條只來自 44 個表格列、param depends_on 87 條來自 44 段引文、assigned_by 94 條來自 82 列。每型只抽 5–10 條，看不見 5 % 的型別錯誤；但同一類錯誤可以用程式對全母體查到。
- 第 1 輪 bit_meaning 25/25 正確且 0 筆串接文字，證明 commit 6981fb9 的修正先於抽樣；項目 2 自此未改動。
- 審核員 🟡（註記內 hex 產生 14 條 maps_to）由 fix2 處理，graph_r.py 17:11 已更新；fix2 的 Codex 回報尚未看到。

## 下一步（誰、做什麼、怎麼量、何時改變方向）

1. 等 fix2 回報；rag-reviewer 只驗一件事：母體內「hex 只出現在註記」的 maps_to＝0。
2. Codex（gpt-6.1-sol high；只改 graph_r.py、test_graph_r.py，重建 index/graph_r.jsonl 與 export）fix3，兩條規則修正＋三條全母體不變量測試：
   - assigned_by 目標只取「含 assigned／assign／指定／分配 的那個子句」裡的參數（沿用 `_object_parameter_refs` 的子句切法）；其他子句的參數只保留原本的 depends_on。
   - 物件迴圈排除 `source_params`（自己的參數 id），同參數迴圈。
   - test_graph_r.py 對 build() 全部輸出斷言：(i) 沒有 depends_on／mentions 的 dst 等於來源列自己的參數；(ii) 沒有 assigned_by 的 dst 不在 assign 子句內；(iii) 沒有 maps_to 的 hex 只在註記內。這三條是母體檢查，不是抽樣。
   - 回報：各型邊數前後、`graph_r.py --offline --combined` 與 `graph_r2.py --offline` 三組 hit@all／hit@4 逐 ID 無損失（基準 ai_dev 19/18、dev_g3 20/19、dev_g4 16/13）、pytest 三檔。
3. rag-reviewer 驗 fix3（一次）。
4. 終審稽核（agy image，第 3 輪）：從現圖新抽 100 條，固定 seed，排除第 1、2 輪抽過的邊（同 doc_id、page、src、dst）。配額：maps_to 25、depends_on 25（protocol 來源 10，其中 canopen-en/zh ≥ 4；param 來源 15）、assigned_by 15、mentions 10、has_model 5；項目 2 共 20（bit_meaning 6、may_indicate 6、effective_when 4、combined_with 2、check 2）。
   - 計算：錯誤率依規格 b 以 100 條整體計（≤ 2 條錯）；每型另行回報，不當門檻。
   - 稽核員只看 PDF 頁圖判 fact 與 text，不看 corpus 文字。
5. 改變方向的條件：
   - 終審整體 ≤ 2 錯且沒有任何一型 ≥ 2 錯 → b 達成，進 c／d。
   - 某一型 ≥ 2 錯 → 只重做那一型：規則修正＋該型新抽 20 條；整體 100 條不重抽。同一型第二次仍 ≥ 2 錯（即第 4 輪）→ 該型不再產出（build 不 emit、build report 記「未抽取：原因」、coverage 照 a 分開回報），其餘型別用上次終審數字結案。
   - 錯誤跨三型以上且不是同一類 → 停，回報操作員，不再修。
   - 離線 hit@4 任一組下降 → 依既有規則：種類配額，不砍邊。
6. 停止條件：最多再兩輪稽核（第 3 輪終審＋必要時單型 20 條）；之後不論結果結束稽核迴圈，寫 Result。

## 規格修改（條文、日期、理由；過關門檻不動）

1. 「Change course (Fable)」段補一句（2026-11-05，Fable）：「稽核抽樣前，程式先對全母體跑不變量檢查（自指、子句外目標、註記內 hex）；終審抽樣排除已稽核過的邊；同一型別連續兩輪稽核錯誤 ≥ 2 條則不產出該型別並記入 build report」。理由：系統性錯誤用程式查比抽樣便宜且完整；排除舊邊避免修正只貼合可見樣本；明定迴圈上限。
2. 條件 b 的量法說明（不改門檻，2026-11-05，Fable）：「錯誤率以終審 100 條整體計算，每型數字另報」。理由：規格原文即整體計，寫明避免爭議。

## 要操作員決定的事

1. 型別連續兩輪失敗就不產出（上述第 5 點）會縮小交付範圍（例如 assigned_by 若再失敗就沒有「訊號由哪個參數指定」的邊）；這是我的決定，請確認可以接受。
2. 終審 100 條整體 ≤ 2 錯是硬門檻；若剛好 3 錯且三條同一類（可一條規則修），我會視為「該型重做」而非整段失敗——這是對通過規則的解讀，請確認。
