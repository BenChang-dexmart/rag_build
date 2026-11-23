# PM 待辦（合併完成後寫進 TASKS，11/24 上午一批處理）

來源：`reviews/2026-11-23-Corpus-Update-1-fixes.md`（有條件通過，無 🔴；R5 R6 = 38af7cb，修正清單共 50 筆）與衍生資料審核第 4 輪。

PM 決定（2026-11-23）：
1. R5 把操作員判定 B 套到 DEV-UM：接受。註記已寫「操作員 2026-11-23」，不另加「未確認」。
2. m1-um-zh／m1-um-en p14 的 04-01~04-04 結尾位址 0404h／4004h：照 R6 改 0403h／4003h（規則明確）。
3. m1-um p14／p15 減速時間與緩加速時間同 ID 同位址、無註記：補 `[手冊不一致]` 並列兩種讀法，不把判定 B 外推到 M1（B 的依據是 DEV 的 M2 編排）。bvp-com-zh p19 已有註記，不動。
4. R3 註記旁的舊瓦數（40W／50W／100W）被引用時，回答附提醒：「此為舊版印刷值；以新版規格書為準：5 Ω 以上、至少 60 W，實際功率依慣量而定」。
5. `corpus_v3/verify.py` 的 UNCERTAIN 補 `截圖印`、`依新版規格書`，拿掉對應 waiver。
6. `docs/MILESTONES.md` 補 Corpus-Update-1 條文與 Result 段。
7. 封存答案鍵對齊 R1–R6（sealed-judge，11/25 封存回歸前）。

2、3、5 會動語料 → 衍生資料與索引要重建，併入 11/24 的 GPU 第 2 場，不插進今天的合併與第 1 場。

## Cloud-Trial-1（fable-planner 裁定 `reviews/2026-11-23-fable-CloudTrial1-spec.md`：縮小後開工）

- 最小集合：CT-1'、3'、4'、6'、7'、8'、9、10'、11(b)、12、13、15；延後 CT-2、5、16。
- 不另開 GPU 驗收場：安裝演練併入 11/25 第 3 場尾（約 20 分鐘），11/26 Gate-2 裝的 release 就是試用 release。
- 11/24 開工三條線（Opus，檔案不重疊）：CT-a web（工單＋讚倒讚）、CT-b 營運（試用報表、開機時數、set-password、開帳號）、CT-c 打包。PM 先固定 CT-9 欄位表與兩種工單事件欄位名。
- 注意：`gpu_prod1.py:68` 寫死 CHUNKS_SHA，新索引後 Gate-2 也要改。
- 要操作員：主機與存取（IT）、費用方案與上班時段、試用名單（≤10 人同時用）與 admin／rd 人選、題目原文保存與 AI 能否讀真實題目。

## Truth-1（fable-planner 裁定 `reviews/2026-11-23-fable-Truth1-spec.md`：照修改後條文開工）

- 做法：查資料回答後加一次語意核對（新 `truth_check.py`，接在 `_ask_fact`；`reasoning()` 的 verified_claims 迴圈同步），yes／partial／no；partial 保留並標推論。
- 11/24：Opus A 開發（先於 Answer-1 提交）、haiku-worker 做 replay 打包、sealed-judge 分層；晚上 GPU 第 2 場跑 T7（約 10 分鐘）。11/25 依 T7 事先寫定的規則定 strict／lenient，晚上第 3 場跑開關關／開兩列。
- 停損：T7 規則 (i) 兩次不過 → 交 fable-planner；correct 回覆被誤判 no 的 claim 修訂後仍 > 2 → 開關維持關，以「量測完成、未採用」結案。
- PM 定案（評分規則已授權）：標明「推論」的句子，與手冊矛盾才算錯；手冊沒寫但不矛盾不算錯。Truth-1 過關後預設開啟，Gate-2 量含它的系統。
- 照實：開發題只有 rd-023 可驗證，封存確認錯誤能碰到的是 0–2 題，11/26 數字不會因它大幅變動。
- 開發線合併（PM，省 token）：Answer-1 A1–A4＋Select-1 S1–S6 併成「產品辨識＋反問條件＋選型比對」一條線；產品辨識與 registry 由 Answer-1 那邊改，`reason.selection` 與 `entails` 由 Select-1 那邊改，`flow.py` 都不碰。
