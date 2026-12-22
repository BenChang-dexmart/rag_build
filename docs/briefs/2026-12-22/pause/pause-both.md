# sys-both 暫停狀態（2026-12-22，單 3-both.md）

工作樹 `/data/tmp/dx/sys1/both`，分支 sys-both，HEAD 15d7f53，工作樹乾淨。沒有另做 WIP commit：除了合併，沒有未提交的改動。我啟動的程序都已停。

## 已完成
- 合併 commit 15d7f53（ff4f793 + sys-next a895b40），無衝突。這是交付要的第一個 commit。
- a895b40 基準（同一工作樹 detach 後跑）：重放 728 題，轉人工 62；測試 11 檔全過（test_both_values.py 在該版不存在）。
- 合併後、未移除：重放 728 題，與 a895b40 比有 20 題文字改變，狀態與轉人工 0 題改變：dc-011 dc-025 ls-001 ls-002 dn-012 np-023 np-027 dsc-012 dsc-014 dsc-015 ds2-030 mvp3-063 mvp3-081 mvp3-089 mvp3-124 mvp3-133 mvp3-136 mvp3-247 mvp3-258 g4d-008。
- 合併後測試：10 檔全過；eval/fixround/test_both_values.py 與 test_conflicts.py 在等鎖時停掉，沒跑。

## 未做
- `both_given` 還在，mvp4.py 尚未改；會失敗的測試還沒寫進檔案、也沒跑過。
- 移除後的重放、逐題對 PDF（上面 20 題也還沒對）、both-result.md、第二個 commit。

## 下一步
1. 跑合併版的 test_both_values.py、test_conflicts.py（tmp-both/tests.sh 會重跑全部並覆寫 t-merged.txt）。
2. 把下面的測試加進 eval/fixround/test_both_values.py，先看它失敗：
   ```python
   def test_the_other_value_is_given_when_the_answer_has_its_number_for_something_else():
       stall = claim("ev-um", 52, "| 05-07", "EV 參數 05-07 的預設值為 3000。")
       speed = claim("ev-com-en", 22, "| 05-04", "EV 參數 05-04 的過速 Alarm 預設值為 5000 r/min。")
       for kept in ([stall], [stall, speed], [speed, stall]):
           for kind in ("concise", "detailed"):
               got = mvp4.render("zh", kept, kind)
               assert got.count("注意：05-07 的預設值，") == 1 and "第 22 頁）寫為「5000」" in got, got
   ```
   依據：語料 ev-com-en 第 22 頁 05-04 與 05-07 的預設值都是 5000；ev-um 第 52 頁 05-07 為 3000（取自 both-values.md，列首字串未核對）。
   test_an_answer_that_gives_both_values_does_not_repeat_them 要改成預期列出另一處（M1 05-10 應印完整 notice 一次）。
3. 移除 mvp4.py：`both_given`、`given = ...`、整個 `if given:` 區塊、`import itertools`（只有它用）；conflict_notes／claim_notices／Notices 的 `kept` 參數、`self.kept` 與相關 docstring；render 內的呼叫。保留 Notices.seen、adopt_note 的 text、states。
4. 重放移除版、比對、對 PDF、跑測試、寫 both-result.md、第二個 commit。

## 發現
- `kept` 參數的呼叫端也在 truth_check.py:107、reason.py:856、reason.py:1349。單子的 FILES 只列 mvp4.py，但驗收 2 要清掉參數，不一起改這三行會 TypeError。
- `eval/fixround/replay.py` 會讀寫 /data/gate5-sealed（G5 400 題），phrasing-replay/scan.py 也會讀；common.md 不准讀。我改用 `/data/tmp/dx/sys1/tmp-both/dev_replay.py`，只跑 728 題開發題，G5 沒跑。
- mvp3-081、mvp3-136 合併後本文列出兩個值而沒有註記，移除 both_given 後可能多出註記（推測，未跑）。
- 移除後註記變多，可能碰到每則 3 個的上限而併入「另有 n 項」，重放時要查。
- docs/briefs/2026-12-21/both-values.md 第五、六、七節「不再重複兩個值」的說法，移除後會過時。

## 檔案（/data/tmp/dx/sys1/tmp-both/）
r-next/dev.jsonl、r-merged/dev.jsonl、t-next.txt、t-merged.txt、dev_replay.py、tests.sh。
重放指令（在工作樹內）：`env -u PYTHONPATH flock /data/tmp/dx/sys1/.heavy.lock /data/Dexmart/rag/.venv/bin/python /data/tmp/dx/sys1/tmp-both/dev_replay.py OUTDIR --compare OTHER`
