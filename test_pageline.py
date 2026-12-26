"""DEXRAG_PAGELINE (desk.page_line), CPU, no model: one fixed line under an answer about voltage, current or wiring names the page of the
manual to compare with. Sentences written for this test."""
from __future__ import annotations

import copy
import json
import os
import re
from unittest import mock

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import desk  # noqa: E402
import turn  # noqa: E402
from deploy import app as A  # noqa: E402
from deploy.config import ENGINE_ENV_ABSENT, REPO, T48, t48_conf  # noqa: E402
from deploy.tests.test_human_mail import ADDRESS, NAME, Site  # noqa: E402

ZH = "接線或上電前，請對照《甲手冊》第 7 頁原圖；這則回覆不一定列出該頁的全部條件。"
EN = "Before wiring or switching on, compare with the drawing on page 7 of Manual A; this reply may not list every condition printed there."

ELECTRIC = """輸入範圍是 9 至 33 VDC。
上限為 41V。
The input accepts up to 37 V DC.
這一路最多供 350mA。
額定輸出為 11.5 Arms。
It draws 7 A at most.
Pin 4 of the header is 3V3.
外接 3.9kΩ。
終端用 150R。
Fit a 47 ohm part.
煞車電阻裝在外殼旁。
類比線接在第 9 腳。
第三支腳是屏蔽。
X9 腳位用來停止。
The shield goes to terminal 12.
CN14 的下排是備用。
J12 carries the encoder signals.
SW3 全部撥到 OFF。
指撥的第二格決定站號。
黃色線連接至外殼的接地。
Connect the relay between the output and the coil.
A 6.3 mm lug is soldered to the board.
The input is wired as sinking.
輸出只能採 SINK。
正極在左邊。
兩個輸入都要供電。
B+ 沒有接時燈會亮。
The brake needs an external supply voltage.
建議先用電池試轉。
保險絲要裝在前端。
線圈的電壓降到 60%。
Use AWG 18.""".splitlines()
NOT_ELECTRIC = """站號由參數 09-77 設定。
鮑率為 250 kbps。
加速時間的單位是 0.1 秒。
轉速上限為 4200 r/min。
逾時設為 800 ms。
這個物件的位址是 60A5h。
索引 0x2A 可以讀寫。
回應為 01 06 3D 2A 0B。
指令碼是 0Ah。
RAM 位址 460Ah。
代碼 0A 表示應答。
設定後需要重新上電。
要解除警報，請切斷主電源，等 45 秒再開。
The drive must stay switched off for 45 seconds.
警報 4 的名稱是過電壓。
外形高度是 88 mm。
重量約 1.2 kg。
扭矩上限是 150%。
可以直接到選單修改。
直接在畫面上設定。
通訊最多掛 20 台。
OMS2C-N015RE 支援 CANopen。
型號 XYZ-12A 已停產。
48V 機種的外形高度是 88 mm。
The 24 V model weighs 0.9 kg.
BVP 系列(J06) 用同一份手冊。
It follows SAE J1939.
馬達編碼器為 17 位元。
Bit 6 selects relative moves.""".splitlines()


def claim(text, title="甲手冊", pages=(7, 7)):
    return {"text": text, "title": title, "doc_id": "d", "pages": list(pages), "quote": "合成引文 24 V"}


def reply(*claims, lg="zh", **more):
    page = lambda c: desk._page(c["pages"], lg)  # noqa: E731
    lines = [f"{f'{i}. ' if len(claims) > 1 else ''}{c['text']}（{c['title']}，{page(c)}）" for i, c in enumerate(claims, 1)]
    return {"status": "answer", "reply": "\n".join(lines), "claims": list(claims), "flow": {"next": "finish", "reason": "x"}} | more


def laid(r, question="怎麼接"):
    """With the switch, after checking that only the line is added to what stands there without it."""
    before = copy.deepcopy(r)
    off, on = desk.layout(r, question), desk.layout(r, question, pageline=True)
    assert r == before and "pageline" not in off
    if not (line := on.get("pageline", "")):
        assert on == off
        return on, line
    assert on["text"].count(line) == 1
    s = on["sections"]
    assert s["notes"][0] == {"text": line, "item": None} and s | {"notes": s["notes"][1:]} == off["sections"]
    heads = re.findall(r"(?m)^(?:【(.*?)】|\[([A-Z][A-Za-z ]*)\])$", on["text"])
    assert [a or b for a, b in heads][:2] == list(desk.HEAD[on["lang"]][:2])
    return on, line


def test_the_switch_is_registered_off_and_needs_the_desk():
    assert "DEXRAG_PAGELINE" in ENGINE_ENV_ABSENT and T48["env"]["DEXRAG_PAGELINE"] is None and t48_conf({})["env"]["DEXRAG_PAGELINE"] is None
    with pytest.raises(SystemExit, match="DEXRAG_PAGELINE needs DEXRAG_DESK=1"):
        t48_conf({"t48": {"env": {"DEXRAG_PAGELINE": "1"}}})
    t48_conf({"t48": {"env": {"DEXRAG_PAGELINE": "1", "DEXRAG_DESK": "1"}}})


def test_which_sentences_are_electric():
    assert [s for s in ELECTRIC if not desk.electric(s)] == []
    assert [s for s in NOT_ELECTRIC if desk.electric(s)] == []


def test_the_line_in_the_language_of_the_reply():
    assert laid(reply(claim("輸入為 9 至 33 VDC。")))[1] == ZH
    assert laid(reply(claim("The input is 9 to 33 VDC.", "Manual A"), lg="en"), "What is the input range?")[1] == EN
    assert laid(reply(claim("轉速上限為 4200 r/min。")))[1] == ""


def test_the_manual_and_page_are_those_of_the_electric_sentence():
    speed, volt = claim("轉速上限為 4200 r/min。", "乙手冊", (2, 2)), claim("輸入為 9 至 33 VDC。")
    assert laid(reply(speed, volt))[1] == ZH
    many = [volt, claim("第 3 腳是輸出。", pages=(5, 6)), claim("第 4 腳是輸入。"), claim("第 5 腳備用。", pages=(3, 3))]
    assert "《甲手冊》第 3、5–6、7 頁原圖" in laid(reply(*many))[1]


def test_two_manuals_are_named_and_no_more():
    three = [claim(f"第 {i} 腳是輸出。", f"{t}手冊", (i, i)) for i, t in ((1, "甲"), (2, "乙"), (3, "丙"))]
    assert "請對照《甲手冊》第 1 頁、《乙手冊》第 2 頁原圖；" in laid(reply(*three[:2]))[1]
    line = laid(reply(*three))[1]
    assert "《甲手冊》第 1 頁、《乙手冊》第 2 頁以及出處列的其他頁原圖；" in line and "丙" not in line
    three = [claim(f"Pin {i} is an output.", f"Manual {t}", (i, i + (i == 1))) for i, t in ((1, "A"), (3, "B"), (4, "C"))]
    line = laid(reply(*three, lg="en"), "Which pins?")[1]
    assert "on pages 1–2 of Manual A and page 3 of Manual B and the other pages listed under Sources; this reply" in line


def test_nothing_under_a_reply_without_a_checked_answer():
    abstain = {"status": "abstain", "reply": desk.ABSTAIN["zh"], "claims": [], "flow": {"next": "finish"}, "trace": {"route": ["bvp"]}}
    ask_back = {"status": "clarify", "reply": desk.CLARIFY["zh"], "claims": [], "flow": {"next": "ask_product"}}
    table = {"status": "abstain", "route": "hr_handoff", "reply": "接線請看原表。\n\n甲手冊，第 3 頁 表\n| 1 | 24V |", "claims": [], "handoff": {"tables": [{"text": "| 1 | 24V |"}]}}
    sales = {"status": "answer", "route": "business", "reply": "24V 版本請洽業務。", "claims": []}
    for r in (abstain, ask_back, table, sales, reply() | {"reply": "24 V"}):
        assert laid(r, "24V 怎麼接")[1] == ""


def test_with_the_notes_the_tables_and_the_line_on_how_the_question_was_read():
    r = reply(claim("第 3 腳是輸出。"), claim("第 4 腳是輸入。"), trace={"corrected": {"lead": "您輸入「DVE」，以下依 DEV 回答。"}})
    r["reply"] = "您輸入「DVE」，以下依 DEV 回答。\n" + r["reply"] + "\n注意：手冊此處前後記載不一致。"
    out = laid(r)[0]
    assert [(n["text"][:2], n["item"]) for n in out["sections"]["notes"]] == [("接線", None), ("注意", 2)]
    assert out["sections"]["answer"][0]["text"].startswith("您輸入")
    r = reply(claim("第 3 腳是輸出。"), attached=["乙手冊，第 9 頁 表\n| 1 | 24V |"])
    r["reply"] += "\n\n" + r["attached"][0]
    out = laid(r)[0]
    assert len(out["sections"]["notes"]) == 2 and len(out["sections"]["sources"]) == 2


def test_a_reply_shown_whole_has_the_line_for_the_page():
    r = reply(claim("第 3 腳是輸出。")) | {"reply": "手冊證據：\n第 3 腳是輸出，另行計算。"}
    out, line = laid(r)
    assert line == ZH and not out["sections"]["sources"] and out["sections"]["answer"][0]["text"] == r["reply"]
    page = (REPO / "demo" / "static" / "index.html").read_text("utf-8")
    assert page.count("data.pageline") == 3  # drawn by appendAssistant only; elsewhere it is one of the notes


# --- the service: the reply, its record, the conversation opened again, the mail, the next message's history ---
class Engine:
    llm_model, llm_url = "fake", "http://127.0.0.1:9"

    def retrieve_chunks(self, q):
        return ["bvp"], ["c1"], []

    def ask(self, q, mode=None):
        return json.loads(json.dumps(reply(claim("第 3 腳接 24 V。" if "腳" in q else "轉速上限為 4200 r/min。"))))


@pytest.fixture
def site():
    made = []

    def make(on):
        s = Site({"env": {"DEXRAG_DESK": "1", "DEXRAG_HUMAN_MAIL": "1"} | ({"DEXRAG_PAGELINE": "1"} if on else {})})
        s.pipe.engine = Engine()
        made.append(s)
        return s
    with mock.patch.object(A.worker, "ask", lambda sock, req, timeout=0: {"status": "ok"} | made[-1].pipe.run_request(req)):
        yield make
    for s in made:
        s.close()


def test_the_service_shows_it_once_everywhere_and_it_is_no_part_of_the_answer(site):
    off, on = site(False).ask("第 3 腳接什麼"), None
    s = site(True)
    on = s.ask("第 3 腳接什麼")
    same = lambda b: {k: v for k, v in b.items() if k not in ("text", "sections", "pageline", "request_id", "conversation_id", "timings")}  # noqa: E731
    assert ZH not in json.dumps(off, ensure_ascii=False) and on["text"].count(ZH) == 1
    assert same(on) == same(off) and on["sections"]["answer"] == off["sections"]["answer"]
    rec = s.records("request")[-1]
    assert ZH not in rec["reply"] and all(ZH not in c["text"] for c in rec["claims"]) and rec["outcome"] == "answer"
    again = s.c.get(f"/api/conversations/{on['conversation_id']}").json()["turns"][0]["reply"]
    assert (again["text"], again["sections"], again["pageline"]) == (on["text"], on["sections"], ZH)
    chat = turn.chat([rec], "第 3 腳接什麼", None)
    assert chat["latest"] == "第 3 腳接 24 V。" and ZH not in json.dumps(chat, ensure_ascii=False)
    case = {"request_id": on["request_id"], "category": "engineering", "contact_name": NAME, "contact_email": ADDRESS, "case_details": {}}
    sent = s.c.post("/api/tickets/preview", json=case).json()["text"]
    assert sent.count(ZH) == 1 and sent.index("【答案】") < sent.index(ZH) < sent.index("【出處】")
    assert "接線或上電前" not in s.ask("轉速上限是多少")["text"]


def test_an_accident_keeps_its_own_text(site):
    s = site(True)
    for q in ("第 3 腳冒煙了！！", "驅動器起火了"):
        body = s.ask(q)
        assert body["desk"] == "danger" and "pageline" not in body and "接線或上電前" not in body["text"]
