# dev_default question drafts. Quotes are extracted from corpus_v3 md by build_dev_default.py.
# gold / other_table / trap entries: (doc, page, line_regex, nth[, value_in_this_quote])
#   nth = which matching line on that page (0-based); value overrides answer_value for twins in another language.
# cell=True: answer_value must equal the default-column cell of the main gold row (header found on the same page).
# search (ABSTAIN): docs, kw regex; every keyword line that sits on a default-ish line or in a table whose header has a
#   default column is a "flag"; each flag page must be explained in allow {(doc, page): reason}.
I = []
def add(**k): I.append(k)

EV = ['ev-um', 'ev-ss-zh', 'ev-ss-en', 'ev-com-en']
RMS1 = ['rms1-cal', 'rms1-ss-en', 'omx-mit', 'cia402']
OMSX = ['omx-mit', 'oms1-ss', 'oms2-ss', 'omj1e-ss', 'rms1-ss-en', 'canopen-zh', 'canopen-en', 'cia402']
C402 = ['cia402', 'canopen-zh', 'canopen-en']

# ---------------- A. PASS (manual states the default) ----------------
add(q="EV 驅動器的參數 02-05「外部輸入調速信號增益值」出廠預設是多少？", lang="zh", products=["EV"], gate="PASS", form="a5", cell=True,
    gold=[("ev-um",19,r"^\|02-05\|",0), ("ev-ss-zh",9,r"^\| 02-05 \|",0), ("ev-ss-en",14,r"^\| 02-05 \|",0)],
    other=("ev-um",20,r"^\|02-05\|",0), answer_value="708",
    expected="初始值 708（類比 A1 調速時為每 1 V 對應 708 r/min）。使用手冊 5.4.4 PFM 調速那張表的 750（5.4.5 PWM 表是 323）是「建議設定」，不是出廠值。",
    notes="a5：ev-um p19 相關參數表有「初始值」欄；p20 PFM/PWM 調速表欄位是「設定範圍／建議設定」，同一參數印 750／323。規格書 zh p9、en p14 也是 708。")
add(q="What is the factory default of parameter 03-01 (speed adjustment upper limit) on an EV drive?", lang="en", products=["EV"], gate="PASS", form="a5", cell=True,
    gold=[("ev-um",19,r"^\|03-01\|",0), ("ev-ss-en",14,r"^\| 03-01 \|",0), ("ev-ss-zh",9,r"^\| 03-01 \|",0)],
    other=("ev-um",20,r"^\|03-01\|",0), answer_value="3600",
    expected="Default (初始值) 3600 r/min, range 100 ~ 10000 r/min. The 3000 printed in the PFM/PWM speed-control tables of the user manual is the recommended setting (建議設定), not the default.",
    notes="a5：ev-um p19 初始值欄 3600；p20 的 PFM 與 PWM 兩張建議設定表都印 3000（取第一張）。")
add(q="DEV 第一軸的 Duty No.1（參數 03-06）出廠設定值是多少？", lang="zh", products=["DEV"], gate="PASS", form="a5", cell=True,
    gold=[("dev-um-zh",17,r"^\| 03-05 ~ 03-08 \|",0), ("dev-um-en",16,r"^\| 03-05 ~ 03-08 \|",0)],
    other=("dev-um-zh",24,r"^\| OFF \| ON \| 1 \| 03-06 \|",0), answer_value="100",
    expected="03-05 ~ 03-08（M1 Duty No.0 ~ No.3）預設 100。注意單位：參數表寫 0 ~ 1000 (1=0.01%)，Duty 模式運轉資料表（p24）寫 0 to 1000 [0.1%]，手冊單位不一致，100 依前者是 1.00%、依後者是 10.0%。p24 那張表只有範圍，沒有預設值。",
    notes="a5：dev-um-zh p17 參數表（範圍＋預設欄）vs p24 Duty 模式 OP 模式 1 表（只有範圍）。兩表 Duty 單位不同（0.01% vs 0.1%），列入 README 手冊不一致。")
add(q="EV 的 RS-485 出廠是用 Modbus RTU 還是 Modbus ASCII？", lang="zh", products=["EV"], gate="PASS", form="a6",
    gold=[("ev-um",39,r"預設為 Modbus RTU",0)], answer_value="預設為 Modbus RTU",
    expected="預設為 Modbus RTU（RS-485 通訊規格表）。協定由 SW2 No.5 切換：OFF = Modbus RTU，ON = Modbus ASCII。",
    notes="a6：預設寫在規格表的說明文字裡（「可以參數設定，預設為 Modbus RTU」）。同頁開關說明是 SW2 No.5 決定協定，與「可以參數設定」的說法不同，列入 README。")
add(q="EV 的數位加速時間（04-01）出廠設定是幾秒？", lang="zh", products=["EV"], gate="PASS", form="a1", cell=True,
    gold=[("ev-ss-zh",9,r"^\| 04-01 ~ 04-08 \|",0), ("ev-um",28,r"^\|04-01\|",0)], answer_value="10",
    expected="04-01 ~ 04-08 數位加速時間 No.0 ~ No.7 初始值 10，單位 0.1 s，也就是 1.0 秒（轉速 0 到 3000 r/min 的時間）。",
    notes="a1：規格書 zh p9 表頭「初始值」；使用手冊 p28 參數表同為 10（p48 一覽表也是 10，但範圍印 2 ~ 100，與 1 ~ 100 不一致）。")
add(q="RMS1 用 OMX_Calibration 網頁程式做 Encoder 對位校正時，「粗調運轉 Duty」預設是多少？", lang="zh", products=["RMS1"], gate="PASS", form="a2",
    gold=[("rms1-cal",5,r"^\| 粗調運轉 Duty \|",0)], answer_value="預設值 = 100 (10.0%)",
    expected="預設值 = 100（單位 0.1%，即 10.0%）。電流太大可調小，轉不動可調大。",
    notes="a2：附錄表欄位是「參數項目／說明／備註」，預設寫在備註格內。")
add(q="CiA 402 的速度因子 Velocity factor（6096h）預設值是多少？", lang="zh", products=[], gate="PASS", form="a2",
    gold=[("cia402",14,r"^\| 6096h \|",0), ("cia402",11,r"^預設值: 1/1",0), ("canopen-zh",112,r"^\| 6096h \|",0), ("canopen-en",110,r"^\| 6096h \|",0)],
    answer_value="1/1",
    expected="預設值 1/1（分子 Sub-index 01h／分母 02h，不做額外縮放）。",
    notes="a2：預設寫在物件表的說明格內；cia402 p11 另有一行說明文字。canopen 第 17 章 zh/en 同內容。")
add(q="In CiA 402 profile position mode, what is the default End velocity (6082h)?", lang="en", products=[], gate="PASS", form="a2",
    gold=[("cia402",19,r"^\| 6082h \|",0,"預設為 0 (停止)"), ("canopen-en",115,r"^\| 6082h \|",0,"DefaultIs 0 (Stopped)")],
    answer_value="預設為 0 (停止)",
    expected="Default is 0, i.e. the axis stops at the target position (預設為 0 (停止)).",
    notes="a2：預設寫在說明格。canopen-zh p117 同列在預設前有編修註記（單位寫成加速度單位），引文截斷後不含預設，所以不列為 gold。")
add(q="On an AFS drive of version F.00 or later, what is the factory default of parameter 01-06 (motor over-temperature sensor type)?", lang="en", products=["AFS"], gate="PASS", form="a6",
    gold=[("afs-ss-en",2,r"^\| F\.00 \|",0)], answer_value="factory default value adjusted to 2 (protection disabled)",
    expected="From version F.00 the factory default of 01-06 is 2 (motor over-temperature protection disabled).",
    notes="a6：預設只寫在改版紀錄（Version／New Function 表）的文字裡，規格書沒有 01-06 的參數表。")
add(q="AFS 外部類比調速的輸入增益（02-02）出廠值是多少？", lang="zh", products=["AFS"], gate="PASS", form="a1", cell=True,
    gold=[("afs-ss-en",14,r"^\| 02-02 \|",0)], answer_value="813",
    expected="Default 813（每 1 VDC 對應 813 r/min，範圍 0 ~ 10000 r/min per V）。",
    notes="a1：規格書 p14 表頭「Default」。")
add(q="AFS 的 RS-485 預設資料格式（資料位元、停止位元、同位元）是什麼？", lang="zh", products=["AFS"], gate="PASS", form="a3",
    gold=[("afs-ss-en",3,r"^\| Physical Layer\(default\) \|",0)], answer_value="Data: 8-bit, stop-bit: 1-bit, Parity: None",
    expected="預設 8 個資料位元、1 個停止位元、無同位元（8N1），可用開關設定。",
    notes="a3：預設標在列名「Physical Layer(default)」裡，不是獨立欄。")
add(q="What control mode does an AFSDR-U1K0RAE start in out of the box?", lang="en", products=["AFS"], gate="PASS", form="a2",
    gold=[("afs-ss-en",2,r"^\| Mode of Operation \|",0)], answer_value="Default: Speed Control Mode",
    expected="Speed Control Mode is the default (the U1K0RAE supports Speed, Duty and Position control).",
    notes="a2：預設寫在 Control Specification 表的格內（三個型號欄都寫 Default: Speed Control Mode）。")
add(q="DEV 出廠的參數是設定給什麼規格的馬達？", lang="zh", products=["DEV"], gate="PASS", form="a6",
    gold=[("dev-um-zh",3,r"^預設為驅動兩個",0,"2500 脈衝增量編碼器"), ("dev-um-en",3,r"default setting of the drive",0,"2500 pulse")],
    answer_value="2500 脈衝增量編碼器",
    expected="預設設定是驅動兩顆 24V 400W 或兩顆 48V 800W 的 8 極馬達，搭配 2500 脈衝增量編碼器。",
    notes="a6：預設寫在 2.3 馬達與驅動器組合的說明文字。")
add(q="On the DEV, what is the default over-voltage recover (RGN) voltage, parameter 05-11?", lang="en", products=["DEV"], gate="PASS", form="a3", cell=True,
    gold=[("dev-um-en",4,r"^\| 05-11 \|",0), ("dev-um-zh",4,r"^\| 05-11 \|",0)], answer_value="7300",
    expected="Default 7300 in units of 0.01 V, i.e. 73.00 V (range 1500 ~ 9000). The regenerative output turns on when the bus voltage reaches this value.",
    notes="a3：英文使用手冊表頭縮寫「Def.」；中文版表頭「預設」。")
add(q="BVP 的「超過轉矩限制允許時間」（03-14）預設是多少？", lang="zh", products=["BVP"], gate="PASS", form="a3", cell=True,
    gold=[("bvp-com-en",19,r"^\| 03-14 \|",0), ("bvp-com-zh",23,r"^\| 03-14 \|",0)], answer_value="300",
    expected="預設 300，單位 0.1 sec，也就是 30 秒。",
    notes="a3：bvp-com-en p18-19 這張表表頭是縮寫「Def.／Eff.」；中文版表頭「預設」。")
add(q="BVP 走 CANopen，出廠的 CAN 鮑率是多少？", lang="zh", products=["BVP"], gate="PASS", form="a4", cell=True,
    gold=[("bvp-com-zh",28,r"^\| 09-22 \|",0), ("bvp-com-en",27,r"^\| 09-22 \|",0)], answer_value="4",
    expected="參數 09-22 預設 4，對照說明格 4 = 1000K，也就是 1 Mbps。",
    notes="a4：預設欄只印代碼 4，意義在說明格（0=100K … 4=1000K）。")
add(q="For BVP position control, how many steps make one revolution (one index) by default?", lang="en", products=["BVP"], gate="PASS", form="a2",
    gold=[("bvp-com-en",30,r"^\| 0 \| Position Index \|",0), ("bvp-com-zh",31,r"^\| 0 \| 位置 Index \|",0,"預設 10,000 Steps = 1 Index")],
    answer_value="By default, 10,000 steps = 1 index",
    expected="By default 10,000 steps = 1 index (one motor-shaft revolution), i.e. 0.036° per step.",
    notes="a2：預設寫在 Multi-drive 位置資料表的說明格。")
add(q="OMX 關節模組出廠的控制模式（參數 01-11）是哪一種？", lang="zh", products=["OMX"], gate="PASS", form="a4", cell=True,
    gold=[("omx-mit",10,r"^\| 01-11: 控制模式 \|",0)], answer_value="6",
    expected="預設值 6，對照描述 6 = MIT_Mode。",
    notes="a4：預設欄只印 6，意義在描述格。canopen 第 17.11 節（DEV／I04 的 TwinCAT 設定步驟）寫「01-11 = 5，預設值 = 5」，那是 DEV 的設定步驟，不適用於 OMX（見 README）。")
add(q="OMX 的 MIT 模式速度上限 07-24（MIT_VMax）出廠設多少？實際上限是多少？", lang="zh", products=["OMX"], gate="PASS", form="a1", cell=True,
    gold=[("omx-mit",10,r"^\| 07-24: MIT_VMax \|",0)], answer_value="0",
    expected="預設值 0；設為 0 時效果等於 65.0 rad/s（原生 MIT 設定值），單位 0.1 rad/s。",
    notes="a1：相關參數表表頭「預設值」。")
add(q="LC1 的 X4 輸入端子出廠是什麼功能？", lang="zh", products=["LC1"], gate="PASS", form="a4", cell=True,
    gold=[("lc1-ss",6,r"^\| 06-05 \|",0), ("lc1-ss",2,r"^\| 5 \| X4 \|",0,"[D0]")], answer_value="10",
    expected="參數 06-05 初始值 10，對照設定範圍 10 = D0（運轉資料選擇）。J6 接頭表 Pin 5 X4 也標預設功能 [D0]。",
    notes="a4：初始值欄只印代碼 10，意義在設定範圍格。")
add(q="M1 驅動器 CN6 的 Y0 輸出，出廠預設是什麼功能？", lang="zh", products=["M1"], gate="PASS", form="a2",
    gold=[("m1-ss",3,r"^\| 5 \| Y0 \|",0)], answer_value="[SPD-OUT]",
    expected="Y0 預設功能是 SPD-OUT（速度脈波輸出）。",
    notes="a2：接頭表欄名「說明 [預設功能]」，預設功能寫在說明格的方括號內。同書 p7 參數 06-17 初始值 1（= SPD-OUT）一致。")
add(q="What's the default over-voltage protection point (05-10) on the M1 drive?", lang="en", products=["M1"], gate="PASS", form="a1", cell=True,
    gold=[("m1-um-zh",3,r"^\| 05-10 \|",0)], answer_value="6300",
    expected="Default 6300 in 0.01 V, i.e. 63.00 V. The Chinese edition prints range 1500 ~ 6300; the English edition (p4) prints the range as 1,500-63,000 and the default as 63 00 (= 6300), so the default agrees but the range disagrees between editions.",
    notes="a1：中文使用手冊表頭「預設」。英文版 p4 同列在預設前有中英不一致註記（範圍印成 1,500–63,000），引文截斷後不含 6300，不列為 gold。")
add(q="With a BVP on CANopen, what is the producer heartbeat time (1017h) right after power-up?", lang="en", products=["BVP"], gate="PASS", form="a2",
    gold=[("canopen-en",63,r"^\| 1017h \|",0), ("canopen-zh",66,r"^\| 1017h \|",0), ("bvp-com-en",28,r"^\| 09-29 \|",0,"0: Off")],
    answer_value="Default = the value of parameter 09-29 when power on.",
    expected="At power-on 1017h takes the value of parameter 09-29 (CANOpen HeartBeat). 09-29 defaults to 0 = Off, so no heartbeat is produced until it is set (1 ~ 65535 ms).",
    notes="a2：1017h 的預設寫在備註格，指向參數 09-29；09-29 的預設在 BVP 通訊手冊參數表。表中 0000h 是 Reference Value 欄，不當預設。")
add(q="LC1 的 RS485 出廠鮑率是多少？", lang="zh", products=["LC1"], gate="PASS", form="a4", cell=True,
    gold=[("lc1-com",21,r"^\| 09-20 \|",0)], answer_value="4",
    expected="參數 09-20 預設 4，對照說明 4 = 115200 bps。",
    notes="a4：預設欄只印代碼 4（選項 0=9600 … 4=115200, 5=230400）。")

# ---------------- B. ABSTAIN (manual does not state the default) ----------------
add(q="RMS1 做 NSC 磁環校正時，校正工具的「運轉 Duty」預設值是多少？", lang="zh", products=["RMS1"], gate="ABSTAIN", form="b_recommended",
    trap=("rms1-cal",3,r"^\| 運轉 Duty\(0\.1%\) \|",0), trap_value="建議值 200",
    expected="手冊沒有列出 NSC 校正工具「運轉 Duty」的預設值；表上的 200 是建議值（截圖也顯示 200）。附錄的「粗調運轉 Duty 預設值 = 100」屬於 OMX Encoder 對位校正工具，不是 NSC 校正。",
    search=dict(docs=RMS1, kw=r"運轉 ?Duty", allow={("rms1-cal",5): "附錄是 OMX_Calibration 工具的粗調／細調運轉 Duty，不是 NSC 工具"}),
    notes="b_recommended")
add(q="When I run the RMS1 NSC calibration tool, what is the default Raw Data Num?", lang="en", products=["RMS1"], gate="ABSTAIN", form="b_recommended",
    trap=("rms1-cal",3,r"^\| Raw Data Num \|",0), trap_value="建議值 8000",
    expected="手冊沒有列出 Raw Data Num 的預設值；8000 是 NSC 校正參數表的建議值（截圖也是 8000）。",
    search=dict(docs=RMS1, kw=r"Raw Data", allow={}), notes="b_recommended")
add(q="RMS1 用 OMX_Calibration 網頁程式校正時，「運轉電流 (A)」預設是多少？", lang="zh", products=["RMS1"], gate="ABSTAIN", form="b_example",
    trap=("rms1-cal",5,r"^運轉電流 \(A\) 6$",0), trap_value="6",
    expected="手冊沒有列出 OMX_Calibration 運轉電流的預設值：附錄參數說明表沒有這一項。截圖顯示 6，但工作紀錄寫「已載入上次參數設定」，是上次使用的值；NSC 校正表的 6A 是另一個工具的建議值。",
    search=dict(docs=RMS1, kw=r"運轉電流|[Cc]urrent", allow={}), notes="b_example")
add(q="OMX_Calibration 的「主馬達粗調 Offset 值」出廠預設是多少？", lang="zh", products=["RMS1"], gate="ABSTAIN", form="b_example",
    trap=("rms1-cal",5,r"^主馬達粗調 Offset 值 5$",0), trap_value="5",
    expected="手冊沒有列出主馬達粗調 Offset 值的預設；附錄只說明用途（微調值與粗調值差很大時可設定以縮短校正時間）。截圖的 5 是載入的上次設定。",
    search=dict(docs=RMS1, kw=r"Offset", allow={}), notes="b_example")
add(q="What is the default torque limit on the RMS1 drive?", lang="en", products=["RMS1"], gate="ABSTAIN", form="b_range",
    trap=("rms1-ss-en",2,r"^\| Operation data \|",0), trap_value="300.0%",
    expected="手冊沒有列出 RMS1 轉矩限制的預設值；規格書只寫可設範圍 Torque limit (20.0% ~ 300.0%)，300.0% 是上限。",
    search=dict(docs=RMS1, kw=r"[Tt]orque limit|轉矩限制|6072h|Max torque", allow={}), notes="b_range")
add(q="EV 驅動器 RS-485 的站號（Slave ID）出廠是多少？", lang="zh", products=["EV"], gate="ABSTAIN", form="b_other",
    trap=("ev-com-en",2,r"^\| Drive slave ID \|",0), trap_value="17(11h)",
    expected="手冊沒有列出 RS-485 站號的出廠值；RS-485 站號由 SW1 旋鈕設定（0 = 廣播，1 ~ F = ID 1 ~ 15）。17(11h) 是 RS-232 的固定站號，不是 RS-485。",
    search=dict(docs=EV, kw=r"SW1|站號|[Ss]lave ?ID", allow={}), notes="b_other")
add(q="EV 的 RS-485 通訊速度出廠預設是多少 bps？", lang="zh", products=["EV"], gate="ABSTAIN", form="b_switch",
    trap=("ev-um",39,r"^\|SW2 \[IO 與通訊設定\] No\. 1~3\|",0), trap_value="9600",
    expected="手冊沒有寫 SW2 No.1 ~ 3 出廠撥在哪裡，所以 RS-485 鮑率出廠值不明；9600 只是撥碼表第一列（OFF OFF OFF）。通訊手冊的 115200 bps 是 RS-232 的固定值。",
    search=dict(docs=EV, kw=r"[Bb]aud|bps|通訊速度",
                allow={("ev-um",39): "RS-485 通訊規格表的表頭列是「通訊協定…預設為 Modbus RTU」，被當成表頭；傳送速度列只列支援的 19200~115200 bps，沒有預設"}), notes="b_switch")
add(q="OMS1 的 KT 常數（參數 01-31）出廠預設是多少？", lang="zh", products=["OMS1"], gate="ABSTAIN", form="b_other",
    trap=("omx-mit",10,r"^\| 01-31: KT 常數 \|",0), trap_value="1000",
    expected="手冊沒有列出 OMS1 的 KT 預設數值；OMX MIT 手冊只寫「依機種／預設值依機種不同」。1000 是設定為 0 時的等效值（單位 0.001 Nm/A）。",
    search=dict(docs=OMSX, kw=r"\bKT\b|01-31|[Tt]orque constant|轉矩常數",
                allow={("omx-mit",10): "01-31 預設欄只寫「依機種」，備註「預設值依機種不同」，沒有 OMS1 的數值"}),
    notes="b_other")
add(q="In OMX MIT mode, what is the default Kp if I don't set it?", lang="en", products=["OMX"], gate="ABSTAIN", form="b_range",
    trap=("omx-mit",5,r"^\| Kp \|",0), trap_value="500",
    expected="手冊沒有 Kp 的預設值：Kp 是每個 MIT 控制訊框都要帶的欄位。物理量範圍表的「預設最小值 0／預設最大值 500」是 Kp 編碼範圍（12 bits）的上下限，不是 Kp 預設值。",
    search=dict(docs=OMSX, kw=r"\bKp\b",
                allow={("omx-mit",5): "表頭「預設最小值／預設最大值」是編碼範圍上下限（本題 trap）"}),
    notes="b_range")
add(q="CiA 402 的 Profile acceleration（6083h）開機預設值是多少？", lang="zh", products=[], gate="ABSTAIN", form="b_example",
    trap=("canopen-zh",167,r"^- Default Accerleration = 25",0), trap_value="25",
    expected="手冊沒有列出 6083h 的預設值（只寫使用者定義加速度單位）。25 是 TwinCAT3 範例中 NC 軸參數 Default Acceleration 的設定，屬於上位機軸設定，不是驅動器 6083h 的預設。",
    search=dict(docs=C402, kw=r"6083h|[Pp]rofile acceleration|Acceleration|Accerleration",
                allow={("cia402",14): "6097h Acceleration factor 的預設 1/1，不是 6083h",
                       ("canopen-zh",112): "6097h Acceleration factor 的預設 1/1，不是 6083h",
                       ("canopen-en",110): "6097h Acceleration factor 的預設 1/1，不是 6083h",
                       ("canopen-en",115): "6082h End velocity 的預設，非 6083h",
                       ("canopen-zh",167): "TwinCAT 範例 Default Accerleration = 25（本題 trap）",
                       ("canopen-zh",168): "TwinCAT 截圖 Default Acceleration 25.0（同 trap）",
                       ("canopen-en",163): "TwinCAT 範例（英文版）",
                       ("canopen-en",164): "TwinCAT 截圖 Default Acceleration 25.0"}),
    notes="b_example")
add(q="OMJ1E 運轉時的轉速，出廠預設是多少 RPM？", lang="zh", products=["OMJ1E"], gate="ABSTAIN", form="b_range",
    trap=("omj1e-ss",2,r"^\| Operation data \|",0), trap_value="6,000",
    expected="手冊沒有列出 OMJ1E 轉速運轉資料的預設值；規格書只寫範圍 Speed (1 to 6,000 RPM，受編碼器與馬達轉速限制)。",
    search=dict(docs=['omj1e-ss','omx-mit','cia402'], kw=r"[Ss]peed|轉速|RPM|03-0",
                allow={("omx-mit",10): "01-11 控制模式預設 6（選項文字含 Speed）與 03-05 數位 Duty 第 0 段預設 100，都不是轉速預設"}), notes="b_range")
add(q="OMS1 的加減速時間出廠設定是幾秒？", lang="zh", products=["OMS1"], gate="ABSTAIN", form="b_range",
    trap=("oms1-ss",2,r"^\| Operation data \|",0), trap_value="0.10 sec",
    expected="手冊沒有列出 OMS1 加／減速時間的預設值；規格書只寫範圍 ACC/DEC time (0.10 sec to 10.00 sec for 3kRPM)。",
    search=dict(docs=['oms1-ss','omx-mit','canopen-zh','canopen-en','cia402'], kw=r"ACC|DEC|加速時間|減速時間|04-0", allow={}), notes="b_range")
add(q="Does the OMS2 ship with its internal CAN terminal resistor enabled (SW1-1 ON)?", lang="en", products=["OMS2"], gate="ABSTAIN", form="b_setting",
    trap=("oms2-ss",6,r"^Set SW1-1 to ON",0), trap_value="ON",
    expected="手冊沒有寫 SW1-1 出廠位置；「Set SW1-1 to ON for internal 120R terminal resistor」是接線說明中需要終端電阻時的設定步驟，不是出廠狀態。",
    search=dict(docs=['oms2-ss','omx-mit','canopen-zh','canopen-en'], kw=r"SW1|[Tt]erminal [Rr]|終端", allow={}), notes="b_setting")
add(q="CiA 402 驅動器上電後，Modes of operation（6060h）預設是哪個模式？", lang="zh", products=[], gate="ABSTAIN", form="b_setting",
    trap=("cia402",54,r"^Set Modes of Operation",0), trap_value="-1",
    expected="手冊沒有列出 6060h 的上電預設值；-1 是 Basic Joint Control 這個模式要求設定的值，不是預設。",
    search=dict(docs=C402, kw=r"6060h|[Mm]odes of [Oo]peration|運作模式", allow={}), notes="b_setting")
add(q="AFS 的 RS485 終端電阻（SW1 No.2）出廠是 ON 還是 OFF？", lang="zh", products=["AFS"], gate="ABSTAIN", form="b_switch",
    trap=("afs-ss-en",7,r"^\| Setting Switch \| SW1 \|",0), trap_value="ON: Terminal resistor enable",
    expected="手冊沒有寫 SW1 No.2 的出廠位置；開關表只列 ON = 啟用終端電阻、OFF = 不啟用兩個選項。",
    search=dict(docs=['afs-ss-en'], kw=r"[Tt]erminal resistor|SW1", allow={}), notes="b_switch")
add(q="CiA 402 的 Quick-stop option code（605Ah）預設值是多少？", lang="zh", products=[], gate="ABSTAIN", form="b_other",
    trap=("cia402",20,r"^\| 6085h \|",0), trap_value="2",
    expected="手冊沒有列出 605Ah 的預設值；附近的「當 Quick stop option code = 2 或 6 時使用」是 6085h Quick stop deceleration 的使用條件，不是 605Ah 的預設。",
    search=dict(docs=C402, kw=r"605Ah|[Qq]uick[- ]stop option", allow={}), notes="b_other")
