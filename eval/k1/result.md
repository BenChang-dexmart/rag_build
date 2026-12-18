# K1 引文對回原列：結果

全部是存檔 `llm_raw` 的 CPU 重放（離線），沒有真主機結果。開關 `DEXRAG_EVQUOTE`，預設關。

## 驗收

| # | 結果 | 量到 | 登記 |
|---|---|---|---|
| K-1 | 過 | {"exact": 728, "fact_exact": 716} | {"exact": 728, "fact_exact": 716} |
| K-2 | 過 | {"resolved": 22, "fact": 10, "s1": 12, "unresolved": 0} | {"resolved": 22, "fact": 10, "s1": 12, "unresolved": 0} |
| K-3 | 過 | ["dc-004", "dn-024", "dsc-004", "dt-028", "g3d-021", "g4d-023", "mvp3-231"] | ["dc-004", "dn-024", "dsc-004", "dt-028", "g3d-021", "g4d-023", "mvp3-231"] |
| K-4 | 過 | {"questions_losing_a_sentence": [], "status": {"dc-004": ["abstain", "answer"], "dt-028": ["abstain", "answer"], "g3d-021": ["abstain", "answer"], "g4d-023": ["abstain", "answer"], "mvp3-231": ["abstain", "answer"]}, "s1": {"dn-024": {"gate": "s1_same", "live_gate": "s1_same", "claims": [3, 9]}, "dsc-004": {"gate": "s1_same", "live_gate": "s1_same", "claims": [3, 9]}}} | "只增不減；拒答→作答 5 題；dn-024、dsc-004 皆 s1_same、各 9 句" |
| K-5 | 過 | "716/716" | "716/716" |
| K-6 | 過 | {"kept": 22, "dropped_by_cell_rule": 0} | "保留 22（線 ≥20）" |
| K-7 | 過 | "25 passed in 0.68s" | "先寫會失敗的測試，(a)–(i) 全過" |
| K-8 | 過 | {"before": "64 failed, 1007 passed, 3 skipped, 20 errors, 743 subtests passed in 146.35s (0:02:26)", "after": "63 failed, 1032 passed, 3 skipped, 20 errors, 743 subtests passed in 145.54s (0:02:25)", "new": [], "gone": ["FAILED test_fact2_gpu.py::HostHelpers::test_script_deadline_stops_live_and_keeps_official_batch"], "new_against_h1_record": []} | "失敗清單不增加（規格寫 63 failed、24 errors）" |

K-4 的 `live_gate` 是用伺服器現行的 `s1_values`（比對引文列印出的值）重算；重放程式用的是 run2 的舊比法。

## 存檔 22 句

| 題號 | 路徑 | 句子 | 模型原引文 | 來源列 | 結果 |
|---|---|---|---|---|---|
| dc-004 | fact | For a DEV Rev C board with SW2-1 OFF and SW2-2 ON, motor 1 gets CAN node ID 3. | ID1 (SW2-1)=Off；ID2 (SW2-2)=On；Node ID (M1)=3；Node ID (M2)=4 | \| DEV Rev B/C \| Off \| On \| 3 \| 4 \| | 保留，canopen-zh p57 |
| dc-004 | fact | For a DEV Rev C board with SW2-1 OFF and SW2-2 ON, motor 2 gets CAN node ID 4. | ID1 (SW2-1)=Off；ID2 (SW2-2)=On；Node ID (M1)=3；Node ID (M2)=4 | \| DEV Rev B/C \| Off \| On \| 3 \| 4 \| | 保留，canopen-zh p57 |
| dn-024 | s1 | AFS 系列驅動器的工作環境濕度上限為 85 % RH（無冷凝）。 | Item (1)=Operating Environment；Item (2)=Ambient Humidity；Value=< 85 % RH (non-condensing) | \| Operating Environment \| Ambient Humidity \| < 85 % RH (non-condensing) \| | 保留，afs-ss-en p3 |
| dn-024 | s1 | EV 系列驅動器的工作環境濕度上限為 85 % RH（不結霜）。 | 項目 (1)=工作環境；項目 (2)=環境濕度；規格=< 85 % RH (不結霜) | \| 工作環境 \| 環境濕度 \| < 85 % RH (不結霜) \| | 保留，ev-ss-zh p3 |
| dn-024 | s1 | OMJ1 系列驅動器的工作環境濕度上限為 85 % RH（無冷凝）。 | Item (1)=Operating Environment；Item (2)=Ambient humidity；Specifications=< 85% RH (non-condensing) | \| Operating Environment \| Ambient humidity \| < 85% RH (non-condensing) \| | 保留，omj1e-ss p3 |
| dn-024 | s1 | OMS1 系列驅動器的工作環境濕度上限為 85 % RH（無冷凝）。 | Item (1)=Operating Environment；Item (2)=Ambient humidity；Specifications=< 85% RH (non-condensing) | \| Operating Environment \| Ambient humidity \| < 85% RH (non-condensing) \| | 保留，oms1-ss p3 |
| dn-024 | s1 | OMS2 系列驅動器的工作環境濕度上限為 85 % RH（無冷凝）。 | Item (1)=Operating Environment；Item (2)=Ambient humidity；Specifications=< 85% RH (non-condensing) | \| Operating Environment \| Ambient humidity \| < 85% RH (non-condensing) \| | 保留，oms2-ss p3 |
| dn-024 | s1 | RMS1 系列驅動器的工作環境濕度上限為 85 % RH（無冷凝）。 | Item (1)=Operating Environment；Item (2)=Ambient humidity；Specifications=< 85% RH (non-condensing) | \| Operating Environment \| Ambient humidity \| < 85% RH (non-condensing) \| | 保留，rms1-ss-en p3 |
| dsc-004 | s1 | AFS 系列產品的工作環境濕度需低於 85 % RH 且無冷凝。 | Item (1)=Operating Environment；Item (2)=Ambient Humidity；Value=< 85 % RH (non-condensing) | \| Operating Environment \| Ambient Humidity \| < 85 % RH (non-condensing) \| | 保留，afs-ss-en p3 |
| dsc-004 | s1 | EV 系列產品的工作環境濕度需低於 85 % RH 且不結霜。 | 項目 (1)=工作環境；項目 (2)=環境濕度；規格=< 85 % RH (不結霜) | \| 工作環境 \| 環境濕度 \| < 85 % RH (不結霜) \| | 保留，ev-ss-zh p3 |
| dsc-004 | s1 | OMJ1E 系列產品的工作環境濕度需低於 85 % RH 且無冷凝。 | Item (1)=Operating Environment；Item (2)=Ambient humidity；Specifications=< 85% RH (non-condensing) | \| Operating Environment \| Ambient humidity \| < 85% RH (non-condensing) \| | 保留，omj1e-ss p3 |
| dsc-004 | s1 | OMS1 系列產品的工作環境濕度需低於 85 % RH 且無冷凝。 | Item (1)=Operating Environment；Item (2)=Ambient humidity；Specifications=< 85% RH (non-condensing) | \| Operating Environment \| Ambient humidity \| < 85% RH (non-condensing) \| | 保留，oms1-ss p3 |
| dsc-004 | s1 | OMS2 系列產品的工作環境濕度需低於 85 % RH 且無冷凝。 | Item (1)=Operating Environment；Item (2)=Ambient humidity；Specifications=< 85% RH (non-condensing) | \| Operating Environment \| Ambient humidity \| < 85% RH (non-condensing) \| | 保留，oms2-ss p3 |
| dsc-004 | s1 | RMS1 系列產品的工作環境濕度需低於 85 % RH 且無冷凝。 | Item (1)=Operating Environment；Item (2)=Ambient humidity；Specifications=< 85% RH (non-condensing) | \| Operating Environment \| Ambient humidity \| < 85% RH (non-condensing) \| | 保留，rms1-ss-en p3 |
| dt-028 | fact | OMS2C-N015RE 和 OMS2E-N015RE 的最大輸出電流 (rms) 為 45 A，持續時間 10 秒。 | OMS2C-N015RE<br>OMS2E-N015RE=45 for 10 sec | \| Maximum output current (rms) \| A \| 45 for 10 sec \| 60 for 5 sec \| | 保留，oms2-ss p2 |
| dt-028 | fact | OMS2C-N030RE 和 OMS2E-N030RE 的最大輸出電流 (rms) 為 60 A，持續時間 5 秒。 | OMS2C-N030RE<br>OMS2E-N030RE=60 for 5 sec | \| Maximum output current (rms) \| A \| 45 for 10 sec \| 60 for 5 sec \| | 保留，oms2-ss p2 |
| mvp3-231 | fact | The maximum output current (rms) for the OMS2C-N015RE is 45 A. | OMS2C-N015RE<br>OMS2E-N015RE=45 for 10 sec | \| Maximum output current (rms) \| A \| 45 for 10 sec \| 60 for 5 sec \| | 保留，oms2-ss p2 |
| mvp3-231 | fact | This maximum output current is allowed for 10 seconds. | OMS2C-N015RE<br>OMS2E-N015RE=45 for 10 sec | \| Maximum output current (rms) \| A \| 45 for 10 sec \| 60 for 5 sec \| | 保留，oms2-ss p2 |
| g3d-021 | fact | The OMS2C-N015RE and OMS2E-N015RE models have a maximum output current (rms) of 45 A for 10 seconds. | OMS2C-N015RE<br>OMS2E-N015RE=45 for 10 sec | \| Maximum output current (rms) \| A \| 45 for 10 sec \| 60 for 5 sec \| | 保留，oms2-ss p2 |
| g3d-021 | fact | The OMS2C-N030RE and OMS2E-N030RE models have a maximum output current (rms) of 60 A for 5 seconds. | OMS2C-N030RE<br>OMS2E-N030RE=60 for 5 sec | \| Maximum output current (rms) \| A \| 45 for 10 sec \| 60 for 5 sec \| | 保留，oms2-ss p2 |
| g4d-023 | fact | The OMS2C-N030RE and OMS2E-N030RE models have a rated output current of 30 A with extra cooling. | OMS2C-N030RE<br>OMS2E-N030RE=30A (with extra cooling) | \| Rated output current (rms) \| A \| 15 \| 30A (with extra cooling) \| | 保留，oms2-ss p2 |
| g4d-023 | fact | The OMS2C-N030RE and OMS2E-N030RE models have a maximum output current of 60 A for 5 seconds. | OMS2C-N030RE<br>OMS2E-N030RE=60 for 5 sec | \| Maximum output current (rms) \| A \| 45 for 10 sec \| 60 for 5 sec \| | 保留，oms2-ss p2 |

被格級規則刪掉的句子：0 句。

## 找漏洞

全索引掃描：每個有「欄名=值」行的列，一次只引一格，句子寫同列其他格或表頭才有的數字。對回 3022 次，放行 0 次；另有 3856 次同一段印在內容不同的多列，不對回，照舊刪。

「放行 0 次」只算純數字。含數字的代號（例如 X15、Y1）不在格級規則內：審查者另外量到，句子寫同列沒引用的格裡的代號，1,320 次放行 1,065 次；直接引原列時現行 `check()` 也放行。這兩個數字是審查者量的，本腳本沒有重算。

**K1 新增的放行**（下表都實際跑過）：開關關時這三種錯句都被刪，開了就會送到客戶。模型直接引原列時，現行 `check()` 也放行，所以這是把既有弱點擴到「欄名=值」引文。規格沒有要求擋，我沒有自行加規則；第二種（兩格的值對調）最需要 PM 在 `h1-freeze` 前決定，要擋得核對「哪個值屬於哪個欄名」。存檔 22 句都沒有這種錯，盲評這 22 句測不到它。

| 類型 | 引文 | 錯句 | 開關關 | K1 | 直接引原列 |
|---|---|---|---|---|---|
| 型號（欄名）寫錯 | OMS2C-N015RE<br>OMS2E-N015RE=45 for 10 sec | OMS2C-N030RE 的最大輸出電流為 45 A，持續 10 秒 | quote not in passage | kept | kept |
| 引了兩格，值對調 | OMS2C-N015RE<br>OMS2E-N015RE=45 for 10 sec；OMS2C-N030RE<br>OMS2E-N030RE=60 for 5 sec | OMS2C-N015RE 的最大輸出電流為 60 A，持續 5 秒 | quote not in passage | kept | kept |
| 項目或單位寫錯 | OMS2C-N015RE<br>OMS2E-N015RE=45 for 10 sec | OMS2C-N015RE 的額定電壓為 45 V | quote not in passage | kept | kept |

另外兩種同樣來自既有核對、對回後也適用的弱點（讀程式得知，沒有另外跑例子）：
- 沒有數字的錯句（把「不支援」寫成「支援」）：核對只看數字，對回後會保留。
- 句子的數字不在該列、但印在同手冊鄰近的行：對回後照原有流程（PH-6）仍可能保留。

## 實作選擇與修正

- 規格規則 5 只寫「欄名=值」段。實作更嚴：沒有欄名的格（例如列首的鍵）也算沒引用；欄名與表頭裡的數字也不算依據，
  除非題目寫過或被引的值裡有。全索引 1,053 個有綁定的列都套用，22 句沒有一句因此被刪。代價是正確句子若提到列首鍵的數字也會被刪。
- 帳跑出來之後修過一次（停止規則 1 允許的一輪）：全索引掃描找到 `DF14A-3P-1.25H` 的 1.25 被讀成十六進位 25H 而漏擋，
  已改並加測試。修改前後 K-1 至 K-6 的數字相同。
- 只有 `evidence_tables()` 綁定的表會對回；表頭正常的表（含 Lookup 列自己的「欄名=值」行）不對回，照舊刪。
- K-7 的測試：實作前 8 failed、13 passed。先失敗的是 (a)、(b)、(c) 的表頭列版本、(f)、(h)；(c) 的欄名版本、(d)、(e)、(g)、(i)
  實作前就會過，因為舊程式把所有「欄名=值」引文都刪掉。實作後改了表頭列的測試資料與 (f) 的一段，(c) 改成斷言刪除原因是格級規則，
  並加 4 個測試（十六進位、1.25H、表頭正常的表、同一段對到內容不同的兩列）。
- K-8 的基準：規格寫 63 failed、24 errors；今天改動前實跑是 64、20。少的 4 個 error 是 `eval/run3/test_probe.py`，原因沒有查；
  `test_fact2_gpu.py` 的 deadline 測試改動前失敗、改動後通過，K1 沒有碰它。
- 伺服器的 `trace.dropped` 不記 `quote_shown`（`demo/server.py` 不在本單範圍）；原引文仍可從 `trace.llm_raw` 查到。

## 7 題新舊回覆

### dc-004

問題：Our DEV is a Rev C board. SW2-1 is OFF and SW2-2 is ON. Which CAN node IDs do motor 1 and motor 2 get?

舊：

```
The manuals do not answer this question; please ask our engineering team to confirm.
```

新：

```
1. For a DEV Rev C board with SW2-1 OFF and SW2-2 ON, motor 1 gets CAN node ID 3.（DEXMART CANopen 說明，p. 57）
2. For a DEV Rev C board with SW2-1 OFF and SW2-2 ON, motor 2 gets CAN node ID 4.（DEXMART CANopen 說明，p. 57）
```

### dn-024

問題：驅動器工作環境的濕度上限是多少？

舊：

```
您未寫明型號；以下為手冊有列此項且數值相同的系列：DEV（p.6）、LC1（p.4）、M1（p.6）。其他系列的手冊本次未確認此項，若您的型號不在上列請告知。
1. DEV 系列驅動器的工作環境濕度上限為 85 % RH（無冷凝）。（DEV( I04 )系列雙通道馬達驅動器使用手冊，第 6 頁）
2. LC1 系列驅動器的工作環境濕度上限為 85 % RH（不結霜）。（LC1 直流無刷馬達驅動器規格書，第 4 頁）
3. M1 系列驅動器的工作環境濕度上限為 85 % RH（無冷凝）。（M1系列直流無刷馬達驅動器使用手冊，第 6 頁）
```

新：

```
您未寫明型號；以下為手冊有列此項且數值相同的系列：AFS（p.3）、DEV（p.6）、EV（p.3）、LC1（p.4）、M1（p.6）、OMJ1E（p.3）、OMS1（p.3）、OMS2（p.3）、RMS1（p.3）。其他系列的手冊本次未確認此項，若您的型號不在上列請告知。
1. AFS 系列驅動器的工作環境濕度上限為 85 % RH（無冷凝）。（AFS Series BLDC Motor Drive Specifications，第 3 頁）
2. DEV 系列驅動器的工作環境濕度上限為 85 % RH（無冷凝）。（DEV( I04 )系列雙通道馬達驅動器使用手冊，第 6 頁）
3. EV 系列驅動器的工作環境濕度上限為 85 % RH（不結霜）。（EV 系列直流無刷馬達驅動器 產品規格書，第 3 頁）
4. LC1 系列驅動器的工作環境濕度上限為 85 % RH（不結霜）。（LC1 直流無刷馬達驅動器規格書，第 4 頁）
5. M1 系列驅動器的工作環境濕度上限為 85 % RH（無冷凝）。（M1系列直流無刷馬達驅動器使用手冊，第 6 頁）
6. OMJ1 系列驅動器的工作環境濕度上限為 85 % RH（無冷凝）。（OMJ1 - Joint Motor Servo Drive，第 3 頁）
7. OMS1 系列驅動器的工作環境濕度上限為 85 % RH（無冷凝）。（OMS1 - Joint Motor Servo Drive，第 3 頁）
8. OMS2 系列驅動器的工作環境濕度上限為 85 % RH（無冷凝）。（OMS2 - Joint Motor Servo Drive，第 3 頁）
9. RMS1 系列驅動器的工作環境濕度上限為 85 % RH（無冷凝）。（RMS1 - Joint Motor Servo Drive，第 3 頁）
```

### dsc-004

問題：工作環境濕度最高可以到多少？

舊：

```
您未寫明型號；以下為手冊有列此項且數值相同的系列：DEV（p.6）、LC1（p.4）、M1（p.6）。其他系列的手冊本次未確認此項，若您的型號不在上列請告知。
1. DEV 系列產品的工作環境濕度需低於 85 % RH 且無冷凝。（DEV( I04 )系列雙通道馬達驅動器使用手冊，第 6 頁）
2. LC1 系列產品的工作環境濕度需低於 85 % RH 且不結霜。（LC1 直流無刷馬達驅動器規格書，第 4 頁）
3. M1 系列產品的工作環境濕度需低於 85 % RH 且無冷凝。（M1系列直流無刷馬達驅動器使用手冊，第 6 頁）
```

新：

```
您未寫明型號；以下為手冊有列此項且數值相同的系列：AFS（p.3）、DEV（p.6）、EV（p.3）、LC1（p.4）、M1（p.6）、OMJ1E（p.3）、OMS1（p.3）、OMS2（p.3）、RMS1（p.3）。其他系列的手冊本次未確認此項，若您的型號不在上列請告知。
1. AFS 系列產品的工作環境濕度需低於 85 % RH 且無冷凝。（AFS Series BLDC Motor Drive Specifications，第 3 頁）
2. DEV 系列產品的工作環境濕度需低於 85 % RH 且無冷凝。（DEV( I04 )系列雙通道馬達驅動器使用手冊，第 6 頁）
3. EV 系列產品的工作環境濕度需低於 85 % RH 且不結霜。（EV 系列直流無刷馬達驅動器 產品規格書，第 3 頁）
4. LC1 系列產品的工作環境濕度需低於 85 % RH 且不結霜。（LC1 直流無刷馬達驅動器規格書，第 4 頁）
5. M1 系列產品的工作環境濕度需低於 85 % RH 且無冷凝。（M1系列直流無刷馬達驅動器使用手冊，第 6 頁）
6. OMJ1E 系列產品的工作環境濕度需低於 85 % RH 且無冷凝。（OMJ1 - Joint Motor Servo Drive，第 3 頁）
7. OMS1 系列產品的工作環境濕度需低於 85 % RH 且無冷凝。（OMS1 - Joint Motor Servo Drive，第 3 頁）
8. OMS2 系列產品的工作環境濕度需低於 85 % RH 且無冷凝。（OMS2 - Joint Motor Servo Drive，第 3 頁）
9. RMS1 系列產品的工作環境濕度需低於 85 % RH 且無冷凝。（RMS1 - Joint Motor Servo Drive，第 3 頁）
```

### dt-028

問題：OMS2 最大輸出電流多少?

舊：

```
手冊裡沒有找到這個問題的答案，建議轉給工程部確認。
```

新：

```
1. OMS2C-N015RE 和 OMS2E-N015RE 的最大輸出電流 (rms) 為 45 A，持續時間 10 秒。（OMS2 - Joint Motor Servo Drive，第 2 頁）
2. OMS2C-N030RE 和 OMS2E-N030RE 的最大輸出電流 (rms) 為 60 A，持續時間 5 秒。（OMS2 - Joint Motor Servo Drive，第 2 頁）
```

### g3d-021

問題：In the OMS2 series, under peak torque acceleration, why does one model trip when peak output current reaches 45 A for several seconds, while another model can sustain up to 60 A?

舊：

```
The manuals do not answer this question; please ask our engineering team to confirm.
```

新：

```
1. The OMS2C-N015RE and OMS2E-N015RE models have a maximum output current (rms) of 45 A for 10 seconds.（OMS2 - Joint Motor Servo Drive，p. 2）
2. The OMS2C-N030RE and OMS2E-N030RE models have a maximum output current (rms) of 60 A for 5 seconds.（OMS2 - Joint Motor Servo Drive，p. 2）
```

### g4d-023

問題：Within the OMS2 joint servo drive family, which models deliver a rated output current of 30 A (with extra cooling) and a maximum peak current of 60 A for 5 seconds?

舊：

```
The manuals do not answer this question; please ask our engineering team to confirm.
```

新：

```
1. The OMS2C-N030RE and OMS2E-N030RE models have a rated output current of 30 A with extra cooling.（OMS2 - Joint Motor Servo Drive，p. 2）
2. The OMS2C-N030RE and OMS2E-N030RE models have a maximum output current of 60 A for 5 seconds.（OMS2 - Joint Motor Servo Drive，p. 2）
```

### mvp3-231

問題：For an OMS2C-N015RE, what's the maximum output current and how long is it allowed?

舊：

```
The manuals do not answer this question; please ask our engineering team to confirm.
```

新：

```
1. The maximum output current (rms) for the OMS2C-N015RE is 45 A.（OMS2 - Joint Motor Servo Drive，p. 2）
2. This maximum output current is allowed for 10 seconds.（OMS2 - Joint Motor Servo Drive，p. 2）
```
