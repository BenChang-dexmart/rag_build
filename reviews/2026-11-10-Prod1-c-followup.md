# Prod-1 step (c) — fix-round follow-up（`rag-reviewer`, Fable 5.1）, 2026-11-10

結論：通過
審核範圍：Prod-1 step (c) 修正回合（brief `docs/briefs/2026-11-10/prod1_c_fix.md` 11 項 + preflight 主機事實檢查）；deploy/install/install.sh, deploy/release.py, deploy/load.py, gpu_prod1.py, gpu_prod1.sh, prod1_launch.sh, prod1_watch.sh, deploy/tests/test_prod1_job.py, deploy/tests/test_t48.py（uncommitted，對 940794f 的 diff）。只核對先前兩份審核的發現是否修好、修正有無引入新問題；不是整階段重審。CPU only，engine 只載一次。

需求核對（先前發現 → 現況）
| # | 需求（引自 MILESTONES.md / brief） | 狀態 | 證據 |
|---|---|---|---|
| fix1 🔴 | item 8「the manifest pins: git commit」/ brief 1：pack 無 `.git` 時 `.source_commit` 不得被清空；缺或空就拒絕安裝；由此 build 的 release 能啟動 | ✅ 已修 | install.sh:126-130 只在 `-e $SRC/.git` 時以 `commit=$(git … rev-parse HEAD)` 寫檔（git 失敗在 set -e 下中止），否則保留 rsync 來的檔，`[[ -s ]]` 否則 die；:66 pack 前置檢查；release.py:143-145 空 commit 明確 SystemExit。本審以工作樹 rsync 成無 `.git` 的 pack，逐字執行 step 3 的 rsync 行與 source-commit 區塊 → rc=0、`.source_commit` 16 bytes 等於 pack 的值；在該 app 副本 `git_commit(T48_CODE)` 回傳該 commit，`t48_start_check` 通過；清空後 → 「release has an empty git commit …」/「running code  is not the release commit」拒絕。測試 test_fix1_*（test_prod1_job、test_t48）通過 |
| fix1 sweep | brief 1：找同類 `|| true` / `2>/dev/null` / 重導向 | ✅ | grep 四個腳本：install.sh:236（nftables.conf 不存在時 append）、:243（暖機前 cache 可能不存在，資訊用；:247 的 `after=` 無保護，pipefail 下 cache 未寫出即中止）、gpu_prod1.sh:17（dry-run）、prod1_launch.sh:54（`tail || true` 資訊用）；step 5 改成 `SNAPS=$(…)` + 行數檢查（install.sh:173-174，test_fix1_sweep） |
| fix2 🟡 | brief 2：DONE 後等兩輪 watcher 再立刻關機，不用排程關機 | ✅ | gpu_prod1.sh:28-32 DONE.tmp→mv、`sleep 150`、`shutdown -h now`；test_fix2_4_5 斷言呼叫順序與無 `+5` |
| fix3 🟡 | brief 3：每次 run 都做 DEMO / GPU 檢查；install 已完成時先啟動 units 並等 ready | ✅ | gpu_prod1.py:305-309 `guard()` 每次；`done("install")` → `start_units()`（:377-380 重載 nft 規則、`systemctl start` 全部 UNITS、wait_ready 1200）；test_fix3_* 兩題 |
| fix4 🟡 | brief 4：trap 在任何參數 / 路徑 / lock 檢查之前；launcher 先驗 206 檔、上傳、解壓成功才啟動 job；launcher 不再停 DEMO | ✅ | gpu_prod1.sh:35 trap 在 :41-46 檢查之前；:54 DEMO 由 job 在 trap 之下停止；prod1_launch.sh:51-54（`test -s` → scp → 解壓驗 commit → setsid）；launcher 無任何 dexmart-demo 字樣，所以「失敗後還原或關機」不適用。與 item 9「self-stopping session」一致 |
| fix5 🟡 | brief 5：hung child 整個 process group 殺掉；redaction / wait 受剩餘時間約束；shell 上限 = min(job cap, 到 21:30) | ✅ | gpu_prod1.py:169-199（start_new_session + killpg；sudo 包 root `timeout`）、:344（wait_ready 不過 end）、:616-627（limit = left−300）；gpu_prod1.sh:49-51。本審算 LIMIT：18:00→11700 s（關機 21:18:30）、20:00→5190、21:16→630（關機 21:30:00）、21:19:30→420 拒；沒有路徑過 21:30 |
| fix6 🟡 | brief 6：本機舊 DONE 不得結束新 watcher | ✅ | prod1_watch.sh:33 只認 DONE 的 session 等於 STARTED；gpu_prod1.sh:52-53；test_fix6 |
| fix7 🟡 | item 5 測試 / brief 7：被刪請求在每個 store 的自身紀錄不含 schema-2 文字欄；問題文字在所有 store 都不存在；他人紀錄留有相同 reply 不算失敗 | ✅ | gpu_prod1.py:64-101 REDACTION_SCAN：以 request_id 限定紀錄檢查 SCHEMA2_TEXT 六欄，整句問題（含 JSON 轉義）與 token 8 字窗全檔掃描，`entries_of_the_request>0` 才算通過；test_fix7 用真 redact_person 驗證。本審補四個輸入：ensure_ascii 轉義的問題在另一 store → 抓到；巢狀紀錄留 `question_asked` → fields_left；只剩 7 字 token 前綴 → 通過（符合 ≥8 規則）；紀錄整筆消失 → 不通過（不會空集合過關） |
| fix8 🟢 | load user 死亡要計數並使 required 失敗 | ✅ | load.py `user()` except → died；`required.no_user_died`；p_load 輸出 `users_died`；test_fix8 |
| fix9 🟢 | drill release 一定切回；load / soak 拒絕非 session release | ✅ | gpu_prod1.py:552-562 try/finally；:575-576；test_fix9 |
| fix10 🟢 | watcher lock 經 kill -9 / 重開不殘留 | ✅ | prod1_watch.sh:19-20 flock fd 8，fetch 以 `8>&-` 不繼承；test_fix10 |
| fix11 | PM 決定：`index_mvp3/` 含 `demo_m3_chunks.pt` 每次啟動全量雜湊；size+edges 只用於模型權重 | ✅ | release.py check_pins：code / data / prompts / requirements 群 `one(…, False)` → 一律 sha256_file；`_files` 不再排除 cache 檔；test_rb3 以 3 MiB（>LARGE）cache 驗全量；item 8 舊版 `需操作員決定` 結案 |
| preflight | brief 末段：秒級可測的主機事實在 install 前擋下 | ✅ | gpu_prod1.py:108-125, 231-243, 391-396（磁碟、nft、DeviceAllow 節點、venv 指向 /home 的 .pth / editable）；本機實跑 `Host.facts` → `devices_missing` 四個 nvidia 節點 → `fact_problems` 一條訊息；test_host_facts |
| step 3 共用 | install.sh step 3 對 search 後端的改變 | ✅ | 真 checkout 走 `commit=$(git -c safe.directory=$SRC …)`，git 失敗由 set -e 中止（舊版靜默寫空檔）；search 測試整套通過；不改 MILESTONES 任何 search 需求 |

發現
沒發現問題

獨立驗證
- `python3 -m py_compile gpu_prod1.py deploy/release.py deploy/load.py deploy/tests/test_prod1_job.py deploy/tests/test_t48.py` + `bash -n` 四個腳本 → OK
- `DEXRAG_TEST_TMP=/data/tmp/dx deploy/.venv/bin/python -m unittest discover -s deploy/tests -t .` → Ran 161 tests in 349.8 s, OK (skipped=4)（前審 143 → +18）；T48-RESULT general_dev150 150/150、state_round_trip 4/4、think_dev_g3 10/10、hang 504→next 200、item8_code_paths uncovered=[]
- 不變量（🔴 重現）：工作樹 rsync 成無 `.git` 的 pack（含未 commit 的修正）+ `deploy/.source_commit`，逐字跑 install.sh:118-121 與 :126-130 → `.source_commit` 16 bytes、內容等於 pack 的；在 app 副本 `release.git_commit(T48_CODE)` == 該值，`t48_start_check` 通過；寫空 → 兩種 SystemExit 訊息拒絕
- 測試未涵蓋的輸入：(1) gpu_prod1.sh LIMIT 公式在 21:16:00 / 21:19:30 / 21:21:00 → 630 允許、420 拒、330 拒；最晚關機 21:30:00；(2) REDACTION_SCAN 四個輸入（ensure_ascii 轉義、巢狀紀錄、7 字前綴、紀錄全消失）→ 行為如上表；(3) `Host.facts` 對本機 deploy/.venv + t48 units → nvidia 節點缺失被 Refused 訊息列出，`home_paths=[]`
- `git status --short` 對 engine 檔案、prompts、index_mvp3 → 0 行；`.gitattributes` 無 export-ignore（`git archive` 的 pack 不會漏檔）；`eval/mvp3_dev.jsonl`、`eval/graph1/dev_g3.jsonl`、`deploy/access_levels.json` 皆 tracked

範圍檢查：無越界。修正只動 deploy/、install 腳本、repo 根 job 腳本與測試；engine / prompt / index 無改動。

需操作員決定：
- 無（前審 item 8「index_mvp3 全量雜湊」已由 PM 於 brief 第 11 項裁定並實作）。

未檢查：主機上才看得到的項目同前審（warm load、HF offline 載入、drills 實際時間、9c/9d 數字）；launcher 要在 gpu_prod1.py、deploy/install/t48/ 等新檔 commit 後才打得出完整 pack（`git archive <commit>`，PM 流程事項）；gpu_prod1.sh 在 :41-46 拒絕時 STARTED 未改寫，watcher 不會以 DONE 結束而在 30 分鐘無連線後 exit 1（DONE 與 job.log 已抓回，無資料損失，未深究）。
