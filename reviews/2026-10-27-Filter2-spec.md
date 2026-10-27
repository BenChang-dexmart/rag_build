# Filter-2 spec draft — fault-finder review (Sonnet 5.5, verbatim)

Draft reviewed: `scratchpad/filter2-spec-draft.md` (session be996952, 2026-10-27 19:30), before operator approval; the spec is not yet in MILESTONES.

Filter-2 規格草案挑錯報告（唯讀；未開 holdout_v3 / v4 / sealed 目錄，只用 v2 dev + en dev 與程式碼）

驗算方式：以 stdin 的 python 唯讀跑（`retrieve.Analyzer`、`gpu.lane_obj`、`gpu.load_gpu_scores`），不寫檔。以草案 item 2(b) 的規則自行實作一份粗略偵測器（含連接詞條款）。

## 🔴 採用前必須修

1. 🔴 item 6 / 7 / 3 / 4：封存順序循環，單一 GPU session 做不到。
   - 缺陷：item 6 說 holdout 檔與 `index/gpu-sealed/` 要「兩段 freeze 都 commit 後才讀」。part 2 是 Gate fit 的 hash（item 3），而 Gate fit 需要 dev 的 TMAX / T48 重排分數。item 7 卻把 holdout_v5 的 pairs 放進同一個 session。要產生 v5 pair 清單必須先讀 v5 文字（本機嵌入與檢索），這發生在 session 之前，也就是在 part 2 之前。
   - 另外,「未達標路徑的 sealed pairs 不讀」只是沒讀，GPU 上其實已經算完。
   - 證據（我的驗算，新路由用草案規則模擬，分數庫為 `index/gpu/` 的 qwen3-rr-8b 與 mxbai-rr-large）：
     - 可回答題（dev + en dev）：舊路由缺 0 pairs。新路由下實際需要的 fused 前 50 缺 TMAX 18 / T48 17 pairs（新觸發的 25 題中 5 / 6 題）。
     - 不可回答的 dev 題（43 題，GPU-1 只替它們算了 granite base 的 pairs；`gpu.py:777` `elif s != "dev_en"`）：TMAX 缺 681 / T48 缺 783 pairs（fused 前 50）。草案的「各 lane 前 50 聯集」則缺約 1954 / 1758 pairs。
     - Gate refit 要用這些題，所以 dev 一定要先上 GPU。
   - 修法：改成兩次 session。S5a 只補 dev（約 720–830 pairs 每路徑，成本主要是開機與載模型）。dev 本機算完 → Gate fit → freeze part 2 commit → 判定 dev met。S5b 只對 dev-met 路徑做 v5（本機嵌入 → pair 清單 → GPU）。同步更新「一個 session、US$5」的估計。

2. 🔴 item 0(c) 對 item 3：答覆率 ≥ 0.95 在「floor 0.90」下依構造達不到。
   - 缺陷：item 3 沿用「三個 floor 都顯示、用 0.90」。Gate fit 會把 PASS 預算花到 floor 附近，所以 (c) 幾乎註定不過。
   - 證據（`eval/results/Gate_fit.json`，候選 C）：
     - floor 0.90：dev PASS 229/244 = 0.9385，CV 0.9342；holdout_v2 PASS 224/246 = 0.911。
     - floor 0.95：fit 0.9549，CV 0.9494，仍 < 0.95。
   - 合併 dev 會被稀釋：我用 `BM25(DEFAULT)` 重算 BM25 top-1，en dev 79 題 PASS 中低於 t_lex 11.49 的是 0 題（v2 dev 是 12/244），所以 (229+79)/323 = 0.953 可能只因 en dev 稀釋而「過」，v2 dev 單獨與 holdout 會不過。
   - 若 dev 看到不過再改用 0.95 floor，就是看到結果後調參。
   - 修法：現在就預先登記用哪個 floor（若要達 (c) 應是 0.95 floor 或另訂目標）。v2 dev 與 en dev 分開報，並載明合併規則。像 Gate item 5 那樣先寫「預期 holdout 答覆率約 0.91 左右、可能不達標」。

3. 🔴 item 2(d)：「dev 上 wrong routes = 0」不可能成立，且補救只能刪詞。
   - 證據：
     - B2-adopted 現況就有 1 個「wrong」：en-069 含 `OMS1`（alias），但 `entities.products = []`，路由 pji78。
     - 新規則再添 en-030（"I'm on the 57 drive…"，`entities.products = []`），共 2 個。
     - 新觸發 26 題（v2 dev 13 + en dev 13）的詞分布：那顆 10、drive 10、的 3、joint 3。若為了 en-030 刪 `drive`，等於讓 10 題退回未路由。
     - 這和 (d) 自己的「不得有已路由變未路由」衝突。
     - 其餘 10 個詞（這顆 / 那台 / 關節 / 模組 / 驅動 / 馬達 / module / motor / actuator / unit）在 dev 觸發 0 次，dev 上完全沒測到。
   - 修法：照 B2 item 4(v) 用「相對 base 新增的 wrong / partial」。把 `entities.products` 為空但題面明說產品的題（en-030、en-069）列為已知標註缺口。「只准刪詞」改為由 hold-out 之外的證據決定，並載明 en-030 不構成刪詞理由。

4. 🔴 item 7：pair 清單沒有涵蓋 v5 的「reference（開關關閉）」路徑。
   - 缺陷：item 7 的清單只算新路由「after the filter」的前 50；但 (b) 與 item 8 要求在同一次執行把 new 與 reference 配對比較。v5 是新題，沒有任何 GPU-1 分數，reference 的舊路由 pairs 全缺。
   - dev 方面：可回答題的 reference 已完整（舊路由缺 0 pairs，我驗過）。不可回答題只有 bv2-132（「57 那顆…」，ABSTAIN）新舊路由不同，舊路由缺約 18–20 pairs。
   - 修法：清單 = {short_ref 開, 關} 兩種路由的聯集。順帶說明：reranker 實際只需要 Fused 前 N=50（GPU-1 `s4_need` 的做法），草案的「各 lane 前 50 聯集」在 dev 新觸發題上多出約 10 倍（184 對 18），v5 約 2 倍，只是浪費而非錯誤。

5. 🔴 item 5：Benchmark-6 的 same-fact pass 與 Benchmark-5 已核准的決定矛盾，且很可能做不出。
   - 證據：
     - Benchmark-5 item 3 刻意只對 dev 做 same-fact，因為對 holdout_v2 / v3 也做的話 PJI 與 MIT「幾乎什麼都不剩」。草案反而加上 holdout_v2 與 holdout_v4。
     - PJI 文件只有 13 / 13 / 15 個 section（`index/chunks.jsonl`），dev + en dev 已用掉 11 / 12 / 11 個（分別 52 / 45 / 47 題）。
     - 草案要在這 41 個 section 上放約 125–130 題：短指稱 55、比較 20、無產品 25、alias 24、cross 約 6。Benchmark-5 只對 dev 做 same-fact 就只剩 pji57 14 / pji78 16 / pji106 21 題。
     - 沒有 shortfall 規則，也沒有每格最小值。n 掉到一半，item 0 的目標更不可判。
   - 修法：產品辨識那一半測的是路由不是事實，允許事實重複（只做 section 內不同表述）。或明定每格最小 n 與不足時的動作（Benchmark-5 的「列出短缺」模式），並在採用前估算可行 n。

## 🟡 應修

6. 🟡 item 1：`retrieve.CONFIGS` 存的是開關 tuple，不是路徑。
   - 缺陷：草案把 `GPU1-TMAX = bm25+...:rr-50` 放進 CONFIGS。`run_ablation`（`retrieve.py:299`）迴圈跑全部 CONFIGS，只跳過 `B2-` 前綴（`retrieve.py:300`）；放字串或新 tuple 會改變 B1.json，破壞 `test_rag.py:633` 的位元組一致測試。
   - 其他問題：
     - 凍結檔的名字是 `bm25(B2-adopted)+bge-m3+...`（`eval/results/GPU1_freeze.json`；`gpu.parse_config` 靠 `retrieve._cname`，`retrieve.py:1313`），草案寫的 `bm25+...` 會在 `fs[head]` KeyError。
     - `gpu.py` 在 764 / 1016 / 1051 / 1204 / 1277 / 1402 把 `retrieve.DEFAULT` 寫死，`short_ref` 到不了 pair 建構與 v5 評分。
     - `ROUTE_SWITCHES`（`retrieve.py:57`）沒加 `short_ref`，Dense / Scored lane 會丟掉它，`Fused.search` 會 raise「lanes route differently」。
   - 修法：路徑另放一個 dict（例如 `PATHS`），開關 tuple 的名字用 `B2-` 前綴或明確加 skip。把 `short_ref` 加進 `ROUTE_SWITCHES`。所有 `DEFAULT` 寫死處改成參數。

7. 🟡 item 2(c)：「Gate-only bare_model 偵測器退役」與「`retrieve.DEFAULT` 不變、reference = GPU-1 凍結行為」衝突。
   - 證據：`retrieve.py:1772` `GATE_SWITCHES = ... + ("bare_model",)`，`:1784` `names_product` 用它。預設路徑（granite + gte-rr，`Gate_fit.json`、`Gate.json`）仍用這個偵測器；reference 路徑也必須維持舊行為。
   - 修法：`names_product` 依開關決定。`short_ref` 關時沿用 bare 偵測器，`short_ref` 開時用路由結果。item 9 測試加「`Gate_fit.json` / `Gate.json` / `--gate` 位元組不變」。
   - 附帶：item 9「names_product equals the detector」不精確（alias 路由也算 names_product）。「alias 路由的題有無開關過濾相同」在題面另含一個會觸發的短指稱時不成立。

8. 🟡 item 2(c) / 3：`short_ref` 要不要像 `bare_model` 一樣給 BM25 加 `#product:` 詞？
   - 證據：`retrieve.py:245–248`，`bare_model` 會經 `BM25.terms` 追加 `#product:p`。
   - 影響：追加會改 BM25 top-1，也就是 Gate C 要 refit 的 `t_lex` 訊號。
   - 修法：明寫「只過濾，不加詞」，或明寫加詞並進測試。

9. 🟡 item 2(a)：「數字由 aliases 推導（PJI57 → 57）as bare_model does」與程式不符。
   - 證據：`retrieve.py:138` `_numbers` 是從產品 id（pji57 → 57）推導，不是 alias。照字面從 alias 推導會得到 OMJ1→1、OMS1→1（與 OMJ1 衝突）、OMS2→2，產生「1 的」「2 的」誤觸發。
   - 修法：改為「由 product id 的數字推導」。

10. 🟡 item 2(b)：移除了 `bare_product` 的兩道保險，連接詞條款也寫得不夠可實作。
    - 保險：`retrieve.py:170`（有 alias 就不觸發）與 `:173`（出現不只一個登錄數字就不觸發）。移除後，只有一個數字觸發而另一個數字沒觸發時會產生 partial route，濾掉題目需要的產品。例：「How does the 78 differ from the 57 joint?」→ 只路由 pji57，pji78 的 chunk 被濾掉。dev 只有 en-056 一題兩數字，測不出來。
    - 修法：保留「題面有登錄數字（獨立數字、非 `0x` / 小數 / 連字號）卻沒觸發 → 不過濾」；或明定這種情形輸出 partial 並計入。
    - 連接詞條款：連接詞只列 和 / 跟 / 與 / and / or / vs，沒有頓號、逗號、「/」「vs.」「and the」「那兩顆」。「另一個觸發的數字」是遞迴定義（78、57 and 106 drives），要明寫為由右往左的閉包。自然寫法「57 跟 78 哪個比較…」（無指稱詞）不會觸發。目前條款只被 en-056 一題驗證。
    - 修法：給出 regex 或偽碼與測試向量。
    - 召回缺口：複數（modules / drives / units 在 `\b` 之後不匹配）、倒序（model 57、module 78）、型 / 號 / 款 / 那個 / 這個 / 那兩顆。

11. 🟡 item 2(b) 的誤觸發（我實作草案規則，在 dev 兩份上 v2 dev 無誤觸發、en dev 有 en-030）。以下是會誤觸發的真實寫法。
    - 「Node ID 設成 57 的時候」「torque limit 設 78 的話」「1 到 106 的範圍」「15,106 的」，以及英文「ID 57 drive」。這些在 CANopen / MIT 題很自然。
    - 後果：被路由到單一產品，且 `names_product` 變 true，會壓掉 CLARIFY。
    - 補充：`ISO 78 那顆`（空格、無連字號）仍會觸發（B2 Result 已記）。語料裡 57 / 78 / 106 主要是外徑（Ø57 / Ø78 / Ø106，`index/chunks.jsonl`），「Ø57 的」會觸發，這其實是對的。
    - 修法：把「的」單獨拉出來報精確率；或限定「的」之後不接時間詞（時候 / 話 / 範圍）。在 v5 加「數字不是產品」的探針題（見 12）。

12. 🟡 item 2 / 5：holdout 不盲，且標籤方案有缺口。
    - 不盲：詞表是看 dev 失敗題挑的（已知事實 22/23 符合圖樣）；writer brief 若含「數字＋指稱詞」，題面會直接長成規則的圖樣，召回率無從測。違反 B1 的「詞表來自文件措辭、不從失敗的 benchmark 題來」（MILESTONES B1 決定），也與 B2 驗收決定 2（「先不加，等新題目再驗」）及 B2 item 10(3)（follower list 配 dev）屬同一類，草案沒引用要由哪一條操作員決定取代。
    - 修法：brief 只說「自然口語中用型號數字簡稱產品」，不給詞表。加約 10–15 題「數字不是產品」的探針題（如 node ID 57 的、~78 的、106 的話）。回報偵測器在 v5 的召回與精確。
    - 標籤：`benchmark.FIELDS`（`benchmark.py:57`、`validate` `:126`）要求欄位集合恰為 12 個，沒有 `language`（語言在 `notes` 的 `lang:xx`，`bv2._lang`）。也沒有欄位區分「短指稱 / alias / 比較」，只能靠 notes（例如 `ref:short`），要先定義。
    - `ho6-` 不在 `NEW_V2` / `NEW_V5`（`benchmark.py:43–44`），`bv2_problems` 會整個跳過（證據長度、doc_form、語言備註檢查）。
    - 修法：把 `ho6-` 加進前綴，bv6 plan 要寫進 item 5。

13. 🟡 item 0(b)：重抽樣數寫錯，「not worse」過於寬鬆，且 EvidenceHit 看不出 partial route。
    - 證據：`gpu.py:797` `GUARD_TOP, BOOT_N, OPT_N = 20, 10000, 200`，配對區間用 BOOT_N = 10000（`gpu.py:837`）；200 是 optimism 的 OPT_N。草案「200 resamples … as GPU-1」不對，且 `gpu.paired` 也無法改成 200。
    - 寬鬆：n ≈ 170 時 3 題變差 0 題變好，區間上界仍是 0（(1−3/170)^170 ≈ 0.05 > 0.025），算「不是全在 0 以下」。前言的「證據率不掉」被弱化成最多可掉約 1.7 個百分點。
    - EvidenceHit 看不出 partial：`evidence_rank` 是 any-of（`benchmark.py:244`）。比較題 `relevant` 列兩個產品，只路由一個也算命中；無產品題 `relevant` 列全部產品，更是任一命中。
    - 修法：用 10000 並直接重用 `gpu.paired`。預先訂一個容忍（例如 worse − better ≤ 1 題）並報精確配對數。對比較題另報「每個被點名產品的證據都在前 6」。

14. 🟡 item 0(a)：母體、分母與統計不明確。
    - 缺定義：Gate 通過的母體是否含 unsupported（dev 有 13 題 unanswerable 帶 forbidden）、escalation / known_errata（dev 有 13 題 answerable 但 ESCALATE）？未寫。
    - Contamination@6 是 k/6 的平均（`benchmark.score_question`），不是二項比例，「Wilson-style bootstrap」未定義。
    - 可判度：v5 帶 forbidden 的題約 105（short 55 + 比較 20 + PJI alias 24 + cross 6），0.01 約等於 6 個污染位置，也就是 1 題整頁污染就剛好（≤ 0.01）；2 題就不過。零事件時 95% 上界約 3.5%，「≤ 1%」無法被證明（Gate item 5 對 90% 已有同樣聲明）。每語言（en 約 47 題）單一污染題就 0.021。
    - 近乎同義反覆：已路由的題污染為 0（B2 Result），未路由而前 6 有 ≥ 2 個產品的被 `_multi` CLARIFY 掉（`retrieve.py:1806`），剩下只有誤路由與「前 6 全是同一個錯誤產品」。
    - 修法：寫明目標 = 點估計；區間 = 對題目的 bootstrap；報告上界；GPU-1 的定義（所有可回答題、忽略 Gate）列為並列主指標而非只是旁註。母體寫明「answerable、不含 escalation / errata、含/不含 unsupported」。

15. 🟡 前言對 item 0(c)：「應 CLARIFY 的題在系統反問時算作已回答」這條決定沒落地。
    - 缺陷：(c) 分母只有 `expected_gate: PASS`。無產品題（CLARIFY）正確反問，在 (c) 裡完全不算。
    - 修法：把 (c) 改成 (PASS 通過 + CLARIFY 正確反問) / (PASS + CLARIFY)，或兩個數字都報並指定哪個是目標。

16. 🟡 item 3：Gate refit 的程式假設與敘述不符。
    - `gate_fit` 要 `rows["holdout_v2"]`（`retrieve.py:1975`），`gate_collect` 缺 holdout_v2 會 `SystemExit`（`:2119`）；adopt 條件 6(a)(b)（dev 與 holdout_v2 PASS ≥ 0.90、bootstrap 下界 > 0）在新路徑上無資料。草案說「Gate items 3–4 unchanged」卻沒說 item 6 怎麼辦。
    - `run_gate` / `gate_fit_load` 只讀 `Gate_fit.json`，stale 檢查與預設路徑簽章比（`retrieve.py:2154` 起）。`Gate_fit_TMAX.json` 不能走這條，必須另寫函式，並說明 live `retrieve()` 對這兩個路徑一律 `UNAVAILABLE / OTHER_PATH`。
    - reference 的 Gate 表用哪組門檻？沒有 reference 的 fit（`Gate_fit.json` 是別的路徑）。
    - 「四題 v2 dev PASS 但題面未點名產品」我無法重現：標籤上符合的只有 en-010（在 en dev，不是 v2 dev）；其餘 PASS 題要嘛已由 alias / 短指稱路由，要嘛 `relevant` 不在單一產品文件。請列出 ids，否則「四題」與驗收單的對應不成立。

17. 🟡 item 6：freeze 內容、hash 與封存目錄。
    - part 1 只有詞表與 registry hash，沒有偵測器程式的版本（commit 或函式原始碼 hash）。規則結構（邊界、連接詞）可在凍結後改動。
    - hash 函式未指定。GPU-1 已踩過：freeze 的 hash 是 `gpu._hash`（parsed JSON），不是 `sha256sum`（MILESTONES GPU-1 Result）。
    - 編輯 `product_registry.json` 會讓 B1.json 的 `inputs` hash 改變（`retrieve.py:298`），下次 `pipeline.py update` 寫入不同內容。
    - v5 pairs 放進與 v4 同一個 `index/gpu-sealed/`：GPU-1 的 guard 早已滿足（freeze 已 commit），v5 pairs 一進去就可被讀。「extended guard」要檢查 Filter2 兩段 freeze；建議改用 `index/gpu-sealed-v5/`。
    - `benchmark.freeze_committed`（`benchmark.py:35`）只看檔案有無，不檢查兩段 key 都在。

18. 🟡 item 7：「host sees hash-keyed questions only」不正確。
    - 證據：reranker 要題目文字；`gpu.py:1303` 的 `S4_QUERIES` 寫的是 v4 題目文字給 host（GPU-1 驗收清單寫的是「sealed holdout_v4 is copied to the AWS host (hash-keyed scripts)」）。實際是文字在 host 上，只有腳本輸出以 hash 為鍵。
    - 修法：改寫成這樣，並把「v5 題目文字上 AWS」列進給操作員的驗收單（操作員 2026-10-26 的核准針對的是 GPU-1）。

## 🟢 備註

19. 🟢 item 3：C 的訊號是 BM25 top-1，TMAX 與 T48 的 BM25 lane 與路由相同，所以兩個路徑的 `t_lex` 差別只來自 CLARIFY 與 PASS 的交互作用，兩份 fit 很可能幾乎相同；en dev 的 BM25 top-1 全高於門檻（0/79 低於 11.49，中位數 28.0 對 zh 22.6），不會測到 ABSTAIN 門檻。
20. 🟢 item 8：`--filter2` 同時要「位元組一致可重跑」與「holdout 只評分一次」。建議 holdout 區塊用獨立旗標，已存在則拒絕覆寫（`--v4` 的做法）。
21. 🟢 item 10：`product_registry.json` 已有 `_comment`，`corpus.json` 的 `product_id` 存在檢查已有（`retrieve.py:109–111`、`pipeline.py:524`），新的只有「有文件的產品要有 alias」。
22. 🟢 item 0 / 前言：引用的 0.049 / 0.041 是 705 題選擇集的 GPU-1 池化值，不是 dev + en dev 的值。dev + en dev 的基準（23 / 22 題污染）請另列。
23. 🟢 item 9 建議補測：新增的 pairs append 進 `index/gpu/` 後，`GPU1.json` 重跑仍位元組一致。

## 我檢查過、未發現問題

- 登錄檔結構：`product_registry.json` 目前無 `short_refs`；所有讀取者只取 `["products"]`（`retrieve.py:86`、`109`、`138`、`pipeline.py:524`），新增頂層鍵安全。
- dev 欄位：`expected_gate`、`entities.products`、`forbidden_products`、`forbidden_doc_ids`、`relevant` 在 v2 dev 與 en dev 都存在。en dev 79 題全部 answerable / PASS（確認）。v2 dev PASS 244、CLARIFY 16、ABSTAIN 18。
- 已知事實再驗：`bare_product` 在出現不只一個登錄數字時回傳 None（且有 alias 時也回傳 None）；en-010 未點名產品；dev 兩份共 26 題在舊路由未路由、新規則會觸發；v2 dev 兩數字題只有 bv0-033 / bv0-034（都用 alias）與 en-056。
- 儲存庫與覆蓋：`index/gpu/`（約 211 MB）與 `index/gpu-sealed/` 在本機，不需 CUDA 即可從已存分數重算；語料 311 chunks（canopen 251、mit 18、pji 42），過濾最多拿掉 29 個其他產品 chunk。
- `Fused.search` 的候選是各 lane 前 50 的聯集的子集，N=50 時聯集足夠；dev 可回答題舊路由下缺 0 pairs（reference 在 dev 可算）。
- 草案兩條路徑字串與 `GPU1_freeze.json` 的 TMAX / T48 verdict 一致（除了少寫 `(B2-adopted)`）。
- 本機可行性：route 計數、Gate fit、Contamination / EvidenceHit 計算、pair 清單建構都只需已存向量與分數；v4 / en dev 的本機嵌入先例顯示 v5 的 bge-m3 / emb-gemma / m3-colbert 嵌入可在 6 GB 做。
- `V5_EXPECT` 的做法與 `V4_EXPECT`（`gpu.py:1263`、`run_v4`）一致；n < 8 不報告沿用 `seal_cats`。

## 未檢查

- 未驗證 GPU1.json 內逐題污染（23 / 22 題），只用標籤與路由側驗算。
- `Reranked` 內部、`embed.py` 本機嵌入 v5 的記憶體實測、`gpu_s*.sh`、`bv2.py` 的 stage 程式（bv6 plan 要新增的部分）、`test_gpu1.py` / `test_rag.py` 的完整內容、`cli.py`。
- 未讀 holdout_v3 / v4 / sealed 目錄；v5 的同事實檢查可行性只靠 dev 的 section 使用數估算。
- US$5 只用 GPU-1 的每 pair 成本做粗略合理性檢查，未重算。
- 注意：我以 `python3 -I` 取代 `-B` 跑了幾個唯讀片段（import `retrieve` / `gpu`），可能更新過 `__pycache__`（已被 gitignore）；除此之外沒有寫任何檔案。
