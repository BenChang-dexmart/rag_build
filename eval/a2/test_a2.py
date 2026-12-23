"""A2 (DEXRAG_CASES) with a fake model, CPU. Real passages of the corpus; the model output is written here."""
import json
import os
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

os.environ.update(DEXRAG_MVP="3", DEXRAG_EVCTX="1", DEXRAG_EVQUOTE="1", DEXRAG_TWIN="0", DEXRAG_ROUTE="rule")
from eval.replay import replay as r  # noqa: E402

mvp4 = r.mvp4
LED, LED_EN = "bvp-ss-zh:SS-01-S0595-rev1.6:s005:c000", "bvp-ss-en:SS-01-S0596-rev1.7:s006:c000"
J2, J3, J4 = (f"oms1-ss:OMS1-rev1.2-20261006:s{n}:c000" for n in ("008", "009", "010"))
SW2_D, SW2_C = (f"dev-ss:SS-01-S0571-rev1.7:s{n}:c000" for n in ("015", "016"))
BLINK = [("急速閃爍", "STO 未給電。", 1, "急速閃爍(30ms): STO OFF (STO 未給電)*1"),
         ("高速閃爍", "驅動器待機中。", 1, "高速閃爍(80ms): 待機中 (驅動器為 WAIT 狀態)"),
         ("慢速閃爍", "保護作動，有 Alarm 發生。", 1, "慢速閃爍: 保護作動，有 Alarm 發生。")]
Q = "BVP 的 PWR LED 在閃是什麼意思？"


@pytest.fixture(scope="module")
def chunks():
    with r.assemble.other_index(r.INDEX) as c, patch.object(r.assemble.retrieve.benchmark, "CHUNKS", r.INDEX / "index_mvp3/chunks.jsonl"):
        yield c


def raw(cases, status="cases", claims=()):
    keys = ("condition", "text", "passage", "quote")
    return json.dumps({"cases": [dict(zip(keys, c)) for c in cases], "status": status, "claims": list(claims), "answer_type": "concise"}, ensure_ascii=False)


def ask(chunks, question, ids, out, on="1", hr="1", route=("bvp",), **trace):
    """_ask_fact on given evidence, then the release's hand-off; (reply, the payloads the model got)."""
    seen = []
    trace = {"route": list(route), "gate": None, "searched": None, "chunk_ids": ids, "llm_raw": out} | trace
    titles = {c["doc_id"]: c["title"] for c in chunks.values()}

    def call(q, messages, schema=None, max_tokens=None):
        seen.append((messages, schema))
        return out

    with patch.dict(os.environ, DEXRAG_CASES=on), patch.object(r.infer_scope, "hr_on", lambda: hr == "1"):
        fact = r.read_fact(question, trace, [mvp4.passage(i, chunks) for i in ids], titles, "fake", call)
    with patch.dict(os.environ, DEXRAG_HR=hr):
        return r.flow.ask(SimpleNamespace(replay=None, model_name="fake"), question, fact=fact, ctl={"next": "finish", "reason": ""}), seen


def test_off_the_request_is_the_present_one(chunks):
    out = '{"status":"insufficient","claims":[],"answer_type":"concise"}'
    _, off = ask(chunks, Q, [LED], out, on="0")
    assert off == [(mvp4.messages(Q, [mvp4.passage(LED, chunks)]), None)]
    _, on = ask(chunks, Q, [LED], out)
    assert on[0][1] is mvp4.CASES_SCHEMA and on[0][0][1] == off[0][0][1] and on[0][0][0] != off[0][0][0]
    assert list(mvp4.CASES_SCHEMA["properties"]) == ["cases", "status", "claims", "answer_type"]
    assert mvp4.CASES_SCHEMA["properties"]["claims"]["maxItems"] == mvp4.SCHEMA["properties"]["claims"]["maxItems"] == 8


@pytest.mark.parametrize("kw", [dict(gate="protocol", searched=["bvp"]), dict(gate="one_series")])
def test_not_where_the_program_chose_the_scope(chunks, kw):
    _, seen = ask(chunks, Q, [LED], '{"status":"insufficient","claims":[]}', **kw)
    assert seen[0][1] is None


def test_every_case_with_its_page_then_the_question(chunks):
    got, _ = ask(chunks, Q, [LED], raw(BLINK))
    lines = got["reply"].split("\n")
    assert got["status"] == "answer" and lines[0] == mvp4.CASES_SAID["zh"]["lead"] and lines[-1] == mvp4.CASES_SAID["zh"]["ask"]
    assert [c["text"] for c in got["claims"]] == ["急速閃爍：STO 未給電。", "高速閃爍：驅動器待機中。", "慢速閃爍：保護作動，有 Alarm 發生。"]
    assert all("第 2 頁" in x for x in lines[1:4]) and got["state"] == {"pending": Q, "candidates": [], "inferred": False}


@pytest.mark.parametrize("said", ["BVP 的 PWR LED 慢速閃爍是什麼意思？", "慢速閃爍 " + Q, "BVP PWR LED 慢速 閃爍代表？"])
def test_a_condition_in_the_question_is_respected(chunks, said):
    got, _ = ask(chunks, said, [LED], raw(BLINK))
    assert [c["text"] for c in got["claims"]] == ["慢速閃爍：保護作動，有 Alarm 發生。"]
    assert mvp4.CASES_SAID["zh"]["ask"] not in got["reply"] and "state" not in got and "急速" not in got["reply"]


@pytest.mark.parametrize("question, conditions, given", [
    ("不是慢速閃爍，是什麼？", ["慢速閃爍", "高速閃爍"], []),  # ruled out: all are listed
    ("The LED does not blink slowly", ["blink slowly", "on"], []),
    ("AFSDR-U1K0R 裝 180x77x22mm 散熱片、水平安裝時，機身本體（不含兩側安裝耳）的寬度最大是多少 mm？", ["含兩側安裝耳", "body width"], []),  # G5f-116
    ("M1 驅動器的本體寬度（不含兩側安裝耳）是多少 mm？", ["含兩側安裝耳", "只算本體"], []),  # G5f-269
    ("48V 的 EV 一般款（霍爾回授、不帶編碼器）額定功率多大？", ["帶編碼器", "一般機種"], []),  # dc-027
    ("48V 的 EV 一般款（霍爾回授、不帶編碼器）額定功率多大？", ["編碼器", "一般機種"], []),
    ("BVP 用 RS485 通訊（不走 CAN），A 線接第幾腳？", ["CAN", "RS485"], []),
    *((f"EV {no}編碼器的額定功率", ["編碼器", "一般機種"], []) for no in ("未接", "無", "无", "非", "沒接", "扣除", "排除", "別用")),
    *((f"EV rated power, {no} encoder", ["encoder", "hall"], []) for no in ("no", "non-", "excluding", "never an", "minus the")),
    ("EV 無刷驅動器帶編碼器的額定功率", ["編碼器", "一般機種"], ["編碼器"]),  # these words rule nothing out
    ("EV 帶編碼器的電壓和功率分別是多少？運轉資料 No.0", ["編碼器", "一般機種"], ["編碼器"]),
    *((f"EV {no}編碼器的額定功率", ["編碼器", "一般機種"], []) for no in ("去掉", "扣掉", "拆掉", "拿掉", "去除", "免", "少了", "w/o ", "W/O ", "w/o", "W/O", "without", "no", "驅動器w/o ")),  # also with no space to the Chinese
    ("EV rated power w/o encoder", ["encoder", "hall"], []), ("EV rated power without encoder", ["encoder", "hall"], []),
    ("EV rated power w/ encoder", ["encoder", "hall"], ["encoder"]),
    ("DEV 的設定", ["EV", "M1"], []), ("第 2 頁的設定", ["2", "3"], []), ("06-031 設定", ["CN06-03", "06-03"], []),
    ("C 版以前的 ID", ["C 版", "C 版以前", "D 版以後"], ["C 版以前"]),
    ("J2 和 J3 的第 1 腳", ["J2", "J3", "J4"], ["J2", "J3"])])
def test_given_cases(question, conditions, given):
    assert [c["condition"] for c in mvp4.given_cases(question, [{"condition": c} for c in conditions])] == given


def test_the_next_turn_joins_the_question(chunks):
    from demo import server
    got, _ = ask(chunks, Q, [LED], raw(BLINK))
    joined = server.resolve_followup_question("慢速閃爍", got["state"], SimpleNamespace(rule=r.assemble.retrieve.Analyzer(r.assemble.retrieve.DEFAULT)))
    assert joined == "慢速閃爍 " + Q
    again, _ = ask(chunks, joined, [LED], raw(BLINK))
    assert len(again["claims"]) == 1 and "Alarm" in again["reply"]


def test_a_dropped_case_is_never_silent(chunks):
    bad = BLINK[:1] + [("高速閃爍", "每 95 ms 閃一次。", 1, BLINK[1][3]), ("熄滅", "無電源。", 1, "這一句手冊沒有")]
    got, _ = ask(chunks, Q, [LED], raw(bad))
    assert len(got["claims"]) == 1 and "另有 2 種情況" in got["reply"] and "95" not in got["reply"] and "急速閃爍" in got["reply"]
    got, _ = ask(chunks, Q, [LED], raw(bad[1:]))
    assert got["status"] == "abstain" and got["claims"] == [] and got["reply"] == mvp4.ABSTAIN["zh"]


def test_a_number_in_the_condition_is_checked(chunks):
    got, _ = ask(chunks, Q, [LED], raw([("閃爍 95 ms", "STO 未給電。", 1, BLINK[0][3])] + BLINK[1:]))
    assert len(got["claims"]) == 2 and "95" not in got["reply"] and "另有 1 種情況" in got["reply"]


def test_the_condition_may_stand_in_the_heading(chunks):
    cases = [("J2", "第 1 腳是 ENC1-A-OUT。", 1, "| 1 | ENC1-A-OUT |"), ("J3", "第 1 腳是 GND。", 2, "| 1 | GND |"), ("J4", "第 1 腳是 CANH。", 3, "| 1 | CANH |")]
    got, _ = ask(chunks, "OMS1 的第 1 腳是什麼？", [J2, J3, J4], raw(cases), route=("oms1",))
    assert len(got["claims"]) == 3 and "另有" not in got["reply"]


def test_a_listed_table_is_always_handed_over(chunks):
    row = lambda cid: next(x for x in chunks[cid]["text"].split("\n") if re.match(r"\|\s*\d", x))  # noqa: E731
    for quote in (row(SW2_C), "這一列手冊沒有"):  # the case is kept, or dropped by the check
        cases = [("PWR LED 急速閃爍", "STO 未給電。", 1, BLINK[0][3]), ("C 版以前", "如該列。", 2, quote)]
        got, _ = ask(chunks, "DEV 和 BVP 的設定？", [LED, SW2_C], raw(cases), route=("dev", "bvp"))
        assert "handoff" in got and got["claims"] == [] and "state" not in got, quote
        assert "handoff" not in ask(chunks, "DEV 和 BVP 的設定？", [LED, SW2_C], raw(cases), route=("dev", "bvp"), hr="0")[0]


def listed_row(chunks):
    return next(x for x in chunks[SW2_C]["text"].split("\n") if re.match(r"\|\s*\d", x))


@pytest.mark.parametrize("status", ["cases", "answer", "insufficient"])
def test_a_listed_row_anywhere_in_the_cases_is_handed_over(chunks, status):
    cases = [BLINK[2], ("C 版以前", "如該列。", 2, listed_row(chunks))]
    claim = [] if status != "answer" else [{"text": BLINK[2][1], "passage": 1, "quote": BLINK[2][3]}]
    said = "DEV 和 BVP 的 PWR LED 慢速閃爍是什麼意思？"  # writes the first case's condition: the listed one is filtered out
    assert [c["condition"] for c in mvp4.given_cases(said, [{"condition": c[0]} for c in cases])] == ["慢速閃爍"]
    args = dict(question=said, ids=[LED, SW2_C], out=raw(cases, status, claim), route=("dev", "bvp"))
    got, _ = ask(chunks, **args)
    assert "handoff" in got and got["claims"] == [] and "state" not in got and "Alarm" not in got["reply"]
    assert "handoff" not in ask(chunks, **args, hr="0")[0]
    got, _ = ask(chunks, **args | {"out": raw(cases[:1], status, claim)})  # no listed row: nobody is asked
    assert "handoff" not in got


def test_a_listed_row_of_the_older_edition_is_handed_over(chunks):
    cases = [BLINK[2], ("C 版以前", "如該列。", 2, listed_row(chunks))]
    with patch.object(mvp4, "filter_revisions", lambda kept, lg: ([c for c in kept if c["passage"] == 1], [])):
        got, _ = ask(chunks, "DEV 和 BVP 的設定？", [LED, SW2_C], raw(cases), route=("dev", "bvp"))
    assert "handoff" in got and got["claims"] == []


def test_eight_cases_and_one_case(chunks):
    import desk
    eight = [(f"{'甲乙丙丁戊己庚辛'[i]}情況", *BLINK[i % 3][1:]) for i in range(8)]
    full = mvp4.CASES_SAID["zh"]["full"].format(n=8)
    got, _ = ask(chunks, Q, [LED, LED_EN], raw(eight))
    assert len(got["claims"]) == 8 and got["reply"].count(full) == 1
    assert [x["text"] for x in desk.layout(got, Q)["sections"]["notes"]].count(full) == 1
    assert full in ask(chunks, Q, [LED, LED_EN], raw(eight[:7] + [("辛情況", "x", 1, "這一句手冊沒有")]))[0]["reply"]  # seven shown
    assert full not in ask(chunks, Q, [LED, LED_EN], raw(eight[:7]))[0]["reply"]
    assert full not in ask(chunks, "甲情況的 " + Q, [LED, LED_EN], raw(eight))[0]["reply"]
    english = ask(chunks, "What does the BVP PWR LED blinking mean?", [LED, LED_EN], raw(eight))[0]["reply"]
    assert mvp4.CASES_SAID["en"]["full"].format(n=8) in english
    got, _ = ask(chunks, Q, [LED], raw(BLINK[:1]))
    assert got["status"] == "answer" and mvp4.CASES_SAID["zh"]["ask"] not in got["reply"] and "state" not in got


def test_a_case_that_joins_table_rows_is_counted_not_printed_without_its_condition(chunks):
    """mvp4.several_rows (sys-fix4) prints the rows of a joined quote without the model's sentence, so without the condition:
    a claim gets that, a case is one that could not be confirmed."""
    ev = next(i for i, c in chunks.items() if c["doc_id"] == "ev-ss-zh" and "| 3 | OUT1+ | 電磁剎車接點+ |" in c["text"])
    said, quote = "電磁剎車應接 CN2 的端子 1 和端子 3。", "| 1 | OUT1- | 電磁剎車接點- |\n| 3 | OUT1+ | 電磁剎車接點+ |"
    question = "EV 的電磁剎車要接 CN2 的哪兩個端子？"
    claim = json.dumps({"cases": [], "status": "answer", "claims": [{"text": said, "passage": 1, "quote": quote}], "answer_type": "concise"})
    assert len(ask(chunks, question, [ev], claim, route=("ev",))[0]["claims"]) == 2
    other = ("無剎車", "端子 1 是 OUT1-。", 1, "| 1 | OUT1- | 電磁剎車接點- |")
    got, _ = ask(chunks, question, [ev], raw([("有剎車", said, 1, quote), other]), route=("ev",))
    assert [c["text"] for c in got["claims"]] == ["無剎車：端子 1 是 OUT1-。"] and "另有 1 種情況" in got["reply"]


def test_the_older_edition_is_filtered_as_for_claims(chunks):
    seen = []
    real = mvp4.filter_revisions
    with patch.object(mvp4, "filter_revisions", lambda kept, lg: (seen.append(len(kept)), real(kept, lg)[0][:1], [c | {"reason": "older"} for c in kept[1:]])[1:]):
        got, _ = ask(chunks, Q, [LED], raw(BLINK))
    assert seen == [3] and len(got["claims"]) == 1 and "另有" not in got["reply"] and mvp4.CASES_SAID["zh"]["ask"] not in got["reply"]


@pytest.mark.parametrize("out", ["not json", "{}", '{"status":"cases"}', '{"status":"cases","cases":[],"claims":[]}', '{"status":"cases","cases":[{"text":"x"}],"claims":[]}'])
def test_an_unusable_output_is_no_answer(chunks, out):
    assert mvp4.answer({"question": Q}, {"text": out}, [mvp4.passage(LED, chunks)])["status"] == "abstain"


def test_the_desk_asks_for_the_case_not_the_model(chunks):
    import desk
    got, _ = ask(chunks, Q, [LED], raw(BLINK))
    page = desk.layout(got, Q)
    ask_line = mvp4.CASES_SAID["zh"]["ask"]
    assert len(page["sections"]["answer"]) == 3 and page["text"].count(ask_line) == 1 and "型號" not in page["text"]
    assert "sections" in desk.layout(got | {"flow": {"next": "handoff"}, "reply": got["reply"] + "\n" + r.flow.HANDOFF_LINE["zh"]}, Q)


def test_prompt_files():
    """The present prompts byte for byte, but for the number of claims they ask for (2026-12-24); the example of the new one from no development question or manual."""
    import subprocess as sp
    base = "35147f9"
    for name in ("claims_system.txt", "claims_system_rownum.txt", "claims_user.txt", "s1_groups.txt"):
        assert sp.run(["git", "show", f"{base}:mvp4_prompts/{name}"], capture_output=True,
                      check=True).stdout.replace(b"one to four claims", b"one to eight claims").replace(b"one-to-four limit", b"one-to-eight limit") == (mvp4.PROMPTS / name).read_bytes()
    example = (mvp4.PROMPTS / "claims_system_cases.txt").read_text("utf-8").split("Example (")[1].casefold()
    text = "\n".join(p.read_text("utf-8") for p in [*map(Path, r.assemble.QUESTION_FILES), *Path("corpus_v3/src").glob("*.md")] if p.exists()).casefold()
    for word in ("coffee", "descal", "paper filter", "metal filter"):
        assert word in example and word not in text, word
