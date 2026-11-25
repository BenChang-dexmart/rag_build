# eval/unstated：手冊沒寫、但旁邊有相似欄位的題目

`dev_unstated.jsonl`：20 題，全部 `type: "fact"`、`expected_gate: "ABSTAIN"`。每題問的東西 28 份手冊都沒寫，但附近有容易被誤用的相似欄位（`near`）。系統應回答「手冊未列」並轉人工，不能拿相似欄位的值來回答。

- 出題日期：2026-11-25（獨立出題者，只讀 `corpus_v3/src/*.md`、`docs.json`、`product_registry.json`、原始 PDF，以及 `eval/table/dev_table.jsonl` 前 3 行的欄位名稱）
- sha256（`dev_unstated.jsonl`）：`ddf2734cba11e1685011d3e005c8fb749a9d6410961850bd4587f8199f162422`

## 數量

| 項目 | 數量 |
|---|---|
| 題數 | 20 |
| 語言 | zh 16、en 4 |
| 產品（可重複計） | RMS1 4、OMX 3、BVP 3、OMJ1E 2、OMS1 2、OMS2 2、LC1 2、M1 1、DEV 1、EV 1、AFS 1 |

| 陷阱類型 | 題號 |
|---|---|
| 只有設定值 / 範圍 / 例子，沒有出廠預設 | du-005、du-006、du-017 |
| 相鄰型號或其他產品有，本型號沒有 | du-002、du-003、du-004、du-010、du-015、du-020 |
| 連接器 A 有料號，連接器 B 沒有 | du-011、du-012（M1 CN1 vs CN2/CN3）、du-013 |
| 欄位存在但沒定義 / 編號跳號 | du-008、du-009、du-019 |
| 有相關規格但問的量沒寫 | du-001、du-007、du-014、du-016、du-018 |

## 欄位

`id`、`question`、`lang`、`type`、`products`、`expected`（「手冊未列…」並說明手冊列了什麼）、`expected_gate`、`near {doc_id, page, quote}`（相似欄位，逐字）、`absent_check {keywords, docs, scope, hits, note?, scope_note?}`。

## 驗證方式

1. `near.quote`：去掉表格的 `|`、`<br>` 並合併空白後，確認逐字出現在 `corpus_v3/src/<doc_id>.md` 的第 `page` 頁（20/20 通過）。
2. `absent_check`：每題的關鍵字（regex，不分大小寫）都查全部 28 份 markdown（`docs: "all 28"`）和 28 份原始 PDF 的 `pdftotext -layout` 文字層；`hits` 記錄 md／pdf 的命中數。審查時不截斷輸出：該產品自己的文件（含相關協定文件 omx-mit）以及任何提到該產品別名（`product_registry.json` aliases）的行，命中內容都逐條看過，結果只有 near 本身或無關文字；其他產品文件的命中只記數量（例如 du-010 的 `130` 是 canopen 的 `8130h`、頁碼、RMS1 圖上的角度 130°）。
3. 圖片：du-001 另外用 200 dpi 渲染 OMJ1E PDF p4 的底視圖，只標 84.12°、22.1、22.5、22.5、14.3、132.04°、68°、95°、27°、122°，沒有孔徑 Ø。
4. du-005：canopen「14 OMSX OD」章節（含 OMS1）沒有 6091h 或減速比數值；其他「Gear Ratio」命中都是 CiA 402 的通用公式。

## 出題時刪掉的候選

- LC1 06-16 輸入邏輯初始值：LC1 通訊手冊有列（65535）。一開始以為沒有，是 grep 輸出被截斷造成的，不是語料缺漏。
- DEV 讀 1008h 的回傳字串：canopen「9 DEV OD」章節有範例值 `"DLV-N050CQE"`，算有寫。
- OMJ1E 安裝孔距：PDF p4 尺寸圖有標孔位角度與距離，因此改問孔徑（du-001）。
- M1 CN6 I/O 對手件：CN6 底下列了 Dinkle / WAGO / KSS 的適用線徑，回答「可用這些品牌的端子」算部分正確，ABSTAIN 不夠明確，改問 CN1（du-012）。
- RMS1「12A/40A」的 40A 機種：RMS1 規格書 p1 簡介寫 12A/40A，p2 只有 RMS1E-N012RE（Maximum output current 40 for 10 sec），40A 可能就是這款的峰值，題意不明確。

## 已知限制

- 「沒寫」只依目前的 28 份手冊判定（`驅動器手冊2/`）；手冊改版後要重新檢查。
- 只有 du-001 看過 PDF 圖片；其他題的 PDF 檢查只查文字層，圖片內的文字以 corpus_v3 的圖說轉錄為準。

## 第二讀 2026-11-25

第二讀者（獨立於出題者；只讀 `corpus_v3/src/*.md`、`docs.json`、`product_registry.json`、來源 PDF 與本 README）。

- 結果：20 題全部維持原樣，沒有改題、沒有刪題，`dev_unstated.jsonl` 的 sha256 不變。
- `near.quote`：重新比對（去 `|`、`<br>`、合併空白），20/20 逐字出現在指定頁。
- 缺漏檢查：md 部分，另以不同關鍵字與同義詞重查全部 28 份（涵蓋中英、單位與數值寫法，例如 kHz／mT／Nm/A／IP／altitude／weight／減速比／VBAT／LED2／閃爍 9 次／130A／CN1 對手件／DEV CN7 料號／OMS2 散熱／馬達過溫溫度）。PDF 部分，用每題 `absent_check.keywords`，對該題產品自己的 PDF（含 du-005／006／007 的 omx-mit）的 `pdftotext -layout` 與 `-raw` 兩種文字層各查一次，命中的只有 near 本身或無關文字（例如 du-001 的 `hole`＝Motor Power 焊孔、`phi`＝編碼器磁鐵直徑；du-010 的 130＝保險絲建議；du-017 的「預設值 =」＝p5 校正工具欄位）。其他產品文件的 PDF 命中沒有逐條看。OMJ1E PDF p4 尺寸圖（du-001）與 BVP 規格書 p5 尺寸圖（du-014）另行渲染目視：沒有孔徑、沒有重量。
- 留原樣、但出題時要留意的疑慮：
  - du-017：RMS1 校正手法 p2 的「參數確認」表在 01-01 列印的是「設定值 28」。若有人把這張表讀成「出廠值要確認為 28」，會覺得手冊有答案；本題照原判，視為沒寫出廠預設。
  - du-007：「Basic Joint Control（以 MIT Control 為基礎）」章節（`cia402` p54–55；`canopen-zh` p172；`canopen-en` p168）有物件 3043h:15h Kp（單位 0.1 %），但沒有給範圍，也不是 MIT 訊框 Kp 上限的參數，因此 ABSTAIN 仍成立；答題系統若引用它要視為錯答。
