# BV1 人工審核單（2026-10-22）

三部分：A dev 爭議（claude_2 建議）、B holdout 爭議（另一個 agent 讀原文後的建議，claude_2 未讀）、C 隨機抽查 15 題。

回覆方式：「A 照建議、B 照建議、C 全部 ✅」，或列出不同意的題號與理由。

## A. dev 題爭議（claude_2 已看原文，附建議）

判準：該節本身寫出題目所問的答案才算（只提到主題或物件名稱不算）；問題沒指定產品時，每個候選節都算。

| 題號 | 題目 | 出入 | 建議 | 理由 |
|---|---|---|---|---|
| bv0-007 | 參數 09-26 是設定什麼的？ | 出題含 canopen s77–s80，盲驗沒列 | 拿掉 s77–s80 | 這 4 節只在標題條件「當參數 09-26 … = 0 時」提到 09-26，下面是對照表，沒有說明 09-26 的用途；s37/55/61/69/76 有說明 |
| bv0-013 | CAN ID 0x581 是哪一種報文？ | 盲驗多 canopen s5 | 加入 s5 | s5 SDO 封包表寫從站回覆 ID = 580h + Node-ID |
| bv0-018 | controlword 怎麼下才到 Operation enabled？ | 盲驗多 canopen s83 | 不加 | s83 只有狀態轉換「收到 Enable operation 命令」，沒有 controlword 位元編碼 |
| bv0-022 | OMS2 有支援 EtherCAT 嗎？ | 盲驗多 pji106 s14 | 不加 | s14 只有腳位名稱 `EtherCAT-RX_N` |
| bv0-024 | OMS1 的電源接頭是什麼？ | 盲驗多 pji78 s8 | 加入 s8 | s8 寫 XT30UD-F / XT30UPB-F |
| bv0-029 | CSP 模式加減速曲線誰算？ | 盲驗多 canopen s120、s121 | 加入兩節 | s120「軌跡產生器位於控制器端」、s121 對照表「軌跡產生 … 控制器端」 |
| bv0-032 | PJI78 瞬間最大電流？ | 盲驗多 pji78 s4 | 加入 s4 | 驅動器規格「Maximum output current 20 for 10 sec」，同值 |
| bv0-036 | 減速比是多少？（未指定產品） | 盲驗多 mit s17 | 不加 | MIT 參數 01-29/01-30 預設值「依機種不同」，不是產品規格 |
| bv0-037 | CAN ID 要怎麼設定？（需追問） | 盲驗少 mit s16、多 pji78 s6、pji106 s7 | 合併：保留 mit s16，加入 pji78 s6、pji106 s7 | 候選題，各產品「ID set by parameter」都是候選 |
| bv0-053 | PJI78 IO 接頭要配哪款連接器？ | 盲驗多 pji78 s7 | 不加 | s7 是板上插座 BM08B，問的是對接連接器 GHR-08V-S（s9） |
| bv0-054 | PJI106 CAN 終端電阻怎麼開？ | 盲驗多 pji106 s15 | 加入 s15 | s15「Set SW1-1 to ON for internal 120R」 |
| bv0-058 | 3014h 是什麼物件？可寫嗎？ | 盲驗多 canopen s33、s40 | 加入兩節 | 兩節的物件表都寫 3014h Net-IO、RW |
| ho1-001 | OMS2 瞬間最大電流？撐多久？ | 盲驗多 pji106 s0 | 不加 | s0 只有 45 A，沒有「10 sec」 |
| ho1-012 | PJI57 能直接走 CAN 嗎？ | 盲驗多 pji57 s7 | 加入 s7 | 通訊接頭表只列 EtherCAT 與 UART |
| W1-12（新） | 上電後 PDO 收不到資料？ | 盲驗多 canopen s27 | 加入 s27 | NMT 指令表 01h Start remote node 進 Operational，是「要做什麼」的答案 |
| W2-12（新） | OMS2C 的 CAN 接頭要買哪個型號的插座？ | 一致，但文件只有板上插座型號 | 改問「OMS2C 板子上的 CAN 接頭是什麼型號？」 | 文件沒有對接插頭型號，原問法答案不成立 |

dev 舊題 67 題中 53 題一致；新題 35 題中 34 題一致。

## B. holdout 爭議（10 題，只列題號）

完整內容（題目、答案、建議）已移出 repo：`/home/ben/dexmart-rag-sealed/2026-10-22-BV1-operator-check-full.md`（操作員決定 2026-10-22：repo 只留題號與裁決）。commit 594cc10 至 3502790 的 git 歷史仍有完整版，屬程序封存：claude_2 不查歷史版本。

題號（出題時編號）：W3-01、W3-07、W3-09、W3-14、W3-15、W3-18、W4-05、W4-16、W4-17、W4-23。對應的 ho2 編號記在 holdout 題目的 `notes`（"written as W…"）。

操作員裁決（2026-10-22）：全部照建議。

## C. 隨機抽查 15 題（固定亂數種子 15）

題號：W1-02、W1-03、W1-05、W1-08、W1-15、W2-04、W2-06、W2-12、W2-16、W3-09、W3-11、W3-13、W4-03、W4-10、W4-23（其中 W3／W4 共 6 題是 holdout，題目內容只在 repo 外完整版）。

操作員裁決（2026-10-22）：全部 ✅。
