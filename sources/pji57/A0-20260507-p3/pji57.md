| 模組規格(Module SPEC.)                | 模組規格(Module SPEC.)   |
|-----------------------------------|----------------------|
| 額定電壓 (Rated Voltage)[V]           | 48                   |
| 無載轉速 (Noload Output Speed) [RPM]  | 300±10%              |
| 額定輸出轉速 (Rated Output Speed) [RPM] | 100±10%              |
| 額定轉矩 (Rated Torque) [N.m]         | 5                    |
| 額定電流 (Rated Current) [A]          | 4.7±10%              |
| 瞬間最大轉矩 (Peak Torque) [Nm]         | 14                   |
| 瞬間最大電流(Peak Current) [A]          | 15.5                 |
| 轉矩常數(Torque Constant)[Nm/A]       | 1.48±10%             |
| 減速比(Gear Ratio)                   | 10                   |

<!-- image -->

(30°) TYP.

6X M3

EQS

58.45±1.00

2XØ3.00 +0.04 +0.02 ↧5

Ø50.00±0.10

(1.00)

(15°) TYP.

(35.00)

Ø57.00

Ø27.00±0.10

6XM3x5

BLIND HOLE

(60°) TYP.

UNLESS OTHERWISE SPECIFIED:

DO NOT SCALE DRAWING

| DEFAULT TOLERANCE | DEFAULT TOLERANCE |
|-------------------|-------------------|
| 0~30              | ±0.20mm           |
| 30~120            | ±0.30mm           |
| 120~315           | ±0.50mm           |
| 315~1000          | ±0.80mm           |
| OVER 1000         | ±1.20mm           |

MATERIAL

-

FINISH

-

ROHS

-

CUSTOMER

-

CUSTOMER P/N

-

REF DWG

-

THIRD ANGLE

PROJECTION

UNIT

mm

SHEET 1/1

SCALE -

SIZE A3

ART

DEX

M

創盟電子工業股份有限公司

DEXMART TECHNOLOGY CORPORATION

Joint Module

PART NO. PJI57-T5R10N-DE-NB-EC-A0

- ※ 本文件內容涉及機密資訊，僅供收件方內部 使用。未經本公司（創盟電子工業股份有限公 司）之書面同意，不得揭露、複製或用於其他
- 用途。

| 1.0              |                  | 2026/05/06       | YINGJE           |                  |                  |
|------------------|------------------|------------------|------------------|------------------|------------------|
| REV              | ECO NO.          | DATE             | DWN              | CHK              | APPD             |
| REVISION HISTORY | REVISION HISTORY | REVISION HISTORY | REVISION HISTORY | REVISION HISTORY | REVISION HISTORY |

DWG NO.

<!-- image -->

<!-- image -->

## 內容

| Product Summary ................................................................................................................................................................... 1     |
|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Technical Data ........................................................................................................................................................................ 2 |
| Power Specifications ....................................................................................................................................................... 2            |
| Control Specifications ...................................................................................................................................................... 2           |
| Communication Specifications ........................................................................................................................................ 2                   |
| General Specifications ..................................................................................................................................................... 3            |
| Interface ........................................................................................................................................................................... 3   |

## Product Summary

48VDC 6A / Small servo drive with dual encoder for joint motor.

NOTE: This is a preliminary specification. All specifications in this document are subjected to change without notifications to the related stakeholders.

<!-- image -->

## OMJ1 - Joint Motor Servo Drive

<!-- image -->

## Technical Data

## Power Specifications

| Model                        | Model   | OMJ1E-N006RE   |
|------------------------------|---------|----------------|
| Rated supply voltage         | VDC     | 24 ~ 48        |
| Overvoltage                  | VDC     | 63             |
| Undervoltage                 | VDC     | 18             |
| Maximum output current (rms) | A       | 18A for 10sec+ |
| Rated output current (rms)   | A       | 6A             |

## Control Specifications

| Item                     | Specifications                                                                                                                                                                                     |
|--------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Supported motor feedback | Motor: 12+ bit Magnetic Encoder Reducer: 12+ bit Magnetic Encoder                                                                                                                                  |
| Supported motor type     | BLDC / Servo                                                                                                                                                                                       |
| Mode of operation        | Duty, Speed, Position, Torque limit, Joint mode                                                                                                                                                    |
| Digital input            | 2 pts:5V-single-ended 1 pt: MOTOR-OT (NTC: R25=10K, R25/100~=4000)                                                                                                                             |
| Digital output           | 1 pts: 5V-single-ended                                                                                                                                                                             |
| Protect functions        | Over-current, overload, overvoltage, undervoltage, overheat, motor-feedback error, init-inhibit, motor stall, external-error, communication-error, parameter-error                                 |
| Operation data           | Speed (1 to 6,000 RPM, limited by encoder and motor speed) ACC/DEC time (0.10 sec to 10.00 sec for 3kRPM) Position (signed 32 bits max) Torque limit (20.0% ~ 300.0%) 1kHz (internal control loop) |

## Communication Specifications

| Item                           | Specifications                                                     |
|--------------------------------|--------------------------------------------------------------------|
| EtherCAT (EtherCAT model only) | EtherCAT: CiA402 CSP, PP, PV, CST, PT, HM                          |
| UART                           | Modbus RTU、115200bps (for parameter setting) ID set by parameter |

## OMJ1 - Joint Motor Servo Drive

<!-- image -->

## OMJ1 - Joint Motor Servo Drive

## General Specifications

| Item                     | Item                     | Specifications                                      |
|--------------------------|--------------------------|-----------------------------------------------------|
| Operating Environment    | Ambient temperature      | 0 to 40 degC                                        |
| Operating Environment    | Ambient humidity         | < 85% RH (non-condensing)                           |
| Operating Environment    | Altitude                 | < 1000 m (0.85 to 1.05 atm)                         |
| Storage Environment      | Ambient temperature      | -25 to 70 degC                                      |
| Storage Environment      | Ambient humidity         | < 85% RH (non-condensing)                           |
| Storage Environment      | Altitude                 | < 3000 m                                            |
| Power connectors         | Power connectors         | XT30                                                |
| Motor Power connectors   | Motor Power connectors   | Wire solder through holes                           |
| MOTOR-OT connectors      | MOTOR-OT connectors      | Wire solder pad                                     |
| MBRAKE connecotor        | MBRAKE connecotor        | BM02B-GHS-TBT(LF)(SN)                               |
| IO connectors            | IO connectors            | BM09B-GHS-TBT(LF)(SN)                               |
| Communication connectors | Communication connectors | EtherCAT: BM08B-GHS-TBT(LF)(SN) UART: BM03B-SRSS-TB |

Standard accessories include Power line 15cm*1 / ETH line 15cm*2

## Interface

## Power

<!-- image -->

B+

<!-- image -->

GND

## IO

|   IO Pin | Function   |
|----------|------------|
|        1 | Y0 (DOUT)  |
|        2 | GND        |
|        3 | GND        |
|        4 | Reserved   |
|        5 | 5V         |
|        6 | 5V         |
|        7 | GND        |
|        8 | X1         |
|        9 | X0         |

## UART

| Pin | Function                  |
|-----|---------------------------|
| 1   | GND                       |
| 2   | RXD (connect to host TXD) |
| 3   | TXD (connect to host RXD) |

<!-- image -->

<!-- image -->

## MBRAKE

## OMJ1 - Joint Motor Servo Drive

<!-- image -->

|   Pin | Function   |
|-------|------------|
|     1 | B+         |
|     2 | B-         |

<!-- image -->

## EtherCAT IN / OUT

## OMJ1 - Joint Motor Servo Drive

|   Pin | Function      |
|-------|---------------|
|     1 | Res           |
|     2 | VBAT+         |
|     3 | GND           |
|     4 | EtherCAT-RX_N |
|     5 | EtherCAT-RX_P |
|     6 | EtherCAT-TX_N |
|     7 | EtherCAT-TX_P |
|     8 | FE            |

<!-- image -->

## Wiring Diagrams

<!-- image -->

OMJ1

3.3VDC

MOTOR CONNECT

J3

1 MB+

2 MB-

EM BRAKE

MOT-OT

NTC

TP1

TP2

U

V

W

Motor

ENC

POWER IN

24/48V

Fuse

~ 20A

DC Supply

J1

B+

B-

J2

B+

B-

IO

J5

3 TX RX

2 RX TX UART

1 GND GND

+5VDC

3K3

J6

1 Y0 0 to 5V

2 GND

3

4 Reserved

5

6

7 GND

8 X1

9 X0

0V

+5VDC

EtherCAT

J6

EtherCAT IN

7 TX_P

6 TX_N

5 RX_P

4 RX_N

J7

EtherCAT OUT

7 TX_P

6 TX_N

5 RX_P

4 RX_N
