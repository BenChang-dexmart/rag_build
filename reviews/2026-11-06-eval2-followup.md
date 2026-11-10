# Follow-up review: Eval-2 (post-demo branch, uncommitted, after agy eval2_fix) — reviewer agent, 2026-11-06

結論：有阻擋問題

前次五項全部已修：🔴 legacy 單評審 FE（normalize_fe 用於 carry、merge、report、base；重放 C1：dev_g3 confirmed 0 pending 1 [g3d-003]，ai_dev pending 1 [rd-018]）；🟡 pending 解不掉（--second-todo；g3d-003 次評 FE → confirmed、no-FE → cleared）；🟡 patch（PM 另開 sealed-judge，只傳 ids／run／輸出；第二位禁開 JUDGED、CARRIED、FINAL、SECOND_TODO 與 verdict 檔；首評最後訊息列 pending；Rule that cannot be broken 保留；git apply --check 過）；🟢 --no-band（封存一律帶）；🟢 summary 只讀 `<run>.summary.json` 並印路徑。
測試 16 passed。CLI 重放 g2g→g2i：dev_g3 28／2／0；dev_g4 29／1／0；ai_dev 22／26／0；flips 只有 g3d-022、g4d-001（皆 reply_changed=true）。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 必修 | eval/verdict_cache.py:193、:206（`bool_field` 預設 False，:155） | 第二次判決列缺 `factual_error` 欄位時被當成 no-FE，pending FE 被靜默清掉；違反 patch 第 55 行。 | carried g3d-003 配 `--second` 內容 `{"id":"g3d-003","fe":true}` 或 `{"id":"g3d-003"}` → confirmed 0、pending 0、無錯誤。 | 讀 --second（與 judged）列時 `factual_error` 必須存在且為 bool，否則報錯；測試 `{"id": X}` 讓 merge 非 0 結束；補 judged 路徑「首評 FE＋次評 no-FE → cleared」測試。 |

依 follow-up 規則不列新 🟡／🟢。未檢查：舊版 test 檔（未追蹤無備份）、sealed-judge 實際執行、封存與 sheet、graph1.py／reason.py。暫存 /data/tmp/claude-1000/-data-Dexmart-rag/db5f6176-db32-48f9-b137-b96ef6262211/scratchpad/r2/
