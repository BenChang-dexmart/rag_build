<!-- page 1 -->
SS-01-S0596
BVP Series BLDC Motor Drive Specifications
Model: BVP

## Feature

- Wide supply voltage (12 ~ 70 VDC).
- Output up to 190A.
- Built-in electromagnetic brake control.
- RS485 (Dexmart Multi-drive ModBus protocol) or CANopen control.
- Seamless operation in speed and position mode (encoder model only).
- Programmable I/O and operation parameters.
- A minor built-in regenerative shunt circuit (external resistor required).

## Product Number Code

BVP C - F 190 C E

| ① | Series | BVP : BVP series BLDC motor drive. |
|---|---|---|
| ② | Communication | C : RS485/CAN BUS |
| ③ | Power Supply Voltage | F : 12 ~ 70VDC |
| ④ | Max Output Current | 190: 190A |
| ⑤ | Reserved | - |
| ⑥ | Feature | E : Standard (Encoder) |

## Power Specifications

| Model | BVPC-F190CE |
|---|---|
| Power Supply Voltage | 12VDC ~ 70VDC |
| Regenerative active voltage | 73 VDC (programmable),2Amax, External resistor specification depends on the power system and the load. |
| Over Voltage Limit | 80 VDC |
| Under Voltage Limit | 8 VDC |
| Rated Continuous Output Current | 95 Arms |
| Peak Output Current | 190 A |
| Motor Feedback Supported | Incremental encoder, Hall |
| Cooling | Natural convection |
| Operating Temperature | -20 ~ 45 degC |
| Storage Temperature | -20 ~ 70 degC |
| Dimension (mm) | (240.5) * (140.5) * (71) [手冊不一致：p5 drawing prints 240.50 max. and 140.50 max.; values retained] |

## Control Specifications

| Model | BVPC-F190CE |
|---|---|
| Inputs Specifications | 4 transistor input (X1 to X4), SOURCE/SINK (set by internal pull-up 5V).<br>1 transistor in/out (DIO1), Either IN or OUT at a time. SOURCE/SINK (set by internal pull-up 5V shared with X1 to X4).<br>1 transistor input (X6-KEY-IN), SINK with internal pull-up 5V.<br>Internal Power Supply: 5VDC \| External Power Supply: 15 to 60VDC<br>Low active of high active programmable (low level on voltage <= 0.5VDC). |
| Inputs Specifications | 2 differential digital inputs (XH1+/-, XH2+/-) XH2 shared the same pin with Y3.<br>Support 5V differential / Internal 5V SINK / External 24VDC (external resistor 2.4K required).[中英版不一致：zh p1 = 外部 15 ~ 30VDC 25mA (需外接電阻 2.4K)；en p1 = External 24VDC (external resistor 2.4K required); no voltage range or 25mA]<br>Low active of high active programmable. |
| Input Functions | Can be set to the following functions:<br>S/S(FWD)、DIR(REV)、FREE、STOP-MODE、EBRAKE/ALM-RST、ALM-RST、D0、D1、EBRAKE/RUN、SERVO-ON、E-FWD、E-REV、STOP、EXT-ERROR、CW-LIMIT、CCW-LIMIT |
| STO | STO1, STO2, 5 to 30V PNP input (Both STO1 and STO2 must be active to operate the motor). |
| Outputs Specifications | 3 SINK logic digital inputs (Y1, Y2, 3)[手冊不一致：printed 3; elsewhere on p1 gives Y3] XH2 shared the same pin with Y3.<br>Internal 5VDC 3mA \| External 5 to 60VDC 25mA (on voltage <0.5VDC). |
| High Power Output | POUT1: 2A switch to GND (PWM supported)<br>POUT2: 3A switch to GND (PWM supported) |

<!-- page 2 -->
| Model | BVPC-F190CE |
|---|---|
| Output Functions | Can be set to the following functions:<br>SPD-OUT、ALM-OUT、BUSY-OUT、VA-OUT、EN-OUT、ALM-PULSE、BUSY-ALM-PULSE、RUN-OUT、DIR-OUT、VA-OUT2、VA-EN-OUT、BATT-GAUGE1、BATT-GAUGE2、RGN-OUT |
| Analog Inputs | 2 sets 0 to 5 VDC or 0 to 10 VDC (A1X, A2X) |
| RS232 | 115200 bps. Can be connected to a PC with A_HMI software to program the drive. Modbus RTU/ASCII , Support speed/position control. |
| RS485 | RS485: 115200 bps, Modbus RTU/ASCII, (Multi-drive / Multi-drive Lite), Support speed/position control. |
| CAN BUS | CAN BUS: 1Mps, CANopen, Support speed/position control. |
| Protect Functions | Over-current, Over-load, Over-voltage, Under-voltage, Main circuit overheat, Feedback sensor error, Over-speed, EEPROM error, communication error. |
| Operation Functions | Open-loop duty, speed mode, position mode, torque limit, slight position keeping (hall model), regenerative energy release (external resistor connect to POUT2 for 3A max). |
| Support Motor Feedback | Standard/Simplified incremental encoder (resolution programmable), Halls |

## Interface

<!-- fig doc_id=bvp-ss-en page=2 id=p2-f1 kind=other -->
[圖] Interface
[ DC Power Supply Input ]
[ Motor Power ]
PWR LED
STA LED
CN1 [ Feedback ]
CN2 [ COMM ]
CN3 [ Analog Input ]
CN4 [ IO & Logic Power Input ]
B-, B+, U, V, W
<!-- /fig -->

### LED

| Function | Description |
|---|---|
| PWR-LED (Green) | ON: Normal (logic power on)<br>OFF: logic power off<br>Super-Fast Blink (30ms): STO OFF (STO power not connected).*1<br>Fast Blink (80ms): Drive in WAIT status (KEY-SWITCH is OFF, motor drive disabled).<br>Slow Blink: Alarm occurs. The type of alarm can be confirmed by the blink count. |
| STA-LED (Orange) | ON: RS-485/CANBUS normal<br>Blank: RS-485/CANBUS signal received but cannot identify the message (baud-rate or protocol error).<br>OFF RS-485/CANBUS no signal (not connected). |

NOTE *1. When the PWR-LED is flashing rapidly, check whether the CN3 signal line is connected and if the STO is powered

### DC Main Power Supply Input Terminals (B+ B-)

| Terminal | Description |
|---|---|
| B+ | Main power supply input (reference to B-). |
| B- | DC power ground. |

### Motor Power Terminals (U, V, W)

| Terminal | Description |
|---|---|
| U | Motor phase U |
| V | Motor phase V |
| W | Motor phase W |

<!-- page 3 -->
### CN1 Motor Feedback Connector

| Pin | Function | Description |
|---|---|---|
| 1 | 5V | 5V for feedback sensor (reference go signal ground). |
| 2 | GND | Signal ground. |
| 3 | A- | ENC A-/Hall U (either one) |
| 4 | A+ | ENC A+ |
| 5 | B- | ENC B-/Hall V (either one ) |
| 6 | B+ | ENC B+ |
| 7 | C- | ENC C-/Hall W (either one ) |
| 8 | C+ | ENC C+ |
| 9 | S0 | ENC with Hall U / MOTOR-OT ( either one ) |
| 10 | S2 | ENC with Hall W /PWM-IN ( either one ) |
| 11 | S1 | ENC with Hall V |
| 12 | NC | NC |

<!-- fig doc_id=bvp-ss-en page=3 id=p3-f1 kind=wiring -->
[圖] CN1 Motor Feedback Connector
| Pin | Signal |
|---|---|
| 11 | |
| 1 | |
| 12 | |
| 2 | |
<!-- /fig -->
2.50mm pitch Mating Connector: optional accessory

### CN2 COMM Connector

| Pin | Function | Description |
|---|---|---|
| 1 | CAN_L | CANBUS L |
| 2 | CAN_H | CANBUS H |
| 3 | RS485_B | RS485 B |
| 4 | RS485_A | RS485 A |
| 5 | 5V | Signal 5V (reference go signal ground). |
| 6 | GND | Signal ground. |
| 7 | RS232_TX | Drive RS232 TX |
| 8 | RS232_RX | Drive RS232 RX |
| 9 | NC | Do not use. |
| 10 | NC | Do not use. |

<!-- fig doc_id=bvp-ss-en page=3 id=p3-f2 kind=wiring -->
[圖] CN2 COMM Connector
| Pin | Signal |
|---|---|
| 10 | |
| 2 | |
| 9 | |
| 1 | |
<!-- /fig -->
3.0mm pitch Mating Connector: optional accessory

### CN3 Analog/STO Input Connector

| Pin | Function | Description |
|---|---|---|
| 1 | STO1 | STO signal 1*1 |
| 2 | A2X | Analog input 2(Can be used as 5V SOURCE digital input.) |
| 3 | STO2 | STO signal 2*1 |
| 4 | GND | Signal ground. |
| 5 | A1X | Analog input 1 (Can be used as 5V SOURCE digital input.) |
| 6 | 5V | Signal 5V (reference go signal ground). |

NOTE *1. When the PWR-LED is flashing rapidly, check whether the CN3 signal line is connected and if the STO is powered

<!-- fig doc_id=bvp-ss-en page=3 id=p3-f3 kind=wiring -->
[圖] 3.0mm pitch Mating Connector: optional accessory
| Pin | Signal |
|---|---|
| 6 | |
| 2 | |
| 5 | |
| 1 | |
| 18 | |
| 2 | |
| 17 | |
| 1 | |
<!-- /fig -->

### CN4 IO & Logic Input Connector

| Pin | Function | Description | Default |
|---|---|---|---|
| 1 | X1 | Programmable digital input X1 | START/STOP(FWD) |
| 2 | X3 | Programmable digital input X3 | FREE |
| 3 | X2 | Programmable digital input X2 | CCW/CW(REV) |
| 4 | X4 | Programmable digital input X4 | ALM-RST |
| 5 | XH1- | Differential digital input XH1- | Reserved. |
| 6 | DIO1 | Programmable digital input/output DIO1 (either input or output at a time) | D0 (input) |
| 7 | XH1+ | Differential digital input XH1+ | Reserved. |
| 8 | X6-KEY-IN | Programmable digital input X6 / KEY-IN | Reserved. |
| 9[手冊疑似錯誤：p4 wiring figure shows XH2- at pin 8] | XH2- | Differential digital input XH2- | Reserved. |
| 10 | Y1 | Programmable digital output Y1 | DIR-OUT |
| 11 | Y3/XH2+ | Programmable digital output Y3 / Differential digital input XH2+ (either one) | ALM-OUT |
| 12 | Y2 | Programmable digital output Y2 | SPD-OUT |
| 13 | GND | Logic power ground/signal ground. | - |
| 14 | POUT1 | High power output 1 (2A) | PWR-RELAY-OUT |
| 15 | 12V | 12VDC supply output 20mA | - |
| 16 | POUT2 | High power output 2 (3A) | MBRAKE-OUT |
| 17 | CTRL+ | Logic power supply input (12 to 70VDC) | - |
| 18 | PO-PWR | High power output high side (Main power voltage) | - |
3.0mm pitch Mating Connector: optional accessory

<!-- page 4 -->
## Connection

<!-- fig doc_id=bvp-ss-en page=4 id=p4-f1 kind=wiring -->
[圖] Connection
| Connector / Block | Pin | Signal | Parts / Ratings / Notes |
|---|---|---|---|
| Drive, EM Brake, Motor1 | | | |
| Main Circuit | | | |
| DC Power Supply (Battery) | | | Main Contactor; Power Fuse; 130A model: KUOYUH, 90 Series, 35A<br>190A model: KUOYUH, 90 Series, 50A |
| Main Power | | B+ | *Standard model only |
| Main Power | | B- | |
| CN4 MBRAKE | 18 | PO-PWR | + |
| CN4 MBRAKE | 16 | POUT2 | - |
| | | U | |
| | | V | |
| | | W | |
| CN4 | 17 | CTRL+ | logic power; Fuse (0.2A) |
| CN4 | 14 | POUT1 | Relaycontrol |
| CN4 | 18 | PO-PWR | Relaycontrol |
| Motor Feedback | | CN1 | |
| COMM | | CN2 | RS232/RS485/CAN |
| CN3 | 1 | STO1 | 5 ~ 30V |
| CN3 | 3 | STO2 | |
| CN3 | 1 | STO1 | |
| CN3 | 3 | STO2 | |
| CN3 | 6 | | +5VDC |
| X1~X4, DIO1 External SOURCE | | | 15 ~ 60V |
| CN4 | 1 | X1 | +5VDC; Can be set to ON/OFF; 0V |
| CN4 | 2 | X3 | |
| CN4 | 3 | X2 | |
| CN4 | 4 | X4 | |
| CN4 | 6 | DIO1 | |
| XH1~XH2 External 24V | | | |
| CN4 | 7 | XH1+ | 24V; 2.4kΩ |
| CN4 | 5 | XH1- | |
| CN4 | 11 | XH2+ | 24V; 2.4kΩ |
| CN4 | 8[手冊疑似錯誤：p3 table shows XH2- at pin 9] | XH2- | |
| XH1~XH2 Differential5V | | | |
| CN4 | 7 | Differential +(5V) | |
| CN4 | 5 | Differential- | |
| CN4 | 11 | Differential +(5V) | |
| CN4 | 8 | Differential- | |
| CN3 | 6 | | +5VDC |
| CN3 | 5 | A1X | 5K or 20K ohm |
| CN3 | 4 | GND | 0V |
| CN3 | 6 | | +5VDC |
| CN3 | 2 | A2X | 5K or 20K ohm |
| CN3 | 4 | GND | 0V |
| CN3 | 6 | | +5VDC |
| CN3 | 5 | A1X | 0 - 5 V |
| CN3 | 4 | GND | 0V |
| CN3 | 6 | | +5VDC |
| CN3 | 2 | A2X | 0 - 5 V [中英版不一致：zh p4 = 0-5V and 0 - 10 V (A1X, A2X)；en p4 = 0-5V only (A1X, A2X); no 0-10 V] |
| CN3 | 4 | GND | 0V |
| X1~X4, X6, DIO1 SINK/INT PWR | | | |
| CN4 | 1 | X1 | +5VDC; Can be set to ON/OFF; 0V |
| CN4 | 2 | X3 | |
| CN4 | 3 | X2 | |
| CN4 | 4 | X4 | |
| CN4 | 6 | DIO1 | |
| CN4 | 8 | X6-KEY-IN | +5VDC; 0V |
| CN4 | 13 | GND | 0V |
| CN4 | 10 | | +5VDC |
| CN4 | 12 | | |
| CN4 | 11 | | |
| CN4 | 6 | | |
| CN4 | 13 | | 0V |
| CN7 | 10 | Y1 | R2*1 |
| CN7 | 12 | Y2 | R2*1 |
| CN7 | 11 | Y3 | R2*1 |
| CN7 | 6 | DIO1 | R2*1 |
| CN7 | 13 | GND | 5 - 60 VDC 25 mA max |
<!-- /fig -->
0V
NOTE STO must be powered

<!-- page 5 -->
## Dimension (Unit: mm)

<!-- fig doc_id=bvp-ss-en page=5 id=p5-f1 kind=dimension -->
[圖] Dimension (Unit: mm)
| Dimension | Value |
|---|---|
| | 240.50 max. |
| | 226 +/- 0.20 |
| | 180.60 |
| | 71 max. |
| | 5 |
| | 140.50 max. [手冊不一致：p1 prints 240.5 and 140.5; p5 prints 240.50 and 140.50] |
| | 116 +/- 0.20 |
| | 5-M5 |
| | 4-phi5 |
<!-- /fig -->

<!-- page 6 -->
## Protect Function (Alarm)

When an alarm occurs, the motor coasts to stop, the ALM-OUT outputs ON and the ALM-LED blinks.
Before resetting an alarm, always remove the cause of the alarm and ensure safety then perform one of the reset operations specified below.
- Set the ALM-RST input “OFF” for more than 0.5 sec then set it to “ON” for more than 0.5 sec then set it to “OFF”.
- Cycle the power. When cycling the power please turn the power off for at least 30sec or till the PWR LED off then turn the power on again.
NOTE Some alarm can only be rest[手冊疑似錯誤：rest should be reset] by cycling the power.
NOTE The alarm cannot be reset if the drive operation command is “ON” (e.g. START/STOP input is ON). Please set all the operation command/signal to “OFF” before rest[手冊疑似錯誤：rest should be reset] the alarm.
NOTE When the PWR-LED is flashing rapidly, check whether the CN3 signal line is connected and if the STO is powered

### Alarm status register

| Register Address | Description |
|---|---|
| 0003h | Alarm code. 0 = no alarm. |

### ALM LED

ALM LED blinks in a cycle when an alarm occurs. The blink time in each cycle is corresponding to the alarm error code.

| LED Blinks/ Alarm Code | Protect Function | Description |
|---|---|---|
| 1 | Over-current | Excessive current has flown through the drive. Could be motor power short, motor stall ,or drive power is not enough. |
| 2 | Over-load | The load exceeds the rated value has applied to the motor for more than 5 sec.<br>The load exceeds the torque limit value has applied to the motor for more than x sec (x can be set by parameter). |
| 3 | Motor feedback fault | Hall or encoder signal bad or not connected. |
| 4 | Over-voltage | The input power supply voltage has exceeded the maximum limit. Or the inertia of the load is too large. |
| 5 | Under-voltage | The input power supply voltage is under the low limit. Or bad power connection. |
| 6 | Drive main circuit overheat | The drive’s heat sink temperature is over maximum limit. |
| 7 | Motor startup failed | Error in EEPROM data (Can NOT be reset by ALM-RST). [手冊不一致：printed "Error in EEPROM data (Can NOT be reset by ALM-RST)."; zh p6 code 7 gives "馬達無法起動。馬達動力 UVW 連接不良。"] |
| 8 | EEP data error | The motor temperature is too high. Or parameter 01-06 setting incorrect. [手冊不一致：printed "The motor temperature is too high. Or parameter 01-06 setting incorrect."; zh p6 code 8 gives "EEP 內部資料錯誤(無法使用 ALM-RST 解除)。"] |
| 10 | Motor overheat | Motor operation speed is over the parameter 05-03 setting. [手冊不一致：printed "Motor operation speed is over the parameter 05-03 setting."; zh p6 code 10 gives "馬達溫度過高(馬達過溫輸入端子為作動狀態)。"] |
| 12 | Over-speed | (1) Encoder not connected (Can NOT be reset by ALM-RST).<br>(2) Encoder position overflow. Reset the position with CS command before ALM-RST. [手冊不一致：printed "(1) Encoder not connected (Can NOT be reset by ALM-RST). (2) Encoder position overflow. Reset the position with CS command before ALM-RST."; zh p6 code 12 gives "馬達轉速超過所設定的上限。"] |
| 13 | Encoder error | Error in EEPROM data (Can NOT be reset by ALM-RST).[中英版不一致：zh p6 = 7 起動失敗: UVW 連接不良; 8 EEP 資料錯誤: EEP 內部資料錯誤; 10 馬達過溫: 馬達溫度過高; 12 過速度: 轉速超過設定上限; 13 Encoder 錯誤: Encoder 未連接 / 位置 Overflow；en p6 = 7 startup failed: "Error in EEPROM data"; 8 EEP data error: "motor temperature too high, or parameter 01-06 incorrect"; 10 Motor overheat: "speed over parameter 05-03"; 12 Over-speed: "Encoder not connected / overflow"; 13 Encoder error: "Error in EEPROM data"] [手冊不一致：printed "Error in EEPROM data (Can NOT be reset by ALM-RST)."; zh p6 code 13 gives "(1) Encoder 未連接，無法使用 ALM-RST 解除。(2) Encoder 位置超過範圍(Overflow)。使用 ALM-RST 解除前須先下 CS 指令重置當前的位置。"] |
| 14 | Power On Inhibit | A run command is ON during power on. |
| 15 | External stop | EXT-ERROR input is ON.<br>When cross-channel alarm is set to on, alarm of one channel will trigger the EXT-ERROR alarm of the other channel. |
| 20 | Hall sequence fault | The hall sequences no matching the drive’s setting. |
| 21 | Communication error | The parameter setup value exceeds its limit, or the communication command was not supported.<br>RS232 or RS485 timeout. |
| 22 | Parameter error | Parameter setup value was incorrect. |
| Super-Fast Blink | STO | STO1 or STO2 power not connected. |

## Revision History

| REV | Date | Remark |
|---|---|---|
| 1.0 | 20220621 | 1st Release. |
| 1.1 | 20220621 | Minor error modification. |
| 1.2 | 20220627 | POUT1, POUT2 default function edited. A1X, A2X support voltage range updated. Wiring diagram updated. |
| 1.3 | 20221207 | M0, M1 function name modified to D0, D1. POUT2 current modified to 3Amax. I/O function description updated.<br>Several minor content updated. |
| 1.4 | 20230824 | "CN4 IO & Logic Input Connector" default updated. |
| 1.5 | 20231117 | Minor error modification. |
| 1.6 | 20240816 | LED and CN3 description updated |
| 1.7 | 20250717 | Model Revision |
