# H1b 高風險登記冊 PDF 看圖抽核（60 張表）

日期：2026-12-19。範圍：`/data/tmp/dx/h1/eval/h1/result.md`「PDF 抽核清單 v2」的 60 張表（登記 30、未登記但附近有標記 30）。登記冊 `/data/tmp/dx/h1/hr_registry.json`（version 2，dip／pdo／note）。類別規則：`docs/briefs/2026-12-17/h1-spec.md` 2.1，去掉 pin 類（2026-12-19 裁決）。

方法：每一頁用 `pdftoppm -r 110 -png` 轉成圖（存 `/data/tmp/claude-1000/s/508085628698/scratchpad/audit/`），用 Read 看圖判斷；同一頁只轉一次，供同頁的其他表共用。表序、頁碼、登記列（`station`）取自登記冊，圖像判斷不依賴抽取文字。我沒有改任何 worktree 或 repository，只寫了這個檔案。

證據類別：以下全是對 PDF 頁面圖像的人工判讀（observed manually），不是真機驗證，也不是自動化結果。

## 判定用語

- 正確：登記與否、類別都和圖像一致。
- 正確（非高風險）：規則字面成立、類別沒標錯，但圖像顯示只是 Modbus 訊息格式範例裡的 Slave ID 列，不是站號設定。這一欄單獨計數，不算類別錯。
- 錯（漏登）：圖像裡有該類內容，規則應該抓到而沒抓到。
- 邊界：規則字面不抓，但內容實質是 node／station ID 列；本審核把它算進錯誤數（見總計）。

「dip 登記」這 21 張的列級依據：登記冊 `station` 欄指向的那一列，名稱格是 Slave ID（18 張）；另有 canopen-zh 11 DEV CAN ID（撥碼加 Node ID）、ev-ss-zh 共通規格（內含 SW2-6／SW2-7 一列）與 ev-ss-zh 輸入外部電源圖（SW2-8 OFF）。

## 一、登記的 30 張

|#|文件|PDF 頁|表序|表標題|類|圖像所見|判定|
|---|---|---|---|---|---|---|---|
|1|bvp-com-en|34|45|4.8.1 Continuous (speed) operation|dip（列）|Multi-drive 範例的「Slave 2 response」小表，登記列是 `Slave ID｜02h｜Slave address = 2`。這是 Modbus 回應訊息的欄位範例，沒有站號設定。|正確（非高風險）|
|2|dev-com-en|37|46|4.8.1 Continuous (speed) operation|dip（列）|Example 2 的「Slave 2 (M2) response」，登記列 `Slave ID｜01h`／`02h` 欄位範例。Modbus 訊息格式。|正確（非高風險）|
|3|canopen-en|96–98|91|16.2 CiA 402 EtherCAT PDO Mapping|pdo|1600h／1A00h 起的 RPDO／TPDO Mapping，逐 Sub-Index 列出 60400010h 等映射值（map control word 等）。|正確|
|4|canopen-zh|71–74|76|13.2.2.2 PDO Mapping（09-26 = 1）|note,pdo|PDO Mapping 表，p73 的 TPDO2 Mapping 區有「Reserved for BVP.」便條與每列 Remark 的「Reserved for BVP.」。兩類都成立。|正確|
|5|ev-ss-zh|3|5|共通規格|dip|整張共通規格表；高速數位輸出列寫「ENC-A 需由撥碼 SW2-6, SW2-7 設定」。規則成立（表內有撥碼標記），而且那一列是真的撥碼設定；但整張規格表因為一列被登記，粒度偏粗。|正確（粒度偏粗）|
|6|bvp-com-en|9|17|2.3.3 Writing to multiple holding registers (10h)|dip（列）|Query 表，登記列 `Slave ID｜02h｜Slave ID = 2`。Modbus 訊息範例。|正確（非高風險）|
|7|canopen-en|78–81|82|14.2.2.1 PDO Mapping（09-26 = 0）|pdo|OMSX 的 RPDO1 Mapping 等，列出 `Index = 3051h, Sub-Index = 01h … M1: MultiDrive CMD`。|正確|
|8|canopen-zh|65–66|73|13.1 General communication objects|note|BVP OD 通用物件表，1001h 列「error_reg_m1 is reserved for BVP」、1002h 列「Motor State M2 is reserved for BVP」，都是列內適用註記。|正確|
|9|bvp-com-en|45|65|5.9 Multi-drive lite message examples|dip（列）|Example 2 的「Slave 2 response」，`Slave ID｜02h｜Slave address = 2`。Modbus 訊息範例。|正確（非高風險）|
|10|ev-com-en|8|17|2.3.2 Writing to a holding register (06h)|dip（列）|Response 表，`Slave ID｜01h｜Slave ID = 1`（Query 列文字相同）。Modbus 訊息範例。|正確（非高風險）|
|11|bvp-com-en|8|14|2.3.2 Writing to a holding register (06h)|dip（列）|Query 表，`Slave ID｜01h｜Slave ID = 1`。Modbus 訊息範例。|正確（非高風險）|
|12|canopen-en|94–96|90|16.1 MultiCMD PDO Mapping|pdo|1600h RPDO1 Mapping 起，含 `305B0108h M1: MultiDrive-Lite CMD`、1A00h–1A03h TPDO Mapping。|正確|
|13|bvp-com-en|8|15|2.3.2 Writing to a holding register (06h)|dip（列）|Response 表，`Slave ID｜01h｜Same as query`。Modbus 訊息範例。|正確（非高風險）|
|14|ev-com-en|29|51|4.9.1 Continuous (speed) operation|dip（列）|Example 2 的 Master Query，`Slave ID｜00h｜0 for broadcast.`。廣播位址的訊息欄位。|正確（非高風險）|
|15|ev-com-en|28|49|4.9.1 Continuous (speed) operation|dip（列）|Example 1 的 Slave 1 response，`Slave ID｜01h｜Slave address = 1`。|正確（非高風險）|
|16|bvp-com-en|34|43|4.8.1 Continuous (speed) operation|dip（列）|Example 1 的 Master query，`Slave ID｜00h｜0 for broadcast`。|正確（非高風險）|
|17|canopen-zh|57|68|11 DEV CAN ID|dip（表＋列）|真的撥碼表：`ID1 (SW2-1)`／`ID2 (SW2-2)` 的 Off／On 對應 Node ID (M1)／(M2) 1–8，分 Rev B/C 與 Rev D+ 兩段（兩段的 ID1／ID2 欄順序相反）。這是最典型的高風險內容。|正確|
|18|dev-com-en|7|12|2.3.1 Read holding register (03h)|dip（列）|Response 表，`Slave ID｜01h｜Same as query`。|正確（非高風險）|
|19|canopen-zh|68–71|75|13.2.2.1 PDO Mapping（09-26 = 0）|note,pdo|PDO Mapping；p70–71 多列 Remark 為粗體「Reserved for BVP.」（TPDO2 Mapping 整段）。|正確|
|20|dev-com-en|8|14|2.3.2 Writing to a holding register (06h)|dip（列）|Query 表，`Slave ID｜01h｜Slave ID = 1`。|正確（非高風險）|
|21|dev-com-en|36|42|4.8.1 Continuous (speed) operation|dip（列）|Example 1 的 Master query，`Slave ID｜00h｜0 for broadcast`。|正確（非高風險）|
|22|canopen-en|72–74|78|13.3 Modbus Register Mapping|note|Index 與 Modbus 位址對應表；p74 的 304Ah 列旁有「Reserved for BVP.」便條。note 成立。表本身不是 PDO 映射，只登記 note，沒有多標。|正確|
|23|ev-com-en|30|54|4.9.2 Positioning operation|dip（列）|Master Query，`Slave ID｜00h｜0 for broadcast.`。|正確（非高風險）|
|24|ev-com-en|28|50|4.9.1 Continuous (speed) operation|dip（列）|Slave 2 response，`Slave ID｜02h｜Slave address = 2`。|正確（非高風險）|
|25|canopen-en|60–61|73|12.4 Multi-CMD Mapping|pdo|3051h／305Bh 的 Multi-Drive／Multi-Drive Lite M1 CMD、Data1、Data2 映射表。|正確|
|26|ev-com-en|6|11|2.2.3 Exception response|dip（列）|例外回應範例表，`Slave ID｜01h`。Modbus 訊息範例。|正確（非高風險）|
|27|ev-com-en|7|14|2.3.1 Read holding register (03h)|dip（列）|Query 表，`Slave ID｜01h｜Slave ID = 1`。|正確（非高風險）|
|28|bvp-com-en|36|49|4.8.2 Positioning operation|dip（列）|Slave 2 response，`Slave ID｜02h｜Slave address = 2`。|正確（非高風險）|
|29|ev-ss-zh|7|20|輸入外部電源 SOURCE 連接|dip|這一頁是接線圖，左上角畫了撥碼開關與「SW2-8:OFF」，說明 SOURCE 連接時 SW2-8 的位置。撥碼設定成立；圖不是表，抽取出來的「表」是圖中文字。|正確|
|30|canopen-zh|96–98|89|16.1 MultiCMD PDO Mapping|pdo|1600h 起的 RPDO Mapping、`305B0108h M1: MultiDrive-Lite CMD`、1602h Net-IO 等映射。|正確|

## 二、未登記但附近有標記的 30 張

|#|文件|PDF 頁|表序|表標題|附近標記|圖像所見|判定|
|---|---|---|---|---|---|---|---|
|31|bvp-com-en|4|1|2.1 Query message|dip|ID／FC／Data／CRC 位元寬度表，散文提到 Slave ID，表內沒有 ID 值列，沒有撥碼。|正確（未登記）|
|32|canopen-en|56–58|71|12.2.1 PDO Setting|pdo|1400h–1403h、1800h–1803h 的 PDO 通訊設定（COB-ID、TransmissionType、InhibitTime）。是 PDO 通訊設定，不是映射表；p58 的「12.2.2 PDO Mapping」小節只有說明框，沒有表。|正確（未登記）|
|33|canopen-en|55–56|70|12.1 General Communication Objects|pdo|1000h–1017h 通用物件，沒有映射項。|正確（未登記）|
|34|canopen-en|37–38|45|9.1 General Communication Objects|pdo|同上，DEV 的通用物件。1014h 的參考值寫 `Node-ID`，但那是 COB-ID 公式，不是站號列。|正確（未登記）|
|35|canopen-en|34–35|42|8.1.2 Communication Profile Area|pdo|索引範圍表，其中一列文字提到「RPDOMapping number 1600h~17FFh」，只是索引範圍說明，不是映射表。|正確（未登記）|
|36|canopen-zh|9–10|5|3 Pre-defined CAN-IDs|dip|CAN-ID 對照表，列內有「180h+Node ID」之類公式，名稱格是 CAN-ID 範圍，不是 Node ID 列，沒有撥碼。|正確（未登記）|
|37|dev-com-zh|41–42|57|5.8 Multi-drive lite 應答信息格式|dip|Modbus 回應格式，名稱格是「從站位址｜ID｜01h」，不在規則的名稱清單內，且是訊息格式。|正確（未登記）|
|38|ev-com-en|5|7|2.2.3 Exception response|dip|例外碼表（EC／COMM Error Code／Cause），沒有 ID 列。|正確（未登記）|
|39|ev-com-en|4|3|2.1 Query message|dip|FC 功能碼表（03h／06h／10h），沒有 ID 列。|正確（未登記）|
|40|bvp-com-zh|34|40|4.6 Multi-drive 應答信息格式|dip|應答格式，名稱格「從站位址」，訊息格式。|正確（未登記）|
|41|dev-com-zh|41|56|5.8 Multi-drive lite 應答信息格式|dip|範例 1 回應，名稱格「從站位址」，訊息格式。|正確（未登記）|
|42|lc1-com|30|55|5.3.1 讀取暫存器(FC03h)|pdo|FC03h 讀取範例的回應位元組表（Read Data0–2、Error_Check、CRC）。是封包位元組範例，不是 Index→Item 的映射表。|正確（未登記）|
|43|bvp-com-en|5|5|2.2.2 No response|dip|無回應原因表，列「Mismatched slave ID (address)」是原因說明，不是站號值列。|正確（未登記）|
|44|ev-um|37|91|8.5 Multi-drive Lite 應答信息格式|dip|範例 1 應答，名稱格「從站位址」。訊息格式。|正確（未登記）|
|45|dev-com-en|4|1|2.1 Query message|dip|與 #31 相同的 ID／FC／Data／CRC 表。|正確（未登記）|
|46|ev-um|37|92|8.5 Multi-drive Lite 應答信息格式|dip|範例 2 應答，名稱格「從站位址」。訊息格式。|正確（未登記）|
|47|ev-um|30|74|7.8 Multi-Drive 應答信息格式|dip|FC66h／67h 應答，名稱格「從站位址」。訊息格式。|正確（未登記）|
|48|dev-com-zh|39–40|53|5.5 Multi-drive lite 詢問信息格式 (41h)|dip|詢問格式，名稱格「從站位址｜ID｜00h」與 Sub ID1／2…。訊息格式。|正確（未登記）|
|49|ev-com-en|5|6|2.2.2 No response|dip|同 #43。|正確（未登記）|
|50|bvp-com-zh|33|39|4.5 Multi-drive 詢問信息格式 (65h)|dip|詢問格式，名稱格「從站」。訊息格式。|正確（未登記）|
|51|canopen-en|75–76|80|14.1 General Communication Objects|pdo|OMSX 通用物件，沒有映射項。|正確（未登記）|
|52|canopen-zh|61–63|71|12.3 Modbus Register 對應|pdo|M0X 的 Index↔Modbus 位址對應，p61–63 沒有「Reserved for BVP」類列內註記，不是 PDO 映射。|正確（未登記）|
|53|lc1-com|31|57|5.4 Multi-drive 2.0 寫入信息格式|pdo|表上方寫「09-26: CANopen/MultiDrive2 PDO Mapping = 1 時，Mapping 如下」，表是 Index 0–15 → Write Data0…15 的映射（Data0 = Multi-Drive 指令、Data3 = 數位轉速第 0 段…）。這是 PDO／Multi-CMD 映射表，與同頁的 09-26 = 0 表（登記冊表 56）一樣沒登記，原因是章節標題「寫入信息格式」不含 Mapping 字樣，說明句在表外。|錯（漏登 pdo）|
|54|dev-com-zh|28–29|35|3.4.7 通訊參數|dip,pdo|參數表。pdo：只有 09-26／09-27／09-28 的 PDO 選擇與觸發參數，是通訊設定，不是映射表，不登記是對的。dip：09-19「RS485/CAN ID」列，描述「軸 1 的 RS485 slave ID（軸 2 的 ID 為軸 1 ID+1）、CAN Node ID（設定為 0 時，ID=1）」，是 node／station ID 設定列，名稱格不是規則清單的字，所以沒登記。|錯（邊界：漏登 dip 列）|
|55|ev-com-en|4|2|2.1 Query message|dip|ID／FC／Data／CRC 位元寬度表。|正確（未登記）|
|56|canopen-en|84–85|84|14.3 Modbus Register Mapping|pdo|OMSX 的 Index↔Modbus 位址對應，p84–85 沒有適用註記，不是 PDO 映射。|正確（未登記）|
|57|canopen-zh|59–61|70|12.2.1 PDO Setting|pdo|PDO 通訊設定（COB-ID、TransmissionType），不是映射表。|正確（未登記）|
|58|bvp-com-en|26–28|36|3.4.7 Communication parameters|dip,pdo|同 #54：09-19「RS485/CAN ID」列，「RS485 slave ID. CAN Node ID (ID=1 when this value is 0)」。pdo 只是 09-26～09-28 設定參數，不登記是對的。|錯（邊界：漏登 dip 列）|
|59|canopen-en|38–40|46|9.2.1 PDO Setting|pdo|PDO 通訊設定，不是映射表（映射在其後的 9.2.2.1，另有登記）。|正確（未登記）|
|60|lc1-com|25|43|4.8 Multi-drive lite 應答信息格式|dip|範例 1、2 應答，名稱格「從站位址」。訊息格式。|正確（未登記）|

## 三、總計

|項目|張數|
|---|---|
|抽核總數|60|
|登記 30：類別成立|30|
|登記 30：其中只是 Modbus 訊息格式的 Slave ID 列（非站號設定）|18|
|登記 dip 共計|21（18 張 Modbus 訊息格式列、3 張真的撥碼內容）|
|登記 pdo|7（全部是映射表；其中 2 張同時是 note）|
|登記 note|4（全部有列內註記；其中 2 張同時是 pdo）|
|未登記 30：判斷正確|27|
|未登記 30：判斷錯（漏登）|3|
|其中明確漏登（pdo 映射表）|1（lc1-com 表 57）|
|其中邊界漏登（dip，node ID 參數列）|2（dev-com-zh 表 35、bvp-com-en 表 36 的 09-19）|

**錯誤類別數：3／60**（登記類別錯 0、漏登 3）。過關線是至多 1 張錯，所以**本次抽核不過**。

如果只照規則字面（名稱格必須是 Node ID／站號／局號／Slave ID／通訊 ID，標題必須含 PDO Mapping 字樣）算，漏登 dip 那兩張可以不算，則錯 1／60，剛好踩線。我把它們算進去的理由：這一列的描述就是 slave ID／CAN Node ID 設定與「軸 2 的 ID 為軸 1 ID+1」的規則，屬於「node／station ID 列」的實質內容，規則字面卻抓不到。這是判斷題，請 PM 看這兩列後裁決。

## 四、其他觀察（不計入 60 張）

1. 登記冊的 `dip` 列級登記有 18／21 是 Modbus 訊息格式範例，這些列的值（`01h`、`02h`、`00h`）是封包範例，不是使用者要設定的站號。這是上一輪裁決已承認的 dip 規則偏寬問題。同樣的訊息格式，中文版手冊（名稱格寫「從站位址」「從站」）沒有登記，英文版（名稱格寫 `Slave ID`）登記了，同一內容因用字不同而登記不一致。
2. 漏登的 LC1 映射表不只一張：同頁 5.4 的 09-26 = 0 版本（表 56，跨 p30–31）也沒登記。兩張同屬一個根因：說明句在表外，標題沒有 Mapping 字樣。
3. canopen-zh 表 72「12.4 Multi-CMD 對應 (Multi-drive / Multi-drive Lite)」（p63–64）沒有登記，而英文版 12.4 Multi-CMD Mapping（表 73，上表 #25）有登記。原因是 `PDO` 規則只認 `Multi-CMD Mapping`／`PDO 映射`，中文標題寫的是「對應」。這張不在抽樣內，是我檢查登記冊時順帶看到的；內容是 3051h／305Bh 的 Multi-Drive 映射。
4. ev-ss-zh 表 5（共通規格）因為一列提到 SW2-6／SW2-7 就整張登記；真的撥碼內容只佔一列。這與開發題 mvp3-144 的誤轉是同一個原因。
5. 沒有看的頁：canopen-en p79、p80、p95、p97 與 canopen-zh p69、p72、p74、p97、p98 沒有逐頁開圖；這些頁都在已看過首尾頁的連續映射表內（同表的起訖頁都已確認是映射內容），不影響判定。
