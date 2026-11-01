<!-- page 1 -->
DEXMART CANopen 說明
Rev: 8

<!-- page 2 -->

<!-- page 3 -->

<!-- page 4 -->

<!-- page 5 -->
支援產品系列: DEV、BVP、M0X、OMSX
- CAN BUS 簡介
- Pre-defined CAN-IDs
- SDO ( Service Data Object ) 通訊
- PDO ( Process Data Object ) 通訊
- EMCY ( Emergency Object )
- Network management ( NMT ) 網路管理
- OD ( Object Dictionary )
- DEV OD
- DEV CANBus 範例
- DEV CAN ID
- M0X OD
- BVP OD
- OMSX OD
- CMD 指令
- Dexmart PDO Mapping
- CIA402

<!-- page 6 -->
## 1 REV HISTORY

| REV | DATE | REMARK |
|---|---|---|
| 4.0 | 04 Jul 2025 | 初版發布。 |
| 8.0 | 15 Jan 2026 | 新增 OMSX 和 Cia402 說明 |

<!-- page 7 -->
## 2 CAN BUS 簡介
詳細內容請參考：成大資工 Wiki - CAN
CAN Bus 的硬體線路如下：
<!-- fig doc_id=canopen-zh page=7 id=p7-f1 kind=wiring -->
[圖] 2 CAN BUS 簡介
| Node | Label |
|---|---|
| Node 1 | MCU |
| Node 1 | Transfer |
| Node 1 | Receiver |
| Node 1 | CAN Transceiver |
| Node 1 | CAN High |
| Node 1 | CAN Low |
| Node 2 | MCU |
| Node 2 | Transfer |
| Node 2 | Receiver |
| Node 2 | CAN Transceiver |
| Node 2 | CAN High |
| Node 2 | CAN Low |
| Node 3 | MCU |
| Node 3 | Transfer |
| Node 3 | Receiver |
| Node 3 | CAN Transceiver |
| Node 3 | CAN High |
| Node 3 | CAN Low |
<!-- /fig -->
CAN Bus 的封包格式如下
Base CAN data frame format

| S O F | Arbitration field | Control field | Data field | CRC field |
|---|---|---|---|---|
|  | (base) ID<br>Bit 28 27<br>…<br>Bit 19 18 | R I<br>Bit Bit … Bit Bit<br>R E<br>T D<br>r0<br>Bit Bit Bit Bit 3 2 1 0<br>DLC | Byte 0<br>Byte 1<br>…<br>Byte 6<br>Byte 7 | Sequence<br>Delimiter<br>Bit 14 13<br>Bit 1 0 |

Extended CAN data frame format

| S O F | Arbitration field | Control field | Data field | CRC field |
|---|---|---|---|---|
|  | (base) ID<br>(extended) ID | DLC |  | Sequence<br>Delimiter |

<!-- page 8 -->
| S O F | Arbitration field | Control field | Data field | CRC field |
|---|---|---|---|---|
|  | Bit Bit … Bit Bit R<br>28 27<br>Bit Bit … Bit Bit<br>19 18 | S I<br>R D<br>17 16<br>1 0 T r1 r0<br>R E<br>R | Bit Bit Bit Bit<br>3 2 1 0<br>Byte 0<br>Byte 1<br>…<br>Byte 6<br>Byte 7 | Bit Bit … Bit Bit<br>14 13<br>1 0 |

簡化如下：
ID + RTR + DLC + Data

| 項目 | 說明 | 備註 |
|---|---|---|
| ID | ID | NA |
| RTR | 優先判斷與資料接收與否的識別，RTR=dominant(0)，表資料要傳出，RTR=recessive(1)，表要接收資料。 | NA |
| DLC | 資料長度：0 ~ 8 | NA |
| Data | 資料 0 ~ 8 Byte(s) | NA |

<!-- page 9 -->
## 3 Pre-defined CAN-IDs
CAN bus 本身在封包上就已經包含了 ID 的設計
而在 CAN Open 中，利用不同的 CAN-ID 來代表不同的通訊 Object ( SDO，PDO，SYNC，EMCY…等 )
底下為 Pre-defined CAN-IDs：

| CAN-ID | Specification | Object | DEXMART 驅動器是否支援 |
|---|---|---|---|
| 000h | CiA301 | NMT 網路管理命令 | Yes |
| 001h | CiA304 | Global failsafe command 全局故障安全命令 | No |
| 071h~076h | CiA302-2 | Flying master 動態主站 | No |
| 07Fh | CiA302-6 | Indicate active interface 標示活動接口 | No |
| 080h | CiA301 | Sync 同步報文 | Yes |
| 081h~0FFh<br>(080h+Node ID) | CiA301 | Emergency 緊急報文 | Yes |
| 100h | CiA301 | Time stamp 時間戳報文 | No |
| 101h~180h | CiA301 | Safety-relevant data objects 安全相關數據對象 | No |
| 181h~1FFh<br>(180h+Node ID) | CiA301 | TPDO1 | Yes |
| 201h~27Fh<br>(200h+Node ID) | CiA301 | RPDO1 | Yes |
| 281h~2FFh<br>(280h+Node ID) | CiA301 | TPDO2 | Yes |
| 301h~37Fh<br>(300h+Node ID) | CiA301 | RPDO2 | Yes |
| 381h~3FFh<br>(380h+Node ID) | CiA301 | TPDO3 | Yes |
| 401h~47Fh<br>(400h+Node ID) | CiA301 | RPDO3 | Yes |
| 481h~4FFh<br>(480h+Node ID) | CiA301 | TPDO4 | Yes |
| 501h~57Fh<br>(500h+Node ID) | CiA301 | RPDO4 | Yes |
| 581h~5FFh<br>(580h+Node ID) | CiA301 | Default SDO server-to-client | Yes |
| 601h~67Fh<br>(600h+Node ID) | CiA301 | Default SDO client-to-server | Yes |

<!-- page 10 -->
| CAN-ID | Specification | Object | DEXMART 驅動器是否支援 |
|---|---|---|---|
| 701h~77Fh<br>(700h + Node ID) | CiA301 | NMT error control | Yes |

<!-- page 11 -->
## 4 SDO ( Service Data Object ) 通訊
- SDO Basic
- 一、SDO Download ( 主站將資料寫入從站 )
- 二、SDO Upload ( 主站讀取從站的資料 )
  - 2.1 SDO Upload initiate
  - 2.2 SDO Upload segment
- 三、Abort SDO transfer protocol ( 中斷 SDO 傳輸 )

### 4.1 SDO Basic
SDO 主要用於 CANOPEN 主站對從站的參數配置，其通訊格式為一問一答形式。

|  | 主站通訊封包 | 從站通訊封包 |
|---|---|---|
| ID | 600h + Node-ID | 580h + Node-ID |
| DLC | 8 | 8 |
| Data | 資料 ( 不足的補 0 ) | 資料 ( 不足的補 0 ) |

### 4.2 一、SDO Download ( 主站將資料寫入從站 )
SDO Download 包含 SDO Download initiate 跟 SDO Download segment
Dexmart Drive 目前僅支援 SDO Download initiate
SDO Download initiate，其通訊格式如下：

| ID | RTR | DLC | Data |
|---|---|---|---|
| 600h + Node-ID | 0 | 8 | 0 1~3 4~7<br>7~5 4 3~2 1 0 m d<br>ccs = 1 x n e = 1 s = 1 |

從站回應格式如下：

| ID | RTR | DLC | Data |
|---|---|---|---|
| 580h + Node-ID | 0 | 8 | 0 1~3 4~7<br>7~5 4~0 m Reserved<br>scs = 3 x |

ccs：Client command specified ( 1：Initiate download request )
scs：Server command specified ( 3：Initiate download response )
n：只有 e = 1 而且 s =1 才有意義，否則 n = 0。若此欄位有意義，則 n 代表 d 欄位內沒有資料的 Byte 數。
e：Transfer type，目前僅支援 e = 1
0：Normal transfer
1：Expedited transfer

<!-- page 12 -->
s：Size indicator，目前僅支援 s = 1
0：封包內沒有資料大小的資訊
1：封包內有資料大小的資訊
m：Multiplexer ( 多功器 )，前兩個 Byte 為 Index ( Byte 1 為 Index_L，Byte 2 為 Index_H )，最後一個 Byte 為 Sub-Index
d：Data ( 其中 Byte4 為 Least Significant Byte，Byte7 為 Most Significant Byte )
在 e = 1 而且 s = 1 時，d 為寫入的資料，資料長度 = 4 - n
x：沒有使用，數值為 0。
底下為 Data 0 寫入各種大小資料的整理

| 傳送 Data 0 | 描述 | 備註 |
|---|---|---|
| 2Fh | 寫 1 個 Byte 資料 | 是否成功寫入可以看回應封包的 Data 0<br>寫入成功：Data 0 = 60h<br>寫入失敗：Data 0 = 80h<br>( 請參考 Abort SDO transfer protocol ) |
| 2Bh | 寫 2 個 Bytes 資料 | 是否成功寫入可以看回應封包的 Data 0<br>寫入成功：Data 0 = 60h<br>寫入失敗：Data 0 = 80h<br>( 請參考 Abort SDO transfer protocol ) |
| 27h | 寫 3 個 Bytes 資料 | 是否成功寫入可以看回應封包的 Data 0<br>寫入成功：Data 0 = 60h<br>寫入失敗：Data 0 = 80h<br>( 請參考 Abort SDO transfer protocol ) |
| 23h | 寫 4 個 Bytes 資料 | 是否成功寫入可以看回應封包的 Data 0<br>寫入成功：Data 0 = 60h<br>寫入失敗：Data 0 = 80h<br>( 請參考 Abort SDO transfer protocol ) |

ex：想要把 Node-ID = 1 的驅動器，參數 03-01 的 EEP 數值 ( Index = 3003h，Sub-Index = 01h ) 設定為 3000 ( 0BB8h )

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h | 0 | 8 | 2Bh | 03h | 30h | 01h | B8 | 0B | 00h | 00h |

從站回應如下：

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 581h | 0 | 8 | 60h | 03h | 30h | 01h | 00h | 00h | 00h | 00h |

### 4.3 二、SDO Upload ( 主站讀取從站的資料 )
#### 4.3.1 2.1 SDO Upload initiate
SDO Upload 包含 SDO Upload initiate 跟 SDO Upload segment。若讀取的資料長度在 4Bytes 以下，則僅需使用 SDO Upload initiate 即可；反之則需要使用 SDO Upload initiate 跟 SDO Upload segment。
SDO Upload initiate 通訊格式如下：

| ID | RTR | DLC | Data |
|---|---|---|---|
| 600h + Node-ID | 0 | 8 | 0 1~3 4~7<br>7~5 4~0 m Reserved<br>ccs = 2 x |

從站回應格式如下：

<!-- page 13 -->
| ID | RTR | DLC | Data |
|---|---|---|---|
| 580h + Node-ID | 0 | 8 | 0 1~3 4~7<br>7~5 4 3~2 1 0 m d<br>scs = 2 x n e s |

ccs：Client command specified ( 2：Initiate upload request )
scs：Server command specified ( 2：Initiate upload response )
n：只有 e = 1 而且 s =1 才有意義，否則 n = 0。若此欄位有意義，則 n 代表 d 欄位內沒有資料的 Byte 數。
e：Transfer type
0：Normal transfer
1：Expedited transfer
若 e = 1，則表示回傳的資料 Byte 數不超過 4Bytes ( 僅需使用 SDO Upload initiate 即可完成資料回傳 )
s：Size indicator
0：封包內沒有資料大小的資訊
1：封包內有資料大小的資訊
m：Multiplexer ( 多功器 )，前兩個 Byte 為 Index ( Byte 1 為 Index_L，Byte 2 為 Index_H )，最後一個 Byte 為 Sub-Index
d：Data ( 其中 Byte4 為 Least Significant Byte，Byte7 為 Most Significant Byte )
e = 0，s = 0：d 保留
e = 0，s = 1：d 包含回傳資料大小的資訊 ( Byte 數 )
e = 1，s = 1：d 為回傳的資料，資料長度 = 4 - n
e = 1，s = 0：d 為未標示資料長度的回傳資料
x：沒有使用，數值為 0。
P.S 是否成功讀取可以看回應封包的 Data 0

| 回應 Data 0 | 描述 | 備註 |
|---|---|---|
| 4Fh | 讀回 1 個 Byte 資料 | 正常回應 |
| 4Bh | 讀回 2 個 Bytes 資料 | 正常回應 |
| 47h | 讀回 3 個 Bytes 資料 | 正常回應 |
| 43h | 讀回 4 個 Bytes 資料 | 正常回應 |
| 41h | 資料長度超過 4 個 Bytes，後續需要 SDO Upload segment 將資料讀回 | 正常回應 |
| 80h | 資料讀取失敗 | 請參考 Abort SDO transfer protocol |

ex：讀取 Dynamic Data 10 ( Index = 3000h，Sub-Index = 0Ah ) 的資訊

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h | 0 | 8 | 40h | 00h | 30h | 0Ah | 00h | 00h | 00h | 00h |

從站回應如下：

<!-- page 14 -->
| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 581h | 0 | 8 | 4Bh | 00h | 30h | 0Ah | 6E | 09h | 00h | 00h |

Byte 0 = 4Bh，n = 2，e = 1，s = 1，
e = 1，s = 1 表示 d 為回傳的資料，資料長度 = 4 - n = 2
回傳資料 = 096Eh = 2414

#### 4.3.2 2.2 SDO Upload segment
當主站使用 SDO Upload initiate 讀取從站的資料時，若回傳的資料 Byte 數超過 4Bytes，則需要搭配 SDO Upload segment 將資料讀回。
SDO Upload segment 通訊格式如下：

| ID | RTR | DLC | Data |
|---|---|---|---|
| 600h + Node-ID | 0 | 8 | 0 1~7<br>7~5 4 3~0<br>ccs = 3 t x Reversed |

從站回應格式如下：

| ID | RTR | DLC | Data |
|---|---|---|---|
| 580h + Node-ID | 0 | 8 | 0 1~7<br>7~5 4 3~1 0<br>scs = 0 t n c Seg-data |

ccs：Client command specified ( 3：Upload segment request )
scs：Server command specified ( 0：Upload segment response )
t：Toggle bit
兩兩 Upload segment request 之間，t 必須不一樣 ( 0 跟 1 輪流，第一個 t 為 0 )
Upload segment response 的 t 必須跟 Upload segment request 的 t 一樣
c：用來指示資料是否全部傳出
0：還有資料需要回傳
1：資料已全部回傳
Seg-data：單次最多可回傳 7Bytes 資料
n：Seg-data 欄位內沒有資料的 Byte 數，如果 n = 0，則代表資料大小沒有被指示。
x：沒有使用，數值為 0。
ex：讀取驅動器序號 ( Index = 3082h，Sub-Index = 0 )
首先使用 SDO Upload initiate

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h | 0 | 8 | 40h | 82h | 30h | 00h | 00h | 00h | 00h | 00h |

<!-- page 15 -->
從站回應如下：

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 581h | 0 | 8 | 41h | 82h | 30h | 00h | 10h | 00h | 00h | 00h |

Byte 0 = 41h，n = 0，e = 0，s = 1，
e = 0，s = 1：d 包含回傳資料大小的資訊 ( Byte 數 )
d = 10h，為回傳資料 Byte 數
接著使用 SDO Upload segment ( t = 0 )

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h | 0 | 8 | 60h | 00h | 00h | 00h | 00h | 00h | 00h | 00h |

從站回應如下：

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 581h | 0 | 8 | 00h | 32h | 30h | 33h | 36h | 49h | 30h | 34h |

t = 0，n = 0，c = 0
c = 0，表示還有資料需要回傳，因此繼續使用 SDO Upload segment ( t = 1 )

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h | 0 | 8 | 70h | 00h | 00h | 00h | 00h | 00h | 00h | 00h |

從站回應如下：

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 581h | 0 | 8 | 10h | 41h | 30h | 30h | 32h | 30h | 20h | 20h |

t = 1，n = 0，c = 0
c = 0，表示還有資料需要回傳，因此繼續使用 SDO Upload segment ( t = 0 )

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h | 0 | 8 | 60h | 00h | 00h | 00h | 00h | 00h | 00h | 00h |

從站回應如下：

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 581h | 0 | 8 | 0Bh | 20h | 20h | 00h | 00h | 00h | 00h | 00h |

t = 0，n = 5，c = 1
c = 1，表示資料已全部傳回，n = 5 則表示最後回傳的資料只有 7 - 5 = 2 Bytes 為回傳資料

<!-- page 16 -->
綜合以上資訊，回傳的資料為 0x32，0x30，0x33，0x36，0x49，0x30，0x34，0x41，0x30，0x30，0x32，0x30，
0x20，0x20，0x20，0x20，由於這是序號，編碼為 ASCII Code，解譯後為 2036I04A0020
整理流程圖如下

<!-- page 17 -->
<!-- fig doc_id=canopen-zh page=17 id=p17-f1 kind=other -->
[圖] 整理流程圖如下
Initiate SDO upload
主站
從站
Data 0 40h
Data 1-2 Index (1:L, 2:H)
Data 3 Sub_Index
Data 4-7 Reserved
Initiate SDO upload response
Data 0 41h
Data 1-2 Index (1:L, 2:H)
Data 3 Sub_Index
Data 4-7 Byte Num (4:L, 7:H)
Upload SDO segment fitst time
Data 0 60h
Data 1-7 Reserved
Upload SDO segment fitst time response
Data 0 00h
Data 1-7 Data (1:L, 7:H)
Upload SDO segment
Data 0 70h
Data 1-7 Reserved
Upload SDO segment response
Data 0 10h
Data 1-7 Data (1:L, 7:H)
Upload SDO segment last time
Data 0 60h or 70h
Data 1-7 Reserved
Upload SDO segment last time response
Data 0 CS
Data 1-7 Data (1:L, 7:H)
最後一次回應的 CS
如果前一次 CS = 10h，則
0Dh：本次資料Byte數為1
0Bh：本次資料Byte數為2
09h：本次資料Byte數為3
07h：本次資料Byte數為4
05h：本次資料Byte數為5
03h：本次資料Byte數為6
01h：本次資料Byte數為7
如果前一次CS = 00h，則
1Dh：本次資料Byte數為1
1Bh：本次資料Byte數為2
19h：本次資料Byte數為3
17h：本次資料Byte數為4
15h：本次資料Byte數為5
13h：本次資料Byte數為6
11h：本次資料Byte數為7
<!-- /fig -->

<!-- page 18 -->
### 4.4 三、Abort SDO transfer protocol ( 中斷 SDO 傳輸 )
在某些情況下，主站跟從站都會需要中斷 SDO 傳輸，例如：讀取唯讀的 Object，或者讀取/寫入的物件不存在，亦或是主站基於某種原因需要終止 SDO 傳輸等。
底下是主站 Abort SDO 通訊格式：

| ID | RTR | DLC | Data |
|---|---|---|---|
| 600h + Node-ID | 0 | 8 | 0 1~3 4~7<br>7~5 4~0 m d<br>cs = 4 x<br>1~3 4~7 m d |

底下是從站 Abort SDO 通訊格式：

| ID | RTR | DLC | Data |
|---|---|---|---|
| 580h + Node-ID | 0 | 8 | 0 1~3 4~7<br>7~5 4~0 m d<br>cs = 4 x |

cs：Command specified ( 4：abort transfer request )
m：Multiplexer ( 多功器 )，前兩個 Byte 為 Index ( Byte 1 為 Index_L，Byte 2 為 Index_H )，最後一個 Byte 為 Sub-Index
x：沒有使用，數值為 0。
d：Abort Code，中斷 SDO 的原因 ( 其中 Byte4 為 Least Significant Byte，Byte7 為 Most Significant Byte )

| Abort code | Description |
|---|---|
| 0503<br>0000h | Toggle bit not alternated. |
| 0504<br>0000h | SDO protocol timed out. |
| 0504<br>0001h | Client/server command specifier not valid or unknown. |
| 0504<br>0002h | Invalid block size (block mode only). |
| 0504<br>0003h | Invalid sequence number (block mode only). |
| 0504<br>0004h | CRC error (block mode only). |
| 0504<br>0005h | Out of memory. |
| 0601<br>0000h | Unsupported access to an object. |
| 0601<br>0001h | Attempt to read a write only object. |
| 0601<br>0002h | Attempt to write a read only object. |

<!-- page 19 -->
| Abort code | Description |
|---|---|
| 0602<br>0000h | Object does not exist in the object dictionary. |
| 0604<br>0041h | Object cannot be mapped to the PDO. |
| 0604<br>0042h | The number and length of the objects to be mapped would exceed PDO length. |
| 0604<br>0043h | General parameter incompatibility reason. |
| 0604<br>0047h | General internal incompatibility in the device. |
| 0606<br>0000h | Access failed due to an hardware error. |
| 0607<br>0010h | Data type does not match, length of service parameter does not match |
| 0607<br>0012h | Data type does not match, length of service parameter too high |
| 0607<br>0013h | Data type does not match, length of service parameter too low |
| 0609<br>0011h | Sub-index does not exist. |
| 0609<br>0030h | Invalid value for parameter (download only). |
| 0609<br>0031h | Value of parameter written too high (download only). |
| 0609<br>0032h | Value of parameter written too low (download only). |
| 0609<br>0036h | Maximum value is less than minimum value. |
| 060A<br>0023h | Resource not available: SDO connection |
| 0800<br>0000h | General error |
| 0800<br>0020h | Data cannot be transferred or stored to the application. |
| 0800<br>0021h | Data cannot be transferred or stored to the application because of local control. |
| 0800<br>0022h | Data cannot be transferred or stored to the application because of the present device state. |
| 0800<br>0023h | Object dictionary dynamic generation fails or no object dictionary is present (e.g.object dictionary is generated from file and generation fails because of an file error). |
| 0800<br>0024h | 0800 0024h No data available[手冊疑似錯誤：疑點未說明；原文照印] |

ex：讀取位址 Index = 3000h, Sub-Index = 21h

<!-- page 20 -->
| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h | 0 | 8 | 40h | 00h | 30h | 21h | 00h | 00h | 00h | 00h |

從站回應如下：

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 581h | 0 | 8 | 80h | 00h | 32h | 21h | 00h | 00h | 02h | 06h |

cs = 4，表示中斷 SDO 傳輸
中斷代碼 = 0602 0000h ( Object does not exist in the object dictionary )

### 4.5 SDO 讀取 FWVersion
步驟如下：

| Step | Data | Description |
|---|---|---|
| 1 | CMD:<br>ID = 601, Data = 40 0A 10 00 00 00 00 00<br>Response:<br>ID = 581, Data = 41 0A 10 1C 00 00 00 00 |  |
| 2 | CMD:<br>ID = 601, Data = 60 00 00 00 00 00 00 00<br>Response:<br>ID = 581, Data = 00 4D 30 31 56 44 55 31 | 4D 30 31 56 44 55 31<br>轉換為 ASCII Code =<br>M01VDU1 |
| 3 | CMD:<br>ID = 601, Data = 70 00 00 00 00 00 00 00<br>Response:<br>ID = 581, Data = 10 56 33 30 31 62 20 32 | 56 33 30 31 62 20 32<br>轉換為 ASCII Code =<br>V301b 2 |
| 4 | CMD:<br>ID = 601, Data = 60 00 00 00 00 00 00 00<br>Response:<br>ID = 581, Data = 00 30 32 35 30 39 30 39 | 30 32 35 30 39 30 39<br>轉換為 ASCII Code =<br>0250909 |
| 5 | CMD:<br>ID = 601, Data = 70 00 00 00 00 00 00 00<br>Response:<br>ID = 581, Data = 11 31 30 54 65 73 74 00 | 31 30 54 65 73 74 00<br>轉換為 ASCII Code =<br>10Test |

將所有的資料串在一起 FW Version = M01VDU1_V0301b 2025090910Test

<!-- page 21 -->
<!-- fig doc_id=canopen-zh page=21 id=p21-f1 kind=other -->
[圖] 4.5 SDO 讀取 FWVersion
InnoMakerUsb2Can
Device Index: 8&7cea1d4&2&0000
Scan Devcie
Close Device
Language: English
Format: Standard
Type: Data Frame
Mode: Normal
BaudRate: 1000K
Sample Point: 87%
Frame ID: 06 01
Data: 70 00 00 00 00 00 00 00
Number To Send (1-5000k): 1
Send Interval(0ms-5000ms): 1000
ID Auto Inc.
Data Auto Inc.
Hide Error Frame
Delayed Send
Send
Clear
Export
SeqID TimeStamp Channel Direction FrameId FrameType FrameFormat Length FrameData Message
0 507.362.571 0 Send[0] 0x601 Data Frame Standard Frame 8 0X40 0A 10 00 00 00 00 00 Success
1 507.362.849 0 Recv[0] 0x581 Data Frame Standard Frame 8 0X41 0A 10 00 1C 00 00 00 Success
2 521.725.335 0 Send[1] 0x601 Data Frame Standard Frame 8 0X60 00 00 00 00 00 00 00 Success
3 521.725.697 0 Recv[1] 0x581 Data Frame Standard Frame 8 0X00 4D 30 31 56 44 55 31 Success
4 528.048.243 0 Send[2] 0x601 Data Frame Standard Frame 8 0X70 00 00 00 00 00 00 00 Success
5 528.048.620 0 Recv[2] 0x581 Data Frame Standard Frame 8 0X10 56 33 30 31 62 20 32 Success
6 532.227.697 0 Send[3] 0x601 Data Frame Standard Frame 8 0X60 00 00 00 00 00 00 00 Success
7 532.228.025 0 Recv[3] 0x581 Data Frame Standard Frame 8 0X00 30 32 35 30 39 30 39 Success
8 536.971.217 0 Send[4] 0x601 Data Frame Standard Frame 8 0X70 00 00 00 00 00 00 00 Success
9 536.971.629 0 Recv[4] 0x581 Data Frame Standard Frame 8 0X11 31 30 54 65 73 74 00 Success
innomaker
www.inno-maker.com wiki.inno-maker.com support@inno-maker.com
<!-- /fig -->

<!-- page 22 -->
## 5 PDO ( Process Data Object ) 通訊
- PDO Basic
- 一、TPDO
- 1.1 Acyclic synchronous 非循環同步
- 1.2 Cyclic synchronous 循環同步
- 1.3 Asynchronous 異步製造商特定事件
- 1.4 Asynchronous 異步設備子協議特定事件
- 二、RPDO
- 2.1 Synchronous 同步
- 2.2 Asynchronous 異步
- 三、PDO Mapping

### 5.1 PDO Basic
PDO 一般用於傳輸即時性的資料，其特色為單向傳輸，不需要回應。主要分成 TPDO 跟 RPDO
- TPDO 為裝置傳送資料
- RPDO 為裝置接收資料
Dexmart drive 支援的 PDO 請參照各機種 OD。如: DEV OD
PDO 的通訊參數如下：

| Index | Sub-Index | Description | Data Type |
|---|---|---|---|
| RPDO :<br>1400h：RPDO1<br>1401h：RPDO2<br>…<br>15FFh：RPDO512<br>1800h：TPDO1<br>1801h：TPDO2<br>…<br>19FFh：TPDO512 | 00h | Number of entries | unsigned 8 |
| RPDO :<br>1400h：RPDO1<br>1401h：RPDO2<br>…<br>15FFh：RPDO512<br>1800h：TPDO1<br>1801h：TPDO2<br>…<br>19FFh：TPDO512 | 01h | COB-ID | unsigned 32 |
| RPDO :<br>1400h：RPDO1<br>1401h：RPDO2<br>…<br>15FFh：RPDO512<br>1800h：TPDO1<br>1801h：TPDO2<br>…<br>19FFh：TPDO512 | 02h | Transmission type | unsigned 8 |
| RPDO :<br>1400h：RPDO1<br>1401h：RPDO2<br>…<br>15FFh：RPDO512<br>1800h：TPDO1<br>1801h：TPDO2<br>…<br>19FFh：TPDO512 | 03h | Inhibit time | unsigned 16 |
| RPDO :<br>1400h：RPDO1<br>1401h：RPDO2<br>…<br>15FFh：RPDO512<br>1800h：TPDO1<br>1801h：TPDO2<br>…<br>19FFh：TPDO512 | 04h | Reserved |  |
| RPDO :<br>1400h：RPDO1<br>1401h：RPDO2<br>…<br>15FFh：RPDO512<br>1800h：TPDO1<br>1801h：TPDO2<br>…<br>19FFh：TPDO512 | 05h | Event time | unsigned 16 |
| RPDO :<br>1400h：RPDO1<br>1401h：RPDO2<br>…<br>15FFh：RPDO512<br>1800h：TPDO1<br>1801h：TPDO2<br>…<br>19FFh：TPDO512 | 06h | SYNC start value | unsigned 8 |

Number of entries：PDO 參數數量
COB-ID：PDO 傳送或接收的 CAN-ID
Transmission type：傳輸類型，通常使用循環同步 ( 01h ) 跟異步製造商特定事件 ( FEh )
00h：Acyclic synchronous 非循環同步
01h ~ F0h：Cyclic synchronous 循環同步
FCh：RTR synchronous 遠程同步 ( 不支援 )

<!-- page 23 -->
FDh：RTR asynchronous 遠程異步 ( 不支援 )
FEh：Asynchronous 異步，製造商特定事件
FFh：Asynchronous 異步，設備子協議特定事件
Inhibit time：約束 PDO 發送的最小間隔，單位為 0.1ms
Event time：TPDO 方有效，單位為 1ms
Transmission type = 00h：非循環同步時：Event timer 設定 PDO 更新的時間
Transmission type = FFh：異步設備子協議特定事件時：Event timer 設定 PDO 更新與傳送的時間
Transmission type = 其他：Event timer 無功能
SYNC start value：循環同步傳輸中，若此值不為 0，方有效
在收到 SYNC 封包時，需檢查 SYNC Counter 是否等於 SYNC start value，若是則需要將此 SYNC 封包當作收到的第一個 SYNC 封包。

### 5.2 一、TPDO
Transmission type 可以設定為
00h：Acyclic synchronous 非循環同步
01h ~ F0h：Cyclic synchronous 循環同步
FEh：Asynchronous 異步，製造商特定事件
FFh：Asynchronous 異步，設備子協議特定事件

#### 5.2.1 1.1 Acyclic synchronous 非循環同步
當 Transmission type = 0 時，PDO 傳輸類型為 Acyclic synchronous 非循環同步。
PDO 內容會依照 Event timer 之設定來更新，在裝置收到同步封包訊號 ( SYNC ) 時將 PDO 內容傳出。
其中，同步封包訊號 ( SYNC ) 如下：
<!-- fig doc_id=canopen-zh page=23 id=p23-f1 kind=waveform -->
[圖] 5.2.1 1.1 Acyclic synchronous 非循環同步
Transmission type = 0
SYNC Object
SYNC Object
PDO transmit
PDO transmit
Time < 1ms
Event time
Inhibit time
Update PDO
<!-- /fig -->

<!-- page 24 -->
<!-- fig doc_id=canopen-zh page=24 id=p24-f1 kind=waveform -->
[圖] 5.2.1 1.1 Acyclic synchronous 非循環同步
SYNC protocol
Producer
Consumer(s)
DLC = 0或1
數據長度為0視為Counter = 0
Data: Counter
CAN-ID =80h
<!-- /fig -->
#### 5.2.2 1.2 Cyclic synchronous 循環同步
當 Transmission type = 1 ~ 240 時，PDO 傳輸類型為 Cyclic synchronous 循環同步。
裝置每收到 1 個同步封包訊號 ( SYNC )，內部計數器會加 1，當計數器的數值 = Transmission type 時，PDO 會更新內容並且傳出去。
此外，若 PDO 參數 SYNC start value 不為 0，則在收到 SYNC 封包時，裝置會檢查 SYNC Counter 是否等於 SYNC start value，若是，則會將此 SYNC 封包當作收到的第一個 SYNC 封包 ( 內部計數器 = 1 )。

<!-- page 25 -->
<!-- fig doc_id=canopen-zh page=25 id=p25-f1 kind=waveform -->
[圖] 5.2.2 1.2 Cyclic synchronous 循環同步
Transmission type = 1
SYNC Object
SYNC Object
SYNC Object
PDO Update and transmit
PDO Update and transmit
PDO Update and transmit
Time < 1ms
Inhibit time
Inhibit time
Transmission type = 2; SYNC state value = 0
SYNC Object
SYNC Object
SYNC Object
PDO Update and transmit
PDO Update and transmit
PDO Update and transmit
Time < 1ms
Inhibit time
Inhibit time
Transmission type = 2; SYNC state value = 1
SYNC Counter = 1
SYNC Counter = 1
SYNC Counter = 0
SYNC Counter = 0
SYNC Counter = 0
PDO Update and transmit
PDO Update and transmit
Time < 1ms
Inhibit time
Inhibit time
<!-- /fig -->
#### 5.2.3 1.3 Asynchronous 異步製造商特定事件
當 Transmission type = FEh 時，PDO 傳輸類型為 Asynchronous 異步製造商特定事件。
這邊的製造商特定事件為接收到對應的 RPDO 封包，例如：收到 RPDO1 後會觸發 TPDO1 的傳送

<!-- page 26 -->
<!-- fig doc_id=canopen-zh page=26 id=p26-f1 kind=waveform -->
[圖] 5.2.3 1.3 Asynchronous 異步製造商特定事件
Transmission type = FEh
RPDO Object
RPDO Object
RPDO Object
PDO update and transmit
PDO update and transmit
PDO update and transmit
Time < 1ms
Inhibit time
Inhibit time
<!-- /fig -->
<!-- fig doc_id=canopen-zh page=26 id=p26-f2 kind=waveform -->
[圖] 5.2.4 1.4 Asynchronous 異步設備子協議特定事件
Transmission type = FF
PDO transmit
PDO transmit
PDO transmit
PDO transmit
Event time
Time < 1ms
Inhibit time
Inhibit time
Inhibit time
Inhibit time
Update PDO
<!-- /fig -->
#### 5.2.4 1.4 Asynchronous 異步設備子協議特定事件
當 Transmission type = FFh 時，PDO 傳輸類型為 Asynchronous 設備子協議特定事件。
PDO 內容會依照 Event timer 之設定來更新以及傳送。
### 5.3 二、RPDO
Transmission type 可以設定為
Synchronous 同步：00 ~ F0h
Asynchronous 異步：FEh ~ FFh
#### 5.3.1 2.1 Synchronous 同步
當 Transmission type 為 Synchronous 同步時，收到 RPDO 封包，不會馬上拿來使用，需要等待同步封包訊號 ( SYNC )：
裝置每收到 1 個同步封包訊號 ( SYNC )，內部計數器會加 1，當計數器的數值 >= Transmission type 時，剛才的 RPDO 封包才會拿來使用。
此外，若 PDO 參數 SYNC start value 不為 0，則在收到 SYNC 封包時，裝置會檢查 SYNC Counter 是否等於 SYNC start value，若是，則會將此 SYNC 封包當作收到的第一個 SYNC 封包 ( 內部計數器 = 1 )。

<!-- page 27 -->
<!-- fig doc_id=canopen-zh page=27 id=p27-f1 kind=waveform -->
[圖] 5.3.1 2.1 Synchronous 同步
Transmission type = FEh or FFh
RPDO Object
RPDO Object
PDO update
PDO update
Time < 1ms
<!-- /fig -->
#### 5.3.2 2.2 Asynchronous 異步
當 Transmission type 為 Asynchronous 異步時，收到 RPDO 封包，會馬上拿來使用
<!-- fig doc_id=canopen-zh page=27 id=p27-f2 kind=waveform -->
[圖] 5.3.2 2.2 Asynchronous 異步
Transmission type = FEh or FFh
RPDO Object
RPDO Object
PDO update
PDO update
Time < 1ms
<!-- /fig -->
### 5.4 三、PDO Mapping
前面講了如何傳送 PDO 資料，以及接收到的 PDO 資料何時拿來使用，現在我們講講 PDO 的資料代表的是甚麼。
PDO Mapping 參數

| Index | Sub-Index | Description | Data Type |
|---|---|---|---|
| RPDO :<br>1600h : RPDO1<br>1601h : RPDO2<br>…<br>17FFh : RPDO512<br>1A00h : TPDO1<br>1A01h : TPDO2<br>…<br>1BFFh : TPDO512 | 00h | Number of entries | unsigned 8 |
| RPDO :<br>1600h : RPDO1<br>1601h : RPDO2<br>…<br>17FFh : RPDO512<br>1A00h : TPDO1<br>1A01h : TPDO2<br>…<br>1BFFh : TPDO512 | 01h | Mapping Parameter 1 | unsigned 32 |
| RPDO :<br>1600h : RPDO1<br>1601h : RPDO2<br>…<br>17FFh : RPDO512<br>1A00h : TPDO1<br>1A01h : TPDO2<br>…<br>1BFFh : TPDO512 | 02h | Mapping Parameter 2 | unsigned 32 |
| RPDO :<br>1600h : RPDO1<br>1601h : RPDO2<br>…<br>17FFh : RPDO512<br>1A00h : TPDO1<br>1A01h : TPDO2<br>…<br>1BFFh : TPDO512 | 03h | Mapping Parameter 3 | unsigned 32 |
| RPDO :<br>1600h : RPDO1<br>1601h : RPDO2<br>…<br>17FFh : RPDO512<br>1A00h : TPDO1<br>1A01h : TPDO2<br>…<br>1BFFh : TPDO512 | 04h | Mapping Parameter 4 | unsigned 32 |
| RPDO :<br>1600h : RPDO1<br>1601h : RPDO2<br>…<br>17FFh : RPDO512<br>1A00h : TPDO1<br>1A01h : TPDO2<br>…<br>1BFFh : TPDO512 | 05h | Mapping Parameter 5 | unsigned 32 |
| RPDO :<br>1600h : RPDO1<br>1601h : RPDO2<br>…<br>17FFh : RPDO512<br>1A00h : TPDO1<br>1A01h : TPDO2<br>…<br>1BFFh : TPDO512 | 06h | Mapping Parameter 6 | unsigned 32 |
| RPDO :<br>1600h : RPDO1<br>1601h : RPDO2<br>…<br>17FFh : RPDO512<br>1A00h : TPDO1<br>1A01h : TPDO2<br>…<br>1BFFh : TPDO512 | 07h | Mapping Parameter 7 | unsigned 32 |
| RPDO :<br>1600h : RPDO1<br>1601h : RPDO2<br>…<br>17FFh : RPDO512<br>1A00h : TPDO1<br>1A01h : TPDO2<br>…<br>1BFFh : TPDO512 | 08h | Mapping Parameter 8 | unsigned 32 |

<!-- page 28 -->
| Index | Sub-Index | Description | Data Type |
|---|---|---|---|
|  |  |  |  |

Number of entries：PDO Mapping 參數數量 ( Dexmart drive 最多只到 8 )
Mapping Parameter 1 ~ 8：每一個 Mapping Parameter 對應一個 OD 中 Object，對應方式如下：
Bit 16 ~ 31：Index
Bit 8 ~ 15：Sub-Index
Bit 0 ~ 7：Bit 數 ( Dexmart drive 僅支援 8 或 16 Bits )
例如：Mapping Parameter 1 = 30460810h，則對應的 OD Object Index = 3046h，Sub-Index = 08h，Bit 數 = 10h ( 16 Bits )
<!-- fig doc_id=canopen-zh page=28 id=p28-f1 kind=other -->
[圖] 5.4 三、PDO Mapping
Index
Sub-Index
Object Contents
1A00h 00h 05h
1A00h 01h 30460810h
1A00h 02h 30460608h
1A00h 03h 30461208h
1A00h 04h 30460E10h
1A00h 05h 30460F10h
Index
Sub-Index
Object Contents
3046h 08h 0960h
3046h 06h 0001h
3046h 12h 0003h
3046h 0Eh 01F4h
3046h 0Fh 03E8h
PDO Data Field
Byte0 06h
Byte1 09h
Byte2 01h
Byte3 03h
Byte4 F4h
Byte5 01h
Byte6 E8h
Byte7 03h
<!-- /fig -->

<!-- page 29 -->
## 6 EMCY ( Emergency Object )
當裝置偵測到內部錯誤時，會發出 EMCY 封包，並且一個錯誤事件只會發送一次 EMCY 封包。
詳細機制如下：
1. 開機後裝置進入 Error Free 狀態，如果沒有偵測到異常，則不會有任何 EMCY 發送。
2. 如果裝置偵測到一個內部異常，則裝置進入 Error State，並且發送 EMCY 封包。
   a. 此封包前 3 Bytes 為 Error Code 跟 Error Register
   b. 此封包最後 5 個 Bytes 為製造商定義碼，以 DEV 系列來說，最後 2 個 Bytes 分別為 M1 與 M2 的 Alarm Code
3. 如果其中一個內部異常解除 ( 但並非全部異常都解除 )，則裝置維持在 Error State，並且需要發送一個 EMCY 封包。
   a. 此封包前 2 個 Byte 為 0x0000 ( Error Reset )，第 3 個 Byte 為 Error Register
   b. 此封包最後 5 個 Bytes 為製造商定義碼，以 DEV 系列來說，最後 2 個 Bytes 分別為 M1 與 M2 的 Alarm Code
4. 如果此時又產生一個新的內部異常，則裝置一樣維持在 Error State，並且一樣需要發送一個 EMCY 封包。
   a. 此封包前 3 Bytes 為 Error Code 跟 Error Register
   b. 此封包最後 5 個 Bytes 為製造商定義碼，以 DEV 系列來說，最後 2 個 Bytes 分別為 M1 與 M2 的 Alarm Code
5. 如果所有的 Error 都被解除，則裝置重新進入 Error Free 狀態，並且發送 EMCY 封包。
   a. 此封包的所有 Byte 皆為 0x00 ( No Error )
狀態圖如下：
<!-- fig doc_id=canopen-zh page=29 id=p29-f1 kind=other -->
[圖] 6 EMCY ( Emergency Object )
1
Error Free
2
3
Error Occurred
4
5
<!-- /fig -->
EMCY 封包如下：

<!-- page 30 -->
<!-- fig doc_id=canopen-zh page=30 id=p30-f1 kind=other -->
[圖] 6 EMCY ( Emergency Object )
Producer
EMCY Object protocol
Consumer(s)
DLC = 8數據長度為8
EMCY Object Data
CAN-ID = 0080h + Node-ID
<!-- /fig -->
其中 EMCY Object Data 如下：

| Byte / Content | Byte / 0 | Byte / 1 | Byte / 2 | Byte / 3 | Byte / 4 | Byte / 5 | Byte / 6 | Byte / 7 |
|---|---|---|---|---|---|---|---|---|
| Content | EMCY Error Code L | EMCY Error Code H | Error Register | Reserved | Reserved | Reserved | M1 Alarm Code | M2 Alarm Code |

其中 EMCY Error Code 如下：

| Error code | Error code Description |
|---|---|
| 0000h | Error reset or no error |
| 1000h | Generic error |
| 2000h | Current – generic error |
| 2100h | Current, CANopen device input side – generic |
| 2200h | Current inside the CANopen device – generic |
| 2300h | Current, CANopen device output side – generic |
| 3000h | Voltage – generic error |
| 3100h | Mains voltage – generic |
| 3200h | Voltage inside the CANopen device – generic |
| 3300h | Output voltage – generic |
| 4000h | Temperature – generic error |
| 4100h | Ambient temperature – generic |
| 4200h | Device temperature – generic |
| 5000h | CANopen device hardware – generic error |
| 6000h | CANopen device software – generic error |
| 6100h | Internal software – generic |
| 6200h | User software – generic |
| 6300h | Data set – generic |
| 7000h | Additional modules – generic error |
| 8000h | Monitoring – generic error |

<!-- page 31 -->

Error code

| Error code | Error code Description |
|---|---|
| 8100h | Communication – generic |
| 8110h | CAN overrun (objects lost) |
| 8120h | CAN in error passive mode |
| 8130h | Life guard error or heartbeat error |
| 8140h | recovered from bus off |
| 8150h | CAN-ID collision |
| 8200h | Protocol error - generic |
| 8210h | PDO not processed due to length error |
| 8220h | PDO length exceeded |
| 8230h | DAM MPDO not processed, destination object not available |
| 8240h | Unexpected SYNC data length |
| 8250h | RPDO timeout |
| 9000h | External error – generic error |
| F000h | Additional functions – generic error |
| FF00h | Device specific – generic error |

Error Register 如下：

| Bit | Meaning | 備註 |
|---|---|---|
| 0 | Generic error |  |
| 1 | Current |  |
| 2 | Voltage |  |
| 3 | Temperature |  |
| 4 | Communication Error |  |
| 5 | Device profile specific |  |
| 6 | Reserved ( always 0 ) |  |
| 7 | Manufacturer specific |  |

<!-- page 32 -->

## 7 7 Network management ( NMT ) 網路管理

- 一、NMT 節點狀態
- 二、NMT 節點上線報文 ( Boot-up )
- 三、NMT 節點心跳報文 ( Heartbeat )
- 四、NMT 節點狀態切換

### 7.1 7.1 一、NMT 節點狀態

CANopen 節點從上電開始, 大致上有 6 種狀態，分別為：
1. Initializing：初始化
2. Application Reset： 應用層重置 ( 效果相當於重新開機 )
3. Communication Reset：CANOPEN 通訊重置
4. Pre-operational State：預操作狀態 ( 開機後節點會依序執行 Initializing, Application Reset 與 Communication Reset，接著進入預操作狀態)，此時除了 PDO，其他通訊都能執行
5. Operational State：操作狀態，此時可以進行所有通訊
6. Stopped：停止狀態，此時可以執行 NMT 通訊，但不能進行其他通訊

|  | Pre-operational State | Operational | Stopped |
|---|---|---|---|
| PDO |  | O |  |
| SDO | O | O |  |
| SYNC | O | O |  |
| TIME | O | O |  |
| EMCY | O | O |  |
| Node control and<br>error control | O | O | O |

狀態流程圖大致如下：

<!-- page 33 -->

(1) Power on
(2) Automatic switch to Pre-operational State
(3) and (6) NMT switch to Operational State
(4) and (7) NMT switch to Pre-operational State
(5) and (8) NMT switch to Stopped
(9), (10) and (11) NMT switch to Application reset
(12), (13) and (14) NMT switch to Communication reset
(15) Power-off or hardware reset

<!-- fig doc_id=canopen-zh page=33 id=p33-f1 kind=other -->
[圖] 狀態流程圖大致如下：
(1) → Initializing
Initializing → Application Reset
Application Reset → Communication Reset
(2) Communication Reset → Pre-Operational State
(3) Pre-Operational State → Operational State
(4) Operational State → Pre-Operational State
(5) Pre-Operational State → Stopped
(6) Stopped → Operational State
(7) Stopped → Pre-Operational State
(8) Operational State → Stopped
(9) (10) (11) → Application Reset
(12) (13) (14) → Communication Reset
(15) →
<!-- /fig -->

### 7.2 7.2 二、NMT 節點上線報文 ( Boot-up )

任何一個節點上線後，必須發出節點上線報文 ( 為了提醒主站其已上線，以及避免與其他從站 Node-ID 衝突 )：
- ID: 700h + Node-ID
- Data：0

<!-- page 34 -->

### 7.3 7.3 三、NMT 節點心跳報文 ( Heartbeat )

為了得知節點是否在線以及目前的狀態，主站經常都會要求節點定時發出狀態報文
- ID: 700h + Node-ID
- Data：節點狀態

| Data | 節點狀態 |
|---|---|
| 00h | Initializing |
| 04h | Stopped |
| 05h | Operational State |
| 7Fh | Pre-operational State |

<!-- fig doc_id=canopen-zh page=34 id=p34-f1 kind=other -->
[圖] 7.3 三、NMT 節點心跳報文 ( Heartbeat )
Heartbeat protocol
Producer
Consumer(s)
DLC = 1數據長度為1
Data: Node State
CAN-ID = 700h + Node-ID
<!-- /fig -->

### 7.4 7.4 四、NMT 節點狀態切換

CANOPEN 中，NMT 網路管理具有最高級別的優先順序
ID：000h
Data：資料為 2 個 Byte
- Byte0：命令

<!-- fig doc_id=canopen-zh page=34 id=p34-f2 kind=other -->
[圖] 7.4 四、NMT 節點狀態切換
NMT message protocol
Producer
Consumer(s)
DLC = 2數據長度為2
Data0：Command
Data1：Node-ID
0 = All Nodes
CAN-ID = 000h
<!-- /fig -->

<!-- page 35 -->

- Byte1：Node-ID

| Byte0 | 命令 | 說明 |
|---|---|---|
| 01h | Start remote node | 節點進入 Operational State |
| 02h | Stop remote node | 節點進入 Stopped |
| 80h | Enter pre-operational state | 節點進入 Pre-operational State |
| 81h | Reset node | 應用層重置 ( 效果相當於重新開機 ) |
| 82h | Reset communication | 讓節點的 CANOPEN 通訊重新初始化 |

<!-- fig doc_id=canopen-zh page=35 id=p35-f1 kind=other -->
[圖] 7.4 四、NMT 節點狀態切換
NMT message protocol
Producer
Consumer(s)
DLC = 2數據長度為2
Data0 : Command
Data1 : Node-ID
0 = All Nodes
CAN-ID = 000h
<!-- /fig -->

<!-- page 36 -->

## 8 8 OD ( Object Dictionary )

- 一、通用結構
  - Object dictionary overview
  - Communication profile area
  - General communication objects
- 二、Dexmart drive 參數

### 8.1 8.1 一、通用結構

Object Dictionary 描述了 CANOPEN 節點中所有的參數 ( 這邊用 Object 來稱呼 )，每個 Object 用一個主索引 ( Index，2Bytes ) 跟副索引 ( Sub-Index，1Byte ) 來尋址。
其主要索引如下：

#### 8.1.1 8.1.1 Object dictionary overview

| Index Range | Description |
|---|---|
| 0000h | Reserved 保留 |
| 0001h to 025Fh | Data types 數據類型 |
| 0260h to 0FFFh | Reserved 保留 |
| 1000h to 1FFFh | Communication profile area 通訊對象協議區 |
| 2000h to 5FFFh | Manufacturer-specific profile area 製造商特定子協議區 |
| 6000h to 9FFFh | Standardized profile area 標準化設備子協議區 |
| A000h to AFFFh | Network variables 網路變量（符合 IEC61131-3） |
| B000h to BFFFh | System variables 用于路由網路的系统變量 |
| C000h to FFFFh | Reserved 保留 |

其中 Communication profile area 通訊對象協議區如下：

#### 8.1.2 8.1.2 Communication profile area

| Index Range | Description |
|---|---|
| 1000h to 1029h | General communication objects 通用通訊對象 |
| 1200h to 12FFh | SDO parameter objects SDO 參數對象 |
| 1300h to 13FFh | CANopen safety objects 安全對象 |
| 1400h to 1BFFh | PDO parameter objects PDO 参數對象 |
| 1400h~15FFh | RPDO 的通訊参數 |
| 1600h~17FFh | RPDO 的映射参數 |
| 1800h~19FFh | TPDO 的通訊参數 |
| 1A00h~1BFFh | TPDO 的映射参數 |

<!-- page 37 -->

| Index Range | Description |
|---|---|
| 1F00h to 1F11h | SDO manager objects SDO 管理對象 |
| 1F20h to 1F27h | Configuration manager objects 配置管理對象 |
| 1F50h to 1F54h | Program control object 程序控制對象 |
| 1F80h to 1F89h | NMT master objects 網路管理主機對象 |

其中 General communication objects 通用通訊對象如下：

#### 8.1.3 8.1.3 General communication objects

| Index Range | Type | Description |
|---|---|---|
| 1000h | VAR | Device type 設備類型 |
| 1001h | VAR | Error register 錯誤暫存器 |
| 1002h | VAR | Manufacturer status register 製造商狀態暫存器 |
| 1003h | ARRAY | Pre-defined error field 預定義錯誤場 |
| 1005h | VAR | COB-ID Sync message 同步報文 COB 標示符 |
| 1006h | VAR | Communication cycle period 同步通信循環周期（單位 us） |
| 1007h | VAR | Synchronous windows length 同步窗口長度(單位 us) |
| 1008h | VAR | Manufacturer device name 製造商設備名稱 |
| 1009h | VAR | Manufacturer hardware version 製造商硬件版本 |
| 100Ah | VAR | Manufacturer software version 製造商軟件版本 |
| 100Ch | VAR | Guard time 守護時間（單位 ms） |
| 100Dh | VAR | Life time factor 壽命因子（單位 ms） |
| 1010h | VAR | Store parameters 保存參數 |
| 1011h | VAR | Restore default parameters 恢復默認參數 |
| 1012h | VAR | COB-ID time stamp 時間報文 COB 標示符（發送網路時間） |
| 1013h | VAR | High resolution time stamp 高分辨率時間標示 |
| 1014h | VAR | COB-ID emergency 緊急報文 COB 標示符 |
| 1015h | VAR | Inhibit time emergency 緊急報文禁止時間（單位 100us） |
| 1016h | ARRAY | Consumer heartbeat time 消費者心跳時間間隔(單位 ms) |
| 1017h | VAR | Producer heartbeat time 生產者心跳時間間隔（單位 ms） |
| 1018h | RECORD | Identity object 廠商 ID 標示對象 |
| 1019h | VAR | Sync.counter overflow value 同步計數溢出值 |
| 1020h | ARRAY | Verify configuration 驗證配置 |

<!-- page 38 -->

| Index Range | Type | Description |
|---|---|---|
| 1021h | VAR | Store EDS 儲存 EDS |
| 1022h | VAR | Storage format 儲存格式 |
| 1023h | RECORD | OS command 操作系统命令 |
| 1024h | VAR | OS command mode 操作系统命令模式 |
| 1025h | RECORD | OS debugger interface 操作系统調適接口 |
| 1026h | ARRAY | OS prompt 操作系统提示 |
| 1027h | ARRAY | Module list 模塊列表 |
| 1028h | ARRAY | Emergency consumer 緊急報文消費者 |
| 1029h | ARRAY | Error behavior 錯誤行為 |

### 8.2 8.2 二、Dexmart drive 參數

| Index Range | Type | R/W | Description |
|---|---|---|---|
| 3000h | ARRAY | R | 創盟 Dynamic Data |
| 3001h to 3009h | ARRAY | RW | 創盟 Parameter EEP |
| 300Ah | VAR | W | 創盟 Command |
| 300Bh to 3013h | ARRAY | RW | 創盟 Parameter Default |
| 3014h | VAR | RW | 創盟 Net-IO Xin |
| 3015h to 301Dh | ARRAY | RW | 創盟 Parameter Max |
| 301Eh | VAR | R | 創盟 Net-IO Yout |
| 301Fh to 3027h | ARRAY | RW | 創盟 Parameter Min |
| 3033h to 303Bh | ARRAY | R | 創盟 ReadOnly EEP |
| 303Dh to 3045h | ARRAY | RW | 創盟 Parameter Ram |
| 3046h | ARRAY | R | 創盟 Monitor Data1 |
| 3047h | ARRAY | R | 創盟 Warning History |
| 3048h | ARRAY | R | 創盟 Com Error History |
| 3049h | ARRAY | R | 創盟 Monitor Data2 |
| 304Ah | ARRAY | R | 創盟 Monitor Data3 |

<!-- page 39 -->

## 9 9 DEV OD

CANopen Object Dictionary of DEV drives.
- General communication objects
- PDO
  - PDO Setting
  - PDO Mapping
    - 當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時, PDO Mapping 如下
    - 當參數 09-26 CANOpen PDO Mapping 選擇 = 1 時, PDO Mapping 如下
- Modbus Register 對應
- Multi-CMD 對應 (Multi-drive / Multi-drive Lite)

### 9.1 9.1 General communication objects

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1000h | Device type 設備類型 | 00h | Read Only | unsigned32 | 00000000h | 保留 |
| 1001h | Error register 錯誤暫存器 | 00h | Read Only | unsigned8 | 00h | ErrorRegister = error_reg_m0 \| error_reg_m1 |
| 1002h | Manufacturer status register 製造商狀態暫存器 | 00h | Read Only | unsigned32 | 00000707h | Byte0 = Motor State M1,<br>Byte1 = Motor State M2 |
| 1003h | Pre-defined error field 預定義錯誤場 | 00h | Read/Write | unsigned8 | 00h | 表示歷史錯誤碼的數量<br>寫入 0 為清除歷史錯誤碼 |
| 1003h | Pre-defined error field 預定義錯誤場 | 01 ~ 10h | Read Only | unsigned32 | 00000000h | 歷史錯誤碼<br>Sub-Index 01h 為最新的錯誤碼<br>( alarm_m1 << 24 ) \| ( alarm_m0 << 16 ) \| error_code |
| 1005h | COB-ID Sync message 同步報文 COB 標示符 | 00h | Read Only | unsigned32 | 00000080h<br>20000080h | 11Bits-ID : 00000080h<br>29Bits-ID : 20000080h |
| 1006h | Communication cycle period 同步通信循環周期（單位 us） | 00h | Read Only | unsigned32 | 00000000h | 保留 |
| 1007h | Synchronous windows length 同步窗口長度(單位 us) | 00h | Read Only | unsigned32 | 00000000h | 保留 |
| 1008h | Manufacturer device name 製造商設備名稱 | 00h | Read Only | String | "DLV-N050CQE" |  |
| 1009h | Manufacturer hardware version 製造商硬件版本 | 00h | Read Only | String | "1", "2", "3" | "1" = A 版, "2" = B 版, 依此類推 |

<!-- page 40 -->

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 100Ah | Manufacturer software version 製造商軟件版本 | 00h | Read Only | String | "I04VDU1V0201a 2021092210 " |  |
| 100Ch | Guard time 守護時間（單位 ms） | 00h | Read Only | unsigned16 | 0000h | 保留 |
| 100Dh | Life time factor 壽命因子（單位 ms） | 00h | Read Only | unsigned8 | 00h | 保留 |
| 1010h | Store parameters 保存參數 | 00h | Read Only | unsigned8 | 04h | 表示最大可支援的 Sub-Index |
| 1010h | Store parameters 保存參數 | 01 ~ 04h | Read Only | unsigned32 | 00000000h |  |
| 1011h | Restore default parameters 恢復默認參數 | 00h | Read Only | unsigned8 | 04h | 表示最大可支援的 Sub-Index |
| 1011h | Restore default parameters 恢復默認參數 | 01 ~ 04h | Read Only | unsigned32 | 00000000h |  |
| 1014h | COB-ID emergency 緊急報文 COB 標示符 | 00h | Read Only | unsigned32 | 00000080h + Node-ID<br>20000080h + Node-ID | 11Bits-ID : 00000080h + Node-ID<br>29Bits-ID : 20000080h + Node-ID |
| 1017h | Producer heartbeat time 生產者心跳時間間隔（單位 ms） | 00h | Read/Write | unsigne16 | 0000h | 初始數值 = 開機時從參數 09-29 讀取 |

### 9.2 9.2 PDO

#### 9.2.1 9.2.1 PDO Setting

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊參數<br>RPDO2 通訊參數<br>RPDO3 通訊參數<br>RPDO4 通訊參數 | 00h | Read Only | unsigned8 | 06h | 表示最大可支援的 Sub-Index |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊參數<br>RPDO2 通訊參數<br>RPDO3 通訊參數<br>RPDO4 通訊參數 | 01h | Read Only | unsigned32 | RPDO1<br>00000200h + Node-ID<br>20000200h + Node-ID<br>RPDO2<br>00000300h + Node-ID<br>20000300h + Node-ID<br>RPDO3<br>00000400h + Node-ID<br>20000400h + Node-ID<br>RPDO4<br>00000500h + Node-ID | 此 PDO COB-ID<br>RPDO1<br>11Bits-ID : 00000200h + Node-ID<br>29Bits-ID : 20000200h + Node-ID<br>RPDO2<br>11Bits-ID : 00000300h + Node-ID<br>29Bits-ID : 20000300h + Node-ID<br>RPDO3<br>11Bits-ID : 00000400h + Node-ID<br>29Bits-ID : 20000400h + Node-ID<br>RPDO4<br>11Bits-ID : 00000500h + Node-ID<br>29Bits-ID : 20000500h + Node-ID |

<!-- page 41 -->

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊參數<br>RPDO2 通訊參數<br>RPDO3 通訊參數<br>RPDO4 通訊參數 | 01h |  |  | 20000500h + Node-ID |  |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊參數<br>RPDO2 通訊參數<br>RPDO3 通訊參數<br>RPDO4 通訊參數 | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Synchronous 同步：00 ~ F0h<br>Asynchronous 異步：FEh ~ FFh<br>上電初始值由參數 09-28 CANOpen RPDO Trigger Type 設定<br>0 : TransmissionType = FEh<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>其他: TransmissionType = FEh |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊參數<br>RPDO2 通訊參數<br>RPDO3 通訊參數<br>RPDO4 通訊參數 | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( 單位:0.1us )<br>RPDO 中無功能 |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊參數<br>RPDO2 通訊參數<br>RPDO3 通訊參數<br>RPDO4 通訊參數 | 04h | Read Only | unsigned8 | 00h | 保留 |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊參數<br>RPDO2 通訊參數<br>RPDO3 通訊參數<br>RPDO4 通訊參數 | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( 單位: 1ms )<br>RPDO 中無功能 |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊參數<br>RPDO2 通訊參數<br>RPDO3 通訊參數<br>RPDO4 通訊參數 | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 00h | Read Only | unsigned8 | 06h | 表示最大可支援的 Sub-Index |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 01h | Read Only | unsigned32 | TPDO1 00000180h + Node-ID 20000180h + Node-ID<br>TPDO2 00000280h + Node-ID 20000280h + Node-ID<br>TPDO3 00000380h + Node-ID 20000380h + Node-ID<br>TPDO4 00000480h + Node-ID 20000480h + Node-ID | 此 PDO COB-ID<br>TPDO1 11Bits-ID : 00000180h + Node-ID 29Bits-ID : 20000180h + Node-ID<br>TPDO2 11Bits-ID : 00000280h + Node-ID 29Bits-ID : 20000280h + Node-ID<br>TPDO3 11Bits-ID : 00000380h + Node-ID 29Bits-ID : 20000380h + Node-ID<br>TPDO4 11Bits-ID : 00000480h + Node-ID 29Bits-ID : 20000480h + Node-ID |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Acyclic synchronous 非循環同步: 0<br>Cyclic synchronous 循環同步: 01h ~ F0h<br>Asynchronous 異步製造商特定事件: FEh<br>Asynchronous 異步設備子協議特定事件: FFh |

<!-- page 42 -->

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 02h | Read/Write | unsigned8 | FEh | 上電初始值由參數 09-27 CANOpen TPDO Trigger Type 設定<br>0 : TransmissionType = FEh ( TPDOn 在收到 RPDOn 後傳送 )<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>5 : TransmissionType = FEh ( TPDO 在收到 RPDO1 後傳送 )<br>6 : TransmissionType = FEh ( TPDO 在收到 RPDO2 後傳送 )<br>7 : TransmissionType = FEh ( TPDO 在收到 RPDO3 後傳送 )<br>8 : TransmissionType = FEh ( TPDO 在收到 RPDO4 後傳送 )<br>9 : TransmissionType = FFh; EventTime = 10<br>10 : TransmissionType = FFh; EventTime = 25<br>11 : TransmissionType = FFh; EventTime = 50<br>12 : TransmissionType = FFh; EventTime = 100<br>13 : TransmissionType = FFh; EventTime = 250<br>14: TransmissionType = FFh; EventTime = 500<br>15 : TransmissionType = FFh; EventTime = 1000 |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( 單位:0.1ms ) |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 04h | Read Only | unsigned8 | 00h | 保留 |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( 單位: 1ms ) |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |

#### 9.2.2 9.2.2 PDO Mapping

PDO Mapping 參數上電時的初始值由參數 09-26 CANopen PDO Mapping 選擇決定。
上電後可透過 SDO 依照需求修改 PDO Mapping。

9.2.2.1 當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時, PDO Mapping 如下

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 03h | 表示最大有意義的 Sub-Index |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 30510108h | Index = 3051h, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive CMD |

<!-- page 43 -->

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 30510210h | Index = 3051h, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive Data1 |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 30510310h | Index = 3051h, Sub-Index = 03h, Size = 16Bits, M1: MultiDrive Data2 |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 03h | 表示最大有意義的 Sub-Index |
| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 30520108h | Index = 3052h, Sub-Index = 01h, Size = 8Bits, M2: MultiDrive CMD |
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 30520210h | Index = 3052h, Sub-Index = 02h, Size = 16Bits, M2: MultiDrive Data1 |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 30520310h | Index = 3052h, Sub-Index = 03h, Size = 16Bits, M2: MultiDrive Data2 |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 03h | 表示最大有意義的 Sub-Index |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits, Net-IO |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits, M1: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 303F1110h | Index = 303Fh, Sub-Index = 11h, Size = 16Bits, M2: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | 表示最大有意義的 Sub-Index |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |

<!-- page 44 -->

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 305C0108h | Index = 305Ch, Sub-Index = 01h, Size = 8Bits, M2: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 305C0210h | Index = 305Ch, Sub-Index = 02h, Size = 16Bits, M2: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | 表示最大有意義的 Sub-Index |
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 30460108h | Index = 3046h, Sub-Index = 01h, Size = 8Bits, M1: Motor State |
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 30460208h | Index = 3046h, Sub-Index = 02h, Size = 8Bits, M1: Alarm Code |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 30460510h | Index = 3046h, Sub-Index = 05h, Size = 16Bits, M1: Current Speed |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 30461610h | Index = 3046h, Sub-Index = 16h, Size = 16Bits, M1: Current Encoder Index |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 30461710h | Index = 3046h, Sub-Index = 17h, Size = 16Bits, M1: Current Encoder Pos |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 05h | 表示最大有意義的 Sub-Index |
| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 304A0108h | Index = 304Ah, Sub-Index = 01h, Size = 8Bits, M2: Motor State |
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 304A0208h | Index = 304Ah, Sub-Index = 02h, Size = 8Bits, M2: Alarm Code |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 304A0510h | Index = 304Ah, Sub-Index = 05h, Size = 16Bits, M2: Current Speed |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 304A1610h | Index = 304Ah, Sub-Index = 16h, Size = 16Bits, M2: Current Encoder Index |
| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 304A1710h | Index = 304Ah, Sub-Index = 17h, Size = 16Bits, M2: Current Encoder Pos |
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 04h | 表示最大有意義的 Sub-Index |

<!-- page 45 -->

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 30460910h | Index = 3046h, Sub-Index = 09h, Size = 16Bits, M1: Duty |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits, M1: Shunt I |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 304A0910h | Index = 304Ah, Sub-Index = 09h, Size = 16Bits, M2: Duty |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 304A0A10h | Index = 304Ah, Sub-Index = 0Ah, Size = 16Bits, M2: Shunt I |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 05h | 表示最大有意義的 Sub-Index |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 30460810h | Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 30460608h | Index = 3046h, Sub-Index = 06h, Size = 8Bits, XIN |
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 30461208h | Index = 3046h, Sub-Index = 12h, Size = 8Bits, YOUT |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 30460E10h | Index = 3046h, Sub-Index = 0Eh, Size = 16Bits, A0X |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 30460F10h | Index = 3046h, Sub-Index = 0Fh, Size = 16Bits, A1X |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

9.2.2.2 當參數 09-26 CANOpen PDO Mapping 選擇 = 1 時, PDO Mapping 如下

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive-Lite Data |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 46 -->

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 305C0108h | Index = 305Ch, Sub-Index = 01h, Size = 8Bits, M2: MultiDrive-Lite CMD |
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 305C0210h | Index = 305Ch, Sub-Index = 02h, Size = 16Bits, M2: MultiDrive-Lite Data |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 03h | 表示最大有意義的 Sub-Index |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits, Net-IO |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits, M1: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 303F1110h | Index = 303Fh, Sub-Index = 11h, Size = 16Bits, M2: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | 表示最大有意義的 Sub-Index |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 305C0108h | Index = 305Ch, Sub-Index = 01h, Size = 8Bits, M2: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 305C0210h | Index = 305Ch, Sub-Index = 02h, Size = 16Bits, M2: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 47 -->

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | 表示最大有意義的 Sub-Index |
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 30460108h | Index = 3046h, Sub-Index = 01h, Size = 8Bits, M1: Motor State |
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 30460208h | Index = 3046h, Sub-Index = 02h, Size = 8Bits, M1: Alarm Code |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 30460510h | Index = 3046h, Sub-Index = 05h, Size = 16Bits, M1: Current Speed |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits, M1: Shunt I |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 30461310h | Index = 3046h, Sub-Index = 13h, Size = 16Bits, M1: Hall Cnt |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 05h | 表示最大有意義的 Sub-Index |
| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 304A0108h | Index = 304Ah, Sub-Index = 01h, Size = 8Bits, M2: Motor State |
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 304A0208h | Index = 304Ah, Sub-Index = 02h, Size = 8Bits, M2: Alarm Code |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 304A0510h | Index = 304Ah, Sub-Index = 05h, Size = 16Bits, M2: Current Speed |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 304A0A10h | Index = 304Ah, Sub-Index = 0Ah, Size = 16Bits, M2: Shunt I |
| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 304A1310h | Index = 304Ah, Sub-Index = 13h, Size = 16Bits, M2: Hall Cnt |
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 04h | 表示最大有意義的 Sub-Index |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 30460910h | Index = 3046h, Sub-Index = 09h, Size = 16Bits, M1: Duty |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits, M1: Shunt I |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 304A0910h | Index = 304Ah, Sub-Index = 09h, Size = 16Bits, M2: Duty |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 304A0A10h | Index = 304Ah, Sub-Index = 0Ah, Size = 16Bits, M2: Shunt I |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 48 -->

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 05h | 表示最大有意義的 Sub-Index |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 30460810h | Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 30460608h | Index = 3046h, Sub-Index = 06h, Size = 8Bits, XIN |
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 30461208h | Index = 3046h, Sub-Index = 12h, Size = 8Bits, YOUT |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 30460E10h | Index = 3046h, Sub-Index = 0Eh, Size = 16Bits, A0X |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 30460F10h | Index = 3046h, Sub-Index = 0Fh, Size = 16Bits, A1X |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

### 9.3 9.3 Modbus Register 對應

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 3000h | Dynamic Data | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3000h | Dynamic Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h 對應 Data1 ( Modbus Address 0x0000 ) |
| 3001h | 參數 EEP: 01-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3001h | 參數 EEP: 01-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 01-01 ( Modbus Address 0x0100 ) |
| 3002h | 參數 EEP: 02-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3002h | 參數 EEP: 02-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 02-01 ( Modbus Address 0x0200 ) |
| 3003h | 參數 EEP: 03-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3003h | 參數 EEP: 03-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 03-01 ( Modbus Address 0x0300 ) |
| 3004h | 參數 EEP: 04-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3004h | 參數 EEP: 04-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 04-01 ( Modbus Address 0x0400 ) |
| 3005h | 參數 EEP: 05-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |

<!-- page 49 -->

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 3005h | 參數 EEP: 05-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 05-01 ( Modbus Address 0x0500 ) |
| 3006h | 參數 EEP: 06-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3006h | 參數 EEP: 06-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 06-01 ( Modbus Address 0x0600 ) |
| 3007h | 參數 EEP: 07-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3007h | 參數 EEP: 07-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 07-01 ( Modbus Address 0x0700 ) |
| 3008h | 參數 EEP: 08-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3008h | 參數 EEP: 08-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 08-01 ( Modbus Address 0x0800 ) |
| 3009h | 參數 EEP: 09-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3009h | 參數 EEP: 09-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 09-01 ( Modbus Address 0x0900 ) |
| 300Ah | 維修命令 | 00h | Write Only | unsigned16 | 0000h<br>0022h<br>0026h<br>0027h | 0000h = Alarm Reset<br>0022h = Alarm History Reset<br>0026h = Com Error History Reset<br>0027h = Configuration |
| 3014h | Net-IO | 00h | Read/Write | unsigned16 | 0000h | Net-IO X 狀態 |
| 3033h | Alarm 履歷 | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3033h | Alarm 履歷 | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h 對應 Data1 ( Modbus Address 0x3300 ) |
| 303Dh | 參數 RAM: 01-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 303Dh | 參數 RAM: 01-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 01-01 ( Modbus Address 0x3D00 ) |
| 303Eh | 參數 RAM: 02-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 303Eh | 參數 RAM: 02-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 02-01 ( Modbus Address 0x3E00 ) |
| 303Fh | 參數 RAM: 03-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 303Fh | 參數 RAM: 03-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 03-01 ( Modbus Address 0x3F00 ) |
| 3040h | 參數 RAM: 04-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3040h | 參數 RAM: 04-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 04-01 ( Modbus Address 0x4000 ) |
| 3041h | 參數 RAM: 05-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3041h | 參數 RAM: 05-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 05-01 ( Modbus Address 0x4100 ) |
| 3042h | 參數 RAM: 06-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |

<!-- page 50 -->

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 3042h | 參數 RAM: 06-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 06-01 ( Modbus Address 0x4200 ) |
| 3043h | 參數 RAM: 07-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3043h | 參數 RAM: 07-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 07-01 ( Modbus Address 0x4300 ) |
| 3044h | 參數 RAM: 08-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3044h | 參數 RAM: 08-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 08-01 ( Modbus Address 0x4400 ) |
| 3045h | 參數 RAM: 09-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3045h | 參數 RAM: 09-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 09-01 ( Modbus Address 0x4500 ) |
| 3046h | M1 : Monitor Data | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3046h | M1 : Monitor Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h 對應 Data1 ( Modbus Address 0x4600 ) |
| 304Ah | M2 : Monitor Data | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 304Ah | M2 : Monitor Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h 對應 Data1 ( Modbus Address 0x4A00 ) |
| 3048h | 通訊 ( RS232, RS485 ) 錯誤碼履歷 | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3048h | 通訊 ( RS232, RS485 ) 錯誤碼履歷 | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h 對應 Data1 ( Modbus Address 0x4800 ) |

### 9.4 9.4 Multi-CMD 對應 (Multi-drive / Multi-drive Lite)

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 3051h | Multi-Drive: M1 | 00h | Read Only | unsigned8 | 03h | 表示最大可支援的 Sub-Index |
| 3051h | Multi-Drive: M1 | 01h | Write Only | signed16 | 0000h | M1: MultiDrive CMD |
| 3051h | Multi-Drive: M1 | 02h | Write Only | signed16 | 0000h | M1: MultiDrive Data1 |
| 3051h | Multi-Drive: M1 | 03h | Write Only | signed16 | 0000h | M1: MultiDrive Data2 |
| 3052h | Multi-Drive: M2 | 00h | Read Only | unsigned8 | 03h | 表示最大可支援的 Sub-Index |
| 3052h | Multi-Drive: M2 | 01h | Write Only | signed16 | 0000h | M2: MultiDrive CMD |
| 3052h | Multi-Drive: M2 | 02h | Write Only | signed16 | 0000h | M2: MultiDrive Data1 |
| 3052h | Multi-Drive: M2 | 03h | Write Only | signed16 | 0000h | M2: MultiDrive Data2 |
| 305Bh | Multi-Drive Lite: M1 | 00h | Read Only | unsigned8 | 02h | 表示最大可支援的 Sub-Index |
| 305Bh | Multi-Drive Lite: M1 | 01h | Write Only | signed16 | 0000h | M1: MultiDrive-Lite CMD |
| 305Bh | Multi-Drive Lite: M1 | 02h | Write Only | signed16 | 0000h | M1: MultiDrive-Lite Data |

<!-- page 51 -->

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 305Ch | Multi-Drive Lite: M2 | 00h | Read Only | unsigned8 | 02h | 表示最大可支援的 Sub-Index |
| 305Ch | Multi-Drive Lite: M2 | 01h | Write Only | signed16 | 0000h | M2: MultiDrive-Lite CMD |
| 305Ch | Multi-Drive Lite: M2 | 02h | Write Only | signed16 | 0000h | M2: MultiDrive-Lite Data |

<!-- page 52 -->

## 10 10 DEV CANBus 範例

- 一、參數讀取 ( 細節請參考 SDO 通訊 )
- 二、參數修改 ( 細節請參考 SDO 通訊 )
- 三、Encoder 馬達 1 速度控制 ( 細節請參考 PDO 通訊 )
- 四、Encoder 馬達 1 位置控制 ( 細節請參考 PDO 通訊 )
- 五、Encoder 馬達 2 速度控制 ( 細節請參考 PDO 通訊 )
- 六、Encoder 馬達 2 位置控制 ( 細節請參考 PDO 通訊 )
- 七、Hall 馬達 1 速度控制 ( 細節請參考 PDO 通訊 )
- 八、Hall 馬達 2 速度控制 ( 細節請參考 PDO 通訊 )

### 10.1 10.1 一、參數讀取 ( 細節請參考 SDO 通訊 )

ex：讀取 Node-ID = 1 的驅動器，Dynamic Data 10 ( Index = 3000h，Sub-Index = 0Ah ) 的資訊

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h (600h+ID) | 0 | 8 | 40h = 讀取<br>40h | IndexL<br>00h | IndexH<br>30h | Sub-Index<br>0Ah | 補 0<br>00h | 補 0<br>00h | 補 0<br>00h | 補 0<br>00h |

從站回應如下：

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 581h (580h+ID) | 0 | 8 | 4Bh = 回應 2Byte 資料<br>4Bh | IndexL<br>00h | IndexH<br>30h | Sub-Index<br>0Ah | DataL<br>6E | DataH<br>09h | 補 0<br>00h | 補 0<br>00h |

回傳資料 = 096Eh ( 2414 )

### 10.2 10.2 二、參數修改 ( 細節請參考 SDO 通訊 )

ex：想要把 Node-ID = 1 的驅動器，參數 03-01 的 EEP 數值 ( Index = 3003h，Sub-Index = 01h ) 設定為 3000 ( 0BB8h )

注意事項： EEPROM 寫入操作具有次數限制（每個參數最多可寫入 100,000 次），超過此限制可能導致 EEPROM 損壞，請謹慎使用。

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h (600h+ID) | 0 | 8 | 2Bh = 寫入 2Byte 資料<br>2Bh | IndexL<br>03h | IndexH<br>30h | Sub-Index<br>01h | DataL<br>B8 | DataH<br>0B | 補 0<br>00h | 補 0<br>00h |

從站回應如下：

<!-- page 53 -->

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 581h (580h+ID) | 0 | 8 | 60h = 成功寫入<br>60h | IndexL<br>03h | IndexH<br>30h | Sub-Index<br>01h | 補 0<br>00h | 補 0<br>00h | 補 0<br>00h | 補 0<br>00h |

### 10.3 10.3 三、Encoder 馬達 1 速度控制 ( 細節請參考 PDO 通訊 )

需要確認參數
- 參數 01-11 = 2
- 參數 09-26 = 0

控制 Node-ID = 1 的驅動器，使用預設參數，讓馬達 1 以 3000 ( 0BB8h ) RPM 運轉

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 201h (200h+ID) | 0 | 5 | MultiDrive CMD<br>0Ah | Data1L<br>00h | Data1H<br>00h | Data2L<br>B8h | Data2H<br>0Bh | X<br>X | X<br>X | X<br>X |

MultiDrive CMD 0Ah = 連續運轉，其他 CMD 請見 Multi-drive 指令列表 (CMD)

從站回應如下：

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 181h (180h+ID) | 0 | 8 | M1: Motor State | M1: Alarm Code | M1: Current Speed | M1: Current Speed | M1: Current Encoder Index | M1: Current Encoder Index | M1: Current Encoder Pos | M1: Current Encoder Pos |

### 10.4 10.4 四、Encoder 馬達 1 位置控制 ( 細節請參考 PDO 通訊 )

需要確認參數
- 參數 01-11 = 2
- 參數 09-26 = 0

控制 Node-ID = 1 的驅動器，使用預設參數，讓馬達 1 相對移動 100 圈

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 201h (200h+ID) | 0 | 5 | MultiDrive CMD<br>0Fh | Data1L<br>64h | Data1H<br>00h | Data2L<br>00h | Data2H<br>00h | X<br>X | X<br>X | X<br>X |

<!-- page 54 -->

MultiDrive CMD 0Fh = 相對移動，其他 CMD 請見 Multi-drive 指令列表 (CMD)

從站回應如下：

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 181h (180h+ID) | 0 | 8 | M1: Motor State | M1: Alarm Code | M1: Current Speed | M1: Current Speed | M1: Current Encoder Index | M1: Current Encoder Index | M1: Current Encoder Pos | M1: Current Encoder Pos |

### 10.5 10.5 五、Encoder 馬達 2 速度控制 ( 細節請參考 PDO 通訊 )

需要確認參數
- 參數 01-27 = 2
- 參數 09-26 = 0

控制 Node-ID = 1 的驅動器，使用預設參數，讓馬達 2 以 3000 ( 0BB8h ) RPM 運轉

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 301h (300h+ID) | 0 | 5 | MultiDrive CMD<br>0Ah | Data1L<br>00h | Data1H<br>00h | Data2L<br>B8h | Data2H<br>0Bh | X<br>X | X<br>X | X<br>X |

MultiDrive CMD 0Ah = 連續運轉，其他 CMD 請見 Multi-drive 指令列表 (CMD)

從站回應如下：

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 281h (280h+ID) | 0 | 8 | M2: Motor State | M2: Alarm Code | M2: Current Speed | M2: Current Speed | M2: Current Encoder Index | M2: Current Encoder Index | M2: Current Encoder Pos | M2: Current Encoder Pos |

### 10.6 10.6 六、Encoder 馬達 2 位置控制 ( 細節請參考 PDO 通訊 )

需要確認參數
- 參數 01-27 = 2
- 參數 09-26 = 0

控制 Node-ID = 1 的驅動器，使用預設參數，讓馬達 2 相對移動 100 圈

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 301h (300h+ID) | 0 | 5 | MultiDrive CMD<br>0Fh | Data1L<br>64h | Data1H<br>00h | Data2L<br>00h | Data2H<br>00h | X<br>X | X<br>X | X<br>X |

<!-- page 55 -->

MultiDrive CMD 0Fh = 相對移動，其他 CMD 請見 Multi-drive 指令列表 (CMD)

從站回應如下：

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 281h (280h+ID) | 0 | 8 | M2: Motor State | M2: Alarm Code | M2: Current Speed | M2: Current Speed | M2: Current Encoder Index | M2: Current Encoder Index | M2: Current Encoder Pos | M2: Current Encoder Pos |

### 10.7 10.7 七、Hall 馬達 1 速度控制 ( 細節請參考 PDO 通訊 )

需要確認參數
- 參數 01-11 = 0
- 參數 01-12 = 4
- 參數 09-26 = 1

Node-ID = 1 的驅動器，使用預設參數，讓馬達 1 以 3000 ( 0BB8h ) RPM 運轉

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 201h (200h+ID) | 0 | 3 | MultiDrive-Lite CMD<br>01h | Data1L<br>B8h | Data1H<br>0Bh | X<br>X | X<br>X | X<br>X | X<br>X | X<br>X |

MultiDrive-Lite CMD 01h = 連續運轉，其他 CMD 請見 Multi-Drive Lite 指令列表 (CMD)

從站回應如下：

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 181h (180h+ID) | 0 | 8 | M1: Motor State | M1: Alarm Code | M1: Current Speed | M1: Current Speed | M1: Motor Current | M1: Motor Current | M1: Hall Cnt | M1: Hall Cnt |

### 10.8 10.8 八、Hall 馬達 2 速度控制 ( 細節請參考 PDO 通訊 )

需要確認參數
- 參數 01-27 = 0
- 參數 01-28 = 4
- 參數 09-26 = 1

Node-ID = 1 的驅動器，使用預設參數，讓馬達 2 以 3000 ( 0BB8h ) RPM 運轉

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 301h (300h+ID) | 0 | 3 |  |  |  |  |  |  |  |  |

<!-- page 56 -->

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 301h (300h+ID) | 0 | 3 | MultiDrive-Lite CMD<br>01h | Data1L<br>B8h | Data1H<br>0Bh | X<br>X | X<br>X | X<br>X | X<br>X | X<br>X |

MultiDrive-Lite CMD 01h = 連續運轉，其他 CMD 請見 Multi-Drive Lite 指令列表 (CMD)

從站回應如下：

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 281h (280h+ID) | 0 | 8 | M2: Motor State | M2: Alarm Code | M2: Current Speed | M2: Current Speed | M2: Motor Current | M2: Motor Current | M2: Hall Cnt | M2: Hall Cnt |

<!-- page 57 -->

## 11 11 DEV CAN ID

|  | CAN ID |  |  |  |
|---|---|---|---|---|
| DEV Rev A | 由參數 09-19 來設定 |  |  |  |
| DEV Rev B/C | ID1 (SW2-1) | ID2 (SW2-2) | Node ID (M1) | Node ID (M2) |
| DEV Rev B/C | Off | Off | 1 | 2 |
| DEV Rev B/C | Off | On | 3 | 4 |
| DEV Rev B/C | On | Off | 5 | 6 |
| DEV Rev B/C | On | On | 7 | 8 |
| DEV ReV D+ | ID2 (SW2-2) | ID1 (SW2-1) | Node ID | Node ID (M2) |
| DEV ReV D+ | Off | Off | 1 | 2 |
| DEV ReV D+ | Off | On | 3 | 4 |
| DEV ReV D+ | On | Off | 5 | 6 |
| DEV ReV D+ | On | On | 7 | 8 |

<!-- page 58 -->

## 12 12 M0X OD

CANopen Object Dictionary of M0X drives.
- General communication objects
- PDO
  - PDO Setting
  - PDO Mapping
- Modbus Register 對應
- Multi-CMD 對應 (Multi-drive / Multi-drive Lite)

### 12.1 12.1 General communication objects

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1000h | Device type 設備類型 | 00h | Read Only | unsigned32 | 00000000h | 保留 |
| 1001h | Error register 錯誤暫存器 | 00h | Read Only | unsigned8 | 00h | ErrorRegister = error_reg_m0 |
| 1002h | Manufacturer status register 製造商狀態暫存器 | 00h | Read Only | unsigned32 | 00000007h | Motor State |
| 1003h | Pre-defined error field 預定義錯誤場 | 00h | Read/Write | unsigned8 | 00h | 表示歷史錯誤碼的數量<br>寫入 0 為清除歷史錯誤碼 |
| 1003h | Pre-defined error field 預定義錯誤場 | 01 ~ 10h | Read Only | unsigned32 | 00000000h | 歷史錯誤碼<br>Sub-Index 01h 為最新的錯誤碼<br>( alarm_m0 << 16 ) \| error_code |
| 1005h | COB-ID Sync message 同步報文 COB 標示符 | 00h | Read Only | unsigned32 | 00000080h<br>20000080h | 11Bits-ID : 00000080h<br>29Bits-ID : 20000080h |
| 1006h | Communication cycle period 同步通信循環周期（單位 us） | 00h | Read Only | unsigned32 | 00000000h | 保留 |
| 1007h | Synchronous windows length 同步窗口長度(單位 us) | 00h | Read Only | unsigned32 | 00000000h | 保留 |
| 1008h | Manufacturer device name 製造商設備名稱 | 00h | Read Only | String | "01-M1S-K010R" |  |
| 1009h | Manufacturer hardware version 製造商硬件版本 | 00h | Read Only | String | "1", "2", "3" | "1" = A 版, "2" = B 版, 依此類推 |
| 100Ah | Manufacturer software version 製造商軟件版本 | 00h | Read Only | String | "M01VDU1V0200b 2023120610 " |  |
| 100Ch | Guard time 守護時間（單位 ms） | 00h | Read Only | unsigned16 | 0000h | 保留 |

<!-- page 59 -->

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 100Dh | Life time factor 壽命因子（單位 ms） | 00h | Read Only | unsigned8 | 00h | 保留 |
| 1010h | Store parameters 保存參數 | 00h | Read Only | unsigned8 | 04h | 表示最大可支援的 Sub-Index |
| 1010h | Store parameters 保存參數 | 01 ~ 04h | Read Only | unsigned32 | 00000000h |  |
| 1011h | Restore default parameters 恢復默認參數 | 00h | Read Only | unsigned8 | 04h | 表示最大可支援的 Sub-Index |
| 1011h | Restore default parameters 恢復默認參數 | 01 ~ 04h | Read Only | unsigned32 | 00000000h |  |
| 1014h | COB-ID emergency 緊急報文 COB 標示符 | 00h | Read Only | unsigned32 | 00000080h + Node-ID<br>20000080h + Node-ID | 11Bits-ID : 00000080h + Node-ID<br>29Bits-ID : 20000080h + Node-ID |
| 1017h | Producer heartbeat time 生產者心跳時間間隔（單位 ms） | 00h | Read/Write | unsigne16 | 0000h | 初始數值 = 開機時從參數 09-29 讀取 |

### 12.2 12.2 PDO

#### 12.2.1 12.2.1 PDO Setting

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊參數<br>RPDO2 通訊參數<br>RPDO3 通訊參數<br>RPDO4 通訊參數 | 00h | Read Only | unsigned8 | 06h | 表示最大可支援的 Sub-Index |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊參數<br>RPDO2 通訊參數<br>RPDO3 通訊參數<br>RPDO4 通訊參數 | 01h | Read Only | unsigned32 | RPDO1 00000200h + Node-ID 20000200h + Node-ID<br>RPDO2 00000300h + Node-ID 20000300h + Node-ID<br>RPDO3 00000400h + Node-ID 20000400h + Node-ID<br>RPDO4 00000500h + Node-ID 20000500h + Node-ID | 此 PDO COB-ID<br>RPDO1 11Bits-ID : 00000200h + Node-ID 29Bits-ID : 20000200h + Node-ID<br>RPDO2 11Bits-ID : 00000300h + Node-ID 29Bits-ID : 20000300h + Node-ID<br>RPDO3 11Bits-ID : 00000400h + Node-ID 29Bits-ID : 20000400h + Node-ID<br>RPDO4 11Bits-ID : 00000500h + Node-ID 29Bits-ID : 20000500h + Node-ID |

<!-- page 60 -->

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊參數<br>RPDO2 通訊參數<br>RPDO3 通訊參數<br>RPDO4 通訊參數 | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Synchronous 同步：00 ~ F0h<br>Asynchronous 異步：FEh ~ FFh<br>上電初始值由參數 09-28 CANOpen RPDO Trigger Type 設定<br>0 : TransmissionType = FEh<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>其他: TransmissionType = FEh |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊參數<br>RPDO2 通訊參數<br>RPDO3 通訊參數<br>RPDO4 通訊參數 | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( 單位:0.1ms )<br>RPDO 中無功能 |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊參數<br>RPDO2 通訊參數<br>RPDO3 通訊參數<br>RPDO4 通訊參數 | 04h | Read Only | unsigned8 | 00h | 保留 |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊參數<br>RPDO2 通訊參數<br>RPDO3 通訊參數<br>RPDO4 通訊參數 | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( 單位: 1ms )<br>RPDO 中無功能 |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊參數<br>RPDO2 通訊參數<br>RPDO3 通訊參數<br>RPDO4 通訊參數 | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 00h | Read Only | unsigned8 | 06h | 表示最大可支援的 Sub-Index |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 01h | Read Only | unsigned32 | TPDO1 00000180h + Node-ID 20000180h + Node-ID<br>TPDO2 00000280h + Node-ID 20000280h + Node-ID<br>TPDO3 00000380h + Node-ID 20000380h + Node-ID<br>TPDO4 00000480h + Node-ID 20000480h + Node-ID | 此 PDO COB-ID<br>TPDO1 11Bits-ID : 00000180h + Node-ID 29Bits-ID : 20000180h + Node-ID<br>TPDO2 11Bits-ID : 00000280h + Node-ID 29Bits-ID : 20000280h + Node-ID<br>TPDO3 11Bits-ID : 00000380h + Node-ID 29Bits-ID : 20000380h + Node-ID<br>TPDO4 11Bits-ID : 00000480h + Node-ID 29Bits-ID : 20000480h + Node-ID |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Acyclic synchronous 非循環同步: 0<br>Cyclic synchronous 循環同步: 01h ~ F0h<br>Asynchronous 異步製造商特定事件: FEh<br>Asynchronous 異步設備子協議特定事件: FFh<br>上電初始值由參數 09-27 CANOpen TPDO Trigger Type 設定<br>0 : TransmissionType = FEh ( TPDOn 在收到 RPDOn 後傳送 ) |

<!-- page 61 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 02h | Read/Write | unsigned8 | FEh | 1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>5 : TransmissionType = FEh ( TPDO 在收到 RPDO1 後傳送 )<br>6 : TransmissionType = FEh ( TPDO 在收到 RPDO2 後傳送 )<br>7 : TransmissionType = FEh ( TPDO 在收到 RPDO3 後傳送 )<br>8 : TransmissionType = FEh ( TPDO 在收到 RPDO4 後傳送 )<br>9 : TransmissionType = FFh; EventTime = 10<br>10 : TransmissionType = FFh; EventTime = 25<br>11 : TransmissionType = FFh; EventTime = 50<br>12 : TransmissionType = FFh; EventTime = 100<br>13 : TransmissionType = FFh; EventTime = 250<br>14: TransmissionType = FFh; EventTime = 500<br>15 : TransmissionType = FFh; EventTime = 1000 |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( 單位:0.1us ) |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 04h | Read Only | unsigned8 | 00h | 保留 |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( 單位: 1ms ) |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |

#### 12.2.2 PDO Mapping

上電時 PDO Mapping 依照 Control Mode 跟 09-26 來決定 Mapping 方式 ( 參考 Dexmart PDO Mapping )

上電後可透過 SDO 依照需求修改 PDO Mapping。

### 12.3 Modbus Register 對應

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 3000h | Dynamic Data | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3000h | Dynamic Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h 對應 Data1 ( Modbus Address 0x0000 ) |
| 3001h | 參數 EEP: 01-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |

<!-- page 62 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 3001h | 參數 EEP: 01-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 01-01 ( Modbus Address 0x0100 ) |
| 3002h | 參數 EEP: 02-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3002h | 參數 EEP: 02-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 02-01 ( Modbus Address 0x0200 ) |
| 3003h | 參數 EEP: 03-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3003h | 參數 EEP: 03-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 03-01 ( Modbus Address 0x0300 ) |
| 3004h | 參數 EEP: 04-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3004h | 參數 EEP: 04-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 04-01 ( Modbus Address 0x0400 ) |
| 3005h | 參數 EEP: 05-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3005h | 參數 EEP: 05-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 05-01 ( Modbus Address 0x0500 ) |
| 3006h | 參數 EEP: 06-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3006h | 參數 EEP: 06-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 06-01 ( Modbus Address 0x0600 ) |
| 3007h | 參數 EEP: 07-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3007h | 參數 EEP: 07-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 07-01 ( Modbus Address 0x0700 ) |
| 3008h | 參數 EEP: 08-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3008h | 參數 EEP: 08-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 08-01 ( Modbus Address 0x0800 ) |
| 3009h | 參數 EEP: 09-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3009h | 參數 EEP: 09-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 09-01 ( Modbus Address 0x0900 ) |
| 300Ah | 維修命令 | 00h | Write Only | unsigned16 | 0000h<br>0022h<br>0026h<br>0027h | 0000h = Alarm Reset<br>0022h = Alarm History Reset<br>0026h = Com Error History Reset<br>0027h = Configuration |
| 3014h | Net-IO | 00h | Read/Write | unsigned16 | 0000h | Net-IO X 狀態 |
| 3033h | Alarm 履歷 | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3033h | Alarm 履歷 | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h 對應 Data1 ( Modbus Address 0x3300 ) |
| 303Dh | 參數 RAM: 01-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 303Dh | 參數 RAM: 01-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 01-01 ( Modbus Address 0x3D00 ) |
| 303Eh | 參數 RAM: 02-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |

<!-- page 63 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 303Eh | 參數 RAM: 02-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 02-01 ( Modbus Address 0x3E00 ) |
| 303Fh | 參數 RAM: 03-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 303Fh | 參數 RAM: 03-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 03-01 ( Modbus Address 0x3F00 ) |
| 3040h | 參數 RAM: 04-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3040h | 參數 RAM: 04-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 04-01 ( Modbus Address 0x4000 ) |
| 3041h | 參數 RAM: 05-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3041h | 參數 RAM: 05-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 05-01 ( Modbus Address 0x4100 ) |
| 3042h | 參數 RAM: 06-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3042h | 參數 RAM: 06-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 06-01 ( Modbus Address 0x4200 ) |
| 3043h | 參數 RAM: 07-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3043h | 參數 RAM: 07-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 07-01 ( Modbus Address 0x4300 ) |
| 3044h | 參數 RAM: 08-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3044h | 參數 RAM: 08-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 08-01 ( Modbus Address 0x4400 ) |
| 3045h | 參數 RAM: 09-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3045h | 參數 RAM: 09-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 09-01 ( Modbus Address 0x4500 ) |
| 3046h | M1 : Monitor Data | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3046h | M1 : Monitor Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h 對應 Data1 ( Modbus Address 0x4600 ) |
| 304Ah | M2 : Monitor Data | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 304Ah | M2 : Monitor Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h 對應 Data1 ( Modbus Address 0x4A00 ) |
| 3048h | 通訊 ( RS232, RS485 ) 錯誤碼履歷 | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3048h | 通訊 ( RS232, RS485 ) 錯誤碼履歷 | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h 對應 Data1 ( Modbus Address 0x4800 ) |

### 12.4 Multi-CMD 對應 (Multi-drive / Multi-drive Lite)

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 3051h | Multi-Drive: M1 | 00h | Read Only | unsigned8 | 03h | 表示最大可支援的 Sub-Index |

<!-- page 64 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 3051h | Multi-Drive: M1 | 01h | Write Only | signed16 | 0000h | M1: MultiDrive CMD |
| 3051h | Multi-Drive: M1 | 02h | Write Only | signed16 | 0000h | M1: MultiDrive Data1 |
| 3051h | Multi-Drive: M1 | 03h | Write Only | signed16 | 0000h | M1: MultiDrive Data2 |
| 305Bh | Multi-Drive Lite: M1 | 00h | Read Only | unsigned8 | 02h | 表示最大可支援的 Sub-Index |
| 305Bh | Multi-Drive Lite: M1 | 01h | Write Only | signed16 | 0000h | M1: MultiDrive-Lite CMD |
| 305Bh | Multi-Drive Lite: M1 | 02h | Write Only | signed16 | 0000h | M1: MultiDrive-Lite Data |

<!-- page 65 -->
## 13 BVP OD

CANopen Object Dictionary of BVP drives.
- General communication objects
- PDO
  - PDO Setting
  - PDO Mapping
    - The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 0
    - The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 1
- Modbus Register Mapping
- Multi-CMD Mapping (Multi-drive / Multi-drive Lite)

### 13.1 General communication objects

| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1000h | Device type | 00h | Read Only | unsigned32 | 00000000h | Reserved. |
| 1001h | Error register | 00h | Read Only | unsigned8 | 00h | ErrorRegister = error_reg_m0 \| error_reg_m1<br>(error_reg_m1 is reserved for BVP) |
| 1002h | Manufacturer status register | 00h | Read Only | unsigned32 | 00000707h | Byte0 = Motor State M1, Byte1 = Motor State M2<br>(Motor State M2 is reserved for BVP) |
| 1003h | Pre-defined error field | 00h | Read/Write | unsigned8 | 00h | The count of alarm history. Write a zero will clear the alarm history. |
| 1003h | Pre-defined error field | 01 ~ 10h | Read Only | unsigned32 | 00000000h | Alarm history<br>Sub-Index 01h is the latest alarm history.<br>( alarm_m1 << 24 ) \| ( alarm_m0 << 16 ) \| error_code |
| 1005h | COB-ID Sync message | 00h | Read Only | unsigned32 | 00000080h<br>20000080h | 11Bits-ID : 00000080h<br>29Bits-ID : 20000080h |
| 1006h | Communication cycle period (unit:us) | 00h | Read Only | unsigned32 | 00000000h | Reserved. |
| 1007h | Synchronous windows length (unit:us) | 00h | Read Only | unsigned32 | 00000000h | Reserved |
| 1008h | Manufacturer device name | 00h | Read Only | String | "BVPC-F190CE" | Model name of the product. |
| 1009h | Manufacturer hardware version | 00h | Read Only | String | "1", "2", "3" | "1" = Rev A, "2" = Rev B, so on… |

<!-- page 66 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 100Ah | Manufacturer software version | 00h | Read Only | String | "J06VDU1V0203b 2024091810 " | The firmware version. |
| 100Ch | Guard time (unit:ms) | 00h | Read Only | unsigned16 | 0000h | Reserved |
| 100Dh | Life time factor (unit:ms) | 00h | Read Only | unsigned8 | 00h | Reserved |
| 1010h | Store parameters | 00h | Read Only | unsigned8 | 04h | Number of Entries. The highest Sub-Index supported. |
| 1010h | Store parameters | 01 ~ 04h | Read Only | unsigned32 | 00000000h |  |
| 1011h | Restore default parameters | 00h | Read Only | unsigned8 | 04h | Number of Entries. The highest Sub-Index supported. |
| 1011h | Restore default parameters | 01 ~ 04h | Read Only | unsigned32 | 00000000h |  |
| 1014h | COB-ID emergency | 00h | Read Only | unsigned32 | 00000080h + Node-ID<br>20000080h + Node-ID | 11Bits-ID : 00000080h + Node-ID<br>29Bits-ID : 20000080h + Node-ID |
| 1017h | Producer heartbeat time (unit:ms) | 00h | Read/Write | unsigne16 | 0000h | Default = the value of parameter 09-29 when power on. |

### 13.2 PDO

#### 13.2.1 PDO Setting

| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 parameter<br>RPDO2 parameter<br>RPDO3 parameter<br>RPDO4 parameter | 00h | Read Only | unsigned8 | 06h | Number of Entries. The highest Sub-Index supported. |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 parameter<br>RPDO2 parameter<br>RPDO3 parameter<br>RPDO4 parameter | 01h | Read Only | unsigned32 | RPDO1 00000200h + Node-ID<br>20000200h + Node-ID<br>RPDO2 00000300h + Node-ID<br>20000300h + Node-ID<br>RPDO3 00000400h + Node-ID<br>20000400h + Node-ID<br>RPDO4 00000500h + Node-ID | For this PDO COB-ID<br>RPDO1 11Bits-ID : 00000200h + Node-ID<br>29Bits-ID : 20000200h + Node-ID<br>RPDO2 11Bits-ID : 00000300h + Node-ID<br>29Bits-ID : 20000300h + Node-ID<br>RPDO3 11Bits-ID : 00000400h + Node-ID<br>29Bits-ID : 20000400h + Node-ID<br>RPDO4 11Bits-ID : 00000500h + Node-ID<br>29Bits-ID : 20000500h + Node-ID |

<!-- page 67 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 parameter<br>RPDO2 parameter<br>RPDO3 parameter<br>RPDO4 parameter | 01h | Read Only | unsigned32 | 20000500h + Node-ID |  |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 parameter<br>RPDO2 parameter<br>RPDO3 parameter<br>RPDO4 parameter | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Synchronous：00 ~ F0h<br>Asynchronous：FEh ~ FFh<br>Power on default is set by parameter 09-28 CANOpen RPDO Trigger Type<br>0 : TransmissionType = FEh<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>other: TransmissionType = FEh |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 parameter<br>RPDO2 parameter<br>RPDO3 parameter<br>RPDO4 parameter | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( unit:0.1us )<br>No use for RPDO |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 parameter<br>RPDO2 parameter<br>RPDO3 parameter<br>RPDO4 parameter | 04h | Read Only | unsigned8 | 00h | Reserved. |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 parameter<br>RPDO2 parameter<br>RPDO3 parameter<br>RPDO4 parameter | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( unit: 1ms )<br>No use for RPDO |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 parameter<br>RPDO2 parameter<br>RPDO3 parameter<br>RPDO4 parameter | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 parameter<br>TPDO2 parameter<br>TPDO3 parameter<br>TPDO4 parameter | 00h | Read Only | unsigned8 | 06h | Number of Entries. The highest Sub-Index supported. |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 parameter<br>TPDO2 parameter<br>TPDO3 parameter<br>TPDO4 parameter | 01h | Read Only | unsigned32 | TPDO1 00000180h + Node-ID<br>20000180h + Node-ID<br>TPDO2 00000280h + Node-ID<br>20000280h + Node-ID<br>TPDO3 00000380h + Node-ID<br>20000380h + Node-ID<br>TPDO4 00000480h + Node-ID<br>20000480h + Node-ID | For this PDO COB-ID<br>TPDO1 11Bits-ID : 00000180h + Node-ID<br>29Bits-ID : 20000180h + Node-ID<br>TPDO2 11Bits-ID : 00000280h + Node-ID<br>29Bits-ID : 20000280h + Node-ID<br>TPDO3 11Bits-ID : 00000380h + Node-ID<br>29Bits-ID : 20000380h + Node-ID<br>TPDO4 11Bits-ID : 00000480h + Node-ID<br>29Bits-ID : 20000480h + Node-ID |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 parameter<br>TPDO2 parameter<br>TPDO3 parameter<br>TPDO4 parameter | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Acyclic synchronous: 0<br>Cyclic synchronous: 01h ~ F0h<br>Asynchronous Manufacturer-Specific Event: FEh<br>Asynchronous Device Sub-Protocol Specific Event: FFh |

<!-- page 68 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 parameter<br>TPDO2 parameter<br>TPDO3 parameter<br>TPDO4 parameter | 02h | Read/Write | unsigned8 | FEh | Power on default is set by parameter 09-27 CANOpen TPDO Trigger Type<br>0 : TransmissionType = FEh ( TPDOn is sent after RPDOn received )<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>5 : TransmissionType = FEh ( TPDO is sent after RPDO1 received )<br>6 : TransmissionType = FEh ( TPDO is sent after RPDO2 received )<br>7 : TransmissionType = FEh ( TPDO is sent after RPDO3 received )<br>8 : TransmissionType = FEh ( TPDO is sent after RPDO4 received )<br>9 : TransmissionType = FFh; EventTime = 10<br>10 : TransmissionType = FFh; EventTime = 25<br>11 : TransmissionType = FFh; EventTime = 50<br>12 : TransmissionType = FFh; EventTime = 100<br>13 : TransmissionType = FFh; EventTime = 250<br>14: TransmissionType = FFh; EventTime = 500<br>15 : TransmissionType = FFh; EventTime = 1000 |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 parameter<br>TPDO2 parameter<br>TPDO3 parameter<br>TPDO4 parameter | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( unit:0.1ms ) |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 parameter<br>TPDO2 parameter<br>TPDO3 parameter<br>TPDO4 parameter | 04h | Read Only | unsigned8 | 00h | Reserved. |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 parameter<br>TPDO2 parameter<br>TPDO3 parameter<br>TPDO4 parameter | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( unit: 1ms ) |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 parameter<br>TPDO2 parameter<br>TPDO3 parameter<br>TPDO4 parameter | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |

#### 13.2.2 PDO Mapping

The PDO Mapping default is set by parameter 09-26 CANopen PDO Mapping when power on.

It can then set by SDO depends on the requirements.

#### 13.2.2.1 The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 0

| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 03h | Number of Entries. The highest Sub-Index supported. |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 30510108h | Index = 3051h, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive CMD |
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 30510210h | Index = 3051h, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive Data1 |

<!-- page 69 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 30510310h | Index = 3051h, Sub-Index = 03h, Size = 16Bits, M1: MultiDrive Data2 |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 00h | Read/Write | unsigned8 | 00h | Reserved for BVP. Number of Entries. The highest Sub-Index supported. |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 01h | Read/Write | unsigned32 | 30520108h | Reserved for BVP. Index = 3052h, Sub-Index = 01h, Size = 8Bits, M2: MultiDrive CMD |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 02h | Read/Write | unsigned32 | 30520210h | Reserved for BVP. Index = 3052h, Sub-Index = 02h, Size = 16Bits, M2: MultiDrive Data1 |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 03h | Read/Write | unsigned32 | 30520310h | Reserved for BVP. Index = 3052h, Sub-Index = 03h, Size = 16Bits, M2: MultiDrive Data2 |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | Number of Entries. The highest Sub-Index supported. |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits, Net-IO |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits, M1: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 303F1110h | Reserved for BVP. Index = 303Fh, Sub-Index = 11h, Size = 16Bits, M2: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 02h | Number of Entries. The highest Sub-Index supported. |

<!-- page 70 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 305C0108h | Reserved for BVP. Index = 305Ch, Sub-Index = 01h, Size = 8Bits, M2: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 305C0210h | Reserved for BVP. Index = 305Ch, Sub-Index = 02h, Size = 16Bits, M2: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | Number of Entries. The highest Sub-Index supported. |
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 30460108h | Index = 3046h, Sub-Index = 01h, Size = 8Bits, M1: Motor State |
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 30460208h | Index = 3046h, Sub-Index = 02h, Size = 8Bits, M1: Alarm Code |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 30460510h | Index = 3046h, Sub-Index = 05h, Size = 16Bits, M1: Current Speed |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 30461610h | Index = 3046h, Sub-Index = 16h, Size = 16Bits, M1: Current Encoder Index |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 30461710h | Index = 3046h, Sub-Index = 17h, Size = 16Bits, M1: Current Encoder Pos |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 00h | Read/Write | unsigned8 | 00h | Reserved for BVP. Number of Entries. The highest Sub-Index supported. |
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 01h | Read/Write | unsigned32 | 304A0108h | Reserved for BVP. Index = 304Ah, Sub-Index = 01h, Size = 8Bits, M2: Motor State |
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 02h | Read/Write | unsigned32 | 304A0208h | Reserved for BVP. Index = 304Ah, Sub-Index = 02h, Size = 8Bits, M2: Alarm Code |
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 03h | Read/Write | unsigned32 | 304A0510h | Reserved for BVP. Index = 304Ah, Sub-Index = 05h, Size = 16Bits, M2: Current Speed |
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 04h | Read/Write | unsigned32 | 304A1610h | Reserved for BVP. Index = 304Ah, Sub-Index = 16h, Size = 16Bits, M2: Current Encoder Index |

<!-- page 71 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 05h | Read/Write | unsigned32 | 304A1710h | Reserved for BVP. Index = 304Ah, Sub-Index = 17h, Size = 16Bits, M2: Current Encoder Pos |
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | Number of Entries. The highest Sub-Index supported. |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 30460910h | Index = 3046h, Sub-Index = 09h, Size = 16Bits, M1: Duty |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits, M1: Shunt I |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 304A0910h | Reserved for BVP. Index = 304Ah, Sub-Index = 09h, Size = 16Bits, M2: Duty |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 304A0A10h | Reserved for BVP. Index = 304Ah, Sub-Index = 0Ah, Size = 16Bits, M2: Shunt I |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 05h | Number of Entries. The highest Sub-Index supported. |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 30460810h | Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 30460608h | Index = 3046h, Sub-Index = 06h, Size = 8Bits, XIN |
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 30461208h | Index = 3046h, Sub-Index = 12h, Size = 8Bits, YOUT |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 30460E10h | Index = 3046h, Sub-Index = 0Eh, Size = 16Bits, A0X |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 30460F10h | Index = 3046h, Sub-Index = 0Fh, Size = 16Bits, A1X |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

#### 13.2.2.2 The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 1

| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 02h | Number of Entries. The highest Sub-Index supported. |

<!-- page 72 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive-Lite Data |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 00h | Read/Write | unsigned8 | 00h | Reserved for BVP. Number of Entries. The highest Sub-Index supported. |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 01h | Read/Write | unsigned32 | 305C0108h | Reserved for BVP. Index = 305Ch, Sub-Index = 01h, Size = 8Bits, M2: MultiDrive-Lite CMD |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 02h | Read/Write | unsigned32 | 305C0210h | Reserved for BVP. Index = 305Ch, Sub-Index = 02h, Size = 16Bits, M2: MultiDrive-Lite Data |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | Number of Entries. The highest Sub-Index supported. |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits, Net-IO |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits, M1: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 303F1110h | Reserved for BVP. Index = 303Fh, Sub-Index = 11h, Size = 16Bits, M2: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 73 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 02h | Number of Entries. The highest Sub-Index supported. |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 305C0108h | Reserved for BVP. Index = 305Ch, Sub-Index = 01h, Size = 8Bits, M2: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 305C0210h | Reserved for BVP. Index = 305Ch, Sub-Index = 02h, Size = 16Bits, M2: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | Number of Entries. The highest Sub-Index supported. |
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 30460108h | Index = 3046h, Sub-Index = 01h, Size = 8Bits, M1: Motor State |
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 30460208h | Index = 3046h, Sub-Index = 02h, Size = 8Bits, M1: Alarm Code |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 30460510h | Index = 3046h, Sub-Index = 05h, Size = 16Bits, M1: Current Speed |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits, M1: Shunt I |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 30461310h | Index = 3046h, Sub-Index = 13h, Size = 16Bits, M1: Hall Cnt |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 00h | Read/Write | unsigned8 | 00h | Reserved for BVP. Number of Entries. The highest Sub-Index supported. |
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 01h | Read/Write | unsigned32 | 304A0108h | Reserved for BVP. Index = 304Ah, Sub-Index = 01h, Size = 8Bits, M2: Motor State |
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 02h | Read/Write | unsigned32 | 304A0208h | Reserved for BVP. Index = 304Ah, Sub-Index = 02h, Size = 8Bits, M2: Alarm Code |
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 03h | Read/Write | unsigned32 | 304A0510h | Reserved for BVP. Index = 304Ah, Sub-Index = 05h, Size = 16Bits, M2: Current Speed |
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 04h | Read/Write | unsigned32 | 304A0A10h | Reserved for BVP. Index = 304Ah, Sub-Index = 0Ah, Size = 16Bits, M2: Shunt I |

<!-- page 74 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 05h | Read/Write | unsigned32 | 304A1310h | Reserved for BVP. Index = 304Ah, Sub-Index = 13h, Size = 16Bits, M2: Hall Cnt |
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | Number of Entries. The highest Sub-Index supported. |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 30460910h | Index = 3046h, Sub-Index = 09h, Size = 16Bits, M1: Duty |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits, M1: Shunt I |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 304A0910h | Reserved for BVP. Index = 304Ah, Sub-Index = 09h, Size = 16Bits, M2: Duty |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 304A0A10h | Reserved for BVP. Index = 304Ah, Sub-Index = 0Ah, Size = 16Bits, M2: Shunt I |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 05h | Number of Entries. The highest Sub-Index supported. |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 30460810h | Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 30460608h | Index = 3046h, Sub-Index = 06h, Size = 8Bits, XIN |
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 30461208h | Index = 3046h, Sub-Index = 12h, Size = 8Bits, YOUT |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 30460E10h | Index = 3046h, Sub-Index = 0Eh, Size = 16Bits, A0X |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 30460F10h | Index = 3046h, Sub-Index = 0Fh, Size = 16Bits, A1X |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 75 -->
### 13.3 Modbus Register Mapping

| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 3000h | Dynamic Data | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3000h | Dynamic Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h map to Data1 ( Modbus Address 0x0000 ) |
| 3001h | Parameter EEP: 01-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3001h | Parameter EEP: 01-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 01-01 ( Modbus Address 0x0100 ) |
| 3002h | Parameter EEP: 02-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3002h | Parameter EEP: 02-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 02-01 ( Modbus Address 0x0200 ) |
| 3003h | Parameter EEP: 03-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3003h | Parameter EEP: 03-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 03-01 ( Modbus Address 0x0300 ) |
| 3004h | Parameter EEP: 04-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3004h | Parameter EEP: 04-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 04-01 ( Modbus Address 0x0400 ) |
| 3005h | Parameter EEP: 05-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3005h | Parameter EEP: 05-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 05-01 ( Modbus Address 0x0500 ) |
| 3006h | Parameter EEP: 06-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3006h | Parameter EEP: 06-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 06-01 ( Modbus Address 0x0600 ) |
| 3007h | Parameter EEP: 07-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3007h | Parameter EEP: 07-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 07-01 ( Modbus Address 0x0700 ) |
| 3008h | Parameter EEP: 08-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3008h | Parameter EEP: 08-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 08-01 ( Modbus Address 0x0800 ) |
| 3009h | Parameter EEP: 09-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3009h | Parameter EEP: 09-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 09-01 ( Modbus Address 0x0900 ) |

<!-- page 76 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 300Ah | Maintenance Command | 00h | Write Only | unsigned16 | 0000h<br>0022h<br>0026h<br>0027h | 0000h = Alarm Reset<br>0022h = Alarm History Reset<br>0026h = Com Error History Reset<br>0027h = Configuration |
| 3014h | Net-IO | 00h | Read/Write | unsigned16 | 0000h | Net-IO X status |
| 3033h | Alarm History | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3033h | Alarm History | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h map to Data1 ( Modbus Address 0x3300 ) |
| 303Dh | Parameter RAM: 01-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 303Dh | Parameter RAM: 01-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 01-01 ( Modbus Address 0x3D00 ) |
| 303Eh | Parameter RAM: 02-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 303Eh | Parameter RAM: 02-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 02-01 ( Modbus Address 0x3E00 ) |
| 303Fh | Parameter RAM: 03-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 303Fh | Parameter RAM: 03-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 03-01 ( Modbus Address 0x3F00 ) |
| 3040h | Parameter RAM: 04-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3040h | Parameter RAM: 04-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 04-01 ( Modbus Address 0x4000 ) |
| 3041h | Parameter RAM: 05-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3041h | Parameter RAM: 05-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 05-01 ( Modbus Address 0x4100 ) |
| 3042h | Parameter RAM: 06-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3042h | Parameter RAM: 06-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 06-01 ( Modbus Address 0x4200 ) |
| 3043h | Parameter RAM: 07-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3043h | Parameter RAM: 07-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 07-01 ( Modbus Address 0x4300 ) |
| 3044h | Parameter RAM: 08-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3044h | Parameter RAM: 08-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 08-01 ( Modbus Address 0x4400 ) |
| 3045h | Parameter RAM: 09-XX | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |

<!-- page 77 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 3045h | Parameter RAM: 09-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 09-01 ( Modbus Address 0x4500 ) |
| 3046h | M1 : Monitor Data | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3046h | M1 : Monitor Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h map to Data1 ( Modbus Address 0x4600 ) |
| 304Ah | M2 : Monitor Data<br>Reserved for BVP. | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 304Ah | M2 : Monitor Data<br>Reserved for BVP. | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h map to Data1 ( Modbus Address 0x4A00 ) |
| 3048h | COMM ( RS232, RS485 ) Error History | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3048h | COMM ( RS232, RS485 ) Error History | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h map to Data1 ( Modbus Address 0x4800 ) |

### 13.4 Multi-CMD Mapping (Multi-drive / Multi-drive Lite)

| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 3051h | Multi-Drive: M1 | 00h | Read Only | unsigned8 | 03h | Number of Entries. The highest Sub-Index supported. |
| 3051h | Multi-Drive: M1 | 01h | Write Only | signed16 | 0000h | M1: MultiDrive CMD |
| 3051h | Multi-Drive: M1 | 02h | Write Only | signed16 | 0000h | M1: MultiDrive Data1 |
| 3051h | Multi-Drive: M1 | 03h | Write Only | signed16 | 0000h | M1: MultiDrive Data2 |
| 3052h | Multi-Drive: M2<br>Reserved for BVP. | 00h | Read Only | unsigned8 | 03h | Number of Entries. The highest Sub-Index supported. |
| 3052h | Multi-Drive: M2<br>Reserved for BVP. | 01h | Write Only | signed16 | 0000h | M2: MultiDrive CMD |
| 3052h | Multi-Drive: M2<br>Reserved for BVP. | 02h | Write Only | signed16 | 0000h | M2: MultiDrive Data1 |
| 3052h | Multi-Drive: M2<br>Reserved for BVP. | 03h | Write Only | signed16 | 0000h | M2: MultiDrive Data2 |
| 305Bh | Multi-Drive Lite: M1 | 00h | Read Only | unsigned8 | 02h | Number of Entries. The highest Sub-Index supported. |
| 305Bh | Multi-Drive Lite: M1 | 01h | Write Only | signed16 | 0000h | M1: MultiDrive-Lite CMD |
| 305Bh | Multi-Drive Lite: M1 | 02h | Write Only | signed16 | 0000h | M1: MultiDrive-Lite Data |
| 305Ch | Multi-Drive Lite: M2<br>Reserved for BVP. | 00h | Read Only | unsigned8 | 02h | Number of Entries. The highest Sub-Index supported. |
| 305Ch | Multi-Drive Lite: M2<br>Reserved for BVP. | 01h | Write Only | signed16 | 0000h | M2: MultiDrive-Lite CMD |
| 305Ch | Multi-Drive Lite: M2<br>Reserved for BVP. | 02h | Write Only | signed16 | 0000h | M2: MultiDrive-Lite Data |

<!-- page 78 -->
## 14 OMSX OD

CANopen Object Dictionary of OMSX drives.
- General communication objects
- PDO
  - PDO Setting
  - PDO Mapping
    - 當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時, PDO Mapping 如下
    - 當參數 09-26 CANOpen PDO Mapping 選擇 = 1 時, PDO Mapping 如下
- Modbus Register 對應
- Multi-CMD 對應 (Multi-drive / Multi-drive Lite)

### 14.1 General communication objects

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1000h | Device type 設備類型 | 00h | Read Only | unsigned32 | 00000000h | 保留 |
| 1001h | Error register 錯誤暫存器 | 00h | Read Only | unsigned8 | 00h | ErrorRegister = error_reg_m0 |
| 1002h | Manufacturer status register 製造商狀態暫存器 | 00h | Read Only | unsigned32 | 00000007h | Motor State |
| 1003h | Pre-defined error field 預定義錯誤場 | 00h | Read/Write | unsigned8 | 00h | 表示歷史錯誤碼的數量<br>寫入 0 為清除歷史錯誤碼 |
| 1003h | Pre-defined error field 預定義錯誤場 | 01 ~ 10h | Read Only | unsigned32 | 00000000h | 歷史錯誤碼<br>Sub-Index 01h 為最新的錯誤碼<br>( alarm_m0 << 16 ) \| error_code |
| 1005h | COB-ID Sync message 同步報文 COB 標示符 | 00h | Read Only | unsigned32 | 00000080h<br>20000080h | 11Bits-ID : 00000080h<br>29Bits-ID : 20000080h |
| 1006h | Communication cycle period 同步通信循環周期（單位 us） | 00h | Read Only | unsigned32 | 00000000h | 保留 |
| 1007h | Synchronous windows length 同步窗口長度(單位 us) | 00h | Read Only | unsigned32 | 00000000h | 保留 |
| 1008h | Manufacturer device name 製造商設備名稱 | 00h | Read Only | String | "01-OMS1C-N010RE" |  |
| 1009h | Manufacturer hardware version 製造商硬件版本 | 00h | Read Only | String | "1", "2", "3" | "1" = A 版, "2" = B 版, 依此類推 |
| 100Ah | Manufacturer software version 製造商軟件版本 | 00h | Read Only | String | "OMS1MD1V0100b 2025081910 " |  |

<!-- page 79 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 100Ch | Guard time 守護時間（單位 ms） | 00h | Read Only | unsigned16 | 0000h | 保留 |
| 100Dh | Life time factor 壽命因子（單位 ms） | 00h | Read Only | unsigned8 | 00h | 保留 |
| 1010h | Store parameters 保存參數 | 00h | Read Only | unsigned8 | 04h | 表示最大可支援的 Sub-Index |
| 1010h | Store parameters 保存参數 | 01 ~ 04h | Read Only | unsigned32 | 00000000h |  |
| 1011h | Restore default parameters 恢復默認参数 | 00h | Read Only | unsigned8 | 04h | 表示最大可支援的 Sub-Index |
| 1011h | Restore default parameters 恢復默認参数 | 01 ~ 04h | Read Only | unsigned32 | 00000000h |  |
| 1014h | COB-ID emergency 緊急報文 COB 標示符 | 00h | Read Only | unsigned32 | 00000080h + Node-ID<br>20000080h + Node-ID | 11Bits-ID : 00000080h + Node-ID<br>29Bits-ID : 20000080h + Node-ID |
| 1017h | Producer heartbeat time 生產者心跳時間間隔（單位 ms） | 00h | Read/Write | unsigne16 | 0000h | 初始數值 = 開機時從參數 09-29 讀取 |

### 14.2 PDO

#### 14.2.1 PDO Setting

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊参數<br>RPDO2 通訊参數<br>RPDO3 通訊参數<br>RPDO4 通訊参數 | 00h | Read Only | unsigned8 | 06h | 表示最大可支援的 Sub-Index |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊参數<br>RPDO2 通訊参數<br>RPDO3 通訊参數<br>RPDO4 通訊参數 | 01h | Read Only | unsigned32 | RPDO1 00000200h + Node-ID<br>20000200h + Node-ID<br>RPDO2 00000300h + Node-ID<br>20000300h + Node-ID<br>RPDO3 00000400h + Node-ID<br>20000400h + Node-ID<br>RPDO4 | 此 PDO COB-ID<br>RPDO1 11Bits-ID : 00000200h + Node-ID<br>29Bits-ID : 20000200h + Node-ID<br>RPDO2 11Bits-ID : 00000300h + Node-ID<br>29Bits-ID : 20000300h + Node-ID<br>RPDO3 11Bits-ID : 00000400h + Node-ID<br>29Bits-ID : 20000400h + Node-ID<br>RPDO4 11Bits-ID : 00000500h + Node-ID<br>29Bits-ID : 20000500h + Node-ID |

<!-- page 80 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊参數<br>RPDO2 通訊参數<br>RPDO3 通訊参數<br>RPDO4 通訊参數 | 01h | Read Only | unsigned32 | 00000500h + Node-ID<br>20000500h + Node-ID |  |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊参數<br>RPDO2 通訊参數<br>RPDO3 通訊参數<br>RPDO4 通訊参數 | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Synchronous 同步：00 ~ F0h<br>Asynchronous 異步：FEh ~ FFh<br>上電初始值由參數 09-28 CANOpen RPDO Trigger Type 設定<br>0 : TransmissionType = FEh<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>其他: TransmissionType = FEh |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊参數<br>RPDO2 通訊参數<br>RPDO3 通訊参數<br>RPDO4 通訊参數 | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( 單位:0.1ms )<br>RPDO 中無功能 |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊参數<br>RPDO2 通訊参數<br>RPDO3 通訊参數<br>RPDO4 通訊参數 | 04h | Read Only | unsigned8 | 00h | 保留 |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊参數<br>RPDO2 通訊参數<br>RPDO3 通訊参數<br>RPDO4 通訊参數 | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( 單位: 1ms )<br>RPDO 中無功能 |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 通訊参數<br>RPDO2 通訊参數<br>RPDO3 通訊参數<br>RPDO4 通訊参數 | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊参數<br>TPDO2 通訊参數<br>TPDO3 通訊参數<br>TPDO4 通訊参數 | 00h | Read Only | unsigned8 | 06h | 表示最大可支援的 Sub-Index |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊参數<br>TPDO2 通訊参數<br>TPDO3 通訊参數<br>TPDO4 通訊参數 | 01h | Read Only | unsigned32 | TPDO1 00000180h + Node-ID<br>20000180h + Node-ID<br>TPDO2 00000280h + Node-ID<br>20000280h + Node-ID<br>TPDO3 00000380h + Node-ID<br>20000380h + Node-ID<br>TPDO4 00000480h + Node-ID<br>20000480h + Node-ID | 此 PDO COB-ID<br>TPDO1 11Bits-ID : 00000180h + Node-ID<br>29Bits-ID : 20000180h + Node-ID<br>TPDO2 11Bits-ID : 00000280h + Node-ID<br>29Bits-ID : 20000280h + Node-ID<br>TPDO3 11Bits-ID : 00000380h + Node-ID<br>29Bits-ID : 20000380h + Node-ID<br>TPDO4 11Bits-ID : 00000480h + Node-ID<br>29Bits-ID : 20000480h + Node-ID |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊参數<br>TPDO2 通訊参數<br>TPDO3 通訊参數<br>TPDO4 通訊参數 | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Acyclic synchronous 非循環同步: 0<br>Cyclic synchronous 循環同步: 01h ~ F0h<br>Asynchronous 異步製造商特定事件: FEh<br>Asynchronous 異步設備子協議特定事件: FFh |

<!-- page 81 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 02h | Read/Write | unsigned8 | FEh | 上電初始值由參數 09-27 CANOpen TPDO Trigger Type 設定<br>0 : TransmissionType = FEh ( TPDOn 在收到 RPDOn 後傳送 )<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>5 : TransmissionType = FEh ( TPDO 在收到 RPDO1 後傳送 )<br>6 : TransmissionType = FEh ( TPDO 在收到 RPDO2 後傳送 )<br>7 : TransmissionType = FEh ( TPDO 在收到 RPDO3 後傳送 )<br>8 : TransmissionType = FEh ( TPDO 在收到 RPDO4 後傳送 )<br>9 : TransmissionType = FFh; EventTime = 10<br>10 : TransmissionType = FFh; EventTime = 25<br>11 : TransmissionType = FFh; EventTime = 50<br>12 : TransmissionType = FFh; EventTime = 100<br>13 : TransmissionType = FFh; EventTime = 250<br>14: TransmissionType = FFh; EventTime = 500<br>15 : TransmissionType = FFh; EventTime = 1000 |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( 單位:0.1us ) |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 04h | Read Only | unsigned8 | 00h | 保留 |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( 單位: 1ms ) |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 通訊參數<br>TPDO2 通訊參數<br>TPDO3 通訊參數<br>TPDO4 通訊參數 | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |

#### 14.2.2 PDO Mapping

PDO Mapping 參數上電時的初始值由參數 09-26 CANopen PDO Mapping 選擇決定。

上電後可透過 SDO 依照需求修改 PDO Mapping。

#### 14.2.2.1 當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時, PDO Mapping 如下

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 03h | 表示最大有意義的 Sub-Index |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 30510108h | Index = 3051h, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive CMD |

<!-- page 82 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 30510210h | Index = 3051h, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive Data1 |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 30510310h | Index = 3051h, Sub-Index = 03h, Size = 16Bits, M1: MultiDrive Data2 |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | 表示最大有意義的 Sub-Index |
| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits, Net-IO |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits, M1: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 83 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | 表示最大有意義的 Sub-Index |
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 30460108h | Index = 3046h, Sub-Index = 01h, Size = 8Bits, M1: Motor State |
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 30460208h | Index = 3046h, Sub-Index = 02h, Size = 8Bits, M1: Alarm Code |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 30460510h | Index = 3046h, Sub-Index = 05h, Size = 16Bits, M1: Current Speed |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 30461610h | Index = 3046h, Sub-Index = 16h, Size = 16Bits, M1: Current Encoder Index |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 30461710h | Index = 3046h, Sub-Index = 17h, Size = 16Bits, M1: Current Encoder Pos |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | 表示最大有意義的 Sub-Index |
| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 30460910h | Index = 3046h, Sub-Index = 09h, Size = 16Bits, M1: Duty |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits, M1: Shunt I |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 84 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | 表示最大有意義的 Sub-Index |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 30460810h | Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 30460608h | Index = 3046h, Sub-Index = 06h, Size = 8Bits, XIN |
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 30461208h | Index = 3046h, Sub-Index = 12h, Size = 8Bits, YOUT |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 30460E10h | Index = 3046h, Sub-Index = 0Eh, Size = 16Bits, A0X |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

#### 14.2.2.2 當參數 09-26 CANOpen PDO Mapping 選擇 = 1 時, PDO Mapping 如下

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive-Lite Data |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | 表示最大有意義的 Sub-Index |
| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 85 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits, Net-IO |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits, M1: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | 表示最大有意義的 Sub-Index |
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 30460108h | Index = 3046h, Sub-Index = 01h, Size = 8Bits, M1: Motor State |
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 30460208h | Index = 3046h, Sub-Index = 02h, Size = 8Bits, M1: Alarm Code |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 30460510h | Index = 3046h, Sub-Index = 05h, Size = 16Bits, M1: Current Speed |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits, M1: Shunt I |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 30461310h | Index = 3046h, Sub-Index = 13h, Size = 16Bits, M1: Hall Cnt |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 86 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | 表示最大有意義的 Sub-Index |
| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 30460910h | Index = 3046h, Sub-Index = 09h, Size = 16Bits, M1: Duty |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits, M1: Shunt I |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | 表示最大有意義的 Sub-Index |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 30460810h | Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 30460608h | Index = 3046h, Sub-Index = 06h, Size = 8Bits, XIN |
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 30461208h | Index = 3046h, Sub-Index = 12h, Size = 8Bits, YOUT |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 30460E10h | Index = 3046h, Sub-Index = 0Eh, Size = 16Bits, A0X |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 87 -->
### 14.3 Modbus Register 對應

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 3000h | Dynamic Data | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3000h | Dynamic Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h 對應 Data1 ( Modbus Address 0x0000 ) |
| 3001h | 參數 EEP: 01-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3001h | 參數 EEP: 01-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 01-01 ( Modbus Address 0x0100 ) |
| 3002h | 參數 EEP: 02-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3002h | 參數 EEP: 02-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 02-01 ( Modbus Address 0x0200 ) |
| 3003h | 參數 EEP: 03-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3003h | 參數 EEP: 03-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 03-01 ( Modbus Address 0x0300 ) |
| 3004h | 參數 EEP: 04-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3004h | 參數 EEP: 04-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 04-01 ( Modbus Address 0x0400 ) |
| 3005h | 參數 EEP: 05-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3005h | 參數 EEP: 05-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 05-01 ( Modbus Address 0x0500 ) |
| 3006h | 參數 EEP: 06-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3006h | 參數 EEP: 06-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 06-01 ( Modbus Address 0x0600 ) |
| 3007h | 參數 EEP: 07-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3007h | 參數 EEP: 07-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 07-01 ( Modbus Address 0x0700 ) |
| 3008h | 參數 EEP: 08-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3008h | 參數 EEP: 08-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 08-01 ( Modbus Address 0x0800 ) |
| 3009h | 參數 EEP: 09-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3009h | 參數 EEP: 09-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 09-01 ( Modbus Address 0x0900 ) |
| 300Ah | 維修命令 | 00h | Write Only | unsigned16 | 0000h<br>0022h<br>0026h<br>0027h | 0000h = Alarm Reset<br>0022h = Alarm History Reset<br>0026h = Com Error History Reset<br>0027h = Configuration |
| 3014h | Net-IO | 00h | Read/Write | unsigned16 | 0000h | Net-IO X 狀態 |
| 3033h | Alarm 履歷 | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |

<!-- page 88 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 3033h | Alarm 履歷 | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h 對應 Data1 ( Modbus Address 0x3300 ) |
| 303Dh | 參數 RAM: 01-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 303Dh | 參數 RAM: 01-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 01-01 ( Modbus Address 0x3D00 ) |
| 303Eh | 參數 RAM: 02-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 303Eh | 參數 RAM: 02-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 02-01 ( Modbus Address 0x3E00 ) |
| 303Fh | 參數 RAM: 03-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 303Fh | 參數 RAM: 03-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 03-01 ( Modbus Address 0x3F00 ) |
| 3040h | 參數 RAM: 04-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3040h | 參數 RAM: 04-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 04-01 ( Modbus Address 0x4000 ) |
| 3041h | 參數 RAM: 05-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3041h | 參數 RAM: 05-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 05-01 ( Modbus Address 0x4100 ) |
| 3042h | 參數 RAM: 06-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3042h | 參數 RAM: 06-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 06-01 ( Modbus Address 0x4200 ) |
| 3043h | 參數 RAM: 07-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3043h | 參數 RAM: 07-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 07-01 ( Modbus Address 0x4300 ) |
| 3044h | 參數 RAM: 08-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3044h | 參數 RAM: 08-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 08-01 ( Modbus Address 0x4400 ) |
| 3045h | 參數 RAM: 09-XX | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3045h | 參數 RAM: 09-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 09-01 ( Modbus Address 0x4500 ) |
| 3046h | M1 : Monitor Data | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 3046h | M1 : Monitor Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h 對應 Data1 ( Modbus Address 0x4600 ) |
| 304Ah | M2 : Monitor Data | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |
| 304Ah | M2 : Monitor Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h 對應 Data1 ( Modbus Address 0x4A00 ) |
| 3048h | 通訊 ( RS232, RS485 ) 錯誤碼履歷 | 00h | Read Only | unsigned8 | 20h | 表示最大可支援的 Sub-Index |

<!-- page 89 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 3048h | 通訊 ( RS232, RS485 ) 錯誤碼履歷 | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h 對應 Data1 ( Modbus Address 0x4800 ) |

### 14.4 Multi-CMD 對應 (Multi-drive / Multi-drive Lite)

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 3051h | Multi-Drive: M1 | 00h | Read Only | unsigned8 | 03h | 表示最大可支援的 Sub-Index |
| 3051h | Multi-Drive: M1 | 01h | Write Only | signed16 | 0000h | M1: MultiDrive CMD |
| 3051h | Multi-Drive: M1 | 02h | Write Only | signed16 | 0000h | M1: MultiDrive Data1 |
| 3051h | Multi-Drive: M1 | 03h | Write Only | signed16 | 0000h | M1: MultiDrive Data2 |
| 305Bh | Multi-Drive Lite: M1 | 00h | Read Only | unsigned8 | 02h | 表示最大可支援的 Sub-Index |
| 305Bh | Multi-Drive Lite: M1 | 01h | Write Only | signed16 | 0000h | M1: MultiDrive-Lite CMD |
| 305Bh | Multi-Drive Lite: M1 | 02h | Write Only | signed16 | 0000h | M1: MultiDrive-Lite Data |

<!-- page 90 -->
## 15 CMD 指令

### 15.1 Multidrive 指令

運轉指令可分為有應答與不應答。

接收後應答(Echo) : 驅動器接收指令後應答。

接收後不應答(NoEcho) : 驅動器接收指令後不應答。NoEcho 指令碼為 Echo 指令碼+100。

馬達可於轉速與位置模式熱切換。

| 指令名稱 | 代碼 (Hex) / Echo | 代碼 (Hex) / NoEcho | 說明 | 作動條件 | DATA 定義。0 = 固定填 0 / DATAn-1 | DATA 定義。0 = 固定填 0 / DATAn-2 |
|---|---|---|---|---|---|---|
| ISTOP | 0 (00h) | 100 | 立即停機 (轉速模式) | 位置控制模式<br>Motor State = Run or Motor State = Move | 0 | 0 |
| JG | 10 (0Ah) | 110 | 啟動/停止與轉速設定。(轉速模式)<br>DATAn-2 為設定轉速。<br>DATAn-2 > 0 馬達 CW 運轉。<br>DATAn-2 < 0 馬達 CCW 運轉。<br>DATAn-2 = 0 馬達停止。<br>(停止方式由 STOP-MODE 設定)<br>STOP-MODE = ON: 剎車急停<br>STOP-MODE = OFF: 減速停止 | 位置控制模式<br>Motor State != Wait<br>Motor State != STO<br>Motor State != Fault<br>Motor State != Free | 0 | 目標轉速 r/min |
| FREE | 5 (05h) | 105 | 馬達不激磁 | 位置控制模式 | 0 | 0 |
| SVON | 6 (06h) | 106 | 馬達使能/激磁 (servo on) | 位置控制模式 | 0 | 0 |
| SVOFF | 7 (07h) | 107 | 馬達不使能 (Servo off)<br>可 Reset 報警 | 位置控制模式 | 0 | 0 |
| ALM-RST | 8 (08h) | 108 | 異常(Alarm)解除 | 位置控制模式<br>異常可解除時 | 0 | 0 |
| BRAKE | 9 (09h) | 109 | 馬達短路剎車 | 位置控制模式<br>Motor State != Wait<br>Motor State != STO | 0 | 0 |
<!-- page 91 -->
| 指令名稱 | 代碼 (Hex) / Echo | 代碼 (Hex) / NoEcho | 說明 | 作動條件 | DATA 定義。0 = 固定填 0 / DATAn-1 | DATA 定義。0 = 固定填 0 / DATAn-2 |
|---|---|---|---|---|---|---|
| IMR | 11 (0Bh) | 111 | 立即岔斷進行相對位移減速停機(位置模式)<br>以目前位置為起點，移動設定的距離。<br>減速時間 = 移動量 x 2 / 接受指令時的轉速 | 位置控制模式<br>Motor State = Run or Motor State = Move<br>馬達轉速 != 0 | 移動距離(上位) | 移動距離(下位) |
| CS | 14 (0Eh) | 114 | 重置目標位置與目前位置 (位置模式) | 位置控制模式<br>Condition 1 or Condition 2<br>Condition 1：Motor State = Move and 馬達轉速 < 30RPM<br>Condition 2：Motor State != Move | 位置(上位)重置值 | 位置(下位)重置值 |
| CMR | 15 (0Fh) | 115 | 連續相對位置移動 (位置模式)<br>以目前位置為起點，移動設定的距離。<br>加/減速時間與轉速由運轉資料設定。 | 位置控制模式<br>Motor State = Move or Running<br>IMR 指令已執行完成 | 移動距離(上位) | 移動距離(下位) |
| CMA | 16 (10h) | 116 | 連續絕對位置移動 (位置模式)<br>移動到設定的位置。<br>加/減速時間與轉速由運轉資料設定。 | 位置控制模式<br>Motor State = Move or Running<br>IMR 指令已執行完成 | 位置(上位) | 位置(下位) |
| NET-IO | 20 (14h) | 120 | 設定 NET-IO 狀態 | 位置控制模式 | 0 | 每一個 Bit 對應一個 NET-IO 的 ON/OFF 設定<br>0 = OFF<br>1 = ON |
| SO(Set Origin) | 30(1Eh) | 130 | 指令功能與 CS 相同，差異在於 SO 指令設定的位置在重新上電後仍保持有效<br>P.S. 目前僅 OMS1 支援此指令 | 位置控制模式<br>Condition 1 or Condition 2<br>Condition 1：Motor State = Move and 馬達轉速 < 30RPM<br>Condition 2：Motor State != Move | 位置(上位)重置值 | 位置(下位)重置值 |
| NULL | 99 (63h) | 199 | 無動作。用來詢問驅動器位置 | 無 | 0 | 0 |

Note: 不滿足作動條件時，驅動器將回傳例外應答(FC 67h)。

<!-- page 92 -->
### 15.2 Multidrive 指令

| 指令名稱 | 代碼 (Hex) / Hex | 代碼 (Hex) / Ded | 說明 | 作動條件 | DATA 定義。0 = 固定填 0 / DATAn-2 |
|---|---|---|---|---|---|
| ISTOP | 00h | 0 | 立即停機 (轉速模式) | FREE = OFF<br>EBRAKE = OFF<br>Motor State != Wait<br>Motor State != STO | 0 |
| JG | 01h | 1 | 啟動/停止與轉速設定。<br>DATA > 0 馬達 CW 運轉，轉速/Duty 為 DATA。<br>DATA < 0 馬達 CCW 運轉，轉速為 /Duty DATA。<br>DATA = 0 馬達停止。<br>(停止方式由 STOP-MODE 設定)<br>STOP-MODE = ON: 剎車急停<br>STOP-MODE = OFF: 減速停止<br>速度控制模式若 DATA 設定轉速小於 60r/min(且不為 0):<br>轉速將維持 60r/min。 | FREE = OFF<br>EBRAKE = OFF<br>Motor State != Wait<br>Motor State != STO | Signed int (16bits)<br>+ : CW 運轉<br>- : CCW 運轉<br>0 : 停止<br>速度模式:<br>目標轉速 r/min<br>Duty 模式:<br>PWM Duty 0.1% |
| FREE | 05h | 5 | 馬達不激磁，自由停止。 | 皆可執行 | 0 |
| SVON | 06h | 6 | 馬達使能(Enable ON)。 | Motor State != STO ( 9 ) | 0 |
| SVOFF | 07h | 7 | 馬達禁能(Enable OFF)。 | Enable Mode / Servo-On 模式 不等於 0<br>IO Servo-On = OFF<br>Motor State != STO ( 9 ) | 0 |
| ALM-RST | 08h | 8 | 異常(Alarm)解除 | 異常可解除時 | 0 |
| BRAKE | 09h | 9 | 馬達短路剎車 | Motor State != STO ( 9 )<br>Motor State != WAIT ( 6 )<br>IO FREE = OFF | 0 |
| NET-IO | 14h | 20 | 設定 NET-IO 狀態 | 皆可執行 | 每一個 Bit 對應一個 NET-IO 的 ON/OFF 設定<br>0 = OFF<br>1 = ON |
| NULL | 63h | 99 | 無動作。用來詢問驅動器位置 | 皆可執行 | 0 |

Note: 不滿足作動條件時，驅動器將回傳例外應答(FC 43h)。
Note: 驅動器滿足底下任一條件才能使用 Multi-Drive Lite 進行通訊

1. 控制模式設置為位置控制
2. 轉速調整方法 / 速度控制 OP Mode = Multi-Drive Lite

<!-- page 93 -->
## 16 Dexmart PDO Mapping

- 1. MultiCMD PDO Mapping
- 2. CIA402 ECat PDO Mapping
- 3. CIA402 CAN PDO Mapping

目前支援的 PDO 包含 RPDO1、RPDO2、RPDO3、RPDO4、TPDO1、TPDO2、TPDO3 及 TPDO4。這些 Mapping 資料會根據 Control Mode 以及參數 09-26 CANopen PDO Mapping 的設定而有所差異。驅動器開機時會依據相關設定來決定採用何種 Mapping 方式。

若需在開機完成後修改 Mapping 資訊，請依照下列步驟進行：

1. 將 Subindex 0 設定為 0
2. 依照需求設定 Mapping 資訊
   a. 目前僅支援 Mapping 8Bits, 16Bits 與 32Bits
   b. 不支援其他 Bits 數
3. 依照需求設定 Subindex 0
4. 若使用 EtherCAT，則需在 Pre-OP 模式下進行設定
5. 若為雙軸驅動器，則以馬達 1 設定為主

| Control Mode | Mapping 方式 | 備註 |
|---|---|---|
| 0(Speed) | MultiCMD PDO Mapping |  |
| 1(Duty) | MultiCMD PDO Mapping |  |
| 2(MultiCMD) | MultiCMD PDO Mapping |  |
| 3(保留) | MultiCMD PDO Mapping |  |
| 4(CIA402EtherCAT) | CIA402 ECat PDO Mapping |  |
| 5(CIA402CANBUS) | CIA402 CAN PDO Mapping |  |

### 16.1 1. MultiCMD PDO Mapping

當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時, PDO Mapping 如下

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 03h | 表示最大有意義的 Sub-Index |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 30510108h | Index = 3051h, Sub-Index = 01h, Size = 8Bits,<br>M1: MultiDrive CMD |
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 30510210h | Index = 3051h, Sub-Index = 02h, Size = 16Bits,<br>M1: MultiDrive Data1 |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 30510310h | Index = 3051h, Sub-Index = 03h, Size = 16Bits,<br>M1: MultiDrive Data2 |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 94 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | 表示最大有意義的 Sub-Index |
| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits,<br>Net-IO |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits,<br>M1: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits,<br>M1: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits,<br>M1: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | 表示最大有意義的 Sub-Index |

<!-- page 95 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 30460108h | Index = 3046h, Sub-Index = 01h, Size = 8Bits,<br>M1: Motor State |
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 30460208h | Index = 3046h, Sub-Index = 02h, Size = 8Bits,<br>M1: Alarm Code |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 30460510h | Index = 3046h, Sub-Index = 05h, Size = 16Bits,<br>M1: Current Speed |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 30461610h | Index = 3046h, Sub-Index = 16h, Size = 16Bits,<br>M1: Current Encoder Index |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 30461710h | Index = 3046h, Sub-Index = 17h, Size = 16Bits,<br>M1: Current Encoder Pos |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | 表示最大有意義的 Sub-Index |
| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 30460910h | Index = 3046h, Sub-Index = 09h, Size = 16Bits,<br>M1: Duty |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits,<br>M1: Shunt I |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | 表示最大有意義的 Sub-Index |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 30460810h | Index = 3046h, Sub-Index = 08h, Size = 16Bits,<br>BusV |

<!-- page 96 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 30460608h | Index = 3046h, Sub-Index = 06h, Size = 8Bits,<br>XIN |
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 30461208h | Index = 3046h, Sub-Index = 12h, Size = 8Bits,<br>YOUT |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 30460E10h | Index = 3046h, Sub-Index = 0Eh, Size = 16Bits,<br>A0X |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

當參數 09-26 CANOpen PDO Mapping 選擇 = 1 時, PDO Mapping 如下

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits,<br>M1: MultiDrive-Lite CMD |
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits,<br>M1: MultiDrive-Lite Data |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | 表示最大有意義的 Sub-Index |
| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits,<br>Net-IO |

<!-- page 97 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits,<br>M1: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits,<br>M1: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits,<br>M1: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | 表示最大有意義的 Sub-Index |
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 30460108h | Index = 3046h, Sub-Index = 01h, Size = 8Bits,<br>M1: Motor State |
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 30460208h | Index = 3046h, Sub-Index = 02h, Size = 8Bits,<br>M1: Alarm Code |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 30460510h | Index = 3046h, Sub-Index = 05h, Size = 16Bits,<br>M1: Current Speed |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits,<br>M1: Shunt I |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 30461310h | Index = 3046h, Sub-Index = 13h, Size = 16Bits,<br>M1: Hall Cnt |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | 表示最大有意義的 Sub-Index |
| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 98 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 30460910h | Index = 3046h, Sub-Index = 09h, Size = 16Bits,<br>M1: Duty |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits,<br>M1: Shunt I |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | 表示最大有意義的 Sub-Index |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 30460810h | Index = 3046h, Sub-Index = 08h, Size = 16Bits,<br>BusV |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 30460608h | Index = 3046h, Sub-Index = 06h, Size = 8Bits,<br>XIN |
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 30461208h | Index = 3046h, Sub-Index = 12h, Size = 8Bits,<br>YOUT |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 30460E10h | Index = 3046h, Sub-Index = 0Eh, Size = 16Bits,<br>A0X |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

### 16.2 2. CIA402 ECat PDO Mapping

當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時, PDO Mapping 如下

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | 表示最大有意義的 Sub-Index |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 60400010h | map control word |

<!-- page 99 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 60600008h | map mode of operation |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 60710010h | map target torque |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 607A0020h | map taget position |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 60FF0020h | map target velocity |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 60400010h | map control word |
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 607A0020h | map target position |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 60400010h | map control word |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 60FF0020h | map target velocity |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 01h | 表示最大有意義的 Sub-Index |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 00000008h | Dummy 8 Bit Data |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 100 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | 表示最大有意義的 Sub-Index |
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 60410010h | map status word |
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 60610008h | map mode of operation display |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 60640020h | map actual position |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 606C0020h | map actual velocity |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 60770010h | map actual torque |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 60410010h | map status word |
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 60640020h | map actual position |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 60410010h | map status word |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 606C0020h | map actual velocity |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 01h | 表示最大有意義的 Sub-Index |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 00000008 | Dummy 8 Bit Data |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 101 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

### 16.3 3. CIA402 CAN PDO Mapping

當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時, PDO Mapping 如下

| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 03h | 表示最大有意義的 Sub-Index |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 60400010h | map control word |
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 60600008h | map mode of operation |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 607A0020h | map taget position |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 60FF0020h | map target velocity |
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 60810020h | map profile velocity |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 60830020h | map profile acceleration |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 60840020h | map profile deceleration |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 102 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 00h | 表示最大有意義的 Sub-Index |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 03h | 表示最大有意義的 Sub-Index |
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 60410010h | map status word |
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 60610008h | map mode of operation display |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 60640020h | map actual position |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 606C0020h | map actual velocity |
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 60FD0020h | map digital inputs |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 60CB0020h | map acceleration actual value |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 60770010h | map actual torque |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 103 -->
| Index | Description | Sub-Index | Read or Write | Data Type | 參考值 | 備註 |
|---|---|---|---|---|---|---|
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 00h | 表示最大有意義的 Sub-Index |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 104 -->
## 17 CIA402

### 17.1 1. CiA 402 簡介

CiA 402 (CANopen Device Profile for Drives and Motion Control) 是一個專為驅動器與運動控制設備設計的 CANopen 通訊協定標準。此協定定義了標準化的物件字典結構、狀態機模型以及控制模式,使不同廠商的驅動器設備能夠以一致的方式進行通訊與控制。

主要特點:

- 標準化的狀態機 (State Machine) 控制流程
- 支援多種運動控制模式 (位置模式、速度模式、扭力模式等)
- 定義完整的物件字典結構
- 支援 PDO 與 SDO 通訊機制
- 廣泛應用於工業自動化領域

#### 17.1.1 1.1 CiA 402 狀態機架構

CiA 402 定義了一個標準的狀態機來控制驅動器的運作流程。驅動器在不同狀態之間轉換,確保安全且可預測的操作行為。

<!-- fig doc_id=canopen-zh page=104 id=p104-f1 kind=other -->
[圖] 17.1.1 1.1 CiA 402 狀態機架構
0: Start → Not ready to switch on
1: Not ready to switch on → Switch on disabled
2: Switch on disabled → Ready to switch on
3: Ready to switch on → Switched on
4: Switched on → Operation enabled
5: Operation enabled → Switched on
6: Switched on → Ready to switch on
7: Ready to switch on → Switch on disabled
8: Operation enabled → Ready to switch on
9: Operation enabled → Switch on disabled
10: Switched on → Switch on disabled
11: Operation enabled → Quick stop active
12: Quick stop active → Switch on disabled
13: → Fault reaction active
14: Fault reaction active → Fault
15: Fault → Switch on disabled
16: Quick stop active → Operation enabled
<!-- /fig -->

主要狀態說明:
- Start - 系統初始狀態
- Not ready to switch on - 驅動器尚未準備好,正在初始化
- Switch on disabled - 驅動器已初始化但功率段未啟用

<!-- page 105 -->
- Ready to switch on - 驅動器準備就緒,等待啟用命令
- Switched on - 驅動器已啟用,但未進入運轉狀態
- Operation enabled - 驅動器進入運轉狀態,可執行控制命令
- Quick stop active - 快速停止狀態,驅動器執行快速停止動作
- Fault reaction active - 故障反應狀態,驅動器正在處理故障
- Fault - 故障狀態,驅動器停止運作

各狀態功能支援:

| 功能 | Not ready to switch on | Switch on disabled | Ready to switch on | Switched on | Operation enabled | Quick stop active | Fault reaction active | Fault | 備註 |
|---|---|---|---|---|---|---|---|---|---|
| 煞車作用 (若存在) | 是 | 是 | 是 | 是 | 是/否 | 是/否 | 是 | 是 | 標示為是/否的項目:<br>依設定不同而有所差異 |
| 低階電源供應 | 是 | 是 | 是 | 是 | 是 | 是 | 是 | 是 |  |
| 高階電源供應 | 否 | 否 | 否 | 是 | 是 | 是 | 是 | 否 |  |
| 驅動功能啟用 | 否 | 否 | 否 | 否 | 是 | 是 | 是 | 否 |  |
| 允許參數設定 | 是 | 是 | 是 | 是 | 是/否 | 是/否 | 是/否 | 是 | 標示為是/否的項目:<br>馬達靜止時 = 是<br>馬達非靜止時 = 否 |

狀態轉換路徑與動作:

| 路徑 | 觸發事件 | 執行動作 |
|---|---|---|
| 0 | 上電或重置後自動轉換 | 執行驅動器自我測試及初始化 |
| 1 | 自動轉換 | 啟動通訊功能 |
| 2 | 收到 Shutdown 命令 | 無 |
| 3 | 收到 Switch on 命令 | 接通高階電源 |
| 4 | 收到 Enable operation 命令 | 啟用驅動功能並清除所有內部 set-points |
| 5 | 收到 Disable operation 命令 | 停用驅動功能 |
| 6 | 收到 Shutdown 命令 | 切斷高階電源 |
| 7 | 收到 Quick stop 或 Disable voltage 命令 | 無 |

<!-- page 106 -->
| 路徑 | 觸發事件 | 執行動作 |
|---|---|---|
| 8 | 收到 Shutdown 命令 | 停用驅動功能,切斷高階電源 |
| 9 | 收到 Disable voltage 命令 | 停用驅動功能,切斷高階電源 |
| 10 | 收到 Disable voltage 或 Quick stop 命令 | 切斷高階電源 |
| 11 | 收到 Quick stop 命令 | 啟動快速停止功能 |
| 12 | 快速停止功能完成(quick stop option code = 1,2,3,4)或收到 Disable voltage 命令 | 停用驅動功能,切斷高階電源 |
| 13 | 故障訊號產生 | 執行設定的故障反應功能 |
| 14 | 自動轉換 | 停用驅動功能,切斷高階電源 |
| 15 | 收到 Fault reset 命令 | 執行故障重置:若驅動器無故障則清除 controlword 中的 fault reset 位元 |
| 16 | 收到 Enable operation 命令 (當 quick stop option code = 5,6,7,8) | 啟用驅動功能 |

#### 17.1.2 1.2 物件字典結構

CiA 402 的物件字典基於 CANopen 標準,使用 16 位元的索引(Index)和 8 位元的子索引(Sub-index)來定義每個通訊物件。

物件字典分為以下幾個主要區段:

- 0x1000-0x1FFF: 通訊參數區 (Communication Profile Area)
- 0x6000-0x67FF: 製造商專屬區 (Manufacturer Specific Area)
- 0x6040-0x60FF: CiA 402 標準控制與狀態物件
- 0x6400-0x64FF: CiA 402 運動控制參數

核心控制物件:

- 6040h - Controlword: 控制字,用於發送控制命令與狀態轉換
- 6041h - Statusword: 狀態字,用於回報驅動器當前狀態
- 6060h - Modes of operation: 運作模式設定
- 6061h - Modes of operation display: 運作模式顯示

#### 17.1.3 1.3 運作模式 (Modes of Operation)

PDS (Power Drive System) 的行為取決於啟動的運作模式。

支援的運作模式包括:

- 1 = Profile position mode
- 3 = Profile velocity mode
- 4 = Profile torque mode
- 6 = Homing mode
- 8 = Cyclic sync position mode
- 9 = Cyclic sync velocity mode

<!-- page 107 -->
- 10 = Cyclic sync torque mode

#### 17.1.4 1.4 核心控制物件說明

##### 17.1.4.1 6040h - Controlword (控制字)

控制字用於指示接收到的命令以控制 PDS FSA。控制字的位元結構依運作模式而定,製造商專屬位元也可被支援。

控制字位元定義:

| Bit 位置 | 15-11 | 10 | 9 | 8 | 7 | 6-4 | 3 | 2 | 1 | 0 |
|---|---|---|---|---|---|---|---|---|---|---|
| 功能 | ms | r | oms | h | fr | oms | eo | qs | ev | so |

位元說明:

- so (bit 0): switch on
- ev (bit 1): enable voltage
- qs (bit 2): quick stop
- eo (bit 3): enable operation
- oms (bits 4-6, 9): operation mode specific
- fr (bit 7): fault reset
- h (bit 8): halt
- r (bit 10): reserved
- ms (bits 11-15): manufacturer-specific

命令編碼表:

| 命令 | Bit 7 | Bit 3 | Bit 2 | Bit 1 | Bit 0 | 轉換路徑 |
|---|---|---|---|---|---|---|
| Shutdown | 0 | X | 1 | 1 | 0 | 2,6,8 |
| Switch on | 0 | 0 | 1 | 1 | 1 | 3 |
| Switch on + enable operation | 0 | 1 | 1 | 1 | 1 | 4 |
| Disable voltage | 0 | X | X | 0 | X | 7,9,10,12 |
| Quick stop | 0 | X | 0 | 1 | X | 7,10,11 |
| Disable operation | 0 | 0 | 1 | 1 | 1 | 5 |
| Enable operation | 0 | 1 | 1 | 1 | 1 | 4,16 |
| Fault reset | 0→1↑ | X | X | X | X | 15 |

註:

- X = don't care
- ↑ = 上升沿觸發
- 位元 4,5,6,9 為運作模式專屬
- 位元 11,12,13,14,15 為製造商專屬

##### 17.1.4.2 6041h - Statusword (狀態字)

狀態字用於提供 PDS FSA 的狀態。位元 0-6 和 9-10 用於指示所支援的運作模式。

狀態字位元定義:

<!-- page 108 -->
| Bit 位置 | 15 | 14 | 13 | 12 | 11 | 10 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 | 0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 功能 | ms | oms | ila | tr | rm | ms | w | sod | qs | ve | f | oe | so | rtso [手冊不一致：本處印 rtso 列於 bit 2；下方位元說明列 rtso (bit 0)] |  |  |

位元說明:

- rtso (bit 0): ready to switch on
- so (bit 1): switched on
- oe (bit 2): operation enabled
- f (bit 3): fault
- ve (bit 4): voltage enabled
- qs (bit 5): quick stop
- sod (bit 6): switch on disabled
- w (bit 7): warning
- ms (bit 8): manufacturer-specific
- rm (bit 9): remote
- tr (bit 10): target reached
- ila (bit 11): internal limit active
- oms (bits 12-13): operation mode specific
- ms (bits 14-15): manufacturer-specific

狀態編碼表:

| 狀態字 | PDS FSA 狀態 |
|---|---|
| xxxx xxxx x0xx 0000b | Not ready to switch on |
| xxxx xxxx x1xx 0000b | Switch on disabled |
| xxxx xxxx x01x 0001b | Ready to switch on |
| xxxx xxxx x01x 0011b | Switched on |
| xxxx xxxx x01x 0111b | Operation enabled |
| xxxx xxxx x00x 0111b | Quick stop active |
| xxxx xxxx x0xx 1111b | Fault reaction active |
| xxxx xxxx x0xx 1000b | Fault |

重要說明:

- Bit 4 (voltage enabled) = 1: 表示高電壓已施加到 PDS
- Bit 5 (quick stop) = 0: 表示 PDS 正在對快速停止請求做出反應
- Bit 7 (warning) = 1: 表示存在警告狀況(例如目標超過限制)
- Bit 9 (remote) = 1: 表示現在受 CIA402 控制;= 0 (local) 表示現在不受 CIA402 控制 ( Control Mode 並非設定為 4(CIA402ECat) 或 5(CIA402CAN) )
- Bit 10 (target reached) = 1: 表示 PDS 已到達設定點目標
- Bit 11 (internal limit active) = 1: 表示內部限制作用中

<!-- page 109 -->
### 17.2 Factor group

#### 17.2.1 1. 概述

Factor Group 是 CIA402 中用於處理單位轉換和縮放的重要機制。它允許您將驅動器內部的編碼器增量值(increments)轉換為使用者定義的工程單位(如 mm、度、轉數等)。

#### 17.2.2 2. 核心概念

##### 17.2.2.1 為什麼需要 Factor Group?

在實際應用中:

- 驅動器內部使用編碼器增量(increments)作為位置單位
- 使用者希望使用工程單位(mm、inch、度等)
- Factor Group 提供了兩者之間的轉換橋樑

##### 17.2.2.2 基本轉換公式

17.2.2.2.1 位置單位轉換

位置值(使用者單位) = (位置內部值 × Feed Constant) / (Position Encoder Resolution × Gear Ratio)

17.2.2.2.2 速度單位轉換

速度值(使用者單位) = (速度內部值 × Feed Constant) / (Velocity Encoder Resolution × Gear Ratio) × Velocity Factor

#### 17.2.3 3. 主要物件說明

##### 17.2.3.1 1. Position Encoder Resolution (608Fh)

編碼器解析度

- Sub-index 01h: Encoder increments (編碼器增量)
- Sub-index 02h: Motor revolutions (馬達轉數)

計算公式:

Position Encoder Resolution = Encoder increments / Motor revolutions

範例: 若編碼器每轉 4096 個脈衝

- Sub-index 01h = 4096
- Sub-index 02h = 1

17.2.3.2 2. Gear Ratio (6091h)

齒輪比

- Sub-index 01h: Motor shaft revolutions (馬達軸轉數)
- Sub-index 02h: Driving shaft revolutions (輸出軸轉數)

計算公式:

<!-- page 110 -->

Gear Ratio = Motor shaft revolutions / Driving shaft revolutions

範例: 5:1 減速機

- Sub-index 01h = 5
- Sub-index 02h = 1

##### 17.2.3.3 3. Feed Constant (6092h)

進給常數

- Sub-index 01h: Feed (進給量,使用者單位)
- Sub-index 02h: Driving shaft revolutions (輸出軸轉數)

計算公式:

Feed Constant = Feed / Driving shaft revolutions

範例: 滾珠螺桿導程 10mm

- Sub-index 01h = 10 (表示 10mm)
- Sub-index 02h = 1 (每轉一圈)

##### 17.2.3.4 4. Velocity Factor (6096h)

速度因子

用於調整速度單位到使用者定義單位。

- Sub-index 01h: Numerator (分子)
- Sub-index 02h: Divisor (分母)

預設值: 1/1 (不進行額外縮放)

#### 17.2.4 4. 實際應用範例

##### 17.2.4.1 範例 : 線性平台配置

系統規格:

- 編碼器: 2048 ppr
- 減速機: 無(1:1)
- 滾珠螺桿: 5mm 導程
- 期望單位: mm

設定:

- 608Fh (Position Encoder Resolution):
  - Sub-index 01h = 2048
  - Sub-index 02h = 1
- 6091h (Gear Ratio):
  - Sub-index 01h = 1
  - Sub-index 02h = 1
- 6092h (Feed Constant):
  - Sub-index 01h = 5
  - Sub-index 02h = 1

<!-- page 111 -->

結果: 位置值單位為 mm

#### 17.2.5 5. 常見問題

##### 17.2.5.1 Q1: 為什麼需要分開設定 Position 和 Velocity Encoder Resolution?

某些系統使用獨立的速度感測器,此時需要分別定義。若無獨立速度感測器,速度將從位置微分計算。

##### 17.2.5.2 Q2: Factor 設定錯誤會怎樣?

- 位置/速度數值會與預期不符
- 可能超出軟體限位
- 建議先以小動作測試驗證

##### 17.2.5.3 Q3: 如何驗證 Factor 設定正確?

1. 命令移動固定距離(如 100mm)
2. 實際測量移動距離
3. 比對是否一致

#### 17.2.6 6. 配置流程建議

1. 確認機械規格
  - 編碼器規格
  - 減速比
  - 傳動機構參數
2. 計算 Factor 參數
  - 使用上述公式計算各物件值
3. 設定物件數值
  - 依序寫入 608Fh, 6091h, 6092h 等
4. 測試驗證
  - 小範圍移動測試
  - 確認實際位移與命令一致

#### 17.2.7 7. Factor Group 相關物件表格

##### 17.2.7.1 位置相關物件

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 607Ah | Target position (目標位置) | Integer32(rw) | 設定驅動器在位置模式下的目標位置 | 使用者定義單位，需經過 Factor Group 轉換為內部增量值 |
| 607Dh | Software position limit (軟體位置限制) | Array(rw) | 定義絕對位置的軟體限制範圍 | Sub-index 01h: Min position limit<br>Sub-index 02h: Max position limit<br>- 限制 position demand value 和 position actual value<br>- 每個新目標位置都會被檢查<br>- 若要停用需將 Min 和 Max 都設為 0；[手冊疑似錯誤：607Dh 列末句未完，p112 無續文；原文照印] |

<!-- page 112 -->

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 607Fh | Max profile velocity (最大輪廓速度) | Unsigned32(rw) | 定義運動過程中允許的最大速度 | 適用於兩個方向；使用與 6081h (Profile velocity) 相同單位；用於限制速度上限 |
| 6080h | Max motor speed (馬達最大轉速) | Unsigned32(rw) | 馬達允許的最大轉速 | 取自馬達規格；用於保護馬達；單位: r/min 或使用者定義速度單位 |
| 608Fh | Position encoder resolution (位置編碼器解析度) | Array (Unsigned32)(rw) | 定義編碼器增量與馬達轉數的關係 | Sub-index 01h: Encoder increments (編碼器增量)<br>Sub-index 02h: Motor revolutions (馬達轉數)<br>- 公式: Resolution = increments / revolutions |

##### 17.2.7.2 齒輪與進給相關物件

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 6091h | Gear ratio (齒輪比) | Array (Unsigned32)(rw) | 定義馬達軸與輸出軸的轉速比 | Sub-index 01h: Motor shaft revolutions (馬達軸轉數)<br>Sub-index 02h: Driving shaft revolutions (輸出軸轉數)<br>- 公式: Gear ratio = 馬達轉數 / 輸出軸轉數<br>- 範例: 5:1 減速機 → 5/1 |
| 6092h | Feed constant (進給常數) | Array (Unsigned32)(rw) | 定義輸出軸每轉一圈的移動距離 | Sub-index 01h: Feed (進給量，使用者單位)<br>Sub-index 02h: Driving shaft revolutions (輸出軸轉數)<br>- 公式: Feed constant = feed / 輸出軸轉數<br>- 範例: 10mm 導程 → 10/1 |

##### 17.2.7.3 速度與加速度因子

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 6096h | Velocity factor (速度因子) | Array (Unsigned32)(rw) | 調整速度單位 | Sub-index 01h: Numerator (分子)<br>Sub-index 02h: Divisor (分母)<br>- 預設值: 1/1；用於匹配使用者定義速度單位 |
| 6097h | Acceleration factor (加速度因子) | Array (Unsigned32)(rw) | 調整加速度單位 | Sub-index 01h: Numerator (分子)<br>Sub-index 02h: Divisor (分母)<br>- 預設值: 1/1；用於匹配使用者定義加速度單位 |
| 60A2h | Jerk factor (急跳因子) | Array (Unsigned32)(rw) | 調整急跳度單位 | Sub-index 01h: Numerator (分子)<br>Sub-index 02h: Divisor (分母)<br>- 預設值: 1/1；用於匹配使用者定義急跳度單位 |

<!-- page 113 -->

##### 17.2.7.4 SI 單位定義 (目前唯讀)

Object 60A8h: SI unit position

Object 60A9h: SI unit velocity

Object 60AAh: SI unit acceleration

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 60A8h | SI unit position (SI 位置單位) | Unsigned32(ro) | 定義使用者位置單位 | Bit 0-7: 保留(00h)<br>Bit 8-15: 00h<br>Bit 16-23: 單位代碼 (01h=m)<br>Bit 24-31: 前綴 (FDh=10⁻³)<br>- 範例: mm → FD 01 00 00 |
| 60A9h | SI unit velocity (SI 速度單位) | Unsigned32(ro) | 定義使用者速度單位 | Bit 0-7: 保留(00h)<br>Bit 8-15: 03h=s<br>Bit 16-23: 單位代碼 (01h=m)<br>Bit 24-31: 前綴 (FDh=10⁻³)<br>- 範例: mm/s → FD 01 03 00 |
| 60AAh | SI unit acceleration (SI 加速度單位) | Unsigned32(ro) | 定義使用者加速度單位 | Bit 0-7: 保留(00h)<br>Bit 8-15: 57h=s²<br>Bit 16-23: 單位代碼 (01h=m)<br>Bit 24-31: 前綴 (FDh=10⁻³)<br>- 範例: mm/s² → FD 01 57 00 |

### 17.3 Profile position mode (PP)

#### 17.3.1 1. 模式概述

Profile Position Mode (PP Mode) 是最常用的位置控制模式，提供點對點的位置控制功能。驅動器內建軌跡產生器會根據設定的速度、加速度參數，自動規劃從當前位置到目標位置的運動軌跡。

<!-- page 114 -->

#### 17.3.2 2. 主要特點

##### 17.3.2.1 1. 軌跡規劃

- 自動路徑規劃：驅動器自動計算最佳運動路徑
- 平滑運動：確保加減速過程平順，減少機械衝擊

##### 17.3.2.2 2. 定位方式

- 絕對定位：移動到指定的絕對位置
- 相對定位：從當前位置移動指定距離
- 連續定位：支援多個位置點的緩衝執行

##### 17.3.2.3 3. 運動控制選項

- 單一設定點 (Single set-point)：新命令立即執行
- 設定點序列 (Set of set-points)：依序執行緩衝的位置命令

#### 17.3.3 3. PP Mode 適用場景

- Pick & Place 取放應用
- 點對點定位控制
- 多軸同步定位
- 自動化生產線定位
- CNC 工具機定位

PP Mode 是最靈活的定位模式，適合大多數需要精確位置控制的應用場合。

#### 17.3.4 4. 控制架構

<!-- fig doc_id=canopen-zh page=114 id=p114-f1 kind=other -->
[圖] 17.3.4 4. 控制架構
Trajectory generator parameters
Position control law parameters
Target position (607Ah)
Trajectory generator
Position demand internal value (60FCh) or Position demand Value (6062h)
Position control function
Control effort (60FAh)
<!-- /fig -->

<!-- page 115 -->

<!-- fig doc_id=canopen-zh page=115 id=p115-f1 kind=other -->
[圖] 17.3.4 4. 控制架構
Target position (607Ah)
Position range limit (607Bh)
Software position limit (607Dh)
Polarity (607Eh)(暫不支援)
Limit function
Multiplier
Target position [inc]
Polarity (607Eh)(暫不支援)
Profile velocity (6081h)
End velocity (6082h)
Limit function
Multiplier
Profile velocity or End velocity [inc/s]
Max profile velocity (607Fh)
Max motor speed (6080h)
Minimum comparator
Velocity limit
Profile acceleration (6083h)
Profile deceleration (6084h)
Quick-stop deceleration (6085h)
Max acceleration (60C5h)
Max deceleration (60C6h)
Limit function
Profile acceleration or profile deceleration or quick-stop deceleration [inc/s2]
Quick-stop option code (605Ah)
Motion profile type (6086h)
Trajectory generator
Position demand internal value (60FCh) or Position demand value (6062h)
<!-- /fig -->

#### 17.3.5 5. 物件 Polarity(607Eh)替代方案

目前暫不支援物件 Polarity(607Eh)，若有方向需要相反之需求，可以透過設定物件 M1: 馬達轉向 CW 定義

- Index = 3001h
- SubIndex = 05h
- 0 = 正常, 1 = 相反
- 設定完成後需要重新上電

<!-- page 116 -->

#### 17.3.6 6. Controlword 位元定義 (PP Mode)

| Bit | 名稱 | 功能說明 |
|---|---|---|
| 4 | New set-point | 0→1：開始新的定位動作 |
| 5 | Change set immediately | 0：等待當前定位完成<br>1：立即執行新定位 |
| 6 | abs/rel | 0：絕對定位<br>1：相對定位 |
| 8 | Halt | 1：暫停當前運動 |
| 9 | Change on set-point | 1：以當前速度繼續到當前目標，然後執行新定位 |

#### 17.3.7 7. Statusword 位元定義 (PP Mode)

| Bit | 名稱 | 功能說明 |
|---|---|---|
| 10 | Target reached | 1：已到達目標位置 |
| 12 | Set-point acknowledge | 0：等待新設定點<br>1：正在處理設定點 |
| 13 | Following error | 1：發生跟隨誤差 |

#### 17.3.8 8. 定位模式詳解

##### 17.3.8.1 1. 單一設定點模式 (Change set immediately = 1)

特點：新命令會立即中斷當前運動並執行

應用：需要快速響應的場合

操作流程：

1. 寫入目標位置 (0x607A)

2. Controlword bit 5 = 1

3. Controlword bit 4 = 0→1 (上升緣觸發)

4. 驅動器立即重新規劃路徑

##### 17.3.8.2 2. 設定點序列模式 (Change set immediately = 0) (目前僅支援兩個 Set-Points)

特點：新命令會等待當前定位完成後執行

應用：多點連續定位

操作流程：

1. 寫入第一個目標位置

2. Controlword bit 5 = 0

3. Controlword bit 4 = 0→1

4. 寫入下一個目標位置

5. Controlword bit 4 = 0→1

6. 驅動器會依序執行所有位置點

<!-- page 117 -->

#### 17.3.9 9. PP Mode 相關物件表格

##### 17.3.9.1 位置相關物件

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 607Ah | Target position (目標位置) | Integer32(rw) | 設定驅動器在位置模式下的目標位置 | 使用者定義單位 |
| 607Dh | Software position limit (軟體位置限制) | Array(rw) | 定義絕對位置的軟體限制範圍 | Sub-index 01h: Min position limit<br>Sub-index 02h: Max position limit<br>兩者都設為 0 則停用此功能<br>指令超出範圍時不會執行, status word 中 bit7 warn 會被設為 1 |
| 6062h | Position demand value (位置需求值) | Integer32(ro) | 軌跡產生器的輸出位置 | 使用者定義單位 |
| 6064h | Position actual value (位置實際值) | Integer32(ro) | 編碼器讀取的實際位置 | 使用者定義單位 |
| 60FCh | Position demand internal value (內部位置需求值) | Integer32(ro) | PP mode 軌跡產生器的輸出 | 內部目標位置 |

##### 17.3.9.2 速度相關物件

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 6081h | Profile velocity (運動速度) | Unsigned32(rw) | 加速結束後的目標速度 | 使用者定義速度單位 |
| 607Fh | Max profile velocity (最大運動速度) | Unsigned32(rw) | 運動速度的上限值 | 使用者定義加速度單位[手冊疑似錯誤：速度物件說明寫成加速度單位；原文照印]<br>用於限制 Profile velocity |
| 6080h | Max motor speed (最大馬達轉速) | Unsigned32(rw) | 馬達允許的最大轉速 | 使用者定義加速度單位[手冊疑似錯誤：速度物件說明寫成加速度單位；原文照印]<br>從馬達規格取得的最大轉速 |
| 6082h | End velocity (終點速度) | Unsigned32(rw) | 到達目標位置時的速度 | 使用者定義加速度單位[手冊疑似錯誤：速度物件說明寫成加速度單位；原文照印]<br>預設為 0 (停止) |

##### 17.3.9.3 加減速相關物件

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 6083h | Profile acceleration (運動加速度) | Unsigned32(rw) | 加速時使用的加速度 | 使用者定義加速度單位 |
| 6084h | Profile deceleration (運動減速度) | Unsigned32(rw) | 減速時使用的減速度 | 使用者定義加速度單位 |
| 6085h | Quick stop deceleration (快速停止減速度) | Unsigned32(rw) | Quick stop 功能的減速度 | 使用者定義加速度單位<br>當 Quick stop option code = 2 或 6 時使用 |
| 60C5h | Max acceleration (最大加速度) | Unsigned32(rw) | 加速度的上限值 | 使用者定義加速度單位<br>用於保護機構 |
| 60C6h | Max deceleration (最大減速度) | Unsigned32(rw) | 減速度的上限值 | 使用者定義加速度單位<br>用於保護機構 |

<!-- page 118 -->

##### 17.3.9.4 定位選項物件

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 60F2h | Positioning option code (定位選項代碼) | Unsigned16(rw) | 控制定位行為的選項設定 | bit 0-1: 相對定位基準<br>00 = 相對於前次目標<br>01 = 相對於 Position demand<br>10 = 相對於 Position actual<br>bit 2-3: 立即變更行為(暫不支援)<br>00 = 立即調整軌跡<br>01 = 到達舊目標後混合新軌跡<br>bit 4-5: 握手協定<br>00 = 標準握手<br>01 = 到位後自動釋放<br>10 = 可接受新設定時自動釋放<br>bit 6-7: 旋轉軸方向 (暫不支援)<br>00 = 標準 (可>360°)<br>01 = 僅負向<br>10 = 僅正向<br>11 = 最短路徑 |

### 17.4 Cyclic synchronous position mode (CSP)

#### 17.4.1 1. 模式概述

Cyclic Synchronous Position Mode (CSP Mode) 是一種週期同步位置控制模式，其中軌跡產生器位於上位控制器而非驅動器內部。控制器以固定週期（通常為 1-10ms）持續發送目標位置給驅動器，驅動器即時跟隨這些位置命令，其核心特性為：

- 軌跡產生器位於控制器端：與 PP Mode 不同，CSP Mode 的運動規劃由上位控制器（PLC/Motion Controller）負責
- 循環同步更新：控制器以固定週期（Interpolation time period）發送目標位置給驅動器
- 即時位置控制：驅動器僅負責位置閉環控制，不執行軌跡規劃
- 可選前饋補償：支援速度前饋（Velocity offset）和扭矩前饋（Torque offset）

##### 17.4.1.1 與 PP Mode 的主要差異

| 項目 | PP Mode | CSP Mode |
|---|---|---|
| 軌跡產生 | 驅動器內部 | 控制器端 |
| 更新方式 | 單次目標位置 | 週期性連續更新 |
| 速度/加速度設定 | 驅動器參數 | 控制器計算 |
| 同步性 | 非同步 | 嚴格同步 |

<!-- page 119 -->

| 項目 | PP Mode | CSP Mode |
|---|---|---|
| 即時性要求 | 較低 | 高（需穩定週期） |

#### 17.4.2 2. CSP Mode 適用場景

- CNC 加工中心：複雜輪廓加工
- 機器人控制：多軸協調運動
- 同步輸送系統：精確速度匹配
- 3D 列印：連續路徑控制
- 電子組裝：高速高精度定位

#### 17.4.3 3. 控制架構

<!-- fig doc_id=canopen-zh page=119 id=p119-f1 kind=other -->
[圖] 17.4.3 3. 控制架構
Torque offset (60B2h)
Velocity offset (60B1h)
Position offset (60B0h)
Target position (607Ah)
Position control
Velocity control
Torque control
M
S
Torque actual value (6077h)
Velocity actual value(606Ch)
Position actual value(6064h)
<!-- /fig -->

<!-- page 120 -->

<!-- fig doc_id=canopen-zh page=120 id=p120-f1 kind=other -->
[圖] 17.4.3 3. 控制架構
Position range limit (607Bh)(暫不支援)
Software position limit (607Dh)
Position offset (60B0h)
Target Position (607Ah)
Limit function
Multiplier
Polarity(607Eh)(暫不支援)
Following error window (6065h)
Following error time out (6066h) [ms]
Max motor speed (6080h)
Multiplier
Polarity(607Eh)(暫不支援)
Velocity offset (60B1h)
Quick-stop deceleration (6085h)
Quick-stop option code (605Ah)
Motion profile type (6086h)(暫不支援)
Interpolation time period (60C2h)
Torque offset (60B2h)
Multiplier
Motor rated torque (6076h)
Max torque (6072h)
Multiplier
Motor rated torque (6076h)
Drive control function
Position actual value (6064h)
Following error actual value (60F4h)
Velocity actual value (606Ch)
Velocity sensor actual value (6069h)(暫不支援)
Torque actual value (6077h)
<!-- /fig -->

#### 17.4.4 4. 物件 Polarity(607Eh)替代方案

目前暫不支援物件 Polarity(607Eh)，若有方向需要相反之需求，可以透過設定物件 M1: 馬達轉向 CW 定義

- Index = 3001h
- SubIndex = 05h
- 0 = 正常, 1 = 相反
- 設定完成後需要重新上電

#### 17.4.5 5. Statusword 位元定義 (CSP Mode)

| Bit | 名稱 | 說明 |
|---|---|---|
| 10 | Reserved | 保留 |

<!-- page 121 -->

| Bit | 名稱 | 說明 |
|---|---|---|
| 12 | Drive follows command | 0：驅動器未跟隨<br>1：驅動器正在跟隨命令 |
| 13 | Following error | 1：發生跟隨誤差 |

#### 17.4.6 6. CSP Mode 核心物件表格

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 607Ah | Target position (目標位置) | Integer32(rw) | 控制器發送的循環目標位置 | 使用者定義單位<br>絕對位置值<br>每個插補週期更新 |
| 60B0h | Position offset (位置偏移) | Integer32(rw) | 疊加到目標位置的偏移量 | 使用者定義單位<br>允許雙重位置來源<br>最終位置 = Target position + Position offset |
| 60B1h | Velocity offset (速度偏移) | Integer32(rw) | 速度前饋補償值 | 使用者定義速度單位<br>用於改善動態響應<br>疊加到速度控制迴路 |
| 60B2h | Torque offset (扭矩偏移) | Integer16(rw) | 扭矩前饋補償值 | 千分之額定扭矩<br>用於補償摩擦力/重力<br>疊加到扭矩控制迴路 |
| 60C2h | Interpolation time period (插值時間週期) | Array(rw) | 定義同步週期時間 | Sub-index 01: 週期值<br>Sub-index 02: 時間指數<br>用於週期間插值 |
| 607Dh | Software position limit (軟體位置限制) | Array(rw) | 定義絕對位置的軟體限制範圍 | Sub-index 01h: Min position limit<br>Sub-index 02h: Max position limit<br>兩者都設為 0 則停用此功能<br>指令超出範圍時不會執行, status word 中 bit7 warn 會被設為 1 |
| 6064h | Position actual value (位置實際值) | Integer32(ro) | 編碼器讀取的實際位置 | 使用者定義單位 |
| 6085h | Quick stop deceleration (快速停止減速度) | Unsigned32(rw) | Quick stop 功能的減速度 | 使用者定義加速度單位<br>當 Quick stop option code = 2 或 6 時使用 |
| 6080h | Max motor speed (馬達最大速度) | Unsigned32(rw) | 限制馬達最高轉速 | 使用者定義單位<br>來自馬達規格 |
| 6072h | Max torque (最大扭矩) | Unsigned16(rw) | 最大允許扭矩 | 千分之額定扭矩<br>扭矩限制保護 |

<!-- page 122 -->

#### 17.4.7 7. 重要注意事項

1. CSP Mode 無內部軌跡規劃: 所有加減速規劃由控制器完成

2. 實時性要求高: 每個週期都必須準時更新 Target position

3. Interpolation time period (插值時間週期, 60C2h): 為了更好的控制效果, 補插設定必須正確

4. Bit 12 很重要: 確認驅動器是否接受並使用目標位置

5. 通訊延遲影響: 網路延遲會直接影響控制性能

### 17.5 Position control function

- 1. 基本功能
- 2. Position control function 相關物件
  - 位置控制與監控物件

#### 17.5.1 1. 基本功能

Position control function

<!-- fig doc_id=canopen-zh page=122 id=p122-f1 kind=other -->
[圖] Position control function
when the output of the position control is not a velocity demand value, the object control effort (see object 60FAh) can not be used
Position demand value (6062h)
Position actual value (6064h)
Closed- loop position control
Control effort (60FAh)
<!-- /fig -->

Following error (functional overview)

<!-- fig doc_id=canopen-zh page=122 id=p122-f2 kind=other -->
[圖] Following error (functional overview)
Following error time out (6066h)
Following error window (6065h)
Position demand value (6062h)
Position actual value (6064h)
Window comparator
Timer
Following error in statusword (6041h)
<!-- /fig -->

Position reached (functional overview)

<!-- page 123 -->
<!-- fig doc_id=canopen-zh page=123 id=p123-f1 kind=other -->
[圖] 17.5.1 1. 基本功能
Position window time (6068h)
Positioning window (6067h)
Target reached in statusword (6041h)
Window comparator
Timer
Position actual value (6064h)
\-
\+
Home offset (607Ch)
Position range (607Bh)
Limit function
Software position limit (607Dh)
Target position (607Ah)
<!-- /fig -->
#### 17.5.2 2. Position control function 相關物件

##### 17.5.2.1 位置控制與監控物件

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 6063h | Position actual internal value (內部實際位置值) | Integer32(ro) | 位置感測器的原始內部值 | 內部實際位置 |
| 6064h | Position actual value (位置實際值) | Integer32(ro) | 編碼器讀取的實際位置 | 使用者定義位置單位<br>實際位置 |
| 6065h | Following error window (跟隨誤差窗口) | Unsigned32(rw) | 允許的位置誤差範圍 | 使用者定義位置單位<br>Position actual value 超出 Position demand ± 此值會開始計時, 計時時間超過 Following error time out (跟隨誤差逾時) 時, Status word bit 13(following error)會被設為 1 |
| 6066h | Following error time out (跟隨誤差逾時) | Unsigned16(rw) | 跟隨誤差的容許時間 | 單位：ms<br>見上 |
| 6067h | Position window (定位窗口) | Unsigned32(rw) | 判定到位的位置範圍 | 使用者定義位置單位<br>Position actual value 在 Target position ± 此值範圍內會開始計時, 計時時間超過 Position window time (定位窗口時間)時, status word bit 10(target reach) = 1 |

<!-- page 124 -->
| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 6068h | Position window time (定位窗口時間) | Unsigned16(rw) | 在定位窗口內的持續時間 | 單位：ms<br>見上 |
| 60F4h | Following error actual value (實際跟隨誤差值) | Integer32(ro) | 當前的跟隨誤差 | 使用者定義位置單位<br>Position demand value - Position actual value |
| 60FAh | Control effort (控制輸出) | Integer32(ro) | 位置控制迴路的輸出值 | 使用者定義速度單位<br>在串級控制中作為速度需求值 |
| 60FCh | Position demand internal value (內部位置需求值) | Integer32(ro) | 軌跡產生器的內部輸出 | 內部目標位置<br>PP mode 軌跡產生器輸出 |

### 17.6 Home Mode (HM)
#### 17.6.1 1. 模式概述
Homing Mode（歸原模式）是用於建立機械零點參考位置的特殊運作模式。其核心功能為：
- 尋找機械原點：透過限位開關、原點開關或編碼器 Z 相等訊號定位
- 建立座標系統：設定絕對位置參考基準
- 多種歸原方法：支援 37 種標準方法（Method 1-37）
- 位置校正：透過 Home offset 調整應用零點與機械原點的關係

##### 17.6.1.1 為何需要 Homing？
對於增量型編碼器系統：
- 斷電後失去位置資訊
- 需透過歸原程序重新建立座標系統
- 確保每次開機後位置參考一致

對於絕對型編碼器（多圈）：
- 理論上不需要歸原
- 但仍可用於驗證機械零點位置

#### 17.6.2 2. 歸原方法分類
##### 17.6.2.1 依訊號源分類

| 訊號類型 | 使用方法 | 說明 |
|---|---|---|
| 負向限位開關 + Z 相 | Method 1 | 往負向尋找限位開關，離開後找 Z 相 |
| 正向限位開關 + Z 相 | Method 2 | 往正向尋找限位開關，離開後找 Z 相 |
| 原點開關 + Z 相 | Method 3-14 | 使用原點開關，搭配不同方向與邊緣 |
| 僅開關訊號（無 Z 相） | Method 17-30 | 對應 1-14 但不使用 Z 相 |

<!-- page 125 -->
| 訊號類型 | 使用方法 | 說明 |
|---|---|---|
| 僅 Z 相 | Method 33-34 | 直接尋找 Z 相，往正/負向 |
| 當前位置 | Method 37 | 直接將當前位置設為原點 |

#### 17.6.3 3. Controlword 位元定義 (HM Mode)

| Bit | 名稱 | 功能說明 |
|---|---|---|
| 4 | Homing operation start | 0：不啟動<br>1：啟動/繼續歸原 |
| 8 | Halt | 0：執行或繼續運動<br>1：根據 halt option code 停止軸 |

#### 17.6.4 4. Statusword 位元定義 (HM Mode)

| bit 13 | bit 12 | bit 10 | 狀態說明 |
|---|---|---|---|
| 0 | 0 | 0 | 歸原程序進行中 |
| 0 | 0 | 1 | 歸原程序被中斷或未啟動 |
| 0 | 1 | 0 | 已完成歸原，但未到達目標位置 |
| 0 | 1 | 1 | 歸原程序成功完成 |
| 1 | 0 | 0 | 歸原錯誤發生，速度 ≠ 0 |
| 1 | 0 | 1 | 歸原錯誤發生，速度 = 0 |
| 1 | 1 | X | 保留 |

#### 17.6.5 5. 關鍵方法說明
##### 17.6.5.1 Method 1: Negative Limit Switch + Z Pulse
動作流程：
1. 若 Negative Limit Switch = Off → 往左移動
2. 觸發 Negative Limit Switch = On → 往右移動
3. 當 Negative Limit Switch 再次觸發 = Off 時, 尋找右邊第一個 Z Pulse → 設為原點

<!-- page 126 -->
<!-- fig doc_id=canopen-zh page=126 id=p126-f1 kind=waveform -->
[圖] 17.6.5.1 Method 1: Negative Limit Switch + Z Pulse
1
Index pulse
Negative Limit Switch
On
Off
<!-- /fig -->
##### 17.6.5.2 Method 2: Positive Limit Switch + Z Pulse
動作流程：
1. 若 Positive Limit Switch = Off → 往右移動
2. 觸發 Positive Limit Switch = On → 往左移動
3. 當 Positive Limit Switch 再次觸發 = Off 時, 尋找左邊第一個 Z Pulse → 設為原點
<!-- fig doc_id=canopen-zh page=126 id=p126-f2 kind=waveform -->
[圖] 17.6.5.2 Method 2: Positive Limit Switch + Z Pulse
2
Index pulse
Positive Limit Switch
Off
On
<!-- /fig -->

<!-- page 127 -->
##### 17.6.5.3 Method 3, 4：Positive Home Switch + Z Pulse
Method 3 動作流程：
Start Position Case1：
1. 若 Home Switch = Off → 往右移動
2. 觸發 Home Switch = On → 往左移動
3. 當 Home Switch 再次觸發 = Off 時, 尋找左邊第一個 Z Pulse → 設為原點

Start Position Case2：
1. 若 Home Switch = On → 往左移動
2. 當 Home Switch 觸發 = Off 時, 尋找左邊第一個 Z Pulse → 設為原點

<!-- page 128 -->
<!-- fig doc_id=canopen-zh page=128 id=p128-f1 kind=waveform -->
[圖] 17.6.5.3 Method 3, 4：Positive Home Switch + Z Pulse
Method 4 動作流程：
Start Position Case1：
1. 若 Home Switch = Off → 往右移動
2. 當 Home Switch 觸發 = On 時, 尋找右邊第一個 Z Pulse → 設為原點
Start Position Case2：
1. 若 Home Switch = On → 往左移動
2. 觸發 Home Switch = Off → 往右移動
3. 當 Home Switch 再次觸發 = On 時, 尋找右邊第一個 Z Pulse → 設為原點
Mode3: Start Position Case1
3
3
Mode3: Start Position Case2
Mode4: Start Position Case1
4
Mode4: Start Position Case2
4
Index pulse
Home switch
Off
On
<!-- /fig -->

<!-- page 129 -->
##### 17.6.5.4 Method 5, 6：Negative Home Switch + Z Pulse
Method 5 動作流程：
Start Position Case1：
1. 若 Home Switch = On → 往右移動
2. 當 Home Switch 觸發 = On 時, 尋找右邊第一個 Z Pulse → 設為原點

Start Position Case2：
1. 若 Home Switch = Off → 往左移動
2. 觸發 Home Switch = On → 往右移動
3. 當 Home Switch 再次觸發 = Off 時, 尋找右邊第一個 Z Pulse → 設為原點

<!-- page 130 -->
<!-- fig doc_id=canopen-zh page=130 id=p130-f1 kind=waveform -->
[圖] 17.6.5.4 Method 5, 6：Negative Home Switch + Z Pulse
Method 6 動作流程：
Start Position Case1：
1. 若 Home Switch = On → 往右移動
2. 觸發 Home Switch = Off → 往左移動
3. 當 Home Switch 再次觸發 = On 時, 尋找左邊第一個 Z Pulse → 設為原點
Start Position Case2：
1. 若 Home Switch = Off → 往左移動
2. 當 Home Switch 觸發 = On 時, 尋找左邊第一個 Z Pulse → 設為原點
Mode5: Start Position Case1
5
Mode5: Start Position Case2
5
Mode6: Start Position Case1
6
6
Mode6: Start Position Case2
Index pulse
Home switch
On
Off
<!-- /fig -->
##### 17.6.5.5 Method 7-10: Home Switch + Positive limit switch + Z Pulse
與前面幾種方式的動作流程類似，Method 7 到 10 的動作大致如下圖所示

<!-- page 131 -->
<!-- fig doc_id=canopen-zh page=131 id=p131-f1 kind=waveform -->
[圖] 17.6.5.5 Method 7-10: Home Switch + Positive limit switch + Z Pulse
Start Position Case1
8
10
7
9
Start Position Case2
7
10
8
9
Start Position Case3
7
9
8
10
Index pulse
Home switch
Off
On
Off
Positive limit switch
Off
On
<!-- /fig -->
##### 17.6.5.6 Method 11-14: Home Switch + Negative limit switch + Z Pulse
同樣與前面幾種方式的動作流程類似，Method 11 到 14 的動作大致如下圖所示

<!-- page 132 -->
<!-- fig doc_id=canopen-zh page=132 id=p132-f1 kind=waveform -->
[圖] 17.6.5.6 Method 11-14: Home Switch + Negative limit switch + Z Pulse
Start Position Case3
14
12
13
11
Start Position Case2
14
11
13
12
Start Position Case1
13
11
14
12
Index pulse
Home switch
Off
On
Off
Negative limit switch
On
Off
<!-- /fig -->
##### 17.6.5.7 Method 17-30: 與 Method 1-14 類似, 但不使用 Z Pulse
以 Method19 為例, 動作大致如下圖所示

<!-- page 133 -->
圖：Mode19
Mode19: Start Position Case1 19
Mode19: Start Position Case2 19
Home switch Off On
##### 17.6.5.8 Method 33-34: 只使用 Z Pulse
動作大致如下圖所示
<!-- fig doc_id=canopen-zh page=133 id=p133-f1 kind=waveform -->
[圖] 17.6.5.8 Method 33-34: 只使用 Z Pulse
33
34
Index Pulse
<!-- /fig -->

<!-- page 134 -->
##### 17.6.5.9 Method 37: 當前位置歸原
##### 17.6.5.10 Method 35: 基於相容性需求，目前採用與 Method 37 相同的實作方式。
特點：
- 不需運動，直接設定當前位置為原點
- 不需要在 Operation Enabled 狀態
- 歸原完成後：Position actual value = Home offset
- 適用於絕對編碼器或手動對位

#### 17.6.6 Homing Mode 相關物件表格
##### 17.6.6.1 核心物件

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 6098h | Homing method (歸原方法) | Integer8(rw) | 選擇使用的歸原方法 | 數值範圍：<br>0: 未指定方法<br>1~37: 標準方法<br>其他: 保留 |
| 607Ch | Home offset (原點偏移) | Integer32(rw) | 機械原點與應用零點的偏移量 | 使用者定義位置單位<br>歸原完成時：<br>Position actual = Home offset<br>可用於調整座標系統 |
| 6099h | Homing speeds (歸原速度) | Array(Unsigned32)(rw) | 歸原過程的速度設定 | Sub-index 01h: 搜尋開關速度(較快）<br>Sub-index 02h: 搜尋零點速度(較慢）使用者定義速度單位 |
| 609Ah | Homing acceleration (歸原加速度) | Unsigned32(rw) | 歸原時的加減速度 | 使用者定義加速度單位 |

##### 17.6.6.2 支援方法查詢

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 60E3h | Supported homing methods (支援的歸原方法) | Array(Integer8)(ro) | 列出驅動器支援的所有方法 | Sub-index 00h: 數量<br>Sub-index 01h~FEh: 各方法編號 |

##### 17.6.6.3 數位輸入物件（用於開關檢測）

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 60FDh | Digital inputs (數位輸入) | Unsigned32(ro) | 讀取開關狀態 | bit 0: 負向限位開關<br>bit 1: 正向限位開關<br>bit 2: 原點開關 |

<!-- page 135 -->
### 17.7 Profile velocity mode (PV)
#### 17.7.1 1. 模式概述
Profile Velocity Mode (PV Mode) 是一種速度控制模式，允許透過軌跡產生器 (trajectory generator) 來控制馬達速度。此模式提供平滑的加減速控制，並具備速度監控功能。
#### 17.7.2 2. 主要功能特點
##### 17.7.2.1 1. 軌跡產生器
- 使用目標速度 (Target velocity) 作為輸入
- 根據設定的加速度、減速度參數產生平滑的速度曲線
- 支援不同的運動曲線類型 (Motion profile type)
##### 17.7.2.2 2. 速度控制迴路
- 可選擇使用位置編碼器微分或獨立速度感測器(目前暫不支援)
- 提供速度實際值回饋
##### 17.7.2.3 3. 監控功能
- 速度視窗監控: 當實際速度在目標速度的容許範圍內時，設定 target reached 位元
- 速度閾值監控: 當速度低於設定閾值時，表示軸處於靜止狀態
#### 17.7.3 3. PV Mode 適用場景
- 輸送帶速度控制
- 風扇或泵浦轉速控制
- 需要平滑加減速的速度控制應用
- 不需要精確位置控制的場合

<!-- page 136 -->
#### 17.7.4 4. 控制架構

<!-- fig doc_id=canopen-zh page=136 id=p136-f1 kind=other -->
[圖] 17.7.4 4. 控制架構
Target velocity (60FFh)
Limit function
Velocity limit
Max profile velocity (607Fh)
Minimum comparator
Max motor speed (6080h)
Velocity demand value (606Bh)
Multiplier
Control effort
Trajectory Generator
Profile acceleration (6083h)
Profile deceleration (6084h)
Limit function
Quick stop deceleration (6085h)
Max acceleration (60C5h)
Max deceleration (60C6h)
Velocity controller
Motion profile type (6086h)(暫不支援)
Polarity (607Eh)(暫不支援)
Sensor selection code (606Ah)(暫不支援)
Position actual value (6064h)
d/dt
Velocity sensor selection
Velocity [inc/s]
Velocity sensor actual value (6069h)暫不支援
Polarity (607Eh)(暫不支援)
Multiplier
Velocity actual value (606Ch)
<!-- /fig -->

#### 17.7.5 5. 物件 Polarity(607Eh)替代方案

目前暫不支援物件 Polarity(607Eh)，若有方向需要相反之需求，可以透過設定物件 M1: 馬達轉向 CW 定義

- Index = 3001h
- SubIndex = 05h
- 0 = 正常, 1 = 相反
- 設定完成後需要重新上電

#### 17.7.6 6. Controlword 位元定義 (PV Mode)

| Bit | 名稱 | 功能說明 |
|---|---|---|
| 8 | Halt | 0：執行或繼續運動<br>1：根據 halt option code 停止軸 |

<!-- page 137 -->
#### 17.7.7 7. Statusword 位元定義 (PV Mode)

| Bit | 名稱 | 功能說明 |
|---|---|---|
| 10 | Target reached | 0：目標未達到 (Halt=0) 或軸正在減速 (Halt=1)<br>1：目標已達到 (Halt=0) 或軸速度為 0 (Halt=1) |
| 12 | Speed | 0：速度不等於 0<br>1：速度等於 0 |
| 13 | Max slippage error | 0：未達到最大滑差<br>1：達到最大滑差 |

#### 17.7.8 8. PV Mode 相關物件表格

17.7.8.1 核心控制物件
| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 60FFh | Target velocity (目標速度) | Integer32(rw) | 設定馬達的目標速度值 | 使用者定義速度單位<br>決定馬達運動方向和速度<br>每個週期可更新 |
| 606Ch | Velocity actual value (速度實際值) | Integer32(ro) | 讀取馬達當前實際速度 | 使用者定義速度單位 |
| 6083h | Profile acceleration (加速度) | Unsigned32(rw) | 設定加速過程的加速度 | 使用者定義加速度單位 |
| 6084h | Profile deceleration (減速度) | Unsigned32(rw) | 設定減速過程的減速度 | 使用者定義加速度單位 |
| 6085h | Quick stop deceleration (急停減速度) | Unsigned32(rw) | 急停時使用的減速度 | 使用者定義加速度單位<br>用於緊急停止<br>配合 Quick stop option code 使用 |
| 606Bh | Velocity demand value (速度需求值) | Integer32(ro) | 軌跡產生器的輸出值 | 使用者定義速度單位 |
| 606Dh | Velocity window (速度窗口) | Unsigned16(rw) | 判斷是否到達目標速度的容許範圍 | 使用者定義速度單位<br>Velocity actual value 在 Target velocity ± 此值 範圍內會開始計時, 計時時間超過 Velocity window time (速度窗口時間)時, status word bit 10(target reach) = 1 |
| 606Eh | Velocity window time (速度窗口時間) | Unsigned16(rw) | 速度在窗口內需維持的時間 | 單位: ms<br>見上 |
| 606Fh | Velocity threshold (速度閾值) | Unsigned16(rw) | 判斷馬達是否靜止的閾值 | 使用者定義速度單位<br>Velocity actual value < 此值 時會開始計時, 計時時間超過 Velocity threshold time (速度閾值時間)時, status word bit 12 = 1 |

<!-- page 138 -->

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 6070h | Velocity threshold time (速度閾值時間) | Unsigned16(rw) | 速度低於閾值需維持的時間 | 單位: ms<br>見上 |
| 607Fh | Max profile velocity (最大輪廓速度) | Unsigned32(rw) | 限制最大允許速度 | 使用者定義速度單位 |
| 6080h | Max motor speed (馬達最大速度) | Unsigned32(rw) | 馬達物理極限速度 | 使用者定義單位<br>來自馬達規格 |

### 17.8 Cyclic synchronous velocity mode (CSV)

#### 17.8.1 1. 模式概述

Cyclic Synchronous Velocity Mode (CSV Mode) 是一種即時速度控制模式。在此模式下,軌跡產生器位於控制器端,而非驅動器內部。控制器以同步週期的方式持續發送目標速度給驅動器,驅動器執行速度控制與扭矩控制。此模式允許透過通訊系統完成位置迴路的閉環控制。

與 PV Mode 的主要差異:

- CSV: 控制器直接給定速度,驅動器不進行軌跡規劃
- PV: 驅動器內部有軌跡產生器,會根據加減速參數自動規劃速度曲線

#### 17.8.2 2. 主要功能特點

17.8.2.1 1. 即時速度控制

- 控制器每個週期發送 Target velocity
- 無內部軌跡產生器,直接使用給定速度值
- 適合需要外部同步或複雜運動規劃的應用

17.8.2.2 2. 前饋補償功能

- 可選的 Velocity offset:允許兩個來源疊加速度命令
- 可選的 Torque offset:提供扭矩前饋補償

17.8.2.3 3. 位置回饋

- 提供 Position actual value 給控制器
- 允許控制器端閉合位置迴路

17.8.2.4 4. 時間同步

- 使用 Interpolation time period 定義更新週期
- 支援週期間插值運算

#### 17.8.3 3. CSV Mode 適用場景

- 多軸同步運動控制
- 需要主控端統一規劃軌跡
- 電子凸輪、電子齒輪等應用

<!-- page 139 -->
- 需要精確時間同步的場合
- 上位控制器具有強大運算能力時

#### 17.8.4 4. 控制架構

<!-- fig doc_id=canopen-zh page=139 id=p139-f1 kind=other -->
[圖] 17.8.4 4. 控制架構
Torque offset (60B2h)
Velocity offset (60B1h)
Target velocity (60FFh)
Velocity control
Torque control
Torque actual value (6077h)
Velocity actual value (606Ch)
Position actual value (6064h)
M
S
<!-- /fig -->

<!-- page 140 -->
<!-- fig doc_id=canopen-zh page=140 id=p140-f1 kind=other -->
[圖] 17.8.4 4. 控制架構
Velocity offset (60B1h)
Target velocity (60FFh)
Multiplier
Polarity(607Eh)
(暫不支援)
Max motor speed (6080h)
Multiplier
Polarity(607Eh)
(暫不支援)
Velocity sensor actual value (6069h)(暫不支援)
Quick-stop deceleration (6085h)
Quick-stop option code (605Ah)
Motion profile type (6086h)(暫不支援)
Interpolation time period (60C2h)
Torque offset (60B2h)
Multiplier
Motor rated torque (6076h)
Max torque (6072h)
Multiplier
Motor rated torque (6076h)
Drive control function
Velocity actual value (606Ch)
Velocity sensor actual value (6069h)(暫不支援)
Torque actual value (6077h)
<!-- /fig -->

#### 17.8.5 5. 物件 Polarity(607Eh)替代方案

目前暫不支援物件 Polarity(607Eh)，若有方向需要相反之需求，可以透過設定物件 M1: 馬達轉向 CW 定義

- Index = 3001h
- SubIndex = 05h
- 0 = 正常, 1 = 相反
- 設定完成後需要重新上電

#### 17.8.6 6. Controlword 位元定義 (CSV Mode)

| Bit | 名稱 | 功能說明 |
|---|---|---|
| 8 | Halt | 0：執行或繼續運動<br>1：根據 halt option code 停止軸 |

<!-- page 141 -->
#### 17.8.7 7. Statusword 位元定義 (CSV Mode)

| Bit | 名稱 | 功能說明 |
|---|---|---|
| 10 | Reserved | 保留 (CSV Mode 不使用) |
| 12 | Drive follows command value | 0：驅動器不跟隨命令值<br>Target velocity 被忽略<br>1：驅動器跟隨命令值<br>Target velocity 用作速度控制輸入 |
| 13 | Reserved | 保留 (CSV Mode 不使用) |

#### 17.8.8 8. CSV Mode 核心物件表格

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 60FFh | Target velocity (目標速度) | Integer32(rw) | 控制器發送的目標速度值 | 使用者定義速度單位<br>每個同步週期更新<br>直接作為速度控制輸入 |
| 606Ch | Velocity actual value (速度實際值) | Integer32(ro) | 回報當前實際速度 | 使用者定義速度單位 |
| 60B1h | Velocity offset (速度偏移) | Integer32(rw) | 疊加到目標速度的偏移量 | 使用者定義速度單位<br>允許雙來源速度控制<br>最終速度 = Target velocity + Velocity offset |
| 60B2h | Torque offset (扭矩偏移) | Integer16(rw) | 扭矩前饋補償值 | 千分之額定扭矩<br>用於改善動態響應<br>疊加到扭矩控制輸出 |
| 6064h | Position actual value (位置實際值) | Integer32(ro) | 回報當前位置 | 使用者定義位置單位 |
| 6077h | Torque actual value (扭矩實際值) | Integer16(ro) | 回報當前扭矩 | 千分之額定扭矩 |
| 60C2h | Interpolation time period (插值時間週期) | Record | 定義同步週期時間 | Sub-index 01: 週期值<br>Sub-index 02: 時間指數<br>用於週期間插值 |
| 6080h | Max motor speed (馬達最大速度) | Unsigned32(rw) | 限制馬達最高轉速 | 使用者定義單位<br>來自馬達規格 |
| 6085h | Quick stop deceleration (急停減速度) | Unsigned32(rw) | 急停時的減速度 | 使用者定義加速度單位<br>配合 Quick stop 功能 |
| 6072h | Max torque (最大扭矩) | Unsigned16(rw) | 最大允許扭矩 | 千分之額定扭矩<br>扭矩限制保護 |

<!-- page 142 -->
#### 17.8.9 9. 重要注意事項

1. CSV Mode 無內部軌跡規劃: 所有加減速規劃由控制器完成
2. 實時性要求高: 每個週期都必須準時更新 Target velocity
3. Bit 12 很重要: 確認驅動器是否接受並使用目標速度
4. 通訊延遲影響: 網路延遲會直接影響控制性能

### 17.9 Profile torque mode (PT)

#### 17.9.1 1. 概述

Profile Torque Mode (PT Mode) 是扭矩控制模式，允許上位控制器設定目標扭矩，驅動器透過內建的軌跡產生器來控制馬達輸出扭矩。此模式適用於需要精確力量控制的應用，如張力控制、壓力控制等。

#### 17.9.2 2. 核心概念

17.9.2.1 扭矩控制特性

- 直接力量控制：控制馬達輸出扭矩而非位置或速度
- 軌跡產生器：平滑的扭矩變化曲線
- 扭矩限制：保護機械和馬達安全

#### 17.9.3 3. PT Mode 適用場景

- 張力控制：捲繞機、紡織機械
- 壓力控制：壓機、夾具
- 測試設備：扭矩測試、負載模擬
- 攪拌應用：需要恆定攪拌力
- 制動系統：可控制動力

#### 17.9.4 4. 注意事項

1. 防止失控：純扭矩控制下，若無外力抵抗會持續加速
2. 校準重要性：確保額定扭矩/電流設定正確
3. 響應時間：扭矩斜率影響系統響應速度
4. 線性度：實際扭矩輸出可能受馬達特性影響

PT Mode 適合需要精確力量控制但不要求位置精度的應用，使用時需注意安全保護措施。

<!-- page 143 -->
#### 17.9.5 5. 控制架構

<!-- fig doc_id=canopen-zh page=143 id=p143-f1 kind=other -->
[圖] 17.9.5 5. 控制架構
Target torque (6071h)
Target slope (6087h)[手冊不一致：本處印 Target slope (6087h)；p144、p148 表列 Torque slope (6087h)]
Torque profile type (6088h)
Trajectory generator
Torque demand (6074h)
Controlword (6040h)
Max torque (6072h)
Torque control and power stage
Max current (6073h)
Motor rated torque (6076h)
Motor rated current (6075h)
Motor
Torque actual value (6077h)
Current actual value (6078h)
DC link voltage (6079h)
<!-- /fig -->

#### 17.9.6 6. Controlword 位元定義 (PT Mode)

| Bit | 名稱 | 功能說明 |
|---|---|---|
| 8 | Halt | 0：執行或繼續運動<br>1：根據 halt option code 停止軸 |

#### 17.9.7 7. Statusword 位元定義 (PT Mode)

| Bit | 名稱 | 功能說明 |
|---|---|---|
| 10 | Target reached | 0：目標扭矩未達到 (Halt=0) 或軸正在減速 (Halt=1)<br>1：目標扭矩已達到 (Halt=0) 或軸速度為 0 (Halt=1) |

#### 17.9.8 7. PT Mode 核心物件表格[手冊疑似錯誤：本節編號 7 與前節 17.9.7 的編號重複；原樣保留]

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 6071h | Target torque | Unsigned16(rw) | 目標扭矩值 | 千分之額定電流 |

<!-- page 144 -->

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 6077h | Torque actual value | Integer16(ro) | 扭矩實際值 | 千分之額定電流 |
| 6087h[手冊不一致：本處表列 Torque slope (6087h)；p143 圖標 Target slope (6087h)] | Torque slope | Unsigned32(rw) | 扭矩變化率 | 千分之額定電流/秒 |
| 6072h | Max torque | Unsigned16(rw) | 最大允許扭矩 | 千分之額定電流 |
| 6073h | Max current | Unsigned16(rw) | 最大允許電流 | 千分之額定電流 |
| 6074h | Torque demand | Integer16(ro) | 軌跡產生器輸出值 | 千分之額定電流 |
| 6075h | Motor rated current | Unsigned32(rw) | 馬達額定電流 | mA |
| 6078h | Current actual value | Integer16(ro) | 電流實際值 | 千分之額定電流 |
| 6079h | DC link circuit voltage | Unsigned32(ro) | DC Bus 電壓 | mV |
| 60E0h | Positive torque limit | Unsigned16(rw) | 正向扭矩限制 | 千分之額定電流 |
| 60E1h | Negative torque limit | Unsigned16(rw) | 負向扭矩限制 | 千分之額定電流 |

#### 17.9.9 8. 扭矩值表示方式

扭矩值使用千分比 (‰) 表示，相對於額定扭矩：

- 1000 = 100% 額定扭矩
- 500 = 50% 額定扭矩
- -1000 = -100% 額定扭矩（反向）

### 17.10 Cyclic synchronous torque mode (CST)

#### 17.10.1 1. 模式概述

Cyclic Synchronous Torque Mode (CST Mode) 是一種即時扭矩控制模式。在此模式下,軌跡產生器位於控制器端,控制器以同步週期的方式持續發送目標扭矩給驅動器,驅動器直接執行扭矩控制。此模式允許透過通訊系統完成速度迴路與位置迴路的閉環控制。

與其他扭矩模式的主要差異:

- CST Mode: 控制器直接給定扭矩,驅動器不進行軌跡規劃,適合高頻率控制
- Torque Profile Mode: 驅動器內部有軌跡產生器,會根據扭矩斜率參數自動規劃扭矩曲線

#### 17.10.2 2. 主要功能特點

17.10.2.1 1. 即時扭矩控制

- 控制器每個週期發送 Target torque
- 無內部軌跡產生器,直接使用給定扭矩值
- 最底層的控制模式,響應速度最快

17.10.2.2 2. 前饋補償功能

- 可選的 Torque offset:允許兩個來源疊加扭矩命令
- 最終扭矩 = Target torque + Torque offset

<!-- page 145 -->
17.10.2.3 3. 完整感測器回饋

- Position actual value:位置回饋
- Velocity actual value:速度回饋
- Torque actual value:扭矩回饋
- 允許控制器端閉合速度與位置迴路

17.10.2.4 4. 時間同步

- 使用 Interpolation time period 定義更新週期
- 支援週期間插值運算

17.10.2.5 5. 扭矩限制功能

- 可選的速度限制功能
- 可選的加速度限制功能
- 防止失控時速度過高

#### 17.10.3 3. CST Mode 適用場景

- 力量控制應用 (組裝、打磨、拋光)
- 張力控制 (收卷、放卷)
- 重力補償
- 需要精確力量控制的場合
- 上位控制器實現完整的位置/速度/扭矩三環控制

<!-- page 146 -->
#### 17.10.4 4. 控制架構

<!-- fig doc_id=canopen-zh page=146 id=p146-f1 kind=other -->
[圖] 17.10.4 4. 控制架構
Max torque (6072h)
Positive torque limit value (60E0h)
High velocity limit value (60C9h)
Low velocity limit valuea(60C8h)
Max motor speed (6080h)
Max acceleration (60C5h)
Torque slope (60B7h)[手冊不一致：本處印 60B7h；p148 物件表為 6087h]
Torque offset (60B2h)
Target torque (6071h)
+
Ramp function
Acceleration limitation
Velocity limitation
Torque demand (6074h)
Torque control
M
S
Max deceleration (60C6h)
Negative torque limit value (60E1h)
Torque limitation option code (60CAh)
Torque limitation status (60CCh)
Torque actual value (6077h)
Acceleration actual value (60CBh)
Velocity actual value (606Ch)
Position actual value (6064h)
<!-- /fig -->

#### 17.10.5 5. Controlword 位元定義 (CST Mode)

| Bit | 名稱 | 說明 |
|---|---|---|
| 8 | Halt | 0：執行或繼續運動<br>1：根據 halt option code 停止軸 |

#### 17.10.6 6. Statusword 位元定義 (CST Mode)

| Bit | 名稱 | 說明 |
|---|---|---|
| 10 | Reserved | 保留 (CST Mode 不使用) |
| 12 | Drive follows command value | 0：驅動器不跟隨命令值 |

<!-- page 147 -->

| Bit | 名稱 | 說明 |
|---|---|---|
| 12 | Drive follows command value | Target torque 被忽略<br>1：驅動器跟隨命令值<br>Target torque 用作扭矩控制輸入 |
| 13 | Reserved | 保留 (CST Mode 不使用) |

#### 17.10.7 7. CST Mode 核心物件表格

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 6071h | Target torque (目標扭矩) | Integer16(rw) | 控制器發送的目標扭矩值 | 千分之額定電流<br>每個同步週期更新 |
| 6077h | Torque actual value (扭矩實際值) | Integer16(ro) | 回報當前實際扭矩 | 千分之額定電流 |
| 60B2h | Torque offset (扭矩偏移) | Integer16(rw) | 疊加到目標扭矩的偏移量 | 千分之額定電流<br>允許雙來源扭矩控制<br>最終扭矩 = Target torque + Torque offset |
| 606Ch | Velocity actual value (速度實際值) | Integer32(ro) | 回報當前速度 | 使用者定義速度單位 |
| 60C2h | Interpolation time period (插值時間週期) | Record | 定義同步週期時間 | Sub-index 01: 週期值<br>Sub-index 02: 時間指數<br>用於週期間插值 |
| 6072h | Max torque (最大扭矩) | Unsigned16(rw) | 最大允許扭矩 | 千分之額定電流 |
| 60E0h | Positive torque limit value (正向扭矩限制) | Unsigned16(rw) | 正向最大扭矩 | 千分之額定電流 |
| 60E1h | Negative torque limit value (負向扭矩限制) | Unsigned16(rw) | 負向最大扭矩 | 千分之額定電流 |
| 6080h | Max motor speed (馬達最大速度) | Unsigned32(rw) | 限制馬達最高轉速 | 使用者定義單位<br>硬體保護 |
| 6075h | Motor rated current (馬達額定電流) | Unsigned32(rw) | 馬達銘牌電流 | mA |
| 6078h | Current actual value (電流實際值) | Integer16(ro) | 實際電流值 | 千分之額定電流 |
| 6079h | DC link circuit voltage (直流鏈電壓) | Unsigned32(ro) | DC Bus 電壓 | mV |
| 60CAh | Torque limitation option code (扭矩限制選項) | Integer8(rw) | 限制行為設定 | 0: 無限制 (相容模式)<br>1: 扭矩減至零<br>2: 在 ±斜坡輸出範圍內<br>3: 複雜限制邏輯<br>4: 全範圍限制 |

當 Torque limitation option code (扭矩限制選項) 不為 0 時，還會用到底下物件

<!-- page 148 -->

| Object | Description | Data Type | 功能說明 | 重要注意事項 |
|---|---|---|---|---|
| 60C8h | Low velocity limit value (低速限制值) | Integer32(rw) | 速度下限值 | 使用者定義速度單位 |
| 60C9h | High velocity limit value (高速限制值) | Integer32(rw) | 速度上限值 | 使用者定義速度單位 |
| 60CBh | Acceleration actual value (加速度實際值) | Integer32(ro) | 實際加速度值 | 使用者定義加速度單位 |
| 60CCh | Torque limitation status (扭矩限制狀態) | Unsigned8(ro) | 限制功能狀態 | Bit 0: Torque demand = Ramp input<br>Bit 1: 高速限制啟動<br>Bit 2: 低速限制啟動<br>Bit 3: 加速度限制啟動<br>Bit 4: 減速度限制啟動 |
| 60C5h | Max acceleration (最大加速度) | Unsigned32(rw) | 加速度上限 | 使用者定義加速度單位 |
| 60C6h | Max deceleration (最大減速度) | Unsigned32(rw) | 減速度上限 | 使用者定義加速度單位 |
| 6087h[手冊不一致：本處 Torque slope (6087h)；p143 圖標 Target slope (6087h)，p146 圖示 Torque slope (60B7h)] | Torque slope (扭矩斜率) | Unsigned32(rw) | 扭矩變化率 | 千分之額定電流/秒 |

Torque Limitation Option Code (60CAh) 詳細說明
| 值 | 限制行為 |
|---|---|
| 0 | 無速度或加速度限制 (標準 CST 相容模式) |
| 1 | 扭矩僅減至零 (單向限制) |
| 2 | 扭矩可在 -斜坡輸出 ~ +斜坡輸出 範圍內調整 |
| 3 | 依斜坡輸出正負值決定限制範圍:<br>- 斜坡=0: 扭矩=0<br>- 斜坡>0: 可調整至 +斜坡 或 -Negative limit<br>- 斜坡<0: 可調整至 -斜坡 或 +Positive limit |
| 4 | 全範圍限制: +Positive limit ~ -Negative limit |

#### 17.10.8 8. 重要注意事項

1. CST 是最底層控制: 所有速度/位置控制由上位完成,驅動器僅執行扭矩控制
2. 扭矩單位: 所有扭矩值以千分之額定扭矩表示
3. 安全考量:
   - 純扭矩控制可能導致速度失控
   - 必須設定合適的 Max torque 與速度限制
4. 應用範例:
   - 張力控制: 恆定張力但允許速度變化
   - 力量控制: 組裝時給定壓力
   - 重力補償: 依位置計算所需支撐扭矩
5. Bit 12 很重要: 確認驅動器是否接受並使用目標扭矩
6. 通訊延遲影響: 網路延遲會直接影響控制性能,需要高即時性

<!-- page 149 -->
### 17.11 TwinCAT3 使用 BeckHoff EK1100 + EL6751 與驅動器連線

- 確認參數設置
  - 參數 01-11: M1 控制模式 = 5 (CIA402_CAN)
    - Indexv= 0x3001 ( 0x3000 + 01 )
    - SubIndex = 0x0B ( 11 )
    - 預設值 = 5
  - 參數 09-32: RS485/CAN 選擇 = 1 (CAN)
    - Index = 0x3009( 0x3000 + 09 )
    - SubIndex = 0x20 ( 32 )
    - 預設值 = 1
  - 參數 09-22: CAN Baud-Rate = 4 (1000K)
    - Index = 0x3009( 0x3000 + 09 )
    - SubIndex = 0x16 ( 22 )
    - 預設值 = 4
  - 參數設定完成後需要重新上電
  - 每個參數有大約 10 萬次的寫入限制, 超過寫入次數可能導致驅動器損壞, 請小心使用[手冊疑似錯誤：警語每組重複印 3 次（共 6 次）；原樣保留]
  - 每個參數有大約 10 萬次的寫入限制, 超過寫入次數可能導致驅動器損壞, 請小心使用[手冊疑似錯誤：警語每組重複印 3 次（共 6 次）；原樣保留]
  - 每個參數有大約 10 萬次的寫入限制, 超過寫入次數可能導致驅動器損壞, 請小心使用[手冊疑似錯誤：警語每組重複印 3 次（共 6 次）；原樣保留]
- 設定 Node ID
  - 參數 09-19: RS485/CAN ID
    - Index = 0x3009( 0x3000 + 09 )
    - SubIndex = 0x13 ( 19 )
    - 預設值 = 1
  - 參數設定完成後需要重新上電
  - 每個參數有大約 10 萬次的寫入限制, 超過寫入次數可能導致驅動器損壞, 請小心使用[手冊疑似錯誤：警語每組重複印 3 次（共 6 次）；原樣保留]
  - 每個參數有大約 10 萬次的寫入限制, 超過寫入次數可能導致驅動器損壞, 請小心使用[手冊疑似錯誤：警語每組重複印 3 次（共 6 次）；原樣保留]
  - 每個參數有大約 10 萬次的寫入限制, 超過寫入次數可能導致驅動器損壞, 請小心使用[手冊疑似錯誤：警語每組重複印 3 次（共 6 次）；原樣保留]
- TwinCAT3 開新專案
- Scan
  - 找到裝置後設定 BaudRate = 1000K ( 1M )
  - Activate Free Run
<!-- page 150 -->
<!-- fig doc_id=canopen-zh page=150 id=p150-f1 kind=other -->
[圖] 17.11 TwinCAT3 使用 BeckHoff EK1100 + EL6751 與驅動器連線
EK1100_OMS1_Demo - TcXaeShell
Quick Launch (Ctrl+Q)
File
Edit
View
Project
Build
Debug
TwinCAT
TwinCAT HMI
PLC
Team
Scope
Tools
Window
Help
Back
Build 4024.65 (Loaded)
EK1100_OMS1_Demo
<Local>
Solution Explorer
Search Solution Explorer (Ctrl+;)
Solution 'EK1100_OMS1_Demo' (1 project)
EK1100_OMS1_Demo
SYSTEM
MOTION
PLC
SAFETY
C++
VISION
ANALYTICS
I/O
Devices
Device 3 (EtherCAT)
Image
Image-Info
SyncUnits
Inputs
Outputs
InfoData
Term 1 (EK1100)
Device 1 (EL6751)
Image
Inputs
Box 1 (01-OMS1C-N010RE)
Mappings
Solution Explorer
Team Explorer
TcXaeShell
Activate Free Run
是(Y)
否(N)
Output
Show output from:
TwinCAT
Error List
Output
Properties
Toolbox
Ln 1
Col 1
Ch 1
INS
Add to Source Control
<!-- /fig -->
- 在 Box1 點右鍵 → Load PDOs from EDS file…
<!-- page 151 -->
<!-- fig doc_id=canopen-zh page=151 id=p151-f1 kind=other -->
[圖] 17.11 TwinCAT3 使用 BeckHoff EK1100 + EL6751 與驅動器連線
EK1100_OMS1_Demo - TcXaeShell
File
Edit
View
Project
Build
Debug
TwinCAT
TwinCAT HMI
PLC
Team
Scope
Tools
W
Back
Build 4024.65 (Loaded)
ocal>
Insert TxPDO
Insert RxPDO
Load PDOs from EDS file...
Add New Item... Ins
Add Existing Item... Shift+Alt+A
Insert New Item...
Insert Existing Item...
Remove Del
Rename
Save Box 1 (01-OMS1C-N010RE) As...
Copy Ctrl+C
Cut Ctrl+X
Paste Ctrl+V
Paste with Links
Independent Project File
Disable
Solution Explorer
Search Solution Explorer (Ctrl+
VISION
ANALYTICS
I/O
Devices
Device 3 (Eth
Image
Image-Inf
SyncUnits
Inputs
Outputs
InfoData
Term 1 (E
Device 1 (EL6
Image
Inputs
Box 1 (01-OMS1C-N010RE)
Inputs
Outputs
TxPDO 1
TxPDO 2
TxPDO 3
Output
Show output from:
TwinCAT
<!-- /fig -->
- 選擇並開啟檔案
<!-- page 152 -->
<!-- fig doc_id=canopen-zh page=152 id=p152-f1 kind=other -->
[圖] 17.11 TwinCAT3 使用 BeckHoff EK1100 + EL6751 與驅動器連線
開啟舊檔
EK1100_OMS1_Demo [來源遮擋：背景標題被對話框遮住]
<Local> [來源遮擋：背景工具列被對話框遮住]
電腦
本機磁碟 (D:)
EtherCAT
搜尋 EtherCAT
組合管理
新增資料夾
桌面
最近的位置
媒體櫃
文件
音樂
視訊
圖片
電腦
本機磁碟 (C:)
本機磁碟 (D:)
網路 [來源遮擋：視窗邊緣裁切]
名稱
修改日期
類型
OMS1MD1_V0100_20251104_R10.eds 2025/11/4 下午 0... EDS 檔案
檔案名稱(N): OMS1MD1_V0100_20251104_R10.e
CANopen EDS File (*.eds)
開啟舊檔(O)
取消
EK1100_OMS1_Demo - TcXaeShell [來源遮擋：背景視窗標題被對話框遮住]
TcXaeShell
Old PDOs will be deleted
是(Y)
否(N)
<!-- /fig -->
- MOTION 點右鍵-> Add New Item…
  - 選擇 NC/PTP NCI Configuration
<!-- page 153 -->
<!-- fig doc_id=canopen-zh page=153 id=p153-f1 kind=other -->
[圖] 17.11 TwinCAT3 使用 BeckHoff EK1100 + EL6751 與驅動器連線
earch Solution Explorer (Ctrl+;)
Solution 'EK1100_OMS1_Demo' (1 project)
EK1100_OMS1_Demo
SYSTEM
MOTION
PLC
SAFET
C++
VISIO
ANAL
I/O
De
Device 3 (EtherCAT)
Image
Add New Item... Ins
Add Existing Item... Shift+Alt+A
Rename
Paste Ctrl+V
Paste with Links
Hide MOTION Configuration
Insert Motion Configuration
Type:
NC/PTP NCI Configuration
Configuration [來源遮擋：前置名稱被紅框遮住]
Ok
Cancel
Name:
NC-Task 1
<!-- /fig -->
- Axes 點右鍵-> Add New Item…
  - 選擇 Continuous Axis
<!-- page 154 -->
<!-- fig doc_id=canopen-zh page=154 id=p154-f1 kind=other -->
[圖] 17.11 TwinCAT3 使用 BeckHoff EK1100 + EL6751 與驅動器連線
Solution 'EK1100_OMS1_Demo' (1 project)
EK1100_OMS1_Demo
SYSTEM
MOTION
NC-Task 1 SAF
NC-Task 1 SVB
Image
Tables
Objects
Axes
PLC
SAFETY
C++
VISION
ANALYTI
I/O
Devic
De
[來源遮擋：選單遮住該列，無可辨識文字]
Image-Info
Add New Item... Ins
Add Existing Item... Shift+Alt+A
Rename
Add New Folder...
Paste Ctrl+V
Paste with Links
Disable
Insert NC Axis
Name:
Axis 1
Multiple:
1
OK
Cancel
Type:
Continuous Axis
Parameter:
(default)
Comment:
<!-- /fig -->
- 設定 Axis Type = CANOpen DS402/Profile MDP 742(e.g. EtherCAT CoE Drive)
<!-- page 155 -->
<!-- fig doc_id=canopen-zh page=155 id=p155-f1 kind=other -->
[圖] 17.11 TwinCAT3 使用 BeckHoff EK1100 + EL6751 與驅動器連線
EK1100_OMS1_Demo - TcXaeShell
File
Edit
View
Project
Build
Debug
TwinCAT
TwinCAT HMI
PLC
Team
Scope
Tools
Window
Help
Back
Build 4024.65 (Loaded)
EK1100_OMS1_Demo
<Local>
Solution Explorer
Search Solution Explorer (Ctrl+;)
Solution 'EK1100_OMS1_Demo' (1 project)
EK1100_OMS1_Demo
SYSTEM
MOTION
NC-Task 1 SAF
NC-Task 1 SVB
Image
Tables
Objects
Axes
Axis 1
Enc
Inputs
Outputs
Drive
Inputs
In
Outputs
Out
nDataOut1
nDataOut2
EK1100_OMS1_Demo
General
Settings
Parameter
Dynamics
Online
Functions
Coupling
Compensation
Link To I/O...
Link To PLC...
Axis Type:
CANopen DS402/Profile MDP 742 (e.g. EtherCAT CoE Drive)
Unit:
mm
Display (Only)
Position:
µm
Modulo
Velocity:
mm/min
Result
Position:
Velocity:
Acceleration:
Jerk:
mm
mm/s
mm/s2
mm/s3
Axis Cycle Time / Access Divider
Divider:
1
Cycle Time (ms):
2.000
Modulo:
0
<!-- /fig -->
- 建立連結 Position Actual Value
  - Axes → Axis 1 → Enc → Inputs → In → nData1 點右鍵 → Change Link…
  - 選擇 Position Actual Value 點 Ok
<!-- page 156 -->
<!-- fig doc_id=canopen-zh page=156 id=p156-f1 kind=other -->
[圖] 17.11 TwinCAT3 使用 BeckHoff EK1100 + EL6751 與驅動器連線
Image
Tables
Objects
Axes
Axis 1
Enc
Inputs
In
nData [來源遮擋：選單遮住名稱尾端]
nData
nState
nState
nState
nState
nData
nData
nData
nData
nState
nState
nState
nState
nDcInp
nData
Outputs
Type:
UINTAF
Group:
Inputs
Address:
128 (0x8
Linked to...
Comment:
Change Link...
Clear Link(s)
Go To Link Variable
Take Name Over from linked Variable
Display Mode
Rename
Move Address...
Online Write...
Online Force...
Release Force
Add to Watch
Remove from Watch
<!-- /fig -->
<!-- page 157 -->
<!-- fig doc_id=canopen-zh page=157 id=p157-f1 kind=other -->
[圖] 17.11 TwinCAT3 使用 BeckHoff EK1100 + EL6751 與驅動器連線
Attach Variable nDataIn1 (Input)
Search:
I/O
Devices
Device 3 (EtherCAT)
SyncUnits
Term 2 (EL6751)
<unreferenced>
ObjectId > IB 1566.0, OTCID [4.0]
Device 1 (EL6751)
Box 1 (01-OMS1C-N010RE)
TxPDO 1
Position Actual Value > IB 3.0, DINT [4.0]
TxPDO 2
Velocity Actual Value > IB 7.0, DINT [4.0]
Var_60FD_00 > IB 11.0, UDINT [4.0]
TxPDO 3
Acceleration Actual Value > IB 15.0, DINT [4.0]
Show Variables
Only Unused
Exclude disabled
Exclude other Devices
Exclude same Image
Show Tooltips
Sort by Address
Show Variable Groups
Collapse last Level
Show Variable Types
Matching Type
Matching Size
All Types
Array Mode
Offsets
Continuous
Ignore Gaps
Show Dialog
Variable Name / Comment
/ Hand over
/ Take over
Cancel
OK
<!-- /fig -->
- 建立連結 Statusword
  - Axes → Axis 1 → Drive → Inputs → In → nState1 跟 nState2( 按 Shift 同時選這兩個 ) 點右鍵 → Change Multi Link…
  - 選擇 Statusword 點 Ok
<!-- page 158 -->
<!-- fig doc_id=canopen-zh page=158 id=p158-f1 kind=other -->
[圖] 17.11 TwinCAT3 使用 BeckHoff EK1100 + EL6751 與驅動器連線
Axes
Axis 1
Enc
Inputs
Outputs
Drive
Inputs
In
nDataIn1
nDataIn2
nState1
nState2
nState3
nState4
nDataIn3
nDataIn4
nDataIn5
nDataIn6
nState5[來源遮擋：部分遮擋，可辨識]
Copy Ctrl+C
Cut Ctrl+X
Paste with Links
Change Multi Link...
Clear Link(s)
<!-- /fig -->
<!-- page 159 -->
<!-- fig doc_id=canopen-zh page=159 id=p159-f1 kind=other -->
[圖] 17.11 TwinCAT3 使用 BeckHoff EK1100 + EL6751 與驅動器連線
Attach Variable 2.0 Byte(s) (Input)
Search:
<unreferenced>
State > IB 1570.0, UINT [2.0]
SlaveCount > IB 1572.0, UINT [2.0]
Frm0State > IB 1520.0, UINT [2.0]
Frm0WcState > IB 1522.0, UINT [2.0]
Frm0InputToggle > IB 1524.0, UINT [2.0]
SlaveCount > IB 1530.0, UINT [2.0]
DevState > IB 1534.0, UINT [2.0]
ChangeCount > IB 1536.0, UINT [2.0]
DevId > IB 1538.0, UINT [2.0]
CfgSlaveCount > IB 1546.0, UINT [2.0]
Term 1 (EK1100)
State > IB 1548.0, UINT [2.0]
Term 2 (EL6751)
State > IB 1550.0, UINT [2.0]
AdsAddr
port > IB 1558.0, WORD [2.0]
Device 1 (EL6751)
CanState > IB 23.0, UINT [2.0]
Box 1 (01-OMS1C-N010RE)
TxPDO 1
Statusword > IB 0.0, UINT [2.0]
TxPDO 3
Torque Actual Value > IB 19.0, INT [2.0]
Show Variables
Only Unused
Exclude disabled
Exclude other Devices
Exclude same Image
Show Tooltips
Sort by Address
Show Variable Groups
Collapse last Level
Show Variable Types
Matching Type
Matching Size
All Types
Array Mode
Offsets
Continuous
Ignore Gaps
Show Dialog
Variable Name / Comment
/ Hand over
/ Take over
Cancel
OK
<!-- /fig -->
- 建立連結 Target Position
  - Axes → Axis 1 → Drive → Outputs → Out → nDataOut1 點右鍵 → Change Link…
  - 選擇 Target Position 點 Ok
<!-- page 160 -->
<!-- fig doc_id=canopen-zh page=160 id=p160-f1 kind=other -->
[圖] 17.11 TwinCAT3 使用 BeckHoff EK1100 + EL6751 與驅動器連線
Tables
Objects
Axes
Axis 1
Enc
Inputs
Outputs
Drive
Inputs
In
Outputs
Out
nDat [來源遮擋：選單遮住名稱尾端]
nDat
nCtrl
nCtrl
nCtrl
nCtrl
nDat
nDat
nDa
Type:
UIN T
Group:
Outpu
Address:
296 (0
Linked to...
Comment:
Change Link...
Clear Link(s)
Go To Link Variable
Take Name Over from linked Variable
Display Mode
Rename
<!-- /fig -->
<!-- page 161 -->
<!-- fig doc_id=canopen-zh page=161 id=p161-f1 kind=other -->
[圖] 17.11 TwinCAT3 使用 BeckHoff EK1100 + EL6751 與驅動器連線
Attach Variable nDataOut1 (Output)
Search:
I/O
Devices
Device 1 (EL6751)
Box 1 (01-OMS1C-N010RE)
RxPDO 1
Target Position > QB 3.0, DINT [4.0]
RxPDO 2
Target Velocity > QB 7.0, DINT [4.0]
Profile Velocity > QB 11.0, UDINT [4.0]
RxPDO 3
Profile Acceleration > QB 15.0, UDINT [4.0]
Profile Deceleration > QB 19.0, UDINT [4.0]
Show Variables
Only Unused
Exclude disabled
Exclude other Devices
Exclude same Image
Show Tooltips
Sort by Address
Show Variable Groups
Collapse last Level
Show Variable Types
Matching Type
Matching Size
All Types
Array Mode
Offsets
Continuous
Ignore Gaps
Show Dialog
Variable Name / Comment
/ Hand over
/ Take over
Cancel
OK
<!-- /fig -->
- 建立連結 Target Velocity
  - Axes → Axis 1 → Drive → Outputs → Out → nDataOut2 點右鍵 → Change Link…
  - 選擇 Target Velocity 點 Ok

<!-- page 162 -->

<!-- fig doc_id=canopen-zh page=162 id=p162-f1 kind=other -->
[圖] Axes → Axis 1 → Drive → Outputs → Out → nDataOut2 點右鍵 → Change Link…
…earch Solution Explorer (Ctrl+;)
Image
Tables
Objects
Axes
Axis 1
Enc
Inputs
Outputs
Drive
Inputs
In
Outputs
Out
nDa…
nDataOut2
nCtrl1
nCtrl2
…ataOu
…NTA [來源遮擋：選單遮住末字母]
…utputs
) (0x [來源遮擋：左側字元被選單遮住]
…t: 50
Full Name:
TINCAN [來源遮擋：畫面邊緣裁切]
Variable
Flags
Online…
Change Link...
Clear Link(s)
Go To Link Variable
Take Name Over from linked Variable
Display Mode
Rename
Move Address...
Online Write...
Online Force...
Release Force
Add to Watch
Remove from Watch
<!-- /fig -->

<!-- page 163 -->

<!-- fig doc_id=canopen-zh page=163 id=p163-f1 kind=other -->
[圖] 17.11 TwinCAT3 使用 BeckHoff EK1100 + EL6751 與驅動器連線
Attach Variable nDataOut2 (Output)
Search:
Show Variables
Only Unused
Exclude disabled
Exclude other Devices
Exclude same Image
Show Tooltips
Sort by Address
Show Variable Groups
Collapse last Level
Show Variable Types
Matching Type
Matching Size
All Types
Array Mode
Offsets
Continuous
Ignore Gaps
Show Dialog
Variable Name / Comment
Hand over
Take over
Cancel
OK
I/O
Devices
Device 1 (EL6751)
Box 1 (01-OMS1C-N010RE )
RxPDO 2
Target Velocity > QB 7.0, DINT [4.0]
Profile Velocity > QB 11.0, UDINT [4.0]
RxPDO 3
Profile Acceleration > QB 15.0, UDINT [4.0]
Profile Deceleration > QB 19.0, UDINT [4.0]
<!-- /fig -->

- 建立連結 Controlword
- Axes → Axis 1 → Drive → Outputs → Out → nCtrl1 跟 nCtrl2( 按 Shift 同時選這兩個 ) 點右鍵 → Change Multi Link…
- 選擇 Controlword 點 Ok

<!-- page 164 -->

<!-- fig doc_id=canopen-zh page=164 id=p164-f1 kind=other -->
[圖] Axes → Axis 1 → Drive → Outputs → Out → nCtrl1 跟 nCtrl2( 按 Shift 同時選這兩個 ) 點右鍵 → Change Multi Link…
…Objects
Axes
Axis 1
Enc
Inputs
Outputs
Drive
Inputs
In
Outputs
Out
nDataOut1
nDataOut2
nCtrl1
nCtr…
nCtr…
nCtr…
nDa…
nDa…
nDa…
nDa…
…tpu
Copy Ctrl+C
Cut Ctrl+X
Paste with Links
Change Multi Link...
Clear Link(s)
<!-- /fig -->

<!-- page 165 -->

<!-- fig doc_id=canopen-zh page=165 id=p165-f1 kind=other -->
[圖] 連線時將 OP Mode 設為 8(CSP)
Attach Variable 2.0 Byte(s) (Output)
Search:
Show Variables
Only Unused
Exclude disabled
Exclude other Devices
Exclude same Image
Show Tooltips
Sort by Address
Show Variable Groups
Collapse last Level
Show Variable Types
Matching Type
Matching Size
All Types
Array Mode
Offsets
Continuous
Ignore Gaps
Show Dialog
Variable Name / Comment
Hand over
Take over
Cancel
OK
I/O
Devices
Device 3 (EtherCAT)
Frm0Ctrl > QB 1520.0, UINT [2.0]
Frm0WcCtrl > QB 1522.0, UINT [2.0]
DevCtrl > QB 1534.0, UINT [2.0]
Device 1 (EL6751)
Box 1 (01-OMS1C-N010RE )
RxPDO 1
Controlword > QB 0.0, UINT [2.0]
<!-- /fig -->

- 連線時將 OP Mode 設為 8(CSP)
- Box1 → SDOs 點擊 Apend…
- 設定 Index = 0x6060, Subindex = 0, Length = 1, Value = 8, 點擊 Ok
- 設定 Index = 0x1600, Subindex = 0, Length = 1, Value = 0, 點擊 Ok
- 設定 Index = 0x1600, Subindex = 2, Length = 4, Value = 8, 點擊 Ok
- 設定 Index = 0x1600, Subindex = 0, Length = 1, Value = 3, 點擊 Ok

<!-- page 166 -->

<!-- fig doc_id=canopen-zh page=166 id=p166-f1 kind=other -->
[圖] 連線時將 OP Mode 設為 8(CSP)
EK1100_OMS1_Demo - TcXaeShell
File Edit View Project Build Debug TwinCAT TwinCAT HMI PLC Team Scope Tools Window Help
Build 4024.65 (Loaded)
EK1100_OMS1_Demo
<Local>
Solution Explorer
Search Solution Explorer (Ctrl+;)
ANALYTICS
I/O
Devices
Device 3 (EtherCAT)
Image
Image-Info
SyncUnits
Inputs
Outputs
InfoData
Term 1 (EK1100)
Device 1 (EL6751)
Image
Inputs
Box 1 (01-OMS1C-N010RE )
Inputs
Outputs
TxPDO 1
Inputs
Statusword
Modes of Operation Display
Position Actual Value
EK1100_OMS1_Demo
General
CAN Node
SDOs
ADS
Diag
Online
Obj. idx Sub. idx Length Value (dec) Value (hex)
<0x1800> 1 4 385 0x181
<0x1800> 2 1 254 0xFE
<0x1801> 1 4 641 0x281
<0x1801> 2 1 254 0xFE
<0x1802> 1 4 897 0x381
<0x1802> 2 1 254 0xFE
<0x1803> 1 4 1153 0x481
<0x1803> 2 1 254 0xFE
<0x1400> 1 4 513 0x201
<0x1400> 2 1 254 0xFE
<0x1401> 1 4 769 0x301
Restart Node when no TxPDOs are received for 10s after Start Node
max. SDOs in Send Queue: 5
max. Boot-Up Timeout (s): 0
max. SDO Timeout (ms): 2000
Append...
Insert...
Delete...
Edit...
Output
Show output from: TwinCAT
Edit SDO Entry
Index (hex):
0x6060
Subindex (dec):
0
Length (dec):
1
Value (dec):
8
(hex):
0x8
OK
Cancel
Build 4024.65 (Loaded)
EK1100_OMS1x2_Demo
<Local>
…olution Explorer
…earch Solution Explorer (Ctrl+;)
Image
Image-Info
SyncUnits
Inputs
Outputs
InfoData
Term 1 (EK1100)
Device 1 (EL6751)
Image
Inputs
Box 1 (01-OMS1C-N010RE )
Inputs
Outputs
TxPDO 1
TxPDO 2
TxPDO 3
EK1100_OMS1x2_Demo
General
CAN Node
SDOs
ADS
Diag
Online
Obj. idx Sub. idx Length Value (dec) Value (hex)
<0x1401> 1 4 769 0x301
<0x1401> 2 1 254 0xFE
<0x1402> 1 4 1025 0x401
<0x1402> 2 1 254 0xFE
<0x1403> 1 4 1281 0x501
<0x1403> [來源遮擋：部分遮擋，可辨識] 2 1 254 0xFE
0x6060 0 1 8 0x8
0x1600 0 1 0 0x0
0x1600 2 4 8 0x8
0x1600 0 1 3 0x3
Restart Node when no TxPDOs are received for 10s after Start Node
max. SDOs in Send Queue: 5
max. Boot-Up Timeout (s): 0
max. SDO Timeout (ms): 2000
Append...
Insert...
Delete...
Edit...
<!-- /fig -->

<!-- page 167 -->

- 設定 Encoder 參數
- Scaling Factor Numerator = 0.00005

<!-- fig doc_id=canopen-zh page=167 id=p167-f1 kind=other -->
[圖] 設定 Encoder 參數
…rch Solution Explorer (Ctrl+;)
Solution 'EK1100_OMS1_Demo' (1 project)
EK1100_OMS1_Demo
SYSTEM
MOTION
NC-Task 1 SAF
NC-Task 1 SVB
Image
Tables
Objects
Axes
Axis 1
Enc
Inputs
Outputs
Drive
Inputs
In
Outputs
Out
EK1100_OMS1_Demo
General
NC-Encoder
Parameter
Time Compensation
Online
Parameter | Offline Value | Online Value
Encoder Evaluation:
Invert Encoder Counting Direction | FALSE
Scaling Factor Numerator | 0.00005
Scaling Factor Denominator defau… | 1.0
Position Bias | 0.0
Modulo Factor (e.g. 360.0°) | 360.0
Tolerance Window for Modulo ... | 0.0
Encoder Mask (maximum encoder ...) | 0x00FFFFFF
Noise level of simulation encoder | 0.0
Limit Switches:
Soft Position Limit Minimum Monit... | FALSE
Minimum Position | 0.0
Download
Upload
Expand All
Collapse All
Select All
<!-- /fig -->

- 設定軸參數
- Reference Velocity = 25
- Maximum Velocity = 30
- Maximum Accerleration = 250
- Maximum Deceleration = 250
- Default Accerleration = 25
- Default Deceleration = 25
- Default Jerk = 250 ( 可能可以不用設定 )
- Manual Velocity (Fast) = 25
- Manual Velocity (Slow) = 10

<!-- page 168 -->

<!-- fig doc_id=canopen-zh page=168 id=p168-f1 kind=other -->
[圖] 設定軸參數
Solution 'EK1100_OMS1_Demo' (1 project)
EK1100_OMS1_Demo
SYSTEM
MOTION
NC-Task 1 SAF
NC-Task 1 SVB
Image
Tables
Objects
Axes
Axis 1
Enc
Inputs
Outputs
Drive
Inputs
In
Outputs
Out
nDataOut1
nDataOut2
nCtrl1
nCtrl2
nCtrl3…
General
Settings
Parameter
Dynamics
Online
Functions
Coupling
Compensation
Parameter | Offline Value | Online Value
Maximum Dynamics:
Reference Velocity | 25.0
Maximum Velocity | 30.0
Maximum Acceleration | 250.0
Maximum Deceleration | 250.0
Default Dynamics:
Default Acceleration | 25.0
Default Deceleration | 25.0
Default Jerk | 250.0
Manual Motion and Homing:
Homing Velocity (towar…s plc cam) | 30.0
Homing Velocity (off plc cam) | 30.0
Manual Velocity (Fast) | 25.0
Manual Velocity (Slow) | 10.0
Jog Increment (Forward) | 5.0
Download
Upload
Expand All
Collapse All
Select All
<!-- /fig -->

#### 17.11.1 測試運轉

- Acticate Configuration

<!-- fig doc_id=canopen-zh page=168 id=p168-f2 kind=other -->
[圖] Acticate Configuration
EK1100_OMS1_Demo - TcXaeShell
File Edit View Project Build Debug TwinCAT TwinCAT HMI PLC Team Scope Tools Window Help
Build 4024.65 (Loaded)
EK1100_OMS1_Demo
<Local>
Solution Explorer
Search Solution Explorer (Ctrl+;)
Solution 'EK1100_OMS1_Demo' (1 project)
EK1100_OMS1_Demo
SYSTEM
MOTION
NC-Task 1 SAF
NC-Task 1 SVB
Image
Tables
Objects
Axes
Axis 1
Enc
Inputs
Outputs
EK1100_OMS1_Demo
General
Settings
Parameter
Dynamics
Online
Functions
Coupling
Co…
Parameter | Offline Value
Maximum Dynamics:
Reference Velocity | 25.0
Maximum Velocity | 30.0
Maximum Acceleration | 250.0
Maximum Deceleration | 250.0
Default Dynamics:
Default Acceleration | 25.0
Default Deceleration | 25.0
Default Jerk | 250.0
Manual Motion and Homing:
<!-- /fig -->

<!-- page 169 -->

<!-- fig doc_id=canopen-zh page=169 id=p169-f1 kind=other -->
[圖] Acticate Configuration
Activate Configuration
Project: | EK1100_OMS1_Demo
Target: | <Local>
OK
Cancel
real-time start diagnostic
Description
Setting TwinCAT in Run Mode with Virtual Box
running might fail
Solution
Don't activate Virtual Box when TwinCAT is in Run Mode
or
Activate a solution using only isolated cores
ERR | 0x1024
LOC
always check on activate
Continue
Cancel
TcXaeShell
Restart TwinCAT System in Run Mode
確定
取消
<!-- /fig -->

- 在 Axis 1 → Online 點 Set → 點選 All
- 接著可以透過 F1 ~ F4 進行操作測試

<!-- page 170 -->

<!-- fig doc_id=canopen-zh page=170 id=p170-f1 kind=other -->
[圖] 在 Axis 1 → Online 點 Set → 點選 All
EK1100_OMS1_Demo - TcXaeShell
File Edit View Project Build Debug TwinCAT TwinCAT HMI PLC Team Scope Tools Window Help
Build 4024.65 (Loaded)
EK1100_OMS1_Demo
<Local>
Solution Explorer
Search Solution Explorer (Ctrl+;)
Solution 'EK1100_OMS1_Demo' (1 project)
EK1100_OMS1_Demo
SYSTEM
MOTION
NC-Task 1 SAF
NC-Task 1 SVB
Image
Tables
Objects
Axes
Axis 1
Enc
Inputs
Outputs
Drive
Inputs
In
Outputs
Out
nDataOut1
nDataOut2
nCtrl1
nCtrl2
nCtrl3
nCtrl4
EK1100_OMS1_Demo
General
Settings
Parameter
Dynamics
Online
Functions
Coupling
Compensation
0.0000
Setpoint Position: [mm] | 0.0000
Lag Distance (min/max): [mm] | 0.0000 (0.000, 0.000)
Actual Velocity: [mm/s] | 0.0000
Setpoint Velocity: [mm/s] | 0.0000
Override: [%] | 0.0000 %
Total / Control Output: [%] | 0.00 / 0.00 %
Error: | 0 (0x0)
Status (log.)
Ready
NOT Moving
Calibrated
Moving Fw
Has Job
Moving Bw
Status (phys.)
Coupled Mode
In Target Pos.
In Pos. Range
Enabling
Controller
Feed Fw
Feed Bw
Set
Controller Kv-Factor: [mm/s/mm] | [來源遮擋：欄位值被游標遮住]
Reference Velocity: [mm/s] | 25
Target Position: [mm] | 0
Target Velocity: [mm/s] | 0
F1
F2
F3
F4
F5
F6
F8
F9
Set Enabling
Controller
Feed Fw
Feed Bw
OK
Cancel
Override [%]:
0
All
<!-- /fig -->

#### 17.11.2 I04 兩軸測試

I04 CAN CIA402 兩軸同時轉時的 CANBUS 上的資料量 ( BaudRate 設定 = 1MHz )

<!-- page 171 -->

<!-- fig doc_id=canopen-zh page=171 id=p171-f1 kind=waveform -->
[圖] I04 CAN CIA402 兩軸同時轉時的 CANBUS 上的資料量 ( BaudRate 設定 = 1MHz )
RIGOL
STOP
H
500us
125MSa/s
7.50M pts
D
485.080000ms
T
680mV
CH2
水平
週期
頻率
上升時間
下降時間
正脈寬
負脈寬
游標模式
手動調整
游標類型
信源
A游標
2.420 V
B游標
-60.00mV
AB游標
光標
AX: = 487.0ms
AY: = 2.420 V
BX: = 485.0ms
BY: = -60.00mV
BX-AX: = -2.010ms
BY-AY: = -2.480 V
1/ΔX: = 497.5 Hz
< 15Hz
Rise=*****
Freq=*****
Width=*****
1 ~ 20.0 V
2 = 1.00 V
3 = 20.0 V
4 = 5.00 V
LA
0 1 2 3
4 5 6 7
8 9 10 11
12 13 14 15
<!-- /fig -->

### 17.12 Basic Joint Control

#### 17.12.1 1. Mode Overview

This is a basic joint control based on MIT Control.

#### 17.12.2 2. Control Architecture

<!-- fig doc_id=canopen-zh page=171 id=p171-f2 kind=other -->
[圖] 17.12.2 2. Control Architecture
Torque offset (60B2h)
Target torque (6071h)
Target velocity (60FFh)
Target position
(607Ah)
Torque actual value (6077h)
Velocity actual value(606Ch)
Position actual value(6064h)
Digital Duty
(Index = 303Fh,
SubIndex = 05h)
Kp
Ks
Torque control
Duty Limit
M
S
<!-- /fig -->

<!-- page 172 -->

#### 17.12.3 3. Modes of Operation

Set Modes of Operation (Object 6060h) to -1

#### 17.12.4 4. PDO

| RPDO1 ( Index 1600h ) | Value |  |  |
|---|---|---|---|
| Subindex 0 | 5 | Descrition | Note |
| Subindex 1 | 0x60400010 | map control word |  |
| Subindex 2 | 0x60600008 | map mode of operation |  |
| Subindex 3 | 0x60710010 | map target torque |  |
| Subindex 4 | 0x607A0020 | map taget position |  |
| Subindex 5 | 0x60FF0020 | map target velocity |  |

| RPDO2 ( Index 1601h ) | Value |  |  |
|---|---|---|---|
| Subindex 0 | 2 | Descrition | Note |
| Subindex 1 | 0x30431510 | map Joint control Kp | Unit: 0.1 % |
| Subindex 2 | 0x30431610 | map Joint control Ks | Unit: 0.1 % |

| TPDO1 ( Index 1A00h ) | Value |  |  |
|---|---|---|---|
| Subindex 0 | 5 | Descrition | Note |
| Subindex 1 | 0x60410010 | map status word |  |
| Subindex 2 | 0x60610008 | map mode of operation display |  |
| Subindex 3 | 0x60640020 | map actual position |  |
| Subindex 4 | 0x606C0020 | map actual velocity |  |
| Subindex 5 | 0x60770010 | map actual torque |  |

#### 17.12.5 5. Core Object

| Object | Description | Data Type | Note |
|---|---|---|---|
| 607Ah | Target position | Integer32(rw) | User-defined unit<br>absolute position value |
| 60FFh | Target Velocity | Integer32(rw) | User-defined velocity unit |
| 6071h | Target Torque | Integer16(rw) | Unit: 0.1% Rated Torque |
| 60B2h | Torque offset | Integer16(rw) | Unit: 0.1% Rated Torque |
| 3043h | Control Data | Array(rw) | Unsigned16(rw)<br>Sub-index 15h: Kp ( Unit: 0.1% )<br>Sub-index 16h: Ks ( Unit: 0.1% ) |

<!-- page 173 -->

| Object | Description | Data Type | Note |
|---|---|---|---|
| 303Fh | Digital Data | Array(rw) | Unsigned16(rw)<br>Sub-index 05h: Digital Duty ( Unit: 0.1% ) |
| 6064h | Position actual value | Integer32(ro) | User-defined unit |
| 606Ch | Velocity actual value | Integer32(ro) | User-defined unit |
| 6077h | Torque actual value | Integer16(ro) | Unit: 0.1% Rated Torque |
