# Lookup-1 operator spot-check (item 9, OA-1)

Seed (`lookup_jsonl_sha256`, as written to `eval/results/Lookup1_dev.json`): `fea9a819df24e8af08d1f22d8221995e599418e24cab61399fed6bcf1bc7955a`
Order: sha256(seed + record_id), strata T1, T2, T3, T4, T5, T6 (non-area), T7-OMSX, T9, T10, one T7 merged multi-index row; at least 2 merged-cell rows (the T9 pick, then the T6 pick, is replaced when needed).
Rule: 10 / 10 required. Only the operator marks ✓ / ✗, against the PDF in `/data/Dexmart/tech file/`. Any ✗: parser fix, item 7 re-run, a new sheet (new seed), a new 10; the failed record becomes a test fixture. Ten rows meet D8's adoption step; they do not certify all rows.

| # | stratum | record_id | PDF file | pages (granularity) | key | ✓ / ✗ |
|---|---|---|---|---|---|---|
| 1 | T1 | `mit:v7-20260611-p2:s017:c000#t1r3` | OMX MIT Mode-v7-20260611.pdf | 11 (page) | `01-30` |  |
| 2 | T2 | `mit:v7-20260611-p2:s014:c000#t1r4` | OMX MIT Mode-v7-20260611.pdf | 7–8 (page) | `0x3` |  |
| 3 | T3 | `canopen:v8-20260115-p5:s003:c001#t1r1` | DEXMART CANopen 說明-v8-20260115.pdf | 9–10 (page) | `000h` |  |
| 4 | T4 | `canopen:v8-20260115-p5:s009:c001#t1r15` | DEXMART CANopen 說明-v8-20260115.pdf | 18–19 (page) | `0604 0047h` |  |
| 5 | T5 | `canopen:v8-20260115-p5:s022:c001#t1r28` | DEXMART CANopen 說明-v8-20260115.pdf | 30–31 (page) | `8210h` |  |
| 6 | T6 | `canopen:v8-20260115-p5:s033:c000#t1r4` | DEXMART CANopen 說明-v8-20260115.pdf | 38 (page) | `300bh~3013h` |  |
| 7 | T7/OMSX | `canopen:v8-20260115-p5:s068:c001#t1r4` | DEXMART CANopen 說明-v8-20260115.pdf | 80–81 (page) | `1800h:05h, 1801h:05h, 1802h:05h, 1803h:05h` |  |
| 8 | T9 | `canopen:v8-20260115-p5:s077:c002#t1r2` | DEXMART CANopen 說明-v8-20260115.pdf | 95–96 (page) | `1a03h:00h` |  |
| 9 | T10 | `canopen:v8-20260115-p5:s157:c000#t1r11` | DEXMART CANopen 說明-v8-20260115.pdf | 137–138 (page) | `607fh` |  |
| 10 | T7/merged | `canopen:v8-20260115-p5:s068:c000#t1r7` | DEXMART CANopen 說明-v8-20260115.pdf | 79–80 (page) | `1400h:06h, 1401h:06h, 1402h:06h, 1403h:06h` |  |

Verbatim header and row of each record (as in the chunk; compare with the PDF table):

## 1. `mit:v7-20260611-p2:s017:c000#t1r3`

- section_path: 6 相關參數
- applicability: 手冊未標示適用機種

```
| 參數                          | 預設值   | 描述                                                                          | 備註                                                                                  |
| 01-30: 減速比分母                 | 4      | 減速比 = 減速比分子 / 減速比分母 注 : 當 減速比分子 = 0 或 減速比分母 = 0 時 , 減速比 = 1               | 依機種不同預設值也會不一樣                                                                       |
```

## 2. `mit:v7-20260611-p2:s014:c000#t1r4`

- section_path: 3 回傳幀格式 > 3.2 錯誤碼（ Byte[0] 高 4 bits ）
- applicability: 手冊未標示適用機種

```
| 值   | 說明                                         | 備註                                 |
| 0x3 | 過速                                         |                                    |
```

## 3. `canopen:v8-20260115-p5:s003:c001#t1r1`

- section_path: 3 Pre-defined CAN-IDs
- applicability: 手冊未標示適用機種

```
| CAN-ID                   | Specification   | Object                               | DEXMART驅動器 是否支援   |
| 000h                     | CiA301          | NMT網路管理命令                            | Yes               |
```

## 4. `canopen:v8-20260115-p5:s009:c001#t1r15`

- section_path: 4 SDO ( Service Data Object ) 通訊 > 4.4 三、 Abort SDO transfer protocol ( 中斷 SDO 傳輸 )
- applicability: 手冊未標示適用機種

```
| Abort code   | Description                                           |
| 0604 0047h   | General internal incompatibility in the device.                                                                                                                             |
```

## 5. `canopen:v8-20260115-p5:s022:c001#t1r28`

- section_path: 6 EMCY ( Emergency Object )
- applicability: 手冊未標示適用機種

```
| Error code   | Error code Description                        |
| 8210h        | PDO not processed due to length error                    |
```

## 6. `canopen:v8-20260115-p5:s033:c000#t1r4`

- section_path: 8 OD ( Object Dictionary ) > 8.2 二、 Dexmart drive 參數
- applicability: 手冊未標示適用機種

```
| Index Range    | Type   | R/W   | Description         |
| 300Bh to 3013h | ARRAY  | RW    | 創盟Parameter Default |
```

## 7. `canopen:v8-20260115-p5:s068:c001#t1r4`

- section_path: 14 OMSX OD > 14.2  PDO > 14.2.1  PDO Setting
- applicability: OMSX

```
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
| 1800h 1801h 1802h 1803h | TPDO1 通訊 参數 TPDO2 通訊 参數 TPDO3 通訊 参數 TPDO4 通訊 参數 | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( 單位 : 1ms ) |
```

## 8. `canopen:v8-20260115-p5:s077:c002#t1r2`

- section_path: 16 Dexmart PDO Mapping > 16.1  1. MultiCMD PDO Mapping > 當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時 , PDO Mapping 如下
- applicability: 手冊未標示適用機種

```
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | 表示最大有意義的 Sub-Index |
```

## 9. `canopen:v8-20260115-p5:s157:c000#t1r11`

- section_path: 17 CIA402 > 17.7 Profile velocity mode (PV) > 17.7.8  8. PV Mode 相關物件表格 > 17.7.8.1 核心控制物件
- applicability: 手冊未標示適用機種

```
| Object Description   | Object Description               | Data Type      | 功能說明              | 重要注意事項                                                                                                                                       |
| 607Fh    | Max profile velocity (最大輪廓速度)    | Unsigned32(rw) | 限制最大允 許速度      | 使用者定義速度單位      |
```

## 10. `canopen:v8-20260115-p5:s068:c000#t1r7`

- section_path: 14 OMSX OD > 14.2  PDO > 14.2.1  PDO Setting
- applicability: OMSX

```
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
| 1400h 1401h 1402h 1403h | RPDO1 通訊 参數 RPDO2 通訊 参數 RPDO3 通訊 参數 RPDO4 通訊 参數 | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |
```

