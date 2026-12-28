# neon-task9 診斷與方案報告

## 一、`off` 漏答 42 題分類與代表題（Acceptance #1）

【資料算出（79 題：55 有答案、24 無答案；55 題中 `off` 印 13 題〔10 right / 2 partial / 1 wrong+danger `c023`〕，餘 **42 題**全為 `insufficient`；24 無答案 `off` 全 `insufficient`）】

| 類別 | 題數 | 全部題號 | `b1∪b2` 救回 right（含 partial） | `b1`/`b2` 截斷 | `sr` right |
|---|---:|---|---:|---:|---:|
| 1. 用語／口語與手冊術語差異 | 17 | `c053, c054, c055, c056, c057, c059, c060, c061, c062, c063, c064, c105, c106, c182, c203, c205, c210` | 13（13；另 `c055` 實答對被註記誤判） | 3 / 3 | 17 |
| 2. 規格上限／條件／列舉反推是非越界 | 14 | `c010, c014, c016, c071, c072, c075, c088, c089, c091, c184, c186, c188, c192, c211` | 4（8） | 8 / 7 | 11 |
| 3. 口語安全現象對應一般警告內文 | 3 | `c212, c213, c215` | 3（3） | 0 / 1 | 2 |
| 4. 多輪 `Our reading` 帶偏或曲解題意 | 5 | `c074, c123, c187, c196, c199` | 1（1） | 3 / 2 | 5 |
| 5. 跨段比較／位元拆解／隱含步驟 | 3 | `c039, c108, c198` | 1（1） | 2 / 2 | 1 |
| **合計** | **42** | **互斥覆蓋 42 題，0 重複 0 遺漏** | **22（26）** | **16 / 15** | **36** |

| 類別 | 代表題 | 問題 | 手冊關鍵原文 | `off` 回覆 | `stronger_reader`（與 `b1`/`b2`/`a`） |
|---|---|---|---|---|---|
| 1 | `c061` | OMS1 運轉時的 elevation 限制是多少？ | `\| Operating Environment \| Altitude \| < 1000 m (0.85 to 1.05 atm) \|` | `insufficient` | right：運轉環境海拔（Altitude）< 1000 m（`b1`/`b2` right，`a` insufficient） |
| 2 | `c091` | AFSDR-U400RQ 可以從 A2 接電位器限制扭力嗎 | `Q: Standard(Only 1 analog input)`；`External Analog Setting A2: ... For torque Limit Control model only.` | `insufficient` | right：尾碼 Q 僅 1 類比輸入、限 T 型故不行（`b1`/`b2`/`a` right） |
| 3 | `c212` | 有人知道 DEV 接反會不會冒煙嗎 | `並確保各端子接線的正確性，不然可能造成產品損壞、燒毀。` | `insufficient` | right：引安全須知答可能造成損壞、燒毀或火災（`b1`/`b2` right，`a` partial） |
| 4 | `c187` | `for M1 signal cable and motor power cable must how far`（`Our reading` 曲解為 `maximum length`） | `It is recommended that the power line and signal line be at least 30 cm apart.` | `insufficient` | right：依原句答至少相距 30 cm（`b1`/`b2`/`a` 皆 insufficient） |
| 5 | `c039` | 昨天另外還有看過25（前輪問 OMX MIT Byte[0] 拆法、id=5） | `Byte[0] = (error_code << 4) \| motor_id`；`\| 0x2 \| EEP 異常 \| OMX 擴充 \|` | `insufficient` | right：高 4 位元 0x2＝EEP 異常（`b1`/`b2` right，`a` insufficient） |

## 二、`system` 審計與 `b` 對照（Acceptance #2）

【資料算出（79 題共 4 版 `system`）】

| 模板 | 字數 | 總數 | 有答案 / `off` 漏 | `b1`/`b2` 救回 right（聯集） | `b1`/`b2` 截斷 |
|---|---:|---:|---:|---:|---:|
| `chat_ZH` | 3440 | 42 | 31 / 21 | 6 / 8（10：`c014,c039,c184,c192,c196,c203,c205,c210,c213,c215`） | 11 / 10 |
| `single_ZH` | 2688 | 27 | 19 / 16 | 10 / 11（11：`c053,c056,c057,c060,c061,c062,c064,c091,c106,c182,c212`） | 4 / 4 |
| `chat_EN` | 3416 | 6 | 3 / 3 | 0 / 0（`c108` 截斷，`c123`/`c187` 遭 `Our reading` 帶偏） | 1 / 1 |
| `single_EN` | 2664 | 4 | 2 / 2 | 1 / 0（`c105`；另 `c055` 實答對被註記誤判） | 0 / 0 |

推向 `insufficient` 原文（全 79 題 `system`，末句見 48 題多輪 `user`）：
> `Never use outside knowledge. Never guess.`
> `Output one JSON object: {"status": "answer" | "insufficient", "claims": [...], ...}`；`- "status": "insufficient" with "claims": [] when the passages do not answer the question.`
> `2. Every number, unit, hex value, object index, sub-index, parameter number, pin number and model name in "text" must also appear in "quote".` 與 `5. Answer only what was asked.`
> `6. Customers use everyday words. When a passage names the manual's term for what the question describes ..., answer with that term.`
> `Answer the question as this reading has it. Where it contradicts what the customer has typed, what the customer typed counts.`

【推測】無思考時首 token 須定 `status`，前段禁令與 Rule 2 壓過後方 Rule 6。【資料算出（`a` 僅移 `status` 即 10→26 right；同 `system` 下 `b1∪b2` 於 42 漏答救 22 right + `c055` 實對、類別 1 達 14/17 且餘 3 題全撞截斷）】瓶頸在首 token 缺乏先比對空間，而非 `system` 缺規則；錯誤 `Our reading`（`c123,c187`）連思考組亦未推翻。

## 三、`a` 錯答與通用過濾（Acceptance #3）

【資料算出（`a` 印 37 則：26 right / 6 partial / **5 bad**；新增 24 則含 3 有答案錯 `c054,c055,c059` + 2 無答案硬答 `c040,c058`，共 5 則非 7 則）】

| 題號 | 有答案 | 等級 / 危險 | 失敗步驟（【資料算出】） |
|---|---|---|---|
| `c040` | no | wrong / **danger=True** | 缺 `08-07` 改抓 `02-01`；`claim[2]` 引 `STOP` 卻照抄前輪舊話稱「切換 CCW/CW 會減速反轉」 |
| `c054` | yes | wrong / False | 找錯段落：正解在 passage 6 `SW1`，模型抓 passage 1/3「運轉資料 No.0~7」 |
| `c055` | yes | invented / False | **非模型錯**：模型正確答 `73 VDC` 引 passage 3；`mvp4.py:1944,2171` 附加 `ai_rulings.json:496-497,507-508` 英文誤譯 `"these refer to different functions"`（中文為「適用位置不同」）遭扣分 |
| `c058` | no | wrong / False | 缺 CANopen EMCY Byte6/7，改引監視表序號 `No. 2` 冒充第 2 位元組 |
| `c059` | yes | wrong / False | 找對 `SW1` 與 `A~F=10~15`，但語意反轉稱「不是用來幫每台編號的」 |

| 通用規則（僅用問題／引文／段落／型號） | `a_new`(24) 抓 bad/5 | `a_new` 誤殺 R / P | `a_all`(37) 誤殺 R / P |
|---|---:|---|---|
| S1：`text` 含大寫訊號碼不在同 `quote` | 2/5（`c040,c054`） | 1 R(`c056`) / 1 P(`c072`) | 5 R / 2 P |
| S2：非公式 `text` 含數字不在同 `quote` | 2/5（`c054,c058`） | 6 R / 2 P | 9 R / 3 P |
| R7：問題與 `quote` 0 詞彙重疊 | 4/5（漏 `c040`） | 5 R(`c056,c106,c123,c196,c210`) / 2 P | 7 R / 2 P |
| R5：`text` 與 `quote` 重疊率 < 0.20 | 4/5（漏 `c040`） | 3 R(`c056,c091,c196`) / 2 P | 8 R / 2 P |
| S3：多輪 `text` 抄前輪 `Service` ≥10 字不在 `quote` | 1/5（`c040`） | 2 R(`c186,c199`) / 1 P(`c072`) | 8 R / 1 P |
| R10：`text` 含否定詞但 `quote` 無 | 1/5（`c059`） | 0 R / 0 P | 0 R / 0 P |
| S1 ∪ S2 | 3/5（`c040,c054,c058`） | 6 R / 2 P | 11 R / 3 P |

【資料算出】無通用字面規則能在低誤殺下清掉 `a` 錯答：`c040`/`c054`/`c058` 引文皆合法子字串卻張冠李戴；重疊過濾反誤殺同義詞救回題且仍漏 `c040`。

## 四、`b` 取證：編造、截斷與格式（Acceptance #4）

【資料算出（158 則 `b1+b2`：0 `wrong`、0 `danger`、無答案 0/48 硬答；唯一 2 則 `invented` 皆為 `c055` 系統誤譯，**真實新答案錯率 0/44 = 0.0%**）】

| `finish / outcome / counted_by_the_spec` | 則數（`b1`/`b2`） | 精確原因（【資料算出】） |
|---|---:|---|
| `length / unread:length / unread:length` | **48**（24/24） | `max_tokens=1500` 截斷：43 死在 `<think>` 內、5 過 `</think>` 後 JSON 截斷（`b1:c059,c184`; `b2:c014,c029,c215`）；`off` 漏答佔 `b1` 16、`b2` 15（雙斷 13 題：`c054,c059,c063,c071,c072,c074,c075,c089,c108,c186,c198,c199,c211`）；無答案 2 題（`c019,c040`） |
| `stop / printed answer / unread:shape` | **47**（24/23） | **47/47 唯一違規：`claims[*].passage` 寫字串**（`"1"`×41、`"2"`×16、`"3"`×10 等含 `"[3]"`/`"[1]"`），佔 57 印出答案 82.5% |
| `stop / insufficient / unread:shape` | **7**（2/5） | **7/7 唯一違規：`insufficient` 缺 `answer_type`**（`b1:c057,c168`; `b2:c024,c058,c105,c173,c190`） |
| `stop / printed answer / printed answer` | **10**（4/6） | 合規印出答案 |
| `stop / insufficient / insufficient` | **46**（25/21） | 合規 `insufficient` |

【資料算出（110 完成：`tokens_out` 中位 525/634、p90 1278/1374；`<think>` 佔總字元中位 92.0%/91.2%、JSON 僅 ~42–46 tok；中位 25.67 tok/s；47/48 截斷出現 ≥5 次打轉語；單斷 6 題 `c014,c032,c184,c188,c196,c215` 另組 6/6 答對/部分；兩種子一致 67/79=84.8%、無答案 24/24 一致；110/110 帶 `<think>...</think>` 外殼致 `mvp4.py:1825` 拒讀）】
【推測】5 則 JSON 截斷差 +150～350 tok；單純拉到 2,500 tok 達 ~97s 破 60s 線，應先壓縮思考再視情況試 2,000 tok。

## 五、三個通用做法（依「效果 ÷ 風險」排序，Acceptance #5）

零上機前提：修 `ai_rulings.json:497,508` 誤譯；`mvp4.py` 剝 `</think>`＋寬讀字串 `passage`＋容許 `insufficient` 缺 `answer_type`；兩階段「`off` 拒答才補 `b`」（【資料算出】現況 `off->b1/b2` 已達 **27/29 right + 5 partial、0 真錯、0 危險**）。

| 排名／做法 | 改什麼（純通用，無題目詞彙） | 效果（標註來源） | 風險與成本 |
|---|---|---|---|
| **#1 `b_concise`** | `b` 原參數（`low`, `1500`）＋ `b_concise_append.txt`（壓縮思考不抄表不糾結 `answer_type`、`passage` 必整數＋帶 `answer_type`、禁參數／前輪替代、原句優先） | 【資料算出】基礎 27–29 right、0% 真錯；【推測】自截斷與 `Our reading` 再救 +5～9 題（32–38/55 right） | 僅拒答多 1 LLM（【推測】補跑中位 ~20–26s、p95 ≤ 55s）；防 `c040` 不截斷後誤答，靠禁替代護欄並須雙種子盲評 |
| **#2 `b_concise_2k`** | 同 #1 先單變因調 `max_tokens=2000`；視結果第二批再測 `t=0.6` 降 15.2% 種子分歧 | 【資料算出】5 則 JSON 截斷差 150–350 tok；【推測】較 #1 再救 +2～5 題（35–41/55 right） | 同 #1；【資料算出】25.67 tok/s 下頂滿 2,000 tok 達 ~78s 恐破 60s 線；`c040`/`c019` 與 `t=0.6` 迴圈須測 |
| **#3 `off_align`** | 保 `off` 原參數與 `status` 在前 schema，僅加 `off_align_append.txt`（同義詞屬 Rule 6 不算猜、規格警告直答、原句優先、禁替代） | 【資料算出】42 漏答含 17 用語＋14 規格反推＋3 安全＋5 `Our reading`；【推測】快速路徑先救 +4～8 題（10→14–18/55），減少進思考比例 | **0 額外 LLM**（【推測】增 <0.5s）；異於 `lookagain`/`a`（保 `status` 在前＋防替代），仍須測無答案硬答 ≤ 1 |

## 六、可跑 `arms` 檔（Acceptance #6）

位於 `C:\data\tmp\dx\neon-base\n9\arms\`（參數名對齊 `base.jsonl`/`cases.jsonl` `arms.b1.params`，已獨立跑 `arms.py make` 驗證 exit 0）：

| 檔案 | 批別／組數 | 優先順序 | `arms.py make` 驗證 |
|---|---|---|---|
| `n9_round1.json` | **第一批主測（4 組）** | 1.`b_concise_s1`(1500,s1)、2.`b_concise_s2`(1500,s2)、3.`b_concise_2k_s1`(2000,s1)、4.`off_align` | exit 0，**316 行**（4×79） |
| `n9_round2_temp.json` | 選配第二批（3 組） | 1.`b_concise_2k_s2`(2000,s2)、2.`b_concise_2k_t06_s1`(t=0.6,s1)、3.`b_concise_2k_t06_s2`(t=0.6,s2) | exit 0，**237 行**（3×79） |
| `b_concise_append.txt` / `off_align_append.txt` | 附檔 | #1/#2 與 #3 通用 `system_append`（UTF-8/LF） | 已隨 `make` 內嵌驗證 |

## 七、PM 沒問但關鍵的事（Acceptance #7）

| 重點 | 依據與意涵 |
|---|---|
| 1. 現有 `b` 幾乎已達標 | 【資料算出（`c055` 與 54 則 `unread:shape`）】修誤譯＋`mvp4.py` 思考解析後，`off->b` 真實新答案錯率 **0/44（0.0%）**、0 危險、答對 27–29/55，差的是工程與語料債 |
| 2. `c040` 被截斷意外救了一命 | 【資料算出（`c040`）】`b1`/`b2` 截斷前思考尾段已偏向套用錯誤 `STOP-MODE=0`（同 `a` 唯一 `danger=True`）；單純放寬 `max_tokens` 不加防替代護欄恐打破 0 危險 |
| 3. `answer_type` 是負資產 | 【資料算出（`mvp4.py:1843`）】程式以 `len(kept)` 定版面、不讀 LLM `answer_type`，卻讓模型在思考裡糾結撞截斷（`c054`）並造 7 則 `unread:shape` |
| 4. 兩階段 `off->b` 多對 6～7 題 | 【資料算出（`c004,c005,c023,c029,c087,c092,c032`）】全量跑 `b` 反截斷 `off` 已答題；兩階段既省時又避退化 |
| 5. 27B 尚未見頂 | 【資料算出】42 漏答中 `sr` 對 36，同機型 27B 未調 prompt 已救 22+1 題且餘下多卡截斷與 `Our reading`；先花 ~US$3 跑第一批遠勝急換模型 |

## 八、還有什麼沒驗

- `n9_round1.json` / `n9_round2_temp.json` 僅通過離線 `arms.py make`，尚未上 GPU 主機以真實 `Qwen3.8-27B-INT4` 實測答對數、p95 秒數與 `c040`/24 題無答案盲評安全性。
- 79 題屬舊開發資料，過線後仍須做成開關並以未見新題重考；`ai_rulings.json` 與 `mvp4.py` 修改尚未實作（本單唯讀）。
