<!-- page 1 -->
OMS2 - Joint Motor Servo Drive

內容

## Product Summary

48VDC 15A/30A Small servo drive with dual encoder for joint motor.

NOTE: This is a preliminary specification. All specifications in this document are subjected to change without notifications to the related stakeholders.

<!-- fig doc_id=oms2-ss page=1 id=p1-f1 kind=other -->
[圖] Product Summary
<!-- /fig -->

<!-- page 2 -->
## Technical Data

### Power Specifications

| Model | Model | OMS2C-N015RE<br>OMS2E-N015RE | OMS2C-N030RE<br>OMS2E-N030RE |
|---|---|---|---|
| Rated supply voltage | VDC | 24 ~ 48 | 24 ~ 48 |
| Overvoltage | VDC | 63 | 63 |
| Undervoltage | VDC | 18 | 18 |
| Maximum output current (rms) | A | 45 for 10 sec | 60 for 5 sec |
| Rated output current (rms) | A | 15 | 30A (with extra cooling) |

### Control Specifications

| Item | Specifications |
|---|---|
| Supported motor feedback | Motor: 12+ bit Magnetic Encoder<br>Reducer: 12+ bit Magnetic Encoder |
| Supported motor type | BLDC / Servo |
| Mode of operation | Duty, Speed, Position, Torque limit |
| Digital input | 2 pts: STO1、STO2 (5~30VDC)<br>1 pt: MOTOR-OT (NTC: R25=10K, R25/100~=4000)[手冊不一致：MOTOR-OT vs MOT-OT NTC] |
| Digital output | 5 pts: ENC1-A、ENC1-B、ENC2-A、ENC2-B、STO-OUT<br>5V-single-ended |
| Protect functions | Over-current, overload, overvoltage, undervoltage, overheat, motor-feedback error, init-inhibit, motor stall, external-error, communication-error, parameter-error |
| Operation data | Speed (1 to 6,000 RPM, limited by encoder and motor speed)<br>ACC/DEC time (0.10 sec to 10.00 sec for 3kRPM)<br>Position (signed 32 bits max)<br>Torque limit (20.0% ~ 200.0%)<br>1kHz (internal control loop) |

### Communication Specifications

| Item | Specifications |
|---|---|
| CANBUS<br>(CANBUS model only) | CANOpen, 1Mp[手冊疑似錯誤：PDF 印「CANOpen, 1Mp」，單位疑似不完整]<br>CiA301 (Dexmart Multi-drive supported) / CiA402 device profile<br>ID set by parameter |
| EtherCAT<br>(EtherCAT model only) | EtherCAT: CiA402<br>CSP, PP, PV, CST, PT, HM |
| UART | Modbus RTU、115200bps (for parameter setting) |

<!-- page 3 -->
| Item | Specifications |
|---|---|
| CANBUS<br>(CANBUS model only) | ID set by parameter |

### General Specifications

| Item | Item | Specifications |
|---|---|---|
| Operating Environment | Ambient temperature | 0 to 40 degC |
| Operating Environment | Ambient humidity | < 85% RH (non-condensing) |
| Operating Environment | Altitude | < 1000 m (0.85 to 1.05 atm) |
| Storage Environment | Ambient temperature | -25 to 70 degC |
| Storage Environment | Ambient humidity | < 85% RH (non-condensing) |
| Storage Environment | Altitude | < 3000 m |
| Dimension | Dimension | < (75) * (62) * (18) |
| Power connectors | Power connectors | XT30 |
| Motor Power connectors | Motor Power connectors | Wire solder through holes |
| MOTOR-OT connectors | MOTOR-OT connectors | Wire solder pad |
| IO connectors | IO connectors | BM08B-GHS-TBT(LF)(SN) |
| Communication connectors | Communication connectors | CANBUS: SM02B-GHS-TB(LF)(SN)<br>UART: DF14A-3P-1.25H(52) |

<!-- page 4 -->
### Dimension (mm)

<!-- fig doc_id=oms2-ss page=4 id=p4-f1 kind=dimension -->
[圖] Dimension (mm)
| Dimension | Value |
|---|---|
| [判讀] overall depth | 60.98 |
| [判讀] plate thickness | 1.60 |
| [判讀] overall width | 75.00 |
| [判讀] overall height | 15.63 |
| [判讀] hole diameter | Ø2.25 |
|  | 23.25 |
|  | 21.25 |
|  | 28.00 |
| [判讀] mounting hole pitch | 42.50 |
| [判讀] mounting hole pitch | 46.24 |
|  | 21.23 |
|  | 21.98 |
|  | 23.25 |
| [判讀] mounting hole pitch | 44.81 |
| [判讀] mounting hole pitch | 54.76 |
J3: IO Port
J4: UART Port
J1: Power Port
EtherCAT OUT
EtherCAT IN
J5/J6: CANBUS Port
SW1: CAN Terminal R Setting
J2: Power Port
U
V
W
<!-- /fig -->

<!-- page 5 -->
### Interface

#### Power - J1 / J2

B+ GND

#### IO - J3

| Pin | Function |
|---|---|
| 1 | ENC1-A-OUT |
| 2 | ENC1-B-OUT |
| 3 | ENC2-A-OUT |
| 4 | ENC2-B-OUT |
| 5 | GND |
| 6 | STO1-IN |
| 7 | STO2-IN |
| 8 | STO-OUT |

8 7 6 5 4 3 2 1

#### UART - J4

| Pin | Function |
|---|---|
| 1 | GND |
| 2 | RXD (connect to host TXD) |
| 3 | TXD (connect to host RXD) |

1 2 3

#### CANBUS - J5 / J6

| Pin | Function |
|---|---|
| 1 | CANH |
| 2 | CANL |

2 1

<!-- fig doc_id=oms2-ss page=5 id=p5-f1 kind=wiring -->
[圖] Interface
Pin 8 7 6 5 4 3 2 1
UART - J4 Pin 1 2 3
CANBUS - J5 / J6 Pin 2 1
<!-- /fig -->

#### SW1

SW1-1 ON =With internal CANBUS Terminal Resistor 120R
SW1-1 OFF = Without internal CANBUS Terminal Resistor
SW1-2 = Reserved

<!-- fig doc_id=oms2-ss page=5 id=p5-f2 kind=other -->
[圖] SW1
2
ON
1
<!-- /fig -->

<!-- page 6 -->
#### EtherCAT IN / OUT

| Pin | Function |
|---|---|
| 1 | Res |
| 2 | Res |
| 3 | Res |
| 4 | EtherCAT-RX_N |
| 5 | EtherCAT-RX_P |
| 6 | EtherCAT-TX_N |
| 7 | EtherCAT-TX_P |
| 8 | FE |

8 7 6 5 4 3 2 1

<!-- fig doc_id=oms2-ss page=6 id=p6-f1 kind=wiring -->
[圖] EtherCAT IN / OUT
Pin 8 7 6 5 4 3 2 1
<!-- /fig -->

#### Wiring Diagrams

<!-- fig doc_id=oms2-ss page=6 id=p6-f2 kind=wiring -->
[圖] Wiring Diagrams
| Block | Terminal | Signal | Parts and ratings on this line |
|---|---|---|---|
| MOTOR CONNECT | TP1 | MB+ | EM BRAKE |
|  | TP2 | MB- | EM BRAKE |
|  | TP3 |  | 3.3VDC ; MOT-OT NTC[手冊不一致：MOTOR-OT vs MOT-OT NTC] |
|  | TP4 |  | MOT-OT NTC |
|  | U |  | Motor |
|  | V |  | Motor |
|  | W |  | Motor |
|  | ENC |  |  |
| POWER IN J1 | B+ |  | 24/48V ; Fuse ~ 20A |
|  | B- |  |  |
| POWER IN J2 | B+ |  |  |
|  | B- |  |  |
| EtherCAT J3 | 7 | TX_P | EtherCAT IN |
|  | 6 | TX_N | EtherCAT IN |
|  | 5 | RX_P | EtherCAT IN |
|  | 4 | RX_N | EtherCAT IN |
| EtherCAT J4 | 7 | TX_P | EtherCAT OUT |
|  | 6 | TX_N | EtherCAT OUT |
|  | 5 | RX_P | EtherCAT OUT |
|  | 4 | RX_N | EtherCAT OUT |
| IO J5 | 1 | CANH | CANBUS |
|  | 2 | CANL | CANBUS |
| IO J6 | 2 | CANL | CANBUS |
|  | 1 | CANH | CANBUS |
| UART J4 | 3 | TX | UART |
|  | 2 | RX | UART |
|  | 1 | GND | UART |
| IO J3 | 1 | ENC1-A-OUT | +5VDC ; 0V |
|  | 2 | ENC1-B-OUT |  |
|  | 3 | ENC2-A-OUT |  |
|  | 4 | ENC2-B-OUT |  |
|  | 5 | GND |  |
| IO J3 | 6 | STO1 |  |
|  | 7 | STO2 |  |
|  | 8 | STO-OUT | +5VDC ; 3K3 ; 0 to 5V |
OMS2
DC
Supply
RX
TX
GND
0 to 5V
single-ended
0V
5 ~ 30VDC
Add a 120R terminal resistor at the end device.
Set SW1-1 to ON for internal 120R terminal resistor
<!-- /fig -->

<!-- page 7 -->
### Encoder Magnet Arrangement Requirement

<!-- fig doc_id=oms2-ss page=7 id=p7-f1 kind=other -->
[圖] Encoder Magnet Arrangement Requirement
Off-axis misalignment
Dummy Gear
N
S
Air Gap
IC
PCB
<!-- /fig -->

| Item | Specifications |
|---|---|
| Magnet Diameter | ~phi 10 mm |
| Air Gap | 2.5 ~ 3.0mm |
| Off Axis Misalignment | Max 0.3mm |
| Magnetic flux density | 50 ~ 1000 mT |
| Magnet Thickness | ~ 2.5 mm |
| Encoder Dummy Gear | Diameter: 15 ~ 25 mm (depends on gear ratio)<br>Thickness: 2 ~ 5 mm (depends on mechanical limitation) |
