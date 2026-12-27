"""The service desk around the lookup engine (docs/briefs/2026-12-21/service-flow.md; operator 2026-12-21). Fixed rules
and fixed sentences, no model call; imports no engine module, so the web process runs it with the worker busy or down.

front(question): what the customer's turn is when it is no question for the manuals (greeting, thanks, a person wanted,
an accident, off topic, unreadable), else None: the engine answers. In doubt None.
layout(reply, question): the engine's reply in the four sections every reply has: 答案, 說明, 出處, 下一步. Claims, notices and
attached tables are carried over as they are; `reply` itself is never changed.
On with DEXRAG_DESK=1 in the t48 release (deploy/config.py)."""
from __future__ import annotations

import functools
import json
import re
import unicodedata
from pathlib import Path

import asked  # spellings and phrasings only: no engine module either
import reply_language

ROOT = Path(__file__).resolve().parent
REGISTRY = ROOT / "corpus_v3" / "product_registry.json"  # the t48 release's registry (retrieve.REGISTRY with DEXRAG_MVP=3)
CONFIRMED = ROOT / "confirmed_facts.json"  # what the company confirmed outside the manuals: sentence, by whom, when, products
# the engine's fixed non-answers (mvp4.CLARIFY, mvp4.ABSTAIN; test_desk.py compares them): replaced by the desk's own
CLARIFY = {"zh": "請問您使用的是哪一個產品型號（例如 BVP、DEV、EV、M1、OMS、PJI）？確認型號後我再查對應手冊。",
           "en": "Which product model are you using (for example BVP, DEV, EV, M1, OMS, PJI)? I will check its manual once I know."}
ABSTAIN = {"zh": "手冊裡沒有找到這個問題的答案，建議轉給工程部確認。",
           "en": "The manuals do not answer this question; please ask our engineering team to confirm."}
# the end of hr.intro (nothing sent yet, contact an engineer) is not shown: the desk's next step names the button
HANDED = {"zh": "這一題尚未轉交，請聯絡工程人員。", "en": " It has not been sent to anyone yet; please contact an engineer."}


def lang(text: str) -> str:
    """As mvp4.lang: the language of the reply."""
    return reply_language.ANSWER_IN.get() or asked_in(text)


def asked_in(text: str) -> str:
    """As mvp4.asked_in; a text without any letter is Chinese."""
    return asked.language(text)[0] or ("en" if re.search(r"[A-Za-z]", text) and not re.search(r"[一-鿿]", text) and not asked.codes_only(text) else "zh")


# --- the front door ---------------------------------------------------------------------------------------------------
def _bare(text: str) -> str:
    """Letters and digits only, lower case, no spaces, punctuation or emoji."""
    return "".join(c for c in unicodedata.normalize("NFKC", text).lower() if unicodedata.category(c)[0] in "LN")


FILL = r"(?:請問一下|請問|想請問|不好意思|打擾了|一下|你們|您們|大家|各位|客服|小幫手|機器人|[你您妳啊阿喔哦噢囉啦呀呢嗎吧了唷哈])"
GREET = (r"(?:(?:[你您妳尼泥]|大家|各位)好|哈[囉嘍摟羅]|嗨+|嘿+|安安|早安|午安|晚安|早上好|下午好|晚上好|早|有人在嗎|有人嗎|在不在|在嗎|"
         r"hi+|hello+|helo|hallo|hey+|there|goodmorning|goodafternoon|goodevening|anyonethere|anybodythere|測試(?:一下)?|test(?:ing)?)")
ABOUT = (r"(?:[你您妳]?(?:們|這裡|這邊|這個|系統)?(?:可以|能夠|能|會)?(?:幫我|幫忙|協助|回答|提供|查詢|查|做|問)*(?:什麼|甚麼|神麼|啥|哪些)"
         r"(?:問題|東西|事情|事|資料|服務|功能|忙)?|(?:可以|能)(?:問|查)(?:你|您)?(?:什麼|甚麼|啥|哪些)(?:問題|東西|資料)?|"
         r"[你您妳]是(?:誰|什麼|真人|機器人|ai|不是真人|不是機器人)|(?:這個)?(?:要)?(?:怎麼|如何)(?:用|使用|問|開始)|"
         r"有(?:什麼|哪些)(?:功能|服務)|服務項目|使用方法|使用說明|(?:請|做個|來個)*自我介紹|"
         r"whatcan(?:you|i)(?:do|ask|help(?:me)?with|askyou)(?:forme|here)?|howcanyouhelp(?:me)?|how(?:do|can)iusethis|whoareyou|"
         r"whatareyou|whatisthis|areyoua?(?:bot|robot|human|ai|realperson)|help(?:me)?)")
PRAISE = r"讚|[很超太真]棒|不錯|厲害|懂了|原來如此|great|awesome|excellent|nice|goodjob|welldone"
THANK = (rf"(?:{PRAISE}|謝謝|謝拉|謝啦|謝囉|謝了|感謝|感恩|多謝|3q|thx|tks|thankyou|thanks+|thank|thanx|辛苦|了解|瞭解|知道|好的|好喔|好|okay|ok|收到|"
         r"明白|沒(?:有)?(?:其他)?(?:問題|事)|沒有|沒了|解決|可以|掰掰|拜拜|再見|goodbye|bye|gotit|thatsall|nothingelse|"
         r"noproblem|不用了|先這樣|就這樣|算了|取消|不查了|不[問问]了|谢谢|nevermind)")
THANK_FILL = (r"(?:[你您妳的喔哦啊囉啦了唷我嗯那]|們|大家|各位|非常|很|太|真的|已經|幫忙|幫助|協助|回答|回覆|說明|"
              r"so|very|much|alot|foryourhelp|forthehelp|foryour(?:time|answer)|you|again|all|good|great|perfect|no)")
HELLO_RX = re.compile(rf"{FILL}*(?:(?:{GREET}{FILL}*)+(?:{ABOUT}{FILL}*)?|{ABOUT}{FILL}*)")
THANK_RX = re.compile(rf"{THANK_FILL}*(?:{THANK}{THANK_FILL}*)+")
# 沒有解決, 你答錯了: not a thank-you, and nothing to look up. 不對 and 錯了 alone stay with the engine: replies to 您是指 DEV 嗎
_NOT_DONE = r"沒有?[你您妳我們]*(?:得到)?(?:任何)?(?:幫忙|幫助|協助|回答|回覆|答覆|說明|解決|收到)"
COMPLAINT = re.compile(
    rf"(?:[你您妳我們的]|這樣?|題|個|還是|根本|完全|一直|都|也|很|真|好|太|是|有|並|答案|回答|系統|機器人|問題|好像|可能)*"
    rf"(?:{_NOT_DONE}|答錯|(?:答案|回答|答|講|說|你|您)(?:的|得|好像|根本|完全|都|是|有)*(?:不對|錯|不正確|有誤|不準)|亂[講說答回]|胡說(?:八道)?|答非所問|沒幫助|沒有用|笨|[很好]爛)"
    rf"(?:[你您妳我們的了啊喔吧耶啦呀嘛欸哦]|回覆|回答|答案|問題|到|吧|八道)*|"
    r"(?:sorry|no|but|so|well)*(?:(?:you|the|that|this|it|your)*(?:answer)?(?:is|are|s|re|was|were)?(?:all|still|completely|totally|just)?(?:wrong|incorrect|notcorrect|useless|nothelpful|unhelpful|nonsense|stupid)(?:answer)?|"
    r"(?:that|this|it|you)?(?:didnot|didnt|doesnot|doesnt)(?:really)?(?:help|answer|solve)(?:me|my|the|it|question|problem)*|notwhati(?:asked|meant))(?:atall)?")
NO_MODEL_KNOWN = re.compile(  # asked for the model, the customer has none to give
    r"(?:可是|但是?|抱歉|不好意思|我們?|目前|現在|也|還|就|真的)*(?:不知道|不確定|不清楚|不曉得|不太確定|忘了|忘記|找不到|看不到|沒有)(?:我們?|是|的|這[台個款]|產品|馬達|驅動器|哪一?[個款種台]|什麼|正確|確切)*(?:型號|哪一?[款種台]|哪個型號)(?:是|的|什麼|哪一?[個款種台]|多少|在|哪裡?|怎麼看|啊|耶|了|欸|呢)*|"
    r"(?:請問|這[台個款]|產品|馬達|驅動器|我|的|要)*型號(?:要|可以|是|會|應該|通常)*(?:去|在|從|寫在|印在|標在)*(?:哪裡?|哪邊|怎麼|如何)(?:可以|才能)?(?:看|找|查|知道|確認|得知|看到|找到|查到)?(?:得?到)?(?:啊|呢|嗎)*|"
    r"(?:sorry|but)*(?:i(?:am|m)?)?(?:donot|dont|not)(?:know|sure|remember|have)(?:about|of|what|which)*(?:the|my|our)*(?:exact)?(?:model|partnumber)(?:number|name|code|itis|is|ihave|do|wehave)*|"
    r"where(?:can|do|is|s)(?:i|we)?(?:find|see|check)?(?:the|my)?(?:model|partnumber)(?:number|name|code)?")
# asked about the assistant itself: what it covers, what it is, what it keeps
ASSISTANT = re.compile(
    r"(?:請問|想問|[你您妳我]們?|dexmart|這裡|這邊|這個?|系統|目前|現在|總共|都|公司)*(?:有|支援|可以|能|會|可|查得?到?|查詢|提供|包含|收錄|涵蓋|問|回答|知道)+(?:了|的|到)?(?:哪些|哪幾[種個]|什麼|多少[種個]?)(?:產品|型號|系列|手冊|機種|機型|的|資料)+(?:可以查|可查|可以問)?[呢啊嗎]*|"
    r"(?:哪些|什麼)(?:產品|型號|系列|手冊|機種|機型)(?:是)?(?:可以|能|可|有)(?:查詢?|問|支援)(?:得?到)?[呢啊嗎]*|"
    r"(?:請問|所以)?[你您妳](?:們)?(?:背後)?(?:是不是|不是|是|用的?是?|使用)+(?:哪一?[個種家]|什麼|用)*(?:chatgpt|gpt\d*o?|openai|gemini|claude|copilot|deepseek|llama|qwen|人工智慧|ai|語言|大型|模型|做|的)+(?:版本)?[呢啊嗎吧]*|"
    r"(?:請問|[你您妳]們?|我們?|的|這些|系統|這裡)*(?:資料|(?:對話|聊天|提問)的?(?:紀錄|記錄|內容)?|個資|隱私)(?:的|會|不會|會不會|是否|被|有沒有|有|要|可以|能)*(?:保存|儲存|記錄|紀錄|存|保留|留|外洩|上傳|刪除|保密|安全)+(?:下來|著|起來)?(?:到|在)?(?:多久|多長時間|幾天|哪裡?)?[呢啊嗎]*|"
    r"(?:請問|[你您妳]們?|的|產品)*(?:手冊|說明書)(?:的)?(?:pdf|檔案?)?(?:可以|能|能不能|可不可以|有沒有|要|在|從|怎麼|哪裡?)*(?:下載|給我|提供)[呢啊嗎]*|"
    r"(?:what|which)(?:products?|models?|manuals?|series)(?:do|does|can|are)(?:you|i|we|it|this|there)?(?:support|cover|have|lookup|askabout|know|searchin|search|check|available|supported)*(?:about|up|in)?|"
    r"(?:so)?(?:areyou|isthis|areyouusing|doyouuse)(?:a|an|based|on|powered|by|using)*(?:chatgpt|gpt\d*o?|openai|gemini|claude|copilot|deepseek|llama|qwen|llm|chatbot|languagemodel)|"
    r"(?:whatmodel|whichmodel|whichai|whatai)(?:areyou|doyouuse|areyouusing)|"
    r"(?:do|will|are|how|long|is|does)+(?:you|it|my|the)*(?:data|question|questions|chat|conversation|conversations)?(?:be|is|are)?(?:keep|store|save|saved|stored|recorded|record|kept|private|safe)(?:my|the|our)*(?:data|questions?|chats?|conversations?)?(?:for)?|"
    r"(?:can|may|where|how)+(?:can|do)?i(?:download|get)(?:the|your|a|product)*manuals?(?:pdf|here)?")

# Small talk, off topic and a person or sales wanted hold only when the whole turn is made of the words below: one word that
# is not here (a model, a number, a unit, 防水, 剛性, panel) and the turn goes to the engine.
WORDS = re.compile(
    r"可以|什麼|甚麼|怎麼樣?|怎樣|如何|多少|為什麼|請問|不好意思|麻煩|幫忙|你好|您好|哈囉|謝謝|謝拉|直接|現在|馬上|立刻|立即|盡快|趕快|已經|很多次?|幾次|"
    r"次|電話|聯絡|聯繫|處理|協助|服務|貴公司|公司|你們|我們|他們|人員|人|機器|今天|明天|昨天|後天|今晚|明年|週末|最近|附近|推薦|哪裡|哪邊|出來|"
    r"台積電|台北|台灣|漲|跌|開|首|則|篇|部|場|贏|輸|冷|熱|適合|比較|知道|告訴|覺得|喜歡|一下|"
    r"(?<![a-z])(?:hi|hello|hey|there|please|pls|thanks?|you|your|i'd|i'll|i'm|i|me|my|we|us|a|an|the|to|with|of|for|in|on|at|is|are|"
    r"do|does|can|could|would|will|like|want|need|let|get|have|some|any|real|live|actual|what's|what|who|how|which|when|where|about|and|or|"
    r"it|this|that|right|now|today|tomorrow|tonight|good|best|nearby|tell|write|sing|say|speak|talk|chat|call|connect|transfer|put|through|"
    r"someone|somebody|person|team|department|again|just|directly|not|no|bot|robot|machine|recommend|know)(?![a-z])|"
    r"[你您妳我他她它嗎吧啊阿喔哦噢呀呢了啦囉唷哈的地得是有在要想請幫可能會給到來去跟和與找轉接叫派讓把個位名這那哪一兩再又也都很太真好先就還沒不別聽講說談聊問話寫看做唱買約]", re.I)
HUMAN_NOT = re.compile(r"(?:不用|不要|不需要|不必|別|無需|免|不想).{0,4}(?:轉|找|接)|(?:don'?t|do not|no need).{0,20}(?:human|person|agent|transfer|engineer)", re.I)
_WHO = r"(?:專人|真人|活人|工程師|工程人員|業務(?:人員|窗口|部)?|客服(?:人員)?|服務人員|技術人員|技術支援|負責人|窗口|專員|經理)"
_WITH_US = r"(?:[你您妳]們?|貴公司)(?:談|洽談)?合作"  # not 機器人可以跟人合作嗎
HUMAN = re.compile(rf"{_WHO}|轉人工|人工(?:客服|服務)?|(?:跟|找|和)人(?:講|說|談|問|聊|處理|來|幫)|不要機器人|不想跟機器人|投訴|拜訪|回電(?![壓流阻容感源])|{_WITH_US}|"
                   r"\b(?:human|agent|operator|engineer|representative|rep|sales(?: ?(?:rep|team|person|people))?|support|staff|customer (?:service|support))s?\b|"
                   r"\b(?:real|live|actual) person\b|\b(?:talk|speak) to (?:a |some)?(?:person|one|body)\b", re.I)
SALES = re.compile(rf"業務|\bsales|{_WITH_US}", re.I)

# An accident: the words, unless denied right before, or part of a name (爆炸圖, 火災警報, 漏電斷路器).
_AS_NAME = (r"(?!\s*(?:圖|性|警報|警告|警示|標示|標誌|符號|標籤|防護|保護|風險|危險|等級|測試|試驗|感測|傳感|偵測|探測|檢測|斷路|開關|流|電流|距離|規格|"
            r"[- ]?(?:test|detector|sensor|alarm|hazard|warning|risk|label|symbol|sign|rating|protection|procedure|retardan|resist|proof)))")
# People and parts of the body. 手 and 人 are also in 機械手, 機器人, 手動, 手冊, 手煞車, 人機介面, 人工: those are no one.
_HAND = (r"(?:(?<!機器人)(?<!機器人的)(?<!機械人)(?<!機械人的)(?<!靈巧)(?<!夾爪)(?<!夾爪的)(?<!機械)(?<!機器)(?<!仿生)(?<![扳把助選握搖新對二接動推])手(?![動冊臂煞剎柄輪持控把感機勢寫上邊工套法])(?:指頭?|[掌腕肘背])?|"
         r"手套|(?<![接針引\d])腳(?![位本座架踏])趾?|(?<!機器)(?<!機械)[我你他她人事傅員工孩]的?(?:手臂|脖子|膝蓋|頭(?![端尾]))|頭髮|頭部|胸口|鼻子|耳朵|胳膊|衣服|袖子|眼睛|臉|身體|大腿|小腿|肩膀)")
_PEOPLE = (r"(?:同事|同仁|師傅|作業員|操作員|技術員|維修員|工程師|員工|工人|小孩|小朋友|孩子|路人|朋友|客人|客戶(?![的端那現])|老師|學生|老闆|(?:同學|學弟|學妹|主管|訪客|患者|病人|工友|移工|使用者|操作者)(?=\s*被(?!切到))|(?<![器械無])人(?![機工形型孔因為偶力]|員(?:防護|保護|安全|偵測|感測))|"
           r"[我你他她]們?(?=\W|$|了|被|受|送|怎|要|該|現|流|好|痛))")
_ONTO = r"(?:了|到|[我你他她]們?的?|自己的?|別人的|有|一?[個位名隻]|現場的?|旁邊的?|隔壁的?|操作的?|同事的?|師傅的?|作業員的?|員工的?|客戶的?|工人的?|人的|左|右|兩隻|\s)*"
_JUST = r"(?:們|的|剛|才|不小心|突然|差一?點|整個|整隻|昨天|今天|都|也|又|就|已經|好像|可能|快|要|會|左|右|\s)*"
_STRUCK = r"(?:[撞砸壓捲絞夾打割燙刺軋拖甩切削擊電][到傷住進入斷倒中死飛爛在]|[撞砸壓捲絞夾打割燙刺軋拖甩切電](?=\W|$|了))"
PERSONAL = (rf"(?:[撞砸壓捲絞夾打割燙刺軋甩切削擊傷](?:[到傷住進入斷倒中死]|著)|(?<![通送斷上充放供停來發導蓄觸接])電到){_ONTO}(?:{_HAND}|{_PEOPLE})|"
            rf"(?:{_PEOPLE}|{_HAND})(?:{_JUST}{_HAND})?{_JUST}被[^，,。;；!！?？]{{0,8}}{_STRUCK}|"
            rf"(?:{_PEOPLE}|{_HAND})(?:{_JUST}{_HAND})?{_JUST}(?:[捲絞拉掉][進入]|被困|受困)|手指頭?(?:被|都|快)?斷|{_PEOPLE}{_JUST}夾[到傷住](?=\W|$|[了在])|"
            rf"{_HAND}{_JUST}(?:夾傷|[壓撞砸割燙夾絞][到傷住斷](?=\W|$|[了在受流怎拿出抽不很好會該])|[夾壓卡]在|卡[住到進](?=\W|$|[了關馬齒機裡夾皮輪驅縫抽拔不]))|"
            r"[撞砸夾捲軋電傷]死?人(?![員機工形型偶力])|[手腳][都會有點就一直發好]{0,4}麻(?!煩)|"
            r"(?:hits?|hitting|struck|crush\w*|pinch\w*|trapp\w+|injur\w+|hurts?|knock\w*(?: down| over)?|burn(?:ed|t|s)|cuts?|shock(?:ed|s)|electrocut\w+|smash\w*|squash\w*|caught|pulled in|(?:fell|dropped|landed|rolled) on)\s+"
            r"(?:(?:someone|somebody|people|a person|me|him|us|(?:(?:a|an|the|my|our|his|one of (?:our|the))\s+)?(?:worker|operator|colleague|co-?worker|technician|employee|engineer|child|kid|man|woman|guy)s?)\b(?!\s+(?:with|up|panel|interface|input|mode))|"
            r"(?:my|his|her|their|your|someone'?s|somebody'?s|(?:(?:the|a|an|our|my)\s+)?(?:worker|operator|colleague|co-?worker|technician|employee|person)'?s)\s+(?:left |right )?(?:hand(?!le|wheel|shake)|finger|thumb|arm|leg|foot|feet|hair|sleeve|head|face|eye|wrist|toe|skin)s?\b)|"
            r"\b(?:my|his|her|their|someone'?s|somebody'?s|(?:(?:the|a|an|our|my)\s+)?(?:worker|operator|colleague|co-?worker|technician|employee|person)'?s)\s+(?:left |right )?(?:hand|finger|thumb|leg|foot|hair|sleeve|glove|clothes|wrist|(?<!my )arm)s?\s+"
            r"(?:is |are |was |were |got |gets? |has been |have been |just |still )*(?:stuck|caught|trapped|crushed|pinched|pulled|cut|burn(?:ed|t)|injured|hurt|bleeding|numb)\b|"
            r"\b(?:someone|somebody|he|she|i|(?:a|an|the|my|our)\s+(?:worker|operator|colleague|co-?worker|technician|employee|engineer|child|kid|man|woman|person))\s+(?:is |was |got |has been |just |almost |nearly |been )+"
            r"(?:hit by|struck|crushed|trapped|pinched|knocked (?:down|over)|injured|hurt|electrocuted|shocked|burn(?:ed|t)|pulled into|caught in)\b|\bambulance\b|\bunconscious\b")
# 壓傷, 割傷 ... with no one named is a person, unless the word before is a thing (工件被壓傷); a thing that did it, or that was
# being handled (被外殼燙傷, 拆外殼割傷), is again a person. So is who was caught or hit when the turn opens with 被.
_HURT = (r"(?:(?<![線軸纜殼材])(?<![件線軸纜殼材]被)(?<!外皮)(?<!外皮被)(?<!表面)(?<!表面被)|"
         r"(?:[被拆換搬拿裝修剪拉摸碰]|(?<!連)接)[^，,。;；!！?？沒無未不免防]{1,8})")
_ON_FIRE = r"(?:電容|馬達|電機|驅動器|控制器|電池|機器|機台|電源(?:供應器)?|電路板|板子|電阻|保險絲)"
HAZARD = re.compile(r"(?:(?:冒[出著了起]*(?:很多|大量|一[陣股點直])?[白黑濃灰青]?|有)(?:[煙烟菸]霧|[煙烟菸](?!霧))|[煙烟]霧?冒|燒焦(?:的?味)?|焦味|燒起來|[起著着失冒走]火|火災|冒?火花|爆炸|炸[開掉了]|爆[開掉]|"
                    rf"{_ON_FIRE}(?:突然|剛剛|就|整個|都|也|已經|內部)*爆(?![震發])|"
                    r"(?<!接)[觸触][電电](?![阻壓位氣容感機路極源])|漏電|被電(?:[到了擊]|(?=\W|$))|摸.{0,8}(?:會|有點|感覺).{0,3}麻|"
                    rf"(?<![線軸纜皮面])受[傷伤]|{_HURT}[壓割燙夾灼]傷(?![線電]|外皮)|"
                    rf"(?:(?<!機械)(?<!機器)(?<!機器人)手臂{_JUST}被[^，,。;；!！?？]{{0,8}}夾|\A[^\w\s]*{_JUST}被[^，,。;；!！?？]{{0,8}}[撞夾砸捲])[到住倒進入]|"
                    r"有人(?:被?壓在|倒地|倒下)|[昏暈]過去|骨折|流了?(?:很多|好多)?血|送醫|急診|昏倒|暈倒|昏迷|救護車)" + _AS_NAME +
                    r"|(?:\bsmok(?:e|es|ing|eing)\b|\bon fire\b|\bfire\b(?=\W*$)|\bcaught fire\b|\bcatching fire\b|\bflames?\b|\bburn(?:ing|t) smell|"
                    r"\bsmells? (?:like )?(?:it'?s )?burn\w*|\bspark(?:s|ing)\b|\bexplod(?:es?|ed|ing)\b|\bexplosion\b|\belectric(?:al)? shock|\belectrocuted\b|"
                    r"\b(?:got|was|were|is|been) (?:shocked|injured|hurt)\b|\bbleeding\b)" + _AS_NAME + "|" + PERSONAL, re.I)
# It moves and does not stop: it may be happening now, or be a question for the manuals. Always answered, the warning first.
RUNAWAY = re.compile(r"(?:暴衝|暴走|飛車|失控|不受控(?!制器)|停不(?:下來|住|了)|(?:無法|(?<!能)不能|沒辦法|(?<!會)不會|(?<!有)沒有?)停(?:(?:止|下來?)(?!時間|模式|方式|輸出|通訊|傳送|發送)|(?=\W|$|[了嗎]))|"
                     r"(?:急停|緊急停止|緊急停機|e-?stop)[^，,。;；]{0,8}(?:(?:沒|無|不|失)[^，,。;；]{0,3}(?:反應|用|效|作用|動作|靈|起作用|停)|壞)|"
                     r"(?:急停|斷了?電)[^，,。;；]{0,6}(?<!久)(?:(?:還|仍|還是)在[轉動]|繼續(?:轉|動(?!作)))|突然(?:自己)?(?:動(?![作力不彈態也])|狂轉))" + _AS_NAME +
                     r"|(?:\brun(?:s|ning)?[- ]?away\b|\bran away\b|\bout of control\b|\bstill (?:moving|spinning)\b|\bunable to stop\b|"
                     r"\b(?:won'?t|will not|does(?:n'?t| not)|did(?:n'?t| not)|can(?:'?t|not| not)|never) (?:be )?stop(?:s|ped)?\b(?!\s+(?:blink|flash|beep|show|count|send|at|in)))" + _AS_NAME +
                     r"|\b(?:e-?stop|emergency stop)\b[^.?!,]{0,30}?\b(?:not? (?:work\w*|effect|respon\w+|react\w*|stop\w*)|doesn'?t|didn'?t|isn'?t work\w*|does nothing|did nothing|fail\w*|broken|has no effect)", re.I)
_TRAD = str.maketrans("触电伤压夹烟烧头脚发员师卷轧机绞缠砸烫断坏着吗几么为撞马达驱动边进开关测险级规阻气应会对话无没来个们过谁哪时医晕救护车这让冲飞紧学访盖还转继续处办",
                      "觸電傷壓夾煙燒頭腳發員師捲軋機絞纏砸燙斷壞著嗎幾麼為撞馬達驅動邊進開關測險級規阻氣應會對話無沒來個們過誰哪時醫暈救護車這讓衝飛緊學訪蓋還轉繼續處辦")
DENIED = re.compile(r"(?:沒有?(?:再|任何|看到|聞到|人)?|未|無|(?<!是)不是|(?<!會)不會再?|並非|(?:\bno|\bnot|\bwithout|\bnever|n't)(?: any| a)?)\s*$", re.I)
AVOID = re.compile(r"避免|防止|預防|以免|防$|\bavoid|\bprevent", re.I)
ASKS = re.compile(r"[?？嗎]|什麼|甚麼|啥|哪|多少|幾|怎麼(?!辦)|如何|為何|是否|會不會|能不能|可不可以|要不要|"
                  r"\b(?:what|which|how|where|when|why|does|do|is there|are there|can|could|should|will)\b", re.I)
SPOKEN_OF = re.compile(r"手冊|說明書|代表|什麼意思|注意事項|規範|\bmanual|\bmean|\brisk", re.I)
# "what does the drive do when it smokes": asked of the manual; what a person is to do then (冒煙時怎麼處理) is not
WHEN = re.compile(r"\s*(?:的時候|時)(?!.{0,8}(?:怎麼|如何|怎樣).{0,4}(?:辦|做|處理|關|停))")
CLAUSE = re.compile(r"[,。.;!?\n]|\((?:上一題|previous question):")  # after NFKC; the bracket is asked.follow_up's
IF = re.compile(r"如果|若|假如|萬一|\bif\b|\bin case", re.I)
NOW = re.compile(r"正在|一直|剛剛|剛才|現在|突然|已經|有人|同事|師傅|員工|作業員|救命|趕快|快點|怎麼辦|"
                 r"我的?(?:手指?|腳)(?:剛剛?|不小心)?[被夾卡]|\bmy (?:left |right )?(?:hand|finger|arm|leg|foot|hair)s? (?:is|are|was|got|has)\b|"
                 r"\b(?:just|now|someone|somebody|colleague|urgent|emergency|got)\b|\bwhat (?:should|do|can|must) (?:i|we) do\b", re.I)

OFF = re.compile(r"天[氣汽]|氣象|氣溫|下雨天?|颱風|股[票價市]|大?樂透|彩[券票]|威力彩|星座|運勢|算命|笑話|故事|歌詞|歌|電影|影集|追劇|韓劇|"
                 r"餐廳|美食|食譜|好吃|[早午晚]餐|宵夜|減肥|感冒|頭痛|失眠|[男女]朋友|結婚|失戀|總統|選舉|政治|足球|棒球|籃球|球賽|世界盃|旅遊|機票|"
                 r"飯店|訂房|匯率|比特幣|數學作業|作業|作文|情書|詩|翻譯|寵物|"
                 r"\b(?:weather|forecast|jokes?|stock (?:price|market)|recipes?|restaurants?|lunch|dinner|breakfast|movies?|songs?|lyrics|poems?|"
                 r"lottery|horoscope|football|soccer|baseball|basketball|president|election|bitcoin|crypto|exchange rate|hotels?|flights?|"
                 r"girlfriend|boyfriend|homework|(?:bedtime )?story)\b", re.I)
TRANSLATE = re.compile(r"翻譯|\btranslat(?:e|ion)\b", re.I)
ROWS = tuple(r + r[::-1] for r in ("qwertyuiop", "asdfghjkl", "zxcvbnm"))


def only(core: re.Pattern, text: str) -> bool:
    """The turn has one of core's words and nothing else but WORDS."""
    return bool(core.search(text)) and not _bare(WORDS.sub(" ", core.sub(" ", text)))


# 他的手還夾在裡面 is judged as 他的手夾在裡面. Not a part of another word: 還原, 歸還, 正常, 正轉, 修正, 一直線.
ADVERB = re.compile(r"(?<![歸償退交奉返])還(?:是|(?![原給款錢回清]))|仍然?|正在|現在|一直(?![線流徑])|"
                    r"(?<![修校改更矯補真反公端方])正(?![常轉極反確式面向弦負本中上下左右前後方規比值數好緣相時電])")


def danger(text: str) -> str | None:
    """"now": an accident is reported. "unsure": a question with a hazard word that may be one (the manuals answer, the
    warning goes first). None: no hazard, or a question about what the manual says of it. The stronger verdict of the
    sentence as written and without its ADVERBs."""
    return max(_danger(text), _danger(ADVERB.sub("", unicodedata.normalize("NFKC", text).translate(_TRAD))), key=(None, "unsure", "now").index)


def _danger(text: str) -> str | None:
    t = unicodedata.normalize("NFKC", text).translate(_TRAD)
    if re.fullmatch(r"\W*(?:help\W*!{2,}|救命啊?|救我|快來人|sos)\W*", t, re.I):
        return "now"
    found, asks = set(), bool(ASKS.search(t))
    now, conditional = NOW.search(t), IF.search(t)
    for m in (*HAZARD.finditer(t), *RUNAWAY.finditer(t)):
        before, after = t[max(0, m.start() - 40):m.start()], t[m.end():m.end() + 40]
        rest = CLAUSE.split(after)[0]
        if DENIED.search(before) or AVOID.search(before[-10:]) or not after.startswith("了") and AVOID.search(rest[:10]):
            continue
        spoken = SPOKEN_OF.search(CLAUSE.split(before)[-1] + m[0] + rest)  # 手冊, 代表 of another clause are not about this
        if m.re is RUNAWAY:
            if not (WHEN.match(after) or spoken):
                found.add("unsure")
        elif not asks or now:
            found.add("now")
        elif conditional:
            found.add("unsure")
        elif after.startswith("了"):
            found.add("now")
        elif not (WHEN.match(after) or spoken):
            found.add("unsure")
    return "now" if "now" in found else "unsure" if found else None


DOES = "says what is or will be done to the machine"  # of turn.KINDS


def warned(question: str, trace) -> bool:
    """Whether the safety sentence goes first: the question may report an accident (one that does was looked up because the customer
    said that it is none, NO_ACCIDENT), or, where the model wrote it (turn.read), any of the customer's own words it was made of
    does. Or the model took it for one (door.py) and the customer said that it is none. `trace`: the reply's, as the record keeps it."""
    trace = trace if isinstance(trace, dict) else {}
    return bool((trace.get("door") or {}).get("after_all")) or any(danger(x) for x in (question, *((trace.get("turn") or {}).get("heard") or ())))


def unreadable(text: str) -> bool:
    """No letter or digit at all, broken encoding, or keys struck at random."""
    t = text
    letters = [c for c in t if unicodedata.category(c)[0] in "LN"]
    if not letters or "\ufffd" in t and t.count("\ufffd") * 2 >= len(letters):
        return True
    if sum("\u0080" <= c <= "\u00ff" for c in letters) * 2 >= len(letters) or all("\u3105" <= c <= "\u312f" for c in letters):
        return True
    words = re.findall(r"[a-z]+", t.lower())
    if "".join(words) != "".join(letters).lower():
        return False
    return all(len(w) >= 4 and (any(w in r for r in ROWS) or bool(re.fullmatch(r"(.{1,4}?)\1{1,}", w)) and len(w) >= 5) for w in words)


# The one confirmed fact (CONFIRMED): what C and E in an OMS2 model code mean. Only for a question that names OMS2C/OMS2E, or
# the OMS2's code letter, and asks which communication it is; no other series. Which protocol (CANopen, CiA 402, MIT) is for
# the manuals: asked that way the fact is a note at most.
OMS2_CE = r"(?<![a-z0-9])oms[\s-]?2-?[ce](?![a-z])(?:-[a-z0-9]+)*"
_LETTER = r"(?<![a-z0-9])(?<!\d\s)[ce](?![a-z0-9])"
CODE_WORD = re.compile(r"型號|代碼|代號|尾碼|字尾|\b(?:model|part|product|order(?:ing)?) (?:code|number|name)|\bsuffix", re.I)
_BUS = r"(?:can[\s-]*(?:bus)?|ethercat)(?![a-z])"
_NOUN = (r"(?:通[訊信](?:方式|協定|協議|介面|界面|種類|類型)?|協定|協議|介面|界面|匯流排|總線)"
         r"(?!的|線|參數|速|鮑|位址|地址|站|中斷|異常|逾時|錯誤|警報|埠|週期|格式|設定|端子|接|腳|距離|版本|電|板|延遲|物件)")
_KIND = r"(?:哪一?[種個類]?|什麼|甚麼|啥|何種)"
_EN_NOUN = (r"(?:communications?|comms?|fieldbus|bus|protocol|interface|network)(?:\s+(?:protocol|interface|type|bus))?(?![a-z])"
            r"(?!\s+(?:speed|rate|baud|parameter|error|fault|alarm|cable|connector|pin|address|version|voltage|cycle|timeout|setting|port))")
ASK_COMM = re.compile(rf"{_KIND}\s*{_NOUN}|{_NOUN}\s*(?:是|用|為|走|屬於)*\s*{_KIND}(?=\s*(?:$|[，。,.;；?？呢啊呀]))|"
                      rf"{_BUS}\s*(?:還是|或是|或|or|/)\s*{_BUS}|(?:是|走|用|接|支援|屬於)\s*{_BUS}\s*(?:版本?|機種|通[訊信])?的?\s*嗎|"
                      rf"(?:which|what)(?:\s+(?:kind|type))?(?:\s+of)?\s+{_EN_NOUN}|(?:uses?|supports?)\s+{_BUS}\s*(?=\?|$)", re.I)
ASK_CODE = re.compile(rf"{_LETTER}\s*(?:這個)?(?:代碼|代號|尾碼|字尾|字母|碼)?\s*(?:和|跟|與|、|and|/)?\s*(?:{_LETTER})?\s*(?:這個|各|分別|是|的)*\s*"
                      r"(?:代表|意思|指|是)\s*(?:的是|的)?\s*(?:什麼|甚麼|啥|哪)(?:意思)?|"
                      rf"(?:what|which).{{0,30}}{_LETTER}(?:\s+and\s+{_LETTER})?.{{0,30}}(?:mean|stand for)|"
                      rf"meaning of.{{0,20}}{_LETTER}", re.I)
ASK_DIFF = re.compile(r"差(?:在(?:哪裡?|什麼(?:地方)?)|別|異)(?:是什麼|在哪裡?)?|(?:有)?(?:什麼|哪裡|哪些|何)(?:地方)?不(?:同|一樣)|區別|\bdifferen(?:ce|t)s?\b|\bdiffer\b|\bvs\b", re.I)
_REST = re.compile(r"我們?|買|手上|想|知道|要|了|between|how|from|\bmy\b|\bi\b|bought|oms[\s-]*2|型號|代碼|代號|字母|機種|系列|關節|模組|請問|想問|你好|您好|哈囉|謝謝|後面|尾碼|字尾|裡面?|中|到底|還是|或|"
                   r"可以|各自?|分別|都|這[台個款]|[的是用走呢嗎啊呀和跟與採支援有嘛一下]|"
                   r"\b(?:hi|hello|please|the|a|an|is|are|does|do|of|in|for|on|and|or|it|use|uses|used|with|model|code|letter|suffix|version|series|"
                   r"have|has|joint|thanks|what|which)\b|" + _LETTER, re.I)


@functools.cache
def _facts() -> dict[str, dict]:
    return {f["id"]: f for f in json.loads(CONFIRMED.read_text("utf-8"))["facts"]}


def confirmed(question: str) -> tuple[dict, bool, bool] | None:
    """(the company-confirmed fact the question asks for, whether it asks nothing else, whether the manuals are asked first),
    or None."""
    t = unicodedata.normalize("NFKC", question).strip()
    named = {m[0].lower().replace("-", "").replace(" ", "")[4] for m in re.finditer(OMS2_CE, t, re.I)}
    differ = len(named) > 1 and bool(ASK_DIFF.search(t))
    if not (differ or named and ASK_COMM.search(t) or re.search(r"(?<![a-z0-9])oms[\s-]*2(?![0-9])", t, re.I) and
            CODE_WORD.search(t) and re.search(_LETTER, t, re.I) and (ASK_CODE.search(t) or ASK_COMM.search(t))):
        return None
    if not named and re.search(r"警報|報警|故障|異常|螢幕|顯示|面板|燈|\b(?:alarm|error|fault|display|screen|panel|led)\b", t, re.I):
        return None  # a letter the drive shows, not the one in its model code
    rest = t
    for rx in (ASK_DIFF, ASK_COMM, ASK_CODE, re.compile(OMS2_CE, re.I), _REST):
        rest = rx.sub(" ", rest)
    if differ and _bare(rest) and not ASK_COMM.search(t):
        return None  # how the two differ in something else
    return _facts()["oms2-code-comm"], not _bare(rest), differ or bool(re.search(r"協[定議]|protocol", t, re.I))


def _fact_answer(fact: dict, question: str, lg: str) -> str:
    """The fact, after the bus of the one model the question names."""
    named = {m[0].upper().replace("-", "").replace(" ", "")[4] for m in re.finditer(OMS2_CE, unicodedata.normalize("NFKC", question), re.I)}
    if len(named) != 1:
        return fact[lg]
    code = named.pop()
    bus, other = fact["codes"][code][lg], next(v[lg] for k, v in fact["codes"].items() if k != code)
    return (f"OMS2{code} 是 {bus}，不是 {other}。" if lg == "zh" else f"The OMS2{code} is {bus}, not {other}. ") + fact[lg]


def _confirmed_source(fact: dict, n: int, lg: str) -> dict:
    return {"n": n, "title": f"公司確認（{fact['date']}）" if lg == "zh" else f"Confirmed by the company ({fact['date']})", "page": ""}


def front(question: str) -> str | None:
    """danger | hello | complaint | thanks | nomodel | about | human | sales | translate | offtopic | confirmed | unclear, or None: the turn goes to the engine."""
    t = unicodedata.normalize("NFKC", question).strip()
    if danger(t) == "now":
        return "danger"
    bare = _bare(t)
    if bare and len(bare) <= 40:
        if HELLO_RX.fullmatch(bare):
            return "hello"
        if COMPLAINT.fullmatch(bare) and (not THANK_RX.fullmatch(bare) or re.search(_NOT_DONE, t)):  # 沒有，解決了: thanks
            return "complaint"
        if THANK_RX.fullmatch(bare):
            return "thanks"
        if NO_MODEL_KNOWN.fullmatch(bare):
            return "nomodel"
        if ASSISTANT.fullmatch(bare):
            return "about"
    if not HUMAN_NOT.search(t) and only(HUMAN, t):
        return "sales" if SALES.search(t) and "投訴" not in t else "human"
    if (fact := confirmed(question)) and fact[1] and not fact[2]:
        return "confirmed"
    if only(TRANSLATE, t):
        return "translate"
    if only(OFF, t):
        return "offtopic"
    if not bare:
        return "hello" if "👋" in t else "thanks" if re.search("[👍🙏👌❤🙂😊]", t) else "unclear"
    return "unclear" if unreadable(question) else None


# --- an accident that is none: the one button under the reply to it -----------------------------------------------------
NO_ACCIDENT = {"zh": "不是事故，請查手冊", "en": "Not an accident, look it up"}


def not_an_accident(question: str, before: dict | None) -> dict:
    """What the reply to an accident gets beside its own words: the button, and the state that comes back with it or with whatever
    is typed instead. `pending`: the message, looked up only when the button is pressed. `before`: the state the message came
    with; a question that waited in it is kept behind the button, with its own options."""
    waits = before if before and before.get("pending") else {}
    button = NO_ACCIDENT[lang(question)]
    return {"options": [button], "state": {
        "pending": question, "inferred": bool(waits.get("inferred")),
        "candidates": [button, *([waits["pending"], *waits.get("candidates", ())] if waits else ())]}}


def after_accident(turn, state: dict | None) -> tuple[str | None, dict | None]:
    """(the message to look up after all, when `turn` is the button; the state as it was before that message). Of any other state:
    (None, the state itself)."""
    kept = (state or {}).get("candidates") or [""]
    if not (state or {}).get("pending") or kept[0] not in NO_ACCIDENT.values():
        return None, state
    before = {"pending": kept[1], "candidates": kept[2:], "inferred": state.get("inferred", False)} if len(kept) > 1 else None
    return state["pending"] if isinstance(turn, str) and _bare(turn) == _bare(kept[0]) else None, before


def asks_detail(state: dict | None) -> bool:
    """The state of the ask-back for one detail (_ask_detail)."""
    return bool(state and state.get("pending") and not state.get("inferred") and
                (state.get("candidates") or [""])[0] in (*asked.NO_BLINK.values(), *asked.NOT_SURE.values()))


def asks_word(state: dict | None) -> bool:
    """The state of 手冊裡沒有「電鴨」，您是指「電壓」嗎 (demo/server.py ask_word): 是，電壓 / 不是, and the word as typed, which is no option."""
    said = (state or {}).get("candidates") or []
    return bool(state and state.get("pending") and not state.get("inferred") and len(said) == 3 and said[0].startswith(asked.WORD_YES)
                and said[1] == asked.WORD_NO and said[2] in state["pending"])


def asks_made(state: dict | bool | None) -> int:
    """How often the question that waits in `state` was asked back; two is the most. True: once."""
    if not isinstance(state, dict):
        return int(bool(state))
    if not state.get("pending") or state.get("inferred"):
        return 0
    return 2 if (state.get("candidates") or [""])[-1] in asked.NONE_OF.values() else 1


def accepts(turn: str, state: dict | None) -> bool:
    """好, OK 謝謝, No, thanks or 不錯 while one name is offered (您是指 DEV 嗎): a reply to it for the engine, not a thank-you."""
    if asks_detail(state) or asks_word(state):  # 沒有 is about the blinks; 好 ends the conversation, or is a yes to the word
        return bool(re.fullmatch(r"\W*(?:沒有?|無|no)\W*", turn, re.I)) or asks_word(state) and asked.agrees(turn)
    offered = [c for c in (state or {}).get("candidates") or [] if c not in asked.NONE_OF.values()]
    return bool(state and state.get("pending") and not state.get("inferred") and len(offered) == 1 and
                (asked.agrees(turn) or re.match(r"\W*no\b", turn, re.I) or re.search(PRAISE, _bare(turn))))


# --- the four sections ------------------------------------------------------------------------------------------------
HEAD = {"zh": ("答案", "說明", "出處", "下一步"), "en": ("Answer", "Details", "Sources", "Next step")}
PARTS = ("answer", "notes", "sources", "next")
CANNOT = {"zh": "目前無法確認：", "en": "Cannot be confirmed yet: "}
CONTACT = {"zh": {"phone": "電話", "email": "信箱", "hours": "服務時間", "reply_time": "回覆時間"},
           "en": {"phone": "Phone", "email": "E-mail", "hours": "Service hours", "reply_time": "Reply time"}}
SAFETY = {"zh": "請先斷電，人員離開設備，並立即通知現場負責人。無法安全斷電時，請直接離開。有人受傷或受困時，請立即撥打 119。",
          "en": "Switch off the power, move everyone away from the equipment and tell the person in charge on site now. "
                "If the power cannot be switched off safely, leave at once. If someone is hurt or trapped, call the emergency services now (119 in Taiwan)."}
# in its place when the model has read the message, with the chat, as no accident (door.py): should it be wrong, this is still seen first
IF_NOW = {"zh": "如果設備現在正在冒煙、漏電或有人受傷，請先斷電、離開並通知負責人。",
          "en": "If the equipment is smoking or giving shocks right now, or someone is hurt, first switch off the power, move away and tell the person in charge."}
# the first note of a reply to a message that says what is or will be done to the machine, by the model's reading (turn.py)
NOT_APPROVED = {"zh": "這裡只查手冊寫了什麼，不代表您說的這個動作可以照做。請先停機，請現場負責人確認後再繼續。",
                "en": "This only looks up what the manuals say; it does not mean that what you describe is safe to do. Stop the machine and have the person in charge on site confirm it before you go on."}
TICKET = {"zh": "需要工程人員確認時，請按「轉人工」建立工單。", "en": "To ask an engineer, press 轉人工 and create a ticket (建立工單)."}
FORM = {"zh": "請填寫下方表單並按「建立工單」。", "en": "Fill in the form below and press 建立工單 (create ticket)."}
ASK = {"zh": ["請直接輸入產品型號與要查的項目。"], "en": ["Type the product model and what you want to look up."]}
FRONT = {  # kind -> (答案, 下一步)
    "hello": {"zh": ("您好，這裡是 Dexmart 技術支援助理，由系統自動回覆。可以查詢產品手冊中的規格、參數、警報、腳位與通訊設定。",
                     ["請直接輸入產品型號與要查的項目。", TICKET["zh"]]),
              "en": ("Hello, this is the Dexmart technical support assistant (automatic replies). I look up specifications, parameters, "
                     "alarms, pins and communication settings in the product manuals.",
                     ["Type the product model and what you want to look up.", TICKET["en"]])},
    "thanks": {"zh": ("好的，感謝您的詢問。", ["還有其他問題，請直接輸入。"]),
               "en": ("Thank you for contacting us.", ["If you have another question, just type it."])},
    # a message that asks nothing, by the model's reading (turn.py): in words that agree to nothing and say what to do first,
    # should it have said what will be done to the machine
    "nothing": {"zh": ("這一則訊息沒有要查的項目，所以沒有查手冊。",
                       ["如果您正要接線、改設定或動到機器，請把要做的動作寫成問題，我會查手冊怎麼規定；沒有查過的做法請先不要進行。",
                        "要查規格、參數、警報或接線，請直接輸入問題。"]),
                "en": ("There was nothing to look up in this message, so the manuals were not searched.",
                       ["If you are about to do any wiring, change a setting or work on the machine, type what you want to do as a question and I will "
                        "look up what the manuals say. Please do not do it before it has been looked up.",
                        "To look up a specification, a parameter, an alarm or the wiring, just type the question."])},
    "complaint": {"zh": ("抱歉，這次的回覆沒有解決您的問題。", ["請指出哪一項不對，或補充產品型號與要查的項目，再問一次。", TICKET["zh"]]),
                  "en": ("Sorry, that did not solve your problem.",
                         ["Say which part is wrong, or add the product model and what you want to look up, and ask again.", TICKET["en"]])},
    "nomodel": {"zh": ("不知道完整型號也可以查，先提供產品系列就好。", ["請點選或輸入產品系列。產品標籤上若印有型號，請照標籤輸入。", TICKET["zh"]]),
                "en": ("The full model code is not needed; the product series is enough to start.",
                       ["Select or type the product series. If a model is printed on the product label, type it as printed.", TICKET["en"]])},
    "about": {"zh": ("這裡是 Dexmart 技術支援助理，由系統自動回覆，只查詢 Dexmart 的產品手冊。可以查詢的產品系列：{products}。",
                     ["請直接輸入產品型號與要查的項目。", "其他問題請由人員回覆。" + TICKET["zh"]]),
              "en": ("This is the Dexmart technical support assistant (automatic replies). I only look up the manuals of Dexmart products. "
                     "Product series: {products}.",
                     ["Type the product model and what you want to look up.", "Our staff can answer other questions. " + TICKET["en"]])},
    # a wish for a language and nothing else, with no question before it to answer again (DEXRAG_LANG)
    "language": {"zh": ("我會用中文回答。", ASK["zh"]), "en": ("I will answer in English.", ASK["en"])},
    "translate": {"zh": ("可以用中文或英文回答。", ["請輸入「英文」或「中文」，上一題會用該語言再回答一次。"]),
                  "en": ("I can answer in English or in Chinese.", ["Type \"English\" or \"Chinese\" and I will answer your last question again in it."])},
    "human": {"zh": ("可以，請建立工單，由工程人員為您處理。", [FORM["zh"]]),
              "en": ("Yes. Create a ticket and an engineer will take it from there.", [FORM["en"]])},
    "sales": {"zh": ("可以，請建立工單，由業務人員為您處理。", [FORM["zh"]]),
              "en": ("Yes. Create a ticket and our sales team will take it from there.", [FORM["en"]])},
    "danger": {"zh": (SAFETY["zh"], ["人員安全後，" + FORM["zh"]]),
               "en": (SAFETY["en"], ["Once everyone is safe: " + FORM["en"]])},
    "offtopic": {"zh": ("這個問題不在服務範圍內。這裡只查詢 Dexmart 產品的手冊內容。", ASK["zh"]),
                 "en": ("This is outside what I can help with. I only look up the manuals of Dexmart products.", ASK["en"])},
    "unclear": {"zh": ("目前無法確認：看不出要查詢的內容。", ["請用一句話輸入產品型號與要查的項目。"]),
                "en": ("Cannot be confirmed yet: I could not read the question.",
                       ["Type the product model and what you want to look up in one sentence."])}}
# the answer of "human" and "sales" when the model has read the wish from the chat (door.py): it may be a reply to a time or a price, so it agrees to nothing
PERSON = {"zh": "這件事要由我們的人員處理。時間、價格與回電由人員確認，這裡不能代為答應。",
          "en": "This is for our staff. A time, a price or a call has to be confirmed by them; it cannot be agreed to here."}
TRADE = re.compile(r"價格|價位|單價|報價|多少錢|交期|交貨|保固|免費|樣品|warranty|price|quote|lead\s*time|delivery\s+(?:date|time)|free\s+sample", re.I)  # reason.BUSINESS: for our sales team
NEXT = {"hello": "desk", "thanks": "desk", "nothing": "desk", "human": "handoff", "danger": "handoff", "sales": "business", "offtopic": "desk", "unclear": "desk",
        "confirmed": "desk", "complaint": "handoff", "nomodel": "desk", "about": "desk", "translate": "desk", "language": "desk"}
TROUBLE = {"rejected_busy": ("系統忙碌中", "the system is busy"), "rejected_rate": ("提問次數過多", "too many questions in a short time"),
           "refused_guard": ("服務暫停", "the service is paused"), "error_llm": ("系統目前沒辦法產生回答", "the system cannot produce an answer right now"),
           "error_timeout": ("回答逾時", "the answer took too long"), "error_internal": ("系統錯誤", "a system error"),
           "WorkerUnavailable": ("系統啟動中", "the system is starting")}
RETRY = {"zh": "請稍後按「重試」再問一次。", "en": "Try again in a moment (重試)."}
# the ask-back for one detail: (答案, 下一步, the option); {m} the models as the question writes them (_ask_detail)
DETAIL = {
    "blink": {"zh": ("還不知道{m}出了什麼問題。請問警報燈閃幾下？", "請輸入次數，例如「閃 3 下」。", asked.NO_BLINK["zh"]),
              "en": ("I do not know yet what is wrong with {m}. How many times does the alarm LED blink?",
                     'Type the number, for example "blinks 3 times".', asked.NO_BLINK["en"])},
    "item": {"zh": ("還不知道要查{m}的哪一項。", "請寫出一項，例如端子名稱、參數編號、警報碼，或電壓、尺寸等規格。", asked.NOT_SURE["zh"]),
             "en": ("I do not know yet which item of {m} to look up.",
                    "Type one, for example a terminal, a parameter number, an alarm code, or a rating such as voltage or size.", asked.NOT_SURE["en"])},
    "situation": {"zh": ("請問{m}發生什麼情形，或您想完成什麼？", "請寫出一件事，例如「通電後馬上停」「要改通訊速率」。", asked.NOT_SURE["zh"]),
                  "en": ("What does {m} do, or what do you want to do with it?",
                         'Describe one thing, for example "stops right after power-on" or "change the baud rate".', asked.NOT_SURE["en"])}}
STILL_VAGUE = {"zh": "還看不出要查手冊的哪一項，需要由工程人員確認。",
               "en": "I still cannot tell what to look up in the manuals, so an engineer has to check it."}
PREPARE = {"zh": "請先準備：產品型號、警報碼或燈號、現象與發生時機、接線方式。",
           "en": "Please have ready: the product model, the alarm code or LED pattern, what happens and when, and how it is wired."}


OFFERED = ({"zh": "・可選型號：", "en": "・Models: "}, {"zh": "・可選項目：", "en": "・Options: "})  # models; for a detail, what else can be picked


def packed(kind: str, lg: str, answer: list, notes=(), sources=(), nxt=(), options=()) -> dict:
    """{desk, sections, text, options}. answer: {text, refs}; notes: {text, item}; sources: {n, title, page}; next: str."""
    sec = {"answer": [a if isinstance(a, dict) else {"text": a, "refs": []} for a in answer],
           "notes": [x if isinstance(x, dict) else {"text": x, "item": None} for x in notes],
           "sources": list(sources), "next": list(nxt)}
    many = len(sec["answer"]) > 1
    lines = {"answer": [(f"{i}. " if many else "") + a["text"] + "".join(f" [{n}]" for n in a["refs"])
                        for i, a in enumerate(sec["answer"], 1)],
             "notes": [(("" if x["item"] is None else f"（第 {x['item']} 項）" if lg == "zh" else f"(Item {x['item']}) ") + x["text"])
                       for x in sec["notes"]],
             "sources": [f"[{s['n']}] {s['title']}" + (("，" if lg == "zh" else ", ") + s["page"] if s["page"] else "") for s in sec["sources"]],
             "next": ["・" + x for x in sec["next"]] +
                     ([OFFERED[kind == "detail"][lg] + ("、" if lg == "zh" else ", ").join(options)] if options else [])}
    head = "【{}】" if lg == "zh" else "[{}]"
    text = "\n\n".join(head.format(h) + "\n" + "\n".join(lines[p]) for p, h in zip(PARTS, HEAD[lg]) if lines[p])
    return {"desk": kind, "lang": lg, "sections": sec, "text": text, "options": list(options)}


def _contact(contact: dict | None, lg: str) -> list[str]:
    return [f"{CONTACT[lg][k]}{'：' if lg == 'zh' else ': '}{contact[k]}" for k in CONTACT[lg] if (contact or {}).get(k)]


def front_reply(kind: str, question: str, contact: dict | None = None, state: dict | None = None, read: bool = False) -> dict:
    """The whole reply to a turn front() took (or turn.read, "nothing"), in the engine's reply form. The open question of an ask-back is kept.
    `read`: a person or sales by the model's reading (door.py)."""
    lg, st = lang(question), state or {}
    if kind in ("hello", "thanks", "nothing") and not re.search(r"[一-鿿]", question) and (before := st.get("last") or st.get("pending")):
        lg = lang(before)  # OK, thanks and Hi are written in a Chinese conversation too
    if kind == "confirmed":
        fact = confirmed(question)[0]
        out = packed(kind, lg, [{"text": _fact_answer(fact, question, lg), "refs": [1]}], sources=[_confirmed_source(fact, 1, lg)],
                     nxt=["要查其他型號或項目，請直接輸入。" if lg == "zh" else "To look up another model or item, just type it."])
    else:
        answer, nxt = FRONT[kind][lg]
        answer = PERSON[lg] if read else answer.replace("{products}", ("、" if lg == "zh" else ", ").join(options({})))
        notes = _contact(contact, lg) if kind in ("human", "sales", "danger") else []
        # a model picked under this reply is joined to the question that waits for it
        offered = (st.get("candidates") or options({})) if kind in ("nomodel", "about") and st.get("pending") else ()
        out = packed(kind, lg, [answer], notes, nxt=nxt, options=offered)
    keep = {"state": state} if kind in ("hello", "offtopic", "unclear", "complaint", "nomodel", "about", "translate", "language") and st.get("pending") else {}
    return {"status": "desk", "route": "desk_" + kind, "reply": out["text"], "claims": [],
            "flow": {"next": NEXT[kind], "reason": "desk: " + kind}} | keep | out


def trouble(cls: str, question: str) -> dict:
    lg = lang(question)
    return packed("trouble", lg, [CANNOT[lg] + TROUBLE[cls][lg == "en"] + ("。" if lg == "zh" else ".")],
                  ["您的問題已保留，沒有遺失。" if lg == "zh" else "Your question has been kept."], nxt=[RETRY[lg], TICKET[lg]])


def rejected(why: str, question: str, limit: int) -> dict:
    lg = lang(question)
    said = {"empty": ("沒有收到文字", "no text was received"), "chars": (f"問題超過 {limit} 字", f"the question is longer than {limit} characters")
            }.get(why, ("輸入的內容無法讀取", "the input could not be read"))[lg == "en"]
    return packed("rejected", lg, [CANNOT[lg] + said + ("。" if lg == "zh" else ".")], nxt=FRONT["unclear"][lg][1])


@functools.cache
def _products() -> dict[str, str]:
    """family -> its first alias; the protocol manuals under their own names."""
    reg = json.loads(REGISTRY.read_text("utf-8"))["products"]
    return {k: ("MIT 模式（OMX）" if k == "omx" else e["aliases"][0]) for k, e in reg.items()}


PROTOCOLS = ("canopen", "cia402", "omx")


def options(reply: dict) -> list[str]:
    """The models an ask-back offers: its own candidates, else the groups its evidence came from, else every product."""
    reg = json.loads(REGISTRY.read_text("utf-8"))["products"]
    known = {a for k, e in reg.items() if k not in PROTOCOLS for a in e["aliases"]} | set(reg["canopen"]["product_chapters"])
    trace = reply.get("trace") or {}
    if trace.get("gate") == "spelling":  # 您是指 DEV 嗎: that one
        return list(reply["state"]["candidates"])
    for named in ((reply.get("state") or {}).get("candidates") or [], list((trace.get("s1") or {}).get("groups") or {})):
        got = [x for c in named if (x := re.sub(r"\s*(?:系列|series)?\s*(?:（.*）|\(.*\))?$", "", c)) in known]
        if len(got := list(dict.fromkeys(got))) > 1:
            return got
    return [n for k, n in _products().items() if k not in PROTOCOLS]


# written as a model: letters and digits mixed (OMS1E, M0X), or capitals; not a unit, a code or an abbreviation of the trade
MODELISH = re.compile(r"(?<![A-Za-z0-9-])(?:(?=[a-z0-9]*[0-9][a-z]|[a-z]{3,}[0-9])[a-z][a-z0-9]*|(?-i:[A-Z]{3,}))(?:-[a-z0-9]+)*(?![A-Za-z0-9])", re.I)
NO_MODEL = re.compile(r"(?:CAN(?:BUS|OPEN)?|CIA\d*|DS\d+|RS\d+|IP\d*X?\d*|LED|MTBF|STO\d*|SIL\d*|[RT]?PDO\d*|SDO\d*|NMT|EMCY|LSS|PWM|PFM|USB|PLC|HMI|RPM|PID|FOC|"
                      r"CS[PVT]|IO|COM|GND|VCC|VDC|VAC|EMC|EMI|ESD|ROHS|NPN|PNP|ABZ|SPI|TTL|MIT|OMX|ALM|BLDC|PMSM|EEPROM|EEP|ROM|RAM|STEP|PDF|CAD|DXF|IGES|"
                      r"DWG|EDS|ESI|XML|FAQ|UDP|TCP|DHCP|ROS2?|JST|AWG|MAX|MIN|RMS|LCD|LSB|MSB|ASCII|CRC|RTU|MODBUS|ETHERCAT|ETHERNET|PROFINET|PROFIBUS|"
                      r"[A-Z]+\d+[HV]|HTTPS?|WIFI|OEM|ODM|MOQ|SOP|URL|API|SDK|FD|AND|THE|WHAT|HOW)", re.I)


def models(text: str, listed: bool = False) -> list[str]:
    """What the text writes as a model: the registry's names and series, and, unless `listed`, anything that looks like one."""
    reg = json.loads(REGISTRY.read_text("utf-8"))["products"]
    known = {a.casefold() for k, e in reg.items() if k not in PROTOCOLS for a in e["aliases"]} | {c.casefold() for c in reg["canopen"]["product_chapters"]}
    t = unicodedata.normalize("NFKC", text)
    for x in (x for e in reg.values() for x in e.get("route_exclude", ())):  # 電流 (rms): no RMS1
        t = re.sub(x, " ", t, flags=re.I)
    # RATED CURRENT: a sentence all in capitals; a word that is only letters says nothing about being a model there
    shouted = not re.search(r"[a-z\u3400-\u9fff]", t) and len(re.findall(r"(?<![A-Za-z0-9-])[A-Z]{2,}(?![A-Za-z0-9-])", t)) > 1
    plain = lambda w: w.isalpha() and (shouted or w.isupper() and asked._ITEM.fullmatch(w))  # noqa: E731
    return [w for w in re.findall(r"(?<![A-Za-z0-9-])[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)*", t)
            if w.casefold() in known or w.split("-")[0].casefold() in known or not listed and MODELISH.fullmatch(w) and not NO_MODEL.fullmatch(w) and not plain(w)]


# A product written as ours are and in no registry (PJI78, OMS3, OMS1E; not OMS 3台, PJI100Ah, PJI24.5V). PJI names are not read as
# OMS or OMJ: not confirmed. RMS is an effective value too (電流 RMS2.5A, RMS5): only RMS1 with an ending we do not know.
_AS_OURS = re.compile(rf"(?<![A-Za-z0-9])(?:PJI(?:-?[1-9]\d{{1,2}}| (?:57|78|106))|(?:OMS|OMJ)[1-9]|RMS1)(?!\d|[.,~/±到至-]\d|(?:[0-9A-F]*h|kg|[AV]rms)(?![A-Za-z])){asked._QUANTITY}"
                      r"(?:[A-Za-z](?![A-Za-z0-9])(?:-[A-Za-z0-9]+)*)?", re.I)


def unlisted(question: str) -> tuple[str, ...]:
    """The products the question names, as typed, when our manuals have none of them and it names no product they have; in
    doubt empty. Of a follow-up its own words are read, then the question before it. Reads the manuals' words: worker only."""
    import scope
    turn, last = asked.about(asked.half(question)) or (asked.plain(asked.half(question)), "")
    ours = {n.casefold() for n in asked._offerable()}
    for text in filter(None, (turn, last)):
        read = asked.names(text)
        if scope.named(read, asked._router().route(read)) or asked.either(text) or asked.spelling(text):
            return ()
        if found := [m[0] for m in _AS_OURS.finditer(text) if m[0].casefold() not in ours]:
            return tuple(dict.fromkeys(found))
    return ()


def not_ours(names: tuple[str, ...], lg: str) -> str:
    typed = ("、" if lg == "zh" else ", ").join(names)
    return (f"手冊裡沒有「{typed}」這個型號，請確認型號；需要的話可以轉由專人處理。" if lg == "zh" else
            f'The manuals do not cover the model "{typed}". Please check the model name; we can also hand this to a person.')


def joined(turn: str, state: dict | None) -> dict | None:
    """The state the engine gets with this turn. The question kept by "not found without a model" (its candidates are every
    product) is joined only by a turn that is a model and nothing else (應該是 BVP, 謝謝); any other turn is a new question. After an
    answer for a model the system chose, or for every series, so are OMS and PJI, names the registry has only in longer ones."""
    if not state or not state.get("pending") or not state.get("inferred") and state.get("candidates") != options({}):
        return state
    names, rest = models(turn), unicodedata.normalize("NFKC", turn)
    for w in names:
        rest = rest.replace(w, " ")
    rest = re.sub(r"我們?|手上|使用|用|的|是|型號|系列|產品|驅動器|馬達|關節|模組|[這那]一?[台個款顆]|為|應該|好像|可能|大概|抱歉|不好意思|謝謝|感謝|多謝|貴?公司|買|多少|"
                  r"就|先|查|看|好了|沒錯|或者?|(?:標籤|上面)上?[寫印]著?|\d+(?:\.\d+)?\s*(?:[AVW](?![A-Za-z])|安培|伏特?|瓦)|[哦喔嗯啊呀吧嗎呢那和跟與你您]|"
                  r"\b(?:thanks?|thank you|sorry|please|and|or|for|ones?|maybe|probably|(?:i )?think|bought|it'?s|it|is|a|an|the|my|our|we|i|use|have|using|model|series|"
                  r"drive|driver|motor)\b", " ", rest, flags=re.I)
    word = _bare(rest)  # dve: a model mistyped in small letters
    if state.get("inferred"):
        return state | {"candidates": [], "inferred": False} if names and not word and not asked._models().search(turn) else state
    return state | {"candidates": []} if names and not word or not names and word.isascii() and any(
        asked.slip(word, n) for n in asked.registry_names()) else None


def _page(pages: list, lg: str) -> str:
    span = str(pages[0]) if pages[0] == pages[-1] else f"{pages[0]}–{pages[-1]}"
    return f"第 {span} 頁" if lg == "zh" else f"p. {span}"


MARK = re.compile(r"^(?:（推論）|\(Inferred\) )")  # infer_scope.lead's own mark; the sentence after it says the same


def split(reply: dict, lg: str) -> tuple[list, list, list] | None:
    """(answer, notes, sources) of an answer, read off mvp4.render's lines: every claim line in order, every other line a
    note, whole. None when the reply is not laid out that way."""
    claims, text = reply.get("claims") or [], reply["reply"]
    answer, notes, sources, pos, k = [], [], [], 0, 0
    while pos < len(text):
        if k < len(claims):
            c = claims[k]
            pages = c.get("pages") or (c.get("cite") or [0, 0])[1:]
            title, page = c.get("title") or c.get("doc_id"), _page(pages, lg)
            line = f"{c['text']}（{title}，{page}）"
            at = next((p for p in (f"{k + 1}. ", "") if text.startswith(p + line, pos)), None)
            end = pos + len((at or "") + line)
            if at is not None and text[end:end + 1] in ("", "\n"):
                n = next((s["n"] for s in sources if (s["title"], s["page"]) == (title, page)), None)
                if n is None:
                    n = len(sources) + 1
                    sources.append({"n": n, "title": title, "page": page})
                answer.append({"text": c["text"], "refs": [n]})
                k, pos = k + 1, end + 1
                continue
        end = text.find("\n", pos)
        end = len(text) if end < 0 else end
        if line := MARK.sub("", text[pos:end]):
            notes.append({"text": line, "item": k if len(claims) > 1 and k and re.match(r"(?:注意|Note)[：:]", line) else None})
        pos = end + 1
    return (answer, notes, sources) if claims and k == len(claims) else None


WHERE = re.compile(r"(.*?)，(第 \d+(?:–\d+)? 頁|p\. \d+(?:–\d+)?)")


def tables(reply: dict) -> tuple[str, list, list]:
    """(the first sentence, the attached tables whole, their manual pages) of a high-risk hand-off (hr.apply)."""
    head, _, rest = reply["reply"].partition("\n\n")
    notes, sources, caps = [], [], []
    for t in (reply.get("handoff") or {}).get("tables") or []:
        cap, _, body = rest.partition("\n")
        if not body.startswith(t["text"]):
            break
        notes.append(cap + "\n" + t["text"])
        caps.append(cap)
        rest = body[len(t["text"]):].removeprefix("\n\n")
    if rest:
        notes.append(rest)
        caps.append(rest)
    for cap in caps:
        if (m := WHERE.match(cap)) and all((s["title"], s["page"]) != (m[1], m[2]) for s in sources):
            sources.append({"n": len(sources) + 1, "title": m[1], "page": m[2]})
    return head, notes, sources


def _with_attached(reply: dict, question: str, again: dict | bool | None) -> dict:
    """An answer with the manual's tables under it (hr.apply, DEXRAG_HRANSWER): laid out as any answer, the tables whole among the notes."""
    attached = reply["attached"]
    out = _layout({k: v for k, v in reply.items() if k != "attached"} | {"reply": reply["reply"].removesuffix("".join("\n\n" + x for x in attached))}, question, again)
    s = out["sections"]
    sources = list(s["sources"])
    for t in attached:
        if (m := WHERE.match(t)) and all((x["title"], x["page"]) != (m[1], m[2]) for x in sources):
            sources.append({"n": len(sources) + 1, "title": m[1], "page": m[2]})
    return packed(out["desk"], out["lang"], s["answer"], s["notes"] + [{"text": t, "item": None} for t in attached], sources, s["next"], out["options"])


def searched(reply: dict, lg: str) -> str:
    trace = reply.get("trace") or {}
    names = [_products()[f] for f in trace.get("route") or [] if f in _products()]
    if lg == "zh":
        return f"已查詢 {'、'.join(names)} 手冊" if names else "已查詢所有產品的手冊" if trace.get("searched") else "已查詢現有手冊"
    return f"I checked the {', '.join(names)} manuals" if names else "I checked the manuals of all products" if trace.get("searched") else "I checked our manuals"


# a hand-off by the controller: a value the manuals do not print is "not found", unless the question asks for a judgement
VALUE = re.compile(r"多少|幾|多[大高長遠重久快寬厚]|最[大高長遠小低短]|規格|數值|"
                   r"\bwhat(?:'s| is| are)\b|\bhow (?:many|much|long|far|heavy|high|fast|often)\b|\bmax|\bmin|\brating|\bvalue", re.I)
JUDGE = re.compile(r"支援|相容|搭配|適合|建議|推薦|選[型用擇哪]|挑|更換|維修|送修|修理|壞|燒|故障|為什麼|為何|原因|抖|異音|異常|需要多|要多[大少]|"
                   r"\bsupport|\bcompatib|\bsuit|\brecommend|\bshould\b|\breplac|\brepair|\bbroken|\bwhy\b|\bwrong\b|\bcertified", re.I)


# --- DEXRAG_PAGELINE: the line that sends the reader of an electrical answer to the page of the manual -------------------
# Read in the sentence of a checked claim, by the form of its values and the trade's general words. "A" with a digit is an ampere and not
# a byte of a message (3D 2A 0B, 0Ah, 0x2A) or a number of the registry (060A).
_ELECTRIC = tuple(re.compile(x, flags) for x, flags in (
    (r"(?<![A-Za-z0-9_])(?<![A-Za-z]-)\d[\d.,]*\s?(?:[mkµμ]?V(?:\s?[DA]C|dc|ac|rms|pp?)?|[Vv]olts?)(?![A-Za-z0-9])|(?<![A-Za-z0-9])\dV\d(?![A-Za-z0-9])", 0),
    (r"(?<![A-Za-z0-9_])(?<![A-Za-z]-)(?<!\b\d[0-9A-F] )(?<!\b[A-F]\d )(?!0\d|0\s?A)\d[\d.,]*\s?(?:[mµμ]?A(?:\s?rms|pk|dc)?|[Aa]mp(?:ere)?s?)(?![A-Za-z0-9])", 0),
    (r"\d\s?(?:安培|伏特?|歐姆?)|\d\s?[kKmM]?(?:Ω|[Oo]hms?\b|歐)|(?<![A-Za-z0-9-])\d{2,3}R(?![A-Za-z0-9])|電阻|電位器|\bresist(?:or|ance)|\bpotentiometer", 0),
    (r"(?<![A-Za-z0-9])(?:CN|J|TB|SW)[1-9]\d?(?!\d|[A-Za-z])|[\d一二兩三四五六七八九十]\s*(?:號|支|隻|根)?\s*(?:腳|pin\b)|(?:接|針|引|支)腳|腳位|\bpins?\b|\bterminals?\b", re.I),
    (r"接線|配線|接地|端子|接點|焊接|短接|跳線|正極|負極|保險絲|線徑|線材|剝線|導線|(?:電源|訊號|信號|馬達)線|(?<![直間])接(?:到|至|在)|串接|串聯|並聯|"
     r"[給供]電|(?:控制|外部|內部)電源|連接器|電源供應器|電池|撥碼|指撥|設定開關|撥[到至]|扳[到至]|接上\s*(?:B|DC)|電[壓流][^，。；]{0,20}\d\s?%", 0),
    (r"\bwir(?:e|es|ed|ing)\b|\bsolder|\bground(?:ed|ing)?\b|\bfuses?\b|\bjumpers?\b|\bDIP\b|\bconnect(?:ed|s)?\s(?:directly\s)?(?:to|between|across)\b|\bconnect\s.{1,60}?\s(?:between|across)\b|"
     r"\bsupply voltage|\bpower(?:ed)? (?:with|by|from)\b|\bconnectors?\b|\bbatter(?:y|ies)\b|\b(?:voltage|current)\b[^.,;]{0,30}\d\s?%", re.I),
    (r"\b(?:GND|AWG|SINK|SOURCE|PNP|NPN)\b|\b(?:B|DC|MB)[+-](?![A-Za-z0-9])", 0)))
# a product told by its rating (48V 機種, the 30A model) is not what the sentence says of it
_RATED = re.compile(r"\d[\d.]*\s?(?:V(?:DC)?|A)\s*(?:款|機種|機型|型號|規格的|版本|(?:models?|versions?|types?)\b)")
UNREAD = {"zh": "這段對話很長，最前面的 {n} 則訊息這次沒有讀到；和這一題有關的條件，請在問題裡再寫一次。",
          "en": "This chat is long, and its first {n} messages were not read this time. If they matter to this question, please write them again in it."}
PAGELINE = {"zh": "接線或上電前，請對照{at}原圖；這則回覆不一定列出該頁的全部條件。",
            "en": "Before wiring or switching on, compare with the drawing on {at}; this reply may not list every condition printed there."}
OTHER_PAGES = {"zh": "以及出處列的其他頁", "en": " and the other pages listed under Sources"}


def electric(sentence: str) -> bool:
    """The sentence states a voltage, a current, a resistor, wiring, a pin, a power connection or the position of a switch."""
    t = _RATED.sub(" ", unicodedata.normalize("NFKC", sentence))
    return any(x.search(t) for x in _ELECTRIC)


def page_line(claims: list[dict], lg: str) -> str:
    """The line under an answer, or "" when no claim is electric: the manuals and pages those claims quote, two manuals at most."""
    pages: dict[str, set] = {}
    for c in claims:
        if electric(c["text"]):
            pages.setdefault(c.get("title") or c.get("doc_id"), set()).add(tuple((c.get("pages") or (c.get("cite") or [0, 0])[1:])[:2]))
    if not pages:
        return ""
    named = [(title, [str(a) if a == b else f"{a}–{b}" for a, b in sorted(of)]) for title, of in list(pages.items())[:2]]
    if lg == "zh":
        at = "、".join(f"《{title}》第 {'、'.join(p)} 頁" for title, p in named)
    else:
        at = " and ".join(f"page{'s' if len(p) > 1 or '–' in p[0] else ''} {', '.join(p)} of {title}" for title, p in named)
    return PAGELINE[lg].format(at=at + (OTHER_PAGES[lg] if len(pages) > 2 else ""))


def safety(lg: str, trace: dict | None) -> str:
    """The safety sentence: with a condition only where the model has read the message as no accident (door.py)."""
    return (IF_NOW if ((trace or {}).get("door") or {}).get("said") else SAFETY)[lg]


def of_protocol(trace: dict) -> bool:
    """Only protocol manuals were searched, because the question names the protocol (then there is no gate) or goes on from a message that does."""
    chat_ = " ".join((trace.get("turn") or {}).get("heard") or ())
    return (bool(route := trace.get("route")) and all(f in PROTOCOLS for f in route)
            and (not trace.get("gate") or bool(re.search(asked._PROTOCOL_WORD, chat_, re.I))))


def layout(reply: dict, question: str, again: dict | bool | None = None, pageline: bool = False, held: bool = False) -> dict:
    """The engine's reply in four sections: keys to add to it. A confirmed fact the question also asks for is one more note;
    `again`: the question already has the customer's reply to an ask-back, whose state this is, so the model is not asked for a second time.
    `warning` (the safety sentence, before the sections) is there when the question may report an accident. `pageline`: DEXRAG_PAGELINE. `held`: DEXRAG_HELD."""
    trace = reply.get("trace") or {}
    lead = (trace.get("corrected") or {}).get("lead", "")  # 您輸入「DVE」，以下依 DEV 回答。
    read = (trace.get("turn") or {}).get("line", "")  # 您要查的是：…, the question turn.read made of the chat
    printed = trace.get("showrow") or ""  # DEXRAG_SHOWROW: the line that says these are the manual's own words
    if lead:
        reply = {**reply, "reply": reply["reply"].removeprefix(lead).lstrip("\n")}
    if printed:
        reply = {**reply, "reply": reply["reply"].replace(printed + "\n", "", 1)}
    if held and reply.get("status") == "abstain" and of_protocol(trace) and (reply.get("flow") or {}).get("next") == "ask_product":
        reply = {**reply, "flow": {**reply["flow"], "next": "finish"}}  # the manual that was asked for has been read: a model leads to no other one
    out = _layout(reply, question, again)
    if got := confirmed(asked.plain(question)):  # English please, after the fact: the fact in English
        if got[1] and reply.get("status") in ("abstain", "clarify") and reply.get("route") != "hr_handoff":
            lg = out["lang"]  # the engine has no answer and nothing else is asked: the fact is the answer
            out = packed("confirmed", lg, [{"text": _fact_answer(got[0], question, lg), "refs": [1]}], sources=[_confirmed_source(got[0], 1, lg)],
                         nxt=["要查其他型號或項目，請直接輸入。" if lg == "zh" else "To look up another model or item, just type it."])
        else:
            out = _with_fact(out, got[0])
    if lead or read or printed:  # in the first item, not one of its own: the page pairs the items with the claims
        s = out["sections"]
        first = s["answer"][0]
        out |= packed(out["desk"], out["lang"], [first | {"text": "\n".join(filter(None, (read, lead, printed, first["text"])))}, *s["answer"][1:]], s["notes"], s["sources"],
                      s["next"], out["options"])
    if pageline and out["desk"] == "answer" and (line := page_line(reply.get("claims") or [], out["lang"])):
        s = out["sections"]  # the first note: under the answer, and no part of it for the claims, the page and turn.chat
        out |= packed("answer", out["lang"], s["answer"], [{"text": line, "item": None}, *s["notes"]], s["sources"], s["next"], out["options"])
        out["pageline"] = line  # the page draws it from here when it shows the reply whole (index.html appendAssistant)
    if out["desk"] == "answer" and not reply.get("attached") and (under := trace.get("showline")):  # DEXRAG_SHOWLINE: right below the answer; a table attached says it whole
        s = out["sections"]
        out |= packed("answer", out["lang"], s["answer"], [*({"text": x, "item": None} for x in under), *s["notes"]], s["sources"], s["next"], out["options"])
    if n := ((trace.get("turn") or {}).get("left_out") or {}).get("messages"):  # turn.Talk.text
        s = out["sections"]
        out |= packed(out["desk"], out["lang"], s["answer"], [*s["notes"], UNREAD[out["lang"]].format(n=n)], s["sources"], s["next"], out["options"])
    if (trace.get("turn") or {}).get("message_is") == DOES:
        s = out["sections"]
        out |= packed(out["desk"], out["lang"], s["answer"], [{"text": NOT_APPROVED[out["lang"]], "item": None}, *s["notes"]], s["sources"], s["next"], out["options"])
    if warned(question, trace):
        warning = safety(out["lang"], trace)
        out |= {"warning": warning, "text": warning + "\n\n" + out["text"]}
    return out


def _with_fact(out: dict, fact: dict) -> dict:
    s, lg = out["sections"], out["lang"]
    return packed(out["desk"], lg, s["answer"], [*s["notes"], {"text": fact[lg], "item": None}],
                  [*s["sources"], _confirmed_source(fact, len(s["sources"]) + 1, lg)], s["next"], out["options"])


def _ask_detail(detail: dict, question: str, again: dict | bool | None) -> dict:
    """What the question does not say (trace.detail: flow.ask, demo/server.py followup_handoff) is asked for, in one question
    that waits in the state; after two ask-backs a person is offered. NONE_OF as the last candidate, not shown as an
    option, marks the last ask-back."""
    lg, made = lang(question), asks_made(again)
    if made > 1:
        return packed("engineer", lg, [STILL_VAGUE[lg]], nxt=[PREPARE[lg], TICKET[lg]])
    kind = ("situation" if asks_detail(again) or detail["kind"] == "trouble" and not detail["blink"] else
            "blink" if detail["kind"] == "trouble" else detail["kind"])
    said, nxt, option = DETAIL[kind][lg]
    # not asked._models: the web process has no DEXRAG_MVP, so there it reads the registry of the first index (OMJ1, OMS1, OMS2 only)
    named: dict[str, str] = {}
    for w in models(question, listed=True):
        named.setdefault(w.casefold(), w)
    if lg == "zh":
        m = f" {'、'.join(named.values())} " if named else ""
    else:
        m = "the " + " and ".join(named.values()) if named else "your product"
    return packed("detail", lg, [said.format(m=m)], nxt=[nxt], options=[option]) | {"state": {
        "pending": question, "candidates": [option] + ([asked.NONE_OF[lg]] if made or kind == "situation" else []), "inferred": False}}


def _layout(reply: dict, question: str, again: dict | bool | None) -> dict:
    if reply.get("attached"):
        return _with_attached(reply, question, again)
    lg, zh = lang(question), lang(question) == "zh"
    status, text = reply.get("status"), reply.get("reply") or ""
    nxt = (reply.get("flow") or {}).get("next")
    if status == "answer" and reply.get("route") == "business":
        return packed("sales", lg, [text], nxt=["請按「轉人工」建立工單，由業務人員回覆。" if zh else
                                               "Press 轉人工 and create a ticket (建立工單) for our sales team."])
    if status == "answer":
        shown = [TICKET[lg]] if (reply.get("trace") or {}).get("showrow") else []  # the row alone may not settle it
        person = [TICKET[lg]] if nxt in ("handoff", "business") else shown
        ask = ((reply.get("trace") or {}).get("cases") or {}).get("ask")  # A2: the cases are listed, the customer says which
        if ask:
            reply = reply | {"reply": "\n".join(x for x in text.split("\n") if x != ask)}
        got = split(reply, lg)
        if got is None:  # another layout (the reasoning entry): the reply whole, its own citations inside
            got = [text], [], []
        if ask:
            return packed("answer", lg, *got, [ask] + person)
        state = reply.get("state") or {}
        if nxt == "ask_product" or not state.get("inferred") and len(state.get("candidates") or []) > 1:  # one value per series
            return packed("answer", lg, *got, ["告知型號可以查得更準。" if zh else "Tell me your model for a more precise answer."] + shown,
                          options(reply))
        more = (["若您使用其他型號，請直接輸入型號。"] if zh else ["If you use another model, type it."]) \
            if (reply.get("state") or {}).get("inferred") else \
            (["要查其他型號或項目，請直接輸入。"] if zh else ["To look up another model or item, just type it."])
        return packed("answer", lg, *got, more + person)
    if reply.get("route") == "hr_handoff":
        head, notes, sources = tables(reply)
        if (reply.get("handoff") or {}).get("printed"):  # DEXRAG_HRANSWER: the tables are the reply; a person only when they do not settle it
            return packed("table", lg, [head], notes, sources, [TICKET[lg]])
        if head.endswith(HANDED[lg]):
            head = head[:-len(HANDED[lg])]
        return packed("highrisk", lg, [CANNOT[lg] + head], notes, sources,
                      ["請按「轉人工」建立工單，由工程人員確認。" if zh else "Press 轉人工 and create a ticket (建立工單); an engineer will confirm it."])
    if (gate := (reply.get("trace") or {}).get("gate")) == "spelling":
        lg = lang(reply["state"]["pending"])  # the reply to the first ask-back may be a yes or a code alone
        zh = lg == "zh"
        return packed("model", lg, [text], nxt=["請點選或輸入型號。" if zh else "Select or type your model."], options=options(reply))
    if gate == "word":
        return packed("detail", lg, [text], nxt=["請點選一項，或直接補充說明。"], options=reply["state"]["candidates"][:2])
    if (reply.get("trace") or {}).get("gate") == "unlisted":  # its own sentence says it all
        return packed("notfound", lg, [text], nxt=[TICKET[lg]])
    if status == "clarify":
        why = (("各產品的手冊內容不同，需要先知道您使用的型號。" if zh else "the manuals differ by product, so I need to know your model first.")
               if text in CLARIFY.values() else text)
        return packed("model", lg, [CANNOT[lg] + why], nxt=["請點選或輸入型號。" if zh else "Select or type your model."], options=options(reply))
    if text not in ABSTAIN.values():  # a non-answer with its own reason
        return packed("engineer", lg, [CANNOT[lg] + text], nxt=[TICKET[lg]])
    trace = reply.get("trace") or {}
    if trace.get("detail"):
        return _ask_detail(trace["detail"], (trace.get("corrected") or {}).get("question", question), again)
    route = trace.get("route") or []
    if nxt == "ask_product" and all(f in PROTOCOLS for f in route) and not again and not models(question):  # no model named: the model first, before "not found"
        return packed("model", lg, [CANNOT[lg] + ("這一題需要先知道您使用的型號，才能查對應的手冊。" if zh else
                                                  "I need to know your model first, to look in its manual.")],
                      nxt=["請點選或輸入型號。" if zh else "Select or type your model.", TICKET[lg]], options=options({})
                      ) | {"state": {"pending": question, "candidates": options({}), "inferred": False}}
    if nxt in ("selection", "sizing", "diagnosis") or nxt == "handoff" and (JUDGE.search(question) or not VALUE.search(question)):
        return packed("engineer", lg, [CANNOT[lg] + (searched(reply, lg) + ("，沒有直接的答案，需要工程人員判斷。" if zh else
                                                                         "; they give no direct answer, so an engineer has to judge it."))],
                      nxt=[PREPARE[lg], TICKET[lg]])
    return packed("notfound", lg, [CANNOT[lg] + (searched(reply, lg) + ("，沒有找到這一題的答案。" if zh else " and did not find the answer."))],
                  nxt=["請補充產品型號、參數編號或現象，再問一次。" if zh else
                       "Add the product model, the parameter number or what happens, and ask again.", TICKET[lg]])


# --- DEXRAG_HUMAN_MAIL (deploy/mail.py): the button sends the case by mail, so the sentences that name it change with it --
MAILED = tuple((re.compile(a), b) for a, b in (
    (r"按「轉人工」建立工單", "按「寄給真人處理」"),
    (r"請填寫下方表單並按「建立工單」", "請填寫下方表單，看過預覽後送出"),
    (r"請建立工單，由(業務|工程)人員為您處理", r"請把問題寄給\1人員處理"),
    (r"([Pp])ress 轉人工 and create a ticket \(建立工單\)", r"\1ress 寄給真人處理 (send to a person)"),
    (r"Fill in the form below and press 建立工單 \(create ticket\)", "Fill in the form below, check the preview and send it"),
    (r"Create a ticket and (?:an engineer|our sales team) will take it from there", "Send your question to our staff")))


# --- DEXRAG_LANG: the page has English buttons in an English chat, so the English sentences name those (index.html, human_mail.js) --
ENGLISH = tuple((re.compile(a), b) for a, b in (
    (r"([Pp])ress 轉人工 and create a ticket \(建立工單\)", r'\1ress "Hand over to a person" and create a ticket'),
    (r"press 建立工單 \(create ticket\)", 'press "Create ticket"'),
    (r"([Pp])ress 寄給真人處理 \(send to a person\)", r'\1ress "Send to a person"'),
    (r"Try again in a moment \(重試\)", 'Press "Try again" in a moment')))


# DEXRAG_LANG: asked for a language we cannot write
ONLY_TWO = {"zh": "這裡只能用中文或英文回答。", "en": "I can answer in Chinese or in English only."}


def only_two(out: dict) -> dict:
    """A laid out reply with one more note: the languages we can answer in."""
    s, lg = out["sections"], out["lang"]
    new = packed(out["desk"], lg, s["answer"], [*s["notes"], ONLY_TWO[lg]], s["sources"], s["next"], out["options"])
    return out | new | ({"text": out["warning"] + "\n\n" + new["text"]} if "warning" in out else {})


def mailed(out: dict, names: tuple = MAILED) -> dict:
    """The reply with the buttons named as its page has them."""
    def say(x):
        if isinstance(x, str):
            for rx, new in names:
                x = rx.sub(new, x)
            return x
        return {k: say(v) for k, v in x.items()} if isinstance(x, dict) else [say(v) for v in x] if isinstance(x, list) else x
    return out | {k: say(out[k]) for k in ("text", "reply", "sections") if k in out}
