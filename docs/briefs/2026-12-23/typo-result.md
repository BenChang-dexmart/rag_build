# 反問型號後的回覆（單 1b），2026-12-23

分支 sys-acc，起點 e40ec62。全部只在 Windows 筆電的 CPU 上驗證，回答用替身；**沒有在 GPU 主機跑過**。

## 四種判斷

`asked.read_reply` 把回覆切成記號（`_SIGNS` 一張表）：名稱、同意、否定、客套與語助詞、「只用來提出名稱的說法」（那、換成、改成、可能、會不會、是不是、有沒有可能、不然、maybe、how about、could it be、what if…）。不在表裡的字才算「內容」。

| 判斷 | 條件 | 結果 |
|---|---|---|
| a 選名稱 | 沒有內容；有沒有問號都一樣 | 名稱接回原問題；只有同意詞就用所提的名稱；否定而沒給名稱就拿掉錯字照問 |
| b 新問題 | 有內容，且有疑問詞、問號、「呢」、「想問／請問」，或點到一個項目（重量、鮑率…） | 原樣單獨問；句首有同意而沒寫型號時，補上所同意的型號 |
| c 條件 | 有內容但不是問題（24V 的、不用 STO、帶煞車） | 選定名稱後，條件接在原問題後面 |
| d 其他 | 看不準，或只提了一個我們和手冊都沒有的代號（OMS3 呢？） | 再問一次，第二次後不再問 |

- 同意：`asked.agrees` 與 a 用同一張表，`desk.accepts` 直接用它，所以「好喔」「好的，謝謝」「OK 謝謝」不再被當成道謝；沒有反問在等時照舊是道謝。它不載入檢索模組。
- 拿掉錯字（`_dropped`）：英文連同冠詞、介係詞一起拿掉；句子需要名詞時改成 it（Does it support CANopen?）。中文拿掉「在 … 上」「對於 … 來說」「用／把」。
- 全形英數與代碼中的全形連字號，先轉半形再判斷錯字（`asked.half`）。
- 刪除 `_COURTESY` 詞表，改由同一張記號表判斷。

## 驗收（工作樹根目錄，`PYTHONUTF8=1 DEXRAG_MVP=3`）

| 指令 | 結果 |
|---|---|
| `pytest test_typo.py test_letter_case.py test_asked.py test_desk.py test_phrasing.py test_flow.py` | 160 過、4 略過（本機沒有字典檔等）、0 失敗 |
| 新測試在改程式前先跑 | 74 項（含子項）失敗；之後又補了一些例句，補的那些沒有先在舊程式上跑 |
| 審查者探針 `run.py`（probes、p2、p3、p4） | 單子列出的各類全部改對；其他只有下面「行為改變」列的幾句不同 |
| `tmp-pm23/repro.py` | 463 題 kept 463，LOST 0、again 0；對調字沒有任何 FIX |
| `tmp-pm23/dump.py` | 1128 題，只有 G5f-173、330、359 |
| `tmp-pm23/score.py` | 認錯型號 0；40 題反例觸發 0 |
| test_mvp4、test_s1_gate、test_oneseries、test_answer1 | 175 過，與改前相同 |
| `demo/test_demo.py` | 15 項在本機開不起來（FileNotFoundError），改前也一樣，**等於沒驗** |
| `deploy/tests/test_desk_service.py`、`test_conversations.py` | 本機沒有 `fcntl`，**沒有跑**，要在 Linux 補跑（`desk.accepts` 有改） |

自己另外試了約 420 句單輪回覆與 50 組多輪對話（中英文，含拿掉錯字）。判錯的都改通則後重跑，剩下的列在最後一節。

## 改過的期望值（`test_typo.py`）

1. 「好的，謝謝」在有反問等待時：不接受 → 算同意（單子 PM 決定第 3 條）。
2. 「是不是 DEV」：再問一次 → 選 DEV。單子把「會不會」「is it」列為提出名稱的說法，「是不是」是同一種。「不是 DEV 嗎？」仍再問一次。

## 探針中其他的行為改變

- 「是不是 EV？」：再問一次 → EV 的原問題（同上）。
- 「BPV 有 CANopen 嗎／那 EtherCAT 呢」：再問一次 → 當新問題「那 EtherCAT 呢」單獨問，沒有帶型號。依據是「有剩內容且是項目 → 新問題」；以前會再問型號，選了之後回答的是 CANopen，EtherCAT 那題不見。
- 「對 但是我想問重量」：原本把重量接在額定電流後面 → 「DEV 對 但是我想問重量」。

## 還會判錯或不理想

- 「EV 是多少？」「那 OMS1 怎麼設？」：客人多半還在問原來的項目，但剩下的是疑問詞，照規則當新問題，原項目不見。
- 「那重量呢」這類沒寫型號、也沒先同意的新問題會單獨問，不帶所提的型號，之後要再問一次型號。
- 「Should I use EV?」「Can we use DEV?」「那有沒有 BVP 的？」當新問題，也可能只是在選型號。
- 「不是啦 DEV」「no maybe EV」「Isn't it the EV?」「就它」「yessir」「搞笑拼法（好der）」會多問一次，不會接錯。
- 「EV with STO」選 EV，但 STO 這個條件沒有接上。
- 「right you are」會把「you are」接在問題後面，型號正確。
- 所有格「DVE's weight」不會反問（改前就這樣，本單沒動）。
- `_dropped` 對少見英文句型只求通順，沒有文法分析，例如「I have a DVE. What…」變成「I have it. What…」。
