"""How a customer's question is read when it is matched: one place for spellings the manuals do not use.

names(question): spellings of characters and products. reading(question): names, then parameter and object numbers.
Both return text for matching only (routes, lookup keys, BM25 terms). The model, the vectors, the reranker, the stored
replays and the log get the question as typed; the manuals' text never passes through here. A question already written as
the manuals write it comes back unchanged. Each rule is one function, applied in the order written here.

spelling(question) is the exception: a product name mistyped in a question that names no product. DemoEngine.ask puts the
right name into the question before anything reads it, or asks which product is meant. likely(question): other words
mistyped, added to the search and told to the model."""
from __future__ import annotations

import collections
import functools
import itertools
import json
import re
import unicodedata
from pathlib import Path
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


def language_alone(turn: str) -> str | None:
    """The language a turn asks for that asks nothing else: English please, 可以用英文嗎, 用英文再說一次."""
    wanted, rest = language(re.sub(rf"^\s*{_POLITE}\s*[說说講讲]?|再?[說说講讲]一[次遍]|[嗎吗?？]", "", turn))
    return None if re.search(r"[^\W_]", rest) else wanted


_GREETING = frozenset("hi hey hello help ok okay yes no thx thanks bye please stop".split())


@functools.cache
def registry_names() -> frozenset[str]:
    """The product names of one word (read from the file: the web process loads no engine module)."""
    reg = json.loads((Path(__file__).resolve().parent / "corpus_v3" / "product_registry.json").read_text("utf-8"))["products"]
    return frozenset(a for v in reg.values() if v.get("kind") != "protocol" for a in v["aliases"] if a.isascii() and a.isalnum())


def codes_only(text: str) -> bool:
    """Only models, numbers and codes (MB-, 04-01, bvp CN3): no language of its own."""
    words = re.findall(r"[^\W_]+(?:-[^\W_]*)*", text)
    names = {n.casefold() for n in registry_names()}
    rest = [w for w in words if not (w.isascii() and (w.casefold() in names or re.search(r"\d", w) or "-" in w and w.upper() == w))]
    return bool(words) and (not rest or len(rest) == 1 and rest[0].isascii() and rest[0].upper() == rest[0]
                            and len(rest[0]) <= 5 and rest[0].casefold() not in _GREETING)  # STO, but not WHAT IS STO


def plain(question: str) -> str:
    """The question without the words that ask for a language: what is searched and what the models read."""
    return language(question)[1] or question


def unmarked(question: str) -> str:
    """Without the marks the program puts behind a question for the language of the reply (follow_up, chosen, demo/server.py): with DEXRAG_LANG the
    language is decided beside the question, which is only searched with."""
    return re.sub(rf"（(?:請用|請改用|以)(?:{'|'.join(_IN.values())})回答）", "", question) or question


# --- shared by the rules below ---
# a number followed by one of these is a quantity, not a parameter or an object
_LONG_UNIT = r"(?:rpm|r/min|k?hz|[kmu]s(?:ec)?|sec|ma|m?v(?:dc|ac)|mv|kw|mm|n[·.]?m|k?bps|kbit|bits?|pulses?|ppr|counts?)(?![A-Za-z])|°c|℃|%|度(?!數)"
_SHORT_UNIT = r"[avwsm](?![A-Za-z])"
_UNIT = (rf"\s*(?:{_LONG_UNIT}|{_SHORT_UNIT}|個(?!別|人)|筆|次(?!數)|組(?!別|態|合)|台|顆|條(?!件)|秒(?!數)|分鐘|小時|天|月|年|頁(?!面)|腳(?!位)|"
         r"版(?!本)|伏|安(?!全|裝|排)|瓦|公尺|轉(?!速|矩|向|換|成|子|人))")
_QUANTITY = f"(?!{_UNIT})"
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
_CAN = re.compile(r"(?<![A-Za-z])(?:CAN|(?i:canopen))(?![A-Za-z])")  # in capitals it is the bus; CANopen is, in any case
# but not where only the verb can stand, in a sentence in capitals (HOW FAST CAN THE EV GO); CAN A/B and "using CAN I get" are the bus
_CAN_VERB = re.compile(r"(?<![A-Za-z])CAN\s+(?:I|YOU|WE|IT|THEY|THE|AN?|THIS|THAT|MY|BE)(?![\w/]|\s+[a-z])")
_CAN_BUS = re.compile(r"(?<![A-Za-z])can\s*(?:bus\b|fd\b|baud|bit\s?rate|heartbeat|network|communication|interface|protocol|匯流排|总线|總線|通訊|通讯|網路|介面)"
                      r"|\b(?:over|via|through)\s+(?:a\s+|the\s+)?can(?![A-Za-z'’])"
                      r"|(?<![A-Za-z])can(?=\s*(?:[?？。.!,，]?\s*$|[\u3400-\u9fff]))"  # nothing to do after it: not the verb
                      r"|(?<![A-Za-z])can(?=\s+(?:0x)?[0-9A-Fa-f]{4}h?(?![0-9A-Za-z])(?!.*[A-Za-z]{2}))", re.I)


def can_bus(question: str) -> bool:
    """Whether the question writes CAN, the bus. In small letters only where the English verb cannot stand."""
    q = names(question)
    return bool(_CAN.search(q if re.search(r"[\u3400-\u9fff]", q) else _CAN_VERB.sub(" ", q)) or _CAN_BUS.search(q))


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
     _rx(r"保護|保护|警報|警报|報警|低電壓|過電壓|過壓|欠壓|高於|低於|超過|輸出|输出|類比|模擬|虛擬|回報|單位|模式|參數|参数|腳|針|端子|編碼器|霍爾|煞車|剎車|絕緣|绝缘|耐壓|耐压|"
         r"\b(?:alarm|fault|protect\w*|over|under|outputs?|analog|virtual|unit|mode|parameter|pins?|terminals?|encoder|hall|brake|PWM|duty|STO\d?|CN\d+|insulation|withstand|dielectric)\b|A\dX?(?![A-Za-z0-9])"),
     (Reading("supply voltage", None, _rx(r"電源|电源|供電|供电|主電|電池|母線|額定|\b(?:supply|power|battery|bus|DC[- ]?link|rated)\b"), "電源電壓 supply voltage"),
      Reading("signal voltage", _rx(r"(?<![A-Za-z])(?:I/?O|D[IO]|GPIO|[XY]H?\d+|TTL)(?![A-Za-z])|數位|数字|輸入點|接點|\bdigital\b|" + _WIRE),
              _rx(r"訊號|信號|信号|邏輯|\b(?:signal|logic|level)\b"), "輸入訊號電壓 數位輸入 signal voltage digital input"))),
    (_rx(_how_much(_CURRENT)),
     _rx(r"保護|保护|警報|警报|報警|燈|灯|閃|過電流|過載|限制|保險|煞車|剎車|抱閘|參數|参数|設定|設多少|單位|模式|回生|校正|消耗|待機|訊號|範圍|腳|針|常數|斜率|實際|輸入|"
         r"漏電|漏电|無載|无载|空載|空载|突入|湧[浪入]|涌[浪入]|螺絲|螺丝|螺栓|鎖附|锁附|鎖緊|锁紧|頻寬|带宽|"
         r"\b(?:alarm|fault|LED|blink\w*|protect\w*|over\w*|limits?|fuse|brake|parameter|set(?:ting)?|unit|mode|regenerat\w+|calibrat\w+|standby|consum\w+|pins?|CN\d+|constant|actual|inputs?|IO|"
         r"leakage|no[- ]load|inrush|screws?|bolts?|tighten\w*|bandwidth)\b"),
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
    q = names(mended(plain(question)))
    for asks, other, readings in _TWO_READINGS:
        if asks.search(q) and not other.search(q) and not any(r.named.search(q) for r in readings) and not keys(q):
            picked = tuple(r for r in readings if r.clue and (r.clue.search(q) or r.key == "bus speed" and can_bus(q)))
            return picked if len(picked) == 1 and not (picked[0].key == "bus speed" and _RUN_BY.search(q)) else readings
    return ()


def searched(question: str) -> str:
    """The text the lanes and the reranker get: the question without a language request, with the manuals' words for a
    word that has two readings and for one that is likely mistyped."""
    return " ".join([plain(question), *(word for _, word in likely(question)), *(r.terms for r in meant(question))])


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


# --- a model written into the next word: DEVCN3, EVDRK045CQ ---
@functools.cache
def _joined_names() -> tuple[re.Pattern, dict[str, str]]:
    """(a product name with a connector right behind it, the whole model codes without their hyphens -> as printed)."""
    codes: dict[str, set] = {}
    for a in _offerable():
        if "-" in a:
            codes.setdefault(a.replace("-", "").upper(), set()).add(a)
    names_ = "|".join(sorted(map(re.escape, _model_names()), key=len, reverse=True))
    return (re.compile(rf"(?<![A-Za-z0-9])({names_})(?=CN\d{{1,2}}(?![A-Za-z0-9]))", re.I), {k: next(iter(v)) for k, v in codes.items() if len(v) == 1})


def _parted(q: str) -> str:
    before_connector, codes = _joined_names()
    q = re.sub(r"(?<![A-Za-z0-9\-])[A-Za-z0-9]{7,}(?![A-Za-z0-9\-])", lambda m: codes.get(m[0].upper(), m[0]), q)
    return before_connector.sub(r"\1 ", q)


NAMES.append(_parted)


# --- a product name mistyped: DVE, DEVV, 0MS2, LCl; BV, DEVX ---
class Spelling(NamedTuple):
    typed: tuple[str, ...]  # as the question writes them
    names: tuple[str, ...]  # the name read for each; with `ask`, the names the one typed word may mean
    text: str  # the question with those names; with `ask`, as typed
    ask: bool


# English words one slip away from a name (test_typo.py makes the list again from the system's dictionaries)
_ENGLISH_WORDS = frozenset("af arms as bp de dec derv deva devi mi mic ml mrs oafs om ox rams rems rims rm rs rums".split())
# what is no slip of a name though it looks like one: Irms and rmsV (effective values), RSM (a reluctance motor), LCI and
# LCL (a converter, a filter; LCl is LC1), MoS2 (grease)
_OWN_WORDS = re.compile(r"(?i:[a-z]rms\d?|rms[a-hj-km-z]|rsm|lci)|LCL|[Ll]cl|MoS2")
_OWN_THINGS = re.compile(r"LCl\s*(?:濾波|滤波|filter)|MOS2\s*(?:潤滑|润滑|grease|lubric)", re.I)
# as likely a thing of its own (a transistor, a fire alarm, a library) as a name with two letters swapped: asked
_OR_A_THING = re.compile(r"(?<![A-Za-z0-9])(?:MOS\d|FAS|ASF|MIE|VBP)(?![A-Za-z0-9])", re.I)
# another maker's name anywhere in the question: the customer is asked. Only one guard more: _clean asks beside any word it does not know
_MAKER = re.compile(r"[台臺][達达]|安川|三菱|[歐欧]姆[龍龙]|松下|西[門门]子|施耐德|[東东]元|士林|[匯汇]川|[發发]那科|倍福|[東东]方(?:[馬马][達达]|[電电][機机])|富士|日立|基恩[斯士]|丹佛斯|博世|"
                    r"日本[電电][產产]|尼得科|上[銀银]|雷[賽赛]|宇[樹树]|他牌|[別别][牌家]|其[他它]牌子|"
                    r"(?<![A-Za-z])(?:Delta|Yaskawa|Mitsubishi|Omron|Panasonic|Siemens|Schneider|ABB|TECO|Inovance|Maxon|Elmo|Copley|Kollmorgen|Fanuc|Beckhoff|Oriental(?: Motor)?|"
                    r"Fuji|Hitachi|Keyence|Danfoss|Lenze|Bosch|Rexroth|Parker|Nanotec|Trinamic|ODrive|CubeMars|T-Motor|Unitree|Moog|Nidec|Hiwin|Leadshine|Faulhaber|"
                    r"Allen[- ]Bradley|Rockwell|Sanyo)(?![A-Za-z])", re.I)
_TOKEN = re.compile(r"(?<![A-Za-z0-9_\-.'’=])[A-Za-z0-9]{2,8}□?(?![A-Za-z0-9_'’=])")


def _slips(word: str, name: str) -> set[str]:
    """How `word` is one slip away from `name`: glyph (0 for O, l for 1), swap, double, lost, extra, other. A digit is
    never one: OMS1 is not a slip of OMS2."""
    w, n = word.upper(), name.upper()
    if w == n:
        return set()
    if len(w) == len(n):
        at = [i for i in range(len(w)) if w[i] != n[i]]
        if len(at) == 1:
            typed, meant = word[at[0]], n[at[0]]
            if (typed.upper(), meant) in (("0", "O"), ("O", "0"), ("1", "I"), ("1", "L"), ("I", "1"), ("I", "L"), ("L", "I")) or typed == "l" and meant == "1":
                return {"glyph"}
            return {"other"} if typed.isalpha() and meant.isalpha() else set()
        if len(at) == 2 and at[1] == at[0] + 1 and (w[at[0]], w[at[1]]) == (n[at[1]], n[at[0]]):
            return {"swap"} if w[at[0]].isalpha() and w[at[1]].isalpha() else {"moved"}
        return set()
    if len(w) == len(n) + 1:
        cut = [i for i in range(len(w)) if w[:i] + w[i + 1:] == n and w[i].isalpha()]
        return {"double" if w[i] in (w[i - 1:i], w[i + 1:i + 2]) else "extra" for i in cut
                if not (i and w[i - 1].isdigit() and w[i] != w[i + 1:i + 2])}  # M1A, LC1D: another model, not a slip
    if len(w) + 1 == len(n):
        return {"lost" for i in range(len(n)) if n[:i] + n[i + 1:] == w and n[i].isalpha() and (i or len(n) > 3)}
    return set()


def slip(word: str, name: str) -> bool:
    """Whether the word may be the name mistyped, by its letters alone."""
    return bool(_slip_kinds(word, name) - {"other"})


def _slip_kinds(word: str, name: str) -> set[str]:
    """_slips; of a name of two characters (EV, M1) only the plain ones: too many words are one letter away from it."""
    return _slips(word, name) & ({"glyph", "double"} if len(name) == 2 else {"glyph", "double", "swap", "moved", "lost", "extra", "other"})


@functools.cache
def _model_names() -> dict[str, str]:
    """Every product and series name of one word -> its family; a protocol manual only under its own name (OMX)."""
    import scope
    out = {}
    for family, v in _products().items():
        for a in v["aliases"]:
            if a.isascii() and a.isalnum() and (family not in scope.PROTOCOL_FAMILIES or v.get("kind") != "protocol" and a.casefold() == family):
                out[a] = family
    for name in _products().get(scope.SHARED, {}).get("product_chapters", {}):  # the first registry has no shared manual
        out.setdefault(name, name)
    return out


@functools.cache
def _offerable() -> dict[str, str]:
    """Every name an ask-back can offer -> its family: _model_names and the whole model codes. The one table that
    spelling, _whole_code and the reading of a reply (_models, _name_pattern) share."""
    return _model_names() | {a: family for family, v in _products().items() for a in v["aliases"] if "-" in a}


@functools.cache
def _in_manuals() -> dict[str, tuple[frozenset[str], frozenset[str]]]:
    """Every short word the manuals print, in capitals -> (the families that print it, what follows it there)."""
    import retrieve
    family, out = retrieve.doc_products(), {}
    for c in retrieve.load_chunks():
        for m in re.finditer(r"(?<![A-Za-z0-9])([A-Za-z0-9]{2,8})(?![A-Za-z0-9])(?=\s*([A-Za-z]{2,}|[\u3400-\u9fff]{2})?)", c["text"]):
            by, then = out.setdefault(m[1].upper(), (set(), set()))
            by.add(family.get(c["doc_id"]))
            if m[2]:
                then.add(m[2].casefold())
    return {k: (frozenset(a), frozenset(b)) for k, (a, b) in out.items()}


def _meant_by(word: str, question: str) -> tuple[tuple[str, ...], bool]:
    """(the names a word may be a slip of, one per product; whether it is read as the first without asking)."""
    near = {n: k for n, family in _model_names().items() if (k := _slip_kinds(word, n)) and (family != n or k - {"other"})}  # the X of OMSX is any digit
    if _OWN_WORDS.fullmatch(word) or any(m[0].startswith(word) for m in _OWN_THINGS.finditer(question)):
        return (), False
    if not near or not any(k - {"other"} for k in near.values()) or word.upper() in {a.upper() for v in _products().values() for a in v["aliases"]}:
        return (), False
    kinds = set().union(*near.values())
    if word.casefold() in _ENGLISH_WORDS and not ("glyph" in kinds and word[:1].isupper() and word.endswith("l")):  # Ml is no word, ml is
        return (), False
    by, then = _in_manuals().get(word.upper(), (frozenset(), frozenset()))
    names: dict[str, str] = {}
    for n in sorted(near, key=lambda n: ("other" in near[n], len(n), n)):
        names.setdefault(_model_names()[n], n)
    if by:  # printed: a word of its own (REV, RS), or, where only that product's manuals print it, its name (BV, not BV throttle)
        if by != set(names) or any(x in question.casefold() for x in then):
            return (), False
    sure = len(names) == 1 and not by and word not in _OR_A_THING.findall(question) and "glyph" in near[next(iter(names.values()))]
    return tuple(names.values()), sure


_GLYPHS = str.maketrans("OIL", "011")


def _whole_code(head: str, code: str) -> tuple[tuple[str, ...], bool]:
    """_meant_by for a word with the rest of a model code behind it: the code must be a whole one of ours but for the slip
    in its first part and 0 / O, 1 / l / I (0MS1C-NO10RE); ELVDR-K020CQ is not EVDR-K045CQ."""
    glyphs = lambda x: x.upper().translate(_GLYPHS)  # noqa: E731
    typed = f"{head}-{code}".upper()
    aliases = [a for a in _offerable() if "-" in a]
    if typed in aliases:
        return (), False
    same = sorted({a for a in aliases if glyphs(a) == glyphs(typed)})
    if same:
        return tuple(same), len(same) == 1
    near = {a for a in aliases if glyphs(a.partition("-")[2]) == glyphs(code)
            and _slip_kinds(head, a.partition("-")[0]) - {"other"}}
    return tuple(sorted(near)), False


def _slipped(text: str) -> dict[str, tuple[tuple[str, ...], bool]]:
    """The words of a text that may be product names mistyped -> (the names, whether read without asking)."""
    found, makers = {}, bool(_MAKER.search(text))
    for m in _TOKEN.finditer(text):
        before, after = text[:m.start()], text[m.end():]
        if len(m[0]) == 2 and (re.search(r"[0-9]\s*$|/$", before) or after[:1] == "/"):
            continue
        code = re.match(r"-([A-Za-z0-9]+)", after)
        read, sure = _whole_code(m[0], code[1]) if code else _meant_by(m[0], text)
        if read:
            word = m[0] + (code[0] if code else "")
            sure = sure and not makers
            found[word] = read, sure and found.get(word, (read, True))[1]
    return found


def half(question: str) -> str:
    """Full-width letters, digits and the hyphen of a code in half width: ＤＶＥ is mistyped as DVE is."""
    return re.sub(r"(?<=[A-Za-z0-9])－(?=[A-Za-z0-9])", "-", question.translate(_WIDE))


@functools.lru_cache(maxsize=4096)
def spelling(question: str) -> Spelling | None:
    """The mistyped product names of a question that names no product; None when it names one or nothing is close. One
    product and a visual substitution (0 for O, l for 1): the name is put in. A letter swapped, lost or
    added, or two products as close: the customer is asked. Of a follow-up the new turn is read; when it has no such word,
    the question before it, where follow_up put the turn's model: only what is read without asking."""
    import scope
    question = half(question)
    turn, last = about(question) or (plain(question), "")
    found = _slipped(turn)
    earlier = not found and bool(last)
    if earlier:
        found = _slipped(last)
    # The router recognizes even a damaged suffix by its series prefix.
    for word, (_, sure) in found.items():
        if sure and "-" in word:
            turn = _put(turn, word, "")
    if not found or any(scope.named(names(x), _router().route(x)) or either(x) for x in ((turn, last) if earlier else (turn,))):
        return None
    if unsure := next((w for w, (_, sure) in found.items() if not sure), None):
        return None if earlier else Spelling((unsure,), found[unsure][0], question, True)
    text = question
    for w, (read, _) in found.items():
        text = _put(text, w, read[0])
    return Spelling(tuple(found), tuple(read[0] for read, _ in found.values()), text, False)


def _put(question: str, typed: str, name: str) -> str:
    return re.sub(rf"(?<![A-Za-z0-9]){re.escape(typed)}(?![A-Za-z0-9])", name, question)


def corrected(question: str) -> str:
    """The question with the names put in that need no asking."""
    got = spelling(question)
    return got.text if got and not got.ask else question


def as_typed(question: str, got: Spelling) -> str | None:
    """The merged question of a corrected turn, with the customer's spelling again, so that the answer still says how it
    was read; before the question where a word beside its place would make it asked back; None when neither is read so."""
    question = back = half(question)
    for typed, name in zip(got.typed, got.names):
        back = _put(back, name, typed)
    if corrected(back) == question:
        return back
    front = "、".join(got.typed) + "，" + re.sub(r"^[\s的]+", "", functools.reduce(lambda q, n: re.sub(r"\s{2,}", " ", _put(q, n, "")), got.names, question))
    done = spelling(front)
    return front if done and not done.ask and set(done.names) == set(got.names) else None


def read_as(got: Spelling, lang: str) -> str:
    """The first line of the reply to a corrected question, or the ask-back."""
    typed = ("、" if lang == "zh" else ", ").join(got.typed)
    if got.ask:
        return (f"手冊裡沒有「{typed}」這個型號，您是指 {' 還是 '.join(got.names)} 嗎？" if lang == "zh" else
                f"There is no model {typed} in the manuals. Did you mean {' or '.join(got.names)}?")
    name = ("、" if lang == "zh" else ", ").join(got.names)
    return f"您輸入「{typed}」，以下依 {name} 回答。" if lang == "zh" else f'You typed "{typed}"; this answer is for the {name}.'


# --- the reply to 您是指 DEV 嗎 ---
# A reply is read as a row of signs, one for each part of it. What is no sign of the list is W, a word that decides nothing.
_YES = (r"沒錯|没错|沒問題|没问题|(?<!理所)[當当]然(?!不|沒|没)|嗯|好[的滴]?|是[的滴]|是{2,}(?![不否])|[對对][的滴]?|正確|正确|"
        r"(?<![A-Za-z])(?:yes|yep|yup|yeah|yea|sure(?: thing)?|fine|correct|right|exactly|absolutely|definitely|indeed|of course|sounds good|no problem|i did|o?k|okay|y)(?![A-Za-z])")
_SIGNS = re.compile("|".join(f"(?P<{k}>{v})" for k, v in (
    ("H", r"^(?:什[麼么](?:意思)?|what|pardon)\s*[?？]*$|不(?:太?確定|太?确定|知道|清楚|[曉晓]得)|要不是|\b(?:not|isn'?t|never) (?:so |very |really )?sure\b|\bunsure\b|\bno idea\b|\bdon'?t know\b"),  # says nothing for certain
    ("t", r"[打看寫写輸输記记說说講讲弄搞][錯错]字?了?|\b(?:(?:was|is) )?(?:an? |my )?typo\b|\b(?:was )?mis(?:typed|spelled|spelt)\b"),  # a typing error: of the name before it, else a courtesy
    ("f1", r"不好意思|[對对]不起|[特分][別别]|[無无][刷框]|好像|非常|沒關係|没关系|沒事|没事|[別别][家牌的]|\bno worries\b|"  # no denial in it
           r"(?:[會会能要行對对]不[會会能要行對对]|可不可[能以]|是不是|是否|[說说]不定|搞不好|[難难]道|要?不然|(?:有[沒没])?有可能|怎[麼么]?[樣样]|如何|"
           r"(?:可以|行)(?=[嗎吗吧])|(?:可以|能|[會会])(?=[是換换改查]))是?|"  # these and the next put a name forward
           r"\bwhat if\b|\b(?:isn|shouldn|wouldn|couldn)'?t (?:it|that)(?=[\s?？.!]*$)|\b(?:what|how) about\b|\b(?:could|can|might|may|would|will) (?:(?:it|that|this) )?be\b|\b(?:did|do) you mean\b|\b(?:can|could|would|will) you\b|"
           r"\b(?:switch|chang)(?:e|ing)?(?: it)? to\b|"
           r"也[有是會会能]?(?:一[樣样]|相同)?(?=[\s嗎吗?？]*$)|\b(?:too|as well|(?:the )?same for)\b"),  # the same question about it
    ("m", r"是?(?:多少|[幾几])(?!\s*A(?![A-Za-z]))|\bhow (?:much|many)\b|\bwhat(?: is|'s) it\b(?!\s+for\s*(?:[,，.?？]|$))"),  # a bare question word: of the question that waits, where that asks an amount
    ("A", rf"(?:{_YES})(?![不錯错])|(?<!不)(?:可以|行)(?=[啊喔哦的呀]*\s*(?:[,，。.!！~]|$))"),
    ("P", r"(?:兩個|两个|全|以上)?(?:都|皆)(?:不是|不對|不对|不|非)|皆非|不對|不对|錯了?|错了?|\b(?:(?:is )?not|isn'?t) (?:right|correct)\b|\bwrong\b"),
    ("X", r"[也並并而]?(?:(?:不是)+|並非|并非|不要)|\b(?:don'?t|do not) mean\b|\b(?:is not|not|isn'?t|(?:neither|none)(?: of (?:these|them|those))?)\b"),
    ("V", r"不用|[別别]用|\b(?:instead of|rather than)\b"),
    ("O", r"\b(?:no|nope|nah)\b|沒有|没有|不(?![\u3400-\u9fff])"),
    ("J", r"就是|便是|則是|则是|就"),
    ("Y", r"是|\b(?:it|that)'?s\b|\bis\b"),
    ("D", r"如果|假如|若|要是|除非|的話|的话|\b(?:if|unless|whether)\b"),
    ("Q", r"[嗎吗?？]|\bwhy\b|為什麼|为什么"),
    ("L", r"還是|还是|跟|和|與|与|及|或(?![許许])者?|、|/|&|\b(?:or|nor|and)\b"),
    ("B", r"[，,。.;；!！~\n]|\bbut\b"),
    ("g", r"(?:可以|能否)(?:幫我|帮我)|[的指用問问說说講讲查]|要問|想問|在問|要问|那[台個款]|這[台個款]|这[台个款]|\b(?:the|an?|that|this|my)\b"),  # may stand between a denial and its name
    ("f", r"[當当]然(?=[不沒没])|[而啦喔哦啊呀吧呢嗯耶了齁欸嘛囉嘿它哈咧只]|也(?![許许])|都(?:要|可以|行|查|好)?(?=\s*[嗎吗]?\s*(?:[,，。.!！?？]|$))|所以|順便|顺便|我[猜想]|我們?|我们|應該|应该|確定|确定|這|这|才|其實|其实|系列|驅動器|驱动器|型號|型号|請|请|謝謝|谢谢|感謝|麻煩您?了?|拜託|抱歉|幫我|帮我|幫忙|一下|再|您|你|那[麼么]?|[換换改][成為为用]?|可能|也[許许]|或[許许]|大概|"
           r"[兩两][個个]|[要先看]|"
           r"\b(?:i (?:think|guess|believe)|(?:my )?guess|(?:i'?m |i was )asking|let'?s|want|need|have|either|it|i|we|mean(?:t)?|sorry|please|thank(?: you|s)?(?: (?:very|so) much| a lot)?|series|(?:servo )?drive|model|ones?|should|be|maybe|perhaps|possibly|probably|(?:most )?likely|then|so|well|actually|instead|just|try(?:ing)?|h+m+|u[mh]+|[oa]h+|oops|"
           r"check|look (?:it )?up|find|show me|tell me|help(?: me)?|me|for|about)\b"),
    ("E", r"[不沒没無无勿未別别非否除]|[以之]外|\b(?:never|without|except|excluding|besides|other than|anything but|cannot|\w+n't)\b"),  # any other denial: of what, is not known
    ("W", r"[A-Za-z0-9\u3400-\u9fff]"), ("s", r"."))), re.I | re.S)
_CODE = re.compile(r"(?<![A-Za-z0-9])(?=[0-9]*[A-Z])[A-Z0-9]{2,}(?:-[A-Z0-9]+)*(?![A-Za-z0-9])")  # another product, not one of ours
_NAMES_ROW = "[NC](?:g*Lg*[NC])*"
_EITHER = re.compile(f"Xg*{_NAMES_ROW}[fg]*B?Jg*{_NAMES_ROW}")  # 不是 A 就是 B: one of the two
_BEFORE_NAME = re.compile(f"[XV]g*{_NAMES_ROW}(?!g*[NC])")
_AFTER_NAME = re.compile(f"{_NAMES_ROW}[fg]*Q?[fg]*Y?(?:[XP](?=[fg]*(?:[BYJ]|$))|P(?=g*[NC])|O(?=[fg]*(?:[BYJ]|$)))")
_MISTYPED = re.compile(f"{_NAMES_ROW}[fgY]*t(?=[fg]*(?:[BYJ]|$))")
_ALONE = re.compile("(?:^|(?<=[BA]))[fg]*(?:[XPO](?=[fg]*(?:[BYJXP]|$))|P(?=g*[NC]))")
_AMOUNT = re.compile(r"多少|(?<![這这那好])[幾几](?!乎)|\bhow (?:much|many)\b|\bwhat(?: is|'s| are)\b.*\b(?:voltage|power|current|speed|torque|baud|time|frequency|temperature|humidity|dimensions?|weight|ratio|accuracy|resolution|altitude|capacit\w+)\b", re.I)
NONE_OF = {"zh": "都不是", "en": "None of these"}  # the last option of the second ask-back, and how it is known as the second
NO_BLINK = {"zh": "沒有閃燈", "en": "No blinking"}  # the option of the ask-back for one detail (desk.DETAIL): how the blinks are asked for
NOT_SURE = {"zh": "不清楚", "en": "Not sure"}  # the same, of its other questions
WORD_YES, WORD_NO = "是，", "不是"  # the options of 您是指「電壓」嗎 (demo/server.py ask_word); the word offered follows the first


class Reply(NamedTuple):
    names: tuple[str, ...]  # of ours, not turned down
    typed: tuple[tuple[str, str], ...]  # (as typed, the name read) for those of them that are mistyped
    down: frozenset[str]  # turned down, casefolded
    no: bool  # the offer is turned down
    yes: bool  # a plain yes and nothing else
    clear: bool  # every denial has its object
    apart: bool  # one name, and nothing is denied or doubted in its own part of the reply
    near: tuple[str, ...]  # what an unclear word may mean
    cut: bool  # something is turned down, and `rest` is without it
    more: bool  # `rest` says something: not only names, a yes or no, courtesies, and words that put a name forward
    other: bool  # and that is only a code neither we nor our manuals have (OMS3)
    rest: str


def _plain_yes(signs: str) -> bool:
    return bool(re.fullmatch("[fgtBAYJ]*", signs) and re.search("A|^[ft]*Y[ft]*(?:B|$)", signs))


def agrees(turn: str) -> bool:
    """A plain yes and nothing else (好喔, OK 謝謝, sure), read without the product names."""
    return _plain_yes("".join(m.lastgroup[0] for m in _SIGNS.finditer(turn.translate(_WIDE)) if m.lastgroup != "s"))


def read_reply(turn: str, offered: tuple[str, ...] = (), amount: bool = False) -> Reply:
    """What the reply to 您是指 DEV 嗎 says about the names in it; `offered`, the names it was asked with; `amount`, whether the
    question that waits asks one: only then 多少 adds nothing to it. A denial counts only where its object is certain: right
    before or behind a name, or alone. Any denial left over, or one inside a question or a condition, makes it unclear."""
    text = names(turn)
    slips = _slipped(text)
    row, spans, what = [], [], []
    marks = {m.start(): ("N", m[0], m.end()) for m in _reply_names(offered).finditer(text)}
    for w, (read, sure) in slips.items():
        for m in re.finditer(rf"(?<![A-Za-z0-9]){re.escape(w)}(?![A-Za-z0-9])", text):
            marks[m.start()] = ("N", read[0], m.end()) if sure else ("C", w, m.end())
    i = 0
    while i < len(text):
        if i in marks:
            sign, name, end = marks[i]
        else:
            m, c = _SIGNS.match(text, i), _CODE.match(text, i)
            sign, name, end = m.lastgroup, "", m.end()
            if c and sign == "W":
                sign, name, end = "C", c[0], c.end()
            elif sign == "W" and text[i].isascii():
                end = re.compile(r"[A-Za-z0-9\-]+").match(text, i).end()
        if sign != "s" and not (sign == "W" and row and row[-1] == "W"):
            row.append(sign[0]), spans.append([i, end]), what.append(name)
        elif sign == "W":
            spans[-1][1] = end
        i = end
    signs = "".join(row).replace("m", "f" if amount else "W")
    down, gone, stays, no = set(), set(), set(), False
    wrong = {k for m in _MISTYPED.finditer(signs) for k in range(*m.span())}  # DEV 那個打錯了
    signs = signs.replace("t", "f")
    if either := _EITHER.search(signs):
        gone.update(range(*either.span()))
    else:
        for rx in (_BEFORE_NAME, _AFTER_NAME, _ALONE):
            for m in rx.finditer("".join("." if k in gone else c for k, c in enumerate(signs))):
                gone.update(range(*m.span()))
                down.update(what[k].casefold() for k in range(*m.span()) if what[k])
                no |= rx is _ALONE
                if rx is not _ALONE and not any(row[k] == "N" or what[k] in slips for k in range(*m.span())):
                    stays.update(range(*m.span()))  # 不是 RS485: a condition of the question
        error = {what[k].casefold() for k in wrong if what[k]}
        if {what[k].casefold() for k, c in enumerate(signs) if c == "N" and k not in gone | wrong} - error:
            gone |= wrong  # another name is left: that one is meant
            down |= error
    kept = [k for k, c in enumerate(signs) if c == "N" and (k not in gone or either)]
    left = {k: c for k, c in enumerate(signs) if k not in gone}
    clause = [signs[:k].count("B") for k in range(len(signs))]
    denied = {clause[k] for k in gone} if not either else set()
    if any(c in "DQ" and clause[k] in denied for k, c in left.items()):  # 不是 DEV 嗎, 不是 DEV 的話
        down, gone, stays, no, clear = set(), set(), set(), False, False
    else:
        clear = not set(left.values()) & set("XPVOEH") and not {what[k].casefold() for k in kept} & down
    ours = {what[k].casefold() for k in kept}
    apart = len(ours) == 1 and not ours & down and any(not {c for j, c in left.items() if clause[j] == clause[k]} & set("XPVOEHDQ") for k in kept)
    unsure = [w for w, (_, sure) in slips.items() if not sure and w.casefold() not in down]
    ends = [a for a, _ in spans[1:]] + [len(text)]  # each part with the space behind it
    over = [k for k in range(len(signs)) if k not in gone or either or k in stays]
    return Reply(tuple({what[k].casefold(): what[k] for k in kept}.values()),
                 tuple((w, read[0]) for w, (read, sure) in slips.items() if sure and read[0].casefold() not in down),
                 frozenset(down), no, not gone and _plain_yes(signs),
                 clear and not (unsure and not kept), apart, tuple(n for w in unsure for n in slips[w][0]),
                 bool(gone - stays) and not either, any(signs[k] == "W" or signs[k] == "C" and what[k] not in slips for k in over),
                 not kept and "W" not in (said := {signs[k] for k in over}) and "C" in said
                 and not any(signs[k] == "C" and what[k].upper() in _in_manuals() for k in over),
                 re.sub(r"^(?:[\s,，。.;；、!！啦喔啊吧]|是(?!否|不是)|我們?(?=\s*[,，])|\b(?:it'?s|but)\b)+|[\s,，、]+$", "",
                        "".join(text[spans[k][0]:ends[k]] for k in over), flags=re.I))


_DRIVE = r"(?:\s+(?:drives?|drivers?|servos?|motors?|modules?|models?|series|units?)\b)?"
_RATED = re.compile(r"\s+(?:(?:rated|nominal|peak|max(?:imum)?|min(?:imum)?|continuous|supply|default)\s+)*", re.I)
_OF_IT = re.compile(r"(?:parameters?|objects?|manuals?|datasheet|warranty|price|firmware|software|cables?|cover|display|address)\b", re.I)
_ASKED_OF = re.compile(r"\b(?:does|do|did|is|are|was|has|can|could|will|would|should)\s+$", re.I)
_WHAT_IS = re.compile(r"\b(?:what|which) (?:is|are)\s+$", re.I)
_NO_NOUN = re.compile(r"\s*(?:$|[^\w\s]|(?:to|with|and|or|but|in|on|at|from|for|by|when|while|if|so|is|are|was|has|does|can|will|won|doesn|isn|cannot|not|still|always|"
                      r"shows?|needs?|gives?|keeps?|stops?|starts?|gets?|reports?|runs?|works?|makes?|trips?|fails?)\b)", re.I)


def _dropped(question: str, name: str) -> str:
    """The question without a product name (a pattern), and without what the name would leave behind. Chinese: 在 .. 上, 對.
    English: its article and preposition; `it` where the sentence needs a noun (Does it support CANopen?)."""
    name = rf"(?<![A-Za-z0-9])(?:{name})(?![A-Za-z0-9])"
    if _written(plain(question)) != "en":
        beside = rf"(?:關於|关于|針對|针对|在|(?<!不)[對对][於于]?|[於于]|(?<![\u3400-\u9fff])[用把將将拿])\s*{name}(?:\s*(?:[上裡里中]面?(?![電电文限])|來說|来说|而言))?\s*"
        return re.sub(name + r"\s*", "", re.sub(beside, "", question, flags=re.I), flags=re.I)

    def put(m: re.Match) -> str:
        before, after = question[:m.start()], question[m.end():]
        prep, article = m[1] or "", m[2] or ""
        noun = _RATED.match(after)
        if noun and (noun.end() > len(after) - len(after.lstrip()) or _ITEM.match(after, noun.end()) or _OF_IT.match(after, noun.end())):
            return prep + article  # the DVE rated current
        if prep:
            return prep + "it" if prep.strip().lower() in ("by", "from") else ""
        it = "it" if re.search(r"[^\s.?!]\s*$", before) else "It"
        if _NO_NOUN.match(after):
            return it if article or _ASKED_OF.search(before) else ""
        return it if _ASKED_OF.search(before) and not _WHAT_IS.search(before) else article

    out = re.sub(rf"(\b(?:of|for|in|on|with|from|to|by|at)\s+)?(\b(?:the|an?|my|our|your|this|that)\s+)?{name}{_DRIVE}", put, question, flags=re.I)
    return re.sub(r"\s+(?=[?.,!]|$)", "", re.sub(r"\s{2,}", " ", out)).strip()


def _without(question: str, typed: str) -> str:
    """The question without the mistyped word; a follow-up about nothing else is the question before it, without its
    product: never the answer for that one."""
    later = about(question)
    left = _dropped(later[0] if later else question, re.escape(typed))
    if later and not _TAIL.sub("", _LEAD.sub("", _put(later[0], typed, ""))).strip(" 的,，?？。.!！"):
        left = _dropped(later[1], _models().pattern)
    return re.sub(r"^[\s的:：,，、]+", "", _LEAD.sub("", left) if later else left)


_QUESTION = re.compile(r"[?？幾几哪何嗎吗呢]|([\u3400-\u9fff])不\1|[想要][請请]?[問问]|[請请][問问]|多少|多[大久長高快重遠]|怎|什[麼么]|是否|能否|有沒有|可不可以|\b(?:what|how|which|where|when|why|who|does|can|could|should|list|show|describe|explain|compare)\b", re.I)
_AGREE = re.compile(rf"^\s*(?:{_YES}|是)[啊喔哦呀耶啦]*(?=[\s,，。.!！;；、~～]|$)", re.I)
_CONDITION = re.compile(r"(?:^|[,，;；]|\s)\s*(?:不用|不需|不要|沒有|有(?!.*的)|[含附配帶带]|使用|without\b|using\b)|\d+\s*(?:[vaw]|伏|安培|瓦)(?![a-z])", re.I)


def chosen(turn: str, pending: str, candidates=()) -> str | tuple[str, ...] | None:
    """The question an ask-back about a mistyped name waited with, after the customer's reply. An option
    as it was offered is that option. The question is kept: the names the reply does not turn down are put in, and whatever
    else it says stands beside it; after a no the word is left out and the rest of
    the reply said beside the question. Only a question of its own (new_question, or another item: EV 的重量) takes its
    place. A tuple: the reply is not clear, these are the names to ask with once more; the second time the one name that is
    apart from what is denied is put in, else the word is left out. None when `pending` is no such question."""
    got = spelling(pending)
    if not got or not got.ask:
        return None
    pending = got.text
    again = bool(candidates) and candidates[-1] in NONE_OF.values()
    offered = tuple(candidates[:-1]) if again else got.names
    repeated = pending.endswith(tuple(f"（請改用{x}回答）" for x in _IN.values()))  # only written here
    if wanted := language_alone(half(turn)):  # English please: the same ask-back in that language, once, and the answer after it
        pending = f"{plain(pending)}（請改用{_IN[wanted]}回答）"
        if not repeated:
            return pending
    again |= repeated
    typed, mine = got.typed[0], {n.casefold() for n in offered}
    bare = lambda x: re.sub(r"[\W_]", "", half(x)).casefold()  # noqa: E731
    if pick := next((n for n in (*offered, *candidates[-1:]) if bare(n) == bare(turn)), None):  # an option, as the page sends it
        if pick in NONE_OF.values():
            return _left_out(pending, typed, "", mine)
        return _name_put(pending, typed, (pick,))
    said = read_reply(turn, offered, bool(_AMOUNT.search(pending)))
    named = {n.casefold() for n in said.names}
    agree = len(offered) == 1 and not (said.down or said.no) and (said.yes or _AGREE.match(turn))
    condition = _CONDITION.search(said.rest)
    disputed = not said.clear and (len(named) > 1 and re.search(r"不是|並非|\bnot\b", said.rest, re.I) or re.match(r"^(?:不用|不要|without\b)", said.rest, re.I))
    item = ((named or not (said.no or said.down)) and not condition and not re.search(r"有.+的|\bwith\b", said.rest, re.I)
            and _ITEM.search(_THIS_ONE.sub(" ", said.rest)))
    if said.more and not disputed and (item or _QUESTION.search(said.rest) and not said.other):
        if agree and not named and not said.near and not _reply_names(offered).search(turn):
            return f"{offered[0]} {turn}"
        return said.rest if said.cut else turn
    if not named and agree and not said.near and said.clear:
        said = said._replace(names=offered)
    if said.names and (said.clear or again and said.apart) and not (said.no and mine <= named):
        if out := _name_put(pending, typed, said.names, said.typed):
            extra = functools.reduce(lambda x, w: _put(x, w[0], ""), said.typed, said.rest) if said.more else ""
            extra = re.sub(rf"(?:\b(?:the|an?|my|our)\s+)?{_reply_names(offered).pattern}", "", _AGREE.sub("", extra), flags=re.I)
            extra = re.sub(r"\s{2,}", " ", extra)
            return f"{out} {re.sub(r'^[\s,，、的]+|(?:[,，]\s*(?:是|it.?s(?: the)?))?[\s,，、]*$', '', extra)}".strip()  # what else it says, beside the question
    elif not said.names and (said.no or said.down & mine) and not (set(said.near) - set(offered)):
        return _left_out(pending, typed, said.rest if said.more else "", mine | said.down)
    refused = said.down | (mine - named if said.no else set())
    options = {n.casefold(): n for n in (*offered, *said.names, *said.near) if n.casefold() not in refused}
    if again or not options:
        return _left_out(pending, typed, "", mine | refused)
    return tuple(options.values())


def _name_put(pending: str, typed: str, chosen_names: tuple[str, ...], again: tuple[tuple[str, str], ...] = ()) -> str | None:
    """The question with the names of the reply in the place of the mistyped word. A name the reply mistypes again stays as
    typed, so that the answer says how it was read; None where it cannot."""
    out = _put(pending, typed, (" and " if _written(plain(pending)) == "en" else " 跟 ").join(chosen_names))
    want = language(pending)[0]
    if later := about(out):
        out = follow_up(*later) or out
    if want not in (None, language(out)[0]):
        out = f"{out}（請用{_IN[want]}回答）"
    if not again:
        return out
    words, read = zip(*again)
    return as_typed(out, Spelling(words, read, out, False))


def _left_out(pending: str, typed: str, rest: str, refused: set[str]) -> str:
    """The question without the mistyped word, the rest of the reply before it. No word that would be read as, or
    asked back for, a name turned down stays in."""
    out = _without(pending, typed)
    out = f"{rest} {out}" if rest else out
    while (got := spelling(out)) and {n.casefold() for n in got.names} & refused:
        for w in got.typed:
            out = _put(out, w, "").strip()
    return out.strip() or ("不是" if _written(plain(pending)) != "en" else "no")


def ask_again(pending: str, options: tuple[str, ...], lang: str) -> str:
    """The second ask-back."""
    typed = spelling(pending).typed[0]
    if lang == "zh":
        return f"還不能確定您指的型號：手冊裡沒有「{typed}」。請點選 {'、'.join(options)}，都不是請點選「{NONE_OF['zh']}」。"
    return f"I am still not sure which model you mean: there is no {typed} in the manuals. Select {', '.join(options)}, or \"{NONE_OF['en']}\"."


# --- another word mistyped: 街角 for 接腳, 過鴨 for 過壓, paramter ---
_SMALL_WORDS = frozenset("是的在個為有與及或用以於由要會可不把和跟就都也這那我你您請問幾多少一二三四五六七八九十什麼怎但嗎到才"
                         "未只已至僅各每所之其則且而若被將從給好沒仍皆亦卻第")
_NEAR = ((r"^([zcs])h", r"\1"), (r"^[nr]", "l"), (r"(?<=[ei])ng$", "n"))  # sounds that are mixed up in Taiwan: 電主 for 電阻, 柳力 for 扭力, 平率 for 頻率


@functools.cache
def _typo_data() -> dict:
    return json.loads((Path(__file__).resolve().parent / "typo.json").read_text("utf-8"))


def _two(key: str) -> list[str]:
    all_ = _typo_data()[key]
    return [all_[i:i + 2] for i in range(0, len(all_), 2)]


@functools.cache
def _common_words() -> frozenset[str]:
    """Ordinary Chinese words of two characters (技術, 未知): correct, though no manual prints them."""
    return frozenset(_two("common"))


@functools.cache
def _readings() -> tuple[dict[str, frozenset[str]], ...]:
    """Character -> its readings; the same without the tones; and with the sounds of _NEAR as one."""
    exact: dict[str, set] = {}
    for r, chars in _typo_data()["sounds"].items():
        for c in chars:
            exact.setdefault(c, set()).add(r)

    def bare(r: str) -> str:
        return "".join(c for c in unicodedata.normalize("NFD", r) if c == "\u0308" or not unicodedata.combining(c))

    def near(r: str) -> str:
        return functools.reduce(lambda x, rule: re.sub(*rule, x), _NEAR, bare(r))
    return tuple({c: frozenset(map(as_, v)) for c, v in exact.items()} for as_ in (str, bare, near))


@functools.cache
def _english_words() -> frozenset[str]:
    """The words of five letters and more the manuals print at least five times."""
    import retrieve
    n = collections.Counter(w.casefold() for c in retrieve.load_chunks() for w in re.findall(r"(?<![A-Za-z0-9])[A-Za-z]{5,}(?![A-Za-z0-9])", c["text"]))
    return frozenset(w for w, k in n.items() if k >= 5)


@functools.cache
def _looks() -> dict[str, str]:
    """Character -> the characters of technical words it looks like (輪 -> 輸)."""
    return {c: "".join(p[1] for p in _two("looks") if p[0] == c) for c in {p[0] for p in _two("looks")}}


# Zhuyin sent before it became a character (電ㄌㄧㄡ), as the reading it spells
_ZHUYIN = dict(zip("ㄅㄆㄇㄈㄉㄊㄋㄌㄍㄎㄏㄐㄑㄒㄓㄔㄕㄖㄗㄘㄙㄚㄛㄜㄝㄞㄟㄠㄡㄢㄣㄤㄥㄦㄧㄨㄩ",
                   "b p m f d t n l g k h j q x zh ch sh r z c s a o e e ai ei ao ou an en ang eng er i u v".split()))
_JOINED = (("ien", "in"), ("uen(?!g)", "un"), ("ven(?!g)", "vn"), ("(?<=[^v])ueng", "ong"), ("veng", "iong"), ("iou", "iu"), ("uei", "ui"), ("(?<=[jqx])v", "u"),
           ("^iu", "you"), ("^i(?=n|$)", "yi"), ("^i", "y"), ("^ui", "wei"), ("^un", "wen"), ("^u$", "wu"), ("^u", "w"), ("^v", "yu"))


def _latin(zhuyin: str) -> str:
    return functools.reduce(lambda x, rule: re.sub(*rule, x), _JOINED, "".join(map(_ZHUYIN.get, zhuyin)))


@functools.cache
def _in_letters() -> dict[str, set[str]]:
    """The words whole in pinyin (dianya), and with their last characters in zhuyin (電ㄌㄧㄡ as 電liu)."""
    readings, out = _readings()[1], {}
    for t in _manual_words().every:
        for k in range(len(t)):
            for tail in itertools.product(*(readings.get(c, ()) for c in t[k:])):
                out.setdefault(t[:k] + "".join(tail).replace("u\u0308", "v"), set()).add(t)
    return out


def _spelled(word: str, table: dict, readings: dict) -> set[str]:
    return set().union(*(table.get(key, ()) for key in itertools.product(*(readings.get(c, ()) for c in word))))


class _Manuals(NamedTuple):
    by_sound: tuple[dict, ...]  # for each kind of _readings: every one of the words below, by its sounds
    every: frozenset[str]  # the terms and the ordinary words the manuals print
    pairs: collections.Counter  # how often the manuals print each pair of characters
    terms: frozenset[str]  # the words a typing error is read as: what a table cell or a heading holds alone ten times or more, and known
    known: frozenset[str]  # the words customers ask with (_ITEM, terminology.json) and the technical ones of the text (電阻; typo.json)
    asked_with: frozenset[str]
    english: collections.Counter  # how often the manuals print each English word
    cells: frozenset[str]  # what a table cell or a heading holds alone ten times or more
    fours: collections.Counter  # how often they print each four characters
    across: frozenset[str]  # pairs they print where the next word begins (時建, from 時建議)


@functools.cache
def _manual_words() -> _Manuals:
    import retrieve
    zh = "\u3400-\u9fff"
    cells, pairs, english, fours = (collections.Counter() for _ in range(4))
    for c in retrieve.load_chunks():
        text = "\n".join([c["text"], *(c.get("section_path") or [])])
        cells.update(re.findall(rf"(?<![{zh}A-Za-z0-9])[{zh}]{{2,4}}(?![{zh}A-Za-z0-9])", text))
        for run in re.findall(rf"[{zh}]+", text):
            pairs.update(run[i:i + 2] for i in range(len(run) - 1))
            fours.update(run[i:i + 4] for i in range(len(run) - 3))
        english.update(w.casefold() for w in re.findall(r"[A-Za-z]{5,}", text))
    groups = json.loads((Path(__file__).resolve().parent / "terminology.json").read_text("utf-8"))["groups"].values()
    asked_with = {w for w in (*re.findall(rf"[{zh}]{{2,4}}", _ITEM.pattern), *(t for g in groups for t in g["terms"]), "幾伏")
                  if re.fullmatch(rf"[{zh}]{{2,4}}", w) and all(c in _readings()[0] for c in w)}
    known = asked_with | set(_two("technical"))
    alone = {t for t, n in cells.items() if n >= 10 and not _SMALL_WORDS & set(t)}
    terms = known | alone
    every = terms | {w for w in _common_words() if pairs[w]}
    across = {f[1:3] for f in fours if f[2:] in every}

    def by_sound(readings) -> dict:
        out: dict[tuple, set] = {}
        for t in every:
            for key in itertools.product(*(readings.get(c, ()) for c in t)):
                out.setdefault(key, set()).add(t)
        return out
    return _Manuals(tuple(map(by_sound, _readings())), frozenset(every), pairs, frozenset(terms), frozenset(known), frozenset(asked_with), english, frozenset(alone), fours, frozenset(across))


def _misprint(pair: str) -> bool:
    """Whether the manuals print the pair as a typing error of their own: they print a term of the same sound a hundred times as often (轉素, 轉速)."""
    by_sound, _, pairs, terms, *_ = _manual_words()
    if pair in terms or pair in _common_words() or not pairs[pair] or pair in _manual_words().across:
        return False
    same = _spelled(pair, by_sound[0], _readings()[0])
    return len(same) == 1 and pairs[next(iter(same))] >= 100 * pairs[pair]


def _often(words: set[str]) -> set[str]:
    """The words without those the manuals print twenty times less often than another of them; a word customers ask with stays (使能, 失能)."""
    _, _, pairs, _, _, asked_with, *_ = _manual_words()
    return {w for w in words if w in asked_with or 20 * pairs[w[:2]] >= max(pairs[o[:2]] for o in words)}


def _alike(word: str) -> set[str]:
    """What the word can be: the words of the manuals that sound the same; when there is none, those one character away that sound the
    same but for the tone, or nearly the same. A word of nearly the same sound printed ten times as often counts as well (轉樹: 轉數
    or 轉速), and so does the word as typed when it is a term and one more character (狀態值, not 狀態字)."""
    by_sound, every, pairs, terms, known, asked_with, *_ = _manual_words()

    def slips(words: set[str]) -> set[str]:
        return {t for t in words if sum(a != b for a, b in zip(word, t)) == 1}
    same, toneless, near = (_spelled(word, table, readings) for table, readings in zip(by_sound, _readings()))
    if found := slips(same) | {t for t in same if t == word or t in asked_with}:
        often = max(1, *(pairs[t] for t in found))
        return found | {t for t in slips(toneless) if t in asked_with or 2 * pairs[t] >= often} | {t for t in slips(near) if pairs[t] >= 10 * often}
    found = slips(toneless) | slips(near) or {w for i, c in enumerate(word) for t in _looks().get(c, "") if (w := word[:i] + t + word[i + 1:]) in every}
    found = _often(found) | slips(toneless) & terms  # 轉書: 轉數 or 轉速
    if len(word) == 2 and not found <= known or len(word) == 3 and {word[1:], word[:-1]} & terms:
        found.add(word)
    return found if found <= known | {word} else set()


def _as_typed(run: str, start: int, end: int, term: str) -> bool:
    """Whether a character the term changes in run[start:end] is a word of the sentence, or part of a word the manuals print or
    of an ordinary one; or one it keeps belongs to the word beside it (回電給, not 電機)."""
    _, _, pairs, terms, *_ = _manual_words()

    def word(i: int) -> bool:
        return i >= 0 and (run[i:i + 2] in terms or run[i:i + 2] in _common_words())
    # 額定|力距, not 定力, and 意常|是, not 常是: the character beside is another word's own, or one itself
    if (run[start] == term[0] and (word(start - 1) and not word(start - 2) and run[start - 1] not in _SMALL_WORDS or run[max(0, start - 2):start + 1] in terms)
            or run[end - 1] == term[-1] and word(end - 1) and not word(end) and run[end] not in _SMALL_WORDS):
        return True
    for k in (k for k in range(start, end) if run[k] != term[k - start]):
        if run[k] in _SMALL_WORDS:
            return True
        for i in (k - 1, k):
            if i < 0 or len(two := run[i:i + 2]) < 2 or not (pairs[two] or word(i)) or _misprint(two) and start <= i < end - 1:
                continue
            # 通迅速率: 迅速 leaves 通 and 率 alone, 通訊 and 速率 leave nothing
            if not pairs[two] and (i == end - 1 and pairs[run[end:end + 2]] >= 10 and word(end) and not word(start - 1) and not word(end + 1)
                                   or i == start - 1 and start > 1 and pairs[run[start - 2:start]] >= 10 and word(start - 2) and not word(start - 3) and not word(end - 1)):
                continue
            return True
    return False


def _sure(run: str, start: int, end: int, term: str) -> bool:
    """Whether run[start:end] is the term mistyped, not a correct word nobody listed (常速, 鏈接, 静置): it is three characters or more; or it
    sounds the same as a word customers ask with, or the same with its tones as one that stands alone in the tables; or the manuals
    print the term with the word beside it time and again (終端電主: 終端電阻)."""
    m, typed = _manual_words(), run[start:end]
    exact, bare = (all(a == b or readings.get(a, frozenset()) & readings[b] for a, b in zip(typed, term)) for readings in _readings()[:2])
    return (len(typed) > 2 or bare and term in m.asked_with or exact and term in m.cells
            or max(m.fours[run[max(0, start - 2):start] + term], m.fours[term + run[end:end + 2]]) >= (10 if term in m.asked_with else 20))


def _one_slip(word: str, known: frozenset[str]) -> list[str]:
    """The known words one letter lost, added, changed or swapped away; the first letter is right."""
    out = set()
    for i in range(1, len(word) + 1):
        a, b = word[:i], word[i:]
        near = {a + b[1:], a + b[1:2] + b[:1] + b[2:]} | {a + c + x for c in "abcdefghijklmnopqrstuvwxyz" for x in (b, b[1:])}
        out |= near & known
    return sorted(out - {word})


@functools.lru_cache(maxsize=4096)
def likely(question: str) -> tuple[tuple[str, str], ...]:
    """(as typed, the word it is likely to be) for the words of a question the manuals never print, or only as an error of their
    own, that sound like, look like, spell out (dianya) or are one letter away from exactly one word they do. The question itself stays as typed: the word is added to the search
    and told to the model as likely."""
    _, _, pairs, terms, known, _, english, *_ = _manual_words()
    text, out = plain(question), []
    for m in re.finditer(r"[\u3400-\u9fff]{2,}", text):
        run, used = m[0], set()
        for size, i in ((s, i) for s in (4, 3, 2) for i in range(len(run) - s + 1)):
            j = i + size
            if used & set(range(i, j)) or all(pairs[two] and not _misprint(two) for two in (run[k:k + 2] for k in range(i, j - 1))):
                continue
            if len(alike := _alike(run[i:j])) > 1:
                used |= set(range(i, j))
            if len(alike) != 1 or (term := next(iter(alike))) not in terms or term == run[i:j] or _as_typed(run, i, j, term) or not _sure(run, i, j, term):
                continue
            used |= set(range(i, j))
            for k in (0, 2) if size == 4 else ():  # 輸出電硫: 電流, not 輸出電流
                if run[i + k:i + k + 2] == term[k:k + 2] and term[2 - k:4 - k] in terms:
                    i, term = i + 2 - k, term[2 - k:4 - k]
                    break
            out.append((run[i:i + len(term)], term))
    for m in re.finditer(r"(?<![A-Za-z0-9_.\-])([a-z]{4,})(?![A-Za-z0-9_\-])|([\u3400-\u9fff]{0,3})([\u3105-\u3129]{2,3})[ˊˇˋ˙]?", text):
        if m[1] in english or m[1] in _typo_words():
            continue
        letters, stem = m[1] or _latin(m[3]), m[2] or ""
        i, found = next(((i, f) for i in range(len(stem) + 1) if (f := _in_letters().get(stem[i:] + letters)) and f & known), (0, set()))
        if len(found := _often(found)) == 1 and found <= known:
            out.append((m[0][i:], *found))
    for m in re.finditer(r"(?<![A-Za-z0-9_.\-])[A-Za-z]{5,}(?![A-Za-z0-9_\-])", text):
        word = m[0].casefold()
        if word in _english_words() or word in _typo_words():
            continue
        near = [w for w in _one_slip(word, _english_words()) if english[w] >= 100 * english[word]]
        near = [w for w in near if sorted(w) == sorted(word)] or near  # inpust: inputs, every letter is there, not input
        if len(near) == 1 and near[0] not in (word + "s", word[:-1] if word.endswith("s") else ""):
            out.append((m[0], "CANopen" if near[0] == "canopen" else near[0]))
    return tuple(out[:4])


@functools.cache
def _typo_words() -> frozenset[str]:
    return frozenset(_typo_data()["words"].split())


def mended(question: str) -> str:
    """The question with the likely words in place, for the rules that look for a word (meant)."""
    for typed, word in likely(question):
        question = question.replace(typed, word)
    return question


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
    text = re.sub(r"\b(?=[A-Z.-]*\d)[A-Z0-9]+[-.][A-Z0-9.-]+\b|\b\d[0-9A-Fa-f.]*h?\b|\b(?i:M0X|OMSX)\b", " ", text)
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
    if not switched and (_KIND.search(text) or _router().route(text) or re.search(r"M0X|OMSX", text, re.I)):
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
    return _name_pattern(frozenset(a for a, family in _offerable().items() if family not in scope.PROTOCOL_FAMILIES))


@functools.cache
def _reply_names(offered: tuple[str, ...]) -> re.Pattern:
    """What a reply may name: a product, or any name it was offered (OMX, the name of a protocol manual, too)."""
    import scope
    return _name_pattern(frozenset(a for a, family in _offerable().items() if family not in scope.PROTOCOL_FAMILIES) | set(offered))


def _name_pattern(out: frozenset[str]) -> re.Pattern:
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
    wanted, text = (alone, "") if (alone := language_alone(turn)) else language(turn)
    if not re.search(r"（以..回答）$", last):  # this function's own choice for `last`, not the customer's
        wanted = wanted or language(last)[0]
    last = plain(last)
    out = _joined(text.strip(), last, mvp_answer._FILLER, scope.PROTOCOL_FAMILIES) if text.strip() else last
    want = wanted or _written(text) or _written(last)
    if out is not None and want not in (None, _written(out)):
        out = f"{out}（{'請用' if wanted else '以'}{_IN[want]}回答）"
    return out if out is None or len(out) <= LONGEST else None


def _other_size(last: str, name: str) -> str:
    """The question without the amperes that say which one of another model it is (BVP 190A 那顆). An amount that is not
    said to be one of the model (LC1 30A 可以嗎) is the customer's condition and stays."""
    return re.sub(rf"({_models().pattern})\s*的?\s*\d+\s*(?:A|安培)\s*(?:的?\s*[這那]一?[顆款台]\s*|(?=的?機種|(?:model|version|one)\b))",
                  lambda m: m[0] if m[1].casefold() == name.casefold() else m[1] + " ", last, flags=re.I)


def several(text: str) -> bool:
    """The question names more than one product or model (OMS2E 和 OMS2C 差在哪). A product with its own whole model code
    (EV 的 EVDR-K045CQ) is one, and so is a series with the models the program put beside it (M0X（M1）)."""
    names_ = {m[0].casefold() for m in _models().finditer(re.sub(rf"(?<=[A-Za-z0-9])（{_models().pattern}(?:、{_models().pattern})*）", "", text, flags=re.I))}
    return sum(not any("-" in code and "-" not in n and code.startswith(n) for code in names_) for n in names_) > 1


def compares(question: str) -> bool:
    """`several`, of a follow-up in either of its two questions, each read by itself."""
    return any(several(x) for x in about(question) or (question,))


def _joined(turn: str, last: str, filler: re.Pattern, protocols) -> str | None:
    if len(turn) > (40 if _written(turn) == "zh" else 60):
        return None
    turn, last = (re.sub("[０-９Ａ-Ｚａ-ｚ－]+", lambda m: unicodedata.normalize("NFKC", m[0]), _parted(x)) for x in (turn, last))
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
        if len(was) < 2 and not compares(last):  # one product takes the place of one: OMS1 for both would be OMS1 against OMS1
            swapped = _models().sub(model[0], _other_size(last, model[0])) if old else f"{model[0]} {last}"
            if not (was - set(route(body))) & set(route(swapped)):
                if rest.casefold() in filler.sub("", (about(last) or [last])[0]).casefold():  # the last question itself, never one further back
                    return swapped
                last = swapped
    if mine and not mine & (theirs := set(keys(last))) and len(theirs) == 1:  # another number: the old one's rows stay out
        was = theirs.pop()
        written = re.sub(_OBJECT, lambda m: was if keys(m[0]) == [was] else m[0], reading(last))  # 6040H, 0x6040: as printed
        if was in written:
            last = written.replace(was, next(iter(mine)) if len(mine) == 1 else "")
            if len(mine) == 1 and not re.sub(r"[\W_]", "", filler.sub("", reading(body).replace(*mine, ""))):
                return last
    root = about(last)
    last = root[1] if root else last
    return f"{turn}（上一題：{last}）" if _written(turn + last) == "zh" else f"{turn} (previous question: {last})"
