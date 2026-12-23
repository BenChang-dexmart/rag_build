"""option_check, CPU, no model: a setting code never keeps the name of another code. The rows are the manuals' own."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import mvp4
import option_check

CHUNKS = [json.loads(x) for x in (Path(__file__).resolve().parent / "index_mvp3" / "chunks.jsonl").read_text("utf-8").splitlines()]


def cited(doc, start):
    """(a passage of the manual, its row that starts so)."""
    c = next(c for c in CHUNKS if c["doc_id"] == doc and f"\n{start}" in c["text"])
    return c, next(x for x in c["text"].split("\n") if x.startswith(start))


UM, SS = cited("m1-um-zh", "| 06-03 |"), cited("m1-ss", "| 06-03 |")
UM_EN = cited("m1-um-en", "| 06-03 |")


def ask(question, *claims, **kw):
    out = {"status": "answer", "answer_type": "concise",
           "claims": [{"text": t, "passage": n, "quote": source[1]} for n, (t, source) in enumerate(claims, 1)]}
    return mvp4.answer({"id": "x", "question": question}, {"text": json.dumps(out)}, [source[0] for _, source in claims], **kw)


def said(text, source, **kw):
    got = ask("M1 X2?" if text.isascii() else "M1 的 X2 預設是啥功能", (text, source), **kw)
    return got["claims"][0]["text"] if got["claims"] else None


@pytest.mark.parametrize("route", ["fact", "s1", "reason"])
def test_the_recorded_reply_with_the_two_manuals_names_exchanged(route):  # 2026-12-21, 2 of 4 repeats
    got = ask("M1 的 X2 預設是啥功能", ("M1 的 X2 預設功能是 FREE。", UM), ("M1 的 X2 預設功能是 ALM-RST。", SS), route=route)
    assert [c["text"] for c in got["claims"]] == ["06-03（輸入X2功能）：預設 8（ALM-RST）。", "06-03（X2 輸入端子功能）：預設 5（FREE）。"]
    assert [c["cite"][0] for c in got["claims"]] == ["m1-um-zh", "m1-ss"]  # both manuals are still shown
    assert "使用手冊，第 9 頁" in got["reply"] and "規格書，第 6 頁" in got["reply"]


@pytest.mark.parametrize("text", [
    "M1 驅動器參數 06-03（輸入X2功能）的預設值為 8，對應的功能是 ALM-RST。", "M1 的 X2 預設功能為 ALM-RST（警報重置）。",
    "X2 預設為 8（ALM-RST），可改為 5（FREE）。", "X1 與 X2 的預設分別為 CCW/CW 與 ALM-RST。", "The defaults of X1 and X2 are CCW/CW and ALM-RST.",
    "X0 預設為 START/STOP，X2 預設為 ALM-RST。", "預設值 8 對應 ALM-RST，而 5 對應 FREE。", "X2 預設為 ALM-RST，若要 FREE 請設為 5。", "X2 可設為 FREE，預設值為 8。",
    "X2 的預設值 8 可改為 FREE。", "X2 的預設不是 FREE。", "FREE 不是 X2 的預設功能。", "X2 可選 START/STOP、FREE、ALM-RST，預設值為 8。",
    "設定值 1 為 START/STOP、2 為 CCW/CW、5 為 FREE。", "START/STOP (1)、FREE (5)、ALM-RST (8)", "ALM-RST 8、FREE 5",
    "The default function of X2 is ALM-RST (8); set 5 for FREE.", "X2 can be set to FREE; the default is 8.",
    "FREE is not the default function of X2.", "Change the default 8 to FREE (5).", "0: NC, 1: START/STOP (FWD), 5: FREE",
    "By default the X2 input is set to ALM-RST.", "By default, X2 is ALM-RST.", "By default, X2 is not FREE.", "By default, X2 is ALM-RST, FREE is 5.",
    "預設情況下，X2 為 ALM-RST。", "出廠時，X2 為 ALM-RST，FREE 為 5。", "Change the default 8 of X2 to FREE.", "Set X2 from the default 8 to FREE.",
    "X2 is ALM-RST by default, FREE is 5.", "X2 is 8 by default. X2 is set to FREE by writing 5.",
    # two inputs, each with its own printed default
    "By default, X1 is CCW/CW and X2 is ALM-RST.", "預設情況下，X1 為 CCW/CW，X2 為 ALM-RST。", "出廠時，X0 為 START/STOP，X2 為 ALM-RST。",
    "By default, X0 is START/STOP and X2 is ALM-RST.", "By default, X2 is ALM-RST while X1 is CCW/CW.", "預設情況下，X2 為 ALM-RST，X1 為 CCW/CW。",
    "X1 預設為 CCW/CW，X2 為 ALM-RST。", "X1 defaults to CCW/CW and X2 to ALM-RST.", "X2 defaults to 8, and X1 defaults to CCW/CW.",
    "預設情況下，X1 為 CCW/CW，X2 為警報重置。", "By default X2 resets alarms, X1 is CCW/CW.", "By default, X1 is CCW/CW.", "In the default state, input 1 is CCW/CW.",
    # the name is not the default the sentence speaks of
    "X2 defaults to 8 and is switched to FREE by writing 5.", "X2 is 8 by default. X2 is FREE with 5.", "Switch X2 from the default to FREE.",
    "將 X2 由出廠預設切換為 FREE。", "To leave the default, X2 is set to FREE.", "The factory default of X2 is overwritten: X2 is set to FREE.",
    "By default, X2 is FREE only in CC mode.", "更改出廠設定後，X2 為 FREE。", "取消預設，X2 設定為 FREE。", "預設情況下，X2 為 FREE 以外的功能。"])
def test_a_right_sentence_stays_letter_for_letter(text):
    assert said(text, UM) == text


@pytest.mark.parametrize("text, printed", [
    ("X2 的預設值為 8，對應的功能是 FREE。", "06-03（輸入X2功能）：預設 8（ALM-RST）。"),
    ("X2 預設為 5（FREE）。", "06-03（輸入X2功能）：預設 8（ALM-RST）、設定 5（FREE）。"),  # the other manual's default
    ("X2 的預設功能是自由停車（FREE）。", "06-03（輸入X2功能）：預設 8（ALM-RST）。"),
    ("設定值 7 為 ALM-RST。", "06-03（輸入X2功能）：設定 7（EBRAKE/ALM-RST）。"),
    ("設定值 0 為 FREE。", "06-03（輸入X2功能）：設定 0。"),  # printed for 0: NC and A-IN, so no name
    ("1 為 START/STOP、2 為 FREE、8 為 ALM-RST。",
     "06-03（輸入X2功能）：設定 1（START/STOP (FWD)）、設定 2（CCW/CW (REV)）、設定 8（ALM-RST）。"),
    ("預設情況下，X2 為 FREE。", "06-03（輸入X2功能）：預設 8（ALM-RST）。"),
    ("出廠時，X2 為 FREE。", "06-03（輸入X2功能）：預設 8（ALM-RST）。"),
    ("M1 在出廠預設狀態下，X2 的功能為 FREE。", "06-03（輸入X2功能）：預設 8（ALM-RST）。"),
    ("預設情況下，X2 為 FREE", "06-03（輸入X2功能）：預設 8（ALM-RST）。"),
    ("在預設情況下，X2 設定為自由停車（FREE），可改為其他功能。", "06-03（輸入X2功能）：預設 8（ALM-RST）。"),
    ("依出廠設定，參數 06-03 為 FREE。", "06-03（輸入X2功能）：預設 8（ALM-RST）。"),
    ("M1 的 X2 在出廠時，設定為 FREE。", "06-03（輸入X2功能）：預設 8（ALM-RST）。"),
    ("X1 預設為 CCW/CW，X2 預設為 FREE。", "06-03（輸入X2功能）：預設 8（ALM-RST）。"),
    # the row of X1 stands on the page too and prints 2: CCW/CW
    ("X1 設為 2（FREE），X2 設為 8（ALM-RST）。", "06-03（輸入X2功能）：設定 2（CCW/CW (REV)）、設定 8（ALM-RST）。"),
    ("The default function of X2 is FREE.", "06-03: default 8 (ALM-RST).")])
def test_a_wrong_pair_becomes_the_rows_own_words(text, printed):
    assert said(text, UM) == printed


@pytest.mark.parametrize("text", [
    "X2 is set to FREE by default.", "By default the X2 input is set to FREE.", "By default X2 is assigned to FREE.", "By default, X2 is FREE.",
    "By default, 06-03 is set to FREE.", "On the M1, by default, input 2 is set to FREE.", "In the factory default configuration, X2 is assigned to FREE.",
    "By default X2 is set to FREE", "By default, the input X2 function is FREE.", "The default of X2 is set to FREE.", "X2 is, by default, set to FREE."])
def test_an_english_reply(text):
    assert said(text, UM_EN) == "06-03 (Input X2 function): default 8 (ALM-RST)."


@pytest.mark.parametrize("doc, start, quote, right, wrong, printed", [
    ("bvp-com-en", "| 02-32 |", "0 = OFF (DI_5V disabled)", "02-32 setting 0 is OFF (DI_5V disabled).", "02-32 setting 0 is ON (DI_5V enabled).",
     "02-32 (Internal logic supply): setting 0 (OFF (DI_5V disabled))."),
    ("lc1-com", "| 4605h |", "0 = OFF", "4605h 設定值 0 為 OFF。", "4605h 設定值 0 為 ON。", "4605h（6）：設定 0（OFF）。"),
    # the number stands in a sentence above the table too, which is found first
    ("ev-um", "|02-01|SC/CC 模式|0: SC Mode。", "0: SC Mode。", "02-01 設定值 0 為 SC Mode。", "02-01 設定值 0 為 CC Mode。",
     "02-01（SC/CC 模式）：設定 0（SC Mode）。")])
def test_a_number_from_the_rest_of_the_quoted_row(doc, start, quote, right, wrong, printed):
    c, row = cited(doc, start)  # the parameter number is not in the quote: _checked finds it in the row (quote_extra)
    asked = "this parameter?" if doc.endswith("en") else "這個參數？"
    [claim] = ask(asked, (right, (c, quote)))["claims"]
    assert claim["text"] == right and claim["quote"] == quote
    [claim] = ask(asked, (wrong, (c, quote)))["claims"]
    assert claim["text"] == printed and claim["quote"].replace(" ", "").startswith(start.replace(" ", ""))


@pytest.mark.parametrize("doc, start, right, wrong, printed", [
    ("bvp-com-zh", "| 09-22 |", "出廠預設的 CAN 鮑率為 1000K (即 1 Mbps)。", "出廠預設的 CAN 鮑率為 500K。", "09-22（CAN Baud-Rate）：預設 4（1000K）。"),
    ("bvp-com-en", "| 01-12 |", "Setting 3 is XH1 PWM.", "Setting 3 is Multi-Drive Lite.", "01-12 (Duty/Speed control source): setting 3 (XH1 PWM)."),
    ("dev-um-zh", "| 01-11 |", "預設值為 0（速度（閉環））。", "預設值為 0（Duty（開環））。", "01-11（M1 控制模式）：預設 0（速度(閉環)）。"),
    ("m1-um-en", "| 06-19 |", "The default is 13, which means MBRAKE.", "The default is 13, which means MBRAKE-RELEASE.",
     "06-19 (Output Y2 (MB) function): default 13 (MBRAKE)."),
    ("lc1-com", "| 05-03 |", "設定值 1 代表有效。", "設定值 0 代表有效。", "05-03（馬達回授信號保護功能）：設定 0（無效）。"),
    ("afs-ss-en", "| 02-01 |", "The default is 0 (0 ~ 5 VDC).", "The default is 0 (0 ~ 10 VDC).", "02-01 (Analog input voltage): default 0 (0 ~ 5 VDC)."),
    ("ev-com-en", "| 02-10 |", "Setting 2 is XH PWM.", "Setting 2 is XH PFM.", "02-10 (Speed control method): setting 2 (XH PWM)."),
    # 202 is option 2 for M2; the manual prints no name beside 202
    ("dev-um-en", "| 06-07 |", "The default is 202.", "The default function is FREE.", "06-07 (Input X6 (XH2) function): default 202."),
    ("dev-um-en", "| 06-07 |", "The default function is CCW/CW (REV).", "The default function is SERVO-EN.",
     "06-07 (Input X6 (XH2) function): default 202."),
    # the table itself is the list
    ("ev-ss-en", "| 8 | ALM-RST |", "Function No. 8 is ALM-RST.", "Function No. 8 is EBRAKE.", "No.: 8; Name: ALM-RST.")])
def test_other_manuals(doc, start, right, wrong, printed):
    source = cited(doc, start)
    assert said(right, source) == right
    assert said(wrong, source) == printed


@pytest.mark.parametrize("doc, start, zh, en, right, wrong, printed", [
    ("bvp-com-zh", "| 09-22 |", "09-22", "", "1000K", "500K", "預設 4（1000K）。"),
    ("dev-um-zh", "| 01-11 |", "01-11", "", "速度（閉環）", "Duty（開環）", "預設 0（速度(閉環)）。"),
    ("m1-um-en", "| 06-19 |", "", "06-19", "MBRAKE", "MBRAKE-RELEASE", "default 13 (MBRAKE)."),
    ("afs-ss-en", "| 02-01 |", "", "02-01", "0 ~ 5 VDC", "0 ~ 10 VDC", "default 0 (0 ~ 5 VDC)."),
    ("bvp-com-en", "| 06-02 |", "", "X2", "CCW/CW", "FREE", "default 2 (CCW/CW (REV))."),
    ("afs-ss-en", "| 02-01 |", "", "the analog input voltage", "0 ~ 5 VDC", "0 ~ 10 VDC", "default 0 (0 ~ 5 VDC)."),
    ("dev-um-en", "| 06-07 |", "", "X6", "CCW/CW", "SERVO-EN", "default 202.")])
def test_a_simple_sentence_that_opens_with_the_default(doc, start, zh, en, right, wrong, printed):
    c, row = cited(doc, start)
    for form in ("預設情況下，{} 為 {}。", "出廠時，{} 設定為 {}。") if zh else ("By default, {} is {}.", "By default {} is set to {}"):
        for name in (right, wrong):
            claim = {"text": (text := form.format(zh or en, name)), "quote": row}
            assert option_check.fix(claim, c) is None
            assert claim["text"] == text if name == right else claim["text"].endswith(printed), claim["text"]


def test_a_quote_of_one_option_alone():
    c, _ = UM  # '5: FREE' stands in many rows of the passage: the sentence must name its row
    asked = "M1 的 06-03 設為 5 是什麼？"
    assert ask(asked, ("06-03 設為 5 時為 FREE。", (c, "5: FREE")))["claims"][0]["text"] == "06-03 設為 5 時為 FREE。"
    got = ask(asked, ("06-03 的 5 為 ALM-RST。", (c, "5: FREE")))
    assert got["claims"][0]["text"] == "06-03（輸入X2功能）：設定 5（FREE）。" and got["claims"][0]["quote"].startswith("| 06-03 |")
    got = ask("M1 的 X2 預設是啥功能", ("設定 5 為 ALM-RST。", (c, "5: FREE")))
    assert not got["claims"] and got["dropped"][0]["reason"] == option_check.DIFFER


RIGHT_ZH, RIGHT_EN = ("{p} 的預設值為 {d}，對應的功能是 {n}。", "{p} 預設功能是 {n}。", "{n} 是 {p} 的預設功能。", "設定值 {d} 代表 {n}。",
                      "預設情況下，{p} 為 {n}。", "出廠時，{p} 設定為 {n}。", "{p} 在出廠預設狀態下，功能為 {n}。"), \
                     ("The default of {p} is {d} ({n}).", "{p} is set to {n} by default.", "{p} is {d} by default, which corresponds to {n}.",
                      "By default {p} is set to {n}.", "By default, {p} is {n}.", "The default of {p} is set to {n}.")
TWO = ("{p} 的預設值為 {d}（{n}），{q} 的預設值為 {e}（{k}）。", "預設情況下，{p} 為 {n}，{q} 為 {k}。", "出廠時，{p} 設定為 {n}，{q} 設定為 {k}。",
       "{p} 預設為 {n}，{q} 預設為 {k}。", "{p} 與 {q} 的預設分別為 {n} 與 {k}。", "{p} 預設為 {n}，{q} 為 {k}。", "{p} 預設為 {n}，{q} 的預設值為 {e}。",
       "By default, {p} is {n} and {q} is {k}.", "By default, {p} is set to {n} and {q} is set to {k}.", "The defaults of {p} and {q} are {n} and {k}.",
       "The default of {p} is {d} ({n}) and the default of {q} is {e} ({k}).", "{p} is {n} by default, {q} is {k} by default.",
       "{p} defaults to {n} and {q} to {k}.", "In the default state, {p} is {n}; {q} is {k}.")


def test_every_parameter_row_with_a_list_and_a_default():
    """Each row of every manual: with its own name each sentence stays, with another option's name none does."""
    rows, docs = 0, set()
    for r in mvp4.lookup_recs().values():
        row = option_check.Row(r["header"], r["row"])
        if row.base is None or row.base != row.default:
            continue
        codes = option_check._names(row.options)
        name = row.options[row.base][0]
        other = next((n for ns in row.options.values() for n in ns if row.base not in codes.get(n.casefold(), {row.base})), None)
        if len(name) < 2 or other is None:
            continue
        rows, docs = rows + 1, docs | {r["doc_id"]}
        quote = "| " + " | ".join(r["row"]) + " |"
        passage = {"text": "| " + " | ".join(r["header"]) + " |\n" + quote}
        for form in RIGHT_ZH + RIGHT_EN:
            text = form.format(p=r["row"][0].split("<br>")[0].split(":")[0], d=row.base, n=name)
            claim = {"text": text, "quote": quote}
            assert option_check.fix(claim, passage) is None and claim["text"] == text, r["id"]
            text = form.format(p=r["row"][0].split("<br>")[0].split(":")[0], d=row.base, n=other)
            claim = {"text": text, "quote": quote}
            option_check.fix(claim, passage)
            assert claim["text"] != text and claim["text"][:-1].endswith((f"{row.default}（{name}）", f"{row.default} ({name})", f" {row.default}")), (r["id"], claim["text"])
    assert rows > 300 and len(docs) >= 10, (rows, docs)


def test_two_parameters_with_their_own_defaults_stay():
    """Every row with a list and a default beside the next ones of its manual, either row quoted: nothing is changed."""
    rows: dict[str, dict] = {}
    for r in mvp4.lookup_recs().values():
        row = option_check.Row(r["header"], r["row"])
        if row.base is not None and len(row.options[row.base][0]) > 1:
            rows.setdefault(r["doc_id"], {})[r["row"][0].split("<br>")[0].split(" ")[0]] = (r, row)
    seen = 0
    for of in rows.values():
        listed = list(of.items())
        for i, (p, (r, a)) in enumerate(listed):
            for q, (_, b) in listed[max(0, i - 2):i] + listed[i + 1:i + 3]:
                quote = "| " + " | ".join(r["row"]) + " |"
                passage = {"text": "| " + " | ".join(r["header"]) + " |\n" + quote}
                one, two = (p, a.default, a.options[a.base][0]), (q, b.default, b.options[b.base][0])
                for form in TWO:
                    for (p1, d, n), (q1, e, k) in ((one, two), (two, one)):
                        text = form.format(p=p1, d=d, n=n, q=q1, e=e, k=k)
                        claim, seen = {"text": text, "quote": quote}, seen + 1
                        assert option_check.fix(claim, passage) is None and claim["text"] == text, r["id"]
    assert seen > 20000, seen
