結論：有條件通過
審核範圍：data audit（現行手冊 PDF 對齊），branch `data-audit-codex`，worktree `/data/tmp/dx/data-audit-codex`，`git diff 7230dca..7ae894c -- corpus_v3`（14 份 src + 建置版 + sidecar）、`eval/flow1/data_audit_index.json`、`docs/briefs/2026-12-16/data_audit-codex.md`、`corpus_v3/check_manual_fixes.py`、`docs/manual-fixes-*.json`；直接使用者 `index_mvp3/`、`index/*.jsonl`

需求核對
| # | 需求 | 狀態 | 證據 |
|---|---|---|---|
| 1 | 語料文字等於現行 PDF（`驅動器手冊2/驅動器手冊/`，不是舊資料夾） | ⚠️ | 28 份 PDF sha256 全等於 `corpus_v3/docs.json`，路徑全在 `驅動器手冊2/驅動器手冊`。A 14/14、C 3/3 與 PDF 文字層一致（canopen-zh p37/40/59/79 印「保存參数」「恢復默認参數」；cia402 p54 Descrition ×1、p55 ×2）。但同類字形在 canopen-zh p40/41/59/60 還有 21 行沒還原（發現 1） |
| 2 | 有紀錄的改正保留，且帶可見註記 | ✅ | `check_manual_fixes.py`：73 list entries, 83 notes (7 ruling), 83 claimed, PASS。diff 內 `[原印` 刪 42 加 42、`[截圖印` 1/1、`[手冊不一致` 6/6、`[手冊疑似錯誤` 2/2；`docs/manual-fixes-*.json`、waivers、`docs.json` 未動 |
| 3 | 無紀錄的改動還原成 PDF | ⚠️ | 同 #1；報告自述「部分完成」「未逐格目視」 |
| 4 | 手冊內矛盾照印並列出 | ✅（抽樣） | M1 p14/p15 PDF 兩處都印 04-05~04-08、0404h~0407h／4004h~4007h，語料照印並留 `[手冊不一致]`；D 類 207 列在報告 110 行起（未逐列核對） |
| 5 | 不推論、不換算、不加值 | ⚠️ | 移除的 6 處屬實（M1 中英 PDF 全本沒有 04-09、0408h、040Bh；DEV-COM-EN p44 換算句已刪）。但仍留有換算／推測註記（發現 3） |
| 6 | PLAN 九.11：11-23 推定改正維持 | ✅ | 同 #2，註記數與清單不變 |
| 7 | PLAN 九.7 開發凍結（corpus 維持現狀） | 見「需操作員決定」 | 本分支改 27 個 chunk 文字、少 1 個 chunk id |
| 8 | 索引證明；只有 27 個 chunk 文字改變、刪 1 | ✅ | 9 個檔 sha256 與行數全等於 `data_audit_index.json`；`ingest.py --manifest corpus_v3/corpus.json` 重建兩次逐位元組相同，且等於 worktree `index_mvp3/{chunks,blocks}.jsonl`、`report.json`；對基準（`/data/tmp/dx/s4-gate3`，sha bebaea59 = `s4_index.json`）：1834→1833，文字變 27、刪 1、增 0、只變 source_sha256 1365。27 個 id 與報告清單一致 |
| 9 | 測試失敗前後不變（共同 230、僅前 1） | ⚠️ | 非部署兩批：我在 7ae894c 重跑得 67 項失敗，全在報告的共同清單內（報告 68，少的一項是 `eval/flow1/test_job.py::TestLauncherRun1::test_run1_rows_…`，我這次通過）。部署批無法重現：同一指令我得 5 failed／15 errors，報告為 147 failed／15 errors（另一次基準 98）；230 項裡 162 項是部署測試，且報告自述前後基準取自不同跑法，所以「僅前 1 項」不是語料造成的差異，也不能當成前後一致的證明。同環境的「修改前」我沒有重跑（不能在 worktree 切 commit） |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向 |
|---|---|---|---|---|
| 🟡 | `corpus_v3/src/canopen-zh.md` 1159–1160（p40）、1166–1174（p41）、1706 起 2 行（p59）、1713 起 8 行（p60），共 21 行；chunk `canopen-zh:…:s036:c000/c001`、`s054:c000/c001` | A 類字形還原不完整。PDF 文字層在 p40、p59 的 RPDO1~4 與 p41、p60 的 TPDO1~4 都印「通訊参數」，語料仍是「通訊參數」；同一張表在 p79/p80（2198–2212 行）則保留「通訊参數」。報告 A 類只列 1010h／1011h 的 14 格 | 以「語料等於現行 PDF」逐頁比對 p40：PDF「参」5 個、語料 2 個；p41：PDF 4 個、語料 0 個。引用 1400h~1403h 或 1800h~1803h 那幾列時，文字與手冊不符，而報告宣稱 CANopen 字形已按 PDF 恢復 | 用同一個逐頁字元計數把 canopen-zh 這四頁補齊，A 類數量跟著更正。影像解析度不足以分辨這個字，我只依文字層判斷，補之前請用放大影像確認 |
| 🟡 | `corpus_v3/src/bvp-com-zh.md:407`（本次新增「p16」） | 註記變成「DEV-通訊手冊 p16 同表 M1 報警 No. 4601h」。現行 DEV-通訊手冊 PDF p16 印的是 4061h（`dev-com-zh.md:464` 自己就帶 `[原印 4061h…]`，清單第 37 條）。新增的頁碼指向一頁印著相反數值的地方 | 答案帶出這條註記，工程師翻 DEV-通訊手冊 p16 核對，看到 4061h，依據不成立。清單 DF1-12 原文寫的是「中文版已修，清單第 37 條；英文版 p46 原印 4601h」 | 註記的依據改成清單 DF1-12 所記的實際印刷來源，或寫明 DEV 中文版該格本身也是改正值；不要給一個印著 4061h 的頁碼 |
| 🟡 | `dev-com-en.md:801`、`dev-com-zh.md`、`dev-um-en.md`、`dev-um-zh.md` 的 06-16 註記（各 1）；`afs-ss-en.md:990`；`lc1-com.md:229`、`:409` | 「不推論、不換算」只做了一部分。06-16 註記寫「65535（FFFFh）…64767（FCFFh，bit 8、9 即 STO1、STO2 為 0）」，四份 PDF 的該頁都沒有 FFFFh、FCFFh（文字層計數 0），屬換算加位元解讀，和這次刪掉的 p44 換算同類。另有「REV likely CCW」「疑為寫入值位元組，非寄存器數」「數字可能對調」三條推測 | 模型引用 06-16 那列時把 FCFFh 或「STO1、STO2 為 0」當成手冊內容回答，但手冊沒印 | 依同一規則處理這 7 條：只留印刷值與出處，推測移到給工程部的 D 類清單。報告已自述「不能據此宣稱零推論」，請把剩餘項目列成明確清單 |

獨立驗證
- `python3 -m py_compile`：未另跑；`check_manual_fixes.py`、`ingest.py`、`verify.py`、`tokenizer.py` 在本次都實際執行或匯入成功
- `python3 corpus_v3/check_manual_fixes.py` → 73 OK，83 notes，83 claimed，PASS
- `python3 ingest.py --manifest corpus_v3/corpus.json --out /data/tmp/rev-audit-BBm0/{a,b}` → rc=0 兩次；`cmp` a＝b＝worktree `index_mvp3`（確定性成立）
- 9 個索引檔 sha256 → 全等於 `eval/flow1/data_audit_index.json`
- chunk 逐筆比對（基準 s4-gate3）→ 文字 27、刪 1、增 0、僅 sha 1365；其他欄位只有 `m1-um-en:…:s018:c000` 變（併入 b004）
- 被刪的 `m1-um-en:UM-01-S0713-rev1.0:s018:c001`（p16「Control mode setting method」三行）→ 內容完整併入 `s018:c000`（pages [15,16]，2933 字），沒有資料遺失；`index/{graph1,graph_r,graph_r2,cases,lookup_v3,spec_v3}.jsonl` 對舊 id 的引用 0 筆
- `lookup_v3.jsonl` 與 `graph_r.jsonl` 對基準的差異 → 43 列、7 列，全落在這次改動的文件
- pytest 三批（7ae894c，`-p no:cacheprovider`）→ 28 failed／227 passed；24 failed／783 passed／3 skipped／15 errors；部署 5 failed／208 passed／4 skipped／15 errors
- 測試未涵蓋的輸入 1：28 份手冊逐頁比對 21 個簡體字的數量（語料扣掉註記與圖塊 vs PDF 文字層）→ 只有 canopen-zh p40/41/59/60 語料少於 PDF（發現 1）；p79/p80 語料多於 PDF 是合併格展開
- 輸入 2：這次加進註記的頁碼逐一對 PDF：「本頁 pN」10 處全等於該行的 page 標記；dev-com-en p12／p13（0003h／0013h、Refer to “A1 -Protect…）、p20／p21（M2 編排）、dev-com-zh p20／p21、dev-um-en p17、dev-um-zh p17／p18、canopen-zh p134（609Ah 歸原時的加減速度）、lc1-com p1／p28／p30（5.3、5.4）都對得上；只有 bvp-com-zh 的「DEV-通訊手冊 p16」不成立（發現 2）
- 輸入 3：M1 中英手冊全本搜尋 04-09、04-12、0408h、040Bh、4008h、400Bh → 0 處，移除的兩種讀法確實不是手冊文字；m1-um-en p14 文字層印「0 407h」「4 007h」（中間有空白），語料為 0407h／4007h
- 輸入 4：DEV-COM-EN p44 文字層 → M2 回應列印 0000 0000 0011b，語料照印並保留 `[手冊不一致：printed …]`

範圍檢查：無越界（diff 只有 `corpus_v3/` 的 md 與 sidecar、報告、索引證明；沒有動檢索、模型、清單或測試）。是否違反 PLAN 九.7 凍結見下

需操作員決定：
- 這次的規格（操作員 2026-12-15「全部依照手冊資料」）在 master 的 `docs/MILESTONES.md`、`docs/PLAN-2026-12-08-golive.md`、`docs/TASKS.md` 都查不到（grep 0 筆），我是依派工訊息轉述的條文審核。PLAN 九.7 寫 corpus 維持現狀；本分支改了 27 個 chunk 文字並少一個 chunk id。要不要在凍結期併入、何時併入，請操作員裁決並把條文記進規格
- 併入後向量與重排快取對這 27 個 chunk 過期，`s018:c001` 的 id 消失；`flow1s2_launch.sh` 釘的是 `s4_index.json`，`gpu_prod1.py` 有 `CHUNKS_SHA`。重算要開 GPU，屬操作員決定
- M1 p14／p15 的「兩種讀法」註記是 MILESTONES Corpus-Update-1 Result 記載的 R7 處理方式；這次依「不推論」刪掉了。兩者不一致，請確認以新規則為準
- 殘留的 7 條推測／換算註記（發現 3）要刪、要留，或改寫成只列印刷值

未檢查：951 頁逐格比對（只抽樣上列頁面）；D 類 207 列；`lookup_v3`、`spec_v3`、`graph*` 的重建（只核對雜湊）；新語料上的檢索與答案回歸（沒有 dev 題重跑；demo 測試在 worktree 因缺 `gpu_job/mvp4_requests_run12.jsonl` 全是 setup error，不會測到語料）；修改前的同環境測試；`/data/*-sealed` 未讀。審核期間 worktree 出現未追蹤的 `eval/data_audit/cell_sample100*`（16:49–16:54，不是我寫的），不在審核的兩個 commit 內
