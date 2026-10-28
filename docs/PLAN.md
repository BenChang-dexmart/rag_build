# 客服 RAG 計畫總覽

規格以 `docs/MILESTONES.md` 為準；本頁是給操作員看的白話摘要，每次驗收後更新。階段名稱 2026-10-24 改為「英文名-序號（中文說明）」，舊代號寫在括號內，內文、程式設定名、審核檔名、commit 仍用舊代號。

**進度（2026-10-25 22:05）：📍 Dense-2 → Rerank → Benchmark-4 計分 → Gate 全部跑完。Rerank 採用 gte-rr:rr-10（內顯）；holdout_v3 EvidenceMRR 0.753 → 0.804；Gate 採用 C，v3 上 CLARIFY 8/19、ABSTAIN 14/55（目標未達）。驗收報告 docs/ACCEPTANCE-2026-10-26.md、交件包 docs/HANDIN.md。審核全部通過；CLI 示範已實跑。2026-10-26：操作員對 13 項待決的決定已記錄（驗收報告「操作員決定」段；抽查 28 題略過；Gate 防呆 `GATE_ADOPTED` 已加）。四段完成但未標 PASSED：品質目標（作答率 ≥ 95 %、事實錯誤 ≤ 0.5 %）未達。2026-10-26 晚：Benchmark-5 英文開發題 79 題、封存題 holdout_v4 204 題完成。2026-10-27：GPU-1 S1（ANCHORS OK）、S2（S2 OK，8 個重排模型 smoke 8/8）完成；10:20 起 S3 在主機上跑（105,058 組，預估 4.3 h）。**

## 已完成的階段

分數說明：EvidenceMRR 越接近 1 越好。dev = 開發題（可以看、可以調）；holdout = 保留題（只看總分，用來確認沒有調過頭）。v1 = 152 題題庫，v2 = 598 題題庫，兩者分數不能直接比。

| 階段（新名，舊代號） | 做什麼（一句） | 狀態 | 成績 |
|---|---|---|---|
| Parsing 讀 PDF（舊 M1-ING、P1） | 把 PDF 轉成 Markdown，人工對照 PDF 檢查後簽核 | 通過 2026-10-20 | 現行 5 份文件（reBot 已移除） |
| Cleaning 清理（舊 C1） | 清掉頁首、假空格、內部連結等雜訊 | 通過 2026-10-22 | 5 項清理規則，檢索分數只報告不擋 |
| Structuring 分章節（舊 S4） | 依標題把文件切成章節結構 | 通過 2026-10-22 | 結構規則；表格表頭列為已知限制 |
| Chunking 切段落（舊 S5） | 把章節切成適合搜尋的段落（chunk） | 通過 2026-10-22 | 311 個 chunk；3 種替代切法都沒有更好，不採用 |
| Benchmark-1 第一版考題（舊 BV0） | 第一份考題，涵蓋 10 類客服問題 | 完成，併入後續題庫 | 55 題 |
| Benchmark-2 150 題（舊 BV1） | 擴充到 152 題，分 dev 與 holdout | 通過 2026-10-22 | dev 102 題、holdout 50 題 |
| Benchmark-3 600 題（舊 BV2） | 再擴充，由只看文件的 agent 出題 | 通過 2026-10-24 | dev 300 題、holdout 298 題 |
| Tokenizer 斷詞（舊 R1） | 中文兩字一組、型號整串保留 | 通過、凍結 2026-10-20 | 無分數（工具） |
| BM25-1 基本關鍵字（舊 B0） | 純關鍵字搜尋的起點 | 通過 2026-10-20 | BV0：Hit@1 0.319、Hit@6 0.638、MRR 0.435 |
| BM25-2 同義詞、術語（舊 B1） | 產品別名（PJI57＝OMJ1）與文件所屬產品 | 通過 2026-10-20 | BV0：Hit@1 0.319 → 0.489、MRR 0.435 → 0.566 |
| Filter 依產品過濾（舊 S6） | 問到某產品就只搜該產品；加入用語表與產品過濾 | 通過 2026-10-22 | v1 EvidenceMRR dev 0.511 → 0.583、holdout 0.589 → 0.651；污染率 dev 0.194 → 0.028 |
| Trace 查詢工具（舊 S7） | 命令列查詢，印出證據與每筆命中的原因 | 通過 2026-10-22 | 加章節前綴：v1 dev 0.583 → 0.675、holdout 0.651 → 0.665 |
| Dense-1 語意搜尋（舊 S8） | 用本地向量模型搜「意思相近」的段落 | 通過 2026-10-24 | v1 向量單獨：qwen3 dev 0.771、holdout 0.662（關鍵字 0.675／0.665） |
| Fusion 合併兩種搜尋（舊 S9） | 把關鍵字與向量排名用 RRF 合併，已接上答案路徑（BM25＋granite） | 通過 2026-10-24 | v1 dev 0.675 → 0.753、holdout 0.665 → 0.716；v2 dev 0.663 → 0.726、holdout 0.603 → 0.671 |
| BM25-3 型號精確比對（舊 B3） | 查詢含技術識別碼時額外加分 | 通過 2026-10-24，不採用 | dev 0.726 → 0.755，但 holdout 0.671 → 0.664 且 5 題變差，所以不用 |
| BM25-4 寫法統一（舊 B2） | `0x3047`＝`3047h`、`PJI-57`＝`PJI57` 視為同一個 | 通過 2026-10-24，採用 hex＋model | v2 dev 0.726 → 0.743、holdout 0.671 → 0.698 |
| BM25-5 問句常見字（舊 G） | 把「什麼、怎麼」這類字從關鍵字查詢拿掉 | 通過 2026-10-24，量測後不採用 | dev 兩種做法都沒過規則（0.743 → 0.744，但 MRR 下降）；結果留給 Rerank 參考 |
| Dense-2 本地向量擴充 | 比 8 個本地向量模型與 68 種組合，看能不能換掉 granite | 完成 2026-10-25，規則判定不換 | v2 dev／holdout：granite 0.743／0.698；最佳可上線組合 BM25＋qwen3＋emb-gemma 0.781／0.727，但規則選出的 BM25＋emb-gemma（0.758／0.726）在 dev 有 1 題多產品問題變差，未過安全檢查；最佳但本機跑不動：BM25＋qwen3-4b＋bge-m3 多向量 0.812／0.767（9.2 GB） |

## 接下來

這幾段連跑，最後一次驗收（操作員 2026-10-25）；每段都並排比較多個候選。交件期限下週二。

1. **Dense-2 本地向量擴充**：已完成（見上表）。
2. **Rerank 重新排序**：已在本機內顯（OpenVINO f16）完成，規則採用 gte-rr:rr-10（操作員 2026-10-25 恢復，改用內顯，不移到 GPU 主機）。程式與規格保留。
3. **Benchmark-4 新保留題**：寫一份全新的封存保留題。理由：現在的 holdout_v2 已經被 BM25-3、BM25-4 等階段用來把關，不再「沒看過」。放在 Gate 之前。 已完成：185 題（可回答 111、需反問 19、文件沒寫 55）；需反問比計畫少 11 題，記入待決清單。
4. **Gate 把關**：判斷找到的資料夠不夠可靠，決定直接回答、反問、拒答。先做 PASS／CLARIFY／ABSTAIN；ESCALATE（轉人工）等工程確認錯誤清單後再做。

交件後（需要 GPU 主機與本地 LLM，交件後）：

- Context 段落背景摘要：由 LLM 為每段寫背景說明，只用於搜尋。
- Generation 寫答案：本地 LLM 依證據寫回答，並檢查引用。
- Ops 上線維運：查詢紀錄、回饋進題庫、保留題輪替。
- Image 圖片描述：多模態模型描述文件圖片，放進向量庫。

## 名詞解釋

- **BM25**：傳統關鍵字搜尋，詞出現得越稀有、越集中，段落分數越高。
- **dense／embedding（向量）**：把一段文字變成一串數字，意思相近的文字數字也相近，可以搜到用字不同但意思相同的段落。
- **RRF fusion（合併）**：把兩種搜尋各自的名次換成分數（1／(60＋名次)）加起來，兩邊都排前面的段落會排最前。
- **rerank（重新排序）**：用較慢但較準的模型，把前面找到的少數候選重新排名。
- **Gate（把關）**：決定搜到的資料夠不夠好；不夠就反問或拒答，而不是硬答。
- **dev 題／保留題（holdout）**：dev 題可以看、可以調；保留題封存，只看總分，用來確認沒有調過頭。
- **EvidenceMRR**：正確證據段落排第 1 得 1 分、第 2 得 0.5 分、依此類推、沒進前 6 得 0，所有題目取平均。
- **Hit@k**：正確段落出現在前 k 名的題目比例（Hit@1 = 第一名就對）。
- **chunk**：切好的段落，是搜尋與引用的最小單位。
- **ablation**：一次只開一個功能、其他不變，量這個功能到底有沒有用。

## 接續步驟（下次 session 從這裡開始）

2026-10-27 凌晨狀態：Benchmark-5 完成並審核（第三輪無問題）。GPU-1 S2 / S3 與本機步驟的程式已寫（gpu.py `--s2-inputs`、`--s2`、`--pairs`、`--s3`、`--tigpu`、`--freeze`，`retrieve.py --gpu1`；gpu_s2.sh、gpu_s3.sh、gpu_boot.sh；`gpu_pack.sh s1|s2|s3`；runbook S2 / S3 段）；英文開發題 79 題已在本機嵌入所有既有 lane。程式審核原文 `reviews/2026-10-27-GPU1-S2S3-code-review.md`。GPU 主機未開機。這台筆電只有 6 GB 記憶體：載入模型的工作與完整 pytest 一次只跑一個。

1. 先讀 rag/CLAUDE.md、docs/PROJECT_CONTEXT.md（「目標收斂」）、docs/MILESTONES.md（GPU-1 與其 Result 段的「Spec-vs-code differences」給操作員決定）、本檔。
2. S1（要操作員在場）：照 docs/GPU-RUNBOOK.md 第 0–8 步，第 0 步：`.venv/bin/python gpu.py --anchor-ref && ./gpu_pack.sh s1`。開機、關機由 claude_2 執行（`aws ec2 start-instances / stop-instances --instance-ids i-0c69a8517c63b94f1 --profile isaac --region ap-northeast-1`）。
3. S2（要操作員在場，可接在 S1 後同一次開機）：`.venv/bin/python gpu.py --s2-inputs && ./gpu_pack.sh s2`，照 runbook S2 段。回來後 `gpu.py --pairs` 看組數與時數。
4. S3：`./gpu_pack.sh s3`，最晚 15:30 開始，`gpu_s3.sh <當天>T21:30+08:00`。之後本機 `gpu.py --tigpu`（不在 22:00–23:00）、`.venv/bin/python retrieve.py --gpu1`、`gpu.py --freeze` 並 commit 凍結檔。
5. 尚未寫：S4（凍結後 holdout_v4）與 v4 盲測報告；T48 / T24 選中組合的單一 process 量測。
**2026-10-27 10:20 狀態**：主機 i-0c69a8517c63b94f1 開著（09:20 開機）。S1、S2 結果已在本機（`gpu_job/out/`、`index/gpu/`）。`gpu_job/pairs.json` 與 `gpu_job/s3_job.tgz`（sha ae0dd2af…）已建好；S3 以 `gpu_s3.sh 2026-10-27T21:30+08:00` 在主機背景跑，log `~/rag/gpu_job/out/s3.log`（完整 `s3_full.log`）。主機 sshd 是暫時 `systemctl start ssh` 開的；SSH 通道 `localhost:2222`（SSM port forward，閒置會斷，重開即可）。接下來：S3 出現 `== done` 後取回 `rag/gpu_job/s3_result.tgz` 並 `tar xzf`；主機第 7 步刪資料（保留 .venv-gpu 與模型快取）＋ `sudo systemctl stop ssh`；claude_2 關機並確認 stopped；本機 `gpu.py --tigpu`（不在 22:00–23:00）→ `retrieve.py --gpu1` → `gpu.py --freeze` 並 commit。

**2026-10-27 16:30 狀態**：S3 與 TMAX 加跑完成，主機已刪資料並關機（stopped，16:18）；`--tigpu`、`retrieve.py --gpu1`、`--freeze` 完成並 commit。不限硬體（TMAX）最佳：BM25＋bge-m3＋emb-gemma＋qwen3-rr-8b 重排前 50，EvidenceHit@6 0.986（基準 0.901）；48 GB 卡（T48）最佳：BM25＋bge-m3＋m3-colbert＋mxbai-rr-large 重排前 50，0.976。下一步：S4（holdout_v4 盲測，需要再開機一次，程式未寫）。主機 `ssh.socket` 仍 active，下次開機先 `sudo systemctl disable --now ssh.socket`。

**2026-10-27 17:45 狀態**：S4 完成（主機已刪資料、停用 ssh.socket、關機）。holdout_v4 盲測（只跑一次，`eval/results/GPU1_v4.json`）：現行 0.868 → TMAX 0.975（22 題變好、0 題變差）、T48 0.966；沒有任何等級比現行差。T48 單一程式實測 8.2 GB、0.85 s，在 16 GB／1 s 限制內（配置時仍以加總 12.2 GB 為準）。下一步：rag-reviewer 審核 S4，操作員驗收；之後是 Gate／LLM 回答階段（混入率 8–11 % 要在那裡處理）。

**2026-10-27 19:30 狀態**：GPU-1 結案（操作員「照現狀結案，差距交給新階段」；MILESTONES GPU-1 末段的驗收決定）。下一階段 Filter-2（產品辨識＋Gate 重定）：grilling 共識已達成，規格草稿在 scratchpad（`filter2-spec-draft.md`）送 fault-finder 審核中；操作員核准後才寫進 MILESTONES。要點：數字＋指稱詞辨識產品（57／78／106 那顆、the 106 drive）、過濾沿用、Gate 在 TMAX 與 T48 路徑各自重定、新封存題 holdout_v5 約 200 題（一半產品辨識）、三條目標（放行題混入 ≤ 1 %、證據率不掉、應作答題放行 ≥ 95 %）、dev 沒達標就不打封存題、需開一次 GPU 主機（約 US$5）。

**2026-10-27 19:05 狀態**：Filter-2 規格經操作員核准，已寫進 MILESTONES（c9ebffc）。兩個子代理在本機並行（都不載模型、不 commit）：(A) 開發：`short_refs.json`、偵測器 `short_ref`、`retrieve.PATHS`、`gpu.py` 參數化、`test_filter2.py`、`retrieve.py --filter2-routes`（只算第一階段路由，不讀重排分數）、`gpu.py --f2-freeze1`（寫好不執行）；(B) 封存題工具：`eval/bv2.py --stage bv6`、`test_bv6.py`、`/home/ben/dexmart-rag-sealed/bv6/gen6.py`。順序：A 完成 → reviewer → claude_2 commit → 跑 `--f2-freeze1` 並 commit（凍結第一段）→ 之後才看重排分數、做 S5a pair 清單與打包 → 開機 S5a。B 完成 → 審核 → `bv2.py --stage bv6 plan holdout` → 出題流程（Benchmark-5 做法，可中斷續跑）。若中斷：看 `git status`，未 commit 的改動是子代理的成果，先跑 `test_filter2.py test_bv6.py` 再交 reviewer。

**2026-10-27 19:30 狀態（操作員「做一個段落」，在這裡停）**：Filter-2 開發子代理正在修程式審核第一輪的 3 項（未 commit；`git status` 裡的 retrieve.py、gpu.py、eval/benchmark.py、short_refs.json、test_filter2.py、Filter2_routes.json 都是它的成果）。Benchmark-6：29 批寫完（187 題）；H02–H29 盲驗完成，比對第一輪 109 題一致、61 題有爭議；H01 已修好、重新 strip，盲驗未開。續跑：
   - 開發子代理已完成第一輪 3 項修正（未 commit）：test_filter2.py 28 passed／3 skipped，RAG_SLOW=1 三個慢測試通過，test_rag／test_gpu1／test_bv5 241 passed。`Filter2_routes.json` 重跑後只多 1 題 abandoned（ho2-035，全形逗號被 NFKC 轉成「,」，57 不算獨立數字；改規則要操作員決定）。下一步：reviewer 第二輪。
   - 開發：之後跑 `PYTHONPATH=$PWD/.venv/lib/python3.14/site-packages python3 -m pytest -q test_filter2.py test_bv6.py`，交 reviewer 第二輪，通過才 commit，再跑 `gpu.py --f2-freeze1` 並 commit 凍結檔。item 10（alias 建索引檢查）還沒寫。
   - 封存題：H01 盲驗（brief `/home/ben/dexmart-rag-sealed/bv6/briefs/verifier-H01.txt`）後 compare；有爭議的批開 adjudicator（H02–H20 的 brief `briefs/adjud-HNN_1.txt` 已產生；H21、H22、H23、H29、H01 用 `gen6.py adjud ho6-HNN 1` 產生）；之後 re-verify、samefact、audit、merge 成 `eval/holdout_v5.jsonl`＋`v5_expect.json` 並 commit。進度記在 `reviews/2026-10-27-Benchmark6-agent-log.md`。
   - 子代理同時最多 20 個。

**2026-10-28 02:30 狀態（明天到公司前，筆電能做的都在做）**：
   - Filter-2 程式審核第二輪「需要修改」：只缺 `GPU1_v4.json` 重跑逐 byte 相同的慢測試（開發子代理在補）。原文已存 `reviews/2026-10-27-Filter2-code-review.md`。
   - **明天第一件事：操作員決定 ho2-035 逗號規則**（`，57 那顆` 現在認不出產品）。改的版本已在 scratchpad 預備成 patch（`f2-comma-variant.patch`、`f2-comma-variant-milestones.txt`，含 dev 路由變化數）。決定之後：
     - 改：套 patch → 改 MILESTONES 2(b) 並註明日期 → `test_filter2.py` → reviewer → commit。
     - 不改：直接 reviewer 結論 → commit。
     - 兩種都接：`python3 gpu.py --f2-freeze1` → commit `eval/results/Filter2_freeze.json` → S5a pair 清單（開發子代理寫好的指令，見 runbook S5a 段，開機前印 pair 數）→ `./gpu_pack.sh s5a` → 開機 S5a（約 US$2）。
   - Benchmark-6：第一輪裁決全部完成，1 題刪除（ho6-H08-02），8 題改寫要重新盲驗。發現每批名額限制讓裁決者刪掉也有答案的段落；改成全體每段最多 4 題（操作員規則照字面）＋檢查原因寫進封存目錄，子代理在改 `eval/bv2.py`。之後：第二輪裁決補回段落 → 重新 strip 有改寫的批 → 重新盲驗 → samefact、audit、merge。ref:none 現在 8 題（zh、en 都不到 8，不分語言報）。
   - 驗收清單加一項：程式的 abandoned 定義比 2(b) 字面窄（只影響回報計數，不影響路由）。

**2026-10-28 02:50 狀態（S5a 已可開機）**：
   - 逗號規則：claude_2 決定（操作員授權 2026-10-28），MILESTONES 2(b) 已改並註明；dev 路由 25 → 26、abandoned 0、harmful／off-label／partial／rerouted 0。
   - Filter-2 程式審核第 4 輪「可以合併」，commit 4051b4e；凍結第一段 commit 394b919。
   - `gpu.py --s5a-pairs`：379 題；mxbai-rr-large 要打 825 組（約 0.004 h），qwen3-rr-8b 要打 719 組（約 0.016 h）；打包 `gpu_job/s5a_job.tgz` sha e78308f1…。主機時間主要是開機和載模型。
   - **明天到公司**：照 `docs/GPU-RUNBOOK.md` S5a 段第 1–8 步（開機前先看上面數字；第 5 步日期改成當天，`gpu_s5a.sh <當天>T21:30+08:00`）。回來後 `gpu.py --s5a-merge` → `RAG_SLOW=1` `test_filter2.py` → `retrieve.py --filter2` → commit → `gpu.py --f2-freeze2` → commit。dev 沒達標的路徑不打封存題。
   - Benchmark-6：裁決與重複事實檢查完成，29 批檢查 0 問題；正在逐題檢查 CLARIFY／ABSTAIN（H07、H08、H28、H29），之後最後一次 overlap、merge 成 `eval/holdout_v5.jsonl`＋`V5_EXPECT`。

**2026-10-28 03:10 狀態（筆電能做的都做完了）**：holdout_v5 168 題已 commit（dd66e5f）；S5b 程式審核通過、commit（7533caa）；慢測試 51 passed。MILESTONES Filter-2 加了 Result 段（進行中紀錄＋驗收清單）。下一步只剩開機：照 runbook S5a 段跑，回來 `--s5a-merge` → `RAG_SLOW=1 test_filter2.py` → `retrieve.py --filter2` → commit → `--f2-freeze2` → commit；dev 達標的路徑才做 S5b（runbook S5b 段：`embed.py --v5` 每個 lane、`--s5b-pairs`、打包、開機、`--s5b-merge`、`retrieve.py --filter2-v5`）→ rag-reviewer → 操作員驗收。

**2026-10-28 晨間狀態（筆電端全部完成）**：
   - rag-reviewer 審 holdout_v5「有條件通過」（`reviews/2026-10-28-Filter2-Benchmark6.md`）；三項 🟡 已處理：名額改成只算出題段落、其他也能回答的段落標 `alt:`（commit 1578100，審核 `reviews/2026-10-28-Benchmark6-alt-cap-review.md`）；none／compare 不足由 claude_2 接受；不做 bv6 操作員抽樣表。
   - 補回段落：12 題各補回一個被名額擋掉的答案段落，5 題本來就不缺；重新 merge 仍是 168 題、0 錯誤、各格與 `V5_EXPECT` 相同（commit c440943）。
   - 下一步不變：到公司照 runbook S5a 段開機（見 03:10 段）。

**2026-10-28 10:40 狀態**：S5a、S5b 都跑完，主機已刪資料並關機（stopped 10:30）。dev 兩條路徑達標；holdout_v5 兩條都沒達標（TMAX 混入 1.17 %、放行 85.7 %；T48 2.11 %、85.7 %；證據率兩條都不變差）。主因：產品辨識在新題的召回率 zh 0.625、en 0.75；另外文件沒寫的 14 題 Gate 一題都沒拒答。最終審核「有條件通過」（`reviews/2026-10-28-Filter2-final.md`），已處理。等操作員決定：結案方式與下一階段。

**2026-10-28 11:30 狀態**：Filter-2 PASSED（照 A 結案）。LLM-1 規格經三輪挑錯、操作員核准（「80 %」「不用管預算」），已寫進 MILESTONES。主路徑 T48、每題 3 秒；候選 Qwen3 14B、Qwen 3.6-27B、Gemma 4 26B MoE；dev 用 v2 dev＋en dev＋dev_v5（用過的 holdout_v5）；新封存題 holdout_v6（Benchmark-7，`ho7-`）。順序：(1) Benchmark-7 寫題 brief 先定稿並記 sha256（在讀 dev_v5 之前）；(2) 開 Benchmark-7 出題（子代理，可並行）；(3) holdout_v5 → `eval/dev_v5.jsonl`＋pair 複製到 `index/gpu/`＋測試；(4) LLM-ID／LLM-ANS 程式、prompt 第 1 版、主機 runtime 腳本；(5) 開機跑 dev。

6. 封存：主線程不開 `eval/holdout_v3.jsonl`、`eval/holdout_v4.jsonl`、`/home/ben/dexmart-rag-sealed/`；agent 回報只給數字與 id。

測試：`PYTHONPATH=$PWD/.venv/lib/python3.14/site-packages python3 -m pytest -q test_rag.py test_bv5.py test_gpu1.py`

**2026-10-28 23:00 狀態**：LLM-1 結案（操作員「先照A結案」，其餘委由 claude_2）。選定 gemma4-26b-moe；holdout_v6 (a)(b)(c) 達標、(d) 0.553 未達（17 題反問、0 題答錯），紀錄在 MILESTONES LLM-1 Result 末段。主機已清理並 stopped（22:05）；**主機 22:00 自動關機，晚上開機要算進去**。下一階段（生成答案）開始前先處理：(1) 考題來源：三份 PJI 文件已被 dev 用盡，新題改用其他文件或舊 chat-bot 的真實客戶問題；(2) 門檻精度：改成信賴區間或「允許錯幾題」，不再用小數點三位的比率判 1–2 題的差距；(3) 規則修改「閘門反問＋LLM 說沒答案 → 拒答並附提示」在 dev 驗證；(4) 第一次開機順便補 TMAX 報告列（`llm1.py --pairs --tmax gemma4-26b-moe`、`--ans-requests --tmax`、`--tmax-score`）；(5) 與舊 chat-bot 盲測對打（三項顯著勝出，只送 dev 題）。

**2026-10-28 23:30 補記**：下次開機第一件事是主機模型快取清理（操作員指示；步驟與保留清單在 `docs/GPU-RUNBOOK.md`「模型快取清理」段），之後才上傳。接著補 TMAX 報告列、（若操作員要）互動試問工具。
