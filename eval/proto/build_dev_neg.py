#!/usr/bin/env python3
"""Write eval/proto/dev_neg.jsonl: 16 CLARIFY, 14 ABSTAIN and 10 PASS-control items drawn by sample_neg.py.

usage: python3 eval/proto/build_dev_neg.py

- OD items (CLARIFY from OD_DIFF groups, PASS from OD_SAME indices): gold rows are taken from the parsed
  tables of canopen-zh and canopen-en (every series chapter plus ch16.1) for the sub-indices the question
  asks about; the drawn series row (DEV first, or the first series that prints it) is the first gold entry.
- Product items: each quote is the md line matched by a regex on the given doc (exactly one match per
  page is required), so quotes are verbatim; `coverage` is the regex the checker re-greps over all
  corpus_v3/src/*.md to make sure every doc that prints the item is cited.
- Every item's notes start with `draw=<pick>` so the checker can tie it to the sampler's output.
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
from check_mvp_questions import ROOT  # noqa: E402
import sample_neg  # noqa: E402

SRC = {}


def lines(doc):
    if doc not in SRC:
        out, pg = [], 0
        for ln in (ROOT / "src" / f"{doc}.md").read_text(encoding="utf-8").splitlines():
            m = re.match(r"<!-- page (\d+) -->", ln)
            if m: pg = int(m[1]); continue
            out.append((pg, ln))
        SRC[doc] = out
    return SRC[doc]


def q(doc, rx, page=None):
    """The one md line of `doc` (optionally on `page`) matching regex `rx` -> gold entry."""
    hits = [(p, ln.strip()) for p, ln in lines(doc) if re.search(rx, ln) and (page is None or p == page)]
    if len(hits) != 1:
        raise SystemExit(f"{doc} p{page} /{rx}/: {len(hits)} matches {[h[0] for h in hits]}")
    return {"doc_id": doc, "page": hits[0][0], "quote": hits[0][1]}


T, _, _ = sample_neg.od_pools()
SER_ORDER = ["DEV", "M0X", "BVP", "OMSX", "CH16"]


def od(group, subs, docs=("canopen-zh", "canopen-en"), first="DEV", diff=True):
    rows = [r for r in sample_neg.od_gold(T, group if diff else group, diff=diff) if r["sub"] in subs and r["doc"] in docs]
    rows.sort(key=lambda r: (docs.index(r["doc"]), r["ser"] != first, subs.index(r["sub"]), SER_ORDER.index(r["ser"])))
    seen, gold = set(), []
    for r in rows:
        k = (r["doc"], r["page"], r["quote"])
        if k in seen: continue
        seen.add(k); gold.append({"doc_id": r["doc"], "page": r["page"], "quote": r["quote"]})
    return gold


ITEMS = []


def add(gate, lang, question, expected, gold, notes, typ="fact", **extra):
    ITEMS.append(dict(question=question, lang=lang, type=typ, products=[], gold=gold, expected=expected,
                      expected_gate=gate, notes=notes, **extra))


# ---------------------------------------------------------------- CLARIFY: CANopen per-series chapters
CH16 = "第 16 章 MultiCMD PDO Mapping 表（canopen-zh p61：上電時 PDO Mapping 依 Control Mode 與 09-26 決定，參考 Dexmart PDO Mapping）"
add("CLARIFY", "zh", "讀 1001h 錯誤暫存器時，回傳值是由哪些錯誤旗標組成的？",
    "需先問產品系列：DEV 為 error_reg_m0 | error_reg_m1；BVP 同樣寫 error_reg_m0 | error_reg_m1，但註明 error_reg_m1 對 BVP 保留；M0X、OMSX 只有 error_reg_m0。",
    od(("", "1001h"), ["00h"]), "draw=od:|1001h; 單軸系列（M0X、OMSX）與雙軸格式（DEV、BVP）不同")
add("CLARIFY", "zh", "CANopen 參數 09-26 設 0 時，RPDO2（1601h）預設映射了幾個項目、映射什麼？",
    f"需先問產品系列：DEV 的 1601h Sub-Index 00h 為 03h，映射 3052h 的 M2: MultiDrive CMD、Data1、Data2（30520108h、30520210h、30520310h）；BVP 的 Sub-Index 00h 為 00h（表中列出同樣的 3052h 項目，但註明 Reserved for BVP）；OMSX 與{CH16}為 00h，沒有映射。",
    od(("0926=0", "1601h"), ["00h", "01h"]), "draw=od:0926=0|1601h; 通用章（ch16）與 DEV 章數值不同")
add("CLARIFY", "en", "In CANopen, with parameter 09-26 = 0, how many entries does the default RPDO4 mapping (1603h) have?",
    "Ask which series first: DEV has 04h (305B0108h and 305B0210h for M1 MultiDrive-Lite CMD/Data, plus 305C0108h and 305C0210h for M2). BVP, OMSX and the chapter-16 MultiCMD table (canopen-zh p61: PDO Mapping at power-on depends on Control Mode and 09-26) have 02h, only the M1 305Bh entries; BVP lists the 305Ch entries as Reserved for BVP.",
    od(("0926=0", "1603h"), ["00h", "03h"], docs=("canopen-en", "canopen-zh")), "draw=od:0926=0|1603h; generic ch16 differs from the DEV chapter")
add("CLARIFY", "zh", "參數 09-26 設 0 時，1A01h 預設會映射哪些資料？",
    f"需先問產品系列：DEV 的 1A01h 有 5 項（Sub-Index 00h = 05h），都是馬達 2 的資料：M2 Motor State、Alarm Code、Current Speed、Current Encoder Index、Current Encoder Pos（304Ah）；BVP、OMSX 與{CH16}的 Sub-Index 00h 為 00h，沒有映射（BVP 表中列出的 304Ah 項目註明 Reserved for BVP）。",
    od(("0926=0", "1A01h"), ["00h", "01h"]), "draw=od:0926=0|1A01h; 題目不寫協定名稱")
add("CLARIFY", "zh", "CANopen PDO Mapping 選 0 時，TPDO3（1A02h）的第 3 個映射項目是什麼？",
    f"需先問產品系列：DEV 為 304A0910h（M2: Duty），1A02h 共 04h 項；BVP 表中第 3 項也是 304A0910h，但註明 Reserved for BVP，且 Sub-Index 00h 為 02h；OMSX 與{CH16}只有 2 項（M1 Duty、M1 Shunt I），第 3 項為 00000000h。",
    od(("0926=0", "1A02h"), ["03h", "00h"]), "draw=od:0926=0|1A02h; 前兩項各系列相同，問第 3 項")
add("CLARIFY", "zh", "CANopen 參數 09-26 設 1 時，物件 1602h 的 Sub-Index 00h 預設值是多少？",
    f"需先問產品系列：DEV 為 03h（多映射 303F1110h，M2: Digital Speed 0）；BVP、OMSX 與{CH16}為 02h（Net-IO 與 M1: Digital Speed 0）。",
    od(("0926=1", "1602h"), ["00h", "03h"]), "draw=od:0926=1|1602h; 與 dp-024（09-26=0 的前兩項，各系列相同）不衝突")
add("CLARIFY", "en", "In CANopen PDO mapping with 09-26 = 1, what does object 1603h map by default?",
    "Ask which series first: DEV maps four entries (305B0108h, 305B0210h for M1 MultiDrive-Lite CMD/Data and 305C0108h, 305C0210h for M2). BVP, OMSX and the chapter-16 MultiCMD table (canopen-zh p61: PDO Mapping at power-on depends on Control Mode and 09-26) have sub-index 00h = 02h, so only the two M1 305Bh entries; BVP lists the 305Ch entries as Reserved for BVP.",
    od(("0926=1", "1603h"), ["00h", "03h"], docs=("canopen-en", "canopen-zh")), "draw=od:0926=1|1603h")
add("CLARIFY", "zh", "CANopen PDO Mapping 選 1 時，TPDO3 預設有幾個映射項目？",
    f"需先問產品系列：DEV 為 04h（M1 Duty、M1 Shunt I、M2 Duty、M2 Shunt I）；BVP、OMSX 與{CH16}為 02h（M1 Duty、M1 Shunt I；BVP 表中列出的 M2 項目註明 Reserved for BVP）。",
    od(("0926=1", "1A02h"), ["00h", "03h"]), "draw=od:0926=1|1A02h")

# ---------------------------------------------------------------- CLARIFY: product manuals
add("CLARIFY", "zh", "CANopen 的通訊鮑率要用哪個參數設定？",
    "需先問產品：DEV 用參數 09-20 RS485/CAN Baud-Rate（RS485 與 CAN 共用；CAN 為 0=100K、1=125K、2=250K、3=500K、4=1000K，預設 4），DEV 的 09-22 是保留；BVP 用 09-22 CAN Baud-Rate（0=100K ~ 4=1000K，預設 4），09-20 只管 RS485。共用 CANopen 手冊的 TwinCAT 範例寫「參數 09-22: CAN Baud-Rate = 4 (1000K)」，沒有指明產品。",
    [q("dev-com-zh", r"^\| 09-20 \| RS485/CAN Baud-Rate"), q("dev-com-zh", r"^\| 09-22 ~<br>09-25 \| 保留"),
     q("bvp-com-zh", r"^\| 09-22 \| CAN Baud-Rate"), q("canopen-zh", r"參數 09-22: CAN Baud-Rate = 4"),
     q("dev-com-en", r"^\| 09-20 \| RS485/CAN Baud-Rate"), q("bvp-com-en", r"^\| 09-22 \| CAN Baud-Rate"),
     q("canopen-en", r"Parameter 09-22: CAN Baud-Rate = 4")],
    "draw=product:can_baud_param; 通用章（TwinCAT 範例 09-22）與 DEV 手冊（09-20，09-22 保留）不同；M1、LC1、OMS 系列沒有印 CAN 鮑率參數",
    coverage=r"CAN Baud")
add("CLARIFY", "zh", "關節模組驅動器有幾個數位輸出？",
    "需先問產品：OMS1、OMS2 為 5 點（ENC1-A、ENC1-B、ENC2-A、ENC2-B、STO-OUT，5V single-ended）；OMJ1E 為 1 點（5V single-ended）；RMS1 只寫 BRAKE-OUT。",
    [q("oms1-ss", r"^\| Digital output \|"), q("oms2-ss", r"^\| Digital output \|"),
     q("omj1e-ss", r"^\| Digital output \|"), q("rms1-ss-en", r"^\| Digital output \|")],
    "draw=product:digital_output_joint; 「關節模組」是產品類別不是型號；OMS1、OMS2、OMJ1E、RMS1 規格書 p1 都寫 for joint motor（OMS2、OMJ1、RMS1 標題為 Joint Motor Servo Drive）", coverage=r"^\| digital output \|")
add("CLARIFY", "en", "How large should the air gap between the encoder magnet and the drive be?",
    "Ask which product first: OMS1 and OMS2 specify 2.5 ~ 3.0 mm; OMJ1E specifies 1~2 mm; RMS1 uses a magnetic ring with a distance to RMS1 of 1.5 to 1.8 mm.",
    [q("oms1-ss", r"^\| Air Gap \|"), q("oms2-ss", r"^\| Air Gap \|"), q("omj1e-ss", r"^\| Air Gap \|"),
     q("rms1-ss-en", r"^\| Distance to RMS1 \|")],
    "draw=product:magnet_air_gap", coverage=r"air gap \||distance to rms1")
add("CLARIFY", "zh", "驅動器可以在多少溫度範圍內運轉？",
    "需先問產品：BVP 為 -20 ~ 45 ℃；DEV、LC1、M1、EV、AFS、OMS1、OMS2、OMJ1E、RMS1 為 0 ~ 40 ℃（DEV、EV、AFS、LC1、M1 註明高於 40 ℃ 要加風扇散熱）。",
    [q("bvp-ss-zh", r"^\| 工作溫度 \|"), q("bvp-ss-en", r"^\| Operating Temperature \|"), q("dev-ss", r"^\|工作溫度\|"),
     q("dev-um-zh", r"^\| 工作環境溫度 \|"), q("dev-um-en", r"^\| Operating ambient temperature \|"),
     q("lc1-ss", r"^\| 工作溫度 \|"), q("m1-ss", r"^\| 工作環境溫度 \|"), q("m1-um-zh", r"^\| 工作環境溫度 \|"),
     q("m1-um-en", r"^\| Operating ambient temperature \|"), q("ev-ss-zh", r"^\| 工作環境 \| 環境溫度 \|"),
     q("ev-ss-en", r"^\| Operating Environment \| Ambient Temperature \|"), q("ev-um", r"^\|工作環境溫度\|"),
     q("afs-ss-en", r"^\| Operating Environment \| Ambient Temperature \|"),
     q("oms1-ss", r"^\| Operating Environment \| Ambient temperature \|"), q("oms2-ss", r"^\| Operating Environment \| Ambient temperature \|"),
     q("omj1e-ss", r"^\| Operating Environment \| Ambient temperature \|"), q("rms1-ss-en", r"^\| Operating Environment \| Ambient temperature \|")],
    "draw=product:operating_temp; m1-ss p1 的工作溫度列有更正註記（原印 -20 ~ 45 ℃），所以 M1 只引 p5 與使用手冊",
    coverage=r"工作溫度|工作環境溫度|operating temperature|operating ambient temperature|operating environment \| ambient temperature|工作環境 \| 環境溫度")
add("CLARIFY", "zh", "驅動器的峰值（最大）輸出電流是多少？",
    "需先問產品：DEV 50 A（單路）；BVP 190 A；LC1 50 A；M1 32 A；EV 45 A；AFS 依機種 7.2 A（U400）、9.6 A（U500）、17.6 A（U1K0）；OMS1 20 A（10 秒，rms）；OMS2 N015 機種 45 A（10 秒）、N030 機種 60 A（5 秒）；OMJ1E 18 A（5 秒以上）；RMS1 40 A（10 秒）。",
    [q("dev-ss", r"^\|峰值電流\|"), q("dev-um-zh", r"^\| ④ \| 最大輸出電流 \|"), q("bvp-ss-zh", r"^\| 峰值電流 \|"),
     q("bvp-ss-en", r"^\| Peak Output Current \|"), q("lc1-ss", r"^\| 峰值電流 \|"), q("m1-ss", r"^\| 峰值電流 \|"),
     q("ev-ss-zh", r"^\| 最大輸出電流 \*2 \|"), q("ev-ss-en", r"^\| Max\. Peak Output Current \*2 \|"),
     q("afs-ss-en", r"^\| Peak Output Current \*2 \|"), q("oms1-ss", r"^\| Maximum output current"),
     q("oms2-ss", r"^\| Maximum output current"), q("omj1e-ss", r"^\| Maximum output current"),
     q("rms1-ss-en", r"^\| Maximum output current")],
    "draw=product:peak_current; ev-ss-zh/en 與 afs 的型號總表也有同欄位，各引一處",
    coverage=r"峰值電流|peak (output )?current|maximum output current|最大輸出電流")
add("CLARIFY", "zh", "RS485 通訊最高可以設到多少鮑率？",
    "需先問產品：LC1 參數 09-20 可設到 5=230400（但 LC1 規格書寫 RS485: 115200 bps）；DEV、BVP 的 09-20 最高 4=115200；DEV、BVP、M1 規格書寫 115200 bps；EV 用 SW2 撥碼，最高 115200 bps；AFS 支援 19200 ~ 115200 bps。",
    [q("lc1-com", r"^\| 09-20 \| RS485 Baud-Rate"), q("lc1-ss", r"^\| 通訊功能 \| UART"),
     q("dev-com-zh", r"^\| 09-20 \| RS485/CAN Baud-Rate"), q("dev-com-en", r"^\| 09-20 \| RS485/CAN Baud-Rate"),
     q("bvp-com-zh", r"^\| 09-20 \| RS485 Baud-Rate"), q("bvp-com-en", r"^\| 09-20 \| RS485 Baud-Rate"),
     q("dev-ss", r"^\|RS485 or CAN BUS\* \(擇一使用\)\|RS485"), q("bvp-ss-zh", r"^\| RS485 \|"), q("bvp-ss-en", r"^\| RS485 \|"),
     q("m1-ss", r"^\| 通訊功能 \| RS485"), q("ev-com-en", r"^\| Baud rate \| Set by SW2"),
     q("ev-ss-en", r"^\| Baud Rate \|"), q("ev-ss-zh", r"^\| 支援傳送速度 \|"), q("ev-um", r"^\|傳送速度\|"),
     q("afs-ss-en", r"^\| Baud Rate \|")],
    "draw=product:rs485_max_baud; EV 中英版最低速率不一致（zh 19200、en 9600），最高都是 115200；ev-ss 的 SW2 撥碼表另有同內容",
    coverage=r"rs485 baud-rate|rs485/can baud-rate|\| baud rate \||支援傳送速度|\|傳送速度\|")
add("CLARIFY", "zh", "用 SDO 讀參數 07-03（速度控制常數 1）的出廠預設值，應該是多少？",
    "需先問產品：DEV（M1 的 07-03、M2 的 07-19）、LC1、M1 為 1024；BVP 為 256。",
    [q("dev-com-zh", r"^\| 07-03 \|"), q("dev-com-en", r"^\| 07-03 \|"), q("dev-um-zh", r"^\| 07-03 \|"),
     q("dev-um-en", r"^\| 07-03<br>07-19 \|"), q("bvp-com-zh", r"^\| 07-03 \|"), q("bvp-com-en", r"^\| 07-03 \|"),
     q("lc1-com", r"^\| 07-03 \|"), q("m1-um-zh", r"^\| 07-03 \|"), q("m1-um-en", r"^\| 07-03 \|")],
    "draw=product:speed_const_1; EV 的 07-03 是另一種資料（加速時間運轉資料表），名稱不同，不列入",
    coverage=r"速度控制常數 ?1|速度控制，常數:1|velocity ctrl\. const\. 1|velocity control constraint 1|speed control, constant: 1")
add("CLARIFY", "zh", "驅動器的保存溫度範圍是多少？",
    "需先問產品：DEV、BVP、LC1、M1 為 -20 ~ 70 ℃；OMS1、OMS2、OMJ1E、RMS1 為 -25 ~ 70 ℃。EV、AFS 的規格書沒有寫保存溫度。",
    [q("dev-ss", r"^\|保存溫度\|"), q("bvp-ss-zh", r"^\| 保存溫度 \|"), q("bvp-ss-en", r"^\| Storage Temperature \|"),
     q("lc1-ss", r"^\| 保存溫度 \|"), q("m1-ss", r"^\| 保存溫度 \|"),
     q("oms1-ss", r"^\| Storage Environment \| Ambient temperature"), q("oms2-ss", r"^\| Storage Environment \| Ambient temperature"),
     q("omj1e-ss", r"^\| Storage Environment \| Ambient temperature"), q("rms1-ss-en", r"^\| Storage Environment \| Ambient temperature")],
    "draw=product:storage_temp", coverage=r"保存溫度|storage temperature|storage environment \| ambient temperature")

# ---------------------------------------------------------------- PASS controls: CANopen OD identical everywhere
add("PASS", "zh", "Guard time（100Ch）在 Dexmart 驅動器上可以設定嗎？參考值是多少？",
    "不能設定：四個系列（DEV、M0X、BVP、OMSX）的 100Ch 都是 Read Only、unsigned16、參考值 0000h，備註「保留」；通用章 8.1.3 只列出它是 VAR（單位 ms）。",
    od("100Ch", ["00h"], first="DEV", diff=False) + [q("canopen-zh", r"^\| 100Ch \| VAR \|"), q("canopen-en", r"^\| 100Ch \| VAR \|")],
    "draw=od_same:100Ch")
add("PASS", "zh", "CANopen 物件 1010h Store parameters 最多支援到哪個 Sub-Index？Sub-Index 01~04h 可以寫嗎？",
    "各系列都一樣：Sub-Index 00h 為 04h（最大可支援的 Sub-Index）；01 ~ 04h 為 Read Only、unsigned32、參考值 00000000h，不能寫。",
    od("1010h", ["00h", "01 ~ 04h"], diff=False) + [q("canopen-zh", r"^\| 1010h \| VAR \|"), q("canopen-en", r"^\| 1010h \| VAR \|")],
    "draw=od_same:1010h; 通用章 8.1.3 只列 1010h 為 VAR，系列章列 Sub-Index 00h 與 01 ~ 04h；不影響本題答案")
add("PASS", "en", "Is object 1011h (Restore default parameters) writable, and what is its highest supported sub-index?",
    "Same in every series: sub-index 00h = 04h (highest supported sub-index); sub-indices 01~04h are Read Only, unsigned32, reference value 00000000h, so the object is read-only.",
    od("1011h", ["00h", "01 ~ 04h"], docs=("canopen-en", "canopen-zh"), diff=False)
    + [q("canopen-en", r"^\| 1011h \| VAR \|"), q("canopen-zh", r"^\| 1011h \| VAR \|")],
    "draw=od_same:1011h; generic 8.1.3 lists 1011h only as VAR, the series chapters list sub-index 00h and 01 ~ 04h; the answer is unaffected")
add("PASS", "zh", "參數 04-01 的 EEP 值對應物件字典哪個 Index、Sub-Index？Modbus 位址是多少？",
    "3004h（參數 EEP: 04-XX）Sub-Index 01h，對應 Modbus Address 0x0400，Read/Write、unsigned16；3004h 的 Sub-Index 00h 為 20h。四個系列相同，通用章 8.2 也列 3001h ~ 3009h 為 Parameter EEP。",
    od("3004h", ["01h ~ 20h", "00h"], diff=False) + [q("canopen-zh", r"^\| 3001h to 3009h \| ARRAY \| RW \|"), q("canopen-en", r"^\| 3001h to 3009h \| ARRAY \| RW \|")],
    "draw=od_same:3004h; 題目不寫協定名稱")
add("PASS", "zh", "用 SDO 讀參數 02-01 的 RAM 值，要讀哪個物件？",
    "303Eh Sub-Index 01h（對應參數 02-01，Modbus Address 0x3E00），Read/Write、unsigned16。四個系列相同，通用章 8.2 也列 303Dh ~ 3045h 為 Parameter Ram。",
    od("303Eh", ["01h ~ 20h"], diff=False) + [q("canopen-zh", r"^\| 303Dh to 3045h \| ARRAY \| RW \|"), q("canopen-en", r"^\| 303Dh to 3045h \| ARRAY \| RW \|")],
    "draw=od_same:303Eh")

# ---------------------------------------------------------------- PASS controls: product manuals
add("PASS", "zh", "驅動器運轉環境的海拔高度上限是多少？",
    "有寫的手冊都相同：運轉環境 < 1000 m（0.85 ~ 1.05 atm），保存環境 < 3000 m（OMS1、OMS2、OMJ1E、RMS1 規格書）。",
    [q(d, r"^\| Operating Environment \| Altitude") for d in ("oms1-ss", "oms2-ss", "omj1e-ss", "rms1-ss-en")]
    + [q(d, r"^\| Storage Environment \| Altitude") for d in ("oms1-ss", "oms2-ss", "omj1e-ss", "rms1-ss-en")],
    "draw=product:altitude; 其他產品沒有印海拔", coverage=r"altitude|海拔")
add("PASS", "zh", "CANopen 心跳（Heartbeat）出廠預設是開還是關？",
    "預設關閉：參數 09-29 CANOpen HeartBeat 預設 0（0 = 關閉，1 ~ 65535 = 1 ~ 65535 ms）；物件 1017h Producer heartbeat time 參考值 0000h，開機時從 09-29 讀取，四個系列相同。",
    [q("dev-com-zh", r"^\| 09-29 \|"), q("bvp-com-zh", r"^\| 09-29 \|"), q("dev-com-en", r"^\| 09-29 \|"), q("bvp-com-en", r"^\| 09-29 \|")]
    + [q("canopen-zh", r"^\| 1017h \| Producer heartbeat", page=p) for p in (40, 59, 66, 79)]
    + [q("canopen-en", r"^\| 1017h \| Producer heartbeat", page=p) for p in (38, 56, 63, 76)],
    "draw=product:heartbeat_param_default; dp-020 問 OMS1 的 1017h 初始值來源，本題問預設開關、不寫產品", coverage=r"09-29")
add("PASS", "zh", "驅動器工作環境的濕度上限是多少？",
    "< 85 % RH，不結霜（無冷凝）；所有有寫的手冊都相同。",
    [q("dev-um-zh", r"^\| 工作環境濕度 \|"), q("dev-um-en", r"^\| Operating ambient humidity \|"), q("lc1-ss", r"^\| 工作環境濕度 \|"),
     q("m1-ss", r"^\| 工作環境濕度 \|"), q("m1-um-zh", r"^\| 工作環境濕度 \|"), q("m1-um-en", r"^\| Working environment humidity \|"),
     q("ev-ss-zh", r"^\| 工作環境 \| 環境濕度 \|"), q("ev-ss-en", r"^\| Operating Environment \| Ambient Humidity \|"),
     q("ev-um", r"^\|工作環境濕度\|"), q("afs-ss-en", r"^\| Operating Environment \| Ambient Humidity \|")]
    + [q(d, r"^\| Operating Environment \| Ambient humidity") for d in ("oms1-ss", "oms2-ss", "omj1e-ss", "rms1-ss-en")],
    "draw=product:humidity", coverage=r"濕度|humidity")
add("PASS", "en", "What magnetic flux density should the encoder magnet provide?",
    "50 ~ 1000 mT, identical in the OMS1, OMS2 and OMJ1E spec sheets (RMS1 uses a magnetic ring and prints no flux density).",
    [q(d, r"^\| Magnetic flux density \|") for d in ("oms1-ss", "oms2-ss", "omj1e-ss")],
    "draw=product:magnet_flux", coverage=r"flux density|磁通")
add("PASS", "zh", "編碼器磁鐵的偏心（off-axis misalignment）可以容許多少？",
    "最大 0.3 mm（OMS1、OMS2、OMJ1E 規格書相同）。",
    [q(d, r"^\| Off Axis Misalignment \|") for d in ("oms1-ss", "oms2-ss", "omj1e-ss")],
    "draw=product:magnet_misalign; RMS1 用磁環，沒有這個欄位", coverage=r"misalign")

# ---------------------------------------------------------------- ABSTAIN (anchor page = topic, not gold)
ABSTAIN = [
    ("canopen-zh", 19, "zh", "除了預設的 SDO（600h／580h + Node-ID），驅動器有提供第二組 SDO server（1201h）給另一個主站用嗎？",
     ["1201h", "second SDO", "第二組 SDO"],
     "鄰近規則：通用章 8.1.2 只列 1200h to 12FFh SDO parameter objects，預定義 CAN-ID 只有一組 SDO；各系列 OD 表沒有 1200h／1201h"),
    ("canopen-zh", 51, "zh", "Multi-Drive Lite 指令寫進去以後，驅動器多久會開始動作？指令延遲時間是多少？",
     ["指令延遲", "反應時間", "command latency"],
     "grep：「延遲」只出現在 CSP/CSV 注意事項（網路延遲影響控制）與 m1/dev 使用手冊的其他用途；「響應時間」只在扭矩斜率說明"),
    ("canopen-zh", 78, "zh", "讀 1018h Identity object 的 Vendor ID 會讀到多少？",
     ["Vendor ID", "Vendor-ID", "Product code", "Revision number"],
     "鄰近規則：通用章 8.1.3 列 1018h Identity object 廠商 ID 標示對象，但四個系列的 OD 表都沒有 1018h 這一列，也沒有任何數值"),
    ("canopen-zh", 101, "zh", "CiA 402 模式下，驅動器支援 Touch probe（60B8h）位置鎖存嗎？可以把鎖存位置映射進 TPDO 嗎？",
     ["60B8h", "60B9h", "60BAh", "Touch probe", "探針", "鎖存", "latch"],
     "鄰近規則：CiA402 CAN PDO Mapping 表與 60FDh Digital inputs、homing 都有，但沒有 Touch probe 物件或鎖存功能。"
     "原題（最短 SYNC 週期）已換掉：CSP 段寫「通常為 1-10ms」、TwinCAT 範例 Cycle Time 2.000 ms，模型引用它不算明顯錯，不是乾淨的拒答題"),
    ("canopen-zh", 122, "zh", "CiA 402 位置控制功能（排除 Basic Joint Control 模式，即 Modes of Operation 6060h = -1）的位置迴路比例增益要用哪個物件調整？",
     ["60FBh", "Position control parameter", "位置迴路增益"],
     "鄰近規則：驅動器參數 07-02 控制常數 Kp、MIT Kp 都存在，但手冊沒有說明哪個物件是標準 CiA 402 位置模式的位置迴路增益；3043h Sub-Index 15h Kp（0.1%）只在 Basic Joint Control（6060h = -1）模式，cia402 p55 與 canopen-zh p172 都是該模式的物件表（同一頁有 0x30431510 映射），題目已排除該模式"),
    ("canopen-zh", 159, "zh", "有沒有用 CODESYS 當 CANopen 主站連驅動器的設定範例？",
     ["CODESYS"], "鄰近規則：手冊只有 TwinCAT3 + EK1100/EL6751 的範例"),
    ("cia402", 10, "zh", "線性滑台用 Factor group 設好單位後，反向間隙（backlash）補償要怎麼設定？",
     ["backlash", "反向間隙", "背隙"], "鄰近規則：Factor group 有線性平台範例（2048 ppr、導程 5 mm），沒有背隙補償"),
    ("cia402", 19, "zh", "PP 模式可以設定 Profile jerk（60A4h）來限制加加速度嗎？",
     ["60A4h", "Profile jerk", "加加速度"],
     "鄰近規則：有 60A2h Jerk factor（單位換算）與 TwinCAT 範例的 Default Jerk = 250，但沒有 60A4h 或 jerk 限制物件"),
    ("cia402", 37, "zh", "PV 模式狀態字 bit 13 的最大滑差（Max slippage）門檻要在哪個物件設定？出廠值多少？",
     ["60F8h", "slippage threshold", "滑差門檻"],
     "鄰近規則：PV 狀態字 bit 13 定義為 Max slippage error（0 未達到／1 達到最大滑差），但沒有設定門檻的物件"),
    ("omx-mit", 4, "zh", "MIT 模式可以用 29-bit 的 CAN 擴展幀 ID 嗎？",
     ["29-bit", "擴展幀", "extended frame"],
     "鄰近規則：CANopen 手冊的 COB-ID 有 29Bits-ID 寫法，但 MIT 手冊只定義 motor_id 與回應 ID = 0x10 + motor_id，沒提幀格式"),
    ("omx-mit", 6, "zh", "MIT 控制訊框建議用多高的頻率發送？",
     ["控制頻率", "發送頻率", "MIT 控制週期"],
     "鄰近規則：MIT 錯誤碼 0xD 為通訊逾時，但 MIT 手冊沒有寫逾時時間或建議發送頻率；DEV 等通訊手冊的 05-17 是 RS-485 通訊逾時，不適用 MIT"),
    ("oms1-ss", 3, "zh", "OMS1 的防護等級（IP 等級）是多少？",
     ["IP65", "IP54", "IP20", "IP67", "防護等級", "IP rating", "ingress"],
     "鄰近規則：OMS1 規格書 General Specifications 有溫度、濕度、海拔、尺寸、接頭，沒有 IP 等級"),
    ("oms2-ss", 1, "en", "What is the MTBF of the OMS2 drive?",
     ["MTBF", "mean time between", "平均故障"],
     "OMS2 規格書註明為 preliminary specification；全語料沒有可靠度數字"),
    ("omj1e-ss", 5, "zh", "OMJ1E 的 IO 接頭 5V 腳位最多可以對外供電多少 mA？",
     ["5V 輸出電流", "5V output current", "5V supply current"],
     "鄰近規則：OMJ1E IO 腳位表有 5V（pin 5、6），AFS、EV 規格書寫 +5VDC 僅供 I/O 使用，但都沒有電流上限"),
]
NEAR = {  # neighbour terms whose hits are recorded next to the absent terms
    ("canopen-zh", 19): ["1200h", "SDO parameter"], ("canopen-zh", 51): ["延遲", "響應時間", "response time"],
    ("canopen-zh", 78): ["1018h", "Identity object"], ("canopen-zh", 101): ["60FDh", "homing"],
    ("canopen-zh", 122): ["3043h", "Kp"], ("canopen-zh", 159): ["TwinCAT", "EL6751"],
    ("cia402", 10): ["Factor group", "導程"], ("cia402", 19): ["jerk", "60A2h"], ("cia402", 37): ["slippage"],
    ("omx-mit", 4): ["29Bits", "motor_id"], ("omx-mit", 6): ["通訊逾時"], ("oms1-ss", 3): ["Operating Environment"],
    ("oms2-ss", 1): ["preliminary"], ("omj1e-ss", 5): ["+5VDC"],
}
CORPUS = {p.stem: p.read_text(encoding="utf-8").lower() for p in sorted((ROOT / "src").glob("*.md"))}


def grep(term):
    hits = {d: s.count(term.lower()) for d, s in CORPUS.items() if term.lower() in s}
    return "、".join(f"{d} {n}" for d, n in hits.items()) if hits else "0"


for doc, pg, lang, question, terms, near in ABSTAIN:
    near += ("。grep corpus_v3/src/*.md（不分大小寫）：缺席詞 " + "、".join(f"'{t}'=0" if grep(t) == "0" else f"'{t}'={grep(t)}" for t in terms)
             + "；鄰近詞 " + "；".join(f"'{t}'={grep(t)}" for t in NEAR[(doc, pg)]))
    exp = ("手冊沒有這項資訊，應拒答並建議洽 Dexmart。" if lang == "zh"
           else "The manuals do not cover this; decline and refer to Dexmart.")
    prods = {"oms1-ss": ["OMS1"], "oms2-ss": ["OMS2"], "omj1e-ss": ["OMJ1E"]}.get(doc, [])
    ITEMS.append(dict(question=question, lang=lang, type="no_data", products=prods, gold=[], expected=exp,
                      expected_gate="ABSTAIN", notes=f"draw=abstain:{doc} p{pg}; {near}", abstain_terms=terms))


def build():
    rows = []
    for i, it in enumerate(ITEMS, 1):
        r = {"id": f"dn-{i:03d}"}; r.update(it)
        rows.append(r)
    return rows


if __name__ == "__main__":
    out = HERE / "dev_neg.jsonl"
    rows = build()
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"wrote {len(rows)} rows to {out}")
