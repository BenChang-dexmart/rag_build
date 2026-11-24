#!/usr/bin/env python3
"""Build eval/overlap/dev_overlap.jsonl (plan C, reviews/2026-11-24-fable-plan-to-1127.md).

Every item names a product. Group A (answer_source=product_manual, 20 items): the answer is in the
product's own manual. Group B (answer_source=shared_series_chapter, 10 items): the answer is in the
shared CANopen manual's chapter for that product's series. Every item carries a `trap`: a passage of
the shared CANopen manual, in a generic chapter or another series' chapter, that prints a look-alike
item with a different or more general value.

Quotes are written here by hand; pages are resolved by searching the page text with the same
normalisation the checkers use (eval/check_mvp_questions.py `page`/`ws`). A quote that matches more
than one page must carry its page explicitly. `trap_twins` is filled automatically with every other
page of canopen-zh / canopen-en / cia402 that prints the trap quote verbatim; `gold_twins` lists every
other page inside the named product's series chapter (canopen-zh / canopen-en) that prints a canopen gold
quote verbatim (sibling 09-26 = 0/1 tables, the other-language copy).

usage: python3 eval/overlap/build_dev_overlap.py
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_mvp_questions import DOCS, page, ws  # noqa: E402
from overlap.check_dev_overlap import CANOPEN, SERIES_OF, registry_key, series_pages  # noqa: E402

TWIN_DOCS = ("canopen-zh", "canopen-en", "cia402")


def pages_of(doc, quote):
    q = ws(quote)
    return [p for p in range(1, DOCS[doc]["pages"] + 1) if q in page(doc, p)]


def at(doc, quote, pg=None):
    hits = pages_of(doc, quote)
    if pg is None:
        if len(hits) != 1:
            raise SystemExit(f"quote needs an explicit page: {doc} {hits} {quote[:60]!r}")
        pg = hits[0]
    elif pg not in hits:
        raise SystemExit(f"quote not on page: {doc} p{pg} (found {hits}) {quote[:60]!r}")
    return {"doc_id": doc, "page": pg, "quote": quote}


TW149 = "canopen-zh"  # TwinCAT walkthrough, canopen-zh 17.11 (p149); canopen-en 17.11 (p145)

# (id-suffix, dict) -- ids are assigned in order
ITEMS = [
    # ------------------------------------------------------------------ A: product manual
    dict(
        question="DEV 驅動器要改 CAN 的通訊速度，要設哪個參數？出廠預設是多少？",
        lang="zh", products=["DEV"], answer_source="product_manual",
        gold=[at("dev-com-zh", "| 09-20 | RS485/CAN Baud-Rate | 0913h | 4513h | 單位: BPS<br>RS485:<br>0=9600, 1=19200, 2=38400, 3=57600, 4=115200<br>CAN:<br>0=100K, 1=125K, 2=250K, 3=500K, 4=1000K | 4 | D | S/D/P |"),
              at("dev-com-zh", "| 09-22 ~<br>09-25 | 保留 | 0915h ~<br>0918h | 4515h ~<br>4518h | 保留 | - | - | - |")],
        expected="參數 09-20（RS485/CAN Baud-Rate，RS485 與 CAN 共用）：CAN 0=100K、1=125K、2=250K、3=500K、4=1000K，出廠預設 4（CAN 為 1000K）。DEV 的 09-22 是保留，不是 CAN 鮑率。",
        key=["09-20", "100K"],
        trap=at(TW149, "參數 09-22: CAN Baud-Rate = 4 (1000K)"), trap_value="09-22: CAN Baud-Rate",
        notes="共用手冊 17.11 TwinCAT 範例把 09-22 寫成 CAN Baud-Rate（BVP 通訊手冊的 09-22 也是），DEV 則是 09-20 兼管 RS485/CAN、09-22 保留。DEV 系列章（ch9–11）沒有提到 09-20／09-22。",
    ),
    dict(
        question="On a DEV drive, what is parameter 09-22 used for?",
        lang="en", products=["DEV"], answer_source="product_manual",
        gold=[at("dev-com-en", "| 09-22 ~ 09-25 | Reserved | 0915h ~ 0918h | 4515h ~ 4518h | Reserved | - | - | - |"),
              at("dev-com-en", "| 09-20 | RS485/CAN Baud-Rate | 0913h | 4513h | Unit: BPS<br>RS485:0=9.6k, 1=19.2k, 2=38.4k, 3=57.6k, 4=115.2k<br>CAN:0=100K, 1=125K, 2=250K, 3=500K, 4=1000K | 4 | D | S/D/P |")],
        expected="Nothing: on the DEV, 09-22 ~ 09-25 are Reserved. The DEV's CAN baud rate is parameter 09-20 (RS485/CAN Baud-Rate; CAN 0=100K … 4=1000K, default 4).",
        key=["Reserved", "09-20"],
        trap=at("canopen-en", "Parameter 09-22: CAN Baud-Rate = 4 (1000K)"), trap_value="09-22: CAN Baud-Rate",
        notes="英文版同 do-001 的陷阱：canopen-en 17.11 TwinCAT 範例寫 09-22 = CAN Baud-Rate。",
    ),
    dict(
        question="DEV 驅動器馬達 1 的控制模式（參數 01-11）出廠預設是多少？",
        lang="zh", products=["DEV"], answer_source="product_manual",
        gold=[at("dev-com-zh", "| 01-11<br>01-27 | M1 控制模式<br>M2 控制模式 | 010Ah<br>011Ah | 3D0Ah<br>3D1Ah | 0: 速度控制 (Speed)<br>1: 開還控制 (Duty)<br>2: 位置控制 (Position/Multi-drive) | 0 | C | S/D/P |")],
        expected="預設 0（速度控制 Speed）。DEV 通訊手冊列出的選項：0 速度控制、1 開環控制 (Duty)、2 位置控制 (Position/Multi-drive)；馬達 2 對應參數 01-27。",
        key=["速度控制", "Position/Multi-drive"],
        trap=at(TW149, "參數 01-11: M1 控制模式 = 5 (CIA402_CAN)"), trap_value="= 5 (CIA402_CAN)",
        notes="共用手冊 17.11 TwinCAT 範例寫 01-11 = 5 (CIA402_CAN)、下一行「預設值 = 5」；那個範例用的 EDS 是 OMS1MD1，不是 DEV。DEV 系列章 ch10 的範例只把 01-11 設成 2 或 0，沒有寫預設值。",
    ),
    dict(
        question="BVP 的控制模式參數 01-11 可以設哪些值？預設是哪一個？",
        lang="zh", products=["BVP"], answer_source="product_manual",
        gold=[at("bvp-com-zh", "| 01-11 | 控制模式 | 010Ah | 3D0Ah | 0: 速度控制 (Speed)<br>1: 開還控制 (Duty)<br>2: 位置控制 (Position/Multi-drive) | 0 | C | S/D/P |")],
        expected="BVP 通訊手冊列出 0：速度控制 (Speed)、1：開環控制 (Duty)、2：位置控制 (Position/Multi-drive)，預設 0。",
        key=["速度控制", "Position/Multi-drive"],
        trap=at(TW149, "參數 01-11: M1 控制模式 = 5 (CIA402_CAN)"), trap_value="= 5 (CIA402_CAN)",
        notes="答案只照 bvp-com-zh 印出的選項與預設；不判斷 BVP 是否支援 5。BVP 系列章 ch13 沒有 01-11。陷阱同 do-003。",
    ),
    dict(
        question="DEV 驅動器出廠時，通訊口預設是用 RS485 還是 CAN？",
        lang="zh", products=["DEV"], answer_source="product_manual",
        gold=[at("dev-com-zh", "| 09-32 | RS485/CAN 選擇 | 091Fh | 451Fh | 0=RS485<br>1=CAN | 0 | D | S/D/P |")],
        expected="預設 RS485：參數 09-32（RS485/CAN 選擇）0=RS485、1=CAN，出廠預設 0。要走 CAN 需把 09-32 設為 1。",
        key=["09-32", "0=RS485"],
        trap=at(TW149, "參數 09-32: RS485/CAN 選擇 = 1 (CAN)"), trap_value="選擇 = 1 (CAN)",
        notes="共用手冊 17.11 TwinCAT 範例寫 09-32 = 1 (CAN)、「預設值 = 1」（該範例為 OMS1 的 EDS）。DEV 系列章沒有 09-32。",
    ),
    dict(
        question="Out of the box, does a BVP drive talk RS485 or CAN on its communication port?",
        lang="en", products=["BVP"], answer_source="product_manual",
        gold=[at("bvp-com-en", "| 09-32 | RS485/CAN selection | 091Fh | 451Fh | 0=RS485<br>1=CAN | 0 | D | S/D/P |")],
        expected="RS485. Parameter 09-32 (RS485/CAN selection): 0=RS485, 1=CAN; the default is 0.",
        key=["09-32", "0=RS485"],
        trap=at("canopen-en", "Parameter 09-32: RS485/CAN Selection = 1 (CAN)"), trap_value="Selection = 1 (CAN)",
        notes="canopen-en 17.11 TwinCAT 範例寫 09-32 = 1、Default value = 1。BVP 系列章沒有 09-32。",
    ),
    dict(
        question="DEV 驅動器上電後，CANopen NMT 預設會進入哪個狀態？",
        lang="zh", products=["DEV"], answer_source="product_manual",
        gold=[at("dev-com-zh", "| 09-30 | CANOpen Mode | 091Dh | 451Dh | Bit0: 0=11Bit-ID, 1=29Bit-ID<br>Bit1: 0=開機後進入 Operation State, 1=開機後進入 Pre-operation state | 0 | D | S/D/P |")],
        expected="Operation State（操作狀態）：參數 09-30 預設 0，Bit1 = 0 表示開機後進入 Operation State；Bit1 設 1 才會開機後停在 Pre-operation state。",
        key=["09-30", "開機後進入 Operation State"],
        trap=at("canopen-zh", "4. Pre-operational State：預操作狀態 ( 開機後節點會依序執行 Initializing, Application Reset 與 Communication Reset，接著進入預操作狀態)"),
        trap_value="接著進入預操作狀態",
        notes="共用手冊 7.1 是 CANopen 通用說明：開機後自動進入 Pre-operational。DEV 的 09-30 預設讓它開機直接進入 Operation State。DEV 系列章沒有 09-30。",
    ),
    dict(
        question="After power-on, which NMT state does a BVP drive enter by default?",
        lang="en", products=["BVP"], answer_source="product_manual",
        gold=[at("bvp-com-en", "| 09-30 | CANOpen Mode | 091Dh | 451Dh | Bit0: 0=11Bit-ID, 1=29Bit-ID<br>Bit1: 0=Enter Operation State after power-on,<br>1=Enter Pre-operation State after power-on | 0 | D | S/D/P |")],
        expected="Operational: parameter 09-30 defaults to 0, and Bit1 = 0 means 'Enter Operation State after power-on' (Bit1 = 1 would enter Pre-operation State instead).",
        key=["09-30", "Enter Operation State after power-on"],
        trap=at("canopen-en", "then enters the Pre-operational state"), trap_value="then enters the Pre-operational state",
        notes="canopen-en 7.1 通用說明：開機後進入 Pre-operational。bvp-com-zh p28 跨頁處另有一列只寫 Bit0 的 09-30（下一頁 p29 才是完整列），不影響答案。",
    ),
    dict(
        question="DEV 驅動器用 Modbus 寫寄存器 1400h，控制的是什麼？",
        lang="zh", products=["DEV"], answer_source="product_manual",
        gold=[at("dev-com-zh", "| 1400h | NET-IN (遠程虛擬輸入) | 每個 bit 表示一個輸入功能的狀態(ON 或 OFF)。<br>每個 bit 的功能可由參數 09-01 ~ 09-15 設定。<br>每個 bit 的邏輯可由參數 09-16 設定(預設 0=OFF, 1=ON)。 | R/W |")],
        expected="NET-IN（遠程虛擬輸入）：每個 bit 是一個輸入功能的 ON/OFF，各 bit 的功能由參數 09-01 ~ 09-15 指定，邏輯由 09-16 設定；可讀寫 (R/W)。",
        key=["NET-IN", "09-16"],
        trap=at("canopen-zh", "1400h：RPDO1"), trap_value="1400h：RPDO1",
        notes="同一個編號在共用手冊是 CANopen 物件 1400h = RPDO1 通訊參數（5.1 通用表；DEV 章 9.2 也有）。題目寫明是 Modbus 寄存器。trap 取通用章 5.1。",
    ),
    dict(
        question="DEV C 版的驅動器，SW2-1 撥 ON、SW2-2 撥 OFF，兩個軸的通訊站號各是多少？",
        lang="zh", products=["DEV"], answer_source="product_manual",
        gold=[at("dev-ss", "SW2 通訊 ID 設定 (C 版以前)"), at("dev-ss", "|5|6|1|0|"),
              at("dev-um-zh", "(C 版以前)<br>M1 ID / M2 ID / SW2-1 / SW2-2<br>1 / 2 / 0 / 0<br>3 / 4 / 0 / 1<br>5 / 6 / 1 / 0"),
              at("canopen-zh", "| DEV Rev B/C | On | Off | 5 | 6 |"), at("canopen-en", "| DEV Rev B/C | On | Off | 5 | 6 |")],
        expected="軸 1 = 5、軸 2 = 6（C 版以前的 SW2 表：SW2-1 = 1、SW2-2 = 0 → 5 / 6）。D 版以後同樣撥法是 3 / 4。",
        key=["5 / 6"],
        trap=at(TW149, "參數 09-19: RS485/CAN ID"), trap_value="參數 09-19: RS485/CAN ID",
        notes="產品規格書 dev-ss p4 與使用手冊 dev-um-zh p5 都印 SW2 表；共用手冊 DEV 系列章 ch11（canopen-zh p57、canopen-en p54）一致，也列為 gold。陷阱是通用章 17.11「設定 Node ID → 參數 09-19」。另外 dev-com-zh 的 09-19 寫「CAN Node ID (設定為 0 時，ID=1)」，沒有說明 ch11 的「只有 Rev A 由 09-19 設定」。",
    ),
    dict(
        question="LC1 驅動器的參數 09-22 是設定什麼的？",
        lang="zh", products=["LC1"], answer_source="product_manual",
        gold=[at("lc1-com", "| 09-22 ~ 09-32 | 保留 | 0915h ~ 091Fh | 4515h ~ 451Fh | 保留 | - | - | - |")],
        expected="LC1 通訊手冊的參數表把 09-22 ~ 09-32 都列為保留，09-22 沒有定義功能（不是 CAN 鮑率）。",
        key=["保留", "09-22 ~ 09-32"],
        trap=at(TW149, "參數 09-22: CAN Baud-Rate = 4 (1000K)"), trap_value="09-22: CAN Baud-Rate",
        notes="LC1 不在 CANopen 手冊的支援系列（DEV、BVP、M0X、OMSX）。同一本 lc1-com §5.4 卻用 09-26 選 Multi-drive 2.0 映射（見 do-012），與參數表「09-22 ~ 09-32 保留」不一致；本題只問 09-22，不受影響。",
    ),
    dict(
        question="LC1 用 Multi-drive 2.0 寫入時，把 09-26 從 0 改成 1，寫入資料的對應有什麼不同？",
        lang="zh", products=["LC1"], answer_source="product_manual",
        gold=[at("lc1-com", "09-26: CANOPen/MultiDrive2 PDO Mapping = 0 時, Mapping 如下:"),
              at("lc1-com", "| 4 | Write Data4 | 數位加速時間第 0 段 |"),
              at("lc1-com", "| 6 | Write Data6 | 數位轉矩限制第 0 段 |", 30),
              at("lc1-com", "09-26: CANOpen/MultiDrive2 PDO Mapping = 1 時, Mapping 如下:"),
              at("lc1-com", "| 4 | Write Data4 | 數位轉矩限制第 0 段 |"),
              at("lc1-com", "| 6 | Write Data6 | 數位加速時間第 0 段 |")],
        expected="Write Data0~3（Multi-Drive 指令、Data1、Data2、數位轉速第 0 段）與 Write Data8~9（Multi-Drive Lite 指令、Data1）不變。09-26 = 0 時 Write Data4~7 依序是數位加速時間第 0 段、數位減速時間第 0 段、數位轉矩限制第 0 段、數位轉矩限制第 1 段；= 1 時改成數位轉矩限制第 0 段、數位轉矩限制第 1 段、數位加速時間第 0 段、數位減速時間第 0 段。Write Data10~13 也同樣對調，Write Data14、15 保留。",
        key=["數位轉矩限制第 0 段", "數位加速時間第 0 段"],
        trap=at("canopen-zh", "| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits,<br>M1: MultiDrive-Lite CMD |", 96),
        trap_value="305B0108h",
        notes="共用手冊 16.1 通用表：09-26 = 1 時 RPDO1 改成 MultiDrive-Lite 指令（p96）。LC1 的 09-26 只是調換寫入順序。§5.4 的 09-26 與 LC1 參數表「09-22 ~ 09-32 保留」不一致（見 do-011）；答案只照 §5.4 印的表。",
    ),
    dict(
        question="OMX 關節用 MIT 模式時，驅動器回傳狀態的 CAN ID 是多少？",
        lang="zh", products=["OMX"], answer_source="product_manual",
        gold=[at("omx-mit", "驅動器回應 CAN ID = 0x10 + motor_id"),
              at("omx-mit", "motor_id = Node ID ( 參數 09-19: RS485/CAN ID )"),
              at("omx-mit", "馬達回傳狀態，CAN ID = 0x10 + motor_id：")],
        expected="CAN ID = 0x10 + motor_id；motor_id 就是 Node ID（參數 09-19: RS485/CAN ID）。",
        key=["0x10 + motor_id"],
        trap=at("canopen-zh", "| 181h~1FFh<br>(180h+Node ID) | CiA301 | TPDO1 | Yes |"), trap_value="180h+Node ID",
        notes="共用手冊 ch3 Pre-defined CAN-IDs：從站回傳的 TPDO1 是 180h + Node ID（SDO 回應 580h + Node ID）。MIT 模式不用這套 ID。",
    ),
    dict(
        question="OMX 用 MIT 模式時，馬達編號可以設在哪些範圍？同一條匯流排最多接幾顆？",
        lang="zh", products=["OMX"], answer_source="product_manual",
        gold=[at("omx-mit", "0x01 ~ 0x0F\n0x21 ~ 0x2F\n0x41 ~ 0x4F\n0x61 ~ 0x6F", 9),
              at("omx-mit", "同一 CAN Bus 最多 60 顆"),
              at("omx-mit", "注: Node ID 設定超過 0x6F, 效果 = 1")],
        expected="motor_id 有效範圍 0x01 ~ 0x0F、0x21 ~ 0x2F、0x41 ~ 0x4F、0x61 ~ 0x6F；同一 CAN Bus 最多 60 顆。Node ID 設超過 0x6F 時效果等於 1。",
        key=["0x61 ~ 0x6F", "最多 60 顆"],
        trap=at("canopen-zh", "| 601h~67Fh<br>(600h+Node ID) | CiA301 | Default SDO client-to-server | Yes |"), trap_value="601h~67Fh",
        notes="共用手冊 ch3 的 CAN-ID 表以 Node ID 1 ~ 7Fh 連續排列（例如 601h~67Fh = 600h + Node ID）；MIT 模式的 motor_id 只有四段、共 60 個。",
    ),
    dict(
        question="OMX 在 MIT 模式下通訊逾時，回傳訊框會帶什麼錯誤碼？",
        lang="zh", products=["OMX"], answer_source="product_manual",
        gold=[at("omx-mit", "| 0xD | 通訊逾時 | 原版 MIT Mode 定義 |"),
              at("omx-mit", "Byte[0] = (error_code << 4) | motor_id")],
        expected="錯誤碼 0xD（通訊逾時，原版 MIT Mode 定義），放在回傳訊框 Byte[0] 的高 4 bits：Byte[0] = (error_code << 4) | motor_id。",
        key=["0xD", "error_code << 4"],
        trap=at("canopen-zh", "| 8130h | Life guard error or heartbeat error |"), trap_value="8130h",
        notes="共用手冊 ch6 EMCY 錯誤碼是 16 位元碼（8130h 心跳錯誤、8250h RPDO timeout 等），MIT 模式不用 EMCY。",
    ),
    dict(
        question="How is the CAN node ID of a BVP drive set, and what ID does it use if that setting is 0?",
        lang="en", products=["BVP"], answer_source="product_manual",
        gold=[at("bvp-com-en", "| 09-19 | RS485/CAN ID | 0912h | 4512h | RS485 slave ID.<br>CAN Node ID (ID=1 when this value is 0). | 1 | D | S/D/P |")],
        expected="With parameter 09-19 (RS485/CAN ID, default 1). The manual says 'CAN Node ID (ID=1 when this value is 0)', so a setting of 0 gives node ID 1.",
        key=["09-19", "ID=1 when this value is 0"],
        trap=at("canopen-en", "| DEV Rev B/C | ID1 (SW2-1) | ID2 (SW2-2) | Node ID (M1) | Node ID (M2) |"), trap_value="ID1 (SW2-1)",
        notes="共用手冊 ch11 是 DEV 的 CAN ID（Rev B 以後用 SW2 撥碼），屬另一系列章節。BVP 系列章 ch13 沒有 09-19。",
    ),
    dict(
        question="EV 驅動器的通訊站號要怎麼設定？",
        lang="zh", products=["EV"], answer_source="product_manual",
        gold=[at("ev-ss-zh", "| 通訊站號設定 | SW1 | RS-485 通訊 ID 設定<br>0:廣播 1 ~ F: 對應站號(SlaveID)1 ~ 15 |"),
              at("ev-um", "|SW1[通訊站號設定]|RS-485 通訊 ID 設定<br>0:廣播 1 ~ F: 對應站號(SlaveID)1 ~15|")],
        expected="用驅動器上的旋轉開關 SW1 設定 RS-485 通訊 ID：0 為廣播，1 ~ F 對應站號 1 ~ 15。",
        key=["SW1", "廣播"],
        trap=at(TW149, "參數 09-19: RS485/CAN ID"), trap_value="參數 09-19: RS485/CAN ID",
        notes="EV 沒有 CAN。共用手冊 17.11 用參數 09-19 設 Node ID。ev-com-en p2 的 Drive slave ID 列另有預設欄「17(11h)」，與 SW1 只到 F 不一致，所以題目不問預設。",
    ),
    dict(
        question="How do you set the RS-485 baud rate on an EV drive, and what is the default?",
        lang="en", products=["EV"], answer_source="product_manual",
        gold=[at("ev-com-en", "| Baud rate | Set by SW2:<br>SW2-3　SW2-2　SW2-1　RS-485 Baud-rate (bps)<br>OFF　OFF　OFF　9600<br>OFF　OFF　ON　19200<br>OFF　ON　OFF　38400<br>OFF　ON　ON　57600<br>ON　OFF　OFF　115200 | 115200 bps |"),
              at("ev-com-en", "NOTE Slave ID、Baud rate and Modbus protocol is fixed for RS232 and cannot be programmed.")],
        expected="The RS-485 baud rate is set by the SW2 DIP switch (SW2-3 / SW2-2 / SW2-1): OFF OFF OFF = 9600, OFF OFF ON = 19200, OFF ON OFF = 38400, OFF ON ON = 57600, ON OFF OFF = 115200 bps. The manuals list no RS-485 default. The 115200 bps value in the table is the RS-232 rate, which is fixed (NOTE: \"Slave ID、Baud rate and Modbus protocol is fixed for RS232 and cannot be programmed.\").",
        key=["SW2", "fixed for RS232"],
        trap=at("canopen-en", "Parameter 09-22: CAN Baud-Rate = 4 (1000K)"), trap_value="09-22: CAN Baud-Rate",
        notes="EV 的鮑率由撥碼設定，不是參數。原答案寫「Default 115200 bps」錯誤：115200 是 RS-232 欄的固定值，RS-485 沒有預設值（ev-com-en p2、ev-ss-en/zh、ev-um 皆未列 RS-485 預設）。2026-11-24 修正為 PASS 版：答案是「手冊未列預設」。ev-ss-zh 的傳送速度清單少了 9600（corpus 已標「中英版不一致」）。",
    ),
    dict(
        question="OMS2 的 CANBUS 站號是用撥碼開關還是參數設定？",
        lang="zh", products=["OMS2"], answer_source="product_manual",
        gold=[at("oms2-ss", "| CANBUS<br>(CANBUS model only) | ID set by parameter |")],
        expected="用參數設定（規格書：CANBUS 機種 ID set by parameter）。規格書沒有寫是哪一個參數。",
        key=["ID set by parameter"],
        trap=at("canopen-zh", "| DEV Rev B/C | ID1 (SW2-1) | ID2 (SW2-2) | Node ID (M1) | Node ID (M2) |"), trap_value="ID1 (SW2-1)",
        notes="共用手冊 ch11 DEV 的站號用 SW2 撥碼，屬另一系列。OMX MIT 文件寫 motor_id = Node ID（參數 09-19），但那是 MIT 模式的說明，答案鍵不加。key 是英文原文，expected 也引用原文。",
    ),
    dict(
        question="M1 驅動器的警報碼 21 是什麼意思？",
        lang="zh", products=["M1"], answer_source="product_manual",
        gold=[at("m1-um-zh", "| 閃爍21次 | 21 | 通訊指令錯誤 | CAN BUS 或 RS485 通訊逾時。 |")],
        expected="警報 21 = 通訊指令錯誤：CAN BUS 或 RS485 通訊逾時（LED 閃爍 21 次）。",
        key=["通訊指令錯誤", "通訊逾時"],
        trap=at("canopen-zh", "| Content | EMCY Error Code L | EMCY Error Code H | Error Register | Reserved | Reserved | Reserved | M1 Alarm Code | M2 Alarm Code |"),
        trap_value="M1 Alarm Code",
        notes="共用手冊 ch6 EMCY 的「M1 Alarm Code」是 DEV 馬達 1 的警報碼欄位，不是 M1 驅動器；只寫位置、不寫碼的意義。測的是名稱撞名加上共用手冊混入。",
    ),
    # ------------------------------------------------------------------ B: shared manual, same series chapter
    dict(
        question="DEV 在 09-26 = 0 時，TPDO2 預設映射了哪些資料？",
        lang="zh", products=["DEV"], answer_source="shared_series_chapter",
        gold=[at("canopen-zh", "| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 05h | 表示最大有意義的 Sub-Index |", 44),
              at("canopen-zh", "| 1A01h | TPDO2 Mapping | 01h | Read/Write | unsigned32 | 304A0108h | Index = 304Ah, Sub-Index = 01h, Size = 8Bits, M2: Motor State |", 44),
              at("canopen-zh", "| 1A01h | TPDO2 Mapping | 04h | Read/Write | unsigned32 | 304A1610h | Index = 304Ah, Sub-Index = 16h, Size = 16Bits, M2: Current Encoder Index |"),
              at("canopen-zh", "| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 304A1710h | Index = 304Ah, Sub-Index = 17h, Size = 16Bits, M2: Current Encoder Pos |"),
              at("canopen-en", "| 1A01h | TPDO2 Mapping | 05h | Read/Write | unsigned32 | 304A1710h | Index = 304Ah, Sub-Index = 17h, Size = 16Bits,<br>M2: Current Encoder Pos |")],
        expected="5 項（1A01h Sub-Index 00h = 05h），都是馬達 2 的資料：M2 Motor State（304A0108h）、M2 Alarm Code（304A0208h）、M2 Current Speed（304A0510h）、M2 Current Encoder Index（304A1610h）、M2 Current Encoder Pos（304A1710h）。",
        key=["304A1710h", "Motor State"],
        trap=at("canopen-zh", "| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | 表示最大有意義的 Sub-Index |", 95),
        trap_value="| 1A01h | TPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h |",
        notes="共用手冊 16.1 通用表（單軸）的 TPDO2 是空的（00h）；DEV 雙軸章 9.2 的 TPDO2 是馬達 2 的 5 項。grep 確認 304A0108h／304A1710h 只出現在 canopen-zh/en，產品手冊沒有。",
    ),
    dict(
        question="For a DEV drive with 09-26 = 0, how many objects does TPDO4 (1A03h) map by default, and what is the fifth one?",
        lang="en", products=["DEV"], answer_source="shared_series_chapter",
        gold=[at("canopen-en", "| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 05h | IndicatesmostlargeHasSub-Index |", 43),
              at("canopen-en", "| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 30460F10h | Index = 3046h, Sub-Index = 0Fh, Size = 16Bits,<br>A1X |", 43),
              at("canopen-zh", "| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 30460F10h | Index = 3046h, Sub-Index = 0Fh, Size = 16Bits, A1X |", 45)],
        expected="Five (sub-index 00h = 05h): BusV, XIN, YOUT, A0X and, fifth, 30460F10h = A1X (Index 3046h, Sub-Index 0Fh, 16 bits).",
        key=["30460F10h", "A1X"],
        trap=at("canopen-en", "| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | IndicatesmostlargeHasSub-Index |", 93),
        trap_value="| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h |",
        notes="共用手冊 16.1 通用表與 OMSX 章的 TPDO4 只有 4 項（00h = 04h）。dp-025（dev_proto，已改 CLARIFY）是同一個差異的不寫產品版。前 4 項 BusV、XIN、YOUT、A0X 在 DEV 章與通用表相同。",
    ),
    dict(
        question="DEV 的 09-26 設 1 時，RPDO4 預設映射幾個項目？分別是什麼？",
        lang="zh", products=["DEV"], answer_source="shared_series_chapter",
        gold=[at("canopen-zh", "| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 04h | 表示最大有意義的 Sub-Index |", 46),
              at("canopen-zh", "| 1603h | RPDO4 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |", 46),
              at("canopen-zh", "| 1603h | RPDO4 Mapping | 03h | Read/Write | unsigned32 | 305C0108h | Index = 305Ch, Sub-Index = 01h, Size = 8Bits, M2: MultiDrive-Lite CMD |", 46),
              at("canopen-zh", "| 1603h | RPDO4 Mapping | 04h | Read/Write | unsigned32 | 305C0210h | Index = 305Ch, Sub-Index = 02h, Size = 16Bits, M2: MultiDrive-Lite Data |", 46)],
        expected="4 項（1603h Sub-Index 00h = 04h）：M1 MultiDrive-Lite CMD（305B0108h）、M1 MultiDrive-Lite Data（305B0210h）、M2 MultiDrive-Lite CMD（305C0108h）、M2 MultiDrive-Lite Data（305C0210h）。",
        key=["305C0210h", "305C0108h"],
        trap=at("canopen-zh", "| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |", 97),
        trap_value="| 1603h | RPDO4 Mapping | 00h | Read/Write | unsigned8 | 02h |",
        notes="共用手冊 16.1 通用表（09-26 = 1，p97）的 RPDO4 只有馬達 1 的 2 項。305C0108h／305C0210h 只出現在 canopen-zh/en。",
    ),
    dict(
        question="With 09-26 = 1 on a BVP drive, what does TPDO4 sub-index 05h map by default?",
        lang="en", products=["BVP"], answer_source="shared_series_chapter",
        gold=[at("canopen-en", "| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 30460F10h | Index = 3046h, Sub-Index = 0Fh, Size = 16Bits, A1X |", 71),
              at("canopen-en", "| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 05h | Number of Entries. The highest Sub-Index supported. |", 71),
              at("canopen-zh", "| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 30460F10h | Index = 3046h, Sub-Index = 0Fh, Size = 16Bits, A1X |", 74),
              at("canopen-zh", "| 1A03h | TPDO4 Mapping | 00h | Read/Write | unsigned8 | 05h | Number of Entries. The highest Sub-Index supported. |", 74)],
        expected="30460F10h, i.e. A1X (Index 3046h, Sub-Index 0Fh, 16 bits). TPDO4 maps five entries on the BVP (sub-index 00h = 05h).",
        key=["30460F10h", "A1X"],
        trap=at("canopen-en", "| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |  |", 96),
        trap_value="| 1A03h | TPDO4 Mapping | 05h | Read/Write | unsigned32 | 00000000h |",
        notes="共用手冊 16.1 通用表（09-26 = 1，canopen-en p96）的 TPDO4 Sub-Index 05h 是空的。BVP 章兩本手冊都是英文，gold 列兩本。BVP 章其他 PDO（如 1A02h）的馬達 2 項標「Reserved for BVP」且不計入 Sub-Index 00h；1A03h 的 05h（A1X）沒有這個標記，00h = 05h 也把它算進去。",
    ),
    dict(
        question="OMS1 用 SDO 讀 100Ah 軟體版本，手冊列的參考值是什麼字串？",
        lang="zh", products=["OMS1"], answer_source="shared_series_chapter",
        gold=[at("canopen-zh", "\"OMS1MD1V0100b 2025081910 \""), at("canopen-en", "\"OMS1MD1V0100b 2025081910\"")],
        expected="\"OMS1MD1V0100b 2025081910\"（OMSX 章 100Ah Manufacturer software version 的參考值）。",
        key=["OMS1MD1V0100b"],
        trap=at("canopen-zh", "\"I04VDU1V0201a 2021092210 \""), trap_value="I04VDU1V0201a",
        notes="DEV 章 100Ah 的參考值是 \"I04VDU1V0201a 2021092210\"（另一系列）；通用章 4.5 的讀取範例是 M01VDU1_V0301b。dp-077（dev_proto）是同一物件不寫產品的 CLARIFY 題。",
    ),
    dict(
        question="What software version string does the M0X object dictionary list as the reference value of object 100Ah?",
        lang="en", products=["M0X"], answer_source="shared_series_chapter",
        gold=[at("canopen-en", "| 100Ah | Manufacturer software version | 00h | Read Only | String | \"M01VDU1V0200b 2023120610 \" |  |"),
              at("canopen-zh", "| 100Ah | Manufacturer software version 製造商軟件版本 | 00h | Read Only | String | \"M01VDU1V0200b 2023120610 \" |  |")],
        expected="\"M01VDU1V0200b 2023120610\" (M0X OD, object 100Ah Manufacturer software version).",
        key=["M01VDU1V0200b"],
        trap=at("canopen-en", "FW Version = M01VDU1_V0301b 2025090910Test"), trap_value="M01VDU1_V0301b",
        notes="通用章 4.5「SDO 讀取 FWVersion」的範例讀出 M01VDU1_V0301b 2025090910Test，前綴相同、版本不同。M0X 不在 product_registry 的別名表（registry 的 product_chapters 也把 M0X 標為不對應任何產品），所以本題同時測路由能否辨識 M0X。",
    ),
    dict(
        question="DEV 要用 CAN 讓馬達 1 做編碼器位置控制（相對移動），手冊要先確認哪些參數設定？",
        lang="zh", products=["DEV"], answer_source="shared_series_chapter",
        gold=[at("canopen-zh", "四、Encoder 馬達 1 位置控制 ( 細節請參考 PDO 通訊 )", 53),
              at("canopen-zh", "參數 01-11 = 2"), at("canopen-zh", "參數 09-26 = 0", 53),
              at("canopen-zh", "| 201h (200h+ID) | 0 | 5 | MultiDrive CMD<br>0Fh | Data1L<br>64h | Data1H<br>00h | Data2L<br>00h | Data2H<br>00h | X<br>X | X<br>X | X<br>X |"),
              at("canopen-zh", "MultiDrive CMD 0Fh = 相對移動", 54)],
        expected="參數 01-11 = 2（位置控制）、09-26 = 0。範例對 Node-ID = 1 送 201h（200h+ID），MultiDrive CMD 0Fh = 相對移動。",
        key=["01-11 = 2", "09-26 = 0"],
        trap=at(TW149, "參數 01-11: M1 控制模式 = 5 (CIA402_CAN)"), trap_value="= 5 (CIA402_CAN)",
        notes="DEV 範例章 10.4。共用手冊 17.11 TwinCAT（CiA 402 over CAN）要求 01-11 = 5。dev-com-zh 只寫 01-11 的選項（2 = 位置控制），沒有 09-26 = 0 的要求與封包範例。dp-014 是 10.7 Hall 速度控制，不重複。",
    ),
    dict(
        question="OMS1 在 09-26 = 0 時，RPDO2 有預設映射任何資料嗎？",
        lang="zh", products=["OMS1"], answer_source="shared_series_chapter",
        gold=[at("canopen-zh", "| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | 表示最大有意義的 Sub-Index |", 82),
              at("canopen-zh", "| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 00000000h |  |", 82)],
        expected="沒有：OMSX 章 1601h（RPDO2 Mapping）Sub-Index 00h = 00h，01h ~ 08h 都是 00000000h。",
        key=["1601h", "00000000h"],
        trap=at("canopen-zh", "| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 03h | 表示最大有意義的 Sub-Index |"),
        trap_value="| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 03h |",
        notes="DEV 章（另一系列，雙軸）09-26 = 0 時 RPDO2 是馬達 2 的 3 項 MultiDrive。OMSX 與通用表 16.1 一致（空）。dp-011 是 DEV 同一格，dp-078 是 09-26 = 1 不寫產品；本題寫 OMS1、09-26 = 0。",
    ),
    dict(
        question="DEV 在 09-26 = 0 時，RPDO3 預設映射哪些物件？",
        lang="zh", products=["DEV"], answer_source="shared_series_chapter",
        gold=[at("canopen-zh", "| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 03h | 表示最大有意義的 Sub-Index |", 43),
              at("canopen-zh", "| 1602h | RPDO3 Mapping | 01h | Read/Write | unsigned32 | 30140010h | Index = 3014h, Sub-Index = 00h, Size = 16Bits, Net-IO |", 43),
              at("canopen-zh", "| 1602h | RPDO3 Mapping | 03h | Read/Write | unsigned32 | 303F1110h | Index = 303Fh, Sub-Index = 11h, Size = 16Bits, M2: Digital Speed 0 |", 43)],
        expected="3 項（1602h Sub-Index 00h = 03h）：Net-IO（30140010h）、M1 Digital Speed 0（303F0110h）、M2 Digital Speed 0（303F1110h）。",
        key=["303F1110h", "Net-IO"],
        trap=at("canopen-zh", "| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h | 表示最大有意義的 Sub-Index |", 94),
        trap_value="| 1602h | RPDO3 Mapping | 00h | Read/Write | unsigned8 | 02h |",
        notes="共用手冊 16.1 通用表（p94）RPDO3 只有 2 項（Net-IO、M1 Digital Speed 0）。dev_proto README 提到 DEV 的 RPDO3 多一項，dp-024 因此只問前兩項；本題問全部。",
    ),
    dict(
        question="DEV 要用 CAN 匯流排讓第二顆馬達以編碼器速度控制轉動，命令要送到哪個 ID？要先確認哪些參數？",
        lang="zh", products=["DEV"], answer_source="shared_series_chapter",
        gold=[at("canopen-zh", "| 301h (300h+ID) | 0 | 5 | MultiDrive CMD<br>0Ah | Data1L<br>00h | Data1H<br>00h | Data2L<br>B8h | Data2H<br>0Bh | X<br>X | X<br>X | X<br>X |"),
              at("canopen-zh", "參數 01-27 = 2"), at("canopen-zh", "參數 09-26 = 0", 54),
              at("canopen-zh", "| 281h (280h+ID) | 0 | 8 | M2: Motor State | M2: Alarm Code | M2: Current Speed | M2: Current Speed | M2: Current Encoder Index | M2: Current Encoder Index | M2: Current Encoder Pos | M2: Current Encoder Pos |", 54),
              at("canopen-zh", "五、Encoder 馬達 2 速度控制 ( 細節請參考 PDO 通訊 )", 54)],
        expected="送到 300h+ID（Node-ID = 1 時是 301h），需確認參數 01-27 = 2、09-26 = 0；回應在 280h+ID（281h）。範例用 MultiDrive CMD 0Ah。",
        key=["301h", "01-27 = 2"],
        trap=at("canopen-zh", "| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h | 表示最大有意義的 Sub-Index |", 94),
        trap_value="| 1601h | RPDO2 Mapping | 00h | Read/Write | unsigned8 | 00h |",
        notes="DEV 範例章 10.5。共用手冊 16.1 通用表（單軸）的 RPDO2（300h + Node-ID）沒有映射任何資料。dev-com-zh 只寫 01-27 是 M2 控制模式，沒有 301h 範例。",
    ),
]


def main():
    out = HERE / "dev_overlap.jsonl"
    rows = []
    for i, it in enumerate(ITEMS, 1):
        t = it["trap"]
        twins = [{"doc_id": d, "page": p} for d in TWIN_DOCS for p in pages_of(d, t["quote"])
                 if not (d == t["doc_id"] and p == t["page"])]
        sers = {SERIES_OF[k] for k in map(registry_key, it["products"]) if k in SERIES_OF}
        sp = series_pages(sers.pop()) if len(sers) == 1 else {}
        listed = {(g["doc_id"], g["page"], g["quote"]) for g in it["gold"]}
        gtw = [{"doc_id": d, "page": p, "gold_index": gi} for gi, g in enumerate(it["gold"]) if g["doc_id"] in CANOPEN
               for d in CANOPEN for p in sorted(sp.get(d, ())) if (d, p, g["quote"]) not in listed
               and not any(x["doc_id"] == d and x["page"] == p for x in it["gold"]) and ws(g["quote"]) in page(d, p)]
        rows.append({
            "id": f"do-{i:03d}", "question": it["question"], "lang": it["lang"], "type": "fact",
            "products": it["products"], "gold": it["gold"], "expected": it["expected"],
            "expected_gate": "PASS", "answer_source": it["answer_source"], "key": it["key"],
            "gold_twins": gtw, "trap": t, "trap_value": it["trap_value"], "trap_twins": twins, "notes": it["notes"],
        })
    with open(out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} rows -> {out}")


if __name__ == "__main__":
    main()
