#!/usr/bin/env python3
"""Write eval/proto/dev_proto.jsonl from the hand-written items below.

usage: python3 eval/proto/build_dev_proto.py

One positive item per page drawn by sample_pages.py (the page is the item's first gold entry),
plus 10 negatives. Quotes are copied from corpus_v3/src/<doc>.md. When a quote from the CiA 402
chapter of canopen-zh (or from cia402) also appears verbatim in the twin manual, every such
twin page is appended as an extra gold entry so a citation of either copy counts.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_mvp_questions import DOCS, page, ws  # noqa: E402

TWIN = {"canopen-zh": "cia402", "cia402": "canopen-zh"}

# (doc, page, lang, products, question, expected, [quotes on that page], extra gold [(doc, page, quote)])
POS = [
    # ---- canopen-zh ----
    ("canopen-zh", 5, "zh", [], "Dexmart 的 CANopen 說明手冊支援哪些產品系列？",
     "DEV、BVP、M0X、OMSX。", ["支援產品系列: DEV、BVP、M0X、OMSX"]),
    ("canopen-zh", 8, "zh", [], "一個 CAN 封包的 DLC 資料長度可以是多少？",
     "DLC 為 0 ~ 8，資料 0 ~ 8 Byte。", ["| DLC | 資料長度：0 ~ 8 | NA |", "| Data | 資料 0 ~ 8 Byte(s) | NA |"]),
    ("canopen-zh", 13, "zh", [], "CANopen 主站用 SDO 讀取從站資料，回應的 Data 0 是 4Bh，代表什麼？",
     "正常回應，讀回 2 個 Bytes 資料。", ["| 4Bh | 讀回 2 個 Bytes 資料 | 正常回應 |"]),
    ("canopen-zh", 19, "zh", [], "CANopen SDO 回傳 abort code 0609 0011h 是什麼意思？",
     "Sub-index does not exist（子索引不存在）。", ["| 0609<br>0011h | Sub-index does not exist. |"]),
    ("canopen-zh", 23, "zh", [], "同步傳輸參數裡的 SYNC start value 什麼情況下才有效？",
     "在循環同步傳輸中，且此值不為 0 時才有效；收到 SYNC 時若 SYNC Counter 等於此值，該 SYNC 視為第一個 SYNC。",
     ["SYNC start value：循環同步傳輸中，若此值不為 0，方有效"]),
    ("canopen-zh", 24, "zh", [], "CANopen TPDO 的 Transmission type 設成 1~240 時，PDO 什麼時候會更新並送出？",
     "每收到 1 個 SYNC 內部計數器加 1，計數器等於 Transmission type 時更新並送出（循環同步）。",
     ["裝置每收到 1 個同步封包訊號 ( SYNC )，內部計數器會加 1，當計數器的數值 = Transmission type 時，PDO 會更新內容並且傳出去。"]),
    ("canopen-zh", 30, "zh", [], "緊急報文 8 個 byte 裡，馬達的 Alarm Code 放在哪幾個 byte？",
     "Byte 6 是 M1 Alarm Code，Byte 7 是 M2 Alarm Code。",
     ["| Content | EMCY Error Code L | EMCY Error Code H | Error Register | Reserved | Reserved | Reserved | M1 Alarm Code | M2 Alarm Code |"]),
    ("canopen-zh", 34, "zh", [], "CANopen 心跳報文的資料是 7Fh，表示節點在什麼狀態？",
     "Pre-operational State（預操作狀態）。", ["| 7Fh | Pre-operational State |"]),
    ("canopen-zh", 36, "zh", [], "CANopen 物件字典裡 6000h 到 9FFFh 是哪個區域？",
     "Standardized profile area（標準化設備子協議區）。",
     ["| 6000h to 9FFFh | Standardized profile area 標準化設備子協議區 |"]),
    ("canopen-zh", 39, "zh", ["DEV"], "DEV 驅動器要清除歷史錯誤碼，要寫哪個物件？",
     "對 1003h Sub-Index 00h 寫入 0 即清除歷史錯誤碼。",
     ["| 1003h | Pre-defined error field 預定義錯誤場 | 00h | Read/Write | unsigned8 | 00h | 表示歷史錯誤碼的數量<br>寫入 0 為清除歷史錯誤碼 |"]),
    ("canopen-zh", 43, "zh", ["DEV"], "DEV 在 09-26 PDO Mapping 選 0 時，RPDO2 預設的第一個映射項目是什麼？",
     "1601h Sub 01h = 30520108h：Index 3052h、Sub-Index 01h、8 Bits，M2: MultiDrive CMD。",
     ["| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 30520108h | Index = 3052h, Sub-Index = 01h, Size = 8Bits, M2: MultiDrive CMD |"]),
    ("canopen-zh", 49, "zh", ["DEV"], "DEV 想用 CANopen 讀參數 07-01 的 EEP 值，要用哪個 Index 跟 Sub-Index？",
     "Index 3007h、Sub-Index 01h（對應 Modbus Address 0x0700）。",
     ["| 3007h | 參數 EEP: 07-XX | 01h ~ 20h | Read/Write | unsigned16 | XXXXh | Sub-Index 01h 對應參數 07-01 ( Modbus Address 0x0700 ) |"]),
    ("canopen-zh", 50, "zh", ["DEV"], "DEV 馬達 2 的 Monitor Data 在物件字典的哪個 Index？",
     "304Ah（Sub-Index 01h 對應 Data1，Modbus Address 0x4A00）。",
     ["| 304Ah | M2 : Monitor Data | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h 對應 Data1 ( Modbus Address 0x4A00 ) |"]),
    ("canopen-zh", 55, "zh", ["DEV"], "DEV 要用 CAN 讓 Hall 馬達 1 做速度控制，需要先確認哪些參數？",
     "01-11 = 0、01-12 = 4、09-26 = 1。",
     ["需要確認參數\n- 參數 01-11 = 0\n- 參數 01-12 = 4\n- 參數 09-26 = 1"]),
    ("canopen-zh", 61, "zh", ["M0X"], "M0X 的 TPDO EventTime 預設值是多少？單位是什麼？",
     "預設 0Ah（10），單位 1 ms，即 10 ms。",
     ["| 05h | Read/Write | unsigne16 | 0Ah | EventTime ( 單位: 1ms ) |"]),
    ("canopen-zh", 64, "zh", ["M0X"], "M0X 用 Multi-Drive Lite 控制馬達 1，CMD 要寫到哪個物件？",
     "305Bh Sub-Index 01h（M1: MultiDrive-Lite CMD）；資料寫 305Bh Sub-Index 02h。",
     ["| 305Bh | Multi-Drive Lite: M1 | 01h | Write Only | signed16 | 0000h | M1: MultiDrive-Lite CMD |",
      "| 305Bh | Multi-Drive Lite: M1 | 02h | Write Only | signed16 | 0000h | M1: MultiDrive-Lite Data |"]),
    ("canopen-zh", 66, "zh", ["BVP"], "BVP 驅動器的 EMCY COB-ID（1014h）是多少？",
     "11 Bits ID 為 00000080h + Node-ID；29 Bits ID 為 20000080h + Node-ID。",
     ["| 1014h | COB-ID emergency | 00h | Read Only | unsigned32 | 00000080h + Node-ID<br>20000080h + Node-ID | 11Bits-ID : 00000080h + Node-ID<br>29Bits-ID : 20000080h + Node-ID |"]),
    ("canopen-zh", 72, "zh", ["BVP"], "BVP 在 09-26 = 1 時，RPDO1 預設映射的第一個項目是什麼？",
     "1600h Sub 01h = 305B0108h：Index 305Bh、Sub-Index 01h、8 Bits，M1: MultiDrive-Lite CMD。",
     ["| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |"]),
    ("canopen-zh", 76, "zh", ["BVPC-F190CE"], "BVPC-F190CE 的 Net-IO 狀態要讀寫哪個 CANopen 物件？",
     "3014h，Sub-Index 00h，Read/Write，unsigned16。",
     ["| 3014h | Net-IO | 00h | Read/Write | unsigned16 | 0000h | Net-IO X status |"]),
    ("canopen-zh", 79, "zh", ["OMS1C-N010RE"], "OMS1C-N010RE 的心跳時間 1017h 開機時的初始值從哪裡來？",
     "開機時從參數 09-29 讀取，單位 ms。",
     ["| 1017h | Producer heartbeat time 生產者心跳時間間隔（單位 ms） | 00h | Read/Write | unsigne16 | 0000h | 初始數值 = 開機時從參數 09-29 讀取 |"]),
    ("canopen-zh", 81, "zh", ["OMS1"], "OMS1 的 TPDO 傳送類型上電初始值由哪個參數決定？設 0 時是什麼行為？",
     "由參數 09-27 CANOpen TPDO Trigger Type 設定；0 = TransmissionType FEh，TPDOn 在收到 RPDOn 後傳送。",
     ["上電初始值由參數 09-27 CANOpen TPDO Trigger Type 設定<br>0 : TransmissionType = FEh ( TPDOn 在收到 RPDOn 後傳送 )"]),
    ("canopen-zh", 85, "zh", ["OMS1C-N010RE"], "OMS1C-N010RE 在 09-26 = 1 時，RPDO3 預設映射了哪些物件？",
     "3014h:00h Net-IO（16 Bits）與 303Fh:01h M1: Digital Speed 0（16 Bits）。",
     ["| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits, Net-IO |",
      "| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits, M1: Digital Speed 0 |"]),
    ("canopen-zh", 91, "zh", [], "SO（Set Origin）指令跟 CS 有什麼差別？哪些產品能用？",
     "功能與 CS 相同，但 SO 設定的位置在重新上電後仍有效；目前僅 OMS1 支援。",
     ["指令功能與 CS 相同，差異在於 SO 指令設定的位置在重新上電後仍保持有效<br>P.S. 目前僅 OMS1 支援此指令"]),
    ("canopen-zh", 94, "zh", [], "Control Mode 用 MultiCMD、09-26 = 0 時，RPDO3 預設映射的前兩個項目是什麼？",
     "3014h:00h Net-IO 與 303Fh:01h M1: Digital Speed 0，各 16 Bits。",
     ["| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits,<br>Net-IO |",
      "| 1602h | RPDO3 Mapping | 02h | Read/Write | unsigned32 | 303F0110h | Index = 303Fh, Sub-Index = 01h, Size = 16Bits,<br>M1: Digital Speed 0 |"]),
    ("canopen-zh", 98, "zh", [], "MultiCMD 對應表（09-26 = 1）的 TPDO4 會回傳哪些資料？",
     "共 4 項：BusV（3046h:08h，16 Bits）、XIN（3046h:06h，8 Bits）、YOUT（3046h:12h，8 Bits）、A0X（3046h:0Eh，16 Bits）。",
     ["| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | 表示最大有意義的 Sub-Index |",
      "| 1A03h | TPDO4 Mapping | 01h | Read/Write | unsigned32 | 30460810h | Index = 3046h, Sub-Index = 08h, Size = 16Bits,<br>BusV |",
      "| 1A03h | TPDO4 Mapping | 02h | Read/Write | unsigned32 | 30460608h | Index = 3046h, Sub-Index = 06h, Size = 8Bits,<br>XIN |",
      "| 1A03h | TPDO4 Mapping | 03h | Read/Write | unsigned32 | 30461208h | Index = 3046h, Sub-Index = 12h, Size = 8Bits,<br>YOUT |",
      "| 1A03h | TPDO4 Mapping | 04h | Read/Write | unsigned32 | 30460E10h | Index = 3046h, Sub-Index = 0Eh, Size = 16Bits,<br>A0X |"]),
    ("canopen-zh", 102, "zh", [], "CIA402 CAN PDO Mapping 的 TPDO1 預設放了哪些物件？",
     "6041h status word（16 Bits）、6061h mode of operation display（8 Bits）、6064h actual position（32 Bits）。",
     ["| 1A00h | TPDO1 Mapping | 01h | Read/Write | unsigned32 | 60410010h | map status word |",
      "| 1A00h | TPDO1 Mapping | 02h | Read/Write | unsigned32 | 60610008h | map mode of operation display |",
      "| 1A00h | TPDO1 Mapping | 03h | Read/Write | unsigned32 | 60640020h | map actual position |"]),
    ("canopen-zh", 105, "zh", [], "CiA 402 狀態轉換 4（收到 Enable operation 命令）時驅動器會做什麼？",
     "啟用驅動功能並清除所有內部 set-points。",
     ["| 4 | 收到 Enable operation 命令 | 啟用驅動功能並清除所有內部 set-points |"]),
    ("canopen-zh", 110, "zh", [], "速度因子 6096h 預設值是多少？",
     "1/1（分子 Sub 01h、分母 Sub 02h），不做額外縮放。",
     ["- Sub-index 01h: Numerator (分子)\n- Sub-index 02h: Divisor (分母)\n\n預設值: 1/1 (不進行額外縮放)"]),
    ("canopen-zh", 114, "zh", [], "位置模式 PP 支援哪幾種定位方式？",
     "絕對定位、相對定位、連續定位（多個位置點緩衝執行）。",
     ["- 絕對定位：移動到指定的絕對位置\n- 相對定位：從當前位置移動指定距離\n- 連續定位：支援多個位置點的緩衝執行"]),
    ("canopen-zh", 118, "zh", [], "CiA 402 定位選項代碼 60F2h 的 bit 0-1 設成 01，相對定位是以什麼為基準？",
     "相對於 Position demand。",
     ["bit 0-1: 相對定位基準<br>00 = 相對於前次目標<br>01 = 相對於 Position demand<br>10 = 相對於 Position actual"]),
    ("canopen-zh", 122, "zh", [], "CSP 模式要設的插值時間週期是哪個物件？",
     "Interpolation time period，60C2h；補插設定必須正確才有較好的控制效果。",
     ["3. Interpolation time period (插值時間週期, 60C2h): 為了更好的控制效果, 補插設定必須正確"]),
    ("canopen-zh", 126, "zh", [], "原點復歸 Method 2 最後是怎麼決定原點的？",
     "往右找到 Positive Limit Switch 後往左，Positive Limit Switch 再次變 Off 時，找左邊第一個 Z Pulse 設為原點。",
     ["3. 當 Positive Limit Switch 再次觸發 = Off 時, 尋找左邊第一個 Z Pulse → 設為原點"]),
    ("canopen-zh", 128, "zh", [], "回原點 Method 4，起始時 Home Switch 是 Off，流程是什麼？",
     "先往右移動，Home Switch 觸發為 On 時，尋找右邊第一個 Z Pulse 設為原點。",
     ["1. 若 Home Switch = Off → 往右移動\n2. 當 Home Switch 觸發 = On 時, 尋找右邊第一個 Z Pulse → 設為原點"]),
    ("canopen-zh", 133, "zh", [], "原點復歸 Method 33、34 用什麼訊號找原點？",
     "只使用 Z Pulse。", ["Method 33-34: 只使用 Z Pulse"]),
    ("canopen-zh", 135, "zh", [], "CiA 402 的 PV 模式中，速度視窗監控是做什麼的？",
     "實際速度在目標速度的容許範圍內時，設定 target reached 位元。",
     ["- 速度視窗監控: 當實際速度在目標速度的容許範圍內時，設定 target reached 位元"]),
    ("canopen-zh", 141, "zh", [], "CiA 402 CSV 模式下，實際下給速度控制的速度怎麼算？",
     "最終速度 = Target velocity（60FFh）+ Velocity offset（60B1h）。",
     ["最終速度 = Target velocity + Velocity offset"]),
    ("canopen-zh", 143, "zh", [], "扭矩模式要調整扭矩變化的斜率，要設哪個物件？",
     "Torque slope，6087h。", ["Torque slope (6087h)"]),
    ("canopen-zh", 147, "zh", [], "CiA 402 CST 模式下最終扭矩命令怎麼算？Torque offset 的單位是什麼？",
     "最終扭矩 = Target torque + Torque offset；單位為千分之額定電流。",
     ["| 60B2h | Torque offset (扭矩偏移) | Integer16(rw) | 疊加到目標扭矩的偏移量 | 千分之額定電流<br>允許雙來源扭矩控制<br>最終扭矩 = Target torque + Torque offset |"]),
    ("canopen-zh", 150, "zh", [], "在 TwinCAT3 裡要怎麼把驅動器 EDS 檔的過程資料對應載進 Box？",
     "在 Box1 點右鍵 → Load PDOs from EDS file…。", ["- 在 Box1 點右鍵 → Load PDOs from EDS file…"]),
    ("canopen-zh", 157, "zh", [], "TwinCAT3 裡 Statusword 要怎麼連結到軸？",
     "Axes → Axis 1 → Drive → Inputs → In，按 Shift 同時選 nState1 與 nState2，右鍵 Change Multi Link…，選 Statusword 按 Ok。",
     ["- 建立連結 Statusword\n  - Axes → Axis 1 → Drive → Inputs → In → nState1 跟 nState2( 按 Shift 同時選這兩個 ) 點右鍵 → Change Multi Link…\n  - 選擇 Statusword 點 Ok"]),
    ("canopen-zh", 161, "zh", [], "TwinCAT3 裡 Target Velocity 要連到哪個變數？",
     "Axes → Axis 1 → Drive → Outputs → Out → nDataOut2，右鍵 Change Link… 選 Target Velocity。",
     ["- 建立連結 Target Velocity\n  - Axes → Axis 1 → Drive → Outputs → Out → nDataOut2 點右鍵 → Change Link…\n  - 選擇 Target Velocity 點 Ok"]),
    ("canopen-zh", 165, "zh", [], "用 TwinCAT 連線時 OP Mode 要設多少？要寫哪個 Index？",
     "設為 8（CSP）；在 Box1 → SDOs 加 Index 0x6060、Subindex 0、Length 1、Value 8。",
     ["- 連線時將 OP Mode 設為 8(CSP)", "- 設定 Index = 0x6060, Subindex = 0, Length = 1, Value = 8, 點擊 Ok"]),
    ("canopen-zh", 169, "zh", [], "TwinCAT 啟動設定後，要怎麼做操作測試？",
     "在 Axis 1 → Online 點 Set → All，接著用 F1 ~ F4 操作測試。",
     ["- 在 Axis 1 → Online 點 Set → 點選 All\n- 接著可以透過 F1 ~ F4 進行操作測試"]),
    ("canopen-zh", 173, "zh", [], "關節基本控制（Basic Joint Control）裡 6077h 扭矩實際值的單位是什麼？",
     "0.1% 額定扭矩（Integer16，唯讀）。",
     ["| 6077h | Torque actual value | Integer16(ro) | Unit: 0.1% Rated Torque |"]),
    # ---- canopen-en ----
    ("canopen-en", 14, "en", [], "During a segmented upload, what does c = 0 in the slave's response mean?",
     "More data remains; continue with the next SDO Upload Segment (toggle t = 1).",
     ["c = 0 indicates more data remains; continue with SDO Upload Segment (t = 1):"]),
    ("canopen-en", 23, "en", [], "What event triggers a TPDO whose transmission type is FEh?",
     "Reception of the corresponding RPDO (e.g. receiving RPDO1 triggers TPDO1).",
     ["Here, the manufacturer-specific event is the reception of the corresponding RPDO. For example: receiving RPDO1 triggers the transmission of TPDO1."]),
    ("canopen-en", 44, "en", ["DEV"], "On a DEV drive with 09-26 = 1, what is the default first entry of RPDO2 mapping?",
     "1601h sub 01h = 305C0108h: index 305Ch, sub-index 01h, 8 bits, M2: MultiDrive-Lite CMD.",
     ["| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 305C0108h | Index = 305Ch, Sub-Index = 01h, Size = 8Bits,<br>M2: MultiDrive-Lite CMD |"]),
    ("canopen-en", 57, "en", ["M0X"], "On the M0X, which parameter sets the power-on RPDO transmission type?",
     "Parameter 09-28 CANOpen RPDO Trigger Type (0 = FEh, 1-4 = 01h-04h, others = FEh).",
     ["上電初始值由參數 09-28 CANOpen RPDO Trigger Type 設定"]),
    ("canopen-en", 73, "en", ["BVP"], "For a BVP drive over CANopen, which object holds the alarm history, and which Modbus address does sub-index 01h map to?",
     "3033h Alarm History; sub-index 01h maps to Data1 at Modbus address 0x3300.",
     ["| 3033h | Alarm History | 01h ~ 20h | Read Only | unsigned16 | XXXXh | Sub-Index 01h map to Data1<br>( Modbus Address 0x3300 ) |"]),
    ("canopen-en", 88, "en", [], "What is the Multi-drive command code for CS, with and without echo?",
     "14 (0Eh) with echo; 114 without echo.", ["| CS | 14 (0Eh) | 114 |"]),
    ("canopen-en", 108, "en", [], "In the linear stage example (2048 ppr encoder, 5 mm lead screw), what Feed Constant 6092h values are used?",
     "Sub-index 01h = 5 and sub-index 02h = 1, so position values are in mm.",
     ["- 6092h (Feed Constant):\n  - Sub-index 01h = 5\n  - Sub-index 02h = 1\n\nResult: Position value unit is mm"]),
    ("canopen-en", 134, "en", [], "How does CSV mode differ from PV mode in trajectory planning?",
     "In CSV the controller provides the velocity directly and the drive does no trajectory planning; in PV the drive's internal trajectory generator plans the velocity curve.",
     ["- CSV: Controller directly provides velocity; drive does not perform trajectory planning",
      "- PV: Drive has an internal trajectory generator that automatically plans velocity curves based on acceleration/deceleration parameters"]),
    ("canopen-en", 148, "en", [], "In the TwinCAT3 setup, how do I add the NC axis configuration?",
     "Right-click MOTION → Add New Item... and select NC/PTP NCI Configuration.",
     ["- Right-click on MOTION → Add New Item...\n  - Select NC/PTP NCI Configuration"]),
    ("canopen-en", 159, "en", [], "In TwinCAT3, how do I link the drive's Controlword to the axis?",
     "Axes → Axis 1 → Drive → Outputs → Out, select nCtrl1 and nCtrl2 with Shift, right-click Change Multi Link..., choose Controlword.",
     ["- Axes → Axis 1 → Drive → Outputs → Out → nCtrl1 and nCtrl2 (hold Shift to select both), right-click → Change Multi Link...\n- Select Controlword and click OK"]),
    # ---- cia402 ----
    ("cia402", 5, "zh", [], "驅動器在 Switch on disabled 狀態是什麼意思？",
     "驅動器已初始化，但功率段未啟用。", ["- Switch on disabled - 驅動器已初始化但功率段未啟用"]),
    ("cia402", 11, "zh", [], "滾珠螺桿導程 10mm，進給常數 6092h 要怎麼設？",
     "Sub-index 01h = 10（10mm），Sub-index 02h = 1（每轉一圈）。",
     ["範例: 滾珠螺桿導程 10mm\n- Sub-index 01h = 10 (表示 10mm)\n- Sub-index 02h = 1 (每轉一圈)"]),
    ("cia402", 12, "zh", [], "Factor 設定好之後要怎麼驗證對不對？",
     "命令移動固定距離（如 100mm），實際量測移動距離，比對是否一致。",
     ["1. 命令移動固定距離(如 100mm)\n2. 實際測量移動距離\n3. 比對是否一致"]),
    ("cia402", 18, "zh", [], "PP 模式下 Controlword 的 bit 6 是做什麼的？",
     "abs/rel：0 為絕對定位，1 為相對定位。", ["| 6 | abs/rel | 0：絕對定位<br>1：相對定位 |"]),
    ("cia402", 22, "zh", [], "CiA 402 CSP 模式的跟隨誤差逾時 6066h 單位是什麼？",
     "ms。", ["Following error time out (6066h) [ms]"]),
    ("cia402", 24, "zh", [], "CiA 402 的軟體位置限制 607Dh 兩個值都設 0 會怎樣？命令超出範圍又會怎樣？",
     "都設 0 則停用；指令超出範圍時不執行，status word bit 7（warn）被設為 1。",
     ["兩者都設為 0 則停用此功能<br>指令超出範圍時不會執行, status word 中 bit7 warn 會被設為 1"]),
    ("cia402", 26, "zh", [], "Following error window 6065h 是怎麼觸發跟隨誤差位元的？",
     "實際位置超出 Position demand ± 此值時開始計時，超過 Following error time out 時 Status word bit 13 設為 1。",
     ["Position actual value 超出 Position demand ± 此值會開始計時, 計時時間超過 Following error time out (跟隨誤差逾時) 時, Status word bit 13(following error)會被設為 1"]),
    ("cia402", 33, "zh", [], "CiA 402 歸原 Method 11 到 14 用到哪些開關訊號？",
     "Home Switch、Negative limit switch 與 Z Pulse。", ["Method 11-14: Home Switch + Negative limit switch + Z Pulse"]),
    ("cia402", 34, "zh", [], "回原點 Method 17-30 跟 Method 1-14 差在哪？",
     "與 Method 1-14 類似，但不使用 Z Pulse。", ["Method 17-30: 與 Method 1-14 類似, 但不使用 Z Pulse"]),
    ("cia402", 40, "zh", [], "速度模式下 status word bit 12 什麼時候會變成 1？",
     "實際速度低於 Velocity threshold（606Fh）開始計時，超過 Velocity threshold time（6070h，ms）時 bit 12 = 1。",
     ["Velocity actual value < 此值 時會開始計時, 計時時間超過 Velocity threshold time (速度閾值時間)時, status word bit 12 = 1"]),
    ("cia402", 44, "zh", [], "CSV 模式下狀態字 bit 12 代表什麼？",
     "Drive follows command value：0 不跟隨（Target velocity 被忽略），1 跟隨（Target velocity 用作速度控制輸入）。",
     ["| 12 | Drive follows command value | 0：驅動器不跟隨命令值<br>Target velocity 被忽略<br>1：驅動器跟隨命令值<br>Target velocity 用作速度控制輸入 |"]),
    ("cia402", 47, "zh", [], "CiA 402 扭矩模式 Controlword bit 8 設 1 會怎樣？",
     "Halt：根據 halt option code 停止軸（0 為執行或繼續運動）。",
     ["| 8 | Halt | 0：執行或繼續運動<br>1：根據 halt option code 停止軸 |"]),
    ("cia402", 48, "zh", [], "CiA 402 的 6079h DC link 電壓單位是什麼？",
     "mV（Unsigned32，唯讀）。", ["| 6079h | DC link circuit voltage | Unsigned32(ro) | DC Bus 電壓 | mV |"]),
    ("cia402", 52, "zh", [], "扭矩限制選項 60CAh 設 1 代表什麼？",
     "扭矩減至零（0 為無限制／相容模式）。", ["0: 無限制 (相容模式)<br>1: 扭矩減至零"]),
]

# ABSTAIN: the manuals do not cover it. Terms are grepped (case-insensitive) over every corpus_v3/src/*.md by the checker.
ABSTAIN = [
    ("zh", "CANopen 有支援 LSS 自動設定 Node-ID 和鮑率嗎？", ["LSS", "Layer Setting"]),
    ("zh", "CAN FD 模式下資料段最高可以跑多少 bit rate？", ["CAN FD", "CANFD"]),
    ("zh", "EtherCAT 的 Distributed Clock 同步要怎麼設定？", ["Distributed Clock", "分散式時鐘"]),
    ("en", "How many segments can one SDO block transfer carry?", ["block transfer", "block download", "block upload"]),
    ("zh", "CAN 匯流排在 1Mbps 下最長可以拉多少公尺？", ["傳輸距離", "bus length", "cable length", "匯流排長度"]),
]

# CLARIFY: same question, different answer per product; no product named. Gold lists one quote per candidate.
CLARIFY = [
    ("zh", "讀 1008h 製造商設備名稱，應該讀到什麼字串？",
     "需先問產品：DEV 範例為 \"DLV-N050CQE\"；M0X 為 \"01-M1S-K010R\"；BVP 為 \"BVPC-F190CE\"；OMSX 為 \"01-OMS1C-N010RE\"。",
     [("canopen-zh", 39, '| 1008h | Manufacturer device name 製造商設備名稱 | 00h | Read Only | String | "DLV-N050CQE" |  |'),
      ("canopen-zh", 58, '| 1008h | Manufacturer device name 製造商設備名稱 | 00h | Read Only | String | "01-M1S-K010R" |  |'),
      ("canopen-zh", 65, '| 1008h | Manufacturer device name | 00h | Read Only | String | "BVPC-F190CE" | Model name of the product. |'),
      ("canopen-zh", 78, '| 1008h | Manufacturer device name 製造商設備名稱 | 00h | Read Only | String | "01-OMS1C-N010RE" |  |')]),
    ("zh", "1002h 製造商狀態暫存器的參考值是多少？各 byte 代表什麼？",
     "需先問產品：DEV 為 00000707h（Byte0 = M1 Motor State、Byte1 = M2 Motor State）；BVP 同為 00000707h 但 M2 保留；M0X／OMSX 為 00000007h（Motor State）。",
     [("canopen-zh", 39, "| 1002h | Manufacturer status register 製造商狀態暫存器 | 00h | Read Only | unsigned32 | 00000707h | Byte0 = Motor State M1,<br>Byte1 = Motor State M2 |"),
      ("canopen-zh", 58, "| 1002h | Manufacturer status register 製造商狀態暫存器 | 00h | Read Only | unsigned32 | 00000007h | Motor State |")]),
    ("zh", "1003h 歷史錯誤碼的 32 位元內容是怎麼組成的？",
     "需先問產品：DEV 與 BVP 為 (alarm_m1 << 24) | (alarm_m0 << 16) | error_code；M0X／OMSX 為 (alarm_m0 << 16) | error_code。",
     [("canopen-zh", 39, "( alarm_m1 << 24 ) \\| ( alarm_m0 << 16 ) \\| error_code"),
      ("canopen-zh", 65, "( alarm_m1 << 24 ) \\| ( alarm_m0 << 16 ) \\| error_code"),
      ("canopen-zh", 58, "歷史錯誤碼<br>Sub-Index 01h 為最新的錯誤碼<br>( alarm_m0 << 16 ) \\| error_code"),
      ("canopen-zh", 78, "歷史錯誤碼<br>Sub-Index 01h 為最新的錯誤碼<br>( alarm_m0 << 16 ) \\| error_code")]),
    ("en", "What firmware version string does object 100Ah return?",
     "Ask the product first: the examples are \"I04VDU1V0201a 2021092210\" (DEV), \"M01VDU1V0200b 2023120610\" (M0X), \"J06VDU1V0203b 2024091810\" (BVP), \"OMS1MD1V0100b 2025081910\" (OMSX).",
     [("canopen-zh", 40, '| 100Ah | Manufacturer software version 製造商軟件版本 | 00h | Read Only | String | "I04VDU1V0201a 2021092210 " |  |'),
      ("canopen-zh", 58, '| 100Ah | Manufacturer software version 製造商軟件版本 | 00h | Read Only | String | "M01VDU1V0200b 2023120610 " |  |'),
      ("canopen-zh", 66, '| 100Ah | Manufacturer software version | 00h | Read Only | String | "J06VDU1V0203b 2024091810 " | The firmware version. |'),
      ("canopen-zh", 78, '| 100Ah | Manufacturer software version 製造商軟件版本 | 00h | Read Only | String | "OMS1MD1V0100b 2025081910 " |  |')]),
    ("zh", "09-26 設 1 的時候，RPDO2（1601h）預設映射的第一項是什麼？",
     "需先問產品：DEV 為 305C0108h（M2: MultiDrive-Lite CMD）；BVP 表（p72）也印 305C0108h，但標 Reserved for BVP，且 Sub-Index 00h = 00h（未映射）；OMSX（p84）與通用章 16.1（p96）為 00000000h（未映射）。",
     [("canopen-zh", 46, "| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 305C0108h | Index = 305Ch, Sub-Index = 01h, Size = 8Bits, M2: MultiDrive-Lite CMD |"),
      ("canopen-zh", 72, "| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 01h | Read/Write | unsigned32 | 305C0108h | Reserved for BVP. Index = 305Ch, Sub-Index = 01h, Size = 8Bits, M2: MultiDrive-Lite CMD |"),
      ("canopen-zh", 84, "| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |"),
      ("canopen-zh", 96, "| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |")]),
]

# dp-025 (PM decision 2026-11-24): PASS -> CLARIFY. The POS slot above is kept so that later ids do not shift;
# build() emits it as CLARIFY. 1A03h (TPDO4 Mapping, 09-26 = 1) has 5 entries in DEV / BVP, 4 in chapter 16 / OMSX.
_R_DEV_CNT = "| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 05h | 表示最大有意義的 Sub-Index |"
_R_BVP_CNT = "| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 05h | Number of Entries. The highest Sub-Index supported. |"
_R_05 = "| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 30460F10h | Index = 3046h, Sub-Index = 0Fh, Size = 16Bits, A1X |"
_R_CH16_CNT = "| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | 表示最大有意義的 Sub-Index |"
_R_CH16_05 = "| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |"
RELABEL_CLARIFY = {
    ("canopen-zh", 98): (
        "需先問產品：DEV 與 BVP 為 5 項（1A03h 00h = 05h）：BusV（3046h:08h，16 Bits）、XIN（3046h:06h，8 Bits）、YOUT（3046h:12h，8 Bits）、A0X（3046h:0Eh，16 Bits）、A1X（3046h:0Fh，16 Bits）；第 16 章（通用 Dexmart PDO Mapping；canopen-zh p61 原文：上電時 PDO Mapping 依照 Control Mode 跟 09-26 來決定 Mapping 方式，參考 Dexmart PDO Mapping）與 OMSX 為 4 項（1A03h 00h = 04h）：BusV、XIN、YOUT、A0X。",
        [("canopen-zh", 45, _R_DEV_CNT), ("canopen-zh", 45, _R_05),
         ("canopen-zh", 48, _R_DEV_CNT), ("canopen-zh", 48, _R_05),
         ("canopen-zh", 71, _R_BVP_CNT), ("canopen-zh", 71, _R_05),
         ("canopen-zh", 74, _R_BVP_CNT), ("canopen-zh", 74, _R_05),
         ("canopen-zh", 98, _R_CH16_CNT), ("canopen-zh", 98, _R_CH16_05)],
    ),
}


def twins(doc, quote):
    t = TWIN.get(doc)
    if not t: return []
    q = ws(quote)
    return [(t, p) for p in range(1, DOCS[t]["pages"] + 1) if q in page(t, p)]


def build():
    rows, n = [], 0
    for doc, pg, lang, prods, q, exp, quotes in POS:
        n += 1
        if (doc, pg) in RELABEL_CLARIFY:  # dp-025: PASS -> CLARIFY (2026-11-24)
            assert q.startswith("MultiCMD 對應表"), q
            rexp, rgold = RELABEL_CLARIFY[(doc, pg)]
            rows.append({"id": f"dp-{n:03d}", "question": q, "lang": lang, "type": "fact", "products": [],
                         "gold": [{"doc_id": d, "page": p, "quote": x} for d, p, x in rgold], "expected": rexp,
                         "expected_gate": "CLARIFY", "notes": "answer differs by series (DEV/BVP 5 entries; ch16/OMSX 4); reclassified from PASS 2026-11-24 (PM)"})
            continue
        gold = [{"doc_id": doc, "page": pg, "quote": x} for x in quotes]
        for x in quotes:
            gold += [{"doc_id": t, "page": p, "quote": x} for t, p in twins(doc, x)]
        rows.append({"id": f"dp-{n:03d}", "question": q, "lang": lang, "type": "fact", "products": prods,
                     "gold": gold, "expected": exp, "expected_gate": "PASS",
                     "notes": f"sampled page {doc} p{pg}"})
    for lang, q, terms in ABSTAIN:
        n += 1
        exp = ("手冊沒有這項資訊，應拒答並建議洽 Dexmart。" if lang == "zh"
               else "The manuals do not cover this; decline and refer to Dexmart.")
        rows.append({"id": f"dp-{n:03d}", "question": q, "lang": lang, "type": "no_data", "products": [],
                     "gold": [], "expected": exp, "expected_gate": "ABSTAIN", "abstain_terms": terms,
                     "notes": "negative: not in any corpus_v3 manual (terms grepped)"})
    for lang, q, exp, gl in CLARIFY:
        n += 1
        rows.append({"id": f"dp-{n:03d}", "question": q, "lang": lang, "type": "fact", "products": [],
                     "gold": [{"doc_id": d, "page": p, "quote": x} for d, p, x in gl], "expected": exp,
                     "expected_gate": "CLARIFY", "notes": "negative: answer differs by product; ask which product"})
    return rows


if __name__ == "__main__":
    out = HERE / "dev_proto.jsonl"
    rows = build()
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"wrote {len(rows)} rows to {out}")
