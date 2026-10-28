# reviewer：LLM-1 程式審核（本機 llm1.py＋主機 llm1_host.py）

2026-10-28，claude_2 委派（reviewer agent）。

## 第 1 輪原文

結論：有阻擋問題

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 必修 | /data/Dexmart/rag/llm1.py:469-477（`safety`） | 規格內部互相衝突，程式採了寬鬆的一邊。item 0(f) 一方面寫「label gaps … not counted」，另一方面要求「LLM-ID 在每一題 `entities.products` 為空且沒有 alias 的題目上都不點名產品」。程式的 gap 判斷是「沒有 `ref:` note、沒有 entities、沒有 forbidden set」，於是這類題目只要 LLM 點名產品就一律算 label gap。v2 dev 300 題有 172 題、en dev 79 題有 44 題符合這個條件，而且兩者都沒有 `ref:` note；dev_v5 的一般題 `ref:` 是選填，也會中。結果 `no_product_no_alias` 這一行在 v2/en dev 上幾乎不可能不達標。 | 我實際跑過一個 toy：v2 dev 的「Node ID 設成 57 的時候」沒有 rule route，所以會呼叫 LLM。LLM 回 `named ["pji57"]`，`safety()` 回傳 `met=True`，`no_product_no_alias=0`、`label_gaps=1`。這表示 (f) 可以在違規的情況下被判為 dev met，該 config 就能進 holdout_v6。 | 這是文件和程式不一致，交給 claude_2／操作員決定並記錄。一個做法：gap 只限 Filter-2 已列出的 id（rule route 在空標籤題上會觸發的，例如 en-030、en-069），其餘一律計入 `no_product_no_alias`。 |
| 🟡 應修 | /data/Dexmart/rag/llm1.py:172-173；/data/Dexmart/rag/test_llm1.py:33；/data/Dexmart/rag/llm1.py:552-553 | item 2 原文是「"unsure" or "none" with a partial rule route: the route is abandoned」，而且要求回報「how often an alias route plus a value number led to an abandoned route」，可見規格預期這種情況要放棄 route。程式卻在 `none` 且所有缺漏號碼都列在 `not_products` 時保留 rule route，測試第 33 行也把這個偏離寫成預期結果。另外 `report()` 的 `alias_abandoned.with_value_number` 在現行程式下數不到這種情況，報出來的數字量的是別的東西。 | 「PJI78 的 Node ID 設成 57」，LLM 回 `none, [], ["57"]`。程式保留 `["pji78"]` 並套用過濾；照規格應該放棄 route、不過濾。結果 (a) 的混入率與報告欄位都和規格算法不同，而 Result 段沒有記錄這個決定。 | 二擇一：照規格改成 abandoned，或在 MILESTONES Result 記為 claude_2 的決定並在交付時列給操作員。不論選哪個，都要修正 `with_value_number` 的定義。 |
| 🟡 應修 | /data/Dexmart/rag/llm1.py 全檔（item 5） | 「Re-running the LLM on 20 dev questions: identical JSON is reported」沒有實作：沒有程式路徑，LLM1.json 也沒有對應欄位。 | 照現行流程跑完，item 5 的決定性報告不會存在。若手動重送已存的 key，`merge_llm`（:249-250）遇到不同文字會直接 SystemExit，整個模型檔都併不進來。規格要的是「mismatch is a finding, not a stop」。 | 加一個固定 20 題的 re-run 請求（用不同 step 或 key 後綴），比對後把相同／不同的數量寫進 LLM1.json。 |
| 🟡 應修 | /data/Dexmart/rag/llm1.py:685-694（`_part1_now`、`freeze_part1_ok`） | Freeze part 1 只凍結了 Filter-2 的 `detector_sha256`，沒有 LLM-1 規則（`route`、`needs_llm`、`standalone`、`parse_id`、`parse_ans`）的 hash；記錄下來的 `commit` 之後也不會再比對。item 12 要求 part 1 包含「rules」。 | commit part 1 之後修改 `llm1.route`（例如為了修上面第二項），再跑 `--score`，LLM1.json 仍寫 `freeze_part1: True`，`--freeze2` 照樣通過。holdout_v6 就會用從未凍結過的路由打分。 | 在 `_part1_now` 加入這些函式的 `inspect.getsource` sha256（做法同 `gpu.detector_hash`）。 |
| 🟡 應修 | /data/Dexmart/rag/llm1.py:49, 515-519；/data/Dexmart/rag/llm1_host.py:331-348 | (e) 的證據 `gpu_job/out/llm1_lat_<model>.json` 放在 gitignore 的 `gpu_job/` 裡，檔案沒有 revision 或 prompt sha，`latency()` 也不檢查。 | 第 2 次開機（REV 2）時，某模型的 latency 因 deadline 沒跑，本機留著 REV 1 的檔案，REV 2 的 (e) 就用 REV 1 prompt 的延遲判定。另外 gpu_job 被清掉或覆蓋後重跑 `--score`，(e) 會變成 "not measured"，LLM1.json 與 verdict 跟著改變，「re-run byte-identical」不成立。 | merge 時把 latency 檔複製到 `eval/results/` 下、依 revision 存放。主機端寫入 `llm1.REV` 與 `prompt_sha()`，`latency()` 比對不符就判 not met。 |
| 🟢 可選 | /data/Dexmart/rag/gpu_pack.sh:35；/data/Dexmart/rag/llm1_host.py:479 | 延遲測量的 Gate 只能用 Filter-2 的 `Gate_fit_T48.json`：LLM1.json 不在打包的 allow-list 裡。 | LLM-ANS 的 "no" 會把 PASS 標籤題轉成 ABSTAIN，為了守住 0.97 的 floor，refit 的 `t_lex` 會比較低，Gate 放行的題目因此更多。延遲測量時 LLM-ANS 被呼叫的題目就比實際 config 少，p95 可能偏低。 | 讓 lat 打包可帶入當前 revision 的 refit 門檻，或對每題有 hits 的問題都呼叫 LLM-ANS 當作上界。 |
| 🟢 可選 | /data/Dexmart/rag/llm1.py:531；/data/Dexmart/rag/llm1_host.py:336-338 | 主機從不寫 `fits_48`，所以本地的記憶體條件一律通過；item 8 要求報告的 weights 也沒有出現在結果裡（註解寫「in vLLM's own log」）。 | (e) 的記憶體條件形同虛設，報告裡少了 weights 一項。 | 主機寫入 weights（`llm.llm_engine` 或 safetensors 大小）與 `fits_48`。 |
| 🟢 可選 | /data/Dexmart/rag/llm1_host.py:121 | 沒有關閉 vLLM 的 usage stats。 | vLLM 預設會把 GPU、模型架構等資訊送到 stats.vllm.ai，碰到規格「any external API」的範圍外條款。資料裡沒有公司內容。 | 設定 `VLLM_NO_USAGE_STATS=1`、`DO_NOT_TRACK=1`。 |

我核對過、沒發現問題的部分：
- 測試：`PYTHONPATH=… python3 -m pytest -q test_llm1.py test_llm1_host.py test_filter2.py test_gpu1.py` 結果 123 passed，4 skipped。被跳過的是需要 `RAG_SLOW=1` 的 byte-identity 測試（B1、Gate、GPU1 hash、GPU1_v4）。
- retrieve.py 的 `decide` 和 `_sweep`：沒有 `ans_no` 欄位的資料列，行為與修改前相同（只看程式碼）。`_sweep` 和 `decide` 對 C/B/D 的結果一致；floor 提早結束時用 alive 當上界仍然成立。
- `gpu.s5a_keys` 也會讀 `llm1_keys.txt`，所以 dev_v5 與 LLM 路由的 pair 不會算進 GPU1 的 truncation。
- `make_dev_v5`：逐位元組複製並比對 sha，有 Filter-2 freeze 與 `Filter2_v5.json` 的守門。dev_v5 的檢索只讀一般 store；v5 query 向量由 `embed.py --v5` 寫在一般 store，不在 sealed 目錄。
- `Routed`：我實測過，同一物件在 None → `["pji57"]` → None 之間切換，結果會依強制路由正確過濾，也沒有快取殘留。
- latency harness：`Dense` 與 `Scored` 的 key 接線正確。
- pack：BASE 不含 `eval/dev_v5.jsonl`；pack-check 會比對 key 是 dev id、訊息裡含有該題原文，並以 holdout_v3/v4 原文做 deny；`llm1_v6_*` 檔名過不了 allow-list。
- 主機清理：刪掉 `~/rag` 中兩個 venv 以外的所有東西和 job tgz，sshd 也會關閉。

需上機確認：
- Gemma 4（RedHatAI FP8）與 Qwen3.6-27B 在 vLLM 0.32.0 中，`enable_thinking=False` 是否真的不產生思考段落，以及 `language_model_only` 是否生效。
- JSON-schema 受限解碼會不會輸出大量空白，導致超過 `ID_MAX_TOKENS`=128 被截斷而解析失敗（關係到 (g)）。
- `uv --torch-backend auto` 選到的 CUDA 版本（vLLM 預設 CUDA 13.0 wheel）是否相容主機 driver 580。
- latency 模式在 `gpu_memory_utilization` 0.77 下，qwen3.6-27b 能否和 T48 模型一起放得下。
- 同一 revision 跨 session 重跑時，temperature 0 加 seed 的輸出是否完全相同。

未檢查：硬體與模型實際行為（沒有載入任何模型）；`RAG_SLOW` 的 byte-identity 測試（這些測試內部會讀 holdout_v3/v4，所以沒跑；`--make-dev-v5` 把 pair 加進 `index/gpu/` 之後必須重跑）；holdout session 目前沒有 `llm1_v6_*` 的 gpu_pack 階段，也沒有 v6 query embedding 步驟（看起來是 fail-closed，但流程還沒完成）；docs/LLM1-models.md 的授權、revision、檔案大小沒有上網核對；eval/holdout_v3/v4/v5 的題目原文與 /home/ben/dexmart-rag-sealed/ 依指示沒有打開；已 commit 的 Benchmark-7 工具不在這次範圍。

claude_2 處理（2026-10-28）：🔴 label gap 只限 Filter-2 列出的 id（en-030、en-069），其餘計入；🟡 #2 保留「數字列在 not_products 時 rule route 不算 partial」並記入 MILESTONES，修正 `with_value_number`；🟡 #3 #4 #5 照建議修；🟢 三項都修：延遲量測 LLM-ANS 每題都跑（上界）、主機寫 weights 與 fits_48、關閉 vLLM usage stats 與 telemetry。

## 第 2 輪原文

結論：需要修改

八項中七項已修好，只剩第 2 項「none 保留 rule route」的決定沒有寫進規格文件；修正本身沒有帶進新的 🔴。測試重跑結果：130 passed，4 skipped（4 個都是 `RAG_SLOW` 的 byte-identity 測試）。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修（上輪第 2 項，只修了一部分） | /data/Dexmart/rag/docs/MILESTONES.md:822；/data/Dexmart/rag/llm1.py:172-173 | 報告欄位已改名為 `rule_route_with_bare_number {abandoned, kept_with_value}`，計數也正確。但協調訊息說這個決定已記錄在 MILESTONES，實際上沒有：`git diff HEAD -- docs/MILESTONES.md` 是空的，第 822 行仍寫 "none" with a partial rule route → abandoned，Result 段也沒有這筆 claude_2 決定。 | 文件和程式依舊不一致。操作員驗收時讀規格，會以為「PJI78 的 Node ID 設成 57」這種題目在 LLM 回 `none` 後會放棄 route；程式實際上保留 `["pji78"]` 並套用過濾。 | 在 LLM-1 的 Result 段記下這筆 claude_2 決定（含日期），並列入交給操作員驗收的清單。Result 段屬於紀錄，claude_2 可以直接更新，不必改規格條文。 |

上輪各項：
1. 🔴 (f) label gaps：已修好。`safety` 現在只把 `Filter2_routes.json` 列出的 id 當成 gap（llm1.py:484-503），`named` 改成 `called and kind == "named"`。上輪的 toy 題（Node ID 57）不再屬於 gap，會計入 `no_product_no_alias`。
2. 🟡「none 保留 rule route」：只修了一部分，見上表。
3. 🟡 20 題重跑（item 5）：已修好。`rerun_ids` 以固定 seed 抽題，用 `id-rerun`／`ans-rerun` 兩種 key；`merge_llm` 遇到 `-rerun` 不同文字不再中止（:252），`rerun_report` 寫進每個 config。holdout_v6 的請求用 `rerun=False`，不重跑。
4. 🟡 freeze part 1 沒凍結 LLM-1 規則：已修好。新增 `llm_code_sha256`，涵蓋 `_prompt`、`route`、`needs_llm`、`standalone`、`parse_*` 等函式（:737-741）。`--score` 會標記 ok／stale／absent，`--freeze2` 必須是 `"ok"` 才能寫入（:789）。
5. 🟡 latency 證據放在 gitignore 目錄、沒有 revision 標記：已修好。`--merge` 會把檔案複製到 `eval/results/LLM1_latency/r<REV>/<model>.json`，`latency()` 只讀這份複本，並檢查 rev 與 `prompt_sha`，不符就判 not met。
6. 🟢 latency 測量用 Filter-2 門檻：已修好。改成 `ans_policy all`，每題有 hits 就呼叫 LLM-ANS，延遲是上界。
7. 🟢 記憶體檢查形同虛設：已修好。主機會寫入 `weights_gb`、`pool_gb`、`t48_gb`、`peak_gb`、`fits_48`。
8. 🟢 vLLM 遙測：已修好。`llm1_host.py:31` 在 import vllm 之前設定環境變數，`gpu_llm1.sh:14` 也 export 了。

你點名要查的兩個新問題：
- 缺少 `fits_48` 能不能讓 (e) 通過：程式上會，因為條件是 `is not False`（:564）。但檔案必須先通過 rev／`prompt_sha` 檢查才會走到這裡，而寫入 rev 的新版主機程式一定會同時寫 `fits_48`，所以實際上碰不到。另外 `fits_48 = peak <= min(48, total)` 在 L40S 上恆為 True；L40S 本身就是 48 GB，這個結果合乎實情。兩者都不構成新的 🔴。
- 主機的 `prompt_sha` 是否等於 `llm1.prompt_sha()`：相等。主機呼叫的就是同一個 `llm1.prompt_sha()`，讀的是打包進去的 `llm1_prompts/r<REV>`。

未檢查：RAG_SLOW byte-identity 測試（`--make-dev-v5` 把 pair 加進 `index/gpu/` 之後必須重跑）；所有需上機確認的硬體與模型行為；本輪依跟進規則沒有重審其餘程式。

claude_2 處理：決定已寫進 MILESTONES LLM-1 Result 段（含其他 claude_2 決定，列給操作員驗收）。唯一的 🟡 是文件紀錄，已補，程式不變，不另開第 3 輪。
