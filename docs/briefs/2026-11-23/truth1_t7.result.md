# Truth-1 T7 結果（模板；決定規則在跑之前寫定，2026-11-23）

> 依 `reviews/2026-11-23-fable-Truth1-spec.md` T7。本檔的「決定規則」與「定義」在 GPU 跑之前提交，跑完只填數字，不改規則。
> 數字由 `eval/truth1/replay.py report` 算出（規則也在程式裡，輸出 `rules.i`–`rules.iv`）。

## 啟動（GPU 第 2 場，PM 執行）

- 先決：主機已開、SSM tunnel 在 127.0.0.1:2222、工作樹乾淨（啟動器拒絕未提交的變更）。
- 只跑 T7（約 15 分鐘主機時間，**估計**）：`bash flow1s2_launch.sh --upd1 --truth1-only [HH:MM 截止，預設 21:15] [cap 分鐘，預設 150]`
- T7 加開發題回歸（同一個 vLLM，T7 先跑，再跑 `matrix.py run --flow`；約 55 分鐘，**估計**）：`bash flow1s2_launch.sh --upd1 --truth1 [HH:MM] [cap]`
- 封存側（可選）：sealed-judge 先用 `python3 eval/truth1/replay.py prepare --matrix <封存 matrix.jsonl> --sets <sets.json> --ids <題號> --out <封存目錄>/truth1_input.jsonl` 做輸入；啟動時加環境變數 `TRUTH1_SEALED=<該檔>`。主機上只放在 `/home/ubuntu/truth1/sealed/`（700／600）；結果 `out/truth1_sealed/verdicts.jsonl` 只有題號與判決，沒有題目或回覆文字。
- 先在本機試：`bash flow1s2_launch.sh --upd1 --truth1 --local`（打包、驗證、在解開的 engine 上用假判決跑一次 replay，不連主機）。
- 主機根目錄 `/home/ubuntu/truth1`（不動 `upd1`、`rag`）；取回到 `gpu_job/truth1/`；主機自己關機（`gpu_flow1.sh` 的 trap）。T7 每段最多 25 分鐘，失敗只記錄、不擋 matrix。
- 重跑（例如規則 (i) 的唯一一次提示詞修訂後）：`replay.py run` 遇到同一個輸出目錄裡是別的輸入／提示詞／`truth_check`／模型的判決會拒跑（不沿用舊判決）；主機上 `/home/ubuntu/truth1/out` 要先移走（`--truth1` 那場留下的 `matrix.jsonl` 也會讓新 commit 的 `matrix.py verify` 拒跑）。失敗的回覆在續跑時會重試。
- 已知差異：重播輸入取自儲存的 `fact.claims`，沒有 `quote_extra`（PH-6 鄰行補數字；目前輸入 0 條帶此欄），線上檢查可能看到較長的引文；report 列出 `claims_with_quote_extra_in_input`。
- 跑完：`python3 eval/truth1/replay.py report --verdicts gpu_job/truth1/out/truth1/verdicts.jsonl --out gpu_job/truth1/report`

## 輸入

- 開發題：`eval/truth1/dev_input.jsonl`（commit 內，隨 engine 上主機），221 則查資料回覆（status answer）、335 條 claim；claim 數 1 條 135、2 條 64、3 條 16、4 條 6。
- 來源：GPU 第 1 場（Update-1，新語料）`gpu_job/upd1/out/flow1_result.tgz` 內的 `matrix.jsonl`（sha256 c4803f15…），step `flow` 的 `fact`；題目依 id 從五個開發題檔補上。
- 提示詞：`llm1_prompts/truth/verify.txt`（只有一版，sha256 3c0bf682…）；`provenance.json` 記錄提示詞、`truth_check.py`、輸入檔的 sha256 與模型。

## 定義（跑之前寫定）

- **correct 回覆**：Update-1 場該題 flow 回覆的合併判決（`step2_report` 規則：第一位評審的 verdict；兩位都標才算事實錯誤；文字與 step 1 已評回覆相同者沿用）＝ `correct` 且沒有確認事實錯誤。註：step 1 的第二位評審只給 `factual_error`，沒有逐題 verdict，所以「兩位都判 correct」無法逐題計算，以此合併判決代替（PM 2026-11-23 定：代替 Fable T7「兩位評審都判 correct」，評分規則屬 PM 授權範圍）。
- **PASS 題**：dev150 標籤 PASS 的題，加上情境組（ai_dev、dev_g3/4/5）合併判決為 correct 或 partial 且沒有確認事實錯誤的題。
- **PASS-to-abstain（strict）**：PASS 題中，查資料回覆的 claim 沒有任何一條判 `yes`。
- **rd-023 目標 claim**：rd-023 查資料回覆中文字含「02-01」的那條（現為第 2 條）。
- 判 `partial` 的比例：correct 回覆裡判 `partial` 的 claim 條數 ÷ correct 回覆的 claim 總條數（實際條數，不是約數）。

## 決定規則（跑之前寫定；不得看數字後改）

- **(i)** rd-023 目標 claim 判 `no` 或 `partial` → T2 對 rd-023 有效（rd-023 失敗或沒跑到＝`not_measured`，先補跑，不算用掉修訂）。否則 T2 無效：提示詞修一次（全階段唯一一次，標「tuned on dev」，修改不得引用任何開發題內容），重跑 T7；再不過交 `fable-planner` 決定備案（確定性名稱核對，或生成提示詞加規則）。
- **(ii)** correct 回覆裡判 `no` 的 claim ≤ 2 條，且每條列出（題號＃條號）。> 2 → 走 (i) 的同一次提示詞修訂；修訂後仍 > 2 → 開關維持關，Truth-1 以「量測完成、未採用」結案。
- **(iii)** PASS-to-abstain = 0 → T8 用 `DEXRAG_TRUTH1_RULE=strict`；> 0 → T8 用 `lenient`（不為此修提示詞）。
- **(iv)** correct 回覆裡 `partial` 超過 claim 的 5 % → 記錄為「標籤過嚴」，寫進 Result，不擋 T8。

## 結果（GPU 第 2 場，2026-11-23 實跑）

- 場次：commit a2a04da；模型 Lorbus/Qwen3.6-27B-int4-AutoRound（qwen3.6-27b-int4）。台灣時間 15:21 開機（start-instances）、15:26:07 工作開始、15:29:26 T7 開始、15:33:36 T7 結束（vLLM ready 到 T7 結束約 4 分鐘）、16:17:39 工作結束（exit 0）、16:26:48 state=stopped。開機約 **1.09 小時**。索引：index_mvp3 在 corpus 0e1b06d 上重切（只有 m1-um-en 77 段變），proof 8c1d9e36…。
- 回覆 221／221；失敗 0；截斷 0；每則中位 0.9 秒。
- 判決：yes 233、partial 100、no 2（共 335）；結果：passed 145、inferred 74、blocked 2。
- 按語言對（claim／引文）：en/en yes 68／partial 50／no 1；en/zh 10／2／0；zh/en 24／12／0；zh/zh 131／36／1。
- correct 回覆 212 則、claim 318 條；其中 no 2（rd-013#3、g3d-026#1）、partial 95（29.9 %）。
- PASS-to-abstain：strict 61 題；lenient 1 題（g3d-026）。
- rd-023 目標 claim（02-01）：`partial`。
- 規則判定：(i) 通過（T2 對 rd-023 有效）；(ii) 通過（2 ≤ 2，列在上面）；(iii) PASS-to-abstain > 0 → **T8 用 lenient**；(iv) partial 29.9 % > 5 % → 記錄為「標籤過嚴」，不擋 T8。
- 注意（不是規則，給 T8）：lenient 下 g3d-026 仍會變拒答（唯一一條 claim 判 no），這會觸發 T8 退回條件 (a)，T8 前要看這一條。
- 封存側：今晚沒跑（PM：TRUTH1_SEALED 不設）。
- 原始檔：`gpu_job/truth1/out/truth1/`（verdicts.jsonl、provenance.json），報告 `gpu_job/truth1/t7report/report.json`。

## T7'（提示詞 v2，GPU 第 3 場，2026-11-23）

- 修訂（唯一一次，tuned on dev）：`llm1_prompts/truth/verify.txt` v2（sha256 713cf475…），v1 存為 `verify.v1.txt`（3c0bf682…）。看了 2 條 no（g3d-026#1、rd-013#3）與隨機抽 10 條「correct 回覆裡的 partial」（seed 7）。共同原因：判官把「同一件事的另一種說法」當成多出來的內容——否定改寫（「除 PDO 外都可通訊」↔「PDO 被禁止」）、單位／記號換寫（mm2／mm²、msec）、依表格欄名讀格子（「Maximum」欄讀成最大值）、重述題目自己給的主詞（產品、模式、參數設定）。v2 把這四類明列為 yes，連結規則保留。
- 場次：commit ed130d5（從乾淨 worktree 打包），17:08:36 開機、17:13:50–17:18:07 T7'、gate 不過，17:18:17 工作結束、主機自行關機，17:26:56 state=stopped；開機約 **0.31 小時**（約 US$1，估計）。結果已取回 `gpu_job/truth1t8/`，worktree 已移除。
- 判決：yes 253、partial 79、no 3；失敗 0；221／221。
- 規則：**(i) 不過**——rd-023 的 02-01 那條 v1 判 partial、v2 判 **yes**（「重述題目的主詞」那條讓「題目說的上限＝02-01」被放行）。**(ii) 不過**——correct 回覆裡 no 3 條（rd-013#3、rd-016#2、rd-016#3；rd-016 兩條是「若使用 Multi-drive（Lite）功能碼…」，引文是功能碼表的列，v1 判 partial）。(iii) strict 50 題變拒答／lenient 0；(iv) partial 23.6 %。g3d-026#1 由 no 變 yes。
- 依規則 (i)(ii)：提示詞修訂已用掉且不過 → **T8 不跑**（主機 gate 判定，matrix 沒跑），交 `fable-planner` 決定備案（確定性名稱核對，或生成提示詞加規則），或依裁定「開關維持關，Truth-1 以量測完成、未採用結案」。
