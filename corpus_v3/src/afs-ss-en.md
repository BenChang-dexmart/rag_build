<!-- page 1 -->

創盟電子工業股份有限公司
DEXMART Technology Corporation
SS-01-S0340
AFS Series BLDC Motor Drive Specifications
Model: AFS

## Description

AFS Series is a 3-phase brushless DC (BLDC) motor drive for AC power source with Torque Limit function. It can be controlled by analog signal or serial communication (RS485 model only). The drive include the following protect function: Overload, Under-Voltage, Over-Voltage (from motor regenerative power), feedback error detection… AFS Series can drive high efficiency BL Series BLDC motor with 200 ~ 500W output, 100 ~4000 RPM rotating speed.

## Features

- Smooth speed and torque output
- Programmable I/O Function and Operation Parameter
- Programmable Protect Functions (Overload, Under-Voltage, Over-Voltage, feedback error detection…)
- Torque Limit Function
- RS485 Communication Function (specific model only).
- 4 Quadrant Control Function (specific model only).

### MODES OF OPERATION

- Speed Control Mode
- Duty Control Mode
- Position Control Mode (encoder model only)

### COMMAND SOURCE

- Internal Potentiometer (SPD VR)
- External Analog (0 ~ 5 or 0 ~ 10 VDC)
- External Potentiometer
- Digital Indexing
- Pulse/PWM Input
- RS485 (RS485 model only)

### I/O (Programmable Function)

- 5 Digital Inputs (X1 ~ X5)
- 1 High Speed Digital Input (XH1 for pulse/PWM input)
- 2 Digital Outputs (Y1 ~ Y2)
- 1 High Speed Digital Output (YH1 for speed pulse output)
- 2 Analog Input (A1, A2)
- 3 Internal Potentiometer (SPD, ACC, DEC)

## Application

- General industry and automation
- Torque limit required applications.

## Product Number Code

| | | | | |
|---|---|---|---|---|
| ① | Series | AFSDR: AFS with RS485 Communication | AFSDR: AFS with RS485 Communication | |
| ② | Power Supply Voltage | U: 100 ~ 240 VAC Single/Three Phrase | U: 100 ~ 240 VAC Single/Three Phrase | |
| ③ | Rated Power | 400 : 400W | 500 : 500W | 1K0: 1000W |
| ④ | Feature | R : Regular | | |
| ⑤ | Q: Standard(Only 1 analog input)<br>T: Torque Limit Control Model (by external voltage/potentiometer)<br>A: Simplified Model (No Regenerative Discharge and lesser I/O)<br>AE: Encoder Model | Q: Standard(Only 1 analog input)<br>T: Torque Limit Control Model (by external voltage/potentiometer)<br>A: Simplified Model (No Regenerative Discharge and lesser I/O)<br>AE: Encoder Model | Q: Standard(Only 1 analog input)<br>T: Torque Limit Control Model (by external voltage/potentiometer)<br>A: Simplified Model (No Regenerative Discharge and lesser I/O)<br>AE: Encoder Model | Q: Standard(Only 1 analog input)<br>T: Torque Limit Control Model (by external voltage/potentiometer)<br>A: Simplified Model (No Regenerative Discharge and lesser I/O)<br>AE: Encoder Model |

## Product List

| Model | Rated Voltage | Rated Power | Max. Output Current | Continuous Output Current | Digital Input | Pulse Input | Digital Output | Analog Input | RS-485 Comm. | Regenerative Brake | Position Control |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AFSDR-U400RQ | Single/Three Phrase 100 ~ 240 VAC | 400 W | 7.2 A | 3.6 A | 5 | 1 | 3 | 1 | O | O | X |
| AFSDR-U400RT* | Single/Three Phrase 100 ~ 240 VAC | 400 W | 7.2 A | 3.6 A | 5 | 1 | 3 | 2 | O | O | X |
| AFSDR-U500RA | Single/Three Phrase 100 ~ 240 VAC | 500 W | 9.6 A | 4.5 A | 5 | 1 | 3 | 1 | O | O | X |
| AFSDR-U1K0RQ | Single/Three Phrase 100 ~ 240 VAC | 1000W* | 17.6 A | 8.8 A | 5 | 1 | 3 | 1 | O | O | X |
| AFSDR-U1K0RT* | Single/Three Phrase 100 ~ 240 VAC | 1000W* | 17.6 A | 8.8 A | 5 | 1 | 3 | 2 | O | O | X |
| AFSDR-U1K0RAE* [手冊不一致：p15 Revision History prints AFSD-U400RQ, AFSD-U500RA and AFSD-U1K0RAE] | Single/Three Phrase 100 ~ 240 VAC | 1000W* | 17.6 A | 8.8 A | 5 | 1 | 3 | 1 | O | O | O |

*This model requires an MOQ.

## Product Version

Some Function is Updated in new Version as Following:

| Ver. | Mark | New Function |
|---|---|---|
| C.00 | C.00 | RS485 Modbus exception response now supports standard message format. |

<!-- page 2 -->

| Ver. | Mark | New Function |
|---|---|---|
|  |  | FREE Input can release MBRAKE-OUT output when in alarm status. |
| D.00 | D.00 | Motor overheat protect function can be disabled. |
| E.00 | E.00 | Connector position changed, LED position changed, and Earth/grounding configuration modified.<br>Control optimized. |
| F.00 | F.00 | LED position adjusted.<br>Wiring clearance improved to meet the basic requirements of CE 61800-5-1.<br>CN4 motor feedback signals reserved for encoder functionality.<br>Parameter 01-06: Motor over-temperature sensor type; factory default value adjusted to 2 (protection disabled).<br>RS485 physical layer fixed and support for fixed ID (255).<br>Removed function: Clearing AL level upon communication timeout. |
| F.01 | F.01 | Control IC upgraded (this version only), with no functional changes. |
| F.02 | F.02 | Minor adjustments to the LED circuitry and optimization of the driver circuitry. |

## Power Specifications

| Item / Model | Item / Model | Item / Model | AFSDR-U400R□ | AFSDR-U500RA | AFSDR-U1K0R□□ |
|---|---|---|---|---|---|
| Rated Output Power | Rated Output Power | W | 400 (220VAC)<br>200 (110VAC) | 500 (220VAC)<br>250 (110VAC) | 1000 (3 Phase 220VAC)<br>350 (1 Phase 110VAC) |
| Power Source | Rated Voltage Supply | VAC | 單/三相 100 ~ 240 | 單/三相 100 ~ 240 | 單/三相 100 ~ 240 |
| Power Source | Permissible Voltage Range | % | -15 ~ +10 | -15 ~ +10 | -15 ~ +10 |
| Power Source | Supply Frequency | Hz | 50 / 60 | 50 / 60 | 50 / 60 |
| Power Source | Permissible Frequency Range | % | ±5 | ±5 | ±5 |
| Power Source | DC BUS Over Voltage Limit *1 | VDC | 390 | 390 | 390 |
| Power Source | DC BUS Under Voltage Limit *1 | VDC | 115 | 115 | 115 |
| Rated Continuous Input Current | Rated Continuous Input Current | A | 3.5 (1/3 Phase 220VAC)<br>5.5 (1 Phase 110/220VAC) | 4.3 (1/3 Phase 220VAC)<br>6.9 (1 Phase 110/220VAC) | 9.2 (1/3 Phase 220VAC)<br>14.7 (1 Phase 110/220VAC) |
| Peak Output Current *2 | Peak Output Current *2 | A | 7.2 | 9.6 | 17.6 |
| Rated Continuous Output Current (rms) | Rated Continuous Output Current (rms) | A | 3.6 | 4.5 | 8.8 |
| Low Voltage Supply Output(Control Power)*3 | Low Voltage Supply Output(Control Power)*3 | VDC | +5VDC 僅供 I/O 使用. | +5VDC 僅供 I/O 使用. | +5VDC 僅供 I/O 使用. |

*1. DC BUS over voltage and under voltage can be set between the limit range

*2. Hardware protection limit.

*3. Only for the drive I/O

NOTE The power specification is the for drive NOT including the motor.

## Control Specification

| Item / Model | AFSDR-U400R□、AFSDR-U1K0R□ | AFSDR-U500RA | AFSDR-U1K0RAE |
|---|---|---|---|
| Feedback Support | Hall | Hall | Incremental Encoder |
| Mode of Operation | Speed Control, Duty Control, Default: Speed Control Mode | Speed Control, Duty Control, Simple Position Control. Default: Speed Control Mode | Speed Control, Duty Control, Position Control. Default: Speed Control Mode |
| Digital Input (X1 ~ X5) | Photocoupler Input.<br>Internal Power Supply 5VDC (On Voltage ≦ 0.5VDC)<br>External Power Supply: 24VDC -15%~+20% 50mA min. Input Resistance 6.2kΩ<br>SINK/SOURCE Input: applied through external wiring | Photocoupler Input.<br>Internal Power Supply 5VDC (On Voltage ≦ 0.5VDC)<br>External Power Supply: 24VDC -15%~+20% 50mA min. Input Resistance 6.2kΩ<br>SINK/SOURCE Input: applied through external wiring | Photocoupler Input.<br>Internal Power Supply 5VDC (On Voltage ≦ 0.5VDC)<br>External Power Supply: 24VDC -15%~+20% 50mA min. Input Resistance 6.2kΩ<br>SINK/SOURCE Input: applied through external wiring |
| High Speed Digital Input*3 (X6/XH1) | Photocoupler Input 5VDC (On Voltage ≦ 0.5VDC)<br>External Power Supply: 24VDC -15~+20% 50mA min. (On Voltage ≦ 2VDC) Input Resistance 6.2kΩ<br>SINK only.<br>Pulse Input Frequency Control: 100 ~ 2kHz PWM Control: 100 ~ 500Hz, 1 ~ 99% duty | Photocoupler Input 5VDC (On Voltage ≦ 0.5VDC)<br>External Power Supply: 24VDC -15~+20% 50mA min. (On Voltage ≦ 2VDC) Input Resistance 6.2kΩ<br>SINK only.<br>Pulse Input Frequency Control: 100 ~ 2kHz PWM Control: 100 ~ 500Hz, 1 ~ 99% duty | Photocoupler Input 5VDC (On Voltage ≦ 0.5VDC)<br>External Power Supply: 24VDC -15~+20% 50mA min. (On Voltage ≦ 2VDC) Input Resistance 6.2kΩ<br>SINK only.<br>Pulse Input Frequency Control: 100 ~ 2kHz PWM Control: 100 ~ 500Hz, 1 ~ 99% duty |
| Input Function*3 | Programmable Digital Input Function for X1 ~ X6/XH1 [ ]: Default<br>[ NC (PULSE-INPUT)]、[ START/STOP(FWD) ]、[ CCW/CW(REV) ]、FREE、STOP-MODE、EBRAKE/ALM-RST、[ ALM-RST ]、[ M0 ] 、M1 、M2、[ EBRAKE/RUN ]、EXT-ERROR | Programmable Digital Input Function for X1 ~ X6/XH1 [ ]: Default<br>[ NC (PULSE-INPUT)]、[ START/STOP(FWD) ]、[ CCW/CW(REV) ]、FREE、STOP-MODE、EBRAKE/ALM-RST、[ ALM-RST ]、[ M0 ] 、M1 、M2、[ EBRAKE/RUN ]、EXT-ERROR | Programmable Digital Input Function for X1 ~ X6/XH1 [ ]: Default<br>[ NC (PULSE-INPUT)]、[ START/STOP(FWD) ]、[ CCW/CW(REV) ]、FREE、STOP-MODE、EBRAKE/ALM-RST、[ ALM-RST ]、[ M0 ] 、M1 、M2、[ EBRAKE/RUN ]、EXT-ERROR |
| Digital Output (Y1、Y2) | Open-Collector Output External Power Supply: 4.5 ~ 30VDC 100mA Max.<br>On Voltage ≦ 1.6V<br>SINK/SOURCE Output: applied through external wiring | Open-Collector Output External Power Supply: 4.5 ~ 30VDC 100mA Max.<br>On Voltage ≦ 1.6V<br>SINK/SOURCE Output: applied through external wiring | Open-Collector Output External Power Supply: 4.5 ~ 30VDC 100mA Max.<br>On Voltage ≦ 1.6V<br>SINK/SOURCE Output: applied through external wiring |
| High Speed Digital Outputs (Y3/YH1) | Open-Collector Output<br>External Power Supply: 4.5 ~ 30VDC 20mA Max On Voltage ≦ 0.5V<br>SINK only. | Open-Collector Output<br>External Power Supply: 4.5 ~ 30VDC 20mA Max On Voltage ≦ 0.5V<br>SINK only. | Open-Collector Output<br>External Power Supply: 4.5 ~ 30VDC 20mA Max On Voltage ≦ 0.5V<br>SINK only. |

<!-- page 3 -->

| | | | | |
|---|---|---|---|---|
| Output Function | Output Function | Programmable Digital Output Function for Y1, Y2,YH1 [ ]: Default<br>[ SPD-OUT ]、[ ALM-OUT ]、BUSY-OUT、VA-OUT、EN-OUT、ALM-PULSE、BUSY-ALM-PULSE、RUN-OUT、DIR-OUT、MBRAKE、MBRAKE-RELEASE<br>NOTE MBRAKE and MBRAKE-RELEASE need external relay(with diode) to control electromagnetic brake. | Programmable Digital Output Function for Y1, Y2,YH1 [ ]: Default<br>[ SPD-OUT ]、[ ALM-OUT ]、BUSY-OUT、VA-OUT、EN-OUT、ALM-PULSE、BUSY-ALM-PULSE、RUN-OUT、DIR-OUT、MBRAKE、MBRAKE-RELEASE<br>NOTE MBRAKE and MBRAKE-RELEASE need external relay(with diode) to control electromagnetic brake. | Programmable Digital Output Function for Y1, Y2,YH1 [ ]: Default<br>[ SPD-OUT ]、[ ALM-OUT ]、BUSY-OUT、VA-OUT、EN-OUT、ALM-PULSE、BUSY-ALM-PULSE、RUN-OUT、DIR-OUT、MBRAKE、MBRAKE-RELEASE<br>NOTE MBRAKE and MBRAKE-RELEASE need external relay(with diode) to control electromagnetic brake. |
| Analog Input | Analog Input | The input voltage range (0 ~ 5VDC or 0 ~ 10VDC) gain and off set can be set by parameter | The input voltage range (0 ~ 5VDC or 0 ~ 10VDC) gain and off set can be set by parameter | The input voltage range (0 ~ 5VDC or 0 ~ 10VDC) gain and off set can be set by parameter |
| Protect Function | Protect Function | Over-voltage, Under-voltage, Over-current, Overload, Main circuit overheat, Feedback sensor error, Over-Speed, EEPROM error, Communication error | Over-voltage, Under-voltage, Over-current, Overload, Main circuit overheat, Feedback sensor error, Over-Speed, EEPROM error, Communication error | Over-voltage, Under-voltage, Over-current, Overload, Main circuit overheat, Feedback sensor error, Over-Speed, EEPROM error, Communication error |
| Speed Control | Speed Setting Method*3 | Select one of the following methods: [ ]: Default<br>- [ External Potentiometer (20k ohm) or external voltage 0~5/10VDC through A1]<br>- [ Internal Potentiometer SDP] (Switch by M0)<br>- 8 Digital Indexing can be switch by M0, M1, M2 (RS485 model can set through communication) | Select one of the following methods: [ ]: Default<br>- [ External Potentiometer (20k ohm) or external voltage 0~5/10VDC through A1]<br>- [ Internal Potentiometer SDP] (Switch by M0)<br>- 8 Digital Indexing can be switch by M0, M1, M2 (RS485 model can set through communication) | Select one of the following methods: [ ]: Default<br>- [ External Potentiometer (20k ohm) or external voltage 0~5/10VDC through A1]<br>- [ Internal Potentiometer SDP] (Switch by M0)<br>- 8 Digital Indexing can be switch by M0, M1, M2 (RS485 model can set through communication) |
| Speed Control | Speed Setting Method*3 | - X6/XH1 Pulse Frequency Input (100 ~ 2kHz)<br>- X6/XH1 Pulse PWM Input(100 ~ 500Hz, 1 ~ 99% duty) | - X6/XH1 Pulse Frequency Input (100 ~ 2kHz)<br>- X6/XH1 Pulse PWM Input(100 ~ 500Hz, 1 ~ 99% duty) | - |
| Speed Control | Speed Control Range*1 | Hall: 100 ~ 3500 r/min | Hall: 100 ~ 3500 r/min | Hall: 100 ~ 3500 r/min<br>Encoder: 10 ~ 3500 r/min |
| Speed Control | Speed Regulation *2 | Hall:± 0.5 % | Hall: ± 0.5 % | Hall: ± 0.5 % Encoder: ± 0.2 % |
| Speed Control | Acceleration/Deceleration Time Setting Method | Select One of the Following Method: [ ]: Default<br>- [ Internal VR ACC for Acceleration; Internal VR DEC for Deceleration ]<br>- 8 Digital Indexing can be switch by M0, M1, M2 | Select One of the Following Method: [ ]: Default<br>- [ Internal VR ACC for Acceleration; Internal VR DEC for Deceleration ]<br>- 8 Digital Indexing can be switch by M0, M1, M2 | Select One of the Following Method: [ ]: Default<br>- [ Internal VR ACC for Acceleration; Internal VR DEC for Deceleration ]<br>- 8 Digital Indexing can be switch by M0, M1, M2 |
| Speed Control | Acceleration/Deceleration Time | 0.1 ~ 15.0s (3000 r/min，No Load) | 0.1 ~ 15.0s (3000 r/min，No Load) | 0.1 ~ 15.0s (3000 r/min，No Load) |
| Torque Limit | Setting Method | Select one of the following methods: [ ]: Default<br>- External Analog Setting A2: External Potentiometer(20k ohm) or External DC Voltage(0 ~ 5VDC 或 0 ~ 10VDC) For torque Limit Control model only.<br>- [8 Digital Indexing can be switch by M0, M1, M2] | Select one of the following methods: [ ]: Default<br>- External Analog Setting A2: External Potentiometer(20k ohm) or External DC Voltage(0 ~ 5VDC 或 0 ~ 10VDC) For torque Limit Control model only.<br>- [8 Digital Indexing can be switch by M0, M1, M2] | Select one of the following methods: [ ]: Default<br>- External Analog Setting A2: External Potentiometer(20k ohm) or External DC Voltage(0 ~ 5VDC 或 0 ~ 10VDC) For torque Limit Control model only.<br>- [8 Digital Indexing can be switch by M0, M1, M2] |
| Torque Limit | Setting Range | 0 ~ 200% (Rated Output Power=100%) Default: 200% | 0 ~ 200% (Rated Output Power=100%) Default: 200% | 0 ~ 200% (Rated Output Power=100%) Default: 200% |

*1. Other speed range can be set through parameter.

*2. Operation condition: 0 ~ rated load, rated voltage, 25℃

*3. NOTE PWM input use low side duty as default (on voltage ≦0.5VDC). NC(PULSE-INPUT) can only be assigned to X6/XH1 and used in PWM or PFM control mode.

*4. The torque limiting value may cause a difference up to maximum of approximately ±20% between the setting value and the generated torque due to the setting speed, power supply voltage and motor cable extension length..

## RS-485 Communication Specification

| Item | Value |
|---|---|
| Communication Protocol | Modbus Protocol (Modbus RTU or Modbus ASCII set by parameter) |
| Electrical Characteristics | EIA-485。For use of Twisted-Pair Wire |
| Transmit/Receive Method | Half-duplex communication |
| Baud Rate | 19200 bps, 38400 bps, 57600 bps, 115200 bps |
| Physical Layer(default) | UART can be set by switch (Data: 8-bit, stop-bit: 1-bit, Parity: None) |
| Number of Connection Units | 31 units max. / Multi-Drive 6 max. |

## General Specification

| Item | Item | Value |
|---|---|---|
| Operating Environment | Ambient Temperature | 0℃ ~ +40℃<br>(*External cooling is required when the environment temperature is higher than 40℃) |
| Operating Environment | Ambient Humidity | < 85 % RH (non-condensing) |

<!-- page 4 -->

## Mounting Dimension (Unit: mm)

### Applicable Models：AFSDR-U400R□、AFSDR-U500RA

#### Horizontal Installation

<!-- fig doc_id=afs-ss-en page=4 id=p4-f1 kind=dimension -->
[圖] Horizontal Installation
| Dimension | Value |
|---|---|
| [判讀] overall width | 190 max. |
| [判讀] mounting hole pitch | 180.80 ±0.30 |
| [判讀] edge distance | 60 |
| [判讀] body depth | 120 max. |
| [判讀] mounting slot width | 6 |
| [判讀] plate thickness | 1.20 |
|  | 2 max. |
| [判讀] body width | 160 max. |
| [判讀] connector protrusion | 15.60 max. |
| [判讀] body depth | 120 max. |
| [判讀] overall height | 46 max. |
| [判讀] plate thickness | 1.20 |

CN5 1 3
SW1
CN6
CN4
CN7 1 8
CN8 1 10
PWR STA ALM
SPD ACC DEC
CN3
RG1 RG2
L1 L2 L3
Green, Protective Earth
Motor UVW Connector
Slits
<!-- /fig -->

#### Vertical Installation

<!-- fig doc_id=afs-ss-en page=4 id=p4-f3 kind=dimension -->
[圖] Vertical Installation
| Dimension | Value |
|---|---|
| [判讀] mounting slot width | 6 |
|  | 190 max. |
| [判讀] mounting hole pitch | 180.80 ±0.30 |

CN5 1 3
SW1
CN6
CN4
CN7 1 8
CN8 1 10
PWR STA ALM
SPD ACC DEC
CN3
RG1 RG2
L1 L2 L3
Green, Protective Earth
<!-- /fig -->

<!-- fig doc_id=afs-ss-en page=4 id=p4-f2 kind=dimension -->
[圖] Vertical Installation
| Dimension | Value |
|---|---|
|  | 2 max. |
| [判讀] plate thickness | 1.20 |
|  | 160 max. |
| [判讀] connector protrusion | 15.60 max. |
|  | 120 max. |
| [判讀] overall height | 46 max. |

Motor UVW Connector
Slits
<!-- /fig -->

<!-- page 5 -->

### Applicable Models：AFSDR- U1K0RAE、AFSDR-U1K0R□

#### Horizontal Installation

#### Vertical Installation

<!-- fig doc_id=afs-ss-en page=5 id=p5-f1 kind=dimension -->
[圖] Horizontal Installation
| Dimension | Value |
|---|---|
| [判讀] overall width | 213 max. |
| [判讀] mounting hole pitch | 203.80 ±0.30 |
| [判讀] edge distance | 60 |
| [判讀] mounting slot width | 6 |
| [判讀] body depth | 120 max. |
| [判讀] plate thickness | 1.20 |
|  | 2 max. |
| [判讀] body width | 183 max. |
| [判讀] connector protrusion | (17.75) |
| [判讀] body depth | 120 max. |
| [判讀] overall height | 46 max. |
| [判讀] plate thickness | 1.20 |

RS485 1 3
SW1
CN6
M-SIGNAL
CN7 DI 1 8
CN8 AI / DO 1 10
AC
PWR STA ALM
SPD ACC DEC
MOTOR
RG1 RG2
L1 L2 L3

| Dimension | Value |
|---|---|
| [判讀] mounting slot width | 6 |
|  | 2 max. |
| [判讀] plate thickness | 1.20 |
| [判讀] mounting hole pitch | 203.80 ±0.30 |
|  | 213 max. |
|  | 183 max. |
| [判讀] connector protrusion | (17.75) |
|  | 120 max. |
|  | 46 max. |

RS485 1 3
SW1
CN6
M-SIGNAL
CN7 DI 1 8
CN8 AI / DO 1 10
AC
PWR STA ALM
SPD ACC DEC
MOTOR
RG1 RG2
L1 L2 L3

Green, Protective Earth
Motor UVW Connector
Slits
Green, Protective Earth
Motor UVW Connector
Slits
<!-- /fig -->

<!-- page 6 -->

### Applicable Models：AFSDR- U1K0RAE、AFSDR-U1K0R□

#### With heat sink (180x77x22mm)- Horizontal Installation

<!-- fig doc_id=afs-ss-en page=6 id=p6-f1 kind=dimension -->
[圖] With heat sink (180x77x22mm)- Horizontal Installation
| Dimension | Value |
|---|---|
| [判讀] overall width | 213 max. |
| [判讀] mounting hole pitch | 203.80 ±0.30 |
| [判讀] edge distance | 60 |
| [判讀] mounting slot width | 6 |
| [判讀] body depth | 120 max. |
| [判讀] plate thickness | 1.20 |
|  | 2 max. |
| [判讀] body width | 183 max. |
<!-- /fig -->

<!-- fig doc_id=afs-ss-en page=6 id=p6-f2 kind=dimension -->
[圖] With heat sink (180x77x22mm)- Horizontal Installation
| Dimension | Value |
|---|---|
| [判讀] connector protrusion | (17.75) |
| [判讀] body depth | 120 max. |
| [判讀] overall height | 68 Max. |
| [判讀] plate thickness | 1.20 |

RS485 1 3
SW1
CN6
M-SIGNAL
CN7 DI 1 8
CN8 AI / DO 1 10
AC
PWR STA ALM
SPD ACC DEC
MOTOR
RG1 RG2
L1 L2 L3

Green, Protective Earth
Motor UVW Connector
Slits
<!-- /fig -->

#### With heat sink (180x77x22mm)- Vertical Installation

<!-- fig doc_id=afs-ss-en page=6 id=p6-f3 kind=dimension -->
[圖] With heat sink (180x77x22mm)- Vertical Installation
| Dimension | Value |
|---|---|
| [判讀] mounting slot width | 6 |
| [判讀] plate thickness | 1.20 |
|  | 2 max. |
| [判讀] mounting hole pitch | 203.80 ±0.30 |
|  | 213 max. |
|  | 183 max. |
| [判讀] connector protrusion | (17.75) |
|  | 120 max. |
|  | 68 Max. |

RS485 1 3
SW1
CN6
M-SIGNAL
CN7 DI 1 8
CN8 AI / DO 1 10
AC
PWR STA ALM
SPD ACC DEC
MOTOR
RG1 RG2
L1 L2 L3

Green, Protective Earth
Motor UVW Connector
Slits
<!-- /fig -->

<!-- page 7 -->

## Interface

<!-- fig doc_id=afs-ss-en page=7 id=p7-f1 kind=other -->
[圖] Interface
Internal Potentiometer (VR)
LED
SW1 Set Switch
CN4 Motor Feedback Connector
CN5 RS485 Connector
CN6 RS232 Connector
CN3 Motor Connector
CN2 Regenerative Unit Connector
CN7 I/O Connector (Digital Input)
CN1 Power Source Connector
CN8 I/O Connector
(Digital Output/
Analog Input)
SPD ACC DEC
STA ALM PWR
SW1
CN4
CN5 1 3
CN6
CN3
RG1 RG2
CN7 1 8
L1 L2 L3 E
CN8 1 10
<!-- /fig -->

### CN1 AC Power Source Connector

| Name | Description |
|---|---|
| L1 | AC Main Power Input<br>1Φ 110VAC: ConnectL2, L3<br>1Φ 220VAC: ConnectL2, L3<br>3Φ 220VAC: ConnectL1, L2, L3 |
| L2 | AC Main Power Input<br>1Φ 110VAC: ConnectL2, L3<br>1Φ 220VAC: ConnectL2, L3<br>3Φ 220VAC: ConnectL1, L2, L3 |
| L3 | AC Main Power Input<br>1Φ 110VAC: ConnectL2, L3<br>1Φ 220VAC: ConnectL2, L3<br>3Φ 220VAC: ConnectL1, L2, L3 |
| E | Ground |

### CN2 Regenerative Unit Connector

| Name | Description |
|---|---|
| RG1 | Connection Regenerative Unit: >300Ω 100W |
| RG2 | Connection Regenerative Unit: >300Ω 100W |

<!-- fig doc_id=afs-ss-en page=7 id=p7-f3 kind=wiring -->
[圖] CN1 AC Power Source Connector
L1 L2 L3 E
L3
Applicable Wire
AWG16~14
(1.25~2.0mm2)
Crimping Terminal
Y type 1502-KSS(YF2-3S)
RG1 RG2
Applicable Wire
AWG16~14(1.25~2.0mm2)
Crimping Terminal
Y type 1502-KSS(YF2-3S)

| Pin | Signal |
|---|---|
| 1 | W |
| 2 | NC |
| 3 | U |
| 4 | V |

| Pin | Signal |
|---|---|
| 1 | Earth |
| 2 | U |
| 3 | W |
| 4 | V |
<!-- /fig -->

### CN3 Motor Power Connector

| Pin | Name | Description |
|---|---|---|
| 1 | W | Motor W Phase |
| 2 | NC | Reserved |
| 3 | U | Motor U Phase |
| 4 | V | Motor V Phase |

Matting Connector:
4-pin (male), 4.20mm pitch
Matting Terminal:
4-pin (female), 4.20mm pitch
[Optional]

### CN3 Motor Power Connector

| Pin | Name | Description |
|---|---|---|
| 1 | Earth | Motor housing grounding |
| 2 | U | Motor U Phase |
| 3 | W | Motor W Phase |
| 4 | V | Motor V Phase |

Matting Connector:
4-pin (male), 5.70mm pitch
Matting Terminal:
4-pin (female), 5.70mm pitch
[Optional]

### CN5 RS485 Communication Connector

| Pin | Name | Description |
|---|---|---|
| 1 | TR+ | RS485 Signal(+) |
| 2 | TR- | RS485 Signal(-) |
| 3 | GND | Ground Signal |

Matting Connector:
Euro, 3-pin (male), 2.50mm pitch
Matting Terminal:
Euro, 3-pin (female), 2.50mm pitch
[Included]
NOTE For noise issue, please use cable with twisted-pair wire with isolated shielding.

<!-- fig doc_id=afs-ss-en page=7 id=p7-f2 kind=wiring -->
[圖] CN5 RS485 Communication Connector
1 3

| Pin | Signal |
|---|---|
| 1 | SS_5V |
| 2 | SS_5V |
| 3 | NC |
| 4 | RXD_MCU |
| 5 | TXD_MCU |
| 6 | NC |
| 7 | GND_SS |
| 8 | GND_SS |
<!-- /fig -->

### CN6 RS232Communication Connector

| Pin | Name | Description |
|---|---|---|
| 1 | SS_5V | Control Power 5V |
| 2 | SS_5V | Control Power 5V |
| 3 | NC | Reserved |
| 4 | RXD | RS-232 Rx |
| 5 | TXD | RS-232 Tx |
| 6 | NC | Reserved |
| 7 | GND_SS | Control Power GND |
| 8 | GND_SS | Control Power GND |

Matting Connector:
8-pin (female), Mini Din
Matting Terminal:
8-pin (male), Mini Din
[Optional]
NOTE For noise issue, please use cable with isolated shielding.

| Name | Display | Description |
|---|---|---|
| VR SPD (Internal Potentiometer) | SPD | Internal speed control potentiometer<br>Clockwise: Increase speed<br>Counterclockwise: Decrease speed |
| VR ACC (Internal Potentiometer) | ACC | Internal speed control potentiometer<br>Clockwise: Increase acceleration time<br>Counterclockwise: Decrease acceleration time |
| VR DEC (Internal Potentiometer) | DEC | Internal speed control potentiometer<br>Clockwise: Increase deceleration time<br>Counterclockwise: Decrease deceleration time |
| Setting Switch | SW1 | No.1: Digital input power source<br>ON: Built-in 5V. (SINK)<br>OFF: External power supply (24v)<br>No.2: Set RS485 terminal resistor (120Ω) (RS485 model only)<br>ON: Terminal resistor enable<br>OFF: Terminal resistor disable |
| STA-LED<br>(Orange) | STA | ON: RS485 Communication Normal<br>Blink: RS485 Communication error (baud-rate, protocol or other problem)<br>OFF: RS485 No signal (not connected) |
| ALM-LED<br>(Red) | ALM | ON: Drive in WAIT Status.<br>Blink: Alarm occurs. The type of alarm can be confirmed by the blink count..<br>OFF: Normal |
| PWR-LED<br>(Green) | PWR | ON: AC Main Power Supply is ON<br>OFF: AC Main Power Supply is OFF |

<!-- page 8 -->

### CN4 Motor Feedback Connector (Hall model)

<!-- fig doc_id=afs-ss-en page=8 id=p8-f2 kind=wiring -->
[圖] CN4 Motor Feedback Connector (Hall model)
|  |  |
|---|---|
| 6 | 12 |
| 1 | 7 |
<!-- /fig -->

| Pin | Name | Description |
|---|---|---|
| 1 | NC | Reserved |
| 2 | MOT-OT- | Motor Overheat - (Ground Signal) |
| 3 | NC | Reserved |
| 4 | NC | Reserved |
| 5 | NC | Reserved |
| 6 | GND | Ground signal |
| 7 | NC | Reserved |
| 8 | MOT-OT+ | Motor Overheat+ |
| 9 | HW | Motor Hall W(S3) |
| 10 | HV | Motor Hall V(S2) |
| 11 | HU- | Motor Hall U(S1) |
| 12 | 5V-OUT | +5V |

Matting Connector:
12-pin (male), 3.00mm pitch
Matting Terminal:
12-pin (female), 3.00mm pitch
[Optional]

### CN4 Motor Feedback Connector (Encoder model)

<!-- fig doc_id=afs-ss-en page=8 id=p8-f1 kind=wiring -->
[圖] CN4 Motor Feedback Connector (Encoder model)
|  |  |
|---|---|
| 6 | 12 |
| 1 | 7 |
<!-- /fig -->

| Pin | Name | Description |
|---|---|---|
| 1 | NC | Reserved |
| 2 | MOT-OT- | Motor Overheat - (Ground Signal) |
| 3 | ENC-Z+ | Encoder Signal Z+ |
| 4 | ENC-B+ | Encoder Signal B+ |
| 5 | ENC-A+ | Encoder Signal A+ |
| 6 | GND | Ground signal |
| 7 | ENC-PWM | Reserved |
| 8 | MOT-OT+ | Motor Overheat+ |
| 9 | ENC-Z- | Encoder Signal Z-/Motor Hall W(S3) |
| 10 | ENC-B- | Encoder Signal B-/Motor Hall V(S2) |
| 11 | ENC-A- | Encoder Signal A-/Motor Hall U(S1) |
| 12 | 5V-OUT | +5V |

Matting Connector:
12-pin (male), 3.00mm pitch
Matting Terminal:
12-pin (female), 3.00mm pitch
[Optional]

### CN7 I/O Connector (Digital Input)

1 8

| Pin | Name | Function [NO.] | Description (Default Function) |
|---|---|---|---|
| 1 | IN-COM | Input Signal COM | - |
| 2 | X1 | START/STOP [1] | SC Mode:<br>START/STOP Input =[ON],Motor run.<br>START/STOP Input =[OFF], Motor stop.<br>Operation direction can be set by CCW/CW Input.<br>Select how the motor should stop by the STOP-MODE input. |
| 3 | X2 | CCW/CW [2] | SC Mode: The operation direction is CCW when CCW/CW is ON. |
| 4 | X3 | M0 [10] | Select Operation Mode No.<br>(Default: OFF=Internal VR Speed Control, ON=External Analog Speed Control) |
| 5 | X4 | EBRAKE/RUN [13] | Set this input to ON to stop the motor immediately when the motor is running. To run the motor please set this input to OFF. |
| 6 | X5 | ALM-RST [8] | Toggle this input ON/OFF to reset alarm. |
| 7 | X6 (XH1) | NC (PULSE-INPUT) [0] | NC. (pulse input when use PWM of frequency as speed command). |
| 8 | GND | GND | I/O signal ground. |

Matting Connector:
Euro 8-pin (male), 2.50mm pitch
Matting Terminal:
Euro 8-pin (female), 2.50mm pitch
[Included]

*1. is default setting.

NOTE I/O and communication signal should be away from the inductance load, power and motor power at least 100mm.
Cables not in use should be insulated well.

### CN8 I/O Connector (Digital Output/Analog Input)

1 10

| Pin | Name | Function [NO.] | Description (Default Function) |
|---|---|---|---|
| 1 | VH | +5V | 5V for external potentiometer. |
| 2 | A1 | Speed command | External analog input A1. Default: speed command when M0 is ON. |
| 3 | A2 | NC | External analog input A1. Default: No Function. |
| 4 | VL | SGND | Analog signal ground. |
| 5 | Y1+ | BUSY-OUT [3] | “ON”: motor in operation (running); “OFF”: motor not in operation (not running). |
| 6 | Y1- | BUSY-OUT [3] | “ON”: motor in operation (running); “OFF”: motor not in operation (not running). |
| 7 | Y2+ | ALM-OUT [2] | ON”: alarm occurs; “OFF”: normal. |
| 8 | Y2- | ALM-OUT [2] | ON”: alarm occurs; “OFF”: normal. |
| 9 | YH1 | SPD-OUT [1]<br>Encoder model do not have this function. | Speed pulse output.<br>Output 12 pulse per motor revolution for a 8 poles motor.<br>RPM = (SPD−OUT freq)/(motor poles) ∙ 2/3 ∙ 60 = (𝑆PD−OUT freq)/(motor poles) ∙ 40 |
| 10 | GND | OUT-COM | I/O signal ground. |

Matting Connector:
Euro 10-pin (male), 2.50mm pitch
Matting Terminal:
Euro 10-pin (female), 2.50mm pitch
[Included]

*1. is default setting.

NOTE I/O and communication signal should be away from the inductance load, power and motor power at least 100mm.
Cables not in use should be insulated well.

<!-- page 9 -->

## Connection

NOTE XH1, YH1 can use SINK connection only.

### SINK Connection – Digital input with internal 5V

To use internal 5V, set SW1-1 to ON.

<!-- fig doc_id=afs-ss-en page=9 id=p9-f1 kind=wiring -->
[圖] SINK Connection – Digital input with internal 5V
Drive
Main Circuit
Motor
Single-phase 110VAC: Connect L2, L3
Single-phase 220VAC: Connect L2, L3
Three-phase 220VAC: Connect L1, L2, L3
AC supply input
PE
SW1 Setting
SW1-1:ON
2 ON
1
+ 5 VDC
COMM
*IN-COM is not used when the inputs are using the internal 5V.

| Connector | Pin | Signal | Part / rating |
|---|---|---|---|
| CN1 |  | L1 |  |
| CN1 |  | L2 |  |
| CN1 |  | L3 |  |
| CN1 |  | E |  |
| CN2 |  | Regenerative Unit | 300Ω 100W |
| CN3 | 1 | W (Gray) |  |
| CN3 | 3 | U (Blue) |  |
| CN3 | 4 | V (Purple) |  |
| CN4 |  | Feedback |  |
| CN5 |  | External Communication Device RS-485 |  |
| CN6 |  | External Communication Device RS-232 |  |
| CN7 | 1 | IN-COM |  |
| CN7 | 2 | X1 [START/STOP] |  |
| CN7 | 3 | X2 [CCW/CW] |  |
| CN7 | 4 | X3 [M0] |  |
| CN7 | 5 | X4 [EBRAKE] |  |
| CN7 | 6 | X5 [ALM-RST] |  |
| CN7 | 7 | XH1 [NC/PULSE-IN] |  |
| CN7 | 8 | GND | 0V |
| CN8 | 1 | VH | +5VDC |
| CN8 | 2 | A1 | 20.0kΩ B Type ¼ W |
| CN8 | 3 | A2 | 20.0kΩ B Type ¼ W |
| CN8 | 4 | VL | 0V |
| CN8 | 5 | Y1+ [BUSY-OUT] | R1*1 |
| CN8 | 6 | Y1- [BUSY-OUT] |  |
| CN8 | 7 | Y2+ [ALM-OUT] | R1*1 |
| CN8 | 8 | Y2- [ALM-OUT] |  |
| CN8 | 9 | YH1 [SPD-OUT] | R2*1 |
| CN8 | 10 | GND | 0V |

External DC Power Supply
External 0 - 10 VDC
External Potentiometer(VR)
4.5 - 30 VDC
100 mA max
4.5 - 30 VDC
20 mA max

| Connector | Pin | Signal | Part / rating |
|---|---|---|---|
| CN8 | 2 | A1 |  |
| CN8 | 3 | A2 |  |
| CN8 | 4 | VL |  |
<!-- /fig -->

*1 Be sure to connect a current-limiting resistor to Y1, Y2, YH1 signals to keep the current under the maximum rating.
*2 To control electromagnetic brake with Y1,Y2. An external replay with internal diode is required.

<!-- page 10 -->

## SINK Connection – Digital input with external 24VDC

To use external 24VDC, set SW1-1 to OFF.

<!-- fig doc_id=afs-ss-en page=10 id=p10-f1 kind=wiring -->
[圖] SINK Connection – Digital input with external 24VDC
Drive
Main Circuit
Motor
Single-phase 110VAC: Connect L2, L3
Single-phase 220VAC: Connect L2, L3
Three-phase 220VAC: Connect L1, L2 , L3
AC supply input
PE
SW1 Setting
SW1-1:OFF
2 ON
1
COMM
External 0 - 10 VDC
4.5 - 30 VDC
100 mA max
4.5 - 30 VDC
20 mA max

| Connector | Pin | Signal | Part / rating |
|---|---|---|---|
| CN1 |  | L1 |  |
| CN1 |  | L2 |  |
| CN1 |  | L3 |  |
| CN1 |  | E |  |
| CN2 |  | Regenerative Unit | 300Ω 100W |
| CN3 | 1 | W (Gray) |  |
| CN3 | 3 | U (Blue) |  |
| CN3 | 4 | V (Purple) |  |
| CN4 |  | Feedback |  |
| CN5 |  | External Communication Device RS-485 |  |
| CN6 |  | External Communication Device RS-232 |  |
| CN7 | 1 | IN-COM | 20.4 - 28.8 VDC |
| CN7 | 2 | X1 [START/STOP] | 6.2kΩ |
| CN7 | 3 | X2 [CCW/CW] |  |
| CN7 | 4 | X3 [M0] |  |
| CN7 | 5 | X4 [EBRAKE] |  |
| CN7 | 6 | X5 [ALM-RST] |  |
| CN7 | 7 | XH1 [NC/PULSE-IN] |  |
| CN7 | 8 | GND | 0V |
| CN8 | 1 | VH | +5VDC |
| CN8 | 2 | A1 | 20.0kΩ B Type ¼ W |
| CN8 | 3 | A2 | 20.0kΩ B Type ¼ W |
| CN8 | 4 | VL | 0V |
| CN8 | 5 | Y1+ [BUSY-OUT] | R1*1 |
| CN8 | 6 | Y1- [BUSY-OUT] |  |
| CN8 | 7 | Y2+ [ALM-OUT] | R1*1 |
| CN8 | 8 | Y2- [ALM-OUT] |  |
| CN8 | 9 | YH1 [SPD-OUT] | R2*1 |
| CN8 | 10 | GND | 0V |

| Connector | Pin | Signal | Part / rating |
|---|---|---|---|
| CN8 | 2 | A1 |  |
| CN8 | 3 | A2 |  |
| CN8 | 4 | VL |  |
Drive
<!-- /fig -->

*1 Be sure to connect a current-limiting resistor to Y1, Y2, YH1 signals to keep the current under the maximum rating.
*2 To control electromagnetic brake with Y1,Y2. An external replay with internal diode is required.

<!-- page 11 -->

## SOURCE Connection – Digital input with external 24VDC

NOTE XH1, YH1 can use SINK connection only.

To use external 24VDC, set SW1-1 to OFF.

<!-- fig doc_id=afs-ss-en page=11 id=p11-f1 kind=wiring -->
[圖] SOURCE Connection – Digital input with external 24VDC
Drive
Main Circuit
Motor
Single-phase 110 VAC: Connect L2, L3
Single-phase 220VAC: Connect L2, L3
Three-phase 220VAC: Connect L1, L2, L3
AC supply input
PE
SW1 Setting
SW1-1:OFF
2 ON
1
COMM
*XH1 can only be connected in sink logic
External 0 - 10 VDC
4.5 - 30 VDC
100 mA max
4.5 - 30 VDC
20 mA max

| Connector | Pin | Signal | Part / rating |
|---|---|---|---|
| CN1 |  | L1 |  |
| CN1 |  | L2 |  |
| CN1 |  | L3 |  |
| CN1 |  | E |  |
| CN2 |  | Regenerative Unit | 300Ω 100W |
| CN3 | 1 | W (Gray) |  |
| CN3 | 3 | U (Blue) |  |
| CN3 | 4 | V (Purple) |  |
| CN4 |  | Feedback |  |
| CN5 |  | External Communication Device RS-485 |  |
| CN6 |  | External Communication Device RS-232 |  |
| CN7 | 1 | IN-COM | 20.4 - 28.8 VDC |
| CN7 | 2 | X1 [START/STOP] | 6.2kΩ |
| CN7 | 3 | X2 [CCW/CW] |  |
| CN7 | 4 | X3 [M0] |  |
| CN7 | 5 | X4 [EBRAKE] |  |
| CN7 | 6 | X5 [ALM-RST] |  |
| CN7 | 7 | XH1 |  |
| CN7 | 8 | GND | 0V |
| CN8 | 1 | VH | +5VDC |
| CN8 | 2 | A1 | 20.0kΩ B Type ¼ W |
| CN8 | 3 | A2 | 20.0kΩ B Type ¼ W |
| CN8 | 4 | VL | 0V |
| CN8 | 5 | Y1+ [BUSY-OUT] |  |
| CN8 | 6 | Y1- [BUSY-OUT] | R1*1 |
| CN8 | 7 | Y2+ [ALM-OUT] |  |
| CN8 | 8 | Y2- [ALM-OUT] | R1*1 |
| CN8 | 9 | YH1 [SPD-OUT] | R2*1 |
| CN8 | 10 | GND | 0V |

| Connector | Pin | Signal | Part / rating |
|---|---|---|---|
| CN8 | 2 | A1 |  |
| CN8 | 3 | A2 |  |
| CN8 | 4 | VL |  |
<!-- /fig -->

*1 Be sure to connect a current-limiting resistor to Y1, Y2, YH1 signals to keep the current under the maximum rating.
*2 To control electromagnetic brake with Y1,Y2. An external replay with internal diode is required.

<!-- page 12 -->

## External Relay Wiring

Y1 need an external relay to control electromagnetic brake.
Set Y1 function (param ID:06-09) to 13:MBRAKE
The voltage range is 4.5 ~ 30VDC. Please use the voltage required by the electromagnetic specifications.

<!-- fig doc_id=afs-ss-en page=12 id=p12-f1 kind=wiring -->
[圖] External Relay Wiring
Motor
DC+*1
MB+
MB-
EM Brake
Relay
0V

| Connector | Pin | Signal | Part / rating |
|---|---|---|---|
| CN8 | 5 | Y1+ | 100 mA max |
| CN8 | 6 | Y1- |  |
| CN8 | 7 | Y2+ |  |
| CN8 | 8 | Y2- |  |

Motor
Motor Feedback
To CN4
RS485
To CN5
RS232
To CN6
Motor Power
To CN3
I/O
(Digital Input)
To CN7
I/O
(Digital Output/Analog Input)
To CN8
To CN2
Regenerative Unit
300Ω 100W
AC Power Source
To CN1
1-phase 110VAC: L2, L3
1-phase 220VAC: L2, L3
3-phase 220VAC: L1, L2, L3
Protective Earth
SPD ACC DEC
STA ALM PWR
SW1
CN4
CN5 1 3
CN6
CN3
RG1 RG2
CN7 1 8
L1 L2 L3 E
CN8 1 10
<!-- /fig -->

### Connection Example

*Please use cable with twisted-pair wire and isolated shielding for noise concern.

<!-- page 13 -->

## Basic Function

### Input Functions

IO signal logic can be programmed through parameter

| I/O | No | Function | Description | Setting / ON | Setting / OFF |
|---|---|---|---|---|---|
| Input | 0 | NC | No function. Set when the terminal is not connected. | - | - |
| Input | 1 | START/STOP (SC mode) | SC mode:<br>When START/STOP is “ON”, motor start operation.<br>When START/STOP is “OFF”, motor stops.<br>Operation direction set by CCW/CW, stop method set by STOP-MODE.<br>CC mode:<br>When FWD is “ON”, motor start CW operation.<br>When REV is “ON”, motor start CW operation.<br>When FWD and REV are both “ON” and parameter 08-07 is 1, motor stops.<br>When FWD and REV are both “OFF”, motor stops Stop method set by STOP-MODE. | Run | Stop |
| Input | 1 | FWD (CC mode) | SC mode:<br>When START/STOP is “ON”, motor start operation.<br>When START/STOP is “OFF”, motor stops.<br>Operation direction set by CCW/CW, stop method set by STOP-MODE.<br>CC mode:<br>When FWD is “ON”, motor start CW operation.<br>When REV is “ON”, motor start CW operation.<br>When FWD and REV are both “ON” and parameter 08-07 is 1, motor stops.<br>When FWD and REV are both “OFF”, motor stops Stop method set by STOP-MODE. | CW operation | Stop |
| Input | 2 | CCW/CW (SC mode) | SC mode:<br>When START/STOP is “ON”, motor start operation.<br>When START/STOP is “OFF”, motor stops.<br>Operation direction set by CCW/CW, stop method set by STOP-MODE.<br>CC mode:<br>When FWD is “ON”, motor start CW operation.<br>When REV is “ON”, motor start CW operation.<br>When FWD and REV are both “ON” and parameter 08-07 is 1, motor stops.<br>When FWD and REV are both “OFF”, motor stops Stop method set by STOP-MODE. | CCW | CW |
| Input | 2 | REV (CC mode) | SC mode:<br>When START/STOP is “ON”, motor start operation.<br>When START/STOP is “OFF”, motor stops.<br>Operation direction set by CCW/CW, stop method set by STOP-MODE.<br>CC mode:<br>When FWD is “ON”, motor start CW operation.<br>When REV is “ON”, motor start CW operation. [手冊疑似錯誤：REV likely CCW; ON column says CCW operation]<br>When FWD and REV are both “ON” and parameter 08-07 is 1, motor stops.<br>When FWD and REV are both “OFF”, motor stops Stop method set by STOP-MODE. | CCW operation | Stop |
| Input | 5 | FREE | When FREE is “ON” motor output is cut off. | FREE | FREE deactivate |
| Input | 6 | STOP-MODE | Set the motor stop method:<br>“ON”: motor instant stop (brake).<br>“OFF” or not in use: motor decelerate to stop. | Instant stop | Deceleration stop |
| Input | 7 | EBRAKE/ALM-RST | When normal operation, the function of EBRAKE/ALM-RST is the same as EBRAKE.<br>When alarm occurs, the function of EBRAKE/ALM-RST is the same as ALM-RST. | - | - |
| Input | 8 | ALM-RST | Alarm reset:<br>Set ALM-RST “OFF” more than 0.5 sec then set it to “ON” more than 0.5 sec then set it back to “OFF” again to reset an alarm.<br>For safety concern, alarm can only be reset when all the operation signals (START/STOP, FWD, REV…) are “OFF” | - | - |
| Input | 10 | M0 | Operation data No. select:<br>M0, M1, M2 as 3 bits binary to select operation data No. M0 as bit0, M1 as bit1, M2 as bit2. E.g.: 000b=No.0, 001b=No.1, 010b=No.2… | M0 is 1 | M0 is 0 |
| Input | 11 | M1 | Operation data No. select:<br>M0, M1, M2 as 3 bits binary to select operation data No. M0 as bit0, M1 as bit1, M2 as bit2. E.g.: 000b=No.0, 001b=No.1, 010b=No.2… | M1 is 1 | M1 is 0 |
| Input | 12 | M2 | Operation data No. select:<br>M0, M1, M2 as 3 bits binary to select operation data No. M0 as bit0, M1 as bit1, M2 as bit2. E.g.: 000b=No.0, 001b=No.1, 010b=No.2… | M2 is 1 | M2 is 0 |
| Input | 13 | EBRAKE/RUN | When EBRAKE is “ON” motor instant stop (dynamic brake / motor short brake).<br>To operate the motor, set the EBRAKE to “OFF”. | EBRAKE | EBRAKE deactivate |
| Output | 0 | NC | No function. Set when the terminal is not connected. | - | - |
| Output | 1 | SPD-OUT | Speed pulse output.<br>Output 12 pulse per motor revolution for a 8 poles motor.<br>RPM = (SPD−OUT freq)/(motor poles) ∙ 2/3 ∙ 60 = (𝑆PD−OUT freq)/(motor poles) ∙ 40 | - | - |
| Output | 2 | ALM-OUT | “ON”: alarm occurs; “OFF”: normal. | Alarm | No Alarm |
| Output | 3 | BUSY-OUT | “ON”: motor in operation (running); “OFF”: motor not in operation (not running).- | “ON”: motor in operation (running); “OFF”: motor not in operation (not running).- | “ON”: motor in operation (running); “OFF”: motor not in operation (not running).- |
| Output | 4 | VA-OUT | VA-OUT is “ON” when the motor speed is in the setting range. | VA-OUT is “ON” when the motor speed is in the setting range. | VA-OUT is “ON” when the motor speed is in the setting range. |
| Output | 5 | EN-OUT | The EN-OUT is ON when the motor rotating speed is over the set value. | The EN-OUT is ON when the motor rotating speed is over the set value. | The EN-OUT is ON when the motor rotating speed is over the set value. |
| Output | 6 | ALM-PULSE | The ALM-PULSE generates pulse signals depends on the alarm code when an alarm has generated. | The ALM-PULSE generates pulse signals depends on the alarm code when an alarm has generated. | The ALM-PULSE generates pulse signals depends on the alarm code when an alarm has generated. |
| Output | 7 | BUSY-ALM-PULSE | The function of BUSY-ALM-PULSE output is the same as BUSY-OUT output when normal operation.<br>The function of BUSY-ALM-PULSE output is the same as ALM-PULSE when an alarm has generated. | The function of BUSY-ALM-PULSE output is the same as BUSY-OUT output when normal operation.<br>The function of BUSY-ALM-PULSE output is the same as ALM-PULSE when an alarm has generated. | The function of BUSY-ALM-PULSE output is the same as BUSY-OUT output when normal operation.<br>The function of BUSY-ALM-PULSE output is the same as ALM-PULSE when an alarm has generated. |
| Output | 11 | RUN-OUT | The RUN-OUT is ON while the motor is in operation. | The RUN-OUT is ON while the motor is in operation. | The RUN-OUT is ON while the motor is in operation. |
| Output | 12 | DIR-OUT * | The DIR-OUT is OFF while the motor is in CW operation. The DIR-OUT is ON while the motor is in CCW operation. | The DIR-OUT is OFF while the motor is in CW operation. The DIR-OUT is ON while the motor is in CCW operation. | The DIR-OUT is OFF while the motor is in CW operation. The DIR-OUT is ON while the motor is in CCW operation. |
| Output | 13 | MBRAKE | MBRAKE is “ON” to when motor is running. MBREAKE is “OFF” when motor stops. Can use an external relay(with diode) to control electromagnetic brake. | MBRAKE is “ON” to when motor is running. MBREAKE is “OFF” when motor stops. Can use an external relay(with diode) to control electromagnetic brake. | MBRAKE is “ON” to when motor is running. MBREAKE is “OFF” when motor stops. Can use an external relay(with diode) to control electromagnetic brake. |
| Output | 14 | MBRAKE-RELEASE | MBRAKE-RELEASE is always “ON” | MBRAKE-RELEASE is always “ON” | MBRAKE-RELEASE is always “ON” |
| Output | 15 | VA-OUT2 * | The VA-OUT2 is OFF when the motor is not rotating. The VA-OUT2 is ON when the motor rotating speed is in the set value. | The VA-OUT2 is OFF when the motor is not rotating. The VA-OUT2 is ON when the motor rotating speed is in the set value. | The VA-OUT2 is OFF when the motor is not rotating. The VA-OUT2 is ON when the motor rotating speed is in the set value. |
| Output | 16 | VA-EN-OUT * | When motor is in operation the function of VA-EN-OUT is the same as VA-OUT. After any stop command:<br>When the motor rotating speed is under the set value of EN-OUT speed, the VA-EN-OUT is OFF.<br>When the motor rotating speed is over the set value of EN-OUT speed, the function of VA-EN-OUT is the same as VA-OUT. | When motor is in operation the function of VA-EN-OUT is the same as VA-OUT. After any stop command:<br>When the motor rotating speed is under the set value of EN-OUT speed, the VA-EN-OUT is OFF.<br>When the motor rotating speed is over the set value of EN-OUT speed, the function of VA-EN-OUT is the same as VA-OUT. | When motor is in operation the function of VA-EN-OUT is the same as VA-OUT. After any stop command:<br>When the motor rotating speed is under the set value of EN-OUT speed, the VA-EN-OUT is OFF.<br>When the motor rotating speed is over the set value of EN-OUT speed, the function of VA-EN-OUT is the same as VA-OUT. |

<!-- page 14 -->

## Operation Data (Speed, ACC/DEC)

Note: AFSDR-U500RA / AFSDR-U1K0RAE have only 4 operation data settings available.

| Operation No. | M2 | M1 | M0 |
|---|---|---|---|
| 0 | OFF | OFF | OFF |
| 1 | OFF | OFF | ON |
| 2 | OFF | ON | OFF |
| 3 | OFF | ON | ON |
| 4 | ON | OFF | OFF |
| 5 | ON | OFF | ON |
| 6 | ON | ON | OFF |
| 7 | ON | ON | ON |

### Speed Control

Control motor operation by direct IO or NET-IO. The operation data can be set are speed, ACC/DEC time, torque limit.

#### Speed Setting

The speed setting method can be set by 「Speed Command Source」parameter(01-10).
The default speed setting can use M0 input to select between internal VR or external analog A1.

| M0 | Speed command source | Description |
|---|---|---|
| OFF | Internal VR SPD | Use insulated screwdriver to rotate SPD VR in clockwise direction to increase the speed. |
| ON | External analog A1 | Use external potentiometer or DC voltage to control speed. |

When using external analog A1:

| ID | Name | Contents | Range | Default |
|---|---|---|---|---|
| 02-01 | Analog input voltage | Set the voltage range of external voltage input | 0: 0 ~ 5 VDC<br>1: 0 ~ 10 VDC | 0 |
| 02-02 | Analog input gain | Sets the speed command per 1 VDC of the analog input. | 0 ~ 10000 r/min perV | 813 |
| 02-03 | Analog input OFFSET voltage | Set the offset of the speed command input voltage. | 0 ~ 200 (1=0.01 VDC) | 20 |
| 02-04 | Analog input OFFSET speed | Set the offset of the speed command speed. | 0 ~ 10000 r/min | 100 |
| 02-05 | Analog input Min. action | Motor operation when analog input voltage is under OFFSET value. | 0 = Stop<br>1 = The lowest speed in continue. | 0 |
| 02-09 | Analog Speed Setting Max. Limit | Sets the maximum value of the operation speed by the analog speed setting. | 100 ~ 10000 r/min | 4000 |
| 02-10 | Analog Speed Setting Min. Limit | Sets the minimum value of the operation speed by the analog speed setting. | 60 ~ 10000 r/min | 100 |

<!-- fig doc_id=afs-ss-en page=14 id=p14-f1 kind=waveform -->
[圖] Setting Description
Setting speed
Max. value
(ID: 02-09)
Motor speed
Analog operation command speed offset
(ID: 02-04)
Setting speed
Min. value
(ID: 02-10)
0
Setting voltage
10
External input signal offset
(ID: 02-03)
<!-- /fig -->

Setting Description
Speed = (intput voltage − Analog input OFFSET voltage) × Analog input gain
+ Analog input OFFSET speed

<!-- page 15 -->

## Protect Function (Alarm)

When an alarm occurs, the motor coasts to stop, the ALM-OUT outputs ON and the ALM-LED blinks.
Before resetting an alarm, always remove the cause of the alarm and ensure safety then perform one of the reset operations specified below.

- Set the ALM-RST input “OFF” for more than 0.5 sec then set it to “ON” for more than 0.5 sec then set it to “OFF”.
- Cycle the power. When cycling the power please turn the power off for at least 1 min or till the PWR LED off then turn the power on again.

NOTE Some alarm can only be rest by cycling the power.
NOTE The alarm cannot be reset if the drive operation command is “ON” (e.g. START/STOP input is ON). Please set all the operation command/signal to “OFF” before rest the alarm.

### ALM LED

ALM LED blinks in a cycle when an alarm occurs. The blink time in each cycle is corresponding to the alarm error code.
Example of ALM-LED blinks 2 times in a cycle (error code 2: overload).

<!-- fig doc_id=afs-ss-en page=15 id=p15-f1 kind=waveform -->
[圖] Example of ALM-LED blinks 2 times in a cycle (error code 2: overload).
0.2s
0.2s
1s
<!-- /fig -->

| Error Code (Blinks) | Protect Function | Description |
|---|---|---|
| 1 | Over current | Excessive current has flown through the drive. Could be motor power short or drive power is not enough. |
| 2 | Over load | The load exceeds the rated value has applied to the motor more than the allowed time.<br>(time can be set through parameter) |
| 3 | Motor feedback fault | Motor hall signal bad or not connected. |
| 4 | Over voltage | The input power supply voltage has exceeded the maximum limit. Or the inertia of the load is too large. |
| 5 | Under voltage | The input power supply voltage is under the low limit. Or bad power connection. |
| 6 | Drive overheat | The drive’s heat sink temperature is over maximum limit. |
| 7 | Startup failed | Motor UVW bad connection or motor stuck. |
| 8 | EEP data error | Error in EEPROM data (Can NOT be reset by ALM-RST). |
| 10 | Motor overheat | The motor temperature is too high. Or parameter 01-06 setting incorrect. |
| 12 | Over speed | Motor operation speed is over the parameter 05-03 setting. |
| 13 | Encoder Error | (1) Encoder not connected (Can NOT be reset by ALM-RST).<br>(2) Encoder position overflow. Reset the position with CS command before ALM-RST. |
| 14 | Power On Inhibit | A run command is ON during power on. |
| 15 | External stop | EXT-ERROR input is ON. |
| 20 | Hall sequence fault | The hall sequences no matching the drive’s setting. |
| 21 | Communication error | The parameter setup value exceeds its limit, or the communication command was not supported. |
| 22 | Parameter error | Parameter setup value was incorrect. |

## Revision History

| REV | Date | Remark |
|---|---|---|
| 1.0 | 20190405 | 1st Release |
| 2.0 | 20190801 | Add wide range supply input model AFSD-U400RQ. |
| 2.1 | 20231214 | Minor error modification. |
| 3.0 | 20251101 | Added sub-models AFSD-U500RA and AFSD-U1K0RAE. [手冊不一致：p1 Product List prints AFSDR-U400RQ, AFSDR-U500RA and AFSDR-U1K0RAE]<br>Removed sub-models AFSDR-A500R□ and AFSDR-C500R□. |
