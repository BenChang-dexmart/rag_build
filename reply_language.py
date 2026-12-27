"""The language a reply is written in, decided once for a request and in one place (DEXRAG_LANG=1; docs/briefs/2026-12-27/swarm15-spec.md, part L).

wrote(text): the language of a sentence. decide(records, message, wish): the reply's, from what the customer typed and from the wishes for a
language, one label a message, read by a model (wish.py) and kept in the record. Neither our own replies nor the question we make of a chat count.
ANSWER_IN: the decision, for the request that is being run. desk.lang and mvp4.lang answer it, in the web process and in the worker, so every
part of a reply is in one language. Loads no engine module."""
from __future__ import annotations

import contextvars
import re
import unicodedata

import asked

ANSWER_IN: contextvars.ContextVar[str | None] = contextvars.ContextVar("answer_in", default=None)  # "zh" or "en"; None: by the text, as without the switch

NONE, ENGLISH, CHINESE, ANOTHER, NO_LONGER = "none", "English", "Chinese", "another language", "no longer"
ENGLISH_ONCE, CHINESE_ONCE = "English for this one only", "Chinese for this one only"
LABELS = (NONE, ENGLISH, ENGLISH_ONCE, CHINESE, CHINESE_ONCE, ANOTHER, NO_LONGER)
_LASTS, _ONCE = {ENGLISH: "en", CHINESE: "zh"}, {ENGLISH_ONCE: "en", CHINESE_ONCE: "zh"}

# --- the language of a sentence ---------------------------------------------------------------------------------------
# words quoted from a screen, a label or a letter, and what stands in brackets: not the customer's own sentence. An apostrophe opens no quotation.
_QUOTED = re.compile(r"「[^」]*」|『[^』]*』|《[^》]*》|“[^”]*”|\"[^\"]*\"|(?<!\w)['‘][^'’]*['’](?!\w)|\([^)]*\)")
_HAN = re.compile(r"[\u3400-\u9fff]")
_ZH = re.compile(r"[的了嗎呢吧啊是怎哪我你您要請問這那幾還也都就把被想跟沒只會能不有在到先]|什麼|甚麼|多少|可以|如何|為何")  # the words a Chinese sentence is held together with
_EN = frozenset(
    "an the this that these those it its he she they them im my me we our us you your is are was were be been am do does did done has have had cant could will "
    "would should may might must not dont doesnt didnt isnt what whats which who whose when where why how there here and or but if then than because so of to at "
    "for from with without by about into after before between during while only also still again any some all both each every please want need tell show shows get "
    "says say said mean means same other too more less much many".split())
_EN_OR_NAME = frozenset("a i in on as can".split())  # English words too, but also a phase, a state or the bus: alone they prove nothing
_OTHER = frozenset(  # the same of other languages in Latin letters, none of them an English word
    "der das und ist nicht ein eine einen wie wo warum ich wir sie kann mit für auf bei le les des du est une et je nous vous pour avec dans quel quelle comment el los "
    "las del una es por para con cómo como qué que cuál dónde necesito il gli della di che sono non perché os da um uma não qual onde het een en hoe van voor niet".split())
_EITHER = frozenset("ok okay k yes yep no nope sure".split())  # typed in a chat of any language
_MARKED = re.compile(r"[\u00df-\u024f\u1e00-\u1eff]")  # a letter of Vietnamese, German, French ...; a unit (µs, Ω) has none
_SHORT = re.compile(r"[a-z]['’](?:s|t|re|m|ll|ve|d)\b", re.I)  # it's, don't
# Where a message has a sentence in both languages, the customer's own is the one that asks, else the one that speaks of the customer or to us: what is
# pasted in from a manual, a screen or a label does neither. (Chinese, English) each; the English is looked at between the Chinese.
_BE_DO = r"(?:is|are|was|were|does|did|can|could|will|would|should|do|have|has|must|may)"
_ASKS = (re.compile(r"什麼|甚麼|怎|嗎|呢|哪|多少|幾|如何|為何|誰|(\w)[不沒]\1"),
         re.compile(rf"\bwhat(?:['’]?s)?\b(?! the\b)|\bwhy\b|\b(?:how|where|when)(?:['’]?s| {_BE_DO})\b|\bhow (?:much|many|long|far|often)\b|\bhow to\b[^.?]*\?|"
                    rf"(?:^|[.;:!?])\s*(?:which|who)\b|(?:^|[.,;:!?]|\b(?:and|but|so|or)\b)\s*(?:is|are|does|did|{_BE_DO} (?:i|we|you|he|she|it|they|this|that|these|those|there|the|my|our))\b", re.I))
_SPEAKS = (re.compile(r"(?<!自)我|幫|懂|你們|麻煩|請問|解釋|翻譯|意思"), re.compile(r"\b(?:i|im|my|me|we|our|us|explain|translate|tell)\b", re.I))
_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?")
_SCRIPTS = {"LATIN", "CJK", "BOPOMOFO", "GREEK", "MICRO", "OHM", "KELVIN", "ANGSTROM", "MODIFIER"}  # of Chinese and English text and its units


def _words(text: str) -> list[str]:
    """The words in Latin letters, small: no code, no product, no signal name (CAN_H, STO, 0x6040, setPoint), unless all is typed in capitals."""
    ours = {n.casefold() for n in asked.registry_names()}
    shouted = not re.search(r"[a-z\u3400-\u9fff]", text)
    out = []
    for piece in re.findall(r"[^\s\u3000-\u9fff\uac00-\ud7af,;:!?()/，。？！；：、]+", text):
        piece = piece.strip(".'’\"“”-~…")
        if (shouted or piece[1:] == piece[1:].lower()) and piece.casefold() not in ours and _WORD.fullmatch(piece.replace("-", "")):
            out.append(re.sub(r"['’]", "", piece).casefold())
    return out


def _ends(text: str, words: list[str]) -> tuple[str, str]:
    """The languages of the first and of the last word: a sentence closes round the words of the other language in it."""
    ends = [m[0] for m in re.finditer(r"[\u3400-\u9fff]|[A-Za-z]+", text) if _HAN.match(m[0]) or m[0].casefold() in words]
    return tuple("zh" if _HAN.match(x) else "en" for x in (ends[0], ends[-1]))


def _whose(text: str) -> str | None:
    """The language of the part that asks, or speaks for the customer; None where both do or neither."""
    english = [x.strip() for x in re.split(r"[\u3000-\u9fff]+", text)]
    for zh_rx, en_rx in (_ASKS, _SPEAKS):
        zh, en = bool(zh_rx.search(text)), any(map(en_rx.search, english))
        if zh or en:
            return None if zh and en else "zh" if zh else "en"
    return None


def _judged(text: str) -> tuple[str | None, bool]:
    """(zh, en, other or None, whether it is a sentence and not only a word or two that could stand in a chat of any language)."""
    if {unicodedata.name(c, "LATIN").split(" ")[0].split("-")[0] for c in text if c.isalpha() and c not in "のー"} - _SCRIPTS:
        return "other", True  # kana, Hangul, Cyrillic, Thai ...
    words = _words(text)
    en = sum(w in _EN for w in words) + len(_SHORT.findall(text))
    if _HAN.search(text):
        zh, ends = len(_ZH.findall(text)), _ends(text, words)
        if not en or zh and ends == ("zh", "zh"):
            return "zh", True
        if not zh and ends[0] == ends[1]:
            return "en", True  # Chinese names in an English sentence
        whose = _whose(text) or ("en" if ends == ("en", "en") else None)
        return whose or ("zh" if zh or ends[0] == "zh" else "en"), whose is not None  # not told: the chat so far says it
    if sum(w in _OTHER or bool(_MARKED.search(w)) for w in words) > en:
        return "other", True
    words = [w for w in words if w not in _EITHER]
    if not words or asked.codes_only(text):
        return None, False
    return "en", en > 0 or len(words) > 3 or len(words) > 2 and not _EN_OR_NAME.isdisjoint(words)


def wrote(text: str) -> str | None:
    """zh, en, other, or None: a model, a code, a number, ok, or a word or two that say nothing of the language the customer writes."""
    text = unicodedata.normalize("NFKC", text)
    for part in (_QUOTED.sub(" ", text), text):
        said, sure = _judged(part)
        if said:
            return said if sure else None
    return None


# --- the language of the reply ----------------------------------------------------------------------------------------
def label(record: dict) -> str | None:
    """The wish of a message that has been answered; None for none, and where nothing was kept of it."""
    said = ((record.get("trace") or {}).get("lang") or {}).get("wish")
    return said if said != NONE else None


def _asked_back(record: dict) -> bool:
    return ((record.get("view") or {}).get("body") or {}).get("desk") in ("model", "detail")


def _of_this_question(records: list[dict]) -> str | None:
    """A wish for one question whose reply was our ask-back: what is said to the ask-back is still that question."""
    for r in reversed(records):
        if not _asked_back(r):
            return None
        if said := label(r):
            return _ONCE.get(said)
    return None


def decide(records: list[dict], message: str, wish: str | None = None) -> tuple[str, bool]:
    """(zh or en, whether the reply says that we can answer in these two only). `records`: the conversation's, the oldest first; `wish`: the label
    of `message`. The wish of this message, else the one that still holds, else the language of this message, else that of the newest message
    that has one. Words of either language alone (hello, baud rate) count when nothing else does; nothing at all is Chinese."""
    if want := (_LASTS | _ONCE).get(wish):
        return want, False
    typed = [message, *(r.get("question") or "" for r in reversed(records))]
    cannot = wish == ANOTHER or wrote(message) == "other"
    if want := None if wish == NO_LONGER else _of_this_question(records) or _LASTS.get(
            next((x for r in reversed(records) if (x := label(r)) in (ENGLISH, CHINESE, NO_LONGER)), None)):
        return want, cannot
    for said in typed:
        if lg := wrote(said):
            return "zh" if lg == "zh" else "en", cannot
    return "en" if any(_judged(unicodedata.normalize("NFKC", x))[0] == "en" for x in typed) else "zh", cannot
