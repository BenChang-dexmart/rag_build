<!-- page 1 -->

SS-01-S0265 (PGNSS-030-1)

EV Series(E02) BLDC Motor Drive Datasheet Model: EV

## 1. Overview

Ver. E NEW

### Description

The EV(E02) Series is a 3-phase BLDC motor drive with electromagnetic brake control and torque limit function. The EV series come with different modes including standard model for hall-sensor equipped BLDC motor speed control and incremental encoder supported model for position control. The drive can be controlled by I/O or communication through RS-485. The operation mode and several settings can be set through communication (RS-232 or RS-485). The drive is protected against over-voltage, under-voltage, over-current, over-heating and feedback signal fault.

### Features

- Electromagnetic Brake Control Output
- Four Quadrant Regenerative Operation
- Programmable I/O Function and Operation Parameters
- Multi-Drive Communication Protocol
- Incremental Encoder Interface (Encoder Model only)
- Programmable Protect Functions (Overload, Over-voltage, Over-speed…)
- RS-485 Communication
- Torque Limit Function

### MODES OF OPERATION

- Speed Control Mode
- Duty Control Mode
- Position Control Mode

### COMMAND SOURCE

- External Analog (0 ~ 5 or 0 ~ 10 VDC)
- External Potentiometer (20 kΩ)
- Internal Potentiometer (VR)
- Digital Indexing
- RS-485/RS-232 Communication

### I/O (Function Programmable)

- 4 Digital Inputs (X1 ~ X4)
- 1 High Speed Digital Input (X5)
- 2 Digital Outputs (Y1 ~ Y2)
- 1 High Speed Digital Output (YH)
- 2 Analog Inputs (A1, A2)
- 2 High Current Outputs (OUT1, OUT2)

### Application

- Automatic Vehicles (AGV)
- General Industry and Automation

### Product Line

| Model | Voltage | Output Power | Max. Peak Output Current | Continuous Output Current | Function | Support Motor Part No. |
|---|---|---|---|---|---|---|
| EVDR-K045CQ | 12 VDC | 200 W[中英版不一致：zh p1 = 24 VDC, 350 W；en p1 = 12 VDC, 200 W (K045CQE is 24 VDC, 350 W)] | 45 A | 22.5 A | Standard Model (hall) | EVM5K150◇□<br>EVM5K200◇□ |
| EVDR-K045CQE | 24 VDC | 350 W | 45 A | 22.5 A | Encoder Model | EVM5K350◇□ |
| EVDR-N045CQ | 48 VDC | 750 W | 45 A | 22.5 A | Standard Model (hall) | EVM5N350◇□<br>EVM5N500◇□ |
| EVDR-N045CQE<br>EVER-N045CQE | 48 VDC | 750 W | 45 A | 22.5 A | Encoder Model | EVM5N750◇□[中英版不一致：zh p1 = K045CQ and K045CQE each: EVM5K150, K200, K350; N045CQ and N045CQE each: EVM5N350, N500, N750；en p1 = K045CQ: K150, K200; K045CQE: K350; N045CQ: N350, N500; N045CQE/EVER: N750] |

### Product Version

| Ver | Mark | Description |
|---|---|---|
| D.00 | D.00 | Support RS-485 Multi-Drive Lite control protocol (Hall model).<br>Digital on voltage decreased from 2.5VDC to 1.6VDC. |
| D.02 | D.02 | All modification from D.00.<br>Internal bus capacitance decreased from 7500uF to 4500uF. |
| E.00 | E.00 | Improve the connector vibration resistance and to simplify the cable wiring.<br>The Encoder model can turn off Overflow protection.<br>Set the EBRAKE input ON, the external electromagnetic brake is locked after the motor stops. (MBRAKE Output=OFF). |
| F.01 | F.01 | Release the EMI CISPR22 Class B compatible model. |

<!-- page 2 -->

### Product Number Code

<!-- fig doc_id=ev-ss-en page=2 id=p2-f1 kind=other -->
[圖] Product Number Code
EVDR - K 045 C Q E
1 2 3 4 5
<!-- /fig -->

| | | |
|---|---|---|
| ① | Series | EVDR : EV Series (E02)<br>EVER: EV Series (E02) CISPR22 Class B compatible model. |
| ② | Power Supply Voltage | K : 24VDC / 12VDC<br>N : 48VDC |
| ③ | Max. Output Current | 045 : 45A |
| ④ | Reserved | - |
| ⑤ | Feedback Model | Blank : Standard (hall)<br>E : Incremental Encoder Supported Model |

## 2. Specifications

| Model / Item | Model / Item | Model / Item | EVDR-K045CQ<br>EVDR-K045CQE / Value | EVDR-K045CQ<br>EVDR-K045CQE / Value | EVDR-N045CQ<br>EVDR-N045CQE / Value |
|---|---|---|---|---|---|
| Rated Output Power | Rated Output Power | W | 350 | 200 | 750 |
| Power Source | DC Supply Rated Voltage | VDC | 24 | 12 | 48 |
| Power Source | Permissible Voltage Range | - | ± 15% | ± 15% | ± 15% |
| Power Source | DC BUS Over Voltage Limit *1 | VDC | 38 | 38 | 62 |
| Power Source | DC BUS Under Voltage Limit *1 | VDC | 18 | 8[中英版不一致：zh p2 = none (only 24 V: 350 W, over 38, under 18 VDC; 48 V: 750 W, 62, 30)；en p2 = extra 12 V column: 200 W, 12 VDC, over-voltage 38, under-voltage 8 VDC] | 30 |
| Max. Peak Output Current *2 | Max. Peak Output Current *2 | A | 45 | 45 | 45 |
| Rated Continuous Output Current (rms) | Rated Continuous Output Current (rms) | A | 22.5 | 22.5 | 22.5 |
| Low Voltage Supply Output (Control Power) *3 | Low Voltage Supply Output (Control Power) *3 | - | +5VDC (For I/O only) | +5VDC (For I/O only) | +5VDC (For I/O only) |
| Internal Bus Capacitance | Internal Bus Capacitance | uF | 7500<br>4500 D.02 | 7500<br>4500 D.02 | 4000<br>3000 D.02[中英版不一致：zh p2 = not listed；en p2 = 24/12 V: 7500 (4500 D.02); 48 V: 4000 (3000 D.02)] |

*1. DC BUS over voltage and under voltage protect can be set between the limit range.

*2. Hardware protection limit.

*3. Only for the drive I/O.

NOTE The power specification is by the drive its self.

### Control Specifications

| Model / Item | Model / Item | EVDR-K045CQ<br>EVDR-N045CQ / Value | EVDR-K045CQE<br>EVDR-N045CQE / Value |
|---|---|---|---|
| Feedback Supported | - | Halls | Incremental encoder |
| Mode of Operation | - | Speed, Duty | Speed, Duty, Position |

### Common Specifications

| Mode of Operation / Item | Speed / Duty / Value | Position / Value |
|---|---|---|
| Digital Inputs | Photocoupler input. Input resistance 6.2kΩ<br>Operated by internal power supply: 5VDC (On voltage <= 0.5 VDC)<br>Connectible external power supply: (use internal 5VDC when supply voltage is 12VDC).<br>EVDR-K045CQ□ 24VDC ± 15% 50mA min. (ON voltage < 2VDC)<br>EVDR-N045CQ□ 30 ~ 53VDC 50mA min. (ON voltage < 2VDC)[中英版不一致：zh p3 = not stated (only high-speed input: < 2VDC)；en p2 = ON voltage < 2VDC for both 24 V and 48 V]<br>SINK / SOURCE input: Supplied through external wiring.<br>Only SINK input can be applied when high speed digital input is in use.<br>Programmable digital input functions for X1 ~ X4<br>[ ]: Default<br>[ START/STOP(FWD) ]、[ CCW/CW(REV) ]、[ FREE ]、STOP-MODE、EBRAKE/ALM-RST、[ ALM-RST ]、M0、M1、M2、EBRAKE、STOP、EXT-ERROR | Photocoupler input. Input resistance 6.2kΩ<br>Operated by internal power supply: 5VDC (On voltage <= 0.5 VDC)<br>Connectible external power supply: (use internal 5VDC when supply voltage is 12VDC).<br>EVDR-K045CQ□ 24VDC ± 15% 50mA min. (ON voltage < 2VDC)<br>EVDR-N045CQ□ 30 ~ 53VDC 50mA min. (ON voltage < 2VDC)<br>SINK / SOURCE input: Supplied through external wiring.<br>Only SINK input can be applied when high speed digital input is in use.<br>Programmable digital input functions for X1 ~ X4<br>[ ]: Default<br>[ START/STOP(FWD) ]、[ CCW/CW(REV) ]、[ FREE ]、STOP-MODE、EBRAKE/ALM-RST、[ ALM-RST ]、M0、M1、M2、EBRAKE、STOP、EXT-ERROR |
| High Speed Digital Inputs | Photocoupler input. Input resistance 6.2kΩ<br>Operated by internal power supply: 5VDC (On voltage <= 0.5 VDC)<br>Connectible external power supply: | Photocoupler input. Input resistance 6.2kΩ<br>Operated by internal power supply: 5VDC (On voltage <= 0.5 VDC)<br>Connectible external power supply: |

<!-- page 3 -->

| Mode of Operation / Item | Speed / Duty / Value | Position / Value |
|---|---|---|
| High Speed Digital Inputs | EVDR-K045CQ□ 24VDC ± 15% 50mA min. (ON voltage < 2VDC)<br>EVDR-N045CQ□ 30 ~ 53VDC 50mA min. (ON voltage < 2VDC)<br>SINK only.<br>Pulse input frequency control: 100 ~ 2kHz ; Pulse input PWM control: 100 ~ 500Hz, 1 ~ 99% duty<br>Programmable digital input functions for X5(XH)<br>[ ]: Default<br>[ PULSE-INPUT ]、START/STOP(FWD)、CCW/CW(REV)、FREE、STOP-MODE、EBRAKE/ALM-RST、ALM-RST、M0、M1、M2、EBRAKE、STOP、EXT-ERROR | EVDR-K045CQ□ 24VDC ± 15% 50mA min. (ON voltage < 2VDC)<br>EVDR-N045CQ□ 30 ~ 53VDC 50mA min. (ON voltage < 2VDC)<br>SINK only.<br>Pulse input frequency control: 100 ~ 2kHz ; Pulse input PWM control: 100 ~ 500Hz, 1 ~ 99% duty<br>Programmable digital input functions for X5(XH)<br>[ ]: Default<br>[ NC ]、START/STOP(FWD)、CCW/CW(REV)、FREE、STOP-MODE、EBRAKE/ALM-RST、ALM-RST、M0、M1、M2、EBRAKE、STOP、EXT-ERROR |
| Digital Outputs | Open-Collector output<br>External power supply: 5 ~ 60 VDC 80mA max.<br>ON voltage: 2.5VDC max (1.6VDC max D.00)<br>SINK / SOURCE output: Supplied through external wiring.<br>Programmable digital output functions for Y1, Y2<br>[ ]: Default<br>SPD-OUT、[ ALM-OUT ]、[ BUSY-OUT ]、VA-OUT、EN-OUT、ALM-PULSE、BUSY-ALM-PULSE、RUN-OUT、DIR-OUT *1、VA-OUT2 *1、VA-EN-OUT *1 | Open-Collector output<br>External power supply: 5 ~ 60 VDC 80mA max.<br>ON voltage: 2.5VDC max (1.6VDC max D.00)<br>SINK / SOURCE output: Supplied through external wiring.<br>Programmable digital output functions for Y1, Y2<br>[ ]: Default<br>SPD-OUT、[ ALM-OUT ]、[ BUSY-OUT ]、VA-OUT、EN-OUT、ALM-PULSE、BUSY-ALM-PULSE、RUN-OUT、DIR-OUT *1、VA-OUT2 *1、VA-EN-OUT *1 |
| High Speed Digital Outputs | Open-Collector output<br>External power supply: 5 ~ 60 VDC 80mA max.<br>ON voltage: 0.8VDC max.<br>SINK only.<br>Programmable digital output functions for YH (SW2-6, SW2-7 setup required)<br>[ ]: Default<br>[ SPD-OUT ]、ALM-OUT、BUSY-OUT、VA-OUT、EN-OUT、ALM-PULSE、BUSY-ALM-PULSE、RUN-OUT、DIR-OUT *1、VA-OUT2 *1、VA-EN-OUT *1 | Open-Collector output<br>External power supply: 5 ~ 60 VDC 80mA max.<br>ON voltage: 0.8VDC max.<br>SINK only.<br>Programmable digital output functions for YH (SW2-6, SW2-7 setup required)<br>[ ]: Default<br>[ SPD-OUT ]、ALM-OUT、BUSY-OUT、VA-OUT、EN-OUT、ALM-PULSE、BUSY-ALM-PULSE、RUN-OUT、DIR-OUT *1、VA-OUT2 *1、VA-EN-OUT *1 |
| Analog Inputs | The input voltage range (0 ~ 5VDC or 0 ~ 10VDC), gain and off set of A1, A2 can be set by parameter. | The input voltage range (0 ~ 5VDC or 0 ~ 10VDC), gain and off set of A1, A2 can be set by parameter. |
| High Current Outputs | Internal Power: 24VDC 2A max.<br>Programmable digital input functions for OUT1, OUT2<br>[ ]: Default<br>[ MBRAKE ]、[ NC ] | Internal Power: 48VDC 2A max.<br>Programmable digital input functions for OUT1, OUT2<br>[ ]: Default<br>[ MBRAKE ]、[ NC ] |
| Brake Function | Regenerative brake。(battery supply power only) | Regenerative brake。(battery supply power only) |
| Protect Function | Over-voltage, Under-voltage, Over-current, Overload, Main circuit overheat, Motor overheat, Feedback sensor error, Over-speed, EERPOM error, Communication error | Over-voltage, Under-voltage, Over-current, Overload, Main circuit overheat, Motor overheat, Feedback sensor error, Over-speed, EERPOM error, Communication error |

*1. Extended function that only support product version C.2 or later version.

### RS-485 Communication Specifications

| Item | Value |
|---|---|
| Communication Protocol | Modbus protocol (Modbus RTU or Modbus ASCII set by switch) |
| Electrical Characteristics | EIA-485. For use of Twisted-pair wire. |
| Transmit/Receive Method | Half-duplex communication. |
| Baud Rate | 9600 bps、19200 bps、38400 bps、57600 bps、115200 bps[中英版不一致：zh p3 = 19200, 38400, 57600, 115200 bps；en p3 = 9600, 19200, 38400, 57600, 115200 bps] |
| Physical Layer (default) | UART can be set by switch(Data: 8-bit、Stop-Bit: 1-bit、Parity: None) |
| Number of Connection Units | 14 units max.[中英版不一致：zh p3 = max 14 (Multi-drive protocol max 4)；en p3 = 14 units max] |

### Speed Control Mode Specifications

| Model / Item | EVDR-K045CQ<br>EVDR-N045CQ / Value | EVDR-K045CQE<br>EVDR-N045CQE / Value |
|---|---|---|
| Speed Control Range *1 | 85 ~ 3500 r/min | 10 ~ 3500 r/min |
| Speed Regulation *2 | ± 0.5 % | ± 0.2 % |
| Speed Setting Method | Select one of the following methods:<br>[ ]: default<br>- Analog: [External analog input A1] or internal analog VR. *3<br>- 8 digital indexing: Operation data No. 0 ~ 7 select by M0, M1, M2.<br>- Pulse input frequency (50 ~ 2kHz)<br>- Pulse input PWM (50 ~ 500Hz, 1 ~ 99% duty)[中英版不一致：zh p2 = pulse 100 ~ 2kHz; PWM 100 ~ 500Hz, 1~99% duty；en p3 = pulse 50 ~ 2kHz; PWM 50 ~ 500Hz, 1~99% duty] | Select one of the following methods:<br>[ ]: default<br>- Analog: [External analog input A1] or internal analog VR. *3<br>- 8 digital indexing: Operation data No. 0 ~ 7 select by M0, M1, M2.<br>- Pulse input frequency (50 ~ 2kHz)<br>- Pulse input PWM (50 ~ 500Hz, 1 ~ 99% duty) |

<!-- page 4 -->

| Model / Item | EVDR-K045CQ<br>EVDR-N045CQ / Value | EVDR-K045CQE<br>EVDR-N045CQE / Value |
|---|---|---|
| Acceleration/Deceleration Time Setting Method | Select one of the following methods:<br>[ ]: default<br>- Analog: External analog input A2 or internal analog VR.<br>- [8 digital indexing: Operation data No. 0 ~ 7 select by M0, M1, M2.] | Select one of the following methods:<br>[ ]: default<br>- Analog: External analog input A2 or internal analog VR.<br>- [8 digital indexing: Operation data No. 0 ~ 7 select by M0, M1, M2.] |
| Acceleration/Deceleration Time | 0.1 ~ 10 s (3000 r/min, no load) | 0.1 ~ 10 s (3000 r/min, no load) |

*1. Other speed control range can be customized.

*2. Operation condition：0 ~ rated torque, rated voltage, 25℃.

*3. The default speed setting method before product version C.2 is internal analog VR.

### Position Control Mode Specifications

| Item | Value |
|---|---|
| Traveling Amount Setting Range | -327,680,000 ~ +327,670,000 step |
| Resolution | Max. 5000 pulse per rev. |
| Speed Setting Range | 2 ~ 3500 r/min[中英版不一致：zh p2 = no range given (speed limit by 8-step digital setting only; 10 ~ 3500 r/min is the encoder model's speed range)；en p4 = 2 ~ 3500 r/min] |
| Operating Mode | Incremental or absolute |
| Position Command Source | Communication RS485 Multi-Drive |
| Speed Setting Method | 8 digital indexing: Operation data No. 0 ~ 7 select by M0, M1, M2. |
| Acceleration/Deceleration Time Setting Method | 8 digital indexing: Operation data No. 0 ~ 7 select by M0, M1, M2. |
| Acceleration/Deceleration Time | 0.1 ~ 10 s (3000 r/min, no load) |

### Torque Limiting Function

| Item | Value |
|---|---|
| Torque Limit Setting Method | Select one of the following methods:<br>[ ]: default<br>- Analog: External analog input A2 or internal analog VR.<br>- [8 digital indexing: Operation data No. 0 ~ 7 select by M0, M1, M2.] |
| Torque Limit Setting Range | 0 ~ 200% Assuming that the rated torque of the motor is 100%)<br>default: 200% |

\* The torque limiting value may cause an error up to maximum of approximately ±20% between the setting value and the generated torque due to the setting speed, power supply voltage and motor cable extension length.

### General Specifications

| Item | Item | Value |
|---|---|---|
| Operating Environment | Ambient Temperature | 0℃ ~ +40℃ (*External cooling is required when the environment temperature is higher than 40℃) |
| Operating Environment | Ambient Humidity | < 85 % RH (non-condensing) |

<!-- page 5 -->

## 3. Mounting Dimension (Unit: mm)

The EV series drive can be installed as “horizontal” or “vertical” by mounting the flank in different way.

Please refer to the difference description of E.00 in p.19

- Vertical Installation
- Horizontal Installation

<!-- fig doc_id=ev-ss-en page=5 id=p5-f1 kind=dimension -->
[圖] 3. Mounting Dimension (Unit: mm)

| Dimension | Value |
|---|---|
| [判讀] overall width | 176.50 |
|  | 3.10 |
| [判讀] body width | 145.70 |
|  | 2.00 max. |
| [判讀] body depth | 102.80 |
| [判讀] connector protrusion | (27.80) |
|  | (6.00) |
| [判讀] mounting hole pitch | 167.20 ±0.30 |
| [判讀] mounting slot width | Ø 6.00 |
| [判讀] overall height | 45.50 |
| [判讀] edge distance | 22.50 ±0.20 |

Horizontal Installation

| Dimension | Value |
|---|---|
| [判讀] overall width | 176.50 |
|  | 2.00 max. |
| [判讀] mounting hole pitch | 167.20 ±0.30 |
| [判讀] body width | 145.70 |
| [判讀] edge distance | 49.30 ±0.30 |
| [判讀] body depth | 102.80 |
| [判讀] mounting slot width | Ø 6.00 |
| [判讀] connector protrusion | (27.80) |
|  | (6.00) |
| [判讀] overall height | 45.50 |

<!-- /fig -->

<!-- page 6 -->

## 4. Interface

Please refer to the difference description of E.00 in p.20

<!-- fig doc_id=ev-ss-en page=6 id=p6-f1 kind=other -->
[圖] 4. Interface
Protective Earth Terminals
VR Internal Potentiometer
SW2 Set Switch
CN5 IO Signal Connector
LED
CN6 Feedback Connector
SW1 ID Setup
CN1 Motor Connector
CN2 MBrake Connector
CN3 Power Connector
CN4 Communication Connector
<!-- /fig -->

### SW1 RS-485 Slave ID Setup

| SW1 | RS-485 Salve ID |
|---|---|
| 0 | Broadcast |
| 1 | 1 |
| 2 | 2 |
| 3 | 3 |
| 4 | 4 |
| 5 | 5 |
| 6 | 6 |
| 7 | 7 |
| 8 | 8 |
| 9 | 9 |
| A | 10 |
| B | 11 |
| C | 12 |
| D | 13 |
| E | 14 |
| F | 15 |

### SW2 IO and Communication Set Switch

| No. | Function | Description |
|---|---|---|
| SW2-1 | RS-485 Communication Baud-rate | RS-485 baud-rate list<br>SW2-3 SW2-2 SW2-1 RS-485 Baud-rate (bps)<br>OFF OFF OFF 9600<br>OFF OFF ON 19200<br>OFF ON OFF 38400<br>OFF ON ON 57600<br>ON OFF OFF 115200 |
| SW2-2 | RS-485 Communication Baud-rate | RS-485 baud-rate list<br>SW2-3 SW2-2 SW2-1 RS-485 Baud-rate (bps)<br>OFF OFF OFF 9600<br>OFF OFF ON 19200<br>OFF ON OFF 38400<br>OFF ON ON 57600<br>ON OFF OFF 115200 |
| SW2-3 | RS-485 Communication Baud-rate | RS-485 baud-rate list<br>SW2-3 SW2-2 SW2-1 RS-485 Baud-rate (bps)<br>OFF OFF OFF 9600<br>OFF OFF ON 19200<br>OFF ON OFF 38400<br>OFF ON ON 57600<br>ON OFF OFF 115200 |
| SW2-4 | RS-485 Termination Resistor (120Ω) | ON : Termination resistor enabled.<br>OFF : Termination resistor disabled. |
| SW2-5 | Protocol | ON : Modbus ASCII<br>OFF : Modbus RTU |
| SW2-6 | YH Output Function | YH output function list<br>SW2-7 SW2-6 YH Function<br>OFF ON Hall SPD-OUT (Standard Model only)<br>ON OFF ENC-A Output (Encoder Model only) |
| SW2-7 | YH Output Function | YH output function list<br>SW2-7 SW2-6 YH Function<br>OFF ON Hall SPD-OUT (Standard Model only)<br>ON OFF ENC-A Output (Encoder Model only) |
| SW2-8 | Digital Input Power Setting | ON : Operating by Built-in 5V. (SINK)<br>OFF : Operating by external power supply |

### VR Internal Potentiometer

The function of VR can be set by parameter. The default function is speed setting.

| Function | CW | CCW |
|---|---|---|
| Operation data setting<br>[ Speed setting ] | Set value increase<br>[ Speed increase ] | Set value decrease<br>[ Speed decrease ] |

### LED

| Name | Function | Description |
|---|---|---|
| STA | RS-485 Communication | ON: Communication normal. |

<!-- page 7 -->

| Name | Function | Description |
|---|---|---|
| STA<br>(Orange) | RS-485 Communication Status | Blink: Communication error (baud-rate, protocol or other problem).<br>OFF: No signal (not connected). |
| ALM<br>(Red) | Alarm LED | ON: Drive in WAIT status or the main power (B+) is not connected.<br>Blink: Alarm occurs. The type of alarm can be confirmed by the blink count.<br>OFF: Normal |
| PWR<br>(Green) | Power LED | ON: DC main power supply is on.<br>OFF: DC main power supply is off. |

### CN1 Motor Connector

| Pin | Name | Description | I/O | Connector |
|---|---|---|---|---|
| 1 | U | Motor U | O | Connector Info.: 3-pin (female), 7.62mm pitch<br>Mating Connector: 3-pin (male), 7.62mm pitch |
| 2 | V | Motor V | O | Connector Info.: 3-pin (female), 7.62mm pitch<br>Mating Connector: 3-pin (male), 7.62mm pitch |
| 3 | W | Motor W | O | Connector Info.: 3-pin (female), 7.62mm pitch<br>Mating Connector: 3-pin (male), 7.62mm pitch |

<!-- fig doc_id=ev-ss-en page=7 id=p7-f1 kind=wiring -->
[圖] CN1 Motor Connector

| Pin | Signal |
|---|---|
| 1 |  |
| 2 |  |
| 3 |  |

<!-- /fig -->

### CN2 MBrake Connector

| Pin | Name | Description | I/O | Connector |
|---|---|---|---|---|
| 1 | OUT1- (MB)- | High current Output 1- (Electromagnetic Brake-) | O | Connector Info.: 4-pin (male), 3.00mm pitch<br>Mating Connector:4-pin (female), 3.00mm pitch [Optional] |
| 2 | OUT2- | High current Output 2- | O | Connector Info.: 4-pin (male), 3.00mm pitch<br>Mating Connector:4-pin (female), 3.00mm pitch [Optional] |
| 3 | OUT1+ (MB+) | High current Output 1+ (Electromagnetic Brake+) | O | Connector Info.: 4-pin (male), 3.00mm pitch<br>Mating Connector:4-pin (female), 3.00mm pitch [Optional] |
| 4 | OUT2+ | High current Output 2+ | O | Connector Info.: 4-pin (male), 3.00mm pitch<br>Mating Connector:4-pin (female), 3.00mm pitch [Optional] |

<!-- fig doc_id=ev-ss-en page=7 id=p7-f2 kind=wiring -->
[圖] CN2 MBrake Connector

| Pin | Signal |
|---|---|
| 1 | MB - / OUT1 - |
| 2 | OUT2 - |
| 3 | MB + / OUT1 + |
| 4 | OUT2 + |

<!-- /fig -->

### CN3 Power Connector

| Pin | Name | Description | I/O | Connector |
|---|---|---|---|---|
| 1 | DC+ | Control power supply input (Reference to B-) | I | Connector Info.: 3-pin (male), 7.62mm pitch<br>Mating Connector: 3-pin (female), 7.62mm pitch |
| 2 | B+ | Main power supply input (Reference to B-) | I | Connector Info.: 3-pin (male), 7.62mm pitch<br>Mating Connector: 3-pin (female), 7.62mm pitch |
| 3 | B- | Power ground | PGND | Connector Info.: 3-pin (male), 7.62mm pitch<br>Mating Connector: 3-pin (female), 7.62mm pitch |

<!-- fig doc_id=ev-ss-en page=7 id=p7-f3 kind=wiring -->
[圖] CN3 Power Connector

| Pin | Signal |
|---|---|
| 1 |  |
| 2 |  |
| 3 |  |

<!-- /fig -->

### CN4 Communication Connector

| Pin | Name | Description | I/O | Connector |
|---|---|---|---|---|
| 1 | N.C. | Reserved. | - | Connector Info.: 9-pin (female), D-sub<br>Mating Connector: 9-pin (male), D-sub [Optional] |
| 2 | RS232_TXD | Drive RS232 RXD[手冊不一致：description and signal direction appear reversed] | O | Connector Info.: 9-pin (female), D-sub<br>Mating Connector: 9-pin (male), D-sub [Optional] |
| 3 | RS232_RXD | Drive RS232 TXD[中英版不一致：zh p6 = pin 2 RS232_TXD = drive TXD; pin 3 RS232_RXD = drive RXD；en p7 = pin 2 = "Drive RS232 RXD"; pin 3 = "Drive RS232 TXD"][手冊不一致：description and signal direction appear reversed] | I | Connector Info.: 9-pin (female), D-sub<br>Mating Connector: 9-pin (male), D-sub [Optional] |
| 4 | N.C. | Reserved. | - | Connector Info.: 9-pin (female), D-sub<br>Mating Connector: 9-pin (male), D-sub [Optional] |
| 5 | GND | Signal ground. | SGND | Connector Info.: 9-pin (female), D-sub<br>Mating Connector: 9-pin (male), D-sub [Optional] |
| 6 | RS485_TR+ | RS-485 (+) | IO | Connector Info.: 9-pin (female), D-sub<br>Mating Connector: 9-pin (male), D-sub [Optional] |
| 7 | N.C. | Reserved. | - | Connector Info.: 9-pin (female), D-sub<br>Mating Connector: 9-pin (male), D-sub [Optional] |
| 8 | RS485_TR- | RS-485 (-) | IO | Connector Info.: 9-pin (female), D-sub<br>Mating Connector: 9-pin (male), D-sub [Optional] |
| 9 | N.C. | Reserved. | - | Connector Info.: 9-pin (female), D-sub<br>Mating Connector: 9-pin (male), D-sub [Optional] |

<!-- fig doc_id=ev-ss-en page=7 id=p7-f4 kind=wiring -->
[圖] CN4 Communication Connector

| Pin | Signal |
|---|---|
| 1 | NC |
| 2 | TXD |
| 3 | RXD |
| 4 | NC |
| 5 | GND |
| 6 | TR+ |
| 7 | NC |
| 8 | TR- |
| 9 | NC |

<!-- /fig -->

NOTE It is recommended to use shielded twisted pair (STP) cable for noise problems.

<!-- page 8 -->

### CN5 IO Signal Connector

| Pin | Name | Description | I/O | Default Function |
|---|---|---|---|---|
| 1 | X1 | Digital input | I | START/STOP (FWD) |
| 2 | X2 | Digital input | I | CCW/CW (REV) |
| 3 | X3 | Digital input | I | FREE |
| 4 | X4 | Digital input | I | ALM-RST |
| 5 | X5 (XH) | High speed digital input | I | M0 |
| 6 | IN-COM | Digital input common | ICOM | - |
| 7 | GND | IO signal ground | SGND | - |
| 8 | YH | High speed digital output | O | SPD-OUT |
| 9 | Y1+ | Digital output Y1 | O | BUSY-OUT |
| 10 | Y1- | Digital output Y1 | O | BUSY-OUT |
| 11 | VH | +5V control power (For analog input potentiometer use only) | SP | - |
| 12 | A1 | Analog input A1 | I | External analog speed setting. (speed control mode) |
| 13 | A2 | Analog input A2 | I | - |
| 14 | Y2+ | Digital output Y2 | O | ALM-OUT |
| 15 | Y2- | Digital output Y2 | O | ALM-OUT |

#### Connector

Connector Info.: 15-pin (female), high-density, D-sub

Mating Connector: 15-pin (male), high-density, D-sub [Optional]

<!-- fig doc_id=ev-ss-en page=8 id=p8-f1 kind=wiring -->
[圖] CN5 IO Signal Connector

| Pin | Signal |
|---|---|
| 1 | X1 |
| 2 | X2 |
| 3 | X3 |
| 4 | X4 |
| 5 | X5 / XH |
| 6 | IN-COM |
| 7 | GND |
| 8 | YH |
| 9 | Y1+ |
| 10 | Y1- |
| 11 | VH |
| 12 | A1 |
| 13 | A2 |
| 14 | Y2+ |
| 15 | Y2- |

<!-- /fig -->

NOTE It is recommended to use shielded twisted pair (STP) cable for noise problems.

### CN6 Feedback Connector

| Pin | Name | Description | I/O | Connector |
|---|---|---|---|---|
| 1 | N.C. | Reserved. | - | Connector Info.: 12-pin (male), 3.00mm pitch<br>Mating Connector: 12-pin (female), 3.00mm pitch [Optional] |
| 2 | MOT-OT- | Motor over temperature - (signal ground) | SGND | Connector Info.: 12-pin (male), 3.00mm pitch<br>Mating Connector: 12-pin (female), 3.00mm pitch [Optional] |
| 3 | ENC-Z+ | Differential encoder index input Z+ | I | Connector Info.: 12-pin (male), 3.00mm pitch<br>Mating Connector: 12-pin (female), 3.00mm pitch [Optional] |
| 4 | ENC-B+ | Differential encoder channel B+ | I | Connector Info.: 12-pin (male), 3.00mm pitch<br>Mating Connector: 12-pin (female), 3.00mm pitch [Optional] |
| 5 | ENA-A+[手冊不一致：table and figure names differ] | Differential encoder channel A+ | I | Connector Info.: 12-pin (male), 3.00mm pitch<br>Mating Connector: 12-pin (female), 3.00mm pitch [Optional] |
| 6 | GND | Signal ground | SGND | Connector Info.: 12-pin (male), 3.00mm pitch<br>Mating Connector: 12-pin (female), 3.00mm pitch [Optional] |
| 7 | N.C. | Reserved. | - | Connector Info.: 12-pin (male), 3.00mm pitch<br>Mating Connector: 12-pin (female), 3.00mm pitch [Optional] |
| 8 | MOT-OT+ | Motor over temperature + | I | Connector Info.: 12-pin (male), 3.00mm pitch<br>Mating Connector: 12-pin (female), 3.00mm pitch [Optional] |
| 9 | ENC-Z- / HW *1 | Differential encoder index input Z- / Motor Hall W(S3) | I | Connector Info.: 12-pin (male), 3.00mm pitch<br>Mating Connector: 12-pin (female), 3.00mm pitch [Optional] |
| 10 | ENC-B- / HV *1 | Differential encoder channel B- / Motor Hall V(S2) | I | Connector Info.: 12-pin (male), 3.00mm pitch<br>Mating Connector: 12-pin (female), 3.00mm pitch [Optional] |
| 11 | ENC-A- / HU *1 | Differential encoder channel A- / Motor Hall U(S1) | I | Connector Info.: 12-pin (male), 3.00mm pitch<br>Mating Connector: 12-pin (female), 3.00mm pitch [Optional] |
| 12 | 5V-OUT | +5V encoder/hall supply output | SP | Connector Info.: 12-pin (male), 3.00mm pitch<br>Mating Connector: 12-pin (female), 3.00mm pitch [Optional] |

<!-- fig doc_id=ev-ss-en page=8 id=p8-f2 kind=wiring -->
[圖] CN6 Feedback Connector

| Pin | Signal |
|---|---|
| 1 | NC |
| 2 | MOT-OT- |
| 3 | ENC-Z+ |
| 4 | ENC-B+ |
| 5 | ENC-A+[手冊不一致：table and figure names differ] |
| 6 | GND |
| 7 | NC |
| 8 | MOT-OT+ |
| 9 | ENC-Z- (HW) |
| 10 | ENC-B- (HV) |
| 11 | ENC-A- (HU) |
| 12 | 5V-OUT |

<!-- /fig -->

*1. Only EVDR-K045CQ, EVDR-N045CQ support Hall input.

<!-- page 9 -->

## 5. Connection Diagram

- Connection Example

Please refer to the difference description of E.00 in p.22

<!-- fig doc_id=ev-ss-en page=9 id=p9-f1 kind=wiring -->
[圖] Connection Example

| Connection | Target |
|---|---|
| I/O Signal | Connect to CN5 |
| Communication (RS485/RS232) | Connect to CN4 |
| Main Power Supply / Control Power Supply | Connect to CN3 |
| MBrake Connector | Connect to CN2 |
| Motor Power | Connect to CN1 |
| Feedback | Connect to CN6 |
| PE |  |

<!-- /fig -->

<!-- page 10 -->

- Sink logic. Digital input with built-in power (Low active)

Please set the SW2-8 to ON.

<!-- fig doc_id=ev-ss-en page=10 id=p10-f1 kind=wiring -->
[圖] Sink logic. Digital input with built-in power (Low active)

| Connector | Pin | Signal | Parts and ratings |
|---|---|---|---|
| SW2 | 8 | ON | SW2 Setting; SW2-8:ON |
| CN3 | 1 | DC+ |  |
| CN3 | 2 | B+ | Power Fuse; Current Rating: 30A |
| CN3 | 3 | B- |  |
| CN2 | 1 | OUT- [MBRAKE] | EM Brake |
| CN2 | 2 |  |  |
| CN2 | 3 | OUT+ [MBRAKE] | EM Brake |
| CN2 | 4 |  |  |
| CN1 | 1 | U (Red) | Motor |
| CN1 | 2 | V (White) | Motor |
| CN1 | 3 | W (Black) | Motor |
| CN6 |  |  | Feedback Connector |
| CN4 | 6 | RS485_TR+ | External Communication Device - RS 485 |
| CN4 | 8 | RS485_TR- | External Communication Device - RS 485 |
| CN4 | 5 | GND | External Communication Device - RS 485 |
| CN4 | 2 | RS232_TXD | External Communication Device - RS 232; RXD |
| CN4 | 3 | RS232_RXD | External Communication Device - RS 232; TXD |
| CN4 | 5 | GND | External Communication Device - RS 232; GND |
| CN5 | 1 | X1 [START/STOP] |  |
| CN5 | 2 | X2 [CCW/CW] |  |
| CN5 | 3 | X3 [FREE] |  |
| CN5 | 4 | X4 [ALM-RST] |  |
| CN5 | 5 | X5/XH [M0] |  |
| CN5 | 6 | IN-COM | ＊ - IN COM is not used when the inputs are using the internal 5V. |
| CN5 | 7 | GND | 0V |
| CN5 | 8 | YH [SPD-OUT / ENC-A] | R2 *1; 5 - 60 VDC 80 mA max |
| CN5 | 9 | Y1+ [BUSY-OUT] | R1 *1; 5 - 60 VDC 80 mA max |
| CN5 | 10 | Y1- |  |
| CN5 | 11 | VH | +5VDC; 20.0kΩ B Type ¼W; External 0 - 10 VDC; Speed adjustment |
| CN5 | 12 | A1 | 20.0kΩ B Type ¼W; External 0 - 10 VDC; Speed adjustment |
| CN5 | 13 | A2 | 20.0kΩ B Type ¼W; External 0 - 10 VDC; Torque limit adjustment |
| CN5 | 14 | Y2+ [ALM-OUT] | R1 *1 |
| CN5 | 15 | Y2- |  |
| CN5 | 7 | GND | 0V |

Driver

Main Circuit

DC Power Supply

Speed adjustment

Torque limit adjustment

Communication Device

COMM Connector

Feedback Connector

<!-- /fig -->

<!-- page 11 -->

- Source logic. Digital input with external power (Low active)

Please set the SW2-8 to OFF.

When using 12VDC supply please reference to Page 10, sink logic connection.

<!-- fig doc_id=ev-ss-en page=11 id=p11-f1 kind=wiring -->
[圖] Source logic. Digital input with external power (Low active)

| Connector | Pin | Signal | Parts and ratings |
|---|---|---|---|
| SW2 | 8 | OFF | SW2 Setting; SW2-8:OFF |
| CN3 | 1 | DC+ |  |
| CN3 | 2 | B+ | Power Fuse; Current Rating:30A |
| CN3 | 3 | B- |  |
| CN2 | 1 | OUT- [MBRAKE] | EM Brake |
| CN2 | 2 |  |  |
| CN2 | 3 | OUT+ [MBRAKE] | EM Brake |
| CN2 | 4 |  |  |
| CN1 | 1 | U(Red) | Motor |
| CN1 | 2 | V (White) | Motor |
| CN1 | 3 | W (Black) | Motor |
| CN6 |  |  | Feedback Connector |
| CN4 | 6 | RS485_TR+ | External Communication Device - RS 485 |
| CN4 | 8 | RS485_TR- | External Communication Device - RS 485 |
| CN4 | 5 | GND | External Communication Device - RS 485 |
| CN4 | 2 | RS232_TXD | External Communication Device - RS 232; RXD |
| CN4 | 3 | RS232_RXD | External Communication Device - RS 232; TXD |
| CN4 | 5 | GND | External Communication Device - RS 232; GND |
| CN5 | 1 | X1 [START/STOP] | 6.2kΩ |
| CN5 | 2 | X2 [CCW/CW] | 24VDC： 20 - 27 VDC; 48VDC： 30 - 53 VDC |
| CN5 | 3 | X3 [FREE] | 24VDC： 20 - 27 VDC; 48VDC： 30 - 53 VDC |
| CN5 | 4 | X4 [ALM-RST] | 24VDC： 20 - 27 VDC; 48VDC： 30 - 53 VDC |
| CN5 | 5 | X5/XH [M0] | ＊XH can only be connected in sink logic |
| CN5 | 6 | IN-COM |  |
| CN5 | 7 | GND | 0V |
| CN5 | 8 | YH [SPD-OUT / ENC-A] | R2 *1; 5 - 60 VDC 80 mA max |
| CN5 | 9 | Y1+ [BUSY-OUT] |  |
| CN5 | 10 | Y1- | R1 *1; 5 - 60 VDC 80 mA max |
| CN5 | 14 | Y2+ [ALM-OUT] |  |
| CN5 | 15 | Y2- | R1 *1 |
| CN5 | 11 | VH | +5VDC; 20.0kΩ B Type ¼W; External 0 - 10 VDC; Speed adjustment |
| CN5 | 12 | A1 | 20.0kΩ B Type ¼W; External 0 - 10 VDC; Speed adjustment |
| CN5 | 13 | A2 | 20.0kΩ B Type ¼W; External 0 - 10 VDC; Torque limit adjustment |
| CN5 | 7 | GND | 0V |

Driver

Main Circuit

DC Power Supply

Speed adjustment

Torque limit adjustment

COMM Connector

Feedback Connector

<!-- /fig -->

<!-- page 12 -->

## 6. Functions

NOTE Reference to user manual for detailed information about position control mode and other extension functions.

### Digital Input Functions

The activate logic level (ON status) of each digital input can be set to closed circuit or open circuit by parameter.

| No. | Name | Description | Setting / ON | Setting / OFF |
|---|---|---|---|---|
| 0 | NC | Not used. Or Pulse input function of HX1. | - | - |
| 1 | START/STOP<br>(SC Mode) | SC mode:<br>The motor rotates in the direction set by CCW/CW input when the START/STOP input is ON.<br>The motor stops when the START/STOP input is OFF.<br>Select how the motor should stop by the STOP-MODE input.<br>CC mode:<br>The motor rotates in the CW direction when the FWD input is ON.<br>The motor rotates in the CCW direction when the REV input is ON.<br>If the FWD and REV inputs are turned ON simultaneously, the motor stops if the parameter 08-07 was set to 1.<br>Select how the motor should stop by the STOP-MODE input. | Operation | Stop |
| 1 | FWD<br>(CC Mode) | SC mode:<br>The motor rotates in the direction set by CCW/CW input when the START/STOP input is ON.<br>The motor stops when the START/STOP input is OFF.<br>Select how the motor should stop by the STOP-MODE input.<br>CC mode:<br>The motor rotates in the CW direction when the FWD input is ON.<br>The motor rotates in the CCW direction when the REV input is ON.<br>If the FWD and REV inputs are turned ON simultaneously, the motor stops if the parameter 08-07 was set to 1.<br>Select how the motor should stop by the STOP-MODE input. | CW Operation | Stop |
| 2 | CCW/CW<br>(SC Mode) | SC mode:<br>The motor rotates in the direction set by CCW/CW input when the START/STOP input is ON.<br>The motor stops when the START/STOP input is OFF.<br>Select how the motor should stop by the STOP-MODE input.<br>CC mode:<br>The motor rotates in the CW direction when the FWD input is ON.<br>The motor rotates in the CCW direction when the REV input is ON.<br>If the FWD and REV inputs are turned ON simultaneously, the motor stops if the parameter 08-07 was set to 1.<br>Select how the motor should stop by the STOP-MODE input. | Rotating Direction Set to CCW | Rotating Direction Set to CW |
| 2 | REV<br>(CC Mode) | SC mode:<br>The motor rotates in the direction set by CCW/CW input when the START/STOP input is ON.<br>The motor stops when the START/STOP input is OFF.<br>Select how the motor should stop by the STOP-MODE input.<br>CC mode:<br>The motor rotates in the CW direction when the FWD input is ON.<br>The motor rotates in the CCW direction when the REV input is ON.<br>If the FWD and REV inputs are turned ON simultaneously, the motor stops if the parameter 08-07 was set to 1.<br>Select how the motor should stop by the STOP-MODE input. | CCW Operation | Stop |
| 5 | FREE | When FREE is activated the drive will cut off the power to the motor for the motor to coast to stop.<br>The electromagnetic brake will release when FREE input is ON. | FREE activate (MBRAKE OFF) | FREE deactivate |
| 6 | STOP-MODE | Set how the motor stops:<br>The motor stops instantaneously when STOP-MODE input is ON.<br>The motor stops by the rate of deceleration time setting when STOP-MODE input is OFF. | Instantaneous Stop | Decelerate Stop |
| 7 | EBRAKE/ALM-RST | The function of BRAKE/ALM-RST input is the same as EBRAKE input when the drive is in normal operation.<br>When an alarm generates, the function of EBRAKE/ALM-RST input becomes the same as ALM-RST input. | - | - |
| 8 | ALM-RST | Resets the alarm:<br>Turn the ALM-RST input OFF for more than 0.5 sec then turn it to ON for more than 0.5 sec then turn it OFF to reset the alarm.<br>The alarm cannot be reset If the drive operation command is ON (etc. START/STOP input is ON). | - | - |
| 10 | M0 | Operation data No. indexing select bit 0. | M0 ON | M0 OFF |
| 11 | M1 | Operation data No. indexing select bit 1. | M1 ON | M1 OFF |
| 12 | M2 | Operation data No. indexing select bit 2. | M2 ON | M2 OFF |
| 13 | EBRAKE | Emergency Brake:<br>Set the EBRAKE input ON while the motor is running will make the motor stop instantaneously.<br>When the EBRAKE input is ON, the motor operation is disabled.<br>To start motor operation, please set the EBRAKE input OFF.<br>E.00 Set the EBRAKE input ON, the external electromagnetic brake is locked after the motor stops. (MBRAKE Output=OFF). | Instantaneous Stop /Motor Operation Disabled | Motor Operation Normal |
| 14 | SERVO-ON | When SERVO-ON input is OFF, the drive cut off the power to the motor. The drive state become WAIT. | SERVO ON | WAIT / SERVO-OFF |
| 17 | STOP | When the STOP input is ON, the motor stops.<br>Select how the motor should stop by the STOP-MODE input. | Stop | Motor Operation Normal |
| 21 | EXT-ERROR | When the EXT-ERROR input it ON, the External stop alarm activates. | External Stop Alarm Activates | External Stop Alarm Can Be Reset |

<!-- page 13 -->

### Multi-Speed Setting (Digital Indexing)

Desired operation data No. can be selected by a combination of ON/OFF status of the M0, M1, M2 inputs.

Operation data including speed, ACC/DEC time and torque limit.

| Operation data No. | M2 | M1 | M0 |
|---|---|---|---|
| 0 | OFF | OFF | OFF |
| 1 | OFF | OFF | ON |
| 2 | OFF | ON | OFF |
| 3 | OFF | ON | ON |
| 4 | ON | OFF | OFF |
| 5 | ON | OFF | ON |
| 6 | ON | ON | OFF |
| 7 | ON | ON | ON |

### Digital Output Functions

The activate logic level (ON status) of each digital output can be set to closed circuit or open circuit by parameter.

| No. | Name | Description |
|---|---|---|
| 0 | NC | Not used. |
| 1 | SPD-OUT | Motor speed pulse output. The drive sends the pulse out signal at a rate of 12 pulses per revolution for an 8 poles motor (6 pulses for a 4 poles motor and so on). |
| 2 | ALM-OUT | The ALM-OUT output is ON when an alarm has generated. |
| 3 | BUSY-OUT | The BUSY-OUT is ON while the drive is providing power to the motor even if the motor is not rotating. |
| 4 | VA-OUT | The VA-OUT is ON when the motor rotating speed is in the set value. |
| 5 | EN-OUT | The EN-OUT is ON when the motor rotating speed is over the set value. |
| 6 | ALM-PULSE | The ALM-PULSE generates pulse signals depends on the alarm code when an alarm has generated. |
| 7 | BUSY-ALM-PULSE | The function of BUSY-ALM-PULSE output is the same as BUSY-OUT output when normal operation.<br>The function of BUSY-ALM-PULSE output is the same as ALM-PULSE when an alarm has generated. |
| 11 | RUN-OUT | The RUN-OUT is ON while the motor is in operation. |
| 12 | DIR-OUT * | The DIR-OUT is OFF while the motor is in CW operation. The DIR-OUT is ON while the motor is in CCW operation.[中英版不一致：zh p8 = ON = motor CW, OFF = CCW；en p13 = OFF in CW, ON in CCW] |
| 15 | VA-OUT2 * | The VA-OUT2 is OFF when the motor is not rotating. The VA-OUT2 is ON when the motor rotating speed is in the set value. |
| 16 | VA-EN-OUT * | When motor is in operation the function of VA-EN-OUT is the same as VA-OUT. After any stop command:<br>When the motor rotating speed is under the set value of EN-OUT speed, the VA-EN-OUT is OFF.<br>When the motor rotating speed is over the set value of EN-OUT speed, the function of VA-EN-OUT is the same as VA-OUT. |

\* Extended function that only support product version C.2 or later version.

### High Current Output Functions

| No. | Name | Description |
|---|---|---|
| 13 | PARK-BRAKE / MBRAKE | Motor electromagnetic brake control output. |

### Speed Control Mode

Control motor operation by direct IO or NET-IO. The operation data can be set are speed, ACC/DEC time, torque limit.

#### Motor Speed Setting

The speed setting method can be set by 「Operation Data Command Source」parameter(02-03).

| Setting Method | Operation Data Command Source (02-03) | Description |
|---|---|---|
| Internal Potentiometer VR (Default) | 0[中英版不一致：zh p9 = external analog A1 (default); p2 table also brackets external pot/DC as default；en p13 = table marks "Internal Potentiometer VR (Default)", 02-03 = 0; External Analog A1 = 4] | Turning the internal potentiometer VR by an insulated screwdrive in the clockwise direction will increase the speed.<br>The ACC/DEC time, torque limit can be set by operation data No. |

<!-- fig doc_id=ev-ss-en page=13 id=p13-f1 kind=other -->
[圖] Internal Potentiometer ( VR )
<!-- /fig -->

<!-- page 14 -->

| Setting Method | Operation Data Command Source (02-03) | Description |
|---|---|---|
| External Analog A1 | 4 | Set the speed using the external DC voltage through external analog input A1.<br>he ACC/DEC time, torque limit can be set by operation data No. |

<!-- fig doc_id=ev-ss-en page=14 id=p14-f1 kind=wiring -->
[圖] External Analog A1

| Pin | Signal |
|---|---|
| 12 | A1 |
| 7 | GND |

External DC Power Supply

0 ~ 5 VDC or 0 ~ 10 VDC

1 mA min.

Driver

CN5

<!-- /fig -->

When using the external analog input A1 to set the speed, the slope of the speed command or offset can be changed by setting the gain or offset parameter.

| ID | Name | Description | Setting Range | Default |
|---|---|---|---|---|
| 02-04 | Analog Input Voltage | Set the voltage range of external voltage input | 0: 0 ~ 5 VDC<br>1: 0 ~ 10 VDC | 0 |
| 02-05 | Analog Input Gain | Sets the speed command per 1 VDC of the input voltage by the analog input. | 0 ~ 10000 r/min perV | 708 |
| 02-06 | Analog Input OFFSET Voltage | Set the offset of the speed command input voltage. | 0 ~ 200 (1=0.01 VDC) | 10 |
| 02-07 | Analog Input OFFSET Speed | Set the offset of the speed command speed. | 0 ~ 10000 r/min | 85 |
| 03-01 | Analog Speed Setting Max. Limit | Sets the maximum value of the operation speed by the analog speed setting. | 100 ~ 10000 r/min | 3600 |
| 03-02 | Analog Speed Setting Min. Limit | Sets the minimum value of the operation speed by the analog speed setting. | 1 ~ 10000 r/min ENC<br>60 ~ 10000 r/min Hall | 85 |

<!-- fig doc_id=ev-ss-en page=14 id=p14-f2 kind=waveform -->
[圖] Analog setting speed Max. value (ID: 03-01)

Motor speed

Analog setting speed Min. value (ID: 03-02)

Analog operation command speed offset (ID: 02-07)

Setting voltage

Analog operation command voltage offset (ID: 02-06)

0

10
<!-- /fig -->

### Setting Description

Target Speed = (Input Voltage − Analog Input OFFSET Voltage)

× Analog Input Gain + Analog Input OFFSET Speed

<!-- page 15 -->

### Protect Function (Alarm)

When an alarm generates, the motor coast to stop, the ALM-OUT will turn ON and the ALM-LED blinks.

Before resetting an alarm, always remove the cause of the alarm and ensure safety, and perform one of the reset operations specified below.

- Turn the ALM-RST input OFF for more than 0.5 sec then turn it to ON for more than 0.5 sec then turn it OFF.
- Cycle the power. When cycling the power please turn the power off for at least 1 min or till the PWR LED off[中英版不一致：zh p10 = at least 30 s or until PWR LED off；en p15 = at least 1 min or until PWR LED off] then turn the power on again.

NOTE Some alarms can only be reset by cycling the power.

NOTE The alarm cannot be reset If the drive operation command is ON (etc. START/STOP input is ON). Please turn all the operation command to OFF before reset the alarm.

#### ALM LED

When an alarm generates, the ALM LED blinks. The type of alarm can be confirmed by the blink count of ALM LED.

| LED Blink | Alarm Code | Protect Function | Description |
|---|---|---|---|
| Blink 1 time | 1 | Over current | Excessive current has flown through the drive. Or the load exceeds the rated value has applied to the motor more than 5 sec.[中英版不一致：zh p10 = no 5 s figure；en p15 = adds: load over rated for more than 5 sec] (the time allowed for the load exceeds the rated value could be different depends on the parameter setup.) |
| Blink 2 times | 2 | Over load | The load exceeds the rated value has applied to the motor more than 5 sec. (the time allowed for the load exceeds the rated value could be different depends on the parameter setup.) |
| Blink 3 times | 3 | Motor feedback fault | The hall sensor or encoder wiring is bad or not connected. |
| Blink 4 times | 4 | Over voltage | The input power supply voltage has exceeded the maximum Limit of the drive. Or the inertia of the load is too large. |
| Blink 5 times | 5 | Under voltage | The input power supply voltage is under the low limit. |
| Blink 4 times[中英版不一致：zh p10 = blink 6 times；en p15 = "Blink 4 times" (same as code 4)][手冊疑似錯誤：same blink count as code 4] | 6 | Drive overheat | The drive’s temperature is over its maximum limit. |
| Blink 7 times | 7 | Startup fault | The motor failed to start.<br>The motor cable is not connected correctly. |
| Blink 8 times | 8 | EEP data error | Error in EEPROM data. (Can NOT be reset by ALM-RST input) |
| Blink 10 times | 10 | Motor overheat | The motor’s temperature is too high. (The MOT-OT terminal has been set to ON state.) |
| Blink 12 times | 12 | Over speed | The speed has exceeded the maximum setup of the drive. |
| Blink 13 times | 13 | Encoder signal fault | Encoder signal error.<br>Encoder was not connected. |
| Blink 14 times | 14 | Prevention of operation at power on | The main power supply was cycled when the FWD input or REV input was set to ON. |
| Blink 15 times | 15 | External stop | EXT-ERROR input is ON. |
| Blink 20 times | 20 | Hall sequence fault | The hall sequence was incorrect. |
| Blink 21 times | 21 | Communication error | The parameter setup value exceeds the its limit or the communication command was not supported. |
| Blink 22 times | 22 | Parameter error | The parameter setup value was incorrect. |

<!-- page 16 -->

## 7. Operation

### Start and Stop Operation

The motor start, stop operation and operating direction can be set by digital input. There are 2 different digital input mode (SC or CC mode) can be selected by parameter (02-01) for the motor operation.

Related Parameters

| ID | Name | Description | Setting Range | Default |
|---|---|---|---|---|
| 02-01 | SC/CC Mode | Set the digital input mode to SC or CC mode. | 0: SC Mode<br>1: CC Mode | 0 |

#### Start Operation – SC Mode

The motor start and stop operation is set by START/STOP input. The motor operating direction is set by CCW/CW input.

| START/STOP Input | EBRAKE Input | STOP-MODE Input | Motor Operation |
|---|---|---|---|
| ON | OFF | OFF | The motor rotates in the direction set by CCW/CW input. |
| OFF | OFF | OFF | The motor stops by the rated of deceleration time setting. |
| OFF | OFF | ON | The motor stops instantaneously. |
| ON | ON | OFF | The motor stops instantaneously. |

<!-- fig doc_id=ev-ss-en page=16 id=p16-f1 kind=waveform -->
[圖] Start Operation – SC Mode
Deceleration Stop
Instantaneous Stop
Deceleration Stop
Instantaneous Stop
Instantaneous Stop
Motor Operation
Electromagnetic Brake Operation*
Hold
Release
START / STOP Input
ON
OFF
STOP Input
ON
OFF
STOP-MODE Input
ON
OFF
EBRAKE Input
ON
OFF
<!-- /fig -->

<!-- page 17 -->

#### Start Operation – CC Mode

The motor start, stop operation and operating direction is set by FWD and REV inputs.

| FWD Input | REV Input | EBRAKE Input | STOP-MODE Input | Motor Operation |
|---|---|---|---|---|
| ON | OFF | OFF | OFF | The motor rotates in the CW direction. |
| OFF | ON | OFF | OFF | The motor rotates in the CCW direction. |
| OFF | OFF | OFF | OFF | The motor stops by the rated of deceleration time setting. |
| OFF | OFF | OFF | ON | The motor stops instantaneously. |
| ON | ON | OFF | OFF | The motor stops by the rated of deceleration time setting. |
| ON | ON | OFF | ON | The motor stops instantaneously. |
| ON | OFF | ON | OFF | The motor stops instantaneously. |
| OFF | ON | ON | OFF | The motor stops instantaneously. |

<!-- fig doc_id=ev-ss-en page=17 id=p17-f1 kind=waveform -->
[圖] Start Operation – CC Mode
Deceleration Stop
Instantaneous Stop
Deceleration Stop
Instantaneous Stop
Instantaneous Stop
Motor Operation
Electromagnetic Brake Operation*
Hold
Release
FWD Input
ON
OFF
REV Input
ON
OFF
STOP Input
ON
OFF
STOP-MODE Input
ON
OFF
<!-- /fig -->

<!-- page 18 -->

### Operation Example

The chart below are examples of setting the internal potentiometer (VR) to 3000 r/min and external analog input to 1000 r/min and switching the speed between these two levels by the M0 input.

NOTE When switching the START/STOP(FWD) and CCW/CW(REV) input, provide an interval of at least 10 ms.

<!-- fig doc_id=ev-ss-en page=18 id=p18-f1 kind=waveform -->
[圖] Operation Example
Speed change
Run/Instantaneous Stop
Rotation Direction Change
Acceleration Operation / Deceleration Stop
Instantaneous stop during deceleration
3000 r/min
1000 r/min
Motor Operation
Pattern
CW
CCW
Electromagnetic Brake Operation*
Hold
Release
START/STOP Input
ON
OFF
CCW/CW Input
ON
OFF
STOP-MODE Input
ON
OFF
M0 Input
ON
OFF
EBRAKE Input
ON
OFF
STOP Input
ON
OFF
<!-- /fig -->

<!-- page 19 -->

## 8. Appendix: Description of the difference in E.00

### Mounting Dimension of E.00

- Vertical Installation
- Horizontal Installation

<!-- fig doc_id=ev-ss-en page=19 id=p19-f1 kind=dimension -->
[圖] Mounting Dimension of E.00

| Dimension | Value |
|---|---|
| [判讀] overall width | 176.50 |
|  | 3.10 |
| [判讀] body width | 145.70 |
|  | (2.00) |
| [判讀] body depth | 102.80 |
| [判讀] connector protrusion | (28.90) |
| [判讀] mounting slot width | Ø 6.00 |
| [判讀] overall height | 45.50 |
| [判讀] edge distance | 22.50 ±0.20 |

CN6 FEEDBACK
SW2 8 ON 1
SW1
CN5 I/O
VR
CN1 W V U
CN2 MB
CN3 B- B+ DC+
CN4 COMM
<!-- /fig -->

<!-- page 20 -->

| Dimension | Value |
|---|---|
|  | 176.50 |
|  | 167.20 ±0.30 |
|  | 145.70 |
|  | (2.00) |
|  | 49.30 ±0.30 |
|  | 102.80 |
|  | (28.90) |
|  | Ø 6.00 |
|  | 45.50 |

### Interface of E.00

<!-- fig doc_id=ev-ss-en page=20 id=p20-f1 kind=other -->
[圖] Interface of E.00
Protective Earth Terminals
VR Internal Potentiometer
LED
CN6 Feedback Connector
SW2 Set Switch
SW1 ID Setup
CN5 IO Signal Connector
CN1 Motor Connector
CN2 MBrake Connector
CN3 Power Connector
CN4 Communication Connector
<!-- /fig -->

### CN1 Motor Connector

| Pin | Name | Description | I/O | Connector |
|---|---|---|---|---|
| 1 | U | Motor U | O | Connector Info.: 3-pin (female), 7.62mm pitch<br>Mating Connector: 3-pin (male), 7.62mm pitch |
| 2 | V | Motor V | O | Connector Info.: 3-pin (female), 7.62mm pitch<br>Mating Connector: 3-pin (male), 7.62mm pitch |
| 3 | W | Motor W | O | Connector Info.: 3-pin (female), 7.62mm pitch<br>Mating Connector: 3-pin (male), 7.62mm pitch |

<!-- fig doc_id=ev-ss-en page=20 id=p20-f2 kind=wiring -->
[圖] CN1 Motor Connector

| Pin | Signal |
|---|---|
| 1 |  |
| 2 |  |
| 3 |  |

<!-- /fig -->

<!-- page 21 -->

### CN3 Power Connector

| Pin | Name | Description | I/O | Connector |
|---|---|---|---|---|
| 1 | DC+ | Control power supply input<br>- DC+ can be disconnected (Control power can be provided by B+).<br>- When the main power(B+) is cut off, if you want to keep the control power working(communication and IO signals), you can connect DC+ to the control power supply.<br>NOTE B+ and DC+ are connected inside the drive. When B+ is connected, DC+ will be powered. | I | Connector Info.:<br>DC+: 1-pin (male), 5.0mm pitch<br>B+&B-: 2-pin (male), 7.62mm pitch<br>Mating Connector:<br>DC+: N/A<br>B+&B-: 2-pin (female), 7.62mm pitch |
| 2 | B+ | Main power supply input | I | Connector Info.:<br>DC+: 1-pin (male), 5.0mm pitch<br>B+&B-: 2-pin (male), 7.62mm pitch<br>Mating Connector:<br>DC+: N/A<br>B+&B-: 2-pin (female), 7.62mm pitch |
| 3 | B- | Power ground | PGND | Connector Info.:<br>DC+: 1-pin (male), 5.0mm pitch<br>B+&B-: 2-pin (male), 7.62mm pitch<br>Mating Connector:<br>DC+: N/A<br>B+&B-: 2-pin (female), 7.62mm pitch |

<!-- fig doc_id=ev-ss-en page=21 id=p21-f1 kind=wiring -->
[圖] CN3 Power Connector

| Pin | Signal |
|---|---|
| 1 |  |
| 2 |  |
| 3 |  |

<!-- /fig -->

<!-- page 22 -->

### Connection Example of E.00

<!-- fig doc_id=ev-ss-en page=22 id=p22-f1 kind=wiring -->
[圖] Connection Example of E.00

| Connection | Target |
|---|---|
| I/O Signal | Connect to CN5 |
| Communication (RS485/RS232) | Connect to CN4 |
| MBrake Connector | Connect to CN2 |
| Motor Power | Connect to CN1 |
| Main Power Supply / Control Power Supply | Connect to CN3 |
| Feedback | Connect to CN6 |
| PE |  |

Motor

*It is recommended to use shielded twisted pair (STP) cable for noise problems.

*It is recommended to use shielded twisted pair (STP) cable for noise problems.

<!-- /fig -->

### Revision History

| REV | Date | Remark |
|---|---|---|
| 1.0 | 20160801 | 1st Release. |
| 2.0 | 20160801 | 2nd Release. |
| 3.0 | 20170220 | Operation Ambient Temperature modified to 0℃ ~ +40℃. The minimum frequency of HX modified to 100Hz. Modified the digital input power supply of 48V model to 30~53VDC. The default speed setting method of product version C.2 or after modified to external analog A1. |
| 4.0 | 20181012 | Add version description for D.00 and D.02. Add on voltage specification for digital inputs. Add internal bus capacitance specifications. Correct EBRAKE input description. |
| 5.0 | 20190405 | Add appendix and communication cable specification recommendations. Correct EBRAKE input description E.00. Correct the setting range of 03-02 Analog Speed Setting Min. Limit |
| 5.1 | 20190910 | Added 12VDC supply voltage specifications. |
| 5.2 | 20230214 | Release the EMI CISPR22 Class B compatible model. |
| 5.3 | 20240814 | Correct the EMI CISPR22 Class B compatible model. |
