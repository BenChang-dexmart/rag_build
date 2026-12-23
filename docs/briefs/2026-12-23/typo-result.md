# 反問型號後的回覆（單 1b），2026-12-23

分支 sys-acc，起點 e40ec62。全部只在 Windows 筆電的 CPU 上驗證，回答用替身；**沒有在 GPU 主機跑過**。

## 四種判斷

`asked.read_reply` 把回覆切成記號（`_SIGNS` 一張表）：名稱、同意、否定、客套與語助詞、「只用來提出名稱的說法」（那、換成、改成、可能、會不會、是不是、有沒有可能、不然、maybe、how about、could it be、what if…）。不在表裡的字才算「內容」。

| 判斷 | 條件 | 結果 |
|---|---|---|
| a 選名稱 | 沒有內容；有沒有問號都一樣 | 名稱接回原問題；只有同意詞就用所提的名稱；否定而沒給名稱就拿掉錯字照問 |
| b 新問題 | 有內容，且有疑問詞、問號、「呢」、「想問／請問」，或點到一個項目（重量、鮑率…） | 原樣單獨問；句首有同意而沒寫型號時，補上所同意的型號 |
| c 其他內容 | 有內容但不是問題（24V 的、不用 STO、手冊、標籤上寫） | 選定名稱後，這些字接在原問題後面，不會默默丟掉 |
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
| test_mvp4、test_s1_gate、test_oneseries、test_answer1 | 167 過，與改前相同（連 demo/test_demo 能跑的 8 項共 175） |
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
- 跟選型號無關的話也會接在問題後面（「剛剛打太快了」「標籤上寫」「my mistake」），型號正確，檢索多幾個雜字；對答案的影響沒有在真模型上量過。
- 「right you are」會把「you are」接在問題後面，型號正確。
- 所有格「DVE's weight」不會反問（改前就這樣，本單沒動）。
- `_dropped` 對少見英文句型只求通順，沒有文法分析，例如「I have a DVE. What…」變成「I have it. What…」。

## 第二次審查後的修正

- **系統給的選項一定讀得懂**：回覆等於正在等的選項（全半形、大小寫、標點不計）就直接選定，「都不是」也一樣，不再解析。`read_reply` 的名稱固定包含當下的選項，所以「是 OMX」「那 OMX 呢？」也接得上。
- 選項與讀法共用一張表 `_offerable()`（型號名、系列名、完整代碼，共 61 個），`_whole_code` 與 `_models` 都從它取。
- 測試 `test_every_name_an_ask_back_can_offer_is_read_in_the_reply`：把 61 個名稱逐一打錯到系統反問，並檢查反問提供的名稱正好就是這張表；再用選項原文、小寫加引號、「是 X」「那 X 呢？」（英文 it's the X、How about X?）回答，中英文、第一次與第二次反問都一步接回原問題。
- 選了名稱以外的字改為接在原問題旁（規則 c）。因此 `test_the_question_is_kept_whatever_else_the_reply_says` 的期望值改了：18 種中文說法有 10 種、12 種英文說法有 4 種，後面多了客人說的字；型號與原問題不變。
- 「EV 也一樣嗎？」「EV 也有嗎？」「EV too?」「Is it the same for EV?」視為同一題換型號；「EV 跟 DEV 一樣嗎？」仍是新問題。
- 重跑（同上指令）：六個測試檔 162 過、4 略過；repro LOST 0、again 0（463 題）；dump 只有同樣 3 題；score 認錯 0、反例 0；test_mvp4 等四檔 167 過。審查者探針與 a34efef 相比，只有 OMX、「手冊」、「也有／也一樣」這幾句改變，另外選項以標準大小寫填入（dev → DEV）。demo/test_demo 與 deploy 測試在本機仍不能跑。
