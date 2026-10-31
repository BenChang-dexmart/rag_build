# Spot check dev-um-en

Result: 🔴 6 · 🟡 2

Pages checked: 1–29, every page (110 dpi renders; p8 CN7 table also checked at 250 dpi against the text layer). Every table cell checked against the render: p2 documents/signs, p3 package and product code, p3–4 motor parameters, p5 parts/SW2, p6 environment, p7 power/CN1, p8 CN4/CN7, p9 CN5/CN6/CN8/CN2-3, p11 DI parameters, p12 D0/D1, p14 DO parameters, p16–17 motor state, operation data, torque limit, advanced data, p18–19 control/speed parameters, p20 speed OP mode + OP1 data, p21 throttle, p23 duty parameters, p24 duty OP mode + OP1 data, p26 throttle, p28 alarm register + alarm codes, p29 revision. All 30 fig blocks checked against their crops (p2-f1, p3-f1, p5-f1, p6-f1…f6, p7-f1, p8-f1, p9-f1, p9-f2, p10-f1, p15-f1, p21-f1…f3, p22-f1…f3, p24-f1, p24-f2, p25-f1…f3, p26-f1…f4).

Waiver `C11 p10 p10-f1`: **true**. On the crop, CN7 pins 2 4 / 6 8 / 10 12 14 16 are printed twice, once in the driver-side box and once in the load-side box. I also confirmed the gate note: p22-f3's crop clips "Command", and the page shows "Command speed [RPM]".

## Findings

### 1. 🔴 p8: CN7 default functions of XH1 and XH3 are swapped
- src.md: `| 21 | XH1+ | … | ALM-RST | 22 | XH3+ | … | Reserved |`
- PDF: XH1+ (pin 21) default **Reserved**; XH3+ (pin 22) default **ALM-RST**. The text layer confirms this.
- Impact: a support answer would tell the customer to wire alarm reset to pins 21/23 when the default is pins 22/24.

### 2. 🔴 p24: Duty OP mode table is shifted by one column, and the merged Accel/Decel/Torque cell is lost (R6a)
- src.md: header `| 01-12/01-28 M1/M2 | OP mode | Duty | Accelration Time | Deceleration Time | Torque Limit |`. Row 0 is `| 0 | M1: A0X analog input… | By operation data RAM register. |  |  |  |`, and rows 2–6 follow the same pattern. Only row 1 carries `By operation data RAM register (data No. can be selected depending on the D0/D1 input).`, and it sits in the Duty column.
- PDF: 5 columns (OP mode | Duty | Accel | Decel | Torque). Only OP mode 1's Duty is "By operation data RAM register.". One merged cell, "By operation data RAM register (data No. can be selected depending on the D0/D1 input).", covers Accel/Decel/Torque for all modes 0–6. The p20 speed table is done correctly.
- Impact: duty modes 0 and 2–6 read as if the duty came from the RAM register, and their acceleration, deceleration and torque-limit sources are blank.

### 3. 🔴 p15-f1: ALM-PULSE timing is a number bag
- src.md block: `210 30 30 30 30`
- PDF: `one pattern`, then `ON 30 msec`, `OFF 30 msec`, `ON 30 msec`, `OFF 30 msec`, `Silent (OFF) 210 msec`.
- Impact: the error-code-2 pulse pattern (which segment is ON or OFF, and that 210 ms is the silent gap) cannot be answered.

### 4. 🔴 p22-f1 and p26-f2: pulse-input On Length values are unlabelled or mispaired
- src.md: p22-f1 `1.0 1.5 2.0`. p26-f2 `Voltage On Length Neutral length Max length Min length` / `1.0 1.5 2.0`.
- PDF (both): `Voltage`, `Time`, `On Length`, `Neutral length: 1.5ms`, `Max length: 2.0ms`, `Min length: 1.0ms`, `On Length` ×2.
- Impact: p22-f1 loses the meaning and the ms unit. Read in order, p26-f2 pairs Neutral=1.0, Max=1.5 and Min=2.0, so an answer gets the RC-pulse neutral, min and max wrong. p26-f2 also drops `Time`.

### 5. 🔴 p24-f1, p24-f2, p25-f1, p25-f2, p25-f3, p26-f1: duty graphs are bags of words and numbers
- src.md e.g. p24-f1: `Command duty Duty Max Duty Min speed low threshold analog input range 11 4.8 9.8 0 0.1 02 02 02 02 02 07 08 09 09 1`. p25-f2/f3 and p26-f1 are the same kind of bag.
- PDF: `Command duty [0.1%]`, `ID: 02-07 Duty Max`, `ID: 02-08 Duty Min`, `ID: 02-11 speed low threshold (Vmin)`, `ID: 02-09 Analog input range = 0 ( 4.8V )`, `ID: 02-09 Analog input range = 1 ( 9.8V )`, `Vin [V]`. The throttle graphs also print `ID: 02-26 Throttle Max (Vmax)`, `ID: 02-28 Throttle DeadBand`, `Throttle Map command duty = ( Duty Max - Duty Min ) * Throttle_Map + Duty Min`, `Throttle Map V = ( Vmax + Vmin ) / 2` (or MaxB/MinB, MaxT/MinT), and `MinB MaxB MinT MaxT`. The formulas and MinB/MaxB/MinT/MaxT labels are missing from the blocks.
- In addition, p24-f2 is captioned `OP Mode 1 (Digital operation data)` and placed before the OP Mode 1 text, but the figure is the OP Mode 2 (PFM) graph below the PFM text.
- Impact: parameter IDs are split ("02 07"). That 02-07/02-08 are the duty max/min IDs, that 4.8 V/9.8 V belong to analog range 0/1, and the throttle-duty formula are all lost (compare p21/p22 and p26-f4, which are correct).

### 6. 🔴 p7-f1 (and p6-f1): figure notes dropped, so values are attached to the wrong item
- src.md p7-f1: caption `[圖] Magnetic brake connection (CN1)`, placed after the CN1 pin table, with rows `118.00`, `2.8mm Max.`, `1.5mm`, `Proportion 2:1`.
- PDF p7: the drawing belongs to **3.3.2 Protective earth connection**. It prints `The maximum allowed thickness of the matting terminal is 1.5mm.` and `Detail enlargement A`. Neither is in the block.
- p6-f1 has the same defect at lower weight: the block has a bare row `20~30 mm`. The PDF prints `*1 B+, GND, U, V, W, are high current cables, a bending radius of 20~30 mm or larger is recommended.`, and that note is nowhere in src.md.
- Impact: the 1.5 mm max ring-terminal thickness for protective earth cannot be found and appears to be a CN1 dimension. The 20~30 mm power-cable bending radius loses its meaning.

### 7. 🟡 p8: merged CN7/CN4 cells left in one row only (R6a)
- src.md: pin 4 Y0_N default empty, pin 8 Y1_N default empty. Pins 19/23/20/24 (XH0-/XH1-/XH2-/XH3-) have empty Description and Default. CN4 `| R- |  |`. STO1/STO2 Default empty.
- PDF: `M1 ALM-OUT` is merged over pins 2/4 and `M2 ALM-OUT` over pins 6/8. The XHn+/XHn- pairs share one Description and one Default cell. The CN4 R+/R- description is one merged cell. STO1/STO2 Default prints `-`.
- Impact: a lookup by pin (e.g. "pin 19" or "R-") returns no function. The value exists only on the neighbouring row.

### 8. 🟡 p3→p4: split row 05-10 has no identifying cells on p4 (R6f)
- src.md p4: `|  |  |  |  | over voltage recover).<br>1500 ~ 9000 (0.01V) |  |  |  |`
- PDF: this is the continuation of 05-10 Over voltage (0509h / 4109h, Def 8500). R6f requires the ID, name and registers to be copied to the second part.
- Impact: in a p4 chunk, the 05-10 setting range 1500 ~ 9000 (0.01 V) belongs to no parameter.

## Below the bar (not counted)
- p21 and p26: the throttle direction table drops its merged `Command speed` column. `Command speed` / `See graph below.` appear as loose lines. No value is lost.
- p3: the product-code table has a stray `○` row and prints `6` for `⑥`. Feature `E : Encoder` is still tied to its position.
