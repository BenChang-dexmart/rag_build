Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md（五段；Claude Opus 5.5 agent 實作，操作員 2026-12-19）

# 修正輪：審後唯一一次修正（claude_2，2026-12-21）

依 `fable-after-g5-v2.md`：每項一次實作＋一次審後修正，這是那一次；再不過整項拿掉（零除外，零不過就不凍結）。

PM 裁決（12-21，看完 X1／Y1／X2／Y2、兩讀、審查後定）：
- L0 規則「任一位標差異→第三位裁決」改為更嚴的做法：任一位標 diff=true 的表一律當成立並修，不再裁決。45–88 兩位都沒有數值錯誤。
- upper_note（節首的條件，例：6060h 須設 -1、E.00 差異見 p.20、生效代碼）不在 L0 範圍，記入待辦，本輪不做。

GOAL: 收掉審查與兩讀找到的問題，讓 L0、L4、L5、L7 有機會過關，不引入新變動。

FILES:
- worktree `/data/tmp/dx/v1fast`，分支 v1fast，起點 715215d。tag `v1-int4-freeze` 不得移動。
- 實作一（零）：`hr.py`、`hr.LAYOUT`、`eval/h1/attach.py` 與其測試；產出覆寫 `/data/Dexmart/rag/gpu_job/fix-round/attach88/`。
- 實作二（乙、甲、丁）：`mvp4.py`（乙、丁）、`flow.py`（甲）、`corpus_v3/page_conflicts.json`、`eval/fixround/`。
- PM 給的資料：`/data/Dexmart/rag/gpu_job/fix-round/conflicts_agreed.jsonl`（32 筆，兩讀一致；值與頁碼以此為準）。
- L0 讀者紀錄（只讀）：`/data/Dexmart/rag/gpu_job/fix-round/l0/{X1,Y1,X2,Y2}.jsonl` 的 `detail`。

ACCEPTANCE:
- 零（以 attach88 的檔名為準）：
  1. `canopen-zh_034`：帶出 p28 表後的說明（目前全缺；英文版有）。
  2. `canopen-en_134`：識別行寫明這份 SDO 清單屬於頁上哪一張截圖／Box。
  3. 所有附表濾掉內部編輯標記（`[手冊疑似錯誤：…]`、`[中英版不一致：…]`、`[原印 …修正…]` 等，以 corpus 實際出現的標記格式為準，寫成一條通用規則，不逐表寫）；更正後的值保留。涵蓋 `ev-ss-zh_005`、`ev-ss-en_027`、`ev-um_006`，以及表格內原本就有標記的 5 張。
  4. `dev-um-zh_004`：跨頁的 ALARM LED 列合成一列（ALM-M1／ALM-M2 同格，狀態說明共用），不重複表頭。
  5. `ev-um_006`：17 列都在表格內（CN6、VR、STA／ALM／PWR LED、接地螺絲回到表內）；表前不帶頁上產品圖的引線標籤。
  6. `ev-um_021`：不加 PDF 沒有的表頭字（「設定」）；無表頭的表照原樣列出。
  7. `ev-ss-en_030`、`ev-ss-en_031`、`ev-ss-zh_019`、`ev-ss-zh_020`（由接線圖整理的表）：不呈現 PDF 沒印的表頭；改成一行指向該頁接線圖（例：「見 PDF 第 N 頁接線圖」）。
  8. 綁定、轉人工決定 728＋400 重放逐題不變。只列改過的表到 `attach88/changed.txt`（之後只重讀這些表）。
- 乙：放出規則加一條通用收窄：句子中的英數代碼（型號、機種代碼、參數編號等）必須出現在綁定的那幾列或欄名格內，否則不放出。重放後 `released.jsonl` 不得含 g4d-019；列出仍放出的句子（G5 的只寫 `/data/gate5-sealed/run/fix/released_g5.jsonl`）。其餘題回覆逐字不變。
- 甲：`ask_condition` 反問時帶 `state.pending`（前例 `infer_scope.py:338`），客戶只回條件詞（如「CANopen」）時接回原題。加一個多輪測試（不用 G5 題目文字）。
- 丁：依 `eval/fixround/conflicts.py` 的格式把 32 筆填進 `corpus_v3/page_conflicts.json`，格式檢查要過；列出 1128 題重放中觸發註記的題號與每題附上的註記句（G5 的句子只寫 `/data/gate5-sealed/run/fix/`）。
- 每項一個 commit（不 push；`git commit -- <明確路徑>`；作者用最近一筆 commit 的 name／email；結尾 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`）。前後失敗測試清單相同（目前 132 項）。測試：`DEXRAG_MVP=3 DEXRAG_TEST_TMP=/var/tmp/dexrag-v1fast /data/Dexmart/rag/deploy/.venv/bin/python`。

CONSTRAINTS:
- 同 `fix-round.md` CONSTRAINTS 全部（PDF 唯一來源 `驅動器手冊2/`；不改 corpus 文字、索引、讀取模型提示詞、登記冊名單、門檻；不寫 G5 題目／答案文字；不讀其他 `/data/*-sealed`；不開 GPU、不碰 AWS、不 push；guard 擋就停）。
- 兩位同時在同一 worktree，只改自己的檔案；要動對方的檔先停下回報。
- 這是唯一一次審後修正；做不到的條目照實回報，不放寬。

DELIVER: commit、改了哪些檔、重放數字與改變的題號、`changed.txt` 清單、未達成條目與原因。繁體中文，300 字以內，只寫題號與數字。
