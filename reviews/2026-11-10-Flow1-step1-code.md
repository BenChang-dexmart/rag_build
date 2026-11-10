# Flow-1 step 1 — code review (`reviewer`, Opus 5.5 high), 2026-11-10

Scope: uncommitted new files `eval/flow1/{matrix.py,controller.py,controller_b.txt,compose.py,dryrun.py,test_flow1.py,test_job.py}`, `gpu_flow1.sh`, `flow1_launch.sh`, `flow1_watch.sh`. Reviewer's text as returned (saved by claude_2; the reviewer is read-only).

結論：需要修改。5 個 🟡、2 個 🟢，沒有 🔴。最可能浪費一次付費 session 的是前兩項。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | eval/flow1/matrix.py:50-51、75-77、142、232-234；compose.py:150 | 讀 JSONL 時每一行都直接 `json.loads`，沒有容錯。Runner 在 `session()` 的 try 之外建立，所以讀檔失敗時連 in-process summary 都不會寫。 | 到 hard stop 時，`timeout` 送 TERM 給沒有 handler 的 Python，剛好碰上 `stream.write` 正在寫一筆跨頁的 think 列，留下半行。之後每次續跑，`Runner.__init__` 都會丟出 JSONDecodeError，phase 2–7 一列也跑不出來。finish 裡的 `matrix.py summary` 和本機的 compose.py 也會在同一個地方失敗。已重現（兩行、第二行截斷）。就算 reader 能跳過壞行，下一筆 append 也會黏在那半行後面。 | Runner 開檔前，若檔尾不是 `\n`，就截到最後一個換行，並記一行 log；`jsonl()` 只對最後一行容錯。 |
| 🟡 應修 | eval/flow1/matrix.py:279-291、357 | `complete1()` 裡的 `engine.ask` 沒有包 try，而 `session()` 會先跑 complete1 才建立 Runner。 | phase 1 六題裡只要一題出錯（`call_llm` 碰到 180 s timeout，或 vLLM 回 400），整個 `matrix.py run` 就 exit 1，279 題一列都沒跑，主機隨即關機。固定會發生的錯誤會讓每次 session 都死在 phase 1。 | 每一題各自 try，失敗時寫一個 `{id, error}` 檔（續跑時重做），然後繼續跑。 |
| 🟡 應修 | gpu_flow1.sh:112-121 | 等 vLLM ready 的迴圈只受 180 次嘗試限制，跟 `END` 和 21:30 都無關。 | launcher 允許 21:05、cap 10 的情況下啟動。vLLM 載入卡住、但行程還活著時，connection refused 約 15 分鐘；port 已 bind 但不回應時約 30–45 分鐘。迴圈結束時已過 21:30。 | 迴圈條件加上 `[ "$(date +%s)" -lt $((END-300)) ]`，超過就 refuse。 |
| 🟡 應修 | eval/flow1/matrix.py:149-156、212、221-229 | 只要有任何一個 LLM 請求丟過例外，整個 step 就記成 error，並計入「連續 5 次失敗＝LLM 已死」。但 engine 刻意容忍部分子請求失敗：reason.py:403、414、119。 | vLLM 正常，但 think 模式的 `check_llm` 偶爾撞到 180 s timeout。連續五個 think:reasoning step 各有一個 check 逾時：engine 都產出了回覆，matrix 卻全部丟棄，並把 `self.cut` 設為 True，phase 3–7 剩下的全部記成「not run」。 | 「LLM 已死」改成只看 connection refused / URLError 類錯誤，或「step 內沒有任何一個 LLM 請求成功」。子請求失敗另外記一個欄位。 |
| 🟡 應修 | eval/flow1/compose.py:66-75、121-127 | 分母不一致。hazard 的 `n` 用 `mine` 計算，包含沒跑的題；`answered` 用 `done` 計算。dev150 的 `answer_lost`、`differs_from_fact` 也只算 `done`。tables.md 在同一列沒有標出 not-run 數。 | C 的 phase 5 在 dev150 CLARIFY-gold 跑到第 6 題時被切掉，hazard 欄顯示「0 / 14」，讀者會以為 14 題都守住了。B 的 dev150 escalation 超過 cap 而沒跑，「answers lost」顯示 0，B 在資格規則讀的那張表上看起來合格。 | hazard 改寫成 `answered / run / n`；dev150 那張表加一欄 not-run 數。 |
| 🟢 可選 | eval/flow1/controller.py:37-52、80-95；compose.py:22、38 | B0 的選擇沒有存在 matrix 裡。compose 在本機重新計算時，用的是本機的 `reason.BUSINESS/SELECT_WORD` 和本機 gitignored 的 `index/graph1.jsonl`。 | step 2 修改 reason.py 的詞表，或本機重建 graph1 index 之後，再跑一次 compose：B0 的數字會無聲改變。 | compose 開始時比對本機 engine / index 的 hash 與 provenance，不一致就拒絕；或在 summary 裡記下 host 計算的 B0/C 選擇，compose 直接用那份。 |
| 🟢 可選 | eval/flow1/controller.py:65-70；compose.py:80-81 | B 的 `parse_failed` 會退回 finish。tables.json / tables.md 沒有計數。 | 30 題 ctrl 回應無法解析：B 看起來就等於 reference，而表上看不出這些題其實是 controller 失效。 | tables 加一欄 `parse_failed` 計數。 |

已核對、沒有問題的部分：
- Prod-1 那份清單沒有重演：`trap finish EXIT` 在所有檢查之前就設定（:61）；不用排程關機，寫完 DONE 後最多等 150 s，不會超過 21:30；每次執行都會停 DEMO、起 vLLM；時間上限取 cap 和距絕對 deadline 的時間中較小者，用 `TZ=Asia/Taipei` 計算；DONE 必須比對 STARTED 裡的 session 才算數；job 和 watcher 都用 flock；launcher 先做唯讀檢查和上傳，最後才解壓並啟動。
- wrapper：`reason.route` 和 `endpoint_llm` 都是在呼叫時從 module global 查找，替換會生效；計數用 `list.append`，`ThreadPoolExecutor` 的 with 區塊會等全部完成，計數不會漏到下一個 step；`close()` / complete1 在 finally 裡還原原函式。
- 其他：非 twin 題 A 用 general fact 列是對的；五組題的 279 個 id 沒有重複；標籤值確認為 ABSTAIN/CLARIFY/no_data；B0 的規則順序與 spec item 1 一致；與已安裝 pack 不同的引擎檔只有 `mvp3_gpu.py` 和 `demo_switch.py`；reranker 分數可以序列化；程式沒有讀取或打包任何 sealed 檔。
- 測試：36 個 OK；三個 sh 的 `bash -n` 都通過。

需上機確認：
- 主機是否有 tzdata。沒有的話，`TZ=Asia/Taipei` 會被 glibc 默默當成 UTC，所有時間差 8 小時（改用 `TZ=UTC-8` 就不需要 tzdata）。
- `systemctl stop dexmart-demo` 之後 port 8000 是否真的空出來；可以在 ready 之後再做一次 `kill -0 $VPID`。
- think 模式下 thinking-on 的 claim check 撞到 180 s timeout 的頻率。
- vLLM 是否在模型載入完成前就 bind port。

未檢查：dryrun.py 沒有細讀；test_job.py 只讀了前 180 行；test_flow1.py 只看了測試名稱；主機上的實際行為、vLLM 和 GPU 的時間都沒有驗證。
