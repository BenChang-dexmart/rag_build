# eval/layout — 易誤引版面題（dev set）

`dev_layout.jsonl`：30 題 fact 題。每題答案都位於容易引錯的版面：

- `cond_heading`：答案列位於條件式標題之下，例如「當參數 09-26 … = 0 時」或「(02-14 設為 1 時)」，另一條件下的同一格有不同的值。
- `hex`：答案是 hex sub-index、32-bit 打包值（例如 30461610h）或 hex 封包。
- `two_line`：答案在跨頁的續列中，或是同一格內帶條件的第二行。
- `note_line`：答案只出現在表格上方或下方的說明行（註／NOTE／*）。
- `plural`：問句用單數（bit），手冊寫複數（Bits／bits）。

出題者：獨立出題 agent，2026-11-25。只讀了 `corpus_v3/src/*.md`、`docs.json`、`product_registry.json`、來源 PDF（pdftotext），以及 `eval/table/dev_table.jsonl` 的前 3 行（只看欄位名稱）。為了解頁標記格式，另外看過 `corpus_v3/README.md` 與 `corpus_v3/canopen-zh.md.pagemap.json` 的開頭（不在原定的允許清單內，沒有用於出題）。

## 欄位

| 欄位 | 內容 |
|---|---|
| `id` | `dl-001` ~ `dl-030` |
| `question` | 客戶口吻的問句 |
| `lang` | `zh`／`en` |
| `type` | `fact` |
| `products` | registry 的產品名。CiA 402 與通用 CANopen 題沒有特定驅動器，填協定 id（`CiA402`、`CANopen`） |
| `expected` | 參考答案，需要時附上另一條件下的干擾值 |
| `gold` | `[{doc_id, page, quote}]`，同一事實在多份手冊（zh／en、cia402 與 canopen 第 17 章）各列一筆 |
| `answer_value` | 能區分正確答案與干擾值的最短值，必須逐字出現在至少一筆 gold quote 中。多個值以 ` ; ` 分隔，每一段都要逐字出現。只有答案是行為描述時才用短句（例如 LC1 的「自動釋放」） |
| `layout` | 見上 |
| `expected_gate` | `PASS` |
| `notes` | 陷阱說明（干擾值在哪裡） |

Quote 格式沿用 `dev_table`：表格儲存格去掉 `|`、`<br>` 換成空白、連續空白壓成一格、去掉 markdown `#`。

## 分布

- layout：cond_heading 7、hex 6、two_line 6、note_line 6、plural 5
- lang：zh 18、en 12
- products（題數）：DEV 7、OMX 4、BVP 3、EV 3、CiA402 3、CANopen 2、OMS2 2、RMS1 2、OMS1 1、M1 1、LC1 1、AFS 1
- 主要 gold 文件（每題第一筆）共 17 份：canopen-zh 6、canopen-en 4、omx-mit 4、bvp-com-en 2、cia402 2，dev-com-zh、dev-com-en、dev-um-zh、ev-com-en、ev-um、ev-ss-en、m1-um-zh、lc1-com、rms1-cal、rms1-ss-en、afs-ss-en、oms2-ss 各 1
- gold 總數 73（canopen-zh 17、canopen-en 17、omx-mit 7、dev-com-en 4、bvp-com-en 4、ev-um 4，其餘 1~2）
- 以 canopen／cia402 為主要來源的題目有 12 題，比原訂的 10 題多。原因是條件式標題與 32-bit 打包值幾乎只出現在 CANopen 手冊。

## 驗證（2026-11-25，結果：30/30 通過）

驗證程式放在出題者的 scratchpad（`verify_layout.py`、`lay.py`），不在 repo 內。每筆 gold 檢查以下各項：

1. `doc_id` 存在於 `corpus_v3/docs.json`。
2. 正規化後的 quote 是 `src/<doc_id>.md` 中該頁（`<!-- page N -->` 到下一個標記之間）正規化文字的子字串。在別頁出現不算。結果 73/73。
3. quote 不含語料註記（`[中英版不一致…]`、`[手冊疑似錯誤…]`、`[手冊不一致…]`、`[原印…]`）。這些註記不在 PDF 上。
4. PDF 交叉比對：對 `pdftotext -layout` 與 `pdftotext -raw` 的單頁文字去除所有空白後，再比對 quote。
   - 57 筆整句吻合。
   - 16 筆是表格儲存格被 pdftotext 重排，改以「quote 中每個長度 ≥ 3 的字詞都出現在該頁」的方式吻合。
   - 不吻合 0 筆。
5. `answer_value` 的每一段都逐字出現在該題的 gold quote 中。
6. id 連號、`type` = fact、`expected_gate` = PASS、layout 值合法、問句不重複。

反向測試：在副本植入 3 個錯誤（把 hex 值改成另一條件的值、續列頁碼改錯、answer_value 改成不存在的值），驗證程式 3 題全部報 FAIL，exit 1。

出題時注意：

- 跨頁續列的 PDF 不會重印參數 ID，ID 是語料清理時補上的。因此續列頁的 quote 只取該頁實際印出的文字，例如 m1-um-zh p10 只引 `Bit 6: STO2作動邏輯 Bit 7~ 15:保留`。
- cond_heading 題各放兩筆 gold：條件標題一筆，答案列一筆，各在自己的頁碼上。不讓單一 quote 跨越頁標記。
- 只選兩個條件下值不同的列。BVP 的 M2 列（1601h／1A01h，「Reserved for BVP」）不出題。
- 沒有出「Dexmart 驅動器 PDO 只支援 8 或 16 bits」的題目：CiA 402 章節本身就 map 了 32-bit 物件（例如 607A0020h），會和這條規則矛盾。
- `product_registry.json` 沒有 `OMSX` 別名，所以 OMSX 題的問句寫 OMS1／OMS2，`products` 也填這兩個名稱。

## 檔案雜湊

```
sha256(dev_layout.jsonl) = 5e639e2c637aafb8bea09837186f54ba6da5d470a38eaf45ec65bb1e7634d779
```

未 commit。

## 第二讀 2026-11-25

第二讀者（獨立於出題者；只讀 `corpus_v3/src/*.md`、`docs.json`、`product_registry.json`、來源 PDF 與本 README）。

- 結果：30 題全部維持原樣，沒有改題、沒有刪題，`dev_layout.jsonl` 的 sha256 不變。
- gold quote：73 筆重新比對，全部逐字出現在 md 的指定頁。PDF 部分，57 筆整句吻合，其餘 16 筆（表格列被 pdftotext 重排）逐字詞吻合；其中 canopen 的 PDO Mapping 列（dl-001、002、009、012、013）另用 `-layout` 看過 Sub-Index 與 mapping 值在同一列。
- `answer_value`：每一段都出現在該題 gold quote 與 PDF 該頁。
- 答案唯一性：跨產品共用的表（1005h／1014h COB-ID、1A03h 等）在 DEV、M0X、BVP、OMSX 各章值相同，題目又有指名產品，沒有衝突。
- 留原樣、但出題時要留意的疑慮：
  - dl-012：「Basic Joint Control（Modes of Operation = -1）」章節的 RPDO1（1600h）sub-index 03h 是 60710010h（target torque），與題目要的 CAN PDO Mapping（canopen 第 16.3 節，607A0020h）不同。這段不只在 `cia402`（p54–55，EtherCAT 版手冊），也在 gold 所在的 `canopen-zh` p172 與 `canopen-en` p168，所以同一份 gold 手冊裡有兩張 RPDO1 表、sub 03h 值不同。題目明寫「over CAN」且問預設 mapping，16.3 有標示 CAN，故 gold 不變；若要收緊題目，可加註「09-26 = 0」或排除 Basic Joint Control。檢索可能撈到上述章節而答成 60710010h。
  - dl-029：問句有「position range」，手冊只寫 `Position (signed 32 bits max)`，沒有數值範圍；expected 只答「signed 32 bits」，題意可接受，但不是範圍題。
  - dl-008：問句問 object、sub-index、長度三項，`answer_value` 只放 `08h`（區分干擾項）；完整答案在 expected。
