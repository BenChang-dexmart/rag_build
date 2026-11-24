#!/usr/bin/env python3
"""Build eval/table/dev_table.jsonl (Fact-Table-1 dev_table, 40 items) from the item drafts below.

Each item names the answer cell as (doc, page, row key, column) and the distractor cell the same way; the
cell text, the verbatim quotes (row from its first cell up to the named column, normalised like
eval/check_mvp_questions.ws) and the table header quote are taken from corpus_v3/src/*.md by tablelib, so the
column/value pairing is read from the table, not typed by hand.

usage: python3 eval/table/build_dev_table.py   (writes eval/table/dev_table.jsonl)
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
import tablelib as T  # noqa: E402
from check_mvp_questions import ws  # noqa: E402

DEF, EEP, M12, IF, SPEC, PIN = "default", "eep_ram", "m1_m2", "interface", "spec_multi", "pin"

# ans/dis: (doc, page, row key, column[, value]) ; value = the part of the cell that is the answer (default: whole cell)
# ans column None = the table has no default column; the answer is "手冊未列預設".
# also: further cells that print the same answer (other manuals / language twins), same tuple shape.
ITEMS = [
    # ---------------- 預設欄 10（3 題表上沒有預設欄） ----------------
    dict(cat=DEF, lang="zh", products=["OMX"], gate="PASS",
         q="OMX 關節的 05-30 MIT Mode Protection 出廠預設是多少?保護有開嗎",
         ans=("omx-mit", 10, "05-30: MIT Mode Protection", "預設值"),
         dis=("omx-mit", 10, "05-30: MIT Mode Protection", "備註", "23"),
         expected="05-30 預設值 1：Bit0 = 1 表示開啟保護，位置超過 P_Max 與 -P_Max 時會跳保護。",
         table="OMX MIT Mode 手冊 p10 MIT 相關參數表（參數｜預設值｜描述｜備註）",
         notes="干擾：同列備註欄的 Alarm Code 23 不是預設值。"),
    dict(cat=DEF, lang="en", products=["AFS"], gate="PASS",
         q="whats the default analog input gain (02-02) on the AFS driver?",
         ans=("afs-ss-en", 14, "| 02-02 |", "Default"),
         dis=("afs-ss-en", 14, "| 02-02 |", "Range"),
         expected="02-02 Analog input gain defaults to 813 (r/min per 1 VDC of analog input).",
         table="AFS spec sheet p14 analog speed parameters (ID｜Name｜Contents｜Range｜Default)",
         notes="Distractor: the Range cell of the same row."),
    dict(cat=DEF, lang="zh", products=["EV"], gate="PASS",
         q="EV 驅動器用 PFM 脈波調速，03-01 調速上限出廠預設是多少?",
         ans=("ev-um", 19, "|03-01|調速上限|類比", "初始值"),
         dis=("ev-um", 20, "|03-01|調速上限|100 ~10000 r/min|3000|", "建議設定"),
         also=[("ev-ss-zh", 9, "| 03-01 | 類比調速上限", "初始值"), ("ev-com-en", 21, "| 03-01 | Max speed", "Default"),
               ("ev-ss-en", 14, "| 03-01 | Analog Speed Setting Max. Limit", "Default")],
         expected="03-01 調速上限的初始值（出廠預設）是 3600 r/min（設定範圍 100 ~ 10000 r/min）。PFM/PWM 調速章節表格那一欄是「建議設定」，不是出廠預設。",
         table="EV 使用手冊 p19 參數表（ID｜名稱｜內容｜設定範圍｜初始值）；干擾表 p20 PFM 調速參數（ID｜參數名稱｜設定範圍｜建議設定）",
         notes="干擾值在另一張表（PFM 調速章）同一個 ID 的「建議設定」欄。"),
    dict(cat=DEF, lang="zh", products=["LC1"], gate="PASS",
         q="LC1 的 X1 輸入端子功能 預設設定編號是多少",
         ans=("lc1-ss", 5, "| 06-02 | X1 輸入端子功能", "初始值"),
         dis=("lc1-ss", 5, "| 06-01 | X0 輸入端子功能", "初始值"),
         also=[("lc1-com", 18, "| 06-02 | 輸入 X1 功能", "預設")],
         expected="06-02 X1 輸入端子功能的初始值是 2。",
         table="LC1 規格書 p5 輸入端子功能參數（ID｜名稱｜內容｜設定範圍｜初始值）",
         notes="干擾：上一列 06-02 前的 06-01 X0 輸入端子功能初始值。"),
    dict(cat=DEF, lang="en", products=["DEV"], gate="PASS",
         q="DEV - default function number for input X6 (XH2)?",
         ans=("dev-um-en", 11, "| 06-07 | Input X6 (XH2) function", "Default"),
         dis=("dev-um-en", 11, "| 06-05 | Input X4 (XH0) function", "Default"),
         also=[("dev-com-en", 26, "| 06-07 | Input X6 (XH2) function", "Default"), ("dev-com-zh", 26, "| 06-07 | 輸入 X6 (XH2)功能", "預設"),
               ("dev-um-zh", 12, "| 06-07 | 輸入X6(XH2)功能", "預設")],
         expected="06-07 Input X6 (XH2) function: default 202.",
         table="DEV user manual p11 input function parameters (ID｜Field name｜Register EEP｜Register RAM｜Description｜Default｜Eff.｜Mode)",
         notes="Distractor: 06-05 Input X4 (XH0), a similarly named high-speed input."),
    dict(cat=DEF, lang="zh", products=["BVP"], gate="PASS",
         q="BVP IO 端子第16腳 預設是拿來做什麼的",
         ans=("bvp-ss-zh", 3, "| 16 | POUT2 |", "預設功能"),
         dis=("bvp-ss-zh", 3, "| 14 | POUT1 |", "預設功能"),
         expected="第 16 腳是 POUT2（高電流輸出 2，3A），預設功能是外部電磁剎車(抱閘)控制輸出。",
         table="BVP 規格書 p3 IO 端子表（Pin｜功能｜說明｜預設功能）",
         notes="干擾：第 14 腳 POUT1 的預設功能。"),
    dict(cat=DEF, lang="en", products=["BVP"], gate="PASS",
         q="BVP canopen - 1010h store parameters, sub-index 00h value?",
         ans=("canopen-en", 63, "| 1010h | Store parameters | 00h |", "Example Value"),
         dis=("canopen-en", 63, "| 1010h | Store parameters | 01 ~ 04h |", "Example Value"),
         also=[("canopen-zh", 66, "| 1010h | Store parameters | 00h |", "Example Value")],
         expected="1010h Sub-Index 00h is 04h: the number of entries, i.e. the highest Sub-Index supported (read only).",
         table="CANopen manual ch13 BVP OD p63 (Index｜Description｜Sub-Index｜Read or Write｜Data Type｜Example Value｜Remark)",
         notes="Distractor: the next row (Sub-Index 01 ~ 04h). The BVP OD tables have no 預設/參考值 column; their value column is named Example Value, counted here as the default-type column."),
    dict(cat=DEF, lang="zh", products=["RMS1"], gate="PASS",
         q="RMS1 參數 01-01 出廠預設值是多少?",
         ans=("rms1-cal", 2, "01-01: M1: 馬達/Sensor 類型", None),
         dis=("rms1-cal", 2, "01-01: M1: 馬達/Sensor 類型", "設定值"),
         expected="手冊未列 01-01 的出廠預設值。RMS1 校正手冊的表格只有校正時要填的「設定值」欄，不是出廠預設。",
         table="RMS1 校正手冊 p2 校正參數表（參數｜設定值｜備註；沒有預設欄）",
         notes="表上沒有預設欄；grep 全部 src/*.md，RMS1 規格書沒有 01-01。干擾：設定值欄。"),
    dict(cat=DEF, lang="zh", products=[], gate="PASS",
         q="MIT 模式的 Kp 預設是多少啊",
         ans=("omx-mit", 5, "| Kp | 0 | 500 | 12 |", None),
         dis=("omx-mit", 5, "| Kp | 0 | 500 | 12 |", "預設最大值"),
         expected="手冊沒有寫 Kp 的預設值。表格只列 Kp 欄位的「預設最小值／預設最大值」，那是命令封包中 Kp 的編碼換算範圍，不是 Kp 的預設值；Kp 由每筆 MIT 命令自己帶。",
         table="OMX MIT Mode 手冊 p5 命令欄位範圍表（參數｜預設最小值｜預設最大值｜Bits；沒有預設值欄）",
         notes="不寫產品，只寫 MIT（omx 協定別名），全語料只有 omx-mit 一份。p10 參數表也沒有 Kp。"),
    dict(cat=DEF, lang="en", products=[], gate="PASS",
         q="CiA402 gear ratio object 6091h, what's the default value?",
         ans=("cia402", 13, "| 6091h | Gear ratio", None),
         dis=("cia402", 13, "| 6091h | Gear ratio", "重要注意事項", "5/1"),
         also=[("canopen-zh", 112, "| 6091h | Gear ratio", None)],
         expected="The manual does not list a default for 6091h. It only gives the formula (motor shaft revolutions / driving shaft revolutions) and an example for a 5:1 gearbox.",
         table="CiA 402 manual p13 object table (Object｜Description｜Data Type｜功能說明｜重要注意事項; no default column)",
         notes="Neighbouring rows 6096h/6097h/60A2h print 預設值 1/1 in the same column; 6091h does not. Grep: no default for 6091h anywhere in corpus_v3."),
    # ---------------- EEP／RAM 位址 6 ----------------
    dict(cat=EEP, lang="zh", products=["LC1"], gate="PASS",
         q="LC1 轉矩限制堵轉Alarm 運轉中要改的話 RAM 位址是多少",
         ans=("lc1-com", 14, "| 03-13 | 轉矩限制堵轉 Alarm", "寄存器 (hex) / RAM"),
         dis=("lc1-com", 14, "| 03-13 | 轉矩限制堵轉 Alarm", "寄存器 (hex) / EEP"),
         expected="03-13 轉矩限制堵轉 Alarm 的 RAM 寄存器是 3F0Ch。",
         table="LC1 通訊手冊 p14 轉矩限制參數（ID｜名稱｜寄存器 EEP｜寄存器 RAM｜描述｜預設｜生效｜模式）",
         notes="干擾：同列 EEP 位址。"),
    dict(cat=EEP, lang="en", products=["BVP"], gate="PASS",
         q="BVP encoder resolution param - RAM register address pls",
         ans=("bvp-com-en", 20, "| 01-06 | Encoder resolution", "Register (hex) / RAM"),
         dis=("bvp-com-en", 20, "| 01-06 | Encoder resolution", "Register (hex) / EEP"),
         expected="01-06 Encoder resolution: RAM register 3D05h.",
         table="BVP communication manual p20 motor parameters (ID｜Field name｜Register EEP｜Register RAM｜Description｜Default｜Effective｜Mode)",
         notes="Distractor: the EEP register of the same row."),
    dict(cat=EEP, lang="en", products=["M1"], gate="PASS",
         q="M1 drive: EEP address for encoder offset (01-16)?",
         ans=("m1-um-en", 3, "| 01-16 | M1 Encoder OFFSET", "Temporary register EEP (hexadecimal)"),
         dis=("m1-um-en", 3, "| 01-16 | M1 Encoder OFFSET", "Temporary register RAM (hexadecimal)"),
         expected="01-16 M1 Encoder OFFSET: EEP register 010Fh.",
         table="M1 user manual p3 motor parameters (ID｜Field Name｜Temporary register EEP｜Temporary register RAM｜Describe｜Default｜Effective｜Model)",
         notes="Distractor: the RAM register of the same row."),
    dict(cat=EEP, lang="en", products=["EV"], gate="PASS",
         q="EV motor OT sensor type, which RAM register do i write?",
         ans=("ev-com-en", 18, "| 05-01 | Motor OT sensor type", "RAM"),
         dis=("ev-com-en", 18, "| 05-01 | Motor OT sensor type", "EEP"),
         expected="05-01 Motor OT sensor type: RAM register 4100h.",
         table="EV communication manual p18 parameters (ID｜Field name｜EEP｜RAM｜Description｜Default｜Effective｜Mode)",
         notes="Distractor: the EEP register of the same row."),
    dict(cat=EEP, lang="zh", products=["EV"], gate="PASS",
         q="EV 運轉資料 No.2 的減速時間 RAM 寄存器位置?",
         ans=("ev-um", 22, "|2|04-11|", "減速時間 RAM 寄存器位置"),
         dis=("ev-um", 22, "|2|04-11|", "減速時間 EEP 寄存器位置"),
         expected="運轉資料 No.2 的減速時間（ID 04-11）RAM 寄存器位置是 400Ah。",
         table="EV 使用手冊 p22 減速時間寄存器表（運轉資料 No.｜ID｜減速時間 RAM 寄存器位置｜減速時間 EEP 寄存器位置）",
         notes="干擾：同列 EEP 位置。"),
    dict(cat=EEP, lang="zh", products=["BVP"], gate="PASS",
         q="BVP 停止時保持力(01-15) 的RAM 位址是?",
         ans=("bvp-com-zh", 21, "| 01-15 | 停止時保持力", "寄存器 (hex) / RAM"),
         dis=("bvp-com-zh", 21, "| 01-15 | 停止時保持力", "寄存器 (hex) / EEP"),
         expected="01-15 停止時保持力的 RAM 寄存器是 3D0Eh。",
         table="BVP 通訊手冊 p21 馬達參數（ID 號｜名稱｜寄存器 EEP｜寄存器 RAM｜描述｜預設｜生效｜模式）",
         notes="干擾：同列 EEP 位址。"),
    # ---------------- M1／M2、CN2／CN3、軸 1／軸 2 6 ----------------
    dict(cat=M12, lang="zh", products=["DEV"], gate="PASS",
         q="DEV 的 CN3 第3腳 訊號名稱是什麼",
         ans=("dev-ss", 4, "|3|M1A-|M2A-|", "CN3 功能"),
         dis=("dev-ss", 4, "|3|M1A-|M2A-|", "CN2 功能"),
         expected="CN3（馬達 2 信號連接器）第 3 腳是 M2A-（編碼器信號 A- / Hall 信號 U）。",
         table="DEV 規格書 p4 CN2/CN3 馬達信號連接器（Pin｜CN2 功能｜CN3 功能｜說明）",
         notes="干擾：同列 CN2（馬達 1）欄。"),
    dict(cat=M12, lang="zh", products=["DEV"], gate="CLARIFY",
         q="DEV SW2-1 撥ON、SW2-2 OFF，軸2 的通訊ID會是多少",
         ans=("dev-ss", 4, "|3|4|1|0|", "軸 2 ID"),
         dis=("dev-ss", 4, "|5|6|1|0|", "軸 2 ID"),
         expected="要看驅動器版本：D 版以後是軸 1 ID 3、軸 2 ID 4；C 版以前是軸 1 ID 5、軸 2 ID 6。請先確認驅動器是哪一版。",
         table="DEV 規格書 p4 兩張 SW2 通訊 ID 表（D 版以後／C 版以前；軸 1 ID｜軸 2 ID｜SW2-1｜SW2-2）",
         notes="CLARIFY：題目寫了產品，但沒寫版本，兩版 SW2-1/SW2-2 對應相反。answer_value 為 D 版、distractor_value 為 C 版，expected 兩者都列。"),
    dict(cat=M12, lang="zh", products=["DEV"], gate="PASS",
         q="DEV 軸2 的編碼器解析度參數 EEP 位址是多少",
         ans=("dev-com-zh", 22, "M1 編碼器解析度", "寄存器 (hex) / EEP", "0115h"),
         dis=("dev-com-zh", 22, "M1 編碼器解析度", "寄存器 (hex) / EEP", "0105h"),
         expected="軸 2（M2）編碼器解析度是參數 01-22，EEP 寄存器 0115h。",
         table="DEV 通訊手冊 p22 馬達參數（ID 號｜名稱｜寄存器 EEP｜寄存器 RAM｜描述｜預設｜生效｜模式；M1/M2 同列以換行分開）",
         notes="同一格印兩個值：上 M1（01-06, 0105h）、下 M2（01-22, 0115h）。干擾是 M1 的值。"),
    dict(cat=M12, lang="en", products=["DEV"], gate="PASS",
         q="DEV: register for the most recent alarm of motor 2 (alarm history 1)?",
         ans=("dev-com-en", 19, "| 3300h | 3310h | 01 |", "Register / M2"),
         dis=("dev-com-en", 19, "| 3300h | 3310h | 01 |", "Register / M1"),
         expected="Alarm history 1 for M2 is register 3310h.",
         table="DEV communication manual p19 alarm history registers (Register / M1｜Register / M2｜ID｜Field name｜Description｜Range)",
         notes="Distractor: the M1 register of the same row."),
    dict(cat=M12, lang="en", products=["AFS"], gate="PASS",
         q="AFS - to pick operation data No.5, what state does the M1 input need to be?",
         ans=("afs-ss-en", 14, "| 5 | ON | OFF | ON |", "M1"),
         dis=("afs-ss-en", 14, "| 5 | ON | OFF | ON |", "M0"),
         expected="For operation No. 5 the M1 input must be OFF. Note the manual says AFSDR-U500RA / AFSDR-U1K0RAE have only 4 operation data settings, so No. 5 applies to the other AFS models.",
         table="AFS spec sheet p14 operation data selection (Operation No.｜M2｜M1｜M0)",
         notes="M0/M1/M2 here are select inputs, not motors. Distractor: the M0 cell of the same row. Found in the PDF spot check: the page notes that U500RA/U1K0RAE have only 4 operation data settings; added to expected."),
    dict(cat=M12, lang="zh", products=["DEV"], gate="PASS",
         q="DEV canopen 的 TPDO2 (1A01h) 第3個 mapping 參考值是什麼?",
         ans=("canopen-zh", 44, "| 1A01h | TPDO2 Mapping | 03h", "參考值"),
         dis=("canopen-zh", 44, "| 1A00h | TPDO1 Mapping | 03h", "參考值"),
         also=[("canopen-zh", 47, "| 1A01h | TPDO2 Mapping | 03h", "參考值")],
         expected="1A01h Sub-Index 03h 參考值 304A0510h：Index 304Ah、Sub-Index 05h、16 bits，M2 的 Current Speed。",
         table="CANopen 手冊 ch9 DEV OD p44 PDO Mapping（Index｜Description｜Sub-Index｜Read or Write｜Data Type｜參考值｜備註）",
         notes="09-26 = 0（p44）與 = 1（p47）兩張 DEV 表的這一列相同。干擾：TPDO1 同 Sub-Index（M1 Current Speed）。"),
    # ---------------- RS-485／RS-232／介面欄 4 ----------------
    dict(cat=IF, lang="en", products=["EV"], gate="PASS",
         q="EV drive over RS-232, what slave ID does it use?",
         ans=("ev-com-en", 2, "| Drive slave ID |", "RS-232"),
         dis=("ev-com-en", 2, "| Drive slave ID |", "RS-485", "Set by SW1 dial"),
         expected="On RS-232 the slave ID is fixed: 17(11h).",
         table="EV communication manual p2 (Setting Items｜RS-485｜RS-232)",
         notes="Distractor: the RS-485 column (set by the SW1 dial)."),
    dict(cat=IF, lang="zh", products=["EV"], gate="PASS",
         q="EV 用 RS232 連線 是modbus 哪種格式",
         ans=("ev-com-en", 2, "| Modbus Protocol |", "RS-232"),
         dis=("ev-com-en", 2, "| Modbus Protocol |", "RS-485", "Modbus RTU"),
         expected="RS-232 固定是 Modbus ASCII；只有 RS-485 可以用 SW2-5 切換。",
         table="EV 通訊手冊（英文）p2（Setting Items｜RS-485｜RS-232）",
         notes="干擾：RS-485 欄 SW2-5 OFF 的選項。答案只在英文手冊。"),
    dict(cat=IF, lang="zh", products=["DEV"], gate="PASS",
         q="DEV 的 CN8 第4腳是什麼",
         ans=("dev-um-zh", 10, "| 4 | VCC_5V |", "名稱"),
         dis=("dev-um-zh", 10, "| 4 | RS485_A |", "名稱"),
         expected="CN8 第 4 腳是 VCC_5V（5V 電源，20mA max）；CN8 沒有 RS485。",
         table="DEV 使用手冊 p10 通訊連接器腳位（CN5/CN6 與 CN8 兩張：PIN｜名稱｜描述）",
         notes="干擾：CN5/CN6 同一腳位。"),
    dict(cat=IF, lang="zh", products=["OMS1"], gate="PASS",
         q="OMS1 的 UART 要用什麼接頭?",
         ans=("oms1-ss", 3, "| Communication connectors |", "Specifications", "DF14A-3P-1.25H(52)"),
         dis=("oms1-ss", 3, "| Communication connectors |", "Specifications", "SM02B-GHS-TB(LF)(SN)"),
         expected="OMS1 的 UART 接頭是 DF14A-3P-1.25H(52)。",
         table="OMS1 規格書 p3（Item｜Item｜Specifications）Communication connectors 列",
         notes="同一格依介面列兩種接頭；干擾是 CANBUS 的接頭。"),
    # ---------------- 規格書多欄 8 ----------------
    dict(cat=SPEC, lang="en", products=["AFSDR-U500RA"], gate="PASS",
         q="continuous output current of AFSDR-U500RA?",
         ans=("afs-ss-en", 1, "| AFSDR-U500RA |", "Continuous Output Current"),
         dis=("afs-ss-en", 1, "| AFSDR-U500RA |", "Max. Output Current"),
         also=[("afs-ss-en", 2, "| Rated Continuous Output Curr", "AFSDR-U500RA")],
         expected="AFSDR-U500RA continuous (rated) output current is 4.5 A.",
         table="AFS spec sheet p1 model table (Model｜Rated Voltage｜Rated Power｜Max. Output Current｜Continuous Output Current｜…)",
         notes="Distractor: the Max. Output Current column of the same row."),
    dict(cat=SPEC, lang="zh", products=["OMS2"], gate="CLARIFY",
         q="OMS2 最大輸出電流多少?",
         ans=("oms2-ss", 2, "| Maximum output current (rms) |", "OMS2C-N015RE<br>OMS2E-N015RE"),
         dis=("oms2-ss", 2, "| Maximum output current (rms) |", "OMS2C-N030RE<br>OMS2E-N030RE"),
         expected="看型號：OMS2C/E-N015RE 是 45 for 10 sec（A, rms）；OMS2C/E-N030RE 是 60 for 5 sec（A, rms）。請確認是哪個型號。",
         table="OMS2 規格書 p2 型號表（Model｜Model｜N015RE｜N030RE）",
         notes="CLARIFY：題目寫了 OMS2，但沒寫電流等級，兩欄不同。"),
    dict(cat=SPEC, lang="zh", products=["M1C-N016RE"], gate="PASS",
         q="M1C-N016RE 支援哪些回授訊號?",
         ans=("m1-ss", 1, "| 反饋信號 |", "M1C-N016RE"),
         dis=("m1-ss", 1, "| 反饋信號 |", "M1E-N016RE", "絕對型編碼器"),
         expected="M1C-N016RE 的反饋信號：增量差分編碼器(解析度可設定)、霍爾信號。",
         table="M1 規格書 p1 型號表（型號｜M1C-N016RE｜M1E-N016RE）",
         notes="干擾：M1E-N016RE 欄多一項。"),
    dict(cat=SPEC, lang="en", products=["EV"], gate="CLARIFY",
         q="EV drive speed control range?",
         ans=("ev-ss-en", 3, "| Speed Control Range", "EVDR-K045CQ<br>EVDR-N045CQ / Value"),
         dis=("ev-ss-en", 3, "| Speed Control Range", "EVDR-K045CQE<br>EVDR-N045CQE / Value"),
         expected="Depends on the model: standard (Hall) EVDR-K045CQ / N045CQ is 85 ~ 3500 r/min; encoder models EVDR-K045CQE / N045CQE are 10 ~ 3500 r/min. Which model do you have?",
         table="EV spec sheet p3 (Model / Item｜EVDR-K045CQ, EVDR-N045CQ｜EVDR-K045CQE, EVDR-N045CQE)",
         notes="CLARIFY: product named, feedback type not; the two columns differ."),
    dict(cat=SPEC, lang="zh", products=["OMS1"], gate="PASS",
         q="OMS1 低電壓保護是幾V",
         ans=("oms1-ss", 2, "| Undervoltage |", "OMS1C-N010RE"),
         dis=("oms1-ss", 2, "| Overvoltage |", "OMS1C-N010RE"),
         expected="OMS1C-N010RE 的 Undervoltage 是 18 VDC。",
         table="OMS1 規格書 p2 型號表（Model｜Model｜OMS1C-N010RE）",
         notes="干擾：相鄰列 Overvoltage。"),
    dict(cat=SPEC, lang="en", products=["OMJ1E"], gate="PASS",
         q="OMJ1E rated output current?",
         ans=("omj1e-ss", 2, "| Rated output current (rms) |", "OMJ1E-N006RE"),
         dis=("omj1e-ss", 2, "| Maximum output current (rms) |", "OMJ1E-N006RE"),
         expected="OMJ1E-N006RE rated output current is 6A (rms).",
         table="OMJ1E spec sheet p2 (Model｜Model｜OMJ1E-N006RE)",
         notes="Distractor: the neighbouring Maximum output current row."),
    dict(cat=SPEC, lang="zh", products=["RMS1"], gate="PASS",
         q="RMS1 內環磁環 外徑多少mm",
         ans=("rms1-ss-en", 8, "| OD |", "Internal Ring"),
         dis=("rms1-ss-en", 8, "| OD |", "External Ring"),
         expected="RMS1 內環（Internal Ring）外徑 OD 是 33 +/- 0.2 mm。",
         table="RMS1 規格書 p8 磁環尺寸（Item｜External Ring｜Internal Ring）",
         notes="干擾：同列外環欄。"),
    dict(cat=SPEC, lang="zh", products=[], gate="PASS",
         q="CSP 模式下 軌跡是誰在算? 驅動器還是控制器",
         ans=("cia402", 21, "| 軌跡產生 |", "CSP Mode"),
         dis=("cia402", 21, "| 軌跡產生 |", "PP Mode"),
         also=[("canopen-zh", 118, "| 軌跡產生 |", "CSP Mode")],
         expected="CSP 模式的軌跡產生在控制器端，由控制器週期性連續更新目標位置。",
         table="CiA 402 手冊 p21 PP 與 CSP 比較表（項目｜PP Mode｜CSP Mode）",
         notes="多欄表為模式欄 × 項目列（不是型號欄；本組唯一非規格書的一題，見 README）。不寫產品，只寫 CSP。"),
    # ---------------- 連接器腳位表 6 ----------------
    dict(cat=PIN, lang="zh", products=["LC1"], gate="PASS",
         q="LC1 IO 第4腳是什麼訊號",
         ans=("lc1-ss", 2, "| 4 | Y0_OUT |", "名稱"),
         dis=("lc1-ss", 2, "| 3 | Y1_OUT |", "名稱"),
         expected="第 4 腳是 Y0_OUT：數位輸出 Y0（預設功能 SPD-OUT）。",
         table="LC1 規格書 p2 IO 連接器（Pin｜名稱｜說明 [預設功能]｜備註）",
         notes="干擾：相鄰第 3 腳。"),
    dict(cat=PIN, lang="en", products=["OMS2"], gate="PASS",
         q="OMS2: which pin on IO J3 is STO2?",
         ans=("oms2-ss", 6, "| 7 | STO2 |", "Terminal"),
         dis=("oms2-ss", 6, "| 6 | STO1 |", "Terminal"),
         expected="STO2 is pin 7 of IO J3.",
         table="OMS2 spec sheet p6 connector table (Block｜Terminal｜Signal｜Parts and ratings on this line)",
         notes="Distractor: STO1 on the neighbouring row."),
    dict(cat=PIN, lang="zh", products=["RMS1"], gate="PASS",
         q="RMS1 電磁剎車 MB+ 要接第幾腳?",
         ans=("rms1-ss-en", 7, "| 2 | MB+ |", "Pin"),
         dis=("rms1-ss-en", 7, "| 1 | MB- |", "Pin"),
         expected="MB+（EM BRAKE）在剎車連接器第 2 腳。",
         table="RMS1 規格書 p7 剎車／馬達連接器（Pin｜Signal｜Parts and ratings on the line）",
         notes="干擾：相鄰列 MB-。"),
    dict(cat=PIN, lang="en", products=["OMJ1E"], gate="PASS",
         q="OMJ1E uart connector J5 - which pin is TX?",
         ans=("omj1e-ss", 7, "| J5 | 3 | TX |", "Pin"),
         dis=("omj1e-ss", 7, "| 2 | RX |", "Pin"),
         expected="TX is pin 3 of J5 (it goes to the UART RX of the other side).",
         table="OMJ1E spec sheet p7 connector table (Connector｜Pin｜Signal｜Connected to)",
         notes="Distractor: RX on the neighbouring row."),
    dict(cat=PIN, lang="zh", products=["M1"], gate="PASS",
         q="M1 的 Y1 輸出在IO第幾pin",
         ans=("m1-ss", 3, "| 7 | Y1 |", "Pin"),
         dis=("m1-ss", 3, "| 5 | Y0 |", "Pin"),
         expected="Y1 在 IO 連接器第 7 腳（數位輸出 Y1，預設功能 ALM-OUT）。",
         table="M1 規格書 p3 IO 連接器（Pin｜名稱｜說明 [預設功能]）",
         notes="干擾：Y0 的腳位。"),
    dict(cat=PIN, lang="en", products=["EV"], gate="PASS",
         q="EV power connector - main power B+ goes to which pin?",
         ans=("ev-ss-en", 7, "| 2 | B+ |", "Pin"),
         dis=("ev-ss-en", 7, "| 1 | DC+ |", "Pin"),
         expected="Main power B+ is pin 2 of the power connector.",
         table="EV spec sheet p7 power connector (Pin｜Name｜Description｜I/O｜Connector)",
         notes="Distractor: DC+ (control power) on the neighbouring row."),
]


def has(text, value):  # same token match as check_dev_table.has
    return re.search(rf"(?<![0-9A-Za-z.]){re.escape(ws(value))}(?![0-9A-Za-z])", ws(text), re.I) is not None


def cell(ref):
    doc, page, key, col = ref[:4]
    t, r = T.find(doc, page, key)
    if col is None:
        return t, r, None, None
    k = T.colidx(t, col)[0]  # repeated header names (merged cells): the first one
    return t, r, k, r[2][k]


def quote(r, k, key):  # row from its first cell through column k and through the row key (whole row if k is None or the row is short), normalised
    end = r[1].index(key) + len(key)
    kend = len(T.cells(r[1][:end])) - 1  # last cell the row key reaches
    whole = ws(" ".join(r[2]))
    if k is None or len(whole) <= 160: return whole  # short rows: quote the whole row for context
    return ws(" ".join(r[2][:max(k, kend) + 1]))


def ref_out(ref):
    t, r, k, raw = cell(ref)
    v = ref[4] if len(ref) > 4 else (ws(raw) if raw is not None else None)
    if raw is not None and ws(v) not in ws(raw): raise ValueError(f"{ref}: value {v!r} not in cell {raw!r}")
    return dict(doc_id=ref[0], page=r[0], rowkey=ref[2], column=ref[3], value=v,
                quote=quote(r, k, ref[2]), header_page=t["page"], header=ws(t["header"]))


def main():
    out = []
    for i, it in enumerate(ITEMS, 1):
        a, d = ref_out(it["ans"]), ref_out(it["dis"])
        gold = [dict(doc_id=a["doc_id"], page=a["page"], quote=a["quote"])]
        for ref in it.get("also", []):
            o = ref_out(ref)
            av, ov = a["value"] or "", o["value"] or ""
            if a["value"] is not None and not (has(ov, av) or has(av, ov)):  # token match; twin may print the unit in another column
                raise ValueError(f"dt-{i:03d}: twin {ref} prints {o['value']!r}, not {a['value']!r}")
            gold.append(dict(doc_id=o["doc_id"], page=o["page"], quote=o["quote"]))
        if it["gate"] == "CLARIFY":
            gold.append(dict(doc_id=d["doc_id"], page=d["page"], quote=d["quote"]))
        out.append(dict(
            id=f"dt-{i:03d}", question=it["q"], lang=it["lang"], type="fact", products=it["products"],
            category=it["cat"], table=it["table"], column=it["ans"][3], answer_value=a["value"],
            distractor_value=d["value"], distractor_column=it["dis"][3],
            gold=gold,
            distractor=dict(doc_id=d["doc_id"], page=d["page"], quote=d["quote"]),
            answer_ref={k: a[k] for k in ("doc_id", "page", "rowkey", "column", "header_page", "header")},
            distractor_ref={k: d[k] for k in ("doc_id", "page", "rowkey", "column", "header_page", "header")},
            expected=it["expected"], expected_gate=it["gate"], notes=it["notes"]))
    path = HERE / "dev_table.jsonl"
    with open(path, "w", encoding="utf-8") as f:
        for r in out: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(out)} items to {path}")


if __name__ == "__main__":
    main()
