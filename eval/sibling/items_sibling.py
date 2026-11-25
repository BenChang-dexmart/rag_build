# Each item: q, lang, products, expected, answer_value, trap_value, notes,
# gold: list of (doc, page, line_regex, nlines), trap: (doc, page, line_regex, nlines)
I = []
def add(**k): I.append(k)

add(q="我們的 DEV 驅動器是 D 版，SW2-1 撥 ON、SW2-2 撥 OFF，軸 1 和軸 2 的通訊 ID 會是多少？", lang="zh", products=["DEV"],
    gold=[("dev-ss",4,r"^\|3\|4\|1\|0\|",1),("canopen-zh",57,r"^\| DEV ReV D\+ \| Off \| On \|",1)],
    trap=("dev-ss",4,r"^\|5\|6\|1\|0\|",1), answer_value="3 4", trap_value="5 6",
    expected="D 版以後的 SW2 表：SW2-1 = 1（ON）、SW2-2 = 0（OFF）時，軸 1 ID = 3、軸 2 ID = 4。C 版以前的表同樣撥法是軸 1 = 5、軸 2 = 6，兩版的 SW2-1／SW2-2 對應相反。",
    notes="版本 sibling：dev-ss p4 同頁有『D 版以後』與『C 版以前』兩張 SW2 表。")
add(q="DEV 第二顆馬達（M2）要用外部類比電壓調速，訊號要接 CN7 的哪一腳？", lang="zh", products=["DEV"],
    gold=[("dev-ss",3,r"^\|9\|A1X\|",1)], trap=("dev-ss",3,r"^\|7\|A0X\|",1),
    answer_value="A1X", trap_value="A0X",
    expected="CN7 第 9 腳 A1X（類比信號 1），預設功能是 M2 外部類比調速。第 7 腳 A0X 是 M1 用的。",
    notes="兩軸 sibling：CN7 同表 M1／M2 兩列。")
add(q="DEV 在 Duty 模式、OP 模式 1，D1 OFF、D0 ON 時，M2 用的是哪一筆運轉資料？用通訊改的話 RAM 位址是多少？", lang="zh", products=["DEV"],
    gold=[("dev-um-zh",24,r"^\| OFF \| ON \| 1 \| 03-22",1),("dev-um-en",24,r"03-06.*03-22",1)],
    trap=("dev-um-zh",20,r"^\| OFF \| ON \| 1 \| 03-18",1), answer_value="3F15h", trap_value="3F11h",
    expected="Duty 模式 OP 模式 1 時 D1=OFF、D0=ON 選 DATA No.1；M2 用 03-22 M2 Duty No.1（範圍 0~1000，單位 0.1%），EEP 0315h、RAM 3F15h。速度模式表同位置是 03-18 M2 轉速 No.1（RAM 3F11h），不是 Duty。",
    notes="模式 sibling：速度模式 OP1 表（p20）與 Duty 模式 OP1 表（p24）結構相同。")
add(q="On the DEV I'm using Multi-drive (FC 65h), not Multi-drive lite. What command code do I send for FREE if I don't want the drive to echo a reply?", lang="en", products=["DEV"],
    gold=[("dev-com-en",35,r"^\| FREE \| 5 \(05h\)",1),("dev-com-zh",34,r"^\| FREE \| 5 \(05h\)",1)],
    trap=("dev-com-en",42,r"^\| FREE \| 05h",1), answer_value="105 (69h)", trap_value="05h",
    expected="In the Multi-drive command list FREE is 5 (05h) with echo and 105 (69h) without echo (NoEcho), usable when parameter 01-10 is 1 or 2. The Multi-drive lite list only has FREE = 05h and no NoEcho codes.",
    notes="協定 sibling：Multi-drive CMD 表 vs Multi-drive lite CMD 表。")
add(q="DEV 第 2 軸的「超過轉矩限制允許時間」是哪個參數？RAM 位址多少？", lang="zh", products=["DEV"],
    gold=[("dev-um-zh",18,r"^\| 03-30 \|",1)], trap=("dev-um-zh",18,r"^\| 03-14 \|",1),
    answer_value="3F1Dh", trap_value="3F0Dh",
    expected="M2 是 03-30 M2 超過轉矩限制允許時間，EEP 031Dh、RAM 3F1Dh（單位 0.1 sec，預設 300）。03-14（RAM 3F0Dh）是 M1 的。",
    notes="兩軸 sibling：同表 M1／M2 相鄰列。")
add(q="DEV 第 2 軸馬達的電磁剎車要接 CN1 的哪兩個 pin？", lang="zh", products=["DEV"],
    gold=[("dev-ss",2,r"^\|MB2-\|",1),("dev-ss",2,r"^\|MB2\+\|",1)], trap=("dev-ss",2,r"^\|MB1-\|",1),
    answer_value="MB2-", trap_value="MB1-",
    expected="CN1 的 MB2-（馬達 2 抱閘輸出）與 MB2+（馬達 2 抱閘電源，同主電源），3.50mm pitch。MB1-／MB1+ 是馬達 1 的。",
    notes="兩軸 sibling：CN1 同表 M1／M2 列。")
add(q="舊的 DEV Rev A 走 CANopen，Node ID 要怎麼設？也是撥 SW2 嗎？", lang="zh", products=["DEV"],
    gold=[("canopen-zh",57,r"^\| DEV Rev A",1),("canopen-en",54,r"^\| DEV Rev A",1)],
    trap=("canopen-zh",57,r"^\| DEV Rev B/C \| ID1",1), answer_value="09-19", trap_value="SW2-1",
    expected="依 CANopen 手冊第 11 章 DEV CAN ID 表：Rev A 的 Node ID 由參數 09-19 設定；用 SW2-1／SW2-2 撥碼決定 M1／M2 Node ID（1~8）的表列在 Rev B/C 與 Rev D+。",
    notes="版本 sibling：canopen 第 11 章 DEV CAN ID 表的 Rev A 列 vs Rev B/C 列。")
add(q="DEV 我把參數 09-26 CANOpen PDO Mapping 設成 1，RPDO1（1600h）第 1 個 mapping 是什麼物件？", lang="zh", products=["DEV"],
    gold=[("canopen-zh",45,r"^\| 1600h \| RPDO1 Mapping \| 01h",1),("canopen-en",43,r"^\| 1600h \| RPDO1 Mapping \| 01h",1)],
    trap=("canopen-zh",42,r"^\| 1600h \| RPDO1 Mapping \| 01h",1), answer_value="305B0108h", trap_value="30510108h",
    expected="09-26 = 1 時，1600h Sub-Index 01h = 305B0108h（Index 305Bh、Sub 01h、8 bits，M1 MultiDrive-Lite CMD）。30510108h（M1 MultiDrive CMD）是 09-26 = 0 的對應表。",
    notes="選項 sibling：9.2.2.1（09-26=0）vs 9.2.2.2（09-26=1）兩張 PDO Mapping 表。")
add(q="DEV with parameter 09-26 left at 0: what does TPDO1 (1A00h) sub-index 04h map by default?", lang="en", products=["DEV"],
    gold=[("canopen-en",42,r"^\| 1A00h \| TPDO1 Mapping \| 04h",1),("canopen-zh",44,r"^\| 1A00h \| TPDO1 Mapping \| 04h",1)],
    trap=("canopen-en",45,r"^\| 1A00h \| TPDO1 Mapping \| 04h",1), answer_value="30461610h", trap_value="30460A10h",
    expected="With 09-26 = 0, 1A00h sub 04h = 30461610h: object 3046h sub 16h, 16 bits, M1 current encoder index. 30460A10h (M1 Shunt I) is the entry in the 09-26 = 1 mapping.",
    notes="選項 sibling：09-26=0 vs 09-26=1 的 TPDO1 mapping。")
add(q="Reading object 1008h (manufacturer device name) from an OMS1 drive over CANopen: what is the example value in the manual?", lang="en", products=["OMS1"],
    gold=[("canopen-en",75,r"^\| 1008h",1),("canopen-zh",78,r"^\| 1008h",1)],
    trap=("canopen-en",37,r"^\| 1008h",1), answer_value="01-OMS1C-N010RE", trap_value="DLV-N050CQE",
    expected="In the OMSX OD chapter, 1008h (sub 00h, Read Only, String) has the example value \"01-OMS1C-N010RE\". \"DLV-N050CQE\" is the example in the DEV OD chapter.",
    notes="系列章 sibling：同一物件 1008h 在 DEV 章與 OMSX 章。")
add(q="DEV 用 SDO 讀 1002h 製造商狀態暫存器，第二軸馬達的狀態在哪個 byte？", lang="zh", products=["DEV"],
    gold=[("canopen-zh",39,r"^\| 1002h",1),("canopen-en",37,r"^\| 1002h",1)],
    trap=("canopen-zh",78,r"^\| 1002h",1), answer_value="Byte1 = Motor State M2", trap_value="00000007h",
    expected="DEV 章 1002h：參考值 00000707h，Byte0 = M1 馬達狀態、Byte1 = M2 馬達狀態。OMSX 章的 1002h 只有一個 Motor State（00000007h），沒有 Byte1 = M2。",
    notes="系列章 sibling：1002h 在 DEV 章（Byte0 = M1、Byte1 = M2）vs OMSX 章（只有一個 Motor State）。")
add(q="For a CiA 402 drive on EtherCAT, what is mapped by default in TPDO1 (1A00h) sub-index 04h?", lang="en", products=[],
    gold=[("canopen-en",98,r"^\| 1A00h \| TPDO1 Mapping \| 04h",1),("canopen-zh",100,r"^\| 1A00h \| TPDO1 Mapping \| 04h",1)],
    trap=("canopen-en",100,r"^\| 1A00h \| TPDO1 Mapping \| 04h",1), answer_value="606C0020h", trap_value="00000000h",
    expected="In the CiA 402 EtherCAT PDO mapping, 1A00h sub 04h = 606C0020h (actual velocity). In the CiA 402 CAN PDO mapping the same entry is 00000000h (empty).",
    notes="介面 sibling：16.2 CiA 402 EtherCAT PDO Mapping vs 16.3 CiA 402 CAN PDO Mapping。")
add(q="CiA 402 在 CSP 模式，Statusword bit 12 是什麼意思？跟 PP 一樣是 set-point acknowledge 嗎？", lang="zh", products=[],
    gold=[("cia402",23,r"^\| 12 \| Drive follows command \|",1),("canopen-zh",121,r"^\| 12 \| Drive follows command \|",1)],
    trap=("cia402",18,r"^\| 12 \| Set-point acknowledge",1), answer_value="Drive follows command", trap_value="Set-point acknowledge",
    expected="不一樣。CSP 模式 bit 12 = Drive follows command（0：驅動器未跟隨；1：驅動器正在跟隨命令）。Set-point acknowledge 是 PP 模式的 bit 12。",
    notes="模式 sibling：PP vs CSP Statusword 位元表。")
add(q="In Profile Velocity (PV) mode, what does statusword bit 13 indicate?", lang="en", products=[],
    gold=[("cia402",39,r"^\| 13 \| Max slippage error",1),("canopen-en",133,r"^\| 13 \| Max slippage",1)],
    trap=("cia402",18,r"^\| 13 \| Following error",1), answer_value="Max slippage error", trap_value="Following error",
    expected="In PV mode bit 13 is Max slippage error (0: max slippage not reached, 1: max slippage reached). Following error is bit 13 in the position modes (PP/CSP).",
    notes="模式 sibling：PV vs PP Statusword 位元表。")
add(q="做 Homing（HM 模式）時，Controlword 的 bit 4 是做什麼用的？", lang="zh", products=[],
    gold=[("cia402",28,r"^\| 4 \| Homing operation start",1)], trap=("cia402",18,r"^\| 4 \| New set-point",1),
    answer_value="Homing operation start", trap_value="New set-point",
    expected="HM 模式 Controlword bit 4 = Homing operation start（0：不啟動；1：啟動／繼續歸原）。New set-point（0→1 開始新的定位）是 PP 模式的 bit 4。",
    notes="模式 sibling：HM vs PP Controlword 位元表。")
add(q="In CSP mode, can I use statusword bit 10 (target reached) to know the axis has arrived?", lang="en", products=[],
    gold=[("cia402",23,r"^\| 10 \| Reserved",1),("canopen-en",118,r"^\| 10 \| Reserved",1)],
    trap=("cia402",18,r"^\| 10 \| Target reached",1), answer_value="Reserved", trap_value="Target reached",
    expected="No. In CSP mode statusword bit 10 is Reserved. Bit 10 = Target reached is the PP mode definition.",
    notes="模式 sibling：CSP vs PP Statusword 位元表。")
add(q="EV 用 PWM 脈波調速，02-05 增益手冊建議設多少？", lang="zh", products=["EV"],
    gold=[("ev-um",20,r"^\|02-05\|.*per 10%",1)], trap=("ev-um",20,r"^\|02-05\|.*per 200 Hz",1),
    answer_value="323", trap_value="750",
    expected="PWM 調速（5.4.5）建議 02-05 = 323（0 ~ 10000 r/min per 10%）。750 是 PFM 頻率調速（5.4.4）的建議值。",
    notes="模式 sibling：同頁 PFM 與 PWM 兩張『建議設定』表。")
add(q="EV Duty 模式用 PWM 輸入調 Duty，02-04 設成 1 的話 PWM 最大到多少？", lang="zh", products=["EV"],
    gold=[("ev-um",27,r"02-04.*最大 48%",1)], trap=("ev-um",27,r"02-04.*最大 960Hz",1),
    answer_value="98%", trap_value="1.96kHz",
    expected="Duty 模式 PWM 輸入那張表：02-04 = 0 時最大 48%，= 1 時最大 98%（建議設定 1）。最大 960Hz／1.96kHz 是 PFM 輸入那張表。",
    notes="模式 sibling：p27 PFM 調 Duty 表 vs PWM 調 Duty 表。")
add(q="EV drive, Multi-drive lite: which function code does the drive answer with for a normal response?", lang="en", products=["EV"],
    gold=[("ev-com-en",31,r"^\| 42h",1)], trap=("ev-com-en",25,r"^\| 66h",1),
    answer_value="42h", trap_value="66h",
    expected="For Multi-drive lite the master queries with 41h and a drive answers a normal response with 42h (43h for exception). 66h is the normal response of full Multi-drive (query 65h).",
    notes="協定 sibling：Multi-drive FC 表 vs Multi-drive lite FC 表。")
add(q="EV 的電磁剎車要接 CN2 的哪兩個端子？", lang="zh", products=["EV"],
    gold=[("ev-ss-zh",5,r"^\| 1 \| OUT1- \|",1),("ev-ss-zh",5,r"^\| 3 \| OUT1\+ \|",1),("ev-ss-en",7,r"^\| 1 \| OUT1- ",1)],
    trap=("ev-ss-zh",5,r"^\| 2 \| OUT2- \|",1), answer_value="OUT1-", trap_value="OUT2-",
    expected="CN2 端子 1 = OUT1-（電磁剎車接點-）、端子 3 = OUT1+（電磁剎車接點+）。端子 2／4 是 OUT2-／OUT2+（高電流輸出 2），不是剎車。",
    notes="連接器 sibling：CN2 同表 OUT1／OUT2。")
add(q="BVP 用 Multi-drive Lite（FC 41h）下 JG 指令，CMD 代碼要填多少？", lang="zh", products=["BVP"],
    gold=[("bvp-com-zh",40,r"^\| JG \| 01h",1)], trap=("bvp-com-zh",34,r"^\| JG \| 10 \(0Ah\)",1),
    answer_value="01h", trap_value="0Ah",
    expected="Multi-drive Lite 指令列表 JG = 01h（十進位 1）。10（0Ah，NoEcho 110／6Eh）是 Multi-drive（FC 65h）指令列表的 JG。",
    notes="協定 sibling：Multi-drive CMD 表 vs Multi-drive lite CMD 表。")
add(q="BVP full Multi-drive (the one with positioning commands, not lite): which function code does the master use for the broadcast query?", lang="en", products=["BVP"],
    gold=[("bvp-com-en",31,r"^\| 65h",1),("bvp-com-zh",32,r"^\| 65h",1)], trap=("bvp-com-en",38,r"^\| 41h",1),
    answer_value="65h", trap_value="41h",
    expected="Multi-drive uses FC 65h (decimal 101), sent with broadcast ID 0 to query up to 4 slaves; drives reply 66h (normal) or 67h (exception). 41h is the Multi-drive lite query.",
    notes="協定 sibling：Multi-drive FC 表 vs Multi-drive lite FC 表。")
add(q="BVP 的 ALM 燈閃 10 下是什麼保護？可能原因是什麼？", lang="zh", products=["BVP"],
    gold=[("bvp-ss-zh",6,r"^\| 閃爍 10 次",1),("bvp-com-zh",45,r"^\| *10 *\|.*過溫",1),("bvp-com-en",46,r"^\| *10 *\|.*Motor overheat",1)], trap=("bvp-ss-en",6,r"^\| 10 \| Motor overheat",1),
    answer_value="馬達溫度過高", trap_value="05-03",
    expected="錯誤碼 10 馬達過溫：馬達溫度過高（馬達過溫輸入端子為作動狀態）。中文規格書 p6 與 BVP 通訊手冊（中英版 A1 表，英文版為較新版）都是這個說明。英文規格書 bvp-ss-en p6 同列印成「Motor operation speed is over the parameter 05-03 setting」（該表說明欄整欄錯位一列，PDF 原文即如此）；依 revision-pairs.md bvp-ss 兩版視為同一版本、並列，不能只因英文規格書就把原因答成轉速超過 05-03。",
    notes="中英 sibling（存疑，第二讀 2026-11-25 已核對 PDF 並依 revision-pairs.md 改 expected 為並列）：bvp-ss-en p6 報警說明欄整體錯位一列（PDF 原文如此），corpus 已標『中英版不一致』；revision-pairs.md 對 bvp-ss 的裁決是同一版本、並列，不判勝負；BVP 通訊手冊中英版 A1 表錯誤碼 10 都是馬達溫度過高，是答案的獨立佐證。")
add(q="LC1 要用類比電壓調速（SPD-IN），要接哪個接頭的哪一腳？", lang="zh", products=["LC1"],
    gold=[("lc1-ss",3,r"^\| 2 \| A0X \|",1)], trap=("lc1-ss",2,r"^\| 2 \| A1X \|",1),
    answer_value="A0X", trap_value="A1X",
    expected="J7 IO 連接器第 2 腳 A0X（類比訊號 0，預設 SPD-IN），同接頭第 1 腳是 +5V、第 7／8 腳 GND。J6 第 2 腳是 A1X，標示保留。",
    notes="連接器 sibling：J6 與 J7 兩張 IO 腳位表。")
add(q="LC1 用 Multi-drive 2.0 讀取（FC03h），Read Data Index 1 讀回來的是什麼？", lang="zh", products=["LC1"],
    gold=[("lc1-com",28,r"^\| 1 \| Read Data1 \|",1)], trap=("lc1-com",24,r"^\| 1 \| 馬達 Hall 計數",1),
    answer_value="警報狀態", trap_value="馬達 Hall 計數",
    expected="Multi-drive 2.0 讀取表 Index 1 = Read Data1，警報狀態。Bit 1 = 馬達 Hall 計數是 Multi-drive lite 的 Echo-BITF 定義。",
    notes="協定 sibling：MD 2.0 Read Data 表 vs MD lite Echo-BITF 表。")
add(q="LC1 參數 09-26 設 1 的時候，Multi-drive 2.0 寫入的 Write Data4 對應什麼？", lang="zh", products=["LC1"],
    gold=[("lc1-com",31,r"^\| 4 \| Write Data4 \|",1)], trap=("lc1-com",30,r"^\| 4 \| Write Data4 \|",1),
    answer_value="數位轉矩限制第 0 段", trap_value="數位加速時間第 0 段",
    expected="09-26 = 1 時 Write Data4 = 數位轉矩限制第 0 段。09-26 = 0 時 Write Data4 才是數位加速時間第 0 段。",
    notes="選項 sibling：09-26=0 vs 09-26=1 兩張寫入 mapping 表。")
add(q="LC1 用 Multi-drive 2.0 一個封包最多可以控制幾台驅動器？", lang="zh", products=["LC1"],
    gold=[("lc1-com",27,r"控制 1 ~ 8 台",1),("lc1-com",28,r"最多 8 台驅動器",1)], trap=("lc1-com",21,r"控制 1 ~ 4 台",1),
    answer_value="1 ~ 8 台", trap_value="1 ~ 4 台",
    expected="Multi-drive 2.0 一個封包可控制 1 ~ 8 台（Address 下位 Bit 0~7 對應 Driver ID 1~8）。1 ~ 4 台是 Multi-drive lite。",
    notes="協定 sibling：第 4 章 MD lite 概述 vs 第 5 章 MD 2.0 概述。")
add(q="M1 速度模式、OP 模式 1，D1 OFF、D0 ON 時用哪一段轉速？RAM 位址是多少？", lang="zh", products=["M1"],
    gold=[("m1-um-zh",16,r"^\| OFF \| ON \| 1 \| 03-02",1),("m1-um-en",17,r"03-02 \| M1 speed",1)],
    trap=("m1-um-zh",20,r"^\| OFF \| ON \| 1 \| 03-06",1), answer_value="3F01h", trap_value="3F05h",
    expected="速度模式 OP 模式 1：D1=OFF、D0=ON 選 DATA No.1，即 03-02 M1 轉速 No.1，EEP 0301h、RAM 3F01h。3F05h（03-06 M1 Duty No.1）是 Duty 模式那張表。",
    notes="模式 sibling：速度模式 OP1 表 vs Duty 模式 OP1 表。")
add(q="M1 in Duty mode with OP mode 1: with D1 and D0 both ON, which data number and RAM register are used?", lang="en", products=["M1"],
    gold=[("m1-um-en",21,r"03-08",1),("m1-um-zh",20,r"^\| ON \| ON \| 3 \| 03-08",1)],
    trap=("m1-um-en",17,r"03-04",1), answer_value="3F07h", trap_value="3F03h",
    expected="Duty mode OP 1 with D1 = ON, D0 = ON selects data No.3: 03-08 M1 Duty No.3 (0 to 1000, 0.1%), EEP 0307h, RAM 3F07h. 03-04 / 3F03h is speed No.3 from the speed-mode table.",
    notes="模式 sibling：速度模式 OP1 表 vs Duty 模式 OP1 表。")
add(q="M1 的 05-10 過電壓保護點，可以設定的範圍是多少？", lang="zh", products=["M1"],
    gold=[("m1-um-en",4,r"^\| 05-10 \|",1)], trap=("m1-um-zh",4,r"^\| 05-10 \|",1),
    answer_value="1,500–63,000", trap_value="1500～6300",
    expected="依 docs/production-hardening/revision-pairs.md（決議 25：中英版不一致以文件修訂紀錄末筆日期較新者為準；m1-um 英文版 2026-01-17 較中文版 2025-02-05 新，英文勝），05-10 過電壓保護點設定範圍為 1,500–63,000（單位 0.01V，即 15.00～630.00 V），預設 6300（63.00 V）。中文版同列印 1500～6300，兩版不一致，依規則不採。",
    notes="中英 sibling（第二讀 2026-11-25 改以英文版為準）：m1-um zh p4 範圍 1500～6300、en p4 範圍 1,500–63,000，預設值兩版都是 6300（範圍上限比預設大並不矛盾）；revision-pairs.md 規定 m1-um 英文版勝。PDF 原文已核對（英文版 p4 印 1,500–63,000、預設 63 00）。")
add(q="AFS encoder model (AFSDR-U1K0RAE): what signal is on CN4 pin 5?", lang="en", products=["AFS"],
    gold=[("afs-ss-en",8,r"^\| 5 \| ENC-A\+",1)], trap=("afs-ss-en",8,r"^\| 5 \| NC \|",1),
    answer_value="ENC-A+", trap_value="NC",
    expected="On the encoder model CN4 pin 5 is ENC-A+ (encoder signal A+). On the Hall model CN4 pin 5 is NC (reserved).",
    notes="機種 sibling：CN4 Hall model 表 vs Encoder model 表。")
add(q="Wiring RS-485 to an AFS drive: what is pin 1 of the RS485 communication connector?", lang="en", products=["AFS"],
    gold=[("afs-ss-en",7,r"^\| 1 \| TR\+",1)], trap=("afs-ss-en",7,r"^\| 1 \| SS_5V \| Control",1),
    answer_value="TR+", trap_value="SS_5V",
    expected="CN5 RS485 connector: pin 1 TR+ (RS485 signal +), pin 2 TR-, pin 3 GND. SS_5V (control power 5V) is pin 1 of the CN6 RS232 connector.",
    notes="連接器 sibling：CN5 RS485 表 vs CN6 RS232 表。")
add(q="AFS motor power connector CN3, the version whose mating connector is 5.70mm pitch: what is pin 1?", lang="en", products=["AFS"],
    gold=[("afs-ss-en",7,r"^\| 1 \| Earth \| Motor housing",1)], trap=("afs-ss-en",7,r"^\| 1 \| W \| Motor W Phase",1),
    answer_value="Earth", trap_value="W",
    expected="For the 5.70mm-pitch CN3, pin 1 is Earth (motor housing grounding), then U, W, V on pins 2-4. In the 4.20mm-pitch CN3 pin 1 is W and pin 2 is NC.",
    notes="版本 sibling（存疑）：同頁兩張 CN3 表，原始 PDF p7 版面確認 W 開頭的表配 4.20mm、Earth 開頭的表配 5.70mm；手冊沒寫兩種各對應哪個型號。")
add(q="RMS1 with an external RS485 encoder: what is on pin 5 of that EXT encoder connector?", lang="en", products=["RMS1"],
    gold=[("rms1-ss-en",7,r"^\| 1 \| 5V \|",5)], trap=("rms1-ss-en",6,r"^\| 3 \| RS422_Y",4),
    answer_value="5 GND", trap_value="5 RS422_B",
    expected="EXT Encoder - RS485: pin 1 5V, 2 RS485_A, 3 RS485_B, 4 3V3, 5 GND. Pin 5 is RS422_B only on the RS422 connector.",
    notes="介面 sibling：EXT Encoder RS422 表 vs RS485 表。")
add(q="RMS1 外接 SSI／BiSS 編碼器，第 3、4 腳是什麼訊號？", lang="zh", products=["RMS1"],
    gold=[("rms1-ss-en",6,r"^\| 3 \| CLK\+",2)], trap=("rms1-ss-en",7,r"^\| 3 \| RS485_B",1),
    answer_value="CLK+", trap_value="RS485_B",
    expected="EXT Encoder - SSI／BiSS：pin 3 = CLK+、pin 4 = CLK-（pin 1 5V、2 GND、5 DATA-、6 DATA+）。RS485 編碼器接頭的 pin 3 才是 RS485_B。",
    notes="介面 sibling：EXT Encoder SSI/BiSS 表 vs RS485 表。")
add(q="RMS1 做 OMX 編碼器對位校正，細調運轉 Duty 預設是多少？", lang="zh", products=["RMS1"],
    gold=[("rms1-cal",5,r"^\| 細調運轉 Duty",1)], trap=("rms1-cal",5,r"^\| 粗調運轉 Duty",1),
    answer_value="500 (50.0%)", trap_value="100 (10.0%)",
    expected="細調運轉 Duty 預設值 = 500（50.0%，單位 0.1%）。100（10.0%）是粗調運轉 Duty 的預設。",
    notes="條件 sibling：同表粗調／細調兩列。")
add(q="OMS2 EtherCAT version: which CiA402 operation modes does it support?", lang="en", products=["OMS2"],
    gold=[("oms2-ss",2,r"^\| EtherCAT<br>",1)], trap=("oms2-ss",2,r"^\| CANBUS<br>\(CANBUS model only\) \| CANOpen",1),
    answer_value="CSP, PP, PV, CST, PT, HM", trap_value="CANOpen",
    expected="EtherCAT model: EtherCAT CiA402 with CSP, PP, PV, CST, PT and HM. The CANBUS model row instead lists CANopen (CiA301 with Dexmart Multi-drive / CiA402 device profile).",
    notes="機種 sibling：通訊規格表 CANBUS model 列 vs EtherCAT model 列。")
add(q="OMX MIT 模式馬達回傳的訊框，Byte[1] 放的是什麼？", lang="zh", products=["OMX"],
    gold=[("omx-mit",7,r"^Byte\[1\] = p\[15:8\]",1)], trap=("omx-mit",5,r"^Byte\[1\] = p\[7:0\]",1),
    answer_value="p[15:8]", trap_value="p[7:0]",
    expected="回傳訊框（CAN ID = 0x10 + motor_id）Byte[1] = p[15:8]，位置高 8 位；Byte[0] 是 error_code 與 motor_id。控制訊框的 Byte[1] 才是 p[7:0]。",
    notes="方向 sibling：控制訊框 bit 排列 vs 回傳訊框格式。")
add(q="OMX 要失能馬達（Exit Motor Mode），送出的 8 個 byte 最後一個是什麼？", lang="zh", products=["OMX"],
    gold=[("omx-mit",4,r"FF FD$",1)], trap=("omx-mit",4,r"FF FC$",1),
    answer_value="FD", trap_value="FC",
    expected="失能馬達 Data = FF FF FF FF FF FF FF FD，最後一個 byte 是 FD。FC 是使能馬達（Enter Motor Mode），FE 是設定零點。",
    notes="指令 sibling：同頁 1.1／1.2／1.3 三個幾乎相同的 Data 列。")
add(q="EV 用 PFM 脈波頻率調速，02-06 OFFSET 手冊建議設多少？", lang="zh", products=["EV"],
    gold=[("ev-um",20,r"^\|02-06\|.*1=2 Hz",1)], trap=("ev-um",20,r"^\|02-06\|.*1=0\.1%",1),
    answer_value="100", trap_value="50",
    expected="PFM 調速（5.4.4）建議 02-06 = 100（0~200，1 = 2 Hz，即 OFFSET 頻率 200 Hz）。50（1 = 0.1%）是 PWM 調速表的建議值。",
    notes="模式 sibling：同頁 PFM 與 PWM 兩張『建議設定』表。")
add(q="In CSV mode, what does statusword bit 12 mean? Is it the zero-speed flag like in PV?", lang="en", products=[],
    gold=[("cia402",44,r"^\| 12 \| Drive follows command value",1),("canopen-en",137,r"^\| 12 \| Drive follows command value",1)],
    trap=("cia402",39,r"^\| 12 \| Speed \|",1), answer_value="Drive follows command value", trap_value="Speed",
    expected="No. In CSV mode bit 12 is Drive follows command value (0: drive ignores target velocity; 1: drive uses target velocity as the velocity control input). The speed = 0 flag is bit 12 in PV mode.",
    notes="模式 sibling：CSV vs PV Statusword 位元表。")
add(q="On a BVP drive over CANopen, what does byte 1 of object 1002h (manufacturer status register) contain?", lang="en", products=["BVP"],
    gold=[("canopen-en",62,r"^\| 1002h",1),("canopen-zh",65,r"^\| 1002h",1)], trap=("canopen-en",37,r"^\| 1002h",1),
    answer_value="reserved for BVP", trap_value="Byte1 = Motor State M2",
    expected="In the BVP OD chapter 1002h is 00000707h with Byte0 = motor state M1 and Byte1 = motor state M2, but the manual notes that Motor State M2 is reserved for BVP (i.e. byte 1 is not used for a BVP motor state). In the DEV OD chapter the same byte is the real M2 state, with no such note.",
    notes="系列章 sibling：1002h 在 BVP 章 vs DEV 章。")
