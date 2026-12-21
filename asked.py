"""How a customer's question is read when it is matched: one place for spellings the manuals do not use.

names(question): spellings of characters and products. reading(question): names, then parameter and object numbers.
Both return text for matching only (routes, lookup keys, BM25 terms). The model, the vectors, the reranker, the stored
replays and the log get the question as typed; the manuals' text never passes through here. A question already written as
the manuals write it comes back unchanged. Each rule is one function, applied in the order written here."""
from __future__ import annotations

import functools
import json
import re
from typing import NamedTuple

NAMES: list = []
NUMBERS: list = []


@functools.lru_cache(maxsize=4096)
def names(question: str) -> str:
    for rule in NAMES:
        question = rule(question)
    return question


@functools.lru_cache(maxsize=4096)
def reading(question: str) -> str:
    question = names(question)
    for rule in NUMBERS:
        question = rule(question)
    return question


def keys(question: str) -> list[str]:
    """The parameter numbers, objects and codes the question names, as lookup_v3.keys writes them."""
    import lookup_v3
    return lookup_v3.keys(reading(question), to=False)


# --- the language the customer asks for ---
_ENGLISH, _CHINESE = r"英文|英語|英语|English", r"(?:繁體|繁体|正體|簡體|简体)?中文|(?:(?:Traditional|Simplified)\s+)?Chinese"
_LANGUAGE = rf"(?:(?P<en>{_ENGLISH})|(?P<zh>{_CHINESE}))"
_REPLY = r"(?:回答|回覆|回复|答覆|作答)"
_TELL = rf"(?:{_REPLY}|說明(?!書)|说明(?!书)|解釋|解释|介紹|介绍|告訴|告诉|講|列出)"
_POLITE = r"(?:請|请|麻煩|麻烦|幫我|帮我|(?:你|您)?(?:可以|可否|能否|能不能|能))*"
_THANKS = r"(?:\s*(?:please|thanks|謝謝|谢谢|即可|就好|就可以了?))?"
_STARTS, _ENDS = r"(?:^|(?<=[\s,，。?？!！;；:：(（]))", r"(?=\s*(?:$|[)）,，。.?？!！;；]))"
_ASKED_FOR = [re.compile(x, re.I) for x in (
    rf"{_POLITE}\s*(?:改用|使用|用|以)\s*{_LANGUAGE}\s*(?:來|来|再)?\s*{_TELL}(?:我|一下|一次|嗎|吗)*{_THANKS}",  # 請用英文回答
    rf"(?:{_STARTS}|請|请|麻煩|麻烦)(?:改用|用|以)\s*{_LANGUAGE}{_THANKS}{_ENDS}",  # …，用英文
    rf"(?:{_STARTS}|請|请){_LANGUAGE}\s*{_REPLY}(?:我|一下)*{_THANKS}(?:{_ENDS}|(?=\s))",  # 英文回答
    rf"(?:{_STARTS}(?:請|请|麻煩|麻烦|幫我|帮我)+)\s*{_LANGUAGE}\s*{_TELL}(?:我|一下)*",  # 麻煩英文說明 …
    rf"(?:^|(?<=[,，。?？!！;；]))\s*(?:請|请|麻煩|麻烦|幫我|帮我)*(?:翻譯?|翻译?|譯|译)(?:成|為|为)\s*{_LANGUAGE}{_THANKS}(?=\s*[。.!！]*\s*$)",  # …？翻成英文
    rf"^\s*{_LANGUAGE}\s*[:：,，](?=\s*\S)",  # 英文：…
    rf"(?:(?:please|kindly|can you|could you)\s+)*\b(?:answer|reply|respond|explain|tell me|write)(?:\s+(?:me|it|this|that|back))?"
    rf"\s+in\s+{_LANGUAGE}(?:\s*please)?",
    rf"{_STARTS}in\s+{_LANGUAGE}(?:\s*please)?(?=\s*(?:$|[)）,，。.?？!！;；]))",
    rf"^\s*{_LANGUAGE}{_THANKS}\s*[。.!！]*\s*$",  # the whole turn, after an answer
    rf"(?:(?<=[\s,，。?？!！;；])|[(（]\s*){_LANGUAGE}{_THANKS}\s*[)）]?\s*[。.!！]*\s*$")]  # … 英文
# before the language's name: the language of a manual, a screen or a word, not of the reply
_LANGUAGE_OF = re.compile(
    r"(?:手冊|手册|說明書|说明书|規格書|规格书|型錄|型录|文件|資料|资料|檔案|版本?|介面|界面|語言|语言|語系|名稱|名称|標籤|标签|面板|螢幕|有|是|支援|支持|顯示|显示|切換|切换|"
    r"成|為|为|和|跟|與|与|或|還是|英文|中文|的|翻譯|翻译|叫|"
    r"\b(?:manuals?|documents?|datasheets?|catalogs?|versions?|available|written|printed|display(?:ed)?|screen|shown|labels?|labell?ed|menu|software|interface|language|"
    r"names?|text|messages?|it|that|this|one|come|called|said|read|supports?|translated|is|are|the|and|or|to|in|into|from|not|English|Chinese))"
    r"[\s,，、/／(（]*$", re.I)


@functools.lru_cache(maxsize=4096)
def language(question: str) -> tuple[str | None, str]:
    """(the language the customer asks the reply in, or None; the question without those words). A language that belongs
    to a manual, a screen or a word (英文手冊第幾頁, 過電流的英文) is no request."""
    for rx in _ASKED_FOR:
        for m in rx.finditer(question):
            before = question[:m.start()]
            if _LANGUAGE_OF.search(before):
                continue
            rest = " ".join(x for x in (before.rstrip(" ,，;；(（　"), question[m.end():].lstrip(" ,，。.;；:：?？!！)）　")) if x)
            return ("en" if m["en"] else "zh"), rest
    return None, question


def plain(question: str) -> str:
    """The question without the words that ask for a language: what is searched and what the models read."""
    return language(question)[1] or question


# --- shared by the rules below ---
# a number followed by one of these is a quantity, not a parameter or an object
_LONG_UNIT = r"(?:rpm|r/min|k?hz|[kmu]s(?:ec)?|sec|ma|m?v(?:dc|ac)|mv|kw|mm|n[·.]?m|k?bps|kbit|bits?|pulses?|ppr|counts?)(?![A-Za-z])|°c|℃|%|度(?!數)"
_SHORT_UNIT = r"[avwsm](?![A-Za-z])"
_QUANTITY = (rf"(?!\s*(?:{_LONG_UNIT}|{_SHORT_UNIT}|個(?!別|人)|筆|次(?!數)|組(?!別|態|合)|台|顆|條(?!件)|秒(?!數)|分鐘|小時|天|月|年|頁(?!面)|腳(?!位)|"
             r"版(?!本)|伏|安(?!全|裝|排)|瓦|公尺|轉(?!速|矩|向|換|成|子|人)))")
_DASH = "\\-‐‑‒–—―−﹣－_＿"  # what stands for a hyphen
_WIDE = {c + 0xFEE0: c for c in (*range(0x30, 0x3A), *range(0x41, 0x5B), *range(0x61, 0x7B))} | {0x3000: 0x20}


@NAMES.append
def _wide(q: str) -> str:
    return q.translate(_WIDE)


@functools.cache
def _printed() -> dict[str, frozenset[str]]:
    """Every key of the lookup table -> the product families whose manuals print it."""
    import lookup_v3
    out: dict[str, set] = {}
    for r in lookup_v3.load():
        for k in r["key"]:
            out.setdefault(k, set()).add(r["product"])
    return {k: frozenset(v) for k, v in out.items()}


@functools.cache
def _products() -> dict:
    import retrieve
    return json.loads(retrieve.REGISTRY.read_text("utf-8"))["products"]


@functools.cache
def _router():
    import retrieve
    return retrieve.Analyzer(retrieve.DEFAULT)


# --- item 14: other dashes, joined digits ---
_SPLIT_PARAM = re.compile(rf"(?<![0-9.{_DASH}/年])(\d{{2}})[{_DASH}](\d{{2}})(?![0-9]|[{_DASH}/.][0-9])" + _QUANTITY, re.I)
_JOINED_PARAM = re.compile(r"((?:參數|参数|\bparam(?:eter)?s?)\s*(?:編號|编号|號碼|no\.?|number)?\s*[:：#]?\s*|(?<![A-Za-z0-9])P)"
                           r"(\d{2})(\d{2})(?![0-9A-Za-z.\-_:：])" + _QUANTITY, re.I)
_JOINED_BEFORE = re.compile(r"(?<![0-9A-Za-z.\-_:：/])(\d{2})(\d{2})(?=\s*(?:號|号|這個|这个)?\s*(?:參數|参数|parameter\b))", re.I)


_QUANTITY_RANGE = re.compile(rf"(?<!參數)(?<!參數 )(?<![0-9.\-])(\d{{2}})-(\d{{2}})(?=\s*(?:{_LONG_UNIT})|{_SHORT_UNIT})", re.I)  # 04-20mA


@NUMBERS.append
def _parameters(q: str) -> str:
    """04_01 and 04–01 are 04-01 when the table has that parameter; 0401 only next to the word parameter, and only when
    a manual of the products the question names (of any product when it names none) prints 04-01."""
    import retrieve
    import scope
    q = _QUANTITY_RANGE.sub(r"\1~\2", q)
    q = _SPLIT_PARAM.sub(lambda m: f"{m[1]}-{m[2]}" if f"{m[1]}-{m[2]}" in _printed() else m[0], q)
    if not (_JOINED_PARAM.search(q) or _JOINED_BEFORE.search(q)):
        return q
    named = {p for p in _router().route(q) if p not in scope.PROTOCOL_FAMILIES}

    def known(a: str, b: str) -> bool:
        fams = _printed().get(f"{a}-{b}", frozenset())
        return bool(fams & named if named else fams)

    q = _JOINED_PARAM.sub(lambda m: f"{m[1]} {m[2]}-{m[3]}" if known(m[2], m[3]) else m[0], q)
    return _JOINED_BEFORE.sub(lambda m: f"{m[1]}-{m[2]}" if known(m[1], m[2]) else m[0], q)


# --- item 10: 0X6040, and 6040 next to a word that says it is an object ---
_BIG_X = re.compile(r"(?<![0-9A-Za-z])0X(?=[0-9A-Fa-f]{1,4}(?![0-9A-Za-z]))")
_NUMBER = r"(?<![0-9A-Za-z.\-])([0-9][0-9A-Fa-f]{3})(?![0-9A-Za-z.\-]|\s*[0-9A-Fa-f]{4}(?![0-9A-Za-z]))" + _QUANTITY
_OBJECT_WORD = r"(?:物件|\bobject|(?<!sub-)(?<!sub)(?<!sub )\bindex|(?<!子)索引)"
_PROTOCOL_WORD = r"(?:canopen|can open|cia ?402|ds402|\bsdo|\bpdo)"
_AFTER_OBJECT = re.compile(rf"({_OBJECT_WORD}\s*(?:字典|編號)?\s*[:：]?\s*)" + _NUMBER, re.I)
_BEFORE_OBJECT = re.compile(_NUMBER + r"(?=\s*(?:這個|号|號)?\s*(?:物件|object\b))", re.I)
_AFTER_PROTOCOL = re.compile(rf"({_PROTOCOL_WORD}\s*(?:的|讀取?|读取?|read)?\s*)" + _NUMBER, re.I)
_NEXT_OBJECT = re.compile(r"([0-9A-Fa-f]{4}h\s*(?:和|與|跟|及|、|,|/|and|or)\s*)" + _NUMBER, re.I)


@NUMBERS.append
def _objects(q: str) -> str:
    """The object must be in the table. After a protocol's name alone, a round number, a year or a parameter's digits
    (1000, 2026, 0401) can be something else and stays as typed, unless a sub-index follows (1400:03)."""
    q = _BIG_X.sub("0x", q)
    known = lambda n: f"{n.upper()}h" in _printed()  # noqa: E731

    def clear(m: re.Match) -> bool:
        n, sub = m[2], re.match(r"[:：][0-9A-Fa-f]{2}(?![0-9])", m.string[m.end():])
        plain = n.isdigit() and (int(n) % 100 == 0 or 1900 <= int(n) <= 2100 or f"{n[:2]}-{n[2:]}" in _printed())
        return known(n) and (bool(sub) or not plain)

    q = _AFTER_OBJECT.sub(lambda m: f"{m[1]}{m[2]}h" if known(m[2]) else m[0], q)
    q = _BEFORE_OBJECT.sub(lambda m: f"{m[1]}h" if known(m[1]) else m[0], q)
    q = _AFTER_PROTOCOL.sub(lambda m: f"{m[1]}{m[2]}h" if clear(m) else m[0], q)
    return _NEXT_OBJECT.sub(lambda m: f"{m[1]}{m[2]}h" if clear(m) else m[0], q)


# --- item 12: 1400h:03h, 1400h:0x03, 1400h sub 03h ---
_OBJECT = r"(?<![0-9A-Za-z])((?:0x[0-9A-Fa-f]{4}|[0-9A-Fa-f]{4}[hH]))"
_SUB_COLON = re.compile(_OBJECT + r"(?:\s*[:：]\s*(?:0x([0-9A-Fa-f]{1,2})h?|([0-9A-Fa-f]{1,2})h)|[:：]([0-9A-Fa-f]{2}))(?![0-9A-Za-z])", re.I)
_SUB_WORD = re.compile(r"(?:\bsub[- ]?(?:index|idx)|(?<=[0-9A-Fa-f]h )sub|子索引)\s*[:：]?\s*(?:0x([0-9A-Fa-f]{1,2})h?|([0-9A-Fa-f]{2})h?)(?![0-9A-Za-z])", re.I)


@NUMBERS.append
def _sub_index(q: str) -> str:
    q = _SUB_COLON.sub(lambda m: f"{m[1]} sub-index {(m[2] or m[3] or m[4]).upper().zfill(2)}h", q)
    return _SUB_WORD.sub(lambda m: f"sub-index {(m[1] or m[2]).upper().zfill(2)}h", q)


# --- item 15: CiA 402 next to Chinese, CAN-open ---
@functools.cache
def _spaced() -> tuple[tuple[re.Pattern, str], ...]:
    """Registry aliases of two words: also written with - or _ between them, or, before digits, with any space next to
    Chinese ('問CiA 402怎'); read as the alias without the space when the registry has it."""
    aliases = [a for v in _products().values() for a in v["aliases"]]
    joined = {a.casefold(): a for a in aliases if " " not in a}
    out = []
    for a in aliases:
        m = re.fullmatch(r"([A-Za-z]+) ([A-Za-z]+|\d+)", a)
        if m:
            gap = rf"[\s{_DASH}]+" if m[2].isdigit() else rf"[{_DASH}]"
            out.append((re.compile(rf"(?<![0-9A-Za-z]){m[1]}{gap}{m[2]}(?![0-9A-Za-z])", re.I), joined.get((m[1] + m[2]).casefold(), a)))
    return tuple(out)


@NAMES.append
def _protocols(q: str) -> str:
    for rx, alias in _spaced():
        q = rx.sub(alias, q)
    return q


# --- item 17: can, the bus ---
_CAN = re.compile(r"(?<![A-Za-z])CAN(?:open)?(?![A-Za-z])")  # in capitals it is the bus
_CAN_BUS = re.compile(r"(?<![A-Za-z])can\s*(?:bus\b|fd\b|network|communication|interface|protocol|匯流排|总线|總線|通訊|通讯|網路|介面)"
                      r"|\b(?:over|via|through)\s+(?:a\s+|the\s+)?can(?![A-Za-z'’])"
                      r"|(?<![A-Za-z])can(?=\s*(?:[?？。.!,，]?\s*$|[\u3400-\u9fff]))"  # nothing to do after it: not the verb
                      r"|(?<![A-Za-z])can(?=\s+(?:0x)?[0-9A-Fa-f]{4}h?(?![0-9A-Za-z])(?!.*[A-Za-z]{2}))", re.I)


def can_bus(question: str) -> bool:
    """Whether the question writes CAN, the bus. In small letters only where the English verb cannot stand."""
    q = names(question)
    return bool(_CAN.search(q) or _CAN_BUS.search(q))


# --- a word with two readings: how fast, which voltage, how much current ---
class Reading(NamedTuple):
    key: str
    clue: re.Pattern | None  # said about something else in the sentence, it picks this reading
    named: re.Pattern  # the question already says it means this one
    terms: str  # the manuals' words for it, added to the search


_AMOUNT = r"多少|幾|几|多[大高]|範圍|范围|上限|\bwhat\b|\bhow (?:much|many|high)\b|\brange\b"
_VOLTAGE = r"(?:電壓|电压|\bvoltage\b)"
_CURRENT = r"(?:電流|电流|轉矩|转矩|扭矩|扭力|\btorque\b|\bcurrent\b(?!\s+(?!of\b|for\b|is\b|do|can\b|on\b|from\b|at\b)[a-z]))"


# the bus is how the drive is run, not what is asked about: 用 RS485 控制, 透過 CAN 下速度命令
_RUN_BY = re.compile(r"控制(?!器)|命令|指令|操作|設定|设定|運轉|运转|驅動(?!器)|透過|通过|經由|经由|藉由|走|(?:用|以)\s*(?=CAN|RS|UART|USB|Modbus|EtherCAT|通訊|通信)|"
                     r"\b(?:control\w*|command\w*|operat\w+|driven?|via|over|through|using)\b(?!\s+(?:is|are)\b)", re.I)


def _how_much(word: str) -> str:
    """The amount is asked beside the word, not of another item of the sentence."""
    return rf"{word}[^，,。;；?？]{{0,12}}?(?:{_AMOUNT})|(?:{_AMOUNT})[^，,。;；?？]{{0,12}}?{word}"


_WIRE = r"(?<![A-Za-z])(?:RS[ -]?(?:485|422|232)|UART|USB|Modbus|EtherCAT)(?![A-Za-z])"
_rx = functools.partial(re.compile, flags=re.I)
# (what is asked, what makes it another question, the two readings)
_TWO_READINGS = (
    (_rx(r"多快|最快|\bhow fast\b|最[高大]速|速[度率](?:上限|最[高大])?(?:是|有|可以?到|能到|可達)?多少|\b(?:max(?:imum)?|top|highest) speed\b"),
     _rx(r"回應|回应|反應|反应|會回|更新|週期|周期|脈|脉|頻率|频率|加速|減速|减速|模式|編碼|歸原|\b(?:respon\w+|repl\w+|refresh|update|cycle|pulse|mode|accelerat\w+|profile)\b"),
     (Reading("motor speed", None, _rx(r"馬達|马达|電機|电机|轉|转|軸|轴|\b(?:rpm|motor|shaft|axis)\b|r/min|\brun (?:this|the|my) drive"), "馬達最高轉速 motor speed rpm"),
      Reading("bus speed", _rx(_WIRE + r"|通訊|通讯|通信|匯流排|总线|\b(?:bus|communication)\b"),
              _rx(r"鮑率|鲍率|波特率|(?:通訊|通讯|通信|傳輸|传输)速|\bbaud|\bbit ?rate|[kM]?bps"), "通訊速率 鮑率 baud rate BaudRate bps"))),
    (_rx(_how_much(_VOLTAGE) + r"|幾\s*伏|多少\s*伏|(?:幾|多少)\s*V(?![A-Za-z])"),
     _rx(r"保護|保护|警報|警报|報警|低電壓|過電壓|過壓|欠壓|高於|低於|超過|輸出|输出|類比|模擬|虛擬|回報|單位|模式|參數|参数|腳|針|端子|編碼器|霍爾|煞車|剎車|"
         r"\b(?:alarm|fault|protect\w*|over|under|outputs?|analog|virtual|unit|mode|parameter|pins?|terminals?|encoder|hall|brake|PWM|duty|STO\d?|CN\d+)\b|A\dX?(?![A-Za-z0-9])"),
     (Reading("supply voltage", None, _rx(r"電源|电源|供電|供电|主電|電池|母線|額定|\b(?:supply|power|battery|bus|DC[- ]?link|rated)\b"), "電源電壓 supply voltage"),
      Reading("signal voltage", _rx(r"(?<![A-Za-z])(?:I/?O|D[IO]|GPIO|[XY]H?\d+|TTL)(?![A-Za-z])|數位|数字|輸入點|接點|\bdigital\b|" + _WIRE),
              _rx(r"訊號|信號|信号|邏輯|\b(?:signal|logic|level)\b"), "輸入訊號電壓 數位輸入 signal voltage digital input"))),
    (_rx(_how_much(_CURRENT)),
     _rx(r"保護|保护|警報|警报|報警|燈|灯|閃|過電流|過載|限制|保險|煞車|剎車|抱閘|參數|参数|設定|設多少|單位|模式|回生|校正|消耗|待機|訊號|範圍|腳|針|常數|斜率|實際|輸入|"
         r"\b(?:alarm|fault|LED|blink\w*|protect\w*|over\w*|limits?|fuse|brake|parameter|set(?:ting)?|unit|mode|regenerat\w+|calibrat\w+|standby|consum\w+|pins?|CN\d+|constant|actual|inputs?|IO)\b"),
     (Reading("rated", _rx(r"長時間|一直|持續|整天|連續運轉|\b(?:continuously|all day|long time)\b"), _rx(r"額定|额定|連續(?!運轉)|\b(?:rated|nominal|continuous)\b"),
              "額定 連續 rated continuous"),
      Reading("peak", _rx(r"瞬間|短時間|幾秒|起動|啟動|加速|\b(?:burst|momentar\w+|short time|start-?up|accelerat\w+)\b"),
              _rx(r"峰值|最大|最高|瞬時|\b(?:peak|max(?:imum)?|highest)\b"), "峰值 最大 peak maximum"))),
)


@functools.lru_cache(maxsize=4096)
def meant(question: str) -> tuple[Reading, ...]:
    """The readings to look up when a word of the question has two: the one another word of the sentence picks (CAN: the
    bus, not the motor), both when none or each does. Empty when the question says which it means, or names a number."""
    if later := about(question):  # a follow-up: the question before it counts only for a clue the turn gives (那 RS485 呢)
        whole = meant(f"{later[1]} {later[0]}")
        return meant(later[0]) or tuple(r for r in whole if len(whole) == 1 and r.clue and (r.clue.search(later[0]) or can_bus(later[0])))
    q = names(plain(question))
    for asks, other, readings in _TWO_READINGS:
        if asks.search(q) and not other.search(q) and not any(r.named.search(q) for r in readings) and not keys(q):
            picked = tuple(r for r in readings if r.clue and (r.clue.search(q) or r.key == "bus speed" and can_bus(q)))
            return picked if len(picked) == 1 and not (picked[0].key == "bus speed" and _RUN_BY.search(q)) else readings
    return ()


def searched(question: str) -> str:
    """The text the lanes and the reranker get: the question without a language request, with the manuals' words for a
    word that has two readings."""
    return " ".join([plain(question), *(r.terms for r in meant(question))])


# --- item 5: D-EV is DEV, not EV; D EV can be either ---
@functools.cache
def _split_names() -> tuple[tuple[re.Pattern, re.Pattern, str, str], ...]:
    """Registry names that end in another product's name (DEV, EV): (written with a hyphen, with a space, long, short).
    3-D EV is neither."""
    of = {a.casefold(): (k, a) for k, v in _products().items() for a in v["aliases"]}
    out = []
    for low, (product, alias) in of.items():
        for i in range(1, len(low)):
            if low[i:] in of and of[low[i:]][0] != product:
                out.append((*(re.compile(rf"(?<![0-9A-Za-z])(?<![0-9]-){re.escape(low[:i])}{gap}{re.escape(low[i:])}(?![0-9A-Za-z])", re.I)
                              for gap in (rf"[{_DASH}]", r"\s+")), alias, of[low[i:]][1]))
    return tuple(out)


def _named_elsewhere(q: str, spaced: re.Pattern, *aliases: str) -> list[str]:
    """Which of the two names the question also writes on its own, as after an ask-back (EV D EV 04-01)."""
    rest = spaced.sub(" ", q)
    return [a for a in aliases if re.search(rf"(?<![0-9A-Za-z]){re.escape(a)}(?![0-9A-Za-z])", rest, re.I)]


def either(question: str) -> tuple[str, ...]:
    """The two names a question may mean by D EV, when nothing else in it says which; else empty."""
    q = question.translate(_WIDE)
    return next(((long, short) for _, spaced, long, short in _split_names()
                 if spaced.search(q) and not _named_elsewhere(q, spaced, long, short)), ())


@NAMES.append
def _long_names(q: str) -> str:
    for dashed, spaced, long, short in _split_names():
        q = dashed.sub(long, q)
        if spaced.search(q):
            q = spaced.sub("／".join(_named_elsewhere(q, spaced, long, short) or (long, short)), q)
    return q


# --- item 16: a whole new question while another one waits for the model ---
_SWITCH = re.compile(r"改問|改问|另外問|換個問題|換一題|忽略(?:上|前|剛)[^，,。]*|不管(?:上|前|剛)[^，,。]*|另一個問題|"
                     r"\b(?:new|another|different) question\b|\bignore (?:the |my )?(?:last|previous)(?: question| one)?", re.I)
_ASKS = re.compile(r"多[少大久長高快重遠]|還是|何|什麼|什么|怎麼|怎么|如何|嗎|吗|哪|幾|是否|查|\b(?:what|how|which|where|when|why|does|is|are|can)\b", re.I)
# words that ask about the pending question, or fill a reply to it; what is left is the subject of a new one
_NOT_SUBJECT = re.compile(
    r"不清楚|不確定|不知道|不然|沒錯|多[少大久長高快重遠]|還是|什麼|什么|怎麼|怎么|如何|哪裡|哪個|哪一|哪|幾|嗎|吗|是否|有沒有|有没有|差別|不同|應該|可能|好像|查看|看|查|請問|请问|告訴我|"
    r"預設值?|默认值?|參考值|數值|值|範圍|单位|單位|意思|位址|參數|物件|型號|韌體|版本|設定|設|這個|那個|這|那|此|它|我們|我|你|您|說|呢|吧|啊|的|是|為|在|有|用|還|也|要|會|可以|"
    r"\b(?:what|how|which|where|when|why|does|do|is|are|can|the|a|an|of|for|in|on|it|its|this|that|about|i|we|you|my|our|use|using|have|"
    r"default|value|range|unit|meaning|mean|address|parameter|object|sub-?index|model|series|drive|driver|and|or|please|tell|me|to|with)\b", re.I)
# what a customer looks up: with a model in the turn, only one of these the pending question does not have is a new item
_ITEM = re.compile(
    r"電壓|電源|電流|功率|轉速|轉矩|扭矩|扭力|鮑率|波特率|通訊|通信|接線|配線|接腳|腳位|針腳|第 ?\d+ ?腳|端子|接頭|連接器|警報|異常|故障|錯誤|保護|燈|閃|時間|頻率|溫度|濕度|"
    r"尺寸|重量|保險絲|煞車|剎車|編碼器|霍爾|站號|撥碼|終端電阻|模式|減速比|精度|解析度|增益|速度|位置|方向|訊號|信號|輸入|輸出|型號編碼|安裝|散熱|風扇|認證|防護|海拔|寄存器|暫存器|心跳|規格|電容|校正|校準|節點|狀態|功能|"
    r"\b(?:voltage|power|current|speed|torque|baud|wiring|pins?|pinout|terminals?|connector|alarm|error|fault|protection|led|blink\w*|time|frequency|temperature|"
    r"humidity|dimensions?|weight|fuse|brake|encoder|hall|station|dip|termination|mode|ratio|accuracy|resolution|gain|position|signals?|inputs?|outputs?|"
    r"mounting|cooling|fan|certification|altitude|register|heartbeat|rs-?485|modbus|ethercat|nmt|sdo|[rt]?pdo\d?|mapping|node|capacit\w+|calibration|heatsink|cn\d+|kp|kd)\b", re.I)
_THIS_ONE = re.compile(r"[^，,。？?；;]*?(?:那|這)(?:一)?(?:台|款|顆)")  # 直流電源那台: which one it is, not what is asked
_KIND = re.compile(r"直流|交流|(?:那|這)(?:一)?(?:台|款|顆)|舊款|新款|\b(?:AC|DC)\b", re.I)


def _own_subject(text: str, known: str) -> bool:
    """Whether the text has a word to look up that is not a product, a number, or in `known` (casefolded)."""
    import mvp_answer
    for a in sorted((a for v in _products().values() for a in v["aliases"]), key=len, reverse=True):
        text = re.sub(rf"(?<![A-Za-z0-9]){re.escape(a)}(?![A-Za-z0-9])", " ", text, flags=re.I)
    text = re.sub(r"\b[A-Z0-9]+[-.][A-Z0-9.-]+\b|\b\d[0-9A-Fa-f.]*h?\b|\b(?:M0X|OMSX)\b", " ", text)
    for part in re.split(r"[\W_]+", _NOT_SUBJECT.sub(" ", mvp_answer._FILLER.sub(" ", text))):
        for word in re.findall(r"[\u3400-\u9fff]{2,}|[A-Za-z]{3,}", part):
            if word.casefold() not in known:
                return True
    return False


def new_question(turn: str, pending: str) -> bool:
    """Whether the turn is a question of its own, not a reply to the ask-back on `pending`: it names another object or
    parameter than the pending one, or it asks (or says it changes the subject) and has a subject that is not a product,
    a number or a word of the pending question. A turn that names a model or a kind is the reply asked for unless it
    also has a new item to look up (_ITEM). In doubt it is a reply, joined as before the rule."""
    mine, theirs = set(keys(turn)), set(keys(pending))
    if mine and theirs and not mine & theirs:
        return True
    text, known = reading(turn), pending.casefold()
    switched, asks = _SWITCH.search(text), _ASKS.search(text)
    if not switched and (_KIND.search(text) or _router().route(text) or re.search(r"M0X|OMSX", text)):
        if mine:  # its own number, and the pending question has another subject
            return bool(asks and not theirs and _ITEM.search(pending))
        new = any(m[0].casefold() not in known for m in _ITEM.finditer(_THIS_ONE.sub(" ", text)))
        return new and bool(asks or theirs)
    if not switched and not asks:
        return False
    if switched and mine and not mine & theirs:
        return True
    return _own_subject(_SWITCH.sub(" ", text), known)


# --- a short follow-up: 那 pre-op 的碼呢, 那 EV 呢, what about ... ---
_LEAD = re.compile(r"^\s*(?:(?:and\s+|so\s+|then\s+)?(?:what|how)\s+about\s+(?:the\s+)?|and\s+(?:for\s+)?(?:the\s+)?|"
                   r"(?:那麼|那么|那(?!個|个|些|台|款|種|种|顆|颗|邊|边|裡|里|時|时|一))[\s,，]*)", re.I)
_THANKING = re.compile(r"^\s*(?:(?:ok(?:ay)?|好的?|了解|瞭解|謝謝|谢谢|感謝|收到|嗯|thanks?|thank you)(?=[\s,，。.!！那])[\s,，。.!！]*)+", re.I)
_CHANGE = re.compile(r"^\s*(?:換成|换成|換|换|改成|改用|如果是|如果用|若是|要是)\s*")
_TAIL = re.compile(r"呢\s*[?？。.!！~～]*\s*$")
_BEFORE = re.compile(r"^(.*?)\s*(?:（上一題：(.*)）|\(previous question: (.*)\))$", re.S)
_IN = {"en": "英文", "zh": "中文"}


def about(question: str) -> tuple[str, str] | None:
    """(the turn, the question before it) of a follow-up as follow_up writes it, else None."""
    m = _BEFORE.match(plain(question))
    return (m[1], m[2] or m[3]) if m else None


@functools.cache
def _models() -> re.Pattern:
    """A product or series name with the rest of its model code."""
    import scope
    reg = _products()
    out = {a for f, v in reg.items() if f not in scope.PROTOCOL_FAMILIES for a in v["aliases"]} | set(reg[scope.SHARED].get("product_chapters", {}))
    return re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(re.escape(a) for a in sorted(out, key=len, reverse=True)) + r")(?:-[A-Za-z0-9□]+)*(?![A-Za-z0-9])", re.I)


def _written(text: str) -> str | None:
    """zh or en by its script; None for a model, a number or a code alone."""
    if re.search(r"[\u3400-\u9fff]", text):
        return "zh"
    return "en" if re.search(r"[A-Za-z]{2,}", _models().sub(" ", text)) else None


LONGEST = 500  # characters the service takes in one question (deploy/config.py max_chars, demo/server.py)


def follow_up(turn: str, last: str) -> str | None:
    """The question a short turn asks when it leans on `last`, the customer's question before it in the same conversation;
    None when the turn is a question of its own, or when the two together are longer than the service takes. Another
    model: the same question about that model. Another item: the turn with the question before it beside it. A whole
    sentence about a new item (那保險絲要用多大) takes only the model along. Never the answer to `last`, and never a
    question further back."""
    import mvp_answer
    import scope
    wanted, text = language(turn)
    if not re.search(r"（以..回答）$", last):  # this function's own choice for `last`, not the customer's
        wanted = wanted or language(last)[0]
    last = plain(last)
    out = _joined(text.strip(), last, mvp_answer._FILLER, scope.PROTOCOL_FAMILIES) if text.strip() else last
    want = wanted or _written(text) or _written(last)
    if out is not None and want not in (None, _written(out)):
        out = f"{out}（{'請用' if wanted else '以'}{_IN[want]}回答）"
    return out if out is None or len(out) <= LONGEST else None


def _joined(turn: str, last: str, filler: re.Pattern, protocols) -> str | None:
    if len(turn) > (40 if _written(turn) == "zh" else 60):
        return None
    turn = _THANKING.sub("", turn)
    lead, tail = _LEAD.match(turn), _TAIL.search(turn)
    body = _TAIL.sub("", _CHANGE.sub("", turn[lead.end():] if lead else turn)).strip(" ,，?？。.!！")
    model, asks, mine = _models().search(body), _ASKS.search(body), set(keys(body))
    rest = filler.sub("", _models().sub(" ", body))
    if not body or not (tail or model and not rest or lead and (asks or mine or _ITEM.search(body) or re.search(r"[?？]\s*$", turn) or "about" in lead[0].lower())):
        return None
    route = _router().route
    new = _own_subject(body, last.casefold()) or bool(mine - set(keys(last)))
    old = [m[0] for m in _models().finditer(last)]
    if new and (model or set(route(body)) & set(protocols)):
        return None  # its own model or protocol, and its own subject
    if new and asks:
        if not lead:
            return None
        if any(m[0].casefold() not in last.casefold() for m in _ITEM.finditer(body)):
            return f"{old[0]} {turn}" if len({x.casefold() for x in old}) == 1 else None
    if model:
        was = set(route(last)) - set(protocols)
        if len(was) < 2:
            swapped = _models().sub(model[0], last) if old else f"{model[0]} {last}"
            if not (was - set(route(body))) & set(route(swapped)):
                if rest.casefold() in filler.sub("", last).casefold():
                    return swapped
                last = swapped
    if mine and not mine & (theirs := set(keys(last))) and len(theirs) == 1:  # another number: the old one's rows stay out
        written = reading(last)
        if (was := theirs.copy().pop()) in written:
            last = written.replace(was, next(iter(mine)) if len(mine) == 1 else "")
            if len(mine) == 1 and not re.sub(r"[\W_]", "", filler.sub("", reading(body).replace(*mine, ""))):
                return last
    root = about(last)
    last = root[1] if root else last
    return f"{turn}（上一題：{last}）" if _written(turn + last) == "zh" else f"{turn} (previous question: {last})"
