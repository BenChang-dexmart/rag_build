黃品岳 20260911

## 1. 機構規格

| 規格                    | 數值                                                                                 |
|-----------------------|------------------------------------------------------------------------------------|
| 自由度                   | 6+1 DOF （ 6 軸 + 夾爪）                                                                |
| 最大延伸半徑                | 767 mm （原設計 650 mm ，後續擴充至此）                                                        |
| Payload               | 1.5 kg                                                                             |
| 重複定位精度                | ±0.2 mm                                                                            |
| 整機重量                  | 約 4.7 kg                                                                           |
| Power                 | DC 24V 10A                                                                         |
| Joint Range of Motion | J1:±150° J2:- 220° - 0° J3:- 220° - 0° J4:±90° J5:±90° J6:±90° Gripper:- 325° - 0° |

## 2. 馬達配置 / 規格

| 關節                            | 型號           | 減速比   | 額定 / 峰值扭矩   |   數量 |
|-------------------------------|--------------|-------|-------------|------|
| joint1 - 3 （底座 / 肩 / 肘，承 重最大） | DAMIAO 4340P | 40:1  | 9/ 27 N·m   |    3 |
| joint4 - 6+gripper            | DAMIAO 4310  | 10:1  | 3/ 7 N·m    |    4 |

## reBot Arm B601-DM

## 硬體規格與通訊架構分析

| DM-J4340P-2EC Motor Specification Table (24V / 48V)                | DM-J4340P-2EC Motor Specification Table (24V / 48V)                |
|--------------------------------------------------------------------|--------------------------------------------------------------------|
| Rated Voltage                                                      | 24V / 24-48V                                                       |
| Rated Current                                                      | 3.0 A (24 V) / 2.5 A (24–48 V)                                     |
| Peak Current                                                       | 8 A (24 V) / 9 A (24–48 V)                                         |
| Rated Torque                                                       | 9 Nm                                                               |
| Peak Torque                                                        | 27 Nm                                                              |
| Rated Speed                                                        | 36 rpm                                                             |
| Max No-Load Speed                                                  | 52 rpm / 100 rpm                                                   |
| Gear Ratio                                                         | 40:1                                                               |
| Pole Pairs                                                         | 14                                                                 |
| Phase Inductance                                                   | 360 μH                                                             |
| Phase Resistance                                                   | 0.88 Ω                                                             |
| Motor Size                                                         | 57*56.5 mm                                                         |
| Motor Weight                                                       | Approx. 375g                                                       |
| Encoder Resolution                                                 | 14-bit                                                             |
| Number of Encoders                                                 | 2                                                                  |
| Encoder Type                                                       | Magnetic; Dual Encoders                                            |
| Control Interface                                                  | CAN@1Mbps                                                          |
| Tuning Interface                                                   | UART@921600bps                                                     |
| MIT Mode / Speed Mode / Position Mode / Force-Position Hybrid Mode | MIT Mode / Speed Mode / Position Mode / Force-Position Hybrid Mode |
| Driver Overtemperature Protection                                  | Exits Enable Mode when ≥120℃                                       |
| Motor Overtemperature Protection                                   | User-defined; recommended ≤100°C                                   |
| Overvoltage Protection                                             | ≤32V (24V) / ≤52V (48V); exits Enable Mode                         |
| Undervoltage Protection                                            | Exits Enable Mode if voltage <15V                                  |
| Overcurrent Protection                                             | Recommended ≤9.8A; exits Enable Mode                               |
| Communication Loss Protection                                      | Exits Enable Mode if no CAN command received within timeout period |

## DM-J4310-2EC

| Rated Voltage         | 24V/24-48V                                                                                                                                                                                                                                                                                                                                                                                                 |
|-----------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Rated Phase Current   | 3.7 A                                                                                                                                                                                                                                                                                                                                                                                                      |
| Peak Phase Current    | 7.2 A                                                                                                                                                                                                                                                                                                                                                                                                      |
| Rated Torque          | 3 Nm                                                                                                                                                                                                                                                                                                                                                                                                       |
| Peak Torque           | 7 Nm                                                                                                                                                                                                                                                                                                                                                                                                       |
| Rated Speed           | 120 rpm                                                                                                                                                                                                                                                                                                                                                                                                    |
| No-Load Max Speed     | 200 rpm (24V) /400 rpm (48V)                                                                                                                                                                                                                                                                                                                                                                               |
| Rated Power           | 37 W                                                                                                                                                                                                                                                                                                                                                                                                       |
| Reduction Ratio       | 10:1                                                                                                                                                                                                                                                                                                                                                                                                       |
| Pole Pairs            | 14                                                                                                                                                                                                                                                                                                                                                                                                         |
| Interphase Inductance | 345 μH                                                                                                                                                                                                                                                                                                                                                                                                     |
| Interphase Resistance | 0.85 Ω                                                                                                                                                                                                                                                                                                                                                                                                     |
| Motor Size            | 57*46 mm                                                                                                                                                                                                                                                                                                                                                                                                   |
| Motor Weight          | ≈300g                                                                                                                                                                                                                                                                                                                                                                                                      |
| Encoder Resolution    | TECH.COM 14-bit                                                                                                                                                                                                                                                                                                                                                                                            |
| Number of Encoders    | 2                                                                                                                                                                                                                                                                                                                                                                                                          |
| Encoder               | Magnetic                                                                                                                                                                                                                                                                                                                                                                                                   |
| Communication Mode    | CAN, CANFD                                                                                                                                                                                                                                                                                                                                                                                                 |
| Control Interface     | CAN@1Mbps                                                                                                                                                                                                                                                                                                                                                                                                  |
| Tuning Interface      | UART@921600bps                                                                                                                                                                                                                                                                                                                                                                                             |
| Control Modes         | MIT Mode Speed Mode Position Mode                                                                                                                                                                                                                                                                                                                                                                          |
| Protection            | Temperature Protection: Exits "Enable Mode* when drive temperature (≥120°C) or motor temperature (≥100°C) is exceeded. Voltage Protection: Exits "Enable Mode* when over-voltage (>32V) or under-voltage (<15V) occurs. Overcurrent Protection: Exits "Enable Mode* when current exceeds 9.8A. Communication Loss Protection: Exits "Enable Mode" when no CAN command is receivedwithin the preset period. |

## 3. 通訊架構

## 電腦到馬達之間的完整訊號路徑：

- ① 控制迴圈（ Python ， 500Hz ）-- 算出 pos, vel, kp, kd, tau
- ② motorbridge（ pip 套件，核心為編譯二進位 libmotor\_abi.so ，未開源）-- 量化編碼成 8-byte CAN payload
- ③ USB 序列埠 /dev/ttyACM0 ， 921600 baud
- ④ Damiao 官方 USB2CAN 轉接板
- ⑤ CAN bus， 1Mbps ， motor\_id 定址 → 馬達驅動板

## 4. 軟體 / 控制架構

| 層    | 內容                            | 對應程式碼                                                             |
|------|-------------------------------|-------------------------------------------------------------------|
| 高階控制 | 整體運動規劃 (IK 、軌跡規 劃、重力補償 )      | reBotArm_control_py/{kinematics,trajectory,dynamics,controllers}/ |
| 中階控制 | 控制迴圈固定頻率持續送 出各關節的控制命令         | reBotArm_control_py/actuator/rebotarm.py                          |
| 通訊層  | CAN encode/decode             | pip 套件 motorbridge( 詳見 git repo)                                  |
| 硬體層  | USB2CAN 轉接板 + CAN bus + 馬達驅動板 | -                                                                 |

## 5. 參考來源

- [Seeed Studio 官方產品頁： seeedstudio.com/reBot-Arm-B601-DM-p-6740.html](https://www.seeedstudio.com/reBot-Arm-B601-DM-p-6740.html)
- [Seeed Studio Wiki ： wiki.seeedstudio.com/rebot\_b601\_dm\_getting\_started/](https://wiki.seeedstudio.com/cn/rebot_b601_dm_getting_started/)
- GitHub ：

3D 印件、規格、 CAD 檔

[: https://github.com/Seeed-Projects/reBot-DevArm](https://github.com/Seeed-Projects/reBot-DevArm)

Motorbridge repo: https://github.com/motorbridge/motorbridge.git 運動控制程式 : https://github.com/Seeed-Projects/reBotArm\_control\_py

- DAMIAO 產品頁 :

[https://www.foxtechrobotics.com/damiao-dm-j4340p-2ec-mit-driven-brushless-servo-](https://www.foxtechrobotics.com/damiao-dm-j4340p-2ec-mit-driven-brushless-servo-joint-motor-with-dual-encoders-amp-gear-reduction-for-robotic-arms.html)

[joint-motor-with-dual-encoders-amp-gear-reduction-for-robotic-arms.html https://store.foxtech.com/dm-j4310-2ec-v1-1-mit-driven-brushless-servo-joint-motorwith-dual-encoders-gear-reduction-for-robotic-arms/?srsltid=AfmBOoqInTCbgRNsmQOJgRnNYIZh76qJIC7eh51-tneV6CgzGGCnOBu](https://store.foxtech.com/dm-j4310-2ec-v1-1-mit-driven-brushless-servo-joint-motor-with-dual-encoders-gear-reduction-for-robotic-arms/?srsltid=AfmBOoqIn-TCbgRNsmQOJgRnNYIZh76qJIC7eh51-tneV6CgzGGCnOBu)