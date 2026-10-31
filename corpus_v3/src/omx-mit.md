<!-- page 1 -->
OMX MIT Mode
Rev: 10.1
Date: 2026-05-10 16:30:51

<!-- page 2 -->

<!-- page 3 -->
基本架構 Based on MIT Mode 整理 , 目前只支援 CANBus

<!-- page 4 -->
## 1 所有指令
### 1.1 使能馬達（Enter Motor Mode）
CAN ID : motor_id
Data : FF FF FF FF FF FF FF FC

### 1.2 失能馬達（Exit Motor Mode）
CAN ID : motor_id
Data : FF FF FF FF FF FF FF FD

### 1.3 設定零點（Set Zero Position）
CAN ID : motor_id
Data : FF FF FF FF FF FF FF FE

### 1.4 MIT 控制訊框（MIT Control）
CAN ID : motor_id
Data : 8 bytes（見下方封包格式）

### 1.5 motor_id 設定
以下規則適用於所有指令。

motor_id 有效範圍:
0x01 ~ 0x0F
0x21 ~ 0x2F
0x41 ~ 0x4F
0x61 ~ 0x6F

驅動器回應 CAN ID = 0x10 + motor_id
motor_id = Node ID ( 參數 09-19: RS485/CAN ID )
注: Node ID 設定超過 0x6F, 效果 = 1

<!-- page 5 -->
## 2 控制訊框封包格式
### 2.1 物理量範圍

| 參數 | 預設最小值 | 預設最大值 | Bits |
|---|---|---|---|
| 位置 p | -12.5 rad | +12.5 rad | 16 |
| 速度 v | -65.0 rad/s | +65.0 rad/s | 12 |
| Kp | 0 | 500 | 12 |
| Kd | 0 | 5 | 12 |
| 前饋力矩 t | -18.0 Nm | +18.0 Nm | 12 |

### 2.2 Bit 排列（共 64 bits = 8 bytes）
Byte[0] = p[15:8]
Byte[1] = p[7:0]
Byte[2] = v[11:4]
Byte[3] = v[3:0] | kp[11:8]
Byte[4] = kp[7:0]
Byte[5] = kd[11:4]
Byte[6] = kd[3:0] | t[11:8]
Byte[7] = t[7:0]

64-bit 視覺化對照圖：

| p [15:0]<br>16 bits | v [11:0]<br>12 bits | kp [11:0]<br>12 bits | kd [11:0]<br>12 bits | t [11:0]<br>12 bits |
|---|---|---|---|---|
| Byte 0<br>Byte 1 | Byte 2<br>Byte 3 | Byte 3<br>Byte 4 | Byte 5<br>Byte 6 | Byte 6<br>Byte 7 |
| Bit 63 ~ 48 | Bit 47 ~ 36 | Bit 35 ~ 24 | Bit 23 ~ 12 | Bit 11 ~ 0 |

### 2.3 float → uint 轉換公式
uint16_t float_to_uint(float x, float x_min, float x_max, int bits) {
float span = x_max - x_min;
return (uint16_t)((x - x_min) / span * ((1 << bits) - 1));
}
注意：此函式不含 clamp 處理。呼叫前須確保 x 落在 [x_min, x_max] 範圍內，否則將產生溢位或負值等未定義行為。

### 2.4 實際封包範例
範例1：純速度控制（vel=5 rad/s, kd=1）
pos=0, vel=5, kp=0, kd=1, tau=0

<!-- page 6 -->
pos_uint = float_to_uint(0, -12.5, 12.5, 16) = 0x7FFF
vel_uint = float_to_uint(5, -65, 65, 12) = 0x89D
kp_uint = float_to_uint(0, 0, 500, 12) = 0x000
kd_uint = float_to_uint(1, 0, 5, 12) = 0x333
tau_uint = float_to_uint(0, -18, 18, 12) = 0x7FF
Data: 7F FF 89 D0 00 33 37 FF

範例2：純位置控制（pos=3.14 rad, kp=100, kd=2）
pos=3.14, vel=0, kp=100, kd=2, tau=0
pos_uint = float_to_uint(3.14, -12.5, 12.5, 16) = 0xA026
vel_uint = float_to_uint(0, -65, 65, 12) = 0x7FF
kp_uint = float_to_uint(100, 0, 500, 12) = 0x333
kd_uint = float_to_uint(2, 0, 5, 12) = 0x666
tau_uint = float_to_uint(0, -18, 18, 12) = 0x7FF
Data: A0 26 7F F3 33 66 67 FF

範例3：純力矩控制（tau=2 Nm）
pos=0, vel=0, kp=0, kd=0, tau=2
pos_uint = float_to_uint(0, -12.5, 12.5, 16) = 0x7FFF
vel_uint = float_to_uint(0, -65, 65, 12) = 0x7FF
kp_uint = float_to_uint(0, 0, 500, 12) = 0x000
kd_uint = float_to_uint(0, 0, 5, 12) = 0x000
tau_uint = float_to_uint(2, -18, 18, 12) = 0x8E3
Data: 7F FF 7F F0 00 00 08 E3

<!-- page 7 -->
## 3 回傳訊框格式
馬達回傳狀態，CAN ID = 0x10 + motor_id：
Byte[0] = (error_code << 4) | motor_id
Byte[1] = p[15:8]
Byte[2] = p[7:0]
Byte[3] = v[11:4]
Byte[4] = v[3:0] | t[11:8]
Byte[5] = t[7:0]
Byte[6] = Mos NTC 溫度（單位: °C，1°C/LSB，攝氏直讀）
Byte[7] = Motor NTC 溫度（單位: °C，1°C/LSB，攝氏直讀）

### 3.1 uint → float 反轉換
float uint_to_float(uint16_t x, float x_min, float x_max, int bits) {
float span = x_max - x_min;
return (float)x / ((1 << bits) - 1) * span + x_min;
}

### 3.2 錯誤碼（Byte[0] 高 4 bits）
0x0 為正常狀態。0x1~0x7 為 OMX 擴充定義，0x8~0xF 為原版 MIT Mode 定義（沿用業界常見標準）。

| 值 | 說明 | 備註 |
|---|---|---|
| 0x0 | 正常 |  |
| 0x1 | 啟動失敗( UVW斷路 ) | OMX 擴充 |
| 0x2 | EEP 異常 | OMX 擴充 |
| 0x3 | 過速 | OMX 擴充 |
| 0x4 | Encoder異常 | OMX 擴充 |
| 0x5 | 參數設定錯誤 | OMX 擴充 |
| 0x6 | 馬達位置超過 -PMax ~ PMax ( 此保護可以透過參數05-30設定 ) | OMX 擴充<br>參數05-30: 0=關閉, 1=開啟 |
| 0x7 | 其他保護 | OMX 擴充 |
| 0x8 | 過電壓 | 原版 MIT Mode 定義 |
| 0x9 | 低電壓 | 原版 MIT Mode 定義 |
| 0xA | 過電流 | 原版 MIT Mode 定義 |
| 0xB | Mos過溫 | 原版 MIT Mode 定義 |
| 0xC | 馬達過溫 | 原版 MIT Mode 定義 |
| 0xD | 通訊逾時 | 原版 MIT Mode 定義 |
| 0xE | 過載 | 原版 MIT Mode 定義 |
| 0xF | 保留 | 原版 MIT Mode 定義 |

<!-- page 8 -->
## 4 控制律公式
馬達內部的控制計算：

τ_output = Kp × (p_des - p_actual)
+ Kd × (v_des - v_actual)
+ τ_ff

其中：
p_des = 目標位置
p_actual = 實際位置（編碼器回傳）
v_des = 目標速度
v_actual = 實際速度
τ_ff = 前饋力矩
Kp = 位置增益
Kd = 速度阻尼增益

這個公式讓 MIT Mode 可以靈活模擬多種控制模式：

| 模式 | Kp | Kd | v_des | τ_ff |
|---|---|---|---|---|
| 純位置控制 | >0 | >0 | 0 | 0 |
| 純速度控制 | 0 | >0 | 目標速度 | 0 |
| 純力矩控制 | 0 | 0 | 0 | 目標力矩 |
| 阻抗控制 | >0 | >0 | 0（或目標速度） | 補償力矩 |

<!-- page 9 -->
## 5 多馬達使用規則
每顆馬達分配唯一 motor_id
0x01 ~ 0x0F
0x21 ~ 0x2F
0x41 ~ 0x4F
0x61 ~ 0x6F
同一 CAN Bus 最多 60 顆
辨識方式：靠 CAN arbitration ID

<!-- page 10 -->
## 6 相關參數

| 參數 | 預設值 | 描述 | 備註 |
|---|---|---|---|
| 01-11: 控制模式 | 6 | 0 = Speed<br>1 = Duty<br>2 = Position<br>4 = CIA402_ECat<br>5 = CIA402_CAN<br>6 = MIT_Mode |  |
| 01-29: 減速比分子 | 依機種 | 減速比 = 減速比分子 / 減速比分母<br>注: 當 減速比分子 = 0 或 減速比分母 = 0 時, 減速比 = 1 | 預設值依機種不同<br>例：OMS2 為 31/4 |
| 01-30: 減速比分母 | 依機種 | 減速比 = 減速比分子 / 減速比分母<br>注: 當 減速比分子 = 0 或 減速比分母 = 0 時, 減速比 = 1 | 預設值依機種不同<br>例：OMS2 為 31/4 |
| 01-31: KT 常數 | 依機種 | 單位: 0.001 Nm/A<br>注1: 設定為0時效果 = 1000<br>注2: 這邊的轉矩為減速機後的轉矩 | 預設值依機種不同 |
| 03-05: M1: 數位Duty 第0段 | 100 | 單位: 0.1% | MIT_Mode 下，輸出Duty 會被數位Duty 限制住, 測試時可以先將數位Duty 設定較小的數值, 之後逐步放大數值 |
| 07-23: MIT_PMax | 0 | 單位: 0.1 rad<br>注: 設定為0時效果 = 12.5 rad ( 原生MIT 設定值 ) |  |
| 07-24: MIT_VMax | 0 | 單位: 0.1 rad / s<br>注: 設定為0時效果 = 65.0 rad / s ( 原生MIT 設定值 ) |  |
| 07-25: MIT_TMax | 0 | 單位: 0.1 Nm<br>注: 設定為0時效果 = 18.0 Nm ( 原生MIT 設定值 ) |  |
| 05-30: MIT Mode Protection | 1 | Bit Field<br>Bit0 = Pos 超過 P_Max 與 -P_Max 時是否跳保護<br>0 = 關閉保護<br>1 = 開啟保護<br>其他Bits 保留 | Alarm Code = 23 ( MIT_Mode 保護 )<br>出現Alarm 時，可以選擇<br>1. 關閉保護<br>2. 透過設定零點指令, 然後重新失能馬達與使能馬達<br>指令參考OMX MIT Mode |

<!-- page 11 -->

