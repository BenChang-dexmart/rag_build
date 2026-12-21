"""The service desk (desk.py; docs/briefs/2026-12-21/service-flow.md): the front door's 13 kinds of turn, the turns it must
leave to the engine, and the four sections. Sentences written for this test."""
import copy
import json
import re

import pytest

import desk

FRONT = {
    "hello": ["你好", "哈囉～有人在嗎？", "您好，請問可以問什麼？", "你可以幫我做什麼", "hi there!", "What can you do?", "妳好👋", "尼好", "這個怎麼用？", "你是真人嗎", "Hello, who are you?"],
    "thanks": ["謝謝", "謝拉～", "好的，感謝您的幫忙！", "thx", "Thank you so much!", "了解，謝謝你", "沒問題了，掰掰", "👍", "OK thanks", "3Q"],
    "human": ["我要找真人", "可以轉人工嗎？", "幫我轉客服", "我想跟工程師講話", "不要機器人！！", "I want to talk to a human", "customer service please", "找你們的技術人員", "speak to an engineer", "請幫我接專人", "BVP 我問很多次了，直接轉人工"],
    "sales": ["我要找業務", "請幫我轉業務", "請業務跟我聯絡", "跟業務談", "I'd like to talk to sales", "轉接業務"],
    "danger": ["馬達冒煙了！！", "驅動器起火了怎麼辦", "同事剛剛觸電了", "機台有焦味一直冒煙", "有人受傷了", "The drive is smoking", "there is a burning smell from the motor", "my colleague got an electric shock",
               "控制器冒菸", "BVP 冒煙了，警報碼是多少", "手被夾傷流血", "help, it caught fire", "摸到外殼會麻", "插電就爆炸了"],
    "offtopic": ["今天天氣如何？", "講個笑話來聽", "台積電股價會漲嗎", "推薦附近好吃的餐廳", "Tell me a joke", "What's the weather today?", "你好，幫我寫一首詩", "大樂透開什麼", "who is the president of France"],
    "unclear": ["？？？", "。。。", "😀😀", "asdfghjkl", "asdasd", "ㄅㄆㄇㄈ", "!!!", "ä½\xa0å¥½"],
}
# 5-10: questions the engine answers, asks back on, hands off or sends to sales as before
ENGINE = {
    "5 lookup": ["BVP 的 04-01 出廠值是多少", "EVDR ALM 閃三下是什麼", "OMS2 max current?", "DEV CN7 第 5 腳定義", "LC1 的 1400h 是啥", "M1 額定電壓幾伏啊", "ev 的 08-03 怎摸設"],
    "6 no model": ["額定電壓是多少", "過電流警報怎麼解除", "這台馬達轉速上限?", "參數怎麼還原", "what is the rated voltage", "編馬器線怎麼接", "加速時間在哪設"],
    "7 high risk": ["DEV 站號怎麼撥", "SW2 撥碼設 3 號", "BVP 電源線接哪幾腳", "how do I set the node ID on DEV", "TPDO1 mapping 預設", "CN1 怎麼接線"],
    "8 not in the manuals": ["OMS2 外殼是什麼顏色", "BVP 的 99-99 參數", "DEV 的 MTBF", "drive paint colour?", "RMS1 重心位置", "M1 螺絲鎖幾牛頓"],
    "9 judgement": ["馬達一直抖是壞了嗎", "驅動器燒掉了要怎麼送修", "幫我選一台 2 公斤負載的關節", "可以跟西門子 PLC 相容嗎", "why does my motor vibrate", "跑一跑就停掉"],
    "10 sales matters": ["BVP 一台多少錢", "交期多久", "保固幾年", "有庫存嗎", "可以給樣品嗎", "How much is the OMS1?"],
}
MIXED = """你好，BVP 04-01 預設多少
過熱警報碼是多少
短路保護怎麼設定
哈囉 請問 DEV 的 CN7 第 3 腳是什麼
謝謝，那 EV 的 08-02 呢
好的，那 M1 的額定電流是多少？
Hi, what is the rated voltage of OMS1?
Thanks! And the encoder resolution?
hello can you tell me what alarm 5 means
馬達過熱警報碼是多少
怎麼避免觸電
要怎麼防止有人觸電
What is the risk of electric shock with the cover open
手冊上觸電標示代表什麼
為了防止起火，保險絲要選幾安培
接地沒接會不會觸電
沒有冒煙，只是過電流警報
編碼器線受傷會出現哪個警報
漏電斷路器要選多大
防爆等級是多少
爆炸性氣體環境可以用嗎
電流衝到上限會觸發什麼警報
上電到 Servo ON 要多久
How to avoid electric shock when wiring the drive
What does the electric shock warning label mean
Is there a smoke test procedure in the manual
What is the shock and vibration rating
overheat alarm code?
短路警報是幾號
燒錄韌體的步驟
工程師模式密碼是多少
人工歸零怎麼做
轉接頭的腳位定義
轉接板型號是什麼
不用轉真人，直接告訴我 04-01 是多少
How does the drive talk to the host controller?
operator panel 怎麼接
運轉時環境溫度上限
作業溫度範圍
今天早上驅動器跳 E05 是什麼意思
程式要怎麼寫才能讓馬達轉一圈
Can I translate the encoder counts to degrees?
可以用 24V 嗎
ok 的燈號是什麼顏色
請問一下 STO 是什麼
開機後 LED 火紅色一直閃
flash memory 可以寫幾次
What can you tell me about the brake output?
股東會？不是，我是問 CANopen 的 1001h""".splitlines()


@pytest.mark.parametrize("kind", FRONT)
def test_the_front_door_takes_a_turn_that_is_no_lookup(kind):
    assert len(set(FRONT[kind])) >= 6
    assert {q: desk.front(q) for q in FRONT[kind]} == dict.fromkeys(FRONT[kind], kind)


def test_a_question_for_the_manuals_always_reaches_the_engine():
    asked = MIXED + [q for qs in ENGINE.values() for q in qs]
    assert len(MIXED) >= 40 and all(len(qs) >= 6 for qs in ENGINE.values())
    assert {q: k for q in asked if (k := desk.front(q))} == {}


def test_long_repeated_input_is_decided_at_once():
    for q in ("你好" * 250, "hi" * 250, "謝" * 500, "的" * 500, "asdf " * 100, "冒煙" * 250):
        desk.front(q)


def reply(status="answer", text="", claims=(), **kw):
    return {"status": status, "reply": text, "claims": list(claims)} | kw


def claim(text, title="BVP 手冊", pages=(3, 3)):
    return {"text": text, "title": title, "doc_id": "d", "pages": list(pages), "quote": "q"}


def test_an_answer_keeps_every_claim_note_and_page_and_the_reply():
    r = reply(text="（推論）您未寫明型號，以下依 BVP 手冊回答。\n1. 甲為 5 A。（BVP 手冊，第 3 頁）\n注意：手冊此處前後記載不一致，尚待工程部確認。\n"
                   "2. 乙為 5 A。（DEV 手冊，第 4–5 頁）\n3. 丙為 6 A。（BVP 手冊，第 3 頁）\n這部分需要工程部確認，建議轉給工程部。",
              claims=[claim("甲為 5 A。"), claim("乙為 5 A。", "DEV 手冊", (4, 5)), claim("丙為 6 A。")], flow={"next": "handoff"})
    before = copy.deepcopy(r)
    out = desk.layout(r, "電流多少")
    assert r == before
    assert out["sections"]["answer"] == [{"text": "甲為 5 A。", "refs": [1]}, {"text": "乙為 5 A。", "refs": [2]}, {"text": "丙為 6 A。", "refs": [1]}]
    assert out["sections"]["sources"] == [{"n": 1, "title": "BVP 手冊", "page": "第 3 頁"}, {"n": 2, "title": "DEV 手冊", "page": "第 4–5 頁"}]
    assert [(n["item"], n["text"][:4]) for n in out["sections"]["notes"]] == [(None, "（推論）"), (1, "注意：手"), (None, "這部分需")]
    assert re.findall("【(.*?)】", out["text"]) == ["答案", "說明", "出處", "下一步"] and "（第 1 項）注意" in out["text"]


def test_sections_without_content_are_left_out():
    out = desk.layout(reply(text="It is 5 A.（BVP Manual，p. 3）", claims=[claim("It is 5 A.", "BVP Manual")]), "How many A?")
    assert re.findall(r"(?m)^\[([A-Z].*?)\]$", out["text"]) == ["Answer", "Sources", "Next step"]


def test_a_reply_laid_out_otherwise_is_shown_whole():
    r = reply(text="Manual evidence\n[1] x（A，p. 1）", claims=[claim("y")])
    assert [a["text"] for a in desk.layout(r, "why")["sections"]["answer"]] == [r["reply"]]


def test_the_fixed_sentences_are_the_engines():
    import hr
    import mvp4
    assert (desk.CLARIFY, desk.ABSTAIN) == (mvp4.CLARIFY, mvp4.ABSTAIN)
    for lg in ("zh", "en"):
        assert hr.intro(["dip"], lg).endswith(desk.HANDED[lg])


def test_the_attached_table_stays_whole_and_nobody_is_said_to_have_it():
    import hr
    table = "上一行\n\n| 站號 | SW1 |\n|---|---|\n| 1 | ON |\n\n下一行"
    for lg, q, cap in (("zh", "站號", "BVP 手冊，第 3–4 頁 站號 > 表"), ("en", "node id", "BVP Manual，p. 3 Node > Table")):
        r = reply("abstain", f"{hr.intro(['dip'], lg)}\n\n{cap}\n{table}\n\n{cap}\n{table}", route="hr_handoff", handoff={"tables": [{"text": table}] * 2})
        out = desk.layout(r, q)
        assert out["desk"] == "highrisk" and [n["text"] for n in out["sections"]["notes"]] == [cap + "\n" + table] * 2
        assert len(out["sections"]["sources"]) == 1 and out["text"].count(table) == 2
        assert "已轉" not in out["text"] and "Referred" not in out["text"]


def test_an_ask_back_offers_the_models_of_the_question():
    state = lambda *c: {"pending": "q", "candidates": list(c)}  # noqa: E731
    every = ["AFS", "BVP", "DEV", "EV", "LC1", "M1", "OMS1", "OMS2", "OMJ1", "RMS1"]
    generic = reply("clarify", desk.CLARIFY["zh"])
    assert sorted(desk.options(generic)) == sorted(every)
    assert desk.options(generic | {"state": state("DEV", "M0X", "BVP", "OMSX")}) == ["DEV", "M0X", "BVP", "OMSX"]
    assert desk.options(generic | {"state": state("OMS1", "DEV 系列（CANopen 手冊）", "通用章與協定手冊")}) == ["OMS1", "DEV"]
    assert desk.options(generic | {"state": state("OMS1", "DEV series (CANopen manual)")}) == ["OMS1", "DEV"]
    assert desk.options(generic | {"trace": {"s1": {"groups": {"EV": [], "BVP": ["5"]}}}}) == ["EV", "BVP"]
    assert "可選型號：EV、BVP" in desk.layout(generic | {"trace": {"s1": {"groups": {"EV": [], "BVP": []}}}}, "電壓")["text"]


def test_non_answers_say_what_was_searched_and_what_comes_next():
    miss = reply("abstain", desk.ABSTAIN["zh"], flow={"next": "finish"}, trace={"route": ["bvp"]})
    assert "已查詢 BVP 手冊，沒有找到" in desk.layout(miss, "顏色")["text"]
    judge = desk.layout(miss | {"flow": {"next": "handoff"}}, "為什麼抖")
    assert judge["desk"] == "engineer" and all(w in judge["text"] for w in ("型號", "警報碼", "現象", "接線方式"))
    own = desk.layout(reply("abstain", "M0X 系列尚待工程部確認。"), "M0X")
    assert "M0X 系列尚待工程部確認。" in own["text"]
    assert desk.layout(reply(text="請洽業務。", route="business"), "多少錢")["desk"] == "sales"


ONLY = ["OMS2C 是用哪種通訊？", "OMS2 型號裡的 C 和 E 代表什麼？", "OMS2E 走 CAN 還是 EtherCAT", "Which communication does the OMS2C use?",
        "OMS2E-N015RE 的通訊介面是什麼"]
ALSO = ["OMS2C 用哪種通訊？最大輸出電流是多少", "OMS2E 是什麼通訊，站號怎麼設", "What protocol does the OMS2E use and what is its rated voltage?",
        "OMS2C 和 OMS1C 各用哪種通訊", "OMS2C 支援哪種通訊協定"]
NOT = ["OMS1C 是用哪種通訊？", "OMJ1E 走 CAN 還是 EtherCAT", "OMS1 型號的 C 代表什麼", "OMS2C 最大輸出電流是多少", "OMS2C 的通訊速率是多少",
       "OMS2 用哪種通訊", "OMS2E 的 EtherCAT 站號怎麼設", "OMS2C 通訊異常是哪個警報", "What does the E in OMJ1E stand for?",
       "OMS2 CAN 接頭第 1 腳是什麼", "Can the OMS2C run at 48 V?", "OMS2C 通訊參數是哪一個",
       "OMS2C 支援 CANopen 嗎", "Does the OMS2C support CANopen?", "OMS2E 支援 CiA402 嗎", "OMS2C 是 CANopen 還是 MIT"]


def test_the_confirmed_fact_answers_only_its_own_question():
    assert {q: desk.front(q) for q in ONLY} == dict.fromkeys(ONLY, "confirmed")
    for q in ONLY:
        out = desk.front_reply("confirmed", q)
        assert [a["text"] for a in out["sections"]["answer"]] == [desk._facts()["oms2-code-comm"][out["lang"]]]
        assert [(s["title"], s["page"]) for s in out["sections"]["sources"]] == [
            ("公司確認（2026-12-21）" if out["lang"] == "zh" else "Confirmed by the company (2026-12-21)", "")]
        assert not re.search(r"第 \d+ 頁|p\. \d", out["text"])


def test_with_another_question_the_fact_is_a_note_beside_the_manuals_answer():
    for q in ALSO:
        assert desk.front(q) is None and desk.confirmed(q)
        lg = desk.lang(q)
        page = "第 3 頁" if lg == "zh" else "p. 3"
        out = desk.layout(reply(text=f"甲（BVP 手冊，{page}）", claims=[claim("甲")]), q)
        fact = desk._facts()["oms2-code-comm"][lg]
        assert [a["text"] for a in out["sections"]["answer"]] == ["甲"] and out["sections"]["notes"][-1]["text"] == fact
        assert [s["page"] for s in out["sections"]["sources"]] == [page, ""] and out["text"].count(fact) == 1


def test_no_other_question_gets_the_confirmed_fact():
    assert {q for q in NOT + MIXED if desk.confirmed(q)} == set()


def every_text():
    for lg, q in (("zh", "問"), ("en", "ask")):
        for k in desk.FRONT:
            yield lg, desk.front_reply(k, q)["text"]
        for c in desk.TROUBLE:
            yield lg, desk.trouble(c, q)["text"]
        for w in ("empty", "chars", "encoding"):
            yield lg, desk.rejected(w, q, 500)["text"]
        for r in (reply("abstain", desk.ABSTAIN[lg], flow={"next": n}) for n in ("finish", "handoff")):
            yield lg, desk.layout(r, q)["text"]
        yield lg, desk.layout(reply("clarify", desk.CLARIFY[lg]), q)["text"]


def test_no_sentence_claims_a_hand_over_or_an_unconfirmed_contact():
    for lg, t in every_text():
        assert not re.search(r"已(?:經|為您)*轉|Referred|has been (?:sent|forwarded)|\d{2,4}-\d{3,}|@|小時內|分鐘內|within \d+|工作天", t), t
        assert re.search("【下一步】" if lg == "zh" else r"\[Next step\]", t), t
        if lg == "en":
            assert set(re.findall("[一-鿿]+", t)) <= {"轉人工", "建立工單", "重試"}, t


def test_contact_lines_are_shown_only_when_filled():
    contact = {"phone": "合成電話", "email": None, "hours": "", "reply_time": None}
    assert [n["text"] for n in desk.front_reply("human", "找真人", contact)["sections"]["notes"]] == ["電話：合成電話"]
    assert desk.front_reply("hello", "你好", contact)["sections"]["notes"] == []


def test_an_open_question_survives_small_talk():
    st = {"pending": "電壓多少", "candidates": [], "inferred": False}
    assert desk.front_reply("unclear", "？？", None, st)["state"] == st
    assert "state" not in desk.front_reply("human", "找真人", None, st)
    json.dumps(desk.front_reply("hello", "hi"))
