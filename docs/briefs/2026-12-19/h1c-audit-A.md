# H1c 第二次 PDF 抽核：A 部分（全看 35 張變動表＋10 張移出表）

判定依據：`fable-h1c.md` 第二節（含「不屬於這兩類」清單）。清單：`/data/tmp/dx/h1/eval/h1/result.md` 抽核清單 v3 A 部分。登記冊：`/data/tmp/dx/h1/hr_registry.json`。
方法：每頁以 `pdftoppm -r 110` 轉成圖（`/data/tmp/claude-1000/s/508085628698/scratchpad/auditA/`），用看圖判斷，不依擷取文字。表序、頁碼依清單；PDF 頁碼以頁尾「Page n of N」核對一致。

## 結論

- 35 張變動表：**錯 3 張**（ev-um 表 155；ev-ss-zh 表 19、表 20），線是 0 錯，**未過**。
- 另有 8 組存疑（見第三節），其中沒有一組被當成「對」來壓低錯誤數；若操作員或 Fable 裁定它們也算錯，錯誤數會上升。
- 10 張移出的訊息格式表：10 張都只是封包格式或範例，**移出正確**。

## 一、35 張變動表逐表

類別欄：pdo＝整張表登記 pdo；dip＝整張表登記 dip；dip 列＝只登記列。

### pdo（15 張）

|文件|頁|表序|標題|類別|圖上看到|判定|
|---|---|---|---|---|---|---|
|canopen-en|168|138|17.12.4 PDO|pdo|RPDO1 (1600h) 的 Subindex 1~5，值 0x60400010 等映射值，說明「map control word」等|對|
|canopen-en|168|139|17.12.4 PDO|pdo|RPDO2 (1601h)，值 0x30431510、0x30431610，「map Joint control Kp/Ks」|對|
|canopen-en|168|140|17.12.4 PDO|pdo|TPDO1 (1A00h)，值 0x60410010 等，「map status word」等|對|
|canopen-zh|172|132|17.12.4 PDO|pdo|同 en 的 RPDO1，映射值表|對|
|canopen-zh|172|133|17.12.4 PDO|pdo|同 en 的 RPDO2|對|
|canopen-zh|172|134|17.12.4 PDO|pdo|同 en 的 TPDO1|對|
|cia402|54|40|11.4 PDO|pdo|RPDO1 (1600h) 映射值表|對|
|cia402|55|41|11.4 PDO|pdo|RPDO2 (1601h) 映射值表|對|
|cia402|55|42|11.4 PDO|pdo|TPDO1 (1A00h) 映射值表|對|
|canopen-zh|50–51|51|9.4 Multi-CMD 對應|pdo|欄位 Index｜Description｜Sub-Index｜Read or Write｜Data Type｜參考值｜備註；列 3051h/3052h/305Bh/305Ch 的 Multi-Drive CMD、Data1、Data2 物件定義。標題含「Multi-CMD 對應」，但表內沒有映射值（沒有 0xXXXXXX08/10/20）|存疑 D1（見第三節）|
|canopen-zh|63–64|72|12.4 Multi-CMD 對應|pdo|同上（3051h、305Bh 兩組）|存疑 D1|
|canopen-zh|89|84|14.4 Multi-CMD 對應|pdo|同上（3051h、305Bh 兩組）|存疑 D1|
|lc1-com|28–29|52|5.3 Multi-drive 2.0 讀取信息格式|pdo|表上方一行「設定由 DATA Mapping 參數來決定，目前只有一個選項如下表」；表為 Index 0–15 → Read Data0..15 的意義（馬達狀態、警報狀態、當前轉速…）。這是資料映射表，不是封包位元組表（封包表在 5.3.1 之後另有）|存疑 D2（見第三節）|
|lc1-com|30–31|56|5.4 Multi-drive 2.0 寫入信息格式|pdo|說明行「09-26: CANOpen/MultiDrive2 PDO Mapping = 0 時, Mapping 如下」；Index 0–15 → Write Data0..15 的意義|對（P2 成立，且確為映射表）|
|lc1-com|31|57|5.4 Multi-drive 2.0 寫入信息格式|pdo|說明行「09-26 … PDO Mapping = 1 時, Mapping 如下」；同上，另一種映射|對|

### dip 整張表（1 張）

|文件|頁|表序|標題|類別|圖上看到|判定|
|---|---|---|---|---|---|---|
|ev-ss-en|6|13|SW1 RS-485 Slave ID Setup|dip|SW1 撥盤 0–F 對應 RS-485 Slave ID（Broadcast、1…15），整張就是站號撥碼表|對|

### dip 只登記列（19 張）

|文件|頁|表序|標題|登記的列（看圖結果）|同表其他撥碼／站號列|判定|
|---|---|---|---|---|---|---|
|afs-ss-en|7|25|CN6 RS232 Communication Connector|「Setting Switch｜SW1｜No.1 數位輸入電源…、No.2 RS485 終端電阻…」：真撥碼列。注意這列在圖上屬於右下方另一張無標題表（Name｜Display｜Description），標題「CN6…」是擷取時掛上的；列本身正確|CN6 的針腳表（8 列）無撥碼列；右表其他列為 VR、LED，無撥碼|對（標題掛錯，見第三節 D5）|
|bvp-com-en|26–28|36|3.4.7 Communication parameters|09-19「RS485/CAN ID：RS485 slave ID／CAN Node ID」：站號設定列|09-01~09-32 全看：09-18 協定、09-20 鮑率、09-22 CAN 鮑率、09-30 CANopen Mode（11/29 bit ID，不是站號）、09-32 選 RS485/CAN，皆不是站號；無漏|對|
|bvp-com-zh|27–29|35|3.4.7 通訊參數|09-19「軸 1 的 RS485 slave ID… CAN Node ID」|同上，無漏|對|
|dev-com-en|28–30|35|3.4.7 Communication parameters|09-19「RS485 slave ID of M1 (M2 ID = M1 ID+1)／CAN Node ID」|同上，無漏（09-01~09-15 的「+100/+200」是軸別，不是站號）|對|
|dev-com-zh|28–29|35|3.4.7 通訊參數|09-19「軸 1 的 RS485 slave ID…」|同上，無漏|對|
|lc1-com|20–21|36|3.4.7 通訊參數|09-19「RS485 Slave ID（設定為 0 時，ID=1）」|09-18 協定、09-20 鮑率、09-21 C3.5 皆非站號；無漏|對|
|ev-um|5|6|2.5. 驅動器各部名稱與說明|SW1[通訊站號設定]、SW2 的 No.1~3、No.4、No.5、No.6,7、No.8 共 6 列：全是撥碼規格列|表內撥碼列只有這 6 列，全部已登記；無漏|對|
|ev-um|57|155|附錄 E.00 的差異說明|登記「SW1｜（空）」「SW2｜（空）」兩列。圖上第 57 頁**沒有任何表**，只有接線示意圖；SW1、SW2 只是示意圖上的零件標籤，第二格是空的，沒有任何開關設定內容。這是圖轉出來的「連接至｜訊號」表的標籤列|同表無真正撥碼列|**錯**（列不是撥碼設定列）|
|dev-um-en|5|5|2.4 Names and functions of parts|「Communication terminal resistor setup｜SW1（SW1-1、SW1-2）」「Communication ID setup｜SW2（M1/M2 ID 對 SW2-1/2-2）」：真撥碼與站號列|其餘 15 列為端子、LED，無撥碼|對|
|dev-um-zh|5–6|4|2.4. 驅動器各部名稱與說明|「通訊終端電阻設定｜SW1」「通訊ID設定｜SW2（D 版以後／C 版以前）」|其餘列無撥碼；6 頁頂部為續表（ALM-M2、保護接地端子）與頁尾註記，非撥碼列|對|
|ev-com-en|2|0|1 Overview|4 列：Drive slave ID（SW1 dial）、Baud rate（SW2）、Modbus Protocol（SW2-5）、Terminal Resistor（SW2-4）：全是撥碼設定列|表只有這 4 列|對|
|ev-ss-en|2–3|5|Common Specifications|登記「High Speed Digital Outputs … programmable functions for YH (SW2-6, SW2-7 setup required)」：這是輸出規格列，文字中點名 SW2-6、SW2-7，但本身不是撥碼規格列|同表無其他含撥碼的列|存疑 D3|
|ev-ss-en|10|30|5. Connection Diagram|登記「SW2｜8｜ON｜SW2 Setting; SW2-8:ON」。圖上第 10 頁是接線圖，不是表；圖左上有 SW2 撥碼示意（8 號撥 ON），文字「Please set the SW2-8 to ON」。內容確為一個開關設定，但來源是圖不是表|圖內無其他撥碼|存疑 D4|
|ev-ss-en|11|31|5. Connection Diagram|同上，SW2-8:OFF，「Please set the SW2-8 to OFF」|無其他|存疑 D4|
|ev-ss-zh|3|5|共通規格|登記「高速數位輸出信號…（ENC-A 需由撥碼 SW2-6, SW2-7 設定）」：輸出規格列，點名撥碼|同表其他列無撥碼|存疑 D3|
|ev-ss-zh|5|10|連接器與各部功能|通訊站號設定 SW1，SW2(No.1~3)、(No.4)、(No.5)、(No.6,7)、(No.8) 共 6 列：全是撥碼規格列|其他列為 CN、LED，無撥碼；6 列全已登記；無漏|對|
|ev-ss-zh|6|19|輸入內部 5V SINK 連接|登記 2 列：「SW2｜8｜ON｜SW2-8:ON」（圖左上撥碼示意，內容是開關設定）；「SW2｜1｜—｜—」（只是撥碼示意圖上「8 ON↑ 1」的「1」端標記，沒有任何設定）。表本身是接線圖轉出來的，第 6 頁下半是接線圖|另有 CN4、CN5 針腳表，無撥碼列|**錯**（有一列不是設定列；另一列見 D4）|
|ev-ss-zh|7|20|輸入外部電源 SOURCE 連接|登記 2 列：「SW2｜8｜OFF｜SW2-8:OFF」與「SW2｜1｜—｜—」，情形同 19|無|**錯**（同上）|
|ev-ss-zh|8–9|21|可變更分配的輸入/輸出信號功能|登記「輸出｜NA｜ENC-A:｜編碼器 Channel A 信號。要使用此功能需將 SW2-6=OFF、SW2-7=ON」：訊號功能列，描述裡點名撥碼條件，不是撥碼規格列|同表其他列（輸入 0~21、輸出 0~16、MBRAKE）無撥碼|存疑 D3|

## 二、10 張移出的訊息格式表

|文件|頁|表序|標題|圖上看到|判定（移出是否正確）|
|---|---|---|---|---|---|
|bvp-com-en|34|44|4.8.1 Continuous (speed) operation|Example 1 的 Master query／Slave 1 response／Slave 2 response 位元組表（Slave ID 00h、Sub ID…）|是封包範例，移出正確|
|bvp-com-en|35|46|4.8.1 Continuous (speed) operation|Example 2 的 master query／response 位元組表|是封包範例，移出正確|
|bvp-com-en|45|63|5.9 Multi-drive lite message examples|Example 2 master query／slave response 位元組表|是封包範例，移出正確|
|dev-com-en|7|11|2.3.1 Read holding register (03h)|範例表（Register／Data）、Query、Response 位元組表|是封包格式與範例，移出正確|
|dev-com-en|37|45|4.8.1 Continuous (speed) operation|Example 2 master query／response|是封包範例，移出正確|
|dev-com-en|45|64|5.9 Multi-drive lite message examples|Example 2 master query／response|是封包範例，移出正確|
|ev-com-en|6|9|2.2.3 Exception response|例外應答範例（Slave ID 01h、Function Code 86h…）|是封包範例，移出正確|
|ev-com-en|6|10|2.2.3 Exception response|同頁另一個例外應答範例|是封包範例，移出正確|
|ev-com-en|7|15|2.3.1 Read holding register (03h)|同頁的 Query／Response 位元組表（Slave ID 01h、Function Code 03h…）|是封包格式，移出正確|
|ev-com-en|35|65|5.9 Multi-drive let message examples|Example 1 master query／slave 1、2 response|是封包範例，移出正確|

結果：10 張全部只是封包格式或範例，內容沒有撥碼或站號設定列，也沒有 PDO 映射；**錯 0**。（ev-com-en 表 9、10 在同頁四張例外應答表中的哪兩張，清單沒有逐一指明；同頁四張全看過，皆為範例。）

## 三、存疑（不判為對，也沒有計入錯數）

|編號|表|碰到的規則文字|存疑原因|
|---|---|---|---|
|D1|canopen-zh 表 51、72、84（Multi-CMD 對應）|P1：「`section_path`＋表標題含 PDO（… 只多了『對應』與 MultiCMD 不帶分隔）」；不屬於清單：「Modbus Register Mapping／對應」「PDO 通訊設定」|標題符合 P1 的字面；但表內容是 Multi-Drive 物件（3051h…）的 Index／Sub-Index 定義，沒有 PDO 映射值，也不是 Modbus 暫存器對應。要裁定「Multi-CMD 對應」算不算 pdo 類|
|D2|lc1-com 表 52（5.3 讀取信息格式）|P2：「表的說明區有一行含 PDO_CAP」；不屬於清單：「Modbus／Multi-drive 訊息格式」|說明行含「DATA Mapping」，內容是 Read Data 索引表（映射表性質，與表 56、57 同族），但表在「讀取信息格式」一節下，標題是「信息格式」|
|D3|ev-ss-en 表 5、ev-ss-zh 表 5、表 21|D2：「資料列有任一格含 SWITCH」；不屬於清單：「只寫『可由開關設定』而沒有指出哪一顆開關的規格列」|這些列是輸出規格或訊號功能列，文字裡點名了 SW2-6、SW2-7；清單排除的是「沒有指出哪一顆開關」的列，反面是否等於「點名了就算」，規則沒有明講|
|D4|ev-ss-en 表 30、31；ev-ss-zh 表 19、20 的 SW2-8 列|D2 與 SWITCH 定義|內容確為一個開關設定（SW2-8 ON／OFF），但 PDF 上它是接線圖的圖說，不是表格；規則沒有說圖轉表算不算|
|D5|afs-ss-en 表 25|D2（只登記列，寫進 `station`）|登記的列是對的撥碼列，但擷取時掛在「CN6 RS232」標題下（圖上它是右方無標題表的一列）；若 RAG 以標題檢索，標題與內容不符|


## 四、總計

|項目|數量|
|---|---|
|變動表總數|35|
|對|23|
|錯|3（ev-um 155；ev-ss-zh 19；ev-ss-zh 20）|
|存疑（不計入對、也不計入錯）|9 張（canopen-zh 51、72、84；lc1-com 52；ev-ss-en 5、30、31；ev-ss-zh 5、21）；afs-ss-en 25 的列對，只有標題掛錯，已計入「對」|
|移出的訊息格式表|10 張，錯 0|

註：ev-ss-zh 19、20 因表中另有存疑的 SW2-8 列（D4），判錯的理由只用「SW2｜1｜—｜—」這一列，與 D4 無關。

線是「35 張錯 0」：目前錯 3，**未達線**。若操作員把 D1–D4 任一項裁定為錯，錯數更高。
