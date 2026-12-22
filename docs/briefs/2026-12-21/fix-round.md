Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md（五段；由 Claude Opus 5.5 agent 實作，操作員 2026-12-19）

# G5 後修正輪（claude_2，2026-12-21）。裁決 `fable-after-g5-v2.md`（主），細節沿用 `fable-after-g5.md` 第三節。

GOAL: 用通用機制修掉 G5 量到的缺陷，讓 G5 重放 ≥383、事實錯誤 ≤2，且不產生新錯誤；只凍結一次。

FILES:
- worktree `/data/tmp/dx/v1fast`，分支 v1fast，起點 fd1471b（考過的版本留在 tag `v1-int4-freeze`，不得移動）。
- 實作一（零、丙）：`hr.py` 與其測試；系列閘門所在的檔案只在丙需要時改。**先做零，零完成並 commit 後才做丙。**
- 實作二（乙、甲、丁）：引文／數字核對所在的檔案、控制器（`flow.py`）與提示路徑、丁的新資料檔與產生腳本。順序乙→甲→丁。
- 兩位同時在同一個 worktree：只改自己那幾項的檔案。要動對方的檔案（尤其 `hr.py`、`flow.py`）先停下來在最後回覆寫明，不要自行改。
- 只讀：`gpu_job/value-v1b/gate/`（開發題 728，INT4 最終回覆）、`gpu_job/e2e-int4/out/`、`/data/gate5-sealed/facts.jsonl`、`/data/gate5-sealed/run/`（G5 已轉開發題，可以讀）。
- 索引用 `/data/tmp/g5/idx/index_mvp3/chunks.jsonl` 這一版（與考試 provenance 雜湊相符）；主目錄的 `index_mvp3` 是舊版，不要用。

ACCEPTANCE（每項先寫會失敗的測試；測試不得照抄 G5 題目文字）:
- 零：附表＝這張表在手冊裡的完整樣子：完整標題路徑、表格正上方到前一個標題或前一張表之間的文字行、表格、表後的註記與條件行；長表只附表頭時同樣帶出。綁定、哪些題轉人工，逐題不變（728＋400 重放比對）。產出 `/data/Dexmart/rag/gpu_job/fix-round/attach88/`：88 張登記表各一個檔，含新附表全文、doc_id、PDF 頁碼、表前表後帶出的行；另有 `index.jsonl`。
- 乙：只有兩條結構規則（欄名格＋同欄格的引文綁到那幾列再核對數字；來源在字中間換行時比對去掉該換行）。數字核對不動。列出 1128 題重放中被放出的每一句到 `gpu_job/fix-round/released.jsonl`（id、句子、引文、chunk id、頁）；dc-022、dsc-009 不得被放出；其餘題回覆逐字不變。G5 的句子只寫到 `/data/gate5-sealed/run/fix/released_g5.jsonl`，不寫進 repo。
- 甲：控制器新選項，原答案一字不動，後面加一行固定反問（中、英各一句），只在事實路線狀態是 answer 時有效。提供 GPU 量測工具：新舊控制器提示詞各跑 1128 題存檔事實回覆，輸出每題選擇，用法寫清楚，支援 `--dry-run`，跑完自己關機、有截止時間；照現有啟動器做法，不要新寫開關機邏輯。CPU 測試用假模型。
- 丁：腳本列出同一份手冊、同一參數編號，「設定範圍」或「預設值」在不同頁不同的候選，存 `gpu_job/fix-round/inconsistent_candidates.jsonl`（doc_id、參數、欄位、每頁的值、頁碼）。資料檔格式與提示路徑做好，內容等兩讀後由 PM 給；檔案空的時候系統行為與現在相同。列出 1128 題中引用到候選的題號。
- 丙：題目寫出共用手冊「非系列章獨有」的節名時，不在檢索前反問。1128 題中閘門改變的只能是 G5f-076、G5f-218。做不到就不做，照實回報。
- 每項一個 commit（不要 push；`git commit -- <明確路徑>`，作者用最近一筆 commit 的 name／email，結尾附 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`）。改動前後的失敗測試清單要相同。測試指令：`DEXRAG_MVP=3 DEXRAG_TEST_TMP=/var/tmp/dexrag-v1fast /data/Dexmart/rag/deploy/.venv/bin/python`。

CONSTRAINTS:
- 手冊 PDF 唯一來源：`/data/Dexmart/rag/驅動器手冊2/驅動器手冊/`；與 corpus 不同時以 PDF 為準。不改 corpus、索引、讀取模型提示詞、登記冊名單、門檻。
- 不得針對單一題寫特例；不得在程式、測試、資料檔、commit 訊息裡寫 G5 題目、答案或回覆文字（只寫題號）。
- 不得讀 `/data/gate3-sealed`、`/data/gate4-sealed`、其他 `/data/*-sealed`（gate5 除外）。不開 GPU、不碰 AWS、不改 `/data/Dexmart/rag` 產品程式（`gpu_job/fix-round/` 可寫）、不 push、不合併。
- 指令 guard 不接受「程式名稱來自變數」，寫全路徑；被擋就停下回報，不要換寫法繞過。
- 不 commit `eval/v1fast/` 的 `cpu_scores.jsonl`、`pool.out`、`ranks.json`、`replay_a.json`。
- 手冊內容只照原文，不換算、不推算。達不到就照實回報並分類原因，不放寬比對。

DELIVER: 每項的 commit、改了哪些檔、重放數字（改變的題號）、未達成的條目與原因。最後回覆繁體中文，400 字以內，只寫題號與數字，不寫題目文字。
