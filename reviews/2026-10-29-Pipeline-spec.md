# Pipeline 固定流程草稿 — 挑錯審核（2026-10-29）

審核者：獨立 general-purpose 代理（唯讀），只拿到 `docs/PIPELINE.md` rev 1、PROJECT_CONTEXT、MILESTONES、PROCESS-ISSUES 與 repository，沒有拿到 claude_2 的結論。
結果：19 項（🔴 6、🟡 10、⚪ 3），claude_2 全部接受，rev 2 已修正（見 `docs/PIPELINE.md` 文末）。claude_2 另外查證了 #1（`LLM1.json` gemma `gate_fit.thresholds = {"t_lex": None}`）、#3／#4（MILESTONES Planned order 15 原文）、#11（`llm1_host.latency` docstring）。

## 審核原文

🔴 必修
1. 第 11 列寫錯 Gate 擬合。`Gate_fit_T48.json` 是 Filter-2 的擬合（t_lex 10.23）；凍結的 LLM-1 選定是 `eval/results/LLM1.json` → `configs["gemma4-26b-moe"].gate_fit`，thresholds {"t_lex": None}，hash 與 `LLM1_freeze.json` part2 `gate_fit_sha256` 相符。None 在 `retrieve.decide`（retrieve.py:1889-1902）關掉詞彙拒答，ABSTAIN 只來自零命中或 LLM-ANS「no」；「partial」維持 PASS（LLM-1 item 4）。主機 `llm1_host.latency` 用的是 Filter-2 擬合（llm1_host.py:254）。
2. Wilson 規則被寫成已採用，且不夠精確。PROCESS-ISSUES §六只記 #1 已決定；未說明單尾或雙尾、看哪個界；Wilson 不適用混入率（top-6 平均，Filter-2 用 bootstrap）、證據率「變差 ≤ 變好」、延遲 p95、(c) 的 CV 平均；n = 0 未處理（Filter-2 算未達）；漏掉 #2 的「每個目標先算需要幾題」，否則小格永遠「不確定」（0/70 上界 0.052 > 0.01）。
3. 答案評分推翻已核准規則。Planned order 15（MILESTONES L931）「human-labeled answer benchmark before any LLM judge」；RETRIEVAL_ROADMAP 第 10 列「人工標 50 題正確答案後才用 LLM-judge」。`answer_key` 是自由文字，比對即 LLM 評分。應列為操作員決定。
4. 漏掉已核准的引用檢查：「every cited ID must be in the query's retrieved set, else blocked」（Planned order 15、P1 item 38 (b)）。
5. 生成模型被預先選定。Planned order（2026-10-22）「the model is chosen at stage 15 with the answer benchmark」；LLM-1 item 9 只涵蓋 ID＋ANS。
6. 勘誤登錄被標成 claude_2 可獨立完成。操作員 2026-10-25 (3)「ESCALATE 等工程部確認勘誤登錄」；Planned order 14「errata registry after engineering confirmation」。skill 勘誤檔混有機器狗 bench 資料（E3 依據、實測觀察段），不得成為客戶證據。

🟡 應修
7. chat-bot 對打被降級。Planned order 2026-10-28：生成階段含 dev 盲測、三項全部顯著勝出；LLM-1 驗收指定它是 CLARIFY+no→ABSTAIN 的最終判定；Benchmark-8（CANopen／MIT、無產品）測不到這條改動。
8. 最終驗收被改寫。目標收斂：≥ 600 題真實問題、工程部核對。
9. 未核准的需求：多輪對話、第 3 列分流規則、第 14 列「改成 ABSTAIN 或重寫一次」、第 13 列拒答文字（目標收斂延後，且漏了反問提示）、第 10 列截斷。
10. T48 依據不對。GPU-1 item 2 說 TMAX 是主結果；T48 是 Filter-2 驗收（3）起為 LLM-1 的 3 秒主路徑；目標收斂回應 ≤ 15 秒；「lead with best-quality config」方向相反。
11. §四.2 與 Package-1 說錯現況。`llm1_host.py latency`（L250 起）已在主機現場跑新問題全程；本機已存分數只能重播；GPU 路徑 `retrieve()` 回 gate `UNAVAILABLE/OTHER_PATH`（retrieve.py:2253-2261）。
12. 查表範圍過強。skill 註明 parameters.json 以外參數意義未知；lookup.py 沒有 MIT 欄位表（只有 cob、mit-error）；代理抽的表沒有人工核對就成為權威證據。
13. 規則 7 缺核准例外：dev 題可送 chat-bot 一次。
14. 漏掉 14b（段落背景摘要，在 15 之前）。
15. 漏掉 #1 的後果：PJI 產品答案在封存題沒有盲測。
16. 「約 600」與草稿自己的 Wilson 規則矛盾：雙尾 95 % Wilson 零錯上界 3.84/(n+3.84) ≤ 0.005 需 n ≈ 765；600 是單尾 rule of three。確定性檢查抓不到「文件沒寫卻答」。

⚪ 註記
17. 章節引用錯：分流是 §七／§九 不是 §三；可替換是 §十六 不是 §十。
18. 正式硬體是操作員決定，不是「排除」；在那之前延遲只報（PROCESS-ISSUES #6）。
19. 證據包漏 entities、confidence / diagnostics；第 2 列漏 LLM-ID `excluded`（amendment A）；§六漏開機先清模型快取（f6180f1）；引用頁碼應允許範圍（PROJECT_CONTEXT「不要製造假精準 citation」）。

已驗證正確：DEFAULT_DENSE／DEFAULT_RERANK（retrieve.py:62-63）、PATHS["GPU1-T48"]、visible／short_ref／short_refs.json／tokenizer.py／terminology.json 存在、skill 17 參數 26 物件、E1–E5、dev 547 題且有 LLM-ANS 輸出；誰能做的表其餘位置正確。
