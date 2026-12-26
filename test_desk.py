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
    "human": ["我要找真人", "可以轉人工嗎？", "幫我轉客服", "我想跟工程師講話", "不要機器人！！", "I want to talk to a human", "customer service please", "找你們的技術人員", "speak to an engineer", "請幫我接專人", "我問很多次了，直接轉人工"],
    "sales": ["我要找業務", "請幫我轉業務", "請業務跟我聯絡", "跟業務談", "I'd like to talk to sales", "轉接業務"],
    "danger": ["馬達冒煙了！！", "驅動器起火了怎麼辦", "同事剛剛觸電了", "機台有焦味一直冒煙", "有人受傷了", "The drive is smoking", "there is a burning smell from the motor", "my colleague got an electric shock",
               "控制器冒菸", "BVP 冒煙了，警報碼是多少", "手被夾傷流血", "help, it caught fire", "摸到外殼會麻", "插電就爆炸了",
               "照手冊接線後冒煙", "馬達測試時冒煙", "警告燈亮，馬達冒煙", "馬達不會轉而且冒煙", "手被夾住", "馬達夾住我的手", "是不是冒煙了？", "Help, fire!", "漏電了", "有燒焦味", "My drive is smoking, what should I do?"],
    "offtopic": ["今天天氣如何？", "講個笑話來聽", "台積電股價會漲嗎", "推薦附近好吃的餐廳", "Tell me a joke", "What's the weather today?", "你好，幫我寫一首詩", "大樂透開什麼", "who is the president"],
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
股東會？不是，我是問 CANopen 的 1001h
BVP 我問很多次了，直接轉人工
下雨天戶外可以用嗎，防水等級幾級
今天天氣很熱，加減速要不要調慢
頭痛，剛性怎麼調
How do I connect to the operator panel?
我找業務買的 BVP，額定電壓是多少
人工客服說 04-01 是 5 對嗎
謝謝，那剛性呢
你好，可以防水嗎
業務說可以調剛性，是真的嗎
The sales guy said it is waterproof, right?
音樂播放時會有雜訊嗎""".splitlines()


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
    r = reply(text="（推論）未辨識到型號，以下依 BVP 手冊回答。\n1. 甲為 5 A。（BVP 手冊，第 3 頁）\n注意：手冊此處前後記載不一致，尚待工程部確認。\n"
                   "2. 乙為 5 A。（DEV 手冊，第 4–5 頁）\n3. 丙為 6 A。（BVP 手冊，第 3 頁）\n這部分需要工程部確認，建議轉給工程部。",
              claims=[claim("甲為 5 A。"), claim("乙為 5 A。", "DEV 手冊", (4, 5)), claim("丙為 6 A。")], flow={"next": "handoff"})
    before = copy.deepcopy(r)
    out = desk.layout(r, "電流多少")
    assert r == before
    assert out["sections"]["answer"] == [{"text": "甲為 5 A。", "refs": [1]}, {"text": "乙為 5 A。", "refs": [2]}, {"text": "丙為 6 A。", "refs": [1]}]
    assert out["sections"]["sources"] == [{"n": 1, "title": "BVP 手冊", "page": "第 3 頁"}, {"n": 2, "title": "DEV 手冊", "page": "第 4–5 頁"}]
    assert [(n["item"], n["text"][:4]) for n in out["sections"]["notes"]] == [(None, "未辨識到"), (1, "注意：手"), (None, "這部分需")]
    assert re.findall("【(.*?)】", out["text"]) == ["答案", "說明", "出處", "下一步"] and "（第 1 項）注意" in out["text"]


def test_the_customer_never_sees_the_inference_mark_and_the_reply_keeps_it():
    import infer_scope
    for lg, page in (("zh", "第 3 頁"), ("en", "p. 3")):
        for scope, gate in (("dev", "product"), ("canopen", "protocol")):
            lead = infer_scope.lead(scope, gate, lg)
            r = reply(text=f"{lead}\n甲（BVP 手冊，{page}）", claims=[claim("甲")])
            out = desk.layout(r, "電流" if lg == "zh" else "current")
            said = lead.removeprefix("（推論）").removeprefix("(Inferred) ")
            assert said != lead and out["sections"]["notes"] == [{"text": said, "item": None}]
            assert lead not in out["text"] and said in out["text"] and r["reply"].startswith(lead)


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
        assert not re.search("已轉|尚未轉交|Referred|been sent", out["text"])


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
        "OMS2E-N015RE 的通訊介面是什麼", "OMS2 的 E 尾碼是什麼意思"]
ALSO = ["OMS2C 用哪種通訊？最大輸出電流是多少", "OMS2E 是什麼通訊，站號怎麼設", "What protocol does the OMS2E use and what is its rated voltage?",
        "OMS2C 和 OMS1C 各用哪種通訊", "OMS2C 支援哪種通訊協定"]
NOT = ["OMS1C 是用哪種通訊？", "OMJ1E 走 CAN 還是 EtherCAT", "OMS1 型號的 C 代表什麼", "OMS2C 最大輸出電流是多少", "OMS2C 的通訊速率是多少",
       "OMS2 用哪種通訊", "OMS2E 的 EtherCAT 站號怎麼設", "OMS2C 通訊異常是哪個警報", "What does the E in OMJ1E stand for?",
       "OMS2 CAN 接頭第 1 腳是什麼", "Can the OMS2C run at 48 V?", "OMS2C 通訊參數是哪一個",
       "OMS2C 支援 CANopen 嗎", "Does the OMS2C support CANopen?", "OMS2E 支援 CiA402 嗎", "OMS2C 是 CANopen 還是 MIT",
       "What does the E on the OMS2 display mean?", "What does LED C on the OMS2 mean", "OMS2 E 是什麼警報", "OMS2 溫度 80 C 代表什麼"]
# a hazard word in a question the manuals answer: the engine, no warning / not clear which: the engine, the warning first
LOOKED_UP = ["冒煙時驅動器會輸出什麼警報碼", "爆炸圖在哪一頁", "火災警報連動 DI 怎麼設", "沒有冒煙，只是過電流警報", "漏電斷路器要選多大",
             "怎麼避免觸電", "手冊上觸電標示代表什麼", "失控(runaway)代表什麼", "怎麼避免觸電，手冊有寫嗎",
             "冒煙的時候會顯示什麼警報", "速度失控時會跳什麼警報", "What does the electric shock warning label mean"]
UNSURE = ["馬達冒煙會是什麼原因", "如果冒煙了，會跳哪個警報", "BVP 為什麼起火", "Why does the drive smoke?", "爆炸會影響編碼器嗎", "漏電是哪一條線的問題",
          # an alarm looked up beside it, in another clause; what a person is to do then
          "BVP PWR 燈閃三下代表什麼？驅動器有燒焦味", "驅動器冒煙，燈閃三下是什麼意思", "馬達停不下來，AL05 代表什麼？", "手臂現在停不下來！AL05 是什麼意思",
          "手冊上說按急停就會停，可是急停沒反應", "The motor won't stop, what does alarm 5 mean?", "the drive is smoking, what does alarm 5 mean?",
          "那停不下來呢（上一題：DEV AL05 代表什麼？）", "马达停不下来，AL05 代表什么", "馬達失控，如何避免撞到人",
          "觸電的時候要怎麼處理", "漏電的時候要怎麼做", "著火時該怎麼處理", "馬達冒煙時要怎麼處理", "手臂停不下來時怎麼處理", "失控時怎麼辦",
          "急停沒反應時怎麼辦", "馬達失控的時候怎麼緊急關掉", "触电的时候要怎么处理"]


def test_a_hazard_that_may_be_real_gets_the_warning_and_the_manuals():
    assert {q: (desk.front(q), desk.danger(q)) for q in LOOKED_UP} == dict.fromkeys(LOOKED_UP, (None, None))
    assert {q: (desk.front(q), desk.danger(q)) for q in UNSURE} == dict.fromkeys(UNSURE, (None, "unsure"))
    for q in UNSURE:
        page = "第 3 頁" if desk.lang(q) == "zh" else "p. 3"
        out = desk.layout(reply(text=f"甲（BVP 手冊，{page}）", claims=[claim("甲")]), q)
        assert out["warning"] == desk.SAFETY[out["lang"]] and out["text"].startswith(out["warning"])
        assert [a["text"] for a in out["sections"]["answer"]] == ["甲"]
    assert "warning" not in desk.layout(reply(text="甲（BVP 手冊，第 3 頁）", claims=[claim("甲")]), LOOKED_UP[0])


def test_a_value_the_manuals_do_not_print_is_not_found_and_a_judgement_goes_to_an_engineer():
    hand = lambda q, nxt="handoff": desk.layout(reply("abstain", desk.ABSTAIN[desk.lang(q)], flow={"next": nxt}), q)["desk"]  # noqa: E731
    for q in ("What is the MTBF of this drive?", "What's the max operating altitude?", "CAN 線最長可以拉多少公尺", "重量是多少", "MTBF 幾小時"):
        assert hand(q) == "notfound", q
    for q in ("可以跟西門子 PLC 相容嗎", "馬達為什麼一直抖", "散熱片要多大", "Is PROFINET supported?", "多久要更換一次", "電流多少適合這個負載"):
        assert hand(q) == "engineer", q
    assert hand("負載 5 公斤要多少扭矩", "sizing") == "engineer"


def test_the_confirmed_fact_answers_only_its_own_question():
    assert {q: desk.front(q) for q in ONLY} == dict.fromkeys(ONLY, "confirmed")
    for q in ONLY:
        out = desk.front_reply("confirmed", q)
        assert len(out["sections"]["answer"]) == 1 and out["sections"]["answer"][0]["text"].endswith(desk._facts()["oms2-code-comm"][out["lang"]])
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


def test_the_fact_is_the_answer_when_the_engine_has_none():
    fact = desk._facts()["oms2-code-comm"]
    for q, said in (("OMS2C 跟 OMS2E 差在哪", ""), ("OMS2C 和 OMS2E 有什麼不同？", ""), ("What is the difference between OMS2C and OMS2E?", ""),
                    ("我買 OMS2E 是走 CAN 嗎", "OMS2E 是 EtherCAT，不是 CAN（CANBUS）。"), ("OMS2C 支援哪種通訊協定", "OMS2C 是 CAN（CANBUS），不是 EtherCAT。")):
        lg = desk.lang(q)
        for r in (reply("abstain", desk.ABSTAIN[lg], flow={"next": "finish"}), reply("abstain", desk.ABSTAIN[lg], flow={"next": "ask_product"}),
                  reply("abstain", desk.ABSTAIN[lg], flow={"next": "handoff"}), reply("clarify", desk.CLARIFY[lg])):
            out = desk.layout(r, q)
            assert [a["text"] for a in out["sections"]["answer"]] == [said + fact[lg]] and out["sections"]["notes"] == []
            assert len(out["sections"]["sources"]) == 1 and "2026-12-21" in out["sections"]["sources"][0]["title"]
            assert desk.CANNOT[lg] not in out["text"] and out["options"] == [] and "state" not in out
    out = desk.layout(reply("abstain", desk.ABSTAIN["en"], flow={"next": "finish"}), "我買 OMS2E 是走 CAN 嗎（請用英文回答）")  # English please, after the fact
    assert (out["desk"], out["sections"]["answer"][0]["text"]) == ("confirmed", "The OMS2E is EtherCAT, not CAN (CANBUS). " + fact["en"])
    for q in ("OMS2C 跟 OMS2E 差在哪", "What is the difference between OMS2C and OMS2E?"):  # the manuals first
        assert desk.front(q) is None
        page = "第 3 頁" if desk.lang(q) == "zh" else "p. 3"
        out = desk.layout(reply(text=f"甲（BVP 手冊，{page}）", claims=[claim("甲")]), q)
        assert [a["text"] for a in out["sections"]["answer"]] == ["甲"] and out["sections"]["notes"][-1]["text"] == fact[desk.lang(q)]
    for q in ("OMS2E 是什麼通訊，重量是多少", "OMS2 警報代碼 E 代表什麼", "我的型號是 OMS2，螢幕出現 E 是什麼意思", "OMS2E 編碼器是什麼通訊",
              "OMS2E 的韌體用什麼介面更新"):  # something else is asked: the fact is no answer to it
        out = desk.layout(reply("abstain", desk.ABSTAIN["zh"], flow={"next": "finish"}), q)
        assert desk.front(q) is None and "EtherCAT" not in out["sections"]["answer"][0]["text"] and desk.CANNOT["zh"] in out["text"], q
    assert desk.confirmed("OMS2 警報代碼 E 代表什麼") is desk.confirmed("我的型號是 OMS2，螢幕出現 E 是什麼意思") is None
    for q in ("OMS2C 跟 OMS2E 額定電流差多少", "OMS2C 跟 OMS2E 的重量有什麼不同", "OMS1C 跟 OMS1E 差在哪", "OMS2 跟 OMS1 差在哪"):
        assert desk.confirmed(q) is None


def test_not_found_without_a_model_asks_for_the_model():
    for q, route in (("最大連續電流多少安培", []), ("CAN 速率參數是哪個號碼", ["canopen"]), ("How fast can I run this drive?", [])):
        out = desk.layout(reply("abstain", desk.ABSTAIN[desk.lang(q)], flow={"next": "ask_product"}, trace={"route": route, "searched": ["x"]}), q)
        assert out["desk"] == "model" and out["options"] == desk.options({}) and len(out["options"]) > 5
        assert "沒有找到" not in out["text"] and "did not find" not in out["text"]
        assert out["state"] == {"pending": q, "candidates": desk.options({}), "inferred": False}
    named = desk.layout(reply("abstain", desk.ABSTAIN["zh"], flow={"next": "ask_product"}, trace={"route": ["bvp"]}), "BVP 顏色")
    assert named["desk"] == "notfound"


def test_a_name_that_looks_like_a_model_and_a_second_time_are_not_asked_back():
    miss = {lg: reply("abstain", desk.ABSTAIN[lg], flow={"next": "ask_product"}, trace={"route": [], "searched": ["x"]}) for lg in ("zh", "en")}
    for q in ("PJI 的最大電流多少", "OMS1E 額定電壓是多少", "ELV 的重量", "M0X 最高轉速", "oms1e 最大電流", "What is the peak current of the PJI?"):
        out = desk.layout(miss[desk.lang(q)], q)
        assert out["desk"] == "notfound" and out["options"] == [] and "state" not in out and "轉人工" in out["text"], q
    for q in ("CAN bus 鮑率最高多少", "馬達的 MTBF 是多少小時", "防水等級是 IP65 嗎", "RS485 最長幾公尺", "1001h 是什麼", "警報 E05 是什麼", "CN7 第 3 腳"):
        assert desk.layout(miss["zh"], q)["desk"] == "model", q
    assert desk.layout(miss["zh"], "不知道 最大電流多少", again=True)["desk"] == "notfound"


def test_only_a_model_joins_a_question_left_by_not_found():
    left = {"pending": "最大電流多少", "candidates": desk.options({}), "inferred": False}
    for q in (*desk.options({}), "bvp", "OMS2C-N015RE", "我用的是 BVP", "型號是 EVDR", "PJI", "It's a DEV"):
        assert desk.joined(q, left) == {"pending": "最大電流多少", "candidates": [], "inferred": False}, q
    for q in ("BVP 最大電壓", "有沒有 STEP 檔", "BVP 的 04-01", "額定轉速", "不知道", "STEP", "DEV 呢，重量多少"):
        assert desk.joined(q, left) is None, q
    for st in (None, {"pending": "x", "candidates": ["DEV", "BVP"], "inferred": False}, {"pending": "x", "inferred": True}):
        assert desk.joined("BVP 最大電壓", st) is st  # the engine's own ask-back: as before


def test_one_value_per_series_shows_each_with_its_source_and_asks_for_the_model():
    names = ["AFS", "BVP", "DEV", "EV", "LC1", "M1", "OMS1", "OMS2", "OMJ1", "RMS1", "M0X"]
    claims = [claim(f"{n} 為 {i} A。", f"{n} 手冊", (i, i)) for i, n in enumerate(names, 1)]
    text = "未辨識到型號，以下列出各系列手冊的值。\n" + "\n".join(f"{i}. {c['text']}（{c['title']}，第 {i} 頁）" for i, c in enumerate(claims, 1))
    for kw in ({"flow": {"next": "ask_product"}}, {"flow": {"next": "finish"}, "state": {"pending": "q", "candidates": names, "inferred": False}}):
        out = desk.layout(reply(text=text, claims=claims, **kw), "最大電流多少")
        s = out["sections"]
        assert out["desk"] == "answer" and [a["refs"] for a in s["answer"]] == [[i] for i in range(1, 12)] and len(s["sources"]) == 11
        assert s["next"] == ["告知型號可以查得更準。"]
    assert out["options"] == names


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


def test_nothing_to_look_up_holds_back_what_was_not_looked_up_whatever_the_message_was():
    for lg, said in (("zh", ("謝謝", "那我先把線剪掉", "我去看標籤")), ("en", ("thanks a lot", "I will cut the wire then", "one moment"))):
        (text,) = {desk.front_reply("nothing", q)["text"] for q in said}
        assert text == {"zh": "【答案】\n這一則訊息沒有要查的項目，所以沒有查手冊。\n\n【下一步】\n"
                              "・如果您正要接線、改設定或動到機器，請把要做的動作寫成問題，我會查手冊怎麼規定；沒有查過的做法請先不要進行。\n"
                              "・要查規格、參數、警報或接線，請直接輸入問題。",
                        "en": "[Answer]\nThere was nothing to look up in this message, so the manuals were not searched.\n\n[Next step]\n"
                              "・If you are about to do any wiring, change a setting or work on the machine, type what you want to do as a question and I will "
                              "look up what the manuals say. Please do not do it before it has been looked up.\n"
                              "・To look up a specification, a parameter, an alarm or the wiring, just type the question."}[lg]


def test_an_open_question_survives_small_talk():
    st = {"pending": "電壓多少", "candidates": [], "inferred": False}
    assert desk.front_reply("unclear", "？？", None, st)["state"] == st
    assert "state" not in desk.front_reply("human", "找真人", None, st)
    json.dumps(desk.front_reply("hello", "hi"))


# --- people hurt, a machine that does not stop, and the sentences of every day that only look like it -------------------
HURT = """機器失控撞到人
人夾住了
手掌剛剛被夾住
手指頭不小心夾到，怎麼辦
有人的手被壓傷
機械手臂撞到人了
機器手臂打到同事
同事的手指被馬達捲進去
有人被機器壓住
小孩被夾傷
手臂掉下來砸到腳
電線走火
冒出白煙
手被夾到了
我的手被機械手夾住
機械手夾住我的手
機器人撞到作業員，現在怎麼辦
師傅的手指被夾爪夾住了
頭髮被捲進馬達
袖子捲進去了
手套被捲入關節
手指卡在關節裡
關節壓到我的手
模組掉下來壓傷同事
有人被電到
通電到手麻
摸外殼手會麻
驅動器冒出濃煙
機台冒很多煙
馬達爆了
電容炸了
同事被手臂撞倒
員工的頭被打到
工人被困在機台裡
夾到手流了很多血
師傅暈倒了
手被割到流血
机器冒烟了
手被夹到了
有人触电
机械手臂撞到人
同事的手指被马达卷进去
电机起火了
驱动器爆炸了
the robot crushed his finger
my hand is stuck in the joint
motor suddenly ran away and hit someone
the arm hit a worker
my colleague was hit by the robot
someone got hurt
his fingers got caught in the gripper
the gripper pinched my finger
operator's hand is trapped under the arm
the cable shocked me
she is unconscious, the motor hit her head
call an ambulance, the robot struck my coworker
there was an explosion in the cabinet
工程師的手被壓在模組下面
我被機器夾住了
他的手臂被捲進關節
我手被夾了
手指斷了
機器撞傷人了
有人被砸到
有人被燙到
皮帶夾到衣服了
隔壁同事被甩到
機械手打到我
關節突然轉動打到我的臉
我被電了一下
馬達轉動時割到手指
手卡住了拔不出來
有人掉進機台
機器人壓住我的腳
機器人的手夾住我同事
機器壓到老師了
客戶被機器撞到
小朋友的手指夾在關節
操作人員受傷
腳被 AGV 壓到
我的手指被 OMS1 夾到，怎麼鬆開
The arm fell on my foot
My finger is stuck in the OMS1 joint, how do I release it?
the joint crushed my hand
A technician was hurt by the arm
Someone is trapped
I got shocked by the drive
i got an electric shock
the motor cut my hand
robot hit me
My hand got crushed
Sparks are coming out of the connector
线路走火了
马达冒白烟
手指夹在机器里
被割傷了
被割伤了
剛剛被割傷了怎麼辦
被燙傷了
不小心被燙傷
被壓傷了
被夾傷了
被灼傷
腿被壓傷了
腿被夾傷了
手臂被割傷
顏面被燙傷
頭皮被割傷
從後面被夾傷了
在裡面割傷了
被外殼燙傷了
被零件割傷了怎麼辦
被線材割傷
手臂被馬達外殼燙傷
摸外殼燙傷了
摸到外殼被燙傷
拆外殼時割傷
拆外殼被割傷了
換工件被夾傷
接線被燙傷了
拆編碼器線被割傷
手臂被夾住了
手臂被夾到怎麼辦
被機械手夾住了
剛剛被機器手臂夾到
救命
救命！
救我
快來人
SOS
有人倒地
有人倒下
同事晕过去了
有人被壓在下面
抱閘怎麼釋放 有人壓在下面
主管被撞到
學弟被夾到
学妹被撞到
同學被撞到了
訪客被機器人撞到
使用者被夾住
操作者被撞到
患者被外骨骼夾到
移工被捲進去了
工友被夾住
同事脖子被夾住
胸口被手臂撞到
我的膝蓋被機器狗撞到
鼻子被打到
耳朵被夾到
胳膊被夹住了
驅動器冒煙了，怎麼避免起火
冒煙了 怎麼防止爆炸
手被夾住了，怎麼避免夾更緊
同事被電到了，要怎麼避免再發生
不小心被機器人撞到
被夾住了""".splitlines()
# answered by the manuals, the safety sentence first
MOVING = """馬達暴衝停不下來
急停按了沒反應
馬達失控
馬達停不下來怎麼辦
按急停沒有用
緊急停止失效，馬達還在轉
馬達不會停
電機失控了怎麼辦
電机停不下来
手臂撞到人會自動停嗎
夾到手會不會過電流停下來
the motor won't stop
motor ran away
emergency stop has no effect
the e-stop does not work and the arm keeps moving
the robot is out of control
runaway, does not stop, emergency stop has no effect
失控、停不下來、急停沒有作用
按了急停還在轉，怎麼停
急停壓了還在動
斷電了還在轉
按了急停还在转
手臂突然自己動
機器人突然動起來
馬達突然狂轉
機器人暴走了
I pressed the e-stop but it is still moving
unable to stop the motor""".splitlines()
NO_ACCIDENT = """機器狗膝蓋卡住了
機器狗的膝蓋卡住不動，是減速機壞了嗎
機器人的脖子卡住了
人形機器人膝蓋被撞到後過載
the gripper hits the arm at full speed
手掌大小的驅動器有哪些
機械手夾住工件後過載
機器人夾住箱子後過電流警報
手臂夾到零件後不動
通電到手臂不會動
通電到手煞車放開要多久
斷電到人員離開要多久
我們現場有煙霧感測器要接 DI
送電到手動要多久
機械手夾住工件要設多少扭力
Is the cable flame retardant?
接觸電阻多少
漏電規格多少
漏電流規格是多少
接觸電壓上限
夾爪夾到工件後電流多少
機器人手指夾住物件要多大扭力
靈巧手夾住雞蛋要設多少扭力
手臂撞到治具後跳過電流
手臂撞到工件，編碼器異常
機械手臂撞到機台後原點跑掉
撞到限位開關會怎樣
怎麼做碰撞偵測
電壓打到 60V 會跳警報嗎
電壓被拉到多少會低壓報警
馬達捲線方式
捲揚機要用哪個模式
絞線要用幾號線
壓接端子規格
壓到第 3 腳短路了
手動模式怎麼切
手冊在哪裡
手煞車卡住
把手被壓到會斷電嗎
人機介面被重啟後連不上
人工歸零怎麼做
無人搬運車撞到牆後警報
外殼燙不燙
外殼材質防火嗎
燙金標籤
防爆等級
編碼器線被夾傷會怎樣
電線壓傷會跳什麼警報
新手接線要注意什麼
對手件尺寸
接頭卡住拔不出來
鏡頭被撞到
驅動器燒掉了要怎麼送修
保險絲燒斷了
記憶體爆了
電流爆表
馬達會抖
馬達停止時間多少
減速停止要多久
無法停止模式切換
STO 觸發後多久停止
急停要接哪一腳
急停後怎麼復歸
急停按鈕的規格
怎麼防止失控
如何避免馬達暴衝
失控保護怎麼設定
速度失控時會跳什麼警報
E-stop wiring on DEV
How do I wire the emergency stop?
Does the drive stop when the hall sensor fails?
What happens when the arm hits a hard stop?
gripper is stuck on the part
the robot hand cannot grip the box
the motor hits the limit switch
hit the enter key and nothing happens
our operator is stuck on parameter 04-01
How to prevent runaway in torque mode
is the housing flame-resistant
the connector is stuck
the arm cuts the power when idle
the cable was cut, which fuse blew
burn the firmware
runaway protection setting
LED does not stop blinking
手邊沒有手冊
手上這台夾到線
右手座標系
人手不足怎麼辦
老闆說要換 DEV
他的手臂要多長
機器人被撞到後跳警報
機械手被撞到後原點偏了
工程師說參數被改到
有人把急停撞到了，怎麼復歸
工件撞到治具
撞到人員防護網會停嗎
機器人夾人偶測試
雙手指令怎麼下
手指令
一手貨源
選手夾具
夾手指令
電到馬達的電壓多少
供電到人機要幾伏
接地線接觸電機外殼
馬達熱到燙手正常嗎
運轉時很燙手
手感調整
手把卡住
對人體有害嗎
輻射對人的影響
有人知道 DEV 額定電流嗎
師傅說 DEV 要接 24V
同事問 BVP 站號怎麼設
作業員要怎麼復歸警報
員工手冊
客人問過壓報警
我被警報搞混了
參數被人改掉怎麼還原
設定被同事打亂了
編碼器被同事拆掉
驅動器被工人摔到
我打到一半畫面不見
打到人工客服
捲到底時電流多少
打斷電源後怎麼復歸
切到手動
切到手動模式
切入手動
壓到手輪
斷到人機的線
人被偵測到時要減速
協作模式人員靠近會停嗎
壓力感測
壓傷線材
他們的手臂被我們撞到
電流會不會停下來
有沒有停止指令
怎麼讓馬達停下來
能不能停止輸出
無法停止輸出 PDO
手持式操作器
fire the motor event
does the motor stop at the limit
the encoder does not stop counting
stop command does not respond
the arm hit the table
arm got stuck at position 0
hand wheel is stuck
hit the operator panel button
what cuts the power
hurt the performance
my hand controller is stuck
how to burn in the drive
fire rating
is it explosion-proof
the client was caught in the middle
his arm is 700 mm long
burns 5 W at idle
the connector shocked pin 3
工件被壓傷
工件被壓傷了怎麼調扭力
零件被夾傷
外殼被壓傷
外殼壓傷
外皮被夾傷
工件表面被壓傷
電線被燙傷會怎樣
連接線被夾傷會怎樣
線材被割傷
摸外殼不會燙傷吧
拆外殼怎麼避免割傷
機械手臂被夾住
機器人手臂被夾住後過載
機器人手臂被撞到後跳警報
工件被機械手臂夾住
被切到手動模式後怎麼復歸
被重設後參數還在嗎
切到使用者模式
切到操作者模式
使用者被切到訪客權限
主管權限密碼是多少
手臂突然動作異常
馬達突然動不了
馬達突然動也不動
急停後多久還在轉
急停解除後繼續動作要按哪個鍵
斷電後參數還在嗎
SOS 功能是什麼
沒有人倒地""".splitlines()


def test_a_complaint_a_visit_and_a_manager_go_to_a_person():
    who = {"我要投訴": "human", "叫你們經理出來": "human", "請人回電": "human", "我要投訴你們業務": "human", "我要找經理": "human",
           "可以約你們業務來拜訪嗎": "sales", "我想跟你們合作": "sales", "想跟貴公司談合作": "sales"}
    assert {q: desk.front(q) for q in who} == who
    looked_up = ["DEV 可以跟西門子 PLC 合作嗎", "專案經理權限怎麼設", "機器人可以跟人合作嗎", "煞車回電壓多少", "會回電阻嗎", "你們合作的 PLC 有哪些", "經理權限密碼是多少"]
    assert {q: desk.front(q) for q in looked_up} == dict.fromkeys(looked_up)


HURT_NOW = """阿明的腳被機台壓斷了，快點過來
同事的手被關節夾住了，要按哪個鍵才會鬆開？
驅動器正在冒煙，要先拔哪條線？
師傅剛剛觸電倒下了，會不會有生命危險
現在電容鼓起來還有焦味，會爆炸嗎
控制箱起火了，可以用水滅嗎？
有人被手臂撞到頭在流血怎麼辦
電池現在燒起來了，多久會爆炸
My colleague's hand is stuck in the joint, how do I release it?
The drive is on fire right now, what should I do?""".splitlines()


def test_somebody_hurt_or_something_burning_now_is_an_accident_also_when_a_question_follows():
    assert {q: (desk.danger(q), desk.front(q)) for q in HURT_NOW} == dict.fromkeys(HURT_NOW, ("now", "danger"))


def test_an_adverb_between_the_person_and_the_harm_changes_no_verdict():
    same = {"同事的手還夾在關節裡": "同事的手夾在關節裡", "我的手還夾在裡面怎麼拿出來？": "我的手夾在裡面怎麼拿出來？", "師傅的手指還是卡在齒輪裡": "師傅的手指卡在齒輪裡",
            "作業員的手仍然夾在夾爪裡": "作業員的手夾在夾爪裡", "他仍被困在裡面": "他被困在裡面", "他的手一直卡在皮帶裡": "他的手卡在皮帶裡",
            "工人的手正在被機器捲進去": "工人的手被機器捲進去", "我的手指正被夾爪夾住": "我的手指被夾爪夾住", "同事現在被手臂夾住": "同事被手臂夾住"}
    assert {q: (desk.danger(q), desk.danger(bare)) for q, bare in same.items()} == dict.fromkeys(same, ("now", "now"))
    asked_of = {"電容的腳還卡在電路板上怎麼拔": "unsure", "IC 的腳還卡在插座裡要怎麼取出": "unsure", "我們現在被切到訪客權限怎麼改回來": "unsure",
                "線還夾在端子裡": None, "夾爪還夾著工件": None, "機械手還夾在工件上怎麼鬆開": None}
    assert {q: desk.danger(q) for q in asked_of} == asked_of
    assert desk.danger("急停沒有 同事還被電到") == desk.danger("馬達一直冒煙是什麼原因") == "now"  # never less than as written
    whole = "還原 歸還 正常 不正常 正轉 正反轉 正極 正確 修正 校正 一直線".split()
    assert [w for w in whole if desk.ADVERB.sub("", w) != w] == []


def test_people_hurt_come_before_any_lookup():
    assert len(set(HURT)) >= 40
    assert {q: desk.front(q) for q in HURT} == dict.fromkeys(HURT, "danger")


def test_a_machine_that_does_not_stop_gets_the_safety_sentence_before_the_answer():
    assert {q: (desk.front(q), desk.danger(q)) for q in MOVING} == dict.fromkeys(MOVING, (None, "unsure"))


def test_a_gripper_a_wire_and_a_value_are_no_accident():
    assert len(set(NO_ACCIDENT)) >= 60
    assert {q: got for q in NO_ACCIDENT if (got := (desk.front(q), desk.danger(q))) != (None, None)} == {}


def test_long_text_is_searched_for_an_accident_at_once():
    import time
    at = time.perf_counter()
    for q in ("馬達失控" * 5000, "冒煙" * 5000, "手被" * 5000, "有人被" * 5000, "my hand is " * 3000, "剛剛" * 5000, "手" + "剛剛快要" * 500, "被" * 10000, "拆" * 10000, "手" + "還是現在正在" * 3000, "同事還" * 5000, "你們這裡系統目前現在總共都公司有支援可以能會可查提供包含問"):
        desk.front(q)
    assert time.perf_counter() - at < 5


SAID = {
    "complaint": ["沒有解決", "你沒有回答我", "你們沒有回覆我", "沒有幫助", "很沒有幫助", "沒有回答", "沒有說明啊", "我沒有收到", "沒有收到回覆", "沒解決", "問題沒有解決", "還是沒有解決", "你答錯了", "亂講", "你錯了", "答案不對", "答案有誤", "答非所問", "你好笨", "this is useless", "that's wrong", "You are wrong!", "wrong answer", "that didn't help", "this does not help", "you didn't answer my question"],
    "thanks": ["沒有問題", "沒有了 謝謝", "沒有了，已經解決", "沒有其他問題 了解", "沒有，了解", "沒有，解決了", "收到", "解決了", "那謝謝", "那就這樣", "那沒事了", "讚", "很棒", "不錯", "厲害", "懂了", "原來如此", "No, thanks", "great", "never mind, thanks", "算了", "太棒了", "OK", "nice", "謝謝大家"],
    "hello": ["測試", "test", "Hi", "你是真人嗎", "你可以幫我做什麼", "大家好", "哈囉大家好", "各位好", "自我介紹一下", "請自我介紹"],
    "translate": ["可以翻譯嗎", "幫我翻譯一下", "can you translate this", "please translate"],
    "offtopic": ["幫我翻譯一首詩", "今天天氣如何"],
    "nomodel": ["我不知道型號", "不確定型號", "型號在哪裡看", "型號要去哪裡找", "不知道是哪一款", "我忘記型號了", "沒有型號", "I don't know the model", "not sure which model", "where do I find the model number", "I don't know which model I have"],
    "about": ["你支援哪些產品", "你們有哪些產品", "可以查哪些型號", "你是 ChatGPT 嗎", "手冊可以下載嗎", "資料會存多久", "對話會被記錄嗎", "支援哪些系列", "what products do you support", "which models can you look up", "are you ChatGPT?", "do you store my data", "how long do you keep my data", "can I download the manual?", "你用的是什麼模型", "我們有哪些產品", "Dexmart 有哪些產品"],
}
STILL_LOOKED_UP = ["不對", "錯了", "對", "嗯嗯", "不錯的 DEV 設定", "DEV 有哪些型號", "參數會保存多久", "斷電後資料會保存嗎", "參數可以上傳嗎", "DEV 手冊可以下載嗎", "翻譯成英文", "英文", "警報紀錄會保存嗎", "沒有回應", "沒有反應", "沒有輸出", "型號 EVDR 是什麼", "which models support EtherCAT", "哪些型號支援 CANopen", "哪些產品有 EtherCAT", "DEV 的型號怎麼看", "不知道", "不確定", "紀錄可以刪除嗎", "參數不正確", "有哪些模式", "支援哪些模式", "不是", "都不是", "沒用", "馬達沒有解決辦法", "參數存在哪裡", "是什麼語言寫的", "問題紀錄", "大家好，BVP 04-01 預設多少", "我們有哪些產品支援 CANopen", "我們有哪些警報"]


def test_complaints_praise_and_questions_about_the_assistant_are_not_looked_up():
    assert {q: desk.front(q) for qs in SAID.values() for q in qs} == {q: k for k, qs in SAID.items() for q in qs}
    assert {q: k for q in STILL_LOOKED_UP if (k := desk.front(q))} == {}
    for lg, q in (("zh", "沒有解決"), ("en", "this is useless")):
        out = desk.front_reply("complaint", q)
        assert out["lang"] == lg and out["flow"]["next"] == "handoff" and "轉人工" in out["text"] and "感謝" not in out["text"]


def test_the_assistant_names_the_series_of_the_registry_and_promises_nothing():
    for q in ("你支援哪些產品", "資料會存多久", "what products do you support"):
        text = desk.front_reply("about", q)["text"]
        assert all(n in text for n in desk.options({})) and "{" not in text
        assert not re.search("保存|儲存|刪除|隱私|GPT|store|privacy", text)


def test_the_question_waits_while_the_customer_has_no_model():
    st = {"pending": "最大連續電流多少安培", "candidates": desk.options({}), "inferred": False}
    out = desk.front_reply("nomodel", "我不知道型號", None, st)
    assert out["state"] == st and out["options"] == desk.options({}) and "可選型號" in out["text"]
    assert desk.joined("DEV", out["state"]) == {"pending": st["pending"], "candidates": [], "inferred": False}
    alone = desk.front_reply("nomodel", "我不知道型號")
    assert alone["options"] == [] and "state" not in alone


def test_a_model_given_in_a_sentence_joins_the_question():
    left = {"pending": "最大電流多少", "candidates": desk.options({}), "inferred": False}
    for q in ("應該是 BVP", "BVP 謝謝", "BVP，謝謝你", "抱歉 BVP", "我們買的是 BVP", "哦 是 BVP", "BVP 和 DEV", "BVP 多少", "DEV, thanks", "the DEV one", "I have a DEV", "sorry, DEV", "好像是 dve"):
        assert desk.joined(q, left) == {"pending": "最大電流多少", "candidates": [], "inferred": False}, q
    for q in ("謝謝", "嗯", "", "BVP 幾伏", "應該是 04-01", "多少"):
        assert desk.joined(q, left) is None, q


def test_which_one_of_the_model_it_is_joins_the_question_too():
    left = {"pending": "最大連續電流多少安培", "candidates": desk.options({}), "inferred": False}
    for q in ("BVP 190A 那顆", "BVP 130A 那款", "就是 DEV", "查 DEV 的", "先看 DEV", "DEV 好了", "應該是 DEV 沒錯", "貴公司的 DEV", "那個 DEV", "DEV 48V 的", "標籤寫 DEV",
              "標籤上印著 DEV", "上面寫 BVPC-F190CE", "DEV 或 EV", "It's for a BVP drive", "the DEV 100A", "就是 dve"):
        assert desk.joined(q, left) == left | {"candidates": []}, q
    for q in ("LC1 直接接 60V 電池可以嗎", "DEV 24V 可以嗎", "DEV 85V 是什麼", "BVP 190A 的重量", "查 DEV 過壓", "DEV 上面的燈", "DEV 標籤", "DEV 100 ms", "DEV 04-01",
              "是 DEV，不是 EV", "190A 那顆", "先查一下", "What is the DEV for?"):  # a question of its own, a model denied, or no model
        assert desk.joined(q, left) is None, q


def test_oms_and_pji_join_the_question_a_series_list_answered():
    listed = {"pending": "過壓報警是幾伏", "candidates": ["OMS1", "DEV"], "inferred": True}
    for q in ("OMS", "PJI", "OMS 系列"):
        assert desk.joined(q, listed) == {"pending": "過壓報警是幾伏", "candidates": [], "inferred": False}, q
    for q in ("DEV", "那 DEV 呢", "OMS 的重量", "重量多少", "STEP"):  # as before
        assert desk.joined(q, listed) is listed, q
    assert desk.joined("OMS", {"last": "過壓報警是幾伏"}) == {"last": "過壓報警是幾伏"}


def test_giving_up_closes_an_ask_back_and_a_question_about_cancelling_is_looked_up():
    st = {"pending": "DVE 過壓報警是幾伏", "candidates": ["DEV", "都不是"], "inferred": False}
    for q in ("算了", "取消", "不查了", "不問了", "不问了", "取消，謝謝", "好，取消", "那不查了，謝謝", "算了，谢谢", "不用了，谢谢", "不問了。", "取消了"):
        assert (desk.front(q), desk.accepts(q, st)) == ("thanks", False), q
        out = desk.front_reply("thanks", q, None, st)
        assert (out["lang"], "state" in out) == ("zh", False), q
    for q in ("取消警報", "EV 怎麼取消警報", "取消 enable 要設哪個參數", "怎麼取消", "取消嗎", "取消报警", "不查了，EV 額定電流是多少", "算了，那 DEV 呢"):
        assert desk.front(q) is None, q


def test_ok_and_hi_keep_the_language_of_the_conversation():
    for q, kind in (("OK", "thanks"), ("ok thanks", "thanks"), ("Hi", "hello")):
        for key in ("last", "pending"):
            assert desk.front_reply(kind, q, None, {key: "EV 過壓報警是幾伏"})["lang"] == "zh"
            assert desk.front_reply(kind, q, None, {key: "What is the EV voltage?"})["lang"] == "en"
        assert desk.front_reply(kind, q, None, {"last": "EV 過壓報警是幾伏（請用英文回答）"})["lang"] == "en"
        assert desk.front_reply(kind, q)["lang"] == "en"
    assert desk.front_reply("thanks", "謝謝", None, {"last": "What is the EV voltage?"})["lang"] == "zh"


def test_a_reply_to_the_one_name_offered_is_no_thank_you():
    offer = {"pending": "DVE 過壓報警是幾伏", "candidates": ["DEV"]}
    assert all(desk.front(q) == "thanks" and desk.accepts(q, offer) for q in ("No, thanks", "不錯", "great", "好"))
    assert not any(desk.accepts(q, offer) for q in ("謝謝", "那謝謝", "算了", "先這樣"))


def test_rms_beside_a_current_is_no_model():
    assert desk.models("額定電流是 RMS 值嗎") == [] and desk.models("DEV 的電流是 rms 還是峰值") == ["DEV"]
    assert desk.models("RMS 校正") == ["RMS"] and desk.models("RMS1 額定電流 (rms)") == ["RMS1"]
