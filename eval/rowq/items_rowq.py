from gen import G,S
def Q(q,lang,products,expected,gold,notes,kind): return dict(question=q,lang=lang,products=products,expected=expected,gold=gold,notes=notes,kind=kind)
D,GR='direct','group'
I=[]
# ---------------- direct (20) ----------------
I.append(Q('BVP 的參數 02-13 是拿來設定什麼的？我在表上看不太懂','zh',['BVP'],'BVP 通訊手冊參數表：02-13 欄位名稱與說明都印「保留」(Reserved)，EEP 暫存器 020Ch、RAM 3E0Ch，預設 0，不是可用的設定項目。',
  G('bvp-com-zh',22,r'^\| 02-13 \|')+G('bvp-com-en',22,r'^\| 02-13 \|'),'marker=保留/Reserved；02-13 單列',D))
I.append(Q('On the DEV drive, what does parameter 02-13 do?','en',['DEV'],'DEV communication manual: 02-13 is listed as "Reserved" (EEP register 020Ch, RAM 3E0Ch, default 0); it is not a user setting.',
  G('dev-com-en',24,r'^\| 02-13 \|')+G('dev-com-zh',23,r'^\| 02-13 \|'),'marker=Reserved；DEV 02-13',D))
I.append(Q('LC1 的 06-07 這個參數可以設嗎？表上寫什麼','zh',['LC1'],'LC1 通訊手冊 06-07 印「保留」，EEP 暫存器 0607h、RAM 4207h，說明欄也是「保留」，沒有可設定的功能。',
  G('lc1-com',19,r'^\| 06-07 \|'),'marker=保留；LC1 06-07',D))
I.append(Q('BVP 規格書 CN4 的第 5 腳是 XH1-，出廠預設功能是什麼？','zh',['BVP'],'BVP 規格書 CN4 IO 連接器：第 5 腳 XH1-（差動輸入 XH1-）預設功能欄印「保留」。',
  G('bvp-ss-zh',3,r'^\| 5 \| XH1- \|'),'marker=保留（預設功能欄）',D))
I.append(Q('DEV CN7 I/O 連接器的 10 腳 YH0，預設是接什麼功能？','zh',['DEV'],'DEV 規格書 CN7 I/O 連接器：第 10 腳 YH0（高速數位出 YH0）預設功能欄印「保留」。',
  G('dev-ss',3,r'^\|10\|YH0\|'),'marker=保留（預設功能欄）',D))
I.append(Q('AFS 驅動器霍爾 (Hall) 機種的 CN4 馬達回授連接器，第 3 腳是做什麼用的？','zh',['AFS'],'AFS spec sheet CN4 Motor Feedback Connector (Hall model): pin 3 is "NC" and its description is "Reserved".',
  S('afs-ss-en',8,r'^\| 3 \| NC \| Reserved \|'),'marker=Reserved；AFS CN4 Hall model pin 3',D))
I.append(Q('OMJ1E 的 IO 連接器第 4 腳是什麼功能？','zh',['OMJ1E'],'OMJ1E spec sheet IO connector: pin 4 function is "Reserved".',
  S('omj1e-ss',5,r'^\| 4 \| Reserved \|$'),'marker=Reserved；OMJ1E IO pin 4',D))
I.append(Q('In the M1 drive model code, what is the fifth field?','en',['M1'],'M1 user manual product model identification: field 5 is "Reserved code" with the value "-".',
  S('m1-um-en',3,r'^\| 5 \| Reserved code<br>-'),'marker=Reserved code；M1 型號欄位 5',D))
I.append(Q('Hi, in the CANopen object dictionary, what is index range 0260h to 0FFFh for?','en',['CANopen'],'CANopen manual object dictionary overview: index range 0260h to 0FFFh is "Reserved".',
  S('canopen-en',34,r'^\| 0260h to 0FFFh \| Reserved \|')+S('canopen-zh',36,r'^\| 0260h to 0FFFh \| Reserved 保留 \|'),'marker=Reserved；OD index range 0260h~0FFFh',D))
I.append(Q('CiA 402 的 CST 模式，statusword 的 bit 10 是做什麼用的？','zh',['CiA402'],'CiA 402 手冊 10.6 CST 模式 Statusword 表：bit 10 為 Reserved，說明「保留 (CST Mode 不使用)」。',
  S('cia402',51,r'^\| 10 \| Reserved \| 保留 \(CST Mode 不使用\)'),'marker=Reserved/保留；statusword bit 10。二讀：原稿誤寫 controlword（10.5 Controlword 表只印 bit 8 Halt），已改 statusword',D))
I.append(Q('EV 動態資料暫存器 000Ah（ID 11），格式欄是 0/2 的時候是什麼資料？','zh',['EV'],'EV 使用手冊動態資料表：暫存器 000Ah、ID 11、格式欄 0/2 該列印「保留」，說明與範圍都是 -。',
  S('ev-um',46,r'^\|000Ah\|11\|0/2\|保留\|-\|-\|'),'marker=保留；EV 000Ah 0/2',D))
I.append(Q('DEV 參數 02-03（調加/減速時間上限）能不能用？','zh',['DEV'],'DEV 通訊手冊 02-03 欄位名稱後面印「(保留參數)」，說明是類比加/減速時間設定上限，預設 1000。',
  S('dev-com-zh',23,r'^\| 02-03 \| 調加/減速時間上限<br>\(保留參數\)'),'marker=保留參數；DEV 02-03。二讀：flagged — 中文版名稱印「(保留參數)」但說明與預設值照常列出；英文版 DEV-COM-EN 同列（Analog ACC/DEC time）沒有任何保留標示，「能不能用」無唯一答案',D))
I.append(Q('LC1 Modbus 的 Read Data14 讀出來是什麼？','zh',['LC1'],'LC1 通訊手冊讀取資料表：Read Data14 的說明印「保留」(Read Data15 也是保留)。',
  S('lc1-com',29,r'^\| 14 \| Read Data14 \| 保留 \|'),'marker=保留；LC1 Read Data14',D))
I.append(Q('CiA 402 歸原點模式的 statusword，bit13=1、bit12=1 的時候代表什麼狀態？','zh',['CiA402'],'CANopen 手冊 HM Mode statusword 表：bit13=1、bit12=1（bit10 為 X）該列狀態說明印「保留」。',
  S('canopen-zh',125,r'^\| 1 \| 1 \| X \| 保留 \|'),'marker=保留；HM statusword bit13/12=1/1',D))
I.append(Q('OMX 的 MIT mode 回傳錯誤碼 0xF 是什麼意思？','zh',['OMX'],'OMX MIT Mode 手冊錯誤碼表：0xF 說明印「保留」，備註「原版 MIT Mode 定義」。',
  S('omx-mit',7,r'^\| 0xF \| 保留 \| 原版 MIT Mode 定義'),'marker=保留；MIT 錯誤碼 0xF',D))
I.append(Q('EV 通訊手冊的監視資料，暫存器 460Eh 是什麼？','zh',['EV'],'EV communication manual monitor data table: register 460Eh is "Reserved" (description and range both NA).',
  S('ev-com-en',15,r'^\| 460Eh \| Reserved \| NA \| NA \|'),'marker=Reserved/NA；EV 460Eh',D))
I.append(Q('DEV 的 06-16 輸入作動邏輯，Bit10~15 代表什麼？','zh',['DEV'],'DEV 使用手冊 06-16 輸入作動邏輯：Bit10~15 印「保留」（Bit 8 是 X8 (STO1)、Bit 9 是 X9 (STO2)）。',
  S('dev-um-zh',13,r'Bit10~15：保留'),'marker=保留；DEV 06-16 Bit10~15',D))
I.append(Q('For the DEV drive, are parameters 06-23 to 06-28 in use?','en',['DEV'],'DEV user manual: 06-23 ~ 06-28 are listed as "Reserved" (EEP 0616h ~ 061Bh, RAM 4216h ~ 421Bh).',
  S('dev-um-en',14,r'^\| 06-23 ~ 06-28 \| Reserved \| 0616h ~ 061Bh'),'marker=Reserved；DEV 06-23~06-28',D))
I.append(Q('DEV 驅動器上面的保護接地端子，說明書符號那欄寫什麼？','zh',['DEV'],'DEV 使用手冊零件名稱表：保護接地端子的符號欄印「不適用」，描述為連接到系統的保護接地。',
  S('dev-um-zh',6,r'^\| 保護接地端子 \| 不適用 \|')+S('dev-um-en',5,r'^\| Protective earth terminals \| NA \|'),'marker=不適用/NA',D))
I.append(Q('EV 的 09-16 RS-485 通訊設定，Bit 5~15 是做什麼的？','zh',['EV'],'EV 使用手冊 09-16 RS-485 通訊設定：Bit 0 Parity、Bit 2 Stop bit、Bit 3 Data、Bit 4 例外應答格式，Bit 5~15 印「保留」。',
  S('ev-um',28,r'5~15 保留'),'marker=保留；EV 09-16 Bit5~15',D))
# ---------------- group (20) ----------------
I.append(Q('BVP 02-10 到 02-26 之間有哪幾個參數是保留的？','zh',['BVP'],'BVP 通訊手冊 02 組參數表：02-13、02-15、02-16、02-17，以及 02-19 ~ 02-22 都印「保留」；02-14、02-18 則是有功能的參數。',
  G('bvp-com-zh',22,r'^\| 02-1[3567] \| 保留')+G('bvp-com-zh',22,r'^\| 02-19 ~ 02-22 \| 保留'),'marker=保留；群組＝02-10~02-26 內的保留列',GR))
I.append(Q('Which BVP parameters between 02-10 and 02-26 are marked Reserved?','en',['BVP'],'BVP communication manual: 02-13, 02-15, 02-16, 02-17 and 02-19 ~ 02-22 are "Reserved"; 02-14 (Position data type) and 02-18 (Rated Output %) are real parameters.',
  G('bvp-com-en',22,r'^\| 02-1[3567] \| Reserved')+G('bvp-com-en',22,r'^\| 02-19 ~ 02-22 \| Reserved'),'marker=Reserved；群組',GR))
I.append(Q('DEV 的 02 組參數裡面，哪些 ID 是保留的？','zh',['DEV'],'DEV 通訊手冊 02 組參數表：02-13、02-16 以及 02-20 ~ 02-32 印「保留」。',
  G('dev-com-zh',None,r'^\| 02-13 \| 保留')+G('dev-com-zh',None,r'^\| 02-16 \| 保留')+G('dev-com-zh',None,r'^\| 02-20 ~<br>02-32 \| 保留'),'marker=保留；群組＝DEV 02 組保留列',GR))
I.append(Q('List the DEV parameters from 02-12 to 02-32 that are Reserved.','en',['DEV'],'DEV communication manual: 02-13, 02-16 and 02-20 ~ 02-32 are "Reserved".',
  G('dev-com-en',24,r'^\| 02-13 \| Reserved')+G('dev-com-en',24,r'^\| 02-16 \| Reserved')+G('dev-com-en',24,r'^\| 02-20 ~ 02-32 \| Reserved'),'marker=Reserved；群組',GR))
I.append(Q('BVP CN4 這個 IO 連接器，哪幾個腳位的預設功能是「保留」？','zh',['BVP'],'BVP 規格書 CN4：第 5 腳 XH1-、第 7 腳 XH1+、第 8 腳 X6-KEY-IN、第 9 腳 XH2-，預設功能都印「保留」。',
  G('bvp-ss-zh',3,r'^\| [5789] \| .*\| 保留 \|$',4),'marker=保留；群組＝CN4 預設保留的腳位',GR))
I.append(Q('Which pins of the BVP CN4 IO and logic input connector have "Reserved" as the default function?','en',['BVP'],'BVP spec sheet CN4: pins 5 (XH1-), 7 (XH1+), 8 (X6-KEY-IN) and 9 (XH2-) have default "Reserved."',
  G('bvp-ss-en',None,r'^\| [5789] \| .*\| Reserved\. \|$',4),'marker=Reserved；群組',GR))
I.append(Q('DEV 規格書 CN7 I/O 連接器，哪些腳位預設功能寫保留？','zh',['DEV'],'DEV 規格書 CN7：第 10 腳 YH0、第 14 腳 YH2、第 21 腳 XH1+、第 23 腳 XH1-，預設功能都是「保留」。',
  G('dev-ss',3,r'\|保留\|$',4),'marker=保留；群組',GR))
I.append(Q('AFS Hall model CN4: which pins are listed as Reserved?','en',['AFS'],'AFS spec sheet CN4 (Hall model): pins 1, 3, 4, 5 and 7 are "NC / Reserved".',
  G('afs-ss-en',8,r'^\| [13457] \| NC \| Reserved \|',5),'marker=Reserved；群組',GR))
I.append(Q('Which index ranges in the CANopen object dictionary are reserved?','en',['CANopen'],'CANopen manual object dictionary overview: 0000h, 0260h to 0FFFh and C000h to FFFFh are "Reserved".',
  G('canopen-en',34,r'^\| (0000h|0260h to 0FFFh|C000h to FFFFh) \| Reserved \|',3),'marker=Reserved；群組',GR))
I.append(Q('CANopen 手冊的物件字典，哪幾段 index 是保留的？','zh',['CANopen'],'CANopen 手冊物件字典總覽：0000h、0260h to 0FFFh、C000h to FFFFh 這三段是保留。',
  G('canopen-zh',36,r'^\| (0000h|0260h to 0FFFh|C000h to FFFFh) \| Reserved 保留',3),'marker=保留；群組',GR))
I.append(Q('CiA 402 CST 模式的 statusword，哪些 bit 是保留的？','zh',['CiA402'],'CiA 402 手冊 10.6 CST 模式 Statusword 表：bit 10 與 bit 13 為 Reserved（CST Mode 不使用）；bit 12 是 Drive follows command value。',
  G('cia402',51,r'^\| 1[03] \| Reserved \|',2),'marker=Reserved；群組',GR))
I.append(Q('LC1 的 02-11 到 02-18，哪幾個參數 ID 是保留的？','zh',['LC1'],'LC1 通訊手冊：02-13、02-14、02-16、02-17 印「保留」；02-15（轉速顯示更新率）、02-18（功率輸出額度）有功能。',
  G('lc1-com',17,r'^\| 02-1[3467] \| 保留',4),'marker=保留；群組',GR))
I.append(Q('BVP 07 group parameters: which ones are Reserved?','en',['BVP'],'BVP communication manual 07 group: 07-01 and 07-05 ~ 07-32 are "Reserved"; 07-02 (Control constant Kp), 07-03 and 07-04 (velocity control constraints) are real parameters.',
  G('bvp-com-en',26,r'^\| 07-(01|05 ~ 07-32) \| Reserved',2),'marker=Reserved；群組',GR))
I.append(Q('EV monitor data registers 4606h to 4616h: which of them are reserved?','en',['EV'],'EV communication manual monitor data table: 460Eh and 4611h are "Reserved" (NA).',
  G('ev-com-en',15,r'^\| 4(60E|611)h \| Reserved \|',2),'marker=Reserved；群組',GR))
I.append(Q('EV spec sheet, which pins of the 9-pin D-sub connector are N.C. / Reserved?','en',['EV'],'EV spec sheet (the 9-pin D-sub connector table): pins 1, 4, 7 and 9 are N.C. with description "Reserved."',
  G('ev-ss-en',7,r'^\| [1479] \| N\.C\. \| Reserved\.',4),'marker=Reserved；群組',GR))
I.append(Q('BVP 動態資料表（09-17 Setting 那張），ID 02 到 ID 10 之間哪幾個 ID 的欄位是 Reserved？','zh',['BVP'],'BVP 通訊手冊動態資料表 ID 02 ~ ID 10 範圍內：ID 02（09-17 設定 0 to 2）、ID 07（0 to 2）、ID 09（設定 2）、ID 10（設定 2）的欄位名稱為 Reserved。',
  G('bvp-com-en',12,r'^\| [0-9A-F]{4}h \| \d\d \| [0-9 a-z/]+ \| Reserved \|',4),'marker=Reserved；群組。中文問、英文頁',GR))
I.append(Q('DEV 09 組參數裡，保留的是哪幾個 ID、暫存器位址是多少？','zh',['DEV'],'DEV 通訊手冊：09-22 ~ 09-25 保留，EEP 暫存器 0915h ~ 0918h、RAM 4515h ~ 4518h。',
  G('dev-com-zh',29,r'^\| 09-22 ~<br>09-25 \| 保留')+G('dev-com-en',29,r'^\| 09-22 ~ 09-25 \| Reserved'),'marker=保留；群組＝09 組',GR))
I.append(Q('DEV 06 組參數，從 06-23 起有哪個範圍是保留的？暫存器位址多少？','zh',['DEV'],'DEV 使用手冊：06-23 ~ 06-28 印保留（EEP 0616h ~ 061Bh、RAM 4216h ~ 421Bh）。',
  G('dev-um-zh',None,r'^\| 06-23 ~ 06-28 \| 保留'),'marker=保留；DEV 06-23~06-28',GR))
I.append(Q('LC1 06 組參數表上，標示保留的 ID 有哪些？','zh',['LC1'],'LC1 通訊手冊 06 組參數表：06-07 與 06-23 ~ 06-29 的名稱與說明欄印「保留」。',
  G('lc1-com',19,r'^\| 06-(07|23 ~ 06-29) \| 保留',2),'marker=保留；群組（不含 06-16 Bit 說明內的保留位元）',GR))
I.append(Q('CiA 402 的 SI 單位物件 60A8h、60A9h、60AAh，它們的 Bit 0-7 各代表什麼？','zh',['CiA402'],'CiA 402 手冊：60A8h（SI 位置單位）、60A9h（SI 速度單位）、60AAh（SI 加速度單位）的 Bit 0-7 都印「保留(00h)」。',
  G('cia402',14,r'^\| 60A8h \|')+G('cia402',15,r'^\| 60A9h \|')+G('cia402',15,r'^\| 60AAh \|'),'marker=保留(00h)；群組（跨 p14/p15）',GR))
