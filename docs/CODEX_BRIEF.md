# Codex 派工單格式（操作員 2026-12-16：「指派任務時請說明清楚讓codex 可以一次改好」）

每一張派給 Codex（`codex:codex-rescue`）的工作單都要有下面五段，標題照寫（英文大寫，hook 會檢查），並在開頭引用本檔路徑 `docs/CODEX_BRIEF.md`。少一段，`.claude/hooks/rag_guard.py` 會擋下派工。

```
Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
GOAL: 一句話的結果（不是做法），加上為什麼。
FILES: worktree 絕對路徑、分支、起點 commit；要改的檔案與函式；只讀不改的檔案；規格與審查檔路徑。
ACCEPTANCE: 逐條可執行的指令與門檻（數字），每條都寫「怎麼跑、期望輸出」。包含先寫會失敗的測試。
CONSTRAINTS: 不可以做的事（下面「環境事實」全部照抄進去，再加本任務的）。
DELIVER: 結果檔路徑與內容欄位；最後回覆的字數上限與要列的數字。
```

## 環境事實（每張單都照抄進 CONSTRAINTS）

- 手冊 PDF 唯一來源：`/data/Dexmart/rag/驅動器手冊2/驅動器手冊/`。舊版資料夾已改名 `驅動器手冊-舊版-停用/`，不得當依據。`corpus_v3/src` 不是純原文（有過無註記改動），與 PDF 不同時以 PDF 為準。
- 只在指定的 worktree 改；不要改 `/data/Dexmart/rag` 主目錄；不要 push、不要合併。
- Codex 沙盒不能寫主 repo 的 `.git`：**不要 commit**，改動留在 worktree，PM 審核後代為 commit。
- 不得讀 `/data/*-sealed`。不開 GPU、不碰 AWS。
- 機器的指令 guard 不接受「程式名稱來自變數」：寫 `/data/Dexmart/rag/.venv/bin/python` 全路徑，不要 `$PY`。
- `index/`、`index_mvp3/` 若是 symlink，不要改；需要重建時在 worktree 內建實體目錄並產生新的 index proof。
- 手冊內容只照原文：不做換算、推算、位元解讀，不寫「可能／疑似／likely」。
- deploy 測試依環境而定；跑非 deploy 測試，並列出改動前後的失敗清單。
- 過關標準與門檻不可改；比對規則不可為了湊數字放寬，達不到就照實回報並分類原因。

## 一次改好的寫法

- 把審查發現逐條貼進 ACCEPTANCE，每條附重現指令與期望結果。
- 已知的中途數字（例如上次跑到哪、哪個數字低於門檻）寫進 FILES 或 ACCEPTANCE，避免重跑或重猜。
- 設計已決定的部分寫成「PM 決定」，不留給 Codex 選。
- 預期會卡住的地方（門檻達不到、資料缺）先寫好「那就怎麼回報」。
