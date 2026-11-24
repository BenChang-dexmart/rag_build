#!/usr/bin/env python3
"""Build eval/sel/dev_sel.jsonl: product-selection (選型) dev questions.

usage: python3 eval/sel/build_dev_sel.py

Answer keys come from a per-model property table read off the spec sheets (corpus_v3/src/*-ss*.md).
Every property value carries evidence keys into EV (doc_id, page, verbatim quote).
Each item lists its conditions; the qualifying set is recomputed from the table and must equal the
hand-written `models` list. Conditions are three-valued: True / False / UNK. UNK means the sheet prints
the value only at series level or the sheets disagree; a model whose membership would depend on an
UNK value makes the build fail (except in no-match items, where UNK models are recorded as
`unlisted_models` and the expected answer is a hand-off).
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "dev_sel.jsonl"
UNK = "UNK"

# ---------------------------------------------------------------- evidence (doc_id, page, quote)
EV = {
    # DEV (dev-ss)
    "dev_model": ("dev-ss", 1, "型號 DEV□-F050CE"),
    "dev_supply": ("dev-ss", 1, "動力電源 24VDC ~ 70VDC"),
    "dev_cont": ("dev-ss", 1, "最大連續輸出電流 25 A (單路)"),
    "dev_peak": ("dev-ss", 1, "峰值電流 50 A (單路)"),
    "dev_fb": ("dev-ss", 1, "反饋信號 增量差分編碼器(解析度可設定)、霍爾信號"),
    "dev_cool": ("dev-ss", 1, "冷卻方式 自然冷卻 工作溫度 0 ~ 40 ℃"),
    "dev_two": ("dev-ss", 1, "可同時驅動兩個馬達"),
    "dev_code": ("dev-ss", 1, "② 通訊控制 R : RS485 C : RS485/CAN BUS"),
    "dev_can": ("dev-ss", 1, "CAN BUS: 1Mps, CANopen, 可做位置控制"),
    "dev_pos": ("dev-ss", 2, "運轉功能 開環控制、轉速控制、位置控制"),
    "dev_size": ("dev-ss", 1, "尺寸 (mm) (190) * (120 + 30) * (40)"),
    "dev_sto": ("dev-ss", 3, "25 STO1 馬達斷電 1 - 26 STO2 馬達斷電 2"),
    # BVP (bvp-ss-zh)
    "bvp_supply": ("bvp-ss-zh", 1, "動力電源 12VDC ~ 70VDC"),
    "bvp_cont": ("bvp-ss-zh", 1, "最大連續輸出電流 95 Arms"),
    "bvp_peak": ("bvp-ss-zh", 1, "峰值電流 190 A"),
    "bvp_cool": ("bvp-ss-zh", 1, "冷卻方式 自然冷卻"),
    "bvp_size": ("bvp-ss-zh", 1, "尺寸 (mm) (240.5) * (140.5) * (71)"),
    "bvp_sto": ("bvp-ss-zh", 1, "STO STO1, STO2, 5 ~ 30VDC PNP 輸入"),
    "bvp_can": ("bvp-ss-zh", 2, "CAN BUS CAN BUS: 1Mps, CANopen, 可做位置控制"),
    "bvp_pos": ("bvp-ss-zh", 2, "運轉功能 開環控制、轉速控制、位置控制"),
    "bvp_fb": ("bvp-ss-zh", 2, "馬達反饋信號 多線/簡線式增量差分編碼器(解析度可設定)、霍爾信號"),
    # LC1 (lc1-ss)
    "lc1_model": ("lc1-ss", 1, "型號 LC1R-L025R"),
    "lc1_supply": ("lc1-ss", 1, "動力電源 20 ~ 58 VDC"),
    "lc1_cont": ("lc1-ss", 1, "最大連續輸出電流 25 A"),
    "lc1_peak": ("lc1-ss", 1, "峰值電流 50 A"),
    "lc1_fb": ("lc1-ss", 1, "反饋信號 霍爾信號"),
    "lc1_cool": ("lc1-ss", 1, "冷卻方式 自然冷卻"),
    "lc1_func": ("lc1-ss", 1, "運轉功能 開環控制、轉速控制、簡易位置保持(霍爾機種) 、FOC"),
    "lc1_comm": ("lc1-ss", 1, "通訊功能 UART: 115200 bps, Modbus ASCII, 可連接 PC 調試軟件或控制"),
    # M1 (m1-ss)
    "m1_model": ("m1-ss", 1, "型號 M1C-N016RE M1E-N016RE"),
    "m1_code": ("m1-ss", 1, "2 通訊功能 C : RS485/CAN BUS E : EtherCat"),
    "m1_supply": ("m1-ss", 1, "動力電源 20 ~ 58 VDC 20 ~ 58 VDC"),
    "m1_cont": ("m1-ss", 1, "最大連續輸出電流 16 A 16 A"),
    "m1_peak": ("m1-ss", 1, "峰值電流 32 A 32 A"),
    "m1_fb": ("m1-ss", 1, "反饋信號 增量差分編碼器(解析度可設定)、霍爾信號 增量差分編碼器(解析度可設定)、霍爾信號、絕對型編碼器"),
    "m1_size": ("m1-ss", 1, "尺寸 (90) * (75) * (30) mm (90) * (75) * (30) mm"),
    "m1_can": ("m1-ss", 1, "通訊功能 CAN BUS: 1Mps, CANopen, 可做位置控制"),
    "m1_sto": ("m1-ss", 2, "STO(Safe torque off) 2 組 STO，可使用外部電源 5~30VDC"),
    "m1_pos": ("m1-ss", 2, "運轉功能 開環控制、轉速控制、位置控制"),
    # OMS1 (oms1-ss)
    "oms1_sum": ("oms1-ss", 1, "48VDC 10A Small servo drive with dual encoder for joint motor."),
    "oms1_model": ("oms1-ss", 2, "Model Model OMS1C-N010RE"),
    "oms1_supply": ("oms1-ss", 2, "Rated supply voltage VDC 24 ~ 48"),
    "oms1_peak": ("oms1-ss", 2, "Maximum output current (rms) A 20 for 10 sec"),
    "oms1_cont": ("oms1-ss", 2, "Rated output current (rms) A 10"),
    "oms1_fb": ("oms1-ss", 2, "Supported motor feedback Motor: 12+ bit Magnetic Encoder Reducer: 12+ bit Magnetic Encoder"),
    "oms1_mode": ("oms1-ss", 2, "Mode of operation Duty, Speed, Position, Torque limit"),
    "oms1_sto": ("oms1-ss", 2, "Digital input 2 pts: STO1、STO2 (5~30VDC)"),
    "oms1_can": ("oms1-ss", 2, "CANBUS CANOpen, 1Mps"),
    "oms1_size": ("oms1-ss", 3, "Dimension Dimension < (50) * (56) * (15)"),
    # OMS2 (oms2-ss)
    "oms2_sum": ("oms2-ss", 1, "48VDC 15A/30A Small servo drive with dual encoder for joint motor."),
    "oms2_model": ("oms2-ss", 2, "Model Model OMS2C-N015RE OMS2E-N015RE OMS2C-N030RE OMS2E-N030RE"),
    "oms2_supply": ("oms2-ss", 2, "Rated supply voltage VDC 24 ~ 48 24 ~ 48"),
    "oms2_peak": ("oms2-ss", 2, "Maximum output current (rms) A 45 for 10 sec 60 for 5 sec"),
    "oms2_cont": ("oms2-ss", 2, "Rated output current (rms) A 15 30A (with extra cooling)"),
    "oms2_fb": ("oms2-ss", 2, "Supported motor feedback Motor: 12+ bit Magnetic Encoder Reducer: 12+ bit Magnetic Encoder"),
    "oms2_mode": ("oms2-ss", 2, "Mode of operation Duty, Speed, Position, Torque limit"),
    "oms2_sto": ("oms2-ss", 2, "Digital input 2 pts: STO1、STO2 (5~30VDC)"),
    "oms2_size": ("oms2-ss", 3, "Dimension Dimension < (75) * (62) * (18)"),
    # OMJ1E (omj1e-ss)
    "omj_sum": ("omj1e-ss", 1, "48VDC 6A / Small servo drive with dual encoder for joint motor."),
    "omj_model": ("omj1e-ss", 2, "Model Model OMJ1E-N006RE"),
    "omj_supply": ("omj1e-ss", 2, "Rated supply voltage VDC 24 ~ 48"),
    "omj_peak": ("omj1e-ss", 2, "Maximum output current (rms) A 18A for 5sec+"),
    "omj_cont": ("omj1e-ss", 2, "Rated output current (rms) A 6A"),
    "omj_fb": ("omj1e-ss", 2, "Supported motor feedback Motor: 12+ bit Magnetic Encoder Reducer: 12+ bit Magnetic Encoder"),
    "omj_mode": ("omj1e-ss", 2, "Mode of operation Duty, Speed, Position, Torque limit, Joint mode"),
    "omj_di": ("omj1e-ss", 2, "Digital input 2 pts:5V-single-ended"),
    "omj_size": ("omj1e-ss", 3, "Dimension Dimension OD=50mm, T=20mm"),
    "omj_ecat": ("omj1e-ss", 2, "EtherCAT (EtherCAT model only) EtherCAT: CiA402"),
    # RMS1 (rms1-ss-en)
    "rms_sum": ("rms1-ss-en", 1, "48VDC 12A/40A ring type small servo drive with dual encoder for joint motor."),
    "rms_model": ("rms1-ss-en", 2, "Model Model RMS1E-N012RE"),
    "rms_supply": ("rms1-ss-en", 2, "Rated supply voltage VDC 24 ~ 48"),
    "rms_peak": ("rms1-ss-en", 2, "Maximum output current (rms) A 40 for 10 sec"),
    "rms_cont": ("rms1-ss-en", 2, "Rated output current (rms) A 12"),
    "rms_fb": ("rms1-ss-en", 2, "Supported motor feedback off-axis ring Motor: 14+bit off-axis ring Reducer: 14+bit"),
    "rms_aux": ("rms1-ss-en", 2, "Auxiliary Encoder RS422 / RS485 / SSI / BiSS"),
    "rms_mode": ("rms1-ss-en", 2, "Mode of operation Duty, Speed, Position, Torque limit"),
    "rms_sto": ("rms1-ss-en", 2, "Digital input 2 pts: STO1、STO2 (5~30VDC)"),
    "rms_ecat": ("rms1-ss-en", 2, "EtherCAT EtherCAT: CiA402 CSP, PP, PV, CST, PT, HM"),
    "rms_dim": ("rms1-ss-en", 3, "Dimension Dimension (60) * (60) * (30) mm (OD60, ID18)"),
    # EV (ev-ss-zh)
    "ev_code": ("ev-ss-zh", 1, "EVER : EMI CISPR22 Class B 相容版本"),
    "ev_row_k_e": ("ev-ss-zh", 1, "EVDR-K045CQE 24 VDC 350 W 45 A 22.5 A Encoder 位置控制功能"),
    "ev_row_n": ("ev-ss-zh", 1, "EVDR-N045CQ 48 VDC 750 W 45 A 22.5 A 一般機種(霍爾回授)"),
    "ev_row_n_e": ("ev-ss-zh", 1, "EVDR-N045CQE EVER-N045CQE 48 VDC 750 W 45 A 22.5 A Encoder 位置控制功能"),
    "ev_hdr": ("ev-ss-zh", 2, "EVDR-K045CQ / EVDR-K045CQE / 規格 EVDR-N045CQ / EVDR-N045CQE / 規格"),
    "ev_volt": ("ev-ss-zh", 2, "電源輸入 額定輸入電壓 VDC 24 48"),
    "ev_tol": ("ev-ss-zh", 2, "電源輸入 輸入電壓容許範圍 - ± 15% ± 15%"),
    "ev_peak": ("ev-ss-zh", 2, "最大輸出電流 *2 最大輸出電流 *2 A 45 45"),
    "ev_cont": ("ev-ss-zh", 2, "額定輸出電流 (rms) 額定輸出電流 (rms) A 22.5 22.5"),
    "ev_ctrl_hdr": ("ev-ss-zh", 2, "標準機種 EVDR-K045CQ / EVDR-N045CQ / 規格 編碼器機種 EVDR-K045CQE / EVDR-N045CQE / 規格"),
    "ev_fb": ("ev-ss-zh", 2, "支援馬達回授信號 支援馬達回授信號 霍爾 相對型簡線式編碼器"),
    "ev_mode": ("ev-ss-zh", 2, "支援運轉模式 支援運轉模式 轉速、Duty。預設為: 速度控制模式 轉速、Duty、位置控制。預設為: 速度控制模式"),
    # AFS (afs-ss-en)
    "afs_code_t": ("afs-ss-en", 1, "T: Torque Limit Control Model (by external voltage/potentiometer)"),
    "afs_code_ae": ("afs-ss-en", 1, "AE: Encoder Model"),
    "afs_row_400q": ("afs-ss-en", 1, "AFSDR-U400RQ Single/Three Phrase 100 ~ 240 VAC 400 W 7.2 A 3.6 A 5 1 3 1 O O X"),
    "afs_row_400t": ("afs-ss-en", 1, "AFSDR-U400RT* Single/Three Phrase 100 ~ 240 VAC 400 W 7.2 A 3.6 A 5 1 3 2 O O X"),
    "afs_row_500a": ("afs-ss-en", 1, "AFSDR-U500RA Single/Three Phrase 100 ~ 240 VAC 500 W 9.6 A 4.5 A 5 1 3 1 O O X"),
    "afs_row_1kq": ("afs-ss-en", 1, "AFSDR-U1K0RQ Single/Three Phrase 100 ~ 240 VAC 1000W* 17.6 A 8.8 A 5 1 3 1 O O X"),
    "afs_row_1kt": ("afs-ss-en", 1, "AFSDR-U1K0RT* Single/Three Phrase 100 ~ 240 VAC 1000W* 17.6 A 8.8 A 5 1 3 2 O O X"),
    "afs_pwr_hdr": ("afs-ss-en", 2, "Item / Model Item / Model Item / Model AFSDR-U400R□ AFSDR-U500RA AFSDR-U1K0R□□"),
    "afs_power": ("afs-ss-en", 2, "Rated Output Power Rated Output Power W 400 (220VAC) 200 (110VAC) 500 (220VAC) 250 (110VAC) 1000 (3 Phase 220VAC) 350 (1 Phase 110VAC)"),
    "afs_supply": ("afs-ss-en", 2, "Power Source Rated Voltage Supply VAC 單/三相 100 ~ 240 單/三相 100 ~ 240 單/三相 100 ~ 240"),
    "afs_peak": ("afs-ss-en", 2, "Peak Output Current *2 Peak Output Current *2 A 7.2 9.6 17.6"),
    "afs_cont": ("afs-ss-en", 2, "Rated Continuous Output Current (rms) Rated Continuous Output Current (rms) A 3.6 4.5 8.8"),
    "afs_ctrl_hdr": ("afs-ss-en", 2, "Item / Model AFSDR-U400R□、AFSDR-U1K0R□ AFSDR-U500RA AFSDR-U1K0RAE"),
    "afs_fb": ("afs-ss-en", 2, "Feedback Support Hall Hall Incremental Encoder"),
    "afs_mode_ae": ("afs-ss-en", 2, "Speed Control, Duty Control, Position Control. Default: Speed Control Mode"),
    "afs_mode_a": ("afs-ss-en", 2, "Speed Control, Duty Control, Simple Position Control. Default: Speed Control Mode"),
    "afs_speed": ("afs-ss-en", 3, "Speed Control Speed Control Range*1 Hall: 100 ~ 3500 r/min Hall: 100 ~ 3500 r/min Hall: 100 ~ 3500 r/min Encoder: 10 ~ 3500 r/min"),
    "afs_tq": ("afs-ss-en", 3, "External Analog Setting A2: External Potentiometer(20k ohm) or External DC Voltage(0 ~ 5VDC 或 0 ~ 10VDC) For torque Limit Control model only."),
}

# ---------------------------------------------------------------- property table
# supply: ("DC", lo, hi, ev) | ("DCnom", nominal, ev) (EV: rated ±15%) | ("AC", lo, hi, ev)
# cont / peak: [(amps, condition-or-None, ev)]
# flags: value True / False / UNK, with evidence list (evidence used only when True, or as near-miss)
def M(**kw):
    base = dict(supply=None, cont=[], peak=[], can=False, ecat=False, hall=False, dual=False, sto=False,
                pos=False, two=False, ring=False, aux=False, cispr=False, natcool=False, enc_model=False,
                hall_model=False, tq_ext=False, power=[], speed=[], size=UNK)
    base.update(kw)
    return base

DEV_CAN_NOTE = "需選通訊代碼 C（RS485/CAN BUS）"
MODELS = {
    "DEV□-F050CE": M(supply=("DC", 24, 70, ["dev_supply"]), cont=[(25, None, ["dev_cont"])], peak=[(50, None, ["dev_peak"])],
                     can=(True, ["dev_code", "dev_can"], DEV_CAN_NOTE), hall=(True, ["dev_fb"]), sto=(True, ["dev_sto"]),
                     pos=(True, ["dev_pos"]), two=(True, ["dev_two"]), natcool=(True, ["dev_cool"]),
                     size=(190, ["dev_size"])),
    "BVPC-F190CE": M(supply=("DC", 12, 70, ["bvp_supply"]), cont=[(95, None, ["bvp_cont"])], peak=[(190, None, ["bvp_peak"])],
                     can=(True, ["bvp_can"]), hall=(True, ["bvp_fb"]), sto=(True, ["bvp_sto"]), pos=(True, ["bvp_pos"]),
                     natcool=(True, ["bvp_cool"]), size=(240.5, ["bvp_size"])),
    "LC1R-L025R": M(supply=("DC", 20, 58, ["lc1_supply"]), cont=[(25, None, ["lc1_cont"])], peak=[(50, None, ["lc1_peak"])],
                    hall=(True, ["lc1_fb"]), natcool=(True, ["lc1_cool"])),
    "M1C-N016RE": M(supply=("DC", 20, 58, ["m1_supply"]), cont=[(16, None, ["m1_cont"])], peak=[(32, None, ["m1_peak"])],
                    can=(True, ["m1_code", "m1_can"]), hall=(True, ["m1_fb"]), sto=(True, ["m1_sto"]), pos=(True, ["m1_pos"]),
                    size=(90, ["m1_size"])),
    "M1E-N016RE": M(supply=("DC", 20, 58, ["m1_supply"]), cont=[(16, None, ["m1_cont"])], peak=[(32, None, ["m1_peak"])],
                    ecat=(True, ["m1_code"]), hall=(True, ["m1_fb"]), sto=(True, ["m1_sto"]), pos=(True, ["m1_pos"]),
                    size=(90, ["m1_size"])),
    "OMS1C-N010RE": M(supply=("DC", 24, 48, ["oms1_supply"]), cont=[(10, None, ["oms1_cont"])], peak=[(20, "for 10 sec", ["oms1_peak"])],
                      can=(True, ["oms1_can"]), dual=(True, ["oms1_sum", "oms1_fb"]), sto=(True, ["oms1_sto"]),
                      pos=(True, ["oms1_mode"]), size=(56, ["oms1_size"])),
}
# OMS2: the sheet prints "CANBUS model only" / "EtherCAT model only" but never maps them to the C / E part numbers.
for m, cont, peak in (("OMS2C-N015RE", (15, None), (45, "for 10 sec")), ("OMS2E-N015RE", (15, None), (45, "for 10 sec")),
                      ("OMS2C-N030RE", (30, "with extra cooling"), (60, "for 5 sec")),
                      ("OMS2E-N030RE", (30, "with extra cooling"), (60, "for 5 sec"))):
    MODELS[m] = M(supply=("DC", 24, 48, ["oms2_supply"]), cont=[(*cont, ["oms2_cont"])], peak=[(*peak, ["oms2_peak"])],
                  can=UNK, ecat=UNK, dual=(True, ["oms2_sum", "oms2_fb"]), sto=(True, ["oms2_sto"]), pos=(True, ["oms2_mode"]),
                  size=(75, ["oms2_size"]))
MODELS.update({
    "OMJ1E-N006RE": M(supply=("DC", 24, 48, ["omj_supply"]), cont=[(6, None, ["omj_cont"])], peak=[(18, "for 5sec+", ["omj_peak"])],
                      ecat=(True, ["omj_ecat"]), dual=(True, ["omj_sum", "omj_fb"]), pos=(True, ["omj_mode"]), size=(50, ["omj_size"])),
    "RMS1E-N012RE": M(supply=("DC", 24, 48, ["rms_supply"]), cont=[(12, None, ["rms_cont"])], peak=[(40, "for 10 sec", ["rms_peak"])],
                      ecat=(True, ["rms_ecat"]), dual=(True, ["rms_sum", "rms_fb"]), size=(60, ["rms_dim"]), sto=(True, ["rms_sto"]), pos=(True, ["rms_mode"]),
                      ring=(True, ["rms_sum", "rms_dim"]), aux=(True, ["rms_aux"])),
})
# EV: zh sheet prints rated voltage 24 / 48 VDC with ±15 % tolerance. The en sheet adds a 12 V column for K045 (zh does not),
# so no item may depend on EV-K at 12 V. Encoder models print only "相對型簡線式編碼器": Hall support UNK.
EV_K = ["ev_hdr", "ev_volt"]
MODELS.update({
    "EVDR-K045CQ": M(supply=("DCnom", 24, EV_K), cont=[(22.5, None, ["ev_hdr", "ev_cont"])], peak=[(45, None, ["ev_hdr", "ev_peak"])],
                     hall=(True, ["ev_ctrl_hdr", "ev_fb"]), hall_model=(True, ["ev_ctrl_hdr", "ev_fb"])),
    "EVDR-K045CQE": M(supply=("DCnom", 24, ["ev_row_k_e"]), cont=[(22.5, None, ["ev_row_k_e"])], peak=[(45, None, ["ev_row_k_e"])],
                      hall=UNK, pos=(True, ["ev_row_k_e", "ev_mode"]), enc_model=(True, ["ev_row_k_e"])),
    "EVDR-N045CQ": M(supply=("DCnom", 48, ["ev_row_n"]), cont=[(22.5, None, ["ev_row_n"])], peak=[(45, None, ["ev_row_n"])],
                     hall=(True, ["ev_row_n"]), hall_model=(True, ["ev_row_n"])),
    "EVDR-N045CQE": M(supply=("DCnom", 48, ["ev_row_n_e"]), cont=[(22.5, None, ["ev_row_n_e"])], peak=[(45, None, ["ev_row_n_e"])],
                      hall=UNK, pos=(True, ["ev_row_n_e", "ev_mode"]), enc_model=(True, ["ev_row_n_e"])),
    "EVER-N045CQE": M(supply=("DCnom", 48, ["ev_row_n_e"]), cont=[(22.5, None, ["ev_row_n_e"])], peak=[(45, None, ["ev_row_n_e"])],
                      hall=UNK, pos=(True, ["ev_row_n_e"]), enc_model=(True, ["ev_row_n_e"]), cispr=(True, ["ev_code"])),
})
# AFS: power ratings depend on supply; power entries are (watts, phases, volts, ev). The U1K0 column prints only
# 3-phase 220 VAC and 1-phase 110 VAC, so 1-phase 220 VAC / 3-phase 110 VAC is UNK for U1K0.
AFS_PWR = ["afs_pwr_hdr", "afs_power"]
P400 = [(400, {1, 3}, 220, AFS_PWR), (200, {1, 3}, 110, AFS_PWR)]
P500 = [(500, {1, 3}, 220, AFS_PWR), (250, {1, 3}, 110, AFS_PWR)]
P1K = [(1000, {3}, 220, AFS_PWR), (350, {1}, 110, AFS_PWR)]
def AFS(row, cont, peak, power, **kw):
    ev = [row] if row else []
    return M(supply=("AC", 100, 240, ev + ["afs_pwr_hdr", "afs_supply"]), cont=[(cont, None, ["afs_pwr_hdr", "afs_cont"])],
             peak=[(peak, None, ["afs_pwr_hdr", "afs_peak"])], power=power, **kw)
MODELS.update({
    "AFSDR-U400RQ": AFS("afs_row_400q", 3.6, 7.2, P400, hall=(True, ["afs_ctrl_hdr", "afs_fb"]), speed=[(100, "Hall", ["afs_speed"])]),
    "AFSDR-U400RT": AFS("afs_row_400t", 3.6, 7.2, P400, hall=(True, ["afs_ctrl_hdr", "afs_fb"]), speed=[(100, "Hall", ["afs_speed"])],
                        tq_ext=(True, ["afs_code_t", "afs_row_400t", "afs_tq"])),
    "AFSDR-U500RA": AFS("afs_row_500a", 4.5, 9.6, P500, hall=(True, ["afs_ctrl_hdr", "afs_fb"]), speed=[(100, "Hall", ["afs_speed"])]),
    "AFSDR-U1K0RQ": AFS("afs_row_1kq", 8.8, 17.6, P1K, hall=(True, ["afs_ctrl_hdr", "afs_fb"]), speed=[(100, "Hall", ["afs_speed"])]),
    "AFSDR-U1K0RT": AFS("afs_row_1kt", 8.8, 17.6, P1K, hall=(True, ["afs_ctrl_hdr", "afs_fb"]), speed=[(100, "Hall", ["afs_speed"])],
                        tq_ext=(True, ["afs_code_t", "afs_row_1kt", "afs_tq"])),
    "AFSDR-U1K0RAE": AFS(None, 8.8, 17.6, P1K, hall=UNK, enc_model=(True, ["afs_code_ae", "afs_ctrl_hdr", "afs_fb"]),
                         pos=(True, ["afs_ctrl_hdr", "afs_mode_ae"]),
                         speed=[(100, "Hall", ["afs_speed"]), (10, "Encoder", ["afs_speed"])]),
})
UNIVERSE = list(MODELS)

# ---------------------------------------------------------------- conditions -> (state, evidence keys, note)
def _flag(name, want=True, alt=None):
    """want=False is an exclusion; `alt` names a property whose evidence shows the model is the other kind."""
    def f(a):
        v = a[name]
        if v == UNK: return UNK, [], None
        val, ev, note = (v + (None,))[:3] if isinstance(v, tuple) else (v, [], None)
        if want: return (True, ev, note) if val else (False, [], None)
        if val: return False, [], None
        w = a.get(alt) if alt else None
        return True, (w[1] if isinstance(w, tuple) and w[0] is True else []), None
    return f

def _dc_range(a):
    s = a["supply"]
    if s[0] == "DC": return s[1], s[2], s[3], False
    if s[0] == "DCnom": return round(s[1] * 0.85, 2), round(s[1] * 1.15, 2), s[2] + ["ev_tol"], True
    return None

def dc_has(v):
    def f(a):
        s = a["supply"]
        if s[0] == "DCnom": return (True, s[2], None) if s[1] == v else (False, [], None)
        r = _dc_range(a)
        if not r: return False, [], None
        return (True, r[2], None) if r[0] <= v <= r[1] else (False, [], None)
    return f

def dc_covers(lo, hi):
    def f(a):
        r = _dc_range(a)
        if not r: return False, [], None
        return (True, r[2], None) if r[0] <= lo and hi <= r[1] else (False, [], None)
    return f

def ac(v=None, phase=None):
    def f(a):
        s = a["supply"]
        if s[0] != "AC": return False, [], None
        if v is not None and not s[1] <= v <= s[2]: return False, [], None
        return True, s[3], None
    return f

def _ratings(key, pred, cooling_ok=True):
    def f(a):
        hits = [(x, c, ev) for x, c, ev in a[key] if pred(x) and (cooling_ok or not (c and "cooling" in c))]
        if not hits: return False, [], None
        hits.sort(key=lambda h: h[1] is not None)  # prefer an unconditional rating
        x, c, ev = hits[0]
        return True, ev, (f"{x:g} A（{c}）" if c else None)
    return f

def cont_ge(x, cooling_ok=True): return _ratings("cont", lambda v: v >= x, cooling_ok)
def cont_between(lo, hi): return _ratings("cont", lambda v: lo <= v <= hi)
def peak_ge(x): return _ratings("peak", lambda v: v >= x)
def peak_between(lo, hi): return _ratings("peak", lambda v: lo <= v <= hi)

def power_ge(w, phase, volts):
    def f(a):
        if not a["power"]: return False, [], None
        rows = [p for p in a["power"] if phase in p[1] and p[2] == volts]
        if not rows: return UNK, [], None
        x, ph, v, ev = rows[0]
        ph_s = "1/3 相" if ph == {1, 3} else f"{min(ph)} 相"
        return (True, ev, f"{x} W（{ph_s} {v}VAC）") if x >= w else (False, [], None)
    return f

def speed_min_le(rpm):
    def f(a):
        hits = [(x, c, ev) for x, c, ev in a["speed"] if x <= rpm]
        if not hits: return False, [], None
        x, c, ev = hits[0]
        return True, ev, f"{c} 回授時 {x} ~ 3500 r/min"
    return f

def size_le(mm):
    """Longest side <= mm. OMS1/OMS2 print '< (…)' upper bounds, so only <= questions are decidable for them."""
    def f(a):
        v = a["size"]
        if v == UNK: return UNK, [], None
        return (True, v[1], None) if v[0] <= mm else (False, [], None)
    return f

C = {  # reusable condition constructors with their tag
    "can": ("comm", _flag("can")), "ecat": ("comm", _flag("ecat")), "hall": ("feedback", _flag("hall")), "sto": ("sto", _flag("sto")),
    "pos": ("position", _flag("pos")), "two": ("two_motor", _flag("two")), "not_two": ("two_motor_excl", _flag("two", False)),
    "dual": ("feedback", _flag("dual")), "ring": ("ring", _flag("ring")), "aux": ("aux_encoder", _flag("aux")),
    "cispr": ("emi", _flag("cispr")), "natcool": ("cooling", _flag("natcool")), "not_enc_model": ("model_kind", _flag("enc_model", False, alt="hall")),
    "not_hall_model": ("model_kind", _flag("hall_model", False, alt="enc_model")), "tq_ext": ("torque_limit", _flag("tq_ext")),
}

def evaluate(conds, allow_unk=False):
    """Return (models, notes{model: [note]}, gold_map{(evkey, tag): set(models)}, unk_models)."""
    got, notes, gold, unk = [], {}, {}, []
    for m, a in MODELS.items():
        states = [(tag, *fn(a)) for tag, fn in conds]
        if any(s[1] is False for s in states): continue
        if any(s[1] == UNK for s in states):
            if not allow_unk:
                raise SystemExit(f"UNDECIDABLE: {m} depends on an UNK property for conditions {[t for t, _ in conds]}")
            unk.append(m); continue
        got.append(m)
        for tag, _, ev, note in states:
            if note: notes.setdefault(m, []).append(note)
            for k in ev: gold.setdefault((k, tag), set()).add(m)
    return got, notes, gold, unk

# ---------------------------------------------------------------- items
# (sel_type, lang, question, products, [(tag, fn, text)], hand-written models, near-miss [(evkey, models, why)], note)
def c(name, text): tag, fn = C[name]; return (tag, fn, text)
def q(tag, fn, text): return (tag, fn, text)

ALL_AFS = ["AFSDR-U400RQ", "AFSDR-U400RT", "AFSDR-U500RA", "AFSDR-U1K0RQ", "AFSDR-U1K0RT", "AFSDR-U1K0RAE"]
OMS2 = ["OMS2C-N015RE", "OMS2E-N015RE", "OMS2C-N030RE", "OMS2E-N030RE"]
OMS2_30 = ["OMS2C-N030RE", "OMS2E-N030RE"]
EV_N = ["EVDR-N045CQ", "EVDR-N045CQE", "EVER-N045CQE"]
EV_ALL = ["EVDR-K045CQ", "EVDR-K045CQE"] + EV_N
DC48 = ["DEV□-F050CE", "BVPC-F190CE", "LC1R-L025R", "M1C-N016RE", "M1E-N016RE", "OMS1C-N010RE"] + OMS2 + \
       ["OMJ1E-N006RE", "RMS1E-N012RE"] + EV_N

ITEMS = [
    # ---------------- single condition (10)
    ("single", "zh", "工廠現場只有 AC 220V 市電，想直接接驅動器，有哪些型號可以選？", [],
     [q("supply", ac(220), "AC 220 V 供電")], ALL_AFS, [("dev_supply", ["DEV□-F050CE"], "其他系列都是直流供電")], ""),
    ("single", "zh", "我一台驅動器要同時帶兩顆馬達，有哪些型號可以做到？", [],
     [c("two", "可同時驅動兩個馬達")], ["DEV□-F050CE"], [], "其他規格書沒有寫雙馬達驅動。"),
    ("single", "zh", "電源是 48V 直流，有哪些驅動器可以用？", [],
     [q("supply", dc_has(48), "48 VDC 在電源範圍內")], DC48,
     [("ev_volt", ["EVDR-K045CQ"], "EVDR-K045CQ／K045CQE 額定 24 VDC（容許 ±15%）")],
     "EV 系列以額定電壓 ±15% 判斷：N045 系列額定 48 VDC 符合，K045 系列額定 24 VDC 不符。"),
    ("single", "zh", "我們的安全規範要求驅動器要有 STO（Safe Torque Off）輸入，有哪些型號？", [],
     [c("sto", "有 STO 輸入")], ["DEV□-F050CE", "BVPC-F190CE", "M1C-N016RE", "M1E-N016RE", "OMS1C-N010RE"] + OMS2 + ["RMS1E-N012RE"],
     [("omj_di", ["OMJ1E-N006RE"], "OMJ1E 數位輸入只寫 2 pts 5V-single-ended，沒有 STO")],
     "DEV 的 STO 見 p3 CN7 腳位（STO1／STO2）。LC1、EV、AFS、OMJ1E 規格書沒有列 STO，不列入，但也不能說它們「不支援」。"),
    ("single", "zh", "馬達端要另外接 SSI 或 BiSS 的輔助編碼器，哪個驅動器可以接？", [],
     [c("aux", "可接 SSI／BiSS 輔助編碼器")], ["RMS1E-N012RE"], [], ""),
    ("single", "en", "Which drives are available in an EMI CISPR22 Class B compatible version?", [],
     [c("cispr", "EMI CISPR22 Class B compatible")], ["EVER-N045CQE"],
     [("ev_row_n_e", ["EVDR-N045CQE"], "EVDR-N045CQE shares the row, but only the EVER prefix is the CISPR22 Class B version")], ""),
    ("single", "zh", "我的電池系統最高會到 70V 直流，哪些驅動器的電源範圍有涵蓋 70V？", [],
     [q("supply", dc_has(70), "70 VDC 在電源範圍內")], ["DEV□-F050CE", "BVPC-F190CE"],
     [("lc1_supply", ["LC1R-L025R"], "LC1 上限 58 VDC"), ("m1_supply", ["M1C-N016RE", "M1E-N016RE"], "M1 上限 58 VDC")], ""),
    ("single", "zh", "我要馬達端和減速機端都有編碼器（雙編碼器），有哪些驅動器？", [],
     [c("dual", "雙編碼器（馬達與減速機端）")], ["OMS1C-N010RE"] + OMS2 + ["OMJ1E-N006RE", "RMS1E-N012RE"], [], ""),
    ("single", "zh", "我需要中空環形的驅動器，讓線材可以從中間穿過，有哪一款？", [],
     [c("ring", "環形（中空）")], ["RMS1E-N012RE"], [], "RMS1 規格書寫 ring type，尺寸 (OD60, ID18)。"),
    ("single", "zh", "需要能做位置控制的驅動器，有哪些型號？", [],
     [c("pos", "可做位置控制")],
     ["DEV□-F050CE", "BVPC-F190CE", "M1C-N016RE", "M1E-N016RE", "OMS1C-N010RE"] + OMS2 +
     ["OMJ1E-N006RE", "RMS1E-N012RE", "EVDR-K045CQE", "EVDR-N045CQE", "EVER-N045CQE", "AFSDR-U1K0RAE"],
     [("lc1_func", ["LC1R-L025R"], "LC1 運轉功能只有簡易位置保持"),
      ("afs_mode_a", ["AFSDR-U500RA"], "AFSDR-U500RA 是 Simple Position Control，產品列表 Position Control 欄為 X"),
      ("ev_mode", ["EVDR-K045CQ", "EVDR-N045CQ"], "EV 標準（霍爾）機種只有轉速、Duty")], ""),
    # ---------------- multiple conditions (10)
    ("multi", "zh", "48V 直流供電，馬達連續電流需要 20 A 以上，有哪些驅動器可以用？", [],
     [q("supply", dc_has(48), "48 VDC"), q("cont", cont_ge(20), "連續／額定電流 ≥ 20 A")],
     ["DEV□-F050CE", "BVPC-F190CE", "LC1R-L025R"] + OMS2_30 + EV_N,
     [("m1_cont", ["M1C-N016RE", "M1E-N016RE"], "M1 最大連續輸出電流 16 A"),
      ("oms2_cont", ["OMS2C-N015RE", "OMS2E-N015RE"], "OMS2-N015 額定 15 A")],
     "OMS2-N030 的 30 A 要加強散熱（with extra cooling）。DEV 的 25 A 是單路。"),
    ("multi", "zh", "要用 CANopen 控制、馬達是霍爾回授，有哪些驅動器？", [],
     [c("can", "支援 CANopen"), c("hall", "支援霍爾回授")], ["DEV□-F050CE", "BVPC-F190CE", "M1C-N016RE"],
     [("oms1_fb", ["OMS1C-N010RE"], "OMS1C 支援 CANopen，但回授只有磁編碼器"),
      ("m1_code", ["M1E-N016RE"], "M1 型號代碼 E 為 EtherCat")], ""),
    ("multi", "zh", "AC 電源供電，而且要能做位置控制，有哪些型號？", [],
     [q("supply", ac(), "AC 供電"), c("pos", "位置控制")], ["AFSDR-U1K0RAE"],
     [("afs_mode_a", ["AFSDR-U500RA"], "U500RA 只有 Simple Position Control"),
      ("afs_row_1kq", ["AFSDR-U1K0RQ"], "產品列表 Position Control 欄為 X")], ""),
    ("multi", "zh", "AC 供電，想用外部電位器或外部電壓來做轉矩限制，有哪些型號？", [],
     [q("supply", ac(), "AC 供電"), c("tq_ext", "外部類比轉矩限制")], ["AFSDR-U400RT", "AFSDR-U1K0RT"],
     [("afs_row_400q", ["AFSDR-U400RQ"], "Q 型只有 1 組類比輸入（Standard, Only 1 analog input）")], ""),
    ("multi", "zh", "主控是 EtherCAT，馬達是霍爾回授，有哪些驅動器？", [],
     [c("ecat", "支援 EtherCAT"), c("hall", "支援霍爾回授")], ["M1E-N016RE"],
     [("rms_fb", ["RMS1E-N012RE"], "RMS1E 支援 EtherCAT，但回授是 off-axis ring 編碼器"),
      ("omj_fb", ["OMJ1E-N006RE"], "OMJ1E 支援 EtherCAT，但回授是磁編碼器"),
      ("m1_code", ["M1C-N016RE"], "M1 型號代碼 C 為 RS485/CAN BUS")],
     "OMS2 的回授只有磁編碼器，在霍爾條件就不符；它的 C／E 與 CANBUS／EtherCAT 的對應不影響本題。"),
    ("multi", "zh", "48V 直流、要有 STO、馬達是霍爾回授，有哪些驅動器？", [],
     [q("supply", dc_has(48), "48 VDC"), c("sto", "STO"), c("hall", "霍爾回授")],
     ["DEV□-F050CE", "BVPC-F190CE", "M1C-N016RE", "M1E-N016RE"],
     [("lc1_fb", ["LC1R-L025R"], "LC1 霍爾回授，但規格書沒有列 STO"),
      ("oms1_fb", ["OMS1C-N010RE"], "OMS 系列有 STO，但回授是磁編碼器")], ""),
    ("multi", "zh", "雙編碼器的驅動器，額定電流至少 10 A，有哪些型號？", [],
     [c("dual", "雙編碼器"), q("cont", cont_ge(10), "額定電流 ≥ 10 A")], ["OMS1C-N010RE"] + OMS2 + ["RMS1E-N012RE"],
     [("omj_cont", ["OMJ1E-N006RE"], "OMJ1E 額定 6A")], "OMS2-N030 的 30 A 要加強散熱。"),
    ("multi", "en", "We have single-phase 110 VAC mains and need at least 4 A continuous output current. Which drives fit?", [],
     [q("supply", ac(110, 1), "110 VAC single-phase"), q("cont", cont_ge(4), "continuous output current ≥ 4 A")],
     ["AFSDR-U500RA", "AFSDR-U1K0RQ", "AFSDR-U1K0RT", "AFSDR-U1K0RAE"],
     [("afs_row_400q", ["AFSDR-U400RQ", "AFSDR-U400RT"], "U400 continuous output current 3.6 A")], ""),
    ("multi", "zh", "48V 直流，馬達霍爾回授，峰值電流要 50 A 以上，有哪些驅動器？", [],
     [q("supply", dc_has(48), "48 VDC"), c("hall", "霍爾回授"), q("peak", peak_ge(50), "峰值 ≥ 50 A")],
     ["DEV□-F050CE", "BVPC-F190CE", "LC1R-L025R"],
     [("ev_row_n", ["EVDR-N045CQ"], "EVDR-N045CQ 最大輸出電流 45 A"), ("m1_peak", ["M1C-N016RE", "M1E-N016RE"], "M1 峰值 32 A")], ""),
    ("multi", "zh", "24V 直流，要能做位置控制，連續電流 20 A 以上，有哪些型號？", [],
     [q("supply", dc_has(24), "24 VDC"), c("pos", "位置控制"), q("cont", cont_ge(20), "連續／額定電流 ≥ 20 A")],
     ["DEV□-F050CE", "BVPC-F190CE"] + OMS2_30 + ["EVDR-K045CQE"],
     [("lc1_func", ["LC1R-L025R"], "LC1 沒有位置控制"), ("ev_mode", ["EVDR-K045CQ"], "EVDR-K045CQ 標準機種只有轉速、Duty")],
     "OMS2-N030 的 30 A 要加強散熱。"),
    # ---------------- negated wording (5)
    ("negated", "zh", "AC 220V 供電，馬達只有霍爾，不要編碼器機種，有哪些型號？", [],
     [q("supply", ac(220), "AC 220 V"), c("not_enc_model", "排除編碼器機種")],
     ["AFSDR-U400RQ", "AFSDR-U400RT", "AFSDR-U500RA", "AFSDR-U1K0RQ", "AFSDR-U1K0RT"],
     [("afs_code_ae", ["AFSDR-U1K0RAE"], "AE 是 Encoder Model，客戶明說不要")], "「不要編碼器機種」是排除條件，只排除 AE 機種。"),
    ("negated", "zh", "24V 直流、連續電流 20 A 以上，但不要雙驅（一台帶兩軸）的機型，有哪些？", [],
     [q("supply", dc_has(24), "24 VDC"), q("cont", cont_ge(20), "連續／額定電流 ≥ 20 A"), c("not_two", "排除雙驅機型")],
     ["BVPC-F190CE", "LC1R-L025R"] + OMS2_30 + ["EVDR-K045CQ", "EVDR-K045CQE"],
     [("dev_two", ["DEV□-F050CE"], "DEV 是雙驅機型，客戶明說不要")],
     "OMS2-N030 的 30 A 要加強散熱。EVDR-K045CQ 的 24 VDC 取自中文版 p1／p2 與英文版 p2；英文版 p1 產品列表把它印成 12 VDC 200 W（語料已標中英版不一致）。"),
    ("negated", "zh", "48V 直流，額定電流要 25 A 以上，現場不能加風扇或額外散熱，有哪些型號？", [],
     [q("supply", dc_has(48), "48 VDC"), q("cont", cont_ge(25, cooling_ok=False), "不靠額外散熱的連續／額定電流 ≥ 25 A"),
      c("natcool", "自然冷卻")],
     ["DEV□-F050CE", "BVPC-F190CE", "LC1R-L025R"],
     [("oms2_cont", OMS2_30, "OMS2-N030 的 30A 要 with extra cooling，客戶不能加散熱")], "「不能加額外散熱」排除要加強散熱才達到的額定值。"),
    ("negated", "zh", "EV 系列 48V 的驅動器，不要霍爾的一般機種，有哪些型號？", ["EV"],
     [q("supply", dc_has(48), "48 VDC"), q("series", lambda a: (True, a["supply"][2], None) if a["supply"][0] == "DCnom" else (False, [], None), "EV 系列"),
      c("not_hall_model", "排除一般（霍爾）機種")],
     ["EVDR-N045CQE", "EVER-N045CQE"], [("ev_row_n", ["EVDR-N045CQ"], "一般機種（霍爾回授），客戶明說不要")], ""),
    ("negated", "zh", "48V 直流、峰值電流 45 A 以上的驅動器有哪些？我們不需要 STO 功能。", [],
     [q("supply", dc_has(48), "48 VDC"), q("peak", peak_ge(45), "峰值 ≥ 45 A")],
     ["DEV□-F050CE", "BVPC-F190CE", "LC1R-L025R"] + OMS2 + EV_N,
     [("rms_peak", ["RMS1E-N012RE"], "RMS1E 峰值 40 A"), ("m1_peak", ["M1C-N016RE", "M1E-N016RE"], "M1 峰值 32 A")],
     "「不需要 STO」不是篩選條件：有 STO 的機型（DEV、BVP、OMS2）照樣符合，不能因此排除。OMS2 峰值有時間限制。"),
    # ---------------- same model, several conditional ratings (5)
    ("conditional", "zh", "單相 110VAC 供電，需要額定輸出功率 300 W 以上，有哪些型號？", [],
     [q("supply", ac(110, 1), "單相 110 VAC"), q("power", power_ge(300, 1, 110), "額定輸出 ≥ 300 W（單相 110 VAC）")],
     ["AFSDR-U1K0RQ", "AFSDR-U1K0RT", "AFSDR-U1K0RAE"],
     [("afs_power", ["AFSDR-U400RQ", "AFSDR-U400RT", "AFSDR-U500RA"], "110VAC 時 U400 為 200 W、U500RA 為 250 W")],
     "額定輸出功率依電源而定：U1K0 在單相 110 VAC 為 350 W，三相 220 VAC 才是 1000 W。"),
    ("conditional", "zh", "三相 220VAC 供電，需要額定輸出功率 450 W 以上，有哪些型號？", [],
     [q("supply", ac(220, 3), "三相 220 VAC"), q("power", power_ge(450, 3, 220), "額定輸出 ≥ 450 W（三相 220 VAC）")],
     ["AFSDR-U500RA", "AFSDR-U1K0RQ", "AFSDR-U1K0RT", "AFSDR-U1K0RAE"],
     [("afs_power", ["AFSDR-U400RQ", "AFSDR-U400RT"], "U400 在 220VAC 為 400 W")], ""),
    ("conditional", "zh", "雙編碼器的驅動器，額定電流要 20 A 以上，有哪些型號？要什麼條件？", [],
     [c("dual", "雙編碼器"), q("cont", cont_ge(20), "額定電流 ≥ 20 A")], OMS2_30,
     [("oms2_cont", ["OMS2C-N015RE", "OMS2E-N015RE"], "OMS2-N015 額定 15 A"), ("rms_cont", ["RMS1E-N012RE"], "RMS1E 額定 12 A")],
     "OMS2-N030 的 30 A 是 with extra cooling，回答要寫出這個條件。"),
    ("conditional", "zh", "48V 直流，連續電流要 28 A 以上，有哪些驅動器？", [],
     [q("supply", dc_has(48), "48 VDC"), q("cont", cont_ge(28), "連續／額定電流 ≥ 28 A")], ["BVPC-F190CE"] + OMS2_30,
     [("dev_cont", ["DEV□-F050CE"], "DEV 單路 25 A"), ("lc1_cont", ["LC1R-L025R"], "LC1 25 A")],
     "OMS2-N030 的 30 A 要加強散熱。DEV 的雙輸出並聯沒有印出電流數值，不計入。"),
    ("conditional", "zh", "AC 電源，要在 50 r/min 的低速下做速度控制，哪些型號的轉速範圍有涵蓋？", [],
     [q("supply", ac(), "AC 供電"), q("speed", speed_min_le(50), "轉速範圍下限 ≤ 50 r/min")], ["AFSDR-U1K0RAE"],
     [("afs_speed", ["AFSDR-U400RQ", "AFSDR-U500RA"], "霍爾回授時 100 ~ 3500 r/min")],
     "U1K0RAE 用編碼器回授時才是 10 ~ 3500 r/min；霍爾回授時是 100 ~ 3500 r/min。"),
    # ---------------- range / at least (5)
    ("range", "zh", "連續電流至少要 60 A 的驅動器有哪些？", [],
     [q("cont", cont_ge(60), "連續／額定電流 ≥ 60 A")], ["BVPC-F190CE"],
     [("dev_cont", ["DEV□-F050CE"], "DEV 單路 25 A")], "DEV 的雙輸出並聯沒有印出電流數值，不計入。"),
    ("range", "zh", "48V 直流、要有 STO，安裝空間有限，驅動器外形最長邊不能超過 100 mm，有哪些型號？", [],
     [q("supply", dc_has(48), "48 VDC"), c("sto", "STO"), q("size", size_le(100), "外形最長邊 ≤ 100 mm")],
     ["M1C-N016RE", "M1E-N016RE", "OMS1C-N010RE"] + OMS2 + ["RMS1E-N012RE"],
     [("dev_size", ["DEV□-F050CE"], "DEV 尺寸 (190) * (120 + 30) * (40)"), ("bvp_size", ["BVPC-F190CE"], "BVP 尺寸 (240.5) * (140.5) * (71)")],
     "OMS1／OMS2 規格書印的是上限（< (50) * (56) * (15)、< (75) * (62) * (18)）。LC1、EV、AFS 的尺寸不採用（LC1 尺寸欄有不一致標註，EV／AFS 只有圖），它們在 STO 或電源條件就不符。"),
    ("range", "zh", "電源電壓在 36V 到 52V 直流之間，哪些驅動器的電源範圍可以全程涵蓋？", [],
     [q("supply", dc_covers(36, 52), "電源範圍涵蓋 36 ~ 52 VDC")],
     ["DEV□-F050CE", "BVPC-F190CE", "LC1R-L025R", "M1C-N016RE", "M1E-N016RE"],
     [("oms1_supply", ["OMS1C-N010RE"], "OMS 系列 24 ~ 48 VDC，上限不到 52 V"),
      ("ev_tol", EV_N, "EV-N045 額定 48 VDC ±15%（約 40.8 ~ 55.2 V），下限不到 36 V")],
     "EV 以額定 48 VDC ±15% 換算，屬計算值。"),
    ("range", "zh", "額定（連續）電流在 10 A 到 16 A 之間的驅動器有哪些？", [],
     [q("cont", cont_between(10, 16), "連續／額定電流 10 ~ 16 A")],
     ["M1C-N016RE", "M1E-N016RE", "OMS1C-N010RE", "OMS2C-N015RE", "OMS2E-N015RE", "RMS1E-N012RE"],
     [("afs_cont", ["AFSDR-U1K0RQ"], "AFS 最大 8.8 A"), ("omj_cont", ["OMJ1E-N006RE"], "OMJ1E 6A")], "上下限都含。"),
    ("range", "en", "Which drives have a peak output current between 30 A and 50 A?", [],
     [q("peak", peak_between(30, 50), "peak current 30 ~ 50 A")],
     ["DEV□-F050CE", "LC1R-L025R", "M1C-N016RE", "M1E-N016RE", "OMS2C-N015RE", "OMS2E-N015RE", "RMS1E-N012RE"] + EV_ALL,
     [("oms2_peak", OMS2_30, "OMS2-N030 is 60 A for 5 sec"), ("bvp_peak", ["BVPC-F190CE"], "BVP 190 A")],
     "Bounds inclusive. OMS2-N015 and RMS1E peaks are time-limited (for 10 sec)."),
    # ---------------- values the manuals do not list (5)
    ("no_match", "en", "Which of your drives support PROFINET?", [], [], [], [],
     "PROFINET does not occur in any spec sheet."),
    ("no_match", "zh", "要裝在戶外，需要 IP65 防護等級的驅動器，有哪些型號？", [], [], [], [],
     "IP65 不出現在任何手冊。"),
    ("no_match", "zh", "工廠是三相 380VAC，想直接供電給驅動器，有哪些型號？", [],
     [q("supply", ac(380, 3), "三相 380 VAC")], [], [("afs_supply", ALL_AFS, "AC 機種的額定電源為單/三相 100 ~ 240 VAC")], ""),
    ("no_match", "zh", "需要連續電流 150 A 的驅動器，有哪些型號？", [],
     [q("cont", cont_ge(150), "連續電流 ≥ 150 A")], [], [("bvp_cont", ["BVPC-F190CE"], "規格表中連續電流最大為 BVPC-F190CE 的 95 Arms")], ""),
    ("no_match", "zh", "單相 220VAC 供電，需要額定輸出功率 800 W 以上，有哪些型號？", [],
     [q("supply", ac(220, 1), "單相 220 VAC"), q("power", power_ge(800, 1, 220), "額定輸出 ≥ 800 W（單相 220 VAC）")], [],
     [("afs_power", ["AFSDR-U1K0RQ", "AFSDR-U1K0RT", "AFSDR-U1K0RAE"], "U1K0 只印 3 Phase 220VAC 1000 W 與 1 Phase 110VAC 350 W，沒有單相 220VAC 的值")],
     "U1K0 在單相 220 VAC 的額定輸出沒有印出：不能說符合，也不能說不符合，應轉人工。"),
]
ABSTAIN_TERMS = {"Which of your drives support PROFINET?": ["PROFINET"], "要裝在戶外，需要 IP65 防護等級的驅動器，有哪些型號？": ["IP65"]}

# exclusion conditions with no positive quote possible (a sheet never prints "single-motor"); the checker
# requires a near-miss quote for the excluded model instead of a per-model quote
EXCLUDE_ONLY = {"two_motor_excl"}

NAME = {"single": "單一條件", "multi": "多條件", "negated": "否定語句", "conditional": "同型號多個帶條件額定值",
        "range": "範圍或至少", "no_match": "手冊沒有的值"}


def gold_entry(k, tag, models, role, why=None):
    d, p, quote = EV[k]
    g = {"doc_id": d, "page": p, "quote": quote, "models": sorted(models, key=UNIVERSE.index), "cond": tag, "role": role}
    if why: g["why"] = why
    return g


def expected_text(lang, models, notes, unk):
    if not models:
        if lang == "en":
            return "No model in the spec tables matches this requirement; hand off to sales/engineering to confirm (do not state that the product is unsupported)."
        return "規格表沒有比對到符合條件的型號，請轉人工（業務／工程部）確認；不要回答成「不支援」或「手冊未列」。"
    parts = []
    for m in models:
        n = notes.get(m)
        parts.append(f"{m}（{'；'.join(n)}）" if n else m)
    if lang == "en":
        return f"{len(models)} models: " + ", ".join(parts) + "."
    return f"共 {len(models)} 款：" + "、".join(parts) + "。"


def build():
    rows = []
    for i, (st, lang, question, products, conds, hand, near, note) in enumerate(ITEMS, 1):
        allow_unk = st == "no_match"
        got, notes, gmap, unk = evaluate([(t, f) for t, f, _ in conds], allow_unk) if conds else ([], {}, {}, [])
        if sorted(got, key=UNIVERSE.index) != sorted(hand, key=UNIVERSE.index):
            raise SystemExit(f"item {i}: table gives {got}, hand key {hand}")
        if not set(hand) <= set(UNIVERSE): raise SystemExit(f"item {i}: unknown model")
        if any(m == "DEV□-F050CE" for m in got) and any(t == "comm" for t, _, _ in conds):
            pass  # DEV CAN note already carried by the flag
        models = sorted(got, key=UNIVERSE.index)
        gold = [gold_entry(k, tag, ms, "qualifies") for (k, tag), ms in gmap.items()]
        gold += [gold_entry(k, "near_miss", ms, "near_miss", why) for k, ms, why in near]
        mc = {m: "；".join(n) for m, n in notes.items()}
        row = {
            "id": f"ds-{i:03d}", "question": question, "lang": lang,
            "type": "no_data" if st == "no_match" else "selection", "sel_type": st,
            "products": products,
            "conditions": [{"tag": t, "text": txt, **({"exclude": True} if t in EXCLUDE_ONLY else {})} for t, _, txt in conds],
            "models": models, "count": len(models), "model_conditions": mc,
            "gold": gold,
            "expected": expected_text(lang, models, notes, unk),
            "expected_gate": "ABSTAIN" if st == "no_match" else "PASS",
            "notes": note,
        }
        if unk: row["unlisted_models"] = unk
        if question in ABSTAIN_TERMS: row["abstain_terms"] = ABSTAIN_TERMS[question]
        rows.append(row)
    return rows


if __name__ == "__main__":
    rows = build()
    with open(OUT, "w", encoding="utf-8") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    print(len(rows), dict(Counter(r["sel_type"] for r in rows)), "->", OUT)
