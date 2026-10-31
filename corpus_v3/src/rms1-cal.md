<!-- page 1 -->

RMS1 校正手法

Rev: 2

Date: 2026-10-15

<!-- page 2 -->

## 1.1 參數確認

| 參數 | 設定值 | 備註 |
|---|---|---|
| 01-01: M1: 馬達/Sensor 類型 | 28 |  |
| 01-03: M1: 馬達極數 | 依馬達實際數值設定 |  |
| 01-17: M1: Additional Sensor Setting | 0 = 使用輔助 Encoder<br>3 = 不使用輔助 Encoder |  |
| 01-25: M1: Advance Sensor Settings | 41 = 馬達驅動使用外磁環 Encoder<br>553 = 馬達驅動使用內磁環 Encoder |  |
| 01-06: M1: Encoder 解析度 | 根據參數 01-25 設定而有所不同<br>5000 (參數 01-25 = 41 時)<br>16384 (參數 01-25 = 553 時) |  |

## 1.2 校正項目

使用上需做兩個校正:

a. NSC 校正 ( 磁環本身校正 )

b. OMX Encoder 對位校正

## 1.3 NSC 校正

使用 校正工具 進行校正

下載完成後點擊 Dexmart_MagEncoder_LinCal.exe

畫面如下，正常操作請依照下圖 1, 2, 3 步驟執行:

<!-- page 3 -->

<!-- fig doc_id=rms1-cal page=3 id=p3-f1 kind=other -->
[圖] 1.3 NSC 校正
Dexmart 磁性編碼器線性度校正工具
連線控制
COM: COM15
開啟 COM Port
關閉 COM Port
開始校正
結束校正
校正結果燒錄EEP
紅色標號: 1
紅色標號: 2
紅色標號: 3
馬達狀態
馬達狀態: --
Alarm Code: --
當前轉速 (RPM): --
輸出電流 (A): --
Encoder狀態 (只有上電時偵測一次)
馬達驅動Enc Master: --
馬達驅動Enc Nonius: --
輔助Enc Master: --
輔助Enc Nonius: --
校正進度
紅色標號: 0
0 Finish Cnt:
校正參數
運轉Duty(0.1%): 200
運轉電流(A): 6
校正目標: 馬達驅動Encoder
Raw Data Num: 8000
Analog額外次數: 0
校正結果
Calibration Result
Counts: 1.0 0.8 0.6 0.4 0.2 0.0
Position (deg): 0.0 0.2 0.4 0.6 0.8 1.0
校正結果: --
Phase Margin Max: --
Min: --
Limit: ±256
<!-- /fig -->

上圖中的步驟 0 為設定校正參數:

| 項目 | 說明 | 備註 |
|---|---|---|
| 運轉 Duty(0.1%) | 運轉時目標輸出 Duty | 建議值 200 |
| 運轉電流(A) | 運轉時電流限制 | 建議值 6A |
| 校正目標 | 可以選擇:<br>馬達驅動 Encoder<br>輔助 Encoder | 依需求設定<br>廠內測試兩個 Encoder 都需要校正 |
| Raw Data Num | 校正資料量 | 建議值 8000 |
| Analog 額外次數 | 類比校正額外執行次數 | 建議值 0 或 1 |

### 1.3.1 校正完成後畫面如下

校正結果檢查:

顯示 Pass

Max 跟 Min 需在範圍內 ( -255 ~ 255 )[待確認：figure p3-f1 shows Limit ±256]

圖中波形需佈滿 0 ~ 359

如果校正 Pass, 則會跳出一個確認燒錄的視窗, 點擊是(Y), 進行燒錄

燒錄完成後需重新上電

<!-- page 4 -->

<!-- fig doc_id=rms1-cal page=4 id=p4-f1 kind=waveform -->
[圖] 1.3.1 校正完成後畫面如下
Dexmart 磁性編碼器線性度校正工具
連線控制
COM: COM15
開啟 COM Port
關閉 COM Port
開始校正
結束校正
校正結果燒錄EEP
馬達狀態
馬達狀態: STOP
Alarm Code: 0
當前轉速 (RPM): 0
輸出電流 (A): 0.56
Encoder狀態 (只有上電時偵測一次)
馬達驅動Enc Master: OK
馬達驅動Enc Nonius: OK
輔助Enc Master: 訊號弱
輔助Enc Nonius: 訊號弱
校正進度
準備中...
1 Finish Cnt:
校正參數
運轉Duty(0.1%): 200
運轉電流(A): 6
[待確認：校正目標 field hidden by dialog]
Raw Data Num: 8000
Analog額外次數: 0
校正結果
同樣效果
確認燒錄
確定要將校正結果寫入驅動器 EEPROM？
此操作不可復原。
是(Y)
否(N)
Counts: 200 100 0 −100 −200 −300
Position (deg): 0 50 100 150 200 250 300 350 [待確認：150, 200, 250 partly hidden by red annotation]
圖中波形需佈滿 0 ~ 359[待確認：tilde may be covered by red line]
校正結果: Pass
Phase Margin Max: 170
Min: -161
Limit: ±256
<!-- /fig -->

### 1.3.2 Debug

校正過程中若出現問題, 則可以檢查下圖中的資訊:

<!-- fig doc_id=rms1-cal page=4 id=p4-f2 kind=other -->
[圖] 1.3.2 Debug
馬達狀態
馬達狀態: STOP
Alarm Code: 0
當前轉速 (RPM): 0
輸出電流 (A): 0.56
Encoder狀態 (只有上電時偵測一次)
馬達驅動Enc Master: OK
馬達驅動Enc Nonius: OK
輔助Enc Master: 訊號弱
輔助Enc Nonius: 訊號弱
<!-- /fig -->

| 項目 | 說明 | 備註 |
|---|---|---|
| 馬達狀態 | 馬達狀態 |  |
| Alarm Code | 異常碼 |  |
| 當前轉速(RPM) | 馬達轉速 |  |
| 輸出電流(A) | 輸出電流 |  |
| 馬達驅動 Enc Master | 馬達驅動 Encoder 磁場狀態 |  |
| 馬達驅動 Enc Nonius | 馬達驅動 Encoder 磁場狀態 |  |
| 輔助 Enc Master | 輔助 Encoder 磁場狀態 |  |
| 輔助 Enc Nonius | 輔助 Encoder 磁場狀態 |  |

## 1.4 OMX Encoder 對位校正

使用 OMX_Calibration 網頁程式 進行校正(如看到程式碼請點選使用瀏覽器開啟)

步驟如下:

1. 開啟 OMX_Calibration 網頁程式, 畫面如下:

<!-- page 5 -->

<!-- fig doc_id=rms1-cal page=5 id=p5-f1 kind=other -->
[圖] 1.4 OMX Encoder 對位校正
OMX Encoder 校正工具
檔案 D:/Work%20Data/AI_Code/OMX_Calibration/OMX_Calibration_20261014_R10.html
OMX Encoder 校正工具
MODBUS RTU | ID 255 | 115200 / 8N1
為了最佳的校正結果，請保持馬達為空載狀態
Baud 115200 Data 8 Stop 1 Parity None Protocol MODBUS RTU ID 255
通訊控制
開啟 COM Port
關閉 COM Port
校正控制
開始校正
結束校正
馬達設定
設定馬達極數
啟用輔助 Encoder
校正參數
粗調運轉 Duty ( 低速 ) 100
細調運轉 Duty ( 高速 ) 500
運轉電流 (A) 6
CW/CCW 可接受轉速差異 (RPM) 10
手動指定 Encoder 校正最大值
最高微調次數 10
主馬達粗調 Offset 值 5
即時狀態
馬達狀態 --
Alarm Code --
當前轉速 (RPM) --
驅動電壓 (V) --
輸出電流 (A) --
主馬達 Encoder Pos --
輔助 Encoder Pos --
計算校正值 --
Encoder Status --
校正流程
1 確定馬達方向
2 主馬達粗調
3 主馬達微調
4 輔助 Encoder
5 紀錄結果
工作紀錄
清除
[18:40:35.552] 已載入上次參數設定
[18:40:35.569] 系統就緒
<!-- /fig -->

2. 點擊 "開啟 Com Port", 然後選擇正確的 Com Port

3. 設定結果儲存的資料夾 (沒設定的話會儲存在本網頁程式相同的目錄下, 並且依照 SN 個別存檔)

4. 點擊 "開始校正"

5. 等待完成

6. 關閉 Com Port 並且斷電

7. 繼續下一台測試

## 1.5 附錄: OMX 校正參數說明

| 參數項目 | 說明 | 備註 |
|---|---|---|
| 粗調運轉 Duty | 單位: 0.1%<br>校正過程如果電流太大, 則可以將此參數調小<br>校正過程中如果轉不動馬達, 則可以將參數調大 | 預設值 = 100 (10.0%) |
| 細調運轉 Duty | 單位: 0.1% | 預設值 = 500 (50.0%) |
| CW/CCW 可接受轉速差異 | 單位: RPM<br>依狀況調整 | 預設值 = 10 (10RPM) |
| Encoder 校正最大值 | 不要修改 | 預設值 = 4095 |
| 最高微調次數 | 單位: 次 | 預設值 = 10 (次) |
| 主馬達粗調 Offset 值 | 主馬達粗調值 = 主馬達粗調值(步驟 2 計算) + 主馬達粗調 Offset 值 | 如果發現最終的微調值與粗調值差異很大,<br>則可以設定此參數來縮短校正時間 |
