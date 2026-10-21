| 規格(SPEC.)                 | 規格(SPEC.)   |
|---------------------------|-------------|
| 額定電壓(Rated Voltage) [VDC] | 48          |
| 無載轉速(No Load Speed) [A]   | 400 ±10%    |
| 額定轉速(Rated Speed) [RPM]   | 100 ± 10%   |
| 額定轉矩 (Rated Torque) [Nm]  | 6           |
| 額定電流 (Rated Current) [A]  | 2.5 ± 10%   |
| 瞬間最大轉矩 (Peak Torque) [Nm] | 18          |
| 瞬間最大電流 (Peak Current) [A] | 20          |
| 減速比 (Gear Ratio)          | 7.75        |
| 解析度(Encoder) [PPR]        | 5000        |

<!-- image -->

42.5±1

Ø73±0.2

28±0.8

3.5 +0 -0.3

Ø78.0

0.5

9XM3 EQS

DEEP 8MIN

3X(Ø3)

Ø43 +0 -0.1

3XØ4 +0.1 -0

Ø24±0.2

6XM4 EQS

DEEP 7MIN

Ø65

<!-- image -->

<!-- image -->

※ 本文件內容涉及機密資訊，僅供收件方內部 使用。未經本公司（創盟電子工業股份有限公 司）之書面同意，不得揭露、複製或用於其他 用途。

NOTES: 1.OPERATING TEMPERATURE:-20~+50°C

## 接頭形式依不同驅動器搭配不同型式為主

| UNLESS OTHERWISE SPECIFIED: DO NOT SCALE DRAWING | MATERIAL - FINISH - ROHS - CUSTOMER - CUSTOMER P/N - REF DWG - | PART NO. PJI78-T6R7N-DE-NB-CN-FS-A0 DWG NO. THIRD ANGLE PROJECTION UNIT mm SHEET 1/1 SCALE - SIZE A3 創盟電子工業股份有限公司 DEXMART TECHNOLOGY CORPORATION Joint Module |
|--------------------------------------------------|----------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------|

| DEFAULT TOLERANCE | DEFAULT TOLERANCE |
|-------------------|-------------------|
| 0~30              | ±0.20mm           |
| 30~120            | ±0.30mm           |
| 120~315           | ±0.50mm           |
| 315~1000          | ±0.80mm           |
| OVER 1000         | ±1.20mm           |

| 1.2              |                  | 2026/05/07       | YINGJE           |                  |                  |
|------------------|------------------|------------------|------------------|------------------|------------------|
| REV              | ECO NO.          | DATE             | DWN              | CHK              | APPD             |
| REVISION HISTORY | REVISION HISTORY | REVISION HISTORY | REVISION HISTORY | REVISION HISTORY | REVISION HISTORY |
| 1.2              | 修正料號             |                  |                  |                  |                  |

<!-- image -->

## OMS1 - Joint Motor Servo Drive

| Product Summary ................................................................................................................................................................... 1     |
|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Technical Data ........................................................................................................................................................................ 2 |
| Power Specifications ....................................................................................................................................................... 2            |
| Control Specifications ...................................................................................................................................................... 2           |
| Communication Specifications ........................................................................................................................................ 2                   |
| General Specifications ..................................................................................................................................................... 3            |
| Interface ........................................................................................................................................................................... 3   |

## Product Summary

48VDC 10A Small servo drive with dual encoder for joint motor.

NOTE: This is a preliminary specification. All specifications in this document are subjected to change without notifications to the related stakeholders.

<!-- image -->

<!-- image -->

## Technical Data

## Power Specifications

| Model                        | Model   | OMS1C-N010RE   |
|------------------------------|---------|----------------|
| Rated supply voltage         | VDC     | 24 ~ 48        |
| Overvoltage                  | VDC     | 63             |
| Undervoltage                 | VDC     | 18             |
| Maximum output current (rms) | A       | 20 for 10 sec  |
| Rated output current (rms)   | A       | 10             |

## Control Specifications

| Item                     | Specifications                                                                                                                                                                                     |
|--------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Supported motor feedback | Motor: 12+ bit Magnetic Encoder Reducer: 12+ bit Magnetic Encoder                                                                                                                                  |
| Supported motor type     | BLDC / Servo                                                                                                                                                                                       |
| Mode of operation        | Duty, Speed, Position, Torque limit                                                                                                                                                                |
| Digital input            | 2 pts: STO1、STO2 (5~30VDC) 1 pt: MOTOR-OT (NTC: R25=10K, R25/100~=4000)                                                                                                                            |
| Digital output           | 5 pts: ENC1-A、ENC1-B、ENC2-A、ENC2-B、STO-OUT 5V-single-ended                                                                                                                                         |
| Protect functions        | Over-current, overload, overvoltage, undervoltage, overheat, motor-feedback error, init-inhibit, motor stall, external-error, communication-error, parameter-error                                 |
| Operation data           | Speed (1 to 6,000 RPM, limited by encoder and motor speed) ACC/DEC time (0.10 sec to 10.00 sec for 3kRPM) Position (signed 32 bits max) Torque limit (20.0% ~ 200.0%) 1kHz (internal control loop) |

## Communication Specifications

| Item   | Specifications                                                                                   |
|--------|--------------------------------------------------------------------------------------------------|
| CANBUS | CANOpen, 1Mps CiA301 (Dexmart Multi-drive supported) / CiA402 device profile ID set by parameter |
| UART   | Modbus RTU、115200bps (for parameter setting) ID set by parameter                                 |

## OMS1 - Joint Motor Servo Drive

<!-- image -->

## General Specifications

| Item                     | Item                     | Specifications                                        |
|--------------------------|--------------------------|-------------------------------------------------------|
| Operating Environment    | Ambient temperature      | 0 to 40 degC                                          |
| Operating Environment    | Ambient humidity         | < 85% RH (non-condensing)                             |
| Operating Environment    | Altitude                 | < 1000 m (0.85 to 1.05 atm)                           |
| Storage Environment      | Ambient temperature      | -25 to 70 degC                                        |
| Storage Environment      | Ambient humidity         | < 85% RH (non-condensing)                             |
| Storage Environment      | Altitude                 | < 3000 m                                              |
| Power connectors         | Power connectors         | XT30                                                  |
| Motor Power connectors   | Motor Power connectors   | Wire solder through holes                             |
| MOTOR-OT connectors      | MOTOR-OT connectors      | Wire solder pad                                       |
| IO connectors            | IO connectors            | BM08B-GHS-TBT(LF)(SN)                                 |
| Communication connectors | Communication connectors | CANBUS: SM02B-GHS-TB(LF)(SN) UART: DF14A-3P-1.25H(52) |

Standard accessories include Power line 15cm*1 / CAN line 15cm*1

## Interface

## Power - J1

Connector : XT30UD-F / XT30UPB-F

<!-- image -->

<!-- image -->

B+

GND

## IO - J2

Connector : GHR-08V-S

Terminal : SSHL-002T-P0.2

|   Pin | Function   |
|-------|------------|
|     1 | ENC1-A-OUT |
|     2 | ENC1-B-OUT |
|     3 | ENC2-A-OUT |
|     4 | ENC2-B-OUT |
|     5 | GND        |
|     6 | STO1-IN    |
|     7 | STO2-IN    |
|     8 | STO-OUT    |

<!-- image -->

## OMS1 - Joint Motor Servo Drive

<!-- image -->

## UART - J3

Connector : DF14-3S-1.25C(10)

Terminal : DF14-2628SCF

| Pin | Function                  |
|-----|---------------------------|
| 1   | GND                       |
| 2   | RXD (connect to host TXD) |
| 3   | TXD (connect to host RXD) |

## CANBUS - J4

Connector : GHR-02V-S

Terminal : SSHL-002T-P0.2

| Pin | Function |
|-----|----------|
| 1   | CANH     |
| 2   | CANL     |

## SW1

SW1-1 ON =With internal CANBUS Terminal Resistor 120R

SW1-1 OFF = Without internal CANBUS Terminal Resistor

SW1-2 = Reserved

<!-- image -->

## OMS1 - Joint Motor Servo Drive

<!-- image -->

<!-- image -->
