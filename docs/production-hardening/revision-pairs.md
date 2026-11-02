# Revision pairs for decision 25 (2026-11-02)

Rule (COLLABORATION decision 25): for a `[中英版不一致]` note, answer with the newer version, by the date of the
last row of each document's own revision history. Source table: Codex gpt-6-sol fact finding, copied below.

## claude_2 ruling per pair

| Pair | Newer | Notes in corpus | Ruling |
|---|---|---|---|
| bvp-com | en (2025-06-30 vs 2024-01-09) | 49 | **en wins** |
| dev-um | en (2025-03-28 vs 2025-01-16; zh is 1.0 Preliminary) | 30 | **en wins** |
| m1-um | en (2026-01-17 vs 2025-02-05; both 1.0 Preliminary) | 4 | **en wins** |
| dev-com | en: operator 2026-11-02, file dates (en last year, zh the year before); revision tables differ by one day | 58 | **en wins** |
| ev-ss | zh: operator 2026-11-02, file dates (zh last year, en the year before); zh cover says 2025-10-14 | 30 | **zh wins** |
| bvp-ss | same edition: operator 2026-11-02, files a minute apart on the same day | 7 | **same edition**: both listed; the 7 differences are translation differences for engineering |
| canopen | same revision 8.0, same date (en file name says 2026-06-11) | 0 | no notes; nothing to decide |

Counts are notes in both files of a pair. 171 notes resolve by the rule (operator file dates added 2026-11-02 for dev-com
and ev-ss); 7 (bvp-ss) stay "both listed" until engineering answers. A one-day or three-day gap is treated as the same edition: the date alone cannot show which text is the
corrected one.

## Codex table (verbatim)

以下一律以**文件內修訂紀錄的最後一筆日期**比較；「較新」不代表兩份文件已確認是同一版的翻譯。頁碼依 `<!-- page N -->` 標記。[文件清單](/data/Dexmart/rag/corpus_v3/docs.json)的文件號取自 `source_pdf` 檔名；索引值取自 [chunks.jsonl](/data/Dexmart/rag/index_mvp3/chunks.jsonl) 的 `version`。

| 配對；文件號（中／英）；索引 `version`（中／英） | 中：修訂、日期、頁 | 英：修訂、日期、頁 | 依末筆日期較新 | 有歧義？原因 |
|---|---|---|---|---|
| bvp-com<br>UM-01-S0604／UM-01-S0608<br>UM-01-S0604-rev1.2／UM-01-S0608-rev1.4 | 1.2、2024-01-09、46 | 1.4、2025-06-30、47 | 英 | **是**：文件號及修訂變更項目不同。 |
| bvp-ss<br>SS-01-S0595／SS-01-S0596<br>SS-01-S0595-rev1.6／SS-01-S0596-rev1.7 | 1.6、2025-07-14、6 | 1.7、2025-07-17、6 | 英 | **是**：文件號、變更項目不同；中文封面發行日期另寫 2025-07-17。 |
| canopen<br>兩份 `docs.json` 檔名均無 UM／SS 文件號<br>CANopen-rev8-20260115／CANopen-rev8-20260611 | 8.0、2026-01-15、6 | 8.0、2026-01-15、6 | 同日 | **是**：英文檔名及索引標示 2026-06-11，與文件修訂表的 2026-01-15 不符；兩表變更項目相符。 |
| dev-com<br>UM-01-S0577／UM-01-S0605<br>UM-01-S0577-rev1.4／UM-01-S0605-rev1.0 | 1.4、2023-08-11、46 | 1.0、2023-08-12、47 | 英，僅晚一天 | **是**：英文日期較晚，修訂號卻較低；文件號及變更項目不同。 |
| dev-um<br>UM-01-S0700／UM-01-S0631<br>UM-01-S0700-rev1.7／UM-01-S0631-rev1.1 | 1.0、2025-01-16、28 | 1.1、2025-03-28、29 | 英 | **是**：中文索引稱 1.7，修訂表只列 1.0；文件號及變更項目不同。 |
| ev-ss<br>SS-01-S0264／SS-01-S0265<br>SS-01-S0264-rev6.4／SS-01-S0265-rev5.3 | 6.4、2024-08-14、14 | 5.3、2024-08-14、22 | 同日 | **是**：文件號、修訂序列及變更項目不同；中文封面發行日期另寫 2025-10-14。 |
| m1-um<br>UM-01-S0701／`UM-0713-S`（檔名；內文為 UM-01-S0713）<br>UM-01-S0701-rev1.0／UM-01-S0713-rev1.0 | 1.0、2025-02-05、24 | 1.0、2026-01-17、24 | 英 | **是**：同為 1.0／Preliminary，日期卻相差近一年；文件號不同。 |

**所用末筆原文**（各行均為該檔修訂紀錄的最後一筆）：

```text
bvp-com-zh | 1.2 | 20240109 | 修正驅動器輸出電流，單位: 0.1 A。 |
bvp-com-en | 1.4 | 20250630 | Add STO description. |
bvp-ss-zh  | 1.6 | 20250714 | 機種修訂 |
bvp-ss-en  | 1.7 | 20250717 | Model Revision |
canopen-zh | 8.0 | 15 Jan 2026 | 新增 OMSX 和 Cia402 說明 |
canopen-en | 8.0 | 15 Jan 2026 | Added OMSX and CiA 402 documentation |
dev-com-zh | 1.4 | 20230811 | 01-01、01-17 參數說明修正。新增參數 02-15、02-19 說明。更新轉矩限制(03-13/03-29)與電流保護( 05-15)參數說明。IO 功能名稱修正。05-17 功能名稱修正增加 CAN。 |
dev-com-en | 1.0 | 20230812 | Preliminary. |
dev-um-zh  | 1.0 | 20250116 | Preliminary |
dev-um-en  | 1.1 | 20250328 | Add STO function. |
ev-ss-zh   | 6.4 | 20240814 | 修正 EMI CISPR22 Class B 機種 |
ev-ss-en   | 5.3 | 20240814 | Correct the EMI CISPR22 Class B compatible model. |
m1-um-zh   | 1.0 | 20250205 | Preliminary |
m1-um-en   1.0          20260117            Preliminary
```

七組以外，同產品但**沒有同類文件的另一語言版**者：EV 的 `ev-um`（中）、`ev-com-en`（英）；DEV 的 `dev-ss`（中）；M1 的 `m1-ss`（中）；LC1 的 `lc1-ss`、`lc1-com`（皆中）；RMS1 的 `rms1-ss-en`（英）、`rms1-cal`（中，且文件類型不同）。