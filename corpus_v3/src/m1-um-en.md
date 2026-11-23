<!-- page 1 -->

M1 Series DC Brushless Motor Driver User Manual
* The contents of this manual are subject to change without notice.

<!-- page 2 -->

## 1 1. CONFIRM BEFORE USING THE PRODUCT
Only qualified electrical and mechanical engineers can operate this product.
### 1.1 1.1. Related documents
File Name                                                                    Document Number
M1-SpecSheet-EN                                                                                                 SS-01-S0683
M1 Series DC Brushless Motor Driver User Manual (English Version)                                               UM-01-S0713
M1-COMM(Chinese Version)                                                                                        UM-01-S0686
DEXMART CANopen Instructions (Chinese Version)                                                                  UM-01-S0606
### 1.2 1.2. Safety Precautions
The following precautions are intended to ensure your safe and correct use of the product, and to prevent harm or injury to you or others. Please fully
understand these precautions before using this product.
Labeling instructions
!    WARNING!           It is important to follow these guidelines to avoid serious casualties.
!    CAUTION!           Carelessness or incorrect operation may cause personal injury, damage to equipment or property.
Supplementary explanations of the relevant processes or operations.
NOTE
Important guidelines to ensure safe and correct operation of this product.
!       WARNING!
- Before performing any setup, connection, operation, inspection, or troubleshooting work on the motor drive,
Please be sure to turn off the main power first and ensure that sufficient time is allowed for complete discharge. (For safety reasons, please
wait 1 minute or until the PWR LED turns off).
- Setup, connection, operation, inspection, and fault diagnosis should be performed by appropriately qualified personnel.
- If the driver malfunctions, stop operation and turn off the main power. Otherwise, it may result in fire, electric shock, or injury.
- This product must not be used in life support equipment.
- Do not use this product in explosive or corrosive environments, in the presence of flammable gases, or in areas where water may splash.
Doing so may result in fire, electrical shock, or injury.
- If the drive generates an alarm, first troubleshoot the cause before resetting the alarm. Continuing to operate the device without ruling out
the cause may result in malfunction, personal injury, or equipment damage.
- Improper combination of motors and drives can lead to fire, electric shock, personal injury, or equipment damage.
- Securely connect the cables according to the wiring example; otherwise, it may result in fire, electric shock, personal injury, or equipment
damage.
!          CAUTION!
- Do not apply voltages other than those specified in this manual to the terminals. Ensure that all terminal wiring is correct;
otherwise, the product may be damaged or burned.
- If the driver issued an abnormal warning, please first troubleshoot the problem and ensure that it is safe before restarting the motor.
- Do not leave conductive materials such as screws, metal sheets, or flammable foreign objects inside the drive or motor.
- The spacing between motors, drives and other machines must comply with the specifications in this manual.
- The driver's grounding terminal must be properly grounded.
- Ensure proper insulation protection for unused terminal contacts to prevent damage to the driver caused by static electricity and short
circuits.
- The driver power supply must use an ultra-low voltage supply (PELV) and be non-isolated, rather than a safety ultra-low voltage supply (SELV).

<!-- fig doc_id=m1-um-en page=2 id=p2-f1 kind=other -->
[圖] Labeling instructions
<!-- /fig -->

| File Name | Document Number |
|---|---|
| M1-SpecSheet-EN | SS-01-S0683 |
| M1 Series DC Brushless Motor Driver User Manual (English Version) | UM-01-S0713 |
| M1-COMM(Chinese Version) | UM-01-S0686 |
| DEXMART CANopen Instructions (Chinese Version) | UM-01-S0606 |

| Labeling instructions | Description |
|---|---|
| WARNING! | It is important to follow these guidelines to avoid serious casualties. |
| CAUTION! | Carelessness or incorrect operation may cause personal injury, damage to equipment or property. |
| NOTE | Supplementary explanations of the relevant processes or operations.<br>Important guidelines to ensure safe and correct operation of this product. |

<!-- page 3 -->

## 2 2. PREPARE
### 2.1 2.1. Product Confirmation
Please confirm whether the following items are included.
-  1 drive  
-  CN2 Regenerative Resistor Connector   1 piece
-  CN3 motor electromagnetic brake control connector   1
-  1 CN 6 I / O connector  
### 2.2 2.2. Product Model Identification
Communication
2                                      S: UART                      R: RS485             C: RS485/CAN BUS
function
power supply
3                                      K: 20~33VDC                  N: 20~58VDC
voltage
4       Rated current                  010 :10A           016 :16A
5       Reserved code                  -
6       Model                          Blank: Hall effect type                     E: Encoder models
### 2.3 2.3. The combination of drive and motor
This drive can be used with motors of different types and rated power. Various parameters must be set according to the motor.
Preset as driver 24V 200W or an 8-pole motor with 48V 400W and a 2500 - pulse incremental encoder.
Please     check if the following parameters are set for the motor you are using.
Note that the preset PID parameter settings can be used for most motors. However, some adjustments may be necessary in certain special
application scenarios.
! WARNING!
- Please set overvoltage alarms and overvoltage recovery according to your motor and power supply system to avoid personal injury or
property damage.
Temporary register
(hexadecimal)
ID                   Field Name                                                                                                  Describe                                           Default     Effective   Model
EEP               RAM
01-01           M1 Motor/ Sensor Type                        0100h              3D00h               Motor type (bit0,1): 0 = brushless 1 = brush                                        0           D           S/D/P
Sensor type (bits 2, 3, 4): 0 = Preset, 1 = Hall
Sensor, 2 = Simple Linear Incremental Encoder, 3
= Hall + ENC
When set to brush mode, only Duty mode is
supported.
Bit2, 3, and 4 are only used for encoder models.
01-02           M1 HALL sequence                             0101h              3D01h               of the HALL signal and the back EMF of the                                          1           D           S/D/P
motor.
0: B sequence (positive logic)
1: A sequence (negative edge logic)
01-03           M1 Motor pole number                         0102h              3D02h               Rotor pole number 2/4/8/10                                                          8           D           S/D/P
01-04           M1 No- load full speed                       0103h              3D03h               When the motor is unloaded, apply the rated                                         4 188       C           S
voltage.
Rotational speed (reference value): 0–65535
rpm
01-06           M1 Encoder resolution                        0105h              3D05h               pulses per revolution of a single-phase encoder.                                    2,500       D           S/D/P
0 to 65535 pulse waves per cycle
01-16           M1 Encoder OFFSET                            010Fh              3D0Fh               When using the ENC+HALL Sensor, set the angle                                       0           C           S/D/P
difference between the ENC and the Hall.
02-18           Rated output %                               0211h              3E11h               according to the motor settings.                                                    1000        D           S/D/P

|  |  |
|---|---|
| 1 | Product<br>M1: M1 series DC brushless / servo motor driver |
| 2 | Communication function<br>S: UART<br>R: RS485<br>C: RS485/CAN BUS |
| 3 | power supply voltage<br>K: 20~33VDC<br>N: 20~58VDC |
| 4 | Rated current<br>010 :10A<br>016 :16A |
| 5 | Reserved code<br>- |
| 6 | Model<br>Blank: Hall effect type<br>E: Encoder models |

| ID | Field Name | Temporary register EEP (hexadecimal) | Temporary register RAM (hexadecimal) | Describe | Default | Effective | Model |
|---|---|---|---|---|---|---|---|
| 01-01 | M1 Motor/ Sensor Type | 0100h | 3D00h | Motor type (bit0,1): 0 = brushless 1 = brush<br>Sensor type (bits 2, 3, 4): 0 = Preset, 1 = Hall Sensor, 2 = Simple Linear Incremental Encoder, 3 = Hall + ENC<br>When set to brush mode, only Duty mode is supported.<br>Bit2, 3, and 4 are only used for encoder models. | 0 | D | S/D/P |
| 01-02 | M1 HALL sequence | 0101h | 3D01h | of the HALL signal and the back EMF of the motor.<br>0: B sequence (positive logic)<br>1: A sequence (negative edge logic) | 1 | D | S/D/P |
| 01-03 | M1 Motor pole number | 0102h | 3D02h | Rotor pole number 2/4/8/10 | 8 | D | S/D/P |
| 01-04 | M1 No- load full speed | 0103h | 3D03h | When the motor is unloaded, apply the rated voltage.<br>Rotational speed (reference value): 0–65535 rpm | 4 188 | C | S |
| 01-06 | M1 Encoder resolution | 0105h | 3D05h | pulses per revolution of a single-phase encoder.<br>0 to 65535 pulse waves per cycle | 2,500 | D | S/D/P |
| 01-16 | M1 Encoder OFFSET | 010Fh | 3D0Fh | When using the ENC+HALL Sensor, set the angle difference between the ENC and the Hall. | 0 | C | S/D/P |
| 02-18 | Rated output % | 0211h | 3E11h | according to the motor settings. | 1000 | D | S/D/P |

<!-- page 4 -->

500 ~ 1000 (unit: 0.1%)
For example: when using a 24 V 10 0W motor,
please set this value to 500.
05-10        Overvoltage protection     0509h       4109h        O VP alarm trigger voltage (should be set higher        63 00          C         S/D/P
points                                              than overvoltage recovery).
1,500–63,000 ( 0.01V )
05-11        Overvoltage recovery       050Ah       410Ah        It can reset the voltage of the OVP alarm.              60 00          C         S/D/P
point                                               (It should be set below the overvoltage
(RGN voltage)                                       protection point).
1,500–60,000 ( 0.01V )
The RGN output is active when the total voltage
reaches this setting.
07-02        PID parameters ]           0701h       4301h        Value: 1~ 65535                                         16             C         S/D/P
M1 Control constant Kp
07-03        PID parameters ]           0702h       4302h        Value: 1~ 65535                                         1 024          C         S/D/P
M1 Speed control,
constant: 1
07-04        PID parameters ]           0703h       4303h        Value: 1~ 65535                                         0              C         S/D/P
M1 speed control,
constant: 2

| ID | Field Name | Temporary register EEP (hexadecimal) | Temporary register RAM (hexadecimal) | Describe | Default | Effective | Model |
|---|---|---|---|---|---|---|---|
| 02-18 | Rated output % | 0211h | 3E11h | 500 ~ 1000 (unit: 0.1%)<br>For example: when using a 24 V 10 0W motor, please set this value to 500. | 1000 | D | S/D/P |
| 05-10 | Overvoltage protection points | 0509h | 4109h | O VP alarm trigger voltage (should be set higher than overvoltage recovery).<br>1,500–63,000 ( 0.01V )[中英版不一致：zh p4 = 1500～6300 (0.01V); default 6300；en p4 = 1,500–63,000 (0.01V); default "63 00" (= 6300)] | 63 00 | C | S/D/P |
| 05-11 | Overvoltage recovery point (RGN voltage) | 050Ah | 410Ah | It can reset the voltage of the OVP alarm.<br>(It should be set below the overvoltage protection point).<br>1,500–60,000 ( 0.01V )[中英版不一致：zh p4 = 1500～6000 (0.01V); default 6000；en p4 = 1,500–60,000 (0.01V); default "60 00" (= 6000)]<br>The RGN output is active when the total voltage reaches this setting. | 60 00 | C | S/D/P |
| 07-02 | PID parameters ] M1 Control constant Kp | 0701h | 4301h | Value: 1~ 65535 | 16 | C | S/D/P |
| 07-03 | PID parameters ] M1 Speed control, constant: 1 | 0702h | 4302h | Value: 1~ 65535 | 1 024 | C | S/D/P |
| 07-04 | PID parameters ] M1 speed control, constant: 2 | 0703h | 4303h | Value: 1~ 65535 | 0 | C | S/D/P |

<!-- page 5 -->

### 2.4 2.4. Driver component names and descriptions
2.4.1.       CN1 POWER CN (Power Connector)
Pin                                      Description
DC+        Control power input (optional)                                                                                Crimp terminal wiring
specifications: 14AWG
GND         power ground                                                                                                  Applicable conductor: 2.5 ~ 4 mm
2 (14~12AWG)
B+         Main power input (20 to 58 VDC)
Stripping length: 10 ~ 12 mm
W          Motor W phase
V      Motor V phase
U      Motor U -phase
2.4.2.       CN2 RGN- RCN (Regenerative Discharge Resistor Connector)
Pin          Name                                Description
Counterpart: JST SFKR-02V-S
1         RGN-        Regeneration resistor negative contact.
Terminal: SSFH-001T-P0.5
Applicable conductor size: 0.33mm² (22AWG)
2        RGN+         Regeneration resistor positive contact.
2.4.3.       CN 3 MB CN (Electromagnetic Brake Connector)
Pin          Name                                Description
Counterpart: JST SFKR-02V-S
1         MB-         Magnetic brake negative terminal.                                          Terminal: SSFH-001T-P0.5
Applicable conductor size: 0.33mm² (22AWG)
2         MB+         Magnetic brake positive terminal.
2.4.4.       CN 4 ENC/HALL CN (Motor Feedback Signal Connector)

<!-- fig doc_id=m1-um-en page=5 id=p5-f1 kind=other -->
[圖] 2.4. Driver component names and descriptions
CN1 POWER CN (電源連接器)
DC+ GND B+ W V U
CN6 I/O CN (IO連接器)
1 2 27 28
CN4 ENC/HALL CN (馬達回授信號連接器)
11 1 12 2
PWR/AL LED (電源/報警指示燈號)
STA LED (通訊狀態指示燈號)
CN5 8 1
CN3 MB CN (電磁剎車連接器)
CN2 RGN-R CN (回生放電電阻連接器)
<!-- /fig -->

| Pin | Description |
|---|---|
| DC+ | Control power input (optional) |
| GND | power ground |
| B+ | Main power input (20 to 58 VDC) |
| W | Motor W phase |
| V | Motor V phase |
| U | Motor U -phase |

| Pin | Name | Description |
|---|---|---|
| 1 | RGN- | Regeneration resistor negative contact. |
| 2 | RGN+ | Regeneration resistor positive contact. |

| Pin | Name | Description |
|---|---|---|
| 1 | MB- | Magnetic brake negative terminal. |
| 2 | MB+ | Magnetic brake positive terminal. |

<!-- page 6 -->

Pin             Name                                 Description
1               5V          Feedback signal 5V power supply
2              GND          Feedback signal power supply GND
3              M1A-         Encoder signal A- / Hall signal U                                              11                                     1
4             M1A+         Encoder signal A+
5              M1B-        Encoder signal B- / Hall signal V                                             12                                      2
6             M1B+         Encoder signal B+                                               Compatible connector: Optional
7              M1C-        Encoder signal C- / Hall signal W                               Counterpart: Molex 1053081212
Terminal holding: 1053251006
8             M1C+         Encoder signal C+                                               Terminal A: 1053002100; Applicable wires: 22~20 AWG
9             M1S0         Multi-line encoder U                                            Terminal B: 1053001100; Applicable wire: 26~24 AWG
10              M1S2         Multi-line encoder W
11              M1S1         Multi-line encoder V
12                NC         NC
2.4.5.           CN 6 I/O CN (I/ O connector)

<!-- fig doc_id=m1-um-en page=6 id=p6-f1 kind=other -->
[圖] CN 6 I/O CN (I/ O connector)
CN6
1 2 27 28
<!-- /fig -->
Pin             Name            Description [Default]            Pin     Name                 Description [Default]
Digital input X0
1                X0                                             2         X1        Digital input X1 [CCW/CW]
[START/STOP]
3                X2         Digital input X2 [FREE]             4        GND        Signal ground
Digital output Y0 [SPD-
5                Y0                                             6        GND        Signal ground
OUT]
Digital output Y1 [ALM-
7                Y1                                             8      STO-OUT      STO-OUT
OUT]
9               A0X         Analog input 0 [SPD-IN]             10     STO-RET      STO-OUT-RETURN
11               GND         Signal ground                       12     5V-OUT       5V Output (For I/O)                      Crimp terminal wiring specifications:
0.14
Safe Torque Off 1                                                                                     ~ 0.34mm²
13               STO1                                            14     5V-OUT       5V Output (For I/O)                      D inkle: 24~ 22 AWG
(5~30VDC)
Safe Torque Off 2                                                                                WAGO: 24~ 2 2AWG
15               STO2                                            16     5V-OUT       5V Output (For I/O)                      KSS: 26~24AWG
(5~30VDC)
17             RS485_A       RS485 A                             18     RS485_A      RS485 A                                  Applicable conductor size: 0.14~ 1
mm² ( 26~ 18 AWG)
19             RS485_B       RS485 B                             20     RS485_B      RS485 B
Stripping length: 7~8 mm
21               GND         Signal ground                       22       GND        Signal ground
23               CANL        CANBUS L                            24       CANL       CANBUS L
25              CANH         CANBUS H                            26      CANH        CANBUS H
UART TX (Connect to RX)
27               TXD                                             28       RXD        UART RX (Connect to TX) TTL 5V
TTL 5V
## 3 3. INSTALLATION AND CONNECTION
### 3.1 3.1. Driver installation
Please install the drive in a well-ventilated location to facilitate heat dissipation.
It is recommended to mount the driver on a metal plate with high thermal conductivity.
If the ambient temperature exceeds the upper limit of the operating ambient temperature, an external cooling fan is required to keep it below the
operating ambient temperature.
Work environment
Operating ambient temperature                             0 ℃ to +40 ℃ (above 40 ℃, please use a fan to
enhance heat dissipation)
Working environment humidity                              < 85% RH (non- condensing)
Noise countermeasures
Avoid installing power lines (power lines, motor output lines, and other large power circuits) and signal lines in the same conduit.
It is recommended that the power line and signal line be at least 30 cm apart.
All chassis grounding should be connected to the Protective Earth Ground at a single point.
All grounding wires should be of sufficiently large diameter and as short as possible (grounding resistance value below 100 Ω) .
For applications where noise is a significant concern, it is recommended to connect an external noise filter to the input power supply.
power supply


| Pin | Name | Description |
|---|---|---|
| 1 | 5V | Feedback signal 5V power supply |
| 2 | GND | Feedback signal power supply GND |
| 3 | M1A- | Encoder signal A- / Hall signal U |
| 4 | M1A+ | Encoder signal A+ |
| 5 | M1B- | Encoder signal B- / Hall signal V |
| 6 | M1B+ | Encoder signal B+ |
| 7 | M1C- | Encoder signal C- / Hall signal W |
| 8 | M1C+ | Encoder signal C+ |
| 9 | M1S0 | Multi-line encoder U |
| 10 | M1S2 | Multi-line encoder W |
| 11 | M1S1 | Multi-line encoder V |
| 12 | NC | NC |

| Pin | Name | Description [Default] | Pin | Name | Description [Default] |
|---|---|---|---|---|---|
| 1 | X0 | Digital input X0 [START/STOP] | 2 | X1 | Digital input X1 [CCW/CW] |
| 3 | X2 | Digital input X2 [FREE] | 4 | GND | Signal ground |
| 5 | Y0 | Digital output Y0 [SPD-OUT] | 6 | GND | Signal ground |
| 7 | Y1 | Digital output Y1 [ALM-OUT] | 8 | STO-OUT | STO-OUT |
| 9 | A0X | Analog input 0 [SPD-IN] | 10 | STO-RET | STO-OUT-RETURN |
| 11 | GND | Signal ground | 12 | 5V-OUT | 5V Output (For I/O) |
| 13 | STO1 | Safe Torque Off 1 (5~30VDC) | 14 | 5V-OUT | 5V Output (For I/O) |
| 15 | STO2 | Safe Torque Off 2 (5~30VDC) | 16 | 5V-OUT | 5V Output (For I/O) |
| 17 | RS485_A | RS485 A | 18 | RS485_A | RS485 A |
| 19 | RS485_B | RS485 B | 20 | RS485_B | RS485 B |
| 21 | GND | Signal ground | 22 | GND | Signal ground |
| 23 | CANL | CANBUS L | 24 | CANL | CANBUS L |
| 25 | CANH | CANBUS H | 26 | CANH | CANBUS H |
| 27 | TXD | UART TX (Connect to RX) TTL 5V | 28 | RXD | UART RX (Connect to TX) TTL 5V |

| Work environment | Value |
|---|---|
| Operating ambient temperature | 0 ℃ to +40 ℃ (above 40 ℃, please use a fan to enhance heat dissipation) |
| Working environment humidity | < 85% RH (non- condensing) |

<!-- page 7 -->

should be used, rather than safety extra-low voltage supply (SELV).
### 3.2 3.2. Installation dimensions
Unit: millimeters
### 3.3 3.3. Connection diagram

<!-- fig doc_id=m1-um-en page=7 id=p7-f1 kind=dimension -->
[圖] 3.2. Installation dimensions
| Dimension | Value |
|---|---|
| [判讀] mounting hole pitch | 75.0 |
| [判讀] mounting hole pitch | 54.8 |
|  | 4.8 |
| [判讀] edge distance | 4.1 |
| [判讀] edge distance | 7.8 |
| [判讀] edge distance | 3.5 |
| [判讀] mounting hole pitch | 74.0 |
| [判讀] mounting hole pitch | 83.0 |
| [判讀] edge distance | 4.1 |
| [判讀] edge distance | 4.0 |
| [判讀] mounting hole pitch | 50.0 |
| [判讀] body depth | 62.9 |
|  | 65.9 |
|  | 90.0 |
|  | 23.46 |
|  | 32.62 |
|  | 62.9 |
|  | 72.3 |
Unit: millimeters
CN6 1 2 27 28
CN1 DC+ GND B+ W V U
CN4 11 1 12 2 ENC
CN5 8 1 STA PWR
<!-- /fig -->

<!-- page 8 -->

### 3.4 3.4. Digital input
The function and effective logic of each digital input can be configured via parameters. For detailed parameter information, please refer to the
document " M1-Communication Manual_UM-01-S0577 ".

<!-- fig doc_id=m1-um-en page=8 id=p8-f1 kind=wiring -->
[圖] 3.3. Connection diagram
| Connector / Block | Pin | Signal | Parts / Ratings / Notes |
|---|---|---|---|
| 驅動器 | | | 主迴路 |
| 驅動器 | | B+ | 20 ~ 58 VDC; Fuse; 參考規格58VDC 20A |
| 驅動器 | | DC+ | Fuse; 參考規格58VDC 1A |
| 驅動器 | | GND | |
| CN3 MB | 1 | MB- | |
| | 2 | MB+ | B+ |
| CN2 RGN-R | 1 | RGN- | 4A Max; (Ex: DC24V搭配6Ω); 50 ~ 100W; 功率依電源電壓與負載選擇 |
| | 2 | RGN+ | B+ |
| M | | U | |
| M | | V | |
| M | | W | |
| CN4 | | ENC/HALL | |
| CN6 I/O | 1 | X0 | +5VDC |
| | 2 | X1 | |
| | 3 | X2 | |
| CN6 | 4 | GND | |
| | 6 | GND | |
| CN6 | 5 | Y0 | R2; +5VDC; 5 ~ 40VDC; 15mA |
| | 7 | Y1 | R2 |
| CN6 | 9 | A0X | 0 ~ 5VDC |
| | 11 | GND | |
| CN6 | 17 | RS485A | RS485 HOST BUS |
| | 19 | RS485B | |
| | 21 | GND | |
| CN6 | 18 | RS485A | *120R 需要終端電阻時使用 |
| | 20 | RS485B | |
| UART (3.3V/5V) | 27 | TXD | RXD |
| | 28 | RXD | TXD |
| | 8 | STO-OUT | 5 ~ 30VDC; 5mA max |
| | 10 | STO-OUT RETURN | 6.2k ohm |
| CN6 | 13 | STO1 | |
| | 15 | STO2 | 5 ~ 30VDC |
| CN6 / CANBUS Host (CNAOPEN) | 23 | | |
| | 25 | | |
| CN6 | 23 | CANL | *120R 需要終端電阻時使用 |
| | 25 | CANH | |
<!-- /fig -->

<!-- page 9 -->

"Active" indicates when the parameter settings take effect.
A: It will respond immediately after setting.
C: After executing Configuration, the following is reflected
D: Feedback after reconnecting the power
The mode indicates the control mode to which this parameter applies.
S: Speed Mode
D: Duty Mode
P: Location mode
#### 3.4.1 3.4.1. Digital input parameters
Temporary register
(hexadecimal)
ID                 Field Name                                                            Describe                            Default       Effective   Model
EEP        RAM
06-01         Input X0 function           0600h       4200h       Direct input function settings                               1             C           S /D/P
0: NC (X0, X1)
06-02         Input X1 function           0601h       4201h       0: A-IN (A0X)                                                2             C           S /D/P
1: START/STOP (FWD)
06-03         Input X2 function           0602h       4202h       2: CCW/CW (REV)                                              8             C           S /D/P
5: FREE
06-05         Input X4 (A0X) function     0604h       4204h       6: STOP-MODE                                                 0             C           S /D/P
7: EBRAKE/ALM-RST
8: ALM-RST
9: STOP-MODE2
10: D0
11: D1
13: EBRAKE
14: SERVO-EN
17: STOP
21: EXT-ERROR
23: STO1
24: STO2
25: CW-LIMIT
26: CCW-LIMIT
06-06         Input X 5 (STO1)            0605h       4205h       Motor power failure 1                                        23            C           S /D/P
function                                            * Note: This is a safety circuit and cannot be changed.
06-07         Input X6 (STO2) function    0606h       4206h       Motor power failure 2                                        24            C           S /D/P
* Note: This is a safety circuit and cannot be changed.
06-04         X3 (Always on ON, input     0603h       4203h       The default state will be ON.                                0             C           S /D/P
06-08         0)                          0608h       4208h       The settings are the same as for direct input.
~           X7 (Always on ON, input     ~           ~           * Note: Do not assign START/STOP, FWD, or REV to these
06-14         0)                          060Dh       420Dh       inputs unless you do so intentionally to make the motor
~                                                   start operating immediately after power-on.
X 13 (Never-ending ON
input 0 )
06-15         SC/CC model                 060Eh       420Eh       0 : SC mode. Use START/STOP and CCW/CW input.                0             C           S /D/P
( Start - Stop/Direction                            1: CC mode. Use FWD and REV input.
Mode )
06-16         Input Actuation Logic       060Fh       420Fh       Configure the logic for the input terminals, with each bit   65535         C           S /D/P
corresponding to one input logic.
0: Open circuit/Active high; 1: Closed circuit/Active low
Bit 0: X0 Actuation Logic
B it 1: X1 Actuation Logic
B it 2: X2 Actuation Logic
B it 3: Reserved
Bit 4: AX 0 Actuation Logic
B it 5: STO1 Actuation Logic
Bit 6: STO2 Actuation Logic
Bits 7 ~ 15: Reserved

| ID | Field Name | Temporary register EEP (hexadecimal) | Temporary register RAM (hexadecimal) | Describe | Default | Effective | Model |
|---|---|---|---|---|---|---|---|
| 06-01 | Input X0 function | 0600h | 4200h | Direct input function settings<br>0: NC (X0, X1)<br>0: A-IN (A0X)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>23: STO1<br>24: STO2<br>25: CW-LIMIT<br>26: CCW-LIMIT | 1 | C | S /D/P |
| 06-02 | Input X1 function | 0601h | 4201h | Direct input function settings<br>0: NC (X0, X1)<br>0: A-IN (A0X)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>23: STO1<br>24: STO2<br>25: CW-LIMIT<br>26: CCW-LIMIT | 2 | C | S /D/P |
| 06-03 | Input X2 function | 0602h | 4202h | Direct input function settings<br>0: NC (X0, X1)<br>0: A-IN (A0X)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>23: STO1<br>24: STO2<br>25: CW-LIMIT<br>26: CCW-LIMIT | 8 | C | S /D/P |
| 06-05 | Input X4 (A0X) function | 0604h | 4204h | Direct input function settings<br>0: NC (X0, X1)<br>0: A-IN (A0X)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>23: STO1<br>24: STO2<br>25: CW-LIMIT<br>26: CCW-LIMIT | 0 | C | S /D/P |
| 06-06 | Input X 5 (STO1) function | 0605h | 4205h | Motor power failure 1<br>* Note: This is a safety circuit and cannot be changed. | 23 | C | S /D/P |
| 06-07 | Input X6 (STO2) function | 0606h | 4206h | Motor power failure 2<br>* Note: This is a safety circuit and cannot be changed. | 24 | C | S /D/P |
| 06-04<br>06-08 ~ 06-14 | X3 (Always on ON, input 0)<br>X7 (Always on ON, input 0)<br>X13 (Never-ending ON input 0) | 0603h<br>0608h ~ 060Dh[手冊疑似錯誤：06-08~06-14 共 7 個 ID，EEP/RAM 範圍 0608h~060Dh / 4208h~420Dh 僅 6 個位址；原文照留] | 4203h<br>4208h ~ 420Dh | The default state will be ON.<br>The settings are the same as for direct input.<br>* Note: Do not assign START/STOP, FWD, or REV to these inputs unless you do so intentionally to make the motor start operating immediately after power-on. | 0 | C | S /D/P |
| 06-15 | SC/CC model (Start - Stop/Direction Mode) | 060Eh | 420Eh | 0: SC mode. Use START/STOP and CCW/CW input.<br>1: CC mode. Use FWD and REV input. | 0 | C | S /D/P |
| 06-16 | Input Actuation Logic | 060Fh | 420Fh | Configure the logic for the input terminals, with each bit corresponding to one input logic.<br>0: Open circuit/Active high; 1: Closed circuit/Active low<br>Bit 0: X0 Actuation Logic<br>Bit 1: X1 Actuation Logic<br>Bit 2: X2 Actuation Logic<br>Bit 3: Reserved<br>Bit 4: AX 0 Actuation Logic<br>Bit 5: STO1 Actuation Logic<br>Bit 6: STO2 Actuation Logic<br>Bits 7 ~ 15: Reserved | 65535 | C | S /D/P |

<!-- page 10 -->

#### 3.4.2 3.4.2. Digital input function
- [1] START/STOP ( FWD )
[2] CCW/CW ( REV )
SC Mode (Start/Stop and CCW/CW Mode)
When in speed and DUTY control mode, if the START/STOP input is ON, the motor accelerates and runs in the direction set by the CCW/CW input at
the rate set by the acceleration time setting. If the START/STOP input is OFF, the motor will stop at the rate set by the deceleration time setting.
The stop mode input can change the way the motor stops.
If the C C W/CW input is OFF, the operating direction is set to clockwise. If the C C W/CW input is ON, the operating direction is set to
counterclockwise.
the target direction is changed during motor operation , the motor decelerates to approximately zero speed and then accelerates to the new set
direction.
CC mode (FWD and REV modes)
If the FWD input is ON, the motor accelerates and runs clockwise at the rate set by the acceleration time setting. If the FWD input is OFF, the motor
stops.
If the REV input is ON, the motor accelerates and runs counterclockwise at the rate set by the acceleration time setting. If the REV input is OFF, the
motor stops.
The stop mode input can change the way the motor stops.
Note that if FWD and REV are turned on at the same time, the motor will stop.
Note that other inputs take precedence over FWD (START/STOP) and REV (CCW/CW) inputs.
- [ 5 ] FREE
If the FREE input is ON, motor excitation is canceled . This may cause the motor to stop due to inertia (free stop ).
Notice Free input takes precedence over other inputs.
Note that when parameter "01-10 M1 Drive Enable" is 1, and the FREE input is ON, MBRAKE can be released. Extra caution should be exercised when
the motor is pulled by external force.
- [ 6 ] Stop mode
The stop mode input determines how the motor stops. If the STOP MODE input is OFF, the motor will stop at the rate set by the deceleration time
setting. If the STOP MODE input is ON, the motor will stop immediately (dynamic braking).
- [ 7 ] EBRAKE / ALM-RST
The EBRAKE / ALM-RST input is used as the EBRAKE input during normal operation .
When an alarm is triggered (protection function activated and motor stops), E BRAKE / The ALM-RST input is used as an alarm reset input.
- [ 8 ] ALM-RST
To disable the protection function and restart the drive system, set the ALM-RST input to OFF for a minimum duration of 0.5 seconds, and then set it
to ON for a minimum duration of 0.5 seconds. The drive system will be enabled after the next shutdown delay .
Note that some protection functions cannot be reset via the ALM-RST input. These alarms must be reset by powering on.
- [ 10.11 ] D0 .D1
Numeric index operation data number selection bit. When the operation data selection bit is not used, it is in the OFF state (0).
Operation data              D1            D0
number
0                    OFF           OFF
1                    OFF           ON
2                    ON            OFF
3                    ON            ON
- [ 13 ] EBRAKE
Setting the EBRAKE input to ON while the motor is running will immediately stop the motor (dynamic braking).
When the EBRAKE input is ON, the motor is stopped (operation is not allowed).
when the EBRAKE input is OFF .
To start the motor, be sure to set the E BRAKE input to OFF.
Note that EBRAKE input takes precedence over all other inputs except FREE input.
- [ 14 ] SERVO-EN
The parameter "01-10 M1 Driver-Enable " is either 1 or 2 .
When the SERVO-EN input is OFF, motor excitation is canceled. This may cause the motor to stop due to inertia (free stop).

| Operation data number | D1 | D0 |
|---|---|---|
| 0 | OFF | OFF |
| 1 | OFF | ON |
| 2 | ON | OFF |
| 3 | ON | ON |

<!-- page 11 -->

The motor status will be 6 ( WAIT/INHIBT/SERVO OFF).
Note that when parameter 01-10 is set to 1, M- BRAKE is controlled by the FREE input.
Note that when parameter 01-10 is set to 2, and the motor status is 6, M BRAKE will be released (WAIT/INHIBT/SERVO OFF) .
Parameter " 01-10 M 1" Driver-Enable is 0 :
After power-on, the motor status automatically changes to 6 (WAIT/INHIBT/SERVO OFF) . SERVO-EN input is not used.
- [ 17 ] stop
When the motor is running, setting the STOP input to ON will stop the motor at the rate set by the deceleration time. The stop mode input can change
the way the motor stops.
To start the motor, be sure to set the STOP input to OFF.
- [ 21 ] External error
When the EXT-ERROR input is ON, an external stop alarm will be generated. The driver will activate its protection function, cutting off the motor
power supply (unless otherwise affected by external forces, the motor will stop on its own).
To reset the external stop alarm, be sure to set the EXTERROR input to OFF.
- [ 25 ] C W-LIMIT
When the CW-LIMIT input is ON, the motor can no longer perform CW (FWD) operation. CCW (REV) operation is allowed.
- [ 26 ] C CW-LIMIT
When the CCW-LIMIT input is ON, the motor can no longer perform CCW (REV) operation. CW (FWD) operation is allowed.
- [ 23.24 ] STO1/STO2
If either STO1 or STO2 input is OFF, motor excitation is canceled. This may cause the motor to stop due to inertia (free stop). The motor status will be 9
(STO).
To start the motor, make sure both STO1 and STO2 are set to ON.
### 3.5 3.5. Digital output
#### 3.5.1 3.5.1. Digital output parameters
Temporary register
(hexadecimal)
ID              Field Name                                                               Describe                                  Default   Effective   Model
E EP          RAM
06-17          Output Y 0 function          0610h        4210h        directly outputting Y0~Y1 contacts.                            1             C           S /D/P
high-speed direct output of YH0~YH3 contacts.
06-18          Output Y1 function           0611h        4211h        0: NC                                                          2             C           S /D/P
1: SPD-OUT
2: ALM-OUT
3: BUSY-OUT
4: VA-OUT
5: EN-OUT
6: ALM-PULSE
7: BUS-ALM-PULSE
11: RUN-OUT
12: DIR-OUT
1 5 : VA-OUT2
1 6 : VA-EN-OUT
17: RELAY-OUT
18: SAFETY_STOP_OUT
20: RGN-OUT
22: STO-OUT
23: STO-OUT2
06-19          Output Y2 ( MB )             0612h        4 212h       0 = NC                                                         13            C           S /D/P
function                                               13 = MBRAKE
14 = MBRAKE-RELEASE
06-23          reserve                      0616h        4216h        reserve                                                        -             -           -
~                                           ~            ~

| ID | Field Name | Temporary register EEP (hexadecimal) | Temporary register RAM (hexadecimal) | Describe | Default | Effective | Model |
|---|---|---|---|---|---|---|---|
| 06-17 | Output Y 0 function | 0610h | 4210h | directly outputting Y0~Y1 contacts.<br>high-speed direct output of YH0~YH3 contacts.<br>0: NC<br>1: SPD-OUT<br>2: ALM-OUT<br>3: BUSY-OUT<br>4: VA-OUT<br>5: EN-OUT<br>6: ALM-PULSE<br>7: BUS-ALM-PULSE<br>11: RUN-OUT<br>12: DIR-OUT<br>15: VA-OUT2<br>16: VA-EN-OUT<br>17: RELAY-OUT<br>18: SAFETY_STOP_OUT<br>20: RGN-OUT<br>22: STO-OUT<br>23: STO-OUT2 | 1 | C | S /D/P |
| 06-18 | Output Y1 function | 0611h | 4211h | directly outputting Y0~Y1 contacts.<br>high-speed direct output of YH0~YH3 contacts.<br>0: NC<br>1: SPD-OUT<br>2: ALM-OUT<br>3: BUSY-OUT<br>4: VA-OUT<br>5: EN-OUT<br>6: ALM-PULSE<br>7: BUS-ALM-PULSE<br>11: RUN-OUT<br>12: DIR-OUT<br>15: VA-OUT2<br>16: VA-EN-OUT<br>17: RELAY-OUT<br>18: SAFETY_STOP_OUT<br>20: RGN-OUT<br>22: STO-OUT<br>23: STO-OUT2 | 2 | C | S /D/P |
| 06-19 | Output Y2 (MB) function | 0612h | 4212h | 0 = NC<br>13 = MBRAKE<br>14 = MBRAKE-RELEASE | 13 | C | S /D/P |
| 06-23 ~ 06-28 | reserve | 0616h ~ 061Bh | 4216h ~ 421Bh | reserve | - | - | - |

<!-- page 12 -->

06-28                                   061Bh        421Bh
06-29        M BRAKE                    0 61 Ch      421Ch       0: Brake voltage is the same as main power supply               0            C         S /D/P
(Electromagnetic Brake)                             Other setting examples :
Control                                             50: Brake voltage = Main power supply * 50% PWM
2050: Brake voltage = 2.0 seconds after the brake is
powered on by the main power supply , the main voltage
changes.
Power supply * 50% PWM .
unless you have verified the requirements for releasing the
electromagnetic brake .
06-30        Speed Range (VA)           061Dh        421Dh       When the difference between the current motor speed             1 00         C         S /D/P
and the commanded speed is less than this setting, VA -
OUT
The output is ON .
0 ~ 1,000 r/min .
06-31        EN-OUT speed               061Eh        421Eh       When the motor's current speed is higher than this              1000         C         S /D/P
setting, the EN-OUT output will be ON .
200 ~ 10,000 r/min
06-32        Output logic               061Fh        421Fh       to ON is configured , and the set value is converted to 2.      6 5535       C         S /D/P
After the number system is established, each bit
corresponds to an input actuation logic.
Bit 0: Y0 Actuation Logic
Bit 1: Y1 Actuation Logic
Bit 2: YH0 Actuation Logic
Bit 3: YH1 Actuation Logic
Bit 4: YH2 Actuation Logic
Bit 5: YH3 Actuation Logic
Bits 6 to 15: Reserved
08-16        M1 : ENC-OUT               080Fh        440Fh       SPD-OUT output divider for encoder feedback.                    0            C         S /D/P
frequency divider                                   Set this value to 0 (disable) or greater than 100.
#### 3.5.2 3.5.2. Digital output function
- [1] SPD - OUT
Motor speed pulse output.
For Hall feedback
For an 8-pole motor, there will be 12 pulses per revolution.
Motor speed = (SPD_OUT frequency [Hz]) / 12) * 60.
For encoder feedback
When the parameter "08-16 M1 ENC-OUT div id er" is 0 At that time, SPD-OUT is disabled.
Number of pulses per motor revolution = (encoder resolution * 2 / frequency divider ) .
Note: The divisor should be at least 100.
per channel and 100 frequency dividers: the number of pulses per motor revolution = (2500 * 2 / 100) = 50.
Motor speed = (SPD_OUT frequency [Hz] / 50) * 60.
- [ 2 ] ALM - OUT
When the protection function (alarm) is activated and the motor status is 5 (fault status), the ALM-OUT output is ON .
there is no protection function (alarm) action and the motor status is not 5 (fault status), the ALM -OUT output is OFF.
- [ 3 ] BUSY - OUT
-OUT output is off when motor energization is canceled . The BUSY-OUT output is on when the motor is energized (powered) by the driver .
- [ 4 ] VA - OUT
When the difference between the actual speed of the motor and the commanded speed is less than the setting value of parameter "06-30 Speed
Range (VA)", VA-OUT output is ON.
- [ 5 ] EN - OUT

| ID | Field Name | Temporary register EEP (hexadecimal) | Temporary register RAM (hexadecimal) | Describe | Default | Effective | Model |
|---|---|---|---|---|---|---|---|
| 06-28 |  | 061Bh | 421Bh |  |  |  |  |
| 06-29 | M BRAKE (Electromagnetic Brake) Control | 0 61 Ch | 421Ch | 0: Brake voltage is the same as main power supply<br>Other setting examples:<br>50: Brake voltage = Main power supply * 50% PWM<br>2050: Brake voltage = 2.0 seconds after the brake is powered on by the main power supply, the main voltage changes.<br>Power supply * 50% PWM.<br>unless you have verified the requirements for releasing the electromagnetic brake. | 0 | C | S /D/P |
| 06-30 | Speed Range (VA) | 061Dh | 421Dh | When the difference between the current motor speed and the commanded speed is less than this setting, VA-OUT<br>The output is ON.<br>0 ~ 1,000 r/min. | 1 00 | C | S /D/P |
| 06-31 | EN-OUT speed | 061Eh | 421Eh | When the motor's current speed is higher than this setting, the EN-OUT output will be ON.<br>200 ~ 10,000 r/min | 1000 | C | S /D/P |
| 06-32 | Output logic | 061Fh | 421Fh | to ON is configured, and the set value is converted to 2.<br>After the number system is established, each bit corresponds to an input actuation logic.<br>Bit 0: Y0 Actuation Logic<br>Bit 1: Y1 Actuation Logic<br>Bit 2: YH0 Actuation Logic<br>Bit 3: YH1 Actuation Logic<br>Bit 4: YH2 Actuation Logic<br>Bit 5: YH3 Actuation Logic<br>Bits 6 to 15: Reserved | 6 5535 | C | S /D/P |
| 08-16 | M1 : ENC-OUT frequency divider | 080Fh | 440Fh | SPD-OUT output divider for encoder feedback.<br>Set this value to 0 (disable) or greater than 100. | 0 | C | S /D/P |

<!-- page 13 -->

When the motor speed is higher than the setting value of parameter "06-31 EN-OUT Speed", the EN-OUT output will be ON.
- [ 6 ] ALM -PULSE
When the preventative function (alarm) is active, the ALM-PULSE output will generate a pulse corresponding to the fault error code. The pulse pattern
is the same as that of the ALM-LED.
For example , if an overload alarm (error code 2 ) is activated, the ALM-PULSE will repeat the following pattern until the alarm is reset.
- [ 7 ] BUSY-ALM - PULSE
During normal operation , the BUSY-ALM-PULSE output operates as BUSY-OUT .
When an alarm is triggered ( the protection function is activated and the motor stops ), the BUSY-ALM-PULSE output is used as the ALM-PULSE
output.
- [ 11 ] R UN - OUT
When the motor is running, RUN-OUT is " ON ".
When the motor is stationary, RUN-OU is " OFF ".
- [1 2 ] DIR - OUT
When the motor is in CW (FWD) operation mode, the DIR-OUT output is turned off .
When the motor is in CCW(REV) operation mode, the DIR-OUT output is ON .
When the motor is not moving, the DIR-OUT output remains in its last state .
- [1 5 ] VA - OUT2
effective when the instruction speed is not zero .
- [1 6 ] VA - EN - OUT
When the motor speed is lower than the setting value of parameter "06-31 EN-OUT Speed ", the VA-EN-OUT output is turned off.
When the motor speed exceeds the setting value of parameter "06-31 EN-OUT Speed ", VA-EN-OUT output will activate.
- [1 8 ] SAFETY - STOP - OUT
When an anomaly occurs , the Fault Reaction mechanism can be triggered according to parameters 05-26/05-27, allowing you to set whether a
specific Alarm Code will slow down or stop .
If the Fault Reaction mechanism is triggered, causing the alert to occur later, SAFETY - STOP - OUT will output ON first .
The output is OFF when the motor status leaves 5 (FAULT), 6 (WAIT), or 9 (STO) .
- [ 22/23 ] STO - OUT / STO - OUT - RETURN
When both STO1 and STO2 are energized, the drive disengages from the STO and can output power. At this time, the STO  - OUT and STO - OUT -
RETURN indicates an open circuit state.
When either STO1 or STO2 is not powered, the drive enters STO mode, prohibiting power output . - OUT and STO - OUT - RETURN indicates a short
circuit.
## 4 4. OPERATE
The M1 motor driver can be controlled via direct I/O, RS485, or CANOpen, depending on the control mode and user settings.
### 4.1 4.1. Motor status description
NO.            Motor status                                       Situation (Parameters M1/M2)                                Electromagnetic brake output * 1
0         STOP                 Speed or Duty mode (01-11/01-27=0 or 1) , and easy position remains off (08-11=0 or 1).    Locked ( no power )
1) The state when the motor is stopped (S/S , FWD , REV , etc. signals are OFF) .
2         RUN                  The motor is running in speed or duty mode.                                                Release ( energize )
3         BRAKE                When BRAKE is ON , the motor is in braking mode.                                           ( energized ) before it stops.
It has lower priority than FREE , FAULT , and SERVO-OFF .                                  The motor locks itself after
stopping ( no power ).

<!-- fig doc_id=m1-um-en page=13 id=p13-f1 kind=waveform -->
[圖] [6] ALM-PULSE
one pattern
ON OFF ON OFF Silent (OFF)
30 msec 30 msec 30 msec 30 msec 210 msec
<!-- /fig -->

| NO. | Motor status | Situation (Parameters M1/M2) | Electromagnetic brake output * 1 |
|---|---|---|---|
| 0 | STOP | Speed or Duty mode (01-11/01-27=0 or 1), and easy position remains off (08-11=0 or 1).<br>1) The state when the motor is stopped (S/S , FWD , REV , etc. signals are OFF). | Locked ( no power ) |
| 2 | RUN | The motor is running in speed or duty mode. | Release ( energize ) |
| 3 | BRAKE | When BRAKE is ON, the motor is in braking mode.<br>It has lower priority than FREE, FAULT, and SERVO-OFF. | ( energized ) before it stops.<br>The motor locks itself after stopping ( no power ). |

<!-- page 14 -->

4         FREE                     When FREE is ON , the motor is in an unexcited state.                                          Release ( energize )
Its priority is lower than FAULT and SERVO-OFF .
5         FAULT                    An alarm is triggered, the motor stops, and it is not energized.                               Released ( energized ) when FREE is
It has lower priority than SERVO-OFF .                                                         ON .
FREE is OFF , it is locked ( no
power ).
6         WAIT/INHIBIT             The motor will not be energized and the driver will not output anything if any of the          Released at time 2 on 01-10/01-26
(SERVO OFF)              following conditions occur :                                                                   ( through)
SERVO-ON is OFF and 01-10/01-26 is 1 or 2 ( SERVO-ON command is required to                    electricity )
enable ) .                                                                                     01-10/01-26 is 0 or 1 and FREE
(B+) is lower than the undervoltage protection voltage during power-on ( this situation        When ON , it is released
will occur during power-on).                                                                   ( energized ).
CTRL+ provides power , but B+ does not .
7         MOVING (SERVO)           Position mode (01-11/01-27 is 2 ) , and driver enabled (SERVO-ON is ON ) .                     Release ( energize )
ON)
8         SLIGHT-                  maintains the position at up to 50% of its rated output.                                       Release ( energize )
POSKEEPING               ( When 01-15/01-31 is set to 2 )
9         STO                      If either STO1 or STO2 is not satisfied, the motor will not be energized, and the driver       Release ( energize )
will not output :
* 1. Electromagnetic brake output: Release = Closed circuit, Lock = Open circuit.
### 4.2 4.2. Operating data and torque limiting function
Operating data can be used to set the motor's operating speed, output duty ( Duty mode only), torque limit current, acceleration, or deceleration.
Users can preset operating data in the EEP or set the RAM address through communication (RS232/RS485/CAN) during operation.
Each operation data has 4 data points, which can be selected through the operation data number set by the D0 and D1 (input or command) indexes.
Temporary register
(hexadecimal)
ID                  Field Name                                                            Describe                        Default      Effective         Model
EEP         RAM
03-01 ~           M1 Digital Rotary Headset         0300h ~       3F00h ~       Shaft 1 is used for digital control of     60 ~              3000          A
03-04             No. 0 ~                           0303h         3F03h         motor speed and position control.          10000 r/min
M1 Digital Rotary Headset
No. 3
03-05 ~           M 1 Duty No. 0 ~                  0304h ~       3F04h ~       Shaft 1 is used for the motor output       0 ~ 1000          100           A
03-08             M 1 Duty No. 3                    0307h         3F07h         Duty mode .                                ( 1 = 0.01%)
03-09 ~           M1 Digital Torque Limiter No.     0308h ~       3F08h ~       Torque limit for shaft 1 motor .           0 ~ 2000          2000          A
03-12             0~                                030Bh         3F0Bh                                                    ( 1=0.01%)
M1 Digital Torque Limiter No.
3
04-01 ~           M1 Digital Acceleration Time      0400h ~       4000h ~       Acceleration time of motor 1 on shaft      100 ~ 15000       1000          A
04-04             No. 0 ~                           0404h[手冊不一致：04-04 結尾位址依同表規則（04-01~04-04 共 4 個 ID）應為 0403h／4003h，本頁表格列已依 R7 修正]         4004h         1.                                         (1 = 1 ms )
M1 Digital Acceleration Time                                  Speed: 0 to 3000 RPM
No. 3                                                         Duty : 0 to 100.0 %
04-05 ~           M1 Digital Deceleration Time      0404h[手冊不一致：p14 M1 Digital Deceleration Time 與 p15 M1 Digital Softening Time都印 ID 04-05 ~ 04-08、位址 0404h ~ 0407h / 4004h ~ 4007h，本手冊未列 04-09 ~ 04-12。兩種讀法都成立，待工程部確認：(a) 減速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、緩加速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh；(b) 緩加速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、減速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh（同 LC1 通訊手冊與 DEV M2 編排）] ~       4004h ~       Shaft 1 motor deceleration time.           100 ~ 15000       1000          A
04-08             No. 0 ~                           0 407h        4 007h        Speed : 3000 to 0 RPM                      (1 = 1 ms )
M1 Digital Deceleration Time                                  Duty : 100.0 to 0%
No. 3
- Torque limiting function
Temporary register
(hexadecimal)
ID                   Field Name                                                                   Describe                              Default    Effective    Model
EEP          RAM

| NO. | Motor status | Situation (Parameters M1/M2) | Electromagnetic brake output * 1 |
|---|---|---|---|
| 4 | FREE | When FREE is ON, the motor is in an unexcited state.<br>Its priority is lower than FAULT and SERVO-OFF. | Release ( energize ) |
| 5 | FAULT | An alarm is triggered, the motor stops, and it is not energized.<br>It has lower priority than SERVO-OFF. | Released ( energized ) when FREE is ON.<br>FREE is OFF, it is locked ( no power ). |
| 6 | WAIT/INHIBIT (SERVO OFF) | The motor will not be energized and the driver will not output anything if any of the following conditions occur:<br>SERVO-ON is OFF and 01-10/01-26 is 1 or 2 (SERVO-ON command is required to enable).<br>(B+) is lower than the undervoltage protection voltage during power-on (this situation will occur during power-on).<br>CTRL+ provides power, but B+ does not. | Released at time 2 on 01-10/01-26 (through electricity).<br>01-10/01-26 is 0 or 1 and FREE When ON, it is released (energized). |
| 7 | MOVING (SERVO ON) | Position mode (01-11/01-27 is 2), and driver enabled (SERVO-ON is ON). | Release ( energize ) |
| 8 | SLIGHT-<br>POSKEEPING | maintains the position at up to 50% of its rated output.<br>( When 01-15/01-31 is set to 2 ) | Release ( energize ) |
| 9 | STO | If either STO1 or STO2 is not satisfied, the motor will not be energized, and the driver will not output: | Release ( energize ) |
| * 1. Electromagnetic brake output: Release = Closed circuit, Lock = Open circuit. |  |  |  |

| ID | Field Name | Temporary register EEP (hexadecimal) | Temporary register RAM (hexadecimal) | Describe | Default | Effective | Model |
|---|---|---|---|---|---|---|---|
| 03-01 ~ 03-04 | M1 Digital Rotary Headset No. 0 ~ M1 Digital Rotary Headset No. 3 | 0300h ~ 0303h | 3F00h ~ 3F03h | Shaft 1 is used for digital control of motor speed and position control. | 60 ~ 10000 r/min | 3000 | A |
| 03-05 ~ 03-08 | M1 Duty No. 0 ~ M1 Duty No. 3 | 0304h ~ 0307h | 3F04h ~ 3F07h | Shaft 1 is used for the motor output Duty mode. | 0 ~ 1000 (1 = 0.01%) | 100 | A |
| 03-09 ~ 03-12 | M1 Digital Torque Limiter No. 0 ~ M1 Digital Torque Limiter No. 3 | 0308h ~ 030Bh | 3F08h ~ 3F0Bh | Torque limit for shaft 1 motor. | 0 ~ 2000 (1=0.01%) | 2000 | A |
| 04-01 ~ 04-04 | M1 Digital Acceleration Time No. 0 ~ M1 Digital Acceleration Time No. 3 | 0400h ~ 0403h[原印 0400h ~ 0404h，依同表 04-01~04-04 共 4 個 ID（同表 03-01~03-04 = 0300h~0303h）、04-05 起於 0404h 修正，同 R6] | 4000h ~ 4003h[原印 4000h ~ 4004h，依同表 04-01~04-04 共 4 個 ID（同表 03-01~03-04 = 0300h~0303h）、04-05 起於 0404h 修正，同 R6] | Acceleration time of motor 1 on shaft 1.<br>Speed: 0 to 3000 RPM<br>Duty: 0 to 100.0 % | 100 ~ 15000 (1 = 1 ms) | 1000 | A |
| 04-05 ~ 04-08[手冊不一致：p14 M1 Digital Deceleration Time 與 p15 M1 Digital Softening Time都印 ID 04-05 ~ 04-08、位址 0404h ~ 0407h / 4004h ~ 4007h，本手冊未列 04-09 ~ 04-12。兩種讀法都成立，待工程部確認：(a) 減速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、緩加速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh；(b) 緩加速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、減速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh（同 LC1 通訊手冊與 DEV M2 編排）] | M1 Digital Deceleration Time No. 0 ~ M1 Digital Deceleration Time No. 3 | 0404h ~ 0407h | 4004h ~ 4007h | Shaft 1 motor deceleration time.<br>Speed: 3000 to 0 RPM<br>Duty: 100.0 to 0% | 100 ~ 15000 (1 = 1 ms) | 1000 | A |

<!-- page 15 -->

03-13          M1 Torque Limiting Stall      030Ch        3F0Ch       The motor is protected when starting due to torque               3,000    C           S/D/P
Alarm                                                  limitations.
* Requires the use of parameter "05-15 Overcurrent
Protection Setting " .
05-15 When Bit1 is set to 0 :
0: Continuous output ( protection not activated )
1 ~ 65535: Cumulative time of output current exceeding
torque limit
Overload is initiated after the allowed time has elapsed
and the stall has exceeded the set time.
Protection ( unit: milliseconds)
05-15 When Bit1 is set to 1 :
0: Overload protection is activated immediately upon
torque-limited startup.
1 ~ 65535: Cumulative time of output current exceeding
torque limit
Overload will be activated after the allowed time has
elapsed and the set time has been exceeded.
Protection ( unit: milliseconds)
03-14          M1 exceeds the torque         030Dh        3F0Dh       The permissible time for the output current to exceed            3 00     C           S/D/P
limit allowable time                                   the torque limit ( in 0.1 sec).
03-15          M1 below torque limit         030Eh        3F0Eh       When the output current is lower than the torque limit           6 00     C           S/D/P
recovery time                                          for this period of time, the torque 
Restriction mechanism lifted ( unit : 0.1 sec)
- Advanced operation data
Temporary register
(hexadecimal)
ID                 Field Name                                                          Describe                               Default        Effective   Model
EEP         RAM
04-05~         M1 Digital Softening Time    0404h[手冊不一致：p14 M1 Digital Deceleration Time 與 p15 M1 Digital Softening Time都印 ID 04-05 ~ 04-08、位址 0404h ~ 0407h / 4004h ~ 4007h，本手冊未列 04-09 ~ 04-12。兩種讀法都成立，待工程部確認：(a) 減速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、緩加速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh；(b) 緩加速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、減速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh（同 LC1 通訊手冊與 DEV M2 編排）] ~      4004h ~     When controlling the speed of shaft 1, the S-curve    1 ~ 15000            1           A
04-08          No. 0~                       0407h        4007h       is set. Acceleration change time. (Position control   (1 = 1ms)
M1 Digital Softening Time                             is ineffective.)                                      Setting it to 1 is
No.. 3                                                                                                      invalid.
04-13~         M1 Digital Deceleration      040Ch ~      400Ch ~     When controlling the speed of shaft 1, the S-curve    Setting it to 1 is   1           A
04-16          Time No. 0~                  040Fh        400Fh       is set. The deceleration change time is also          invalid.
M1 Digital Deceleration                               considered. (Position control is ineffective.)
Time No. 3
### 4.3 4.3. Control mode setting
There are three control modes (speed mode, Duty mode, and position mode), which can be selected through parameters.
#### 4.3.1 4.3.1. Control method setting parameters
Temporary register
(hexadecimal)
ID                  Field Name                                                              Describe                             Default     Effective       Model
EEP        RAM
01-11          M1 control mode                010Ah        3D0Ah        0 : Speed (closed loop)                                    0            C           S /D/P
1: Duty (Open Loop)
2: Location ( Multi-drive)
01-12          M1 Duty / Speed OP Mode        010Bh        3D0Bh        Duty and speed operation modes (command source             0            C           D/P
selection).
0 : A 0 X / A 1 X ( Analog Input)
1 : Digital (parameter control)
2 : XH0 PFM ( Pulse Frequency )
3 : XH0 PWM
4 : Multi -Drive Lite
5 : Analog signal throttle

| ID | Field Name | Temporary register EEP (hexadecimal) | Temporary register RAM (hexadecimal) | Describe | Default | Effective | Model |
|---|---|---|---|---|---|---|---|
| 03-13 | M1 Torque Limiting Stall Alarm | 030Ch | 3F0Ch | The motor is protected when starting due to torque limitations.<br>* Requires the use of parameter "05-15 Overcurrent Protection Setting".<br>05-15 When Bit1 is set to 0:<br>0: Continuous output (protection not activated)<br>1 ~ 65535: Cumulative time of output current exceeding torque limit<br>Overload is initiated after the allowed time has elapsed and the stall has exceeded the set time.<br>Protection (unit: milliseconds)<br>05-15 When Bit1 is set to 1:<br>0: Overload protection is activated immediately upon torque-limited startup.<br>1 ~ 65535: Cumulative time of output current exceeding torque limit<br>Overload will be activated after the allowed time has elapsed and the set time has been exceeded.<br>Protection (unit: milliseconds) | 3,000 | C | S/D/P |
| 03-14 | M1 exceeds the torque limit allowable time | 030Dh | 3F0Dh | The permissible time for the output current to exceed the torque limit (in 0.1 sec). | 3 00 | C | S/D/P |
| 03-15 | M1 below torque limit recovery time | 030Eh | 3F0Eh | When the output current is lower than the torque limit for this period of time, the torque...<br>Restriction mechanism lifted ( unit : 0.1 sec) | 6 00 | C | S/D/P |

| ID | Field Name | Temporary register EEP (hexadecimal) | Temporary register RAM (hexadecimal) | Describe | Default | Effective | Model |
|---|---|---|---|---|---|---|---|
| 04-05~04-08[手冊不一致：p14 M1 Digital Deceleration Time 與 p15 M1 Digital Softening Time都印 ID 04-05 ~ 04-08、位址 0404h ~ 0407h / 4004h ~ 4007h，本手冊未列 04-09 ~ 04-12。兩種讀法都成立，待工程部確認：(a) 減速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、緩加速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh；(b) 緩加速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、減速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh（同 LC1 通訊手冊與 DEV M2 編排）] | M1 Digital Softening Time No. 0~ M1 Digital Softening Time No. 3 | 0404h ~ 0407h | 4004h ~ 4007h | When controlling the speed of shaft 1, the S-curve is set. Acceleration change time. (Position control is ineffective.) | 1 ~ 15000 (1 = 1ms)<br>Setting it to 1 is invalid. | 1 | A |
| 04-13~04-16 | M1 Digital Deceleration Time No. 0~ M1 Digital Deceleration Time No. 3 | 040Ch ~ 040Fh | 400Ch ~ 400Fh | When controlling the speed of shaft 1, the S-curve is set. The deceleration change time is also considered. (Position control is ineffective.) | Setting it to 1 is invalid. | 1 | A |

| ID | Field Name | Temporary register EEP (hexadecimal) | Temporary register RAM (hexadecimal) | Describe | Default | Effective | Model |
|---|---|---|---|---|---|---|---|
| 01-11 | M1 control mode | 010Ah | 3D0Ah | 0 : Speed (closed loop)<br>1: Duty (Open Loop)<br>2: Location ( Multi-drive) | 0 | C | S/D/P |
| 01-12 | M1 Duty / Speed OP Mode | 010Bh | 3D0Bh | Duty and speed operation modes (command source selection).<br>0 : A 0 X / A 1 X ( Analog Input)<br>1 : Digital (parameter control)<br>2 : XH0 PFM ( Pulse Frequency )<br>3 : XH0 PWM<br>4 : Multi-Drive Lite<br>5 : Analog signal throttle | 0 | C | D/P |

<!-- page 16 -->

| ID | Field Name | Temporary register EEP (hexadecimal) | Temporary register RAM (hexadecimal) | Describe | Default | Effective | Model |
|---|---|---|---|---|---|---|---|
| 01-12 | M1 Duty / Speed OP Mode | 010Bh | 3D0Bh | 6 : Pulse signal throttle<br>7: A0X/Digital switch (only applicable to Speed Mode) |  |  |  |

Control mode setting method
-          Step 1: Set the parameter "01-11 M1 Control Mode".
-          Step 2: Set the parameter "01-12 M1 Duty/Speed OP mode" (only applicable to speed and duty modes).
### 4.4 4.4. Speed Mode
The motor is controlled using its speed as the primary operating data.
#### 4.4.1 4.4.1. Using speed mode parameter settings
-          The parameter “01-11 M1 Control Mode” is set to 0.
-          the parameter "01-12 M1 Duty/Speed OP mode" according to the command source to be used .
Speed mode command parameters
Temporary register
(hexadecimal)
ID                     Field Name                                                                Describe                           Default      Effective   Model
EEP         RAM
02-01             Speed limit                       0200h        3E00h        Only when parameters 01-12 / 01-28 is valid when it     3,000         C           S
is 0, 2 or 3.
100~10,000 r/min.
02-02             Speed limit                       0201h        3E01h        Only when parameters 01-12 / 01-28 is valid when it     85            C           S
is 0, 2 or 3.
Encoder: 1～10000 r/min
Hall : 60 ~ 10000 r/min
02-09             Analog input range                0208h        3E08h        0 :0 ~ 5V                                               0             C           S /D
1 :0 ~ 10V
02-10             External command signal           0209h        3E09h        Only when parameters 01-12 / 01-28 is valid when it     7 08          C           S /D
gain (control input gain)                                   is 0, 2 or 3.
( unit: r/min)
Voltage speed regulation: 0 ~ 10,000 r/min (100%)
per V
PFM speed adjustment: 0 ~ 10,000 r/min (100%) per
200Hz
PWM speed control 0 ~ 10,000 r/min (100%) per 10%
02-11             External command signal           020Ah        3E0Ah        Only when parameters 01-12 / 01-28 It is valid when     10            C           S /D
OFFSET (control input offset)                               the value is 0, 2 or 3.
External adjustment signal voltage /PFM/PWM
OFFSET.
( Unit : 0.01V / 2Hz / 0.1%)
02-12             External command signal           020Bh        3E0Bh        Only when parameters 01-12 / 01-28 is valid when it     85            C           S /D
OFFSET corresponds to the                                   is 0, 2 or 3.
rotational speed (offset                                    External adjustment signal OFFSET corresponds to the
factor ).                                                   rotational speed ( in r/min).
02-25             Throttle type                     0218h        3E18h        0 : S ingle-ended                                       0             C           S /D
1 : Single-ended reverse
2 : Wig-wag
3 : Wig-wag reverse
4 : Unipolar
#### 4.4.2 4.4.2. Speed Operation Mode (OP Mode) )
0 1-12                                                                                          Acceleration    deceleration
Speed                                                                     Torque Limiting
M1 OP mode                                                                                            time            time
0                    A0X Analog Input                                                       is accessed through the RAM temporary storage (the
1                    By manipulating the data RAM registers.                                data number can be selected based on the D0/D1
2                    X0 PFM ( pulse frequency).                                             input ).
3                    X0 PWM

| ID | Field Name | Temporary register EEP (hexadecimal) | Temporary register RAM (hexadecimal) | Describe | Default | Effective | Model |
|---|---|---|---|---|---|---|---|
| 02-01 | Speed limit | 0200h | 3E00h | Only when parameters 01-12 / 01-28 is valid when it is 0, 2 or 3.<br>100~10,000 r/min. | 3,000 | C | S |
| 02-02 | Speed limit[手冊不一致：02-02 在 p16 參數表印 Speed limit，p17 本文為 Speed Lower Limit；各處照原文保留] | 0201h | 3E01h | Only when parameters 01-12 / 01-28 is valid when it is 0, 2 or 3.<br>Encoder: 1 ~ 10000 r/min<br>Hall: 60 ~ 10000 r/min | 8 5 | C | S |
| 02-09 | Analog input range | 0208h | 3E08h | 0 :0 ~ 5V<br>1 :0 ~ 10V | 0 | C | S /D |
| 02-10 | External command signal gain (control input gain) | 0209h | 3E09h | Only when parameters 01-12 / 01-28 is valid when it is 0, 2 or 3.<br>(unit: r/min)<br>Voltage speed regulation: 0 ~ 10,000 r/min (100%) per V<br>PFM speed adjustment: 0 ~ 10,000 r/min (100%) per 200Hz<br>PWM speed control 0 ~ 10,000 r/min (100%) per 10% | 7 08 | C | S /D |
| 02-11 | External command signal OFFSET (control input offset) | 020Ah | 3E0Ah | Only when parameters 01-12 / 01-28 is valid when the value is 0, 2 or 3.<br>External adjustment signal voltage /PFM/PWM OFFSET.<br>( Unit : 0.01V / 2Hz / 0.1%) | 10 | C | S /D |
| 02-12 | External command signal OFFSET corresponds to the rotational speed (offset factor). | 020Bh | 3E0Bh | Only when parameters 01-12 / 01-28 is valid when it is 0, 2 or 3.<br>External adjustment signal OFFSET corresponds to the rotational speed ( in r/min). | 8 5 | C | S /D |
| 02-25 | Throttle type | 0218h | 3E18h | 0 : S ingle-ended<br>1 : Single-ended reverse<br>2 : Wig-wag<br>3 : Wig-wag reverse<br>4 : Unipolar | 0 | C | S /D |

| 01-12 M1 OP mode | Speed | Acceleration time | deceleration time | Torque Limiting |
|---|---|---|---|---|
| 0 | A0X Analog Input | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). |
| 1 | By manipulating the data RAM registers. | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). |
| 2 | X0 PFM (pulse frequency). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). |
| 3 | X0 PWM | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). |

<!-- page 17 -->

4            Multi -drive Lite JG command
A0X As an analog input to throttle
5
Throttle type can be set via parameter "02-25 Throttle Type".
X0 As throttle pulse input
6
Throttle type can be set via parameter "02-25 Throttle Type".
The rotational speed of segment 0 is based on A0X;
7            the rotational speeds of segments 1, 2, and 3 are based on digital
rotational speeds.
- OP Mode 0 ( Analog )
When the OP mode is 0, the instruction speed is changed from A0 to X. Analog input settings.
Command_speed [RPM]= (V n – V_threshold ) * control_ input_gain + speed_low_threshold
ID: 02-11             ID:02-10                ID:02-12
Vin is A0X The voltage [V].
Notice If the command speed exceeds the speed adjustment limit of parameter "02-01" or The limit value set for "02-02 Speed Lower Limit " is then
set to the limit value.
- OP mode 1 (Digital arithmetic data)
When OP mode is 1, the command speed is set by the operation data register.
the number by entering D0 or D1.
D1     D0      DATA NO.        ID        Field Name          EEP               RAM
OFF    OFF           0         03-01    M1 speed No. 0       0300h              3F00h
OFF     ON           1         03-02    M1 speed No. 1       0301h              3F01h
ON    OFF           2         03-03    M1 speed No. 2       0302h              3F02h
ON     ON           3         03-04    M1 speed No. 3       0303h              3F03h
- OP mode 2 (PFM)
When OP mode is 2, the command speed is set by the pulse frequency of input X0.
The input pulse will first be mapped to a virtual voltage (Vin_v). Then, the virtual voltage will be used to map to the command speed.
Vi n_v = Pulse frequency [ Hz ] * 0.005 [V]
Command_speed [RPM]= ( Vi n _v – V_threshold ) * control_input_gain + speed_low_threshold
ID: 02-11               ID:02-10              ID:02-12
pulse_freq is the frequency of the pulse signal from X0 [unit = Hz] .
The text_v is the mapped virtual voltage [V].
Notice If the command speed exceeds the maximum speed parameter "02-01" or The "Minimum Speed" setting in 02-02 is set to the limit value.
- OP Mode 3 (PWM Duty )
When the OP mode is 3, the command speed is set by the PWM Duty from input X0 .
The PWM will first be mapped to a virtual voltage value (Vin_v). Then, the virtual voltage will be used to map to the command speed.
Vi n_v = pwm_Duty[ % ] * 0. 1 [V]
Command_speed [RPM]= ( Vi n _v – V_threshold ) * control_input_gain + speed_low_threshold
ID: 02-11               ID:02-10               ID:02-12
pwm_duty is the frequency of the pwmDuty signal from X0 [unit = 1%].
The text_v is the mapped virtual voltage [V].
Notice If the command speed exceeds the limit value set by the parameter "02-01 Maximum Speed or 02-02 Minimum Speed", then set it to the limit
value.
- OP Mode 4 (Multi-drive Lite)
When OP mode is 4 , the command speed is set by the communication settings in the Multi-drive lite command " JG ".
For more details on the Multi-drive lite , please refer to section 5 of the document “ M1-COMM_UM - 01- S0 686 ” .
- OP Mode 5 (Analog to Throttle)
When OP mode is 5, the command speed is set by the analog throttle signals from A0X (M1) and A1X (M2).
Throttle type can be set via parameter "02-25 Throttle Type".
Temporary register
(hexadecimal)
ID             Field Name                                                            Describe                   Default     Effective     Model
EEP              RAM
02-25          Throttle type            0218h            3E18h        0 : S ingle-ended                         0            C            S /D
1 : Single-ended reverse

| 01-12 M1 OP mode | Speed | Acceleration time | deceleration time | Torque Limiting |
|---|---|---|---|---|
| 4 | Multi-drive Lite JG command | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). |
| 5 | A0X As an analog input to throttle<br>Throttle type can be set via parameter "02-25 Throttle Type". | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). |
| 6 | X0 As throttle pulse input<br>Throttle type can be set via parameter "02-25 Throttle Type". | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). |
| 7 | The rotational speed of segment 0 is based on A0X;<br>the rotational speeds of segments 1, 2, and 3 are based on digital rotational speeds. | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). |

| D1 | D0 | DATA NO. | ID | Field Name | EEP | RAM |
|---|---|---|---|---|---|---|
| OFF | OFF | 0 | 03-01 | M1 speed No. 0 | 0300h | 3F00h |
| OFF | ON | 1 | 03-02 | M1 speed No. 1 | 0301h | 3F01h |
| ON | OFF | 2 | 03-03 | M1 speed No. 2 | 0302h | 3F02h |
| ON | ON | 3 | 03-04 | M1 speed No. 3 | 0303h | 3F03h |

| ID | Field Name | Temporary register EEP (hexadecimal) | Temporary register RAM (hexadecimal) | Describe | Default | Effective | Model |
|---|---|---|---|---|---|---|---|
| 02-25 | Throttle type | 0218h | 3E18h | 0 : S ingle-ended<br>1 : Single-ended reverse | 0 | C | S /D |

<!-- page 18 -->

| ID | Field Name | Temporary register EEP (hexadecimal) | Temporary register RAM (hexadecimal) | Describe | Default | Effective | Model |
|---|---|---|---|---|---|---|---|
| 02-25 | Throttle type | 0218h | 3E18h | 2 : Wig-wag<br>3 : Wig-wag reverse<br>4 : Unipolar |  |  |  |

Throttle type 0: S ingle-ended
Throttle Type 1: Single-ended reverse
Throttle type 2 (Wig-wag) / 3 (Wig-wag reverse ) / 4 (Unipolar)
Throttle type               Command direction                           Command speed
2 (Wig-wag)                 V in < V_neutral : CW                  See the image below.
V in > V neutral : CCW
3 (Wig-wag reverse)            V in < V_neutral : CW
V in > V neutral : CCW
4 (Unipolar)                   Set by CCW/CW input.
V_neutral [V]= ( V_threshold + Throttle_max )
ID: 02-11        ID:02-26

<!-- fig doc_id=m1-um-en page=18 id=p18-f1 kind=waveform -->
[圖] Throttle type 0: S ingle-ended
Command speed [RPM]
ID: 02-01 Max Speed
Throttle Map V = ( Vmax + Vmin ) / 2
ID: 02-02 Min Speed
Vin [V]
ID: 02-11 speed low threshold (Vmin)
ID: 02-26 Throttle Max (Vmax)
Throttle Map command speed = ( Vmax - Vmin ) * Throttle_Map + speed_low_threshold
<!-- /fig -->

<!-- fig doc_id=m1-um-en page=18 id=p18-f2 kind=waveform -->
[圖] Throttle Type 1: Single-ended reverse
Command speed [RPM]
ID: 02-01 Max Speed
Throttle Map V = ( Vmax + Vmin ) / 2
ID: 02-02 Min Speed
Vin [V]
ID: 02-11 speed low threshold (Vmin)
ID: 02-26 Throttle Max (Vmax)
Throttle Map command speed = ( Vmax - Vmin ) * Throttle_Map + speed_low_threshold
<!-- /fig -->

<!-- fig doc_id=m1-um-en page=18 id=p18-f3 kind=waveform -->
[圖] Throttle type 2 (Wig-wag) / 3 (Wig-wag reverse ) / 4 (Unipolar)
Command speed [RPM]
ID: 02-01 Max Speed
MinB MaxT
ID: 02-02 Min Speed
Throttle Map V = ( MaxB + MinB ) / 2
Throttle Map V = ( MaxT + MinT ) / 2
MaxB MinT
ID: 02-11 speed low threshold (Vmin)
ID: 02-26 Throttle Max (Vmax)
ID: 02-28 Throttle DeadBand
Vin [V]
Throttle Map command speed = ( Vmax - Vmin ) * Throttle_Map + speed_low_threshold
<!-- /fig -->

| Throttle type | Command direction | Command speed |
|---|---|---|
| 2 (Wig-wag) | V in < V_neutral : CW<br>V in > V_neutral : CCW | See the image below. |
| 3 (Wig-wag reverse) | V in < V_neutral : CW<br>V in > V_neutral : CCW |  |
| 4 (Unipolar) | Set by CCW/CW input. |  |

<!-- page 19 -->

- OP Mode 6 (Pulse Throttle)
When the OP mode is 6, the instruction speed is set by the pulse length from X0.
The pulse length is first mapped to a virtual voltage value (Vin_v). Then, the virtual voltage is used to map to the command speed.
Note that it is recommended to set the parameter "02-25 Throttle Type" to 2 (Wig-wag) or 3 (wig-wag reverse) to achieve neutral and directional
control functions of pulse input control.
The pulse length of the signal.
Map the pulse length to a virtual voltage (Vin_v)
If the parameter "02-25 Throttle Type" is 2 or 3, the command speed setting chart is the same as the wig-wag / wig-wag reverse type.
- OP Mode 7 ( A0X/Digital Switch )
Target speed         Other operating
Digital Num                                                  Remark
source                materials
Digital Operation
0          A0X
Data
Digital speed,        Digital Operation
1
segment 1             Data
Digital speed,        Digital Operation
2
second stage          Data
Digital speed,        Digital Operation
3
third segment         Data
### 4.5 4.5. Duty mode
The output Duty % is used as the main operating data for controlling the motor.
#### 4.5.1 4.5.1. using Duty mode
-        The parameter "01-11 M1 control mode" is set to 1.
-        the parameter "01-12 M1 Duty/Speed OP mode" according to the command source to be used .

<!-- fig doc_id=m1-um-en page=19 id=p19-f1 kind=waveform -->
[圖] OP Mode 6 (Pulse Throttle)
Voltage
On Length
Neutral length: 1.5ms
Max length: 2.0ms
Min length: 1.0ms
Time
<!-- /fig -->

<!-- fig doc_id=m1-um-en page=19 id=p19-f2 kind=waveform -->
[圖] Map the pulse length to a virtual voltage (Vin_v)
Vin_v
10V
0V
ID: 02-30 Throttle Pulse Min
ID: 02-29 Throttle Pulse Max
On Length
<!-- /fig -->

<!-- fig doc_id=m1-um-en page=19 id=p19-f3 kind=waveform -->
[圖] If the parameter "02-25 Throttle Type" is 2 or 3, the command speed setting chart is the same as the wig-wag / wig-wag reverse type.
Command speed [RPM]
ID: 02-01 Max Speed
ID: 02-02 Min Speed
Throttle Map V = ( MaxB + MinB ) / 2
Throttle Map V = ( MaxT + MinT ) / 2
MinB MaxT MaxB MinT
ID: 02-11 speed low threshold (Vmin)
ID: 02-26 Throttle Max (Vmax)
ID: 02-28 Throttle DeadBand
Vin [V]
Throttle Map command speed = ( Vmax - Vmin ) * Throttle_Map + speed_low_threshold
<!-- /fig -->

| Digital Num | Target speed source | Other operating materials | Remark |
|---|---|---|---|
| 0 | A0X | Digital Operation Data |  |
| 1 | Digital speed, segment 1 | Digital Operation Data |  |
| 2 | Digital speed, second stage | Digital Operation Data |  |
| 3 | Digital speed, third segment | Digital Operation Data |  |

<!-- page 20 -->

Working mode command parameters
Temporary register
(hexadecimal)
ID                  Field Name                                                                Describe                            Default    Effective   Model
EEP         RAM
02-07          Duty upper limit                                         Only when parameters 01-12 It is valid when the value       1000        C           D
0206h        3E06h
is 0, 2 or 3.
02-08          Duty lower limit                                         Only when parameters 01-12 It is valid when the value       0           C           D
0207h        3E07h
is 0, 2 or 3.
02-09          Analog input range                                       0 :0 ~ 5V ( 4.8) VDC )                                      0           C           S /D
0208h        3E08h
1 :0 ~ 10V (9.8 VDC)
02-10          External command signal                                  Only when parameters 01-12 It is valid when the value       7 08        C           S /D
gain (control input gain)                                is 0, 2 or 3.
(Unit: r/min)
Voltage speed regulation: 0 ~ 10,000 r/min (100%) per
0209h        3E09h
V
PFM speed adjustment: 0 ~ 10,000 r/min (100%) per
200Hz
PWM speed control 0 ~ 10,000 r/min (100%) per 10%
02-11          External command signal                                  Only when the parameter 01-12 It is valid when the          10          C           S /D
OFFSET ( control input                                   value is 0, 2 or 3.
offset)                          020Ah        3E0Ah      External adjustment signal voltage /PFM/PWM
OFFSET.
( Unit : 0.01V / 2Hz / 0.1%)
02-12          External command signal                                  This is only valid when parameters 01-12 are 0, 2, or 3.    85          C           S /D
OFFSET corresponds to the                                (Unit: r/min)
020Bh        3E0Bh
rotational speed (offset
speed) of the inch.
02-25          Throttle type                                            0 : S ingle-ended                                           0           C           S /D
1 : Single-ended reverse
0218h        3E18h      2 : Wig-wag
3 : Wig-wag reverse
4 : Unipolar
#### 4.5.2 4.5.2. Duty Operation Mode ( OP mode )
0 1-12                                                                                   Acceleration
Duty                                                      Deceleration time Torque Limiting
M1 OP mode                                                                                     time
0              A0X Analog Input                                                     is accessed through the RAM temporary storage (the data
1              By manipulating the data RAM registers.                              number can be selected based on the D0/D1 input ).
2              X0 PFM ( pulse frequency).
3              X0 PWM
4              Multi -drive Lite JG command
A0X As an analog input to throttle
5
Throttle type can be set via parameter "02-25 Throttle Type".
X0 As throttle pulse input
6
Throttle type can be set via parameter "02-25 Throttle Type".
- OP Mode 0 ( Analog )
When the OP mode is 0, the instruction Duty is set by analog inputs from A0 X (for M1) and A1 X (for M2).
The instruction Duty [0.1%] is a linear mapping of Vin min and Vin max to the minimum and maximum values of Duty .

| ID | Field Name | Temporary register EEP (hexadecimal) | Temporary register RAM (hexadecimal) | Describe | Default | Effective | Model |
|---|---|---|---|---|---|---|---|
| 02-07 | Duty upper limit | 0206h | 3E06h | Only when parameters 01-12 It is valid when the value is 0, 2 or 3. | 1000 | C | D |
| 02-08 | Duty lower limit | 0207h | 3E07h | Only when parameters 01-12 It is valid when the value is 0, 2 or 3. | 0 | C | D |
| 02-09 | Analog input range | 0208h | 3E08h | 0 :0 ~ 5V (4.8 VDC)<br>1 :0 ~ 10V (9.8 VDC) | 0 | C | S /D |
| 02-10 | External command signal gain (control input gain) | 0209h | 3E09h | Only when parameters 01-12 It is valid when the value is 0, 2 or 3.<br>(Unit: r/min)<br>Voltage speed regulation: 0 ~ 10,000 r/min (100%) per V<br>PFM speed adjustment: 0 ~ 10,000 r/min (100%) per 200Hz<br>PWM speed control 0 ~ 10,000 r/min (100%) per 10% | 7 08 | C | S /D |
| 02-11 | External command signal OFFSET (control input offset) | 020Ah | 3E0Ah | Only when parameters 01-12 It is valid when the value is 0, 2 or 3.<br>External adjustment signal voltage /PFM/PWM OFFSET.<br>( Unit : 0.01V / 2Hz / 0.1%) | 10 | C | S /D |
| 02-12 | External command signal OFFSET corresponds to the rotational speed (offset speed) of the inch. | 020Bh | 3E0Bh | This is only valid when parameters 01-12 are 0, 2, or 3.<br>(Unit: r/min) | 8 5 | C | S /D |
| 02-25 | Throttle type | 0218h | 3E18h | 0 : S ingle-ended<br>1 : Single-ended reverse<br>2 : Wig-wag<br>3 : Wig-wag reverse<br>4 : Unipolar | 0 | C | S /D |

| 01-12 M1 OP mode | Duty | Acceleration time | Deceleration time | Torque Limiting |
|---|---|---|---|---|
| 0 | A0X Analog Input | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). |
| 1 | By manipulating the data RAM registers. | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). |
| 2 | X0 PFM (pulse frequency). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). |
| 3 | X0 PWM | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). |
| 4 | Multi-drive Lite JG command | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). |
| 5 | A0X As an analog input to throttle<br>Throttle type can be set via parameter "02-25 Throttle Type". | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). |
| 6 | X0 As throttle pulse input<br>Throttle type can be set via parameter "02-25 Throttle Type". | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). | is accessed through the RAM temporary storage (the data number can be selected based on the D0/D1 input). |

<!-- page 21 -->

- OP mode 1 (Digital arithmetic data)
When OP mode is 1, the command responsibility is set by the operation data register.
the number by entering D0 or D1.
D1     D0         NO.          ID         Field Name              Scope [Unit]             EEP       RAM
OFF    OFF           0         03-05      M 1 Duty No.0          0 to 1000 [0.1%]          0304h      3F04h
OFF     ON           1         03-06     M 1 Duty No. 1          0 to 1000 [0.1%]          0305h      3F05h
ON    OFF           2         03-07     M 1 Duty No. 2          0 to 1000 [0.1%]          0306h      3F06h
ON     ON           3         03-08     M 1 Duty No. 3          0 to 1000 [0.1%]          0307h      3F07h
- OP Mode 2 (PFM)
When the OP mode is 2, the instruction Duty is set by the pulse frequency of the input X0.
The input pulse will first be mapped to a virtual voltage value (Vin_v). Then, the virtual voltage will be used to map to the command Duty.
Vi n_v = Pulse frequency [ Hz ] * 0.005 [V]
For example , if the pulse frequency is 2000Hz, then Vin_v = 2000 * 0.005 = 10V
pulse_freq is the frequency of the pulse signal from X0 [unit = Hz] .
The virtual voltage [V] is the mapped voltage.
The instruction Duty [0.1%] is the same linear mapping from Vin min and Vin max to the minimum and maximum values of Duty.
- OP Mode 3 (PWM Duty)
When the OP mode is 3, the instruction Duty is generated by the PWM from input X0. Duty settings.
The PWM will first be mapped to a virtual voltage value (Vin_v). Then, the virtual voltage will be used to map to the command Duty.
Vi n_v = pwm_Duty[ % ] * 0. 1 [V]
For example , p wm_duty = 100%, Vin_v = 100 * 0.1 = 10V
pwm_duty is the frequency of the pwmDuty signal from X 0 [unit = 1%].
The text_v is the mapped virtual voltage [V].
The instruction Duty [0.1%] is the same linear mapping from Vin min and Vin max to the minimum and maximum values of Duty.
- OP Mode 4 (Multi-drive Lite)
When OP mode is 4 , the Duty instruction is configured by the communication settings in the Multi-drive lite instruction " JG ".
For more details on the Multi-drive lite , please refer to section 5 of the file “M1 - COMM_UM - 01- S0686 ” .
- OP Mode 5 ( Analog to Throttle)

<!-- fig doc_id=m1-um-en page=21 id=p21-f1 kind=waveform -->
[圖] Command duty [0.1%]
Command duty [0.1%]
ID: 02-07 Duty Max
ID: 02-08 Duty Min
ID: 02-11 speed low threshold (Vmin)
ID: 02-09 Analog input range = 0 ( 4.8V )
ID: 02-09 Analog input range = 1 ( 9.8V )
Vin [V]
<!-- /fig -->

<!-- fig doc_id=m1-um-en page=21 id=p21-f2 kind=waveform -->
[圖] OP Mode 2 (PFM)
Command duty [0.1%]
ID: 02-07 Duty Max
ID: 02-08 Duty Min
ID: 02-11 speed low threshold (Vmin)
ID: 02-09 Analog input range = 0 ( 4.8V )
ID: 02-09 Analog input range = 1 ( 9.8V )
Vin [V]
<!-- /fig -->

<!-- fig doc_id=m1-um-en page=21 id=p21-f3 kind=waveform -->
[圖] OP Mode 3 (PWM Duty)
Command duty [0.1%]
ID: 02-07 Duty Max
ID: 02-08 Duty Min
ID: 02-11 speed low threshold (Vmin)
ID: 02-09 Analog input range = 0 ( 4.8V )
ID: 02-09 Analog input range = 1 ( 9.8V )
Vin [V]
<!-- /fig -->

| D1 | D0 | NO. | ID | Field Name | Scope [Unit] | EEP | RAM |
|---|---|---|---|---|---|---|---|
| OFF | OFF | 0 | 03-05 | M 1 Duty No.0 | 0 to 1000 [0.1%] | 0304h | 3F04h |
| OFF | ON | 1 | 03-06 | M 1 Duty No. 1 | 0 to 1000 [0.1%] | 0305h | 3F05h |
| ON | OFF | 2 | 03-07 | M 1 Duty No. 2 | 0 to 1000 [0.1%] | 0306h | 3F06h |
| ON | ON | 3 | 03-08 | M 1 Duty No. 3 | 0 to 1000 [0.1%] | 0307h | 3F07h |

<!-- page 22 -->

When OP mode is 5, the instruction Duty is from A0 X Analog throttle signal settings.
Throttle type can be set via parameter "02-25 Throttle Type".
Temporary register
(hexadecimal)
ID                Field Name                                                              Describe                             Default      Effective   Model
EEP          RAM
02-25             Throttle type             0218h         3E18h      0 : S ingle-ended                                             0            C        S /D
1 : Single-ended reverse
2 : Wig-wag
3 : Wig-wag reverse
4 : Unipolar
Throttle type 0: S ingle-ended
Throttle Type 1: Single-ended reverse
Throttle Type 2 (Wig-wag) / 3 (Wig-wag reverse) / 4 (Unipolar)
Throttling valve type            Command direction                          Command speed
2 (Wig-wag)                  V in < V_neutral : CW                 See the image below.
V in > V neutral : CCW
3 (Wig-wag reverse)            V in < V_neutral : CW
V in > V neutral : CCW
4 (unipolar)                   Through CCW/CW input.
V_neutral [V]= ( V_threshold + Throttle_max )
ID: 02-11     ID:02-26
- OP Mode 6 (Pulse Throttle )
When OP mode is 6, the instruction Duty comes from X0. The pulse length setting.
The pulse length is first mapped to a virtual voltage value (Vin_v). The virtual voltage is then used to map to the command Duty.

<!-- fig doc_id=m1-um-en page=22 id=p22-f1 kind=waveform -->
[圖] Throttle type 0: S ingle-ended
Command duty [0.1%]
ID: 02-07 Duty Max
ID: 02-08 Duty Min
Throttle Map V = ( Vmax + Vmin ) / 2
Throttle Map command duty = ( Duty Max - Duty Min ) * Throttle_Map + Duty Min
ID: 02-11 speed low threshold (Vmin)
ID: 02-26 Throttle Max (Vmax)
Vin [V]
<!-- /fig -->

<!-- fig doc_id=m1-um-en page=22 id=p22-f2 kind=waveform -->
[圖] Throttle Type 1: Single-ended reverse
Command duty [0.1%]
ID: 02-07 Duty Max
ID: 02-08 Duty Min
Throttle Map V = ( Vmax + Vmin ) / 2
Throttle Map command duty = ( Duty Max - Duty Min ) * Throttle_Map + Duty Min
ID: 02-11 speed low threshold (Vmin)
ID: 02-26 Throttle Max (Vmax)
Vin [V]
<!-- /fig -->

<!-- fig doc_id=m1-um-en page=22 id=p22-f3 kind=waveform -->
[圖] Throttle Type 2 (Wig-wag) / 3 (Wig-wag reverse) / 4 (Unipolar)
Command duty [0.1%]
ID: 02-07 Duty Max
ID: 02-08 Duty Min
Throttle Map command duty = ( Duty Max - Duty Min ) * Throttle_Map + Duty Min
Throttle Map V = ( MaxB + MinB ) / 2
Throttle Map V = ( MaxT + MinT ) / 2
MinB MaxT MaxB MinT
ID: 02-11 speed low threshold (Vmin)
ID: 02-26 Throttle Max (Vmax)
ID: 02-28 Throttle DeadBand
Vin [V]
<!-- /fig -->

| ID | Field Name | Temporary register EEP (hexadecimal) | Temporary register RAM (hexadecimal) | Describe | Default | Effective | Model |
|---|---|---|---|---|---|---|---|
| 02-25 | Throttle type | 0218h | 3E18h | 0 : S ingle-ended<br>1 : Single-ended reverse<br>2 : Wig-wag<br>3 : Wig-wag reverse<br>4 : Unipolar | 0 | C | S /D |

| Throttling valve type | Command direction | Command speed |
|---|---|---|
| 2 (Wig-wag) | V in < V_neutral : CW<br>V in > V_neutral : CCW | See the image below. |
| 3 (Wig-wag reverse) | V in < V_neutral : CW<br>V in > V_neutral : CCW |  |
| 4 (unipolar) | Through CCW/CW input. |  |

<!-- page 23 -->

Note that it is recommended to set the parameter "02-25 Throttle Type" to 2 (Wig-wag) or 3 (Wig-wag reverse) to achieve neutral and directional
control functions of pulse input control.
The pulse length of the signal.
Map the pulse length to a virtual voltage (Vin_v)
If the parameter "02-25 Throttle Type" is 2 or 3, the command speed setting chart is the same as the wig-wag / Wig-wag reverse type.
### 4.6 4.6. Position (Multi-drive) mode
The Multi-drive protocol is used to control the speed and position of the motor .
Multi-drive is an RS485 protocol based on Modbus protocol with customized function codes .
Multi-drive allows you to control up to four different drives to perform different operations with a single message, reducing communication latency.
Each drive can also respond sequentially.
The multi-drive system supports continuous (high-speed) and positional operation.
notes Only encoder models support the Multi-drive protocol.
#### 4.6.1 4.6.1. Parameter settings for Duty mode
-       The parameter "01-11 M1 Control Mode" is set to 2.
For more details on Multi-drive, please refer to section 4 of the document “ M1 - COMM_UM - 01- S0686 ” .
## A1 - ALARM
When the alarm is triggered, the drive activates its protection function and cuts off the motor power ( the motor will stop freely if not affected by
other external forces).
When ALM-OUT turns ON, ALM-LED flashes (the alarm type can be identified by the alarm code or the number of times ALM-LED flashes).
Before resetting an alarm, be sure to eliminate the cause of the alarm to ensure safety, and do one of the following to reset the alarm.
Turn ALM-RST off for more than 0.5 seconds, then turn it on again for 0.5 seconds, and then turn it off again.
Restart the power supply. When restarting, turn off the power for at least 30 seconds or until the PWR LED goes out, then turn the power on again.
Notice Some alarms can only be reset by powering on.
Notice If the drive operation command is ON (e.g., START/STOP, FWD, REV input is ON), the alarm cannot be reset. Please set all operation
commands to OFF before resetting the alarm.
- Alarm error code register
Channel            Dynamic data         Monitoring data

<!-- fig doc_id=m1-um-en page=23 id=p23-f1 kind=waveform -->
[圖] OP Mode 6 (Pulse Throttle )
Voltage
On Length
Neutral length: 1.5ms
Max length: 2.0ms
Min length: 1.0ms
Time
<!-- /fig -->

<!-- fig doc_id=m1-um-en page=23 id=p23-f2 kind=waveform -->
[圖] Map the pulse length to a virtual voltage (Vin_v)
Vin_v
10V
0V
ID: 02-30 Throttle Pulse Min
ID: 02-29 Throttle Pulse Max
On Length
<!-- /fig -->

<!-- fig doc_id=m1-um-en page=23 id=p23-f3 kind=waveform -->
[圖] If the parameter "02-25 Throttle Type" is 2 or 3, the command speed setting chart is the same as the wig-wag / Wig-wag reverse type.
Command duty [0.1%]
ID: 02-07 Duty Max
ID: 02-08 Duty Min
Throttle Map command duty = ( Duty Max - Duty Min ) * Throttle_Map + Duty Min
Throttle Map V = ( MaxB + MinB ) / 2
Throttle Map V = ( MaxT + MinT ) / 2
MinB MaxT MaxB MinT
ID: 02-11 speed low threshold (Vmin)
ID: 02-26 Throttle Max (Vmax)
ID: 02-28 Throttle DeadBand
Vin [V]
<!-- /fig -->

<!-- page 24 -->

M1                    0003h                 4601h
- Alarm indicator
The number of flashes of the ALM-LED indicates the alarm error code.
LED status           Error             Protection function                                               illustrate
code
Flash once                1        overcurrent                       The driver output current is too high (hardware protection). Overload stall.
Apply a load exceeding the rated load for more than 5 seconds.
Flash twice               2        Overload                          Applying a load exceeding the torque limit for more than X seconds. (X varies
depending on parameter settings).
Flash 3 times             3        Motor feedback signal error       Hall or Encoder signal error or disconnection.
The power supply input voltage is higher than the driver's acceptable upper limit. This
Flash 4 times             4        overvoltage
may be caused by brake regeneration voltage.
Flash 5 times             5        low voltage                       The power supply input voltage is below the lower limit acceptable to the driver.
Flash 6 times             6        Driver overheating                The driver's temperature exceeds the upper limit of what it can withstand.
Flash 7 times             7        Startup failed                    The motor cannot start. The motor power UVW connection is faulty.
Flash 8 times             8        EEP data error                    EEP internal data error (cannot be cleared using ALM-RST).
Motor temperature is too high (motor overheat input terminal is in the operating
Flash 10 times           10        Motor overheating
state).
Flash 12 times           12        Overspeed                         The motor speed exceeds the set upper limit.
(1) Encoder is not connected and cannot be reset by using ALM-RST.
Flashing 13
13        Encoder error                     (2) Encoder position is out of range (Overflow). Before using ALM-RST to resolve, you
times
must first use the CS command to reset the current position.
Flashing 14
14        Initial operation prohibited      When the FWD or REV input is activated, reconnect the main power supply.
times
Flash 15 times           15        External stop                     The EXT-ERROR input signal indicates that the device is in the operating state.
Flash 20 times           20        Hall sequence error               The Hall sequence parameters are set incorrectly.
Flashing 21                        Communication command
21                                          CAN BUS or RS485 communication timed out.
times                              error
Flashing 22
22        Incorrect parameter settings      The parameter setting is incorrect.
times
Rapid flashing            -        STO                               STO1 or 2 not satisfied
## REVISION HISTORY
Version      date                Comment
1.0          20260117            Preliminary

| Channel | Dynamic data | Monitoring data |
|---|---|---|
| M1 | 0003h | 4601h |

| LED status | Error code | Protection function | illustrate |
|---|---|---|---|
| Flash once | 1 | overcurrent | The driver output current is too high (hardware protection). Overload stall. |
| Flash twice | 2 | Overload | Apply a load exceeding the rated load for more than 5 seconds.<br>Applying a load exceeding the torque limit for more than X seconds. (X varies depending on parameter settings). |
| Flash 3 times | 3 | Motor feedback signal error | Hall or Encoder signal error or disconnection. |
| Flash 4 times | 4 | overvoltage | The power supply input voltage is higher than the driver's acceptable upper limit. This may be caused by brake regeneration voltage. |
| Flash 5 times | 5 | low voltage | The power supply input voltage is below the lower limit acceptable to the driver. |
| Flash 6 times | 6 | Driver overheating | The driver's temperature exceeds the upper limit of what it can withstand. |
| Flash 7 times | 7 | Startup failed | The motor cannot start. The motor power UVW connection is faulty. |
| Flash 8 times | 8 | EEP data error | EEP internal data error (cannot be cleared using ALM-RST). |
| Flash 10 times | 10 | Motor overheating | Motor temperature is too high (motor overheat input terminal is in the operating state). |
| Flash 12 times | 12 | Overspeed | The motor speed exceeds the set upper limit. |
| Flashing 13 times | 13 | Encoder error | (1) Encoder is not connected and cannot be reset by using ALM-RST.<br>(2) Encoder position is out of range (Overflow). Before using ALM-RST to resolve, you must first use the CS command to reset the current position. |
| Flashing 14 times | 14 | Initial operation prohibited | When the FWD or REV input is activated, reconnect the main power supply. |
| Flash 15 times | 15 | External stop | The EXT-ERROR input signal indicates that the device is in the operating state. |
| Flash 20 times | 20 | Hall sequence error | The Hall sequence parameters are set incorrectly. |
| Flashing 21 times | 21 | Communication command error | CAN BUS or RS485 communication timed out. |
| Flashing 22 times | 22 | Incorrect parameter settings | The parameter setting is incorrect. |
| Rapid flashing | - | STO | STO1 or 2 not satisfied |

| Version | date | Comment |
|---|---|---|
| 1.0 | 20260117 | Preliminary |

