# 審核：GPU 開發題前測 `--upd1 --gpu1 --pre1`（reviewer，Opus medium；commit 727215a）2026-11-25

範圍：`flow1s2_launch.sh` 的 `--pre1` 分支、`eval/flow1/pre1_report.py`、`eval/flow1/test_job.py` 新增測試；計畫 `docs/briefs/2026-11-25/gpu_pre1.plan.md`。

結論：需要修改（只在離線報告腳本；啟動器本身無問題）

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | eval/flow1/pre1_report.py:75-76、:102 | sibling 數值檢查只看子字串；答對又提到另一版的回覆被算成 `trap_value_in_reply`；「同頁題靠數值分得出來」不成立。 | 42 題中 35 題 `expected` 同含 answer 與 trap 值（同頁 15 題中 12 題）；ds2-031 answer `ENC-A+` 含 trap `NC`；ds2-033 trap `W`、ds2-040 trap `50` 會被「U V W」「500」命中。trap 清單灌水，同頁題 before 數字錯。 | 分列「只含 trap」與「兩者都有」；長度 ≤2 的值與 answer 含 trap 的題改邊界比對或標「字串測不出」。 |
| 🟡 應修 | eval/flow1/pre1_report.py:84 | layout `answer_value_in_reply` 同問題，短值（4、8、12）幾乎必中。 | 頁碼、型號中的數字即算命中。 | 短值邊界比對或標「不可測」。 |
| 🟢 可選 | eval/flow1/pre1_report.py:106 | `abstain_or_handoff` 定義為「非 answered_with_number」，answer 但無數字的題被歸為不答。 | du-002「接頭是 JST GH 系列」。 | 依 `status`／`next` 判斷。 |

已核對無問題：`--pre1` 時封存白名單關閉（無 `--sealed-ok`、`old_off`、`FLOW1_FINAL1`）；與 `--gate2`、`--sealed`、`TRUTH1_SEALED`、`--dev2`、`--final1` 併用皆 rc 2 拒絕且不連線；data1 安全機制照舊（連線前檢查、exit 3 不關主機、IDXPROOF 與三組新題須為 HEAD 追蹤且無改動）；主機目錄 `/home/ubuntu/pre1`；舊模式不變；`eval/flow1` unittest 110 OK；real-clock dry-run 11:32 通過（599 題、150 分、18:20 前開機、12 檔上傳、無封存路徑、無 ssh/scp/aws）；missing 定義正確。

需上機確認：主機 `/home/ubuntu/pre1` 不存在舊 `out/`。

未檢查：gpu_flow1.sh、flow1_watch.sh 主機行為；`upload_check.py` 內部；/data/*-sealed；plan §六 `data1_report.py --prev` 步驟。
