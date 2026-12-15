# 二讀紀錄（dev_noprod，2026-12-15）

方法：對 corpus_v3/src/*.md 全文 grep（含 0x、大小寫、09-17／09_17／P0917 變體，canopen／cia402 視為涵蓋多系列），再用 pdftotext -layout 對 /data/Dexmart/rag/驅動器手冊 的原始 PDF 全部重 grep 並比對列內容。

## 修正
- np-020（原 register 0800h，EV）：不合格於(1)。canopen-en/zh 與 DEXMART CANopen PDF 多處印 "Modbus Address 0x0800"（3008h 子索引 01h 對映 08-01），0800h 非單一系列；且 EV 其餘唯一 id 都已被其他題用掉。改為 BVP 參數 02-27（Throttle mid output，bvp-com-en p22，只有 BVP 手冊印）。
- np-011（原 register 4A16h，DEV）：原始 PDF（DEV-通訊手冊 與 DEV-COM-EN）把該列印成「4A616h」（原文筆誤），src 無註記地改成 4A16h，所以「手冊原文印 4A16h」不成立，違反(2)。改為 4A0Eh（A1X 輸入電壓，dev-com-zh p18；PDF 與 src 一致，只有 DEV 印）。
- 兩處皆改在 build_dev_noprod.py（保留 seed 與其餘 28 題不變），已重跑，check_noprod.py 通過（FAILS 0）。

## 逐題
| id | 結果 | 說明 |
|---|---|---|
| np-001 3314h | OK | 只有 dev-com-zh/en；PDF p19 同列；答案逐字 |
| np-002 3311h | OK | 同上 |
| np-003 3316h | OK | 同上 |
| np-004 08-32 | OK（註） | 只有 dev-um-zh/en 印；canopen 只有通用 08-XX 對映，註於 notes；預設 0 逐字 |
| np-005 03-32 | OK | 只有 bvp-com-zh（PDF 同）；預設 100 逐字 |
| np-006 4A06h | OK | 只有 dev-com；PDF 同 |
| np-007 4A0Ch | OK | 同上 |
| np-008 4A18h | OK | 同上 |
| np-009 4A0Dh | OK | 同上 |
| np-010 031Eh | OK | 只有 dev 手冊四份；列為 03-31，預設 600 逐字 |
| np-011 | 已替換 | 見上，新 4A0Eh OK |
| np-012 4A0Ah | OK | 只有 dev-com |
| np-013 031Ch | OK | 只有 dev 手冊；03-29 預設 3000 逐字（多列範圍，標準答案取預設） |
| np-014 4A0Bh | OK | 只有 dev-com |
| np-015 08-03 | OK（註） | 只有 ev-com-en/ev-um；canopen 通用 08-XX |
| np-016 080Ah | OK | 只有 ev；08-11 預設 1 逐字 |
| np-017 0806h | OK | 只有 ev；PDF 同 |
| np-018 08-02 | OK（註） | 只有 ev；canopen 通用 08-XX |
| np-019 440Eh | OK | 只有 ev-com-en（canopen 僅 0x4400，不同值）；PDF 同 |
| np-020 | 已替換 | 見上，新 02-27 OK（只有 BVP 手冊，PDF 同；預設 500 逐字） |
| np-021 06-10 | OK | BVP Input X10(XH2) / DEV X9(STO2) / EV Y2 output，確實不同 |
| np-022 09-15 | OK | BVP NET-X15 / DEV NET-X14 / EV RS232 COMM error |
| np-023 02-04 | OK（註） | DEV Analog ACC/DEC time min / EV Analog input range；BVP 同 DEV |
| np-024 02-10 | OK | EV Speed control method 與其餘 External command signal gain 不同 |
| np-025 06-07 | OK | 四系列名稱皆不同 |
| np-026 05-07 | OK | Encoder Alarm Detect / Torque limit stall alarm |
| np-027 02-02 | OK | Min speed / Starting output |
| np-028 09-05 | 標記 | 弱 control，見 notes「二讀」 |
| np-029 01-02 | OK | EV Motor poles 對 BVP/M1/DEV Hall sequence |
| np-030 02-08 | OK | EV Minimum deadband action 對 Min duty／Duty lower limit |

(4) 題面無系列線索：30 題皆無產品名、型號或系列專屬詞；check_noprod.py 的 leak 檢查通過。「寄存器」與「參數」用語不構成系列線索。
