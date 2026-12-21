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

ROOT = Path(__file__).resolve().parent
REGISTRY = ROOT / "corpus_v3" / "product_registry.json"  # the t48 release's registry (retrieve.REGISTRY with DEXRAG_MVP=3)
TERMS = ROOT / "terminology.json"
CONFIRMED = ROOT / "confirmed_facts.json"  # what the company confirmed outside the manuals: sentence, by whom, when, products
# the engine's fixed non-answers (mvp4.CLARIFY, mvp4.ABSTAIN; test_desk.py compares them): replaced by the desk's own
CLARIFY = {"zh": "請問您使用的是哪一個產品型號（例如 BVP、DEV、EV、M1、OMS、PJI）？確認型號後我再查對應手冊。",
           "en": "Which product model are you using (for example BVP, DEV, EV, M1, OMS, PJI)? I will check its manual once I know."}
ABSTAIN = {"zh": "手冊裡沒有找到這個問題的答案，建議轉給工程部確認。",
           "en": "The manuals do not answer this question; please ask our engineering team to confirm."}
# the end of hr.intro (nothing sent yet, contact an engineer) is not shown: the desk's next step names the button
HANDED = {"zh": "這一題尚未轉交，請聯絡工程人員。", "en": " It has not been sent to anyone yet; please contact an engineer."}


def lang(text: str) -> str:
    """As mvp4.lang; a text without any letter is Chinese."""
    return "en" if re.search(r"[A-Za-z]", text) and not re.search(r"[一-鿿]", text) else "zh"


# --- the front door ---------------------------------------------------------------------------------------------------
@functools.cache
def _tech() -> re.Pattern:
    """Products, protocols and technical words: with one of them a turn is never small talk or off topic."""
    names = {a for e in json.loads(REGISTRY.read_text("utf-8"))["products"].values() for a in e["aliases"]}
    names |= {n for e in json.loads(REGISTRY.read_text("utf-8"))["products"].values() for n in e.get("product_chapters") or {}}
    names |= {t for g in json.loads(TERMS.read_text("utf-8"))["groups"].values() for t in g["terms"]}
    names |= set("motor drive driver servo alarm parameter register encoder wiring wire pin connector voltage current power speed "
                 "torque position fault error manual spec datasheet firmware software product model joint module brake "
                 "temperature protection led canbus rs485 modbus ethercat plc price quote quotation warranty delivery sample "
                 "repair order".split())
    latin = sorted((n for n in names if n.isascii()), key=len, reverse=True)
    zh = [n for n in names if not n.isascii()] + (
        "馬達 電機 驅動 伺服 控制 參數 警報 報警 故障 異常 編碼 接線 配線 腳位 端子 接頭 電壓 電流 電源 轉速 速度 轉矩 扭 位置 通訊 通信 設定 "
        "韌體 軟體 手冊 說明書 規格 型號 產品 機種 關節 模組 煞車 剎車 溫度 散熱 保護 燈 暫存器 寄存器 站號 撥碼 報價 價格 交期 保固 庫存 "
        "樣品 維修 送修 訂單 訂購 出貨").split()
    return re.compile(r"\d|(?<![a-z])(?:" + "|".join(map(re.escape, latin)) + r")s?(?![a-z])|" + "|".join(map(re.escape, zh)), re.I)


def _bare(text: str) -> str:
    """Letters and digits only, lower case, no spaces, punctuation or emoji."""
    return "".join(c for c in unicodedata.normalize("NFKC", text).lower() if unicodedata.category(c)[0] in "LN")


FILL = r"(?:請問一下|請問|想請問|不好意思|打擾了|一下|你們|您們|大家|各位|客服|小幫手|機器人|[你您妳啊阿喔哦噢囉啦呀呢嗎吧了唷哈])"
GREET = (r"(?:[你您妳尼泥]好|哈[囉嘍摟羅]|嗨+|嘿+|安安|早安|午安|晚安|早上好|下午好|晚上好|早|有人在嗎|有人嗎|在不在|在嗎|"
         r"hi+|hello+|helo|hallo|hey+|there|goodmorning|goodafternoon|goodevening|anyonethere|anybodythere)")
ABOUT = (r"(?:[你您妳]?(?:們|這裡|這邊|這個|系統)?(?:可以|能夠|能|會)?(?:幫我|幫忙|協助|回答|提供|查詢|查|做|問)*(?:什麼|甚麼|神麼|啥|哪些)"
         r"(?:問題|東西|事情|事|資料|服務|功能|忙)?|(?:可以|能)(?:問|查)(?:你|您)?(?:什麼|甚麼|啥|哪些)(?:問題|東西|資料)?|"
         r"[你您妳]是(?:誰|什麼|真人|機器人|ai|不是真人|不是機器人)|(?:這個)?(?:要)?(?:怎麼|如何)(?:用|使用|問|開始)|"
         r"有(?:什麼|哪些)(?:功能|服務)|服務項目|使用方法|使用說明|"
         r"whatcan(?:you|i)(?:do|ask|help(?:me)?with|askyou)(?:forme|here)?|howcanyouhelp(?:me)?|how(?:do|can)iusethis|whoareyou|"
         r"whatareyou|whatisthis|areyoua?(?:bot|robot|human|ai|realperson)|help(?:me)?)")
THANK = (r"(?:謝謝|謝拉|謝啦|謝囉|謝了|感謝|感恩|多謝|3q|thx|tks|thankyou|thanks+|thank|thanx|辛苦|了解|瞭解|知道|好的|好喔|好|okay|ok|收到|"
         r"明白|沒(?:有)?(?:其他)?(?:問題|事)|沒有|沒了|解決|可以|掰掰|拜拜|再見|goodbye|bye|gotit|thatsall|nothingelse|"
         r"noproblem|不用了|先這樣|就這樣)")
THANK_FILL = (r"(?:[你您妳的喔哦啊囉啦了唷我嗯]|們|非常|很|太|真的|已經|幫忙|幫助|協助|回答|回覆|說明|"
              r"so|very|much|alot|foryourhelp|forthehelp|foryour(?:time|answer)|you|again|all|good|great|perfect)")
HELLO_RX = re.compile(rf"{FILL}*(?:(?:{GREET}{FILL}*)+(?:{ABOUT}{FILL}*)?|{ABOUT}{FILL}*)")
THANK_RX = re.compile(rf"{THANK_FILL}*(?:{THANK}{THANK_FILL}*)+")

HUMAN_NOT = re.compile(r"(?:不用|不要|不需要|不必|別|無需|免|不想).{0,4}(?:轉|找|接)|(?:don'?t|do not|no need).{0,20}(?:human|person|agent|transfer|engineer)", re.I)
_WHO = r"(?:專人|活人|工程師|業務|客服|服務人員|技術人員|技術支援|負責人|窗口)(?!模式|密碼|權限|手冊)"
HUMAN_SURE = re.compile(r"真人|活人|轉人工|人工客服|人工服務|(?:轉接?|找)(?:給|到)?(?:你們|貴公司)?(?:的)?" + _WHO +
                        r"|\b(?:speak|talk|chat|connect(?: me)?|transfer(?: me)?|put me through) (?:to|with) (?:an? |the |your |some ?|real |live |actual )*"
                        r"(?:human|person|people|agent|one|body|engineer|representative|rep|sales|support|staff|operator)\w*"
                        r"|\b(?:human|live|real) (?:agent|support|person|being|please|help|chat)", re.I)
HUMAN_MAYBE = re.compile(r"(?:轉|接|叫|請|派|跟|和|與|要|有沒有|聯絡|聯繫).{0,4}" + _WHO + r"|(?:跟|找|和)人(?:講|說|談|問|聊|處理)|找人(?:來|幫|處理)|"
                         r"不要機器人|不想跟機器人|轉接(?!頭|板|線|器|座|盒|卡)|"
                         r"\bcustomer (?:service|support)|\bcall me|^\W*(?:agent|human|operator|representative)\W*$", re.I)
SALES = re.compile(r"業務|\bsales", re.I)

# An accident now: the words, unless denied, or talked about as the manual does (how to avoid it, what a label means).
HAZARD = re.compile(r"冒[白黑濃]?[煙烟菸]|有[煙烟]|[煙烟]冒|燒焦|焦味|燒起來|[起著着失冒]火|火災|冒?火花|爆炸(?!性)|炸[開掉了]|爆[開掉]|電容爆|"
                    r"[觸触]電|[触觸]电|被電[到了擊]|電到(?:人|手)|摸.{0,8}(?:會|有點|感覺).{0,3}麻|"
                    r"(?<![線軸纜皮面])受[傷伤]|[夾壓割燙]傷|夾到手|骨折|流血|送醫|急診|昏倒|"
                    r"\bsmok(?:e|es|ing|eing)\b(?! (?:test|detector|sensor))|\bon fire\b|\bcaught fire\b|\bcatching fire\b|\bflames?\b|\bburn(?:ing|t) smell|\bsmells? (?:like )?(?:it'?s )?burn|"
                    r"\bspark(?:s|ing)\b|\bexplod(?:ed|ing)\b|\belectric(?:al)? shock|\belectrocuted\b|\b(?:got|was|were|is|been) (?:shocked|injured|hurt)\b|\bbleeding\b", re.I)
DENIED = re.compile(r"(?:沒有?|未|無|不是|不會|並非|\bno|\bnot|\bwithout|\bnever|n't)[^，。,.;；!！?？]{0,6}$", re.I)
AVOID = re.compile(r"避免|防止|預防|以免|\bavoid|\bprevent", re.I)
SPOKEN_OF = re.compile(r"會不會|是否會|可能會|注意事項|警告|標示|標誌|符號|手冊|說明書|代表|什麼意思|防護|等級|規格|風險|測試|"
                       r"感測|偵測|\bwarning|\bmanual|\brisk|\bcould\b|\bmay\b|\blabel|\bsymbol|\btests?\b|\bdetector|\bsensor|\bmean", re.I)
NOW = re.compile(r"正在|一直|剛剛|剛才|現在|突然|已經|有人|同事|師傅|員工|作業員|救命|趕快|快點|怎麼辦|"
                 r"\b(?:just|now|someone|somebody|colleague|urgent|emergency|got)\b", re.I)

OFF = re.compile(r"天[氣汽]|氣象|氣溫|下雨|颱風|股[票價市]|樂透|彩[券票]|威力彩|星座|運勢|算命|笑話|講.{0,3}故事|唱.{0,3}歌|歌詞|電影|影集|追劇|韓劇|"
                 r"餐廳|美食|食譜|好吃|[早午晚]餐|宵夜|減肥|感冒|頭痛|失眠|[男女]朋友|結婚|失戀|總統|選舉|政治|足球|棒球|籃球|球賽|世界盃|旅遊|機票|"
                 r"飯店|訂房|匯率|比特幣|數學作業|寫作業|作文|寫.{0,3}詩|情書|翻譯|寵物|"
                 r"\b(?:weather|forecast|jokes?|stock (?:price|market)|recipes?|restaurants?|lunch|dinner|breakfast|movies?|songs?|lyrics|poems?|"
                 r"lottery|horoscope|football|soccer|baseball|basketball|president|election|bitcoin|crypto|exchange rate|hotels?|flights?|"
                 r"girlfriend|boyfriend|homework|bedtime story|capital of|translate)\b", re.I)
ROWS = tuple(r + r[::-1] for r in ("qwertyuiop", "asdfghjkl", "zxcvbnm"))


def danger(text: str) -> bool:
    t = unicodedata.normalize("NFKC", text).replace("為了", "")
    if re.fullmatch(r"\W*(?:救命|help)\W*[!！]{2,}\W*", t, re.I):
        return True
    return any(not DENIED.search(t[:m.start()]) and
               (t[m.end():m.end() + 1] == "了" or not AVOID.search(t) and
                                                      (not SPOKEN_OF.search(t) or bool(NOW.search(t)))) for m in HAZARD.finditer(t))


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
OMS2_CE = r"(?<![a-z0-9])oms[\s-]*2[\s-]*[ce](?![a-z])(?:-[a-z0-9]+)*"
_LETTER = r"(?<![a-z0-9])[ce](?![a-z0-9])"
_BUS = r"(?:can[\s-]*(?:bus)?|ethercat)(?![a-z])"
_NOUN = (r"(?:通[訊信](?:方式|協定|協議|介面|界面|種類|類型)?|協定|協議|介面|界面|匯流排|總線)"
         r"(?!的|線|參數|速|鮑|位址|地址|站|中斷|異常|逾時|錯誤|警報|埠|週期|格式|設定|端子|接|腳|距離|版本|電|板|延遲|物件)")
_KIND = r"(?:哪一?[種個類]?|什麼|甚麼|啥|何種)"
_EN_NOUN = (r"(?:communications?|comms?|fieldbus|bus|protocol|interface|network)(?:\s+(?:protocol|interface|type|bus))?(?![a-z])"
            r"(?!\s+(?:speed|rate|baud|parameter|error|fault|alarm|cable|connector|pin|address|version|voltage|cycle|timeout|setting|port))")
ASK_COMM = re.compile(rf"{_KIND}\s*{_NOUN}|{_NOUN}\s*(?:是|用|為|走|屬於)*\s*{_KIND}(?=\s*(?:$|[，。,.;；?？呢啊呀]))|"
                      rf"{_BUS}\s*(?:還是|或是|或|or|/)\s*{_BUS}|(?:是|走|用|支援|屬於)\s*{_BUS}\s*(?:版本?|機種|通[訊信])?的?\s*嗎|"
                      rf"(?:which|what)(?:\s+(?:kind|type))?(?:\s+of)?\s+{_EN_NOUN}|(?:uses?|supports?)\s+{_BUS}\s*(?=\?|$)", re.I)
ASK_CODE = re.compile(rf"{_LETTER}\s*(?:這個)?(?:代碼|代號|字母|碼)?\s*(?:和|跟|與|、|and|/)?\s*(?:{_LETTER})?\s*(?:這個|各|分別|是|的)*\s*"
                      r"(?:代表|意思|指|是)\s*(?:的是|的)?\s*(?:什麼|甚麼|啥|哪)(?:意思)?|"
                      rf"(?:what|which).{{0,30}}{_LETTER}(?:\s+and\s+{_LETTER})?.{{0,30}}(?:mean|stand for)|"
                      rf"meaning of.{{0,20}}{_LETTER}", re.I)
_REST = re.compile(r"oms[\s-]*2|型號|代碼|代號|字母|機種|系列|關節|模組|請問|想問|你好|您好|哈囉|謝謝|後面|尾碼|裡面?|中|到底|還是|或|"
                   r"可以|各自?|分別|都|這[台個款]|[的是用走呢嗎啊呀和跟與採支援有嘛一下]|"
                   r"\b(?:hi|hello|please|the|a|an|is|are|does|do|of|in|for|on|and|or|it|use|uses|used|with|model|code|letter|suffix|version|series|"
                   r"have|has|joint|thanks|what|which)\b|" + _LETTER, re.I)


@functools.cache
def _facts() -> dict[str, dict]:
    return {f["id"]: f for f in json.loads(CONFIRMED.read_text("utf-8"))["facts"]}


def confirmed(question: str) -> tuple[dict, bool] | None:
    """(the company-confirmed fact the question asks for, whether it asks nothing else), or None."""
    t = unicodedata.normalize("NFKC", question).strip()
    named = re.search(OMS2_CE, t, re.I)
    if not (named and ASK_COMM.search(t) or re.search(r"(?<![a-z0-9])oms[\s-]*2(?![0-9])", t, re.I) and
            re.search(_LETTER, t, re.I) and (ASK_CODE.search(t) or ASK_COMM.search(t))):
        return None
    rest = t
    for rx in (ASK_COMM, ASK_CODE, re.compile(OMS2_CE, re.I), _REST):
        rest = rx.sub(" ", rest)
    return _facts()["oms2-code-comm"], not _bare(rest) and not re.search(r"協[定議]|protocol", t, re.I)


def _confirmed_source(fact: dict, n: int, lg: str) -> dict:
    return {"n": n, "title": f"公司確認（{fact['date']}）" if lg == "zh" else f"Confirmed by the company ({fact['date']})", "page": ""}


def front(question: str) -> str | None:
    """danger | hello | thanks | human | sales | offtopic | confirmed | unclear, or None: the turn goes to the engine."""
    t = unicodedata.normalize("NFKC", question).strip()
    if danger(t):
        return "danger"
    bare = _bare(t)
    if bare and len(bare) <= 40:
        if HELLO_RX.fullmatch(bare):
            return "hello"
        if THANK_RX.fullmatch(bare):
            return "thanks"
    tech = _tech().search(t)
    m = None if HUMAN_NOT.search(t) else HUMAN_SURE.search(t) or (None if tech else HUMAN_MAYBE.search(t))
    if m:
        return "sales" if SALES.search(m[0]) else "human"
    if (fact := confirmed(question)) and fact[1]:
        return "confirmed"
    if not tech and OFF.search(t):
        return "offtopic"
    if not bare:
        return "hello" if "👋" in t else "thanks" if re.search("[👍🙏👌❤🙂😊]", t) else "unclear"
    return "unclear" if unreadable(question) else None


# --- the four sections ------------------------------------------------------------------------------------------------
HEAD = {"zh": ("答案", "說明", "出處", "下一步"), "en": ("Answer", "Details", "Sources", "Next step")}
PARTS = ("answer", "notes", "sources", "next")
CANNOT = {"zh": "目前無法確認：", "en": "Cannot be confirmed yet: "}
CONTACT = {"zh": {"phone": "電話", "email": "信箱", "hours": "服務時間", "reply_time": "回覆時間"},
           "en": {"phone": "Phone", "email": "E-mail", "hours": "Service hours", "reply_time": "Reply time"}}
SAFETY = {"zh": "請先斷電，人員離開設備，並立即通知現場負責人。無法安全斷電時，請直接離開。",
          "en": "Switch off the power, move everyone away from the equipment and tell the person in charge on site now. "
                "If the power cannot be switched off safely, leave at once."}
TICKET = {"zh": "需要工程人員確認時，請按「轉人工」建立工單。", "en": "To ask an engineer, press 轉人工 and create a ticket (建立工單)."}
FORM = {"zh": "請填寫下方表單並按「建立工單」。", "en": "Fill in the form below and press 建立工單 (create ticket)."}
ASK = {"zh": ["請直接輸入產品型號與要查的項目。"], "en": ["Type the product model and what you want to look up."]}
EXAMPLES = {"zh": ["BVP-F190CE 主電源的電壓範圍是多少？", "EVDR 的 ALM 燈閃 5 次代表什麼？", "DEV 的 CN7 第 13 腳是幾伏輸出？"],
            "en": ["What is the maximum output current of the OMS2C-N015RE?", "What does 5 blinks of the EVDR ALM LED mean?",
                   "How do I reset an alarm using the DEV ALM-RST input?"]}
FRONT = {  # kind -> (答案, 下一步)
    "hello": {"zh": ("您好，這裡是 Dexmart 技術支援助理，由系統自動回覆。可以查詢產品手冊中的規格、參數、警報、腳位與通訊設定。",
                     ["請直接輸入問題，例如：" + "／".join(EXAMPLES["zh"]), TICKET["zh"]]),
              "en": ("Hello, this is the Dexmart technical support assistant (automatic replies). I look up specifications, parameters, "
                     "alarms, pins and communication settings in the product manuals.",
                     ["Type your question, for example: " + " / ".join(EXAMPLES["en"]), TICKET["en"]])},
    "thanks": {"zh": ("好的，感謝您的詢問。", ["還有其他問題，請直接輸入。"]),
               "en": ("Thank you for contacting us.", ["If you have another question, just type it."])},
    "human": {"zh": ("可以，請建立工單，由工程人員為您處理。", [FORM["zh"]]),
              "en": ("Yes. Create a ticket and an engineer will take it from there.", [FORM["en"]])},
    "sales": {"zh": ("可以，請建立工單，由業務人員為您處理。", [FORM["zh"]]),
              "en": ("Yes. Create a ticket and our sales team will take it from there.", [FORM["en"]])},
    "danger": {"zh": (SAFETY["zh"], ["人員安全後，" + FORM["zh"]]),
               "en": (SAFETY["en"], ["Once everyone is safe: " + FORM["en"]])},
    "offtopic": {"zh": ("這個問題不在服務範圍內。這裡只查詢 Dexmart 產品的手冊內容。", ASK["zh"]),
                 "en": ("This is outside what I can help with. I only look up the manuals of Dexmart products.", ASK["en"])},
    "unclear": {"zh": ("目前無法確認：看不出要查詢的內容。", ["請用一句話輸入產品型號與要查的項目，例如：" + EXAMPLES["zh"][0]]),
                "en": ("Cannot be confirmed yet: I could not read the question.",
                       ["Type the product model and what you want to look up in one sentence, for example: " + EXAMPLES["en"][0]])}}
NEXT = {"hello": "desk", "thanks": "desk", "human": "handoff", "danger": "handoff", "sales": "business", "offtopic": "desk", "unclear": "desk",
        "confirmed": "desk"}
TROUBLE = {"rejected_busy": ("系統忙碌中", "the system is busy"), "rejected_rate": ("提問次數過多", "too many questions in a short time"),
           "refused_guard": ("服務暫停", "the service is paused"), "error_llm": ("回答服務暫時無法連線", "the answering service cannot be reached"),
           "error_timeout": ("回答逾時", "the answer took too long"), "error_internal": ("系統錯誤", "a system error"),
           "WorkerUnavailable": ("系統啟動中", "the system is starting")}
RETRY = {"zh": "請稍後按「重試」再問一次。", "en": "Try again in a moment (重試)."}
PREPARE = {"zh": "請先準備：產品型號、警報碼或燈號、現象與發生時機、接線方式。",
           "en": "Please have ready: the product model, the alarm code or LED pattern, what happens and when, and how it is wired."}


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
                     ([("・可選型號：" if lg == "zh" else "・Models: ") + ("、" if lg == "zh" else ", ").join(options)] if options else [])}
    head = "【{}】" if lg == "zh" else "[{}]"
    text = "\n\n".join(head.format(h) + "\n" + "\n".join(lines[p]) for p, h in zip(PARTS, HEAD[lg]) if lines[p])
    return {"desk": kind, "lang": lg, "sections": sec, "text": text, "options": list(options)}


def _contact(contact: dict | None, lg: str) -> list[str]:
    return [f"{CONTACT[lg][k]}{'：' if lg == 'zh' else ': '}{contact[k]}" for k in CONTACT[lg] if (contact or {}).get(k)]


def front_reply(kind: str, question: str, contact: dict | None = None, state: dict | None = None) -> dict:
    """The whole reply to a turn front() took, in the engine's reply form. The open question of an ask-back is kept."""
    lg = lang(question)
    if kind == "confirmed":
        fact = confirmed(question)[0]
        out = packed(kind, lg, [{"text": fact[lg], "refs": [1]}], sources=[_confirmed_source(fact, 1, lg)],
                     nxt=["要查其他型號或項目，請直接輸入。" if lg == "zh" else "To look up another model or item, just type it."])
    else:
        answer, nxt = FRONT[kind][lg]
        notes = _contact(contact, lg) if kind in ("human", "sales", "danger") else []
        out = packed(kind, lg, [answer], notes, nxt=nxt)
    keep = {"state": state} if kind in ("hello", "offtopic", "unclear") and (state or {}).get("pending") else {}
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
    for named in ((reply.get("state") or {}).get("candidates") or [], list((trace.get("s1") or {}).get("groups") or {})):
        got = [x for c in named if (x := re.sub(r"\s*(?:系列|series)?\s*(?:（.*）|\(.*\))?$", "", c)) in known]
        if len(got := list(dict.fromkeys(got))) > 1:
            return got
    return [n for k, n in _products().items() if k not in PROTOCOLS]


def _page(pages: list, lg: str) -> str:
    span = str(pages[0]) if pages[0] == pages[-1] else f"{pages[0]}–{pages[-1]}"
    return f"第 {span} 頁" if lg == "zh" else f"p. {span}"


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
        if line := text[pos:end]:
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


def searched(reply: dict, lg: str) -> str:
    trace = reply.get("trace") or {}
    names = [_products()[f] for f in trace.get("route") or [] if f in _products()]
    if lg == "zh":
        return f"已查詢 {'、'.join(names)} 手冊" if names else "已查詢所有產品的手冊" if trace.get("searched") else "已查詢現有手冊"
    return f"I checked the {', '.join(names)} manuals" if names else "I checked the manuals of all products" if trace.get("searched") else "I checked our manuals"


def layout(reply: dict, question: str) -> dict:
    """The engine's reply in four sections: keys to add to it. A confirmed fact the question also asks for is one more note."""
    out = _layout(reply, question)
    if not (got := confirmed(question)):
        return out
    s, lg = out["sections"], out["lang"]
    return packed(out["desk"], lg, s["answer"], [*s["notes"], {"text": got[0][lg], "item": None}],
                  [*s["sources"], _confirmed_source(got[0], len(s["sources"]) + 1, lg)], s["next"], out["options"])


def _layout(reply: dict, question: str) -> dict:
    lg, zh = lang(question), lang(question) == "zh"
    status, text = reply.get("status"), reply.get("reply") or ""
    nxt = (reply.get("flow") or {}).get("next")
    if status == "answer" and reply.get("route") == "business":
        return packed("sales", lg, [text], nxt=["請按「轉人工」建立工單，由業務人員回覆。" if zh else
                                               "Press 轉人工 and create a ticket (建立工單) for our sales team."])
    if status == "answer":
        got = split(reply, lg)
        if got is None:  # another layout (the reasoning entry): the reply whole, its own citations inside
            got = [text], [], []
        more = (["若您使用其他型號，請直接輸入型號。"] if zh else ["If you use another model, type it."]) \
            if (reply.get("state") or {}).get("inferred") else \
            (["要查其他型號或項目，請直接輸入。"] if zh else ["To look up another model or item, just type it."])
        return packed("answer", lg, *got, more + ([TICKET[lg]] if nxt in ("handoff", "business") else []))
    if reply.get("route") == "hr_handoff":
        head, notes, sources = tables(reply)
        if head.endswith(HANDED[lg]):
            head = head[:-len(HANDED[lg])]
        return packed("highrisk", lg, [CANNOT[lg] + head], notes, sources,
                      ["請按「轉人工」建立工單，由工程人員確認。" if zh else "Press 轉人工 and create a ticket (建立工單); an engineer will confirm it."])
    if status == "clarify":
        why = (("各產品的手冊內容不同，需要先知道您使用的型號。" if zh else "the manuals differ by product, so I need to know your model first.")
               if text in CLARIFY.values() else text)
        return packed("model", lg, [CANNOT[lg] + why], nxt=["請點選或輸入型號。" if zh else "Select or type your model."], options=options(reply))
    if text not in ABSTAIN.values():  # a non-answer with its own reason
        return packed("engineer", lg, [CANNOT[lg] + text], nxt=[TICKET[lg]])
    if nxt in ("handoff", "selection", "sizing", "diagnosis"):
        return packed("engineer", lg, [CANNOT[lg] + (searched(reply, lg) + ("，沒有直接的答案，需要工程人員判斷。" if zh else
                                                                         "; they give no direct answer, so an engineer has to judge it."))],
                      nxt=[PREPARE[lg], TICKET[lg]])
    return packed("notfound", lg, [CANNOT[lg] + (searched(reply, lg) + ("，沒有找到這一題的答案。" if zh else " and did not find the answer."))],
                  nxt=["請補充產品型號、參數編號或現象，再問一次。" if zh else
                       "Add the product model, the parameter number or what happens, and ask again.", TICKET[lg]])
