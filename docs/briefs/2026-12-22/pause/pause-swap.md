# 換手冊流程（4-swap）暫停狀態 2026-12-22

分支 sys-swap，worktree `/data/tmp/dx/sys1/swap`，WIP commit 只有 `corpus_v3/swap.py`。沒有改 `corpus_v3` 正式內容。

## 已完成
- 演練一（從頭重建，隔離副本 `/data/tmp/dx/sys1/tmp-swap/r1`）：chunks.jsonl `3c1f3c6e4ac6…` 相同；blocks、report、spec、graph1、graph_r、graph_r2、cases、hr_registry 也都相同。九步各 0.3–4.0 秒，合計約 12 秒（不含向量編碼）。
- lookup_v3.jsonl 不同：重建得 `b25246271257…`，不是 `30bfa88fed91…`。原因已證實：3979048（12-21）改了 `lookup_v3.py` 的範圍編號展開，存檔沒有重建；用 3979048 之前的程式重建就是 `30bfa88f…`。差 45 列，只有 key 欄；`lookup_v3.load()` 載入後兩份相同（5211 筆）。
- `swap.py` 寫好八個子指令：snapshot、diff、impact、register、gates、draft、rebuild、verify。實際跑過的只有 diff 的比對核心 `compare()`。
- 用 11-22 改版的 9 本校準：文字改變頁有抓到 canopen-zh p108、cia402 p9、bvp-com-en p18、dev-ss p1／p3、bvp-ss-en p1／p4。影像抓到 canopen-zh p143（0.062，其他頁最高 0.013）。

## 未完成
- 最後一版看圖規則的校準已跑完（9 本）：要看圖的頁為 bvp-ss-zh 2、4、5；lc1-ss 4；bvp-ss-en 2、3、5；bvp-com-en 3、29、37；cia402 31、33、34、35；dev-com-zh 3、30、31、38；lc1-com 2、21、22；canopen-zh 143；dev-ss 無。還沒有逐頁對圖確認。
- 其他七個子指令、勘誤對照、答案鍵影響都沒跑過；沒有測試。
- 演練二、負向測試、`docs/MANUAL-SWAP.md`、`docs/briefs/2026-12-22/swap-rehearsal.md`（耗時表、三種情況估計）都沒開始。

## 下一步
1. 把上面的看圖頁和 `docs/manual-update-2026-11-22.md` 逐項對照。
2. 寫測試：搬頁、勘誤三種狀態、答案鍵不漏。
3. 演練二用 bvp-ss-zh，舊 src／gates／waivers 在主目錄 `corpus_v3/gates_bak_2026-11-22/`；p4 沿用現有判讀，要寫明未演練。
4. 負向測試，再寫兩份文件。

## 發現與數字
- `verify.py` 全跑 143.6 秒（含等鎖）：28 本 PASS、C14 PASS，`build + ingest` 因 14 條既有的 C6 重複內容警告而 FAIL，所以要比對新增的行，不能只看 exit code。
- `gen_gates.py` 遇到 sha 不符只印 SKIP，仍回傳 0。
- `eval.replay.replay` 的 `--index-root` 預設是 cand3，不指定就會驗到舊索引。
- chunks 或 src 一變，`build_hr.py` 就拒絕 `hr_list.json`；`hr.py` 的 LAYOUT 也寫死表號與行號。
- 字相同但值對調（例如 Y0／Y1 腳位互換）會被歸為「重排」，要人看。

## 留下的檔案
`/data/tmp/dx/sys1/tmp-swap/`（r1、r1-oldlookup、calib.py、calib.json、verify-all.txt）是我建的，可沿用也可刪。
