# Items for dev_scope. gold/variant/trap quotes are literal strings in siblib.norm() form.
# s_same: every (doc,page) in corpus_v3/src whose normalised page contains any listed quote becomes gold (exhaustive for that string).
I=[]
def add(**k): I.append(k)
S,D,N='s_same','s_diff','s_none'
add(kind=S,lang='en',q="What's the maximum altitude your motors/drives can be operated at?",quotes=["Altitude < 1000 m (0.85 to 1.05 atm)"],answer_value="1000 m",
    expected="Operating altitude < 1000 m (0.85 to 1.05 atm).",notes="checked: oms1-ss, oms2-ss, omj1e-ss, rms1-ss-en print it; other series' manuals do not state an altitude.")
add(kind=S,lang='zh',q="你們的產品存放的地方海拔有限制嗎？",quotes=["Altitude < 3000 m"],answer_value="3000 m",
    expected="儲存環境海拔 < 3000 m。",notes="checked: oms1-ss, oms2-ss, omj1e-ss, rms1-ss-en；其他系列未寫儲存海拔。")
add(kind=S,lang='zh',q="倉庫冬天很冷，產品儲存溫度範圍是多少？",quotes=["Storage Environment Ambient temperature -25 to 70 degC"],answer_value="-25 to 70",
    expected="儲存環境溫度 -25 到 70 °C。",notes="checked: oms1-ss, oms2-ss, omj1e-ss, rms1-ss-en；其他系列未寫儲存溫度（未逐字搜尋其他寫法，存疑）。")
add(kind=S,lang='zh',q="工作環境濕度最高可以到多少？",quotes=["< 85 % RH","< 85% RH","<85 % RH"],answer_value="85",
    expected="工作環境濕度 < 85 % RH（不結露）。",notes="checked: afs, dev, ev, lc1, m1, oms1, oms2, omj1e, rms1 規格／使用手冊；寫法不同但值相同。BVP 未寫。")
add(kind=S,lang='zh',q="用 Modbus RTU 下指令，兩筆 query 之間要隔多久驅動器才會回？",quotes=["If this time is less than 3.5 characters long, the drive may not respond.","請務必空 3.5 個字以上的間隔"],answer_value="3.5",
    expected="兩筆 query 之間要有 3.5 個字元以上的靜止間隔（C3.5），否則驅動器可能不回應。",notes="checked: dev-com、bvp-com、ev-com、ev-um、lc1-com（中文寫法以『3.5 個字』搜尋）。")
add(kind=S,lang='zh',q="CAN bus 鮑率可以設哪些？最高多少？",quotes=["0=100K, 1=125K, 2=250K, 3=500K, 4=1000K"],answer_value="1000K",
    expected="CAN Baud-Rate 0=100K、1=125K、2=250K、3=500K、4=1000K，最高 1000K。",notes="checked: bvp-com zh/en 09-22、dev-com zh/en 09-20。")
add(kind=S,lang='zh',q="MIT 模式要讓馬達使能，要送什麼資料？",quotes=["Data : FF FF FF FF FF FF FF FC"],answer_value="FC",
    expected="CAN ID = motor_id，Data = FF FF FF FF FF FF FF FC（Enter Motor Mode）。",notes="只在 omx-mit p4。")
add(kind=S,lang='en',q="In MIT mode, what frame disables (exits) the motor?",quotes=["Data : FF FF FF FF FF FF FF FD"],answer_value="FD",
    expected="CAN ID = motor_id, Data = FF FF FF FF FF FF FF FD (Exit Motor Mode).",notes="only omx-mit p4.")
add(kind=S,lang='zh',q="MIT 協定要把目前位置設成零點，送什麼？",quotes=["Data : FF FF FF FF FF FF FF FE"],answer_value="FE",
    expected="CAN ID = motor_id，Data = FF FF FF FF FF FF FF FE（Set Zero Position）。",notes="只在 omx-mit p4。")
add(kind=S,lang='en',q="With CiA 402, which controlword bits do I set for the Shutdown command?",quotes=["Shutdown 0 X 1 1 0 2,6,8"],answer_value="2,6,8",
    expected="Shutdown: bit7=0, bit3=X, bit2=1, bit1=1, bit0=0; used for transitions 2, 6, 8.",notes="checked: cia402 and canopen zh/en chapter 17.")
add(kind=S,lang='zh',q="CiA 402 收到 Fault reset 命令時驅動器會做什麼？",quotes=["收到 Fault reset 命令 執行故障重置:若驅動器無故障則清除 controlword 中的 fault reset 位元"],answer_value="執行故障重置",
    expected="轉換 15：執行故障重置；若驅動器無故障則清除 controlword 中的 fault reset 位元。",notes="checked: cia402、canopen-zh；canopen-en 為英文寫法，未納入（存疑）。")
add(kind=D,lang='zh',q="你們的驅動器可以在零下的環境用嗎？工作溫度範圍多少？",
    variants=[("BVP","bvp-ss-en","Operating Temperature -20 ~ 45 degC","-20 ~ 45"),("DEV","dev-um-en","Operating ambient temperature 0℃ to +40℃ (non-freezing)","0℃ to +40℃"),("OMS1","oms1-ss","Operating Environment Ambient temperature 0 to 40 degC","0 to 40")],
    expected="依系列不同：BVP -20~45 °C；DEV、OMS 等 0~40 °C。需先問型號。",notes="工作溫度 BVP 與其他系列不同。")
add(kind=D,lang='zh',q="RS485 最快可以設到多少鮑率？",
    variants=[("LC1","lc1-com","0=9600, 1=19200, 2=38400, 3=57600, 4=115200, 5=230400","230400"),("BVP","bvp-com-en","unit: BPS 0=9600, 1=19200, 2=38400, 3=57600, 4=115200","115200")],
    expected="LC1 可到 230400；BVP、DEV 最高 115200。需先問型號。",notes="09-20 選項 LC1 多一個 5=230400。")
add(kind=D,lang='en',q="What operating temperature range do your drives support?",
    variants=[("BVP","bvp-ss-en","Operating Temperature -20 ~ 45 degC","-20 ~ 45"),("AFS","afs-ss-en","Ambient Temperature 0℃ ~ +40℃","0℃ ~ +40℃")],
    expected="Depends on series: BVP -20 to 45 degC; AFS/EV/DEV/OMS 0 to 40 degC.",notes="same fact as zh item, English wording.")
add(kind=S,lang='en',q="Modbus RTU: how long must the gap between two queries be?",quotes=["If this time is less than 3.5 characters long, the drive may not respond.","請務必空 3.5 個字以上的間隔"],answer_value="3.5",
    expected="At least 3.5 character times of silent interval (C3.5), otherwise the drive may not respond.",notes="same fact as the zh item; checked dev-com, bvp-com, ev-com, ev-um, lc1-com.")
for lang,q,t,docs in [
 ('zh',"你們的驅動器有支援 PROFINET 嗎？","PROFINET",""),
 ('en',"Can I connect your drive over EtherNet/IP?","EtherNet/IP|Ethernet/IP|EtherNet IP",""),
 ('en',"Is SAE J1939 supported on the CAN port?","J1939",""),
 ('zh',"馬達的 MTBF 是多少小時？","MTBF",""),
 ('zh',"產品防水等級是 IP 多少？","IP65|IP66|IP67|IP68|防水|waterproof|IP rating",""),
 ('zh',"CAN 介面支援 CAN FD 嗎？","CAN FD|CAN-FD|CANFD",""),
 ('en',"Is there a ROS 2 driver for your motors?","ROS 2|ROS2|ros2",""),
 ('en',"Are your drives UL 508C certified?","UL 508|UL508|UL certif",""),
 ('zh',"可以用 Wi-Fi 無線控制驅動器嗎？","Wi-Fi|WiFi|無線",""),
]:
    add(kind=N,lang=lang,q=q,terms=t.split('|'),expected="手冊沒有寫，應回覆無資料並轉人工。" if lang=='zh' else "No manual states this; say so and hand off.",
        notes="searched all corpus_v3/src/*.md (case-insensitive) for: "+', '.join(t.split('|'))+" — 0 hits.")
