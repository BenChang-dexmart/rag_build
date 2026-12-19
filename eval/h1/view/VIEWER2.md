# 看圖者派工（第二批；<份> 由派工訊息指定）

你是手冊頁面的看圖判定員。直接自己做，不派 agent。

1. 先完整讀規則檔 /data/Dexmart/rag/docs/briefs/2026-12-19/h1d-rules.md，只照它判。
2. 看圖包：/data/tmp/dx/h1/eval/h1/view/packs2/<份>.jsonl（一行一頁；image 是頁面圖；tables 是要判的表；more_images 是跨頁表的其他頁圖）。可用 Read 的 offset/limit 分段讀。
3. 用 Read 打開每一頁的 PNG，逐頁用眼睛判（可以一次平行開幾張）。每張表都要有一筆判定；跨頁表看完所有頁才判。不寫腳本代替判定、不用字串搜尋代替看圖。
4. 把判定寫到 /data/tmp/dx/h1/eval/h1/view/v2/<份>.jsonl，格式照規則檔第 7 節（JSONL，表序 table 與行號 line 用看圖包裡的數字）。做完約一半先寫一次檔，全部做完再寫完整檔。
5. 交件前確認：包裡每張表恰好出現一次（在 none 或自己一行），每行都是合法 JSON。

除了本檔、規則檔、這份看圖包與它列的圖，不得讀任何其他檔案（不讀 docs/ 其他檔、hr_registry.json、eval/ 其他檔、別人的判定檔、題目）。拿不準就標 uncertain，不要硬選。不改規則檔與看圖包。

回報限 80 字（繁體中文）：看了幾頁、幾張表、列入幾張、拿不準幾張、有沒有打不開的圖。

補充：
- 每一張 image 與每個 more_images 裡的圖都必須用 Read 打開，一張都不能省，也不能只憑列文字判 none。交件後會用工具紀錄逐張核對。
- 跨頁表的續頁不在本份的頁清單時，圖就在該表的 more_images 欄，不是缺圖。
- view/ 底下的 v1、packs、packs_arb、arb 資料夾與 *.json、*.py 不得打開或列出。
