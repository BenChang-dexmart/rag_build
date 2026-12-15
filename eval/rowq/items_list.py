from gen import G,S,T
def Q(q,lang,products,expected,gold,notes,kind): return dict(question=q,lang=lang,products=products,expected=expected,gold=gold,notes=notes,kind=kind)
M,P,N='model_code','pin_table','entries'
I=[]
I.append(Q('DEV 驅動器型號 DEVC-F050CE 的每一碼分別代表什麼？幫我全部列出來','zh',['DEV'],'DEV 規格書產品型號看法 ①~⑥：①產品別 DEV 系列雙驅直流無刷馬達驅動器；②通訊控制 R: RS485、C: RS485/CAN BUS；③電源電壓 F: 24~70VDC；④最大電流 050: 50A；⑤保留碼 -；⑥機種 E: 編碼器機種。',
  G('dev-ss',1,r'^\|[①②③④⑤⑥]\|'),'型號碼表 6 欄位。二讀：版本差異 — 驅動器手冊/ 資料夾的舊版 DEV SpecSheet（SS-01-S0571，2025-09 檔）印 F: 20~70VDC；corpus 所依的 驅動器手冊2/ 新版印 24~70VDC，本題以新版為準',M))
I.append(Q('EV 驅動器型號 EVDR-K045CQE 怎麼看？每個位置是什麼意思','zh',['EV'],'EV 使用手冊產品型號識別 ①~⑤：①產品別 EVDR（EV 系列(E02)直流無刷馬達驅動器）；②電源電壓 K: 24VDC、N: 48VDC；③最大電流 045: 45A；④保留碼 -；⑤機種 Blank: 一般機種、E: 編碼器機種。',
  G('ev-um',3,r'^\|[①②③④⑤]\|',5),'型號碼表 5 欄位',M))
I.append(Q('BVPC-F190CE 這個型號，每個欄位代表什麼？','zh',['BVP'],'BVP 規格書產品型號看法 ①~⑥：①BVP 系列直流無刷馬達驅動器；②通訊控制 C: RS485/CAN BUS；③電源電壓 F: 12 ~ 70VDC；④最大電流 190: 190A；⑤保留碼 -；⑥機種 E: 標準機種(EncodeR)。',
  G('bvp-ss-zh',1,r'^\| [①②③④⑤⑥] \|',6),'型號碼表 6 欄位',M))
I.append(Q('What do the six fields of the M1 drive model code stand for? Please list them all.','en',['M1'],'M1 user manual product model identification: 1 Product (M1 series), 2 Communication function (S: UART, R: RS485, C: RS485/CAN BUS), 3 power supply voltage (K: 20~33VDC, N: 20~58VDC), 4 Rated current (010: 10A, 016: 16A), 5 Reserved code, 6 Model (Blank: Hall effect type, E: Encoder models).',
  G('m1-um-en',3,r'^\| [1-6] \| (Product|Communication function|power supply voltage|Rated current|Reserved code|Model)<br>',6),'型號碼表 6 欄位',M))
I.append(Q('BVP 的 CN4 IO 連接器，18 個 pin 腳各是什麼訊號、預設功能是什麼？','zh',['BVP'],'BVP 規格書 CN4 IO 與控制電源連接器 pin 1~18：X1、X3、X2、X4、XH1-、DIO1、XH1+、X6-KEY-IN、XH2-、Y1、Y3/XH2+、Y2、GND、POUT1、12V、POUT2、CTRL+、PO-PWR，各腳說明與預設功能見表。',
  G('bvp-ss-zh',3,r'^\| (1[0-8]|[1-9]) \| (?!\d+ \|)[^|]+ \| [^|]+ \| [^|]+ \|$',18),'pin 表 18 腳',P))
I.append(Q('DEV 的 STO 是接在 CN7 的哪幾個腳位？','zh',['DEV'],'DEV 規格書 CN7 I/O 連接器：第 25 腳 STO1（馬達斷電 1）、第 26 腳 STO2（馬達斷電 2）。',
  G('dev-ss',3,r'^\|2[56]\|STO[12]\|',2),'pin 表 STO 腳',P))
I.append(Q('EV 的 CN2 煞車連接器 (MBrake) 有幾個 pin？每個 pin 是什麼','zh',['EV'],'EV spec sheet CN2 MBrake Connector (4-pin male, 3.00mm pitch): pin 1 OUT1- (MB)-, pin 2 OUT2-, pin 3 OUT1+ (MB+), pin 4 OUT2+.',
  G('ev-ss-en',7,r'^\| [1-4] \| OUT[12][-+]',4),'pin 表 4 腳',P))
I.append(Q('What are the pins on the EV CN3 power connector?','en',['EV'],'EV spec sheet CN3 Power Connector (3-pin): pin 1 DC+ (control power supply input), pin 2 B+ (main power supply input), pin 3 B- (power ground).',
  G('ev-ss-en',7,r'^\| [1-3] \| (DC\+|B\+|B-) \| (Control|Main|Power)',3),'pin 表 3 腳',P))
I.append(Q('EV 的 CN1 馬達連接器是幾 pin 的？每一腳是什麼','zh',['EV'],'EV 規格書 CN1 Motor Connector：3-pin (female)、7.62mm pitch；pin 1 U（Motor U）、pin 2 V、pin 3 W。',
  G('ev-ss-en',7,r'^\| [1-3] \| [UVW] \| Motor [UVW]',3),'pin 表 3 腳；英文頁中文問',P))
I.append(Q('Can you list every pin of the OMJ1E IO connector?','en',['OMJ1E'],'OMJ1E spec sheet IO: 1 Y0 (DOUT), 2 GND, 3 GND, 4 Reserved, 5 5V, 6 5V, 7 GND, 8 X1, 9 X0.',
  G('omj1e-ss',5,r'^\| [1-9] \| (Y0 \(DOUT\)|GND|Reserved|5V|X1|X0) \|$')[:9],'pin 表 9 腳（IO 小節，p5）',P))
I.append(Q('OMJ1E 的 UART 接頭有幾根 pin，各是什麼？','zh',['OMJ1E'],'OMJ1E 規格書 UART：3 個 pin，1 GND、2 RXD (connect to host TXD)、3 TXD (connect to host RXD)。',
  G('omj1e-ss',5,r'^\| (1 \| GND|2 \| RXD|3 \| TXD)',3),'pin 表 3 腳',P))
I.append(Q('Please list the EtherCAT IN / OUT pins on the OMJ1E.','en',['OMJ1E'],'OMJ1E spec sheet EtherCAT IN / OUT: 1 Res, 2 VBAT+, 3 GND, 4 EtherCAT-RX_N, 5 EtherCAT-RX_P, 6 EtherCAT-TX_N, 7 EtherCAT-TX_P, 8 FE.',
  G('omj1e-ss',7,r'^\| [1-8] \| (Res|VBAT\+|GND|EtherCAT-[RT]X_[NP]|FE) \|$')[:8],'pin 表 8 腳',P))
I.append(Q('RMS1 的 IO 連接器，8 個腳位各是什麼功能？','zh',['RMS1'],'RMS1 規格書 IO：1 STO-OUT、2 5V、3 5V、4 GND、5 GND、6 GND、7 STO2-IN、8 STO1-IN。',
  G('rms1-ss-en',5,r'^\| [1-8] \| (STO-OUT|5V|GND|STO2-IN|STO1-IN) \|$')[:8],'pin 表 8 腳',P))
I.append(Q('OMS2 的 IO J3 連接器，8 個 pin 各是什麼？','zh',['OMS2'],'OMS2 spec sheet IO - J3: 1 ENC1-A-OUT, 2 ENC1-B-OUT, 3 ENC2-A-OUT, 4 ENC2-B-OUT, 5 GND, 6 STO1-IN, 7 STO2-IN, 8 STO-OUT.',
  G('oms2-ss',5,r'^\| [1-8] \| (ENC[12]-[AB]-OUT|GND|STO1-IN|STO2-IN|STO-OUT) \|$')[:8],'pin 表 8 腳',P))
I.append(Q('Which pin is CANH and which is CANL on the OMS2 CANBUS J5/J6 connector?','en',['OMS2'],'OMS2 spec sheet CANBUS - J5 / J6: pin 1 CANH, pin 2 CANL.',
  G('oms2-ss',5,r'^\| [12] \| CAN[HL] \|$',2),'pin 表 2 腳',P))
I.append(Q('LC1 的 J7 IO 連接器有哪些腳位？預設功能是什麼','zh',['LC1'],'LC1 規格書 J7 IO 連接器：1 +5V、2 A0X [SPD-IN]、3 X0 [START/STOP(FWD)]、4 X1 [CCW/CW(REV)]、5 X2 [FREE]、6 X3 [ALM-RST]、7 GND、8 GND。',
  G('lc1-ss',3,r'^\| [1-8] \| (\+5V|A0X|X[0-3]|GND) \| (信號電源|類比訊號|數位輸入)')[:8],'pin 表 8 腳',P))
I.append(Q('LC1 的 J8 LED 連接器，4 個 pin 分別是什麼？','zh',['LC1'],'LC1 規格書 J8 LED 連接器：1 +5V（LED 電源 5V）、2 LED0（PWR+ALM）、3 LED1（STA）、4 LED2。',
  G('lc1-ss',3,r'^\| [1-4] \| (\+5V|LED[0-2]) \| LED ',4),'pin 表 4 腳',P))
I.append(Q('LC1 CN3 UART 接頭的 6 隻腳是什麼？有沒有保留的？','zh',['LC1'],'LC1 規格書 CN3 UART：1 +5V、2 TXD、3 RXD、4 保留(請勿使用)、5 保留(請勿使用)、6 GND。',
  G('lc1-ss',3,r'^\| [1-6] \| (\+5V|TXD|RXD|保留|GND) \| (信號電源 5V\(可|UART|保留|信號電源GND)',6),'pin 表 6 腳（含保留）',P))
I.append(Q('List the 12 pins of the BVP CN1 motor feedback connector.','en',['BVP'],'BVP spec sheet CN1 Motor Feedback Connector: 1 5V, 2 GND, 3 A-, 4 A+, 5 B-, 6 B+, 7 C-, 8 C+, 9 S0, 10 S2, 11 S1, 12 NC.',
  T('bvp-ss-en',3,r'^### CN1 Motor Feedback',12),'pin 表 12 腳',P))
I.append(Q('BVP 的 CN2 COMM 通訊連接器，10 個 pin 各是什麼？','zh',['BVP'],'BVP spec sheet CN2 COMM Connector: 1 CAN_L, 2 CAN_H, 3 RS485_B, 4 RS485_A, 5 5V, 6 GND, 7 RS232_TX, 8 RS232_RX, 9 NC, 10 NC.',
  T('bvp-ss-en',3,r'^### CN2 COMM',10),'pin 表 10 腳',P))
I.append(Q('DEV 的 CN5 / CN6 通訊連接器，8 個腳位各是什麼？','zh',['DEV'],'DEV 使用手冊 CN5 / CN6：1 RS232_RX、2 RS232_TX、3 GND、4 RS485_A、5 RS485_B、6 GND、7 CAN_L、8 CAN_H（RS485 與 CAN 不能同時使用）。',
  T('dev-um-en',9,r'^#### 3\.3\.6',8),'pin 表 8 腳（CN5/CN6 為 3.3.6 小節第一張表）；英文頁中文問',P))
I.append(Q('M1 的煞車與再生電阻連接器，腳位各是什麼？','zh',['M1'],'M1 使用手冊：再生電阻連接器 1 RGN-（Regeneration resistor negative contact）、2 RGN+；電磁剎車連接器 1 MB-（Magnetic brake negative terminal）、2 MB+。',
  G('m1-um-en',5,r'^\| [12] \| (RGN[-+]|MB[-+]) \|',4),'pin 表 2 組 x 2 腳',P))
I.append(Q('DEV 驅動器的主電源與馬達輸出端子台，有哪些端子？','zh',['DEV'],'DEV 使用手冊端子：B+ Main Power In (TB1)、GND Main Power GND (TB4)、U1/V1/W1 Motor 1 Output (TB2)、U2/V2/W2 Motor 2 Output (TB3)。',
  G('dev-um-en',7,r'^\| (B\+|U1|V1|W1) \|',4),'端子表',P))
I.append(Q('How many sub-indexes can I read on object 3033h Alarm History? What is its Number of Entries?','en',['CANopen'],'CANopen manual: 3033h Alarm History, Sub-Index 00h (Read Only, unsigned8) = 20h "Number of Entries. The highest Sub-Index supported."; data entries are 01h ~ 20h.',
  S('canopen-en',73,r'^\| 3033h \| Alarm History \| 00h \| Read Only \| unsigned8 \| 20h \| Number of Entries')+S('canopen-en',73,r'^\| 3033h \| Alarm History \| 01h ~ 20h'),'Number of Entries；以手冊印的 20h 回答，不換算',N))
I.append(Q('BVP 的 RPDO1 Mapping (1600h) 的 Number of Entries 是多少？（PDO Mapping 選 0）','zh',['BVP'],'CANopen 手冊 BVP OD、09-26 = 0：1600h RPDO1 Mapping，Sub-Index 00h = 03h（Number of Entries）。',
  S('canopen-zh',68,r'^\| 1600h \| RPDO1 Mapping \| 00h \| Read/Write \| unsigned8 \| 03h \| Number of Entries')+S('canopen-en',65,r'^\| 1600h \| RPDO1 Mapping \| 00h \| Read/Write \| unsigned8 \| 03h \| Number of Entries'),'Number of Entries',N))
I.append(Q('BVP TPDO4 Mapping 裡面對應了哪幾筆資料？（09-26 = 0）','zh',['BVP'],'CANopen 手冊 BVP OD：1A03h TPDO4 Mapping，00h = 05h，5 筆依序為 BusV (3046h:08h, 16bit)、XIN (06h, 8bit)、YOUT (12h, 8bit)、A0X (0Eh, 16bit)、A1X (0Fh, 16bit)。',
  G('canopen-zh',74,r'^\| 1A03h \| TPDO4 Mapping \| 0[0-5]h',6),'Number of Entries + 列出 5 筆映射',N))
I.append(Q('Which objects does TPDO4 Mapping (1A03h) map on the BVP when 09-26 = 0, and how many entries?','en',['BVP'],'CANopen manual BVP OD: 1A03h TPDO4 Mapping, Number of Entries 05h: BusV (3046h:08h), XIN (06h), YOUT (12h), A0X (0Eh), A1X (0Fh).',
  G('canopen-en',68,r'^\| 1A03h \| TPDO4 Mapping \| 0[0-5]h',6),'Number of Entries + 列出 5 筆映射',N))
I.append(Q('CANopen 的 Dynamic Data (3000h) 和 Parameter EEP 01-XX 到 09-XX (3001h~3009h)，Number of Entries 各是多少？','zh',['CANopen'],'CANopen 手冊 BVP OD：3000h Dynamic Data 與 3001h ~ 3009h Parameter EEP 01-XX ~ 09-XX 的 Sub-Index 00h 都是 20h（Number of Entries）。',
  G('canopen-zh',75,r'^\| 300[0-9]h \| (Dynamic Data|Parameter EEP: 0[1-9]-XX) \| 00h',10),'Number of Entries，10 列',N))
I.append(Q('What is the Number of Entries for the Parameter RAM objects 303Dh to 3045h (01-XX to 09-XX)?','en',['CANopen'],'CANopen manual: Parameter RAM 01-XX ~ 09-XX (303Dh ~ 3045h) each report Sub-Index 00h = 20h "Number of Entries. The highest Sub-Index supported."',
  G('canopen-en',73,r'^\| 30(3[D-F]|4[0-5])h \| Parameter RAM: 0[1-9]-XX \| 00h',9),'Number of Entries，9 列',N))
I.append(Q('BVP 的 RPDO3 Mapping (1602h) Number of Entries 是多少？(PDO Mapping 選 0)','zh',['BVP'],'CANopen 手冊 BVP OD、09-26 = 0：1602h RPDO3 Mapping，Sub-Index 00h = 02h（Number of Entries）。',
  S('canopen-zh',69,r'^\| 1602h \| RPDO3 Mapping \| 00h \| Read/Write \| unsigned8 \| 02h \| Number of Entries')+S('canopen-en',66,r'^\| 1602h \| RPDO3 Mapping \| 00h \| Read/Write \| unsigned8 \| 02h \| Number of Entries'),'Number of Entries',N))
