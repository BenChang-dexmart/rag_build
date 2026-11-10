<!-- page 1 -->

RMS1 - Joint Motor Servo Drive

## Product Summary

48VDC 12A/40A ring type small servo drive with dual encoder for joint motor.

NOTE: This is a preliminary specification. All specifications in this document are subjected to change without notifications to the related stakeholders.

<!-- fig doc_id=rms1-ss-en page=1 id=p1-f1 kind=other -->
[圖] Product Summary
<!-- /fig -->

<!-- page 2 -->

## Technical Data

### Power Specifications

| | | |
|---|---|---|
| Model | Model | RMS1E-N012RE |
| Rated supply voltage | VDC | 24 ~ 48 |
| Overvoltage | VDC | 63 |
| Undervoltage | VDC | 18 |
| Maximum output current (rms) | A | 40 for 10 sec |
| Rated output current (rms) | A | 12 |

### Control Specifications

| Item | Specifications |
|---|---|
| Supported motor feedback | off-axis ring Motor: 14+bit<br>off-axis ring Reducer: 14+bit |
| Auxiliary Encoder | RS422 / RS485 / SSI / BiSS |
| Supported motor type | BLDC / Servo |
| Mode of operation | Duty, Speed, Position, Torque limit |
| Digital input | 2 pts: STO1、STO2 (5~30VDC)<br>1 pt: MOTOR-OT (NTC: R25=10K, R25/100~=4000) |
| Digital output | BRAKE-OUT |
| Protect functions | Over-current, overload, overvoltage, undervoltage, overheat, motor-feedback error, init-inhibit, motor stall, external-error, communication-error, parameter-error |
| Operation data | Speed (1 to 6,000 RPM, limited by encoder and motor speed)<br>ACC/DEC time (0.10 sec to 10.00 sec for 3kRPM)<br>Position (signed 32 bits max)<br>Torque limit (20.0% ~ 300.0%) |

### Communication Specifications

| Item | Specifications |
|---|---|
| EtherCAT | EtherCAT: CiA402<br>CSP, PP, PV, CST, PT, HM |
| UART | Modbus RTU、115200bps (for parameter setting)<br>ID set by parameter |

<!-- page 3 -->

### General Specifications

| Item | Item | Specifications |
|---|---|---|
| Operating Environment | Ambient temperature | 0 to 40 degC |
| Operating Environment | Ambient humidity | < 85% RH (non-condensing) |
| Operating Environment | Altitude | < 1000 m (0.85 to 1.05 atm) |
| Storage Environment | Ambient temperature | -25 to 70 degC |
| Storage Environment | Ambient humidity | < 85% RH (non-condensing) |
| Storage Environment | Altitude | < 3000 m |
| Dimension | Dimension | (60) * (60) * (30) mm (OD60, ID18) |
| Power connectors | Power connectors | XT30 |
| Motor Power connectors | Motor Power connectors | 1217057-1 |
| MOTOR-OT connectors | MOTOR-OT connectors | Wire solder pad |
| IO connectors | IO connectors | SSI/BISS/RS422: DF52-6S-0.8H(21)<br>RS485: DF52-5S-0.8H(21)<br>STO: BM08B-GHS-TBT(LF)(SN) |
| Communication connectors | Communication connectors | EtherCAT: BM04B-GHS-TBT(LF)(SN) / M04B-SRSS-TB(LF)(SN)<br>UART: DF14A-3P-1.25H(52) |

<!-- page 4 -->

### Dimension (mm)

*Additional heatsink is not included but is required to attach to the power components.

<!-- fig doc_id=rms1-ss-en page=4 id=p4-f1 kind=dimension -->
[圖] Dimension (mm)
| Dimension | Value |
|---|---|
| [判讀] overall width | 57 |
| [判讀] hole diameter | 18 |
<!-- /fig -->

<!-- fig doc_id=rms1-ss-en page=4 id=p4-f2 kind=other -->
[圖] Dimension (mm)
Motor PWR
Power Port
EtherCAT Port
ENC Port
<!-- /fig -->

<!-- fig doc_id=rms1-ss-en page=4 id=p4-f3 kind=dimension -->
[圖] Dimension (mm)
| Dimension | Value |
|---|---|
| [判讀] overall height | 22.57 |
<!-- /fig -->

<!-- fig doc_id=rms1-ss-en page=4 id=p4-f4 kind=dimension -->
[圖] Dimension (mm)
| Dimension | Value |
|---|---|
| | 130° |
| [判讀] hole diameter | Ø2.7 |
| [判讀] hole diameter | Ø2.4 |
| | 20.85 |
| | 26 |
| | 13.48 |
| | 79° |
| | 151° |
| [判讀] hole diameter | Ø2.4 |
<!-- /fig -->

<!-- page 5 -->

### Interface

#### Power

<!-- fig doc_id=rms1-ss-en page=5 id=p5-f1 kind=wiring -->
[圖] Power
<!-- /fig -->

B+ GND

#### MBRAKE

| Pin | Function |
|---|---|
| 1 | MB- |
| 2 | MB+ |

<!-- fig doc_id=rms1-ss-en page=5 id=p5-f2 kind=wiring -->
[圖] MBRAKE
<!-- /fig -->

2 1

#### IO

| Pin | Function |
|---|---|
| 1 | STO-OUT |
| 2 | 5V |
| 3 | 5V |
| 4 | GND |
| 5 | GND |
| 6 | GND |
| 7 | STO2-IN |
| 8 | STO1-IN |

<!-- fig doc_id=rms1-ss-en page=5 id=p5-f3 kind=wiring -->
[圖] IO
Pin 8 7 6 5 4 3 2 1
<!-- /fig -->

8 7 6 5 4 3 2 1

#### UART

| Pin | Function |
|---|---|
| 1 | GND |
| 2 | RXD (connect to host TXD) |
| 3 | TXD (connect to host RXD) |

<!-- fig doc_id=rms1-ss-en page=5 id=p5-f4 kind=wiring -->
[圖] UART
<!-- /fig -->

1 2 3

<!-- page 6 -->

#### EtherCAT IN / OUT

| Pin | Function |
|---|---|
| 1 | EtherCAT-RX_N |
| 2 | EtherCAT-RX_P |
| 3 | EtherCAT-TX_N |
| 4 | EtherCAT-TX_P |

<!-- fig doc_id=rms1-ss-en page=6 id=p6-f1 kind=wiring -->
[圖] EtherCAT IN / OUT
| Pin | Signal |
|---|---|
| 1 | |
| 2 | |
| 3 | |
| 4 | |
<!-- /fig -->

#### EXT Encoder - SSI / BiSS

| Pin | Function |
|---|---|
| 1 | 5V |
| 2 | GND |
| 3 | CLK+ |
| 4 | CLK- |
| 5 | DATA- |
| 6 | DATA+ |

<!-- fig doc_id=rms1-ss-en page=6 id=p6-f2 kind=wiring -->
[圖] EXT Encoder - SSI / BiSS
| Pin | Signal |
|---|---|
| 1 | |
| 2 | |
| 3 | |
| 4 | |
| 5 | |
| 6 | |
<!-- /fig -->

#### EXT Encoder - RS422

| Pin | Function |
|---|---|
| 1 | 5V |
| 2 | GND |
| 3 | RS422_Y |
| 4 | RS422_Z |
| 5 | RS422_B |
| 6 | RS422_A |

<!-- fig doc_id=rms1-ss-en page=6 id=p6-f3 kind=wiring -->
[圖] EXT Encoder - RS422
Pin 1 2 3 4 5 6
<!-- /fig -->

1 2 3 4 5 6

<!-- page 7 -->

#### EXT Encoder - RS485

| Pin | Function |
|---|---|
| 1 | 5V |
| 2 | RS485_A |
| 3 | RS485_B |
| 4 | 3V3 |
| 5 | GND |

1 2 3 4 5

#### Wiring Diagrams

<!-- fig doc_id=rms1-ss-en page=7 id=p7-f1 kind=wiring -->
[圖] Wiring Diagrams
RMS1
| Pin | Signal | Parts and ratings on the line |
|---|---|---|
| TP1 |  | 3.3VDC; MOT-OT NTC |
| TP2 |  | MOT-OT NTC |

MOTOR CONNECT
| Pin | Signal | Parts and ratings on the line |
|---|---|---|
| 2 | MB+ | EM BRAKE |
| 1 | MB- | EM BRAKE |
| U |  |  |
| V |  |  |
| W |  |  |
| ENC |  |  |

Motor

POWER IN
| Pin | Signal | Parts and ratings on the line |
|---|---|---|
| B+ |  | Fuse ~ 20A; 24/48V |
| B- |  |  |
| B+ |  |  |
| B- |  |  |

DC Supply

EtherCAT
EtherCAT IN
| Pin | Signal | Parts and ratings on the line |
|---|---|---|
| 4 | TX_P |  |
| 3 | TX_N |  |
| 2 | RX_P |  |
| 1 | RX_N |  |

EtherCAT OUT
| Pin | Signal | Parts and ratings on the line |
|---|---|---|
| 4 | TX_P |  |
| 3 | TX_N |  |
| 2 | RX_P |  |
| 1 | RX_N |  |

UART
| Pin | Signal | Parts and ratings on the line |
|---|---|---|
| 3 | TX |  |
| 2 | RX |  |
| 1 | GND |  |

RX
TX
UART
GND

IO
J3
| Pin | Signal | Parts and ratings on the line |
|---|---|---|
| 8 | STO1 | 5 ~ 30VDC |
| 7 | STO2 |  |
| 1 | STO-OUT | +5VDC; 3K3; 0 to 5V |

0V
<!-- /fig -->

<!-- page 8 -->

### Encoder Magnet Arrangement

Magnetic Ring

<!-- fig doc_id=rms1-ss-en page=8 id=p8-f1 kind=other -->
[圖] Magnetic Ring
ID
OD
<!-- /fig -->

| Item | External Ring | Internal Ring |
|---|---|---|
| OD | 48 +/- 0.2 mm | 33 +/- 0.2 mm |
| ID | 35 +/- 0.2 mm | 20 +/- 0.2 mm |
| Thickness | 2 +/- 0.1 mm | 2 +/- 0.1 mm |
| Distance to RMS1 | 1.5 to 1.8 mm | 1.5 to 1.8 mm |
