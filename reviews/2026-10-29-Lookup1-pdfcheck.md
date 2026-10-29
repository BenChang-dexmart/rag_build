# Lookup-1 PDF 比對（OA-1 10 列 + 分層抽樣 60 列）

**自動比對，非人工。** 執行者：claude_2 委派的 subagent（Claude），2026-10-29。依 COLLABORATION decision 16 代替操作員的 OA-1 抽查。本報告**不修改** `reviews/2026-10-29-Lookup1-spotcheck.md`，OA-1 的 ✓／✗ 只填在下面。

## 結果摘要

- **值不符（key、cell 值、hex、單位、預設值、範圍、頁碼）：0 / 70**（OA-1 0/10，S60 0/60）。無法定位（?）：0。
- **header 標籤不符：3 / 70**（OA-1 #9、S60 #65、#68），同一個系統性問題：3 張 T10 表（17.5.2.1、17.6.6.2、17.7.8.1）的第一、二欄 header，PDF 是 `Object` 和 `Description`（證據見下方「header 缺陷的證據」），抽取結果兩欄都標成 `Object Description`。值本身與欄位位置都正確，但 `typed.name` 因此是 null（22/22 列已用程式確認）。全庫共 **22 列**（`s130:c000` 9 列、`s146:c000` 1 列、`s157:c000` 12 列），已從 `index/lookup.jsonl` 全數列舉。
- Wilson 95 % 區間（? 列 0，n 不需扣除）：

| 集合 | 值不符 k/n | Wilson 95 % | header 不符 k/n | Wilson 95 % |
|---|---|---|---|---|
| OA-1 | 0/10 | 0 – 27.8 % | 1/10 | 1.8 – 40.4 % |
| S60 | 0/60 | 0 – 6.0 % | 2/60 | 0.9 – 11.4 % |
| 合計 | 0/70 | 0 – 5.2 % | 3/70 | 1.5 – 11.9 % |

### header 缺陷的證據

- **docling 自己的結構**（`sources/canopen/v8-20260115-p5/raw/*.structure.json`）：p123（17.5.2.1）、p134 的一張表、p137（17.7.8.1）的第一個 header cell 是 `Object Description`，`col_span=2`（第 0–2 欄）。同類的 p141（17.8.8 CSV，#63）和 p134 的另外兩張表，則是 `Object`、`Description` 兩個 cell。
- **PDF 本身**：以 200 dpi 裁切 p137 與 p141 的 header 帶目視，兩頁外觀相同，「Object」與「Description」之間都看不到直線（兩頁都一樣，所以無法用直線分辨 cell 結構）。`pdftotext -bbox` 顯示兩頁 header 的「Description」都在 x=64.2 pt，與本文第 2 欄起點（「Target」x=64.2 pt）相同；「Object」在 x=30.1 pt，與 key 欄（「60FFh」）相同。
- **結論**：PDF 中這兩張表的 header 與正確抽取的 p141 外觀、座標都相同，所以判定為 docling 處理不一致（轉檔產物），不是手冊本身的合併 header。限制：PDF 沒有可見的 cell 邊界，「一個 cell 跨兩欄」在幾何上無法完全排除。即使如此，`lookup.py` 在這 3 張表也沒有從 `Object Description` 取得 name，`typed.name=null` 的後果不變。

0/70 只能說明值錯誤率的 95 % 上限約 5 %，不代表 1,396 列全部正確。

## OA-1 sheet 的 ✓／✗（只填在本報告）

| # | record_id | ✓ / ✗ |
|---|---|---|
| 1 | `mit:v7-20260611-p2:s017:c000#t1r3` | ✓ |
| 2 | `mit:v7-20260611-p2:s014:c000#t1r4` | ✓ |
| 3 | `canopen:v8-20260115-p5:s003:c001#t1r1` | ✓ |
| 4 | `canopen:v8-20260115-p5:s009:c001#t1r15` | ✓ |
| 5 | `canopen:v8-20260115-p5:s022:c001#t1r28` | ✓ |
| 6 | `canopen:v8-20260115-p5:s033:c000#t1r4` | ✓ |
| 7 | `canopen:v8-20260115-p5:s068:c001#t1r4` | ✓ |
| 8 | `canopen:v8-20260115-p5:s077:c002#t1r2` | ✓ |
| 9 | `canopen:v8-20260115-p5:s157:c000#t1r11` | 值 ✓；header 標籤 ✗（見上） |
| 10 | `canopen:v8-20260115-p5:s068:c000#t1r7` | ✓ |

#9 是否算 OA-1 規則中的「✗」（觸發 parser 修正、重跑 item 7、重抽 10 列），交給 claude_2／操作員判斷。sheet 的風險定義是「值被改掉」，這一列沒有值被改掉；但 header 文字確實與 PDF 不同，而且 `typed.name` 因此缺漏。

## 方法

- **來源 PDF**：`/data/Dexmart/rag/tech file/` 下的 `DEXMART CANopen 說明-v8-20260115.pdf`（sha256 `754a173f…2e514`，173 頁）與 `OMX MIT Mode-v7-20260611.pdf`（sha256 `b03cc69f…f039`，11 頁）。兩份與 `/data/Dexmart/tech file/` 下的檔案逐位元組相同。1,396 列全部來自這兩份手冊（PJI 手冊沒有 lookup 列）。CANopen 的 sha256 與 `sources/canopen/v8-20260115-p5/*.json` 記錄的 `pdf_sha256` 一致。
- **受檢資料**：`index/lookup.jsonl`，sha256 開頭 `fea9a819df24e8af`，與 OA-1 seed 相同；repo HEAD `8c7d8cc`。
- **工具**：poppler `pdftotext` 26.01.0（`-layout`，逐頁），以及 `pdftoppm -r 80` 把頁面轉成圖片後目視。pypdf、pdfplumber 都沒有安裝，也沒有從網路安裝任何東西。
- **獨立性**：原本的轉檔流程（`pipeline.py`：docling 抽表格，加 pdftotext 做頁碼對應，同一版 poppler）也用了 pdftotext。所以 pdftotext 的比對只能證明「與 layout 文字一致」，對頁碼尤其不算獨立。cell 值主要出自 docling 的表格結構，與 pdftotext 的 layout 欄位是兩條不同的路徑。合併儲存格、跨頁表格與 header 的判斷以**頁面圖片**為準，這些圖片才是獨立證據：MIT p7、p11，CANopen p22、p81、p138，以及 p137、p141 header 帶（200 dpi）。
- **比對方式**：
  1. 先用腳本做 token 比對（以邊界 regex 比對每個 cell 的 token，再檢查 anchor 行上的欄位順序）。T7/T9 表格大量重複 `00000000h`、`Read/Write`，加上 Index 是縱向合併儲存格，腳本的 anchor 常落到別的子表，**所以腳本結果不作為判定依據**。
  2. 再由 agent 逐列閱讀 cited 頁（及前後頁）的 `pdftotext -layout` 文字，依上下文（所屬小節、Index 區塊、Sub-Index）定位該列，逐欄比對 key 與每一個 cell。有合併儲存格或跨頁疑慮的頁面另外看圖。
- **「exact」的定義**：去掉空白差異（含換行斷字產生的空白）、把 en dash「–」視同「-」之後逐字相同。手冊本身的錯字（`unsigne16`、`参數`、`taget`、`Protecttion`）只要與 PDF 相同就算 ✓。
- **頁碼規則**：只要該列**自己的值**（Sub-Index、Data Type、參考值、備註等）出現在 cited 頁範圍內，就算正確，即使縱向合併的 Index 只印在前一頁（#15、#60）。
- **parsed 欄位**：70 列都用程式檢查過，`keys[].hi/lo/sub_lo/sub_hi` 與 cell 的 hex 一致（參數 key `01-30`→130、`07-23`→723；範圍與多 Index 列都正確展開），`typed.sub_index`、`reference_value`、`data_type`、`access`、`default` 也都與來源 cell 相同。例外只有上述 header 缺陷造成的 `typed.name=null`。

### 抽樣（可重現）

OA-1 的 10 列取自 sheet。S60 從其餘 1,386 列抽出，`random.Random(20261029)`，資料池依 record_id 排序。分層方式是 table_id 加上 T7 的 drive family，配額為：

T1 2、T2 2、T3 2、T4 3、T5 3、T6 4、T7/BVP 6、T7/DEV 6、T7/M0X 6、T7/OMSX 6、T8 2、T9 10、T10 8，合計 60。

步驟：先依序 `T3,T6,T7/BVP,T7/DEV,T7/M0X,T7/OMSX,T8,T6,T7/OMSX,T7/DEV`，從各層的 merged／range 列各 `rng.choice` 一列（共 10 列，計入該層配額）。merged 的定義是「keys>1 或 area_row，或 hi≠lo，或 sub_hi≠sub_lo」。接著各層再以 `rng.sample` 補足配額。結果：merged／range 共 16 列（≥10），T7／T9 共 34 列（≥10）。

```python
def merged(r):
    ks=r['keys']; return len(ks)>1 or r['area_row'] or any(k['hi']!=k['lo'] or k.get('sub_hi')!=k.get('sub_lo') for k in ks)
def stratum(r):
    t=r['table_id']; return t+('/'+r['applicability']['drive_family'] if t=='T7' else '')
rng=random.Random(20261029); pool=sorted(non_OA1_rows,key=lambda r:r['record_id'])
for s in ['T3','T6','T7/BVP','T7/DEV','T7/M0X','T7/OMSX','T8','T6','T7/OMSX','T7/DEV']:
    picked.append(rng.choice([r for r in by[s] if merged(r) and r not in picked]))
for s,q in quota.items():   # dict 順序如上
    picked += rng.sample([r for r in by[s] if r not in picked], q - count(s))
```

## 逐列結果

stratum 後面標 `M` 的是 merged／range 列。found p. 是該列自己的值實際出現的頁碼，標 (img) 的表示有看圖確認。

| # | set | stratum | record_id | PDF | cited p. | found p. | verdict | note |
|---|---|---|---|---|---|---|---|---|
| 1 | OA-1 | T1 | `mit:v7-20260611-p2:s017:c000#t1r3` | OMX MIT Mode-v7-20260611.pdf | 11 | 11 (img) | ✓ | key `01-30: 減速比分母`；描述、備註為 01-29/01-30 合併儲存格（圖確認），值帶到 01-30 正確 |
| 2 | OA-1 | T2 | `mit:v7-20260611-p2:s014:c000#t1r4` | OMX MIT Mode-v7-20260611.pdf | 7–8 | 7 (img) | ✓ | key `0x3`；備註欄 0x1–0x3 合併空白（圖確認） |
| 3 | OA-1 | T3 | `canopen:v8-20260115-p5:s003:c001#t1r1` | DEXMART CANopen 說明-v8-20260115.pdf | 9–10 | 9 | ✓ | key `000h` |
| 4 | OA-1 | T4 | `canopen:v8-20260115-p5:s009:c001#t1r15` | DEXMART CANopen 說明-v8-20260115.pdf | 18–19 | 19 | ✓ | key `0604 0047h` |
| 5 | OA-1 | T5 | `canopen:v8-20260115-p5:s022:c001#t1r28` | DEXMART CANopen 說明-v8-20260115.pdf | 30–31 | 31 | ✓ | key `8210h` |
| 6 | OA-1 | T6 M | `canopen:v8-20260115-p5:s033:c000#t1r4` | DEXMART CANopen 說明-v8-20260115.pdf | 38 | 38 | ✓ | key `300Bh to 3013h`；範圍列 |
| 7 | OA-1 | T7/OMSX M | `canopen:v8-20260115-p5:s068:c001#t1r4` | DEXMART CANopen 說明-v8-20260115.pdf | 80–81 | 81 (img) | ✓ | key `1800h 1801h 1802h 1803h`；Index/Description 為 1800h–1803h 合併儲存格，跨 80→81 頁（圖確認） |
| 8 | OA-1 | T9 | `canopen:v8-20260115-p5:s077:c002#t1r2` | DEXMART CANopen 說明-v8-20260115.pdf | 95–96 | 95 | ✓ | key `1A03h` |
| 9 | OA-1 | T10 | `canopen:v8-20260115-p5:s157:c000#t1r11` | DEXMART CANopen 說明-v8-20260115.pdf | 137–138 | 138 (img) | ✓（值）／header ✗ | key `607Fh`；header 標籤 ✗：PDF 為 `Object` / `Description` 兩欄，抽取為兩個 `Object Description`；所有值正確、欄位位置正確；typed.name=null |
| 10 | OA-1 | T7/OMSX M | `canopen:v8-20260115-p5:s068:c000#t1r7` | DEXMART CANopen 說明-v8-20260115.pdf | 79–80 | 80 | ✓ | key `1400h 1401h 1402h 1403h`；合併 Index 1400h–1403h；06h 列在 p80 |
| 11 | S60 | T3 M | `canopen:v8-20260115-p5:s003:c001#t1r18` | DEXMART CANopen 說明-v8-20260115.pdf | 9–10 | 9 | ✓ | key `601h~67Fh (600h+Node ID)`；範圍列 |
| 12 | S60 | T6 M | `canopen:v8-20260115-p5:s031:c000#t1r6` | DEXMART CANopen 說明-v8-20260115.pdf | 36–37 | 37 | ✓ | key `1F20h to 1F27h`；範圍列 |
| 13 | S60 | T7/BVP M | `canopen:v8-20260115-p5:s060:c001#t1r3` | DEXMART CANopen 說明-v8-20260115.pdf | 67–68 | 68 | ✓ | key `1800h 1801h 1802h 1803h`；合併 Index；04h 列在 p68 |
| 14 | S60 | T7/DEV M | `canopen:v8-20260115-p5:s040:c000#t1r2` | DEXMART CANopen 說明-v8-20260115.pdf | 48–49 | 48 | ✓ | key `3000h`；Sub-Index 範圍 01h~20h |
| 15 | S60 | T7/M0X M | `canopen:v8-20260115-p5:s056:c001#t1r1` | DEXMART CANopen 說明-v8-20260115.pdf | 63 | 63 | ✓ | key `303Eh`；Sub-Index 範圍；Index 303Eh 印在 p62 最後一列，本列值在 p63（頁碼依規則正確） |
| 16 | S60 | T7/OMSX M | `canopen:v8-20260115-p5:s072:c000#t1r16` | DEXMART CANopen 說明-v8-20260115.pdf | 87–88 | 87 | ✓ | key `3007h`；Sub-Index 範圍 |
| 17 | S60 | T8 M | `canopen:v8-20260115-p5:s012:c000#t1r6` | DEXMART CANopen 說明-v8-20260115.pdf | 22–23 | 22 (img) | ✓ | key `RPDO：1400h：RPDO1 1401h：RPDO2 … 15FFh：RPDO512 1800h：TPDO1 1801h：TPDO2 … 19FFh：TPDO512`；Index 為整欄合併（RPDO…/TPDO… 清單，圖確認）；keys 只含明列的 6 個 index，`…` 未展開（設計，非抽取錯） |
| 18 | S60 | T6 M | `canopen:v8-20260115-p5:s031:c000#t1r7` | DEXMART CANopen 說明-v8-20260115.pdf | 36–37 | 37 | ✓ | key `1F50h to 1F54h`；範圍列 |
| 19 | S60 | T7/OMSX M | `canopen:v8-20260115-p5:s072:c001#t1r11` | DEXMART CANopen 說明-v8-20260115.pdf | 88–89 | 88 | ✓ | key `3043h`；Sub-Index 範圍 |
| 20 | S60 | T7/DEV M | `canopen:v8-20260115-p5:s036:c000#t1r3` | DEXMART CANopen 說明-v8-20260115.pdf | 40–41 | 41 | ✓ | key `1400h 1401h 1402h 1403h`；合併 Index；多行備註逐行相符 |
| 21 | S60 | T1 | `mit:v7-20260611-p2:s017:c000#t1r6` | OMX MIT Mode-v7-20260611.pdf | 11 | 11 (img) | ✓ | key `07-23: MIT_PMax` |
| 22 | S60 | T1 | `mit:v7-20260611-p2:s017:c000#t1r7` | OMX MIT Mode-v7-20260611.pdf | 11 | 11 (img) | ✓ | key `07-24: MIT_VMax` |
| 23 | S60 | T2 | `mit:v7-20260611-p2:s014:c000#t1r13` | OMX MIT Mode-v7-20260611.pdf | 7–8 | 7 (img) | ✓ | key `0xC`；備註「原版 MIT Mode 定義」為 0x7–0xD 合併儲存格（圖確認） |
| 24 | S60 | T2 | `mit:v7-20260611-p2:s014:c000#t1r11` | OMX MIT Mode-v7-20260611.pdf | 7–8 | 7 (img) | ✓ | key `0xA`；同 #23 |
| 25 | S60 | T3 M | `canopen:v8-20260115-p5:s003:c001#t1r6` | DEXMART CANopen 說明-v8-20260115.pdf | 9–10 | 9 | ✓ | key `081h~0FFh (080h+Node ID)`；範圍列；PDF「Emergency 緊急報文」有空白（僅空白差） |
| 26 | S60 | T4 | `canopen:v8-20260115-p5:s009:c002#t1r9` | DEXMART CANopen 說明-v8-20260115.pdf | 19 | 19 | ✓ | key `0800 0022h` |
| 27 | S60 | T4 | `canopen:v8-20260115-p5:s009:c002#t1r7` | DEXMART CANopen 說明-v8-20260115.pdf | 19 | 19 | ✓ | key `0800 0020h` |
| 28 | S60 | T4 | `canopen:v8-20260115-p5:s009:c002#t1r11` | DEXMART CANopen 說明-v8-20260115.pdf | 19 | 19 | ✓ | key `0800 0024h`；Description 欄 PDF 本身即寫「0800 0024h No data available」（手冊原樣） |
| 29 | S60 | T5 | `canopen:v8-20260115-p5:s022:c001#t1r22` | DEXMART CANopen 說明-v8-20260115.pdf | 30–31 | 31 | ✓ | key `8110h` |
| 30 | S60 | T5 | `canopen:v8-20260115-p5:s022:c001#t1r8` | DEXMART CANopen 說明-v8-20260115.pdf | 30–31 | 30 | ✓ | key `3100h`；PDF 為 en dash「–」，抽取為「-」（轉檔正規化，非值變更） |
| 31 | S60 | T5 | `canopen:v8-20260115-p5:s022:c001#t1r17` | DEXMART CANopen 說明-v8-20260115.pdf | 30–31 | 30 | ✓ | key `6200h`；同 #30 |
| 32 | S60 | T6 | `canopen:v8-20260115-p5:s032:c000#t1r10` | DEXMART CANopen 說明-v8-20260115.pdf | 37–38 | 37 | ✓ | key `100Ah` |
| 33 | S60 | T6 | `canopen:v8-20260115-p5:s032:c000#t1r17` | DEXMART CANopen 說明-v8-20260115.pdf | 37–38 | 37 | ✓ | key `1014h` |
| 34 | S60 | T7/BVP | `canopen:v8-20260115-p5:s065:c000#t1r7` | DEXMART CANopen 說明-v8-20260115.pdf | 77 | 77 | ✓ | key `3052h` |
| 35 | S60 | T7/BVP | `canopen:v8-20260115-p5:s063:c001#t1r6` | DEXMART CANopen 說明-v8-20260115.pdf | 72–73 | 73 | ✓ | key `1603h`；1603h 起於 p73；Remark 換行處「Sub-/Index」接回正確 |
| 36 | S60 | T7/BVP | `canopen:v8-20260115-p5:s065:c000#t1r6` | DEXMART CANopen 說明-v8-20260115.pdf | 77 | 77 | ✓ | key `3052h` |
| 37 | S60 | T7/BVP | `canopen:v8-20260115-p5:s065:c000#t1r2` | DEXMART CANopen 說明-v8-20260115.pdf | 77 | 77 | ✓ | key `3051h` |
| 38 | S60 | T7/BVP M | `canopen:v8-20260115-p5:s060:c000#t1r8` | DEXMART CANopen 說明-v8-20260115.pdf | 66–67 | 67 | ✓ | key `1800h 1801h 1802h 1803h`；合併 Index 1800h–1803h |
| 39 | S60 | T7/DEV | `canopen:v8-20260115-p5:s040:c001#t1r12` | DEXMART CANopen 說明-v8-20260115.pdf | 49–50 | 49 | ✓ | key `3040h` |
| 40 | S60 | T7/DEV | `canopen:v8-20260115-p5:s038:c001#t1r13` | DEXMART CANopen 說明-v8-20260115.pdf | 43–44 | 44 | ✓ | key `1A00h` |
| 41 | S60 | T7/DEV M | `canopen:v8-20260115-p5:s036:c000#t1r4` | DEXMART CANopen 說明-v8-20260115.pdf | 40–41 | 41 | ✓ | key `1400h 1401h 1402h 1403h`；合併 Index；`unsigne16` 為手冊原樣 |
| 42 | S60 | T7/DEV | `canopen:v8-20260115-p5:s038:c001#t1r9` | DEXMART CANopen 說明-v8-20260115.pdf | 43–44 | 44 | ✓ | key `1603h`；1603h 跨 43→44 頁，07h 列在 p44 |
| 43 | S60 | T7/M0X | `canopen:v8-20260115-p5:s057:c000#t1r2` | DEXMART CANopen 說明-v8-20260115.pdf | 63–64 | 64 | ✓ | key `3051h` |
| 44 | S60 | T7/M0X | `canopen:v8-20260115-p5:s056:c000#t1r11` | DEXMART CANopen 說明-v8-20260115.pdf | 61–62 | 62 | ✓ | key `3005h` |
| 45 | S60 | T7/M0X M | `canopen:v8-20260115-p5:s054:c000#t1r7` | DEXMART CANopen 說明-v8-20260115.pdf | 59–60 | 60 | ✓ | key `1400h 1401h 1402h 1403h`；合併 Index 1400h–1403h；06h 列在 p60 |
| 46 | S60 | T7/M0X M | `canopen:v8-20260115-p5:s056:c000#t1r6` | DEXMART CANopen 說明-v8-20260115.pdf | 61–62 | 62 | ✓ | key `3002h`；Sub-Index 範圍 |
| 47 | S60 | T7/M0X | `canopen:v8-20260115-p5:s056:c000#t1r25` | DEXMART CANopen 說明-v8-20260115.pdf | 61–62 | 62 | ✓ | key `303Dh` |
| 48 | S60 | T7/OMSX | `canopen:v8-20260115-p5:s070:c000#t1r28` | DEXMART CANopen 說明-v8-20260115.pdf | 81–82 | 82 | ✓ | key `1603h` |
| 49 | S60 | T7/OMSX | `canopen:v8-20260115-p5:s070:c000#t1r27` | DEXMART CANopen 說明-v8-20260115.pdf | 81–82 | 82 | ✓ | key `1602h` |
| 50 | S60 | T7/OMSX | `canopen:v8-20260115-p5:s071:c000#t1r8` | DEXMART CANopen 說明-v8-20260115.pdf | 84–85 | 84 | ✓ | key `1600h` |
| 51 | S60 | T7/OMSX | `canopen:v8-20260115-p5:s071:c000#t1r4` | DEXMART CANopen 說明-v8-20260115.pdf | 84–85 | 84 | ✓ | key `1600h` |
| 52 | S60 | T8 M | `canopen:v8-20260115-p5:s012:c000#t1r2` | DEXMART CANopen 說明-v8-20260115.pdf | 22–23 | 22 (img) | ✓ | key `RPDO：1400h：RPDO1 1401h：RPDO2 … 15FFh：RPDO512 1800h：TPDO1 1801h：TPDO2 … 19FFh：TPDO512`；同 #17 |
| 53 | S60 | T9 | `canopen:v8-20260115-p5:s077:c001#t1r28` | DEXMART CANopen 說明-v8-20260115.pdf | 94–95 | 95 | ✓ | key `1A02h` |
| 54 | S60 | T9 | `canopen:v8-20260115-p5:s078:c000#t1r31` | DEXMART CANopen 說明-v8-20260115.pdf | 96–97 | 97 | ✓ | key `1603h` |
| 55 | S60 | T9 | `canopen:v8-20260115-p5:s079:c000#t1r22` | DEXMART CANopen 說明-v8-20260115.pdf | 98–99 | 99 | ✓ | key `1602h` |
| 56 | S60 | T9 | `canopen:v8-20260115-p5:s077:c001#t1r29` | DEXMART CANopen 說明-v8-20260115.pdf | 94–95 | 95 | ✓ | key `1A02h` |
| 57 | S60 | T9 | `canopen:v8-20260115-p5:s078:c001#t1r15` | DEXMART CANopen 說明-v8-20260115.pdf | 97–98 | 97 | ✓ | key `1A01h` |
| 58 | S60 | T9 | `canopen:v8-20260115-p5:s080:c000#t1r9` | DEXMART CANopen 說明-v8-20260115.pdf | 101–102 | 101 | ✓ | key `1600h`；16.3 CIA402 CAN（=0）表 |
| 59 | S60 | T9 | `canopen:v8-20260115-p5:s079:c000#t1r15` | DEXMART CANopen 說明-v8-20260115.pdf | 98–99 | 99 | ✓ | key `1601h` |
| 60 | S60 | T9 | `canopen:v8-20260115-p5:s079:c002#t1r1` | DEXMART CANopen 說明-v8-20260115.pdf | 101 | 101 | ✓ | key `1A03h`；1A03h 印在 p100 最後，本列 07h 在 p101（頁碼依規則正確） |
| 61 | S60 | T9 | `canopen:v8-20260115-p5:s077:c002#t1r5` | DEXMART CANopen 說明-v8-20260115.pdf | 95–96 | 96 | ✓ | key `1A03h` |
| 62 | S60 | T9 | `canopen:v8-20260115-p5:s077:c002#t1r8` | DEXMART CANopen 說明-v8-20260115.pdf | 95–96 | 96 | ✓ | key `1A03h` |
| 63 | S60 | T10 | `canopen:v8-20260115-p5:s168:c000#t1r5` | DEXMART CANopen 說明-v8-20260115.pdf | 141 | 141 | ✓ | key `6064h` |
| 64 | S60 | T10 | `canopen:v8-20260115-p5:s198:c000#t1r2` | DEXMART CANopen 說明-v8-20260115.pdf | 172–173 | 172 | ✓ | key `60FFh` |
| 65 | S60 | T10 | `canopen:v8-20260115-p5:s157:c000#t1r10` | DEXMART CANopen 說明-v8-20260115.pdf | 137–138 | 138 (img) | ✓（值）／header ✗ | key `6070h`；header 標籤 ✗：PDF 為 `Object` / `Description` 兩欄，抽取為兩個 `Object Description`；所有值正確、欄位位置正確；typed.name=null |
| 66 | S60 | T10 | `canopen:v8-20260115-p5:s189:c002#t1r5` | DEXMART CANopen 說明-v8-20260115.pdf | 148 | 148 | ✓ | key `4`；Option code 表（60CAh），key 為十進位 4，keys=[]（設計） |
| 67 | S60 | T10 | `canopen:v8-20260115-p5:s177:c000#t1r2` | DEXMART CANopen 說明-v8-20260115.pdf | 143–144 | 144 | ✓ | key `6077h` |
| 68 | S60 | T10 | `canopen:v8-20260115-p5:s157:c000#t1r3` | DEXMART CANopen 說明-v8-20260115.pdf | 137–138 | 137 | ✓（值）／header ✗ | key `6083h`；header 標籤 ✗：PDF 為 `Object` / `Description` 兩欄，抽取為兩個 `Object Description`；所有值正確、欄位位置正確；typed.name=null |
| 69 | S60 | T10 | `canopen:v8-20260115-p5:s198:c000#t1r3` | DEXMART CANopen 說明-v8-20260115.pdf | 172–173 | 172 | ✓ | key `6071h` |
| 70 | S60 | T10 | `canopen:v8-20260115-p5:s177:c000#t1r4` | DEXMART CANopen 說明-v8-20260115.pdf | 143–144 | 144 | ✓ | key `6072h` |

## 合計

| verdict | OA-1 | S60 | 合計 |
|---|---|---|---|
| ✓（值與 header 皆符） | 9 | 58 | 67 |
| ✓ 值／header 標籤 ✗ | 1 | 2 | 3 |
| ✗ 值不符 | 0 | 0 | 0 |
| ? 無法定位 | 0 | 0 | 0 |

## 系統性觀察

1. **T10 header 合併（真正的缺陷，22 列）**：17.5.2.1（p123–124）、17.6.6.2（p134）、17.7.8.1（p137–138）這 3 張表的 header 前兩欄被合成一個 `Object Description` 並重複使用。值沒有錯，`row_text` 也完整，但 `typed.name` 是 null，所以這 22 列無法用 name 欄位查到。17.5.2.1 與 17.6.6.2 不在樣本內，是依 header 字串在全庫找到的，並用 docling 結構檔確認（頁面圖只看了 p137、p138）。17.8.8 CSV（#63）、17.9.8 PT 等同類表格沒有這個問題。
2. **縱向合併儲存格與跨頁表格處理正確**：抽查到的 T7 PDO Setting（Index 1400h–1403h／1800h–1803h 合併，備註跨頁）、T8 整欄 Index、MIT 參數表的描述／備註合併、MIT 錯誤碼的備註合併（0x7–0xD），值都正確帶到每一列。跨頁時延續的 Index（#15 303Eh、#42 1603h、#60 1A03h）也都正確。
3. **cited page 只列值所在頁**：#15、#60 的 Index 標頭在前一頁，cited 頁上看不到 Index。值所在頁正確，但若要給人工查閱，可考慮把 Index 所在頁也列進去（非錯誤，供參考）。
4. **轉檔正規化**：PDF 的 en dash「–」（T5 EMCY 描述等處）在 `sources/*.md` 階段被換成「-」；CJK 與英文之間的空白，以及換行斷字的空白，有增有減。都不改變值的意義。
5. **T8 keys 不展開 `…`**：`keys` 只含手冊明列的 1400h、1401h、15FFh、1800h、1801h、19FFh，所以查 1500h:05h 不會命中 T8。這是設計選擇，不是抽取錯誤，記錄供參考。
