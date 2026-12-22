# 派工單：上線組合改釘 FP8，並做一支端到端的 GPU 啟動器（claude_2，2026-12-19）

依 `docs/CODEX_BRIEF.md` 五段。實作：Claude Opus 5.5 agent。審查：另一個 `reviewer`。

## 背景（PM 查到的事實）
- 12-17 起的品質數字（e1、H1d 盲評 594／619、G3 重放）都來自 `Qwen/Qwen3.8-27B-FP8` @`c3a462cc3d38cf351f3b26cbd763469eeb74ef81`，用 `eval.replay` 重放存檔的檢索結果。
- `h1-freeze`（b69c6a5）的服務與啟動器仍是 `qwen3.6-27b-int4`：`llm1_host.MODELS` 沒有 FP8；`gpu_prod1.MODEL_NAME`、`gpu_flow1.sh` 第 44、134、158 行寫死 int4。
- FP8 從來沒有和 bge-m3、重排模型同在一張 48 GB 卡上跑過；控制器（`flow`）的 LLM 呼叫也只有 int4 的紀錄。
- PLAN 規則 6：驗收測的必須是要上線的那一套。

## GOAL
讓服務（T48）與考試用同一個地方釘的同一組模型、額度與開關；並有一支啟動器能在真主機跑「檢索＋重排＋FP8＋控制器＋轉人工」的完整流程，先跑開發題與服務演練，之後同一支用 `--g5` 跑封存題。

## FILES（worktree `/data/tmp/dx/h1`，分支 h1，起點 dc8388c）
可改：`llm1_host.py`（只加 MODELS 一筆與必要的額度常數）、`gpu_prod1.py`、`gpu_demo.sh`、`gpu_flow1.sh`、`flow1s2_launch.sh`、`flow1_watch.sh`、`eval/flow1/matrix.py`、`eval/flow1/upload_check.py`、`eval/run2/s5.py`、`deploy/`、`cloudtrial/` 與它們的測試；可新增 `eval/g5/`。
**不可改（凍結，必須與 `h1-freeze` 逐位元相同）**：`mvp4.py`、`flow.py`、`hr.py`、`hr_list.json`、`hr_registry.json`、`build_hr.py`、`infer_scope.py`、`scope.py`、`series_check.py`、`truth_check.py`、`mvp4_prompts/`、`corpus_v3/`、檢索程式與索引。覺得非改不可就停下回報，不要改。
不 commit、不開 GPU、不 ssh、不讀任何 `/data/*-sealed`。

## 要做
1. **單一來源**：`MODELS` 加 `qwen3.8-27b-fp8`（repo 與 revision 如上，thinking 關、language_model_only，權重大小從 HF 檔案清單或 `docs/briefs/2026-12-17/model_candidates.md` 取，查不到標 UNKNOWN 並回報）。服務預設模型名只寫在一個地方，`gpu_prod1`、T48 設定、`cloudtrial`、啟動器都讀它。先查清楚 T48 設定的 `model_name` 從哪裡來。int4 留在表裡供回退。
2. **LLM 參數一致**：比對 `eval/replay/reader.py`、`replay.py` 與 `demo/server.py` 實際送出的參數（max_model_len、fact/s1 max_tokens、temperature、seed、generation-config、response_format、chat template、tokenizer revision、finish_reason=length 的處理）。列成表；不同的地方逐項說明，會改變回覆的要讓服務路徑跟已量測的一致——若那要改凍結檔，停下回報。
3. **顯存**：算 48 GB 卡（L40S 實際約 44.99 GiB）上 vLLM 額度：權重、KV（24,576 tokens 至少容得下一個完整請求）、bge-m3 與重排。寫出算式與餘裕；額度不夠時啟動器要在送任何題目之前失敗並關機。
4. **啟動器**（沿用 `--gate4` 的全部安全機制：21:00 截止、cap、上傳清單核對、失敗即關機、自動關機、取回、gpumem 紀錄）：
   - `--e2e`：只跑開發題。(a) 預檢 A、B、C 三組（下面第 5 點）；(b) 其餘開發題抽樣，合計 ≤180 題，種子寫死；(c) S5 服務演練與壓測，用 T48 服務實際走 `auto`。記錄每題總時間、檢索時間、LLM 時間、控制器選擇，輸出 p50／p95；服務單人 p95 對 15 秒只報告不判定。
   - `--g5`：只上傳 `/data/gate5-sealed/facts.jsonl`（唯一白名單，不讀內容不印內容），同一次開機先跑預檢，**任一條不符就不送出封存題、關機**；結果只取回 `/data/gate5-sealed/run/`。
   - 兩個模式的環境都明確設 `DEXRAG_EVCTX=1 DEXRAG_EVQUOTE=1 DEXRAG_HR=1`，S1、ONESERIES、TWIN、ROWNUM、ROWPRINT 與服務相同；provenance 記錄 commit、模型 revision、索引 sha、名單 sha、全部 DEXRAG_ 變數。啟動時核對「啟動器的模型與環境＝T48 設定」，不同就拒絕。
5. **預檢**（線照 `fable-next-h1.md` 第三節，不改；母體改用 v4 帳 `eval/h1/result.json` 的 combined）：
   - A：轉人工且原為作答的題抽 30，轉人工 ≥27；B：沒轉人工、gold 不在名單的作答題抽 30，轉人工 ≤1；C：K1 的 7 題，非拒答 ≥4。種子 20261219。
   - 預檢是用**重新檢索**的結果，先在 CPU 上核對：目前索引對這些題檢索出的 chunk_ids 是否等於存檔；若 bge-m3 向量不在本機就照實說明不能驗。
6. **估時**：reader1 a2 每分鐘 13.8 題是併發 16；端到端是逐題跑。用存檔估 `--e2e` 與 `--g5`（400＋67 題）需要幾分鐘，超過 cap 就提出併發方案（回覆不得因併發而改變邏輯），寫進報告。

## ACCEPTANCE
- `git diff h1-freeze -- <不可改清單>` 為空。
- `--e2e --dry-run` 與 `--g5 --dry-run` 通過（`--g5` 用假的 400 題檔測，不碰真檔）；反例各有測試：模型不符、開關少一個、預檢不過、封存檔路徑錯、vLLM 起不來 → 都不送題並走關機路徑。
- `deploy` 與 `eval/flow1` 測試沒有新增失敗（基準先在未改動的樹上跑一次；deploy 的指令見下）。
- `cloudtrial/pack.py` 檢查仍過。

deploy 測試指令：
`cd /data/tmp/dx/h1 && DEXRAG_MVP=3 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 DEXRAG_TEST_TMP=/var/tmp/dexrag-h1-deploy PYTHONPATH=/data/Dexmart/rag/deploy/.venv/lib/python3.14/site-packages:/data/tmp/claude-1000/s/508085628698/scratchpad/pt /data/Dexmart/rag/.venv/bin/python -m pytest deploy -q --tb=short --continue-on-collection-errors -rfEs`（已知 20 失敗、4 錯誤）

## CONSTRAINTS
- 最小改動；不加題目以外的新機制，不重構舊啟動器。
- 不放寬任何既有安全檢查或測試。
- 程式名稱在 shell 裡寫死，不用變數組路徑（CAN guard 會擋）。guard 擋下就停、回報，不繞過。

## DELIVER
`eval/g5/README.md`：參數比對表、顯存算式、估時、兩條實際指令、沒驗證的事。最後訊息 200 字內：改了哪些檔、測試前後數字、要 PM 決定的事。繁體中文。
