# H1c 第二次 PDF 抽核 B（隨機 60 張）

日期：2026-12-19。清單：`/data/tmp/dx/h1/eval/h1/result.md`「PDF 抽核清單 v3」B 部分。登記冊：`/data/tmp/dx/h1/hr_registry.json`。判定只依 `fable-h1c.md` 第二節（含「不屬於這兩類、不登記」清單）。頁面圖：`/data/tmp/claude-1000/s/508085628698/scratchpad/auditB/`（pdftoppm 110 dpi，89 頁，逐頁用圖判讀，同頁多表共用）。

說明：登記類 note 第二節寫「照舊」，定義取自 `h1-spec` 2.1 與 `mvp4.SERIES_NOTE`（「Reserved for BVP.」「僅適用於…」這類列內適用註記，一般註腳不登記）。長 PDO 映射表（3～4 頁）逐頁中只開了代表頁（每張表至少開頭頁與一個中段頁），其餘頁是同一表格的重複列；未登記表則全部頁都開過。

## 逐表判定

|#|文件|頁|表序|標題|登記？|類|圖上所見|判定|
|---|---|---|---|---|---|---|---|---|
|1|canopen-en|25|33|5.4 3. PDO Mapping|登記|pdo|只有「PDO Mapping Parameters」結構表（1600h…、Sub-Index 00h–08h、Mapping Parameter n），沒有任何映射值|存疑 D1|
|2|canopen-en|40–42|47|9.2.2 PDO Mapping|登記|pdo|1600h RPDO1 Mapping 起，Reference Value 如 30510108h、30460108h，逐列對應物件|正確|
|3|canopen-en|42–43|48|9.2.2 PDO Mapping|登記|pdo|09-26=0 與 =1 的映射列，值如 305C0108h、304A0108h|正確|
|4|canopen-en|48|52|9.4 Multi-CMD Mapping|登記|pdo|3051h–305Ch 的 Multi-Drive 物件表（Write Only、CMD／Data），沒有 0x…08／10／20 映射值|存疑 D2|
|5|canopen-en|62–63|74|13.1 General Communication Objects|登記|note|BVP OD 通用物件表，1001h、1002h 列 Remark 為「(…is reserved for BVP)」|正確|
|6|canopen-en|65–68|76|13.2.2.1 PDO Mapping list（=0）|登記|note、pdo|映射值列（30510108h 等）；p67 多列粗體「Reserved for BVP.」且有「Reserved for BVP.」便條|正確|
|7|canopen-en|68–71|77|13.2.2.2 PDO Mapping list（=1）|登記|note、pdo|同上；p69、p71 多列「Reserved for BVP.」|正確|
|8|canopen-en|81–83|83|14.2.2.2 PDO Mapping（=1）|登記|pdo|映射值列（305B0108h、30460810h）|正確|
|9|canopen-en|99–101|92|16.3 CiA 402 CAN PDO Mapping|登記|pdo|60400010h、60600008h、607A0020h 等映射值|正確|
|10|canopen-zh|42–45|48|9.2.2.1 PDO Mapping（=0）|登記|pdo|映射值列 30510108h 等|正確|
|11|canopen-zh|75–77|77|13.3 Modbus Register Mapping|登記|note|Modbus 暫存器對應；p77 的 304Ah 列有「Reserved for BVP.」便條（3052h、305Ch 同）。不是 PDO，只以 note 登記|正確|
|12|canopen-zh|84–86|82|14.2.2.2 PDO Mapping（=1）|登記|pdo|映射值列 305B0108h 等|正確|
|13|canopen-zh|93|87|16 Dexmart PDO Mapping|登記|pdo|6 列表：Control Mode 0–5 對應「MultiCMD／CIA402 ECat／CIA402 CAN PDO Mapping」，是選用哪套映射的對照，沒有映射值|存疑 D3|
|14|canopen-zh|93–96|88|16.1 MultiCMD PDO Mapping|登記|pdo|1600h… 映射值列 30510108h、30510210h|正確|
|15|canopen-zh|101–103|91|16.3 CIA402 CAN PDO Mapping|登記|pdo|60400010h、607A0020h 等映射值|正確|
|16|dev-ss|4|13|SW2 通訊 ID 設定（D 版以後）|登記|dip|SW2-1／SW2-2 對應軸 1、軸 2 ID 的表|正確|
|17|dev-ss|4|14|SW2 通訊 ID 設定（C 版以前）|登記|dip|同上，C 版以前的組合|正確|
|18|ev-ss-en|6|14|SW2 IO and Communication Set Switch|登記|dip|SW2-1…SW2-8 逐列功能（波特率、終端電阻、協定、YH、輸入電源）|正確|
|19|ev-um|9|21|3.3.1 數位輸入信號回路|登記|dip|兩列表：SW2-8 數位輸入電源設定 ON／OFF|正確|
|20|ev-um|39|100|9.1 RS-485 通訊控制概要|登記|dip|開關設定說明表：SW1 通訊站號設定（0 廣播、1～F 站號）與 SW2 No.1～5（波特率、終端電阻、協定）|正確|
|21|bvp-com-en|20–21|30|3.4.2 Motor parameter|未登記|—|01-01～01-32 馬達參數；無開關列、無站號設定列、無映射值、無列內適用註記|正確（不登記）|
|22|bvp-com-zh|45|64|A1 - 保護功能|未登記|—|錯誤碼對照表；無上述四項|正確|
|23|canopen-en|20|32|5.1 PDO Basic|未登記|—|PDO 通訊參數（COB-ID、Transmission type、Inhibit time），屬排除清單「PDO 通訊設定」|正確|
|24|canopen-en|122|113|17.6.2.1 Classification by signal source|未登記|—|歸零方式分類表；「limit switch」是歸零訊號，不是撥碼|正確|
|25|canopen-zh|54|60|10.5 Encoder 馬達 2 速度控制|未登記|—|範例訊框（ID／RTR／DLC／Data），排除清單「範例訊框」|正確|
|26|canopen-zh|54|62|10.6 Encoder 馬達 2 位置控制|未登記|—|同上，範例訊框|正確|
|27|canopen-zh|79–81|80|14.2.1 PDO Setting|未登記|—|RPDO／TPDO 通訊參數（COB-ID、TransmissionType），排除清單「PDO Setting」|正確|
|28|dev-com-en|22–23|30|3.4.2 Motor parameter|未登記|—|01-xx、02-xx 參數表，無站號設定列、無開關列、無映射值、無系列適用註記（02-xx 列的條件句在另一張表）|正確|
|29|dev-ss|2|5|CN1 MBRAKE 抱閘輸出|未登記|—|MB1-／MB1+／MB2-／MB2+ 腳位表|正確|
|30|dev-um-zh|20|31|4.4.2 速度運轉模式（OP 模式）|未登記|—|D1／D0 ON／OFF 選資料 No.0～3 的表；D0、D1 是輸入端子功能，不是撥碼|正確|
|31|ev-ss-zh|9|22|多段運轉資料設定|未登記|—|M2／M1／M0 ON／OFF 對應運轉資料 No.0～7；M0～M2 是輸入功能，不是撥碼（同頁上方 ENC-A 列含 SW2-6／SW2-7，但屬另一張表，不在本表）|正確|
|32|ev-ss-zh|13|36|水平安裝尺寸|未登記|—|頁面只有尺寸圖，無開關列|正確|
|33|ev-um|27|66|6.3.3 脈波頻率 PFM 調 Duty|未登記|—|參數設定與輸入頻率對輸出表；無上述四項|正確|
|34|ev-um|56|153|附錄 E.00 的差異說明|未登記|—|尺寸圖頁，無表格內容符合|正確|
|35|lc1-com|18–20|34|3.4.5 I/O 參數|未登記|—|05-13～06-32、09-xx 參數表，無站號設定列；「保留」不是適用註記|正確|
|36|bvp-com-zh|43|58|5.9 Multi-drive lite 通訊範例|未登記|—|Modbus 訊息格式表，從站位址（ID）、Subt ID 列，屬排除清單|正確|
|37|bvp-com-zh|43|60|5.9 Multi-drive lite 通訊範例|未登記|—|同上，應答表的從站位址列|正確|
|38|bvp-ss-en|2|3|LED|未登記|—|LED 說明表（PWR-LED、STA-LED）|正確|
|39|canopen-en|105|96|17.1.4.1 6040h - Controlword|未登記|—|Command encoding table（Bit 7／3／2／1／0）；非撥碼、非站號|正確|
|40|canopen-zh|39–40|46|9.1 General communication objects|未登記|—|DEV OD 通用物件；1014h「00000080h + Node-ID」屬 CAN-ID 公式列，排除；備註只有「保留」|正確|
|41|canopen-zh|40–42|47|9.2.1 PDO Setting|未登記|—|RPDO／TPDO 通訊參數（COB-ID = … + Node-ID）|正確|
|42|canopen-zh|55|63|10.6 Encoder 馬達 2 位置控制|未登記|—|範例訊框（181h／281h 回應）|正確|
|43|dev-com-zh|5|4|2.2.2 無應答|未登記|—|傳送異常原因表與「非傳送異常」表（含「從站位址不一致」），排除清單「無回應原因列」|正確|
|44|dev-com-zh|32|38|4.4 Multi-drive Modbus 功能碼|未登記|—|FC 65h／66h／67h 表；「ID=0」只出現在說明文字|正確|
|45|ev-com-en|3|1|2 Standard Modbus communication mode|未登記|—|Tb1／Tb2／Tb3／C3.5 時序說明表|正確|
|46|ev-ss-en|3|6|RS-485 Communication Specifications|未登記|—|「set by switch」「can be set by switch」未指明哪一顆開關，排除清單第三項|正確|
|47|ev-um|32|81|7.11.1 連續運轉指令範例|未登記|—|Modbus 範例訊框，從站位址（ID）、Sub ID 列|正確|
|48|ev-um|44|131|9.5.1 RS-485 NET-IO 多台廣播控制範例|未登記|—|站 1／站 2 參數設定表（02-03、09-xx 值），無站號設定列；同頁訊框表屬排除清單|正確|
|49|lc1-com|26|46|4.9 Multi-drive lite 通訊範例|未登記|—|Modbus 範例訊框，從站位址列|正確|
|50|oms1-ss|4|4|Dimension (mm)|未登記|—|頁內表格是 J2 腳位表（Pin 1–6）；「SW1: CAN Terminal R Setting」只是圖上標註，不是表列|正確|
|51|bvp-com-en|26|35|3.4.6 Control PID parameters|未登記|—|07-01～07-32 PID 參數|正確|
|52|bvp-com-zh|30–31|36|4.2 Multi-drive 通訊方式|未登記|—|Tb1～C3.5 時序符號表|正確|
|53|canopen-zh|13|14|4.3.1 2.1 SDO Upload initiate|未登記|—|封包格式（580h + Node-ID）、回應 Data 0 表、範例訊框，排除清單|正確|
|54|canopen-zh|22|33|5.1 PDO Basic|未登記|—|PDO 通訊參數，排除清單|正確|
|55|dev-com-zh|26–27|33|3.4.5 I/O 參數|未登記|—|06-01～06-32：06-01～06-08 說明「設定+100：只有軸 1 有效；+200：只有軸 2 有效；EX: 101 為僅軸 1 的 START/STOP」，06-22 同理；無開關、站號、映射值|存疑 D4|
|56|dev-um-zh|8|7|3.3.1 電源線連接|未登記|—|連接器規格表與固定分配 PIN 表|正確|
|57|dev-um-zh|8|10|3.3.3 電磁煞車連接 (CN1)|未登記|—|連接器規格表|正確|
|58|dev-um-zh|22–23|33|4.5.1 使用 Duty 模式的參數設定|未登記|—|02-07～02-12、02-25：多列描述「僅當參數 01-12 / 01-28 為 0,2 或 3 時有效」，是參數條件，不是系列適用註記|存疑 D5|
|59|ev-ss-zh|2|3|產品規格|未登記|—|電氣規格表；腳註「*3 僅供本驅動器 I/O 使用」是一般註腳；無開關、站號、映射值|正確|
|60|omj1e-ss|7|14|Wiring Diagrams|未登記|—|EtherCAT IN／OUT 腳位表（Pin 1–8）|正確|

## 合計

- 60 張：登記 20、未登記 40。
- 確定錯：0。
- 存疑：5（登記 3、未登記 2）。
- 正確：55。
- 閘線：60 張錯 ≤1。確定錯 0 已過；但存疑 5 張都不依有利方向裁定。依「確定錯＋全部存疑算錯」的最壞算法是 5 張，超過線；依「全部存疑算對」是 0 張。真實數字是「確定錯 0、存疑 5」，結論待 PM 逐張對照第二節定案。
- 必含清單（開關列、站號設定列、PDO 映射值、列內系列適用註記）：未登記的 40 張在圖上沒有看到屬於這四項的列，0 漏。存疑 D4、D5 是「適用／僅」類字句是否算 note 的問題，不是前三項。

## 存疑清單（不裁決）

|編號|表|圖上所見|牽涉的規則原文|兩種讀法|
|---|---|---|---|---|
|D1|canopen-en 33（5.4 PDO Mapping，p25）|PDO Mapping Parameters 的結構表，沒有映射值|P1「`section_path`＋表標題含 `PDO`」；P2「表的說明區有一行含 `PDO_CAP`」（上方「PDO Mapping Parameters:」）；P3 要求至少 2 列含 `PDO_ENTRY`（此表 0 列）。第二節排除「PDO 通訊設定（PDO Basic…）」|規則字面成立（P1、P2）；若 pdo 類指「映射值」，這張沒有映射值|
|D2|canopen-en 52（9.4 Multi-CMD Mapping，p48）|Multi-Drive 物件（3051h…305Ch）的索引表，無映射值|`PDO` 正規式含 `Multi[- ]?CMD\s*(Mapping|映射|對應)`，標題字面命中；第二節排除「Modbus Register Mapping／對應」|規則字面成立；內容是 Multi-CMD 物件字典，不是 PDO 映射列|
|D3|canopen-zh 87（16 Dexmart PDO Mapping，p93）|Control Mode 對應 Mapping 方式的 6 列選擇表|P1 標題含 `PDO`；第二節沒有提到「映射選擇表」|規則字面成立；它指出該用哪一套映射，沒有映射列|
|D4|dev-com-zh 33（3.4.5 I/O 參數，p26–27）|06-01～06-08 的「+100／+200 決定軸 1／軸 2 有效；EX: 101 為僅軸 1 的 START/STOP」，06-22「+0 或 +100 為軸 1 輸出，+200 為軸 2 輸出」|note「照舊」，h1-spec 2.1：「`mvp4.SERIES_NOTE`（『Reserved for BVP.』『僅適用於…』）」；`SERIES_NOTE` 要求後接型號或系列名，「僅軸 1」不符；第二節排除「用參數設定…的列」類似的一般說明|算「列內適用註記」＝漏登；算參數值編碼說明＝不登記|
|D5|dev-um-zh 33（4.5.1 Duty 模式參數，p22–23）|02-07、02-08、02-10、02-11、02-12：「僅當參數 01-12 / 01-28 為 0,2 或 3 時有效」|同 D4；h1-spec 2.1 說一般註腳不登記，另有「讀反註記或條件」是 note 類要抓的錯誤型態|算條件式適用註記＝漏登；算一般條件說明＝不登記|

## 其他觀察（不影響判定）

- 被抽到的 pdo 登記表中，canopen-en 33、52、canopen-zh 87 都是「標題帶 PDO／Mapping、內容不是映射列」的型態，全部由 P1 或 P2 命中；v3 的 P3 不會誤命中它們（0 列有映射值）。若 PM 認定這類不屬 pdo，P1、P2 就是這批誤登的來源。
- 同一型態的相反方向（Modbus 暫存器對應表）：canopen-zh 77 只因 304Ah、3052h、305Ch 的「Reserved for BVP.」便條以 note 登記，登記理由成立。
