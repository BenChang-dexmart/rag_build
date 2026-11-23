# rag-reviewer：Corpus-Update-1（修正清單套用）— 2026-11-23

審核對象：commit e8c6c8e、38af7cb（`docs/manual-fixes-2026-11-23.json`、`corpus_v3/check_manual_fixes.py` 與兩個 commit 動到的檔）。以下為審核原文。

---

結論：有條件通過
審核範圍：Corpus-Update-1（修正清單套用；spec：`docs/TASKS.md` 2026-11-23 操作員規則第 15／19／21／23 行＋`docs/briefs/2026-11-22/corpus_update.md`＋`docs/PROJECT_CONTEXT.md` 原則 5 例外；`docs/MILESTONES.md` 無此階段條文）；commit e8c6c8e、38af7cb：`docs/manual-fixes-2026-11-23.json`、`corpus_v3/check_manual_fixes.py`、16 份 `corpus_v3/src/*.md`、`corpus_v3/waivers/*.json`、`corpus_v3/verify.py`、`UPDATE-2026-11-22.md`、`CONFIRM.md`、`ai_rulings.json`、建置檔

需求核對
| # | 需求（引自 TASKS.md / brief / PROJECT_CONTEXT） | 狀態 | 證據 |
|---|---|---|---|
| 1 | 可由舊版／另一語言版／同份規則推出的誤植，語料改成正確值並留「原印 X，依 Y 修正」；推不出的保留「手冊不一致」（TASKS 15） | ✅ | `git diff 8c83e81 38af7cb -- corpus_v3/src/`：16 份只動修正點；每處含 `[原印 …，依 … 修正]`；dev-com-zh p20/p21 兩種讀法改依 R4 判定 |
| 2 | 每筆修正記在 `docs/manual-fixes-*.json`（頁碼、原文、依據）；verify 不符寫 waiver（TASKS 15） | ✅ | json 50 筆皆有 doc_id/page/printed/correct/basis；waivers 註明「第 N 條」（bvp-com-en p18 ×3、dev-com-en p20/p21、dev-um-en/zh、lc1-com、m1-ss、m1-um-zh、rms1-cal） |
| 3 | 操作員定案：no 3 RMS1 -255~255；no 4 用 0403h；no 7 InhibitTime 照文件、移出清單；no 20 M1 錯字改正（TASKS 19） | ✅ | rms1-cal 行 `[截圖印 Limit ±256；操作員 2026-11-23 確認範圍 -255~255]`；bvp-com-en p18 `4000h ~ 4003h[原印 4000h ~ 4004h…]`；canopen-en 行 1343/1909/2062–2065/2098 與 8c83e81 相同（`git diff … | grep -c InhibitTime` → 0）、p64/p65 兩條 `[手冊不一致]` 保留；m1-um-zh p16/p20 `OFFSET對應`／`偏移轉速` |
| 4 | R1–R4 依操作員 2026-11-23 判定（TASKS 21、23） | ✅ | dev-um-zh p3/p9、dev-um-en p3/p8 `24~70VDC[原印 20~70VDC…]`；canopen-en p130 `Acceleration/Deceleration[原印 Deceleration…]`；dev-ss p5、dev-um-zh p9、dev-um-en p8 `[依新版規格書 p2：…]`、正文保留原印；dev-com-zh p20、dev-com-en p20/p21 依 M2 編排 |
| 5 | R5／R6（PM 裁定，UPDATE §16） | ⚠️ | dev-um-zh p17、dev-um-en p16/p17 已改；R6 依據 dev-com-zh p20 行 29 印 `0403h／4003h` 屬實；但 R5 把「未經工程部確認」的判定 B 擴到操作員未點名的 DEV-UM，見需操作員決定 |
| 6 | 清單與 src 交叉檢查（UPDATE §13） | ✅ | `check_manual_fixes.py` → 50 entries, 51 notes, 51 claimed, PASS；篡改測試見獨立驗證 |
| 7 | verify 每份 PASS、figcheck 0 行、pytest（brief 步驟 6） | ✅ | 見獨立驗證 |
| 8 | 不做：不重建索引、不碰 GPU、不改題組／答案鍵／MILESTONES／xlsx | ✅ | 兩個 commit 檔案清單只有 corpus_v3/ 與 docs/manual-fixes；`git status` corpus_v3/ 乾淨 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🟡 | `eval/test_check_mvp_questions.py:66`（CONFIRM.md 消費者）；`mvp4.py:1011`（HEAD）與 `corpus_v3/ai_rulings.json` | 本次移除 CONFIRM 列與 ai_rulings 裁定後，直接消費者的期望值沒跟上，而 UPDATE §15 只宣稱 `test_verify_v3` 13 passed | `python3 -m pytest eval/test_check_mvp_questions.py::test_conflict_count` → `assert 76 == 81` FAIL；`mvp4.py:1011` 自檢要求對 4061h 主張發出決定 26 的「4601h…尚未經工程部確認」提示，而 dev-com-zh p16 現為 `4601h[原印 4061h…]`、ai_rulings 4061h 列 13→10（derived_data.log 記此自檢在 HEAD 失敗；我未跑 test_mvp4，因工作區該檔被另一工作修改中） | 由語料負責人定新期望值（CONFIRM 列數、4061h 由「裁定提示」改為「原印註記」），與 D 任務一起處理；UPDATE 註明哪些消費者測試在 HEAD 失敗 |

獨立驗證
- `python3 -m py_compile corpus_v3/check_manual_fixes.py corpus_v3/verify.py` → ok
- `python3 -m pytest -q test_verify_v3.py` → 13 passed
- `python3 corpus_v3/verify.py <doc>`（dev-um-zh、dev-um-en、dev-com-en、dev-com-zh、canopen-en、lc1-com、m1-ss、rms1-cal） → 8 PASS；`figcheck.py` 5 份 → 0 行
- 確定性：`check_manual_fixes.py` 跑兩次 `cmp` → IDENTICAL；`git status --short corpus_v3/` → 空
- 篡改測試（複本 `/data/tmp/cmf.89KP`）：正文退回原印、保留註記 → `MISS no R1` + `EXTRA` FAIL（正確）；清單頁碼改錯（no 26→p15）→ MISS+EXTRA FAIL（正確）；清單 `correct` 改成子集 `Acceleration`（實際 `Acceleration/Deceleration`）→ 仍 PASS（token 子集比對，檢查器偵測不到清單值與 src 不同的這類情況，列為已知限制、非發現）
- 測試未涵蓋的真實語料輸入：(1) bvp-com-zh p19 行 24 印 `0400h ~ 0403h | 4000h ~ 4003h`（no 4 依據成立）；(2) dev-com-en p46 行 21 `M1 | 0003h | 4601h`、dev-com-zh p23 行 5 `011Eh / 3D1Eh`（no 37、X1 依據成立）；(3) m1-ss p5 `工作環境溫度 0℃ ~ 40℃`（no 27 依據成立）；(4) m1-um-zh p14/p15 行 21/22/40 與 m1-um-en p14/p15 行 70/71/139：`04-01~04-04 = 0400h ~ 0404h / 4000h ~ 4004h` 重疊、`數位減速時間` 與 `緩加速時間` 同為 `04-05~04-08 / 0404h~0407h`，無任何註記（見需操作員決定）
- `git diff 8c83e81 38af7cb -- corpus_v3/src/` → 16 份、每份只有修正點的 hunk，無其他內容變動
- 程序說明：我的一次複本測試指令路徑寫錯，兩段 one-liner 誤改了工作區的 `docs/manual-fixes-2026-11-23.json`（R2 correct、no 26 page）；已立即 `git checkout -- docs/manual-fixes-2026-11-23.json` 還原，`git status`／`git diff HEAD` 該檔與 corpus_v3/ 皆為空，`check_manual_fixes.py` 重跑 PASS；src 未被動到。

範圍檢查：無越界（未建索引、未碰 GPU／題組／MILESTONES／xlsx）

需操作員決定：
- R5：操作員判定 B（TASKS 23）只點名 dev-com-zh p20、dev-com-en p20/p21，且註明「未經工程部確認」；PM 把它擴到 dev-um-zh p17、dev-um-en p16/p17（UPDATE §16「PM ruling」），現在 4 份 DEV 文件都把未確認的推論寫成正文值（註記只寫「依 M2 編排修正（操作員 2026-11-23）」，沒有「未經工程部確認」字樣）。是否接受，或在註記加上未確認。
- 同樣的誤植在 M1-UM 沒處理：m1-um-zh／m1-um-en p14 印 `0400h ~ 0404h` 重疊（R6 的規則同樣適用），p14/p15 減速時間與緩加速時間同 ID 同位址，且完全沒有 `[手冊不一致]` 註記；bvp-com-zh p19 同樣重疊只留 `[中英版不一致]`。問 M1 位址會得到無標示的重疊值。要擴到 M1／BVP，還是至少補「手冊不一致」。
- `docs/MILESTONES.md` 仍無 Corpus-Update-1 條文與 Result 段（與上次審核相同）。

未檢查：未重跑 `build.py` 與全量 `verify.py`（建置檔只以 `grep 原印` 確認含修正列）；未跑 `test_mvp4.py`（工作區被另一工作修改）；R4／R5 判定 B 的技術正確性（M1＝M2−10h）未對 PDF 原頁驗證，只核對 src。
