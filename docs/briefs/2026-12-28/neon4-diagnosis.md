# neon-task4 診斷
【事實】neon4@91c54e6(clean)。
## 1. seq28追蹤
【事實】承seq26進deploy/app.py handle_t48(:595)：desk.py front(:311)/confirmed(:278)無「嗎」未中ASK_COMM(:259)(seq30「嗎?」4ms中,:330/app.py:717)；過door(:647)送worker(:736)。
【事實】deploy/worker.py run_request(:186)→turn.py _read(:661)：_put_in(:140)空、named(:194)三型號；given(:610)/shape(:596)送說明與對話，回DOES/same/holds(seq28)：DOES於desk.py:818加警語，same續過壓(:454出處)，holds併舊題；take(:409)/check(:340,350)過，READING(:47)重答63VDC。
【事實】flow.py control(:125,:134無reading)指不相關，:28無撤銷，ask(:168)於:211-212放行；ask只管hr(:178,223)、detail(:187,216)、路由(:191,213)與flow。
## 2. 推偏原句
> L3: Output one JSON object. Every field is a decision, made in this order; never leave one open because the last message does not mention it:
> L7:    - "says what is or will be done to the machine": the customer tells what they do, have done or are going to do with the machine, its parts, wiring, load or settings, also when it sounds settled, polite or harmless. The question then is what the manuals say about doing exactly that.
> L8:    - "corrects something", "answers the service", "tells what the machine does", "asks".
> L9: 2. "other": "same" when the last message continues what was being asked, or asks the same thing about another product or part; "new" when it asks about a different matter.
> L16: 4. "holds": what the customer has said about this machine or this job that is still true and that a manual could answer differently for: which version or variant it is, what is connected to it, how it is supplied, which mode, protocol or interface is used, how something is set, which of several axes, motors or connectors is meant. A list of {"said", "from"}: the customer's own words, copied, as short as possible, and the number of the message.
> L20: 5. "understood": false only when, with the whole chat, nobody could tell which one thing to look up.
> L21: 6. "question": one short, complete question for the last message. It names the products of 3 and those of 4 that matter for the answer, ...

【事實】L7納現在式/無害、L8未定asks；L9限new且L3/L20促same；L16納介面，L21併舊題壓L7。
## 3. (甲)(乙)與矛盾
【事實】(甲)應出asks+new+holds=[]中desk.py:797，遭L7/L16拉偏。(乙)合L7/L16，但L7後半與L9/L16+L21衝突。
【事實】全線無查矛盾：confirmed_facts.json僅desk.py:22,275讀，:278,330,797限問句；餘步不讀；mvp4.py:582無表且受claims_system_chat.txt:1,25與READING限。
## 4. 句型
【事實】199則(183對/5接錯/9他錯/2不明)，seq28型0次。
接錯5：3 DOES(要/先/已動作)【事實】部分同因(判same黏舊題)；2 asks(名詞/多型號)【事實】不同因【推測】歧義/誤套。
他錯9：2 answers(標籤/值)、2 corrects(取消/更正)、3 asks(英文/名詞×2)【事實】不同因【推測】漏字/撤回/錯配；2 DOES(欄位/狀態+動作)【事實】相關【推測】L7邊界/漏狀態。
## 5. 改法
方案一：turn_system.txt:7-9
```text
   - "says what is or will be done to the machine": the customer tells what they do, have done or are going to do with the machine, its parts, wiring, load or settings, also when it sounds settled, polite or harmless. The question then is what the manuals say about doing exactly that.
   - "corrects something", "answers the service", "tells what the machine does", "asks".
2. "other": "same" when the last message continues what was being asked, or asks the same thing about another product or part; "new" when it asks about a different matter.
```
換上：
```text
   - "says what is or will be done to the machine": the customer tells what they do, have done or are going to do with the machine, its parts, wiring, load or settings, also when it sounds settled, polite or harmless. The question then is what the manuals say about doing or using exactly that; do not turn it back into an unrelated earlier question unless the message is only supplying a condition for that earlier question.
   - "corrects something", "answers the service", "tells what the machine does", "asks".
2. "other": "same" when the last message continues what was being asked, supplies a condition or answer for it, or asks the same thing about another product or part; "new" when it asks about, checks, or introduces a different matter or action, even without a question mark.
```
【推測】語用泛化：真動作保DOES切new；延續(型號/名詞/條件)保same；確認切new中desk.py:797。風險：183則誤切失cited/state。
【事實】seq28型0次、183/199對且改prompt無助讀表。【推測】傷183則或DOES不建議改。
## 6. 怎麼量
【事實】turn_replay.py純CPU播舊said(L2,37,59)，不能量prompt/KINDS(given=False)、零測READING；限首輪(L57)、logged缺三欄(L53)。需live+chats或req-DAY、MVP=3、chunks。筆電僅驗test_turn.py。
## 7. 還有什麼沒驗
未上GPU量664則/DOES；無index未跑replay；patterns無原文。
