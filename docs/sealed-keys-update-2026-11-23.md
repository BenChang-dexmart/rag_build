# 封存題答案鍵依新版手冊更新（2026-11-23）

依據：操作員 2026-11-23「封存題答案鍵按照新手冊改」；`docs/manual-update-2026-11-22.md` 第 4 節、§2.1；`docs/manual-update-2026-11-22-sealed-impact.md`。

## 已改

| 檔案 | 題號 | 類別 | 對應清單 |
|---|---|---|---|
| `/data/mvp10-sealed/mvp10_holdout.jsonl` | q10h14-021 | 頁碼 | lc1-ss 重新分頁（§2.1） |
| `/data/mvp10-sealed/mvp10_holdout.jsonl` | q10h14-023 | 頁碼 | lc1-ss 重新分頁（§2.1） |
| `/data/mvp10-sealed/mvp10_holdout.jsonl` | q10h16-055 | 值 | dev-ss CTRL+ 控制電源 |
| `/data/mvp10-sealed/mvp10_holdout.jsonl` | q10h16-072 | 值（notes 欄） | lc1-ss 小節編號 |
| `/data/mvp10-sealed/mvp10_holdout.jsonl` | q10h16-075 | 頁碼 | lc1-com 頁數／重新分頁 |
| `/data/mvp10-sealed/mvp10_holdout.jsonl` | q10h17-071 | 頁碼 | lc1-com 頁數／重新分頁 |
| `/data/flow1-sealed/scenario/questions.jsonl` | f1s-b-015 | 頁碼 | lc1-ss 重新分頁（§2.1） |
| `/data/flow1-sealed/scenario/questions.jsonl` | f1s-b-016 | 頁碼 | lc1-ss 重新分頁（§2.1） |
| `/data/flow1-sealed/scenario/b/questions.jsonl` | f1s-b-015 | 頁碼 | lc1-ss 重新分頁（§2.1） |
| `/data/flow1-sealed/scenario/b/questions.jsonl` | f1s-b-016 | 頁碼 | lc1-ss 重新分頁（§2.1） |
| `/data/hw1-sealed/hw1_holdout.jsonl` | q6h3-002 | 值 | bvp-ss-en 數位輸入外部電源 |
| `/data/hw1-sealed/hw1_holdout.jsonl` | q6h3-015 | 頁碼 | lc1-com 頁數／重新分頁 |
| `/data/hw1-sealed/hw1_holdout.jsonl` | q6h3-032 | 頁碼 | lc1-ss 重新分頁（§2.1） |
| `/data/ph10-sealed/ph10_holdout.jsonl` | q6h3-002 | 值 | bvp-ss-en 數位輸入外部電源 |
| `/data/ph10-sealed/ph10_holdout.jsonl` | q6h3-015 | 頁碼 | lc1-com 頁數／重新分頁 |
| `/data/ph10-sealed/ph10_holdout.jsonl` | q6h3-032 | 頁碼 | lc1-ss 重新分頁（§2.1） |

`/data/flow1-sealed/scenario/a/questions.jsonl`：0 題。

## 影響清單有列、但未改

| 檔案 | 題號 | 類別 | 對應清單 |
|---|---|---|---|
| `/data/mvp10-sealed/mvp10_holdout.jsonl` | q10h14-056 | 不改（該頁仍印舊值） | dev-ss CTRL+ 控制電源 |
| `/data/hw1-sealed/hw1_holdout.jsonl` | q3h2-011 | 不改（該頁仍印舊值） | dev-ss CTRL+ 控制電源 |
| `/data/hw1-sealed/hw1_holdout.jsonl` | q6h4-015 | 不改（該頁仍印舊值） | dev-ss 電源電壓 |
| `/data/ph10-sealed/ph10_holdout.jsonl` | q3h2-011 | 不改（該頁仍印舊值） | dev-ss CTRL+ 控制電源 |
| `/data/ph10-sealed/ph10_holdout.jsonl` | q6h4-015 | 不改（該頁仍印舊值） | dev-ss 電源電壓 |

## 依修正清單對齊

依據：操作員 2026-11-23（新版印錯、舊資料可清楚說明正確值者，語料改成正確值）；`docs/manual-fixes-2026-11-23.json`。比對條件：答案鍵依賴的舊值等於某筆 fix 的 printed，且 doc_id、頁碼相符。

| 檔案 | 題號 | 對應 fix no | 處理 |
|---|---|---|---|
| `/data/mvp10-sealed/mvp10_holdout.jsonl` | q10h14-056 | 無 | 不改 |
| `/data/hw1-sealed/hw1_holdout.jsonl` | q3h2-011 | 無 | 不改 |
| `/data/hw1-sealed/hw1_holdout.jsonl` | q6h4-015 | 無 | 不改 |
| `/data/ph10-sealed/ph10_holdout.jsonl` | q3h2-011 | 無 | 不改 |
| `/data/ph10-sealed/ph10_holdout.jsonl` | q6h4-015 | 無 | 不改 |

封存檔未改動；hw1、ph10 兩檔仍逐位元組相同。
