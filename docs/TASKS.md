# 任務清單（rag）

claude_2 開始或完成一件事就更新這個檔；右側面板（mod `rag-tasks`）每幾秒讀一次。
格式：`- [ ] 標題 @負責人`，完成改 `- [x] 標題 @負責人 YYYY-MM-DD`；縮排兩格的行是點開後的詳細內容（做了什麼、結果數字）。
分組：等你決定（操作員待辦）／進行中／下一步／未來計畫。完成項目留在原組，面板把當天完成的畫槓、較舊的收進「已完成」。

## 斷點（隨時可停，下次從這裡接）
最後更新：2026-11-04 18:00（台灣時間），操作員「先暫停晚點繼續」。GPU 主機已關機。所有 Codex／agy 已停。
- 進行中的東西在分支 `wip/graph1-round7`（commit 4dc23a4，未合併 master）。下次直接在這個分支繼續；全部測試綠了再合併回 master。
- 狀態：
  - `graph1.py` 建圖＋查詢通用化：`test_graph1.py` 5 過；查詢通用化的 Codex 被中斷，沒寫報告，下次先看 `git diff master -- graph1.py` 是否完整（不應再寫死 EBRAKE／broadcast，已確認 0 處）。
  - Reason-1 第 7 輪（`reason.py`）：做到一半，`test_reason1.py` 1 個失敗（`test_full_model_code_does_not_expand_shared_suffix`，型號對應那項）。用 `docs/briefs/2026-11-04/fix8_brief.md` 重跑 Codex。
  - 抽關係：完成 4 組（DEV 使用手冊、DEV＋LC1 通訊、BVP＋AFS、LC1＋OMX＋OMS＋RMS1＋CiA402）；未完成 3 組：M1（m1-um-zh、m1-um-en、m1-ss）、EV（ev-um、ev-ss-zh、ev-ss-en、ev-com-en）、CANopen（canopen-zh、canopen-en）。用 `extract_brief.md` 把 {DOCS}／{FILES} 換成那組重跑（brief 已加「你是開發者，不是唯讀顧問」，否則 Codex 會因 docs/ADVISER.md 拒絕）。
  - agy 第 6 輪第二評審：被中斷，用 `agyjudge6_brief.md` 經 `bash agy_run.sh <brief> <out>` 重跑。
- 重跑一個 Codex：`codex exec -m gpt-6-luna -c model_reasoning_effort='"high"' -s workspace-write -C /data/Dexmart/rag "$(cat docs/briefs/2026-11-04/<brief>.md)" < /dev/null`
- 之後：`DEXRAG_MVP=3 python3 graph1.py --build`（丟掉引文不在原頁的關係）→ 離線查 12 題 → 開 GPU 跑 ai_dev（`DEXRAG_GRAPH=1`）與封存題 `/data/graph1-sealed/holdout_g1.jsonl`（只看數量與 id）→ 推論題正確頁 ≥ 22/26。
- DEMO 前要重建 pack（主機 `.demo_pack` 已刪）。

## 等你決定
- [ ] 工程案例（真實故障處理紀錄）@操作員
  推論題的案例庫目前只有 8 個種子案例；越多真實案例推論越準。
- [ ] 手冊矛盾給產品部確認 @操作員
  M1/DEV/LC1 工作溫度 -20～45 vs 0～40；DEV 電源 20 vs 24 V；EV K045CQ 英文 12 V/200 W vs 中文 24 V/350 W。
- [ ] 48 GB 主機採購 @操作員
  27B int4 權重 16.5 GiB；48 GB 可留約 18–20 GB 給 cache 與系統。
- [ ] Reason-1 與 Graph-1 最終驗收 @操作員
  測試、rag-reviewer 審核之後交你決定是否 PASSED。

## 進行中
- [ ] Reason-1 第 7 輪：型號對應 rd-029、路由 rd-037、推論講太滿 @Codex
  只改 reason.py；EVDR／EVER 不可混；耐振等工程詞不進業務路由；可能原因必須保留「可能」。
- [ ] Graph-1 查詢規則通用化 @Codex
  只改 graph1.py；拿掉寫死的 12 題字詞，改用圖上節點與別名比對（中文數字、全形、英文、hex）。
- [ ] 第 6 輪第二評審（獨立於 Codex）@agy
  兩個不同模型評同一份答案，差異處由 claude_2 對原文判定。
- [ ] Graph-1 擴到全部手冊（7 個 Codex 並行抽關係）@Codex
  分組：M1／DEV 使用手冊／DEV 與 LC1 通訊／EV／BVP＋AFS／LC1 規格＋OMX＋OMS＋RMS1＋CiA402／CANopen。
  每條關係附頁碼與短引文，交件前無效引文須為 0；之後建圖並把查詢規則通用化（目前寫死 EBRAKE、廣播等字）。

## 下一步
- [ ] Graph-1 上 GPU 測（DEXRAG_GRAPH=1）@claude_2
  門檻：推論題正確頁 ≥ 22/26；agy 新題（/data/graph1-sealed，30 題）同比例。
- [ ] dev150 不退步、sheet 測試、rag-reviewer 審核 @claude_2
- [ ] DEMO 前重建 pack（DEXRAG_MVP=3 python3 mvp3_gpu.py pack）@claude_2
  主機上的 ~/rag/.demo_pack 已刪、dexmart-demo 已停；下次 DEMO 開機會從 pack 重裝，pack 必須與 DEMO 預設路徑一致。
- [ ] DEMO 整合（11/8 截止）與彩排 @claude_2
  11/8 前 Graph-1 驗收通過才整合；否則 DEMO 用現行版本。

## 未來計畫
- [ ] 資料夾搬家（DEMO 後）@claude_2
  依 docs/FILEMAP.md 提案搬進 archive/，同步凍結清單與測試。
- [ ] 多輪對話（漸進式診斷多輪版）@claude_2
- [ ] Deploy-1：T48 主機＋路由＋工單、公司 Google 登入 @claude_2
- [ ] 數據中台：手冊單一來源＋版本 @claude_2
- [ ] 評測中台：agent 品質管理，v1 只含客服 RAG @claude_2
- [ ] demo_purge（11/9 DEMO 結束後）@claude_2

## 今天完成
- [x] 第 6 輪評分（校正後標準）@Codex 2026-11-04
  正確 10、部分 22、錯 4、該不答而不答 8、該答沒答 4；事實錯誤 1（rd-029 型號對應）；太長 5、太保守 3。
  9→1 多半來自標準校正，不全是程式進步；部分正確偏多的主因是推論題正確頁 14/26。
- [x] GPU 主機關機 @claude_2 2026-11-04
  13:39 開機、約 17:46 關機，約 4.1 小時（約 US$13）。
- [x] Reason-1 第 6 輪 GPU 測試（只跑 ai_dev think off）@claude_2 2026-11-04
  48 題約 25 分鐘；與 5b 幾乎相同：回答 35/48、推論題正確頁 14/26、建議保留 14/54（5b 13/54）、平均 199 字（5b 203）。
  think on 與 dev150 依操作員指示不跑；結果 gpu_job/reason1_out/r6/。
- [x] Reason-1 第 5b 輪：已驗證事實當前提、清掉照抄格式 @Codex 2026-11-04
  GOLD 前 13 題建議保留 18／丟 10（第 5 輪 48 題只保留 3）；commit e5d0980。
- [x] Reason-1 第 6 輪程式（回答品質）@Codex 2026-11-04
  41 測試通過；commit 426a3d7。
- [x] 規格表 243 筆對照 PDF 原頁 @agy 2026-11-04
  243/243 吻合；eval/reason1/spec_pdfcheck_agy.jsonl。
- [x] Graph-1 規格（操作員核准）與 G0 盤點 @claude_2 2026-11-04
  12/12 漏掉的推論題可由實體連到正確頁；commit ff64131。
- [x] Graph-1 驗收新題 30 題（封存）@agy 2026-11-04
  警報 10、I/O 6、協定 6、保護 5、參數 3；中 20 英 10；引文全部在原頁。
- [x] 檔案地圖 docs/FILEMAP.md、零散檔案收進 git @claude_2 2026-11-04
  commit 6407e8e、8006bb4；搬家延到 DEMO 後（舊審核凍結清單綁路徑）。
- [x] GPU 主機清掉 175 GB 不用的模型 @claude_2 2026-11-04
