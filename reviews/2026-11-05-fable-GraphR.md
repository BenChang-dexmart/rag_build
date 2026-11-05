# Fable 規格挑戰：Graph-R（關係擴充）— 2026-11-05

## 結論

Graph-R 是「數據中台」投資，不是品質修正：現有量測裡沒有一題是因為缺參數、訊號、症狀、型號、跨手冊關係而失敗。可以做，但規格要誠實改成「擴充＋不退步」，六個項目砍成三個，程式可推導的先做、LLM 抽取後做、GPU 只在順路時跑一次。通過條件 a–d 之中只有 b、c 量到這階段的目標；a 的「≥ 300 條」用正規表達式就能達成，d 的「ai_dev ≥ 25/26」是現況水位，Graph-R 改不動它（唯一漏題是生成問題），實際上是退步門檻卻寫成目標。

## 證據

- ai_dev g2e 25/26。唯一不過的 rd-012：圖已經送進 dev-com-zh p25、dev-um-zh p17/p18，主張 [12]「Bit1=0 且 03-13≠0 …」正確，主張 [10] 把 Bit1 說成單獨決定 → 生成層把同一頁的兩句寫成互相矛盾。規格 Why 說「圖沒有這個依賴」是錯的歸因；加 param→depends_on 邊不會修它。
- dev_g3 g2e 漏 6 題：g3d-011/020 反問無型號（HEAD f944595 已修，g2f 重量）；g3d-010 引 dev-com-en p46、g3d-030 引 ev-ss-en p3（等價頁，新規則算過）；g3d-004 缺「操作命令 ON 時無法重設」條件（警報 reset→condition，Graph-1 範圍）；g3d-022 CAN-ID 加法（檢索已有 canopen p9，排序／生成問題）。沒有一題落在 Graph-R 五種新關係。
- index/lookup_v3.jsonl 已有：282 列內文提到別的參數編號、144 列含 Bit 欄位、1,377 列同時有物件索引（xxxxh）與參數編號。項目 1（depends_on）、2（訊號↔參數）、5（物件索引↔參數）大半可用程式從這些列推導，引文就是該列、頁碼已驗。
- 範圍／預設／單位本來就在 lookup_v3，事實路線（mvp4 lookup 分支）與 graph1.pages() 的 fallback 都已在用 → 項目 1 後半是重做。
- Graph-2 節點合併已把同一事實的中英版本合成一筆多來源 → 項目 5 的「中英同一節點」已做完，剩物件索引↔參數。
- spec_v3 已有 universe／spec，23 個型號 → 項目 4 的 family→model 免抽。
- 故障排除章節存在（約 120 份檔案含 troubleshooting／故障診斷；「馬達不轉」75 次、"no response" 約 1,100 次）→ 項目 3 是唯一有客戶面潛在增益的項目，但目前沒有任何題目或指標量它。
- 現有圖 2,417 條，param 當來源只有 9 條；link() 用子字串比對，pages() 每一跳掃全部邊、只給 4 頁 → 加一千多條參數邊會把參數頁擠進 4 個名額，推論題可能退步；這正是 c 要量的，但 c 要同時看 hit@all 與 hit@4。
- Graph-1 抽取一輪（27 份手冊）花了一整天加 615 條可疑邊審核與全面核對；Graph-R 項目 1–3 的頁數（參數 468 頁／段、故障排除約 120 頁）是 Graph-1 的兩倍以上，不可能在 DEMO 前完成，也不該搶 Codex。

## 下一步（誰、做什麼、怎麼量、何時改變方向）

順序（便宜、可量的先）：

0. 先量目標（agy text，現在就做，先於任何抽取）：寫 `eval/graph1/dev_g4.jsonl` 約 30 題可看開發題，只看手冊，五類各約 6 題：參數連動（bit 欄位、「僅當 X>0」）、訊號由哪個參數指定、只講症狀不講代碼、同族不同型號才適用、物件索引對參數。Codex brief 不放題目字句。基準：`offline_check.py` 只用圖在 dev_g4 的 hit@all／hit@4（現圖，預期很低）。這是唯一能量「Graph-R 有沒有用」的數字。
1. 程式推導邊（Codex，只動新檔 `graph_r.py` 與新 parts 目錄，不碰 graph1.py／reason.py 直到 DEMO pack 凍結後）：從 lookup_v3 列推 param→mentions→param、object→maps_to→param、signal→assigned_by→param（NET-IN 類列）；從 spec_v3 universe 推 family→has_model→model。引文＝該列，節點 id 對應 lookup_v3 的 `id`（L00001）與 spec_v3 的 product／model。量：c（ai_dev、dev_g3 不退步，hit@all 與 hit@4 都報）＋ dev_g4 離線。
2. LLM 抽取（Codex 逐手冊，agy image 抽樣）：只做兩種——症狀→可能警報／狀態／檢查（故障排除章節）、參數連動語意（bit 欄位、條件句）；每條引文程式驗頁。量：b（抽樣）＋ dev_g4 離線。
3. 線上（GPU）：不單獨為 Graph-R 開機；併入下一次本來就要開的 run（ai_dev、dev_g3、dev_g4、dev150）。封存題 g1／g2／g4 不跑。
4. docs/GRAPH_SCHEMA.md（Claude PM 寫）與 build report（Codex：每手冊邊數、丟棄數、標「無」頁數、git hash＋日期即版本；CSV 匯出十行程式，不設門檻）。

改變方向的條件：
- 步驟 1 之後 dev_g4 離線 hit@all 沒有明顯上升（例如 < 15/30）→ 代表問題不在邊的有無而在連結（link）或排序，停止抽取、先修 link。
- 步驟 1 或 2 讓 ai_dev／dev_g3 離線 hit@4 下降 → 不是砍邊，而是圖頁排序要分種類配額（警報鏈優先），修好再繼續。
- 步驟 2 抽樣錯誤率 > 2 % 且錯在「關係不在頁上」（引文有、關係是編的）→ 該關係型別全部重抽，不局部修。

## 規格修改（條文、日期、理由；過關門檻一律不動）

1. Why 段（2026-11-05，Fable）：刪「ai_dev rd-012 … a dependency the graph does not hold」，改為「rd-012 的依賴頁圖已提供，錯在生成層把同頁兩句寫成矛盾；Graph-R 不以它為動機」。理由：歸因錯誤會讓人期待 Graph-R 修 rd-012。
2. 目的句（2026-11-05，Fable）：加一句「本階段目標是關係完整度與可重用結構（數據中台），不是現有題目的分數；品質只要求不退步」。理由：和操作員原話一致，避免用 d 的分數評功過。
3. 項目 1（2026-11-05，Fable）：刪「range / default / unit taken from the existing lookup/spec index」，改為「參數節點 id 直接對應 lookup_v3 的 id，範圍／預設／單位不複製進圖」。理由：已存在且事實路線在用，複製是第二份真相。
4. 項目 1、2、5 合併為「程式推導邊」與「LLM 抽取邊」兩項（2026-11-05，Fable）：先從 lookup_v3／spec_v3 列推導（引文＝該列），LLM 只抽列文無法分型的語意。理由：282／1,377 列已含交叉參照，程式零審核風險；LLM 抽取量是 Graph-1 的兩倍以上。
5. 項目 4（2026-11-05，Fable）：family→model 由 spec_v3 universe 產生；applies_to 只在引文明確寫出型號時加，不解析註腳星號。理由：註腳解析錯會造成跨型號錯答（零容忍項）。
6. 項目 5（2026-11-05，Fable）：中英同一節點已由 Graph-2 合併完成，刪；保留「物件索引↔參數」並加規則「合併節點不得跨產品家族，除非來源是家族手冊（canopen／cia402）」，附測試。理由：3001h 在不同產品可能對不同參數，錯合併＝跨產品錯答。
7. 項目 6（2026-11-05，Fable）：「versioned export」定義為 build report 內的 git hash＋建置日期；不另做版本系統。理由：YAGNI。
8. 新增項目 0（2026-11-05，Fable）：agy 先出 dev_g4 約 30 題可看開發題（五類新關係），抽取前完成，離線 hit@all／hit@4 當本階段的進度數字（是否作為門檻由操作員決定）。理由：a–d 沒有任何一項量「新關係能不能把問題帶到正確頁」。
9. 條件 c 字句（2026-11-05，Fable）：明寫「hit@all 與 hit@4 都不低於改前，以 g2f 所用的圖為基準」。理由：擠占 4 個名額是最可能的退步型態，hit@all 看不到。
10. 條件 d 字句（2026-11-05，Fable）：加「不為 Graph-R 單獨開 GPU；併入下一次 run；封存 g1／g2／g4 不跑」。理由：g4 只能用一次；GPU 成本。
11. 工作規則（2026-11-05，Fable）：DEMO pack 凍結前 Graph-R 只能在新檔案工作，不改 graph1.py／reason.py；DEMO 不含 Graph-R。理由：同檔單一實作者規則、DEMO 11/8 截止。

## 要操作員決定的事

1. 條件 a「param source edges ≥ 300」：用正規表達式從 lookup_v3 就能達到 282＋，門檻量不到抽取品質。要不要改成分開報「程式推導／LLM 抽取」各自的數字，門檻只設在 LLM 抽取邊的抽樣錯誤率（b）？
2. 條件 d「ai_dev ≥ 25/26」：這是現況水位，唯一漏題是生成問題，Graph-R 改不動；生成變動（rd-002 已發生過）就可能掉到 24 而與圖無關。建議改為「不低於 g2f 同題數字，任何下降逐題說明」——這是通過規則，由您決定。
3. 新開發題 dev_g4 的離線命中要不要設成門檻（例如 ≥ 20/30），還是只報數字？
4. 確認 Graph-R 不進 11/9 DEMO、不跑封存題，Codex 在 DEMO 凍結前只能做新檔案的工作（否則 Graph-R 等 DEMO 後再開工）。
