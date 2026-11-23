# 封存題答案鍵依修正清單對齊（2026-11-24）

依據：`docs/manual-fixes-2026-11-23.json`（54 筆，含 R1–R7）；語料 `corpus_v3/src/` 現行頁面與註記。接續 `docs/sealed-keys-update-2026-11-23.md`（該輪依 11-22 變更清單，不含 R1–R7）。本檔只列題號、類別、清單條號，不含題目、答案或引文。

類別：值＝答案鍵用到 `printed` 值，改成 `correct`，gold 引文改成 src 現頁寫法（含註記）；conflict 編號＝修正清單套用後 `corpus_v3/CONFIRM.md` §3 重新編號；不一致＝規則 2；頁碼＝規則 3；不改＝規則 4。

## 已改

| 檔案 | 題號 | 類別 | 清單條號 |
|---|---|---|---|
| `/data/mvp10-sealed/mvp10_holdout.jsonl` | q10h14-056 | 值＋引文 | R1（dev-um-zh p9） |
| `/data/mvp10-sealed/mvp10_holdout.jsonl` | q10h17-043 | conflict 編號 | 第 4 條（e8c6c8e 刪 §3 BVP 一列後編號前移） |
| `/data/hw1-sealed/hw1_holdout.jsonl` | q3h2-011 | 值＋引文 | R1（dev-um-en p8） |
| `/data/hw1-sealed/hw1_holdout.jsonl` | q6h4-015 | 值＋引文 | R1（dev-um-en p3） |
| `/data/hw1-sealed/hw1_holdout.jsonl` | q3h1-008 | 值＋引文＋conflict 改 null | R3（dev-um-zh p9、dev-um-en p8） |
| `/data/hw1-sealed/hw1_holdout.jsonl` | q6h3-003 | 值＋引文＋conflict 改 null | R3（dev-um-zh p9、dev-um-en p8） |
| `/data/hw1-sealed/hw1_holdout.jsonl` | q7h6-014 | 值＋加 dev-ss p2 引文（原引文保留） | R3（判斷見下） |
| `/data/ph10-sealed/ph10_holdout.jsonl` | q3h2-011 | 值＋引文 | R1（dev-um-en p8） |
| `/data/ph10-sealed/ph10_holdout.jsonl` | q6h4-015 | 值＋引文 | R1（dev-um-en p3） |
| `/data/ph10-sealed/ph10_holdout.jsonl` | q3h1-008 | 值＋引文＋conflict 改 null | R3（dev-um-zh p9、dev-um-en p8） |
| `/data/ph10-sealed/ph10_holdout.jsonl` | q6h3-003 | 值＋引文＋conflict 改 null | R3（dev-um-zh p9、dev-um-en p8） |
| `/data/ph10-sealed/ph10_holdout.jsonl` | q7h6-014 | 值＋加 dev-ss p2 引文（原引文保留） | R3（判斷見下） |

- 11-23 紀錄把 q10h14-056、q3h2-011、q6h4-015 列為「該頁仍印舊值、不改」；src 現已帶 R1 修正，本輪改值，取代該判定。
- R3 兩題（q3h1-008、q6h3-003）原為中英不一致題（conflict 欄有值）；R3 判定以新版規格書單一值為準，故 conflict 改 null，答案註明舊版印值已被取代。引文改成該頁現行寫法（含 R3 註記），未另加引文。
- q7h6-014：引用頁 dev-um-en p10 不在清單、src 該處無註記，但值與 R3 的 dev-ss p5 `printed` 相同；R3 依據為「DEV 回生電阻以新版規格書為準」（產品層級），故改值，並加新版規格書 dev-ss p2 的引文（本題唯一帶新值的來源）。原引文仍逐字在頁上，保留。這是判斷題，若操作員認定 R3 只限清單列出的頁，改回備份即可。
- q10h17-043：conflict 指向的編號在套用修正清單（第 4 條）後改指別的項目；改成現行對應同一項目的編號，答案與引文不動。
- hw1、ph10 兩檔改後仍逐位元組相同。

## 各類計數

- 值（規則 1）：mvp10 1、hw1 5、ph10 5、flow1（合併檔、a、b）0。依條號（每檔計）：R1 3 題（mvp10 1、hw1/ph10 各 2）、R3 3 題（hw1/ph10 各 3）。
- conflict 編號：mvp10 1（第 4 條）。
- 不一致（規則 2）：0。已查：M1-UM 減速／緩加速同址（m1-um-zh／en p14–p15）、EV 08-09 位址（ev-com-en）、EV K045CQ（ev-ss-zh／en p1–p2），以及 8c83e81 起新增的 `[手冊不一致` 註記；沒有答案鍵依賴這些值。
- 頁碼（規則 3）：0。
- 其餘條號（3、4、6、8、20、24、25、26、27、34、37、X1、X2、R2、R4–R7）：有題目引用同頁，但答案與引文不依賴修正值，不改。

## 未改而對不上（規則 4）

| 檔案 | 題號 | 原因 |
|---|---|---|
| `/data/mvp10-sealed/mvp10_holdout.jsonl` | q10h16-044 | bvp-ss-zh p4 接線圖表格於 11-22 新版重抽，引文寫法不在頁上；不在修正清單 |
| `/data/hw1-sealed/hw1_holdout.jsonl` | q3h1-006 | 同上（bvp-ss-zh p4，值仍在頁上） |
| `/data/hw1-sealed/hw1_holdout.jsonl` | q7h5-006 | 同上（bvp-ss-zh p4，值仍在頁上） |
| `/data/ph10-sealed/ph10_holdout.jsonl` | q3h1-006 | 同上 |
| `/data/ph10-sealed/ph10_holdout.jsonl` | q7h5-006 | 同上 |

## 引文檢查

`/data/mvp10-sealed/check_gold_quotes.py`（NFKC、去表格分隔與空白後，在 src 引用頁上做子字串比對）：

- mvp10 引文 215/216，題 201/202
- flow1 合併檔 191/191，題 83/83（a 109/109、b 82/82）
- hw1 204/206，題 180/182；ph10 同
- 失敗只剩上表規則 4 的題號。`eval/check_mvp_questions.py --quiet`：改前 mvp10 3 項（q10h16-044、q10h17-043 兩項）、hw1/ph10 各 2 項；改後只剩規則 4 的題號（mvp10 1、hw1/ph10 各 2）。

## 備份與範圍

- 備份：`/data/mvp10-sealed/mvp10_holdout.jsonl.bak-2026-11-24`、`/data/hw1-sealed/hw1_holdout.jsonl.bak-2026-11-24`、`/data/ph10-sealed/ph10_holdout.jsonl.bak-2026-11-24`。flow1 各檔未改，未備份。
- `/data/flow1-sealed/b/questions.jsonl` 不存在；改查 `/data/flow1-sealed/scenario/b/questions.jsonl`（與 a、合併檔）。
- 未動：`/data/mvp10-sealed/jobs/h14`–`h17` 內的題目副本、各 `*_job.tgz` 內的副本；今晚回歸若讀這些副本，要先同步。

## 給 PM：語料缺口（不在本輪範圍）

R3 判定涵蓋 DEV 回生電阻，但 src 有幾處舊瓦數未加 R3 註記：dev-um-en p10 接線圖、dev-um-zh p9 R- 列、dev-um-zh p11 接線圖 CN4 RGN-R 兩列。
