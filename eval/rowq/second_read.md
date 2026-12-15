# 二讀紀錄（second reader）

來源：corpus 所依的 PDF 在 `驅動器手冊2/`（OMJ1E 只在該夾；`驅動器手冊/` 有 9 份是舊版，逐項比對後只有 ls-001 的值不同）。
方法：每題的每個 gold 頁用 pdftotext -layout 取原稿頁，逐儲存格比對 gold quote；列表/計數題讀完整張表確認完整與數量；rq-011、ls-001 另看頁面圖。
結果：OK 66、fixed 3、flagged 1（其中 ls-001 為 OK 加版本註記）。修正已寫入 items_rowq.py / items_list.py，重跑 build.py 與 check_gold.py（273 gold quotes, 0 failed）。

| id | 結果 |
|---|---|
| rq-001 | OK |
| rq-002 | OK |
| rq-003 | OK |
| rq-004 | OK |
| rq-005 | OK |
| rq-006 | OK |
| rq-007 | OK |
| rq-008 | OK |
| rq-009 | OK |
| rq-010 | FIXED：controlword 誤植，CST bit 10 Reserved 在 10.6 Statusword 表（10.5 Controlword 只印 bit 8 Halt）→ 題目與答案改 statusword |
| rq-011 | OK |
| rq-012 | FLAGGED：中文版名稱印「(保留參數)」但說明/預設照常列出；英文版同列無保留標示，「能不能用」無唯一答案 |
| rq-013 | OK |
| rq-014 | OK |
| rq-015 | OK |
| rq-016 | OK |
| rq-017 | OK |
| rq-018 | OK |
| rq-019 | OK |
| rq-020 | OK |
| rq-021 | OK |
| rq-022 | OK |
| rq-023 | OK |
| rq-024 | OK |
| rq-025 | OK |
| rq-026 | OK |
| rq-027 | OK |
| rq-028 | OK |
| rq-029 | OK |
| rq-030 | OK |
| rq-031 | FIXED：同上，改問 statusword；答案 bit 10、bit 13 Reserved（bit 12 為 Drive follows command value） |
| rq-032 | OK |
| rq-033 | OK |
| rq-034 | OK |
| rq-035 | OK |
| rq-036 | FIXED：動態資料表在 p12–14 還有 ID 12、13、14、15、16、17–24、25、27–32 等大量 Reserved 列，原答案只列 4 個、題目卻問整張表 → 題目限定 ID 02 到 ID 10，答案（ID 02、07、09、10）核對無缺 |
| rq-037 | OK |
| rq-038 | OK |
| rq-039 | OK |
| rq-040 | OK |
| ls-001 | OK（版本註記）：舊版 SS-01-S0571（驅動器手冊/）印 F: 20~70VDC，corpus 所依新版（驅動器手冊2/）印 24~70VDC，答案依新版 |
| ls-002 | OK |
| ls-003 | OK |
| ls-004 | OK |
| ls-005 | OK |
| ls-006 | OK |
| ls-007 | OK |
| ls-008 | OK |
| ls-009 | OK |
| ls-010 | OK |
| ls-011 | OK |
| ls-012 | OK |
| ls-013 | OK |
| ls-014 | OK |
| ls-015 | OK |
| ls-016 | OK |
| ls-017 | OK |
| ls-018 | OK |
| ls-019 | OK |
| ls-020 | OK |
| ls-021 | OK |
| ls-022 | OK |
| ls-023 | OK |
| ls-024 | OK |
| ls-025 | OK |
| ls-026 | OK |
| ls-027 | OK |
| ls-028 | OK |
| ls-029 | OK |
| ls-030 | OK |
