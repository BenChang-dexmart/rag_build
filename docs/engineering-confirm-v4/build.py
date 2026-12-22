"""Manual errata workbook (2026-12-21). Every row carries (file, page, pattern) checks that are run against the PDF text before writing."""
import re, subprocess, sys
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
H = Path(__file__).resolve().parent
PDF = Path('/data/Dexmart/rag/驅動器手冊2/驅動器手冊')
D = dict(DE='DEV-COM-EN_UM-01-S0605', DZ='DEV-通訊手冊_UM-01-S0577', UE='DEV-UserManual-EN_UM-01-S0631', UZ='DEV-UserManual_UM-01-S0700', DS='DEV-SpecSheet_SS-01-S0571',
 BE='BVP-COM-EN_UM-01-S0608', BZ='BVP-通訊手冊_UM-01-S0604', BS='BVP-SpecSheet-EN_SS-01-S0596', ME='M1-UserManual-EN_UM-0713-S', MZ='M1-UserManual_UM-01-S0701', MS='M1-SpecSheet_SS-01-S0647_20260827',
 EE='EV-SpecSheet-EN_SS-01-S0265', EZ='EV-SpecSheet_SS-01-S0264', EU='EV-UserManual_UM-01-S0271', EC='EV-Communication-Manual-EN_UM-01-S0547', LC='LC1-通訊手冊_UM-01-S0702',
 CE='DEXMART CANopen -v8-20260611', CZ='DEXMART CANopen 說明-v8-20260115')
P = lambda k, *pp: f'{D[k]}　第 ' + '、'.join(map(str, pp)) + ' 頁'
NONE = '手冊沒有印出正確值，請工程部填寫'  # operator 2026-12-21: no inferred values
# A: series, importance, where printed, item, printed, should be, reason, checks
A = [
('M1', '高', P('ME', 4), '05-10 過電壓保護點，設定範圍上限', '63,000（0.01 V，即 630 V）', '6,300（63 V）', '同頁預設值 63 V；中文使用手冊第 4 頁印 6300；規格書第 1 頁過壓報警 63 VDC', [('ME', 4, r'63,000'), ('MZ', 4, '6300'), ('MS', 1, r'63 VDC')]),
('M1', '高', P('ME', 4), '05-11 過電壓恢復點，設定範圍上限', '60,000（0.01 V，即 600 V）', '6,000（60 V）', '同頁預設值 60 V；中文使用手冊第 4 頁印 6000；規格書第 1 頁過壓放電 60 VDC', [('ME', 4, r'60,000'), ('MZ', 4, '6000'), ('MS', 1, r'60 VDC')]),
('BVP', '高', P('BS', 4), '接線圖：XH2- 的 CN4 腳位（外部 24V 與差動 5V 兩處）', '8', '9', '同一份第 3 頁 CN4 腳位表：8 為 X6-KEY-IN，9 為 XH2-（看頁面影像確認）', [('BS', 3, r'9\s+XH2-'), ('BS', 3, r'8\s+X6')]),
('EV', '高', P('EE', 7), 'CN4 通訊接頭 2、3 腳 RS-232 的說明', '2 腳 RS232_TXD 寫「Drive RS232 RXD」；3 腳 RS232_RXD 寫「Drive RS232 TXD」', '2 腳為 Drive TXD；3 腳為 Drive RXD', '中文規格書第 6 頁；同頁的訊號名稱與輸出入方向', [('EE', 7, r'RS232_TXD\s+Drive RS232 RXD'), ('EZ', 6, r'RS232_TXD\s+驅動器 RS232 TXD')]),
('DEV', '高', '\n'.join([P('DE', 13), P('DZ', 13, 45), P('DS', 7)]), 'M2 報警碼位址（Dynamic data）', '0013h', '0031h', '操作員確認為 0031h；英文通訊手冊第 46 頁、英文使用手冊第 28 頁、中文使用手冊第 27 頁印 0031h', [('DE', 13, r'0013h\s+20'), ('DZ', 13, r'0013h\s+20'), ('DZ', 45, r'M2\s+0013h'), ('DS', 7, r'M2\s+0013h'), ('DE', 46, r'M2\s+0031h'), ('UE', 28, r'M2\s+0031h'), ('UZ', 27, r'M2\s+0031h')]),
('DEV', '高', P('UE', 23), 'Max duty、Min duty 的參數編號', '02-01、02-02', '02-07、02-08', '同列位址 0206h、0207h；中文使用手冊第 22 頁；英文通訊手冊第 23 頁', [('UE', 23, r'02-01\s+Max duty'), ('UE', 23, r'02-02\s+Min duty'), ('UZ', 22, r'02-07\s+Duty'), ('DE', 23, r'02-08\s+Min duty')]),
('DEV', '高', P('DE', 22) + '\n' + P('UE', 18), '01-12／01-28 選項 0 的類比輸入名稱', 'A1X/A2X', 'A0X/A1X', '英文使用手冊第 20 頁（M1: A0X、M2: A1X）；英文通訊手冊第 26 頁', [('DE', 22, 'A1X/A2X'), ('UE', 18, 'A1X/A2X'), ('UE', 20, r'M1: A0X'), ('DE', 26, r'A0X, A1X')]),
('DEV', '高', P('DE', 15) + '\n' + P('UE', 16), '簡易位置保持的參數編號（M2）', '01-15/01-13', '01-15/01-31', '英文通訊手冊第 23 頁：01-31 M2 Position keeping', [('DE', 15, '01-15/01-13'), ('UE', 16, '01-15/01-13'), ('DE', 23, r'01-31\s+M2 Position keeping')]),
('BVP、DEV、EV', '高', '\n'.join([P('BE', 15, 46), P('BZ', 16), P('DE', 16), P('DZ', 16), P('EC', 14)]), '監視資料：報警碼位址', '4061h', '4601h', 'EV 使用手冊第 47 頁、DEV 英文通訊手冊第 46 頁印 4601h；BVP 手冊本身沒有印出 4601h，請確認', [('EU', 47, r'4601h\s+Alarm'), ('DE', 46, r'M1\s+0003h\s+4601h')] + [('BE', 15, '4061h'), ('BE', 46, '4061h'), ('BZ', 16, '4061h'), ('DE', 16, '4061h'), ('DZ', 16, '4061h'), ('EC', 14, '4061h'), ('EC', 14, '4602h')]),
('DEV', '高', P('DZ', 13), '0012h 的名稱與說明', 'M1 當前轉速（軸 1 馬達轉速）', 'M2 當前轉速（軸 2 馬達轉速）', '第 12 頁 0002h 已是 M1 當前轉速；英文通訊手冊第 13 頁 0012h＝M2 Speed', [('DZ', 13, r'0012h\s+19.*M1 當前轉速\s+軸 1'), ('DZ', 12, r'0002h\s+03.*M1 當前轉速'), ('DE', 13, r'0012h\s+19.*M2 Speed')]),
('DEV', '高', P('DE', 17), 'M2 報警碼的監視資料位址', '4A61h', '4A01h', '同一本第 46 頁', [('DE', 17, '4A61h'), ('DE', 46, '4A01h')]),
('DEV', '高', P('DE', 22) + '\n' + P('DZ', 23), '01-30 的 RAM 位址', '3D1Ch', NONE, '01-29 與 01-30 印成同一個 RAM 位址 3D1Ch', [('DE', 22, r'011Ch\s+3D1Ch'), ('DZ', 22, r'011Ch\s+3D1Ch'), ('DE', 22, r'011Dh\s+3D1Ch'), ('DZ', 23, r'011Dh\s+3D1Ch')]),
('BVP、DEV、M1、LC1', '高', '\n'.join([P('BE', 18), P('DE', 20), P('UE', 16), P('UZ', 17), P('ME', 14), P('MZ', 14), P('LC', 14)]), '04-04 數位加速時間 No.3 的位址', '4004h（多數同時印 0404h）', '4003h（0403h）', 'DEV 中文通訊手冊第 20 頁、BVP 中文通訊手冊第 19 頁印 0403h／4003h；M1、LC1 手冊本身沒有印出 4003h，請確認', [('BZ', 19, r'0403h\s+4003h')] + [('BE', 18, r'0403h\s+4004h'), ('DE', 20, r'No\.3\s+0404h\s+4004h'), ('UE', 16, r'0404h\s+4004h'), ('UZ', 17, r'0404h\s+4004h'), ('ME', 14, r'0404h\s+4004h'), ('MZ', 14, r'0404h\s+4004h'), ('LC', 14, r'0403h\s+~4004h'), ('DZ', 20, r'0403h\s+4003h')]),
('CANopen', '高', P('CZ', 146), '17.10.4 控制架構圖：Torque slope 的物件編號', '60B7h', '6087h', '同一本第 144 頁物件表（看頁面影像確認）', [('CZ', 144, r'6087h\s+Torque slope')]),
('EV', '中', P('EE', 15), '警報 6（Drive overheat）的燈號次數', 'Blink 4 times', 'Blink 6 times', '中文規格書第 10 頁印「閃爍 6 次」；同表過電壓（警報 4）也印 Blink 4 times', [('EZ', 10, r'閃爍 6 次\s+6\s+驅動器過溫'), ('EE', 15, r'Blink 4 times\s+6'), ('EE', 15, r'Blink 4 times\s+4')]),
('EV', '中', P('EE', 3), '脈波輸入的最低頻率（Speed Setting Method 兩處）', '50 Hz', '100 Hz', '同頁上方印 100；第 22 頁修訂紀錄：最低頻率改為 100Hz', [('EE', 3, r'50 ~ 2kHz'), ('EE', 3, r'100 ~ 2kHz'), ('EE', 22, r'minimum frequency')]),
('DEV', '中', P('DE', 32, 40), 'C3.5 靜止間隔 1.75 ms 的條件', 'is 19200 bps', 'is over 19200 bps', '同一本第 3 頁', [('DE', 32, r'is 19200 bps'), ('DE', 40, r'is 19200 bps'), ('DE', 3, r'is over 19200 bps')]),
('DEV', '中', P('UE', 20), '03-19 的名稱', 'M2 Speed No.3', 'M2 Speed No.2', 'DEV 中文使用手冊第 20 頁印 No.2；03-20 才是 No.3', [('UE', 20, r'03-19\s+M2 Speed No\.3'), ('UE', 20, r'03-20\s+M2 Speed No\.3')]),
('EV', '中', P('EE', 8), 'CN6 第 5 腳名稱', 'ENA-A+', 'ENC-A+', 'EV 使用手冊第 8 頁印 ENC-A+；同頁第 11 腳為 ENC-A-', [('EE', 8, r'ENA-A\+'), ('EE', 8, r'ENC-A-')]),
('LC1', '中', P('LC', 14), '04-09～04-12 數位減速時間的說明', '馬達加速時間數位設定', '馬達減速時間數位設定', '同列名稱為「數位減速時間」', [('LC', 14, r'數位減速時間 No\.0\s+0408h\s+4008h\s+馬達加速時間')]),
('DEV', '中', P('DZ', 15), '狀態 3 EBRAKE 的說明', '當 BRAKE 為 ON', '當 EBRAKE 為 ON', '同列狀態名稱；英文通訊手冊第 15 頁', [('DZ', 15, r'當 BRAKE 為 ON'), ('DE', 15, r'When EBRAKE')]),
('CANopen', '中', P('CE', 130), '609Ah Homing acceleration 的說明', 'Deceleration', 'Acceleration/Deceleration', '中文版第 134 頁：歸原時的加減速度', [('CE', 130, r'609Ah.*Deceleration'), ('CZ', 134, r'609Ah.*加減速度')]),
('CANopen', '中', P('CE', 105), '6041h Statusword 位元表，bit 1、bit 0 的位置', '只印 14 格，向左偏移，bit 1、bit 0 空白', '16 格：ms ms oms oms ila tr rm ms w sod qs ve f oe so rtso', '中文版第 108 頁', [('CE', 105, r'Function\s+ms\s+oms\s+ila'), ('CZ', 108, r'ms\s+ms\s+oms\s+oms\s+ila')]),
('LC1', '低', P('LC', 32), '章節參照', '請參考 6.3、6.4', '5.3、5.4', '同手冊目錄與第 28、30 頁', [('LC', 32, r'6\.3 讀取'), ('LC', 32, r'6\.4 寫入'), ('LC', 28, r'5\.3'), ('LC', 30, r'5\.4')]),
('EV', '低', P('EU', 20), '位址寫法', '3F0Fhh', '3F0Fh', 'EV 英文通訊手冊第 17 頁印 3F0Fh', [('EU', 20, '3F0Fhh')]),
('DEV', '低', P('DE', 16, 19), 'Word 交互參照失效', '錯誤! 找不到參照來源', '補回正確的章節參照', '—', [('DE', 16, '找不到參照來源'), ('DE', 19, '找不到')]),
('M1', '低', P('MZ', 16, 20), '02-12 名稱錯字', 'OFFSET對英', 'OFFSET對應', '文意', [('MZ', 16, 'OFFSET對英'), ('MZ', 20, 'OFFSET對英')]),
]
# B: series, importance, item, place+value 1, place+value 2, why it matters, checks
B = [
('DEV', '高', 'M1 減速時間 04-xx 的編號與位址', P('DZ', 20) + '：04-09～04-12 ＝ 0404h～0407h\n' + P('DE', 20) + '：04-05～04-08 ＝ 0404h～0407h', P('DE', 21) + '：0408h 起是緩加速時間 04-09～\nLC1 通訊手冊第 14 頁：減速時間 04-09 ＝ 0408h\nBVP 英文通訊手冊第 18 頁：減速時間 04-05 ＝ 0404h', '寫入位址。請確認 M1 減速、緩加速各自的編號與位址', [('DZ', 20, r'04-09 ~\s+M1 數位減速時間 No\.0\s+0404h'), ('DE', 20, r'04-05 ~\s+M1 DEC Time No\.0 ~\s+0404h'), ('DE', 21, r'04-09 ~\s+M1 ACC Time Rate No\.0 ~\s+0408h'), ('BE', 18, r'04-05 ~\s+DEC Time No\.0 ~\s+0404h')]),
('EV', '高', 'DIR-OUT 轉向輸出的極性', P('EZ', 8) + '：CW 轉為 ON、CCW 轉為 OFF', P('EU', 14) + '：CW 為 OFF、CCW 為 ON\n' + P('EE', 13) + '：同使用手冊', '客戶依此判斷轉向，極性相反會判讀錯誤', [('EZ', 8, r'DIR-OUT.*馬達 CW 轉\s+馬達 CCW 轉'), ('EU', 14, r'CW 時，DIR-OUT 輸出「OFF」'), ('EE', 13, r'DIR-OUT is OFF while the motor is in CW')]),
('BVP', '高', '馬達狀態碼 9 的意義', P('BE', 14) + '：STO，取消激磁', P('BZ', 15) + '：簡易位置保持中，馬達以最大 50 % 額定輸出保持位置', '一版表示已斷電，另一版表示仍出力', [('BE', 14, r'9\s+STO'), ('BZ', 15, r'9\s+SLIGHT-POS')]),
('BVP', '高', '直接輸入狀態 0008h（09-17 設為 3）的位元', P('BE', 12) + '：Bit2=A0X、Bit3=A1X、Bit4=XH0…', P('BZ', 13) + '：Bit2=X3、Bit3=X4、Bit4=X5(DIO1)…', '客戶程式讀錯輸入點', [('BE', 12, r'Bit2=A0X'), ('BZ', 13, r'Bit2=X3')]),
('DEV', '高', '回生電阻最小額定功率（48V 400W）', P('UZ', 9) + '：60W', P('UE', 8) + '：100W', '選小會過熱。48V 800W 兩版都是 200W', [('UZ', 9, r'60W（48V 400W）'), ('UE', 8, r'100W \(for 48V 400W\)')]),
('M1', '高', '03-05～03-08 Duty 的單位', P('MZ', 14) + '、' + P('ME', 14) + '：1＝0.01%', P('MZ', 20) + '、' + P('ME', 21) + '：0 to 1000 [0.1%]', '輸出相差 10 倍', [('MZ', 14, r'03-08.*\(1=0\.01%\)'), ('MZ', 20, r'03-05.*\[0\.1%\]'), ('ME', 14, r'03-08.*0\.01%'), ('ME', 21, r'03-05.*\[0\.1%\]')]),
('DEV', '高', '數位輸出（Y、YH）使用外部電源 5～60 VDC 時的電流', P('DS', 1) + '：25mA', P('UZ', 10) + '、' + P('UE', 9) + '：100 mA（需外部限流電阻）', '客戶依 100 mA 選負載，若上限是 25 mA，輸出可能損壞', [('DS', 1, r'外部電源: 5 ~ 60VDC 25mA'), ('UZ', 10, r'外部 5 至 60 VDC 100 mA'), ('UE', 9, r'External 5 to 60VDC 100mA')]),
('M1', '高', '06-03 X2 輸入功能，初始值', P('MZ', 9) + '、' + P('ME', 9) + '：8（ALM-RST）', P('MS', 6) + '：5（FREE）；第 3 頁 CN6 腳位表也印 X2 [FREE]', '出廠時 X2 是警報重置或自由停止，接線行為不同', [('MZ', 9, r'06-03.*\s8\s+C'), ('ME', 9, r'06-03.*\s8\s+C'), ('MS', 6, r'06-03\s+X2.*\s5\s*$'), ('MS', 3, r'X2 \[FREE\]')]),
('M1', '中', '工作溫度', P('MS', 1) + '：-20 ~ 45 ℃', P('MS', 5) + '：0 ~ 40 ℃', '是否條件不同，請確認', [('MS', 1, r'-20 ~ 45'), ('MS', 5, r'0℃ ~ 40℃')]),
('DEV', '中', '電源電壓下限', P('DS', 1) + '：24~70 VDC', P('UE', 3) + '、' + P('UZ', 3) + '：20~70 VDC', '規格書已改為 24，使用手冊是否要跟著改', [('DS', 1, r'24~70VDC'), ('UE', 3, r'20~70VDC'), ('UZ', 3, r'20~70VDC')]),
('DEV、BVP', '中', '一次可讀寫的暫存器數量', P('DE', 7, 9) + '、' + P('BE', 7, 9) + '：最多 16 筆', P('DZ', 7, 9) + '、' + P('BZ', 8, 10) + '：最多 32 筆', '超過上限會通訊失敗', [('DE', 7, 'Up to 16'), ('DE', 9, 'up to 16'), ('BE', 7, 'Up to 16'), ('BE', 9, 'up to 16'), ('DZ', 7, '32 個'), ('DZ', 9, '32 個'), ('BZ', 8, '32 個'), ('BZ', 10, '32 個')]),
('DEV', '中', 'Broadcast 詢問間隔', P('DE', 3) + '：C3.5 ＋ 5 ms', P('DZ', 3) + '：C3.5 ＋ 10 ms', '間隔不足可能漏接指令', [('DE', 3, r'plus 5ms'), ('DZ', 3, r'\+ 10 ms')]),
('DEV、BVP', '中', 'Tb2 傳送等待時間', P('DE', 3) + '、' + P('BE', 3) + '：3 ~ 3ms', P('DZ', 3) + '、' + P('BZ', 4) + '：3 ~ 5 ms', '英文版上下限相同，疑似印錯', [('DE', 3, r'3 ~ 3ms'), ('BE', 3, r'3 ~ 3ms'), ('DZ', 3, r'3 ~ 5 ms'), ('BZ', 4, r'3 ~ 5 ms')]),
('EV', '中', '05-01 馬達過溫感測器類型，預設值', P('EC', 22) + '：1', P('EU', 58) + '：修訂紀錄「初始值修改為 2（關閉保護功能）」', '關係到過溫保護預設是否啟用', [('EC', 22, r'05-01.*normal open\s+1'), ('EU', 58, r'05-01.*初始值修改為 2')]),
('EV', '中', '02-03 運轉資料來源，預設值', P('EC', 20) + '：4', P('EU', 25) + '：0', '影響出廠後的調速方式', [('EC', 20, r'02-03.*\s4\s+C'), ('EU', 25, r'02-03.*\s0\s*$')]),
('EV', '中', '04-09 數位減速時間的 RAM 位址', P('EC', 17) + '：4009h', P('EU', 22) + '：4008h', '寫入位址', [('EC', 17, r'04-09.*4009h'), ('EU', 22, r'04-09\s+4008h')]),
('EV', '中', 'SLIGHT-POS-KEEPING 的狀態碼', P('EC', 14) + '：狀態表印 9', P('EC', 14) + '：監視資料表印 8\n' + P('EU', 47) + '：8', '客戶程式判斷狀態錯誤', [('EC', 14, r'9\s+SLIGHT-POS-'), ('EC', 14, r'8: SLIGHT-POS-KEEPING'), ('EU', 47, r'8: SLIGHT-POS-KEEPING')]),
('DEV', '中', '輸入功能設為 0 的意義（XH1、XH3）', P('UE', 11) + '：PWM-IN（XH0~XH3）', P('UZ', 12) + '：NC（X0、X1、XH1、XH3）', '該端子是否支援 PWM 輸入', [('UE', 11, r'PWM-IN \(XH0~XH3\)'), ('UZ', 12, r'NC（X0、X1、XH1、XH3）')]),
]
yes = ('同意修改', 'claude_2／2026-12-21', '')  # the operator's own words, 2026-12-21
OK = {'Max duty、Min duty 的參數編號': yes, '01-12／01-28 選項 0 的類比輸入名稱': yes, 'M2 報警碼位址（Dynamic data）': yes}
cache, bad, n = {}, [], 0
def text(k, p):
    if (k, p) not in cache: cache[k, p] = re.sub(r'[ \t]+', ' ', subprocess.run(['pdftotext', '-layout', '-f', str(p), '-l', str(p), str(PDF / (D[k] + '.pdf')), '-'], capture_output=True, text=True).stdout)
    return cache[k, p]
for r in A + B:
    for k, p, rx in r[-1]:
        n += 1
        if not re.search(rx, text(k, p), re.M): bad.append((r[2 if r in B else 3], D[k], p, rx))
print('checks', n, 'failed', len(bad)); [print('  ', b) for b in bad]
if bad: sys.exit(1)
wb = Workbook(); thin = Side(style='thin', color='BFC5CD'); box = Border(thin, thin, thin, thin)
def sheet(ws, title, note, head, widths, rows, opts):
    ws['A1'] = title; ws['A1'].font = Font(name='Microsoft JhengHei', size=14, bold=True); ws['A2'] = note; ws['A2'].font = Font(name='Microsoft JhengHei', size=10, color='555555')
    for r in (1, 2): ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(head)); ws.cell(r, 1).alignment = Alignment(wrap_text=True, vertical='center')
    ws.row_dimensions[2].height = 32
    for i, (h, w) in enumerate(zip(head, widths), 1):
        c = ws.cell(4, i, h); c.font = Font(name='Microsoft JhengHei', size=10, bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1F2D3D'); c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True); c.border = box
        ws.column_dimensions[c.column_letter].width = w
    for j, row in enumerate(rows, 5):
        for i, v in enumerate(row, 1):
            c = ws.cell(j, i, v); c.font = Font(name='Microsoft JhengHei', size=10); c.border = box; c.alignment = Alignment(wrap_text=True, vertical='top', horizontal='center' if i <= 3 else 'left')
        if row[2] == '高': ws.cell(j, 3).fill = PatternFill('solid', fgColor='F8D7DA')
        w = lambda s: sum(2 if ord(ch) > 255 else 1 for ch in s)
        ws.row_dimensions[j].height = 15 * max(sum(-(-w(line) // max(int(widths[i]) - 1, 1)) or 1 for line in str(v).split('\n')) for i, v in enumerate(row)) + 6
    dv = DataValidation(type='list', formula1='"' + ','.join(opts) + '"', allow_blank=True); ws.add_data_validation(dv); col = ws.cell(4, len(head) - 2).column_letter; dv.add(f'{col}5:{col}{4 + len(rows)}')
    ws.freeze_panes = 'E5'; ws.auto_filter.ref = f'A4:{ws.cell(4, len(head)).column_letter}{4 + len(rows)}'
    ws.page_setup.orientation = 'landscape'; ws.page_setup.paperSize = 8; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0; ws.sheet_properties.pageSetUpPr.fitToPage = True; ws.print_title_rows = '4:4'
rank = {'高': 0, '中': 1, '低': 2}; A.sort(key=lambda r: rank[r[1]]); B.sort(key=lambda r: rank[r[1]])
ws = wb.active; ws.title = '一、勘誤'
sheet(ws, '驅動器手冊勘誤表', f'共 {len(A)} 項。「建議改為」只採用手冊其他地方實際印出的內容或操作員確認的值；手冊沒有印出的，留給工程部填寫。頁碼為 PDF 頁碼。整理日期 2026-12-21。', ['編號', '系列', '重要性', '手冊與頁碼', '項目', '目前印的內容', '建議改為', '依據', '確認結果', '確認人／日期', '備註'], [7, 11, 8, 40, 26, 28, 28, 38, 12, 14, 20],
      [(f'A{i:02d}',) + r[:-1] + OK.get(r[3], ('', '', '')) for i, r in enumerate(A, 1)], ['同意修改', '不需修改', '其他（見備註）'])
sheet(wb.create_sheet('二、請確認'), '手冊內容不一致，請工程部確認', f'共 {len(B)} 項。手冊兩處寫得不同，無法從手冊判斷何者正確。頁碼為 PDF 頁碼。整理日期 2026-12-21。', ['編號', '系列', '重要性', '項目', '寫法一', '寫法二', '影響', '正確內容', '確認人／日期', '備註'], [7, 11, 8, 28, 44, 44, 30, 26, 14, 20],
      [(f'B{i:02d}',) + r[:-1] + ('', '', '') for i, r in enumerate(B, 1)], ['寫法一正確', '寫法二正確', '兩者皆可（條件不同）', '其他（見備註）'])
out = H / '驅動器手冊勘誤表-2026-12-21.xlsx'; wb.save(out); print(out, len(A), len(B))
