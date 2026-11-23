內容

## Product Summary

48VDC 10A Small servo drive with dual encoder for joint motor.

NOTE: This is a preliminary specification. All specifications in this document are subjected to change without notifications to the related stakeholders.

[圖] Product Summary

## Technical Data

## Power Specifications

| Model | Model | OMS1C-N010RE |
|---|---|---|
| Rated supply voltage | VDC | 24 ~ 48 |
| Overvoltage | VDC | 63 |
| Undervoltage | VDC | 18 |
| Maximum output current (rms) | A | 20 for 10 sec |
| Rated output current (rms) | A | 10 |

## Control Specifications

| Item | Specifications |
|---|---|
| Supported motor feedback | Motor: 12+ bit Magnetic Encoder<br>Reducer: 12+ bit Magnetic Encoder |
| Supported motor type | BLDC / Servo |
| Mode of operation | Duty, Speed, Position, Torque limit |
| Digital input | 2 pts: STO1、STO2 (5~30VDC)<br>1 pt: MOTOR-OT (NTC: R25=10K, R25/100~=4000)[手冊疑似錯誤：NTC B-value notation is usually written as B25/100; retained as printed] |
| Digital output | 5 pts: ENC1-A、ENC1-B、ENC2-A、ENC2-B、STO-OUT<br>5V-single-ended |
| Protect functions | Over-current, overload, overvoltage, undervoltage, overheat, motor-feedback error, init-inhibit, motor stall, external-error, communication-error, parameter-error |
| Operation data | Speed (1 to 6,000 RPM, limited by encoder and motor speed)<br>ACC/DEC time (0.10 sec to 10.00 sec for 3kRPM)<br>Position (signed 32 bits max)<br>Torque limit (20.0% ~ 200.0%)<br>1kHz (internal control loop) |

## Communication Specifications

| Item | Specifications |
|---|---|
| CANBUS | CANOpen, 1Mps[手冊疑似錯誤：unit may be Mbps; retained as printed]<br>CiA301 (Dexmart Multi-drive supported) / CiA402 device profile<br>ID set by parameter |
| UART | Modbus RTU、115200bps (for parameter setting)<br>ID set by parameter |

## General Specifications

| Item | Item | Specifications |
|---|---|---|
| Operating Environment | Ambient temperature | 0 to 40 degC |
| Operating Environment | Ambient humidity | < 85% RH (non-condensing) |
| Operating Environment | Altitude | < 1000 m (0.85 to 1.05 atm) |
| Storage Environment | Ambient temperature | -25 to 70 degC |
| Storage Environment | Ambient humidity | < 85% RH (non-condensing) |
| Storage Environment | Altitude | < 3000 m |
| Dimension | Dimension | < (50) * (56) * (15) |
| Power connectors | Power connectors | XT30 |
| Motor Power connectors | Motor Power connectors | Wire solder through holes |
| MOTOR-OT connectors | MOTOR-OT connectors | Wire solder pad |
| IO connectors | IO connectors | BM08B-GHS-TBT(LF)(SN) |
| Communication connectors | Communication connectors | CANBUS: SM02B-GHS-TB(LF)(SN)<br>UART: DF14A-3P-1.25H(52) |

## Dimension (mm)

[圖] Dimension (mm)

[圖] Dimension (mm)
J3: UART Port
J2: IO Port
SW1: CAN Terminal R Setting
J5
J4/J5: CANBUS Ports
J4
J1: Power Port

[圖] Dimension (mm)
| Dimension | Value |
|---|---|
| [判讀] plate thickness | 1.60 |
| [判讀] overall width | 49.60 |
|  | 2.50 |
|  | 5.00 |
|  | 4.20 |
|  | 1.10 |
| [判讀] hole diameter | Ø2.00x4 |
| [判讀] edge distance | 8.60 |
| [判讀] hole diameter | Ø2.25x3 |
|  | 24.80 |
| [判讀] overall depth | 55.20 |
| [判讀] mounting hole pitch | 38.00 |
|  | 27.60 |
|  | 11.60 |
| [判讀] edge distance | 8.60 |
| [判讀] mounting hole pitch | 38.00 |

Motor Encoder
Reducer Encoder
U
V
W

## Interface

## Power - J1

B+ GND

## IO - J2

| Pin | Function |
|---|---|
| 1 | ENC1-A-OUT |
| 2 | ENC1-B-OUT |
| 3 | ENC2-A-OUT |
| 4 | ENC2-B-OUT |
| 5 | GND |
| 6 | STO1-IN |

[圖] IO - J2
8
7
6
5
4
3
2
1

| Pin | Function |
|---|---|
| 7 | STO2-IN |
| 8 | STO-OUT |

## UART - J3

| Pin | Function |
|---|---|
| 1 | GND |
| 2 | RXD (connect to host TXD) |
| 3 | TXD (connect to host RXD) |

[圖] UART - J3
1
2
3

## CANBUS - J4

| Pin | Function |
|---|---|
| 1 | CANH |
| 2 | CANL |

[圖] CANBUS - J4
2
1

## SW1

SW1-1 ON =With internal CANBUS Terminal Resistor 120R

SW1-1 OFF = Without internal CANBUS Terminal Resistor

SW1-2 = Reserved

[圖] SW1
2
ON
1

## Encoder Magnet Arrangement Requirement

[圖] Encoder Magnet Arrangement Requirement
Off-axis misalignment
Dummy Gear
N
S
Air Gap
IC
PCB

| Item | Specifications |
|---|---|
| Magnet Diameter | ~phi 10 mm |
| Air Gap | 2.5 ~ 3.0mm |
| Off Axis Misalignment | Max 0.3mm |
| Magnetic flux density | 50 ~ 1000 mT |
| Magnet Thickness | ~ 2.5 mm |
| Encoder Dummy Gear | Diameter: 15 ~ 25 mm (depends on gear ratio)<br>Thickness: 2 ~ 5 mm (depends on mechanical limitation) |
