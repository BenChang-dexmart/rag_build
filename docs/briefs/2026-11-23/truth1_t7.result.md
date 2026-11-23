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

- **correct 回覆**：Update-1 場該題 flow 回覆的合併判決（`step2_report` 規則：第一位評審的 verdict；兩位都標才算事實錯誤；文字與 step 1 已評回覆相同者沿用）＝ `correct` 且沒有確認事實錯誤。註：step 1 的第二位評審只給 `factual_error`，沒有逐題 verdict，所以「兩位都判 correct」無法逐題計算，以此合併判決代替（claude_2 2026-11-23；這是對 Fable T7「兩位評審都判 correct」的替代定義，待 PM／fable-planner 確認）。
- **PASS 題**：dev150 標籤 PASS 的題，加上情境組（ai_dev、dev_g3/4/5）合併判決為 correct 或 partial 且沒有確認事實錯誤的題。
- **PASS-to-abstain（strict）**：PASS 題中，查資料回覆的 claim 沒有任何一條判 `yes`。
- **rd-023 目標 claim**：rd-023 查資料回覆中文字含「02-01」的那條（現為第 2 條）。
- 判 `partial` 的比例：correct 回覆裡判 `partial` 的 claim 條數 ÷ correct 回覆的 claim 總條數（實際條數，不是約數）。

## 決定規則（跑之前寫定；不得看數字後改）

- **(i)** rd-023 目標 claim 判 `no` 或 `partial` → T2 對 rd-023 有效（rd-023 失敗或沒跑到＝`not_measured`，先補跑，不算用掉修訂）。否則 T2 無效：提示詞修一次（全階段唯一一次，標「tuned on dev」，修改不得引用任何開發題內容），重跑 T7；再不過交 `fable-planner` 決定備案（確定性名稱核對，或生成提示詞加規則）。
- **(ii)** correct 回覆裡判 `no` 的 claim ≤ 2 條，且每條列出（題號＃條號）。> 2 → 走 (i) 的同一次提示詞修訂；修訂後仍 > 2 → 開關維持關，Truth-1 以「量測完成、未採用」結案。
- **(iii)** PASS-to-abstain = 0 → T8 用 `DEXRAG_TRUTH1_RULE=strict`；> 0 → T8 用 `lenient`（不為此修提示詞）。
- **(iv)** correct 回覆裡 `partial` 超過 claim 的 5 % → 記錄為「標籤過嚴」，寫進 Result，不擋 T8。

## 結果（跑完填）

- 場次：____（台灣時間 開機 __:__、T7 開始 __:__、結束 __:__、關機 __:__）；commit ____；模型 ____。
- 回覆 ___／221；失敗 ___（類別 ___）；截斷 ___；每則中位 ___ 秒。
- 判決：yes ___、partial ___、no ___；結果：passed ___、inferred ___、blocked ___。
- 按語言對（claim／引文）：en/en ___；en/zh ___；zh/en ___；zh/zh ___（各 yes／partial／no）。
- correct 回覆 ___ 則、claim ___ 條；其中 no ___（題號：___）、partial ___（___ %）。
- PASS-to-abstain：strict ___（題號：___）；lenient ___。
- rd-023 目標 claim：___。
- 規則判定：(i) ___；(ii) ___；(iii) T8 用 ___；(iv) ___。
- 封存側（若有跑）：擋下 ___、標推論 ___、放行 ___（只列題號）。
