# Fable 決定：DEMO 前後的下一步（2026-11-06）

依據：`docs/MILESTONES.md`（Graph-1／Graph-2／Graph-R、DEMO-1、MVP-4）、`docs/TASKS.md`、`docs/COLLABORATION.md`、`docs/GRAPH_SCHEMA.md`、`docs/CASE_DATA_FORMAT.md`、`gpu_job/reason1_out/night_2026-11-06/`（g2g）與 `night_2026-11-06c/`（g2i）的輸出、verdict、compare；`/data/graph{1,2,4}-sealed/runs/*.verdict.jsonl` 只看數量與題號；`reviews/2026-11-05-Graph1-item5-acceptance.md`、`reviews/2026-11-05-fable-noproduct.md`、`reviews/2026-11-05-demo-chat.md`；`reason.py`、`graph1.py`、`demo/server.py`。沒讀封存題與 sheet_dev 的文字。

## 結論

1. **「跑一次不同結果」八成是評審在變，不是系統在變。** g2g 與 g2i（程式只差 c4ee2ec 力矩計算與檔名 TAG）：ai_dev 48 題檢索集合 48/48 相同、順序 47/48 相同、回覆文字 42/48 完全相同；dev_g3 28/30、dev_g4 29/30 文字相同。被說成「同程式不同次跑出 routing 錯誤」的 rd-018 與 g3d-003，**兩次回覆文字一模一樣**，只是 sealed-judge 這次判了事實錯誤、上次沒判。ai_dev 另有 rd-009／022／023 文字相同但 partial→correct。所以量測噪音＝評審噪音（識別文本 5/78 翻盤）＋生成噪音（6/48 文字不同，來源是 `reason.py` 三執行緒並發送 vLLM，temperature 0 也不保證逐位元相同）。
2. **c4ee2ec 把真正的力矩題也殺掉了。** ai_dev 兩題 sizing（rd-035「重心離關節 0.40 公尺」、rd-036「0.25 m from the joint」）g2g 算出 47.07／14.71 N·m 正確，g2i 變成 abstain（calc null）。新規則要求「臂長關鍵字在長度前面」，這兩題都是「離關節／from the joint」在後面。評審只評 26 題推論題，所以沒人看到；summary 的 sizing answered 2→0 有記錄。這是本次唯一真正的程式退步。
3. **封存題的穩定缺口只有 5 題**：g1h-018、g1h-030（三次都該答沒答）、g1h-019（三次都型號對應錯）、g2h-010、g2h-013（三次都該答沒答）；其餘 g1 翻來翻去的 7 題是噪音。這 5 題才值得修，但 PM 看不到題目，要用「層別標籤」繞過去（見下一步 B2）。
4. **rd-018 這類「警報規則貼到 Modbus 例外碼」是連結器的系統性假陽性**，與評審無關：`graph1.link` 把問題裡的 `02h` 轉成 `hex:2`，索引裡 alarm:2 的別名也會產生 `hex:2`，於是 Modbus 例外 02h 連到警報 2，鏈前提就塞進「警報 2 過載、ALM-RESET 解除」。這是可用規則擋掉的一類（十六進位 token 只連 object／exception／bit 類節點，問題沒有警報字眼就不連 alarm／blink）。
5. **DEMO 用 g2i 量過的程式（HEAD c4ee2ec）凍結**，不再合併任何回答路徑的改動；sizing 退步接受（主管標準是事實題，思考模式的力矩題機率低，且 abstain 不是答錯）。DEMO 前只做「包、彩排、題目挑選」。
6. 思考模式的時限有風險：批次量測裡推論題最長 141–184 s（g3d-008 183 s、g4d-001 184 s；三執行緒並發下），`demo/server.py` 單次 LLM 呼叫 timeout 180 s。彩排要實測單一請求的秒數，只挑 ≤ 60 s 的題進思考模式示範清單。

## 證據（數字）

| 項目 | g2g | g2i | 備註 |
|---|---|---|---|
| ai_dev 推論 pass | 26/26 | 25/26 | rd-018 文字相同，判決不同 |
| ai_dev 事實錯誤 | 0 | 1（rd-018 routing） | 同上 |
| ai_dev sizing 回答 | 2/2 | 0/2 | c4ee2ec 造成 |
| dev_g3 pass／FE | 29/30／g3d-022 | 28/30／g3d-003 | g3d-003 文字相同；g3d-022 文字不同 |
| dev_g4 pass／FE | 27/30／g4d-001 | 28/30／0 | g4d-001 零力矩行已消失 |
| dev150 退步 | 6 | 1（mvp3-031 answer→abstain，舊答案本來就錯） | 其餘 clarify→answer 7 題是沒型號推論 |
| 封存 g1／g2／g4 | 25／26／—（g2e 27） | 沒跑 | g4 只用一次 |

評審噪音：同一文字、不同判決 ai_dev 4/42、dev_g3 1/28、dev_g4 0/29。生成噪音：文字不同 ai_dev 6/48、dev_g3 2/30、dev_g4 1/30（其中 g3d-022、g4d-001 是程式改了）。

## 下一步

### A. DEMO 前（11/6 五 – 11/8 六），依價值／風險排序

| # | 做什麼 | 誰 | 怎麼量（出場條件） | 何時改變方向 |
|---|---|---|---|---|
| A1 | 操作員決定 Graph-1 第 5 項 PASSED（建議：通過；mvp3-031 由錯答變不答不算退步；sizing 2→0 記成已知退步，DEMO 後修） | 操作員 | MILESTONES Result 加一行 | 操作員不通過 → DEMO 照 DEMO-1 原版（一般模式），思考模式隱藏 |
| A2 | 重建 DEMO pack（HEAD c4ee2ec，`DEXRAG_MVP=3 python3 mvp3_gpu.py pack`），記 sha256；不含 Graph-R | PM | pack sha 寫進 TASKS | — |
| A3 | 11/8 開機一次彩排（≈1 h，US$3.25）：`demo_up.sh` → 10 題一般模式全跑；思考模式候選 8 題（從 dev_g3／dev_g4 的 correct 題挑，含一題沒型號→客人更正型號的兩輪）單請求逐題跑，記 total_s；留 ≤ 60 s 的 5 題進 `demo/questions.json` 思考區；截圖；關機確認 stopped | PM（操作員開 SSM） | 一般 10/10 status=answer 且與 dev150 g2i 相同；思考 5/5 answered 且 ≤ 60 s；0 次 server error | 任一思考題 > 120 s 或 timeout → 思考模式示範只留 ≤ 60 s 的題；若 < 3 題合格 → DEMO 只示範一般模式，思考模式口頭說明 |
| A4 | 思考模式等待提示：timeout 時頁面顯示「思考模式逾時，以下為一般模式回答」並改走一般路線（只動 `demo/server.py` 的 think 分支與頁面；`reason.py`、`mvp4.py` 不動） | Codex dev + reviewer | `demo.test_demo` 新增 1 測試；彩排時人工觸發一次 | 只在 A3 出現 > 120 s 時才做；否則不做（避免 DEMO 前改碼） |
| A5 | 不做：路由守門、力矩修正、Graph-R 接線、評審快取。全部 DEMO 後 | — | — | — |

### B. DEMO 後（11/10 起），依「解釋的失敗數／成本」排序

| # | 階段 | 解釋的失敗 | 誰 | 怎麼量 |
|---|---|---|---|---|
| B1 | **Eval-2 評審與量測硬化**（只動 eval 工具，不動回答路徑） | 評審翻盤 5/78；每次 GPU 後 PM 誤判「程式退步」 | Codex bulk | 見「量測變異」 |
| B2 | **封存穩定缺口分層**：sealed-judge 對 g1h-018／030／019、g2h-010／013 各給一個層別標籤（route／retrieval-miss／graph-miss／claim-dropped／generation／model-mapping，≤ 3 字，不引文字）；agy text 依標籤各出 6–8 題可看的同類開發題 `eval/graph1/dev_g5.jsonl`（不得抄封存題） | 封存 g1 5/30 固定失分 | sealed-judge、agy | dev_g5 可看，PM 評；封存只在 B3 完成後量一次 |
| B3 | **Guard-1 連結守門＋力矩修正**（Reason-1 小修）：(a) 十六進位 token 只連 protocol／object／bit／exception 類節點；問題沒有警報字眼（alarm／警報／閃／ALM）就不連 alarm／blink；鏈前提的 src 類別須與問題連到的實體類別一致；(b) 力矩：臂長關鍵字可在長度前或後 30 字內（離關節、from the joint、距…）；仍要客人給質量與長度 | rd-018 類（ai_dev 1、dev_g3 g3d-003 疑似同類）；sizing 2/2 | Codex dev | 離線：rd-018 鏈前提不含 alarm:2；rd-035／036 calc 正確；dev_g5 新題。線上折進下一次開機（見 C1） |
| B4 | **Graph-R 接線（d 項）**：`DEXRAG_GRAPHR=1` 只在推論路線把 Graph-R／R2 的頁加進 `graph1.pages`／`chain` 候選；預設關 | Graph-R d 未量 | Codex dev | 已核准的 d 項條文，不改 |
| B5 | **Case-1 工程案例入圖**（等資料） | 主管要的推論；資料太薄 | Codex dev＋agy | 見規格大綱 |
| B6 | **Agentic-0 需求量測**（不寫 agent）：統計推論路線裡「圖 0 條事實且檢索前 10 段沒有實體頁」的比例 | 27B agentic 要不要做 | PM 用現有 evidence 欄位離線算 | ≥ 15 % 才開 Agentic-1 規格；否則不做 |
| B7 | 多輪診斷、Deploy-1、中台 | — | 操作員 | 另案 |

### C. GPU 開機計畫（每次 ≈ 1.5–2 h，≈ US$5–7）

- C1（11/10 或 11/11）：B3＋B4 同一次：ai_dev、dev_g3、dev_g4、dev_g5、dev150、sheet，各跑 **GRAPHR 開／關** 兩組（推論題才受影響，dev150 只跑一組）；封存 g1／g2 一次（GRAPHR 開）。評審照 B1 規則。
- 之後每次開機只在「有已通過 reviewer 的程式改動」時開；一次開機放完所有待量的旗標組合，不分次。

## 量測變異的處理（建議，PM 照做；門檻與通過規則未動）

1. **同文不重評**：verdict 以 `sha256(question_id + reply 文字)` 快取；文字沒變就沿用上次判決，只評文字變了的題。效果：消除 5/78 的評審翻盤，評審成本降約 85 %。
2. **事實錯誤要兩次確認**：文字變了的題，sealed-judge 判事實錯誤時，用新的 judge 執行再判一次同一題（看不到前次判決）；兩次都判才算；只判一次的記「待確認」並列題號。封存題第二位本來就是 agy 事實把關，維持。
3. **報告加噪音帶**：30 題的開發集，單次差 ≤ 2 題不算變化；ai_dev 推論 26 題差 ≤ 1 題不算；只有超過噪音帶或同一題在兩次以上同方向變才列「改善／退步」。dev150 的 compare 已是逐題比對，維持。
4. **生成噪音不追**：不改 `max_workers=3`（改 1 會慢 2–3 倍、仍不保證逐位元相同）；要判定一個 ≤ 2 題的差異時，在同一次開機內對同一組設定再跑一次 ai_dev（≈ 20 分鐘），不另開機。
5. **封存題不重跑**：封存題每次都算數，不做多數決；變異由 1–3 吸收。
6. **評審能力雙保險**：每次 GPU 後除推論題外，也要把 summary 的 by_type（selection、sizing、no_data、business）列進報告；這次 sizing 2→0 就是漏在這裡。

## 規格大綱（草案，過關門檻由操作員核准）

### Eval-2（評審快取、二次確認、噪音帶）
- 範圍：`eval/` 工具與 sealed-judge agent 指示；不動回答路徑。
- 項目：(1) verdict 快取；(2) FE 二次確認；(3) 報告模板加 by_type 與噪音帶；(4) 回歸測試：用 g2g→g2i 的檔案重放，識別文本 0 翻盤。
- 過關（提案）：重放 g2g／g2i 後 ai_dev 判決差異只剩文字不同的 6 題；sealed-judge 指示更新且 rag-reviewer 通過。

### Guard-1（連結守門＋力矩修正）
- 範圍：`graph1.link`／`chain`、`reason.py` 的 ARM 規則；測試。
- 過關（提案）：ai_dev 推論 ≥ 25/26（噪音帶內）且事實錯誤 0（兩次確認）；sizing 2/2；dev_g3、dev_g4 不低於 g2i 減 1；dev_g5 報數字；dev150 退步 0；封存 g1 該答沒答 ≤ 3、事實錯誤 ≤ 1（不高於 g2g）。
- 改變方向：dev_g5 依標籤分層後，某一層 ≥ 4 題未修好 → 那一層另開小階段，不擴大 Guard-1。

### Graph-R d（接線）
- 條文已核准；實作為 `DEXRAG_GRAPHR=1`，只影響推論路線的候選頁與鏈；每個下降的題逐題解釋。無新門檻。

### Case-1（工程案例入圖）
- 輸入：`docs/CASE_DATA_FORMAT.md` 的 CSV；去識別化由操作員在匯入前完成。
- 項目：(1) `case1.py --build` 讀 CSV 寫 `index/cases.jsonl`（case → symptom／alarm → cause → fix，欄位 product、date、source=case_id；「推測」欄位標 possible）；(2) 推論路線把符合產品與症狀／警報的案例當獨立證據段落，回答以「公司案例」標示，案例永遠不能覆蓋手冊數值；(3) 事實路線不用案例；(4) agy 出可看開發題 20 題（依案例改寫，不含客戶資料）。
- 過關（提案）：案例 ≥ 20 筆才開始量；開發題 20 題中引用到正確案例 ≥ 16，手冊事實錯誤 0，dev150 退步 0；案例少於 20 筆前只做 (1) 並報數字。
- 風險：案例是公司內部資料，只在本機與不訓練的服務（Codex／agy 依現行政策）處理；DEMO 不含。

### Agentic-0（需求量測，不寫程式）
- 用 g2i／C1 的 `evidence` 欄位離線統計推論路線「圖 0 事實且前 10 段無實體頁」比例，以及這些題的 pass 率。≥ 15 % 且 pass 率明顯低 → 寫 Agentic-1 規格（27B 單輪工具呼叫：查圖、查表、再檢索各一次，上限 3 步，每步輸出可驗證引文）；否則不做。

## 規格修改（Fable 2026-11-06，依現行分工；門檻與通過規則未動）

1. MILESTONES Graph-1 Result 加一行（PM 可直接寫）：「2026-11-06 Fable：g2g→g2i 的 rd-018／g3d-003 事實錯誤為評審翻盤（回覆文字相同）；c4ee2ec 使 ai_dev sizing 2→0（rd-035／036 臂長關鍵字在長度後），列為已知退步，DEMO 後 Guard-1 修。」理由：避免後續把評審噪音當程式退步。
2. MILESTONES Reason-1 Result 由「(not started)」改為記錄 g2i 的 by_type 基線（推論 25/26、selection 7/8、sizing 0/2、no_data 6/8、business 3/3、事實錯誤 1 待確認），作為 Guard-1 的「不高於」基準。理由：reviewer 2026-11-05 指出 Reason-1 沒有事實錯誤基線。
3. COLLABORATION「現行分工」評審規則加一句：「文字未變的回覆沿用前次判決；事實錯誤需兩次獨立判決確認。」理由：本檔證據第 1 點。

## 要操作員決定的事（附建議）

1. Graph-1 第 5 項是否 PASSED？建議：通過（條件已達：g4 27/30 一次、ai_dev 25–26/26、dev150 退步 1 且非答錯）。
2. DEMO 思考模式要不要示範？建議：示範，但只用彩排實測 ≤ 60 s 的 5 題；不合格就只口頭說明。
3. 封存題評審變異的處理（同文沿用、事實錯誤二次確認）算不算「通過規則」的改動？建議：不算（判決方法，不是門檻）；若你認為算，請直接核准上面的兩句。
4. 工程案例資料預計何時、幾筆？建議：先給 20 筆試作 Case-1，不等齊。
5. Agentic 27B：同意先量需求（Agentic-0）再決定寫不寫？建議：同意。
6. 下一次 GPU 開機日期（建議 11/10 或 11/11，一次放 Guard-1＋Graph-R 開關兩組，≈ 2 h）。
