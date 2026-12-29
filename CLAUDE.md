# Dexmart 客服 RAG（`rag/`）

任何 session 開始時，主 Claude、developer agent、`rag-reviewer` 都要先讀這兩份文件，再讀 repository：

1. `docs/PROJECT_CONTEXT.md`：設計原則、已核准決策、目標架構。
2. `docs/MILESTONES.md`：各階段已核准需求與範圍外清單（reviewer 的唯一 spec）。

**不要把我們現在的簡單做法當成最終架構，也不要因為知道最終架構就提前把所有東西實作進來。**

- Repository 實況優先於聊天摘要。文件與程式碼不一致時，明確回報差異，不要自行選一個版本。
- 不跳 milestone。需求不清楚時列為操作員決定，不自行補需求。
- 每個 milestone 的流程：測試 → `rag-reviewer` 審核 → 審核原文存 `reviews/YYYY-MM-DD-<stage>.md` → 操作員決定。
- 操作員 2026-10-25（「1B」）：Dense-2 → Rerank → Benchmark-4（新保留題）→ Gate 連跑，最後一次驗收，取代 10-24「我希望是每個Section驗收」；階段內的測試、審核、修正全自動；審核未通過先修好；標 PASSED 要操作員的話（2026-12-15 起品質判定由 claude_2 把關，見「品質把關」）。
- 分工（操作員 2026-12-16「codex寫程式做事很厲害 你負責驗收就好 用codex gpt6.3 astra low就好」，取代下列 11-10 的開發分工）：寫程式、出題、資料修正都交 Codex（`codex:codex-rescue`，模型與 effort 由 `~/.codex/config.toml` 預設 `gpt-6.3-astra`／`low`），派工單照 `docs/CODEX_BRIEF.md`；Claude（主對話、`reviewer`、`rag-reviewer`、`sealed-judge`、盲評與二讀）只做驗收。
- **暫時改變（操作員 2026-12-19「先不要派功給codex用claude 5.5 opus」）**：寫程式、出題、資料修正先由 Claude Opus 5.5 agent 做，不派 Codex，直到操作員另說；派工單仍照 `docs/CODEX_BRIEF.md` 五段；寫的 agent 不驗收自己的成果，由另一個 `reviewer`／`rag-reviewer` 審。（操作員 2026-12-23 拿掉 `rag_guard` hook：不再登記可寫路徑，本條與分工只靠本檔與審查。）**操作員 2026-12-23「你可以呼叫codex astra幫你做事」：Codex 恢復可用；同日「讓codex做完所有事情好了你負責指揮」：實作全部交 Codex astra，Claude 負責派工與驗收，取代 12-19 的暫停。這台直接用 CLI 並帶 `-m gpt-6.3-astra -c model_reasoning_effort="low"`（`~/.codex/config.toml` 沒有設模型）。****操作員 2026-12-23 晚（Codex 用量到上限時）「用claude做事情」：實作改由 Claude Opus agent 做，直到操作員另說；寫的 agent 不審自己的成果。**
- **操作員 2026-12-28「可以交付更多事情給他 所以我需要你做為pm設計好任務」**：操作員自己操作的 Gemini（稱 Neon）可以照派工單寫程式；claude_2 寫單與驗收（重跑測試＋另一位審查者），規則與清單在 `docs/briefs/2026-12-28/neon-queue.md`。Neon 不出題、不評分、不合併。**操作員 2026-12-29「可以讓neon開主機驗證甚麼的不要讓他瞎子摸象」**：同日「我以為是改完後自己上機驗證」：Neon 改完在自己的分支上 commit、自己裝上主機用真服務驗證、自己關機（規則在 `C:\data\tmp\dx\neon-base\host\README.md`）；push、合併、成績判定仍歸 claude_2。**操作員 2026-12-28 晚「就不用codex了 我覺得neon挺不錯的」**：不再用 Codex，也不等它的意見；實作和只讀診斷都派 Neon，取代 12-26 的「Codex 診斷、Claude 改」。
- 舊分工（操作員 2026-11-10「全使用claude工作 除非我特別指派」，取代 11-05；開發部分已被上一條取代）：主對話當 PM 不改產品程式；寫程式、看圖、出題都由 Claude agent 做（開發預設 Opus，難題 Fable，例行 `haiku-worker`）；`fable-planner` 卡關時決定下一步；`sealed-judge` 評封存題；`rag-reviewer` 驗證實作；Codex、agy 只在操作員點名時用；操作員決定過關標準（品質判定 2026-12-15 起由 claude_2 把關）。模型與規則見 `docs/COLLABORATION.md` 開頭「現行分工」。
- 回報操作員時分兩段：階段結果，以及審核原文。
- 品質把關（操作員 2026-12-15「你負責把系統做好修好 後續我在處理上線的事情」「品質也是你來把關」）：claude_2 依 PLAN 第九節的固定門檻做品質判定（Go／Conditional Go／No-Go），不改門檻、不自己評分（評分只由 `sealed-judge`，報告經 `rag-reviewer`）；判定結果與依據交給操作員，上線事務（經費、試用人員、客戶、採購）由操作員處理。
- 過關標準（門檻、通過規則、封存題使用）只有操作員能改；操作員 2026-11-23 將評分規則與規劃交給 claude_2（目標：功能足以上線的客服系統；定案記在 `docs/TASKS.md`「等你決定」，註明日期），PASSED 與花錢的事仍由操作員決定（2026-12-15 起品質判定改由 claude_2 把關，見上一條）；其他規格條文由操作員或卡關時的 Fable（`fable-planner`，操作員 2026-11-05）修改，都註明日期與理由；各階段的 Result 段是紀錄，claude_2 可直接更新（操作員 2026-10-24）。
- 任務清單 `docs/TASKS.md`（操作員 2026-11-04）：開始或完成一件事就更新（完成改 `- [x] … YYYY-MM-DD`，縮排行寫做了什麼與結果數字）。（右側面板 mod `rag-tasks` 已於 2026-11-18 由操作員要求移除；檔案仍在 `~/.claude/mods/rag-tasks`。）
- git：只 stage 明確路徑；`index/` 已 gitignore；不 commit `tech file/*.step`。

## 規則與強制方式（`/pstack:correct` 維護）

| 規則 | 由什麼強制 |
|---|---|
| 程式、題組、資料修正由 Codex 做，Claude 只驗收（操作員 12-16；12-15 兩次更正：「請codex」「codex修 claude審」） | 無機制（`rag_guard` hook 於 2026-12-23 由操作員拿掉）；現行分工見上方 12-19 那條，由審查把關 |
| 派給 Codex 的工作單要一次說清楚（操作員 12-16） | 無機制（原由 `rag_guard` hook 檢查，2026-12-23 拿掉）；照 `docs/CODEX_BRIEF.md` 五段派工，派工者自律 |
| 手冊 PDF 只用現行版 `驅動器手冊2/`（12-15 三份派工單指向舊版） | 架構：舊資料夾改名 `驅動器手冊-舊版-停用/`，舊路徑不存在、照抄會直接失敗；`docs/CODEX_BRIEF.md` 環境事實第一條 |
| GPU 開機前先確認 AWS 登入；東京缺貨時重試，不要人工一直重開 | `gpu_up.sh`（exit 2＝登入過期、1＝缺貨放棄）；用假 aws 重現 12-08 兩個實際失敗 |
| 規格的驗收條件交出前，要先用現有答案鍵算過，確認有可能成立（12-08 C3；12-16 C 列號規格訂 95 % 未先算，CPU 上限只有 85.9 %，第二次） | 開 GPU 前的 CPU 上限關卡：`eval/c_rownum` 的 coverage 重放須先達標才可 `gpu_up.sh`（C 規格修訂 2026-12-16 第 1 條）；通用腳本化待補 |
| 兩個模型做同一份報告時，各寫自己的檔名（`-claude`、`-codex`），合併稿另存 `-final` | 派工提示詞裡寫明路徑（12-08 Codex 覆蓋了 Claude 原稿；只發生一次，先不加檢查） |
| 報告裡寫「錯誤屬於哪一類」時，要附上模型實際引用的 chunk id 或那一列 | `rag-reviewer` 審報告時核對（11-27 把 ds2-001 寫成「讀成 C 版」，實際是同一張表讀錯列） |
| 派 agent 時配合用量：出題、二讀、報表用 Sonnet 或 `haiku-worker`；只有改產品程式用 Opus；回報限 150 字 | 派工者自律（12-08 每個 Opus agent 約 25–34 萬 token） |
| 舊 worktree：HEAD 已併入 master、而且只剩 index 的 symlink，就可以刪 | 12-09 已清 6 個；還留著的 `defrule2`、`proto_nonanswer` 有未提交的修改，`data1-proof`、`final1-rebuild` 存有 index 實體副本 |
