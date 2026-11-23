<!-- page 1 -->
OMJ1 - Joint Motor Servo Drive

## Product Summary

48VDC 6A / Small servo drive with dual encoder for joint motor.

NOTE: This is a preliminary specification. All specifications in this document are subjected to change without notifications to the related stakeholders.

<!-- fig doc_id=omj1e-ss page=1 id=p1-f1 kind=other -->
[圖] Product Summary
<!-- /fig -->

<!-- page 2 -->
## Technical Data

### Power Specifications

| Model | Model | OMJ1E-N006RE |
|---|---|---|
| Rated supply voltage | VDC | 24 ~ 48 |
| Overvoltage | VDC | 63 |
| Undervoltage | VDC | 18 |
| Maximum output current (rms) | A | 18A for 5sec+ |
| Rated output current (rms) | A | 6A |

### Control Specifications

| Item | Specifications |
|---|---|
| Supported motor feedback | Motor: 12+ bit Magnetic Encoder<br>Reducer: 12+ bit Magnetic Encoder |
| Supported motor type | BLDC / Servo |
| Mode of operation | Duty, Speed, Position, Torque limit, Joint mode |
| Digital input | 2 pts:5V-single-ended<br>1 pt: MOTOR-OT (NTC: R25=10K, R25/100~=4000) |
| Digital output | 1 pts: 5V-single-ended |
| Protect functions | Over-current, overload, overvoltage, undervoltage, overheat, motor-feedback error, init-inhibit, motor stall, external-error, communication-error, parameter-error |
| Operation data | Speed (1 to 6,000 RPM, limited by encoder and motor speed)<br>ACC/DEC time (0.10 sec to 10.00 sec for 3kRPM)<br>Position (signed 32 bits max)<br>Torque limit (20.0% ~ 200.0%)<br>1kHz (internal control loop) |

### Communication Specifications

| Item | Specifications |
|---|---|
| EtherCAT<br>(EtherCAT model only) | EtherCAT: CiA402<br>CSP, PP, PV, CST, PT, HM |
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
| Dimension | Dimension | OD=50mm, T=20mm |
| Power connectors | Power connectors | XT30 |
| Motor Power connectors | Motor Power connectors | Wire solder through holes |
| MOTOR-OT connectors | MOTOR-OT connectors | Wire solder pad |
| MBRAKE connecotor | MBRAKE connecotor | BM02B-GHS-TBT(LF)(SN) |
| IO connectors | IO connectors | BM09B-GHS-TBT(LF)(SN) |
| Communication connectors | Communication connectors | EtherCAT: BM08B-GHS-TBT(LF)(SN)<br>UART: BM03B-SRSS-TB |

<!-- page 4 -->
### Dimension (mm)

<!-- fig doc_id=omj1e-ss page=4 id=p4-f1 kind=dimension -->
[圖] Dimension (mm)
| Dimension | Value |
|---|---|
|  | 50 |
|  | ~20 |
|  | 84.12° |
|  | 22.1 |
|  | 22.5 |
|  | 22.5 |
|  | 132.04° |
|  | 14.3 |
|  | 68° |
|  | 95° |
|  | 27° |
|  | 122° |

MBRAKE Port
Power Port
IO Port
UART Port
EtherCAT Port
W
V
U
<!-- /fig -->

<!-- page 5 -->
### Interface

#### Power

B+ GND

#### IO

| Pin | Function |
|---|---|
| 1 | Y0 (DOUT) |
| 2 | GND |
| 3 | GND |
| 4 | Reserved |
| 5 | 5V |
| 6 | 5V |
| 7 | GND |
| 8 | X1 |
| 9 | X0 |

1 2 3 4 5 6 7 8 9

#### UART

| Pin | Function |
|---|---|
| 1 | GND |
| 2 | RXD (connect to host TXD) |
| 3 | TXD (connect to host RXD) |

3 2 1

<!-- fig doc_id=omj1e-ss page=5 id=p5-f1 kind=wiring -->
[圖] IO
| Pin | Function |
|---|---|
| 1 | Y0 (DOUT) |
| 2 | GND |
| 3 | GND |
| 4 | Reserved |
| 5 | 5V |
| 6 | 5V |
| 7 | GND |
| 8 | X1 |
| 9 | X0 |

UART
| Pin | Function |
|---|---|
| 1 | GND |
| 2 | RXD (connect to host TXD) |
| 3 | TXD (connect to host RXD) |
<!-- /fig -->

<!-- page 6 -->
#### MBRAKE

| Pin | Function |
|---|---|
| 1 | B+ |
| 2 | B- |

2 1

<!-- fig doc_id=omj1e-ss page=6 id=p6-f1 kind=wiring -->
[圖] MBRAKE
<!-- /fig -->

<!-- page 7 -->
#### EtherCAT IN / OUT

| Pin | Function |
|---|---|
| 1 | Res |
| 2 | VBAT+ |
| 3 | GND |
| 4 | EtherCAT-RX_N |
| 5 | EtherCAT-RX_P |
| 6 | EtherCAT-TX_N |
| 7 | EtherCAT-TX_P |
| 8 | FE |

8 7 6 5 4 3 2 1

<!-- fig doc_id=omj1e-ss page=7 id=p7-f1 kind=wiring -->
[圖] EtherCAT IN / OUT
| Pin | Function |
|---|---|
| 1 | Res |
| 2 | VBAT+ |
| 3 | GND |
| 4 | EtherCAT-RX_N |
| 5 | EtherCAT-RX_P |
| 6 | EtherCAT-TX_N |
| 7 | EtherCAT-TX_P |
| 8 | FE |

8 7 6 5 4 3 2 1
<!-- /fig -->

### Wiring Diagrams

<!-- fig doc_id=omj1e-ss page=7 id=p7-f2 kind=wiring -->
[圖] Wiring Diagrams
OMJ1

MOTOR CONNECT (a blank Connector cell means the same connector as the row above)
| Connector | Pin | Signal | Connected to |
|---|---|---|---|
| J3 | 1 | MB+ | EM BRAKE |
|  | 2 | MB- | EM BRAKE |
| TP1 | | | MOT-OT NTC (the NTC sits between the two TP pins); inside the drive it goes through a resistor to 3.3VDC |
| TP2 | | | MOT-OT NTC; inside the drive it goes to ground |
| U | | | Motor |
| V | | | Motor |
| W | | | Motor |
| ENC | | | Motor |

POWER IN
| Connector | Pin | Connected to |
|---|---|---|
| J1 | B+ | 24/48V DC Supply + through a switch and Fuse ~ 20A |
|  | B- | DC Supply - |
| J2 | B+ | same node as the B+ pin above (the two power connectors are in parallel) |
|  | B- | same node as the B- pin above |

IO
| Connector | Pin | Signal | Connected to |
|---|---|---|---|
| J5 | 3 | TX | UART RX |
|  | 2 | RX | UART TX |
|  | 1 | GND | UART GND |
| J6[手冊不一致：IO 連接器與 EtherCAT IN 連接器在接線圖中都標為 J6] | 1 | Y0 | output 0 to 5V; inside the drive: pull-up resistor 3K3 to +5VDC, transistor to 0V |
|  | 2 | GND | external ground, joined with the next pin |
|  | 3 | | joined with the GND pin above |
|  | 4 | Reserved | |
|  | 5 | | +5VDC (inside the drive), joined with the next pin |
|  | 6 | | joined with the pin above |
|  | 7 | GND | external ground |
|  | 8 | X1 | switch to common ground |
|  | 9 | X0 | switch to common ground |

EtherCAT
| Connector | Pin | Signal | Connected to |
|---|---|---|---|
| J6[手冊不一致：IO 連接器與 EtherCAT IN 連接器在接線圖中都標為 J6] | 7 | TX_P | EtherCAT IN |
|  | 6 | TX_N | EtherCAT IN |
|  | 5 | RX_P | EtherCAT IN |
|  | 4 | RX_N | EtherCAT IN |
| J7 | 7 | TX_P | EtherCAT OUT |
|  | 6 | TX_N | EtherCAT OUT |
|  | 5 | RX_P | EtherCAT OUT |
|  | 4 | RX_N | EtherCAT OUT |
<!-- /fig -->

<!-- page 8 -->
### Encoder Magnet Arrangement Requirement

<!-- fig doc_id=omj1e-ss page=8 id=p8-f1 kind=other -->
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
| Air Gap | 1~2 mm |
| Off Axis Misalignment | Max 0.3mm |
| Magnetic flux density | 50 ~ 1000 mT |
| Magnet Thickness | ~ 2.5 mm |
| Encoder Dummy Gear | Diameter: 15 ~ 25 mm (depends on gear ratio)<br>Thickness: 2 ~ 5 mm (depends on mechanical limitation) |

<!-- page 9 -->
## Rev History:

| Rev | Date | Note |
|---|---|---|
| V1 | 2026-0412 | Preliminary draft |
| V1.1 | 2026-0414 | Revise wiring diagram |
