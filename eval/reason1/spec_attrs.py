#!/usr/bin/env python3
"""Select-3 B: spec-table attributes the selection route could not check (STO, position control, dual encoder,
dual drive, speed range, outline size), from the spec sheets' own lines (corpus_v3/src) only.

  DEXRAG_MVP=3 python3 eval/reason1/spec_attrs.py     -> eval/reason1/spec_parts/attrs.jsonl (then spec_v3.py --build)

Each anchor names its line by a raw substring on its page. A record is written only when that substring is on that
page, the line carries no corpus note ([手冊不一致…], [原印 …], [判讀] …), and spec_v3.why_bad keeps it. A model with no
anchor for a field is unknown for it: nothing is filled from a series name, a model letter or a missing word.
Not written (left unknown on purpose):
  - dual drive "no" for any model: no sheet prints a single-axis statement; only DEV prints 雙驅.
  - LC1 size (its 尺寸 line carries [手冊不一致]); EV / AFS size (drawings only).
  - EV standard models' position control (a mode list without it is not a printed "no"); EVER-N045CQE position and speed
    (named only on the annotated p1 product row, not in the control-table headers).
  - OMS1 / OMS2 STO from the p2 Digital input row (annotated line); their pin tables are used instead.
  - OMS / OMJ1E / RMS1 "Operation data: Speed (1 to 6,000 RPM, limited by encoder and motor speed)": a speed data range,
    not a printed speed control range.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import spec_v3  # noqa: E402

OUT = spec_v3.PARTS / "attrs.jsonl"
AFS_COLS = "AFS p2 Control Specification header: AFSDR-U400R□、AFSDR-U1K0R□ | AFSDR-U500RA | AFSDR-U1K0RAE"
EV_COLS = "EV zh p2 控制規格 header: 標準機種 EVDR-K045CQ / EVDR-N045CQ | 編碼器機種 EVDR-K045CQE / EVDR-N045CQE"
AFS_PLAIN = ("AFSDR-U400RQ", "AFSDR-U400RT", "AFSDR-U1K0RQ", "AFSDR-U1K0RT")  # the AFSDR-U400R□、AFSDR-U1K0R□ column

# (product, models, field, doc_id, page, raw quote, value, min, max, conditions)
A = []


def add(product, models, field, doc, page, quote, value, lo=None, hi=None, cond=""):
    for m in ([models] if isinstance(models, str) else models):
        A.append({"kind": "spec", "product": product, "model": m, "field": field, "min": lo, "max": hi,
                  "unit": spec_v3.FIELDS[field], "value": value, "conditions": cond, "doc_id": doc, "page": page,
                  "quote": quote})


# --- STO -------------------------------------------------------------------------------------------------------------
add("DEV", "DEV□-F050CE", "sto", "dev-ss", 3, "|25|STO1|馬達斷電 1|-|", "STO1 馬達斷電 1", cond="CN7 pin table")
add("bvp", "all", "sto", "bvp-ss-en", 1, "| STO | STO1, STO2, 5 to 30V PNP input (Both STO1 and STO2 must be active to operate the motor). |",
    "STO1, STO2, 5 to 30V PNP input")
add("bvp", "all", "sto", "bvp-ss-zh", 1, "| STO | STO1, STO2, 5 ~ 30VDC PNP 輸入", "STO1, STO2, 5 ~ 30VDC PNP 輸入")
add("m1", "all", "sto", "m1-ss", 2, "| STO(Safe torque off) | 2 組 STO，可使用外部電源 5~30VDC |", "2 組 STO，可使用外部電源 5~30VDC")
add("oms1", "all", "sto", "oms1-ss", 4, "| 6 | STO1-IN |", "STO1-IN", cond="IO connector pin table")
add("oms2", "all", "sto", "oms2-ss", 5, "| 6 | STO1-IN |", "STO1-IN", cond="IO connector pin table")
add("rms1", "all", "sto", "rms1-ss-en", 2, "| Digital input | 2 pts: STO1、STO2 (5~30VDC)", "2 pts: STO1、STO2 (5~30VDC)")

# --- position control ------------------------------------------------------------------------------------------------
add("DEV", "DEV□-F050CE", "position_control", "dev-ss", 2, "|運轉功能|開環控制、轉速控制、位置控制、轉矩限制、簡易位置保持(霍爾機種)",
    "開環控制、轉速控制、位置控制、轉矩限制", cond="運轉功能")
add("bvp", "all", "position_control", "bvp-ss-en", 2,
    "| Operation Functions | Open-loop duty, speed mode, position mode, torque limit, slight position keeping (hall model)",
    "Open-loop duty, speed mode, position mode, torque limit", cond="Operation Functions")
add("m1", "all", "position_control", "m1-ss", 2, "| 運轉功能 | 開環控制、轉速控制、位置控制、簡易位置保持(霍爾機種)、過壓放電功能(電阻外接) |",
    "開環控制、轉速控制、位置控制", cond="運轉功能")
for prod, doc, quote in (("oms1", "oms1-ss", "| Mode of operation | Duty, Speed, Position, Torque limit |"),
                         ("oms2", "oms2-ss", "| Mode of operation | Duty, Speed, Position, Torque limit |"),
                         ("omj1e", "omj1e-ss", "| Mode of operation | Duty, Speed, Position, Torque limit, Joint mode |"),
                         ("rms1", "rms1-ss-en", "| Mode of operation | Duty, Speed, Position, Torque limit |")):
    add(prod, "all", "position_control", doc, 2, quote, quote.split("|")[2].strip(), cond="Mode of operation")
add("ev", ["EVDR-K045CQE", "EVDR-N045CQE"], "position_control", "ev-ss-zh", 2,
    "| 支援運轉模式 | 支援運轉模式 | 轉速、Duty。預設為: 速度控制模式 | 轉速、Duty、位置控制。預設為: 速度控制模式 |",
    "轉速、Duty、位置控制", cond="支援運轉模式, encoder column; " + EV_COLS)
_AFS_MODES = ("| Mode of Operation | Speed Control, Duty Control, Default: Speed Control Mode | Speed Control, Duty Control, "
              "Simple Position Control. Default: Speed Control Mode | Speed Control, Duty Control, Position Control. "
              "Default: Speed Control Mode |")
add("afs", "AFSDR-U1K0RAE", "position_control", "afs-ss-en", 2, _AFS_MODES,
    "Speed Control, Duty Control, Position Control", cond="Mode of Operation, third column; " + AFS_COLS)
add("afs", "AFSDR-U500RA", "position_control", "afs-ss-en", 2, _AFS_MODES,
    "Speed Control, Duty Control, Simple Position Control", cond="Mode of Operation, second column; " + AFS_COLS)
for m, row in (("AFSDR-U400RQ", "| AFSDR-U400RQ | Single/Three Phrase 100 ~ 240 VAC | 400 W | 7.2 A | 3.6 A | 5 | 1 | 3 | 1 | O | O | X |"),
               ("AFSDR-U400RT", "| AFSDR-U400RT* | Single/Three Phrase 100 ~ 240 VAC | 400 W | 7.2 A | 3.6 A | 5 | 1 | 3 | 2 | O | O | X |"),
               ("AFSDR-U500RA", "| AFSDR-U500RA | Single/Three Phrase 100 ~ 240 VAC | 500 W | 9.6 A | 4.5 A | 5 | 1 | 3 | 1 | O | O | X |"),
               ("AFSDR-U1K0RQ", "| AFSDR-U1K0RQ | Single/Three Phrase 100 ~ 240 VAC | 1000W* | 17.6 A | 8.8 A | 5 | 1 | 3 | 1 | O | O | X |"),
               ("AFSDR-U1K0RT", "| AFSDR-U1K0RT* | Single/Three Phrase 100 ~ 240 VAC | 1000W* | 17.6 A | 8.8 A | 5 | 1 | 3 | 2 | O | O | X |")):
    add("afs", m, "position_control", "afs-ss-en", 1, row, "X", cond="p1 product table, Position Control column (last)")

# --- dual encoder ----------------------------------------------------------------------------------------------------
for prod, doc, quote in (("oms1", "oms1-ss", "48VDC 10A Small servo drive with dual encoder for joint motor."),
                         ("oms2", "oms2-ss", "48VDC 15A/30A Small servo drive with dual encoder for joint motor."),
                         ("omj1e", "omj1e-ss", "48VDC 6A / Small servo drive with dual encoder for joint motor."),
                         ("rms1", "rms1-ss-en", "48VDC 12A/40A ring type small servo drive with dual encoder for joint motor.")):
    add(prod, "all", "dual_encoder", doc, 1, quote, "servo drive with dual encoder for joint motor")

# --- dual drive (only DEV prints it; nobody prints "single") ---------------------------------------------------------
add("DEV", "DEV□-F050CE", "dual_motor", "dev-ss", 1, "|①|產品別|DEV : DEV 系列雙驅直流無刷馬達驅動器|", "DEV 系列雙驅直流無刷馬達驅動器",
    cond="型號代碼 ① 產品別")

# --- speed control range (default; the sheets say other ranges can be set by parameter) -----------------------------
_AFS_SPEED = ("| Speed Control | Speed Control Range*1 | Hall: 100 ~ 3500 r/min | Hall: 100 ~ 3500 r/min | "
              "Hall: 100 ~ 3500 r/min<br>Encoder: 10 ~ 3500 r/min |")
_SC = "*1 Other speed range can be set through parameter; "
add("afs", AFS_PLAIN + ("AFSDR-U500RA", "AFSDR-U1K0RAE"), "speed_range", "afs-ss-en", 3, _AFS_SPEED,
    "Hall: 100 ~ 3500 r/min", 100, 3500, _SC + AFS_COLS + " (the table continues on p3)")
add("afs", "AFSDR-U1K0RAE", "speed_range", "afs-ss-en", 3, _AFS_SPEED,
    "Encoder: 10 ~ 3500 r/min", 10, 3500, _SC + AFS_COLS + " (the table continues on p3)")
_EV_SPEED = "| 轉速 | 設定範圍 *3 | 85 ~ 3500 r/min | 10 ~ 3500 r/min |"
add("ev", ["EVDR-K045CQ", "EVDR-N045CQ"], "speed_range", "ev-ss-zh", 2, _EV_SPEED, "85 ~ 3500 r/min", 85, 3500,
    "*3 其他轉速範圍可使用參數客製化調整; " + EV_COLS)
add("ev", ["EVDR-K045CQE", "EVDR-N045CQE"], "speed_range", "ev-ss-zh", 2, _EV_SPEED, "10 ~ 3500 r/min", 10, 3500,
    "*3 其他轉速範圍可使用參數客製化調整; " + EV_COLS)

# --- outline size: the longest printed side, mm; "< (…)" is an upper bound only ------------------------------------
add("DEV", "DEV□-F050CE", "size_mm", "dev-ss", 1, "|尺寸 (mm)|(190) * (120 + 30) * (40)|", "(190) * (120 + 30) * (40) mm", 190, 190,
    "longest printed side")
add("bvp", "all", "size_mm", "bvp-ss-en", 1, "| Dimension (mm) | (240.5) * (140.5) * (71) |", "(240.5) * (140.5) * (71) mm", 240.5, 240.5,
    "longest printed side")
add("bvp", "all", "size_mm", "bvp-ss-zh", 1, "| 尺寸 (mm) | (240.5) * (140.5) * (71) |", "(240.5) * (140.5) * (71) mm", 240.5, 240.5,
    "longest printed side")
add("m1", "all", "size_mm", "m1-ss", 1, "| 尺寸 | (90) * (75) * (30) mm | (90) * (75) * (30) mm |", "(90) * (75) * (30) mm", 90, 90,
    "longest printed side")
add("omj1e", "all", "size_mm", "omj1e-ss", 3, "| Dimension | Dimension | OD=50mm, T=20mm |", "OD=50mm, T=20mm", 50, 50,
    "longest printed side (outer diameter)")
add("oms1", "all", "size_mm", "oms1-ss", 3, "| Dimension | Dimension | < (50) * (56) * (15) |", "< (50) * (56) * (15) mm", None, 56,
    "upper bound only (printed with <)")
add("oms2", "all", "size_mm", "oms2-ss", 3, "| Dimension | Dimension | < (75) * (62) * (18) |", "< (75) * (62) * (18) mm", None, 75,
    "upper bound only (printed with <)")
add("rms1", "all", "size_mm", "rms1-ss-en", 3, "| Dimension | Dimension | (60) * (60) * (30) mm (OD60, ID18) |",
    "(60) * (60) * (30) mm (OD60, ID18)", 60, 60, "longest printed side")


def main() -> int:
    bad = []
    for r in A:
        lines = spec_v3.raw_lines(r["doc_id"], r["page"])
        on = [line for line in lines if r["quote"] in line]
        if not on:
            bad.append((r, "raw quote not on its page"))
        elif any(spec_v3.ANNOTATION.search(line) for line in on):
            bad.append((r, "annotated line"))
        elif w := spec_v3.why_bad(r):
            bad.append((r, w))
    for r, why in bad:
        print("REFUSED", r["product"], r["model"], r["field"], r["doc_id"], r["page"], "-", why)
    if bad:
        return 1
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in A), encoding="utf-8")
    print(f"wrote {len(A)} records to {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
