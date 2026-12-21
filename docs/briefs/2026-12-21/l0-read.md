# L0：88 張附表對 PDF 頁圖（claude_2，2026-12-21，看到結果前寫定）

線：兩位讀者都判無差異 88／88。任一位標差異的表由 PM 指派第三位對頁圖裁決；成立就要修，修完只重讀改過的表。
材料：`/data/Dexmart/rag/gpu_job/fix-round/attach88/`（每表一檔＋`index.jsonl`）；PDF 在 `/data/Dexmart/rag/驅動器手冊2/驅動器手冊/`。
每張表都要把 PDF 頁轉成圖來看（長表跨頁就看全部頁），先自己看圖，再看附表；`index.jsonl` 的 `left_out` 最後才看。
逐項判斷：
1. `cells`：表頭每一格、資料每一格與頁圖相同（長表依規格只附表頭與頁碼，只對表頭與頁碼）。
2. `identity`：看附表的人能不能知道這是哪張表、哪個物件、哪個機種；頁圖上印的識別文字都在（識別文字印在表的正上方、而不在格內，算有帶出）。
3. `title`：標題是這張表的標題，不是隔壁表或另一種視圖的。
4. `notes`：表前、表後屬於這張表的適用機種、條件、註記都在，也沒有混入別張表的文字。
5. `upper_note`：同一節較上層的說明會改變這張表某個值的意思、但附表沒帶出（照規格可以不帶，仍要列出並寫會誤導到什麼程度）。
每表一行：{"file","page_viewed","cells","identity","title","notes","upper_note","diff":true|false,"severity":"wrong_value|missing_identity|missing_condition|cosmetic|none","detail"}；`detail` 寫自己看到的內容，不得用腳本預設判決。1–4 任一項不符（單純排版除外）→ diff=true。
