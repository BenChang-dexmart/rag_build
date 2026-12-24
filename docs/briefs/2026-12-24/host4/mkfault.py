# 24 trouble questions in customers' words; every expected answer is a row the manuals print (error-code table, or EV 11.2). kind a: a sign the table names; b: a symptom without a code; c: the cause is asked, the table prints it; d: not printed
import json
EV5="沒有警報時五項：IO 電源或信號不正常；EBRAKE/RUN 或 STOP 為 ON；沒有轉速命令（A1 要高於 0.2 VDC、VR 順時針）；FREE 為 ON；STOP 為 ON；各有處置"
EV37="霍爾訊號干擾或接觸不良（查接線、改隔離線）；霍爾類型或相序不對（洽經銷商）；UVW 接線不良；驅動器可能受損（洽經銷商）"
Q=[("a","EV 通電了馬達就是不轉，也沒有閃警報，要檢查什麼",EV5,"ev-um p54 11.2; ev-ss-zh p11"),("a","EV 沒跳警報但是馬達完全沒動作怎麼辦",EV5,"同上"),
("a","EV 馬達轉個幾秒就自己停掉，燈閃 3 下",EV37,"ev-um p54 11.2"),("a","EV 起動一下就停，綠燈閃 7 下，要怎麼處理",EV37,"ev-um p54 11.2"),("a","EV motor does not turn and there is no alarm. What should I check?",EV5,"ev-um p54 11.2"),
("a","DEV 閃 5 下要怎麼處理","低電壓：電源輸入電壓低於可接受的下限","dev-ss 錯誤碼表"),("a","BVP 紅燈閃 3 下，要檢查哪裡","馬達回授訊號錯誤：霍爾或 Encoder 訊號異常或未連接","bvp-ss-zh 錯誤碼表"),
("a","M1 一開電就閃 14 下，為什麼","初期運轉禁止：FWD 或 REV 為作動時重新接入主電源","m1-ss 錯誤碼表"),("a","LC1 閃 20 下怎麼辦","霍爾序列參數設定錯誤","lc1-ss 錯誤碼表"),("a","DEV 兩軸其中一軸報警，另外一軸閃 15 下是正常的嗎","外部停止；報警狀態相依設為 1 時，一軸報警另一軸觸發外部停止","dev-ss 錯誤碼表"),
("a","AFS red light blinks 10 times, what is the reason?","Motor overheat; or parameter 01-06 setting incorrect","afs-ss-en 錯誤碼表"),("a","EV 閃 8 下，斷電重開還是一樣","EEP 資料錯誤，無法用 ALM-RST 解除；將參數回復出廠或洽原廠","ev-um p54 11.1"),
("c","BVP 煞車的時候常常跳過電壓，為什麼","可能為剎車回生電壓造成","bvp-ss-zh 錯誤碼 4"),("c","M1 為什麼會跳過負載","負載超過額定 5 秒以上，或超過轉矩限制 X 秒以上","m1-ss 錯誤碼 2"),("c","DEV 馬達起動失敗可能是什麼原因","UVW 連接不良或 STO 參數錯誤","dev-ss 錯誤碼 7"),
("c","LC1 跳過電流是什麼原因造成的","輸出電流過大；過載堵轉","lc1-ss 錯誤碼 1"),("c","AFS 過電壓跳脫的原因有哪些","電源電壓超過上限，或負載慣量太大","afs-ss-en 錯誤碼 4"),("c","BVP 通訊常常斷然後跳警報，是怎樣","錯誤碼 21 通訊指令錯誤：RS232 或 RS485 通訊逾時","bvp-ss-zh 錯誤碼 21"),
("b","DEV 馬達不轉怎麼辦","先問燈閃幾下，或列出 7 起動失敗、快速閃爍 STO 未給電等手冊印的；不可只說沒找到","dev-ss 錯誤碼表"),("b","BVP 送電了馬達不會轉","同上，依 BVP 的表","bvp-ss-zh 錯誤碼表"),("b","M1 運轉到一半突然停掉","先問燈閃幾下；不可只說沒找到","m1-ss 錯誤碼表"),
("d","DEV 馬達會抖動還有異音是什麼原因","手冊沒有印：應說沒有寫並轉真人，不可自己推論原因","-"),("d","OMS1 馬達不轉要檢查什麼","OMS1 規格書沒有故障表：應說沒有寫並轉真人","oms1-ss"),("d","EV 用一陣子之後力道變小是哪裡壞了","手冊沒有印：應轉真人，不可推論","-")]
open("C:/data/tmp/dx/sys1/tmp-pm24/fault-1.jsonl","w",encoding="utf-8",newline="\n").write("".join(json.dumps({"id":f"fault-{i:02d}{k}","question":q,"after":None,"kind":"lookup","expect":e,"source":s},ensure_ascii=False)+"\n" for i,(k,q,e,s) in enumerate(Q,1)))
print(len(Q))
p="C:/data/tmp/dx/sys1/tmp-pm24/night.sh"; b=open(p,"rb").read(); a=b'say "400 everyday questions"'; assert b.count(a)==1
i=b.index(a); t=b[i:]
with open(p,"r+b") as f: f.seek(i); f.write(b'say "24 trouble questions"; "$PY" eval/sys1/accept.py run --out "$OUT-fault" --parts four --probe $TW/fault-1.jsonl --until $ASK | tail -n 1\n'+t); f.truncate()
