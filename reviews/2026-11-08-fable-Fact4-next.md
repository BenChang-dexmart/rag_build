# Fable 決定：Fact-4 卡關下一步（206 回歸 q6h4-030）— 2026-11-08 05:30 台灣時間

依據：`docs/MILESTONES.md` Fact-2 回歸規則、Fact-3 item 1、Fact-4 規格與 Result（11/8）；`docs/TASKS.md` Fact-4；rag-post 4a387df `mvp4.py`（`check()`、`revision_pairs()` L713–740、`filter_revisions()`、`notes()`、`recheck --full`）、`gpu_fact4.sh`、`corpus_v3/src/*.md` 標註、`corpus_v3/ai_rulings.json`；`gpu_job/fact4/summary.json`、`fact4.log`、`dev/answers.jsonl`（練習題，非封存）；封存檔只讀 id／verdict／error_type／layer／cause／generic_mechanism（`/data/hw1-sealed/fact4/`、`/data/mvp9-sealed/fact4/`）。沒讀任何封存題目或回覆文字。

## 結論

1. **q6h4-030 的原因是 Fact-3 item 1 的一條例外，不是標籤、不是檢索**：`revision_pairs()` 第 721 行——引文那列只要帶 `[手冊不一致]`／`[手冊疑似錯誤]`／`[待確認]` 就不做「新版贏、刪舊版句」。q6h4-030 引的 ev-ss-en p7 那列同時帶 `[中英版不一致]`（zh 較新）和 `[手冊不一致：方向印反]`，所以舊版（印反的）句子留在新版句旁邊；C1 時模型寫成「英文版說…」評審算對，這次寫成直述句就成了 wrong_value。例外在語料裡只擋到 3 列（dev-com-zh p15、ev-ss-en p7、ev-ss-en p15），三列都是「舊版那格自己也被標錯」——這正是更該刪的情況，例外方向反了。**修法：拿掉第 721 行這條例外**（newer_flagged 與 decision 26 ruling 的檢查照舊）。一行刪除、純後處理，可用 `recheck --full` 在已存的 LLM 輸出上離線量，**不用開 GPU、不用新盲測**。
2. **週一報告**：F3 第一分 224／231＝97.0 %、確認錯誤 0、高風險錯誤 0——過關數字達到（內部代理；上線仍要 23.7 的真實客戶題影子期）。Fact-4 整體在 GPU 那次**未通過**（206 新增 1 題高風險錯誤），修正與離線重查結果列在旁邊；F2 修正後 96.2 %（第一分 92.9 % 永久）；DEMO 維持 c4ee2ec。
3. **F3 的 3 題核對誤擋現在不修**：F3 已達標、每題 0.4 %、核對刪題 3／231＝1.3 % 未到規格的 2 % D9 觸發線；依 F3 失敗設計的規則只能在下一個盲測集量，週一前沒有。記為 Fact-5 候選（下表）。

## 證據

| 項 | 數字／位置 |
|---|---|
| F3 第一分 | 224／231 答、0 確認錯誤（A 1 錯→C 判對，2/3）、高風險 88 題 0 錯；不答 7：核對 3、LLM 3、路由 1；尺寸題 0 |
| F2 修正後 | 203／211＝96.2 %（C1 196）、0 確認錯誤；5 題尺寸不答＋q8h9-026 轉答 |
| dev150 | 150／150、0 錯、21 題措辭變、判決 0 變 |
| 206 | 198／206（基準 200，±2 噪音內）；q3h1-012 答→不答（LLM 把表頭與資料列拼成一句引文，context 相同＝LLM 變異）；q3h2-027 仍答但不完整；**q6h4-030 correct→wrong_value，A/B/C 三評審一致，高風險接線** |
| q6h4-030 層級 | layer_trace：top-10 同集合（7/8 名互換，非 gold）；同兩句 claim、同引文、dropped 空；差別只是 claim 2 措辭由「英文手冊寫…」變直述 |
| 語料那列 | `ev-ss-en.md:388`：`[中英版不一致：zh p6 = pin 2 TXD / pin 3 RXD；en p7 = 反]` ＋ `[手冊不一致：description and signal direction appear reversed]`；`NEWER["ev-ss"]="zh"` → en 是舊版 |
| 程式 | `revision_pairs()` L721 `if re.search(r"\[(手冊不一致|手冊疑似錯誤|待確認)", line): return []` → Fact-3 item 1 不觸發；`check()` 本來就不看標註 |
| 例外影響範圍 | 舊版側帶配對標註的列：bvp-com-zh 24、dev-um-zh 12、m1-um-zh 2、dev-com-zh 28、ev-ss-en 15；其中同時帶旗標的只有 3 列（dev-com-zh p15 手冊不一致；ev-ss-en p7 手冊不一致、p15 手冊疑似錯誤） |
| decision 26 ruling | `ai_rulings.json` 對 ev-ss-en p7 兩列有 ruling（DOCUMENT_INFERENCE_HIGH_RISK，「pin3 應為 Drive RS232 RXD (I)」）；PH-5 只把它渲染成提醒句，claim 本身仍直述印錯值 |
| 旗標列在 dev150 的出現 | 120 題答覆中 3 題（mvp3-084／-111／-125，手冊疑似錯誤）引到旗標列，皆單一 claim＋提醒句，判對 → 「一句＋提醒」評審接受；只有「兩句互相矛盾都當事實」才被判錯 |
| 離線重查可行性 | 四組 `answers.jsonl` 都存 `chunk_ids`（10）與 claims／dropped；`recheck --full` 重跑 `answer()`（含 `filter_revisions`）。缺的是本機沒有 `index_fact4/chunks.jsonl`（`rag-post/index_mvp3` 仍是指向凍結 DEMO 索引的 symlink，chunk_id 在 26 頁改標籤後已變）。`ingest.ingest()` 只用 stdlib，筆電可只建 chunks.jsonl（不嵌入），`gpu_fact4.sh` L132–139 就是這樣指 INDEX |
| F3 核對誤擋 3 題 | q9h12-040 跨頁拆成兩列的表格列（另一段 dev-com-en 同句在一列）；q9h13-010 claim 寫 `h` 後綴、引文印裸數字；q9h13-028 物件索引只在 section heading。LLM 3 題：q9h11-057 引文逐字在另一段（指錯段號）、q9h10-081 引了段落標題包裝行、q9h10-048 答到鄰欄 |

## 下一步（誰、做什麼、怎麼量、何時改變方向）

| # | 做什麼 | 誰 | 怎麼量 | 何時改變方向 |
|---|---|---|---|---|
| 1 | 本機建 `rag-post/index_fact4/chunks.jsonl`（只 `ingest`，不嵌入，不碰 `index_mvp3` symlink）；`mvp4.py recheck` 加 `--index` 參數（或 env）指向它 | Codex dev（gpt-6.1-sol high） | 1,850 chunk；四組 `answers.jsonl` 的所有 chunk_id 都解析得到（缺 0） | 有 chunk_id 解析不到 → 語料與 4a387df 不一致，停，回 PM 查 commit |
| 2 | 刪 `revision_pairs()` L721 的舊版側旗標例外（`newer_flagged`、`ruling()` 檢查不動）；測試：正例 ev-ss-en p7 型（舊版列有旗標＋新版贏家句在 → 刪舊版句、留 surviving_pair 提醒）；負例：旗標在新版側 → 留；沒有新版句 → 留；bvp-ss 同版 → 留 | Codex dev＋rag-reviewer | eval/fact3 既有 25 測試仍過＋新測試 | — |
| 3 | `recheck --full` 四組：206、F2（修正後）、F3（只作「修正後」參考，第一分不變）、dev150；印 changed／gained／lost 題號 | Codex（輸出留在各封存樹內，程式已強制） | 預期：lost 含 q6h4-030 的舊版句，其餘變動 ≈ 0；每組列變動數 | 變動 > 5 題或任何 gained → 規則影響超出預期，rag-reviewer 先看再評 |
| 4 | 變動的封存回覆 → 兩位獨立 sealed-judge（Eval-2：未變回覆沿用判決）；dev 變動 → Codex judge＋Sonnet | sealed-judge ×2 | q6h4-030 不再 wrong_value；其他變動 0 新錯 | q6h4-030 仍錯（例如 zh 句未被 `related()` 認成贏家）→ **週一前不再加規則**，照實報「未通過、原因已查明、修法待驗」；週一後做第 6 項 |
| 5 | 計數（只算題號與數量，不讀文字）：四組中引到旗標列（手冊不一致／疑似錯誤／待確認）的回覆數；其中同一回覆另有一句對同量寫不同值的數 | Codex 或 Haiku | 數字進 Result | 第二個數 ≥ 1（q6h4-030 以外）→ 開第 6 項 |
| 6 | 備案（不是現在）：decision 26 claim 層級——引到有 ruling 那格、且另一句已寫 ruling 值 → 刪印錯那句、ruling 提醒掛到存活句（同 Fact-3 item 1 形狀，只在贏家在場時刪，避免 PH-2 第一版的 🔴） | Fact-5 規格 | 離線 recheck＋下一個盲測集 | 第 5 項為 0 → 不做 |
| 7 | Fact-5 候選（F3 核對誤擋，週一後、不開 GPU 先離線量；盲測數字等下一個新集）：(a) 引文逐字出現在同一 prompt 的另一段 → 接受並引該段（修 q9h11-057、q9h12-040 型，F3 7 題中 2 題）；(b) **不做**裸數字＝`h` 後綴等價（`10` 與 `10h` 是不同值，會放錯）；(c) heading 內未加空格的物件索引當 B(ii) 來源——先數出現次數再決定 | PM 寫規格 → Fable 挑戰 | 離線 recheck 得失＋兩評審；盲測在下一個新集 | 任一規則多出錯 claim → 撤 |
| 8 | 週一報告（PM 寫，格式見下） | claude_2 | — | — |

GPU：週一前不開。第 2 項的實跑確認併入下一次本來就要開的 GPU 工作（重跑 206 ≈ 13 分），不單獨開機。DEMO 維持 c4ee2ec。

### 週一報告內容（照實、兩段）

階段結果：
- F3 盲測第一分（n＝231，高風險 88）：答 97.0 %、確認事實錯誤 0、高風險錯誤 0 → 過關數字達到。不答 7 題：核對規則 3、模型 3、路由 1；尺寸圖題 0 題不答（Fact-4 A 項目標達成：無標籤列 400 → 91）。
- F2：第一分 92.9 %（永久）；修正後 96.2 %、0 錯。dev150 150／150、0 錯。
- 206 回歸：198／206（噪音內）、**新增 1 題高風險錯誤 q6h4-030** → Fact-4 在 GPU 那次未通過。原因：Fact-3 一條例外讓印錯的舊版句留在新版句旁。修法已定（刪該例外），離線重查＋兩評審結果：〔填第 3–4 項數字〕；實跑確認併入下次 GPU。
- 上線仍要 23.7：真實客戶題兩週影子期（操作員供題）。
- DEMO：c4ee2ec 不變。

審核原文：rag-reviewer 對第 2 項的審核檔路徑＋本檔。

## 規格修改（Fable 2026-11-08，過關數字與規則未動）

1. **Fact-3 item 1**（MILESTONES ~L4563）「Same edition (bvp-ss), pending pairs, `[手冊不一致]`, `[待確認]`, `[手冊疑似錯誤]` and decision 26 engineering values keep today's behaviour」→ 改為：「Same edition (bvp-ss), pending pairs, a flag (`[手冊不一致]` / `[待確認]` / `[手冊疑似錯誤]`) on the **newer** side's row (`newer_flagged`, decision 25.3) and decision 26 rulings on the pair note keep today's behaviour. **Fable 11-08:** a flag on the older-side row itself no longer blocks the drop — it says that cell is wrong, which is one more reason the newer claim wins (q6h4-030: the flagged, reversed en p7 cell stayed beside the correct zh claim and was judged wrong_value; 3 older-side rows carry such flags).」理由：例外方向反了，且是 206 唯一新錯誤的直接原因。
2. **Fact-4 Result／D 項**：加一句「Fable 11-08: the fix for the 206 regression is measured offline with `recheck --full` on the stored fact4 LLM outputs (same practice as Fact-2 item 2 and Fact-3); the live re-run of the 206 joins the next GPU session that is needed anyway; F3 recheck numbers are reported as 修正後 only (decision 23.6).」理由：純後處理改動，離線量法與前兩階段一致；省一次開機。
3. **Fact-4 Out of scope** 加：「F3 claim-check misses (q9h12-040, q9h13-010, q9h13-028) and LLM quote misses (q9h11-057, q9h10-081): recorded for Fact-5; 3 / 231 = 1.3 % is under the 2 % D9 trigger; any rule designed from them is measured blind only on the next new set.」理由：依 F3 設計的規則在 F3 上量不出盲測值。

## 要操作員決定的事（不擋動工；PM 已依 11/7「你全部接手」決定，在此留紀錄）

1. **決定 25.3 的讀法**：原文「`[手冊疑似錯誤]`、`[手冊不一致]`、`[待確認]` 不受此規則影響」，claude_2／Fable 11-08 讀為「旗標在**新版側**時新版不自動贏；旗標在舊版側不保護舊版句」。若操作員要「任何旗標都不碰」，第 2 項要撤回，q6h4-030 型只能靠第 6 項（decision 26 claim 層級）。
2. **離線重查算不算回歸規則達成**：Fact-2／Fact-3 都以離線 recheck 當階段通過、GPU 實跑補確認；Fact-4 若第 3–4 項 0 錯，claude_2 會標 ACCEPTED（待最終驗收）。PASSED 仍是操作員的。
3. **decision 26.1「回答先採用建議值」目前只做成提醒句**（PH-5），印錯的值仍以直述句出現、更正只在提醒。dev150 的 3 題與 F3 的評審都接受；但 57 列高風險 ruling 任一列若被兩句引到就會重演 q6h4-030。是否要在 Fact-5 把 26.1 做到 claim 層級（第 6 項），請操作員知悉；工程部回覆（25.4）到了就不需要。
4. ev-ss p2／p3 的 `[中英版不一致]` 標註把「新版少印一格」寫成新版贏（q9h11-039 判對但一評審有疑）：屬操作員的「手冊矛盾」整理，不是程式項。
