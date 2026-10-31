<!-- page 1 -->
DEXMART CANopen Communication Manual
Rev: 8

<!-- page 2 -->
內容
<!-- page 3 -->

<!-- page 4 -->

<!-- page 5 -->
Supported Product Series: DEV, BVP, M0X, OMSX

- CAN BUS Introduction
- Pre-defined CAN-IDs
- SDO (Service Data Object) Communication
- PDO (Process Data Object) Communication
- EMCY ( Emergency Object )
- Network Management (NMT)
- OD ( Object Dictionary )
- DEV OD
- DEV CANBus Examples
- DEV CAN ID
- M0X OD
- BVP OD
- OMSX OD
- CMD Commands
- Dexmart PDO Mapping
- CIA402

<!-- page 6 -->
## 1 1 REVISION HISTORY

| REV | DATE | REMARK |
|---|---|---|
| 4.0 | 04 Jul 2025 | Initial release. |
| 8.0 | 15 Jan 2026 | Added OMSX and CiA 402 documentation |

<!-- page 7 -->
## 2 2 CAN BUS Introduction

For detailed information, please refer to: NCKU CSIE Wiki - CAN

The CAN Bus hardware wiring is as follows:

<!-- fig doc_id=canopen-en page=7 id=p7-f1 kind=wiring -->
[圖] The CAN Bus hardware wiring is as follows:
| Label | Value |
|---|---|
| Node 1 |  |
| Node 2 |  |
| Node 3 |  |
| MCU |  |
| MCU |  |
| MCU |  |
| Transfer |  |
| Transfer |  |
| Transfer |  |
| Receiver |  |
| Receiver |  |
| Receiver |  |
| CAN Transceiver |  |
| CAN Transceiver |  |
| CAN Transceiver |  |
| CAN High |  |
| CAN High |  |
| CAN High |  |
| CAN Low |  |
| CAN Low |  |
| CAN Low |  |
<!-- /fig -->

The CAN Bus frame format is as follows:

Base CAN data frame format
| SOF | Arbitration field | Control field | Data field | CRC field |
|---|---|---|---|---|
| S<br>O<br>F | (base) ID<br>R<br>T<br>R<br>I<br>D<br>E<br>r0<br>Bit 28<br>Bit 27<br>…<br>Bit 19<br>Bit 18 | DLC<br>Bit 3<br>Bit 2<br>Bit 1<br>Bit 0 | Byte 0<br>Byte 1<br>…<br>Byte 6<br>Byte 7 | Sequence<br>Bit 14<br>Bit 13<br>…<br>Bit 1<br>Bit 0<br>Delimiter |

Extended CAN data frame format
| SOF | Arbitration field | Control field | Data field | CRC field |
|---|---|---|---|---|
| S<br>O<br>F | (base) ID<br>(extended) ID | DLC |  | Sequence<br>Delimiter |

<!-- page 8 -->
| SOF | Arbitration field | Control field | Data field | CRC field |
|---|---|---|---|---|
| S<br>O<br>F | Bit 28<br>Bit 27<br>…<br>Bit 19<br>Bit 18<br>S<br>R<br>R<br>I<br>D<br>E<br>Bit 17<br>Bit 16<br>…<br>Bit 1<br>Bit 0<br>R<br>T<br>R | r1<br>r0<br>Bit 3<br>Bit 2<br>Bit 1<br>Bit 0 | Byte 0<br>Byte 1<br>…<br>Byte 6<br>Byte 7 | Bit 14<br>Bit 13<br>…<br>Bit 1<br>Bit 0 |

Simplified as follows:

ID + RTR + DLC + Data

| Item | Description | Remarks |
|---|---|---|
| ID | ID | NA |
| RTR | Priority arbitration and data direction indicator. RTR=dominant(0): data to be transmitted; RTR=recessive(1): data to be received. | NA |
| DLC | Data length: 0 - 8 | NA |
| Data | Data: 0 - 8 Byte(s) | NA |

<!-- page 9 -->
## 3 3 Pre-defined CAN-IDs

CAN bus inherently incorporates an ID design within its frame structure.

In CANopen, different CAN-IDs are used to represent different communication objects (SDO, PDO, SYNC, EMCY, etc.).

The pre-defined CAN-IDs are listed below:

| CAN-ID | Specification | Object | DEXMARTDrive Supported |
|---|---|---|---|
| 000h | CiA301 | NMT network management command | Yes |
| 001h | CiA304 | Global failsafe command | No |
| 071h~076h | CiA302-2 | Flying master | No |
| 07Fh | CiA302-6 | Indicate active interface | No |
| 080h | CiA301 | SYNC message | Yes |
| 081h~0FFh<br>(080h+Node ID) | CiA301 | Emergency message | Yes |
| 100h | CiA301 | Timestamp message | No |
| 101h~180h | CiA301 | Safety-relevant data objects | No |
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
| 701h~77Fh<br>(700h + Node ID) | CiA301 | NMT error control | Yes |

<!-- page 10 -->
## 4 4 SDO (Service Data Object) Communication

- SDO Basic
- 1. SDO Download (Master Writes Data to Slave)
- 2. SDO Upload (Master Reads Data from Slave)
  - 2.1 SDO Upload initiate
  - 2.2 SDO Upload segment
- 3. Abort SDO Transfer Protocol

### 4.1 4.1 SDO Basic

SDO is primarily used for parameter configuration from the CANopen master to the slave. Its communication format follows a request-response (client-server) model.

|  | Master Communication Frame | Slave Communication Frame |
|---|---|---|
| ID | 600h + Node-ID | 580h + Node-ID |
| DLC | 8 | 8 |
| Data | Data (padded with 0 if insufficient) | Data (padded with 0 if insufficient) |

### 4.2 4.2 1. SDO Download (Master Writes Data to Slave)

SDO Download consists of SDO Download Initiate and SDO Download Segment.

Dexmart Drive currently only supports SDO Download Initiate

SDO Download Initiate communication format is as follows:

| ID | RTR | DLC | Data / 0 / 7~5 | Data / 0 / 4 | Data / 0 / 3~2 | Data / 0 / 1 | Data / 0 / 0 | Data / 1~3 | Data / 4~7 |
|---|---|---|---|---|---|---|---|---|---|
| 600h + Node-ID | 0 | 8 | ccs = 1 | x | n | e = 1 | s = 1 | m | d |

Slave response format is as follows:

| ID | RTR | DLC | Data / 0 / 7~5 | Data / 0 / 4~0 | Data / 1~3 | Data / 4~7 |
|---|---|---|---|---|---|---|
| 580h + Node-ID | 0 | 8 | scs = 3 | x | m | Reserved |

ccs: Client Command Specifier (1: Initiate download request)

scs: Server Command Specifier (3: Initiate download response)

n: Only meaningful when e = 1 and s = 1; otherwise n = 0. When meaningful, n indicates the number of bytes in the d field that do not contain data.

e: Transfer type. Currently only e = 1 is supported.

0: Normal transfer

1: Expedited transfer

<!-- page 11 -->
s: Size indicator. Currently only s = 1 is supported.

0: No data size information in the frame

1: Data size information is included in the frame

m: Multiplexer. The first two bytes represent the Index (Byte 1 = Index_L, Byte 2 = Index_H), and the last byte is the Sub-Index.

d: Data (where Byte 4 is the Least Significant Byte and Byte 7 is the Most Significant Byte)

When e = 1 and s = 1, d contains the data to be written, data length = 4 - n

x: Not used, value is 0.

Below is a summary of Data 0 encoding for writing data of various sizes:

| Transmit Data 0 | Description | Remarks |
|---|---|---|
| 2Fh | Write 1-byte data | isnoSuccessWriteCanCheckResponseFrameData 0<br>WriteSuccess：Data 0 = 60h<br>WriteFailure：Data 0 = 80h<br>( Refer to Abort SDO transfer protocol ) |
| 2Bh | Write 2-byte data | isnoSuccessWriteCanCheckResponseFrameData 0<br>WriteSuccess：Data 0 = 60h<br>WriteFailure：Data 0 = 80h<br>( Refer to Abort SDO transfer protocol ) |
| 27h | Write 3-byte data | isnoSuccessWriteCanCheckResponseFrameData 0<br>WriteSuccess：Data 0 = 60h<br>WriteFailure：Data 0 = 80h<br>( Refer to Abort SDO transfer protocol ) |
| 23h | Write 4-byte data | isnoSuccessWriteCanCheckResponseFrameData 0<br>WriteSuccess：Data 0 = 60h<br>WriteFailure：Data 0 = 80h<br>( Refer to Abort SDO transfer protocol ) |

Example: Set the EEPROM value of parameter 03-01 (Index = 3003h, Sub-Index = 01h) to 3000 (0BB8h) for the drive with Node-ID = 1.

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h | 0 | 8 | 2Bh | 03h | 30h | 01h | B8 | 0B | 00h | 00h |

Slave response is as follows:

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 581h | 0 | 8 | 60h | 03h | 30h | 01h | 00h | 00h | 00h | 00h |

### 4.3 4.3 2. SDO Upload (Master Reads Data from Slave)

#### 4.3.1 4.3.1 2.1 SDO Upload initiate

SDO Upload consists of SDO Upload Initiate and SDO Upload Segment. If the data length to be read is 4 bytes or less, only SDO Upload Initiate is needed; otherwise, both SDO Upload Initiate and SDO Upload Segment are required.

SDO Upload Initiate communication format is as follows:

| ID | RTR | DLC | Data / 0 / 7~5 | Data / 0 / 4~0 | Data / 1~3 | Data / 4~7 |
|---|---|---|---|---|---|---|
| 600h + Node-ID | 0 | 8 | ccs = 2 | x | m | Reserved |

Slave response format is as follows:

<!-- page 12 -->
| ID | RTR | DLC | Data / 0 / 7~5 | Data / 0 / 4 | Data / 0 / 3~2 | Data / 0 / 1 | Data / 0 / 0 | Data / 1~3 | Data / 4~7 |
|---|---|---|---|---|---|---|---|---|---|
| 580h + Node-ID | 0 | 8 | scs = 2 | x | n | e | s | m | d |

ccs: Client Command Specifier (2: Initiate upload request)

scs: Server Command Specifier (2: Initiate upload response)

n: Only meaningful when e = 1 and s = 1; otherwise n = 0. When meaningful, n indicates the number of bytes in the d field that do not contain data.

e: Transfer type

0: Normal transfer

1: Expedited transfer

If e = 1, the returned data does not exceed 4 bytes (only SDO Upload Initiate is needed to complete the data transfer).

s: Size indicator

0: No data size information in the frame

1: Data size information is included in the frame

m: Multiplexer. The first two bytes represent the Index (Byte 1 = Index_L, Byte 2 = Index_H), and the last byte is the Sub-Index.

d: Data (where Byte 4 is the Least Significant Byte and Byte 7 is the Most Significant Byte)

e = 0, s = 0: d is reserved

e = 0, s = 1: d contains the returned data size information (in bytes)

e = 1, s = 1: d contains the returned data, data length = 4 - n

e = 1, s = 0: d contains returned data without indicated data length

x: Not used, value is 0.

Note: Whether the read was successful can be determined by checking Data 0 of the response frame.

| Response Data 0 | Description | Remarks |
|---|---|---|
| 4Fh | Read 1-byte data | Normal response |
| 4Bh | Read 2-byte data | Normal response |
| 47h | Read 3-byte data | Normal response |
| 43h | Read 4-byte data | Normal response |
| 41h | Data length exceeds 4 bytes; SDO Upload Segment is required to retrieve the remaining data | Normal response |
| 80h | Data read failed | Refer to Abort SDO Transfer Protocol |

Example: Read information from Dynamic Data 10 (Index = 3000h, Sub-Index = 0Ah)

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h | 0 | 8 | 40h | 00h | 30h | 0Ah | 00h | 00h | 00h | 00h |

Slave response is as follows:

<!-- page 13 -->
| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 581h | 0 | 8 | 4Bh | 00h | 30h | 0Ah | 6E | 09h | 00h | 00h |

Byte 0 = 4Bh, n = 2, e = 1, s = 1,

e = 1, s = 1 indicates d contains the returned data, data length = 4 - n = 2

Returned data = 096Eh = 2414

#### 4.3.2 4.3.2 2.2 SDO Upload segment

When the master uses SDO Upload Initiate to read data from the slave, if the returned data exceeds 4 bytes, SDO Upload Segment must be used to retrieve the complete data.

SDO Upload Segment communication format is as follows:

| ID | RTR | DLC | Data / 0 / 7~5 | Data / 0 / 4 | Data / 0 / 3~0 | Data / 1~7 |
|---|---|---|---|---|---|---|
| 600h + Node-ID | 0 | 8 | ccs = 3 | t | x | Reversed |

Slave response format is as follows:

| ID | RTR | DLC | Data / 0 / 7~5 | Data / 0 / 4 | Data / 0 / 3~1 | Data / 0 / 0 | Data / 1~7 |
|---|---|---|---|---|---|---|---|
| 580h + Node-ID | 0 | 8 | scs = 0 | t | n | c | Seg-data |

ccs: Client Command Specifier (3: Upload segment request)

scs: Server Command Specifier (0: Upload segment response)

t: Toggle bit

Between consecutive Upload Segment requests, t must alternate (toggling between 0 and 1, starting with t = 0).

The t value in Upload Segment Response must match the t value in the corresponding Upload Segment Request.

c: Indicates whether all data has been transmitted

0: More data remains to be transmitted

1: All data has been transmitted (last segment)

Seg-data: Up to 7 bytes of data can be returned per segment

n: Number of bytes in the Seg-data field that do not contain data. If n = 0, the data size is not indicated.

x: Not used, value is 0.

Example: Read the drive serial number (Index = 3082h, Sub-Index = 0)

First, use SDO Upload Initiate:

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h | 0 | 8 | 40h | 82h | 30h | 00h | 00h | 00h | 00h | 00h |

Slave response is as follows:

<!-- page 14 -->
| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 581h | 0 | 8 | 41h | 82h | 30h | 00h | 10h | 00h | 00h | 00h |

Byte 0 = 41h, n = 0, e = 0, s = 1,

e = 0, s = 1: d contains the returned data size information (in bytes)

d = 10h, indicating the returned data size in bytes

Next, use SDO Upload Segment (t = 0):

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h | 0 | 8 | 60h | 00h | 00h | 00h | 00h | 00h | 00h | 00h |

Slave response is as follows:

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 581h | 0 | 8 | 00h | 32h | 30h | 33h | 36h | 49h | 30h | 34h |

t = 0, n = 0, c = 0

c = 0 indicates more data remains; continue with SDO Upload Segment (t = 1):

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h | 0 | 8 | 70h | 00h | 00h | 00h | 00h | 00h | 00h | 00h |

Slave response is as follows:

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 581h | 0 | 8 | 10h | 41h | 30h | 30h | 32h | 30h | 20h | 20h |

t = 1, n = 0, c = 0

c = 0 indicates more data remains; continue with SDO Upload Segment (t = 0):

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h | 0 | 8 | 60h | 00h | 00h | 00h | 00h | 00h | 00h | 00h |

Slave response is as follows:

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 581h | 0 | 8 | 0Bh | 20h | 20h | 00h | 00h | 00h | 00h | 00h |

t = 0, n = 5, c = 1

c = 1 indicates all data has been transmitted. n = 5 means only 7 - 5 = 2 bytes in the last segment contain actual data.

Combining all returned data: 0x32, 0x30, 0x33, 0x36, 0x49, 0x30, 0x34, 0x41, 0x30, 0x30, 0x32, 0x30, 0x20, 0x20, 0x20, 0x20. Since this is a serial number encoded in ASCII, the decoded result is: 2036I04A0020

<!-- page 15 -->
The process flow diagram is shown below:

<!-- fig doc_id=canopen-en page=15 id=p15-f1 kind=other -->
[圖] The process flow diagram is shown below:
主站
從站
Initiate SDO upload
Data 0
40h
Data 1-2
Index (1:L, 2:H)
Data 3
Sub_Index
Data 4-7
Reserved
Initiate SDO upload response
Data 0
41h
Data 1-2
Index (1:L, 2:H)
Data 3
Sub_Index
Data 4-7
Byte Num (4:L, 7:H)
Upload SDO segment fitst time
Data 0
60h
Data 1-7
Reserved
Upload SDO segment fitst time response
Data 0
00h
Data 1-7
Data (1:L, 7:H)
Upload SDO segment
Data 0
70h
Data 1-7
Reserved
Upload SDO segment response
Data 0
10h
Data 1-7
Data (1:L, 7:H)
Upload SDO segment last time
Data 0
60h or 70h
Data 1-7
Reserved
Upload SDO segment last time response
Data 0
CS
Data 1-7
Data (1:L, 7:H)
最後一次回應的 CS
如果前一次CS = 10h，則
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

<!-- page 16 -->
### 4.4 4.4 3. Abort SDO Transfer Protocol

In certain situations, both master and slave may need to abort the SDO transfer. For example: writing to a read-only object, accessing a non-existent object, or the master needs to terminate the SDO transfer for other reasons.

Master Abort SDO communication format:

| ID | RTR | DLC | Data / 0 / 7~5 | Data / 0 / 4~0 | Data / 1~3 | Data / 4~7 |
|---|---|---|---|---|---|---|---|
| 600h + Node-ID | 0 | 8 | cs = 4 | x | m | d |

Slave Abort SDO communication format:

| ID | RTR | DLC | Data / 0 / 7~5 | Data / 0 / 4~0 | Data / 1~3 | Data / 4~7 |
|---|---|---|---|---|---|---|---|
| 580h + Node-ID | 0 | 8 | cs = 4 | x | m | d |

cs: Command Specifier (4: Abort transfer request)

m: Multiplexer. The first two bytes represent the Index (Byte 1 = Index_L, Byte 2 = Index_H), and the last byte is the Sub-Index.

x: Not used, value is 0.

d: Abort Code, reason for SDO abort (where Byte 4 is the LSB and Byte 7 is the MSB)

| Abort<br>code | Description |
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
| 0602<br>0000h | Object does not exist in the object dictionary. |

<!-- page 17 -->
| Abort<br>code | Description |
|---|---|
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
| 0800<br>0024h | 0800 0024h No data available |

Example: Read address Index = 3000h, Sub-Index = 21h

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h | 0 | 8 |  |  |  |  |  |  |  |  |

<!-- page 18 -->
| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 601h | 0 | 8 | 40h | 00h | 30h | 21h | 00h | 00h | 00h | 00h |

Slave response is as follows:

| ID | RTR | DLC | Data / 0 | Data / 1 | Data / 2 | Data / 3 | Data / 4 | Data / 5 | Data / 6 | Data / 7 |
|---|---|---|---|---|---|---|---|---|---|---|
| 581h | 0 | 8 | 80h | 00h | 32h | 21h | 00h | 00h | 02h | 06h |

cs = 4, indicating SDO transfer abort

Abort code = 0602 0000h (Object does not exist in the object dictionary)

### 4.5 4.5 SDO Read Firmware Version

Steps are as follows:

| Step | Data | Description |
|---|---|---|
| 1 | CMD:<br>ID = 601, Data = 40 0A 10 00 00 00 00 00<br>Response:<br>ID = 581, Data = 41 0A 10 1C 00 00 00 00 |  |
| 2 | CMD:<br>ID = 601, Data = 60 00 00 00 00 00 00 00<br>Response:<br>ID = 581, Data = 00 4D 30 31 56 44 55 31 | 4D 30 31 56 44 55 31<br>Converted to ASCII =<br>M01VDU1 |
| 3 | CMD:<br>ID = 601, Data = 70 00 00 00 00 00 00 00<br>Response:<br>ID = 581, Data = 10 56 33 30 31 62 20 32 | 56 33 30 31 62 20 32<br>Converted to ASCII =<br>V301b 2 |
| 4 | CMD:<br>ID = 601, Data = 60 00 00 00 00 00 00 00<br>Response:<br>ID = 581, Data = 00 30 32 35 30 39 30 39 | 30 32 35 30 39 30 39<br>Converted to ASCII =<br>0250909 |
| 5 | CMD:<br>ID = 601, Data = 70 00 00 00 00 00 00 00<br>Response:<br>ID = 581, Data = 11 31 30 54 65 73 74 00 | 31 30 54 65 73 74 00<br>Converted to ASCII =<br>10Test |

Concatenate all data: FW Version = M01VDU1_V0301b 2025090910Test

<!-- page 19 -->
<!-- fig doc_id=canopen-en page=19 id=p19-f1 kind=other -->
[圖] SDO Read Firmware Version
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

<!-- page 20 -->
## 5 5 PDO (Process Data Object) Communication

- PDO Basic
- 1. TPDO
  - 1.1 Acyclic Synchronous
  - 1.2 Cyclic Synchronous
  - 1.3 Asynchronous (Manufacturer-Specific Event)
  - 1.4 Asynchronous (Device Sub-Protocol Specific Event)
- 2. RPDO
  - 2.1 Synchronous
  - 2.2 Asynchronous
- 3. PDO Mapping

### 5.1 5.1 PDO Basic

PDO is generally used for transmitting real-time data. Its characteristic is unidirectional transmission without requiring a response. It is mainly divided into TPDO and RPDO.

- TPDO: Device transmits data
- RPDO: Device receives data

Refer to each model's OD for supported PDO details (e.g., DEV OD)

PDO communication parameters are as follows:

| Index | Sub-Index | Description | Data Type |
|---|---|---|---|
| RPDO：<br>1400h：RPDO1<br>1401h：RPDO2<br>…<br>15FFh：RPDO512<br>1800h：TPDO1<br>1801h：TPDO2<br>…<br>19FFh：TPDO512 | 00h | Number of entries | unsigned 8 |
| RPDO：<br>1400h：RPDO1<br>1401h：RPDO2<br>…<br>15FFh：RPDO512<br>1800h：TPDO1<br>1801h：TPDO2<br>…<br>19FFh：TPDO512 | 01h | COB-ID | unsigned 32 |
| RPDO：<br>1400h：RPDO1<br>1401h：RPDO2<br>…<br>15FFh：RPDO512<br>1800h：TPDO1<br>1801h：TPDO2<br>…<br>19FFh：TPDO512 | 02h | Transmission type | unsigned 8 |
| RPDO：<br>1400h：RPDO1<br>1401h：RPDO2<br>…<br>15FFh：RPDO512<br>1800h：TPDO1<br>1801h：TPDO2<br>…<br>19FFh：TPDO512 | 03h | Inhibit time | unsigned 16 |
| RPDO：<br>1400h：RPDO1<br>1401h：RPDO2<br>…<br>15FFh：RPDO512<br>1800h：TPDO1<br>1801h：TPDO2<br>…<br>19FFh：TPDO512 | 04h | Reserved |  |
| RPDO：<br>1400h：RPDO1<br>1401h：RPDO2<br>…<br>15FFh：RPDO512<br>1800h：TPDO1<br>1801h：TPDO2<br>…<br>19FFh：TPDO512 | 05h | Event time | unsigned 16 |
| RPDO：<br>1400h：RPDO1<br>1401h：RPDO2<br>…<br>15FFh：RPDO512<br>1800h：TPDO1<br>1801h：TPDO2<br>…<br>19FFh：TPDO512 | 06h | SYNC start value | unsigned 8 |

Number of entries: Number of PDO parameters

COB-ID: CAN-ID used for PDO transmission or reception

Transmission type: Typically uses Cyclic Synchronous (01h) or Asynchronous Manufacturer-Specific Event (FEh)

00h: Acyclic synchronous

01h - F0h: Cyclic synchronous

FCh: RTR synchronous (not supported)

FDh: RTR asynchronous (not supported)

<!-- page 21 -->
FEh: Asynchronous, manufacturer-specific event

FFh: Asynchronous, device sub-protocol specific event

Inhibit time: Minimum interval constraining PDO transmission, unit: 0.1ms

Event time: Effective for TPDO only, unit: 1ms

Transmission type = 00h (Acyclic synchronous): Event timer sets the PDO update time

Transmission type = FFh (Asynchronous device sub-protocol specific event): Event timer sets the PDO update and transmission time

Transmission type = other values: Event timer has no function

SYNC start value: In cyclic synchronous transmission, effective only when this value is non-zero

Upon receiving a SYNC frame, the device must check whether the SYNC Counter equals the SYNC start value. If so, this SYNC frame is treated as the first received SYNC frame.

### 5.2 5.2 1. TPDO

Transmission type can be configured as:

00h: Acyclic synchronous

01h - F0h: Cyclic synchronous

FEh: Asynchronous, manufacturer-specific event

FFh: Asynchronous, device sub-protocol specific event

#### 5.2.1 5.2.1 1.1 Acyclic Synchronous

When Transmission type = 0, the PDO transmission type is Acyclic Synchronous.

PDO content is updated according to the Event timer setting and transmitted when the device receives the SYNC signal.

<!-- fig doc_id=canopen-en page=21 id=p21-f1 kind=waveform -->
[圖] 5.2.1 1.1 Acyclic Synchronous
Event time
Time < 1ms
SYNC Object
PDO transmit
SYNC Object
PDO transmit
Inhibit time
Update PDO
<!-- /fig -->

The SYNC signal format is as follows:

<!-- page 22 -->
<!-- fig doc_id=canopen-en page=22 id=p22-f1 kind=other -->
[圖] The SYNC signal format is as follows:
Producer
SYNC protocol
Consumer(s)
DLC = 0或1
數據長度為0視為Counter = 0
Data: Counter
CAN-ID =80h
<!-- /fig -->

#### 5.2.2 5.2.2 1.2 Cyclic Synchronous

When Transmission type = 1 to 240, the PDO transmission type is Cyclic Synchronous.

Each time the device receives a SYNC signal, an internal counter increments by 1. When the counter value equals the Transmission type, the PDO content is updated and transmitted.

Additionally, if the PDO parameter SYNC start value is non-zero, upon receiving a SYNC frame, the device checks whether the SYNC Counter equals the SYNC start value. If so, this SYNC frame is treated as the first received SYNC frame (internal counter = 1).

<!-- page 23 -->
<!-- fig doc_id=canopen-en page=23 id=p23-f1 kind=waveform -->
[圖] 5.2.2 1.2 Cyclic Synchronous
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

#### 5.2.3 5.2.3 1.3 Asynchronous (Manufacturer-Specific Event)

When Transmission type = FEh, the PDO transmission type is Asynchronous (Manufacturer-Specific Event).

Here, the manufacturer-specific event is the reception of the corresponding RPDO. For example: receiving RPDO1 triggers the transmission of TPDO1.

<!-- page 24 -->
<!-- fig doc_id=canopen-en page=24 id=p24-f1 kind=waveform -->
[圖] 5.2.3 1.3 Asynchronous (Manufacturer-Specific Event)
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

#### 5.2.4 5.2.4 1.4 Asynchronous (Device Sub-Protocol Specific Event)

When Transmission type = FFh, the PDO transmission type is Asynchronous (Device Sub-Protocol Specific Event).

PDO content is updated and transmitted according to the Event timer setting.

<!-- fig doc_id=canopen-en page=24 id=p24-f2 kind=waveform -->
[圖] 5.2.4 1.4 Asynchronous (Device Sub-Protocol Specific Event)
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

### 5.3 5.3 2. RPDO

Transmission type can be configured as:

Synchronous: 00h - F0h

Asynchronous: FEh - FFh

#### 5.3.1 5.3.1 2.1 Synchronous

When Transmission type is Synchronous, received RPDO data is not applied immediately but waits for the SYNC signal:

Each time the device receives a SYNC signal, the internal counter increments by 1. When the counter value >= Transmission type, the previously received RPDO data is applied.

Additionally, if the PDO parameter SYNC start value is non-zero, upon receiving a SYNC frame, the device checks whether the SYNC Counter equals the SYNC start value. If so, this SYNC frame is treated as the first received SYNC frame (internal counter = 1).

<!-- page 25 -->
<!-- fig doc_id=canopen-en page=25 id=p25-f1 kind=waveform -->
[圖] 5.3.1 2.1 Synchronous
Transmission type = FEh or FFh
RPDO Object
RPDO Object
PDO update
PDO update
Time < 1ms
<!-- /fig -->

#### 5.3.2 5.3.2 2.2 Asynchronous

When Transmission type is Asynchronous, received RPDO data is applied immediately.

<!-- fig doc_id=canopen-en page=25 id=p25-f2 kind=waveform -->
[圖] 5.3.2 2.2 Asynchronous
Transmission type = FEh or FFh
RPDO Object
RPDO Object
PDO update
PDO update
Time < 1ms
<!-- /fig -->

### 5.4 5.4 3. PDO Mapping

The previous sections covered how to transmit PDO data and when received PDO data is applied. Now let us discuss what the PDO data represents.

PDO Mapping Parameters:

| Index | Sub-Index | Description | Data Type |
|---|---|---|---|
| RPDO：<br>1600h：RPDO1<br>1601h：RPDO2<br>…<br>17FFh：RPDO512<br>1A00h：TPDO1<br>1A01h：TPDO2<br>…<br>1BFFh：TPDO512 | 00h | Number of entries | unsigned 8 |
| RPDO：<br>1600h：RPDO1<br>1601h：RPDO2<br>…<br>17FFh：RPDO512<br>1A00h：TPDO1<br>1A01h：TPDO2<br>…<br>1BFFh：TPDO512 | 01h | Mapping Parameter 1 | unsigned 32 |
| RPDO：<br>1600h：RPDO1<br>1601h：RPDO2<br>…<br>17FFh：RPDO512<br>1A00h：TPDO1<br>1A01h：TPDO2<br>…<br>1BFFh：TPDO512 | 02h | Mapping Parameter 2 | unsigned 32 |
| RPDO：<br>1600h：RPDO1<br>1601h：RPDO2<br>…<br>17FFh：RPDO512<br>1A00h：TPDO1<br>1A01h：TPDO2<br>…<br>1BFFh：TPDO512 | 03h | Mapping Parameter 3 | unsigned 32 |
| RPDO：<br>1600h：RPDO1<br>1601h：RPDO2<br>…<br>17FFh：RPDO512<br>1A00h：TPDO1<br>1A01h：TPDO2<br>…<br>1BFFh：TPDO512 | 04h | Mapping Parameter 4 | unsigned 32 |
| RPDO：<br>1600h：RPDO1<br>1601h：RPDO2<br>…<br>17FFh：RPDO512<br>1A00h：TPDO1<br>1A01h：TPDO2<br>…<br>1BFFh：TPDO512 | 05h | Mapping Parameter 5 | unsigned 32 |
| RPDO：<br>1600h：RPDO1<br>1601h：RPDO2<br>…<br>17FFh：RPDO512<br>1A00h：TPDO1<br>1A01h：TPDO2<br>…<br>1BFFh：TPDO512 | 06h | Mapping Parameter 6 | unsigned 32 |
| RPDO：<br>1600h：RPDO1<br>1601h：RPDO2<br>…<br>17FFh：RPDO512<br>1A00h：TPDO1<br>1A01h：TPDO2<br>…<br>1BFFh：TPDO512 | 07h | Mapping Parameter 7 | unsigned 32 |
| RPDO：<br>1600h：RPDO1<br>1601h：RPDO2<br>…<br>17FFh：RPDO512<br>1A00h：TPDO1<br>1A01h：TPDO2<br>…<br>1BFFh：TPDO512 | 08h | Mapping Parameter 8 | unsigned 32 |

<!-- page 26 -->
Index
Sub-Index
Description
Data Type

Number of entries: Number of PDO Mapping parameters (Dexmart drive supports up to 8)

Mapping Parameter 1-8: Each Mapping Parameter corresponds to an Object in the OD. The mapping format is as follows:

Bit 16-31: Index

Bit 8-15: Sub-Index

Bit 0-7: Bit count (Dexmart drive only supports 8 or 16 bits)

Example: Mapping Parameter 1 = 30460810h maps to OD Object Index = 3046h, Sub-Index = 08h, Bit count = 10h (16 bits)

<!-- fig doc_id=canopen-en page=26 id=p26-f1 kind=other -->
[圖] Example: Mapping Parameter 1 = 30460810h maps to OD Object Index = 3046h, Sub-Index = 08h, Bit count = 10h (16 bits)
Index
Sub-Index
Object Contents
1A00h 00h 05h
1A00h 01h 30460810h
1A00h 02h 30460608h
1A00h 03h 30461208h
1A00h 04h 30460E10h
1A00h 05h 30460F10h
PDO Data Field
Byte0 06h
Byte1 09h
Byte2 01h
Byte3 03h
Byte4 F4h
Byte5 01h
Byte6 E8h
Byte7 03h
Index
Sub-Index
Object Contents
3046h 08h 0960h
3046h 06h 0001h
3046h 12h 0003h
3046h 0Eh 01F4h
3046h 0Fh 03E8h
<!-- /fig -->

<!-- page 27 -->
## 6 6 EMCY (Emergency Object)

When the device detects an internal error, it will send an EMCY frame. Each error event triggers only one EMCY frame.

The detailed mechanism is as follows:

1. After power-on, the device enters the Error Free state. If no anomalies are detected, no EMCY frames will be sent.
2. If the device detects an internal anomaly, it enters the Error State and sends an EMCY frame.
   a. The first 3 bytes of this frame contain the Error Code and Error Register.
   b. The last 5 bytes are manufacturer-defined codes. For the DEV series, the last 2 bytes represent the M1 and M2 Alarm Codes respectively.
3. If one internal error is cleared (but not all errors), the device remains in Error State and sends an EMCY frame.
   a. The first 2 bytes of this frame are 0x0000 (Error Reset), and the 3rd byte is the Error Register.
   b. The last 5 bytes are manufacturer-defined codes. For the DEV series, the last 2 bytes represent the M1 and M2 Alarm Codes respectively.
4. If a new internal error occurs at this point, the device remains in Error State and sends another EMCY frame.
   a. The first 3 bytes of this frame contain the Error Code and Error Register.
   b. The last 5 bytes are manufacturer-defined codes. For the DEV series, the last 2 bytes represent the M1 and M2 Alarm Codes respectively.
5. If all errors are cleared, the device re-enters the Error Free state and sends an EMCY frame.
   a. All bytes of this frame are 0x00 (No Error).

The state diagram is as follows:

<!-- fig doc_id=canopen-en page=27 id=p27-f1 kind=other -->
[圖] The state diagram is as follows:
1
Error Free
2
3
4
5
Error Occurred
<!-- /fig -->

EMCY frame format is as follows:

<!-- page 28 -->
EMCY Object Data is as follows:

| Byte | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Content | EMCY Error Code L | EMCY Error Code H | Error Register | Reserved | Reserved | Reserved | M1 Alarm Code | M2 Alarm Code |

EMCY Error Codes are as follows:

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

<!-- fig doc_id=canopen-en page=28 id=p28-f1 kind=other -->
[圖] EMCY frame format is as follows:
Producer
EMCY Object protocol
Consumer(s)
DLC = 8數據長度為8
EMCY Object Data
CAN-ID = 0080h + Node-ID
<!-- /fig -->

<!-- page 29 -->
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

Error Register is as follows:

| Bit | Meaning | Remarks |
|---|---|---|
| 0 | Generic error |  |
| 1 | Current |  |
| 2 | Voltage |  |
| 3 | Temperature |  |
| 4 | Communication Error |  |
| 5 | Device profile specific |  |
| 6 | Reserved ( always 0 ) |  |
| 7 | Manufacturer specific |  |

<!-- page 30 -->
## 7 7 Network Management (NMT)

- 1. NMT Node States
- 2. NMT Node Boot-up Message
- 3. NMT Node Heartbeat Message
- 4. NMT Node State Transition

### 7.1 7.1 1. NMT Node States

From power-on, a CANopen node has approximately 6 states:

1. Initializing: Initialization
2. Application Reset: Application layer reset (equivalent to a reboot)
3. Communication Reset: CANopen communication reset
4. Pre-operational State: After power-on, the node sequentially executes Initializing, Application Reset, and Communication Reset, then enters the Pre-operational state. In this state, all communication except PDO can be performed.
5. Operational State: All communication types are available in this state.
6. Stopped: Only NMT communication is available in this state; other communication is disabled.

|  | Pre-operational State | Operational | Stopped |
|---|---|---|---|
| PDO |  | O |  |
| SDO | O | O |  |
| SYNC | O | O |  |
| TIME | O | O |  |
| EMCY | O | O |  |
| Node control and<br>error control | O | O | O |

The state flow diagram is approximately as follows:

<!-- page 31 -->
(1) Power on
(2) Automatic switch to Pre-operational State
(3) and (6) NMT switch to Operational State
(4) and (7) NMT switch to Pre-operational State
(5) and (8) NMT switch to Stopped
(9), (10) and (11) NMT switch to Application reset
(12), (13) and (14) NMT switch to Communication reset
(15) Power-off or hardware reset

<!-- fig doc_id=canopen-en page=31 id=p31-f1 kind=other -->
[圖] The state flow diagram is approximately as follows:
Initializing
Application Reset
Communication Reset
Pre-Operational State
Operational State
Stopped
(1)
(2)
(3)
(4)
(5)
(6)
(7)
(8)
(9) (10) (11)
(12) (13) (14)
(15)
<!-- /fig -->

### 7.2 7.2 2. NMT Node Boot-up Message

After coming online, any node must send a boot-up message (to notify the master of its presence and avoid Node-ID conflicts with other slaves):

- ID: 700h + Node-ID
- Data: 0

<!-- page 32 -->
### 7.3 7.3 3. NMT Node Heartbeat Message

To determine whether a node is online and its current state, the master typically requires nodes to periodically send status messages.

- ID: 700h + Node-ID
- Data: Node state

| Data | Node State |
|---|---|
| 00h | Initializing |
| 04h | Stopped |
| 05h | Operational State |
| 7Fh | Pre-operational State |

<!-- fig doc_id=canopen-en page=32 id=p32-f1 kind=other -->
[圖] 7.3 3. NMT Node Heartbeat Message
Producer
Heartbeat protocol
Consumer(s)
DLC = 1數據長度為1
Data: Node State
CAN-ID = 700h + Node-ID
<!-- /fig -->

### 7.4 7.4 4. NMT Node State Transition

In CANopen, NMT network management has the highest priority level.

ID: 000h

Data: 2 bytes

- Byte 0: Command

<!-- fig doc_id=canopen-en page=32 id=p32-f2 kind=other -->
[圖] 7.4 4. NMT Node State Transition
Producer
NMT message protocol
Consumer(s)
DLC = 2數據長度為2
Data0 : Command
Data1 : Node-ID
0 = All Nodes
CAN-ID = 000h
<!-- /fig -->

<!-- page 33 -->
- Byte 1: Node-ID

| Byte0 | Command | Description |
|---|---|---|
| 01h | Start remote node | Node enters Operational State |
| 02h | Stop remote node | Node enters Stopped State |
| 80h | Enter pre-operational state | Node enters Pre-operational State |
| 81h | Reset node | Application Reset (equivalent to reboot) |
| 82h | Reset communication | Re-initialize the node's CANopen communication |

<!-- fig doc_id=canopen-en page=33 id=p33-f1 kind=other -->
[圖] 7.4 4. NMT Node State Transition
Producer
NMT message protocol
Consumer(s)
DLC = 2數據長度為2
Data0 : Command
Data1 : Node-ID
0 = All Nodes
CAN-ID = 000h
<!-- /fig -->

<!-- page 34 -->
## 8 8 OD (Object Dictionary)

- 1. General Structure
  - Object dictionary overview
  - Communication profile area
  - General communication objects
- 2. Dexmart Drive Parameters

### 8.1 8.1 1. General Structure

The Object Dictionary describes all parameters in a CANopen node (referred to as Objects). Each Object is addressed using a main index (Index, 2 bytes) and a sub-index (Sub-Index, 1 byte).

The main index ranges are as follows:

#### 8.1.1 8.1.1 Object Dictionary Overview

| Index Range | Description |
|---|---|
| 0000h | Reserved |
| 0001h to 025Fh | Data types |
| 0260h to 0FFFh | Reserved |
| 1000h to 1FFFh | Communication profile area |
| 2000h to 5FFFh | Manufacturer-specific profile area |
| 6000h to 9FFFh | Standardized profile area |
| A000h to AFFFh | Network variables (IEC 61131-3 compliant) |
| B000h to BFFFh | System variables for network routing |
| C000h to FFFFh | Reserved |

The Communication Profile Area is as follows:

#### 8.1.2 8.1.2 Communication Profile Area

| Index Range | Description |
|---|---|
| 1000h to 1029h | General communication objects |
| 1200h to 12FFh | SDO parameter objects |
| 1300h to 13FFh | CANopen safety objects |
| 1400h to 1BFFh | PDO parameter objects PDOnumber<br>1400h~15FFh: RPDOCommunication number<br>1600h~17FFh: RPDOMapping number<br>1800h~19FFh: TPDOCommunication number<br>1A00h~1BFFh: TPDOMapping number |
| 1F00h to 1F11h | SDO manager objects |
| 1F20h to 1F27h | Configuration manager objects |

<!-- page 35 -->
| Index Range | Description |
|---|---|
| 1F50h to 1F54h | Program control objects |
| 1F80h to 1F89h | NMT master objects |

The General Communication Objects are as follows:

#### 8.1.3 8.1.3 General Communication Objects

| Index Range | Type | Description |
|---|---|---|
| 1000h | VAR | Device type |
| 1001h | VAR | Error register |
| 1002h | VAR | Manufacturer status register |
| 1003h | ARRAY | Pre-defined error field |
| 1005h | VAR | COB-ID SYNC message |
| 1006h | VAR | Communication cycle period (unit: us) |
| 1007h | VAR | Synchronous window length (unit: us) |
| 1008h | VAR | Manufacturer device name |
| 1009h | VAR | Manufacturer hardware version |
| 100Ah | VAR | Manufacturer software version |
| 100Ch | VAR | Guard time (unit: ms) |
| 100Dh | VAR | Life time factor (unit: ms) |
| 1010h | VAR | Store parameters |
| 1011h | VAR | Restore default parameters |
| 1012h | VAR | COB-ID timestamp (network time transmission) |
| 1013h | VAR | High resolution time stampHigh resolutionTimeIdentifier |
| 1014h | VAR | COB-ID emergencyEmergencyMessageCOBIdentifier |
| 1015h | VAR | Inhibit time emergencyEmergencyMessageInhibitTime（Unit100us） |
| 1016h | ARRAY | Consumer heartbeat timeConsumer TimeInterval(Unitms) |
| 1017h | VAR | Producer heartbeat timeProducer TimeInterval（Unitms） |
| 1018h | RECORD | Identity objectIDIdentifier |
| 1019h | VAR | Sync.counter overflow valueSynchronous numberOverflowvalue |
| 1020h | ARRAY | Verify configurationVerifyConfiguration |
| 1021h | VAR | Store EDSStoreEDS |
| 1022h | VAR | Storage formatStoreFormat |
| 1023h | RECORD | OS commandOperationalSystemCommand |
| 1024h | VAR | OS command modeOperationalSystemCommandMode |

<!-- page 36 -->
| Index Range | Type | Description |
|---|---|---|
| 1025h | RECORD | OS debugger interfaceOperationalSystemDebugInterface |
| 1026h | ARRAY | OS promptOperationalSystemPrompt |
| 1027h | ARRAY | Module listModuleList |
| 1028h | ARRAY | Emergency consumerEmergencyMessageConsumer |
| 1029h | ARRAY | Error behaviorErrorBehavior |

### 8.2 8.2 2. Dexmart Drive Parameters

| Index Range | Type | R/W | Description |
|---|---|---|---|
| 3000h | ARRAY | R | DexmartDynamic Data |
| 3001h to 3009h | ARRAY | RW | DexmartParameter EEP |
| 300Ah | VAR | W | DexmartCommand |
| 300Bh to 3013h | ARRAY | RW | DexmartParameter Default |
| 3014h | VAR | RW | DexmartNet-IO Xin |
| 3015h to 301Dh | ARRAY | RW | DexmartParameter Max |
| 301Eh | VAR | R | DexmartNet-IO Yout |
| 301Fh to 3027h | ARRAY | RW | DexmartParameter Min |
| 3033h to 303Bh | ARRAY | R | DexmartReadOnly EEP |
| 303Dh to 3045h | ARRAY | RW | DexmartParameter Ram |
| 3046h | ARRAY | R | DexmartMonitor Data1 |
| 3047h | ARRAY | R | DexmartWarning History |
| 3048h | ARRAY | R | DexmartCom Error History |
| 3049h | ARRAY | R | DexmartMonitor Data2 |
| 304Ah | ARRAY | R | DexmartMonitor Data3 |

<!-- page 37 -->
## 9 9 DEV OD

CANopen Object Dictionary of DEV drives.

- General communication objects
- PDO
  - PDO Setting
  - PDO Mapping
    - PDO Mapping when parameter 09-26 = 0:
    - PDO Mapping when parameter 09-26 = 1:
- Modbus Register Mapping
- Multi-CMD Mapping (Multi-drive / Multi-drive Lite)

### 9.1 9.1 General Communication Objects

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1000h | Device type | 00h | Read Only | unsigned 32 | 00000000h | Reserved |
| 1001h | Error register | 00h | Read Only | unsigned 8 | 00h | ErrorRegister = error_reg_m0<br>\| error_reg_m1 |
| 1002h | Manufacturer status register | 00h | Read Only | unsigned 32 | 00000707h | Byte0 = Motor State M1,<br>Byte1 = Motor State M2 |
| 1003h | Pre-defined error field | 00h | Read/Write | unsigned 8 | 00h | IndicatesHistoryErrorCode Quantity<br>Write0IsClearHistoryErrorCode |
| 1003h | Pre-defined error field | 01 ~ 10h | Read Only | unsigned 32 | 00000000h | HistoryErrorCode Sub-Index 01h IsLatestErrorCode<br>( alarm_m1 << 24 ) \| ( alarm_m0 << 16 ) \| error_code |
| 1005h | COB-ID SYNC message | 00h | Read Only | unsigned 32 | 00000080h<br>20000080h | 11Bits-ID : 00000080h<br>29Bits-ID : 20000080h |
| 1006h | Communication cycle period (unit: us) | 00h | Read Only | unsigned 32 | 00000000h | Reserved |
| 1007h | Synchronous window length (unit: us) | 00h | Read Only | unsigned 32 | 00000000h | Reserved |
| 1008h | Manufacturer device name | 00h | Read Only | String | "DLV-N050CQE" |  |
| 1009h | Manufacturer hardware version | 00h | Read Only | String | "1", "2", "3" | "1" = ARev, "2" = BRev, And so on |

<!-- page 38 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 100Ah | Manufacturer software version | 00h | Read Only | String | "I04VDU1V0201a 2021092210 " |  |
| 100Ch | Guard time (unit: ms) | 00h | Read Only | unsigned 16 | 0000h | Reserved |
| 100Dh | Life time factor (unit: ms) | 00h | Read Only | unsigned 8 | 00h | Reserved |
| 1010h | Store parameters | 00h | Read Only | unsigned 8 | 04h | IndicatesMaximumSupported Sub-Index |
| 1010h | Store parameters | 01 ~ 04h | Read Only | unsigned 32 | 00000000h |  |
| 1011h | Restore default parameters | 00h | Read Only | unsigned 8 | 04h | IndicatesMaximumSupported Sub-Index |
| 1011h | Restore default parameters | 01 ~ 04h | Read Only | unsigned 32 | 00000000h |  |
| 1014h | COB-ID emergencyEmergencyMessageCOBIdentifier | 00h | Read Only | unsigned 32 | 00000080h + Node-ID<br>20000080h + Node-ID | 11Bits-ID : 00000080h + Node-ID<br>29Bits-ID : 20000080h + Node-ID |
| 1017h | Producer heartbeat timeProducer TimeInterval（Unitms） | 00h | Read/Write | unsigne16 | 0000h | 初始數值 = 開機時從參數 09-29 讀取 |

### 9.2 9.2 PDO

#### 9.2.1 9.2.1 PDO Setting

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1400h | RPDO1 Communication number | 00h | Read Only | unsigned8 | 06h | IndicatesMaximumSupportedSub-Index |
| 1401h | RPDO2 Communication number | 00h | Read Only | unsigned8 | 06h | IndicatesMaximumSupportedSub-Index |
| 1402h | RPDO3 Communication number | 00h | Read Only | unsigned8 | 06h | IndicatesMaximumSupportedSub-Index |
| 1403h | RPDO4 Communication number | 00h | Read Only | unsigned8 | 06h | IndicatesMaximumSupportedSub-Index |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1<br>RPDO2<br>RPDO3<br>RPDO4 | 01h | Read Only | unsigned32 | RPDO1<br>00000200h + Node-ID<br>20000200h + Node-ID<br>RPDO2<br>00000300h + Node-ID<br>20000300h + Node-ID<br>RPDO3<br>00000400h + Node-ID<br>20000400h + Node-ID<br>RPDO4<br>00000500h + Node-ID<br>20000500h + Node-ID | This PDO COB-ID<br>RPDO1<br>11Bits-ID : 00000200h + Node-ID<br>29Bits-ID : 20000200h + Node-ID<br>RPDO2<br>11Bits-ID : 00000300h + Node-ID<br>29Bits-ID : 20000300h + Node-ID<br>RPDO3<br>11Bits-ID : 00000400h + Node-ID<br>29Bits-ID : 20000400h + Node-ID<br>RPDO4<br>11Bits-ID : 00000500h + Node-ID |

<!-- page 39 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1<br>RPDO2<br>RPDO3<br>RPDO4 | 01h | Read Only | unsigned32 | RPDO4<br>00000500h + Node-ID<br>20000500h + Node-ID | This PDO COB-ID<br>RPDO4<br>11Bits-ID : 00000500h + Node-ID<br>29Bits-ID : 20000500h + Node-ID |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1<br>RPDO2<br>RPDO3<br>RPDO4 | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>SynchronousSynchronous：00 ~ F0h<br>AsynchronousAsynchronous：FEh ~ FFh<br>上電初始值由參數 09-28 CANOpen RPDO Trigger Type 設定<br>0 : TransmissionType = FEh<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>其他: TransmissionType = FEh |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1<br>RPDO2<br>RPDO3<br>RPDO4 | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( Unit:0.1us )<br>RPDO InNoneFunction |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1<br>RPDO2<br>RPDO3<br>RPDO4 | 04h | Read Only | unsigned8 | 00h | Reserved |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1<br>RPDO2<br>RPDO3<br>RPDO4 | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( Unit: 1ms )<br>RPDO InNoneFunction |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1<br>RPDO2<br>RPDO3<br>RPDO4 | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 Communication number<br>TPDO2 Communication number<br>TPDO3 Communication number<br>TPDO4 Communication number | 00h | Read Only | unsigned8 | 06h | IndicatesMaximumSupportedSub-Index |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1<br>TPDO2<br>TPDO3<br>TPDO4 | 01h | Read Only | unsigned32 | TPDO1<br>00000180h + Node-ID<br>20000180h + Node-ID<br>TPDO2<br>00000280h + Node-ID<br>20000280h + Node-ID<br>TPDO3<br>00000380h + Node-ID<br>20000380h + Node-ID<br>TPDO4<br>00000480h + Node-ID<br>20000480h + Node-ID | This PDO COB-ID<br>TPDO1<br>11Bits-ID : 00000180h + Node-ID<br>29Bits-ID : 20000180h + Node-ID<br>TPDO2<br>11Bits-ID : 00000280h + Node-ID<br>29Bits-ID : 20000280h + Node-ID<br>TPDO3<br>11Bits-ID : 00000380h + Node-ID<br>29Bits-ID : 20000380h + Node-ID<br>TPDO4<br>11Bits-ID : 00000480h + Node-ID<br>29Bits-ID : 20000480h + Node-ID |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1<br>TPDO2<br>TPDO3<br>TPDO4 | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Acyclic synchronous AcyclicSynchronous: 0<br>Cyclic synchronous CyclicSynchronous: 01h ~ F0h<br>Asynchronous AsynchronousManufacturerSpecificEvent: FEh<br>Asynchronous AsynchronousEquipment ProtocolSpecificEvent: FFh |

<!-- page 40 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1<br>TPDO2<br>TPDO3<br>TPDO4 | 02h | Read/Write | unsigned8 | FEh | 上電初始值由參數 09-27 CANOpen TPDO Trigger Type 設定<br>0 : TransmissionType = FEh ( TPDOn 在收到 RPDOn 後傳送 )<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>5 : TransmissionType = FEh ( TPDO 在收到 RPDO1 後傳送 )<br>6 : TransmissionType = FEh ( TPDO 在收到 RPDO2 後傳送 )<br>7 : TransmissionType = FEh ( TPDO 在收到 RPDO3 後傳送 )<br>8 : TransmissionType = FEh ( TPDO 在收到 RPDO4 後傳送 )<br>9 : TransmissionType = FFh; EventTime = 10<br>10 : TransmissionType = FFh; EventTime = 25<br>11 : TransmissionType = FFh; EventTime = 50<br>12 : TransmissionType = FFh; EventTime = 100<br>13 : TransmissionType = FFh; EventTime = 250<br>14: TransmissionType = FFh; EventTime = 500<br>15 : TransmissionType = FFh; EventTime = 1000 |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1<br>TPDO2<br>TPDO3<br>TPDO4 | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( Unit:0.1ms ) |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1<br>TPDO2<br>TPDO3<br>TPDO4 | 04h | Read Only | unsigned8 | 00h | Reserved |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1<br>TPDO2<br>TPDO3<br>TPDO4 | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( Unit: 1ms ) |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1<br>TPDO2<br>TPDO3<br>TPDO4 | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |

#### 9.2.2 9.2.2 PDO Mapping

PDO Mapping Parameterup value Parameter09-26 CANopen PDO Mapping Selection 。

up Aftercan SDO Modified PDO Mapping。

9.2.2.1 When parameter 09-26 CANOpen PDO Mapping selection = 0, the PDO Mapping is as follows:

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 03h | IndicatesmostlargeHasSub-Index |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 30510108h | Index = 3051h, Sub-Index = 01h, Size = 8Bits,<br>M1: MultiDrive CMD |

<!-- page 41 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 30510210h | Index = 3051h, Sub-Index = 02h, Size = 16Bits,<br>M1: MultiDrive Data1 |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 30510310h | Index = 3051h, Sub-Index = 03h, Size = 16Bits,<br>M1: MultiDrive Data2 |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 03h | IndicatesmostlargeHasSub-Index |
| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 30520108h | Index = 3052h, Sub-Index = 01h, Size = 8Bits,<br>M2: MultiDrive CMD |
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 30520210h | Index = 3052h, Sub-Index = 02h, Size = 16Bits,<br>M2: MultiDrive Data1 |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 30520310h | Index = 3052h, Sub-Index = 03h, Size = 16Bits,<br>M2: MultiDrive Data2 |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 03h | IndicatesmostlargeHasSub-Index |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits,<br>Net-IO |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits,<br>M1: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 303F1110h | Index = 303Fh, Sub-Index = 11h, Size = 16Bits,<br>M2: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | IndicatesmostlargeHasSub-Index |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits,<br>M1: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits,<br>M1: MultiDrive-Lite Data |

<!-- page 42 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 305C0108h | Index = 305Ch, Sub-Index = 01h, Size = 8Bits,<br>M2: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 305C0210h | Index = 305Ch, Sub-Index = 02h, Size = 16Bits,<br>M2: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | IndicatesmostlargeHasSub-Index |
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 30460108h | Index = 3046h, Sub-Index = 01h, Size = 8Bits,<br>M1: Motor State |
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 30460208h | Index = 3046h, Sub-Index = 02h, Size = 8Bits,<br>M1: Alarm Code |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 30460510h | Index = 3046h, Sub-Index = 05h, Size = 16Bits,<br>M1: Current Speed |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 30461610h | Index = 3046h, Sub-Index = 16h, Size = 16Bits,<br>M1: Current Encoder Index |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 30461710h | Index = 3046h, Sub-Index = 17h, Size = 16Bits,<br>M1: Current Encoder Pos |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 05h | IndicatesmostlargeHasSub-Index |
| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 304A0108h | Index = 304Ah, Sub-Index = 01h, Size = 8Bits,<br>M2: Motor State |
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 304A0208h | Index = 304Ah, Sub-Index = 02h, Size = 8Bits,<br>M2: Alarm Code |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 304A0510h | Index = 304Ah, Sub-Index = 05h, Size = 16Bits,<br>M2: Current Speed |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 304A1610h | Index = 304Ah, Sub-Index = 16h, Size = 16Bits,<br>M2: Current Encoder Index |
| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 304A1710h | Index = 304Ah, Sub-Index = 17h, Size = 16Bits,<br>M2: Current Encoder Pos |
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 04h | IndicatesmostlargeHasSub-Index |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 30460910h | Index = 3046h, Sub-Index = 09h, Size = 16Bits,<br>M1: Duty |

<!-- page 43 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits,<br>M1: Shunt I |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 304A0910h | Index = 304Ah, Sub-Index = 09h, Size = 16Bits,<br>M2: Duty |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 304A0A10h | Index = 304Ah, Sub-Index = 0Ah, Size = 16Bits,<br>M2: Shunt I |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 05h | IndicatesmostlargeHasSub-Index |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 30460810h | Index = 3046h, Sub-Index = 08h, Size = 16Bits,<br>BusV |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 30460608h | Index = 3046h, Sub-Index = 06h, Size = 8Bits,<br>XIN |
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 30461208h | Index = 3046h, Sub-Index = 12h, Size = 8Bits,<br>YOUT |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 30460E10h | Index = 3046h, Sub-Index = 0Eh, Size = 16Bits,<br>A0X |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 30460F10h | Index = 3046h, Sub-Index = 0Fh, Size = 16Bits,<br>A1X |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

9.2.2.2 When parameter 09-26 CANOpen PDO Mapping selection = 1, the PDO Mapping is as follows:

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits,<br>M1: MultiDrive-Lite CMD |
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits,<br>M1: MultiDrive-Lite Data |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
<!-- page 44 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 305C0108h | Index = 305Ch, Sub-Index = 01h, Size = 8Bits,<br>M2: MultiDrive-Lite CMD |
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 305C0210h | Index = 305Ch, Sub-Index = 02h, Size = 16Bits,<br>M2: MultiDrive-Lite Data |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 03h | IndicatesmostlargeHasSub-Index |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits,<br>Net-IO |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits,<br>M1: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 303F1110h | Index = 303Fh, Sub-Index = 11h, Size = 16Bits,<br>M2: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | IndicatesmostlargeHasSub-Index |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits,<br>M1: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits,<br>M1: MultiDrive-Lite Data |

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 305C0108h | Index = 305Ch, Sub-Index = 01h, Size = 8Bits,<br>M2: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 305C0210h | Index = 305Ch, Sub-Index = 02h, Size = 16Bits,<br>M2: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | IndicatesmostlargeHasSub-Index |
<!-- page 45 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 30460108h | Index = 3046h, Sub-Index = 01h, Size = 8Bits,<br>M1: Motor State |
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 30460208h | Index = 3046h, Sub-Index = 02h, Size = 8Bits,<br>M1: Alarm Code |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 30460510h | Index = 3046h, Sub-Index = 05h, Size = 16Bits,<br>M1: Current Speed |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits,<br>M1: Shunt I |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 30461310h | Index = 3046h, Sub-Index = 13h, Size = 16Bits,<br>M1: Hall Cnt |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 05h | IndicatesmostlargeHasSub-Index |
| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 304A0108h | Index = 304Ah, Sub-Index = 01h, Size = 8Bits,<br>M2: Motor State |
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 304A0208h | Index = 304Ah, Sub-Index = 02h, Size = 8Bits,<br>M2: Alarm Code |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 304A0510h | Index = 304Ah, Sub-Index = 05h, Size = 16Bits,<br>M2: Current Speed |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 304A0A10h | Index = 304Ah, Sub-Index = 0Ah, Size = 16Bits,<br>M2: Shunt I |
| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 304A1310h | Index = 304Ah, Sub-Index = 13h, Size = 16Bits,<br>M2: Hall Cnt |
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 04h | IndicatesmostlargeHasSub-Index |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 30460910h | Index = 3046h, Sub-Index = 09h, Size = 16Bits,<br>M1: Duty |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits,<br>M1: Shunt I |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 304A0910h | Index = 304Ah, Sub-Index = 09h, Size = 16Bits,<br>M2: Duty |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 304A0A10h | Index = 304Ah, Sub-Index = 0Ah, Size = 16Bits,<br>M2: Shunt I |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 46 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 05h | IndicatesmostlargeHasSub-Index |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 30460810h | Index = 3046h, Sub-Index = 08h, Size = 16Bits,<br>BusV |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 30460608h | Index = 3046h, Sub-Index = 06h, Size = 8Bits,<br>XIN |
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 30461208h | Index = 3046h, Sub-Index = 12h, Size = 8Bits,<br>YOUT |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 30460E10h | Index = 3046h, Sub-Index = 0Eh, Size = 16Bits,<br>A0X |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 30460F10h | Index = 3046h, Sub-Index = 0Fh, Size = 16Bits,<br>A1X |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

### 9.3 9.3 Modbus Register Mapping

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 3000h | Dynamic Data | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3000h | Dynamic Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h MappingData1 ( Modbus Address 0x0000 ) |
| 3001h | ParameterEEP: 01-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3001h | ParameterEEP: 01-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter01-01 ( Modbus Address 0x0100 ) |
| 3002h | ParameterEEP: 02-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3002h | ParameterEEP: 02-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter02-01 ( Modbus Address 0x0200 ) |
| 3003h | ParameterEEP: 03-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3003h | ParameterEEP: 03-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter03-01 ( Modbus Address 0x0300 ) |
| 3004h | ParameterEEP: 04-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3004h | ParameterEEP: 04-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter04-01 ( Modbus Address 0x0400 ) |
| 3005h | ParameterEEP: 05-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3005h | ParameterEEP: 05-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter05-01 ( Modbus Address 0x0500 ) |
| 3006h | ParameterEEP: 06-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |

<!-- page 47 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 3006h | ParameterEEP: 06-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter06-01 ( Modbus Address 0x0600 ) |
| 3007h | ParameterEEP: 07-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3007h | ParameterEEP: 07-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter07-01 ( Modbus Address 0x0700 ) |
| 3008h | ParameterEEP: 08-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3008h | ParameterEEP: 08-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter08-01 ( Modbus Address 0x0800 ) |
| 3009h | ParameterEEP: 09-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3009h | ParameterEEP: 09-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter09-01 ( Modbus Address 0x0900 ) |
| 300Ah | Command | 00h | Write Only | unsigned16 | 0000h<br>0022h<br>0026h<br>0027h | 0000h = Alarm Reset<br>0022h = Alarm History Reset<br>0026h = Com Error History Reset<br>0027h = Configuration |
| 3014h | Net-IO | 00h | Read/Write | unsigned16 | 0000h | Net-IO XState |
| 3033h | Alarm | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3033h | Alarm | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h MappingData1 ( Modbus Address 0x3300 ) |
| 303Dh | ParameterRAM: 01-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 303Dh | ParameterRAM: 01-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter01-01 ( Modbus Address 0x3D00 ) |
| 303Eh | ParameterRAM: 02-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 303Eh | ParameterRAM: 02-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter02-01 ( Modbus Address 0x3E00 ) |
| 303Fh | ParameterRAM: 03-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 303Fh | ParameterRAM: 03-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter03-01 ( Modbus Address 0x3F00 ) |
| 3040h | ParameterRAM: 04-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3040h | ParameterRAM: 04-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter04-01 ( Modbus Address 0x4000 ) |
| 3041h | ParameterRAM: 05-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3041h | ParameterRAM: 05-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter05-01 ( Modbus Address 0x4100 ) |
| 3042h | ParameterRAM: 06-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3042h | ParameterRAM: 06-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter06-01 ( Modbus Address 0x4200 ) |
| 3043h | ParameterRAM: 07-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3043h | ParameterRAM: 07-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter07-01 ( Modbus Address 0x4300 ) |

<!-- page 48 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 3044h | ParameterRAM: 08-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3044h | ParameterRAM: 08-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter08-01 ( Modbus Address 0x4400 ) |
| 3045h | ParameterRAM: 09-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3045h | ParameterRAM: 09-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter09-01 ( Modbus Address 0x4500 ) |
| 3046h | M1 : Monitor Data | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3046h | M1 : Monitor Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h MappingData1 ( Modbus Address 0x4600 ) |
| 304Ah | M2 : Monitor Data | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 304Ah | M2 : Monitor Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h MappingData1 ( Modbus Address 0x4A00 ) |
| 3048h | Communication ( RS232, RS485 ) ErrorCode | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3048h | Communication ( RS232, RS485 ) ErrorCode | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h MappingData1 ( Modbus Address 0x4800 ) |

### 9.4 9.4 Multi-CMD Mapping (Multi-drive / Multi-drive Lite)

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 3051h | Multi-Drive: M1 | 00h | Read Only | unsigned8 | 03h | IndicatesMaximumSupportedSub-Index |
| 3051h | Multi-Drive: M1 | 01h | Write Only | signed16 | 0000h | M1: MultiDrive CMD |
| 3051h | Multi-Drive: M1 | 02h | Write Only | signed16 | 0000h | M1: MultiDrive Data1 |
| 3051h | Multi-Drive: M1 | 03h | Write Only | signed16 | 0000h | M1: MultiDrive Data2 |
| 3052h | Multi-Drive: M2 | 00h | Read Only | unsigned8 | 03h | IndicatesMaximumSupportedSub-Index |
| 3052h | Multi-Drive: M2 | 01h | Write Only | signed16 | 0000h | M2: MultiDrive CMD |
| 3052h | Multi-Drive: M2 | 02h | Write Only | signed16 | 0000h | M2: MultiDrive Data1 |
| 3052h | Multi-Drive: M2 | 03h | Write Only | signed16 | 0000h | M2: MultiDrive Data2 |
| 305Bh | Multi-Drive Lite: M1 | 00h | Read Only | unsigned8 | 02h | IndicatesMaximumSupportedSub-Index |
| 305Bh | Multi-Drive Lite: M1 | 01h | Write Only | signed16 | 0000h | M1: MultiDrive-Lite CMD |
| 305Bh | Multi-Drive Lite: M1 | 02h | Write Only | signed16 | 0000h | M1: MultiDrive-Lite Data |
| 305Ch | Multi-Drive Lite: M2 | 00h | Read Only | unsigned8 | 02h | IndicatesMaximumSupportedSub-Index |
| 305Ch | Multi-Drive Lite: M2 | 01h | Write Only | signed16 | 0000h | M2: MultiDrive-Lite CMD |
| 305Ch | Multi-Drive Lite: M2 | 02h | Write Only | signed16 | 0000h | M2: MultiDrive-Lite Data |

<!-- page 49 -->
## 10 10 DEV CANBus Examples

- 1. Parameter Read (refer to SDO Communication)
- 2. Parameter Write (refer to SDO Communication)
- 3. Encoder Motor 1 Speed Control (refer to PDO Communication)
- 4. Encoder Motor 1 Position Control (refer to PDO Communication)
- 5. Encoder Motor 2 Speed Control (refer to PDO Communication)
- 6. Encoder Motor 2 Position Control (refer to PDO Communication)
- 7. Hall Motor 1 Speed Control (refer to PDO Communication)
- 8. Hall Motor 2 Speed Control (refer to PDO Communication)

### 10.1 10.1 1. Parameter Read (refer to SDO Communication for details)

Example: Read Dynamic Data 10 (Index = 3000h, Sub-Index = 0Ah) from the drive with Node-ID = 1

| ID | RTR | DLC | Data |
|---|---|---|---|
| 601h (600h+ID) | 0 | 8 | 0 1 2 3 4 5 6 7<br>40h = Read IndexL IndexH Sub-Index 0 0 0 0<br>40h 00h 30h 0Ah 00h 00h 00h 00h |

Slave response is as follows:

| ID | RTR | DLC | Data |
|---|---|---|---|
| 581h (580h+ID) | 0 | 8 | 0 1 2 3 4 5 6 7<br>4Bh = Response2ByteData IndexL IndexH Sub-Index DataL DataH 0 0<br>4Bh 00h 30h 0Ah 6E 09h 00h 00h |

Returned data = 096Eh (2414)

### 10.2 10.2 2. Parameter Write (refer to SDO Communication for details)

Example: Set the EEPROM value of parameter 03-01 (Index = 3003h, Sub-Index = 01h) to 3000 (0BB8h) for the drive with Node-ID = 1.

Important Notes： EEPROM WriteOperational HastimesnumberLimit（Each parameter has a maximum ofcanWrite 100,000 times）， ThisLimitcan EEPROM ， Use。

| ID | RTR | DLC | Data |
|---|---|---|---|
| 601h (600h+ID) | 0 | 8 | 0 1 2 3 4 5 6 7<br>2Bh = Write2ByteData IndexL IndexH Sub-Index DataL DataH 0 0<br>2Bh 03h 30h 01h B8 0B 00h 00h |

Slave response is as follows:

| ID | RTR | DLC | Data |
|---|---|---|---|
| 581h (580h+ID) | 0 | 8 | 0 1 2 3 4 5 6 7 |

<!-- page 50 -->
| ID | RTR | DLC | Data |
|---|---|---|---|
| 581h (580h+ID) |  |  | 60h = SuccessWrite IndexL IndexH Sub-Index 0 0 0 0<br>60h 03h 30h 01h 00h 00h 00h 00h |

### 10.3 10.3 3. Encoder Motor 1 Speed Control (refer to PDO Communication for details)

Required parameter confirmation

- Parameter 01-11 = 2
- Parameter 09-26 = 0

Control the drive with Node-ID = 1, using default parameters, to run Motor 1 at 3000 (0BB8h) RPM.

| ID | RTR | DLC | Data |
|---|---|---|---|
| 201h (200h+ID) | 0 | 5 | 0 1 2 3 4 5 6 7 |
|  |  |  | MultiDrive CMD Data1L Data1H Data2L Data2H X X X |
|  |  |  | 0Ah 00h 00h B8h 0Bh X X X |

MultiDrive CMD 0Ah = Continuous operation，itsotherCMD Multi-drive CommandList (CMD)

Slave response is as follows:

| ID | RTR | DLC | Data | Data | Data | Data | Data | Data | Data | Data |
|---|---|---|---|---|---|---|---|---|---|---|
| 181h (180h+ID) | 0 | 8 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| 181h (180h+ID) | 0 | 8 | M1: Motor State | M1: Alarm Code | M1: Current Speed | M1: Current Speed | M1: Current Encoder Index | M1: Current Encoder Index | M1: Current Encoder Pos | M1: Current Encoder Pos |

### 10.4 10.4 4. Encoder Motor 1 Position Control (refer to PDO Communication for details)

Required parameter confirmation

- Parameter 01-11 = 2
- Parameter 09-26 = 0

Control the drive with Node-ID = 1, using default parameters, to move Motor 1 by 100 revolutions (relative positioning).

| ID | RTR | DLC | Data |
|---|---|---|---|
| 201h (200h+ID) | 0 | 5 | 0 1 2 3 4 5 6 7 |
|  |  |  | MultiDrive CMD Data1L Data1H Data2L Data2H X X X |
|  |  |  | 0Fh 64h 00h 00h 00h X X X |

MultiDrive CMD 0Fh = Relative movement，itsotherCMD Multi-drive CommandList (CMD)

Slave response is as follows:

<!-- page 51 -->
| ID | RTR | DLC | Data | Data | Data | Data | Data | Data | Data | Data |
|---|---|---|---|---|---|---|---|---|---|---|
| 181h (180h+ID) | 0 | 8 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| 181h (180h+ID) | 0 | 8 | M1: Motor State | M1: Alarm Code | M1: Current Speed | M1: Current Speed | M1: Current Encoder Index | M1: Current Encoder Index | M1: Current Encoder Pos | M1: Current Encoder Pos |

### 10.5 10.5 5. Encoder Motor 2 Speed Control (refer to PDO Communication for details)

Required parameter confirmation

- Parameter 01-27 = 2
- Parameter 09-26 = 0

Control the drive with Node-ID = 1, using default parameters, to run Motor 2 at 3000 (0BB8h) RPM.

| ID | RTR | DLC | Data |
|---|---|---|---|
| 301h (300h+ID) | 0 | 5 | 0 1 2 3 4 5 6 7 |
|  |  |  | MultiDrive CMD Data1L Data1H Data2L Data2H X X X |
|  |  |  | 0Ah 00h 00h B8h 0Bh X X X |

MultiDrive CMD 0Ah = Continuous operation，itsotherCMD Multi-drive CommandList (CMD)

Slave response is as follows:

| ID | RTR | DLC | Data | Data | Data | Data | Data | Data | Data | Data |
|---|---|---|---|---|---|---|---|---|---|---|
| 281h (280h+ID) | 0 | 8 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| 281h (280h+ID) | 0 | 8 | M2: Motor State | M2: Alarm Code | M2: Current Speed | M2: Current Speed | M2: Current Encoder Index | M2: Current Encoder Index | M2: Current Encoder Pos | M2: Current Encoder Pos |

### 10.6 10.6 6. Encoder Motor 2 Position Control (refer to PDO Communication for details)

Required parameter confirmation

- Parameter 01-27 = 2
- Parameter 09-26 = 0

Control the drive with Node-ID = 1, using default parameters, to move Motor 2 by 100 revolutions (relative positioning).

| ID | RTR | DLC | Data |
|---|---|---|---|
| 301h (300h+ID) | 0 | 5 | 0 1 2 3 4 5 6 7 |
|  |  |  | MultiDrive CMD Data1L Data1H Data2L Data2H X X X |
|  |  |  | 0Fh 64h 00h 00h 00h X X X |

MultiDrive CMD 0Fh = Relative movement，itsotherCMD Multi-drive CommandList (CMD)

Slave response is as follows:

<!-- page 52 -->
| ID | RTR | DLC | Data | Data | Data | Data | Data | Data | Data | Data |
|---|---|---|---|---|---|---|---|---|---|---|
| 281h (280h+ID) | 0 | 8 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| 281h (280h+ID) | 0 | 8 | M2: Motor State | M2: Alarm Code | M2: Current Speed | M2: Current Speed | M2: Current Encoder Index | M2: Current Encoder Index | M2: Current Encoder Pos | M2: Current Encoder Pos |

### 10.7 10.7 7. Hall Motor 1 Speed Control (refer to PDO Communication for details)

Required parameter confirmation

- Parameter 01-11 = 0
- Parameter 01-12 = 4
- Parameter 09-26 = 1

Drive with Node-ID = 1, using default parameters, to run Motor 1 at 3000 (0BB8h) RPM.

| ID | RTR | DLC | Data |
|---|---|---|---|
| 201h (200h+ID) | 0 | 3 | 0 1 2 3 4 5 6 7 |
|  |  |  | MultiDrive-Lite CMD Data1L Data1H X X X X X |
|  |  |  | 01h B8h 0Bh X X X X X |

MultiDrive-Lite CMD 01h = Continuous operation，itsotherCMD Multi-Drive Lite CommandList (CMD)


Slave response is as follows:

| ID | RTR | DLC | Data | Data | Data | Data | Data | Data | Data | Data |
|---|---|---|---|---|---|---|---|---|---|---|
| 181h (180h+ID) | 0 | 8 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| 181h (180h+ID) | 0 | 8 | M1: Motor State | M1: Alarm Code | M1: Current Speed | M1: Current Speed | M1: Motor Current | M1: Motor Current | M1: Hall Cnt | M1: Hall Cnt |

### 10.8 10.8 8. Hall Motor 2 Speed Control (refer to PDO Communication for details)

Required parameter confirmation

- Parameter 01-27 = 0
- Parameter 01-28 = 4
- Parameter 09-26 = 1

Drive with Node-ID = 1, using default parameters, to run Motor 2 at 3000 (0BB8h) RPM.

| ID | RTR | DLC | Data |
|---|---|---|---|
| 301h (300h+ID) | 0 | 3 | 0 1 2 3 4 5 6 7 |
|  |  |  | MultiDrive-Lite CMD Data1L Data1H X X X X X |
|  |  |  | 01h B8h 0Bh X X X X X |

MultiDrive-Lite CMD 01h = Continuous operation，itsotherCMD Multi-Drive Lite CommandList (CMD)

Slave response is as follows:

<!-- page 53 -->
| ID | RTR | DLC | Data | Data | Data | Data | Data | Data | Data | Data |
|---|---|---|---|---|---|---|---|---|---|---|
| 281h (280h+ID) | 0 | 8 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| 281h (280h+ID) | 0 | 8 | M2: Motor State | M2: Alarm Code | M2: Current Speed | M2: Current Speed | M2: Motor Current | M2: Motor Current | M2 Hall Cnt | M2 Hall Cnt |

<!-- page 54 -->
## 11 11 DEV CAN ID

|  | CAN ID | CAN ID | CAN ID | CAN ID |
|---|---|---|---|---|
| DEV Rev A | Parameter 09-19 toSetting | Parameter 09-19 toSetting | Parameter 09-19 toSetting | Parameter 09-19 toSetting |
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

<!-- page 55 -->
## 12 12 M0X OD
CANopen Object Dictionary of M0X drives.

- General communication objects
- PDO
  - PDO Setting
  - PDO Mapping
- Modbus Register Mapping
- Multi-CMD Mapping (Multi-drive / Multi-drive Lite)

### 12.1 12.1 General Communication Objects

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1000h | Device type | 00h | Read Only | unsigned 32 | 00000000h | Reserved |
| 1001h | Error register | 00h | Read Only | unsigned 8 | 00h | ErrorRegister = error_reg_m0 |
| 1002h | Manufacturer status register | 00h | Read Only | unsigned 32 | 00000007h | Motor State |
| 1003h | Pre-defined error field | 00h | Read/Write | unsigned 8 | 00h | IndicatesHistoryErrorCode Quantity<br>Write0IsClearHistoryErrorCode |
| 1003h | Pre-defined error field | 01 ~ 10h | Read Only | unsigned 32 | 00000000h | HistoryErrorCode Sub-Index 01h IsLatestErrorCode<br>( alarm_m0 << 16 ) \| error_code |
| 1005h | COB-ID SYNC message | 00h | Read Only | unsigned 32 | 00000080h<br>20000080h | 11Bits-ID : 00000080h<br>29Bits-ID : 20000080h |
| 1006h | Communication cycle period (unit: us) | 00h | Read Only | unsigned 32 | 00000000h | Reserved |
| 1007h | Synchronous window length (unit: us) | 00h | Read Only | unsigned 32 | 00000000h | Reserved |
| 1008h | Manufacturer device name | 00h | Read Only | String | "01-M1S-K010R" |  |
| 1009h | Manufacturer hardware version | 00h | Read Only | String | "1", "2", "3" | "1" = ARev, "2" = BRev, And so on |
| 100Ah | Manufacturer software version | 00h | Read Only | String | "M01VDU1V0200b 2023120610 " |  |
| 100Ch | Guard time (unit: ms) | 00h | Read Only | unsigned 16 | 0000h | Reserved |

<!-- page 56 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 100Dh | Life time factor (unit: ms) | 00h | Read Only | unsigned 8 | 00h | Reserved |
| 1010h | Store parameters | 00h | Read Only | unsigned 8 | 04h | IndicatesMaximumSupported Sub-Index |
| 1010h | Store parameters | 01 ~ 04h | Read Only | unsigned 32 | 00000000h |  |
| 1011h | Restore default parameters | 00h | Read Only | unsigned 8 | 04h | IndicatesMaximumSupported Sub-Index |
| 1011h | Restore default parameters | 01 ~ 04h | Read Only | unsigned 32 | 00000000h |  |
| 1014h | COB-ID emergencyEmergencyMessageCOBIdentifier | 00h | Read Only | unsigned 32 | 00000080h + Node-ID<br>20000080h + Node-ID | 11Bits-ID : 00000080h + Node-ID<br>29Bits-ID : 20000080h + Node-ID |
| 1017h | Producer heartbeat timeProducer TimeInterval（Unitms） | 00h | Read/Write | unsigne16 | 0000h | 初始數值 = 開機時從參數 09-29 讀取 |

### 12.2 12.2 PDO

#### 12.2.1 12.2.1 PDO Setting

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 Communication number<br>RPDO2 Communication number<br>RPDO3 Communication number<br>RPDO4 Communication number | 00h | Read Only | unsigned8 | 06h | IndicatesMaximumSupportedSub-Index |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1<br>RPDO2<br>RPDO3<br>RPDO4 | 01h | Read Only | unsigned32 | RPDO1 00000200h + Node-ID 20000200h + Node-ID<br>RPDO2 00000300h + Node-ID 20000300h + Node-ID<br>RPDO3 00000400h + Node-ID 20000400h + Node-ID<br>RPDO4 00000500h + Node-ID 20000500h + Node-ID | This PDO COB-ID<br>RPDO1 11Bits-ID : 00000200h + Node-ID 29Bits-ID : 20000200h + Node-ID<br>RPDO2 11Bits-ID : 00000300h + Node-ID 29Bits-ID : 20000300h + Node-ID<br>RPDO3 11Bits-ID : 00000400h + Node-ID 29Bits-ID : 20000400h + Node-ID<br>RPDO4 11Bits-ID : 00000500h + Node-ID 29Bits-ID : 20000500h + Node-ID |

<!-- page 57 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1<br>RPDO2<br>RPDO3<br>RPDO4 | 02h | Read/Write | unsigned8 | FEh | TransmissionType SynchronousSynchronous：00 ~ F0h AsynchronousAsynchronous：FEh ~ FFh<br>上電初始值由參數 09-28 CANOpen RPDO Trigger Type 設定<br>0 : TransmissionType = FEh<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>其他: TransmissionType = FEh |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1<br>RPDO2<br>RPDO3<br>RPDO4 | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( Unit:0.1ms )<br>RPDO InNoneFunction |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1<br>RPDO2<br>RPDO3<br>RPDO4 | 04h | Read Only | unsigned8 | 00h | Reserved |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1<br>RPDO2<br>RPDO3<br>RPDO4 | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( Unit: 1ms )<br>RPDO InNoneFunction |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1<br>RPDO2<br>RPDO3<br>RPDO4 | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 Communication number<br>TPDO2 Communication number<br>TPDO3 Communication number<br>TPDO4 Communication number | 00h | Read Only | unsigned8 | 06h | IndicatesMaximumSupportedSub-Index |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1<br>TPDO2<br>TPDO3<br>TPDO4 | 01h | Read Only | unsigned32 | TPDO1 00000180h + Node-ID 20000180h + Node-ID<br>TPDO2 00000280h + Node-ID 20000280h + Node-ID<br>TPDO3 00000380h + Node-ID 20000380h + Node-ID<br>TPDO4 00000480h + Node-ID 20000480h + Node-ID | This PDO COB-ID<br>TPDO1 11Bits-ID : 00000180h + Node-ID 29Bits-ID : 20000180h + Node-ID<br>TPDO2 11Bits-ID : 00000280h + Node-ID 29Bits-ID : 20000280h + Node-ID<br>TPDO3 11Bits-ID : 00000380h + Node-ID 29Bits-ID : 20000380h + Node-ID<br>TPDO4 11Bits-ID : 00000480h + Node-ID 29Bits-ID : 20000480h + Node-ID |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1<br>TPDO2<br>TPDO3<br>TPDO4 | 02h | Read/Write | unsigned8 | FEh | 上電初始值由參數 09-27 CANOpen TPDO Trigger Type 設定<br>TransmissionType Acyclic synchronous AcyclicSynchronous: 0<br>Cyclic synchronous CyclicSynchronous: 01h ~ F0h<br>Asynchronous AsynchronousManufacturerSpecificEvent: FEh<br>Asynchronous AsynchronousEquipment ProtocolSpecificEvent: FFh |

<!-- page 58 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1<br>TPDO2<br>TPDO3<br>TPDO4 | 02h | Read/Write | unsigned8 | FEh | 上電初始值由參數 09-27 CANOpen TPDO Trigger Type 設定<br>0 : TransmissionType = FEh ( TPDOn 在收到 RPDOn 後傳送 )<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>5 : TransmissionType = FEh ( TPDO 在收到 RPDO1 後傳送 )<br>6 : TransmissionType = FEh ( TPDO 在收到 RPDO2 後傳送 )<br>7 : TransmissionType = FEh ( TPDO 在收到 RPDO3 後傳送 )<br>8 : TransmissionType = FEh ( TPDO 在收到 RPDO4 後傳送 )<br>9 : TransmissionType = FFh; EventTime = 10<br>10 : TransmissionType = FFh; EventTime = 25<br>11 : TransmissionType = FFh; EventTime = 50<br>12 : TransmissionType = FFh; EventTime = 100<br>13 : TransmissionType = FFh; EventTime = 250<br>14: TransmissionType = FFh; EventTime = 500<br>15 : TransmissionType = FFh; EventTime = 1000 |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1<br>TPDO2<br>TPDO3<br>TPDO4 | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( Unit:0.1us ) |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1<br>TPDO2<br>TPDO3<br>TPDO4 | 04h | Read Only | unsigned8 | 00h | Reserved |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1<br>TPDO2<br>TPDO3<br>TPDO4 | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( Unit: 1ms ) |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1<br>TPDO2<br>TPDO3<br>TPDO4 | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |

#### 12.2.2 12.2.2 PDO Mapping

up PDO Mapping Control Mode and 09-26 to Mapping direction ( Dexmart PDO Mapping )

up Aftercan SDO Modified PDO Mapping。

### 12.3 12.3 Modbus Register Mapping

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 3000h | Dynamic Data | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3000h | Dynamic Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h MappingData1 ( Modbus Address 0x0000 ) |
| 3001h | ParameterEEP: 01-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |

<!-- page 59 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 3001h | ParameterEEP: 01-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter01-01 ( Modbus Address 0x0100 ) |
| 3002h | ParameterEEP: 02-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3002h | ParameterEEP: 02-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter02-01 ( Modbus Address 0x0200 ) |
| 3003h | ParameterEEP: 03-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3003h | ParameterEEP: 03-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter03-01 ( Modbus Address 0x0300 ) |
| 3004h | ParameterEEP: 04-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3004h | ParameterEEP: 04-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter04-01 ( Modbus Address 0x0400 ) |
| 3005h | ParameterEEP: 05-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3005h | ParameterEEP: 05-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter05-01 ( Modbus Address 0x0500 ) |
| 3006h | ParameterEEP: 06-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3006h | ParameterEEP: 06-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter06-01 ( Modbus Address 0x0600 ) |
| 3007h | ParameterEEP: 07-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3007h | ParameterEEP: 07-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter07-01 ( Modbus Address 0x0700 ) |
| 3008h | ParameterEEP: 08-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3008h | ParameterEEP: 08-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter08-01 ( Modbus Address 0x0800 ) |
| 3009h | ParameterEEP: 09-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3009h | ParameterEEP: 09-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter09-01 ( Modbus Address 0x0900 ) |
| 300Ah | Command | 00h | Write Only | unsigned16 | 0000h<br>0022h<br>0026h<br>0027h | 0000h = Alarm Reset<br>0022h = Alarm History Reset<br>0026h = Com Error History Reset<br>0027h = Configuration |
| 3014h | Net-IO | 00h | Read/Write | unsigned16 | 0000h | Net-IO XState |
| 3033h | Alarm | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3033h | Alarm | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h MappingData1 ( Modbus Address 0x3300 ) |
| 303Dh | ParameterRAM: 01-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 303Dh | ParameterRAM: 01-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter01-01 ( Modbus Address 0x3D00 ) |
| 303Eh | ParameterRAM: 02-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 303Eh | ParameterRAM: 02-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter02-01 ( Modbus Address 0x3E00 ) |

<!-- page 60 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 303Fh | ParameterRAM: 03-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 303Fh | ParameterRAM: 03-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter03-01 ( Modbus Address 0x3F00 ) |
| 3040h | ParameterRAM: 04-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3040h | ParameterRAM: 04-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter04-01 ( Modbus Address 0x4000 ) |
| 3041h | ParameterRAM: 05-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3041h | ParameterRAM: 05-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter05-01 ( Modbus Address 0x4100 ) |
| 3042h | ParameterRAM: 06-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3042h | ParameterRAM: 06-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter06-01 ( Modbus Address 0x4200 ) |
| 3043h | ParameterRAM: 07-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3043h | ParameterRAM: 07-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter07-01 ( Modbus Address 0x4300 ) |
| 3044h | ParameterRAM: 08-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3044h | ParameterRAM: 08-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter08-01 ( Modbus Address 0x4400 ) |
| 3045h | ParameterRAM: 09-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3045h | ParameterRAM: 09-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter09-01 ( Modbus Address 0x4500 ) |
| 3046h | M1 : Monitor Data | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3046h | M1 : Monitor Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h MappingData1 ( Modbus Address 0x4600 ) |
| 304Ah | M2 : Monitor Data | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 304Ah | M2 : Monitor Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h MappingData1 ( Modbus Address 0x4A00 ) |
| 3048h | Communication ( RS232, RS485 ) ErrorCode | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3048h | Communication ( RS232, RS485 ) ErrorCode | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h MappingData1 ( Modbus Address 0x4800 ) |

### 12.4 12.4 Multi-CMD Mapping (Multi-drive / Multi-drive Lite)

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 3051h | Multi-Drive: M1 | 00h | Read Only | unsigned8 | 03h | IndicatesMaximumSupportedSub-Index |
| 3051h | Multi-Drive: M1 | 01h | Write Only | signed16 | 0000h | M1: MultiDrive CMD |
| 3051h | Multi-Drive: M1 | 02h | Write Only | signed16 | 0000h | M1: MultiDrive Data1 |

<!-- page 61 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 3051h | Multi-Drive: M1 | 03h | Write Only | signed16 | 0000h | M1: MultiDrive Data2 |
| 305Bh | Multi-Drive Lite: M1 | 00h | Read Only | unsigned8 | 02h | IndicatesMaximumSupportedSub-Index |
| 305Bh | Multi-Drive Lite: M1 | 01h | Write Only | signed16 | 0000h | M1: MultiDrive-Lite CMD |
| 305Bh | Multi-Drive Lite: M1 | 02h | Write Only | signed16 | 0000h | M1: MultiDrive-Lite Data |

<!-- page 62 -->
## 13 13 BVP OD

CANopen Object Dictionary of BVP drives.

- General communication objects
- PDO
  - PDO Setting
  - PDO Mapping
    - The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 0
    - The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 1
- Modbus Register Mapping
- Multi-CMD Mapping (Multi-drive / Multi-drive Lite)

### 13.1 13.1 General Communication Objects

| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1000h | Device type | 00h | Read Only | unsigned32 | 00000000h | Reserved. |
| 1001h | Error register | 00h | Read Only | unsigned8 | 00h | ErrorRegister = error_reg_m0 \| error_reg_m1 (error_reg_m1 is reserved for BVP) |
| 1002h | Manufacturer status register | 00h | Read Only | unsigned32 | 00000707h | Byte0 = Motor State M1, Byte1 = Motor State M2 (Motor State M2 is reserved for BVP) |
| 1003h | Pre-defined error field | 00h | Read/Write | unsigned8 | 00h | The count of alarm history.<br>Write a zero will clear the alarm history. |
| 1003h | Pre-defined error field | 01 ~ 10h | Read Only | unsigned32 | 00000000h | Alarm history<br>Sub-Index 01h is the latest alarm history.<br>( alarm_m1 << 24 ) \| ( alarm_m0 << 16 ) \| error_code |
| 1005h | COB-ID Sync message | 00h | Read Only | unsigned32 | 00000080h<br>20000080h | 11Bits-ID : 00000080h<br>29Bits-ID : 20000080h |
| 1006h | Communication cycle period (unit:us) | 00h | Read Only | unsigned32 | 00000000h | Reserved. |
| 1007h | Synchronous windows length (unit:us) | 00h | Read Only | unsigned32 | 00000000h | Reserved |
| 1008h | Manufacturer device name | 00h | Read Only | String | "BVPC-F190CE" | Model name of the product. |
| 1009h | Manufacturer hardware version | 00h | Read Only | String | "1", "2", "3" | "1" = Rev A, "2" = Rev B, so on… |

<!-- page 63 -->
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

### 13.2 13.2 PDO

#### 13.2.1 13.2.1 PDO Setting

| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1400h | RPDO1 parameter | 00h | Read Only | unsigned8 | 06h | Number of Entries. The highest Sub-Index supported. |
| 1401h | RPDO2 parameter | 00h | Read Only | unsigned8 | 06h | Number of Entries. The highest Sub-Index supported. |
| 1402h | RPDO3 parameter | 00h | Read Only | unsigned8 | 06h | Number of Entries. The highest Sub-Index supported. |
| 1403h | RPDO4 parameter | 00h | Read Only | unsigned8 | 06h | Number of Entries. The highest Sub-Index supported. |
| 1400h | RPDO1 parameter | 01h | Read Only | unsigned32 | RPDO1 00000200h + Node-ID<br>20000200h + Node-ID | For this PDO COB-ID<br>RPDO1<br>11Bits-ID : 00000200h + Node-ID<br>29Bits-ID : 20000200h + Node-ID |
| 1401h | RPDO2 parameter | 01h | Read Only | unsigned32 | RPDO2 00000300h + Node-ID<br>20000300h + Node-ID | For this PDO COB-ID<br>RPDO2<br>11Bits-ID : 00000300h + Node-ID<br>29Bits-ID : 20000300h + Node-ID |
| 1402h | RPDO3 parameter | 01h | Read Only | unsigned32 | RPDO3 00000400h + Node-ID<br>20000400h + Node-ID | For this PDO COB-ID<br>RPDO3<br>11Bits-ID : 00000400h + Node-ID<br>29Bits-ID : 20000400h + Node-ID |
| 1403h | RPDO4 parameter | 01h | Read Only | unsigned32 | RPDO4 00000500h + Node-ID | For this PDO COB-ID<br>RPDO4<br>11Bits-ID : 00000500h + Node-ID<br>29Bits-ID : 20000500h + Node-ID |

<!-- page 64 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1403h | RPDO4 parameter | 01h | Read Only | unsigned32 | 20000500h + Node-ID |  |
| 1400h | RPDO1 parameter | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Synchronous：00 ~ F0h<br>Asynchronous：FEh ~ FFh<br>Power on default is set by parameter 09-28 CANOpen RPDO Trigger Type<br>0 : TransmissionType = FEh<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>other: TransmissionType = FEh |
| 1401h | RPDO2 parameter | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Synchronous：00 ~ F0h<br>Asynchronous：FEh ~ FFh<br>Power on default is set by parameter 09-28 CANOpen RPDO Trigger Type<br>0 : TransmissionType = FEh<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>other: TransmissionType = FEh |
| 1402h | RPDO3 parameter | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Synchronous：00 ~ F0h<br>Asynchronous：FEh ~ FFh<br>Power on default is set by parameter 09-28 CANOpen RPDO Trigger Type<br>0 : TransmissionType = FEh<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>other: TransmissionType = FEh |
| 1403h | RPDO4 parameter | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Synchronous：00 ~ F0h<br>Asynchronous：FEh ~ FFh<br>Power on default is set by parameter 09-28 CANOpen RPDO Trigger Type<br>0 : TransmissionType = FEh<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>other: TransmissionType = FEh |
| 1400h | RPDO1 parameter | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( unit:0.1us )<br>No use for RPDO |
| 1401h | RPDO2 parameter | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( unit:0.1us )<br>No use for RPDO |
| 1402h | RPDO3 parameter | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( unit:0.1us )<br>No use for RPDO |
| 1403h | RPDO4 parameter | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( unit:0.1us )<br>No use for RPDO |
| 1400h | RPDO1 parameter | 04h | Read Only | unsigned8 | 00h | Reserved. |
| 1401h | RPDO2 parameter | 04h | Read Only | unsigned8 | 00h | Reserved. |
| 1402h | RPDO3 parameter | 04h | Read Only | unsigned8 | 00h | Reserved. |
| 1403h | RPDO4 parameter | 04h | Read Only | unsigned8 | 00h | Reserved. |
| 1400h | RPDO1 parameter | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( unit: 1ms )<br>No use for RPDO |
| 1401h | RPDO2 parameter | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( unit: 1ms )<br>No use for RPDO |
| 1402h | RPDO3 parameter | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( unit: 1ms )<br>No use for RPDO |
| 1403h | RPDO4 parameter | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( unit: 1ms )<br>No use for RPDO |
| 1400h | RPDO1 parameter | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |
| 1401h | RPDO2 parameter | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |
| 1402h | RPDO3 parameter | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |
| 1403h | RPDO4 parameter | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |
| 1800h | TPDO1 parameter | 00h | Read Only | unsigned8 | 06h | Number of Entries. The highest Sub-Index supported. |
| 1801h | TPDO2 parameter | 00h | Read Only | unsigned8 | 06h | Number of Entries. The highest Sub-Index supported. |
| 1802h | TPDO3 parameter | 00h | Read Only | unsigned8 | 06h | Number of Entries. The highest Sub-Index supported. |
| 1803h | TPDO4 parameter | 00h | Read Only | unsigned8 | 06h | Number of Entries. The highest Sub-Index supported. |
| 1800h | TPDO1 parameter | 01h | Read Only | unsigned32 | TPDO1 00000180h + Node-ID<br>20000180h + Node-ID | For this PDO COB-ID<br>TPDO1<br>11Bits-ID : 00000180h + Node-ID<br>29Bits-ID : 20000180h + Node-ID |
| 1801h | TPDO2 parameter | 01h | Read Only | unsigned32 | TPDO2 00000280h + Node-ID<br>20000280h + Node-ID | For this PDO COB-ID<br>TPDO2<br>11Bits-ID : 00000280h + Node-ID<br>29Bits-ID : 20000280h + Node-ID |
| 1802h | TPDO3 parameter | 01h | Read Only | unsigned32 | TPDO3 00000380h + Node-ID<br>20000380h + Node-ID | For this PDO COB-ID<br>TPDO3<br>11Bits-ID : 00000380h + Node-ID<br>29Bits-ID : 20000380h + Node-ID |
| 1803h | TPDO4 parameter | 01h | Read Only | unsigned32 | TPDO4 00000480h + Node-ID<br>20000480h + Node-ID | For this PDO COB-ID<br>TPDO4<br>11Bits-ID : 00000480h + Node-ID<br>29Bits-ID : 20000480h + Node-ID |
| 1800h | TPDO1 parameter | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Acyclic synchronous: 0<br>Cyclic synchronous: 01h ~ F0h<br>Asynchronous Manufacturer-Specific Event: FEh<br>Asynchronous Device Sub-Protocol Specific Event: FFh |
| 1801h | TPDO2 parameter | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Acyclic synchronous: 0<br>Cyclic synchronous: 01h ~ F0h<br>Asynchronous Manufacturer-Specific Event: FEh<br>Asynchronous Device Sub-Protocol Specific Event: FFh |
| 1802h | TPDO3 parameter | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Acyclic synchronous: 0<br>Cyclic synchronous: 01h ~ F0h<br>Asynchronous Manufacturer-Specific Event: FEh<br>Asynchronous Device Sub-Protocol Specific Event: FFh |
| 1803h | TPDO4 parameter | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Acyclic synchronous: 0<br>Cyclic synchronous: 01h ~ F0h<br>Asynchronous Manufacturer-Specific Event: FEh<br>Asynchronous Device Sub-Protocol Specific Event: FFh |

<!-- page 65 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1800h | TPDO1 parameter | 02h | Read/Write | unsigned8 | FEh | Power on default is set by parameter 09-27 CANOpen TPDO Trigger Type<br>0 : TransmissionType = FEh ( TPDOn is sent after RPDOn received )<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>5 : TransmissionType = FEh ( TPDO is sent after RPDO1 received )<br>6 : TransmissionType = FEh ( TPDO is sent after RPDO2 received )<br>7 : TransmissionType = FEh ( TPDO is sent after RPDO3 received )<br>8 : TransmissionType = FEh ( TPDO is sent after RPDO4 received )<br>9 : TransmissionType = FFh; EventTime = 10<br>10 : TransmissionType = FFh; EventTime = 25<br>11 : TransmissionType = FFh; EventTime = 50<br>12 : TransmissionType = FFh; EventTime = 100<br>13 : TransmissionType = FFh; EventTime = 250<br>14: TransmissionType = FFh; EventTime = 500<br>15 : TransmissionType = FFh; EventTime = 1000 |
| 1801h | TPDO2 parameter | 02h | Read/Write | unsigned8 | FEh | Power on default is set by parameter 09-27 CANOpen TPDO Trigger Type<br>0 : TransmissionType = FEh ( TPDOn is sent after RPDOn received )<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>5 : TransmissionType = FEh ( TPDO is sent after RPDO1 received )<br>6 : TransmissionType = FEh ( TPDO is sent after RPDO2 received )<br>7 : TransmissionType = FEh ( TPDO is sent after RPDO3 received )<br>8 : TransmissionType = FEh ( TPDO is sent after RPDO4 received )<br>9 : TransmissionType = FFh; EventTime = 10<br>10 : TransmissionType = FFh; EventTime = 25<br>11 : TransmissionType = FFh; EventTime = 50<br>12 : TransmissionType = FFh; EventTime = 100<br>13 : TransmissionType = FFh; EventTime = 250<br>14: TransmissionType = FFh; EventTime = 500<br>15 : TransmissionType = FFh; EventTime = 1000 |
| 1802h | TPDO3 parameter | 02h | Read/Write | unsigned8 | FEh | Power on default is set by parameter 09-27 CANOpen TPDO Trigger Type<br>0 : TransmissionType = FEh ( TPDOn is sent after RPDOn received )<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>5 : TransmissionType = FEh ( TPDO is sent after RPDO1 received )<br>6 : TransmissionType = FEh ( TPDO is sent after RPDO2 received )<br>7 : TransmissionType = FEh ( TPDO is sent after RPDO3 received )<br>8 : TransmissionType = FEh ( TPDO is sent after RPDO4 received )<br>9 : TransmissionType = FFh; EventTime = 10<br>10 : TransmissionType = FFh; EventTime = 25<br>11 : TransmissionType = FFh; EventTime = 50<br>12 : TransmissionType = FFh; EventTime = 100<br>13 : TransmissionType = FFh; EventTime = 250<br>14: TransmissionType = FFh; EventTime = 500<br>15 : TransmissionType = FFh; EventTime = 1000 |
| 1803h | TPDO4 parameter | 02h | Read/Write | unsigned8 | FEh | Power on default is set by parameter 09-27 CANOpen TPDO Trigger Type<br>0 : TransmissionType = FEh ( TPDOn is sent after RPDOn received )<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>5 : TransmissionType = FEh ( TPDO is sent after RPDO1 received )<br>6 : TransmissionType = FEh ( TPDO is sent after RPDO2 received )<br>7 : TransmissionType = FEh ( TPDO is sent after RPDO3 received )<br>8 : TransmissionType = FEh ( TPDO is sent after RPDO4 received )<br>9 : TransmissionType = FFh; EventTime = 10<br>10 : TransmissionType = FFh; EventTime = 25<br>11 : TransmissionType = FFh; EventTime = 50<br>12 : TransmissionType = FFh; EventTime = 100<br>13 : TransmissionType = FFh; EventTime = 250<br>14: TransmissionType = FFh; EventTime = 500<br>15 : TransmissionType = FFh; EventTime = 1000 |
| 1800h | TPDO1 parameter | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( unit:0.1ms ) |
| 1801h | TPDO2 parameter | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( unit:0.1ms ) |
| 1802h | TPDO3 parameter | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( unit:0.1ms ) |
| 1803h | TPDO4 parameter | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( unit:0.1ms ) |
| 1800h | TPDO1 parameter | 04h | Read Only | unsigned8 | 00h | Reserved. |
| 1801h | TPDO2 parameter | 04h | Read Only | unsigned8 | 00h | Reserved. |
| 1802h | TPDO3 parameter | 04h | Read Only | unsigned8 | 00h | Reserved. |
| 1803h | TPDO4 parameter | 04h | Read Only | unsigned8 | 00h | Reserved. |
| 1800h | TPDO1 parameter | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( unit: 1ms ) |
| 1801h | TPDO2 parameter | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( unit: 1ms ) |
| 1802h | TPDO3 parameter | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( unit: 1ms ) |
| 1803h | TPDO4 parameter | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( unit: 1ms ) |
| 1800h | TPDO1 parameter | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |
| 1801h | TPDO2 parameter | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |
| 1802h | TPDO3 parameter | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |
| 1803h | TPDO4 parameter | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |

#### 13.2.2 13.2.2 PDO Mapping

The PDO Mapping default is set by parameter 09-26 CANopen PDO Mapping when power on.
It can then set by SDO depends on the requirements.

##### 13.2.2.1 13.2.2.1 The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 0

| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 03h | Number of Entries. The highest Sub-Index supported. |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 30510108h | Index = 3051h, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive CMD |
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 30510210h | Index = 3051h, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive Data1 |

<!-- page 66 -->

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
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 30520210h | Reserved for BVP. Index = 3052h, Sub-Index = 02h, Size = 16Bits, M2: MultiDrive Data1 |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 30520310h | Reserved for BVP. Index = 3052h, Sub-Index = 03h, Size = 16Bits, M2: MultiDrive Data2 |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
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
<!-- page 67 -->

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
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 304A0208h | Reserved for BVP. Index = 304Ah, Sub-Index = 02h, Size = 8Bits, M2: Alarm Code |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 304A0510h | Reserved for BVP. Index = 304Ah, Sub-Index = 05h, Size = 16Bits, M2: Current Speed |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 304A1610h | Reserved for BVP. Index = 304Ah, Sub-Index = 16h, Size = 16Bits, M2: Current Encoder Index |
<!-- page 68 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1A01h | TPDO2 Mapping<br>Reserved for BVP. | 05h | Read/Write | unsigned32 | 304A1710h | Reserved for BVP. Index = 304Ah, Sub-Index = 17h, Size = 16Bits, M2: Current Encoder Pos |
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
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

##### 13.2.2.2 13.2.2.2 The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 1

| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 02h | Number of Entries. The highest Sub-Index supported. |
<!-- page 69 -->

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
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 305C0210h | Reserved for BVP. Index = 305Ch, Sub-Index = 02h, Size = 16Bits, M2: MultiDrive-Lite Data |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | Number of Entries. The highest Sub-Index supported. |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits, Net-IO |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits, M1: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 303F1110h | Reserved for BVP. Index = 303Fh, Sub-Index = 11h, Size = 16Bits, M2: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
<!-- page 70 -->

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
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 304A0208h | Reserved for BVP. Index = 304Ah, Sub-Index = 02h, Size = 8Bits, M2: Alarm Code |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 304A0510h | Reserved for BVP. Index = 304Ah, Sub-Index = 05h, Size = 16Bits, M2: Current Speed |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 304A0A10h | Reserved for BVP. Index = 304Ah, Sub-Index = 0Ah, Size = 16Bits, M2: Shunt I |

<!-- page 71 -->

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

<!-- page 72 -->

### 13.3 13.3 Modbus Register Mapping

| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 3000h | Dynamic Data | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3000h | Dynamic Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h map to Data1<br>( Modbus Address 0x0000 ) |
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
<!-- page 73 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 300Ah | Maintenance Command | 00h | Write Only | unsigned16 | 0000h<br>0022h<br>0026h<br>0027h | 0000h = Alarm Reset<br>0022h = Alarm History Reset<br>0026h = Com Error History Reset<br>0027h = Configuration |
| 3014h | Net-IO | 00h | Read/Write | unsigned16 | 0000h | Net-IO X status |
| 3033h | Alarm History | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3033h | Alarm History | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h map to Data1<br>( Modbus Address 0x3300 ) |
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
<!-- page 74 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
|---|---|---|---|---|---|---|
| 3045h | Parameter RAM: 09-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h map to parameter 09-01 ( Modbus Address 0x4500 ) |
| 3046h | M1 : Monitor Data | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3046h | M1 : Monitor Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h map to Data1<br>( Modbus Address 0x4600 ) |
| 304Ah | M2 : Monitor Data<br>Reserved for BVP. | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 304Ah | M2 : Monitor Data<br>Reserved for BVP. | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h map to Data1<br>( Modbus Address 0x4A00 ) |
| 3048h | COMM ( RS232, RS485 ) Error History | 00h | Read Only | unsigned8 | 20h | Number of Entries. The highest Sub-Index supported. |
| 3048h | COMM ( RS232, RS485 ) Error History | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h map to Data1<br>( Modbus Address 0x4800 ) |

### 13.4 13.4 Multi-CMD Mapping (Multi-drive / Multi-drive Lite)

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

<!-- page 75 -->
## 14 OMSX OD

CANopen Object Dictionary of OMSX drives.

- General communication objects
- PDO
  - PDO Setting
  - PDO Mapping
    - PDO Mapping when parameter 09-26 = 0:
    - PDO Mapping when parameter 09-26 = 1:
- Modbus Register Mapping
- Multi-CMD Mapping (Multi-drive / Multi-drive Lite)

### 14.1 General Communication Objects

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1000h | Device type | 00h | Read Only | unsigned 32 | 00000000h | Reserved |
| 1001h | Error register | 00h | Read Only | unsigned 8 | 00h | ErrorRegister = error_reg_m0 |
| 1002h | Manufacturer status register | 00h | Read Only | unsigned 32 | 00000007h | Motor State |
| 1003h | Pre-defined error field | 00h | Read/Write | unsigned 8 | 00h | IndicatesHistoryErrorCode<br>Quantity<br>Write0IsClearHistoryErrorCode |
| 1003h | Pre-defined error field | 01 ~ 10h | Read Only | unsigned 32 | 00000000h | HistoryErrorCode<br>Sub-Index 01h<br>IsLatestErrorCode<br>( alarm_m0 << 16 ) \| error_code |
| 1005h | COB-ID SYNC message | 00h | Read Only | unsigned 32 | 00000080h<br>20000080h | 11Bits-ID : 00000080h<br>29Bits-ID : 20000080h |
| 1006h | Communication cycle period (unit: us) | 00h | Read Only | unsigned 32 | 00000000h | Reserved |
| 1007h | Synchronous window length (unit: us) | 00h | Read Only | unsigned 32 | 00000000h | Reserved |
| 1008h | Manufacturer device name | 00h | Read Only | String | "01-OMS1C-N010RE" | |
| 1009h | Manufacturer hardware version | 00h | Read Only | String | "1", "2", "3" | "1" = ARev, "2" = BRev, And so on |
| 100Ah | Manufacturer software version | 00h | Read Only | String | "OMS1MD1V0100b 2025081910" | |

<!-- page 76 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 100Ch | Guard time (unit: ms) | 00h | Read Only | unsigned 16 | 0000h | Reserved |
| 100Dh | Life time factor (unit: ms) | 00h | Read Only | unsigned 8 | 00h | Reserved |
| 1010h | Store parameters | 00h | Read Only | unsigned 8 | 04h | IndicatesMaximumSupported Sub-Index |
| 1010h | Store parameters | 01 ~ 04h | Read Only | unsigned 32 | 00000000h | |
| 1011h | Restore default parameters | 00h | Read Only | unsigned 8 | 04h | IndicatesMaximumSupported Sub-Index |
| 1011h | Restore default parameters | 01 ~ 04h | Read Only | unsigned 32 | 00000000h | |
| 1014h | COB-ID emergencyEmergencyMessageCOBIdentifier | 00h | Read Only | unsigned 32 | 00000080h + Node-ID<br>20000080h + Node-ID | 11Bits-ID : 00000080h + Node-ID<br>29Bits-ID : 20000080h + Node-ID |
| 1017h | Producer heartbeat timeProducer TimeInterval（Unitms） | 00h | Read/Write | unsigne16 | 0000h | 初始數值 = 開機時從參數 09-29 讀取 |

### 14.2 PDO

#### 14.2.1 PDO Setting

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 Communication number<br>RPDO2 Communication number<br>RPDO3 Communication number<br>RPDO4 Communication number | 00h | Read Only | unsigned8 | 06h | IndicatesMaximumSupportedSub-Index |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 Communication number<br>RPDO2 Communication number<br>RPDO3 Communication number<br>RPDO4 Communication number | 01h | Read Only | unsigned32 | RPDO1<br>00000200h + Node-ID<br>20000200h + Node-ID<br>RPDO2<br>00000300h + Node-ID<br>20000300h + Node-ID<br>RPDO3<br>00000400h + Node-ID<br>20000400h + Node-ID<br>RPDO4<br>00000500h + | This PDO COB-ID<br>RPDO1<br>11Bits-ID : 00000200h + Node-ID<br>29Bits-ID : 20000200h + Node-ID<br>RPDO2<br>11Bits-ID : 00000300h + Node-ID<br>29Bits-ID : 20000300h + Node-ID<br>RPDO3<br>11Bits-ID : 00000400h + Node-ID<br>29Bits-ID : 20000400h + Node-ID<br>RPDO4<br>11Bits-ID : 00000500h + Node-ID<br>29Bits-ID : 20000500h + Node-ID |

<!-- page 77 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 Communication number<br>RPDO2 Communication number<br>RPDO3 Communication number<br>RPDO4 Communication number | 01h | Read Only | unsigned32 | Node-ID<br>20000500h + Node-ID | |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 Communication number<br>RPDO2 Communication number<br>RPDO3 Communication number<br>RPDO4 Communication number | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>SynchronousSynchronous：00 ~ F0h<br>AsynchronousAsynchronous：FEh ~ FFh<br>上電初始值由參數 09-28 CANOpen RPDO Trigger Type 設定<br>0 : TransmissionType = FEh<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>其他: TransmissionType = FEh |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 Communication number<br>RPDO2 Communication number<br>RPDO3 Communication number<br>RPDO4 Communication number | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( Unit:0.1ms )<br>RPDO InNoneFunction |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 Communication number<br>RPDO2 Communication number<br>RPDO3 Communication number<br>RPDO4 Communication number | 04h | Read Only | unsigned8 | 00h | Reserved |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 Communication number<br>RPDO2 Communication number<br>RPDO3 Communication number<br>RPDO4 Communication number | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( Unit: 1ms )<br>RPDO InNoneFunction |
| 1400h<br>1401h<br>1402h<br>1403h | RPDO1 Communication number<br>RPDO2 Communication number<br>RPDO3 Communication number<br>RPDO4 Communication number | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 Communication number<br>TPDO2 Communication number<br>TPDO3 Communication number<br>TPDO4 Communication number | 00h | Read Only | unsigned8 | 06h | IndicatesMaximumSupportedSub-Index |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 Communication number<br>TPDO2 Communication number<br>TPDO3 Communication number<br>TPDO4 Communication number | 01h | Read Only | unsigned32 | TPDO1<br>00000180h + Node-ID<br>20000180h + Node-ID<br>TPDO2<br>00000280h + Node-ID<br>20000280h + Node-ID<br>TPDO3<br>00000380h + Node-ID<br>20000380h + Node-ID<br>TPDO4<br>00000480h + Node-ID<br>20000480h + Node-ID | This PDO COB-ID<br>TPDO1<br>11Bits-ID : 00000180h + Node-ID<br>29Bits-ID : 20000180h + Node-ID<br>TPDO2<br>11Bits-ID : 00000280h + Node-ID<br>29Bits-ID : 20000280h + Node-ID<br>TPDO3<br>11Bits-ID : 00000380h + Node-ID<br>29Bits-ID : 20000380h + Node-ID<br>TPDO4<br>11Bits-ID : 00000480h + Node-ID<br>29Bits-ID : 20000480h + Node-ID |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 Communication number<br>TPDO2 Communication number<br>TPDO3 Communication number<br>TPDO4 Communication number | 02h | Read/Write | unsigned8 | FEh | TransmissionType<br>Acyclic synchronous AcyclicSynchronous: 0<br>Cyclic synchronous CyclicSynchronous: 01h ~ F0h<br>Asynchronous AsynchronousManufacturerSpecificEvent: FEh<br>Asynchronous AsynchronousEquipment ProtocolSpecificEvent: FFh |

<!-- page 78 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 Communication number<br>TPDO2 Communication number<br>TPDO3 Communication number<br>TPDO4 Communication number | 02h | Read/Write | unsigned8 | | 上電初始值由參數 09-27 CANOpen TPDO Trigger Type 設定<br>0 : TransmissionType = FEh ( TPDOn 在收到 RPDOn 後傳送 )<br>1 : TransmissionType = 01h<br>2 : TransmissionType = 02h<br>3 : TransmissionType = 03h<br>4 : TransmissionType = 04h<br>5 : TransmissionType = FEh ( TPDO 在收到 RPDO1 後傳送 )<br>6 : TransmissionType = FEh ( TPDO 在收到 RPDO2 後傳送 )<br>7 : TransmissionType = FEh ( TPDO 在收到 RPDO3 後傳送 )<br>8 : TransmissionType = FEh ( TPDO 在收到 RPDO4 後傳送 )<br>9 : TransmissionType = FFh; EventTime = 10<br>10 : TransmissionType = FFh; EventTime = 25<br>11 : TransmissionType = FFh; EventTime = 50<br>12 : TransmissionType = FFh; EventTime = 100<br>13 : TransmissionType = FFh; EventTime = 250<br>14: TransmissionType = FFh; EventTime = 500<br>15 : TransmissionType = FFh; EventTime = 1000 |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 Communication number<br>TPDO2 Communication number<br>TPDO3 Communication number<br>TPDO4 Communication number | 03h | Read/Write | unsigne16 | 0Ah | InhibitTime( Unit:0.1us ) |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 Communication number<br>TPDO2 Communication number<br>TPDO3 Communication number<br>TPDO4 Communication number | 04h | Read Only | unsigned8 | 00h | Reserved |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 Communication number<br>TPDO2 Communication number<br>TPDO3 Communication number<br>TPDO4 Communication number | 05h | Read/Write | unsigne16 | 0Ah | EventTime ( Unit: 1ms ) |
| 1800h<br>1801h<br>1802h<br>1803h | TPDO1 Communication number<br>TPDO2 Communication number<br>TPDO3 Communication number<br>TPDO4 Communication number | 06h | Read/Write | unsigned8 | 00h | SYNC_StartValue |

#### 14.2.2 PDO Mapping

PDO Mapping Parameterup value Parameter09-26 CANopen PDO Mapping Selection 。
up Aftercan SDO Modified PDO Mapping。

##### 14.2.2.1 When parameter 09-26 CANOpen PDO Mapping selection = 0, the PDO Mapping is as follows:

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 03h | IndicatesmostlargeHasSub-Index |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 30510108h | Index = 3051h, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive CMD |

<!-- page 79 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 30510210h | Index = 3051h, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive Data1 |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 30510310h | Index = 3051h, Sub-Index = 03h, Size = 16Bits, M1: MultiDrive Data2 |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h | |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h | |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h | |
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h | |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h | |
| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | IndicatesmostlargeHasSub-Index |
| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h | |
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 00000000h | |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h | |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h | |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h | |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h | |
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h | |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h | |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits, Net-IO |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits, M1: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h | |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h | |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h | |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h | |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h | |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h | |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 00000000h | |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 00000000h | |

<!-- page 80 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h | |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h | |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h | |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h | |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | IndicatesmostlargeHasSub-Index |
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 30460108h | Index = 3046h, Sub-Index = 01h, Size = 8Bits, M1: Motor State |
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 30460208h | Index = 3046h, Sub-Index = 02h, Size = 8Bits, M1: Alarm Code |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 30460510h | Index = 3046h, Sub-Index = 05h, Size = 16Bits, M1: Current Speed |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 30461610h | Index = 3046h, Sub-Index = 16h, Size = 16Bits, M1: Current Encoder Index |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 30461710h | Index = 3046h, Sub-Index = 17h, Size = 16Bits, M1: Current Encoder Pos |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h | |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h | |
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h | |
| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | IndicatesmostlargeHasSub-Index |
| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h | |
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 00000000h | |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h | |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h | |
| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h | |
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h | |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h | |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h | |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 30460910h | Index = 3046h, Sub-Index = 09h, Size = 16Bits, M1: Duty |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits, M1: Shunt I |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h | |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h | |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h | |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h | |

<!-- page 81 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h | |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h | |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | IndicatesmostlargeHasSub-Index |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 30460810h | Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 30460608h | Index = 3046h, Sub-Index = 06h, Size = 8Bits, XIN |
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 30461208h | Index = 3046h, Sub-Index = 12h, Size = 8Bits, YOUT |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 30460E10h | Index = 3046h, Sub-Index = 0Eh, Size = 16Bits, A0X |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h | |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h | |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h | |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h | |

##### 14.2.2.2 When parameter 09-26 CANOpen PDO Mapping selection = 1, the PDO Mapping is as follows:

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive-Lite Data |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 00000000h | |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h | |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h | |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h | |
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h | |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h | |
| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | IndicatesmostlargeHasSub-Index |
| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h | |
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 00000000h | |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h | |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h | |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h | |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h | |

<!-- page 82 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h | |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h | |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits, Net-IO |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits, M1: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h | |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h | |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h | |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h | |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h | |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h | |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 00000000h | |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 00000000h | |
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h | |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h | |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h | |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h | |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | IndicatesmostlargeHasSub-Index |
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 30460108h | Index = 3046h, Sub-Index = 01h, Size = 8Bits, M1: Motor State |
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 30460208h | Index = 3046h, Sub-Index = 02h, Size = 8Bits, M1: Alarm Code |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 30460510h | Index = 3046h, Sub-Index = 05h, Size = 16Bits, M1: Current Speed |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits, M1: Shunt I |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 30461310h | Index = 3046h, Sub-Index = 13h, Size = 16Bits, M1: Hall Cnt |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h | |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h | |

<!-- page 83 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h | |
| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | IndicatesmostlargeHasSub-Index |
| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h | |
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 00000000h | |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h | |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h | |
| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h | |
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h | |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h | |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h | |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 30460910h | Index = 3046h, Sub-Index = 09h, Size = 16Bits, M1: Duty |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits, M1: Shunt I |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h | |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h | |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h | |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h | |
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h | |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h | |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | IndicatesmostlargeHasSub-Index |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 30460810h | Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 30460608h | Index = 3046h, Sub-Index = 06h, Size = 8Bits, XIN |
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 30461208h | Index = 3046h, Sub-Index = 12h, Size = 8Bits, YOUT |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 30460E10h | Index = 3046h, Sub-Index = 0Eh, Size = 16Bits, A0X |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h | |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h | |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h | |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h | |

<!-- page 84 -->

### 14.3 Modbus Register Mapping

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 3000h | Dynamic Data | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3000h | Dynamic Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h MappingData1 ( Modbus Address 0x0000 ) |
| 3001h | ParameterEEP: 01-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3001h | ParameterEEP: 01-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter01-01 ( Modbus Address 0x0100 ) |
| 3002h | ParameterEEP: 02-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3002h | ParameterEEP: 02-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter02-01 ( Modbus Address 0x0200 ) |
| 3003h | ParameterEEP: 03-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3003h | ParameterEEP: 03-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter03-01 ( Modbus Address 0x0300 ) |
| 3004h | ParameterEEP: 04-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3004h | ParameterEEP: 04-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter04-01 ( Modbus Address 0x0400 ) |
| 3005h | ParameterEEP: 05-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3005h | ParameterEEP: 05-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter05-01 ( Modbus Address 0x0500 ) |
| 3006h | ParameterEEP: 06-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3006h | ParameterEEP: 06-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter06-01 ( Modbus Address 0x0600 ) |
| 3007h | ParameterEEP: 07-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3007h | ParameterEEP: 07-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter07-01 ( Modbus Address 0x0700 ) |
| 3008h | ParameterEEP: 08-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3008h | ParameterEEP: 08-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter08-01 ( Modbus Address 0x0800 ) |
| 3009h | ParameterEEP: 09-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3009h | ParameterEEP: 09-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter09-01 ( Modbus Address 0x0900 ) |
| 300Ah | Command | 00h | Write Only | unsigned16 | 0000h<br>0022h<br>0026h<br>0027h | 0000h = Alarm Reset<br>0022h = Alarm History Reset<br>0026h = Com Error History Reset<br>0027h = Configuration |
| 3014h | Net-IO | 00h | Read/Write | unsigned16 | 0000h | Net-IO XState |
| 3033h | Alarm | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3033h | Alarm | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h MappingData1 ( Modbus Address 0x3300 ) |

<!-- page 85 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 303Dh | ParameterRAM: 01-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 303Dh | ParameterRAM: 01-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter01-01 ( Modbus Address 0x3D00 ) |
| 303Eh | ParameterRAM: 02-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 303Eh | ParameterRAM: 02-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter02-01 ( Modbus Address 0x3E00 ) |
| 303Fh | ParameterRAM: 03-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 303Fh | ParameterRAM: 03-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter03-01 ( Modbus Address 0x3F00 ) |
| 3040h | ParameterRAM: 04-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3040h | ParameterRAM: 04-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter04-01 ( Modbus Address 0x4000 ) |
| 3041h | ParameterRAM: 05-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3041h | ParameterRAM: 05-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter05-01 ( Modbus Address 0x4100 ) |
| 3042h | ParameterRAM: 06-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3042h | ParameterRAM: 06-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter06-01 ( Modbus Address 0x4200 ) |
| 3043h | ParameterRAM: 07-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3043h | ParameterRAM: 07-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter07-01 ( Modbus Address 0x4300 ) |
| 3044h | ParameterRAM: 08-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3044h | ParameterRAM: 08-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter08-01 ( Modbus Address 0x4400 ) |
| 3045h | ParameterRAM: 09-XX | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3045h | ParameterRAM: 09-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h MappingParameter09-01 ( Modbus Address 0x4500 ) |
| 3046h | M1 : Monitor Data | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3046h | M1 : Monitor Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h MappingData1 ( Modbus Address 0x4600 ) |
| 304Ah | M2 : Monitor Data | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 304Ah | M2 : Monitor Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h MappingData1 ( Modbus Address 0x4A00 ) |
| 3048h | Communication ( RS232, RS485 ) ErrorCode | 00h | Read Only | unsigned8 | 20h | IndicatesMaximumSupportedSub-Index |
| 3048h | Communication ( RS232, RS485 ) ErrorCode | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h MappingData1 ( Modbus Address 0x4800 ) |

<!-- page 86 -->

### 14.4 Multi-CMD Mapping (Multi-drive / Multi-drive Lite)

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 3051h | Multi-Drive: M1 | 00h | Read Only | unsigned8 | 03h | IndicatesMaximumSupportedSub-Index |
| 3051h | Multi-Drive: M1 | 01h | Write Only | signed16 | 0000h | M1: MultiDrive CMD |
| 3051h | Multi-Drive: M1 | 02h | Write Only | signed16 | 0000h | M1: MultiDrive Data1 |
| 3051h | Multi-Drive: M1 | 03h | Write Only | signed16 | 0000h | M1: MultiDrive Data2 |
| 305Bh | Multi-Drive Lite: M1 | 00h | Read Only | unsigned8 | 02h | IndicatesMaximumSupportedSub-Index |
| 305Bh | Multi-Drive Lite: M1 | 01h | Write Only | signed16 | 0000h | M1: MultiDrive-Lite CMD |
| 305Bh | Multi-Drive Lite: M1 | 02h | Write Only | signed16 | 0000h | M1: MultiDrive-Lite Data |

<!-- page 87 -->

## 15 CMD Commands

### 15.1 Multi-drive Commands

Operating commands can be categorized as acknowledged and unacknowledged.

Echo (Acknowledged): The drive responds after receiving the command.

NoEcho (Unacknowledged): The drive does not respond after receiving the command. NoEcho command code = Echo command code + 100.

Motors support hot-switching between speed and position modes.

| Command | Code (Hex) / Echo | Code (Hex) / NoEcho | Description | motionCondition | DATA Definition。<br>0 = 0 / DATAn-1 | DATA Definition。<br>0 = 0 / DATAn-2 |
|---|---|---|---|---|---|---|
| ISTOP | 0 (00h) | 100 | i.e. (SpeedMode) | PositionControlMode<br>Motor State = Run or Motor State = Move | 0 | 0 |
| JG | 10 (0Ah) | 110 | Start/StoppedAndSpeedSetting。(SpeedMode)<br>DATAn-2 IsSettingSpeed。<br>DATAn-2 > 0 MotorCW Operation。<br>DATAn-2 < 0 MotorCCW Operation。<br>DATAn-2 = 0 MotorStopped。(StoppeddirectionSTOP-MODE Setting)<br>STOP-MODE = ON:<br>STOP-MODE = OFF: Stopped | PositionControlMode<br>Motor State != Wait<br>Motor State != STO<br>Motor State != Fault<br>Motor State != Free | 0 | TargetSpeed r/min |
| FREE | 5 (05h) | 105 | Motornot | PositionControlMode | 0 | 0 |
| SVON | 6 (06h) | 106 | Motor/ (servo on) | PositionControlMode | 0 | 0 |
| SVOFF | 7 (07h) | 107 | Motornot (Servo off)<br>canReset | PositionControlMode | 0 | 0 |
| ALM-RST | 8 (08h) | 108 | Fault(Alarm) | PositionControlMode<br>Faultcan | 0 | 0 |
| BRAKE | 9 (09h) | 109 | Motor | PositionControlMode<br>Motor State != Wait<br>Motor State != STO | 0 | 0 |
<!-- page 88 -->

| Command | Code (Hex) / Echo | Code (Hex) / NoEcho | Description | motionCondition | DATA Definition。<br>0 = 0 / DATAn-1 | DATA Definition。<br>0 = 0 / DATAn-2 |
|---|---|---|---|---|---|---|
| IMR | 11 (0Bh) | 111 | i.e. breakPerformRelative(PositionMode) CurrentlyPositionIsstartclick，motionSetting 。<br>Time = motionquantity x 2 / connect Command Speed | PositionControlMode<br>Motor State = Run or Motor State = Move<br>MotorSpeed != 0 | motion (up) | motion (below) |
| CS | 14 (0Eh) | 114 | ResetTargetPositionAndCurrentlyPosition (PositionMode) | PositionControlMode<br>Condition 1 or Condition 2<br>Condition 1：Motor State = Move and MotorSpeed < 30RPM<br>Condition 2：Motor State != Move | Position(up) Resetvalue | Position(below) Resetvalue |
| CMR | 15 (0Fh) | 115 | ContinuousRelativePosition motion (PositionMode)<br>CurrentlyPositionIsstartclick，motionSetting 。<br>/TimeAndSpeed OperationDataSetting。 | PositionControlMode<br>Motor State = Move or Running<br>IMRCommandalready Complete | motion (up) | motion (below) |
| CMA | 16 (10h) | 116 | ContinuousAbsolutePosition motion (PositionMode)<br>motionToSetting Position。/TimeAndSpeed OperationDataSetting。 | PositionControlMode<br>Motor State = Move or Running<br>IMRCommandalready Complete | Position(up) | Position(below) |
| NET-IO | 20 (14h) | 120 | Setting NET-IO State | PositionControlMode | 0 | oneBit MappingoneNET-IO ON/OFF Setting<br>0 = OFF<br>1 = ON |
| SO(Set Origin) | 30(1Eh) | 130 | CommandFunctionAnd CS same，At SO CommandSetting PositionAtPower cycleAfter Has<br>P.S. CurrentlyOnly OMS1 SupportedThisCommand | PositionControlMode<br>Condition 1 or Condition 2<br>Condition 1：Motor State = Move and MotorSpeed < 30RPM<br>Condition 2：Motor State != Move | Position(up) Resetvalue | Position(below) Resetvalue |
| NULL | 99 (63h) | 199 | Nonemotion 。useto DrivePosition | None | 0 | 0 |
<!-- page 89 -->

Note: When operating conditions are not met, the drive returns an exception response (FC 67h).

### 15.2 Multi-drive Commands

| Command | Code (Hex) / Hex | Code (Hex) / Ded | Description | motionCondition | DATA Definition。<br>0 = 0 / DATAn-2 |
|---|---|---|---|---|---|
| ISTOP | 00h | 0 | i.e. (SpeedMode) | FREE = OFF<br>EBRAKE = OFF<br>Motor State != Wait<br>Motor State != STO | 0 |
| JG | 01h | 1 | Start/StoppedAndSpeedSetting。<br>DATA > 0 MotorCW Operation，Speed/Duty IsDATA。<br>DATA < 0 MotorCCW Operation，SpeedIs/Duty DATA。<br>DATA = 0 MotorStopped。(StoppeddirectionSTOP-MODE Setting)<br>STOP-MODE = ON:<br>STOP-MODE = OFF: Stopped<br>VelocityControlModeifDATA SettingSpeedsmall60r/min(notIs0): Speedwill60r/min。 | FREE = OFF<br>EBRAKE = OFF<br>Motor State != Wait<br>Motor State != STO | Signed int (16bits)<br>+ : CW Operation<br>- : CCW Operation<br>0 : Stopped<br>VelocityMode: TargetSpeed r/min<br>Duty Mode:<br>PWM Duty 0.1% |
| FREE | 05h | 5 | Motornot ， Stopped。 | can | 0 |
| SVON | 06h | 6 | Motor(Enable ON)。 | Motor State != STO ( 9 ) | 0 |
| SVOFF | 07h | 7 | Motor(Enable OFF)。 | Enable Mode / Servo-On Mode notetc0<br>IO Servo-On = OFF<br>Motor State != STO ( 9 ) | 0 |
| ALM-RST | 08h | 8 | Fault(Alarm) | Faultcan | 0 |
| BRAKE | 09h | 9 | Motor | Motor State != STO ( 9 )<br>Motor State != WAIT ( 6 )<br>IO FREE = OFF | 0 |
| NET-IO | 14h | 20 | Setting NET-IO State | can | oneBit MappingoneNET-IO ON/OFF Setting<br>0 = OFF<br>1 = ON |
| NULL | 63h | 99 | Nonemotion 。useto DrivePosition | can | 0 |

Note: When operating conditions are not met, the drive returns an exception response (FC 43h).

Note: The drive must meet one of the following conditions to use Multi-Drive Lite communication:
<!-- page 90 -->

1. Control mode is set to position control
2. Speed adjustment method / Speed control OP Mode = Multi-Drive Lite
<!-- page 91 -->

## 16 Dexmart PDO Mapping

- 1. MultiCMD PDO Mapping
- 2. CIA402 ECat PDO Mapping
- 3. CIA402 CAN PDO Mapping

Currently supported PDOs include RPDO1, RPDO2, RPDO3, RPDO4, TPDO1, TPDO2, TPDO3, and TPDO4. The Mapping data varies according to the Control Mode and parameter 09-26 CANopen PDO Mapping settings. The drive determines which Mapping configuration to use based on these settings upon power-up.

To modify Mapping information after power-up, follow these steps:

1. Set Subindex 0 to 0
2. Configure Mapping information as required
   a. Currently only 8-bit, 16-bit, and 32-bit Mapping are supported
   b. Other bit sizes are not supported
3. Set Subindex 0 as required
4. If using EtherCAT, configuration must be performed in Pre-OP mode
5. For dual-axis drives, Motor 1 settings take priority

| Control Mode | Mappingdirection | Remarks |
|---|---|---|
| 0(Speed)<br>1(Duty)<br>2(MultiCMD)<br>3(Reserved) | MultiCMD PDO Mapping |  |
| 4(CIA402EtherCAT) | CIA402 ECat PDO Mapping |  |
| 5(CIA402CANBUS) | CIA402 CAN PDO Mapping |  |

### 16.1 1. MultiCMD PDO Mapping

When parameter 09-26 CANOpen PDO Mapping selection = 0, the PDO Mapping is as follows:

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 03h | IndicatesmostlargeHasSub-Index |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 30510108h | Index = 3051h, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive CMD |
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 30510210h | Index = 3051h, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive Data1 |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 30510310h | Index = 3051h, Sub-Index = 03h, Size = 16Bits, M1: MultiDrive Data2 |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
<!-- page 92 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | IndicatesmostlargeHasSub-Index |
| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits, Net-IO |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits, M1: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | IndicatesmostlargeHasSub-Index |
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 30460108h | Index = 3046h, Sub-Index = 01h, Size = 8Bits, M1: Motor State |
<!-- page 93 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 30460208h | Index = 3046h, Sub-Index = 02h, Size = 8Bits, M1: Alarm Code |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 30460510h | Index = 3046h, Sub-Index = 05h, Size = 16Bits, M1: Current Speed |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 30461610h | Index = 3046h, Sub-Index = 16h, Size = 16Bits, M1: Current Encoder Index |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 30461710h | Index = 3046h, Sub-Index = 17h, Size = 16Bits, M1: Current Encoder Pos |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | IndicatesmostlargeHasSub-Index |
| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 30460910h | Index = 3046h, Sub-Index = 09h, Size = 16Bits, M1: Duty |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits, M1: Shunt I |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | IndicatesmostlargeHasSub-Index |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 30460810h | Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 30460608h | Index = 3046h, Sub-Index = 06h, Size = 8Bits, XIN |
<!-- page 94 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 30461208h | Index = 3046h, Sub-Index = 12h, Size = 8Bits, YOUT |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 30460E10h | Index = 3046h, Sub-Index = 0Eh, Size = 16Bits, A0X |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

When parameter 09-26 CANOpen PDO Mapping selection = 1, the PDO Mapping is as follows:

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive-Lite Data |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | IndicatesmostlargeHasSub-Index |
| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits, Net-IO |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits, M1: Digital Speed 0 |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
<!-- page 95 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 305B0210h | Index = 305Bh, Sub-Index = 02h, Size = 16Bits, M1: MultiDrive-Lite Data |
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | IndicatesmostlargeHasSub-Index |
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 30460108h | Index = 3046h, Sub-Index = 01h, Size = 8Bits, M1: Motor State |
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 30460208h | Index = 3046h, Sub-Index = 02h, Size = 8Bits, M1: Alarm Code |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 30460510h | Index = 3046h, Sub-Index = 05h, Size = 16Bits, M1: Current Speed |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits, M1: Shunt I |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 30461310h | Index = 3046h, Sub-Index = 13h, Size = 16Bits, M1: Hall Cnt |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | IndicatesmostlargeHasSub-Index |
| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
<!-- page 96 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 30460910h | Index = 3046h, Sub-Index = 09h, Size = 16Bits, M1: Duty |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 30460A10h | Index = 3046h, Sub-Index = 0Ah, Size = 16Bits, M1: Shunt I |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | IndicatesmostlargeHasSub-Index |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 30460810h | Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 30460608h | Index = 3046h, Sub-Index = 06h, Size = 8Bits, XIN |
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 30461208h | Index = 3046h, Sub-Index = 12h, Size = 8Bits, YOUT |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 30460E10h | Index = 3046h, Sub-Index = 0Eh, Size = 16Bits, A0X |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

### 16.2 2. CiA 402 EtherCAT PDO Mapping

When parameter 09-26 CANOpen PDO Mapping selection = 0, the PDO Mapping is as follows:

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | IndicatesmostlargeHasSub-Index |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 60400010h | map control word |
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 60600008h | map mode of operation |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 60710010h | map target torque |
<!-- page 97 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 607A0020h | map taget position |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 60FF0020h | map target velocity |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 60400010h | map control word |
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 607A0020h | map target position |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 60400010h | map control word |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 60FF0020h | map target velocity |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 01h | IndicatesmostlargeHasSub-Index |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 00000008h | Dummy 8 Bit Data |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 05h | IndicatesmostlargeHasSub-Index |
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 60410010h | map status word |
<!-- page 98 -->

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 60610008h | map mode of operation display |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 60640020h | map actual position |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 606C0020h | map actual velocity |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 60770010h | map actual torque |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 60410010h | map status word |
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 60640020h | map actual position |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 60410010h | map status word |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 606C0020h | map actual velocity |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 01h | IndicatesmostlargeHasSub-Index |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 00000008 | Dummy 8 Bit Data |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 99 -->
### 16.3 3. CiA 402 CAN PDO Mapping

When parameter 09-26 CANOpen PDO Mapping selection = 0, the PDO Mapping is as follows:

| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1600h | RPDO1 Mapping | 00h | Read/Write | unsigned8 | 03h | IndicatesmostlargeHasSub-Index |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 60400010h | map control word |
| 1600h | RPDO1 Mapping | 02h | Read/Write | unsigned32 | 60600008h | map mode of operation |
| 1600h | RPDO1 Mapping | 03h | Read/Write | unsigned32 | 607A0020h | map taget position |
| 1600h | RPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1600h | RPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 60FF0020h | map target velocity |
| 1601h | RPDO2 Mapping | 02h | Read/Write | unsigned32 | 60810020h | map profile velocity |
| 1601h | RPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1601h | RPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 60830020h | map profile acceleration |
| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 60840020h | map profile deceleration |
| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1602h | RPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 00h | IndicatesmostlargeHasSub-Index |
| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 100 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1603h | RPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1603h | RPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 00h | Read/Write | unsigned8 | 03h | IndicatesmostlargeHasSub-Index |
| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 60410010h | map status word |
| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 60610008h | map mode of operation display |
| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 60640020h | map actual position |
| 1A00h | TPDO1 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A00h | TPDO1 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 606C0020h | map actual velocity |
| 1A01h | TPDO2 Mapping | 02h | Read/Write | unsigned32 | 60FD0020h | map digital inputs |
| 1A01h | TPDO2 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A01h | TPDO2 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | IndicatesmostlargeHasSub-Index |
| 1A02h | TPDO3 Mapping | 01h | Read/Write | unsigned32 | 60CB0020h | map acceleration actual value |
| 1A02h | TPDO3 Mapping | 02h | Read/Write | unsigned32 | 60770010h | map actual torque |
| 1A02h | TPDO3 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A02h | TPDO3 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 00h | IndicatesmostlargeHasSub-Index |
| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 101 -->
| Index | Description | Sub-Index | Read or Write | Data Type | Reference Value | Remarks |
|---|---|---|---|---|---|---|
| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 06h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 07h | Read/Write | unsigned32 | 00000000h |  |
| 1A03h | TPDO4 Mapping | 08h | Read/Write | unsigned32 | 00000000h |  |

<!-- page 102 -->
## 17 CIA402

### 17.1 1. CiA 402 Introduction

CiA 402 (CANopen Device Profile for Drives and Motion Control) is a CANopen communication protocol standard specifically designed for drives and motion control equipment. This protocol defines a standardized object dictionary structure, state machine model, and control modes, enabling drives from different manufacturers to communicate and be controlled in a consistent manner.

Key features:

- Standardized State Machine control flow
- Support for multiple motion control modes (position, velocity, torque, etc.)
- Complete object dictionary structure definition
- Support for PDO and SDO communication mechanisms
- Widely applied in industrial automation

#### 17.1.1 1.1 CiA 402 State Machine Architecture

CiA 402 defines a standard state machine to control the drive operation flow. The drive transitions between different states, ensuring safe and predictable operating behavior.

<!-- fig doc_id=canopen-en page=102 id=p102-f1 kind=other -->
[圖] 17.1.1 1.1 CiA 402 State Machine Architecture
Start
0
Not ready to switch on
1
15
Switch on disabled
Fault
2
7
14
13
12
10
Ready to switch on
Fault reaction active
3
6
Switched on
8
9
4
5
16
Quick stop active
Operation enabled
11
<!-- /fig -->

Main state descriptions:

- Start - System initial state
- Not ready to switch on - Drive not ready, initializing
- Switch on disabled - Drive initialized but power stage not enabled

<!-- page 103 -->
- Ready to switch on - Drive ready, waiting for enable command
- Switched on - Drive enabled but not in operation state
- Operation enabled - Drive in operation state, can execute control commands
- Quick stop active - Drive performing quick stop action
- Fault reaction active - Drive processing fault
- Fault - Fault state, drive stopped

State function support:

| Function | Not ready to switch on | Switch on disabled | Ready to switch on | Switched on | Operation enabled | Quick stop active | Fault reaction active | Fault | Remarks |
|---|---|---|---|---|---|---|---|---|---|
| use (if At) | Yes | Yes | Yes | Yes | is/no | is/no | Yes | Yes | IdentifierIsis/no:<br>Settingnotsame Hasthat |
| low | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes |  |
| high | No | No | No | Yes | Yes | Yes | Yes | No |  |
| motionFunctionEnable | No | No | No | No | Yes | Yes | Yes | No |  |
| ParameterSetting | Yes | Yes | Yes | Yes | is/no | is/no | is/no | Yes | IdentifierIsis/no:<br>Motorstaticstop = is<br>Motor staticstop = no |

State transition paths and actions:

| | TriggerEvent | motion |
|---|---|---|
| 0 | up OrResetAfter motionrotation | Drive andInitialization |
| 1 | motionrotation | StartCommunicationFunction |
| 2 | To Shutdown Command | None |
| 3 | To Switch on Command | connectpasshigh |
| 4 | To Enable operation Command | Enable motionFunction ClearthatHasinternalset-points |
| 5 | To Disable operation Command | use motionFunction |
| 6 | To Shutdown Command | breakhigh |
| 7 | To Quick stop Or Disable voltage Command | None |
| 8 | To Shutdown Command | use motionFunction,breakhigh |
| 9 | To Disable voltage Command | use motionFunction,breakhigh |
| 10 | To Disable voltage Or Quick stop Command | breakhigh |
| 11 | To Quick stop Command | Startfast StoppedFunction |
| 12 | fast StoppedFunctionComplete(quick stop option code = 1,2,3,4)Or To Disable voltage Command | use motionFunction,breakhigh |

<!-- page 104 -->
| | TriggerEvent | motion |
|---|---|---|
| 13 | Fault | Setting Faultreverse Function |
| 14 | motionrotation | use motionFunction,breakhigh |
| 15 | To Fault reset Command | FaultReset:ifDriveNoneFaultthenClear controlword In fault reset Bit |
| 16 | To Enable operation Command ( quick stop option code = 5,6,7,8) | Enable motionFunction |

#### 17.1.2 1.2 Object Dictionary Structure

The CiA 402 object dictionary is based on the CANopen standard, using a 16-bit Index and 8-bit Sub-index to define each communication object. The object dictionary is divided into the following main sections:

- 0x1000-0x1FFF: Communication Profile Area
- 0x6000-0x67FF: Manufacturer Specific Area
- 0x6040-0x60FF: CiA 402 Standard Control and Status Objects
- 0x6400-0x64FF: CiA 402 Motion Control Parameters

Core control objects:

- 6040h - Controlword: Control word for sending control commands and state transitions
- 6041h - Statusword: Status word for reporting current drive state
- 6060h - Modes of operation: Operating mode setting
- 6061h - Modes of operation display: Operating mode display

#### 17.1.3 1.3 Modes of Operation

The behavior of the PDS (Power Drive System) depends on the activated operating mode.

Supported operating modes include:

- 1 = Profile position mode
- 3 = Profile velocity mode
- 4 = Profile torque mode
- 6 = Homing mode
- 8 = Cyclic sync position mode
- 9 = Cyclic sync velocity mode
- 10 = Cyclic sync torque mode

#### 17.1.4 1.4 Core Control Object Description

##### 17.1.4.1 6040h - Controlword

The Controlword is used to indicate received commands to control the PDS FSA. The bit structure of the Controlword depends on the operating mode; manufacturer-specific bits may also be supported.

Controlword bit definitions:

| Bit Position | 15-11 | 10 | 9 | 8 | 7 | 6-4 | 3 | 2 | 1 | 0 |
|---|---|---|---|---|---|---|---|---|---|---|
| Function | ms | r | oms | h | fr | oms | eo | qs | ev | so |

Bit descriptions:

<!-- page 105 -->
- so (bit 0): switch on
- ev (bit 1): enable voltage
- qs (bit 2): quick stop
- eo (bit 3): enable operation
- oms (bits 4-6, 9): operation mode specific
- fr (bit 7): fault reset
- h (bit 8): halt
- r (bit 10): reserved
- ms (bits 11-15): manufacturer-specific

Command encoding table:

| Command | Bit 7 | Bit 3 | Bit 2 | Bit 1 | Bit 0 | rotation |
|---|---|---|---|---|---|---|
| Shutdown | 0 | X | 1 | 1 | 0 | 2,6,8 |
| Switch on | 0 | 0 | 1 | 1 | 1 | 3 |
| Switch on + enable operation | 0 | 1 | 1 | 1 | 1 | 4 |
| Disable voltage | 0 | X | X | 0 | X | 7,9,10,12 |
| Quick stop | 0 | X | 0 | 1 | X | 7,10,11 |
| Disable operation | 0 | 0 | 1 | 1 | 1 | 5 |
| Enable operation | 0 | 1 | 1 | 1 | 1 | 4,16 |
| Fault reset | 0→1↑ | X | X | X | X | 15 |

Notes:

- X = don't care
- ↑ = rising edge trigger
- Bits 4, 5, 6, 9 are operation mode specific
- Bits 11, 12, 13, 14, 15 are manufacturer-specific

##### 17.1.4.2 6041h - Statusword

The Statusword provides the state of the PDS FSA. Bits 0-6 and 9-10 indicate the supported operating modes.

Statusword bit definitions:

| Bit Position | 15 | 14 | 13 | 12 | 11 | 10 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 | 0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Function [待確認：bit columns differ from Bit descriptions below] | ms | oms | ila | tr | rm | ms | w | sod | qs | ve | f | oe | so | rtso |  |  |

Bit descriptions:

- rtso (bit 0): ready to switch on
- so (bit 1): switched on
- oe (bit 2): operation enabled
- f (bit 3): fault
- ve (bit 4): voltage enabled
- qs (bit 5): quick stop
- sod (bit 6): switch on disabled
- w (bit 7): warning
- ms (bit 8): manufacturer-specific

<!-- page 106 -->
- rm (bit 9): remote
- tr (bit 10): target reached
- ila (bit 11): internal limit active
- oms (bits 12-13): operation mode specific
- ms (bits 14-15): manufacturer-specific

State encoding table:

| State | PDS FSA State |
|---|---|
| xxxx xxxx x0xx 0000b | Not ready to switch on |
| xxxx xxxx x1xx 0000b | Switch on disabled |
| xxxx xxxx x01x 0001b | Ready to switch on |
| xxxx xxxx x01x 0011b | Switched on |
| xxxx xxxx x01x 0111b | Operation enabled |
| xxxx xxxx x00x 0111b | Quick stop active |
| xxxx xxxx x0xx 1111b | Fault reaction active |
| xxxx xxxx x0xx 1000b | Fault |

Important notes:

- Bit 4 (voltage enabled) = 1: Indicates high voltage is applied to the PDS
- Bit 5 (quick stop) = 0: Indicates the PDS is responding to a quick stop request
- Bit 7 (warning) = 1: Indicates a warning condition exists (e.g., target exceeds limit)
- Bit 9 (remote) = 1: Indicates currently under CiA 402 control; = 0 (local) indicates not under CiA 402 control (Control Mode is not set to 4 (CIA402ECat) or 5 (CIA402CAN))
- Bit 10 (target reached) = 1: Indicates the PDS has reached the setpoint target
- Bit 11 (internal limit active) = 1: Indicates an internal limit is active

### 17.2 Factor group

#### 17.2.1 1. Overview

Factor Group is an important mechanism in CiA 402 for handling unit conversion and scaling. It allows converting the drive's internal encoder increment values to user-defined engineering units (such as mm, degrees, revolutions, etc.).

#### 17.2.2 2. Core Concepts

##### 17.2.2.1 Why is Factor Group Needed?

In practical applications:

- The drive internally uses encoder increments as position units
- Users prefer to work with engineering units (mm, inch, degrees, etc.)
- Factor Group provides the conversion bridge between the two

<!-- page 107 -->
##### 17.2.2.2 Basic Conversion Formulas

17.2.2.2.1 Position Unit Conversion

Positionvalue(Use Unit) = (Positioninternal value × Feed Constant) / (Position Encoder Resolution × Gear Ratio)

17.2.2.2.2 Velocity Unit Conversion

Velocityvalue(Use Unit) = (Velocityinternal value × Feed Constant) / (Velocity Encoder Resolution × Gear Ratio) × Velocity Factor

#### 17.2.3 3. Main Object Descriptions

##### 17.2.3.1 1. Position Encoder Resolution (608Fh)

Encoder resolution

- Sub-index 01h: Encoder increments
- Sub-index 02h: Motor revolutions

Calculation formula:

Position Encoder Resolution = Encoder increments / Motor revolutions

Example: If the encoder has 4096 pulses per revolution

- Sub-index 01h = 4096
- Sub-index 02h = 1

##### 17.2.3.2 2. Gear Ratio (6091h)

Gear ratio

- Sub-index 01h: Motor shaft revolutions
- Sub-index 02h: Driving shaft revolutions

Calculation formula:

Gear Ratio = Motor shaft revolutions / Driving shaft revolutions

Example: 5:1 gear reducer

- Sub-index 01h = 5
- Sub-index 02h = 1

##### 17.2.3.3 3. Feed Constant (6092h)

Feed constant

- Sub-index 01h: Feed (user-defined units)
- Sub-index 02h: Driving shaft revolutions

Calculation formula:

Feed Constant = Feed / Driving shaft revolutions

Example: Ball screw lead 10mm

- Sub-index 01h = 10 (representing 10mm)
- Sub-index 02h = 1 (per revolution)

<!-- page 108 -->
##### 17.2.3.4 4. Velocity Factor (6096h)

Velocity factor

Used to adjust velocity units to user-defined units.

- Sub-index 01h: Numerator
- Sub-index 02h: Divisor

Default value: 1/1 (no additional scaling)

#### 17.2.4 4. Practical Application Examples

##### 17.2.4.1 Example: Linear Stage Configuration

System specifications:

- Encoder: 2048 ppr
- Gear reducer: None (1:1)
- Ball screw: 5mm lead
- Desired unit: mm

Settings:

- 608Fh (Position Encoder Resolution):
  - Sub-index 01h = 2048
  - Sub-index 02h = 1
- 6091h (Gear Ratio):
  - Sub-index 01h = 1
  - Sub-index 02h = 1
- 6092h (Feed Constant):
  - Sub-index 01h = 5
  - Sub-index 02h = 1

Result: Position value unit is mm

#### 17.2.5 5. Frequently Asked Questions

##### 17.2.5.1 Q1: Why do Position and Velocity Encoder Resolution need separate settings?

Some systems use independent velocity sensors, which require separate definitions. If no independent velocity sensor is used, velocity is calculated from position differentiation.

##### 17.2.5.2 Q2: What happens if Factor settings are incorrect?

- Position/velocity values will not match expectations
- May exceed software limits
- Recommend testing with small movements first to verify

##### 17.2.5.3 Q3: How to verify Factor settings are correct?

1. Command a fixed distance move (e.g., 100mm)
2. Physically measure the actual travel distance
3. Compare for consistency

#### 17.2.6 6. Recommended Configuration Procedure

1. Confirm mechanical specifications
  - Encoder specifications

<!-- page 109 -->
  - Gear ratio
  - Transmission mechanism parameters
2. Calculate Factor parameters
  - Use the above formulas to calculate each object value
3. Set object values
  - Write sequentially to 608Fh, 6091h, 6092h, etc.
4. Test and verify
  - Small range movement test
  - Confirm actual displacement matches the command

#### 17.2.7 7. Factor Group Related Object Table

##### 17.2.7.1 Position-related objects

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 607Ah | Target position (TargetPosition) | Integer32(rw) | SettingDriveAtPositionModebelow TargetPosition | Use DefinitionUnit， Factor Group rotation Isinternal quantityvalue |
| 607Dh | Software position limit (PositionLimit) | Array(rw) | DefinitionAbsolutePosition LimitRange | Sub-index 01h: Min position limit<br>Sub-index 02h: Max position limit<br>- Limit position demand value And position actual value<br>- EachnewTargetPositionallwillbe<br>- ifneed use will Min And Max all Is 0； |
| 607Fh | Max profile velocity (mostlarge Velocity) | Unsigned32(rw) | Definition motion In mostlargeVelocity | use directiondirection；UseAnd 6081h (Profile velocity) sameUnit； use LimitVelocityup |
| 6080h | Max motor speed (MotormostlargeSpeed) | Unsigned32(rw) | Motor mostlargeSpeed | Motor ；use Motor；Unit: r/min OrUse DefinitionVelocityUnit |
| 608Fh | Position encoder resolution (PositionEncoderResolution) | Array (Unsigned32)(rw) | DefinitionEncoder quantityAndMotorrotationnumber close | Sub-index 01h: Encoder increments (Encoder quantity)<br>Sub-index 02h: Motor revolutions (Motorrotationnumber)<br>- : Resolution = increments / revolutions |

##### 17.2.7.2 Gear and feed-related objects

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 6091h | Gear ratio (Gear) | Array (Unsigned32)(rw) | DefinitionMotorAxisAnd outputAxis Speed | Sub-index 01h: Motor shaft revolutions (MotorAxisrotationnumber)<br>Sub-index 02h: Driving shaft revolutions (outputAxisrotationnumber)<br>- : Gear ratio = Motorrotationnumber / outputAxisrotationnumber |

<!-- page 110 -->
| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 6091h | Gear ratio (Gear) |  |  | - Example: 5:1 → 5/1 |
| 6092h | Feed constant (Feed number) | Array (Unsigned32)(rw) | Definition outputAxis rotationonerevolutions motion | Sub-index 01h: Feed (Feedquantity，Use Unit)<br>Sub-index 02h: Driving shaft revolutions (outputAxisrotationnumber)<br>- : Feed constant = feed / outputAxisrotationnumber<br>- Example: 10mm → 10/1 |

##### 17.2.7.3 Velocity and acceleration factors

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 6096h | Velocity factor (Velocity) | Array (Unsigned32)(rw) | VelocityUnit | Sub-index 01h: Numerator (divide)<br>Sub-index 02h: Divisor (divide)<br>- Defaultvalue: 1/1；use Use DefinitionVelocityUnit |
| 6097h | Acceleration factor (Acceleration) | Array (Unsigned32)(rw) | AccelerationUnit | Sub-index 01h: Numerator (divide)<br>Sub-index 02h: Divisor (divide)<br>- Defaultvalue: 1/1；use Use DefinitionAccelerationUnit |
| 60A2h | Jerk factor () | Array (Unsigned32)(rw) | Unit | Sub-index 01h: Numerator (divide)<br>Sub-index 02h: Divisor (divide)<br>- Defaultvalue: 1/1；use Use Definition Unit |

##### 17.2.7.4 SI Unit Definitions (currently read-only)

Object 60A8h: SI unit position

Figure: SI unit position

31-24: FDh (means 10^-3)

23-16: 01h (means m)

15-8: 00h

7-0: reserved (00h)

MSB = 31, LSB = 0

Object 60A9h: SI unit velocity

Figure: SI unit velocity

31-24: FDh (means 10^-3)

23-16: 01h (means m)

15-8: 03h (means s)

7-0: reserved (00h)

MSB = 31, LSB = 0

Object 60AAh: SI unit acceleration

Figure: SI unit acceleration

31-24: FDh (means 10^-3)

23-16: 01h (means m)

15-8: 57h (means s^2)

7-0: reserved (00h)

MSB = 31, LSB = 0

<!-- page 111 -->

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 60A8h | SI unit position (SI PositionUnit) | Unsigned32(ro) | DefinitionUse PositionUnit | Bit 0-7: Reserved(00h)<br>Bit 8-15: 00h<br>Bit 16-23: Unit Code (01h=m)<br>Bit 24-31: Before (FDh=10⁻³)<br>- Example: mm → FD 01 00 00 |
| 60A9h | SI unit velocity (SI VelocityUnit) | Unsigned32(ro) | DefinitionUse VelocityUnit | Bit 0-7: Reserved(00h)<br>Bit 8-15: 03h=s<br>Bit 16-23: Unit Code (01h=m)<br>Bit 24-31: Before (FDh=10⁻³)<br>- Example: mm/s → FD 01 03 00 |
| 60AAh | SI unit acceleration (SI AccelerationUnit) | Unsigned32(ro) | DefinitionUse AccelerationUnit | Bit 0-7: Reserved(00h)<br>Bit 8-15: 57h=s²<br>Bit 16-23: Unit Code (01h=m)<br>Bit 24-31: Before (FDh=10⁻³)<br>- Example: mm/s² → FD 01 57 00 |

### 17.3 Profile position mode (PP)

#### 17.3.1 1. Mode Overview

Profile Position Mode (PP Mode) is the most commonly used position control mode, providing point-to-point position control functionality. The drive's built-in trajectory generator automatically plans the motion trajectory from the current position to the target position based on configured velocity and acceleration parameters.

#### 17.3.2 2. Key Features

##### 17.3.2.1 1. Trajectory Planning

- Automatic path planning: Drive automatically calculates the optimal motion path
- Smooth motion: Ensures smooth acceleration/deceleration, reducing mechanical shock

##### 17.3.2.2 2. Positioning Methods

- Absolute positioning: Move to a specified absolute position
- Relative positioning: Move a specified distance from the current position
- Continuous positioning: Supports buffered execution of multiple position points

##### 17.3.2.3 3. Motion Control Options

- Single set-point: New command is executed immediately
- Set of set-points: Buffered position commands executed sequentially

#### 17.3.3 3. PP Mode Application Scenarios

- Pick & Place applications
- Point-to-point positioning control

<!-- page 112 -->

- Multi-axis synchronous positioning
- Automated production line positioning
- CNC machine tool positioning

PP Mode is the most flexible positioning mode, suitable for most applications requiring precise position control.

#### 17.3.4 4. Control Architecture

<!-- fig doc_id=canopen-en page=112 id=p112-f1 kind=other -->
[圖] 17.3.4 4. Control Architecture
Trajectory generator parameters
Target position (607Ah)
Trajectory generator
Position demand internal value (60FCh) or Position demand Value (6062h)
Position control law parameters
Position control function
Control effort (60FAh)
<!-- /fig -->

<!-- page 113 -->

<!-- fig doc_id=canopen-en page=113 id=p113-f1 kind=other -->
[圖] 17.3.4 4. Control Architecture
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
Position demand internal value (60FCh) or Position demand value (6062h)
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
<!-- /fig -->

#### 17.3.5 5. Object Polarity (607Eh) Alternative

Object Polarity (607Eh) is currently not supported. If direction reversal is required, it can be achieved by configuring object M1: Motor CW Direction Definition

- Index = 3001h
- SubIndex = 05h
- 0 = Normal, 1 = Reversed
- Power cycle is required after configuration

<!-- page 114 -->

#### 17.3.6 6. Controlword Bit Definitions (PP Mode)

| Bit |  | FunctionDescription |
|---|---|---|
| 4 | New set-point | 0→1：open new motion |
| 5 | Change set immediately | 0：etc Current Complete<br>1： i.e. new |
| 6 | abs/rel | 0：Absolute<br>1：Relative |
| 8 | Halt | 1： Current motion |
| 9 | Change on set-point | 1： CurrentVelocity ToCurrentTarget， After new |

#### 17.3.7 7. Statusword Bit Definitions (PP Mode)

| Bit |  | FunctionDescription |
|---|---|---|
| 10 | Target reached | 1：alreadyTo TargetPosition |
| 12 | Set-point acknowledge | 0：etc newSettingclick<br>1：positiveAt Settingclick |
| 13 | Following error | 1： and |

#### 17.3.8 8. Positioning Mode Details

##### 17.3.8.1 1. Single Set-Point Mode (Change set immediately = 1)

click：newCommandwill i.e.InbreakCurrent motion
use：Requiredfast combine

Operational ：
1. WriteTargetPosition (0x607A)
2. Controlword bit 5 = 1
3. Controlword bit 4 = 0→1 (up Trigger)
4. Drive i.e. new

##### 17.3.8.2 2. Set-Point Sequence Mode (Change set immediately = 0) (currently supports only two set-points)

click：newCommandwilletc Current CompleteAfter
use：multiclickContinuous

Operational ：
1. WritetheoneTargetPosition
2. Controlword bit 5 = 0
3. Controlword bit 4 = 0→1
4. WritebelowoneTargetPosition
5. Controlword bit 4 = 0→1
6. Drivewill thatHasPositionclick

<!-- page 115 -->

#### 17.3.9 9. PP Mode Related Object Table

##### 17.3.9.1 Position-related objects

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 607Ah | Target position (TargetPosition) | Integer32(rw) | SettingDriveAtPositionModebelow TargetPosition | Use DefinitionUnit |
| 607Dh | Software position limit (PositionLimit) | Array(rw) | DefinitionAbsolutePosition LimitRange | Sub-index 01h: Min position limit<br>Sub-index 02h: Max position limit<br>all Is 0 then useThisFunction<br>CommandExceededRange notwill, status wordInbit7 warnwillbe Is1 |
| 6062h | Position demand value (Position value) | Integer32(ro) | outputPosition | Use DefinitionUnit |
| 6064h | Position actual value (PositionActualvalue) | Integer32(ro) | EncoderRead ActualPosition | Use DefinitionUnit |
| 60FCh | Position demand internal value (internal Position value) | Integer32(ro) | PP mode output | internal TargetPosition |

##### 17.3.9.2 Velocity-related objects

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 6081h | Profile velocity (motionVelocity) | Unsigned32(rw) | After TargetVelocity | Use DefinitionVelocityUnit |
| 607Fh | Max profile velocity (mostlarge motionVelocity) | Unsigned32(rw) | motionVelocity up value | Use DefinitionAccelerationUnit<br>use Limit Profile velocity |
| 6080h | Max motor speed (mostlargeMotorSpeed) | Unsigned32(rw) | Motor mostlargeSpeed | Use DefinitionAccelerationUnit<br>FromMotor mostlargeSpeed |
| 6082h | End velocity (clickVelocity) | Unsigned32(rw) | To TargetPosition Velocity | Use DefinitionAccelerationUnit<br>DefaultIs 0 (Stopped) |

##### 17.3.9.3 Acceleration/deceleration-related objects

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 6083h | Profile acceleration (motionAcceleration) | Unsigned32(rw) | Use Acceleration | Use DefinitionAccelerationUnit |
| 6084h | Profile deceleration (motionDeceleration) | Unsigned32(rw) | Use Deceleration | Use DefinitionAccelerationUnit |
| 6085h | Quick stop deceleration (fast StoppedDeceleration) | Unsigned32(rw) | Quick stop Function Deceleration | Use DefinitionAccelerationUnit<br>Quick stop option code = 2 Or 6 Use |
| 60C5h | Max acceleration (mostlargeAcceleration) | Unsigned32(rw) | Acceleration up value | Use DefinitionAccelerationUnit<br>use |

<!-- page 116 -->

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 60C6h | Max deceleration (mostlargeDeceleration) | Unsigned32(rw) | Deceleration up value | Use DefinitionAccelerationUnit<br>use |

##### 17.3.9.4 Positioning option objects

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 60F2h | Positioning option code (select Code) | Unsigned16(rw) | Control Behavior select Setting | bit 0-1: Relative<br>00 = Relative BeforetimesTarget<br>01 = Relative Position demand<br>10 = Relative Position actual<br>bit 2-3: i.e. moreBehavior(Not supported)<br>00 = i.e.<br>01 = To oldTargetAfter combinenew<br>bit 4-5:<br>00 = Standard<br>01 = To After motion<br>10 = canconnect newSetting motion<br>bit 6-7: rotationAxisdirectiondirection (Not supported)<br>00 = Standard (can>360°)<br>01 = Onlynegativedirection<br>10 = Onlypositivedirection<br>11 = most |

### 17.4 Cyclic synchronous position mode (CSP)

#### 17.4.1 1. Mode Overview

Cyclic Synchronous Position Mode (CSP Mode) is a cyclic synchronous position control mode where the trajectory generator resides in the host controller rather than the drive. The controller continuously sends target positions to the drive at fixed intervals (typically 1-10ms), and the drive follows these position commands in real-time. Its core characteristics are:

- Trajectory generator on controller side: Unlike PP Mode, CSP Mode motion planning is handled by the host controller (PLC/Motion Controller)
- Cyclic synchronous update: Controller sends target positions at fixed intervals (Interpolation time period)
- Real-time position control: Drive only handles position closed-loop control, no trajectory planning
- Optional feedforward compensation: Supports velocity feedforward (Velocity offset) and torque feedforward (Torque offset)

##### 17.4.1.1 Main differences from PP Mode

| Item | PP Mode | CSP Mode |
|---|---|---|
|  | Driveinternal | Control |
| Updateddirection | timesTargetPosition | Cycle ContinuousUpdated |

<!-- page 117 -->

| Item | PP Mode | CSP Mode |
|---|---|---|
| Velocity/AccelerationSetting | DriveParameter | Control |
| Synchronous | Synchronous | Synchronous |
| i.e. need | low | high（ Cycle） |

#### 17.4.2 2. CSP Mode Application Scenarios

- CNC machining centers: Complex contour machining
- Robot control: Multi-axis coordinated motion
- Synchronous conveyor systems: Precise speed matching
- 3D printing: Continuous path control
- Electronic assembly: High-speed, high-precision positioning

#### 17.4.3 3. Control Architecture

<!-- fig doc_id=canopen-en page=117 id=p117-f1 kind=other -->
[圖] 17.4.3 3. Control Architecture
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

<!-- page 118 -->

<!-- fig doc_id=canopen-en page=118 id=p118-f1 kind=other -->
[圖] 17.4.3 3. Control Architecture
Position range limit (607Bh)(暫不支援)
Software position limit (607Dh)
Position offset (60B0h)
Target Position (607Ah)
Limit function
Multiplier
Position actual value (6064h)
Polarity(607Eh)(暫不支援)
Following error window (6065h)
Following error actual value (60F4h)
Following error time out (6066h) [ms]
Max motor speed (6080h)
Multiplier
Velocity actual value (606Ch)
Polarity(607Eh)(暫不支援)
Velocity offset (60B1h)
Velocity sensor actual value (6069h)(暫不支援)
Quick-stop deceleration (6085h)
Drive control function
Quick-stop option code (605Ah)
Torque actual value (6077h)
Motion profile type (6086h)(暫不支援)
Interpolation time period (60C2h)
Torque offset (60B2h)
Multiplier
Motor rated torque (6076h)
Max torque (6072h)
Multiplier
Motor rated torque (6076h)
<!-- /fig -->

#### 17.4.4 4. Object Polarity (607Eh) Alternative

Object Polarity (607Eh) is currently not supported. If direction reversal is required, it can be achieved by configuring object M1: Motor CW Direction Definition

- Index = 3001h
- SubIndex = 05h
- 0 = Normal, 1 = Reversed
- Power cycle is required after configuration

#### 17.4.5 5. Statusword Bit Definitions (CSP Mode)

| Bit |  | Description |
|---|---|---|
| 10 | Reserved | Reserved |

<!-- page 119 -->

| Bit |  | Description |
|---|---|---|
| 12 | Drive follows command | 0：Drive and<br>1：DrivepositiveAtand Command |
| 13 | Following error | 1： and |

#### 17.4.6 6. CSP Mode Core Object Table

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 607Ah | Target position (TargetPosition) | Integer32(rw) | Control CyclicTargetPosition | Use DefinitionUnit<br>AbsolutePositionvalue<br>Each CycleUpdated |
| 60B0h | Position offset (Position) | Integer32(rw) | ToTargetPosition quantity | Use DefinitionUnit<br>Positionto<br>most Position = Target position + Position offset |
| 60B1h | Velocity offset (Velocity) | Integer32(rw) | VelocityBefore value | Use DefinitionVelocityUnit<br>use motion<br>ToVelocityControl |
| 60B2h | Torque offset (Torque) | Integer16(rw) | TorqueBefore value | thousanddivide Torque<br>use/<br>ToTorqueControl |
| 60C2h | Interpolation time period (valueTimeCycle) | Array(rw) | DefinitionSynchronousCycleTime | Sub-index 01: Cyclevalue<br>Sub-index 02: Time number<br>use Cycle value |
| 607Dh | Software position limit (PositionLimit) | Array(rw) | DefinitionAbsolutePosition LimitRange | Sub-index 01h: Min position limit<br>Sub-index 02h: Max position limit<br>all Is 0 then useThisFunction<br>CommandExceededRange notwill, status wordInbit7 warnwillbe Is1 |
| 6064h | Position actual value (PositionActualvalue) | Integer32(ro) | EncoderRead ActualPosition | Use DefinitionUnit |
| 6085h | Quick stop deceleration (fast StoppedDeceleration) | Unsigned32(rw) | Quick stop Function Deceleration | Use DefinitionAccelerationUnit<br>Quick stop option code = 2 Or 6 Use |
| 6080h | Max motor speed (MotormostlargeVelocity) | Unsigned32(rw) | LimitMotormosthighSpeed | Use DefinitionUnit<br>to Motor |
| 6072h | Max torque (mostlargeTorque) | Unsigned16(rw) | mostlarge Torque | thousanddivide Torque<br>TorqueLimit |

<!-- page 120 -->

#### 17.4.7 7. Important Notes

1. CSP Mode has no internal trajectory planning: All acceleration/deceleration planning is handled by the controller
2. High real-time requirements: Target position must be updated punctually every cycle
3. Interpolation time period (60C2h): For optimal control performance, interpolation settings must be configured correctly
4. Bit 12 is important: Confirms whether the drive accepts and uses the target position
5. Communication latency impact: Network delay directly affects control performance

### 17.5 Position control function

- 1. Basic Functions
- 2. Position Control Function Related Objects
  - Position control and monitoring objects

#### 17.5.1 1. Basic Functions

##### Position control function

<!-- fig doc_id=canopen-en page=120 id=p120-f1 kind=other -->
[圖] Position control function
when the output of the position control is not a velocity demand value, the object control effort (see object 60FAh) can not be used
Position demand value (6062h)
Position actual value (6064h)
Closed- loop position control
Control effort (60FAh)
<!-- /fig -->

##### Following error (functional overview)

<!-- fig doc_id=canopen-en page=120 id=p120-f2 kind=other -->
[圖] Following error (functional overview)
Following error time out (6066h)
Following error window (6065h)
Position demand value (6062h)
Position actual value (6064h)
Window comparator
Timer
Following error in statusword (6041h)
<!-- /fig -->

##### Position reached (functional overview)

<!-- page 121 -->

<!-- fig doc_id=canopen-en page=121 id=p121-f1 kind=other -->
[圖] Position reached (functional overview)
Position window time (6068h)
Positioning window (6067h)
Window comparator
Timer
Target reached in statusword (6041h)
Position actual value (6064h)
Home offset (607Ch)
Position range (607Bh)
Software position limit (607Dh)
Limit function
Target position (607Ah)
<!-- /fig -->

#### 17.5.2 2. Position Control Function Related Objects

##### 17.5.2.1 Position control and monitoring objects

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 6063h | Position actual internal value (internal ActualPositionvalue) | Integer32(ro) | Position internal value | internal ActualPosition |
| 6064h | Position actual value (PositionActualvalue) | Integer32(ro) | EncoderRead ActualPosition | Use DefinitionPositionUnit<br>ActualPosition |
| 6065h | Following error window (and) | Unsigned32(rw) | Position Range | Use DefinitionPositionUnit<br>Position actual value Exceeded Position demand ± Thisvaluewillopen, TimeFollowing error time out (and) , Status word bit 13(following error)willbe Is1 |
| 6066h | Following error time out (and) | Unsigned16(rw) | and Time | Unit：ms<br>up |
| 6067h | Position window () | Unsigned32(rw) | To PositionRange | Use DefinitionPositionUnit<br>Position actual value At Target position ± ThisvalueRangeinternalwillopen, TimePosition window time (Time), status word bit 10(target reach) = 1 |
| 6068h | Position window time (Time) | Unsigned16(rw) | At internal Time | Unit：ms<br>up |

<!-- page 122 -->

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 60F4h | Following error actual value (Actualand value) | Integer32(ro) | Current and | Use DefinitionPositionUnit<br>Position demand value - Position actual value |
| 60FAh | Control effort (Control output) | Integer32(ro) | PositionControl outputvalue | Use DefinitionVelocityUnit<br>At ControlIn IsVelocity value |
| 60FCh | Position demand internal value (internal Position value) | Integer32(ro) | internal output | internal TargetPosition<br>PP mode output |

### 17.6 Home Mode (HM)

#### 17.6.1 1. Mode Overview

Homing Mode is a special operating mode used to establish the mechanical zero reference position. Its core functions include:

- Finding the mechanical origin: Locating via limit switches, home switches, or encoder Z-phase signals
- Establishing coordinate system: Setting the absolute position reference
- Multiple homing methods: Supports 37 standard methods (Method 1-37)
- Position correction: Adjusting the relationship between application zero and mechanical origin via Home offset

##### 17.6.1.1 Why is Homing Needed?

For incremental encoder systems:

- Position information is lost after power-off
- Coordinate system must be re-established through the homing procedure
- Ensures consistent position reference after each power-on

For absolute encoders (multi-turn):

- Theoretically, homing is not required
- However, it can still be used to verify the mechanical zero position

#### 17.6.2 2. Homing Method Classification

##### 17.6.2.1 Classification by signal source

| Type | Usedirection | Description |
|---|---|---|
| negativedirection openclose + Z | Method 1 | negativedirection openclose， openAfter Z |
| positivedirection openclose + Z | Method 2 | positivedirection openclose， openAfter Z |
| clickopenclose + Z | Method 3-14 | Use clickopenclose， notsamedirectiondirectionAnd |
| Onlyopenclose （None Z ） | Method 17-30 | Mapping 1-14 butnotUse Z |
| Only Z | Method 33-34 | connect Z ， positive/negativedirection |
| CurrentPosition | Method 37 | connectwillCurrentPosition Is click |


<!-- page 123 -->
#### 17.6.3 3. Controlword Bit Definitions (HM Mode)

| Bit |  | FunctionDescription |
|---|---|---|
| 4 | Homing operation start | 0：notStart<br>1：Start/ |
| 8 | Halt | 0： Or motion<br>1： halt option code StoppedAxis |

#### 17.6.4 4. Statusword Bit Definitions (HM Mode)

| bit 13 | bit 12 | bit 10 | StateDescription |
|---|---|---|---|
| 0 | 0 | 0 | PerformIn |
| 0 | 0 | 1 | beInbreakOr Start |
| 0 | 1 | 0 | alreadyComplete ，but To TargetPosition |
| 0 | 1 | 1 | SuccessComplete |
| 1 | 0 | 0 | Error ，Velocity ≠ 0 |
| 1 | 0 | 1 | Error ，Velocity = 0 |
| 1 | 1 | X | Reserved |

#### 17.6.5 5. Key Method Descriptions

##### 17.6.5.1 Method 1: Negative Limit Switch + Z Pulse

motion ：
1. if Negative Limit Switch = Off → left motion
2. Trigger Negative Limit Switch = On → right motion
3. Negative Limit Switch againtimesTrigger = Off, right theone Z Pulse → Is click
<!-- page 124 -->
<!-- fig doc_id=canopen-en page=124 id=p124-f1 kind=waveform -->
[圖] 17.6.5.1 Method 1: Negative Limit Switch + Z Pulse
1
Index pulse
On
Off
Negative Limit Switch
<!-- /fig -->

##### 17.6.5.2 Method 2: Positive Limit Switch + Z Pulse

motion ：
1. if Positive Limit Switch = Off → right motion
2. Trigger Positive Limit Switch = On → left motion
3. Positive Limit Switch againtimesTrigger = Off, left theone Z Pulse → Is click

<!-- fig doc_id=canopen-en page=124 id=p124-f2 kind=waveform -->
[圖] 17.6.5.2 Method 2: Positive Limit Switch + Z Pulse
2
Index pulse
Off
On
Positive Limit Switch
<!-- /fig -->
<!-- page 125 -->
##### 17.6.5.3 Method 3, 4：Positive Home Switch + Z Pulse

Method 3 motion ：
Start Position Case1：
1. if Home Switch = Off → right motion
2. TriggerHome Switch = On → left motion
3. Home SwitchagaintimesTrigger = Off, left theone Z Pulse → Is click

Start Position Case2：
1. if Home Switch = On → left motion
2. Home SwitchTrigger = Off, left theone Z Pulse → Is click

Method 4 motion ：
Start Position Case1：
1. if Home Switch = Off → right motion
2. Home SwitchTrigger = On, right theone Z Pulse → Is click

Start Position Case2：
1. if Home Switch = On → left motion
2. TriggerHome Switch = Off → right motion
3. Home SwitchagaintimesTrigger = On, right theone Z Pulse → Is click

<!-- fig doc_id=canopen-en page=125 id=p125-f1 kind=waveform -->
[圖] 17.6.5.3 Method 3, 4：Positive Home Switch + Z Pulse
Mode3: Start Position Case1
3
3
Mode3: Start Position Case2
Mode4: Start Position Case1
4
Mode4: Start Position Case2
4
Index pulse
Off
On
Home switch
<!-- /fig -->
<!-- page 126 -->
##### 17.6.5.4 Method 5, 6：Negative Home Switch + Z Pulse

Method 5 motion ：
Start Position Case1：
1. if Home Switch = On → right motion
2. Home SwitchTrigger = On, right theone Z Pulse → Is click

Start Position Case2：
1. if Home Switch = Off → left motion
2. TriggerHome Switch = On → right motion
3. Home SwitchagaintimesTrigger = Off, right theone Z Pulse → Is click

Method 6 motion ：
Start Position Case1：
1. if Home Switch = On → right motion
2. TriggerHome Switch = Off → left motion
3. Home SwitchagaintimesTrigger = On, left theone Z Pulse → Is click

Start Position Case2：
1. if Home Switch = Off → left motion
2. Home SwitchTrigger = On, left theone Z Pulse → Is click

<!-- fig doc_id=canopen-en page=126 id=p126-f1 kind=waveform -->
[圖] 17.6.5.4 Method 5, 6：Negative Home Switch + Z Pulse
Mode5: Start Position Case1
5
Mode5: Start Position Case2
5
Mode6: Start Position Case1
6
6
Mode6: Start Position Case2
Index pulse
On
Off
Home switch
<!-- /fig -->
<!-- page 127 -->
##### 17.6.5.5 Method 7-10: Home Switch + Positive limit switch + Z Pulse
Similar to the previous methods, the actions for Methods 7-10 are approximately as shown below:

<!-- fig doc_id=canopen-en page=127 id=p127-f1 kind=waveform -->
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
Similarly to the previous methods, the actions for Methods 11-14 are approximately as shown below:
<!-- page 128 -->
<!-- fig doc_id=canopen-en page=128 id=p128-f1 kind=waveform -->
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

##### 17.6.5.7 Method 17-30: Similar to Method 1-14, but without Z Pulse
Taking Method 19 as an example, the actions are approximately as shown below:
<!-- page 129 -->
<!-- fig doc_id=canopen-en page=129 id=p129-f1 kind=waveform -->
[圖] 17.6.5.7 Method 17-30: Similar to Method 1-14, but without Z Pulse
Mode19: Start Position Case1
19
19
Mode19: Start Position Case2
Home switch
Off
On
<!-- /fig -->

##### 17.6.5.8 Method 33-34: Using Z Pulse only
The actions are approximately as shown below:

Figure: Method 33-34

33

34

Index Pulse
<!-- page 130 -->
##### 17.6.5.9 Method 37: Current position as home

##### 17.6.5.10 Method 35: Based on compatibility requirements, currently uses the same implementation as Method 37.
click：
- not motion， connectSettingCurrentPositionIs click
- notRequiredAt Operation Enabled State
- CompleteAfter：Position actual value = Home offset
- use AbsoluteEncoderOr motion

#### 17.6.6 Homing Mode Related Object Table

##### 17.6.6.1 Core objects

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 6098h | Homing method (direction) | Integer8(rw) | SelectionUse direction | ValueRange：<br>0: direction<br>1~37: Standarddirection<br>itsother: Reserved |
| 607Ch | Home offset (click) | Integer32(rw) | clickAnd use click quantity | Use DefinitionPositionUnit<br>Complete ：<br>Position actual = Home offset<br>canuse |
| 6099h | Homing speeds (Velocity) | Array(Unsigned32)(rw) | VelocitySetting | Sub-index 01h: opencloseVelocity(fast）<br>Sub-index 02h: clickVelocity(slow）Use DefinitionVelocityUnit |
| 609Ah | Homing acceleration (Acceleration) | Unsigned32(rw) | Deceleration [待確認：row is Homing acceleration; PDF prints Deceleration] | Use DefinitionAccelerationUnit |

##### 17.6.6.2 Supported methods query

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 60E3h | Supported homing methods (Supported direction) | Array(Integer8)(ro) | outputDriveSupported thatHasdirection | Sub-index 00h: Quantity<br>Sub-index 01h~FEh: eachdirection |

##### 17.6.6.3 Digital input objects (for switch detection)

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 60FDh | Digital inputs (number input) | Unsigned32(ro) | ReadopencloseState | bit 0: negativedirection openclose<br>bit 1: positivedirection openclose<br>bit 2: clickopenclose |
<!-- page 131 -->
### 17.7 Profile velocity mode (PV)

#### 17.7.1 1. Mode Overview
Profile Velocity Mode (PV Mode) is a velocity control mode that allows motor speed control through a trajectory generator. This mode provides smooth acceleration/deceleration control with speed monitoring functionality.

#### 17.7.2 2. Main Functional Features

##### 17.7.2.1 1. Trajectory Generator
- Uses Target velocity as input
- Generates smooth velocity curves based on configured acceleration and deceleration parameters
- Supports different motion profile types

##### 17.7.2.2 2. Velocity Control Loop
- Can use position encoder differentiation or independent velocity sensor (currently not supported)
- Provides actual velocity feedback

##### 17.7.2.3 3. Monitoring Functions
- Velocity window monitoring: Sets the target reached bit when actual velocity is within the allowable range of the target velocity
- Velocity threshold monitoring: When velocity is below the set threshold, indicates the axis is at standstill

#### 17.7.3 3. PV Mode Application Scenarios
- Conveyor belt speed control
- Fan or pump speed control
- Speed control applications requiring smooth acceleration/deceleration
- Applications not requiring precise position control
<!-- page 132 -->
#### 17.7.4 4. Control Architecture

<!-- fig doc_id=canopen-en page=132 id=p132-f1 kind=other -->
[圖] 17.7.4 4. Control Architecture
Target velocity (60FFh)
Limit function
Velocity limit
Max profile velocity (607Fh)
Velocity demand value (606Bh)
Minimum comparator
Max motor speed (6080h)
Multiplier
Control effort
Trajectory Generator
Profile acceleration (6083h)
Profile deceleration (6084h)
Limit function
Quick stop deceleration (6085h)
Velocity controller
Max acceleration (60C5h)
Max deceleration (60C6h)
Motion profile type (6086h)(暫不支援)
Polarity (607Eh)(暫不支援)
Sensor selection code (606Ah)(暫不支援)
Position actual value (6064h)
Velocity [inc/s]
d/dt
Velocity sensor selection
Velocity sensor actual value (6069h)暫不支援
Polarity (607Eh)(暫不支援)
Velocity actual value (606Ch)
Multiplier
<!-- /fig -->

#### 17.7.5 5. Object Polarity (607Eh) Alternative
Object Polarity (607Eh) is currently not supported. If direction reversal is required, it can be achieved by configuring object M1: Motor CW Direction Definition
- Index = 3001h
- SubIndex = 05h
- 0 = Normal, 1 = Reversed
- Power cycle is required after configuration

#### 17.7.6 6. Controlword Bit Definitions (PV Mode)

| Bit |  | FunctionDescription |
|---|---|---|
| 8 | Halt | 0： Or motion<br>1： halt option code StoppedAxis |
<!-- page 133 -->
#### 17.7.7 7. Statusword Bit Definitions (PV Mode)

| Bit |  | FunctionDescription |
|---|---|---|
| 10 | Target reached | 0：Target To (Halt=0) OrAxispositiveAt (Halt=1)<br>1：Targetalready To (Halt=0) OrAxisVelocityIs0 (Halt=1) |
| 12 | Speed | 0：Velocitynotetc0<br>1：Velocityetc0 |
| 13 | Max slippage error | 0： Tomostlarge<br>1： Tomostlarge |

#### 17.7.8 8. PV Mode Related Object Table

##### 17.7.8.1 Core control objects

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 60FFh | Target velocity (TargetVelocity) | Integer32(rw) | SettingMotor TargetVelocityvalue | Use DefinitionVelocityUnit<br>Motor motiondirectiondirectionAndVelocity<br>EachCyclecanUpdated |
| 606Ch | Velocity actual value (VelocityActualvalue) | Integer32(ro) | ReadMotorCurrentActualVelocity | Use DefinitionVelocityUnit |
| 6083h | Profile acceleration (Acceleration) | Unsigned32(rw) | Setting Acceleration | Use DefinitionAccelerationUnit |
| 6084h | Profile deceleration (Deceleration) | Unsigned32(rw) | Setting Deceleration | Use DefinitionAccelerationUnit |
| 6085h | Quick stop deceleration (Deceleration) | Unsigned32(rw) | Use Deceleration | Use DefinitionAccelerationUnit<br>use EmergencyStopped<br>combine Quick stop option code Use |
| 606Bh | Velocity demand value (Velocity value) | Integer32(ro) | outputvalue | Use DefinitionVelocityUnit |
| 606Dh | Velocity window (Velocity) | Unsigned16(rw) | breakisnoTo TargetVelocity Range | Use DefinitionVelocityUnit<br>Velocity actual value At Target velocity ± Thisvalue Rangeinternalwillopen, TimeVelocity window time (Velocity Time), status word bit 10(target reach) = 1 |
| 606Eh | Velocity window time (Velocity Time) | Unsigned16(rw) | VelocityAt internal Time | Unit: ms<br>up |
| 606Fh | Velocity threshold (Velocity value) | Unsigned16(rw) | breakMotorisnostaticstop value | Use DefinitionVelocityUnit<br>Velocity actual value < Thisvalue willopen, TimeVelocity threshold time (Velocity valueTime), status word bit 12 = 1 |
| 6070h | Velocity threshold time (Velocity valueTime) | Unsigned16(rw) | Velocitylow value Time | Unit: ms<br>up |
<!-- page 134 -->

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 607Fh | Max profile velocity (mostlarge Velocity) | Unsigned32(rw) | Limitmostlarge Velocity | Use DefinitionVelocityUnit |
| 6080h | Max motor speed (MotormostlargeVelocity) | Unsigned32(rw) | Motor Velocity | Use DefinitionUnit<br>to Motor |

### 17.8 Cyclic synchronous velocity mode (CSV)

#### 17.8.1 1. Mode Overview
Cyclic Synchronous Velocity Mode (CSV Mode) is a real-time velocity control mode. In this mode, the trajectory generator resides on the controller side rather than inside the drive. The controller continuously sends target velocities to the drive at synchronous intervals, and the drive executes velocity and torque control. This mode enables position loop closed-loop control through the communication system.
Main differences from PV Mode:
- CSV: Controller directly provides velocity; drive does not perform trajectory planning
- PV: Drive has an internal trajectory generator that automatically plans velocity curves based on acceleration/deceleration parameters

#### 17.8.2 2. Main Functional Features

##### 17.8.2.1 1. Real-time Velocity Control
- Controller sends Target velocity every cycle
- No internal trajectory generator; directly uses the given velocity value
- Suitable for applications requiring external synchronization or complex motion planning

##### 17.8.2.2 2. Feedforward Compensation
- Optional Velocity offset: Allows velocity commands from two sources to be superimposed
- Optional Torque offset: Provides torque feedforward compensation

##### 17.8.2.3 3. Position Feedback
- Provides Position actual value to the controller
- Allows the controller to close the position loop

##### 17.8.2.4 4. Time Synchronization
- Uses Interpolation time period to define the update cycle
- Supports inter-cycle interpolation

#### 17.8.3 3. CSV Mode Application Scenarios
- Multi-axis synchronous motion control
- Master controller unified trajectory planning
- Electronic cam, electronic gear applications
- Applications requiring precise time synchronization
- When the host controller has powerful computing capability

<!-- page 135 -->

#### 17.8.4 4. Control Architecture

<!-- fig doc_id=canopen-en page=135 id=p135-f1 kind=other -->
[圖] 17.8.4 4. Control Architecture
Torque offset (60B2h)
Velocity offset (60B1h)
Target velocity (60FFh)
Velocity control
Torque control
M
S
Torque actual value (6077h)
Velocity actual value (606Ch)
Position actual value (6064h)
<!-- /fig -->

<!-- page 136 -->

<!-- fig doc_id=canopen-en page=136 id=p136-f1 kind=other -->
[圖] 17.8.4 4. Control Architecture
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

#### 17.8.5 5. Object Polarity (607Eh) Alternative

Object Polarity (607Eh) is currently not supported. If direction reversal is required, it can be achieved by configuring object M1: Motor CW Direction Definition

- Index = 3001h
- SubIndex = 05h
- 0 = Normal, 1 = Reversed
- Power cycle is required after configuration

#### 17.8.6 6. Controlword Bit Definitions (CSV Mode)

| Bit |  | FunctionDescription |
|---|---|---|
| 8 | Halt | 0： Or motion<br>1： halt option code StoppedAxis |

<!-- page 137 -->

#### 17.8.7 7. Statusword Bit Definitions (CSV Mode)

| Bit |  | FunctionDescription |
|---|---|---|
| 10 | Reserved | Reserved (CSV Mode notUse) |
| 12 | Drive follows command value | 0：Drivenotand Commandvalue<br>Target velocity be<br>1：Driveand Commandvalue<br>Target velocity use VelocityControl input |
| 13 | Reserved | Reserved (CSV Mode notUse) |

#### 17.8.8 8. CSV Mode Core Object Table

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 60FFh | Target velocity (TargetVelocity) | Integer32(rw) | Control TargetVelocityvalue | Use DefinitionVelocityUnit<br>EachSynchronousCycleUpdated<br>connect IsVelocityControl input |
| 606Ch | Velocity actual value (VelocityActualvalue) | Integer32(ro) | CurrentActualVelocity | Use DefinitionVelocityUnit |
| 60B1h | Velocity offset (Velocity) | Integer32(rw) | ToTargetVelocity quantity | Use DefinitionVelocityUnit<br>to VelocityControl<br>most Velocity = Target velocity + Velocity offset |
| 60B2h | Torque offset (Torque) | Integer16(rw) | TorqueBefore value | thousanddivide Torque<br>use motion<br>ToTorqueControl output |
| 6064h | Position actual value (PositionActualvalue) | Integer32(ro) | CurrentPosition | Use DefinitionPositionUnit |
| 6077h | Torque actual value (TorqueActualvalue) | Integer16(ro) | CurrentTorque | thousanddivide Torque |
| 60C2h | Interpolation time period (valueTimeCycle) | Record | DefinitionSynchronousCycleTime | Sub-index 01: Cyclevalue<br>Sub-index 02: Time number<br>use Cycle value |
| 6080h | Max motor speed (MotormostlargeVelocity) | Unsigned32(rw) | LimitMotormosthighSpeed | Use DefinitionUnit<br>to Motor |
| 6085h | Quick stop deceleration (Deceleration) | Unsigned32(rw) | Deceleration | Use DefinitionAccelerationUnit<br>combine Quick stop Function |
| 6072h | Max torque (mostlargeTorque) | Unsigned16(rw) | mostlarge Torque | thousanddivide Torque<br>TorqueLimit |

<!-- page 138 -->

#### 17.8.9 9. Important Notes

1. CSV Mode has no internal trajectory planning: All acceleration/deceleration planning is handled by the controller
2. High real-time requirements: Target velocity must be updated punctually every cycle
3. Bit 12 is important: Confirms whether the drive accepts and uses the target velocity
4. Communication latency impact: Network delay directly affects control performance

### 17.9 Profile torque mode (PT)

#### 17.9.1 1. Overview

Profile Torque Mode (PT Mode) is a torque control mode that allows the host controller to set a target torque. The drive controls the motor output torque through its built-in trajectory generator. This mode is suitable for applications requiring precise force control, such as tension control and pressure control.

#### 17.9.2 2. Core Concepts

17.9.2.1 Torque Control Characteristics

- Direct force control: Controls motor output torque rather than position or velocity
- Trajectory generator: Smooth torque transition curves
- Torque limiting: Protects mechanical and motor safety

#### 17.9.3 3. PT Mode Application Scenarios

- Tension control: Winding machines, textile machinery
- Pressure control: Press machines, fixtures
- Test equipment: Torque testing, load simulation
- Mixing applications: Constant mixing force required
- Braking systems: Controllable braking force

#### 17.9.4 4. Precautions

1. Prevent runaway: Under pure torque control, continuous acceleration occurs without external resistance
2. Calibration importance: Ensure rated torque/current settings are correct
3. Response time: Torque slope affects system response speed
4. Linearity: Actual torque output may be affected by motor characteristics

PT Mode is suitable for applications requiring precise force control without position accuracy requirements. Safety protection measures must be considered during use.

<!-- page 139 -->

#### 17.9.5 5. Control Architecture

<!-- fig doc_id=canopen-en page=139 id=p139-f1 kind=other -->
[圖] 17.9.5 5. Control Architecture
Target torque (6071h)
Target slope (6087h)
Torque profile type (6088h)
Controlword (6040h)
Max torque (6072h)
Trajectory generator
Torque demand (6074h)
Max current (6073h)
Motor rated torque (6076h)
Motor rated current (6075h)
Torque control and power stage
Motor
Torque actual value (6077h)
Current actual value (6078h)
DC link voltage (6079h)
<!-- /fig -->

#### 17.9.6 6. Controlword Bit Definitions (PT Mode)

| Bit |  | FunctionDescription |
|---|---|---|
| 8 | Halt | 0： Or motion<br>1： halt option code StoppedAxis |

#### 17.9.7 7. Statusword Bit Definitions (PT Mode)

| Bit |  | FunctionDescription |
|---|---|---|
| 10 | Target reached | 0：TargetTorque To (Halt=0) OrAxispositiveAt (Halt=1)<br>1：TargetTorquealready To (Halt=0) OrAxisVelocityIs0 (Halt=1) |

#### 17.9.8 7. PT Mode Core Object Table

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 6071h | Target torque | Unsigned16(rw) | TargetTorquevalue | thousanddivide Current |
| 6077h | Torque actual value | Integer16(ro) | TorqueActualvalue | thousanddivide Current |

<!-- page 140 -->

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 6087h | Torque slope | Unsigned32(rw) | Torque | thousanddivide Current/ |
| 6072h | Max torque | Unsigned16(rw) | mostlarge Torque | thousanddivide Current |
| 6073h | Max current | Unsigned16(rw) | mostlarge Current | thousanddivide Current |
| 6074h | Torque demand | Integer16(ro) | outputvalue | thousanddivide Current |
| 6075h | Motor rated current | Unsigned32(rw) | Motor Current | mA |
| 6078h | Current actual value | Integer16(ro) | CurrentActualvalue | thousanddivide Current |
| 6079h | DC link circuit voltage | Unsigned32(ro) | DC BusVoltage | mV |
| 60E0h | Positive torque limit | Unsigned16(rw) | positivedirectionTorqueLimit | thousanddivide Current |
| 60E1h | Negative torque limit | Unsigned16(rw) | negativedirectionTorqueLimit | thousanddivide Current |

#### 17.9.9 8. Torque Value Representation

Torque values are expressed in permille (‰), relative to rated torque:

- 1000 = 100% rated torque
- 500 = 50% rated torque
- -1000 = -100% rated torque (reverse direction)

### 17.10 Cyclic synchronous torque mode (CST)

#### 17.10.1 1. Mode Overview

Cyclic Synchronous Torque Mode (CST Mode) is a real-time torque control mode. In this mode, the trajectory generator resides on the controller side. The controller continuously sends target torque to the drive at synchronous intervals, and the drive directly executes torque control. This mode enables velocity loop and position loop closed-loop control through the communication system.

Main differences from other torque modes:

- CST Mode: Controller directly provides torque; drive does not perform trajectory planning; suitable for high-frequency control
- Torque Profile Mode: Drive has an internal trajectory generator that automatically plans torque curves based on torque slope parameters

#### 17.10.2 2. Main Functional Features

17.10.2.1 1. Real-time Torque Control

- Controller sends Target torque every cycle
- No internal trajectory generator; directly uses the given torque value
- The lowest-level control mode with the fastest response

17.10.2.2 2. Feedforward Compensation

- Optional Torque offset: Allows torque commands from two sources to be superimposed
- Final torque = Target torque + Torque offset

17.10.2.3 3. Complete Sensor Feedback

- Position actual value: Position feedback
- Velocity actual value: Velocity feedback

<!-- page 141 -->

- Torque actual value: Torque feedback
- Allows the controller to close velocity and position loops

17.10.2.4 4. Time Synchronization

- Uses Interpolation time period to define the update cycle
- Supports inter-cycle interpolation

17.10.2.5 5. Torque Limiting Function

- Optional velocity limiting function
- Optional acceleration limiting function
- Prevents excessive speed during runaway conditions

#### 17.10.3 3. CST Mode Application Scenarios

- Force control applications (assembly, grinding, polishing)
- Tension control (winding, unwinding)
- Gravity compensation
- Applications requiring precise force control
- Host controller implements complete position/velocity/torque triple-loop control

<!-- page 142 -->

#### 17.10.4 4. Control Architecture

<!-- fig doc_id=canopen-en page=142 id=p142-f1 kind=other -->
[圖] 17.10.4 4. Control Architecture
Max torque (6072h)
Positive torque limit value (60E0h)
High velocity limit value (60C9h)
Low velocity limit valuea(60C8h)
Max motor speed (6080h)
Max acceleration (60C5h)
Torque slope (60B7h)
Torque offset (60B2h)
Target torque (6071h)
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

#### 17.10.5 5. Controlword Bit Definitions (CST Mode)

| Bit |  | Description |
|---|---|---|
| 8 | Halt | 0： Or motion<br>1： halt option code StoppedAxis |

#### 17.10.6 6. Statusword Bit Definitions (CST Mode)

| Bit |  | Description |
|---|---|---|
| 10 | Reserved | Reserved (CST Mode notUse) |
| 12 | Drive follows command value | 0：Drivenotand Commandvalue |

<!-- page 143 -->

| Bit |  | Description |
|---|---|---|
| 12 | Drive follows command value | Target torque be<br>1：Driveand Commandvalue<br>Target torque use TorqueControl input |
| 13 | Reserved | Reserved (CST Mode notUse) |

#### 17.10.7 7. CST Mode Core Object Table

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 6071h | Target torque (TargetTorque) | Integer16(rw) | Control TargetTorquevalue | thousanddivide Current<br>EachSynchronousCycleUpdated |
| 6077h | Torque actual value (TorqueActualvalue) | Integer16(ro) | CurrentActualTorque | thousanddivide Current |
| 60B2h | Torque offset (Torque) | Integer16(rw) | ToTargetTorque quantity | thousanddivide Current<br>to TorqueControl<br>most Torque = Target torque + Torque offset |
| 606Ch | Velocity actual value (VelocityActualvalue) | Integer32(ro) | CurrentVelocity | Use DefinitionVelocityUnit |
| 60C2h | Interpolation time period (valueTimeCycle) | Record | DefinitionSynchronousCycleTime | Sub-index 01: Cyclevalue<br>Sub-index 02: Time number<br>use Cycle value |
| 6072h | Max torque (mostlargeTorque) | Unsigned16(rw) | mostlarge Torque | thousanddivide Current |
| 60E0h | Positive torque limit value (positivedirectionTorqueLimit) | Unsigned16(rw) | positivedirectionmostlargeTorque | thousanddivide Current |
| 60E1h | Negative torque limit value (negativedirectionTorqueLimit) | Unsigned16(rw) | negativedirectionmostlargeTorque | thousanddivide Current |
| 6080h | Max motor speed (MotormostlargeVelocity) | Unsigned32(rw) | LimitMotormosthighSpeed | Use DefinitionUnit |
| 6075h | Motor rated current (Motor Current) | Unsigned32(rw) | Motor Current | mA |
| 6078h | Current actual value (CurrentActualvalue) | Integer16(ro) | ActualCurrentvalue | thousanddivide Current |
| 6079h | DC link circuit voltage (Voltage) | Unsigned32(ro) | DC BusVoltage | mV |
| 60CAh | Torque limitation option code (TorqueLimitselect) | Integer8(rw) | LimitBehaviorSetting | 0: NoneLimit (Mode)<br>1: Torque<br>2: At ±outputRangeinternal<br>3: Limit |

<!-- page 144 -->

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 60CAh | Torque limitation option code (TorqueLimitselect) |  |  | 4: allRangeLimit |

When Torque limitation option code is non-zero, the following objects are also used:

| Object | Description | Data Type | FunctionDescription | needImportant Notes |
|---|---|---|---|---|
| 60C8h | Low velocity limit value (low Limitvalue) | Integer32(rw) | Velocitybelow value | Use DefinitionVelocityUnit |
| 60C9h | High velocity limit value (high Limitvalue) | Integer32(rw) | Velocityup value | Use DefinitionVelocityUnit |
| 60CBh | Acceleration actual value (AccelerationActualvalue) | Integer32(ro) | ActualAccelerationvalue | Use DefinitionAccelerationUnit |
| 60CCh | Torque limitation status (TorqueLimitState) | Unsigned8(ro) | LimitFunctionState | Bit 0: Torque demand = Ramp input<br>Bit 1: high LimitStart<br>Bit 2: low LimitStart<br>Bit 3: AccelerationLimitStart<br>Bit 4: DecelerationLimitStart |
| 60C5h | Max acceleration (mostlargeAcceleration) | Unsigned32(rw) | Accelerationup | Use DefinitionAccelerationUnit |
| 60C6h | Max deceleration (mostlargeDeceleration) | Unsigned32(rw) | Decelerationup | Use DefinitionAccelerationUnit |
| 6087h | Torque slope (Torque) | Unsigned32(rw) | Torque | thousanddivide Current/ |

Torque Limitation Option Code (60CAh) Detailed Description

| value | LimitBehavior |
|---|---|
| 0 | NoneVelocityOrAccelerationLimit (Standard CST Mode) |
| 1 | TorqueOnly (directionLimit) |
| 2 | TorquecanAt -output ~ +output Rangeinternal |
| 3 | outputpositivenegativevalue LimitRange:<br>- =0: Torque=0<br>- >0: can + Or -Negative limit<br>- <0: can - Or +Positive limit |
| 4 | allRangeLimit: +Positive limit ~ -Negative limit |

#### 17.10.8 8. Important Notes

1. CST is the lowest-level control: All velocity/position control is handled by the host; drive only executes torque control
2. Torque unit: All torque values are expressed in permille of rated torque
3. Safety considerations:
   - Pure torque control may cause speed runaway
   - Appropriate Max torque and velocity limits must be configured
4. Application examples:
   - Tension control: Constant tension but allowing velocity variation

<!-- page 145 -->

   - Force control: Applying pressure during assembly
   - Gravity compensation: Calculating required support torque based on position
5. Bit 12 is important: Confirms whether the drive accepts and uses the target torque
6. Communication latency impact: Network delay directly affects control performance; high real-time capability is required

### 17.11 TwinCAT3 Connection with Beckhoff EK1100 + EL6751 and Drive

- Confirm Parameter Settings
  - Parameter 01-11: M1 Control Mode = 5 (CIA402_CAN)
    - Indexv= 0x3001 ( 0x3000 + 01 )
    - SubIndex = 0x0B ( 11 )
    - Default value = 5
  - Parameter 09-32: RS485/CAN Selection = 1 (CAN)
    - Index = 0x3009( 0x3000 + 09 )
    - SubIndex = 0x20 ( 32 )
    - Default value = 1
  - Parameter 09-22: CAN Baud-Rate = 4 (1000K)
    - Index = 0x3009( 0x3000 + 09 )
    - SubIndex = 0x16 ( 22 )
    - Default value = 4
  - Power cycle is required after parameter configuration
  - Each parameter has approximately 100,000 write cycles. Exceeding the write limit may damage the drive. Please use with caution.
  - Each parameter has approximately 100,000 write cycles. Exceeding the write limit may damage the drive. Please use with caution.
  - Each parameter has approximately 100,000 write cycles. Exceeding the write limit may damage the drive. Please use with caution.
- Set Node ID
  - Parameter 09-19: RS485/CAN ID
    - Index = 0x3009( 0x3000 + 09 )
    - SubIndex = 0x13 ( 19 )
    - Default value = 1
  - Power cycle is required after parameter configuration
  - Each parameter has approximately 100,000 write cycles. Exceeding the write limit may damage the drive. Please use with caution.
  - Each parameter has approximately 100,000 write cycles. Exceeding the write limit may damage the drive. Please use with caution.
  - Each parameter has approximately 100,000 write cycles. Exceeding the write limit may damage the drive. Please use with caution.
- Create New TwinCAT3 Project
- Scan
  - After finding the device, set BaudRate = 1000K (1M)
  - Activate Free Run

<!-- page 146 -->

<!-- fig doc_id=canopen-en page=146 id=p146-f1 kind=other -->
[圖] 17.11 TwinCAT3 Connection with Beckhoff EK1100 + EL6751 and Drive
Solution Explorer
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
Build 4024.65 (Loaded)
EK1100_OMS1_Demo
<Local>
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
Box 1 (01-OMS1C-N010RE )
Mappings
TcXaeShell
Activate Free Run
是(Y)
否(N)
Output
Show output from: TwinCAT
Properties
Solution Explorer
Team Explorer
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

- Right-click on Box1 → Load PDOs from EDS file...

<!-- page 147 -->

<!-- fig doc_id=canopen-en page=147 id=p147-f1 kind=other -->
[圖] Right-click on Box1 → Load PDOs from EDS file...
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
Back
Build 4024.65 (Loaded)
ocal>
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
Box 1 (01-OMS1C-N010RE
Inputs
Outputs
TxPDO 1
TxPDO 2
TxPDO 3
Insert TxPDO
Insert RxPDO
Load PDOs from EDS file...
Add New Item...
Add Existing Item...
Insert New Item...
Insert Existing Item...
Remove
Del
Rename
Save Box 1 (01-OMS1C-N010RE ) As...
Copy
Ctrl+C
Cut
Ctrl+X
Paste
Ctrl+V
Paste with Links
Independent Project File
Disable
Output
Show output from: TwinCAT
<!-- /fig -->

- Select and open the file
<!-- page 148 -->

<!-- fig doc_id=canopen-en page=148 id=p148-f1 kind=other -->
[圖] Select and open the file
開啟舊檔
電腦
本機磁碟 (D:)
EtherCAT
搜尋 EtherCAT
組合管理
新增資料夾
名稱
修改日期
類型
OMS1MD1_V0100_20251104_R10.eds
2025/11/4 下午 0...
EDS 檔案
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
網路
檔案名稱(N):
OMS1MD1_V0100_20251104_R10.e
CANopen EDS File (*.eds)
開啟舊檔(O)
取消
EK1100_OMS1_Demo - TcXaeShell [待確認：faint taskbar text partly hidden by dialog]
TcXaeShell
Old PDOs will be deleted
是(Y)
否(N)
<!-- /fig -->

- Right-click on MOTION → Add New Item...
  - Select NC/PTP NCI Configuration
<!-- page 149 -->

<!-- fig doc_id=canopen-en page=149 id=p149-f1 kind=other -->
[圖] Right-click on MOTION → Add New Item...
Search Solution Explorer (Ctrl+;)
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
Add New Item...
Ins
Add Existing Item...
Shift+Alt+A
Rename
Paste
Ctrl+V
Paste with Links
Hide MOTION Configuration
Insert Motion Configuration
Type:
NC/PTP NCI Configuration
Configuration [待確認：second Type item partly hidden by red box; only the end of the label is visible]
Ok
Cancel
Name:
NC-Task 1
<!-- /fig -->

- Right-click on Axes → Add New Item...
  - Select Continuous Axis
<!-- page 150 -->

<!-- fig doc_id=canopen-en page=150 id=p150-f1 kind=other -->
[圖] Right-click on Axes → Add New Item...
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
Image
Image-Info
Add New Item...
Ins
Add Existing Item...
Shift+Alt+A
Rename
Add New Folder...
Paste
Ctrl+V
Paste with Links
Disable
Insert NC Axis
Name:
Axis 1
Multiple:
1
OK
Type:
Continuous Axis
Cancel
Parameter:
(default)
Comment:
<!-- /fig -->

- Set Axis Type = CANOpen DS402/Profile MDP 742 (e.g. EtherCAT CoE Drive)
<!-- page 151 -->

<!-- fig doc_id=canopen-en page=151 id=p151-f1 kind=other -->
[圖] Set Axis Type = CANOpen DS402/Profile MDP 742 (e.g. EtherCAT CoE Drive)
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

- Create link for Position Actual Value
  - Axes → Axis 1 → Enc → Inputs → In → nData1, right-click → Change Link...
  - Select Position Actual Value and click OK
<!-- page 152 -->

<!-- fig doc_id=canopen-en page=152 id=p152-f1 kind=other -->
[圖] Axes → Axis 1 → Enc → Inputs → In → nData1, right-click → Change Link...
Image
Tables
Objects
Axes
Axis 1
Enc
Inputs
In
nData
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
UINTAR
Group:
Inputs
Address:
128 (0x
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
<!-- page 153 -->

<!-- fig doc_id=canopen-en page=153 id=p153-f1 kind=other -->
[圖] 17.11 TwinCAT3 Connection with Beckhoff EK1100 + EL6751 and Drive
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
Box 1 (01-OMS1C-N010RE )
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
/
Hand over
/
Take over
Cancel
OK
<!-- /fig -->

- Create link for Statusword
  - Axes → Axis 1 → Drive → Inputs → In → nState1 and nState2 (hold Shift to select both), right-click → Change Multi Link...
  - Select Statusword and click OK
<!-- page 154 -->

<!-- fig doc_id=canopen-en page=154 id=p154-f1 kind=other -->
[圖] Axes → Axis 1 → Drive → Inputs → In → nState1 and nState2 (hold Shift to select both), right-click → Change Multi Link...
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
nState5
Copy
Ctrl+C
Cut
Ctrl+X
Paste with Links
Change Multi Link...
Clear Link(s)
<!-- /fig -->
<!-- page 155 -->

<!-- fig doc_id=canopen-en page=155 id=p155-f1 kind=other -->
[圖] 17.11 TwinCAT3 Connection with Beckhoff EK1100 + EL6751 and Drive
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
Box 1 (01-OMS1C-N010RE )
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
/
Hand over
/
Take over
Cancel
OK
<!-- /fig -->

- Create link for Target Position
  - Axes → Axis 1 → Drive → Outputs → Out → nDataOut1, right-click → Change Link...
  - Select Target Position and click OK
<!-- page 156 -->

<!-- fig doc_id=canopen-en page=156 id=p156-f1 kind=other -->
[圖] Axes → Axis 1 → Drive → Outputs → Out → nDataOut1, right-click → Change Link...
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
nDat
nDat
nCtrl
nCtrl
nCtrl
nCtrl
nDat
nDat
Type:
UIN [待確認：value cut at top edge]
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
<!-- page 157 -->

<!-- fig doc_id=canopen-en page=157 id=p157-f1 kind=other -->
[圖] 17.11 TwinCAT3 Connection with Beckhoff EK1100 + EL6751 and Drive
Attach Variable nDataOut1 (Output)
Search:
I/O
Devices
Device 1 (EL6751)
Box 1 (01-OMS1C-N010RE )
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
/
Hand over
/
Take over
Cancel
OK
<!-- /fig -->

- Create link for Target Velocity
  - Axes → Axis 1 → Drive → Outputs → Out → nDataOut2, right-click → Change Link...
  - Select Target Velocity and click OK
<!-- page 158 -->

<!-- fig doc_id=canopen-en page=158 id=p158-f1 kind=other -->
[圖] Axes → Axis 1 → Drive → Outputs → Out → nDataOut2, right-click → Change Link...
earch Solution Explorer (Ctrl+;)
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
nDa
nDataOut2
nCtrl1
nCtrl2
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
Variable
Flags
Online
ataOu
NTAB
utputs
) (0x
t: 50
Full Name:
TINC^N
<!-- /fig -->

<!-- page 159 -->
<!-- fig doc_id=canopen-en page=159 id=p159-f1 kind=other -->
[圖] 17.11 TwinCAT3 Connection with Beckhoff EK1100 + EL6751 and Drive
Attach Variable nDataOut2 (Output)
Search:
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
/
Hand over
/
Take over
Cancel
OK
<!-- /fig -->

- Create link for Controlword
- Axes → Axis 1 → Drive → Outputs → Out → nCtrl1 and nCtrl2 (hold Shift to select both), right-click → Change Multi Link...
- Select Controlword and click OK
<!-- page 160 -->
<!-- fig doc_id=canopen-en page=160 id=p160-f1 kind=other -->
[圖] Axes → Axis 1 → Drive → Outputs → Out → nCtrl1 and nCtrl2 (hold Shift to select both), right-click → Change Multi Link...
Objects [待確認：cut off at the top edge of the screenshot]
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
nCtrl2 [待確認：partly covered by the context menu]
nCtr [待確認：cut off by the context menu]
nCtr [待確認：cut off by the context menu]
nDa [待確認：cut off by the context menu]
nDa [待確認：cut off by the context menu]
nDa [待確認：cut off by the context menu]
nDa [待確認：cut off by the context menu]
Copy
Ctrl+C
Cut
Ctrl+X
Paste with Links
Change Multi Link...
Clear Link(s)
<!-- /fig -->
<!-- page 161 -->
<!-- fig doc_id=canopen-en page=161 id=p161-f1 kind=other -->
[圖] 17.11 TwinCAT3 Connection with Beckhoff EK1100 + EL6751 and Drive
Attach Variable 2.0 Byte(s) (Output)
Search:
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
/
Hand over
/
Take over
Cancel
OK
<!-- /fig -->

- Set OP Mode to 8 (CSP) during connection
- Box1 → SDOs, click Append...
- Set Index = 0x6060, Subindex = 0, Length = 1, Value = 8, click OK
- Set Index = 0x1600, Subindex = 0, Length = 1, Value = 0, click OK
- Set Index = 0x1600, Subindex = 2, Length = 4, Value = 8, click OK
- Set Index = 0x1600, Subindex = 0, Length = 1, Value = 3, click OK
<!-- page 162 -->
<!-- fig doc_id=canopen-en page=162 id=p162-f1 kind=other -->
[圖] Box1 → SDOs, click Append...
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
[待確認：row cut off at the bottom edge of the screenshot]
EK1100_OMS1_Demo
General CAN Node SDOs ADS Diag Online

| Obj. idx | Sub. idx | Length | Value (dec) | Value (hex) |
|---|---|---|---|---|
| <0x1800> | 1 | 4 | 385 | 0x181 |
| <0x1800> | 2 | 1 | 254 | 0xFE |
| <0x1801> | 1 | 4 | 641 | 0x281 |
| <0x1801> | 2 | 1 | 254 | 0xFE |
| <0x1802> | 1 | 4 | 897 | 0x381 |
| <0x1802> | 2 | 1 | 254 | 0xFE |
| <0x1803> | 1 | 4 | 1153 | 0x481 |
| <0x1803> | 2 | 1 | 254 | 0xFE |
| <0x1400> | 1 | 4 | 513 | 0x201 |
| <0x1400> | 2 | 1 | 254 | 0xFE |
| <0x1401> | 1 | 4 | 769 | 0x301 [待確認：row cut off at the bottom edge of the table] |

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
Index (hex): 0x6060
Subindex (dec): 0
Length (dec): 1
Value (dec): 8
(hex): 0x8
OK
Cancel
Build 4024.65 (Loaded)
EK1100_OMS1x2_Dem [待確認：cut off at the combobox edge]
<Local>
olution Explorer
earch Solution Explorer (Ctrl+;)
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
TxPDO 4 [待確認：cut off at the bottom edge of the screenshot]
EK1100_OMS1x2_Demo
General CAN Node SDOs ADS Diag Online

| Obj. idx | Sub. idx | Length | Value (dec) | Value (hex) |
|---|---|---|---|---|
| <0x1401> | 1 | 4 | 769 | 0x301 |
| <0x1401> | 2 | 1 | 254 | 0xFE |
| <0x1402> | 1 | 4 | 1025 | 0x401 |
| <0x1402> | 2 | 1 | 254 | 0xFE |
| <0x1403> | 1 | 4 | 1281 | 0x501 |
| <0x1403> | 2 | 1 | 254 | 0xFE [待確認：row edge covered by the red frame] |
| 0x6060 | 0 | 1 | 8 | 0x8 |
| 0x1600 | 0 | 1 | 0 | 0x0 |
| 0x1600 | 2 | 4 | 8 | 0x8 |
| 0x1600 | 0 | 1 | 3 | 0x3 |

Restart Node when no TxPDOs are received for 10s after Start Node
max. SDOs in Send Queue: 5
max. Boot-Up Timeout (s): 0
max. SDO Timeout (ms): 2000
Append...
Insert...
Delete...
Edit...
<!-- /fig -->
<!-- page 163 -->
- Set Encoder Parameters
- Scaling Factor Numerator = 0.00005

<!-- fig doc_id=canopen-en page=163 id=p163-f1 kind=other -->
[圖] Scaling Factor Numerator = 0.00005
ution Explorer
rch Solution Explorer (Ctrl+;)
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
Out [待確認：cut off at the bottom edge of the screenshot]
EK1100_OMS1_Demo
General NC-Encoder Parameter Time Compensation Online

| Parameter | Offline Value |
|---|---|
| Encoder Evaluation: |  |
| Invert Encoder Counting Direction | FALSE |
| Scaling Factor Numerator | 0.00005 |
| Scaling Factor Denominator defau [待確認：cut off by the value column] | 1.0 |
| Position Bias | 0.0 |
| Modulo Factor (e.g. 360.0°) | 360.0 |
| Tolerance Window for Modulo ... | 0.0 |
| Encoder Mask (maximum encoder ... | 0x00FFFFFF |
| Noise level of simulation encoder | 0.0 |
| Limit Switches: |  |
| Soft Position Limit Minimum Monit... | FALSE |
| Minimum Position [待確認：cut off at the bottom edge of the screenshot] | 0.0 |

Download
Upload
Expand All
Collapse All
Select All
Output [待確認：cut off at the bottom edge of the screenshot]
<!-- /fig -->

- Set Axis Parameters
- Reference Velocity = 25
- Maximum Velocity = 30
- Maximum Accerleration = 250
- Maximum Deceleration = 250
- Default Accerleration = 25
- Default Deceleration = 25
- Default Jerk = 250 (may not need to be configured)
- Manual Velocity (Fast) = 25
- Manual Velocity (Slow) = 10
<!-- page 164 -->
<!-- fig doc_id=canopen-en page=164 id=p164-f1 kind=other -->
[圖] Set Axis Parameters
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
nCtrl3 [待確認：cut off at the bottom edge of the screenshot]
General Settings Parameter Dynamics Online Functions Coupling Compensation

| Parameter | Offline Value | Online Value |
|---|---|---|
| Maximum Dynamics: |  |  |
| Reference Velocity | 25.0 |  |
| Maximum Velocity | 30.0 |  |
| Maximum Acceleration | 250.0 |  |
| Maximum Deceleration | 250.0 |  |
| Default Dynamics: |  |  |
| Default Acceleration | 25.0 |  |
| Default Deceleration | 25.0 |  |
| Default Jerk | 250.0 |  |
| Manual Motion and Homing: [待確認：partly covered by the red frame] |  |  |
| Homing Velocity (towards plc cam) [待確認：partly covered by the red frame] | 30.0 |  |
| Homing Velocity (off plc cam) [待確認：partly covered by the red frame] | 30.0 |  |
| Manual Velocity (Fast) | 25.0 |  |
| Manual Velocity (Slow) | 10.0 |  |
| Jog Increment (Forward) | 5.0 |  |

Download
Upload
Expand All
Collapse All
Select All
<!-- /fig -->

#### 17.11.1 Test Operation

- Acticate Configuration

<!-- fig doc_id=canopen-en page=164 id=p164-f2 kind=other -->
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
Outputs [待確認：cut off at the bottom edge of the screenshot]
EK1100_OMS1_Demo
General Settings Parameter Dynamics Online Functions Coupling Co [待確認：cut off at the right edge of the screenshot]

| Parameter | Offline Value |
|---|---|
| Maximum Dynamics: |  |
| Reference Velocity | 25.0 |
| Maximum Velocity | 30.0 |
| Maximum Acceleration | 250.0 |
| Maximum Deceleration | 250.0 |
| Default Dynamics: |  |
| Default Acceleration | 25.0 |
| Default Deceleration | 25.0 |
| Default Jerk | 250.0 |
| Manual Motion and Homing: [待確認：cut off at the bottom edge of the screenshot] |  |
<!-- /fig -->
<!-- page 165 -->
<!-- fig doc_id=canopen-en page=165 id=p165-f1 kind=other -->
[圖] Acticate Configuration
Activate Configuration
Project: EK1100_OMS1_Demo
Target: <Local>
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
ERR 0x1024
LOC
always check on activate
Continue
Cancel
TcXaeShell
Restart TwinCAT System in Run Mode
確定
取消
<!-- /fig -->

- In Axis 1 → Online, click Set → select All
- Then use F1-F4 for operation testing
<!-- page 166 -->
<!-- fig doc_id=canopen-en page=166 id=p166-f1 kind=other -->
[圖] In Axis 1 → Online, click Set → select All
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
nCtrl4 [待確認：cut off at the bottom edge of the screenshot]
EK1100_OMS1_Demo
General Settings Parameter Dynamics Online Functions Coupling Compensation
0.0000
Setpoint Position: [mm] 0.0000
Lag Distance (min/max): [mm] 0.0000 (0.000, 0.000)
Actual Velocity: [mm/s] 0.0000
Setpoint Velocity: [mm/s] 0.0000
Override: [%] 0.0000 %
Total / Control Output: [%] 0.00 / 0.00 %
Error: 0 (0x0)
Status (log.)
Ready
Calibrated
Has Job
NOT Moving
Moving Fw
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
Controller Kv-Factor: [mm/s/mm] [待確認：value highlighted, not legible in the image]
Reference Velocity: [mm/s] 25
Target Position: [mm] 0
Target Velocity: [mm/s] 0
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
Override [%]: 0
All
<!-- /fig -->

#### 17.11.2 I04 Dual-Axis Test

I04 CAN CiA 402 dual-axis simultaneous operation data volume on CAN bus (BaudRate = 1MHz)
<!-- page 167 -->
<!-- fig doc_id=canopen-en page=167 id=p167-f1 kind=other -->
[圖] I04 CAN CiA 402 dual-axis simultaneous operation data volume on CAN bus (BaudRate = 1MHz)
RIGOL
STOP
H
500us
125MSa/s
7.50M pts
D
485.080000ms
T
680mV [待確認：660 or 680 unclear]
< 15Hz
水平
週期
頻率
上升時間
下降時間
正脈寬
負脈寬
光標
游標模式
手動調整
游標類型
信源
CH2
A游標
2.420 V
B游標
-60.00mV
AB游標
AX: = 487.0ms
AY: = 2.420 V
BX: = 485.0ms
BY: = -60.00mV
BX-AX: = -2.010ms
BY-AY: = -2.480 V
1/ΔX: = 497.5 Hz
Rise=*****
Freq=*****
Width=***** [待確認：asterisk count approximate]
1 ~20.0 V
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

<!-- fig doc_id=canopen-en page=167 id=p167-f2 kind=other -->
[圖] 17.12.2 2. Control Architecture
Torque offset (60B2h)
+
Target torque (6071h)
Target velocity (60FFh)
+
Ks
-
Digital Duty
(Index = 303Fh,
SubIndex = 05h)
Target position
(607Ah)
+
Kp
-
+
Torque control
Duty Limit
M
S
Torque actual value (6077h)
Velocity actual value(606Ch)
Position actual value(6064h)
<!-- /fig -->
<!-- page 168 -->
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
<!-- page 169 -->

| Object | Description | Data Type | Note |
|---|---|---|---|
| 303Fh | Digital Data | Array(rw) | Unsigned16(rw)<br>Sub-index 05h: Digital Duty ( Unit: 0.1% ) |
| 6064h | Position actual value | Integer32(ro) | User-defined unit |
| 606Ch | Velocity actual value | Integer32(ro) | User-defined unit |
| 6077h | Torque actual value | Integer16(ro) | Unit: 0.1% Rated Torque |
