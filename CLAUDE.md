# Dexmart 客服 RAG（`rag/`）

任何 session 開始時，主 Claude、developer agent、`rag-reviewer` 都要先讀這兩份文件，再讀 repository：

1. `docs/PROJECT_CONTEXT.md`：設計原則、已核准決策、目標架構。
2. `docs/MILESTONES.md`：各階段已核准需求與範圍外清單（reviewer 的唯一 spec）。

**不要把我們現在的簡單做法當成最終架構，也不要因為知道最終架構就提前把所有東西實作進來。**

- Repository 實況優先於聊天摘要。文件與程式碼不一致時，明確回報差異，不要自行選一個版本。
- 不跳 milestone。需求不清楚時列為操作員決定，不自行補需求。
- 每個 milestone 的流程：測試 → `rag-reviewer` 審核 → 審核原文存 `reviews/YYYY-MM-DD-<stage>.md` → 操作員決定 → 才進下一階段。
- 回報操作員時分兩段：階段結果，以及審核原文。
- 只有操作員核准後才能修改 `docs/MILESTONES.md`，並註明日期。
- git：只 stage 明確路徑；`index/` 已 gitignore；不 commit `tech file/*.step`。
